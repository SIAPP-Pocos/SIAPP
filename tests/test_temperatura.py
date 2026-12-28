"""Mapa de temperatura: conta conferida com um terreno de gradiente conhecido, o que fica de fora e a tela. Dados inventados."""
import csv
import json
import os

import pytest

from motor import memorial as mme
from motor import temperatura as mte
from motor.banco import Banco

TS, G = 27.0, 30.0                          # °C e °C/km do terreno inventado


def f(z, ts=TS, g=G):
    return (ts + g * z / 1000) * 9 / 5 + 32


def poco(b, pid, leituras, *, lat=-5.3, lon=-36.8, bacia="Potiguar", terra="T", traj=None):
    """leituras: [(md, °F, método)]. O gradiente do AGP vai como ele é: temperatura dividida pela profundidade."""
    ts = [{"corrida": f"{k:02d}", "metodo": m, "temperatura_f": t, "prof": p, "gradiente_f_m": round(t / p, 3)}
          for k, (p, t, m) in enumerate(leituras, 1)]
    with b.conexao() as c:
        c.execute("INSERT INTO pocos (id, lat, lon, bacia, campo, terra_mar) VALUES (?, ?, ?, ?, 'CAMPO', ?)", (pid, lat, lon, bacia, terra))
        c.execute("INSERT INTO agp (bacia, caminho, poco_id, confere, tamanho, dados, lido_em) VALUES (?, ?, ?, 1, 1, ?, '')",
                  (bacia, f"/{pid}_agp.txt", pid, json.dumps({"temperaturas": ts, "cabecalho": {}, "unidades": []})))
        if traj:
            c.execute("INSERT INTO direcionais (bacia, caminho, poco_id, dados, arquivo_local) VALUES (?, ?, ?, ?, '')",
                      (bacia, f"/{pid}_dir.txt", pid, json.dumps(traj)))


LB, NR = "LACHENBRUCH & BREWER", "DADO NAO REVISTO"


def preencher(b):
    poco(b, "A", [(1000, f(1000), LB), (2000, f(2000), LB), (2000, f(2000) - 20, NR)])
    poco(b, "INCLINADO", [(2000, f(1000), LB)],
         traj={"md": [0, 2000], "tvd": [0, 1000], "norte": [0, 0], "leste": [0, 0], "md_final": 2000})
    poco(b, "NAO-REVISTO", [(1500, f(1500), NR)])
    poco(b, "RASO", [(400, f(400), LB)])
    poco(b, "MAR", [(2000, f(2000), LB)], terra="M")
    poco(b, "ERRADO", [(600, 400.0, LB)])
    poco(b, "OUTRA", [(3000, f(3000, g=20), LB)], bacia="Solimões")


@pytest.fixture
def banco(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    preencher(b)
    return b


def test_gradiente_do_terreno_conhecido(banco):
    r = mte.mapa(banco, superficie=TS)
    por = {w["poco"]: w for w in r["pocos"]}
    assert set(por) == {"A", "INCLINADO", "NAO-REVISTO", "OUTRA"}
    assert por["A"]["gradiente"] == pytest.approx(G) and len(por["A"]["usados"]) == 2      # na mesma profundidade, vale a corrigida
    assert por["INCLINADO"]["gradiente"] == pytest.approx(G) and por["INCLINADO"]["vertical"]
    assert por["OUTRA"]["gradiente"] == pytest.approx(20)
    assert r["fora"] == {"mar": 1, "rasos": 1, "improvaveis": 1, "sem_alcance": 0} and r["lidos"] == 7
    assert [(b["bacia"], b["n"]) for b in r["bacias"]] == [("Potiguar", 3), ("Solimões", 1)]
    assert r["bacias"][0]["p25"] is None and r["bacias"][0]["reta"] is None                # poucos poços: não resume
    assert {w["poco"] for w in mte.mapa(banco, superficie=TS, so_revistas=True)["pocos"]} == {"A", "INCLINADO", "OUTRA"}


def test_temperatura_nao_vai_abaixo_do_dado(banco):
    r = mte.mapa(banco, superficie=TS, modo="temperatura", profundidade=1200)
    assert {w["poco"]: round(w["valor"], 6) for w in r["pocos"]} == {"A": 63.0, "NAO-REVISTO": 63.0, "OUTRA": 51.0}
    assert r["fora"]["sem_alcance"] == 1                                                   # o inclinado só chega a 1.000 m na vertical
    pontos = [{"z": 1000, "t": 50.0}, {"z": 2000, "t": 90.0}]
    assert [mte.temperatura_a(pontos, 20, z) for z in (0, 500, 1500, 2000, 2001)] == [20, 35, 70, 90, None]


def test_reta_da_bacia_acha_a_superficie_sem_depender_da_informada(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    for k in range(12):
        poco(b, f"P{k}", [(800 + 200 * k, f(800 + 200 * k), LB)])
    for ts in (10.0, 35.0):
        reta = mte.mapa(b, superficie=ts)["bacias"][0]["reta"]
        assert reta["superficie"] == pytest.approx(TS) and reta["gradiente"] == pytest.approx(G) and reta["n"] == 12


@pytest.mark.parametrize("kw", [{"superficie": 80}, {"superficie": float("nan")}, {"modo": "x"}, {"modo": "temperatura"},
                                {"modo": "temperatura", "profundidade": float("inf")}, {"prof_minima": -1}])
def test_recusa(banco, kw):
    with pytest.raises(mte.ErroTemperatura):
        mte.mapa(banco, **kw)


def test_memorial_e_csv(banco):
    r = mte.mapa(banco, superficie=TS)
    d = mme.temperatura(r, "A")
    passos = {p["titulo"]: p for s in d["secoes"] for p in s["passos"]}
    assert passos["Gradiente"]["conta"] == "(87,0 − 27,0) ÷ 2.000,0 · 1000" and passos["Gradiente"]["resultado"] == "30,0 °C/km"
    assert "0 °F" in " ".join(d["notas"])
    linhas = list(csv.DictReader(mte.csv_pocos(r).splitlines(), delimiter=";"))
    assert len(linhas) == 5 and linhas[0]["poco"] == "A" and linhas[0]["temperatura_C"] == "57,0"
    with pytest.raises(mme.ErroMemorial):
        mme.temperatura(r, "MAR")


def test_ponte(api, tmp_path):
    assert not api.temperatura_mapa({})["ok"]
    api.escolher_pasta()
    preencher(api._banco)
    r = api.temperatura_mapa({"superficie": "27,0"})
    assert r["ok"] and len(r["mapa"]["pocos"]) == 4 and json.dumps(r)
    e = api.temperatura_exportar({"superficie": "27"})
    assert e["ok"] and os.path.isfile(tmp_path / "ambiente_teste" / e["arquivo"])
    assert api.memorial("temperatura", {"parametros": {}, "poco": "A"})["ok"] and api.memorial("temperatura", {})["ok"]
    assert "número" in api.temperatura_mapa({"superficie": "abc"})["erro"]
    assert "profundidade" in api.temperatura_mapa({"modo": "temperatura"})["erro"]


@pytest.mark.interface
def test_tela(janela):
    from interface_util import foto
    from test_interface import abrir_projeto, ir
    p = janela.page
    abrir_projeto(janela)
    ir(p, "mapa")
    p.click("#tg-mostrar")
    janela.esperar("document.getElementById('tg-resultado').textContent.includes('Nenhum AGP lido')")
    b = janela.api._banco
    preencher(b)
    for k in range(30):
        poco(b, f"1-TP-{k}-RN", [(900 + 60 * k, f(900 + 60 * k, g=22 + k / 2), LB)], lat=-5.3 + 0.02 * (k % 6), lon=-36.8 + 0.02 * (k // 6))
    p.fill("#tg-superficie", "27")
    p.click("#tg-mostrar")
    janela.esperar("document.querySelectorAll('.tg-bacias tr').length === 3")
    p.evaluate("mapa.setView([-5.25, -36.75], 11, { animate: false })")
    janela.esperar("sig.faixas.siapp_temperatura.vista")
    assert p.locator("#tg-resultado .cm-faixas i").count() == 5 and "34 poço(s) no mapa" in p.text_content("#tg-resultado")
    p.evaluate("sig.camadas.siapp_temperatura.getLayers().find((l) => l.feature.properties.poco === '1-TP-3-RN').openPopup()")
    assert "23,5 °C/km" in p.text_content(".leaflet-popup")
    p.locator("#tg-etapa").scroll_into_view_if_needed()
    foto(janela, "temperatura")
    assert p.evaluate("fontesImagem({}, () => true).some((t) => t.includes('terreno a 27 °C'))")
    p.select_option("#tg-modo", "temperatura")
    p.fill("#tg-prof", "1000")
    p.click("#tg-mostrar")
    janela.esperar("tg.dados && tg.dados.modo === 'temperatura'")
    assert "não chegam a essa profundidade" in p.text_content("#tg-resultado")
    p.click("#tg-tirar")
    assert p.evaluate("!sig.camadas.siapp_temperatura") and p.locator("#tg-resultado *").count() == 0
    assert not janela.erros_js, janela.erros_js
