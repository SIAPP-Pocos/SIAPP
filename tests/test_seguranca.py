"""Regras de segurança (1.6.1): limites de pacote e de base comunitária, ZIP, política de conteúdo da tela."""
import base64
import hashlib
import io
import json
import re
import sqlite3
import zipfile
from pathlib import Path

import pytest
from base_util import montar_base
from motor import banco as mb
from motor import comunidade as mc
from motor import seguranca as mseg

RAIZ = Path(__file__).resolve().parent.parent
AUTOR = {"nome": "Ana Teste", "instituicao": "UFAL"}


def _pacote(**extra):
    p = {"formato": mc.FORMATO, "versao_formato": mc.VERSAO_FORMATO, "id": "pacote-teste-1", "licenca": mc.LICENCA,
         "criado_em": "2026-12-02T10:00:00", "autor": dict(AUTOR),
         "vocabulario": {"palavras": [], "correcoes": [], "manter_original": []},
         "fatos": [], "apelidos": [], "interpretacoes": []}
    p.update(extra)
    return p


def test_pacote_com_formato_ou_tamanho_absurdo_e_recusado():
    assert mc.validar_pacote(_pacote()) == []
    assert "formato inválido" in mc.validar_pacote(_pacote(fatos="não é lista"))[0]
    assert "formato inválido" in mc.validar_pacote(_pacote(vocabulario=["x"]))[0]
    muitos = [{"de": f"palavra{i}", "para": f"palavra{i}x"} for i in range(mc.ITENS_MAX + 1)]
    assert "itens demais" in mc.validar_pacote(_pacote(vocabulario={"correcoes": muitos}))[0]
    longa = "a" * (mc.PALAVRA_MAX + 1)
    assert mc.validar_pacote(_pacote(vocabulario={"palavras": [longa]}))
    assert mc.validar_pacote(_pacote(vocabulario={"palavras": [{"x": 1}]}))
    assert mc.validar_pacote(_pacote(vocabulario={"correcoes": [{"de": "abcd", "para": ["lista"]}]}))
    fato = {"id": "f1", "poco": "7-GMR-13-RN", "tipo": "observacao", "valor": "x" * (mc.TEXTO_MAX + 1)}
    assert "longo demais" in " ".join(mc.validar_pacote(_pacote(fatos=[fato])))
    assert mc.validar_pacote(_pacote(fatos=["texto solto"]))
    assert mc.validar_pacote(_pacote(fatos=[{**fato, "valor": "9,2", "prof_topo": True}]))   # booleano não é número
    assert mc.validar_pacote(_pacote(autor={"nome": ["lista"]}))
    assert mc.validar_pacote(_pacote(apelidos=[{"apelido": "GMR13"}]))


def test_pacote_grande_demais_nem_e_lido(tmp_path, monkeypatch):
    monkeypatch.setattr(mc, "PACOTE_MAX_BYTES", 1000)
    f = tmp_path / "grande.json"
    f.write_text(json.dumps(_pacote(fatos=[{"id": f"f{i}", "poco": "X", "tipo": "observacao"} for i in range(200)])))
    with pytest.raises(mc.ErroComunidade, match="passa de"):
        mc.ler_pacote(str(f))


def test_base_com_gatilho_ou_visao_e_recusada(tmp_path):
    for extra in ("CREATE TRIGGER t AFTER INSERT ON meta BEGIN DELETE FROM meta; END;",
                  "CREATE VIEW v AS SELECT * FROM meta;"):
        caminho = tmp_path / f"b{len(extra)}.sqlite"
        montar_base(str(caminho), [])
        c = sqlite3.connect(caminho)
        c.executescript(extra)
        c.close()
        with pytest.raises(mc.ErroComunidade, match="gatilhos ou visões"):
            mc.aplicar_base(mb.Banco(str(tmp_path / "alvo.sqlite")), str(caminho))
    sem_tabela = tmp_path / "sem.sqlite"
    c = sqlite3.connect(sem_tabela)
    c.execute("CREATE TABLE meta (chave TEXT, valor TEXT)")
    c.close()
    with pytest.raises(mc.ErroComunidade, match="não é uma base"):
        mc.aplicar_base(mb.Banco(str(tmp_path / "alvo2.sqlite")), str(sem_tabela))


def test_base_aplica_so_as_linhas_validas_e_conta_as_recusadas(tmp_path):
    bons = _pacote(vocabulario={"palavras": ["Açu"], "correcoes": [{"de": "BARIGIRAS", "para": "BARREIRAS"}],
                                "manter_original": []},
                   fatos=[{"id": "f-bom", "poco": "7-GMR-13-RN", "tipo": "topo_formacao", "nome": "Açu",
                           "prof_topo": 1312.0}])
    caminho = tmp_path / "base.sqlite"
    montar_base(str(caminho), [bons])
    c = sqlite3.connect(caminho)
    c.executemany("INSERT INTO vocab VALUES (?, ?, ?, 'x', 'p')", [
        ("correcao", "e", "apagado", ), ("correcao", "a" * 200, "b"), ("palavra", "", None)])
    c.execute("INSERT INTO fatos (id, poco, tipo, prof_topo, caixa) VALUES ('f-ruim', 'X', 'tipo_inventado', 1, NULL)")
    c.execute("INSERT INTO fatos (id, poco, tipo, prof_topo, caixa) VALUES ('f-caixa', 'X', 'observacao', 1, '\"x\"')")
    c.execute("INSERT INTO fatos (id, poco, tipo, valor) VALUES ('f-longo', 'X', 'observacao', ?)", ("v" * 5000,))
    c.execute("INSERT INTO apelidos VALUES (?, 'X', 'p')", ("z" * 500,))
    c.commit()
    c.close()
    alvo = mb.Banco(str(tmp_path / "alvo.sqlite"))
    r = mc.aplicar_base(alvo, str(caminho))
    assert r["fatos"] == 1 and r["vocabulario"] == 2 and r["recusados"] == 7
    assert [f["id"] for f in alvo.fatos()] == ["f-bom"]
    assert alvo.vocab_efetivo()["correcoes"] == {"BARIGIRAS": "BARREIRAS"}


def test_zip_com_limites():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("a.shp", b"0" * 5000)
        z.writestr("b.dbf", b"1" * 5000)
        z.writestr("leia.txt", b"x")
    z = zipfile.ZipFile(io.BytesIO(buf.getvalue()))
    assert set(mseg.ler_zip(z, lambda n: n.endswith((".shp", ".dbf")))) == {"a.shp", "b.dbf"}
    with pytest.raises(mseg.ZipGrandeDemais, match="descompactado"):
        mseg.ler_zip(z, max_item=4000)
    with pytest.raises(mseg.ZipGrandeDemais, match="descompactado"):
        mseg.ler_zip(z, max_total=8000)
    with pytest.raises(mseg.ZipGrandeDemais, match="arquivos demais"):
        mseg.ler_zip(z, max_arquivos=2)


def test_politica_de_conteudo_da_tela():
    """A tela só roda script do próprio SIAPP; o hash do importmap no CSP tem de bater com o importmap."""
    html = (RAIZ / "ui" / "index.html").read_text(encoding="utf-8")
    csp = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)"', html).group(1)
    regras = {r.split()[0]: r.split()[1:] for r in (x.strip() for x in csp.split(";")) if r}
    assert regras["default-src"] == ["'self'"] and regras["object-src"] == ["'none'"]
    assert "'unsafe-inline'" not in regras["script-src"]
    importmap = re.search(r'<script type="importmap">(.*?)</script>', html, re.S).group(1)
    h = base64.b64encode(hashlib.sha256(importmap.encode()).digest()).decode()
    assert f"'sha256-{h}'" in regras["script-src"]
    # nenhum script em linha nem atributo on… no HTML (seriam bloqueados): lido por um leitor de HTML, não por regex
    from html.parser import HTMLParser

    class Leitor(HTMLParser):
        def __init__(self):
            super().__init__()
            self.em_linha, self.eventos = [], []

        def handle_starttag(self, tag, attrs):
            d = dict(attrs)
            if tag == "script" and "src" not in d and d.get("type") != "importmap":
                self.em_linha.append(self.getpos())
            self.eventos += [(tag, k) for k, _ in attrs if k.startswith("on")]

    leitor = Leitor()
    leitor.feed(html)
    assert leitor.em_linha == [] and leitor.eventos == []


def test_pacote_nao_leva_caminho_do_computador(api, tmp_path):
    """O pacote enviado à comunidade cita o documento pelo endereço no REATE, nunca pela pasta local (que pode ter o
    nome de usuário do Windows)."""
    from test_layout import _documento
    api.escolher_pasta()
    rel = _documento(api, tmp_path, "7-GMR-13-RN", "a.pdf", ["Topo da Formacao Acu a 1312 m no poco de teste"])
    api._banco.registrar_arquivo(rel, tipo="documento", bytes_=10)
    r = api.salvar_fato_pagina(rel, 1, {"tipo": "topo_formacao", "poco": "7-GMR-13-RN", "nome": "Açu",
                                        "prof_topo": "1312", "caixa": [0.1, 0.1, 0.3, 0.12]})
    assert r["ok"], r
    p = mc.montar_pacote(api._banco, AUTOR, "1.6.1")
    texto = json.dumps(p, ensure_ascii=False)
    assert p["fatos"] and api._projeto.pasta not in texto and str(tmp_path) not in texto
    assert "bruto/" not in texto


def test_endereco_com_truques_nao_passa():
    p = ("https://github.com/SIAPP-Pocos/SIAPP/releases/download/",)
    assert mseg.url_permitida(p[0] + "v1.7.0/SIAPP-1.7.0-instalador.exe", p)
    for ruim in (p[0] + "../../../../evil/r/releases/download/v9/SIAPP-9.0.0-instalador.exe",
                 p[0] + "v1/./x", p[0] + "%2e%2e/evil", p[0] + "v1/x?y=1", p[0] + "v1\\x",
                 "https://github.com@evil.example/SIAPP-Pocos/SIAPP/releases/download/x", "http://github.com/x"):
        assert not mseg.url_permitida(ruim, p), ruim


def test_base_nao_toma_o_lugar_de_um_dado_seu(tmp_path):
    p = _pacote(fatos=[{"id": "f-meu", "poco": "7-GMR-13-RN", "tipo": "topo_formacao", "nome": "Açu (base)",
                        "prof_topo": 999.0}])
    caminho = tmp_path / "base.sqlite"
    montar_base(str(caminho), [p])
    alvo = mb.Banco(str(tmp_path / "alvo.sqlite"))
    alvo.salvar_fato({"id": "f-meu", "poco_id": "7-GMR-13-RN", "tipo": "topo_formacao", "nome": "Açu",
                      "prof_topo": 1312.0, "origem": "local"})
    mc.aplicar_base(alvo, str(caminho))
    f = alvo.fatos()[0]
    assert f["nome"] == "Açu" and f["origem"] == "local"
    mc.aplicar_base(alvo, str(caminho))                                   # e a base seguinte não o apaga
    assert [x["nome"] for x in alvo.fatos()] == ["Açu"]


def test_pacote_com_fonte_ou_interpretacao_mal_formada():
    fato = {"id": "f1", "poco": "X", "tipo": "observacao"}
    assert mc.validar_pacote(_pacote(fatos=[{**fato, "fonte": {"caixa": "texto", "pagina": 1}}]))
    assert mc.validar_pacote(_pacote(fatos=[{**fato, "fonte": {"pagina": "1"}}]))
    assert not mc.validar_pacote(_pacote(fatos=[{**fato, "fonte": {"caixa": [0.1, 0.2, 0.3, 0.4], "pagina": 2}}]))
    from motor import biblioteca as mbib
    base = {"id": "interp-12345", "poco": "X", "intervalos": [{"nome": "A", "topo": 1.0, "base": 2.0}],
            "parametros": {}}
    assert mbib.validar(base) == []
    for ruim in ({"metodos": ["x"]}, {"arquivo": "texto"}, {"poco": ["X"]}, {"criado_em": 5},
                 {"intervalos": ["x"]}, {"curvas_usadas": {"gr": {"mnemonico": 1}}}, {"passo_m": 1e9}):
        assert mbib.validar({**base, **ruim}), ruim


def test_tipo_com_macro_so_abre_com_a_marca(tmp_path, monkeypatch):
    import sys
    xls, pdf = tmp_path / "a.xls", tmp_path / "a.pdf"
    xls.write_bytes(b"x")
    pdf.write_bytes(b"x")
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(mseg, "tem_marca_da_internet", lambda c: False)
    monkeypatch.setattr(mseg, "marcar_vindo_da_internet", lambda c, o: False)   # disco que não aceita a marca
    with pytest.raises(PermissionError, match="macros"):
        mseg.preparar_baixado(str(xls), "https://reate.cprm.gov.br/arquivos")
    mseg.preparar_baixado(str(pdf), "https://reate.cprm.gov.br/arquivos")         # PDF abre
    assert not mseg.pode_abrir("pagina.html") and mseg.pode_abrir("memoria.html", proprio=True)
    assert not mseg.pode_abrir("dados.xml") and not mseg.pode_abrir("figura.svg")
