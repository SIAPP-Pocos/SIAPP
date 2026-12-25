"""Nome por extenso das unidades do AGP, em qualquer bacia: o que é seguro, o que é sugestão e o que a pessoa escolheu.

O AGP abrevia os nomes (sigla de até 6 letras). `recursos/estratigrafia.json` tem dois tipos de nome:

- **seguro**: a sigla foi vista em AGPs e o nome está publicado. Aparece sozinho;
- **sugestão** (`"sugestao": true`): leitura do SIAPP. A sigla fica até a pessoa confirmar.

Sigla que o dicionário não conhece também ganha sugestão, se for a abreviação de uma formação que o cadastro da ANP dá para a
mesma bacia. A escolha da pessoa fica na ficha da bacia (motor/ficha_bacia.py) e vale mais que o dicionário.

`do_projeto` devolve o dicionário de `agp.ler_estratigrafia` com as escolhas, na chave "@BACIA|SIGLA".
"""

from __future__ import annotations

import json
import re

from . import agp as magp
from . import ficha_bacia as mfb
from .banco import Banco
from .texto import sem_acento

NOME_MAX = 60


def _sigla(s: str) -> str:
    return " ".join((s or "").split()).upper()


def do_projeto(banco: Banco, caminho: str) -> dict:
    """{código ou sigla: nome} do dicionário, mais as escolhas das fichas das bacias deste projeto."""
    nomes = magp.ler_estratigrafia(caminho)
    for bacia, f in mfb.todas(banco).items():
        for sigla, nome in f["nomes"].items():
            nomes[magp.chave_escolhida(bacia, sigla)] = nome or sigla       # vazio: a pessoa quis ficar com a sigla
    return nomes


def _solto(s: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", sem_acento(s or "").upper())


def abreviacoes(nome: str) -> set[str]:
    """As siglas que o AGP usaria para o nome, pela regra vista nos arquivos: as 6 primeiras letras, ou 3 da primeira
    palavra e 3 da última (sem "de", "do", "dos")."""
    palavras = [_solto(p) for p in re.split(r"[\s-]+", nome or "")]
    palavras = [p for p in palavras if p and p not in ("DE", "DO", "DA", "DOS", "DAS")]
    if not palavras:
        return set()
    if len(palavras) == 1:
        return {palavras[0][:6]}
    return {palavras[0][:3] + palavras[1][:3], palavras[0][:3] + palavras[-1][:3]}


def _dicionario(caminho: str) -> dict:
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def pendentes(banco: Banco, bacia: str, caminho: str) -> list[dict]:
    """Siglas da bacia sem nome seguro nem escolha: [{sigla, nivel, pocos, sugestao, porque}], da mais comum à mais rara."""
    nomes, d = do_projeto(banco, caminho), _dicionario(caminho)
    fontes = d.get("fontes") or {}
    leituras = {_sigla(u["sigla"]): u for u in d.get("unidades", []) if u.get("sugestao")}
    por_codigo = {c: u for u in leituras.values() for c in u.get("codigos", [])}
    with banco.conexao() as c:
        linhas = [dict(r) for r in c.execute(
            """SELECT upper(sigla) AS sigla, codigo, nivel, count(DISTINCT poco_id) AS pocos FROM agp_unidades
               WHERE bacia = ? AND tip = 'L' AND coalesce(sigla, '') != '' GROUP BY upper(sigla), codigo, nivel
               ORDER BY pocos DESC""", (bacia,))]
        cadastro = [r[0] for r in c.execute(
            """SELECT DISTINCT p.formacao_final FROM pocos p WHERE coalesce(p.formacao_final, '') != ''
               AND p.bacia IN (SELECT DISTINCT q.bacia FROM pocos q JOIN agp g ON g.poco_id = q.id WHERE g.bacia = ?)
               ORDER BY 1""", (bacia,))]
    # nome do cadastro que já é de outra sigla não serve de sugestão
    usados = {_solto(v) for k, v in nomes.items() if not k.startswith("#")}
    saida: dict[str, dict] = {}
    for x in linhas:
        sigla = _sigla(x["sigla"])
        if sigla in saida:
            saida[sigla]["pocos"] = max(saida[sigla]["pocos"], x["pocos"])
            continue
        if magp.nome_conhecido(nomes, bacia, sigla, x["codigo"]):
            continue
        u = por_codigo.get(x["codigo"] or "") or leituras.get(sigla)
        nome, porque = (u["nome"], fontes.get(u.get("fonte") or "", "")) if u else ("", "")
        if not u:
            servem = [n for n in cadastro if sigla in abreviacoes(n) and _solto(n) not in usados]
            if len(servem) == 1:
                nome, porque = servem[0], "É a formação do cadastro da ANP, nesta bacia, que a sigla abrevia."
        saida[sigla] = {"sigla": sigla, "nivel": magp.NIVEIS.get(x["nivel"] or "", ""), "pocos": x["pocos"],
                        "sugestao": nome, "porque": porque}
    return sorted(saida.values(), key=lambda s: (-s["pocos"], s["sigla"]))


def escolhidos(banco: Banco, bacia: str) -> list[dict]:
    """[{sigla, nome}] do que a pessoa decidiu na bacia; nome vazio: ficar com a sigla."""
    return [{"sigla": s, "nome": n} for s, n in sorted(mfb.ler(banco, bacia)["nomes"].items())]


def escolher(banco: Banco, bacia: str, nomes: dict[str, str | None], caminho: str) -> dict:
    """Guarda o nome de cada sigla ({sigla: nome}; "" fica com a sigla; None desfaz a escolha) e passa para os topos já
    lidos. Devolve a ficha."""
    limpos = {}
    for sigla, nome in nomes.items():
        if not _sigla(sigla):
            raise ValueError("falta a sigla")
        limpos[_sigla(sigla)] = None if nome is None else " ".join(str(nome).split())[:NOME_MAX]
    f = mfb.mudar(banco, bacia, "nomes", nomes=limpos)
    magp.atualizar_nomes(banco, do_projeto(banco, caminho))
    return f
