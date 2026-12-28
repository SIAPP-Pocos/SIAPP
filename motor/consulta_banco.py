"""Consulta do banco do projeto: o que o projeto.sqlite guarda, em números e tabela por tabela.

Três partes, todas só de leitura (a conexão é aberta em modo de leitura: nenhuma escrita passa por aqui):

- `resumo`: indicadores do tamanho do projeto, quanto veio da comunidade, como cresceu mês a mês e quantos registros
  há em cada tabela;
- `linhas` e `linha`: as linhas de uma tabela, com busca, ordem e página, e um registro inteiro;
- `exportar`: a tabela (com a mesma busca) em CSV para o Excel.

A tela só escolhe tabelas e colunas deste catálogo: nome de tabela ou coluna nunca entra no SQL direto do pedido.
"""

from __future__ import annotations

import csv
import math
import os
import re
import unicodedata
from collections import Counter
from datetime import date, timedelta

from .banco import Banco

POR_PAGINA = 50
TEXTO_NA_LISTA = 160            # texto longo é cortado na lista; o registro inteiro mostra mais
TEXTO_NO_REGISTRO = 20_000
MESES = 24
DIAS = 45

# Como mostrar cada coluna: texto, num (medida), int, bytes, data, simnao ou poco (abre a ficha).
# Só as colunas da lista aparecem na tabela; o registro inteiro mostra todas.
GRUPOS = ("Poços", "Arquivos e leituras", "Dados de poço", "Seu trabalho e a comunidade", "Portal REATE", "Produção",
          "Controle do SIAPP")


def _t(grupo, nome, explicacao, colunas, ordem=None):
    return {"grupo": grupo, "nome": nome, "explicacao": explicacao, "colunas": colunas, "ordem": ordem}


_VOLUMES = [("oleo_m3", "Óleo (m³)", "num"), ("gas_assoc_mil_m3", "Gás associado (mil m³)", "num"),
            ("gas_nassoc_mil_m3", "Gás não associado (mil m³)", "num"), ("agua_m3", "Água (m³)", "num")]

TABELAS: dict[str, dict] = {
    "pocos": _t("Poços", "Cadastro de poços da ANP", "Uma linha por poço, da Tabela de Poços da ANP.",
                [("id", "Poço", "poco"), ("bacia", "Bacia", "texto"), ("campo", "Campo", "texto"),
                 ("operador", "Operador", "texto"), ("categoria", "Categoria", "texto"), ("situacao", "Situação", "texto"),
                 ("termino", "Término", "texto"), ("prof_sondador", "Prof. do sondador (m)", "num"),
                 ("lat", "Latitude", "num"), ("lon", "Longitude", "num")], "id"),
    "apelidos": _t("Poços", "Outros nomes dos poços", "Outras grafias que levam ao mesmo poço.",
                   [("chave", "Outro nome", "texto"), ("poco_id", "Poço", "poco"), ("origem", "Origem", "origem")], "chave"),
    "arquivos": _t("Arquivos e leituras", "Arquivos baixados", "Cada arquivo baixado, com a procedência.",
                   [("poco_id", "Poço", "poco"), ("rel", "Arquivo", "arquivo"), ("tipo", "Tipo", "texto"),
                    ("bacia", "Bacia", "texto"), ("bytes", "Tamanho", "bytes"), ("baixado_em", "Baixado em", "data")],
                   "-baixado_em"),
    "leituras": _t("Arquivos e leituras", "Documentos lidos", "Documentos dos quais um leitor do SIAPP tirou dados.",
                   [("poco_id", "Poço", "poco"), ("leitor", "Leitor", "texto"), ("documento", "Documento", "texto"), ("n", "Dados lidos", "int"),
                    ("confere", "É deste poço?", "simnao"), ("erro", "Problema", "texto"), ("rel", "Arquivo", "arquivo"),
                    ("lido_em", "Lido em", "data")], "-lido_em"),
    "agp": _t("Arquivos e leituras", "AGP lidos", "Arquivos de dados gerais de poços (AGP) da ANP já lidos.",
              [("poco_id", "Poço", "poco"), ("bacia", "Bacia", "texto"), ("confere", "É deste poço?", "simnao"),
               ("tamanho", "Tamanho", "bytes"), ("erro", "Problema", "texto"), ("lido_em", "Lido em", "data")], "poco_id"),
    "esquemas": _t("Arquivos e leituras", "Esquemas de ferramentas", "Desenhos das ferramentas de perfilagem já lidos.",
                   [("poco_id", "Poço", "poco"), ("nome", "Nome", "texto"), ("tipo", "Tipo da corrida", "texto"),
                    ("metodo", "Lido por", "texto"), ("erro", "Problema", "texto"), ("lido_em", "Lido em", "data")],
                   "poco_id"),
    "perfis": _t("Arquivos e leituras", "Arquivos de perfil lidos", "Cada DLIS, LIS ou LAS aberto, com o intervalo.",
                 [("poco_id", "Poço", "poco"), ("rel", "Arquivo", "arquivo"), ("formato", "Formato", "texto"),
                  ("n_curvas", "Curvas", "int"), ("topo_m", "Topo (m)", "num"), ("base_m", "Base (m)", "num"),
                  ("erro", "Problema", "texto"), ("inventariado_em", "Lido em", "data")], "poco_id"),
    "curvas": _t("Dados de poço", "Curvas de perfil", "Cada curva dos arquivos de perfil, com família e intervalo.",
                 [("mnemonico", "Curva", "texto"), ("familia", "Família", "texto"), ("unidade", "Unidade", "texto"),
                  ("descricao", "Descrição", "texto"), ("topo_m", "Topo (m)", "num"), ("base_m", "Base (m)", "num"),
                  ("n_validas", "Amostras válidas", "int"), ("rel", "Arquivo", "arquivo")], "rel"),
    "agp_unidades": _t("Dados de poço", "Topos do AGP", "Topo e base de cada unidade, do AGP da ANP: formações, idades, "
                       "marcos e discordâncias.",
                       [("poco_id", "Poço", "poco"), ("tip", "Tipo", "tip"), ("sigla", "Sigla", "texto"),
                        ("nome", "Unidade", "texto"),
                        ("topo", "Topo (m)", "num"), ("base", "Base (m)", "num"), ("ql", "Qualidade", "texto"),
                        ("fonte", "Fonte", "texto")], "poco_id"),
    "dados_poco": _t("Dados de poço", "Dados lidos dos documentos", "Testes, revestimentos, plugs, pressões e outros "
                     "dados que o SIAPP leu sozinho. O tipo diz o que é cada linha.",
                     [("poco_id", "Poço", "poco"), ("tipo", "Tipo", "texto"), ("nome", "Nome", "texto"),
                      ("prof_topo", "Topo (m)", "num"), ("prof_base", "Base (m)", "num"), ("valor", "Valor", "num"),
                      ("unidade", "Unidade", "texto"), ("texto", "Texto", "texto"), ("rel", "Arquivo", "arquivo")],
                     "poco_id"),
    "geoquimica_bacia": _t("Dados de poço", "Geoquímica de rocha da bacia", "COT e pirólise de cada amostra, das planilhas da bacia "
                           "no REATE, como vieram.",
                           [("poco_id", "Poço", "poco"), ("bacia", "Bacia", "texto"), ("tipo", "Tipo da amostra", "texto"),
                            ("topo", "Topo (m)", "num"), ("base", "Base (m)", "num"), ("cot", "COT (%)", "num"), ("s1", "S1", "num"),
                            ("s2", "S2", "num"), ("s3", "S3", "num"), ("tmax", "Tmax (°C)", "num"), ("ih", "IH", "num"),
                            ("io", "IO", "num"), ("arquivo", "Planilha", "texto")], "poco_id"),
    "direcionais": _t("Dados de poço", "Trajetórias dos poços", "Dados direcionais lidos, para a Modelagem.",
                      [("poco_id", "Poço", "poco"), ("nome", "Nome", "texto"), ("bacia", "Bacia", "texto"),
                       ("tamanho", "Tamanho", "bytes"), ("erro", "Problema", "texto"), ("lido_em", "Lido em", "data")],
                      "poco_id"),
    "fatos": _t("Seu trabalho e a comunidade", "Dados transcritos", "Topos, revestimentos, testes e intervalos "
                "transcritos por você ou pela comunidade, com a página de origem.",
                [("poco_id", "Poço", "poco"), ("tipo", "Tipo", "texto"), ("nome", "Nome", "texto"),
                 ("valor", "Valor", "texto"), ("unidade", "Unidade", "texto"), ("prof_topo", "Topo (m)", "num"),
                 ("prof_base", "Base (m)", "num"), ("autor", "Autor", "texto"), ("origem", "Origem", "origem"),
                 ("criado_em", "Criado em", "data")], "-criado_em"),
    "vocab": _t("Seu trabalho e a comunidade", "Vocabulário do OCR", "Correções, palavras ensinadas e exceções.",
                [("tipo", "Tipo", "texto"), ("de", "No texto", "texto"), ("para", "Correção", "texto"),
                 ("autor", "Autor", "texto"), ("origem", "Origem", "origem"), ("criado_em", "Gravado em", "data")],
                "-criado_em"),
    "paginas_revisadas": _t("Seu trabalho e a comunidade", "Páginas revisadas", "Páginas com o texto corrigido à mão.",
                            [("rel", "Arquivo", "arquivo"), ("pagina", "Página", "int"), ("texto", "Texto", "texto"),
                             ("autor", "Autor", "texto"), ("criado_em", "Gravada em", "data")], "-criado_em"),
    "ajustes_palavra": _t("Seu trabalho e a comunidade", "Ajustes nas palavras do OCR", "Palavras tiradas ou juntadas "
                          "numa página.",
                          [("rel", "Arquivo", "arquivo"), ("pagina", "Página", "int"), ("acao", "Ajuste", "texto"),
                           ("texto", "Texto", "texto"), ("autor", "Autor", "texto"), ("criado_em", "Feito em", "data")],
                          "-criado_em"),
    "interpretacoes": _t("Seu trabalho e a comunidade", "Interpretações de perfil", "Avaliações da biblioteca da "
                         "comunidade.",
                         [("poco_id", "Poço", "poco"), ("titulo", "Título", "texto"), ("comentario", "Comentário", "texto"),
                          ("autor", "Autor", "texto"), ("origem", "Origem", "origem"), ("criado_em", "Criada em", "data")],
                         "-criado_em"),
    "escolhas": _t("Seu trabalho e a comunidade", "Fontes que você escolheu", "Qual fonte vale quando várias trazem o "
                   "mesmo dado.",
                   [("poco_id", "Poço", "poco"), ("tema", "Assunto", "texto"), ("chave", "Dado", "texto"),
                    ("fonte", "Fonte escolhida", "texto"), ("autor", "Autor", "texto"), ("criado_em", "Escolhida em", "data")],
                   "poco_id"),
    "pacotes": _t("Seu trabalho e a comunidade", "Pacotes e bases", "Contribuições exportadas e importadas e a base "
                  "comunitária em uso.",
                  [("tipo", "Tipo", "texto"), ("autor", "Autor", "texto"), ("arquivo", "Arquivo", "texto"),
                   ("aplicado_em", "Gravado em", "data")], "-aplicado_em"),
    "acervo_pocos": _t("Portal REATE", "Levantamento: poços", "O que cada pasta de poço tem no portal, sem baixar.",
                       [("poco_id", "Poço", "poco"), ("bacia", "Bacia", "texto"), ("categoria", "Categoria", "texto"),
                        ("n_arquivos", "Arquivos", "int"), ("bytes", "Tamanho", "bytes"), ("situacao", "Perfis", "texto"),
                        ("familias", "Famílias de curvas", "texto"), ("listado_em", "Listado em", "data")], "poco_id"),
    "acervo_arquivos": _t("Portal REATE", "Levantamento: arquivos", "Cada arquivo que existe no portal, sem baixar.",
                          [("nome", "Nome", "texto"), ("pasta", "Pasta", "texto"), ("bacia", "Bacia", "texto"),
                           ("tamanho", "Tamanho", "bytes"), ("formato", "Formato pelo conteúdo", "texto"),
                           ("familias", "Famílias de curvas", "texto"), ("poco_caminho", "Pasta do poço", "texto")], None),
    "reate": _t("Portal REATE", "Pastas de poço do catálogo", "As pastas vistas ao conectar cada bacia.",
                [("poco_id", "Poço", "poco"), ("nome_pasta", "Pasta", "texto"), ("bacia", "Bacia", "texto"),
                 ("categoria", "Categoria", "texto"), ("visto_em", "Vista em", "data")], "poco_id"),
    "producao_poco": _t("Produção", "Produção por poço", "Produção mensal da ANP, por poço.",
                        [("poco_id", "Poço", "poco"), ("poco_anp", "Nome na ANP", "texto"), ("campo", "Campo", "texto"),
                         ("periodo", "Mês", "texto"), *_VOLUMES], "-periodo"),
    "producao_zona": _t("Produção", "Produção por zona", "Produção mensal da ANP, por poço e zona.",
                        [("poco_id", "Poço", "poco"), ("zona", "Zona", "texto"), ("campo", "Campo", "texto"),
                         ("periodo", "Mês", "texto"), *_VOLUMES], "-periodo"),
    "campos_anp": _t("Produção", "Campos", "Campos com a ficha da ANP guardada.",
                     [("nome", "Campo", "texto"), ("atualizado_em", "Atualizado em", "data")], "nome"),
    "meta": _t("Controle do SIAPP", "Marcas internas", "Versão do banco e o que o SIAPP já fez uma vez.",
               [("chave", "Marca", "texto"), ("valor", "Valor", "texto")], "chave"),
}

# Tabelas em que cada linha diz de onde veio (você, um pacote ou a base comunitária)
COM_ORIGEM = (("topos", "Topos transcritos", "fatos", "tipo = 'topo_formacao'"),
              ("dados", "Outros dados transcritos", "fatos", "tipo != 'topo_formacao'"),
              ("correcoes", "Correções do OCR", "vocab", "tipo = 'correcao'"),
              ("palavras", "Palavras ensinadas", "vocab", "tipo = 'palavra'"),
              ("interpretacoes", "Interpretações de perfil", "interpretacoes", "1"))

# (chave, nome, tipo, tabela, coluna de data, o que somar, condição, explicação). Só entra o que tem a data em que a coisa
# aconteceu: a correção que vem da base ganha a data em que a base foi aplicada, por isso conta só a sua.
CRESCIMENTO = (
    ("arquivos", "Arquivos baixados", "int", "arquivos", "baixado_em", "1", "1", "Pela data do download."),
    ("bytes", "Tamanho dos arquivos baixados", "bytes", "arquivos", "baixado_em", "COALESCE(bytes, 0)", "1",
     "Pela data do download."),
    ("dados", "Dados transcritos", "int", "fatos", "criado_em", "1", "1",
     "Seus e da comunidade, pela data em que cada pessoa transcreveu."),
    ("correcoes", "Suas correções do OCR", "int", "vocab", "criado_em", "1", "tipo = 'correcao' AND origem = 'local'",
     "Só as suas: as da comunidade chegam sem a data original."),
)


def _num(c, sql: str, args=()) -> int:
    return int(c.execute(sql, args).fetchone()[0] or 0)


# ---------------------------------------------------------------------- resumo
def _indicadores(c, bytes_banco: int, registros: int) -> list[dict]:
    def n(valor, singular, plural):
        return f"{_milhar(valor)} {singular if valor == 1 else plural}"
    arq = c.execute("SELECT count(*), COALESCE(sum(bytes), 0), count(DISTINCT NULLIF(poco_id, '')) FROM arquivos").fetchone()
    pastas = _num(c, """SELECT count(*) FROM (SELECT poco_id FROM reate WHERE poco_id != ''
                        UNION SELECT poco_id FROM acervo_pocos WHERE poco_id != '')""")
    docs = _num(c, "SELECT count(*) FROM arquivos WHERE tipo = 'documento'")
    lidos = _num(c, "SELECT count(*) FROM leituras WHERE n > 0")
    curvas, arqs_perfil = c.execute("SELECT count(*), count(DISTINCT rel) FROM curvas").fetchone()
    topos, pocos_topos = c.execute("""SELECT count(*), count(DISTINCT poco_id) FROM (
        SELECT poco_id FROM agp_unidades WHERE topo IS NOT NULL AND COALESCE(tip, 'L') = 'L'
        UNION ALL SELECT poco_id FROM fatos WHERE tipo = 'topo_formacao')""").fetchone()
    fatos, fatos_com = c.execute("SELECT count(*), COALESCE(sum(origem != 'local'), 0) FROM fatos").fetchone()
    corr, corr_com = c.execute("""SELECT count(*), COALESCE(sum(origem != 'local'), 0) FROM vocab
                                  WHERE tipo = 'correcao'""").fetchone()
    prod, campos = c.execute("SELECT count(DISTINCT NULLIF(poco_id, '')), count(DISTINCT campo) FROM producao_poco").fetchone()
    cadastro = _num(c, "SELECT count(*) FROM pocos")
    return [
        {"chave": "pocos", "nome": "Poços com arquivo baixado", "valor": arq[2], "tipo": "int",
         "detalhe": f"de {n(pastas, 'poço', 'poços')} com pasta no REATE" if pastas else "nenhuma bacia listada ainda",
         "tabela": "arquivos"},
        {"chave": "arquivos", "nome": "Arquivos baixados", "valor": arq[0], "tipo": "int",
         "detalhe": f"{_tamanho(arq[1])} em disco", "tabela": "arquivos"},
        {"chave": "documentos", "nome": "Documentos baixados", "valor": docs, "tipo": "int",
         "detalhe": f"{_milhar(lidos)} com dados lidos automaticamente", "tabela": "leituras"},
        {"chave": "curvas", "nome": "Curvas de perfil", "valor": curvas, "tipo": "int",
         "detalhe": f"em {n(arqs_perfil, 'arquivo', 'arquivos')}", "tabela": "curvas"},
        {"chave": "topos", "nome": "Topos de formação", "valor": topos, "tipo": "int",
         "detalhe": f"em {n(pocos_topos, 'poço', 'poços')} (AGP e transcritos)", "tabela": "agp_unidades"},
        {"chave": "transcritos", "nome": "Dados transcritos", "valor": fatos, "tipo": "int",
         "detalhe": f"{_milhar(fatos_com)} da comunidade", "tabela": "fatos"},
        {"chave": "correcoes", "nome": "Correções do OCR", "valor": corr, "tipo": "int",
         "detalhe": f"{_milhar(corr_com)} da comunidade", "tabela": "vocab"},
        {"chave": "producao", "nome": "Poços com produção", "valor": prod, "tipo": "int",
         "detalhe": f"em {n(campos, 'campo', 'campos')}", "tabela": "producao_poco"},
        {"chave": "cadastro", "nome": "Poços no cadastro da ANP", "valor": cadastro, "tipo": "int",
         "detalhe": "o Brasil inteiro, não só o projeto", "tabela": "pocos"},
        {"chave": "banco", "nome": "Tamanho do banco", "valor": bytes_banco, "tipo": "bytes",
         "detalhe": n(registros, "registro", "registros"), "tabela": None},
    ]


def _origens(c) -> list[dict]:
    saida = []
    for chave, nome, tabela, cond in COM_ORIGEM:
        por = dict(c.execute(f"SELECT origem, count(*) FROM {tabela} WHERE {cond} GROUP BY origem").fetchall())
        d = {o: int(por.get(o, 0)) for o in ("local", "pacote", "base")}
        saida.append({"chave": chave, "nome": nome, **d, "total": sum(d.values())})
    return saida


def _meses_entre(de: str, ate: str) -> list[str]:
    a, m = int(de[:4]), int(de[5:7])
    saida = []
    while f"{a:04d}-{m:02d}" <= ate:
        saida.append(f"{a:04d}-{m:02d}")
        a, m = (a + 1, 1) if m == 12 else (a, m + 1)
    return saida


def _dias_entre(de: str, ate: str) -> list[str]:
    d, fim = date.fromisoformat(de), date.fromisoformat(ate)
    return [(d + timedelta(days=i)).isoformat() for i in range((fim - d).days + 1)]


def _crescimento(c) -> list[dict]:
    """O total acumulado em cada período e quanto entrou nele, do primeiro ao último com novidade: por dia enquanto
    a história cabe em DIAS dias (projeto novo), depois por mês (os últimos MESES)."""
    saida = []
    for chave, nome, tipo, tabela, data, soma, cond, explicacao in CRESCIMENTO:
        por_dia = {}
        for dia, n in c.execute(f"""SELECT substr({data}, 1, 10), sum({soma}) FROM {tabela}
                                    WHERE {cond} AND {data} IS NOT NULL GROUP BY 1"""):
            try:
                por_dia[date.fromisoformat(dia).isoformat()] = int(n or 0)
            except ValueError:            # data ilegível (pode vir de um pacote): fica fora do gráfico
                continue
        periodos, por = [], por_dia
        if por_dia:
            de, ate = min(por_dia), max(por_dia)
            if (date.fromisoformat(ate) - date.fromisoformat(de)).days < DIAS:
                periodos = _dias_entre(de, ate)
            else:
                por = Counter()
                for dia, n in por_dia.items():
                    por[dia[:7]] += n
                periodos = _meses_entre(de[:7], ate[:7])
        total, pontos = 0, []
        for p in periodos:
            total += por.get(p, 0)
            pontos.append({"periodo": p, "novos": por.get(p, 0), "total": total})
        saida.append({"chave": chave, "nome": nome, "tipo": tipo, "explicacao": explicacao,
                      "por": "dia" if periodos and len(periodos[0]) == 10 else "mes",
                      "pontos": pontos if por is por_dia else pontos[-MESES:]})
    return saida


def _tamanho_do_banco(caminho: str) -> int:
    total = 0
    for sufixo in ("", "-wal"):
        try:
            total += os.path.getsize(caminho + sufixo)
        except OSError:
            pass
    return total


def resumo(banco: Banco) -> dict:
    with banco.leitura() as c:
        existentes = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        tabelas = [{"chave": k, "nome": t["nome"], "grupo": t["grupo"], "explicacao": t["explicacao"],
                    "registros": _num(c, f"SELECT count(*) FROM {k}")}
                   for k, t in TABELAS.items() if k in existentes]
        bytes_banco = _tamanho_do_banco(banco.caminho)
        base = c.execute("SELECT id, aplicado_em FROM pacotes WHERE tipo = 'base' ORDER BY aplicado_em DESC").fetchone()
        return {"indicadores": _indicadores(c, bytes_banco, sum(t["registros"] for t in tabelas)),
                "origens": _origens(c), "crescimento": _crescimento(c), "grupos": list(GRUPOS), "tabelas": tabelas,
                "base": {"versao": str(base["id"]).removeprefix("base:"), "aplicada_em": base["aplicado_em"]}
                if base else None}


# ---------------------------------------------------------------------- linhas
def _simples(v) -> str:
    """Sem acento e em minúsculas, para a busca."""
    t = str(v if v is not None else "")
    if t.isascii():                       # o caso comum, bem mais rápido em tabelas de centenas de milhares de linhas
        return t.lower()
    t = unicodedata.normalize("NFD", t)
    return "".join(ch for ch in t if not unicodedata.combining(ch)).lower()


def _tabela(chave: str) -> dict:
    if chave not in TABELAS:
        raise ValueError("Essa tabela não existe no banco do projeto.")
    return TABELAS[chave]


def _filtro(c, chave: str, busca: str, poco_id: str | None) -> tuple[str, list]:
    """Todas as palavras da busca em qualquer coluna de texto da lista (sem ligar para acento e maiúscula), ou o poço
    escrito em qualquer grafia (`poco_id`, já resolvido)."""
    palavras = _simples(busca).split()
    if not palavras:
        return "", []
    cols = [col for col, _, tipo in _tabela(chave)["colunas"] if tipo not in ("num", "int", "bytes", "simnao")]

    def acha(*valores) -> bool:
        texto = _simples(" ".join(str(x) for x in valores if x is not None))
        return all(p in texto for p in palavras)
    c.create_function("siapp_acha", -1, acha, deterministic=True)
    cond = f"siapp_acha({', '.join(cols)})"
    args: list = []
    col_poco = next((col for col, _, tipo in _tabela(chave)["colunas"] if tipo == "poco"), None)
    if col_poco and poco_id:
        cond = f"({cond}) OR {col_poco} = ?"
        args.append(poco_id)
    return f"WHERE {cond}", args


def _ordem(chave: str, ordem: str | None) -> tuple[str, str]:
    """(ORDER BY, ordem usada). `ordem`: nome da coluna, com "-" na frente para a ordem inversa."""
    t = _tabela(chave)
    validas = {col for col, _, _ in t["colunas"]}
    pedido = ordem if isinstance(ordem, str) and ordem.lstrip("-") in validas and not ordem.startswith("--") else t["ordem"]
    if not pedido:
        return "ORDER BY rowid", ""
    col = pedido.lstrip("-")
    # vazios sempre no fim; rowid desempata, para a página seguinte não repetir linhas
    return f"ORDER BY {col} IS NULL OR {col} = '', {col}{' DESC' if pedido.startswith('-') else ''}, rowid", pedido


def _curto(v):
    if isinstance(v, bytes):
        return f"({len(v)} bytes)"
    if isinstance(v, float) and not math.isfinite(v):
        return None
    if isinstance(v, str) and len(v) > TEXTO_NA_LISTA:
        return v[:TEXTO_NA_LISTA] + "…"
    return v


def linhas(banco: Banco, chave: str, busca: str = "", ordem: str | None = None, pagina: int = 1,
           poco_id: str | None = None) -> dict:
    t = _tabela(chave)
    cols = [col for col, _, _ in t["colunas"]]
    with banco.leitura() as c:
        onde, args = _filtro(c, chave, busca, poco_id)
        por, usada = _ordem(chave, ordem)
        if onde:                          # a busca passa pela tabela inteira: uma vez só, para contar e para a página
            ids = [r[0] for r in c.execute(f"SELECT rowid FROM {chave} {onde} {por}", args)]
            total = len(ids)
        else:
            total = _num(c, f"SELECT count(*) FROM {chave}")
        paginas = max(1, math.ceil(total / POR_PAGINA))
        pagina = min(max(1, int(pagina)), paginas)
        inicio = (pagina - 1) * POR_PAGINA
        sql = f"SELECT rowid, {', '.join(cols)} FROM {chave}"
        if onde:
            da_pagina = ids[inicio:inicio + POR_PAGINA]
            rs = c.execute(f"{sql} WHERE rowid IN ({', '.join('?' * len(da_pagina))}) {por}", da_pagina)
        else:
            rs = c.execute(f"{sql} {por} LIMIT ? OFFSET ?", (POR_PAGINA, inicio))
        dados = [{"id": r[0], "valores": [_curto(v) for v in tuple(r)[1:]]} for r in rs]
    return {"tabela": chave, "nome": t["nome"], "explicacao": t["explicacao"], "ordem": usada,
            "colunas": [{"chave": a, "nome": b, "tipo": k} for a, b, k in t["colunas"]],
            "linhas": dados, "total": total, "pagina": pagina, "paginas": paginas, "por_pagina": POR_PAGINA}


def linha(banco: Banco, chave: str, id_: int) -> dict:
    """Um registro inteiro: todas as colunas do banco, com o nome delas."""
    t = _tabela(chave)
    nomes = {col: (nome, tipo) for col, nome, tipo in t["colunas"]}
    with banco.leitura() as c:
        r = c.execute(f"SELECT * FROM {chave} WHERE rowid = ?", (int(id_),)).fetchone()
    if r is None:
        raise ValueError("Esse registro não está mais no banco. Atualize a tela.")
    campos = []
    for col in r.keys():
        v = r[col]
        cortado = isinstance(v, str) and len(v) > TEXTO_NO_REGISTRO
        nome, tipo = nomes.get(col, ("", "texto"))
        campos.append({"coluna": col, "nome": nome, "tipo": tipo, "cortado": cortado,
                       "valor": v[:TEXTO_NO_REGISTRO] if cortado else v if isinstance(v, str) else _curto(v)})
    return {"tabela": chave, "nome": t["nome"], "campos": campos}


# ---------------------------------------------------------------------- CSV
def _celula(v):
    if v is None:
        return ""
    if isinstance(v, float):
        return str(v).replace(".", ",") if math.isfinite(v) else ""
    if isinstance(v, bytes):
        return _curto(v)
    # texto que o Excel leria como fórmula (pode vir de um pacote de outra pessoa) entra como texto
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r") and not re.fullmatch(r"[+-]?\d+([.,]\d+)?", v):
        return "'" + v
    return v


def exportar(banco: Banco, chave: str, destino: str, busca: str = "", ordem: str | None = None,
             poco_id: str | None = None) -> int:
    """A tabela inteira (todas as colunas; com a busca, só o que ela acha) em CSV. Devolve quantas linhas."""
    _tabela(chave)
    n = 0
    with banco.leitura() as c, open(destino, "w", encoding="utf-8-sig", newline="") as f:
        onde, args = _filtro(c, chave, busca, poco_id)
        q = c.execute(f"SELECT * FROM {chave} {onde} {_ordem(chave, ordem)[0]}", args)
        w = csv.writer(f, delimiter=";")
        w.writerow([d[0] for d in q.description])
        for r in q:
            w.writerow([_celula(v) for v in r])
            n += 1
    return n


def _milhar(v: int) -> str:
    return f"{v:,}".replace(",", ".")


def _tamanho(v: float) -> str:
    for un in ("B", "KB", "MB", "GB"):
        if v < 1024 or un == "GB":
            return f"{v:.0f} {un}" if un == "B" or v >= 10 else f"{v:.1f} {un}".replace(".", ",")
        v /= 1024
    return ""
