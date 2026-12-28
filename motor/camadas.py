"""Camadas geográficas de fora do REATE: gasodutos, campos, blocos, termelétricas, portos…

Três fontes públicas, todas em SIRGAS 2000 geográfico (EPSG 4674):

- **IBGE — BC250** (Base Cartográfica Contínua 1:250.000, versão mais recente): um zip
  nacional de ~800 MB com todas as camadas. O SIAPP lê só o índice do zip e baixa só as
  camadas escolhidas (pedidos HTTP com *Range*: o duto inteiro são ~100 KB, não 800 MB);
- **EPE — WebMap** (serviço ArcGIS da Empresa de Pesquisa Energética): gasodutos de
  transporte, de escoamento e de distribuição com diâmetro, operador e situação, UPGNs,
  city gates, estações de compressão, terminais de GNL, termelétricas fósseis. Os dutos do
  IBGE são poucos (111 trechos em 2025, sem o Nordestão nem o Gasfor); os da EPE vêm da
  relação de dutos da ANP;
- **ANP** (dados georreferenciados das bacias): campos de produção, blocos exploratórios e, desde a 2.3, onde
  existem levantamentos sísmicos 2D e 3D e não sísmicos.

Cada camada fica em `sig/<fonte>/<camada>.geojson` (para o mapa e o QGIS) e, quando veio
como shapefile, também o shapefile original em `sig/<fonte>/<camada>/`. Um índice
(`sig/camadas.json`) diz de onde veio cada uma, quando e quantas feições tem. Este módulo
só traz e guarda; desenhar no mapa e medir distâncias ficam para depois.

Desde a 2.0, "minhas camadas": um arquivo seu (KML/KMZ do Google Earth, shapefile ou GeoJSON), em
graus ou em UTM, vira uma camada em `sig/minhas/`, com o tema, a cor e a marca de dado restrito que
você escolher. As marcações feitas no mapa ficam em `motor/marcacoes.py`.
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import struct
import zipfile
import zlib

import numpy as np

from . import seguranca, utm
from .banco import agora
from .producao import AGENTE, links

PASTA_SIG = "sig"
IBGE_BC250 = "https://geoftp.ibge.gov.br/cartas_e_mapas/bases_cartograficas_continuas/bc250/"
EPE_SERVICO = "https://gisepeprd2.epe.gov.br/arcgis/rest/services/WMS_Webmap_EPE_Data/MapServer/"
ANP_GEO = ("https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/"
           "arquivos-dados-georreferenciados-das-bacias-sedimentares-brasileiras/")
EPE_PAGINA = 1000
EPE_REST = "https://gisepeprd2.epe.gov.br/arcgis/rest/services/"
EPE_LOTE_IDS = 500

# id, fonte, onde, nome, tipo, padrão (marcada), descrição
CATALOGO = [
    # EPE — infraestrutura de gás (o mais completo para a distância ao gasoduto)
    {"id": "epe_gasodutos_transporte", "fonte": "EPE", "camada": 55, "nome": "Gasodutos de transporte",
     "tipo": "linha", "padrao": True, "desc": "Malha de transporte (Nordestão, Gasfor, GASBOL…): diâmetro, pressão, transportadora"},
    {"id": "epe_dutos_escoamento", "fonte": "EPE", "camada": 54, "nome": "Dutos de escoamento da produção",
     "tipo": "linha", "padrao": True, "desc": "Dos campos às estações e UPGNs (relação de dutos da ANP): diâmetro, fluido, origem e destino"},
    {"id": "epe_gasodutos_distribuicao", "fonte": "EPE", "camada": 56, "nome": "Gasodutos de distribuição",
     "tipo": "linha", "padrao": False, "desc": "Redes das distribuidoras estaduais (Potigás, Algás…)"},
    {"id": "epe_upgn", "fonte": "EPE", "camada": 51, "nome": "UPGNs (processamento de gás)", "tipo": "ponto",
     "padrao": True, "desc": "Unidades de processamento de gás natural: capacidade (MMm³/d), situação"},
    {"id": "epe_compressao", "fonte": "EPE", "camada": 52, "nome": "Estações de compressão", "tipo": "ponto",
     "padrao": False, "desc": "Estações de compressão da malha de transporte"},
    {"id": "epe_citygates", "fonte": "EPE", "camada": 53, "nome": "City gates", "tipo": "ponto", "padrao": False,
     "desc": "Pontos de entrega do gás às distribuidoras e grandes consumidores"},
    {"id": "epe_terminais_gnl", "fonte": "EPE", "camada": 50, "nome": "Terminais de GNL", "tipo": "ponto",
     "padrao": False, "desc": "Terminais de regaseificação"},
    {"id": "epe_termeletricas_fosseis", "fonte": "EPE", "camada": 20, "nome": "Termelétricas fósseis (existentes)",
     "tipo": "ponto", "padrao": True, "desc": "Fontes estacionárias de CO₂: potência, combustível, proprietário"},
    # EPE — hidrogênio de baixo carbono (mapa de projetos; o SIAPP usa a edição mais recente publicada)
    {"id": "epe_h2_projetos", "fonte": "EPE", "servico": "SEE/H2_PROJETOS_*", "camada": 0,
     "nome": "Hidrogênio verde: unidades e projetos", "tipo": "ponto", "padrao": True,
     "desc": "Plantas piloto, P&D e projetos de H₂ verde e amônia (Pecém, Suape, Açu…): capacidade (t/ano), "
             "finalidade, estágio (piloto, MoU, pré-contrato), investimento (R$ milhões)"},
    # ANP
    {"id": "anp_campos_producao", "fonte": "ANP", "arquivo": "campos-producao.zip", "nome": "Campos de produção",
     "tipo": "poligono", "padrao": True, "desc": "Polígonos dos campos: operador, fluido principal, etapa, início da produção"},
    {"id": "anp_blocos_exploratorios", "fonte": "ANP", "arquivo": "blocos-exploratorios.zip",
     "nome": "Blocos exploratórios sob contrato", "tipo": "poligono", "padrao": True,
     "desc": "Blocos em fase de exploração: operador, rodada, área"},
    # IBGE — BC250
    {"id": "ibge_dutos", "fonte": "IBGE", "shp": "dut_trecho_duto_l", "nome": "Dutos (BC250)", "tipo": "linha",
     "padrao": True, "desc": "Gasodutos, oleodutos e minerodutos da base 1:250.000 (incompleta para gás: use a EPE)"},
    {"id": "ibge_termeletricas", "fonte": "IBGE", "shp": "enc_termeletrica_p", "nome": "Termelétricas (BC250)",
     "tipo": "ponto", "padrao": True, "desc": "Usinas termelétricas: potência e combustível"},
    {"id": "ibge_linhas_transmissao", "fonte": "IBGE", "shp": "enc_trecho_energia_l", "nome": "Linhas de transmissão",
     "tipo": "linha", "padrao": False, "desc": "Trechos de energia elétrica"},
    {"id": "ibge_subestacoes", "fonte": "IBGE", "shp": "enc_subest_transm_distrib_energia_eletrica_p",
     "nome": "Subestações", "tipo": "ponto", "padrao": False, "desc": "Subestações de transmissão e distribuição"},
    {"id": "ibge_portos", "fonte": "IBGE", "shp": "hdv_complexo_portuario_p", "nome": "Portos", "tipo": "ponto",
     "padrao": True, "desc": "Complexos portuários (logística de CO₂ e H₂)"},
    {"id": "ibge_cidades", "fonte": "IBGE", "shp": "lml_cidade_p", "nome": "Cidades (sedes municipais)",
     "tipo": "ponto", "padrao": True, "desc": "Sedes dos municípios"},
    {"id": "ibge_estados", "fonte": "IBGE", "shp": "lml_unidade_federacao_a", "nome": "Estados", "tipo": "poligono",
     "padrao": False, "desc": "Limites das unidades da federação (~7 MB)"},
    {"id": "ibge_ferrovias", "fonte": "IBGE", "shp": "fer_trecho_ferroviario_l", "nome": "Ferrovias", "tipo": "linha",
     "padrao": False, "desc": "Trechos ferroviários (~2 MB)"},
    {"id": "ibge_rodovias", "fonte": "IBGE", "shp": "rod_trecho_rodoviario_l", "nome": "Rodovias", "tipo": "linha",
     "padrao": False, "desc": "Trechos rodoviários (~45 MB)"},
]
# Restrições ambientais (0.52): UCs federais do ICMBio e Terras Indígenas (importadas por você).
CATALOGO += [
    {"id": "icmbio_ucs", "fonte": "ICMBio", "wfs": "ICMBio:limiteucsfederais_a", "tipo": "poligono", "padrao": False,
     "nome": "Unidades de Conservação federais (ICMBio)",
     "desc": "Limites das UCs federais (só as federais: UCs estaduais e municipais não estão aqui). Pode passar de 20 MB"},
    {"id": "terras_indigenas", "fonte": "Importada", "tipo": "poligono", "padrao": False,
     "nome": "Terras indígenas (FUNAI) — você importa o arquivo",
     "desc": "O servidor de mapas da FUNAI não abriu com certificado válido: baixe o shapefile (zip) ou GeoJSON no "
             "site da FUNAI e use “Importar terras indígenas…”"},
]
# Falhas mapeadas e geofísica (2.2), de qualquer bacia. `colunas`: campo da fonte → nome guardado; os outros campos saem.
# `juntar`: a fonte entrega a mesma falha em pedaços. `escala`: a do mapa de origem.
CATALOGO += [
    {"id": "sgb_falhas", "fonte": "SGB", "arcgis": "geologia/Estruturas_GIS_Brasil_2004/MapServer/", "camada": 0,
     "onde": "TIPO_ESTRU LIKE 'Falha%'", "nome": "Falhas do Brasil (SGB, 1:1.000.000)", "tipo": "linha", "padrao": False,
     "tema": "geologia", "escala": 1_000_000, "juntar": True,
     "colunas": {"NMESTRUTUR": "nome", "TIPO_ESTRU": "tipo", "SENTIDO_DE": "sentido", "MERGULHO": "mergulho", "ORIGEM": "província"},
     "desc": "Falhas e fraturas do mapa geológico do Brasil, com as encobertas e as interpretadas por geofísica. Traço regional"},
    {"id": "ibge_falhas", "fonte": "IBGE", "wfs": "CREN:brasil_geol_falha", "nome": "Falhas (IBGE, 1:250.000)", "tipo": "linha",
     "padrao": False, "tema": "geologia", "escala": 250_000, "juntar": True,
     "colunas": {"nm_falha": "nome", "lineamento": "lineamento", "classif": "tipo", "forma": "traçado", "sentido": "sentido",
                 "estm_merg": "mergulho", "pos_bloco": "bloco"},
     "desc": "Falhas do mapeamento geológico do IBGE, com mais detalhe que as do SGB. Arquivo de uns 35 MB"},
    {"id": "sgb_gravimetria", "fonte": "SGB", "arcgis": "geofisica/gravimetria/MapServer/", "camada": 0,
     "nome": "Gravimetria: anomalia Bouguer (SGB)", "tipo": "ponto", "padrao": False,
     "colunas": {"anom_bougu": "bouguer_mGal", "anom_ar_li": "ar_livre_mGal", "gravidade": "gravidade_mGal", "alt_ortome": "altitude_m"},
     "desc": "Estações medidas em terra; em algumas bacias há poucas ou nenhuma. Uma mudança brusca de valor pode indicar falha ou borda de bacia"},
    {"id": "sgb_aerogeofisica", "fonte": "SGB", "arcgis": "geofisica/aerogeofisica/MapServer/", "camada": 0,
     "nome": "Áreas com levantamento aerogeofísico (SGB)", "tipo": "poligono", "padrao": False,
     "colunas": {"TITULO": "nome", "METODOS": "métodos", "ANO_CONCLUSAO": "ano", "SITUACAO": "situação",
                 "ESPACAMENTO_LV_M": "espaçamento_m", "ALTURA_VOO_M": "altura_do_voo_m"},
     "desc": "Onde há magnetometria e gamaespectrometria aéreas para pedir ou baixar no SGB. Só o contorno dos projetos"},
]
# Onde existe sísmica (2.3): os programas exploratórios da ANP. `simplificar`: tolerância do traço, em graus (0,0003 = uns 33 m);
# com ela o shapefile original não é guardado (o 2D passa de 100 MB).
_COLUNAS_SISMICA = {"PROJETO": "nome", "CONF": "dados", "TECNOLOGIA": "tecnologia", "CATEGORIA": "categoria", "TIPO_PROC": "processamento",
                    "EAD": "empresa", "OPERADORA": "operadora", "INICIO": "início", "TERM_REAL": "término", "PUB_EM": "publicação",
                    "CAMPO": "campo"}
CATALOGO += [
    {"id": "anp_sismica_2d", "fonte": "ANP", "arquivo": "shapefile-sismica2d.zip", "nome": "Sísmica 2D: onde há linhas",
     "tipo": "linha", "padrao": False, "colunas": _COLUNAS_SISMICA, "simplificar": 0.0003,
     "desc": "O traçado das linhas, por levantamento, com a empresa, o ano e se os dados são públicos. Não traz a sísmica em si. "
             "Baixa uns 90 MB e guarda uns 15 MB"},
    {"id": "anp_sismica_3d", "fonte": "ANP", "arquivo": "shapefile-sismica3d.zip", "nome": "Sísmica 3D: áreas levantadas",
     "tipo": "poligono", "padrao": False, "colunas": _COLUNAS_SISMICA, "simplificar": 0.0003,
     "desc": "O contorno de cada levantamento 3D e de cada reprocessamento, que muitas vezes se sobrepõem. Não traz a sísmica em si. "
             "Baixa uns 25 MB"},
    {"id": "anp_nao_sismicos", "fonte": "ANP", "arquivo": "shapefile-naosismico.zip", "tipo": "poligono", "padrao": False,
     "nome": "Magnetometria, gravimetria e eletromagnéticos: áreas (ANP)", "simplificar": 0.0003,
     "colunas": {"LEVANT": "nome", "CONF": "dados", "TECNOLOGIA": "tecnologia", "EAD": "empresa", "OPERADORA": "operadora"},
     "desc": "O contorno dos levantamentos que não são sísmicos, com o método e se os dados são públicos"},
]
POR_ID = {c["id"]: c for c in CATALOGO}
FONTES = {"IBGE": "IBGE — Base Cartográfica Contínua 1:250.000 (BC250)",
          "EPE": "EPE — WebMap (Empresa de Pesquisa Energética)",
          "ANP": "ANP — dados georreferenciados das bacias sedimentares",
          "SGB": "SGB — Serviço Geológico do Brasil (falhas e geofísica)",
          "ICMBio": "ICMBio — unidades de conservação (via INDE)",
          "Importada": "Arquivos que você importou",
          "Minhas": "Minhas camadas (arquivos seus: Google Earth, shapefile, GeoJSON)"}
SGB_REST = "https://geoportal.sgb.gov.br/server/rest/services/"
WFS = {"IBGE": "https://geoservicos.ibge.gov.br/geoserver/CREN/ows"}
ICMBIO_WFS = "https://geoservicos.inde.gov.br/geoserver/ICMBio/ows"


class ErroCamadas(ValueError):
    pass


# ====================================================================== shapefile
def _encoding_dbf(dbf: bytes, cpg: bytes | None) -> str:
    if cpg:
        nome = cpg.decode("ascii", errors="ignore").strip().lower()
        if nome:
            return {"utf8": "utf-8", "utf-8": "utf-8", "1252": "cp1252", "ansi 1252": "cp1252"}.get(nome, nome)
    ldid = dbf[29] if len(dbf) > 29 else 0
    return {0x57: "cp1252", 0x03: "cp1252", 0x01: "cp437", 0x02: "cp850"}.get(ldid, "")


def ler_dbf(dados: bytes, encoding: str = "", apagados: bool = False) -> list[dict]:
    """Os registros de um .dbf. `apagados`: devolve None no lugar de cada registro apagado, para manter a ordem do .shp."""
    n, hl, rl = struct.unpack("<IHH", dados[4:12])
    campos, p = [], 32
    while dados[p] != 0x0D:
        nome = dados[p:p + 11].split(b"\0")[0].decode("latin1")
        campos.append((nome, chr(dados[p + 11]), dados[p + 16], dados[p + 17]))
        p += 32

    def txt(b: bytes) -> str:
        if encoding:
            return b.decode(encoding, errors="replace")
        try:
            return b.decode("utf-8")
        except UnicodeDecodeError:
            return b.decode("cp1252", errors="replace")
    out = []
    for i in range(n):
        p = hl + i * rl
        if p + rl > len(dados):
            break
        if dados[p:p + 1] == b"*":                      # apagado
            if apagados:
                out.append(None)
            continue
        p += 1
        reg = {}
        for nome, tipo, tam, dec in campos:
            bruto = dados[p:p + tam]
            p += tam
            s = txt(bruto).strip()
            if tipo in "NF":
                try:
                    v = float(s) if s and "*" not in s else None
                    reg[nome] = int(v) if v is not None and dec == 0 and v.is_integer() else v
                except ValueError:
                    reg[nome] = None
            elif tipo == "L":
                reg[nome] = {"T": True, "Y": True, "F": False, "N": False}.get(s.upper()[:1])
            else:
                reg[nome] = s
        out.append(reg)
    return out


def _horario(anel) -> bool:
    a = 0.0
    for (x1, y1), (x2, y2) in zip(anel, anel[1:]):
        a += (x2 - x1) * (y2 + y1)
    return a > 0


def _simplificar(pts: np.ndarray, tolerancia: float) -> np.ndarray:
    """Douglas-Peucker: tira os vértices que ficam a menos de `tolerancia` do traço que sobra. As pontas ficam."""
    n = len(pts)
    if n < 3:
        return pts
    fica = np.zeros(n, bool)
    fica[0] = fica[-1] = True
    pilha = [(0, n - 1)]
    while pilha:
        a, b = pilha.pop()
        if b - a < 2:
            continue
        v, d = pts[a + 1:b] - pts[a], pts[b] - pts[a]
        comp2 = float(d @ d)
        if comp2 > 0:                                     # distância ao segmento, não à reta
            v = v - np.clip((v @ d) / comp2, 0, 1)[:, None] * d
        dist2 = (v * v).sum(axis=1)
        i = int(dist2.argmax())
        if dist2[i] > tolerancia ** 2:
            m = a + 1 + i
            fica[m] = True
            pilha += [(a, m), (m, b)]
    return pts[fica]


def _partes_simples(rec: bytes, npart: int, npts: int, tolerancia: float, minimo: int) -> list[list]:
    """As partes de um registro de linha ou polígono, já simplificadas. Abaixo de `minimo` vértices, a parte fica como veio."""
    ini = list(np.frombuffer(rec, "<i4", npart, 44)) + [npts]
    pts = np.frombuffer(rec, "<f8", 2 * npts, 44 + 4 * npart).reshape(-1, 2)
    partes = []
    for a, b in zip(ini, ini[1:]):
        curta = _simplificar(pts[a:b], tolerancia)
        partes.append((curta if len(curta) >= minimo else pts[a:b]).round(5).tolist())
    return partes


def ler_shp(dados: bytes, tolerancia: float = 0) -> list[dict | None]:
    """Geometrias GeoJSON de um .shp (ponto, multiponto, linha, polígono, com ou sem Z/M). Com `tolerancia` (na unidade do
    arquivo), linhas e polígonos saem com menos vértices."""
    out, p = [], 100
    while p + 8 <= len(dados):
        _, tam = struct.unpack(">II", dados[p:p + 8])
        rec = dados[p + 8:p + 8 + tam * 2]
        p += 8 + tam * 2
        if len(rec) < 4:
            break
        tipo = struct.unpack("<i", rec[:4])[0]
        base = tipo % 10 if tipo != 0 else 0
        if base == 0:
            out.append(None)
        elif base == 1:                                   # ponto
            x, y = struct.unpack("<2d", rec[4:20])
            out.append({"type": "Point", "coordinates": [round(x, 7), round(y, 7)]})
        elif base == 8:                                   # multiponto
            n = struct.unpack("<i", rec[36:40])[0]
            pts = struct.unpack(f"<{2 * n}d", rec[40:40 + 16 * n])
            out.append({"type": "MultiPoint", "coordinates": [[round(pts[i], 7), round(pts[i + 1], 7)]
                                                              for i in range(0, 2 * n, 2)]})
        elif base in (3, 5):                              # linha, polígono
            npart, npts = struct.unpack("<2i", rec[36:44])
            if tolerancia:
                aneis = _partes_simples(rec, npart, npts, tolerancia, 2 if base == 3 else 4)
            else:
                partes = list(struct.unpack(f"<{npart}i", rec[44:44 + 4 * npart])) + [npts]
                q = 44 + 4 * npart
                xy = struct.unpack(f"<{2 * npts}d", rec[q:q + 16 * npts])
                aneis = [[[round(xy[2 * k], 7), round(xy[2 * k + 1], 7)] for k in range(partes[i], partes[i + 1])]
                         for i in range(npart)]
            if base == 3:
                out.append({"type": "LineString", "coordinates": aneis[0]} if len(aneis) == 1
                           else {"type": "MultiLineString", "coordinates": aneis})
            else:                                         # anel horário = externo; anti-horário = buraco
                polis: list[list] = []
                for a in aneis:
                    if _horario(a) or not polis:
                        polis.append([a])
                    else:
                        polis[-1].append(a)
                out.append({"type": "Polygon", "coordinates": polis[0]} if len(polis) == 1
                           else {"type": "MultiPolygon", "coordinates": polis})
        else:
            out.append(None)
    return out


def shapefile_geojson(shp: bytes, dbf: bytes | None, cpg: bytes | None = None, tolerancia: float = 0) -> dict:
    geos = ler_shp(shp, tolerancia)
    atrs = ler_dbf(dbf, _encoding_dbf(dbf, cpg), apagados=True) if dbf else [{} for _ in geos]
    feats = [{"type": "Feature", "geometry": g, "properties": a} for g, a in zip(geos, atrs) if g is not None and a is not None]
    return {"type": "FeatureCollection", "features": feats}


def caixa(geojson: dict) -> list[float] | None:
    xs, ys = [], []

    def andar(c):
        if c and isinstance(c[0], (int, float)):
            xs.append(c[0])
            ys.append(c[1])
        else:
            for k in c:
                andar(k)
    for f in geojson.get("features", []):
        if f.get("geometry"):
            andar(f["geometry"]["coordinates"])
    return [round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5)] if xs else None


# ====================================================================== zip dividido em partes (.z01, .z02, …, .zip)
def _fim_do_zip(dados: bytes) -> tuple[int, tuple]:
    """Onde está o registro final do zip e seus campos: (disco, disco do índice, itens neste, itens, tamanho e início do índice)."""
    p = dados.rfind(b"PK\x05\x06")
    if p < 0 or p + 22 > len(dados):
        raise ErroCamadas("O arquivo baixado não é um zip válido.")
    return p, struct.unpack("<HHHHII", dados[p + 4:p + 20])


def partes_do_zip(ultimo: bytes) -> int:
    """Quantas partes .z01, .z02… vêm antes deste .zip (0 = ele está inteiro)."""
    return _fim_do_zip(ultimo)[1][0]


def juntar_zip(partes: list[bytes]) -> bytes:
    """Um zip só, a partir das partes na ordem (.z01, .z02, …, .zip): as posições de cada parte viram posições do conjunto."""
    inicio, soma = [], 0
    for p in partes:
        inicio.append(soma)
        soma += len(p)
    tudo = bytearray(b"".join(partes))
    fim, (_, disco, _, itens, tam, pos) = _fim_do_zip(tudo)
    try:
        q = indice_ = inicio[disco] + pos
        for _ in range(itens):
            if tudo[q:q + 4] != b"PK\x01\x02":
                raise ErroCamadas("O índice do zip dividido não confere.")
            nome, extra, coment, parte = struct.unpack("<4H", tudo[q + 28:q + 36])
            local = struct.unpack("<I", tudo[q + 42:q + 46])[0]
            tudo[q + 34:q + 36] = b"\0\0"
            tudo[q + 42:q + 46] = struct.pack("<I", inicio[parte] + local)
            q += 46 + nome + extra + coment
    except (IndexError, struct.error) as e:
        raise ErroCamadas("Falta uma parte do zip dividido.") from e
    tudo[fim + 4:fim + 20] = struct.pack("<HHHHII", 0, 0, itens, itens, tam, indice_)
    return bytes(tudo)


# ====================================================================== zip remoto (só as partes pedidas)
class ZipRemoto:
    """Lê arquivos de dentro de um zip na internet sem baixá-lo inteiro (HTTP Range)."""

    def __init__(self, url: str, sessao, timeout: float = 120):
        self.url, self.sessao, self.timeout = url, sessao, timeout
        r = sessao.head(url, timeout=(30, timeout), headers=AGENTE, allow_redirects=True)
        self.tamanho = int(r.headers.get("content-length") or 0)
        if r.status_code != 200 or not self.tamanho:
            raise ErroCamadas(f"Não consegui ler o tamanho de {url} (HTTP {r.status_code}).")
        cauda = self._faixa(max(0, self.tamanho - 65558), self.tamanho - 1)
        e = cauda.rfind(b"PK\x05\x06")
        if e < 0:
            raise ErroCamadas("Zip sem índice no fim (ou servidor sem Range).")
        n, cd_tam, cd_ini = struct.unpack("<HII", cauda[e + 10:e + 20])
        if cd_ini == 0xFFFFFFFF:
            raise ErroCamadas("Zip64 não suportado.")
        cd = self._faixa(cd_ini, cd_ini + cd_tam - 1)
        self.entradas, p = {}, 0
        for _ in range(n):
            (_, _, _, flags, metodo, _, _, _, csz, usz, nl, xl, cl, _, _, _, off) = struct.unpack(
                "<IHHHHHHIIIHHHHHII", cd[p:p + 46])
            nome = cd[p + 46:p + 46 + nl].decode("utf-8" if flags & 0x800 else "cp437")
            self.entradas[nome] = (metodo, csz, usz, off)
            p += 46 + nl + xl + cl

    def _faixa(self, ini: int, fim: int) -> bytes:
        r = self.sessao.get(self.url, timeout=(30, self.timeout), headers={**AGENTE, "Range": f"bytes={ini}-{fim}"})
        if r.status_code != 206:
            raise ErroCamadas(f"O servidor não aceitou baixar só um pedaço do arquivo (HTTP {r.status_code}).")
        return r.content

    def procurar(self, final: str) -> str | None:
        final = final.lower()
        return next((n for n in self.entradas if n.lower().endswith(final)), None)

    def ler(self, nome: str) -> bytes:
        metodo, csz, usz, off = self.entradas[nome]
        cab = self._faixa(off, off + 29)
        nl, xl = struct.unpack("<HH", cab[26:30])
        bruto = self._faixa(off + 30 + nl + xl, off + 30 + nl + xl + csz - 1) if csz else b""
        if metodo == 0:
            return bruto
        if metodo == 8:                    # 1.6.1: nunca mais que o tamanho declarado (nem 400 MB)
            d = zlib.decompressobj(-15)
            saida = d.decompress(bruto, min(usz, 400 * 1024 * 1024) + 1)
            if len(saida) > min(usz, 400 * 1024 * 1024):
                raise ErroCamadas(f"{nome} descompacta para mais do que o declarado.")
            return saida
        raise ErroCamadas(f"Compressão {metodo} não suportada em {nome}.")


def ultimo_zip_bc250(sessao, timeout: float = 60) -> str:
    """O zip de shapefiles da versão mais recente da BC250."""
    r = sessao.get(IBGE_BC250, timeout=(30, timeout), headers=AGENTE)
    versoes = sorted({int(m) for m in re.findall(r'href="versao(\d{4})/?"', r.text)}, reverse=True)
    for v in versoes:
        pasta = f"{IBGE_BC250}versao{v}/shapefiles/"
        r2 = sessao.get(pasta, timeout=(30, timeout), headers=AGENTE)
        if r2.status_code != 200:
            continue
        zips = [u for _, u in links(r2.text, pasta) if u.lower().endswith(".zip")]
        if zips:
            return sorted(zips)[-1]
    raise ErroCamadas("Não achei o zip de shapefiles da BC250 no servidor do IBGE.")


# ====================================================================== EPE (ArcGIS REST)
def servico_epe(padrao: str, sessao, timeout: float = 60) -> str:
    """URL do MapServer da EPE. "SEE/H2_PROJETOS_*" = a edição mais recente (sufixo AAAAMM)."""
    if "*" not in padrao:
        return f"{EPE_REST}{padrao}/MapServer/"
    pasta, nome = padrao.split("/", 1)
    r = sessao.get(f"{EPE_REST}{pasta}", timeout=(30, timeout), headers=AGENTE, params={"f": "json"})
    if r.status_code != 200:
        raise ErroCamadas(f"A EPE respondeu HTTP {r.status_code} ao listar os serviços.")
    prefixo = f"{pasta}/{nome.rstrip('*')}"
    edicoes = sorted(s["name"] for s in r.json().get("services", [])
                     if s.get("type") == "MapServer" and re.fullmatch(re.escape(prefixo) + r"\d{6}", s.get("name", "")))
    if not edicoes:
        raise ErroCamadas(f"Não achei o serviço {padrao} na EPE.")
    return f"{EPE_REST}{edicoes[-1]}/MapServer/"


def _consulta_epe(url: str, sessao, timeout: float, params: dict, fonte: str = "A EPE") -> dict:
    r = sessao.get(url, timeout=(30, timeout), headers=AGENTE, params=params)
    if r.status_code != 200:
        raise ErroCamadas(f"{fonte} respondeu HTTP {r.status_code}.")
    return r.json()


def _tem_coordenadas(geo) -> bool:
    def ok(c):
        if isinstance(c, (int, float)):
            return c == c and abs(c) != float("inf")
        return bool(c) and all(ok(k) for k in c)
    return bool(geo) and ok(geo.get("coordinates"))


def epe_feicoes(camada: int, sessao, timeout: float = 120, progresso=None, servico: str = EPE_SERVICO, onde: str = "1=1",
                fonte: str = "A EPE") -> dict:
    """Todas as feições de uma camada ArcGIS da EPE ou do SGB (GeoJSON, EPSG 4674), com o filtro `onde`: em páginas, ou —
    nos serviços que não paginam — pelos ids, em lotes. Feição sem coordenadas fica de fora (contada)."""
    url = f"{servico}{camada}/query"
    base = {"outFields": "*", "outSR": 4674, "f": "geojson"}
    feats, inicio = [], 0
    while True:
        g = _consulta_epe(url, sessao, timeout, {**base, "where": onde, "resultOffset": inicio,
                                                  "resultRecordCount": EPE_PAGINA}, fonte)
        if "error" in g:
            if "pagination" not in str(g["error"].get("message", "")).lower():
                raise ErroCamadas(f"{fonte} recusou a consulta: {g['error'].get('message')}")
            ids = _consulta_epe(url, sessao, timeout, {"where": onde, "returnIdsOnly": "true", "f": "json"}, fonte)
            if "error" in ids:
                raise ErroCamadas(f"{fonte} recusou a consulta: {ids['error'].get('message')}")
            lista = sorted(ids.get("objectIds") or [])
            feats = []
            for i in range(0, len(lista), EPE_LOTE_IDS):
                g2 = _consulta_epe(url, sessao, timeout, {**base, "objectIds": ",".join(map(str, lista[i:i + EPE_LOTE_IDS]))}, fonte)
                if "error" in g2:
                    raise ErroCamadas(f"{fonte} recusou a consulta: {g2['error'].get('message')}")
                feats += g2.get("features") or []
                if progresso:
                    progresso(len(feats))
            break
        lote = g.get("features") or []
        feats += lote
        mais = g.get("exceededTransferLimit") or (g.get("properties") or {}).get("exceededTransferLimit")
        if progresso:
            progresso(len(feats))
        if not lote or not mais:
            break
        inicio += len(lote)
    validas = [f for f in feats if _tem_coordenadas(f.get("geometry"))]
    for f in validas:                                     # tira campos internos do ArcGIS
        f.pop("id", None)
        f["properties"] = {k: (v.strip() if isinstance(v, str) else v) for k, v in (f.get("properties") or {}).items()
                           if not k.startswith("Shape") and not k.startswith("OBJECTID") and k != "FID"}
    return {"type": "FeatureCollection", "features": validas, "sem_coordenadas": len(feats) - len(validas)}


# ====================================================================== falhas e geofísica (2.2)
def _arrumar_texto(v: str) -> str:
    """Conserta o acento gravado duas vezes ("SÃ­smica" → "Sísmica"). A letra que a fonte já perdeu ("SÃ¿O") vira "?".
    O que quer dizer "não informado", e a data 01/01/1970 que a ANP põe no lugar da que falta, ficam vazios."""
    v = v.strip()
    if re.search("[ÃÂ][\x80-\xbf]", v):
        v = v.replace("Ã¿", "?")
        v = re.sub("[ÃÂ][\x80-\xbf]", lambda m: m.group().encode("latin-1").decode("utf-8"), v)
    v = v.replace("¿", "?").replace("\xad", "")
    return "" if re.fullmatch(r"\(?n[ãa]o infor\w*\)?|01/01/1970", v, re.I) else v


def _escolher_colunas(geojson: dict, colunas: dict) -> None:
    """Só os campos do catálogo, com o nome que a pessoa lê. Texto vazio e zero em ângulo não são informação."""
    for f in geojson["features"]:
        p = f.get("properties") or {}
        novo = {}
        for de, para in colunas.items():
            v = p.get(de)
            v = _arrumar_texto(v) if isinstance(v, str) else v
            if v in (None, "") or (para == "mergulho" and v in (0, "0")):
                continue
            if isinstance(v, str) and v.endswith("encobert"):        # o IBGE corta o texto em 23 letras
                v += "a"
            novo[para] = v
        f["properties"] = novo


def _partes_de_linha(geo: dict | None) -> list:
    c = (geo or {}).get("coordinates") or []
    return {"LineString": [c], "MultiLineString": c}.get((geo or {}).get("type"), [])


def juntar_linhas(geojson: dict) -> dict:
    """Junta os pedaços de linha com os mesmos atributos que se encontram ponta com ponta. Onde três ou mais se encontram,
    nenhum é juntado: não dá para saber qual continua qual. Nenhum ponto muda de lugar."""
    grupos: dict[str, list] = {}
    for f in geojson["features"]:
        for p in _partes_de_linha(f.get("geometry")):
            p = [[round(float(x[0]), 6), round(float(x[1]), 6)] for x in p]
            p = [x for i, x in enumerate(p) if i == 0 or x != p[i - 1]]
            if len(p) > 1:
                grupos.setdefault(json.dumps(f.get("properties") or {}, ensure_ascii=False, sort_keys=True), []).append(p)
    feats = []
    for props, partes in grupos.items():
        vistas, unicas = set(), []
        for p in partes:                                             # a mesma linha repetida na fonte conta uma vez
            k = tuple(map(tuple, min(p, p[::-1])))
            if k not in vistas:
                vistas.add(k)
                unicas.append(p)
        pontas: dict[tuple, list] = {}
        for i, p in enumerate(unicas):
            for q in (p[0], p[-1]):
                pontas.setdefault(tuple(q), []).append(i)
        usada = [False] * len(unicas)

        def seguir(linha):
            while True:
                aqui = pontas[tuple(linha[-1])]
                prox = [i for i in aqui if not usada[i]]
                if len(aqui) != 2 or len(prox) != 1:
                    return linha
                usada[prox[0]] = True
                p = unicas[prox[0]]
                linha = linha + (p[1:] if p[0] == linha[-1] else p[-2::-1])
        for i, p in enumerate(unicas):
            if usada[i]:
                continue
            usada[i] = True
            linha = seguir(seguir(p)[::-1])[::-1]
            feats.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": linha}, "properties": json.loads(props)})
    return {"type": "FeatureCollection", "features": feats, "sem_coordenadas": geojson.get("sem_coordenadas", 0)}


def _extra_publica(item: dict) -> dict:
    return {k: item[k] for k in ("tema", "escala") if k in item}


def _preparar_publica(item: dict, geojson: dict) -> dict:
    if item.get("colunas"):
        _escolher_colunas(geojson, item["colunas"])
    return juntar_linhas(geojson) if item.get("juntar") else geojson


# ====================================================================== baixar e guardar
def _salvar_json(caminho: str, dados) -> None:
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, caminho)


def indice(pasta_projeto: str) -> dict:
    caminho = os.path.join(pasta_projeto, PASTA_SIG, "camadas.json")
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"camadas": {}}


def _guardar(pasta_projeto: str, item: dict, geojson: dict, origem: str, arquivos: dict | None = None,
             extra: dict | None = None) -> dict:
    base = os.path.join(pasta_projeto, PASTA_SIG, item["fonte"].lower())
    caminho = os.path.join(base, item["id"] + ".geojson")
    sem = geojson.pop("sem_coordenadas", 0)
    _salvar_json(caminho, geojson)
    if arquivos:                                          # o shapefile original, para o QGIS
        pasta = os.path.join(base, item["id"])
        os.makedirs(pasta, exist_ok=True)
        for nome, dados in arquivos.items():
            with open(os.path.join(pasta, nome), "wb") as f:
                f.write(dados)
    campos = sorted({k for f in geojson["features"][:200] for k in (f.get("properties") or {})})
    reg = {"id": item["id"], "nome": item["nome"], "fonte": item["fonte"], "tipo": item["tipo"],
           "origem": origem, "baixado_em": agora(), "feicoes": len(geojson["features"]), "sem_coordenadas": sem,
           "caixa": caixa(geojson), "campos": campos,
           "arquivo": os.path.relpath(caminho, pasta_projeto).replace(os.sep, "/"),
           "bytes": os.path.getsize(caminho), **(extra or {})}
    idx = indice(pasta_projeto)
    idx.setdefault("camadas", {})[item["id"]] = reg
    idx["atualizado_em"] = agora()
    _salvar_json(os.path.join(pasta_projeto, PASTA_SIG, "camadas.json"), idx)
    return reg


def baixar(pasta_projeto: str, ids: list[str], *, sessao=None, progresso=None, cancelar=None) -> dict:
    """Baixa as camadas pedidas; uma que falha não impede as outras."""
    import requests
    sessao = sessao or requests.Session()
    prog = progresso or (lambda t: None)
    cancelar = cancelar or (lambda: False)
    feitos, erros = [], []
    pedidos = [POR_ID[i] for i in ids if i in POR_ID]
    if not pedidos:
        raise ErroCamadas("Escolha ao menos uma camada.")
    zip_ibge = None
    for k, item in enumerate(pedidos, 1):
        if cancelar():
            erros.append({"id": "-", "erro": "cancelado"})
            break
        prog(f"Camada {k} de {len(pedidos)}: {item['nome']} ({item['fonte']})…")
        try:
            if item["fonte"] == "EPE":
                servico = servico_epe(item["servico"], sessao) if item.get("servico") else EPE_SERVICO
                g = epe_feicoes(item["camada"], sessao, servico=servico,
                                progresso=lambda n: prog(f"Camada {k} de {len(pedidos)}: {item['nome']} — {n} feições"))
                feitos.append(_guardar(pasta_projeto, item, g, f"{servico}{item['camada']}"))
            elif item["fonte"] == "Importada":
                raise ErroCamadas("Esta camada vem de um arquivo seu: use “Importar terras indígenas…”.")
            elif item["fonte"] == "ICMBio":
                g = wfs_geojson(sessao, ICMBIO_WFS, item["wfs"])
                feitos.append(_guardar(pasta_projeto, item, g, f"{ICMBIO_WFS}?typeName={item['wfs']}"))
            elif item.get("wfs"):
                url = WFS[item["fonte"]]
                g = _preparar_publica(item, wfs_geojson(sessao, url, item["wfs"]))
                feitos.append(_guardar(pasta_projeto, item, g, f"{url}?typeName={item['wfs']}", extra=_extra_publica(item)))
            elif item.get("arcgis"):
                servico = SGB_REST + item["arcgis"]
                g = epe_feicoes(item["camada"], sessao, servico=servico, onde=item.get("onde", "1=1"), fonte="O SGB",
                                progresso=lambda n: prog(f"Camada {k} de {len(pedidos)}: {item['nome']} — {n} feições"))
                if not g["features"]:
                    raise ErroCamadas("O SGB não devolveu nenhuma feição.")
                feitos.append(_guardar(pasta_projeto, item, _preparar_publica(item, g), f"{servico}{item['camada']}",
                                       extra=_extra_publica(item)))
            elif item["fonte"] == "ANP":
                url = ANP_GEO + item["arquivo"]
                z = zipfile.ZipFile(io.BytesIO(_zip_anp(
                    sessao, url, lambda n, de: prog(f"Camada {k} de {len(pedidos)}: {item['nome']} — parte {n} de {de}"))))
                arqs = {os.path.basename(n): v for n, v in seguranca.ler_zip(z, _eh_shapefile).items()}
                shp = next(v for n, v in arqs.items() if n.lower().endswith(".shp"))
                dbf = next(v for n, v in arqs.items() if n.lower().endswith(".dbf"))
                cpg = next((v for n, v in arqs.items() if n.lower().endswith(".cpg")), None)
                g = _preparar_publica(item, shapefile_geojson(shp, dbf, cpg, item.get("simplificar", 0)))
                feitos.append(_guardar(pasta_projeto, item, g, url, None if item.get("simplificar") else arqs))
            else:
                if zip_ibge is None:
                    prog("IBGE: lendo o índice da BC250 (sem baixar o zip inteiro)…")
                    zip_ibge = ZipRemoto(ultimo_zip_bc250(sessao), sessao)
                arqs = {}
                for ext in ("shp", "shx", "dbf", "prj", "cpg"):
                    nome = zip_ibge.procurar(f"/{item['shp']}.{ext}") or zip_ibge.procurar(f"{item['shp']}.{ext}")
                    if nome:
                        arqs[f"{item['shp']}.{ext}"] = zip_ibge.ler(nome)
                if f"{item['shp']}.shp" not in arqs or f"{item['shp']}.dbf" not in arqs:
                    raise ErroCamadas(f"A camada {item['shp']} não está nesta versão da BC250.")
                g = shapefile_geojson(arqs[f"{item['shp']}.shp"], arqs[f"{item['shp']}.dbf"],
                                      arqs.get(f"{item['shp']}.cpg"))
                feitos.append(_guardar(pasta_projeto, item, g, zip_ibge.url, arqs))
        except zipfile.BadZipFile:
            erros.append({"id": item["id"], "nome": item["nome"], "erro": "o arquivo baixado não é um zip válido"})
        except (ErroCamadas, OSError, ValueError, KeyError, StopIteration) as e:
            erros.append({"id": item["id"], "nome": item["nome"], "erro": str(e) or type(e).__name__})
        except Exception as e:  # requests (sem conexão, tempo esgotado)
            erros.append({"id": item["id"], "nome": item["nome"], "erro": f"{type(e).__name__}: {e}"})
    return {"feitos": feitos, "erros": erros}


def catalogo_com_estado(pasta_projeto: str | None) -> list[dict]:
    idx = indice(pasta_projeto)["camadas"] if pasta_projeto else {}
    lista = [{**{k: v for k, v in c.items() if k in ("id", "fonte", "nome", "tipo", "padrao", "desc")},
              "baixada": idx.get(c["id"])} for c in CATALOGO]
    minhas = sorted((r for r in idx.values() if r.get("fonte") == FONTE_MINHAS), key=lambda r: r["nome"].lower())
    return lista + [{"id": r["id"], "fonte": FONTE_MINHAS, "nome": r["nome"], "tipo": r["tipo"], "padrao": False,
                     "desc": r.get("origem", ""), "baixada": r} for r in minhas]


def _zip_anp(sessao, url: str, progresso) -> bytes:
    """O zip da ANP. Os maiores vêm divididos: o .zip é a última parte e diz quantas .z01, .z02… vêm antes."""
    def pegar(endereco: str) -> bytes:
        r = sessao.get(endereco, timeout=(30, 300), headers=AGENTE)
        if r.status_code != 200:
            raise ErroCamadas(f"A ANP respondeu HTTP {r.status_code}.")
        return r.content

    limite, grande = 500 * 1024 * 1024, "O arquivo da ANP é grande demais."
    ultimo = pegar(url)
    n = partes_do_zip(ultimo)
    if n > 50 or len(ultimo) > limite:
        raise ErroCamadas(grande)
    if not n:
        return ultimo
    partes, total = [], len(ultimo)
    for i in range(1, n + 1):
        progresso(i, n + 1)
        partes.append(pegar(f"{url[:-4]}.z{i:02d}"))
        total += len(partes[-1])
        if total > limite:
            raise ErroCamadas(grande)
    return juntar_zip([*partes, ultimo])


def _eh_shapefile(nome: str) -> bool:
    return bool(re.search(r"\.(shp|shx|dbf|prj|cpg)$", nome, re.I))


def wfs_geojson(sessao, url: str, camada: str, timeout: float = 300) -> dict:
    """Todas as feições de uma camada WFS (GeoServer), em WGS84, como GeoJSON."""
    r = sessao.get(url, timeout=(30, timeout), headers=AGENTE,
                   params={"service": "WFS", "version": "1.0.0", "request": "GetFeature", "typeName": camada,
                           "outputFormat": "application/json", "srsName": "EPSG:4326"})
    if r.status_code != 200:
        raise ErroCamadas(f"O servidor respondeu HTTP {r.status_code} para a camada {camada}.")
    try:
        g = r.json()
    except ValueError as e:
        raise ErroCamadas(f"O servidor não devolveu GeoJSON para a camada {camada}.") from e
    if g.get("type") != "FeatureCollection" or not g.get("features"):
        raise ErroCamadas(f"A camada {camada} veio sem feições.")
    return g


# ====================================================================== KML e KMZ (Google Earth)
TAMANHO_MAX_ARQUIVO = 300 * 1024 * 1024


def _local(tag) -> str:
    """O nome da tag sem o namespace ({http://www.opengis.net/kml/2.2}Placemark → Placemark)."""
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def _filho(no, nome: str):
    return next((c for c in no if _local(c.tag) == nome), None)


def _texto(no, nome: str) -> str:
    c = _filho(no, nome)
    return (c.text or "").strip() if c is not None else ""


def _coords_kml(texto: str) -> list[list[float]]:
    pts = []
    for trio in (texto or "").split():
        partes = trio.split(",")
        if len(partes) < 2:
            continue
        try:
            pts.append([float(partes[0]), float(partes[1])])
        except ValueError:
            continue
    return pts


def _cor_kml(aabbggrr: str) -> str | None:
    """Cor do KML (aabbggrr, em hexadecimal) → #rrggbb."""
    t = (aabbggrr or "").strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{8}", t):
        return None
    return f"#{t[6:8]}{t[4:6]}{t[2:4]}".lower()


def _estilo_kml(estilo) -> dict:
    """Cor e espessura de um <Style> (linha, preenchimento e ícone)."""
    out = {}
    for tipo, chave in (("LineStyle", "linha"), ("PolyStyle", "preench"), ("IconStyle", "icone")):
        s = _filho(estilo, tipo)
        if s is None:
            continue
        cor = _cor_kml(_texto(s, "color"))
        if cor:
            out[chave] = cor
        if tipo == "LineStyle":
            try:
                out["peso"] = float(_texto(s, "width"))
            except ValueError:
                pass
    return out


def _geometrias_kml(no) -> list[dict]:
    """As geometrias GeoJSON de um Placemark (MultiGeometry vira várias)."""
    nome = _local(no.tag)
    if nome == "Point":
        pts = _coords_kml(_texto(no, "coordinates"))
        return [{"type": "Point", "coordinates": pts[0]}] if pts else []
    if nome in ("LineString", "LinearRing"):
        pts = _coords_kml(_texto(no, "coordinates"))
        return [{"type": "LineString", "coordinates": pts}] if len(pts) > 1 else []
    if nome == "Polygon":
        aneis = []
        for borda in ("outerBoundaryIs", "innerBoundaryIs"):
            for b in (c for c in no if _local(c.tag) == borda):
                anel = _filho(b, "LinearRing")
                pts = _coords_kml(_texto(anel, "coordinates")) if anel is not None else []
                if len(pts) > 2:
                    aneis.append(pts)
        return [{"type": "Polygon", "coordinates": aneis}] if aneis else []
    if nome == "MultiGeometry":
        return [g for c in no for g in _geometrias_kml(c)]
    return []


def kml_geojson(dados: bytes) -> dict:
    """Pontos, linhas e polígonos de um KML do Google Earth, com o nome, a pasta, os dados (ExtendedData) e a cor
    de cada um. Não lê arquivos com DOCTYPE (entidades XML não são usadas em KML)."""
    import xml.etree.ElementTree as ET
    cabeca = dados[:4096].lower()
    if b"<!doctype" in cabeca or b"<!entity" in dados.lower():
        raise ErroCamadas("O KML tem declarações DOCTYPE/ENTITY, que o SIAPP não lê.")
    try:
        raiz = ET.fromstring(dados)
    except ET.ParseError as e:
        raise ErroCamadas(f"O KML não é um XML válido ({e}).") from e
    estilos = {}
    for s in raiz.iter():
        if _local(s.tag) == "Style" and s.get("id"):
            estilos["#" + s.get("id")] = _estilo_kml(s)
    for m in raiz.iter():                       # StyleMap: usa o estilo "normal"
        if _local(m.tag) == "StyleMap" and m.get("id"):
            for par in (c for c in m if _local(c.tag) == "Pair"):
                if _texto(par, "key") == "normal":
                    estilos["#" + m.get("id")] = estilos.get(_texto(par, "styleUrl"), {})
    feats = []

    def andar(no, pastas):
        for c in no:
            t = _local(c.tag)
            if t in ("kml", "Document", "Folder"):
                n = _texto(c, "name")
                andar(c, pastas + [n] if n and t == "Folder" else pastas)
            elif t == "Placemark":
                props = {"nome": _texto(c, "name")}
                if pastas:
                    props["pasta"] = " / ".join(pastas)
                desc = _texto(c, "description")
                if desc and len(desc) < 500 and "<" not in desc:
                    props["descricao"] = desc
                ext = _filho(c, "ExtendedData")
                if ext is not None:
                    for d in ext.iter():
                        if _local(d.tag) == "Data" and d.get("name"):
                            props[d.get("name")] = _texto(d, "value")
                        elif _local(d.tag) == "SimpleData" and d.get("name"):
                            props[d.get("name")] = (d.text or "").strip()
                estilo = dict(estilos.get(_texto(c, "styleUrl"), {}))
                proprio = _filho(c, "Style")
                if proprio is not None:
                    estilo.update(_estilo_kml(proprio))
                if estilo:
                    props["_estilo"] = estilo
                for g in (g for x in c for g in _geometrias_kml(x)):
                    feats.append({"type": "Feature", "geometry": g, "properties": dict(props)})
    andar([raiz], [])
    if not feats:
        raise ErroCamadas("O KML não tem pontos, linhas nem polígonos.")
    return {"type": "FeatureCollection", "features": feats}


def kmz_kml(caminho: str) -> bytes:
    """O KML de dentro de um KMZ (o doc.kml, ou o primeiro .kml)."""
    with zipfile.ZipFile(caminho) as z:
        kmls = seguranca.ler_zip(z, lambda n: n.lower().endswith(".kml"))
    if not kmls:
        raise ErroCamadas("O KMZ não tem nenhum .kml dentro.")
    nome = next((n for n in kmls if os.path.basename(n).lower() == "doc.kml"), sorted(kmls)[0])
    return kmls[nome]


# ---------------------------------------------------------------- sistemas de coordenadas
class ErroSistema(ErroCamadas):
    """O arquivo está em metros e não diz em que sistema: a pessoa precisa escolher."""


_DATUNS = {"sirgas": "SIRGAS 2000", "sad69": "SAD 69"}
FUSOS = [(z, True) for z in range(18, 26)] + [(z, False) for z in range(18, 23)]


def sistemas() -> list[dict]:
    """Os sistemas em metros que dá para escolher quando o arquivo não diz o dele."""
    return [{"id": f"{d}:{z}{'S' if sul else 'N'}", "nome": f"{nome} / UTM {z}{'S' if sul else 'N'}"}
            for d, nome in _DATUNS.items() for z, sul in FUSOS]


def _sistema_utm(datum: str, z: int, sul: bool, nome: str = "") -> dict:
    return {"datum": datum, "tm": {"mc": utm.meridiano_central(z), "k0": utm.K0, "fe": utm.FALSO_LESTE,
                                   "fn": utm.FALSO_NORTE_SUL if sul else 0.0},
            "nome": f"{nome or _DATUNS[datum]} / UTM {z}{'S' if sul else 'N'}"}


def sistema_escolhido(ident: str) -> dict:
    m = re.fullmatch(r"(sirgas|sad69):(\d\d)([SN])", str(ident or ""))
    if not m or (int(m[2]), m[3] == "S") not in FUSOS:
        raise ErroCamadas("Sistema de coordenadas desconhecido.")
    return _sistema_utm(m[1], int(m[2]), m[3] == "S")


def sistema_prj(texto: str) -> dict | None:
    """O sistema de um .prj (WKT): graus ou transversa de Mercator em metros, em SIRGAS 2000, WGS 84 ou SAD 69. Vazio: None."""
    t = texto.strip()
    if not t:
        return None
    junto = re.sub(r"[^A-Z0-9]", "", t.upper())
    if "SIRGAS" in junto or "WGS84" in junto or "WGS1984" in junto:
        datum, nome = "sirgas", "SIRGAS 2000" if "SIRGAS" in junto else "WGS 84"
    elif "SAD69" in junto or "SAD1969" in junto or "SOUTHAMERICAN1969" in junto or "SOUTHAMERICANDATUM1969" in junto:
        datum, nome = "sad69", "SAD 69"
    else:
        raise ErroCamadas("O .prj cita um datum que o SIAPP não converte (ele aceita SIRGAS 2000, WGS 84 e SAD 69). "
                          "Reprojete para SIRGAS 2000 no QGIS e importe de novo.")
    if not junto.startswith("PROJC"):
        return {"datum": datum, "tm": None, "nome": f"{nome}, em graus"}
    par = {re.sub(r"[^a-z]", "", k.lower()): float(v)
           for k, v in re.findall(r'PARAMETER\s*\[\s*"([^"]+)"\s*,\s*([-+0-9.eE]+)', t, re.I)}
    unidade = re.findall(r'UNIT\s*\[\s*"([^"]+)"\s*,\s*([-+0-9.eE]+)', t, re.I)
    metros = bool(unidade) and abs(float(unidade[-1][1]) - 1.0) < 1e-9
    if "TRANSVERSEMERCATOR" not in junto or "centralmeridian" not in par or par.get("latitudeoforigin", 0.0) != 0 or not metros:
        raise ErroCamadas("O arquivo está numa projeção que o SIAPP não converte (ele converte UTM). Reprojete para graus, em "
                          "SIRGAS 2000, no QGIS e importe de novo.")
    tm = {"mc": par["centralmeridian"], "k0": par.get("scalefactor", 1.0), "fe": par.get("falseeasting", 0.0),
          "fn": par.get("falsenorthing", 0.0)}
    fuso = (tm["mc"] + 183.0) / 6.0
    eh_utm = fuso == int(fuso) and tm["k0"] == utm.K0 and tm["fe"] == utm.FALSO_LESTE and tm["fn"] in (0.0, utm.FALSO_NORTE_SUL)
    if eh_utm:
        return _sistema_utm(datum, int(fuso), tm["fn"] > 0, nome)
    return {"datum": datum, "tm": tm, "nome": f"{nome}, transversa de Mercator"}


def _sistema_epsg(g: dict) -> dict | None:
    """O sistema que um GeoJSON antigo declara no membro `crs`."""
    crs = g.get("crs")
    nome = str(((crs or {}).get("properties") or {}).get("name") or "") if isinstance(crs, dict) else ""
    m = re.search(r"EPSG:+(?:[\d.]*:)?(\d+)$", nome, re.I)
    if not m:
        return None
    n = int(m[1])
    if n in (4326, 4674, 4618):
        return {"datum": "sad69" if n == 4618 else "sirgas", "tm": None,
                "nome": {4326: "WGS 84", 4674: "SIRGAS 2000", 4618: "SAD 69"}[n] + ", em graus"}
    for base, datum, sul, rotulo in ((31960, "sirgas", True, ""), (31954, "sirgas", False, ""), (32700, "sirgas", True, "WGS 84"),
                                     (32600, "sirgas", False, "WGS 84"), (29170, "sad69", True, "")):
        if (n - base, sul) in FUSOS:
            return _sistema_utm(datum, n - base, sul, rotulo)
    raise ErroCamadas(f"O GeoJSON está num sistema que o SIAPP não converte (EPSG {n}). Reprojete para SIRGAS 2000 no QGIS.")


def _pontos(c, out: list) -> None:
    if c and isinstance(c[0], (int, float)):
        out.append(c)
    else:
        for k in c:
            _pontos(k, out)


def _converter(g: dict, sistema: dict) -> None:
    """Passa as coordenadas para graus em SIRGAS 2000, no próprio GeoJSON."""
    pts: list = []
    for feat in g["features"]:
        _pontos(feat["geometry"]["coordinates"], pts)
    if not pts:
        return
    x, y = np.array([p[0] for p in pts], float), np.array([p[1] for p in pts], float)
    if sistema["tm"]:
        lat, lon = utm.de_tm(x, y, **sistema["tm"], elipsoide=utm.SAD69 if sistema["datum"] == "sad69" else (utm.A, utm.F))
    else:
        lat, lon = y, x
    if sistema["datum"] == "sad69":
        lat, lon = utm.sad69_para_sirgas(lat, lon)
    for p, a, b in zip(pts, lon.tolist(), lat.tolist()):
        p[:] = [round(a, 7), round(b, 7)]


def _em_graus(box) -> bool:
    return bool(box) and -180 <= box[0] <= box[2] <= 180 and -90 <= box[1] <= box[3] <= 90


# ---------------------------------------------------------------- um arquivo do usuário
def _ler_shapefile(caminho: str) -> dict:
    """{nome: conteúdo} das partes de um shapefile: de um .zip ou do .shp com os arquivos ao lado."""
    if caminho.lower().endswith(".zip"):
        with zipfile.ZipFile(caminho) as z:
            arqs = {os.path.basename(n): v for n, v in seguranca.ler_zip(z, _eh_shapefile).items()}
        nomes = sorted(n for n in arqs if n.lower().endswith(".shp"))
        if not nomes:
            raise ErroCamadas("O zip não tem .shp e .dbf.")
        if len(nomes) > 1:
            raise ErroCamadas(f"O zip tem {len(nomes)} shapefiles ({', '.join(nomes[:5])}). Descompacte e importe um .shp por vez.")
        raiz = os.path.splitext(nomes[0])[0].lower()
        return {n: v for n, v in arqs.items() if os.path.splitext(n)[0].lower() == raiz}
    pasta, raiz = os.path.dirname(os.path.abspath(caminho)), os.path.splitext(os.path.basename(caminho))[0].lower()
    arqs = {}
    for n in os.listdir(pasta):
        if _eh_shapefile(n) and os.path.splitext(n)[0].lower() == raiz:
            if os.path.getsize(os.path.join(pasta, n)) > TAMANHO_MAX_ARQUIVO:
                raise ErroCamadas(f"{n} passa de {TAMANHO_MAX_ARQUIVO // (1024 * 1024)} MB.")
            with open(os.path.join(pasta, n), "rb") as f:
                arqs[n] = f.read()
    return arqs


def ler_arquivo(caminho: str, sistema: str | None = None) -> tuple[dict, dict | None, dict]:
    """(GeoJSON em graus SIRGAS 2000, partes do shapefile original ou None, informações das coordenadas) de um arquivo seu:
    KML, KMZ, shapefile (.shp com os arquivos ao lado, ou .zip) ou GeoJSON. `sistema` ("sirgas:24S") vale quando o arquivo
    está em metros e não diz o sistema; sem ele, levanta ErroSistema."""
    nome = os.path.basename(caminho)
    baixo = nome.lower()
    arqs, declarado, falta_dbf = None, None, False
    if not baixo.endswith((".kml", ".kmz", ".zip", ".shp", ".geojson", ".json")):
        raise ErroCamadas("Use um arquivo do Google Earth (.kml ou .kmz), um shapefile (.shp ou .zip) ou um .geojson/.json.")
    try:
        if os.path.getsize(caminho) > TAMANHO_MAX_ARQUIVO:
            raise ErroCamadas(f"{nome} passa de {TAMANHO_MAX_ARQUIVO // (1024 * 1024)} MB.")
        if baixo.endswith(".kml"):
            with open(caminho, "rb") as f:
                g = kml_geojson(f.read())
        elif baixo.endswith(".kmz"):
            g = kml_geojson(kmz_kml(caminho))
        elif baixo.endswith((".zip", ".shp")):
            arqs = _ler_shapefile(caminho)
            parte = {os.path.splitext(n)[1].lower(): v for n, v in arqs.items()}
            if ".dbf" not in parte and baixo.endswith(".zip"):
                raise ErroCamadas("O zip não tem .shp e .dbf.")
            falta_dbf = ".dbf" not in parte
            declarado = sistema_prj(parte.get(".prj", b"").decode("latin-1", "ignore"))
            g = shapefile_geojson(parte[".shp"], parte.get(".dbf"), parte.get(".cpg"))
        else:
            with open(caminho, encoding="utf-8-sig") as f:
                g = json.load(f)
            if not isinstance(g, dict) or g.get("type") != "FeatureCollection" or not g.get("features"):
                raise ErroCamadas("O GeoJSON precisa ser uma FeatureCollection com feições.")
            declarado = _sistema_epsg(g)
            g = {"type": "FeatureCollection", "features": [f for f in g["features"] if isinstance(f, dict)
                                                         and _tem_coordenadas(f.get("geometry"))]}
        box = caixa(g)
    except (OSError, ValueError, KeyError, IndexError, TypeError, struct.error, zipfile.BadZipFile) as e:
        if isinstance(e, ErroCamadas):
            raise
        raise ErroCamadas(f"Não consegui ler {nome}: o arquivo está incompleto ou estragado.") from e
    if not box:
        raise ErroCamadas(f"{nome} não tem pontos, linhas nem áreas.")
    avisos = []
    if falta_dbf:
        avisos.append("Sem o .dbf ao lado: entram só os desenhos, sem os nomes e dados de cada item.")
    if declarado is None and not _em_graus(box):
        if not sistema:
            raise ErroSistema("As coordenadas não estão em graus, e o arquivo não diz o sistema (falta o .prj). Escolha o fuso UTM.")
        declarado = sistema_escolhido(sistema)
    elif declarado is None and arqs is not None:
        avisos.append("Sem o .prj ao lado: o SIAPP supôs graus em SIRGAS 2000. Confira a posição no mapa.")
    if declarado and declarado["datum"] == "sad69" and declarado["tm"] is None and not _em_graus(box):
        raise ErroCamadas("O arquivo diz que está em graus, mas os números não são graus. Confira o .prj.")
    texto = declarado["nome"] if declarado else "em graus (WGS 84 ou SIRGAS 2000)"
    convertido = bool(declarado and (declarado["tm"] or declarado["datum"] == "sad69"))
    if convertido:
        _converter(g, declarado)
        box = caixa(g)
    if not _em_graus(box):
        raise ErroCamadas("As coordenadas não parecem graus de longitude/latitude (WGS84/SIRGAS 2000). Confira o .prj ou o fuso "
                          "escolhido.")
    return g, arqs, {"coordenadas": texto, "convertido": convertido, "avisos": avisos}


def ler_arquivo_sig(caminho: str) -> tuple[dict, dict | None]:
    """Só o GeoJSON e as partes do shapefile (camadas do catálogo importadas de arquivo)."""
    g, arqs, _ = ler_arquivo(caminho)
    return g, arqs


def _tipo_camada(geojson: dict) -> str:
    tipos = {(f.get("geometry") or {}).get("type", "") for f in geojson["features"]}
    simples = {t.replace("Multi", "") for t in tipos if t}
    if simples == {"Point"}:
        return "ponto"
    if simples == {"LineString"}:
        return "linha"
    if simples == {"Polygon"}:
        return "poligono"
    return "misto"


def importar(pasta_projeto: str, ident: str, caminho: str) -> dict:
    """Guarda uma camada do catálogo a partir de um arquivo seu (ex.: terras indígenas da FUNAI)."""
    item = POR_ID.get(ident)
    if not item or item["fonte"] != "Importada":
        raise ErroCamadas("Esta camada não é importada de arquivo.")
    g, arqs = ler_arquivo_sig(caminho)
    return _guardar(pasta_projeto, item, g, f"arquivo importado: {os.path.basename(caminho)}", arqs)


# ====================================================================== minhas camadas (2.0)
FONTE_MINHAS = "Minhas"


def _id_minha(nome: str) -> str:
    import unicodedata
    base = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower()
    base = re.sub(r"[^a-z0-9]+", "_", base).strip("_")[:60] or "camada"
    return "minha_" + base


TEMAS = [("dutos", "Dutos"), ("areas", "Áreas e blocos"), ("locacoes", "Locações e poços"),
         ("acessos", "Estradas e acessos"), ("geologia", "Falhas e geologia"), ("outro", "Outro")]
COR_MINHA = "#f0641e"
_CAMPOS_NOME = ("nome", "name", "poco", "poço", "id")


def _colunas(g: dict) -> list[dict]:
    """As colunas com texto ou número e um exemplo de cada uma."""
    out: dict[str, str] = {}
    for f in g["features"][:500]:
        for k, v in (f.get("properties") or {}).items():
            if k != "_estilo" and isinstance(v, (str, int, float)) and str(v).strip() and k not in out:
                out[k] = str(v).strip()[:40]
    return [{"id": k, "exemplo": v} for k, v in out.items()]


def _opcoes_camada(opcoes: dict | None, antes: dict) -> dict:
    """As escolhas da pessoa conferidas; o que falta vem do que já valia (`antes`)."""
    o = {**{k: antes[k] for k in ("nome", "tema", "cor", "coluna_nome", "restrito", "viabilidade") if k in antes}, **(opcoes or {})}
    nome = re.sub(r"\s+", " ", str(o.get("nome") or "")).strip()[:80] or "Camada"
    tema = o.get("tema") if o.get("tema") in dict(TEMAS) else "outro"
    cor = str(o.get("cor") or "").lower()
    out = {"nome": nome, "tema": tema, "cor": cor if re.fullmatch(r"#[0-9a-f]{6}", cor) else COR_MINHA,
           "coluna_nome": str(o.get("coluna_nome") or "")[:200], "restrito": o.get("restrito") is True,
           "viabilidade": o.get("viabilidade") is True and tema == "dutos"}
    return out


def ler_minha(pasta_projeto: str, caminho: str, sistema: str | None = None) -> dict:
    """O que há num arquivo seu, para a pessoa conferir antes de importar."""
    nome = os.path.splitext(os.path.basename(caminho))[0].strip() or "Camada"
    antes = indice(pasta_projeto)["camadas"].get(_id_minha(nome)) or {}
    base = {"arquivo": os.path.basename(caminho), "temas": [{"id": i, "nome": n} for i, n in TEMAS],
            "substitui": antes.get("nome") or "", "sistemas": sistemas()}
    padrao = {"nome": nome, "tema": "dutos" if re.search(r"(?<!pro)duto(?!r)", nome, re.I) else "outro", "restrito": True}
    try:
        g, _, info = ler_arquivo(caminho, sistema)
    except ErroSistema as e:
        return {**base, "precisa_sistema": True, "motivo": str(e), "opcoes": _opcoes_camada(antes, padrao)}
    partes = {"Point": 0, "LineString": 0, "Polygon": 0}
    for f in g["features"]:
        partes[f["geometry"]["type"].replace("Multi", "")] = partes.get(f["geometry"]["type"].replace("Multi", ""), 0) + 1
    colunas = _colunas(g)
    nomes = {c["id"].lower(): c["id"] for c in reversed(colunas)}
    padrao["coluna_nome"] = next((nomes[k] for k in _CAMPOS_NOME if k in nomes), "")
    return {**base, "precisa_sistema": False, **info, "feicoes": len(g["features"]), "pontos": partes["Point"],
            "linhas": partes["LineString"], "areas": partes["Polygon"], "colunas": colunas, "caixa": caixa(g),
            "cores_do_arquivo": any((f.get("properties") or {}).get("_estilo") for f in g["features"]),
            "opcoes": _opcoes_camada({k: v for k, v in antes.items() if k != "coluna_nome" or v in nomes.values()}, padrao)}


def importar_minha(pasta_projeto: str, caminho: str, opcoes: dict | None = None, sistema: str | None = None) -> dict:
    """Uma camada sua (dutos, blocos, falhas, locações…) de um KML/KMZ do Google Earth, shapefile ou GeoJSON. Fica em
    `sig/minhas/`; importar de novo um arquivo de mesmo nome troca a camada e mantém as escolhas de antes."""
    g, arqs, info = ler_arquivo(caminho, sistema)
    nome = os.path.splitext(os.path.basename(caminho))[0].strip() or "Camada"
    ident = _id_minha(nome)
    antes = indice(pasta_projeto)["camadas"].get(ident) or {}
    esc = _opcoes_camada(opcoes, {"nome": nome, "restrito": True, **antes})
    pasta_shp = os.path.join(pasta_projeto, PASTA_SIG, FONTE_MINHAS.lower(), ident)
    if os.path.isdir(pasta_shp):                          # as partes do shapefile de antes
        shutil.rmtree(pasta_shp)
    item = {"id": ident, "nome": esc["nome"], "fonte": FONTE_MINHAS, "tipo": _tipo_camada(g)}
    return _guardar(pasta_projeto, item, g, f"arquivo importado: {os.path.basename(caminho)}", arqs,
                    {**esc, "coordenadas": info["coordenadas"]})


def editar_minha(pasta_projeto: str, ident: str, opcoes: dict) -> dict:
    """Muda o nome, o tema, a cor, a coluna do nome e as marcas de uma camada sua. Os dados não mudam."""
    idx = indice(pasta_projeto)
    reg = idx.get("camadas", {}).get(ident)
    if not reg or reg.get("fonte") != FONTE_MINHAS:
        raise ErroCamadas("Só dá para editar camadas que você importou.")
    reg.update(_opcoes_camada(opcoes, reg))
    idx["atualizado_em"] = agora()
    _salvar_json(os.path.join(pasta_projeto, PASTA_SIG, "camadas.json"), idx)
    return reg


def minhas_restritas(pasta_projeto: str) -> list[dict]:
    return [r for r in indice(pasta_projeto).get("camadas", {}).values()
            if isinstance(r, dict) and r.get("fonte") == FONTE_MINHAS and r.get("restrito")]


def remover_minha(pasta_projeto: str, ident: str) -> None:
    idx = indice(pasta_projeto)
    reg = idx.get("camadas", {}).get(ident)
    if not reg or reg.get("fonte") != FONTE_MINHAS:
        raise ErroCamadas("Só dá para remover camadas que você importou.")
    base = os.path.realpath(os.path.join(pasta_projeto, PASTA_SIG, FONTE_MINHAS.lower()))
    alvo = os.path.realpath(os.path.join(pasta_projeto, reg["arquivo"]))
    if alvo.startswith(base + os.sep):
        if os.path.isfile(alvo):
            os.remove(alvo)
        pasta = alvo[:-len(".geojson")]
        if pasta.endswith(ident) and os.path.isdir(pasta):
            shutil.rmtree(pasta)
    del idx["camadas"][ident]
    idx["atualizado_em"] = agora()
    _salvar_json(os.path.join(pasta_projeto, PASTA_SIG, "camadas.json"), idx)


# ====================================================================== poços para o Google Earth (2.0)
def _cor_para_kml(cor: str) -> str:
    """#rrggbb → aabbggrr (opaco), a ordem do KML."""
    t = (cor or "").strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", t):
        t = "0e5a62"
    return f"ff{t[4:6]}{t[2:4]}{t[0:2]}".lower()


def pocos_kml(pocos: list[dict], titulo: str = "") -> bytes:
    """KML com um ponto por poço: nome, cor (a do mapa), campo, situação e a classe da legenda."""
    from xml.sax.saxutils import escape, quoteattr
    cores = sorted({_cor_para_kml(p.get("cor", "")) for p in pocos})
    partes = ['<?xml version="1.0" encoding="UTF-8"?>',
              '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
              f"<name>{escape(titulo.strip() or 'Poços do SIAPP')}</name>"]
    for c in cores:
        partes.append(f'<Style id="c{c}"><IconStyle><color>{c}</color><scale>0.8</scale><Icon><href>'
                      "http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png</href></Icon></IconStyle>"
                      "<LabelStyle><scale>0.8</scale></LabelStyle></Style>")
    for p in pocos:
        try:
            lat, lon = float(p["lat"]), float(p["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        dados = "".join(f"<Data name={quoteattr(k)}><value>{escape(str(p.get(c) or ''))}</value></Data>"
                        for k, c in (("Campo", "campo"), ("Situação", "situacao"), ("Legenda", "classe"))
                        if p.get(c))
        partes.append(f"<Placemark><name>{escape(str(p.get('id', '')))}</name>"
                      f"<styleUrl>#c{_cor_para_kml(p.get('cor', ''))}</styleUrl>"
                      + (f"<ExtendedData>{dados}</ExtendedData>" if dados else "")
                      + f"<Point><coordinates>{lon:.6f},{lat:.6f},0</coordinates></Point></Placemark>")
    partes.append("</Document></kml>")
    return "\n".join(partes).encode("utf-8")
