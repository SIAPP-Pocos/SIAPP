"""Comparar campos: todos os campos de produção do país diante de um destino, com o mesmo cálculo da tela de um campo.

Duas partes:

- **produção de todos os campos**: os arquivos nacionais da ANP (produção por poço, terra e mar), da cópia mensal da
  Comunidade ou do site da ANP, são lidos uma vez e somados por campo e mês num banco próprio, no acervo comum do computador. É a mesma tabela `producao_poco` do projeto,
  com uma linha por campo, mês e ambiente no lugar de uma por poço; por isso `economia.acumulados` serve sem mudança.
  Um arquivo que não mudou não é lido de novo;
- **comparação**: a distância de cada campo sai de `viabilidade.distancias_areas` e o resto de `economia.avaliar`, campo a
  campo. Custo, traçado, fluido, diâmetro, constantes e equações são os mesmos para todos; só a referência automática de custo
  muda entre terra e mar. Os dados do reservatório (pressão, temperatura, profundidade, Bo, Bg, Rs, API) são de cada campo:
  valem os que você já usou nele e, sem eles, os lidos nos documentos dos poços (`condicoes.Leitor`).
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import date
from statistics import median

from . import condicoes as mco
from . import copia_anp as mcp
from . import economia as mec
from . import origem as mor
from . import producao as mpr
from . import viabilidade as mvi
from .banco import Banco, agora

ARQUIVO_TOTAIS = os.path.join(mpr.PASTA_CACHE, "producao_campos.sqlite")
AREAS = "anp_campos_producao"
TODOS = "(todos os poços)"
ANO_INICIAL = mec.ANO_INICIAL_ANP
# parâmetros que descrevem um reservatório: não passam de um campo para os outros
DO_CAMPO = ("bo", "bg", "rs", "api", "densidade_gas", "profundidade_m", "pressao_bar", "temperatura_c", "densidade_kg_m3")


class ErroComparacao(ValueError):
    """Falta algo para comparar: a mensagem vai para a tela."""


# ===================================================================== produção de todos os campos
def totais(pasta_comum: str) -> Banco | None:
    """O banco com a produção somada por campo e mês, se já foi baixada."""
    caminho = os.path.join(pasta_comum, ARQUIVO_TOTAIS)
    return Banco(caminho) if os.path.isfile(caminho) else None


def situacao(pasta_comum: str) -> dict:
    """O que há da produção de todos os campos: quantos campos, até que mês, quando foi baixada e o que faltou."""
    b = totais(pasta_comum)
    if b is None:
        return {"campos": 0}
    with b.leitura() as c:
        r = c.execute("SELECT COUNT(DISTINCT campo) AS campos, MIN(periodo) AS de, MAX(periodo) AS ate "
                      "FROM producao_poco").fetchone()
        meta = {k: v for k, v in c.execute("SELECT chave, valor FROM meta WHERE chave IN ('baixado_em', 'faltaram')")}
    return {"campos": r["campos"], "de": r["de"], "ate": r["ate"], "baixado_em": meta.get("baixado_em"),
            "faltaram": json.loads(meta.get("faltaram") or "[]")}


def _somar(linhas: list[dict]) -> dict:
    """{(campo, mês, ambiente): volumes}. Uma linha repetida do mesmo poço, mês e instalação vale uma vez só, a última, como na
    produção de um campo."""
    unicas = {(mpr.chave_campo(r["campo"]), r["poco"], r["periodo"], r["instalacao"]): r for r in linhas if r["campo"]}
    out: dict = {}
    for (campo, _, periodo, _), r in unicas.items():
        soma = out.setdefault((campo, periodo, r["ambiente"]), [None] * len(mpr.VOLUMES_POCO))
        for i, k in enumerate(mpr.VOLUMES_POCO):
            if r[k] is not None:
                soma[i] = (soma[i] or 0.0) + r[k]
    return out


def _gravar(b: Banco, de: int, ate: int, linhas: list[dict], arquivo: str, digesto: str) -> None:
    """Troca os anos `de` a `ate` inteiros: o que a ANP corrigiu ou tirou não fica somado com o novo."""
    somas = _somar([r for r in linhas if de <= int(r["periodo"][:4]) <= ate])
    cols = ["campo", "poco_anp", "periodo", "instalacao", *mpr.VOLUMES_POCO, "arquivo"]
    with b.conexao() as c:
        c.execute("DELETE FROM producao_poco WHERE periodo >= ? AND periodo < ?", (f"{de}-", f"{ate + 1}-"))
        c.executemany(f"INSERT INTO producao_poco ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                      [(campo, TODOS, mes, amb, *v, arquivo) for (campo, mes, amb), v in somas.items()])
        for ano in range(de, ate + 1):
            b.definir_meta(f"ano:{ano}", digesto, c)


def pendentes(b: Banco, copia: mcp.CopiaANP) -> list[dict]:
    """Os arquivos da cópia da Comunidade que mudaram desde a última soma. Com a cópia parada, os anos recentes ficam
    para a ANP."""
    limite = date.today().year - 1 if copia.parada() else 9999
    return [i for i in copia.arquivos("poco") if i["ano"] < limite and b.meta(f"ano:{i['ano']}") != i["sha256"]]


def _da_copia(b: Banco, copia: mcp.CopiaANP, prog) -> tuple[int, set[int]]:
    """Soma o que mudou na cópia. Devolve quantos arquivos leu e os anos que falharam."""
    fila = pendentes(b, copia)
    falharam = set()
    for k, item in enumerate(fila, 1):
        rot = f"Produção de todos os campos, {item['ano']} (arquivo {k} de {len(fila)})"
        prog(rot)
        try:
            _gravar(b, item["ano"], item["ano"], mpr.ler_producao_poco(copia.bytes(item, rot)), item["arquivo"], item["sha256"])
        except (mcp.ErroCopia, mpr.ErroProducao):
            falharam.add(item["ano"])
    return len(fila) - len(falharam), falharam


def atualizar_da_copia(pasta_comum: str, copia: mcp.CopiaANP, progresso=None) -> int:
    """Atualização automática: só para quem já baixou a produção de todos os campos, e só o que mudou na cópia."""
    b = totais(pasta_comum)
    if b is None:
        return 0
    lidos, falharam = _da_copia(b, copia, progresso or (lambda t: None))
    if lidos and not falharam:
        b.definir_meta("baixado_em", agora())
    return lidos


def _blocos(arquivos: list[dict]) -> list[dict]:
    """Os arquivos da ANP (terra e mar, trimestre, semestre ou ano) juntos por período: um mesmo mês pode vir em dois
    deles, e só lendo os dois juntos dá para somar cada poço uma vez."""
    out: list[dict] = []
    for a in sorted(arquivos, key=lambda a: (a["ano_ini"], a["ano_fim"], a["url"])):
        if out and a["ano_ini"] <= out[-1]["ate"]:
            out[-1]["ate"] = max(out[-1]["ate"], a["ano_fim"])
            out[-1]["arquivos"].append(a)
        else:
            out.append({"de": a["ano_ini"], "ate": a["ano_fim"], "arquivos": [a]})
    return out


def _da_anp(b: Banco, bx: mpr.Baixador, anos: set[int], prog) -> tuple[int, list[str]]:
    """Os anos pedidos, pelo site da ANP. Se um arquivo do período falhar, vale o que já estava guardado dele."""
    prog("Lista de arquivos de produção da ANP…")
    arquivos = [a for a in mpr.arquivos_producao(bx.texto(mpr.PAGINA_PRODUCAO)) if a["tipo"] == "poco"]
    if not arquivos:
        raise mpr.ErroProducao("A página de dados abertos da ANP mudou: não achei os arquivos de produção.")
    fila = [x for x in _blocos(arquivos) if anos & set(range(x["de"], x["ate"] + 1))]
    lidos, faltaram = 0, []
    for k, x in enumerate(fila, 1):
        rot = f"Produção de todos os campos, {x['de']}{'' if x['de'] == x['ate'] else ' a ' + str(x['ate'])} ({k} de {len(fila)})"
        prog(rot)
        partes, ruins = [], []
        for a in x["arquivos"]:
            nome = a["url"].rsplit("/", 1)[-1]
            try:
                partes.append((nome, bx.bytes(a["url"], rotulo=rot)))
            except mpr.ErroProducao:
                ruins.append(nome)
        digesto = hashlib.sha256(b"".join(hashlib.sha256(d).digest() for _, d in partes)).hexdigest()
        if not ruins and all(b.meta(f"ano:{ano}") == digesto for ano in range(x["de"], x["ate"] + 1)):
            continue
        linhas = []
        for nome, dados in partes:
            try:
                linhas += mpr.ler_producao_poco(dados)
            except mpr.ErroProducao:
                ruins.append(nome)
        faltaram += ruins
        if not ruins:
            _gravar(b, x["de"], x["ate"], linhas, ", ".join(n for n, _ in partes), digesto)
            lidos += 1
    return lidos, faltaram


def baixar_producao(pasta_projeto: str, pasta_comum: str, progresso=None, cancelar=None, sessao=None) -> dict:
    """Lê a produção por poço do país inteiro, de 1941 até hoje, e guarda a soma por campo e mês. Vem primeiro da cópia
    mensal da Comunidade; o que ela não tiver, do site da ANP. O que já foi lido fica guardado se você cancelar."""
    prog = progresso or (lambda t: None)
    bx = mpr.Baixador(pasta_projeto, sessao=sessao, progresso=prog, cancelar=cancelar, pasta_comum=pasta_comum)
    copia = mcp.CopiaANP(pasta_comum, sessao=sessao, progresso=prog, cancelar=cancelar)
    b = Banco(os.path.join(pasta_comum, ARQUIVO_TOTAIS))
    hoje = date.today().year
    prog("Ficha dos campos da ANP…")
    try:
        fichas = mpr.ler_campos(bx.bytes(mpr.URL_CAMPOS, guardar=False))
    except mpr.ErroProducao:
        fichas = []
    with b.leitura() as c:
        antes = {r["chave"]: (r["nome"], json.loads(r["dados"])) for r in c.execute("SELECT chave, nome, dados FROM campos_anp")}
    if not fichas and not antes:                      # sem o início da produção não dá para dizer se a série está completa
        raise mpr.ErroProducao("A ANP não respondeu com a lista de campos. Tente de novo mais tarde.")
    prog("Procurando a cópia mais nova dos dados da ANP…")
    lidos, restam, copia_de = 0, set(range(ANO_INICIAL, hoje + 1)), None
    try:
        copia_de = mcp.data_da_copia(copia.indice())
        lidos, restam = _da_copia(b, copia, prog)
        if copia.parada():
            restam |= {hoje - 1, hoje}
    except mcp.ErroCopia:
        pass
    faltaram: list[str] = []
    if restam:
        n, faltaram = _da_anp(b, bx, restam, prog)
        lidos += n
    quando = agora()
    with b.conexao() as c:
        for chave, nome, ficha in [(f["chave"], f["nome"], f) for f in fichas] or [(k, n, d.get("ficha")) for k, (n, d) in antes.items()]:
            # só com todos os arquivos lidos dá para dizer que um mês sem linha é mês sem registro na ANP
            d = {**(antes[chave][1] if chave in antes else {}), "nome": nome, "ficha": ficha,
                 "anos_lidos": None if faltaram else [ANO_INICIAL, hoje]}
            c.execute("INSERT OR REPLACE INTO campos_anp (chave, nome, dados, atualizado_em) VALUES (?, ?, ?, ?)",
                      (chave, nome, json.dumps(d, ensure_ascii=False), quando))
        b.definir_meta("faltaram", json.dumps(faltaram, ensure_ascii=False), c)
        b.definir_meta("baixado_em", quando, c)
    return {"lidos": lidos, "faltaram": faltaram, "copia_de": copia_de,
            "mb_baixados": round((bx.baixados_bytes + copia.baixados_bytes) / 1e6, 1)}


def fonte_producao(banco: Banco, todos: Banco | None, campo: str) -> Banco:
    """De onde ler a produção do campo: do projeto ou da produção de todos os campos, a que cobrir melhor o histórico.
    Serve à tela de um campo e à comparação, para as duas darem o mesmo número."""
    if todos is None:
        return banco
    pd = (mpr.campo_guardado(banco, campo) or {}).get("pd")
    ficha = mpr.campo_guardado(todos, campo)
    if pd and ficha is not None and ficha.get("pd") != pd:         # o acumulado do Plano confere a série mensal
        mpr.guardar_campo(todos, campo, pd=pd)

    def nota(b: Banco):
        try:
            a = mec.acumulados(b, campo)
        except mec.ErroEconomia:
            return (False, False, "", 0)
        serie = a["serie"] or {}
        return (a["serie_completa"], a["origem"] == mor.MEDIDO, a["ate"] or "", serie.get("meses") or 0)
    return todos if nota(todos) > nota(banco) else banco


# ===================================================================== comparação
def profundidades(banco: Banco) -> dict[str, float]:
    """Mediana da profundidade final dos poços de cada campo (a mesma conta de `economia.profundidade_campo`)."""
    por: dict[str, list] = {}
    chaves: dict[str, str] = {}
    with banco.leitura() as c:
        for r in c.execute("SELECT campo, prof_vertical, prof_sondador, mesa_rotativa FROM pocos WHERE campo IS NOT NULL"):
            p = mco.fim_do_poco(r)
            if p:
                k = chaves.setdefault(r["campo"], mpr.chave_campo(r["campo"]))
                por.setdefault(k, []).append(p)
    return {k: float(median(v)) for k, v in por.items()}


ALVO_FORA = {"planejada": "destino só planejado", "parada": "destino fora de operação"}


def _ambiente(texto) -> str | None:
    t = str(texto or "").lower()
    return " e ".join(n for n in ("terra", "mar") if n in t) or None


def _atencao(av: dict, amb: str | None, situacao_alvo: str | None) -> list[str]:
    """Os avisos em poucas palavras, para a tabela; o texto completo vai junto."""
    ac = av["acumulados"]
    out = [ALVO_FORA[situacao_alvo]] if situacao_alvo in ALVO_FORA else []
    prof = av["metodos"]["molecula"]["condicoes"].get("profundidade_m")
    if av["parametros"]["fluido"] == "co2" and prof is not None and prof < mec.PROF_MIN_CO2_M:
        out.append("raso para CO₂")
    if av["metodos"]["poroso"].get("fracao_agua", 0) > mec.AGUA_DEMAIS:
        out.append("muita água no espaço")
    if amb and "mar" in amb:
        out.append("no mar")
    if ac["origem"] == mor.APROXIMADO:
        out.append("produção incompleta")
    elif len(ac.get("meses_sem_registro") or []) > 0.1 * ac["serie"]["meses"]:
        out.append("meses sem registro")
    return out


def comparar(banco: Banco, pasta_projeto: str, pasta_comum: str, alvo: str, dados: dict | None, sugeridos=None,
             progresso=None, cancelar=None, medidas: dict | None = None) -> dict:
    """Todos os campos da camada da ANP até a infraestrutura `alvo`. `sugeridos(campo)`: API e densidade achados nos
    documentos, pedidos só para os campos que têm dado seu no projeto. `medidas`: as distâncias já medidas
    (`viabilidade.distancias_areas`), se nada nelas mudou. Em `dados`, `api_para_todos` é o grau API que você supõe para
    os campos que não têm o seu."""
    prog = progresso or (lambda t: None)
    comuns = {k: v for k, v in (dados or {}).items() if k not in DO_CAMPO}
    api_para_todos = (dados or {}).get("api_para_todos")
    p0 = mec.parametros(comuns)
    med = medidas or mvi.distancias_areas(pasta_projeto, AREAS, alvo, progresso=prog, cancelar=cancelar,
                                          incluir_planejadas=p0["infraestrutura"] == "todas")
    if cancelar and cancelar():
        raise mpr.Cancelado()
    todos = totais(pasta_comum)
    profs, leitor = profundidades(banco), mco.Leitor(banco)
    fixa = p0["t_superficie_c"] != mec.PADROES["t_superficie_c"]
    with banco.leitura() as c:
        meus = {r["chave"]: json.loads(r["dados"] or "{}") for r in c.execute("SELECT chave, dados FROM campos_anp")}
    linhas, primeira = [], None
    for i, m in enumerate(med["linhas"]):
        if cancelar and cancelar():
            raise mpr.Cancelado()
        if i % 25 == 0:
            prog(f"Calculando os campos: {i} de {len(med['linhas'])}…")
        nome, at = m["nome"], m["atributos"]
        if m["distancia_km"] is not None:
            m = {**m, "distancia_km": round(m["distancia_km"], 2)}        # a mesma precisão da tela de um campo
        chave, amb = mpr.chave_campo(nome), _ambiente(at.get("Localizaca"))
        meu = meus.get(chave)
        do_campo = {k: v for k, v in ((meu or {}).get("viabilidade") or {}).items() if k in DO_CAMPO}
        base = {"indice": m["indice"], "campo": nome, "bacia": at.get("NOM_BACIA"), "operador": at.get("OPERADOR_C"),
                "ambiente": amb, "distancia_km": m["distancia_km"], "toca": m.get("toca", False),
                "ponto": m.get("ponto_area"), "ponto_feicao": m.get("ponto_feicao"), "feicao": m.get("feicao") or {},
                "situacao": m.get("situacao"), "dados_seus": sorted(do_campo)}
        dist = [{"id": alvo, "rotulo": med["rotulo_alvo"], "baixada": True, "distancia_km": m["distancia_km"],
                 "toca_o_campo": m.get("toca", False), "situacao": m.get("situacao"),
                 "fonte": med["fonte_alvo"], "feicao": base["feicao"]}]
        fonte = fonte_producao(banco, todos, nome) if meu else todos or banco
        achados = sugeridos(nome) if meu and sugeridos else None
        if api_para_todos not in (None, "") and "api" not in do_campo and not (achados or {}).get("api"):
            do_campo["api"] = api_para_todos
            base["api_suposto"] = True
        try:
            av = mec.avaliar(fonte, nome, dist, {**comuns, **do_campo}, achados,
                             {"ambiente": amb, "profundidade_m": profs.get(chave), "condicoes":
                              leitor.campo(nome, mec.ano_inicio(fonte, nome), p0["t_superficie_c"], fixa)})
        except mec.ErroEconomia:
            linhas.append({**base, "sem_producao": True, "metodos": {}, "atencao": ["sem produção registrada"], "avisos": []})
            continue
        primeira = primeira or av
        li = av["linhas"][0] if av["linhas"] else None
        metodos = {}
        for k, mt in av["metodos"].items():
            passo = next((s for s in (li or {}).get("memoria", []) if s["id"] == "indicador" and s.get("metodo") == k), None)
            if k == "completo":
                passo = next((s for s in (li or {}).get("memoria", []) if s["id"] == "custo_nivelado"), None)
            metodos[k] = {"capacidade": mt.get("valor"), "origem": mt.get("origem"), "aprox": mt.get("com_aproximacao"),
                          "falta": mt.get("falta"), "indicador": li["indicadores"][k] if li else None,
                          "faixa": li["faixa"].get(k) if li else None,
                          "indicador_aprox": bool(passo and passo["com_aproximacao"])}
        linhas.append({**base, "sem_producao": False, "custo_r": li["custo_r"] if li else None,
                       "comprimento_km": li["comprimento_km"] if li else None, "metodos": metodos,
                       "investimento_r": li["investimento_r"] if li else None,
                       "fonte_producao": av["acumulados"]["fonte"],
                       "profundidade_m": av["metodos"]["molecula"]["condicoes"].get("profundidade_m", profs.get(chave)),
                       "atencao": _atencao(av, amb, m.get("situacao")), "avisos": av["avisos"]})
    custos = mec.custos_duto(comuns, [x["distancia_km"] for x in linhas], [x["ambiente"] for x in linhas])
    for x, (L, r) in zip(linhas, custos["linhas"]):            # campo sem produção também tem custo de duto
        x.setdefault("comprimento_km", L)
        x.setdefault("custo_r", r)
    return {"alvo": alvo, "rotulo_alvo": med["rotulo_alvo"], "fonte_areas": med["fonte_areas"], "fonte_alvo": med["fonte_alvo"],
            "fora_da_conta": med["fora_da_conta"], "linhas": linhas, "custo": custos["custo"],
            "parametros": custos["parametros"], "memoria": custos["memoria"], "por_ambiente": custos["por_ambiente"],
            "medidas": med, "api_para_todos": api_para_todos or None,
            "formulas": {**custos["formulas"], **({k: v["formula"] for k, v in primeira["metodos"].items()} if primeira else {})},
            "unidades": {k: (primeira["metodos"][k].get("unidade") or "") for k in primeira["metodos"]} if primeira else {},
            "unidades_indicador": primeira["unidades_indicador"] if primeira else {},
            "faixa_premissas": _premissas(comuns), "producao": situacao(pasta_comum)}


COLUNAS_CSV = ["posicao", "campo", "bacia", "operador", "ambiente", "distancia_km", "infraestrutura_ja_cruza_o_campo",
               "comprimento_km", "custo_r", "capacidade", "unidade_capacidade", "indicador", "unidade_indicador",
               "indicador_baixo", "indicador_alto", "tipo_do_dado", "falta", "producao", "atencao", "avisos",
               "investimento_total_r"]


def _premissas(comuns: dict) -> list[str]:
    """O que varia na faixa, dito para todos os campos: o detalhe de cada um está em Um campo."""
    p = mec.parametros(comuns)
    out = []
    if p["referencia_auto"] or p["fonte_custo"] != "manual":
        out.append("o custo de referência, entre os projetos da EPE do mesmo ambiente (terra ou mar)")
    if p["fator_tracado"] == mec.PADROES["fator_tracado"]:
        out.append(f"o duto, da linha reta até {round((mec.TRACADO_MAX_FAIXA - 1) * 100)}% mais longo")
    out.append("a profundidade, a pressão e a temperatura que você não informou no campo")
    if p["eficiencia"] == mec.PADROES["eficiencia"]:
        out.append("a eficiência")
    if not p["equacoes"].get("espaco_poroso"):
        out.append("a água que um aquífero pode ter reposto")
    if mec.FLUIDOS[p["fluido"]]["armazenado"] and p["colchao"] == mec.PADROES["colchao"]:
        out.append("o gás de colchão")
    out.append("no custo completo, o poço no mar, a compressão e a energia")
    return out


def ordenar(linhas: list[dict], metodo: str) -> list[dict]:
    """Do menor indicador para o maior; sem indicador, no fim, por distância."""
    def chave(x):
        v = (x["metodos"].get(metodo) or {}).get("indicador")
        d = x["distancia_km"]
        return (v is None, v if v is not None else (d if d is not None else float("inf")))
    return sorted(linhas, key=chave)


def linhas_csv(res: dict, metodo: str) -> list[list]:
    out, pos = [], 0
    for x in ordenar(res["linhas"], metodo):
        m = x["metodos"].get(metodo) or {}
        tem = m.get("indicador") is not None
        pos += tem
        faixa = m.get("faixa") or [None, None]
        suposto = x.get("api_suposto") and metodo != "simples" and m.get("capacidade") is not None
        out.append([pos if tem else None, x["campo"], x["bacia"], x["operador"], x["ambiente"], x["distancia_km"],
                    "sim" if x["toca"] else "não", x.get("comprimento_km"), x.get("custo_r"), m.get("capacidade"),
                    res["unidades"].get(metodo), m.get("indicador"), res["unidades_indicador"].get(metodo), *faixa,
                    mor.rotulo(mor.CALCULADO, m.get("indicador_aprox")) if tem else None, ", ".join(m.get("falta") or []),
                    x.get("fonte_producao"), "; ".join(x["atencao"] + (["API suposto"] if suposto else [])), " | ".join(x["avisos"]),
                    x.get("investimento_r")])
    return out
