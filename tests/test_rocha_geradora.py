"""Rocha geradora (2.4): planilha da bacia, ligação amostra → formação pelos topos, contas, telas. Tudo inventado."""
import os

import pytest

from motor import nomes as mno
from motor import reate
from motor import rocha_geradora as mrg
from motor.banco import Banco
from test_sismica_reate import Falso

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESTRATIGRAFIA = os.path.join(RAIZ, "recursos", "estratigrafia.json")
CAB = ["Nome Poço", "Tipo Amostra", "Topo Amostra (m)", "Base Amostra (m)", "COT (%)", "Resíduo Insolúvel (%)", "S1", "S2", "S3",
       "Temperatura Máxima (°C)", "Índice de Hidrogênio", "Índice de Oxigênio"]
CALHA, TESTEMUNHO = "Amostra de Calha (Rocha)", "Testemunho (Rocha)"
BACIA = "Recôncavo"
POCOS = [f"7-TST-{i}-BA" for i in range(1, 7)]
# (nível, sigla, nome, topo, base): o Gomo dentro da Candeias, e a Sergi sem base (o poço parou nela)
COLUNA = [("F", "POJ", "Pojuca", 200, 1000), ("F", "CAND", "Candeias", 1000, 2000), ("M", "GOM", "Gomo", 1500, 1900), ("F", "SER", "Sergi", 2000, None)]


def amostra(poco, z, cot, tmax=440, s2=5.0, ih=300, tipo=CALHA):
    return [poco, tipo, z, z + 3, cot, 80, 0.2, s2, 0.5, tmax, ih, 40]


def planilha(caminho, linhas, cab=CAB):
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Agência"])                                       # linha de título antes do cabeçalho
    ws.append(cab)
    for ln in linhas:
        ws.append(ln)
    wb.save(caminho)
    return str(caminho)


def linhas_da_bacia():
    saida = []
    for i, p in enumerate(POCOS):
        for k in range(6):
            saida += [amostra(p, 300 + 100 * k, 0.4 + 0.1 * k, 425 + k, 2), amostra(p, 1520 + 50 * k, 2 + i * 0.2 + 0.1 * k, 436 + k),
                      amostra(p, 1100 + 50 * k, 0.8, 430)]
        saida.append(amostra(p, 1600.5, 6, 445, 30, 600, TESTEMUNHO))
        saida.append(amostra(p, 2300, 0.1, 440, 0.1))             # Sergi, sem base; S2 baixo
    saida += [amostra("1-SEM-1-BA", 900, 1.5, 700), amostra(POCOS[0], 50, 1.0),   # sem topos (e Tmax impossível); acima dos topos
              amostra(POCOS[0], 2400, 9, tipo="Amostra de Fluido (Óleo)"), ["", CALHA, 10, 11, 1]]
    return saida


def semear(banco, pocos=POCOS):
    with banco.conexao() as c:
        for i, p in enumerate([*pocos, "1-SEM-1-BA"]):
            c.execute("INSERT INTO pocos (id, bacia, lat, lon, campo) VALUES (?, ?, ?, ?, 'TESTE')", (p, BACIA, -12.3 - i * 0.02, -38.4 + i * 0.02))
        for p in pocos:
            for k, (nivel, sigla, nome, topo, base) in enumerate(COLUNA):
                c.execute("""INSERT INTO agp_unidades (bacia, caminho, poco_id, ordem, tip, nivel, sigla, codigo, nome, topo, base)
                             VALUES (?, ?, ?, ?, 'L', ?, ?, '', ?, ?, ?)""", (BACIA, f"/{p}.txt", p, k, nivel, sigla, nome, topo, base))


@pytest.fixture
def banco(tmp_path):
    b = Banco(str(tmp_path / "x.sqlite"))
    semear(b)
    mrg.gravar(b, BACIA, {"a.xlsx": mrg.ler_planilha(planilha(tmp_path / "a.xlsx", linhas_da_bacia()))})
    return b


def abrir(b):
    return mrg.Bacia(b, BACIA, mno.do_projeto(b, ESTRATIGRAFIA))


def por_nome(t):
    return {f["nome"]: f for f in t["formacoes"]}


# ------------------------------------------------------------------ planilha
def test_planilha(tmp_path):
    ls = mrg.ler_planilha(planilha(tmp_path / "a.xlsx", linhas_da_bacia()))
    assert len(ls) == 6 * 20 + 2 and not any("Fluido" in x["tipo"] for x in ls)             # nem fluido, nem linha sem poço
    assert (ls[0]["poco"], ls[0]["topo"], ls[0]["cot"], ls[0]["tmax"], ls[0]["ih"]) == (POCOS[0], 300, 0.4, 425, 300)
    with pytest.raises(mrg.ErroGeradora, match="colunas esperadas"):
        mrg.ler_planilha(planilha(tmp_path / "b.xlsx", [], ["Outra", "coisa"]))
    (tmp_path / "c.xlsx").write_bytes(b"PK cortado")
    with pytest.raises(mrg.ErroGeradora, match="Baixe a bacia de novo"):
        mrg.ler_planilha(str(tmp_path / "c.xlsx"))
    assert mrg.e_da_bacia("Gq1_Bacia_Jatoba_COTP.xlsx") and not mrg.e_da_bacia("~$GQ1_Bacia_X.xlsx") and not mrg.e_da_bacia("GQ1_1-MD-1-MA_COTP.xlsx")


def test_gravar_troca_a_bacia_e_nao_repete(banco, tmp_path):
    ls = mrg.ler_planilha(str(tmp_path / "a.xlsx"))
    r = mrg.gravar(banco, BACIA, {"a.xlsx": ls, "b.xlsx": ls[:10]})
    assert (r["amostras"], r["repetidas"], r["pocos"]) == (122, 10, 7)
    assert mrg.bacias(banco) == [{"bacia": BACIA, "amostras": 122, "pocos": 7}]


# ------------------------------------------------------------------ formação de cada amostra
def test_amostra_cai_na_unidade_mais_fina(banco):
    us = mrg.unidades(banco, POCOS[0], mno.do_projeto(banco, ESTRATIGRAFIA))
    nome = lambda z: (mrg.unidade_em(us, z) or {}).get("nome")  # noqa: E731
    assert [nome(z) for z in (100, 300, 1200, 1600, 1950, 5000)] == [None, "Pojuca", "Candeias", "Gomo", "Candeias", "Sergi"]
    col = mrg.coluna(us, 2400)
    assert [(u["nome"], u["topo"], u["base"]) for u in col] == [("Pojuca", 200, 1000), ("Candeias", 1000, 1500), ("Gomo", 1500, 1900),
                                                                ("Candeias", 1900, 2000), ("Sergi", 2000, 2400)]


def test_intervalos_iguais_ficam_com_o_nivel_mais_fino():
    us = [{"nome": "F", "topo": 10, "base": 20, "finura": 1}, {"nome": "M", "topo": 10, "base": 20, "finura": 2}]
    assert mrg.unidade_em(us, 15)["nome"] == "M" and mrg.unidade_em(us, 20) is None


def test_tabela_da_bacia(banco):
    t = mrg.formacoes(abrir(banco))
    f = por_nome(t)
    assert list(f) == ["Pojuca", "Candeias (sem membro)", "Gomo", "Sergi"]                     # da mais nova para a mais antiga
    assert (f["Gomo"]["n"], f["Gomo"]["pocos"], f["Gomo"]["tm"]) == (42, 6, 100) and f["Pojuca"]["tm"] == 0
    assert (f["Gomo"]["n_cot_acima"], f["Gomo"]["n_tm_acima"]) == (42, 42)
    assert f["Sergi"]["n_tm"] == 0 and f["Sergi"]["tm"] is None                                # S2 abaixo do mínimo: o Tmax não vale
    assert (t["amostras"], t["sem_topos"], t["fora_dos_topos"], t["pocos_sem_topos"], t["tmax_fora"]) == (122, 1, 1, ["1-SEM-1-BA"], 1)
    assert sum(x["n"] for x in t["formacoes"]) + t["sem_topos"] + t["fora_dos_topos"] == t["amostras"]


def test_cortes_mudam_as_contas_e_ficam_guardados(banco):
    b = abrir(banco)
    mrg.mudar_cortes(banco, BACIA, {"cot": 2, "tmax": 440, "s2": 0, "tipo": "testemunho"})
    f = por_nome(mrg.formacoes(b))
    assert list(f) == ["Gomo"] and f["Gomo"]["n"] == 6 and f["Gomo"]["cot"] == 6
    assert mrg.cortes(Banco(banco.caminho), BACIA)["tmax"] == 440
    assert mrg.mudar_cortes(banco, BACIA, None) == mrg.CORTES
    for ruim in ({"cot": 2, "tmax": 100, "s2": 0}, {"cot": None, "tmax": 435, "s2": 0}, {"cot": 1, "tmax": 435, "s2": 0, "tipo": "x"}):
        with pytest.raises(mrg.ErroGeradora):
            mrg.mudar_cortes(banco, BACIA, ruim)


def test_detalhe_conclusao_e_mapa(banco):
    b = abrir(banco)
    gomo = por_nome(mrg.formacoes(b))["Gomo"]["chave"]
    recurso = {"fontes": {"f": {"titulo": "T", "endereco": "https://x"}}, "unidades": [{"bacia": BACIA, "unidade": "GOMO", "fonte": "f", "texto": "oi"}]}
    d = mrg.detalhe(b, gomo, recurso)
    assert d["publicado"]["texto"] == "oi" and d["n_testemunho"] == 6 and len(d["pontos"]) == 42 and d["prof_abaixo"] is None
    assert mrg.detalhe(b, gomo)["publicado"] is None
    mrg.concluir(banco, BACIA, gomo, "quente", "rica e funda", "Fulana")
    assert mrg.detalhe(b, gomo)["conclusao"]["autor"] == "Fulana"
    m = mrg.mapa(b, gomo, "cot", 5)
    assert len(m["pocos"]) == 6 and all(p["valor"] for p in m["pocos"]) and m["conclusao"]["conclusao"] == "quente"
    assert all(p["valor"] is None for p in mrg.mapa(b, gomo, "cot", 50)["pocos"])              # poucas medidas: sem cor
    assert mrg.concluir(banco, BACIA, gomo, "", "") == {}
    for erro in (lambda: mrg.concluir(banco, BACIA, gomo, "talvez"), lambda: mrg.mapa(b, "XYZ"), lambda: mrg.mapa(b, gomo, "ro"),
                 lambda: mrg.mapa(b, gomo, "cot", 0)):
        with pytest.raises(mrg.ErroGeradora):
            erro()


def test_um_poco(banco):
    p = mrg.do_poco(banco, POCOS[0], mno.do_projeto(banco, ESTRATIGRAFIA))
    assert p["topos"] and p["sem_formacao"] == 1 and [f["nome"] for f in p["formacoes"]] == ["Pojuca", "Candeias", "Gomo", "Sergi"]
    assert [a["z"] for a in p["amostras"]] == sorted(a["z"] for a in p["amostras"])
    s = mrg.do_poco(banco, "1-SEM-1-BA", {})
    assert not s["topos"] and s["coluna"] == [] and s["amostras"][0]["tmax"] is None and s["tmax_fora"] == 1
    assert mrg.do_poco(banco, "7-NADA-1-BA", {}) is None and not mrg.tem(banco, "7-NADA-1-BA")


def test_textos_publicados_citam_fonte_que_existe():
    import json
    r = json.load(open(os.path.join(RAIZ, "recursos", "geradoras.json"), encoding="utf-8"))
    for u in r["unidades"]:
        assert u["bacia"] in reate.BACIAS and u["texto"] and r["fontes"][u["fonte"]]["endereco"].startswith("https://www.gov.br/anp/")


# ------------------------------------------------------------------ ponte
@pytest.fixture
def portal(tmp_path, monkeypatch):
    x = open(planilha(tmp_path / "p.xlsx", linhas_da_bacia()), "rb").read()
    pasta = "/GEOQUIMICA/COT_PIROLISe/"                          # em cinco bacias do REATE a grafia é esta
    falso = Falso({f"{pasta}GQ1_Bacia_Reconcavo_COTP_I.xlsx": x, f"{pasta}~$GQ1_Bacia_Reconcavo_COTP_I.xlsx": b"x", f"{pasta}GQ1_1-X-1-BA_COTP.xlsx": b"x"})
    vazio = Falso({"/POCO/a.pdf": b"x"})
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia", classmethod(lambda cls, b, **kw: falso if b == BACIA else vazio))
    return falso


@pytest.fixture
def ap(api, portal):
    api.escolher_pasta()
    semear(api._banco)
    return api


def test_baixar(ap, portal):
    assert ap.geradora_bacias()["no_projeto"] == [] and not ap.geradora_formacoes(BACIA)["ok"]
    r = ap.geradora_baixar(BACIA)
    assert r["ok"] and (r["amostras"], r["pocos"], r["arquivos"]) == (122, 7, 1)
    assert len([c for c in portal.pedidos if c.endswith(".xlsx")]) == 1                          # só a da bacia inteira
    assert ap.geradora_bacias()["no_projeto"][0]["pocos"] == 7
    with ap._banco.conexao() as c:
        assert c.execute("SELECT count(*) FROM pocos WHERE id LIKE '%GEOQ%'").fetchone()[0] == 0   # a pasta não vira poço
    assert ap.geradora_baixar(BACIA)["amostras"] == 122                                         # baixar de novo troca, não soma
    assert "não tem a planilha" in ap.geradora_baixar("Pantanal")["erro"] and not ap.geradora_baixar("Lua")["ok"]


def test_ponte_e_ficha(ap):
    ap.geradora_baixar(BACIA)
    gomo = next(f["chave"] for f in ap.geradora_formacoes(BACIA)["tabela"]["formacoes"] if f["nome"] == "Gomo")
    assert ap.geradora_detalhe(BACIA, gomo)["formacao"]["publicado"]["titulo"].startswith("ANP")
    assert ap.geradora_cortes(BACIA, {"cot": "1,5", "tmax": "435", "s2": "1", "tipo": ""})["cortes"]["cot"] == 1.5
    assert not ap.geradora_cortes(BACIA, {"cot": "abc", "tmax": "435", "s2": "1"})["ok"]
    assert ap.geradora_concluir(BACIA, gomo, "quente", "ok")["conclusao"]["conclusao"] == "quente"
    assert not ap.geradora_concluir(BACIA, "XYZ", "quente")["ok"]
    assert len(ap.geradora_mapa(BACIA, gomo, "ih", "5")["mapa"]["pocos"]) == 6
    assert len(ap.geradora_pocos(BACIA)["pocos"]) == 7 and ap.geradora_poco("7-NADA-1-BA")["poco"] is None
    ficha = ap.ficha_poco(POCOS[0])["geradora"]
    assert ficha["n"] == 21 and "amostras" not in ficha
    # topo novo no projeto: a ligação é refeita, sem baixar de novo
    with ap._banco.conexao() as c:
        c.execute("""INSERT INTO agp_unidades (bacia, caminho, poco_id, ordem, tip, nivel, sigla, codigo, nome, topo, base)
                     VALUES (?, '/s.txt', '1-SEM-1-BA', 1, 'L', 'F', 'POJ', '', 'Pojuca', 500, 1000)""", (BACIA,))
    assert ap.geradora_formacoes(BACIA)["tabela"]["sem_topos"] == 0
    arquivos = ap.geradora_exportar(BACIA)["arquivos"]
    texto = open(os.path.join(ap._projeto.pasta, "exportacoes", "rocha_geradora", os.path.basename(arquivos[1])), encoding="utf-8-sig").read()
    assert len(texto.strip().splitlines()) == 123 and "Gomo" in texto


# ------------------------------------------------------------------ telas
# quantos pontos do desenho têm a cor das amostras de calha
AZUIS = """(sel) => { const c = document.querySelector(sel), d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data; let n = 0;
  for (let i = 0; i < d.length; i += 4) if (d[i + 2] > 160 && d[i + 2] - d[i] > 90) n++; return n; }"""


@pytest.mark.interface
def test_tela_mapa_e_ficha(janela, portal):
    from interface_util import foto
    from test_interface import abrir_partes, abrir_projeto, ir
    p = janela.page
    abrir_projeto(janela)
    semear(janela.api._banco)
    ir(p, "geradora")
    janela.esperar("document.getElementById('rg-bacia').options.length > 10")
    assert p.is_visible("#rg-vazio") and not p.is_visible("#rg-cortes")
    p.select_option("#rg-bacia", BACIA)
    p.click("#rg-baixar")
    janela.esperar("document.querySelectorAll('#rg-tabela tr[data-chave]').length === 4 && document.getElementById('rg-g-ih')")
    assert "2 de 122 amostras ficaram sem formação" in p.text_content("#rg-fora") and not p.is_visible("#rg-vazio")
    # ordenar: maior para o menor, o contrário e, no terceiro clique, a ordem das camadas de volta
    nomes = lambda: p.eval_on_selector_all("#rg-tabela tbody .link", "v => v.map((b) => b.textContent)")  # noqa: E731
    camadas = nomes()
    p.click("#rg-tabela th button >> text=Amostras")
    maior = nomes()
    assert maior[0] == "Gomo" and p.get_attribute("#rg-tabela th:nth-child(2)", "aria-sort") == "descending"
    p.click("#rg-tabela th button >> text=Amostras")
    assert nomes()[-1] == "Gomo"
    p.click("#rg-tabela th button >> text=Amostras")
    assert nomes() == camadas
    p.fill("#rg-busca", "serg")
    assert nomes() == ["Sergi"]
    p.fill("#rg-busca", "zzz")
    assert "Nenhuma formação com esse nome" in p.text_content("#rg-tabela")
    p.fill("#rg-busca", "")
    p.hover("#rg-tabela th button >> text=Já esquentaram")
    janela.esperar("document.getElementById('dica-origem') && !document.getElementById('dica-origem').hidden")
    assert "Amostras que já esquentaram" in p.text_content("#dica-origem")
    p.click("#rg-tabela >> text=Gomo")
    janela.esperar("document.getElementById('rg-detalhe').textContent.includes('Gomo: 42 amostras')")
    detalhe = p.text_content("#rg-detalhe")
    assert "O que a ANP descreve" in detalhe and "42 de 42 amostras já esquentaram" in detalhe
    foto(janela, "geradora_formacoes")
    assert "42 de 42" in p.text_content("#rg-tabela tr.ativa") and "sem medida" in p.text_content("#rg-tabela")
    x, y = p.evaluate("""(() => { const cv = document.getElementById('rg-g-prof'); cv.scrollIntoView({ block: 'center' });
      const r = cv.getBoundingClientRect(), v = [];
      for (let i = 0; i < r.width; i += 6) for (let j = 0; j < r.height; j += 6) {
        cv.dispatchEvent(new MouseEvent('mousemove', { clientX: r.left + i, clientY: r.top + j }));
        const c = document.getElementById('rg-leitura');
        if (c && !c.hidden) return [r.left + i, r.top + j];
      } return [0, 0]; })()""")
    p.mouse.move(x, y)
    assert "Tmax" in p.text_content("#rg-leitura") and p.is_visible("#rg-leitura")               # o cartão da amostra mais perto do mouse
    p.mouse.move(5, 5)
    assert not p.is_visible("#rg-leitura")
    p.fill("#rg-tmax", "440")
    p.press("#rg-tmax", "Tab")
    janela.esperar("document.getElementById('rg-detalhe').textContent.includes('de 42 amostras já esquentaram: têm Tmax de 440')")
    p.fill("#rg-tmax", "9")
    p.press("#rg-tmax", "Tab")
    janela.esperar("document.getElementById('rg-tmax').value === '440'")                          # recusado: volta o que vale
    p.click("#rg-sugeridos")
    janela.esperar("document.getElementById('rg-tmax').value === '435'")
    p.select_option("#rg-conclusao", "quente")
    p.fill("#rg-nota", "rica e aquecida")
    p.click("#rg-guardar")
    janela.esperar("document.querySelector('#rg-tabela tr.ativa').textContent.includes('Geradora e já aquecida')")
    # um poço
    p.click("[data-rg-modo='poco']")
    janela.esperar("document.getElementById('rg-faixas')")
    p.fill("#rg-poco", POCOS[1])
    p.press("#rg-poco", "Tab")
    janela.esperar(f"document.getElementById('rg-poco-saida').textContent.includes('{POCOS[1]}: geoquímica')")
    assert p.evaluate(AZUIS, "#rg-faixas") > 100                 # as medidas foram mesmo desenhadas
    p.hover("#rg-faixas")
    assert "COT" in p.text_content("#rg-leitura")
    foto(janela, "geradora_poco")
    # no mapa
    p.click("[data-rg-modo='formacoes']")
    p.click("#rg-ver-mapa")
    janela.esperar("rg.mapa && mapa.hasLayer(sig.camadas.siapp_geradora)")
    assert "6 poços com cor" in p.text_content("#rgm-resultado") and "geradora e já aquecida" in p.text_content("#rgm-resultado")
    assert p.evaluate("fontesImagem({}, () => true).some((t) => t.includes('Gomo'))")
    p.evaluate("sig.camadas.siapp_geradora.getLayers()[0].openPopup()")
    foto(janela, "geradora_mapa")
    p.click(".tg-popup >> text=Abrir a ficha")
    janela.esperar("document.getElementById('fi-s-geradora')")
    abrir_partes(p)
    assert "Gomo" in p.text_content("#fi-s-geradora")
    p.evaluate("document.getElementById('fi-s-geradora').scrollIntoView()")
    foto(janela, "geradora_ficha")
    p.fill("#rgm-minimo", "50")
    p.click("#rgm-mostrar")
    janela.esperar("document.getElementById('rgm-resultado').textContent.includes('6 sem cor')")
    p.click("#rgm-tirar")
    assert p.evaluate("rg.mapa === null")
    p.click("#fi-s-geradora >> text=Ver por profundidade")
    janela.esperar("!document.getElementById('vista-geradora').hidden && document.getElementById('rg-faixas')")
    assert not janela.erros_js, janela.erros_js


@pytest.mark.interface
def test_faixas_em_perfis(janela, portal, tmp_path):
    from interface_util import foto
    from test_avaliacao import las_reservatorio
    from test_interface import abrir_projeto
    p, pasta = janela.page, tmp_path / "ambiente_teste"
    abrir_projeto(janela)
    semear(janela.api._banco)
    poco = pasta / "bruto" / BACIA / POCOS[0] / "Perfil Convencional"
    poco.mkdir(parents=True)
    las_reservatorio(poco / "tst.las")                           # 1.000 a 1.040 m
    assert janela.api.geradora_baixar(BACIA)["ok"]
    with janela.api._banco.conexao() as c:
        c.execute("UPDATE geoquimica_bacia SET topo = 1005 + id, base = 1006 + id WHERE poco_id = ?", (POCOS[0],))
    janela.api._abrir_projeto(str(pasta))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 1")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('.pf-trilha-geo').length === 3", 30)
    assert "COT, IH e Tmax" in p.text_content("#pf-geo-texto") and p.evaluate(AZUIS, ".pf-trilha-geo canvas") > 100
    foto(janela, "geradora_perfis")
    p.uncheck("#pf-geo")
    janela.esperar("document.querySelectorAll('.pf-trilha-geo').length === 0 && document.querySelectorAll('.pf-trilha').length > 0")
    assert not janela.erros_js, janela.erros_js


@pytest.mark.interface
def test_tito_e_ajuda(janela, portal):
    from test_interface import abrir_projeto, ir
    p = janela.page
    abrir_projeto(janela)
    ir(p, "geradora")
    janela.esperar("rg.info && titoDicas().some((d) => d.id === 'geradora-baixar')")
    semear(janela.api._banco, POCOS[:1])                         # quase tudo sem topos
    p.select_option("#rg-bacia", BACIA)
    p.click("#rg-baixar")
    janela.esperar("rg.tabela && titoDicas().some((d) => d.id === 'geradora-topos')")
    assert p.evaluate("DICAS_TITO.geradora.every((d) => typeof d.quando() === 'boolean' && d.alvo())")
    p.evaluate("abrirComoUsar(AJUDA_DA_VISTA.geradora)")
    janela.esperar("document.body.textContent.includes('COT baixo em amostra de calha não descarta')")
    assert not janela.erros_js, janela.erros_js
