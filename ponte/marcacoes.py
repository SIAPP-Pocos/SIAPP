"""Marcações do usuário no mapa da aba Poços."""

from __future__ import annotations

import os

from motor import marcacoes as mmk

from .base import ErroUsuario, resposta_segura


def _com_erro(func, *args, **kw):
    try:
        return func(*args, **kw)
    except mmk.ErroMarcacoes as e:
        raise ErroUsuario(str(e)) from e


class MarcacoesAPI:
    @resposta_segura
    def marcacoes_listar(self):
        self._exigir_projeto()
        return {"marcacoes": _com_erro(mmk.listar, self._projeto.pasta), "tipos": mmk.TIPOS, "cores": mmk.COR_PADRAO}

    @resposta_segura
    def marcacao_salvar(self, marcacao: dict):
        """Cria ou troca uma marcação."""
        self._exigir_projeto()
        return {"marcacao": _com_erro(mmk.salvar, self._projeto.pasta, marcacao)}

    @resposta_segura
    def marcacao_apagar(self, ident: str):
        self._exigir_projeto()
        _com_erro(mmk.apagar, self._projeto.pasta, str(ident))
        return {}

    @resposta_segura
    def marcacao_pocos(self, geometry: dict):
        """O poço do cadastro mais perto do ponto, ou os que ficam dentro da área."""
        self._exigir_projeto()
        return _com_erro(lambda: mmk.pocos(self._banco, mmk.geometria(geometry)))

    @resposta_segura
    def marcacao_medir(self, geometry: dict):
        """Comprimento ou área de um item de uma camada importada."""
        self._exigir_projeto()
        return _com_erro(mmk.medir_feicao, geometry)

    @resposta_segura
    def marcacoes_exportar(self, formato: str, com_restritas: bool = False):
        self._exigir_projeto()
        if formato not in mmk.FORMATOS:
            raise ErroUsuario("Formato desconhecido.")
        saida = self._saida_mapa("marcacoes", mmk.FORMATOS[formato])
        r = _com_erro(mmk.exportar, self._projeto.pasta, saida, formato, com_restritas is True)
        self._projeto.registrar("exportou_marcacoes", formato=formato, n=r["n"], arquivo=self._projeto.rel(saida))
        return {**r, "arquivo": os.path.relpath(saida, self._projeto.pasta).replace(os.sep, "/")}
