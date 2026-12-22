"""Avaliação de formação: fórmulas com valores conhecidos e o cálculo só no intervalo-alvo."""
import json
import os

import lasio
import numpy as np
import pytest

from motor import avaliacao as av
from motor import perfis as mpf

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def cl():
    return mpf.Classificador(mpf.ler_familias(os.path.join(RAIZ, "recursos", "mnemonicos.json")))


# ------------------------------------------------------------ fórmulas
def test_vsh_linear_e_larionov():
    gr = np.array([30.0, 75.0, 120.0, 200.0, 0.0])
    assert av.vsh_de_gr(gr, 30, 120).tolist() == pytest.approx([0, 0.5, 1, 1, 0])
    # IGR = 0,5: terciárias 0,083·(2^1,85 − 1) ≈ 0,2162; mais antigas 0,33·(2^1 − 1) = 0,33
    assert av.vsh_de_gr(np.array([75.0]), 30, 120, "larionov_terciario")[0] == pytest.approx(0.2162, abs=1e-4)
    assert av.vsh_de_gr(np.array([75.0]), 30, 120, "larionov_antigo")[0] == pytest.approx(0.33)
    with pytest.raises(av.ErroAvaliacao):
        av.vsh_de_gr(gr, 120, 30)


def test_porosidades():
    assert av.phi_densidade(np.array([2.32]), 2.65, 1.0)[0] == pytest.approx(0.2)
    # sem gás: média; com gás (φN < φD): raiz da média dos quadrados
    assert av.phi_densidade_neutrao(np.array([0.20]), np.array([0.26]))[0] == pytest.approx(0.23)
    assert av.phi_densidade_neutrao(np.array([0.24]), np.array([0.10]))[0] == pytest.approx(np.sqrt((0.24**2 + 0.10**2) / 2))
    assert av.phi_sonico(np.array([89.9]), 55.5, 189.0)[0] == pytest.approx(0.2577, abs=1e-4)


def test_archie_e_simandoux():
    # φ = 0,2, Rt = 20, Rw = 0,05, a = 1, m = n = 2 → Sw = √(0,05 / (0,04·20)) = 0,25
    assert av.sw_archie(np.array([0.2]), np.array([20.0]), 0.05)[0] == pytest.approx(0.25)
    # sem argila, Simandoux = Archie
    assert av.sw_simandoux(np.array([0.2]), np.array([20.0]), 0.05, np.array([0.0]), 2.0)[0] == pytest.approx(0.25)
    # argila condutiva: Simandoux dá Sw menor que Archie para o mesmo Rt
    s = av.sw_simandoux(np.array([0.2]), np.array([5.0]), 0.05, np.array([0.3]), 2.0)[0]
    assert s < av.sw_archie(np.array([0.2]), np.array([5.0]), 0.05)[0]


# ----------------------------------------------------- cálculo completo
def las_reservatorio(caminho):
    """Poço sintético em metros: folhelho 1000–1010, arenito com óleo 1010–1020,
    arenito com água 1020–1030, folhelho 1030–1040. Passo 0,5 m."""
    prof = np.arange(1000.0, 1040.01, 0.5)
    gr = np.where((prof >= 1010) & (prof < 1030), 30.0, 120.0)
    rhob = np.where((prof >= 1010) & (prof < 1030), 2.32, 2.55)          # φD = 0,20 no arenito
    nphi = np.where((prof >= 1010) & (prof < 1030), 20.0, 35.0)          # em %, φN = 0,20
    rt = np.where((prof >= 1010) & (prof < 1020), 20.0, np.where((prof >= 1020) & (prof < 1030), 0.8, 2.0))
    cali = np.where((prof >= 1035), 10.0, 8.5)
    las = lasio.LASFile()
    las.well["WELL"].value = "7-TST-1-RN"
    las.append_curve("DEPT", prof, unit="M")
    for nome, v, u in (("GR", gr, "gAPI"), ("RHOB", rhob, "g/cm3"), ("NPHI", nphi, "%"),
                       ("ILD", rt, "ohmm"), ("CALI", cali, "in"), ("BS", np.full_like(prof, 8.5), "in")):
        las.append_curve(nome, v, unit=u)
    las.write(str(caminho), version=2.0)


def curvas_do_inventario(inv, cl):
    pad = {c["familia"]: c for c in mpf.curvas_padrao(inv, cl)}
    papel = {"GR": "GR", "RHOB": "RHOB", "NPHI": "NPHI", "RT": "RES_PROF", "CALI": "CALI", "BS": "BS"}
    return {k: pad[f] for k, f in papel.items() if f in pad}


def test_avaliacao_no_intervalo(tmp_path, cl):
    f = tmp_path / "tst.las"
    las_reservatorio(f)
    cache = str(tmp_path / "cache")
    inv = mpf.inventariar(str(f), cl, cache)
    curvas = curvas_do_inventario(inv, cl)
    r = av.avaliar(cache, "tst.las", curvas, [{"nome": "Açu", "topo": 1005, "base": 1035}],
                   {"gr_limpo": "30", "gr_argila": "120", "rw": "0,05"})
    i = r["intervalos"][0]
    assert r["parametros"]["phi_metodo"] == "densidade_neutrao"
    assert i["bruto_m"] == 30
    # arenito 1010–1030 (20 m, 40 amostras de 0,5 m; limites inclusivos → 20,0–20,5 m)
    assert i["reservatorio_m"] == pytest.approx(20.0, abs=0.5)
    # net pay só no arenito com óleo (Sw 0,25); na água, Sw = √(0,05/(0,04·0,8)) > 1 → 1
    assert i["net_pay_m"] == pytest.approx(10.0, abs=0.5)
    assert i["phi_media_pay"] == pytest.approx(0.2) and i["sw_media_pay"] == pytest.approx(0.25)
    assert i["hpv_m"] == pytest.approx(10 * 0.2 * 0.75, rel=0.06)
    # fora do intervalo não há cálculo
    prof = r["prof"]
    assert np.isnan(r["curvas"]["SW"][prof < 1005]).all() and np.isnan(r["curvas"]["SW"][prof > 1035]).all()
    # arrombamento a partir de 1035 m (cáliper 10 pol com broca de 8,5)
    assert i["qc_arrombado_m"] == pytest.approx(0.5, abs=0.5)


def test_intervalos_sobrepostos_contam_cada_um(tmp_path, cl):
    """1.9: uma formação dentro de um grupo não fica zerada; o limite entre dois vizinhos conta uma vez só."""
    f = tmp_path / "tst.las"
    las_reservatorio(f)
    cache = str(tmp_path / "cache")
    curvas = curvas_do_inventario(mpf.inventariar(str(f), cl, cache), cl)
    ints = [{"nome": "Grupo", "topo": 1000, "base": 1040}, {"nome": "Óleo", "topo": 1010, "base": 1020},
            {"nome": "Água", "topo": 1020, "base": 1030}]
    g, oleo, agua = av.avaliar(cache, "tst.las", curvas, ints, {"gr_limpo": 30, "gr_argila": 120})["intervalos"]
    assert oleo["net_pay_m"] == g["net_pay_m"] == pytest.approx(10)
    assert agua["net_pay_m"] == 0 and oleo["com_dados_m"] == pytest.approx(10)


def test_parametros_automaticos_ficam_registrados(tmp_path, cl):
    f = tmp_path / "tst.las"
    las_reservatorio(f)
    cache = str(tmp_path / "cache")
    inv = mpf.inventariar(str(f), cl, cache)
    r = av.avaliar(cache, "tst.las", curvas_do_inventario(inv, cl), [{"nome": "A", "topo": 1000, "base": 1040}],
                   {"sw_metodo": "simandoux"})
    assert r["parametros"]["gr_limpo"] == 30 and r["parametros"]["gr_argila"] == 120
    assert set(r["automaticos"]) >= {"gr_limpo", "gr_argila", "rsh", "phi_metodo"}
    assert r["parametros"]["rsh"] == pytest.approx(2.0)
    ident, caminho = av.registrar(str(tmp_path / "execucoes"), poco="7-TST-1-RN", rel="bruto/x/tst.las",
                                  sha256="abc", resultado=r, autor="Ruan")
    reg = json.load(open(caminho, encoding="utf-8"))
    assert reg["parametros"]["rsh"] == pytest.approx(2.0) and reg["arquivo_sha256"] == "abc"
    assert "Archie" in reg["formulas"] and reg["curvas_usadas"]["GR"]["mnemonico"] == "GR"
    assert av.execucoes(str(tmp_path / "execucoes"), "bruto/x/tst.las")[0]["id"] == ident
    g = av.dados_grafico(str(tmp_path / "execucoes"), ident, 1000, 1040)
    assert [c["mnemonico"] for c in g] == ["VSH", "PHI", "SW", "RES", "PAY", "QC"]
    out = tmp_path / "exp" / "a.las"
    assert av.exportar(str(tmp_path / "execucoes"), ident, str(out), "las", "7-TST-1-RN")["amostras"] == 81
    assert "SW" in lasio.read(str(out)).keys()


def test_erros_claros(tmp_path, cl):
    f = tmp_path / "tst.las"
    las_reservatorio(f)
    cache = str(tmp_path / "cache")
    inv = mpf.inventariar(str(f), cl, cache)
    curvas = curvas_do_inventario(inv, cl)
    with pytest.raises(av.ErroAvaliacao, match="intervalo-alvo"):
        av.avaliar(cache, "tst.las", curvas, [])
    with pytest.raises(av.ErroAvaliacao, match="RT"):
        av.avaliar(cache, "tst.las", {k: v for k, v in curvas.items() if k != "RT"}, [{"topo": 1000, "base": 1010}])
    with pytest.raises(av.ErroAvaliacao, match="fora da profundidade"):
        av.avaliar(cache, "tst.las", curvas, [{"nome": "x", "topo": 3000, "base": 3010}])
    with pytest.raises(av.ErroAvaliacao, match="não é número"):
        av.avaliar(cache, "tst.las", curvas, [{"topo": 1000, "base": 1010}], {"rw": "abc"})


def test_duas_avaliacoes_no_mesmo_segundo_nao_se_sobrescrevem(tmp_path, cl):
    f = tmp_path / "tst.las"
    las_reservatorio(f)
    cache = str(tmp_path / "cache")
    inv = mpf.inventariar(str(f), cl, cache)
    r = av.avaliar(cache, "tst.las", curvas_do_inventario(inv, cl), [{"nome": "Açu", "topo": 1005, "base": 1035}])
    pasta = str(tmp_path / "execucoes")
    ids = {av.registrar(pasta, poco="7-TST-1-RN", rel="tst.las", sha256=None, resultado=r)[0] for _ in range(3)}
    assert len(ids) == 3 and len(av.execucoes(pasta)) == 3


def test_referencia_do_gr_janela_e_minimo_maximo(tmp_path, cl):
    """O intervalo 1012–1018 m é só arenito: o P95 DENTRO dele não é folhelho. A referência no
    arquivo inteiro (padrão desde a 0.36) acha o folhelho; mínimo e máximo pegam o pico de 300 API."""
    f = tmp_path / "pico.las"
    las_reservatorio(f)
    las = lasio.read(str(f))
    gr = las["GR"].copy()
    gr[np.argmin(np.abs(las.index - 1035.0))] = 300.0          # um pico radioativo no folhelho
    las.update_curve(mnemonic="GR", data=gr)
    las.write(str(f), version=2.0)
    cache = str(tmp_path / "cache")
    inv = mpf.inventariar(str(f), cl, cache)
    curvas = curvas_do_inventario(inv, cl)
    ints = [{"nome": "Arenito", "topo": 1012, "base": 1018}]
    with pytest.raises(av.ErroAvaliacao, match="precisa ser maior"):
        av.avaliar(cache, "pico.las", curvas, ints, {"gr_referencia": "intervalos"})
    r = av.avaliar(cache, "pico.las", curvas, ints)                            # arquivo inteiro, P5/P95
    assert r["parametros"]["gr_limpo"] == 30 and r["parametros"]["gr_argila"] == 120
    assert "arquivo inteiro" in r["automaticos"]["gr_argila"] and not any("GR" in a for a in r["avisos"])
    assert r["referencia_gr"] == {"topo": 1000.0, "base": 1040.0, "tipo": "arquivo", "estatistica": "percentil"}
    r = av.avaliar(cache, "pico.las", curvas, ints, {"gr_estatistica": "extremos"})
    assert r["parametros"]["gr_argila"] == 300 and "máximo" in r["automaticos"]["gr_argila"]
    assert any("picos" in a for a in r["avisos"])
    r = av.avaliar(cache, "pico.las", curvas, ints, {"gr_referencia": "janela", "gr_ref_topo": "1005",
                                                     "gr_ref_base": "1025"})
    assert r["parametros"]["gr_argila"] == 120 and "1005,0–1025,0 m" in r["automaticos"]["gr_argila"]
    r = av.avaliar(cache, "pico.las", curvas, ints, {"gr_referencia": "janela", "gr_ref_topo": "1012",
                                                     "gr_ref_base": "1018", "gr_argila": "45"})
    assert any("diferem só" in a for a in r["avisos"])
    with pytest.raises(av.ErroAvaliacao, match="Janela de referência"):
        av.avaliar(cache, "pico.las", curvas, ints, {"gr_referencia": "janela"})


# ------------------------------------------------------------ Rw pelo gráfico de Pickett (1.9)
def las_pickett(caminho, rw=0.12):
    """Arenito 1000–1100 m com porosidade de 0,10 a 0,30: água embaixo de 1050 m (Rt = Rw/φ²), óleo em cima (Rt 10 vezes
    maior), folhelho 1100–1140 m e um trecho arrombado, de resistividade baixa, em 1095–1100 m."""
    prof = np.arange(1000.0, 1140.01, 0.25)
    areia = prof < 1100
    phi = 0.20 + 0.10 * np.sin(prof)
    rt = np.where(prof < 1050, 10, 1) * rw / phi ** 2
    ruim = (prof >= 1095) & areia
    rt = np.where(ruim, 0.05, np.where(areia, rt, 1.0))
    las = lasio.LASFile()
    las.well["WELL"].value = "7-TST-1-RN"
    las.append_curve("DEPT", prof, unit="M")
    for nome, v, u in (("GR", np.where(areia, 30.0, 120.0), "gAPI"), ("RHOB", 2.65 - 1.65 * np.where(areia, phi, 0.1), "g/cm3"),
                       ("ILD", rt, "ohmm"), ("CALI", np.where(ruim, 14.0, 8.5), "in"), ("BS", np.full_like(prof, 8.5), "in")):
        las.append_curve(nome, v, unit=u)
    las.write(str(caminho), version=2.0)


@pytest.fixture
def pickett(tmp_path, cl):
    las_pickett(tmp_path / "pk.las")
    cache = str(tmp_path / "cache")
    curvas = curvas_do_inventario(mpf.inventariar(str(tmp_path / "pk.las"), cl, cache), cl)
    return lambda ints, entrada=None, trecho=None: av.pickett(cache, "pk.las", curvas, ints, entrada, trecho)


def test_pickett_acha_o_rw_da_agua(pickett):
    r = pickett([{"nome": "arenito", "topo": 1000, "base": 1100}], {"rw": ""})            # Rw vazio não atrapalha
    assert r["rw"] == pytest.approx(0.12, rel=0.02)                                       # as leituras arrombadas não puxam
    assert r["n_limpos"] < r["n"] and not r["avisos"]
    assert all(len(p) == 4 for p in r["pontos"])


def test_pickett_so_com_oleo_sai_alto_e_o_trecho_com_agua_corrige(pickett):
    oleo = [{"nome": "óleo", "topo": 1000, "base": 1045}]
    assert pickett(oleo)["rw"] == pytest.approx(1.2, rel=0.02)                            # Rwa, não Rw: por isso o texto avisa
    r = pickett(oleo, {"gr_referencia": "intervalos"}, (1055, 1090))
    assert r["rw"] == pytest.approx(0.12, rel=0.02)
    assert min(p[0] for p in r["pontos"]) >= 1055 and max(p[0] for p in r["pontos"]) <= 1090


def test_pickett_erros_e_avisos(pickett):
    with pytest.raises(av.ErroAvaliacao, match="topo e base"):
        pickett([], None, (1100, None))
    with pytest.raises(av.ErroAvaliacao, match="leitura limpa"):
        pickett([], None, (1110, 1130))
    assert any("Só" in a for a in pickett([], None, (1060, 1062))["avisos"])


def test_origem_do_rw_fica_no_registro(tmp_path, cl):
    f = tmp_path / "tst.las"
    las_reservatorio(f)
    cache = str(tmp_path / "cache")
    curvas = curvas_do_inventario(mpf.inventariar(str(f), cl, cache), cl)

    def rodar(entrada):
        return av.avaliar(cache, "tst.las", curvas, [{"nome": "A", "topo": 1000, "base": 1040}], entrada)
    r = rodar({})
    assert r["rw_origem"] == "padrao" and any("0,05 ohm·m" in a for a in r["avisos"])
    r = rodar({"rw": "0,05", "rw_origem": "digitado"})                                    # 0,05 de propósito: não avisa
    assert r["rw_origem"] == "digitado" and not any("Rw usado" in a for a in r["avisos"])
    assert rodar({"rw": "0,1"})["rw_origem"] == "digitado"
    r = rodar({"rw": "0,1", "rw_origem": "pickett"})
    _, caminho = av.registrar(str(tmp_path / "ex"), poco="x", rel="x", sha256=None, resultado=r)
    assert json.load(open(caminho, encoding="utf-8"))["rw_origem"] == "pickett" and "rw_origem" not in r["parametros"]
