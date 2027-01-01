"""Profundidade, pressão e temperatura do reservatório a partir do que já foi lido nos documentos dos poços.

Serve à Viabilidade (um campo e a comparação de campos) e a quem precisar de P e T numa profundidade, para uma lista de
poços. Nada aqui inventa valor: sem leitura, a resposta é None e quem chamou decide o que supor.

- **Profundidade**: em cada poço, o meio dos intervalos da primeira fonte que tiver algum (intervalo-alvo marcado,
  canhoneado, teste de formação, fluido analisado, análise de perfis do operador, zonas do AGP); entre os poços, a mediana.
  Sem nenhum intervalo, o topo da formação que mais produziu (produção por zona da ANP), pelos topos que valem no projeto.
- **Pressão**: cada medida vira gradiente equivalente, (P − pressão na superfície) ÷ profundidade vertical. Ficam as estações
  de teste a cabo estabilizadas e as pressões estáticas dos testes de formação; no AGP, a estática extrapolada. Mediana por poço e depois entre os poços.
  Medida de poço terminado depois do início da produção pode estar depletada: só entra se não houver outra, e se mesmo assim
  não ficar abaixo da hidrostática. A conta da Viabilidade quer a pressão original, à qual o campo volta com a injeção.
- **Temperatura**: (T − temperatura na superfície) ÷ profundidade, só abaixo de 500 m. Em cada poço vale o grupo melhor:
  AGP revisto e análise de fluido; depois AGP não revisto; por último a máxima registrada, que costuma ficar abaixo da real.
  No mar, a conta começa no fundo do mar.

Profundidades na vertical, pela trajetória do poço quando existe; sem ela, a medida, limitada à vertical final do cadastro.
"""

from __future__ import annotations

import json
import os
import re
from statistics import median

import numpy as np

from . import dados_poco as mdp
from . import direcionais as mdi
from . import nomes as mno
from . import origem as mor
from . import producao as mpr
from . import pvt as mpvt
from . import temperatura as mte
from . import topos as mtp
from . import zonas as mzo
from .banco import Banco

CAMINHO_ESTRATIGRAFIA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "recursos",
                                     "estratigrafia.json")
FONTES_INTERVALO = ["marcado", "canhoneado", "teste", "fluido", "analise_perfil", "agp_zonas"]
P_ATM_BAR = 1.01325
GRAD_P_AGUA_DOCE = 0.09792             # bar/m, SLB Energy Glossary ("normal pressure"): 9,792 kPa/m
LIMITES_GRAD_P = (0.05, 0.3)           # bar/m; fora disso a pressão ou a profundidade está errada
LIMITES_GRAD_T = (5.0, 80.0)           # °C/km
PROF_MIN_PRESSAO_M = 100.0
PROF_MAX_M = 10_000.0                  # nenhum poço do cadastro chega a tanto
QUALIDADES_BOAS = ("estabilizada", "quase estável")
QUALIDADES_AGP = ("ESTABILIZADA", "PROXIMO DA ESTABILIZACAO")
PSI_BAR = 0.0689476
FUNDO_DO_MAR_C, LAMINA_FUNDA_M = 4.0, 1000.0
ORDEM_T = {"revista": 0, "agp": 1, "maxima": 2}


def fundo_do_mar(superficie_c: float, lamina_m: float | None) -> float:
    """Temperatura no fundo do mar: cai em linha reta da superfície até 4 °C a 1.000 m, e fica nisso. É aproximação."""
    if not lamina_m or lamina_m <= 0:
        return superficie_c
    return superficie_c + (FUNDO_DO_MAR_C - superficie_c) * min(1.0, lamina_m / LAMINA_FUNDA_M)


def fim_do_poco(r) -> float | None:
    """Profundidade vertical final no cadastro (sem ela, a medida). O cadastro da ANP tem erros de digitação: em Lapa há um poço
    com 528.084 m. A vertical não passa da medida nem de PROF_MAX_M. Em 4.835 poços ela vem negativa: é a cota do fundo, abaixo do
    nível do mar, e somada à altura da mesa dá a profundidade (nos poços verticais, bate com a medida)."""
    medida = r["prof_sondador"] if 0 < (r["prof_sondador"] or 0) <= PROF_MAX_M else None
    vertical = r["prof_vertical"]
    if vertical and vertical < 0:
        vertical = -vertical + (r["mesa_rotativa"] or 0)
    if vertical and 0 < vertical <= min(PROF_MAX_M, 1.05 * (medida or PROF_MAX_M)):
        return vertical
    return medida


def _n(v, casas: int = 0) -> str:
    return f"{v:,.{casas}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def _resumo(por_poco: dict[str, list[dict]], chave: str) -> dict | None:
    """Mediana por poço e depois entre os poços; a faixa (10% a 90% dos poços) só com três poços ou mais."""
    if not por_poco:
        return None
    vs = [median(x[chave] for x in xs) for xs in por_poco.values()]
    faixa = [float(v) for v in np.percentile(vs, [10, 90])] if len(vs) >= 3 else None
    return {"valor": float(median(vs)), "pocos": len(vs), "n": sum(len(x) for x in por_poco.values()), "faixa": faixa}


def _fontes(itens: list[dict], maximo: int = 4) -> str:
    t = "; ".join(x["texto"] for x in itens[:maximo])
    return t + (f"; e mais {len(itens) - maximo}" if len(itens) > maximo else "")


def _onde(i: dict) -> str:
    doc = (i.get("documento") or "").upper() or os.path.basename(i.get("rel") or "")
    return doc + (f", p. {i['pagina']}" if i.get("pagina") else "")


class Leitor:
    """O que os documentos dizem, poço a poço. Lê o cadastro uma vez e só abre os poços que têm algum dado."""

    def __init__(self, banco: Banco):
        self.banco = banco
        self._poco: dict[str, dict] = {}
        self._traj: dict[str, dict | None] = {}
        self._nomes = None
        with banco.leitura() as c:
            self.cadastro = {r["id"]: dict(r) for r in c.execute(
                "SELECT id, campo, terra_mar, lamina_agua, prof_vertical, prof_sondador, mesa_rotativa, inicio, termino, conclusao FROM pocos")}
            tipos = ("pressao_formacao", "teste_tfr", "teste_formacao", "temperatura", "canhoneado", "analise_perfil", "pvt")
            self.com_dado = {r[0] for r in c.execute(
                f"SELECT DISTINCT poco_id FROM dados_poco WHERE tipo IN ({','.join('?' * len(tipos))})", tipos)}
            self.com_dado |= {r[0] for r in c.execute("SELECT DISTINCT poco_id FROM fatos WHERE tipo = 'intervalo_alvo'")}
            self.com_dado |= {r[0] for r in c.execute("SELECT DISTINCT poco_id FROM agp WHERE dados IS NOT NULL")}
            self.com_traj = {r[0] for r in c.execute("SELECT DISTINCT poco_id FROM direcionais WHERE dados IS NOT NULL")}
        self.por_campo: dict[str, list[str]] = {}
        chaves: dict[str, str] = {}
        for pid, r in self.cadastro.items():
            if r["campo"]:
                k = chaves.setdefault(r["campo"], mpr.chave_campo(r["campo"]))
                self.por_campo.setdefault(k, []).append(pid)

    # -------------------------------------------------------------------------------------------------- um poço
    def vertical(self, pid: str, md) -> float | None:
        if md is None or md <= 0:
            return None
        if pid not in self._traj:
            self._traj[pid] = mdi.do_poco(self.banco, pid) if pid in self.com_traj else None
        t = self._traj[pid]
        if t:
            return float(mdi.posicao(t, md)[2][0])
        r = self.cadastro.get(pid)
        final = fim_do_poco(r) if r and r["prof_vertical"] else None
        return min(float(md), final) if final else float(md)

    def poco(self, pid: str) -> dict:
        """{intervalo, pressoes, temperaturas} do poço, já na vertical. As temperaturas ainda sem gradiente."""
        if pid not in self._poco:
            self._poco[pid] = {"intervalo": self._intervalo(pid), "pressoes": self._pressoes(pid),
                               "temperaturas": self._temperaturas(pid)} if pid in self.com_dado else {
                                   "intervalo": None, "pressoes": [], "temperaturas": []}
        return self._poco[pid]

    def _intervalo(self, pid: str) -> dict | None:
        for fonte in FONTES_INTERVALO:
            zs, nomes = [], []
            for i in mzo.coletar(self.banco, pid, [fonte]):
                a, b = self.vertical(pid, i["topo"]), self.vertical(pid, i["base"])
                if a and b:
                    zs.append((a + b) / 2)
                    nomes.append(f"{_n(i['topo'])} a {_n(i['base'])} m")
            if zs:
                rot = mzo.FONTES[fonte]
                return {"poco": pid, "z": float(median(zs)), "fonte": fonte,
                        "texto": f"{pid}, {rot[0].lower() + rot[1:] if not rot[:2].isupper() else rot} "
                                 f"({', '.join(nomes[:2])}{' e outros' if len(nomes) > 2 else ''})"}
        return None

    def _agp(self, pid: str) -> dict:
        """O melhor AGP do poço."""
        with self.banco.leitura() as c:
            r = c.execute("SELECT dados FROM agp WHERE poco_id = ? AND dados IS NOT NULL "
                          "ORDER BY coalesce(confere, 1) DESC, tamanho DESC, lido_em DESC LIMIT 1", (pid,)).fetchone()
        return json.loads(r[0]) if r else {}

    def _pressoes(self, pid: str) -> list[dict]:
        out = []

        def somar(md, bar, texto, doc):
            z = self.vertical(pid, md)
            if z and z >= PROF_MIN_PRESSAO_M and LIMITES_GRAD_P[0] <= (bar - P_ATM_BAR) / z <= LIMITES_GRAD_P[1]:
                out.append({"poco": pid, "z": z, "bar": bar, "grad": (bar - P_ATM_BAR) / z, "texto": f"{pid} ({doc}): {texto} a {_n(z)} m"})
        for tipo in ("pressao_formacao", "teste_tfr", "teste_formacao"):
            for i in mdp.itens_do_poco(self.banco, pid, tipo):
                x = i["extra"]
                if i["valor"] is None or (tipo == "pressao_formacao" and i["texto"] not in QUALIDADES_BOAS):
                    continue
                md = {"teste_tfr": x.get("prof_referencia") or x.get("prof_registro_medida"),
                      "teste_formacao": x.get("prof_registrador")}.get(tipo) or i["prof_topo"]
                somar(md, i["valor"] * mpvt.KGF_BAR, f"{_n(i['valor'], 1)} kgf/cm²", _onde(i))
        if out:                 # o documento original vale antes do resumo do AGP, que repetiria as mesmas medidas
            return out
        agp = self._agp(pid)
        # só a estática extrapolada, do leiaute antigo; a do registrador, no novo, pode não ter chegado à do reservatório
        for t in (agp.get("testes") or []) if agp.get("formato") != "novo" else []:
            if t.get("pressao_estatica") and t.get("pressao_unidade") == "kgf/cm2" and t.get("topo") and t.get("base"):
                somar((t["topo"] + t["base"]) / 2, t["pressao_estatica"] * mpvt.KGF_BAR,
                      f"{_n(t['pressao_estatica'], 1)} kgf/cm²", "AGP, teste de formação")
        for t in agp.get("pressoes_cabo") or []:         # sem unidade ou sem a qualidade escrita no arquivo, não entra
            if t.get("estatica") and (t.get("unidade") or "").lower() == "psi" and (t.get("qualidade") or "").upper() in QUALIDADES_AGP:
                somar(t.get("prof"), t["estatica"] * PSI_BAR, f"{_n(t['estatica'], 0)} psi", "AGP, teste a cabo")
        return out

    def _temperaturas(self, pid: str) -> list[dict]:
        out = []

        def somar(md, c, grupo, doc):
            z = self.vertical(pid, md)
            if z and z >= mte.PROF_MINIMA_M and c is not None:
                out.append({"poco": pid, "z": z, "c": float(c), "grupo": grupo,
                            "texto": f"{pid} ({doc}): {_n(c, 1)} °C a {_n(z)} m"})
        for t in self._agp(pid).get("temperaturas") or []:
            if t.get("temperatura_f") is not None:
                rev = mte.revista(t.get("metodo") or "")
                somar(t.get("prof"), mte.f_para_c(t["temperatura_f"]), "revista" if rev else "agp", "AGP")
        for i in mdp.itens_do_poco(self.banco, pid, "pvt"):
            if i["extra"].get("temp_c") is not None and i["prof_topo"] is not None:
                somar((i["prof_topo"] + (i["prof_base"] or i["prof_topo"])) / 2, i["extra"]["temp_c"], "revista", _onde(i))
        for i in mdp.itens_do_poco(self.banco, pid, "temperatura"):
            v = i["valor"]
            if v is not None and i["unidade"] in ("°F", "°C"):
                somar(i["prof_topo"], mte.f_para_c(v) if i["unidade"] == "°F" else v, "maxima", _onde(i))
        return out

    def _ano(self, pid: str) -> int | None:
        r = self.cadastro.get(pid) or {}
        m = re.search(r"(18|19|20)\d\d", str(r.get("conclusao") or r.get("termino") or r.get("inicio") or ""))
        return int(m.group()) if m else None

    # ------------------------------------------------------------------------------------------------ vários poços
    def lamina(self, pocos: list[str]) -> float | None:
        vs = [r["lamina_agua"] for r in (self.cadastro.get(p) or {} for p in pocos)
              if (r.get("terra_mar") or "").upper().startswith("M") and (r.get("lamina_agua") or 0) > 0]
        return float(median(vs)) if vs else None

    def fim(self, pocos: list[str]) -> dict | None:
        """Onde terminam os poços, segundo o cadastro: o que resta quando ninguém leu o intervalo do reservatório."""
        zs = {p: fim_do_poco(self.cadastro[p]) for p in pocos if p in self.cadastro}
        return _resumo({p: [{"z": z}] for p, z in zs.items() if z}, "z")

    def profundidade(self, pocos: list[str], campo: str | None = None) -> dict | None:
        achados = [x for x in (self.poco(p)["intervalo"] for p in pocos) if x]
        r = _resumo({x["poco"]: [x] for x in achados}, "z")
        if r:
            quantos = f"meio dos intervalos de {r['pocos']} poços (valor do meio)" if r["pocos"] > 1 else "meio dos intervalos de um poço"
            return {**r, "origem": mor.CALCULADO, "como": "intervalos", "fonte": f"{quantos}: {_fontes(achados)}"}
        return self._pelos_topos(pocos, campo) if campo else None

    def _pelos_topos(self, pocos: list[str], campo: str) -> dict | None:
        """O topo da formação que mais produziu, segundo a produção por zona da ANP."""
        with self.banco.leitura() as c:
            zonas = c.execute("SELECT zona, SUM(COALESCE(oleo_m3, 0) + COALESCE(condensado_m3, 0) + COALESCE(gas_assoc_mil_m3, 0) "
                              "+ COALESCE(gas_nassoc_mil_m3, 0)) AS oe FROM producao_zona WHERE campo = ? GROUP BY zona",
                              (mpr.chave_campo(campo),)).fetchall()
        if not zonas:
            return None
        if self._nomes is None:
            self._nomes = mno.do_projeto(self.banco, CAMINHO_ESTRATIGRAFIA)
        siglas = mtp.mapa_siglas(self._nomes)
        soma: dict[str, float] = {}
        rotulo: dict[str, str] = {}
        for r in zonas:
            nome = re.match(r"\D*", r["zona"] or "").group().strip(" -_/")
            if nome:
                k = mtp.chave_de(nome, siglas)[0]
                soma[k] = soma.get(k, 0) + (r["oe"] or 0)
                rotulo.setdefault(k, r["zona"])
        for k in sorted(soma, key=lambda x: -soma[x]):
            achados = []
            for pid in pocos:
                u = next((u for u in mtp.efetivas(self.banco, pid, self._nomes)[0]
                          if k in ((u["sigla"] or "").upper(), mtp.chave_de(u["nome"] or "", siglas)[0]) and u["topo"]), None)
                z = self.vertical(pid, u["topo"]) if u else None
                if z:
                    achados.append({"poco": pid, "z": z, "texto": f"{pid}, topo a {_n(z)} m ({u.get('fonte') or 'AGP'})"})
            r = _resumo({x["poco"]: [x] for x in achados}, "z")
            if r:
                return {**r, "origem": mor.APROXIMADO, "como": "topo", "fonte":
                        f"topo da formação que mais produz segundo a ANP (zona {rotulo[k]}), em {r['pocos']} poço(s): {_fontes(achados)}"}
        return None

    def pressao(self, pocos: list[str], ano_inicio: int | None = None) -> dict | None:
        """Gradiente de pressão equivalente (bar/m). `usar` é False quando só há medida que parece depletada."""
        todos = [x for p in pocos for x in self.poco(p)["pressoes"]]
        if not todos:
            return None
        antes = [x for x in todos if ano_inicio and (self._ano(x["poco"]) or 9999) <= ano_inicio]
        itens, nota, usar = antes or todos, None, True
        por: dict[str, list[dict]] = {}
        for x in itens:
            por.setdefault(x["poco"], []).append(x)
        r = _resumo(por, "grad")
        if not antes:
            usar = r["valor"] >= GRAD_P_AGUA_DOCE
            quando = (f"são de poços terminados depois do início da produção ({ano_inicio})" if ano_inicio
                      else "não têm como ser comparadas com o início da produção, que é desconhecido")
            nota = (f"As pressões lidas {quando}. " + ("Não estão abaixo da hidrostática, então o SIAPP usou." if usar else
                    "Estão abaixo da hidrostática, sinal de reservatório já depletado. O SIAPP não usou, porque a conta "
                    "pede a pressão original."))
        rotulo = f"{r['n']} pressões medidas em {r['pocos']} poço(s)" if r["n"] > 1 else "uma pressão medida"
        return {**r, "origem": mor.CALCULADO, "usar": usar, "nota": nota, "inicial": bool(antes),
                "fonte": f"gradiente de {rotulo}: {_fontes(itens)}"}

    def temperatura(self, pocos: list[str], superficie_c: float = mte.SUPERFICIE_C, fixa: bool = False) -> dict | None:
        """Gradiente geotérmico (°C/km) abaixo do terreno ou do fundo do mar. `fixa`: a temperatura informada já é a do fundo."""
        por: dict[str, list[dict]] = {}
        for p in pocos:
            xs = self.poco(p)["temperaturas"]
            if not xs:
                continue
            cad = self.cadastro.get(p) or {}
            lam = (cad.get("lamina_agua") or 0) if (cad.get("terra_mar") or "").upper().startswith("M") else 0
            ts = superficie_c if fixa else fundo_do_mar(superficie_c, lam)
            xs = [{**x, "grad": (x["c"] - ts) / (x["z"] - lam) * 1000} for x in xs if x["z"] - lam >= mte.PROF_MINIMA_M]
            xs = [x for x in xs if LIMITES_GRAD_T[0] <= x["grad"] <= LIMITES_GRAD_T[1]]
            if xs:
                melhor = min(ORDEM_T[x["grupo"]] for x in xs)
                por[p] = [x for x in xs if ORDEM_T[x["grupo"]] == melhor]
        r = _resumo(por, "grad")
        if not r:
            return None
        itens = [x for xs in por.values() for x in xs]
        so_maxima = all(x["grupo"] == "maxima" for x in itens)
        rotulo = f"{r['n']} temperaturas lidas em {r['pocos']} poço(s)" if r["n"] > 1 else "uma temperatura lida"
        return {**r, "origem": mor.CALCULADO, "fonte": f"gradiente de {rotulo}: {_fontes(itens)}",
                "nota": "Só há temperaturas máximas registradas durante operações no poço. A do reservatório costuma ser um pouco "
                        "maior." if so_maxima else None}

    def campo(self, nome: str, ano_inicio: int | None = None, superficie_c: float = mte.SUPERFICIE_C, fixa: bool = False) -> dict:
        """Tudo do campo, no formato que `economia.avaliar` espera em `contexto["condicoes"]`."""
        ids = sorted(self.por_campo.get(mpr.chave_campo(nome), []))
        lidos = [p for p in ids if p in self.com_dado]
        return {"profundidade": self.profundidade(ids if not lidos else lidos, nome), "pressao": self.pressao(lidos, ano_inicio),
                "temperatura": self.temperatura(lidos, superficie_c, fixa), "lamina_m": self.lamina(ids), "fim": self.fim(ids), "pocos": len(ids),
                "pocos_com_dado": len(lidos)}


def em_profundidade(banco: Banco, pocos: list[str], prof_m: float, *, superficie_c: float = mte.SUPERFICIE_C,
                    ano_inicio: int | None = None, leitor: Leitor | None = None) -> dict:
    """Pressão (bar) e temperatura (°C) a `prof_m` metros na vertical, pelo que foi lido nestes poços:
    {"pressao": {valor, gradiente, fonte, origem, faixa, usar, nota…} | None, "temperatura": {…} | None}."""
    le = leitor or Leitor(banco)
    p, t, lam = le.pressao(pocos, ano_inicio), le.temperatura(pocos, superficie_c), le.lamina(pocos) or 0.0
    if p:
        p = {**p, "gradiente": p["valor"], "valor": P_ATM_BAR + p["valor"] * prof_m,
             "faixa": [P_ATM_BAR + g * prof_m for g in p["faixa"]] if p["faixa"] else None}
    if t:
        ts, z = fundo_do_mar(superficie_c, lam), max(0.0, prof_m - lam) / 1000
        t = {**t, "gradiente": t["valor"], "valor": ts + t["valor"] * z,
             "faixa": [ts + g * z for g in t["faixa"]] if t["faixa"] else None}
    return {"pressao": p, "temperatura": t, "lamina_m": lam or None}
