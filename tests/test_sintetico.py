"""Sismograma sintético: conta conferida com um modelo de camadas, amarração no tempo, avisos e a tela. Dados inventados."""
import os

import lasio
import numpy as np
import pytest

import checkshot_util as cu
from motor import memorial as mme
from motor import perfis as mpf
from motor import sintetico as msi
from ponte.perfis import CAMINHO_FAMILIAS

POCO = "1-SIAPP-1-RN"
# até, V (m/s), ρ (g/cm³): R = +0,2 a 1.200 m e −0,1111… a 1.400 m
CAMADAS = [(1200.0, 2500.0, 2.0), (1400.0, 3000.0, 2.5), (1700.0, 3000.0, 2.0)]


def las_camadas(caminho, *, dt=True, rho=True, falha=None, us_m=False):
    prof = np.arange(1000.0, 1700.01, 0.1524)
    k = np.searchsorted([c[0] for c in CAMADAS[:-1]], prof, side="right")
    v, r = np.array([c[1] for c in CAMADAS])[k], np.array([c[2] for c in CAMADAS])[k]
    d = 304800 / v / (0.3048 if us_m else 1)
    if falha:
        d = np.where((prof > falha[0]) & (prof < falha[1]), np.nan, d)
    las = lasio.LASFile()
    las.well["WELL"].value = POCO
    las.append_curve("DEPT", prof, unit="M")
    las.append_curve("GR", np.full_like(prof, 60.0), unit="gAPI")
    if dt:
        las.append_curve("DT", d, unit="us/m" if us_m else "us/ft")
    if rho:
        las.append_curve("RHOB", r, unit="g/cm3")
    las.write(str(caminho), version=2.0)
    return str(caminho)


def abrir(tmp_path, **kw):
    cl, cache = mpf.Classificador(mpf.ler_familias(CAMINHO_FAMILIAS)), str(tmp_path / "cache")
    mpf.inventariar(las_camadas(tmp_path / "a.las", **kw), cl, cache)
    op = msi.opcoes(cache, cl)
    return cache, op["DT"][0], op["RHOB"][0] if op["RHOB"] else None


TOPOS = [{"nome": "Fm A", "md": 1200.0}, {"nome": "Fm B", "md": 1400.0}, {"nome": "fora", "md": 3000.0}]


def test_reflexao_tempo_e_sinal(tmp_path):
    r = msi.calcular(*abrir(tmp_path), topos=TOPOS)
    a, b = r["topos"]                                         # o topo fora do perfil não entra
    assert a["r"] == pytest.approx(0.2, abs=1e-3) and b["r"] == pytest.approx(-1 / 9, abs=1e-3)
    # 2 × 200 m a 2.500 m/s = 160 ms; mais 2 × 200 m a 3.000 m/s
    assert a["twt"] == pytest.approx(160, abs=0.3) and b["twt"] == pytest.approx(160 + 400 / 3, abs=0.3)
    assert (a["reflexo"], b["reflexo"]) == ("pico", "vale") and a["relativa"] == 1 and a["forca"] == b["forca"] == "forte"
    assert a["resolucao_m"] == 25.0                           # 3.000 / (4 × 30)
    # fora das duas interfaces não há reflexão, e o pico tem a altura de R
    longe = (abs(r["tempo"] - 160) > 3) & (abs(r["tempo"] - 293.3) > 3)
    assert np.abs(r["r"][longe]).max() < 1e-6 and r["r"].sum() == pytest.approx(0.2 - 1 / 9, abs=2e-3)
    assert r["sintetico"].max() == pytest.approx(0.2, rel=0.03) and len(r["sintetico"]) == len(r["tempo"]) == len(r["z"])
    assert not r["tempo_absoluto"] and any("começa em zero" in x for x in r["avisos"])


def test_polaridade_frequencia_e_trecho(tmp_path):
    c = abrir(tmp_path)
    n, i = msi.calcular(*c), msi.calcular(*c, polaridade="inversa")
    assert np.allclose(n["sintetico"], -i["sintetico"])
    assert msi.calcular(*c, frequencia=60)["resolucao_m"] == pytest.approx(n["resolucao_m"] / 2, abs=0.1)
    t = msi.calcular(*c, topo=1300, base=1500, topos=TOPOS)
    assert [x["nome"] for x in t["topos"]] == ["Fm B"] and t["topo_m"] == pytest.approx(1300, abs=0.2)
    for kw in ({"frequencia": 0}, {"frequencia": 500}, {"polaridade": "x"}, {"topo": 1690}):
        with pytest.raises(msi.ErroSintetico):
            msi.calcular(*c, **kw)


def test_ricker():
    w = msi.ricker(30)
    k = len(w) // 2
    assert w[k] == 1 and np.allclose(w, w[::-1]) and abs(w.sum()) < 0.01
    # o vale lateral da Ricker fica em √6 / (2πf), com −2·e^(−1,5)
    assert abs(np.argmin(w) - k) == round(np.sqrt(6) / (2 * np.pi * 30) * 1000) and w.min() == pytest.approx(-2 * np.exp(-1.5), abs=1e-3)


def test_unidade_do_sonico_e_gardner(tmp_path):
    pe = msi.calcular(*abrir(tmp_path))
    (tmp_path / "m").mkdir()
    metro = msi.calcular(*abrir(tmp_path / "m", us_m=True))
    assert np.allclose(pe["vel"], metro["vel"], rtol=1e-4)
    (tmp_path / "g").mkdir()
    cache, dt, rho = abrir(tmp_path / "g", rho=False)
    assert rho is None
    g = msi.calcular(cache, dt, None, topos=TOPOS)
    assert g["gardner"] and any("Gardner" in a for a in g["avisos"])
    # 2.500 m/s = 8.202 pé/s → 0,23 · 8.202^0,25 = 2,189 g/cm³
    assert g["rho"][0] == pytest.approx(2.189, abs=2e-3)


def test_amarra_na_sismica_de_poco(tmp_path):
    c = abrir(tmp_path)
    # a sísmica de poço mede o trecho 2% mais lento que o sônico e começa em 1.000 ms
    sem = msi.calcular(*c, topos=TOPOS)
    def twt(md):
        return 1000 + 1.02 * float(np.interp(md, sem["md"], sem["tempo"], left=0))
    niveis = [{"md": m, "tvd": m, "twt": twt(m)} for m in (1001, 1200, 1400, 1690)]
    r = msi.calcular(*c, topos=TOPOS, niveis=niveis)
    assert r["tempo_absoluto"] and r["amarracao"]["metodo"] == "correcao" and r["amarracao"]["niveis"] == 4
    assert [t["twt"] for t in r["topos"]] == [pytest.approx(twt(1200), abs=0.2), pytest.approx(twt(1400), abs=0.2)]
    assert r["origem_tvd"] == "checkshot"
    # tempo da sísmica de poço muito menor que o do sônico: só ela vale
    curto = [{"md": 1000, "tvd": 1000, "twt": 1000}, {"md": 1350, "tvd": 1350, "twt": 1020}, {"md": 1700, "tvd": 1700, "twt": 1400}]
    r = msi.calcular(*c, niveis=curto)
    assert r["amarracao"]["metodo"] == "so_checkshot" and (np.diff(r["md"]) > 0).all()
    assert np.interp(1350, r["md"], r["tempo"]) == pytest.approx(1020, abs=0.5)
    # um nível só, ou níveis fora do perfil, não amarram
    assert msi.calcular(*c, niveis=curto[:1])["amarracao"] is None
    assert msi.calcular(*c, niveis=[{"md": 100, "twt": 100}, {"md": 500, "twt": 400}])["amarracao"] is None


def test_poco_inclinado_usa_a_vertical(tmp_path):
    c = abrir(tmp_path)
    # desvio constante de 60°: cada metro medido desce meio metro
    traj = {"md": [0.0, 1000.0, 1700.0], "tvd": [0.0, 1000.0, 1350.0], "norte": [0, 0, 0], "leste": [0, 0, 606]}
    r = msi.calcular(*c, topos=TOPOS, trajetoria=traj)
    assert r["topos"][0]["twt"] == pytest.approx(80, abs=0.3) and r["origem_tvd"] == "direcional"
    with pytest.raises(msi.ErroSintetico, match="horizontal"):
        msi.calcular(*c, trajetoria={**traj, "tvd": [0.0, 1000.0, 1000.0]})


def test_falha_do_perfil_fica_marcada(tmp_path):
    r = msi.calcular(*abrir(tmp_path, falha=(1390, 1420)), topos=TOPOS)
    assert len(r["falhas"]) == 1 and r["falhas"][0]["topo"] == pytest.approx(1390, abs=0.5)
    b = r["topos"][1]
    assert b["r"] is None or "reflexo" not in b               # nada se diz de um topo sem perfil
    assert any("sem perfil" in a for a in r["avisos"])


def test_csv_e_memorial(tmp_path):
    r = msi.calcular(*abrir(tmp_path), topos=TOPOS)
    s = msi.csv_series(r).splitlines()
    assert s[0].startswith("TWT_ms;MD_m") and len(s) == len(r["tempo"]) + 1 and "." not in s[1]
    assert msi.csv_topos(r).splitlines()[1].startswith("Fm A;;1200,0;1200,0;160,")
    d = mme.sintetico(r, POCO)
    texto = mme.pagina(d)
    assert "Ricker" in texto and "Fm A" in texto and d["avisos"] == r["avisos"]


def montar_projeto(raiz, com_checkshot=True, **kw):
    """Sônico num arquivo e densidade noutro, com sísmica de poço."""
    base = raiz / "bruto" / "Potiguar" / POCO
    (base / "Perfil").mkdir(parents=True)
    las_camadas(base / "Perfil" / "sonico.las", rho=False, **kw)
    las_camadas(base / "Perfil" / "densidade.las", dt=False)
    if com_checkshot:
        (base / "Sismica de Poco").mkdir()
        cu.gerar(str(base / "Sismica de Poco" / f"{POCO}_asr-3_stack.sgy"),
                 [(1000.0, 1000.0, 0.5, 0, 0), (1200.0, 1200.0, 0.58, 0, 0), (1700.0, 1700.0, 0.58 + 0.5 / 3, 0, 0)])


def test_ponte(api, tmp_path):
    api.escolher_pasta()
    montar_projeto(tmp_path / "ambiente_teste")
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    rels = {p["nome"]: p["rel"] for p in api.perfis()["perfis"]}
    assert api.inventariar_perfil(rels["sonico.las"])["ok"]
    rel = rels["sonico.las"]
    assert api.salvar_intervalo(rel, {"tipo": "topo_formacao", "nome": "Fm A", "prof_topo": "1200"})["ok"]
    i = api.sintetico_info(rel)
    assert i["ok"] and len(i["curvas"]["DT"]) == 1 and not i["curvas"]["RHOB"] and i["checkshot"] == 3 and i["topos"] == 1
    assert api.inventariar_perfil(rels["densidade.las"])["ok"]            # a densidade de outro arquivo do poço
    i = api.sintetico_info(rel)
    p = {"DT": i["curvas"]["DT"][0], "RHOB": i["curvas"]["RHOB"][0], "frequencia": "30"}
    r = api.sintetico_calcular(rel, p)
    assert r["ok"] and r["sismograma"]["topos"][0]["twt"] == pytest.approx(1160, abs=0.3)
    assert r["sismograma"]["topos"][0]["fonte"] == "marcado por você"
    e = api.sintetico_exportar(rel, p)
    assert e["ok"] and all(os.path.isfile(tmp_path / "ambiente_teste" / a) for a in e["arquivos"])
    assert api.memorial("sintetico", {"rel": rel, "parametros": p})["ok"]
    # curva que não está na lista e texto no lugar do número são recusados
    assert not api.sintetico_calcular(rel, {**p, "DT": {**p["DT"], "arquivo": "../../x"}})["ok"]
    assert "número" in api.sintetico_calcular(rel, {**p, "frequencia": "abc"})["erro"]
    assert not api.sintetico_calcular(rel, {**p, "frequencia": "nan"})["ok"]


@pytest.mark.interface
def test_tela(janela, tmp_path):
    from interface_util import foto
    from test_interface import abrir_projeto
    p = janela.page
    abrir_projeto(janela)
    montar_projeto(tmp_path / "ambiente_teste", falha=(1500, 1540))
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 2")
    p.click("#lista-perfis button:has-text('densidade.las')")
    janela.esperar("document.getElementById('si-falta').textContent.includes('Nenhum perfil aberto deste poço tem sônico')", 30)
    assert not p.is_visible("#si-form")
    p.click("#lista-perfis button:has-text('sonico.las')")
    janela.esperar("si.info && si.info.curvas.RHOB.length === 1", 30)
    rel = p.evaluate("si.rel")
    for nome, md in (("Fm A", 1200), ("Fm B", 1400), ("Fm C", 1405), ("Fm D", 1520)):
        assert janela.api.salvar_intervalo(rel, {"tipo": "topo_formacao", "nome": nome, "prof_topo": str(md)})["ok"]
    assert "3 níveis" in p.text_content("#si-tempo")
    p.click("#si-calcular")
    janela.esperar("document.querySelector('#si-resultado .si-topos')")
    assert p.locator("#si-resultado .si-traco").count() == 5 and p.locator("#si-resultado .si-falha").count() == 1
    linhas = p.locator("#si-resultado .si-topos tr").all_text_contents()
    assert "pico, forte" in linhas[1] and "vale" in linhas[2] and "sem perfil no topo" in linhas[4]
    assert p.locator("#si-resultado .si-topos th[data-procedencia]").count() == 6
    p.locator("#si-resultado .si-svg").scroll_into_view_if_needed()
    p.locator("#si-resultado .si-svg").hover()
    assert "TWT" in p.text_content("#si-leitura") and "m/s" in p.text_content("#si-leitura")
    foto(janela, "si_claro")
    p.evaluate("document.documentElement.dataset.tema = 'escuro'")
    foto(janela, "si_escuro")
    p.locator("#si-resultado .mm-abrir").click()
    janela.esperar("document.body.textContent.includes('Memorial de cálculo do sismograma sintético')")
    assert not janela.erros_js, janela.erros_js
