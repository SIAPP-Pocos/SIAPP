"""Memoriais de cálculo: a conta de cada tela aberta, com os valores usados, as unidades e as fontes.

Um memorial tem os dados de entrada (cada um com o selo de `motor/origem.py` e a fonte) e os passos (fórmula, a mesma fórmula
com os números e o resultado). Serve à avaliação de formação, à tabela de vários poços, à volumetria, à validação cruzada, à
seção, à produção, ao gradiente de pressão, à sísmica de poço, ao sismograma sintético, à temperatura, à rocha geradora, ao CO₂ e hidrogênio e ao PVT. A viabilidade tem a sua própria memória, mais longa e
com fórmulas editáveis (`motor/economia.py`).

O memorial **mostra** a conta; quem calcula continua sendo o módulo de cada assunto. Por isso cada função recebe o resultado
já calculado (ou refaz a conta com a mesma função) e só escreve a substituição quando ela bate com esse resultado.
"""

from __future__ import annotations

import html
import math

import numpy as np

from . import __version__
from . import avaliacao as mav
from . import origem as mor
from . import perfis as mpf
from . import pressoes as mpr
from . import pvt as mpvt
from .banco import agora
from .economia import _CSS, fmt
from .origem import APROXIMADO, CALCULADO, CONSTANTE, INFORMADO, MEDIDO

MAX_LINHAS_TABELA = 400


class ErroMemorial(ValueError):
    pass


class Memorial:
    """Monta o memorial na ordem em que se lê."""

    def __init__(self, titulo: str, assunto: str, avisos: list[str] | None = None):
        self.d = {"titulo": titulo, "assunto": assunto, "quando": agora(), "versao_siapp": __version__, "avisos": list(avisos or []),
                  "entradas": [], "secoes": [], "notas": []}

    def entrada(self, nome: str, valor, unidade: str, origem: str, fonte: str, simbolo: str = "", com_aproximacao: bool = False,
                grupo: str = "") -> None:
        if valor is None:
            return
        self.d["entradas"].append({"nome": nome, "simbolo": simbolo, "valor": _texto(valor), "unidade": unidade, "origem": origem,
                                   "com_aproximacao": com_aproximacao, "fonte": fonte, "grupo": grupo})

    def secao(self, titulo: str, texto: str = "") -> None:
        self.d["secoes"].append({"titulo": titulo, "texto": texto, "passos": []})

    def passo(self, titulo: str, formula: str = "", conta: str = "", resultado: str = "", texto: str = "", origem: str = CALCULADO,
              com_aproximacao: bool = False, tabela: dict | None = None) -> None:
        """`formula` com símbolos, `conta` com os números no lugar deles. `tabela`: {cabecalho, linhas} de textos."""
        if not self.d["secoes"]:
            self.secao("Passo a passo")
        self.d["secoes"][-1]["passos"].append(
            {"titulo": titulo, "texto": texto, "formula": formula, "conta": conta, "resultado": resultado, "origem": origem,
             "com_aproximacao": com_aproximacao, "tabela": tabela})

    def nota(self, texto: str) -> None:
        self.d["notas"].append(texto)


def _texto(v) -> str:
    return fmt(v) if isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool) else str(v)


def n(v, casas: int = 2) -> str:
    """Número com casas fixas e vírgula ("—" sem valor)."""
    if v is None or (isinstance(v, float) and not math.isfinite(v)):
        return "—"
    return f"{v:,.{casas}f}".translate(str.maketrans(",.", ".,"))


def _tabela(cabecalho: list[str], linhas: list[list[str]]) -> dict:
    return {"cabecalho": cabecalho, "linhas": linhas[:MAX_LINHAS_TABELA], "fora": max(0, len(linhas) - MAX_LINHAS_TABELA)}


def _mes(p: str | None) -> str:
    return f"{p[5:7]}/{p[:4]}" if p and len(p) >= 7 else (p or "—")


# ================================================================ avaliação de formação
_NOME_CURVA = {"GR": "Raios gama", "RHOB": "Densidade", "NPHI": "Porosidade nêutron", "DT": "Sônico", "RT": "Resistividade profunda",
               "CALI": "Cáliper", "BS": "Broca", "DRHO": "Correção da densidade"}
_PARAMETROS = (("gr_limpo", "GR limpo", "API"), ("gr_argila", "GR da argila", "API"), ("rho_matriz", "Densidade da matriz", "g/cm³"),
               ("rho_fluido", "Densidade do fluido", "g/cm³"), ("dt_matriz", "Δt da matriz", "µs/pé"),
               ("dt_fluido", "Δt do fluido", "µs/pé"), ("phi_argila", "φ da argila", "fração"), ("rw", "Rw", "ohm·m"),
               ("a", "a", ""), ("m", "m", ""), ("n", "n", ""), ("rsh", "Rsh", "ohm·m"), ("corte_vsh", "Corte de Vsh", "fração"),
               ("corte_phi", "Corte de φ", "fração"), ("corte_sw", "Corte de Sw", "fração"))
_P_VSH = {"gr_limpo", "gr_argila"}
_P_PHI = {"rho_matriz", "rho_fluido", "dt_matriz", "dt_fluido", "phi_argila"}
_P_SW = {"rw", "a", "m", "n", "rsh"}
_FORMULA_VSH = {"linear": "Vsh = IGR", "larionov_terciario": "Vsh = 0,083 · (2^(3,7·IGR) − 1)",
                "larionov_antigo": "Vsh = 0,33 · (2^(2·IGR) − 1)"}


def _usados(p: dict) -> set:
    """Os parâmetros que entram na conta com os métodos escolhidos."""
    s = {"gr_limpo", "gr_argila", "rw", "a", "m", "corte_vsh", "corte_phi", "corte_sw"}
    s |= {"dt_matriz", "dt_fluido"} if p["phi_metodo"] == "sonico" else {"rho_matriz", "rho_fluido"}
    if p.get("phi_argila"):
        s.add("phi_argila")
    return s | ({"rsh"} if p["sw_metodo"] == "simandoux" else {"n"})


def _origem_parametro(k: str, reg: dict) -> tuple[str, str]:
    auto = (reg.get("parametros_automaticos") or {}).get(k)
    if auto:
        return APROXIMADO, f"Estimado: {auto}"
    if k == "rw":
        quem = reg.get("rw_origem") or ("padrao" if reg["parametros"]["rw"] == mav.PADRAO["rw"] else "digitado")
        return {"padrao": (APROXIMADO, "Ponto de partida do SIAPP, não é dado deste poço"),
                "pickett": (CALCULADO, "Gráfico de Pickett, escolhido por você")}.get(quem, (INFORMADO, "Digitado por você"))
    if reg["parametros"][k] == mav.PADRAO.get(k):
        return APROXIMADO, "Valor típico do SIAPP, não alterado"
    return INFORMADO, "Digitado por você ou aceito da sugestão do laboratório" if k in ("a", "m", "n") else "Digitado por você"


def _leitura(reg: dict, curvas: dict, k: int, cache: str | None) -> dict | None:
    """As curvas do perfil na leitura `k` da grade da avaliação, nas unidades da conta (None se o perfil não está à mão)."""
    if not cache:
        return None
    papeis = [{**c, "papel": papel} for papel, c in reg["curvas_usadas"].items()]
    try:
        grade, colunas, _ = mpf.reamostrar(cache, reg["arquivo"].split("/")[-1], papeis, reg["passo_m"])
    except (mpf.ErroPerfil, OSError, KeyError, ValueError):
        return None
    if len(grade) != len(curvas["prof"]) or not np.allclose(grade, curvas["prof"], atol=1e-3):
        return None
    conv = {"RHOB": mav._densidade_gcc, "NPHI": mav._em_fracao, "DT": mav._dt_us_pe}
    out = {}
    for c, v in colunas:
        v = conv[c["papel"]](v, c.get("unidade", "")) if c["papel"] in conv else v
        out[c["papel"]] = float(v[k])
    return out


def _exemplo(m: Memorial, p: dict, x: dict, curvas: dict, k: int, tipicos: set) -> None:
    """As fórmulas com os números de uma leitura. Só entra se der o mesmo Vsh, φ e Sw gravados na avaliação.
    `tipicos`: os parâmetros que são valor típico ou estimado; cada passo só leva o aviso se usa algum deles."""
    a_vsh = bool(tipicos & _P_VSH)
    a_phi = bool(tipicos & _P_PHI) or (a_vsh and bool(p.get("phi_argila")))
    a_sw = a_phi or bool(tipicos & _P_SW) or (a_vsh and p["sw_metodo"] == "simandoux")
    vsh, phi, sw = (float(curvas[c][k]) for c in ("VSH", "PHI", "SW"))
    igr = min(1.0, max(0.0, (x["GR"] - p["gr_limpo"]) / (p["gr_argila"] - p["gr_limpo"])))
    v2 = float(mav.vsh_de_gr(np.array([x["GR"]]), p["gr_limpo"], p["gr_argila"], p["vsh_metodo"])[0])
    met = p["phi_metodo"]
    if met == "sonico":
        bruta = mav.phi_sonico(x["DT"], p["dt_matriz"], p["dt_fluido"])
        passos = [("φ = (Δt − Δtma) / (Δtf − Δtma)",
                   f"({n(x['DT'], 1)} − {fmt(p['dt_matriz'])}) / ({fmt(p['dt_fluido'])} − {fmt(p['dt_matriz'])})", bruta)]
    else:
        fd = mav.phi_densidade(x["RHOB"], p["rho_matriz"], p["rho_fluido"])
        passos = [("φD = (ρma − ρb) / (ρma − ρf)",
                   f"({fmt(p['rho_matriz'])} − {n(x['RHOB'], 3)}) / ({fmt(p['rho_matriz'])} − {fmt(p['rho_fluido'])})", fd)]
        bruta = fd
        if met == "densidade_neutrao":
            bruta = float(mav.phi_densidade_neutrao(fd, x["NPHI"]))
            if fd - x["NPHI"] > 5e-4:                       # iguais no arredondamento: as duas fórmulas dão o mesmo
                passos.append(("φ = √((φD² + φN²) / 2), porque φN < φD (efeito de gás)",
                               f"√(({n(fd, 3)}² + {n(x['NPHI'], 3)}²) / 2)", bruta))
            else:
                passos.append(("φ = (φD + φN) / 2", f"({n(fd, 3)} + {n(x['NPHI'], 3)}) / 2", bruta))
    if p.get("phi_argila"):
        efetiva = bruta - v2 * p["phi_argila"]
        passos.append(("φe = φ − Vsh · φ da argila", f"{n(bruta, 3)} − {n(v2, 3)} · {fmt(p['phi_argila'])}", efetiva))
        bruta = efetiva
    f2 = min(0.5, max(0.0, bruta))
    if p["sw_metodo"] == "simandoux":
        s2 = float(mav.sw_simandoux(f2, x["RT"], p["rw"], v2, p["rsh"], p["a"], p["m"]))
        fs = "Sw = a·Rw/(2φ^m) · [√((Vsh/Rsh)² + 4φ^m/(a·Rw·Rt)) − Vsh/Rsh]"
        cs = (f"{fmt(p['a'])}·{fmt(p['rw'])}/(2·{n(f2, 3)}^{fmt(p['m'])}) · [√(({n(v2, 3)}/{fmt(p['rsh'])})² + "
              f"4·{n(f2, 3)}^{fmt(p['m'])}/({fmt(p['a'])}·{fmt(p['rw'])}·{n(x['RT'])})) − {n(v2, 3)}/{fmt(p['rsh'])}]")
    else:
        s2 = float(mav.sw_archie(f2, x["RT"], p["rw"], p["a"], p["m"], p["n"]))
        fs = "Sw = (a·Rw / (φ^m · Rt))^(1/n)"
        cs = f"({fmt(p['a'])}·{fmt(p['rw'])} / ({n(f2, 3)}^{fmt(p['m'])} · {n(x['RT'])}))^(1/{fmt(p['n'])})"
    if max(abs(v2 - vsh), abs(f2 - phi), abs(s2 - sw)) > 1e-3 or not all(map(math.isfinite, (v2, f2, s2))):
        return
    m.secao(f"Exemplo: a leitura de {n(float(curvas['prof'][k]))} m",
            "A mesma conta se repete em todas as leituras dos intervalos. Esta é uma leitura de net pay com φ perto da média.")
    m.passo("Leituras do perfil", tabela=_tabela(["Curva", "Leitura"], [[_NOME_CURVA[c], fmt(round(v, 4))] for c, v in x.items()
                                                                        if c in ("GR", "RHOB", "NPHI", "DT", "RT") and math.isfinite(v)]),
            origem=MEDIDO)
    m.passo("Índice de raios gama", "IGR = (GR − GR limpo) / (GR argila − GR limpo)",
            f"({n(x['GR'], 1)} − {fmt(p['gr_limpo'])}) / ({fmt(p['gr_argila'])} − {fmt(p['gr_limpo'])})", f"IGR = {n(igr, 3)}",
            "Fica limitado entre 0 e 1.", com_aproximacao=a_vsh)
    m.passo(f"Argilosidade ({mav.NOMES_METODO[p['vsh_metodo']]})", _FORMULA_VSH[p["vsh_metodo"]],
            {"linear": n(igr, 3), "larionov_terciario": f"0,083 · (2^(3,7·{n(igr, 3)}) − 1)",
             "larionov_antigo": f"0,33 · (2^(2·{n(igr, 3)}) − 1)"}[p["vsh_metodo"]], f"Vsh = {n(v2, 3)}", com_aproximacao=a_vsh)
    for f, c, r in passos:
        m.passo(f"Porosidade ({mav.NOMES_METODO[met]})", f, c, f"{f.split(' = ')[0]} = {n(r, 3)}", com_aproximacao=a_phi)
    m.passo(f"Saturação de água ({mav.NOMES_METODO[p['sw_metodo']]})", fs, cs, f"Sw = {n(s2, 3)}", "Fica limitada entre 0 e 1.",
            com_aproximacao=a_sw)


def avaliacao(reg: dict, curvas: dict | None = None, cache: str | None = None) -> dict:
    """`reg`: o registro da avaliação; `curvas`: as curvas calculadas (npz); `cache`: a pasta do perfil lido, para o exemplo."""
    p, passo = reg["parametros"], reg["passo_m"]
    m = Memorial("Memorial de cálculo da avaliação de formação", f"Poço {reg.get('poco') or '—'}", reg.get("avisos"))
    for papel, c in reg["curvas_usadas"].items():
        m.entrada(_NOME_CURVA.get(papel, papel), c["mnemonico"], c.get("unidade", ""), MEDIDO, f"Perfil {reg['arquivo'].split('/')[-1]}",
                  grupo="Curvas do perfil")
    usados = _usados(p)
    tipicos = set()
    for k, nome, un in _PARAMETROS:
        if k not in usados:
            continue
        cat, fonte = _origem_parametro(k, reg)
        if cat == APROXIMADO:
            tipicos.add(k)
        m.entrada(nome, p[k], un, cat, fonte, grupo="Parâmetros")
    m.entrada("Passo entre leituras", passo, "m", CALCULADO if "passo" in (reg.get("parametros_automaticos") or {}) else INFORMADO,
              "Mediana da distância entre leituras do GR" if "passo" in (reg.get("parametros_automaticos") or {}) else "Digitado por você",
              grupo="Parâmetros")
    aprox = bool(tipicos)
    topos = {float(i["topo"]) for i in reg["intervalos"]}
    if curvas is not None:
        dentro = np.nan_to_num(curvas["PAY"], nan=0) > 0.5
        if dentro.any():
            idx = np.flatnonzero(dentro)
            k = int(idx[np.argmin(np.abs(curvas["PHI"][idx] - np.mean(curvas["PHI"][idx])))])
            x = _leitura(reg, curvas, k, cache)
            if x:
                _exemplo(m, p, x, curvas, k, tipicos)
    for i in reg["intervalos"]:
        nd, nr, npay = (round(i[k] / passo) for k in ("com_dados_m", "reservatorio_m", "net_pay_m"))
        m.secao(f"{i.get('nome') or 'Intervalo'}, {n(i['topo'])} a {n(i['base'])} m",
                f"{nd} leituras com todas as curvas: {nr} de reservatório e {npay} de net pay.")
        m.passo("Espessura bruta", "bruto = base − topo", f"{n(i['base'])} − {n(i['topo'])}", f"{n(i['bruto_m'])} m")
        m.passo("Reservatório", f"leituras com Vsh ≤ {fmt(p['corte_vsh'])} e φ ≥ {fmt(p['corte_phi'])}, vezes o passo",
                f"{nr} × {fmt(passo)}", f"{n(i['reservatorio_m'])} m", com_aproximacao=aprox)
        m.passo("Net pay", f"leituras de reservatório com Sw ≤ {fmt(p['corte_sw'])}, vezes o passo", f"{npay} × {fmt(passo)}",
                f"{n(i['net_pay_m'])} m", com_aproximacao=aprox)
        if i["ntg"] is not None:
            m.passo("N/G", "N/G = leituras de reservatório ÷ leituras com dados", f"{nr} ÷ {nd}", n(i["ntg"], 3), com_aproximacao=aprox)
        s = _somas(i, topos, curvas, npay, passo)
        if npay:
            m.passo("Porosidade média no net pay", "φ = Σ φ ÷ nº de leituras", f"{n(s['phi'], 3)} ÷ {npay}" if s else "",
                    n(i["phi_media_pay"], 4), com_aproximacao=aprox)
            m.passo("Saturação de água média no net pay", "Sw = Σ Sw ÷ nº de leituras", f"{n(s['sw'], 3)} ÷ {npay}" if s else "",
                    n(i["sw_media_pay"], 4), com_aproximacao=aprox)
        m.passo("Coluna de hidrocarboneto (HPV)", "HPV = Σ φ · (1 − Sw) × passo", f"{n(s['hc'], 3)} × {fmt(passo)}" if s else "",
                f"{n(i['hpv_m'], 3)} m", com_aproximacao=aprox)
        if i.get("vsh_medio") is not None:
            m.passo("Argilosidade média do intervalo", "Vsh = média das leituras com dados", "", n(i["vsh_medio"], 4),
                    "Todas as leituras com dados entram, não só as de net pay.", com_aproximacao=bool(tipicos & _P_VSH))
        qc = i.get("qc_arrombado_m", 0) + i.get("qc_drho_m", 0)
        if qc:
            m.passo("Metros com leitura suspeita", "arrombado + DRHO alto", f"{n(i['qc_arrombado_m'])} + {n(i['qc_drho_m'])}", f"{n(qc)} m",
                    f"{n(i.get('pay_com_qc_m'))} m do net pay estão nessas leituras. Elas não saem da conta.")
    m.nota("As leituras são postas numa grade com o passo indicado; cada uma representa um passo de espessura, em profundidade medida.")
    if (reg.get("rw_origem") or "") == "padrao":
        m.nota("O Rw é só o ponto de partida do SIAPP. Sw, net pay e HPV mudam com ele.")
    return m.d


def _somas(i: dict, topos: set, curvas: dict | None, npay: int, passo: float) -> dict | None:
    """Σφ, ΣSw e Σφ(1−Sw) nas leituras de net pay; None se as curvas não dão o resultado gravado (registro de versão antiga)."""
    if curvas is None or not npay:
        return None
    sel = mav.leituras_do_intervalo(curvas["prof"], i, topos) & (np.nan_to_num(curvas["PAY"], nan=0) > 0.5)
    phi, sw = curvas["PHI"][sel].astype(float), curvas["SW"][sel].astype(float)
    s = {"phi": float(phi.sum()), "sw": float(sw.sum()), "hc": float((phi * (1 - sw)).sum())}
    if sel.sum() != npay or abs(s["phi"] / npay - i["phi_media_pay"]) > 1e-3 or abs(s["hc"] * passo - i["hpv_m"]) > 1e-2:
        return None
    return s


# ================================================================ vários poços
def lote(reg: dict) -> dict:
    m = Memorial("Memorial de cálculo da avaliação de vários poços", f"{len({x['poco'] for x in reg['linhas']})} poços",
                 [f"Rw de partida do SIAPP, não medido, em: {', '.join(reg['rw_de_partida'])}."] if reg.get("rw_de_partida") else [])
    for x in reg["linhas"]:
        cat, fonte = {"padrao": (APROXIMADO, "Ponto de partida do SIAPP"), "pickett": (CALCULADO, "Gráfico de Pickett")}.get(
            x.get("rw_origem"), (INFORMADO, "Digitado por você"))
        nome = f"Rw, {x['poco']}"
        if not any(e["nome"] == nome for e in m.d["entradas"]):
            m.entrada(nome, x["rw"], "ohm·m", cat, fonte)
    for g in reg["medias"]:
        ls = [x for x in reg["linhas"] if x["formacao"] == g["formacao"]]
        com = [x for x in ls if x["net_pay_m"] and x["phi_media_pay"] is not None]
        m.secao(g["nome"], "Cada linha é um poço. O memorial do poço está na avaliação dele, em Perfis.")
        m.passo("Valores dos poços", com_aproximacao=True, tabela=_tabela(
            ["Poço", "Com dados (m)", "Reserv. (m)", "Net pay (m)", "φ", "Sw", "HPV (m)"],
            [[x["poco"], n(x["com_dados_m"]), n(x["reservatorio_m"]), n(x["net_pay_m"]), n(x["phi_media_pay"], 4), n(x["sw_media_pay"], 4),
              n(x["hpv_m"], 3)] for x in ls]))
        for nome, k, casas in (("Espessura bruta média", "bruto_m", 2), ("Reservatório médio", "reservatorio_m", 2),
                               ("Net pay médio", "net_pay_m", 2), ("HPV médio", "hpv_m", 3)):
            m.passo(nome, "soma dos poços ÷ nº de linhas", f"{n(sum(x[k] for x in ls), casas)} ÷ {len(ls)}", f"{n(g[k])} m", com_aproximacao=True)
        dados = sum(x["com_dados_m"] for x in ls)
        if g["ntg"] is not None:
            m.passo("N/G", "N/G = Σ reservatório ÷ Σ metros com dados", f"{n(sum(x['reservatorio_m'] for x in ls))} ÷ {n(dados)}",
                    n(g["ntg"], 4), com_aproximacao=True)
        h, ph = sum(x["net_pay_m"] for x in com), sum(x["net_pay_m"] * x["phi_media_pay"] for x in com)
        if h and ph:
            m.passo("Porosidade média", "φ = Σ (φ · net pay) ÷ Σ net pay", f"{n(ph, 3)} ÷ {n(h)}", n(g["phi_media_pay"], 4),
                    "O poço com mais net pay pesa mais.", com_aproximacao=True)
            swp = sum(x["net_pay_m"] * x["phi_media_pay"] * x["sw_media_pay"] for x in com)
            m.passo("Saturação de água média", "Sw = Σ (Sw · φ · net pay) ÷ Σ (φ · net pay)", f"{n(swp, 3)} ÷ {n(ph, 3)}",
                    n(g["sw_media_pay"], 4), "O peso é o volume poroso de cada poço.", com_aproximacao=True)
    return m.d


# ================================================================ volumetria do bloco
def volumetria(v: dict, nome: str = "") -> dict:
    m = Memorial("Memorial de cálculo da volumetria", nome or "Modelagem")
    co2 = v["co2"]
    m.entrada("Eficiência de armazenamento", co2["eficiencia"], "fração", INFORMADO, "Digitada por você", "E")
    m.entrada("Densidade do CO₂", co2["densidade"], "kg/m³", INFORMADO, "Digitada por você", "ρ")
    mi = lambda x: f"{n(x / 1e6, 3)} milhões de m³"   # noqa: E731
    for ln in v["linhas"]:
        for k, rot in (("ntg", "N/G"), ("phi", "φ"), ("sw", "Sw")):
            dig = ln["fonte"][k] == "informado"
            m.entrada(rot, ln[k], "fração", INFORMADO if dig else CALCULADO, "Digitado por você" if dig else
                      f"Média simples da {ln['fonte'][k]}", com_aproximacao=not dig, grupo=ln["nome"])
        m.entrada("Bo", ln["bo"], "m³/m³", INFORMADO, "Digitado por você", grupo=ln["nome"])
        m.secao(ln["nome"])
        ext = ln.get("fracao_extrapolada")
        m.passo("Volume de rocha", "rocha = Σ área da célula × espessura",
                f"{n(ln['area_km2'], 3)} km² × {n(ln['espessura_media_m'], 1)} m (espessura média)" if ln["espessura_media_m"] else "",
                mi(ln["grv_m3"]), "Somado célula a célula nas superfícies interpoladas."
                + (f" {n(100 * ext, 0)}% está fora do contorno dos poços (extrapolado)." if ext else ""), com_aproximacao=True)
        if ln["vp_m3"] is None:
            m.passo("Volume poroso", "poroso = rocha × N/G × φ", "", "não calculado", "Falta N/G ou φ: avalie um poço ou digite.")
            continue
        m.passo("Volume poroso", "poroso = rocha × N/G × φ", f"{n(ln['grv_m3'] / 1e6, 3)} × {fmt(ln['ntg'])} × {fmt(ln['phi'])}", mi(ln["vp_m3"]),
                com_aproximacao=True)
        if ln["hc_m3"] is not None:
            m.passo("Volume de hidrocarboneto", "HC = poroso × (1 − Sw)", f"{n(ln['vp_m3'] / 1e6, 3)} × (1 − {fmt(ln['sw'])})", mi(ln["hc_m3"]),
                    "Nas condições do reservatório.", com_aproximacao=True)
        if ln["voip_m3"] is not None:
            m.passo("Óleo in place", "óleo = HC ÷ Bo", f"{n(ln['hc_m3'] / 1e6, 3)} ÷ {fmt(ln['bo'])}", mi(ln["voip_m3"]),
                    "Nas condições de superfície.", com_aproximacao=True)
        if ln["co2_t"] is not None:
            m.passo("Capacidade teórica de CO₂", "CO₂ = poroso × E × ρ ÷ 1000",
                    f"{n(ln['vp_m3'], 0)} × {fmt(co2['eficiencia'])} × {fmt(co2['densidade'])} ÷ 1000", f"{n(ln['co2_t'] / 1e6, 3)} milhões de t",
                    com_aproximacao=True)
    for x in v["notas"]:
        m.nota(x)
    return m.d


# ================================================================ validação cruzada do bloco
def validacao(val: dict, nome: str = "") -> dict:
    m = Memorial("Memorial de cálculo da validação cruzada", nome or "Modelagem", val.get("avisos"))
    m.entrada("Topos comparados", val["n_comparacoes"], "", CALCULADO, f"{val['n_pocos']} poços do bloco")
    met = val.get("metodos") or {}
    if met.get("estrutura"):
        m.entrada("Interpolação da estrutura", met["estrutura"], "", INFORMADO, "Método do bloco")
    if met.get("espessura"):
        m.entrada("Interpolação das espessuras", met["espessura"], "", INFORMADO, "Método do bloco")
    m.secao("Como cada erro é obtido", "Um poço sai do bloco, o bloco é refeito sem ele e prevê os topos daquele poço.")
    m.passo("Erro de um topo", "erro = cota prevista − cota do poço", texto="Positivo: o bloco prevê o topo mais raso do que é.")
    for u in val["unidades"]:
        ls = [x for x in val["linhas"] if x["chave"] == u["chave"]]
        m.secao(u["nome"])
        m.passo("Previsto e observado", tabela=_tabela(
            ["Poço", "Cota do poço (m)", "Bloco fechado (m)", "Erro (m)", "Superfícies (m)", "Erro (m)", "Poço mais próximo (km)"],
            [[x["poco"], n(x["observado"], 1), n(x["fechado"], 1), n(x["erro_fechado"], 1), n(x["superficie"], 1), n(x["erro_superficie"], 1),
              n(x["dist_km"], 1)] for x in ls]))
        for rot, campo, r in (("bloco fechado", "erro_fechado", u["fechado"]), ("superfícies", "erro_superficie", u["superficie"])):
            if not r.get("n"):
                continue
            soma = sum(x[campo] for x in ls if x[campo] is not None)
            m.passo(f"Viés, {rot}", "viés = Σ erros ÷ nº de topos", f"{n(soma)} ÷ {r['n']}", f"{n(r['vies'])} m")
            m.passo(f"Tamanho do erro, {rot}", "percentis 50 e 68 dos erros sem o sinal", "",
                    f"metade até {n(r['mediana'])} m; 68% até {n(r['p68'])} m")
    m.nota("O erro inclui o do próprio dado: um topo escolhido de outro jeito no poço retirado também conta.")
    return m.d


# ================================================================ seção estratigráfica
def secao(reg: dict) -> dict:
    ordem = (reg.get("parametros") or {}).get("ordem", "linha")
    m = Memorial("Memorial de cálculo da seção", reg.get("nome") or "Correlação", reg.get("avisos"))
    for p in reg["pocos"]:
        if p.get("mesa") is not None:
            m.entrada("Mesa rotativa", p["mesa"], "m", MEDIDO, "AGP ou formulário do poço; na falta, cadastro da ANP ou topos com cota",
                      grupo=p["id"])
        m.entrada("Coordenadas", f"{n(p['lat'], 5)}; {n(p['lon'], 5)}", "graus", MEDIDO, "Cadastro da ANP ou AGP", grupo=p["id"])
    m.secao("Distância dos poços")
    m.passo("Posição de cada poço", {"lista": "soma das distâncias em linha reta, na ordem da lista"}.get(
        ordem, "distância da ponta até a projeção do poço na linha da seção"), tabela=_tabela(
            ["Poço", "Distância (km)", "Fora da linha (km)"], [[p["id"], n(p["x_km"]), n(p.get("dist_linha_km"))] for p in reg["pocos"]]))
    for p in reg["pocos"]:
        mesa = p.get("mesa")
        linhas, direta = [], 0
        for u in p["unidades"]:
            vem = "—"
            if mesa is not None:
                bate = abs(mesa - u["topo"] - u["cota_topo"]) <= 0.05
                direta += bate
                vem = f"{n(mesa, 2)} − {n(u['topo'], 2)}" if bate else "a cota já vem na fonte do topo"
            linhas.append([u["nome"], u.get("fonte") or "—", n(u["topo"]), n(u["base"]) + ("" if u.get("base_atingida") else " (não atingida)"), vem,
                           n(u["cota_topo"]), n(u["base"] - u["topo"]) if u["base"] is not None else "—"])
        m.secao(p["id"], "Poço desviado: a profundidade medida é maior que a vertical." if p.get("desviado") else "")
        m.passo("Cotas e espessuras", "cota = mesa rotativa − topo;  espessura = base − topo", tabela=_tabela(
            ["Unidade", "Fonte", "Topo (m)", "Base (m)", "Conta da cota", "Cota do topo (m)", "Espessura (m)"], linhas))
    m.nota("Topos e bases são interpretações do geólogo que os escolheu. A espessura é medida ao longo do poço.")
    return m.d


# ================================================================ produção
_VOLUMES = (("oleo_m3", "Óleo", "m³"), ("condensado_m3", "Condensado", "m³"), ("gas_assoc_mil_m3", "Gás associado", "mil m³"),
            ("gas_nassoc_mil_m3", "Gás não associado", "mil m³"), ("agua_m3", "Água", "m³"),
            ("inj_agua_rec_m3", "Água injetada, recuperação", "m³"), ("inj_agua_desc_m3", "Água injetada, descarte", "m³"),
            ("inj_gas_mil_m3", "Gás injetado", "mil m³"), ("inj_co2_mil_m3", "CO₂ injetado", "mil m³"), ("inj_vapor_t", "Vapor injetado", "t"))


def _producao(titulo: str, assunto: str, anos: list[dict], total: dict, de: str, ate: str, com_pocos: bool) -> dict:
    m = Memorial(titulo, assunto)
    fonte = "Dados abertos da ANP, produção por poço e por mês"
    m.entrada("Período", f"{_mes(de)} a {_mes(ate)}", "", MEDIDO, fonte)
    usadas = [(k, r, un) for k, r, un in _VOLUMES if total.get(k)]
    m.secao("Soma por ano", "Cada ano é a soma dos meses publicados. Mês sem registro não entra.")
    m.passo("Volumes de cada ano", tabela=_tabela(
        ["Ano"] + (["Poços"] if com_pocos else ["Meses"]) + [f"{r} ({un})" for _, r, un in usadas],
        [[a["ano"], str(a["pocos"] if com_pocos else a["meses"])] + [n(a.get(k), 1) for k, _, _ in usadas] for a in anos]))
    m.secao("Total do período")
    for k, r, un in usadas:
        vals = [a[k] for a in anos if a.get(k)]
        conta = " + ".join(n(x, 1) for x in vals) if len(vals) <= 8 else f"{n(vals[0], 1)} + {n(vals[1], 1)} + … + {n(vals[-1], 1)} ({len(vals)} anos)"
        m.passo(r, "total = Σ dos anos", conta, f"{n(total[k], 1)} {un}")
    a, b = total.get("gas_assoc_mil_m3"), total.get("gas_nassoc_mil_m3")
    if a and b:
        m.passo("Gás total", "gás = associado + não associado", f"{n(a, 1)} + {n(b, 1)}", f"{n(a + b, 1)} mil m³")
    m.nota("É a soma do que está baixado. Se o campo produziu antes do período, o acumulado desde o início é maior.")
    return m.d


def producao_campo(r: dict) -> dict:
    """`r`: producao.resumo."""
    p = r.get("poco")
    if not p:
        raise ErroMemorial(f"Nenhuma produção baixada do campo {r.get('campo') or ''}.")
    return _producao("Memorial de cálculo da produção do campo", f"Campo {r['campo']}", r["anos"], p, p["de"], p["ate"], True)


def producao_poco(pr: dict, poco: str) -> dict:
    """`pr`: producao.do_poco."""
    if pr.get("situacao") != "ok":
        raise ErroMemorial(f"Nenhuma produção baixada do poço {poco}.")
    anos: dict[str, dict] = {}
    for mes in pr["meses"]:
        a = anos.setdefault(mes["periodo"][:4], {"ano": mes["periodo"][:4], "meses": 0})
        a["meses"] += 1
        for k, _, _ in _VOLUMES:
            if mes.get(k) is not None:
                a[k] = a.get(k, 0) + mes[k]
    return _producao("Memorial de cálculo da produção do poço", f"Poço {poco}", list(anos.values()), pr["acumulado"], pr["de"], pr["ate"], False)


# ================================================================ gradiente de pressão
def gradiente(grupos: dict[str, list], poco: str = "") -> dict:
    """`grupos`: {"A": [[profundidade, pressão], …], "B": …}, em m e kgf/cm²."""
    m = Memorial("Memorial de cálculo do gradiente de pressão", f"Poço {poco}" if poco else "Pressões do poço")
    ajustes = {}
    for nome, pts in grupos.items():
        if not pts:
            continue
        g = ajustes[nome] = mpr.gradiente([(float(z), float(p)) for z, p in pts])
        z, p = (np.array([float(x[k]) for x in pts]) for k in (0, 1))
        zm, pm = float(z.mean()), float(p.mean())
        szp, szz = float(((z - zm) * (p - pm)).sum()), float(((z - zm) ** 2).sum())
        m.secao(f"Grupo {nome}", f"{len(pts)} pontos marcados por você.")
        m.passo("Pontos", origem=MEDIDO, texto="Como aparecem na ficha do poço. No teste a cabo, a pressão é a mediana do patamar; "
                "no TFR, a que o intérprete extrapolou.", tabela=_tabela(
            ["Profundidade (m)", "Pressão (kgf/cm²)"], [[n(a), n(b)] for a, b in zip(z, p)]))
        m.passo("Inclinação da reta", "b = Σ (z − z̄)(p − p̄) ÷ Σ (z − z̄)²", f"{n(szp, 3)} ÷ {n(szz, 3)}",
                f"b = {n(g['gradiente_kgf_cm2_m'], 5)} kgf/cm² por metro", f"Médias: z̄ = {n(zm)} m e p̄ = {n(pm)} kgf/cm².")
        m.passo("Pressão na profundidade zero", "c = p̄ − b · z̄", f"{n(pm, 3)} − {n(g['gradiente_kgf_cm2_m'], 5)} · {n(zm)}",
                f"c = {n(g['intercepto_kgf_cm2'], 2)} kgf/cm²")
        m.passo("Densidade equivalente", "densidade = b × 10", f"{n(g['gradiente_kgf_cm2_m'], 5)} × 10", f"{n(g['densidade_g_cm3'], 3)} g/cm³",
                f"Uma coluna de 1 g/cm³ pesa 0,1 kgf/cm² por metro. Compatível com {g['fluido_compativel']}: gás até 0,4; óleo até 0,95; "
                "água até 1,25.")
        m.passo("Qualidade do ajuste", "R² e maior distância de um ponto à reta", "",
                f"R² = {n(g['r2'], 4)}; maior distância {n(g['residuo_max_kgf_cm2'], 3)} kgf/cm²")
    if not ajustes:
        raise ErroMemorial("Marque os pontos de cada grupo antes de abrir o memorial.")
    m.entrada("psi por kgf/cm²", mpr.KGF_PSI, "", CONSTANTE, "Conversão de unidades")
    if "A" in ajustes and "B" in ajustes:
        a, b = ajustes["A"], ajustes["B"]
        z = mpr.contato(a, b)
        if z is not None:
            m.secao("Contato entre os fluidos")
            m.passo("Cruzamento das retas", "z = (c_B − c_A) ÷ (b_A − b_B)",
                    f"({n(b['intercepto_kgf_cm2'], 3)} − {n(a['intercepto_kgf_cm2'], 3)}) ÷ ({n(a['gradiente_kgf_cm2_m'], 5)} − "
                    f"{n(b['gradiente_kgf_cm2_m'], 5)})", f"{n(z, 1)} m", "Só vale se os dois grupos estão no mesmo reservatório.")
    m.nota("A profundidade é a medida ao longo do poço. Em poço inclinado, o gradiente e a densidade saem menores que os reais.")
    return m.d


# ================================================================ sísmica de poço
def checkshot(ck: dict, poco: str) -> dict:
    niveis, ref = ck["niveis"], ck.get("referencia") or {}
    m = Memorial("Memorial de cálculo da sísmica de poço", f"Poço {poco}")
    fonte = "Cabeçalho do SEG-Y"
    for nome, k in (("Mesa rotativa", "elev_mesa_m"), ("Datum sísmico", "datum_sismico_m"), ("Profundidade da fonte", "prof_fonte_m"),
                    ("Afastamento da fonte", "afastamento_m")):
        m.entrada(nome, ref.get(k), "m", MEDIDO, fonte)
    x = niveis[len(niveis) // 2]
    ant = niveis[len(niveis) // 2 - 1] if len(niveis) > 1 else None
    m.secao(f"Exemplo: o nível de {n(x['md'], 1)} m", "A mesma conta se repete em todos os níveis.")
    mesa, datum = ref.get("elev_mesa_m"), ref.get("datum_sismico_m")
    bate = x.get("tvd") is not None and mesa is not None and datum is not None and abs(x["tvd"] - (mesa - datum) - x["tvdsd"]) < 0.05
    m.passo("Profundidade abaixo do datum", "TVD do datum = TVD − (mesa − datum)", f"{n(x['tvd'])} − ({n(mesa)} − {n(datum)})" if bate else "",
            f"{n(x['tvdsd'])} m")
    if x.get("tv_s") is not None:
        m.passo("Tempo vertical do raio", "Tv = Tt · dz ÷ √(dz² + afastamento²)", "", f"Tv = {n(x['tv_s'], 5)} s",
                f"Chegada lida: {n(x.get('tpick_s'), 5)} s; afastamento {n(x.get('sgo_m'))} m. dz é a vertical da fonte ao receptor.")
    if x.get("tv_s") is not None and x.get("ts_s") is not None:
        m.passo("Tempo vertical desde o datum", "tempo vertical = Tv + correção da fonte ao datum", f"{n(x['tv_s'], 5)} + {n(x['ts_s'], 5)}",
                f"{n(x['tcorr_s'], 5)} s")
    m.passo("Tempo de ida e volta", "TWT = 2 × tempo vertical × 1000", f"2 × {n(x['tcorr_s'], 5)} × 1000", f"{n(x['twt_ms'], 1)} ms")
    if x.get("vmed_m_s"):
        m.passo("Velocidade média", "Vméd = TVD do datum ÷ tempo vertical", f"{n(x['tvdsd'])} ÷ {n(x['tcorr_s'], 5)}", f"{n(x['vmed_m_s'], 0)} m/s")
    if ant and x.get("vint_m_s") is not None:
        m.passo("Velocidade intervalar", "Vint = Δ TVD ÷ Δ tempo vertical", f"({n(x['tvdsd'])} − {n(ant['tvdsd'])}) ÷ "
                f"({n(x['tcorr_s'], 5)} − {n(ant['tcorr_s'], 5)})", f"{n(x['vint_m_s'], 0)} m/s")
    m.secao("Todos os níveis")
    m.passo("Tempo × profundidade", tabela=_tabela(
        ["MD (m)", "TVD do datum (m)", "Tempo vertical (s)", "TWT (ms)", "Vméd (m/s)", "Vint (m/s)"],
        [[n(y["md"], 1), n(y["tvdsd"], 1), n(y["tcorr_s"], 4), n(y["twt_ms"], 1), n(y["vmed_m_s"], 0), n(y.get("vint_m_s"), 0)] for y in niveis]))
    m.nota("O raio é tratado como uma reta entre a fonte e o receptor.")
    return m.d


# ================================================================ sismograma sintético
def sintetico(r: dict, poco: str) -> dict:
    m = Memorial("Memorial de cálculo do sismograma sintético", f"Poço {poco}", r["avisos"])
    for nome, k in (("Sônico (Δt)", "DT"), ("Densidade", "RHOB")):
        c = r["curvas"][k]
        if c:
            m.entrada(nome, c["mnemonico"], c["unidade"], MEDIDO, f"{c['arquivo']}, quadro {c['quadro']}")
        else:
            m.entrada(nome, "ρ = 0,23 · V^0,25", "g/cm³, V em pé/s", APROXIMADO, "Correlação de Gardner, Gardner e Gregory (1974)")
    m.entrada("Trecho", f"{n(r['topo_m'], 1)} a {n(r['base_m'], 1)}", "m", CALCULADO, "Parte com as duas curvas, no trecho pedido")
    m.entrada("Frequência de pico", r["frequencia"], "Hz", INFORMADO, "Escolhida na tela", "f")
    m.entrada("Polaridade", r["polaridade"], "", INFORMADO, "Normal: aumento de impedância dá pico (positivo)")
    m.entrada("Profundidade vertical", {"direcional": "arquivo direcional do poço", "checkshot": "tabela da sísmica de poço",
                                        "medida": "a própria profundidade medida"}[r["origem_tvd"]], "",
              APROXIMADO if r["origem_tvd"] == "medida" else CALCULADO, "O que havia no projeto")
    m.secao("Do perfil ao tempo")
    m.passo("Velocidade", "V = 304.800 ÷ Δt", texto="Δt em µs/pé, V em m/s.")
    m.passo("Impedância", "Z = ρ · V", texto="ρ em g/cm³.", com_aproximacao=r["gardner"])
    m.passo("Tempo de ida e volta", "TWT = Σ 2.000 · Δz ÷ V", texto="Δz é vertical, de meio em meio pé.")
    a = r["amarracao"]
    if a:
        m.passo("Amarração à sísmica de poço", "" if a["metodo"] == "so_checkshot" else "TWT corrigido = TWT do sônico + diferença",
                resultado=f"{a['niveis']} nível(is) dentro do perfil",
                texto="O tempo segue os níveis da sísmica de poço, em linha reta entre eles." if a["metodo"] == "so_checkshot" else
                f"A diferença é medida nos níveis e repartida em linha reta entre eles. Ela muda até {n(a['correcao_ms'], 1)} ms ao longo do poço.")
    m.secao("Do tempo ao sismograma")
    m.passo("Coeficiente de reflexão", "R = (Z₂ − Z₁) ÷ (Z₂ + Z₁)", texto="Entre dois intervalos seguidos de 1 ms. Z é a média geométrica do intervalo.")
    m.passo("Ondícula de Ricker", "w(t) = (1 − 2π²f²t²) · e^(−π²f²t²)", texto="Fase zero, com 1 no centro.")
    m.passo("Sismograma", "s(t) = R(t) ∗ w(t)", texto="∗ é a convolução: cada reflexão recebe uma ondícula e todas se somam.")
    m.passo("Espessura mínima", "λ ÷ 4 = V ÷ (4 · f)", f"{n(r['v_media'], 0)} ÷ (4 · {n(r['frequencia'], 1)})", f"{n(r['resolucao_m'], 1)} m",
            "Com a velocidade média do trecho. Camada mais fina que isso não separa topo de base.")
    com = [t for t in r["topos"] if t["r"] is not None]
    if com:
        t = max(com, key=lambda x: abs(x["r"]))
        m.secao("Topos", "Z acima e abaixo são as médias nos 10 m de cada lado. O reflexo é o pico ou vale mais forte a até um quarto de período.")
        m.passo(f"Exemplo: {t['nome']}", "R = (Z₂ − Z₁) ÷ (Z₂ + Z₁)", f"({n(t['z_abaixo'], 0)} − {n(t['z_acima'], 0)}) ÷ ({n(t['z_abaixo'], 0)} + "
                f"{n(t['z_acima'], 0)})", n(t["r"], 4), com_aproximacao=r["gardner"])
        m.passo("Todos os topos", tabela=_tabela(
            ["Topo", "MD (m)", "TWT (ms)", "Z acima", "Z abaixo", "R", "Reflexo"],
            [[x["nome"], n(x["md"], 1), n(x["twt"], 1), n(x["z_acima"], 0), n(x["z_abaixo"], 0), n(x["r"], 4),
              f"{x['reflexo']}, {x['forca']}" if x.get("reflexo") else "—"] for x in r["topos"]]))
    m.nota("O sismograma não tem múltiplas, absorção, ruído nem efeito de afastamento. É um modelo feito do perfil, não uma sísmica medida.")
    m.nota("Trecho de poço arrombado e salto de ciclo do sônico criam reflexos que não existem. Confira o cáliper.")
    return m.d


# ================================================================ o sismograma contra a linha sísmica
def amarracao(r: dict, linha: str, ajuste_ms: float, comparar: dict, valor: float | None) -> dict:
    """`r`: {poco, sismograma, fonte, tabela}; `comparar`: {de, ate, tracos}; `valor`: a semelhança com o ajuste."""
    from .tempo import SENTIDOS
    s, f, t = r["sismograma"], r["fonte"], r["tabela"]
    d = sintetico(s, r["poco"])
    m = Memorial("Memorial de cálculo do ajuste com a linha sísmica", f"Poço {r['poco']}, linha {linha}", d["avisos"])
    m.d["entradas"] = d["entradas"]
    proprio = f["de"] == r["poco"]
    m.entrada("Tabela de tempo", f"{len(t['niveis'])} de {t['total']} níveis", "", MEDIDO if proprio else APROXIMADO,
              ("Do próprio poço" if proprio else f"Emprestada do {f['de']}, a {n(f['km'], 1)} km") +
              (", tabela do AGP" if t["fonte"] == "agp" else ", sísmica de poço em SEG-Y"))
    if t["fonte"] == "agp":
        m.entrada("O tempo do AGP é", SENTIDOS[t["sentido"]], "", INFORMADO if t["escolhido"] else CALCULADO,
                  "Escolhido na tela" if t["escolhido"] else f"Pela velocidade média até o fundo: {n(t['velocidade_ida'], 0)} m/s, contando como só ida")
    m.entrada("Ajuste do tempo", n(ajuste_ms, 0), "ms", INFORMADO, "Escolhido na tela; vale para todos os poços da linha")
    m.d["secoes"] = d["secoes"]
    m.secao("Do sismograma à linha")
    m.passo("Tempo na linha", "t(linha) = t(poço) + ajuste")
    m.passo("Semelhança", "r = Σ(s − s̄)(t − t̄) ÷ √(Σ(s − s̄)² · Σ(t − t̄)²)", resultado="—" if valor is None else n(valor, 2),
            texto=f"s é o sismograma e t, a média dos traços {comparar['tracos'][0]} a {comparar['tracos'][1]} da linha. Compara de "
                  f"{n(comparar['de'], 0)} a {n(comparar['ate'], 0)} ms do sismograma, de 1 em 1 ms.", com_aproximacao=True)
    m.d["notas"] = d["notas"]
    m.nota("Reflexos se repetem: mais de um ajuste pode dar semelhança parecida. O ajuste é uma decisão de quem interpreta.")
    return m.d

# ================================================================ temperatura
def temperatura(r: dict, poco: str = "") -> dict:
    """A conta de um poço (o pedido ou o mais fundo) e a tabela por bacia."""
    if not r["pocos"]:
        raise ErroMemorial("Não há poço com temperatura para mostrar.")
    w = next((x for x in r["pocos"] if x["poco"] == poco), None)
    if poco and w is None:
        raise ErroMemorial("Este poço não está no mapa de temperatura.")
    w = w or max(r["pocos"], key=lambda x: x["fundo"]["z"])
    p, un = w["fundo"], "°C/km" if r["modo"] == "gradiente" else "°C"
    m = Memorial("Memorial de cálculo da temperatura", f"Poço {poco}" if poco else f"{len(r['pocos'])} poço(s)")
    m.entrada("Temperatura do terreno", r["superficie"], "°C", INFORMADO, "Escolhida na tela; 25 °C é o valor de partida do SIAPP, não uma medida", "Ts")
    m.entrada("Profundidade mínima", r["prof_minima"], "m", INFORMADO, "Leitura mais rasa que isso não entra")
    m.entrada("Temperatura no fundo", n(p["f"], 1), "°F", mor.INTERPRETADO, f"AGP do {w['poco']}, corrida {p['corrida'] or '?'}: {p['metodo'] or 'sem método'}")
    m.entrada("Profundidade medida", p["md"], "m", MEDIDO, "AGP, mesma linha")
    m.secao(f"Poço {w['poco']}")
    m.passo("Temperatura em °C", "T = (°F − 32) · 5 ÷ 9", f"({n(p['f'], 1)} − 32) · 5 ÷ 9", f"{n(p['t'], 1)} °C")
    m.passo("Profundidade vertical", resultado=f"{n(p['z'], 1)} m", com_aproximacao=not w["vertical"],
            texto="Pelo arquivo direcional do poço." if w["vertical"] else "Sem arquivo direcional, vale a profundidade medida.")
    m.passo("Gradiente", "G = (T − Ts) ÷ z · 1000", f"({n(p['t'], 1)} − {n(r['superficie'], 1)}) ÷ {n(p['z'], 1)} · 1000",
            f"{n(w['gradiente'], 1)} °C/km", com_aproximacao=True)
    if r["modo"] == "temperatura":
        m.passo(f"Temperatura a {n(r['profundidade'], 0)} m", resultado=f"{n(w['valor'], 1)} °C", com_aproximacao=True,
                texto="Em linha reta entre o terreno e as leituras do poço. Abaixo da leitura mais funda não há valor.")
    m.secao("Por bacia", "A reta é a de mínimos quadrados de temperatura por profundidade, com todas as leituras usadas da bacia. Ela não usa a "
            f"temperatura do terreno informada. Pede 10 poços ou mais e 1.000 m entre a leitura mais rasa e a mais funda.")
    m.passo("Resumo", tabela=_tabela(["Bacia", "Poços", f"Mediana ({un})", "25%", "75%", "Terreno pela reta (°C)", "Gradiente da reta (°C/km)"],
            [[b["bacia"], n(b["n"], 0), n(b["mediana"], 1), n(b["p25"], 1), n(b["p75"], 1), n((b["reta"] or {}).get("superficie"), 1),
              n((b["reta"] or {}).get("gradiente"), 1)] for b in r["bacias"]]))
    m.nota("O gradiente escrito no AGP não é usado: ele é a temperatura dividida pela profundidade, como se o terreno estivesse a 0 °F (−18 °C).")
    m.nota("Temperatura marcada como dado não revisto costuma ser menor que a da rocha, porque a lama esfria o poço.")
    return m.d


# ================================================================ rocha geradora
def rocha_geradora(d: dict, bacia: str) -> dict:
    """A conta de uma formação: `d` é o motor.rocha_geradora.detalhe."""
    c = d["cortes"]
    m = Memorial("Memorial de cálculo da rocha geradora", f"{d['nome']}, {bacia}")
    onde = "Escolhido na tela Rocha geradora"
    m.entrada("Limite de COT", c["cot"], "%", INFORMADO, onde)
    m.entrada("Limite de Tmax", c["tmax"], "°C", INFORMADO, onde)
    m.entrada("S2 mínimo para usar o Tmax", c["s2"], "mg HC/g rocha", INFORMADO, onde)
    m.entrada("Amostras", {"": "calha e testemunho", "calha": "só calha", "testemunho": "só testemunho"}[c["tipo"]], "", INFORMADO, onde)
    m.entrada("COT, S2, Tmax e IH", d["n"], "amostras", MEDIDO, "Planilhas de geoquímica da bacia (ANP, REATE)")
    m.entrada("Formação de cada amostra", d["pocos"], "poços", mor.INTERPRETADO, "Topos do poço (AGP, transcrito, RFP ou calha)")
    m.secao("Riqueza (COT)")
    m.passo("COT típico (mediana) e faixa", resultado=f"{n(d['cot'])}% (80% das amostras entre {n(d['cot_p10'])}% e {n(d['rico'])}%)",
            texto=f"{n(d['n_cot'], 0)} amostras em ordem: o valor do meio, o que separa as 10% mais pobres e o que separa as 10% mais ricas.")
    if d["n_cot"]:
        k = round(d["cot_acima"] * d["n_cot"] / 100)
        m.passo("Amostras ricas", "100 × nº com COT ≥ limite ÷ nº com COT", f"100 × {n(k, 0)} ÷ {n(d['n_cot'], 0)}", f"{n(d['cot_acima'], 0)}%")
    m.secao("Tipo de matéria orgânica (IH)")
    m.passo("IH típico (mediana)", resultado=f"{n(d['ih'], 0)} mg HC/g COT", texto=f"{n(d['n_ih'], 0)} amostras. IH acima de 1.200 fica fora: é impossível.")
    m.secao("Aquecimento (Tmax)")
    if d["n_tm"]:
        m.passo("Amostras que já esquentaram", "100 × nº com Tmax ≥ limite ÷ nº com Tmax e S2 ≥ mínimo", f"100 × {n(d['n_tm_acima'], 0)} ÷ {n(d['n_tm'], 0)}",
                f"{n(d['tm'], 0)}%")
    for nome, k in (("Profundidade das amostras que já esquentaram", "prof_acima"), ("Profundidade das que ainda não esquentaram", "prof_abaixo")):
        if d[k]:
            m.passo(nome, resultado=f"metade antes de {n(d[k][1], 0)} m", texto=f"80% delas entre {n(d[k][0], 0)} e {n(d[k][2], 0)} m.")
    m.nota("Calha é fragmento que sobe com a lama: mistura rochas de várias profundidades e costuma baixar o COT.")
    m.nota("Passar do limite não prova geração. O limite certo muda com o tipo de matéria orgânica, e a conclusão é sua.")
    return m.d


# ================================================================ CO₂ e hidrogênio
def armazenamento(f: dict, bacia: str, lims: dict) -> dict:
    """A conta de uma formação: `f` é o motor.armazenamento.formacao."""
    from . import armazenamento as mar
    med = f["medidas"]
    m = Memorial("Memorial de cálculo de CO₂ e hidrogênio", f"{f['nome']}, {bacia}")
    for k, (nome, un, casas) in mar.MEDIDAS.items():
        x = med[k]
        if x and k != "gp":
            m.entrada(nome, n(x["v"], casas), un, x["origem"], x["fonte"] + (f" {n(x['n'], 0)} medida(s) em {n(x['pocos'], 0)} poço(s)." if x["n"] else ""),
                      com_aproximacao=k in ("p", "t"))
    m.secao("Como o CO₂ e o hidrogênio ficam no reservatório", "Na pressão e na temperatura do topo da formação.")
    if f["estado"]:
        m.passo("Estado do CO₂", resultado=mar.NOME_ESTADO[f["estado"]], texto="O ponto crítico do CO₂ é 73,8 bar e 31 °C.", com_aproximacao=True)
        for k, nome in (("co2", "CO₂"), ("h2", "hidrogênio")):
            m.passo(f"Densidade do {nome}", "ρ(P, T), Peng-Robinson com a correção de Peneloux", f"P = {n(med['p']['v'], 0)} bar, T = {n(med['t']['v'], 0)} °C",
                    f"{n(f['densidade'][k], 1)} kg/m³", com_aproximacao=True)
        m.passo("Energia do hidrogênio por volume de poro", "ρ × 33,33 kWh/kg", f"{n(f['densidade']['h2'], 1)} × 33,33", f"{n(f['energia_h2'], 0)} kWh/m³",
                com_aproximacao=True)
    else:
        m.passo("Sem conta", resultado="falta a temperatura", texto="Nenhum poço da bacia tem temperatura lida. Você pode informar uma na tela.")
    m.secao("Critérios", "Cada medida ao lado dos limites. Entre a favor e atenção, o critério é intermediário.")
    linhas = []
    for u, nome in mar.USOS.items():
        for i in f["usos"][u]["itens"]:
            k = i["medida"]
            if k in mar.MEDIDAS:
                rot, un, casas = mar.MEDIDAS[k]
                valor = f"{n(med[k]['v'], casas)} {un}" if med[k] else "sem dado"
                limite = frase_limite(lims[u][k], un)
            else:
                rot = {"estado": "Como o CO₂ fica", "rocha": "Rocha do reservatório"}[k]
                valor = mar.NOME_ESTADO.get(f["estado"], "sem dado") if k == "estado" else mar.NOME_ROCHA.get(f["rocha"], "sem dado")
                limite = "a favor se supercrítico" if k == "estado" else "a favor se arenito"
            linhas.append([nome, rot, valor, limite, mar.SITUACOES[i["situacao"]]])
    m.passo("Resumo", tabela=_tabela(["Uso", "Critério", "Nesta formação", "Limites", "Situação"], linhas))
    m.secao("Capacidade de CO₂ por área")
    c = f["capacidade"]
    if c.get("mt_km2"):
        for rot, e, v in zip(("10%", "50%", "90%"), c["e"], c["mt_km2"]):
            m.passo(f"Eficiência de {n(100 * e, 1)}% ({rot} de chance de ser menor)", "G = h · φ · ρ · E ÷ 1000",
                    f"{n(c['h'], 1)} · {n(c['phi'], 3)} · {n(c['ro'], 0)} · {n(e, 3)} ÷ 1000", f"{n(v, 2)} milhões de t por km²", com_aproximacao=True)
        m.nota("A capacidade vale por km² em que o reservatório existe com esta espessura. O tamanho da área e o fechamento da estrutura não entram na conta.")
        for a in c["avisos"]:
            m.nota(a)
    else:
        m.passo("Sem conta", resultado=c.get("motivo") or "falta " + ", ".join(c["falta"]))
    m.nota("Falhas, fechamento da estrutura, poços antigos mal abandonados, micróbios e reação com os minerais não entram nos critérios.")
    for x in (mar.FONTES[k] for k in ("chadwick", "ieaghg", "vanrooijen", "goodman")):
        m.nota(f"{x['titulo']}. {x['endereco']}")
    return m.d


def frase_limite(lim: list, un: str) -> str:
    """"a favor de 1.000 a 2.500 m; atenção abaixo de 800 m ou acima de 2.500 m"."""
    a, b, c, d = (None if v is None else n(v, 1 if v % 1 else 0) for v in lim)
    favor = f"a favor de {b} a {c} {un}" if b and c else f"a favor a partir de {b} {un}" if b else f"a favor até {c} {un}" if c else ""
    ruim = " ou ".join(t for t in (f"abaixo de {a} {un}" if a else "", f"acima de {d} {un}" if d else "") if t)
    return "; ".join(t for t in (favor, f"atenção {ruim}" if ruim else "") if t)


# ================================================================ PVT
def pvt(v: dict, poco: str) -> dict:
    tab = v.get("tabela") or []
    s = mpvt.saturacao(tab)
    if not s:
        raise ErroMemorial("Esta análise PVT não tem a coluna Bo.")
    m = Memorial("Memorial de cálculo do PVT", f"Poço {poco}")
    m.entrada("Estágios da liberação diferencial", len(tab), "", MEDIDO, "Relatório de análise PVT")
    m.secao("Pressão de saturação")
    m.passo("Estágio de maior Bo", "p de saturação = pressão do estágio com o maior Bo", "",
            f"{n(s['p_kgf_cm2'])} kgf/cm² (Bo {n(s['bo'], 4)})", tabela=_tabela(
                ["p (kgf/cm²)", "Bo (m³/m³)"], [[n(r["p_kgf_cm2"]), n(r.get("bo"), 4)] for r in tab]))
    acima = [r for r in tab if r.get("bo") is not None and r["p_kgf_cm2"] > s["p_kgf_cm2"]]
    if s.get("co_por_kgf_cm2") is not None and acima:
        r = max(acima, key=lambda y: y["p_kgf_cm2"])
        m.secao("Compressibilidade do óleo")
        m.passo("Entre o estágio mais alto e a saturação", "co = −(Bo₁ − Bo_sat) ÷ (p₁ − p_sat) ÷ média dos dois Bo",
                f"−({n(r['bo'], 4)} − {n(s['bo'], 4)}) ÷ ({n(r['p_kgf_cm2'])} − {n(s['p_kgf_cm2'])}) ÷ {n((r['bo'] + s['bo']) / 2, 4)}",
                f"{n(s['co_por_kgf_cm2'] * 1e6, 1)} × 10⁻⁶ por kgf/cm²")
    m.nota("Nenhuma correlação entra aqui: tudo sai da tabela do laboratório.")
    return m.d


# ================================================================ página para imprimir
def pagina(d: dict) -> str:
    """O memorial como página HTML independente (abre no navegador, imprime em PDF)."""
    e = html.escape
    selo = lambda x: e(mor.rotulo(x["origem"], x["com_aproximacao"]))   # noqa: E731
    out = [f"<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>{e(d['titulo'])}: {e(d['assunto'])}</title>"
           f"<style>{_CSS}</style><body><h1>{e(d['titulo'])}</h1>",
           f"<p class='sub'><b>{e(d['assunto'])}</b> · {e(d['quando'])} · SIAPP {e(d['versao_siapp'])}</p>"]
    if d["avisos"]:
        out.append("<h2>Avisos</h2><ul>" + "".join(f"<li>{e(a)}</li>" for a in d["avisos"]) + "</ul>")
    if d["entradas"]:
        out.append("<h2>Dados de entrada</h2><table><tr><th>Dado</th><th>Valor</th><th>Unidade</th><th>Tipo do dado</th><th>Fonte</th></tr>")
        grupo = ""
        for x in d["entradas"]:
            if x["grupo"] != grupo:
                grupo = x["grupo"]
                out.append(f"<tr><th colspan='5'>{e(grupo)}</th></tr>")
            nome = x["nome"] + (f" ({x['simbolo']})" if x["simbolo"] else "")
            out.append(f"<tr><td>{e(nome)}</td><td class='n'>{e(x['valor'])}</td><td>{e(x['unidade'])}</td><td>{selo(x)}</td>"
                       f"<td>{e(x['fonte'])}</td></tr>")
        out.append("</table>")
    for s in d["secoes"]:
        out.append(f"<h2>{e(s['titulo'])}</h2>" + (f"<p class='sub'>{e(s['texto'])}</p>" if s["texto"] else ""))
        for p in s["passos"]:
            out.append(f"<p><b>{e(p['titulo'])}</b> <span class='sub'>({selo(p)})</span>"
                       + (f"<br><span class='sub'>{e(p['texto'])}</span>" if p["texto"] else "")
                       + "".join(f"<span class='eq'>{e(p[k])}</span>" for k in ("formula", "conta") if p[k])
                       + (f"<span class='res'>{e(p['resultado'])}</span>" if p["resultado"] else "") + "</p>")
            t = p["tabela"]
            if t:
                out.append("<table><tr>" + "".join(f"<th>{e(c)}</th>" for c in t["cabecalho"]) + "</tr>"
                           + "".join("<tr>" + "".join(f"<td>{e(c)}</td>" for c in ln) + "</tr>" for ln in t["linhas"]) + "</table>")
                if t["fora"]:
                    out.append(f"<p class='sub'>E mais {t['fora']} linhas.</p>")
    if d["notas"]:
        out.append("<h2>Observações</h2><ul>" + "".join(f"<li>{e(x)}</li>" for x in d["notas"]) + "</ul>")
    out.append("<p class='sub'>" + " ".join(f"<b>{e(c['rotulo'])}</b>: {e(c['explicacao'])}" for c in mor.CATEGORIAS.values())
               + "</p></body></html>")
    return "\n".join(out)
