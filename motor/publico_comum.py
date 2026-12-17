"""
Tabelas públicas compartilhadas entre os projetos (1.8): o **Cadastro da ANP**, a **Produção da ANP** (por campo) e as
**Camadas geográficas** são iguais para qualquer projeto, então ficam também no acervo comum do computador (a mesma
pasta `Acervo comum\\` do levantamento, ver `acervo_comum.py`). Um projeto que baixa uma delas deixa uma cópia lá; um
projeto que abre e não tem (ou tem uma mais velha) passa a usar a do acervo comum, sem baixar de novo.

- Cadastro: as linhas de `pocos` que vieram da ANP (`fonte` começa com "anp"), os apelidos da ANP e o registro
  `cadastro_anp` (quando foi importado). Vale o importado por último.
- Produção: por campo (`producao_poco`, `producao_zona` e `campos_anp`, pela chave do campo). Vale a baixada por último
  (`campos_anp.atualizado_em`).
- Camadas: os arquivos de `sig\\` (GeoJSON e, quando há, o shapefile original) e o índice `sig\\camadas.json`. Vale a
  baixada por último (`baixado_em` de cada camada).

O que é do projeto (poços fora do cadastro, transcrições, escolhas) nunca vai para o acervo comum.
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from . import acervo_comum as mac
from . import camadas as mca
from .banco import Banco

PASTA_SIG = "sig"


def _colunas(c: sqlite3.Connection, esquema: str, tabela: str) -> list[str]:
    return [r[1] for r in c.execute(f"PRAGMA {esquema}.table_info({tabela})")]


def _comuns(c, origem: str, destino: str, tabela: str) -> str:
    dest = set(_colunas(c, destino, tabela))
    return ", ".join(k for k in _colunas(c, origem, tabela) if k in dest)


def _meta(banco: Banco, chave: str) -> dict | None:
    v = banco.meta(chave)
    if not v:
        return None
    try:
        return json.loads(v)
    except (TypeError, ValueError):
        return None


@contextmanager
def _anexado(destino: Banco, outro: Banco):
    """Conexão do `destino` com o `outro` anexado como "outro"."""
    with destino.conexao() as c:
        c.execute("ATTACH DATABASE ? AS outro", (outro.caminho,))
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.execute("DETACH DATABASE outro")


# ===================================================================== cadastro da ANP
def _quando_cadastro(banco: Banco) -> str:
    return (_meta(banco, "cadastro_anp") or {}).get("importado_em") or ""


def _copiar_cadastro(de: Banco, para: Banco) -> int:
    with _anexado(para, de) as c:
        c.execute("DELETE FROM main.pocos WHERE fonte LIKE 'anp%'")
        c.execute("DELETE FROM main.apelidos WHERE origem = 'anp'")
        cols = _comuns(c, "outro", "main", "pocos")
        n = c.execute(f"INSERT OR REPLACE INTO main.pocos ({cols}) SELECT {cols} FROM outro.pocos "
                      "WHERE fonte LIKE 'anp%'").rowcount
        cols = _comuns(c, "outro", "main", "apelidos")
        c.execute(f"INSERT OR IGNORE INTO main.apelidos ({cols}) SELECT {cols} FROM outro.apelidos WHERE origem = 'anp'")
    meta = de.meta("cadastro_anp")
    if meta:
        para.definir_meta("cadastro_anp", meta)
    return n


def publicar_cadastro(projeto: Banco, pasta: str) -> bool:
    """Projeto → acervo comum, se o cadastro do projeto é mais novo que o do comum."""
    q = _quando_cadastro(projeto)
    if not q:
        return False
    comum = mac.abrir(pasta)
    if q <= _quando_cadastro(comum):
        return False
    _copiar_cadastro(projeto, comum)
    return True


def usar_cadastro(projeto: Banco, pasta: str) -> dict | None:
    """Acervo comum → projeto, se o comum tem um cadastro mais novo. Devolve {"pocos", "importado_em"} ou None."""
    if not os.path.isfile(os.path.join(pasta, mac.ARQUIVO_BANCO)):
        return None
    comum = mac.abrir(pasta)
    q = _quando_cadastro(comum)
    if not q or q <= _quando_cadastro(projeto):
        return None
    n = _copiar_cadastro(comum, projeto)
    return {"pocos": n, "importado_em": q}


# ===================================================================== produção da ANP (por campo)
def _campos(banco: Banco) -> dict[str, str]:
    with banco.leitura() as c:
        return {r["chave"]: r["atualizado_em"] or "" for r in c.execute("SELECT chave, atualizado_em FROM campos_anp")}


def _copiar_campo(de: Banco, para: Banco, chave: str) -> None:
    with _anexado(para, de) as c:
        for t, k in (("producao_poco", "campo"), ("producao_zona", "campo"), ("campos_anp", "chave")):
            c.execute(f"DELETE FROM main.{t} WHERE {k} = ?", (chave,))
            cols = _comuns(c, "outro", "main", t)
            c.execute(f"INSERT INTO main.{t} ({cols}) SELECT {cols} FROM outro.{t} WHERE {k} = ?", (chave,))


def publicar_producao(projeto: Banco, pasta: str, campo: str | None = None) -> list[str]:
    """Projeto → acervo comum: os campos (ou só `campo`) que o projeto tem mais novos que o comum."""
    from .producao import chave_campo
    meus = _campos(projeto)
    if campo:
        meus = {k: v for k, v in meus.items() if k == chave_campo(campo)}
    if not meus:
        return []
    comum = mac.abrir(pasta)
    deles = _campos(comum)
    feitos = [k for k, q in meus.items() if q and q > deles.get(k, "")]
    for k in feitos:
        _copiar_campo(projeto, comum, k)
    return feitos


def usar_producao(projeto: Banco, pasta: str) -> list[str]:
    """Acervo comum → projeto: os campos que o comum tem mais novos (ou que o projeto não tem). Devolve os nomes."""
    if not os.path.isfile(os.path.join(pasta, mac.ARQUIVO_BANCO)):
        return []
    comum = mac.abrir(pasta)
    meus = _campos(projeto)
    feitos = [k for k, q in _campos(comum).items() if q and q > meus.get(k, "")]
    for k in feitos:
        _copiar_campo(comum, projeto, k)
    if not feitos:
        return []
    with projeto.leitura() as c:
        nomes = {r["chave"]: r["nome"] for r in c.execute("SELECT chave, nome FROM campos_anp")}
    return [nomes.get(k) or k for k in feitos]


# ===================================================================== camadas geográficas
def _indice(raiz: str) -> dict:
    try:
        with open(os.path.join(raiz, PASTA_SIG, "camadas.json"), encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d.get("camadas"), dict) else {"camadas": {}}
    except (OSError, ValueError, AttributeError):
        return {"camadas": {}}


def _gravar_indice(raiz: str, idx: dict) -> None:
    caminho = os.path.join(raiz, PASTA_SIG, "camadas.json")
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(idx, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, caminho)


def _dentro(raiz: str, rel: str) -> str | None:
    """Caminho de `rel` dentro de `raiz/sig` (None se sair de lá)."""
    alvo = os.path.realpath(os.path.join(raiz, rel))
    base = os.path.realpath(os.path.join(raiz, PASTA_SIG))
    return alvo if alvo.startswith(base + os.sep) else None


def _sincronizar_camadas(de: str, para: str) -> list[str]:
    """Copia de `de` para `para` as camadas que `para` não tem ou tem mais velhas. Devolve os nomes copiados."""
    origem, destino = _indice(de), _indice(para)
    feitos = []
    for ident, reg in origem["camadas"].items():
        if reg.get("fonte") == "Minhas":                   # arquivos seus ficam só no projeto (1.9)
            continue
        atual = destino["camadas"].get(ident)
        if atual and (atual.get("baixado_em") or "") >= (reg.get("baixado_em") or ""):
            continue
        rel = reg.get("arquivo") or ""
        a, b = _dentro(de, rel), _dentro(para, rel)
        if not a or not b or not os.path.isfile(a):
            continue
        os.makedirs(os.path.dirname(b), exist_ok=True)
        shutil.copy2(a, b)
        pasta_shp = a[:-len(".geojson")] if a.endswith(".geojson") else None
        if pasta_shp and os.path.isdir(pasta_shp):          # o shapefile original, quando há
            shutil.copytree(pasta_shp, b[:-len(".geojson")], dirs_exist_ok=True)
        destino["camadas"][ident] = reg
        feitos.append(reg.get("nome") or ident)
    if feitos:
        destino["atualizado_em"] = max(r.get("baixado_em") or "" for r in destino["camadas"].values())
        _gravar_indice(para, destino)
    return feitos


def publicar_camadas(pasta_projeto: str, pasta: str) -> list[str]:
    return _sincronizar_camadas(pasta_projeto, pasta)


def usar_camadas(pasta_projeto: str, pasta: str) -> list[str]:
    if not os.path.isdir(os.path.join(pasta, PASTA_SIG)):
        return []
    return _sincronizar_camadas(pasta, pasta_projeto)


# ===================================================================== tudo de uma vez
def sincronizar(projeto: Banco, pasta_projeto: str, pasta: str) -> dict:
    """Na abertura do projeto: primeiro usa o que o acervo comum tem de mais novo; depois guarda lá o que o projeto tem
    de mais novo (projetos de antes da 1.8). Devolve o que veio do acervo comum."""
    usado = {"cadastro": usar_cadastro(projeto, pasta), "producao": usar_producao(projeto, pasta),
             "camadas": usar_camadas(pasta_projeto, pasta)}
    publicar_cadastro(projeto, pasta)
    publicar_producao(projeto, pasta)
    publicar_camadas(pasta_projeto, pasta)
    return usado


# ===================================================================== situação (menu "Atualizar bases", 1.8)
# Prazo escolhido pelo SIAPP para lembrar de atualizar (não é um prazo da ANP): passado dele, o menu ganha um ponto.
DIAS_PARA_ATUALIZAR = 90


def _dias_desde(iso: str, hoje: datetime | None = None) -> int | None:
    if not iso:
        return None
    try:
        d = datetime.fromisoformat(iso)
    except ValueError:
        return None
    hoje = hoje or datetime.now(d.tzinfo)
    if d.tzinfo is None and hoje.tzinfo is not None:
        hoje = hoje.replace(tzinfo=None)
    return max(0, (hoje - d).days)


def _estado(iso: str, obrigatoria: bool, hoje=None) -> str:
    dias = _dias_desde(iso, hoje)
    if dias is None:
        return "nunca" if obrigatoria else "opcional"
    return "velha" if dias > DIAS_PARA_ATUALIZAR else "ok"


def situacao(projeto: Banco, pasta_projeto: str, hoje: datetime | None = None) -> dict:
    """Quando cada base pública do projeto foi baixada e se já é hora de atualizar. O cadastro é a única
    obrigatória (o mapa depende dele); produção e camadas só contam depois de baixadas uma vez."""
    cad = _quando_cadastro(projeto)
    campos = _campos(projeto)
    prod = min(campos.values()) if campos else ""
    idx = mca.indice(pasta_projeto)["camadas"] if pasta_projeto else {}
    idx = {k: c for k, c in idx.items() if c.get("fonte") != "Minhas"}     # não há o que atualizar nelas
    datas = [c.get("baixado_em") or "" for c in idx.values()]
    cam = min(datas) if datas else ""
    itens = {
        "cadastro": {"em": cad, "estado": _estado(cad, True, hoje)},
        "producao": {"em": prod, "n": len(campos), "estado": _estado(prod, False, hoje)},
        "camadas": {"em": cam, "n": len(idx), "estado": _estado(cam, False, hoje)},
    }
    return {**itens, "dias": DIAS_PARA_ATUALIZAR,
            "atencao": any(i["estado"] in ("nunca", "velha") for i in itens.values())}
