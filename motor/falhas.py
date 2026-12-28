"""Falhas na Modelagem: linhas em mapa que cortam as superfícies de topo.

Uma falha é uma linha (latitude, longitude) que a pessoa desenhou ou importou, tratada como **vertical**. O SIAPP não
descobre falhas sozinho.

**Como corta.** Cada topo vira a soma de duas partes: um degrau ao longo da linha e uma superfície contínua,
interpolada pelo método escolhido (`motor/interpolacao.py`) nos topos já sem o degrau. Assim vale para qualquer método.
O degrau unitário é a soma dos ângulos com que o ponto vê cada pedaço da linha, sobre 2π: salta de −½ para +½ ao
cruzar a linha, é contínuo no resto e some longe dela. O salto diminui até zero nas pontas (elipse), como numa falha que
morre; numa ponta que chega ao limite do bloco, ele não diminui.

**Quanto desloca.** O rejeito vertical é informado pela pessoa ou estimado pelos topos, um por horizonte: o que mais
reduz a diferença entre cada poço e o plano dos seus vizinhos (mínimos quadrados). Só estima com MIN_LADO poços de cada
lado, a no máximo um comprimento da linha dela, e só usa o valor se ele passar de 2 erros-padrão; sem isso, a falha não
desloca aquele horizonte e sai um aviso.

As espessuras não mudam com a falha.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import os

import numpy as np

N_PEDACOS = 40                 # pedaços da linha, para o salto diminuir até as pontas
MIN_LADO = 3
MAX_LISTA = 300                # linhas oferecidas na tela, as mais perto dos poços
MARCA_RESTRITA = '"falha_restrita": true'   # no registro do bloco; a cópia de segurança procura por ela
VIZINHOS = 8
REJEITO_MAX_M = 5000.0
REPETIDA_KM = 0.5               # duas fontes públicas a menos disso, em 90% do traço, são a mesma falha
ERROS_MIN = 2.0                # abaixo disso, os topos não mostram deslocamento
LADOS = ("norte", "nordeste", "leste", "sudeste", "sul", "sudoeste", "oeste", "noroeste")


class ErroFalha(ValueError):
    pass


def _reamostrar(p: np.ndarray, n: int) -> np.ndarray:
    s = np.r_[0.0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    t = np.unique(np.r_[np.linspace(0, s[-1], n + 1), s])          # mantém os vértices da linha
    return np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, p[:, 1])]


def _sem_repetidas(falhas: list[dict]) -> list[dict]:
    """Tira a falha pública que outra fonte, de escala mais detalhada, já traz no mesmo lugar: as duas somariam o rejeito."""
    publicas = [f for f in falhas if f["publica"] and f.get("escala")]
    if len({f["escala"] for f in publicas}) < 2:
        return falhas
    la0 = publicas[0]["pontos"][0][0]
    k = np.array([111.2, 111.2 * math.cos(math.radians(la0))]) / REPETIDA_KM

    def celas(f):
        p = np.asarray(f["pontos"], float) * k
        return np.floor(_reamostrar(p, max(2, int(np.hypot(*np.diff(p, axis=0).T).sum() * 2)))).astype(int)
    ocupadas: dict[int, set] = {}
    fora = set()
    for f in sorted(publicas, key=lambda f: f["escala"]):
        c = celas(f)
        finas = [o for e, o in ocupadas.items() if e < f["escala"]]
        if finas and np.mean([any(tuple(x) in o for o in finas) for x in c]) >= 0.9:
            fora.add(f["id"])
            continue
        o = ocupadas.setdefault(f["escala"], set())
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                o.update(map(tuple, c + (dy, dx)))
    return [f for f in falhas if f["id"] not in fora]


@functools.lru_cache(maxsize=4)
def _publicas(caminho: str, _mtime: float) -> tuple[list, np.ndarray]:
    """As linhas de uma camada pública do país, com a caixa de cada uma (oeste, sul, leste, norte)."""
    with open(caminho, encoding="utf-8") as f:
        feats = json.load(f)["features"]
    linhas, caixas = [], []
    for f in feats:
        g = f.get("geometry") or {}
        for c in {"LineString": [g.get("coordinates")], "MultiLineString": g.get("coordinates")}.get(g.get("type")) or []:
            if not c or len(c) < 2:
                continue
            xs, ys = [p[0] for p in c], [p[1] for p in c]
            linhas.append((c, f.get("properties") or {}))
            caixas.append((min(xs), min(ys), max(xs), max(ys)))
    return linhas, np.array(caixas, float).reshape(-1, 4)


def _nome_publica(props: dict, c: list) -> str:
    """Nome da falha na fonte; sem ele, o tipo. O comprimento ajuda a separar as que não têm nome."""
    p = np.asarray([q[:2] for q in c], float)
    km = float(np.hypot(np.diff(p[:, 0]) * math.cos(math.radians(p[:, 1].mean())), np.diff(p[:, 1])).sum()) * 111.2
    nome = str(props.get("nome") or props.get("lineamento") or props.get("tipo") or "Falha").strip()
    if str(props.get("traçado") or "").endswith("e encoberta"):
        nome += ", encoberta"
    return f"{nome[:1].upper()}{nome[1:]} ({km:.0f} km)" if km >= 1 else f"{nome[:1].upper()}{nome[1:]} (menos de 1 km)"


def disponiveis(pasta_projeto: str, lats=None, lons=None) -> list[dict]:
    """As linhas do projeto que podem ser falhas: marcações do tipo "Falha" e linhas das camadas do usuário com o tema
    "Falhas e geologia". Com os poços (`lats`, `lons`), só as que passam pela área deles, com 20% de folga, e também as das
    camadas públicas de falhas (IBGE, SGB), que são do país inteiro e por isso só entram com os poços.
    [{id, nome, origem, restrito, publica, escala?, pontos: [[lat, lon]], lados: [à esquerda, à direita], pocos?: [n, n]}]"""
    from . import camadas as mca                                     # só a tela usa; o cálculo não depende do mapa
    from . import marcacoes as mmk
    out = []

    area = None
    if lats is not None and len(lats):
        la, lo = np.asarray(lats, float), np.asarray(lons, float)
        folga = 0.2 * max(np.ptp(la), np.ptp(lo), 0.01)
        area = (lo.min() - folga, la.min() - folga, lo.max() + folga, la.max() + folga)

    def por(ident, nome, origem, restrito, coords, **mais):
        try:
            p = np.array([[float(c[1]), float(c[0])] for c in coords])
        except (TypeError, ValueError, IndexError):
            return
        if len(p) < 2 or not np.isfinite(p).all() or np.ptp(p, axis=0).max() < 1e-7:
            return
        reto = {"pts": np.c_[(p[:, 1] - p[0, 1]) * math.cos(math.radians(float(p[0, 0]))), p[:, 0] - p[0, 0]]}
        out.append({"id": ident, "nome": nome, "origem": origem, "restrito": bool(restrito), "pontos": p.tolist(),
                    "lados": [lado_alto(reto, 1), lado_alto(reto, -1)], "publica": False, **mais})

    try:
        for m in mmk.listar(pasta_projeto):
            if m["tipo"] == "Falha" and m["geometry"]["type"] == "LineString":
                por(f"marca:{m['id']}", m["nome"], "marcação sua", m.get("restrito"), m["geometry"]["coordinates"])
    except mmk.ErroMarcacoes:
        pass
    for ident, r in (mca.indice(pasta_projeto).get("camadas") or {}).items():
        if not isinstance(r, dict) or r.get("tema") != "geologia":
            continue
        if r.get("fonte") != "Minhas":
            if area is None:
                continue
            try:
                cam = os.path.join(pasta_projeto, *str(r["arquivo"]).replace("\\", "/").split("/"))
                linhas, cx = _publicas(cam, os.path.getmtime(cam))
            except (OSError, ValueError, KeyError, TypeError):
                continue
            toca = (cx[:, 0] <= area[2]) & (cx[:, 2] >= area[0]) & (cx[:, 1] <= area[3]) & (cx[:, 3] >= area[1])
            for i in np.flatnonzero(toca):
                c, props = linhas[i]
                marca = hashlib.sha256(json.dumps(c).encode()).hexdigest()[:12]      # o mesmo id se a camada for baixada de novo
                por(f"camada:{ident}:{marca}", _nome_publica(props, c), str(r.get("nome") or ident), False, c, publica=True,
                    escala=r.get("escala"), tipo=props.get("tipo"))
            continue
        try:
            with open(os.path.join(pasta_projeto, *str(r["arquivo"]).replace("\\", "/").split("/")), encoding="utf-8") as f:
                feats = json.load(f)["features"]
        except (OSError, ValueError, KeyError, TypeError):
            continue
        for i, f in enumerate(feats):
            g = f.get("geometry") or {}
            partes = {"LineString": [g.get("coordinates")], "MultiLineString": g.get("coordinates")}.get(g.get("type")) or []
            nome = str((f.get("properties") or {}).get(r.get("coluna_nome") or "") or "").strip() or f"Linha {i + 1}"
            for k, c in enumerate(partes):
                por(f"camada:{ident}:{i}:{k}", nome if len(partes) == 1 else f"{nome} (parte {k + 1})", str(r.get("nome") or ident),
                    r.get("restrito"), c)
    if area is not None:
        c = np.array([la.mean(), lo.mean()])

        def perto(f):
            q = _reamostrar(np.asarray(f["pontos"]), 200)
            return ((q[:, 0] >= area[1]) & (q[:, 0] <= area[3]) & (q[:, 1] >= area[0]) & (q[:, 1] <= area[2])).any()
        out = _sem_repetidas(list(filter(perto, out)))
        kx = 111.2 * math.cos(math.radians(c[0]))
        pts = np.c_[(lo - c[1]) * kx, (la - c[0]) * 111.2]
        for f in out:
            p = np.asarray(f["pontos"])
            f["lado_de"] = _lado_de({"pts": np.c_[(p[:, 1] - c[1]) * kx, (p[:, 0] - c[0]) * 111.2]}, pts)
            f["pocos"] = [int((f["lado_de"] > 0).sum()), int((f["lado_de"] < 0).sum())]
        # primeiro as suas, depois as que têm poços dos dois lados para estimar o rejeito, depois as mais perto
        out.sort(key=lambda f: (f["publica"], min(f["pocos"]) < MIN_LADO, float(np.hypot(*(np.asarray(f["pontos"]) - c).T).min())))
    return out[:MAX_LISTA]


def escolhidas(lista: list[dict], pedido: list[dict]) -> list[dict]:
    """As falhas marcadas na tela, prontas para `preparar`. pedido: [{id, rejeito_m?, alto: 0 (esquerda) ou 1 (direita)}]."""
    por = {f["id"]: f for f in lista}
    out = []
    for x in pedido or []:
        f = por.get(str(x.get("id")))
        if f is None:
            continue
        r = str(x.get("rejeito_m") if x.get("rejeito_m") is not None else "").strip().replace(",", ".")
        try:
            v = abs(float(r)) * (-1 if x.get("alto") else 1) if r else None
        except ValueError as e:
            raise ErroFalha(f"{f['nome']}: o rejeito precisa ser um número, em metros.") from e
        out.append({**{k: f[k] for k in ("id", "nome", "origem", "restrito", "pontos")}, "rejeito_m": v})
    return out


def preparar(linhas: list[dict], lat0: float, lon0: float, limite=None) -> list[dict]:
    """[{nome, pontos: [[lat, lon], …], rejeito_m?}] → falhas no plano do bloco (km). `rejeito_m` > 0: o lado esquerdo de
    quem anda pela linha, na ordem dos pontos, está mais alto. `limite`: contorno do bloco, em km."""
    from . import bloco as mbl                                       # bloco importa interpolacao, que usa este módulo
    out = []
    for i, li in enumerate(linhas or []):
        nome = str(li.get("nome") or "").strip() or f"Falha {i + 1}"
        try:
            geo = np.asarray(li["pontos"], float).reshape(-1, 2)
        except (KeyError, TypeError, ValueError) as e:
            raise ErroFalha(f"{nome}: linha sem coordenadas válidas.") from e
        if not np.isfinite(geo).all():
            raise ErroFalha(f"{nome}: linha sem coordenadas válidas.")
        x, y, _, _ = mbl.plano(geo[:, 0], geo[:, 1], lat0, lon0)
        p = np.c_[x, y]
        p = p[np.r_[True, np.hypot(*np.diff(p, axis=0).T) > 1e-6]] if len(p) > 1 else p
        if len(p) < 2:
            raise ErroFalha(f"{nome}: a linha precisa de ao menos dois pontos diferentes.")
        r = li.get("rejeito_m")
        if r in (None, ""):
            r = None
        else:
            r = float(r)
            if not math.isfinite(r) or abs(r) > REJEITO_MAX_M:
                raise ErroFalha(f"{nome}: rejeito fora do esperado (até {REJEITO_MAX_M:.0f} m).")
        aberta = [True, True]                                        # a ponta morre dentro do bloco
        if limite is not None and len(limite) >= 3:
            aberta = [bool(v) for v in mbl.dentro(np.asarray(limite, float), p[[0, -1], 0], p[[0, -1], 1])]
        out.append({"nome": nome, "pts": p.tolist(), "rejeito_m": r, "pontas": aberta,
                    "origem": li.get("origem") or "", "restrito": bool(li.get("restrito"))})
    return out


def no_bloco(falhas: list[dict], contorno) -> tuple[list[dict], list[str]]:
    """(as que passam dentro do contorno, os nomes das outras)."""
    from . import bloco as mbl
    dentro, fora = [], []
    for f in falhas:
        q = _reamostrar(np.asarray(f["pts"], float), 200)
        ok = mbl.dentro(np.asarray(contorno, float), q[:, 0], q[:, 1])
        if ok.any():
            traco: list[list] = []                                   # o que se desenha: só o trecho dentro do bloco
            for k in np.flatnonzero(ok):
                if k == 0 or not ok[k - 1]:
                    traco.append([])
                traco[-1].append([round(float(v), 4) for v in q[k]])
            dentro.append(dict(f, traco=[t for t in traco if len(t) > 1]))
        else:
            fora.append(f["nome"])
    return dentro, fora


def degrau(falha: dict, x, y) -> np.ndarray:
    """Degrau unitário da falha: +½ à esquerda da linha, −½ à direita, junto dela."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    q = _reamostrar(np.asarray(falha["pts"], float), N_PEDACOS)
    s = np.r_[0.0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]
    t = (s[:-1] + s[1:]) / 2 / s[-1]                                 # 0 a 1 ao longo da linha
    a, b = falha.get("pontas") or (True, True)
    if a and b:
        w = np.sqrt(np.clip(1 - (2 * t - 1) ** 2, 0, 1))
    elif a:
        w = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    elif b:
        w = np.sqrt(np.clip(1 - t ** 2, 0, 1))
    else:
        w = np.ones(len(t))
    out = np.zeros(np.broadcast(x, y).shape)
    for i in range(len(t)):
        ax, ay, bx, by = q[i, 0] - x, q[i, 1] - y, q[i + 1, 0] - x, q[i + 1, 1] - y
        out = out + w[i] * np.arctan2(ax * by - ay * bx, ax * bx + ay * by)
    return out / (2 * math.pi)


def _resto_dos_vizinhos(pts: np.ndarray, campos: np.ndarray) -> np.ndarray:
    """Cada valor menos o do plano dos vizinhos, sem o próprio (linear nos dados: vale para o topo e para o degrau)."""
    n = len(pts)
    d = np.hypot(pts[:, None, 0] - pts[None, :, 0], pts[:, None, 1] - pts[None, :, 1])
    np.fill_diagonal(d, np.inf)
    out = np.zeros_like(campos)
    for i in range(n):
        j = np.argsort(d[i])[:VIZINHOS]
        j = j[np.isfinite(d[i, j])]
        w = 1.0 / np.maximum(d[i, j], 0.05)
        a = np.c_[np.ones(len(j)), pts[j] - pts[i]]
        if len(j) >= 5 and np.linalg.cond(a) < 1e3:
            sw = np.sqrt(w)[:, None]
            prev = np.linalg.lstsq(a * sw, campos[j] * sw, rcond=None)[0][0]
        else:
            prev = (w[:, None] * campos[j]).sum(0) / w.sum()
        out[i] = campos[i] - prev
    return out


def _lado_de(falha: dict, pts: np.ndarray) -> np.ndarray:
    """De que lado da linha está cada poço: 1 esquerda, −1 direita, 0 longe dela ou além das pontas."""
    p = np.asarray(falha["pts"], float)
    a, v = p[:-1], np.diff(p, axis=0)
    comp = float(np.hypot(*v.T).sum())
    t = np.clip(((pts[:, None, :] - a[None]) * v[None]).sum(2) / (v ** 2).sum(1)[None], 0, 1)
    d = pts[:, None, :] - (a[None] + t[..., None] * v[None])
    dist = np.hypot(d[..., 0], d[..., 1])
    k = dist.argmin(1)
    i = np.arange(len(pts))
    lado = v[k, 0] * d[i, k, 1] - v[k, 1] * d[i, k, 0]
    # só quem está ao lado da linha: além das pontas não há lado
    ao_lado = ~(((k == 0) & (t[i, k] <= 0)) | ((k == len(a) - 1) & (t[i, k] >= 1))) & (dist[i, k] <= comp)
    return np.where(ao_lado, np.sign(lado), 0).astype(int)


def _lados(falha: dict, pts: np.ndarray) -> tuple[int, int]:
    """Poços à esquerda e à direita da linha, a até um comprimento dela."""
    s = _lado_de(falha, pts)
    return int((s > 0).sum()), int((s < 0).sum())


def com_apoio(lista: list[dict], ids: list[str]) -> list[dict]:
    """Marca em `apoio` os poços de um lado que tem só o mínimo: sem um deles, o rejeito deixa de ser estimado.
    `ids`: os poços, na ordem em que foram a `disponiveis`."""
    for f in lista:
        s = f.pop("lado_de", None)
        f["apoio"] = [] if s is None or min(f["pocos"]) < MIN_LADO else \
            [i for i, v in zip(ids, s) if v and f["pocos"][0 if v > 0 else 1] == MIN_LADO]
    return lista


def rejeitos(falhas: list[dict], obs: list) -> list[dict]:
    """[{nome, rejeito_m, erro_m, origem: informado|estimado|sem_sinal|sem_dado, esquerda, direita}] para um horizonte."""
    pts = np.array([[o[0], o[1]] for o in obs], float).reshape(-1, 2)
    val = np.array([o[2] for o in obs], float)
    out, estimar = [], []
    for k, f in enumerate(falhas):
        e, d = _lados(f, pts)
        r, origem = f.get("rejeito_m"), "informado"
        if r is None:
            r, origem = 0.0, "sem_dado"
            if min(e, d) >= MIN_LADO:
                estimar.append(k)
        out.append({"nome": f["nome"], "rejeito_m": float(r), "erro_m": None, "origem": origem, "esquerda": e, "direita": d})
    if estimar:
        fis = np.c_[tuple(degrau(f, pts[:, 0], pts[:, 1]) for f in falhas)]
        fixo = fis @ np.array([x["rejeito_m"] for x in out])
        r = _resto_dos_vizinhos(pts, np.c_[val - fixo, fis[:, estimar]])
        t, _, posto, _ = np.linalg.lstsq(r[:, 1:], r[:, 0], rcond=1e-3)
        if posto == len(estimar):
            sobra = r[:, 0] - r[:, 1:] @ t
            var = float(sobra @ sobra) / max(1, len(pts) - len(estimar))
            erro = np.sqrt(var * np.diag(np.linalg.inv(r[:, 1:].T @ r[:, 1:])))
            for k, v, s in zip(estimar, t, erro):
                tem = abs(v) >= ERROS_MIN * s and abs(v) <= REJEITO_MAX_M
                out[k].update(rejeito_m=float(v) if tem else 0.0, erro_m=float(s), origem="estimado" if tem else "sem_sinal")
    return out


def lado_alto(falha: dict, rejeito_m: float) -> str:
    """Para que lado (norte, nordeste…) fica o bloco mais alto."""
    p = np.asarray(falha["pts"], float)
    dx, dy = p[-1] - p[0]
    nx, ny = (-dy, dx) if rejeito_m >= 0 else (dy, -dx)
    return LADOS[int(round(math.degrees(math.atan2(nx, ny)) / 45)) % 8]


def resumo(falhas: list[dict], superficies: list[dict]) -> list[str]:
    """Avisos das falhas que não cortaram algum topo. Os rejeitos ficam em `superficies[].falhas`."""
    out = []
    for i, f in enumerate(falhas):
        por = [(s["nome"], s["falhas"][i]) for s in superficies if s.get("falhas")]
        nada = [n for n, r in por if r["origem"] == "sem_sinal"]
        falta = [n for n, r in por if r["origem"] == "sem_dado"]
        t = []
        if nada:
            t.append(f"os poços não mostram deslocamento em {', '.join(nada)}")
        if falta:
            t.append(f"faltam poços dos dois lados (ao menos {MIN_LADO} de cada) em {', '.join(falta)}")
        if t:
            out.append(f"Falha “{f['nome']}”: {'; '.join(t)}. Ali ela não corta; se você souber o rejeito, informe.")
    return out


class ComFalhas:
    """Um método de interpolação com degraus ao longo das falhas. Mesmo contrato dos métodos."""

    def __init__(self, ajustar, obs: list, falhas: list[dict]):
        self.falhas = falhas
        self.rejeitos = rejeitos(falhas, obs)
        d = self._soma([o[0] for o in obs], [o[1] for o in obs])
        self.aj = ajustar([(o[0], o[1], o[2] - float(v), *o[3:]) for o, v in zip(obs, d)])
        for nome in ("metodo", "cfg", "info", "avisos", "hull", "espacial"):
            setattr(self, nome, getattr(self.aj, nome))
        if hasattr(self.aj, "sigma"):
            self.sigma = self.aj.sigma

    def __len__(self):
        return len(self.aj)

    def _soma(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        s = np.zeros(np.broadcast(x, y).shape)
        for f, r in zip(self.falhas, self.rejeitos):
            if r["rejeito_m"]:
                s = s + r["rejeito_m"] * degrau(f, x, y)
        return s

    def valores(self, x, y):
        return self.aj.valores(x, y) + self._soma(x, y)

    def grade(self, grade_):
        z, controle = self.aj.grade(grade_)
        gx = grade_["x0"] + np.arange(grade_["nx"]) * grade_["passo"]
        gy = grade_["y0"] + np.arange(grade_["ny"]) * grade_["passo"]
        return z + self._soma(*np.meshgrid(gx, gy)), controle

    def valor(self, x, y, sem_poco=None):
        """`sem_poco`: a superfície é refeita sem o poço; o rejeito continua o estimado com todos."""
        v, dentro, dist = self.aj.valor(x, y, sem_poco)
        return (v if v is None else v + float(self._soma(x, y))), dentro, dist

    def descricao(self):
        return self.aj.descricao() + f", com {len(self.falhas)} falha(s)"
