"""Ponte: Acervo › Banco do projeto (indicadores, tabelas, um registro e CSV). Só leitura."""

from __future__ import annotations

import os

from motor import consulta_banco as mcb
from motor import pocos as mpo
from motor import projeto as mp

from .base import resposta_segura

BUSCA_MAX = 200


class ConsultaBancoAPI:
    @resposta_segura
    def banco_resumo(self):
        self._exigir_projeto()
        return mcb.resumo(self._banco)

    def _busca_banco(self, busca) -> tuple[str, str | None]:
        """O texto da busca e o poço que ele nomeia, se for um nome de poço em outra grafia."""
        texto = str(busca or "").strip()[:BUSCA_MAX]
        return texto, (mpo.resolver(self._banco, texto) if texto else None)

    @resposta_segura
    def banco_linhas(self, tabela: str, busca: str = "", ordem: str = "", pagina: int = 1):
        self._exigir_projeto()
        texto, poco = self._busca_banco(busca)
        return mcb.linhas(self._banco, str(tabela), texto, ordem, pagina, poco)

    @resposta_segura
    def banco_linha(self, tabela: str, id_: int):
        self._exigir_projeto()
        return mcb.linha(self._banco, str(tabela), id_)

    @resposta_segura
    def banco_exportar(self, tabela: str, busca: str = "", ordem: str = ""):
        """A tabela em exportacoes/banco/<tabela>.csv; com busca, só o que ela acha."""
        self._exigir_projeto()
        tabela = str(tabela)
        texto, poco = self._busca_banco(busca)
        if tabela not in mcb.TABELAS:
            raise ValueError("Essa tabela não existe no banco do projeto.")
        pasta = os.path.join(self._projeto.pasta_de("exportacoes"), "banco")
        os.makedirs(pasta, exist_ok=True)
        nome = tabela + (f"_{mp.nome_seguro(texto)[:40].strip().replace(' ', '_')}" if texto else "")
        destino = os.path.join(pasta, nome + ".csv")
        try:
            n = mcb.exportar(self._banco, tabela, destino, texto, ordem, poco)
        except PermissionError as e:
            raise ValueError(f"Não deu para gravar {nome}.csv. Se ele estiver aberto no Excel, feche e tente de novo.") from e
        rel = self._projeto.rel(destino).replace(os.sep, "/")
        self._projeto.registrar("exportou_banco", tabela=tabela, busca=texto, linhas=n, saida=rel)
        return {"arquivo": rel, "linhas": n}
