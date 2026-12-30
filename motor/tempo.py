"""Tempo dos poços: onde cada profundidade do poço cai numa linha sísmica em tempo.

O tempo sai, nesta ordem:

1. da sísmica de poço lida do SEG-Y (motor/checkshot.py), já em ida e volta;
2. da tabela "DADOS DE REFERENCIA SISMICA" do AGP do poço (motor/agp.py). Ela tem dois problemas, conferidos em AGPs reais:
   - não diz se o tempo é só de ida ou de ida e volta: `sentido` decide pela velocidade média, e a pessoa pode trocar;
   - traz tempos errados no meio dos bons (1-FBL-1-BA: 659,8 ms a 1.698 m, entre 581 e 587 ms): `limpar` fica com a **maior
     sequência em que o tempo cresce com a profundidade**. Aceitar um valor só por ser maior que o anterior não serve: um tempo alto
     errado faria descartar todos os bons depois dele;
3. emprestado da tabela de outro poço, pela profundidade vertical. É aproximado: `diferencas` compara as tabelas do projeto duas a duas e
   diz quanto elas discordam, por distância.

Fora da tabela não há tempo: nada é prolongado. O zero do tempo da linha e o do poço podem não ser o mesmo; por isso cada linha tem um
ajuste, que a pessoa escolhe olhando a figura (`semelhanca` só ajuda).
"""

from __future__ import annotations

import json
from bisect import bisect_left

import numpy as np

from .banco import Banco, agora
from .viabilidade import haversine_km as distancia_km

IDA, IDA_E_VOLTA = "ida", "ida_e_volta"
SENTIDOS = {IDA: "só ida", IDA_E_VOLTA: "ida e volta"}
TEMA_SENTIDO, TEMA_FONTE, NENHUMA = "tempo_sentido", "tempo_fonte", "nenhuma"
META_LINHAS = "sismica_ajustes"
# abaixo disto, a velocidade média até o fundo é baixa demais para um tempo só de ida (m/s): tabela que passa de 1.000 m e tabela rasa
V_LIMITE, V_LIMITE_RASA, Z_RASA = 2300.0, 1600.0, 1000.0
V_ALTA = 5500.0                              # acima disto, nem só de ida faz sentido em rocha sedimentar
V_AGUA = 1500.0
MIN_NIVEIS, MIN_FAIXA_M, MIN_BONS = 4, 200.0, 0.6
REPETIDO_MS = 2.0
EMPRESTA_KM, OPCOES = 20.0, 12               # além disto, o SIAPP não empresta sozinho; quantos vizinhos oferece
FAIXAS_KM = (5.0, 10.0, 20.0)
AJUSTE_MAX = 200.0


class ErroTempo(ValueError):
    pass


# =================================================================== a tabela de um poço
def limpar(pontos: list[dict]) -> tuple[list[dict], list[dict]]:
    """(os que ficam, os que saem), por profundidade. `pontos`: [{md, tempo, …}]. Fica a maior sequência crescente nas duas."""
    p = sorted((x for x in pontos if x["md"] is not None and x["tempo"] is not None), key=lambda x: (x["md"], -x["tempo"]))
    pontas, quem, antes = [], [], [-1] * len(p)          # maior sequência estritamente crescente; na mesma profundidade, fica só um
    for i, x in enumerate(p):
        k = bisect_left(pontas, x["tempo"])
        antes[i] = quem[k - 1] if k else -1
        if k == len(pontas):
            pontas.append(x["tempo"]); quem.append(i)
        else:
            pontas[k], quem[k] = x["tempo"], i
    ficam, i = set(), quem[-1] if quem else -1
    while i >= 0:
        ficam.add(i)
        i = antes[i]
    bons = [x for i, x in enumerate(p) if i in ficam]
    fora = []
    if bons:
        z, t = [x["md"] for x in bons], [x["tempo"] for x in bons]
        for i, x in enumerate(p):
            if i not in ficam:
                igual = x["md"] in z and abs(x["tempo"] - t[z.index(x["md"])]) <= REPETIDO_MS
                fora.append({**x, "motivo": "repetido" if igual else "fora da ordem"})
    return bons, fora


def sentido(z: float, t: float, lamina: float = 0.0) -> dict:
    """Só de ida ou de ida e volta, pela velocidade média até o fundo da tabela (`z` m, `t` ms), sem a lâmina d'água."""
    agua = lamina if lamina and 0 < lamina < z else 0.0
    ida = t - 1000 * agua / V_AGUA
    v = (z - agua) / ida * 1000 if ida > 0 else float("inf")
    volta = v < (V_LIMITE if z - agua >= Z_RASA else V_LIMITE_RASA)
    return {"sentido": IDA_E_VOLTA if volta else IDA, "velocidade_ida": round(v) if np.isfinite(v) else None,
            "conferir": bool(volta or v < V_LIMITE or v > V_ALTA)}


def do_agp(dados: dict, *, lamina: float | None = None, escolhido: str | None = None) -> dict | None:
    """A tabela do AGP pronta para uso, em ida e volta: {niveis: [{md, tvd, twt}], total, fora, sentido, …}; None se ele não a traz.
    `motivo`: por que ela não serve (poucos níveis, quase tudo errado)."""
    brutos = dados.get("sismica") or []
    if not brutos:
        return None
    mesa = (dados.get("cabecalho") or {}).get("mesa_rotativa")
    pontos = [{"md": x["prof"], "tvd": mesa - x["cota"] if mesa is not None and x["cota"] is not None else x["prof"], "tempo": x["tempo"]}
              for x in brutos if x["prof"] is not None and x["tempo"] is not None and x["prof"] > 0 and x["tempo"] > 0]
    bons, fora = limpar(pontos)
    errados = sum(x["motivo"] != "repetido" for x in fora)
    r = {"fonte": "agp", "total": len(brutos), "fora": fora, "niveis": [], "sentido": None, "velocidade_ida": None, "conferir": False,
         "escolhido": None, "motivo": ""}
    if len(bons) < MIN_NIVEIS or bons[-1]["md"] - bons[0]["md"] < MIN_FAIXA_M:
        r["motivo"] = f"só {len(bons)} nível" if len(bons) == 1 else f"só {len(bons)} níveis" if len(bons) < MIN_NIVEIS else "cobre menos de 200 m"
        return r
    if len(bons) / (len(bons) + errados) < MIN_BONS:
        r["motivo"] = f"{errados} de {len(brutos)} tempos fora da ordem"
        return r
    r.update(sentido(bons[-1]["tvd"], bons[-1]["tempo"], lamina or 0.0))
    if escolhido in SENTIDOS:
        r["sentido"], r["escolhido"], r["conferir"] = escolhido, escolhido, False
    k = 1 if r["sentido"] == IDA_E_VOLTA else 2
    r["niveis"] = [{"md": x["md"], "tvd": round(x["tvd"], 2), "twt": round(x["tempo"] * k, 2)} for x in bons]
    return r


def _do_checkshot(itens: list[dict]) -> dict | None:
    pontos = [{"md": i["prof_topo"], "tvd": (i.get("extra") or {}).get("tvd"), "tempo": i["valor"]} for i in itens]
    bons, fora = limpar(pontos)
    if len(bons) < 2:
        return None
    return {"fonte": "checkshot", "total": len(itens), "fora": fora, "sentido": IDA_E_VOLTA, "velocidade_ida": None, "conferir": False,
            "escolhido": None, "motivo": "", "niveis": [{"md": x["md"], "tvd": x["md"] if x["tvd"] is None else x["tvd"], "twt": x["tempo"]} for x in bons]}


# =================================================================== escolhas da pessoa
def _escolhas(banco: Banco, tema: str) -> dict[str, str]:
    with banco.leitura() as c:
        return {r[0]: r[1] for r in c.execute("SELECT poco_id, fonte FROM escolhas WHERE tema = ?", (tema,))}


def _escolher(banco: Banco, poco: str, tema: str, valor: str | None, autor: str) -> None:
    with banco.conexao() as c:
        if valor:
            c.execute("INSERT OR REPLACE INTO escolhas VALUES (?, ?, '', ?, ?, ?)", (poco, tema, valor, autor, agora()))
        else:
            c.execute("DELETE FROM escolhas WHERE poco_id = ? AND tema = ?", (poco, tema))


def escolher_sentido(banco: Banco, poco: str, valor: str | None, autor: str = "") -> None:
    if valor and valor not in SENTIDOS:
        raise ErroTempo("Escolha só ida ou ida e volta.")
    _escolher(banco, poco, TEMA_SENTIDO, valor, autor)


def escolher_fonte(banco: Banco, poco: str, valor: str | None, autor: str = "") -> None:
    """De que poço vem o tempo: o id dele, NENHUMA (não mostrar na linha) ou None (volta ao mais perto)."""
    if valor and valor != NENHUMA and not (tabelas(banco).get(valor) or {}).get("niveis"):
        raise ErroTempo("Esse poço não tem tabela de tempo.")
    _escolher(banco, poco, TEMA_FONTE, valor, autor)


def ajuste_da_linha(banco: Banco, linha: str) -> dict:
    try:
        return (json.loads(banco.meta(META_LINHAS, "") or "{}")).get(linha) or {}
    except ValueError:
        return {}


def guardar_linha(banco: Banco, linha: str, **mudancas) -> dict:
    """O que a pessoa decidiu para uma linha: `ajuste_ms` e `sistema` das coordenadas. Só muda o que veio."""
    if "ajuste_ms" in mudancas:
        v = float(mudancas["ajuste_ms"])
        if not abs(v) <= AJUSTE_MAX:
            raise ErroTempo(f"O ajuste vai de −{AJUSTE_MAX:g} a {AJUSTE_MAX:g} ms.")
        mudancas["ajuste_ms"], mudancas["ajustado_em"] = v, agora()
    with banco.conexao() as c:
        try:
            todas = json.loads(banco.meta(META_LINHAS, "", c) or "{}")
        except ValueError:
            todas = {}
        todas[linha] = {**(todas.get(linha) or {}), **mudancas}
        banco.definir_meta(META_LINHAS, json.dumps(todas, ensure_ascii=False), c)
    return todas[linha]


# =================================================================== as tabelas do projeto
def tabelas(banco: Banco, poco: str | None = None) -> dict[str, dict]:
    """{poço: tabela} de todos os poços do projeto com sísmica de poço ou com a tabela do AGP, com lat, lon e bacia do cadastro.
    `poco`: só ele."""
    so, um = ("AND {} = ?", (poco,)) if poco else ("", ())
    esc = _escolhas(banco, TEMA_SENTIDO)
    saida: dict[str, dict] = {}
    with banco.leitura() as c:
        agps = c.execute(f"""SELECT a.poco_id, a.bacia, a.caminho, json_extract(a.dados, '$.sismica') AS sismica,
                                   json_extract(a.dados, '$.cabecalho.mesa_rotativa') AS mesa, p.lat, p.lon, p.lamina_agua
                            FROM agp a LEFT JOIN pocos p ON p.id = a.poco_id
                            WHERE a.dados IS NOT NULL AND json_array_length(a.dados, '$.sismica') > 0 {so.format('a.poco_id')}
                            ORDER BY coalesce(a.confere, 1), a.tamanho, a.lido_em""", um).fetchall()
        com_sismica = [r[0] for r in c.execute("SELECT DISTINCT poco_id FROM dados_poco WHERE tipo = 'checkshot' "
                                               f"AND poco_id IS NOT NULL {so.format('poco_id')}", um)]
        onde = {p: c.execute("SELECT bacia, lat, lon FROM pocos WHERE id = ?", (p,)).fetchone() for p in com_sismica}
    for r in agps:                                             # o último (o que confere e o maior) vale
        t = do_agp({"sismica": json.loads(r["sismica"]), "cabecalho": {"mesa_rotativa": r["mesa"]}}, lamina=r["lamina_agua"],
                   escolhido=esc.get(r["poco_id"]))
        if t and (t["niveis"] or r["poco_id"] not in saida):
            saida[r["poco_id"]] = {**t, "poco": r["poco_id"], "bacia": r["bacia"], "lat": r["lat"], "lon": r["lon"], "arquivo": r["caminho"]}
    from . import dados_poco as mdp
    for p in com_sismica:
        t = _do_checkshot([i for i in mdp.itens_do_poco(banco, p, "checkshot") if i["prof_topo"] is not None and i["valor"] is not None])
        if t:
            o = onde[p]
            saida[p] = {**t, "poco": p, "bacia": o["bacia"] if o else "", "lat": o["lat"] if o else None, "lon": o["lon"] if o else None,
                        "arquivo": ""}
    return saida


def vizinhos(tabs: dict[str, dict], poco: str, lat, lon) -> list[dict]:
    """[{poco, km}] dos outros poços com tabela, do mais perto para o mais longe."""
    if lat is None or lon is None:
        return []
    v = [{"poco": p, "km": round(distancia_km(lat, lon, t["lat"], t["lon"]), 1)} for p, t in tabs.items()
         if p != poco and t["niveis"] and t["lat"] is not None and t["lon"] is not None]
    return sorted(v, key=lambda x: (x["km"], x["poco"]))


def fonte_do_poco(tabs: dict[str, dict], poco: str, perto: list[dict], escolha: str | None) -> dict | None:
    """De onde vem o tempo do poço: {de, km, tipo, escolhida}; None sem fonte. A tabela do próprio poço sempre vale primeiro."""
    if (tabs.get(poco) or {}).get("niveis") and escolha != NENHUMA:
        return {"de": poco, "km": 0.0, "tipo": tabs[poco]["fonte"], "escolhida": False}
    if escolha == NENHUMA:
        return None
    if escolha:
        for x in perto:
            if x["poco"] == escolha:
                return {"de": escolha, "km": x["km"], "tipo": tabs[escolha]["fonte"], "escolhida": True}
    if perto and perto[0]["km"] <= EMPRESTA_KM:
        return {"de": perto[0]["poco"], "km": perto[0]["km"], "tipo": tabs[perto[0]["poco"]]["fonte"], "escolhida": False}
    return None


def niveis_no_poco(tab: dict, proprio: bool, trajetoria: dict | None = None) -> list[dict]:
    """Os níveis na profundidade medida do poço que usa a tabela. A própria já está nela; a emprestada entra pela vertical."""
    if proprio:
        return tab["niveis"]
    saida = []
    for n in sorted(tab["niveis"], key=lambda n: n["tvd"]):
        if trajetoria:
            from . import direcionais as mdi
            md = mdi.vertical_para_medida(trajetoria, n["tvd"])
        else:
            md = n["tvd"]
        if md is not None and (not saida or (md > saida[-1]["md"] and n["twt"] > saida[-1]["twt"])):
            saida.append({"md": round(md, 2), "tvd": n["tvd"], "twt": n["twt"]})
    return saida


def twt_em(niveis: list[dict], md: float) -> float | None:
    if len(niveis) < 2 or not niveis[0]["md"] <= md <= niveis[-1]["md"]:
        return None
    return float(np.interp(md, [n["md"] for n in niveis], [n["twt"] for n in niveis]))


# =================================================================== quanto o tempo emprestado pode errar
def diferencas(tabs: dict[str, dict], passo_m: float = 100.0, minimo_m: float = 300.0) -> list[dict]:
    """Por faixa de distância, a maior diferença entre as tabelas de dois poços na mesma profundidade vertical (ida e volta, ms), com
    quantos pares entraram. É o que se erraria usando uma no lugar da outra. Tabela a conferir fica de fora."""
    bons = [t for t in tabs.values() if t["niveis"] and not t["conferir"] and t["lat"] is not None and t["lon"] is not None]
    pares = []
    for i, a in enumerate(bons):
        for b in bons[i + 1:]:
            km = distancia_km(a["lat"], a["lon"], b["lat"], b["lon"])
            if km > FAIXAS_KM[-1]:
                continue
            (za, ta), (zb, tb) = (np.array(sorted((n["tvd"], n["twt"]) for n in x["niveis"])).T for x in (a, b))
            z = np.arange(np.ceil(max(za[0], zb[0]) / passo_m) * passo_m, min(za[-1], zb[-1]) + 1e-6, passo_m)
            if len(z) and z[-1] - z[0] >= minimo_m:
                pares.append((km, float(np.abs(np.interp(z, za, ta) - np.interp(z, zb, tb)).max())))
    saida = []
    for ate in FAIXAS_KM:
        d = [ms for km, ms in pares if km <= ate]
        saida.append({"ate_km": ate, "pares": len(d), "ms": round(max(d)) if d else None})
    return saida


def erro_do_emprestimo(faixas: list[dict], km: float) -> dict | None:
    """A faixa em que a distância cai, se há ao menos um par nela."""
    return next((f for f in faixas if km <= f["ate_km"] and f["ms"] is not None), None)


# =================================================================== o sismograma contra a linha
def semelhanca(tempo: np.ndarray, sint: np.ndarray, traco: np.ndarray, inicio_ms: float, dt_ms: float, de: float, ate: float,
               ajustes: np.ndarray) -> list[float | None]:
    """Para cada ajuste (ms), a correlação entre o sismograma movido e o traço da linha, de −1 a 1, no trecho `de`–`ate` do sismograma."""
    m = (tempo >= de) & (tempo <= ate)
    t, s = np.asarray(tempo, float)[m], np.asarray(sint, float)[m]
    if len(t) < 20:
        raise ErroTempo("O trecho para comparar é curto demais.")
    eixo, traco = inicio_ms + np.arange(len(traco)) * dt_ms, np.asarray(traco, float)
    saida = []
    for a in ajustes:
        if t[0] + a < eixo[0] or t[-1] + a > eixo[-1]:
            saida.append(None)
            continue
        v = np.interp(t + a, eixo, traco)
        x, y = s - s.mean(), v - v.mean()
        n = float(np.sqrt((x * x).sum() * (y * y).sum()))
        saida.append(round(float((x * y).sum() / n), 3) if n > 0 else None)
    return saida
