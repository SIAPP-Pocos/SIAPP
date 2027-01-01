"""CO₂ e hidrogênio (2.5): rocha, selo, medidas por formação, critérios, capacidade, valores da pessoa e tela. Tudo inventado."""
import json
import os

import pytest

from motor import armazenamento as mar
from motor import economia as mec
from motor import memorial as mme
from motor import nomes as mno
from motor import origem as mog
from motor.banco import Banco

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESTRATIGRAFIA = os.path.join(RAIZ, "recursos", "estratigrafia.json")
BACIA = "Recôncavo"
POCOS = [f"7-TST-{i}-BA" for i in range(1, 5)]
# (nível, sigla, nome, topo, base): a Sergi sem base (o poço parou nela)
COLUNA = [("F", "POJ", "Pojuca", 200, 1000), ("F", "CAND", "Candeias", 1000, 1200), ("F", "AGR", "Água Grande", 1200, 1300), ("F", "SER", "Sergi", 1300, None)]
LITOLOGIA = [("ARENITO", 200, 500), ("FOLHELHO", 500, 540), ("ARENITO", 540, 545), ("SILTITO", 545, 560), ("CALCARENITO", 560, 1000), ("FOLHELHO", 1000, 1150),
             ("SILTITO", 1150, 1190), ("FOLHELHO", 1190, 1210), ("ARENITO FINO", 1210, 1290), ("FOLHELHO", 1290, 1310), ("ARENITO", 1310, 1400)]


def camada(rocha, a, b):
    return {"topo": a, "base": b, "rocha": rocha, "codigo": "", "descricao": ""}


def semear(banco, pocos=POCOS):
    testes = [{"topo": 1220, "base": 1230, "fluidos": ["AGUA SALGADA"], "salinidade_mg_l": 120000.0, "resultado": "CONCLUSIVO"},
              {"topo": 1240, "base": 1250, "fluidos": ["LAMA"], "salinidade_mg_l": 300000.0, "resultado": "CONCLUSIVO"},
              {"topo": 1320, "base": 1330, "fluidos": ["AGUA CORTADA POR LAMA"], "salinidade_mg_l": 40000.0, "resultado": "CONCLUSIVO"}]
    with banco.conexao() as c:
        for i, p in enumerate(pocos):
            dados = {"litologia": [camada(*x) for x in LITOLOGIA], "testes": testes, "amostras_cabo": [], "unidades": [],
                     "temperaturas": [{"prof": 1400.0, "temperatura_f": 152.6, "metodo": "LACHENBRUCH", "corrida": "1"}]}     # 67 °C: 30 °C/km
            c.execute("INSERT INTO pocos (id, bacia, lat, lon, campo) VALUES (?, ?, ?, ?, 'TESTE')", (p, BACIA, -12.3 - i * 0.02, -38.4))
            c.execute("INSERT INTO agp (bacia, caminho, poco_id, tamanho, dados, lido_em) VALUES (?, ?, ?, 10, ?, '2026-12-31')",
                      (BACIA, f"/{p}.txt", p, json.dumps(dados)))
            for k, (nivel, sigla, nome, topo, base) in enumerate(COLUNA):
                c.execute("""INSERT INTO agp_unidades (bacia, caminho, poco_id, ordem, tip, nivel, sigla, codigo, nome, topo, base)
                             VALUES (?, ?, ?, ?, 'L', ?, ?, '', ?, ?, ?)""", (BACIA, f"/{p}.txt", p, k, nivel, sigla, nome, topo, base))
        # plugs só no primeiro poço; o vertical não conta para a permeabilidade
        c.execute("INSERT INTO leituras (rel, poco_id, leitor, versao, documento, n, lido_em) VALUES ('a.xls', ?, 'petrofisica', 1, 'petrofisica_plugs', 3, '')", (pocos[0],))
        for k, (z, phi, md, d) in enumerate([(1220, 18, 400, "H"), (1225, 22, 600, "H"), (1226, 20, 5, "V")]):
            c.execute("INSERT INTO dados_poco (rel, poco_id, tipo, ordem, nome, prof_topo, valor, unidade, extra) VALUES ('a.xls', ?, 'plug_testemunho', ?, ?, ?, ?, '%', ?)",
                      (pocos[0], k, str(k), z, phi, json.dumps({"permeabilidade": md, "direcao": d})))


@pytest.fixture
def banco(tmp_path):
    b = Banco(str(tmp_path / "x.sqlite"))
    semear(b)
    return b


def abrir(b, **k):
    return mar.Bacia(b, BACIA, mno.do_projeto(b, ESTRATIGRAFIA), **k)


def pelo_nome(b):
    return {f["nome"]: f for f in mar.formacoes(b)["formacoes"]}


def test_classe_de_rocha():
    assert [mar.classe(x) for x in ("ARENITO", "Arenito fino", "CALCARENITO", "DOLOMITO", "FOLHELHO", "ANIDRITA", "GPSITA", "HALITA")] == \
        ["areia", "areia", "carbonato", "carbonato", "selo", "selo", "selo", "selo"]
    # nem reservatório nem selo: não somam em nenhum dos dois
    assert [mar.classe(x) for x in ("SILTITO", "CALCILUTITO", "CALCARIO CRISTAL", "BASALTO", "META-ARENITO", "", None)] == [""] * 7


def test_selo_vai_ate_a_proxima_rocha_reservatorio():
    cs = mar.camadas([camada(*x) for x in LITOLOGIA])
    r = mar.rocha_da_unidade(cs, 1200, 1300)
    # acima do arenito de 1.210 m: 20 + 150 m de folhelho; o siltito não soma nem interrompe, o calcarenito de 1.000 m interrompe
    assert (r["areia"], r["selo"], r["selo_em"]) == (80, 170, 1210)
    # o arenito de 5 m tem o melhor selo sobre ele porque o carbonato de baixo também está na conta; o de 540 m só tem 40 m
    assert mar.rocha_da_unidade(cs, 200, 1000)["selo"] == 40
    # litologia que não cobre metade da formação não diz nada
    assert mar.rocha_da_unidade(cs, 1300, 1700) is None
    # nada descrito acima do reservatório: o selo não é zero, é desconhecido
    assert mar.rocha_da_unidade(cs[:1], 200, 500)["selo"] is None


def test_selo_com_pouco_reservatorio_embaixo_nao_ganha():
    cs = mar.camadas([camada("FOLHELHO", 0, 30), camada("ARENITO", 30, 90), camada("FOLHELHO", 90, 290), camada("ARENITO", 290, 293)])
    r = mar.rocha_da_unidade(cs, 0, 293)
    assert (r["selo"], r["selo_em"], r["areia"]) == (30, 30, 63)       # o de 200 m só cobre 3 m de arenito


def test_medidas_por_formacao(banco):
    f = pelo_nome(abrir(banco))
    a = f["Água Grande"]
    m = a["medidas"]
    assert (m["prof"]["v"], m["prof"]["pocos"], m["res"]["v"], m["selo"]["v"]) == (1200, 4, 80, 170)
    assert (m["phi"]["v"], m["phi"]["n"], m["phi"]["pocos"], m["phi"]["origem"]) == (20, 3, 1, mog.MEDIDO)
    assert (m["k"]["v"], m["k"]["n"]) == (500, 2)                       # sem o plug vertical
    assert (m["sal"]["v"], m["sal"]["origem"]) == (120, mog.MEDIDO)     # a amostra só de lama não entra
    s = f["Sergi"]["medidas"]
    assert (s["sal"]["v"], s["sal"]["origem"]) == (40, mog.APROXIMADO)  # só há água cortada por lama
    assert s["res"] is None and f["Sergi"]["atravessada"] == 0          # o poço parou nela
    # sem pressão medida: coluna de água doce, e o gradiente fica sem dado em vez de "a favor"
    assert m["p"]["origem"] == mog.APROXIMADO and m["p"]["v"] == pytest.approx(1.01325 + 0.09792 * 1200) and m["gp"] is None
    assert m["t"]["v"] == pytest.approx(25 + 30 * 1.2, abs=0.01)
    assert a["estado"] == "supercritico" and f["Pojuca"]["estado"] == "gas"


def test_criterios_sem_dado_nao_conta_a_favor(banco):
    f = pelo_nome(abrir(banco))["Água Grande"]
    co2 = {i["medida"]: i["situacao"] for i in f["usos"]["co2"]["itens"]}
    assert co2 == {"prof": "favor", "res": "favor", "phi": "favor", "k": "favor", "sal": "favor", "selo": "favor", "gp": "sem", "estado": "favor"}
    h2 = {i["medida"]: i["situacao"] for i in f["usos"]["h2"]["itens"]}
    assert h2 == {"prof": "favor", "res": "favor", "phi": "favor", "k": "meio", "sal": "favor", "selo": "favor", "p": "favor", "t": "meio", "rocha": "favor"}
    assert (f["usos"]["co2"]["favor"], f["usos"]["co2"]["sem"]) == (7, 1)
    lim = [800, 1000, 2500, 2500]
    assert [mar.situacao(v, lim) for v in (None, 799, 800, 1000, 2500, 2501)] == ["sem", "atencao", "meio", "favor", "favor", "atencao"]


def test_capacidade_de_co2_pelo_metodo_de_goodman(banco):
    f = pelo_nome(abrir(banco))["Água Grande"]
    c, ro = f["capacidade"], f["densidade"]["co2"]
    assert ro == pytest.approx(mec.densidade("co2", f["medidas"]["p"]["v"], f["medidas"]["t"]["v"]))
    assert c["mt_km2"] == pytest.approx([80 * 0.20 * ro * e / 1000 for e in (0.074, 0.14, 0.24)])
    s = pelo_nome(abrir(banco))["Sergi"]["capacidade"]
    assert "mt_km2" not in s and s["falta"] == ["espessura de reservatório", "porosidade"]


def test_pressao_medida_e_pressao_de_campo_ja_produzido(banco):
    def por(kgf):
        with banco.conexao() as c:
            c.execute("DELETE FROM dados_poco WHERE tipo = 'pressao_formacao'")
            c.execute("INSERT OR IGNORE INTO leituras (rel, poco_id, leitor, versao, documento, n, lido_em) VALUES ('p.xls', ?, 'pressoes', 1, 'x', 1, '')", (POCOS[1],))
            c.execute("""INSERT INTO dados_poco (rel, poco_id, tipo, ordem, prof_topo, valor, unidade, texto, extra)
                         VALUES ('p.xls', ?, 'pressao_formacao', 0, 1250, ?, 'kgf/cm²', 'estabilizada', '{}')""", (POCOS[1], kgf))
        return pelo_nome(abrir(banco))["Água Grande"]["medidas"]
    m = por(200.0)
    assert m["p"]["origem"] == mog.CALCULADO and m["p"]["v"] == pytest.approx(1.01325 + (200 * 0.980665 - 1.01325) / 1250 * 1200)
    assert m["gp"]["v"] == pytest.approx((200 * 0.980665 - 1.01325) / 1250 * 100)
    m = por(80.0)                                                       # abaixo da coluna de água: não serve como pressão original
    assert m["p"]["origem"] == mog.APROXIMADO and "já produzido" in m["p"]["fonte"] and m["gp"] is None


def test_valores_limites_e_conclusao_da_pessoa(banco):
    b = abrir(banco)
    k = next(c for c in b.ordem if b.nome[c] == "Sergi")
    mar.informar(banco, BACIA, k, {"res": 60.0, "phi": 15.0, "prof": 1500.0, "k": None})
    f = mar.formacao(b, k)
    assert (f["medidas"]["res"]["v"], f["medidas"]["res"]["origem"]) == (60, mog.INFORMADO) and f["lidas"]["res"] is None
    assert f["medidas"]["p"]["v"] == pytest.approx(1.01325 + 0.09792 * 1500) and f["capacidade"]["mt_km2"]
    mar.informar(banco, BACIA, k, {})
    assert mar.formacao(b, k)["medidas"]["prof"]["v"] == 1300
    with pytest.raises(mar.ErroArmazenamento, match="Porosidade"):
        mar.informar(banco, BACIA, k, {"phi": 80.0})
    # limites: valem na hora, voltam ao publicado e não aceitam ordem trocada
    assert mar.mudar_limite(banco, "co2", "prof", [500, 600, 1250, 3000])["co2"]["prof"] == [500, 600, 1250, 3000]
    assert next(i for i in mar.formacao(b, k)["usos"]["co2"]["itens"] if i["medida"] == "prof")["situacao"] == "meio"
    assert mar.mudar_limite(banco, "co2", "prof", None)["co2"]["prof"] == [800, 1000, 2500, 2500]
    for ruim in ([900, 800, None, None], [None] * 4, [1, 2, 3]):
        with pytest.raises(mar.ErroArmazenamento):
            mar.mudar_limite(banco, "co2", "prof", ruim)
    mar.concluir(banco, BACIA, k, "estudar", "", "perto do duto", "Ana")
    assert mar.formacao(b, k)["conclusao"]["co2"] == "estudar" and mar.quantas_conclusoes(banco) == 1
    mar.concluir(banco, BACIA, k, "", "")
    assert mar.quantas_conclusoes(banco) == 0


def test_porosidade_da_avaliacao_quando_nao_ha_ensaio(banco, tmp_path):
    reg = {"id": "x", "poco": POCOS[2], "arquivo": "a.las", "intervalos": [{"topo": 1310, "base": 1390, "phi_media_res": 0.17}]}
    (tmp_path / "avaliacao_x.json").write_text(json.dumps(reg), encoding="utf-8")
    m = pelo_nome(abrir(banco, pasta_execucoes=str(tmp_path)))["Sergi"]["medidas"]["phi"]
    assert m["v"] == pytest.approx(17) and m["origem"] == mog.CALCULADO and "Avaliação de perfis" in m["fonte"]


def test_sem_temperatura_nao_inventa(banco):
    with banco.conexao() as c:
        c.execute("UPDATE agp SET dados = json_set(dados, '$.temperaturas', json('[]'))")
    b = abrir(banco)
    f = pelo_nome(b)["Água Grande"]
    assert f["medidas"]["t"] is None and f["estado"] is None and f["densidade"] == {} and mar.curva_densidade(b) is None
    assert f["capacidade"]["falta"] == ["temperatura"]


def test_curva_memorial_e_csv(banco):
    b = abrir(banco)
    c = mar.curva_densidade(b)
    assert c["pontos"][0][5] == "gas" and 700 <= c["denso_desde"] <= 900
    f = pelo_nome(b)["Água Grande"]
    d = mme.armazenamento(f, BACIA, mar.limites(banco))
    texto = json.dumps(d, ensure_ascii=False)
    assert "a favor de 1.000 a 2.500 m; atenção abaixo de 800 m ou acima de 2.500 m" in texto
    assert mar.FONTES["chadwick"]["endereco"] in texto
    linhas = mar.csv_formacoes(mar.formacoes(b)).splitlines()
    assert len(linhas) == 5 and len({ln.count(";") for ln in linhas}) == 1 and "Calculado" in linhas[1]
    assert len(mar.csv_pocos(b).splitlines()) == 1 + 4 * 4
    assert mar.bacias(banco) == [{"bacia": BACIA, "pocos": 4}]


@pytest.mark.interface
def test_tela(janela):
    from interface_util import foto
    from test_interface import abrir_projeto, ir
    p = janela.page
    abrir_projeto(janela)
    janela.esperar("document.getElementById('projeto-nome').textContent === 'Projeto principal'")
    ir(p, "armaz")
    janela.esperar("ar.info !== null")
    assert p.is_visible("#ar-vazio") and p.is_hidden("#ar-corpo") and p.is_visible("#ar-acervo")
    semear(janela.api._banco)
    p.evaluate("carregarArmazenamento()")
    janela.esperar("ar.formacao !== null && document.querySelectorAll('.ar-criterios tr').length > 5")
    # a Candeias não tem reservatório: fica recolhida, com aviso
    assert p.locator("#ar-tabela tr[data-chave]").count() == 3 and "1 formação com menos" in p.text_content("#ar-todas-texto")
    p.check("#ar-todas")
    assert p.locator("#ar-tabela tr[data-chave]").count() == 4
    p.click("#ar-tabela button:has-text('Água Grande')")
    janela.esperar("ar.formacao.nome === 'Água Grande' && document.querySelector('#ar-detalhe h2').textContent === 'Água Grande'")
    linha = p.text_content(".ar-criterios tr[data-medida=k]")
    assert "500 mD" in linha and "Medido" in linha and "A favor" in linha and "Intermediário" in linha
    assert "Sem pressão medida" in p.text_content(".ar-criterios tr[data-medida=gp]")
    assert "milhões de toneladas de CO₂ por km²" in p.text_content("#ar-detalhe")
    foto(janela, "armazenamento")
    # o valor da pessoa entra na conta, marcado; milhar com ponto é milhar
    p.click("#ar-valores summary")
    p.fill("#ar-v-k", "1.500")
    p.click("#ar-usar")
    janela.esperar("ar.formacao.medidas.k.v === 1500 && document.querySelector('.ar-criterios tr[data-medida=k]').textContent.includes('Informado por você')")
    assert "seu valor" in p.text_content("#ar-tabela tr.ativa")
    p.click("#ar-apagar")
    janela.esperar("ar.formacao.medidas.k.v === 500")
    # limite mudado: muda a situação e oferece voltar
    p.click("#ar-limites-caixa summary")
    campo = "tr[data-limite='co2.k'] input >> nth=1"
    p.fill(campo, "800")
    p.press(campo, "Tab")
    janela.esperar("ar.tabela.limites.co2.k[1] === 800 && ar.formacao.usos.co2.itens.find((i) => i.medida === 'k').situacao === 'meio'")
    foto(janela, "armazenamento_limites")
    p.click("tr[data-limite='co2.k'] button")
    janela.esperar("ar.tabela.limites.co2.k[1] === 300")
    p.select_option("#ar-conclusao-co2", "estudar")
    p.click("#ar-guardar")
    janela.esperar("document.querySelector('#ar-tabela tr.ativa').textContent.includes('CO₂: vale estudar melhor')")
    # o cartão do gráfico e o memorial
    p.locator("#ar-curva").scroll_into_view_if_needed()
    p.hover("#ar-curva")
    assert "kg/m³" in p.text_content("#rg-leitura")
    r = p.evaluate("pywebview.api.memorial('armaz', { bacia: ar.bacia, chave: ar.chave })")
    assert r["ok"] and "Água Grande" in r["memorial"]["assunto"]
    r = p.evaluate("pywebview.api.armaz_exportar(ar.bacia)")
    assert r["ok"] and len(r["arquivos"]) == 2
    assert not janela.erros_js, janela.erros_js
