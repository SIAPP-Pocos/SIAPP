"""
Poços: identificador canônico e cadastro oficial da ANP.

O MESMO poço aparece com grafias diferentes:
    7-GMR-13-RN        pasta no REATE e nome ANP (Resolução ANP nº 699/2017)
    7GMR_0013__RN      nome de arquivo da geração antiga
    7GMR13RN           nome no cadastro do operador
Sem um identificador único, nenhum dado se cruza. `canonico()` reduz todas
essas formas ao nome ANP: <tipo>-<sigla>-<número><sufixo>-<UF>.

Cadastro: a "Tabela de Poços" dos dados abertos da ANP (CSV com ";", ~30 mil
poços, atualização mensal) traz coordenadas, bacia, campo, operador,
profundidade, situação e o número de CADASTRO — o mesmo número que os
arquivos DLIS gravam como "well id".
"""

from __future__ import annotations

import csv
import io
import json
import os
import re

import requests

from .banco import Banco, agora
from .texto import sem_acento as _sem_acento

URLS_CADASTRO = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/"
    "arquivos-acervo-de-dados-tecnicos/tabela-pocos.csv",
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/"
    "arquivos-acervo-de-dados-tecnicos/tabela-pocos.csv/@@download/file",
)
PAGINA_CADASTRO = ("https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/"
                   "acervo-de-dados-tecnicos")

# Siglas de estado usadas no nome ANP; com "S" no fim, poço no mar (RJS, SES…).
_UF = {"AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
       "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO"}
_UF_MAR = {uf + "S" for uf in _UF}
_RE_NOME = re.compile(r"^(\d{1,2})([A-Z]{1,7})0*(\d{1,5})([A-Z]{2,6})$")


class ErroCadastro(ValueError):
    """Falha ao obter ou ler o cadastro da ANP, com mensagem para o usuário."""


def canonico(nome: str) -> str | None:
    """Nome ANP do poço, ou None se o texto não tem cara de nome de poço.

    >>> canonico("7GMR_0013__RN")
    '7-GMR-13-RN'
    >>> canonico("7GVR26DMA")
    '7-GVR-26D-MA'
    """
    if not nome:
        return None
    s = re.sub(r"[^A-Z0-9]", "", _sem_acento(str(nome)).upper())
    m = _RE_NOME.match(s)
    if not m:
        return None
    tipo, sigla, numero, resto = m.groups()
    # o final é <sufixo opcional><UF>: tenta UF de mar (3 letras) e depois a comum (2)
    for n in (3, 2):
        uf, sufixo = resto[-n:], resto[:-n]
        if (uf in _UF_MAR if n == 3 else uf in _UF) and len(sufixo) <= 3:
            return f"{int(tipo)}-{sigla}-{int(numero)}{sufixo}-{uf}"
    return None


def chave(nome: str) -> str:
    """Chave de busca: o nome canônico, ou o texto em maiúsculas só com letras e
    números (para nomes fora do padrão, como os de poços muito antigos)."""
    return canonico(nome) or re.sub(r"[^A-Z0-9]", "", _sem_acento(str(nome or "")).upper())


# ================================================================ cadastro
def _texto(v) -> str:
    return " ".join(str(v or "").split())


def _numero(v) -> float | None:
    t = _texto(v)
    if not t:
        return None
    if "," in t and "." in t:          # 1.234,5
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def _data(v) -> str | None:
    """'24/04/2017 00:00' → '2017-04-24'."""
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", _texto(v))
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None


def _decodificar(dados: bytes) -> str:
    for cod in ("utf-8-sig", "cp1252"):
        try:
            return dados.decode(cod)
        except UnicodeDecodeError:
            continue
    return dados.decode("latin-1")


# Colunas da Tabela de Poços (metadados ANP) → colunas da tabela pocos.
_CAMPOS = {
    "nome_anp": ("POCO", _texto), "cadastro": ("CADASTRO", _texto),
    "operador": ("OPERADOR", _texto), "estado": ("ESTADO", _texto),
    "bacia": ("BACIA", _texto), "bloco": ("BLOCO", _texto), "campo": ("CAMPO", _texto),
    "terra_mar": ("TERRA_MAR", _texto), "tipo": ("TIPO", lambda v: int(_numero(v) or 0) or None),
    "categoria": ("CATEGORIA", _texto), "reclassificacao": ("RECLASSIFICACAO", _texto),
    "situacao": ("SITUACAO", _texto), "inicio": ("INICIO", _data),
    "termino": ("TERMINO", _data), "conclusao": ("CONCLUSAO", _data),
    "titularidade": ("TITULARIDADE", _texto),
    "lat": ("LATITUDE_BASE_DD", _numero), "lon": ("LONGITUDE_BASE_DD", _numero),
    "datum": ("DATUM_HORIZONTAL", _texto), "direcao": ("DIRECAO", _texto),
    "prof_vertical": ("PROFUNDIDADE_VERTICAL_M", _numero),
    "prof_sondador": ("PROFUNDIDADE_SONDADOR_M", _numero),
    "prof_medida": ("PROFUNDIDADE_MEDIDA_M", _numero),
    "mesa_rotativa": ("MESA_ROTATIVA", _numero),
    "cota_altimetrica": ("COTA_ALTIMETRICA_M", _numero),
    "lamina_agua": ("LAMINA_D_AGUA_M", _numero),
    "formacao_final": ("GEOLOGIA_FORMACAO_FINAL", _texto),
}
_USADAS = {c for c, _ in _CAMPOS.values()}
COLUNAS_POCOS = ("id", *_CAMPOS, "dados_anp", "fonte", "atualizado_em")


def ler_cadastro(conteudo: bytes) -> list[dict]:
    """Linhas da Tabela de Poços, já convertidas (datas ISO, números com ponto)."""
    texto = _decodificar(conteudo)
    primeira = texto.split("\n", 1)[0]
    leitor = csv.DictReader(io.StringIO(texto), delimiter=";" if ";" in primeira else ",")
    cab = [c.strip().upper() for c in (leitor.fieldnames or [])]
    if "POCO" not in cab or "LATITUDE_BASE_DD" not in cab:
        raise ErroCadastro("O arquivo não parece a Tabela de Poços da ANP "
                           "(faltam as colunas POCO e LATITUDE_BASE_DD).")
    leitor.fieldnames = cab
    saida = []
    for linha in leitor:
        nome = _texto(linha.get("POCO"))
        if not nome:
            continue
        p = {campo: conv(linha.get(col)) for campo, (col, conv) in _CAMPOS.items()}
        p = {k: (v if v != "" else None) for k, v in p.items()}
        if p["lat"] is not None and not (-35 <= p["lat"] <= 6):
            p["lat"] = None                     # fora do Brasil: coordenada inválida
        if p["lon"] is not None and not (-75 <= p["lon"] <= -28):
            p["lon"] = None
        p["id"] = chave(nome)
        extras = {k: _texto(v) for k, v in linha.items() if k and k not in _USADAS and _texto(v)}
        p["dados_anp"] = json.dumps(extras, ensure_ascii=False)
        p["poco_operador"] = _texto(linha.get("POCO_OPERADOR"))
        saida.append(p)
    return saida


def importar_cadastro(banco: Banco, linhas: list[dict], fonte: str, copia: str | None = None) -> dict:
    """Substitui o cadastro (tabela pocos) e os apelidos vindos da ANP. `copia`: o SHA-256 do arquivo, quando ele veio da
    cópia mensal da Comunidade (para saber depois se ela mudou)."""
    quando = agora()
    with banco.conexao() as c:
        c.execute("DELETE FROM pocos WHERE fonte LIKE 'anp%'")
        c.execute("DELETE FROM apelidos WHERE origem = 'anp'")
        c.executemany(
            f"INSERT OR REPLACE INTO pocos ({', '.join(COLUNAS_POCOS)}) "
            f"VALUES ({', '.join('?' for _ in COLUNAS_POCOS)})",
            [[*(p.get(k) for k in COLUNAS_POCOS[:-2]), fonte, quando] for p in linhas])
        apelidos = []
        for p in linhas:
            for outro in (p.get("poco_operador"), p.get("nome_anp")):
                k = chave(outro or "")
                if k and k != p["id"]:
                    apelidos.append((k, p["id"]))
        c.executemany("INSERT OR IGNORE INTO apelidos VALUES (?, ?, 'anp', '')", apelidos)
        banco.definir_meta("cadastro_anp", json.dumps({"fonte": fonte, "importado_em": quando,
                                                       "pocos": len(linhas), **({"copia": copia} if copia else {})}), c)
    com_coord = sum(1 for p in linhas if p["lat"] is not None and p["lon"] is not None)
    return {"pocos": len(linhas), "com_coordenadas": com_coord, "apelidos": len(apelidos)}


def baixar_cadastro(timeout: float = 120) -> bytes:
    ultimo = ""
    for url in URLS_CADASTRO:
        try:
            r = requests.get(url, timeout=(30, timeout),
                             headers={"User-Agent": "SIAPP (pesquisa academica, UFAL)"})
        except requests.exceptions.RequestException as e:
            ultimo = type(e).__name__
            continue
        if r.status_code == 200 and r.content[:400].upper().find(b"POCO") >= 0:
            return r.content
        ultimo = f"HTTP {r.status_code}"
    raise ErroCadastro(f"Não consegui baixar a Tabela de Poços da ANP ({ultimo}). Baixe o CSV em "
                       f"{PAGINA_CADASTRO} e use \"Importar cadastro de arquivo\".")


# ================================================================ consultas
PASTAS_SEM_POCO = ("SISMICA_2D", "SISMICA_3D", "GEOQUIMICA")


def resolver(banco: Banco, nome: str) -> str:
    """Id do poço para qualquer grafia: canônico se houver; senão, um apelido
    conhecido; senão, a própria chave. As pastas de sísmica de superfície e a da geoquímica da bacia não são poço."""
    if nome.upper() in PASTAS_SEM_POCO:
        return ""
    k = chave(nome)
    with banco.conexao() as c:
        if c.execute("SELECT 1 FROM pocos WHERE id = ?", (k,)).fetchone():
            return k
        r = c.execute("SELECT poco_id FROM apelidos WHERE chave = ?", (k,)).fetchone()
    return r[0] if r else k


def _sem_zeros(t: str) -> str:
    """Texto só com letras e números, sem zeros à esquerda dos números (7-GMR-0013 = 7GMR13)."""
    t = re.sub(r"[^A-Z0-9]", "", _sem_acento(str(t or "")).upper())
    return re.sub(r"(?<![0-9])0+(?=[0-9])", "", t)


def buscar(banco: Banco, texto: str, limite: int = 10) -> list[dict]:
    """Poços do projeto cujo nome contém `texto`, em qualquer grafia: cadastro da ANP,
    apelidos (nome do operador, nome antigo) e pastas do REATE fora do cadastro.
    Primeiro o nome exato, depois os que começam pelo texto, depois os que o contêm."""
    alvo = _sem_zeros(texto)
    if len(alvo) < 2:
        return []
    exato = resolver(banco, texto)
    achados: dict[str, dict] = {}

    def anotar(pid, nome, bacia, campo, como=""):
        n = _sem_zeros(nome)
        if alvo not in n:
            return
        nivel = 0 if (n == alvo or pid == exato) else 1 if n.startswith(alvo) else 2
        atual = achados.get(pid)
        if atual is None or nivel < atual["_nivel"]:
            achados[pid] = {"id": pid, "bacia": bacia or "", "campo": campo or "", "como": como,
                            "_nivel": nivel}

    with banco.leitura() as c:
        for r in c.execute("SELECT id, bacia, campo FROM pocos"):
            anotar(r[0], r[0], r[1], r[2])
        for r in c.execute("""SELECT a.chave, a.poco_id, p.bacia, p.campo FROM apelidos a
                              LEFT JOIN pocos p ON p.id = a.poco_id"""):
            anotar(r[1], r[0], r[2], r[3], como=r[0])
        for r in c.execute("""SELECT DISTINCT poco_id, bacia FROM reate
                              WHERE poco_id IS NOT NULL AND poco_id NOT IN (SELECT id FROM pocos)"""):
            anotar(r[0], r[0], r[1], "")
    lista = sorted(achados.values(), key=lambda d: (d["_nivel"], len(d["id"]), d["id"]))[:limite]
    for d in lista:
        del d["_nivel"]
    return lista


def registrar_reate(banco: Banco, bacia: str, categoria: str, pocos: list[dict],
                    substituir: bool = False) -> int:
    """Pastas de poço vistas no portal (resultado de ClienteREATE.listar_pocos).
    `substituir`: a lista é a categoria inteira, recém-listada — o que estava guardado
    nessa bacia e categoria e não apareceu agora sai (pasta removida do portal, ou
    registro errado de versões antigas)."""
    quando = agora()
    with banco.conexao() as c:
        if substituir:
            c.execute("DELETE FROM reate WHERE bacia = ? AND categoria = ?", (bacia, categoria))
        c.executemany("INSERT OR REPLACE INTO reate VALUES (?, ?, ?, ?, ?, ?, ?)",
                      [(bacia, p["caminho"], p["nome"], chave(p["nome"]), categoria,
                        p.get("parte"), quando) for p in pocos])
    return len(pocos)


def reparar_reate_bacias(banco: Banco) -> dict:
    """Desfaz o erro das versões até a 0.29: uma categoria listada numa bacia era gravada
    na bacia conectada no momento em que a listagem terminava. Se o usuário trocava de
    bacia no meio, as pastas da Potiguar entravam como Alagoas (mesmo caminho
    /POCO/Categoria-7/..., mesma pasta), e a ficha mostrava as duas.

    Só apaga o registro repetido — a mesma pasta, no mesmo caminho, em duas bacias:
    1. se o cadastro da ANP diz que o poço é da outra bacia, sai o registro desta;
    2. sem o poço no cadastro, decide pela leva (bacia, categoria, momento da listagem):
       sai o da leva em que quase todos os poços com cadastro são de outra bacia.
    Pasta que só existe numa bacia nunca é apagada aqui."""
    with banco.conexao() as c:
        dup = c.execute(
            """SELECT r.rowid AS id, r.bacia, r.categoria, r.visto_em, o.bacia AS outra, p.bacia AS cadastro
               FROM reate r JOIN reate o ON o.caminho = r.caminho AND o.nome_pasta = r.nome_pasta
                                         AND o.bacia <> r.bacia
               LEFT JOIN pocos p ON p.id = r.poco_id""").fetchall()
        if not dup:
            return {"apagados": 0, "bacias": {}}
        # fração de poços "de outra bacia" (pelo cadastro) em cada leva
        levas = {}
        for r in c.execute(
                """SELECT r.bacia, r.categoria, r.visto_em,
                          sum(p.bacia IS NOT NULL) AS com_cadastro,
                          sum(p.bacia IS NOT NULL AND p.bacia <> r.bacia) AS de_outra
                   FROM reate r LEFT JOIN pocos p ON p.id = r.poco_id
                   GROUP BY r.bacia, r.categoria, r.visto_em"""):
            levas[(r["bacia"], r["categoria"], r["visto_em"])] = (
                r["de_outra"] / r["com_cadastro"] if r["com_cadastro"] else None)
        apagar, por_bacia = [], {}
        for r in dup:
            if r["cadastro"]:
                errado = r["cadastro"] == r["outra"]
            else:
                f = levas.get((r["bacia"], r["categoria"], r["visto_em"]))
                errado = f is not None and f >= 0.5
            if errado:
                apagar.append((r["id"],))
                por_bacia[r["bacia"]] = por_bacia.get(r["bacia"], 0) + 1
        c.executemany("DELETE FROM reate WHERE rowid = ?", apagar)
    return {"apagados": len(apagar), "bacias": por_bacia}


def importar_catalogo_json(banco: Banco, pasta_catalogo: str) -> int:
    """Traz para o banco as listas de poços já salvas em catalogo/<bacia>/*.json."""
    n = 0
    if not os.path.isdir(pasta_catalogo):
        return 0
    for bacia in os.listdir(pasta_catalogo):
        pasta = os.path.join(pasta_catalogo, bacia)
        if not os.path.isdir(pasta):
            continue
        for nome in os.listdir(pasta):
            if not nome.endswith(".json") or nome == "categorias.json":
                continue
            try:
                with open(os.path.join(pasta, nome), encoding="utf-8") as f:
                    d = json.load(f)
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(d, dict) and d.get("pocos"):
                n += registrar_reate(banco, d.get("bacia", bacia), d.get("categoria", nome[:-5]),
                                     d["pocos"])
    return n


# Só o que o mapa e a lista ao lado usam (a ficha pede o resto ao abrir): com o cadastro inteiro (~30 mil poços), cada
# coluna a mais pesa na ponte com a janela (0.62).
_CAMPOS_MAPA = ("id", "lat", "lon", "campo", "situacao")


def bacias(banco: Banco) -> list[dict]:
    with banco.conexao() as c:
        q = c.execute("""SELECT p.bacia AS bacia, count(*) AS pocos,
                                count(r.poco_id) AS no_reate
                         FROM pocos p LEFT JOIN (SELECT DISTINCT poco_id FROM reate) r
                              ON r.poco_id = p.id
                         WHERE p.bacia IS NOT NULL GROUP BY p.bacia ORDER BY p.bacia""")
        return [dict(r) for r in q]


# 1.8: situação do cadastro da ANP em poucos grupos, para a cor e o filtro do mapa
GRUPOS_SITUACAO = ("produzindo", "injetando", "fechado", "abandonado", "outra", "sem")
_GRUPO_SITUACAO = """CASE
    WHEN p.situacao IS NULL OR trim(p.situacao) = '' THEN 'sem'
    WHEN upper(p.situacao) LIKE '%PRODUZ%' THEN 'produzindo'
    WHEN upper(p.situacao) LIKE '%INJET%' THEN 'injetando'
    WHEN upper(p.situacao) LIKE '%FECHAD%' THEN 'fechado'
    WHEN upper(p.situacao) LIKE '%ABANDON%' OR upper(p.situacao) LIKE '%ARRASAD%' THEN 'abandonado'
    ELSE 'outra' END"""
# no cadastro da ANP, profundidade 0 quer dizer "sem o dado"
_PROF = "coalesce(nullif(p.prof_sondador, 0), nullif(p.prof_medida, 0), nullif(p.prof_vertical, 0))"
_ANO = "CAST(substr(p.inicio, 1, 4) AS INTEGER)"
# 1.8: para que o poço já está pronto (soma de bits): 1 seção (AGP com topos), 2 avaliação (GR, densidade,
# neutrão e resistividade profunda no acervo), 4 bloco 3D (AGP com topos e trajetória)
PRONTO = {"secao": 1, "avaliacao": 2, "bloco": 4}
CURVAS_AVALIACAO = ("GR", "RHOB", "NPHI", "RES_PROF")
_AVALIACAO = " AND ".join(f"(',' || ac.familias || ',') LIKE '%,{f},%'" for f in CURVAS_AVALIACAO)
_PRONTO = (f"((CASE WHEN tp.poco_id IS NOT NULL THEN 1 ELSE 0 END)"
           f" | (CASE WHEN {_AVALIACAO} THEN 2 ELSE 0 END)"
           f" | (CASE WHEN tp.poco_id IS NOT NULL AND tj.poco_id IS NOT NULL THEN 4 ELSE 0 END))")


def pocos_mapa(banco: Banco, *, bacia: str = "", texto: str = "", terra_mar: str = "",
               tipo: int | None = None, so_reate: bool = False, so_baixados: bool = False,
               acervo: str = "", familia: str = "", situacao: str = "",
               prof_de: float | None = None, prof_ate: float | None = None,
               ano_de: int | None = None, ano_ate: int | None = None,
               prontos: list[str] | tuple = (), so_dados: bool = False, limite: int = 40000) -> dict:
    """Poços para o mapa, em colunas (menos texto trafegando para a janela)."""
    cond, args = ["p.lat IS NOT NULL", "p.lon IS NOT NULL"], []
    if bacia:
        cond.append("p.bacia = ?")
        args.append(bacia)
    if terra_mar:
        cond.append("p.terra_mar = ?")
        args.append(terra_mar)
    if tipo:
        cond.append("p.tipo = ?")
        args.append(int(tipo))
    if texto:
        t = f"%{_texto(texto).upper()}%"
        cond.append("(upper(p.id) LIKE ? OR upper(p.campo) LIKE ? OR upper(p.operador) LIKE ?)")
        args += [t, t, t]
    if so_reate:
        cond.append("EXISTS (SELECT 1 FROM reate r WHERE r.poco_id = p.id)")
    if so_baixados:
        cond.append("EXISTS (SELECT 1 FROM arquivos a WHERE a.poco_id = p.id)")
    if acervo == "nao_levantado":
        cond.append("ac.situacao IS NULL")
    elif acervo:
        cond.append("ac.situacao = ?")
        args.append(acervo)
    if familia == "INTERP":            # qualquer curva interpretada pela operadora (perfil processado)
        from .levantamento import FAMILIAS_INTERP
        cond.append("(" + " OR ".join("(',' || ac.familias || ',') LIKE ?" for _ in FAMILIAS_INTERP) + ")")
        args.extend(f"%,{f},%" for f in FAMILIAS_INTERP)
    elif familia:
        cond.append("(',' || ac.familias || ',') LIKE ?")
        args.append(f"%,{familia},%")
    if situacao in GRUPOS_SITUACAO:
        cond.append(f"({_GRUPO_SITUACAO}) = ?")
        args.append(situacao)
    if prof_de is not None:
        cond.append(f"{_PROF} >= ?")
        args.append(float(prof_de))
    if prof_ate is not None:
        cond.append(f"{_PROF} <= ?")
        args.append(float(prof_ate))
    if ano_de is not None:
        cond.append(f"{_ANO} >= ?")
        args.append(int(ano_de))
    if ano_ate is not None:
        cond.append(f"{_ANO} <= ?")
        args.append(int(ano_ate))
    mascara = 0
    for t in prontos or ():
        mascara |= PRONTO.get(t, 0)
    if mascara:
        cond.append(f"({_PRONTO} & ?) = ?")
        args += [mascara, mascara]
    if so_dados:                       # dados transcritos no projeto ou vindos da comunidade
        cond.append("(EXISTS (SELECT 1 FROM fatos f WHERE f.poco_id = p.id)"
                    " OR EXISTS (SELECT 1 FROM interpretacoes i WHERE i.poco_id = p.id"
                    " AND i.origem IN ('base', 'pacote')))")
    # um poço pode aparecer em mais de uma bacia/categoria do portal: vale a
    # melhor situação (digital > imagem > pendente > sem perfil)
    sql = f"""WITH ac AS (
                SELECT poco_id,
                       CASE max(CASE situacao WHEN 'digital' THEN 4 WHEN 'imagem' THEN 3
                                              WHEN 'pendente' THEN 2 WHEN 'sem_perfil' THEN 1 ELSE 0 END)
                            WHEN 4 THEN 'digital' WHEN 3 THEN 'imagem' WHEN 2 THEN 'pendente'
                            WHEN 1 THEN 'sem_perfil' END AS situacao,
                       group_concat(familias) AS familias
                FROM acervo_pocos GROUP BY poco_id),
              tp AS (SELECT DISTINCT poco_id FROM agp_unidades WHERE poco_id IS NOT NULL AND topo IS NOT NULL),
              tj AS (SELECT DISTINCT poco_id FROM direcionais
                     WHERE poco_id IS NOT NULL AND dados IS NOT NULL AND dados != '' AND coalesce(erro, '') = '')
              SELECT p.id, round(p.lat, 5), round(p.lon, 5), p.campo, p.situacao,
                     EXISTS (SELECT 1 FROM reate r WHERE r.poco_id = p.id) AS reate,
                     (SELECT count(*) FROM arquivos a WHERE a.poco_id = p.id) AS baixados,
                     (SELECT count(*) FROM fatos f WHERE f.poco_id = p.id) AS fatos,
                     ac.situacao AS acervo,
                     (SELECT count(*) FROM fatos f WHERE f.poco_id = p.id AND f.origem IN ('base', 'pacote'))
                     + (SELECT count(*) FROM interpretacoes i WHERE i.poco_id = p.id
                        AND i.origem IN ('base', 'pacote')) AS comunidade,
                     p.tipo, ({_GRUPO_SITUACAO}) AS situacao_grupo, round({_PROF}) AS prof, {_ANO} AS ano,
                     {_PRONTO} AS pronto
              FROM pocos p LEFT JOIN ac ON ac.poco_id = p.id
                   LEFT JOIN tp ON tp.poco_id = p.id LEFT JOIN tj ON tj.poco_id = p.id
              WHERE {' AND '.join(cond)} LIMIT ?"""
    with banco.leitura() as c:
        linhas = c.execute(sql, [*args, limite + 1]).fetchall()
    colunas = (*_CAMPOS_MAPA, "reate", "baixados", "fatos", "acervo", "comunidade",       # lat/lon com 5 casas (~1 m)
               "tipo", "situacao_grupo", "prof", "ano", "pronto")
    linhas = [list(r) for r in linhas[:limite + 1]]
    truncado = len(linhas) > limite
    del linhas[limite:]
    # textos que se repetem (campo, situação, acervo) vão uma vez só, num dicionário; a linha leva o número (0.62)
    dicionarios = {}
    for col in ("campo", "situacao", "acervo", "situacao_grupo"):
        i = colunas.index(col)
        valores, posicao = [], {}
        for ln in linhas:
            v = ln[i]
            k = posicao.get(v)
            if k is None:
                k = posicao[v] = len(valores)
                valores.append(v)
            ln[i] = k
        dicionarios[col] = valores
    return {"colunas": colunas, "linhas": linhas, "dicionarios": dicionarios, "truncado": truncado}


def linhas_mapa(r: dict) -> list[dict]:
    """O resultado de `pocos_mapa` de volta em dicionários (para quem usa do Python, como os testes)."""
    dic = r.get("dicionarios", {})
    return [{c: (dic[c][v] if c in dic else v) for c, v in zip(r["colunas"], ln)} for ln in r["linhas"]]


def ficha(banco: Banco, poco_id: str) -> dict | None:
    with banco.leitura() as c:
        p = c.execute("SELECT * FROM pocos WHERE id = ?", (poco_id,)).fetchone()
        reate = [dict(r) for r in c.execute(
            "SELECT * FROM reate WHERE poco_id = ? ORDER BY bacia, categoria", (poco_id,))]
        arquivos = [dict(r) for r in c.execute(
            "SELECT rel, bytes, tipo, caminho_remoto, baixado_em FROM arquivos WHERE poco_id = ? ORDER BY rel",
            (poco_id,))]
        ap = [dict(r) for r in c.execute("SELECT chave, origem FROM apelidos WHERE poco_id = ? ORDER BY chave", (poco_id,))]
        apelidos = [a["chave"] for a in ap]
        curvas = [dict(r) for r in c.execute(
            """SELECT c.familia, count(*) AS n, min(c.topo_m) AS topo, max(c.base_m) AS base
               FROM curvas c JOIN perfis pf ON pf.rel = c.rel
               WHERE pf.poco_id = ? AND c.familia IS NOT NULL GROUP BY c.familia""", (poco_id,))]
    if p is None and not reate and not arquivos:
        return None
    d = dict(p) if p else {"id": poco_id}
    d["dados_anp"] = json.loads(d.get("dados_anp") or "{}")
    return {"poco": d, "no_cadastro": p is not None, "reate": reate, "arquivos": arquivos,
            "apelidos": apelidos, "apelidos_origem": ap,
            "fatos": banco.anotar_documentos(banco.fatos(poco_id)), "curvas": curvas}
