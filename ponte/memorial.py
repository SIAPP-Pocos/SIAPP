"""Ponte: memoriais de cálculo. Um só par de chamadas (mostrar e salvar) para todas as telas; cada tipo sabe buscar os
seus dados."""

from __future__ import annotations

import json
import os
from datetime import datetime

from motor import avaliacao as mav
from motor import bloco_volumetria as mbvol
from motor import memorial as mme
from motor import pocos as mpo
from motor import pressoes as mpr
from motor import producao as mprod
from motor import rocha_geradora as mrg
from motor import armazenamento as mar
from motor import projeto as mp

from .base import ErroUsuario, resposta_segura
from .comunidade import _abrir_no_sistema
from .sintetico import _numero

PASTA_MEMORIAIS = os.path.join("exportacoes", "memoriais")


class MemorialAPI:
    # cada método devolve o memorial pronto; `a` são os argumentos que a tela mandou
    def _memorial_avaliacao(self, a: dict) -> dict:
        reg = next((h for h in mav.execucoes(self._pasta_execucoes()) if h["id"] == a.get("id")), None)
        if reg is None:
            raise ErroUsuario("Avaliação não encontrada.")
        try:
            curvas = mav.carregar_curvas(self._pasta_execucoes(), reg["id"])
        except mav.ErroAvaliacao:
            curvas = None                                   # o memorial sai sem as somas e sem o exemplo
        return mme.avaliacao(reg, curvas, self._cache(reg.get("poco") or ""))

    def _memorial_lote(self, a: dict) -> dict:
        return mme.lote(self._lote(a.get("id")))

    def _memorial_volumetria(self, a: dict) -> dict:
        reg = self._registro_bloco(self._ident_bloco(a.get("id")))
        try:
            return mme.volumetria(mbvol.calcular(reg, a.get("informados"), a.get("co2"), a.get("camadas")))
        except mbvol.ErroVolumetria as e:
            raise ErroUsuario(str(e)) from e

    def _memorial_validacao(self, a: dict) -> dict:
        val = self._registro_bloco(self._ident_bloco(a.get("id"))).get("validacao")
        if not val:
            raise ErroUsuario("Rode a validação deste bloco primeiro.")
        return mme.validacao(val)

    def _memorial_secao(self, a: dict) -> dict:
        ident = str(a.get("id") or "")
        if not ident.startswith("secao_") or "/" in ident or "\\" in ident or ".." in ident:
            raise ErroUsuario("Seção inválida.")
        try:
            with open(os.path.join(self._pasta_execucoes(), ident + ".json"), encoding="utf-8") as f:
                return mme.secao(json.load(f))
        except OSError as e:
            raise ErroUsuario("Seção não encontrada.") from e

    def _memorial_producao_campo(self, a: dict) -> dict:
        return mme.producao_campo(mprod.resumo(self._banco, a.get("campo") or ""))

    def _memorial_producao_poco(self, a: dict) -> dict:
        pid = mpo.resolver(self._banco, a.get("poco") or "")
        return mme.producao_poco(mprod.do_poco(self._banco, pid), pid)

    def _memorial_gradiente(self, a: dict) -> dict:
        try:
            return mme.gradiente(a.get("grupos") or {}, a.get("poco") or "")
        except mpr.ErroPressao as e:
            raise ErroUsuario(str(e)) from e

    def _do_poco(self, a: dict, chave: str, falta: str) -> tuple[dict, str]:
        pid = mpo.resolver(self._banco, a.get("poco") or "")
        lista, k = self._dados_poco_ficha(pid)[chave], int(a.get("indice") or 0)
        if not 0 <= k < len(lista):
            raise ErroUsuario(falta)
        return lista[k], pid

    def _memorial_checkshot(self, a: dict) -> dict:
        return mme.checkshot(*self._do_poco(a, "checkshot", "Este poço não tem sísmica de poço lida."))

    def _memorial_sintetico(self, a: dict) -> dict:
        poco, r = self._calcular_sintetico(a.get("rel") or "", a.get("parametros"))
        return mme.sintetico(r, poco)

    def _memorial_amarracao(self, a: dict) -> dict:
        r = self._sismograma_na_linha(a)
        traco, ajuste = _numero(a.get("traco"), "Traço"), _numero(a.get("ajuste_ms"), "Ajuste") or 0.0
        c = self._comparar(r, int(traco or 0), _numero(a.get("de"), "De"), _numero(a.get("ate"), "Até"))
        k = next((i for i, x in enumerate(c["ajustes"]) if abs(x - ajuste) < 1e-6), None)
        return mme.amarracao(r, os.path.basename(self._linha_sismica().caminho), ajuste, c, None if k is None else c["valores"][k])

    def _memorial_temperatura(self, a: dict) -> dict:
        return mme.temperatura(self._calcular_temperatura(a.get("parametros")), a.get("poco") or "")

    def _memorial_geradora(self, a: dict) -> dict:
        bacia = a.get("bacia") or ""
        return mme.rocha_geradora(self._usar_geradora(bacia, mrg.detalhe, a.get("chave") or ""), bacia)

    def _memorial_armaz(self, a: dict) -> dict:
        bacia = a.get("bacia") or ""
        return mme.armazenamento(self._usar_armaz(bacia, mar.formacao, a.get("chave") or ""), bacia, mar.limites(self._banco))

    def _memorial_pvt(self, a: dict) -> dict:
        return mme.pvt(*self._do_poco(a, "pvt", "Este poço não tem análise PVT lida."))

    def _montar_memorial(self, tipo: str, argumentos: dict | None) -> dict:
        self._exigir_projeto()
        fn = {"avaliacao": self._memorial_avaliacao, "lote": self._memorial_lote, "volumetria": self._memorial_volumetria,
              "validacao": self._memorial_validacao, "secao": self._memorial_secao, "producao_campo": self._memorial_producao_campo,
              "producao_poco": self._memorial_producao_poco, "gradiente": self._memorial_gradiente, "checkshot": self._memorial_checkshot,
              "pvt": self._memorial_pvt, "sintetico": self._memorial_sintetico, "amarracao": self._memorial_amarracao,
              "temperatura": self._memorial_temperatura, "geradora": self._memorial_geradora, "armaz": self._memorial_armaz}.get(tipo)
        if fn is None:
            raise ErroUsuario("Memorial desconhecido.")
        try:
            return fn(argumentos or {})
        except mme.ErroMemorial as e:
            raise ErroUsuario(str(e)) from e

    @resposta_segura
    def memorial(self, tipo: str, argumentos: dict | None = None):
        """A conta de uma tela, com os valores usados, as unidades e as fontes."""
        return {"memorial": self._montar_memorial(tipo, argumentos)}

    @resposta_segura
    def memorial_salvar(self, tipo: str, argumentos: dict | None = None):
        """Grava o memorial como página HTML em exportacoes/memoriais/ e abre no navegador, para ler ou imprimir."""
        d = self._montar_memorial(tipo, argumentos)
        nome = mp.nome_seguro(f"{tipo}_{d['assunto']}_{datetime.now():%Y%m%d-%H%M%S}".replace(" ", "_"))
        caminho = os.path.join(self._projeto.pasta_de(PASTA_MEMORIAIS), nome + ".html")
        with open(caminho, "w", encoding="utf-8") as f:
            f.write(mme.pagina(d))
        rel = self._projeto.rel(caminho).replace(os.sep, "/")
        self._projeto.registrar("salvou_memorial", tipo=tipo, saida=rel)
        _abrir_no_sistema(caminho, proprio=True)             # HTML gravado pelo próprio SIAPP
        return {"arquivo": rel}
