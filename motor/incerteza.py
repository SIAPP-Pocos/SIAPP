"""Faixa de incerteza dos resultados da Viabilidade: baixo, médio e alto, e o que mais pesa.

Refaz a conta da memória de cálculo (as mesmas equações, inclusive as que a pessoa escreveu) com muitas combinações dos valores
que o SIAPP supôs ou que mudam de um poço para outro. Cada um varia entre um mínimo e um máximo (`Memoria.faixas`, com a fonte),
com mais peso perto do valor usado (distribuição triangular). O que a pessoa informou não varia.

- **Baixo e alto**: em 8 de cada 10 combinações o resultado fica entre eles (percentis 10 e 90); **médio** é o do meio.
- **O que mais pesa**: cada valor, sozinho, no mínimo e no máximo, com os outros parados.

As combinações são sempre as mesmas (sorteio de semente fixa, uma por fatia de cada faixa), então a mesma conta dá sempre a mesma
resposta, e um campo na comparação dá o mesmo que na tela de um campo. Os valores variam sem relação uns com os outros.
"""

from __future__ import annotations

import ast
import functools
import zlib

import numpy as np

from . import economia as mec

COMBINACOES = 1000
_FUNCOES = {"min": lambda *a: functools.reduce(np.minimum, a), "max": lambda *a: functools.reduce(np.maximum, a), "abs": np.abs,
            "sqrt": np.sqrt, "exp": np.exp, "ln": np.log, "log10": np.log10}


@functools.lru_cache(maxsize=512)
def _compilada(expr: str):
    return mec.compilar(expr)


def _avaliar(no, valores: dict):
    """A mesma leitura de `economia.avaliar_formula`, para números ou listas de números."""
    if isinstance(no, ast.Expression):
        return _avaliar(no.body, valores)
    if isinstance(no, ast.Constant):
        return np.float64(no.value)
    if isinstance(no, ast.Name):
        return valores[no.id]
    if isinstance(no, ast.UnaryOp):
        v = _avaliar(no.operand, valores)
        return -v if isinstance(no.op, ast.USub) else v
    if isinstance(no, ast.BinOp):
        return mec._OPS[type(no.op)](_avaliar(no.left, valores), _avaliar(no.right, valores))
    return _FUNCOES[no.func.id](*[_avaliar(a, valores) for a in no.args])


def triangular(u: np.ndarray, a: float, moda: float, b: float) -> np.ndarray:
    moda = min(max(moda, a), b)
    f = (moda - a) / (b - a)
    return np.where(u < f, a + np.sqrt(u * (b - a) * (moda - a)), b - np.sqrt((1 - u) * (b - a) * (b - moda)))


def _amostras(simbolo: str) -> np.ndarray:
    """Um número por fatia de 0 a 1, em ordem embaralhada. Depende só do nome, para o campo não mudar com os outros valores."""
    g = np.random.default_rng(zlib.crc32(simbolo.encode()))
    return (g.permutation(COMBINACOES) + g.random(COMBINACOES)) / COMBINACOES


def densidade(fluido: str, pressao_bar, temperatura_c, p: dict) -> np.ndarray:
    """`economia.densidade` para várias pressões e temperaturas de uma vez."""
    k_ = lambda c: mec.constante(p, f"{fluido}_{c}")  # noqa: E731
    tc, pc, w, M, zra, R = k_("tc"), k_("pc") * 1e5, k_("w"), k_("m") / 1000, k_("zra"), mec.R
    P, T = np.broadcast_arrays(np.asarray(pressao_bar, float) * 1e5, np.asarray(temperatura_c, float) + 273.15)
    k = 0.37464 + 1.54226 * w - 0.26992 * w ** 2
    a = 0.45724 * R ** 2 * tc ** 2 / pc * (1 + k * (1 - np.sqrt(T / tc))) ** 2
    b = 0.07780 * R * tc / pc
    A, B = a * P / (R * T) ** 2, b * P / (R * T)
    m = np.zeros(P.shape + (3, 3))
    m[..., 0, 0], m[..., 0, 1], m[..., 0, 2] = 1 - B, -(A - 3 * B * B - 2 * B), A * B - B * B - B ** 3
    m[..., 1, 0] = m[..., 2, 1] = 1.0
    z = np.linalg.eigvals(m)
    B_, A_, s2 = B[..., None], A[..., None], np.sqrt(2)
    vale = (np.abs(z.imag) < 1e-9) & (z.real > B_)
    zr = np.where(vale, z.real, np.nan)
    g = zr - 1 - np.log(zr - B_) - A_ / (2 * s2 * B_) * np.log((zr + (1 + s2) * B_) / (zr + (1 - s2) * B_))
    Z = np.take_along_axis(zr, np.argmin(np.where(np.isnan(g), np.inf, g), axis=-1)[..., None], -1)[..., 0]
    return M / (Z * R * T / P - 0.40768 * (0.29441 - zra) * R * tc / pc)


def _repetir(passos: list[dict], v: dict, p: dict, capacidade: dict | None = None) -> dict:
    """Refaz os passos sobre `v`. Devolve o resultado de cada indicador, por método."""
    out = {}
    for s in passos:
        if s["id"] == "nota":
            if s["resultado_simbolo"] == "rho" and (np.ndim(v["P"]) or np.ndim(v["T"])):
                v["rho"] = densidade(p["fluido"], v["P"], v["T"], p)
            elif s["resultado_simbolo"]:
                v[s["resultado_simbolo"]] = s["resultado"]
            continue
        if s["id"] == "indicador" and capacidade:
            v["capacidade"] = v[capacidade.get(s["metodo"], "E")]
        r = _avaliar(_compilada(s["equacao"]), v)
        if s["id"] == "espaco_poroso":
            r = np.maximum(r, 0.0)
        v[s["resultado_simbolo"]] = r
        if s["id"] in ("indicador", "custo_nivelado"):
            out[s["metodo"]] = r
    return out


def _resumir(y, simbolos: list[str], mem) -> dict | None:
    """Baixo, médio, alto e os pesos; None quando nada do que varia muda o resultado."""
    if np.ndim(y) == 0:
        return None
    sorteio = y[:COMBINACOES]
    sorteio = sorteio[np.isfinite(sorteio)]
    if len(sorteio) < COMBINACOES / 2 or np.ptp(sorteio) <= 1e-9 * abs(float(np.max(np.abs(sorteio)))):
        return None
    baixo, medio, alto = (float(x) for x in np.percentile(sorteio, [10, 50, 90]))
    pesos = []
    for j, s in enumerate(simbolos):
        a, b = float(y[COMBINACOES + 2 * j]), float(y[COMBINACOES + 2 * j + 1])
        if np.isfinite(a) and np.isfinite(b) and abs(b - a) > 0.01 * abs(float(y[-1])):
            f = mem.faixas[s]
            pesos.append({"simbolo": s, "rotulo": mec.SIMBOLOS[s][0], "unidade": mec.SIMBOLOS[s][1], "de": f["min"], "ate": f["max"],
                          "no_min": a, "no_max": b})
    pesos.sort(key=lambda w: -abs(w["no_max"] - w["no_min"]))
    return {"baixo": baixo, "medio": medio, "alto": alto, "pesos": pesos}


def calcular(mem, p: dict, linhas: list[dict], metodos: dict, capacidade: dict) -> dict:
    """Põe `incerteza` e `faixa` em cada linha e `incerteza` em cada método (a capacidade). Devolve em `fora` o que também é
    aproximado mas não tem faixa publicada, e por isso ficou parado."""
    simbolos = [s for s in mem.faixas if mem.valores.get(s) is not None]
    n = COMBINACOES + 2 * len(simbolos) + 1
    v = {e["simbolo"]: e["valor"] for e in mem.entradas}
    for j, s in enumerate(simbolos):
        f, base = mem.faixas[s], float(mem.valores[s])
        x = np.full(n, base)
        x[:COMBINACOES] = triangular(_amostras(s), f["min"], base, f["max"])
        x[COMBINACOES + 2 * j], x[COMBINACOES + 2 * j + 1] = f["min"], f["max"]
        v[s] = x
    with np.errstate(all="ignore"):
        if simbolos:
            _repetir(mem.passos, v, p)
        for k, mt in metodos.items():
            mt["incerteza"] = _resumir(v.get(capacidade[k]), simbolos, mem) if simbolos and mt.get("valor") else None
        for l in linhas:
            r = _repetir(l["memoria"], {**v, "dist": l["distancia_km"]}, p, capacidade) if simbolos else {}
            l["incerteza"] = {k: x for k, x in ((k, _resumir(y, simbolos, mem)) for k, y in r.items() if k in metodos) if x}
            l["faixa"] = {k: ([l["incerteza"][k]["baixo"], l["incerteza"][k]["alto"]] if k in l["incerteza"] else None)
                          for k, y in l["indicadores"].items() if y is not None}
    fora: list[str] = []
    for l in linhas[:1]:
        for s in l["memoria"]:
            fora += [x for x in s["aproximados"] if x not in simbolos and x not in fora]
    return {"fora": [mec.SIMBOLOS.get(x, (x, ""))[0] for x in fora]}
