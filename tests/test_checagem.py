"""Checagem dos poços antes de montar o bloco."""

from __future__ import annotations

import numpy as np
import pytest

from motor import bloco as mbl
from motor import checagem as mck
from motor.banco import Banco
from tests.test_secao import poco


def malha(b, n=4, muda=None):
    """n × n poços com as camadas mergulhando para leste. `muda`: {(i, j): unidades ou None}."""
    ids = []
    for i in range(n):
        for j in range(n):
            t = 300 + 20 * j
            us = [("F", "JANDAI", 10, t), ("F", "ACU", t, t + 300), ("F", "ALAG", t + 300, t + 500)]
            us = (muda or {}).get((i, j), us)
            pid = f"1-M-{i}{j}-RN"
            poco(b, pid, -5.30 + 0.01 * i, -36.80 + 0.01 * j, 50.0, us, 1000)
            ids.append(pid)
    return ids


@pytest.fixture
def banco(tmp_path):
    return Banco(str(tmp_path / "p.sqlite"))


def precisa(r):
    return [a for a in r["avisos"] if a["grupo"] == "precisa"]


def test_pocos_coerentes_nao_pedem_nada(banco):
    ids = malha(banco)
    r = mck.checar(banco, ids)
    assert precisa(r) == [] and r["n_pocos"] == 16


def test_mergulho_forte_nao_vira_desvio():
    x, y = (v.ravel() for v in np.meshgrid(np.arange(5.0), np.arange(5.0)))
    r, _ = mck.desvios(np.c_[x, y], 400 * x)
    assert np.abs(r).max() < 1e-6


def test_topo_fora_do_padrao(banco):
    ids = malha(banco, muda={(1, 1): [("F", "JANDAI", 10, 620), ("F", "ACU", 620, 920), ("F", "ALAG", 920, 990)]})
    ps = precisa(mck.checar(banco, ids))
    assert [(a["tipo"], a["pocos"]) for a in ps] == [("desvio", ["1-M-11-RN"])]
    assert "abaixo" in ps[0]["texto"] and [x["id"] for x in ps[0]["acoes"]] == ["manter", "tirar", "agp"]
    assert ps[0]["acoes"][1]["tirar"] == ["1-M-11-RN"] and len(ps[0]["comparar"]) == 5


def test_ordem_trocada(banco):
    ids = malha(banco, muda={(0, 0): [("F", "ACU", 10, 300), ("F", "JANDAI", 300, 600), ("F", "ALAG", 600, 800)]})
    a = next(x for x in precisa(mck.checar(banco, ids)) if x["tipo"] == "ordem")
    assert a["pocos"] == ["1-M-00-RN"] and set(a["unidades"]) == {"JANDAI", "ACU"}
    inv = next(x for x in a["acoes"] if x["id"] == "inverter")
    assert (inv["bacia"], inv["acima"], inv["abaixo"]) == ("Potiguar", "ACU", "JANDAI")


def test_nome_que_nao_e_formacao(banco):
    ids = malha(banco, muda={(2, 2): [("F", "JANDAI", 10, 340), ("F", "ACU", 340, 640), ("F", "PROFUNDIDADE FINAL", 640, 641)]})
    a = next(x for x in precisa(mck.checar(banco, ids)) if x["tipo"] == "nome")
    assert a["acoes"][0]["acao"] == "tirar" and a["pocos"] == ["1-M-22-RN"]


def test_formacao_nao_descrita_nao_fica_com_espessura_zero(banco):
    ids = malha(banco, muda={(1, 1): [("F", "JANDAI", 10, 320), ("F", "ALAG", 620, 820)]})
    a = next(x for x in mck.checar(banco, ids)["avisos"] if x["tipo"] == "ausente")
    assert a["pocos"] == ["1-M-11-RN"] and a["unidades"] == ["ACU"]
    nd = next(x for x in a["acoes"] if x["id"] == "nao_descrita")["nao_descrita"]
    assert nd == {"ACU": ["1-M-11-RN"]}
    m = mbl.montar(banco, ids, nao_descritas=nd)
    assert m["parametros"]["nao_descritas"]
    esp = {}
    for nome, args in (("some", {}), ("nao", {"nao_descritas": nd})):
        esp[nome] = mbl.montar(banco, ids, **args)["solido"]
    assert esp["some"] != esp["nao"]


def test_poco_desviado_e_sem_topo_sao_so_para_saber(banco):
    ids = malha(banco)
    poco(banco, "1-S-1-RN", -5.295, -36.795, 50.0, [], 900)
    r = mck.checar(banco, [*ids, "1-S-1-RN"])
    assert precisa(r) == [] and [a["pocos"] for a in r["avisos"] if a["tipo"] == "sem_topo"] == [["1-S-1-RN"]]


def test_zonas_nao_passam_pela_checagem(banco):
    with pytest.raises(ValueError):
        mck.checar(banco, [], nivel="zonas")
