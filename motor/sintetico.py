"""Sismograma sintético: como as camadas do poço apareceriam na sísmica.

Entram o sônico (Δt) e a densidade do poço, já abertos na aba Perfis. A conta, na ordem:

1. as duas curvas vão para uma grade comum de meio pé. Falha maior que `LACUNA_M` é ligada em linha reta, só para o tempo
   poder ser somado, e o trecho fica marcado como sem perfil;
2. impedância Z = ρ · V, com V = 304.800 / Δt (Δt em µs/pé, V em m/s);
3. tempo: soma de 2 · Δz / V, com Δz **vertical** (pelo direcional do poço; sem ele, pela tabela da sísmica de poço; sem os dois,
   a profundidade medida, com aviso);
4. havendo sísmica de poço (checkshot), o tempo do sônico é corrigido para passar pelos níveis dela: a diferença nos níveis é
   repartida em linha reta entre um e outro. Sem ela, o tempo começa em zero no topo do perfil: serve para ver a forma, não
   para localizar o topo num volume sísmico;
5. a impedância vai para uma grade de tempo de 1 ms (média de ln Z em cada intervalo, que não perde camada fina) e sai o
   coeficiente de reflexão R = (Z₂ − Z₁) / (Z₂ + Z₁);
6. R convoluído com uma ondícula de Ricker de fase zero, na frequência de pico escolhida.

O que a conta **não** tem: múltiplas, absorção, ruído, efeito do afastamento, arrombamento do poço e invasão. Ele é um modelo do
perfil, não uma sísmica medida.

Gardner, Gardner e Gregory (1974), "Formation velocity and density — the diagnostic basics for stratigraphic traps",
Geophysics 39(6): ρ = 0,23 · V^0,25 (V em pé/s, ρ em g/cm³). Só entra quando a pessoa escolhe, no lugar da densidade.
"""

from __future__ import annotations

import glob
import os

import numpy as np

from . import perfis as mpf
from .avaliacao import _densidade_gcc, _dt_us_pe

PASSO_M = 0.1524
PASSO_MS = 1.0
LACUNA_M = 5.0
PE_M = 0.3048
FREQUENCIA = 30.0
LIMITES_F = (5.0, 150.0)
# leitura fora destes limites não é rocha (ferramenta no revestimento, no ar ou fora de escala)
LIMITES_DT = (35.0, 250.0)
LIMITES_RHO = (1.2, 3.3)
JANELA_CONTRASTE_M = 10.0
GARDNER = {"a": 0.23, "b": 0.25}
FORTE, MEDIA = 0.5, 0.2


class ErroSintetico(ValueError):
    pass


def opcoes(pasta_cache: str, classificador: mpf.Classificador) -> dict[str, list[dict]]:
    """Curvas de sônico e de densidade de todos os perfis já abertos do poço, a preferida primeiro."""
    saida: dict[str, list] = {"DT": [], "RHOB": []}
    for caminho in sorted(glob.glob(os.path.join(glob.escape(pasta_cache), "*.inventario.json"))):
        arquivo = os.path.basename(caminho)[: -len(".inventario.json")]
        inv = mpf.ler_inventario(pasta_cache, arquivo)
        for q in (inv or {}).get("quadros", []):
            for c in q.get("curvas", []):
                fam = classificador.familia(c["mnemonico"], c.get("unidade"))
                if fam in saida and c.get("dimensao", 1) == 1 and c.get("n_validas"):
                    saida[fam].append({"arquivo": arquivo, "quadro": q["nome"], "mnemonico": c["mnemonico"],
                                       "unidade": c.get("unidade") or "", "topo_m": c.get("topo_m"), "base_m": c.get("base_m"),
                                       "_ordem": (classificador.prioridade(fam, c["mnemonico"]), -c["n_validas"])})
    for lista in saida.values():
        lista.sort(key=lambda x: x["_ordem"])
        for x in lista:
            del x["_ordem"]
    return saida


def _curva(pasta_cache: str, ref: dict, familia: str) -> tuple[np.ndarray, np.ndarray]:
    q = mpf.carregar_quadro(pasta_cache, ref["arquivo"], ref["quadro"])
    if ref["mnemonico"] not in q:
        raise ErroSintetico(f"A curva {ref['mnemonico']} não está mais no arquivo.")
    prof, v = q["__prof__"], np.asarray(q[ref["mnemonico"]], float)
    v = _dt_us_pe(v, ref.get("unidade")) if familia == "DT" else _densidade_gcc(v, ref.get("unidade"))
    lo, hi = LIMITES_DT if familia == "DT" else LIMITES_RHO
    with np.errstate(invalid="ignore"):
        ok = np.isfinite(prof) & np.isfinite(v) & (v >= lo) & (v <= hi)
    if ok.sum() < 20:
        raise ErroSintetico(f"A curva {ref['mnemonico']} quase não tem leituras entre {lo:g} e {hi:g} "
                            f"{'µs/pé' if familia == 'DT' else 'g/cm³'}.")
    p, inv = np.unique(prof[ok], return_index=True)
    return p, v[ok][inv]


def _na_grade(grade: np.ndarray, p: np.ndarray, v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Valor na grade e onde ele só liga as duas pontas de uma falha."""
    k = np.clip(np.searchsorted(p, grade), 1, len(p) - 1)
    return np.interp(grade, p, v), (p[k] - p[k - 1]) > LACUNA_M


def ricker(f: float, dt_ms: float = PASSO_MS) -> np.ndarray:
    """Ondícula de Ricker de fase zero, com 1 no centro."""
    n = int(np.ceil(1.5 * 1000 / f / dt_ms))
    a = (np.pi * f * np.arange(-n, n + 1) * dt_ms / 1000) ** 2
    return (1 - 2 * a) * np.exp(-a)


def gardner(v_m_s):
    return GARDNER["a"] * (np.asarray(v_m_s, float) / PE_M) ** GARDNER["b"]


def _vertical(grade: np.ndarray, trajetoria: dict | None, niveis: list[dict]) -> tuple[np.ndarray, str]:
    if trajetoria and len(trajetoria.get("md") or []) > 1:
        from . import direcionais as mdi
        return mdi.posicao(trajetoria, grade)[2], "direcional"
    com = [(n["md"], n["tvd"]) for n in niveis if n.get("tvd") is not None]
    if len(com) > 1:
        m, t = np.array(com, float).T
        r = np.interp(grade, m, t)                       # fora dos níveis, segue vertical
        return np.where(grade < m[0], t[0] - (m[0] - grade), np.where(grade > m[-1], t[-1] + grade - m[-1], r)), "checkshot"
    return grade.copy(), "medida"


def _amarrar(grade: np.ndarray, twt: np.ndarray, niveis: list[dict]) -> tuple[np.ndarray, dict | None]:
    """O tempo do sônico corrigido para passar pelos níveis da sísmica de poço, ou o próprio tempo se ela não serve."""
    if len(niveis) < 2:
        return twt, None
    md, t = np.array([n["md"] for n in niveis], float), np.array([n["twt"] for n in niveis], float)
    z0, z1 = max(grade[0], md[0]), min(grade[-1], md[-1])
    if z1 <= z0:
        return twt, None
    # os níveis de dentro do perfil e, nas pontas, o tempo interpolado entre os níveis que as cercam
    pontos = np.unique(np.concatenate([[z0], md[(md > z0) & (md < z1)], [z1]]))
    deriva = np.interp(pontos, md, t) - np.interp(pontos, grade, twt)
    corrigido = twt + np.interp(grade, pontos, deriva)
    info = {"niveis": int(((md >= grade[0]) & (md <= grade[-1])).sum()), "de": round(float(z0), 1), "ate": round(float(z1), 1),
            "correcao_ms": round(float(np.max(np.abs(deriva - deriva[0]))), 1), "metodo": "correcao"}
    if (np.diff(corrigido) <= 0).any():
        # sônico e sísmica de poço discordam demais: dentro dos níveis vale só a sísmica de poço
        dentro = np.interp(grade, md, t)
        corrigido = np.where(grade < z0, twt + deriva[0], np.where(grade > z1, twt + deriva[-1], dentro))
        info["metodo"] = "so_checkshot"
        if (np.diff(corrigido) <= 0).any():
            raise ErroSintetico("A tabela tempo × profundidade da sísmica de poço anda para trás; confira o arquivo.")
    return corrigido, info


def _forca(a: float) -> str:
    return "forte" if a >= FORTE else "média" if a >= MEDIA else "fraca"


def _no_topo(t0: float, tempo: np.ndarray, sint: np.ndarray, maximo: float, f: float) -> dict:
    """O pico ou o vale mais forte a até um quarto de período do topo."""
    k = np.flatnonzero(np.abs(tempo - t0) <= 250.0 / f)
    if not len(k) or maximo <= 0:
        return {}
    j = k[np.argmax(np.abs(sint[k]))]
    rel = float(abs(sint[j]) / maximo)
    return {"reflexo": "pico" if sint[j] > 0 else "vale", "forca": _forca(rel), "relativa": round(rel, 3),
            "twt_reflexo": round(float(tempo[j]), 1)}


def calcular(pasta_cache: str, dt: dict, rhob: dict | None, *, frequencia: float = FREQUENCIA, polaridade: str = "normal",
             niveis: list[dict] | None = None, trajetoria: dict | None = None, topos: list[dict] | None = None,
             topo=None, base=None) -> dict:
    """`dt`, `rhob`: {arquivo, quadro, mnemonico, unidade}; `rhob` None = densidade pela correlação de Gardner.
    `niveis`: [{md, twt (ms), tvd}] da sísmica de poço. `topos`: [{nome, md, fonte}]. `topo`, `base`: trecho, em metros."""
    f = float(frequencia)
    if not LIMITES_F[0] <= f <= LIMITES_F[1]:
        raise ErroSintetico(f"A frequência precisa ficar entre {LIMITES_F[0]:g} e {LIMITES_F[1]:g} Hz.")
    if polaridade not in ("normal", "inversa"):
        raise ErroSintetico("Polaridade desconhecida.")
    niveis = sorted((n for n in niveis or [] if n.get("md") is not None and n.get("twt") is not None), key=lambda n: n["md"])
    p_dt, v_dt = _curva(pasta_cache, dt, "DT")
    p_rho, v_rho = _curva(pasta_cache, rhob, "RHOB") if rhob else (p_dt, None)
    z0, z1 = max(p_dt[0], p_rho[0]), min(p_dt[-1], p_rho[-1])
    if topo is not None:
        z0 = max(z0, float(topo))
    if base is not None:
        z1 = min(z1, float(base))
    if z1 - z0 < 30:
        raise ErroSintetico("O sônico e a densidade precisam ter ao menos 30 m em comum" +
                            (" no trecho escolhido." if topo is not None or base is not None else "."))
    grade = np.arange(z0, z1, PASSO_M)
    dt_g, falha = _na_grade(grade, p_dt, v_dt)
    vel = 1e6 * PE_M / dt_g
    if rhob:
        rho, falha_rho = _na_grade(grade, p_rho, v_rho)
        falha = falha | falha_rho
    else:
        rho = gardner(vel)
    z = vel * rho                                          # m/s · g/cm³
    tvd, origem_tvd = _vertical(grade, trajetoria, niveis)
    dz = np.diff(tvd)
    if (dz <= 0).any():
        raise ErroSintetico("Há trecho horizontal ou ascendente neste poço, e o sismograma sintético é de incidência vertical. "
                            "Escolha a base acima desse trecho.")
    lentidao = 1 / vel
    twt = np.concatenate([[0.0], np.cumsum(1000 * dz * (lentidao[1:] + lentidao[:-1]))])
    twt, amarracao = _amarrar(grade, twt, niveis)

    # tempo regular: média de ln Z em cada intervalo de 1 ms, pela integral acumulada
    ln = np.log(z)
    acum = np.concatenate([[0.0], np.cumsum(np.diff(twt) * (ln[1:] + ln[:-1]) / 2)])
    bordas = np.arange(np.ceil(twt[0]), np.floor(twt[-1]) + PASSO_MS / 2, PASSO_MS)
    if len(bordas) < 20:
        raise ErroSintetico("O trecho é curto demais em tempo para um sismograma.")
    ln_t = np.diff(np.interp(bordas, twt, acum)) / PASSO_MS
    tempo = bordas[1:-1]
    r = np.tanh(np.diff(ln_t) / 2)                         # = (Z₂ − Z₁) / (Z₂ + Z₁)
    onda = ricker(f)
    sint = np.convolve(r, onda, mode="full")[len(onda) // 2: len(onda) // 2 + len(r)]
    if polaridade == "inversa":
        sint = -sint
    maximo = float(np.abs(sint).max())

    def media(a: float, b: float) -> tuple[float, float] | None:
        m = (grade >= a) & (grade < b) & ~falha
        return (float(np.exp(ln[m].mean())), float(vel[m].mean())) if m.sum() * PASSO_M >= 1 else None
    saida_topos = []
    for t in sorted(topos or [], key=lambda x: x["md"]):
        md = float(t["md"])
        if not grade[0] < md < grade[-1]:
            continue
        t0 = float(np.interp(md, grade, twt))
        acima, abaixo = media(md - JANELA_CONTRASTE_M, md), media(md, md + JANELA_CONTRASTE_M)
        item = {"nome": t["nome"], "fonte": t.get("fonte") or "", "md": round(md, 2), "tvd": round(float(np.interp(md, grade, tvd)), 2),
                "twt": round(t0, 1), "z_acima": round(acima[0]) if acima else None, "z_abaixo": round(abaixo[0]) if abaixo else None,
                "r": round((abaixo[0] - acima[0]) / (abaixo[0] + acima[0]), 4) if acima and abaixo else None,
                "v_abaixo": round(abaixo[1]) if abaixo else None, "resolucao_m": round(abaixo[1] / (4 * f), 1) if abaixo else None}
        if acima and abaixo:
            item.update(_no_topo(t0, tempo, sint, maximo, f))
        saida_topos.append(item)

    def trechos(m: np.ndarray) -> list[dict]:
        lim = np.flatnonzero(np.diff(np.concatenate([[False], m, [False]]).astype(int)))
        return [{"topo": round(float(grade[a]), 1), "base": round(float(grade[b - 1]), 1), "twt_topo": round(float(twt[a]), 1),
                 "twt_base": round(float(twt[b - 1]), 1)} for a, b in zip(lim[::2], lim[1::2])]
    falhas = trechos(falha)
    v_med = float((tvd[-1] - tvd[0]) / (twt[-1] - twt[0]) * 2000)
    avisos = []
    if amarracao is None:
        avisos.append("Sem sísmica de poço neste trecho: o tempo começa em zero no topo do perfil. Compare a forma com a "
                      "sísmica, não o tempo.")
    elif amarracao["metodo"] == "so_checkshot":
        avisos.append("O sônico e a sísmica de poço discordam demais: o tempo segue só a sísmica de poço, em linha reta entre os níveis.")
    if amarracao and (amarracao["de"] - grade[0] > 50 or grade[-1] - amarracao["ate"] > 50):
        avisos.append(f"A sísmica de poço cobre só de {amarracao['de']:.0f} a {amarracao['ate']:.0f} m deste perfil. Fora daí, o tempo "
                      "vem do sônico.")
    if origem_tvd == "medida":
        avisos.append("Sem direcional deste poço: a profundidade medida foi tratada como vertical. Em poço inclinado, os tempos "
                      "saem maiores que os reais.")
    if not rhob:
        avisos.append("A densidade foi estimada do sônico (Gardner). Sal, carvão e anidrita fogem dessa relação.")
    if falhas:
        avisos.append(f"{len(falhas)} trecho(s) sem perfil, somando {sum(x['base'] - x['topo'] for x in falhas):.0f} m, foram ligados em "
                      "linha reta. Não leia reflexo neles.")
    return {"tempo": tempo, "md": np.interp(tempo, twt, grade), "tvd": np.interp(tempo, twt, tvd), "vel": np.interp(tempo, twt, vel),
            "rho": np.interp(tempo, twt, rho), "z": np.exp((ln_t[1:] + ln_t[:-1]) / 2), "r": r, "sintetico": sint, "topos": saida_topos,
            "falhas": falhas, "amarracao": amarracao, "origem_tvd": origem_tvd, "avisos": avisos, "frequencia": f,
            "polaridade": polaridade, "gardner": not rhob, "curvas": {"DT": dt, "RHOB": rhob}, "topo_m": round(float(grade[0]), 1),
            "base_m": round(float(grade[-1]), 1), "v_media": round(v_med), "resolucao_m": round(v_med / (4 * f), 1),
            "tempo_absoluto": amarracao is not None}


def para_tela(r: dict) -> dict:
    casas = {"tempo": 1, "md": 1, "tvd": 1, "vel": 0, "rho": 3, "z": 0, "r": 5, "sintetico": 5}
    return {k: ([round(float(x), casas[k]) for x in v] if k in casas else v) for k, v in r.items()}


def _csv(cabecalho: list[str], linhas) -> str:
    def t(v):
        return "" if v is None else str(v).replace(".", ",") if isinstance(v, (int, float)) else str(v).replace(";", ",")
    return "\n".join([";".join(cabecalho)] + [";".join(t(v) for v in x) for x in linhas]) + "\n"


def csv_series(r: dict) -> str:
    d = para_tela(r)
    return _csv(["TWT_ms", "MD_m", "TVD_m", "V_m_s", "RHO_g_cm3", "Z", "R", "sintetico"],
                zip(*(d[k] for k in ("tempo", "md", "tvd", "vel", "rho", "z", "r", "sintetico"))))


def csv_topos(r: dict) -> str:
    cols = ("nome", "fonte", "md", "tvd", "twt", "z_acima", "z_abaixo", "r", "reflexo", "forca", "resolucao_m")
    return _csv(["Topo", "Fonte", "MD_m", "TVD_m", "TWT_ms", "Z_acima", "Z_abaixo", "R", "Reflexo", "Forca", "Espessura_minima_m"],
                ([x.get(k) for k in cols] for x in r["topos"]))
