"""
Regras de segurança usadas em vários lugares do SIAPP (1.6.1).

- Abrir no programa do computador: só tipos de arquivo de documento, imagem, planilha e dados (lista
  de permitidos). Programa, script, atalho ou tipo desconhecido não abre por aqui: a pessoa usa
  "Mostrar na pasta" e decide.
- Marca "veio da internet" (Windows): os arquivos baixados do REATE ganham a mesma marca que o
  navegador põe. O Office abre em modo protegido e não roda macro de arquivo baixado.
- ZIP: leitura com limite de quantidade de arquivos, de tamanho por arquivo e de tamanho total, para
  um ZIP pequeno não virar gigabytes na memória.
- Endereços: download só de endereços HTTPS esperados.

Detalhe em docs/seguranca.md.
"""

from __future__ import annotations

import os
import re
import sys
import zipfile

# o que dá para abrir no programa padrão: documentos, imagens, planilhas, dados e compactados
EXTENSOES_ABRIVEIS = frozenset({
    ".pdf", ".tif", ".tiff", ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp",
    ".txt", ".csv", ".tsv", ".json", ".geojson", ".md", ".dat", ".asc", ".log",
    ".las", ".lis", ".dlis", ".sgy", ".segy", ".tpr",
    ".xls", ".xlsx", ".xlsm", ".ods", ".doc", ".docx", ".odt", ".rtf", ".ppt", ".pptx", ".odp",
    ".zip", ".rar", ".7z", ".gz", ".tar",
    ".glb", ".gltf", ".obj", ".grdecl", ".inc", ".dwg", ".dxf", ".kml", ".kmz", ".shp", ".dbf", ".prj",
})
# páginas e figuras abrem no navegador, onde script roda: só as que o próprio SIAPP gravou (memória de cálculo,
# figuras exportadas), nunca as que vieram de fora
EXTENSOES_PROPRIAS = frozenset({".html", ".htm", ".svg", ".xml"})
# tipos do Office que podem ter macro: só abrem com a marca "veio da internet" (modo protegido)
EXTENSOES_COM_MACRO = frozenset({".xls", ".xlsm", ".doc", ".ppt"})

MENSAGEM_NAO_ABRE = ("Por segurança, o SIAPP só abre por aqui documentos, imagens, planilhas e dados. "
                     "Use “Mostrar na pasta” e abra o arquivo por sua conta, se confiar nele.")


def pode_abrir(caminho: str, proprio: bool = False) -> bool:
    """Tipo de arquivo que o SIAPP aceita abrir no programa padrão do computador. `proprio`: arquivo gravado pelo
    próprio SIAPP (aceita também página e figura)."""
    ext = os.path.splitext(str(caminho or ""))[1].lower()
    return ext in EXTENSOES_ABRIVEIS or (proprio and ext in EXTENSOES_PROPRIAS)


def preparar_baixado(caminho: str, origem: str) -> None:
    """Antes de abrir um arquivo baixado de fora: põe a marca "veio da internet" se ainda não tiver. No Windows,
    tipo do Office que pode ter macro só abre com a marca (em disco que não aceita a marca, não abre por aqui)."""
    if tem_marca_da_internet(caminho):
        return
    marcou = marcar_vindo_da_internet(caminho, origem)
    if (sys.platform == "win32" and not marcou
            and os.path.splitext(caminho)[1].lower() in EXTENSOES_COM_MACRO):
        raise PermissionError("Este disco não aceita a marca de arquivo baixado da internet, e o arquivo pode ter "
                              "macros. Abra-o pelo Explorador (Mostrar na pasta), se confiar nele.")


def marcar_vindo_da_internet(caminho: str, origem: str = "") -> bool:
    """Põe no arquivo a marca "baixado da internet" do Windows (Zone.Identifier, zona 3), a mesma que o
    navegador põe. Fora do Windows, ou se o disco não aceitar (pendrive FAT), não faz nada. True = marcou."""
    if sys.platform != "win32" or not os.path.isfile(caminho):
        return False
    origem = re.sub(r"[\r\n]", "", origem or "")
    texto = "[ZoneTransfer]\r\nZoneId=3\r\n" + (f"HostUrl={origem}\r\n" if origem else "")
    try:
        with open(caminho + ":Zone.Identifier", "w", encoding="utf-8") as f:
            f.write(texto)
        return True
    except OSError:
        return False


def tem_marca_da_internet(caminho: str) -> bool:
    if sys.platform != "win32":
        return False
    try:
        with open(caminho + ":Zone.Identifier", encoding="utf-8", errors="ignore") as f:
            return "ZoneId=" in f.read()
    except OSError:
        return False


class ZipGrandeDemais(ValueError):
    """O ZIP passa dos limites de segurança."""


def ler_zip(z: zipfile.ZipFile, filtro=None, max_arquivos: int = 5000, max_item: int = 300 * 1024 * 1024,
            max_total: int = 1024 * 1024 * 1024) -> dict[str, bytes]:
    """Lê os arquivos do ZIP que passam no `filtro(nome)` (todos, sem filtro), com limites: quantidade de
    arquivos, tamanho de cada um e tamanho total descompactado. Pastas são puladas. Nome → conteúdo."""
    infos = [i for i in z.infolist() if not i.is_dir() and (filtro is None or filtro(i.filename))]
    if len(z.infolist()) > max_arquivos:
        raise ZipGrandeDemais(f"O ZIP tem arquivos demais ({len(z.infolist())}).")
    total = 0
    saida = {}
    for i in infos:
        if i.file_size > max_item:
            raise ZipGrandeDemais(f"{i.filename} passa de {max_item // (1024 * 1024)} MB descompactado.")
        total += i.file_size
        if total > max_total:
            raise ZipGrandeDemais(f"O ZIP passa de {max_total // (1024 * 1024)} MB descompactado.")
        saida[i.filename] = z.read(i)          # o zipfile lê no máximo o tamanho declarado
    return saida


def url_permitida(url: str, prefixos: tuple[str, ...]) -> bool:
    """O endereço começa por um dos prefixos esperados (todos HTTPS no programa), sem truques: usuário@host,
    barra invertida, "." ou ".." no caminho (o requests resolveria "../" e sairia do repositório), escapes
    %xx, consulta ou fragmento."""
    url = str(url or "")
    partes = url.split("/", 3)
    if len(partes) < 4 or "@" in partes[2] or "\\" in url or "%" in url or "?" in url or "#" in url:
        return False
    if any(seg in (".", "..") for seg in partes[3].split("/")):
        return False
    return any(url.startswith(p) for p in prefixos)
