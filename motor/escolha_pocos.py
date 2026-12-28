"""O que ajuda a decidir quais poços entram no bloco: a ficha curta de cada poço no mapa de Modelagem › Montar.

Usa os mesmos topos e a mesma conta da checagem (`motor/checagem.py`); aqui ela sai para todos os poços, não só para os que
passam do limite do aviso. Nada é tirado do bloco sem a pessoa clicar.
"""

from __future__ import annotations

import math

import numpy as np

from . import bloco as mbl
from . import checagem as mck
from .banco import Banco

MAX_CONTA = 400                # acima disso, a comparação com os vizinhos demora demais para refazer a cada clique
MAX_VIZINHOS = 300
FOLGA_VIZINHOS = 0.6           # quanto a área dos vizinhos passa da dos poços, de cada lado
FOLGA_MIN_KM = 2.0
CADASTRO = ("campo", "reclassificacao", "situacao", "inicio", "lat", "lon", "prof_sondador")


def _cadastro(linhas) -> dict[str, dict]:
    out = {}
    for r in linhas:
        prof = float(r["prof_sondador"]) if r["prof_sondador"] and r["prof_sondador"] > 0 else None    # 0 na ANP é "sem o dado"
        out[r["id"]] = {"campo": r["campo"] or "", "resultado": r["reclassificacao"] or "", "situacao": r["situacao"] or "",
                        "ano": (r["inicio"] or "")[:4], "prof": prof, "lat": r["lat"], "lon": r["lon"]}
    return out


def _ler(banco: Banco, ids: list[str]) -> dict[str, dict]:
    out = {}
    with banco.conexao() as c:
        for i in range(0, len(ids), 900):
            parte = ids[i:i + 900]
            out |= _cadastro(c.execute(f"SELECT id, {', '.join(CADASTRO)} FROM pocos WHERE lat IS NOT NULL AND lon IS NOT NULL "
                                       f"AND id IN ({','.join('?' * len(parte))})", parte).fetchall())
    return out


def _topos(banco: Banco, ids: list[str], nivel: str, nomes: dict | None) -> list[dict]:
    ps, _ = mck._colunas(banco, ids, nivel if nivel in mbl.NIVEIS and nivel != "zonas" else "formacoes", nomes or {})
    return [p for p in ps if not p.get("sem_coordenadas")]


def do_bloco(banco: Banco, pocos: list[str], *, nivel: str = "formacoes", nomes: dict | None = None) -> dict:
    """{pocos: {id: {campo, resultado, situacao, ano, prof, lat, lon, n_topos, poucos, desvio, fora}}, comum, comparado}.
    `desvio`: {nome, m} da formação que mais difere do que os vizinhos indicam; None sem poços para comparar."""
    ids = list(dict.fromkeys(p for p in pocos if p))
    out = _ler(banco, ids)
    if len(ids) > MAX_CONTA:
        return {"pocos": out, "comum": None, "comparado": False}
    ps = [p for p in _topos(banco, ids, nivel, nomes) if p["id"] in out]
    if not ps:
        return {"pocos": out, "comum": None, "comparado": False}
    com = [len(p["unidades"]) for p in ps if p["unidades"]]
    comum = int(np.median(com)) if com else 0
    for p in ps:
        n = len(p["unidades"])
        out[p["id"]] |= {"n_topos": n, "poucos": len(com) >= 3 and n < comum / 2, "desvio": None, "fora": False}
    longe = set(mck._tirar_longe(ps)) if len(ps) >= 3 else set()
    if len(ps) - len(longe) >= 3:
        ps = [p for p in ps if p["id"] not in longe]
    x, y, _, _ = mbl.plano([p["lat"] for p in ps], [p["lon"] for p in ps])
    for p, a, b in zip(ps, x, y):
        p["xy"] = (float(a), float(b))
    nome = {u["chave"]: u["nome"] for p in ps for u in p["unidades"]}
    maiores: dict = {}
    fora = {f["poco"]: f["unidades"][0] for f in mck._fora_do_padrao(ps, nome, maiores)}        # o mesmo limite do aviso da checagem
    for pid, (ch, v) in maiores.items():
        out[pid] |= {"fora": pid in fora, "desvio": {"nome": nome[ch], "m": v}}
    return {"pocos": out, "comum": comum, "comparado": True}


def vizinhos(banco: Banco, pocos: list[str], *, nivel: str = "formacoes", nomes: dict | None = None) -> dict:
    """Poços do cadastro em volta dos do bloco, os mais perto do centro primeiro: {pocos: {id: ...}, a_mais}."""
    dentro = _ler(banco, list(dict.fromkeys(p for p in pocos if p)))
    if not dentro:
        return {"pocos": {}, "a_mais": 0}
    la, lo = [p["lat"] for p in dentro.values()], [p["lon"] for p in dentro.values()]
    c0, c1 = (min(la) + max(la)) / 2, (min(lo) + max(lo)) / 2
    k = math.cos(math.radians(c0)) or 1e-6
    dy = max((max(la) - min(la)) * FOLGA_VIZINHOS, FOLGA_MIN_KM / 111.2)
    dx = max((max(lo) - min(lo)) * FOLGA_VIZINHOS, FOLGA_MIN_KM / 111.2 / k)
    with banco.conexao() as c:
        perto = _cadastro(c.execute(f"SELECT id, {', '.join(CADASTRO)} FROM pocos WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?",
                                    (min(la) - dy, max(la) + dy, min(lo) - dx, max(lo) + dx)).fetchall())
    fora = sorted(((i, p) for i, p in perto.items() if i not in dentro),
                  key=lambda t: math.hypot(t[1]["lat"] - c0, (t[1]["lon"] - c1) * k))
    out = dict(fora[:MAX_VIZINHOS])
    for p in _topos(banco, list(out), nivel, nomes):
        out[p["id"]]["n_topos"] = len(p["unidades"])
    return {"pocos": out, "a_mais": max(0, len(fora) - MAX_VIZINHOS)}
