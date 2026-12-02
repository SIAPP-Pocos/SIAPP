"""
Monta o pacote do SIAPP para a Microsoft Store (MSIX), a partir da pasta do PyInstaller (dist/SIAPP).

    py instalador/msix.py --versao 1.7.0 --origem dist/SIAPP --saida dist/SIAPP-1.7.0.msix \
        --identidade 12345Fulano.SIAPP --editor "CN=XXXXXXXX-XXXX-XXXX-XXXX-XXXXXXXXXXXX" --editor-nome "Fulano"

A identidade (nome do pacote, editor e nome do editor) é a que o Partner Center mostra em Gerenciamento de produto ›
Identidade do produto; sem os argumentos, vem das variáveis MSIX_IDENTIDADE, MSIX_EDITOR, MSIX_EDITOR_NOME e
MSIX_NOME_NA_LOJA (o nome reservado na loja; padrão "SIAPP"). A loja assina o pacote ao publicar: aqui ele sai sem assinatura.

O workflow `instalador` roda este script em toda versão; o workflow `loja` envia o pacote à loja quando a versão é
liberada para todos. Detalhe em docs/loja.md.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import shutil
import subprocess
import sys
from xml.sax.saxutils import escape, quoteattr

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ICONE_ICO = os.path.join(RAIZ, "recursos", "icone", "siapp.ico")
ICONE_PNG = os.path.join(RAIZ, "recursos", "icone", "siapp-256.png")
FUNDO = (43, 51, 58)                 # o papel do ícone (cor do canto do siapp-256.png)
DESCRICAO = ("Organiza o acervo público de poços da ANP (portal REATE): catálogo e download, leitura de documentos, "
             "perfis de poço, avaliação de formação, seção estratigráfica e bloco 3D.")
# identidade de teste (o workflow monta e confere o pacote mesmo antes de existir a identidade da loja)
IDENTIDADE_TESTE = ("SIAPP.Teste", "CN=SIAPP-teste", "SIAPP (teste)")

# imagens que o Windows usa para o aplicativo: nome → (largura, altura) em 100 %
IMAGENS = {
    "Square44x44Logo": (44, 44),       # menu Iniciar, barra de tarefas, lista de aplicativos
    "Square150x150Logo": (150, 150),   # bloco médio
    "Wide310x150Logo": (310, 150),     # bloco largo
    "StoreLogo": (50, 50),             # página do aplicativo e instalador
}
ESCALAS = (100, 200)
TAMANHOS_ALVO = (16, 24, 32, 48, 256)     # ícone pequeno no tamanho exato (barra de tarefas, Explorador)


def versao_msix(versao: str) -> str:
    """1.7.0 → 1.7.0.0 (a loja exige o quarto número zero)."""
    partes = str(versao).strip().split(".")
    if len(partes) != 3 or not all(p.isdigit() and int(p) <= 65535 for p in partes):
        raise ValueError(f"versão inválida para o pacote: {versao!r} (esperado X.Y.Z)")
    return ".".join(str(int(p)) for p in partes) + ".0"


def conferir_identidade(nome: str, editor: str, editor_nome: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9.\-]{3,50}", nome or ""):
        raise ValueError(f"nome do pacote inválido: {nome!r} (3 a 50 letras, números, ponto ou hífen)")
    if not re.fullmatch(r"CN=[^<>\"&\r\n]{1,8000}", editor or ""):
        raise ValueError(f"editor inválido: {editor!r} (começa com CN=)")
    if not (editor_nome or "").strip():
        raise ValueError("falta o nome do editor")


def manifesto(nome: str, editor: str, editor_nome: str, versao: str, exibido: str = "SIAPP") -> str:
    """O AppxManifest.xml do pacote. `exibido` é o nome reservado na loja."""
    conferir_identidade(nome, editor, editor_nome)
    a = quoteattr
    return f"""<?xml version="1.0" encoding="utf-8"?>
<Package xmlns="http://schemas.microsoft.com/appx/manifest/foundation/windows10"
         xmlns:uap="http://schemas.microsoft.com/appx/manifest/uap/windows10"
         xmlns:uap3="http://schemas.microsoft.com/appx/manifest/uap/windows10/3"
         xmlns:desktop="http://schemas.microsoft.com/appx/manifest/desktop/windows10"
         xmlns:rescap="http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities"
         IgnorableNamespaces="uap uap3 desktop rescap">
  <Identity Name={a(nome)} Publisher={a(editor)} Version={a(versao_msix(versao))} ProcessorArchitecture="x64" />
  <Properties>
    <DisplayName>{escape(exibido)}</DisplayName>
    <PublisherDisplayName>{escape(editor_nome)}</PublisherDisplayName>
    <Logo>Assets\\StoreLogo.png</Logo>
    <Description>{escape(DESCRICAO)}</Description>
  </Properties>
  <Dependencies>
    <TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.17763.0" MaxVersionTested="10.0.26100.0" />
  </Dependencies>
  <Resources>
    <Resource Language="pt-BR" />
  </Resources>
  <Applications>
    <Application Id="SIAPP" Executable="SIAPP.exe" EntryPoint="Windows.FullTrustApplication">
      <uap:VisualElements DisplayName={a(exibido)} Description={a(DESCRICAO)} BackgroundColor="transparent"
                          Square150x150Logo="Assets\\Square150x150Logo.png" Square44x44Logo="Assets\\Square44x44Logo.png">
        <uap:DefaultTile Wide310x150Logo="Assets\\Wide310x150Logo.png" ShortName="SIAPP" />
      </uap:VisualElements>
      <Extensions>
        <uap3:Extension Category="windows.appExecutionAlias" Executable="SIAPP.exe" EntryPoint="Windows.FullTrustApplication">
          <uap3:AppExecutionAlias>
            <desktop:ExecutionAlias Alias="siapp.exe" />
          </uap3:AppExecutionAlias>
        </uap3:Extension>
      </Extensions>
    </Application>
  </Applications>
  <Capabilities>
    <Capability Name="internetClient" />
    <rescap:Capability Name="runFullTrust" />
  </Capabilities>
</Package>
"""


def _quadros_do_ico():
    """Os desenhos do siapp.ico por tamanho (cada faixa de tamanho tem o seu desenho, ver recursos/icone/LEIA-ME.md)."""
    from PIL import Image
    quadros = {}
    with Image.open(ICONE_ICO) as ico:
        for tam in sorted(ico.info.get("sizes", ())):
            ico.size = tam
            ico.load()
            quadros[tam[0]] = ico.convert("RGBA").copy()
    return quadros


def _icone(lado: int, quadros: dict):
    """O ícone em `lado` px: o desenho da faixa mais próxima (de cima), reduzido com suavização."""
    from PIL import Image
    maiores = [t for t in quadros if t >= lado]
    origem = quadros[min(maiores)] if maiores else quadros[max(quadros)]
    return origem if origem.size == (lado, lado) else origem.resize((lado, lado), Image.LANCZOS)


def _imagem(largura: int, altura: int, quadros: dict):
    from PIL import Image
    if largura == altura:
        return _icone(largura, quadros)
    fundo = Image.new("RGBA", (largura, altura), FUNDO + (255,))
    lado = int(altura * 0.8)
    fundo.alpha_composite(_icone(lado, quadros), ((largura - lado) // 2, (altura - lado) // 2))
    return fundo


def gerar_imagens(pasta: str) -> list[str]:
    """Grava em `pasta` as imagens do pacote: o nome simples (100 %), as escalas e, no ícone pequeno, os tamanhos
    exatos. Devolve os nomes gravados."""
    quadros = _quadros_do_ico()
    os.makedirs(pasta, exist_ok=True)
    feitos = []

    def gravar(img, nome):
        img.save(os.path.join(pasta, nome), "PNG")
        feitos.append(nome)

    for nome, (w, h) in IMAGENS.items():
        gravar(_imagem(w, h, quadros), f"{nome}.png")
        for esc in ESCALAS:
            gravar(_imagem(w * esc // 100, h * esc // 100, quadros), f"{nome}.scale-{esc}.png")
    for lado in TAMANHOS_ALVO:
        img = _icone(lado, quadros)
        gravar(img, f"Square44x44Logo.targetsize-{lado}.png")
        gravar(img, f"Square44x44Logo.targetsize-{lado}_altform-unplated.png")
    return feitos


def achar_ferramenta(nome: str) -> str:
    """makeappx.exe / makepri.exe do Windows SDK (a versão mais nova instalada)."""
    achado = shutil.which(nome)
    if achado:
        return achado
    base = os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Windows Kits", "10", "bin")
    candidatos = glob.glob(os.path.join(base, "10.*", "x64", nome))

    def chave(c):
        v = os.path.basename(os.path.dirname(os.path.dirname(c)))
        return [int(x) for x in v.split(".") if x.isdigit()]
    if not candidatos:
        raise FileNotFoundError(f"não achei {nome} (Windows SDK)")
    return max(candidatos, key=chave)


def _rodar(cmd: list[str]) -> None:
    print("›", " ".join(cmd), flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    print(r.stdout[-4000:], r.stderr[-4000:], sep="\n", flush=True)
    if r.returncode != 0:
        raise RuntimeError(f"{os.path.basename(cmd[0])} saiu com {r.returncode}")


def gerar_pri(pasta_pacote: str, trabalho: str) -> bool:
    """resources.pri: diz ao Windows qual imagem usar em cada escala e tamanho. Indexa só o manifesto e as imagens
    (numa pasta à parte), não os milhares de arquivos do programa. False = não deu (o pacote sai só com os nomes
    simples das imagens, que funcionam, só que menos nítidos)."""
    try:
        makepri = achar_ferramenta("makepri.exe")
        so_imagens = os.path.join(trabalho, "pri")
        shutil.rmtree(so_imagens, ignore_errors=True)
        shutil.copytree(os.path.join(pasta_pacote, "Assets"), os.path.join(so_imagens, "Assets"))
        shutil.copy2(os.path.join(pasta_pacote, "AppxManifest.xml"), so_imagens)
        config = os.path.join(trabalho, "priconfig.xml")
        _rodar([makepri, "createconfig", "/cf", config, "/dq", "pt-BR", "/pv", "10.0.0", "/o"])
        _rodar([makepri, "new", "/pr", so_imagens, "/cf", config, "/mn", os.path.join(so_imagens, "AppxManifest.xml"),
                "/of", os.path.join(pasta_pacote, "resources.pri"), "/o"])
        return os.path.isfile(os.path.join(pasta_pacote, "resources.pri"))
    except Exception as e:  # noqa: BLE001
        print(f"aviso: resources.pri não foi gerado ({e}); o pacote usa só as imagens de nome simples", flush=True)
        for arq in glob.glob(os.path.join(pasta_pacote, "Assets", "*.*.png")):
            os.remove(arq)
        try:
            os.remove(os.path.join(pasta_pacote, "resources.pri"))
        except OSError:
            pass
        return False


def montar(origem: str, saida: str, versao: str, nome: str, editor: str, editor_nome: str, exibido: str,
           trabalho: str) -> str:
    """Copia o programa para uma pasta de pacote, põe o manifesto, as imagens e o resources.pri e roda o makeappx.
    Devolve a pasta do pacote (serve para registrar e testar sem empacotar)."""
    if not os.path.isfile(os.path.join(origem, "SIAPP.exe")):
        raise FileNotFoundError(f"não achei SIAPP.exe em {origem} (rode o PyInstaller antes)")
    pasta = os.path.join(trabalho, "pacote")
    shutil.rmtree(pasta, ignore_errors=True)
    shutil.copytree(origem, pasta)
    with open(os.path.join(pasta, "AppxManifest.xml"), "w", encoding="utf-8") as f:
        f.write(manifesto(nome, editor, editor_nome, versao, exibido))
    gerar_imagens(os.path.join(pasta, "Assets"))
    gerar_pri(pasta, trabalho)
    os.makedirs(os.path.dirname(os.path.abspath(saida)), exist_ok=True)
    _rodar([achar_ferramenta("makeappx.exe"), "pack", "/d", pasta, "/p", saida, "/o"])
    print(f"pacote: {saida} ({os.path.getsize(saida) / 1e6:.1f} MB)", flush=True)
    return pasta


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Monta o pacote MSIX do SIAPP para a Microsoft Store.")
    p.add_argument("--versao", required=True)
    p.add_argument("--origem", default=os.path.join(RAIZ, "dist", "SIAPP"))
    p.add_argument("--saida", required=True)
    p.add_argument("--identidade", default=os.environ.get("MSIX_IDENTIDADE", ""))
    p.add_argument("--editor", default=os.environ.get("MSIX_EDITOR", ""))
    p.add_argument("--editor-nome", default=os.environ.get("MSIX_EDITOR_NOME", ""))
    p.add_argument("--exibido", default=os.environ.get("MSIX_NOME_NA_LOJA", ""))
    p.add_argument("--trabalho", default=os.path.join(RAIZ, "build", "msix"))
    a = p.parse_args(argv)
    nome, editor, editor_nome = a.identidade, a.editor, a.editor_nome
    if not (nome and editor and editor_nome):
        print("sem a identidade da loja: monta com a identidade de teste (serve para conferir, não para enviar)")
        nome, editor, editor_nome = IDENTIDADE_TESTE
    montar(a.origem, a.saida, a.versao, nome, editor, editor_nome, a.exibido or "SIAPP", a.trabalho)
    return 0


if __name__ == "__main__":
    sys.exit(main())
