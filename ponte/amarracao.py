"""Ponte: os poços na linha sísmica em tempo, de onde vem o tempo de cada um e o ajuste com o sismograma (motor/tempo.py)."""

from __future__ import annotations

import base64
import os

import numpy as np

from motor import direcionais as mdi
from motor import perfis as mpf
from motor import sintetico as msi
from motor import sismica as mss
from motor import tempo as mte

from .base import ErroUsuario, resposta_segura
from .sintetico import _numero

PASSO_AJUSTE_MS = 2.0
TRACOS_VIZINHOS = 2                           # o traço comparado é a média do mais perto do poço e de 2 de cada lado
TRACOS_NA_TELA = 30


class AmarracaoAPI:
    # ------------------------------------------------------------ a linha
    def _chave_linha(self, linha: mss.Linha) -> str:
        """A mesma linha, aberta de qualquer pasta."""
        return f"{os.path.basename(linha.caminho)}|{linha.n}|{linha.ns}"

    def _posicao_linha(self, p: dict) -> tuple:
        fuso = _numero(p.get("fuso"), "Fuso")
        return (p.get("datum") or "", p.get("sistema") or "", int(fuso) if fuso is not None and 0 < fuso < 61 else None, p.get("sul") is not False)

    def _pocos_na_linha(self, p: dict) -> list[dict]:
        ate = _numero(p.get("ate_km"), "Distância")
        with self._banco.leitura() as c:
            pocos = [dict(r) for r in c.execute("SELECT id AS poco, campo, lat, lon, prof_sondador, prof_medida FROM pocos "
                                                "WHERE lat IS NOT NULL AND lon IS NOT NULL")]
        try:
            return mss.pocos_perto(self._linha_sismica(), pocos, *self._posicao_linha(p), ate_km=1.0 if ate is None else ate)
        except mss.ErroSismica as e:
            raise ErroUsuario(str(e)) from e

    def _tempo_do_poco(self, tabs: dict, poco: str, lat, lon) -> tuple[dict | None, list[dict], list[dict], dict | None]:
        """(fonte, vizinhos com tabela, níveis na profundidade medida do poço, trajetória)."""
        perto = mte.vizinhos(tabs, poco, lat, lon)
        fonte = mte.fonte_do_poco(tabs, poco, perto, mte._escolhas(self._banco, mte.TEMA_FONTE).get(poco))
        traj = mdi.do_poco(self._banco, poco)
        niveis = mte.niveis_no_poco(tabs[fonte["de"]], fonte["de"] == poco, traj) if fonte else []
        return fonte, perto, niveis, traj

    @resposta_segura
    def sismica_amarrar(self, parametros: dict | None = None):
        """Os poços perto da linha com os topos em tempo, a fonte do tempo de cada um e as tabelas do projeto."""
        p = parametros or {}
        linha = self._linha_sismica()
        tabs = mte.tabelas(self._banco)
        faixas = mte.diferencas(tabs)
        pocos, usadas, classificador = [], set(), self._cl()
        for w in self._pocos_na_linha(p):
            fonte, perto, niveis, traj = self._tempo_do_poco(tabs, w["poco"], w["lat"], w["lon"])
            pf = max((v for v in (w["prof_sondador"], w["prof_medida"]) if v), default=None)
            item = {"poco": w["poco"], "traco": w["traco"], "km": w["km"], "pf": pf, "fonte": fonte, "opcoes": perto[:mte.OPCOES],
                    "tem_tabela": bool((tabs.get(w["poco"]) or {}).get("niveis")), "motivo": (tabs.get(w["poco"]) or {}).get("motivo") or "",
                    "inclinado": traj is not None, "tem_sonico": False, "niveis": [], "topos": [], "erro": None}
            if fonte:
                usadas.add(fonte["de"])
                item["niveis"] = [[n["md"], n["twt"]] for n in niveis]
                t = tabs[fonte["de"]]
                if fonte["de"] != w["poco"]:
                    f = mte.erro_do_emprestimo(faixas, fonte["km"])
                    if f and len(niveis) > 1:                                     # em metros, pela velocidade média da tabela
                        v = 2000 * (niveis[-1]["tvd"] - niveis[0]["tvd"]) / (niveis[-1]["twt"] - niveis[0]["twt"])
                        item["erro"] = {**f, "metros": round(f["ms"] * v / 2000)}
                item["n_niveis"], item["n_total"] = len(t["niveis"]), t["total"]
                item["tem_sonico"] = bool(msi.opcoes(self._cache(w["poco"]), classificador)["DT"])
            for u in self._topos_sintetico(w["poco"]):
                twt = mte.twt_em(niveis, u["md"])
                item["topos"].append({"nome": u["nome"], "nivel": u.get("nivel") or "", "fonte": u["fonte"], "md": round(u["md"], 1),
                                      "twt": round(twt, 1) if twt is not None else None})
            item["topos"].sort(key=lambda u: u["md"])
            pocos.append(item)
        # as tabelas para o gráfico: as usadas aqui e as da mesma bacia
        bacias = {tabs[u]["bacia"] for u in usadas}
        curvas = [{"poco": k, "usada": k in usadas, "fonte": t["fonte"], "sentido": t["sentido"], "velocidade_ida": t["velocidade_ida"],
                   "conferir": t["conferir"], "escolhido": t["escolhido"], "total": t["total"], "motivo": t["motivo"],
                   "fora": [{"md": x["md"], "tempo": x["tempo"], "motivo": x["motivo"]} for x in t["fora"]],
                   "niveis": [[n["tvd"], n["twt"]] for n in t["niveis"]]}
                  for k, t in sorted(tabs.items()) if k in usadas or t["bacia"] in bacias or not bacias]
        g = mte.ajuste_da_linha(self._banco, self._chave_linha(linha))
        return {"pocos": pocos, "tabelas": curvas, "faixas": faixas, "ajuste_ms": g.get("ajuste_ms") or 0.0, "ajuste_autor": g.get("autor") or "",
                "ajustado_em": g.get("ajustado_em") or "", "empresta_km": mte.EMPRESTA_KM, "n_tabelas": sum(bool(t["niveis"]) for t in tabs.values())}

    # ------------------------------------------------------------ escolhas
    @resposta_segura
    def sismica_tempo_sentido(self, poco: str, sentido: str | None = None):
        """O tempo do AGP é só de ida ou de ida e volta: a pessoa decide; vazio volta à conta do SIAPP."""
        self._exigir_projeto()
        try:
            mte.escolher_sentido(self._banco, poco, sentido or None, self._autor())
        except mte.ErroTempo as e:
            raise ErroUsuario(str(e)) from e
        self._projeto.registrar("escolheu_tempo", poco=poco, sentido=sentido or "padrão")
        return {}

    @resposta_segura
    def sismica_tempo_fonte(self, poco: str, fonte: str | None = None):
        """De que poço vem o tempo; "nenhuma" tira o poço da linha; vazio volta ao mais perto."""
        self._exigir_projeto()
        try:
            mte.escolher_fonte(self._banco, poco, fonte or None, self._autor())
        except mte.ErroTempo as e:
            raise ErroUsuario(str(e)) from e
        self._projeto.registrar("escolheu_tempo", poco=poco, fonte=fonte or "padrão")
        return {}

    @resposta_segura
    def sismica_guardar_ajuste(self, ajuste_ms):
        v = _numero(ajuste_ms, "Ajuste")
        linha = self._linha_sismica()
        try:
            g = mte.guardar_linha(self._banco, self._chave_linha(linha), ajuste_ms=v or 0.0, autor=self._autor())
        except mte.ErroTempo as e:
            raise ErroUsuario(str(e)) from e
        self._projeto.registrar("ajustou_sismica", linha=os.path.basename(linha.caminho), ajuste_ms=g["ajuste_ms"])
        return {"ajuste_ms": g["ajuste_ms"], "ajuste_autor": g.get("autor") or "", "ajustado_em": g["ajustado_em"]}

    # ------------------------------------------------------------ o sismograma na linha
    def _sismograma_na_linha(self, p: dict) -> dict:
        """O sismograma do poço no tempo da tabela dele. {poco, sismograma, fonte, curvas, tabela}."""
        poco = p.get("poco") or ""
        with self._banco.leitura() as c:
            w = c.execute("SELECT lat, lon FROM pocos WHERE id = ?", (poco,)).fetchone()
        if not w:
            raise ErroUsuario("Escolha um poço da linha.")
        tabs = mte.tabelas(self._banco)
        fonte, _perto, niveis, traj = self._tempo_do_poco(tabs, poco, w["lat"], w["lon"])
        if not fonte:
            raise ErroUsuario("Este poço está sem tempo. Escolha de onde ele vem na aba Tempo de cada poço.")
        cache = self._cache(poco)
        curvas = msi.opcoes(cache, self._cl())
        if not curvas["DT"]:
            raise ErroUsuario("Nenhum perfil aberto deste poço tem sônico. Abra um em Perfis e volte aqui.")

        def escolhida(familia: str) -> dict | None:
            pedida = p.get(familia) or {}
            for c in curvas[familia]:
                if all(c[k] == pedida.get(k) for k in ("arquivo", "quadro", "mnemonico")):
                    return c
            return curvas[familia][0] if curvas[familia] else None
        f, dt, rho = _numero(p.get("frequencia"), "Frequência"), escolhida("DT"), escolhida("RHOB")
        # sem escolha da pessoa, densidade que cobre menos da metade do sônico encurtaria o sismograma: estima do sônico
        curta = rho and not p.get("RHOB") and min(rho["base_m"], dt["base_m"]) - max(rho["topo_m"], dt["topo_m"]) < 0.5 * (dt["base_m"] - dt["topo_m"])
        try:
            r = msi.calcular(cache, dt, None if p.get("gardner") is True or curta else rho,
                             frequencia=msi.FREQUENCIA if f is None else f, polaridade=p.get("polaridade") or "normal", niveis=niveis,
                             trajetoria=traj, topos=self._topos_sintetico(poco))
        except (msi.ErroSintetico, mpf.ErroPerfil) as e:
            raise ErroUsuario(str(e)) from e
        if not r["tempo_absoluto"]:
            raise ErroUsuario("A tabela de tempo deste poço não alcança o trecho do sônico.")
        return {"poco": poco, "sismograma": r, "fonte": fonte, "curvas": curvas, "tabela": tabs[fonte["de"]]}

    def _comparar(self, r: dict, traco: int, de: float | None, ate: float | None) -> dict:
        """A semelhança para cada ajuste, no trecho em que há sismograma, tabela de tempo e linha."""
        linha, s = self._linha_sismica(), r["sismograma"]
        idx = np.arange(max(1, traco - TRACOS_VIZINHOS), min(linha.n, traco + TRACOS_VIZINHOS) + 1) - 1
        if not len(idx):
            raise ErroUsuario("Escolha um poço da linha.")
        media, dt = linha.amostras(idx).mean(axis=0), linha.dt_us / 1000
        fim = linha.inicio_ms + (linha.ns - 1) * dt
        t0, t1 = max(float(s["tempo"][0]), linha.inicio_ms), min(float(s["tempo"][-1]), fim)
        de, ate = t0 if de is None else max(t0, de), t1 if ate is None else min(t1, ate)
        ajustes = np.arange(-mte.AJUSTE_MAX, mte.AJUSTE_MAX + 1, PASSO_AJUSTE_MS)
        try:
            v = mte.semelhanca(s["tempo"], s["sintetico"], media, linha.inicio_ms, dt, de, ate, ajustes)
        except mte.ErroTempo as e:
            raise ErroUsuario(str(e)) from e
        return {"ajustes": ajustes.tolist(), "valores": v, "de": round(de), "ate": round(ate), "tracos": [int(idx[0]) + 1, int(idx[-1]) + 1]}

    @resposta_segura
    def sismica_sismograma(self, parametros: dict | None = None):
        """O sismograma do poço, o pedaço da linha em volta dele e a semelhança para cada ajuste."""
        p = parametros or {}
        linha = self._linha_sismica()
        traco = _numero(p.get("traco"), "Traço")
        if traco is None or not 1 <= traco <= linha.n:
            raise ErroUsuario("Escolha um poço da linha.")
        traco = int(traco)
        r = self._sismograma_na_linha(p)
        comparar = self._comparar(r, traco, _numero(p.get("de"), "De"), _numero(p.get("ate"), "Até"))
        s, folga = msi.para_tela(r["sismograma"]), 60.0
        corte = _numero(p.get("corte"), "Contraste")
        try:
            fig = mss.figura(linha, traco0=max(1, traco - TRACOS_NA_TELA), traco1=min(linha.n, traco + TRACOS_NA_TELA),
                             t0=max(linha.inicio_ms, s["tempo"][0] - folga), t1=s["tempo"][-1] + folga, ganho=p.get("ganho") or "nenhum",
                             corte=99.0 if corte is None else corte, largura=200, altura=1000)
        except mss.ErroSismica as e:
            raise ErroUsuario(str(e)) from e
        fig["pontos"] = base64.b64encode(fig["pontos"]).decode("ascii")
        return {"poco": r["poco"], "traco": traco, "fonte": r["fonte"], "curvas": r["curvas"], "figura": fig, "semelhanca": comparar,
                "sismograma": {k: s[k] for k in ("tempo", "md", "sintetico", "topos", "avisos", "frequencia", "polaridade", "gardner", "curvas",
                                                 "falhas", "resolucao_m", "amarracao")}}
