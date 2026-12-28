"""Ponte: linhas sísmicas do REATE (levantamentos da bacia, linhas no mapa, download só do que a pessoa escolher)."""

from __future__ import annotations

import os
import shutil
import threading

from motor import projeto as mp
from motor import reate
from motor import sismica_reate as msr

from .base import ErroUsuario, resposta_segura


class SismicaReateAPI:
    _clientes_sismica: dict = {}
    _trava_sismica = threading.Lock()

    def _cliente_sismica(self, bacia: str, uso: str = "lista"):
        """Uma conexão por bacia e por uso: um download grande não trava a listagem."""
        if bacia not in reate.BACIAS:
            raise ErroUsuario("Escolha uma bacia da lista.")
        with self._trava_sismica:
            chave = (bacia, uso)
            if chave not in self._clientes_sismica:
                self._clientes_sismica[chave] = reate.ClienteREATE.da_bacia(bacia)
            return self._clientes_sismica[chave]

    def _arquivo_sismica(self, bacia: str, nome: str) -> str:
        return os.path.join(self._projeto.pasta, "sig", "reate", mp.nome_seguro(bacia), mp.nome_seguro(nome) + ".json")

    def _levs_sismica(self, bacia: str, atualizar: bool = False) -> dict:
        """A lista da bacia: a guardada no projeto ou, na primeira vez, a do portal."""
        self._exigir_projeto()
        cliente = self._cliente_sismica(bacia)
        caminho = self._arquivo_sismica(bacia, "levantamentos")
        guardada = None if atualizar else mp.ler_json(caminho)
        if guardada:
            return guardada
        lista = {"bacia": bacia, "listado_em": mp.agora(), "levantamentos": msr.listar(cliente, self._status)}
        mp.salvar_json(caminho, lista)
        self._projeto.registrar("listou_sismica", bacia=bacia, levantamentos=len(lista["levantamentos"]))
        return lista

    def _lev_sismica(self, bacia: str, nome: str, tipo: str) -> dict:
        lev = next((v for v in self._levs_sismica(bacia)["levantamentos"] if v["nome"] == nome and v["tipo"] == tipo), None)
        if lev is None:
            raise ErroUsuario("Este levantamento não está na lista da bacia. Atualize a lista.")
        return lev

    def _destino_sismica(self, bacia: str, tipo: str, caminho: str) -> str:
        pasta, nome = msr.nome_local(caminho)
        return self._projeto.destino_bruto(bacia, f"SISMICA_{tipo}", pasta, nome)

    def _com_situacao(self, bacia: str, tipo: str, arquivos: list[dict]) -> list[dict]:
        """Cada arquivo com o nome, o processamento e, se já está no computador, onde."""
        saida = []
        for a in arquivos:
            destino = self._destino_sismica(bacia, tipo, a["caminho"])
            pronto = os.path.isfile(destino) and os.path.getsize(destino) == a["tamanho"]
            saida.append({"caminho": a["caminho"], "tamanho": a["tamanho"], "nome": a["caminho"].rsplit("/", 1)[-1],
                          "processo": msr.processo(a["caminho"]), "linha": msr.linha_escrita(a["caminho"]), "rel": self._projeto.rel(destino) if pronto else None})
        return saida

    @resposta_segura
    def sismica_reate_listar(self, bacia: str, atualizar: bool = False):
        r = self._levs_sismica(bacia, bool(atualizar))
        return {"bacia": bacia, "listado_em": r["listado_em"], "levantamentos": [msr.resumo(v) for v in r["levantamentos"]]}

    @resposta_segura
    def sismica_baixadas(self):
        """Os SEG-Y de superfície que já estão no projeto, por bacia e levantamento."""
        self._exigir_projeto()
        saida = []
        for bacia in sorted(os.listdir(self._projeto.pasta_bruto)):
            for tipo in ("2D", "3D"):
                base = os.path.join(self._projeto.pasta_bruto, bacia, f"SISMICA_{tipo}")
                for raiz, _dirs, nomes in os.walk(base):
                    pasta = os.path.relpath(raiz, base).split(os.sep)[0]
                    for n in nomes:
                        caminho = os.path.join(raiz, n)
                        if n.lower().endswith(msr.EXTENSOES):
                            saida.append({"bacia": bacia, "tipo": tipo, "levantamento": pasta, "nome": n,
                                          "tamanho": os.path.getsize(caminho), "rel": self._projeto.rel(caminho)})
        return {"arquivos": sorted(saida, key=lambda a: (a["bacia"], a["levantamento"], a["nome"]))}

    @resposta_segura
    def sismica_reate_procurar(self, nome: str, tipo: str):
        """Em que bacia do REATE está um levantamento da camada da ANP. `bacia` vazia: em nenhuma."""
        self._exigir_projeto()
        alvo, sem_resposta = str(nome).strip().upper(), []
        for b in msr.ordem_das_bacias(nome, reate.BACIAS):
            guardada = mp.ler_json(self._arquivo_sismica(b, "levantamentos"))
            if guardada:
                nomes = [v["nome"] for v in guardada["levantamentos"] if v["tipo"] == tipo]
            else:
                self._status(f"Procurando {nome} no REATE: {b}…")
                try:
                    nomes = [i["nome"] for i in self._cliente_sismica(b).listar(f"/SISMICA_{tipo}/") if i["pasta"]]
                except reate.ErroREATE as e:
                    if "não encontrada" not in str(e):          # a bacia sem essa pasta não é falha
                        sem_resposta.append(b)
                    continue
            achado = next((n for n in nomes if n.upper() == alvo), None)
            if achado:
                return {"bacia": b, "nome": achado, "sem_resposta": []}
        return {"bacia": "", "nome": "", "sem_resposta": sem_resposta}

    @resposta_segura
    def sismica_reate_arquivos(self, bacia: str, nome: str, tipo: str):
        """Todos os arquivos de sísmica do levantamento, sem ler a posição das linhas."""
        lev = self._lev_sismica(bacia, nome, tipo)
        return {"arquivos": self._com_situacao(bacia, tipo, lev["sismica"])}

    @resposta_segura
    def sismica_reate_linhas(self, bacia: str, nome: str):
        """As linhas de um levantamento 2D, com o traçado e os arquivos de cada uma."""
        lev = self._lev_sismica(bacia, nome, "2D")
        caminho = self._arquivo_sismica(bacia, nome)
        r = mp.ler_json(caminho)
        if not r or r.get("arquivos") != len(lev["sismica"]):
            cliente = self._cliente_sismica(bacia)
            temporario = caminho + ".p190"

            def ler(a):
                def progresso(feito, total):
                    self._status(f"{nome}: baixando a posição das linhas ({100 * feito // max(total, 1)}%)…")
                for resto in (temporario, temporario + ".part"):     # sobra de outro arquivo não pode ser retomada
                    if os.path.exists(resto):
                        os.remove(resto)
                cliente.baixar(a["caminho"], temporario, a["tamanho"], progresso=progresso)
                with open(temporario, "rb") as f:
                    return f.read()
            try:
                r = {**msr.montar_linhas(lev, ler, self._status), "arquivos": len(lev["sismica"])}
            finally:
                if os.path.exists(temporario):
                    os.remove(temporario)
            mp.salvar_json(caminho, r)
        return {"bacia": bacia, "nome": nome, "avisos": r["avisos"], "sem_lugar": self._com_situacao(bacia, "2D", r["sem_lugar"]),
                "linhas": [{"nome": x["nome"], "pontos": x["pontos"], "arquivos": self._com_situacao(bacia, "2D", x["arquivos"])}
                           for x in r["linhas"]]}

    @resposta_segura
    def sismica_reate_baixar(self, bacia: str, nome: str, tipo: str, caminhos: list):
        """Põe na fila só os arquivos pedidos, que têm de ser deste levantamento."""
        lev = self._lev_sismica(bacia, nome, tipo)
        dele = {a["caminho"]: a["tamanho"] for a in lev["sismica"]}
        pedidos = [c for c in dict.fromkeys(caminhos or []) if c in dele]
        if not pedidos or len(pedidos) != len(set(caminhos)):
            raise ErroUsuario("Arquivo fora deste levantamento. Atualize a lista da bacia.")
        cliente = self._cliente_sismica(bacia, "download")
        tarefas = [{"cliente": cliente, "projeto": self._projeto, "bacia": bacia, "poco": f"SISMICA_{tipo}", "caminho": c,
                    "nome": c.rsplit("/", 1)[-1], "tamanho": dele[c], "destino": self._destino_sismica(bacia, tipo, c)} for c in pedidos]
        falta = sum(t["tamanho"] for t in tarefas if not os.path.exists(t["destino"]))
        livre = shutil.disk_usage(self._projeto.pasta).free
        if falta > livre - 500e6:
            pede, tem = (f"{v / 1e9:.1f}".replace(".", ",") for v in (falta, livre))
            raise ErroUsuario(f"Não cabe no disco: são {pede} GB para baixar e há {tem} GB livres.")
        r = self._fila.adicionar(tarefas)
        self._projeto.registrar("pediu_download", bacia=bacia, poco=nome, arquivos=[t["nome"] for t in tarefas],
                                bytes=sum(t["tamanho"] for t in tarefas))
        return r
