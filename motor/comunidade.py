"""
Contribuições e base comunitária (repositório Comunidade).

Três operações:

  exportar   o que o usuário fez neste computador (origem "local") vira um
             pacote JSON, com autoria, para enviar ao repositório Comunidade;
  importar   o pacote de outra pessoa entra no banco com origem "pacote" e o
             id do pacote — pode ser desfeito inteiro depois;
  base       a base compilada (SQLite publicado nas Releases do repositório Comunidade)
             substitui tudo o que tem origem "base".

Formato do pacote (versão 3; a 1 e a 2 são aceitas na importação):

    {"formato": "siapp-contribuicao", "versao_formato": 3,
     "id": uuid, "criado_em": iso, "siapp_versao": "0.7.0", "licenca": "CC-BY-4.0",
     "autor": {"nome", "instituicao", "orcid"},
     "vocabulario": {"palavras": [...], "correcoes": [{"de", "para"}], "manter_original": [...]},
     "fatos": [{"id", "poco", "tipo", "nome", "valor", "unidade", "prof_topo", "prof_base",
                "observacao", "criado_em",
                "fonte": {"sha256", "caminho_remoto", "bacia", "pagina", "caixa": [x0,y0,x1,y1]}}],
     "apelidos": [{"apelido", "poco"}],
     "interpretacoes": [{"id", "poco", "criado_em", "titulo", "comentario",
                         "arquivo": {"sha256", "caminho_remoto", "bacia", "nome"},
                         "curvas_usadas", "metodos", "parametros", "parametros_automaticos",
                         "passo_m", "intervalos": [{nome, topo, base, net_pay_m, ...}]}]}

A v3 (SIAPP 0.35) acrescenta as interpretações de perfil da biblioteca
(motor/biblioteca.py): avaliações de formação com parâmetros e resumo, sem curvas.

Nenhum arquivo do REATE vai no pacote: documentos são citados pelo hash
SHA-256 e pelo caminho no portal.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import unicodedata

import requests

from . import biblioteca as mbib
from . import intervalo as miv
from . import seguranca
from .banco import Banco, agora, com_fuso, novo_id
from .vocabulario import normalizar

FORMATO = "siapp-contribuicao"
VERSAO_FORMATO = 3
VERSOES_ACEITAS = (1, 2, 3)
LICENCA = "CC-BY-4.0"
URL_ULTIMA_BASE = "https://api.github.com/repos/SIAPP-Pocos/Comunidade/releases/latest"
# só se baixa a base e o resumo das versões do próprio repositório Comunidade (1.6.1)
PREFIXO_DOWNLOAD = "https://github.com/SIAPP-Pocos/Comunidade/releases/download/"
BASE_MAX_BYTES = 300 * 1024 * 1024
RESUMO_MAX_BYTES = 5 * 1024 * 1024
TABELAS_BASE = {"meta", "vocab", "fatos", "apelidos", "contribuicoes"}      # + "interpretacoes" (formato 3)
# limites de um pacote de contribuição (1.6.1): o que passa disso não é trabalho de uma pessoa
PACOTE_MAX_BYTES = 20 * 1024 * 1024
ITENS_MAX = 50_000
PALAVRA_MAX = 80
TEXTO_MAX = 2000
NOME_ARQUIVO_BASE = "siapp-dados.sqlite"
NOME_RESUMO_BASE = "resumo.json"          # o que tem na base, publicado junto (repositório Comunidade, 21/11)

# Tipos de fato aceitos. A interface oferece estes; o validador do repositório Comunidade
# usa a mesma lista.
TIPOS_FATO = {
    "topo_formacao": "Topo de formação",
    "intervalo_alvo": "Intervalo-alvo",
    "profundidade_final": "Profundidade final",
    "revestimento": "Revestimento (sapata)",
    "teste_formacao": "Teste de formação",
    "canhoneio": "Canhoneio",
    "mesa_rotativa": "Elevação da mesa rotativa",
    "contato_fluido": "Contato de fluido",
    "propriedade_fluido": "Propriedade de fluido (API, densidade do gás…)",
    "observacao": "Observação",
    "trecho": "Trecho do texto (citação)",
}
PROF_MAX_M = 12_000


class ErroComunidade(ValueError):
    """Pacote ou base inválidos, com mensagem para o usuário."""


# ================================================================== exportar
def _sobrenome(nome: str) -> str:
    ultimo = (nome.split() or ["anonimo"])[-1]
    sem_acento = "".join(c for c in unicodedata.normalize("NFD", ultimo)
                         if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "", sem_acento.lower()) or "anonimo"


def nome_arquivo_pacote(autor: dict, quando: str | None = None) -> str:
    """Padrão do repositório Comunidade: AAAA-MM-DD_sobrenome_assunto.json."""
    data = (quando or agora())[:10]
    return f"{data}_{_sobrenome(autor.get('nome', ''))}_siapp.json"


def _fato_para_pacote(f: dict, arquivos: dict) -> dict:
    saida = {k: f[k] for k in ("id", "tipo", "nome", "valor", "unidade", "prof_topo",
                               "prof_base", "observacao", "criado_em") if f.get(k) not in (None, "")}
    saida["poco"] = f["poco_id"]
    # 1.9: o formato 3 não tem campos para o que o documento diz do intervalo; vai como texto, na observação
    extra = miv.texto(f.get("detalhes"))
    if extra:
        junto = " · ".join(x for x in (saida.get("observacao"), extra) if x)
        if len(junto) <= TEXTO_MAX:
            saida["observacao"] = junto
    if saida.get("criado_em"):
        saida["criado_em"] = com_fuso(saida["criado_em"])
    arq = arquivos.get(f.get("fonte_rel") or "", {})
    fonte = {"sha256": f.get("fonte_sha256") or arq.get("sha256"),
             "caminho_remoto": f.get("fonte_caminho") or arq.get("caminho_remoto"),
             "bacia": f.get("fonte_bacia") or arq.get("bacia"),
             "pagina": f.get("pagina"), "caixa": f.get("caixa")}
    fonte = {k: v for k, v in fonte.items() if v not in (None, "", [])}
    if fonte:
        saida["fonte"] = fonte
    return saida


def montar_pacote(banco: Banco, autor: dict, siapp_versao: str, apenas_novos: bool = True) -> dict:
    """Pacote com o que tem origem "local". `apenas_novos`: só o que mudou desde
    a última exportação (o repositório Comunidade junta os pacotes de um mesmo autor)."""
    if not (autor or {}).get("nome", "").strip():
        raise ErroComunidade("Preencha seu nome na aba Comunidade antes de exportar: "
                             "toda contribuição tem autor.")
    desde = banco.meta("ultima_exportacao", "") if apenas_novos else ""
    vocab = {"palavras": [], "correcoes": [], "manter_original": []}
    for r in banco.vocab_linhas("local"):
        if r["criado_em"] <= desde:
            continue
        if r["tipo"] == "palavra":
            vocab["palavras"].append(r["de"])
        elif r["tipo"] == "ignorar":
            vocab["manter_original"].append(r["de"])
        else:
            vocab["correcoes"].append({"de": r["de"], "para": r["para"]})
    arquivos = {a["rel"]: a for a in banco.arquivos()}
    fatos = [_fato_para_pacote(f, arquivos) for f in banco.fatos(origem="local")
             if not (apenas_novos and f.get("exportado_em"))]
    with banco.conexao() as c:
        apelidos = [{"apelido": r["chave"], "poco": r["poco_id"]}
                    for r in c.execute("SELECT * FROM apelidos WHERE origem = 'local'")]
    interpretacoes = [mbib.para_pacote(i) for i in banco.interpretacoes(origem="local")
                      if not (apenas_novos and i.get("exportado_em"))]
    return {"formato": FORMATO, "versao_formato": VERSAO_FORMATO, "id": novo_id(),
            "criado_em": agora(), "siapp_versao": siapp_versao, "licenca": LICENCA,
            "autor": {k: (autor.get(k) or "").strip() for k in ("nome", "instituicao", "orcid")
                      if (autor.get(k) or "").strip()},
            "vocabulario": vocab, "fatos": fatos, "apelidos": apelidos,
            "interpretacoes": interpretacoes}


def contar_itens(pacote: dict) -> dict:
    v = pacote.get("vocabulario") or {}
    return {"palavras": len(v.get("palavras", [])), "correcoes": len(v.get("correcoes", [])),
            "manter_original": len(v.get("manter_original", [])),
            "fatos": len(pacote.get("fatos", [])), "apelidos": len(pacote.get("apelidos", [])),
            "interpretacoes": len(pacote.get("interpretacoes", []))}


def pacote_vazio(pacote: dict) -> bool:
    return not any(contar_itens(pacote).values())


def gravar_pacote(banco: Banco, pacote: dict, pasta: str) -> str:
    """Grava o pacote e marca o que foi exportado."""
    os.makedirs(pasta, exist_ok=True)
    nome = nome_arquivo_pacote(pacote["autor"], pacote["criado_em"])
    caminho = os.path.join(pasta, nome)
    n = 2
    while os.path.exists(caminho):                 # mais de uma exportação no mesmo dia
        caminho = os.path.join(pasta, nome.replace("_siapp.json", f"_siapp-{n}.json"))
        n += 1
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(pacote, f, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)
    with banco.conexao() as c:
        ids = [f["id"] for f in pacote["fatos"]]
        c.executemany("UPDATE fatos SET exportado_em = ? WHERE id = ?",
                      [(pacote["criado_em"], i) for i in ids])
        c.executemany("UPDATE interpretacoes SET exportado_em = ? WHERE id = ? AND origem = 'local'",
                      [(pacote["criado_em"], i["id"]) for i in pacote.get("interpretacoes", [])])
        banco.definir_meta("ultima_exportacao", pacote["criado_em"], c)
        banco.registrar_pacote(pacote["id"], "exportado", autor=pacote["autor"].get("nome", ""),
                               arquivo=os.path.basename(caminho), criado_em=pacote["criado_em"],
                               resumo=contar_itens(pacote), c=c)
    return caminho


# ================================================================== validar
_RE_LETRA = re.compile(r"[A-Za-zÀ-ÿ]")


def _texto_ok(x, maximo: int, vazio: bool = True) -> bool:
    return isinstance(x, str) and len(x) <= maximo and (vazio or bool(x.strip()))


def erros_correcao(c) -> list[str]:
    if not isinstance(c, dict) or not _texto_ok(c.get("de"), PALAVRA_MAX) or not _texto_ok(c.get("para"), PALAVRA_MAX):
        return [f"Correção inválida: {str(c)[:60]!r}."]
    de = c["de"]
    if len(de) < 3 or not _RE_LETRA.search(de) or not c["para"].strip():
        return [f"Correção inválida: {de!r} → {c.get('para')!r} "
                f"(números e palavras curtas não se corrigem em todos os documentos)."]
    return []


def erros_fato(f) -> list[str]:
    if not isinstance(f, dict):
        return ["Dado transcrito inválido."]
    rotulo = f"fato {str(f.get('id', '?'))[:40]} ({str(f.get('poco', '?'))[:40]})"
    erros = []
    if f.get("tipo") not in TIPOS_FATO:
        erros.append(f"{rotulo}: tipo desconhecido {str(f.get('tipo'))[:40]!r}.")
    if not _texto_ok(f.get("poco"), PALAVRA_MAX, vazio=False):
        erros.append(f"{rotulo}: sem poço.")
    if not _texto_ok(f.get("id"), PALAVRA_MAX, vazio=False):
        erros.append(f"{rotulo}: sem identificador.")
    for campo in ("nome", "valor", "unidade", "observacao", "criado_em"):
        x = f.get(campo)
        if x is not None and not (isinstance(x, (int, float)) or _texto_ok(x, TEXTO_MAX)):
            erros.append(f"{rotulo}: {campo} longo demais ou inválido.")
    for campo in ("prof_topo", "prof_base"):
        x = f.get(campo)
        if x is not None and not (isinstance(x, (int, float)) and not isinstance(x, bool) and -100 <= x <= PROF_MAX_M):
            erros.append(f"{rotulo}: {campo} fora do intervalo (−100 a {PROF_MAX_M} m).")
    if (isinstance(f.get("prof_topo"), (int, float)) and isinstance(f.get("prof_base"), (int, float))
            and f["prof_base"] < f["prof_topo"]):
        erros.append(f"{rotulo}: base acima do topo.")
    fonte = f.get("fonte")
    if fonte is not None and (not isinstance(fonte, dict) or len(json.dumps(fonte, default=str)) > TEXTO_MAX):
        erros.append(f"{rotulo}: fonte inválida.")
    elif isinstance(fonte, dict):
        cx, pg = fonte.get("caixa"), fonte.get("pagina")
        if cx is not None and not (isinstance(cx, list) and len(cx) == 4
                                   and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in cx)):
            erros.append(f"{rotulo}: caixa inválida.")
        if pg is not None and not (isinstance(pg, int) and not isinstance(pg, bool) and 1 <= pg <= 100_000):
            erros.append(f"{rotulo}: página inválida.")
        if not all(x is None or isinstance(x, str) for x in (fonte.get("sha256"), fonte.get("caminho_remoto"),
                                                            fonte.get("bacia"))):
            erros.append(f"{rotulo}: fonte inválida.")
    return erros


def validar_pacote(p) -> list[str]:
    """Erros que impedem a importação (lista vazia = válido). Confere também tipos, quantidades e tamanhos:
    um pacote é texto de outra pessoa e entra no seu banco (1.6.1)."""
    if not isinstance(p, dict) or p.get("formato") != FORMATO:
        return ["Não é um pacote de contribuição do SIAPP."]
    v = p.get("vocabulario") or {}
    listas = {"vocabulario": v, "palavras": v.get("palavras", []) if isinstance(v, dict) else None,
              "correcoes": v.get("correcoes", []) if isinstance(v, dict) else None,
              "manter_original": v.get("manter_original", []) if isinstance(v, dict) else None,
              "fatos": p.get("fatos", []), "apelidos": p.get("apelidos", []),
              "interpretacoes": p.get("interpretacoes", [])}
    for nome, x in listas.items():
        if nome == "vocabulario":
            if not isinstance(x, dict):
                return ["O vocabulário do pacote está num formato inválido."]
        elif not isinstance(x, list):
            return [f"A lista {nome} do pacote está num formato inválido."]
        elif len(x) > ITENS_MAX:
            return [f"O pacote tem itens demais em {nome} ({len(x)}; o limite é {ITENS_MAX})."]
    erros = []
    if p.get("versao_formato") not in VERSOES_ACEITAS:
        erros.append(f"Versão de formato não suportada: {p.get('versao_formato')!r} "
                     f"(este SIAPP lê até a {VERSAO_FORMATO}). Atualize o SIAPP.")
    if not isinstance(p.get("id"), str) or len(p["id"]) < 8:
        erros.append("Pacote sem identificador (id).")
    autor = p.get("autor") if isinstance(p.get("autor"), dict) else {}
    if not _texto_ok(autor.get("nome"), 200, vazio=False):
        erros.append("Pacote sem autor.")
    if p.get("licenca") != LICENCA:
        erros.append(f"Licença deve ser {LICENCA}.")
    for k in ("instituicao", "orcid"):
        if not _texto_ok(autor.get(k) or "", 200):
            erros.append("Autor do pacote inválido.")
            break
    for w in v.get("palavras", []) + v.get("manter_original", []):
        if not _texto_ok(w, PALAVRA_MAX, vazio=False):
            erros.append(f"Palavra inválida: {str(w)[:60]!r}.")
    for c in v.get("correcoes", []):
        erros.extend(erros_correcao(c))
    for f in p.get("fatos", []):
        erros.extend(erros_fato(f))
    for a in p.get("apelidos", []):
        if not isinstance(a, dict) or not _texto_ok(a.get("apelido"), PALAVRA_MAX, False) \
                or not _texto_ok(a.get("poco"), PALAVRA_MAX, False):
            erros.append(f"Apelido inválido: {str(a)[:60]!r}.")
    inter = p.get("interpretacoes", [])
    if inter and p.get("versao_formato", 0) < 3:
        erros.append("Interpretações de perfil só existem no formato 3.")
    for i in inter if isinstance(inter, list) else []:
        erros.extend(mbib.validar(i))
    return erros


def ler_pacote(caminho: str) -> dict:
    try:
        if os.path.getsize(caminho) > PACOTE_MAX_BYTES:
            raise ErroComunidade(f"{os.path.basename(caminho)} passa de {PACOTE_MAX_BYTES // (1024 * 1024)} MB: "
                                 "não parece um pacote de contribuição.")
        with open(caminho, encoding="utf-8") as f:
            p = json.load(f)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        raise ErroComunidade(f"Não consegui ler {os.path.basename(caminho)}: {e}") from e
    erros = validar_pacote(p)
    if erros:
        raise ErroComunidade("Pacote recusado: " + " ".join(erros[:5]))
    return p


# ================================================================== importar
def previa(banco: Banco, p: dict) -> dict:
    """O que a importação faria, sem gravar nada: novidades e conflitos."""
    efetivo = banco.vocab_efetivo()
    atuais = {normalizar(de): (para, efetivo["origens"].get(normalizar(de)))
              for de, para in efetivo["correcoes"].items()}
    novos = contar_itens(p)
    conflitos, repetidas = [], 0
    for c in (p.get("vocabulario") or {}).get("correcoes", []):
        atual = atuais.get(normalizar(c["de"]))
        if atual is None:
            continue
        if normalizar(atual[0]) == normalizar(c["para"]):
            repetidas += 1
        else:
            conflitos.append({"de": c["de"], "atual": atual[0], "origem_atual": atual[1],
                              "proposta": c["para"]})
    ids = {f["id"] for f in banco.fatos()}
    fatos_repetidos = sum(1 for f in p.get("fatos", []) if f.get("id") in ids)
    ids_i = {i["id"] for i in banco.interpretacoes()}
    interp_repetidas = sum(1 for i in p.get("interpretacoes", []) if i.get("id") in ids_i)
    ja = any(x["id"] == p["id"] for x in banco.pacotes())
    return {"id": p["id"], "autor": p.get("autor", {}), "criado_em": p.get("criado_em"),
            "versao_formato": p.get("versao_formato"), "itens": novos,
            "correcoes_repetidas": repetidas, "fatos_repetidos": fatos_repetidos,
            "interpretacoes_repetidas": interp_repetidas,
            "conflitos": conflitos, "ja_importado": ja, **documentos_do_pacote(banco, p)}


def documentos_do_pacote(banco: Banco, p: dict) -> dict:
    """Os poços do pacote e os documentos citados que este projeto ainda não tem (1.3). Só lista: nada é
    marcado para baixar; quem quiser baixa pelo Acervo."""
    sha, cam = banco.documentos_por_fonte()
    pocos, faltam, vistos = set(), [], set()
    itens = [(f["poco"], f.get("fonte") or {}) for f in p.get("fatos", [])]
    itens += [(i["poco"], {"sha256": (i.get("arquivo") or {}).get("sha256"),
                           "caminho_remoto": (i.get("arquivo") or {}).get("caminho_remoto"),
                           "bacia": (i.get("arquivo") or {}).get("bacia")}) for i in p.get("interpretacoes", [])]
    for poco, fo in itens:
        pocos.add(poco)
        chave = fo.get("sha256") or fo.get("caminho_remoto")
        if not chave or chave in vistos:
            continue
        vistos.add(chave)
        if not (sha.get(fo.get("sha256") or "") or cam.get(fo.get("caminho_remoto") or "")):
            faltam.append({"poco": poco, "caminho_remoto": fo.get("caminho_remoto") or "",
                           "bacia": fo.get("bacia") or "",
                           "nome": (fo.get("caminho_remoto") or "").rstrip("/").split("/")[-1]})
    faltam.sort(key=lambda d: (d["poco"], d["nome"]))
    return {"pocos": sorted(pocos), "documentos_faltando": faltam}


def importar(banco: Banco, p: dict, arquivo: str = "") -> dict:
    """Aplica o pacote. Correções em conflito entram mesmo assim, mas com
    precedência menor que as suas (local > pacote > base): nada seu é trocado."""
    pid, autor = p["id"], (p.get("autor") or {}).get("nome", "")
    v = p.get("vocabulario") or {}
    with banco.conexao() as c:
        for w in v.get("palavras", []):
            banco.vocab_definir("palavra", w, origem="pacote", pacote=pid, autor=autor, c=c)
        for cr in v.get("correcoes", []):
            banco.vocab_definir("correcao", cr["de"], cr["para"], origem="pacote", pacote=pid,
                                autor=autor, c=c)
        for w in v.get("manter_original", []):
            banco.vocab_definir("ignorar", w, origem="pacote", pacote=pid, autor=autor, c=c)
        existentes = {r[0] for r in c.execute("SELECT id FROM fatos")}
        n_fatos = 0
        for f in p.get("fatos", []):
            if f.get("id") in existentes:
                continue
            fonte = f.get("fonte") or {}
            banco.salvar_fato({**{k: f.get(k) for k in ("id", "tipo", "nome", "valor", "unidade",
                                                        "prof_topo", "prof_base", "observacao",
                                                        "criado_em")},
                               "poco_id": f["poco"], "fonte_sha256": fonte.get("sha256"),
                               "fonte_caminho": fonte.get("caminho_remoto"),
                               "fonte_bacia": fonte.get("bacia"), "pagina": fonte.get("pagina"),
                               "caixa": fonte.get("caixa"), "autor": autor,
                               "origem": "pacote", "pacote": pid}, c)
            n_fatos += 1
        for a in p.get("apelidos", []):
            c.execute("INSERT OR IGNORE INTO apelidos VALUES (?, ?, 'pacote', ?)",
                      (normalizar(a["apelido"]), a["poco"], pid))
        ja = {r[0] for r in c.execute("SELECT id FROM interpretacoes")}
        n_interp = 0
        for i in p.get("interpretacoes", []):
            if i.get("id") in ja:
                continue
            banco.salvar_interpretacao(mbib.de_pacote(i, autor, "pacote", pid), c)
            n_interp += 1
        resumo = {**contar_itens(p), "fatos_novos": n_fatos, "interpretacoes_novas": n_interp}
        banco.registrar_pacote(pid, "importado", autor=autor, arquivo=arquivo,
                               criado_em=p.get("criado_em", ""), resumo=resumo, c=c)
    return resumo


# ===================================================================== base
def aplicar_base(banco: Banco, caminho_sqlite: str) -> dict:
    """Substitui tudo o que veio da base anterior pela base compilada."""
    if os.path.getsize(caminho_sqlite) > BASE_MAX_BYTES:
        raise ErroComunidade("O arquivo passa do tamanho de uma base comunitária.")
    try:
        b = sqlite3.connect(f"file:{caminho_sqlite}?mode=ro", uri=True)
        b.row_factory = sqlite3.Row
        b.execute("PRAGMA trusted_schema = OFF")        # nada no esquema do arquivo roda função
        # 1.6.1: só as tabelas esperadas, sem gatilhos nem visões, e o arquivo íntegro
        objetos = {(r["type"], r["name"]) for r in b.execute("SELECT type, name FROM sqlite_master")}
        if any(t in ("trigger", "view") for t, _ in objetos):
            raise ErroComunidade("A base tem gatilhos ou visões: não é uma base compilada pelo repositório Comunidade.")
        if not TABELAS_BASE <= {n for t, n in objetos if t == "table"}:
            raise ErroComunidade("O arquivo não é uma base compilada do repositório Comunidade.")
        if b.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ErroComunidade("A base comunitária está corrompida. Baixe de novo.")
        meta = {r["chave"]: r["valor"] for r in b.execute("SELECT chave, valor FROM meta")}
        if meta.get("formato") != "siapp-dados-base":
            raise ErroComunidade("O arquivo não é uma base compilada do repositório Comunidade.")
        if int(meta.get("versao_formato_base", "0")) > 1:
            raise ErroComunidade("Esta base é de uma versão mais nova. Atualize o SIAPP.")
        vocab = [dict(r) for r in b.execute("SELECT * FROM vocab")]
        fatos = [dict(r) for r in b.execute("SELECT * FROM fatos")]
        apelidos = [dict(r) for r in b.execute("SELECT * FROM apelidos")]
        ids_contrib = [r[0] for r in b.execute("SELECT id FROM contribuicoes")]
        n_contrib = len(ids_contrib)
        tabelas = {r[0] for r in b.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        interp = ([dict(r) for r in b.execute("SELECT * FROM interpretacoes")]
                  if "interpretacoes" in tabelas else [])     # bases compiladas antes da v3 não têm
        b.close()
    except sqlite3.DatabaseError as e:
        raise ErroComunidade(f"Base comunitária ilegível: {e}") from e
    # cada linha passa pelas mesmas regras de um pacote; a que não passa fica de fora (e é contada)
    recusados = 0
    vocab_ok = []
    for r in vocab:
        if r.get("tipo") == "correcao":
            ok = not erros_correcao({"de": r.get("de"), "para": r.get("para")})
        else:
            ok = _texto_ok(r.get("de"), PALAVRA_MAX, vazio=False)
        if ok:
            vocab_ok.append(r)
        recusados += not ok
    fatos_ok = []
    for f in fatos:
        ok = isinstance(f, dict) and not erros_fato({k: f.get(k) for k in (
            "id", "tipo", "poco", "nome", "valor", "unidade", "observacao", "prof_topo", "prof_base")})
        try:
            if ok and f.get("caixa"):
                cx = json.loads(f["caixa"])
                ok = isinstance(cx, list) and len(cx) == 4 and all(isinstance(x, (int, float)) for x in cx)
        except (TypeError, ValueError):
            ok = False
        if ok:
            fatos_ok.append(f)
        recusados += not ok
    apelidos_ok = [a for a in apelidos if _texto_ok(a.get("apelido"), PALAVRA_MAX, False)
                   and _texto_ok(a.get("poco"), PALAVRA_MAX, False)]
    recusados += len(apelidos) - len(apelidos_ok)
    vocab, fatos, apelidos = vocab_ok, fatos_ok, apelidos_ok
    versao = meta.get("versao_base") or meta.get("gerado_em", "?")
    pid = f"base:{versao}"
    tipos = {"palavra": "palavra", "correcao": "correcao", "manter_original": "ignorar"}
    with banco.conexao() as c:
        for t in ("vocab", "fatos", "apelidos", "interpretacoes"):
            c.execute(f"DELETE FROM {t} WHERE origem = 'base'")
        # um item da base nunca toma o lugar de um seu ou de um pacote que você importou (mesmo id)
        ids_fatos = {r[0] for r in c.execute("SELECT id FROM fatos")}
        ids_interp = {r[0] for r in c.execute("SELECT id FROM interpretacoes")}
        fatos = [f for f in fatos if f["id"] not in ids_fatos]
        c.execute("DELETE FROM pacotes WHERE tipo = 'base'")
        for r in vocab:
            if r["tipo"] in tipos:
                banco.vocab_definir(tipos[r["tipo"]], r["de"], r.get("para"), origem="base",
                                    pacote=pid, autor=r.get("autor"), c=c)
        for f in fatos:
            banco.salvar_fato({"id": f["id"], "poco_id": f["poco"], "tipo": f["tipo"],
                               "nome": f.get("nome"), "valor": f.get("valor"),
                               "unidade": f.get("unidade"), "prof_topo": f.get("prof_topo"),
                               "prof_base": f.get("prof_base"), "observacao": f.get("observacao"),
                               "criado_em": f.get("criado_em"), "fonte_sha256": f.get("fonte_sha256"),
                               "fonte_caminho": f.get("fonte_caminho"),
                               "fonte_bacia": f.get("fonte_bacia"), "pagina": f.get("pagina"),
                               "caixa": json.loads(f["caixa"]) if f.get("caixa") else None,
                               "autor": f.get("autor"), "origem": "base", "pacote": pid}, c)
        for a in apelidos:
            c.execute("INSERT OR IGNORE INTO apelidos VALUES (?, ?, 'base', ?)",
                      (normalizar(a["apelido"]), a["poco"], pid))
        n_interp = 0
        for r in interp:
            try:
                item = json.loads(r["dados"])
            except (TypeError, json.JSONDecodeError):
                continue
            if mbib.validar(item) or item.get("id") in ids_interp:
                continue
            banco.salvar_interpretacao(mbib.de_pacote(item, r.get("autor") or "", "base", pid), c)
            n_interp += 1
        resumo = {"versao": versao, "contribuicoes": n_contrib, "vocabulario": len(vocab),
                  "fatos": len(fatos), "apelidos": len(apelidos), "interpretacoes": n_interp,
                  "recusados": recusados}
        banco.registrar_pacote(pid, "base", arquivo=os.path.basename(caminho_sqlite),
                               criado_em=meta.get("gerado_em", ""), resumo=resumo, c=c)
        banco.definir_meta("base_contribuicoes", json.dumps(ids_contrib), c)   # para saber o que é novo (1.3)
    return resumo


def _ler_limitado(resposta, limite: int) -> bytes:
    partes, n = [], 0
    for bloco in resposta.iter_content(64 * 1024):
        n += len(bloco)
        if n > limite:
            raise ErroComunidade("Resposta grande demais.")
        partes.append(bloco)
    return b"".join(partes)


def consultar_base(url: str = URL_ULTIMA_BASE, timeout: float = 10) -> dict | None:
    """A última versão publicada da base, sem baixá-la: etiqueta, data e o resumo.json (pequeno), se houver.
    None quando ainda não há nenhuma publicada."""
    try:
        r = requests.get(url, timeout=timeout, headers={"Accept": "application/vnd.github+json"})
    except requests.exceptions.RequestException as e:
        raise ErroComunidade(f"Sem conexão com o GitHub ({type(e).__name__}).") from e
    if r.status_code == 404:
        return None
    if r.status_code != 200:
        raise ErroComunidade(f"O GitHub respondeu HTTP {r.status_code}.")
    rel = r.json()
    info = {"versao": rel.get("tag_name") or "", "publicada_em": rel.get("published_at") or "", "resumo": None}
    asset = next((a for a in rel.get("assets", []) if a.get("name") == NOME_RESUMO_BASE), None)
    if asset and seguranca.url_permitida(asset.get("browser_download_url"), (PREFIXO_DOWNLOAD,)):
        try:
            with requests.get(asset["browser_download_url"], stream=True, timeout=timeout) as d:
                if d.status_code == 200:
                    dados = _ler_limitado(d, RESUMO_MAX_BYTES)
                    resumo = json.loads(dados.decode("utf-8"))
                    if isinstance(resumo, dict) and resumo.get("formato") == "siapp-dados-resumo":
                        info["resumo"] = resumo
        except (requests.exceptions.RequestException, ValueError, ErroComunidade):
            pass                       # sem o resumo, avisa só que há versão nova
    return info


def novidades(banco: Banco, info: dict | None) -> dict:
    """Compara a última base publicada com a que este projeto aplicou: há versão nova? o que entrou?"""
    bases = banco.pacotes("base")
    local = bases[0]["id"].split(":", 1)[1] if bases else None
    if not info:
        return {"publicada": False, "local": local, "ha_novidade": False}
    nova = bool(info["versao"]) and info["versao"] != local
    r = {"publicada": True, "local": local, "versao": info["versao"], "publicada_em": info["publicada_em"],
         "ha_novidade": nova, "pacotes_novos": [], "contagens": None}
    resumo = info.get("resumo")
    if resumo:
        r["contagens"] = resumo.get("contagens")
        try:
            ja = set(json.loads(banco.meta("base_contribuicoes") or "[]")) if local else set()
        except ValueError:
            ja = set()
        if nova:
            r["pacotes_novos"] = [{k: x.get(k) for k in ("autor", "instituicao", "criado_em", "correcoes",
                                                        "palavras", "fatos", "interpretacoes", "pocos")}
                                  for x in resumo.get("pacotes", []) if x.get("id") not in ja]
    return r


def baixar_base(destino: str, url: str = URL_ULTIMA_BASE, timeout: float = 30) -> dict:
    """Baixa a base mais recente das Releases do repositório Comunidade."""
    try:
        r = requests.get(url, timeout=timeout, headers={"Accept": "application/vnd.github+json"})
    except requests.exceptions.RequestException as e:
        raise ErroComunidade(f"Sem conexão com o GitHub ({type(e).__name__}).") from e
    if r.status_code == 404:
        raise ErroComunidade("A base comunitária ainda não foi publicada no repositório Comunidade. "
                             "Use \"Importar base de arquivo\".")
    if r.status_code != 200:
        raise ErroComunidade(f"O GitHub respondeu HTTP {r.status_code}.")
    rel = r.json()
    asset = next((a for a in rel.get("assets", []) if a.get("name") == NOME_ARQUIVO_BASE), None)
    if asset is None:
        raise ErroComunidade(f"A versão {rel.get('tag_name')} não traz {NOME_ARQUIVO_BASE}.")
    # 1.6.1: só do repositório Comunidade, com tamanho e SHA-256 conferidos com o que o GitHub publica
    if not seguranca.url_permitida(asset.get("browser_download_url"), (PREFIXO_DOWNLOAD,)):
        raise ErroComunidade("O endereço da base não é do repositório Comunidade. Nada foi baixado.")
    digest = str(asset.get("digest") or "")
    sha = digest.split(":", 1)[1].lower() if digest.startswith("sha256:") else ""
    if not sha:
        raise ErroComunidade("O GitHub não informou a assinatura (SHA-256) da base. Tente de novo mais tarde.")
    if int(asset.get("size") or 0) > BASE_MAX_BYTES:
        raise ErroComunidade("A base anunciada é grande demais.")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    h = hashlib.sha256()
    try:
        with requests.get(asset["browser_download_url"], stream=True, timeout=(30, 120)) as d:
            d.raise_for_status()
            feito = 0
            with open(destino + ".part", "wb") as f:
                for bloco in d.iter_content(256 * 1024):
                    feito += len(bloco)
                    if feito > BASE_MAX_BYTES:
                        raise ErroComunidade("O download da base passou do tamanho esperado e foi interrompido.")
                    h.update(bloco)
                    f.write(bloco)
    except requests.exceptions.RequestException as e:
        raise ErroComunidade(f"Falha ao baixar a base ({type(e).__name__}).") from e
    if h.hexdigest() != sha:
        os.remove(destino + ".part")
        raise ErroComunidade("A base baixada não confere com a publicada no GitHub (SHA-256). Nada foi aplicado.")
    os.replace(destino + ".part", destino)
    return {"versao": rel.get("tag_name"), "publicada_em": rel.get("published_at")}
