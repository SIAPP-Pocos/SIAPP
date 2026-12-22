"""Acervo › Banco do projeto: indicadores, tabelas, busca e CSV, com um banco montado à mão."""
import csv
import os
import sqlite3

import pytest

from motor import banco as mb
from motor import consulta_banco as mcb


@pytest.fixture
def banco(tmp_path):
    b = mb.Banco(str(tmp_path / "p.sqlite"))
    preencher(b)
    return b


def preencher(b):
    with b.conexao() as c:
        for i in range(120):
            c.execute("INSERT INTO pocos (id, bacia, campo, prof_sondador) VALUES (?, 'Potiguar', 'Açu', ?)",
                      (f"7-X-{i:03d}-RN", None if i == 0 else 100.5 + i))
        c.execute("INSERT INTO agp_unidades (bacia, caminho, poco_id, topo) VALUES ('Potiguar', 'x', '7-X-001-RN', 500)")
        c.execute("INSERT INTO reate (bacia, caminho, nome_pasta, poco_id) VALUES ('Potiguar', '/a', 'a', '7-X-001-RN')")
        c.execute("INSERT INTO reate (bacia, caminho, nome_pasta, poco_id) VALUES ('Potiguar', '/b', 'b', '7-X-002-RN')")
        c.execute("INSERT INTO apelidos VALUES ('OUTRONOME', '7-X-005-RN', 'local', '')")
    b.registrar_arquivo("bruto/a.pdf", bacia="Potiguar", poco_id="7-X-001-RN", tipo="documento", bytes_=1000,
                        baixado_em="2025-11-10T10:00:00-03:00")
    b.registrar_arquivo("bruto/b.las", bacia="Potiguar", poco_id="7-X-001-RN", tipo="perfil", bytes_=500,
                        baixado_em="2026-02-01T10:00:00-03:00")
    b.salvar_fato({"poco_id": "7-X-001-RN", "tipo": "topo_formacao", "nome": "Açu", "prof_topo": 800,
                   "criado_em": "2026-01-10T10:00:00-03:00"})
    b.salvar_fato({"poco_id": "7-X-002-RN", "tipo": "revestimento", "observacao": "=1+1", "nome": "=cmd()", "autor": "Ana",
                   "origem": "pacote", "pacote": "p1", "criado_em": "2026-01-12T10:00:00-03:00"})
    b.vocab_definir("correcao", "BARIGIRAS", "BARREIRAS")
    b.vocab_definir("correcao", "AREN1TO", "ARENITO", origem="base", pacote="base:v1", autor="Beto")
    b.registrar_pacote("base:v1", "base")


def test_o_catalogo_conhece_todas_as_tabelas_e_colunas(banco):
    """Tabela nova no banco precisa entrar na tela (com nome e explicação)."""
    with banco.leitura() as c:
        no_banco = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")} - {"sqlite_sequence"}
        assert no_banco == set(mcb.TABELAS)
        for chave, t in mcb.TABELAS.items():
            cols = {r[1] for r in c.execute(f"PRAGMA table_info({chave})")}
            assert {col for col, _, _ in t["colunas"]} <= cols, chave
            assert t["grupo"] in mcb.GRUPOS and (t["ordem"] or "").lstrip("-") in cols | {""}
    for chave in mcb.TABELAS:
        assert mcb.linhas(banco, chave)["tabela"] == chave       # todas abrem
        mcb.linhas(banco, chave, "nada disso")


def test_indicadores_origens_e_crescimento(banco):
    r = mcb.resumo(banco)
    i = {x["chave"]: x for x in r["indicadores"]}
    assert i["pocos"]["valor"] == 1 and i["pocos"]["detalhe"] == "de 2 poços com pasta no REATE"
    assert i["arquivos"]["valor"] == 2 and i["arquivos"]["detalhe"] == "1,5 KB em disco"
    assert i["topos"]["valor"] == 2 and i["topos"]["detalhe"].startswith("em 1 poço ")
    assert i["transcritos"]["detalhe"] == "1 da comunidade" and i["correcoes"]["valor"] == 2
    assert i["cadastro"]["valor"] == 120 and i["banco"]["valor"] > 0
    o = {x["chave"]: x for x in r["origens"]}
    assert (o["topos"]["local"], o["dados"]["pacote"], o["correcoes"]["base"], o["palavras"]["total"]) == (1, 1, 1, 0)
    assert r["base"]["versao"] == "v1"
    g = {x["chave"]: x["pontos"] for x in r["crescimento"]}
    assert [(m["periodo"], m["novos"], m["total"]) for m in g["arquivos"]] == [
        ("2025-11", 1, 1), ("2025-12", 0, 1), ("2026-01", 0, 1), ("2026-02", 1, 2)]     # mês parado aparece
    assert g["bytes"][-1]["total"] == 1500 and g["dados"][-1]["total"] == 2
    assert g["correcoes"][-1]["total"] == 1             # a da base não tem a data original
    t = {x["chave"]: x["registros"] for x in r["tabelas"]}
    assert t["pocos"] == 120 and t["fatos"] == 2


def test_projeto_novo_cresce_por_dia_e_data_ilegivel_nao_quebra(banco):
    g = {x["chave"]: x for x in mcb.resumo(banco)["crescimento"]}
    assert g["arquivos"]["por"] == "mes" and g["dados"]["por"] == "dia"
    assert [(m["periodo"], m["total"]) for m in g["dados"]["pontos"]] == [
        ("2026-01-10", 1), ("2026-01-11", 1), ("2026-01-12", 2)]
    banco.salvar_fato({"poco_id": "X", "tipo": "teste", "origem": "pacote", "criado_em": "2026-13-99T"})
    assert {x["chave"]: x for x in mcb.resumo(banco)["crescimento"]}["dados"]["pontos"][-1]["total"] == 2


def test_resumo_de_projeto_vazio(tmp_path):
    r = mcb.resumo(mb.Banco(str(tmp_path / "v.sqlite")))
    assert all(x["valor"] == 0 for x in r["indicadores"] if x["chave"] != "banco")
    assert r["base"] is None and all(x["pontos"] == [] for x in r["crescimento"])


def test_paginas_ordem_e_busca(banco):
    r = mcb.linhas(banco, "pocos")
    assert r["total"] == 120 and r["paginas"] == 3 and len(r["linhas"]) == 50
    ids = [ln["valores"][0] for p in (1, 2, 3) for ln in mcb.linhas(banco, "pocos", pagina=p, ordem="campo")["linhas"]]
    assert len(set(ids)) == 120                        # nenhuma linha repetida nem perdida entre as páginas
    assert mcb.linhas(banco, "pocos", pagina=99)["pagina"] == 3
    col = [c["chave"] for c in r["colunas"]].index("prof_sondador")
    assert mcb.linhas(banco, "pocos", ordem="-prof_sondador")["linhas"][0]["valores"][col] == 219.5
    assert mcb.linhas(banco, "pocos", ordem="prof_sondador")["linhas"][0]["valores"][col] == 101.5   # o vazio vai para o fim
    assert mcb.linhas(banco, "pocos", "acu POTIGUAR 7-x-01")["total"] == 10       # sem acento, todas as palavras
    assert mcb.linhas(banco, "pocos", "100%")["total"] == 0
    assert mcb.linhas(banco, "pocos", "outronome", poco_id="7-X-005-RN")["linhas"][0]["valores"][0] == "7-X-005-RN"


def test_so_tabelas_e_colunas_do_catalogo_e_so_leitura(banco):
    for ruim in ("sqlite_master", "pocos; DROP TABLE pocos", ""):
        with pytest.raises(ValueError):
            mcb.linhas(banco, ruim)
    assert mcb.linhas(banco, "pocos", ordem="id; DROP TABLE pocos")["ordem"] == "id"
    assert mcb.linhas(banco, "pocos", "'; DROP TABLE pocos --")["total"] == 0
    assert mcb.linhas(banco, "pocos")["total"] == 120
    with banco.leitura() as c, pytest.raises(sqlite3.OperationalError):
        c.execute("DELETE FROM pocos")


def test_registro_inteiro_e_texto_cortado_na_lista(banco):
    banco.salvar_revisao("bruto/a.pdf", 1, "x" * 500)
    ln = mcb.linhas(banco, "paginas_revisadas")["linhas"][0]
    assert len(ln["valores"][2]) == mcb.TEXTO_NA_LISTA + 1
    campos = {c["coluna"]: c for c in mcb.linha(banco, "paginas_revisadas", ln["id"])["campos"]}
    assert campos["texto"]["valor"] == "x" * 500 and not campos["texto"]["cortado"]
    with pytest.raises(ValueError):
        mcb.linha(banco, "paginas_revisadas", 999)


def test_ponte_exporta_a_busca_em_csv_sem_formula(api):
    assert not api.banco_resumo()["ok"]                          # sem projeto aberto
    api.escolher_pasta()
    preencher(api._banco)
    assert api.banco_resumo()["ok"] and api.banco_linhas("fatos")["total"] == 2
    assert api.banco_linhas("pocos", "outronome")["total"] == 1       # pelo apelido
    r = api.banco_exportar("fatos", "ana")
    assert r["ok"] and r["linhas"] == 1 and r["arquivo"] == "exportacoes/banco/fatos_ana.csv"
    with open(os.path.join(api._projeto.pasta, r["arquivo"]), encoding="utf-8-sig", newline="") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    assert linhas[0]["nome"] == "'=cmd()" and linhas[0]["observacao"] == "'=1+1"
    r = api.banco_exportar("pocos")
    with open(os.path.join(api._projeto.pasta, r["arquivo"]), encoding="utf-8-sig", newline="") as f:
        assert [x for x in csv.DictReader(f, delimiter=";") if x["id"] == "7-X-001-RN"][0]["prof_sondador"] == "101,5"
    assert not api.banco_exportar("../x")["ok"] and not api.banco_linhas("nada")["ok"]
    assert api.banco_exportar("pocos", "../../fora")["arquivo"].startswith("exportacoes/banco/pocos_")


@pytest.mark.interface
def test_tela_do_banco(janela):
    from interface_util import foto
    from test_interface import abrir_projeto, ir
    p = janela.page
    abrir_projeto(janela)
    preencher(janela.api._banco)
    ir(p, "dados", "banco")
    janela.esperar("document.querySelectorAll('#bd-kpis .bd-kpi').length === 10")
    janela.esperar("document.querySelectorAll('#bd-linhas tbody tr').length === 2")      # abre em Arquivos baixados
    assert p.text_content("#bd-nome") == "Arquivos baixados"
    assert p.locator("#bd-crescimento .bd-barra").count() == 4
    p.select_option("#bd-medida", "dados")
    assert p.locator("#bd-crescimento .bd-barra").count() == 3
    assert "1 de 1 (100%)" in p.text_content("[data-origem=dados]")
    foto(janela, "bd_1_topo")
    p.click("#bd-kpis [data-ind=cadastro]")
    janela.esperar("document.getElementById('bd-contagem').textContent === '1 a 50 de 120'")
    p.click("#bd-proxima")
    janela.esperar("document.getElementById('bd-contagem').textContent === '51 a 100 de 120'")
    p.locator("#bd-linhas th button", has_text="Prof. do sondador").click()
    janela.esperar("document.querySelector('#bd-linhas th[aria-sort=ascending]').textContent.includes('Prof.')")
    p.locator("#bd-linhas th button", has_text="Prof. do sondador").click()
    janela.esperar("document.querySelector('#bd-linhas tbody tr').textContent.includes('219,5')")
    p.fill("#bd-busca", "7-x-01")
    p.press("#bd-busca", "Enter")
    janela.esperar("document.getElementById('bd-contagem').textContent === '1 a 10 de 10'")
    foto(janela, "bd_2_tabela")
    p.click("#bd-csv")
    janela.esperar("document.getElementById('status').textContent.includes('exportacoes/banco/pocos_7-x-01.csv')")
    p.locator("#bd-linhas button", has_text="ver tudo").first.click()
    janela.esperar("!document.getElementById('dialogo').hidden")
    assert "dados_anp" in p.text_content("#dlg-corpo")
    foto(janela, "bd_3_registro")
    p.keyboard.press("Escape")
    p.click("#bd-linhas tbody tr .link")                       # o poço abre a ficha
    janela.esperar("!document.getElementById('ficha').hidden")
    assert not janela.erros_js, janela.erros_js
