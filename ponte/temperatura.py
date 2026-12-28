"""Ponte: mapa de temperatura pelos AGPs (aba Mapa)."""

from __future__ import annotations

import os
from datetime import datetime

from motor import temperatura as mte

from .base import ErroUsuario, resposta_segura
from .sintetico import _numero


class TemperaturaAPI:
    def _calcular_temperatura(self, p: dict | None) -> dict:
        self._exigir_projeto()
        p = p or {}
        ts, zm = _numero(p.get("superficie"), "Temperatura do terreno"), _numero(p.get("prof_minima"), "Profundidade mínima")
        try:
            return mte.mapa(self._banco, superficie=mte.SUPERFICIE_C if ts is None else ts,
                            prof_minima=mte.PROF_MINIMA_M if zm is None else zm, so_revistas=p.get("so_revistas") is True,
                            modo=p.get("modo") or "gradiente", profundidade=_numero(p.get("profundidade"), "Profundidade"))
        except mte.ErroTemperatura as e:
            raise ErroUsuario(str(e)) from e

    @resposta_segura
    def temperatura_mapa(self, parametros: dict | None = None):
        return {"mapa": mte.para_tela(self._calcular_temperatura(parametros))}

    @resposta_segura
    def temperatura_exportar(self, parametros: dict | None = None):
        r = self._calcular_temperatura(parametros)
        if not r["pocos"]:
            raise ErroUsuario("Não há poço para exportar.")
        pasta = os.path.join(self._projeto.pasta_de("exportacoes"), "mapas")
        os.makedirs(pasta, exist_ok=True)
        caminho = os.path.join(pasta, f"temperatura_{datetime.now():%Y%m%d-%H%M%S}.csv")
        with open(caminho, "w", encoding="utf-8-sig", newline="\n") as f:
            f.write(mte.csv_pocos(r))
        rel = self._projeto.rel(caminho).replace(os.sep, "/")
        self._projeto.registrar("exportou_temperatura", saida=rel, pocos=len(r["pocos"]), superficie=r["superficie"])
        return {"arquivo": rel, "pocos": len(r["pocos"])}
