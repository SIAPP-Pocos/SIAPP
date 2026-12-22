"""Intervalo-alvo com o que o documento diz dele: validação, gravação, banco antigo e contribuição."""
import sqlite3

import pytest

from motor import banco as mb
from motor import comunidade as mc
from motor import consolidado as mco
from motor import intervalo as miv

DIGITADO = {"grupo": " Brotas ", "formacao": "Sergi", "espessura_m": "12,5", "porosidade_pct": "21,5",
            "swm_pct": "35 %", "fluido": "óleo"}
LIMPO = {"grupo": "Brotas", "formacao": "Sergi", "espessura_m": 12.5, "porosidade_pct": 21.5, "swm_pct": 35.0,
         "fluido": "óleo"}
LINHA = "Grupo: Brotas · Formação: Sergi · Espessura: 12,5 m · Porosidade efetiva: 21,5% · Swm: 35% · Fluido: óleo"


def test_validar_limpa_e_ignora_vazios():
    assert miv.validar(DIGITADO, 1000, 1020) == LIMPO
    assert miv.texto(LIMPO) == LINHA
    assert miv.validar({"grupo": " ", "swm_pct": ""}) is None and miv.validar(None) is None
    assert miv.validar({"swm_pct": "0"}) == {"swm_pct": 0.0} and miv.texto({"swm_pct": 0.0}) == "Swm: 0%"
    assert miv.validar({"porosidade_pct": "0,5%"}) == {"porosidade_pct": 0.5}


@pytest.mark.parametrize("dados, aviso", [
    ({"porosidade_pct": "0,21"}, "digite 21;"), ({"swm_pct": "135"}, "0 a 100"), ({"swm_pct": "-3"}, "0 a 100"),
    ({"porosidade_pct": "abc"}, "número"), ({"swm_pct": "nan"}, "número"), ({"espessura_m": "0"}, "maior que zero"),
    ({"espessura_m": "40"}, "topo e a base"), ({"fluido": "x" * 121}, "longo demais")])
def test_validar_recusa(dados, aviso):
    with pytest.raises(miv.ErroDetalhes, match=aviso):
        miv.validar(dados, 1000, 1020)


def _guardar(b, **extra):
    return b.salvar_fato({"poco_id": "7-GMR-13-RN", "tipo": "intervalo_alvo", "nome": "Reservatório A",
                          "prof_topo": 1000, "prof_base": 1020, "detalhes": LIMPO, **extra})


def test_banco_e_dados_consolidados(tmp_path):
    b = mb.Banco(str(tmp_path / "a.sqlite"))
    assert b.fato(_guardar(b))["detalhes"] == LIMPO
    with b.conexao() as c:
        itens = mco._linhas(c, {"tipo": "fato", "args": ("intervalo_alvo",)}, "7-GMR-13-RN")
    assert LINHA in itens[0]["detalhe"]


def test_banco_de_versao_anterior_ganha_a_coluna(tmp_path):
    arq = str(tmp_path / "antigo.sqlite")
    c = sqlite3.connect(arq)
    c.execute("CREATE TABLE meta (chave TEXT PRIMARY KEY, valor TEXT)")
    for sql in mb.MIGRACOES[:12]:
        c.executescript(sql)
    c.execute("INSERT INTO meta VALUES ('versao_esquema', '12')")
    c.execute("INSERT INTO fatos(id, poco_id, tipo, nome, prof_topo, prof_base, criado_em, origem) "
              "VALUES ('f1', 'P', 'intervalo_alvo', 'Antigo', 10, 20, '2026-12-01', 'local')")
    c.commit()
    c.close()
    f = mb.Banco(arq).fato("f1")
    assert f["nome"] == "Antigo" and f["detalhes"] is None


def test_contribuicao_leva_na_observacao(tmp_path):
    b = mb.Banco(str(tmp_path / "a.sqlite"))
    _guardar(b, observacao="tabela 3")
    p = mc.montar_pacote(b, {"nome": "Fulana"}, "1.9.0")
    assert mc.validar_pacote(p) == []
    assert p["fatos"][0]["observacao"] == f"tabela 3 · {LINHA}" and "detalhes" not in p["fatos"][0]
    outro = mb.Banco(str(tmp_path / "b.sqlite"))
    mc.importar(outro, p)
    assert LINHA in outro.fatos()[0]["observacao"]
