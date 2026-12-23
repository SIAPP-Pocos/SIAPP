"""Cópia mensal dos dados da ANP (repositório Comunidade): download, reserva na ANP e atualização automática."""
import json
import os
import time
from datetime import date

import pytest
import requests
from externos_util import (PT_ANTIGO, PT_NOVO, PT_SEM, URL_PT_NOVO, URL_ZONA, ZONA, ZONA_ABR, SessaoFalsa, publicar_copia)
from test_pocos import csv_exemplo

from motor import copia_anp as mcp
from motor import pocos as mpo
from motor import producao as mpr
from motor import publico_comum as mpc
from motor.banco import Banco

POCO = {1983: PT_ANTIGO, 2015: PT_SEM, 2026: PT_NOVO}
ZONAS = {2026: ZONA_ABR + ZONA.split("\n", 1)[1]}


@pytest.fixture
def sessao():
    s = SessaoFalsa()
    publicar_copia(s, POCO, ZONAS)
    return s


def projeto(tmp_path, nome="p"):
    pasta = tmp_path / nome
    pasta.mkdir()
    return Banco(str(pasta / "projeto.sqlite")), str(pasta), str(tmp_path / "Acervo comum")


def baixar(b, pasta, comum, s, **k):
    return mpr.baixar(b, pasta, "Campo Teste", pasta_comum=comum, sessao=s, **{"ano_ini": 2015, "ano_fim": 2026, **k})


def do_csv(pedidos):
    return [p for p in pedidos if p.startswith(mpr.BASE_ANP) and p.split(" ")[0].endswith((".csv", ".zip"))
            and "extracao-" not in p]


def test_producao_vem_da_copia_sem_pedir_os_arquivos_da_anp(tmp_path, sessao):
    b, pasta, comum = projeto(tmp_path)
    f = baixar(b, pasta, comum, sessao)
    assert f["da_copia"] == f["arquivos"] == 3 and f["faltaram"] == [] and f["linhas_poco"] == 5 and f["linhas_zona"] == 4
    assert do_csv(sessao.pedidos) == []
    ficha = mpr.campo_guardado(b, "CAMPO TESTE")
    assert set(ficha["copia"]["poco"]) == {"2015", "2026"} and ficha["pd"] and ficha["poligono"] and ficha["baixado_em"]
    assert mpr.pendencias(b, mcp.CopiaANP(comum, sessao=sessao).indice()) == {}
    # outro projeto: os arquivos já estão no acervo comum, só o índice é pedido de novo
    b2, pasta2, _ = projeto(tmp_path, "q")
    sessao.pedidos.clear()
    baixar(b2, pasta2, comum, sessao)
    assert [p for p in sessao.pedidos if p.startswith(mcp.PREFIXO)] == [mcp.PREFIXO + "indice.json"]


def test_sem_a_copia_vale_a_anp_e_vice_versa(tmp_path, sessao):
    b, pasta, comum = projeto(tmp_path)
    s = SessaoFalsa()                                     # sem a cópia publicada
    f = baixar(b, pasta, comum, s)
    assert f["da_copia"] == 0 and f["linhas_poco"] == 5 and do_csv(s.pedidos)
    assert set(mpr.campo_guardado(b, "Campo Teste")["anp_em"]["poco"]) >= {"2015", "2026"}
    # sem a ANP: a produção vem da cópia; a ficha e o PD viram aviso
    normal = sessao._get

    def sem_anp(url, *a, **k):
        if url.startswith(mpr.BASE_ANP):
            raise requests.exceptions.ConnectionError("fora do ar")
        return normal(url, *a, **k)
    sessao._get = sem_anp
    b2, pasta2, comum2 = projeto(tmp_path, "q")
    with pytest.raises(mpr.ErroProducao):                 # sem a lista da ANP nem o cadastro, o nome pode estar errado
        baixar(b2, pasta2, comum2, sessao)
    assert mpr.campo_guardado(b2, "Campo Teste") is None
    with b2.conexao() as c:
        c.execute("INSERT INTO pocos (id, nome_anp, campo, fonte, atualizado_em) VALUES ('1-AA-1-RN', '1-AA-1-RN', 'CAMPO TESTE', 'anp', '')")
    f = baixar(b2, pasta2, comum2, sessao, ano_ini=2026)
    assert f["linhas_poco"] == 4 and f["faltaram"] == [] and any("Ficha" in a for a in f["avisos"])


def test_arquivo_estragado_da_copia_vem_da_anp(tmp_path, sessao):
    b, pasta, comum = projeto(tmp_path)
    url = next(u for u in sessao.arquivos if "producao-poco-2026" in u)
    sessao.arquivos[url] = b"trocado"
    f = baixar(b, pasta, comum, sessao)
    assert URL_PT_NOVO in sessao.pedidos and URL_ZONA not in sessao.pedidos
    assert f["linhas_poco"] == 5 and f["faltaram"] == [] and 0 < f["da_copia"] < f["arquivos"]
    assert not [n for n in os.listdir(os.path.join(comum, mcp.PASTA)) if "poco-2026" in n]


def test_copia_parada_usa_a_anp_nos_anos_recentes(tmp_path):
    s = SessaoFalsa()
    publicar_copia(s, POCO, ZONAS, gerado_em="2020-01-01T00:00:00Z")
    b, pasta, comum = projeto(tmp_path)
    ano = date.today().year
    f = {"linhas_poco": 0, "linhas_zona": 0, "arquivos": 0, "da_copia": 0}
    copia = mcp.CopiaANP(comum, sessao=s)
    restam = mpr._baixar_da_copia(b, "Campo Teste", copia, "poco", {1983, 2015, ano - 1, ano}, f, lambda t: None)
    assert copia.parada() and restam == {ano - 1, ano} and f["da_copia"] == 2


def test_so_o_que_mudou_e_atualizado(tmp_path, sessao):
    b, pasta, comum = projeto(tmp_path)
    baixar(b, pasta, comum, sessao)
    # a ANP corrige 2026: um valor novo, e a linha do 1-AA-2-RN de maio some
    novo = "\n".join(li for li in PT_NOVO.replace('"186,18"', '"190,00"').split("\n") if "1-AA-2-RN" not in li)
    ind = publicar_copia(sessao, {**POCO, 2026: novo}, ZONAS, gerado_em="2099-01-01T00:00:00Z")
    copia = mcp.CopiaANP(comum, sessao=sessao)
    pend = mpr.pendencias(b, copia.indice())
    assert pend["CAMPO TESTE"]["poco"] == [2026] and pend["CAMPO TESTE"]["zona"] == []
    sessao.pedidos.clear()
    r = mpr.atualizar_campos(b, copia, pend)
    assert r == {"campos": ["CAMPO TESTE"], "falhas": []}
    assert sessao.pedidos == [mcp.PREFIXO + ind["producao_poco"]["2026"]["arquivo"]]
    with b.conexao() as c:
        maio = c.execute("SELECT poco_anp, oleo_m3 FROM producao_poco WHERE periodo = '2026-05'").fetchall()
        assert [tuple(r) for r in maio] == [("1-AA-1-RN", 190.0)]
        assert c.execute("SELECT count(*) FROM producao_poco WHERE periodo < '2016'").fetchone()[0] == 1
    assert mpr.pendencias(b, copia.indice()) == {}
    assert len([n for n in os.listdir(copia.pasta) if n.startswith("producao-poco-2026")]) == 1      # a antiga saiu


def test_arquivo_que_falha_continua_pendente(tmp_path, sessao):
    b, pasta, comum = projeto(tmp_path)
    baixar(b, pasta, comum, sessao)
    ind = publicar_copia(sessao, {**POCO, 2026: PT_NOVO.replace("186,18", "190,00")}, ZONAS, gerado_em="2099-01-01T00:00:00Z")
    del sessao.arquivos[mcp.PREFIXO + ind["producao_poco"]["2026"]["arquivo"]]
    copia = mcp.CopiaANP(comum, sessao=sessao)
    antes = mpr.campo_guardado(b, "Campo Teste")["baixado_em"]
    r = mpr.atualizar_campos(b, copia, mpr.pendencias(b, copia.indice()))
    assert r["campos"] == [] and len(r["falhas"]) == 1
    assert mpr.pendencias(b, copia.indice())["CAMPO TESTE"]["poco"] == [2026]
    assert mpr.campo_guardado(b, "Campo Teste")["baixado_em"] == antes


def test_pendencias_respeitam_o_que_o_projeto_tem(tmp_path, sessao):
    b, _, comum = projeto(tmp_path)
    ind = mcp.CopiaANP(comum, sessao=sessao).indice()
    ind = {**ind, "poco": {a: {**ind["poco"][2015], "ano": a} for a in range(1983, 2028)},
           "zona": {a: {**ind["zona"][2026], "ano": a} for a in range(2014, 2028)}}
    mpr.guardar_campo(b, "Só Ficha", ficha={"nome": "SÓ FICHA"})
    mpr.guardar_campo(b, "Trecho Fechado", periodo_pedido=[2010, 2012], baixado_em="2026-12-01T10:00:00-03:00")
    mpr.guardar_campo(b, "Até Hoje", periodo_pedido=[2025, 2026], anos_lidos=[1990, 1991], zona_pedida=True,
                      baixado_em="2026-12-01T10:00:00-03:00")
    mpr.guardar_campo(b, "Da ANP", periodo_pedido=[2010, 2012], baixado_em="2026-12-01T10:00:00-03:00",
                      anp_em={"poco": {"2011": "2098-01-01T00:00:00Z", "2012": "2001-01-01T00:00:00Z"}})
    p = mpr.pendencias(b, ind)
    assert set(p) == {"TRECHO FECHADO", "ATE HOJE", "DA ANP"}
    assert p["TRECHO FECHADO"]["poco"] == [2010, 2011, 2012] and p["TRECHO FECHADO"]["zona"] == []
    assert p["ATE HOJE"]["poco"] == [1990, 1991, 2025, 2026, 2027] and p["ATE HOJE"]["zona"] == [2025, 2026, 2027]
    assert p["DA ANP"]["poco"] == [2010, 2012]            # 2011 veio da ANP depois da cópia: não volta para trás


def test_indice_guardado_vale_por_um_dia_e_o_estragado_e_recusado(tmp_path, sessao):
    comum = str(tmp_path / "Acervo comum")
    mcp.CopiaANP(comum, sessao=sessao).indice(24)
    sessao.pedidos.clear()
    mcp.CopiaANP(comum, sessao=sessao).indice(24)
    assert sessao.pedidos == []
    c = mcp.CopiaANP(comum, sessao=sessao)
    c.conferir_de_novo()
    c.indice(24)
    assert len(sessao.pedidos) == 1
    bom = json.loads(sessao.arquivos[mcp.PREFIXO + "indice.json"])
    for estrago in ({"formato": 2}, {"gerado_em": "ontem"}, {"producao_zona": None},
                    {"cadastro": {**bom["cadastro"], "arquivo": "../../fora.csv.gz"}},
                    {"cadastro": {**bom["cadastro"], "sha256": "x"}},
                    {"producao_poco": {"2025": bom["producao_poco"]["2026"]}}):
        with pytest.raises(mcp.ErroCopia):
            mcp.ler_indice(json.dumps({**bom, **estrago}).encode())
    with pytest.raises(mcp.ErroCopia):
        mcp.ler_indice(b"<html>")


def test_origem_de_cada_ano_passa_entre_projetos(tmp_path, sessao):
    a, pa, comum = projeto(tmp_path, "a")
    b, pb, _ = projeto(tmp_path, "b")
    baixar(a, pa, comum, sessao, ano_fim=2015)
    mpc.publicar_producao(a, comum)
    time.sleep(1.1)                                       # a data de atualização tem segundos
    baixar(b, pb, comum, sessao, ano_ini=2026)
    mpc.publicar_producao(b, comum)
    mpc.usar_producao(a, comum)
    assert set(mpr.campo_guardado(a, "Campo Teste")["copia"]["poco"]) == {"2015", "2026"}


def test_situacao_em_dia_pela_copia(tmp_path, sessao):
    b, pasta, comum = projeto(tmp_path)
    copia = mcp.CopiaANP(comum, sessao=sessao)
    ind = copia.indice()
    mpo.importar_cadastro(b, mpo.ler_cadastro(csv_exemplo()), "anp:comunidade", ind["cadastro"]["sha256"])
    velho = {**json.loads(b.meta("cadastro_anp")), "importado_em": "2020-01-01T00:00:00-03:00"}
    b.definir_meta("cadastro_anp", json.dumps(velho))
    assert mpc.situacao(b, pasta)["cadastro"]["estado"] == "velha"
    s = mpc.situacao(b, pasta, copia=copia.guardado())
    assert s["cadastro"]["estado"] == "ok" and s["cadastro"]["conferido_em"] and not s["atencao"]
    # a cópia mudou: deixa de estar em dia; um arquivo importado depois dela continua valendo
    b.definir_meta("cadastro_anp", json.dumps({**velho, "copia": "outro"}))
    assert mpc.cadastro_pendente(b, ind) and mpc.situacao(b, pasta, copia=copia.guardado())["atencao"]
    b.definir_meta("cadastro_anp", json.dumps({"fonte": "anp:arquivo:x.csv", "importado_em": "2098-01-01T00:00:00-03:00"}))
    assert not mpc.cadastro_pendente(b, ind)


# ------------------------------------------------------------------ pela ponte
@pytest.fixture
def com_copia(api, monkeypatch):
    """A API com a cópia publicada numa sessão falsa."""
    s = SessaoFalsa()
    publicar_copia(s, POCO, ZONAS, cadastro=csv_exemplo())
    monkeypatch.undo()                                    # tira o "sem internet" da cópia e refaz o resto
    return s


def _ligar(api, monkeypatch, s, tmp_path):
    from conftest import _sem_github
    from ponte import base
    baixar_de_verdade = mcp.CopiaANP._baixar
    monkeypatch.setattr(base, "PASTA_PROJETO", str(tmp_path / "ambiente_teste"))
    _sem_github(monkeypatch)
    monkeypatch.setattr(mcp.CopiaANP, "_baixar", baixar_de_verdade)
    monkeypatch.setattr(requests, "Session", lambda: s)
    assert api.escolher_pasta()["ok"]


def test_conferir_ao_abrir_traz_cadastro_e_producao(api, com_copia, monkeypatch, tmp_path):
    s = com_copia
    _ligar(api, monkeypatch, s, tmp_path)
    r = api.bases_conferir()
    assert r["ok"] and r["cadastro"]["pocos"] > 0 and "producao" not in r        # nenhum campo é escolhido sozinho
    assert json.loads(api._banco.meta("cadastro_anp"))["fonte"] == "anp:comunidade"
    s.pedidos.clear()
    r = api.bases_conferir()
    assert r["ok"] and "cadastro" not in r and s.pedidos == []                   # no mesmo dia, nem pergunta
    assert api.producao_baixar("CAMPO TESTE", "2015-2026")["ok"]
    publicar_copia(s, {**POCO, 2026: PT_NOVO.replace("186,18", "190,00")}, ZONAS, cadastro=csv_exemplo(),
                   gerado_em="2099-01-01T00:00:00Z")
    mcp.CopiaANP(str(tmp_path / "Acervo comum")).conferir_de_novo()
    api._janela.eventos.clear()
    r = api.bases_conferir()
    assert r["producao"] == ["CAMPO TESTE"] and "cadastro" not in r
    avisos = [e for e in api._janela.eventos if e.startswith("basesAtualizando")]
    assert len(avisos) >= 2 and avisos[-1] == 'basesAtualizando({"texto": ""})'
    assert api.bases_situacao()["producao"]["conferido_em"]
    assert "todos_os_campos" not in r                                            # só para quem usa Comparar campos
    assert api.comparacao_baixar_producao()["producao"]["campos"]
    publicar_copia(s, {**POCO, 2026: PT_NOVO.replace("186,18", "195,00")}, ZONAS, cadastro=csv_exemplo(),
                   gerado_em="2099-02-01T00:00:00Z")
    mcp.CopiaANP(str(tmp_path / "Acervo comum")).conferir_de_novo()
    assert api.bases_conferir()["todos_os_campos"] == 1


def test_conferir_desligado_sem_internet_ou_ocupado(api, com_copia, monkeypatch, tmp_path):
    s = com_copia
    assert api.bases_conferir() == {"ok": True}                                  # sem projeto aberto
    _ligar(api, monkeypatch, s, tmp_path)
    assert api.salvar_preferencias({"bases_automaticas": False})["ok"]
    assert api.bases_conferir()["desligado"] and s.pedidos == []
    assert api.bases_situacao()["automatica"] is False
    api.salvar_preferencias({"bases_automaticas": True})
    with api._trava_bases:
        assert api.bases_conferir()["ocupado"]
    guardados, s.arquivos = s.arquivos, {}
    assert api.bases_conferir()["sem_copia"] and api._banco.meta("cadastro_anp") is None
    s.arquivos = guardados
    # "Baixar o cadastro" usa a cópia; sem ela, o site da ANP
    assert api.atualizar_cadastro_anp()["ok"]
    assert json.loads(api._banco.meta("cadastro_anp"))["fonte"] == "anp:comunidade"
    s.arquivos = {}
    monkeypatch.setattr(mpo, "baixar_cadastro", csv_exemplo)
    assert api.atualizar_cadastro_anp()["ok"]
    assert json.loads(api._banco.meta("cadastro_anp"))["fonte"] == "anp:dados-abertos"
    assert not api._trava_bases.locked()
