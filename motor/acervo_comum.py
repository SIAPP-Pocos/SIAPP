"""
Acervo comum do computador (1.8): o que o levantamento leu do portal REATE é público e igual para qualquer projeto,
então fica também numa pasta comum, ao lado dos projetos (`Acervo comum\\acervo.sqlite`). Dois projetos na mesma bacia
não precisam levantar tudo duas vezes.

- **Publicar** (projeto → comum): ao fim de um levantamento (ou de um cancelamento) e depois de listar as pastas de poço
  da bacia, o que o projeto leu da bacia vai para o acervo comum, junto com as cópias locais pequenas (AGP, dados
  direcionais, esquemas de ferramentas).
- **Usar** (comum → projeto): ao conectar uma bacia, se o acervo comum tem uma leitura mais nova que a do projeto, o
  projeto passa a usá-la na hora. Cada projeto continua com o seu banco: a cópia vai para as mesmas tabelas, então todo
  o resto do SIAPP (mapa, ficha, seção, bloco) funciona igual. "Levantar de novo" continua só lendo o que mudou.

Fica no acervo comum só o que vem do portal: pastas de poço, arquivos e a classificação deles, AGP (com os topos),
dados direcionais e esquemas de ferramentas. Downloads, correções, transcrições e interpretações continuam só no
projeto.

A cópia junta em vez de substituir: linha com a mesma chave (bacia, caminho no portal) vem da origem; o que só o
destino tem fica. Para um poço que a origem listou, os arquivos do destino que a origem não viu saem (sumiram do
portal), como no próprio levantamento.
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3

from .banco import Banco, agora

NOME_PASTA = "Acervo comum"
ARQUIVO_BANCO = "acervo.sqlite"
# tabelas com chave (bacia, caminho) e a cópia local de cada linha (relativa à pasta do projeto), quando há
TABELAS = ("reate", "acervo_pocos", "acervo_arquivos", "agp", "esquemas", "direcionais")
TABELAS_COM_ARQUIVO = ("agp", "esquemas", "direcionais")
PASTAS_COPIA = ("agp", "esquemas", "direcionais")     # onde ficam as cópias locais, dentro do projeto


def pasta_comum(pasta_dados: str) -> str:
    return os.path.join(pasta_dados, NOME_PASTA)


def abrir(pasta: str) -> Banco:
    """O banco do acervo comum (criado na primeira vez, com o mesmo esquema do banco de um projeto)."""
    os.makedirs(pasta, exist_ok=True)
    return Banco(os.path.join(pasta, ARQUIVO_BANCO))


def _colunas(c: sqlite3.Connection, esquema: str, tabela: str) -> list[str]:
    return [r[1] for r in c.execute(f"PRAGMA {esquema}.table_info({tabela})")]


def _copiar(c: sqlite3.Connection, origem: str, destino: str, bacia: str) -> dict:
    """Copia as linhas da bacia de `origem` para `destino` (esquemas anexados na mesma conexão). Devolve quantas."""
    n = {}
    # arquivos de um poço que a origem listou e ela não viu: sumiram do portal
    c.execute(f"""DELETE FROM {destino}.acervo_arquivos WHERE bacia = ?
                    AND poco_caminho IN (SELECT caminho FROM {origem}.acervo_pocos WHERE bacia = ?)
                    AND caminho NOT IN (SELECT caminho FROM {origem}.acervo_arquivos WHERE bacia = ?)""",
              (bacia, bacia, bacia))
    for t in TABELAS:
        cols = [k for k in _colunas(c, origem, t) if k in set(_colunas(c, destino, t))]
        lista = ", ".join(cols)
        cur = c.execute(f"INSERT OR REPLACE INTO {destino}.{t} ({lista}) SELECT {lista} FROM {origem}.{t} "
                        "WHERE bacia = ?", (bacia,))
        n[t] = cur.rowcount
    # topos (sem chave própria): os do AGP que veio da origem são trocados pelos da origem
    cols = [k for k in _colunas(c, origem, "agp_unidades") if k in set(_colunas(c, destino, "agp_unidades"))]
    lista = ", ".join(cols)
    c.execute(f"""DELETE FROM {destino}.agp_unidades WHERE bacia = ?
                    AND caminho IN (SELECT caminho FROM {origem}.agp WHERE bacia = ?)""", (bacia, bacia))
    c.execute(f"INSERT INTO {destino}.agp_unidades ({lista}) SELECT {lista} FROM {origem}.agp_unidades WHERE bacia = ?",
              (bacia,))
    return n


def _locais(c: sqlite3.Connection, esquema: str, bacia: str) -> list[str]:
    out = []
    for t in TABELAS_COM_ARQUIVO:
        out += [r[0] for r in c.execute(f"SELECT arquivo_local FROM {esquema}.{t} WHERE bacia = ? "
                                        "AND arquivo_local IS NOT NULL AND arquivo_local != ''", (bacia,))]
    return out


def _dentro(raiz: str, rel: str) -> str | None:
    """Caminho absoluto de `rel` dentro de `raiz`, só se for uma das pastas de cópia (nada fora delas)."""
    rel = str(rel).replace("\\", "/")
    if not rel or rel.startswith("/") or ":" in rel or rel.split("/")[0] not in PASTAS_COPIA:
        return None
    alvo = os.path.realpath(os.path.join(raiz, *rel.split("/")))
    base = os.path.realpath(raiz)
    return alvo if os.path.commonpath([alvo, base]) == base else None


def _copiar_arquivos(rels: list[str], de: str, para: str) -> int:
    """Copia as cópias locais que faltam (ou mudaram de tamanho) de uma pasta para a outra."""
    n = 0
    for rel in rels:
        origem, destino = _dentro(de, rel), _dentro(para, rel)
        if not origem or not destino or not os.path.isfile(origem):
            continue
        if os.path.isfile(destino) and os.path.getsize(destino) == os.path.getsize(origem):
            continue
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        shutil.copy2(origem, destino)
        n += 1
    return n


def _ler_meta(banco: Banco, chave: str) -> dict | None:
    try:
        v = banco.meta(chave)
        return json.loads(v) if v else None
    except (ValueError, TypeError):
        return None


def _tem_dados(banco: Banco, bacia: str) -> bool:
    with banco.leitura() as c:
        return bool(c.execute("SELECT 1 FROM reate WHERE bacia = ? LIMIT 1", (bacia,)).fetchone()
                    or c.execute("SELECT 1 FROM acervo_pocos WHERE bacia = ? LIMIT 1", (bacia,)).fetchone())


def publicar(projeto_banco: Banco, pasta_projeto: str, nome_projeto: str, pasta: str, bacia: str) -> dict | None:
    """Projeto → acervo comum. Devolve o registro gravado no comum (ou None, se o projeto não tem nada da bacia)."""
    if not _tem_dados(projeto_banco, bacia):
        return None
    comum = abrir(pasta)
    with projeto_banco.conexao() as c:
        c.execute("ATTACH DATABASE ? AS comum", (comum.caminho,))
        try:
            n = _copiar(c, "main", "comum", bacia)
            rels = _locais(c, "main", bacia)
            c.commit()
        finally:
            c.execute("DETACH DATABASE comum")
    _copiar_arquivos(rels, pasta_projeto, pasta)
    quando = agora()
    anterior = _ler_meta(comum, "publicado:" + bacia) or {}
    # a versão desempata duas leituras no mesmo segundo
    registro = {"quando": quando, "versao": int(anterior.get("versao") or 0) + 1, "projeto": nome_projeto, "linhas": n}
    for chave in ("levantamento_tempo:", "pastas_listadas:"):
        v = projeto_banco.meta(chave + bacia)
        if v:
            comum.definir_meta(chave + bacia, v)
    comum.definir_meta("publicado:" + bacia, json.dumps(registro, ensure_ascii=False))
    projeto_banco.definir_meta("acervo_comum:" + bacia, json.dumps(
        {"quando": quando, "versao": registro["versao"], "de": "este projeto"}))
    return registro


def situacao(projeto_banco: Banco, pasta: str, bacia: str) -> dict:
    """O que o acervo comum tem da bacia e se é mais novo que o que o projeto já usa."""
    caminho = os.path.join(pasta, ARQUIVO_BANCO)
    if not os.path.isfile(caminho):
        return {"tem": False, "mais_novo": False}
    comum = abrir(pasta)
    pub = _ler_meta(comum, "publicado:" + bacia)
    if not pub:
        return {"tem": False, "mais_novo": False}
    local = _ler_meta(projeto_banco, "acervo_comum:" + bacia) or {}
    return {"tem": True, "publicado": pub, "tempo": _ler_meta(comum, "levantamento_tempo:" + bacia),
            "pastas": _ler_meta(comum, "pastas_listadas:" + bacia),
            "mais_novo": _marca(pub) > _marca(local)}


def _marca(d: dict) -> tuple:
    return (d.get("quando") or "", int(d.get("versao") or 0))


def usar(projeto_banco: Banco, pasta_projeto: str, pasta: str, bacia: str) -> dict | None:
    """Acervo comum → projeto, se o comum tem uma leitura mais nova da bacia. Devolve o que foi usado (ou None)."""
    sit = situacao(projeto_banco, pasta, bacia)
    if not sit["mais_novo"]:
        return None
    comum = abrir(pasta)
    with projeto_banco.conexao() as c:
        c.execute("ATTACH DATABASE ? AS comum", (comum.caminho,))
        try:
            n = _copiar(c, "comum", "main", bacia)
            rels = _locais(c, "main", bacia)
            c.commit()
        finally:
            c.execute("DETACH DATABASE comum")
    _copiar_arquivos(rels, pasta, pasta_projeto)
    pub = sit["publicado"]
    for chave, valor in (("levantamento_tempo:", sit.get("tempo")), ("pastas_listadas:", sit.get("pastas"))):
        atual = _ler_meta(projeto_banco, chave + bacia) or {}
        if valor and (valor.get("fim") or valor.get("quando") or "") > (atual.get("fim") or atual.get("quando") or ""):
            projeto_banco.definir_meta(chave + bacia, json.dumps({**valor, "de_outro_projeto": pub.get("projeto")},
                                                                 ensure_ascii=False))
    projeto_banco.definir_meta("acervo_comum:" + bacia, json.dumps(
        {"quando": pub["quando"], "versao": pub.get("versao") or 0, "de": pub.get("projeto") or "outro projeto",
         "usado_em": agora()}, ensure_ascii=False))
    return {"bacia": bacia, "projeto": pub.get("projeto"), "quando": pub["quando"], "linhas": n}


def origem(projeto_banco: Banco, bacia: str) -> dict | None:
    """De onde veio o que o projeto usa da bacia: {"quando", "de"} (o próprio projeto ou outro, pelo acervo comum)."""
    return _ler_meta(projeto_banco, "acervo_comum:" + bacia)
