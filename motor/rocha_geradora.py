"""Rocha geradora: a geoquímica de rocha de uma bacia inteira, ligada às formações pelos topos de cada poço.

De onde vem: as planilhas `GEOQUIMICA/COT_PIROLISE/GQ1_Bacia_*.xlsx` do REATE, com o COT e a pirólise (S1, S2, S3, Tmax, IH e
IO) de cada amostra. A planilha não diz a formação. O SIAPP a encontra pela profundidade, nos topos que valem para o poço
(AGP, transcrito, RFP ou calha, com as escolhas da pessoa), e fica com a **unidade mais fina** que contém a amostra: o Membro
Gomo, não a Formação Candeias inteira. Com intervalos iguais, vale o nível mais fino.

**Não há veredito.** Um corte fixo erra: no Recôncavo, 435 °C chamaria de aquecida a Pojuca, que a ANP descreve acima da
janela de geração em quase toda a bacia. O módulo entrega a distribuição, a profundidade e o tipo de amostra; os cortes são da
pessoa, e a conclusão também (`concluir`).

Fora da conta: fluidos (óleo e lama), Tmax fora de 380 a 600 °C, IH acima de 1.200 e Tmax de amostra com S2 abaixo do mínimo
escolhido (com pouco S2, o pico do Tmax não é confiável). O valor original fica guardado no banco.
"""

from __future__ import annotations

import csv
import io
import json
import os
import re
from collections import Counter, defaultdict

import numpy as np

from . import agp as magp
from . import ficha_bacia as mfb
from . import ordem as mor
from . import pocos as mpo
from . import topos as mtp
from .banco import Banco, agora
from .texto import sem_acento

PASTA_REMOTA = "/GEOQUIMICA/"
CHAVE = "rocha_geradora"
CORTES = {"cot": 1.0, "tmax": 435.0, "s2": 1.0, "tipo": ""}
LIMITES = {"cot": (0.0, 30.0), "tmax": (380.0, 600.0), "s2": (0.0, 100.0)}
TIPOS = {"": "Calha e testemunho", "calha": "Só calha", "testemunho": "Só testemunho"}
CONCLUSOES = {"quente": "Geradora e já aquecida", "fria": "Geradora, mas ainda fria", "nao": "Não é geradora"}
MEDIDAS = {"cot": ("COT típico", "%", 2), "rico": ("COT das 10% mais ricas", "%", 2),
           "ih": ("IH típico", "mg HC/g COT", 0), "tm": ("Amostras que já esquentaram", "%", 0)}
TMAX_VALIDO, IH_MAX = (380.0, 600.0), 1200.0
MIN_POCOS, MIN_TMAX, MIN_AMOSTRAS_POCO = 5, 10, 5
_FINURA = {"S": 0, "G": 0, "F": 1, "": 1, "M": 2, "C": 3}
_SEM_FUNDO = 1e6                       # unidade sem base conhecida: vai até o fim do poço
_COLUNAS = (("poco", "nome poco"), ("tipo", "tipo amostra"), ("topo", "topo amostra"), ("base", "base amostra"), ("cot", "cot"),
            ("residuo", "residuo"), ("s1", "s1"), ("s2", "s2"), ("s3", "s3"), ("tmax", "temperatura maxima"),
            ("ih", "indice de hidrogenio"), ("io", "indice de oxigenio"))
_VALORES = ("cot", "residuo", "s1", "s2", "s3", "tmax", "ih", "io")


class ErroGeradora(ValueError):
    pass


# ------------------------------------------------------------------------------------------------ planilhas do REATE
def e_da_bacia(nome: str) -> bool:
    """As planilhas da bacia inteira; as de um poço só e os temporários do Excel (~$) ficam de fora."""
    return bool(re.match(r"gq1_bacia_.+\.xlsx$", nome, re.I))


def listar(cliente) -> list[dict]:
    """As planilhas da bacia no portal. A pasta muda de grafia de uma bacia para outra (COT_PIROLISE, COT_PIROLISe)."""
    pastas = [p["caminho"] for p in cliente.listar(PASTA_REMOTA) if p["pasta"] and p["nome"].upper().startswith("COT_PIROLIS")]
    return [a for p in pastas for a in cliente.listar(p) if not a["pasta"] and e_da_bacia(a["nome"])]


def ler_planilha(caminho: str) -> list[dict]:
    """Uma linha por amostra de rocha, sem mudar os valores. O cabeçalho é achado pelo texto."""
    import openpyxl
    try:
        wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
    except Exception as e:  # noqa: BLE001 — arquivo cortado ou que não é xlsx
        raise ErroGeradora(f"Não consegui abrir a planilha {os.path.basename(caminho)}. Baixe a bacia de novo.") from e
    saida, achou = [], False
    try:
        for aba in wb.worksheets:
            onde: dict[str, int] = {}
            for linha in aba.iter_rows(values_only=True):
                if not onde:
                    titulos = [sem_acento(str(v or "")).lower().strip() for v in linha]
                    if any(t.startswith("nome poco") for t in titulos):
                        onde = {k: i for k, ini in _COLUNAS for i, t in enumerate(titulos) if t.startswith(ini)}
                        if not {"poco", "topo", "cot"} <= set(onde):
                            raise ErroGeradora(f"A planilha {os.path.basename(caminho)} não tem as colunas esperadas.")
                        achou = True
                    continue
                v = {k: linha[i] if i < len(linha) else None for k, i in onde.items()}
                nome, topo = " ".join(str(v["poco"] or "").split()), _num(v["topo"])
                if not nome or topo is None or topo < 0 or "fluido" in str(v.get("tipo") or "").lower():
                    continue
                saida.append({"poco": nome, "tipo": " ".join(str(v.get("tipo") or "").split()), "topo": topo, "base": _num(v.get("base")),
                              **{k: _num(v.get(k)) for k in _VALORES}})
    finally:
        wb.close()
    if not achou:
        raise ErroGeradora(f"A planilha {os.path.basename(caminho)} não tem as colunas esperadas.")
    return saida


def _num(v) -> float | None:
    if isinstance(v, bool) or v is None:
        return None
    try:
        n = float(v if isinstance(v, (int, float)) else str(v).strip().replace(",", "."))
    except ValueError:
        return None
    return n if np.isfinite(n) else None


def gravar(banco: Banco, bacia: str, planilhas: dict[str, list[dict]]) -> dict:
    """Troca a geoquímica da bacia pela das planilhas ({nome do arquivo: linhas}). A mesma amostra em duas planilhas entra uma vez."""
    ids = {n: mpo.resolver(banco, n) for n in {ln["poco"] for ls in planilhas.values() for ln in ls}}
    vistas, linhas, repetidas = set(), [], 0
    for arquivo, ls in sorted(planilhas.items()):
        for ln in ls:
            v = (bacia, ids[ln["poco"]], ln["poco"], ln["tipo"], ln["topo"], ln["base"], *(ln[k] for k in _VALORES))
            if v in vistas:
                repetidas += 1
                continue
            vistas.add(v)
            linhas.append((*v, arquivo))
    with banco.conexao() as c:
        c.execute("DELETE FROM geoquimica_bacia WHERE bacia = ?", (bacia,))
        c.executemany("INSERT INTO geoquimica_bacia (bacia, poco_id, poco_nome, tipo, topo, base, cot, residuo, s1, s2, s3, tmax, ih, io, "
                      "arquivo) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", linhas)
    return {"bacia": bacia, "amostras": len(linhas), "pocos": len({v[1] for v in linhas}), "repetidas": repetidas,
            "arquivos": len(planilhas)}


def bacias(banco: Banco) -> list[dict]:
    with banco.leitura() as c:
        return [dict(r) for r in c.execute("""SELECT bacia, count(*) AS amostras, count(DISTINCT poco_id) AS pocos FROM geoquimica_bacia
                                              GROUP BY bacia ORDER BY bacia""")]


# ------------------------------------------------------------------------------------------------ cortes e conclusões
def _guardado(banco: Banco) -> dict:
    try:
        d = json.loads(banco.meta(CHAVE, "") or "{}")
    except (TypeError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def _da_bacia(banco: Banco, bacia: str) -> dict:
    d = _guardado(banco).get(bacia)
    d = d if isinstance(d, dict) else {}
    cortes = d.get("cortes") if isinstance(d.get("cortes"), dict) else {}
    return {"cortes": {k: cortes.get(k, v) for k, v in CORTES.items()},
            "conclusoes": d.get("conclusoes") if isinstance(d.get("conclusoes"), dict) else {}}


def cortes(banco: Banco, bacia: str) -> dict:
    return _da_bacia(banco, bacia)["cortes"]


def conclusoes(banco: Banco, bacia: str) -> dict:
    return _da_bacia(banco, bacia)["conclusoes"]


def _guardar(banco: Banco, bacia: str, d: dict) -> None:
    banco.definir_meta(CHAVE, json.dumps({**_guardado(banco), bacia: d}, ensure_ascii=False))


def mudar_cortes(banco: Banco, bacia: str, novos: dict | None) -> dict:
    """Os cortes da bacia, que valem na tabela, no mapa, na ficha e em Perfis. None volta aos sugeridos."""
    d = _da_bacia(banco, bacia)
    if novos is None:
        d["cortes"] = dict(CORTES)
    else:
        if novos.get("tipo", "") not in TIPOS:
            raise ErroGeradora("Tipo de amostra desconhecido.")
        nomes = {"cot": "O limite de COT", "tmax": "O limite de Tmax", "s2": "O S2 mínimo"}
        for k, (a, b) in LIMITES.items():
            v = novos.get(k)
            if not isinstance(v, (int, float)) or isinstance(v, bool) or not a <= v <= b:
                raise ErroGeradora(f"{nomes[k]} precisa ficar entre {a:g} e {b:g}.")
            d["cortes"][k] = float(v)
        d["cortes"]["tipo"] = novos.get("tipo", "")
    _guardar(banco, bacia, d)
    return d["cortes"]


def concluir(banco: Banco, bacia: str, chave: str, conclusao: str, nota: str = "", autor: str = "") -> dict:
    """A conclusão da pessoa sobre uma formação da bacia. Sem conclusão e sem nota, apaga."""
    if conclusao and conclusao not in CONCLUSOES:
        raise ErroGeradora("Conclusão desconhecida.")
    d, nota = _da_bacia(banco, bacia), str(nota or "").strip()[:2000]
    if conclusao or nota:
        d["conclusoes"][chave] = {"conclusao": conclusao, "nota": nota, "autor": autor, "quando": agora()}
    else:
        d["conclusoes"].pop(chave, None)
    _guardar(banco, bacia, d)
    return d["conclusoes"]


# ------------------------------------------------------------------------------------------------ formação de cada amostra
def unidades(banco: Banco, pid: str, nomes: dict, ficha: dict | None = None) -> list[dict]:
    """As unidades de rocha que valem no poço, de todos os níveis: [{chave, nome, nivel, finura, topo, base}], de cima para
    baixo, a mais larga antes das de dentro dela. `ficha`: a ficha da bacia, que junta nomes e tira o que não é formação."""
    efetivas = mtp.efetivas(banco, pid, nomes)[0]
    siglas = mtp.mapa_siglas(nomes)

    def chave(u):
        s = (u["sigla"] or "").upper()
        return s if s in nomes else siglas.get(mtp.nome_e_nivel(u["nome"])[0], mtp.nome_e_nivel(u["nome"])[0])
    us = [{"chave": chave(u), "nome": u["nome"], "nivel": u["nivel"] or "", "topo": u["topo"], "base": u["base"],
           "caminho": u.get("caminho")} for u in efetivas if u["topo"] is not None]
    # a escolha do topo guarda só a primeira vez de cada unidade; no AGP, a que se repete (falha, intercalação) volta aqui
    do_agp = {(u["chave"], u["caminho"]) for u in us}
    ja = {(u["chave"], u["topo"]) for u in us}
    from . import secao as msc
    for bruta in magp.unidades_do_poco(banco, pid):
        u = msc._normalizar(bruta, nomes)
        if u["tip"] == "L" and u["topo"] is not None and (chave(u), u["caminho"]) in do_agp and (chave(u), u["topo"]) not in ja:
            us.append({"chave": chave(u), "nome": u["nome"], "nivel": u["nivel"] or "", "topo": u["topo"], "base": u["base"]})
    f = ficha or {}
    fora, juntar = set(f.get("fora") or []), f.get("juntar") or {}
    saida = []
    for u in us:
        if u["chave"] in fora:
            continue
        j = juntar.get(u["chave"])
        saida.append({"chave": j["em"] if j else u["chave"], "nome": j["nome"] if j else u["nome"], "nivel": u["nivel"],
                      "finura": _FINURA.get(u["nivel"], 1), "topo": float(u["topo"]), "base": u["base"]})
    for u in saida:                              # sem base (o poço parou nela): até o próximo topo do mesmo nível, ou o fim da unidade em volta
        if u["base"] is None or u["base"] < u["topo"]:
            abaixo = [v["topo"] for v in saida if v["topo"] > u["topo"] and v["finura"] <= u["finura"]]
            em_volta = [v["base"] for v in saida if v["finura"] < u["finura"] and v["base"] is not None and v["topo"] <= u["topo"] < v["base"]]
            u["base"] = min(abaixo + em_volta, default=_SEM_FUNDO)
        u["base"] = float(u["base"])
    return sorted(saida, key=lambda u: (u["topo"], u["finura"], -u["base"]))


def unidade_em(us: list[dict], z: float) -> dict | None:
    """A unidade mais fina que contém a profundidade: o menor intervalo e, com intervalos iguais, o nível mais fino."""
    dentro = [u for u in us if u["topo"] <= z < u["base"]]
    return min(dentro, key=lambda u: (u["base"] - u["topo"], -u["finura"])) if dentro else None


def _valida(a: dict, cts: dict) -> dict:
    """A amostra como entra na conta: valor impossível vira None, e o Tmax só vale com S2 suficiente."""
    tm = a["tmax"] if a["tmax"] is not None and TMAX_VALIDO[0] <= a["tmax"] <= TMAX_VALIDO[1] else None
    return {"z": a["topo"] if a["base"] is None or a["base"] < a["topo"] else (a["topo"] + a["base"]) / 2,
            "testemunho": "testemunho" in (a["tipo"] or "").lower(), "tipo": a["tipo"],
            "cot": a["cot"] if a["cot"] is not None and 0 <= a["cot"] <= 100 else None, "s1": a["s1"], "s2": a["s2"], "s3": a["s3"],
            "tmax": tm, "tmax_fora": a["tmax"] is not None and tm is None, "tmax_vale": tm is not None and (a["s2"] or 0) >= cts["s2"],
            "ih": a["ih"] if a["ih"] is not None and 0 <= a["ih"] <= IH_MAX else None, "io": a["io"]}


def _passa(a: dict, tipo: str) -> bool:
    return not tipo or a["testemunho"] == (tipo == "testemunho")


class Bacia:
    """A geoquímica de uma bacia ligada às formações. A ligação é a parte demorada: guarde o objeto e troque só os cortes."""

    def __init__(self, banco: Banco, bacia: str, nomes: dict):
        self.banco, self.bacia, self.nomes = banco, bacia, nomes
        self.ficha = mfb.ler(banco, bacia)
        with banco.leitura() as c:
            brutas = [dict(r) for r in c.execute("SELECT * FROM geoquimica_bacia WHERE bacia = ? ORDER BY poco_id, topo, id", (bacia,))]
            cad = {r["id"]: dict(r) for r in c.execute(
                """SELECT id, lat, lon, campo, prof_sondador FROM pocos WHERE id IN
                   (SELECT DISTINCT poco_id FROM geoquimica_bacia WHERE bacia = ?)""", (bacia,))}
        if not brutas:
            raise ErroGeradora("Esta bacia ainda não tem geoquímica no projeto. Baixe-a primeiro.")
        por_poco: dict[str, list] = defaultdict(list)
        for a in brutas:
            por_poco[a["poco_id"]].append(a)
        com_topos = mtp.pocos_com_topos(banco)
        self.pocos, self.colunas, self.nome, self.nivel = {}, {}, {}, {}
        dentro_de = set()                        # unidades que contêm outra mais fina: a linha delas é o que sobra
        topos = defaultdict(list)
        for pid, ams in por_poco.items():
            us = unidades(banco, pid, nomes, self.ficha) if pid in com_topos else []
            for a in ams:
                u = unidade_em(us, _valida(a, CORTES)["z"])
                a["chave"] = u["chave"] if u else None
            for u in us:
                self.nome.setdefault(u["chave"], u["nome"])
                self.nivel.setdefault(u["chave"], u["nivel"])
                topos[u["chave"]].append(u["topo"])
                if any(v["finura"] > u["finura"] and v["chave"] != u["chave"] and u["topo"] <= v["topo"] and v["base"] <= u["base"]
                       for v in us):
                    dentro_de.add(u["chave"])
            self.pocos[pid] = {"nome": ams[0]["poco_nome"], "amostras": ams, "topos": bool(us), **{
                k: (cad.get(pid) or {}).get(k) for k in ("lat", "lon", "campo", "prof_sondador")}}
            self.colunas[pid] = us
        self.larga = dentro_de
        mediana = {c: float(np.median(v)) for c, v in topos.items()}
        self.ordem = mor.ordenar(list(self.colunas.values()), mediana, self.ficha.get("ordem"))

    def rotulo(self, chave: str) -> str:
        """O nome na tela; a formação que tem membros no projeto fica com o resto: "Candeias (sem membro)"."""
        resto = {"G": " (sem formação)", "S": " (sem formação)"}.get(self.nivel[chave], " (sem membro)")
        return self.nome[chave] + (resto if chave in self.larga else "")

    def amostras(self, cts: dict, chave: str | None = None) -> list[dict]:
        """As amostras do tipo escolhido, de uma formação ou de todas, já sem os valores impossíveis."""
        saida = []
        for pid, p in self.pocos.items():
            for a in p["amostras"]:
                if chave is not None and a["chave"] != chave:
                    continue
                v = _valida(a, cts)
                if _passa(v, cts["tipo"]):
                    saida.append({**v, "poco": pid, "chave": a["chave"]})
        return saida


def _q(v: list, p: float) -> float | None:
    return float(np.quantile(v, p)) if v else None


def resumo(ams: list[dict], cts: dict) -> dict:
    """As contas de um grupo de amostras. Porcentagens de 0 a 100; None quando não há medida."""
    cot = [a["cot"] for a in ams if a["cot"] is not None]
    ih = [a["ih"] for a in ams if a["ih"] is not None]
    tm = [a for a in ams if a["tmax_vale"]]
    acima = [a for a in tm if a["tmax"] >= cts["tmax"]]
    ricas = sum(v >= cts["cot"] for v in cot)
    return {"n": len(ams), "pocos": len({a["poco"] for a in ams}), "n_cot": len(cot), "cot": _q(cot, 0.5), "cot_p10": _q(cot, 0.1),
            "rico": _q(cot, 0.9), "n_cot_acima": ricas, "cot_acima": 100 * ricas / len(cot) if cot else None,
            "n_ih": len(ih), "ih": _q(ih, 0.5), "n_tm": len(tm), "n_tm_acima": len(acima), "tmax": _q([a["tmax"] for a in tm], 0.5),
            "tm": 100 * len(acima) / len(tm) if tm else None}


def formacoes(b: Bacia) -> dict:
    """A tabela da bacia, da formação de cima para a de baixo, e o que ficou de fora dela."""
    cts = cortes(b.banco, b.bacia)
    todas = b.amostras(cts)
    grupos = defaultdict(list)
    for a in todas:
        grupos[a["chave"]].append(a)
    concl = conclusoes(b.banco, b.bacia)
    linhas = [{"chave": c, "nome": b.rotulo(c), "nivel": b.nivel[c], "poucos": r["pocos"] < MIN_POCOS, "conclusao": concl.get(c), **r}
              for c in b.ordem if c in grupos for r in [resumo(grupos[c], cts)]]
    sem = Counter("sem_topos" if not b.pocos[a["poco"]]["topos"] else "fora_dos_topos" for a in grupos.get(None, []))
    return {"bacia": b.bacia, "cortes": cts, "formacoes": linhas, "amostras": len(todas), "pocos": len({a["poco"] for a in todas}),
            "sem_topos": sem["sem_topos"], "fora_dos_topos": sem["fora_dos_topos"],
            "pocos_sem_topos": sorted(p for p, d in b.pocos.items() if not d["topos"]),
            "tmax_fora": sum(a["tmax_fora"] for a in todas), "tmax_s2": sum(a["tmax"] is not None and not a["tmax_vale"] for a in todas)}


def _conferir_chave(b: Bacia, chave: str) -> None:
    if chave not in b.nome:
        raise ErroGeradora("Esta formação não está nos poços da bacia.")


def detalhe(b: Bacia, chave: str, publicado: dict | None = None) -> dict:
    """Uma formação: as contas, os pontos dos gráficos e a que profundidade o Tmax passa do corte."""
    _conferir_chave(b, chave)
    cts = cortes(b.banco, b.bacia)
    ams = b.amostras(cts, chave)
    acima = [a["z"] for a in ams if a["tmax_vale"] and a["tmax"] >= cts["tmax"]]
    abaixo = [a["z"] for a in ams if a["tmax_vale"] and a["tmax"] < cts["tmax"]]
    te = [a["cot"] for a in ams if a["testemunho"] and a["cot"] is not None]
    return {"chave": chave, "nome": b.rotulo(chave), "cortes": cts, **resumo(ams, cts),
            "prof_acima": [_q(acima, 0.1), _q(acima, 0.5), _q(acima, 0.9)] if acima else None,
            "prof_abaixo": [_q(abaixo, 0.1), _q(abaixo, 0.5), _q(abaixo, 0.9)] if abaixo else None,
            "n_testemunho": len(te), "cot_testemunho": _q(te, 0.5),
            "pontos": [[a["poco"], round(a["z"], 1), int(a["testemunho"]), a["tmax"], a["ih"]] for a in ams if a["tmax_vale"]],
            "conclusao": conclusoes(b.banco, b.bacia).get(chave), "publicado": da_literatura(publicado, b.bacia, b.nome[chave])}


def da_literatura(recurso: dict | None, bacia: str, nome: str) -> dict | None:
    """O texto conferido de recursos/geradoras.json para a unidade, com o documento de onde saiu."""
    alvo = mfb.normal(nome)
    for u in (recurso or {}).get("unidades") or []:
        if u["bacia"] == bacia and mfb.normal(u["unidade"]) == alvo:
            f = recurso["fontes"][u["fonte"]]
            return {"texto": u["texto"], "titulo": f["titulo"], "endereco": f["endereco"]}
    return None


def mapa(b: Bacia, chave: str, medida: str = "cot", minimo: int = MIN_AMOSTRAS_POCO) -> dict:
    """Um valor por poço para a formação. Poço com menos medidas que o mínimo vem com `valor` None: aparece vazado."""
    _conferir_chave(b, chave)
    if medida not in MEDIDAS:
        raise ErroGeradora("Medida desconhecida.")
    if not 1 <= minimo <= 1000:
        raise ErroGeradora("O mínimo de amostras por poço precisa ficar entre 1 e 1.000.")
    cts, grupos = cortes(b.banco, b.bacia), defaultdict(list)
    for a in b.amostras(cts, chave):
        grupos[a["poco"]].append(a)
    n_de = {"cot": "n_cot", "rico": "n_cot", "ih": "n_ih", "tm": "n_tm"}[medida]
    pocos, sem_lugar = [], 0
    for pid, ams in grupos.items():
        p, r = b.pocos[pid], resumo(ams, cts)
        if p["lat"] is None or p["lon"] is None:
            sem_lugar += 1
            continue
        medidas = r[n_de]
        pocos.append({"poco": pid, "lat": p["lat"], "lon": p["lon"], "campo": p["campo"], "medidas": medidas,
                      "valor": r[medida] if medidas >= minimo else None, **{k: r[k] for k in ("n", "cot", "rico", "ih", "tmax", "tm", "n_tm")}})
    nome, unidade, casas = MEDIDAS[medida]
    return {"bacia": b.bacia, "chave": chave, "nome": b.rotulo(chave), "medida": medida, "rotulo": nome, "unidade": unidade, "casas": casas,
            "minimo": minimo, "cortes": cts, "sem_lugar": sem_lugar, "conclusao": conclusoes(b.banco, b.bacia).get(chave), "pocos": pocos}


# ------------------------------------------------------------------------------------------------ um poço
def tem(banco: Banco, pid: str) -> bool:
    with banco.leitura() as c:
        return c.execute("SELECT 1 FROM geoquimica_bacia WHERE poco_id = ? LIMIT 1", (pid,)).fetchone() is not None


def do_poco(banco: Banco, pid: str, nomes: dict) -> dict | None:
    """As amostras de um poço em profundidade, a coluna de formações e as contas por formação. None se não tem geoquímica."""
    with banco.leitura() as c:
        brutas = [dict(r) for r in c.execute("SELECT * FROM geoquimica_bacia WHERE poco_id = ? ORDER BY topo, id", (pid,))]
    if not brutas:
        return None
    bacia = brutas[0]["bacia"]
    cts, concl = cortes(banco, bacia), conclusoes(banco, bacia)
    us = unidades(banco, pid, nomes, mfb.ler(banco, bacia))
    nome = {u["chave"]: u["nome"] for u in us}
    ams = []
    for a in brutas:
        v = _valida(a, cts)
        if _passa(v, cts["tipo"]):
            u = unidade_em(us, v["z"])
            ams.append({**v, "poco": pid, "chave": u["chave"] if u else None, "formacao": u["nome"] if u else None})
    grupos: dict = {}
    for a in ams:
        grupos.setdefault(a["chave"], []).append(a)
    return {"poco": pid, "bacia": bacia, "cortes": cts, "topos": bool(us), "coluna": coluna(us, max((a["z"] for a in ams), default=0.0)),
            "conclusoes": CONCLUSOES, "sem_formacao": len(grupos.get(None, [])), "tmax_fora": sum(a["tmax_fora"] for a in ams),
            "formacoes": [{"chave": c, "nome": nome[c], "conclusao": concl.get(c), **resumo(g, cts)} for c, g in grupos.items() if c],
            "amostras": [{k: a[k] for k in ("z", "testemunho", "tipo", "cot", "s1", "s2", "s3", "tmax", "tmax_vale", "ih", "io", "formacao")}
                         for a in ams]}


def coluna(us: list[dict], fundo: float) -> list[dict]:
    """As unidades de um poço numa coluna só, sem sobrepor: em cada trecho, a mais fina."""
    fim = max([fundo, *(u["base"] for u in us if u["base"] < _SEM_FUNDO), *(u["topo"] for u in us)], default=0.0)
    limites = sorted({min(v, fim) for u in us for v in (u["topo"], u["base"])})
    saida: list[dict] = []
    for a, b in zip(limites, limites[1:]):
        u = unidade_em(us, (a + b) / 2)
        if u is None:
            continue
        if saida and saida[-1]["chave"] == u["chave"] and saida[-1]["base"] == a:
            saida[-1]["base"] = b
        else:
            saida.append({"chave": u["chave"], "nome": u["nome"], "topo": a, "base": b})
    return saida


# ------------------------------------------------------------------------------------------------ exportar
def _csv(cab: list[str], linhas) -> str:
    def br(v):
        return "" if v is None else f"{v:.4f}".rstrip("0").rstrip(".").replace(".", ",") if isinstance(v, float) else v
    saida = io.StringIO()
    w = csv.writer(saida, delimiter=";", lineterminator="\n")
    w.writerow(cab)
    w.writerows([br(v) for v in ln] for ln in linhas)
    return saida.getvalue()


def csv_formacoes(r: dict) -> str:
    c = r["cortes"]
    return _csv(["formacao", "pocos", "amostras", "COT_mediana_pct", "COT_10pct_mais_pobres_ate", "COT_10pct_mais_ricas_desde",
                 f"pct_COT_desde_{c['cot']:g}", "IH_mediana", "medidas_Tmax", "Tmax_mediana_C", f"pct_Tmax_desde_{c['tmax']:g}",
                 "sua_conclusao", "nota"],
                ([f["nome"], f["pocos"], f["n"], f["cot"], f["cot_p10"], f["rico"], f["cot_acima"], f["ih"], f["n_tm"], f["tmax"], f["tm"],
                  CONCLUSOES.get((f["conclusao"] or {}).get("conclusao"), ""), (f["conclusao"] or {}).get("nota", "")] for f in r["formacoes"]))


def csv_amostras(b: Bacia) -> str:
    """Toda amostra da bacia, com os valores como vieram e a formação que o SIAPP encontrou."""
    return _csv(["poco", "formacao", "tipo_amostra", "topo_m", "base_m", "COT_pct", "residuo_pct", "S1", "S2", "S3", "Tmax_C", "IH", "IO", "arquivo"],
                ([a["poco_id"], b.nome.get(a["chave"], ""), a["tipo"], *(a[k] for k in ("topo", "base", *_VALORES)), a["arquivo"]]
                 for p in b.pocos.values() for a in p["amostras"]))
