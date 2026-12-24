"""Marcações do usuário no mapa (2.0): pontos, linhas e áreas com nome, tipo, cor e nota.

Ficam no projeto, em `sig/marcacoes.geojson` (graus, SIRGAS 2000), que o QGIS abre direto. Cada mudança regrava o arquivo
inteiro. As medidas não são guardadas: saem da geometria a cada leitura, em projeção local no elipsoide GRS 80 (a mesma
transversa de Mercator de `motor/utm.py`, centrada na própria marcação).

Uma marcação copiada de uma camada restrita leva a marca `restrito`: ela fica fora das exportações e das cópias de
segurança enquanto a pessoa não disser o contrário.
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
import re
import secrets
import struct
import zipfile
from xml.sax.saxutils import escape, quoteattr

import numpy as np

from . import camadas as mca
from . import utm
from .banco import agora

ARQUIVO = f"{mca.PASTA_SIG}/marcacoes.geojson"
TIPOS = {"Point": ["Ponto de interesse", "Locação proposta", "Afloramento", "Base ou instalação", "Acesso", "Outro"],
         "LineString": ["Traçado de duto proposto", "Falha", "Acesso", "Limite", "Outro"],
         "Polygon": ["Área de interesse", "Restrição", "Prospecto", "Outro"]}
FORMAS = {"Point": "ponto", "LineString": "linha", "Polygon": "área"}
COR_PADRAO = {"Point": "#c2255c", "LineString": "#1971c2", "Polygon": "#7048e8"}
FORMATOS = {"kml": "kml", "shapefile": "zip", "geojson": "geojson", "csv": "csv"}
MAX_MARCACOES = 5000
MAX_VERTICES = 20000


class ErroMarcacoes(ValueError):
    """A mensagem vai para a tela."""


# ===================================================================== guardar
def _caminho(pasta_projeto: str) -> str:
    return os.path.join(pasta_projeto, *ARQUIVO.split("/"))


def _ler(pasta_projeto: str) -> list[dict]:
    try:
        with open(_caminho(pasta_projeto), encoding="utf-8") as f:
            feats = json.load(f)["features"]
        return [x for x in feats if x["properties"]["id"] and x["geometry"]["type"] in TIPOS]
    except FileNotFoundError:
        return []
    except (OSError, ValueError, KeyError, TypeError) as e:       # nunca grava por cima do que não conseguiu ler
        raise ErroMarcacoes(f"Não consegui ler as suas marcações ({ARQUIVO}). O arquivo não foi alterado.") from e


def _gravar(pasta_projeto: str, feats: list[dict]) -> None:
    mca._salvar_json(_caminho(pasta_projeto), {"type": "FeatureCollection", "features": feats})


def _par(p) -> list[float]:
    x, y = float(p[0]), float(p[1])
    if not (-180 <= x <= 180 and -90 <= y <= 90):             # também recusa NaN
        raise ValueError
    return [round(x, 7), round(y, 7)]


def _sem_repetidos(pts: list) -> list:
    return [p for i, p in enumerate(pts) if not i or p != pts[i - 1]]


def geometria(geo) -> dict:
    """A geometria conferida e arredondada (1 cm). Levanta ErroMarcacoes."""
    try:
        tipo, c = geo["type"], geo["coordinates"]
        if tipo == "Point":
            return {"type": tipo, "coordinates": _par(c)}
        if tipo == "LineString":
            pts = _sem_repetidos([_par(p) for p in c])
            if len(pts) < 2:
                raise ErroMarcacoes("Uma linha precisa de pelo menos dois pontos diferentes.")
            n, out = len(pts), {"type": tipo, "coordinates": pts}
        elif tipo == "Polygon":
            aneis = []
            for a in c:
                pts = _sem_repetidos([_par(p) for p in a])
                if pts and pts[0] != pts[-1]:
                    pts.append(pts[0])
                if len(pts) >= 4:
                    aneis.append(pts)
                elif not aneis:
                    raise ErroMarcacoes("Uma área precisa de pelo menos três cantos diferentes.")
            n, out = sum(map(len, aneis)), {"type": tipo, "coordinates": aneis}
            if not aneis:
                raise ValueError
        else:
            raise ValueError
    except ErroMarcacoes:
        raise
    except (KeyError, TypeError, ValueError, IndexError):
        raise ErroMarcacoes("O desenho da marcação está inválido.") from None
    if n > MAX_VERTICES:
        raise ErroMarcacoes(f"O desenho tem mais de {MAX_VERTICES} pontos: é grande demais para uma marcação.")
    return out


def _texto(v, maximo: int) -> str:
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(v or "")).strip()[:maximo]


def _feicao(m: dict, antes: dict | None) -> dict:
    geo = geometria(m.get("geometry"))
    cor = str(m.get("cor") or "").lower()
    p = {"id": antes["properties"]["id"] if antes else str(m.get("id") or "") or secrets.token_hex(6),
         "nome": _texto(m.get("nome"), 120).replace("\n", " ") or f"{FORMAS[geo['type']].capitalize()} sem nome",
         "tipo": _texto(m.get("tipo"), 60) or TIPOS[geo["type"]][0],
         "cor": cor if re.fullmatch(r"#[0-9a-f]{6}", cor) else COR_PADRAO[geo["type"]],
         "nota": _texto(m.get("nota"), 2000), "restrito": m.get("restrito") is True,
         "criada_em": antes["properties"].get("criada_em") if antes else agora(), "mudada_em": agora()}
    return {"type": "Feature", "geometry": geo, "properties": p}


def para_tela(f: dict) -> dict:
    return {**f["properties"], "geometry": f["geometry"], **medidas(f["geometry"])}


def listar(pasta_projeto: str) -> list[dict]:
    return [para_tela(f) for f in _ler(pasta_projeto)]


def salvar(pasta_projeto: str, m: dict) -> dict:
    """Cria (id novo ou vazio) ou troca a marcação de mesmo id."""
    if not isinstance(m, dict) or not re.fullmatch(r"[0-9a-f]{0,32}", str(m.get("id") or "")):
        raise ErroMarcacoes("Marcação inválida.")
    feats = _ler(pasta_projeto)
    i = next((k for k, f in enumerate(feats) if f["properties"]["id"] == m.get("id")), None)
    if i is None and len(feats) >= MAX_MARCACOES:
        raise ErroMarcacoes(f"O projeto já tem {MAX_MARCACOES} marcações. Para muitos itens, importe um arquivo seu.")
    f = _feicao(m, feats[i] if i is not None else None)
    if i is None:
        feats.append(f)
    else:
        feats[i] = f
    _gravar(pasta_projeto, feats)
    return para_tela(f)


def apagar(pasta_projeto: str, ident: str) -> None:
    feats = _ler(pasta_projeto)
    ficam = [f for f in feats if f["properties"]["id"] != ident]
    if len(ficam) == len(feats):
        raise ErroMarcacoes("Essa marcação não existe mais.")
    _gravar(pasta_projeto, ficam)


def sem_restritas(dados: dict) -> dict:
    """O conteúdo do arquivo sem as marcações copiadas de dado restrito."""
    return {**dados, "features": [f for f in dados.get("features", []) if not (f.get("properties") or {}).get("restrito")]}


# ===================================================================== medir
def _local(lon, lat, lon0):
    """Metros numa transversa de Mercator com o meridiano central em lon0 e escala 1."""
    x, y = utm.para_utm(lat, np.asarray(lon) - lon0 + utm.meridiano_central(24), 24, True)
    return (x - utm.FALSO_LESTE) / utm.K0, (y - utm.FALSO_NORTE_SUL) / utm.K0


def comprimento_km(pts: list) -> float:
    a = np.array(pts, float)
    meio = (a[:-1, 0] + a[1:, 0]) / 2                          # cada trecho no seu próprio meridiano
    x0, y0 = _local(a[:-1, 0], a[:-1, 1], meio)
    x1, y1 = _local(a[1:, 0], a[1:, 1], meio)
    return float(np.hypot(x1 - x0, y1 - y0).sum() / 1000)


def area_km2(aneis: list) -> float:
    lon0 = float(np.mean([p[0] for p in aneis[0]]))

    def um(anel):
        a = np.array(anel, float)
        x, y = _local(a[:, 0], a[:, 1], lon0)
        x, y = x - x[0], y - y[0]
        return abs(float(np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]))) / 2e6
    return max(0.0, um(aneis[0]) - sum(um(a) for a in aneis[1:]))


def medidas(geo: dict) -> dict:
    if geo["type"] == "LineString":
        return {"km": round(comprimento_km(geo["coordinates"]), 3)}
    if geo["type"] == "Polygon":
        return {"km2": round(area_km2(geo["coordinates"]), 4)}
    return {}


def medir_feicao(geo: dict) -> dict:
    """Comprimento ou área de uma feição importada (inclusive as de várias partes)."""
    t = str((geo or {}).get("type") or "")
    if not t.startswith("Multi"):
        return medidas(geometria(geo))
    partes = [medidas(geometria({"type": t[5:], "coordinates": c})) for c in geo.get("coordinates") or []]
    return {k: round(sum(p[k] for p in partes), 4) for k in ("km", "km2") if partes and k in partes[0]}


def pocos(banco, geo: dict) -> dict:
    """Do cadastro: o poço mais perto de um ponto, ou os que ficam dentro de uma área."""
    from .viabilidade import R_TERRA_KM, _dentro
    if geo["type"] == "LineString":
        return {}
    with banco.leitura() as c:
        rows = c.execute("SELECT id, lat, lon FROM pocos WHERE lat IS NOT NULL AND lon IS NOT NULL").fetchall()
    if not rows:
        return {"sem_cadastro": True}
    lat, lon = np.array([r["lat"] for r in rows], float), np.array([r["lon"] for r in rows], float)
    if geo["type"] == "Polygon":
        dentro = np.zeros(len(rows), bool)
        for a in geo["coordinates"]:                           # par/ímpar: o buraco tira o que está nele
            dentro ^= _dentro(lon, lat, [p[0] for p in a[:-1]], [p[1] for p in a[:-1]])
        ids = sorted(rows[i]["id"] for i in np.nonzero(dentro)[0])
        return {"dentro": len(ids), "nomes": ids[:200]}
    x, y = geo["coordinates"]
    f1, f2 = math.radians(y), np.radians(lat)
    h = np.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * np.cos(f2) * np.sin(np.radians(lon - x) / 2) ** 2
    perto = np.argsort(h)[:5]
    km = {int(i): comprimento_km([[x, y], [float(lon[i]), float(lat[i])]]) if h[i] * R_TERRA_KM ** 2 < 1e4
          else 2 * R_TERRA_KM * math.asin(math.sqrt(float(h[i]))) for i in perto}
    i = min(km, key=km.get)
    return {"perto": rows[i]["id"], "perto_km": round(km[i], 3)}


# ===================================================================== exportar
def exportar(pasta_projeto: str, saida: str, formato: str, com_restritas: bool = False) -> dict:
    """Grava as marcações em `saida` ("kml", "shapefile" em .zip, "geojson" ou "csv" para o Excel)."""
    if formato not in FORMATOS:
        raise ErroMarcacoes("Formato desconhecido.")
    todas = listar(pasta_projeto)
    ms = [m for m in todas if com_restritas or not m["restrito"]]
    if not ms:
        raise ErroMarcacoes("Nenhuma marcação para exportar.")
    dados = {"kml": _kml, "shapefile": _shapefile, "geojson": _geojson, "csv": _csv}[formato](ms)
    with open(saida + ".tmp", "wb") as f:
        f.write(dados)
    os.replace(saida + ".tmp", saida)
    cortadas = sum(len(m["nota"].encode("utf-8")) > 254 for m in ms) if formato == "shapefile" else 0
    return {"n": len(ms), "restritas_fora": len(todas) - len(ms), "notas_cortadas": cortadas}


def _geojson(ms: list[dict]) -> bytes:
    feats = [{"type": "Feature", "geometry": m["geometry"],
              "properties": {k: m[k] for k in ("nome", "tipo", "cor", "nota", "km", "km2") if k in m}} for m in ms]
    return json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False, indent=1).encode("utf-8")


def _kml(ms: list[dict]) -> bytes:
    def coords(pts):
        return "<coordinates>" + " ".join(f"{x:.7f},{y:.7f},0" for x, y in pts) + "</coordinates>"
    partes = ['<?xml version="1.0" encoding="UTF-8"?>', '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>',
              "<name>Marcações do SIAPP</name>"]
    for m in ms:
        g, cor = m["geometry"], mca._cor_para_kml(m["cor"])
        if g["type"] == "Point":
            estilo, desenho = f"<IconStyle><color>{cor}</color></IconStyle>", f"<Point>{coords([g['coordinates']])}</Point>"
        elif g["type"] == "LineString":
            estilo = f"<LineStyle><color>{cor}</color><width>3</width></LineStyle>"
            desenho = f"<LineString><tessellate>1</tessellate>{coords(g['coordinates'])}</LineString>"
        else:
            estilo = f"<LineStyle><color>{cor}</color><width>2</width></LineStyle><PolyStyle><color>33{cor[2:]}</color></PolyStyle>"
            desenho = "<Polygon><tessellate>1</tessellate>" + "".join(
                f"<{b}BoundaryIs><LinearRing>{coords(a)}</LinearRing></{b}BoundaryIs>"
                for b, a in zip(["outer"] + ["inner"] * len(g["coordinates"]), g["coordinates"])) + "</Polygon>"
        dados = "".join(f"<Data name={quoteattr(k)}><value>{escape(str(m[c]))}</value></Data>"
                        for k, c in (("Tipo", "tipo"), ("Comprimento (km)", "km"), ("Área (km²)", "km2")) if c in m)
        partes.append(f"<Placemark><name>{escape(m['nome'])}</name><description>{escape(m['nota'])}</description>"
                      f"<Style>{estilo}</Style><ExtendedData>{dados}</ExtendedData>{desenho}</Placemark>")
    return "\n".join([*partes, "</Document></kml>"]).encode("utf-8")


def _csv(ms: list[dict]) -> bytes:
    def txt(v):
        v = re.sub(r"\s+", " ", v)
        return "'" + v if v[:1] in "=+-@" else v                # nome que o Excel leria como fórmula

    def num(v, casas):
        return "" if v is None else f"{v:.{casas}f}".replace(".", ",")
    f = io.StringIO()
    w = csv.writer(f, delimiter=";", lineterminator="\r\n")
    w.writerow(["nome", "tipo", "forma", "latitude (ponto ou centro)", "longitude (ponto ou centro)", "comprimento (km)",
                "área (km²)", "nota"])
    for m in ms:
        x0, y0, x1, y1 = mca.caixa({"features": [m]})
        if m["geometry"]["type"] == "Point":
            x0, y0 = x1, y1 = m["geometry"]["coordinates"]
        w.writerow([txt(m["nome"]), txt(m["tipo"]), FORMAS[m["geometry"]["type"]], num((y0 + y1) / 2, 6), num((x0 + x1) / 2, 6),
                    num(m.get("km"), 3), num(m.get("km2"), 4), txt(m["nota"])])
    return f.getvalue().encode("utf-8-sig")


_PRJ = ('GEOGCS["GCS_SIRGAS_2000",DATUM["D_SIRGAS_2000",SPHEROID["GRS_1980",6378137.0,298.257222101]],'
        'PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]]')
_CAMPOS_DBF = [("NOME", "C", 160, 0), ("TIPO", "C", 80, 0), ("COR", "C", 7, 0), ("KM", "N", 14, 3), ("KM2", "N", 16, 4),
               ("NOTA", "C", 254, 0)]


def _dbf(ms: list[dict]) -> bytes:
    out = bytearray(struct.pack("<BBBBIHH20x", 3, 126, 1, 1, len(ms), 33 + 32 * len(_CAMPOS_DBF),
                                1 + sum(c[2] for c in _CAMPOS_DBF)))
    for nome, tipo, tam, dec in _CAMPOS_DBF:
        out += struct.pack("<11sc4xBB14x", nome.encode(), tipo.encode(), tam, dec)
    out += b"\r"
    for m in ms:
        out += b" "
        for nome, tipo, tam, dec in _CAMPOS_DBF:
            v = m.get(nome.lower())
            if tipo == "N":
                out += ("" if v is None else f"{v:.{dec}f}").rjust(tam).encode()
            else:                                               # corta sem partir uma letra acentuada
                b = str(v or "").replace("\n", " ").encode("utf-8")[:tam].decode("utf-8", "ignore").encode("utf-8")
                out += b.ljust(tam)
    return bytes(out + b"\x1a")


def _shp(tipo: int, geos: list[dict]) -> tuple[bytes, bytes]:
    """(.shp, .shx) de pontos (1), linhas (3) ou áreas (5)."""
    recs, indice, caixas = bytearray(), bytearray(), []
    for k, g in enumerate(geos, 1):
        c = g["coordinates"]
        if tipo == 1:
            corpo = struct.pack("<i2d", 1, *c)
            caixas.append((*c, *c))
        else:
            partes = [c] if tipo == 3 else [a if mca._horario(a) == (i == 0) else a[::-1] for i, a in enumerate(c)]
            pts = [p for a in partes for p in a]
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            caixas.append((min(xs), min(ys), max(xs), max(ys)))
            inicios = [sum(map(len, partes[:i])) for i in range(len(partes))]
            corpo = struct.pack(f"<i4d2i{len(partes)}i", tipo, *caixas[-1], len(partes), len(pts), *inicios) + \
                struct.pack(f"<{2 * len(pts)}d", *(v for p in pts for v in p))
        indice += struct.pack(">2i", (100 + len(recs)) // 2, len(corpo) // 2)
        recs += struct.pack(">2i", k, len(corpo) // 2) + corpo
    x0, y0, x1, y1 = zip(*caixas)
    fim = struct.pack("<2i8d", 1000, tipo, min(x0), min(y0), max(x1), max(y1), 0, 0, 0, 0)
    return tuple(struct.pack(">7i", 9994, 0, 0, 0, 0, 0, (100 + len(d)) // 2) + fim + bytes(d) for d in (recs, indice))


def _shapefile(ms: list[dict]) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for forma, tipo, nome in (("Point", 1, "pontos"), ("LineString", 3, "linhas"), ("Polygon", 5, "areas")):
            grupo = [m for m in ms if m["geometry"]["type"] == forma]
            if not grupo:
                continue
            shp, shx = _shp(tipo, [m["geometry"] for m in grupo])
            for ext, dados in ((".shp", shp), (".shx", shx), (".dbf", _dbf(grupo)), (".prj", _PRJ.encode()), (".cpg", b"UTF-8")):
                z.writestr(f"marcacoes_{nome}{ext}", dados)
    return b.getvalue()
