"""Falhas verticais que cortam os topos do Modelo 3D."""

from __future__ import annotations

import numpy as np
import pytest

from motor import bloco as mbl
from motor import bloco_validacao as mbv
from motor import falhas as mfa
from motor import interpolacao as mint
from motor.banco import Banco
from tests.test_secao import poco

ATRAVESSA = {"nome": "F", "pts": [[5.0, -1.0], [5.0, 11.0]], "rejeito_m": None, "pontas": [False, False]}
MORRE = {"nome": "F", "pts": [[5.0, 2.0], [5.0, 8.0]], "rejeito_m": None, "pontas": [True, True]}


def salto(f, y):
    return float(mfa.degrau(f, 5 - 1e-6, y) - mfa.degrau(f, 5 + 1e-6, y))


def nuvem(degrau, n=80, ruido=0.0, semente=1):
    rng = np.random.default_rng(semente)
    p = rng.uniform(0, 10, (n, 2))
    z = -1000 + 30 * p[:, 0] + degrau * (p[:, 0] < 5) + rng.normal(0, 1, n) * ruido
    return [(float(a), float(b), float(c), f"p{i}") for i, ((a, b), c) in enumerate(zip(p, z))]


def test_salto_na_linha_e_contorno_nas_pontas():
    assert salto(ATRAVESSA, 5) == pytest.approx(1, abs=1e-3) and salto(ATRAVESSA, 1) == pytest.approx(1, abs=1e-3)
    assert salto(MORRE, 5) == pytest.approx(1, abs=0.01) and 0 < salto(MORRE, 2.3) < 0.6
    assert salto(MORRE, 9) == pytest.approx(0, abs=1e-6)                # além da ponta não corta


@pytest.mark.parametrize("sentido", [1, -1])
def test_estima_o_rejeito_de_um_degrau_reto(sentido):
    f = dict(ATRAVESSA, pts=ATRAVESSA["pts"][::sentido])
    r = mfa.rejeitos([f], nuvem(120, ruido=3))[0]
    assert r["origem"] == "estimado" and sentido * r["rejeito_m"] == pytest.approx(120, abs=20)
    assert mfa.lado_alto(f, r["rejeito_m"]) == "oeste"                  # não depende do sentido do desenho


def test_sem_degrau_nos_dados_nao_corta():
    r = mfa.rejeitos([ATRAVESSA], nuvem(0, ruido=5))[0]
    assert (r["origem"], r["rejeito_m"]) == ("sem_sinal", 0.0)


def test_sem_pocos_dos_dois_lados_so_corta_se_informado():
    obs = [o for o in nuvem(100) if o[0] < 5]
    assert mfa.rejeitos([ATRAVESSA], obs)[0]["origem"] == "sem_dado"
    r = mfa.rejeitos([dict(ATRAVESSA, rejeito_m=80.0)], obs)[0]
    assert (r["origem"], r["rejeito_m"]) == ("informado", 80.0)


@pytest.mark.parametrize("metodo", ["linear", "idw", "spline", "rbf", "krigagem", "tendencia"])
def test_erra_menos_perto_da_falha(metodo):
    obs = nuvem(150)
    x, y = np.array([4.8, 5.2, 4.8, 5.2]), np.array([3.0, 3.0, 7.0, 7.0])
    certo = -1000 + 30 * x + 150 * (x < 5)
    com = mint.ajustar({"metodo": metodo}, obs, falhas=[ATRAVESSA])
    sem = mint.ajustar({"metodo": metodo}, obs)
    assert np.abs(com.valores(x, y) - certo).mean() < 0.5 * np.abs(sem.valores(x, y) - certo).mean()
    g = {"x0": 2.0, "y0": 2.0, "passo": 1.0, "nx": 7, "ny": 6}
    z, _ = com.grade(g)
    assert z[1, 2] == pytest.approx(com.valor(4.0, 3.0)[0], abs=1e-6)   # grade, ponto e conjunto dizem o mesmo


def test_linha_invalida():
    for li in ({"nome": "x", "pontos": [[-5, -36]]}, {"nome": "x", "pontos": [[-5, "a"], [1, 2]]}, {"nome": "x"},
               {"nome": "x", "pontos": [[-5, -36], [-5, -37]], "rejeito_m": 99999}):
        with pytest.raises(mfa.ErroFalha):
            mfa.preparar([li], -5, -36)


@pytest.fixture
def banco(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    for i in range(6):
        for j in range(6):
            d = 0 if j < 3 else 150                                      # o lado leste desceu 150 m
            poco(b, f"1-FA-{i + 1}{j + 1}-RN", -5.30 + 0.01 * i, -36.80 + 0.01 * j, 50.0,
                 [("F", "JANDAI", 10 + d, 300 + d), ("F", "ACU", 300 + d, 600 + d)], 900)
    return b


FALHA = {"nome": "Falha do meio", "pontos": [[-5.32, -36.775], [-5.22, -36.775]]}


def test_no_bloco_corta_superficies_e_bloco_fechado(banco):
    ids = [f"1-FA-{i + 1}{j + 1}-RN" for i in range(6) for j in range(6)]
    for emp in ("espessuras", "topos"):
        cfg = {"estrutura": "linear", "espessura": "linear", "empilhamento": emp}
        sem, com = (mbl.montar(banco, ids, interpolacao=cfg, falhas=f) for f in (None, [FALHA]))
        acu = next(s for s in com["superficies"] if s["chave"] == "ACU")
        assert abs(acu["falhas"][0]["rejeito_m"]) == pytest.approx(150, abs=5)
        assert acu["falhas"][0]["alto"] == "oeste"
        assert com["falhas"][0]["pontas"] == [False, False] and not sem["falhas"]
        # o salto fica junto da falha: a maior diferença entre nós vizinhos é bem maior que sem ela
        d = [max(np.nanmax(np.abs(np.diff(np.array(m["solido"]["limites"][k], float), axis=1))) for k in (1,)) for m in (sem, com)]
        assert d[1] > 2 * d[0]
        assert mbv.validar(com)["global"]["fechado"]["ema"] < mbv.validar(sem)["global"]["fechado"]["ema"]


def test_falha_longe_do_bloco_nao_entra(banco):
    m = mbl.montar(banco, ["1-FA-11-RN", "1-FA-13-RN", "1-FA-33-RN", "1-FA-31-RN"], falhas=[dict(FALHA, pontos=[[-7, -36], [-7.1, -36]])])
    assert m["falhas"] == [] and any("fora da área do bloco" in a for a in m["avisos"])


def test_linhas_do_projeto_que_podem_ser_falhas(tmp_path):
    import json
    from motor import marcacoes as mmk
    pasta = str(tmp_path)
    linha = {"type": "LineString", "coordinates": [[-36.775, -5.32], [-36.775, -5.22]]}
    mmk.salvar(pasta, {"nome": "Falha A", "tipo": "Falha", "geometry": linha, "restrito": True})
    mmk.salvar(pasta, {"nome": "Estrada", "tipo": "Acesso", "geometry": linha})
    feats = [{"type": "Feature", "properties": {"n": "F1"}, "geometry": linha},
             {"type": "Feature", "properties": {}, "geometry": {"type": "MultiLineString", "coordinates": [linha["coordinates"], [[-30, -1], [-30, -2]]]}},
             {"type": "Feature", "properties": {}, "geometry": {"type": "Point", "coordinates": [-36.7, -5.3]}}]
    (tmp_path / "sig" / "minhas").mkdir(parents=True, exist_ok=True)
    (tmp_path / "sig" / "minhas" / "g.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    reg = {"fonte": "Minhas", "tema": "geologia", "nome": "Mapa", "arquivo": "sig/minhas/g.geojson", "coluna_nome": "n"}
    (tmp_path / "sig" / "camadas.json").write_text(json.dumps({"camadas": {"g": reg, "d": dict(reg, tema="dutos")}}), encoding="utf-8")
    assert {f["nome"] for f in mfa.disponiveis(pasta)} == {"Falha A", "F1", "Linha 2 (parte 1)", "Linha 2 (parte 2)"}
    perto = mfa.disponiveis(pasta, [-5.30, -5.25], [-36.80, -36.75])
    assert {f["nome"] for f in perto} == {"Falha A", "F1", "Linha 2 (parte 1)"}
    a = next(f for f in perto if f["nome"] == "Falha A")
    assert a["restrito"] and a["lados"] == ["oeste", "leste"] and a["pontos"][0] == [-5.32, -36.775]
    assert mfa.escolhidas(perto, [{"id": a["id"], "rejeito_m": "80,5", "alto": 1}, {"id": "sumiu"}])[0]["rejeito_m"] == -80.5
    with pytest.raises(mfa.ErroFalha):
        mfa.escolhidas(perto, [{"id": a["id"], "rejeito_m": "muito"}])


def test_bloco_com_falha_restrita_fica_fora_da_copia_sem_restritos(banco, tmp_path):
    from motor import bloco_mapa2d as mb2
    from motor import copia
    ids = [f"1-FA-{i + 1}{j + 1}-RN" for i in range(6) for j in range(6)]
    pasta = tmp_path / "proj"
    for restrito in (True, False):
        m = mbl.montar(banco, ids, falhas=[dict(FALHA, id="x", restrito=restrito)])
        mbl.registrar(str(pasta / "execucoes"), m)
    assert copia.restritos(str(pasta))["blocos"] == 1
    assert len([c for c in copia._restrito(str(pasta))[1] if c.startswith("execucoes/bloco_")]) == 1
    nome = mb2.lista(m)[0]["nome"]
    assert 'class="falha"' in mb2.desenhar(m, nome)["svg"]
