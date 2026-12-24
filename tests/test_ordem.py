"""Ordem das unidades por comparação entre poços e o fundo do mar como topo do bloco. Poços sintéticos."""
import numpy as np
import pytest

from motor import bloco as mb
from motor import bloco_eclipse as mbe
from motor import bloco_mapas as mbm
from motor import bloco_solido as mbs
from motor import bloco_validacao as mbv
from motor import ordem as mor
from motor import secao as msc
from motor.banco import Banco
from test_secao import poco

CANTOS = [(-5.30, -36.80), (-5.30, -36.76), (-5.26, -36.76), (-5.26, -36.80), (-5.28, -36.78),
          (-5.29, -36.77), (-5.27, -36.79)]
IDS = [f"1-AA-{k + 1}-RN" for k in range(len(CANTOS))]


def _col(*chaves):
    return [{"chave": c, "topo": 100.0 * k} for k, c in enumerate(chaves)]


# ============================================================== ordem
def test_poco_raso_nao_puxa_a_unidade_para_o_fundo():
    """Muitos poços rasos param em B; pela posição média, B ficaria abaixo de C e D."""
    cols = [_col("A", "B")] * 5 + [_col("A", "B", "C", "D", "E")] * 2
    media = {"A": 0, "B": (5 * 1 + 2 * 0.25) / 7, "C": 0.5, "D": 0.75, "E": 1}
    assert sorted(media, key=media.get) != list("ABCDE")
    assert mor.ordenar(cols, media) == list("ABCDE")
    assert mor.contrarios(dict(enumerate(cols)), list("ABCDE")) == []


def test_ordem_liga_unidades_que_nunca_aparecem_juntas():
    cols = [_col("A", "B"), _col("B", "C"), _col("C", "D")]
    assert mor.ordenar(cols, {"D": 0, "C": 1, "B": 2, "A": 3}) == list("ABCD")


def test_conflito_segue_a_maioria_e_diz_os_pocos():
    cols = {"p1": _col("A", "B"), "p2": _col("A", "B"), "p3": _col("B", "A")}
    assert mor.ordenar(list(cols.values()), {"B": 0, "A": 1}) == ["A", "B"]
    assert mor.contrarios(cols, ["A", "B"]) == [{"acima": "A", "abaixo": "B", "pocos": ["p3"], "a_favor": 2}]


def test_topos_iguais_nao_decidem_contra_um_poco_com_espessura():
    iguais = [{"chave": "B", "topo": 100.0}, {"chave": "A", "topo": 100.0}]
    assert mor.ordenar([iguais] * 9 + [_col("A", "B")], {"B": 0, "A": 1}) == ["A", "B"]
    assert mor.contrarios({"p1": iguais}, ["A", "B"]) == []


def test_embasamento_sempre_no_fundo():
    cols = [_col("A", "EMBASAMENTO", "B"), _col("A", "C")]
    assert mor.ordenar(cols, {"A": 0, "EMBASAMENTO": 0.5, "B": 1, "C": 2}) == ["A", "B", "C", "EMBASAMENTO"]


@pytest.fixture
def rasos(tmp_path):
    """5 poços param no Açu; 2 seguem até o embasamento. Nenhum discorda da ordem."""
    b = Banco(str(tmp_path / "r.sqlite"))
    for k, (la, lo) in enumerate(CANTOS):
        us = [("F", "JANDAI", 10, 300), ("F", "ACU", 300, 700 if k > 4 else None)]
        if k > 4:
            us += [("F", "ALAGAM", 700, 900), ("F", "PENDEN", 900, 1200), ("", "EMBASA", 1200, None)]
        poco(b, IDS[k], la, lo, 50.0, us, prof_final=1300 if k > 4 else 400)
    return b


def test_bloco_e_secao_na_ordem_dos_pocos(rasos):
    certa = ["JANDAI", "ACU", "ALAGAM", "PENDEN", "EMBASA"]
    m = mb.montar(rasos, IDS)
    assert [u["chave"] for u in m["legenda"]] == certa
    assert not any("Ordem das unidades" in a for a in m["solido"]["avisos"])
    alagam = next(c for c in m["solido"]["camadas"] if c["chave"] == "ALAGAM")
    assert alagam["espessura_max_m"] == pytest.approx(200, abs=1)
    assert [u["chave"] for u in msc.montar(rasos, IDS)["legenda"]] == certa


# ============================================================== mar
def _mar(tmp_path, laminas, terra=()):
    """Poços com mesa a 25 m; laminas: {índice: lâmina d'água ou None}, terra: índices em terra."""
    b = Banco(str(tmp_path / "m.sqlite"))
    for k, (la, lo) in enumerate(CANTOS[:5]):
        poco(b, IDS[k], la, lo, 25.0, [("F", "TIBAU", 400, 900), ("F", "UBARAN", 900, None)], prof_final=1500)
        with b.conexao() as c:
            if k in terra:
                c.execute("UPDATE pocos SET terra_mar = 'T', cota_altimetrica = 20 WHERE id = ?", (IDS[k],))
            else:
                c.execute("UPDATE pocos SET terra_mar = 'M', cota_altimetrica = 0, lamina_agua = ? WHERE id = ?",
                          (laminas.get(k), IDS[k]))
    return b


def _pos(m, pid):
    p = next(q for q in m["pocos"] if q["id"] == pid)
    return p["x"], p["y"]


def test_no_mar_o_topo_e_o_fundo_do_mar(tmp_path):
    b = _mar(tmp_path, {k: 100.0 + 10 * k for k in range(5)})
    m = mb.montar(b, IDS[:5])
    s, g = m["solido"], m["grade"]
    assert s["terreno"] == {"cadastro": 0, "mesa": 0, "lamina": 5}
    assert [c["chave"] for c in s["camadas"]][:3] == [mbs.CHAVE_AGUA, mbs.CHAVE_COBERTURA, "TIBAU"]
    lims = [np.asarray(z, float) for z in s["limites"]]
    assert np.all(lims[0] == 0) and s["cota_topo_max"] == 0
    for k in range(5):
        x, y = _pos(m, IDS[k])
        assert float(mbs.bilinear(lims[1], g, x, y)) == pytest.approx(-(100 + 10 * k), abs=3)
    assert any("fundo do mar" in a for a in s["avisos"])

    # prognóstico: profundidade a partir do fundo do mar, a lâmina d'água à parte
    x, y = _pos(m, IDS[4])
    p = mbv.prognostico(m, x, y)
    assert p["lamina_agua"] == pytest.approx(140, abs=3) and p["terreno"] == pytest.approx(-140, abs=3)
    por = {c["chave"]: c for c in p["camadas"]}
    assert por["TIBAU"]["prof_topo"] == pytest.approx(375 - 140, abs=4)
    assert por[mbs.CHAVE_AGUA]["prof_topo"] is None and por[mbs.CHAVE_AGUA]["espessura"] == pytest.approx(140, abs=3)

    # a água não é rocha: fora do simulador e da volumetria
    assert {c["chave"] for c in mbe.planejar(m)["camadas"]} == {"TIBAU", "UBARAN"}


def test_costa_agua_so_onde_ha_mar(tmp_path):
    m = mb.montar(_mar(tmp_path, {1: 80.0, 2: 60.0}, terra=(0, 3, 4)), IDS[:5])
    s, g = m["solido"], m["grade"]
    agua = np.asarray(s["limites"][0]) - np.asarray(s["limites"][1])
    assert agua.min() == 0
    assert float(mbs.bilinear(agua, g, *_pos(m, IDS[1]))) == pytest.approx(80, abs=4)
    assert float(mbs.bilinear(agua, g, *_pos(m, IDS[0]))) == pytest.approx(0, abs=0.5)
    p = mbv.prognostico(m, *_pos(m, IDS[0]))
    assert p["lamina_agua"] is None and p["terreno"] == pytest.approx(20, abs=1)


def test_mar_sem_lamina_nao_usa_a_mesa(tmp_path):
    m = mb.montar(_mar(tmp_path, {0: 90.0, 1: 90.0, 2: 90.0, 3: 90.0}), IDS[:5])
    s = m["solido"]
    assert s["terreno"]["mesa"] == 0 and s["terreno"]["lamina"] == 4
    assert float(mbs.bilinear(np.asarray(s["limites"][1]), m["grade"], *_pos(m, IDS[4]))) == pytest.approx(-90, abs=1)
    assert any("sem lâmina d'água" in a and IDS[4] in a for a in s["avisos"])


def test_mar_sem_nenhuma_lamina_fica_no_nivel_do_mar(tmp_path):
    m = mb.montar(_mar(tmp_path, {}), IDS[:5])
    s = m["solido"]
    assert s["camadas"][0]["chave"] != mbs.CHAVE_AGUA and s["cota_topo_max"] == 0
    assert any("nível do mar" in a for a in s["avisos"])


def test_mapas_do_mar(tmp_path):
    m = mb.montar(_mar(tmp_path, {k: 100.0 for k in range(5)}), IDS[:5])
    ms = {q["nome"]: q for q in mbm.mapas(m, mbm.grade_utm(m))}
    assert "fundo do mar" in ms["terreno"]["titulo"] and np.nanmax(ms["terreno"]["z"]) == pytest.approx(-100, abs=1)
    assert set(ms) == {"terreno", "topo_tibau", "isopaca_tibau", "topo_ubaran", "isopaca_ubaran"}
