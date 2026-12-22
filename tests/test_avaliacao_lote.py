"""Avaliação de formação em vários poços de uma vez (1.9)."""
import csv
import json
import os

import pytest

from motor import avaliacao as mav
from motor import avaliacao_lote as mlo
from motor import perfis as mpf
from test_avaliacao import RAIZ, las_reservatorio


@pytest.fixture
def cl():
    return mpf.Classificador(mpf.ler_familias(os.path.join(RAIZ, "recursos", "mnemonicos.json")))


@pytest.fixture
def item(tmp_path, cl):
    def fazer(poco, topo=1005, base=1035, **extra):
        f = tmp_path / f"{poco}.las"
        las_reservatorio(f)
        cache = str(tmp_path / "cache" / poco)
        curvas = mlo.curvas_do_arquivo(mpf.inventariar(str(f), cl, cache), cl)
        return {"poco": poco, "rel": f"bruto/x/{poco}/{poco}.las", "sha256": poco, "cache": cache, "curvas": curvas,
                "intervalos": [{"nome": "Formação Açu", "topo": topo, "base": base, "origem": "AGP"}], **extra}
    return fazer


def test_tabela_com_registro_por_poco(tmp_path, item):
    pasta = str(tmp_path / "execucoes")
    visto = []
    r = mlo.rodar([item("A"), item("B", rw="0,06"), item("C", topo=3000, base=3010)],
                  {"gr_limpo": "5", "gr_argila": "10"}, pasta, progresso=lambda k, n, p: visto.append((k, n, p)))
    assert visto == [(0, 3, "A"), (1, 3, "B"), (2, 3, "C")]
    a, b = r["linhas"]
    assert (a["poco"], b["poco"]) == ("A", "B") and a["net_pay_m"] == pytest.approx(10, abs=0.5)
    assert a["gr_limpo"] == 30 and a["gr_argila"] == 120                       # do poço, não o que estava no formulário
    assert (a["rw"], a["rw_origem"], b["rw"], b["rw_origem"]) == (0.05, "padrao", 0.06, "digitado")
    assert r["rw_de_partida"] == ["A"] and not any("Rw" in x for x in a["avisos"])
    assert [f["poco"] for f in r["falhas"]] == ["C"] and "fora da profundidade" in r["falhas"][0]["motivo"]
    regs = mav.execucoes(pasta)                                                # cada poço tem a sua avaliação
    assert {x["poco"] for x in regs} == {"A", "B"} and all(x["lote"] == r["id"] for x in regs)
    assert mlo.lotes(pasta)[0] == json.loads(json.dumps(r))
    m = r["medias"][0]
    assert m["pocos"] == 2 and m["phi_media_pay"] == pytest.approx(0.2)
    assert a["sw_media_pay"] < m["sw_media_pay"] < b["sw_media_pay"]


def test_medias_ponderadas():
    def ln(poco, pay, phi, sw, res=10.0, dados=20.0):
        return {"poco": poco, "nome": "Açu", "formacao": "agp:acu", "bruto_m": 20.0, "com_dados_m": dados, "reservatorio_m": res,
                "net_pay_m": pay, "phi_media_pay": phi, "sw_media_pay": sw, "hpv_m": 1.0}
    m = mlo.medias([ln("A", 30.0, 0.1, 0.2), ln("B", 10.0, 0.3, 0.6, res=5.0), ln("C", 0.0, None, None)])[0]
    assert m["net_pay_m"] == pytest.approx(13.33) and m["pocos"] == 3 and m["com_pay"] == 2
    assert m["phi_media_pay"] == pytest.approx((30 * 0.1 + 10 * 0.3) / 40)
    assert m["sw_media_pay"] == pytest.approx((3 * 0.2 + 3 * 0.6) / 6)
    assert m["ntg"] == pytest.approx(25 / 60, abs=1e-4)
    vazio = mlo.medias([ln("C", 0.0, None, None)])[0]
    assert vazio["phi_media_pay"] is None and vazio["sw_media_pay"] is None


def test_cancelar_guarda_o_que_ja_foi_feito(tmp_path, item):
    feitos = []
    r = mlo.rodar([item("A"), item("B")], {}, str(tmp_path / "ex"), progresso=lambda k, n, p: feitos.append(p),
                  cancelar=lambda: len(feitos) >= 1)
    assert r["cancelado"] and [x["poco"] for x in r["linhas"]] == ["A"]
    assert len(mlo.lotes(str(tmp_path / "ex"))) == 1


def test_formacoes_agp_e_marcadas_a_mao_nao_se_misturam():
    agp = {"nome": "Formação Açu", "origem": "AGP"}
    f = mlo.formacoes({"A": [agp, {"nome": "Açu", "origem": "SIAPP"}], "B": [agp], "C": [{"nome": "Fm. AÇU", "origem": "SIAPP"}],
                       "D": [agp, {"nome": "Grupo Açu", "origem": "AGP"}, {"nome": " ", "origem": "SIAPP"}]})
    assert [(x["nome"], x["origem"], x["pocos"]) for x in f] == [("Formação Açu", "AGP", 3), ("Fm. AÇU", "SIAPP", 2),
                                                                 ("Grupo Açu", "AGP", 1)]


def test_escolha_do_arquivo():
    c = {"GR": 1, "RT": 1, "RHOB": 1}
    i = [{"prof_topo": 1000, "prof_base": 1100}]

    def arq(rel, topo, base, curvas=c):
        return {"rel": rel, "topo": topo, "base": base, "curvas": curvas, "falta": mlo.serve(curvas)}
    assert mlo.melhor_arquivo([arq("raso", 0, 1050), arq("todo", 900, 1200)], i) == "todo"
    assert mlo.melhor_arquivo([arq("menos", 900, 1200), arq("mais", 900, 1200, {**c, "NPHI": 1})], i) == "mais"
    assert mlo.melhor_arquivo([arq("longe", 0, 900), arq("sem", 900, 1200, {"GR": 1})], i) is None
    assert mlo.serve({"GR": 1}) == "falta resistividade profunda, densidade ou sônico"


def test_exportar_csv(tmp_path, item):
    r = mlo.rodar([item("=A"), item("C", topo=3000, base=3010)], {}, str(tmp_path / "ex"))
    saida = tmp_path / "exp" / "t.csv"
    assert mlo.exportar_csv(r, str(saida)) == 1
    with open(saida, encoding="utf-8-sig", newline="") as f:
        linhas = list(csv.reader(f, delimiter=";"))
    d = dict(zip(linhas[0], linhas[1]))
    assert d["Poço"] == "'=A" and d["Rw (ohm·m)"] == "0,05" and d["Origem do Rw"] == "valor de partida do SIAPP"
    assert "," in d["Porosidade no pay"] and any(x and x[0] == "Fora da tabela" and x[1] == "C" for x in linhas)


def test_api_recusa_arquivo_desconhecido_e_tabela_que_nao_existe(api):
    assert api.escolher_pasta()["ok"]
    r = api.lote_opcoes()
    assert r["ok"] and r["formacoes"] == [] and r["lotes"] == []
    assert not api.lote_rodar(["agp:x"], [{"poco": "A", "rel": "../fora.las"}])["ok"]
    assert not api.lote_rodar(["agp:x"], [])["ok"]
    assert not api.lote_abrir("lote_nada")["ok"] and not api.lote_exportar("../x")["ok"]
