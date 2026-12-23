"""Avaliação de formação em vários poços de uma vez (2.0): a mesma formação, com os mesmos métodos e cortes, numa tabela.

Cada poço é uma avaliação comum (`avaliacao.avaliar`), com o seu próprio registro em `execucoes/`; o lote guarda a tabela
(`lote_<data>.json`) e o que não deu para calcular, com o motivo. O que depende do poço (GR limpo e da argila, Rsh, broca,
passo) é sempre estimado em cada um; o Rw pode ser um para todos ou um por poço.
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime

from . import __version__
from . import avaliacao as mav
from . import perfis as mpf
from .banco import agora, normalizar

# estimados em cada poço: um valor digitado para um poço não serve para os outros
DO_POCO = ("gr_limpo", "gr_argila", "gr_ref_topo", "gr_ref_base", "rsh", "bs_pol", "passo")
_FORMACAO = re.compile(r"^(formacao|fm\.?)\s+", re.I)
AGP, ALVO = "AGP", "SIAPP"                                       # origem dos intervalos: unidade do AGP ou marcado pelo usuário


def chave_formacao(nome: str, origem: str) -> str:
    """Quem é a mesma formação em poços diferentes. A unidade do AGP e o intervalo-alvo marcado à mão ficam separados: um é
    a formação inteira e o outro costuma ser um pedaço dela. "Fm. Açu", "Formação Açu" e "Açu", marcados à mão, se juntam."""
    t = " ".join(normalizar(nome or "").split())
    return f"agp:{t}" if origem == AGP else "alvo:" + _FORMACAO.sub("", t)


def formacoes(candidatos: dict[str, list[dict]]) -> list[dict]:
    """`candidatos`: {poço: [intervalos]}. As formações, com quantos poços têm cada uma, da mais comum à mais rara."""
    por: dict[str, dict] = {}
    for poco, ints in candidatos.items():
        for i in ints:
            if not (i["nome"] or "").strip():
                continue
            k = chave_formacao(i["nome"], i["origem"])
            f = por.setdefault(k, {"chave": k, "nome": i["nome"], "origem": i["origem"], "pocos": set()})
            f["pocos"].add(poco)
            if len(i["nome"]) > len(f["nome"]):            # "Formação Açu" no lugar de "Açu"
                f["nome"] = i["nome"]
    return sorted(({**f, "pocos": len(f["pocos"])} for f in por.values()), key=lambda f: (-f["pocos"], f["nome"]))


def curvas_do_arquivo(inventario: dict, classificador: mpf.Classificador) -> dict:
    """{papel: curva} pela visão padrão, a mesma escolha que a aba Perfis sugere."""
    padrao = {c["familia"]: c for c in mpf.curvas_padrao(inventario, classificador)}
    return {papel: next((padrao[f] for f in fams if f in padrao), None) for papel, (fams, _) in mav.PAPEIS.items()}


def serve(curvas: dict) -> str:
    """Vazio se dá para avaliar com essas curvas; senão, o que falta."""
    falta = [nome for papel, nome in (("GR", "GR"), ("RT", "resistividade profunda")) if not curvas.get(papel)]
    if not any(curvas.get(k) for k in ("RHOB", "DT")):
        falta.append("densidade ou sônico")
    return ("falta " + ", ".join(falta)) if falta else ""


def melhor_arquivo(arquivos: list[dict], intervalos: list[dict]) -> str | None:
    """Entre os arquivos que servem, o que cobre mais metros dos intervalos; empate: o que tem mais curvas.
    `arquivos`: [{rel, topo, base, curvas, falta}]."""
    def cobre(a):
        return sum(max(0.0, min(a["base"], i["prof_base"]) - max(a["topo"], i["prof_topo"])) for i in intervalos)
    bons = [a for a in arquivos if not a["falta"] and a["topo"] is not None and a["base"] is not None and cobre(a) > 0]
    if not bons:
        return None
    return max(bons, key=lambda a: (round(cobre(a), 1), sum(1 for v in a["curvas"].values() if v), a["rel"]))["rel"]


def parametros_comuns(entrada: dict | None) -> dict:
    p = {k: v for k, v in (entrada or {}).items() if k not in DO_POCO}
    if p.get("gr_referencia") == "janela":
        p["gr_referencia"] = "arquivo"
    return p


def rodar(itens: list[dict], entrada: dict | None, pasta_execucoes: str, *, autor: str = "", progresso=None,
          cancelar=None) -> dict:
    """`itens`: [{poco, rel, sha256, cache, curvas, intervalos: [{nome, topo, base, origem}], rw, rw_origem}].
    Um poço que falha entra na tabela com o motivo e não interrompe os outros. Cancelar guarda o que já foi feito."""
    if not itens:
        raise mav.ErroAvaliacao("Escolha ao menos um poço.")
    comuns = parametros_comuns(entrada)
    mav.parametros(comuns)                                       # um parâmetro errado para antes do primeiro poço
    quando = datetime.now()
    base = ident = f"lote_{quando:%Y%m%d-%H%M%S}"
    n = 2
    os.makedirs(pasta_execucoes, exist_ok=True)
    while os.path.exists(os.path.join(pasta_execucoes, ident + ".json")):
        ident, n = f"{base}-{n}", n + 1
    linhas, falhas, parou = [], [], False
    for k, item in enumerate(itens):
        if cancelar and cancelar():
            parou = True
            break
        if progresso:
            progresso(k, len(itens), item["poco"])
        p = dict(comuns)
        if item.get("rw") not in (None, ""):
            p["rw"], p["rw_origem"] = item["rw"], item.get("rw_origem") or "digitado"
        try:
            r = mav.avaliar(item["cache"], os.path.basename(item["rel"]), item["curvas"], item["intervalos"], p)
        except (mav.ErroAvaliacao, mpf.ErroPerfil) as e:
            falhas.append({"poco": item["poco"], "arquivo": item["rel"], "motivo": str(e)})
            continue
        reg, _ = mav.registrar(pasta_execucoes, poco=item["poco"], rel=item["rel"], sha256=item.get("sha256"), resultado=r,
                               autor=autor, lote=ident)
        for i in r["intervalos"]:
            if not i["com_dados_m"]:
                falhas.append({"poco": item["poco"], "arquivo": item["rel"],
                               "motivo": f"{i['nome']}: as curvas não têm dados nesse intervalo."})
                continue
            linhas.append({**i, "poco": item["poco"], "arquivo": item["rel"], "avaliacao": reg,
                           "formacao": chave_formacao(i["nome"], i["origem"]), "rw": r["parametros"]["rw"], "rw_origem": r["rw_origem"],
                           "gr_limpo": r["parametros"]["gr_limpo"], "gr_argila": r["parametros"]["gr_argila"],
                           "phi_metodo": r["parametros"]["phi_metodo"],
                           # o aviso do Rw de partida aparece uma vez, no alto da tabela
                           "avisos": [a for a in r["avisos"] if not a.startswith("O Rw usado")]})
    lote = {"id": ident, "tipo": "avaliacao_lote", "siapp_versao": __version__, "criado_em": agora(), "autor": autor,
            "parametros": {**mav.PADRAO, **{k: v for k, v in comuns.items() if k in mav.PADRAO}},
            "cancelado": parou, "linhas": linhas, "falhas": falhas, "medias": medias(linhas),
            "rw_de_partida": sorted({x["poco"] for x in linhas if x["rw_origem"] == "padrao"})}
    if linhas or falhas:
        with open(os.path.join(pasta_execucoes, ident + ".json"), "w", encoding="utf-8") as f:
            json.dump(lote, f, ensure_ascii=False, indent=1)
    return lote


def medias(linhas: list[dict]) -> list[dict]:
    """Uma linha por formação. Net pay, reservatório e espessura: média simples dos poços. N/G: soma do reservatório sobre a
    soma dos metros com dados. φ: ponderada pelo net pay. Sw: ponderada por φ × net pay (o volume poroso)."""
    out = []
    for chave in dict.fromkeys(x["formacao"] for x in linhas):
        g = [x for x in linhas if x["formacao"] == chave]
        com_pay = [x for x in g if x["net_pay_m"] and x["phi_media_pay"] is not None]
        h = sum(x["net_pay_m"] for x in com_pay)
        ph = sum(x["net_pay_m"] * x["phi_media_pay"] for x in com_pay)
        dados = sum(x["com_dados_m"] for x in g)

        def media(campo, g=g):
            return round(sum(x[campo] for x in g) / len(g), 2)
        out.append({"formacao": chave, "nome": max((x["nome"] for x in g), key=len), "pocos": len({x["poco"] for x in g}),
                    "com_pay": len({x["poco"] for x in com_pay}), "bruto_m": media("bruto_m"),
                    "reservatorio_m": media("reservatorio_m"), "net_pay_m": media("net_pay_m"),
                    "ntg": round(sum(x["reservatorio_m"] for x in g) / dados, 4) if dados else None,
                    "phi_media_pay": round(ph / h, 4) if h else None,
                    "sw_media_pay": round(sum(x["net_pay_m"] * x["phi_media_pay"] * x["sw_media_pay"] for x in com_pay) / ph, 4)
                    if ph else None, "hpv_m": media("hpv_m")})
    return out


def lotes(pasta_execucoes: str) -> list[dict]:
    """As tabelas já calculadas, da mais nova à mais velha."""
    if not os.path.isdir(pasta_execucoes):
        return []
    out = []
    for nome in sorted(os.listdir(pasta_execucoes), reverse=True):
        if nome.startswith("lote_") and nome.endswith(".json"):
            try:
                with open(os.path.join(pasta_execucoes, nome), encoding="utf-8") as f:
                    reg = json.load(f)
            except (OSError, ValueError):
                continue
            if isinstance(reg, dict) and reg.get("tipo") == "avaliacao_lote":
                out.append(reg)
    return out


COLUNAS_CSV = [("poco", "Poço"), ("nome", "Formação"), ("topo", "Topo (m)"), ("base", "Base (m)"), ("bruto_m", "Bruto (m)"),
               ("com_dados_m", "Com dados (m)"), ("reservatorio_m", "Reservatório (m)"), ("net_pay_m", "Net pay (m)"),
               ("ntg", "N/G"), ("phi_media_pay", "Porosidade no pay"), ("sw_media_pay", "Sw no pay"),
               ("vsh_medio", "Vsh médio"), ("hpv_m", "HPV (m)"), ("pay_com_qc_m", "Net pay com QC suspeito (m)"),
               ("rw", "Rw (ohm·m)"), ("rw_origem", "Origem do Rw"), ("gr_limpo", "GR limpo"), ("gr_argila", "GR argila"),
               ("phi_metodo", "Método da porosidade"), ("arquivo", "Arquivo"), ("avaliacao", "Registro")]
_ORIGEM = {"padrao": "valor de partida do SIAPP", "digitado": "digitado", "pickett": "gráfico de Pickett"}


def exportar_csv(lote: dict, caminho: str) -> int:
    """A tabela para o Excel (; e vírgula decimal), com os parâmetros comuns e o que ficou de fora no fim."""
    import csv

    def texto(campo, v):
        if v is None:
            return ""
        if campo == "rw_origem":
            return _ORIGEM.get(v, v)
        if campo == "phi_metodo":
            return mav.NOMES_METODO.get(v, v)
        if isinstance(v, float):
            return f"{v:g}".replace(".", ",") if campo == "rw" else str(v).replace(".", ",")
        v = str(v)
        return "'" + v if v[:1] in "=+-@" else v               # nome que o Excel leria como fórmula
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    p = lote["parametros"]
    with open(caminho, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow([rot for _, rot in COLUNAS_CSV])
        for x in lote["linhas"]:
            w.writerow([texto(c, x.get(c)) for c, _ in COLUNAS_CSV])
        w.writerow([])
        w.writerow([f"SIAPP {lote['siapp_versao']}", lote["id"], lote["criado_em"]])
        for rot, campos in (("Métodos", ("vsh_metodo", "phi_metodo", "sw_metodo")), ("Cortes", ("corte_vsh", "corte_phi", "corte_sw")),
                            ("Archie", ("a", "m", "n")), ("Matriz e fluido", ("rho_matriz", "rho_fluido", "dt_matriz", "dt_fluido"))):
            w.writerow([rot, *(f"{c} = {texto(c, p.get(c))}" for c in campos)])
        for x in lote["falhas"]:
            w.writerow(["Fora da tabela", texto("", x["poco"]), texto("", x["motivo"]), texto("", x["arquivo"])])
    return len(lote["linhas"])
