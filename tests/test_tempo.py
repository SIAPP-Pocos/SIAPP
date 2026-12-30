"""Tempo dos poços na linha sísmica: a tabela do AGP, a limpeza, o empréstimo entre poços, o ajuste e as três telas. Dados inventados."""
import json

import numpy as np
import pytest

from motor import agp as magp
from motor import leitor_agp
from motor import tempo as mte
from motor.banco import Banco
from test_sintetico import POCO, las_camadas
from test_sismica import LAT, LON, gerar

VIZINHO, LONGE = "1-SIAPP-2-RN", "1-SIAPP-3-RN"
ANTIGO = """--------------------------------------
  PERFIS: DADOS DE REFERENCIA SISMICA
--------------------------------------
 NUMERO DA     TIPO DE      DESCIDA DA       PROFUNDIDADE           TEMPO
 CORRIDA       PERFIL       FERRAMENTA          MEDIDA              SISMICO
   02           246             A              70.0 (    50.2)        13.0
                                              148.0 (   -27.8)        39.0

   03              A                         1725.0 ( -1604.8)       419.0
                                B            1800.5 ( -1680.3)       430.
------------------------------------------------------
 PERFIS: REGISTRO DE DADOS DE TEMPERATURA EXTRAPOLADA
------------------------------------------------------
    02                  LACHENBRUCH & BREWER                    170.0                  1727.0( -1606.8)              .098
"""


def ida(z):
    """Tempo só de ida (ms) no modelo de camadas do sismograma: 2.500 m/s até 1.200 m e 3.000 m/s abaixo."""
    return min(z, 1200) / 2.5 + max(z - 1200, 0) / 3.0


def tabela(ate=1700, atraso=0.0, erro=None, k=1.0):
    t = [{"prof": float(z), "cota": 10.0 - z, "tempo": round((ida(z) + atraso) * k, 2)} for z in range(100, ate + 1, 100)]
    if erro:
        t.insert(6, {"prof": 650.0, "cota": -640.0, "tempo": erro})
    return t


def por_agp(banco, poco, sismica, unidades=(), lat=LAT, lon=LON):
    dados = {"formato": "antigo", "cabecalho": {"mesa_rotativa": 10.0}, "unidades": [], "sismica": sismica}
    with banco.conexao() as c:
        c.execute("INSERT OR REPLACE INTO pocos (id, bacia, lat, lon, campo, prof_sondador) VALUES (?, 'Potiguar', ?, ?, 'CAMPO', 1700)", (poco, lat, lon))
        c.execute("""INSERT INTO agp (bacia, caminho, poco_caminho, poco_pasta, poco_id, confere, tamanho, dados, leitor)
                     VALUES ('Potiguar', ?, '/p', ?, ?, 1, 1, ?, ?)""", ("/p/" + poco, poco, poco, json.dumps(dados), magp.VERSAO_LEITOR))
        c.executemany("INSERT INTO agp_unidades (bacia, caminho, poco_id, ordem, tip, nivel, sigla, nome, topo) VALUES ('Potiguar', ?, ?, ?, 'L', ?, ?, ?, ?)",
                      [("/p/" + poco, poco, i, nivel, nome.upper(), nome, topo) for i, (nome, nivel, topo) in enumerate(unidades)])


# ------------------------------------------------------------------ o AGP
def test_le_a_secao_dos_dois_leiautes():
    s = magp.referencia_sismica(magp.secoes(ANTIGO)["sismica"])
    assert [(x["prof"], x["cota"], x["tempo"]) for x in s] == [(70, 50.2, 13), (148, -27.8, 39), (1725, -1604.8, 419), (1800.5, -1680.3, 430)]
    novo = [" CORRIDA         PERFIL  FERRAMENTA      MEDIDA                  SISMICO",
            " 03              252          A           111.00 (    0.00)       165.50        "]
    assert magp.referencia_sismica(novo) == [{"prof": 111.0, "cota": 0.0, "tempo": 165.5}]
    assert "sismica" not in magp.NAO_LIDAS and "DADOS DE REFERENCIA SISMICA" not in magp.NAO_LIDAS_NOVO


def test_um_tempo_alto_errado_nao_leva_os_bons():
    pontos = [{"md": z, "tempo": t} for z, t in ((1627, 561.6), (1690, 581.2), (1698, 659.8), (1710, 587.5), (1731, 593.5), (1800, 612.0))]
    bons, fora = mte.limpar(pontos)
    assert [x["md"] for x in bons] == [1627, 1690, 1710, 1731, 1800] and [(x["md"], x["motivo"]) for x in fora] == [(1698, "fora da ordem")]
    bons, fora = mte.limpar(pontos + [{"md": 1800, "tempo": 612.4}, {"md": 1731, "tempo": 580.0}])
    assert len(bons) == 5 and sorted((x["md"], x["motivo"]) for x in fora) == [(1698, "fora da ordem"), (1731, "fora da ordem"), (1800, "repetido")]
    assert mte.limpar([]) == ([], [])


def test_so_ida_ou_ida_e_volta():
    assert mte.sentido(2583, 832) == {"sentido": "ida", "velocidade_ida": 3105, "conferir": False}
    assert mte.sentido(3930, 2166)["sentido"] == "ida_e_volta" and mte.sentido(3930, 2166)["conferir"]
    assert mte.sentido(600, 300) == {"sentido": "ida", "velocidade_ida": 2000, "conferir": True}           # raso: rocha lenta é normal, mas confira
    # no mar, a água não conta: 1.500 m de água e 2.000 m de rocha a 2.800 m/s, só de ida
    assert mte.sentido(3500, 1000 + 2000 / 2.8, lamina=1500) == {"sentido": "ida", "velocidade_ida": 2800, "conferir": False}
    d = {"sismica": tabela(erro=600.0), "cabecalho": {"mesa_rotativa": 10.0}}
    t = mte.do_agp(d)
    assert t["total"] == 18 and len(t["niveis"]) == 17 and t["fora"][0]["md"] == 650
    assert t["niveis"][-1] == {"md": 1700.0, "tvd": 1700.0, "twt": pytest.approx(2 * ida(1700), abs=0.02)}
    t = mte.do_agp(d, escolhido="ida_e_volta")
    assert t["niveis"][-1]["twt"] == pytest.approx(ida(1700), abs=0.02) and not t["conferir"]


def test_tabela_que_nao_serve_diz_por_que():
    assert mte.do_agp({"sismica": []}) is None
    assert mte.do_agp({"sismica": tabela()[:1]})["motivo"] == "só 1 nível"
    assert mte.do_agp({"sismica": tabela()[:3]})["motivo"] == "só 3 níveis"
    r = np.random.default_rng(1)
    t = mte.do_agp({"sismica": [{"prof": z, "cota": None, "tempo": float(r.integers(1, 900))} for z in range(100, 3100, 100)]})
    assert not t["niveis"] and "fora da ordem" in t["motivo"]


# ------------------------------------------------------------------ o projeto
@pytest.fixture
def banco(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    por_agp(b, POCO, tabela(erro=600.0))
    por_agp(b, VIZINHO, tabela(atraso=20.0), lat=LAT + 0.03)               # 3,3 km ao norte, 40 ms a mais em ida e volta
    por_agp(b, LONGE, [], lat=LAT + 1.0)
    return b


def test_emprestimo_e_escolhas(banco):
    tabs = mte.tabelas(banco)
    assert set(tabs) == {POCO, VIZINHO} and set(mte.tabelas(banco, POCO)) == {POCO}
    perto = mte.vizinhos(tabs, "x", LAT, LON)
    assert [(v["poco"], v["km"]) for v in perto] == [(POCO, 0.0), (VIZINHO, 3.3)]
    assert mte.fonte_do_poco(tabs, POCO, perto, None)["de"] == POCO
    assert mte.fonte_do_poco(tabs, "x", perto, VIZINHO) == {"de": VIZINHO, "km": 3.3, "tipo": "agp", "escolhida": True}
    assert mte.fonte_do_poco(tabs, "x", perto, mte.NENHUMA) is None
    longe = mte.vizinhos(tabs, LONGE, LAT + 1.0, LON)
    assert longe[0]["km"] > mte.EMPRESTA_KM and mte.fonte_do_poco(tabs, LONGE, longe, None) is None       # longe, só se a pessoa quiser
    f = mte.diferencas(tabs)
    assert [(x["ate_km"], x["pares"], x["ms"]) for x in f] == [(5, 1, 40), (10, 1, 40), (20, 1, 40)]
    assert mte.erro_do_emprestimo(f, 3.3)["ms"] == 40 and mte.erro_do_emprestimo(f, 50) is None
    mte.escolher_sentido(banco, VIZINHO, "ida_e_volta", "Fulano")
    assert mte.tabelas(banco)[VIZINHO]["niveis"][-1]["twt"] == pytest.approx(ida(1700) + 20, abs=0.02)
    mte.escolher_sentido(banco, VIZINHO, None)
    assert mte.tabelas(banco)[VIZINHO]["escolhido"] is None
    for ruim in (lambda: mte.escolher_sentido(banco, POCO, "volta"), lambda: mte.escolher_fonte(banco, "x", LONGE),
                 lambda: mte.guardar_linha(banco, "l", ajuste_ms=500), lambda: mte.guardar_linha(banco, "l", ajuste_ms=float("nan"))):
        with pytest.raises(mte.ErroTempo):
            ruim()


def test_emprestimo_em_poco_inclinado_vai_pela_vertical():
    traj = {"md": [0, 1000, 2000], "tvd": [0, 1000, 1500], "norte": [0, 0, 866], "leste": [0, 0, 0]}
    n = mte.niveis_no_poco({"niveis": [{"md": z, "tvd": z, "twt": z} for z in (500, 1250, 1500, 1800)]}, False, traj)
    assert [(x["md"], x["twt"]) for x in n] == [(500, 500), (1500, 1250), (2000, 1500)]


def test_linha_guarda_ajuste_e_sistema(banco):
    mte.guardar_linha(banco, "a|1|2", sistema={"datum": "sirgas"})
    mte.guardar_linha(banco, "a|1|2", ajuste_ms=-12, autor="Fulano")
    g = mte.ajuste_da_linha(banco, "a|1|2")
    assert g["ajuste_ms"] == -12 and g["autor"] == "Fulano" and g["sistema"] == {"datum": "sirgas"} and mte.ajuste_da_linha(banco, "b") == {}


def test_semelhanca_acha_o_deslocamento():
    r = np.random.default_rng(3)
    s = np.convolve(r.normal(size=600), np.hanning(25), "same")
    tempo, eixo = 400.0 + np.arange(600), np.arange(0, 1600, 2.0)
    traco = np.interp(eixo - 30, tempo, s, left=0, right=0)
    a = np.arange(-60, 61, 2.0)
    v = mte.semelhanca(tempo, s, traco, 0.0, 2.0, 0, 5000, a)
    assert a[int(np.argmax(v))] == 30 and max(v) > 0.98
    assert mte.semelhanca(tempo, s, traco, 0.0, 2.0, 0, 5000, np.array([-500.0])) == [None]
    with pytest.raises(mte.ErroTempo):
        mte.semelhanca(tempo, s, traco, 0.0, 2.0, 400, 410, a)


def test_leitor_de_agp_mostra_a_tabela():
    d = {"sismica": tabela(erro=600.0), "cabecalho": {"mesa_rotativa": 10.0}}
    linhas = leitor_agp._sismica(d, leitor_agp._Texto(""))
    assert len(linhas) == 18 and [x["celulas"] for x in linhas if x["celulas"][0] == "650"] == [["650", "600", "fora"]]
    assert "só ida e dobrou" in linhas[0]["como"]


# ------------------------------------------------------------------ a ponte e as telas
def preparar(raiz, api, atraso_ms=20):
    """Projeto com um poço de sônico e tabela no AGP, outro com a tabela emprestada, e uma linha com o mesmo sismograma, `atraso_ms` mais tarde."""
    from motor import perfis as mpf
    from motor import sintetico as msi
    from ponte.perfis import CAMINHO_FAMILIAS
    pasta = raiz / "ambiente_teste"
    base = pasta / "bruto" / "Potiguar" / POCO / "Perfil"
    base.mkdir(parents=True)
    las_camadas(base / "poco.las")
    api._abrir_projeto(str(pasta))
    por_agp(api._banco, POCO, tabela(erro=600.0), [("Fm A", "F", 1200.0), ("Mb B", "M", 1400.0)], lat=LAT + 0.0009 * 30)
    por_agp(api._banco, "1-SIAPP-9-RN", [], [("Fm A", "F", 1250.0)], lat=LAT + 0.0009 * 45)
    por_agp(api._banco, "1-SIAPP-8-RN", [], lat=LAT + 0.0009 * 50)
    rel = next(p["rel"] for p in api.perfis()["perfis"])
    assert api.inventariar_perfil(rel)["ok"]
    cl, cache = mpf.Classificador(mpf.ler_familias(CAMINHO_FAMILIAS)), api._cache(POCO)
    op = msi.opcoes(cache, cl)
    s = msi.calcular(cache, op["DT"][0], op["RHOB"][0], niveis=mte.do_agp({"sismica": tabela(), "cabecalho": {}})["niveis"])
    traco = np.interp(np.arange(1000) * 2.0 - atraso_ms, s["tempo"], s["sintetico"], left=0, right=0) * 1000
    ruido = np.random.default_rng(0).normal(size=(60, 1000)) * 5
    return rel, gerar(raiz / "linha.sgy", np.tile(traco, (60, 1)) + ruido)


ONDE = {"datum": "sirgas", "sistema": "utm", "fuso": 24, "sul": True, "ate_km": "1"}


def test_ponte(api, tmp_path):
    api.escolher_pasta()
    rel, arq = preparar(tmp_path, api)
    i = api.sintetico_info(rel)
    assert i["checkshot"] == 17 and i["fonte_tempo"] == "agp"                      # em Perfis, a tabela do AGP também amarra
    api._janela.create_file_dialog = lambda tipo, **kw: (arq,)
    assert api.sismica_abrir()["linha"]["guardado"] is None
    assert api.sismica_no_mapa(ONDE)["ok"] and api.sismica_abrir()["linha"]["guardado"]["fuso"] == 24          # lembra o sistema da linha
    r = api.sismica_amarrar(ONDE)
    a, b, c = r["pocos"]
    assert a["poco"] == POCO and a["traco"] == 31 and a["tem_tabela"] and a["tem_sonico"] and a["erro"] is None and a["n_niveis"] == 17 and a["n_total"] == 18
    assert [(t["nome"], t["twt"]) for t in a["topos"]] == [("Fm A", 960.0), ("Mb B", pytest.approx(2 * ida(1400), abs=0.1))]
    assert b["fonte"]["de"] == POCO and b["topos"][0]["twt"] == pytest.approx(2 * ida(1250), abs=1.5) and not b["tem_sonico"]
    assert b["erro"] is None and r["faixas"][0]["ms"] is None and not c["topos"]       # um só poço com tabela: não dá para estimar
    p = {"poco": POCO, "traco": 31}
    s = api.sismica_sismograma(p)
    assert s["ok"], s
    v = s["semelhanca"]
    assert v["ajustes"][int(np.nanargmax([x if x is not None else np.nan for x in v["valores"]]))] == 20
    m = api.memorial("amarracao", {**p, "ajuste_ms": 20})
    assert m["ok"] and any("Semelhança" == x["titulo"] and float(x["resultado"].replace(",", ".")) > 0.9 for z in m["memorial"]["secoes"] for x in z["passos"])
    assert api.sismica_guardar_ajuste(20)["ajuste_ms"] == 20 and api.sismica_amarrar(ONDE)["ajuste_ms"] == 20
    assert api.sismica_tempo_fonte("1-SIAPP-9-RN", "nenhuma")["ok"] and api.sismica_amarrar(ONDE)["pocos"][1]["fonte"] is None
    assert api.sismica_tempo_sentido(POCO, "ida_e_volta")["ok"] and api.sismica_amarrar(ONDE)["pocos"][0]["topos"][0]["twt"] == 480
    for ruim in (api.sismica_tempo_sentido(POCO, "x"), api.sismica_tempo_fonte(POCO, "1-SIAPP-8-RN"), api.sismica_guardar_ajuste("999"), api.sismica_guardar_ajuste("nan"),
                 api.sismica_sismograma({"poco": "nada", "traco": 1}), api.sismica_sismograma({"poco": POCO, "traco": "0"}),
                 api.sismica_sismograma({"poco": "1-SIAPP-9-RN", "traco": 46}), api.sismica_sismograma({"poco": "1-SIAPP-8-RN", "traco": 51})):
        assert not ruim["ok"] and "inesperado" not in ruim["erro"]


@pytest.mark.interface
def test_telas(janela, tmp_path):
    from interface_util import foto
    from test_interface import abrir_projeto, ir
    p = janela.page
    abrir_projeto(janela)
    _, arq = preparar(tmp_path, janela.api)
    janela.api._janela.create_file_dialog = lambda tipo, **kw: (arq,)
    ir(p, "mapa")
    p.click("#ls-abrir")
    janela.esperar("ls.figura && ls.imagem")
    p.click("#ls-aba-1")
    assert "ainda não sabe" in p.text_content("#ls-parte-1")
    p.click("text=Ir para Poços na linha")
    p.select_option("#ls-datum", "sirgas")
    p.click("text=Pôr no mapa e achar os poços")
    janela.esperar("am.dados && document.querySelector('#ls-legenda .ls-cor')")
    # 1. topos e poços: as formações, sem o poço que não tem topo
    assert "Fm A" in p.text_content("#ls-legenda") and "Mb B" not in p.text_content("#ls-legenda")
    assert "1 poço sem topos lidos" in p.text_content("#ls-am") and p.evaluate("pocosNaTela().length") == 2
    p.select_option("#ls-formacao", "*")
    assert "Mb B" in p.text_content("#ls-legenda")
    p.check("#ls-com-sis")
    janela.esperar("ls.comSis && am.sis", 30)
    ponto = p.evaluate("""() => { const t = $("ls-tela"), r = t.getBoundingClientRect(), w = t.width - LS_M.e - LS_M.d, h = t.height - LS_M.t - LS_M.b;
      const y = LS_M.t + (970 - ls.figura.t0) / (ls.figura.t1 - ls.figura.t0) * h; return [r.left + xDoTraco(31, w) * r.width / t.width, r.top + y * r.height / t.height]; }""")
    p.mouse.move(*ponto)
    cartao = p.text_content("#ls-cartao")
    assert POCO in cartao and "Fm A" in cartao and "medido no poço" in cartao
    foto(janela, "am_1")
    # 2. a tabela
    p.click("#ls-aba-1")
    assert not p.is_visible("#ls-cartao")
    linhas = p.locator("#ls-parte-1 tbody tr").all_text_contents()
    assert len(linhas) == 3 and "Medido" in linhas[0] and "17 de 18 níveis" in linhas[0] and "Aproximado" in linhas[1]
    assert p.locator("#ls-parte-1 th[data-procedencia]").count() == 4 and "600 ms a 650 m" in p.text_content("#ls-parte-1")
    p.select_option("#ls-parte-1 tr[data-poco='1-SIAPP-8-RN'] select", "nenhuma")
    janela.esperar("document.querySelector(\"#ls-parte-1 tr[data-poco='1-SIAPP-8-RN']\").textContent.includes('sem tempo')")
    foto(janela, "am_2")
    # 3. o ajuste
    p.click("#ls-aba-2")
    janela.esperar("document.getElementById('am-tela')", 30)
    antes = p.text_content("#am-semelhanca")
    p.click("text=Achar o mais parecido")
    assert p.text_content("#am-ajuste-valor") == "+20 ms" and antes != p.text_content("#am-semelhanca") == "1,00"
    p.click("#am-ajuste-guardar")
    janela.esperar("am.dados.ajuste_ms === 20")
    assert not p.is_visible("#am-ajuste-guardar") and "Guardado: +20 ms" in p.text_content("#am-guardado")
    foto(janela, "am_3")
    p.evaluate("document.querySelector('#am-resultado .am-painel details').open = true")
    p.fill("#am-f", "20")
    p.click("#am-calcular")
    janela.esperar("am.sis.sismograma.frequencia === 20", 30)
    p.click("text=Salvar a figura")
    janela.esperar("document.getElementById('status').textContent.includes('sismograma')")
    # fecha e abre de novo: o ajuste e o sistema da linha continuam
    p.keyboard.press("Escape")
    p.click("#ls-abrir")
    janela.esperar("am.dados && am.ajuste === 20 && ls.pocos.length === 3", 30)
    p.evaluate("document.documentElement.dataset.tema = 'escuro'")
    foto(janela, "am_escuro")
    assert not janela.erros_js, janela.erros_js
