"""Origem de cada número (tooltips) e memoriais de cálculo: a conta escrita tem de dar o resultado mostrado."""
import os
import re

import pytest

from externos_util import SessaoFalsa
from motor import avaliacao as mav
from motor import avaliacao_lote as mlo
from motor import bloco as mb
from motor import bloco_validacao as mbv
from motor import bloco_volumetria as mbvol
from motor import memorial as mme
from motor import origem as mor
from motor import perfis as mpf
from motor import procedencia as mpd
from motor import producao as mprod
from motor import pvt as mpvt
from motor import secao as ms
from motor.banco import Banco
from test_avaliacao import RAIZ, curvas_do_inventario, las_reservatorio
from test_bloco_solido import IDS, banco as banco_bloco  # noqa: F401  (fixture)
from test_secao import NOMES, SLOTS, banco as banco_secao  # noqa: F401  (fixture)

NUMERO = r"-?\d{1,3}(?:\.\d{3})+(?:,\d+)?|-?\d+(?:,\d+)?"


def _num(t: str) -> float:
    return float(t.replace(".", "").replace(",", "."))


def _confere(m: dict, minimo: int) -> None:
    """Refaz cada conta que só tem números e compara com o resultado escrito ao lado."""
    feitas = 0
    for s in m["secoes"]:
        for p in s["passos"]:
            assert p["origem"] in mor.CATEGORIAS
            conta = re.sub(NUMERO, lambda x: f" {_num(x[0])} ", p["conta"].replace("−", "-"))
            for a, b in (("×", "*"), ("·", "*"), ("÷", "/"), ("²", "**2")):
                conta = conta.replace(a, b)
            if not p["conta"] or not re.fullmatch(r"[\d\s.+\-*/()]+", conta):
                continue
            alvo = re.search(NUMERO, p["resultado"].split("=")[-1].replace("−", "-"))
            valor, dito = eval(conta), _num(alvo[0])                 # noqa: S307  (só dígitos e operadores)
            if "milhões" in p["resultado"] and abs(valor) > 1e5:
                valor /= 1e6
            if "10⁻⁶" in p["resultado"]:
                valor *= 1e6
            assert valor == pytest.approx(dito, rel=0.02, abs=0.02), (s["titulo"], p["titulo"], p["conta"], p["resultado"])
            feitas += 1
    assert feitas >= minimo, f"só {feitas} contas conferidas"
    for e in m["entradas"]:
        assert e["origem"] in mor.CATEGORIAS and e["fonte"] and e["valor"] not in ("", "None")
    html = mme.pagina(m)
    assert m["titulo"] in html and "None" not in html and "nan" not in html.lower()


def _passo(m, titulo, secao=""):
    return next(p for s in m["secoes"] if secao in s["titulo"] for p in s["passos"] if p["titulo"] == titulo)


# ------------------------------------------------------------ catálogo dos tooltips
def test_toda_ficha_responde_as_tres_perguntas():
    for k, f in mpd.para_tela().items():
        assert f["titulo"] and f["vem"] and f["como"] and f["usado"], k
        assert f["origem"] in mor.CATEGORIAS, k
        # "Interpretado" é escolha de uma pessoa, e a ficha diz de quem; nunca é o SIAPP
        assert bool(f["por"]) == (f["origem"] == mor.INTERPRETADO) and "SIAPP" not in f["por"], k
        if f["origem"] == "calculado" and f["com_aproximacao"]:
            assert f["contas"] or "Média" in f["como"] or len(f["como"]) > 30, k


def test_toda_ficha_citada_na_tela_existe_e_toda_ficha_e_usada():
    pasta = os.path.join(RAIZ, "ui", "js")
    codigo = ""
    for a in sorted(os.listdir(pasta)):
        with open(os.path.join(pasta, a), encoding="utf-8") as f:
            codigo += f.read()
    prefixos = {k.split(".")[0] for k in mpd.FICHAS}
    citadas = {x for x in re.findall(r'"([a-z]+\.[a-z0-9_]+)"', codigo) if x.split(".")[0] in prefixos}
    assert not citadas - set(mpd.FICHAS)
    parametros = {f"av.{k}" for k in mav.PADRAO if not k.endswith("_metodo") and not re.match("gr_(ref|est)", k)}
    assert not parametros - set(mpd.FICHAS)
    assert not set(mpd.FICHAS) - citadas - parametros


# ------------------------------------------------------------ memoriais
@pytest.fixture
def cl():
    return mpf.Classificador(mpf.ler_familias(os.path.join(RAIZ, "recursos", "mnemonicos.json")))


@pytest.fixture
def avaliar(tmp_path, cl):
    def fazer(**parametros):
        f = tmp_path / "tst.las"
        las_reservatorio(f)
        cache = str(tmp_path / "cache")
        curvas = curvas_do_inventario(mpf.inventariar(str(f), cl, cache), cl)
        r = mav.avaliar(cache, "tst.las", curvas, [{"nome": "Açu", "topo": 1005, "base": 1035}],
                        {"gr_limpo": "30", "gr_argila": "120", **parametros})
        pasta = str(tmp_path / "execucoes")
        ident, _ = mav.registrar(pasta, poco="7-TST-1-RN", rel="x/tst.las", sha256=None, resultado=r)
        return mav.execucoes(pasta)[0], mav.carregar_curvas(pasta, ident), cache
    return fazer


@pytest.mark.parametrize("extra", [{}, {"vsh_metodo": "larionov_terciario"}, {"sw_metodo": "simandoux"}, {"phi_metodo": "densidade"}])
def test_avaliacao(avaliar, extra):
    reg, curvas, cache = avaliar(rw="0,05", rw_origem="digitado", **extra)
    m = mme.avaliacao(reg, curvas, cache)
    _confere(m, 6)
    i = reg["intervalos"][0]
    assert _passo(m, "Net pay")["resultado"].startswith(mme.n(i["net_pay_m"]))
    rw = next(e for e in m["entradas"] if e["nome"] == "Rw")
    assert rw["valor"] == "0,05" and rw["origem"] == "informado"
    assert "leitura" in m["secoes"][0]["titulo"].lower()                          # o exemplo, com valores do perfil
    igr = _passo(m, "Índice de raios gama")                                       # só o passo que usa valor típico leva o aviso
    assert not igr["com_aproximacao"] and _passo(m, "Net pay")["com_aproximacao"]


def test_avaliacao_com_rw_de_partida_e_sem_as_curvas(avaliar):
    reg, _, _ = avaliar()
    m = mme.avaliacao(reg)
    assert next(e for e in m["entradas"] if e["nome"] == "Rw")["origem"] == "aproximado"
    assert any("ponto de partida" in x for x in m["notas"]) and _passo(m, "Net pay")["com_aproximacao"]
    assert _passo(m, "Porosidade média no net pay")["conta"] == ""                 # sem as leituras não inventa a soma


def test_lote(tmp_path, cl):
    itens = []
    for poco, rw in (("A", None), ("B", "0,06")):
        f = tmp_path / f"{poco}.las"
        las_reservatorio(f)
        cache = str(tmp_path / "cache" / poco)
        itens.append({"poco": poco, "rel": f"bruto/x/{poco}/{poco}.las", "sha256": poco, "cache": cache,
                      "curvas": mlo.curvas_do_arquivo(mpf.inventariar(str(f), cl, cache), cl),
                      "intervalos": [{"nome": "Açu", "topo": 1005, "base": 1035, "origem": "AGP"}], **({"rw": rw} if rw else {})})
    reg = mlo.rodar(itens, {}, str(tmp_path / "execucoes"))
    m = mme.lote(reg)
    _confere(m, 6)
    assert {e["nome"]: e["origem"] for e in m["entradas"]} == {"Rw, A": "aproximado", "Rw, B": "informado"}


def test_volumetria_e_validacao(banco_bloco):  # noqa: F811
    bloco = mb.montar(banco_bloco, IDS)
    m = mme.volumetria(mbvol.calcular(bloco, {"ACU": {"ntg": "0,5", "phi": "0,2", "sw": "0,3", "bo": "1,2"}},
                                      {"eficiencia": "0,02", "densidade": "700"}))
    _confere(m, 4)
    assert any(p["resultado"] == "não calculado" for s in m["secoes"] for p in s["passos"])
    v = mme.validacao(mbv.validar(bloco))
    _confere(v, 2)
    assert len(next(p for p in v["secoes"][1]["passos"] if p["tabela"])["tabela"]["linhas"]) >= 3


def test_secao(banco_secao):  # noqa: F811
    m = mme.secao(ms.montar(banco_secao, ["1-OES-1-RN", "1-MEI-1-RN", "1-LES-1-RN"], slots=SLOTS, nomes=NOMES, gr_de=lambda p: None))
    _confere(m, 0)
    feitas = 0
    for s in m["secoes"][1:]:
        for ln in s["passos"][0]["tabela"]["linhas"]:
            if "−" in ln[4]:
                mesa, topo = (_num(x.strip()) for x in ln[4].split(" − "))
                assert mesa - topo == pytest.approx(_num(ln[5]), abs=0.06)
                feitas += 1
    assert feitas >= 3


def test_producao(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    mprod.baixar(b, str(tmp_path), "Campo Teste", sessao=SessaoFalsa())
    r = mprod.resumo(b, "CAMPO TESTE")
    m = mme.producao_campo(r)
    _confere(m, 2)
    assert _passo(m, "Óleo")["resultado"] == f"{mme.n(r['poco']['oleo_m3'], 1)} m³"
    _confere(mme.producao_poco(mprod.do_poco(b, "1-AA-1-RN"), "1-AA-1-RN"), 1)
    with pytest.raises(mme.ErroMemorial):
        mme.producao_campo(mprod.resumo(b, "Outro"))


def test_gradiente():
    a = [[1500 + k, 150 + 0.07 * k] for k in range(5)]
    b = [[1540 + k * 5, 0.104 * (1540 + k * 5) - 9.0] for k in range(4)]
    m = mme.gradiente({"A": a, "B": b}, "1-SIAPP-1-RN")
    _confere(m, 5)
    assert m["secoes"][-1]["titulo"] == "Contato entre os fluidos"
    with pytest.raises(mme.ErroMemorial):
        mme.gradiente({"A": [], "B": []})


def test_pvt():
    from test_pvt import diferencial
    tab = [{"p_kgf_cm2": p, "bo": bo} for p, bo in ((200.0, 1.20), (120.0, 1.22), (60.0, 1.15), (0.0, 1.05))]
    m = mme.pvt({"tabela": tab}, "1-SIAPP-1-RN")
    _confere(m, 1)
    assert mpvt.saturacao(tab)["p_kgf_cm2"] == 120.0 and diferencial()


# ------------------------------------------------------------ ponte
def test_ponte_mostra_salva_e_recusa(api, monkeypatch):
    import ponte.memorial as pm
    import test_checkshot as tc
    api.escolher_pasta()
    pasta = os.path.join(api._projeto.pasta, *tc.PASTA.split("/"))
    os.makedirs(pasta)
    tc.vertical(os.path.join(pasta, f"{tc.POCO}_asr-3_stack.sgy"))
    api._abrir_projeto(api._projeto.pasta)
    r = api.memorial("checkshot", {"poco": tc.POCO, "indice": 0})
    assert r["ok"], r
    _confere(r["memorial"], 3)
    abertos = []
    monkeypatch.setattr(pm, "_abrir_no_sistema", lambda c, **k: abertos.append(c))
    s = api.memorial_salvar("checkshot", {"poco": tc.POCO, "indice": 0})
    assert s["ok"] and s["arquivo"].startswith("exportacoes/memoriais/") and os.path.exists(abertos[0])
    for tipo, a in (("checkshot", {"poco": tc.POCO, "indice": 9}), ("avaliacao", {"id": "x"}), ("secao", {"id": "secao_../../x"}),
                    ("lote", {"id": "../x"}), ("volumetria", {"id": "../x"}), ("outro", {}), ("producao_campo", {"campo": "Nada"}),
                    ("pvt", {"poco": tc.POCO})):
        x = api.memorial(tipo, a)
        assert not x["ok"] and x["erro"], tipo
