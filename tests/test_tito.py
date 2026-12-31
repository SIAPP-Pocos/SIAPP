"""Tito (2.0): dicas curtas em cada aba, conforme a situação. Os rótulos citados existem na tela, as poses estão no
lugar, ele fala sozinho uma vez por aba, não interrompe e a escolha de Configurações vale."""
import os
import re

import pytest

from interface_util import abrir_destacada, clicar_aba, foto
from motor import preferencias as mpf
from test_ajuda import UI, _ler, _sem_espacos, _texto_da_interface

JS = _ler(os.path.join(UI, "js", "tito.js"))
FALANDO = "!document.getElementById('tito-fala').hidden"
CALADO = "document.getElementById('tito-fala').hidden"


# ------------------------------------------------------------ textos, poses e preferências
def test_rotulos_das_dicas_existem_na_interface():
    rotulos = set(re.findall(r"\*\*(.+?)\*\*", JS)) - {" "}
    assert len(rotulos) > 10
    tela = _texto_da_interface()          # inclui o próprio tito.js, mas os rótulos lá vêm entre asteriscos
    sem_dicas = tela.replace(_sem_espacos(JS), "")
    faltando = sorted(r for r in rotulos if _sem_espacos(r) not in sem_dicas)
    assert not faltando, f"rótulos das dicas que não aparecem na tela: {faltando}"


def test_dicas_curtas_com_pose_que_existe():
    ids = re.findall(r'\{ id: "([\w-]+)", tipo: "([^"]+)", pose: "(\w+)"', JS)
    assert len(ids) == 46 and len({i for i, _, _ in ids}) == 46
    assert {t for _, t, _ in ids} == {"Próximo passo", "Atalho", "Confira"}
    for pose in {p for _, _, p in ids} | set(re.findall(r'pose: "(\w+)"', JS)) | {"espiando"}:
        caminho = os.path.join(UI, "img", "mascote", f"{pose}.png")
        assert os.path.getsize(caminho) < 30_000, caminho
    for texto in re.findall(r'texto: "([^"]+)"', JS):
        assert len(texto) < 150, texto


def test_o_usuario_le_tito_e_nao_mascote():
    """O nome dele é Tito: "mascote" só em nome de arquivo, id, classe e comentário."""
    html = re.sub(r"<!--.*?-->", "", _ler(os.path.join(UI, "index.html")), flags=re.S)
    visivel = re.sub(r"<[^>]+>", " ", html) + " ".join(re.findall(r'(?:title|aria-label|alt|placeholder)="([^"]*)"', html))
    assert "mascote" not in visivel.lower() and "Tito" in visivel


def test_preferencias_do_tito():
    p = mpf.normalizar({"tito": {"modo": "gritar", "abas": {"docs": True, "xyz": True}, "dicas": {"docs-ocr": True, "A B": True}}})
    assert p["tito"] == {"modo": "primeira", "abas": {"docs": True}, "dicas": {"docs-ocr": True}}
    assert mpf.normalizar({"tito": "x"})["tito"]["modo"] == "primeira"
    m = mpf.mesclar(p, {"tito": {"abas": {"mapa": True}}})                  # outra janela: soma, não apaga
    m = mpf.mesclar(m, {"tito": {"modo": "clique"}})
    assert m["tito"] == {"modo": "clique", "abas": {"docs": True, "mapa": True}, "dicas": {"docs-ocr": True}}
    assert mpf.PADRAO["tito"] == {"modo": "primeira", "abas": {}, "dicas": {}}


# ------------------------------------------------------------ na tela
def _abrir_projeto(janela):
    janela.page.click("#ini-pasta")
    janela.esperar("projetoAberto && resumoInicio")


def _ligar(janela):
    janela.page.evaluate("mudarModoTito('primeira')")


def _dica(janela):
    return janela.page.get_attribute("#tito-tipo", "data-dica")


@pytest.mark.interface
def test_tito_fala_uma_vez_em_cada_aba(janela):
    p = janela.page
    _ligar(janela)
    p.wait_for_timeout(1200)
    assert p.evaluate(CALADO)                                    # sem projeto aberto, não fala sozinho
    _abrir_projeto(janela)
    janela.esperar(FALANDO)
    assert _dica(janela) == "inicio-acervo"
    assert not p.is_visible("#tito") and not p.is_visible("#mascote-ajuda")      # um Tito só na tela
    p.click("#tito-mostrar")
    assert p.evaluate("document.querySelector('.tito-alvo').closest('[data-modulo]').dataset.modulo") == "dados"
    foto(janela, "tito-inicio")
    p.click("#tito-entendi")
    assert p.evaluate("!document.querySelector('.tito-alvo')") and p.is_visible("#mascote-ajuda")

    clicar_aba(p, "dados")
    janela.esperar(FALANDO)
    assert _dica(janela) == "acervo-conectar" and p.is_visible("#tito-pose")
    assert "Conectar" in p.text_content("#tito-texto") and "*" not in p.text_content("#tito-texto")
    foto(janela, "tito-acervo")
    clicar_aba(p, "docs")                                          # trocar de aba cala na hora
    assert p.evaluate(CALADO)
    clicar_aba(p, "dados")
    p.wait_for_timeout(1600)
    assert p.evaluate(CALADO)                                    # já falou aqui
    p.click("#tito")                                              # clicar traz a dica de volta
    assert p.evaluate(FALANDO) and _dica(janela) == "acervo-conectar"
    p.keyboard.press("Escape")
    assert p.evaluate(CALADO) and p.evaluate("document.activeElement.id") == "tito"
    janela.esperar("prefs.tito.abas.dados && prefs.tito.dicas['acervo-conectar']")
    assert janela.api._preferencias().ler()["tito"]["abas"] == {"projeto": True, "dados": True}
    assert not janela.erros_js


@pytest.mark.interface
def test_tito_ponto_quando_a_situacao_muda(janela):
    p = janela.page
    _abrir_projeto(janela)
    _ligar(janela)
    janela.esperar(FALANDO)
    p.click("#tito-entendi")
    clicar_aba(p, "dados")
    janela.esperar(FALANDO)
    p.evaluate("baciaConectada = 'Sergipe'; atualizarBaciaLevantamento(); titoConferir(0)")
    janela.esperar(CALADO)                                       # conectou: a dica de conectar não vale mais
    janela.esperar("!document.getElementById('tito-ponto').hidden")
    assert p.evaluate(CALADO)                                    # só o ponto, sem interromper
    assert p.get_attribute("#tito", "aria-label") == "Tito tem uma dica nova"
    p.click("#tito")
    assert _dica(janela) == "acervo-levantar" and not p.is_visible("#tito-ponto")
    p.click("#tito-mostrar")
    assert p.evaluate("document.querySelector('.tito-alvo').dataset.sub") == "levantamento"
    assert p.text_content("#tito-mostrar") == "Esconder"


@pytest.mark.interface
def test_tito_nao_interrompe(janela):
    p = janela.page
    _abrir_projeto(janela)
    clicar_aba(p, "dados")
    p.evaluate("abrirConfig('config')")
    _ligar(janela)
    p.wait_for_timeout(1500)
    assert p.evaluate(CALADO)                                    # janela aberta
    p.evaluate("eventoDownload({tipo: 'inicio', indice: 1, total: 1, nome: 'a.pdf', poco: 'X', tamanho: 10})")
    p.click("#cfg-fechar")
    p.wait_for_timeout(1500)
    assert p.evaluate(CALADO)                                    # download em andamento
    p.evaluate("eventoDownload({tipo: 'ocioso', baixados: 1, bytes: 10})")
    janela.esperar(FALANDO)


@pytest.mark.interface
def test_tito_configuracoes_e_passo_a_passo(janela):
    p = janela.page
    _abrir_projeto(janela)
    p.click("#aba-perfis")
    janela.esperar("!document.getElementById('tito').hidden")
    p.wait_for_timeout(1000)
    assert p.evaluate(CALADO)                                    # "só quando eu clicar"
    p.click("#tito")
    assert "Não tenho dica nova" in p.text_content("#tito-texto") and not p.is_visible("#tito-mostrar")
    assert p.text_content("#tito-modo") == "Voltar a falar sozinho"
    p.click("#tito-passos")
    assert p.get_attribute(".cu-tema-btn[aria-current='true']", "data-tema") == "perfis"
    p.click("#dlg-fechar")
    p.click("#btn-config")
    assert p.input_value("#cfg-tito") == "clique"
    foto(janela, "tito-config")
    p.select_option("#cfg-tito", "esconder")
    p.click("#cfg-fechar")
    janela.esperar("document.getElementById('tito').hidden && prefs.tito.modo === 'esconder'")
    p.click("#aba-projeto")
    assert p.is_visible("#mascote-ajuda")                         # o do Início continua
    d = abrir_destacada(janela, "mapa")                           # vale em janela própria
    d.esperar("document.getElementById('tito').hidden")
    p.evaluate("mudarModoTito('clique')")
    d.esperar("!document.getElementById('tito').hidden")
    d.page.close()


@pytest.mark.interface
def test_tito_varias_dicas_e_segunda_visita(janela):
    p = janela.page
    _abrir_projeto(janela)
    p.evaluate("bl.modelo = {}; bl.tela = 'bloco'; trocarAba('bloco')")
    janela.esperar("tito.vista === 'bloco'")
    p.click("#tito")
    assert _dica(janela) == "bloco-validar" and not p.is_visible("#tito-contador")
    p.click("#tito-entendi")
    clicar_aba(p, "dados")
    janela.esperar("tito.vista === 'dados'")
    p.evaluate("trocarAba('bloco')")
    janela.esperar("tito.vista === 'bloco' && tito.voltou")
    p.click("#tito")
    assert p.text_content("#tito-n") == "1 de 2"
    p.click("#tito-prox")
    assert _dica(janela) == "bloco-exagero" and p.text_content("#tito-n") == "2 de 2"


@pytest.mark.interface
def test_tito_situacoes_que_dependem_do_projeto(janela):
    """As situações que os outros testes não montam: poços no projeto, OCR, base nova e viabilidade sem camadas."""
    p = janela.page
    _abrir_projeto(janela)
    ids = "titoDicas().map((d) => d.id)"
    p.evaluate("titoAvaliar(); resumoInicio.dados.pocos = 3; resumoInicio.dados.bacias = ['Sergipe']")
    assert p.evaluate(ids) == ["inicio-busca", "inicio-areas"]
    assert "Ctrl+K" in p.evaluate("DICAS_TITO.projeto[1].texto()")
    p.evaluate("prefs.atalhos.busca = ''")
    assert "**Buscar poço**" in p.evaluate("DICAS_TITO.projeto[1].texto()")

    p.click("#aba-viab")
    janela.esperar("tito.vista === 'viab' && ext.camadas.length > 0")
    assert p.evaluate(ids) == ["viab-camadas"]

    p.click("#aba-comunidade")
    janela.esperar("tito.vista === 'comunidade'")
    p.evaluate("novidadeBase = {ha_novidade: true, versao: '9', pacotes_novos: []}")
    assert p.evaluate(ids) == ["com-base"]

    clicar_aba(p, "docs")
    janela.esperar("tito.vista === 'docs'")
    p.evaluate("""$('painel-pagina').hidden = false; $('pg-aviso').hidden = false;
                  paginaAtual = {processado: true}; tr.fatos = []""")
    assert p.evaluate(ids) == ["docs-ocr", "docs-guardar"]
    p.set_viewport_size({"width": 620, "height": 700})
    p.evaluate("mudarAparencia({tema: 'escuro', fonte: 'G'})")
    p.click("#tito")
    caixa = p.evaluate("(() => { const r = document.querySelector('.tito-balao').getBoundingClientRect(); "
                       "return [r.left, r.right, r.top]; })()")
    assert caixa[0] > 0 and caixa[1] <= 620 and caixa[2] > 0          # cabe na janela estreita, com texto grande
    foto(janela, "tito-estreito")


@pytest.mark.interface
def test_tito_dicas_de_geofisica_e_falhas(janela):
    """2.4: sismograma, linhas sísmicas, temperatura, gravimetria, magnetometria e falhas, cada uma na sua situação."""
    p = janela.page
    _abrir_projeto(janela)
    ids = "titoDicas().map((d) => d.id)"

    clicar_aba(p, "docs")
    janela.esperar("tito.vista === 'docs'")
    assert p.evaluate(ids) == []
    p.evaluate("tito.voltou = true")
    assert p.evaluate(ids) == ["docs-sismica"]
    p.click("#docs-modo-sismica")
    assert p.evaluate(ids) == ["docs-sismica-bacia"] and p.evaluate("DICAS_TITO.docs[4].alvo().id") == "rs-listar"

    clicar_aba(p, "mapa")
    janela.esperar("tito.vista === 'mapa'")
    p.evaluate("$('mapa-vazio').hidden = true; pocosMapa = [{}]; sec.ultima = {}; tito.voltou = false")
    assert p.evaluate(ids) == []
    p.evaluate("tito.voltou = true")
    assert p.evaluate(ids) == ["pocos-temperatura", "pocos-sismica"]
    p.evaluate("tg.dados = {}; mg.camada = {}; sig.faixas.sgb_gravimetria = {}; ls.info = {}")
    assert p.evaluate(ids) == ["pocos-terreno", "pocos-gravimetria", "pocos-magnetometria"]
    p.fill("#tg-superficie", "28")
    assert "pocos-terreno" not in p.evaluate(ids)

    p.evaluate("tg.dados = mg.camada = ls.info = null; delete sig.faixas.sgb_gravimetria; trocarAba('bloco')")
    janela.esperar("tito.vista === 'bloco'")
    p.evaluate("fa.lista = [{id: 'f1'}]")
    assert "bloco-falhas" in p.evaluate(ids)
    p.evaluate("fa.escolhas = {f1: {rejeito_m: '', alto: 0}}")
    assert "bloco-falhas" not in p.evaluate(ids)

    p.evaluate("""trocarAba('perfis'); for (let e = $('si-calcular'); e; e = e.parentElement) e.hidden = false;
                  si.info = {}; pf.fatos = pf.fatos || []""")
    janela.esperar("tito.vista === 'perfis'")
    assert "perfis-sismograma" in p.evaluate(ids)
    p.evaluate("si.dados = {gardner: true}")
    assert "perfis-sismograma" not in p.evaluate(ids) and "perfis-sismograma-densidade" in p.evaluate(ids)
