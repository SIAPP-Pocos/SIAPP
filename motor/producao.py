"""Produção de petróleo e gás de um campo, pelos dados abertos da ANP (fora do REATE).

Três fontes, todas públicas no gov.br:

- **produção por poço**, mês a mês (óleo, condensado, gás associado e não associado, água,
  e as injeções: água, gás, CO₂, N₂, vapor, polímeros), de 1941 até ~2 meses atrás.
  Terra e mar em arquivos separados, cada arquivo com o país inteiro de um período (ano,
  semestre ou trimestre, 2–7 MB). O SIAPP baixa os períodos pedidos, guarda uma cópia
  compactada (.csv.gz) para os próximos campos e fica só com as linhas do campo;
- **produção por zona** (zona produtora = reservatório, ex. "AÇU0250 FSP-2"), mensal, de
  10/2014 em diante; vem em vazão média (m³/d) e o SIAPP grava o volume do mês (× dias);
- **sumário executivo do Plano de Desenvolvimento** do campo (PDF de 1–3 páginas): volume
  in place e produção acumulada numa data (do BAR), poços perfurados/produtores/injetores,
  reservatórios, mecanismo de produção. E a ficha e o polígono do campo (vértices).

A consulta nova da ANP (CDP, 2024 em diante) pede captcha: o SIAPP não a usa — a série
nacional por poço já vai até o trimestre mais recente.

Unidades gravadas: óleo, condensado e água em m³; gás em mil m³ ("Mm³" da ANP); vapor em t.
Este módulo só **traz e guarda** os dados; contas sobre eles (depleção etc.) ficam para depois.

Desde a 2.0, os arquivos de produção vêm primeiro da cópia mensal do SIAPP Comunidade (`copia_anp.py`), com um arquivo
por ano; o ano que ela não tiver vem do site da ANP. `pendencias` diz o que mudou na cópia para os campos que o projeto
já tem, e `atualizar_campos` traz só isso.
"""

from __future__ import annotations

import calendar
import csv
import gzip
import io
import json
import os
import re
import shutil
import time
import unicodedata
import zipfile
import zlib
from collections.abc import Iterable
from datetime import date
from email.utils import formatdate, parsedate_to_datetime
from functools import lru_cache
from html.parser import HTMLParser
from urllib.parse import urljoin

from . import copia_anp as mcp
from .banco import Banco, agora
from .copia_anp import Cancelado
from .projeto import ler_json, salvar_json

BASE_ANP = "https://www.gov.br/anp/pt-br/"
PAGINA_PRODUCAO = BASE_ANP + "centrais-de-conteudo/dados-abertos/fase-de-desenvolvimento-e-producao"
PAGINA_PD = BASE_ANP + "assuntos/exploracao-e-producao-de-oleo-e-gas/desenvolvimento-e-producao/planos-de-desenvolvimento"
URL_CAMPOS = (BASE_ANP + "centrais-de-conteudo/dados-abertos/arquivos/arquivos-fase-de-desenvolvimento-e-producao/"
              "informacoes-sobre-campos/extracao-campo.csv")
URL_VERTICES = (BASE_ANP + "centrais-de-conteudo/dados-abertos/arquivos/arquivos-fase-de-desenvolvimento-e-producao/"
                "informacoes-sobre-campos/extracao-vertices.csv")
AGENTE = {"User-Agent": "SIAPP (pesquisa academica, UFAL)"}
PASTA_CACHE = os.path.join("fontes", "anp", "producao")

# colunas da produção por poço (nome no cabeçalho, sem acento/colchete → nome no SIAPP)
COLUNAS_POCO = {
    "ano": "ano", "mes/ano": "mes_ano", "estado": "estado", "bacia": "bacia", "campo": "campo",
    "poco": "poco", "ambiente": "ambiente", "instalacao": "instalacao",
    "producao de oleo (m3)": "oleo_m3", "producao de condensado (m3)": "condensado_m3",
    "producao de gas associado (mm3)": "gas_assoc_mil_m3", "producao de gas nao associado (mm3)": "gas_nassoc_mil_m3",
    "producao de agua (m3)": "agua_m3", "injecao de gas (mm3)": "inj_gas_mil_m3",
    "injecao de agua para recuperacao secundaria (m3)": "inj_agua_rec_m3",
    "injecao de agua para descarte (m3)": "inj_agua_desc_m3", "injecao de gas carbonico (mm3)": "inj_co2_mil_m3",
    "injecao de nitrogenio (mm3)": "inj_n2_mil_m3", "injecao de vapor de agua (t)": "inj_vapor_t",
    "injecao de polimeros (m3)": "inj_polimeros_m3", "injecao de outros fluidos (m3)": "inj_outros_m3",
}
VOLUMES_POCO = ["oleo_m3", "condensado_m3", "gas_assoc_mil_m3", "gas_nassoc_mil_m3", "agua_m3", "inj_gas_mil_m3",
                "inj_agua_rec_m3", "inj_agua_desc_m3", "inj_co2_mil_m3", "inj_n2_mil_m3", "inj_vapor_t",
                "inj_polimeros_m3", "inj_outros_m3"]
# produção por zona: vazões diárias → volume do mês
COLUNAS_ZONA = {
    "zona": "zona", "nome poco anp": "poco", "campo": "campo", "bacia": "bacia", "ambiente": "ambiente", "data": "data",
    "oleo (m3/d)": "oleo_m3", "condensado (m3/d)": "condensado_m3", "gas associado (mil m3/d)": "gas_assoc_mil_m3",
    "gas nao associado (mil m3/d)": "gas_nassoc_mil_m3", "agua (m3/d)": "agua_m3",
    "agua injetada para descarte (m3/d)": "inj_agua_desc_m3", "agua injetada para rec. secundaria (m3/d)": "inj_agua_rec_m3",
    "vapor injetado (t/d)": "inj_vapor_t", "gas injetado (mil m3/d)": "inj_gas_mil_m3",
    "co2 injetado (mil m3/d)": "inj_co2_mil_m3", "n2 injetado (mil m3/d)": "inj_n2_mil_m3",
    "outros fluidos injetados (m3/d)": "inj_outros_m3",
}
VOLUMES_ZONA = ["oleo_m3", "condensado_m3", "gas_assoc_mil_m3", "gas_nassoc_mil_m3", "agua_m3", "inj_agua_desc_m3",
                "inj_agua_rec_m3", "inj_vapor_t", "inj_gas_mil_m3", "inj_co2_mil_m3", "inj_n2_mil_m3", "inj_outros_m3"]
ZONA_DESDE = 2014


class ErroProducao(ValueError):
    """Falha ao obter ou ler os dados de produção, com mensagem para o usuário."""


# ====================================================================== textos
def sem_acento(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in t if not unicodedata.combining(c))


@lru_cache(maxsize=8192)
def chave_campo(nome: str) -> str:
    """GUAMARÉ, Guamaré, guamare → GUAMARE (para casar o campo entre as fontes)."""
    return re.sub(r"[^A-Z0-9]+", " ", sem_acento(nome).upper()).strip()


def _cab(nome: str) -> str:
    n = sem_acento(nome.replace("﻿", "")).strip().strip("[]").strip().lower()
    return re.sub(r"\s+", " ", n.replace("³", "3"))


def numero(v) -> float | None:
    """'2.619,83' → 2619.83; '0,000' → 0; ',0035' → 0.0035; '' → None."""
    if v is None:
        return None
    s = str(v).strip().replace(" ", "")
    if not s or s in {"-", "*"}:
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def decodificar(dados: bytes) -> str:
    if dados[:3] == b"\xef\xbb\xbf":
        return dados[3:].decode("utf-8", errors="replace")
    try:
        return dados.decode("utf-8")
    except UnicodeDecodeError:
        return dados.decode("cp1252", errors="replace")


# ====================================================================== índices (páginas da ANP)
class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links: list[tuple[str, str]] = []
        self._href = None
        self._texto: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._texto = []

    def handle_data(self, data):
        if self._href is not None:
            self._texto.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href is not None:
            self.links.append((" ".join("".join(self._texto).split()), self._href))
            self._href = None


def links(html: str, base: str = BASE_ANP) -> list[tuple[str, str]]:
    p = _Links()
    p.feed(html)
    return [(t, urljoin(base, h)) for t, h in p.links]


def _anos(url: str) -> tuple[int, int] | None:
    """Anos cobertos por um arquivo, pelo nome (ou pela pasta, se o nome não tem ano)."""
    partes = url.rstrip("/").split("/")
    nome = partes[-1]
    anos = [int(a) for a in re.findall(r"(?<!\d)(19[4-9]\d|20[0-4]\d)(?!\d)", nome)]
    if not anos:
        anos = [int(a) for a in re.findall(r"(?<!\d)(19[4-9]\d|20[0-4]\d)(?!\d)", partes[-2])]
    return (min(anos), max(anos)) if anos else None


def arquivos_producao(html: str) -> list[dict]:
    """Os CSVs da página "Fase de Desenvolvimento e Produção": produção por poço (terra e mar)
    e por zona, com o período coberto por cada um."""
    out, vistos = [], set()
    for texto, url in links(html, PAGINA_PRODUCAO):
        u = url.split("?")[0]
        if not u.lower().endswith((".csv", ".zip")) or u in vistos:
            continue
        if ("/pt/" in u or "/pm/" in u) and u.lower().endswith(".csv"):
            a = _anos(u)
            if not a:
                continue
            out.append({"tipo": "poco", "ambiente": "terra" if "/pt/" in u else "mar", "url": u,
                        "ano_ini": a[0], "ano_fim": a[1], "rotulo": texto})
        elif "producao-por-zona/" in u:
            # o ano corrente sai em um CSV por mês; os anteriores, em um ZIP por ano (2025.zip)
            nome = u.split("/")[-1].lower()
            m = re.search(r"(\d{2})[-_]?(\d{4})\.csv$", nome) or re.fullmatch(r"()(20\d{2})\.zip", nome)
            if not m:
                continue
            out.append({"tipo": "zona", "ambiente": "", "url": u, "ano_ini": int(m.group(2)),
                        "ano_fim": int(m.group(2)), "mes": int(m.group(1) or 0), "rotulo": texto})
        else:
            continue
        vistos.add(u)
    return out


def escolher(arquivos: list[dict], tipo: str, ambiente: str, ano_ini: int, ano_fim: int) -> list[dict]:
    """`ambiente` vazio: terra e mar (quando a ficha do campo não veio)."""
    sel = [a for a in arquivos if a["tipo"] == tipo and (tipo == "zona" or not ambiente or a["ambiente"] == ambiente)
           and a["ano_fim"] >= ano_ini and a["ano_ini"] <= ano_fim]
    return sorted(sel, key=lambda a: (a["ano_ini"], a.get("mes", 0), a["url"]))


def url_pd(html: str, campo: str) -> str | None:
    """O PDF do sumário executivo do PD do campo, pela lista da página de Planos de Desenvolvimento."""
    alvo = chave_campo(campo)
    for texto, url in links(html, PAGINA_PD):
        if "/pd/" in url and url.lower().endswith(".pdf") and chave_campo(texto) == alvo:
            return url
    for texto, url in links(html, PAGINA_PD):           # pelo nome do arquivo (guamare_sudeste.pdf)
        if "/pd/" in url and url.lower().endswith(".pdf"):
            arq = chave_campo(url.rsplit("/", 1)[-1][:-4].replace("_", " ").replace("-", " "))
            if arq == alvo:
                return url
    return None


# ====================================================================== leitores
LINHAS_RUINS_ACEITAS = 0.01      # acima disso, o arquivo da ANP mudou de formato: melhor avisar do que perder dados
MAX_ZIP = 300 * 1024 * 1024
_MESES = {m: i for i, m in enumerate("jan fev mar abr mai jun jul ago set out nov dez".split(), 1)}


def _linhas_csv(texto: str):
    """Linhas do CSV. Em alguns arquivos da ANP (terra 2018, mar 2019 a 2021), a linha inteira vem entre aspas, como
    uma célula só: aqui ela volta a ser uma linha."""
    for linha in csv.reader(io.StringIO(texto)):
        if linha and "," in linha[0] and not any(c.strip() for c in linha[1:]):
            linha = next(csv.reader([linha[0]]), linha)
        yield linha


def _periodo(texto: str) -> tuple[int, int] | None:
    """(ano, mês) de '05/2026', '01/05/2026' ou 'nov/2025' (a ANP usou os três)."""
    t = (texto or "").strip().lower()
    m = re.match(r"(?:\d{1,2}/)?(\d{1,2})/(\d{4})", t)
    mes = int(m.group(1)) if m else 0
    if not m:
        m = re.match(r"([a-zç]{3})[a-zç]*\.?[/-](\d{4})", t)
        mes = _MESES.get(m.group(1), 0) if m else 0
    return (int(m.group(2)), mes) if m and 1 <= mes <= 12 else None


def _alvos(campo: str | Iterable[str] | None) -> set[str] | None:
    """As chaves dos campos pedidos (um nome, vários, ou None = todos)."""
    if not campo:
        return None
    return {chave_campo(c) for c in ([campo] if isinstance(campo, str) else campo)}


def _conferir_linhas(ruins: int, total: int) -> None:
    if ruins > total * LINHAS_RUINS_ACEITAS:
        raise ErroProducao(f"A ANP mudou o formato deste arquivo: {ruins} de {total} linhas não puderam ser lidas.")


def ler_producao_poco(dados: bytes, campo: str | Iterable[str] | None = None) -> list[dict]:
    """Linhas da produção por poço (todas, ou só de um ou mais campos), com volumes do mês."""
    leitor = _linhas_csv(decodificar(dados))
    cab = None
    for linha in leitor:
        if linha and _cab(linha[0]) == "ano":
            cab = [COLUNAS_POCO.get(_cab(c)) for c in linha]
            break
    if cab is None:
        raise ErroProducao("Arquivo de produção por poço sem o cabeçalho esperado (Ano, Mês/Ano, …).")
    alvo = _alvos(campo)
    if "campo" not in cab or "mes_ano" not in cab:
        raise ErroProducao("Arquivo de produção por poço sem as colunas do campo e do mês.")
    i_campo, i_data = cab.index("campo"), cab.index("mes_ano")
    out = []
    ruins = total = 0
    for linha in leitor:
        if not any(linha):
            continue
        total += 1
        quando = _periodo(linha[i_data]) if len(linha) > max(i_campo, i_data) else None
        if not quando:
            ruins += 1
            continue
        if alvo is not None and chave_campo(linha[i_campo]) not in alvo:
            continue
        r = {k: v for k, v in zip(cab, linha) if k}
        reg = {"periodo": f"{quando[0]}-{quando[1]:02d}", "campo": r.get("campo", "").strip(),
               "poco": r.get("poco", "").strip(), "instalacao": (r.get("instalacao") or "").strip(),
               "bacia": r.get("bacia", "").strip(), "estado": r.get("estado", "").strip(),
               "ambiente": (r.get("ambiente") or "").strip().upper()}
        for k in VOLUMES_POCO:
            reg[k] = numero(r.get(k))
        out.append(reg)
    _conferir_linhas(ruins, total)
    return out


def ler_producao_zona(dados: bytes, campo: str | Iterable[str] | None = None) -> list[dict]:
    """Produção por zona: vazão média do mês × dias do mês = volume do mês. `dados`: um CSV, ou o ZIP de um ano."""
    if dados[:4] == b"PK\x03\x04":
        out = []
        try:
            with zipfile.ZipFile(io.BytesIO(dados)) as z:
                itens = sorted((i for i in z.infolist() if i.filename.lower().endswith(".csv")), key=lambda i: i.filename)
                if not itens or sum(i.file_size for i in itens) > MAX_ZIP:
                    raise ErroProducao("O ZIP da produção por zona não tem os CSVs esperados.")
                for i in itens:
                    out += ler_producao_zona(z.read(i), campo)
        except (zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError) as e:
            raise ErroProducao(f"O ZIP da produção por zona não abre ({type(e).__name__}).") from e
        return out
    leitor = _linhas_csv(decodificar(dados))
    cab = None
    for linha in leitor:
        if linha and _cab(linha[0]) == "zona":
            cab = [COLUNAS_ZONA.get(_cab(c)) for c in linha]
            break
    if cab is None:
        raise ErroProducao("Arquivo de produção por zona sem o cabeçalho esperado (Zona, Nome poço ANP, …).")
    alvo = _alvos(campo)
    if "campo" not in cab or "data" not in cab:
        raise ErroProducao("Arquivo de produção por zona sem as colunas do campo e do mês.")
    i_campo, i_data = cab.index("campo"), cab.index("data")
    out = []
    ruins = total = 0
    for linha in leitor:
        if not any(linha):
            continue
        total += 1
        quando = _periodo(linha[i_data]) if len(linha) > max(i_campo, i_data) else None
        if not quando:
            ruins += 1
            continue
        if alvo is not None and chave_campo(linha[i_campo]) not in alvo:
            continue
        r = {k: v for k, v in zip(cab, linha) if k}
        ano, mes = quando
        dias = calendar.monthrange(ano, mes)[1]
        reg = {"periodo": f"{ano}-{mes:02d}", "campo": r.get("campo", "").strip(), "zona": r.get("zona", "").strip(),
               "poco": r.get("poco", "").strip(), "dias": dias}
        for k in VOLUMES_ZONA:
            v = numero(r.get(k))
            reg[k] = None if v is None else round(v * dias, 4)
        out.append(reg)
    _conferir_linhas(ruins, total)
    return out


def ler_campos(dados: bytes) -> list[dict]:
    """A ficha dos campos da ANP (extracao-campo.csv)."""
    linhas = list(csv.DictReader(io.StringIO(decodificar(dados))))
    out = []
    for r in linhas:
        r = {_cab(k): (v or "").strip() for k, v in r.items() if k}
        if not r.get("campo"):
            continue
        out.append({"chave": chave_campo(r["campo"]), "nome": r["campo"], "codigo": r.get("codigo_campo"),
                    "sigla": r.get("sigla_campo"), "bacia": r.get("bacia"), "estado": r.get("estado"),
                    "operador": r.get("operador"), "ambiente": r.get("ambiente"), "rodada": r.get("rodada"),
                    "contrato": r.get("numero_contrato"), "situacao": r.get("situacao_campo"),
                    "inicio_producao": r.get("data_inicio_producao"), "termino_producao": r.get("data_termino_producao"),
                    "termino_fase": r.get("termino_fase")})
    return out


def _dms(v: str) -> float | None:
    """'-05:10:38,902' → -5.17747…"""
    m = re.match(r"\s*(-?)(\d+):(\d+):(\d+(?:[.,]\d+)?)", v or "")
    if not m:
        return numero(v)
    g = int(m.group(2)) + int(m.group(3)) / 60 + float(m.group(4).replace(",", ".")) / 3600
    return -g if m.group(1) else g


def ler_vertices(dados: bytes, campo: str) -> list[list[float]]:
    """Polígono da área do campo na fase de produção: [[lat, lon], …] na ordem dos vértices."""
    alvo = chave_campo(campo)
    pts = []
    for r in csv.DictReader(io.StringIO(decodificar(dados))):
        r = {_cab(k): (v or "").strip() for k, v in r.items() if k}
        if chave_campo(r.get("campo", "")) != alvo:
            continue
        lat, lon = _dms(r.get("latitude")), _dms(r.get("longitude"))
        if lat is not None and lon is not None:
            pts.append((int(numero(r.get("num_vertice")) or 0), round(lat, 7), round(lon, 7)))
    return [[a, b] for _, a, b in sorted(pts)]


# ---------------------------------------------------------------- sumário do PD (PDF)
_RE_NUM = r"(-?\d[\d.]*(?:,\d+)?)"


def _valor(linhas: list[str], rotulo: str, ini: int = 0, fim: int | None = None) -> str | None:
    """O valor de "Rótulo:" — na mesma linha ou na próxima não vazia (o leiaute do PD)."""
    fim = len(linhas) if fim is None else fim
    padrao = re.compile(r"^\s*" + rotulo + r"\s*:?\s*(.*)$", re.I)
    for i in range(ini, fim):
        m = padrao.match(linhas[i])
        if m:
            resto = m.group(1).strip()
            if resto:
                return resto
            for j in range(i + 1, min(i + 3, len(linhas))):
                if linhas[j].strip():
                    return linhas[j].strip()
    return None


def _num_bloco(linhas: list[str], ini: int, fim: int, rotulo: str) -> float | None:
    v = _valor(linhas, rotulo, ini, fim)
    if not v:
        return None
    m = re.search(_RE_NUM, v.replace(" ", ""))
    return numero(m.group(1)) if m else None


def ler_pd(dados: bytes) -> dict:
    """O sumário executivo do Plano de Desenvolvimento (PDF): o que o SIAPP consegue ler com
    segurança; o texto inteiro fica junto para conferir."""
    import fitz
    with fitz.open(stream=dados, filetype="pdf") as doc:
        texto = "\n".join(p.get_text() for p in doc)
    linhas = [re.sub(r"\s+", " ", l).strip() for l in texto.splitlines()]
    linhas = [l for l in linhas if l]
    out: dict = {"texto": "\n".join(linhas)}
    if linhas:
        m = re.match(r"(.+?)\s+((?:19|20)\d{2})$", linhas[0])
        out["titulo"], out["ano"] = (m.group(1), int(m.group(2))) if m else (linhas[0], None)
    m = re.search(r"Resolu[cç][aã]o[^\n]*?n[ºo°]\s*([\d./]+)", texto, re.I)
    out["resolucao"] = m.group(1).rstrip(".,") if m else None
    for chave, rot in (("contrato", r"N[ºo°] do Contrato"), ("operador", r"Operador do Contrato"),
                       ("estado", r"Estado"), ("bacia", r"Bacia"), ("fluido", r"Fluido Principal"),
                       ("situacao", r"Situa[cç][aã]o"), ("descoberta", r"Descoberta"),
                       ("inicio_producao", r"In[ií]cio de Produ[cç][aã]o"),
                       ("termino_producao", r"(?:Previs[aã]o do )?T[eé]rmino d[ae] Produ[cç][aã]o")):
        out[chave] = _valor(linhas, rot)
    area = _valor(linhas, r"[ÁA]rea")
    m = re.search(_RE_NUM, (area or "").replace(" ", ""))
    out["area_km2"] = numero(m.group(1)) if m else None
    # reservatórios e produção: o parágrafo depois do rótulo, até a próxima seção
    for chave, rot in (("reservatorios", r"Geologia da [áa]rea e Reservat[óo]rios"),
                       ("sistema_producao", r"Sistema de Produ[cç][aã]o e Escoamento")):
        m = re.search(rot + r"\s*:\s*(.+?)(?=\n(?:N[úu]mero de Po[cç]os|Geologia|Volume|Fonte|Po[cç]os:|"
                            r"Concession|Localiza[cç][aã]o:)|\Z)", out["texto"], re.I | re.S)
        out[chave] = " ".join(m.group(1).split()) if m else None
    # poços
    i = next((k for k, l in enumerate(linhas) if re.match(r"^Po[cç]os\s*:", l, re.I)), None)
    if i is not None:
        out["pocos"] = {"data": _valor(linhas, r"Po[cç]os", i, i + 3),
                        "perfurados": _num_bloco(linhas, i, i + 12, r"Perfurados"),
                        "produtores": _num_bloco(linhas, i, i + 12, r"Produtores"),
                        "injetores": _num_bloco(linhas, i, i + 12, r"Injetores")}
    # volumes: "Volume in place" e "Produção Acumulada", cada um com a data e as linhas de fluido
    i_vip = next((k for k, l in enumerate(linhas) if re.search(r"in place", l, re.I)), None)
    i_acu = next((k for k, l in enumerate(linhas) if re.match(r"^Produ[cç][aã]o Acumulada", l, re.I)), None)
    fluidos = (("oleo_milhoes_m3", r"[ÓO]leo\s*\(milh[õo]es de m[³3]\s*\)"),
               ("condensado_milhoes_m3", r"Condensado\s*\(milh[õo]es de m[³3]\s*\)"),
               ("gas_total_milhoes_m3", r"G[áa]s Total\s*\(milh[õo]es de m[³3]\s*\)"),
               ("gas_associado_milhoes_m3", r"G[áa]s Associado\s*\(milh[õo]es de m[³3]\s*\)"),
               ("gas_nao_associado_milhoes_m3", r"G[áa]s N[ãa]o Associado\s*\(milh[õo]es de m[³3]\s*\)"))

    def bloco(ini, fim):
        if ini is None:
            return None
        d = {"data": None}
        m = re.search(r"(\d{2}/\d{2}/\d{4})", " ".join(linhas[ini:ini + 3]))
        if m:
            d["data"] = m.group(1)
        for k, rot in fluidos:
            v = _num_bloco(linhas, ini, fim, rot)
            if v is not None:
                d[k] = v
        return d
    if i_vip is not None:
        out["in_place"] = bloco(i_vip, i_acu if i_acu and i_acu > i_vip else min(len(linhas), i_vip + 12))
    if i_acu is not None:
        out["acumulada"] = bloco(i_acu, min(len(linhas), i_acu + 12))
    m = re.search(r"Fonte\s*:\s*([^\n]+)", out["texto"])
    out["fonte"] = m.group(1).strip() if m else None
    return out


# ====================================================================== banco do projeto
def guardar_poco(banco: Banco, campo: str, linhas: list[dict], arquivo: str, meses: list[str] | None = None) -> int:
    """Grava as linhas do campo. Com `meses` (o arquivo tem o país inteiro nesses meses), as linhas antigas deles saem
    antes: some o que a ANP tirou ou corrigiu."""
    from .pocos import canonico
    chave = chave_campo(campo)
    cols = ["campo", "poco_anp", "poco_id", "periodo", "instalacao", *VOLUMES_POCO, "arquivo"]
    with banco.conexao() as c:
        c.executemany("DELETE FROM producao_poco WHERE campo = ? AND periodo = ?", [(chave, m) for m in meses or []])
        c.executemany(
            f"INSERT OR REPLACE INTO producao_poco ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
            [(chave, r["poco"], canonico(r["poco"]) or r["poco"], r["periodo"], r["instalacao"],
              *[r[k] for k in VOLUMES_POCO], arquivo) for r in linhas])
    return len(linhas)


def guardar_zona(banco: Banco, campo: str, linhas: list[dict], arquivo: str, meses: list[str] | None = None) -> int:
    from .pocos import canonico
    chave = chave_campo(campo)
    cols = ["campo", "zona", "poco_anp", "poco_id", "periodo", *VOLUMES_ZONA, "arquivo"]
    with banco.conexao() as c:
        c.executemany("DELETE FROM producao_zona WHERE campo = ? AND periodo = ?", [(chave, m) for m in meses or []])
        c.executemany(
            f"INSERT OR REPLACE INTO producao_zona ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
            [(chave, r["zona"], r["poco"], canonico(r["poco"]) or r["poco"], r["periodo"],
              *[r[k] for k in VOLUMES_ZONA], arquivo) for r in linhas])
    return len(linhas)


def guardar_campo(banco: Banco, campo: str, **dados) -> dict:
    chave = chave_campo(campo)
    with banco.conexao() as c:
        r = c.execute("SELECT dados FROM campos_anp WHERE chave = ?", (chave,)).fetchone()
        atual = json.loads(r["dados"]) if r else {}
        atual.update({k: v for k, v in dados.items() if v is not None})
        atual.setdefault("nome", campo)
        c.execute("INSERT OR REPLACE INTO campos_anp (chave, nome, dados, atualizado_em) VALUES (?, ?, ?, ?)",
                  (chave, atual.get("nome") or campo, json.dumps(atual, ensure_ascii=False), agora()))
    return atual


def campo_guardado(banco: Banco, campo: str) -> dict | None:
    with banco.conexao() as c:
        r = c.execute("SELECT dados FROM campos_anp WHERE chave = ?", (chave_campo(campo),)).fetchone()
    return json.loads(r["dados"]) if r else None


def resumo(banco: Banco, campo: str) -> dict:
    """O que está guardado do campo: período, poços, totais por ano e no período, o último mês
    e os números do PD — sem contas sobre eles."""
    chave = chave_campo(campo)
    soma = ", ".join(f"SUM({k}) AS {k}" for k in VOLUMES_POCO)
    with banco.conexao() as c:
        g = c.execute(f"SELECT MIN(periodo) AS de, MAX(periodo) AS ate, COUNT(DISTINCT poco_anp) AS pocos, "
                      f"COUNT(*) AS linhas, {soma} FROM producao_poco WHERE campo = ?", (chave,)).fetchone()
        anos = [dict(r) for r in c.execute(
            f"SELECT substr(periodo, 1, 4) AS ano, COUNT(DISTINCT poco_anp) AS pocos, {soma} "
            f"FROM producao_poco WHERE campo = ? GROUP BY ano ORDER BY ano", (chave,))]
        ultimo = c.execute(
            f"SELECT periodo, COUNT(DISTINCT CASE WHEN COALESCE(oleo_m3, 0) + COALESCE(gas_assoc_mil_m3, 0) + "
            f"COALESCE(gas_nassoc_mil_m3, 0) + COALESCE(condensado_m3, 0) > 0 THEN poco_anp END) AS produtores, "
            f"COUNT(DISTINCT CASE WHEN COALESCE(inj_agua_rec_m3, 0) + COALESCE(inj_agua_desc_m3, 0) + "
            f"COALESCE(inj_gas_mil_m3, 0) + COALESCE(inj_co2_mil_m3, 0) + COALESCE(inj_vapor_t, 0) > 0 "
            f"THEN poco_anp END) AS injetores, {soma} FROM producao_poco WHERE campo = ? "
            f"GROUP BY periodo ORDER BY periodo DESC LIMIT 1", (chave,)).fetchone()
        z = c.execute("SELECT MIN(periodo) AS de, MAX(periodo) AS ate, COUNT(DISTINCT zona) AS zonas, "
                      "COUNT(*) AS linhas FROM producao_zona WHERE campo = ?", (chave,)).fetchone()
        zonas = [dict(r) for r in c.execute(
            "SELECT zona, COUNT(DISTINCT poco_anp) AS pocos, SUM(oleo_m3) AS oleo_m3, "
            "SUM(COALESCE(gas_assoc_mil_m3, 0) + COALESCE(gas_nassoc_mil_m3, 0)) AS gas_mil_m3, SUM(agua_m3) AS agua_m3 "
            "FROM producao_zona WHERE campo = ? GROUP BY zona ORDER BY oleo_m3 DESC", (chave,))]
    return {"campo": campo, "chave": chave, "poco": dict(g) if g and g["linhas"] else None, "anos": anos,
            "ultimo_mes": dict(ultimo) if ultimo else None,
            "zona": dict(z) if z and z["linhas"] else None, "zonas": zonas, "ficha": campo_guardado(banco, campo)}


def do_poco(banco: Banco, poco_id: str, campo: str | None = None) -> dict:
    """Produção e injeção de um poço (ficha do Mapa), com os dados abertos da ANP já baixados:
    série mensal (somando as instalações), acumulados, primeiro e último mês com produção e
    as zonas. `situacao`: "ok" | "campo_sem_poco" (o campo foi baixado, o poço não aparece) |
    "campo_nao_baixado" | "sem_campo"."""
    soma = ", ".join(f"SUM({k}) AS {k}" for k in VOLUMES_POCO)
    with banco.conexao() as c:
        meses = [dict(r) for r in c.execute(
            f"SELECT periodo, {soma} FROM producao_poco WHERE poco_id = ? GROUP BY periodo ORDER BY periodo",
            (poco_id,))]
        campos = [r[0] for r in c.execute("SELECT DISTINCT campo FROM producao_poco WHERE poco_id = ?", (poco_id,))]
        zonas = [dict(r) for r in c.execute(
            "SELECT zona, MIN(periodo) AS de, MAX(periodo) AS ate, SUM(oleo_m3) AS oleo_m3, "
            "SUM(COALESCE(gas_assoc_mil_m3, 0) + COALESCE(gas_nassoc_mil_m3, 0)) AS gas_mil_m3, SUM(agua_m3) AS agua_m3 "
            "FROM producao_zona WHERE poco_id = ? GROUP BY zona ORDER BY oleo_m3 DESC", (poco_id,))]
    if not meses:
        if not campo:
            situacao = "sem_campo"
        else:
            situacao = "campo_sem_poco" if campo_guardado(banco, campo) or _tem_producao(banco, campo) else "campo_nao_baixado"
        return {"situacao": situacao, "campo": campo or "", "meses": [], "zonas": zonas}

    def total(k):
        v = [m[k] for m in meses if m[k] is not None]
        return round(sum(v), 3) if v else None
    prod = [m for m in meses if (m["oleo_m3"] or 0) + (m["condensado_m3"] or 0) + (m["gas_assoc_mil_m3"] or 0)
            + (m["gas_nassoc_mil_m3"] or 0) > 0]
    inj = [m for m in meses if any((m[k] or 0) > 0 for k in VOLUMES_POCO if k.startswith("inj_"))]
    acum = {k: total(k) for k in VOLUMES_POCO}
    gas = sum(v for v in (acum["gas_assoc_mil_m3"], acum["gas_nassoc_mil_m3"]) if v) or None
    return {"situacao": "ok", "campo": campo or (campos[0] if campos else ""), "campos": campos,
            "de": meses[0]["periodo"], "ate": meses[-1]["periodo"], "n_meses": len(meses),
            "primeira_producao": prod[0]["periodo"] if prod else None,
            "ultima_producao": prod[-1]["periodo"] if prod else None,
            "injetor": bool(inj), "acumulado": {**acum, "gas_total_mil_m3": gas},
            "ultimo_mes": meses[-1], "meses": meses, "zonas": zonas}


def acumulado_dos_pocos(banco: Banco, pocos: list[str]) -> dict[str, dict]:
    """{poço: {oleo_m3 (com o condensado), agua_m3, gas_mil_m3, de, ate}} dos meses já baixados. Poço sem registro não entra."""
    out: dict[str, dict] = {}
    with banco.conexao() as c:
        for i in range(0, len(pocos), 500):
            parte = pocos[i:i + 500]
            for r in c.execute(
                    "SELECT poco_id, MIN(periodo) AS de, MAX(periodo) AS ate, "
                    "SUM(COALESCE(oleo_m3, 0) + COALESCE(condensado_m3, 0)) AS oleo_m3, SUM(COALESCE(agua_m3, 0)) AS agua_m3, "
                    "SUM(COALESCE(gas_assoc_mil_m3, 0) + COALESCE(gas_nassoc_mil_m3, 0)) AS gas_mil_m3 "
                    f"FROM producao_poco WHERE poco_id IN ({', '.join('?' * len(parte))}) GROUP BY poco_id", parte):
                d = dict(r)
                out[d.pop("poco_id")] = d
    return out


def _tem_producao(banco: Banco, campo: str) -> bool:
    with banco.conexao() as c:
        return c.execute("SELECT 1 FROM producao_poco WHERE campo = ? LIMIT 1", (chave_campo(campo),)).fetchone() is not None


def linhas_csv(banco: Banco, campo: str) -> tuple[list[str], list[list]]:
    cols = ["poco_anp", "poco_id", "periodo", "instalacao", *VOLUMES_POCO, "arquivo"]
    with banco.conexao() as c:
        rows = [list(r) for r in c.execute(
            f"SELECT {', '.join(cols)} FROM producao_poco WHERE campo = ? ORDER BY periodo, poco_anp",
            (chave_campo(campo),))]
    return cols, rows


def linhas_csv_zona(banco: Banco, campo: str) -> tuple[list[str], list[list]]:
    cols = ["zona", "poco_anp", "poco_id", "periodo", *VOLUMES_ZONA, "arquivo"]
    with banco.conexao() as c:
        rows = [list(r) for r in c.execute(
            f"SELECT {', '.join(cols)} FROM producao_zona WHERE campo = ? ORDER BY periodo, zona, poco_anp",
            (chave_campo(campo),))]
    return cols, rows


# ====================================================================== download
# De quanto em quanto tempo o SIAPP pergunta à ANP se um arquivo já baixado mudou (a ANP corrige dados mantendo o nome).
DIAS_CONFERIR_RECENTE = 1       # arquivo do ano corrente ou do anterior
DIAS_CONFERIR_ANTIGO = 30


def _recente(url: str) -> bool:
    anos = [int(a) for a in re.findall(r"(?:19|20)\d{2}", url.rsplit("/", 1)[-1])]
    return bool(anos) and max(anos) >= date.today().year - 1


def _data_http(texto: str | None) -> float | None:
    try:
        return parsedate_to_datetime(texto).timestamp() if texto else None
    except (TypeError, ValueError):
        return None


class Baixador:
    """Baixa da ANP com cópia local compactada (um arquivo nacional serve para todos os campos). Com `pasta_comum` (o
    acervo comum do computador), a cópia fica lá e serve a todos os projetos; a que já estava no projeto vai para lá."""

    def __init__(self, pasta_projeto: str, sessao=None, progresso=None, cancelar=None, timeout: float = 120,
                 pasta_comum: str | None = None):
        import requests
        self.pasta_do_projeto = os.path.join(pasta_projeto, PASTA_CACHE)
        self.pasta = os.path.join(pasta_comum, PASTA_CACHE) if pasta_comum else self.pasta_do_projeto
        self.sessao = sessao or requests.Session()
        self.progresso = progresso or (lambda texto: None)
        self.cancelar = cancelar or (lambda: False)
        self.timeout = timeout
        self.baixados_bytes = 0

    def _checar(self):
        if self.cancelar():
            raise Cancelado()

    def texto(self, url: str) -> str:
        return decodificar(self.bytes(url, guardar=False))

    # --------------------------------------------------------------- a cópia local
    def _copia(self, nome: str) -> str | None:
        """Caminho da cópia local. A que está só na pasta do projeto (até a 1.8) passa para a pasta comum."""
        comum, antiga = os.path.join(self.pasta, nome), os.path.join(self.pasta_do_projeto, nome)
        if os.path.isfile(comum):
            return comum
        if not os.path.isfile(antiga):
            return None
        try:
            os.makedirs(self.pasta, exist_ok=True)
            shutil.move(antiga, comum)
            return comum
        except OSError:
            return antiga

    @staticmethod
    def _ler_copia(caminho: str) -> bytes | None:
        try:
            with gzip.open(caminho, "rb") as f:
                return f.read()
        except (OSError, EOFError, zlib.error):   # cópia estragada: baixa de novo
            return None

    @staticmethod
    def _ficha_da_copia(caminho: str) -> dict:
        """O que se sabe da cópia: o que a ANP disse dela ao baixar e quando foi conferida pela última vez."""
        d = ler_json(caminho + ".json", {})
        d = d if isinstance(d, dict) else {}
        if not isinstance(d.get("conferido"), (int, float)):
            d["conferido"] = os.path.getmtime(caminho)
        return d

    @staticmethod
    def _igual(headers, ficha: dict, tamanho: int) -> bool | None:
        """O arquivo da ANP é o mesmo da cópia? None quando a resposta não permite saber."""
        h = {str(k).lower(): v for k, v in (headers or {}).items()}
        if h.get("etag") and ficha.get("etag"):
            return h["etag"] == ficha["etag"]
        mudou = _data_http(h.get("last-modified"))
        if mudou is not None:
            return mudou <= (_data_http(ficha.get("last_modified")) or ficha["conferido"])
        if h.get("content-length") and not h.get("content-encoding"):
            return str(h["content-length"]) == str(tamanho)
        return None

    def bytes(self, url: str, guardar: bool = True, rotulo: str = "") -> bytes:
        """Conteúdo de `url`. Com `guardar`, vale a cópia local; de tempos em tempos o SIAPP pergunta à ANP se o arquivo
        mudou e só então baixa de novo. Sem resposta da ANP, a cópia continua valendo."""
        import requests
        nome = re.sub(r"[^A-Za-z0-9._-]+", "_", url.split("/arquivos/")[-1].split("/assuntos/")[-1])[-150:] + ".gz"
        copia = self._copia(nome) if guardar else None
        guardado = self._ler_copia(copia) if copia else None
        cabecalhos, ficha = dict(AGENTE), {}
        if guardado is not None:
            ficha = self._ficha_da_copia(copia)
            dias = DIAS_CONFERIR_RECENTE if _recente(url) else DIAS_CONFERIR_ANTIGO
            if time.time() - ficha["conferido"] < dias * 86400:
                return guardado
            if ficha.get("etag"):
                cabecalhos["If-None-Match"] = ficha["etag"]
            cabecalhos["If-Modified-Since"] = ficha.get("last_modified") or formatdate(ficha["conferido"], usegmt=True)
        self._checar()
        try:
            r = self.sessao.get(url, timeout=(30, self.timeout), headers=cabecalhos, stream=True)
        except requests.exceptions.RequestException as e:
            if guardado is not None:
                return guardado
            raise ErroProducao(f"Sem conexão com a ANP ({type(e).__name__}). Tente de novo mais tarde.") from e
        if guardado is not None:
            igual = True if r.status_code == 304 else \
                self._igual(r.headers, ficha, len(guardado)) if r.status_code == 200 else None
            if igual is None and (r.status_code != 200 or not _recente(url)):
                igual = True                      # sem como saber: a cópia vale (nos anos recentes, baixa de novo)
                conferido = False
            else:
                conferido = bool(igual)
            if igual:
                r.close()
                if conferido:
                    self._anotar(copia, {**ficha, "conferido": time.time()})
                return guardado
        if r.status_code != 200:
            raise ErroProducao(f"A ANP respondeu HTTP {r.status_code} para {url}")
        partes, n = [], 0
        try:
            for bloco in r.iter_content(1 << 16):
                self._checar()
                partes.append(bloco)
                n += len(bloco)
                if rotulo and n % (1 << 20) < (1 << 16):
                    self.progresso(f"{rotulo} ({n / 1e6:.0f} MB)")
        except requests.exceptions.RequestException as e:
            if guardado is not None:
                return guardado
            raise ErroProducao(f"O download da ANP foi interrompido ({type(e).__name__}).") from e
        dados = b"".join(partes)
        self.baixados_bytes += len(dados)
        if guardar:
            os.makedirs(self.pasta, exist_ok=True)
            cache = os.path.join(self.pasta, nome)
            tmp = f"{cache}.{os.getpid()}.tmp"
            with gzip.open(tmp, "wb", compresslevel=6) as f:
                f.write(dados)
            os.replace(tmp, cache)
            h = {str(k).lower(): v for k, v in (r.headers or {}).items()}
            self._anotar(cache, {"etag": h.get("etag"), "last_modified": h.get("last-modified"), "conferido": time.time()})
        return dados

    @staticmethod
    def _anotar(copia: str, ficha: dict) -> None:
        try:
            salvar_json(copia + ".json", ficha)
        except OSError:
            pass                                  # sem a ficha, a cópia é conferida de novo na próxima vez


def _juntar_anos(antes: list | None, novo: list[int]) -> list[int]:
    """Anos com todos os arquivos por poço lidos, num trecho só: junta o de antes com o novo se eles se encostam;
    senão fica o maior. Serve para saber se um mês sem linha é "sem registro na ANP" ou "arquivo que não foi baixado"."""
    if not antes:
        return novo
    if novo[0] <= antes[1] + 1 and antes[0] <= novo[1] + 1:
        return [min(antes[0], novo[0]), max(antes[1], novo[1])]
    return max(antes, novo, key=lambda p: p[1] - p[0])


def _marcar_origem(ficha: dict, tipo: str, anos: Iterable[int], sha256: str | None = None) -> dict:
    """De onde veio cada ano do campo: `copia` (o arquivo da cópia da Comunidade) ou `anp_em` (quando veio direto da
    ANP). É por aí que `pendencias` sabe o que mudou. Devolve as duas partes para `guardar_campo`."""
    partes = {k: {t: dict((ficha.get(k) or {}).get(t) or {}) for t in mcp.TIPOS} for k in ("copia", "anp_em")}
    for ano in anos:
        partes["copia"][tipo].pop(str(ano), None)
        partes["anp_em"][tipo].pop(str(ano), None)
        if sha256:
            partes["copia"][tipo][str(ano)] = sha256[:16]
        else:
            partes["anp_em"][tipo][str(ano)] = agora()
    return partes


def _anotar_origem(banco: Banco, campo: str, tipo: str, anos: Iterable[int], sha256: str | None = None) -> None:
    guardar_campo(banco, campo, **_marcar_origem(campo_guardado(banco, campo) or {}, tipo, anos, sha256))


def _campo_conhecido(banco: Banco, campo: str) -> bool:
    """O campo já está guardado ou aparece no cadastro de poços (para conferir o nome quando a ANP não responde)."""
    if campo_guardado(banco, campo):
        return True
    with banco.leitura() as c:
        return chave_campo(campo) in {chave_campo(r[0]) for r in c.execute(
            "SELECT DISTINCT campo FROM pocos WHERE campo IS NOT NULL")}


LEITORES = {"poco": (ler_producao_poco, guardar_poco), "zona": (ler_producao_zona, guardar_zona)}


def _baixar_da_copia(banco: Banco, campo: str, copia: mcp.CopiaANP, tipo: str, anos: set[int], feito: dict, prog) -> set[int]:
    """Traz os anos do campo que a cópia da Comunidade tem. Devolve os que ficaram para a ANP."""
    itens = {i["ano"]: i for i in copia.arquivos(tipo) if i["ano"] in anos}
    ultimo = max((i["ano"] for i in copia.arquivos(tipo)), default=0)
    if copia.parada():                                   # o robô parou: o que é recente vem da ANP
        itens = {a: i for a, i in itens.items() if a < date.today().year - 1}
        restam = anos - set(itens)
    else:                                                # ano mais novo que a cópia: a ANP também ainda não publicou
        restam = {a for a in anos - set(itens) if a <= ultimo}
    ler, guardar = LEITORES[tipo]
    for k, (ano, item) in enumerate(sorted(itens.items()), 1):
        rot = f"Produção {'por zona' if tipo == 'zona' else 'por poço'}, {ano} (arquivo {k} de {len(itens)})"
        prog(rot)
        try:
            linhas = ler(copia.bytes(item, rot), campo)
        except (mcp.ErroCopia, ErroProducao):
            restam.add(ano)
            continue
        feito["linhas_" + tipo] += guardar(banco, campo, linhas, item["arquivo"], item["meses"])
        _anotar_origem(banco, campo, tipo, [ano], item["sha256"])
        feito["arquivos"] += 1
        feito["da_copia"] += 1
    return restam


def baixar(banco: Banco, pasta_projeto: str, campo: str, *, ano_ini: int | None = None, ano_fim: int | None = None,
           zona: bool = True, pd: bool = True, progresso=None, cancelar=None, sessao=None,
           pasta_comum: str | None = None) -> dict:
    """Traz tudo do campo para o banco do projeto: ficha e polígono, PD, produção por poço no
    período e por zona. Volta o que foi feito (arquivos, linhas, avisos). `pasta_comum`: o acervo comum do
    computador, onde fica a cópia dos arquivos nacionais. A produção vem da cópia mensal da Comunidade; o que ela não
    tiver, da ANP. A ficha, o polígono e o PD vêm sempre da ANP."""
    prog = progresso or (lambda t: None)
    bx = Baixador(pasta_projeto, sessao=sessao, progresso=prog, cancelar=cancelar, pasta_comum=pasta_comum)
    copia = mcp.CopiaANP(pasta_comum or pasta_projeto, sessao=sessao, progresso=prog, cancelar=cancelar)
    avisos: list[str] = []
    feito = {"campo": campo, "arquivos": 0, "da_copia": 0, "linhas_poco": 0, "linhas_zona": 0, "avisos": avisos}
    prog("Procurando a cópia mais nova dos dados da ANP…")
    try:
        feito["copia_de"] = mcp.data_da_copia(copia.indice())
    except mcp.ErroCopia:
        copia = None
    # ficha do campo (ambiente, início da produção) e polígono
    prog("Ficha dos campos da ANP…")
    ficha, poligono = None, []
    try:
        fichas = {f["chave"]: f for f in ler_campos(bx.bytes(URL_CAMPOS, guardar=False))}
        ficha = fichas.get(chave_campo(campo))
        if not ficha and fichas:
            raise LookupError
        poligono = ler_vertices(bx.bytes(URL_VERTICES, guardar=False), campo)
    except LookupError:
        raise ErroProducao(f"O campo {campo} não está na lista de campos da ANP (extracao-campo.csv).") from None
    except ErroProducao as e:
        if not ficha and (copia is None or not _campo_conhecido(banco, campo)):     # nem a cópia nem a ANP
            raise
        avisos.append(f"{'Polígono' if ficha else 'Ficha e polígono'} do campo: {e}")
    antes = campo_guardado(banco, campo) or {}
    guardar_campo(banco, campo, ficha=ficha, poligono=poligono or None, nome=ficha["nome"] if ficha else antes.get("nome"))
    ficha = ficha or antes.get("ficha") or {}
    ambiente = "" if not ficha.get("ambiente") else "mar" if ficha["ambiente"].lower().startswith("mar") else "terra"
    m = re.search(r"(19|20)\d{2}", ficha.get("inicio_producao") or "")
    inicio = int(m.group(0)) if m else 1941
    hoje = date.today().year
    ano_ini = max(inicio, ano_ini or inicio)
    ano_fim = min(hoje, ano_fim or hoje)
    feito.update(ambiente=ambiente, ano_ini=ano_ini, ano_fim=ano_fim)
    # sumário do PD
    if pd:
        try:
            prog("Sumário do Plano de Desenvolvimento…")
            url = url_pd(bx.texto(PAGINA_PD), campo)
            if url:
                info = ler_pd(bx.bytes(url))
                info["url"] = url
                guardar_campo(banco, campo, pd=info)
                feito["pd"] = True
            else:
                avisos.append("Sem sumário do Plano de Desenvolvimento publicado para este campo.")
        except ErroProducao as e:
            avisos.append(f"Sumário do PD: {e}")
    # produção por poço e por zona: primeiro a cópia da Comunidade
    restam = {"poco": set(range(ano_ini, ano_fim + 1)),
              "zona": set(range(max(ano_ini, ZONA_DESDE), ano_fim + 1)) if zona else set()}
    pedidos = {t: bool(a) for t, a in restam.items()}
    if copia is not None:
        for tipo in mcp.TIPOS:
            if restam[tipo]:
                restam[tipo] = _baixar_da_copia(banco, campo, copia, tipo, restam[tipo], feito, prog)
    faltaram: list[str] = []
    poco_falhou = False
    if any(restam.values()):
        poco_falhou = _baixar_da_anp(banco, campo, bx, ambiente, restam, feito, faltaram, prog)
    feito["mb_baixados"] = round((bx.baixados_bytes + (copia.baixados_bytes if copia else 0)) / 1e6, 1)
    feito["faltaram"] = faltaram
    # com arquivo faltando, a data da última vez que veio tudo não muda (o Acervo pede de novo)
    if not poco_falhou and pedidos["poco"] and feito["arquivos"]:
        lidos = (campo_guardado(banco, campo) or {}).get("anos_lidos")
        guardar_campo(banco, campo, anos_lidos=_juntar_anos(lidos, [ano_ini, ano_fim]))
    guardar_campo(banco, campo, periodo_pedido=[ano_ini, ano_fim], faltaram=faltaram, zona_pedida=pedidos["zona"] or None,
                  baixado_em=None if faltaram else agora())
    return feito


def _baixar_da_anp(banco: Banco, campo: str, bx: Baixador, ambiente: str, restam: dict[str, set[int]], feito: dict,
                   faltaram: list[str], prog) -> bool:
    """Os anos de `restam` pelo site da ANP. Devolve se algum arquivo por poço falhou."""
    avisos = feito["avisos"]
    prog("Lista de arquivos de produção da ANP…")
    try:
        arquivos = arquivos_producao(bx.texto(PAGINA_PRODUCAO))
        if not arquivos:
            raise ErroProducao("A página de dados abertos da ANP mudou: não achei os arquivos de produção.")
    except ErroProducao as e:
        if not feito["arquivos"]:
            raise
        for tipo, anos in restam.items():
            faltaram += [f"{'por zona' if tipo == 'zona' else 'por poço'} {a}" for a in sorted(anos)]
        avisos.append(f"Faltou a produção de {', '.join(faltaram)}: {e}")
        return bool(restam["poco"])
    fila = [(t, a) for t, anos in restam.items() if anos
            for a in escolher(arquivos, t, ambiente, min(anos), max(anos))
            if anos & set(range(a["ano_ini"], a["ano_fim"] + 1))]
    vieram = {t: set() for t in restam}
    falharam = {t: set() for t in restam}
    for k, (tipo, a) in enumerate(fila, 1):
        rot = f"Produção {'por zona' if tipo == 'zona' else 'por poço'} — arquivo {k} de {len(fila)} ({a['rotulo'] or a['ano_ini']})"
        prog(rot)
        nome = a["url"].rsplit("/", 1)[-1]
        anos = restam[tipo] & set(range(a["ano_ini"], a["ano_fim"] + 1))
        ler, guardar = LEITORES[tipo]
        try:
            linhas = ler(bx.bytes(a["url"], rotulo=rot), campo)
        except ErroProducao as e:
            avisos.append(f"{nome}: {e}")
            faltaram.append(nome)
            falharam[tipo] |= anos
            continue
        linhas = [r for r in linhas if int(r["periodo"][:4]) in anos]
        feito["linhas_" + tipo] += guardar(banco, campo, linhas, nome)
        feito["arquivos"] += 1
        vieram[tipo] |= anos
    for tipo in restam:
        _anotar_origem(banco, campo, tipo, vieram[tipo] - falharam[tipo])
    return bool(falharam["poco"])


# ====================================================================== o que mudou na cópia (atualização automática)
def _trechos(anos: set[int]) -> list[list[int]]:
    """{1990, 1991, 2024} → [[1990, 1991], [2024, 2024]]."""
    out: list[list[int]] = []
    for a in sorted(anos):
        if out and a == out[-1][1] + 1:
            out[-1][1] = a
        else:
            out.append([a, a])
    return out


def pendencias(banco: Banco, indice: dict) -> dict[str, dict]:
    """Campos do projeto com algum ano mudado na cópia da Comunidade: {chave: {"nome", "poco": [anos], "zona": [anos],
    "trechos": [[de, até], …]}}. Só os campos e os anos que o projeto já tem; quem baixou até o ano corrente ganha também os
    anos novos. O ano baixado direto da ANP depois da cópia não volta para trás."""
    gerado = mcp.quando(indice["gerado_em"])
    tem: dict[str, dict[str, set[int]]] = {}
    with banco.leitura() as c:
        fichas = {r["chave"]: (r["nome"], json.loads(r["dados"] or "{}"), r["atualizado_em"] or "")
                  for r in c.execute("SELECT chave, nome, dados, atualizado_em FROM campos_anp")}
        for t in mcp.TIPOS:
            for r in c.execute(f"SELECT DISTINCT campo, substr(periodo, 1, 4) FROM producao_{t}"):
                tem.setdefault(r[0], {}).setdefault(t, set()).add(int(r[1]))
    out = {}
    for chave, (nome, d, atualizado) in fichas.items():
        do_poco = tem.get(chave, {}).get("poco", set())
        anos = set(do_poco)
        for p in (d.get("periodo_pedido"), d.get("anos_lidos")):
            anos |= set(range(p[0], p[1] + 1)) if p else set()
        if not anos:                                     # só a ficha ou o PD: a produção nunca foi pedida
            continue
        ate = max(anos)
        baixado = int((d.get("baixado_em") or atualizado or "0")[:4])
        if ate >= (baixado if d.get("periodo_pedido") else baixado - 1):      # ia até o ano corrente: segue até hoje
            anos |= set(range(ate, max(indice["poco"], default=ate) + 1))
        reg = {"nome": nome or chave, "trechos": _trechos(anos)}
        for t in mcp.TIPOS:
            if t == "zona" and not (d.get("zona_pedida") or tem.get(chave, {}).get("zona")):
                reg[t] = []
                continue
            copia, anp = (d.get("copia") or {}).get(t) or {}, (d.get("anp_em") or {}).get(t) or {}
            reg[t] = [a for a, item in sorted(indice[t].items())
                      if a in anos and copia.get(str(a)) != item["sha256"][:16]
                      and not mcp.quando(anp.get(str(a))) > gerado]
        if reg["poco"] or reg["zona"]:
            out[chave] = reg
    return out


def atualizar_campos(banco: Banco, copia: mcp.CopiaANP, pend: dict[str, dict], progresso=None) -> dict:
    """Traz da cópia o que `pendencias` apontou; cada arquivo é lido uma vez para todos os campos. O arquivo que falhar
    continua pendente para a próxima vez. Devolve {"campos": [nomes completos], "falhas": [mensagens]}."""
    prog = progresso or (lambda t: None)
    fila = sorted({(t, a) for reg in pend.values() for t in mcp.TIPOS for a in reg[t]}, key=lambda x: (x[0], -x[1]))
    falhas, com_falha = [], set()
    for k, (tipo, ano) in enumerate(fila, 1):
        chaves = [c for c, reg in pend.items() if ano in reg[tipo]]
        item = copia.indice()[tipo][ano]
        prog(f"Produção da ANP: arquivo {k} de {len(fila)}")
        ler, guardar = LEITORES[tipo]
        try:
            linhas = ler(copia.bytes(item), chaves)
        except (mcp.ErroCopia, ErroProducao) as e:
            falhas.append(f"{item['arquivo']}: {e}")
            com_falha.update(chaves)
            continue
        por_campo: dict[str, list[dict]] = {}
        for r in linhas:
            por_campo.setdefault(chave_campo(r["campo"]), []).append(r)
        for chave in chaves:
            guardar(banco, chave, por_campo.get(chave, []), item["arquivo"], item["meses"])
            _anotar_origem(banco, chave, tipo, [ano], item["sha256"])
    feitos = []
    for chave, reg in pend.items():
        if chave in com_falha:
            continue
        lidos = (campo_guardado(banco, chave) or {}).get("anos_lidos")
        for trecho in reg["trechos"]:
            lidos = _juntar_anos(lidos, trecho)
        guardar_campo(banco, chave, periodo_pedido=reg["trechos"][-1], anos_lidos=lidos, faltaram=[], baixado_em=agora())
        feitos.append(reg["nome"])
    return {"campos": feitos, "falhas": falhas}
