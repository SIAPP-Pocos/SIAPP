"""
Cópia de segurança de um projeto (2.0): um arquivo `.zip` só, com o que está na pasta do projeto, e a volta dele.

Dois tamanhos:
- `trabalho`: o banco, os textos lidos, as execuções, as exportações e as camadas que o usuário importou. Ficam de fora os
  arquivos que o SIAPP baixa de novo (REATE, ANP, EPE, IBGE, ICMBio) e as curvas já lidas de cada perfil (`pocos/`).
- `completa`: tudo isso mais os arquivos baixados.

Nos dois ficam de fora o que é do computador e não do projeto (preferências, registros de erro) e o índice de busca, que o
SIAPP refaz ao abrir. O que não é conhecido entra: na dúvida, o arquivo é do usuário.

A volta cria sempre um projeto novo: nunca escreve por cima de um que existe. O conteúdo é conferido antes (formato,
caminhos, tamanho) e só vira projeto quando tudo foi extraído.
"""

from __future__ import annotations

import glob
import json
import os
import re
import shutil
import sqlite3
import tempfile
import zipfile
import zlib
from contextlib import closing

from . import marcacoes
from .banco import MIGRACOES
from .camadas import minhas_restritas
from .falhas import MARCA_RESTRITA
from .projeto import ARQUIVO_CONFIG, VERSAO_SIAPP, Projeto, agora, ler_json, salvar_json
from .projetos import ErroProjeto, apelido_de_pasta, eh_projeto, nome_do_projeto

FORMATO = "siapp-copia"
VERSAO_FORMATO = 1
MANIFESTO = "siapp-copia.json"
MODOS = ("trabalho", "completa")
BANCO = "projeto.sqlite"
INDICE_CAMADAS = "sig/camadas.json"

MAX_ARQUIVOS = 500_000
MAX_MANIFESTO = 1_000_000
BLOCO = 1024 * 1024
FOLGA_DISCO = 200_000_000

# do computador, não do projeto; ou refeito sozinho ao abrir
_FORA_NOMES = {"preferencias.json", "atualizacao.json", "versao-nova.json", ".abriu", "leia-me.txt", MANIFESTO,
               "texto/indice.sqlite"}
_FORA_FINAIS = (".log", ".tmp", ".part", ".sqlite-wal", ".sqlite-shm", ".sqlite-journal")
# o que o SIAPP baixa ou lê de novo (fora da cópia `trabalho`)
_BAIXADOS = ("pocos/", "cadastro/", "fontes/")
_CAMADAS_PUBLICAS = ("sig/epe/", "sig/anp/", "sig/ibge/", "sig/icmbio/", "sig/sgb/", "sig/reate/")
_REGISTROS = ("bruto/registro_downloads.json", "bruto/registro_downloads.mudancas.jsonl")
_RESERVADOS = re.compile(r"^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$", re.I)


_ESTRAGADA = (zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError, RuntimeError)      # RuntimeError: com senha


class Cancelada(Exception):
    pass


def _entra(rel: str, modo: str) -> bool:
    baixo = rel.lower()
    if baixo in _FORA_NOMES or baixo.endswith(_FORA_FINAIS):
        return False
    if modo == "completa" or baixo in _REGISTROS:
        return True
    return not baixo.startswith(("bruto/", *_BAIXADOS, *_CAMADAS_PUBLICAS))


def _arquivos(pasta: str) -> list[tuple[str, int]]:
    """(caminho relativo com "/", bytes) de cada arquivo da pasta. Links não entram."""
    out = []
    for raiz, dirs, nomes in os.walk(pasta, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not os.path.islink(os.path.join(raiz, d)))
        for nome in sorted(nomes):
            caminho = os.path.join(raiz, nome)
            if os.path.islink(caminho):
                continue
            try:
                out.append((os.path.relpath(caminho, pasta).replace(os.sep, "/"), os.path.getsize(caminho)))
            except OSError:
                continue
    return out


def tamanhos(pasta: str) -> dict:
    """Quanto entra em cada tipo de cópia, antes de compactar."""
    if not eh_projeto(pasta):
        raise ErroProjeto("Essa pasta não é um projeto do SIAPP.")
    arquivos = _arquivos(pasta)
    out = {}
    for modo in MODOS:
        dentro = [b for rel, b in arquivos if _entra(rel, modo)]
        out[modo] = {"bytes": sum(dentro), "arquivos": len(dentro)}
    return out


def nome_sugerido(nome: str) -> str:
    return f"SIAPP - {apelido_de_pasta(nome)} - {agora()[:10]}.zip"


def _foto_do_banco(origem: str, destino: str) -> None:
    """Cópia íntegra de um banco que pode estar aberto (inclui o que ainda está no `-wal`)."""
    with closing(sqlite3.connect(origem, timeout=30)) as de, closing(sqlite3.connect(destino)) as para:
        de.backup(para)
        para.execute("PRAGMA journal_mode=DELETE")         # um arquivo só


def _restrito(pasta: str) -> tuple[set, tuple]:
    """(ids, começos de caminho) das camadas que o usuário importou e marcou como dado restrito."""
    regs = minhas_restritas(pasta)
    return {r["id"] for r in regs}, (*_blocos_restritos(pasta), *(c for r in regs for c in (r["arquivo"].lower(), f"sig/minhas/{r['id']}/".lower())))


def _blocos_restritos(pasta: str) -> list[str]:
    """Blocos montados com falha restrita: o registro guarda a linha."""
    out = []
    for c in glob.glob(os.path.join(glob.escape(pasta), "execucoes", "bloco_*.json")):
        try:
            with open(c, encoding="utf-8") as f:
                if MARCA_RESTRITA in f.read():
                    out.append(f"execucoes/{os.path.basename(c)}".lower())
        except (OSError, ValueError):
            continue
    return out


def restritos(pasta: str) -> dict:
    """O que há de dado restrito no projeto, para avisar antes de copiar."""
    try:
        marcas = sum(m["restrito"] for m in marcacoes.listar(pasta))
    except marcacoes.ErroMarcacoes:
        marcas = 0
    return {"camadas": [r["nome"] for r in minhas_restritas(pasta)], "marcacoes": marcas,
            "blocos": len(_blocos_restritos(pasta))}


def _indice_filtrado(caminho: str, modo: str, ids_fora: set):
    """O índice das camadas sem as que não vão na cópia: as públicas (cópia `trabalho`) e as de `ids_fora`."""
    idx = ler_json(caminho)
    if not isinstance(idx, dict) or not isinstance(idx.get("camadas"), dict):
        return None

    def vai(k, v):
        arq = str(v.get("arquivo", "") if isinstance(v, dict) else "").replace("\\", "/").lower()
        return k not in ids_fora and not (modo == "trabalho" and arq.startswith(_CAMADAS_PUBLICAS))
    return {**idx, "camadas": {k: v for k, v in idx["camadas"].items() if vai(k, v)}}


def salvar(pasta: str, destino: str, modo: str = "trabalho", *, nome: str = "", progresso=None, cancelar=None,
           sem_restritos: bool = False) -> dict:
    """Grava a cópia em `destino`. O arquivo só aparece com o nome final depois de completo e conferido. `sem_restritos` deixa
    de fora as camadas e marcações com dado restrito."""
    if modo not in MODOS:
        raise ErroProjeto("Tipo de cópia desconhecido.")
    if not eh_projeto(pasta):
        raise ErroProjeto("Essa pasta não é um projeto do SIAPP.")
    pasta, destino = os.path.realpath(pasta), os.path.abspath(destino)
    if not destino.lower().endswith(".zip"):
        destino += ".zip"
    onde = os.path.realpath(os.path.dirname(destino))
    if os.path.normcase(onde + os.sep).startswith(os.path.normcase(pasta + os.sep)):
        raise ErroProjeto("Guarde a cópia fora da pasta do projeto (outra pasta, pen drive ou nuvem).")
    ids_fora, comecos = _restrito(pasta) if sem_restritos else (set(), ())
    lista = [(rel, b) for rel, b in _arquivos(pasta) if _entra(rel, modo) and not (comecos and rel.lower().startswith(comecos))]
    fora = [rel for rel, _ in lista if _caminho_ruim(rel)]         # nome que o Windows não aceita: não voltaria
    lista = [(rel, b) for rel, b in lista if rel not in set(fora)]
    total, feito, n = sum(b for _, b in lista) or 1, 0, 0
    parcial = destino + ".part"

    def passo(bytes_):
        nonlocal feito
        feito += bytes_
        if cancelar and cancelar():
            raise Cancelada
        if progresso:
            progresso(min(1.0, feito / total), "Copiando")

    try:
        with tempfile.TemporaryDirectory(prefix="siapp-copia-") as tmp, \
                zipfile.ZipFile(parcial, "w", zipfile.ZIP_DEFLATED, allowZip64=True, compresslevel=6) as z:
            for rel, tam in lista:
                caminho = os.path.join(pasta, *rel.split("/"))
                novo = None
                if rel == INDICE_CAMADAS:
                    novo = _indice_filtrado(caminho, modo, ids_fora)
                elif rel == marcacoes.ARQUIVO and sem_restritos:
                    novo = marcacoes.sem_restritas(ler_json(caminho) or {})
                if novo is not None:
                    z.writestr(rel, json.dumps(novo, ensure_ascii=False))
                    n += 1
                    passo(tam)
                    continue
                if rel.lower().endswith(".sqlite"):
                    foto = os.path.join(tmp, "banco.sqlite")
                    if os.path.exists(foto):
                        os.remove(foto)
                    _foto_do_banco(caminho, foto)
                    caminho = foto
                try:
                    f = open(caminho, "rb")
                except FileNotFoundError:
                    fora.append(rel)
                    continue
                with f:
                    info = zipfile.ZipInfo.from_file(caminho, rel, strict_timestamps=False)
                    info.compress_type = zipfile.ZIP_DEFLATED
                    with z.open(info, "w", force_zip64=True) as s:
                        while pedaco := f.read(BLOCO):
                            s.write(pedaco)
                            passo(len(pedaco))
                n += 1
            z.writestr(MANIFESTO, json.dumps(
                {"formato": FORMATO, "versao": VERSAO_FORMATO, "modo": modo, "nome": nome or nome_do_projeto(pasta),
                 "siapp_versao": VERSAO_SIAPP, "criada": agora(), "arquivos": n, "bytes": feito}, ensure_ascii=False, indent=2))
        _conferir(parcial, progresso, cancelar)
        os.replace(parcial, destino)
    except sqlite3.Error as e:
        raise ErroProjeto(f"Não deu para ler o banco do projeto: {e}") from e
    finally:
        if os.path.exists(parcial):
            os.remove(parcial)
    return {"arquivo": destino, "modo": modo, "arquivos": n, "bytes": os.path.getsize(destino), "fora": fora}


def _conferir(caminho: str, progresso=None, cancelar=None) -> None:
    """Relê a cópia inteira (o zip guarda uma soma de verificação de cada arquivo)."""
    with zipfile.ZipFile(caminho) as z:
        _abrir_copia(z)
        infos = z.infolist()
        total, feito = sum(i.file_size for i in infos) or 1, 0
        for i in infos:
            with z.open(i) as f:
                while pedaco := f.read(BLOCO):
                    feito += len(pedaco)
                    if cancelar and cancelar():
                        raise Cancelada
                    if progresso:
                        progresso(feito / total, "Conferindo a cópia")


# ---------------------------------------------------------------------------------------------------------- volta
def _caminho_ruim(nome: str) -> bool:
    if not nome or "\\" in nome or ":" in nome or "\0" in nome or nome.startswith("/"):
        return True
    for parte in nome.split("/"):
        if parte in ("", ".", "..") or parte != parte.rstrip(" .") or _RESERVADOS.match(parte):
            return True
    return False


def _abrir_copia(z: zipfile.ZipFile) -> tuple[dict, list[zipfile.ZipInfo]]:
    """(manifesto, arquivos) de uma cópia, já conferidos. Levanta ErroProjeto se não for uma cópia do SIAPP."""
    try:
        info = z.getinfo(MANIFESTO)
        if info.file_size > MAX_MANIFESTO:
            raise ValueError
        m = json.loads(z.read(info).decode("utf-8"))
    except (KeyError, ValueError):
        raise ErroProjeto("Esse arquivo não é uma cópia de segurança do SIAPP.") from None
    if not isinstance(m, dict) or m.get("formato") != FORMATO:
        raise ErroProjeto("Esse arquivo não é uma cópia de segurança do SIAPP.")
    if not isinstance(m.get("versao"), int) or m["versao"] > VERSAO_FORMATO:
        raise ErroProjeto("Essa cópia foi feita por um SIAPP mais novo. Atualize o SIAPP para abri-la.")
    infos = [i for i in z.infolist() if not i.is_dir() and i.filename != MANIFESTO]
    if len(infos) > MAX_ARQUIVOS:
        raise ErroProjeto("Essa cópia tem arquivos demais para ser de um projeto do SIAPP.")
    vistos = set()
    for i in infos:
        tipo = (i.external_attr >> 16) & 0o170000
        chave = i.filename.lower()
        if _caminho_ruim(i.filename) or chave in vistos or tipo not in (0, 0o100000):
            raise ErroProjeto("Essa cópia tem um caminho inválido e não foi aberta.")
        vistos.add(chave)
    if ARQUIVO_CONFIG not in vistos:
        raise ErroProjeto("Essa cópia está incompleta: falta a configuração do projeto.")
    return m, infos


def previa(caminho: str) -> dict:
    """O que há numa cópia, sem extrair nada."""
    try:
        with zipfile.ZipFile(caminho) as z:
            m, infos = _abrir_copia(z)
    except (*_ESTRAGADA, OSError) as e:
        raise ErroProjeto("Não deu para abrir esse arquivo: não é um .zip ou está estragado.") from e
    return {"nome": str(m.get("nome") or "")[:60], "modo": m["modo"] if m.get("modo") in MODOS else "trabalho",
            "criada": str(m.get("criada") or "")[:19], "siapp_versao": str(m.get("siapp_versao") or "")[:20],
            "arquivos": len(infos), "bytes": sum(i.file_size for i in infos)}


def restaurar(caminho: str, raiz: str, nome: str, *, progresso=None, cancelar=None) -> str:
    """Cria em `raiz` um projeto novo com o conteúdo da cópia. Devolve a pasta."""
    nome = " ".join(str(nome or "").split())[:60]
    if len(nome) < 2:
        raise ErroProjeto("Dê um nome ao projeto (2 letras ou mais).")
    dados = previa(caminho)
    os.makedirs(raiz, exist_ok=True)
    if shutil.disk_usage(raiz).free < dados["bytes"] + FOLGA_DISCO:
        raise ErroProjeto(f"Falta espaço no disco: a cópia ocupa {dados['bytes'] / 1e9:.1f} GB aberta.")
    tmp = tempfile.mkdtemp(prefix=".restaurando-", dir=raiz)
    # a configuração sai com outro nome até o fim: uma pasta pela metade não aparece na lista de projetos
    provisorio = ARQUIVO_CONFIG + ".restaurando"
    try:
        with zipfile.ZipFile(caminho) as z:
            _, infos = _abrir_copia(z)
            total, feito = sum(i.file_size for i in infos) or 1, 0
            for i in infos:
                destino = os.path.join(tmp, *(provisorio if i.filename == ARQUIVO_CONFIG else i.filename).split("/"))
                os.makedirs(os.path.dirname(destino), exist_ok=True)
                with z.open(i) as f, open(destino, "wb") as s:
                    while pedaco := f.read(BLOCO):
                        s.write(pedaco)
                        feito += len(pedaco)
                        if cancelar and cancelar():
                            raise Cancelada
                        if progresso:
                            progresso(feito / total, "Restaurando")
        _conferir_banco(os.path.join(tmp, BANCO))
        cfg = ler_json(os.path.join(tmp, provisorio))
        if not isinstance(cfg, dict):
            raise ErroProjeto("Essa cópia está estragada: a configuração do projeto não abre.")
        cfg["nome"] = nome
        salvar_json(os.path.join(tmp, provisorio), cfg)
        base = apelido_de_pasta(nome)
        pasta, k = os.path.join(raiz, base), 2
        while os.path.exists(pasta):
            pasta, k = os.path.join(raiz, f"{base}-{k}"), k + 1
        os.rename(tmp, pasta)
        os.replace(os.path.join(pasta, provisorio), os.path.join(pasta, ARQUIVO_CONFIG))
    except _ESTRAGADA as e:
        raise ErroProjeto("A cópia está estragada: um arquivo dentro dela não abre.") from e
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    Projeto.abrir_ou_criar(pasta).registrar("restaurou_copia", copia=os.path.basename(caminho), criada=dados["criada"],
                                            modo=dados["modo"], arquivos=dados["arquivos"])
    return os.path.abspath(pasta)


def _conferir_banco(banco: str) -> None:
    if not os.path.isfile(banco):
        return                                              # projeto criado e nunca aberto: o banco nasce ao abrir
    try:
        with closing(sqlite3.connect(banco)) as c:
            if c.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ErroProjeto("A cópia está estragada: o banco do projeto não passou na conferência.")
            r = c.execute("SELECT valor FROM meta WHERE chave = 'versao_esquema'").fetchone()
            versao = int(r[0]) if r else 0
    except (sqlite3.Error, ValueError) as e:
        raise ErroProjeto("A cópia está estragada: o banco do projeto não abre.") from e
    if versao > len(MIGRACOES):
        raise ErroProjeto("Essa cópia foi feita por um SIAPP mais novo. Atualize o SIAPP para abri-la.")
