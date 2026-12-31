"""Projetos e tela inicial (0.58): lista de projetos, criar, abrir outro, e o estado de cada módulo."""
from __future__ import annotations

import os
import re
import subprocess
import sys
import threading

import webview

from motor import copia as mcs
from motor import projetos as mpj

from . import base
from .base import ErroUsuario, resposta_segura


class ProjetosAPI:
    # ------------------------------------------------------------ lista e cartões
    @staticmethod
    def _raiz_app() -> str:
        """Onde nascem os projetos novos: `projetos/` ao lado do ambiente_teste (código) ou `Projetos\\` (instalado)."""
        if base.INSTALADO:
            return os.path.dirname(os.path.abspath(base.PASTA_PROJETO))
        return os.path.join(os.path.dirname(os.path.abspath(base.PASTA_PROJETO)), mpj.PASTA_PROJETOS)

    def _pastas_projetos(self) -> list[str]:
        prefs = self._preferencias().ler()
        return mpj.conhecidos(base.PASTA_PROJETO, prefs.get("projetos", []), self._raiz_app())

    def _projeto_inicial(self) -> str:
        """A pasta que abre ao iniciar: a última escolhida, se ainda é um projeto; senão, a principal."""
        atual = self._preferencias().ler().get("projeto_atual") or ""
        return atual if atual and mpj.eh_projeto(atual) else base.PASTA_PROJETO

    @resposta_segura
    def projetos(self):
        aberto = self._projeto.pasta if self._projeto else ""
        lista = [mpj.resumo(p, base.PASTA_PROJETO) for p in self._pastas_projetos()]
        for r in lista:
            r["aberto"] = bool(aberto) and os.path.normcase(r["pasta"]) == os.path.normcase(aberto)
        return {"projetos": lista, "aberto": aberto}

    @resposta_segura
    def projeto_criar(self, nome: str, bacias: list | None = None):
        try:
            pasta = mpj.criar(self._raiz_app(), nome, bacias)
        except mpj.ErroProjeto as e:
            raise ErroUsuario(str(e)) from e
        prefs = self._preferencias().ler()
        self._preferencias().atualizar({"projetos": [*prefs.get("projetos", []), pasta]})
        return {"pasta": pasta, "nome": mpj.nome_do_projeto(pasta)}

    @resposta_segura
    def projeto_renomear(self, pasta: str, nome: str):
        if not any(os.path.normcase(pasta) == os.path.normcase(p) for p in self._pastas_projetos()):
            raise ErroUsuario("Projeto desconhecido.")
        try:
            return {"nome": mpj.renomear(pasta, nome)}
        except mpj.ErroProjeto as e:
            raise ErroUsuario(str(e)) from e

    def _projeto_conhecido(self, pasta: str) -> str:
        alvo = next((p for p in self._pastas_projetos()
                     if os.path.normcase(p) == os.path.normcase(os.path.abspath(pasta or ""))), None)
        if alvo is None:
            raise ErroUsuario("Projeto desconhecido.")
        return alvo

    @resposta_segura
    def projeto_impacto_apagar(self, pasta: str):
        """1.8: o que some se o projeto for apagado, para a janela de confirmação."""
        alvo = self._projeto_conhecido(pasta)
        try:
            r = mpj.impacto_apagar(alvo, base.PASTA_PROJETO)
        except mpj.ErroProjeto as e:
            raise ErroUsuario(str(e)) from e
        aberto = self._projeto.pasta if self._projeto else ""
        r["aberto"] = bool(aberto) and os.path.normcase(aberto) == os.path.normcase(alvo)
        return r

    @resposta_segura
    def projeto_apagar(self, pasta: str):
        """1.8: manda a pasta do projeto para a Lixeira e tira o projeto da lista."""
        alvo = self._projeto_conhecido(pasta)
        nome = mpj.nome_do_projeto(alvo, base.PASTA_PROJETO)
        try:
            destino = mpj.apagar(alvo, aberto=self._projeto.pasta if self._projeto else "",
                                 pasta_principal=base.PASTA_PROJETO)
        except mpj.ErroProjeto as e:
            raise ErroUsuario(str(e)) from e
        except OSError as e:
            raise ErroUsuario(f"Não deu para mandar o projeto para a Lixeira: {e}") from e
        prefs = self._preferencias().ler()
        mudancas = {"projetos": [p for p in prefs.get("projetos", [])
                                 if not (isinstance(p, str) and os.path.normcase(os.path.abspath(p)) ==
                                         os.path.normcase(alvo))]}
        if prefs.get("projeto_atual") and os.path.normcase(os.path.abspath(prefs["projeto_atual"])) == \
                os.path.normcase(alvo):
            mudancas["projeto_atual"] = ""
        self._preferencias().atualizar(mudancas)
        if self._projeto:
            self._projeto.registrar("apagou_projeto", nome=nome, pasta=alvo, destino=destino)
        return {"nome": nome, "destino": destino}

    # ------------------------------------------------------------ cópia de segurança (2.0)
    def _progresso_copia(self, fracao: float, texto: str):
        por_cento = int(fracao * 100)
        if (por_cento, texto) != getattr(self, "_copia_mostrado", None):       # a janela só recebe o que mudou
            self._copia_mostrado = (por_cento, texto)
            self._js("progressoCopia", {"por_cento": por_cento, "texto": texto})

    def _rodar_copia(self, func, *args, **kw):
        """Salvar ou restaurar: uma de cada vez, com andamento e cancelamento."""
        if getattr(self, "_copia_rodando", False):
            raise ErroUsuario("Já há uma cópia de segurança em andamento.")
        self._copia_rodando, self._copia_mostrado = True, None
        try:
            return func(*args, progresso=self._progresso_copia, cancelar=lambda: self._copia_cancelada, **kw)
        except mcs.Cancelada:
            return None
        except mpj.ErroProjeto as e:
            raise ErroUsuario(str(e)) from e
        except OSError as e:
            raise ErroUsuario(f"A cópia parou: {e.strerror or e}. Confira o espaço e se a pasta aceita gravação.") from e
        finally:
            self._copia_rodando = False

    @resposta_segura
    def projeto_copia_opcoes(self, pasta: str):
        """O tamanho de cada tipo de cópia (antes de compactar)."""
        alvo = self._projeto_conhecido(pasta)
        try:
            return {"nome": mpj.nome_do_projeto(alvo, base.PASTA_PROJETO), "tamanhos": mcs.tamanhos(alvo),
                    "restritos": mcs.restritos(alvo)}
        except mpj.ErroProjeto as e:
            raise ErroUsuario(str(e)) from e

    @resposta_segura
    def projeto_copia_salvar(self, pasta: str, modo: str, sem_restritos: bool = False):
        """Pergunta onde guardar e grava a cópia de segurança do projeto."""
        alvo = self._projeto_conhecido(pasta)
        if self._projeto and os.path.normcase(self._projeto.pasta) == os.path.normcase(alvo) and (m := self._ocupado()):
            raise ErroUsuario(f"{m}. Espere terminar (ou cancele) antes de fazer a cópia.")
        nome = mpj.nome_do_projeto(alvo, base.PASTA_PROJETO)
        self._copia_cancelada = False
        escolha = self._janela.create_file_dialog(webview.FileDialog.SAVE, directory=os.path.expanduser("~"),
                                                  save_filename=mcs.nome_sugerido(nome),
                                                  file_types=("Cópia do SIAPP (*.zip)",))
        if not escolha:
            return {"cancelado": True}
        destino = escolha[0] if isinstance(escolha, (list, tuple)) else escolha
        r = self._rodar_copia(mcs.salvar, alvo, destino, modo, nome=nome, sem_restritos=sem_restritos is True)
        if r is None:
            return {"cancelado": True}
        mpj.Projeto(alvo).registrar("salvou_copia", arquivo=os.path.basename(r["arquivo"]), modo=modo,
                                    arquivos=r["arquivos"], bytes=r["bytes"])
        return r

    @resposta_segura
    def projeto_copia_cancelar(self):
        self._copia_cancelada = True
        return {}

    @resposta_segura
    def projeto_copia_escolher(self):
        """Escolhe uma cópia e mostra o que há nela (nada é gravado)."""
        escolha = self._janela.create_file_dialog(webview.FileDialog.OPEN, directory=os.path.expanduser("~"),
                                                  file_types=("Cópia do SIAPP (*.zip)", "Todos os arquivos (*.*)"))
        if not escolha:
            return {"cancelado": True}
        caminho = escolha[0] if isinstance(escolha, (list, tuple)) else escolha
        try:
            previa = mcs.previa(caminho)
        except mpj.ErroProjeto as e:
            raise ErroUsuario(str(e)) from e
        self._copia_escolhida = caminho
        usados = {mpj.nome_do_projeto(p, base.PASTA_PROJETO).lower() for p in self._pastas_projetos()}
        nome = previa["nome"] or "Projeto"
        sugerido, k = nome, 2
        while sugerido.lower() in usados:
            sugerido = f"{nome[:44]} (restaurado)" if k == 2 else f"{nome[:44]} (restaurado {k - 1})"
            k += 1
        return {"arquivo": os.path.basename(caminho), "previa": previa, "nome_sugerido": sugerido}

    @resposta_segura
    def projeto_copia_restaurar(self, nome: str):
        """Cria um projeto novo com a cópia escolhida em `projeto_copia_escolher`."""
        caminho = getattr(self, "_copia_escolhida", None)
        if not caminho:
            raise ErroUsuario("Escolha o arquivo da cópia de novo.")
        self._copia_cancelada = False
        pasta = self._rodar_copia(mcs.restaurar, caminho, self._raiz_app(), nome)
        if pasta is None:
            return {"cancelado": True}
        self._copia_escolhida = None
        prefs = self._preferencias().ler()
        self._preferencias().atualizar({"projetos": [*prefs.get("projetos", []), pasta]})
        return {"pasta": pasta, "nome": mpj.nome_do_projeto(pasta)}

    # ------------------------------------------------------------ trocar de projeto
    def _ocupado(self) -> str:
        if self._fila.ativa:
            return "Há downloads em andamento"
        if getattr(self._fila_docs, "_thread", None) is not None:
            return "Há documentos sendo processados (OCR)"
        return ""

    @resposta_segura
    def projeto_abrir(self, pasta: str):
        """Abre outro projeto. Com um projeto já aberto, o SIAPP reabre (tudo começa limpo no projeto novo)."""
        conhecidos = self._pastas_projetos()
        alvo = next((p for p in conhecidos if os.path.normcase(p) == os.path.normcase(os.path.abspath(pasta or ""))), None)
        if alvo is None or not (mpj.eh_projeto(alvo) or alvo == base.PASTA_PROJETO):
            raise ErroUsuario("Esse projeto não foi encontrado (a pasta foi movida ou apagada?).")
        if self._projeto is not None and os.path.normcase(self._projeto.pasta) == os.path.normcase(alvo):
            return {"pasta": alvo, "ja_aberto": True}
        motivo = self._ocupado()
        if motivo:
            raise ErroUsuario(f"{motivo}. Espere terminar (ou cancele) antes de trocar de projeto.")
        self._preferencias().atualizar({"projeto_atual": "" if alvo == base.PASTA_PROJETO else alvo})
        if self._projeto is None:
            os.makedirs(alvo, exist_ok=True)
            return self._abrir_projeto(alvo)
        self._reiniciar()
        return {"pasta": alvo, "reiniciando": True}

    def _reiniciar(self):
        """Fecha esta instância e abre outra (pelo lançador, quando existe: mesma janelinha de carregamento)."""
        vbs = os.path.join(base.PASTA_APP, "SIAPP.vbs")
        if base.INSTALADO:                                   # 0.67: o SIAPP.exe do instalador
            cmd = [sys.executable]
        elif sys.platform == "win32" and os.path.isfile(vbs):
            cmd = [os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "System32", "wscript.exe"), "//nologo", vbs]
        else:
            cmd = [sys.executable, os.path.join(base.PASTA_APP, "siapp.py")]
        extra = {"creationflags": 0x08000000} if sys.platform == "win32" else {}   # CREATE_NO_WINDOW
        subprocess.Popen(cmd, cwd=os.path.dirname(cmd[-1]) if base.INSTALADO else base.PASTA_APP, close_fds=True, **extra)

        def fechar():
            try:
                self._janela.destroy()
            except Exception:  # noqa: BLE001
                pass
        threading.Timer(0.6, fechar).start()

    # ------------------------------------------------------------ módulos na tela inicial
    @resposta_segura
    def inicio_resumo(self):
        """Uma ou duas linhas por módulo, com números do projeto aberto, e a ação sugerida."""
        self._exigir_projeto()
        b = self._banco

        def um(sql, args=()):
            with b.leitura() as c:
                r = c.execute(sql, args).fetchone()
            return (r[0] if r and r[0] is not None else 0) if r else 0

        bacias = [r[0] for r in self._consultar("SELECT bacia, count(*) n FROM acervo_pocos GROUP BY bacia ORDER BY n DESC")]
        lev = um("SELECT count(DISTINCT poco_id) FROM acervo_pocos WHERE poco_id IS NOT NULL")
        listados = um("SELECT count(*) FROM acervo_arquivos")
        baixados = um("SELECT count(*) FROM arquivos")
        docs = um("SELECT count(*) FROM arquivos WHERE tipo = 'documento'")
        com_texto = len(self._projeto.resumo_texto())
        perfis = um("SELECT count(*) FROM arquivos WHERE tipo = 'perfil'")
        lidos = um("SELECT count(*) FROM perfis WHERE erro IS NULL OR erro = ''")
        cadastro = um("SELECT count(*) FROM pocos")
        com_topos = um("SELECT count(DISTINCT poco_id) FROM agp_unidades WHERE poco_id IS NOT NULL")
        from motor import bloco as mbl
        from motor import rocha_geradora as mrg
        from motor import secao as msc
        pasta_exec = self._projeto.pasta_de("execucoes")
        secoes, blocos = msc.execucoes(pasta_exec), mbl.execucoes(pasta_exec)
        geo = mrg.bacias(b)
        from motor import armazenamento as mar
        armaz = mar.bacias(b)
        # as contas guardadas (comparação de campos, blocos e campos) começam pela data: 20261230-101500_...
        pasta_viab = os.path.join(pasta_exec, "viabilidade")
        contas = sorted(n[:15] for n in (os.listdir(pasta_viab) if os.path.isdir(pasta_viab) else [])
                        if n.endswith(".json") and re.match(r"\d{8}-\d{6}_", n))
        ultima = f"{contas[-1][:4]}-{contas[-1][4:6]}-{contas[-1][6:8]}T{contas[-1][9:11]}:{contas[-1][11:13]}:{contas[-1][13:15]}" if contas else None
        return {
            "geradora": {"bacias": [g["bacia"] for g in geo], "amostras": sum(g["amostras"] for g in geo),
                         "pocos": sum(g["pocos"] for g in geo)},
            "armaz": {"bacias": len(armaz), "pocos": sum(x["pocos"] for x in armaz), "conclusoes": mar.quantas_conclusoes(b)},
            "viab": {"n": len(contas), "ultima": ultima},
            "dados": {"bacias": [x for x in bacias if x], "pocos": lev, "listados": listados, "baixados": baixados},
            "docs": {"total": docs, "com_texto": com_texto, "sem_texto": max(0, docs - com_texto)},
            "perfis": {"total": perfis, "lidos": min(lidos, perfis) if perfis else lidos},
            "mapa": {"cadastro": cadastro, "com_topos": com_topos},
            "secao": {"n": len(secoes), "ultima": ({"quando": secoes[0]["criado_em"], "pocos": len(secoes[0]["pocos"])}
                                                   if secoes else None)},
            "bloco": {"n": len(blocos), "ultimo": ({"quando": blocos[0]["criado_em"], "pocos": blocos[0]["n_pocos"]}
                                                   if blocos else None)},
        }

    def _consultar(self, sql: str, args=()):
        with self._banco.leitura() as c:
            return c.execute(sql, args).fetchall()
