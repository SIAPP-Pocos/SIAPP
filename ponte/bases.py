"""Ponte: atualização automática do cadastro e da produção pela cópia mensal da Comunidade (2.0)."""

from __future__ import annotations

import os
import threading
from contextlib import contextmanager

from motor import comparacao as mcf
from motor import copia_anp as mcp
from motor import pocos as mpo
from motor import producao as mpr
from motor import publico_comum as mpc
from motor import registro

from . import base
from .base import resposta_segura


class BasesAPI:
    _trava_bases = threading.Lock()
    _parar_automatica = False

    @contextmanager
    def _bases_a_pedido(self):
        """Um clique em "baixar" passa na frente: a atualização automática para no arquivo em que está e continua da
        próxima vez."""
        self._parar_automatica = True
        with self._trava_bases:
            self._parar_automatica = False
            yield

    def _copia_anp(self, cancelar=None, progresso=None) -> mcp.CopiaANP:
        return mcp.CopiaANP(base.pasta_acervo_comum(), cancelar=cancelar, progresso=progresso)

    def _baixar_cadastro(self, copia: mcp.CopiaANP) -> dict:
        """O cadastro da cópia da Comunidade, para o projeto aberto."""
        item = copia.indice()["cadastro"]
        dados = copia.bytes(item, "Cadastro de poços da ANP")
        with open(os.path.join(self._projeto.pasta_de("cadastro"), "tabela-pocos.csv"), "wb") as f:
            f.write(dados)
        return self._importar_cadastro(dados, "anp:comunidade", copia=item["sha256"])

    @resposta_segura
    def bases_conferir(self):
        """Ao abrir o projeto e de tempos em tempos: procura uma cópia nova dos dados da ANP (no máximo uma vez por dia)
        e traz só o que mudou: o cadastro e a produção dos campos que o projeto já tem. Sem internet, não diz nada."""
        projeto, banco = self._projeto, self._banco
        if projeto is None:
            return {}
        if not self._preferencias().ler().get("bases_automaticas"):
            return {"desligado": True}
        if not self._trava_bases.acquire(blocking=False):
            return {"ocupado": True}

        def cancelar() -> bool:
            return self._parar_automatica or self._saindo or self._projeto is not projeto

        def progresso(texto: str) -> None:
            self._js("basesAtualizando", {"texto": texto})
        feito: dict = {}
        trabalhou = False
        try:
            copia = self._copia_anp(cancelar)
            indice = copia.indice(mcp.HORAS_CONFERIR)
            feito["copia_de"] = mcp.data_da_copia(indice)
            if mpc.cadastro_pendente(banco, indice):
                trabalhou = True
                progresso("Cadastro da ANP")
                copia.bytes(indice["cadastro"])          # baixa antes de conferir se o projeto ainda é o mesmo
                if cancelar():
                    raise mcp.Cancelado()
                feito["cadastro"] = self._baixar_cadastro(copia)["resumo"]
            pend = mpr.pendencias(banco, indice)
            if pend:
                trabalhou = True
                r = mpr.atualizar_campos(banco, copia, pend, progresso)
                feito["producao"] = r["campos"]
                if r["falhas"]:
                    registro.log.warning("bases: %d arquivo(s) da cópia falharam: %s", len(r["falhas"]), "; ".join(r["falhas"]))
                    copia.conferir_de_novo()
                if r["campos"]:
                    projeto.registrar("atualizou_producao_sozinho", campos=r["campos"], copia_de=feito["copia_de"])
                    mpc.publicar_producao(banco, base.pasta_acervo_comum())
            somados = mcf.totais(base.pasta_acervo_comum())      # só para quem já usa Comparar campos
            if somados is not None and mcf.pendentes(somados, copia):
                trabalhou = True
                feito["todos_os_campos"] = mcf.atualizar_da_copia(base.pasta_acervo_comum(), copia, progresso)
        except mcp.Cancelado:
            feito["parou"] = True
        except (mcp.ErroCopia, mpo.ErroCadastro, OSError) as e:
            registro.log.info("bases: a cópia da Comunidade não pôde ser usada agora: %s", e)
            feito["sem_copia"] = True
        finally:
            self._trava_bases.release()
            if trabalhou:
                self._js("basesAtualizando", {"texto": ""})
        return feito
