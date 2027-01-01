"""
A API exposta à janela: `window.pywebview.api.<função>()` no JavaScript.

Cada área fica num módulo próprio (catalogo, documentos, vocabulario…) e a
classe API apenas junta as partes. Atributos com "_" não são expostos.
"""

from __future__ import annotations

import os
import sqlite3

import webview

from motor import agp as magp
from motor import arquivos_baixados as ma
from motor import banco as mb
from motor import dados_poco as mdp
from motor import documentos as md
from motor import nomes as mno
from motor import projeto as mp
from motor import reate, registro
from motor.downloads import FilaDownloads

from . import base
from .base import BaseAPI, ErroUsuario, mesma_pasta, resposta_segura
from .armazenamento import ArmazenamentoAPI
from .arquivos import ArquivosAPI
from .atualizacao import AtualizacaoAPI
from .envio import EnvioAPI
from .bases import BasesAPI
from .bloco import BlocoAPI
from .catalogo import CatalogoAPI
from .avaliacao_lote import LoteAPI
from .comunidade import ComunidadeAPI
from .consulta_banco import ConsultaBancoAPI
from .documentos import DocumentosAPI
from .externos import ExternosAPI
from .marcacoes import MarcacoesAPI
from .fatos import FatosAPI
from .ferramentas import FerramentasAPI
from .janelas import JanelasAPI
from .levantamento import LevantamentoAPI
from .memorial import MemorialAPI
from .perfis import PerfisAPI
from .pocos import PocosAPI
from .projetos import ProjetosAPI
from .rocha_geradora import RochaGeradoraAPI
from .secao import SecaoAPI
from .sintetico import SinteticoAPI
from .sismica import SismicaAPI
from .amarracao import AmarracaoAPI
from .sismica_reate import SismicaReateAPI
from .temperatura import TemperaturaAPI
from .tipos import TiposAPI
from .vocabulario import VocabularioAPI


# versão da regra de tipo pelo conteúdo (mp.tipo_arquivo); mudou a regra, sobe aqui e a abertura reconfere tudo
TIPO_CONFERIDO = "1"


class API(BaseAPI, LoteAPI, JanelasAPI, PocosAPI, CatalogoAPI, DocumentosAPI, VocabularioAPI, ComunidadeAPI,
          FatosAPI, PerfisAPI, LevantamentoAPI, SecaoAPI, FerramentasAPI,
          BlocoAPI, ExternosAPI, MarcacoesAPI, TiposAPI, ArquivosAPI, ProjetosAPI, AtualizacaoAPI, EnvioAPI, ConsultaBancoAPI,
          BasesAPI, MemorialAPI, SinteticoAPI, TemperaturaAPI,
          SismicaAPI, AmarracaoAPI, SismicaReateAPI, RochaGeradoraAPI, ArmazenamentoAPI):
    def __init__(self):
        self._janela = None
        self._janelas = {}            # abas destacadas em janela própria: {aba: janela}
        self._salvar_depois = {}
        self._prefs = None
        # do projeto aberto: existem desde o começo (None até abrir), em vez de nascer no meio do caminho
        self._projeto = None
        self._banco = None
        self._indice = None
        self._corretor = None
        self._saindo = False
        self._fila = FilaDownloads(self._emitir_download)
        self._fila_docs = md.FilaDocumentos(base.PASTA_TESSDATA, self._emitir_documento)

    @resposta_segura
    def info(self):
        return {"versao": mp.VERSAO_SIAPP, "bacias": sorted(reate.BACIAS),
                "nome_pasta_projeto": base.NOME_PASTA_PROJETO,
                "pasta_projeto": base.PASTA_PROJETO, "instalado": base.INSTALADO,
                "loja": base.NA_LOJA, "pasta_dados": base.PASTA_DADOS, "pasta_projetos": os.path.dirname(base.PASTA_PROJETO)}

    @resposta_segura
    def escolher_pasta(self):
        pasta_projeto = base.PASTA_PROJETO
        os.makedirs(pasta_projeto, exist_ok=True)
        escolha = self._janela.create_file_dialog(webview.FileDialog.FOLDER,
                                                  directory=pasta_projeto)
        if not escolha:
            return {"cancelado": True}
        pasta = escolha[0] if isinstance(escolha, (list, tuple)) else escolha
        if not mesma_pasta(pasta, pasta_projeto):
            raise ErroUsuario(
                f"Pasta recusada: {pasta}. Por enquanto o projeto precisa ficar "
                f"exatamente na pasta '{base.NOME_PASTA_PROJETO}' ({os.path.dirname(pasta_projeto)}). "
                f"Com o diálogo aberto nela, clique direto em 'Selecionar pasta' "
                f"sem entrar em nenhuma subpasta.")
        return self._abrir_projeto(pasta_projeto)

    def _abrir_projeto(self, pasta: str) -> dict:
        # cada passo avisa a janela (tela "Abrindo o projeto", com o que falta)
        passos = 5
        self._progresso_abertura(1, passos, f"Abrindo a pasta {os.path.basename(pasta)}")
        self._projeto = mp.Projeto.abrir_ou_criar(pasta)
        registro.configurar(self._projeto.pasta)
        registro.log.info("projeto aberto: %s (SIAPP %s)", self._projeto.pasta, mp.VERSAO_SIAPP)
        tam = os.path.getsize(self._projeto.caminho_banco) if os.path.isfile(self._projeto.caminho_banco) else 0
        self._progresso_abertura(2, passos, "Lendo o banco do projeto" + (f" ({tam / 1e6:.0f} MB)" if tam > 2e6 else ""))
        self._banco = mb.Banco(self._projeto.caminho_banco)
        n = self._banco.migrar_vocab_json(self._projeto.caminho_vocabulario)
        if n:
            registro.log.info("vocabulário do SIAPP 0.6 migrado para o banco: %d itens", n)
        self._progresso_abertura(3, passos, "Conferindo os arquivos baixados (só os novos ganham hash)")
        self._migrar_downloads()
        try:    # documentos baixados antes do leitor existir (ou lidos por um leitor mais antigo)
            lidos = mdp.ler_pendentes(self._banco, self._projeto.pasta, lambda k, n, rel: self._progresso_abertura(
                3, passos, f"Lendo os dados do poço nos formulários da ANP ({k} de {n})"))
            if lidos:
                registro.log.info("dados do poço: %d documento(s) lido(s) na abertura", len(lidos))
        except Exception:  # noqa: BLE001
            registro.log.exception("leitura dos dados do poço na abertura falhou")
        self._reler_agps(lambda k, n: self._progresso_abertura(
            3, passos, f"Relendo os AGPs com o leitor novo ({k} de {n}); só desta vez"))
        self._progresso_abertura(4, passos, "Conferindo o catálogo do REATE")
        self._migrar_pocos()
        self._reclassificar_acervo()
        comum = self._sincronizar_publicos()
        self._progresso_abertura(5, passos, "Carregando o índice de texto dos documentos")
        self._indice = md.Indice(os.path.join(self._projeto.pasta, "texto", "indice.sqlite"))
        self._carregar_corretor()
        if self._indice.recriado:   # estrutura do índice mudou de versão: refaz a partir dos textos
            self._progresso_abertura(5, passos, "Refazendo o índice de texto (estrutura nova)")
            self._reindexar_tudo()
        self._js("projetoAbertoEmOutraJanela", {"pasta": self._projeto.pasta})
        cfg = self._projeto.config
        return {"pasta": self._projeto.pasta, "bacia_anterior": cfg.get("bacia"),
                "criado": cfg.get("criado"), "autor": cfg.get("autor") or {}, "do_acervo_comum": comum}

    def _reler_agps(self, progresso=None) -> None:
        """AGPs lidos por uma versão anterior do leitor: relê da cópia do projeto. Uma falha não impede de abrir."""
        try:
            nomes = mno.do_projeto(self._banco, os.path.join(base.PASTA_RECURSOS, "estratigrafia.json"))
            n = magp.reler_pendentes(self._banco, self._projeto.pasta, nomes, progresso)
            if n:
                registro.log.info("AGP: %d arquivo(s) relido(s) da cópia do projeto", n)
            n = magp.atualizar_nomes(self._banco, nomes)
            if n:
                registro.log.info("AGP: %d unidade(s) ganharam o nome por extenso", n)
        except Exception:  # noqa: BLE001
            registro.log.exception("releitura dos AGPs falhou")

    def _sincronizar_publicos(self) -> dict | None:
        """1.8: Cadastro, Produção e Camadas: usa o que outro projeto do computador baixou depois e guarda no acervo
        comum o que este projeto tem de mais novo. Uma falha aqui não impede de abrir o projeto."""
        from motor import publico_comum as mpc
        try:
            usado = mpc.sincronizar(self._banco, self._projeto.pasta, base.pasta_acervo_comum())
        except (OSError, ValueError, sqlite3.Error):
            registro.log.exception("acervo comum: não deu para sincronizar cadastro, produção e camadas")
            return None
        if usado["cadastro"]:
            self._migrar_pocos()
        if any(usado.values()):
            self._projeto.registrar("usou_tabelas_do_acervo_comum",
                                    cadastro=bool(usado["cadastro"]), producao=usado["producao"], camadas=usado["camadas"])
        return usado

    @resposta_segura
    def panorama(self):
        """Números do projeto para a tela inicial."""
        self._exigir_projeto()
        b = self._banco
        arqs = b.arquivos()
        resumo = self._projeto.resumo_texto()
        return {
            "arquivos": {"total": len(arqs), "bytes": sum(a["bytes"] or 0 for a in arqs),
                         "por_tipo": {t: sum(1 for a in arqs if a["tipo"] == t)
                                      for t in ("documento", "perfil", "outro")}},
            "documentos": {"processados": len(resumo),
                           "paginas": sum(v.get("n_paginas", 0) for v in resumo.values())},
            "vocabulario": b.contar("vocab"),
            "fatos": b.contar("fatos"),
            "pocos": b.contar("pocos"),
            "curvas": b.contar("curvas"),
        }

    # ------------------------------------------------------ arquivos baixados
    def _registrar_arquivo_local(self, caminho: str, *, bacia: str, poco: str,
                                 caminho_remoto: str = "", baixado_em: str | None = None):
        rel = self._projeto.rel(caminho)
        poco_id, sha = self._id_poco(poco), mp.sha256_arquivo(caminho)
        self._banco.registrar_arquivo(
            rel, bacia=bacia, poco_id=poco_id, caminho_remoto=caminho_remoto,
            bytes_=os.path.getsize(caminho), sha256=sha,
            tipo=mp.tipo_arquivo(caminho), baixado_em=baixado_em)
        self._ler_dados_poco(rel, poco_id, sha)

    def _ler_dados_poco(self, rel: str, poco_id: str | None, sha256: str | None = None):
        """Documento com leitor de dados do poço (RFP, RFCP, Perfuração…): lê na hora (só texto
        embutido, frações de segundo). Falha de leitura fica registrada, não interrompe."""
        if mdp.leitor_para(rel) is None:
            return None
        try:
            r = mdp.ler_arquivo(self._banco, self._projeto.pasta, rel.replace(os.sep, "/"),
                                poco_id=poco_id, sha256=sha256)
        except Exception:  # noqa: BLE001 — um PDF estranho não pode derrubar o download
            registro.log.exception("leitura de dados do poço falhou: %s", rel)
            return None
        if r and r["erro"]:
            registro.log.info("dados do poço não lidos de %s: %s", rel, r["erro"])
        elif r:
            registro.log.info("dados do poço lidos de %s (%s): %d itens", rel, r["documento"], r["n"])
        return r

    def _ao_terminar_download(self, evento: dict):
        try:
            self._registrar_arquivo_local(evento["arquivo_local"], bacia=evento.get("bacia", ""),
                                          poco=evento.get("poco", ""),
                                          caminho_remoto=evento.get("caminho", ""))
        except OSError:
            registro.log.exception("não consegui registrar %s", evento.get("arquivo_local"))

    def _reclassificar_acervo(self):
        """Famílias de curva do levantamento pelo recursos/mnemonicos.json atual (o levantamento guarda os
        mnemônicos): uma família nova — ex.: as curvas interpretadas, 0.41 — vale sem levantar de novo."""
        import json as _json
        from motor import operador as mop
        from .perfis import CAMINHO_FAMILIAS
        try:
            with open(CAMINHO_FAMILIAS, encoding="utf-8") as f:
                versao = str(_json.load(f).get("versao", ""))
            if self._banco.meta("mnemonicos_versao", "") == versao:
                return
            n = mop.reclassificar_acervo(self._banco, self._cl())
            self._banco.definir_meta("mnemonicos_versao", versao)
            if n:
                registro.log.info("levantamento: famílias de %d arquivo(s) refeitas (mnemônicos v%s)", n, versao)
        except Exception:  # noqa: BLE001 — não pode impedir a abertura
            registro.log.exception("reclassificação do levantamento falhou")

    def _migrar_downloads(self):
        """Arquivos baixados antes do banco existir (ou copiados à mão para
        bruto/) entram na tabela arquivos, com hash. Roda a cada abertura, mas só
        calcula o hash do que ainda não está no banco."""
        conhecidos = {}
        # o tipo passou a vir do conteúdo (0.11.1): DLIS com extensão .tif vira perfil. A conferência completa
        # roda uma vez por versão da regra; depois, só nos arquivos cujo tamanho mudou (0.59: abertura rápida)
        completa = self._banco.meta("tipo_conferido", "") != TIPO_CONFERIDO
        for a in self._banco.arquivos():
            conhecidos[a["rel"]] = a
            caminho = os.path.join(self._projeto.pasta, a["rel"])
            if not os.path.isfile(caminho):
                continue
            if not completa and os.path.getsize(caminho) == (a["bytes"] or 0):
                continue
            if (t := mp.tipo_arquivo(caminho)) != a["tipo"]:
                self._banco.definir_tipo(a["rel"], t)
                registro.log.info("tipo de %s corrigido pelo conteúdo: %s -> %s", a["rel"], a["tipo"], t)
        if completa:
            self._banco.definir_meta("tipo_conferido", TIPO_CONFERIDO)
        origem = {mp.rel_padrao(v["arquivo_local"]): v
                  for v in self._projeto.registro_downloads().values()}
        for raiz, _, nomes in os.walk(self._projeto.pasta_bruto):
            for nome in nomes:
                if nome.endswith((".part", ".tmp")) or nome in ma.NOMES_REGISTRO:
                    continue
                caminho = os.path.join(raiz, nome)
                rel = self._projeto.rel(caminho)
                if rel in conhecidos:
                    continue
                bacia, poco = self._projeto.bacia_poco_de(rel)
                info = origem.get(rel, {})
                try:
                    self._registrar_arquivo_local(caminho, bacia=bacia, poco=poco,
                                                  caminho_remoto=info.get("caminho_remoto", ""),
                                                  baixado_em=info.get("baixado_em"))
                except OSError:
                    registro.log.exception("não consegui registrar %s", rel)
