"""Mapa 2D do bloco com curvas de nível (0.56).

Um mapa de cima do terreno, do topo ou da espessura (isópaca) de cada camada ou zona produtora, e desde a 2.3 os outros mapas
de motor/mapas_camadas.py (forma, reservatório, confiança e produção), no estilo dos mapas estruturais de artigo: cor por faixa de valor, **curvas de nível rotuladas** a cada N metros, poços em círculos
brancos, eixos em **metros locais** (a partir do centro do bloco) e barra de cores. Sai em SVG (e, pelo mesmo caminho
das outras figuras do bloco, PDF e PNG), sem biblioteca de gráficos: as curvas vêm de um *marching squares* próprio.

Os valores são os mesmos dos mapas para SIG (motor/bloco_mapas.py): a grade UTM do bloco, recortada no contorno dos
poços (mais a margem pedida na montagem do bloco). Fora do contorno não há dado, não se desenha nada.
"""

from __future__ import annotations

import math
from collections import defaultdict

import numpy as np

from . import __version__
from . import bloco as mbl
from . import bloco_figura as mbf
from . import bloco_mapas as mbm
from . import bloco_solido as mbs
from . import mapas_camadas as mmc
from . import utm

PALETAS = {
    "viridis": ["#440154", "#472d7b", "#3b528b", "#2c728e", "#21918c", "#28ae80", "#5ec962", "#addc30", "#fde725"],
    "plasma": ["#0d0887", "#6a00a8", "#b12a90", "#e16462", "#fca636", "#f0f921"],
    "azuis": mbf.RAMPA,
    "terra": ["#2b5d34", "#6b9a45", "#c9c36a", "#d6a85c", "#a8703f", "#6b4a32", "#f1ece4"],
    "cinza": ["#f4f4f4", "#9a9a9a", "#202020"],
    "divergente": ["#2c5f9e", "#8fb6d9", "#f2f0ea", "#e6a27c", "#b2432f"],
    "intensidade": ["#fdf3d8", "#f3c46b", "#d9812e", "#a2431c", "#5c1f12"],
}
AUTO = "auto"                 # a paleta que o catálogo dá a cada mapa
NOMES_PALETAS = {"viridis": "viridis", "plasma": "plasma", "azuis": "azuis (padrão do SIAPP)", "terra": "relevo",
                 "cinza": "tons de cinza", "divergente": "azul e vermelho", "intensidade": "claro a escuro"}
COR_FALHA, COR_OLEO, COR_AGUA, COR_GAS, COR_FORA, COR_FUNDO = "#c92a2a", "#1d3b2a", "#6db3e8", "#c9a227", "#d6dae2", "#e8ebf1"
RAIO_MAX = 22.0               # raio, no desenho, do maior círculo de erro ou de produção
ERRO_MIN_M = 10.0             # escala mínima dos círculos de erro: erro de 1 m não fica grande só por ser o maior
NIVEIS_COR = 48
MAX_LADO = 200                # células por lado na grade do desenho
MAX_LEITURA = 160             # células por lado na grade que a tela lê sob o mouse


class ErroMapa2D(Exception):
    pass


# ----------------------------------------------------------------------------- cores
def cor_da_paleta(paleta: str, t: float, inverter: bool = False) -> str:
    pts = PALETAS.get(paleta) or PALETAS["viridis"]
    t = min(1.0, max(0.0, t))
    if inverter:
        t = 1.0 - t
    f = t * (len(pts) - 1)
    k = min(len(pts) - 2, int(f))
    return mbf._cor(mbf._hex(pts[k]) + (f - k) * (mbf._hex(pts[k + 1]) - mbf._hex(pts[k])))


# ----------------------------------------------------------------------------- curvas de nível
# casos do marching squares: bits a (canto NO)=1, b (NE)=2, c (SE)=4, d (SO)=8; arestas T, R, B, L
_CASOS = {1: [("L", "T")], 2: [("T", "R")], 3: [("L", "R")], 4: [("R", "B")], 6: [("T", "B")], 7: [("L", "B")],
          8: [("L", "B")], 9: [("T", "B")], 11: [("R", "B")], 12: [("L", "R")], 13: [("T", "R")], 14: [("L", "T")]}


def curvas(z: np.ndarray, xs: np.ndarray, ys: np.ndarray, nivel: float) -> list[tuple[bool, np.ndarray]]:
    """Linhas do `nivel`: [(fechada, pontos (n × 2) em x, y)]. Células com algum canto sem dado ficam de fora."""
    ny, nx = z.shape
    ok = np.isfinite(z)
    alto = np.where(ok, z > nivel, False)
    celula_ok = ok[:-1, :-1] & ok[:-1, 1:] & ok[1:, 1:] & ok[1:, :-1]
    caso = (alto[:-1, :-1] * 1 + alto[:-1, 1:] * 2 + alto[1:, 1:] * 4 + alto[1:, :-1] * 8)
    caso = np.where(celula_ok, caso, 0)

    def chave(borda, i, j):
        return {"T": ("h", i, j), "B": ("h", i + 1, j), "L": ("v", i, j), "R": ("v", i, j + 1)}[borda]

    segs = []
    for i, j in zip(*np.nonzero((caso > 0) & (caso < 15))):
        i, j, c = int(i), int(j), int(caso[i, j])
        if c in (5, 10):                           # sela: decide pelo centro da célula
            centro = (z[i, j] + z[i, j + 1] + z[i + 1, j + 1] + z[i + 1, j]) / 4.0 > nivel
            if c == 5:
                pares = [("L", "B"), ("T", "R")] if centro else [("L", "T"), ("R", "B")]
            else:
                pares = [("L", "T"), ("R", "B")] if centro else [("T", "R"), ("L", "B")]
        else:
            pares = _CASOS[c]
        for a, b in pares:
            segs.append((chave(a, i, j), chave(b, i, j)))
    if not segs:
        return []

    def ponto(k):
        t, i, j = k
        if t == "h":
            z1, z2 = z[i, j], z[i, j + 1]
            f = (nivel - z1) / (z2 - z1) if z2 != z1 else 0.5
            return xs[j] + f * (xs[j + 1] - xs[j]), ys[i]
        z1, z2 = z[i, j], z[i + 1, j]
        f = (nivel - z1) / (z2 - z1) if z2 != z1 else 0.5
        return xs[j], ys[i] + f * (ys[i + 1] - ys[i])

    viz = defaultdict(list)
    for n, (a, b) in enumerate(segs):
        viz[a].append(n)
        viz[b].append(n)
    usado = [False] * len(segs)

    def seguir(n, de):
        """Caminha a partir do segmento `n`, saindo pela ponta oposta a `de`."""
        cadeia = []
        atual = segs[n][1] if segs[n][0] == de else segs[n][0]
        while True:
            cadeia.append(atual)
            prox = [m for m in viz[atual] if not usado[m]]
            if not prox:
                return cadeia
            m = prox[0]
            usado[m] = True
            atual = segs[m][1] if segs[m][0] == atual else segs[m][0]

    saida = []
    for n, (a, b) in enumerate(segs):
        if usado[n]:
            continue
        usado[n] = True
        frente = seguir(n, a)                      # a → b → …
        tras = seguir(n, b) if frente[-1] != a else []
        cadeia = list(reversed(tras)) + [a] + frente if tras else [a] + frente
        fechada = len(cadeia) > 2 and cadeia[0] == cadeia[-1]
        saida.append((fechada, np.array([ponto(k) for k in cadeia], float)))
    return saida


# ----------------------------------------------------------------------------- dados do mapa
def _grade(modelo: dict, passo_m: float | None):
    gu = mbm.grade_utm(modelo, passo_m)
    if passo_m is None:                            # desenho leve: no máximo ~MAX_LADO células por lado
        for p in mbm.PASSOS_M:
            if p >= gu["passo"] and max(gu["nx"], gu["ny"]) <= MAX_LADO:
                break
            if p > gu["passo"]:
                gu = mbm.grade_utm(modelo, p)
    return gu


def _centro(modelo: dict, gu: dict) -> tuple[float, float]:
    """O centro do bloco em UTM: a origem dos metros locais dos mapas."""
    o = modelo["origem"]
    e, n = utm.para_utm(np.array([o["lat"]]), np.array([o["lon"]]), gu["fuso"], gu["sul"])
    return float(e[0]), float(n[0])


def _reduzida(z: np.ndarray) -> tuple[int, np.ndarray]:
    """A grade que vai para a tela ler o valor sob o mouse: 1 a cada `k` células, no máximo MAX_LEITURA por lado."""
    k = max(1, math.ceil(max(z.shape) / MAX_LEITURA))
    return k, z[::k, ::k]


def _pocos_xy(modelo: dict, gu: dict) -> list[tuple[str, float, float]]:
    e0, n0 = _centro(modelo, gu)
    pe, pn = utm.para_utm(np.array([q["lat"] for q in modelo["pocos"]], float),
                          np.array([q["lon"] for q in modelo["pocos"]], float), gu["fuso"], gu["sul"])
    return [(q["id"], float(e - e0), float(n - n0)) for q, e, n in zip(modelo["pocos"], pe, pn)]


def panorama(modelo: dict, passo_m: float | None = None, tipos=mmc.BASE, producao: dict | None = None) -> dict:
    """Os mapas dos `tipos` pedidos com os valores, para a janela ler a coluna inteira num ponto e desenhar as miniaturas:
    {mapas: [{nome, chave, tipo, titulo, curto, unidade, casas, min, max, media, faixa, cota, z, pontos}],
     grade: {nx, ny, passo_m, xmin, ymax}, pocos}. Sem superfície, `z` é None e min, max e media são os dos `pontos`.
    Os metros são os mesmos eixos de `desenhar`."""
    gu = _grade(modelo, passo_m)
    e0, n0 = _centro(modelo, gu)
    k, zr = _reduzida(gu["E"])
    grade = {"nx": int(zr.shape[1]), "ny": int(zr.shape[0]), "passo_m": float(gu["passo"] * k),
             "xmin": float(gu["E"][0, 0] - e0 - gu["passo"] / 2), "ymax": float(gu["N"][0, 0] - n0 + gu["passo"] / 2)}
    out = []
    for m in mmc.mapas(modelo, gu, tipos, producao):
        z, pontos = m["z"], m["pontos"]
        v = np.array([q["v"] for q in pontos.values()], float) if z is None else z[np.isfinite(z)]
        item = {c: m[c] for c in ("nome", "chave", "tipo", "titulo", "curto", "unidade", "casas")}
        item.update(min=float(v.min()), max=float(v.max()), media=float(v.mean()), cota="cota" in m["titulo"],
                    faixa=None if z is None else mmc.faixa_de_cor(m["tipo"], z),
                    pontos=None if pontos is None else {n: q["v"] for n, q in pontos.items()}, z=None)
        if z is not None:
            item["z"] = [None if not np.isfinite(q) else round(float(q), m["casas"] + 2) for q in _reduzida(z)[1].ravel()]
        out.append(item)
    return {"mapas": out, "grade": grade,
            "pocos": [{"nome": n, "x": round(e, 1), "y": round(nn, 1)} for n, e, nn in _pocos_xy(modelo, gu)]}


def lista(modelo: dict, passo_m: float | None = None) -> list[dict]:
    """Os mapas de terreno, topo e espessura: [{nome, chave, tipo, titulo, min, max, media, cota, …}]."""
    return [{k: v for k, v in m.items() if k != "z"} for m in panorama(modelo, passo_m)["mapas"]]


def _fuso_do_bloco(modelo: dict) -> dict:
    o = modelo["origem"]
    return {"fuso": utm.fuso(float(o["lon"])), "sul": float(o["lat"]) < 0}


def para_plano(modelo: dict, leste: float, norte: float) -> tuple[float, float]:
    """Metros dos eixos do mapa → (x, y) em km do plano do bloco."""
    gu, o = _fuso_do_bloco(modelo), modelo["origem"]
    e0, n0 = _centro(modelo, gu)
    lat, lon = utm.de_utm(np.array([e0 + leste]), np.array([n0 + norte]), gu["fuso"], gu["sul"])
    x, y, _, _ = mbl.plano(lat, lon, o["lat"], o["lon"])
    return float(x[0]), float(y[0])


def do_plano(modelo: dict, x: float, y: float) -> tuple[float, float]:
    """O inverso de `para_plano`."""
    gu, o = _fuso_do_bloco(modelo), modelo["origem"]
    e0, n0 = _centro(modelo, gu)
    lat, lon = mbl.para_geo(np.array([x]), np.array([y]), o["lat"], o["lon"])
    e, n = utm.para_utm(lat, lon, gu["fuso"], gu["sul"])
    return float(e[0]) - e0, float(n[0]) - n0


def _niveis(zmin: float, zmax: float, intervalo: float | None, unidade: str = "m") -> tuple[float, list[float]]:
    faixa = zmax - zmin
    if faixa < 1e-6:                                   # mapa plano (ex.: terreno com o mesmo valor em todos os poços): sem curvas
        return float(intervalo) if intervalo and intervalo > 0 else 1.0, []
    if intervalo is None or intervalo <= 0:
        intervalo = mbf._passo(faixa, 12)
    if faixa / intervalo > 200:
        raise ErroMapa2D(f"Curvas demais ({faixa / intervalo:.0f}): use um intervalo maior que {f'{intervalo:g} {unidade}'.strip()}.")
    eps = intervalo * 1e-6
    k0 = math.ceil(zmin / intervalo - 1e-6)
    niveis, k = [], k0
    while k * intervalo <= zmax + eps and len(niveis) <= 400:
        niveis.append(round(k * intervalo, 6))
        k += 1
    return float(intervalo), niveis


# ----------------------------------------------------------------------------- desenho
def desenhar(modelo: dict, nome: str, *, intervalo_m: float | None = None, rotulo_cada: int = 1, paleta: str = AUTO,
             inverter: bool = False, profundidade: bool = False, desde_mesa: bool = False, preencher: bool = True, curvas_nivel: bool = True,
             pocos: bool = True, nomes_pocos: bool = False, titulo: str = "", passo_m: float | None = None, falhas: bool = True,
             outras_falhas: list | None = None, estacoes: list | None = None, corte: float | None = None,
             producao: dict | None = None) -> dict:
    """Desenha o mapa `nome`. Devolve {svg, intervalo_m, niveis, min, max, titulo, unidade, casas, corte, leitura}.
    `profundidade`: cota → profundidade positiva abaixo do nível do mar; com `desde_mesa`, abaixo da mesa rotativa
    (a mesa de cada poço, interpolada entre eles): é a profundidade da tabela feita à mão, medida desde a mesa.
    `corte`: no topo, só o que está acima desta cota (m) fica colorido. `outras_falhas` e `estacoes`: ver motor/mapas_camadas.py."""
    if paleta != AUTO and paleta not in PALETAS:
        raise ErroMapa2D(f"Paleta desconhecida: {paleta}.")
    gu = _grade(modelo, passo_m)
    tipo = mmc.tipo_do_nome(nome)
    m = next((q for q in mmc.mapas(modelo, gu, [tipo], producao) if q["nome"] == nome), None)
    if m is None:
        raise ErroMapa2D("Esse mapa não existe neste bloco (escolha outro na lista).")
    cat = mmc.POR_TIPO.get(tipo, mmc.POR_TIPO["topo"])
    z, fundo = m["z"], None
    if z is None:                                      # só há valor nos poços: a área da formação (ou do bloco) em cinza
        base = {q["chave"]: q["z"] for q in mbm.mapas(modelo, gu) if q["tipo"] == "topo"}
        fundo = np.isfinite(base[m["chave"]]) if m["chave"] in base else gu["dentro"]
    texto_titulo = m["titulo"]
    destaque = (z, float(corte)) if corte is not None and tipo == "topo" else None
    if profundidade and "cota" in texto_titulo:        # cota (negativa abaixo do mar) → profundidade (positiva)
        if desde_mesa:
            mesas = [(q["x"], q["y"], float(q["mesa"])) for q in modelo["pocos"] if q.get("mesa") is not None]
            if not mesas:
                raise ErroMapa2D("Os poços deste bloco não têm a mesa rotativa no cadastro.")
            zm, _ = mbs.interpolar_grade([a[:2] for a in mesas], [a[2] for a in mesas], modelo["grade"])
            z = mbs.bilinear(zm, modelo["grade"], gu["x"], gu["y"]) - z
            texto_titulo = texto_titulo.replace("cota, m", "profundidade abaixo da mesa rotativa, m")
        else:
            z = -z
            texto_titulo = texto_titulo.replace("cota, m", "profundidade abaixo do nível do mar, m")

    # coordenadas locais em metros, a partir do centro do bloco
    o = modelo["origem"]
    e0, n0 = _centro(modelo, gu)
    xs = gu["E"][0, :] - e0
    ys = gu["N"][:, 0] - n0

    def metros(la, lo):
        e, n = utm.para_utm(np.asarray(la, float), np.asarray(lo, float), gu["fuso"], gu["sul"])
        return e - e0, n - n0
    falhas_xy = []
    for traco in (t for f in (modelo.get("falhas") or [] if falhas else []) for t in f.get("traco") or []):
        a = np.asarray(traco, float)
        falhas_xy.append(metros(*mbl.para_geo(a[:, 0], a[:, 1], o["lat"], o["lon"])))
    soltas = [metros(*np.asarray(f["pontos"], float).T) for f in outras_falhas or []]
    grav = [(float(e), float(n), v) for la, lo, v in estacoes or [] for e, n in [metros(la, lo)]]
    r = desenhar_grade(z, xs, ys, gu["passo"], _pocos_xy(modelo, gu), texto_titulo, falhas_xy=falhas_xy, intervalo_m=intervalo_m,
                       rotulo_cada=rotulo_cada if cat["rotular"] else 0, paleta=cat["paleta"] if paleta == AUTO else paleta,
                       inverter=inverter, preencher=preencher, curvas_nivel=curvas_nivel, pocos=pocos, nomes_pocos=nomes_pocos,
                       titulo=titulo, unidade=m["unidade"], casas=m["casas"], faixa=None if z is None or tipo in mmc.BASE
                       else mmc.faixa_de_cor(tipo, z), outras_falhas_xy=soltas, estacoes_xy=grav, destaque=destaque,
                       pontos=m["pontos"], estilo=tipo if tipo in mmc.SO_POCOS else "valor", fundo=fundo)
    return {**r, "unidade": m["unidade"], "casas": m["casas"], "tipo": tipo}


class _Rotulos:
    """Onde já há texto no mapa: um rótulo que cairia em cima de outro não sai."""

    def __init__(self):
        self.caixas: list[tuple] = []

    def cabe(self, x: float, y: float, texto: str, ancora: str = "start", tam: float = 9.5) -> bool:
        larg = len(texto) * tam * 0.58
        a = x - (larg / 2 if ancora == "middle" else 0)
        c = (a, y - tam, a + larg, y + 2)
        if any(c[0] < d[2] and d[0] < c[2] and c[1] < d[3] and d[1] < c[3] for d in self.caixas):
            return False
        self.caixas.append(c)
        return True


def _na_moldura(pts: np.ndarray, x0: float, y0: float, x1: float, y1: float) -> list[list[tuple[float, float]]]:
    """Os pedaços da linha dentro do retângulo (corte de Liang–Barsky, trecho a trecho)."""
    partes: list[list] = []
    for (ax, ay), (bx, by) in zip(pts[:-1].tolist(), pts[1:].tolist()):
        t0, t1, dx, dy = 0.0, 1.0, bx - ax, by - ay
        for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
            if p == 0:
                if q < 0:
                    t0 = 2.0
            elif p < 0:
                t0 = max(t0, q / p)
            else:
                t1 = min(t1, q / p)
        if t0 >= t1:
            continue
        a, b = (ax + t0 * dx, ay + t0 * dy), (ax + t1 * dx, ay + t1 * dy)
        if t0 > 0 or not partes or partes[-1][-1] != a:
            partes.append([a])
        partes[-1].append(b)
    return partes


def _halo(x, y, texto, tam=9.5, ancora="start", rot=None) -> str:
    """Texto escuro com contorno branco, legível sobre qualquer cor do mapa."""
    return (mbf._t(x, y, texto, tam, "#ffffff", ancora, "bold", rot=rot).replace(
        'fill="#ffffff"', 'fill="#ffffff" stroke="#ffffff" stroke-width="3" stroke-linejoin="round"')
        + mbf._t(x, y, texto, tam, "#1c2227", ancora, "bold", rot=rot))


def _pizza(cx: float, cy: float, r: float, fracao: float) -> str:
    """Círculo com a fatia de óleo (`fracao`, a partir do alto) e o resto de água."""
    fora = f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{{}}" stroke="#ffffff" stroke-width="1.3"/>'
    if fracao >= 0.999 or fracao <= 0.001:
        return fora.format(COR_OLEO if fracao >= 0.999 else COR_AGUA)
    ang = 2 * math.pi * fracao
    return fora.format(COR_AGUA) + (f'<path fill="{COR_OLEO}" d="M{cx:.1f},{cy:.1f} V{cy - r:.1f} A{r:.1f},{r:.1f} 0 {int(fracao > 0.5)} 1 '
                                    f'{cx + r * math.sin(ang):.1f},{cy - r * math.cos(ang):.1f} Z"/>')


def desenhar_grade(z: np.ndarray, xs: np.ndarray, ys: np.ndarray, p: float, pocos_xy: list, texto_titulo: str, *,
                   intervalo_m: float | None = None, rotulo_cada: int = 1, paleta: str = "viridis", inverter: bool = False,
                   preencher: bool = True, curvas_nivel: bool = True, pocos: bool = True, nomes_pocos: bool = False,
                   titulo: str = "", falhas_xy: list | None = None, unidade: str = "m", casas: int = 0, faixa: tuple | None = None,
                   outras_falhas_xy: list | None = None, estacoes_xy: list | None = None, destaque: tuple | None = None,
                   pontos: dict | None = None, estilo: str = "valor", fundo: np.ndarray | None = None) -> dict:
    """Desenha uma grade qualquer: `z` (linhas do norte para o sul), `xs`/`ys` (m, centros dos pixels), `p` (pixel, m),
    `pocos_xy` [(nome, x, y)] em metros. É o que `desenhar` usa; serve também para comparar com grades de fora do SIAPP.
    `faixa`: os valores nas pontas da escala de cor (padrão: o menor e o maior). `destaque`: (cota de cada célula, cota de
    corte). `pontos`: {poço: {v, texto}}, desenhados conforme o `estilo` ("valor", "erro" ou "producao"). Sem `z`, vai `fundo`
    (as células da área)."""
    so_pocos = z is None
    if so_pocos:
        z = np.where(fundo, 0.0, np.nan)
        vals = [q["v"] for q in pontos.values()]
        zmin, zmax, intervalo, niveis = min(vals), max(vals), 0.0, []
    else:
        zmin, zmax = float(np.nanmin(z)), float(np.nanmax(z))
        intervalo, niveis = _niveis(zmin, zmax, intervalo_m, unidade)
    cmin, cmax = faixa or (zmin, zmax)
    ny, nx = z.shape
    dx, dy = nx * p, ny * p

    esc = 720.0 / dx
    if dy * esc > 600:
        esc = 600.0 / dy
    larg_plot, alt_plot = dx * esc, dy * esc
    x0, y0 = 95.0, 60.0
    legenda = _legenda(bool(falhas_xy), bool(outras_falhas_xy), bool(estacoes_xy), estilo if pontos is not None else "",
                       destaque[1] if destaque else None)
    W = x0 + larg_plot + (40 if so_pocos else 150)
    linhas_leg = _em_linhas(legenda, W - x0 - 10)
    H = y0 + alt_plot + 95 + (8 + 18 * len(linhas_leg) if linhas_leg else 0)
    xmin, ymax = xs[0] - p / 2, ys[0] + p / 2

    def X(x):
        return x0 + (x - xmin) * esc

    def Y(y):
        return y0 + (ymax - y) * esc

    t = mbf._t
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
         f'<rect width="{W:.0f}" height="{H:.0f}" fill="#ffffff"/>',
         f'<defs><clipPath id="mapa-area"><rect x="{x0:.1f}" y="{y0:.1f}" width="{larg_plot:.1f}" height="{alt_plot:.1f}"/>'
         f'</clipPath></defs>']
    s.append(t(x0, 32, titulo.strip() or texto_titulo, 17, mbf.TINTA, "start", "bold"))

    plano = (cmax - cmin) < 1e-6                      # mapa plano (mesmo valor em todo lugar, ou só ruído de ponto flutuante)

    cores = [cor_da_paleta(paleta, (k + 0.5) / NIVEIS_COR, inverter) for k in range(NIVEIS_COR)]
    s.append('<g clip-path="url(#mapa-area)">')
    ordem = np.where(np.isfinite(z), 0, -1)            # a cor de cada célula; NIVEIS_COR = a cor lisa (fora do destaque, ou sem superfície)
    lisa = COR_FUNDO if so_pocos else COR_FORA
    if so_pocos:
        ordem[ordem == 0] = NIVEIS_COR
    elif not plano:
        ok = np.isfinite(z)
        ordem[ok] = np.clip(((z[ok] - cmin) / (cmax - cmin) * NIVEIS_COR).astype(int), 0, NIVEIS_COR - 1)
    if destaque:
        ordem[np.isfinite(z) & ~(destaque[0] >= destaque[1])] = NIVEIS_COR
    if preencher or so_pocos or destaque:
        s.append('<g shape-rendering="crispEdges">')
        for i in range(ny):
            j = 0
            while j < nx:
                k, j2 = int(ordem[i, j]), j
                if k < 0:
                    j += 1
                    continue
                while j2 + 1 < nx and ordem[i, j2 + 1] == k:
                    j2 += 1
                s.append(f'<rect x="{X(xs[j] - p / 2):.2f}" y="{Y(ys[i] + p / 2):.2f}" '
                         f'width="{(j2 - j + 1) * p * esc + 0.6:.2f}" height="{p * esc + 0.6:.2f}" fill="{lisa if k == NIVEIS_COR else cores[k] if preencher else "#ffffff"}"/>')
                j = j2 + 1
        s.append("</g>")
    rotulos = []
    if curvas_nivel and not so_pocos:
        s.append(f'<g fill="none" stroke="{"#1c2227" if preencher else mbf.TINTA}" stroke-width="0.8" '
                 'stroke-linejoin="round" stroke-linecap="round" opacity="0.85">')
        colocados: list[tuple[float, float]] = []
        for n, nivel in enumerate(niveis):
            for fechada, pts in curvas(z, xs, ys, nivel):
                px, py = X(pts[:, 0]), Y(pts[:, 1])
                if len(pts) < 2:
                    continue
                s.append('<path d="M' + " L".join(f"{a:.1f},{b:.1f}" for a, b in zip(px, py)) + ('Z"/>' if fechada else '"/>'))
                if rotulo_cada and rotulo_cada > 0 and n % int(rotulo_cada) == 0:
                    comp = np.concatenate([[0], np.cumsum(np.hypot(np.diff(px), np.diff(py)))])
                    if comp[-1] < 70:
                        continue
                    k = int(np.searchsorted(comp, comp[-1] / 2))
                    k = min(max(k, 1), len(px) - 1)
                    a, b = max(0, k - 2), min(len(px) - 1, k + 2)
                    ang = math.degrees(math.atan2(py[b] - py[a], px[b] - px[a]))
                    ang = ang + 180 if ang > 90 else ang - 180 if ang < -90 else ang
                    cx, cy = float(px[k]), float(py[k])
                    if x0 + 14 < cx < x0 + larg_plot - 14 and y0 + 8 < cy < y0 + alt_plot - 8 and all(
                            math.hypot(cx - u, cy - v) > 38 for u, v in colocados):
                        colocados.append((cx, cy))
                        rotulos.append((cx, cy + 3.2, nivel, ang))
        s.append("</g>")
        for cx, cy, nivel, ang in rotulos:
            s.append(_halo(cx, cy, mbf._fmt(nivel, _casas(intervalo)), 9, "middle", ang))
    if destaque:
        s.append('<g class="corte" fill="none" stroke="#1c2227" stroke-width="2.4" stroke-linejoin="round">')
        for _, pts in curvas(destaque[0], xs, ys, destaque[1]):
            s.append('<path d="M' + " L".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in pts) + '"/>')
        s.append("</g>")
    for linhas, classe, traco in ((outras_falhas_xy, "falha-solta", ' stroke-dasharray="7 4"'), (falhas_xy, "falha", "")):
        for ex, ny_ in linhas or []:
            # cortada na moldura aqui: na janela há vários mapas, e o recorte do SVG falha se o primeiro estiver escondido
            d = " ".join("M" + " L".join(f"{X(a):.1f},{Y(b):.1f}" for a, b in parte)
                         for parte in _na_moldura(np.c_[ex, ny_], xmin, ymax - dy, xmin + dx, ymax))
            if not d:
                continue
            s.append(f'<path fill="none" stroke="#ffffff" stroke-width="4.2" opacity="0.8" d="{d}"/>'
                     f'<path class="{classe}" fill="none" stroke="{COR_FALHA}" stroke-width="2.2"{traco} d="{d}"/>')
    textos = _Rotulos()
    if estacoes_xy:
        gs = [g for _, _, g in estacoes_xy]
        g0, g1 = min(gs), max(gs)
        for e, nn, g in estacoes_xy:
            if not (xmin <= e <= xmin + dx and ymax - dy <= nn <= ymax):
                continue
            cx, cy = X(e), Y(nn)
            s.append(f'<path class="estacao" d="M{cx:.1f},{cy - 6.5:.1f} l6.5,6.5 l-6.5,6.5 l-6.5,-6.5 Z" stroke="#1c2227" stroke-width="1" '
                     f'fill="{cor_da_paleta("divergente", (g - g0) / (g1 - g0) if g1 > g0 else 0.5)}"/>')
            if textos.cabe(cx, cy + 17, f"{g:.1f}", "middle"):
                s.append(_halo(cx, cy + 17, mmc.numero(g, 1), ancora="middle"))
    if pocos or so_pocos:
        com_valor = pontos or {}
        maior = max([abs(q["v"]) for q in com_valor.values()] + [ERRO_MIN_M if estilo == "erro" else 1e-9])
        # os maiores primeiro, para o pequeno não sumir embaixo; no "valor", os que têm valor primeiro, para o texto deles caber
        for nome_p, e, nn in sorted(pocos_xy, key=lambda q: -abs(com_valor[q[0]]["v"]) if q[0] in com_valor else 1):
            cx, cy, q = X(e), Y(nn), com_valor.get(nome_p)
            raio, txt = 4.2, ""
            if q and estilo in ("erro", "producao"):
                raio = max(4.2, RAIO_MAX * math.sqrt(abs(q["v"]) / maior))
            if q and estilo == "erro":
                s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio:.1f}" fill="{cor_da_paleta("divergente", 0.5 + q["v"] / maior / 2)}" '
                         'stroke="#1c2227" stroke-width="1.2"/>')
                txt = ("+" if round(q["v"]) > 0 else "") + mmc.numero(q["v"], casas)
            elif q and estilo == "producao":
                liquido = q["oleo"] + q["agua"]
                s.append(_pizza(cx, cy, raio, q["oleo"] / liquido) if liquido > 0 else
                         f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{raio}" fill="{COR_GAS}" stroke="#1c2227" stroke-width="1.2"/>')
            else:
                s.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4.2" fill="{"#1c2227" if pontos is not None and estilo == "valor" and not q else "#ffffff"}" '
                         'stroke="#1c2227" stroke-width="1.2"/>')
                txt = mmc.numero(q["v"], casas) if q else ""
            if txt and textos.cabe(cx + raio + 3, cy + 3.5, txt):
                s.append(_halo(cx + raio + 3, cy + 3.5, txt))
            if nomes_pocos:
                s.append(mbf._t(cx + 6, cy - raio - 1, nome_p.replace("-RN", ""), 8.5, mbf.TINTA))
    s.append("</g>")

    # moldura e eixos
    s.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{larg_plot:.1f}" height="{alt_plot:.1f}" fill="none" '
             f'stroke="{mbf.TINTA}" stroke-width="1"/>')
    pas = mbf._passo(max(dx, dy), 6)
    v = math.ceil(xmin / pas) * pas
    while v <= xmin + dx:
        s.append(f'<line x1="{X(v):.1f}" y1="{y0 + alt_plot:.1f}" x2="{X(v):.1f}" y2="{y0 + alt_plot + 4:.1f}" stroke="{mbf.TINTA}"/>')
        s.append(t(X(v), y0 + alt_plot + 17, mbf._fmt(v), 10, mbf.TINTA, "middle"))
        v += pas
    v = math.ceil((ymax - dy) / pas) * pas
    while v <= ymax:
        s.append(f'<line x1="{x0 - 4:.1f}" y1="{Y(v):.1f}" x2="{x0:.1f}" y2="{Y(v):.1f}" stroke="{mbf.TINTA}"/>')
        s.append(t(x0 - 7, Y(v) + 3.5, mbf._fmt(v), 10, mbf.TINTA, "end"))
        v += pas
    s.append(t(x0 + larg_plot / 2, y0 + alt_plot + 36, "Leste (m)", 11, mbf.TINTA2, "middle"))
    s.append(t(20, y0 + alt_plot / 2, "Norte (m)", 11, mbf.TINTA2, "middle", rot=-90))

    # barra de cores
    if not so_pocos:
        bx, bw = x0 + larg_plot + 28, 18
        bh = min(alt_plot, 300.0)
        by = y0 + (alt_plot - bh) / 2
        for k in range(NIVEIS_COR):
            s.append(f'<rect x="{bx:.1f}" y="{by + bh * (1 - (k + 1) / NIVEIS_COR):.2f}" width="{bw}" '
                     f'height="{bh / NIVEIS_COR + 0.6:.2f}" fill="{cores[k]}"/>')
        s.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh:.1f}" fill="none" stroke="{mbf.TINTA}"/>')
        pb = 1.0 if plano else mbf._passo(cmax - cmin, 5)
        v = math.ceil(cmin / pb - 1e-6) * pb
        while v <= cmax + pb * 1e-6 and len(s) < 200000:
            yy = by + bh / 2 if plano else by + bh * (1 - (v - cmin) / (cmax - cmin))
            s.append(f'<line x1="{bx + bw:.1f}" y1="{yy:.1f}" x2="{bx + bw + 4:.1f}" y2="{yy:.1f}" stroke="{mbf.TINTA}"/>')
            s.append(t(bx + bw + 7, yy + 3.5, mmc.numero(v, _casas(pb)), 10, mbf.TINTA, "start"))
            v += pb
        if unidade:
            s.append(t(bx, by - 8, "graus" if unidade == "°" else unidade, 10, mbf.TINTA2, "start"))
        if zmax > cmax + 1e-9:                          # a cor satura antes do maior valor
            s.append(t(bx, by + bh + 14, f"máx. {mmc.numero(zmax, casas)}", 9.5, mbf.TINTA2))
    for k, itens in enumerate(linhas_leg):
        _desenhar_legenda(s, itens, x0, H - 36 - 18 * (len(linhas_leg) - 1 - k))
    de_curvas = f"Curvas de nível a cada {mmc.com_unidade(intervalo, _casas(intervalo), unidade)} · " if curvas_nivel and not so_pocos else ""
    s.append(t(x0, H - 14, f"{de_curvas}{'c' if de_curvas else 'C'}oordenadas em metros a partir do centro do bloco · pixel de {p:g} m · "
                           f"SIAPP {__version__}", 9.5, mbf.TINTA2))
    s.append("</svg>")
    # 0.64: para a janela ler o valor sob o mouse: onde fica a área do mapa no SVG e a grade reduzida
    passo_l, zr = _reduzida(z)
    leitura = {"x0": x0, "y0": y0, "esc": esc, "xmin": float(xmin), "ymax": float(ymax), "larg": larg_plot, "alt": alt_plot,
               "passo_m": float(p * passo_l), "nx": int(zr.shape[1]), "ny": int(zr.shape[0]),
               "z": None if so_pocos else [None if not np.isfinite(v) else round(float(v), casas + 2) for v in zr.ravel()],
               "pocos": [{"nome": n, "x": round(e, 1), "y": round(nn, 1),
                          "texto": ((pontos or {}).get(n) or {}).get("texto", "")} for n, e, nn in pocos_xy]}
    return {"svg": "\n".join(s), "intervalo_m": intervalo, "niveis": niveis, "min": zmin, "max": zmax,
            "titulo": texto_titulo, "rotulos": len(rotulos), "leitura": leitura, "n_pontos": len(pontos or {}),
            "corte": _acima(destaque, xs, ys, p, pocos_xy) if destaque else None}


def _casas(passo: float) -> int:
    """Casas decimais para escrever múltiplos de `passo`."""
    return next((c for c in range(4) if abs(passo * 10 ** c - round(passo * 10 ** c)) < 1e-6), 4)


def _acima(destaque: tuple, xs: np.ndarray, ys: np.ndarray, p: float, pocos_xy: list) -> dict:
    """Área e poços acima da cota do destaque, e a menor e a maior cota do topo."""
    cota, corte = destaque
    alto = cota >= corte
    n = 0
    for _, e, nn in pocos_xy:                          # o poço da ponta do bloco cai na beira do mapa: vale a célula mais próxima
        d = np.where(np.isfinite(cota), np.hypot(xs[None, :] - e, ys[:, None] - nn), np.inf)
        k = int(d.argmin())
        n += bool(d.flat[k] <= 2 * p and alto.flat[k])
    return {"cota": corte, "area_km2": float(alto.sum()) * p * p / 1e6, "pocos": n}


def _legenda(cortam: bool, soltas: bool, estacoes: bool, estilo: str, corte: float | None) -> list[tuple[str, str]]:
    """[(desenho, texto)] do que está por cima do mapa."""
    out = []
    if corte is not None:
        out.append(("corte", f"cota {mmc.numero(corte)} m; em cinza, abaixo dela"))
    if cortam:
        out.append(("falha", "falha que corta o bloco"))
    if soltas:
        out.append(("solta", "falha só desenhada"))
    if estacoes:
        out.append(("estacao", "anomalia Bouguer, mGal (SGB)"))
    if estilo == "valor":
        out.append(("sem", "poço sem avaliação"))
    if estilo == "producao":
        out += [("oleo", "óleo e condensado"), ("agua", "água"), ("gas", "só gás")]
    return out


def _em_linhas(itens: list, larg: float) -> list[list]:
    """Quebra a legenda em linhas que cabem em `larg`."""
    out, usado = [], math.inf
    for it in itens:
        w = 46 + len(it[1]) * 5.1
        if usado + w > larg:
            out.append([])
            usado = 0.0
        out[-1].append(it)
        usado += w
    return out


def _desenhar_legenda(s: list, itens: list, x: float, y: float) -> None:
    pontos = {"sem": "#1c2227", "oleo": COR_OLEO, "agua": COR_AGUA, "gas": COR_GAS}
    for forma, texto in itens:
        if forma in pontos:
            s.append(f'<circle class="leg" cx="{x + 5:.1f}" cy="{y - 3.5:.1f}" r="4.5" fill="{pontos[forma]}" stroke="#1c2227" stroke-width="0.8"/>')
            x += 14
        elif forma == "estacao":
            s.append(f'<path class="leg" d="M{x + 6:.1f},{y - 9:.1f} l5.5,5.5 l-5.5,5.5 l-5.5,-5.5 Z" fill="#e6a27c" stroke="#1c2227" stroke-width="0.8"/>')
            x += 16
        else:
            cor, larg, traco = {"corte": ("#1c2227", 2.4, ""), "falha": (COR_FALHA, 2.2, ""),
                                "solta": (COR_FALHA, 2.2, ' stroke-dasharray="7 4"')}[forma]
            s.append(f'<line class="leg" x1="{x:.1f}" y1="{y - 3.5:.1f}" x2="{x + 24:.1f}" y2="{y - 3.5:.1f}" stroke="{cor}" stroke-width="{larg}"{traco}/>')
            x += 30
        s.append(mbf._t(x, y, texto, 9.5, mbf.TINTA2))
        x += len(texto) * 5.1 + 16

