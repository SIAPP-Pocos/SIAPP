"""Linhas sísmicas de superfície do REATE (2.3): o que há em cada bacia, onde cada linha passa e quais são os arquivos dela.

No portal, a sísmica fica fora de POCO: `SISMICA_2D/<levantamento>/…/SISMICA/*.sgy` e `SISMICA_3D/…`. O nome do levantamento é
quase sempre o mesmo da camada da ANP. A pasta NAVEGACAO traz arquivos UKOOA P1/90 (texto de 80 colunas) com o nome e as
coordenadas de cada linha: são eles que dizem onde a linha passa, sem baixar a sísmica. Nada aqui baixa um SEG-Y sozinho.
"""

from __future__ import annotations

import re

import numpy as np

from .camadas import _simplificar
from .texto import sem_acento

PASTAS = {"SISMICA_2D": "2D", "SISMICA_3D": "3D"}
EXTENSOES = (".sgy", ".segy")
TOLERANCIA = 0.0001                # uns 11 m, em graus
BRASIL = (-76.0, -36.0, -26.0, 8.0)  # oeste, sul, leste, norte: fora disso, a coordenada está errada
# o que o nome do arquivo diz do processamento
PROCESSOS = {
    "MIGFIN": "migrada, versão final", "STKFIN": "empilhada, versão final", "STKRAW": "empilhada, sem acabamento",
    "MIGRAW": "migrada, sem acabamento", "POSTSTM": "migrada depois de empilhar", "PSTM": "migrada antes de empilhar",
    "MIGPSTM": "migrada antes de empilhar", "PSDM": "migrada em profundidade", "MIGPSDM": "migrada em profundidade",
}
_RE_LINHA = re.compile(r"(R?)0*(\d+)-0*(\w+)$", re.IGNORECASE)


class ErroSismicaReate(ValueError):
    pass


# ------------------------------------------------------------------ o que há na bacia
def _classe(caminho: str) -> str:
    """'sismica', 'navegacao', 'velocidade' ou 'outro', pela pasta mais funda que diz alguma coisa."""
    partes = [sem_acento(p).upper() for p in caminho.strip("/").split("/")[2:-1]]
    for p in reversed(partes):
        for radical, classe in (("NAVEG", "navegacao"), ("VELOC", "velocidade"), ("SISM", "sismica"), ("LOG", "outro")):
            if p.startswith(radical):
                return classe
    return "sismica" if caminho.lower().endswith(EXTENSOES) else "outro"


def listar(cliente, progresso=None) -> list[dict]:
    """Os levantamentos da bacia, com os arquivos de sísmica e de navegação de cada um. Só listagem: nada é baixado."""
    achados: dict[tuple, dict] = {}
    for pasta in sorted((i for i in cliente.listar("/") if i["pasta"] and i["nome"].upper() in PASTAS), key=lambda i: i["nome"]):
        if progresso:
            progresso(f"Lendo a pasta {pasta['nome']} do REATE…")
        for a in cliente.listar_arvore(pasta["caminho"]):
            partes = a["caminho"].strip("/").split("/")
            if a["pasta"] or len(partes) < 3:
                continue
            classe = _classe(a["caminho"])
            if classe not in ("sismica", "navegacao") or a["tamanho"] < 300:      # há arquivos de 2 bytes ("num_arquivos")
                continue
            tipo = PASTAS[pasta["nome"].upper()]
            lev = achados.setdefault((tipo, partes[1]), {"nome": partes[1], "tipo": tipo, "sismica": [], "navegacao": []})
            lev[classe].append({"caminho": a["caminho"], "tamanho": a["tamanho"]})
    return sorted((v for v in achados.values() if v["sismica"]), key=lambda v: (v["tipo"], v["nome"].lstrip("Rr"), v["nome"]))


def resumo(lev: dict) -> dict:
    """O que a lista mostra de um levantamento."""
    linhas = {linha_do_arquivo(a["caminho"]) for a in lev["sismica"]} - {None}
    return {"nome": lev["nome"], "tipo": lev["tipo"], "linhas": len(linhas), "arquivos": len(lev["sismica"]),
            "bytes": sum(a["tamanho"] for a in lev["sismica"]), "bytes_navegacao": sum(a["tamanho"] for a in lev["navegacao"])}


def ordem_das_bacias(nome: str, bacias) -> list[str]:
    """As bacias na ordem em que vale procurar o levantamento: primeiro as que têm uma palavra em comum com o nome dele."""
    alvo = sem_acento(nome).upper()

    def distancia(b):
        palavras = [p for p in re.split(r"\W+", sem_acento(b).upper()) if len(p) > 3]
        return (-sum(p in alvo for p in palavras), b)
    return sorted(bacias, key=distancia)


# ------------------------------------------------------------------ nomes
def chave_linha(nome: str) -> str:
    """"026-1799", "0026-1799" e "0026-01799" são a mesma linha. O R do começo (reprocessada) não conta."""
    m = _RE_LINHA.fullmatch(nome.strip())
    return f"{m[2]}-{m[3]}".upper() if m else nome.strip().upper()


def linha_escrita(caminho: str) -> str:
    """O nome da linha como está no nome do arquivo: "LEV.0026-1808.MIG_FIN.14.sgy" ou "0026-1808.sgy". Sem linha, vazio."""
    return next((p for p in caminho.rsplit("/", 1)[-1].split(".") if _RE_LINHA.fullmatch(p)), "")


def linha_do_arquivo(caminho: str) -> str | None:
    """A linha a que o arquivo pertence, na forma de comparar (`chave_linha`)."""
    nome = linha_escrita(caminho)
    return chave_linha(nome) if nome else None


def processo(caminho: str) -> str:
    """O processamento, em palavras. Sem reconhecer, a pasta; sem pasta que ajude, vazio."""
    partes = caminho.strip("/").split("/")
    if "PROFUNDIDADE" in map(str.upper, partes[2:-1]):
        return PROCESSOS["PSDM"]
    for p in [*partes[-1].split(".")[1:], *reversed(partes[1:-1]), *re.split(r"[.]", partes[-1])[:1]]:
        t = re.sub(r"[^A-Z]", "", p.upper())
        if t in PROCESSOS:
            return PROCESSOS[t]
        fim = next((k for k in ("POSTSTM", "PSTM", "PSDM") if t.endswith(k)), None)
        if fim:
            return PROCESSOS[fim]
    return ""


def nome_local(caminho: str) -> tuple[str, str]:
    """(pasta, nome) no computador. As pastas TEMPO e SISMICA, iguais em todos, saem para o caminho não passar do limite do
    Windows. Parte dos SEG-Y vem sem extensão: ganha .sgy."""
    partes = caminho.strip("/").split("/")
    meio = [p for p in partes[2:-1] if sem_acento(p).upper() not in ("TEMPO", "SISMICA")]
    nome = partes[-1]
    return "/".join([partes[1], *meio]), nome if nome.lower().endswith(EXTENSOES) else nome + ".sgy"


# ------------------------------------------------------------------ navegação (UKOOA P1/90)
def _graus(texto: str, n: int) -> float | None:
    """"  65331.16S" → −6,892: `n` colunas de graus, 2 de minutos, 5 de segundos e a letra. Espaço vale zero."""
    t = texto.replace(" ", "0")
    letra = t[-1:].upper()
    try:
        g, m, s = int(t[:n]), int(t[n:n + 2]), float(t[n + 2:-1])
    except ValueError:
        return None
    if letra not in "NSEWO" or m >= 60 or s >= 60.01:
        return None
    return (g + m / 60 + s / 3600) * (-1 if letra in "SWO" else 1)


def ler_navegacao(dados: bytes) -> dict:
    """{"datum": str, "linhas": {nome: [[lon, lat], …]}} de um UKOOA P1/90. O datum é o das coordenadas do arquivo (H1500)."""
    datum, por_tipo = "", {}
    for bruta in dados.split(b"\n"):
        tipo = bruta[:1]
        if tipo == b"H":
            if bruta[:5] == b"H1500":
                datum = bruta[32:44].decode("latin-1").strip()
            continue
        if tipo not in (b"C", b"S", b"A") or len(bruta) < 46:
            continue
        texto = bruta.decode("latin-1")
        lat, lon = _graus(texto[25:35], 2), _graus(texto[35:46], 3)
        if lat is None or lon is None or not (BRASIL[0] <= lon <= BRASIL[2] and BRASIL[1] <= lat <= BRASIL[3]):
            continue
        por_tipo.setdefault(texto[1:13].strip(), {}).setdefault(tipo, []).append((lon, lat))
    linhas = {}
    for nome, tipos in por_tipo.items():
        pts = np.array(next(tipos[t] for t in (b"C", b"S", b"A") if t in tipos))       # CDP, senão tiro, senão antena
        if len(pts) > 1:
            linhas[nome] = _simplificar(pts, TOLERANCIA).round(6).tolist()
    return {"datum": datum, "linhas": linhas}


def datum_serve(datum: str) -> bool:
    return any(k in datum.upper().replace(" ", "") for k in ("SIRGAS", "WGS84"))


def montar_linhas(lev: dict, ler, progresso=None) -> dict:
    """Junta navegação e arquivos: {"linhas": [{nome, pontos, arquivos}], "sem_lugar": [arquivos], "avisos": [...]}.

    `ler(arquivo)` devolve o conteúdo de um arquivo de navegação. Vai do menor ao maior e para quando todas as linhas com
    sísmica já têm lugar: as versões do mesmo levantamento costumam repetir a navegação."""
    arquivos: dict[str | None, list] = {}
    for a in lev["sismica"]:
        arquivos.setdefault(linha_do_arquivo(a["caminho"]), []).append({**a, "processo": processo(a["caminho"])})
    faltam = set(arquivos) - {None}
    lugares, avisos = {}, []
    navs = sorted(lev["navegacao"], key=lambda a: a["tamanho"])
    for n, a in enumerate(navs, 1):
        if not faltam:
            break
        if progresso:
            progresso(f"{lev['nome']}: lendo a posição das linhas ({n} de {len(navs)})…")
        nav = ler_navegacao(ler(a))
        if nav["linhas"] and not datum_serve(nav["datum"]):
            avisos.append(f"Um arquivo de posição está em {nav['datum'] or 'um datum não informado'} e ficou de fora.")
            continue
        for nome, pontos in nav["linhas"].items():
            k = chave_linha(nome)
            if k in faltam:
                lugares[k] = {"nome": nome, "pontos": pontos}
                faltam.discard(k)
    linhas = [{**v, "arquivos": sorted(arquivos[k], key=lambda a: a["caminho"])} for k, v in sorted(lugares.items())]
    sem = [a for k, v in arquivos.items() if k not in lugares for a in v]
    return {"nome": lev["nome"], "tipo": lev["tipo"], "linhas": linhas, "sem_lugar": sorted(sem, key=lambda a: a["caminho"]),
            "avisos": sorted(set(avisos))}
