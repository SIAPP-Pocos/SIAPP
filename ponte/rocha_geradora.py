"""Ponte: rocha geradora (geoquímica da bacia ligada às formações, na tela própria, no Mapa, na ficha e em Perfis)."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime

from motor import nomes as mno
from motor import pocos as mpo
from motor import projeto as mp
from motor import reate
from motor import rocha_geradora as mrg

from .base import PASTA_RECURSOS, ErroUsuario, resposta_segura
from .sintetico import _numero

CAMINHO_ESTRATIGRAFIA = os.path.join(PASTA_RECURSOS, "estratigrafia.json")
CAMINHO_GERADORAS = os.path.join(PASTA_RECURSOS, "geradoras.json")
PASTA_LOCAL = ("GEOQUIMICA", "COT_PIROLISE")


class RochaGeradoraAPI:
    _ligada: tuple | None = None              # (assinatura, motor.rocha_geradora.Bacia) da última bacia aberta
    _trava_geradora = threading.Lock()
    _trava_download_geradora = threading.Lock()

    def _assinatura_geradora(self, bacia: str) -> tuple:
        """Muda quando muda o que liga amostra e formação: amostras, topos de qualquer fonte, escolhas, nomes e fichas."""
        with self._banco.leitura() as c:
            partes = [tuple(c.execute(f"SELECT count(*), max(rowid) FROM {t}").fetchone())
                      for t in ("geoquimica_bacia", "agp_unidades", "fatos", "dados_poco", "escolhas", "direcionais", "pocos")]
            nomes = c.execute("SELECT count(DISTINCT nome), max(nome) FROM agp_unidades").fetchone()
        return (self._banco.caminho, bacia, *partes, tuple(nomes), self._banco.meta("fichas_bacias", ""),
                self._banco.meta("precedencia_topos", ""))

    def _bacia_geradora(self, bacia: str) -> mrg.Bacia:
        self._exigir_projeto()
        with self._trava_geradora:
            assinatura = self._assinatura_geradora(bacia)
            if self._ligada is None or self._ligada[0] != assinatura:
                self._ligada = (assinatura, mrg.Bacia(self._banco, bacia, mno.do_projeto(self._banco, CAMINHO_ESTRATIGRAFIA)))
            return self._ligada[1]

    def _usar_geradora(self, bacia: str, funcao, *a, **k):
        try:
            return funcao(self._bacia_geradora(bacia), *a, **k)
        except mrg.ErroGeradora as e:
            raise ErroUsuario(str(e)) from e

    def _geradora_do_poco(self, pid: str) -> dict | None:
        """Para a ficha do poço: as contas por formação, sem as amostras."""
        r = mrg.do_poco(self._banco, pid, mno.do_projeto(self._banco, CAMINHO_ESTRATIGRAFIA))
        return {k: v for k, v in r.items() if k not in ("amostras", "coluna")} | {"n": len(r["amostras"])} if r else None

    @resposta_segura
    def geradora_bacias(self):
        """As bacias com geoquímica no projeto e todas as do REATE, para escolher."""
        self._exigir_projeto()
        return {"no_projeto": mrg.bacias(self._banco), "reate": sorted(reate.BACIAS), "atual": self._projeto.config.get("bacia") or "",
                "tipos": mrg.TIPOS, "conclusoes": mrg.CONCLUSOES, "sugeridos": mrg.CORTES,
                "medidas": {k: f"{n} ({u})" for k, (n, u, _c) in mrg.MEDIDAS.items()}}

    @resposta_segura
    def geradora_baixar(self, bacia: str):
        """Baixa as planilhas de geoquímica da bacia (de 10 KB a 1,5 MB) e troca as medidas do projeto por elas."""
        self._exigir_projeto()
        if bacia not in reate.BACIAS:
            raise ErroUsuario("Escolha uma bacia da lista.")
        projeto, banco = self._projeto, self._banco                    # retrato: trocar de projeto no meio não mistura
        with self._trava_download_geradora:
            cliente = reate.ClienteREATE.da_bacia(bacia)
            self._status(f"{bacia}: procurando a geoquímica no REATE…")
            try:
                arquivos = mrg.listar(cliente)
            except reate.ErroREATE as e:
                if "não encontrada" in str(e):
                    arquivos = []
                else:
                    raise
            if not arquivos:
                raise ErroUsuario(f"O REATE não tem a planilha de geoquímica da bacia inteira para {bacia}.")
            planilhas = {}
            for i, a in enumerate(arquivos, 1):
                self._status(f"{bacia}: baixando a geoquímica ({i} de {len(arquivos)})…")
                destino = projeto.destino_bruto(bacia, PASTA_LOCAL[0], PASTA_LOCAL[1], a["nome"])
                r = cliente.baixar(a["caminho"], destino, a["tamanho"])
                projeto.registrar_download(bacia, PASTA_LOCAL[0], a["caminho"], destino, r["bytes"])
                self._registrar_arquivo_local(destino, bacia=bacia, poco=PASTA_LOCAL[0], caminho_remoto=a["caminho"], baixado_em=mp.agora())
                planilhas[a["nome"]] = destino
            self._status(f"{bacia}: lendo a geoquímica…")
            try:
                r = mrg.gravar(banco, bacia, {n: mrg.ler_planilha(c) for n, c in planilhas.items()})
            except mrg.ErroGeradora as e:
                raise ErroUsuario(str(e)) from e
            projeto.registrar("baixou_geoquimica_da_bacia", bacia=bacia, arquivos=sorted(planilhas), amostras=r["amostras"], pocos=r["pocos"])
        return r

    @resposta_segura
    def geradora_formacoes(self, bacia: str):
        return {"tabela": self._usar_geradora(bacia, mrg.formacoes)}

    @resposta_segura
    def geradora_detalhe(self, bacia: str, chave: str):
        with open(CAMINHO_GERADORAS, encoding="utf-8") as f:
            publicado = json.load(f)
        return {"formacao": self._usar_geradora(bacia, mrg.detalhe, chave, publicado)}

    @resposta_segura
    def geradora_mapa(self, bacia: str, chave: str, medida: str = "cot", minimo=None):
        m = _numero(minimo, "Mínimo de amostras por poço")
        return {"mapa": self._usar_geradora(bacia, mrg.mapa, chave, medida, mrg.MIN_AMOSTRAS_POCO if m is None else int(m))}

    @resposta_segura
    def geradora_pocos(self, bacia: str):
        """Os poços com geoquímica, para escolher um: {poco, amostras}."""
        b = self._bacia_geradora_ou_erro(bacia)
        return {"pocos": [{"poco": p, "amostras": len(d["amostras"])} for p, d in sorted(b.pocos.items())]}

    def _bacia_geradora_ou_erro(self, bacia: str) -> mrg.Bacia:
        return self._usar_geradora(bacia, lambda b: b)

    @resposta_segura
    def geradora_poco(self, poco: str):
        """As amostras de um poço em profundidade. `poco` None na resposta: ele não tem geoquímica no projeto."""
        self._exigir_projeto()
        pid = mpo.resolver(self._banco, poco or "")
        return {"poco": mrg.do_poco(self._banco, pid, mno.do_projeto(self._banco, CAMINHO_ESTRATIGRAFIA)) if pid else None}

    @resposta_segura
    def geradora_cortes(self, bacia: str, cortes: dict | None = None):
        """Muda os cortes da bacia, que valem em todas as telas. Sem `cortes`, volta aos sugeridos."""
        self._exigir_projeto()
        try:
            if cortes is not None:
                cortes = {"tipo": cortes.get("tipo") or "", "cot": _numero(cortes.get("cot"), "Limite de COT"),
                          "tmax": _numero(cortes.get("tmax"), "Limite de Tmax"), "s2": _numero(cortes.get("s2"), "S2 mínimo")}
            r = mrg.mudar_cortes(self._banco, bacia, cortes)
        except mrg.ErroGeradora as e:
            raise ErroUsuario(str(e)) from e
        self._projeto.registrar("mudou_cortes_geradora", bacia=bacia, **r)
        return {"cortes": r}

    @resposta_segura
    def geradora_concluir(self, bacia: str, chave: str, conclusao: str = "", nota: str = ""):
        """Guarda a conclusão da pessoa sobre a formação, com o nome dela."""
        b = self._bacia_geradora_ou_erro(bacia)
        if chave not in b.nome:
            raise ErroUsuario("Esta formação não está nos poços da bacia.")
        try:
            r = mrg.concluir(self._banco, bacia, chave, conclusao, nota, self._autor())
        except mrg.ErroGeradora as e:
            raise ErroUsuario(str(e)) from e
        self._projeto.registrar("concluiu_geradora", bacia=bacia, formacao=chave, conclusao=conclusao)
        return {"conclusao": r.get(chave)}

    @resposta_segura
    def geradora_exportar(self, bacia: str):
        """Duas tabelas em exportacoes/rocha_geradora: as contas por formação e todas as amostras com a formação."""
        b = self._bacia_geradora_ou_erro(bacia)
        pasta = os.path.join(self._projeto.pasta_de("exportacoes"), "rocha_geradora")
        os.makedirs(pasta, exist_ok=True)
        base, arquivos = f"{mp.nome_seguro(bacia)}_{datetime.now():%Y%m%d-%H%M%S}", []
        for nome, texto in (("formacoes", mrg.csv_formacoes(mrg.formacoes(b))), ("amostras", mrg.csv_amostras(b))):
            caminho = os.path.join(pasta, f"{nome}_{base}.csv")
            with open(caminho, "w", encoding="utf-8-sig", newline="\n") as f:
                f.write(texto)
            arquivos.append(self._projeto.rel(caminho).replace(os.sep, "/"))
        self._projeto.registrar("exportou_rocha_geradora", bacia=bacia, saida=arquivos)
        return {"arquivos": arquivos}
