"""Um campo diante da infraestrutura: distâncias, depleção e áreas protegidas (primeiro passo da viabilidade de
injetar CO₂ ou H₂ num campo depletado).

- **Polígono do campo**: o da ANP (vértices da área de produção, guardados ao baixar a
  produção), senão o da camada "Campos de produção" da ANP, senão o contorno convexo dos
  poços do campo no cadastro — e a resposta diz qual foi usado.
- **Distâncias** do polígono até a feição mais próxima de cada camada guardada em `sig/`
  (gasoduto de transporte, duto de escoamento, UPGN, city gate, projeto de H₂, termelétrica,
  porto…). Zero quando a feição toca ou atravessa o campo. O par de pontos mais próximo sai
  de uma projeção azimutal equidistante centrada no campo; a distância informada é a
  geodésica (haversine) entre esses dois pontos.
- **Depleção**: a fração do volume in place já produzida, pelo sumário do Plano de
  Desenvolvimento (data do BAR) e, quando a produção mensal baixada vai além dessa data, a
  mesma fração atualizada com o que foi produzido depois — indicada como estimativa.

- **Situação**: a EPE publica juntos os dutos e as UPGNs que existem e os que são só plano. O padrão mede só o que
  existe e está em operação; o que ficou de fora é contado em `fora_da_conta`.
- **Áreas protegidas**: quais cobrem o próprio campo (`areas_no_campo`) e quais a linha reta até cada infraestrutura
  atravessa (`cruzamentos_linha`).

O custo do duto, a capacidade de injeção e o indicador ficam em `motor/economia.py`.
"""

from __future__ import annotations

import json
import math
import os
import re

import numpy as np

from . import camadas as mca
from . import producao as mpr
from .banco import Banco

R_TERRA_KM = 6371.0088
# camadas usadas nas distâncias (as que fazem sentido para injeção); rótulo curto e campos a mostrar
ALVOS = [
    ("epe_gasodutos_transporte", "Gasoduto de transporte", ["Nome_Dut_1", "Diam_Pol_x", "Transporta", "Categoria"]),
    ("epe_dutos_escoamento", "Duto de escoamento", ["DUTO_ID", "DIAM_POL", "FLUIDO", "INST_ORIG", "INST_DEST", "Categoria"]),
    ("epe_gasodutos_distribuicao", "Gasoduto de distribuição", ["Distrib", "UF"]),
    ("epe_upgn", "UPGN", ["Nome", "MMm3d", "Situacao", "Municipio"]),
    ("epe_compressao", "Estação de compressão", ["Nome", "Municipio"]),
    ("epe_citygates", "City gate", ["Nome", "Municipio", "Transporta", "Segmento"]),
    ("epe_terminais_gnl", "Terminal de GNL", ["Nome", "Municipio"]),
    ("epe_h2_projetos", "Hidrogênio verde (unidade ou projeto)", ["Nome", "Capacidade", "Finalidade", "Estagio", "Local"]),
    ("epe_termeletricas_fosseis", "Termelétrica fóssil (fonte de CO₂)", ["nome", "potencia", "combust", "propriet"]),
    ("ibge_dutos", "Duto (IBGE)", ["nome", "mattransp", "situacaofi"]),
    ("ibge_termeletricas", "Termelétrica (IBGE)", ["nome", "potenciaou", "tipocombus"]),
    ("ibge_portos", "Porto", ["nome", "administra", "tipotransp"]),
    ("ibge_cidades", "Cidade (sede municipal)", ["nome", "nomeabrev", "geocodigo"]),
]


def alvos(pasta_projeto: str | None = None) -> list[tuple]:
    """`ALVOS` e os dutos de arquivos seus que você mandou usar aqui: (id, rótulo, atributos mostrados)."""
    if not pasta_projeto:
        return list(ALVOS)
    meus = [r for r in mca.indice(pasta_projeto)["camadas"].values() if isinstance(r, dict) and r.get("viabilidade")]
    return ALVOS + [(r["id"], f"{r['nome']} (arquivo seu)", list(dict.fromkeys(c for c in [r.get("coluna_nome"), *r.get("campos", [])]
                     if c and c != "_estilo"))[:3]) for r in sorted(meus, key=lambda r: r["nome"].lower())]


class ErroViabilidade(ValueError):
    pass


# ====================================================================== geometria
class Plano:
    """Projeção azimutal equidistante (esfera) centrada em (lat0, lon0): km."""

    def __init__(self, lat0: float, lon0: float):
        self.f0, self.l0 = math.radians(lat0), math.radians(lon0)

    def xy(self, lat, lon):
        f, l = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
        dl = l - self.l0
        cosc = np.sin(self.f0) * np.sin(f) + np.cos(self.f0) * np.cos(f) * np.cos(dl)
        c = np.arccos(np.clip(cosc, -1, 1))
        k = np.where(c < 1e-12, 1.0, c / np.where(np.sin(c) == 0, 1, np.sin(c)))
        x = R_TERRA_KM * k * np.cos(f) * np.sin(dl)
        y = R_TERRA_KM * k * (np.cos(self.f0) * np.sin(f) - np.sin(self.f0) * np.cos(f) * np.cos(dl))
        return x, y

    def latlon(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        rho = np.hypot(x, y)
        c = rho / R_TERRA_KM
        with np.errstate(invalid="ignore", divide="ignore"):
            f = np.arcsin(np.cos(c) * np.sin(self.f0) + np.where(rho == 0, 0, y * np.sin(c) * np.cos(self.f0) / rho))
            l = self.l0 + np.arctan2(x * np.sin(c), rho * np.cos(self.f0) * np.cos(c) - y * np.sin(self.f0) * np.sin(c))
        return np.degrees(f), np.degrees(l)


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    f1, f2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * R_TERRA_KM * math.asin(min(1.0, math.sqrt(a)))


def _cruzam(a, b, c, d) -> np.ndarray:
    """Segmentos a→b (n) cruzam c→d (m)? matriz n×m."""
    def orient(p, q, r):
        return (q[0][:, None] - p[0][:, None]) * (r[1][None] - p[1][:, None]) - \
               (q[1][:, None] - p[1][:, None]) * (r[0][None] - p[0][:, None])
    o1 = orient(a, b, c)
    o2 = orient(a, b, d)
    o3 = -((d[0][None] - c[0][None]) * (a[1][:, None] - c[1][None]) - (d[1][None] - c[1][None]) * (a[0][:, None] - c[0][None]))
    o4 = -((d[0][None] - c[0][None]) * (b[1][:, None] - c[1][None]) - (d[1][None] - c[1][None]) * (b[0][:, None] - c[0][None]))
    return (o1 * o2 <= 0) & (o3 * o4 <= 0)


def _dentro(px, py, poli_x, poli_y) -> np.ndarray:
    """Pontos dentro do polígono (raio par/ímpar)."""
    px, py = np.atleast_1d(px), np.atleast_1d(py)
    dentro = np.zeros(px.shape, bool)
    n = len(poli_x)
    j = n - 1
    for i in range(n):
        xi, yi, xj, yj = poli_x[i], poli_y[i], poli_x[j], poli_y[j]
        cruza = ((yi > py) != (yj > py)) & (px < (xj - xi) * (py - yi) / ((yj - yi) or 1e-300) + xi)
        dentro ^= cruza
        j = i
    return dentro


def _partes(geo) -> tuple[list, list]:
    """(pontos, linhas) de uma geometria GeoJSON; polígonos entram pelos anéis."""
    t, c = geo["type"], geo["coordinates"]
    if t == "Point":
        return [c], []
    if t == "MultiPoint":
        return list(c), []
    if t == "LineString":
        return [], [c]
    if t == "MultiLineString":
        return [], list(c)
    if t == "Polygon":
        return [], list(c)
    if t == "MultiPolygon":
        return [], [anel for p in c for anel in p]
    return [], []


# ====================================================================== polígono do campo
def poligono_campo(banco: Banco, pasta_projeto: str, campo: str) -> tuple[list[list[float]], str]:
    """[[lat, lon], …] fechado, e de onde veio."""
    ficha = mpr.campo_guardado(banco, campo) or {}
    if ficha.get("poligono") and len(ficha["poligono"]) >= 3:
        return _fechar(ficha["poligono"]), "ANP — vértices da área do campo"
    caminho = os.path.join(pasta_projeto, mca.PASTA_SIG, "anp", "anp_campos_producao.geojson")
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as f:
            g = json.load(f)
        alvo = mpr.chave_campo(campo)
        for feat in g["features"]:
            if mpr.chave_campo(str((feat.get("properties") or {}).get("NOM_CAMPO", ""))) == alvo:
                geo = feat["geometry"]
                anel = geo["coordinates"][0] if geo["type"] == "Polygon" else \
                    max((p[0] for p in geo["coordinates"]), key=len)
                return _fechar([[b, a] for a, b in anel]), "ANP — camada Campos de produção"
    with banco.conexao() as c:
        rows = c.execute("SELECT campo, lat, lon FROM pocos WHERE lat IS NOT NULL AND lon IS NOT NULL").fetchall()
    alvo = mpr.chave_campo(campo)
    pts = np.array([(r["lon"], r["lat"]) for r in rows if mpr.chave_campo(r["campo"] or "") == alvo], float)
    if len(pts) >= 3:
        from .bloco import contorno_convexo
        h = contorno_convexo(pts)
        if len(h) >= 3:
            return _fechar([[float(b), float(a)] for a, b in h]), "contorno convexo dos poços do cadastro"
    raise ErroViabilidade(f"Sem polígono para o campo {campo}: baixe a produção do campo (traz os vértices da ANP) "
                          "ou a camada Campos de produção.")


def _fechar(pts: list) -> list:
    pts = [[float(a), float(b)] for a, b in pts]
    if pts[0] != pts[-1]:
        pts.append(pts[0])
    return pts


# ====================================================================== distâncias
# atributo que diz se a feição existe ou é só plano, nas camadas que misturam os dois
CAMPO_SITUACAO = {"epe_gasodutos_transporte": "Categoria", "epe_dutos_escoamento": "Categoria",
                  "epe_upgn": "Situacao", "ibge_dutos": "situacaofi"}
_PLANEJADA = ("indicativ", "previst", "autorizad", "planejad", "projet", "em constru")
_PARADA = ("fora de opera", "abandonad", "destru", "desativ")


def situacao_feicao(ident: str, props: dict | None) -> str:
    """"existente", "planejada" ou "parada", pelo atributo da própria camada. Sem o atributo, conta como existente."""
    valor = str((props or {}).get(CAMPO_SITUACAO.get(ident, ""), "") or "").strip().lower()
    if valor.startswith(_PLANEJADA):
        return "planejada"
    return "parada" if valor.startswith(_PARADA) else "existente"


def _filtrar_situacao(ident: str, g: dict, incluir_planejadas: bool) -> tuple[dict, dict]:
    """(camada só com o que entra na conta, {"planejada": n, "parada": n} do que ficou de fora)."""
    if incluir_planejadas or ident not in CAMPO_SITUACAO:
        return g, {}
    dentro, fora = [], {}
    for feat in g.get("features", []):
        sit = situacao_feicao(ident, feat.get("properties"))
        if sit == "existente":
            dentro.append(feat)
        else:
            fora[sit] = fora.get(sit, 0) + 1
    return {**g, "features": dentro}, fora


def distancias(pasta_projeto: str, poligono: list[list[float]], incluir_planejadas: bool = False) -> list[dict]:
    """Para cada camada guardada em sig/: a feição mais próxima do campo e a distância. O padrão mede só a
    infraestrutura que existe; `incluir_planejadas` traz também a planejada e a fora de operação."""
    anel = np.array([[p[1], p[0]] for p in poligono], float)
    idx = mca.indice(pasta_projeto)["camadas"]
    out = []
    for ident, rotulo, campos in alvos(pasta_projeto):
        reg = idx.get(ident)
        if not reg:
            out.append({"id": ident, "rotulo": rotulo, "baixada": False})
            continue
        with open(os.path.join(pasta_projeto, reg["arquivo"]), encoding="utf-8") as f:
            g, fora = _filtrar_situacao(ident, json.load(f), incluir_planejadas)
        base = {"id": ident, "rotulo": rotulo, "baixada": True, "fora_da_conta": fora}
        r = distancia_area([anel], _indice_alvo(g))
        if r is None:
            out.append({**base, "feicoes": reg.get("feicoes", 0), "distancia_km": None})
            continue
        km, pc, pf, fi, toca = r
        props = g["features"][fi].get("properties") or {}
        out.append({**base, "fonte": "Arquivo seu" if reg.get("fonte") == mca.FONTE_MINHAS else reg.get("fonte"), "baixado_em": reg.get("baixado_em"),
                    "distancia_km": 0.0 if toca else round(km, 2), "toca_o_campo": toca,
                    "situacao": situacao_feicao(ident, props),
                    "ponto_campo": [round(float(pc[0]), 6), round(float(pc[1]), 6)],
                    "ponto_feicao": [round(float(pf[0]), 6), round(float(pf[1]), 6)],
                    "feicao": {k: props.get(k) for k in campos if props.get(k) not in (None, "", " ")}})
    return out


# ====================================================================== depleção
def deplecao(banco: Banco, campo: str) -> dict | None:
    """Fração do in place já produzida, pelo PD e, se der, atualizada com a produção mensal."""
    ficha = mpr.campo_guardado(banco, campo) or {}
    pd = ficha.get("pd")
    if not pd or not pd.get("in_place"):
        return None
    vip, acu = pd["in_place"], pd.get("acumulada") or {}

    def gas(d):
        if d.get("gas_total_milhoes_m3") is not None:
            return d["gas_total_milhoes_m3"]
        g = [d.get(k) for k in ("gas_associado_milhoes_m3", "gas_nao_associado_milhoes_m3") if d.get(k) is not None]
        return sum(g) if g else None
    data = acu.get("data") or vip.get("data")
    corte = None
    if data and len(data) == 10:                      # 31/12/2021 → 2021-12
        corte = f"{data[6:10]}-{data[3:5]}"
    depois = None
    if corte:
        with banco.conexao() as c:
            r = c.execute("SELECT MAX(periodo) AS ate, MIN(periodo) AS de, SUM(oleo_m3) AS oleo, "
                          "SUM(COALESCE(gas_assoc_mil_m3, 0) + COALESCE(gas_nassoc_mil_m3, 0)) AS gas "
                          "FROM producao_poco WHERE campo = ? AND periodo > ?", (mpr.chave_campo(campo), corte)).fetchone()
            continua = c.execute("SELECT COUNT(*) FROM producao_poco WHERE campo = ? AND substr(periodo, 1, 7) = ?",
                                 (mpr.chave_campo(campo), _mes_seguinte(corte))).fetchone()[0]
        if r and r["ate"] and continua:              # só soma se a série começa logo depois da data do PD
            depois = {"de": r["de"], "ate": r["ate"], "oleo_milhoes_m3": (r["oleo"] or 0) / 1e6,
                      "gas_milhoes_m3": (r["gas"] or 0) / 1e3}
    out = {"fonte": pd.get("fonte"), "data_pd": data, "url_pd": pd.get("url")}
    for nome, vin, np_ in (("oleo", vip.get("oleo_milhoes_m3"), acu.get("oleo_milhoes_m3")),
                           ("gas", gas(vip), gas(acu))):
        if not vin:
            continue
        d = {"in_place_milhoes_m3": vin, "produzido_pd_milhoes_m3": np_,
             "fracao_pd": round(np_ / vin, 4) if np_ is not None else None}
        if depois and np_ is not None:
            extra = depois["oleo_milhoes_m3"] if nome == "oleo" else depois["gas_milhoes_m3"]
            d.update(produzido_depois_milhoes_m3=round(extra, 4), ate=depois["ate"],
                     fracao_atual_estimada=round((np_ + extra) / vin, 4))
        out[nome] = d
    return out


def _mes_seguinte(p: str) -> str:
    a, m = int(p[:4]), int(p[5:7])
    return f"{a + (m == 12)}-{m % 12 + 1:02d}"


def ambiente_campo(banco: Banco, pasta_projeto: str, campo: str) -> str | None:
    """"terra", "mar" ou "terra e mar": pela ficha da ANP, senão pela camada de campos, senão pelos poços."""
    def ler(texto) -> str | None:
        t = str(texto or "").strip().lower()
        achou = [n for n in ("terra", "mar") if re.search(rf"\b{n}", t)]
        return " e ".join(achou) or None
    ficha = (mpr.campo_guardado(banco, campo) or {}).get("ficha") or {}
    if ler(ficha.get("ambiente")):
        return ler(ficha["ambiente"])
    alvo = mpr.chave_campo(campo)
    caminho = os.path.join(pasta_projeto, mca.PASTA_SIG, "anp", "anp_campos_producao.geojson")
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as f:
            for feat in json.load(f)["features"]:
                p = feat.get("properties") or {}
                if mpr.chave_campo(str(p.get("NOM_CAMPO", ""))) == alvo and ler(p.get("Localizaca")):
                    return ler(p["Localizaca"])
    with banco.conexao() as c:
        rows = c.execute("SELECT DISTINCT campo, terra_mar FROM pocos WHERE campo IS NOT NULL "
                         "AND terra_mar IS NOT NULL").fetchall()
    letras = {str(r["terra_mar"]).strip().upper()[:1] for r in rows if mpr.chave_campo(r["campo"]) == alvo}
    return " e ".join(n for n, l in (("terra", "T"), ("mar", "M")) if l in letras) or None


def relatorio(banco: Banco, pasta_projeto: str, campo: str, incluir_planejadas: bool = False) -> dict:
    poli, fonte = poligono_campo(banco, pasta_projeto, campo)
    return {"campo": campo, "poligono": poli, "fonte_poligono": fonte, "incluir_planejadas": incluir_planejadas,
            "ambiente": ambiente_campo(banco, pasta_projeto, campo),
            "distancias": distancias(pasta_projeto, poli, incluir_planejadas), "deplecao": deplecao(banco, campo),
            "protegidas": areas_no_campo(pasta_projeto, poli)}


# ====================================================================== restrições ambientais (0.52)
CAMADAS_AMBIENTAIS = [("icmbio_ucs", "Unidade de Conservação federal", ["nomeuc", "grupouc", "esferaadm", "biomas"]),
                      ("terras_indigenas", "Terra indígena", None)]
PASSO_AMOSTRA_KM = 0.1


def _nome_feicao(props: dict, preferidos) -> str:
    for k in (preferidos or []) + ["nomeuc", "terrai_nom", "nome", "NOME", "name", "terra_indigena", "TERRAI_NOM"]:
        if props.get(k) not in (None, "", " "):
            return str(props[k])
    for v in props.values():
        if isinstance(v, str) and v.strip():
            return v.strip()
    return "(sem nome)"


def _poligonos(geo) -> list[tuple[list, list]]:
    """[(anel externo lon, lat)…] de um Polygon/MultiPolygon do GeoJSON, ignorando furos."""
    if not geo:
        return []
    if geo["type"] == "Polygon":
        partes = [geo["coordinates"]]
    elif geo["type"] == "MultiPolygon":
        partes = geo["coordinates"]
    else:
        return []
    return [([c[0] for c in poly[0]], [c[1] for c in poly[0]]) for poly in partes if poly and poly[0]]


def cruzamentos_linha(pasta_projeto: str, a: list[float], b: list[float]) -> dict:
    """Em quais áreas protegidas (UCs federais do ICMBio e terras indígenas importadas) a linha reta a→b entra.
    `a`, `b`: [lat, lon]. Amostra a linha de 0,1 em 0,1 km; o quilômetro dentro é aproximado por essa amostragem
    (erro de até ~0,1 km por entrada). É a linha reta, não um traçado real: serve de triagem, não de licenciamento."""
    n = max(2, int(math.ceil(haversine_km(a[0], a[1], b[0], b[1]) / PASSO_AMOSTRA_KM)) + 1)
    lat = np.linspace(a[0], b[0], n)
    lon = np.linspace(a[1], b[1], n)
    km = haversine_km(a[0], a[1], b[0], b[1])
    passo = km / (n - 1) if n > 1 else 0.0
    idx = mca.indice(pasta_projeto)["camadas"]
    achados, camadas = [], []
    for ident, rotulo, campos in CAMADAS_AMBIENTAIS:
        reg = idx.get(ident)
        if not reg:
            camadas.append({"id": ident, "rotulo": rotulo, "baixada": False})
            continue
        camadas.append({"id": ident, "rotulo": rotulo, "baixada": True, "fonte": reg.get("fonte"),
                        "baixado_em": reg.get("baixado_em")})
        with open(os.path.join(pasta_projeto, reg["arquivo"]), encoding="utf-8") as f:
            g = json.load(f)
        for feat in g.get("features", []):
            dentro = np.zeros(n, bool)
            for xs, ys in _poligonos(feat.get("geometry")):
                x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
                cand = (lon >= x0) & (lon <= x1) & (lat >= y0) & (lat <= y1)
                if cand.any():
                    dentro[cand] |= _dentro(lon[cand], lat[cand], np.asarray(xs), np.asarray(ys))
            if dentro.any():
                props = feat.get("properties") or {}
                achados.append({"camada": ident, "rotulo": rotulo, "nome": _nome_feicao(props, campos),
                                "km_dentro": round(float(dentro.sum()) * passo, 2),
                                "atributos": {k: props.get(k) for k in (campos or []) if props.get(k) not in (None, "", " ")}})
    achados.sort(key=lambda x: -x["km_dentro"])
    return {"comprimento_km": round(km, 2), "cruza": achados, "camadas": camadas}


def areas_no_campo(pasta_projeto: str, poligono: list[list[float]]) -> dict:
    """Áreas protegidas (camadas baixadas) que cobrem o próprio campo, com a parte aproximada do campo que fica dentro
    (malha de 60 × 60 pontos no retângulo do campo). Sobreposição menor que a malha aparece com fração 0."""
    la, lo = np.array([p[0] for p in poligono]), np.array([p[1] for p in poligono])
    gx, gy = np.meshgrid(np.linspace(lo.min(), lo.max(), 60), np.linspace(la.min(), la.max(), 60))
    gx, gy = gx.ravel(), gy.ravel()
    no_campo = _dentro(gx, gy, lo, la)
    gx, gy = gx[no_campo], gy[no_campo]
    idx = mca.indice(pasta_projeto)["camadas"]
    achados, camadas = [], []
    for ident, rotulo, campos in CAMADAS_AMBIENTAIS:
        reg = idx.get(ident)
        camadas.append({"id": ident, "rotulo": rotulo, "baixada": bool(reg)})
        if not reg:
            continue
        with open(os.path.join(pasta_projeto, reg["arquivo"]), encoding="utf-8") as f:
            g = json.load(f)
        for feat in g.get("features", []):
            dentro, toca = np.zeros(len(gx), bool), False
            for xs, ys in _poligonos(feat.get("geometry")):
                xs, ys = np.asarray(xs, float), np.asarray(ys, float)
                if xs.max() < lo.min() or xs.min() > lo.max() or ys.max() < la.min() or ys.min() > la.max():
                    continue
                dentro |= _dentro(gx, gy, xs, ys)
                toca = toca or bool(_dentro(lo[:1], la[:1], xs, ys)[0] or _dentro(xs[:1], ys[:1], lo, la)[0] or
                                    _cruzam((lo[:-1], la[:-1]), (lo[1:], la[1:]), (xs[:-1], ys[:-1]), (xs[1:], ys[1:])).any())
            if toca or dentro.any():
                achados.append({"camada": ident, "rotulo": rotulo, "nome": _nome_feicao(feat.get("properties") or {}, campos),
                                "fracao": round(float(dentro.mean()), 3) if len(gx) else 0.0})
    achados.sort(key=lambda x: -x["fracao"])
    return {"areas": achados, "camadas": camadas}


def restricoes_do_relatorio(pasta_projeto: str, distancias_: list[dict]) -> list[dict]:
    """Para cada infraestrutura medida (com os dois pontos da menor distância), as áreas protegidas que a linha reta cruza."""
    saida = []
    for d in distancias_:
        if not d.get("ponto_campo") or not d.get("ponto_feicao") or d.get("toca_o_campo"):
            continue
        r = cruzamentos_linha(pasta_projeto, d["ponto_campo"], d["ponto_feicao"])
        saida.append({"id": d["id"], "rotulo": d["rotulo"], "distancia_km": d.get("distancia_km"), **r})
    return saida


COLUNAS_CSV = ["camada", "fonte", "situacao", "distancia_km", "toca_o_campo", "lat_campo", "lon_campo", "lat_feicao", "lon_feicao",
               "atributos"]


def linhas_csv(rel: dict) -> list[list]:
    out = []
    for d in rel["distancias"]:
        if not d.get("baixada") or d.get("distancia_km") is None:
            continue
        out.append([d["rotulo"], d.get("fonte"), d.get("situacao", ""), d["distancia_km"], "sim" if d["toca_o_campo"] else "não",
                    *d["ponto_campo"], *d["ponto_feicao"],
                    "; ".join(f"{k}={v}" for k, v in d["feicao"].items())])
    return out


# ====================================================================== áreas em lote
# blocos exploratórios ou campos inteiros contra uma camada (ex.: a distância de cada bloco ao
# gasoduto mais próximo — o estudo do PIBIC)
AREAS = [
    ("anp_blocos_exploratorios", "Blocos exploratórios", "NOM_BLOCO",
     ["NOM_BACIA", "OPERADOR_C", "AMBIENTE", "RODADA", "AREA_TOTAL"]),
    ("anp_campos_producao", "Campos de produção", "NOM_CAMPO",
     ["NOM_BACIA", "OPERADOR_C", "Localizaca", "FLUIDO_PRI", "ETAPA"]),
]


def _indice_alvo(g: dict) -> dict:
    """Todos os segmentos e pontos de uma camada, em lon/lat, com a feição de cada um."""
    sa, sb, sf, pt, pf = [], [], [], [], []
    for i, feat in enumerate(g.get("features", [])):
        geo = feat.get("geometry")
        if not geo:
            continue
        pontos, linhas = _partes(geo)
        for p in pontos:
            pt.append(p[:2])
            pf.append(i)
        for linha in linhas:
            L = np.asarray(linha, float)[:, :2]
            if len(L) == 1:
                pt.append(L[0])
                pf.append(i)
            elif len(L) > 1:
                sa.append(L[:-1])
                sb.append(L[1:])
                sf.append(np.full(len(L) - 1, i))
    vazio = np.zeros((0, 2))
    return {"sa": np.vstack(sa) if sa else vazio, "sb": np.vstack(sb) if sb else vazio,
            "sf": np.concatenate(sf) if sf else np.zeros(0, int),
            "pt": np.asarray(pt, float).reshape(-1, 2), "pf": np.asarray(pf, int)}


def _pt_segs(px, py, ax, ay, bx, by):
    """Distância de cada ponto (k) a cada segmento (s): matrizes k×s, e o ponto mais próximo."""
    dx, dy = (bx - ax)[None, :], (by - ay)[None, :]
    l2 = dx * dx + dy * dy
    t = ((px[:, None] - ax[None, :]) * dx + (py[:, None] - ay[None, :]) * dy) / np.where(l2 > 0, l2, 1)
    t = np.clip(np.where(l2 > 0, t, 0), 0, 1)
    qx, qy = ax[None, :] + t * dx, ay[None, :] + t * dy
    return np.hypot(px[:, None] - qx, py[:, None] - qy), qx, qy


def _menor(px, py, ax, ay, bx, by, bloco=200000):
    """(d, i_ponto, j_segmento, qx, qy) do par mais próximo, em pedaços para não estourar a memória."""
    melhor = None
    passo = max(1, bloco // max(1, len(ax)))
    for k0 in range(0, len(px), passo):
        d, qx, qy = _pt_segs(px[k0:k0 + passo], py[k0:k0 + passo], ax, ay, bx, by)
        i, j = np.unravel_index(int(np.argmin(d)), d.shape)
        if melhor is None or d[i, j] < melhor[0]:
            melhor = (float(d[i, j]), k0 + i, j, float(qx[i, j]), float(qy[i, j]))
    return melhor


def distancia_area(aneis: list[np.ndarray], alvo: dict, margem0: float = 0.1):
    """Menor distância entre os polígonos (anéis externos, lon/lat fechados) e a camada-alvo.
    Devolve (km, (lat, lon) na área, (lat, lon) na feição, índice da feição, toca) ou None."""
    todos = np.vstack(aneis)
    lo0, la0 = float(todos[:, 0].mean()), float(todos[:, 1].mean())
    mn, mx = todos.min(axis=0), todos.max(axis=0)
    plano = Plano(la0, lo0)
    sa, sb, pt = alvo["sa"], alvo["sb"], alvo["pt"]
    if not len(sa) and not len(pt):
        return None
    coslat = max(0.2, math.cos(math.radians(max(abs(mn[1]), abs(mx[1])))))
    margem = margem0
    while True:
        lo_min, la_min, lo_max, la_max = mn[0] - margem, mn[1] - margem, mx[0] + margem, mx[1] + margem
        cs = np.zeros(len(sa), bool)
        if len(sa):
            cs = ((np.maximum(sa[:, 0], sb[:, 0]) >= lo_min) & (np.minimum(sa[:, 0], sb[:, 0]) <= lo_max) &
                  (np.maximum(sa[:, 1], sb[:, 1]) >= la_min) & (np.minimum(sa[:, 1], sb[:, 1]) <= la_max))
        cp = np.zeros(len(pt), bool)
        if len(pt):
            cp = ((pt[:, 0] >= lo_min) & (pt[:, 0] <= lo_max) & (pt[:, 1] >= la_min) & (pt[:, 1] <= la_max))
        if not cs.any() and not cp.any():
            if margem > 400:
                return None
            margem *= 4
            continue
        r = _distancia_area_candidatos(aneis, plano, alvo, np.nonzero(cs)[0], np.nonzero(cp)[0])
        km = r[0]
        precisa = km / (111.2 * coslat) * 1.05      # margem (graus) que garante o mais próximo
        if precisa <= margem or margem > 400:
            return r
        margem = precisa


def _distancia_area_candidatos(aneis, plano, alvo, js, ks):
    sa, sb, pt = alvo["sa"][js], alvo["sb"][js], alvo["pt"][ks]
    if len(sa):
        ax, ay = plano.xy(sa[:, 1], sa[:, 0])
        bx, by = plano.xy(sb[:, 1], sb[:, 0])
        # primeira poda, pelas caixas: o mais próximo está a no máximo `teto` (um vértice da área até um extremo), então
        # sai todo segmento cuja caixa fica mais longe que isso da caixa da área
        tx, ty = plano.xy(np.concatenate([a[:, 1] for a in aneis]), np.concatenate([a[:, 0] for a in aneis]))
        teto = float(np.hypot(ax - tx[0], ay - ty[0]).min())
        fx = np.maximum(0, np.maximum(np.minimum(ax, bx) - tx.max(), tx.min() - np.maximum(ax, bx)))
        fy = np.maximum(0, np.maximum(np.minimum(ay, by) - ty.max(), ty.min() - np.maximum(ay, by)))
        perto = np.hypot(fx, fy) <= teto + 1e-9
        js, ax, ay, bx, by = js[perto], ax[perto], ay[perto], bx[perto], by[perto]
        sa = sa[perto]
    if len(pt):
        qx_, qy_ = plano.xy(pt[:, 1], pt[:, 0])
    melhor = None                                    # (d, (x,y) área, (x,y) feição, índice da feição)
    for anel in aneis:
        rx, ry = plano.xy(anel[:, 1], anel[:, 0])
        ex0, ey0, ex1, ey1 = rx[:-1], ry[:-1], rx[1:], ry[1:]
        # toca: ponto ou vértice dentro, ou segmento cruzando a borda
        if len(pt):
            den = _dentro(qx_, qy_, rx, ry)
            if den.any():
                k = int(np.argmax(den))
                return (0.0, plano.latlon(qx_[k], qy_[k]), plano.latlon(qx_[k], qy_[k]), int(alvo["pf"][ks[k]]), True)
        if len(sa):
            den = _dentro(ax, ay, rx, ry)
            if den.any():
                k = int(np.argmax(den))
                return (0.0, plano.latlon(ax[k], ay[k]), plano.latlon(ax[k], ay[k]), int(alvo["sf"][js[k]]), True)
            # poda: a distância de um segmento é ≥ (distância a um extremo − comprimento); só ficam
            # os segmentos cujo limite inferior não passa do melhor par vértice–extremo
            vx, vy = rx[:-1], ry[:-1]
            lb = np.full(len(ax), np.inf)
            ub = np.inf
            passo = max(1, 2000000 // max(1, len(vx)))
            for j0 in range(0, len(ax), passo):
                sl = slice(j0, j0 + passo)
                da = np.hypot(vx[:, None] - ax[None, sl], vy[:, None] - ay[None, sl]).min(axis=0)
                db = np.hypot(vx[:, None] - bx[None, sl], vy[:, None] - by[None, sl]).min(axis=0)
                ub = min(ub, float(da.min()), float(db.min()))
                lb[sl] = np.minimum(da, db) - np.hypot(bx[sl] - ax[sl], by[sl] - ay[sl])
            ks_ = np.nonzero(lb <= ub + 1e-9)[0]
            cax, cay, cbx, cby = ax[ks_], ay[ks_], bx[ks_], by[ks_]
            c = _cruzam((ex0, ey0), (ex1, ey1), (cax, cay), (cbx, cby))
            if c.any():
                i, j = np.argwhere(c)[0]
                p = plano.latlon(ex0[i], ey0[i])
                return (0.0, p, p, int(alvo["sf"][js[ks_[j]]]), True)
            # vértices da área → segmentos; extremos dos segmentos → bordas da área
            r = _menor(vx, vy, cax, cay, cbx, cby)
            if melhor is None or r[0] < melhor[0]:
                melhor = (r[0], (vx[r[1]], vy[r[1]]), (r[3], r[4]), int(alvo["sf"][js[ks_[r[2]]]]))
            for X, Y in ((cax, cay), (cbx, cby)):
                r = _menor(X, Y, ex0, ey0, ex1, ey1)
                if r[0] < melhor[0]:
                    melhor = (r[0], (r[3], r[4]), (X[r[1]], Y[r[1]]), int(alvo["sf"][js[ks_[r[1]]]]))
        if len(pt):
            r = _menor(qx_, qy_, ex0, ey0, ex1, ey1)
            if melhor is None or r[0] < melhor[0]:
                melhor = (r[0], (r[3], r[4]), (qx_[r[1]], qy_[r[1]]), int(alvo["pf"][ks[r[1]]]))
    d, pa, pf_, fi = melhor
    la_a, lo_a = plano.latlon(*pa)
    la_f, lo_f = plano.latlon(*pf_)
    km = haversine_km(float(la_a), float(lo_a), float(la_f), float(lo_f))
    return (km, (float(la_a), float(lo_a)), (float(la_f), float(lo_f)), fi, False)


def _aneis_externos(geo) -> list[np.ndarray]:
    if geo["type"] == "Polygon":
        return [np.asarray(geo["coordinates"][0], float)[:, :2]]
    if geo["type"] == "MultiPolygon":
        return [np.asarray(p[0], float)[:, :2] for p in geo["coordinates"]]
    return []


def distancias_areas(pasta_projeto: str, ident_areas: str, ident_alvo: str, progresso=None,
                     cancelar=None, incluir_planejadas: bool = False) -> dict:
    """Cada área (bloco exploratório ou campo) contra a feição mais próxima da camada-alvo (só a que existe, a não
    ser com `incluir_planejadas`)."""
    idx = mca.indice(pasta_projeto)["camadas"]
    area_info = next((a for a in AREAS if a[0] == ident_areas), None)
    alvo_info = next((a for a in alvos(pasta_projeto) if a[0] == ident_alvo), None)
    if area_info is None or alvo_info is None:
        raise ErroViabilidade("Camada de áreas ou de infraestrutura desconhecida.")
    for ident, nome in ((ident_areas, area_info[1]), (ident_alvo, alvo_info[1])):
        if ident not in idx:
            raise ErroViabilidade(f"Baixe antes a camada {nome} (quadro Camadas geográficas).")
    with open(os.path.join(pasta_projeto, idx[ident_areas]["arquivo"]), encoding="utf-8") as f:
        ga = json.load(f)
    with open(os.path.join(pasta_projeto, idx[ident_alvo]["arquivo"]), encoding="utf-8") as f:
        gt, fora = _filtrar_situacao(ident_alvo, json.load(f), incluir_planejadas)
    alvo = _indice_alvo(gt)
    _, rot_areas, campo_nome, campos_area = area_info
    linhas = []
    feats = ga.get("features", [])
    for i, feat in enumerate(feats):
        if cancelar and cancelar():
            break
        if progresso and i % 25 == 0:
            progresso(f"{rot_areas}: {i} de {len(feats)}…")
        geo = feat.get("geometry")
        aneis = _aneis_externos(geo) if geo else []
        aneis = [a for a in aneis if len(a) >= 4]
        if not aneis:
            continue
        r = distancia_area(aneis, alvo)
        props = feat.get("properties") or {}
        base = {"indice": i, "nome": str(props.get(campo_nome) or f"#{i}"),
                "atributos": {k: props.get(k) for k in campos_area if props.get(k) not in (None, "", " ")}}
        if r is None:
            linhas.append({**base, "distancia_km": None})
            continue
        km, pa, pf_, fi, toca = r
        pt = (gt["features"][fi].get("properties") or {})
        linhas.append({**base, "distancia_km": round(0.0 if toca else km, 3), "toca": toca,
                       "situacao": situacao_feicao(ident_alvo, pt),
                       "ponto_area": [round(pa[0], 6), round(pa[1], 6)], "ponto_feicao": [round(pf_[0], 6), round(pf_[1], 6)],
                       "feicao": {k: pt.get(k) for k in alvo_info[2] if pt.get(k) not in (None, "", " ")}})
    return {"incluir_planejadas": incluir_planejadas, "fora_da_conta": fora,
            "areas": ident_areas, "rotulo_areas": rot_areas, "alvo": ident_alvo, "rotulo_alvo": alvo_info[1],
            "fonte_areas": idx[ident_areas].get("origem") or idx[ident_areas].get("fonte"),
            "fonte_alvo": idx[ident_alvo].get("origem") or idx[ident_alvo].get("fonte"), "linhas": linhas}
