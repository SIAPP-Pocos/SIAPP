"""Temperatura do subsolo pelos AGPs: um ponto por poço para o mapa e um resumo por bacia.

De onde vem: a seção "temperatura extrapolada" do AGP (°F, profundidade medida). Ela traz a temperatura no fundo de cada corrida
de perfis, muitas vezes já levada ao equilíbrio pelo método de Lachenbruch e Brewer; a que vem como "dado não revisto" pode
estar fria demais, porque a lama esfria o poço.

**O gradiente escrito no AGP não é usado.** Ele é a temperatura inteira dividida pela profundidade, como se a superfície estivesse a
0 °F (−18 °C). Nas 52 leituras de 14 bacias conferidas em 28/12/2026, T − gradiente × profundidade deu sempre entre −1,5 e
1,8 °F. Por isso ele sai perto do dobro do real, e maior quanto mais raso o poço. Aqui a conta é

    G = (T − Ts) / z

com Ts, a temperatura média do terreno, informada pela pessoa, e z na vertical quando há arquivo direcional.

Entre duas leituras do mesmo poço a temperatura vai em linha reta; **abaixo da mais funda não há valor**: o mapa não inventa
temperatura para baixo do dado. Poço no mar fica de fora: a conta precisaria da lâmina d'água e da temperatura do fundo do mar.
"""

from __future__ import annotations

import csv
import io
import json

import numpy as np

from . import direcionais as mdi
from .banco import Banco

SUPERFICIE_C = 25.0
PROF_MINIMA_M = 500.0
LIMITES_SUPERFICIE = (0.0, 40.0)
MAX_GRADIENTE = 100.0                 # °C/km; acima disso a leitura ou a profundidade está errada
MIN_POCOS_RETA, MIN_FAIXA_RETA_M = 10, 1000.0


class ErroTemperatura(ValueError):
    pass


def f_para_c(f: float) -> float:
    return (f - 32.0) * 5.0 / 9.0


def revista(metodo: str) -> bool:
    """O AGP diz por que método a temperatura foi levada ao equilíbrio?"""
    m = (metodo or "").upper()
    return bool(m) and "NAO REVISTO" not in m and "NÃO REVISTO" not in m


def leituras(banco: Banco) -> list[dict]:
    """Um item por poço com coordenadas: {poco, bacia, campo, lat, lon, mar, vertical, pontos: [{md, z, t, metodo, revista, corrida}]}."""
    with banco.conexao() as c:
        linhas = [dict(r) for r in c.execute(
            """SELECT a.poco_id AS poco, a.caminho, coalesce(nullif(p.bacia, ''), a.bacia) AS bacia, p.campo, p.lat, p.lon, p.terra_mar,
                      json_extract(a.dados, '$.temperaturas') AS temperaturas
               FROM agp a JOIN pocos p ON p.id = a.poco_id
               WHERE a.dados IS NOT NULL AND p.lat IS NOT NULL AND p.lon IS NOT NULL
                     AND json_array_length(a.dados, '$.temperaturas') > 0
               ORDER BY a.poco_id, coalesce(a.confere, 1) DESC, a.tamanho DESC, a.lido_em DESC""")]
        com_direcional = {r[0] for r in c.execute("SELECT DISTINCT poco_id FROM direcionais WHERE dados IS NOT NULL")}
    saida, vistos = [], set()
    for r in linhas:
        if r["poco"] in vistos:                              # vale um AGP por poço, o mesmo que a ficha mostra primeiro
            continue
        vistos.add(r["poco"])
        traj = mdi.do_poco(banco, r["poco"]) if r["poco"] in com_direcional else None
        por_prof: dict[float, dict] = {}
        for t in json.loads(r["temperaturas"]):
            md, f = t.get("prof"), t.get("temperatura_f")
            if not md or f is None or md <= 0:
                continue
            z = float(mdi.posicao(traj, md)[2][0]) if traj else float(md)
            if z <= 0:
                continue
            p = {"md": float(md), "z": z, "t": f_para_c(f), "f": float(f), "metodo": t.get("metodo") or "",
                 "revista": revista(t.get("metodo") or ""), "corrida": t.get("corrida") or ""}
            velho = por_prof.get(p["md"])
            if velho is None or (p["revista"] and not velho["revista"]):
                por_prof[p["md"]] = p
        if por_prof:
            saida.append({"poco": r["poco"], "bacia": r["bacia"] or "", "campo": r["campo"] or "", "lat": r["lat"], "lon": r["lon"],
                          "mar": (r["terra_mar"] or "").upper().startswith("M"), "vertical": traj is not None, "caminho": r["caminho"],
                          "pontos": sorted(por_prof.values(), key=lambda p: p["z"])})
    return saida


def temperatura_a(pontos: list[dict], superficie: float, z: float) -> float | None:
    """Temperatura na profundidade vertical z, em linha reta entre a superfície e as leituras. None abaixo da mais funda."""
    if not pontos or z > pontos[-1]["z"]:
        return None
    return float(np.interp(z, [0.0] + [p["z"] for p in pontos], [superficie] + [p["t"] for p in pontos]))


def _reta(pocos: list[dict]) -> dict | None:
    """Reta T × z das leituras de uma bacia: a superfície que ela aponta não depende da que a pessoa informou."""
    z, t = (np.array([p[k] for w in pocos for p in w["usados"]]) for k in ("z", "t"))
    if len(pocos) < MIN_POCOS_RETA or np.ptp(z) < MIN_FAIXA_RETA_M:
        return None
    b, a = np.polyfit(z, t, 1)
    return {"superficie": float(a), "gradiente": float(b * 1000), "n": len(z)}


def mapa(banco: Banco, *, superficie: float = SUPERFICIE_C, prof_minima: float = PROF_MINIMA_M, so_revistas: bool = False,
         modo: str = "gradiente", profundidade: float | None = None) -> dict:
    """`modo`: "gradiente" (°C/km) ou "temperatura" (°C em `profundidade`, na vertical)."""
    if modo not in ("gradiente", "temperatura"):
        raise ErroTemperatura("Escolha o gradiente ou a temperatura.")
    if not LIMITES_SUPERFICIE[0] <= superficie <= LIMITES_SUPERFICIE[1]:
        raise ErroTemperatura("Temperatura do terreno: use um valor de 0 a 40 °C.")
    if not 0 <= prof_minima <= 5000:
        raise ErroTemperatura("Profundidade mínima: use um valor de 0 a 5.000 m.")
    if modo == "temperatura" and (profundidade is None or not 0 < profundidade <= 8000):
        raise ErroTemperatura("Informe a profundidade, de 1 a 8.000 m.")
    fora = {"mar": 0, "rasos": 0, "improvaveis": 0, "sem_alcance": 0}
    pocos = []
    todos = leituras(banco)
    for w in todos:
        if w["mar"]:
            fora["mar"] += 1
            continue
        usados = [p for p in w["pontos"] if p["z"] >= prof_minima and (p["revista"] or not so_revistas)]
        if not usados:
            fora["rasos"] += 1
            continue
        fundo = usados[-1]
        g = (fundo["t"] - superficie) / fundo["z"] * 1000
        if not 0 < g <= MAX_GRADIENTE:
            fora["improvaveis"] += 1
            continue
        valor = g if modo == "gradiente" else temperatura_a(usados, superficie, profundidade)
        if valor is None:
            fora["sem_alcance"] += 1
            continue
        pocos.append({**w, "usados": usados, "fundo": fundo, "gradiente": g, "valor": valor})
    por_bacia: dict[str, list] = {}
    for w in pocos:
        por_bacia.setdefault(w["bacia"], []).append(w)
    bacias = []
    for b, ws in sorted(por_bacia.items(), key=lambda x: (-len(x[1]), x[0])):
        v = np.array([w["valor"] for w in ws])
        q = np.percentile(v, [25, 50, 75])
        bacias.append({"bacia": b, "n": len(ws), "mediana": float(q[1]), "p25": float(q[0]) if len(ws) >= 4 else None,
                       "p75": float(q[2]) if len(ws) >= 4 else None, "reta": _reta(ws)})
    return {"modo": modo, "profundidade": profundidade if modo == "temperatura" else None, "superficie": superficie,
            "prof_minima": prof_minima, "so_revistas": so_revistas, "pocos": pocos, "bacias": bacias, "fora": fora, "lidos": len(todos)}


def para_tela(r: dict) -> dict:
    pocos = [{"poco": w["poco"], "bacia": w["bacia"], "campo": w["campo"], "lat": w["lat"], "lon": w["lon"], "valor": round(w["valor"], 2),
              "gradiente": round(w["gradiente"], 2), "t": round(w["fundo"]["t"], 1), "z": round(w["fundo"]["z"], 1),
              "md": w["fundo"]["md"], "metodo": w["fundo"]["metodo"], "revista": w["fundo"]["revista"], "vertical": w["vertical"],
              "leituras": len(w["usados"])} for w in r["pocos"]]
    return {**r, "pocos": pocos}


def csv_pocos(r: dict) -> str:
    """Uma linha por leitura usada."""
    s = io.StringIO()
    e = csv.writer(s, delimiter=";", lineterminator="\n")

    def v(x, casas=2):
        return "" if x is None else f"{x:.{casas}f}".replace(".", ",")
    e.writerow(["poco", "bacia", "campo", "lat", "lon", "corrida", "prof_medida_m", "prof_vertical_m", "vertical_pelo_direcional",
                "temperatura_F", "temperatura_C", "metodo_no_AGP", "superficie_informada_C", "gradiente_do_poco_C_km", "arquivo"])
    for w in r["pocos"]:
        for p in w["usados"]:
            e.writerow([w["poco"], w["bacia"], w["campo"], v(w["lat"], 6), v(w["lon"], 6), p["corrida"], v(p["md"], 1), v(p["z"], 1),
                        "sim" if w["vertical"] else "não", v(p["f"], 1), v(p["t"], 1), p["metodo"], v(r["superficie"], 1),
                        v(w["gradiente"]), w["caminho"]])
    return s.getvalue()
