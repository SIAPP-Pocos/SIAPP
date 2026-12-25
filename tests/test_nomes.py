"""Nome das unidades do AGP: seguro, sugerido e escolhido pela pessoa, bacia por bacia."""
import json

import pytest

from motor import agp, nomes, secao, topos
from motor.banco import Banco


@pytest.fixture
def dic(tmp_path):
    p = tmp_path / "e.json"
    p.write_text(json.dumps({"fontes": {"livro": "Livro.", "leitura": "Fica sempre dentro da Alfa."}, "unidades": [
        {"sigla": "ALFA", "codigos": ["100000"], "nome": "Alfa Bela", "nivel": "Formação", "fonte": "livro"},
        {"sigla": "ALF-1", "codigos": ["100001"], "nome": "Alfa 1", "nivel": "Camadas", "fonte": "leitura", "sugestao": True}]}),
        encoding="utf-8")
    return str(p)


@pytest.fixture
def banco(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    with b.conexao() as c:
        for bacia, pid in (("Norte", "1-N-1-RN"), ("Sul", "1-S-1-RS")):
            c.execute("INSERT INTO pocos (id, bacia, formacao_final) VALUES (?, ?, ?)", (pid, bacia, "Pimenteiras"))
            us = [("ALFA", "100000", "F"), ("ALF-1", "100001", "C"), ("PIMENT", "", "F"), ("XYZ", "", "M")]
            c.execute("INSERT INTO agp (bacia, caminho, poco_id, dados) VALUES (?, ?, ?, ?)", (bacia, "/" + pid, pid, json.dumps(
                {"unidades": [{"tip": "L", "sigla": s, "codigo": k, "nome": s} for s, k, _ in us]})))
            c.executemany("INSERT INTO agp_unidades (bacia, caminho, poco_id, ordem, tip, sigla, codigo, nivel, nome, topo) "
                          "VALUES (?, ?, ?, ?, 'L', ?, ?, ?, ?, ?)",
                          [(bacia, "/" + pid, pid, k, s, cod, nv, s, 100.0 * k) for k, (s, cod, nv) in enumerate(us)])
    return b


def _nomes(b, pid):
    return {u["sigla"]: u["nome"] for u in agp.unidades_do_poco(b, pid)}


def test_so_o_nome_seguro_aparece_sozinho(banco, dic):
    agp.atualizar_nomes(banco, nomes.do_projeto(banco, dic))
    assert _nomes(banco, "1-N-1-RN") == {"ALFA": "Alfa Bela", "ALF-1": "ALF-1", "PIMENT": "PIMENT", "XYZ": "XYZ"}
    p = {x["sigla"]: x for x in nomes.pendentes(banco, "Norte", dic)}
    assert set(p) == {"ALF-1", "PIMENT", "XYZ"}
    assert (p["ALF-1"]["sugestao"], p["ALF-1"]["porque"]) == ("Alfa 1", "Fica sempre dentro da Alfa.")
    # sigla que o dicionário não conhece: a formação do cadastro da mesma bacia que ela abrevia
    assert p["PIMENT"]["sugestao"] == "Pimenteiras" and "cadastro da ANP" in p["PIMENT"]["porque"]
    assert p["XYZ"]["sugestao"] == ""


def test_escolha_vale_so_na_bacia_e_da_para_desfazer(banco, dic):
    nomes.escolher(banco, "Norte", {"ALF-1": "Alfa 1", "xyz": "  Xis   Ypsilon ", "PIMENT": "", "ALFA": "Alfa Velha"}, dic)
    assert _nomes(banco, "1-N-1-RN") == {"ALFA": "Alfa Velha", "ALF-1": "Alfa 1", "PIMENT": "PIMENT", "XYZ": "Xis Ypsilon"}
    assert _nomes(banco, "1-S-1-RS")["ALF-1"] == "ALF-1"
    assert nomes.pendentes(banco, "Norte", dic) == [] and len(nomes.pendentes(banco, "Sul", dic)) == 3
    dados = agp.do_poco(banco, "1-N-1-RN")[0]["dados"]["unidades"]
    assert [u["nome"] for u in dados] == ["Alfa Velha", "Alfa 1", "PIMENT", "Xis Ypsilon"]
    # o que a seção e o bloco leem, e o casamento com o nome das outras fontes
    n = nomes.do_projeto(banco, dic)
    assert secao._normalizar({"bacia": "Norte", "tip": "L", "nivel": "M", "sigla": "XYZ", "codigo": "", "nome": "XYZ"}, n)["nome"] == "Xis Ypsilon"
    assert topos.chave_de("Fm. Xis Ypsilon", topos.mapa_siglas(n))[0] == "XYZ"
    nomes.escolher(banco, "Norte", {"ALFA": None, "XYZ": None}, dic)
    assert _nomes(banco, "1-N-1-RN")["ALFA"] == "Alfa Bela" and _nomes(banco, "1-N-1-RN")["XYZ"] == "XYZ"


def test_abreviacoes_seguem_a_regra_do_agp():
    assert nomes.abreviacoes("Pimenteiras") == {"PIMENT"} and nomes.abreviacoes("Coqueiro Seco") == {"COQSEC"}
    assert "MORCHA" in nomes.abreviacoes("Morro do Chaves") and nomes.abreviacoes("Açu") == {"ACU"} and nomes.abreviacoes("") == set()
