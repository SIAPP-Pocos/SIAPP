"""Leitor de AGP: o que um AGP traz, valor por valor, com a procedência e a linha do arquivo de onde saiu.

Cada seção vira uma tabela {id, nome, colunas, linhas, nota}; cada linha tem as células, os selos (motor/origem.py) e as
respostas "de onde vem", "como foi obtido" e "onde é usado". As linhas do texto original são achadas na cópia guardada no
projeto: servem para conferir, não para calcular.
"""

from __future__ import annotations

import os
import re

from . import agp as magp
from . import nomes as mno
from . import origem as mor
from . import tempo as mte
from .banco import Banco
from .pocos import chave

CAMINHO_ESTRATIGRAFIA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                     "recursos", "estratigrafia.json")
LIMITE_LISTA = 200
MAX_COLUNAS = 200

USO_TOPO = ("Linha do topo em Perfis; unidades em Correlação e Modelagem; intervalo sugerido na avaliação de "
            "formação. Vale a fonte escolhida em Fontes e prioridade.")
USO_FICHA = "Só na ficha do poço e aqui."
USO_RW = "Referência para escolher o Rw na avaliação de formação. O SIAPP não preenche o Rw sozinho."
REGISTRO = "Registro da perfuração. O SIAPP não mudou o valor."


def listar(banco: Banco, texto: str = "") -> dict:
    """AGPs lidos, por poço: os que têm o `texto` no nome do poço, no campo ou na bacia."""
    with banco.conexao() as c:
        linhas = [dict(r) for r in c.execute(
            """SELECT poco_id, bacia, json_extract(dados, '$.cabecalho.campo') AS campo,
                      json_extract(dados, '$.cabecalho.classificacao') AS classificacao
               FROM agp WHERE dados IS NOT NULL AND coalesce(poco_id, '') != ''
               GROUP BY poco_id ORDER BY poco_id""")]
    alvo, solto = chave(texto) if texto.strip() else "", re.sub(r"[^A-Z0-9]", "", texto.upper())
    if alvo:
        def serve(x):
            nome = re.sub(r"[^A-Z0-9]", "", x["poco_id"].upper())
            return x["poco_id"] == alvo or solto in nome or solto in re.sub(
                r"[^A-Z0-9]", "", f"{x['campo'] or ''}{x['bacia'] or ''}".upper())
        linhas = [x for x in linhas if serve(x)]
    return {"total": len(linhas), "agps": [
        {"poco": x["poco_id"], "bacia": x["bacia"], "campo": (x["campo"] or "").title(),
         "classificacao": (x["classificacao"] or "").capitalize()} for x in linhas[:LIMITE_LISTA]]}


# ---------------------------------------------------------------- formato
def _n(v, casas: int = 1) -> str:
    if v is None:
        return "—"
    s = f"{v:,.{casas}f}".translate(str.maketrans(",.", ".,"))
    return re.sub(r",0+$", "", s)


def _frase(s: str | None) -> str:
    return " ".join((s or "").split()).capitalize()


def _faixa(topo, base) -> str:
    return _n(topo) if base is None else f"{_n(topo)}–{_n(base)}"


# ---------------------------------------------------------------- linhas do arquivo
_RE_NUMERO = re.compile(r"\d*\.\d+|\d+\.?")


class _Texto:
    """O arquivo original, para achar a linha de cada valor. Os números ficam num índice: a litologia tem centenas de
    linhas, e varrer o arquivo para cada uma levava segundos."""

    def __init__(self, texto: str):
        self.linhas = [x.rstrip("\r") for x in texto.split("\n")]
        self.onde: dict[float, list[int]] = {}
        for i, x in enumerate(self.linhas):
            for v in {float(n) for n in _RE_NUMERO.findall(x)}:
                self.onde.setdefault(v, []).append(i)

    def achar(self, *criterios, maximo: int = 1, de: int = 0, ate: int | None = None) -> list[dict]:
        """Linhas com todos os `criterios`: número (o valor, escrito de qualquer jeito: 300., 300.0, .1) ou padrão."""
        rx = [re.compile(c) for c in criterios if isinstance(c, str)]
        numeros = [c for c in criterios if not isinstance(c, str)]
        if None in numeros:
            return []
        fim = len(self.linhas) if ate is None else min(ate, len(self.linhas))
        if numeros:
            comuns = set.intersection(*(set(self.onde.get(float(v), ())) for v in numeros))
            candidatas = sorted(i for i in comuns if de <= i < fim)
        else:
            candidatas = range(de, fim)
        saida = []
        for i in candidatas:
            if all(r.search(self.linhas[i]) for r in rx):
                saida.append({"n": i + 1, "texto": self.linhas[i].rstrip()[:MAX_COLUNAS]})
                if len(saida) >= maximo:
                    break
        return saida

    def bloco(self, inicio: str, fim: str) -> tuple[int, int]:
        """Da linha que casa com `inicio` até a próxima que casa com `fim`."""
        a = next((i for i, x in enumerate(self.linhas) if re.search(inicio, x)), None)
        if a is None:
            return 0, 0
        return a, next((i for i in range(a + 1, len(self.linhas)) if re.search(fim, self.linhas[i])), len(self.linhas))


def _linha(celulas, valor, vem, como, usado, achadas, origem=mor.MEDIDO, aprox=False, extra=None) -> dict:
    """`extra`: outro selo na mesma linha, de uma célula com outra procedência: {"rotulo", "origem"}."""
    return {"celulas": celulas, "valor": valor, "origem": origem, "com_aproximacao": aprox, "extra": extra,
            "vem": vem, "como": como, "usado": usado, "linhas": achadas}


# ---------------------------------------------------------------- seções
def _nome(u: dict, info: dict) -> str:
    """De onde veio o nome por extenso, ou o que fazer sem ele. Só nas litoestratigráficas, as que o dicionário abrevia.
    `info`: {fontes, escolhidos, pendentes}, de `_info_nomes`."""
    if u["tip"] != "L":
        return ""
    sigla = " ".join(u["sigla"].split()).upper()
    if sigla in info["escolhidos"]:
        return f"No arquivo está “{u['sigla']}”; " + ("o nome foi escolhido por você na ficha da bacia." if
                                                      info["escolhidos"][sigla] else "você preferiu ficar com a sigla.")
    x = info["pendentes"].get(sigla)
    if x:
        return f"“{u['sigla']}” está como no arquivo. " + (
            f"O SIAPP sugere “{x['sugestao']}”, mas é uma leitura, não um nome publicado: confirme ou troque na ficha da bacia."
            if x["sugestao"] else "O SIAPP não achou o nome por extenso: escreva na ficha da bacia, se souber.")
    fonte = info["fontes"].get(sigla)
    return f"No arquivo está “{u['sigla']}”." + (f" Nome por extenso: {fonte}" if fonte else "")


def _info_nomes(banco: Banco, bacia: str) -> dict:
    return {"fontes": magp.fontes_estratigrafia(CAMINHO_ESTRATIGRAFIA),
            "escolhidos": {x["sigla"]: x["nome"] for x in mno.escolhidos(banco, bacia)},
            "pendentes": {x["sigla"]: x for x in mno.pendentes(banco, bacia, CAMINHO_ESTRATIGRAFIA)}}


def _unidade(u: dict, mesa, t: _Texto, info: dict) -> dict:
    ref = u.get("referencia")
    fonte = f" ({u['fonte']})" if u.get("fonte") else ""
    onde = " no perfil do poço" if u.get("metodo_desc") == "perfil" else ""
    como = [f"Topo escolhido pela operadora{onde}{fonte}."]
    if u.get("metodo_desc") and not onde:
        como.append(f"Método: {u['metodo_desc']}.")
    if u.get("qualidade"):
        como.append(f"Qualidade registrada: {u['qualidade']}.")
    vertical = u.get("topo_vertical")
    origem, aprox = mor.INTERPRETADO, False
    if ref == "trajetoria":
        origem = mor.CALCULADO
        como.append(f"O arquivo só traz a profundidade vertical, {_n(vertical)} m; o SIAPP passou para a medida com a "
                    "trajetória do poço.")
    elif ref == "aproximada":
        origem, aprox = mor.CALCULADO, True
        como.append(f"O arquivo só traz a profundidade vertical, {_n(vertical)} m; a medida foi estimada entre as unidades "
                    "vizinhas, que têm as duas.")
    elif ref == "vertical":
        como.append("Atenção: esta é a profundidade vertical. Faltam dados para passar à medida, a do perfil.")
    elif vertical is not None and u["topo"] is not None and abs(vertical - u["topo"]) >= 0.05:
        como.append(f"O arquivo traz também a profundidade vertical, {_n(vertical)} m; o SIAPP usa a medida, a do perfil.")
    extra = None
    if u.get("cota_origem") == "trajetoria":
        extra = {"rotulo": "Cota", "origem": mor.CALCULADO}
        como.append(f"A cota foi refeita: mesa rotativa ({_n(mesa)} m) menos a profundidade vertical, que sai da trajetória "
                    "do poço.")
    quem = re.escape(u["codigo"]) if u.get("codigo") else r"\s+".join(re.escape(x) for x in u["sigla"].split())
    achadas = t.achar(quem, vertical if vertical is not None else u["topo"])
    if vertical is not None and ref == "medida":
        achadas += [x for x in t.achar(quem, u["topo"], maximo=3) if x not in achadas]
    if _nome(u, info):
        como.append(_nome(u, info))
    nivel = magp.NIVEIS.get(u.get("nivel") or "", "")
    tabela = "“Unidades medidas”" if ref == "medida" else "de unidades"
    return _linha([f"{nivel} {u['nome']}".strip(), _n(u["topo"]), _n(u["base"]), _n(u["cota_topo"])],
                  f"topo a {_n(u['topo'])} m", f"AGP, tabela {tabela}.", " ".join(como),
                  USO_TOPO if u["tip"] == "L" else "Intervalo sugerido na avaliação de formação."
                  if u["tip"] == "C" else USO_FICHA, achadas, origem, aprox, extra)


def _salinidade(x: dict) -> tuple[str, str]:
    """(texto da célula, explicação) da salinidade de um teste ou de uma amostra."""
    bruto, mg = x.get("salinidade_arquivo"), x.get("salinidade_mg_l")
    if mg and bruto and mg != bruto:
        return f"{_n(mg, 0)} mg/L", f"O arquivo traz {_n(bruto, 3)} mg/L de NaCl × 1000; o SIAPP faz a multiplicação."
    if mg:
        return f"{_n(mg, 0)} mg/L", ("O campo do arquivo é em mg/L × 1000, mas com a multiplicação o valor passaria do máximo "
                                     "de sal que a água dissolve; o SIAPP o leu como mg/L.")
    if x.get("salinidade_ppm"):
        return f"{_n(x['salinidade_ppm'], 0)} ppm", "Lida no texto das observações do teste."
    if bruto:
        return f"{_n(bruto, 3)} (sem unidade)", "O arquivo não diz uma unidade que feche; o SIAPP mostra o número e não converte."
    return "—", "O arquivo não traz a salinidade da água recuperada."


def _sismica(d: dict, t: _Texto) -> list[dict]:
    tab = mte.do_agp(d)
    if not tab:
        return []
    volta = {n["md"]: n["twt"] for n in tab["niveis"]}
    fora = {(x["md"], x["tempo"]): x["motivo"] for x in tab["fora"]}
    saida = []
    for x in sorted((x for x in d["sismica"] if x["prof"] is not None and x["tempo"] is not None), key=lambda x: (x["prof"], x["tempo"])):
        motivo = fora.get((x["prof"], x["tempo"]))
        if motivo:
            como = "Outro valor quase igual na mesma profundidade: só um entra." if motivo == "repetido" else \
                "O tempo não cresce com a profundidade, como teria de ser: parece erro do arquivo e não é usado."
        elif not volta:
            como = f"A tabela não é usada: {tab['motivo']}."
        else:
            como = f"O arquivo não diz se o tempo é só de ida. Pela velocidade média até o fundo, o SIAPP o tomou como {mte.SENTIDOS[tab['sentido']]}" + \
                (" e dobrou." if tab["sentido"] == mte.IDA else ".") + " Dá para trocar em Documentos › Linhas sísmicas."
        saida.append(_linha([_n(x["prof"]), _n(x["tempo"]), "fora" if motivo else _n(volta.get(x["prof"]))], f"{_n(x['tempo'])} ms a {_n(x['prof'])} m",
                            "AGP, seção “Dados de referência sísmica”.", como, "Topos na linha sísmica e tempo do sismograma sintético.",
                            t.achar(x["prof"], x["tempo"])))
    return saida


def _testes(d: dict, t: _Texto) -> list[dict]:
    saida = []
    mistura = " A amostra pode ter fluido de perfuração misturado."
    for x in d.get("testes") or []:
        sal, exp = _salinidade(x)
        a, b = t.bloco(rf"(?:^\s*NUMERO\s*-\s*|NUMERO DO TESTE\s*:\s*){re.escape(x.get('numero') or '')}\s*$|"
                       rf"NUMERO DO TESTE\s*:\s*{re.escape(x.get('numero') or '')}\s", r"^\s*NUMERO\s*-|NUMERO DO TESTE\s*:")
        como = f"Resultado: {(x.get('resultado') or 'não informado').lower()}. {exp}" + (mistura if sal != "—" else "")
        if x.get("pressao_estatica"):
            como += f" Pressão estática: {_n(x['pressao_estatica'])} {x.get('pressao_unidade') or '(sem unidade)'}."
        saida.append(_linha([f"Teste {x.get('numero') or '?'}", _faixa(x.get("topo"), x.get("base")),
                             ", ".join(_frase(f) for f in x.get("fluidos") or []) or "—", sal],
                            f"salinidade {sal}" if sal != "—" else _frase(x.get("resultado")) or "sem resultado",
                            "AGP, seção “Testes de formação”.", como, USO_RW if sal != "—" else USO_FICHA,
                            # o "SALINIDADE :" sozinho é o da lama de perfuração, não o da água
                            t.achar(r"^\s*TOPO\s*:|TOPO DO TESTE|CONCENTRACAO (DA )?SALINIDADE|SAL\s*=|^\s*RESULTADO|RESULTADO TESTE",
                                    maximo=4, de=a, ate=b)))
    for x in d.get("amostras_cabo") or []:
        sal, exp = _salinidade(x)
        i = next(iter(t.achar(r"PROF\. DO TESTE", x["prof"])), None)
        saida.append(_linha(["Amostra a cabo", _n(x["prof"]), ", ".join(_frase(f) for f in x.get("fluidos") or []) or "—", sal],
                            f"salinidade {sal}" if sal != "—" else ", ".join(x.get("fluidos") or []).lower(),
                            "AGP, seção “Dados de testes (amostragem e análise)”.", exp + (mistura if sal != "—" else ""),
                            USO_RW if x.get("salinidade_mg_l") else USO_FICHA,
                            [i, *t.achar("SALINIDADE", de=i["n"], ate=i["n"] + 40)] if i else []))
    return saida


def _pressoes(d: dict, t: _Texto) -> list[dict]:
    saida = []
    for x in d.get("pressoes_cabo") or []:
        un = x.get("unidade") or ""
        i = next(iter(t.achar(r"PROF(?:UNDIDADE|\.) MEDIDA", x["prof"])), None)
        saida.append(_linha([_n(x["prof"]), _n(x.get("estatica")), _n(x.get("hidrostatica")), un or "não informada"],
                            f"{_n(x.get('estatica'))} {un}".strip() if x.get("estatica") else "sem pressão estática",
                            "AGP, seção “Dados de pré-testes”.",
                            (f"Qualidade da estática: {x['qualidade'].lower()}. " if x.get("qualidade") else "") +
                            ("O SIAPP não mudou o valor." if un else "O arquivo não diz a unidade; o SIAPP não converte."),
                            USO_FICHA, [i, *t.achar("PRESSAO ESTATICA", de=i["n"], ate=i["n"] + 40)] if i else []))
    return saida


def _corridas(d: dict, t: _Texto) -> list[dict]:
    saida = []
    for x in d.get("corridas") or []:
        if all(x.get(k) is None for k in ("rm", "rmf", "bht")):
            continue
        def res(k, tk, x=x):
            return "—" if x.get(k) is None else f"{_n(x[k], 3)} Ω·m" + (f" a {_n(x[tk])} °F" if x.get(tk) is not None else "")
        saida.append(_linha([f"Corrida {x.get('corrida') or '?'}", res("rm", "t_rm"), res("rmf", "t_rmf"),
                             "—" if x.get("bht") is None else f"{_n(x['bht'])} °F"],
                            f"Rmf {res('rmf', 't_rmf')}" if x.get("rmf") is not None
                            else f"Rm {res('rm', 't_rm')}" if x.get("bht") is None else f"{_n(x['bht'])} °F no fundo",
                            "AGP, cabeçalho dos perfis.", "Medido na perfilagem e anotado no cabeçalho. Com mais de um grupo de "
                            "perfis na corrida, a temperatura de fundo é a maior.", "Referência para escolher o Rw na avaliação.",
                            t.achar(r"RESISTIVIDADE (?:DO )?FILTRADO", x["rmf"]) if x.get("rmf") is not None
                            else t.achar(r"TEMP.*FUNDO", x.get("bht"))))
    return saida


def secoes(d: dict, texto: str, info: dict) -> list[dict]:
    """As seções com dados, na ordem da tela. `info`: de `_info_nomes`."""
    t = _Texto(texto)
    mesa = (d.get("cabecalho") or {}).get("mesa_rotativa")
    us = d.get("unidades") or []
    cols_u = ["Unidade", "Topo (m)", "Base (m)", "Cota do topo (m)"]

    def achar2(x):
        return t.achar(x.get("topo"), x.get("base"))
    todas = [
        ("unidades", "Unidades e topos", cols_u, [_unidade(u, mesa, t, info) for u in us if u["tip"] == "L"],
         "Profundidades medidas, as do perfil."),
        ("outras", "Idades, marcos e outras", cols_u, [_unidade(u, mesa, t, info) for u in us if u["tip"] != "L"], ""),
        ("zonas", "Zonas-reservatório", ["Zona", "Intervalo (m)", "Fonte"], [
            _linha([z.get("codigo") or "?", _faixa(z.get("topo"), z.get("base")), z.get("fonte") or "—"],
                   f"{_faixa(z.get('topo'), z.get('base'))} m", "AGP, seção “Zonas reservatório”.",
                   "Intervalo definido pela operadora.", "Intervalo sugerido na avaliação de formação.", achar2(z)
                   or t.achar(re.escape(z.get("codigo") or "?")), mor.INTERPRETADO) for z in d.get("zonas") or []], ""),
        ("testes", "Testes e amostras", ["Teste", "Intervalo (m)", "Recuperado", "Salinidade"], _testes(d, t), ""),
        ("pressoes", "Pressões a cabo", ["Profundidade (m)", "Estática", "Hidrostática", "Unidade"], _pressoes(d, t), ""),
        ("testemunhos", "Testemunhos", ["Número", "Intervalo (m)", "Tipo", "Recuperado"], [
            _linha([x["numero"], _faixa(x["topo"], x["base"]), _frase(x.get("tipo")),
                    "—" if x.get("recuperado_m") is None else f"{_n(x['recuperado_m'], 2)} m"],
                   f"{_faixa(x['topo'], x['base'])} m", "AGP, seção “Testemunhos”.", REGISTRO, USO_FICHA, achar2(x))
            for x in d.get("testemunhos") or []], ""),
        ("indicios", "Indícios de óleo e gás", ["Fluido", "Intervalo (m)"], [
            _linha([_frase(x.get("fluido")), _faixa(x.get("topo"), x.get("base"))],
                   f"{x.get('fluido')} em {_faixa(x.get('topo'), x.get('base'))} m", "AGP, seção “Indícios de hidrocarbonetos”.",
                   "Descrito durante a perfuração, nas amostras ou no detector de gás.", "Ficha do poço.",
                   achar2(x), mor.INTERPRETADO) for x in d.get("indicios") or []], ""),
        ("lama", "Lama e fundo do poço", ["Corrida", "Rm", "Rmf", "Temperatura de fundo"], _corridas(d, t), ""),
        ("temperatura", "Temperatura extrapolada", ["Corrida", "Temperatura", "Profundidade (m)"], [
            _linha([f"Corrida {x.get('corrida') or '?'}", f"{_n(x['temperatura_f'])} °F", _n(x.get("prof"))],
                   f"{_n(x['temperatura_f'])} °F", "AGP, seção “Temperatura extrapolada”.",
                   "Extrapolada pela operadora. Não é a leitura direta no fundo do poço.",
                   "Referência na avaliação de formação.", t.achar(x["temperatura_f"], x.get("prof")),
                   mor.INTERPRETADO) for x in d.get("temperaturas") or [] if x.get("temperatura_f") is not None], ""),
        ("sismica", "Referência sísmica", ["Profundidade (m)", "Tempo no arquivo (ms)", "Ida e volta (ms)"], _sismica(d, t), ""),
        ("revestimentos", "Revestimentos", ["Tipo", "Profundidade (m)", "Diâmetro (pol)"], [
            _linha([_frase(x.get("tipo")), _n(x.get("prof")), x.get("diametro") or "—"], f"sapata a {_n(x.get('prof'))} m",
                   "AGP, seção “Revestimentos”.", REGISTRO, "Ficha do poço.", t.achar(r"REV", x.get("prof")))
            for x in d.get("revestimentos") or []], ""),
        ("perfis", "Perfis corridos", ["Perfil", "Intervalo (m)"], [
            _linha([x.get("tipo") or "?", _faixa(x.get("topo"), x.get("base"))], f"{_faixa(x.get('topo'), x.get('base'))} m",
                   "AGP, seção “Aquisição/processamento”.", REGISTRO, USO_FICHA, t.achar(
                       re.escape(x.get("tipo") or ""), x.get("topo"), x.get("base")))
            for x in d.get("perfis") or []], ""),
        ("litologia", "Litologia", ["Rocha", "Intervalo (m)", "Descrição"], [
            _linha([_frase(x.get("rocha")), _faixa(x.get("topo"), x.get("base")), _frase(x.get("descricao")) or "—"],
                   f"{_faixa(x.get('topo'), x.get('base'))} m", "AGP, seção “Litologia”.",
                   "Descrição das amostras de calha feita pelo geólogo do poço.",
                   "Trilha de litologia em Perfis e em Correlação.",
                   t.achar(x.get("base"), re.escape((x.get("rocha") or "?").split()[0])), mor.INTERPRETADO)
            for x in d.get("litologia") or []], ""),
    ]
    return [{"id": i, "nome": nome, "colunas": cols, "linhas": linhas, "nota": nota}
            for i, nome, cols, linhas, nota in todas if linhas]


def ler(banco: Banco, pasta_projeto: str, poco: str, caminho: str = "") -> dict | None:
    """O AGP do poço (o principal, ou o de `caminho`), pronto para a tela. None se o poço não tem AGP lido."""
    gs = magp.do_poco(banco, poco)
    g = next((x for x in gs if x["caminho"] == caminho), gs[0] if gs else None)
    if g is None:
        return None
    d, c = g["dados"], g["dados"].get("cabecalho") or {}
    texto, base = "", os.path.realpath(os.path.join(pasta_projeto, "agp"))
    if g.get("arquivo_local"):
        alvo = os.path.realpath(os.path.join(pasta_projeto, *g["arquivo_local"].replace("\\", "/").split("/")))
        if alvo.startswith(base + os.sep) and os.path.isfile(alvo):
            with open(alvo, "rb") as f:
                texto = magp.decodificar(f.read())
    fatos = [("Mesa rotativa", f"{_n(c['mesa_rotativa'])} m" if c.get("mesa_rotativa") is not None else ""),
             ("Profundidade final", f"{_n(c['prof_final'])} m" if c.get("prof_final") is not None else ""),
             ("Poço", _frase(c.get("direcional"))),
             ("Resultado", _frase(c.get("reclassificacao")).rstrip("."))]
    info = _info_nomes(banco, g["bacia"])
    sem_nome = len({" ".join(u["sigla"].split()).upper() for u in d.get("unidades") or [] if u["tip"] == "L"} & set(info["pendentes"]))
    return {"poco": poco, "arquivo": g["caminho"].rsplit("/", 1)[-1], "caminho": g["caminho"],
            "arquivo_local": g.get("arquivo_local") if texto else "", "confere": g.get("confere"),
            "poco_pasta": g.get("poco_pasta"), "poco_agp": c.get("poco_agp"),
            "outros": [{"caminho": x["caminho"], "arquivo": x["caminho"].rsplit("/", 1)[-1]} for x in gs],
            "fatos": [{"rotulo": r, "valor": v} for r, v in fatos if v],
            "secoes": secoes(d, texto, info), "bacia": g["bacia"], "sem_nome": sem_nome, "nao_lidas": [x.capitalize() for x in d.get("nao_lidas") or []],
            "desconhecidas": d.get("desconhecidas") or []}
