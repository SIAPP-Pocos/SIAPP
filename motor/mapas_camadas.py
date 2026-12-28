"""Os mapas da tela Camadas (2.3): o catálogo e a conta de cada um, a partir do bloco montado.

Terreno, topo e espessura vêm de `motor/bloco_mapas.py`. Os outros saem daqui, na mesma grade UTM:

- **forma**: profundidade (terreno − topo), inclinação (gradiente do topo) e altos e baixos (topo − plano ajustado);
- **reservatório**: as propriedades da avaliação de formação, já interpoladas na montagem do bloco. Com menos de três
  poços avaliados não há grade, só o valor em cada poço;
- **confiança**: distância ao poço mais próximo, desvio-padrão da krigagem e o erro da validação cruzada em cada poço;
- **produção**: o acumulado de cada poço nos dados da ANP já baixados.

Também lê o que se desenha por cima: as falhas do projeto que não cortam o bloco e as estações de gravimetria.
"""

from __future__ import annotations

import functools
import json
import os

import numpy as np

from . import bloco as mbl
from . import bloco_mapas as mbm
from . import bloco_solido as mbs
from . import camadas as mca
from . import falhas as mfa
from . import utm

GRAVIMETRIA = "sgb_gravimetria"
PERCENTIL_INCLINACAO = 97       # a cor satura aí: uma falha ou um cone de poços não apaga o resto do mapa

_AVALIACAO = "Avaliação de formação dos poços, feita em 3 Perfis."
_TRES = "Três poços ou mais com a formação avaliada, fora de uma linha reta. Com menos, aparece só o valor em cada poço."
_SEM_AVALIACAO = ("Nenhum poço do bloco tem esta formação avaliada. Calcule a avaliação de formação de pelo menos três poços, "
                  "em 3 Perfis, e monte o bloco de novo.")


def _t(tipo, grupo, botao, titulo, unidade, casas, paleta, mostra, vem, pede, falta="", prop="", geral=False, rotular=True):
    """`titulo` com {f} no lugar da formação; `geral`: um mapa só para o bloco todo; `prop`: a chave no registro do bloco."""
    return {"tipo": tipo, "grupo": grupo, "botao": botao, "titulo": titulo, "unidade": unidade, "casas": casas, "paleta": paleta,
            "mostra": mostra, "vem": vem, "pede": pede, "falta": falta, "prop": prop, "geral": geral, "rotular": rotular}


CATALOGO = [
    _t("topo", "Forma", "Topo", "topo de {f}", "m", 0, "viridis",
       "A forma da superfície, em cota. Mais alto, mais perto do nível do mar.", "Topos do AGP.", "Só o bloco montado."),
    _t("isopaca", "Forma", "Espessura", "espessura de {f}", "m", 0, "viridis",
       "Quanto a formação tem de rocha em cada lugar.", "Topos do AGP.", "O bloco fechado, que sai sozinho na montagem.",
       "Este bloco não tem mapas de espessura: eles saem do bloco fechado."),
    _t("profundidade", "Forma", "Profundidade", "profundidade até {f}", "m", 0, "viridis",
       "Quantos metros há do terreno (no mar, do fundo do mar) até a formação. É o que um poço vertical novo teria de perfurar.",
       "Topos do AGP e altitude do terreno.", "Só o bloco montado."),
    _t("inclinacao", "Forma", "Inclinação", "inclinação do topo de {f}", "°", 1, "intensidade",
       "Onde a camada é plana e onde mergulha. Uma faixa estreita e forte pode ser falha.", "O mapa de topo.",
       "Só o bloco montado. Com poucos poços, mostra mais o método do que a rocha.", rotular=False),
    _t("residuo", "Forma", "Altos e baixos", "altos e baixos de {f}", "m", 0, "divergente",
       "O topo sem o mergulho geral da área. Vermelho: mais alto do que a tendência. Azul: mais baixo.",
       "O mapa de topo menos um plano ajustado a ele.", "Só o bloco montado."),
    _t("net_pay", "Reservatório", "Net pay", "net pay de {f}", "m", 1, "viridis",
       "Metros de rocha com óleo ou gás que passaram nos cortes da avaliação.", _AVALIACAO, _TRES, _SEM_AVALIACAO, "net_pay_m",
       rotular=False),
    _t("ntg", "Reservatório", "N/G", "N/G de {f}", "", 2, "viridis",
       "A parte da formação que é reservatório, de 0 a 1.", _AVALIACAO, _TRES, _SEM_AVALIACAO, "ntg", rotular=False),
    _t("porosidade", "Reservatório", "Porosidade", "porosidade de {f} no net pay", "", 3, "viridis",
       "Quanto da rocha é poro, só nos trechos com pay.", _AVALIACAO, _TRES, _SEM_AVALIACAO, "phi_media_pay", rotular=False),
    _t("agua", "Reservatório", "Água (Sw)", "saturação de água de {f} no net pay", "", 2, "viridis",
       "Quanto do poro é água. Quanto menor, mais óleo ou gás.", _AVALIACAO + " Depende do Rw que você usou.", _TRES,
       _SEM_AVALIACAO, "sw_media_pay", rotular=False),
    _t("hpv", "Reservatório", "HPV", "volume de óleo e gás por área em {f}", "m", 2, "viridis",
       "Net pay × porosidade × (1 − Sw). Junta os três num mapa só: onde há mais óleo e gás.", _AVALIACAO, _TRES,
       _SEM_AVALIACAO, "hpv_m", rotular=False),
    _t("distancia", "Confiança", "Distância ao poço", "distância ao poço mais próximo", "km", 1, "intensidade",
       "Onde o bloco tem dado perto e onde só há estimativa. Mais escuro, mais longe.", "Coordenadas dos poços.",
       "Só o bloco montado. É igual para todas as formações.", geral=True),
    _t("incerteza", "Confiança", "Incerteza", "incerteza do topo de {f}", "m", 0, "intensidade",
       "O quanto o topo pode variar em cada lugar, segundo a krigagem (um desvio-padrão).", "Krigagem dos topos.",
       "Bloco montado com krigagem, com oito poços ou mais na formação. Com outro método, este mapa não existe.",
       "Este mapa sai da krigagem, e o topo desta formação foi feito por outro método ou tem menos de oito poços. Para ter a "
       "incerteza, escolha Krigagem em Montar e monte de novo.", "sigma_m"),
    _t("erro", "Confiança", "Erro em cada poço", "erro do topo de {f} em cada poço", "m", 0, "divergente",
       "Quanto o bloco errou ao prever o poço sem usar esse poço. Vermelho: previu alto demais. Azul: baixo demais.",
       "Validar › Quanto erra.", "Medir o erro antes, em Validar.", "O erro deste topo ainda não foi medido."),
    _t("producao", "Produção", "Produção dos poços", "produção acumulada por poço", "mil m³", 1, "viridis",
       "Círculo maior, mais óleo e água produzidos. A fatia escura é óleo e a azul é água.", "Produção mensal da ANP.",
       "Baixar a produção do campo, em 1 Acervo. É do poço inteiro, não de uma formação.",
       "Nenhum poço do bloco tem produção guardada. Baixe a produção do campo em 1 Acervo › Produção da ANP.", geral=True),
]
POR_TIPO = {c["tipo"]: c for c in CATALOGO}
BASE = ("terreno", "topo", "isopaca")
SO_POCOS = ("erro", "producao")                          # não têm superfície, só um valor em cada poço
GRADES_NOVAS = tuple(c["tipo"] for c in CATALOGO if c["tipo"] not in BASE + SO_POCOS)


def tipo_do_nome(nome: str) -> str:
    """O tipo de um mapa pelo nome dele (`net_pay_acu` → `net_pay`)."""
    return next((t for t in ("terreno", *POR_TIPO) if nome == t or nome.startswith(t + "_")), "")


def numero(v: float, casas: int = 0) -> str:
    s = f"{v:,.{casas}f}"
    if not any(c in "123456789" for c in s):
        s = s.lstrip("-")
    return s.replace("-", "−").replace(",", "X").replace(".", ",").replace("X", ".")


def com_unidade(v: float, casas: int, unidade: str) -> str:
    return numero(v, casas) + ("°" if unidade == "°" else f" {unidade}" if unidade else "")


# ----------------------------------------------------------------------------- contas
def _derivada(z: np.ndarray, passo: float, eixo: int) -> np.ndarray:
    """Diferença central; na borda do dado, a do lado que tem valor."""
    z = np.moveaxis(z, eixo, 0)
    frente, tras = np.full_like(z, np.nan), np.full_like(z, np.nan)
    frente[:-1] = z[1:] - z[:-1]
    tras[1:] = frente[:-1]
    d = np.where(np.isfinite(frente) & np.isfinite(tras), (frente + tras) / 2, np.where(np.isfinite(frente), frente, tras))
    return np.moveaxis(d, 0, eixo) / passo


def inclinacao(z: np.ndarray, passo: float) -> np.ndarray:
    """Mergulho do topo em graus."""
    return np.degrees(np.arctan(np.hypot(_derivada(z, passo, 0), _derivada(z, passo, 1))))


def residuo(z: np.ndarray, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """O topo menos o plano ajustado a ele por mínimos quadrados."""
    ok = np.isfinite(z)
    x, y = x - x[ok].mean(), y - y[ok].mean()
    a = np.c_[x[ok], y[ok], np.ones(int(ok.sum()))]
    c = np.linalg.lstsq(a, z[ok], rcond=None)[0]
    return z - (c[0] * x + c[1] * y + c[2])


def _distancia_km(gu: dict, pe: np.ndarray, pn: np.ndarray) -> np.ndarray:
    d = np.full(gu["E"].shape, np.inf)
    for e, n in zip(pe, pn):
        np.minimum(d, (gu["E"] - e) ** 2 + (gu["N"] - n) ** 2, out=d)
    return np.sqrt(d) / 1000.0


def _amostrar(matriz: list, grade: dict, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """A grade do bloco na grade UTM. Na borda, onde falta um dos quatro vizinhos, vale a célula mais próxima."""
    a = np.array([[np.nan if v is None else v for v in linha] for linha in matriz], float)
    z = mbs.bilinear(a, grade, x, y)
    i = np.clip(np.rint((y - grade["y0"]) / grade["passo"]).astype(int), 0, a.shape[0] - 1)
    j = np.clip(np.rint((x - grade["x0"]) / grade["passo"]).astype(int), 0, a.shape[1] - 1)
    return np.where(np.isfinite(z), z, a[i, j])


def faixa_de_cor(tipo: str, z: np.ndarray) -> tuple[float, float]:
    """Os valores nas pontas da escala de cor."""
    v = z[np.isfinite(z)]
    if tipo == "residuo":                                # o branco fica no zero
        m = float(np.abs(v).max())
        return -m, m
    if tipo == "inclinacao":
        return float(v.min()), float(np.percentile(v, PERCENTIL_INCLINACAO))
    return float(v.min()), float(v.max())


def _posicoes(modelo: dict, gu: dict) -> tuple[np.ndarray, np.ndarray]:
    return utm.para_utm(np.array([q["lat"] for q in modelo["pocos"]], float), np.array([q["lon"] for q in modelo["pocos"]], float),
                        gu["fuso"], gu["sul"])


def _erros(modelo: dict, chave: str) -> dict[str, float]:
    """O mesmo erro que Validar mostra na coluna: o do bloco fechado; sem ele, o das superfícies."""
    linhas = [li for li in (modelo.get("validacao") or {}).get("linhas") or [] if li["chave"] == chave]
    campo = "erro_fechado" if any(li.get("erro_fechado") is not None for li in linhas) else "erro_superficie"
    return {li["poco"]: float(li[campo]) for li in linhas if li.get(campo) is not None}


def _ponto(c: dict, v: float) -> dict:
    texto = f"{c['botao']}: {com_unidade(v, c['casas'], c['unidade'])}"
    if c["tipo"] == "erro":
        lado = "alto" if v > 0 else "baixo"
        texto = f"o bloco previu este topo {numero(abs(v), 1)} m mais {lado}" if round(abs(v), 1) else "o bloco acertou este topo"
    return {"v": v, "texto": texto}


def _producao(p: dict) -> dict | None:
    oleo, agua, gas = (float(p.get(k) or 0) for k in ("oleo_m3", "agua_m3", "gas_mil_m3"))
    if oleo + agua + gas <= 0:
        return None
    texto = (f"óleo {numero(oleo / 1000, 1)} mil m³ · água {numero(agua / 1000, 1)} mil m³ · "
             f"gás {numero(gas / 1000, 1)} milhões de m³ ({p['de'][:7]} a {p['ate'][:7]})")
    return {"v": (oleo + agua) / 1000, "oleo": oleo / 1000, "agua": agua / 1000, "gas": gas / 1000, "texto": texto}


def mapas(modelo: dict, gu: dict, tipos, producao: dict | None = None) -> list[dict]:
    """[{nome, chave, tipo, titulo, curto, unidade, casas, z, pontos}] dos `tipos` pedidos. `z` é None quando só há valores nos
    poços; `pontos`: {poço: {v, texto, …}}, só nos mapas que têm valor por poço."""
    tipos = set(tipos)
    base = mbm.mapas(modelo, gu)
    nomes = {u["chave"]: u["nome"] for u in modelo["legenda"]}
    out = [{**m, "curto": m["titulo"].rsplit(" (", 1)[0], "unidade": "m", "casas": 0, "pontos": None}
           for m in base if m["tipo"] in tipos]
    topos = {m["chave"]: m["z"] for m in base if m["tipo"] == "topo"}
    fora = ~gu["dentro"]

    def por(c, chave, z, pontos=None):
        if z is not None:
            z = np.where(fora, np.nan, z).astype(float)
            if not np.isfinite(z).any():
                z = None
        if z is None and not pontos:
            return
        curto = c["titulo"].format(f=nomes.get(chave, chave))
        out.append({"nome": f"{c['tipo']}_{mbm._seguro(chave)}" if chave else c["tipo"], "chave": chave, "tipo": c["tipo"], "curto": curto,
                    "titulo": f"{curto} ({'graus' if c['unidade'] == '°' else c['unidade']})" if c["unidade"] else curto,
                    "unidade": c["unidade"], "casas": c["casas"], "z": z, "pontos": pontos})

    terreno = None
    if "profundidade" in tipos:
        terreno = next((m["z"] for m in base if m["tipo"] == "terreno"), None)
        if terreno is None and mbs.observacoes(modelo)["terreno"]:
            terreno = mbm._terreno(modelo, gu)
    for c in CATALOGO:
        t = c["tipo"]
        if t not in tipos or t in BASE:
            continue
        if t == "distancia":
            por(c, "", _distancia_km(gu, *_posicoes(modelo, gu)))
        elif t == "producao":
            por(c, "", None, {k: q for k, p in (producao or {}).items() if (q := _producao(p))})
        else:
            for chave in nomes:
                topo = topos.get(chave)
                if t == "profundidade" and topo is not None and terreno is not None:
                    por(c, chave, np.maximum(terreno - topo, 0.0))
                elif t == "inclinacao" and topo is not None:
                    por(c, chave, inclinacao(topo, gu["passo"]))
                elif t == "residuo" and topo is not None:
                    por(c, chave, residuo(topo, gu["E"], gu["N"]))
                elif t == "erro":
                    por(c, chave, None, {k: _ponto(c, v) for k, v in _erros(modelo, chave).items()})
                elif c["prop"]:
                    info = (modelo.get("propriedades") or {}).get(chave) or {}
                    g = (info.get("grades") or {}).get(c["prop"])
                    pontos = {q["id"]: _ponto(c, float(q[c["prop"]])) for q in info.get("pocos") or [] if q.get(c["prop"]) is not None}
                    por(c, chave, None if g is None else _amostrar(g, modelo["grade"], gu["x"], gu["y"]),
                        pontos if t != "incerteza" else None)
    return out


def situacao(modelo: dict, producao: dict | None = None) -> list[dict]:
    """O catálogo com o que este bloco já tem: `n` formações com o mapa, de `de`."""
    chaves = [u["chave"] for u in modelo["legenda"]]
    props = modelo.get("propriedades") or {}
    com_topo = {s["chave"] for s in modelo["superficies"] if s.get("z")}
    fechado = bool((modelo.get("solido") or {}).get("ok"))
    if fechado:
        com_topo = {c["chave"] for c in modelo["solido"]["camadas"]} & set(chaves)
    out = []
    for c in CATALOGO:
        t = c["tipo"]
        if t == "distancia":
            n = 1
        elif t == "producao":
            n = int(any(_producao(p) for p in (producao or {}).values()))
        elif t == "erro":
            n = sum(bool(_erros(modelo, k)) for k in chaves)
        elif c["prop"]:
            n = sum(((props.get(k) or {}).get("grades") or {}).get(c["prop"]) is not None for k in chaves)
        else:
            n = len(com_topo) if t != "isopaca" or fechado else 0
        out.append({**{k: c[k] for k in ("tipo", "grupo", "botao", "unidade", "casas", "paleta", "mostra", "vem", "pede", "falta", "geral")},
                    "n": n, "de": 1 if c["geral"] else len(chaves)})
    return out


# ----------------------------------------------------------------------------- por cima do mapa
def falhas_por_cima(modelo: dict, pasta_projeto: str) -> list[dict]:
    """As falhas do projeto perto dos poços que não cortam este bloco: [{nome, restrito, pontos: [[lat, lon]]}]."""
    cortam = {f.get("id") for f in (modelo.get("parametros") or {}).get("falhas") or []}
    ps = modelo["pocos"]
    return [{k: f[k] for k in ("nome", "restrito", "pontos")}
            for f in mfa.disponiveis(pasta_projeto, [p["lat"] for p in ps], [p["lon"] for p in ps]) if f["id"] not in cortam]


@functools.lru_cache(maxsize=2)
def _ler_estacoes(caminho: str, _mtime: float) -> np.ndarray:
    with open(caminho, encoding="utf-8") as f:
        feats = json.load(f)["features"]
    out = []
    for f in feats:
        c, v = (f.get("geometry") or {}).get("coordinates"), (f.get("properties") or {}).get("bouguer_mGal")
        if c and len(c) >= 2 and isinstance(v, (int, float)):
            out.append((float(c[1]), float(c[0]), float(v)))
    return np.array(out, float).reshape(-1, 3)


def estacoes(modelo: dict, pasta_projeto: str) -> list[tuple[float, float, float]] | None:
    """(lat, lon, anomalia Bouguer em mGal) das estações na área do bloco; None se a camada não foi baixada."""
    r = (mca.indice(pasta_projeto).get("camadas") or {}).get(GRAVIMETRIA)
    if not isinstance(r, dict):
        return None
    try:
        caminho = os.path.join(pasta_projeto, *str(r["arquivo"]).replace("\\", "/").split("/"))
        e = _ler_estacoes(caminho, os.path.getmtime(caminho))
    except (OSError, ValueError, KeyError, TypeError):
        return None
    o, borda = modelo["origem"], mbl.com_margem(np.asarray(modelo["contorno"], float), modelo.get("margem_km") or 0.0)
    la, lo = mbl.para_geo(borda[:, 0], borda[:, 1], o["lat"], o["lon"])
    fa, fo = 0.05 * np.ptp(la), 0.05 * np.ptp(lo)
    perto = (e[:, 0] >= la.min() - fa) & (e[:, 0] <= la.max() + fa) & (e[:, 1] >= lo.min() - fo) & (e[:, 1] <= lo.max() + fo)
    return [tuple(map(float, q)) for q in e[perto]]
