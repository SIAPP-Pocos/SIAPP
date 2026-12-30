"""Ponte: sismograma sintético (aba Perfis)."""

from __future__ import annotations

import os
from datetime import datetime

from motor import agp as magp
from motor import dados_poco as mdp
from motor import direcionais as mdi
from motor import perfis as mpf
from motor import projeto as mp
from motor import sintetico as msi
from motor import tempo as mte

from .base import ErroUsuario, resposta_segura


def _numero(v, nome: str) -> float | None:
    if v in (None, ""):
        return None
    try:
        return float(str(v).replace(",", "."))
    except ValueError as e:
        raise ErroUsuario(f"{nome}: escreva um número.") from e


class SinteticoAPI:
    def _poco_do_perfil(self, rel: str) -> str:
        poco = self._arquivo_perfil(rel)[1].get("poco_id") or ""
        if not poco:
            raise ErroUsuario("Não sei de que poço é este perfil.")
        return poco

    def _topos_sintetico(self, poco: str) -> list[dict]:
        """Os topos que você marcou, os do AGP e, sem AGP, os do RFP que têm nome."""
        saida = [{"nome": f["nome"], "md": f["prof_topo"], "fonte": "marcado por você", "nivel": ""}
                 for f in self._banco.fatos(poco, tipo="topo_formacao") if f["prof_topo"] is not None]
        agp = [{"nome": u["nome"], "md": u["topo"], "fonte": "AGP", "nivel": u.get("nivel") or ""} for u in magp.unidades_do_poco(self._banco, poco)
               if u["topo"] is not None and u["tip"] == "L"]
        rfp = [] if agp else [{"nome": t["nome"], "md": t["prof_topo"], "fonte": "RFP", "nivel": ""}
                              for t in mdp.itens_do_poco(self._banco, poco, "topo") if t["nome"] and t["prof_topo"] is not None]
        vistos = set()
        for t in agp + rfp:
            chave = (t["nome"], round(t["md"], 1))
            if chave not in vistos:
                vistos.add(chave)
                saida.append(t)
        return saida

    def _niveis_sintetico(self, poco: str) -> tuple[list[dict], str]:
        """(níveis, de onde): a sísmica de poço em SEG-Y ou, sem ela, a tabela de tempo do AGP do próprio poço."""
        niveis = [{"md": i["prof_topo"], "twt": i["valor"], "tvd": (i.get("extra") or {}).get("tvd")}
                  for i in mdp.itens_do_poco(self._banco, poco, "checkshot") if i["prof_topo"] is not None and i["valor"] is not None]
        if len(niveis) > 1:
            return niveis, "checkshot"
        agp = mte.tabelas(self._banco, poco).get(poco)
        return (agp["niveis"], "agp") if agp and agp["niveis"] else (niveis, "checkshot" if niveis else "")

    def _calcular_sintetico(self, rel: str, p: dict | None) -> tuple[str, dict]:
        poco, p = self._poco_do_perfil(rel), p or {}
        cache = self._cache(poco)
        disponiveis = msi.opcoes(cache, self._cl())

        def escolhida(familia: str) -> dict:
            pedida = p.get(familia) or {}
            for c in disponiveis[familia]:                   # só curvas que o SIAPP listou
                if all(c[k] == pedida.get(k) for k in ("arquivo", "quadro", "mnemonico")):
                    return c
            raise ErroUsuario("Escolha a curva de sônico." if familia == "DT" else "Escolha a curva de densidade.")
        f = _numero(p.get("frequencia"), "Frequência")
        try:
            r = msi.calcular(cache, escolhida("DT"), None if p.get("gardner") is True else escolhida("RHOB"),
                             frequencia=msi.FREQUENCIA if f is None else f, polaridade=p.get("polaridade") or "normal",
                             niveis=self._niveis_sintetico(poco)[0], trajetoria=mdi.do_poco(self._banco, poco),
                             topos=self._topos_sintetico(poco), topo=_numero(p.get("topo"), "De"), base=_numero(p.get("base"), "Até"))
        except (msi.ErroSintetico, mpf.ErroPerfil) as e:
            raise ErroUsuario(str(e)) from e
        return poco, r

    @resposta_segura
    def sintetico_info(self, rel: str):
        """As curvas que servem, em todos os perfis já abertos do poço, e o que há para amarrar no tempo."""
        poco = self._poco_do_perfil(rel)
        niveis, fonte = self._niveis_sintetico(poco)
        return {"poco": poco, "curvas": msi.opcoes(self._cache(poco), self._cl()), "frequencia": msi.FREQUENCIA,
                "checkshot": len(niveis), "fonte_tempo": fonte, "direcional": mdi.do_poco(self._banco, poco) is not None,
                "topos": len(self._topos_sintetico(poco))}

    @resposta_segura
    def sintetico_calcular(self, rel: str, parametros: dict | None = None):
        poco, r = self._calcular_sintetico(rel, parametros)
        return {"poco": poco, "sismograma": msi.para_tela(r)}

    @resposta_segura
    def sintetico_exportar(self, rel: str, parametros: dict | None = None):
        """Duas tabelas em exportacoes/<poço>/: a série em tempo e os topos."""
        poco, r = self._calcular_sintetico(rel, parametros)
        pasta = os.path.join(self._projeto.pasta_de("exportacoes"), mp.nome_seguro(poco))
        os.makedirs(pasta, exist_ok=True)
        base = os.path.join(pasta, f"sismograma_sintetico_{datetime.now():%Y%m%d-%H%M%S}")
        arquivos = []
        for sufixo, texto in (("", msi.csv_series(r)), ("_topos", msi.csv_topos(r))):
            with open(base + sufixo + ".csv", "w", encoding="utf-8-sig", newline="\n") as f:
                f.write(texto)
            arquivos.append(self._projeto.rel(base + sufixo + ".csv").replace(os.sep, "/"))
        self._projeto.registrar("exportou_sintetico", poco=poco, saida=arquivos[0], frequencia=r["frequencia"],
                                polaridade=r["polaridade"], curvas=r["curvas"])
        return {"arquivos": arquivos}
