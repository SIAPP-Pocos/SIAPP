"""O que ajuda a escolher os poços do bloco no mapa (motor/escolha_pocos.py)."""

from __future__ import annotations

import pytest

from motor import escolha_pocos as mep
from motor import falhas as mfa
from motor.banco import Banco
from tests.test_checagem import malha
from tests.test_secao import poco


@pytest.fixture
def banco(tmp_path):
    return Banco(str(tmp_path / "p.sqlite"))


def test_poco_que_combina_e_poco_que_foge(banco):
    ids = malha(banco, muda={(1, 1): [("F", "JANDAI", 10, 620), ("F", "ACU", 620, 920), ("F", "ALAG", 920, 990)]})
    r = mep.do_bloco(banco, ids)
    bom, ruim = r["pocos"]["1-M-22-RN"], r["pocos"]["1-M-11-RN"]
    assert r["comum"] == 3 and r["comparado"] and bom["n_topos"] == 3 and not bom["poucos"]
    assert ruim["fora"] and ruim["desvio"]["m"] < -200                    # topo mais fundo que o dos vizinhos
    assert not bom["fora"] and abs(bom["desvio"]["m"]) < abs(ruim["desvio"]["m"])


def test_poucos_topos(banco):
    ids = malha(banco, muda={(0, 0): [("F", "JANDAI", 10, 300)]})
    r = mep.do_bloco(banco, ids)["pocos"]
    assert r["1-M-00-RN"]["poucos"] and r["1-M-00-RN"]["n_topos"] == 1 and not r["1-M-01-RN"]["poucos"]


def test_poucos_pocos_nao_tem_com_que_comparar(banco):
    ids = malha(banco, n=2)
    r = mep.do_bloco(banco, ids)
    assert all(p["desvio"] is None and not p["fora"] for p in r["pocos"].values())
    assert mep.do_bloco(banco, [])["pocos"] == {} and mep.vizinhos(banco, [])["pocos"] == {}


def test_acima_do_limite_nao_compara(banco, monkeypatch):
    ids = malha(banco)
    monkeypatch.setattr(mep, "MAX_CONTA", 10)
    r = mep.do_bloco(banco, ids)
    assert not r["comparado"] and len(r["pocos"]) == 16 and "n_topos" not in r["pocos"][ids[0]]


def test_vizinhos_com_e_sem_topos(banco, monkeypatch):
    ids = malha(banco)
    poco(banco, "1-PERTO-1-RN", -5.255, -36.785, 50.0, [("F", "ACU", 340, 600)], 700)
    poco(banco, "1-SEM-1-RN", -5.285, -36.785, 50.0, [], 700)
    poco(banco, "1-OUTRA-1-RN", -6.9, -36.785, 50.0, [("F", "ACU", 340, 600)], 700)
    v = mep.vizinhos(banco, ids)
    assert set(v["pocos"]) == {"1-PERTO-1-RN", "1-SEM-1-RN"} and v["a_mais"] == 0
    assert v["pocos"]["1-PERTO-1-RN"]["n_topos"] == 1 and not v["pocos"]["1-SEM-1-RN"].get("n_topos")
    monkeypatch.setattr(mep, "MAX_VIZINHOS", 1)
    assert mep.vizinhos(banco, ids)["a_mais"] == 1 and list(mep.vizinhos(banco, ids)["pocos"]) == ["1-SEM-1-RN"]


def test_apoio_da_falha_so_no_lado_com_o_minimo():
    import numpy as np
    pts = np.array([[-1, 0], [-1, 1], [-1, 2], [1, 0], [1, 1], [1, 2], [2, 1], [90, 90]], float)
    f = {"pts": np.array([[0, -5], [0, 8]], float)}
    lado = mfa._lado_de(f, pts)
    n = [int((lado > 0).sum()), int((lado < 0).sum())]
    ids = list("abcdefgh")
    r = mfa.com_apoio([{"pocos": n, "lado_de": lado}, {"pocos": [2, 4], "lado_de": lado}, {"pocos": n}], ids)
    assert sorted(n) == [3, 4] and lado[-1] == 0 and r[0]["apoio"] == ["a", "b", "c"] and r[1]["apoio"] == r[2]["apoio"] == []
    assert "lado_de" not in r[0]
