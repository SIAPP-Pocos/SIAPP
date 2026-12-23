"""
Cópia mensal dos dados da ANP, publicada no repositório Comunidade (2.0).

Um robô do SIAPP Comunidade copia todo mês o cadastro de poços e a produção (por poço e por zona) da ANP e publica em
Releases, na etiqueta fixa `dados-anp`: um `indice.json` e um arquivo .csv.gz por ano (terra e mar juntos), com o
SHA-256 de cada um. Os valores são os da ANP. O SIAPP baixa daqui primeiro, porque o índice diz o que mudou (o site da
ANP não diz) e cada ano vem num arquivo só; a ANP fica de reserva (`producao.py`, `pocos.py`).

A cópia local fica em `Acervo comum\\fontes\\anp\\comunidade\\` e serve a todos os projetos. Cada arquivo é conferido
com o SHA-256 do índice ao baixar e ao ler. O nome do arquivo muda quando o conteúdo muda.
"""

from __future__ import annotations

import gzip
import hashlib
import io
import json
import os
import re
import threading
import time
import zlib
from datetime import datetime, timezone

from .projeto import ler_json

PREFIXO = "https://github.com/SIAPP-Pocos/Comunidade/releases/download/dados-anp/"
PAGINA = "https://github.com/SIAPP-Pocos/Comunidade/releases/tag/dados-anp"
PASTA = os.path.join("fontes", "anp", "comunidade")
FORMATO = 1
HORAS_CONFERIR = 24             # de quanto em quanto tempo o SIAPP procura uma cópia nova sozinho
DIAS_COPIA_PARADA = 90          # cópia mais velha que isso: o robô parou, e os anos recentes vêm da ANP
MAX_INDICE = 5 * 1024 * 1024
MAX_ARQUIVO = 100 * 1024 * 1024
MAX_ABERTO = 500 * 1024 * 1024
TIPOS = ("poco", "zona")
_NOME = {"cadastro": re.compile(r"cadastro-pocos-[0-9a-f]{6,64}\.csv\.gz"),
         "poco": re.compile(r"producao-poco-(\d{4})-[0-9a-f]{6,64}\.csv\.gz"),
         "zona": re.compile(r"producao-zona-(\d{4})-[0-9a-f]{6,64}\.csv\.gz")}
_trava = threading.Lock()       # duas janelas, ou a atualização automática e um clique, ao mesmo tempo


class ErroCopia(ValueError):
    """A cópia da Comunidade não pôde ser usada (sem conexão, arquivo que não confere…)."""


class Cancelado(Exception):
    pass


def quando(iso: str | None) -> float:
    """Segundos desde 1970 de uma data ISO, com ou sem fuso ("Z" aceito); 0 se não der para ler."""
    try:
        return datetime.fromisoformat(str(iso or "").replace("Z", "+00:00")).timestamp()
    except (ValueError, OSError, OverflowError):
        return 0.0


def _item(tipo: str, reg, ano: str = "") -> dict:
    """Um arquivo do índice, conferido: o nome e o SHA-256 têm de ter a forma esperada (viram caminho e endereço)."""
    m = _NOME[tipo].fullmatch(str(reg.get("arquivo") or "")) if isinstance(reg, dict) else None
    sha = str(reg.get("sha256") or "").lower() if m else ""
    if not m or not re.fullmatch(r"[0-9a-f]{64}", sha) or (tipo != "cadastro" and m.group(1) != ano):
        raise ErroCopia("A lista de arquivos da cópia da Comunidade não está no formato esperado.")
    out = {"tipo": tipo, "arquivo": m.group(0), "sha256": sha, "bytes": int(reg.get("bytes") or 0),
           "linhas": int(reg.get("linhas") or 0)}
    if tipo == "cadastro":
        return out
    meses = [x for x in reg.get("meses") or [] if isinstance(x, str) and re.fullmatch(ano + r"-\d{2}", x)]
    return {**out, "ano": int(ano), "meses": meses}


def ler_indice(dados: bytes) -> dict:
    """{"gerado_em", "cadastro": item, "poco": {ano: item}, "zona": {ano: item}}."""
    try:
        d = json.loads(dados.decode("utf-8"))
        if d.get("formato") != FORMATO:
            raise ErroCopia("A cópia da Comunidade mudou de formato: é preciso uma versão mais nova do SIAPP.")
        ind = {"gerado_em": str(d["gerado_em"]), "cadastro": _item("cadastro", d["cadastro"])}
        for t in TIPOS:
            ind[t] = {int(a): _item(t, reg, a) for a, reg in d["producao_" + t].items()}
    except ErroCopia:
        raise
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise ErroCopia("A lista de arquivos da cópia da Comunidade não pôde ser lida.") from e
    if not quando(ind["gerado_em"]):
        raise ErroCopia("A lista de arquivos da cópia da Comunidade não diz a data.")
    return ind


class CopiaANP:
    """Lê a cópia mensal, com cache no acervo comum. `ErroCopia` quando ela não serve: aí vale a ANP."""

    def __init__(self, pasta_comum: str, sessao=None, progresso=None, cancelar=None, timeout: float = 60):
        import requests
        self.pasta = os.path.join(pasta_comum, PASTA)
        self.sessao = sessao or requests.Session()
        self.progresso = progresso or (lambda texto: None)
        self.cancelar = cancelar or (lambda: False)
        self.timeout = timeout
        self.baixados_bytes = 0
        self._indice: dict | None = None

    # ------------------------------------------------------------------ índice
    def guardado(self) -> tuple[dict | None, float]:
        """O último índice baixado e quando foi conferido (sem internet)."""
        d = ler_json(os.path.join(self.pasta, "conferido.json"), {})
        em = d.get("em") if isinstance(d, dict) else None
        try:
            with open(os.path.join(self.pasta, "indice.json"), "rb") as f:
                return ler_indice(f.read()), float(em) if isinstance(em, (int, float)) else 0.0
        except (OSError, ErroCopia):
            return None, 0.0

    def indice(self, horas: float = 0) -> dict:
        """O índice da cópia. Com `horas`, vale o guardado se foi conferido há menos tempo que isso."""
        if self._indice is not None:
            return self._indice
        guardado, em = self.guardado()
        if guardado and 0 <= time.time() - em < horas * 3600:
            self._indice = guardado
            return guardado
        dados = self._baixar("indice.json", MAX_INDICE)
        ind = ler_indice(dados)
        with _trava:
            self._gravar("indice.json", dados)
            self._gravar("conferido.json", json.dumps({"em": time.time()}).encode())
        self._indice = ind
        return ind

    def conferir_de_novo(self) -> None:
        """Um arquivo falhou: na próxima vez, o índice é baixado de novo em vez de valer o guardado."""
        self._gravar("conferido.json", b'{"em": 0}')

    def parada(self) -> bool:
        """A cópia ficou velha? (o robô parou: os anos recentes podem estar desatualizados)"""
        return time.time() - quando(self.indice()["gerado_em"]) > DIAS_COPIA_PARADA * 86400

    def arquivos(self, tipo: str = "poco", ano_ini: int | None = None, ano_fim: int | None = None) -> list[dict]:
        """Os arquivos de produção ("poco" ou "zona"), um por ano, com o país inteiro."""
        return [i for a, i in sorted(self.indice()[tipo].items())
                if (ano_ini is None or a >= ano_ini) and (ano_fim is None or a <= ano_fim)]

    # ------------------------------------------------------------------ arquivos
    def bytes(self, item: dict, rotulo: str = "") -> bytes:
        """O CSV de um arquivo do índice, descompactado e conferido com o SHA-256."""
        nome = item["arquivo"]
        with _trava:
            dados = self._ler(nome, item["sha256"])
            if dados is None:
                dados = self._baixar(nome, MAX_ARQUIVO, rotulo)
                if hashlib.sha256(dados).hexdigest() != item["sha256"]:
                    raise ErroCopia(f"O arquivo {nome} não confere com o publicado.")
                self._gravar(nome, dados)
                self._limpar(nome)
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(dados)) as f:
                aberto = f.read(MAX_ABERTO + 1)
        except (OSError, EOFError, zlib.error) as e:
            raise ErroCopia(f"O arquivo {nome} não abre.") from e
        if len(aberto) > MAX_ABERTO:
            raise ErroCopia(f"O arquivo {nome} é grande demais.")
        return aberto

    def _ler(self, nome: str, sha: str) -> bytes | None:
        try:
            with open(os.path.join(self.pasta, nome), "rb") as f:
                dados = f.read()
        except OSError:
            return None
        return dados if hashlib.sha256(dados).hexdigest() == sha else None

    def _gravar(self, nome: str, dados: bytes) -> None:
        """Sem espaço ou sem permissão, segue sem a cópia local."""
        try:
            os.makedirs(self.pasta, exist_ok=True)
            tmp = os.path.join(self.pasta, f"{nome}.{os.getpid()}.tmp")
            with open(tmp, "wb") as f:
                f.write(dados)
            os.replace(tmp, os.path.join(self.pasta, nome))
        except OSError:
            pass

    def _limpar(self, nome: str) -> None:
        """Apaga a cópia anterior do mesmo ano (mesmo nome, outro final)."""
        inicio = nome[:-len(".csv.gz")].rsplit("-", 1)[0] + "-"
        try:
            for n in os.listdir(self.pasta):
                if n != nome and n.startswith(inicio) and n.endswith(".csv.gz"):
                    os.remove(os.path.join(self.pasta, n))
        except OSError:
            pass

    def _baixar(self, nome: str, limite: int, rotulo: str = "") -> bytes:
        import requests
        if self.cancelar():
            raise Cancelado()
        partes, n = [], 0
        try:
            r = self.sessao.get(PREFIXO + nome, timeout=(15, self.timeout), stream=True)
            try:
                if r.status_code != 200:
                    raise ErroCopia(f"O GitHub respondeu HTTP {r.status_code} para a cópia da Comunidade.")
                for bloco in r.iter_content(1 << 16):
                    if self.cancelar():
                        raise Cancelado()
                    partes.append(bloco)
                    n += len(bloco)
                    if n > limite:
                        raise ErroCopia(f"O arquivo {nome} é maior que o esperado.")
                    if rotulo and n % (1 << 20) < (1 << 16):
                        self.progresso(f"{rotulo} ({n / 1e6:.0f} MB)")
            finally:
                r.close()
        except requests.exceptions.RequestException as e:
            raise ErroCopia(f"Sem conexão com a cópia da Comunidade ({type(e).__name__}).") from e
        self.baixados_bytes += n
        return b"".join(partes)


def data_da_copia(indice: dict) -> str:
    """'2026-12-22T15:20:39Z' → '22/12/2026'."""
    return datetime.fromtimestamp(quando(indice["gerado_em"]), timezone.utc).strftime("%d/%m/%Y")
