"""Planilhas sintéticas de petrofísica avançada (.xlsx), com o formato das do REATE. Valores inventados para o teste."""

import openpyxl

POCO = "1-SIAPP-1-RN"
_BASE = ["Nome do Poco", "Nome ANP", "Tipo de amostra", "Profundidade da \nAmostra (m)", "Fluido deslocante", "Fluido deslocado"]
CAB_KR = _BASE + ["Kg (abs)", "Porosidade (%)", "Saturação da água (%)", "Permeabilidade do óleo (%)", "Permeabilidade da água (%)", "Fluxo Fracionário"]
CAB_KR2 = ["Nome ANP", "Tipo de Amostra", "Topo(m)", "Fluido Deslocante", "Fluido Deslocado", "Kabs(mD)", "Porosidade", "Sat.flui.deslocante",
           "Perm. flui.Deslocado", "Perm flui.Deslocante", "Fluxo Frac"]
CAB_PC = _BASE + ["Permeabilidade absoluta (%)", "Porosidade (%)", "Pressão (psid)", "Saturação (%)", "Metodo", "Curva"]
CAB_EL = _BASE + ["Porosidade (%)", "Permeabilidade absoluta (%)", "Coeficiente litológico", "Coeficiente de cimentação", "Expoente de Saturação",
                  "Saturação Água (%)"]
RAZAO = 0.1             # μ da água ÷ μ do óleo


def curva_kr(n=8, s0=25.0, s1=75.0):
    """(Sw, kro, krw, fluxo) de Corey, com o fluxo fracionário que combina com a razão de viscosidades."""
    saida = []
    for i in range(n):
        x = i / (n - 1)
        kro, krw = 90 * (1 - x) ** 2, 20 * x ** 2
        fluxo = 100 / (1 + (kro / krw) * RAZAO) if krw else 0.0
        saida.append((round(s0 + x * (s1 - s0), 2), round(kro, 3), round(krw, 3), round(fluxo, 2)))
    return saida


def _gravar(caminho, *folhas):
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    for k, linhas in enumerate(folhas):
        ws = wb.create_sheet(f"Plan{k + 1}")
        for ln in linhas:
            ws.append(ln)
    wb.save(caminho)
    return caminho


def kr(caminho, curva=None, prof=1000.5, embaralhar=False, extra=()):
    c = list(curva or curva_kr())
    if embaralhar:
        c = c[::2] + c[1::2]
    linhas = [CAB_KR] + [["1-X", POCO, "Amostra Plug", prof, "água", "óleo", 150.0, 20.0, *p] for p in [*c, *extra]]
    return _gravar(caminho, linhas)


def kr_outro_modelo(caminho, curva=None, prof="1000,5"):
    def t(v):
        return str(v).replace(".", ",")
    return _gravar(caminho, [CAB_KR2] + [[POCO, "Amostra Plug", prof, "Água", "Óleo", "150", "20", t(s), t(o), t(a), t(f)]
                                         for s, o, a, f in curva or curva_kr()])


PC_AGUA = [(0.0, 100.0), (1.0, 95.0), (2.0, 70.0), (4.0, 50.0), (8.0, 38.0), (16.0, 30.0), (32.0, 26.0)]
PC_HG = [(1.0, 0.0), (10.0, 0.5), (100.0, 30.0), (1000.0, 70.0), (10000.0, 95.0)]


def pc(caminho, *amostras):
    """`amostras`: (prof, entra, sai, método, pontos)."""
    linhas = [CAB_PC]
    for prof, entra, sai, metodo, pontos in amostras or [(1000.5, "óleo", "água", "Membrana", PC_AGUA), (1002.0, "Mercúrio", "Gás", "Mercúrio", PC_HG)]:
        linhas += [["1-X", POCO, "Amostra Plug", prof, entra, sai, 150.0, 20.0, p, s, metodo, "Injeção"] for p, s in pontos]
    return _gravar(caminho, linhas)


def eletrica(caminho, amostras=((1000.5, 20.0, 1.0, 1.9, 2.1), (1002.0, 18.0, 1.0, 2.0, 1.8), (1004.0, 15.0, 1.0, 1.8, 1.9)), poco=POCO, fluido="água"):
    linhas = [CAB_EL]
    for prof, phi, a, m, n in amostras:
        linhas += [["1-X", poco, "Amostra Plug", prof, fluido, "água", phi, 100.0, a, m, n, s] for s in (100.0, 60.0, 30.0)]
    return _gravar(caminho, linhas)


def core_lab(caminho, poco=POCO):
    basicas = [[None], ["BASIC PROPERTIES"], ["Site", "Sample", "Depth,"], ["Name", "Number", "feet"], [None], [poco, "1-1H", 1500.0]]
    relk = [[None, "UNSTEADY STATE GAS-BRINE RELATIVE PERMEABILITY"], [None], ["Sample Number:", None, "1-1H"], ["Sample Depth, feet:", None, 1500.0],
            ["Permeability to Air, md:", None, 12.0], ["Porosity, fraction:", None, 0.18], [None],
            ["Gas Saturation,", "Brine Saturation,", "Permeability to Brine,"], ["fraction", "fraction", "fraction*"],
            [0, 1, 1], [0.2, 0.8, 0.5], [0.4, 0.6, 0.2], [0.6, 0.4, 0.05]]
    cap = [["GAS-BRINE CAPILLARY PRESSURE CURVE"], ["Sample Number:", None, None, "1-1H"], ["Sample Depth, ft:", None, None, 1500.0],
           ["Porosity, fraction:", None, None, 0.18], ["RPM", "psi", "mL", "frac.", "frac.", "psi", "frac."],
           [0, 0, 0, 1, 1, 0, 1], [500, 2, 1, .8, .8, 1.5, 0.7], [900, 5, 2, .5, .5, 4.5, 0.4]]
    return _gravar(caminho, basicas, relk, cap)


def mercurio(caminho, poco=POCO):
    folha = [[None], ["MERCURY INJECTION DATA SUMMARY"], ["Company:", "X", None, None, "Sample:", None, "3m"],
             ["Well:", poco, None, None, "Depth, meters:", None, "1803.80"], [None, None, None, None, "Klinkenberg Permeability, md:", None, None, "N/A", "0.002"],
             [None] * 13 + ["A-Hg", 2021.5, "-"], [None, None, None, None, "Porosity, fraction:", None, None, 0.0626], ["Injection", "Mercury"], ["psia", "fraction"],
             [1.0, 0.0], [1000.0, 0.0], [3000.0, 0.3], [50000.0, 0.9], [None, None], [7.0, 7.0]]
    return _gravar(caminho, [["Advanced Core Study"]], folha)
