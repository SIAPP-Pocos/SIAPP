"""Ficha da bacia: juntar nomes, tirar o que não é formação, ordem escolhida e o efeito no bloco e na seção."""

from __future__ import annotations

import pytest

from motor import bloco as mbl
from motor import checagem as mck
from motor import ficha_bacia as mfb
from motor import secao as msc
from motor.banco import Banco
from tests.test_secao import poco

B = "Potiguar"


def u(ch, topo, base, nome=None):
    return {"chave": ch, "nome": nome or ch, "topo": topo, "base": base, "cota_topo": -topo, "cota_base": -base,
            "base_atingida": True}


@pytest.fixture
def banco(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    # uma malha de poços; o último escreve "BARREIRA" no lugar de "BARREIRAS"
    for i in range(6):
        nome = "BARREIRA" if i == 5 else "BARREIRAS"
        poco(b, f"1-F-{i}-RN", -5.30 + 0.01 * (i % 3), -36.80 + 0.01 * (i // 3), 50.0,
             [("F", nome, 5, 100), ("F", "JANDAI", 100, 300 + 5 * i), ("F", "ACU", 300 + 5 * i, 600)], 600)
    return b


def test_nome_parecido():
    assert mfb.parecidos("FM JANDAÍRA", "Formação Jandaíra")
    assert mfb.parecidos("Fm BARREIRA", "Barreiras")
    assert not mfb.parecidos("Açu 1", "Açu 2") and not mfb.parecidos("Açu", "Alagamar")
    assert not mfb.parecidos("", "Açu")


def test_juntar_segue_ate_o_destino_final(banco):
    mfb.mudar(banco, B, "juntar", de=["A"], em="B", nome="Bê")
    f = mfb.mudar(banco, B, "juntar", de=["B"], em="C", nome="Cê")
    assert f["juntar"] == {"A": {"em": "C", "nome": "Cê"}, "B": {"em": "C", "nome": "Cê"}}
    assert mfb.mudar(banco, B, "separar", de=["A"])["juntar"] == {"B": {"em": "C", "nome": "Cê"}}
    assert mfb.ler(banco, "Sergipe") == mfb._limpa({})                 # cada bacia com a sua ficha


def test_aplicar_junta_seguidas_e_tira_o_que_nao_e_formacao():
    f = mfb._limpa({"juntar": {"POJ": {"em": "ILHAS", "nome": "Ilhas"}, "MAR": {"em": "ILHAS", "nome": "Ilhas"}},
                    "fora": ["FINAL"]})
    r = mfb.aplicar([u("POJ", 0, 100), u("MAR", 100, 250), u("CAND", 250, 400), u("FINAL", 400, 401)], f)
    assert [(x["chave"], x["topo"], x["base"]) for x in r] == [("ILHAS", 0, 250), ("CAND", 250, 400)]
    assert r[-1]["base_atingida"] is False                             # o poço parou dentro da última formação


def test_mudanca_desconhecida(banco):
    with pytest.raises(ValueError):
        mfb.mudar(banco, B, "apagar_tudo")


def test_sugere_o_mesmo_lugar_na_coluna():
    cols = {f"a{i}": [u("SS", 0, 100), u("ILHAS", 100, 300), u("CAND", 300, 400)] for i in range(5)}
    cols |= {f"b{i}": [u("SS", 0, 100), u("POJ", 100, 200), u("MAR", 200, 300), u("CAND", 300, 400)] for i in range(5)}
    s = mfb.sugestoes(cols)
    assert [x["tipo"] for x in s] == ["lateral"]
    assert {*s[0]["de"], s[0]["em"]} == {"ILHAS", "POJ", "MAR"} or s[0]["em"] == "ILHAS"
    assert mfb.sugestoes(cols, {"separados": [s[0]["id"]]}) == []      # recusada: não pergunta de novo


def test_vale_no_bloco_e_na_secao(banco):
    ids = [f"1-F-{i}-RN" for i in range(6)]
    antes = mbl.montar(banco, ids)
    assert {"BARREIRA", "BARREIRAS"} <= {x["chave"] for x in antes["superficies"]}
    s = mfb.sugestoes({p: x["unidades"] for p, x in ((p["id"], p) for p in mck._colunas(banco, ids, "formacoes", {})[0])})
    assert [(x["tipo"], x["de"], x["em"]) for x in s] == [("nome", ["BARREIRA"], "BARREIRAS")]
    mfb.mudar(banco, B, "juntar", de=["BARREIRA"], em="BARREIRAS", nome="Barreiras")
    depois = mbl.montar(banco, ids)
    assert "BARREIRA" not in {x["chave"] for x in depois["superficies"]}
    assert any("Pela sua ficha da bacia" in a for a in depois["avisos"])
    sec = msc.montar(banco, ids)
    assert "BARREIRA" not in {x["chave"] for x in sec["legenda"]}


def test_ordem_escolhida_vence_a_maioria(banco):
    ids = [f"1-F-{i}-RN" for i in range(6)]
    mfb.mudar(banco, B, "ordem", acima="ACU", abaixo="JANDAI")
    ordem = [x["chave"] for x in mbl.montar(banco, ids)["superficies"]]
    assert ordem.index("ACU") < ordem.index("JANDAI")
    mfb.mudar(banco, B, "sem_ordem", acima="ACU", abaixo="JANDAI")
    ordem = [x["chave"] for x in mbl.montar(banco, ids)["superficies"]]
    assert ordem.index("ACU") > ordem.index("JANDAI")


def test_ficha_mostra_a_coluna_e_o_que_falta(banco):
    f = mck.ficha(banco, B)
    assert f["n_pocos"] == 6 and f["n_contrarios"] == 0
    assert {x["chave"]: x["pocos"] for x in f["coluna"]} == {"BARREIRAS": 5, "BARREIRA": 1, "JANDAI": 6, "ACU": 6}
    mfb.mudar(banco, B, "juntar", de=["BARREIRA"], em="BARREIRAS", nome="Barreiras")
    mfb.mudar(banco, B, "tirar", chave="ACU")
    f = mck.ficha(banco, B)
    assert {x["chave"]: x["pocos"] for x in f["coluna"]} == {"BARREIRAS": 6, "JANDAI": 6}
    assert f["sugestoes"] == [] and f["juntadas"][0]["de"] == "BARREIRA" and f["de_fora"][0]["chave"] == "ACU"
