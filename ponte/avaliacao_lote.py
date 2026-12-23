"""Ponte: avaliação de formação em vários poços de uma vez (2.0)."""

from __future__ import annotations

import os

from motor import avaliacao as mav
from motor import avaliacao_lote as mlo
from motor import perfis as mpf
from motor import pressoes as mpr

from .base import ErroUsuario, resposta_segura


class LoteAPI:
    _lote_rodando = False
    _lote_cancelado = False

    def _perfis_por_poco(self) -> tuple[dict[str, list[dict]], list[dict]]:
        """({poço: [arquivos lidos, com as curvas da avaliação]}, [arquivos ainda não lidos])."""
        por, nao_lidos = {}, []
        for a in self._banco.arquivos():
            if a["tipo"] != "perfil" or not a["poco_id"] or mpr.tipo_pelo_nome(a["rel"]) == "wft":
                continue
            nome = os.path.basename(a["rel"])
            inv = mpf.ler_inventario(self._cache(a["poco_id"]), nome)
            if inv is None:
                p = self._banco.perfil(a["rel"])
                if not (p and p.get("erro")) and os.path.isfile(os.path.join(self._projeto.pasta, a["rel"])):
                    nao_lidos.append({"rel": a["rel"], "nome": nome, "poco": a["poco_id"]})
                continue
            curvas = mlo.curvas_do_arquivo(self._cl().reclassificar(inv), self._cl())
            por.setdefault(a["poco_id"], []).append(
                {"rel": a["rel"], "nome": nome, "sha256": a.get("sha256"), "topo": inv.get("topo_m"), "base": inv.get("base_m"),
                 "curvas": curvas, "falta": mlo.serve(curvas)})
        return por, nao_lidos

    def _candidatos_lote(self, poco: str) -> list[dict]:
        """Unidades do AGP e intervalos-alvo marcados pelo usuário, com topo e base."""
        ints = [i for i in self._intervalos_agp(poco) if i["id"].startswith("agp:u:")]
        ints += [{"id": f["id"], "nome": f["nome"], "prof_topo": f["prof_topo"], "prof_base": f["prof_base"], "origem": mlo.ALVO}
                 for f in self._banco.fatos(poco, tipo="intervalo_alvo")
                 if f["prof_topo"] is not None and f["prof_base"] is not None and f["prof_base"] > f["prof_topo"]]
        return ints

    def _do_lote(self, poco: str, chaves: list) -> list[dict]:
        return [i for i in self._candidatos_lote(poco) if mlo.chave_formacao(i["nome"], i["origem"]) in chaves]

    def _rw_dos_pocos(self) -> dict[str, dict]:
        """O Rw da última avaliação de cada poço, se foi escolhido (não o valor de partida)."""
        out = {}
        for reg in sorted(mav.execucoes(self._pasta_execucoes()), key=lambda r: r.get("criado_em", ""), reverse=True):
            rw = (reg.get("parametros") or {}).get("rw")
            origem = reg.get("rw_origem") or ("padrao" if rw == mav.PADRAO["rw"] else "digitado")
            if rw and origem != "padrao" and reg.get("poco") not in out:
                out[reg.get("poco")] = {"rw": rw, "origem": origem, "quando": reg.get("criado_em", "")}
        return out

    @resposta_segura
    def lote_opcoes(self):
        """Formações que os poços com perfil lido têm, perfis que faltam ler e as tabelas já calculadas."""
        self._exigir_projeto()
        por, nao_lidos = self._perfis_por_poco()
        cand = {p: self._candidatos_lote(p) for p in por}
        return {"pocos": len(por), "formacoes": mlo.formacoes(cand), "sem_intervalo": sorted(p for p, i in cand.items() if not i),
                "nao_lidos": nao_lidos,
                "lotes": [{"id": x["id"], "criado_em": x["criado_em"], "pocos": len({ln["poco"] for ln in x["linhas"]}),
                           "formacoes": [m["nome"] for m in x["medias"]]} for x in mlo.lotes(self._pasta_execucoes())[:20]]}

    @resposta_segura
    def lote_pocos(self, chaves: list):
        """Para as formações escolhidas: os poços, o arquivo de perfil sugerido em cada um e o Rw já usado nele."""
        self._exigir_projeto()
        por, _ = self._perfis_por_poco()
        rws = self._rw_dos_pocos()
        out = []
        for poco in sorted(por):
            ints = self._do_lote(poco, chaves or [])
            if not ints:
                continue
            sugerido = mlo.melhor_arquivo(por[poco], ints)
            motivo = ""
            if sugerido is None:
                faltas = sorted({a["falta"] for a in por[poco] if a["falta"]})
                motivo = "nenhum perfil lido cobre a formação" if any(not a["falta"] for a in por[poco]) else "; ".join(faltas)
            out.append({"poco": poco, "sugerido": sugerido, "motivo": motivo, "rw": rws.get(poco),
                        "intervalos": [{"nome": i["nome"], "topo": i["prof_topo"], "base": i["prof_base"]} for i in ints],
                        "arquivos": [{"rel": a["rel"], "nome": a["nome"], "topo": a["topo"], "base": a["base"]}
                                     for a in por[poco] if not a["falta"]]})
        return {"pocos": out}

    @resposta_segura
    def lote_rodar(self, chaves: list, itens: list, parametros: dict | None = None):
        """`itens`: [{poco, rel, rw}] (rw vazio: o dos parâmetros comuns)."""
        self._exigir_projeto()
        if self._lote_rodando:
            raise ErroUsuario("Já há uma avaliação de vários poços em andamento.")
        por, _ = self._perfis_por_poco()
        rws = self._rw_dos_pocos()
        prontos = []
        for it in itens or []:
            poco = str(it.get("poco") or "")
            arq = next((a for a in por.get(poco, []) if a["rel"] == it.get("rel")), None)
            ints = self._do_lote(poco, chaves or [])
            if arq is None or not ints:
                raise ErroUsuario(f"{poco}: escolha de novo o arquivo de perfil.")
            rw = it.get("rw")
            antes = rws.get(poco)
            igual = antes and str(rw).replace(",", ".") == str(antes["rw"])
            prontos.append({"poco": poco, "rel": arq["rel"], "sha256": arq["sha256"], "cache": self._cache(poco),
                            "curvas": arq["curvas"], "rw": rw, "rw_origem": antes["origem"] if igual else "digitado",
                            "intervalos": [{"nome": i["nome"], "topo": i["prof_topo"], "base": i["prof_base"],
                                            "origem": i["origem"]} for i in ints]})
        self._lote_rodando, self._lote_cancelado = True, False
        try:
            lote = mlo.rodar(prontos, parametros, self._pasta_execucoes(), autor=self._autor(),
                             progresso=lambda k, n, poco: self._js("progressoLote", {"feitos": k, "total": n, "poco": poco}),
                             cancelar=lambda: self._lote_cancelado)
        except mav.ErroAvaliacao as e:
            raise ErroUsuario(str(e)) from e
        finally:
            self._lote_rodando = False
        self._projeto.registrar("avaliou_varios_pocos", execucao=lote["id"], pocos=len(prontos),
                                formacoes=[m["nome"] for m in lote["medias"]], falhas=len(lote["falhas"]))
        return {"lote": lote}

    @resposta_segura
    def lote_cancelar(self):
        self._lote_cancelado = True
        return {}

    def _lote(self, ident: str) -> dict:
        self._exigir_projeto()
        lote = next((x for x in mlo.lotes(self._pasta_execucoes()) if x["id"] == ident), None)
        if lote is None:
            raise ErroUsuario("Tabela não encontrada.")
        return lote

    @resposta_segura
    def lote_abrir(self, ident: str):
        return {"lote": self._lote(ident)}

    @resposta_segura
    def lote_exportar(self, ident: str):
        lote = self._lote(ident)
        saida = os.path.join(self._projeto.pasta_de("exportacoes"), f"{lote['id']}.csv")
        n = mlo.exportar_csv(lote, saida)
        rel = self._projeto.rel(saida)
        self._projeto.registrar("exportou_avaliacao", execucao=lote["id"], saida=rel)
        return {"arquivo": rel, "linhas": n}
