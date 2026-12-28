"""UTM no SIRGAS 2000 (elipsoide GRS80), sem bibliotecas de fora.

Projeção transversa de Mercator pelas séries de Krüger em *n* (6ª ordem, como em Karney,
2011, "Transverse Mercator with an accuracy of a few nanometers"): erro de nanômetros dentro
do fuso — muito abaixo de qualquer coisa que importe aqui. Os testes conferem com o pyproj.

O SIRGAS 2000 é o datum oficial do Brasil (e o dos arquivos da ANP); para fins práticos,
coincide com o WGS 84 (diferença de centímetros).
"""

from __future__ import annotations

import math

import numpy as np

A = 6378137.0                    # GRS80
F = 1 / 298.257222101
K0 = 0.9996
FALSO_LESTE = 500000.0
FALSO_NORTE_SUL = 10000000.0

def _series(a: float, f: float):
    """(raio retificador, α, β, excentricidade) do elipsoide."""
    n = f / (2 - f)
    a1 = a / (1 + n) * (1 + n ** 2 / 4 + n ** 4 / 64 + n ** 6 / 256)
    alfa = [None,
            n / 2 - 2 * n ** 2 / 3 + 5 * n ** 3 / 16 + 41 * n ** 4 / 180 - 127 * n ** 5 / 288 + 7891 * n ** 6 / 37800,
            13 * n ** 2 / 48 - 3 * n ** 3 / 5 + 557 * n ** 4 / 1440 + 281 * n ** 5 / 630 - 1983433 * n ** 6 / 1935360,
            61 * n ** 3 / 240 - 103 * n ** 4 / 140 + 15061 * n ** 5 / 26880 + 167603 * n ** 6 / 181440,
            49561 * n ** 4 / 161280 - 179 * n ** 5 / 168 + 6601661 * n ** 6 / 7257600,
            34729 * n ** 5 / 80640 - 3418889 * n ** 6 / 1995840,
            212378941 * n ** 6 / 319334400]
    beta = [None,
            n / 2 - 2 * n ** 2 / 3 + 37 * n ** 3 / 96 - n ** 4 / 360 - 81 * n ** 5 / 512 + 96199 * n ** 6 / 604800,
            n ** 2 / 48 + n ** 3 / 15 - 437 * n ** 4 / 1440 + 46 * n ** 5 / 105 - 1118711 * n ** 6 / 3870720,
            17 * n ** 3 / 480 - 37 * n ** 4 / 840 - 209 * n ** 5 / 4480 + 5569 * n ** 6 / 90720,
            4397 * n ** 4 / 161280 - 11 * n ** 5 / 504 - 830251 * n ** 6 / 7257600,
            4583 * n ** 5 / 161280 - 108847 * n ** 6 / 3991680,
            20648693 * n ** 6 / 638668800]
    return a1, alfa, beta, math.sqrt(f * (2 - f))


_A1, _ALFA, _BETA, _E = _series(A, F)


def fuso(lon: float) -> int:
    """Fuso UTM da longitude (graus)."""
    return int(math.floor((lon + 180.0) / 6.0)) + 1


def meridiano_central(z: int) -> float:
    return -183.0 + 6.0 * z


def epsg(z: int, sul: bool = True) -> int:
    """Código EPSG do SIRGAS 2000 / UTM (17S–25S: 31977–31985; 18N–22N: 31972–31976)."""
    return (31960 if sul else 31954) + z


def para_utm(lat, lon, z: int | None = None, sul: bool | None = None):
    """(leste, norte) em metros. Sem `z`, o fuso da primeira longitude; sem `sul`, pelo sinal
    da primeira latitude. Pontos fora do fuso escolhido também funcionam (até ~3° além)."""
    lat = np.asarray(lat, float)
    lon = np.asarray(lon, float)
    if z is None:
        z = fuso(float(np.ravel(lon)[0]))
    if sul is None:
        sul = float(np.ravel(lat)[0]) < 0
    phi = np.radians(lat)
    lam = np.radians(lon - meridiano_central(z))
    t = np.sinh(np.arctanh(np.sin(phi)) - _E * np.arctanh(_E * np.sin(phi)))
    xi_l = np.arctan2(t, np.cos(lam))
    eta_l = np.arctanh(np.sin(lam) / np.sqrt(1 + t ** 2))
    xi, eta = xi_l.copy(), eta_l.copy()
    for j in range(1, 7):
        xi = xi + _ALFA[j] * np.sin(2 * j * xi_l) * np.cosh(2 * j * eta_l)
        eta = eta + _ALFA[j] * np.cos(2 * j * xi_l) * np.sinh(2 * j * eta_l)
    leste = FALSO_LESTE + K0 * _A1 * eta
    norte = K0 * _A1 * xi + (FALSO_NORTE_SUL if sul else 0.0)
    return leste, norte


def de_utm(leste, norte, z: int, sul: bool = True):
    """(lat, lon) em graus."""
    return de_tm(leste, norte, meridiano_central(z), fn=FALSO_NORTE_SUL if sul else 0.0)


def de_tm(leste, norte, mc: float, k0: float = K0, fe: float = FALSO_LESTE, fn: float = 0.0, elipsoide=(A, F)):
    """(lat, lon) em graus, no mesmo datum, de uma transversa de Mercator qualquer com origem no Equador: meridiano
    central, fator de escala, falso leste e falso norte (metros) e elipsoide (semieixo maior, achatamento)."""
    a1, _, beta, e = _series(*elipsoide)
    leste = np.asarray(leste, float)
    norte = np.asarray(norte, float)
    xi = (norte - fn) / (k0 * a1)
    eta = (leste - fe) / (k0 * a1)
    xi_l, eta_l = xi.copy(), eta.copy()
    for j in range(1, 7):
        xi_l = xi_l - beta[j] * np.sin(2 * j * xi) * np.cosh(2 * j * eta)
        eta_l = eta_l - beta[j] * np.cos(2 * j * xi) * np.sinh(2 * j * eta)
    tau_l = np.sin(xi_l) / np.sqrt(np.sinh(eta_l) ** 2 + np.cos(xi_l) ** 2)
    lam = np.arctan2(np.sinh(eta_l), np.cos(xi_l))
    tau = tau_l.copy()                                   # Newton para a latitude conforme
    for _ in range(6):
        sigma = np.sinh(e * np.arctanh(e * tau / np.sqrt(1 + tau ** 2)))
        tau_i = tau * np.sqrt(1 + sigma ** 2) - sigma * np.sqrt(1 + tau ** 2)
        d = (tau_l - tau_i) / np.sqrt(1 + tau_i ** 2) * (1 + (1 - e ** 2) * tau ** 2) / \
            ((1 - e ** 2) * np.sqrt(1 + tau ** 2))
        tau = tau + d
        if np.all(np.abs(d) < 1e-14):
            break
    return np.degrees(np.arctan(tau)), np.degrees(lam) + mc


# SAD 69 → SIRGAS 2000: translação oficial do IBGE (Resolução do Presidente 1/2005), em metros
SAD69 = (6378160.0, 1 / 298.25)
SAD69_SIRGAS = (-67.35, 3.88, -38.22)


def de_policonica(leste, norte, mc: float = -54.0, fe: float = 5_000_000.0, fn: float = 10_000_000.0, elipsoide=SAD69):
    """(lat, lon) em graus, no mesmo datum, da policônica com origem no Equador. Os valores iniciais são os da Policônica do
    Brasil. Inversa por Newton, como em Snyder (1987), "Map Projections: A Working Manual"."""
    a, f = elipsoide
    e2 = f * (2 - f)
    x, ya = np.asarray(leste, float) - fe, (np.asarray(norte, float) - fn) / a
    b = (x / a) ** 2 + ya ** 2
    c0, c2 = 1 - e2 / 4 - 3 * e2 ** 2 / 64 - 5 * e2 ** 3 / 256, 3 * e2 / 8 + 3 * e2 ** 2 / 32 + 45 * e2 ** 3 / 1024
    c4, c6 = 15 * e2 ** 2 / 256 + 45 * e2 ** 3 / 1024, 35 * e2 ** 3 / 3072
    phi = np.where(np.abs(ya) < 1e-9, 1e-9, ya)
    for _ in range(12):
        s2 = np.sin(2 * phi)
        c = np.sqrt(1 - e2 * np.sin(phi) ** 2) * np.tan(phi)
        m = c0 * phi - c2 * s2 + c4 * np.sin(4 * phi) - c6 * np.sin(6 * phi)
        ml = c0 - 2 * c2 * np.cos(2 * phi) + 4 * c4 * np.cos(4 * phi) - 6 * c6 * np.cos(6 * phi)
        d = (ya * (c * m + 1) - m - 0.5 * (m ** 2 + b) * c) / (e2 * s2 * (m ** 2 + b - 2 * ya * m) / (4 * c) +
                                                                (ya - m) * (c * ml - 2 / s2) - ml)
        phi = phi - d
        if np.all(np.abs(d) < 1e-13):
            break
    c = np.sqrt(1 - e2 * np.sin(phi) ** 2) * np.tan(phi)
    return np.degrees(phi), np.degrees(np.arcsin(x * c / a) / np.sin(phi)) + mc


def sad69_para_sirgas(lat, lon):
    """(lat, lon) SAD 69 → SIRGAS 2000, em graus, pelas coordenadas geocêntricas (altitude zero)."""
    a, f = SAD69
    phi, lam = np.radians(np.asarray(lat, float)), np.radians(np.asarray(lon, float))
    e2 = f * (2 - f)
    n = a / np.sqrt(1 - e2 * np.sin(phi) ** 2)
    x = n * np.cos(phi) * np.cos(lam) + SAD69_SIRGAS[0]
    y = n * np.cos(phi) * np.sin(lam) + SAD69_SIRGAS[1]
    z = n * (1 - e2) * np.sin(phi) + SAD69_SIRGAS[2]
    e2 = F * (2 - F)
    p = np.hypot(x, y)
    phi = np.arctan2(z, p * (1 - e2))
    for _ in range(6):
        n = A / np.sqrt(1 - e2 * np.sin(phi) ** 2)
        h = p / np.cos(phi) - n
        phi = np.arctan2(z, p * (1 - e2 * n / (n + h)))
    return np.degrees(phi), np.degrees(np.arctan2(y, x))


def wkt(z: int, sul: bool = True) -> str:
    """WKT (ESRI, para o .prj) do SIRGAS 2000 / UTM."""
    return ('PROJCS["SIRGAS_2000_UTM_Zone_%d%s",GEOGCS["GCS_SIRGAS_2000",DATUM["D_SIRGAS_2000",'
            'SPHEROID["GRS_1980",6378137.0,298.257222101]],PRIMEM["Greenwich",0.0],'
            'UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],'
            'PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",%.1f],'
            'PARAMETER["Central_Meridian",%.1f],PARAMETER["Scale_Factor",0.9996],'
            'PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]'
            % (z, "S" if sul else "N", FALSO_NORTE_SUL if sul else 0.0, meridiano_central(z)))
