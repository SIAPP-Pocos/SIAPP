"""Ponte: CO₂ e hidrogênio por formação (Geologia e Reservatório › CO₂ e hidrogênio)."""

from __future__ import annotations

import os
import re
import threading
from datetime import datetime

from motor import armazenamento as mar
from motor import nomes as mno
from motor import projeto as mp

from .base import PASTA_RECURSOS, ErroUsuario, resposta_segura

CAMINHO_ESTRATIGRAFIA = os.path.join(PASTA_RECURSOS, "estratigrafia.json")


def _valor(v, nome: str) -> float | None:
    """Número como se escreve no Brasil: "1.500" é mil e quinhentos, "1,5" é um e meio."""
    t = str("" if v is None else v).strip()
    if not t:
        return None
    if "," in t or re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "").replace(",", ".")
    try:
        return float(t)
    except ValueError as e:
        raise ErroUsuario(f"{nome}: escreva um número.") from e


class ArmazenamentoAPI:
    _armaz: tuple | None = None               # (assinatura, motor.armazenamento.Bacia) da última bacia aberta
    _trava_armaz = threading.Lock()

    def _assinatura_armaz(self, bacia: str, pasta: str) -> tuple:
        """Muda quando muda o que entra nas medidas; limites, valores informados e conclusões são lidos na hora."""
        with self._banco.leitura() as c:
            partes = [tuple(c.execute(f"SELECT count(*), max(rowid) FROM {t}").fetchone())
                      for t in ("agp", "agp_unidades", "fatos", "dados_poco", "escolhas", "direcionais", "pocos")]
            nomes = c.execute("SELECT count(DISTINCT nome), max(nome) FROM agp_unidades").fetchone()
        avaliacoes = [n for n in os.listdir(pasta) if n.startswith("avaliacao_") and n.endswith(".json")] if os.path.isdir(pasta) else []
        return (self._banco.caminho, bacia, *partes, tuple(nomes), self._banco.meta("fichas_bacias", ""), self._banco.meta("precedencia_topos", ""),
                len(avaliacoes), max(avaliacoes, default=""))

    def _bacia_armaz(self, bacia: str) -> mar.Bacia:
        self._exigir_projeto()
        pasta = self._projeto.pasta_de("execucoes")
        with self._trava_armaz:
            assinatura = self._assinatura_armaz(bacia, pasta)
            if self._armaz is None or self._armaz[0] != assinatura:
                self._armaz = (assinatura, mar.Bacia(
                    self._banco, bacia, mno.do_projeto(self._banco, CAMINHO_ESTRATIGRAFIA), pasta,
                    lambda i, n: self._status(f"{bacia}: juntando os dados dos poços ({i} de {n})…") if n > 100 else None))
            return self._armaz[1]

    def _usar_armaz(self, bacia: str, funcao, *a, **k):
        try:
            return funcao(self._bacia_armaz(bacia), *a, **k)
        except mar.ErroArmazenamento as e:
            raise ErroUsuario(str(e)) from e

    @resposta_segura
    def armaz_bacias(self):
        """As bacias com topos no projeto e o que a tela precisa para mostrar os critérios."""
        self._exigir_projeto()
        fontes = {f"{u}.{m}": mar.FONTES[mar.FONTE_LIMITE.get((u, m), "chadwick" if u == "co2" else "vanrooijen")]
                  for u, ms in mar.LIMITES.items() for m in ms}
        return {"bacias": mar.bacias(self._banco), "atual": self._projeto.config.get("bacia") or "", "usos": mar.USOS, "medidas": mar.MEDIDAS,
                "situacoes": mar.SITUACOES, "conclusoes": mar.CONCLUSOES, "publicados": mar.LIMITES, "fontes": fontes, "estados": mar.NOME_ESTADO,
                "porque": {f"{u}.{m}": t for (u, m), t in mar.PORQUE.items()}, "informaveis": mar.INFORMAVEIS, "goodman": mar.FONTES["goodman"]}

    @resposta_segura
    def armaz_formacoes(self, bacia: str):
        r = self._usar_armaz(bacia, mar.formacoes)
        return {"tabela": r, "curva": self._usar_armaz(bacia, mar.curva_densidade)}

    @resposta_segura
    def armaz_detalhe(self, bacia: str, chave: str):
        return {"formacao": self._usar_armaz(bacia, mar.detalhe, chave)}

    @resposta_segura
    def armaz_limite(self, uso: str, medida: str, valores: list | None = None):
        """Muda os quatro limites de um critério, que valem em todas as bacias do projeto. Sem `valores`, volta aos publicados."""
        self._exigir_projeto()
        try:
            r = mar.mudar_limite(self._banco, uso, medida, None if valores is None else [_valor(v, "Limite") for v in valores])
        except mar.ErroArmazenamento as e:
            raise ErroUsuario(str(e)) from e
        self._projeto.registrar("mudou_limite_co2_h2", uso=uso, medida=medida, valores=r[uso][medida])
        return {"limites": r}

    @resposta_segura
    def armaz_informar(self, bacia: str, chave: str, valores: dict | None = None):
        """Os valores da pessoa para a formação, no lugar dos lidos. Campo vazio volta ao que o projeto tem."""
        b = self._usar_armaz(bacia, lambda x: x)
        if chave not in b.ordem:
            raise ErroUsuario("Esta formação não está nos poços da bacia.")
        try:
            r = mar.informar(self._banco, bacia, chave, {k: _valor(v, mar.MEDIDAS[k][0] if k in mar.MEDIDAS else k) for k, v in (valores or {}).items()})
        except mar.ErroArmazenamento as e:
            raise ErroUsuario(str(e)) from e
        self._projeto.registrar("informou_co2_h2", bacia=bacia, formacao=chave, valores=r)
        return {"valores": r}

    @resposta_segura
    def armaz_concluir(self, bacia: str, chave: str, co2: str = "", h2: str = "", nota: str = ""):
        """Guarda a conclusão da pessoa sobre a formação, com o nome dela."""
        b = self._usar_armaz(bacia, lambda x: x)
        if chave not in b.ordem:
            raise ErroUsuario("Esta formação não está nos poços da bacia.")
        try:
            r = mar.concluir(self._banco, bacia, chave, co2, h2, nota, self._autor())
        except mar.ErroArmazenamento as e:
            raise ErroUsuario(str(e)) from e
        self._projeto.registrar("concluiu_co2_h2", bacia=bacia, formacao=chave, co2=co2, h2=h2)
        return {"conclusao": r}

    @resposta_segura
    def armaz_exportar(self, bacia: str):
        """Duas tabelas em exportacoes/co2_h2: as formações, com a origem de cada número, e os valores poço a poço."""
        b = self._usar_armaz(bacia, lambda x: x)
        pasta = os.path.join(self._projeto.pasta_de("exportacoes"), "co2_h2")
        os.makedirs(pasta, exist_ok=True)
        base, arquivos = f"{mp.nome_seguro(bacia)}_{datetime.now():%Y%m%d-%H%M%S}", []
        for nome, texto in (("formacoes", mar.csv_formacoes(mar.formacoes(b))), ("pocos", mar.csv_pocos(b))):
            caminho = os.path.join(pasta, f"{nome}_{base}.csv")
            with open(caminho, "w", encoding="utf-8-sig", newline="\n") as f:
                f.write(texto)
            arquivos.append(self._projeto.rel(caminho).replace(os.sep, "/"))
        self._projeto.registrar("exportou_co2_h2", bacia=bacia, saida=arquivos)
        return {"arquivos": arquivos}
