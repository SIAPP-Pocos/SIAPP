"""Ordem das unidades (da mais rasa para a mais funda) a partir do que os poços mostram.

A comparação é **par a par**: para cada duas unidades, conta-se em quantos poços uma está acima da
outra. Vale a maioria. Um poço só opina sobre as unidades que ele atravessou.

Até a 1.8, a ordem era a posição média da unidade dentro de cada poço (0 = a mais rasa, 1 = a mais
funda). Um poço raso punha a última unidade que alcançou "no fundo" e puxava a média dela: com muitos
poços rasos, a ordem saía trocada mesmo sem nenhum poço discordar (Sergi e Aliança, Cotinguiba e
Riachuelo), e a espessura da unidade trocada virava zero no bloco fechado.

Montagem: a cada passo entra a unidade com menos poços pondo outra, ainda não colocada, acima dela.
Sem contradição entre os poços, isso é a ordem exata (inclusive entre unidades que nunca aparecem no
mesmo poço, mas se ligam por uma terceira). Com contradição, segue a maioria.
O embasamento fica sempre no fundo, por definição, mesmo que um registro o ponha acima de uma formação.
"""

from __future__ import annotations

from collections import Counter

TOPOS_IGUAIS_M = 0.01      # dois topos na mesma profundidade: a ordem do registro vale quase nada
PESO_IGUAIS = 0.001
PESO_ESCOLHA = 1e6


def embasamento(chave: str) -> bool:
    return chave.upper().startswith("EMBAS")


def _coluna(unidades: list[dict]) -> list[dict]:
    """Uma vez cada unidade (a de cima, se repetida), na ordem em que veio."""
    vistas, out = set(), []
    for u in unidades:
        if u["chave"] not in vistas:
            vistas.add(u["chave"])
            out.append(u)
    return out


def _iguais(a: dict, b: dict) -> bool:
    return a.get("topo") is not None and b.get("topo") is not None and abs(b["topo"] - a["topo"]) < TOPOS_IGUAIS_M


def pares(colunas: list[list[dict]]) -> Counter:
    """{(acima, abaixo): nº de poços}. `colunas`: as unidades de cada poço, de cima para baixo."""
    cont: Counter = Counter()
    for col in colunas:
        us = _coluna(col)
        for i, a in enumerate(us):
            for b in us[i + 1:]:
                cont[(a["chave"], b["chave"])] += PESO_IGUAIS if _iguais(a, b) else 1
    return cont


def ordenar(colunas: list[list[dict]], desempate: dict, forcar: list | None = None) -> list[str]:
    """Chaves da mais rasa para a mais funda. `desempate`: {chave: valor comparável} (menor primeiro),
    usado só entre unidades que os poços não ligam. `forcar`: pares [acima, abaixo] escolhidos pela pessoa,
    que valem contra qualquer maioria."""
    cont = pares(colunas)
    for a, b in forcar or []:
        cont[(a, b)] = cont[(a, b)] + cont[(b, a)] + PESO_ESCOLHA
    faltam = sorted(desempate, key=lambda c: (desempate[c], c))
    fundo = [c for c in faltam if embasamento(c)]              # fora da conta das outras
    faltam = [c for c in faltam if not embasamento(c)]
    # saldo dos poços que põem b acima de a (> 0: b deve vir antes)
    saldo = {a: {b: d for b in faltam if b != a and (d := cont[(b, a)] - cont[(a, b)]) > 0} for a in faltam}
    ordem = []
    while faltam:
        melhor = min(faltam, key=lambda a: sum(saldo[a].get(b, 0) for b in faltam))     # empate: o 1º da fila
        faltam.remove(melhor)
        ordem.append(melhor)
    return ordem + fundo


def contrarios(colunas: dict, ordem: list[str]) -> list[dict]:
    """Poços que mostram o contrário da ordem usada: [{acima, abaixo, pocos, a_favor}] (acima/abaixo como
    na ordem), só unidades vizinhas no poço. `colunas`: {poço: unidades}."""
    pos = {c: k for k, c in enumerate(ordem)}
    cont = pares(list(colunas.values()))
    achados: dict = {}
    for pid, col in colunas.items():
        us = [u for u in _coluna(col) if u["chave"] in pos]
        for a, b in zip(us, us[1:]):
            if pos[a["chave"]] > pos[b["chave"]] and not _iguais(a, b):
                achados.setdefault((b["chave"], a["chave"]), []).append(pid)
    return [{"acima": a, "abaixo": b, "pocos": ids, "a_favor": int(cont[(a, b)])}
            for (a, b), ids in sorted(achados.items(), key=lambda t: -len(t[1]))]
