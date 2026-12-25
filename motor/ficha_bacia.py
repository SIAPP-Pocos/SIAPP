"""Ficha da bacia: o que os poços mostram de cada bacia e o que a pessoa ajustou para ela.

Os ajustes ficam no banco do projeto (`meta`, chave `fichas_bacias`) e valem para todo bloco e toda seção que use poço
da bacia:

- **juntar**: nomes diferentes da mesma formação ("FM JANDAÍRA" em Jandaíra; Pojuca e Marfim em Ilhas indiviso);
- **fora**: o que o AGP registra como unidade e não é ("PROFUNDIDADE FINAL");
- **separados**: sugestões que a pessoa recusou, para não perguntar de novo;
- **ordem**: pares [de cima, de baixo] que valem mesmo contra a maioria dos poços;
- **datum**: a formação que a Correlação propõe para nivelar;
- **nomes**: {sigla do AGP: nome por extenso} que a pessoa confirmou ou trocou; vazio, ficar com a sigla (motor/nomes.py);
- **notas**: texto livre.

Nada é aplicado sozinho: o SIAPP sugere (`sugestoes`) e a pessoa decide. Os topos guardados não mudam.
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter, defaultdict
from difflib import SequenceMatcher

from . import ordem as mor
from .banco import Banco

CHAVE = "fichas_bacias"
SEMELHANCA_MIN = 0.88          # nomes: "BARREIRA" × "BARREIRAS" = 0,94; siglas com uma letra trocada = 0,83
MESMO_TOPO_M = 10.0            # duas fontes do mesmo poço com o mesmo topo: a mesma formação
MIN_POCOS_LATERAL = 5          # mesmo lugar na coluna: ao menos tantos poços de cada lado
VAZIA = {"juntar": {}, "fora": [], "separados": [], "ordem": [], "nomes": {}, "datum": "", "notas": ""}

_PALAVRAS_DE_NIVEL = {"FM", "FORMACAO", "FORM", "MB", "MBR", "MEMBRO", "GR", "GP", "GRUPO", "CAMADA", "CAMADAS", "CM"}
_NAO_E_FORMACAO = re.compile(r"PROFUND|\bPROF\b|\bFINAL\b|\bFUNDO\b|\bTOTAL\b|\bNAO DESCRIT|\bSEM DESCRI|^[\d ]+$")


# ------------------------------------------------------------------------------------------------ guardar e ler
def _todas(banco: Banco) -> dict:
    try:
        d = json.loads(banco.meta(CHAVE, "") or "{}")
    except (TypeError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def _limpa(f: dict | None) -> dict:
    f = f if isinstance(f, dict) else {}
    juntar = {str(k).upper(): {"em": str(v["em"]).upper(), "nome": str(v.get("nome") or v["em"])}
              for k, v in (f.get("juntar") or {}).items()
              if isinstance(v, dict) and v.get("em") and str(v["em"]).upper() != str(k).upper()}
    return {"juntar": juntar, "fora": sorted({str(c).upper() for c in f.get("fora") or []}),
            "separados": sorted({str(c) for c in f.get("separados") or []}),
            "ordem": [[str(a).upper(), str(b).upper()] for a, b in f.get("ordem") or [] if a != b],
            "nomes": {" ".join(str(k).split()).upper(): str(v or "") for k, v in (f.get("nomes") or {}).items()},
            "datum": str(f.get("datum") or "").upper(), "notas": str(f.get("notas") or "")[:4000]}


def todas(banco: Banco) -> dict[str, dict]:
    return {b: _limpa(f) for b, f in _todas(banco).items()}


def ler(banco: Banco, bacia: str) -> dict:
    return _limpa(_todas(banco).get(bacia))


def guardar(banco: Banco, bacia: str, ficha: dict) -> dict:
    todas = _todas(banco)
    todas[bacia] = _limpa(ficha)
    banco.definir_meta(CHAVE, json.dumps(todas, ensure_ascii=False))
    return todas[bacia]


def mudar(banco: Banco, bacia: str, acao: str, **a) -> dict:
    """Uma mudança na ficha: juntar(de, em, nome), separar(de), tirar(chave), devolver(chave), recusar(sugestao),
    aceitar_de_novo(sugestao), ordem(acima, abaixo), sem_ordem(acima, abaixo), datum(chave), notas(texto),
    nomes({sigla: nome, ou None para desfazer}): use motor/nomes.py, que também passa o nome para os topos lidos."""
    f = ler(banco, bacia)
    if acao == "juntar":
        em = str(a["em"]).upper()
        em = f["juntar"].get(em, {}).get("em", em)                # o destino já foi juntado a outro: vai direto
        de = [str(c).upper() for c in a["de"]]
        for c in de:
            if c != em:
                f["juntar"][c] = {"em": em, "nome": a.get("nome") or em}
        for v in f["juntar"].values():                            # o que apontava para `de` acompanha
            if v["em"] in de:
                v.update(em=em, nome=a.get("nome") or em)
        f["juntar"].pop(em, None)
    elif acao == "separar":
        for c in a["de"]:
            f["juntar"].pop(str(c).upper(), None)
    elif acao == "tirar":
        f["fora"].append(a["chave"])
    elif acao == "devolver":
        f["fora"] = [c for c in f["fora"] if c != str(a["chave"]).upper()]
    elif acao == "recusar":
        f["separados"].append(a["sugestao"])
    elif acao == "aceitar_de_novo":
        f["separados"] = [s for s in f["separados"] if s != a["sugestao"]]
    elif acao in ("ordem", "sem_ordem"):
        par = {str(a["acima"]).upper(), str(a["abaixo"]).upper()}
        f["ordem"] = [p for p in f["ordem"] if set(p) != par]
        if acao == "ordem":
            f["ordem"].append([a["acima"], a["abaixo"]])
    elif acao == "datum":
        f["datum"] = a.get("chave") or ""
    elif acao == "nomes":
        for sigla, nome in a["nomes"].items():
            f["nomes"].pop(sigla, None)
            if nome is not None:
                f["nomes"][sigla] = nome
    elif acao == "notas":
        f["notas"] = a.get("texto") or ""
    else:
        raise ValueError(f"Mudança desconhecida: {acao}")
    return guardar(banco, bacia, f)


# ------------------------------------------------------------------------------------------------------- aplicar
def aplicar(unidades: list[dict], ficha: dict) -> list[dict]:
    """As unidades de um poço (de cima para baixo) com os nomes juntados e o que não é formação de fora."""
    fora, juntar = set(ficha.get("fora") or []), ficha.get("juntar") or {}
    if not fora and not juntar:
        return unidades
    out: list[dict] = []
    for u in unidades:
        if u["chave"] in fora:
            # "profundidade final" no fim da coluna: a formação de cima não teve a base atingida
            if out and u is unidades[-1] and out[-1]["base"] is not None and abs(out[-1]["base"] - u["topo"]) < 1:
                out[-1] = dict(out[-1], base_atingida=False)
            continue
        j = juntar.get(u["chave"])
        if j:
            u = dict(u, chave=j["em"], nome=j["nome"], **({"sigla": j["em"]} if "sigla" in u else {}))
        if out and out[-1]["chave"] == u["chave"] and any(v["em"] == u["chave"] for v in juntar.values()):
            if u["topo"] - out[-1]["topo"] >= MESMO_TOPO_M:        # a de baixo continua a de cima; senão é a mesma, repetida
                out[-1] = dict(out[-1], **{k: u[k] for k in ("base", "cota_base", "base_atingida")})
        else:
            out.append(u)
    return out


class Fichas:
    """As fichas das bacias de uma montagem, lidas uma vez. Guarda o que foi usado, para o registro e os avisos."""

    def __init__(self, banco: Banco):
        self._todas = {b: _limpa(f) for b, f in _todas(banco).items()}
        self._usados: Counter = Counter()
        self._bacias: set[str] = set()

    def aplicar(self, bacia: str, unidades: list[dict]) -> list[dict]:
        f = self._todas.get(bacia)
        if not f:
            return unidades
        self._bacias.add(bacia)
        for u in unidades:
            if u["chave"] in f["juntar"]:
                self._usados[(u["nome"], f["juntar"][u["chave"]]["nome"])] += 1
            elif u["chave"] in f["fora"]:
                self._usados[(u["nome"], None)] += 1
        return aplicar(unidades, f)

    def forcar(self) -> list[list[str]]:
        """Pares de ordem escolhidos pela pessoa nas bacias usadas."""
        return [p for b in sorted(self._bacias) for p in self._todas[b]["ordem"]]

    def usados(self) -> list[dict]:
        return [{"de": de, "em": em, "pocos": n} for (de, em), n in sorted(self._usados.items(), key=lambda t: -t[1])]

    def aviso(self) -> str:
        if not self._usados:
            return ""
        partes = [f"{x['de']} {'em ' + x['em'] if x['em'] else 'fora'} ({x['pocos']} poço(s))" for x in self.usados()]
        return f"Pela sua ficha da bacia: {'; '.join(partes[:8])}{'; …' if len(partes) > 8 else ''}."


# ----------------------------------------------------------------------------------------------------- sugestões
def normal(nome: str) -> str:
    """"FM JANDAÍRA" e "Formação Jandaíra" → "JANDAIRA"."""
    t = unicodedata.normalize("NFD", nome or "")
    t = "".join(c for c in t if unicodedata.category(c) != "Mn").upper()
    return " ".join(p for p in re.split(r"[^A-Z0-9]+", t) if p and p not in _PALAVRAS_DE_NIVEL)


def parecidos(a: str, b: str) -> bool:
    """Mesmo nome escrito de outro jeito. Números diferentes (Açu 1 e Açu 2) nunca são o mesmo nome."""
    a, b = normal(a), normal(b)
    if not a or not b or re.findall(r"\d+", a) != re.findall(r"\d+", b):
        return False
    return a == b or (min(len(a), len(b)) >= 5 and SequenceMatcher(None, a, b).ratio() >= SEMELHANCA_MIN)


def sugestoes(colunas: dict[str, list[dict]], ficha: dict | None = None) -> list[dict]:
    """O que parece ser a mesma formação com outro nome, ou não ser formação. `colunas`: {poço: unidades de cima para
    baixo}, já com a ficha aplicada. [{id, tipo, de, em, nome, nomes, pocos}]"""
    recusadas = set((ficha or {}).get("separados") or [])
    pocos: dict[str, list[str]] = defaultdict(list)
    nomes: dict[str, str] = {}
    topo = {(pid, u["chave"]): u["topo"] for pid, us in colunas.items() for u in reversed(us)}
    for pid, us in colunas.items():
        for c in dict.fromkeys(u["chave"] for u in us):
            pocos[c].append(pid)
        for u in us:
            nomes.setdefault(u["chave"], u["nome"])
    conj = {c: set(p) for c, p in pocos.items()}
    out: list[dict] = []

    def por(tipo, de, em):
        ident = f"{tipo}:{'+'.join(de)}>{em or ''}"
        if ident not in recusadas:
            out.append({"id": ident, "tipo": tipo, "de": de, "em": em, "nome": nomes.get(em, ""),
                        "nomes": [nomes[c] for c in de], "pocos": sorted({p for c in de for p in pocos[c]})})

    resolvidas = set()
    for c in sorted(pocos):
        if _NAO_E_FORMACAO.search(normal(nomes[c]) or c):
            resolvidas.add(c)
            por("fora", [c], None)

    def separadas(a, b):                   # no mesmo poço, em profundidades diferentes: são duas formações
        return any(abs(topo[(p, a)] - topo[(p, b)]) >= MESMO_TOPO_M for p in conj[a] & conj[b])

    # nomes parecidos: o de menos poços vai para o de mais poços
    ordem = sorted((c for c in pocos if c not in resolvidas), key=lambda c: (-len(pocos[c]), c))
    for i, c in enumerate(ordem):
        em = next((d for d in ordem[:i] if d not in resolvidas and parecidos(nomes[c], nomes[d])
                   and not separadas(c, d)), None)
        if em:
            resolvidas.add(c)
            por("nome", [c], em)
    for de, em in _laterais(colunas, {c: v for c, v in conj.items() if c not in resolvidas}):
        por("lateral", de, em)
    return out


def _laterais(colunas: dict[str, list[dict]], conj: dict[str, set]) -> list[tuple[list[str], str]]:
    """Unidades que ocupam o mesmo lugar na coluna e nunca aparecem juntas: A entre X e Y nuns poços, B (ou B e C)
    entre as mesmas X e Y em outros. Ex.: Ilhas indiviso × Pojuca e Marfim, entre São Sebastião e Candeias."""
    vizinhas: dict[str, Counter] = defaultdict(Counter)
    trechos: dict[tuple, Counter] = defaultdict(Counter)
    for us in colunas.values():
        ch = [c for c in dict.fromkeys(u["chave"] for u in us) if c in conj]
        for i in range(len(ch)):
            if 0 < i < len(ch) - 1:
                vizinhas[ch[i]][(ch[i - 1], ch[i + 1])] += 1
            for j in range(i + 2, min(i + 4, len(ch))):           # trechos de 1 ou 2 unidades entre X e Y
                trechos[(ch[i], ch[j])][tuple(ch[i + 1:j])] += 1
    out, vistos = [], set()
    for a in sorted(conj, key=lambda c: (-len(conj[c]), c)):
        if a in vistos or not vizinhas[a] or mor.embasamento(a):
            continue
        entre, n = vizinhas[a].most_common(1)[0]
        if n < MIN_POCOS_LATERAL:
            continue
        for trecho, m in trechos[entre].most_common():
            if m < MIN_POCOS_LATERAL or a in trecho or vistos & set(trecho) or any(conj[a] & conj[c] for c in trecho):
                continue
            vistos |= {a, *trecho}
            out.append((list(trecho), a))
            break
    return out
