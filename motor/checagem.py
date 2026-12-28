"""Checagem dos poços antes de montar o bloco: o que pode sair errado, em que poço e o que dá para fazer.

Lê os topos como a montagem os lê (`motor/bloco.montar`), com a ficha da bacia aplicada, e devolve uma lista de avisos.
Cada aviso diz o que foi visto, o que o bloco faz com isso e as escolhas possíveis. Nada muda sem a pessoa escolher.

- `precisa`: muda as camadas do bloco e pede uma decisão (nomes repetidos, ordem trocada, topo fora do padrão);
- `olhar`: limite dos dados, bom saber (formação que falta num poço, poço que não chegou ao fundo, sem trajetória).

O **topo fora do padrão** compara cada topo com o que os vizinhos indicam (sem o próprio poço): plano ajustado aos 8
poços mais próximos e média ponderada pela distância. Vale o menor dos dois desvios, para um mergulho forte ou um poço
de borda não virar aviso à toa. Só avisa acima de 40 m e de 6 desvios típicos da formação naquele bloco, mais 60 m por
quilômetro até os vizinhos (longe, uma diferença grande é esperada). O aviso não diz que o topo está errado: pode ser cota da mesa, topo digitado errado, falha ou estrutura real.
"""

from __future__ import annotations

from collections import Counter

import numpy as np

from . import bloco as mbl
from . import direcionais as mdi
from . import ficha_bacia as mfb
from . import ordem as mor
from . import secao as msc
from .banco import Banco

VIZINHOS = 8
DESVIO_MIN_M = 40.0
DESVIO_SIGMAS = 6.0
FOLGA_M_POR_KM = 60.0
MIN_POCOS_DESVIO = 10          # com menos, "típico" não quer dizer nada
MAX_DESVIOS = 6
MAX_AUSENTES = 5
MAX_CONFLITOS = 6
POCOS_NA_FIGURA = 6


def _lista(ids: list[str], n: int = 6) -> str:
    ids = list(ids)
    return ", ".join(ids[:n]) + (f" e mais {len(ids) - n}" if len(ids) > n else "")


def _colunas(banco: Banco, pocos: list[str], nivel: str, nomes: dict) -> tuple[list[dict], dict[str, dict]]:
    fichas = {}
    out = []
    for pid in dict.fromkeys(p for p in pocos if p):
        d = msc.dados_poco(banco, pid, nomes)
        if d is None:
            out.append({"id": pid, "sem_coordenadas": True})
            continue
        col = msc.coluna_poco(d, mbl.NIVEIS[nivel])
        f = fichas.setdefault(d["bacia"], mfb.ler(banco, d["bacia"]))
        pf = col["prof_final"]
        us = [u for u in mfb.aplicar(col["unidades"], f)
              if not pf or u["topo"] <= float(pf) + mbl.FOLGA_FUNDO_M]
        out.append({"id": pid, "bacia": d["bacia"], "lat": d["lat"], "lon": d["lon"], "mesa": col["mesa"], "fundo": pf,
                    "desviado": col["ctrl"][2], "mar": mbl._no_mar(d["cad"] or {}), "unidades": us})
    return out, fichas


def _tirar_longe(ps: list[dict]) -> list[str]:
    """Os mesmos poços que a montagem deixa de fora por distância."""
    x, y, _, _ = mbl.plano([p["lat"] for p in ps], [p["lon"] for p in ps])
    d = np.hypot(x - np.median(x), y - np.median(y))
    lim = max(mbl.LONGE_KM, 5 * float(np.median(d)))
    return [p["id"] for p, v in zip(ps, d) if v > lim]


def desvios(pts: np.ndarray, val: np.ndarray, k: int = VIZINHOS) -> tuple[np.ndarray, np.ndarray]:
    """(topo observado − previsto pelos k vizinhos, sem o próprio: o menor entre o plano local e a média ponderada;
    distância média aos 3 mais próximos, km)."""
    n = len(pts)
    out, longe = np.zeros(n), np.zeros(n)
    dist = np.hypot(pts[:, None, 0] - pts[None, :, 0], pts[:, None, 1] - pts[None, :, 1])
    np.fill_diagonal(dist, np.inf)
    for i in range(n):
        j = np.argsort(dist[i])[:k]
        longe[i] = float(dist[i, j[:3]].mean())
        w = 1.0 / np.maximum(dist[i, j], 0.05)
        media = float((w * val[j]).sum() / w.sum())
        r = [val[i] - media]
        a = np.c_[np.ones(len(j)), pts[j] - pts[i]]
        if len(j) >= 5 and np.linalg.cond(a) < 1e3:
            sw = np.sqrt(w)
            coef, *_ = np.linalg.lstsq(a * sw[:, None], val[j] * sw, rcond=None)
            r.append(val[i] - float(coef[0]))
        out[i] = min(r, key=abs)
    return out, longe


def _fora_do_padrao(ps: list[dict], nome: dict, todos: dict | None = None) -> list[dict]:
    """[{poco, unidades: [(chave, desvio em m)], medidas}], do maior desvio para o menor.
    `todos`, se vier, recebe o maior desvio de cada poço, mesmo dentro do padrão: {id: (chave, desvio em m)}."""
    xy = {p["id"]: p["xy"] for p in ps}
    por_poco: dict[str, list] = {}
    n_un: Counter = Counter()
    for ch in nome:
        obs = [(p["id"], next(u["cota_topo"] for u in p["unidades"] if u["chave"] == ch))
               for p in ps if any(u["chave"] == ch for u in p["unidades"])]
        if len(obs) < MIN_POCOS_DESVIO:
            continue
        r, km = desvios(np.array([xy[i] for i, _ in obs]), np.array([v for _, v in obs], float))
        lim = max(DESVIO_MIN_M, DESVIO_SIGMAS * 1.4826 * float(np.median(np.abs(r - np.median(r)))))
        for (pid, _), v, d in zip(obs, r, km):
            n_un[pid] += 1
            if todos is not None and (pid not in todos or abs(v) > abs(todos[pid][1])):
                todos[pid] = (ch, float(v))
            if abs(v) > lim + FOLGA_M_POR_KM * d:
                por_poco.setdefault(pid, []).append((ch, float(v)))
    out = [{"poco": pid, "unidades": sorted(v, key=lambda t: -abs(t[1])), "medidas": n_un[pid]}
           for pid, v in por_poco.items()]
    # um poço errado também desloca o previsto dos vizinhos: o de maior desvio vem primeiro e tira os que estão perto
    out.sort(key=lambda x: -abs(x["unidades"][0][1]))
    ficam: list[dict] = []
    for x in out:
        perto = any(np.hypot(*(np.subtract(xy[x["poco"]], xy[y["poco"]]))) < _raio(xy, y["poco"])
                    and np.sign(x["unidades"][0][1]) != np.sign(y["unidades"][0][1]) for y in ficam)
        if not perto:
            ficam.append(x)
    return ficam


def _raio(xy: dict, pid: str) -> float:
    d = sorted(float(np.hypot(*np.subtract(v, xy[pid]))) for k, v in xy.items() if k != pid)
    return d[min(VIZINHOS, len(d)) - 1] if d else 0.0


def _ausentes(ps: list[dict], ordem: list[str]) -> dict[str, list[str]]:
    """{unidade: poços que passaram por ela sem registrar} — há unidade acima e abaixo no poço, e a maioria dos 3
    vizinhos mais próximos que também passaram por ali a registra."""
    pos = {c: k for k, c in enumerate(ordem)}
    ks = {p["id"]: {pos[u["chave"]] for u in p["unidades"] if u["chave"] in pos} for p in ps}
    out: dict[str, list[str]] = {}
    for c, k in pos.items():
        passou = [p for p in ps if ks[p["id"]] and min(ks[p["id"]]) < k < max(ks[p["id"]]) or k in ks[p["id"]]]
        if sum(k in ks[p["id"]] for p in passou) < 3:
            continue
        for p in passou:
            if k in ks[p["id"]]:
                continue
            viz = sorted((q for q in passou if q is not p), key=lambda q: float(np.hypot(*np.subtract(q["xy"], p["xy"]))))[:3]
            if sum(k in ks[q["id"]] for q in viz) >= 2:
                out.setdefault(c, []).append(p["id"])
    return out


def _vizinhos(ps: list[dict], ids: list[str], quer: set[str] | None = None) -> list[str]:
    """Poços para comparar na figura: os mais perto dos do aviso, de preferência com as unidades em questão."""
    alvo = [p for p in ps if p["id"] in ids]
    if not alvo:
        return []
    cx, cy = np.mean([p["xy"] for p in alvo[:2]], axis=0)
    resto = [p for p in ps if p["id"] not in ids and p["unidades"]]
    resto.sort(key=lambda p: (not (quer or set()) <= {u["chave"] for u in p["unidades"]},
                              float(np.hypot(p["xy"][0] - cx, p["xy"][1] - cy))))
    return [p["id"] for p in resto[:max(0, POCOS_NA_FIGURA - min(len(ids), 3))]]


def checar(banco: Banco, pocos: list[str], *, nivel: str = "formacoes", nomes: dict | None = None,
           slots: dict | None = None) -> dict:
    """{avisos: [...], colunas: {poço: unidades}, cores, ordem, n_pocos, conferidos}. Um aviso: {id, grupo, tipo, titulo,
    texto, pocos, comparar, unidades, acoes: [{id, rotulo, ...}]}; `acoes` com `ficha` mudam a ficha da bacia, `tirar` e
    `nao_descrita` valem para o bloco."""
    if nivel not in mbl.NIVEIS or nivel == "zonas":
        raise ValueError("A checagem vale para formações, membros e grupos.")
    ps, fichas = _colunas(banco, pocos, nivel, nomes or {})
    avisos: list[dict] = []

    def por(grupo, tipo, ident, titulo, texto, ids=(), comparar=(), unidades=(), acoes=()):
        avisos.append({"id": ident, "grupo": grupo, "tipo": tipo, "titulo": titulo, "texto": texto, "pocos": list(ids),
                       "comparar": list(comparar), "unidades": list(unidades), "acoes": list(acoes)})

    sem_coord = [p["id"] for p in ps if p.get("sem_coordenadas")]
    ps = [p for p in ps if not p.get("sem_coordenadas")]
    longe = _tirar_longe(ps) if len(ps) >= 3 else []
    if len(ps) - len(longe) >= 3:
        ps = [p for p in ps if p["id"] not in longe]
    else:
        longe = []
    if not ps:
        return {"avisos": [], "colunas": {}, "cores": {}, "ordem": [], "n_pocos": 0}
    x, y, _, _ = mbl.plano([p["lat"] for p in ps], [p["lon"] for p in ps])
    for p, a, b in zip(ps, x, y):
        p["xy"] = (float(a), float(b))
    cols = {p["id"]: p["unidades"] for p in ps}
    nome: dict[str, str] = {}
    acum: dict[str, list] = {}
    for us in cols.values():
        for k, u in enumerate(us):
            nome.setdefault(u["chave"], u["nome"])
            acum.setdefault(u["chave"], []).append((k / (len(us) - 1) if len(us) > 1 else 0.5, -u["cota_topo"]))
    forcar = [par for f in fichas.values() for par in f["ordem"]]
    ordem = mor.ordenar(list(cols.values()), {c: tuple(np.mean(v, axis=0)) for c, v in acum.items()}, forcar)
    bacias = Counter(p["bacia"] for p in ps)

    # ---- nomes: a ficha de cada bacia
    for bacia, _ in bacias.most_common():
        us_b = {p["id"]: p["unidades"] for p in ps if p["bacia"] == bacia}
        for s in mfb.sugestoes(us_b, fichas[bacia]):
            de, em = " e ".join(s["nomes"]), s["nome"]
            base = {"bacia": bacia, "ficha": True}
            manter = {**base, "id": "manter", "acao": "recusar", "sugestao": s["id"],
                      "rotulo": "Manter no bloco" if s["tipo"] == "fora" else "Manter separados"}
            cmp = _vizinhos(ps, s["pocos"], {s["em"]} if s["em"] else None)
            if s["tipo"] == "fora":
                por("precisa", "nome", f"{bacia}|{s['id']}", f"“{de}” não parece formação",
                    f"Está em {len(s['pocos'])} poço(s): {_lista(s['pocos'])}. Do jeito que está, vira uma camada do bloco.",
                    s["pocos"], cmp, s["de"],
                    [{**base, "id": "tirar_nome", "acao": "tirar", "chave": s["de"][0], "rotulo": "Deixar de fora"}, manter])
                continue
            juntar = {**base, "id": "juntar", "acao": "juntar", "de": s["de"], "em": s["em"], "nome": em,
                      "rotulo": f"Juntar em {em}"}
            if s["tipo"] == "nome":
                tit = f"{de} e {em}: a mesma formação?"
                txt = (f"O nome muda em {len(s['pocos'])} poço(s): {_lista(s['pocos'])}. Separados, viram duas camadas no "
                       "bloco.")
            else:
                tit = f"{de} no lugar de {em}?"
                txt = (f"{len(s['pocos'])} poço(s) registram {de} no mesmo lugar da coluna em que outros registram {em}, e "
                       "nunca os dois no mesmo poço. Pode ser a mesma rocha, descrita com mais ou menos detalhe. "
                       "Separados, viram camadas diferentes no bloco.")
            por("precisa", "nome", f"{bacia}|{s['id']}", tit, txt, s["pocos"], cmp, s["de"] + [s["em"]], [juntar, manter])

    # ---- ordem trocada entre poços
    for c in mor.contrarios(cols, ordem)[:MAX_CONFLITOS]:
        if mor.embasamento(c["abaixo"]):
            txt = (f"{_lista(c['pocos'])}: {nome[c['abaixo']]} aparece acima de {nome[c['acima']]}. O bloco põe o "
                   "embasamento sempre no fundo, e a formação trocada fica sem espessura nesses poços.")
        else:
            txt = (f"Em {len(c['pocos'])} poço(s), {nome[c['abaixo']]} está acima de {nome[c['acima']]} "
                   f"({_lista(c['pocos'])}); em {c['a_favor']}, é o contrário. O bloco usa uma ordem só, e a formação "
                   "trocada fica sem espessura nos poços que discordam.")
        acoes = [{"id": "maioria", "rotulo": "Seguir a ordem do bloco"},
                 {"id": "tirar", "rotulo": f"Tirar {'o poço' if len(c['pocos']) == 1 else f'os {len(c["pocos"])} poços'}",
                  "tirar": c["pocos"]}]
        if not mor.embasamento(c["abaixo"]):
            da_vez = Counter(p["bacia"] for p in ps if p["id"] in c["pocos"]).most_common(1)[0][0]
            acoes.append({"id": "inverter", "rotulo": f"Pôr {nome[c['abaixo']]} em cima", "ficha": True, "bacia": da_vez,
                          "acao": "ordem", "acima": c["abaixo"], "abaixo": c["acima"]})
        por("precisa", "ordem", f"ordem:{c['acima']}>{c['abaixo']}", f"{nome[c['acima']]} e {nome[c['abaixo']]} em ordem trocada",
            txt, c["pocos"], _vizinhos(ps, c["pocos"], {c["acima"], c["abaixo"]}), [c["acima"], c["abaixo"]], acoes)

    # ---- topo fora do padrão dos vizinhos
    fora = _fora_do_padrao(ps, nome)
    for d in fora[:MAX_DESVIOS]:
        us = d["unidades"]
        ch, v = us[0]
        sentido = "abaixo" if v < 0 else "acima"
        todos = len(us) >= 3 and len(us) >= 0.6 * d["medidas"] and len({np.sign(t[1]) for t in us}) == 1
        causa = ("Quase todos os topos dele saem para o mesmo lado: comece pela cota da mesa rotativa."
                 if todos else "Pode ser um topo digitado errado, uma falha entre os poços ou estrutura de verdade.")
        por("precisa", "desvio", f"desvio:{d['poco']}", f"{d['poco']}: {nome[ch]} fora do padrão",
            f"O topo está cerca de {abs(v):.0f} m {sentido} do que os poços vizinhos indicam"
            + (f", e mais {len(us) - 1} formação(ões) também destoam" if len(us) > 1 else "") + f". {causa}",
            [d["poco"]], _vizinhos(ps, [d["poco"]], {ch}), [t[0] for t in us],
            [{"id": "manter", "rotulo": "Manter"}, {"id": "tirar", "rotulo": "Tirar o poço", "tirar": [d["poco"]]},
             {"id": "agp", "rotulo": "Abrir no Leitor de AGP", "abrir_agp": d["poco"]}])

    # ---- bom saber
    aus = sorted(_ausentes(ps, ordem).items(), key=lambda t: -len(t[1]))
    for c, ids in aus[:MAX_AUSENTES]:
        por("olhar", "ausente", f"ausente:{c}", f"{nome[c]} falta em {len(ids)} poço(s)",
            f"{_lista(ids)}: o poço passou por essa profundidade e não registra {nome[c]}, mas os vizinhos registram. O bloco "
            "entende que ela some ali. Se só não foi descrita, a espessura pode vir dos vizinhos.",
            ids, _vizinhos(ps, ids, {c}), [c],
            [{"id": "some", "rotulo": "Ela some ali"}, {"id": "nao_descrita", "rotulo": "Só não foi descrita",
                                                        "nao_descrita": {c: ids}}])
    poucos = [c for c in ordem if len(acum[c]) < 3]
    if poucos:
        por("olhar", "poucos", "poucos", f"{len(poucos)} formação(ões) em menos de 3 poços",
            f"{_lista([nome[c] for c in poucos], 8)}. Sem três poços não há superfície de topo; no bloco fechado, a camada "
            "segue os poucos poços que existem.", unidades=poucos)
    desv = [p["id"] for p in ps if p["desviado"] and not mdi.do_poco(banco, p["id"])]
    if desv:
        por("olhar", "trajetoria", "trajetoria", f"{len(desv)} poço(s) desviado(s) sem trajetória",
            f"{_lista(desv)}. Ficam desenhados na vertical, na posição da cabeça do poço. A cota dos topos é a do AGP.", desv,
            acoes=[{"id": "ler", "rotulo": "Ler as trajetórias", "ler_trajetorias": True}])
    sem_topo = [p["id"] for p in ps if not p["unidades"]]
    if sem_topo:
        por("olhar", "sem_topo", "sem_topo", f"{len(sem_topo)} poço(s) sem topo neste nível",
            f"{_lista(sem_topo)}. Entram no bloco só como posição.", sem_topo)
    sem_mesa = [p["id"] for p in ps if p["mesa"] is None]
    if sem_mesa:
        por("olhar", "sem_mesa", "sem_mesa", f"{len(sem_mesa)} poço(s) sem cota da mesa",
            f"{_lista(sem_mesa)}. Sem ela, só entram os topos que o AGP já traz em cota.", sem_mesa)
    sem_lamina = [p["id"] for p in ps if p["mar"][0] and p["mar"][1] is None]
    if sem_lamina:
        por("olhar", "lamina", "lamina", f"{len(sem_lamina)} poço(s) no mar sem lâmina d'água",
            f"{_lista(sem_lamina)}. O fundo do mar ali vem dos outros poços.", sem_lamina)
    if longe or sem_coord:
        partes = ([f"longe dos outros: {_lista(longe)}"] if longe else []) + ([f"sem coordenadas: {_lista(sem_coord)}"] if sem_coord else [])
        por("olhar", "fora", "fora", f"{len(longe) + len(sem_coord)} poço(s) ficam fora do bloco",
            "; ".join(partes).capitalize() + ". Confira as coordenadas no cadastro.")

    cores = {c: msc.CORES.get((slots or {}).get(c), None) for c in ordem}
    usados = {i for a in avisos for i in a["pocos"][:3] + a["comparar"]}
    return {"avisos": avisos, "ordem": ordem, "nomes": nome, "cores": cores, "n_pocos": len(ps),
            "bacias": [b for b, _ in bacias.most_common()], "desvios_a_mais": max(0, len(fora) - MAX_DESVIOS),
            "colunas": {p["id"]: {"fundo": p["fundo"], "mesa": p["mesa"], "unidades": [
                {k: u[k] for k in ("chave", "nome", "topo", "base", "cota_topo", "cota_base")} for u in p["unidades"]]}
                for p in ps if p["id"] in usados}}


# ================================================================================================ ficha da bacia
def ficha(banco: Banco, bacia: str, *, nomes: dict | None = None, slots: dict | None = None) -> dict:
    """A coluna da bacia pelos poços do projeto, com o que a pessoa já ajustou e o que falta decidir."""
    ids = mbl.selecionar(banco, modo="todos", bacia=bacia)
    f = mfb.ler(banco, bacia)
    brutas, cols = {}, {}
    for pid in ids:
        d = msc.dados_poco(banco, pid, nomes or {})
        if d is None or d["bacia"] != bacia:
            continue
        us = msc.coluna_poco(d, mbl.NIVEIS["formacoes"])["unidades"]
        if us:
            brutas[pid], cols[pid] = us, mfb.aplicar(us, f)
    nome: dict[str, str] = {}
    acum: dict[str, list] = {}
    for us in cols.values():
        for k, u in enumerate(us):
            nome.setdefault(u["chave"], u["nome"])
            acum.setdefault(u["chave"], []).append((k / (len(us) - 1) if len(us) > 1 else 0.5, -u["cota_topo"]))
    nomes_brutos = {u["chave"]: u["nome"] for us in brutas.values() for u in us}
    ordem = mor.ordenar(list(cols.values()), {c: tuple(np.mean(v, axis=0)) for c, v in acum.items()}, f["ordem"])
    contra = mor.contrarios(cols, ordem)
    n_un = Counter(c for us in cols.values() for c in {u["chave"] for u in us})
    return {
        "bacia": bacia, "n_pocos": len(cols), "ficha": f, "sugestoes": mfb.sugestoes(cols, f),
        "coluna": [{"chave": c, "nome": nome[c], "pocos": n_un[c], "cor": msc.CORES.get((slots or {}).get(c)),
                    "juntou": sorted(nomes_brutos.get(k, k) for k, v in f["juntar"].items() if v["em"] == c)} for c in ordem],
        "juntadas": [{"de": k, "nome_de": nomes_brutos.get(k, k), "em": v["em"], "nome_em": v["nome"]}
                     for k, v in sorted(f["juntar"].items())],
        "de_fora": [{"chave": c, "nome": nomes_brutos.get(c, c)} for c in f["fora"]],
        "ordem_escolhida": [{"acima": a, "abaixo": b, "nome_acima": nome.get(a, a), "nome_abaixo": nome.get(b, b)}
                            for a, b in f["ordem"]],
        "conflitos": [{**c, "nome_acima": nome[c["acima"]], "nome_abaixo": nome[c["abaixo"]], "n": len(c["pocos"]),
                       "pocos": c["pocos"][:8], "fixa": mor.embasamento(c["abaixo"])} for c in contra],
        "n_contrarios": len({p for c in contra for p in c["pocos"]}),
    }
