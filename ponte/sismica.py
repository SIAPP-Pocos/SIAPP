"""Ponte: linha sísmica em SEG-Y (janela de ver a seção, linha no mapa e poços perto)."""

from __future__ import annotations

import base64
import os

from motor import sismica as mss
from motor import tempo as mte

from .base import ErroUsuario, resposta_segura
from .sintetico import _numero


class SismicaAPI:
    def _linha_sismica(self) -> mss.Linha:
        """A linha aberta. Os cabeçalhos ficam guardados enquanto o arquivo não muda."""
        self._exigir_projeto()
        atual = getattr(self, "_linha_aberta", None)
        if not atual:
            raise ErroUsuario("Abra um SEG-Y primeiro.")
        caminho, marca, linha = atual
        if not os.path.isfile(caminho):
            raise ErroUsuario("O arquivo não está mais no disco (apagado ou movido).")
        if marca != self._marca_sismica(caminho):
            linha = self._abrir_linha(caminho)
        return linha

    @staticmethod
    def _marca_sismica(caminho: str) -> tuple:
        e = os.stat(caminho)
        return e.st_size, e.st_mtime_ns

    def _abrir_linha(self, caminho: str) -> mss.Linha:
        try:
            linha = mss.Linha(caminho)
        except mss.ErroSismica as e:
            raise ErroUsuario(str(e)) from e
        except OSError as e:
            raise ErroUsuario("Não consegui ler o arquivo.") from e
        self._linha_aberta = (caminho, self._marca_sismica(caminho), linha)
        return linha

    @resposta_segura
    def sismica_abrir(self, rel: str | None = None):
        """Abre um SEG-Y: um baixado do projeto (`rel`) ou o que a pessoa escolher no computador."""
        self._exigir_projeto()
        if rel:
            caminho = self._arquivo_do_projeto(rel)
        else:
            import webview
            escolha = self._janela.create_file_dialog(webview.FileDialog.OPEN, directory=self._projeto.pasta,
                                                      file_types=("SEG-Y (*.sgy;*.segy;*.seg)", "Todos os arquivos (*.*)"))
            if not escolha:
                return {"cancelado": True}
            caminho = escolha[0] if isinstance(escolha, (list, tuple)) else escolha
        if not os.path.isfile(caminho):
            raise ErroUsuario("O arquivo não está mais no disco (apagado ou movido).")
        linha = self._abrir_linha(caminho)
        info = {**linha.info(), "guardado": mte.ajuste_da_linha(self._banco, self._chave_linha(linha)).get("sistema")}
        self._projeto.registrar("abriu_sismica", arquivo=info["nome"], tracos=info["tracos"])
        return {"linha": info}

    @resposta_segura
    def sismica_figura(self, parametros: dict | None = None):
        p = parametros or {}

        def inteiro(chave, nome):
            v = _numero(p.get(chave), nome)
            if v is None:
                return None
            if not abs(v) < 1e12:                            # também recusa "nan" e "inf"
                raise ErroUsuario(f"{nome}: número fora do limite.")
            return int(v)

        def tempo(chave):
            v = _numero(p.get(chave), "Tempo")
            if v is not None and not abs(v) < 1e9:
                raise ErroUsuario("Tempo: número fora do limite.")
            return v
        janela, corte = _numero(p.get("janela_ms"), "Janela"), _numero(p.get("corte"), "Contraste")
        try:
            r = mss.figura(self._linha_sismica(), traco0=inteiro("traco0", "Traço") or 1, traco1=inteiro("traco1", "Traço"), t0=tempo("t0"),
                           t1=tempo("t1"), ganho=p.get("ganho") or "nenhum", janela_ms=500.0 if janela is None else janela,
                           corte=99.0 if corte is None else corte, largura=inteiro("largura", "Largura") or 1200,
                           altura=inteiro("altura", "Altura") or 700)
        except mss.ErroSismica as e:
            raise ErroUsuario(str(e)) from e
        r["pontos"] = base64.b64encode(r["pontos"]).decode("ascii")
        return {"figura": r}

    @resposta_segura
    def sismica_no_mapa(self, parametros: dict | None = None):
        """A linha em SIRGAS 2000 e os poços do cadastro perto dela, cada um no traço mais próximo."""
        p = parametros or {}
        fuso, ate = _numero(p.get("fuso"), "Fuso"), _numero(p.get("ate_km"), "Distância")
        args = (p.get("datum") or "", p.get("sistema") or "", int(fuso) if fuso is not None and 0 < fuso < 61 else None, p.get("sul") is not False)
        linha = self._linha_sismica()
        with self._banco.conexao() as c:
            pocos = [dict(r) for r in c.execute("SELECT id AS poco, campo, lat, lon FROM pocos WHERE lat IS NOT NULL AND lon IS NOT NULL")]
        try:
            mapa = mss.no_mapa(linha, *args)
            mte.guardar_linha(self._banco, self._chave_linha(linha), sistema=dict(zip(("datum", "sistema", "fuso", "sul"), args)))
            return {"mapa": mapa, "pocos": mss.pocos_perto(linha, pocos, *args, ate_km=1.0 if ate is None else ate)}
        except mss.ErroSismica as e:
            raise ErroUsuario(str(e)) from e
