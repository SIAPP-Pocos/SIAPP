"""Linha sísmica em SEG-Y: abrir, ver a seção e pôr a linha no mapa com os poços perto dela.

O arquivo nunca vai inteiro para a memória: os traços são lidos por posição, e só os que cabem na tela. Ele também não fica aberto
(no Windows, um arquivo aberto não pode ser movido nem apagado).

O que se lê do padrão SEG-Y (SEG, revisões 0, 1 e 2), em posições de byte contadas de 1:

- cabeçalho textual (3.200 bytes, EBCDIC ou ASCII) e binário (400): intervalo de amostragem (3217), amostras por traço (3221),
  formato (3225), cabeçalhos textuais extras (3505). A ordem dos bytes é a que dá um formato conhecido;
- de cada traço (240 bytes): CDP (21), afastamento (37), escalar das coordenadas (71), fonte (73, 77), receptor (81, 85), unidade das
  coordenadas (89), início da gravação (109) e as da revisão 1: CDP X e Y (181, 185), inline (189) e crossline (193).

O SEG-Y **não diz** em que projeção, fuso ou datum estão as coordenadas; às vezes o cabeçalho textual diz. Por isso a pessoa informa, e
o mapa mostra onde a linha caiu.

Não faz: empilhar, migrar, filtrar, converter tempo em profundidade nem abrir volume 3D como volume (dá para ver um trecho de traços).
"""

from __future__ import annotations

import os
import re
import struct

import numpy as np

from . import utm
from . import formatos
from .checkshot import mapa_bytes, texto_cabecalho

FORMATOS = {1: ("IBM de 4 bytes", "u4"), 2: ("inteiro de 4 bytes", "i4"), 3: ("inteiro de 2 bytes", "i2"), 5: ("IEEE de 4 bytes", "f4"),
            6: ("IEEE de 8 bytes", "f8"), 8: ("inteiro de 1 byte", "i1"), 10: ("inteiro sem sinal de 4 bytes", "u4"),
            11: ("inteiro sem sinal de 2 bytes", "u2"), 16: ("inteiro sem sinal de 1 byte", "u1")}
MAX_TRACOS = 200_000                      # acima disso é volume 3D: ler os cabeçalhos levaria minutos
MAX_LARGURA, MAX_ALTURA = 1600, 1000
MAX_PONTOS_MAPA = 1000
RAIO_TERRA_KM = 6371.0
CAMPOS = [("cdp", 20, "i4"), ("offset", 36, "i4"), ("scalco", 70, "i2"), ("sx", 72, "i4"), ("sy", 76, "i4"), ("gx", 80, "i4"),
          ("gy", 84, "i4"), ("unidade", 88, "i2"), ("inicio", 108, "i2"), ("ns", 114, "u2"), ("cdpx", 180, "i4"), ("cdpy", 184, "i4"),
          ("inline", 188, "i4"), ("xline", 192, "i4")]


class ErroSismica(ValueError):
    pass


def ibm_para_float(u: np.ndarray) -> np.ndarray:
    """Ponto flutuante IBM de 32 bits (base 16, expoente com excesso 64)."""
    u = u.astype(np.uint32)
    mant = (u & 0x00FFFFFF).astype(np.float64) / 16777216.0
    v = np.ldexp(mant, 4 * (((u >> 24) & 0x7F).astype(np.int32) - 64))
    return np.where(u >> 31, -v, v).astype(np.float32)


# migrada em profundidade (PSDM): o campo do intervalo guarda milímetros em vez de microssegundos, então o número serve em metros
_RE_PROFUNDIDADE = re.compile(r"PSDM|/PROFUNDIDADE/", re.IGNORECASE)


class Linha:
    """Um SEG-Y aberto só para leitura."""

    def __init__(self, caminho: str):
        self.caminho, tam = caminho, os.path.getsize(caminho)
        with open(caminho, "rb") as f:
            cab = f.read(3600)
            if len(cab) < 3600:
                raise ErroSismica("O arquivo é curto demais para ser um SEG-Y.")
            real = formatos.pelos_bytes(cab)
            if real["envelope"] and real["formato"] == "segy":
                raise ErroSismica("Este SEG-Y é uma cópia de fita (.tif). O SIAPP reconhece esse formato, mas ainda não o abre.")
            if real["envelope"]:
                raise ErroSismica("Este arquivo é um perfil em cópia de fita, não um SEG-Y. Abra-o na aba Perfis.")
            self.texto = texto_cabecalho(cab)
            e, fmt = self._ordem(cab)
            self.ordem, self.formato = e, fmt
            self.dt_us, ns = struct.unpack(e + "H", cab[3216:3218])[0], struct.unpack(e + "H", cab[3220:3222])[0]
            extras, revisao = struct.unpack(e + "h", cab[3504:3506])[0], cab[3500]
            if revisao >= 2:
                ns = struct.unpack(e + "I", cab[3268:3272])[0] or ns
            self.inicio_dados = 3600 + 3200 * self._extras(f, extras, tam)
            f.seek(self.inicio_dados)
            h = f.read(240)
            if len(h) < 240:
                raise ErroSismica("O arquivo não tem nenhum traço.")
            ns_traco, dt_traco = struct.unpack(e + "HH", h[114:118])
            self.avisos = []
            if not ns:
                ns = ns_traco
            elif ns_traco and ns_traco != ns and revisao < 2:
                self.avisos.append(f"O cabeçalho do arquivo diz {ns} amostras por traço e o do primeiro traço diz {ns_traco}. Vale a do arquivo.")
            self.dt_us = self.dt_us or dt_traco
        if not ns or not self.dt_us:
            raise ErroSismica("O arquivo não diz quantas amostras tem cada traço ou o intervalo entre elas.")
        self.ns = int(ns)
        self._tipo = np.dtype(e + FORMATOS[fmt][1])
        self.tam_traco = 240 + self.ns * self._tipo.itemsize
        self.n, resto = divmod(tam - self.inicio_dados, self.tam_traco)
        if not self.n:
            raise ErroSismica("O arquivo não tem nenhum traço inteiro.")
        if self.n > MAX_TRACOS:
            raise ErroSismica(f"São {self.n:,} traços: parece um volume 3D. O SIAPP abre linhas de até {MAX_TRACOS:,}.".replace(",", "."))
        if resto:
            self.avisos.append("O tamanho do arquivo não bate com o número de amostras: ele pode estar cortado ou ter traços de tamanhos "
                               "diferentes. Confira se a figura faz sentido.")
        cabecalho = np.dtype({"names": [c[0] for c in CAMPOS], "formats": [e + c[2] for c in CAMPOS], "offsets": [c[1] for c in CAMPOS],
                              "itemsize": self.tam_traco})
        mapa = np.memmap(caminho, mode="r", offset=self.inicio_dados, shape=(self.n,), dtype=cabecalho)
        self.h = {c[0]: np.array(mapa[c[0]]) for c in CAMPOS}
        del mapa
        self.inicio_ms = float(self.h["inicio"][0])
        if np.any(self.h["inicio"] != self.h["inicio"][0]):
            self.avisos.append("Os traços começam em tempos diferentes. A figura usa o tempo do primeiro.")

    @staticmethod
    def _ordem(cab: bytes) -> tuple[str, int]:
        for e in (">", "<"):
            fmt = struct.unpack(e + "h", cab[3224:3226])[0]
            if fmt in FORMATOS:
                return e, fmt
        fmt = struct.unpack(">h", cab[3224:3226])[0]
        raise ErroSismica(f"O SIAPP não lê o formato de amostra deste arquivo (código {fmt}), ou ele não é um SEG-Y.")

    @staticmethod
    def _extras(f, extras: int, tam: int) -> int:
        """Quantos cabeçalhos textuais extras. −1: vão até o que tem a marca de fim."""
        if extras >= 0:
            return extras if 3600 + 3200 * extras < tam else 0
        for k in range(1, 101):
            b = f.read(3200)
            if len(b) < 3200:
                break
            if "ENDTEXT" in texto_cabecalho(b).upper().replace(" ", ""):
                return k
        raise ErroSismica("Não achei o fim dos cabeçalhos de texto deste arquivo.")

    # ------------------------------------------------------------ amostras
    def amostras(self, indices: np.ndarray, s0: int = 0, s1: int | None = None) -> np.ndarray:
        """[traço, amostra] em ponto flutuante. Valor que não é número vira zero."""
        n, b = (self.ns if s1 is None else s1) - s0, self._tipo.itemsize
        a = np.empty((len(indices), n), self._tipo)
        with open(self.caminho, "rb") as f:
            for k, i in enumerate(indices):
                f.seek(self.inicio_dados + int(i) * self.tam_traco + 240 + s0 * b)
                lido = f.read(n * b)
                if len(lido) < n * b:
                    raise ErroSismica("O arquivo mudou no disco. Abra de novo.")
                a[k] = np.frombuffer(lido, self._tipo)
        a = ibm_para_float(a) if self.formato == 1 else a.astype(np.float32)
        if self.formato in (10, 11, 16):                    # sem sinal: o zero da onda é o meio da escala
            a -= float(2 ** (8 * FORMATOS_BYTES[self.formato] - 1))
        a[~np.isfinite(a)] = 0.0
        return a

    # ------------------------------------------------------------ resumo
    def info(self) -> dict:
        h, avisos = self.h, list(self.avisos)
        cdp = h["cdp"]
        n_cdp = len(np.unique(cdp))
        n_il, n_xl = len(np.unique(h["inline"])), len(np.unique(h["xline"]))
        troca = min(np.count_nonzero(np.diff(h[c])) for c in ("inline", "xline")) / self.n
        de_poco = "receiver_md" in mapa_bytes(self.texto)          # sísmica de poço: estes bytes guardam outra coisa
        # há linha 2D com cota e outros números nestes bytes
        caminho = self.caminho.replace("\\", "/")
        if not de_poco and "/SISMICA_2D/" not in caminho and n_il > 1 and n_xl > 1 and troca < 0.2 and self.n > 0.3 * n_il * n_xl:
            avisos.append(f"Parece um volume 3D ({n_il} inlines × {n_xl} crosslines). A figura mostra os traços na ordem do arquivo: escolha um trecho.")
        elif n_cdp > 1 and self.n >= 2 * n_cdp and np.any(h["offset"] != h["offset"][0]):
            avisos.append(f"Parece dado não empilhado (cerca de {self.n / n_cdp:.0f} traços por ponto). A figura não é uma seção pronta.")
        em_metros = bool(_RE_PROFUNDIDADE.search(caminho))
        if em_metros:
            avisos.append("O nome ou a pasta diz que esta sísmica foi migrada em profundidade: o eixo vertical está em metros, não em "
                          "tempo. Confira no cabeçalho do arquivo.")
        return {"unidade": "m" if em_metros else "ms", "nome": os.path.basename(self.caminho), "tracos": self.n, "amostras": self.ns,
                "intervalo_ms": self.dt_us / 1000,
                "inicio_ms": self.inicio_ms, "fim_ms": self.inicio_ms + (self.ns - 1) * self.dt_us / 1000, "formato": FORMATOS[self.formato][0],
                "ordem": "do mais para o menos significativo" if self.ordem == ">" else "do menos para o mais significativo",
                "cdp": [int(cdp[0]), int(cdp[-1])] if n_cdp > 1 else None, "texto": self.texto, "avisos": avisos,
                "coordenadas": self.coordenadas_resumo(), "sistema": sistema_no_texto(self.texto)}

    # ------------------------------------------------------------ coordenadas
    def _candidatas(self):
        """(de onde vem, x, y) com o escalar aplicado, na ordem de preferência. Zero é "sem coordenada"."""
        h = self.h
        esc = h["scalco"].astype(float)
        fator = np.where(esc < 0, 1 / np.where(esc == 0, 1, -esc), np.where(esc > 0, esc, 1.0))
        for origem, xs, ys in (("ponto médio, CDP", ("cdpx",), ("cdpy",)), ("meio entre fonte e receptor", ("sx", "gx"), ("sy", "gy")),
                               ("fonte", ("sx",), ("sy",)), ("receptor", ("gx",), ("gy",))):
            vale = np.all([h[c] != 0 for c in xs + ys], axis=0)
            if vale.any():
                yield origem, sum(h[c].astype(float) for c in xs) / len(xs) * fator, sum(h[c].astype(float) for c in ys) / len(ys) * fator, vale

    def coordenadas(self) -> dict:
        """{sistema: {x, y, vale, origem, fator}} para os sistemas em que as coordenadas fazem sentido no Brasil: "graus", "utm" e "poli".

        Há arquivo com o escalar errado e com a coordenada boa num campo e outra coisa no vizinho (Tucano Central, 28/12/2026: CDP em
        policônica × 100, fonte em UTM). Por isso cada campo é testado contra os limites de cada sistema, como veio e dividido por 10 e 100."""
        saida, un = {}, int(self.h["unidade"][0])
        for origem, x, y, vale in self._candidatas():
            for sistema, (x0, x1, y0, y1) in LIMITES_XY.items():
                if sistema in saida or un == 4:
                    continue
                for fator in ({2: (1 / 3600,), 3: (1,)}.get(un, (1, 1 / 3600)) if sistema == "graus" else (1, 0.1, 0.01)):
                    xv, yv = x[vale] * fator, y[vale] * fator
                    if (xv.min() >= x0 and xv.max() <= x1 and yv.min() >= y0 and yv.max() <= y1) or \
                            (sistema == "utm" and fator == 1 and xv.min() >= x0 and xv.max() <= x1 and yv.min() > 0 and yv.max() <= 6e5):
                        saida[sistema] = {"x": x * fator, "y": y * fator, "vale": vale, "origem": origem, "fator": fator}
                        break
        return saida

    def coordenadas_resumo(self) -> dict:
        saida = {}
        for k, c in self.coordenadas().items():
            x, y = c["x"][c["vale"]], c["y"][c["vale"]]
            saida[k] = {"origem": c["origem"], "divididas_por": round(1 / c["fator"]), "x": [float(x.min()), float(x.max())],
                        "y": [float(y.min()), float(y.max())], "sem": int((~c["vale"]).sum())}
        return saida

    def lat_lon(self, datum: str = "sirgas", sistema: str = "utm", fuso: int | None = None,
                sul: bool = True) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(índices dos traços com coordenada, lat, lon) em SIRGAS 2000."""
        if datum not in ("sirgas", "sad69"):
            raise ErroSismica("Escolha o datum: SIRGAS 2000 ou SAD 69.")
        todas = self.coordenadas()
        if not todas:
            raise ErroSismica("Este arquivo não traz coordenadas que sirvam para o mapa.")
        c = todas.get(sistema)
        if c is None:
            raise ErroSismica("As coordenadas deste arquivo não cabem neste sistema. Tente outro.")
        k = np.flatnonzero(c["vale"])
        x, y = c["x"][k], c["y"][k]
        elipsoide = utm.SAD69 if datum == "sad69" else (utm.A, utm.F)
        if sistema == "graus":
            lat, lon = y, x
        elif sistema == "poli":
            lat, lon = utm.de_policonica(x, y, elipsoide=elipsoide)
        else:
            if not isinstance(fuso, int) or not 18 <= fuso <= 25:
                raise ErroSismica("Escolha o fuso UTM, de 18 a 25.")
            lat, lon = utm.de_tm(x, y, utm.meridiano_central(fuso), fn=utm.FALSO_NORTE_SUL if sul else 0.0, elipsoide=elipsoide)
        if datum == "sad69":
            lat, lon = utm.sad69_para_sirgas(lat, lon)
        dentro = np.isfinite(lat) & np.isfinite(lon) & (lat > -40) & (lat < 10) & (lon > -76) & (lon < -25)
        if dentro.mean() < 0.5:
            raise ErroSismica("Com este sistema e datum, a linha cai fora do Brasil. Confira o cabeçalho do arquivo.")
        return k[dentro], np.asarray(lat)[dentro], np.asarray(lon)[dentro]


# limites de x e y de cada sistema no Brasil, terra e mar (UTM no hemisfério norte é tratado à parte)
LIMITES_XY = {"utm": (1e5, 9e5, 5.8e6, 1.06e7), "poli": (2.7e6, 8.2e6, 5.8e6, 1.07e7), "graus": (-76.0, -25.0, -40.0, 10.0)}
FORMATOS_BYTES = {k: np.dtype(v[1]).itemsize for k, v in FORMATOS.items()}


def sistema_no_texto(texto: str) -> dict:
    """O que o cabeçalho textual diz da projeção, do fuso e do datum: só sugestão para a tela."""
    t = texto.upper()
    proj = "poli" if re.search(r"POLIC[OÔ]NICA|POLYCONIC", t) else "utm" if "UTM" in t else None
    datum = "sirgas" if re.search(r"SIRGAS|WGS[ -]?84", t) else "sad69" if re.search(r"SAD[ -]?(19)?69", t) else None
    m = re.search(r"(?:UTM|ZON[AE]|FUSO)\D{0,20}?\b(1[89]|2[0-5])\s*(?:([SN])\b|(SUL|NORTE|SOUTH|NORTH))?", t)
    if m:
        return {"datum": datum, "sistema": proj, "fuso": int(m.group(1)), "sul": not (m.group(2) or m.group(3) or "S").startswith("N")}
    m = re.search(r"(?:MC|MERIDIANO CENTRAL|CENTRAL MERIDIAN)\D{0,12}(\d{2})\b", t)
    mc = int(m.group(1)) if m else 0
    return {"datum": datum, "sistema": proj, "fuso": (183 - mc) // 6 if mc in range(33, 80, 6) else None, "sul": True}


# =================================================================== figura
def _agc(a: np.ndarray, janela: int) -> np.ndarray:
    """Ganho automático: cada amostra dividida pela média quadrática da janela em volta dela."""
    janela = max(3, min(janela, a.shape[1]))
    q = np.cumsum(np.pad(a.astype(np.float64) ** 2, ((0, 0), (1, 0))), axis=1)
    i = np.arange(a.shape[1])
    i0, i1 = np.maximum(i - janela // 2, 0), np.minimum(i + janela // 2 + 1, a.shape[1])
    rms = np.sqrt(np.maximum((q[:, i1] - q[:, i0]) / (i1 - i0), 0))
    return np.divide(a, rms, out=np.zeros_like(a, dtype=np.float64), where=rms > 0)


def figura(ln: Linha, *, traco0: int = 1, traco1: int | None = None, t0: float | None = None, t1: float | None = None,
           ganho: str = "nenhum", janela_ms: float = 500.0, corte: float = 99.0, largura: int = 1200, altura: int = 700) -> dict:
    """A seção em inteiros de −127 a 127 (um byte por ponto, linha a linha, do tempo menor para o maior).

    Cabendo menos colunas que traços, mostra um a cada tantos; cabendo menos linhas que amostras, a média de cada grupo. `corte`: o
    percentil da amplitude que vira a cor mais forte."""
    if ganho not in ("nenhum", "traco", "agc"):
        raise ErroSismica("Ganho desconhecido.")
    if not 50 <= corte <= 100 or not 10 <= janela_ms <= 10000:
        raise ErroSismica("Contraste ou janela fora do limite.")
    largura, altura = min(max(int(largura), 50), MAX_LARGURA), min(max(int(altura), 50), MAX_ALTURA)
    a, b = max(1, int(traco0)), min(ln.n, int(traco1 or ln.n))
    dt = ln.dt_us / 1000
    s0 = 0 if t0 is None else max(0, int(np.floor((t0 - ln.inicio_ms) / dt + 1e-6)))
    s1 = ln.ns if t1 is None else min(ln.ns, int(np.ceil((t1 - ln.inicio_ms) / dt - 1e-6)) + 1)
    if b < a or s1 - s0 < 2:
        raise ErroSismica("O trecho escolhido está vazio. Confira os traços e o tempo.")
    passo = int(np.ceil((b - a + 1) / largura))
    idx = np.arange(a - 1, b, passo)
    # o ganho por janela precisa do que vem antes e depois do trecho, para a cor não mudar com o zoom
    folga = int(janela_ms / dt) if ganho == "agc" else 0
    l0, l1 = max(0, s0 - folga), min(ln.ns, s1 + folga)
    v = ln.amostras(idx, l0, l1)
    if ganho == "agc":
        v = _agc(v, int(janela_ms / dt))
    v = v[:, s0 - l0:s1 - l0]
    if ganho == "traco":
        rms = np.sqrt((v.astype(np.float64) ** 2).mean(axis=1, keepdims=True))
        v = np.divide(v, rms, out=np.zeros(v.shape), where=rms > 0)
    grupo = int(np.ceil(v.shape[1] / altura))
    if grupo > 1:
        v = np.add.reduceat(v, np.arange(0, v.shape[1], grupo), axis=1) / np.diff(np.r_[np.arange(0, v.shape[1], grupo), v.shape[1]])
    forte = np.abs(v[v != 0])
    escala = float(np.percentile(forte, corte)) if forte.size else 0.0
    q = np.clip(np.rint(v / escala * 127), -127, 127).astype(np.int8) if escala else np.zeros(v.shape, np.int8)
    return {"colunas": int(q.shape[0]), "linhas": int(q.shape[1]), "traco0": a, "traco1": b, "passo": passo,
            "t0": ln.inicio_ms + s0 * dt, "t1": ln.inicio_ms + (s1 - 1) * dt, "amostras_por_linha": grupo, "escala": escala,
            "ganho": ganho, "pontos": q.T.tobytes()}


# =================================================================== mapa e poços
def _plano(lat, lon, lat0, lon0):
    r = np.pi / 180 * RAIO_TERRA_KM
    return (np.asarray(lon) - lon0) * r * np.cos(np.radians(lat0)), (np.asarray(lat) - lat0) * r


def no_mapa(ln: Linha, datum: str, sistema: str, fuso: int | None = None, sul: bool = True) -> dict:
    k, lat, lon = ln.lat_lon(datum, sistema, fuso, sul)
    x, y = _plano(lat, lon, float(lat.mean()), float(lon.mean()))
    d = np.r_[0.0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    p = np.unique(np.linspace(0, len(k) - 1, min(len(k), MAX_PONTOS_MAPA)).round().astype(int))
    return {"tracos": (k[p] + 1).tolist(), "pontos": np.c_[lat[p], lon[p]].round(6).tolist(), "km": float(d[-1])}


def pocos_perto(ln: Linha, pocos: list[dict], datum: str, sistema: str, fuso: int | None = None, sul: bool = True, ate_km: float = 1.0) -> list[dict]:
    """Os poços a até `ate_km` da linha, com o traço mais próximo de cada um."""
    if not 0 < ate_km <= 50:
        raise ErroSismica("Distância até a linha: use um valor de até 50 km.")
    k, lat, lon = ln.lat_lon(datum, sistema, fuso, sul)
    lat0, lon0 = float(lat.mean()), float(lon.mean())
    x, y = _plano(lat, lon, lat0, lon0)
    saida = []
    for w in pocos:
        px, py = _plano(w["lat"], w["lon"], lat0, lon0)
        if not (x.min() - ate_km <= px <= x.max() + ate_km and y.min() - ate_km <= py <= y.max() + ate_km):
            continue
        d = np.hypot(x - px, y - py)
        i = int(np.argmin(d))
        if d[i] <= ate_km:
            saida.append({**w, "traco": int(k[i]) + 1, "km": round(float(d[i]), 3)})
    return sorted(saida, key=lambda w: w["traco"])
