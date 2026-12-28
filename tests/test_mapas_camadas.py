"""Os mapas da tela Camadas (2.3): contas, valores nos poços, o que se desenha por cima e a exportação."""

import json
import math
import os

import numpy as np
import pytest

from motor import bloco as mb
from motor import bloco_mapa2d as mm2
from motor import bloco_mapas as mbm
from motor import bloco_validacao as mbv
from motor import mapas_camadas as mmc
from motor import producao as mpr
from motor.banco import Banco
from test_bloco import _avaliacao
from test_secao import poco

LAT, LON, KM = -5.02, -36.98, 111.0
# 9 poços; o topo do Açu desce 20 m/km para leste e tem um alto de 30 m no poço 1
XY = [(0, 0), (-2, -2), (2, -2), (-2, 2), (2, 2), (0, 2.5), (0, -2.5), (1.2, 0.8), (-1.1, 0.7)]
IDS = [f"1-MC-{i + 1}-RN" for i in range(len(XY))]


def _topo(x, i):
    return 300 + 20 * x - (30 if i == 0 else 0)


def _montar(tmp_path, avaliados=(0, 1, 2, 3), metodo="krigagem"):
    b, ex = Banco(str(tmp_path / "p.sqlite")), str(tmp_path / "ex")
    for i, (x, y) in enumerate(XY):
        t = _topo(x, i)
        poco(b, IDS[i], LAT + y / KM, LON + x / KM / math.cos(math.radians(LAT)), 50.0,
             [("F", "JANDAI", 20, t), ("F", "ACU", t, 700)], prof_final=900)
        if i in avaliados:
            _avaliacao(ex, IDS[i], f"avaliacao_{IDS[i]}", [400, 401], [1, 1], [1, 1],
                       [{"nome": "Açu", "topo": t, "base": 700, "ntg": 0.5, "phi_media_pay": 0.2 + i / 100, "sw_media_pay": 0.3,
                         "net_pay_m": 10.0 + i, "hpv_m": 1.5}])
    return b, mb.montar(b, IDS, interpolacao={"estrutura": {"metodo": metodo}}, pasta_execucoes=ex)


def _um(m, tipo, chave="ACU", **mais):
    gu = mbm.grade_utm(m, 100)
    return gu, next((q for q in mmc.mapas(m, gu, [tipo], **mais) if q["chave"] == chave), None)


def _no_poco(m, gu, z, pid):
    p = next(q for q in m["pocos"] if q["id"] == pid)
    return float(z.ravel()[np.nanargmin(np.where(np.isfinite(z), np.hypot(gu["x"] - p["x"], gu["y"] - p["y"]), np.nan))])


def test_inclinacao_e_residuo_de_um_plano():
    passo = 50.0
    x, y = np.meshgrid(np.arange(30) * passo, np.arange(20) * passo)
    z = 100 + 0.1 * x - 0.05 * y
    z[0, 0] = z[5, 7] = np.nan
    inc = mmc.inclinacao(z, passo)
    ok = np.isfinite(z)
    assert np.allclose(inc[ok], math.degrees(math.atan(math.hypot(0.1, 0.05)))) and np.isnan(inc[~ok]).all()
    assert np.abs(mmc.residuo(z, x, y)[ok]).max() < 1e-6
    alto = z.copy()
    alto[10, 15] += 50
    assert np.nanargmax(mmc.residuo(alto, x, y)) == 10 * 30 + 15


def test_mapas_de_forma_e_distancia(tmp_path):
    _, m = _montar(tmp_path)
    gu, prof = _um(m, "profundidade")
    _, topo = _um(m, "topo")
    _, ter = _um(m, "terreno", "terreno")
    ok = np.isfinite(prof["z"])
    assert np.allclose(prof["z"][ok], (ter["z"] - topo["z"])[ok]) and prof["unidade"] == "m" and prof["titulo"].startswith("profundidade até")
    _, inc = _um(m, "inclinacao")
    assert 0.3 < np.nanmedian(inc["z"]) < 4                         # 20 m/km = 1,1°, mais o alto do poço 1
    _, res = _um(m, "residuo")
    assert _no_poco(m, gu, res["z"], IDS[0]) > 10 and abs(np.nanmean(res["z"])) < 1e-6
    _, dist = _um(m, "distancia", "")
    assert _no_poco(m, gu, dist["z"], IDS[0]) < 0.1 and 0.5 < np.nanmax(dist["z"]) < 3
    assert mmc.faixa_de_cor("residuo", res["z"])[0] == -mmc.faixa_de_cor("residuo", res["z"])[1]


def test_reservatorio_com_grade_so_com_pocos_e_sem_nada(tmp_path):
    _, m = _montar(tmp_path / "a")
    gu, net = _um(m, "net_pay")
    assert {k: q["v"] for k, q in net["pontos"].items()} == {IDS[i]: 10.0 + i for i in range(4)}
    assert _no_poco(m, gu, net["z"], IDS[0]) == pytest.approx(10.0, abs=0.3)
    assert _um(m, "porosidade")[1]["pontos"][IDS[1]]["texto"] == "Porosidade: 0,210"
    assert _um(m, "net_pay", "JANDAI")[1] is None
    sit = {c["tipo"]: c for c in mmc.situacao(m)}
    assert (sit["net_pay"]["n"], sit["net_pay"]["de"], sit["erro"]["n"], sit["producao"]["n"]) == (1, 2, 0, 0)
    assert sit["incerteza"]["n"] == 2
    # dois poços avaliados: só os valores, e o desenho sai assim mesmo
    _, m2 = _montar(tmp_path / "b", avaliados=(0, 1), metodo="linear")
    _, dois = _um(m2, "net_pay")
    assert dois["z"] is None and len(dois["pontos"]) == 2 and _um(m2, "incerteza")[1] is None
    r = mm2.desenhar(m2, "net_pay_acu")
    assert r["leitura"]["z"] is None and r["n_pontos"] == 2 and r["niveis"] == []
    assert "poço sem avaliação" in r["svg"] and ">11,0<" in r["svg"]
    pan = mm2.panorama(m2, tipos=["net_pay"])["mapas"]
    assert len(pan) == 1 and pan[0]["z"] is None and (pan[0]["min"], pan[0]["max"]) == (10.0, 11.0)


def test_erro_em_cada_poco_e_o_de_validar(tmp_path):
    _, m = _montar(tmp_path)
    assert _um(m, "erro")[1] is None
    m["validacao"] = mbv.validar(m)
    _, erro = _um(m, "erro")
    v = np.abs([q["v"] for q in erro["pontos"].values()])
    u = next(x for x in m["validacao"]["unidades"] if x["chave"] == "ACU")
    assert np.median(v) == pytest.approx(u["fechado"]["mediana"], abs=0.01)
    # sem o poço 1, o bloco não vê o alto: prevê o topo mais baixo
    assert erro["pontos"][IDS[0]]["v"] < -20 and erro["pontos"][IDS[0]]["texto"].endswith("m mais baixo")
    r = mm2.desenhar(m, "erro_acu")
    assert r["n_pontos"] == len(XY) and "Curvas de nível" not in r["svg"]


def test_producao_acumulada_dos_pocos(tmp_path):
    b, m = _montar(tmp_path)
    with b.conexao() as c:
        for pid, mes, oleo, cond, agua, gas in [(IDS[0], "2020-01", 1000, 500, 500, 10), (IDS[0], "2021-02", 1500, None, 500, 20),
                                                (IDS[1], "2020-01", 0, 0, 0, 3000), (IDS[2], "2020-01", 0, 0, 0, 0)]:
            c.execute("INSERT INTO producao_poco(campo, poco_anp, poco_id, periodo, oleo_m3, condensado_m3, agua_m3, gas_assoc_mil_m3) "
                      "VALUES ('X', ?, ?, ?, ?, ?, ?, ?)", (pid, pid, mes, oleo, cond, agua, gas))
    prod = mpr.acumulado_dos_pocos(b, IDS)
    assert prod[IDS[0]] == {"de": "2020-01", "ate": "2021-02", "oleo_m3": 3000, "agua_m3": 1000, "gas_mil_m3": 30}
    _, q = _um(m, "producao", "", producao=prod)
    assert set(q["pontos"]) == {IDS[0], IDS[1]} and q["pontos"][IDS[0]]["v"] == 4.0       # o de tudo zero não entra
    assert "óleo 3,0 mil m³" in q["pontos"][IDS[0]]["texto"] and "2020-01 a 2021-02" in q["pontos"][IDS[0]]["texto"]
    svg = mm2.desenhar(m, "producao", producao=prod)["svg"]
    assert svg.count(mm2.COR_OLEO) == 2 and svg.count(mm2.COR_GAS) == 2                    # no mapa e na legenda
    with pytest.raises(mm2.ErroMapa2D):
        mm2.desenhar(m, "producao", producao={})


def test_destacar_uma_cota(tmp_path):
    _, m = _montar(tmp_path)
    r = mm2.desenhar(m, "topo_acu", corte=-255.0)
    gu, topo = _um(m, "topo")
    assert r["corte"]["area_km2"] == pytest.approx(np.nansum(topo["z"] >= -255) * 0.01, rel=0.1)
    cotas = [50 - _topo(x, i) for i, (x, _) in enumerate(XY)]
    assert r["corte"]["pocos"] == sum(c >= -255 for c in cotas) and mm2.COR_FORA in r["svg"] and 'class="corte"' in r["svg"]
    # o destaque é em cota, mesmo com o mapa em profundidade; nos outros mapas ele não vale
    assert mm2.desenhar(m, "topo_acu", corte=-255.0, profundidade=True)["corte"] == r["corte"]
    assert mm2.desenhar(m, "isopaca_acu", corte=-255.0)["corte"] is None


def _camada(pasta, ident, feats, **mais):
    os.makedirs(pasta / "sig", exist_ok=True)
    (pasta / "sig" / f"{ident}.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    cam = pasta / "sig" / "camadas.json"
    ind = json.loads(cam.read_text(encoding="utf-8")) if cam.exists() else {"camadas": {}}
    ind["camadas"][ident] = {"arquivo": f"sig/{ident}.geojson", "nome": ident, **mais}
    cam.write_text(json.dumps(ind), encoding="utf-8")


def test_falhas_e_gravimetria_por_cima(tmp_path):
    _, m = _montar(tmp_path)
    assert mmc.estacoes(m, str(tmp_path)) is None and mmc.falhas_por_cima(m, str(tmp_path)) == []
    _camada(tmp_path, "sgb_gravimetria", [{"geometry": {"type": "Point", "coordinates": c}, "properties": {"bouguer_mGal": g}}
                                          for c, g in (([LON, LAT], -12.34), ([LON + 0.005, LAT], 3.0), ([LON + 5, LAT], 9.0),
                                                       ([LON, LAT], None))], fonte="SGB")
    _camada(tmp_path, "minha", [{"geometry": {"type": "LineString", "coordinates": [[LON - 0.5, LAT], [LON + 0.5, LAT + 0.001]]},
                                 "properties": {}}], fonte="Minhas", tema="geologia", restrito=True)
    est, soltas = mmc.estacoes(m, str(tmp_path)), mmc.falhas_por_cima(m, str(tmp_path))
    assert [e[2] for e in est] == [-12.34, 3.0] and [f["restrito"] for f in soltas] == [True]
    r = mm2.desenhar(m, "topo_acu", outras_falhas=soltas, estacoes=est)
    assert r["svg"].count('class="falha-solta"') == 1 and r["svg"].count('class="estacao"') == 2 and "−12,3" in r["svg"]
    # a linha passa muito do bloco, mas não sai da moldura
    d = r["svg"].split('class="falha-solta"')[1].split(' d="')[1].split('"')[0]
    xs = [float(q.split(",")[0].lstrip("ML")) for q in d.split()]
    esq, larg = r["leitura"]["x0"], r["leitura"]["larg"]
    assert min(xs) == pytest.approx(esq, abs=0.1) and max(xs) == pytest.approx(esq + larg, abs=0.1)
    assert "falha-solta" not in mm2.desenhar(m, "topo_acu", falhas=False)["svg"]


def test_todos_os_mapas_desenham_e_exportam(tmp_path):
    _, m = _montar(tmp_path)
    m["validacao"] = mbv.validar(m)
    nomes = [q["nome"] for q in mm2.panorama(m, tipos=[c["tipo"] for c in mmc.CATALOGO])["mapas"]]
    for n in nomes:
        assert mm2.desenhar(m, n)["svg"].startswith("<svg"), n
        assert mmc.tipo_do_nome(n) in mmc.POR_TIPO
    poucos = mbm.exportar(m, str(tmp_path), "bloco_x", passo_m=200)["mapas"]
    todos = mbm.exportar(m, str(tmp_path), "bloco_x", passo_m=200, todos_os_mapas=True)
    assert not any(n.startswith("ntg") for n in poucos) and {"ntg_acu", "distancia", "inclinacao_jandai"} <= set(todos["mapas"])
    leia = open(os.path.join(todos["pasta"], "LEIA-ME.txt"), encoding="utf-8").read()
    assert "inclinacao_acu.tif  inclinação do topo de" in leia and "(graus)" in leia
