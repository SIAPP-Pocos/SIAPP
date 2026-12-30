"""Leitor do AGP — "Dados Gerais de Poços" da ANP (ANP/SDT/BDEP).

O AGP é um texto de largura fixa (~20–160 KB) que acompanha boa parte dos poços
no REATE, na pasta `AGP` ou `Arquivo_geral_de_poco` (`<poço>_agp.txt`). Traz, já
interpretados pela operadora:

- cabeçalho do poço (bacia, campo, coordenadas, mesa rotativa, profundidade final…);
- **unidades verticalizadas**: topos e bases de formações, membros, grupos, marcos;
- **zonas-reservatório** (poços de desenvolvimento);
- revestimentos, intervalos tamponados, indícios de hidrocarbonetos;
- **cabeçalho de cada corrida de perfilagem**: resistividade da lama, do filtrado e
  do reboco com as temperaturas, temperatura de fundo, salinidade;
- temperatura extrapolada e gradiente geotérmico (°F/m);
- testes de formação (intervalo, resultado, observações).

Há **dois leiautes**, ambos lidos aqui:

- *antigo* (`<poço>_agp.txt`): seções "UNID.VERTICALIZADAS -", "PERFIS: REGISTRO DE
  CABECALHO DE PERFIS"…, unidades com código de 6 dígitos;
- *novo* do BDEP (`<poço>_dados.txt`, poços perfurados a partir de ~2000; às vezes com um
  `_cabecalho.txt` só com a perfilagem): "PREFIXO ANP", unidades separadas em
  litoestratigráficas, cronoestratigráficas, sequências, discordâncias e marcos, sem código
  numérico; "PERFILAGEM DADOS GERAIS" por corrida; "LITOLOGIA INTERPRETADA".

Formato conferido em 16/10/2026 em AGPs da Potiguar (cat. 1 e 3, os dois leiautes),
Alagoas (cat. 7) e Recôncavo. Linha que não tem a forma esperada é ignorada — nunca inventada. As
temperaturas do AGP estão em **°F** (o próprio arquivo rotula o gradiente em GRAU F/M).

Os nomes das unidades vêm abreviados (JANDAI, ACU, BARITI…) com um código numérico
de 6 dígitos; o nome por extenso, quando conhecido, vem de recursos/estratigrafia.json.
"""

from __future__ import annotations

import json
import os
import re

from . import direcionais as mdi
from .banco import Banco, agora
from .pocos import chave

CODIFICACOES = ("utf-8", "cp1252", "latin-1")

# Títulos de seção, como aparecem no arquivo (com ou sem traço no fim)
SECOES = {
    "revestimentos": r"REVESTIMENTOS\s+-",
    "tampoes": r"INTERVALOS TAMPONEADOS\s+-",
    "unidades": r"UNID\.VERTICALIZADAS\s+-",
    "unidades_medidas": r"UNIDADES MEDIDAS\s+-",
    "indicios": r"INDICIOS DE HIDROCARBONETOS\s+-",
    "falhas": r"FALHAS\s+-",
    "zonas": r"ZONAS RESERVATORIO",
    "perfis_cabecalho": r"PERFIS:\s*REGISTRO DE CABECALHO DE PERFIS",
    "perfis_aquisicao": r"PERFIS:\s*AQUISICAO/PROCESSAMENTO",
    "temperatura": r"PERFIS:\s*REGISTRO DE DADOS DE TEMPERATURA EXTRAPOLADA",
    "cabo_geral": r"PERFIS:\s*DADOS GERAIS DE TESTE A CABO",
    "cabo_pressoes": r"PERFIS:\s*DADOS DE PRE-TESTES",
    "cabo_amostras": r"PERFIS:\s*DADOS DE TESTES \(AMOSTRAGEM",
    "cabo_interpretacao": r"PERFIS:\s*DADOS DE TESTE A CABO \(INTERPRETACAO",
    "sismica": r"PERFIS:\s*DADOS DE REFERENCIA SISMICA",
    "perdas": r"PERDAS DE CIRCULACAO\s+-",
    "objetivos": r"OBJETIVOS E RESULTADOS\s+-",
    "testemunhos": r"TESTEMUNHOS\s+-",
    "amostras_laterais": r"PERFIS:\s*REGISTRO DE AMOSTRA LATERAL",
    "cabo_observacoes": r"PERFIS:\s*REGISTRO DE OBSERVACOES DE TESTE",
    "testes": r"TESTES DE FORMACAO\s*-",
    "litologia": r"LITOLOGIA\s+-",
    "rochas": r"RESUMO DAS ROCHAS ENCONTRADAS NO POCO",
}
_RE_SECAO = re.compile("|".join(f"(?P<{k}>{v})" for k, v in SECOES.items()))
_RE_CADA_SECAO = {k: re.compile(v) for k, v in SECOES.items()}      # uma busca por título: 20× mais rápido que a junta
# Seções que o SIAPP conhece mas ainda não lê: a ficha diz que elas existem no arquivo
NAO_LIDAS = {"tampoes": "intervalos tamponados", "falhas": "falhas",
             "perdas": "perdas de circulação", "objetivos": "objetivos e resultados",
             "amostras_laterais": "amostras laterais", "cabo_observacoes": "observações do teste a cabo",
             "cabo_interpretacao": "interpretação do teste a cabo"}
NUM = r"(?:-?\d+(?:\.\d*)?|-?\.\d+)"
_PROF_COTA = rf"(?P<{{n}}>{NUM})\s*\(\s*(?P<{{n}}_cota>{NUM})\s*\)"

# Dicionários que o próprio AGP traz no fim ("DICIONARIO DE CODIGOS"), conferidos em 16/10/2026
TIPOS_UNIDADE = {
    "L": "unidade litoestratigráfica", "D": "discordância", "C": "unidade cronoestratigráfica",
    "E": "unidade cronoestratigráfica especial", "S": "unidade crono-sísmica", "M": "marco (camada-chave)",
    "N": "nanofóssil", "P": "palinologia/chitinozoa/acritarca", "O": "ostracodes", "F": "foraminífero",
    "X": "zona estéril/não avaliada", "T": "ambiente deposicional", "G": "dinoflagelados",
}
QUALIDADES = {"B": "bom", "R": "regular", "Q": "questionável", "I": "inferido", "X": "dado não revisto"}
METODOS = {
    "A": "perfil", "B": "litologia", "C": "sísmica", "D": "paleontologia", "E": "perfil e litologia",
    "F": "perfil e sísmica", "G": "perfil e paleontologia", "H": "paleontologia e litologia",
    "I": "paleontologia e sísmica", "J": "perfil, litologia e paleontologia", "K": "perfil, litologia e sísmica",
    "L": "perfil, litologia, paleontologia e sísmica", "X": "dado não revisto", "Z": "informação não existente",
}
NIVEIS = {"F": "Formação", "M": "Membro", "G": "Grupo", "S": "Supergrupo", "C": "Camadas"}
# leiaute novo: o tipo da unidade vem da seção, não de uma coluna
TIPOS_UNIDADE["Q"] = "sequência estratigráfica"
SECOES_UNIDADES_NOVO = {"UNIDADES LITOESTRATIGRAFICAS": "L", "UNIDADES CRONOESTRATIGRAFICAS": "C",
                        "SEQUENCIAS ESTRATIGRAFICAS": "Q", "DISCORDANCIAS": "D", "MARCOS ESTRATIGRAFICOS": "M"}
# muda quando a leitura muda: AGPs lidos por um leitor mais antigo são relidos da cópia local
VERSAO_LEITOR = 4
# de onde saiu a profundidade medida da unidade (campo `referencia`)
ORIGEM_PROFUNDIDADE = {"medida": "tabela medida do AGP", "trajetoria": "vertical do AGP, convertida pela trajetória",
                       "aproximada": "aproximada, entre unidades vizinhas do AGP", "vertical": "vertical (sem conversão)"}


class ErroAGP(ValueError):
    pass


def decodificar(dados: bytes) -> str:
    for cod in CODIFICACOES:
        try:
            return dados.decode(cod)
        except UnicodeDecodeError:
            continue
    return dados.decode("latin-1", "replace")


def eh_agp(nome: str, pasta: str = "") -> bool:
    n = nome.lower()
    if not n.endswith(".txt"):
        return False
    return "_agp" in n or pasta.replace(" ", "_").lower().split("/")[-1] in ("agp", "arquivo_geral_de_poco")


def _num(s):
    if s is None:
        return None
    s = str(s).strip().replace(",", ".")
    if s in ("", "-", "."):
        return None
    try:
        return float(s)
    except ValueError:
        return None


# ================================================================ seções
def secoes(texto: str) -> dict[str, list[str]]:
    """Fatia o texto pelas seções conhecidas. A mesma seção pode aparecer mais
    de uma vez (cabeçalho de perfis tem continuação): as linhas se somam."""
    marcas = sorted((m.start(), k) for k, rx in _RE_CADA_SECAO.items() for m in rx.finditer(texto))
    saida: dict[str, list[str]] = {"cabecalho": texto[:marcas[0][0] if marcas else len(texto)].splitlines()}
    for k, (ini, nome) in enumerate(marcas):
        fim = marcas[k + 1][0] if k + 1 < len(marcas) else len(texto)
        saida.setdefault(nome, []).extend(texto[ini:fim].splitlines())
    return saida


_RE_CHAVE_VALOR = re.compile(r"^\s?(?P<k1>[A-ZÇ][A-ZÇ0-9 .\/?()&]{1,18}?)\s*:\s?(?P<v1>.*?)"
                             r"(?:\s{2,}(?P<k2>[A-ZÇ][A-ZÇ0-9 .\/?()&]{1,18}?)\s*:\s*(?P<v2>.*?))?\s*$")


def cabecalho(linhas: list[str]) -> dict:
    cab = {}
    for ln in linhas:
        m = _RE_CHAVE_VALOR.match(ln)
        if not m:
            continue
        for k, v in ((m["k1"], m["v1"]), (m["k2"], m["v2"])):
            if k:
                k = " ".join(k.split())
                v = " ".join((v or "").split())
                if k not in cab or not cab[k]:
                    cab[k] = v
    poco = cab.get("POÇO") or cab.get("POCO") or ""
    lat = _num((cab.get("LATITUDE") or "").split("(")[0])
    lon = _num((cab.get("LONGITUDE") or "").split("(")[0])
    return {
        "poco_agp": poco, "poco_id": chave(poco) if poco else "",
        "bacia": cab.get("BACIA", ""), "campo": cab.get("CAMPO", ""), "datum": cab.get("DATUM", ""),
        "lat": lat, "lon": lon, "estado": cab.get("ESTADO", ""), "municipio": cab.get("MUNICIPIO", ""),
        "mesa_rotativa": _num(cab.get("MESA ROTATIVA")), "bap": _num(cab.get("B.A.P")),
        "prof_final": _num(cab.get("P.F.SONDADOR")), "maior_prof": _num(cab.get("MAIOR PROF.")),
        "formacao_pf": cab.get("FORMACAO P.F.", ""), "classificacao": cab.get("CLASSIFICACAO", ""),
        "reclassificacao": cab.get("RECLASSIFICACAO", ""), "direcional": cab.get("DIRECIONAL?", ""),
        "terra_mar": cab.get("TERRA / MAR", ""), "inicio": cab.get("INICIO", ""), "termino": cab.get("TERMINO", ""),
        "operadora": cab.get("EMPR. OPER.1/2", ""), "nome": cab.get("NOME", ""),
        "campos": cab,
    }


_RE_UNIDADE = re.compile(
    rf"^ (?P<tip>[A-Z])\s+(?P<ql>[A-Z])\s+(?P<nome>\S.{{0,9}}?)\s+(?P<codigo>\d{{6}})\s+"
    rf"(?P<topo>{NUM})\s*\(\s*(?P<cota_topo>{NUM})\s*\)(?P<resto>.*)$")
_RE_DATA_FIM = re.compile(r"(\d\d/\d\d/\d{4})\s*$")


def unidades(linhas: list[str], estratigrafia: dict | None = None) -> list[dict]:
    est = estratigrafia or {}
    saida = []
    for ln in linhas:
        m = _RE_UNIDADE.match(ln)
        if not m:
            continue
        resto = m["resto"]
        base = re.search(rf"(?P<base>{NUM})\s*\(\s*(?P<cota>{NUM})\s*\)", resto)
        desc_topo = (resto[:base.start()] if base else resto[:30]).strip()
        data = _RE_DATA_FIM.search(resto)
        cauda = resto[base.end():] if base else resto[30:]
        if data:
            cauda = cauda[:cauda.rfind(data.group(1))]
        # depois da base: descrição da base, método (1 letra), tempo, fonte
        mt = re.match(r"\s*(?P<desc>[A-Z][A-Z. ]*?[A-Z.])?\s+(?P<met>[A-Z])\s+(?P<tempo>\d{4})?\s*(?P<fonte>.*?)\s*$",
                      cauda)
        nome = m["nome"].strip()
        nv = re.match(r"^([FMGSC])\s+(\S.*)$", nome) if m["tip"] == "L" else None
        sigla = " ".join((nv.group(2) if nv else nome).split())
        conhecido = est.get(m["codigo"]) or est.get(sigla.upper())
        saida.append({
            "tip": m["tip"], "ql": m["ql"], "nivel": nv.group(1) if nv else "",
            "tipo_desc": TIPOS_UNIDADE.get(m["tip"], ""), "qualidade": QUALIDADES.get(m["ql"], ""),
            "sigla": sigla, "codigo": m["codigo"], "nome": conhecido or sigla,
            "topo": _num(m["topo"]), "cota_topo": _num(m["cota_topo"]),
            "desc_topo": " ".join(desc_topo.split()) if desc_topo and not re.fullmatch(NUM, desc_topo) else "",
            "base": _num(base["base"]) if base else None, "cota_base": _num(base["cota"]) if base else None,
            "desc_base": (mt["desc"] or "") if mt else "",
            "metodo": mt["met"] if mt else "", "metodo_desc": METODOS.get(mt["met"], "") if mt else "",
            "fonte": " ".join((mt["fonte"] if mt else "").split()),
            "data": data.group(1) if data else "",
        })
    return saida


_RE_MEDIDA = re.compile(rf"^ (?P<tip>[A-Z])\s+[A-Z]\s+(?:[A-Z]\s+)?\S.*?\s(?P<codigo>\d{{6}})\s+(?P<topo>{NUM})(?P<resto>.*)$")


def unidades_medidas(linhas: list[str]) -> list[dict]:
    """Tabela UNIDADES MEDIDAS: as mesmas unidades, com topo e base em profundidade medida."""
    saida = []
    for ln in linhas:
        m = _RE_MEDIDA.match(ln)
        if m:
            # depois do topo: descrição (sem algarismos), a base (com ponto decimal), afastamentos inteiros
            b = re.match(r"\D*?(\d*\.\d+|\d+\.)(?=\s|$)", m["resto"])
            saida.append({"tip": m["tip"], "codigo": m["codigo"], "topo": _num(m["topo"]),
                          "base": _num(b.group(1)) if b else None})
    return saida


def aplicar_medidas(us: list[dict], medidas: list[dict]) -> list[dict]:
    """Topo e base passam a ser a profundidade MEDIDA, a mesma dos perfis.

    O AGP antigo só está em profundidade vertical na tabela UNID.VERTICALIZADAS quando traz também a tabela
    UNIDADES MEDIDAS; sem ela, os valores já são medidos, apesar do título (conferido com a litologia e a
    trajetória em poços direcionais de quatro bacias, 23/12/2026). O valor vertical fica em `topo_vertical` /
    `base_vertical`. `referencia` diz de onde saiu a profundidade medida: "medida" (escrita no arquivo),
    "aproximada" (unidade fora da tabela medida, interpolada entre as que estão nas duas) ou "vertical" (sem
    conversão possível só com o arquivo; a trajetória resolve na consulta)."""
    if not medidas:
        return us
    por: dict = {}
    for m in medidas:
        por.setdefault((m["tip"], m["codigo"]), []).append(m)
    quantas: dict = {}
    for u in us:
        quantas[(u["tip"], u["codigo"])] = quantas.get((u["tip"], u["codigo"]), 0) + 1
    vez: dict = {}
    pontos: dict[float, float] = {}        # vertical → medida, das unidades que estão nas duas tabelas
    for u in us:
        k = (u["tip"], u["codigo"])
        pares, i = por.get(k, []), vez.get(k, 0)
        vez[k] = i + 1
        u["topo_vertical"], u["base_vertical"], u["referencia"] = u["topo"], u["base"], "vertical"
        # unidade repetida (falha): só casa se as duas tabelas a trazem o mesmo número de vezes
        if len(pares) != quantas[k] or pares[i]["topo"] is None or u["topo"] is None or pares[i]["topo"] < u["topo"] - 1.5:
            continue
        u["topo"], u["base"], u["referencia"] = pares[i]["topo"], pares[i]["base"], "medida"
        for v, m in ((u["topo_vertical"], u["topo"]), (u["base_vertical"], u["base"])):
            if v is not None and m is not None:
                pontos.setdefault(v, m)
    escada = {"tvd": sorted(pontos)}
    escada["md"] = [pontos[v] for v in escada["tvd"]]
    for u in us:
        if u["referencia"] != "vertical" or u["topo"] is None or not pontos:
            continue
        t = pontos.get(u["topo"], mdi.vertical_para_medida(escada, u["topo"]))
        if t is None:
            continue
        exata = u["topo"] in pontos and (u["base"] is None or u["base"] in pontos)
        b = pontos.get(u["base"], mdi.vertical_para_medida(escada, u["base"]))
        u["topo"], u["base"] = round(t, 1), round(b, 1) if b is not None else None
        u["referencia"] = "medida" if exata else "aproximada"
    return us


_RE_ZONA = re.compile(rf"^ (?P<codigo>\d+/\S+|\S+)\s{{2,}}(?P<fonte>\S.*?)\s{{2,}}"
                      rf"(?P<topo>{NUM})\s*\(\s*(?P<cota_topo>{NUM})\s*\)\s*(?P<ql>[A-Z]?)\s*"
                      rf"(?P<base>{NUM})\s*\(\s*(?P<cota_base>{NUM})\s*\)")


def zonas(linhas: list[str]) -> list[dict]:
    saida = []
    for ln in linhas:
        m = _RE_ZONA.match(ln)
        if m and not m["codigo"].startswith("COD"):
            saida.append({"codigo": m["codigo"], "fonte": " ".join(m["fonte"].split()),
                          "topo": _num(m["topo"]), "cota_topo": _num(m["cota_topo"]),
                          "base": _num(m["base"]), "cota_base": _num(m["cota_base"])})
    return saida


_RE_REVEST = re.compile(rf"^\s+(?P<tipo>REV\.\s?\S.*?)\s{{2,}}(?P<prof>{NUM})\s*\(\s*(?P<cota>{NUM})\s*\)\s+"
                        rf"(?P<diam>\d[\d /]*?)\s{{2,}}(?P<rec>.*?)\s*$")


def revestimentos(linhas: list[str]) -> list[dict]:
    saida = []
    for ln in linhas:
        m = _RE_REVEST.match(ln)
        if m:
            saida.append({"tipo": " ".join(m["tipo"].split()), "prof": _num(m["prof"]),
                          "cota": _num(m["cota"]), "diametro": " ".join(m["diam"].split()),
                          "recuperacao": " ".join(m["rec"].split())})
    return saida


_RE_INDICIO = re.compile(rf"^\s+(?P<tipo>[A-Z])\s+(?P<origem>[A-Z])\s+(?P<amostra>[A-Z])\s+"
                         rf"(?P<topo>{NUM})\s*\(\s*(?P<cota_topo>{NUM})\s*\)"
                         rf"(?:\s+(?P<base>{NUM})\s*\(\s*(?P<cota_base>{NUM})\s*\))?(?P<resto>.*)$")
TIPOS_INDICIO = {"O": "óleo", "G": "gás"}


def indicios(linhas: list[str]) -> list[dict]:
    saida = []
    for ln in linhas:
        m = _RE_INDICIO.match(ln)
        if m:
            saida.append({"tipo": m["tipo"], "fluido": TIPOS_INDICIO.get(m["tipo"], m["tipo"]),
                          "origem": m["origem"], "amostra": m["amostra"],
                          "topo": _num(m["topo"]), "base": _num(m["base"]),
                          "descricao": " ".join(m["resto"].replace("/", " ").split())})
    return saida


_CAMPOS_CORRIDA = {
    "NUMERO CORRIDA": "corrida", "GRUPO PERFIS COMBINADOS": "grupo", "PROF. ALCANCADA": "prof_alcancada",
    "PROF. DA SAPATA": "prof_sapata", "DENSIDADE LAMA": "densidade_lama", "COMPANHIA PERF.": "companhia",
    "RESISTIVIDADE LAMA": "rm", "TEMPERATURA LAMA": "t_rm", "RESISTIVIDADE FILTRADO": "rmf",
    "TEMPERATURA FILTRADO": "t_rmf", "RESISTIVIDADE REBOCO": "rmc", "TEMPERATURA REBOCO": "t_rmc",
    "TEMPERATURA FUNDO POCO": "bht", "TEMP. FUNDO MAR/BAP": "t_superficie", "SALINIDADE LAMA": "salinidade_lama",
    "PH LAMA": "ph_lama",
}
_NUMERICOS = {"prof_alcancada", "prof_sapata", "densidade_lama", "rm", "t_rm", "rmf", "t_rmf", "rmc", "t_rmc",
              "bht", "t_superficie", "salinidade_lama", "ph_lama"}
_RE_KV = re.compile(r"(?P<k>[A-Z][A-Z. /]*?[A-Z.]):\s*(?P<v>.*?)(?=\s{2,}[A-Z][A-Z. /]*?[A-Z.]:|\s*$)")


def corridas(linhas: list[str]) -> list[dict]:
    """Cabeçalho de cada corrida de perfilagem. Temperaturas em °F."""
    blocos, atual = [], None
    for ln in linhas:
        if "NUMERO CORRIDA:" in ln:
            atual = {}
            blocos.append(atual)
        if atual is None:
            continue
        for m in _RE_KV.finditer(ln):
            k = " ".join(m["k"].split())
            if k in _CAMPOS_CORRIDA:
                v = " ".join(m["v"].split())
                campo = _CAMPOS_CORRIDA[k]
                if campo in ("prof_alcancada", "prof_sapata"):
                    v = v.split("(")[0]
                atual[campo] = _num(v) if campo in _NUMERICOS else v
        t = re.search(r"TIPO LAMA\s+(\S.*?)\s{2,}PH LAMA", ln)
        if t:
            atual["tipo_lama"] = " ".join(t.group(1).split())
        d = re.search(r"DATA DE INICIO\s+(\d\d/\d\d/\d{4})", ln)
        if d:
            atual["data"] = d.group(1)
    uteis = [b for b in blocos if any(b.get(k) is not None for k in ("rm", "rmf", "bht", "prof_alcancada"))]
    # o AGP repete a corrida para cada grupo de perfis combinados: uma por (corrida, dados)
    vistos, saida = set(), []
    for b in uteis:
        chave_ = (b.get("corrida"), b.get("rm"), b.get("rmf"), b.get("bht"), b.get("prof_alcancada"))
        if chave_ not in vistos:
            vistos.add(chave_)
            saida.append(b)
    return saida


_RE_TEMP = re.compile(rf"^\s+(?P<corrida>\d+)\s+(?P<metodo>\S.*?)\s{{2,}}(?P<temp>{NUM})\s+"
                      rf"(?P<prof>{NUM})\s*\(\s*(?P<cota>{NUM})\s*\)\s+(?P<grad>{NUM})")


def temperaturas(linhas: list[str]) -> list[dict]:
    """Temperatura extrapolada (°F) por corrida e gradiente geotérmico (°F/m)."""
    saida = []
    for ln in linhas:
        m = _RE_TEMP.match(ln)
        if m:
            saida.append({"corrida": m["corrida"], "metodo": " ".join(m["metodo"].split()),
                          "temperatura_f": _num(m["temp"]), "prof": _num(m["prof"]), "gradiente_f_m": _num(m["grad"])})
    return saida


_RE_SISMICA = re.compile(rf"^\s+(?:\d+\s+)?(?:\w+\s+)?(?:[A-Z]\s+)?(?P<prof>{NUM})\s*\(\s*(?P<cota>{NUM})\s*\)\s+(?P<tempo>{NUM})\s*$")


def referencia_sismica(linhas: list[str]) -> list[dict]:
    """DADOS DE REFERENCIA SISMICA: a tabela de profundidade e tempo da sísmica de poço, como está no arquivo. O arquivo não diz se o tempo é
    só de ida ou de ida e volta, e traz tempos errados: quem confere é motor/tempo.py. Os dois leiautes têm as mesmas colunas."""
    saida = []
    for ln in linhas:
        m = _RE_SISMICA.match(ln)
        if m:
            saida.append({"prof": _num(m["prof"]), "cota": _num(m["cota"]), "tempo": _num(m["tempo"])})
    return saida


_RE_AQUIS = re.compile(rf"^\s+(?P<cod>\d{{3}})\s+(?P<gr>\d+)\s+(?P<tipo>\S+?)\s.*?"
                       rf"(?P<topo>{NUM})\s*\(\s*{NUM}\s*\)\s*(?P<base>{NUM})\s*\(\s*{NUM}\s*\)")


def perfis_corridos(linhas: list[str]) -> list[dict]:
    saida = []
    for ln in linhas:
        m = _RE_AQUIS.match(ln)
        if m:
            saida.append({"codigo": m["cod"], "tipo": m["tipo"].rstrip("/\\"),
                          "topo": _num(m["topo"]), "base": _num(m["base"])})
    return saida


_RE_LITO = re.compile(rf"^\s+(?:(?P<topo>{NUM})\s*\(\s*{NUM}\s*\)\s+)?(?P<base>{NUM})\s*\(\s*{NUM}\s*\)\s+"
                      rf"(?P<cod>\d+)\s+(?P<rocha>[A-ZÇÃÕÁÉÍÓÚ][A-ZÇÃÕÁÉÍÓÚ/ -]*?)(?:\s{{2,}}(?P<resto>\S.*?))?\s*$")


def litologia(linhas: list[str]) -> list[dict]:
    """Litologia descrita (amostras de calha), em camadas contínuas: cada linha traz
    a base; o topo é a base da anterior. É o gabarito para conferir o Vsh do GR."""
    saida, topo = [], None
    for ln in linhas:
        m = _RE_LITO.match(ln)
        if not m:
            continue
        t = _num(m["topo"]) if m["topo"] else topo
        b = _num(m["base"])
        partes = (m["resto"] or "").split()
        saida.append({"topo": t, "base": b, "codigo": m["cod"], "rocha": " ".join(m["rocha"].split()),
                      "descricao": " ".join(partes)})
        topo = b
    return saida


SATURACAO_NACL_MG_L = 360_000      # acima disto não é água com sal dissolvido


def salinidade_mg_l(valor: float | None) -> float | None:
    """O campo do AGP é em "mg/l de NaCl × 1000", mas parte dos arquivos traz o valor já em mg/l (18150, 13200):
    o que passaria da saturação do sal com o × 1000 é lido como mg/l; o que nem assim cabe não é usado."""
    if valor is None or valor <= 0:
        return None
    v = valor * 1000 if valor * 1000 <= SATURACAO_NACL_MG_L else valor
    return round(v, 1) if v <= SATURACAO_NACL_MG_L else None


def _campo_num(bloco: str, rotulo: str):
    """(número, unidade) de "ROTULO : 3057.6 psi"; (None, "") se vazio."""
    m = re.search(rotulo + rf"[ ]*:[ ]*({NUM})(?:[ ]*(psi|kgf/cm2|KGF/CM2))?", bloco)
    return (_num(m.group(1)), (m.group(2) or "").lower()) if m else (None, "")


def _campo_txt(bloco: str, rotulo: str) -> str:
    m = re.search(rotulo + r"[ ]*:[ ]?(.*?)(?=\s{2,}[%A-Z][^:\n]{1,40}:|\n|$)", bloco)
    return " ".join(m.group(1).split()) if m else ""


def _salinidade(bruto: float | None, unidade: bool = True) -> dict:
    """`salinidade_mg_l` e o número como está no arquivo. Sem unidade escrita, não há conversão."""
    return {"salinidade_mg_l": salinidade_mg_l(bruto) if unidade else None, "salinidade_arquivo": bruto or None}


def _fluidos(achados: list[str]) -> list[str]:
    limpos = (" ".join(f.split()) for f in achados)
    return list(dict.fromkeys(f for f in limpos if f != "SEM" and not f.endswith(":")))


def testes(linhas: list[str]) -> list[dict]:
    """Testes de formação: intervalo, data, tipo, resultado, temperatura, fluido recuperado, pressão estática
    extrapolada e a salinidade da água (campo próprio ou, na falta dele, o texto das observações)."""
    texto = "\n".join(linhas)
    saida = []
    for bloco in re.split(r"\n\s*NUMERO\s*-\s*", texto)[1:]:
        def campo(rotulo, b=bloco):
            m = re.search(rotulo + r"\s*:\s*(.*?)(?:\s{2,}[A-Z][A-Z .]+:|\n|$)", b)
            return " ".join(m.group(1).split()) if m else ""
        topo = re.search(rf"TOPO\s*:\s*({NUM})\s*M", bloco)
        base = re.search(rf"BASE\s*:\s*({NUM})\s*M", bloco)
        obs = re.search(r"\*+ OBSERVACOES \*+\n(.*?)(?:\n\s*\*{4}|\Z)", bloco, re.S)
        obs_txt = " ".join(re.sub(r"^\s*[A-Z]\s", "", l) for l in obs.group(1).splitlines()) if obs else ""
        sal = re.search(r"SAL(?:INIDADE)?\s*=?\s*([\d.,]+)\s*PPM", obs_txt, re.I)
        fluidos = _fluidos(re.findall(r"FLUIDO RECUPERADO[ ]*:[ ]*(\S.*?)(?:\s{2,}|\n|$)", bloco))
        temp = campo(r"TEMP\. MAX\. TESTE")
        pe, pe_un = _campo_num(bloco, r"PRESSAO ESTATICA EXTRAPOLADA")
        saida.append({
            "numero": bloco.split("\n", 1)[0].strip(), "data": campo("DATA"), "tipo": campo("TIPO"),
            "topo": _num(topo.group(1)) if topo else None, "base": _num(base.group(1)) if base else None,
            "temp_max": temp if temp[:1].isdigit() else "", "resultado": campo("RESULTADO"),
            "objetivo": campo("OBJETIVO"), "observacoes": " ".join(obs_txt.split()),
            "salinidade_ppm": _num(sal.group(1).replace(".", "").replace(",", "")) if sal else None,
            **_salinidade(_campo_num(bloco, r"CONCENTRACAO SALINIDADE DA AMOSTRA")[0]), "rw_75f": _campo_num(bloco, r"RW A 75 F")[0] or None,
            "fluidos": fluidos,
            "pressao_estatica": pe or None, "pressao_unidade": pe_un if pe else "",
        })
    return saida


_RE_TESTEMUNHO = re.compile(rf"^\s+(?P<tipo>[A-Z].*?)\s{{2,}}(?P<n>\d+)\s+(?P<topo>{NUM})\s*\(\s*{NUM}\s*\)\s+"
                            rf"(?P<base>{NUM})\s*\(\s*{NUM}\s*\)(?:\s+(?P<rec>\d*\.\d+))?")   # sem o recuperado, vem o indicador (inteiro)


def testemunhos(linhas: list[str]) -> list[dict]:
    """Testemunhos cortados: número, topo, base e metros recuperados."""
    saida = []
    for ln in linhas:
        m = _RE_TESTEMUNHO.match(ln)
        if m:
            saida.append({"numero": m["n"], "tipo": " ".join(m["tipo"].split()).replace(" )", ")"), "topo": _num(m["topo"]),
                          "base": _num(m["base"]), "recuperado_m": _num(m["rec"])})
    return saida


def _blocos_cabo(linhas: list[str]) -> list[str]:
    return re.split(r"(?m)^\s*(?=TIPO DE PERFIL\b)", "\n".join(linhas))[1:]


def pressoes_cabo(linhas: list[str]) -> list[dict]:
    """Pré-testes do teste a cabo (os dois leiautes): profundidade medida e pressões. O leiaute antigo não
    escreve a unidade (`unidade` vazia): o SIAPP não a supõe."""
    saida = []
    for b in _blocos_cabo(linhas):
        prof = _campo_num(b, r"PROF(?:UNDIDADE|\.) MEDIDA")[0]
        est, un = _campo_num(b, r"PRESSAO ESTATICA")
        hid, un2 = _campo_num(b, r"PRESSAO HIDROST(?:ATICA)?")
        if prof is None or (not est and not hid):
            continue
        saida.append({"prof": prof, "estatica": est or None, "hidrostatica": hid or None, "unidade": un or un2,
                      "corrida": _campo_txt(b, r"NUMERO DA (?:CORRIDA|PERFILAGEM)"),
                      "numero": _campo_txt(b, r"NUM(?:ERO DO|\.) PRE-TESTE"),
                      "qualidade": _campo_txt(b, r"QUAL(?:\. DA|IDADE) ESTATICA")})
    return saida


def amostras_cabo(linhas: list[str]) -> list[dict]:
    """Amostras de fluido do teste a cabo (os dois leiautes)."""
    saida = []
    for b in _blocos_cabo(linhas):
        prof = _campo_num(b, r"PROF\. DO TESTE")[0]
        fluidos = _fluidos(re.findall(r"FLUIDO RECUPERADO[ ]*:[ ]*([A-Z].*?)(?:\s{2,}|\n|$)", b))
        antigo = _campo_num(b, r"SALINIDADE FASE AQUOSA")[0]       # o leiaute antigo não escreve a unidade
        sal = antigo or _salinidade_novo(b)
        if prof is None or (not fluidos and sal is None):
            continue
        saida.append({"prof": prof, "fluidos": fluidos, **_salinidade(sal, unidade=not antigo),
                      "camara": _campo_txt(b, r"(?:NUMERO SEQUENCIAL DA|NUM\.SEQ\. DA) CAMARA")})
    return saida


def _salinidade_novo(bloco: str):
    """"CONCENTRACAO DA SALINIDADE : 12.6 (Campo) 14.9 (Laboratorio)": a do laboratório, se houver."""
    m = re.search(r"CONCENTRACAO DA SALINIDADE\s*:(.*)", bloco)
    vs = {k: _num(v) for v, k in re.findall(rf"({NUM})\s+\((Campo|Laboratorio)\)", m.group(1))} if m else {}
    return vs.get("Laboratorio") or vs.get("Campo")


def secoes_desconhecidas(texto: str) -> list[str]:
    """Títulos entre duas linhas de traços que nenhum leitor conhece: a ficha avisa, em vez de calar."""
    ls, saida = texto.splitlines(), []
    traco = re.compile(r"^\s*-{6,}\s*$")
    for i in range(1, len(ls) - 1):
        t = " ".join(ls[i].split())
        if (t and ":" not in t.replace("PERFIS:", "") and not re.search(r"\d", t) and len(t) < 80
                and traco.match(ls[i - 1]) and traco.match(ls[i + 1]) and not _RE_SECAO.search(ls[i])):
            t = t.split(" -")[0].strip()
            # o título repetido na quebra de página vem sem o traço ("TESTES DE FORMACAO")
            if re.match(r"^[A-Z]{3}", t) and t not in saida and not _RE_SECAO.search(t + " -"):
                saida.append(t)
    return saida


# ======================================================= leiaute novo (BDEP)
def eh_formato_novo(texto: str) -> bool:
    return "PREFIXO ANP" in texto[:600] or ("PERFILAGEM DADOS GERAIS" in texto and "UNID.VERTICALIZADAS" not in texto)


_RE_SUBLINHADO = re.compile(r"^\s*_{5,}\s*$")


def secoes_novo(texto: str) -> dict[str, list[str]]:
    """Título de seção = linha seguida de uma linha de sublinhados. A mesma seção
    pode repetir (uma por corrida): as linhas se somam. O título tem sublinhado também em cima ou um do seu
    próprio comprimento; um comentário no fim de uma tabela não tem."""
    linhas = texto.splitlines()
    saida: dict[str, list[str]] = {"cabecalho": []}
    atual, antes = "cabecalho", ""        # antes: a última linha não vazia
    for i, ln in enumerate(linhas):
        prox = linhas[i + 1] if i + 1 < len(linhas) else ""
        # título: sem ":", vírgula nem algarismos (a última linha de uma tabela também vem antes de um sublinhado)
        if (ln.strip() and not re.search(r"[\d:,]", ln) and _RE_SUBLINHADO.match(prox)
                and not _RE_SUBLINHADO.match(ln)
                and (_RE_SUBLINHADO.match(antes) or len(prox.strip()) == len(ln.strip()))):
            antes = ln
            atual = " ".join(ln.split()).split(" - ")[0]
            saida.setdefault(atual, [])
            continue
        if ln.strip():
            antes = ln
        saida.setdefault(atual, []).append(ln)
    return saida


_RE_KV_NOVO = re.compile(r"^\s*(?P<k>[A-Za-z][^:]{0,40}?)\s*:\s*(?P<v>.*?)\s*$")
_RE_LATLON = re.compile(rf"Latitude\s*:\s*(?P<lat>{NUM})\s+Longitude\s*:\s*(?P<lon>{NUM})")


def cabecalho_novo(texto: str, s: dict) -> dict:
    cab = {}
    for ln in s.get("cabecalho", []) + s.get("DADOS DE LOCALIZACAO GEOLOGICA", []) + \
            s.get("DADOS DE LOCALIZACAO POLITICA", []) + s.get("DADOS POSICIONAIS E GEOMETRICOS", []):
        m = _RE_KV_NOVO.match(ln)
        if m and m["v"]:
            k = " ".join(m["k"].split()).upper()
            cab.setdefault(k, " ".join(m["v"].split()))
    mesa = re.search(rf"ALTITUDE MESA ROT[^\d\n]*?({NUM})\s*$", texto, re.M)
    ll = _RE_LATLON.search(texto)
    sigla = re.search(r"^\s*Sigla:\s*(\S.*?)\s*$", texto, re.M)
    poco = cab.get("PREFIXO ANP", "")
    recl = [ln.strip() for ln in s.get("HISTORICO DA RECLASSIFICACAO", []) if re.match(r"^\s*\d\d/\d\d/\d{4}", ln)]
    sigla_pais = cab.get("SIGLA DO PAIS") or (" ".join(sigla.group(1).split()) if sigla else "")
    return {
        "poco_agp": poco or sigla_pais, "poco_id": chave(poco) if poco else "",
        "sigla_pais": sigla_pais, "sigla_pais_id": chave(sigla_pais) if sigla_pais else "",
        "cadastro_anp": cab.get("CADASTRO ANP", ""),
        "bacia": cab.get("BACIA", ""), "campo": cab.get("CAMPO", ""), "datum": cab.get("DATUM", ""),
        "lat": _num(ll["lat"]) if ll else None, "lon": _num(ll["lon"]) if ll else None,
        "estado": cab.get("UN.FEDERACAO", ""), "municipio": cab.get("MUNICIPIO", ""),
        "mesa_rotativa": _num(mesa.group(1)) if mesa else None, "bap": _num(cab.get("COTA ALTIMETRICA")),
        "prof_final": _num(cab.get("PROF. FINAL SONDADOR")), "maior_prof": _num(cab.get("MAIOR PROFUNDIDADE ALCANCADA")),
        "formacao_pf": "", "classificacao": cab.get("FINALIDADE DO POCO", ""),
        "reclassificacao": " ".join(recl[-1].split()[1:]) if recl else "", "direcional": "",
        "terra_mar": "", "inicio": cab.get("DATA DE INICIO DO POCO", ""), "termino": cab.get("DATA DE TERMINO DO POCO", ""),
        "operadora": "", "nome": cab.get("NOME DA LOCACAO", ""),
        "campos": cab,
    }


_RE_UNID_RESTO = re.compile(
    rf"^\s*(?P<topo>{NUM})\s+(?P<cota_topo>{NUM})(?:\s+(?P<qt>[A-Z]))?"
    rf"(?:\s+(?P<base>{NUM})\s+(?P<cota_base>{NUM})(?:\s+(?P<qb>[A-Z]))?)?"
    rf"\s+(?P<met>\S.*?)\s+(?P<data>\d\d/\d\d/\d{{4}})\s*(?P<fonte>.*?)\s*$")


def unidades_novo(s: dict, estratigrafia: dict | None = None) -> list[dict]:
    """Colunas fixas: qualidade na 2ª, nome da 4ª à 15ª (com a letra de nível nas
    litoestratigráficas: "F ACU", "M ACU  4", "C PONTUB"), depois os números."""
    est = estratigrafia or {}
    saida = []
    for titulo, tip in SECOES_UNIDADES_NOVO.items():
        for ln in s.get(titulo, []):
            if len(ln) < 20 or ln[0] != " " or not ln[1].isalpha() or ln[2] != " " or ln[1:3] == "Q ":
                continue
            m = _RE_UNID_RESTO.match(ln[15:])
            nome = ln[3:15].strip()
            if not m or not nome:
                continue
            nv = re.match(r"^([FMGSC])\s+(\S.*)$", nome) if tip == "L" else None
            sigla = " ".join((nv.group(2) if nv else nome).split())
            partes = re.split(r"\s{2,}", m["met"].strip())
            saida.append({
                "tip": tip, "ql": ln[1], "nivel": nv.group(1) if nv else "",
                "tipo_desc": TIPOS_UNIDADE.get(tip, ""), "qualidade": QUALIDADES.get(ln[1], ""),
                "sigla": sigla, "codigo": est.get("#" + sigla.upper(), ""),
                "nome": est.get(sigla.upper()) or sigla,
                "topo": _num(m["topo"]), "cota_topo": _num(m["cota_topo"]),
                "desc_topo": " ".join(partes[:-1]) if len(partes) > 1 else (m["qt"] or ""),
                "base": _num(m["base"]), "cota_base": _num(m["cota_base"]), "desc_base": m["qb"] or "",
                "metodo": partes[-1], "metodo_desc": partes[-1].lower(),
                "fonte": " ".join(m["fonte"].split()), "data": m["data"],
            })
    return saida


_RE_KV_LINHA = re.compile(r"(?P<k>[A-Z][A-Z0-9. /()%]*?[A-Z.)])\s*:[ \t]?(?P<v>.*?)"
                          r"(?=\s{2,}[A-Z][A-Z0-9. /()%]*?[A-Z.)]\s*:|\s*$)")
_CAMPOS_CORRIDA_NOVO = {
    "NUMERO PERFILAGEM": "corrida", "PROF. ALCANCADA": "prof_alcancada", "PROF. DA SAPATA": "prof_sapata",
    "DENSIDADE": "densidade_lama", "SALINIDADE DA LAMA": "salinidade_lama", "PH": "ph_lama",
    "RESISTIVIDADE DA LAMA": "rm", "TEMPERATURA DA LAMA": "t_rm", "RESISTIVIDADE DO FILTRADO": "rmf",
    "TEMPERATURA DO FILTRADO": "t_rmf", "RESISTIVIDADE DO REBOCO": "rmc", "TEMPERATURA DO REBOCO": "t_rmc",
    "FLUIDO": "tipo_lama", "EMPRESA": "companhia", "TEMP. FUNDO POCO": "bht",
    "GRUPO DE PERFIS COMBINADOS": "grupo", "DATA/HORA CHEGADA FUNDO POCO": "data",
}


def _primeiro_num(v: str):
    m = re.search(NUM, v or "")
    return _num(m.group(0)) if m else None


def corridas_novo(texto: str) -> list[dict]:
    """Uma por "NUMERO PERFILAGEM"; os grupos de perfis combinados que vêm depois
    pertencem a ela (o BHT é o maior entre os grupos). Temperaturas em °F."""
    saida, atual = [], None
    for ln in texto.splitlines():
        if re.match(r"^\s*NUMERO PERFILAGEM\s*:", ln):
            atual = {}
            saida.append(atual)
        if atual is None:
            continue
        for m in _RE_KV_LINHA.finditer(ln):
            campo = _CAMPOS_CORRIDA_NOVO.get(" ".join(m["k"].split()))
            v = " ".join(m["v"].split())
            if not campo or not v:
                continue
            if campo in ("tipo_lama", "companhia"):
                atual.setdefault(campo, v)
            elif campo == "data":
                d = re.match(r"\d\d/\d\d/\d{4}", v)
                if d:
                    atual.setdefault("data", d.group(0))
            elif campo == "corrida" or campo == "grupo":
                atual.setdefault(campo, v.split()[0])
            elif campo == "bht":
                b = _primeiro_num(v)
                if b is not None and (atual.get("bht") is None or b > atual["bht"]):
                    atual["bht"] = b
            else:
                n = _primeiro_num(v.split("(")[0])
                if n is not None:
                    atual.setdefault(campo, n)
    return [c for c in saida if any(c.get(k) is not None for k in ("rm", "rmf", "bht", "prof_alcancada"))]


def temperaturas_novo(linhas: list[str]) -> list[dict]:
    saida = []
    for ln in linhas:
        m = re.match(rf"^\s+(?P<corrida>\d+)\s+(?P<temp>{NUM})\s+(?P<prof>{NUM})\s+(?P<metodo>\S.*?)\s*$", ln)
        if m:
            saida.append({"corrida": m["corrida"].zfill(2), "metodo": m["metodo"], "temperatura_f": _num(m["temp"]),
                          "prof": _num(m["prof"]), "gradiente_f_m": None})
    return saida


def litologia_novo(linhas: list[str]) -> list[dict]:
    """LITOLOGIA INTERPRETADA: topo/(cota) base/(cota) e colunas ROCHA, COR,
    TONALIDADE, GRANULOMETRIA… nas posições do próprio cabeçalho."""
    cols, saida = None, []
    for ln in linhas:
        if "ROCHA" in ln and "TOPO" in ln:
            nomes = [n for n in ("ROCHA", "COR", "TONALIDADE", "GRANULOMETRIA", "ARREDONDAMENTO") if n in ln]
            cols = [(n, ln.index(n)) for n in nomes]
            continue
        m = re.match(rf"^\s*(?P<topo>{NUM})/\(\s*{NUM}\s*\)\s+(?P<base>{NUM})/\(\s*{NUM}\s*\)", ln)
        if not m or not cols:
            continue
        pedacos = []
        for k, (n, ini) in enumerate(cols):
            fim = cols[k + 1][1] if k + 1 < len(cols) else len(ln)
            pedacos.append(" ".join(ln[ini:fim].split()))
        saida.append({"topo": _num(m["topo"]), "base": _num(m["base"]), "codigo": "",
                      "rocha": pedacos[0], "descricao": " ".join(p for p in pedacos[1:] if p)})
    return saida


_RE_REVEST_NOVO = re.compile(rf"^\s+(?P<tipo>[A-Z][A-Z .]*?)\s{{2,}}(?P<prof>{NUM})\s*\(\s*(?P<cota>{NUM})\s*\)\s+"
                             rf"(?P<diam>\d[\d /]*?)(?:\s{{2,}}(?P<rec>\S.*?))?\s*$")


def revestimentos_novo(linhas: list[str]) -> list[dict]:
    saida = []
    for ln in linhas:
        m = _RE_REVEST_NOVO.match(ln)
        if m:
            saida.append({"tipo": m["tipo"], "prof": _num(m["prof"]), "cota": _num(m["cota"]),
                          "diametro": " ".join(m["diam"].split()), "recuperacao": m["rec"] or ""})
    return saida


_RE_INDICIO_NOVO = re.compile(rf"^(?P<fluido>GAS|OLEO|CONDENSADO|AGUA)\s+(?P<amostra>\S+)\s+"
                              rf"(?P<topo>{NUM})\s*\(\s*{NUM}\s*\)(?:\s+(?P<base>{NUM})\s*\(\s*{NUM}\s*\))?(?P<resto>.*)$")
_FLUIDOS = {"GAS": "gás", "OLEO": "óleo", "CONDENSADO": "condensado", "AGUA": "água"}


def indicios_novo(linhas: list[str]) -> list[dict]:
    saida = []
    for ln in linhas:
        m = _RE_INDICIO_NOVO.match(ln)
        if m:
            saida.append({"tipo": m["fluido"][0], "fluido": _FLUIDOS[m["fluido"]], "origem": "",
                          "amostra": m["amostra"], "topo": _num(m["topo"]), "base": _num(m["base"]),
                          "descricao": " ".join(m["resto"].split())})
    return saida


def testes_novo(linhas: list[str]) -> list[dict]:
    """TESTE DE FORMACAO (dados gerais, períodos, recuperado e amostra de cada teste)."""
    saida = []
    for b in re.split(r"(?m)^\s*(?=NUMERO DO TESTE\s*:)", "\n".join(linhas))[1:]:
        topo, base = _campo_num(b, r"TOPO DO TESTE")[0], _campo_num(b, r"BASE DO TESTE")[0]
        fl = _fluidos(re.findall(r"MODO RECUPERACAO[ ]*:.*?FLUIDO[ ]*:[ ]*(\S.*?)\s*$", b, re.M))
        # a última pressão final de um período de estática (medida no registrador, não extrapolada)
        pe = re.findall(rf"PERIODO DO TESTE[ ]*:[ ]*ESTATICA(?:(?!PERIODO DO TESTE).)*?PRESSAO FINAL[ ]*:[ ]*({NUM})[ ]*(kgf/cm2|psi)",
                        b, re.S)
        obs = re.search(r"COMENTARIO[ ]*:[^\n]*\n(.*?)(?:\n\s*_{5,}|\n\s*NUM\.|\Z)", b, re.S)
        d = re.search(r"DATA DE INICIO[ ]*:[ ]*(\d\d/\d\d/\d{4})", b)
        saida.append({
            "numero": _campo_txt(b, r"NUMERO DO TESTE").strip(), "data": d.group(1) if d else "",
            "tipo": _campo_txt(b, r"TIPO DO TESTE"), "topo": topo, "base": base,
            "temp_max": _campo_txt(b, r"TEMPERATURA MAX\."), "resultado": _campo_txt(b, r"RESULTADO TESTE"),
            "objetivo": _campo_txt(b, r"TIPO OBJETIVO"), "observacoes": " ".join(obs.group(1).split()) if obs else "",
            "salinidade_ppm": None, **_salinidade(_salinidade_novo(b)), "rw_75f": None,
            "fluidos": fl, "pressao_estatica": _num(pe[-1][0]) if pe else None,
            "pressao_unidade": pe[-1][1] if pe else "",
        })
    return saida


_RE_TESTEMUNHO_NOVO = re.compile(rf"^\s+\d+\s+(?P<n>\d+)\s+(?P<topo>{NUM})\s*\(\s*{NUM}\s*\)\s+(?P<base>{NUM})\s*\(\s*{NUM}\s*\)"
                                 rf"\s+(?P<rec>{NUM})\s+(?:\d\d/\d\d/\d{{4}}\s+)?(?P<resto>.*)$")


def testemunhos_novo(texto: str) -> list[dict]:
    """A tabela é achada pelo cabeçalho dela (N.SIDE, NUM., TOPO… TIPO TESTEMUNHO)."""
    saida, dentro = [], False
    for ln in texto.splitlines():
        if "TIPO TESTEMUNHO" in ln and "RECUPERADO" in ln:
            dentro = True
            continue
        if dentro and _RE_SUBLINHADO.match(ln):
            dentro = False
        m = _RE_TESTEMUNHO_NOVO.match(ln) if dentro else None
        if m:
            t = re.search(r"([A-Z][A-Z .]*(?:\([^)]*\))?)", m["resto"])
            saida.append({"numero": m["n"], "tipo": " ".join(t.group(1).split()) if t else "", "topo": _num(m["topo"]),
                          "base": _num(m["base"]), "recuperado_m": _num(m["rec"])})
    return saida


# títulos do leiaute novo que o SIAPP lê ou que são administrativos (não entram no aviso)
CONHECIDAS_NOVO = set(SECOES_UNIDADES_NOVO) | {
    "AQUISICAO/PROCESSAMENTO", "DADOS DE LOCALIZACAO GEOLOGICA", "DADOS DE LOCALIZACAO POLITICA",
    "DADOS POSICIONAIS E GEOMETRICOS", "GRUPO DE PERFIS COMBINADOS", "HISTORICO DA MUDANCA DE COORDENADAS DO POCO",
    "HISTORICO DO STATUS DO POCO", "PERFILAGEM DADOS GERAIS", "PROPRIEDADES E RESPONSABILIDADES",
    "UNIDADES DE PERFILAGEM", "DADOS DE TEMPOS PERDIDOS EM PERFILAGEM", "HISTORICO DA RECLASSIFICACAO",
    "REVESTIMENTOS", "DIAMETROS DAS FASES DO POCO", "TESTE DE FORMACAO A CABO", "LITOLOGIA INTERPRETADA",
    "INDICIOS DE HIDROCARBONETOS", "DADOS DE TESTES (AMOSTRAGEM E ANALISE)", "DADOS DE PRE-TESTES (REGISTROS DE PRESSAO)",
    "DADOS DE PRE-TESTES (TOMADAS DE PRESSAO)", "OBSERVACOES DE PERFILAGEM", "TEMPERATURA EXTRAPOLADA EM PERFILAGEM",
    "TESTE DE FORMACAO", "INDICADORES", "DADOS DE REFERENCIA SISMICA", "OUTRAS INFORMACOES", "DADOS GERAIS DE POCOS", "DADOS DE LOCACAO"}
NAO_LIDAS_NOVO = {"DADOS DE TAMPONAMENTO": "tamponamento", "PERDAS DE CIRCULACAO": "perdas de circulação",
                  "FALHAS POCO": "falhas",
                  "CONDICIONAMENTO": "condicionamento"}


def ler_novo(texto: str, estratigrafia: dict | None = None) -> dict:
    s = secoes_novo(texto)
    return {
        "formato": "novo",
        "cabecalho": cabecalho_novo(texto, s),
        "unidades": unidades_novo(s, estratigrafia),
        "zonas": [],
        "revestimentos": revestimentos_novo(s.get("REVESTIMENTOS", [])),
        "indicios": indicios_novo(s.get("INDICIOS DE HIDROCARBONETOS", [])),
        "corridas": corridas_novo(texto),
        "temperaturas": temperaturas_novo(s.get("TEMPERATURA EXTRAPOLADA EM PERFILAGEM", [])),
        "perfis": perfis_corridos(s.get("AQUISICAO/PROCESSAMENTO", [])),
        "testes": testes_novo(s.get("TESTE DE FORMACAO", [])),
        "testemunhos": testemunhos_novo(texto),
        "pressoes_cabo": pressoes_cabo([ln for k, v in s.items() if k.startswith("DADOS DE PRE-TESTES") for ln in v]),
        "amostras_cabo": amostras_cabo(s.get("DADOS DE TESTES (AMOSTRAGEM E ANALISE)", [])),
        "litologia": litologia_novo(s.get("LITOLOGIA INTERPRETADA", [])),
        "sismica": referencia_sismica(s.get("DADOS DE REFERENCIA SISMICA", [])),
        "nao_lidas": sorted(v for k, v in NAO_LIDAS_NOVO.items() if k in s),
        "desconhecidas": sorted(k for k in s if k != "cabecalho" and k not in CONHECIDAS_NOVO and k not in NAO_LIDAS_NOVO),
        "secoes": sorted(k for k in s if k != "cabecalho"),
    }


# ================================================================ geral
def ler(texto: str, estratigrafia: dict | None = None) -> dict:
    if eh_formato_novo(texto):
        return ler_novo(texto, estratigrafia)
    if "UNID.VERTICALIZADAS" not in texto and "AGP" not in texto[:600] and "POCO" not in texto[:300].upper():
        raise ErroAGP("Não parece um AGP (Dados Gerais de Poços).")
    s = secoes(texto)
    cab = cabecalho(s.get("cabecalho", []))
    return {
        "formato": "antigo",
        "cabecalho": cab,
        "unidades": aplicar_medidas(unidades(s.get("unidades", []), estratigrafia),
                                    unidades_medidas(s.get("unidades_medidas", []))),
        "zonas": zonas(s.get("zonas", [])),
        "revestimentos": revestimentos(s.get("revestimentos", [])),
        "indicios": indicios(s.get("indicios", [])),
        "corridas": corridas(s.get("perfis_cabecalho", [])),
        "temperaturas": temperaturas(s.get("temperatura", [])),
        "perfis": perfis_corridos(s.get("perfis_aquisicao", [])),
        "testes": testes(s.get("testes", [])),
        "testemunhos": testemunhos(s.get("testemunhos", [])),
        "pressoes_cabo": pressoes_cabo(s.get("cabo_pressoes", [])),
        "amostras_cabo": amostras_cabo(s.get("cabo_amostras", [])),
        "litologia": litologia(s.get("litologia", [])),
        "sismica": referencia_sismica(s.get("sismica", [])),
        "nao_lidas": sorted(v for k, v in NAO_LIDAS.items() if k in s),
        "desconhecidas": secoes_desconhecidas(texto),
        "secoes": sorted(k for k in s if k != "cabecalho"),
    }


def ler_estratigrafia(caminho: str) -> dict:
    """{código ou sigla: nome por extenso} de recursos/estratigrafia.json; também
    {"#" + sigla: código}, para dar código às unidades do leiaute novo (que não tem)."""
    try:
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}
    saida = {}
    for item in d.get("unidades", []):
        if item.get("sugestao"):            # leitura do SIAPP: só vale se a pessoa confirmar (motor/nomes.py)
            continue
        sigla = " ".join(item.get("sigla", "").split()).upper()
        for k in [sigla] + list(item.get("codigos", [])):
            if k:
                saida[str(k).upper()] = item["nome"]
        if sigla and item.get("codigos"):
            saida["#" + sigla] = str(item["codigos"][0])
    return saida


def chave_escolhida(bacia: str, sigla: str) -> str:
    """Chave do nome escolhido pela pessoa para a sigla, só naquela bacia."""
    return f"@{bacia}|{' '.join((sigla or '').split()).upper()}"


def nome_conhecido(nomes: dict, bacia: str | None, sigla: str | None, codigo: str | None) -> str | None:
    """O nome por extenso: o que a pessoa escolheu para a bacia; senão, o do dicionário, pelo código ou pela sigla."""
    return (nomes.get(chave_escolhida(bacia or "", sigla or "")) or nomes.get(codigo or "")
            or nomes.get(" ".join((sigla or "").split()).upper()))


def fontes_estratigrafia(caminho: str) -> dict[str, str]:
    """{SIGLA: de onde veio o nome por extenso}, das unidades de recursos/estratigrafia.json que dizem a fonte."""
    try:
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}
    fontes = d.get("fontes") or {}
    return {" ".join(u["sigla"].split()).upper(): fontes[u["fonte"]] for u in d.get("unidades", []) if u.get("fonte") in fontes}


def caminho_local(pasta_projeto: str, bacia: str, nome_arquivo: str) -> str:
    return os.path.join(pasta_projeto, "agp", re.sub(r"[^\w .-]+", "_", bacia), os.path.basename(nome_arquivo))


# ================================================================== banco
_COLS_UNIDADE = ("tip", "ql", "nivel", "sigla", "codigo", "nome", "topo", "cota_topo", "desc_topo",
                 "base", "cota_base", "desc_base", "metodo", "fonte", "data",
                 "topo_vertical", "base_vertical", "referencia")


def gravar(banco: Banco, *, bacia: str, caminho: str, poco_caminho: str, poco_pasta: str,
           tamanho: int, texto: str | None, estratigrafia: dict | None = None,
           arquivo_local: str = "", erro: str = "") -> dict | None:
    """Lê e grava um AGP. `poco_pasta`: id do poço da pasta do REATE onde o arquivo
    está. Se o AGP for de outro poço (acontece no portal), os topos vão para o poço
    que o próprio AGP declara, e `confere` fica 0."""
    dados, poco_id, poco_agp, confere = None, poco_pasta, "", None
    if texto is not None and not erro:
        try:
            dados = ler(texto, estratigrafia)
            for u in dados["unidades"]:
                u["nome"] = nome_conhecido(estratigrafia or {}, bacia, u["sigla"], u["codigo"]) or u["nome"]
            cab = dados["cabecalho"]
            poco_agp = cab["poco_agp"]
            if cab["poco_id"]:
                # o leiaute novo traz também o nome antigo da Petrobras (SIGLA DO PAIS)
                confere = int(poco_pasta in (cab["poco_id"], cab.get("sigla_pais_id")))
                poco_id = cab["poco_id"]
            elif cab.get("sigla_pais_id"):
                # _cabecalho.txt: só o nome antigo; o poço é o da pasta
                confere = None
        except ErroAGP as e:
            erro = str(e)
    with banco.conexao() as c:
        c.execute("""INSERT OR REPLACE INTO agp (bacia, caminho, poco_caminho, poco_pasta, poco_id, poco_agp,
                         confere, tamanho, arquivo_local, lido_em, dados, erro, leitor)
                     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                  (bacia, caminho, poco_caminho, poco_pasta, poco_id, poco_agp, confere, tamanho,
                   arquivo_local, agora(), json.dumps(dados, ensure_ascii=False) if dados else None, erro or None,
                   VERSAO_LEITOR))
        c.execute("DELETE FROM agp_unidades WHERE bacia = ? AND caminho = ?", (bacia, caminho))
        if dados:
            c.executemany(
                f"INSERT INTO agp_unidades (bacia, caminho, poco_id, ordem, {', '.join(_COLS_UNIDADE)}) "
                f"VALUES (?, ?, ?, ?, {', '.join('?' * len(_COLS_UNIDADE))})",
                [(bacia, caminho, poco_id, k, *[u.get(col) for col in _COLS_UNIDADE])
                 for k, u in enumerate(dados["unidades"])])
    return dados


def _corrigir(us: list[dict], g: dict, traj: dict | None) -> list[dict]:
    """Profundidade e cota que valem, com a trajetória do poço (só no leiaute antigo, já lido por este leitor):

    - unidade que só tem a profundidade vertical ganha a medida pela trajetória;
    - AGP sem a tabela UNIDADES MEDIDAS: a cota do arquivo é "mesa − profundidade medida", como se o poço fosse
      vertical; a cota certa vem da trajetória (`cota_origem = "trajetoria"`)."""
    mesa = (g["dados"].get("cabecalho") or {}).get("mesa_rotativa")
    if g["dados"].get("formato") == "novo" or (g.get("leitor") or 1) < 3 or not traj or mesa is None:
        return us

    def tvd(md):
        return float(mdi.posicao(traj, md)[2][0])
    for u in us:
        if u.get("referencia") == "medida":
            continue
        if u.get("referencia") in ("vertical", "aproximada"):
            t = mdi.vertical_para_medida(traj, u["topo_vertical"])
            if t is not None:
                b = mdi.vertical_para_medida(traj, u["base_vertical"])
                u["topo"], u["referencia"] = round(t, 1), "trajetoria"
                u["base"] = round(b, 1) if b is not None else None
            continue
        for p, c in (("topo", "cota_topo"), ("base", "cota_base")):
            if u[p] is None or u[c] is None or abs(mesa - u[p] - u[c]) > 1.5:
                continue
            certa = mesa - tvd(u[p])
            if abs(certa - u[c]) > 1.0:
                u[c], u["cota_origem"] = round(certa, 1), "trajetoria"
    return us


def do_poco(banco: Banco, poco_id: str) -> list[dict]:
    """AGPs que descrevem o poço (normalmente um), com os dados lidos."""
    with banco.conexao() as c:
        linhas = [dict(r) for r in c.execute(
            """SELECT * FROM agp WHERE poco_id = ? AND dados IS NOT NULL
               ORDER BY coalesce(confere, 1) DESC, tamanho DESC, lido_em DESC""",
            (poco_id,))]
    traj = mdi.do_poco(banco, poco_id) if linhas else None
    for r in linhas:
        r["dados"] = json.loads(r["dados"])
        r["dados"]["unidades"] = _corrigir(r["dados"].get("unidades") or [], r, traj)
    return linhas


def corrigir_unidades(banco: Banco, poco_id: str, us: list[dict]) -> list[dict]:
    """Linhas de `agp_unidades` do poço com a profundidade e a cota que valem (ver `_corrigir`)."""
    traj = mdi.do_poco(banco, poco_id) if us and poco_id else None
    if not traj:
        return us
    with banco.conexao() as c:
        gs = {r["caminho"]: {"leitor": r["leitor"],
                             "dados": {"formato": r["formato"], "cabecalho": {"mesa_rotativa": r["mesa"]}}}
              for r in c.execute("""SELECT caminho, leitor, json_extract(dados, '$.formato') AS formato,
                                           json_extract(dados, '$.cabecalho.mesa_rotativa') AS mesa
                                    FROM agp WHERE poco_id = ? AND dados IS NOT NULL""", (poco_id,))}
    for cam, g in gs.items():
        _corrigir([u for u in us if u["caminho"] == cam], g, traj)
    return sorted(us, key=lambda u: (u["topo"] is not None, u["topo"] or 0, u["ordem"]))


def unidades_do_poco(banco: Banco, poco_id: str) -> list[dict]:
    """Unidades com topo e base em profundidade medida (a dos perfis) e a cota pela trajetória, quando há."""
    with banco.conexao() as c:
        us = [dict(r) for r in c.execute(
            "SELECT * FROM agp_unidades WHERE poco_id = ? ORDER BY topo, ordem", (poco_id,))]
    return corrigir_unidades(banco, poco_id, us)


def reler_pendentes(banco: Banco, pasta_projeto: str, estratigrafia: dict | None = None, progresso=None) -> int:
    """Relê, da cópia guardada no projeto (sem baixar), os AGPs lidos por um leitor mais antigo. Quantos releu."""
    with banco.conexao() as c:
        fila = [dict(r) for r in c.execute(
            """SELECT bacia, caminho, poco_caminho, poco_pasta, tamanho, arquivo_local FROM agp
               WHERE coalesce(leitor, 1) < ? AND coalesce(arquivo_local, '') != '' ORDER BY caminho""", (VERSAO_LEITOR,))]
    base, n = os.path.realpath(os.path.join(pasta_projeto, "agp")), 0
    for k, a in enumerate(fila, 1):
        alvo = os.path.realpath(os.path.join(pasta_projeto, *a["arquivo_local"].replace("\\", "/").split("/")))
        if not alvo.startswith(base + os.sep) or not os.path.isfile(alvo) or os.path.getsize(alvo) != a["tamanho"]:
            continue
        if progresso and (k == 1 or k % 25 == 0):
            progresso(k, len(fila))
        with open(alvo, "rb") as f:
            texto = decodificar(f.read())
        gravar(banco, bacia=a["bacia"], caminho=a["caminho"], poco_caminho=a["poco_caminho"], poco_pasta=a["poco_pasta"],
               tamanho=a["tamanho"], texto=texto, estratigrafia=estratigrafia, arquivo_local=a["arquivo_local"])
        n += 1
    return n


def atualizar_nomes(banco: Banco, nomes: dict) -> int:
    """Põe nas unidades já lidas o nome que vale agora (dicionário e escolhas da pessoa); sem nome, a sigla. Não lê nenhum
    arquivo de novo. As escolhas de topo guardadas pelo nome passam para a sigla. Quantas unidades mudaram."""
    from .topos import TEMA, mapa_siglas

    def certo(bacia, u):
        return nome_conhecido(nomes, bacia, u["sigla"], u["codigo"]) or u["sigla"]
    siglas = mapa_siglas(nomes)
    with banco.conexao() as c:
        for r in c.execute("SELECT DISTINCT chave FROM escolhas WHERE tema = ?", (TEMA,)).fetchall():
            if r["chave"].upper() not in nomes and siglas.get(r["chave"], r["chave"]) != r["chave"]:
                # se o poço já tem escolha na sigla, vale essa
                c.execute("UPDATE OR IGNORE escolhas SET chave = ? WHERE tema = ? AND chave = ?",
                          (siglas[r["chave"]], TEMA, r["chave"]))
        mudar = [(certo(r["bacia"], r), r["bacia"], r["sigla"], r["codigo"], r["nome"])
                 for r in c.execute("SELECT DISTINCT bacia, sigla, codigo, nome FROM agp_unidades").fetchall()
                 if r["sigla"] and certo(r["bacia"], r) != r["nome"]]
        if not mudar:
            return 0
        onde = "bacia IS ? AND sigla IS ? AND codigo IS ? AND nome IS ?"
        arquivos = {(r["bacia"], r["caminho"]) for m in mudar
                    for r in c.execute(f"SELECT DISTINCT bacia, caminho FROM agp_unidades WHERE {onde}", m[1:])}
        n = sum(c.execute(f"UPDATE agp_unidades SET nome = ? WHERE {onde}", m).rowcount for m in mudar)
        for chave in arquivos:
            r = c.execute("SELECT dados FROM agp WHERE bacia = ? AND caminho = ?", chave).fetchone()
            if not r or not r["dados"]:
                continue
            dados = json.loads(r["dados"])
            for u in dados.get("unidades") or []:
                u["nome"] = certo(chave[0], u)
            c.execute("UPDATE agp SET dados = ? WHERE bacia = ? AND caminho = ?",
                      (json.dumps(dados, ensure_ascii=False), *chave))
    return n


def unidades_frequentes(banco: Banco, bacia: str | None = None, limite: int = 200) -> list[dict]:
    """Unidades (por código) e em quantos poços aparecem — para escolher uma
    formação e aplicar em vários poços."""
    cond, args = "", []
    if bacia:
        cond, args = "WHERE bacia = ?", [bacia]
    with banco.conexao() as c:
        return [dict(r) for r in c.execute(
            f"""SELECT codigo, tip, nivel, sigla, max(nome) AS nome, count(DISTINCT poco_id) AS pocos,
                       sum(base IS NOT NULL) AS com_base
                FROM agp_unidades {cond} GROUP BY codigo, tip, nivel, sigla
                ORDER BY pocos DESC LIMIT ?""", [*args, limite])]
