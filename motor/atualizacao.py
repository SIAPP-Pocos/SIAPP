"""
Versão nova do SIAPP (1.3): procurar, baixar e instalar sem sair do programa.

O SIAPP instalado pergunta ao GitHub qual é a última versão publicada em SIAPP-Pocos/SIAPP (Releases), no
máximo uma vez por dia. Se for mais nova que a que está rodando, a interface avisa e, com um clique:

  1. baixa o instalador da versão (SIAPP-X.Y.Z-instalador.exe) para a pasta temporária do Windows e confere o
     tamanho e o SHA-256 que o GitHub publica para o arquivo;
  2. abre o instalador sem perguntas (/SILENT: só a barra de progresso) e fecha o SIAPP;
  3. o instalador troca os arquivos do programa e abre o SIAPP de novo (parâmetro /REABRIR, em siapp.iss).

Os projetos não mudam: ficam na pasta escolhida na primeira instalação (o instalador a reaproveita).
Rodando do código (clone do GitHub), só avisa e mostra a página da versão.
"""

from __future__ import annotations

import hashlib
import os
import re

import requests

from . import seguranca

REPOSITORIO = "SIAPP-Pocos/SIAPP"
URL_ULTIMA = f"https://api.github.com/repos/{REPOSITORIO}/releases/latest"
# versões de teste (marcadas como "pre-release" no GitHub): só quem liga "Receber versões de teste" vê
URL_VERSOES = f"https://api.github.com/repos/{REPOSITORIO}/releases?per_page=20"
PAGINA_VERSOES = f"https://github.com/{REPOSITORIO}/releases/latest"
RE_INSTALADOR = re.compile(r"^SIAPP-(\d+\.\d+\.\d+)-instalador\.exe$")
# o instalador só vem das versões publicadas no próprio repositório (1.6.1)
PREFIXO_DOWNLOAD = f"https://github.com/{REPOSITORIO}/releases/download/"
# /SILENT: sem perguntas, só a barra de progresso; /REABRIR: o instalador abre o SIAPP no fim (siapp.iss)
PARAMETROS_INSTALADOR = ("/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS", "/REABRIR")
TAMANHO_MAXIMO = 600 * 1024 * 1024


class ErroAtualizacao(ValueError):
    """Falha esperada, com mensagem para o usuário."""


def versao_tupla(v: str) -> tuple:
    """"v1.10.2" → (1, 10, 2). O que não for número conta como 0 (nunca quebra a comparação)."""
    partes = re.findall(r"\d+", str(v or "").split("-")[0].split("+")[0])
    return tuple(int(x) for x in (partes + ["0", "0", "0"])[:3])


def mais_nova(candidata: str, atual: str) -> bool:
    return versao_tupla(candidata) > versao_tupla(atual)


def notas_limpas(corpo: str, limite: int = 6000) -> str:
    """O texto da versão no GitHub, sem o rodapé de instalação e da assinatura (depois do primeiro "---")."""
    texto = (corpo or "").replace("\r\n", "\n")
    texto = re.split(r"\n-{3,}\s*\n", texto, maxsplit=1)[0].strip()
    return texto[:limite]


def consultar(versao_atual: str, url: str | None = None, timeout: float = 10, teste: bool = False) -> dict | None:
    """A última versão publicada. Com `teste`, a mais nova entre as normais e as de teste ("pre-release").
    None quando ainda não há nenhuma."""
    url = url or (URL_VERSOES if teste else URL_ULTIMA)
    try:
        r = requests.get(url, timeout=timeout, headers={"Accept": "application/vnd.github+json"})
    except requests.exceptions.RequestException as e:
        raise ErroAtualizacao(f"Sem conexão com o GitHub ({type(e).__name__}).") from e
    if r.status_code == 404:
        return None
    if r.status_code != 200:
        raise ErroAtualizacao(f"O GitHub respondeu HTTP {r.status_code}.")
    rel = r.json()
    if isinstance(rel, list):                    # a lista de versões (canal de teste): a de número maior
        publicadas = [x for x in rel if not x.get("draft") and x.get("tag_name")]
        if not publicadas:
            return None
        rel = max(publicadas, key=lambda x: versao_tupla(x["tag_name"]))
    return _ler_versao(rel, versao_atual)


def _ler_versao(rel: dict, versao_atual: str) -> dict:
    versao = str(rel.get("tag_name") or "").lstrip("vV")
    instalador = None
    for a in rel.get("assets", []):
        m = RE_INSTALADOR.match(a.get("name") or "")
        if m and m.group(1) == versao:
            digest = str(a.get("digest") or "")
            instalador = {"nome": a["name"], "url": a.get("browser_download_url") or "",
                          "bytes": int(a.get("size") or 0),
                          "sha256": digest.split(":", 1)[1].lower() if digest.startswith("sha256:") else ""}
            break
    return {"versao": versao, "atual": versao_atual, "nova": bool(versao) and mais_nova(versao, versao_atual),
            "publicada_em": rel.get("published_at") or "", "notas": notas_limpas(rel.get("body") or ""),
            "pagina": rel.get("html_url") or PAGINA_VERSOES, "instalador": instalador,
            "de_teste": bool(rel.get("prerelease"))}


def _sha256(caminho: str) -> str:
    h = hashlib.sha256()
    with open(caminho, "rb") as f:
        for bloco in iter(lambda: f.read(1024 * 1024), b""):
            h.update(bloco)
    return h.hexdigest()


def confere(caminho: str, inst: dict) -> bool:
    """Tamanho e SHA-256 iguais aos publicados. Sem SHA-256 publicado, nunca confere (1.6.1)."""
    if not os.path.isfile(caminho) or not inst.get("sha256"):
        return False
    if inst.get("bytes") and os.path.getsize(caminho) != inst["bytes"]:
        return False
    return _sha256(caminho) == inst["sha256"]


def baixar(info: dict, pasta: str, progresso=lambda feito, total: None, timeout: float = 60) -> str:
    """Baixa o instalador da versão para `pasta` e confere tamanho e SHA-256. Se já estiver lá, conferido, reaproveita."""
    inst = (info or {}).get("instalador")
    if not inst or not inst.get("url"):
        raise ErroAtualizacao("Esta versão ainda não tem o instalador anexado. Tente de novo daqui a alguns minutos.")
    if inst.get("bytes", 0) > TAMANHO_MAXIMO:
        raise ErroAtualizacao("O instalador anunciado é grande demais; baixe pela página da versão.")
    esperado = f"{PREFIXO_DOWNLOAD}v{info.get('versao')}/{inst.get('nome')}"     # exatamente esta versão
    if (not seguranca.url_permitida(inst["url"], (PREFIXO_DOWNLOAD,)) or inst["url"] != esperado
            or not RE_INSTALADOR.match(inst.get("nome") or "")
            or RE_INSTALADOR.match(inst["nome"]).group(1) != info.get("versao")):
        raise ErroAtualizacao("O instalador anunciado não vem da página de versões do SIAPP. Nada foi baixado.")
    if not inst.get("sha256"):
        raise ErroAtualizacao("O GitHub não informou a assinatura (SHA-256) do instalador. Tente de novo mais tarde "
                              "ou baixe pela página da versão.")
    if not mais_nova(str(info.get("versao") or ""), str(info.get("atual") or "0")):
        raise ErroAtualizacao("Esta não é uma versão mais nova que a sua. Nada foi baixado.")
    os.makedirs(pasta, exist_ok=True)
    destino = os.path.join(pasta, inst["nome"])
    if confere(destino, inst):
        progresso(inst.get("bytes", 0), inst.get("bytes", 0))
        return destino
    parcial = destino + ".part"
    try:
        with requests.get(inst["url"], stream=True, timeout=(30, timeout)) as r:
            r.raise_for_status()
            total = inst.get("bytes") or int(r.headers.get("Content-Length") or 0)
            feito = 0
            with open(parcial, "wb") as f:
                for bloco in r.iter_content(512 * 1024):
                    f.write(bloco)
                    feito += len(bloco)
                    if feito > TAMANHO_MAXIMO or (inst.get("bytes") and feito > inst["bytes"]):
                        raise ErroAtualizacao("O download passou do tamanho esperado e foi interrompido.")
                    progresso(feito, total)
    except requests.exceptions.RequestException as e:
        raise ErroAtualizacao(f"O download parou ({type(e).__name__}). Tente de novo.") from e
    if not confere(parcial, inst):
        try:
            os.remove(parcial)
        except OSError:
            pass
        raise ErroAtualizacao("O arquivo baixado não confere com o publicado no GitHub (tamanho ou SHA-256). "
                              "Nada foi instalado; tente de novo.")
    os.replace(parcial, destino)
    return destino


def comando_instalar(caminho: str) -> list[str]:
    return [caminho, *PARAMETROS_INSTALADOR]
