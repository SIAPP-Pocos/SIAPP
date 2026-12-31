"""Petrofísica avançada de testemunho (2.5): permeabilidade relativa, pressão capilar e propriedades elétricas (a, m, n).

Vem da pasta `Dados de Rochas e Fluidos/PETROFISICAAVANCADA` do REATE, em planilhas Excel de três origens:

- **Tabelas da Petrobras** (quase todas): uma linha por ponto da curva, com o cabeçalho que tem "Fluido deslocante".
  São três modelos (permeabilidade relativa, pressão capilar e propriedades elétricas); a ordem das colunas e os acentos variam.
- **Relatórios da Core Lab por centrífuga** (poços da Eneva): uma folha por ensaio, com "Sample Number", "Sample Depth" e a curva.
- **Injeção de mercúrio da Core Lab**: uma folha por amostra ("MERCURY INJECTION DATA SUMMARY"), com a pressão de entrada, que é
  o que importa num folhelho selante.

O tipo de cada ensaio sai das **colunas**, não do nome do arquivo. Um arquivo pode ter várias amostras, e os mesmos ensaios se repetem em
arquivos com nomes diferentes: na ficha ficam uma vez (`chave` no `extra`).

Nada é corrigido. O que parece errado vira um **aviso** no ensaio: curva que sobe onde devia descer, saturação fora de 0 a 100%, fluxo
fracionário que não combina com as permeabilidades da mesma linha, unidade estranha no cabeçalho. Quem decide é o usuário.

- Permeabilidade relativa: em % da permeabilidade absoluta da amostra, como na planilha.
- "Permeabilidade absoluta (%)", no cabeçalho de muitas planilhas, é mD (os mesmos ensaios aparecem em outras como mD).
- Pressão capilar: a planilha não diz de que fluido é a saturação. O SIAPP deduz pelo sentido da curva (`s_de`).
"""

from __future__ import annotations

import statistics

from .petrofisica import _norm, _num, _texto

VERSAO = 1
NOME = "Petrofísica avançada de testemunho (permeabilidade relativa, pressão capilar, a, m e n)"
DOCUMENTOS = {"petrofisica_avancada": "Petrofísica avançada (permeabilidade relativa, pressão capilar, a, m, n)"}
PRIORIDADE = {"petrofisica_avancada": 0}

KR, PC, ELETRICA = "perm_relativa", "pressao_capilar", "eletrica_testemunho"
TOLERANCIA_PONTO = 2.0      # pontos percentuais que uma curva pode voltar sem virar aviso
FATOR_FLUXO = 3.0           # quantas vezes a razão de viscosidades de um ponto pode fugir da típica do ensaio


class ErroPetrofisicaAvancada(ValueError):
    """Planilha que não é de petrofísica avançada, ou de um modelo que o SIAPP não conhece."""


def reconhece(rel: str) -> bool:
    bruto = str(rel or "").replace("\\", "/")
    if not bruto.lower().endswith((".xls", ".xlsx")):
        return False
    pasta, _, nome = bruto.rpartition("/")
    compacta = "".join(c for c in _norm(pasta) if c.isalnum())
    return ("PETROFISICAAVANCADA" in compacta or "PETROFISICAESPECIAL" in compacta) and "COREGAMA" not in _norm(nome)


# ------------------------------------------------ tabelas da Petrobras
_CAMPOS = (("poco_anp", ("NOME DO POCO ANP", "NOME ANP")), ("poco", ("NOME DO POCO",)), ("tipo", ("TIPO DE AMOSTRA",)),
           ("prof", ("PROFUNDIDADE DA AMOSTRA", "TOPO")), ("deslocante", ("FLUIDO DESLOCANTE",)), ("deslocado", ("FLUIDO DESLOCADO",)),
           ("k", ("PERMEABILIDADE ABSOLUTA", "KG", "KABS")), ("phi", ("POROSIDADE",)), ("pc", ("PRESSAO",)),
           ("metodo", ("METODO",)), ("curva", ("CURVA",)), ("a", ("COEFICIENTE LITOLOGICO",)), ("m", ("COEFICIENTE DE CIMENTACAO",)),
           ("n", ("EXPOENTE DE SATURACAO",)), ("ir", ("INDICE DE RESISTIVIDADE",)), ("fluxo", ("FLUXO FRAC",)))


def _fluido(v) -> str:
    """"Óleo", "Salmoura (120 g/L)", "Nitrogênio"… sem espaços sobrando."""
    return " ".join((_texto(v) or "").split())


def _fase(nome) -> str:
    n = _norm(nome)
    if "MERCURIO" in n or n == "HG":
        return "mercurio"
    if any(p in n for p in ("AGUA", "SALMOURA", "BRINE", "SOLUCAO")):
        return "agua"
    if any(p in n for p in ("GAS", "NITROGENIO", "HELIO", "N2", "CO2", "DIOXIDO", "AR ")) or n == "AR":
        return "gas"
    if any(p in n for p in ("OLEO", "OIL", "NUJOL", "PETROLEO", "EXXSOL")):
        return "oleo"
    return ""


def _colunas(cab: list) -> dict:
    mapa: dict = {}
    for j, h in enumerate(cab):
        n = _norm(h)
        if not n:
            continue
        campo = next((c for c, inicios in _CAMPOS if any(n.startswith(i) for i in inicios)), None)
        if campo is None and n.startswith("SAT"):
            campo = "s"
        elif campo is None and n.startswith("PERM"):
            campo = "kr:" + ("deslocante" if "DESLOCANTE" in n else "deslocado" if "DESLOCADO" in n else _fase(n))
        if campo and campo not in mapa:
            mapa[campo] = j
    return mapa


def _tabela(linhas: list[list]) -> list[dict]:
    ini = next((k for k, ln in enumerate(linhas[:40]) if any(_norm(c) == "FLUIDO DESLOCANTE" for c in ln)), None)
    if ini is None:
        return []
    cab, mapa = linhas[ini], _colunas(linhas[ini])
    tipo = KR if any(c.startswith("kr:") for c in mapa) else PC if "pc" in mapa else ELETRICA if {"a", "m", "n"} & set(mapa) else None
    if tipo is None or "s" not in mapa:
        return []
    if "prof" not in mapa:
        return []
    fase_s = _fase(cab[mapa["s"]])
    ensaios: dict = {}
    for ln in linhas[ini + 1:]:
        def cel(campo):
            j = mapa.get(campo)
            return ln[j] if j is not None and j < len(ln) else None
        prof = _num(cel("prof"))
        if prof is None:
            continue
        base = {"poco": _texto(cel("poco_anp")) or _texto(cel("poco")), "amostra": _texto(cel("tipo")), "prof": prof,
                "deslocante": _fluido(cel("deslocante")), "deslocado": _fluido(cel("deslocado")), "k_md": _num(cel("k")),
                "phi_pct": _num(cel("phi"))}
        if tipo == PC:
            base |= {"metodo": _texto(cel("metodo")), "curva": _texto(cel("curva"))}
        if tipo == ELETRICA:
            base |= {c: _num(cel(c)) for c in ("a", "m", "n")}
        e = ensaios.setdefault(tuple(base.values()), {"tipo": tipo, **base, "pontos": []})
        s = _num(cel("s"))
        if tipo == KR:
            dt, do = _fase(base["deslocante"]), _fase(base["deslocado"])
            pt = {"s": s, "kr_deslocante": _num(cel("kr:deslocante") if "kr:deslocante" in mapa else cel("kr:" + dt)),
                  "kr_deslocado": _num(cel("kr:deslocado") if "kr:deslocado" in mapa else cel("kr:" + do)), "fluxo": _num(cel("fluxo"))}
            if fase_s and dt and fase_s == do and fase_s != dt and s is not None:
                pt["s"] = 100.0 - s                    # a coluna é a do fluido que sai: a curva fica sempre na do que entra
        elif tipo == PC:
            pt = {"pc_psi": _num(cel("pc")), "s": s}
        else:
            pt = {"s": s, "ir": _num(cel("ir"))}
        if s is not None:
            e["pontos"].append(pt)
    curvas = [c for e in ensaios.values() for c in (_separar(e) if tipo == KR else [e])]
    return [e for e in curvas if e["tipo"] == ELETRICA or len({tuple(p.values()) for p in e["pontos"]}) > 1]      # um ponto só não é curva


def _separar(e: dict) -> list[dict]:
    """A mesma amostra pode vir duas vezes seguidas na planilha, com valores que não batem. A segunda começa quando a menor saturação
    aparece de novo; as duas ficam, cada uma com os avisos dela."""
    menor = min((p["s"] for p in e["pontos"]), default=None)
    onde = [i for i, p in enumerate(e["pontos"]) if p["s"] == menor]
    if len(onde) != 2 or onde[0] != 0 or min(onde[1], len(e["pontos"]) - onde[1]) < 5:
        return [e]
    return [{**e, "pontos": e["pontos"][:onde[1]], "vez": 1}, {**e, "pontos": e["pontos"][onde[1]:], "vez": 2}]


# ------------------------------------------------ relatórios da Core Lab
def _ao_lado(linhas: list[list], *rotulos: str):
    """O primeiro valor à direita do rótulo ("Sample Depth, feet:" → 1491.98) e o rótulo como está escrito."""
    for ln in linhas[:30]:
        for j, c in enumerate(ln):
            if isinstance(c, str) and any(_norm(c).startswith(r) for r in rotulos):
                v = next((x for x in ln[j + 1:] if x not in (None, "") and _norm(x) != "N/A"), None)
                if v is not None:
                    return v, c
    return None, ""


def _core_lab(linhas: list[list], base: dict) -> list[dict]:
    titulo = " ".join(_norm(c) for ln in linhas[:8] for c in ln if isinstance(c, str))
    if "MERCURY INJECTION DATA SUMMARY" in titulo:
        return _mercurio(linhas)
    kr = "GAS-BRINE RELATIVE PERMEABILITY" in titulo
    if not kr and "GAS-BRINE CAPILLARY PRESSURE" not in titulo:
        return []
    prof, rotulo = _ao_lado(linhas, "SAMPLE DEPTH")
    phi, k = _num(_ao_lado(linhas, "POROSITY")[0]), _num(_ao_lado(linhas, "PERMEABILITY TO")[0])
    e = {"poco": base.get("poco"), "amostra": _texto(_ao_lado(linhas, "SAMPLE NUMBER")[0]), "prof": _num(prof), "deslocante": "Gás",
         "deslocado": "Salmoura", "k_md": k, "phi_pct": None if phi is None else round(100 * phi, 4), "pontos": [], "avisos": []}
    if e["prof"] is None:
        return []
    if "FEET" in _norm(rotulo) or "FT" in _norm(rotulo).replace(":", "").split():
        e["avisos"].append("A planilha escreve a profundidade em pés. O SIAPP a tomou como metros, porque nos relatórios deste modelo que "
                           "foram conferidos ela bate com o testemunho em metros. Confira com o intervalo testemunhado do poço.")
    if kr:
        ini = next((i for i, ln in enumerate(linhas) if _norm(ln[0] if ln else "").startswith("GAS SATURATION")), None)
        for ln in linhas[(ini or 0) + 2:] if ini is not None else []:
            v = [_num(x) if not isinstance(x, str) or x.strip() else None for x in (list(ln) + [None] * 3)[:3]]
            if None not in v:
                e["pontos"].append({"s": 100 * v[0], "kr_deslocante": None, "kr_deslocado": 100 * v[2], "fluxo": None})
        return [{"tipo": KR, **e}] if e["pontos"] else []
    # centrífuga: a pressão e a saturação na face da amostra são as que o laboratório calculou (Forbes)
    ini = next((i for i, ln in enumerate(linhas) if _norm(ln[0] if ln else "") == "RPM"), None)
    for ln in linhas[ini + 1:] if ini is not None else []:
        ln = list(ln) + [None] * 7
        pc, s = _num(ln[5]), _num(ln[6])
        if pc is not None and s is not None:
            e["pontos"].append({"pc_psi": pc, "s": 100 * s})
    return [{"tipo": PC, **e, "metodo": "Centrífuga", "curva": "Drenagem"}] if e["pontos"] else []


def _mercurio(linhas: list[list]) -> list[dict]:
    prof = _num(_ao_lado(linhas, "DEPTH")[0])
    if prof is None:
        return []
    phi = _num(_ao_lado(linhas, "POROSITY")[0])
    k = _num(_ao_lado(linhas, "KLINKENBERG PERMEABILITY")[0]) or _num(_ao_lado(linhas, "PERMEABILITY TO AIR")[0])
    e = {"tipo": PC, "poco": _texto(_ao_lado(linhas, "WELL:")[0]), "amostra": _texto(_ao_lado(linhas, "SAMPLE:")[0]), "prof": prof,
         "deslocante": "Mercúrio", "deslocado": "Ar", "k_md": k, "phi_pct": None if phi is None else round(100 * phi, 4),
         "metodo": "Mercúrio", "curva": "Injeção", "entrada_psi": _num(_ao_lado(linhas, "A-HG")[0]), "pontos": [], "avisos": []}
    ini = next((i for i, ln in enumerate(linhas) if _norm(ln[0] if ln else "") == "PSIA"), None)
    for ln in linhas[ini + 1:] if ini is not None else []:
        pc, s = _num(ln[0] if ln else None), _num(ln[1] if len(ln) > 1 else None)
        if pc is None or s is None:
            if e["pontos"]:
                break
            continue
        e["pontos"].append({"pc_psi": pc, "s": 100 * s})
    return [e] if e["pontos"] else []


# ------------------------------------------------ conferência
def _volta(valores: list, sobe: bool) -> float:
    """Quanto a curva anda para o lado errado, no pior passo (0 = nunca)."""
    pior, topo = 0.0, None
    for v in valores:
        if v is None:
            continue
        if topo is not None:
            pior = max(pior, (topo - v) if sobe else (v - topo))
        topo = v if topo is None else max(topo, v) if sobe else min(topo, v)
    return pior


def _conferir(e: dict) -> list[str]:
    avisos = list(e.get("avisos") or [])
    pts = e["pontos"]
    if any(not -0.5 <= p["s"] <= 100.5 for p in pts):
        avisos.append("Há saturação fora de 0 a 100%.")
    if e["tipo"] == KR:
        if _volta([p["kr_deslocante"] for p in pts], True) > TOLERANCIA_PONTO or \
                _volta([p["kr_deslocado"] for p in pts], False) > TOLERANCIA_PONTO:
            avisos.append("Uma das curvas volta: a permeabilidade do fluido que entra devia só subir, e a do que sai, só descer. Pode ser "
                          "valor trocado na planilha.")
        # fluxo fracionário = 1 / (1 + (kr do que sai ÷ kr do que entra) × razão de viscosidades), e a razão é a mesma no ensaio todo
        razoes = {}
        for i, p in enumerate(pts):
            f = p["fluxo"]
            if f is None or not p["kr_deslocante"] or not p["kr_deslocado"]:
                continue
            f = f / 100 if max((q["fluxo"] or 0) for q in pts) > 1.5 else f
            if 0.02 < f < 0.98:
                razoes[i] = (1 / f - 1) * p["kr_deslocante"] / p["kr_deslocado"]
        # com gás a conta não vale: ele se expande dentro da amostra
        if len(razoes) >= 3 and _fase(e["deslocante"]) != "gas":
            tipica = statistics.median(razoes.values())
            fora = [i for i, r in razoes.items() if not tipica / FATOR_FLUXO <= r <= tipica * FATOR_FLUXO]
            if fora:
                avisos.append(f"Em {len(fora)} de {len(razoes)} pontos, o fluxo fracionário não combina com as permeabilidades da mesma linha "
                              f"(saturação de {', '.join(_br(pts[i]['s']) for i in fora[:4])}%).")
    elif e["tipo"] == PC:
        sobe, desce = _sentidos(e)
        if min(sobe, desce) > TOLERANCIA_PONTO:
            avisos.append("A saturação volta conforme a pressão sobe. Pode haver mais de uma curva junta ou valor trocado na planilha.")
    elif e["m"] is not None and not 1.0 <= e["m"] <= 4.0 or e["n"] is not None and not 1.0 <= e["n"] <= 6.0:
        avisos.append("m ou n fora do que se costuma medir em rocha (1 a 4 para m, 1 a 6 para n).")
    return avisos


def _sentidos(e: dict) -> tuple[float, float]:
    em_ordem = [p["s"] for p in sorted((p for p in e["pontos"] if p["pc_psi"] is not None), key=lambda p: (p["pc_psi"], -p["s"]))]
    return _volta(em_ordem, True), _volta(em_ordem, False)


def _de_quem(e: dict) -> str:
    """De que fluido é a saturação da pressão capilar: a planilha só diz "Saturação (%)". Sai do sentido da curva: a do fluido que molha a
    rocha (a água; no gás com óleo, o óleo; no mercúrio, o gás ou ar) cai quando a pressão sobe, e a do outro sobe."""
    fluidos = {_fase(e["deslocante"]): e["deslocante"], _fase(e["deslocado"]): e["deslocado"]}
    molha = next((f for f in ("agua", "oleo", "gas") if f in fluidos), None)
    if molha is None or len(fluidos) < 2:
        return ""
    sobe, desce = _sentidos(e)
    if min(sobe, desce) > TOLERANCIA_PONTO:
        return ""
    return fluidos[molha] if desce <= sobe else next(v for k, v in fluidos.items() if k != molha)


def _br(v, casas: int = 1) -> str:
    return f"{v:.{casas}f}".replace(".", ",")


def _extremos(e: dict) -> dict:
    """Os números que se leem direto da curva: onde ela começa e onde termina."""
    pts = e["pontos"]
    if e["tipo"] == KR:
        a, b = pts[0], pts[-1]
        return {"s_ini": a["s"], "s_fim": b["s"], "kr_deslocado_ini": a["kr_deslocado"], "kr_deslocante_fim": b["kr_deslocante"],
                "deslocado_residual": 100 - b["s"]}
    if e["tipo"] == PC:
        com = [p for p in pts if p["pc_psi"] is not None]
        if not com:
            return {}
        fim = max(com, key=lambda p: p["pc_psi"])
        return {"pc_max_psi": fim["pc_psi"], "s_pc_max": fim["s"]}
    return {}


# ------------------------------------------------ interface comum dos leitores
def _folhas(caminho: str) -> list[list[list]]:
    try:
        with open(caminho, "rb") as f:
            novo = f.read(2) == b"PK"
        if novo:
            import openpyxl
            wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
            try:
                return [[list(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets]
            finally:
                wb.close()
        import xlrd
        return [[sh.row_values(r) for r in range(sh.nrows)] for sh in xlrd.open_workbook(caminho).sheets()]
    except (ImportError, OSError):
        raise
    except Exception as e:  # noqa: BLE001
        raise ErroPetrofisicaAvancada(f"Planilha ilegível: {e}") from e


def ler_folhas(folhas: list[list[list]]) -> dict:
    base = {}
    for linhas in folhas:                    # "Basic Properties": o nome do poço está embaixo de "Name"
        for i, ln in enumerate(linhas[:20]):
            if ln and _norm(ln[0]) == "NAME":
                base["poco"] = next((_texto(x[0]) for x in linhas[i + 1:i + 6] if x and _texto(x[0])), None)
    ensaios = []
    for linhas in folhas:
        ensaios += _tabela(linhas) or _core_lab(linhas, base)
    if not ensaios:
        raise ErroPetrofisicaAvancada("Esta planilha é de um modelo que o SIAPP ainda não lê (nem permeabilidade relativa, nem pressão "
                                      "capilar, nem a, m e n). Abra o arquivo para ver o que ela traz.")
    for e in ensaios:
        if e["tipo"] == KR:
            e["pontos"].sort(key=lambda p: p["s"])
        e["avisos"] = _conferir(e)
        if e["tipo"] == PC:
            e["s_de"] = _de_quem(e)
        e["extremos"] = _extremos(e)
    pocos = sorted({e["poco"] for e in ensaios if e["poco"]})
    return {"documento": "petrofisica_avancada", "titulo": DOCUMENTOS["petrofisica_avancada"],
            "gerais": {"poco": pocos[0] if len(pocos) == 1 else None}, "apelidos": [], "pocos": pocos, "ensaios": ensaios}


def ler(caminho: str) -> dict:
    return ler_folhas(_folhas(caminho))


def apelidos(dados: dict) -> list[str]:
    return []


def _chave(e: dict) -> str:
    """O mesmo ensaio em dois arquivos tem a mesma chave: tipo, fluidos, rocha e os pontos, arredondados."""
    if e["tipo"] == ELETRICA:            # uma planilha escreve os fluidos ao contrário da outra, e o número de linhas muda
        return "|".join(str(x) for x in (e["phi_pct"], e["k_md"], e["a"], e["m"] and round(e["m"], 3), e["n"] and round(e["n"], 3)))
    p = sorted(e["pontos"], key=lambda q: [v if v is not None else -1 for v in q.values()])
    resumo = [len(p)] + [None if v is None else round(v, 1) for q in (p[:1] + p[-1:]) for v in q.values()]
    return "|".join(str(x) for x in ("-".join(sorted((_fase(e["deslocante"]), _fase(e["deslocado"])))), _norm(e.get("curva")),
                                     None if e["phi_pct"] is None else round(e["phi_pct"], 1), *resumo))


def itens(dados: dict) -> list[dict]:
    saida = []
    for e in dados["ensaios"]:
        extra = {k: v for k, v in e.items() if k not in ("tipo", "prof", "poco")}
        extra["chave"] = _chave(e)
        saida.append({"tipo": e["tipo"], "nome": f"{e['deslocante']} desloca {e['deslocado']}".strip() if e["deslocante"] and e["deslocado"] else None,
                      "prof_topo": e["prof"], "valor": e["m"] if e["tipo"] == ELETRICA else e["k_md"],
                      "unidade": "" if e["tipo"] == ELETRICA else "mD", "texto": e.get("metodo") or e.get("amostra"), "extra": extra})
    return saida


# ------------------------------------------------ uso em outras telas
def amn(banco, poco: str) -> dict:
    """a, m e n medidos em laboratório: do poço ou, na falta, dos outros poços da mesma bacia. `tipico` é a mediana de cada um. É só uma
    referência para a avaliação de perfis: quem escolhe é o usuário."""
    from . import dados_poco as mdp

    def ler_poco(pid):
        return [{"poco": pid, "prof": i["prof_topo"], "a": i["extra"].get("a"), "m": i["extra"].get("m"), "n": i["extra"].get("n"),
                 "phi_pct": i["extra"].get("phi_pct")} for i in mdp.itens_do_poco(banco, pid, ELETRICA) if i["extra"].get("m") is not None]
    lista, deste = ler_poco(poco), True
    if not lista:
        deste = False
        with banco.conexao() as c:
            outros = [r[0] for r in c.execute(
                "SELECT DISTINCT d.poco_id FROM dados_poco d JOIN pocos p ON p.id = d.poco_id WHERE d.tipo = ? AND p.bacia <> '' AND "
                "p.bacia = (SELECT bacia FROM pocos WHERE id = ?) ORDER BY d.poco_id", (ELETRICA, poco))]
        lista = [a for pid in outros for a in ler_poco(pid)]
    if not lista:
        return {}
    tipico = {k: (round(statistics.median(v), 2) if (v := [a[k] for a in lista if a[k] is not None]) else None) for k in ("a", "m", "n")}
    faixa = {k: ([min(v), max(v)] if (v := [a[k] for a in lista if a[k] is not None]) else None) for k in ("a", "m", "n")}
    return {"deste_poco": deste, "amostras": lista, "tipico": tipico, "faixa": faixa, "pocos": sorted({a["poco"] for a in lista})}


def csv(por_tipo: dict, poco: str) -> str:
    """Todos os pontos das curvas do poço, uma linha por ponto, com `;` e vírgula decimal."""
    def v(x):
        return "" if x is None else str(x).replace(".", ",") if isinstance(x, (int, float)) else str(x).replace(";", ",")
    linhas = [["poco", "ensaio", "profundidade_m", "fluido_que_entra", "fluido_que_sai", "k_abs_md", "porosidade_pct", "metodo", "a", "m", "n",
               "saturacao_pct", "saturacao_de", "kr_entra_pct", "kr_sai_pct", "fluxo_fracionario_pct", "pressao_capilar_psi",
               "indice_resistividade", "arquivo"]]
    for tipo in (KR, PC, ELETRICA):
        for i in por_tipo.get(tipo) or []:
            x = i["extra"]
            de = x.get("s_de", "") if tipo == PC else x["deslocante"] if tipo == KR else "Água"
            for p in x["pontos"] or [{}]:
                linhas.append([poco, tipo, i["prof_topo"], x["deslocante"], x["deslocado"], x["k_md"], x["phi_pct"], x.get("metodo"), x.get("a"),
                               x.get("m"), x.get("n"), p.get("s"), de, p.get("kr_deslocante"), p.get("kr_deslocado"), p.get("fluxo"),
                               p.get("pc_psi"), p.get("ir"), i["rel"].split("/")[-1]])
    return "\n".join(";".join(v(c) for c in ln) for ln in linhas) + "\n"
