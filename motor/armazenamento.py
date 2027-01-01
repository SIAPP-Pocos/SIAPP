"""CO₂ e hidrogênio: o que cada formação da bacia tem a favor e o que falta saber para guardar um ou outro.

Junta, formação por formação, o que o projeto já leu nos poços e põe ao lado dos limites publicados. **Não há veredito**: a
tela conta quantos critérios estão a favor, quantos pedem atenção e quantos estão sem dado, e a conclusão é da pessoa.

De onde vem cada número (em cada poço primeiro; na formação, o valor do meio entre os poços):

- **profundidade**: topo da formação, na vertical quando o poço tem arquivo direcional;
- **rocha-reservatório e rocha selante**: a litologia descrita no AGP. A espessura de reservatório é a soma das camadas de
  arenito, conglomerado e carbonato poroso. A de selo é a rocha selante que fica logo acima de uma camada de reservatório da
  formação, até a próxima rocha-reservatório: vale a melhor camada que tenha 10 m ou mais de reservatório abaixo do selo.
  Siltito, calcilutito e basalto não contam como nenhum dos dois;
- **porosidade**: plugs e ensaios de laboratório; na falta deles, a avaliação de perfis;
- **permeabilidade**: plugs e ensaios; na falta deles, o teste de formação;
- **salinidade**: água recuperada em teste ou amostra a cabo do AGP. Amostra com lama só entra quando não há outra;
- **pressão e temperatura**: as leituras dos poços levadas ao topo da formação (`motor/condicoes.py`). Sem pressão medida, ou
  quando a medida parece de reservatório já produzido, vale a coluna de água doce, marcada como aproximada. Sem temperatura
  lida na bacia, não há valor: o SIAPP não supõe.

O que a pessoa informar vale no lugar do que foi lido. Os limites publicados são de CO₂ em aquífero salino (Chadwick e outros,
2008) e de hidrogênio em meio poroso (van Rooijen e Hajibeygi, 2025); cada um pode ser mudado.
"""

from __future__ import annotations

import json
from collections import defaultdict
from statistics import median

import numpy as np

from . import avaliacao as mav
from . import condicoes as mco
from . import dados_poco as mdp
from . import economia as mec
from . import ficha_bacia as mfb
from . import ordem as mor
from . import origem as mog
from . import topos as mtp
from . import rocha_geradora as mrg
from .banco import Banco, agora

CHAVE = "armazenamento"
SEM_FUNDO = 1e6                        # o mesmo valor de rocha_geradora.unidades para "o poço parou nela"
MIN_RESERVATORIO_SOB_SELO_M = 10.0     # espessura líquida mínima de van Rooijen e Hajibeygi (2025)
MIN_RESERVATORIO_M = 10.0              # abaixo disto a formação fica recolhida na lista (a mesma espessura mínima)
MIN_LITOLOGIA = 0.5                    # parte da formação que a litologia do AGP precisa cobrir
MIN_POCOS = 3

ARENOSAS = ("ARENITO", "AREIA", "CONGLOMERADO", "ARCOSIO", "ARCOSEO")
CARBONATOS = ("CALCARENITO", "CALCIRRUDITO", "CALCIRUDITO", "DOLOMITO", "DOLOMITA", "COQUINA", "CALCARIO")
SELANTES = ("FOLHELHO", "ARGILITO", "ARGILA", "ANIDRITA", "HALITA", "GIPSITA", "GPSITA", "CARNALITA", "TAQUIDRITA", "SILVINITA", "SILVITA")

FONTES = {
    "chadwick": {"titulo": "Chadwick e outros (2008), Best Practice for the Storage of CO2 in Saline Aquifers, reproduzido em "
                           "IEAGHG 2009/10, tabela 5",
                 "endereco": "https://publications.ieaghg.org/technicalreports/2009-10%20CCS%20Site%20Selection%20and%20Characterisation%20Criteria.pdf"},
    "ieaghg": {"titulo": "IEAGHG 2009/10, CCS Site Selection and Characterisation Criteria, tabela 14",
               "endereco": "https://publications.ieaghg.org/technicalreports/2009-10%20CCS%20Site%20Selection%20and%20Characterisation%20Criteria.pdf"},
    "vanrooijen": {"titulo": "van Rooijen e Hajibeygi (2025), Site Selection for Underground Hydrogen Storage in Porous Media, Energy & Fuels",
                   "endereco": "https://doi.org/10.1021/acs.energyfuels.5c03665"},
    "goodman": {"titulo": "Goodman e outros (2011), U.S. DOE methodology for the development of geologic storage potential for carbon dioxide",
                "endereco": "https://doi.org/10.1016/j.ijggc.2011.03.010"},
}
USOS = {"co2": "CO₂", "h2": "Hidrogênio"}
# medida → (nome na tela, unidade, casas)
MEDIDAS = {
    "prof": ("Profundidade do topo", "m", 0), "res": ("Espessura de reservatório", "m", 0), "phi": ("Porosidade", "%", 1),
    "k": ("Permeabilidade", "mD", 0), "sal": ("Salinidade da água", "g/L", 0), "selo": ("Rocha selante acima", "m", 0),
    "p": ("Pressão", "bar", 0), "gp": ("Gradiente de pressão", "kPa/m", 1), "t": ("Temperatura", "°C", 0),
}
LIMITES_MEDIDA = {"prof": (1, 8000), "res": (0, 5000), "phi": (0, 50), "k": (0, 1e5), "sal": (0, 360), "selo": (0, 5000), "p": (1, 1500),
                  "t": (0, 250), "gp": (1, 40)}
INFORMAVEIS = ("prof", "res", "phi", "k", "sal", "selo", "p", "t")
# (atenção abaixo de, a favor desde, a favor até, atenção acima de): None não limita
LIMITES = {
    "co2": {"prof": (800, 1000, 2500, 2500), "res": (20, 50, None, None), "phi": (10, 20, None, None), "k": (100, 300, None, None),
            "sal": (30, 100, None, None), "selo": (20, 100, None, None), "gp": (None, None, 14, 14)},
    "h2": {"prof": (500, 1000, 1500, 2000), "res": (10, 10, None, None), "phi": (10, 10, None, None), "k": (500, 1000, None, None),
           "sal": (50, 100, None, None), "selo": (40, 100, None, None), "p": (50, 100, 150, 200), "t": (60, 80, None, None)},
}
FONTE_LIMITE = {("co2", "gp"): "ieaghg"}
PORQUE = {
    ("co2", "prof"): "Raso demais, o CO₂ fica gasoso e ocupa muito espaço. Fundo demais, a rocha costuma perder porosidade e o poço custa mais.",
    ("co2", "res"): "Camada fina recebe pouco CO₂ em cada poço.",
    ("co2", "phi"): "É o espaço onde o CO₂ fica.",
    ("co2", "k"): "Com pouca permeabilidade, a pressão sobe muito para injetar.",
    ("co2", "sal"): "Água pouco salgada pode servir a outros usos e precisa ser protegida.",
    ("co2", "selo"): "O CO₂ é mais leve que a água e sobe: a rocha de cima precisa segurar.",
    ("co2", "gp"): "Pressão já alta deixa pouca folga para injetar.",
    ("h2", "prof"): "Raso demais, cabe pouco gás. Fundo demais, comprimir e retirar custa mais.",
    ("h2", "res"): "Camada muito fina não sustenta a injeção e a retirada.",
    ("h2", "phi"): "É o espaço onde o hidrogênio fica.",
    ("h2", "k"): "O hidrogênio entra e sai várias vezes por ano, e isso pede permeabilidade alta.",
    ("h2", "sal"): "Água muito salgada atrapalha os micróbios que consomem hidrogênio.",
    ("h2", "selo"): "O hidrogênio é muito leve e escapa com facilidade: a rocha de cima precisa segurar.",
    ("h2", "p"): "Pressão baixa guarda pouco gás. Pressão alta encarece a compressão.",
    ("h2", "t"): "Reservatório quente atrapalha os micróbios que consomem hidrogênio.",
}
CONCLUSOES = {"estudar": "Vale estudar melhor", "falta": "Falta dado para decidir", "nao": "Não serve"}
SITUACOES = {"favor": "a favor", "meio": "intermediário", "atencao": "atenção", "sem": "sem dado"}
# Goodman e outros (2011): eficiência com espessura líquida e porosidade efetiva conhecidas (tabela 9) e com espessura bruta (tabela 8)
EFICIENCIA_LIQUIDA = {"clastica": (0.074, 0.14, 0.24), "dolomito": (0.16, 0.21, 0.26), "calcario": (0.10, 0.15, 0.21)}
NOME_ROCHA = {"clastica": "arenito", "dolomito": "dolomito", "calcario": "calcário"}
SAL_MIN_GOODMAN = 10.0                 # g/L


class ErroArmazenamento(ValueError):
    pass


# ------------------------------------------------------------------------------------------------ limites, valores e conclusões da pessoa
def _guardado(banco: Banco) -> dict:
    try:
        d = json.loads(banco.meta(CHAVE, "") or "{}")
    except (TypeError, ValueError):
        d = {}
    return d if isinstance(d, dict) else {}


def _dic(d: dict, *chaves) -> dict:
    for k in chaves:
        d = d.get(k) if isinstance(d, dict) else None
    return d if isinstance(d, dict) else {}


def limites(banco: Banco) -> dict:
    """{uso: {medida: [4 limites]}}: os publicados, trocados pelos da pessoa."""
    meus = _dic(_guardado(banco), "limites")
    return {u: {m: list(_dic(meus, u).get(m) or v) for m, v in ms.items()} for u, ms in LIMITES.items()}


def mudar_limite(banco: Banco, uso: str, medida: str, valores: list | None) -> dict:
    """Troca os quatro limites de um critério. `valores` None volta aos publicados."""
    if medida not in LIMITES.get(uso, {}):
        raise ErroArmazenamento("Critério desconhecido.")
    d = _guardado(banco)
    meus = d.setdefault("limites", {}).setdefault(uso, {})
    if valores is None:
        meus.pop(medida, None)
    else:
        a, b = LIMITES_MEDIDA[medida]
        vs = [None if v is None else float(v) for v in valores]
        if len(vs) != 4 or any(v is not None and not (np.isfinite(v) and a <= v <= b) for v in vs):
            raise ErroArmazenamento(f"{MEDIDAS[medida][0]}: os limites precisam ficar entre {a:g} e {b:g} {MEDIDAS[medida][1]}.")
        cheios = [v for v in vs if v is not None]
        if not cheios:
            raise ErroArmazenamento(f"{MEDIDAS[medida][0]}: escreva pelo menos um limite.")
        if cheios != sorted(cheios):
            raise ErroArmazenamento(f"{MEDIDAS[medida][0]}: os limites precisam ir do menor para o maior.")
        if vs == [None if v is None else float(v) for v in LIMITES[uso][medida]]:
            meus.pop(medida, None)
        else:
            meus[medida] = vs
    banco.definir_meta(CHAVE, json.dumps(d, ensure_ascii=False))
    return limites(banco)


def informados(banco: Banco, bacia: str) -> dict:
    return _dic(_guardado(banco), "bacias", bacia, "valores")


def conclusoes(banco: Banco, bacia: str) -> dict:
    return _dic(_guardado(banco), "bacias", bacia, "conclusoes")


def quantas_conclusoes(banco: Banco) -> int:
    return sum(len(_dic(x, "conclusoes")) for x in _dic(_guardado(banco), "bacias").values())


def _na_bacia(banco: Banco, bacia: str, parte: str, chave: str, valor: dict | None) -> None:
    d = _guardado(banco)
    p = d.setdefault("bacias", {}).setdefault(bacia, {}).setdefault(parte, {})
    if valor:
        p[chave] = valor
    else:
        p.pop(chave, None)
    banco.definir_meta(CHAVE, json.dumps(d, ensure_ascii=False))


def informar(banco: Banco, bacia: str, chave: str, valores: dict) -> dict:
    """Os valores que a pessoa quer usar nesta formação, no lugar dos lidos. Vazio volta ao que foi lido."""
    v = {}
    for k, x in valores.items():
        if k not in INFORMAVEIS:
            raise ErroArmazenamento("Medida desconhecida.")
        if x is None:
            continue
        a, b = LIMITES_MEDIDA[k]
        if not np.isfinite(x) or not a <= x <= b:
            raise ErroArmazenamento(f"{MEDIDAS[k][0]}: use um valor entre {a:g} e {b:g} {MEDIDAS[k][1]}.")
        v[k] = float(x)
    _na_bacia(banco, bacia, "valores", chave, v)
    return v


def concluir(banco: Banco, bacia: str, chave: str, co2: str, h2: str, nota: str = "", autor: str = "") -> dict | None:
    if any(c and c not in CONCLUSOES for c in (co2, h2)):
        raise ErroArmazenamento("Conclusão desconhecida.")
    nota = str(nota or "").strip()[:2000]
    c = {"co2": co2 or "", "h2": h2 or "", "nota": nota, "autor": autor, "quando": agora()} if co2 or h2 or nota else None
    _na_bacia(banco, bacia, "conclusoes", chave, c)
    return c


# ------------------------------------------------------------------------------------------------ rocha
def classe(rocha: str) -> str:
    """"areia", "carbonato", "selo" ou "" (nem reservatório nem selo)."""
    r = " ".join((rocha or "").upper().split())
    if r.startswith("CALCARIO CRISTAL"):                     # calcário cristalino: em geral fechado
        return ""
    for nome, lista in (("areia", ARENOSAS), ("carbonato", CARBONATOS), ("selo", SELANTES)):
        if any(r.startswith(x) for x in lista):
            return nome
    return ""


def camadas(litologia: list[dict]) -> list[dict]:
    """A litologia do AGP em camadas válidas, de cima para baixo: [{topo, base, classe, rocha}]."""
    saida = [{"topo": float(x["topo"]), "base": float(x["base"]), "classe": classe(x.get("rocha")), "rocha": x.get("rocha") or ""}
             for x in litologia or [] if x.get("topo") is not None and x.get("base") is not None and x["base"] > x["topo"]]
    return sorted(saida, key=lambda c: (c["topo"], c["base"]))


def rocha_da_unidade(cs: list[dict], topo: float, base: float) -> dict | None:
    """Metros de cada tipo de rocha dentro da unidade e o melhor selo sobre um reservatório dela. None: a litologia não cobre."""
    m: dict[str, float] = defaultdict(float)
    coberto = 0.0
    for c in cs:
        d = min(c["base"], base) - max(c["topo"], topo)
        if d > 0:
            m[c["classe"]] += d
            coberto += d
            if c["classe"] == "carbonato" and c["rocha"].upper().startswith("DOLOM"):
                m["dolomito"] += d
    if base <= topo or coberto < MIN_LITOLOGIA * (base - topo):
        return None
    achados = []                                             # (reservatório da unidade abaixo do selo, selo, profundidade)
    for i, c in enumerate(cs):
        if c["classe"] not in ("areia", "carbonato") or c["base"] <= topo or c["topo"] >= base:
            continue
        if i == 0 or c["topo"] - cs[i - 1]["base"] > 1.0:   # nada descrito logo acima: não se sabe o que há
            continue
        selo, j = 0.0, i - 1
        while j >= 0 and cs[j]["classe"] not in ("areia", "carbonato") and cs[j + 1]["topo"] - cs[j]["base"] <= 1.0:
            selo += cs[j]["base"] - cs[j]["topo"] if cs[j]["classe"] == "selo" else 0.0
            j -= 1
        abaixo = sum(min(x["base"], base) - max(x["topo"], topo, c["topo"]) for x in cs[i:]
                     if x["classe"] in ("areia", "carbonato") and min(x["base"], base) > max(x["topo"], topo, c["topo"]))
        achados.append((abaixo, selo, max(c["topo"], topo)))
    bons = [a for a in achados if a[0] >= MIN_RESERVATORIO_SOB_SELO_M] or achados
    melhor = max(bons, key=lambda a: (a[1], a[0]), default=None)
    return {"areia": m["areia"], "carbonato": m["carbonato"], "dolomito": m["dolomito"], "argila": m["selo"], "coberto": coberto,
            "selo": melhor[1] if melhor else None, "selo_em": melhor[2] if melhor else None}


# ------------------------------------------------------------------------------------------------ a bacia
def bacias(banco: Banco) -> list[dict]:
    """As bacias com poços que têm topos no projeto."""
    com = mtp.pocos_com_topos(banco)
    n: dict[str, int] = defaultdict(int)
    with banco.leitura() as c:
        for r in c.execute("SELECT id, bacia FROM pocos WHERE bacia <> ''"):
            if r["id"] in com:
                n[r["bacia"]] += 1
    return [{"bacia": b, "pocos": n[b]} for b in sorted(n)]


def _agua(t: dict) -> str:
    """"limpa": o AGP diz que veio água sem lama; "duvida": veio lama junto ou o arquivo não diz o fluido; "" não serve."""
    f = " ".join(t.get("fluidos") or []).upper()
    if (t.get("resultado") or "").upper().startswith("FALHO") or (f and "AGUA" not in f):
        return ""
    return "limpa" if "AGUA" in f and "LAMA" not in f else "duvida"


def _meio(x: dict) -> float | None:
    a, b = x.get("topo"), x.get("base")
    return x.get("prof") if a is None else (a + b) / 2 if b is not None and b >= a else a


class Bacia:
    """O que os poços da bacia dizem de cada formação. Montar é a parte demorada: guarde o objeto; limites, valores
    informados e conclusões são lidos na hora."""

    def __init__(self, banco: Banco, bacia: str, nomes: dict, pasta_execucoes: str = "", progresso=None):
        self.banco, self.bacia = banco, bacia
        self.leitor = mco.Leitor(banco)
        com = mtp.pocos_com_topos(banco)
        with banco.leitura() as c:
            self.pocos = [r[0] for r in c.execute("SELECT id FROM pocos WHERE bacia = ? ORDER BY id", (bacia,)) if r[0] in com]
            self.com_plug = {r[0] for r in c.execute("SELECT DISTINCT poco_id FROM dados_poco WHERE tipo IN ('plug_testemunho', "
                                                     "'perm_relativa', 'pressao_capilar', 'eletrica_testemunho', 'teste_tfr')")}
        if not self.pocos:
            raise ErroArmazenamento("Nenhum poço desta bacia tem topos de formação no projeto. Leia os AGPs dela no Acervo.")
        self.avaliados = self._avaliacoes(pasta_execucoes)
        ficha = mfb.ler(banco, bacia)
        self.linhas: list[dict] = []                         # uma por poço e trecho da unidade
        self.nome, self.nivel, colunas, contem = {}, {}, {}, set()
        for i, pid in enumerate(self.pocos):
            if progresso and i % 50 == 0:
                progresso(i, len(self.pocos))
            us = mrg.unidades(banco, pid, nomes, ficha)
            if not us:
                continue
            colunas[pid] = us
            medidas = self._medidas(pid)
            for u in us:
                self.nome.setdefault(u["chave"], u["nome"])
                self.nivel.setdefault(u["chave"], u["nivel"])
                if any(v["finura"] > u["finura"] and v["chave"] != u["chave"] and u["topo"] <= v["topo"] and v["base"] <= u["base"] for v in us):
                    contem.add(u["chave"])
                self.linhas.append(self._no_poco(pid, u, medidas))
        # grupo que se divide em formações não entra: juntaria reservatórios diferentes
        fora = {k for k in self.nome if self.nivel[k] in ("G", "S") and k in contem}
        self.linhas = [ln for ln in self.linhas if ln["chave"] not in fora]
        topos = defaultdict(list)
        for ln in self.linhas:
            topos[ln["chave"]].append(ln["topo"])
        self.ordem = [k for k in mor.ordenar(list(colunas.values()), {k: float(median(v)) for k, v in topos.items()}, ficha.get("ordem"))
                      if k in topos]
        self.lidos = [p for p in self.pocos if p in self.leitor.com_dado]
        self._gerais: dict[str, dict] = {}

    # ---------------------------------------------------------------------------------------- um poço
    def _avaliacoes(self, pasta: str) -> dict[str, list[dict]]:
        """A avaliação mais nova de cada intervalo de cada poço: [{z, phi}]."""
        saida, vistos = defaultdict(list), set()
        for reg in mav.execucoes(pasta) if pasta else []:       # da mais nova para a mais antiga
            for i in reg.get("intervalos") or []:
                k = (reg.get("poco"), i.get("topo"), i.get("base"))
                if i.get("phi_media_res") is not None and k not in vistos:
                    vistos.add(k)
                    saida[k[0]].append({"z": (i["topo"] + i["base"]) / 2, "v": 100 * i["phi_media_res"]})
        return saida

    def _medidas(self, pid: str) -> dict:
        with self.banco.leitura() as c:
            r = c.execute("SELECT json_extract(dados, '$.litologia', '$.testes', '$.amostras_cabo') FROM agp WHERE poco_id = ? AND dados "
                          "IS NOT NULL ORDER BY coalesce(confere, 1) DESC, tamanho DESC, lido_em DESC LIMIT 1", (pid,)).fetchone()
        lito, testes, cabo = json.loads(r[0]) if r and r[0] else (None, None, None)
        m = {"camadas": camadas(lito or []), "phi_lab": [], "phi_perfil": self.avaliados.get(pid, []), "k_lab": [], "k_teste": [],
             "sal_limpa": [], "sal_duvida": []}
        for t in [*(testes or []), *(cabo or [])]:
            z, sal, tipo = _meio(t), t.get("salinidade_mg_l") or t.get("salinidade_ppm"), _agua(t)
            if z is not None and sal and tipo:
                m[f"sal_{tipo}"].append({"z": z, "v": sal / 1000})
        if pid in self.com_plug:
            for i in mdp.itens_do_poco(self.banco, pid, "plug_testemunho"):
                x, z = i["extra"], i["prof_topo"]
                d = (x.get("direcao") or "").upper()
                if z is None:
                    continue
                if i["valor"] is not None and 0 < i["valor"] <= 50:
                    m["phi_lab"].append({"z": z, "v": i["valor"]})
                if x.get("permeabilidade") and (not d.startswith("V") or d.startswith("VH")):      # plug vertical mede outra direção
                    m["k_lab"].append({"z": z, "v": x["permeabilidade"]})
            vistos = set()
            for tipo in ("perm_relativa", "pressao_capilar", "eletrica_testemunho"):
                for i in mdp.itens_do_poco(self.banco, pid, tipo):
                    x, z = i["extra"], i["prof_topo"]
                    if z is None:
                        continue
                    for dest, v in (("phi_lab", x.get("phi_pct")), ("k_lab", x.get("k_md"))):
                        if v and (dest, z, v) not in vistos:               # a mesma amostra passa por mais de um ensaio
                            vistos.add((dest, z, v))
                            m[dest].append({"z": z, "v": v})
            for i in mdp.itens_do_poco(self.banco, pid, "teste_tfr"):
                v, z = i["extra"].get("permeabilidade_md"), _meio({"topo": i["prof_topo"], "base": i["prof_base"]})
                if v and z is not None:
                    m["k_teste"].append({"z": z, "v": v})
        return m

    def _vertical(self, pid: str, a: float, b: float) -> float:
        """Espessura vertical entre duas profundidades medidas."""
        if pid not in self.leitor.com_traj:
            return b - a
        va, vb = self.leitor.vertical(pid, a), self.leitor.vertical(pid, b)
        return max(0.0, vb - va) if va is not None and vb is not None else b - a

    def _no_poco(self, pid: str, u: dict, m: dict) -> dict:
        topo, base = u["topo"], u["base"]
        ln = {"poco": pid, "chave": u["chave"], "topo_md": topo, "base_md": base if base < SEM_FUNDO else None,
              "topo": self.leitor.vertical(pid, topo) or topo, "esp": None, "areia": None, "carbonato": None, "dolomito": None, "res": None,
              "selo": None, "selo_em": None}
        if ln["base_md"] is not None and base > topo:
            ln["esp"] = self._vertical(pid, topo, base)
            r = rocha_da_unidade(m["camadas"], topo, base)
            if r:
                f = ln["esp"] / (base - topo)                  # poço inclinado: a espessura medida é maior que a real
                ln |= {k: r[k] * f for k in ("areia", "carbonato", "dolomito")}
                ln |= {"res": (r["areia"] + r["carbonato"]) * f, "selo": None if r["selo"] is None else r["selo"] * f, "selo_em": r["selo_em"]}
        for k in ("phi_lab", "phi_perfil", "k_lab", "k_teste", "sal_limpa", "sal_duvida"):
            ln[k] = [x["v"] for x in m[k] if topo <= x["z"] < base]
        return ln

    # ---------------------------------------------------------------------------------------- uma formação
    def _pressao(self, pocos: list[str], linhas: list[dict], z: float) -> dict:
        """Pressão no topo da formação, da medida mais próxima ao assunto até a coluna de água doce."""
        dentro = defaultdict(list)
        for ln in linhas:
            fim = SEM_FUNDO if ln["base_md"] is None else ln["topo"] + (ln["esp"] or 0)
            for x in self.leitor.poco(ln["poco"])["pressoes"]:
                if ln["topo"] <= x["z"] < fim:
                    dentro[ln["poco"]].append(x["grad"])
        hidro = {"v": mco.P_ATM_BAR + mco.GRAD_P_AGUA_DOCE * z, "grad": mco.GRAD_P_AGUA_DOCE, "origem": mog.APROXIMADO, "n": 0, "pocos": 0,
                 "faixa": None, "fonte": "Coluna de água doce até o topo da formação (9,79 kPa/m). Não há pressão medida que sirva."}
        if dentro:
            g, n, np_ = float(median(median(v) for v in dentro.values())), sum(len(v) for v in dentro.values()), len(dentro)
            onde = "nesta formação"
        else:
            if "p" not in self._gerais:
                self._gerais["p"] = self.leitor.pressao(self.lidos) or {}
            r = self._gerais["p"]
            if not r:
                return hidro
            g, n, np_, onde = r["valor"], r["n"], r["pocos"], "na bacia, fora desta formação"
        if g < mco.GRAD_P_AGUA_DOCE:
            return {**hidro, "fonte": f"Coluna de água doce até o topo da formação (9,79 kPa/m). As pressões medidas {onde} ({n}, em {np_} "
                                      "poços) são menores que isso, sinal de reservatório já produzido, e não entraram."}
        return {"v": mco.P_ATM_BAR + g * z, "grad": g, "origem": mog.CALCULADO, "n": n, "pocos": np_, "faixa": None,
                "fonte": f"Pressões medidas {onde}, levadas ao topo dela pelo gradiente de {g * 100:.2f} kPa/m".replace(".", ",") + "."}

    def _temperatura(self, pocos: list[str], z: float) -> dict | None:
        daqui = [p for p in pocos if p in self.leitor.com_dado]
        for lista, onde in ((daqui, "nos poços que atravessam a formação"), (self.lidos, "em outros poços da bacia")):
            r = mco.em_profundidade(self.banco, lista, z, leitor=self.leitor)["temperatura"] if lista else None
            if r:
                return {"v": r["valor"], "origem": mog.CALCULADO, "n": r["n"], "pocos": r["pocos"], "faixa": r["faixa"],
                        "fonte": f"Temperaturas lidas {onde}, levadas ao topo dela por {r['gradiente']:.1f}".replace(".", ",") + " °C/km, com 25 °C no terreno."
                        + (f" {r['nota']}" if r.get("nota") else "")}
        return None

    def medidas(self, chave: str) -> dict:
        """{medida: {v, n, pocos, faixa, origem, fonte} | None} da formação, só com o que o projeto tem."""
        lns = [ln for ln in self.linhas if ln["chave"] == chave]
        if not lns:
            raise ErroArmazenamento("Esta formação não está nos poços da bacia.")
        por: dict[str, list[dict]] = defaultdict(list)
        for ln in lns:
            por[ln["poco"]].append(ln)

        def entre_pocos(campo: str, junta, fonte: str, origem: str) -> dict | None:
            vs = {p: junta([ln[campo] for ln in x if ln[campo] is not None]) for p, x in por.items()
                  if any(ln[campo] is not None for ln in x)}
            return _valor(list(vs.values()), len(vs), fonte, origem)

        def amostras(campos) -> dict | None:
            for campo, fonte, origem in campos:
                vs = {p: [v for ln in x for v in ln[campo]] for p, x in por.items()}
                vs = {p: v for p, v in vs.items() if v}
                if vs:
                    return _valor([median(v) for v in vs.values()], sum(len(v) for v in vs.values()), fonte, origem)
            return None
        lito = "Litologia descrita no AGP: soma das camadas de "
        m = {
            "prof": entre_pocos("topo", min, "Topos que valem no projeto.", mog.INTERPRETADO),
            "res": entre_pocos("res", sum, lito + "arenito, conglomerado e carbonato poroso, poço a poço.", mog.CALCULADO),
            "selo": entre_pocos("selo", max, "Litologia descrita no AGP: rocha selante logo acima do reservatório, até a próxima rocha-reservatório.",
                                mog.CALCULADO),
            "phi": amostras((("phi_lab", "Plugs e ensaios de laboratório.", mog.MEDIDO),
                             ("phi_perfil", "Avaliação de perfis feita no SIAPP, só nos trechos de reservatório.", mog.CALCULADO))),
            "k": amostras((("k_lab", "Plugs e ensaios de laboratório, com gás e na horizontal.", mog.MEDIDO),
                           ("k_teste", "Permeabilidade efetiva do teste de formação.", mog.INTERPRETADO))),
            "sal": amostras((("sal_limpa", "Água recuperada em teste de formação ou a cabo (AGP).", mog.MEDIDO),
                             ("sal_duvida", "Amostra com lama ou sem o fluido escrito no AGP: a salinidade pode ser a da lama.", mog.APROXIMADO))),
        }
        areia, carb, dolo = (sum(ln[k] or 0 for ln in lns) for k in ("areia", "carbonato", "dolomito"))
        rocha = None if areia + carb == 0 else "clastica" if areia >= carb else "dolomito" if dolo > carb / 2 else "calcario"
        return {"medidas": m, "rocha": rocha, "pct_arenito": 100 * areia / (areia + carb) if rocha else None, "pocos": len(por),
                "atravessada": sum(any(ln["esp"] is not None for ln in x) for x in por.values())}


def _valor(vs: list[float], n: int, fonte: str, origem: str) -> dict | None:
    if not vs:
        return None
    return {"v": float(median(vs)), "n": n, "pocos": len(vs), "faixa": [float(q) for q in np.percentile(vs, [10, 90])] if len(vs) >= 3 else None,
            "origem": origem, "fonte": fonte}


# ------------------------------------------------------------------------------------------------ critérios
def situacao(v: float | None, lim: list) -> str:
    if v is None:
        return "sem"
    a, b, c, d = lim
    if (a is not None and v < a) or (d is not None and v > d):
        return "atencao"
    return "favor" if (b is None or v >= b) and (c is None or v <= c) else "meio"


def estado_co2(p: float | None, t: float | None) -> str | None:
    """Supercrítico, líquido ou gás, pelo ponto crítico do CO₂."""
    if p is None or t is None:
        return None
    tc, pc = mec.CONSTANTES["co2_tc"]["valor"] - 273.15, mec.CONSTANTES["co2_pc"]["valor"]
    return "gas" if p < pc else "supercritico" if t >= tc else "liquido"


NOME_ESTADO = {"supercritico": "supercrítico (denso)", "liquido": "líquido", "gas": "gasoso"}


def _capacidade(m: dict, rocha: str | None, ro: float | None, estado: str | None) -> dict:
    """Mt de CO₂ por km² em que o reservatório existe: G = h · φ · ρ · E, com o E de Goodman para espessura líquida e porosidade
    conhecidas. Ele já desconta o que o CO₂ não consegue ocupar; o tamanho da área é da pessoa."""
    falta = [nome for k, nome in (("res", "espessura de reservatório"), ("phi", "porosidade"), ("p", "pressão"), ("t", "temperatura")) if not m[k]]
    if falta:
        return {"falta": falta}
    if estado == "gas":
        return {"falta": [], "motivo": "No topo da formação o CO₂ fica gasoso, e o método vale para CO₂ denso."}
    tipo = rocha or "clastica"
    e = EFICIENCIA_LIQUIDA[tipo]
    h, phi = m["res"]["v"], m["phi"]["v"] / 100
    r = {"falta": [], "e": list(e), "rocha": tipo, "h": h, "phi": phi, "ro": ro, "mt_km2": [h * phi * ro * x / 1000 for x in e], "avisos": []}
    if m["prof"]["v"] < 800:
        r["avisos"].append("O método foi feito para mais de 800 m de profundidade.")
    if m["sal"] and m["sal"]["v"] < SAL_MIN_GOODMAN:
        r["avisos"].append("O método foi feito para água com mais de 10 g/L de sal.")
    if rocha is None:
        r["avisos"].append("Sem litologia: a conta supõe arenito.")
    return r


def formacao(b: Bacia, chave: str, *, lims: dict | None = None, meus: dict | None = None) -> dict:
    """Tudo de uma formação: medidas (as informadas valem primeiro), critérios de cada uso, densidades e capacidade."""
    base = b.medidas(chave)
    lims = lims or limites(b.banco)
    meus = (informados(b.banco, b.bacia) if meus is None else meus).get(chave) or {}
    lidas = dict(base["medidas"])
    m = dict(lidas)

    def meu(k):
        return {"v": meus[k], "n": 0, "pocos": 0, "faixa": None, "origem": mog.INFORMADO, "fonte": "Informado por você nesta tela."}
    if "prof" in meus:
        m["prof"] = meu("prof")
    lns = [ln for ln in b.linhas if ln["chave"] == chave]
    pocos = sorted({ln["poco"] for ln in lns})
    z = m["prof"]["v"]
    lidas["p"], lidas["t"] = b._pressao(pocos, lns, z), b._temperatura(pocos, z)
    m["p"], m["t"] = lidas["p"], lidas["t"]
    m |= {k: meu(k) for k in meus if k != "prof"}
    medida = m["p"]["origem"] != mog.APROXIMADO                     # a coluna de água não diz nada sobre sobrepressão
    m["gp"] = {**m["p"], "v": (m["p"]["v"] - mco.P_ATM_BAR) / z * 100, "origem": mog.CALCULADO, "faixa": None} if medida else None
    p, t = m["p"]["v"], m["t"]["v"] if m["t"] else None
    estado = estado_co2(p, t)
    ro = {f: mec.densidade(f, p, t) for f in ("co2", "h2")} if t is not None else {}
    usos = {}
    for u in USOS:
        itens = [{"medida": k, "situacao": situacao(m[k]["v"] if m[k] else None, lims[u][k])} for k in LIMITES[u]]
        if u == "co2":
            itens.append({"medida": "estado", "situacao": {None: "sem", "supercritico": "favor", "liquido": "meio", "gas": "atencao"}[estado]})
        else:
            itens.append({"medida": "rocha", "situacao": "sem" if not base["rocha"] else "favor" if base["rocha"] == "clastica" else "atencao"})
        usos[u] = {"itens": itens, **{s: sum(i["situacao"] == s for i in itens) for s in SITUACOES}}
    lim = lims["co2"]["prof"]
    fundos = [min(ln["topo"] for ln in lns if ln["poco"] == q) for q in pocos]
    return {"chave": chave, "nome": b.nome[chave], "nivel": b.nivel[chave], "pocos": base["pocos"], "atravessada": base["atravessada"],
            "poucos": base["pocos"] < MIN_POCOS,
            "sem_reservatorio": mor.embasamento(chave) or bool(m["res"] and m["res"]["v"] < MIN_RESERVATORIO_M), "medidas": m, "lidas": lidas, "informados": meus, "rocha": base["rocha"],
            "pct_arenito": base["pct_arenito"], "estado": estado, "densidade": ro,
            "energia_h2": ro["h2"] * mec.CONSTANTES["pci_h2"]["valor"] if ro else None, "usos": usos,
            "na_profundidade": sum(situacao(x, lim) != "atencao" for x in fundos),
            "capacidade": _capacidade(m, base["rocha"], ro.get("co2"), estado),
            "conclusao": conclusoes(b.banco, b.bacia).get(chave)}


def formacoes(b: Bacia) -> dict:
    lims, meus = limites(b.banco), informados(b.banco, b.bacia)
    return {"bacia": b.bacia, "pocos": len(b.pocos), "limites": lims, "formacoes": [formacao(b, k, lims=lims, meus=meus) for k in b.ordem]}


def pocos_da_formacao(b: Bacia, chave: str) -> list[dict]:
    """Uma linha por poço e trecho, para conferir de onde saiu cada número."""
    def meio(ln, *campos):
        return next((float(median(ln[c])) for c in campos if ln[c]), None)
    return [{"poco": ln["poco"], "topo": ln["topo"], "esp": ln["esp"], "res": ln["res"], "selo": ln["selo"],
             "phi": meio(ln, "phi_lab", "phi_perfil"), "k": meio(ln, "k_lab", "k_teste"), "sal": meio(ln, "sal_limpa", "sal_duvida")}
            for ln in b.linhas if ln["chave"] == chave]


def detalhe(b: Bacia, chave: str) -> dict:
    return {**formacao(b, chave), "por_poco": pocos_da_formacao(b, chave)}


def curva_densidade(b: Bacia, fundo: float = 4000.0, passo: float = 100.0) -> dict | None:
    """Densidade do CO₂ e do H₂ com a profundidade, na pressão da água e na temperatura da bacia. None sem temperatura lida."""
    lam = b.leitor.lamina(b.lidos) or 0.0
    r = b.leitor.temperatura(b.lidos) if b.lidos else None
    if not r:
        return None
    ts, pts = mco.fundo_do_mar(25.0, lam), []
    for z in np.arange(passo, fundo + 1, passo):
        p, t = mco.P_ATM_BAR + mco.GRAD_P_AGUA_DOCE * float(z), ts + r["valor"] * max(0.0, float(z) - lam) / 1000
        pts.append([float(z), p, t, mec.densidade("co2", p, t), mec.densidade("h2", p, t), estado_co2(p, t)])
    denso = next((x[0] for x in pts if x[5] != "gas"), None)
    return {"pontos": pts, "denso_desde": denso, "gradiente": r["valor"], "pocos": r["pocos"], "terreno": ts}


# ------------------------------------------------------------------------------------------------ exportar
def csv_formacoes(r: dict) -> str:
    cab = ["formacao", "pocos", *(f"{k}_{s}" for k in ("topo_m", "reservatorio_m", "porosidade_pct", "permeabilidade_mD", "salinidade_g_L", "selo_m",
                                                      "pressao_bar", "temperatura_C") for s in ("valor", "origem", "pocos")),
           "estado_CO2", "densidade_CO2_kg_m3", "densidade_H2_kg_m3", "CO2_Mt_km2_P10", "CO2_Mt_km2_P50", "CO2_Mt_km2_P90",
           *(f"{u}_{s}" for u in USOS for s in ("a_favor", "intermediario", "atencao", "sem_dado")), "sua_conclusao_CO2", "sua_conclusao_H2", "nota"]
    linhas = []
    for f in r["formacoes"]:
        ln = [f["nome"], f["pocos"]]
        for k in ("prof", "res", "phi", "k", "sal", "selo", "p", "t"):
            x = f["medidas"][k]
            ln += [x["v"], mog.rotulo(x["origem"]), x["pocos"]] if x else [None, "sem dado", None]
        c = f["conclusao"] or {}
        ln += [NOME_ESTADO.get(f["estado"], ""), f["densidade"].get("co2"), f["densidade"].get("h2"), *(f["capacidade"].get("mt_km2") or [None] * 3),
               *(f["usos"][u][s] for u in USOS for s in SITUACOES), CONCLUSOES.get(c.get("co2"), ""), CONCLUSOES.get(c.get("h2"), ""), c.get("nota", "")]
        linhas.append(ln)
    return mrg._csv(cab, linhas)


def csv_pocos(b: Bacia) -> str:
    return mrg._csv(["formacao", "poco", "topo_vertical_m", "espessura_m", "reservatorio_m", "selo_acima_m", "porosidade_pct", "permeabilidade_mD",
                     "salinidade_g_L"],
                    ([b.nome[k], x["poco"], x["topo"], x["esp"], x["res"], x["selo"], x["phi"], x["k"], x["sal"]]
                     for k in b.ordem for x in pocos_da_formacao(b, k)))
