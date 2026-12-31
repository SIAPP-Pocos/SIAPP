"""Interface de verdade num navegador sem tela (pulado sem Playwright)."""
import json
import os
import re
import zipfile

import pytest

from interface_util import clicar_aba

pytestmark = pytest.mark.interface


def abrir_projeto(janela):
    janela.page.click("#ini-pasta")
    janela.esperar("document.getElementById('ini-pasta').disabled")


def abrir_partes(p):
    """2.1: as partes da ficha do poço começam fechadas; abre todas."""
    p.evaluate("document.querySelectorAll('#fi-corpo details').forEach((d) => { d.open = true; })")


def conectar(janela, bacia="Potiguar"):
    """1.8: a bacia é escolhida uma vez só, no Catálogo do REATE; na primeira vez, o SIAPP lista as pastas de poço."""
    p = janela.page
    ir(p, "dados", "catalogo")
    p.select_option("#sel-bacia", bacia)
    p.click("#btn-conectar")
    janela.esperar("document.getElementById('pastas-info').textContent.includes('listadas em')", 30)


def ir(p, aba, sub=None):
    """Vai até uma aba (e uma sub-aba do Acervo). Correlação e Modelagem são abas próprias no topo
    (ir(p, "interp", "bloco") abre a Modelagem). Desde a 2.4, o que fica numa área (Dados, Geologia e Reservatório) é um
    item do menu dela."""
    if aba == "interp":
        clicar_aba(p, "modelo" if sub == "bloco" else "interp")
        if sub == "bloco":       # 0.59: os passos vêm recolhidos (receita); os testes mexem em tudo
            p.evaluate("document.querySelectorAll('#vista-bloco details.passo').forEach(d => d.open = true)")
        return
    clicar_aba(p, aba)
    if sub and aba == "dados":
        p.click(f".sub-nav [data-sub='{sub}']")


def aba_bloco(p, tela, visao=""):
    """Tela da Modelagem (montar, bloco, camadas, validar, exportar) e, dentro dela, a visão (2.1)."""
    p.click(f"#bl-aba-{tela}")
    if visao:
        p.click(f"[data-subvista='{tela}:{visao}']")


def menu_janela(p):
    """Abre o menu "⋯" do topo (Dividir a janela, Abrir em janela)."""
    p.click("#btn-janelas")


def abrir_avancado(p, ident):
    """Abre uma seção recolhida (<details class="avancado">) da barra lateral."""
    p.eval_on_selector(f"#{ident}", "d => d.open = true")


def test_abre_no_inicio_e_abre_projeto(janela):
    p = janela.page
    assert re.match(r"v\d+\.\d+\.\d+", p.text_content("#versao"))
    assert p.is_visible("#vista-projeto") and not p.is_visible("#vista-dados")
    abrir_projeto(janela)
    janela.esperar("document.querySelectorAll('#ini-modulos .mod').length === 5")     # 2.4: módulos por área
    assert p.locator("#ini-modulos [data-modulo]").evaluate_all("l => l.map(e => e.dataset.modulo)") == [
        "dados", "docs", "secao", "bloco", "geradora", "armaz", "mapa", "perfis", "viab"]
    assert "nenhuma bacia" in p.text_content("#ini-modulos [data-modulo=geradora]")
    assert "Nenhuma conta" in p.text_content("#ini-modulos [data-modulo=viab]")
    assert "Nenhum documento baixado" in p.text_content("#ini-modulos [data-modulo=docs]")
    assert p.text_content("#ini-nome") == "Projeto principal"
    clicar_aba(p, "dados")
    assert not p.is_visible("#etapa-bacia.bloqueada")
    assert not janela.erros_js, janela.erros_js


def test_abas_trocam_de_vista(janela):
    p = janela.page
    clicar_aba(p, "docs")
    assert p.is_visible("#vista-docs") and not p.is_visible("#vista-projeto")
    assert "Abra primeiro o projeto" in p.text_content("#docs-resumo")
    ir(p, "comunidade")
    assert p.is_visible("#vista-comunidade")
    assert not janela.erros_js, janela.erros_js


def test_comunidade_autor_exportar_importar(janela):
    p = janela.page
    abrir_projeto(janela)
    api = janela.api
    api.corrigir_palavra("BARIGIRAS", "BARREIRAS")
    ir(p, "comunidade")
    janela.esperar("document.getElementById('com-local').textContent.includes('1 correção')")
    p.click("#btn-exportar")
    janela.esperar("document.querySelector('.rodape').classList.contains('erro')")
    assert "nome" in janela.status()
    p.fill("#autor-nome", "Ruan da Silva Nobre")
    p.fill("#autor-inst", "UFAL")
    p.click("#btn-autor")
    janela.esperar("document.getElementById('status').textContent.includes('Autoria salva')")
    p.click("#btn-exportar")
    janela.esperar("document.getElementById('com-exportado').textContent.includes('contribuicoes/')")
    rel = p.text_content("#com-exportado").split("em ")[1].split(" (")[0]
    # importar o próprio pacote como se fosse de outra pessoa
    api.remover_correcao("BARIGIRAS")
    api._janela.escolha = None
    original = api._janela.create_file_dialog
    api._janela.create_file_dialog = lambda tipo, **kw: (os.path.join(api._projeto.pasta, rel),)
    p.click("#btn-importar")
    janela.esperar("!document.getElementById('previa').hidden")
    assert "1 correção" in p.text_content("#previa")
    p.click("#previa .btn:not(.secundario)")
    janela.esperar("document.querySelectorAll('#lista-pacotes li button').length === 1")
    api._janela.create_file_dialog = original
    clicar_aba(p, "docs")
    janela.esperar("document.getElementById('n-com').textContent === '1'")
    assert not janela.erros_js, janela.erros_js


def test_mapa_com_cadastro_e_ficha(janela):
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    p.click("#aba-mapa")
    janela.esperar("!document.getElementById('mapa-vazio').hidden")
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    p.click("#aba-projeto")
    p.click("#aba-mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('3 poço(s) no mapa')")   # 1.8: todas
    assert p.is_hidden("#mapa-vazio") and p.input_value("#f-bacia") == ""
    p.select_option("#f-bacia", "Potiguar")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('2 poço')")
    p.fill("#f-texto", "AURI")
    janela.esperar("document.querySelectorAll('#lista-mapa button').length === 1")
    p.click("#lista-mapa button")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('72100021414')")
    assert "Pioneiro" in p.text_content("#fi-corpo")
    p.keyboard.press("Escape")
    assert p.is_hidden("#ficha")
    assert not janela.erros_js, janela.erros_js


def test_perfis_inventario_grafico_intervalo_exportar(janela, tmp_path):
    from test_perfis import las_exemplo
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-GMR-13-RN" / "Perfis"
    pasta.mkdir(parents=True)
    las_exemplo(pasta / "7gmr13.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 1")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('#pf-trilhas canvas:not(#pf-nav)').length === 3", 30)
    assert "7-GMR-13-RN" in p.text_content("#pf-titulo")
    # arrastar na trilha marca um intervalo
    cv = p.locator("#pf-trilhas canvas:not(#pf-nav)").nth(1)
    caixa = cv.bounding_box()
    p.mouse.move(caixa["x"] + 30, caixa["y"] + 100)
    p.mouse.down()
    p.mouse.move(caixa["x"] + 30, caixa["y"] + 200)
    p.mouse.up()
    p.click("#pf-acoes-faixa >> text=Salvar como intervalo ou topo…")
    assert p.input_value("#pf-int-topo") and p.input_value("#pf-int-base")
    p.fill("#pf-int-nome", "Reservatório A")
    p.click("#pf-form-int button")
    janela.esperar("document.getElementById('pf-fatos').textContent.includes('Reservatório A')")
    p.click("#pf-las")
    janela.esperar("document.getElementById('pf-exportado').textContent.includes('exportacoes/')")
    assert not janela.erros_js, janela.erros_js


def test_transcricao_com_caixa_e_sugestao(janela, tmp_path):
    import pymupdf
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-GMR-13-RN" / "Pasta de Poco"
    pasta.mkdir(parents=True)
    doc = pymupdf.open()
    pg = doc.new_page()
    pg.insert_text((72, 100), "RELATORIO DE REVESTIMENTO - POCO 7-GMR-13-RN", fontsize=12)
    pg.insert_text((300, 200), "SAPATA: 1234,5 m", fontsize=14)
    doc.save(str(pasta / "rev.pdf"))
    api = janela.api
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    rel = "bruto/Potiguar/7-GMR-13-RN/Pasta de Poco/rev.pdf"
    from motor import documentos as md
    r = md.processar_arquivo(str(pasta / "rev.pdf"), tessdata=str(tmp_path))
    api._projeto.salvar_texto(rel, r)
    api._indice.substituir_documento(rel, "Potiguar", "7-GMR-13-RN", "rev.pdf", r["paginas"], api._corretor)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 1")
    p.click("#lista-docs button")
    janela.esperar("document.getElementById('pg-num').textContent.includes('1 de 1')")
    p.click("#pg-aba-dados")
    assert p.input_value("#tr-poco") == "7-GMR-13-RN"
    p.select_option("#tr-tipo", "revestimento")
    p.locator("#painel-pagina").evaluate("e => e.scrollTop = 0")
    img = p.locator("#pg-img").bounding_box()
    largura, altura = 595, 842                      # página A4 em pontos
    x0, y0 = img["x"] + img["width"] * 290 / largura, img["y"] + img["height"] * 180 / altura
    x1, y1 = img["x"] + img["width"] * 470 / largura, img["y"] + img["height"] * 210 / altura
    p.mouse.move(x0, y0)
    p.mouse.down()
    p.mouse.move(x1, y1)
    p.mouse.up()
    assert p.input_value("#tr-topo") == "1234,5"
    assert "SAPATA" in p.text_content("#tr-caixa-info")
    p.fill("#tr-nome", "Sapata 9 5/8 pol")
    p.click("#tr-form button[type=submit]")
    janela.esperar("document.getElementById('tr-n').textContent === '1'")
    f = api._banco.fatos("7-GMR-13-RN")[0]
    assert f["prof_topo"] == 1234.5 and f["pagina"] == 1 and len(f["caixa"]) == 4 and f["fonte_sha256"]
    assert p.locator("#pg-caixas .pg-caixa.salva").count() == 1
    assert not janela.erros_js, janela.erros_js


def test_tif_sem_processar_abre_amplia_e_arquivo_qualquer_abre_fora(janela, tmp_path, monkeypatch):
    from PIL import Image
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-AURI-12-RN" / "Perfil Convencional"
    pasta.mkdir(parents=True)
    folhas = [Image.new("RGB", (500, 7000), "white"), Image.new("RGB", (500, 700), "gray")]
    folhas[0].save(str(pasta / "perfil.tif"), save_all=True, append_images=folhas[1:])
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 1")
    assert "sem texto" in p.text_content("#lista-docs")
    p.click("#lista-docs button")
    janela.esperar("document.getElementById('pg-num').textContent.includes('1 de 2')")
    assert p.is_visible("#pg-pendente") and not p.is_visible("#pg-texto-box")
    p.click("#pg-prox")
    janela.esperar("document.getElementById('pg-num').textContent.includes('2 de 2')")
    p.click("#pg-ant")
    janela.esperar("document.getElementById('pg-num').textContent.includes('1 de 2')")
    # visor ampliado: faixas sob demanda, zoom e Esc
    p.click("#pg-ampliar")
    janela.esperar("document.querySelectorAll('#v-folha .v-faixa').length === 14")
    janela.esperar("document.querySelectorAll('#v-folha .v-faixa img').length >= 1")
    carregadas = p.locator("#v-folha .v-faixa img").count()
    assert carregadas < 14                         # só o que está perto da tela
    # 1.2: as setas trocam a página também em tela cheia
    p.keyboard.press("ArrowRight")
    janela.esperar("document.getElementById('v-num').textContent === '2 / 2'")
    p.keyboard.press("ArrowLeft")
    janela.esperar("document.getElementById('v-num').textContent === '1 / 2'")
    janela.esperar("document.querySelectorAll('#v-folha .v-faixa').length === 14")
    antes = p.text_content("#v-zoom")
    p.click("#v-mais")
    assert p.text_content("#v-zoom") != antes
    p.locator("#v-area").evaluate("e => e.scrollTop = e.scrollHeight")
    janela.esperar("document.querySelector('#v-folha .v-faixa:last-child img') !== null")
    p.keyboard.press("Escape")
    assert not p.is_visible("#visor") and p.is_visible("#painel-pagina")
    # outro tipo de arquivo: programa do computador
    (pasta / "notas.txt").write_text("x")
    abertos = []
    monkeypatch.setattr("ponte.comunidade.subprocess.Popen", lambda args: abertos.append(args))
    monkeypatch.setattr("ponte.comunidade.sys.platform", "linux")       # 1.6.1: abre pelo ponto comum
    p.evaluate("abrirBaixado('bruto/Potiguar/1-AURI-12-RN/Perfil Convencional/notas.txt')")
    janela.descarregar()
    janela.esperar("document.getElementById('status').textContent.includes('programa do computador')")
    assert abertos and abertos[0][1].endswith("notas.txt")
    # programa não abre por aqui (1.6.1)
    (pasta / "instalar.bat").write_text("echo x")
    p.evaluate("abrirBaixado('bruto/Potiguar/1-AURI-12-RN/Perfil Convencional/instalar.bat')")
    janela.descarregar()
    janela.esperar("document.getElementById('status').textContent.includes('só abre por aqui')")
    assert len(abertos) == 1
    assert not janela.erros_js, janela.erros_js


def test_levantamento_do_acervo_no_mapa(janela, monkeypatch):
    from test_levantamento import TIF_LIS, PDF, ClienteFalso
    from test_pocos import csv_exemplo
    from motor import reate
    falso = ClienteFalso({
        "/POCO/Categoria-1/1-AURI-12-RN/Perfil Convencional/1AURI.tif": TIF_LIS,
        "/POCO/Categoria-7/Categoria-7_parte1/7-GMR-13-RN/Pasta de Poco/pasta.pdf": PDF,
    })
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia", classmethod(lambda cls, bacia, **kw: falso))
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    p.click("#aba-mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('3 poço')")
    conectar(janela)
    ir(p, "dados", "levantamento")
    janela.esperar("document.getElementById('lv-resumo').textContent.includes('Ainda não levantada')")
    p.click("#lv-carregar")
    janela.esperar("document.querySelectorAll('.lv-cat').length === 2")
    p.click("#lv-iniciar")
    janela.esperar("document.getElementById('lv-resumo').textContent.includes('2 pasta(s) de poço')", 30)
    assert "Levantamento concluído" in janela.status()
    texto = p.text_content("#lv-resumo")
    assert ".tif → LIS" in texto and "perfil digital" in texto
    p.click("#aba-mapa")
    assert p.is_visible("#legenda-mapa") and p.input_value("#f-cor") == "acervo"
    assert p.get_attribute("#legenda-mapa", "data-modo") == "acervo"
    p.click("#f-mais")
    p.select_option("#f-acervo", "digital")
    janela.esperar("document.querySelectorAll('#lista-mapa button').length === 1")
    p.click("#lista-mapa button")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('Arquivos de perfil no acervo (1)')")
    assert "LIS em fita" in p.text_content("#fi-corpo")
    ir(p, "dados", "levantamento")
    p.click("#lv-exportar")
    janela.esperar("document.getElementById('status').textContent.includes('_pocos.csv')")
    assert not janela.erros_js, janela.erros_js


def test_conectar_lista_as_pastas_so_na_primeira_vez(janela, monkeypatch):
    """1.8: sem o botão Catalogar. Conectar lista as pastas de poço da bacia na primeira vez; depois, usa o que já tem.
    O levantamento usa a bacia conectada (não há outra escolha de bacia)."""
    from test_levantamento import PDF, TIF_LIS, ClienteFalso
    from motor import reate
    falso = ClienteFalso({
        "/POCO/Categoria-1/1-AURI-12-RN/Perfil Convencional/1AURI.tif": TIF_LIS,
        "/POCO/Categoria-7/Categoria-7_parte1/7-GMR-13-RN/Pasta de Poco/pasta.pdf": PDF,
    })
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia", classmethod(lambda cls, bacia, **kw: falso))
    p = janela.page
    abrir_projeto(janela)
    assert p.locator("#btn-catalogar").count() == 0
    ir(p, "dados", "levantamento")
    assert p.is_disabled("#lv-iniciar")                       # sem bacia conectada, não levanta
    conectar(janela)
    assert "2 pastas de poço" in p.text_content("#pastas-info")
    with janela.api._banco.conexao() as cx:
        assert cx.execute("SELECT count(*) FROM reate WHERE bacia = 'Potiguar'").fetchone()[0] == 2
    listagens = []
    original = falso.listar_pocos
    falso.listar_pocos = lambda *a, **k: listagens.append(1) or original(*a, **k)
    p.click("#btn-conectar")                                 # segunda vez: não lista de novo
    janela.esperar("document.getElementById('status').textContent.startsWith('Conectado')")
    assert listagens == [] and "listadas em" in p.text_content("#pastas-info")
    p.click("#pastas-de-novo")                               # a não ser que peça
    janela.esperar("document.getElementById('status').textContent.includes('pastas de poço listadas')")
    assert listagens
    p.click("#btn-ir-levantamento")
    assert p.is_visible("#etapa-levantamento") and "Potiguar" in p.text_content("#lv-bacia-info")
    assert not p.is_disabled("#lv-iniciar")
    assert not janela.erros_js, janela.erros_js


def test_levantamento_de_outro_projeto_vale_aqui(janela, tmp_path, monkeypatch):
    """1.8: o levantamento feito em outro projeto do computador vale ao conectar (acervo comum)."""
    from test_levantamento import ClienteFalso, portal
    from motor import acervo_comum as mac
    from motor import levantamento as mlv
    from motor import reate
    from motor.banco import Banco
    from ponte import base
    falso = ClienteFalso({k.replace("Alagoas", "Potiguar"): v for k, v in portal().items()})
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia", classmethod(lambda cls, bacia, **kw: falso))
    outro = tmp_path / "outro"
    outro.mkdir()
    b = Banco(str(outro / "projeto.sqlite"))
    mlv.Levantamento(b, "Potiguar", [], emitir=lambda e: None, cliente=falso).executar()
    mac.publicar(b, str(outro), "Tucano Sul", base.pasta_acervo_comum(), "Potiguar")
    p = janela.page
    abrir_projeto(janela)
    ir(p, "dados", "catalogo")
    p.select_option("#sel-bacia", "Potiguar")
    p.click("#btn-conectar")
    janela.esperar("document.getElementById('status').textContent.includes('Tucano Sul')")
    assert "listadas em" in p.text_content("#pastas-info")            # não listou de novo
    ir(p, "dados", "levantamento")
    janela.esperar("document.getElementById('lv-origem') !== null")
    assert "Tucano Sul" in p.text_content("#lv-origem") and "Último levantamento" in p.text_content("#lv-resumo")
    assert not janela.erros_js, janela.erros_js


def test_acervo_mostra_data_e_aviso_de_cada_base(janela):
    """Cadastro, produção e camadas são opções do Acervo; cada tela diz a data, e a opção ganha um ponto quando falta."""
    from motor import pocos as mpo
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    ir(p, "dados", "catalogo")
    janela.esperar("document.getElementById('bases-cadastro').textContent === 'nunca baixado'")
    assert p.is_visible("#bases-aviso-cadastro") and p.is_hidden("#bases-aviso-producao")
    assert "Falta baixar o cadastro" in p.get_attribute(".sub-nav [data-sub='cadastro']", "title")
    assert p.text_content("#bases-producao") == "nada baixado"
    mpo.importar_cadastro(janela.api._banco, mpo.ler_cadastro(csv_exemplo()), "anp:teste")
    p.evaluate("atualizarBasesAcervo()")
    janela.esperar("document.getElementById('bases-aviso-cadastro').hidden")
    assert p.text_content("#bases-cadastro").startswith("de ")
    ir(p, "dados", "cadastro")
    assert p.is_visible("#bases-cadastro") and "ativa" in p.get_attribute(".sub-nav [data-sub='cadastro']", "class")
    assert not janela.erros_js, janela.erros_js


def test_cadastro_de_outro_projeto_vale_ao_abrir(janela, tmp_path):
    """1.8: o cadastro da ANP importado em outro projeto do computador vem pronto ao abrir este (acervo comum)."""
    from motor import pocos as mpo
    from motor import publico_comum as mpc
    from motor.banco import Banco
    from ponte import base
    from test_pocos import csv_exemplo
    outro = tmp_path / "outro"
    outro.mkdir()
    b = Banco(str(outro / "projeto.sqlite"))
    mpo.importar_cadastro(b, mpo.ler_cadastro(csv_exemplo()), "anp:teste")
    assert mpc.publicar_cadastro(b, base.pasta_acervo_comum())
    p = janela.page
    abrir_projeto(janela)
    janela.esperar("historicoStatus.some((m) => m.texto.includes('Do acervo comum do computador'))")
    assert any("cadastro da ANP (4 poços" in m["texto"] for m in p.evaluate("historicoStatus"))
    p.click("#aba-mapa")
    p.evaluate("abrirFicha('7-GMR-13-RN')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('Cadastro ANP')")
    assert not janela.erros_js, janela.erros_js


def test_avaliacao_de_formacao_no_intervalo(janela, tmp_path):
    from test_avaliacao import las_reservatorio
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-TST-1-RN" / "Perfil Convencional"
    pasta.mkdir(parents=True)
    las_reservatorio(pasta / "tst.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 1")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('#pf-trilhas canvas:not(#pf-nav)').length >= 3", 30)
    janela.esperar("document.querySelectorAll('.av-curva').length === 8")
    assert "Nenhum intervalo-alvo" in p.text_content("#av-intervalos")
    # sem intervalo, o cálculo é recusado com explicação
    p.click("#av-calcular")
    janela.esperar("document.getElementById('status').textContent.includes('intervalo-alvo')")
    # marca o intervalo pelo formulário (o arraste já é testado em outro teste)
    p.fill("#pf-int-nome", "Açu")
    p.fill("#pf-int-topo", "1005")
    p.fill("#pf-int-base", "1035")
    p.click("#pf-form-int button")
    janela.esperar("document.querySelectorAll('.av-int').length === 1")
    p.fill("#av-gr_limpo", "30")
    p.fill("#av-gr_argila", "120")
    p.fill("#av-rw", "0,05")
    p.click("#av-calcular")
    janela.esperar("document.querySelector('#av-resultado table') !== null", 30)
    linha = p.text_content("#av-resultado tbody tr")
    assert "Açu" in linha and "10" in p.text_content("#av-resultado td.destaque")
    # trilhas calculadas aparecem no gráfico
    janela.esperar("document.getElementById('pf-trilhas').textContent.includes('Net pay')")
    assert "SW" in p.text_content("#pf-trilhas")
    registros = list((tmp_path / "ambiente_teste" / "execucoes").glob("avaliacao_*.json"))
    assert len(registros) == 1
    p.click("#av-csv")
    janela.esperar("document.getElementById('status').textContent.includes('Avaliação exportada')")
    assert not p.is_hidden("#av-historico")
    assert not janela.erros_js, janela.erros_js


def test_origem_do_numero_no_cartao_e_memorial_de_calculo(janela, tmp_path, monkeypatch):
    """2.0: passar o mouse mostra de onde vem o número; Enter ou o botão abre a conta; Esc fecha um de cada vez."""
    import ponte.memorial as pm
    from interface_util import foto
    from test_avaliacao import las_reservatorio
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-TST-1-RN" / "Perfil Convencional"
    pasta.mkdir(parents=True)
    las_reservatorio(pasta / "tst.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 1")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('.av-curva').length === 8", 30)
    p.fill("#pf-int-nome", "Açu")
    p.fill("#pf-int-topo", "1005")
    p.fill("#pf-int-base", "1035")
    p.click("#pf-form-int button")
    janela.esperar("document.querySelectorAll('.av-int').length === 1")
    p.fill("#av-gr_limpo", "30")
    p.fill("#av-gr_argila", "120")
    # no formulário, a categoria segue o que está no campo
    p.locator("[data-procedencia='av.gr_limpo']").hover()
    janela.esperar("(document.getElementById('dica-origem') || {textContent: ''}).textContent.includes('Informado')")
    p.mouse.move(2, 2)
    janela.esperar("!document.getElementById('dica-origem') || document.getElementById('dica-origem').hidden")
    p.fill("#av-rw", "0,05")
    p.click("#av-calcular")
    janela.esperar("document.querySelector('#av-resultado table') !== null", 30)
    # a célula responde pela coluna, com o valor e a unidade
    p.locator("#av-resultado tbody td.destaque").first.hover()
    janela.esperar("document.getElementById('dica-origem') && !document.getElementById('dica-origem').hidden")
    cartao = p.text_content("#dica-origem")
    for t in ("Net pay", "10", "Calculado", "De onde vem", "Como foi obtido", "Onde é usado"):
        assert t in cartao, (t, cartao)
    foto(janela, "origem_1_cartao")
    caixa = p.locator("#dica-origem").bounding_box()
    assert caixa["x"] >= 0 and caixa["y"] >= 0 and caixa["x"] + caixa["width"] <= 1400 and caixa["y"] + caixa["height"] <= 900
    p.keyboard.press("Escape")
    janela.esperar("document.getElementById('dica-origem').hidden")
    # pelo teclado: foco mostra o cartão, Enter abre o memorial, Esc fecha
    p.locator("#av-resultado [data-procedencia='av.net_pay']").focus()
    janela.esperar("!document.getElementById('dica-origem').hidden")
    p.keyboard.press("Enter")
    janela.esperar("document.getElementById('memorial') !== null")
    texto = p.text_content("#memorial")
    for t in ("20 × 0,5", "10,00 m", "7-TST-1-RN", "Dados de entrada", "Sw = (a·Rw / (φ^m · Rt))^(1/n)"):
        assert t in texto, t
    foto(janela, "origem_2_memorial")
    abertos = []
    monkeypatch.setattr(pm, "_abrir_no_sistema", lambda c, **k: abertos.append(c))
    p.click("#mm-salvar")
    janela.esperar("document.querySelector('#memorial .mm-pe').textContent.includes('exportacoes/memoriais/')")
    assert len(abertos) == 1
    p.keyboard.press("Escape")
    janela.esperar("document.getElementById('memorial') === null")
    p.evaluate("document.documentElement.dataset.tema = 'escuro'")
    p.locator("#av-resultado .mm-abrir").click()
    janela.esperar("document.getElementById('memorial') !== null")
    foto(janela, "origem_3_memorial_escuro")
    p.click("#mm-fechar")
    p.locator("#av-resultado [data-procedencia='av.sw']").hover()
    janela.esperar("!document.getElementById('dica-origem').hidden")
    foto(janela, "origem_4_cartao_escuro")
    assert not janela.erros_js, janela.erros_js


def test_rw_pelo_grafico_de_pickett(janela, tmp_path):
    """2.0: o gráfico sugere o Rw, o clique move a reta e o valor vai para o formulário."""
    from test_avaliacao import las_pickett
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-TST-1-RN" / "Perfil Convencional"
    pasta.mkdir(parents=True)
    las_pickett(pasta / "pk.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 1")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('.av-curva').length === 8", 30)
    p.click("#av-rw-ajuda")
    assert "Nenhum intervalo-alvo marcado" in p.text_content("#pk-saida") and p.is_disabled("#pk-usar")
    p.fill("#pk-topo", "1055")
    p.fill("#pk-base", "1090")
    p.click(".pk-trecho button")
    janela.esperar("document.querySelectorAll('.pk-limpo').length > 50")
    assert p.input_value("#pk-rw") == "0,12"
    assert "Sw 1" in p.text_content(".pk-svg")
    p.click(".pk-svg", position={"x": 400, "y": 150})
    assert p.input_value("#pk-rw") != "0,12"
    p.click(".pk-rw-linha .link")
    assert p.input_value("#pk-rw") == "0,12"
    p.click("#pk-usar")
    assert p.input_value("#av-rw") == "0,12" and p.evaluate("lerParametros().rw_origem") == "pickett"
    p.click("#av-padrao")
    assert p.evaluate("lerParametros().rw_origem") == "padrao"
    assert not janela.erros_js, janela.erros_js


def test_avaliar_varios_pocos(janela, tmp_path):
    """2.0: lê os perfis que faltam, escolhe a formação, calcula a tabela e exporta."""
    from test_avaliacao import las_reservatorio
    p = janela.page
    abrir_projeto(janela)
    raiz = tmp_path / "ambiente_teste" / "bruto" / "Potiguar"
    for poco in ("7-TST-1-RN", "7-TST-2-RN"):
        (raiz / poco / "Perfil Convencional").mkdir(parents=True)
        las_reservatorio(raiz / poco / "Perfil Convencional" / f"{poco}.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    for a in janela.api._banco.arquivos():
        r = janela.api.salvar_intervalo(a["rel"], {"tipo": "intervalo_alvo", "nome": "Açu", "prof_topo": 1005, "prof_base": 1035})
        assert r["ok"], r
    p.click("#aba-perfis")
    p.click("#pf-lote")
    janela.esperar("document.getElementById('dlg-corpo').textContent.includes('2 arquivo(s) de perfil ainda não lido(s)')")
    p.click("#lt-ler")
    janela.esperar("document.querySelectorAll('.lt-forms input').length === 1", 30)
    p.check(".lt-forms input")
    janela.esperar("document.querySelectorAll('#lt-pocos tr[data-poco]').length === 2")
    p.fill("tr[data-poco='7-TST-2-RN'] .lt-rw", "0,06")
    p.click("#lt-calcular")
    janela.esperar("document.querySelector('.lt-media') !== null", 30)
    corpo = p.text_content("#dlg-corpo")
    assert "Rw de partida" in corpo and "em: 7-TST-1-RN." in corpo and "média de 2 poços" in corpo
    p.click("#dlg-pe .btn:not(.secundario)")
    janela.esperar("document.getElementById('status').textContent.includes('Tabela exportada')")
    assert len(list((tmp_path / "ambiente_teste" / "exportacoes").glob("lote_*.csv"))) == 1
    p.click("#dlg-pe .secundario")                                                        # volta: a tabela ficou guardada
    janela.esperar("document.getElementById('dlg-corpo').textContent.includes('Tabelas anteriores')")
    janela.esperar("document.querySelector(\"tr[data-poco='7-TST-2-RN'] .lt-rw\") !== null")
    assert p.input_value("tr[data-poco='7-TST-2-RN'] .lt-rw") == "0,06"
    assert not janela.erros_js, janela.erros_js


def test_agp_na_ficha_e_na_avaliacao(janela, monkeypatch, tmp_path):
    from test_avaliacao import las_reservatorio
    from test_levantamento import SUL_DLIS, ClienteFalso
    from test_pocos import csv_exemplo
    from motor import reate
    with open(os.path.join(os.path.dirname(__file__), "dados", "agp_sintetico.txt"), "rb") as f:
        agp = f.read().replace(b"7TST 0001  RN", b"1AURI0012  RN")
    # testemunho, amostra a cabo sem unidade de salinidade e uma seção que o SIAPP não lê
    agp += (b"\n TESTEMUNHOS -\n  CONVENCIONAL (BROCA DIAMANTE )   001       975.0 ( -925.0)    993.0 ( -943.0)      5.94    1\n"
            b" PERFIS: DADOS DE TESTES (AMOSTRAGEM E ANALISE)\n TIPO DE PERFIL:   RFT\n"
            b" PROF. DO TESTE:          726.0       FLUIDO RECUPERADO:     FILTRADO     TEMPO:\n SALINIDADE FASE AQUOSA:       80\n"
            b" FALHAS -\n")
    falso = ClienteFalso({
        "/POCO/Categoria-1/1-AURI-12-RN/Perfil Convencional/1AURI.dlis": SUL_DLIS,
        "/POCO/Categoria-1/1-AURI-12-RN/AGP/1AURI0012RN_agp.txt": agp,
    })
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia", classmethod(lambda cls, bacia, **kw: falso))
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    p.click("#aba-mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('poço')")
    conectar(janela)
    ir(p, "dados", "levantamento")
    assert p.is_checked("#lv-agp")
    p.click("#lv-iniciar")
    janela.esperar("document.getElementById('lv-resumo').textContent.includes('com topos de formação')", 30)
    assert "AGP(s) lidos" in janela.status()
    p.evaluate("abrirFicha('1-AURI-12-RN')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('AGP: dados gerais')")
    corpo = p.text_content("#fi-corpo")
    assert "Formação Açu" in corpo and "Rmf 0,162 a 74,8 °F" in corpo and "salinidade 20.000 ppm" in corpo
    assert "1 testemunho(s): 975–993 m" in corpo and "Topo medido (m)" in corpo
    assert "Amostra a cabo a 726 m: filtrado salinidade 80 (o AGP não diz a unidade)" in corpo
    assert "o SIAPP ainda não lê: falhas" in corpo
    # Leitor de AGP: abre no poço, mostra a origem do valor e a linha do arquivo
    p.evaluate("[...document.querySelectorAll('#fi-corpo button')].find((b) => b.textContent === 'Ver no Leitor de AGP').click()")
    janela.esperar("document.querySelectorAll('#ag-centro tbody tr').length > 0")
    assert "AGP do 1-AURI-12-RN" in p.text_content("#ag-centro") and not p.is_visible("#form-busca")
    p.click("#ag-centro .ag-escolher:has-text('Formação Açu')")
    det = p.text_content("#ag-detalhe")
    assert "topo a 300 m" in det and "Onde é usado" in det and "312010" in det
    assert p.text_content("#ag-centro tr.ativa .selo-origem") == "Interpretado"
    p.click("#ag-secoes .ag-secao:has-text('Testes e amostras')")
    assert "20.000 ppm" in p.text_content("#ag-centro") and "80 (sem unidade)" in p.text_content("#ag-centro")
    assert "Falhas" in p.text_content("#ag-fora")
    p.fill("#ag-filtro", "zzz")
    janela.esperar("document.getElementById('ag-resumo').textContent.includes('Nenhum poço com AGP bate')")
    p.click("#docs-modo-docs")
    assert p.is_visible("#form-busca") and not p.is_visible("#ag-centro")
    # perfil do mesmo poço: as unidades do AGP viram intervalos candidatos na avaliação
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-AURI-12-RN" / "Perfil Convencional"
    pasta.mkdir(parents=True)
    las_reservatorio(pasta / "auri.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length >= 1")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('.av-int').length >= 3", 30)
    assert "Formação Açu · 300–700 m" in p.text_content("#av-intervalos")
    assert "Rmf 0,162" in p.text_content("#av-lama") and "20.000 ppm de NaCl em TFS 03" in p.text_content("#av-lama")
    # litologia das amostras de calha vira uma trilha estreita no gráfico
    janela.esperar("document.querySelectorAll('.pf-trilha-lito canvas').length == 1")
    assert "Litol. (AGP)" in p.text_content(".pf-trilha-lito")
    # legenda da litologia (0.36): só as classes que aparecem no trecho visível
    p.evaluate("pf.litoAgp = [{topo: 1000, base: 1020, rocha: 'ARENITO FINO'}, {topo: 1020, base: 1030, rocha: 'FOLHELHO'},"
               " {topo: 1030, base: 1040, rocha: 'MARGA'}, {topo: 5000, base: 5100, rocha: 'HALITA'}]; desenharTrilhas()")
    janela.esperar("!document.getElementById('pf-lito-legenda').hidden")
    leg = p.text_content("#pf-lito-legenda")
    assert "Litologia (AGP)" in leg and "Arenito" in leg and "Folhelho" in leg and "Evaporito" not in leg
    assert p.locator("#pf-lito-legenda span").count() == 2          # folhelho e marga na mesma classe
    assert not janela.erros_js, janela.erros_js


def test_aba_secao(janela):
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    poco(b, "1-OES-1-RN", -5.30, -36.80, 50.0, [("F", "JANDAI", 10, 300), ("F", "ACU", 300, 700)], prof_final=750)
    poco(b, "1-MEI-1-RN", -5.30, -36.75, 40.0, [("F", "JANDAI", 8, 320), ("F", "ACU", 320, 760)], prof_final=800)
    poco(b, "1-LES-1-RN", -5.30, -36.70, 30.0, [("F", "JANDAI", 5, 330), ("F", "ACU", 330, 900)], prof_final=950)
    ir(p, "interp", "secao")
    janela.esperar("document.getElementById('sec-disponiveis').textContent.includes('3 poço')")
    # pelas pontas da linha (seção recolhida na lateral)
    abrir_avancado(p, "sec-av-linha")
    p.fill("#sec-a", "1-OES-1-RN")
    p.fill("#sec-b", "1-LES-1-RN")
    p.click("#sec-corredor")
    janela.esperar("document.querySelectorAll('#sec-lista li').length === 3")
    assert "3 poço(s)" in p.text_content("#sec-corredor-res")
    # nivelado no topo do Açu
    abrir_avancado(p, "sec-av-desenho")
    p.select_option("#sec-eixo", "nivelado")
    janela.esperar("document.querySelectorAll('#sec-datum option').length >= 2")
    p.select_option("#sec-datum", "ACU")
    p.click("#sec-montar")
    janela.esperar("document.querySelector('#sec-figura svg') !== null", 30)
    assert "DATUM: topo da Formação Açu" in p.inner_html("#sec-figura")     # estilo clássico (padrão)
    assert "SEÇÃO ESTRATIGRÁFICA A–A′" in p.inner_html("#sec-figura")
    p.select_option("#sec-estilo", "moderno")
    p.click("#sec-montar")
    janela.esperar("document.getElementById('sec-figura').innerHTML.includes('Distância ao topo — Formação Açu')", 30)
    assert p.locator("#sec-tabela tr").count() == 7
    p.click("#sec-painel [data-formato=csv]")
    janela.esperar("document.getElementById('sec-exportado').textContent.includes('.csv')")
    janela.esperar("document.querySelectorAll('#sec-historico .sec-hist-nome').length === 2")
    # tirar um poço e reabrir a anterior pelo histórico
    p.click("#sec-lista li:nth-child(2) .sec-mini >> nth=2")
    assert p.locator("#sec-lista li").count() == 2
    p.click("#sec-historico .sec-hist-nome >> nth=1")       # a mais antiga: estilo clássico
    janela.esperar("document.querySelectorAll('#sec-lista li').length === 3")
    assert p.input_value("#sec-estilo") == "classico"
    assert not janela.erros_js, janela.erros_js


def test_secao_escolher_no_mapa_cortes_unidade_e_minhas_secoes(janela):
    """1.8: colar vários poços, minimapa (clicar põe e tira), unidade-alvo, cortes alinhados, nomear e apagar."""
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    poco(b, "1-OES-1-RN", -5.30, -36.80, 50.0, [("F", "JANDAI", 10, 300), ("F", "ACU", 300, 700)], prof_final=750)
    poco(b, "1-MEI-1-RN", -5.30, -36.75, 40.0, [("F", "JANDAI", 8, 320), ("F", "ACU", 320, 760)], prof_final=800)
    poco(b, "1-LES-1-RN", -5.30, -36.70, 30.0, [("F", "JANDAI", 5, 330), ("F", "ACU", 330, 900)], prof_final=950)
    poco(b, "1-LON-1-RN", -5.40, -36.75, 30.0, [("F", "ACU", 300, 600)], prof_final=700)
    ir(p, "interp", "secao")
    janela.esperar("secMapa.camadaTopos && secMapa.camadaTopos.getLayers().length === 4")
    assert p.is_visible("#sec-mapa .bussola") and p.is_visible("#sec-ordem") and p.is_visible("#sec-titulo")
    # colar uma lista: os que existem entram; o que falta é avisado
    p.fill("#sec-poco", "1-oes-1-rn, 1-LON-1-RN; 9-NADA-1-XX")
    p.click("#sec-form-poco button[type=submit]")
    janela.esperar("document.querySelectorAll('#sec-lista li').length === 2")
    assert "9-NADA-1-XX" in janela.status()
    janela.esperar("secMapa.camadaEscolhidos.getLayers().length === 2")
    assert p.get_attribute("#sec-nome", "placeholder") == "Seção de 1-OES-1-RN a 1-LON-1-RN"
    # clicar no poço do mapa tira da seção; de novo, põe
    p.evaluate("secMapa.camadaTopos.getLayers().find(m => m.pocoId === '1-LON-1-RN').fire('click', {}, true)")
    janela.esperar("document.querySelectorAll('#sec-lista li').length === 1")
    p.evaluate("secMapa.camadaTopos.getLayers().find(m => m.pocoId === '1-LON-1-RN').fire('click', {}, true)")
    janela.esperar("document.querySelectorAll('#sec-lista li').length === 2")
    # unidade-alvo: JANDAI não está no 1-LON
    p.select_option("#sec-alvo", "JANDAI")
    janela.esperar("document.getElementById('sec-alvo-res').textContent.includes('3 de 4')")
    assert "não atinge JANDAI" in p.text_content("#sec-lista")
    # cortes oeste–leste: um corte com os três poços, que vai para a seção na ordem
    p.click("#sec-sugerir")
    janela.esperar("document.querySelectorAll('#sec-cortes li').length === 1")
    p.click("#sec-cortes button")
    janela.esperar("document.querySelectorAll('#sec-lista li').length === 3")
    assert [x.strip() for x in p.locator("#sec-lista .sec-nome").all_text_contents()] == \
        ["1-OES-1-RN", "1-MEI-1-RN", "1-LES-1-RN"]
    assert p.input_value("#sec-ordem") == "linha"
    # montar com nome, renomear e apagar
    p.fill("#sec-nome", "Rifte O–L")
    p.click("#sec-montar")
    janela.esperar("document.querySelector('#sec-figura svg') !== null", 30)
    janela.esperar("document.getElementById('sec-historico').textContent.includes('Rifte O–L')")
    p.click("#sec-historico .sec-hist-acoes button >> text=renomear")
    p.fill("#sec-ren-nome", "Corte 1")
    p.click("#dlg-pe .btn:not(.secundario)")
    janela.esperar("document.getElementById('sec-historico').textContent.includes('Corte 1')")
    p.click("#sec-historico .sec-hist-acoes button >> text=apagar")
    p.click("#dlg-pe .btn.perigo")
    janela.esperar("document.getElementById('sec-historico').textContent.includes('Nenhuma ainda')")
    assert p.is_hidden("#sec-painel")
    assert not janela.erros_js, janela.erros_js


def test_bussola_no_mapa_de_pocos(janela):
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    ir(p, "mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('poço')")
    assert p.is_visible("#mapa .bussola")
    assert not janela.erros_js, janela.erros_js


def test_secao_com_gr_do_perfil_lido(janela, tmp_path):
    """A seção pega o GR de um perfil já lido do poço e o põe em cota (mesa − prof)."""
    from test_avaliacao import las_reservatorio
    from test_secao import poco
    abrir_projeto(janela)
    api = janela.api
    poco(api._banco, "1-OES-1-RN", -5.30, -36.80, 50.0, [("F", "ACU", 900, 1015), ("F", "ALAGAM", 1015, 1040)],
         prof_final=1040)
    poco(api._banco, "1-LES-1-RN", -5.30, -36.70, 30.0, [("F", "ACU", 880, 1000), ("F", "ALAGAM", 1000, 1050)],
         prof_final=1050)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-OES-1-RN" / "Perfil Convencional"
    pasta.mkdir(parents=True)
    las_reservatorio(pasta / "oes.las")
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    rel = "bruto/Potiguar/1-OES-1-RN/Perfil Convencional/oes.las"
    assert api.inventariar_perfil(rel)["ok"]
    r = api.secao_montar(["1-OES-1-RN", "1-LES-1-RN"], {"ordem": "lista"})
    assert r["ok"], r
    oes, les = r["pocos"]
    assert oes["gr"] == "GR" and les["gr"] is None
    assert "<polyline" in r["svg"] and "GR 0–150" in r["svg"]
    e = api.secao_exportar(r["id"], "pdf")
    assert e["ok"] and os.path.isfile(tmp_path / "ambiente_teste" / e["arquivo"])
    assert not api.secao_exportar("../x", "svg")["ok"]


def test_esquemas_de_ferramentas_na_ficha_e_na_aba_perfis(janela, monkeypatch, tmp_path):
    from test_avaliacao import las_reservatorio
    from test_ferramentas import esquema_pdf
    from test_levantamento import LAS, ClienteFalso
    from test_pocos import csv_exemplo
    from motor import documentos as md
    from motor import reate
    pdf = open(esquema_pdf(tmp_path / "e.pdf", carimbo=["DATA: 10/05/2008", "POCO: 1-AURI-12-RN"]), "rb").read()
    base = "/POCO/Categoria-1/1-AURI-12-RN/"
    falso = ClienteFalso({
        base + "Perfil Convencional/1-auri-12-rn_raw.las": LAS,
        base + "Esquema de Ferramentas/1-auri-12-rn_raw_toolstring.pdf": pdf,
    })
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia", classmethod(lambda cls, bacia, **kw: falso))
    # sem internet no teste: o modelo de OCR não é baixado (o PDF sintético tem texto)
    monkeypatch.setattr("ponte.ferramentas.PASTA_TESSDATA", str(tmp_path / "tessdata"))

    def sem_rede(*a, **k):
        raise md.ErroDocumento("sem rede")
    monkeypatch.setattr("ponte.ferramentas.md.baixar_idioma", sem_rede)
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    p.click("#aba-mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('poço')")
    conectar(janela)
    ir(p, "dados", "levantamento")
    assert not p.is_checked("#lv-esquemas")
    p.click("#lv-iniciar")
    janela.esperar("document.getElementById('lv-resumo').textContent.includes('Esquemas de ferramentas')", 30)
    p.click("#aba-mapa")
    p.evaluate("abrirFicha('1-AURI-12-RN')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('1 esquema')")
    abrir_partes(p)
    # antes de ler: o tipo da corrida pelo nome, e o perfil já rotulado
    assert "Perfilagem convencional" in p.text_content(".esq-cartao")
    assert "Perfilagem convencional" in p.text_content(".acervo-lista")
    assert "1-auri-12-rn_raw.las" in p.text_content(".esq-perfis")
    p.click(".esq-ficha + .linha .btn-abrir")
    janela.esperar("document.querySelectorAll('.esq-chips .chip').length >= 5", 30)
    p.evaluate("lerEsquemasPoco(null, '1-AURI-12-RN')")     # já lido: nada a baixar, só o aviso
    janela.esperar("document.getElementById('status').textContent.includes('já foram lidos')")
    chips = p.text_content(".esq-chips")
    assert "HILTB" in chips and "DSLT" in chips and "HAIT" in chips and "LEH" not in chips
    cartao = p.text_content(".esq-cartao")
    assert "Schlumberger" in cartao and "10/05/2008" in cartao and "Abrir o PDF" in cartao
    assert (tmp_path / "ambiente_teste" / "esquemas" / "Potiguar" / "1-AURI-12-RN" /
            "1-auri-12-rn_raw_toolstring.pdf").is_file()
    # o perfil baixado com o mesmo nome mostra a corrida na aba Perfis
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-AURI-12-RN" / "Perfil Convencional"
    pasta.mkdir(parents=True)
    las_reservatorio(pasta / "1-auri-12-rn_raw.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 1")
    assert "Perfilagem convencional" in p.text_content("#lista-perfis")
    p.click("#lista-perfis button")
    janela.esperar("!document.getElementById('pf-corrida').hidden", 30)
    texto = p.text_content("#pf-corrida")
    assert "Perfilagem convencional" in texto and "HILTB" in texto
    assert not janela.erros_js, janela.erros_js


def test_aba_bloco_3d(janela, tmp_path):
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for pid, la, lo in [("1-AA-1-RN", -5.00, -37.00), ("1-AA-2-RN", -5.00, -36.96), ("1-AA-3-RN", -5.04, -37.00),
                        ("1-AA-4-RN", -5.04, -36.96), ("1-AA-5-RN", -5.02, -36.98)]:
        leste = (lo + 37.00) * 111.0
        poco(b, pid, la, lo, 50.0, [("F", "JANDAI", 20, 300 + 10 * leste), ("F", "ACU", 300 + 10 * leste, 700)],
             prof_final=900)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    assert p.input_value("#bl-campo") == "CAMPO TESTE"
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    p.fill("#bl-titulo", "Campo teste")
    p.click("#bl-montar")
    janela.esperar("!document.getElementById('bl-painel').hidden", 30)
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 30)
    est = p.evaluate("window.BlocoVisor.estado()")
    assert est["pocos"] == 5 and est["rotulos"] >= 5
    assert "contorno dos poços 19,7 km²" in p.text_content("#bl-resumo")
    assert "Formação Açu" in p.text_content("#bl-unidades")
    # controles: exagero, desligar uma unidade, vista de cima
    p.fill("#bl-exagero", "30")
    p.dispatch_event("#bl-exagero", "input")
    assert p.evaluate("window.BlocoVisor.estado().exagero") == 30
    p.click("#bl-unidades input[data-chave='ACU']")
    p.click("[data-vista3d='cima']")
    aba_bloco(p, "exportar")
    p.click("#bl-png")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('.png')", 30)
    pngs = list((tmp_path / "ambiente_teste" / "exportacoes" / "blocos").glob("bloco_*.png"))
    assert len(pngs) == 1 and pngs[0].read_bytes()[:4] == b"\x89PNG" and pngs[0].stat().st_size > 20000
    aba_bloco(p, "exportar")
    p.click("#bl-csv")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('_superficies.csv')")
    # reabrir do histórico
    janela.esperar("document.querySelectorAll('#bl-historico button').length === 1")
    aba_bloco(p, "montar")
    p.click("#bl-limpar")
    p.click("#bl-historico button")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    assert "reaberto" in janela.status()
    assert not janela.erros_js, janela.erros_js


def _pocos_para_checar(b):
    """25 poços coerentes; um escreve BARREIRA e outro tem o Açu 400 m mais fundo."""
    from test_secao import poco
    for i in range(5):
        for j in range(5):
            t = 300 + 20 * j + (400 if (i, j) == (1, 1) else 0)
            poco(b, f"1-CK-{i + 1}{j + 1}-RN", -5.00 - 0.01 * i, -37.00 + 0.01 * j, 50.0,
                 [("F", "BARREIRA" if (i, j) == (2, 3) else "BARREIRAS", 5, 60), ("F", "JANDAI", 60, t), ("F", "ACU", t, 900)],
                 prof_final=950)


def test_checagem_antes_de_montar(janela):
    from motor import ficha_bacia as mfb
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    _pocos_para_checar(b)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('25 poço')")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '25'")
    p.click("#bl-montar")
    # em vez de montar, mostra o que precisa de decisão
    janela.esperar("!document.getElementById('bl-checagem').hidden", 30)
    assert p.locator("#bl-checagem .ck-selo").count() == 2 and p.is_hidden("#bl-painel") and p.is_hidden("#bl-vazio")
    assert "2 sem resposta" in p.text_content("#ck-montar")
    assert p.locator("#bl-checagem .ck-moldura").count() == 1
    # juntar o nome: fica na ficha da bacia, com desfazer
    p.click("#bl-checagem [data-acao='juntar']")
    janela.esperar("document.querySelectorAll('#bl-checagem .ck-feito').length === 1")
    assert mfb.ler(b, "Potiguar")["juntar"]["BARREIRA"]["em"] == "BARREIRAS"
    p.click("#bl-checagem .ck-feito button")
    janela.esperar("document.querySelectorAll('#bl-checagem .ck-feito').length === 0")
    assert mfb.ler(b, "Potiguar")["juntar"] == {}
    p.click("#bl-checagem [data-acao='juntar']")
    janela.esperar("document.querySelectorAll('#bl-checagem .ck-feito').length === 1")
    # tirar o poço fora do padrão vale só para este bloco
    assert "1-CK-22-RN" in p.text_content("#bl-checagem .ck-item.aberto")
    p.click("#bl-checagem [data-acao='tirar']")
    janela.esperar("document.getElementById('ck-montar').textContent.includes('Montar com 24 poços')")
    p.click("#ck-montar")
    janela.esperar("!document.getElementById('bl-painel').hidden", 30)
    assert p.is_hidden("#bl-checagem")
    avisos = p.text_content("#bl-avisos")
    assert "Fora do bloco por sua escolha na checagem: 1-CK-22-RN" in avisos and "Pela sua ficha da bacia" in avisos
    assert p.text_content("#bl-n") == "25"
    # poços lado a lado: a figura da checagem, agora no bloco montado
    aba_bloco(p, "camadas", "pocos")
    assert p.is_hidden("#bl-visor") and p.is_visible("#bl-unidades") and p.is_visible("#bl-pl-figura svg")
    assert p.locator("#bl-pl-lista button").count() == 6 and p.locator("#bl-pl-mapa circle").count() == 24
    fora = [c for c in p.eval_on_selector_all("#bl-pl-mais option", "os => os.map(o => o.value)") if c]
    assert len(fora) == 18 and "1-CK-22-RN" not in fora
    p.select_option("#bl-pl-mais", fora[0])
    p.locator(f"#bl-pl-mapa circle[data-poco='{fora[1]}']").click()
    assert p.locator("#bl-pl-lista button").count() == 8 and p.is_disabled("#bl-pl-mais")
    p.locator(f"#bl-pl-mapa circle[data-poco='{fora[2]}']").click()                    # o 9º não entra
    assert p.locator("#bl-pl-lista button").count() == 8 and "Cabem até 8" in janela.status()
    p.locator("#bl-pl-figura rect[data-chave='ACU']").first.click()
    assert p.get_attribute("[data-camada='ACU']", "aria-pressed") == "true" and p.locator("#bl-pl-figura .ck-ligacao.alvo").count() == 7
    p.locator("#bl-pl-lista button").first.click()
    assert p.locator("#bl-pl-lista button").count() == 7
    aba_bloco(p, "bloco")
    assert p.is_visible("#bl-visor") and p.is_hidden("#bl-pl")
    aba_bloco(p, "montar")
    # montar de novo não pergunta outra vez
    p.click("#bl-montar")
    janela.esperar("document.getElementById('status').textContent.includes('Bloco com 24')", 30)
    aba_bloco(p, "montar")
    p.click("#bl-checar")
    janela.esperar("!document.getElementById('bl-checagem').hidden", 30)
    p.click("#bl-checagem .ck-pe .btn.secundario")
    assert p.is_visible("#bl-escolhidos") and p.is_hidden("#bl-checagem")
    assert not janela.erros_js, janela.erros_js


def test_falhas_no_modelo_3d(janela, tmp_path):
    from motor import marcacoes as mmk
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for i in range(1, 7):
        for j in range(1, 7):
            d = 0 if j < 4 else 150
            poco(b, f"1-FB-{i}{j}-RN", -5.30 + 0.01 * i, -36.80 + 0.01 * j, 50.0,
                 [("F", "JANDAI", 10 + d, 300 + d), ("F", "ACU", 300 + d, 600 + d)], prof_final=900)
    mmk.salvar(janela.api._projeto.pasta, {"nome": "Falha <b>do meio</b>", "tipo": "Falha", "restrito": True, "geometry": {
        "type": "LineString", "coordinates": [[-36.765, -5.32], [-36.765, -5.20]]}})
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('36 poço')")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '36'")
    abrir_avancado(p, "bl-passo-falhas")
    janela.esperar("document.querySelectorAll('#bl-falhas [data-falha]').length === 1")
    assert not p.is_checked("#bl-falhas [data-falha]") and "Falha <b>do meio</b>" in p.text_content("#bl-falhas")
    p.click("#bl-falhas [data-falha]")
    assert p.is_disabled("#bl-falhas select") and "1 escolhida" in p.text_content("#bl-resumo-falhas")
    p.click("#bl-montar")
    janela.esperar("!document.getElementById('bl-painel').hidden || !document.getElementById('bl-checagem').hidden", 30)
    if p.is_visible("#bl-checagem"):
        p.click("#ck-montar")
        janela.esperar("!document.getElementById('bl-painel').hidden", 30)
    texto = p.text_content("#bl-rejeitos")
    assert "estimado" in texto and "oeste" in texto and p.is_visible("#bl-falhas-ctl")
    # exportar pede confirmação por causa do dado restrito
    aba_bloco(p, "exportar")
    p.click("#bl-csv")
    assert "dado restrito" in p.text_content("#dialogo")
    p.click("#dlg-pe .btn:not(.secundario)")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('.csv')", 30)
    # informado por você, e o bloco reaberto volta com a mesma escolha
    aba_bloco(p, "montar")
    p.fill("#bl-falhas .fa-rejeito input", "80")
    p.select_option("#bl-falhas .fa-rejeito select", label="lado leste mais alto")
    p.click("#bl-montar")
    janela.esperar("document.getElementById('bl-rejeitos').textContent.includes('informado por você')", 30)
    janela.esperar("document.querySelectorAll('#bl-historico button').length === 2")
    p.evaluate("fa.escolhas = {}")
    p.evaluate("document.querySelector('#bl-historico button').click()")
    janela.esperar("document.getElementById('status').textContent.includes('reaberto')", 30)
    assert p.evaluate("Object.values(fa.escolhas)[0]") == {"rejeito_m": "80", "alto": 1}
    assert not janela.erros_js, janela.erros_js


def test_falhas_publicas_na_modelagem_e_gravimetria_no_mapa(janela, monkeypatch):
    import requests
    from test_falhas_publicas import Sessao, _colecao, _linha
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for i in range(1, 5):
        for j in range(1, 5):
            poco(b, f"1-FP-{i}{j}-RN", -5.30 + 0.01 * i, -36.80 + 0.01 * j, 50.0, [("F", "ACU", 300, 600)], prof_final=900)
    falsa = Sessao(_colecao(_linha([[-36.775, -5.32], [-36.775, -5.20]], classif="falha <b>normal</b>")))
    monkeypatch.setattr(requests, "Session", lambda: falsa)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('16 poço')")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '16'")
    abrir_avancado(p, "bl-passo-falhas")
    janela.esperar("!!document.querySelector('#fa-publicas [data-baixar=ibge_falhas]')")
    p.click("#fa-publicas [data-baixar='ibge_falhas']")
    janela.esperar("document.querySelectorAll('#bl-falhas [data-falha]').length === 1", 30)
    texto = p.text_content("#bl-falhas")
    assert "Falha <b>normal</b>" in texto and "1 mm no mapa de origem = 250 m" in texto and "8 a oeste" in texto
    assert not p.is_checked("#bl-falhas [data-falha]") and p.locator("#bl-mapa-pocos .pl-ponto.dentro").count() == 16
    assert "camadas passam lisas" in p.text_content("#bm-corte") and "Clique numa linha" in p.text_content("#bl-escolhidos-dica")
    p.locator("#bl-mapa-pocos .fa-linha").dispatch_event("click")
    assert p.is_checked("#bl-falhas [data-falha]") and "1 escolhida" in p.text_content("#bl-resumo-falhas")
    assert p.locator("#bl-mapa-pocos .fa-linha.dentro").count() == 1 and "estima pelos topos" in p.text_content("#bm-corte")
    p.fill("#bl-falhas .fa-rejeito input", "70")
    assert "70 m, com o lado oeste mais alto" in p.text_content("#bm-corte")
    # tirar poços de um lado muda a conta e avisa quando faltam para estimar
    p.evaluate("mudarPocosMontar(bl.pocos.filter((x) => !/-[1-4]3-|-[1-3]4-/.test(x)))")
    janela.esperar("document.getElementById('bl-falhas').textContent.includes('Poucos para estimar')")
    p.click("#bm-desfazer")
    janela.esperar("document.getElementById('bl-falhas').textContent.includes('8 a oeste')")
    p.click("#fa-desenhar")
    janela.esperar("mk.forma === 'linha' && !document.getElementById('vista-mapa').hidden")
    p.evaluate("cancelarMarca()")
    # gravimetria: cinco faixas de cor no mapa e na legenda da imagem
    falsa.corpo = _colecao(*[{"type": "Feature", "properties": {"anom_bougu": -10.0 * i}, "geometry": {"type": "Point", "coordinates": [-36.8 + i / 100, -5.3]}}
                             for i in range(25)],
                           *[{"type": "Feature", "properties": {"anom_bougu": -1000.0 - i}, "geometry": {"type": "Point", "coordinates": [-55.0 + i / 100, -28.0]}}
                             for i in range(100)])
    p.evaluate("chamar(null, 'camadas_baixar', ['sgb_gravimetria']).then((r) => atualizarListasCamadas(r.camadas)).then(() => mostrarCamadaSig('sgb_gravimetria', true))")
    janela.esperar("document.querySelectorAll('.cm-faixas i').length === 5", 30)
    assert p.evaluate("new Set(sig.camadas.sgb_gravimetria.getLayers().map((l) => l.options.fillColor)).size") == 5
    assert p.evaluate("itensLegendaImagem(Object.assign(() => true, { caixa: mapa.getBounds() })).filter((x) => x.nome.includes('mGal')).length") == 5
    # as cores acompanham a área à vista; dá para voltar ao Brasil inteiro; com poucos pontos, vale o Brasil
    cores_rn = ("new Set(sig.camadas.sgb_gravimetria.getLayers().filter((l) => l.getLatLng().lat > -10)"
                ".map((l) => l.options.fillColor)).size")
    p.evaluate("mapa.setView([-5.3, -36.68], 10, { animate: false })")
    janela.esperar("sig.faixas.sgb_gravimetria.vista && sig.faixas.sgb_gravimetria.n === 25")
    assert p.evaluate(cores_rn) == 5 and "25 pontos à vista" in p.text_content(".cm-faixas")
    assert p.evaluate("fontesImagem({}, () => true).some((t) => t.includes('pelos pontos à vista'))")
    p.evaluate("(() => { const s = document.querySelector('.cm-escala select'); s.value = 'brasil'; s.onchange(); })()")
    assert p.evaluate(cores_rn) == 1 and "125 pontos no Brasil" in p.text_content(".cm-faixas")
    p.evaluate("(() => { const s = document.querySelector('.cm-escala select'); s.value = 'vista'; s.onchange(); })()")
    assert p.evaluate(cores_rn) == 5
    p.evaluate("mapa.setView([0, -60], 10, { animate: false })")
    assert "menos de 20 à vista" in p.text_content(".cm-faixas")
    p.evaluate("mostrarCamadaSig('sgb_gravimetria', false)")
    assert p.locator(".cm-faixas").count() == 0
    assert not janela.erros_js, janela.erros_js


def test_onde_ha_sismica_no_mapa(janela, monkeypatch):
    import requests
    from test_onde_ha_sismica import Sessao, _servidor
    p = janela.page
    abrir_projeto(janela)
    monkeypatch.setattr(requests, "Session", lambda: Sessao(_servidor()))
    ir(p, "mapa")
    p.evaluate("chamar(null, 'camadas_baixar', ['anp_sismica_2d']).then((r) => atualizarListasCamadas(r.camadas)).then(() => mostrarCamadaSig('anp_sismica_2d', true))")
    janela.esperar("!!sig.camadas.anp_sismica_2d", 30)
    # os dados confidenciais saem tracejados; ao clicar, o nome e a situação
    assert p.evaluate("sig.camadas.anp_sismica_2d.getLayers().map((l) => !!l.options.dashArray)") == [False, True]
    p.evaluate("sig.camadas.anp_sismica_2d.getLayers()[1].openPopup()")
    texto = p.text_content(".leaflet-popup-content")
    assert "LINHA_B" in texto and "Confidencial" in texto and "10/10/2020" in texto
    assert not janela.erros_js, janela.erros_js


def test_escolher_os_pocos_do_bloco_no_mapa(janela):
    from test_checagem import malha
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    ids = malha(b, n=5, muda={(1, 1): [("F", "JANDAI", 10, 620), ("F", "ACU", 620, 920), ("F", "ALAG", 920, 990)], (4, 4): [("F", "JANDAI", 10, 360)]})
    poco(b, "1-SEM-1-RN", -5.285, -36.785, 50.0, [], 700)
    poco(b, "1-LONGE-1-RN", -5.245, -36.785, 50.0, [("F", "ACU", 340, 600)], 700)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('26 poço')")
    assert p.is_hidden("#bm") and p.is_visible("#bl-vazio")
    p.evaluate("(ids) => { bl.pocos = ids; pocosTrazidos(); desenharListaBloco(); }", ids)
    janela.esperar("document.querySelectorAll('#bl-mapa-pocos .pl-ponto.dentro.conferir').length === 2")
    assert "25 poços no bloco" in p.text_content("#bm-titulo") and p.is_disabled("#bm-desfazer") and p.is_disabled("#bm-voltar")
    conferir = p.text_content("#bm-conferir")
    assert "1-M-11-RN" in conferir and "1-M-44-RN" in conferir and "Só 1 formação com topo; o comum neste bloco é 3" in conferir
    # o mouse mostra; o clique tira e põe
    ponto = "#bl-mapa-pocos [data-poco='1-M-11-RN']"
    p.hover(ponto)
    cartao = p.text_content("#bm-poco")
    assert "abaixo do que os vizinhos indicam" in cartao and "Confira o AGP antes de tirar" in cartao and "700 m" not in cartao
    assert p.locator("#bm-poco [data-procedencia='bl.desvio']").count() == 1 and p.text_content("#bl-n") == "25"
    p.click(ponto)
    assert p.text_content("#bl-n") == "24" and "Pôr no bloco" in p.text_content("#bm-poco")
    p.click("#bm-desfazer")
    assert p.text_content("#bl-n") == "25"
    p.click("#bm-conferir [data-conferir='1-M-44-RN']")
    assert p.text_content("#bl-n") == "24" and p.text_content("#bm-conferir [data-conferir='1-M-44-RN']") == "Pôr"
    # pelo teclado: seta anda, Enter troca
    p.focus("#bl-mapa-pocos svg")
    p.keyboard.press("ArrowLeft")
    alvo = p.evaluate("bm.sel")
    p.keyboard.press("Enter")
    assert alvo != "1-M-44-RN" and p.text_content("#bl-n") == "23" and p.evaluate("bl.pocos.includes(bm.sel)") is False
    p.click("#bm-voltar")
    assert p.text_content("#bl-n") == "25" and p.is_disabled("#bm-voltar")
    # vizinhos: o que tem topos entra; o que não tem fica cinza e não entra
    p.click("#bm-vizinhos")
    janela.esperar("document.querySelectorAll('#bl-mapa-pocos .pl-ponto.sem-topos').length === 1")
    p.locator("#bl-mapa-pocos [data-poco='1-SEM-1-RN']").click()
    assert p.text_content("#bl-n") == "25" and p.is_disabled("#bm-trocar") and "Leia o AGP dele" in p.text_content("#bm-poco")
    p.locator("#bl-mapa-pocos [data-poco='1-LONGE-1-RN']").click()
    assert p.text_content("#bl-n") == "26"
    p.click("#bm-vizinhos")
    abrir_avancado(p, "bl-passo-1")
    p.click("#bm-seguir")
    janela.esperar("document.getElementById('bl-passo-falhas').open && !document.getElementById('bl-passo-1').open")
    janela.esperar("document.getElementById('bm-conferir').hidden && !document.getElementById('bm-corte').hidden")
    assert not janela.erros_js, janela.erros_js


def test_ficha_da_bacia(janela):
    from motor import ficha_bacia as mfb
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    _pocos_para_checar(b)
    ir(p, "interp", "bloco")
    p.click("#bl-ficha")
    janela.esperar("!!document.getElementById('ficha-bacia')", 30)
    assert p.input_value("#fb-bacia") == "Potiguar"
    assert p.locator("#ficha-bacia .fb-coluna tr").count() == 5            # cabeçalho e quatro nomes
    p.click("#ficha-bacia .fb-linha .btn.pequeno:not(.secundario)")        # Juntar
    janela.esperar("document.querySelectorAll('#ficha-bacia .fb-coluna tr').length === 4")
    assert "com" in p.text_content("#ficha-bacia .fb-coluna small")
    p.select_option("#fb-datum", "ACU")
    janela.esperar("document.getElementById('fb-datum').value === 'ACU'")
    p.fill("#fb-notas", "Açu mais espesso a leste")
    p.dispatch_event("#fb-notas", "change")
    janela.esperar("document.getElementById('status').textContent.includes('Anotações guardadas')")
    f = mfb.ler(b, "Potiguar")
    assert f["datum"] == "ACU" and f["notas"] == "Açu mais espesso a leste" and "BARREIRA" in f["juntar"]
    p.keyboard.press("Escape")
    assert p.locator("#ficha-bacia").count() == 0
    # a Correlação já propõe a formação escolhida para nivelar
    r = janela.api.secao_unidades(["1-CK-11-RN", "1-CK-34-RN"])
    assert r["datum"] == "ACU" and "BARREIRA" not in {u["chave"] for u in r["unidades"]}
    assert not janela.erros_js, janela.erros_js


def test_nome_das_siglas_na_ficha_da_bacia(janela):
    from motor import ficha_bacia as mfb
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    _pocos_para_checar(b)
    with b.conexao() as c:
        pid, cam = c.execute("SELECT poco_id, caminho FROM agp_unidades WHERE bacia = 'Potiguar' LIMIT 1").fetchone()
        for sigla, nome, topo in (("TIBGUA", "TIBGUA", 10), ("XYZABC", "XYZABC", 20)):
            c.execute("INSERT INTO agp_unidades (poco_id, bacia, caminho, ordem, tip, nivel, sigla, nome, topo)"
                      " VALUES (?, 'Potiguar', ?, ?, 'L', 'F', ?, ?, ?)", (pid, cam, 90 + topo, sigla, nome, topo))

    def nome(sigla):
        with b.conexao() as c:
            return c.execute("SELECT nome FROM agp_unidades WHERE sigla = ?", (sigla,)).fetchone()[0]

    ir(p, "interp", "bloco")
    p.click("#bl-ficha")
    janela.esperar("!!document.querySelector('.fb-sigla[data-sigla=TIBGUA]')", 30)
    # o SIAPP sugere, mas nada muda enquanto a pessoa não decide
    assert p.input_value(".fb-sigla[data-sigla=TIBGUA] input") == "Tibau/Guamaré" and nome("TIBGUA") == "TIBGUA"
    assert p.input_value(".fb-sigla[data-sigla=XYZABC] input") == ""
    p.click(".fb-sigla[data-sigla=TIBGUA] button[type=submit]")
    janela.esperar("!document.querySelector('.fb-sigla[data-sigla=TIBGUA]')")
    assert nome("TIBGUA") == "Tibau/Guamaré"
    p.fill(".fb-sigla[data-sigla=XYZABC] input", "Minha formação")
    p.keyboard.press("Enter")
    janela.esperar("!document.querySelector('.fb-sigla[data-sigla=XYZABC]')")
    assert nome("XYZABC") == "Minha formação"
    assert mfb.ler(b, "Potiguar")["nomes"] == {"TIBGUA": "Tibau/Guamaré", "XYZABC": "Minha formação"}
    # desfazer devolve a sigla
    p.click(".fb-siglas div:has-text('TIBGUA aparece') >> text=Desfazer")
    janela.esperar("!!document.querySelector('.fb-sigla[data-sigla=TIBGUA]')")
    assert nome("TIBGUA") == "TIBGUA"
    assert not janela.erros_js, janela.erros_js


def test_bloco_3d_trilhas_propriedade_e_figura(janela, tmp_path):
    import numpy as np
    from test_bloco import _avaliacao
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    ex = str(tmp_path / "ambiente_teste" / "execucoes")
    pocos = [("1-AA-1-RN", -5.00, -37.00), ("1-AA-2-RN", -5.00, -36.96), ("1-AA-3-RN", -5.04, -37.00),
             ("1-AA-4-RN", -5.04, -36.96), ("1-AA-5-RN", -5.02, -36.98)]
    for k, (pid, la, lo) in enumerate(pocos):
        leste = (lo + 37.00) * 111.0
        poco(b, pid, la, lo, 50.0, [("F", "JANDAI", 20, 300 + 10 * leste), ("F", "ACU", 300 + 10 * leste, 700)],
             prof_final=900)
        if k < 4:
            prof = np.arange(320, 700, 0.5)
            _avaliacao(ex, pid, f"avaliacao_{pid}_1", prof, (prof > 400).astype(float), (prof > 500).astype(float),
                       [{"nome": "Açu", "topo": 320, "base": 700, "hpv_m": 2.0 + 3 * k, "net_pay_m": 20.0,
                         "ntg": 0.6, "phi_media_pay": 0.2, "sw_media_pay": 0.35}])
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    p.click("#bl-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 30)
    # avaliados → trilha de pay de saída
    assert p.input_value("#bl-trilha") == "avaliacao"
    janela.esperar("window.BlocoVisor.estado().trilhas >= 8")
    assert "pay" in p.text_content(".bl-leg-trilha")
    p.select_option("#bl-drape-unidade", "ACU")
    janela.esperar("window.BlocoVisor.estado().drape === 'ACU'")
    assert "HPV (m)" in p.evaluate("window.BlocoVisor.estado().escala")
    p.select_option("#bl-drape-prop", "ntg")
    janela.esperar("window.BlocoVisor.estado().escala.includes('N/G')")
    p.select_option("#bl-trilha", "indicios")
    janela.esperar("window.BlocoVisor.estado().trilhas === 0")
    aba_bloco(p, "exportar")
    p.click("[data-figura='pdf']")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('_figura.pdf')", 30)
    pdfs = list((tmp_path / "ambiente_teste" / "exportacoes" / "blocos").glob("*_figura.pdf"))
    assert len(pdfs) == 1 and pdfs[0].read_bytes()[:4] == b"%PDF"
    aba_bloco(p, "exportar")
    p.click("[data-figura='svg']")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('_figura.svg')", 30)
    svg = next((tmp_path / "ambiente_teste" / "exportacoes" / "blocos").glob("*_figura.svg")).read_text("utf-8")
    assert "N/G" in svg and "Formação Açu" in svg
    assert not janela.erros_js, janela.erros_js


def test_bloco_fechado_corte_camadas_e_secao(janela, tmp_path):
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for pid, la, lo in [("1-AA-1-RN", -5.00, -37.00), ("1-AA-2-RN", -5.00, -36.96), ("1-AA-3-RN", -5.04, -37.00),
                        ("1-AA-4-RN", -5.04, -36.96), ("1-AA-5-RN", -5.02, -36.98)]:
        leste = (lo + 37.00) * 111.0
        un = [("F", "JANDAI", 20, 300 + 10 * leste), ("F", "ACU", 300 + 10 * leste, 700)]
        if pid != "1-AA-4-RN":
            un.append(("F", "ALAGAM", 700, 850))
        poco(b, pid, la, lo, 50.0, un, prof_final=900)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    p.fill("#bl-base", "-1000")
    p.click("#bl-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 3", 30)
    assert p.locator("#bl-fechado-ctl").is_hidden()
    # mesmo modelo, outro modo: o bloco fechado. 1.8: "Cortar o bloco" passa ao fechado já cortado
    p.click("#bl-cortar")
    janela.esperar("window.BlocoVisor.estado().modo === 'fechado'")
    assert p.is_checked("#bl-corte") and p.get_attribute("#bl-cortar", "aria-pressed") == "true"
    p.click("#bl-cortar")                                              # de novo: tira o corte
    assert not p.is_checked("#bl-corte") and p.get_attribute("#bl-cortar", "aria-pressed") == "false"
    est = p.evaluate("window.BlocoVisor.estado()")
    assert est["camadas"] >= 3
    assert p.locator("#bl-fechado-ctl").is_visible() and p.locator("#bl-drape-unidade").is_hidden()
    assert "base plana em -1.000 m" in p.text_content("#bl-resumo")
    assert "km³" in p.text_content("#bl-unidades") and "sem descrição no AGP" in p.text_content("#bl-unidades")
    assert p.input_value("#bl-opacidade") == "1"                      # opaco de saída
    # corte: tampas em todas as camadas
    p.check("#bl-corte")
    janela.esperar("window.BlocoVisor.estado().tampas >= 3")
    p.select_option("#bl-corte-quad", "NE")
    p.fill("#bl-corte-x", "0.3")
    p.dispatch_event("#bl-corte-x", "input")
    janela.esperar("window.BlocoVisor.estado().tampas >= 3")
    # camadas afastadas: poços somem
    p.fill("#bl-afastar", "0.5")
    p.dispatch_event("#bl-afastar", "input")
    assert p.evaluate("window.BlocoVisor.vistaAtual().afastar") == 0.5
    # seção A–A′ pelos poços da aba Seção
    p.evaluate("sec.pocos = ['1-AA-1-RN', '1-AA-5-RN', '1-AA-4-RN']")
    p.check("#bl-parede")
    janela.esperar("window.BlocoVisor.estado().paredes >= 3")
    assert "Seção A–A′ por 3 poço(s)" in janela.status()
    p.click("#bl-unidades input[data-chave='ALAGAM']")
    assert "ALAGAM" not in p.evaluate("window.BlocoVisor.vistaAtual().camadas")
    aba_bloco(p, "exportar")
    p.click("[data-figura='svg']")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('_figura.svg')", 30)
    svg = next((tmp_path / "ambiente_teste" / "exportacoes" / "blocos").glob("*_figura.svg")).read_text("utf-8")
    assert "Bloco fechado (AGP)" in svg and "Seção A–A′" in svg
    aba_bloco(p, "exportar")
    p.click("#bl-png")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('.png')", 30)
    # de volta às superfícies
    aba_bloco(p, "bloco")
    p.click("[data-modo3d='superficies']")
    janela.esperar("window.BlocoVisor.estado().modo === 'superficies'")
    assert p.input_value("#bl-opacidade") == "0.85"
    assert not janela.erros_js, janela.erros_js


def test_bloco_validacao_e_prognostico(janela, tmp_path):
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for pid, la, lo in [("1-AA-1-RN", -5.00, -37.00), ("1-AA-2-RN", -5.00, -36.96), ("1-AA-3-RN", -5.04, -37.00),
                        ("1-AA-4-RN", -5.04, -36.96), ("1-AA-5-RN", -5.02, -36.98)]:
        leste = (lo + 37.00) * 111.0
        poco(b, pid, la, lo, 50.0, [("F", "JANDAI", 20, 300 + 10 * leste), ("F", "ACU", 300 + 10 * leste, 700)],
             prof_final=900)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    p.click("#bl-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 30)
    assert p.locator("#bl-val").is_hidden() and p.locator("#bl-prog").is_hidden()
    # validação cruzada
    aba_bloco(p, "validar")
    p.click("#bl-validar")
    janela.esperar("!document.getElementById('bl-val').hidden", 60)
    assert "previstos sem o próprio poço" in p.text_content("#bl-val-resumo")
    assert "Açu" in p.text_content("#bl-val-tabela") or "ACU" in p.text_content("#bl-val-tabela")
    assert p.locator("#bl-val-faixas tbody tr").count() >= 1
    # prognóstico pelo clique no mapa
    aba_bloco(p, "validar", "ponto")
    janela.esperar("document.querySelector('#bl-mapa-ponto svg') !== null", 30)
    caixa = p.locator("#bl-mapa-ponto svg").bounding_box()
    p.mouse.click(caixa["x"] + caixa["width"] * 0.45, caixa["y"] + caixa["height"] / 2)
    janela.esperar("!document.getElementById('bl-prog').hidden", 30)
    assert p.evaluate("window.BlocoVisor.estado().pino") >= 2
    assert "Prognóstico em" in p.text_content("#bl-prog-titulo")
    assert "±" in p.text_content("#bl-prog-tabela") and "interpolado" in p.text_content("#bl-prog-tabela")
    # por coordenadas
    p.fill("#bl-prog-latlon", "-5,02; -36,98")
    p.press("#bl-prog-latlon", "Enter")
    janela.esperar("document.getElementById('bl-prog-titulo').textContent.includes('-5,02')", 30)
    p.fill("#bl-prog-latlon", "abc")
    p.click("#bl-prog-ir")
    janela.esperar("document.getElementById('status').textContent.includes('graus decimais')")
    # exportações
    aba_bloco(p, "validar", "erro")
    for f in ("csv", "svg"):
        p.locator(f"[data-validacao='{f}']").locator("visible=true").click()
        janela.esperar(f"document.getElementById('bl-exportado').textContent.includes('_validacao.{f}')", 30)
    aba_bloco(p, "validar", "ponto")
    p.click("#bl-prog-csv")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('_prognostico_')", 30)
    pasta = tmp_path / "ambiente_teste" / "exportacoes" / "blocos"
    assert next(pasta.glob("*_validacao.csv")).read_text("utf-8-sig").startswith("poco;unidade")
    assert "Formação" in next(pasta.glob("*_prognostico_*.csv")).read_text("utf-8-sig") or \
        "JANDAI" in next(pasta.glob("*_prognostico_*.csv")).read_text("utf-8-sig")
    p.click("#bl-prog-limpar")
    assert p.evaluate("window.BlocoVisor.estado().pino") == 0
    # reabrir do histórico: a validação vem junto
    aba_bloco(p, "montar")
    p.click("#bl-historico button")
    janela.esperar("document.getElementById('status').textContent.includes('reaberto')", 30)
    assert p.evaluate("document.getElementById('bl-val').hidden") is False
    assert not janela.erros_js, janela.erros_js


def test_bloco_no_mar(janela, tmp_path):
    """Topo do bloco no fundo do mar, a água como camada à parte e o prognóstico a partir do fundo."""
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for k, (la, lo) in enumerate([(-5.00, -37.00), (-5.00, -36.96), (-4.96, -36.96), (-4.96, -37.00), (-4.98, -36.98)]):
        poco(b, f"1-AA-{k + 1}-RNS", la, lo, 25.0, [("F", "TIBAU", 700, 1100), ("F", "UBARAN", 1100, None)], prof_final=1500)
    with b.conexao() as c:
        c.execute("UPDATE pocos SET terra_mar = 'M', cota_altimetrica = 0, lamina_agua = 300")
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    p.click("#bl-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 30)
    p.click("#bl-cortar")
    janela.esperar("document.getElementById('bl-unidades').textContent.includes('água do mar')")
    assert "fundo do mar" in p.text_content("#bl-avisos")
    aba_bloco(p, "validar", "ponto")
    p.fill("#bl-prog-latlon", "-4,98; -36,97")
    p.press("#bl-prog-latlon", "Enter")
    janela.esperar("!document.getElementById('bl-prog').hidden", 30)
    assert "Lâmina d'água: 300 m" in p.text_content("#bl-prog") and "fundo do mar -300 m" in p.text_content("#bl-prog")
    assert janela.erros_js == []


def test_bloco_saidas(janela, tmp_path):
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for pid, la, lo in [("1-AA-1-RN", -5.00, -37.00), ("1-AA-2-RN", -5.00, -36.96), ("1-AA-3-RN", -5.04, -37.00),
                        ("1-AA-4-RN", -5.04, -36.96), ("1-AA-5-RN", -5.02, -36.98)]:
        leste = (lo + 37.00) * 111.0
        poco(b, pid, la, lo, 50.0, [("F", "JANDAI", 20, 300 + 10 * leste), ("F", "ACU", 300 + 10 * leste, 700)],
             prof_final=900)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    p.click("#bl-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 30)
    aba_bloco(p, "exportar", "volumetria")
    janela.esperar("document.querySelectorAll('#bl-vol-tabela tbody tr').length >= 2", 30)
    aba_bloco(p, "exportar", "simulador")
    janela.esperar("document.getElementById('bl-ecl-previa').textContent.includes('células')", 30)
    assert p.locator("#bl-unidades input").count() >= 2
    # menos camadas → a prévia muda
    p.fill("#bl-ecl-nz", "4")
    p.dispatch_event("#bl-ecl-nz", "change")
    janela.esperar("document.getElementById('bl-ecl-previa').textContent.includes('× 4 =')", 30)
    # volumetria com valores digitados
    aba_bloco(p, "exportar", "volumetria")
    p.fill("#bl-vol-tabela input[data-chave='ACU'][data-par='ntg']", "0,5")
    p.fill("#bl-vol-tabela input[data-chave='ACU'][data-par='phi']", "0,2")
    p.fill("#bl-vol-tabela input[data-chave='ACU'][data-par='sw']", "0,3")
    p.click("#bl-vol-calc")
    janela.esperar("document.querySelector('#bl-vol-tabela tfoot').textContent.match(/\\d/)", 30)
    pasta = tmp_path / "ambiente_teste" / "exportacoes" / "blocos"
    for visao, botao, texto in (("sig", "#bl-mapas", "_mapas"), ("simulador", "#bl-ecl", ".DATA"),
                                ("volumetria", "#bl-vol-csv", "_volumetria.csv"), ("modelo", "#bl-glb", ".glb")):
        aba_bloco(p, "exportar", visao)
        p.click(botao)
        janela.esperar(f"document.getElementById('bl-exportado').textContent.includes('{texto}')", 60)
    assert any(pasta.glob("*_mapas/terreno.tif")) and any(pasta.glob("*_eclipse/*.GRDECL"))
    assert next(pasta.glob("*.glb")).read_bytes()[:4] == b"glTF"
    assert "informado" in next(pasta.glob("*_volumetria.csv")).read_text("utf-8-sig")
    assert not janela.erros_js, janela.erros_js


def test_bloco_escala_interpolacao_e_comparacao(janela, tmp_path):
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    pos = [(-5.00, -37.00), (-5.00, -36.96), (-5.04, -37.00), (-5.04, -36.96), (-5.02, -36.98),
           (-5.01, -36.99), (-5.03, -36.97), (-5.01, -36.97), (-5.03, -36.99)]
    for k, (la, lo) in enumerate(pos):
        leste = (lo + 37.00) * 111.0
        poco(b, f"1-AA-{k + 1}-RN", la, lo, 50.0,
             [("F", "JANDAI", 20, 300 + 10 * leste + 3 * k), ("F", "ACU", 300 + 10 * leste + 3 * k, 700)],
             prof_final=900)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('9 poço')")
    # escala: reservatório preenche o formulário (spline topo a topo, sem margem)
    janela.esperar("document.getElementById('bl-m-estrutura').options.length === 6")
    assert p.input_value("#bl-escala") == "reservatorio"
    assert p.input_value("#bl-m-estrutura") == "spline" and p.input_value("#bl-empilhamento") == "topos"
    assert "spline" in p.text_content("#bl-escala-ajuda")
    assert "Spline" in p.text_content("#bl-metodo-ajuda") and "Bom para" in p.text_content("#bl-metodo-ajuda")
    # bacia: tendência + krigagem, 15 km, regional; aparecem os parâmetros do variograma
    p.select_option("#bl-escala", "bacia")
    assert p.input_value("#bl-m-estrutura") == "tendencia" and p.input_value("#bl-distmax") == "15"
    assert p.input_value("#bl-modo") == "todos"
    assert p.locator("[data-param='grau']").get_attribute("hidden") is None
    # mexer à mão: personalizada
    p.select_option("#bl-escala", "reservatorio")
    p.select_option("#bl-m-estrutura", "krigagem")
    assert p.input_value("#bl-escala") == ""
    assert "Krigagem" in p.text_content("#bl-metodo-ajuda")
    assert p.locator("[data-param='grau']").get_attribute("hidden") is not None       # sem tendência
    assert p.locator("[data-param='potencia']").get_attribute("hidden") is None       # propriedades por IDW
    p.uncheck("#bl-suavidade-auto")
    p.fill("#bl-suavidade", "0.3")
    p.dispatch_event("#bl-suavidade", "input")
    assert p.text_content("#bl-suavidade-v") in ("0,3", "0,30")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '9'")
    # qual método usar: leque, 9 poços → RBF indicada; krigagem com poucos poços para o variograma
    p.select_option("#bl-ambiente", "leque")
    janela.esperar("document.querySelector('#bl-guia-lista > li .g-cab strong') && "
                   "document.querySelector('#bl-guia-lista > li .g-cab strong').textContent.includes('RBF')")
    assert "indicado" in p.text_content("#bl-guia-lista > li:first-child .g-selo")
    assert "9 poço(s)" in p.text_content("#bl-guia-fontes") and "sem comparação" in p.text_content("#bl-guia-fontes")
    assert "variograma ainda é pouco confiável" in p.text_content("#bl-guia-lista")
    p.select_option("#bl-m-estrutura", "krigagem")
    p.uncheck("#bl-suavidade-auto")
    p.fill("#bl-suavidade", "0.3")
    p.dispatch_event("#bl-suavidade", "input")
    p.click("#bl-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 60)
    assert "krigagem" in p.text_content("#bl-resumo")
    assert janela.api.bloco_abrir(p.evaluate("bl.ultimo"))["modelo"]["ambiente"] == "leque"
    reg = janela.api.bloco_abrir(p.evaluate("bl.ultimo"))["modelo"]["parametros"]["interpolacao"]
    assert reg["estrutura"]["metodo"] == "krigagem" and reg["estrutura"]["suavidade"] == 0.3
    # σ da krigagem para colorir o topo
    opcoes = p.evaluate("[...document.getElementById('bl-drape-unidade').options].map(o => o.value)")
    assert "ACU" in opcoes
    p.select_option("#bl-drape-unidade", "ACU")
    assert "sigma_m" in p.evaluate("[...document.getElementById('bl-drape-prop').options].map(o => o.value)")
    # comparar os métodos
    aba_bloco(p, "validar", "metodos")
    p.click("#bl-comparar")
    janela.esperar("!document.getElementById('bl-cmp').hidden", 120)
    assert "Errou menos" in p.text_content("#bl-cmp-resumo")
    assert p.locator("#bl-cmp-tabela thead th").count() == 2 + 8
    # o guia passa a contar a comparação: o melhor método ganha "seus poços"
    janela.esperar("document.getElementById('bl-guia-fontes').textContent.includes('com a comparação')", 20)
    assert "seus poços" in p.text_content("#bl-guia-lista")
    assert p.locator("#bl-cmp-tabela td.melhor").count() >= 2
    for f in ("csv", "svg"):
        p.click(f"[data-comparacao='{f}']")
        janela.esperar(f"document.getElementById('bl-exportado').textContent.includes('_metodos.{f}')", 30)
    pasta = tmp_path / "ambiente_teste" / "exportacoes" / "blocos"
    assert next(pasta.glob("*_metodos.csv")).read_text("utf-8-sig").startswith("metodo;nome")
    # usar o melhor e montar de novo: o formulário fica com o método sugerido e o bloco novo o usa
    melhor = p.evaluate("bl.modelo.comparacao.candidatos.find(c => c.id === bl.modelo.comparacao.melhor)")
    if not p.locator("#bl-cmp-usar").is_disabled():
        antes = p.evaluate("bl.ultimo")
        p.click("#bl-cmp-usar")
        janela.esperar(f"bl.ultimo && bl.ultimo !== '{antes}'", 60)
        assert p.input_value("#bl-m-estrutura") == melhor["interpolacao"]["estrutura"]["metodo"]
        assert p.input_value("#bl-m-propriedades") == "idw"            # a comparação não mexe nas propriedades
    aba_bloco(p, "montar")
    # reabrir um bloco: o formulário volta com a interpolação dele
    p.select_option("#bl-m-estrutura", "idw")
    p.locator("#bl-historico button").last.click()
    janela.esperar("document.getElementById('bl-m-estrutura').value === 'krigagem'", 30)
    aba_bloco(p, "validar", "metodos")
    janela.esperar("!document.getElementById('bl-cmp').hidden", 30)
    assert not janela.erros_js, janela.erros_js


def test_campo_um_clique_producao_e_camadas(janela, tmp_path, monkeypatch):
    import requests
    from externos_util import SessaoFalsa
    from test_secao import poco
    falsa = SessaoFalsa()
    monkeypatch.setattr(requests, "Session", lambda: falsa)
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for pid, la, lo in [("1-AA-1-RN", -5.00, -37.00), ("1-AA-2-RN", -5.00, -36.96), ("1-AA-3-RN", -5.04, -37.00),
                        ("1-AA-4-RN", -5.04, -36.96), ("1-AA-5-RN", -5.02, -36.98)]:
        poco(b, pid, la, lo, 50.0, [("F", "JANDAI", 20, 300), ("F", "ACU", 300, 700)], prof_final=900)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    # escolher o campo já traz os poços; "Montar este campo" traz e monta, com título
    assert p.locator("#bl-montar-campo").is_visible()
    p.dispatch_event("#bl-campo", "change")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    p.click("#bl-limpar")
    p.click("#bl-montar-campo")
    janela.esperar("!document.getElementById('bl-painel').hidden", 60)
    assert p.input_value("#bl-titulo") == "Campo de Campo Teste" and p.text_content("#bl-n") == "5"
    aba_bloco(p, "montar")
    p.select_option("#bl-modo", "raio")
    assert not p.locator("#bl-montar-campo").is_visible() and not p.locator("#bl-bacia-box").is_visible()
    # produção da ANP: o campo do bloco já vem preenchido
    assert p.input_value("#pr-campo") == "CAMPO TESTE"
    ir(p, "dados", "producao")
    p.select_option("#pr-periodo", "tudo")
    p.click("#pr-baixar")
    janela.esperar("document.getElementById('pr-resumo').textContent.includes('Plano de Desenvolvimento')", 60)
    texto = p.text_content("#pr-resumo")
    assert "01/1983 a 06/2026" in texto and "13,8" in texto and "Por zona produtora: 2 zona(s)" in texto
    assert "Formação Açu" in texto and "polígono com 3 vértices" in texto
    p.click("#pr-csv")
    janela.esperar("document.getElementById('status').textContent.includes('producao_campo_teste_por_poco.csv')", 30)
    assert (tmp_path / "ambiente_teste" / "exportacoes" / "producao" / "producao_campo_teste_por_zona.csv").exists()
    # camadas (aba Dados): marcadas as padrão; uma que falha aparece na lista de erros
    ir(p, "dados", "camadas")
    janela.esperar("document.querySelectorAll('#cm-lista input').length > 10", 30)
    assert p.locator("#cm-lista input[value='epe_gasodutos_transporte']").is_checked()
    assert not p.locator("#cm-lista input[value='ibge_rodovias']").is_checked()
    p.click("#cm-baixar")
    janela.esperar("document.getElementById('cm-lista').textContent.includes('1.500 feições')", 60)
    assert p.locator("#cm-erros li").count() >= 1 and "Blocos" in p.text_content("#cm-erros")
    assert (tmp_path / "ambiente_teste" / "sig" / "camadas.json").exists()
    assert not janela.erros_js, janela.erros_js


def test_comparar_todos_os_campos(janela, monkeypatch):
    import requests
    from externos_util import SessaoFalsa, camadas_para_comparar
    falsa = SessaoFalsa()
    monkeypatch.setattr(requests, "Session", lambda: falsa)
    p = janela.page
    abrir_projeto(janela)
    ir(p, "viab")
    p.click("[data-vb-modo='comparar']")
    janela.esperar("document.getElementById('cp-resultado').textContent.includes('Camadas geográficas')", 30)
    camadas_para_comparar(janela.api._projeto.pasta)
    p.click("[data-vb-modo='campo']")
    p.click("[data-vb-modo='comparar']")
    janela.esperar("document.getElementById('cp-producao-texto').textContent.includes('Ainda não baixada')", 30)
    p.click("#cp-baixar")
    janela.esperar("document.getElementById('cp-producao-texto').textContent.includes('06/2026')", 60)
    p.select_option("#cp-alvo", "epe_gasodutos_transporte")
    p.select_option("#cp-fluido", "h2")
    p.click("#cp-comparar")
    janela.esperar("document.querySelectorAll('#cp-tabela tbody tr').length === 4", 60)
    nomes = lambda: p.locator("#cp-tabela tbody th button").all_text_contents()     # noqa: E731
    assert set(nomes()[:2]) == {"CAMPO TESTE", "CAMPO MAR"}                       # quem não tem indicador vai para o fim
    t = p.text_content("#cp-tabela")
    assert "já cruza" in t and "sem produção" in t and "no mar" in t
    assert "2 de 4 campos com indicador" in p.text_content("#cp-resumo")
    orig = p.text_content("#cp-origem")
    assert "Aproximado" in orig and "Produção mensal por poço da ANP" in orig
    p.click("[data-cp-ordem='campo']")
    assert nomes() == sorted(nomes(), key=str.lower)
    # sem grau API não há espaço poroso; o valor suposto resolve e aparece como suposto
    p.click("[data-cp-metodo='poroso']")
    assert "0 de 4 campos com indicador" in p.text_content("#cp-resumo")
    # filtros
    p.select_option("#cp-bacia", "Potiguar")
    assert set(nomes()) == {"CAMPO TESTE", "SEM NADA"}
    p.fill("#cp-busca", "teste")
    assert nomes() == ["CAMPO TESTE"]
    p.click("[data-cp-metodo='simples']")
    p.click("#cp-csv")
    janela.esperar("document.getElementById('status').textContent.includes('comparacao_epe_gasodutos_transporte_simples.csv')", 30)
    p.fill("#cp-diametro", "10")
    assert p.is_visible("#cp-desatualizado")
    p.fill("#cp-diametro", "8")
    # o campo abre com a mesma conta
    distancia = p.locator("#cp-tabela .vb-km").first.text_content()
    p.click("#cp-tabela tbody th button")
    janela.esperar("document.getElementById('vb-eco-resultado').textContent.includes('Custo do duto')", 30)
    assert p.input_value("#vb-campo") == "CAMPO TESTE" and p.input_value("#vb-fluido") == "h2"
    assert distancia.split()[0] in p.text_content("#vb-eco-resultado") and p.is_hidden("#cp-painel")
    assert not janela.erros_js, janela.erros_js


def test_camadas_no_mapa_e_distancias_do_campo(janela, tmp_path, monkeypatch):
    import requests
    from externos_util import SessaoFalsa
    falsa = SessaoFalsa()
    monkeypatch.setattr(requests, "Session", lambda: falsa)
    p = janela.page
    abrir_projeto(janela)
    from motor import producao as mpr
    mpr.baixar(janela.api._banco, janela.api._projeto.pasta, "Campo Teste", sessao=falsa)
    ir(p, "dados", "camadas")
    janela.esperar("document.querySelectorAll('#cm-lista input').length > 10", 30)
    for cb in p.locator("#cm-lista input").all():
        cb.uncheck()
    for ident in ("epe_gasodutos_transporte", "anp_campos_producao", "ibge_dutos", "epe_h2_projetos"):
        p.check(f"#cm-lista input[value='{ident}']")
    p.click("#cm-baixar")
    janela.esperar("document.querySelectorAll('#cm-mapa input').length === 4", 60)
    # liga uma camada no mapa (aba Mapa): os traços aparecem
    p.click("#aba-mapa")
    p.check("#cm-mapa input[data-camada='ibge_dutos']")
    janela.esperar("sig.camadas.ibge_dutos && mapa.hasLayer(sig.camadas.ibge_dutos)", 30)
    assert p.evaluate("sig.camadas.ibge_dutos.getLayers().length") == 2
    p.uncheck("#cm-mapa input[data-camada='ibge_dutos']")
    janela.esperar("!sig.camadas.ibge_dutos", 30)
    # campo × infraestrutura (aba Viabilidade)
    ir(p, "viab")
    p.fill("#vb-campo", "CAMPO TESTE")
    p.click("#vb-avaliar")
    janela.esperar("document.getElementById('vb-eco-resultado').textContent.includes('Custo do duto')", 30)
    texto = p.text_content("#vb-saida")
    assert "ANP — vértices" in texto and "10,1%" in texto                        # polígono e depleção do PD
    assert "Sem a camada" in texto and "Porto" in texto
    assert p.input_value("#vb-custo") == "" and p.input_value("#vb-fonte-custo") == "auto" and p.input_value("#vb-diametro") == "8"
    # só com a produção: o método simples (PIBIC); os outros dizem o que falta
    # o gasoduto cruza o campo: sem indicador, com a explicação; o projeto de H₂ fica fora e tem número e faixa
    t = p.text_content("#vb-eco-resultado")
    assert "m³ de óleo equivalente" in t and "já cruza o campo" in t and "Antes de confiar" in t
    # dutos seus, importados depois de a lista já estar montada: entram no cálculo seguinte e dá para escolher
    from motor import camadas as mca
    from test_minhas_camadas import shapefile_utm
    mca.importar_minha(janela.api._projeto.pasta, shapefile_utm(tmp_path, "rede"),
                       {"nome": "Rede própria", "tema": "dutos", "viabilidade": True})
    p.click("#vb-avaliar")
    janela.esperar("[...document.getElementById('vb-alvo').options].some((o) => o.text.includes('Rede própria (arquivo seu)'))", 30)
    p.select_option("#vb-alvo", "minha_rede")
    janela.esperar("document.getElementById('vb-eco-resultado').textContent.includes('Rede própria')", 30)
    # trocar o destino muda o resultado sem calcular de novo
    p.click("#vb-resultado .vb-ir:has-text('Hidrogênio')")
    assert p.input_value("#vb-alvo") == "epe_h2_projetos"
    janela.esperar("document.getElementById('vb-eco-resultado').textContent.includes('Distância até Hidrogênio')", 30)
    t = p.text_content("#vb-eco-resultado")
    assert "R$/m³ oe" in t and not p.is_visible("#vb-desatualizado")
    assert "8 de cada 10" in t and "O que mais pesa" in t and "30% mais longo" in t
    assert "Gasoduto de transporte" in p.text_content("#vb-resultado")
    p.click("[data-vb-metodo='poroso']")
    assert "Faltam dados" in p.text_content("#vb-eco-resultado") and "Bo (ou o grau API" in p.text_content("#vb-eco-resultado")
    p.click("[data-vb-metodo='simples']")
    # de onde vem cada número: do resultado até a referência de custo e a produção, com o selo de cada um
    itens = p.locator("#vb-origem .lista-origem > li")
    assert "Calculado, com aproximação" in itens.first.text_content()
    orig = p.text_content("#vb-origem")
    assert "Plano de Desenvolvimento" in orig and "EPE PIG 2024" in orig and "Distância do campo" in orig
    assert "Aproximado" in orig and "Medido" in orig and "Onde é usado" in orig
    p.click("#vb-csv")
    janela.esperar("document.getElementById('status').textContent.includes('distancias_campo_teste.csv')", 30)
    # mudar um valor avisa que o resultado ficou para trás
    p.fill("#vb-diametro", "10")
    assert p.is_visible("#vb-desatualizado")
    p.fill("#vb-diametro", "8")
    p.click("summary:has-text('Ajustes avançados')")
    # com Bo, Bg, Rs, P e T: os três métodos
    p.click("summary:has-text('Espaço poroso —')")
    p.fill("[data-vb='bo']", "1,2")
    p.fill("[data-vb='bg']", "0,006")
    p.fill("[data-vb='rs']", "100")
    p.click("summary:has-text('Pela molécula')")
    p.fill("[data-vb='pressao_bar']", "80")
    p.fill("[data-vb='temperatura_c']", "35")
    assert "alterados" in p.text_content("#vb-ajustes-n")
    p.click("[data-vb-metodo='molecula']")
    p.click("#vb-avaliar")
    janela.esperar("document.getElementById('vb-eco-resultado').textContent.includes('Mt de CO₂')", 30)
    assert "sem dados" not in p.text_content("#vb-eco-resultado")
    assert "Informado por você" in p.text_content("#vb-origem") and "Peng-Robinson" in p.text_content("#vb-origem")
    p.select_option("#vb-fluido", "h2")
    assert "×1,05" in p.text_content("#vb-custo-ajuda")
    p.click("#vb-avaliar")
    janela.esperar("document.getElementById('vb-eco-resultado').textContent.includes('R$/MWh')", 30)
    assert "★ Hidrogênio verde" in p.text_content("#vb-resultado")
    # memória de cálculo, equações e constantes editáveis
    janela.esperar("!document.getElementById('vb-mem-caixa').hidden", 30)
    assert "pasta do projeto: execucoes/viabilidade/" in p.text_content("#vb-mem-arquivo")
    mem = p.text_content("#vb-memoria")
    assert "oe = Np + Gp / gas_por_oe" in mem and "Peng-Robinson" in mem and "Plano de Desenvolvimento" in mem
    pasta_mem = os.path.join(janela.api._projeto.pasta, "execucoes", "viabilidade")
    assert any(n.endswith(".html") for n in os.listdir(pasta_mem))
    p.click("summary:has-text('Equações')")
    p.select_option("[data-vbe-sel='espaco_simples']", "0")
    assert p.input_value("[data-vbe='espaco_simples']") == "Np"
    p.click("summary:has-text('Constantes')")
    p.fill("[data-vbc='f_h2']", "1,3")
    assert "×1,3" in p.text_content("#vb-custo-ajuda")
    p.click("#vb-avaliar")
    janela.esperar("document.getElementById('vb-memoria').textContent.includes('alternativa: só óleo e condensado')", 30)
    assert "constante(s) alterada(s)" in p.text_content("#vb-eco-resultado")
    p.fill("[data-vbe='espaco_poroso']", "Np * Bo + Zz")
    assert p.input_value("[data-vbe-sel='espaco_poroso']") == "__propria"
    p.click("#vb-avaliar")
    janela.esperar("document.getElementById('status').textContent.includes('variável desconhecida Zz')", 30)
    assert "variável desconhecida Zz" in p.text_content("#vb-eco-resultado")       # as distâncias continuam na tela
    p.select_option("[data-vbe-sel='espaco_poroso']", "__padrao")
    p.click("#vb-avaliar")
    janela.esperar("!document.getElementById('vb-eco-csv').hidden", 30)
    # custo completo: investimento aberto, o que não entra, a faixa e o câmbio
    p.fill("[data-vb='profundidade_m']", "1500")
    p.click("[data-vb-metodo='completo']")
    assert "Faltam dados" in p.text_content("#vb-eco-resultado")
    p.click("#vb-avaliar")
    janela.esperar("document.getElementById('vb-eco-resultado').textContent.includes('Custo por ano')", 30)
    t = p.text_content("#vb-eco-resultado")
    assert "Custo completo por tonelada" in t and "Poços" in t and "Compressão" in t and "Custo por ano" in t
    assert "Não entram:" in t and "O que mais pesa" in t and "8 de cada 10" in t
    assert "Custo nivelado" in p.text_content("#vb-origem") or "Custo completo" in p.text_content("#vb-origem")
    from motor import indices as mix
    monkeypatch.setattr(mix, "baixar_cambio", lambda: {"usd": 5.5, "eur": 6.1, "data": "15/01/2027"})
    p.click("summary:has-text('Custos além do duto')")
    assert "30/12/2026" in p.text_content("#vb-cambio-texto")
    p.click("#vb-cambio")
    janela.esperar("document.getElementById('vb-cambio-texto').textContent.includes('15/01/2027')", 30)
    assert p.input_value("#vb-usd") == "5,5" and p.is_visible("#vb-desatualizado")
    p.fill("#vb-eur", "7")
    assert "informada por você" in p.text_content("#vb-cambio-texto") and p.input_value("#vb-data-cambio") == ""
    p.click("[data-vb-metodo='molecula']")
    p.click("#vb-eco-csv")
    janela.esperar("document.getElementById('status').textContent.includes('viabilidade_campo_teste.csv')", 30)
    # os parâmetros ficam guardados no campo
    p.fill("[data-vb='bo']", "")
    p.fill("#vb-campo", "OUTRO CAMPO")
    p.press("#vb-campo", "Tab")
    janela.esperar("document.getElementById('vb-fluido').value === 'co2'", 30)
    p.fill("#vb-campo", "CAMPO TESTE")
    p.press("#vb-campo", "Tab")
    janela.esperar("document.querySelector(\"[data-vb='bo']\").value === '1,2'", 30)
    assert p.input_value("#vb-fluido") == "h2"
    # API e densidade nos documentos dos poços do campo
    poco = "7-TT-1-RN"
    with janela.api._banco.conexao() as c:
        c.execute("INSERT INTO pocos (id, nome_anp, campo) VALUES (?, ?, 'CAMPO TESTE')", (poco, poco))
    janela.api._indice.substituir_documento("bruto/Potiguar/x/teste.pdf", "Potiguar", poco, "teste.pdf",
                                            [{"pagina": 2, "texto": "óleo de 27,5 °API", "metodo": "ocr", "titulo": ""}])
    p.click("#vb-fl-buscar")
    janela.esperar("document.getElementById('vb-fl-resultado').textContent.includes('Grau API do óleo: 27,5')", 30)
    assert "lido automaticamente" in p.text_content("#vb-fl-resultado")
    p.click("#vb-fl-resultado button:has-text('confirmar')")
    janela.esperar("document.getElementById('vb-fl-resultado').textContent.includes('dado transcrito')", 30)
    assert "Dados transcritos" in p.text_content("#vb-fl-resultado")
    assert "transcrito" in p.get_attribute("[data-vb='api']", "placeholder")
    p.click("[data-vb-modo='areas']")
    assert not p.is_visible("#vb-saida")
    # blocos e campos × infraestrutura: os campos de produção contra o gasoduto
    janela.esperar("[...document.querySelectorAll('#ba-areas option')].some(o => o.value === 'anp_campos_producao' && !o.disabled)", 30)
    p.select_option("#ba-areas", "anp_campos_producao")
    assert p.input_value("#ba-alvo") == "epe_gasodutos_transporte"
    p.click("#ba-medir")
    janela.esperar("document.getElementById('ba-resultado').textContent.includes('Campos de produção até Gasoduto')", 60)
    texto = p.text_content("#ba-resultado")
    assert "CAMPO TESTE" in texto and "execucoes/viabilidade/" in texto and "R$" in texto
    janela.esperar("ba.camada && mapaVb.hasLayer(ba.camada)", 30)
    p.fill("#ba-filtro", "nada-assim")
    assert "0 área(s) no filtro" in p.text_content("#ba-resultado")
    p.click("#ba-csv")
    janela.esperar("document.getElementById('status').textContent.includes('distancias_anp_campos_producao')", 30)
    p.click("[data-vb-modo='campo']")
    assert p.is_visible("#vb-saida") and p.evaluate("!mapaVb.hasLayer(ba.camada) && mapaVb.hasLayer(sig.vb)")
    assert not janela.erros_js, janela.erros_js


def test_correcao_fica_colorida_a_vista_no_texto_e_na_imagem(janela, tmp_path):
    """0.29.1: depois de corrigir, o texto não volta ao topo, a palavra pisca na cor
    nova, e a imagem contorna as palavras corrigidas. Igual ao lido = aviso no editor."""
    import pymupdf
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-GMR-13-RN" / "Pasta de Poco"
    pasta.mkdir(parents=True)
    doc = pymupdf.open()
    pg = doc.new_page()
    for i in range(45):                                   # texto longo: a caixa rola
        pg.insert_text((72, 60 + 16 * i), f"LINHA {i} RELATORIO DE PERFURACAO DO POCO", fontsize=9)
    pg.insert_text((72, 60 + 16 * 46), "Sonda Plataforma ww iReline", fontsize=9)
    doc.save(str(pasta / "p.pdf"))
    api = janela.api
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    rel = "bruto/Potiguar/7-GMR-13-RN/Pasta de Poco/p.pdf"
    from motor import documentos as md
    r = md.processar_arquivo(str(pasta / "p.pdf"), tessdata=str(tmp_path))
    api._projeto.salvar_texto(rel, r)
    api._indice.substituir_documento(rel, "Potiguar", "7-GMR-13-RN", "p.pdf", r["paginas"], api._corretor)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 1")
    p.click("#lista-docs button")
    janela.esperar("document.getElementById('pg-num').textContent.includes('1 de 1')")
    img_antes = p.get_attribute("#pg-img", "src")
    p.locator("#pg-texto .pal", has_text="iReline").scroll_into_view_if_needed()
    rolagem = p.evaluate("document.getElementById('pg-texto').scrollTop")
    assert rolagem > 0
    p.locator("#pg-texto .pal", has_text="iReline").click()
    p.click("#ed-form button[type=submit]")               # sem mudar nada
    assert p.is_visible("#ed-msg") and "igual ao que o OCR leu" in p.text_content("#ed-msg")
    p.fill("#ed-para", "Wireline")
    p.click("#ed-form button[type=submit]")
    janela.esperar("!!document.querySelector('#pg-texto .corr.usuario')")
    assert p.text_content("#pg-texto .corr.usuario") == "Wireline"
    assert "piscar" in p.get_attribute("#pg-texto .corr.usuario", "class")
    assert p.evaluate("document.getElementById('pg-texto').scrollTop") > 0
    assert p.get_attribute("#pg-img", "src") != img_antes  # a imagem foi repintada com o contorno
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.30: layout, cores, janelas
def test_dividir_recolher_e_guardar_o_arranjo(janela):
    p = janela.page
    abrir_projeto(janela)
    p.click("#aba-mapa")
    menu_janela(p)
    p.click("#btn-dividir")
    assert p.is_visible("#vista-mapa") and p.is_visible("#vista-docs") and p.is_visible("#divisor")
    assert "direita" in p.get_attribute("#aba-docs", "class")
    # a área da direita troca de aba; os lados trocam
    menu_janela(p)
    p.select_option("#div-dir", "perfis")
    assert p.is_visible("#vista-perfis") and not p.is_visible("#vista-docs")
    p.click("#div-trocar")
    assert "ativa" in p.get_attribute("#aba-perfis", "class") and "direita" in p.get_attribute("#aba-mapa", "class")
    # arrastar a divisória muda a proporção
    caixa = p.locator("#divisor").bounding_box()
    p.mouse.move(caixa["x"] + 3, caixa["y"] + 200)
    p.mouse.down()
    p.mouse.move(1000, caixa["y"] + 200, steps=5)
    p.mouse.up()
    flex = p.evaluate("getComputedStyle(document.getElementById('vista-perfis')).flexGrow")
    assert 0.65 < float(flex) < 0.75
    # clicar na aba da direita a traz para a esquerda
    p.click("#aba-mapa")
    assert "ativa" in p.get_attribute("#aba-mapa", "class")
    # recolher a barra lateral do Mapa
    p.locator("#vista-mapa > .lateral > .recolher").click()
    assert "recolhida" in p.get_attribute("#vista-mapa", "class")
    assert p.is_visible("#vista-mapa .rotulo-vertical") and not p.is_visible("#etapa-filtros")
    janela.page.wait_for_timeout(600)          # o arranjo é gravado com um pequeno atraso
    pref = janela.api._preferencias().ler()
    assert pref["recolhidas"] == {"mapa": True}
    assert pref["layout"]["dividida"] and pref["layout"]["ativa"] == "mapa" and pref["layout"]["direita"] == "perfis"
    menu_janela(p)
    p.click("#btn-dividir")
    assert not p.is_visible("#divisor") and not p.is_visible("#vista-perfis")
    assert not janela.erros_js, janela.erros_js


def test_configuracoes_cores_diagnostico_exportacoes_historico(janela, monkeypatch):
    abertas = []
    monkeypatch.setattr("ponte.comunidade._abrir_no_sistema", abertas.append)
    p = janela.page
    assert p.get_attribute("html", "data-paleta") == "marinho"
    abrir_projeto(janela)
    p.click("#btn-config")
    assert p.is_visible("#config") and p.locator("#cfg-paletas .paleta").count() == 7
    assert "ativa" in p.get_attribute("#cfg-paletas .paleta >> nth=0", "class")
    p.click("#cfg-paletas .paleta:has-text('Arenito')")
    p.select_option("#cfg-tema", "escuro")
    p.select_option("#cfg-fonte", "G")
    assert p.get_attribute("html", "data-paleta") == "arenito" and p.get_attribute("html", "data-tema") == "escuro"
    janela.esperar("document.documentElement.dataset.fonte === 'G'")
    pref = janela.api._preferencias().ler()
    assert (pref["paleta"], pref["tema"], pref["fonte"]) == ("arenito", "escuro", "G")
    fundo = p.evaluate("getComputedStyle(document.body).backgroundColor")
    assert fundo == "rgb(23, 20, 15)"                 # fundo escuro do Arenito
    p.uncheck("#cfg-abrir")
    # diagnóstico: versões e erros
    p.click("[data-cfg='diag']")
    janela.esperar("document.getElementById('dg-conteudo').textContent.includes('Python')")
    p.click("#dg-copiar")
    janela.esperar("document.getElementById('status').textContent.includes('copi')")
    p.keyboard.press("Escape")
    assert p.is_hidden("#config")
    assert janela.api._preferencias().ler()["abrir_ao_iniciar"] is False
    # exportações
    p.click("#btn-exportacoes")
    janela.esperar("document.querySelectorAll('#exp-lista .pasta-linha').length === 5")
    p.click("#exp-lista .pasta-linha:has-text('sig') button")
    janela.esperar("document.getElementById('status').textContent.includes('aberta no Explorador')")
    assert abertas and abertas[-1].endswith("sig")
    # histórico: a mensagem inteira, mesmo a que o rodapé corta
    p.click("#status")
    assert p.is_visible("#historico") and p.is_hidden("#exportacoes")
    assert "aberta no Explorador" in p.text_content("#hist-lista")
    assert "Projeto criado" in p.text_content("#hist-lista")
    p.keyboard.press("Escape")
    assert p.is_hidden("#historico")
    assert not janela.erros_js, janela.erros_js


def test_abre_o_projeto_sozinho_com_progresso(janela, tmp_path):
    from interface_util import abrir
    api = janela.api
    api.abrir_projeto_padrao()                    # cria siapp.json (o projeto "já existe")
    api._projeto = None
    api._janela.js.queue.clear()
    jt, _ = abrir(api, janela.navegador, srv=janela.srv)
    jt.esperar("document.getElementById('ini-pasta').disabled")
    assert "Abre sozinho ao iniciar" in jt.status() or "Projeto aberto" in jt.status()
    assert jt.page.is_hidden("#abertura")
    # a tela "Abrindo o projeto" (no pywebview, os passos chegam durante a abertura)
    jt.page.evaluate("inicioAbertura(); progressoAbertura({passo: 1, total: 5, texto: 'Abrindo a pasta'});"
                     "progressoAbertura({passo: 2, total: 5, texto: 'Lendo o banco do projeto (134 MB)'})")
    assert jt.page.is_visible("#abertura") and jt.page.locator("#ab-passos li").count() == 2
    assert "134 MB" in jt.page.text_content("#ab-passos li.atual")
    jt.page.evaluate("fimAbertura()")
    assert jt.page.is_hidden("#abertura")
    assert not jt.erros_js, jt.erros_js
    jt.page.close()


def test_aba_em_janela_propria_e_conversa_entre_janelas(janela, tmp_path):
    import pymupdf

    from interface_util import abrir_destacada
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-GMR-13-RN" / "Pasta de Poco"
    pasta.mkdir(parents=True)
    doc = pymupdf.open()
    for i in range(3):
        doc.new_page().insert_text((72, 100), f"PAGINA {i + 1} RELATORIO DE PERFURACAO DO POCO 7-GMR-13-RN", fontsize=10)
    doc.save(str(pasta / "p.pdf"))
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    # a aba Documentos vai para uma janela própria
    docs = abrir_destacada(janela, "docs")
    docs.esperar("!document.getElementById('vista-docs').hidden")
    assert docs.page.is_hidden("#abas") and docs.page.text_content("#janela-nome") == "Documentos"
    assert "Voltar para a principal" in docs.page.text_content("#btn-janela")
    assert docs.page.is_hidden("#vista-projeto") and docs.page.is_hidden("#btn-dividir")
    docs.esperar("document.querySelectorAll('#lista-docs button').length === 1")
    # a principal fica sabendo: a aba aparece marcada e sai da área visível
    p.evaluate("janelasMudaram(['docs'])")
    assert "fora" in p.get_attribute("#aba-docs", "class")
    # um pedido da principal para Documentos vai para a janela própria
    p.evaluate("abrirBaixado('bruto/Potiguar/7-GMR-13-RN/Pasta de Poco/p.pdf', null, 'documento')")
    docs.esperar("document.getElementById('pg-num').textContent.includes('1 de 3')")
    assert p.is_hidden("#vista-docs")
    assert docs.falsa.focada >= 1
    # "Voltar para a principal" fecha a janela própria
    menu_janela(docs.page)
    docs.page.click("#btn-janela")
    assert docs.falsa.destruida
    assert not docs.erros_js and not janela.erros_js, (docs.erros_js, janela.erros_js)
    docs.page.close()


# ---------------------------------------------------------------- 0.31: documentos e texto
def _docs_de_teste(janela, tmp_path):
    """Três documentos em duas bacias (texto embutido: não precisa do OCR)."""
    import pymupdf
    from motor import documentos as md
    api = janela.api
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    feitos = []
    for bacia, poco, nome, paginas in [
            ("Potiguar", "7-GMR-13-RN", "pasta.pdf", ["perda de circulacao na fase de 12 1/4 pol", "relatorio diario de perfuracao sem ocorrencias", "perda de circulacao severa no fundo do poco"]),
            ("Potiguar", "7-GMR-14-RN", "rfp.pdf", ["relatorio final com perda de circulacao parcial"]),
            ("Alagoas", "3-PIA-12-AL", "pasta.pdf", ["perda de circulacao total na formacao Muribeca", "o amanheccr do relatorio diario de perfuracao"])]:
        pasta = tmp_path / "ambiente_teste" / "bruto" / bacia / poco / "Pasta de Poco"
        pasta.mkdir(parents=True, exist_ok=True)
        doc = pymupdf.open()
        for t in paginas:
            doc.new_page().insert_text((72, 100), t, fontsize=11)
        doc.save(str(pasta / nome))
        rel = f"bruto/{bacia}/{poco}/Pasta de Poco/{nome}"
        api._projeto.salvar_texto(rel, md.processar_arquivo(str(pasta / nome), tessdata=str(tmp_path)))
        api._reindexar_documento(rel)
        feitos.append(rel)
    with api._banco.conexao() as c:
        c.execute("INSERT INTO pocos (id, campo, bacia) VALUES ('7-GMR-13-RN', 'GUAMARÉ', 'Potiguar'), "
                  "('7-GMR-14-RN', 'GUAMARÉ', 'Potiguar'), ('3-PIA-12-AL', 'PILAR', 'Alagoas')")
    return feitos


def test_documentos_por_tipo_ler_corrigir_e_buscar(janela):
    import test_tipos_documento as ttd
    p = janela.page
    abrir_projeto(janela)
    ttd.montar(janela.api)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 5")
    # reconhecer texto: a janela abre no tipo da lista, com nada marcado; ao marcar, o tempo aparece como aproximação
    p.click("[data-tipo=pasta_poco]")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 1")
    p.click("#btn-ocr")
    assert p.input_value("#ler-tipo-sel") == "pasta_poco"
    assert p.is_disabled("#btn-processar") and not p.is_checked("#ler-pastas input")
    p.check("#ler-pastas input")
    janela.esperar("document.getElementById('ler-tempo').textContent.includes('aproximação')")
    assert p.text_content("#btn-processar") == "Ler 1 documento"
    p.click("#ler-desmarcar")
    assert p.is_disabled("#btn-processar")
    p.keyboard.press("Escape")
    # formulários: leem na hora, sem o aviso do OCR
    p.click("[data-tipo=formulario]")
    assert p.text_content("#btn-ler-pendentes") == "Ler o pendente"
    p.click("#btn-ler-pendentes")
    janela.esperar("document.getElementById('ler-texto').textContent.includes('Nada por ler')")
    # busca só no tipo escolhido; o resultado diz o tipo
    p.select_option("#busca-escopo", "filtrados")
    p.fill("#busca", "circulacao")
    p.click("#btn-buscar")
    janela.esperar("document.querySelectorAll('#resultados button').length === 1")
    assert "Formulários da ANP" in p.text_content("#resultados")
    assert "de Formulários da ANP" in p.text_content("#busca-resumo")
    # não identificado: escolher o tipo muda o arquivo de grupo; dá para voltar
    p.click("[data-tipo=outro]")
    p.click("#lista-docs button")
    janela.esperar("document.getElementById('pg-tipo').value === 'outro'")
    p.select_option("#pg-tipo", "pag")
    janela.esperar("document.querySelector('[data-tipo=pag]').classList.contains('ativo')")
    assert "Escolhido por você" in p.text_content("#pg-tipo-origem")
    assert p.text_content("[data-tipo=pag] .contagem") == "1" and p.text_content("[data-tipo=outro] .contagem") == "0"
    p.click("#pg-tipo-auto")
    janela.esperar("document.querySelector('[data-tipo=outro]').classList.contains('ativo')")
    assert p.is_hidden("#pg-tipo-auto")
    assert not janela.erros_js, janela.erros_js


def _muitos_documentos(janela, n=80):
    """`n` poços, cada um com uma pasta de poço e um formulário, todos sem texto."""
    import pymupdf
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 100), "texto")
    conteudo = doc.tobytes()
    for i in range(n):
        for pasta, nome in (("Pasta de Poco", f"pasta_{i}.pdf"), ("Formularios", f"RFP_{i}.pdf")):
            destino = os.path.join(janela.api._projeto.pasta, "bruto", "Potiguar", f"1-TST-{i:03d}-RN", pasta)
            os.makedirs(destino, exist_ok=True)
            with open(os.path.join(destino, nome), "wb") as f:
                f.write(conteudo)


def test_documentos_nao_rolam_sozinhos(janela):
    """Escolher tipo, filtrar, agrupar ou atualizar redesenha a lista sem tirar a coluna do lugar."""
    p = janela.page
    abrir_projeto(janela)
    _muitos_documentos(janela)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('.tipo-doc').length > 3")
    coluna = "document.querySelector('#vista-docs > .lateral')"

    def rolagem():
        p.wait_for_timeout(600)              # a coluna descia com animação
        return p.evaluate(coluna + ".scrollTop")

    assert rolagem() == 0
    for tipo in ("pasta_poco", "formulario", ""):
        p.click(f".tipo-doc[data-tipo='{tipo}']")
        assert rolagem() == 0, tipo
    p.click("#btn-atualizar-docs")
    assert rolagem() == 0
    p.fill("#df-texto", "1-TST-0")
    assert rolagem() == 0
    p.select_option("#df-agrupar", "pasta")
    assert rolagem() == 0
    # no meio da lista, atualizar deixa a pessoa onde estava
    p.evaluate(coluna + ".scrollTop = 600")
    p.evaluate("carregarDocumentos()")
    assert rolagem() == 600
    # o poço que a pessoa fechou continua fechado
    p.click("#df-limpar")
    grupo = ".grupo-docs.bacia[data-chave='b:Potiguar']"
    p.click(f"{grupo} > summary")
    p.click(".tipo-doc[data-tipo='formulario']")
    assert not p.evaluate(f"document.querySelector(\"{grupo}\").open")
    assert not janela.erros_js, janela.erros_js


def test_reconhecer_texto_marcar_todos_avisa_quando_sao_muitos(janela):
    p = janela.page
    abrir_projeto(janela)
    _muitos_documentos(janela)
    pedidos = []
    janela.api.processar_documentos = lambda rels, segunda=True: pedidos.append(rels) or {"ok": True, "enfileirados": len(rels)}
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('.tipo-doc').length > 3")
    p.click(".tipo-doc[data-tipo='pasta_poco']")
    p.click("#btn-ocr")
    # poucos: marca direto
    p.fill("#ler-filtro", "1-TST-00")
    assert p.text_content("#ler-marcar") == "Marcar todos (10)"
    p.click("#ler-marcar")
    assert p.text_content("#btn-processar") == "Ler 10 documentos"
    # muitos: avisa; cancelar volta para a janela com o que já estava marcado
    p.fill("#ler-filtro", "")
    p.click("#ler-marcar")
    assert p.text_content("#dlg-titulo") == "São muitos documentos de uma vez"
    assert "80 documentos" in p.text_content("#dlg-corpo")
    p.click("#dlg-pe .btn.secundario")
    assert p.text_content("#btn-processar") == "Ler 10 documentos"
    p.click("#ler-marcar")
    p.click("#dlg-pe .btn:not(.secundario)")
    assert p.text_content("#btn-processar") == "Ler 80 documentos"
    janela.esperar("document.getElementById('ler-tempo').textContent.startsWith('80 páginas')")
    p.click("#btn-processar")                         # já avisou ao marcar: não pergunta de novo
    janela.esperar("document.getElementById('dialogo').hidden")
    assert len(pedidos) == 1 and len(pedidos[0]) == 80
    # ler os pendentes de uma vez: avisa, e dá para não mostrar de novo
    assert p.text_content("#btn-ler-pendentes") == "Ler os 80 pendentes"
    p.click("#btn-ler-pendentes")
    assert p.text_content("#dlg-titulo") == "São muitos documentos de uma vez" and len(pedidos) == 1
    p.check("#aviso-nao-mostrar")
    p.click("#dlg-pe .btn:not(.secundario)")
    janela.esperar("prefs.avisos_vistos.ocr_muitos === true")
    p.click("#btn-ler-pendentes")
    janela.esperar("document.getElementById('dialogo').hidden")
    assert [len(x) for x in pedidos] == [80, 80, 80]
    # os formulários têm texto próprio: não contam como muitos
    p.evaluate("prefs.avisos_vistos = {ocr: true}")
    p.click(".tipo-doc[data-tipo='formulario']")
    p.click("#btn-ler-pendentes")
    assert p.is_hidden("#dialogo")
    assert not janela.erros_js, janela.erros_js


def test_meus_arquivos_botoes_cabem_na_tela(janela):
    p = janela.page
    abrir_projeto(janela)
    _muitos_documentos(janela, 2)
    for largura, fonte in ((960, "M"), (1100, "M"), (1280, "M"), (1400, "M"), (1366, "G")):
        p.set_viewport_size({"width": largura, "height": 760})
        p.evaluate("(f) => { document.documentElement.dataset.fonte = f; }", fonte)
        ir(p, "dados", "baixados")
        janela.esperar("document.querySelectorAll('#ab-lista .ab-acoes').length === 4")
        assert p.evaluate("(c => c.scrollWidth - c.clientWidth)(document.getElementById('ab-lista'))") <= 0, (largura, fonte)
    assert not janela.erros_js, janela.erros_js


def test_lista_agrupada_filtro_e_busca_no_escopo(janela, tmp_path):
    p = janela.page
    abrir_projeto(janela)
    rels = _docs_de_teste(janela, tmp_path)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 3")
    # agrupado por bacia › poço, com o campo do cadastro
    assert p.locator(".grupo-docs.bacia").count() == 2
    assert "GUAMARÉ" in p.text_content(".grupo-docs.poco[data-chave='p:Potiguar/7-GMR-13-RN'] summary")
    p.select_option("#df-campo", "GUAMARÉ")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 2")
    assert "2 de 3" in p.text_content("#df-resumo")
    # buscar só nos documentos do filtro
    p.select_option("#busca-escopo", "filtrados")
    p.fill("#busca", "circulacao")
    p.click("#btn-buscar")
    janela.esperar("document.querySelectorAll('#resultados button').length === 3")
    assert "do filtro" in p.text_content("#busca-resumo")
    # andar pelos achados de documento em documento
    p.click("#resultados button >> nth=0")
    janela.esperar("document.getElementById('ac-num').textContent.includes('achado 1 de 3')")
    p.click("#ac-prox")
    janela.esperar("document.getElementById('ac-num').textContent.includes('achado 2 de 3')")
    assert "ativo" in p.get_attribute("#resultados button >> nth=1", "class")
    p.keyboard.press("F3")
    janela.esperar("document.getElementById('ac-num').textContent.includes('achado 3 de 3')")
    assert p.is_disabled("#ac-prox")
    # só no documento aberto: em ordem de página
    p.click("#df-limpar")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 3")
    p.click(f"#lista-docs button[data-rel='{rels[0]}']")
    janela.esperar("document.getElementById('pg-num').textContent.includes('de 3')")
    # 1.6.0: com a página aberta, a busca fica escondida; o botão Busca a traz por cima
    assert not p.is_visible("#busca")
    p.click("#pg-busca")
    p.select_option("#busca-escopo", "este")
    p.click("#btn-buscar")
    janela.esperar("document.querySelectorAll('#resultados button').length === 2")
    assert [p.text_content(f"#resultados button >> nth={i} >> .r-cab") .split("pág ")[1][:1] for i in range(2)] == ["1", "3"]
    # pular para a página
    p.fill("#pg-ir", "2")
    p.press("#pg-ir", "Enter")
    janela.esperar("document.getElementById('pg-num').textContent === 'pág 2 de 3'")
    assert "não está entre eles" in p.text_content("#ac-termo")
    assert not janela.erros_js, janela.erros_js


def test_editar_texto_da_pagina_e_possiveis_erros(janela, tmp_path):
    p = janela.page
    abrir_projeto(janela)
    rels = _docs_de_teste(janela, tmp_path)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 3")
    p.evaluate(f"abrirPagina({rels[2]!r}, 2, '')")
    janela.esperar("document.getElementById('pg-num').textContent === 'pág 2 de 2'")
    # possível erro com sugestão: abre o editor de correção já preenchido
    assert p.is_visible("#pg-erros-box")
    p.click("#pg-erros-box summary")
    p.locator(".chip-erro", has_text="amanheccr").click()
    assert p.is_visible("#editor") and p.input_value("#ed-para") == "amanhecer"
    assert p.locator("#ed-sugestoes .chip-busca").count() >= 1
    p.click("#ed-fechar")
    # como o OCR leu × texto arrumado
    p.click("#pg-ver-ocr")
    assert "ocr" in p.get_attribute("#pg-texto", "class") and p.is_hidden("#pg-erros-box")
    p.click("#pg-ver-final")
    # editar e salvar: vale na página e na busca
    p.click("#pg-editar")
    assert p.is_visible("#pg-edicao") and "amanheccr" in p.input_value("#pg-edicao-texto")
    p.fill("#pg-edicao-texto", "O amanhecer do relatório.\n\nSegundo parágrafo com testemunhagem.")
    p.click("#pg-ant")                                       # não sai com edição por salvar
    assert p.is_visible("#pg-edicao-msg") and "Salve ou cancele" in p.text_content("#pg-edicao-msg")
    p.click("#pg-edicao-salvar")
    janela.esperar("document.getElementById('pg-modo').textContent === 'revisado'")
    assert "Segundo parágrafo" in p.inner_text("#pg-texto")
    assert p.is_hidden("#pg-erros-box")
    assert "1 revisada" in p.text_content(f"#lista-docs button[data-rel='{rels[2]}']")
    p.click("#pg-busca")
    p.fill("#busca", "testemunhagem")
    p.select_option("#busca-escopo", "todos")
    p.click("#btn-buscar")
    janela.esperar("document.querySelectorAll('#resultados button').length === 1")
    p.keyboard.press("Escape")                               # Esc fecha só a busca por cima
    assert not p.is_visible("#busca") and p.is_visible("#painel-pagina")
    # voltar ao texto automático: dois cliques
    p.click("#pg-editar")
    p.click("#pg-edicao-auto")
    assert "Confirmar" in p.text_content("#pg-edicao-auto")
    p.click("#pg-edicao-auto")
    janela.esperar("document.getElementById('pg-modo').textContent !== 'revisado'")
    assert "amanheccr" in p.inner_text("#pg-texto")
    assert not janela.erros_js, janela.erros_js


def test_transcrever_trecho_de_texto_livre(janela, tmp_path):
    p = janela.page
    abrir_projeto(janela)
    rels = _docs_de_teste(janela, tmp_path)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 3")
    p.evaluate(f"abrirPagina({rels[0]!r}, 1, '')")
    janela.esperar("document.getElementById('pg-num').textContent === 'pág 1 de 3'")
    p.click("#pg-aba-dados")
    p.select_option("#tr-tipo", "trecho")
    assert p.is_visible("#tr-trecho") and p.is_hidden("#tr-valor")
    p.evaluate("sugerirDoOCR([0, 0, 1, 0.2])")
    janela.esperar("document.getElementById('tr-trecho').value.includes('circulacao')")
    p.fill("#tr-nome", "Perda de circulação")
    p.fill("#tr-trecho", "perda de circulacao\nna fase de 12 1/4 pol")
    p.click("#tr-form button[type=submit]")
    janela.esperar("document.querySelectorAll('#tr-lista td.trecho').length === 1")
    f = janela.api._banco.fatos(fonte_rel=rels[0], pagina=1)[0]
    assert f["tipo"] == "trecho" and f["observacao"] == "perda de circulacao\nna fase de 12 1/4 pol"
    assert not janela.erros_js, janela.erros_js


def test_intervalo_alvo_com_o_que_o_documento_diz(janela, tmp_path):
    """Grupo, formação, espessura, porosidade, Swm e fluido: a caixa preenche o campo com o cursor."""
    p = janela.page
    abrir_projeto(janela)
    rels = _docs_de_teste(janela, tmp_path)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 3")
    p.evaluate(f"abrirPagina({rels[0]!r}, 1, '')")
    janela.esperar("document.getElementById('pg-num').textContent === 'pág 1 de 3'")
    janela.esperar("document.getElementById('pg-img').complete && document.getElementById('pg-img').naturalWidth > 0")
    p.click("#pg-aba-dados")
    assert not p.is_visible("#tr-detalhes")
    p.select_option("#tr-tipo", "intervalo_alvo")
    assert p.locator("#tr-detalhes input:visible").count() == 6
    p.fill("#tr-nome", "Reservatório A")
    p.fill("#tr-topo", "1000")
    p.fill("#tr-base", "1020")
    # duas caixas na imagem, cada uma com o cursor no seu campo
    p.evaluate("tr.palavras = [[0.10, 0.10, 0.20, 0.12, 'PHIE'], [0.22, 0.10, 0.30, 0.12, '21,5'], "
               "[0.40, 0.20, 0.50, 0.22, 'Sergi']]")
    p.locator("#painel-pagina").evaluate("e => e.scrollTop = 0")

    def caixa(x0, y0, x1, y1):
        img = p.locator("#pg-img").bounding_box()
        p.mouse.move(img["x"] + img["width"] * x0, img["y"] + img["height"] * y0)
        p.mouse.down()
        p.mouse.move(img["x"] + img["width"] * x1, img["y"] + img["height"] * y1)
        p.mouse.up()

    p.evaluate("document.getElementById('tr-det-porosidade').focus({ preventScroll: true })")
    caixa(0.09, 0.09, 0.31, 0.13)
    assert p.input_value("#tr-det-porosidade") == "21,5"
    p.evaluate("document.getElementById('tr-det-formacao').focus({ preventScroll: true })")
    caixa(0.39, 0.19, 0.51, 0.23)
    assert p.input_value("#tr-det-formacao") == "Sergi" and p.input_value("#tr-nome") == "Reservatório A"
    assert p.input_value("#tr-topo") == "1000" and p.input_value("#tr-det-porosidade") == "21,5"
    # fração em vez de porcentagem: explica e não guarda
    p.fill("#tr-det-swm", "0,35")
    p.click("#tr-form button[type=submit]")
    janela.esperar("document.getElementById('status').textContent.includes('digite 35')")
    assert janela.api._banco.fatos() == []
    p.fill("#tr-det-swm", "35")
    p.fill("#tr-det-fluido", "Óleo")
    p.click("#tr-form button[type=submit]")
    janela.esperar("document.getElementById('tr-n').textContent === '1'")
    f = janela.api._banco.fatos()[0]
    assert f["detalhes"] == {"formacao": "Sergi", "porosidade_pct": 21.5, "swm_pct": 35.0, "fluido": "Óleo"}
    assert f["caixa"][0] < 0.1 and f["caixa"][2] > 0.5 and f["caixa"][1] < 0.1 and f["caixa"][3] > 0.22
    assert "Porosidade efetiva: 21,5% · Swm: 35%" in p.text_content("#tr-lista .fato-detalhes")
    assert p.input_value("#tr-det-swm") == ""                     # limpa para o próximo
    # na avaliação de formação, ao lado do intervalo
    av = p.evaluate("(f) => caixaIntervalo(f, false).textContent", f)
    assert "documento: Formação: Sergi" in av and "Swm: 35%" in av
    # editar por outro caminho (sem os campos) não apaga o que já estava guardado
    r = janela.api._salvar_fato({"id": f["id"], "tipo": "intervalo_alvo", "poco": f["poco_id"], "nome": "B",
                                 "prof_topo": "1000", "prof_base": "1020"})
    assert r["nome"] == "B" and r["detalhes"] == f["detalhes"]
    p.select_option("#tr-tipo", "topo_formacao")
    assert not p.is_visible("#tr-detalhes")
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.32: bloco 3D
def test_bloco_aparencia_dos_pocos_vale_na_hora(janela, tmp_path):
    import numpy as np
    from test_bloco import _avaliacao
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    ex = str(tmp_path / "ambiente_teste" / "execucoes")
    pocos = [("1-AA-1-RN", -5.00, -37.00), ("1-AA-2-RN", -5.00, -36.96), ("1-AA-3-RN", -5.04, -37.00),
             ("1-AA-4-RN", -5.04, -36.96), ("1-AA-5-RN", -5.02, -36.98)]
    for pid, la, lo in pocos:
        leste = (lo + 37.00) * 111.0
        poco(b, pid, la, lo, 50.0, [("F", "JANDAI", 20, 300 + 10 * leste), ("F", "ACU", 300 + 10 * leste, 700)],
             prof_final=900)
        prof = np.arange(320, 700, 0.5)
        _avaliacao(ex, pid, f"avaliacao_{pid}_1", prof, (prof > 400).astype(float), (prof > 500).astype(float),
                   [{"nome": "Açu", "topo": 320, "base": 700, "hpv_m": 3.0, "net_pay_m": 20.0,
                     "ntg": 0.6, "phi_media_pay": 0.2, "sw_media_pay": 0.35}])
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    # ordem da receita (0.59): poços → método → unidades e grade, e Montar no pé
    passos = p.evaluate("[...document.querySelectorAll('#vista-bloco details.passo > summary')].map(h => h.textContent.trim())")
    assert [x[:1] for x in passos[:3]] == ["1", "2", "3"] and passos[0].startswith("1Poços")
    assert p.evaluate("document.getElementById('bl-receita').lastElementChild.querySelector('#bl-montar') !== null")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    p.click("#bl-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 30)
    assert p.evaluate("window.BlocoVisor.estado().marcadores") == 5
    # marcador, cores da trilha e legenda mudam sem montar de novo
    p.click("#bl-aparencia summary")
    p.select_option("#bl-ap-forma", "cubo")
    janela.esperar("window.BlocoVisor.estado().forma === 'cubo'")
    assert p.evaluate("window.BlocoVisor.estado().superficies") == 2           # mesmo bloco
    assert p.locator("#bl-ap-cores input[type=color]").count() >= 2
    p.locator("#bl-ap-cores input[type=color]").first.evaluate(
        "e => { e.value = '#ff0000'; e.dispatchEvent(new Event('input')); }")
    p.select_option("#bl-ap-forma", "nenhum")
    janela.esperar("window.BlocoVisor.estado().marcadores === 0")
    p.uncheck("#bl-ap-legenda")
    assert p.locator(".bl-leg-trilha").is_hidden()
    # a escolha fica guardada nas preferências
    janela.esperar("bl.aparencia && bl.aparencia.marcador.forma === 'nenhum'")
    for _ in range(50):
        p.wait_for_timeout(100)                 # a gravação é adiada 0,4 s (várias mudanças seguidas = uma)
        ap = janela.api._preferencias().ler().get("bloco", {}).get("aparencia", {})
        if ap.get("legenda") is False:
            break
    assert ap["marcador"]["forma"] == "nenhum" and ap["legenda"] is False
    assert "#ff0000" in ap["trilha"]["cores"].values()
    # no bloco fechado, os poços ficam por cima (aparecem dentro do bloco)
    p.click("[data-modo3d='fechado']")
    assert p.evaluate("window.BlocoVisor.estado().porCima") is True
    p.select_option("#bl-ap-porcima", "nunca")
    assert p.evaluate("window.BlocoVisor.estado().porCima") is False
    # a trilha escolhida continua ao montar de novo
    p.select_option("#bl-trilha", "nenhuma")
    janela.esperar("window.BlocoVisor.estado().trilhas === 0")
    antes = p.evaluate("bl.ultimo")
    aba_bloco(p, "montar")
    p.click("#bl-montar")
    janela.esperar(f"bl.ultimo && bl.ultimo !== '{antes}'", 30)
    assert p.input_value("#bl-trilha") == "nenhuma"
    aba_bloco(p, "validar")
    p.click("#bl-explica summary")
    assert "erro = previsto − AGP" in p.text_content("#bl-explica")
    # a figura usa a mesma aparência
    aba_bloco(p, "exportar")
    p.click("[data-figura='svg']")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('_figura.svg')", 30)
    svg = next((tmp_path / "ambiente_teste" / "exportacoes" / "blocos").glob("*_figura.svg")).read_text("utf-8")
    assert "poço (cabeça)" not in svg
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.33: perfis e modo escuro
def test_perfis_busca_sugestao_cabecalho_e_faixa(janela, tmp_path):
    from test_perfis import las_exemplo
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-GMR-13-RN" / "Perfis"
    pasta.mkdir(parents=True)
    las_exemplo(pasta / "7gmr13.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 1")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('#pf-trilhas canvas:not(#pf-nav)').length === 3", 30)
    # cabeçalhos da mesma altura: as trilhas começam todas na mesma linha
    alturas = p.evaluate("[...document.querySelectorAll('.pf-cab-trilha')].map(c => c.offsetHeight)")
    assert len(set(alturas)) == 1
    topos = p.evaluate("[...document.querySelectorAll('#pf-trilhas canvas:not(#pf-nav)')].map(c => Math.round(c.getBoundingClientRect().top))")
    assert len(set(topos)) == 1
    # buscar curva por descrição da família
    p.fill("#pf-busca", "resistividade")
    janela.esperar("document.querySelectorAll('#pf-curvas li').length === 1")
    assert "ILD" in p.text_content("#pf-curvas") and "1 curva(s)" in p.text_content("#pf-busca-n")
    p.fill("#pf-busca", "nada disso")
    janela.esperar("document.querySelectorAll('#pf-curvas li').length === 0")
    assert "Nenhuma curva" in p.text_content("#pf-busca-n")
    # sugerir para um objetivo
    p.select_option("#pf-objetivo", "saturacao")
    janela.esperar("!document.getElementById('pf-sugestao').hidden")
    assert "Archie" in p.text_content("#pf-sugestao") and "não tem" in p.text_content("#pf-sugestao")
    assert p.evaluate("pf.selecao.map(s => s.mnemonico)") == ["ILD", "GR"]
    assert p.input_value("#pf-busca") == ""
    # arrastar: a faixa aparece com as profundidades enquanto arrasta
    janela.esperar("document.querySelectorAll('#pf-trilhas canvas:not(#pf-nav)').length === 3", 30)
    cv = p.locator("#pf-trilhas canvas:not(#pf-nav)").nth(1)
    caixa = cv.bounding_box()
    p.mouse.move(caixa["x"] + 30, caixa["y"] + 100)
    p.mouse.down()
    p.mouse.move(caixa["x"] + 30, caixa["y"] + 180)
    assert p.is_visible("#pf-faixa-sel") and " m" in p.text_content("#pf-faixa-sel")
    p.mouse.up()
    # 1.5: o trecho fica marcado, com o que fazer com ele
    assert p.is_visible("#pf-faixa-sel") and p.is_visible("#pf-acoes-faixa")
    assert not p.input_value("#pf-int-topo")
    p.click("#pf-acoes-faixa >> text=Salvar como intervalo ou topo…")
    assert p.is_hidden("#pf-faixa-sel") and p.input_value("#pf-int-topo") and p.input_value("#pf-int-base")
    assert not janela.erros_js, janela.erros_js


def test_modo_escuro_texto_escuro_nas_figuras(janela, tmp_path):
    p = janela.page
    abrir_projeto(janela)
    p.evaluate("document.documentElement.dataset.tema = 'escuro'")
    cor = lambda sel: p.evaluate(f"getComputedStyle(document.querySelector('{sel}')).color")
    claro = "rgb(28, 34, 39)"                                   # --tinta do papel
    assert cor(".mapa-legenda") == claro
    assert p.evaluate("getComputedStyle(document.body).color") != claro       # fora das figuras, o tema escuro
    for sel in ("#bl-visor", "#sec-figura", "#pf-trilhas", "#pg-quadro"):
        assert cor(sel) == claro, sel


# ---------------------------------------------------------------- 0.34: mapa e seção
def test_mapa_legenda_destaque_producao_e_secao_pela_linha(janela):
    from test_pocos import csv_exemplo
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    b = janela.api._banco
    for pid, lon in [("1-OES-1-RN", -36.80), ("1-MEI-1-RN", -36.75), ("1-LES-1-RN", -36.70)]:
        poco(b, pid, -5.30, lon, 40.0, [("F", "JANDAI", 10, 300), ("F", "ACU", 300, 700)], prof_final=900)
    p.click("#aba-mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('poço')")
    p.select_option("#f-bacia", "")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('6 poço')")
    assert p.evaluate("camadaPocos.getLayers().length") == 6
    # legenda: um clique esconde a categoria; a lista diz quantos ficaram escondidos
    assert "(6)" in p.text_content("#legenda-mapa [data-cat='cad']")
    p.click("#legenda-mapa [data-cat='cad']")
    janela.esperar("camadaPocos.getLayers().length === 0")
    assert "desligado" in p.get_attribute("#legenda-mapa [data-cat='cad']", "class")
    assert "escondido" in p.text_content("#lista-mapa")
    p.click("#legenda-mapa [data-cat='cad']")
    janela.esperar("camadaPocos.getLayers().length === 6")
    # destacar poços
    p.fill("#dq-poco", "1-OES-1-RN, 1-NAO-9-XX")
    p.click("#dq-form button[type=submit]")
    janela.esperar("camadaDestaques.getLayers().length === 1")
    assert "1-OES-1-RN" in p.text_content("#dq-chips") and "1-NAO-9-XX" in janela.status()
    # ficha: produção (campo ainda não baixado → atalho para Dados › Produção)
    p.evaluate("abrirFicha('1-OES-1-RN')")
    janela.esperar("document.getElementById('fi-baixar-producao') !== null")
    p.click("#fi-fechar")
    # seção por uma linha desenhada no mapa
    p.click("#btn-mapa-linha")
    assert p.is_visible("#mapa-linha")
    p.evaluate("mapa.fire('click', {latlng: L.latLng(-5.30, -36.81)}); mapa.fire('click', {latlng: L.latLng(-5.30, -36.69)})")
    p.click("#ml-concluir")
    janela.esperar("document.getElementById('ml-resumo').textContent.includes('3 poço')")
    assert p.locator("#ml-lista li").count() == 3 and not p.is_disabled("#ml-abrir")
    p.click("#ml-abrir")
    janela.esperar("!document.getElementById('sec-painel').hidden", 30)
    assert p.evaluate("sec.pocos") == ["1-OES-1-RN", "1-MEI-1-RN", "1-LES-1-RN"]
    assert "linha desenhada no mapa" in p.text_content("#sec-corredor-res")
    assert not janela.erros_js, janela.erros_js


def test_comunidade_painel_biblioteca_compartilhar_comparar_e_refazer(janela, tmp_path):
    from interface_util import foto
    from test_avaliacao import las_reservatorio
    p = janela.page
    abrir_projeto(janela)
    api = janela.api
    api.definir_autor("Ruan da Silva Nobre", "UFAL")
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-TST-1-RN" / "Perfil Convencional"
    pasta.mkdir(parents=True)
    las_reservatorio(pasta / "tst.las")
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    rel = "bruto/Potiguar/7-TST-1-RN/Perfil Convencional/tst.las"
    assert api.inventariar_perfil(rel)["ok"]
    assert api.salvar_intervalo(rel, {"tipo": "intervalo_alvo", "nome": "Açu", "prof_topo": "1005",
                                      "prof_base": "1035"})["ok"]
    # aba Perfis: calcular e compartilhar
    p.click("#aba-perfis")
    janela.esperar("document.querySelector('#lista-perfis button')")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('.av-curva').length === 8")
    p.fill("#av-gr_limpo", "30")
    p.fill("#av-gr_argila", "120")
    p.click("#av-calcular")
    janela.esperar("!document.getElementById('av-acoes').hidden")
    assert p.is_hidden("#av-compartilhada")
    p.click("#av-compartilhar")
    p.fill("#av-form-compart input", "Açu com Archie, Rw 0,05")
    p.fill("#av-form-compart textarea", "Rw estimado da lama do AGP.")
    p.click("#av-form-compart .btn:not(.secundario)")
    janela.esperar("!document.getElementById('av-compartilhada').hidden")
    assert "Editar" in p.text_content("#av-compartilhar")
    p.locator("#av-acoes").scroll_into_view_if_needed()
    foto(janela, "com_1_perfis_compartilhada")
    # uma segunda avaliação, com outro Rw, fica sem compartilhar
    p.fill("#av-rw", "0,02")
    p.click("#av-calcular")
    janela.esperar("document.getElementById('av-compartilhada').hidden")
    # Comunidade › Biblioteca
    ir(p, "comunidade")
    p.click(".sub-nav [data-com='biblioteca']")
    janela.esperar("document.querySelectorAll('#bib-lista .bib-item').length === 1")
    assert "Açu com Archie" in p.text_content("#bib-lista") and "7-TST-1-RN" in p.text_content("#bib-lista")
    assert p.is_visible("#bib-nao") and p.locator("#bib-nao-lista .bib-item").count() == 1
    p.click("#bib-lista .bib-item .bib-marca")
    p.click("#bib-nao-lista .bib-marca")
    assert not p.is_disabled("#bib-comparar")
    p.click("#bib-comparar")
    janela.esperar("!document.getElementById('bib-comparacao').hidden")
    comp = p.text_content("#bib-comparacao")
    assert "Diferem em: Rw" in comp and "não compartilhada" in comp
    assert p.locator("#bib-comparacao tr.difere").count() >= 1
    foto(janela, "com_2_comparacao")
    # detalhe e "refazer"
    p.click("#bib-lista .bib-item strong")
    janela.esperar("document.getElementById('bib-detalhe').textContent.includes('Rw estimado')")
    assert "mesmo hash" in p.text_content("#bib-detalhe")
    p.locator("#bib-detalhe").scroll_into_view_if_needed()
    foto(janela, "com_3_biblioteca_detalhe")
    p.click("#bib-detalhe >> text=Refazer nos Perfis")
    janela.esperar("!document.getElementById('av-bib-refazer').hidden")
    assert "Ruan da Silva Nobre" in p.text_content("#av-bib-refazer")
    assert p.evaluate("[...document.querySelectorAll('.av-int:checked')].map(c => c.value)")[0].startswith("bib:")
    assert p.input_value("#av-rw") == "0,05"
    p.click("#av-calcular")
    janela.esperar("!document.getElementById('av-comparar-bib').hidden")
    p.locator("#pf-av").scroll_into_view_if_needed()
    foto(janela, "com_4_refazer")
    # Painel
    ir(p, "comunidade")
    p.click(".sub-nav [data-com='painel']")
    janela.esperar("document.querySelectorAll('#pn-kpis .pn-kpi').length === 8")
    assert "Ruan da Silva Nobre" in p.text_content("#pn-contrib")
    assert "1" in p.text_content("#pn-kpis [data-ind='interpretacoes'] strong")
    assert "Têm perfil e nenhum topo" in p.text_content("#pn-ajudar")
    assert p.locator("#pn-atividade svg rect").count() >= 1
    foto(janela, "com_5_painel")
    # Contribuir conta a interpretação; a sub-aba fica lembrada
    p.click(".sub-nav [data-com='contribuir']")
    janela.esperar("document.getElementById('com-local').textContent.includes('interpretação')")
    assert "1 interpretação" in p.text_content("#com-local")
    assert not janela.erros_js, janela.erros_js


def test_referencia_do_gr_na_avaliacao_e_selo_do_download(janela, tmp_path):
    """0.36: onde procurar o GR limpo e o da argila (linhas no GR) e o selo que não saía de "baixando"."""
    from test_avaliacao import las_reservatorio
    p = janela.page
    abrir_projeto(janela)
    api = janela.api
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-TST-1-RN" / "Perfil Convencional"
    pasta.mkdir(parents=True)
    las_reservatorio(pasta / "tst.las")
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    rel = "bruto/Potiguar/7-TST-1-RN/Perfil Convencional/tst.las"
    assert api.salvar_intervalo(rel, {"tipo": "intervalo_alvo", "nome": "Arenito", "prof_topo": "1012",
                                      "prof_base": "1018"})["ok"]
    p.click("#aba-perfis")
    janela.esperar("document.querySelector('#lista-perfis button')")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('.av-curva').length === 8", 30)
    assert p.input_value("#av-gr_referencia") == "arquivo" and p.is_hidden("#av-gr-janela")
    p.select_option("#av-gr_referencia", "janela")
    assert not p.is_hidden("#av-gr-janela")
    p.fill("#av-gr_ref_topo", "1005")
    p.fill("#av-gr_ref_base", "1025")
    p.click("#av-calcular")
    janela.esperar("document.querySelector('#av-resultado table') !== null", 30)
    texto = p.text_content("#av-resultado")
    assert "GR limpo 30 API" in texto and "GR da argila 120 API" in texto and "1005,0–1025,0 m" in texto
    assert p.evaluate("pf.grRef.limpo") == 30 and p.evaluate("pf.grRef.topo") == 1005
    # só o intervalo de arenito: sem folhelho na janela, o cálculo explica por quê
    p.select_option("#av-gr_referencia", "intervalos")
    p.click("#av-calcular")
    janela.esperar("historicoStatus.some((m) => m.texto.includes('precisa ser maior'))")
    # selo do download: "baixando" vira "baixado" quando o motor avisa o fim
    p.evaluate("""() => {
      const li = document.createElement('li'), cb = document.createElement('input'), selo = document.createElement('span');
      cb.type = 'checkbox'; li.append(cb, selo); document.body.appendChild(li);
      arquivosGaveta.set('/POCO/x/tst.las', { no: { nome: 'tst.las', tamanho: 10 }, cb, linha: li, selo });
      window.__item = arquivosGaveta.get('/POCO/x/tst.las'); }""")
    api._emitir_download({"tipo": "inicio", "caminho": "/POCO/x/tst.las", "nome": "tst.las", "poco": "7-TST-1-RN",
                          "indice": 1, "total": 1, "tamanho": 10})
    janela.esperar("__item.selo.textContent === 'baixando'")
    api._emitir_download({"tipo": "fim", "caminho": "/POCO/x/tst.las", "status": "baixado", "bytes": 10,
                          "bacia": "Potiguar", "poco": "7-TST-1-RN", "arquivo_local": str(pasta / "tst.las")})
    janela.esperar("__item.selo.textContent === 'baixado'")
    assert p.evaluate("__item.no.tipo") == "perfil" and p.evaluate("__item.cb.disabled")
    assert not janela.erros_js, janela.erros_js


def test_formularios_da_anp_na_ficha_nos_perfis_e_na_avaliacao(janela, tmp_path):
    """0.37: RFP, RFCP e Perfuração lidos ao abrir o projeto aparecem na ficha, viram intervalos
    candidatos e referência de temperatura/fluido na avaliação."""
    import rfp_util as u
    from interface_util import foto
    from test_avaliacao import las_reservatorio
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-SIAPP-1-RN" / "Pasta de Poco"
    pasta.mkdir(parents=True)
    for k, nome in enumerate(("RFP", "RFCP", "Perfuracao"), 1):
        u.gerar(str(pasta / f"1-SIAPP-1-RN_CDPE_{k}_{nome}.pdf"), getattr(u, nome.upper()))
    perfis = pasta.parent / "Perfil Convencional"
    perfis.mkdir()
    las_reservatorio(perfis / "siapp.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.evaluate("abrirFicha('1-SIAPP-1-RN')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('Formulários da ANP')")
    corpo = p.text_content("#fi-dados-poco")
    assert "Relatório Final de Poço" in corpo and "Relatório Final de Completação" in corpo
    assert "Prof. final (sondador)1.850 m" in corpo and "FM JANDAÍRA" in corpo
    assert "FM AÇU780801,5-689,3+21,5" in corpo                       # prevista × constatada
    assert "141,7 kgf/cm² (2.015 psi)" in corpo and "158 °F (70 °C)" in corpo
    assert "canhoneado1.396–1.401FM. AÇUHSD · 6 tiros/pé" in corpo and "CATIÔNICO9,6" in corpo
    assert "Sigla do Poço na base do E&P: 1-ABC-1-RN" in corpo
    p.click("#aba-mapa")
    abrir_partes(p)
    p.locator("#fi-s-dados-poco h3").scroll_into_view_if_needed()
    foto(janela, "dp_1_ficha")
    p.locator("#fi-dados-poco .dp-bloco").first.scroll_into_view_if_needed()
    foto(janela, "dp_1b_ficha_tabelas")
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length >= 1")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('.av-int').length >= 3", 30)
    ints = p.text_content("#av-intervalos")
    assert "Dos formulários da ANP" in ints and "Canhoneado · FM. AÇU · 1.396–1.401 m" in ints
    assert "Teste TFR · ÓLEO" in ints
    lama = p.text_content("#av-lama")
    assert "No RFP: 80 °F lida a 0 m (origem P) · 158 °F extrapolada a 1.850 m (perfilagem final)" in lama
    assert "fase 2 (12 1/4\") catiônico 9,6 lb/gal até 1.850 m" in lama
    assert p.evaluate("pf.form.canhoneados.length") == 1 and p.evaluate("pf.form.topos.length") == 4
    foto(janela, "dp_2_avaliacao")
    assert not janela.erros_js, janela.erros_js


def test_pressoes_gradiente_contato_e_tfr_na_ficha(janela, tmp_path):
    """0.38: pontos do teste a cabo, do RFP e do TFR no gráfico; gradiente de dois grupos com o
    contato; curva da estação e do manômetro; relatório do TFR."""
    import pressoes_util as pu
    import rfp_util as u
    from interface_util import foto
    from test_pressoes import _wft
    p = janela.page
    abrir_projeto(janela)
    base = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-SIAPP-1-RN"
    (base / "Pasta de Poco").mkdir(parents=True)
    u.gerar(str(base / "Pasta de Poco" / "1-SIAPP-1-RN_CDPE_7_RFP.pdf"), u.RFP)
    u.gerar(str(base / "Pasta de Poco" / "1-SIAPP-1-RN_CDPE_3_ND_1.pdf"), u.ND)
    (base / "Teste de Formacao").mkdir()
    (base / "Teste de Formacao" / "1SIAPP1RN_TFR.zip").write_bytes(pu.tfr_zip())
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    _wft(janela.api._banco, "bruto/Potiguar/1-SIAPP-1-RN/Teste de Formacao a Cabo/1-siapp-1-rn_sft.dlis")
    p.click("#aba-mapa")
    p.evaluate("abrirFicha('1-SIAPP-1-RN')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('Pressões × profundidade')")
    abrir_partes(p)
    assert p.locator(".dp-pressoes svg circle[fill]").count() == 4            # estações do teste a cabo
    corpo = p.text_content("#fi-dados-poco")
    assert "Teste de formação TFR-01 — relatório" in corpo and "525 mD" in corpo and "-1,5" in corpo
    assert "Relatório de Descoberta" in corpo and "Aguardando a perfilagem final." in corpo
    assert "Lama na perfilagem: 10 lb/gal (base agua)" in corpo
    sel = p.locator(".dp-tab-pressoes select")
    origens = p.locator(".dp-tab-pressoes tr td:nth-child(5)").all_text_contents()
    cabo = [i for i, o in enumerate(origens) if o == "teste a cabo"]
    for i in cabo[:2]:
        sel.nth(i).select_option("A")
    for i in cabo[2:]:
        sel.nth(i).select_option("B")
    p.click("text=Calcular gradiente")
    janela.esperar("document.querySelector('.dp-grad-res') && document.querySelector('.dp-grad-res').textContent.includes('Grupo B')")
    res = p.text_content(".dp-grad-res")
    assert "Grupo A:" in res and "compatível com" in res and "contato provável" in res
    assert p.locator(".dp-reta").count() == 2 and p.locator(".dp-contato").count() == 1
    p.locator(".dp-tab-pressoes button", has_text="curva").first.click()
    janela.esperar("document.querySelector('.dp-serie-box polyline') !== null")
    assert "estação 1 · 1500.0 m" in p.text_content(".dp-serie-box")
    p.locator("#fi-dados-poco .dp-pressoes svg").first.scroll_into_view_if_needed()
    foto(janela, "pr_1_gradiente")
    p.locator(".dp-tfr button", has_text="11111").click()
    janela.esperar("document.querySelector('.dp-tfr .dp-serie-box polyline') !== null")
    assert "manômetro 11111" in p.text_content(".dp-tfr .dp-serie-box")
    p.locator(".dp-tfr").scroll_into_view_if_needed()
    foto(janela, "pr_2_tfr")
    assert not janela.erros_js, janela.erros_js


def test_pvt_na_ficha(janela, tmp_path):
    """0.39: análise PVT (liberação diferencial e flash) na ficha do poço."""
    from interface_util import foto
    from test_pvt import diferencial, flash, xlsx
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-SIAPP-1-RN" / "Dados De Rochas e Fluidos" / "PVT"
    pasta.mkdir(parents=True)
    xlsx(str(pasta / "1-SIAPP-1-RN-PVT Liberação Diferencial .xlsx"), diferencial())
    xlsx(str(pasta / "1-SIAPP-1-RN-PVT Liberação Flash .xlsx"), flash())
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-mapa")
    p.evaluate("abrirFicha('1-SIAPP-1-RN')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('Análise PVT')")
    corpo = p.text_content("#fi-dados-poco")
    assert "Pressão de saturação120 kgf/cm² (117,7 bar, 1.707 psi)" in corpo
    assert "Bo 1,22 · Rs 70 m³/m³" in corpo and "31,2 °API" in corpo
    assert p.locator(".dp-pvt svg polyline").count() == 3 and p.locator(".dp-tab-pvt tr").count() == 7
    assert "Composição do fluido — liberação flash (6)" in corpo
    abrir_partes(p)
    p.locator(".dp-pvt").scroll_into_view_if_needed()
    foto(janela, "pvt_1_ficha")
    assert not janela.erros_js, janela.erros_js


def test_pag_na_ficha_e_litologia_da_calha_nos_perfis(janela, tmp_path):
    """0.40: PAG (curvas e descrição de calha) na ficha; sem AGP, a calha faz a trilha de litologia."""
    import test_pag as tp
    from interface_util import foto
    from test_avaliacao import las_reservatorio
    p = janela.page
    abrir_projeto(janela)
    raiz = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / tp.POCO
    pag_dir = raiz / "Perfil de Acompanhamento Geologico"
    pag_dir.mkdir(parents=True)
    tp.las_pag(pag_dir / f"{tp.POCO}_PAG_curvas.las")
    # descrição de calha no intervalo do perfil sintético (1000–1040 m)
    linhas = tp.linhas_dac()[:3] + [tp._linha(str(1000 + 3 * k), "ARN" if 4 <= k < 10 else "FLH", "100",
                                              formacao="Acu" if k >= 4 else "Jandaira") for k in range(14)]
    tp.xlsx(str(pag_dir / f"{tp.POCO}_PAG_DAC.xlsx"), linhas)
    (raiz / "Perfil Convencional").mkdir()
    las_reservatorio(raiz / "Perfil Convencional" / "siapp.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.evaluate(f"abrirFicha('{tp.POCO}')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('Gás na lama (PAG)')")
    corpo = p.text_content("#fi-dados-poco")
    assert "Topos pela descrição de calha (PAG)" in corpo and "Jandaira1.000" in corpo and "Acu1.0121.009" in corpo
    assert "100–1108.000" in corpo and "8,0 × o fundo" in corpo and "Salinidade da lama (PAG)" in corpo
    assert "Litologia da calha (PAG)" in corpo
    p.click("#aba-mapa")
    abrir_partes(p)
    p.locator("#fi-s-dados-poco h3").scroll_into_view_if_needed()
    foto(janela, "pag_1_ficha")
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length >= 2")
    p.locator("#lista-perfis button", has_text="siapp.las").click()
    janela.esperar("document.querySelectorAll('.pf-trilha-lito canvas').length == 1", 30)
    assert "Litol. (calha)" in p.text_content(".pf-trilha-lito")
    janela.esperar("!document.getElementById('pf-lito-legenda').hidden")
    assert "Litologia (calha)" in p.text_content("#pf-lito-legenda")
    janela.esperar("document.querySelectorAll('.av-int').length >= 1", 30)
    assert "Gás na lama · 8,0 × o fundo" in p.text_content("#av-intervalos")
    assert "Salinidade da lama (PAG): 150.000 ppm a 50 m · 200.000 ppm a 150 m" in p.text_content("#av-lama")
    foto(janela, "pag_2_perfis")
    assert not janela.erros_js, janela.erros_js


def test_perfil_processado_comparado_e_pesquisa_no_levantamento(janela, tmp_path):
    """0.41: com o perfil processado da operadora aberto, a avaliação mostra a comparação; o levantamento
    lista os poços com curvas interpretadas."""
    import test_operador as to
    from interface_util import foto
    from test_avaliacao import las_reservatorio
    p = janela.page
    abrir_projeto(janela)
    base = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / to.POCO
    (base / "Perfil Convencional").mkdir(parents=True)
    (base / "Perfil Digital Processado").mkdir()
    las_reservatorio(base / "Perfil Convencional" / "tst.las")
    to.las_operador(base / "Perfil Digital Processado" / "tst_adic.las")
    api = janela.api
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    assert api.inventariar_perfil(to.REL_OP)["ok"] and api.inventariar_perfil(to.REL)["ok"]
    api.salvar_intervalo(to.REL, {"tipo": "intervalo_alvo", "nome": "Açu", "prof_topo": "1010", "prof_base": "1020"})
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length >= 2")
    p.locator("#lista-perfis button", has_text="tst.las").first.click()
    janela.esperar("document.querySelectorAll('.av-curva').length === 8", 30)
    p.fill("#av-gr_limpo", "30")
    p.fill("#av-gr_argila", "120")
    p.fill("#av-rw", "0,05")
    p.click("#av-calcular")
    janela.esperar("document.querySelector('#av-operador table') !== null", 30)
    op = p.text_content("#av-operador")
    assert "Comparação com a interpretação da operadora" in op and "PHIE (tst_adic.las)" in op
    assert "0,21" in op and "0,1" in op
    p.locator("#av-operador").scroll_into_view_if_needed()
    foto(janela, "op_1_comparacao")
    # levantamento: a pesquisa dos poços com perfil processado
    to._acervo(api._banco)
    api._banco.definir_meta("mnemonicos_versao", "2")
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    ir(p, "dados", "levantamento")
    p.evaluate("desenharResumoLevantamento(Object.assign({bacia: 'Potiguar', pocos: 3, situacoes: {}, familias: {}}, "
               "{pocos_com_interpretacao: 2}))")
    p.click("#lv-processados")
    janela.esperar("document.querySelectorAll('.lv-processados tr').length === 3")
    assert "1-A-1-RN" in p.text_content(".lv-processados") and "PHIE, SW, VSH" in p.text_content(".lv-processados")
    assert not janela.erros_js, janela.erros_js


def test_checkshot_na_ficha_e_twt_nos_perfis(janela, tmp_path):
    """0.42: tabela tempo × profundidade do SEG-Y da sísmica de poço na ficha; TWT na leitura do mouse."""
    import test_checkshot as tc
    from interface_util import foto
    from test_avaliacao import las_reservatorio
    p = janela.page
    abrir_projeto(janela)
    raiz = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / tc.POCO
    (raiz / "Sismica de Poco").mkdir(parents=True)
    tc.vertical(str(raiz / "Sismica de Poco" / f"{tc.POCO}_asr-3_stack.sgy"))
    (raiz / "Perfil Convencional").mkdir()
    las_reservatorio(raiz / "Perfil Convencional" / "siapp.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.evaluate(f"abrirFicha('{tc.POCO}')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('tempo × profundidade (checkshot)')")
    corpo = p.text_content("#fi-dados-poco")
    assert "1.4001.4000,61.2002.3334.000" in corpo                         # MD, TVDSD, Tv, TWT, Vméd, Vint
    assert p.locator("#fi-dados-poco .dp-checkshot svg polyline").count() == 2
    p.click("#aba-mapa")
    abrir_partes(p)
    p.locator("#fi-dados-poco .dp-checkshot").scroll_into_view_if_needed()
    foto(janela, "ck_1_ficha")
    p.locator("#fi-dados-poco .dp-checkshot button", has_text="Exportar").click()
    janela.esperar("historicoStatus.some((m) => m.texto.includes('checkshot_tempo_profundidade.csv'))")
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length >= 1")
    p.click("#lista-perfis button")
    janela.esperar("pf.form && pf.form.checkshot && pf.form.checkshot.length === 3", 30)
    assert p.evaluate("Math.round(twtNaProf(1020))") == 1010 and p.evaluate("twtNaProf(50)") is None
    assert not janela.erros_js, janela.erros_js


def test_geoquimica_e_apelidos_com_origem_na_ficha(janela, tmp_path):
    """0.43: isótopos do gás na ficha, aviso do sinal duplo e de onde veio cada grafia do poço."""
    import test_geoquimica as tg
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / tg.PASTA
    pasta.mkdir(parents=True)
    tg.xml_geoquimica(str(pasta / "Envio de Resultados_ANP_d13C.xml"))
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.evaluate(f"abrirFicha('{tg.POCO}')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('isótopos de carbono do gás')")
    corpo = p.text_content("#fi-dados-poco")
    assert "-47,39-31,61-27,38gás termogênico; ordem normal" in corpo and "sinal duplo" in corpo
    assert "Geoquímica de rocha (2)" in corpo
    assert "(geoquímica)" in p.text_content("#fi-apelidos")
    assert not janela.erros_js, janela.erros_js


def test_dados_consolidados(janela, tmp_path):
    """0.44: Dados › Dados consolidados — o projeto e um poço, também a partir da ficha."""
    import rfp_util as u
    from interface_util import foto
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-SIAPP-1-RN" / "Pasta de Poco"
    pasta.mkdir(parents=True)
    u.gerar(str(pasta / "1-SIAPP-1-RN_CDPE_7_RFP.pdf"), u.RFP)
    u.gerar(str(pasta / "1-SIAPP-1-RN_CDPE_8_RFCP_1.pdf"), u.RFCP)
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    ir(p, "dados", "consolidado")
    janela.esperar("document.querySelectorAll('#co-resultado .co-tabela tr').length > 10")
    assert "RFP (topos constatados): 1 · 4" in p.text_content("#co-resultado")
    assert "Seção estratigráfica e bloco 3D: o topo efetivo" in p.text_content("#co-resultado")
    foto(janela, "co_1_projeto")
    p.fill("#co-poco", "1-ABC-1-RN")
    p.click("#co-ver")
    janela.esperar("document.getElementById('co-resultado').textContent.includes('Poço 1-SIAPP-1-RN')")
    assert "Canhoneados (RFCP)1.396–1.401FM. AÇU" in p.text_content("#co-resultado")
    foto(janela, "co_2_poco")
    # da ficha do poço
    p.evaluate("abrirFicha('1-SIAPP-1-RN')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('Formulários da ANP')")
    p.evaluate("limpar($('co-resultado'))")
    p.click("#aba-mapa")
    p.locator("#fi-corpo button", has_text="Dados consolidados").click()
    janela.esperar("document.getElementById('co-resultado').textContent.includes('Poço 1-SIAPP-1-RN')")
    assert p.is_visible("#co-resultado")
    assert not janela.erros_js, janela.erros_js


def test_topos_comparar_e_escolher_na_ficha(janela, tmp_path):
    """0.45: a ficha mostra o topo de cada fonte, a diferença e deixa escolher; a ordem do projeto se edita."""
    import rfp_util as u
    from interface_util import foto
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-SIAPP-1-RN" / "Pasta de Poco"
    pasta.mkdir(parents=True)
    u.gerar(str(pasta / "1-SIAPP-1-RN_CDPE_7_RFP.pdf"), u.RFP)
    api = janela.api
    api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    api._banco.salvar_fato({"poco_id": "1-SIAPP-1-RN", "tipo": "topo_formacao", "nome": "Açu", "prof_topo": 812.0})
    p.evaluate("abrirFicha('1-SIAPP-1-RN')")
    janela.esperar("document.getElementById('fi-topos') !== null")
    t = p.text_content("#fi-topos")
    assert "TranscritoRFP" in t.replace(" ", "") and "10,5" in t           # Açu: 812 × 801,5
    assert p.locator("#fi-topos td.tp-diverge").count() == 1
    p.click("#aba-mapa")
    sel = p.locator("#fi-topos select[data-chave='ACU']")
    assert sel.input_value() == "padrao"
    sel.select_option("rfp")
    janela.esperar("document.querySelector(\"#fi-topos select[data-chave='ACU']\").value === 'rfp'")
    linha = p.locator("#fi-topos tr", has=p.locator("select[data-chave='ACU']"))
    assert linha.locator("td.tp-usada").text_content() == "801,5"
    p.locator("#fi-topos").scroll_into_view_if_needed()
    foto(janela, "tp_1_ficha")
    # a ordem do projeto: desde a 0.63, em Configurações › Fontes e prioridade (Dados consolidados mostra o resumo)
    ir(p, "dados", "consolidado")
    janela.esperar("document.getElementById('co-precedencia').textContent.includes('1. AGP')")
    p.locator("#co-precedencia button", has_text="Mudar a ordem").click()      # 1.8: abre ali mesmo
    janela.esperar("document.querySelectorAll('#dlg-corpo #fp-topos li').length === 4")
    p.locator("#fp-topos li").nth(2).locator("button", has_text="↑").click()       # RFP sobe (grava na hora)
    janela.esperar("historicoStatus.some((m) => m.texto.includes('Fontes de topo: AGP → RFP'))")
    assert api.topos_precedencia()["ordem"] == ["agp", "rfp", "transcrito", "calha"]
    janela.esperar("document.getElementById('co-precedencia').textContent.includes('2. RFP')")
    p.click("#dlg-corpo ~ * button:has-text('Pronto'), #dialogo button:has-text('Pronto')")
    assert p.is_hidden("#dialogo")
    assert not janela.erros_js, janela.erros_js


def test_ficha_acoes_no_topo_resumo_e_correlacao(janela, tmp_path):
    """1.8: a ficha abre com as ações (Destacar, Dados consolidados, Pôr na Correlação), um resumo do que o poço
    tem (cada item leva à parte da ficha) e a ordem das fontes mudada ali mesmo."""
    import rfp_util as u
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "1-SIAPP-1-RN" / "Pasta de Poco"
    pasta.mkdir(parents=True)
    u.gerar(str(pasta / "1-SIAPP-1-RN_CDPE_7_RFP.pdf"), u.RFP)
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-mapa")
    p.evaluate("abrirFicha('1-SIAPP-1-RN')")
    janela.esperar("document.getElementById('fi-correlacao') !== null")
    assert p.text_content("#fi-acoes").startswith("Destacar no mapa")
    resumo = p.text_content("#fi-resumo")
    assert "topos de" in resumo and "curvas" not in resumo and "Ainda sem curvas" in p.text_content("#fi-falta")
    assert p.text_content("#fi-correlacao") == "Pôr na Correlação"
    p.click("#fi-correlacao")
    assert p.text_content("#fi-correlacao") == "Tirar da Correlação"
    assert p.evaluate("sec.pocos") == ["1-SIAPP-1-RN"]
    p.click("#fi-correlacao")
    assert p.evaluate("sec.pocos") == [] and p.text_content("#fi-correlacao") == "Pôr na Correlação"
    # o item do resumo leva aos topos
    p.evaluate("document.getElementById('fi-s-topos').open = false")
    p.locator("#fi-resumo .fi-chip", has_text="topos de").click()
    janela.esperar("document.getElementById('fi-s-topos').open && document.getElementById('fi-topos').getBoundingClientRect().top < innerHeight - 100")
    # a ordem das fontes, ali mesmo
    p.locator("#fi-topos button", has_text="Mudar a ordem").click()
    janela.esperar("document.querySelectorAll('#dlg-corpo #fp-topos li').length === 4")
    assert "qual fonte vale" in p.text_content("#dialogo")
    p.keyboard.press("Escape")
    # sem topos, sem o botão da Correlação
    with janela.api._banco.conexao() as c:
        c.execute("INSERT INTO pocos (id, nome_anp, bacia) VALUES ('9-VAZIO-1-RN', '9-VAZIO-1-RN', 'Potiguar')")
    p.evaluate("abrirFicha('9-VAZIO-1-RN')")
    janela.esperar("document.getElementById('fi-resumo') !== null && fichaAberta === '9-VAZIO-1-RN'")
    assert p.locator("#fi-correlacao").count() == 0
    # sem campo no cadastro: o título diz, e o cartão explica (2.1)
    assert p.text_content("#fi-campo") == "Sem campo no cadastro"
    p.locator("#fi-campo [data-procedencia='anp.sem_campo']").hover()
    janela.esperar("!!document.querySelector('#dica-origem:not([hidden])')")
    assert "não liga este poço a um campo" in p.text_content("#dica-origem")
    assert not janela.erros_js, janela.erros_js


def test_ficha_baixa_a_producao_do_campo(janela, monkeypatch):
    """1.8: com o campo ainda não baixado, a ficha baixa a produção ali mesmo e se atualiza."""
    from externos_util import SessaoFalsa
    from motor import producao as mpr
    original = mpr.baixar
    monkeypatch.setattr(mpr, "baixar", lambda *a, **kw: original(*a, **{**kw, "sessao": SessaoFalsa()}))
    p = janela.page
    abrir_projeto(janela)
    with janela.api._banco.conexao() as c:
        c.execute("INSERT INTO pocos (id, nome_anp, campo, bacia) VALUES ('1-AA-1-RN', '1-AA-1-RN', 'CAMPO TESTE', 'Potiguar')")
    p.click("#aba-mapa")
    p.evaluate("abrirFicha('1-AA-1-RN')")
    janela.esperar("document.getElementById('fi-baixar-producao') !== null")
    assert "últimos 5 anos" in p.text_content("#fi-baixar-producao")
    p.click("#fi-baixar-producao")
    janela.esperar("document.getElementById('fi-resumo') && "
                   "document.getElementById('fi-resumo').textContent.includes('produção')", 60)
    assert p.locator("#fi-baixar-producao").count() == 0
    assert "Período baixado" in p.text_content("#fi-corpo")
    assert not janela.erros_js, janela.erros_js


def test_procurar_por_tipo_de_dado_nada_marcado_e_busca_no_levantamento(janela, tmp_path):
    """0.49: Dados › Procurar por tipo de dado: os tipos vêm do levantamento, nada vem marcado, a busca lista os
    poços e os arquivos só dos tipos pedidos."""
    import test_tipos_dado as tt
    p = janela.page
    abrir_projeto(janela)
    with janela.api._banco.conexao() as c:
        for bacia, cam, nome, cat in tt.POCOS:
            c.execute("INSERT INTO acervo_pocos(bacia, caminho, nome_pasta, poco_id, categoria) VALUES (?,?,?,?,?)",
                      (bacia, cam, nome, nome, cat))
        for i, pasta, nome, tam in tt.ARQS:
            bacia, cam, _, _ = tt.POCOS[i]
            c.execute("INSERT INTO acervo_arquivos(bacia, caminho, poco_caminho, nome, pasta, tamanho) VALUES (?,?,?,?,?,?)",
                      (bacia, f"{cam}{pasta}/{nome}", cam, nome, pasta, tam))
    ir(p, "dados", "tipos")
    janela.esperar("document.querySelectorAll('#tp-tipos input[type=checkbox]').length > 5")
    assert p.evaluate("[...document.querySelectorAll('#tp-tipos input[type=checkbox]')].every((c) => !c.checked)")
    txt = p.text_content("#tp-tipos")
    assert "Petrofísica básica" in txt and "4 poço(s)" in txt and "levantado(s)" in txt
    p.click("#tp-procurar")
    assert "Marque pelo menos um tipo" in janela.status()
    p.locator("#tp-tipos label", has_text="Petrofísica básica").locator("input").check()
    p.locator("#tp-tipos label", has_text="PVT").locator("input").check()
    p.select_option("#tp-modo", "algum")
    p.click("#tp-procurar")
    janela.esperar("document.querySelectorAll('#tp-resultado tr').length === 5")
    assert "4 poço(s) com Petrofísica básica ou PVT" in p.text_content("#tp-resultado")
    assert p.evaluate("[...document.querySelectorAll('#tp-resultado td input[type=checkbox]')].every((c) => !c.checked)")
    assert "nenhum marcado" in p.text_content("#tp-resultado")
    p.locator("#tp-resultado td input[type=checkbox]").first.check()
    janela.esperar("document.getElementById('tp-resultado').textContent.includes('1 marcado')")
    p.click("#tp-resultado button:has-text(\"Baixar os arquivos dos marcados\")")
    assert "Confirmar e baixar" in p.text_content("#tp-resultado")
    p.click("#tp-resultado button:has-text(\"Cancelar\")")
    assert "Confirmar e baixar" not in p.text_content("#tp-resultado")
    p.select_option("#tp-bacia", "Alagoas")
    p.select_option("#tp-modo", "todos")
    janela.esperar("document.querySelector('#tp-tipos').textContent.includes('1 poço(s) levantado(s)')")


def test_dados_destes_pocos_vindo_da_secao_restringe_a_busca(janela):
    """0.51: o botão da Seção abre a busca por tipo restrita aos poços da seção; a restrição pode ser tirada."""
    import test_tipos_dado as tt
    p = janela.page
    abrir_projeto(janela)
    with janela.api._banco.conexao() as c:
        for bacia, cam, nome, cat in tt.POCOS:
            c.execute("INSERT INTO acervo_pocos(bacia, caminho, nome_pasta, poco_id, categoria) VALUES (?,?,?,?,?)",
                      (bacia, cam, nome, nome, cat))
        for i, pasta, nome, tam in tt.ARQS:
            bacia, cam, _, _ = tt.POCOS[i]
            c.execute("INSERT INTO acervo_arquivos(bacia, caminho, poco_caminho, nome, pasta, tamanho) VALUES (?,?,?,?,?,?)",
                      (bacia, f"{cam}{pasta}/{nome}", cam, nome, pasta, tam))
    p.evaluate("sec.pocos = ['1-AAA-1-RN', '1-BBB-2-RN']")
    ir(p, "interp", "secao")
    p.click("#sec-dados")
    janela.esperar("document.getElementById('tp-restricao').textContent.includes('2 poço(s) da seção')")
    janela.esperar("document.getElementById('tp-tipos').textContent.includes('2 poço(s) levantado(s)')")
    p.locator("#tp-tipos label", has_text="Petrofísica básica").locator("input").check()
    p.click("#tp-procurar")
    janela.esperar("document.querySelectorAll('#tp-resultado tr').length === 3")       # cabeçalho + 2 poços
    p.click("#tp-restricao .x")
    janela.esperar("document.getElementById('tp-tipos').textContent.includes('4 poço(s) levantado(s)')")
    p.evaluate("sec.pocos = []")
    ir(p, "interp", "secao")
    p.click("#sec-dados")
    assert "Não há poços para procurar" in janela.status()


def test_viabilidade_052_campos_novos_e_botoes(janela):
    """0.52: diâmetro pela vazão, correção pela inflação, restrições ambientais e importação das terras indígenas."""
    p = janela.page
    abrir_projeto(janela)
    assert p.evaluate("['vb-diametro-modo', 'vb-inflacao', 'vb-restricoes', 'cm-importar-ti'].every((i) => document.getElementById(i))")
    lido = p.evaluate("""() => {
      document.getElementById('vb-diametro-modo').value = 'vazao';
      document.getElementById('vb-inflacao').value = 'ipca';
      document.querySelector('[data-vb=vazao_sm3_d]').value = '2000000';
      return lerParametrosVb();
    }""")
    assert lido["diametro_modo"] == "vazao" and lido["corrigir_inflacao"] == "ipca" and lido["vazao_sm3_d"] == "2000000"
    assert p.evaluate("document.getElementById('vb-saida').hidden")                     # só aparece depois de calcular


def test_arquivos_baixados_abrir_perfil_vai_para_a_aba_perfis(janela, monkeypatch):
    """Um .tif que é perfil abre em Perfis; um PDF continua no programa do computador."""
    import test_arquivos_baixados as tab
    from ponte import arquivos as ponte_arquivos
    p = janela.page
    abrir_projeto(janela)
    raiz = tab.montar(janela.api)
    pasta = os.path.join(raiz, *tab.BASE.split("/"), "Perfis_digitais")
    os.makedirs(pasta)
    with open(os.path.join(pasta, "novo.tif"), "wb") as f:
        f.write(b"   1V1.00RECORD 8192" + b" " * 60)
    fora = []
    monkeypatch.setattr(ponte_arquivos, "_abrir_no_sistema", fora.append)
    ir(p, "dados", "baixados")
    janela.esperar("document.querySelectorAll('#ab-lista tr').length > 5")
    p.evaluate("window.__perfil = null; abrirPerfil = (x) => { window.__perfil = x; }")
    p.locator("#ab-lista tr", has_text="relatorio.pdf").locator("button", has_text="Abrir").click()
    janela.page.wait_for_timeout(300)
    assert len(fora) == 1 and fora[0].endswith("relatorio.pdf")
    linha = p.locator("#ab-lista tr", has_text="novo.tif")
    assert "DLIS (em .tif)" in linha.text_content()
    linha.locator("button", has_text="Abrir").click()
    janela.esperar("window.__perfil && window.__perfil.rel.endsWith('novo.tif')")
    assert p.locator("#aba-perfis").get_attribute("aria-selected") == "true" and len(fora) == 1


def test_arquivos_baixados_arvore_filtros_e_apagar_para_a_lixeira(janela, monkeypatch):
    """0.54: árvore bacia › poço › pasta, lista com situação, filtros, programas sem 'Abrir', apagar com confirmação."""
    import test_arquivos_baixados as tab
    from motor import arquivos_baixados as mab
    p = janela.page
    abrir_projeto(janela)
    raiz = tab.montar(janela.api)
    ir(p, "dados", "baixados")
    janela.esperar("document.querySelectorAll('#ab-lista tr').length > 5")
    assert "arquivo(s)" in p.text_content("#ab-resumo")
    assert p.locator("#ab-arvore .ab-rotulo", has_text="Potiguar").count() == 1
    p.locator("#ab-arvore .ab-rotulo", has_text="Potiguar").click()
    janela.esperar("document.querySelectorAll('#ab-arvore .ab-rotulo').length >= 3")         # a bacia abriu: aparece o poço
    p.locator("#ab-arvore .ab-rotulo", has_text=tab.POCO).click()
    janela.esperar("document.querySelectorAll('#ab-arvore .ab-rotulo').length > 4")          # e as pastas do poço
    p.locator("#ab-arvore .ab-rotulo", has_text="PETROFISICABASICA").click()
    janela.esperar("document.querySelectorAll('#ab-lista tr').length === 3")                 # cabeçalho + 2 planilhas
    assert "Petrofísica de testemunho" in p.text_content("#ab-lista")
    # filtros
    p.locator("#ab-arvore .ab-rotulo", has_text="Todos os arquivos").click()
    p.select_option("#ab-estado", "nao_lidos")
    janela.esperar("!document.getElementById('ab-lista').textContent.includes('COREGAMA')")
    assert "notas.txt" in p.text_content("#ab-lista")
    p.select_option("#ab-estado", "")
    p.fill("#ab-busca", "instalar")
    janela.esperar("document.querySelectorAll('#ab-lista tr').length === 2")
    abrir = p.locator("#ab-lista tr", has_text="instalar.exe").locator("button", has_text="Abrir")
    assert abrir.is_disabled()                                                              # programa: nunca abre pelo SIAPP
    # apagar: confirmação mostra o impacto; cancelar não apaga; confirmar manda para a Lixeira
    enviados = []
    monkeypatch.setattr(mab, "enviar_para_lixeira", lambda c: enviados.append(c) or os.remove(c) or "lixeira")
    p.fill("#ab-busca", "notas.txt")
    janela.esperar("document.querySelectorAll('#ab-lista tr').length === 2")
    p.locator("#ab-lista tr", has_text="notas.txt").locator("button", has_text="Apagar").dispatch_event("click")      # a linha é redesenhada no clique: sem reclique do Playwright
    janela.esperar("document.querySelector('.ab-confirmar') && document.querySelector('.ab-confirmar').textContent.includes('Lixeira')")
    assert "Dá para restaurar" in p.text_content(".ab-confirmar")
    p.click(".ab-confirmar button:has-text('Cancelar')")                                    # clique de verdade, logo depois de digitar
    janela.esperar("!document.querySelector('.ab-confirmar')")
    assert not enviados and os.path.exists(os.path.join(raiz, *tab.BASE.split("/"), "Pasta de Poco", "notas.txt"))
    p.locator("#ab-lista tr", has_text="notas.txt").locator("button", has_text="Apagar").dispatch_event("click")      # a linha é redesenhada no clique: sem reclique do Playwright
    janela.esperar("document.querySelector('.ab-confirmar button.perigo')")
    p.click(".ab-confirmar button.perigo")
    janela.esperar("!document.getElementById('ab-lista').textContent.includes('notas.txt')")
    assert len(enviados) == 1 and enviados[0].endswith("notas.txt") and not os.path.exists(enviados[0])


def test_bloco_zonas_produtoras_reservatorios_ajustes_e_tabela(janela, tmp_path):
    """0.55: nível "zonas produtoras": prévia dos intervalos, escolher um só reservatório, ignorar intervalo, importar a tabela
    e montar o bloco com topo e base de cada reservatório."""
    import test_zonas as tz
    p = janela.page
    abrir_projeto(janela)
    tz.popular(janela.api._banco)
    ir(p, "interp", "bloco")
    p.select_option("#bl-nivel", "zonas")
    assert p.is_visible("#bl-zonas") and "Tabela sua" in p.text_content("#bz-fontes")
    ids = [pid for pid, _, _ in tz.POCOS]
    p.evaluate("(ids) => { bl.pocos = ids; desenharListaBloco(); }", ids)
    p.click("#bz-previa")
    janela.esperar("document.querySelectorAll('#bz-resultado table').length >= 2", 30)
    txt = p.text_content("#bz-resultado")
    assert "Reservatório 1" in txt and "Reservatório 2" in txt and "intervalo(s) candidato(s) em 6 poço(s)" in txt
    # ignorar o canhoneado do primeiro poço: a prévia refaz e mostra "ignorado"
    linha = p.locator("#bz-resultado .bz-tabela tr", has_text="1-ZZ-1-RN").filter(has_text="Canhoneados").first
    linha.locator("select").select_option("ignorar")
    janela.esperar("document.querySelector('#bz-resultado .bz-tabela').textContent.includes('ignorado')", 30)
    # só o reservatório raso
    p.locator("#bz-resultado table").first.locator("input[type=checkbox]").nth(1).uncheck()
    p.click("#bl-montar")
    janela.esperar("!document.getElementById('bl-painel').hidden", 60)
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 60)
    chaves = p.evaluate("bl.modelo.legenda.map((u) => u.chave)")
    assert chaves == ["ZP1", "ZP1_B"] and p.evaluate("bl.modelo.parametros.nivel") == "zonas"
    assert "Reservatório 1" in p.text_content("#bl-unidades")
    # a tabela sua: importar, usar como fonte e comparar
    aba_bloco(p, "montar")
    tab = tmp_path / "manual.csv"
    linhas = ["Poço;Topo;Base;Reservatório"] + [f"{pid};{str(round(tz.topo_raso(pid) + 1, 2)).replace('.', ',')};"
                                                  f"{str(round(tz.topo_raso(pid) + 13, 2)).replace('.', ',')};Raso" for pid in ids]
    tab.write_text("\n".join(linhas), encoding="latin-1")
    janela.api._janela.escolha = (str(tab),)
    p.click("#bz-importar")
    janela.esperar("document.getElementById('bz-tabela-info').textContent.includes('manual.csv')", 30)
    assert "6 linha(s)" in p.text_content("#bz-tabela-info") and p.is_visible("#bz-apagar-tabela")
    p.click("#bz-previa")
    janela.esperar("document.querySelector('#bz-resultado').textContent.includes('Sua tabela × o que o SIAPP escolheu')", 30)
    assert "comparado" in p.text_content("#bz-resultado")
    p.click("#bz-apagar-tabela")
    janela.esperar("document.getElementById('bz-tabela-info').textContent.includes('Nenhuma tabela')", 30)
    assert not janela.erros_js, janela.erros_js


def test_bloco_escolher_varias_bacias_juntas(janela):
    """0.56: no bloco regional dá para marcar mais de uma bacia (ex.: Alagoas e Sergipe) e trazer os poços de todas."""
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for pid, la, lo in [("1-AA-1-AL", -5.00, -37.00), ("1-AA-2-AL", -5.00, -36.96), ("1-AA-3-SE", -5.04, -37.00),
                        ("1-AA-4-SE", -5.04, -36.96), ("1-AA-5-SE", -5.02, -36.98)]:
        poco(b, pid, la, lo, 50.0, [("F", "JANDAI", 20, 300), ("F", "ACU", 300, 700)], prof_final=900)
    with b.conexao() as c:
        c.execute("UPDATE agp_unidades SET bacia = 'Alagoas' WHERE poco_id LIKE '%-AL'")
        c.execute("UPDATE agp_unidades SET bacia = 'Sergipe' WHERE poco_id LIKE '%-SE'")
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    p.select_option("#bl-modo", "todos")
    janela.esperar("document.querySelectorAll('#bl-bacias input').length === 2")
    assert "Sergipe (3 poços)" in p.text_content("#bl-bacias") and "Alagoas (2 poços)" in p.text_content("#bl-bacias")
    p.click("#bl-selecionar")
    assert "Marque ao menos uma bacia" in janela.status()                                       # nada marcado: avisa
    p.locator("#bl-bacias label", has_text="Alagoas").locator("input").check()
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '2'")
    p.locator("#bl-bacias label", has_text="Sergipe").locator("input").check()
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")                       # as duas juntas
    assert not janela.erros_js, janela.erros_js


def test_bloco_mapa_2d_com_curvas_de_nivel(janela, tmp_path):
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for pid, la, lo in [("1-AA-1-RN", -5.00, -37.00), ("1-AA-2-RN", -5.00, -36.96), ("1-AA-3-RN", -5.04, -37.00),
                        ("1-AA-4-RN", -5.04, -36.96), ("1-AA-5-RN", -5.02, -36.98)]:
        leste = (lo + 37.00) * 111.0
        poco(b, pid, la, lo, 50.0, [("F", "JANDAI", 20, 300 + 10 * leste), ("F", "ACU", 300 + 10 * leste, 700)],
             prof_final=900)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    p.click("#bl-selecionar")
    janela.esperar("document.getElementById('bl-n').textContent === '5'")
    p.click("#bl-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 30)
    aba_bloco(p, "camadas")
    janela.esperar("document.querySelector('#bl-m2d-fig svg') !== null", 30)
    assert p.locator("#bl-unidades .bl-camada").count() >= 3 and p.locator("#bl-m2d-fig circle").count() == 5
    assert "curvas a cada" in p.inner_text("#bl-m2d-info")
    p.locator(".bl-m2d-opcoes > summary").click()                               # opções menos usadas, recolhidas
    p.fill("#bl-m2d-int", "20")
    p.dispatch_event("#bl-m2d-int", "change")
    janela.esperar("document.getElementById('bl-m2d-info').textContent.includes('a cada 20')", 30)
    # 0.64: zoom, arraste e leitura do valor sob o mouse
    p.locator("#bl-m2d-vista").scroll_into_view_if_needed()
    s0 = p.evaluate("bl.m2d.vista.s")
    p.click("#bl-m2d-mais")
    assert p.evaluate("bl.m2d.vista.s") > s0 * 1.4
    p.click("#bl-m2d-ajustar")
    assert abs(p.evaluate("bl.m2d.vista.s") - s0) < 1e-6
    caixa = p.locator("#bl-m2d-vista").bounding_box()
    p.mouse.move(caixa["x"] + caixa["width"] / 2, caixa["y"] + caixa["height"] / 2)
    janela.esperar("document.getElementById('bl-m2d-leitura').textContent.includes('Leste')")
    assert " m · Norte " in p.text_content("#bl-m2d-leitura")
    tx0 = p.evaluate("bl.m2d.vista.tx")
    p.mouse.down(); p.mouse.move(caixa["x"] + caixa["width"] / 2 + 60, caixa["y"] + caixa["height"] / 2); p.mouse.up()
    assert abs(p.evaluate("bl.m2d.vista.tx") - tx0 - 60) < 2
    # a coluna troca de mapa, com o mouse ou com as setas, e o zoom fica onde estava
    p.click("[data-camada='JANDAI']")
    janela.esperar("bl.m2d && document.getElementById('bl-m2d-fig').textContent.includes('Jandaíra')", 30)
    assert abs(p.evaluate("bl.m2d.vista.tx") - tx0 - 60) < 2
    p.keyboard.press("ArrowDown")
    janela.esperar("bl.m2d && document.getElementById('bl-m2d-fig').textContent.includes('Açu')", 30)
    p.click("#bl-qual-mapa [data-qual='isopaca']")
    janela.esperar("document.getElementById('bl-m2d-titulo-mapa').textContent.includes('Espessura')", 30)
    p.uncheck("#bl-m2d-pocos")
    janela.esperar("document.querySelectorAll('#bl-m2d-fig circle').length === 0", 30)
    pasta = tmp_path / "ambiente_teste" / "exportacoes" / "blocos"
    for f in ("svg", "png", "pdf"):
        p.locator(f"[data-salva-mapa='{f}']").locator("visible=true").click()
        janela.esperar(f"document.getElementById('bl-exportado').textContent.includes('_mapa_') && "
                       f"document.getElementById('bl-exportado').textContent.includes('.{f}')", 60)
        assert any(pasta.glob(f"*_mapa_*.{f}"))
    assert not janela.erros_js, janela.erros_js


def test_modelagem_em_cinco_telas(janela, tmp_path):
    """2.1: as telas vão e voltam sem perder a formação escolhida, a caixa desligada e o aviso de bloco antigo."""
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    for pid, la, lo in [("1-AA-1-RN", -5.00, -37.00), ("1-AA-2-RN", -5.00, -36.96), ("1-AA-3-RN", -5.04, -37.00),
                        ("1-AA-4-RN", -5.04, -36.96), ("1-AA-5-RN", -5.02, -36.98)]:
        poco(b, pid, la, lo, 50.0, [("F", "JANDAI", 20, 300), ("F", "ACU", 300, 700)], prof_final=900)
    ir(p, "interp", "bloco")
    janela.esperar("document.getElementById('bl-disponiveis').textContent.includes('5 poço')")
    for t in ("bloco", "camadas", "validar", "exportar"):
        assert p.is_disabled(f"#bl-aba-{t}")                       # sem bloco, só Montar
    assert p.is_visible("#bl-receita") and p.is_visible("#bl-vazio") and p.is_hidden("#bl-unidades")
    p.click("#bl-selecionar")
    janela.esperar("document.querySelectorAll('#bl-mapa-pocos .pl-ponto.dentro').length === 5")
    p.click("#bl-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 30)
    assert p.is_visible("#bl-visor") and p.is_hidden("#bl-receita") and "5 poços" in p.text_content("#bl-qual")
    # a formação clicada no bloco segue marcada nas outras telas, direto de uma para a outra
    p.click("[data-camada='ACU']")
    assert p.evaluate("window.BlocoVisor.estado().destaque") == "ACU"
    p.uncheck("#bl-unidades input[data-chave='JANDAI']")
    aba_bloco(p, "camadas")
    janela.esperar("document.querySelector('#bl-m2d-fig svg') !== null", 30)
    assert "Açu" in p.text_content("#bl-m2d-titulo-mapa") and p.is_hidden("#bl-visor")
    # dois mapas: a escolha na coluna muda o mapa com contorno
    aba_bloco(p, "camadas", "dois")
    janela.esperar("document.querySelectorAll('#bl-dois svg').length === 2", 30)
    p.click("[data-camada='JANDAI']")
    janela.esperar("document.getElementById('bl-dois').textContent.includes('Jandaíra')", 30)
    assert "Açu" in p.text_content("#bl-dois")
    # clicar no outro mapa passa a coluna para a formação dele
    p.locator("#bl-dois .bl-dois-nome").nth(1).click()
    janela.esperar("document.querySelector(\"[data-camada='ACU']\").getAttribute('aria-pressed') === 'true'")
    assert "Jandaíra" in p.text_content("#bl-dois")
    # todos: terreno e duas formações; clicar abre grande
    aba_bloco(p, "camadas", "todos")
    p.click("#bl-qual-mapa [data-qual='topo']")
    janela.esperar("document.querySelectorAll('#bl-todos button').length === 3", 30)
    p.locator("#bl-todos button").last.click()
    assert p.is_visible("#bl-m2d-vista") and p.get_attribute("[data-camada='ACU']", "aria-pressed") == "true"
    aba_bloco(p, "validar")
    assert p.is_visible("#bl-validar") and p.get_attribute("[data-camada='ACU']", "aria-pressed") == "true"
    # a caixa desligada no bloco fica fora do arquivo
    aba_bloco(p, "exportar", "sig")
    assert not p.is_checked("#bl-unidades input[data-chave='JANDAI']") and "1 de 2" in p.text_content("#bl-marcadas")
    p.click("#bl-mapas")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('_mapas')", 60)
    pasta = next((tmp_path / "ambiente_teste" / "exportacoes" / "blocos").glob("*_mapas"))
    nomes = " ".join(x.name for x in pasta.glob("*.tif")).upper()
    assert "TERRENO" in nomes and "JANDA" not in nomes and len(list(pasta.glob("*.tif"))) == 3
    # receita mudada: avisa nas outras telas; voltar ao que era tira o aviso, e "Montar de novo" monta daqui
    assert p.is_hidden("#bl-velho")
    aba_bloco(p, "montar")
    antes = p.input_value("#bl-celulas")
    for valor, avisa in (("90", True), (antes, False), ("90", True)):
        aba_bloco(p, "montar")
        p.fill("#bl-celulas", valor)
        p.dispatch_event("#bl-celulas", "change")
        aba_bloco(p, "camadas")
        assert p.is_visible("#bl-velho") is avisa
    ultimo = p.evaluate("bl.ultimo")
    p.click("#bl-remontar")
    janela.esperar(f"bl.ultimo && bl.ultimo !== '{ultimo}'", 30)
    janela.esperar("document.getElementById('bl-velho').hidden")
    assert not janela.erros_js, janela.erros_js


def test_mapas_novos_em_camadas(janela, tmp_path):
    """2.3: os grupos de mapas, o que falta em cada um, o destaque de cota, o erro medido em Validar e a exportação."""
    from test_mapas_camadas import IDS, KM, LAT, LON, XY, _camada, _topo
    from test_bloco import _avaliacao
    from test_secao import poco
    p = janela.page
    abrir_projeto(janela)
    b = janela.api._banco
    pasta = tmp_path / "ambiente_teste"
    for i, (x, y) in enumerate(XY):
        t = _topo(x, i)
        poco(b, IDS[i], LAT + y / KM, LON + x / KM, 50.0, [("F", "JANDAI", 20, t), ("F", "ACU", t, 700)], prof_final=900)
        if i < 4:
            _avaliacao(janela.api._projeto.pasta_de("execucoes"), IDS[i], f"avaliacao_{IDS[i]}", [400, 401], [1, 1], [1, 1],
                       [{"nome": "Açu", "topo": t, "base": 700, "ntg": 0.5, "phi_media_pay": 0.2, "sw_media_pay": 0.3,
                         "net_pay_m": 10.0 + i, "hpv_m": 1.5}])
    _camada(pasta, "minha", [{"geometry": {"type": "LineString", "coordinates": [[LON - 0.02, LAT], [LON + 0.02, LAT + 0.001]]},
                              "properties": {}}], fonte="Minhas", tema="geologia", restrito=True)
    ir(p, "interp", "bloco")
    janela.esperar(f"document.getElementById('bl-disponiveis').textContent.includes('{len(XY)} poço')")
    p.click("#bl-selecionar")
    janela.esperar(f"document.getElementById('bl-n').textContent === '{len(XY)}'")
    p.click("#bl-montar")
    janela.esperar("!document.getElementById('bl-painel').hidden || !document.getElementById('bl-checagem').hidden", 30)
    if p.is_visible("#ck-montar"):
        p.click("#ck-montar")
    janela.esperar("window.BlocoVisor && window.BlocoVisor.estado().superficies === 2", 30)
    p.click("[data-camada='ACU']")
    aba_bloco(p, "camadas")
    janela.esperar("document.querySelector('#bl-m2d-fig svg') !== null", 30)
    assert p.locator("#bl-qual-mapa .bl-grupo").count() == 4 and p.locator("#bl-qual-mapa [data-qual]").count() == 14

    def mapa(tipo, texto):
        p.click(f"#bl-qual-mapa [data-qual='{tipo}']")
        janela.esperar(f"document.getElementById('bl-m2d-fig').textContent.includes('{texto}')", 30)
    # a falha do projeto, só desenhada; sem gravimetria baixada, a caixa fica presa e diz onde baixar
    assert p.locator("#bl-m2d-fig .falha-solta").count() == 1 and p.is_disabled("#bl-m2d-grav")
    assert "Camadas geográficas" in p.text_content("#bl-m2d-grav-dica")
    # destacar uma cota: área e poços acima
    p.check("#bl-m2d-destacar")
    p.fill("#bl-m2d-corte-cota", "-250")
    p.dispatch_event("#bl-m2d-corte-cota", "change")
    janela.esperar("document.getElementById('bl-m2d-area').textContent.startsWith('Acima de -250 m')", 30)
    assert p.locator("#bl-m2d-fig .corte").count() == 1
    # trocar de mapa logo depois de digitar a cota, com o mapa novo demorando a chegar: vale o mapa novo
    p.evaluate("(() => { const o = carregarTipo; carregarTipo = async (t) => { await new Promise((r) => setTimeout(r, 400)); return o(t); };"
               " window.voltarTipo = () => { carregarTipo = o; }; mudarCorte('-250'); trocarQual('inclinacao'); })()")
    janela.esperar("document.getElementById('bl-m2d-fig').textContent.includes('inclinação do topo')", 15)
    p.evaluate("voltarTipo()")
    assert p.is_hidden("#bl-m2d-corte") and "°" in p.text_content("[data-camada='ACU'] small")
    mapa("net_pay", "net pay de")
    assert "nenhum poço avaliado" in p.text_content("[data-camada='JANDAI'] small")
    assert p.get_attribute("[data-camada='ACU'] small", "data-procedencia") == "bl.mapa_net_pay"
    p.click("[data-camada='JANDAI']")
    janela.esperar("document.getElementById('bl-m2d-vazio-texto').textContent.includes('em Perfis')")
    assert p.is_hidden("#bl-m2d-vista")
    # o erro pede a medida em Validar, e a tela leva até lá
    p.click("[data-camada='ACU']")
    p.click("#bl-qual-mapa [data-qual='erro']")
    p.click("#bl-m2d-medir")
    p.click("#bl-validar")
    janela.esperar("!document.getElementById('bl-val').hidden", 60)
    em_validar = p.text_content("[data-camada='ACU'] small").replace("erro ", "")
    aba_bloco(p, "camadas")
    janela.esperar("document.getElementById('bl-m2d-info').textContent.includes('poço(s) com valor')", 30)
    assert em_validar in p.text_content("[data-camada='ACU'] small")
    # a lista diz o que falta e leva ao mapa
    p.click("#bl-m2d-lista")
    linha = "#dlg-corpo tr:has([data-lista='{}'])"
    assert "ainda não tem" in p.text_content(linha.format("producao")) and "1 de 2" in p.text_content(linha.format("hpv"))
    p.click("[data-lista='distancia']")
    janela.esperar("document.getElementById('bl-m2d-fig').textContent.includes('distância ao poço')", 30)
    assert "o mesmo para todas" in p.text_content("#bl-coluna-dica")
    # dois mapas de tipos diferentes; todos, com o tipo escolhido
    aba_bloco(p, "camadas", "dois")
    janela.esperar("document.querySelectorAll('#bl-dois svg').length === 2", 30)
    p.click("#bl-qual-mapa [data-qual='hpv']")
    janela.esperar("document.getElementById('bl-dois').textContent.includes('Volume de óleo e gás')", 30)
    aba_bloco(p, "camadas", "todos")
    p.click("#bl-qual-mapa [data-qual='residuo']")
    janela.esperar("document.querySelectorAll('#bl-todos canvas').length === 2", 30)
    p.locator("#bl-todos button").last.click()
    janela.esperar("document.getElementById('bl-m2d-fig').textContent.includes('altos e baixos')", 30)
    # salvar com a falha restrita por cima pede confirmação; sem ela, não
    salvar = p.locator("[data-salva-mapa='svg']").locator("visible=true")
    salvar.click()
    assert "dado restrito" in p.text_content("#dlg-corpo")
    p.keyboard.press("Escape")
    p.uncheck("#bl-m2d-falhas")
    janela.esperar("document.querySelectorAll('#bl-m2d-fig .falha-solta').length === 0", 30)
    salvar.click()
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('_mapa_residuo_')", 30)
    aba_bloco(p, "exportar", "sig")
    p.check("#bl-mapas-todos")
    p.click("#bl-mapas")
    janela.esperar("document.getElementById('bl-exportado').textContent.includes('_mapas')", 60)
    nomes = {x.name for x in (pasta / "exportacoes" / "blocos").glob("*_mapas/*.tif")}
    assert {"net_pay_acu.tif", "distancia.tif", "topo_acu.tif"} <= nomes
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.57: interface
def test_abas_pelo_fluxo_menus_e_ajuda(janela):
    p = janela.page
    rotulos = [t.strip() for t in p.locator("#abas > .aba").all_text_contents()]
    assert rotulos == ["Início", "Mapa", "Perfis", "Viabilidade", "Comunidade"]
    areas = p.locator("#abas > .menu-area")                # 2.4: áreas no lugar dos números e do Mais
    assert [areas.nth(i).locator(".aba-nome").all_text_contents() for i in range(areas.count())] == [
        ["Acervo", "Documentos"], ["Correlação", "Modelagem", "Rocha geradora", "CO₂ e hidrogênio"]]
    assert p.is_hidden("#aba-dados") and p.is_hidden("#aba-modelo") and p.is_hidden("#btn-dividir") and p.is_hidden("#versao")
    abrir_projeto(janela)
    janela.esperar("document.getElementById('projeto-nome').textContent === 'Projeto principal'")
    # Correlação e Modelagem: abas próprias, cada uma marcada sozinha
    ir(p, "interp", "bloco")
    assert p.is_visible("#vista-bloco") and "ativa" in p.get_attribute("#aba-modelo", "class")
    assert "ativa" not in p.get_attribute("#aba-interp", "class")
    ir(p, "interp", "secao")
    assert p.is_visible("#vista-secao") and "ativa" not in p.get_attribute("#aba-modelo", "class")
    # a área acende e diz a tela aberta; o item também; ao escolher, o menu fecha
    onde = "#area-geologia .area-onde"
    assert "ativa" in p.get_attribute("#area-geologia", "class") and p.text_content(onde) == " · Correlação"
    assert p.get_attribute("#aba-interp", "aria-current") == "page" and p.is_hidden("#aba-interp")
    ir(p, "geradora")
    assert p.is_visible("#vista-geradora") and p.text_content(onde) == " · Rocha geradora"
    ir(p, "viab")
    assert p.is_visible("#vista-viab") and p.text_content(onde) == ""
    assert "ativa" not in p.get_attribute("#area-geologia", "class")
    # Acervo: subabas no topo; sem lateral vazia
    ir(p, "dados", "cadastro")
    assert "sem-lateral" in p.get_attribute("#vista-dados", "class") and p.is_hidden("#vista-dados > .lateral")
    ir(p, "dados", "catalogo")
    assert p.is_visible("#vista-dados > .lateral")
    # Ajuda: guia, limites, sobre; Esc fecha
    p.click("#btn-ajuda")
    p.click("[data-ajuda='guia']")
    assert "O que tem em cada pasta do REATE" in p.text_content("#dlg-corpo")
    p.keyboard.press("Escape")
    assert p.is_hidden("#dialogo")
    p.click("#btn-ajuda")
    p.click("[data-ajuda='limites']")
    assert "6 de 18 profundidades" in p.text_content("#dlg-corpo")
    p.click("#dlg-fechar")
    p.click("#btn-ajuda")
    p.click("[data-ajuda='sobre']")
    assert re.match(r"SIAPP v\d+\.\d+", p.text_content("#dlg-corpo"))
    p.keyboard.press("Escape")
    p.click("#btn-ajuda")
    p.click("[data-ajuda='diag']")
    assert p.is_visible("#cfg-diag")
    p.keyboard.press("Escape")
    # explicação longa atrás de um "?"
    ir(p, "dados", "catalogo")
    q = p.locator("#vista-dados .lateral .explicar").first
    expl = p.locator("#vista-dados .lateral p.explicacao").first
    assert expl.is_hidden()
    q.click()
    assert expl.is_visible()
    assert not janela.erros_js, janela.erros_js


def test_busca_de_poco_abre_a_ficha(janela):
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    p.keyboard.press("Control+k")
    assert p.is_visible("#busca-poco")
    p.fill("#busca-poco", "7-GMR-0013")              # zeros à esquerda: a mesma coisa
    janela.esperar("document.querySelector('#busca-lista strong') && "
                   "document.querySelector('#busca-lista strong').textContent === '7-GMR-13-RN'")
    p.keyboard.press("Enter")
    assert p.is_hidden("#dialogo")
    janela.esperar("!document.getElementById('vista-mapa').hidden && "
                   "document.getElementById('fi-titulo').textContent === '7-GMR-13-RN'")
    p.click("#btn-busca")
    p.fill("#busca-poco", "zzz9")
    janela.esperar("document.querySelector('#busca-lista .busca-nada') && "
                   "document.querySelector('#busca-lista .busca-nada').textContent.includes('Nenhum poço')")
    assert not janela.erros_js, janela.erros_js


def test_atalhos_de_teclado_editaveis(janela):
    p = janela.page
    abrir_projeto(janela)
    p.keyboard.press("Control+3")
    assert p.is_visible("#vista-perfis")
    p.keyboard.press("Control+6")
    assert p.is_visible("#vista-bloco")
    p.keyboard.press("Control+0")
    assert p.is_visible("#vista-projeto")
    # muda "Perfis" para Ctrl+Alt+P
    p.click("#btn-ajuda")
    p.click("[data-ajuda='atalhos']")
    linha = p.locator(".tabela-atalhos tr", has_text="Perfis")
    linha.locator("button").click()
    p.keyboard.press("Control+Alt+p")
    janela.esperar("prefs.atalhos.m3 === 'Ctrl+Alt+P'")
    # dar a "Acervo" a tecla que já é da busca: as duas trocam
    p.locator(".tabela-atalhos tr", has_text="Acervo").locator("button").click()
    p.keyboard.press("Control+k")
    janela.esperar("prefs.atalhos.m1 === 'Ctrl+K' && prefs.atalhos.busca === 'Ctrl+1'")
    assert "trocaram de tecla" in p.text_content("#status")
    assert janela.api._preferencias().ler()["atalhos"] == {"m3": "Ctrl+Alt+P", "m1": "Ctrl+K", "busca": "Ctrl+1"}
    p.keyboard.press("Escape")
    p.keyboard.press("Control+Alt+p")
    assert p.is_visible("#vista-perfis")
    p.keyboard.press("Control+k")
    assert p.is_visible("#vista-dados") and p.is_hidden("#dialogo")
    assert p.text_content("#btn-busca-tecla") == "Ctrl+1"
    # restaurar os padrões
    p.click("#btn-ajuda")
    p.click("[data-ajuda='atalhos']")
    p.click("#dlg-pe button")
    janela.esperar("Object.keys(prefs.atalhos).length === 0")
    assert janela.api._preferencias().ler()["atalhos"] == {}
    assert not janela.erros_js, janela.erros_js


def test_avisos_de_primeira_vez(janela):
    p = janela.page
    abrir_projeto(janela)
    p.evaluate("prefs.avisos_vistos = {}")          # o arranjo de teste marca todos como vistos
    ir(p, "interp", "bloco")
    p.click("#bl-montar")
    assert p.text_content("#dlg-titulo") == "Antes de montar o modelo 3D"
    assert "krigagem vira interpolação linear" in p.text_content("#dlg-corpo")
    p.click("#dlg-pe .btn.secundario")                # Cancelar: nada acontece
    assert p.is_hidden("#dialogo")
    p.click("#bl-montar")
    assert p.is_visible("#dialogo")                   # cancelou: aparece de novo
    p.check("#aviso-nao-mostrar")
    antes = p.text_content("#status")
    p.click("#dlg-pe .btn:not(.secundario)")         # Entendi, continuar: a ação segue
    janela.esperar(f"document.getElementById('status').textContent !== {antes!r}")
    janela.esperar("prefs.avisos_vistos.bloco === true")
    assert janela.api._preferencias().ler()["avisos_vistos"]["bloco"] is True
    p.click("#bl-montar")
    assert p.is_hidden("#dialogo")                    # não mostra de novo
    assert not janela.erros_js, janela.erros_js


def test_erro_vira_aviso_no_canto(janela):
    p = janela.page
    p.evaluate("status('Algo deu errado de propósito', 'erro')")
    assert p.locator("#avisos .aviso.erro").text_content() == "Algo deu errado de propósito"
    p.evaluate("status('Algo deu errado de propósito', 'erro')")
    assert p.locator("#avisos .aviso").count() == 1          # a mesma mensagem não repete
    p.evaluate("status('Clique simples', 'ok')")
    assert p.locator("#avisos .aviso.ok").count() == 0       # ok rápido fica só no rodapé
    p.evaluate("status('Trabalhando', 'trab'); inicioTrabalho = Date.now() - 5000; status('Terminou', 'ok')")
    assert p.locator("#avisos .aviso.ok").text_content() == "Terminou"   # trabalho longo: avisa
    assert not janela.erros_js, janela.erros_js


def test_projeto_aberto_recarrega_a_aba_visivel(janela, tmp_path):
    """E1 da revisão: o aviso "projeto aberto" chega antes da resposta (como no pywebview) e a aba
    que está na tela tem de recarregar."""
    p = janela.page
    clicar_aba(p, "docs")
    assert "Abra primeiro o projeto" in p.text_content("#docs-resumo")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))      # só o aviso chega à página
    janela.esperar("!document.getElementById('docs-resumo').textContent.includes('Abra primeiro')")
    janela.esperar("document.getElementById('projeto-nome').textContent === 'Projeto principal'")
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.58: projetos e módulos
def test_projetos_novo_e_trocar(janela, tmp_path, monkeypatch):
    p = janela.page
    abrir_projeto(janela)
    janela.esperar("document.querySelectorAll('#ini-projetos .proj').length === 2")     # principal + "Novo projeto"
    assert "aberto" in p.get_attribute("#ini-projetos .proj >> nth=0", "class")
    # novo projeto, com bacia
    p.click("#ini-novo")
    p.fill("#np-nome", "Guamaré — modelo")
    p.check(".np-bacias input[value='Potiguar']")
    p.click("#dlg-pe .btn:not(.secundario)")
    janela.esperar("document.getElementById('dlg-titulo').textContent.startsWith('Abrir Guamaré')")
    pasta = tmp_path / "projetos" / "guamare-modelo"
    assert (pasta / "siapp.json").is_file()
    # trocar de projeto com um aberto: o SIAPP reabre (aqui, só anotado)
    reaberto = []
    monkeypatch.setattr(type(janela.api), "_reiniciar", lambda self: reaberto.append(1))
    p.click("#dlg-pe .btn:not(.secundario)")
    janela.esperar("document.getElementById('dialogo').hidden")
    assert reaberto == [1]
    assert janela.api._preferencias().ler()["projeto_atual"] == str(pasta)
    # na próxima abertura, é ele que abre
    assert janela.api._projeto_inicial() == str(pasta)
    cartao = p.locator("#ini-projetos .proj", has_text="Guamaré — modelo")
    assert "Potiguar" in cartao.text_content()
    assert not janela.erros_js, janela.erros_js


def test_apagar_projeto_pela_tela_inicial(janela, tmp_path):
    """1.8: apagar um projeto (não o aberto nem o principal), com confirmação."""
    p = janela.page
    abrir_projeto(janela)
    janela.esperar("document.querySelectorAll('#ini-projetos .proj').length === 2")
    assert p.locator("#ini-projetos .proj-apagar").count() == 0          # o principal, aberto, não tem "apagar"
    pasta = janela.api.projeto_criar("Tucano Sul", ["Tucano Sul"])["pasta"]
    p.evaluate("carregarProjetos()")
    cartao = p.locator("#ini-projetos .proj", has_text="Tucano Sul")
    janela.esperar("document.querySelectorAll('#ini-projetos .proj-apagar').length === 1")
    cartao.hover()
    cartao.locator(".proj-apagar").click()
    janela.esperar("document.getElementById('dlg-titulo').textContent.startsWith('Apagar o projeto')")
    assert "Lixeira" in p.text_content("#dlg-corpo")
    assert p.evaluate("document.activeElement.textContent") == "Cancelar"   # Enter não apaga
    p.click("#dlg-pe .btn.perigo")
    janela.esperar("document.getElementById('dialogo').hidden")
    janela.esperar("!document.getElementById('ini-projetos').textContent.includes('Tucano Sul')")
    assert not os.path.exists(pasta)
    assert "Tucano Sul" in janela.status()
    assert not janela.erros_js, janela.erros_js


def test_copia_de_seguranca_pela_tela_inicial(janela, tmp_path):
    """2.0: salvar a cópia do projeto aberto e restaurar como projeto novo."""
    p = janela.page
    abrir_projeto(janela)
    janela.esperar("document.querySelectorAll('#ini-projetos .proj').length === 2")
    copia = tmp_path / "copia.zip"
    janela.api._janela.escolha = (str(copia),)
    janela.api.marcacao_salvar({"nome": "Trecho", "restrito": True, "geometry": {"type": "Point", "coordinates": [-36, -9]}})
    p.hover("#ini-projetos .proj >> nth=0")
    p.click("#ini-projetos .proj-copia >> nth=0")
    janela.esperar("document.getElementById('dlg-titulo').textContent.startsWith('Salvar uma cópia')")
    assert p.is_checked("input[name='copia-modo'][value='trabalho']")
    assert not p.is_checked("#copia-restritos") and "1 marcação" in p.text_content("#dlg-corpo")
    p.click("#dlg-pe .btn:not(.secundario)")
    janela.esperar("document.getElementById('dialogo').hidden")
    assert copia.is_file() and "Cópia salva e conferida" in janela.status()
    with zipfile.ZipFile(copia) as z:
        assert b"Trecho" not in z.read("sig/marcacoes.geojson")
    p.click("#ini-restaurar")
    janela.esperar("document.getElementById('dlg-titulo').textContent === 'Restaurar uma cópia'")
    assert "não tem os arquivos baixados" in p.text_content("#dlg-corpo")
    p.fill("#rc-nome", "Volta")
    p.click("#dlg-pe .btn:not(.secundario)")
    janela.esperar("document.getElementById('dlg-titulo').textContent === 'Abrir Volta?'")
    p.click("#dlg-pe .secundario")
    assert p.locator("#ini-projetos .proj", has_text="Volta").count() == 1
    assert (tmp_path / "projetos" / "volta" / "siapp.json").is_file()
    assert not janela.erros_js, janela.erros_js


def test_novidades_e_configuracao_de_atualizar(janela):
    p = janela.page
    p.click("#btn-ajuda")
    p.click("[data-ajuda='novidades']")
    janela.esperar("document.querySelector('#dlg-corpo h2') !== null")
    assert re.match(r"\d+\.\d+", p.text_content("#dlg-corpo h2"))
    p.keyboard.press("Escape")
    p.click("#btn-config")
    assert p.is_checked("#cfg-atualizar")
    p.uncheck("#cfg-atualizar")
    janela.esperar("prefs.atualizar_ao_abrir === false")
    assert janela.api._preferencias().ler()["atualizar_ao_abrir"] is False
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.59: Modelagem em receita, lateral ajustável
def test_modelo_3d_em_receita(janela):
    p = janela.page
    abrir_projeto(janela)
    clicar_aba(p, "modelo")
    # só o passo 1 aberto; os outros com uma linha do que está escolhido; Montar sempre à vista
    assert p.evaluate("[...document.querySelectorAll('#vista-bloco details.passo')].map(d => d.open)") == \
        [True, False, False, False, False]
    assert p.text_content("#bl-resumo-1") == "nenhum ainda"
    assert "escala" in p.text_content("#bl-resumo-2") and "160 células" in p.text_content("#bl-resumo-3")
    assert p.is_visible("#bl-montar") and p.is_hidden("#bl-m-estrutura")
    p.click("#bl-passo-3 > summary")
    p.fill("#bl-celulas", "90")
    p.dispatch_event("#bl-celulas", "input")
    assert "90 células" in p.text_content("#bl-resumo-3")
    p.select_option("#bl-nivel", "zonas")
    assert p.text_content("#bl-resumo-3").startswith("zonas produtoras")
    assert not janela.erros_js, janela.erros_js


def test_largura_da_barra_lateral(janela):
    p = janela.page
    abrir_projeto(janela)
    clicar_aba(p, "docs")
    lat = p.locator("#vista-docs > .lateral")
    caixa = lat.bounding_box()
    x, y = caixa["x"] + caixa["width"] - 2, caixa["y"] + 200
    p.mouse.move(x, y)
    p.mouse.down()
    p.mouse.move(x + 120, y, steps=4)
    p.mouse.up()
    janela.esperar("prefs.larguras && prefs.larguras.docs > 400")
    assert abs(lat.bounding_box()["width"] - (caixa["width"] + 120)) < 4
    assert janela.api._preferencias().ler()["larguras"]["docs"] == prefs_larg(p)
    p.mouse.dblclick(lat.bounding_box()["x"] + lat.bounding_box()["width"] - 2, y)
    janela.esperar("!prefs.larguras.docs")
    assert abs(lat.bounding_box()["width"] - caixa["width"]) < 4
    assert not janela.erros_js, janela.erros_js


def prefs_larg(p):
    return p.evaluate("prefs.larguras.docs")


# ---------------------------------------------------------------- 0.59: pedidos pequenos
def test_filtro_de_poco_na_lista_de_perfis(janela, tmp_path):
    from test_perfis import las_exemplo
    p = janela.page
    abrir_projeto(janela)
    for poco, nome in (("7-GMR-13-RN", "7gmr13.las"), ("1-AURI-12-RN", "auri.las")):
        pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / poco / "Perfis"
        pasta.mkdir(parents=True)
        las_exemplo(pasta / nome)
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 2")
    p.fill("#pf-poco-busca", "7-GMR-0013")
    assert p.locator("#lista-perfis > li:not([hidden])").count() == 1
    assert "1 de 2" in p.text_content("#pf-poco-n")
    p.fill("#pf-poco-busca", "zzz")
    assert p.locator("#lista-perfis > li:not([hidden])").count() == 0
    p.fill("#pf-poco-busca", "")
    assert p.locator("#lista-perfis > li:not([hidden])").count() == 2 and p.is_hidden("#pf-poco-n")
    assert not janela.erros_js, janela.erros_js


def test_so_os_destacados_e_arranjo_padrao(janela):
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    p.click("#aba-mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('poço')")
    p.fill("#dq-poco", "7-GMR-13-RN")
    p.click("#dq-form button[type=submit]")
    janela.esperar("!document.getElementById('dq-acoes').hidden")
    p.click("#dq-so")
    janela.esperar("!mapa.hasLayer(camadaPocos)")
    assert p.text_content("#dq-so") == "Mostrar todos"
    p.click("#dq-so")
    janela.esperar("mapa.hasLayer(camadaPocos)")
    assert janela.api._preferencias().ler()["lembrar_arranjo"] is False          # 0.59: reabre no padrão
    assert p.is_hidden("#cm-importar-ti")
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 1.8: filtros e cores da aba Mapa
def test_mapa_cores_novas_prontos_e_mais_filtros(janela):
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    with janela.api._banco.conexao() as c:
        c.execute("INSERT INTO agp_unidades (bacia, caminho, poco_id, topo) VALUES ('Potiguar', 'a', '1-AURI-12-RN', 500)")
    ir(p, "mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('3 poço(s) no mapa')")
    camada = "camadaPocos.getLayers().length === %d"
    # categoria do poço: legenda montada para o modo, com contagem; um clique esconde a classe
    p.select_option("#f-cor", "categoria")
    assert "(1)" in p.text_content("#legenda-mapa [data-cat='pioneiro']")
    assert "(2)" in p.text_content("#legenda-mapa [data-cat='desenv']")
    p.click("#legenda-mapa [data-cat='pioneiro']")
    janela.esperar(camada % 2)
    assert "1 escondido" in p.text_content("#mapa-resumo")
    # neutra: sem legenda, todos aparecem
    p.select_option("#f-cor", "neutra")
    janela.esperar(camada % 3)
    assert p.is_hidden("#legenda-mapa")
    for modo, cat in [("situacao", "abandonado"), ("prof", "p3"), ("decada", "d3"), ("pronto", "secao")]:
        p.select_option("#f-cor", modo)
        assert "(1)" in p.text_content(f"#legenda-mapa [data-cat='{cat}']"), modo
    # prontos para: só o poço com AGP com topos; bloco 3D pede também a trajetória
    p.click("#f-prontos [data-v='secao']")
    janela.esperar(camada % 1)
    p.click("#f-prontos [data-v='bloco']")
    janela.esperar(camada % 0)
    # mais filtros: fechado no início, conta os que estão em uso
    assert p.is_hidden("#f-mais-corpo")
    p.click("#f-mais")
    p.fill("#f-prof-de", "1000")
    p.dispatch_event("#f-prof-de", "change")
    janela.esperar("document.getElementById('f-mais').textContent === 'Mais filtros (1)'")
    # limpar filtros volta tudo
    p.click("#f-limpar")
    janela.esperar(camada % 3)
    assert p.text_content("#f-mais") == "Mais filtros" and p.input_value("#f-prof-de") == ""
    assert p.get_attribute("#f-prontos [data-v='secao']", "aria-pressed") == "false"
    # mostrar: baixados (nenhum) e de volta a todos
    p.click("#f-mostrar [data-v='baixados']")
    janela.esperar(camada % 0)
    p.click("#f-mostrar [data-v='todos']")
    janela.esperar(camada % 3)
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.60: ficha do poço em página inteira
def test_ficha_em_pagina_inteira(janela):
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    p.keyboard.press("Control+k")
    p.fill("#busca-poco", "gmr13")
    janela.esperar("document.querySelector('#busca-lista strong') !== null")
    p.keyboard.press("Enter")
    janela.esperar("document.getElementById('fi-titulo').textContent === '7-GMR-13-RN' && "
                   "!document.getElementById('fi-sub').textContent.includes('carregando')")
    # o título traz o campo por extenso; o que é sigla ou código fica como a ANP escreve
    assert p.text_content("#fi-campo") == "Campo de Guamaré"
    assert p.evaluate("['FAZENDA SANTA ROSA', 'FOZ DO VAZA-BARRIS', \"DIAS D'ÁVILA\", 'FAZENDA BELÉM CE', 'ÁREA DO BAS-48', "
                      "'PA-1POT1RN_POT-T-702', 'Rio Joanes', null].map(campoPorExtenso)") == [
        "Campo de Fazenda Santa Rosa", "Campo de Foz do Vaza-Barris", "Campo de Dias d'Ávila", "Campo de Fazenda Belém CE",
        "Área do BAS-48", "PA-1POT1RN_POT-T-702", "Campo de Rio Joanes", ""]
    assert p.is_visible("#mapa")
    largura_lado = p.locator("#ficha").bounding_box()["width"]
    p.click("#fi-cheia")
    janela.esperar("prefs.ficha_cheia === true")
    assert p.is_hidden("#mapa") and p.text_content("#fi-cheia") == "Ao lado do mapa"
    assert p.locator("#ficha").bounding_box()["width"] > largura_lado + 300
    p.click("#fi-fechar")
    assert p.is_visible("#mapa")                     # fechou a ficha: o mapa volta
    assert janela.api._preferencias().ler()["ficha_cheia"] is True
    assert not janela.erros_js, janela.erros_js


def test_ficha_mostra_o_principal_e_guarda_o_que_a_pessoa_abre(janela):
    """2.1: resultado, situação e profundidade em destaque; o resto em partes fechadas, que ficam como a pessoa deixou.
    O 0 do cadastro da ANP é falta de dado, não uma medida."""
    p = janela.page
    abrir_projeto(janela)
    with janela.api._banco.conexao() as c:
        for k in (1, 2):
            c.execute("INSERT INTO pocos (id, nome_anp, bacia, reclassificacao, situacao, prof_sondador, prof_vertical, mesa_rotativa, "
                      "cota_altimetrica, dados_anp) VALUES (?, ?, 'Recôncavo', 'SECO SEM INDÍCIOS', 'ARRASADO', 1500.5, 0, 120, 0, ?)",
                      (f"1-FI-{k}-BA", f"1-FI-{k}-BA", '{"TESTEMUNHO": "Existe"}'))
    p.click("#aba-mapa")
    p.evaluate("abrirFicha('1-FI-1-BA')")
    janela.esperar("document.getElementById('fi-s-cadastro') !== null")
    fatos = p.text_content("#fi-fatos")
    assert "Seco sem indícios" in fatos and "1.500,5 m" in fatos and "vertical" not in fatos
    cadastro = p.text_content("#fi-s-cadastro")
    assert "Prof. vertical" not in cadastro and "Cota" not in cadastro and "120 m" in cadastro and "testemunho" in cadastro
    aberta = "document.getElementById('fi-s-cadastro').open"
    assert p.evaluate(aberta) is False
    p.click("#fi-s-cadastro > summary")
    janela.esperar("prefs.ficha_secoes && prefs.ficha_secoes.cadastro === true")
    p.evaluate("abrirFicha('1-FI-2-BA')")
    janela.esperar("document.getElementById('fi-s-cadastro') !== null && document.getElementById('fi-titulo').textContent === '1-FI-2-BA'")
    assert p.evaluate(aberta) is True
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.61: trocar de aba sem recarregar à toa
def test_aba_so_recarrega_quando_o_projeto_muda(janela):
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    for _ in range(2):                                         # o projeto acaba de abrir: deixa assentar
        ir(p, "perfis")
        ir(p, "docs")
        p.wait_for_timeout(300)
    p.evaluate("window.__n = 0; const f = AO_ABRIR_ABA.perfis; AO_ABRIR_ABA.perfis = () => { window.__n++; f(); }; 0")
    ir(p, "perfis")
    ir(p, "docs")
    p.wait_for_timeout(400)
    assert p.evaluate("window.__n") == 0                       # nada mudou: não releu
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")  # o projeto mudou
    ir(p, "perfis")
    janela.esperar("window.__n === 1")
    p.keyboard.press("F5")                                    # F5 força
    janela.esperar("window.__n === 2")
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.62: mapa leve com o cadastro inteiro
def test_mapa_reaproveita_marcadores_e_abre_ficha_pelo_grupo(janela):
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    ir(p, "mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('poço')")
    p.select_option("#f-bacia", "")
    janela.esperar("camadaPocos.getLayers().length === 3")
    m1 = p.evaluate("marcadores.get('7-GMR-13-RN')._leaflet_id")
    p.select_option("#f-bacia", "Potiguar")
    janela.esperar("camadaPocos.getLayers().length === 2")
    assert p.evaluate("marcadores.get('7-GMR-13-RN')._leaflet_id") == m1          # o mesmo marcador, não um novo
    assert p.evaluate("pocosMapa.find(x => x.id === '1-AURI-12-RN').campo") == "AURIZÔNIA"   # dicionário desfeito
    janela.esperar("!mapa._animatingZoom")                                       # o enquadramento da bacia terminou
    p.evaluate("mapa.setView([-5.11, -36.33], 12, {animate: false})")
    pt = p.evaluate("(() => { const r = document.getElementById('mapa').getBoundingClientRect(); "
                    "const c = mapa.latLngToContainerPoint([-5.11, -36.33]); return [r.left + c.x, r.top + c.y]; })()")
    p.mouse.move(pt[0], pt[1])
    p.mouse.click(pt[0], pt[1])                                                    # clique de verdade no canvas
    janela.esperar("document.getElementById('fi-titulo').textContent === '7-GMR-13-RN'")
    p.evaluate("marcadores.get('7-GMR-13-RN').fire('mouseover', {}, true)")
    assert p.evaluate("marcadores.get('7-GMR-13-RN').getTooltip().getContent()") == "7-GMR-13-RN · GUAMARÉ"
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.63: fontes e prioridade num lugar só
def test_fontes_e_prioridade_na_configuracao(janela):
    p = janela.page
    abrir_projeto(janela)
    p.click("#btn-config")
    p.click("[data-cfg='fontes']")
    janela.esperar("document.querySelectorAll('#fp-zonas li').length === 7 && "
                   "document.querySelectorAll('#fp-contagens tr').length === 3")
    assert p.is_disabled("#fp-zonas li[data-fonte='tabela'] input")          # sem tabela importada
    p.locator("#fp-zonas li[data-fonte='fluido'] input").uncheck()             # grava na hora
    janela.esperar("historicoStatus.some((m) => m.texto.startsWith('Fontes das zonas'))")
    assert "fluido" not in janela.api.fontes_prioridade()["zonas"]["ligadas"]
    p.locator("#fp-zonas li[data-fonte='agp_zonas'] button", has_text="↑").click()
    janela.esperar("document.querySelectorAll('#fp-zonas li')[5].dataset.fonte === 'agp_zonas'")
    assert janela.api.fontes_prioridade()["zonas"]["ordem"][5] == "agp_zonas"
    p.keyboard.press("Escape")
    # a Modelagem mostra o resumo do projeto e manda as fontes ligadas
    ir(p, "interp", "bloco")
    p.select_option("#bl-nivel", "zonas")
    janela.esperar("document.querySelector('#bz-fontes li.fp-desligada') !== null")
    assert "Análise de fluido" in p.text_content("#bz-fontes li.fp-desligada:last-child") or \
        "não usada" in p.text_content("#bz-fontes")
    assert "fluido" not in p.evaluate("lerZonasBloco().fontes")
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.64: navegar no perfil
def test_perfil_roda_so_depois_de_clicar_navegador_e_escala(janela, tmp_path):
    from test_perfis import las_exemplo
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-GMR-13-RN" / "Perfis"
    pasta.mkdir(parents=True)
    las_exemplo(pasta / "7gmr13.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 1")
    p.click("#lista-perfis button")
    janela.esperar("document.querySelectorAll('#pf-trilhas canvas:not(#pf-nav)').length === 3", 30)
    p.click("#pf-mais")                                                         # janela menor que o poço
    janela.esperar("pf.buf && pf.buf.faixa < (pf.limites[1] - pf.limites[0]) * 0.6")
    cv = p.locator("#pf-trilhas canvas:not(#pf-nav)").nth(1)
    cx = cv.bounding_box()
    topo0 = p.evaluate("pf.topo")
    p.mouse.move(cx["x"] + 30, cx["y"] + 80)
    p.mouse.wheel(0, 300)                                                       # sem clicar: a página rola
    p.wait_for_timeout(300)
    assert p.evaluate("pf.topo") == topo0
    assert p.is_visible("#pf-dica-roda")
    cv.scroll_into_view_if_needed()
    cx = cv.bounding_box()
    p.mouse.click(cx["x"] + 30, cx["y"] + 80)                                  # clicou: a roda anda no perfil
    assert p.evaluate("pf.ativo")
    chamadas = p.evaluate("window.__n = 0; const f = api.grafico_perfil; api.grafico_perfil = (...a) => { window.__n++; return f(...a); }; 0")
    p.mouse.wheel(0, 100)
    janela.esperar(f"pf.topo > {topo0}")
    p.wait_for_timeout(300)
    assert p.evaluate("window.__n") <= 1                                        # anda sem pedir tudo de novo ao motor
    p.keyboard.press("PageDown")
    janela.esperar(f"pf.topo > {topo0} + (pf.base - pf.topo) * 0.5")
    # navegador: clicar perto do topo leva a janela para lá
    p.locator("#pf-nav").scroll_into_view_if_needed()
    nav = p.locator("#pf-nav").bounding_box()
    p.mouse.click(nav["x"] + 10, nav["y"] + 3)
    janela.esperar("Math.abs(pf.topo - pf.limites[0]) < 1e-6")
    p.select_option("#pf-escala", "200")
    janela.esperar("document.getElementById('pf-escala').value === '200'")
    assert not janela.erros_js, janela.erros_js


def test_modelo_3d_caixa_aberta_aparece_acima_do_pe(janela):
    """0.64: abrir uma caixa da lateral da Modelagem rola a lateral até ela aparecer, acima do pé fixo (Montar)."""
    p = janela.page
    p.set_viewport_size({"width": 1280, "height": 720})
    abrir_projeto(janela)
    ir(p, "interp", "bloco")
    p.evaluate("document.querySelectorAll('#bl-passo-1, #bl-passo-2').forEach((d) => d.open = true)")
    p.wait_for_timeout(300)
    p.evaluate("document.getElementById('bl-passo-3').closest('.lateral').scrollTop = 0")
    p.locator("#bl-passo-3 > summary").click()
    p.wait_for_timeout(900)
    visivel = p.evaluate("""(() => {
      const d = document.getElementById('bl-passo-3'), col = d.closest('.lateral');
      const pe = col.querySelector('.etapa-montar');
      const fundo = col.getBoundingClientRect().bottom - (pe ? pe.getBoundingClientRect().height : 0);
      const r = d.getBoundingClientRect(), s = d.querySelector('summary').getBoundingClientRect();
      return { titulo: s.top >= col.getBoundingClientRect().top - 1, rolou: col.scrollTop > 0,
               cabe: r.bottom <= fundo + 2 || s.top <= col.getBoundingClientRect().top + 12 };
    })()""")
    assert visivel == {"titulo": True, "rolou": True, "cabe": True}, visivel
    assert not janela.erros_js, janela.erros_js


# ---------------------------------------------------------------- 0.65: "Ver arquivos" da ficha num passo só
def test_ver_arquivos_da_ficha_conecta_e_abre_o_poco(janela, monkeypatch):
    from test_levantamento import PDF, ClienteFalso
    from test_pocos import csv_exemplo
    from motor import pocos as mpo
    from motor import reate

    class Falso(ClienteFalso):
        mapear_poco = reate.ClienteREATE.mapear_poco

    cam = "/POCO/Categoria-7/Categoria-7_parte1/7-GMR-13-RN/"
    falso = Falso({cam + "Pasta de Poco/pasta.pdf": PDF, "/POCO/Categoria-1/1-AURI-12-RN/Perfil/a.las": b"x"})
    conexoes = []
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia",
                        classmethod(lambda cls, bacia, **kw: conexoes.append(bacia) or falso))
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    mpo.registrar_reate(janela.api._banco, "Potiguar", "Categoria-7",
                        [{"nome": "7-GMR-13-RN", "caminho": cam, "parte": "Categoria-7_parte1"}])
    p.click("#aba-mapa")
    p.evaluate("abrirFicha('7-GMR-13-RN')")
    janela.esperar("document.getElementById('fi-titulo').textContent === '7-GMR-13-RN'")
    abrir_partes(p)
    p.locator("#ficha button", has_text="Ver arquivos").click()       # bacia não conectada, categoria não listada
    janela.esperar("!document.getElementById('gaveta').hidden && "
                   "document.getElementById('g-titulo').textContent === '7-GMR-13-RN'", 30)
    janela.esperar("document.getElementById('g-arvore').textContent.includes('Pasta de Poco')", 30)
    assert p.is_visible("#vista-dados")
    assert "só este poço" in p.text_content("#resumo-pocos")
    assert p.input_value("#sel-bacia") == "Potiguar" and p.locator("#lista-cat button").count() == 2
    assert p.locator("#lista-cat button.ativa").text_content() == "Categoria-7"
    # de novo, já conectado: não reconecta
    n = len(conexoes)
    p.click("#aba-mapa")
    p.locator("#ficha button", has_text="Ver arquivos").click()
    janela.esperar("document.getElementById('g-arvore').textContent.includes('Pasta de Poco')", 30)
    assert len(conexoes) == n
    assert not janela.erros_js, janela.erros_js


def test_apoie_o_projeto_so_quando_configurado(janela, tmp_path, monkeypatch):
    from ponte import base
    p = janela.page
    rec = tmp_path / "recursos"
    rec.mkdir()
    (rec / "doacao.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr(base, "PASTA_RECURSOS", str(rec))
    p.evaluate("prepararDoacao().then(() => 0)")
    janela.esperar("document.getElementById('menu-doacao').hidden")      # sem chave nem link: escondida
    assert p.evaluate("document.getElementById('ini-doe').hidden")           # 1.2: nem a xícara do Início
    (rec / "doacao.json").write_text(json.dumps({"pix": {"chave": "a@b.com", "nome": "Fulano", "cidade": "Maceio"},
                                                 "links": [{"rotulo": "Apoia", "url": "https://exemplo.org/siapp"}]}),
                                     encoding="utf-8")
    p.evaluate("prepararDoacao().then(() => 0)")
    janela.esperar("!document.getElementById('menu-doacao').hidden")
    p.click("#btn-ajuda")
    p.click("#menu-doacao")
    janela.esperar("document.getElementById('doacao-pix-codigo') !== null")
    assert p.input_value("#doacao-pix-chave") == "a@b.com"
    assert p.input_value("#doacao-pix-codigo").startswith("000201")
    assert p.get_attribute(".doacao-links a", "href") == "https://exemplo.org/siapp"
    p.keyboard.press("Escape")
    p.click("#btn-ajuda")
    p.click("[data-ajuda='sobre']")
    assert "Apoie o projeto" in p.text_content("#dlg-pe")
    assert not janela.erros_js, janela.erros_js


def test_doacao_a_vista_no_inicio(janela, tmp_path, monkeypatch):
    """1.2: a xícara "Doe" fica ao lado dos projetos, no Início, e abre a mesma tela de doação."""
    from ponte import base
    p = janela.page
    rec = tmp_path / "recursos"
    rec.mkdir()
    (rec / "doacao.json").write_text(json.dumps({"pix": {"chave": "a@b.com", "nome": "Fulano", "cidade": "Maceio"}}),
                                     encoding="utf-8")
    monkeypatch.setattr(base, "PASTA_RECURSOS", str(rec))
    p.evaluate("prepararDoacao().then(() => 0)")
    p.click("#aba-projeto")
    janela.esperar("!document.getElementById('ini-doe').hidden")
    assert p.is_visible("#ini-doe") and "Doe" in p.text_content("#ini-doe")
    # na mesma linha dos projetos, à direita deles
    caixa_doe = p.locator("#ini-doe").bounding_box()
    caixa_proj = p.locator("#ini-projetos").bounding_box()
    assert caixa_doe["x"] >= caixa_proj["x"] + caixa_proj["width"] - 1
    assert abs(caixa_doe["y"] - caixa_proj["y"]) < 2
    p.click("#ini-doe")
    janela.esperar("document.getElementById('doacao-pix-chave') !== null")
    assert p.input_value("#doacao-pix-chave") == "a@b.com"
    assert not janela.erros_js, janela.erros_js


def test_mascote_abre_como_usar(janela):
    """1.2: o mascote no canto do Início abre "Como usar o SIAPP"; cada assunto tem pose, passos e atalho."""
    p = janela.page
    p.click("#aba-projeto")
    assert p.is_visible("#mascote-ajuda")
    assert p.evaluate("document.querySelector('#mascote-ajuda img').naturalWidth") > 0     # a imagem carregou
    p.click("#mascote-ajuda")
    janela.esperar("!document.getElementById('dialogo').hidden")
    assert p.text_content("#dlg-titulo") == "Como usar o SIAPP"
    temas = p.locator(".cu-tema-btn")
    assert temas.count() == p.evaluate("COMO_USAR.length") >= 8
    assert p.get_attribute(".cu-tema-btn[data-tema='inicio']", "aria-current") == "true"
    for i in range(temas.count()):
        temas.nth(i).click()
        assert p.locator(".cu-passos li").count() >= 3
        janela.esperar("document.querySelector('.cu-masc').complete && document.querySelector('.cu-masc').naturalWidth > 0")
    # o atalho fecha a ajuda e leva à aba
    p.click(".cu-tema-btn[data-tema='documentos']")
    p.click(".cu-ir")
    assert p.evaluate("document.getElementById('dialogo').hidden")
    assert p.is_visible("#vista-docs")
    # o mascote só fica no Início
    assert not p.is_visible("#mascote-ajuda")
    # e o menu Ajuda também abre a mesma ajuda
    p.click("#btn-ajuda")
    p.click("#menu-como-usar")
    janela.esperar("document.querySelector('.cu-tema-btn') !== null")
    assert not janela.erros_js, janela.erros_js


def test_tela_de_apoio_com_quem_faz_valores_e_qr(janela):
    """1.3: a tela de apoio do repositório: mascote, quem faz o SIAPP, valores com QR Code e outras formas de ajudar."""
    p = janela.page
    p.evaluate("prepararDoacao().then(() => 0)")
    janela.esperar("!document.getElementById('menu-doacao').hidden")
    p.evaluate("abrirDoacao()")
    janela.esperar("document.getElementById('doacao-qr') !== null && document.getElementById('doacao-qr').naturalWidth > 0")
    assert "opcional" in p.text_content(".apoio-opcional")
    assert "Ruan da Silva Nobre" in p.text_content(".apoio-sobre")
    assert p.locator(".apoio-pub a").count() >= 1 and p.locator(".apoio-linkedin a").count() == 1
    # começa sem valor escolhido; o código é o de sempre
    assert p.locator(".apoio-valor[aria-pressed='true']").count() == 0
    assert "5405" not in p.input_value("#doacao-pix-codigo")
    rotulos = [t.strip() for t in p.locator(".apoio-valor strong").all_text_contents()]
    assert rotulos == ["Um cafezinho", "Um lanche", "Uma tarde de código"]
    p.click(".apoio-valor >> nth=1")
    janela.esperar("document.getElementById('doacao-pix-codigo').value.includes('540515.00')")
    assert p.get_attribute(".apoio-valor >> nth=1", "aria-pressed") == "true"
    assert "15,00" in p.text_content("#doacao-valor")
    p.fill("#doacao-outro", "7,5")
    p.click(".apoio-outro button")
    janela.esperar("document.getElementById('doacao-pix-codigo').value.includes('54047.50')")
    assert p.locator(".apoio-valor[aria-pressed='true']").count() == 0
    # outras formas de ajudar: na aba "Sem dinheiro", com o caminho para a Comunidade
    assert not p.is_visible(".apoio-outras")
    p.click(".apoio-aba[data-aba='outras']")
    assert p.is_visible(".apoio-outras") and not p.is_visible(".apoio-pix")
    assert p.locator(".apoio-outras li").count() == 5
    # numa tela de notebook (1366 × 768), nada fica cortado: as duas abas cabem sem rolar
    p.set_viewport_size({"width": 1366, "height": 768})
    cabe = "(() => { const c = document.getElementById('dlg-corpo'); return c.scrollHeight <= c.clientHeight + 1; })()"
    assert p.evaluate(cabe)
    p.click(".apoio-aba[data-aba='pix']")
    assert p.evaluate(cabe)
    p.click(".apoio-aba[data-aba='outras']")
    p.click(".apoio-outras .link-botao")
    assert p.evaluate("document.getElementById('dialogo').hidden")
    assert not janela.erros_js, janela.erros_js


def test_comunidade_no_topo_avisa_base_nova_e_liga_o_dado_a_pagina(janela, monkeypatch, tmp_path):
    """1.3: a Comunidade é aba do topo; base nova no GitHub aparece com o que entrou; o dado da comunidade abre a
    página do mesmo documento baixado aqui (pelo SHA-256), e o poço ganha a marca da comunidade no mapa."""
    from base_util import montar_base
    from motor import banco as mb
    from motor import comunidade as mc
    p = janela.page
    assert p.is_visible("#aba-comunidade") and p.is_hidden("#aba-comunidade-aviso")
    assert not p.locator(".menu-pop #aba-comunidade").count()             # botão próprio, fora dos menus
    # alguém transcreveu um dado no documento x.pdf; a base com o pacote foi publicada
    outro = mb.Banco(str(tmp_path / "outro.sqlite"))
    outro.registrar_arquivo("bruto/P/x.pdf", bacia="Potiguar", poco_id="7-GMR-13-RN", sha256="cd" * 32,
                            caminho_remoto="/POCO/C7/7-GMR-13-RN/x.pdf", tipo="documento")
    outro.salvar_fato({"poco_id": "7-GMR-13-RN", "tipo": "topo_formacao", "nome": "Açu", "prof_topo": 512.5,
                       "fonte_rel": "bruto/P/x.pdf", "pagina": 3})
    pacote = mc.montar_pacote(outro, {"nome": "Maria Souza", "instituicao": "UFRN"}, "1.3.0")
    resumo = {"formato": "siapp-dados-resumo", "versao_base": "v2026.11.0", "contagens": {"contribuicoes": 1},
              "pacotes": [{"id": pacote["id"], "autor": "Maria Souza", "instituicao": "UFRN", "correcoes": 0,
                           "palavras": 0, "fatos": 1, "interpretacoes": 0, "pocos": ["7-GMR-13-RN"]}]}
    monkeypatch.setattr(mc, "consultar_base", lambda *a, **k: {"versao": "v2026.11.0", "resumo": resumo,
                                                               "publicada_em": "2026-11-21T10:00:00Z"})
    abrir_projeto(janela)
    janela.esperar("!document.getElementById('aba-comunidade-aviso').hidden")
    assert "base nova da comunidade (v2026.11.0)" in janela.status()
    ir(p, "comunidade")
    janela.esperar("!document.getElementById('com-novidade').hidden")
    texto = p.text_content("#com-novidade")
    assert "v2026.11.0" in texto and "Maria Souza (UFRN)" in texto and "1 dado(s) transcrito(s)" in texto
    assert "7-GMR-13-RN" in texto and p.is_checked("#com-auto")
    # "Atualizar pela internet" aplica a base (o download é trocado por uma cópia local)
    montar_base(str(tmp_path / "pub.sqlite"), [pacote], "v2026.11.0")

    def baixar(destino, *a, **k):
        import shutil
        shutil.copy(tmp_path / "pub.sqlite", destino)
        return {"versao": "v2026.11.0", "publicada_em": "2026-11-21T10:00:00Z"}
    monkeypatch.setattr(mc, "baixar_base", baixar)
    p.click("#btn-base")
    janela.esperar("document.getElementById('com-novidade').hidden")
    assert p.is_hidden("#aba-comunidade-aviso") and "Base v2026.11.0 aplicada" in janela.status()
    # o mesmo documento, baixado aqui noutra pasta: o dado da comunidade aponta para a página
    janela.api._banco.registrar_arquivo("bruto/Potiguar/outra/x.pdf", bacia="Potiguar", poco_id="7-GMR-13-RN",
                                        sha256="cd" * 32, tipo="documento")
    ir(p, "mapa")
    p.evaluate("abrirFicha('7-GMR-13-RN')")
    janela.esperar("document.querySelector('#fi-corpo table.fatos button.link-botao') !== null")
    assert "1 da comunidade" in p.text_content("#fi-corpo")
    assert "Abrir x.pdf, página 3" in p.get_attribute("#fi-corpo table.fatos button.link-botao", "title")
    assert not janela.erros_js, janela.erros_js


def test_aviso_de_versao_nova_do_siapp(janela, monkeypatch):
    """1.3: ao abrir, versão nova no GitHub vira um aviso no canto, um ponto no botão Ajuda e o item "Atualizar o
    SIAPP"; a janela mostra o que mudou. Rodando do código (como nos testes), não instala: mostra a página."""
    from motor import atualizacao as mat
    from motor import projeto as mp
    info = {"versao": "9.1.0", "atual": mp.VERSAO_SIAPP, "nova": True, "publicada_em": "2026-12-01T10:00:00Z",
            "notas": "### Adicionado\n- **Mapa** mais rápido.\n  Muito mais.\n### Corrigido\n- Um erro.",
            "pagina": "https://github.com/SIAPP-Pocos/SIAPP/releases/tag/v9.1.0",
            "instalador": {"nome": "SIAPP-9.1.0-instalador.exe", "url": "u", "bytes": 80_000_000, "sha256": ""}}
    monkeypatch.setattr(mat, "consultar", lambda *a, **k: info)
    p = janela.page
    janela.esperar("document.getElementById('status').textContent.startsWith('Pronto')")
    janela.api._guardar_estado_versao(consulta={})              # a consulta da abertura (sem versão) fica para trás
    p.evaluate("procurarVersaoNova(false)")                       # o que roda 2,5 s depois de abrir
    janela.esperar("document.querySelector('#avisos .aviso-versao') !== null")
    assert "Saiu o SIAPP 9.1.0" in p.text_content("#avisos .aviso-versao")
    assert "com-aviso" in p.get_attribute("#btn-ajuda", "class")
    p.click("#avisos .aviso-versao .btn:not(.secundario)")
    janela.esperar("!document.getElementById('dialogo').hidden")
    corpo = p.text_content("#dlg-corpo")
    assert "Saiu o SIAPP 9.1.0!" in corpo and "Mapa mais rápido. Muito mais." in corpo and "Um erro." in corpo
    assert "git pull" in corpo and p.locator("#versao-atualizar").count() == 0        # do código: não instala
    assert p.get_attribute("#dlg-pe a.btn", "href") == info["pagina"]
    p.click("#dlg-pe >> text=Pular esta versão")
    janela.esperar("document.getElementById('dialogo').hidden")
    assert "com-aviso" not in p.get_attribute("#btn-ajuda", "class")
    p.click("#btn-ajuda")
    assert p.is_visible("#menu-versao-nova") and "9.1.0" in p.text_content("#menu-versao-nova")
    p.keyboard.press("Escape")
    # Configurações: a caixa de avisar fica ligada; o "git pull do atalho" aparece só rodando do código
    assert janela.api._preferencias().ler()["avisar_versao_nova"] is True
    assert not janela.erros_js, janela.erros_js


def test_enviar_para_a_comunidade_pelo_github(janela, monkeypatch):
    """1.4: Enviar para a comunidade: entra no GitHub por código (uma vez), confirma o que vai e acompanha."""
    import time as _time

    from motor import envio as me
    from test_comunidade import fazer_trabalho
    monkeypatch.setattr(me, "iniciar_login", lambda: {"device_code": "dc", "codigo": "WDJB-MJHT",
                                                      "url": "https://github.com/login/device",
                                                      "expira_em_s": 900, "intervalo": 5})
    monkeypatch.setattr(me, "aguardar_login", lambda *a, **k: _time.sleep(0.8) or {
        "access_token": "t", "refresh_token": "r", "expira_em": _time.time() + 3600, "renovar_ate": 9e12})
    monkeypatch.setattr(me, "usuario", lambda t: {"login": "maria", "nome": "Maria Souza", "id": 9})
    enviados = []
    monkeypatch.setattr(me, "enviar", lambda token, pacote, itens, pocos, progresso=None: enviados.append(pacote) or {
        "numero": 12, "url": "https://github.com/SIAPP-Pocos/Comunidade/issues/12", "partes": 1, "sha256": "x"})
    situacoes = iter([{"estado": "aceito", "rotulo": "Aceito: entra na próxima base", "url": "https://x/pull/13"}])
    monkeypatch.setattr(me, "situacao", lambda n, token=None: next(situacoes))
    p = janela.page
    abrir_projeto(janela)
    janela.api.definir_autor("Maria Souza", "UFRN")
    fazer_trabalho(janela.api._banco)
    ir(p, "comunidade")
    janela.esperar("document.getElementById('com-github').textContent.includes('entre com uma conta')")
    p.evaluate("""window.__codigo = ''; new MutationObserver(() => { const c = document.getElementById('gh-codigo');
                   if (c) window.__codigo = c.textContent; }).observe(document.body, {subtree: true, childList: true})""")
    p.click("#btn-enviar-com")
    janela.esperar("document.getElementById('envio-confirmar') !== null")          # entrou: vem a confirmação
    assert p.evaluate("window.__codigo") == "WDJB-MJHT"                            # o código apareceu antes
    corpo = p.text_content("#dlg-corpo")
    assert "Maria Souza (UFRN)" in corpo and "1 dado(s) transcrito(s)" in corpo and "@maria" in corpo
    assert "7-GMR-13-RN" in corpo
    p.click("#envio-confirmar")
    janela.esperar("document.getElementById('dialogo').hidden")
    assert "pedido nº 12" in janela.status() and len(enviados) == 1
    assert enviados[0]["autor"]["nome"] == "Maria Souza"
    janela.esperar("!document.getElementById('com-envios').hidden")
    assert "Recebido, sendo conferido" in p.text_content("#com-envios")
    assert "@maria" in p.text_content("#com-github")
    envios = janela.api._envios()
    envios[0]["verificado_em"] = 0
    janela.api._guardar_envios(envios)
    p.evaluate("carregarEnvios(true)")
    janela.esperar("document.getElementById('com-envios').textContent.includes('Aceito')")
    assert "foi aceito" in janela.status()
    assert not janela.erros_js, janela.erros_js


def test_mensagem_leva_ao_arquivo_e_pastas_mostram_o_que_saiu(janela, monkeypatch):
    """1.5: "Salvo… exportacoes/x.csv" na linha de baixo leva até o arquivo; o botão Pastas ganha um ponto e lista o
    que acabou de sair; o aviso e o histórico têm "Mostrar na pasta"."""
    from ponte import arquivos as pa
    abertos = []
    monkeypatch.setattr(pa, "_mostrar_no_sistema", abertos.append)
    p = janela.page
    abrir_projeto(janela)
    import os
    pasta = janela.api._projeto.pasta
    os.makedirs(os.path.join(pasta, "exportacoes"), exist_ok=True)
    open(os.path.join(pasta, "exportacoes", "curvas.csv"), "w").close()
    assert "Pastas" in p.text_content("#btn-exportacoes")
    p.evaluate("status('Salvo na pasta do projeto: exportacoes/curvas.csv', 'ok')")
    assert "com-pasta" in p.get_attribute("#status", "class")
    assert "com-aviso" in p.get_attribute("#btn-exportacoes", "class")
    p.click("#status")
    for _ in range(50):
        janela.descarregar()
        if abertos:
            break
        p.wait_for_timeout(100)
    assert abertos and abertos[-1].endswith("curvas.csv")
    p.click("#btn-exportacoes")
    janela.esperar("document.querySelector('#exp-lista .recente') !== null")
    assert "Acabou de sair" in p.text_content("#exp-lista") and "curvas.csv" in p.text_content("#exp-lista .recente")
    assert "bruto" in p.text_content("#exp-lista")
    assert "com-aviso" not in p.get_attribute("#btn-exportacoes", "class")
    p.click("#exp-fechar")
    p.click("#btn-historico")
    assert p.locator("#hist-lista .link-botao").count() >= 1
    # mensagem comum (sem caminho): a linha de baixo continua abrindo o histórico
    p.evaluate("status('O texto foi lido', 'ok')")
    assert "com-pasta" not in (p.get_attribute("#status", "class") or "")
    assert not janela.erros_js, janela.erros_js



def test_perfil_regua_leitura_tela_cheia_e_teste_a_cabo(janela, tmp_path):
    """1.5: clique fixa a régua (barra com os valores); o cartão de leitura mostra uma curva por linha, com unidade;
    arrastar e "Aproximar neste trecho" muda a janela; tela cheia e Esc; o teste a cabo (RFT) vai para a ficha."""
    from test_perfis import las_exemplo
    p = janela.page
    abrir_projeto(janela)
    pasta = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / "7-GMR-13-RN" / "Perfis"
    pasta.mkdir(parents=True)
    las_exemplo(pasta / "7gmr13.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    janela.api._banco.registrar_arquivo("bruto/Potiguar/7-GMR-13-RN/Teste de Formacao a Cabo/7gmr13_rft-1.dlis",
                                        bacia="Potiguar", poco_id="7-GMR-13-RN", tipo="perfil", bytes_=1000)
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length === 2")
    assert "pressões (teste a cabo)" in p.text_content("#lista-perfis li:last-child")
    assert "teste(s) de formação a cabo" in p.text_content("#pf-resumo")
    p.click("#lista-perfis li:first-child button")
    janela.esperar("document.querySelectorAll('#pf-trilhas canvas:not(#pf-nav)').length === 3", 30)
    assert p.is_visible("#pf-mouse") and "arraste" in p.text_content("#pf-mouse")
    cv = p.locator("#pf-trilhas canvas:not(#pf-nav)").nth(1)
    cx = cv.bounding_box()
    p.mouse.move(cx["x"] + 30, cx["y"] + 120)
    assert p.is_visible("#pf-leitura")
    assert p.locator("#pf-leitura .pf-leit-mnem").count() == 2 and " m" in p.text_content("#pf-leitura .pf-leit-cab")
    p.mouse.click(cx["x"] + 30, cx["y"] + 120)                                 # régua
    janela.esperar("!document.getElementById('pf-regua').hidden")
    assert p.evaluate("pf.regua !== null") and "GR" in p.text_content("#pf-regua")
    p.mouse.move(cx["x"] + 30, cx["y"] + 200)
    assert "da régua" in p.text_content("#pf-leitura")
    p.click("#pf-regua >> text=Tirar a régua")
    assert p.is_hidden("#pf-regua")
    # arrastar e aproximar
    cv = p.locator("#pf-trilhas canvas:not(#pf-nav)").nth(1)
    cx = cv.bounding_box()
    faixa0 = p.evaluate("pf.base - pf.topo")
    p.mouse.move(cx["x"] + 30, cx["y"] + 100)
    p.mouse.down()
    p.mouse.move(cx["x"] + 30, cx["y"] + 200)
    p.mouse.up()
    p.click("#pf-acoes-faixa >> text=Aproximar neste trecho")
    janela.esperar(f"pf.base - pf.topo < {faixa0} * 0.5")
    # tela cheia
    p.click("#pf-tela-cheia")
    assert "pf-tela-cheia" in p.get_attribute("#pf-painel", "class")
    assert p.is_hidden(".pf-ferramentas") and "Sair" in p.text_content("#pf-tela-cheia")
    p.keyboard.press("Escape")
    p.keyboard.press("Escape")
    janela.esperar("!document.getElementById('pf-painel').classList.contains('pf-tela-cheia')")
    # o teste a cabo leva à ficha do poço
    p.click("#lista-perfis li:last-child button")
    janela.esperar("document.getElementById('status').textContent.includes('teste de formação a cabo')")
    assert not janela.erros_js, janela.erros_js


def test_leitura_lado_a_lado_linha_a_linha_editor_e_dados_do_poco(janela, tmp_path):
    """1.6.0: a página aberta toma o lugar da busca; texto e dados do poço em abas ao lado da
    imagem; editor com "leu errado" × "está certa"; anotação como padrão."""
    p = janela.page
    abrir_projeto(janela)
    rels = _docs_de_teste(janela, tmp_path)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 3")
    p.evaluate(f"abrirPagina({rels[0]!r}, 1, '')")
    janela.esperar("document.getElementById('pg-num').textContent === 'pág 1 de 3'")
    janela.esperar("document.getElementById('pg-img').complete && document.getElementById('pg-img').naturalWidth > 0")
    # lado a lado: a busca sai da frente; imagem e texto visíveis juntos
    assert not p.is_visible("#busca") and p.is_visible("#pg-quadro") and p.is_visible("#pg-texto")
    img, txt = p.locator("#pg-col-img").bounding_box(), p.locator("#pg-col-lado").bounding_box()
    assert txt["x"] >= img["x"] + img["width"] - 2 and abs(txt["y"] - img["y"]) < 5
    assert "ativa" in p.get_attribute("#pg-aba-texto", "class") and not p.is_visible("#tr-box")
    # a busca volta por cima e o Esc a fecha
    p.click("#pg-busca")
    assert p.is_visible("#busca")
    p.keyboard.press("Escape")
    assert not p.is_visible("#busca") and p.is_visible("#painel-pagina")
    # editor: duas perguntas separadas e a palavra recortada da imagem
    p.locator("#pg-texto .pal", has_text="circulacao").click()
    assert p.is_visible("#editor .ed-errado") and p.is_visible("#editor .ed-certo")
    assert "Corrigir em todos os documentos" in p.text_content("#ed-form")
    assert "palavra-chave da busca" in p.text_content("#editor .ed-certo")
    if p.evaluate("(paginaAtual.palavras || []).length"):
        assert p.is_visible("#ed-recorte") and "url(" in p.get_attribute("#ed-recorte", "style")
    p.click("#ed-adicionar")
    janela.esperar("document.getElementById('dic-palavras').textContent.includes('circulacao')")
    # dados do poço: anotação é o padrão; cada tipo mostra os seus campos e onde aparece
    p.click("#pg-aba-dados")
    assert p.is_visible("#tr-box") and not p.is_visible("#pg-texto-box")
    assert p.input_value("#tr-tipo") == "observacao"
    assert "Só fica guardado" in p.text_content("#tr-uso") and p.is_visible("#tr-valor")
    p.select_option("#tr-tipo", "topo_formacao")
    assert p.text_content("#tr-nome-txt") == "Formação" and not p.is_visible("#tr-valor")
    assert "Correlação" in p.text_content("#tr-uso")
    p.select_option("#tr-tipo", "observacao")
    p.fill("#tr-nome", "Peso da lama")
    p.fill("#tr-valor", "9,2")
    p.fill("#tr-unidade", "lb/gal")
    p.click("#tr-form button[type=submit]")
    janela.esperar("document.getElementById('tr-n').textContent === '1'")
    f = janela.api._banco.fatos(fonte_rel=rels[0], pagina=1)[0]
    assert f["tipo"] == "observacao" and f["valor"] == "9,2" and f["nome"] == "Peso da lama"
    assert "Anotação" in p.text_content("#tr-lista")
    assert not janela.erros_js, janela.erros_js


def test_tirar_o_que_nao_e_texto_e_juntar_so_nesta_pagina(janela, tmp_path):
    """1.6.1: logo lida como letra sai do texto; palavra partida se junta; dá para desfazer."""
    p = janela.page
    abrir_projeto(janela)
    rels = _docs_de_teste(janela, tmp_path)
    clicar_aba(p, "docs")
    janela.esperar("document.querySelectorAll('#lista-docs button').length === 3")
    p.evaluate(f"abrirPagina({rels[0]!r}, 1, '')")
    janela.esperar("document.getElementById('pg-num').textContent === 'pág 1 de 3'")
    janela.esperar("document.getElementById('pg-img').complete && document.getElementById('pg-img').naturalWidth > 0")
    # forma certa vazia: o quadro explica o que fazer em vez de dar erro
    p.locator("#pg-texto .pal", has_text="perda").click()
    p.fill("#ed-para", "")
    p.click("#ed-form button[type=submit]")
    assert "Não é texto" in p.text_content("#ed-msg") and p.is_visible("#ed-so-aqui")
    p.click("#ed-apagar")
    janela.esperar("!/\\bperda\\b/.test(document.getElementById('pg-texto').textContent)")
    assert p.is_visible("#pg-ajustes") and "1 marca tirada" in p.text_content("#pg-ajustes")
    p.locator("#pg-texto .pal", has_text="fase").click()
    p.click("#ed-juntar")
    janela.esperar("document.getElementById('pg-texto').textContent.includes('fasede')")
    assert "1 palavra juntada" in p.text_content("#pg-ajustes")
    p.click("#pg-ajustes-desfazer")
    janela.esperar("/\\bperda\\b/.test(document.getElementById('pg-texto').textContent)")
    # reescrever a página: salvar no alto, aviso do que não foi salvo, Ctrl+S salva
    p.click("#pg-editar")
    assert p.text_content("#pg-edicao-estado") == "Nada mudou ainda"
    barra, area = p.locator(".pg-edicao-barra").bounding_box(), p.locator("#pg-edicao-texto").bounding_box()
    assert barra["y"] < area["y"]
    p.fill("#pg-edicao-texto", "Perda total de circulação a 62 m.")
    assert p.text_content("#pg-edicao-estado") == "Alterações não salvas"
    p.press("#pg-edicao-texto", "Control+s")
    janela.esperar("document.getElementById('pg-edicao').hidden")
    assert "Perda total" in p.text_content("#pg-texto")
    # cursor de carregando enquanto um pedido demora
    p.evaluate("marcarOcupado(true)")
    janela.esperar("document.body.classList.contains('aguardando')")
    p.evaluate("marcarOcupado(false)")
    assert not p.evaluate("document.body.classList.contains('aguardando')")
    assert not p.is_visible("#pg-ajustes")
    assert not janela.erros_js, janela.erros_js


def test_tela_nao_executa_html_vindo_de_fora(janela):
    """1.6.1: a política de conteúdo bloqueia script injetado em HTML; as figuras SVG entram limpas; o texto
    das dicas do mapa é escapado. A ponte do pywebview (que usa new Function) continua funcionando."""
    p = janela.page
    abrir_projeto(janela)
    p.evaluate("""() => document.body.insertAdjacentHTML('beforeend',
        '<img id="xss" src="data:," onerror="window.__xss = 1"><div id="xss2" onclick="window.__xss = 2"></div>')""")
    p.wait_for_timeout(300)
    p.evaluate("document.getElementById('xss2').click()")
    assert p.evaluate("window.__xss === undefined")
    assert p.evaluate("new Function('return 2')()") == 2
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"><script>window.__xss = 3</script>'
           '<rect width="5" height="5" onload="window.__xss = 4"/><a href="javascript:window.__xss=5"><text>t</text></a>'
           '<use href="#ok"/><foreignObject><div>x</div></foreignObject>'
           '<a href="#"><set attributeName="href" to="https://exemplo.com"/><text>clique</text></a>'
           '<animate attributeName="href" to="javascript:1"/></svg>')
    p.evaluate("(svg) => { const d = document.createElement('div'); d.id = 'fig-teste'; document.body.appendChild(d);"
               " colocarSvg(d, svg); }", svg)
    html = p.inner_html("#fig-teste")
    assert "<script" not in html and "onload" not in html and "javascript:" not in html and "foreignObject" not in html
    assert "<set" not in html and "<animate" not in html and "<a " not in html and "exemplo.com" not in html
    assert 'href="#ok"' in html and "<rect" in html
    assert p.evaluate("window.__xss === undefined")
    assert p.evaluate("escaparHtml('<img src=x onerror=1> & \"\\'')") == "&lt;img src=x onerror=1&gt; &amp; &quot;&#39;"
    assert p.evaluate("colocarSvg(document.getElementById('fig-teste'), '<b>não é svg</b>') === undefined")
    assert p.inner_html("#fig-teste") == ""


# ---------------------------------------------------------------- 2.0: nomes dos poços e camadas suas (Google Earth)
def test_nomes_dos_pocos_e_kml_do_google_earth(janela, tmp_path):
    from test_minhas_camadas import KML
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    janela.api._importar_cadastro(csv_exemplo(), "anp:teste")
    ir(p, "mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('poço')")
    p.select_option("#f-bacia", "Potiguar")
    janela.esperar("camadaPocos.getLayers().length === 2 && !mapa._animatingZoom")
    p.evaluate("mapa.setView([-5.11, -36.33], 8, {animate: false})")
    p.check("#f-nomes")
    janela.esperar("prefs.nomes_pocos === true")
    assert janela.api._preferencias().ler()["nomes_pocos"] is True
    assert p.locator("#mapa .rot-poco").count() == 0 and "Aproxime" in p.text_content("#f-nomes-ajuda")
    p.evaluate("mapa.setView([-5.11, -36.33], 13, {animate: false})")
    janela.esperar("document.querySelectorAll('#mapa .rot-poco').length === 1")
    assert p.text_content("#mapa .rot-poco") == "7-GMR-13-RN" and p.is_hidden("#f-nomes-ajuda")
    destacarPocos = "destacarPocos(['7-GMR-13-RN'], '#e0218a')"
    p.evaluate(destacarPocos)                        # o destacado já tem o nome: não repete
    janela.esperar("document.querySelectorAll('#mapa .rot-poco').length === 0")
    p.uncheck("#f-nomes")
    janela.esperar("prefs.nomes_pocos === false")
    # um KML do Google Earth com poços e dutos: entra pelo botão do Mapa e já aparece, enquadrado
    kml = tmp_path / "Campo Teste.kml"
    kml.write_bytes(KML)
    api = janela.api
    original = api._janela.create_file_dialog
    api._janela.create_file_dialog = lambda tipo, **kw: (str(kml),)
    p.click("#cm-importar-minha-mapa")
    p.click("#dlg-pe .btn:has-text('Importar')")
    janela.esperar("sig.camadas.minha_campo_teste && mapa.hasLayer(sig.camadas.minha_campo_teste)", 30)
    api._janela.create_file_dialog = original
    assert p.is_checked("#cm-mapa input[data-camada='minha_campo_teste']")
    assert p.evaluate("sig.camadas.minha_campo_teste.getLayers().length") == 6
    janela.esperar("[...document.querySelectorAll('#mapa .rot-poco')].map(e => e.textContent).sort().join() === "
                   "'7-TST-1-AL,7-TST-2D-AL'")
    cor = p.evaluate("sig.camadas.minha_campo_teste.getLayers().find(l => l.feature.properties.nome && "
                     "l.feature.properties.nome.startsWith('Linha')).options.color")
    assert cor == "#f0641e"                          # a cor do KML
    assert p.evaluate("sig.camadas.minha_campo_teste.getLayers().find(l => l.feature.properties.nome === '7-TST-1-AL')"
                      ".options.fillColor") == "#00ff00"
    assert p.evaluate("sig.camadas.minha_campo_teste.getLayers().find(l => l.feature.geometry.type === 'LineString')"
                      ".getTooltip().getContent()") == "Linha 7-TST-1 → estação"
    # some ao desligar; e sai do projeto pelo botão Remover (Acervo › Camadas geográficas)
    p.uncheck("#cm-mapa input[data-camada='minha_campo_teste']")
    janela.esperar("!sig.camadas.minha_campo_teste && document.querySelectorAll('#mapa .rot-poco').length === 0")
    ir(p, "dados", "camadas")
    janela.esperar("document.querySelector('#cm-minhas [data-remover=\"minha_campo_teste\"]') !== null", 30)
    assert "Campo Teste" in p.text_content("#cm-minhas")
    p.click("#cm-minhas [data-remover='minha_campo_teste']")
    janela.esperar("document.getElementById('cm-minhas').textContent.includes('Nenhuma ainda')", 30)
    assert "minha_campo_teste" not in api.camadas_catalogo()["camadas"].__repr__()
    assert not janela.erros_js, janela.erros_js


def test_imagem_do_mapa_e_pocos_para_o_google_earth(janela, tmp_path):
    import struct
    from test_minhas_camadas import KML
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    api = janela.api
    api._importar_cadastro(csv_exemplo(), "anp:teste")
    ir(p, "mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('poço')")
    kml = tmp_path / "Dutos.kml"
    kml.write_bytes(KML)
    original = api._janela.create_file_dialog
    api._janela.create_file_dialog = lambda tipo, **kw: (str(kml),)
    p.click("#cm-importar-minha-mapa")
    p.click("#dlg-pe .btn:has-text('Importar')")
    janela.esperar("sig.camadas.minha_dutos && !mapa._animatingZoom", 30)
    api._janela.create_file_dialog = original
    p.check("#f-nomes")
    p.evaluate("mapa.setView([-9.705, -36.105], 14, {animate: false})")
    janela.esperar("document.querySelectorAll('#mapa .rot-poco').length === 2")
    p.fill("#mi-titulo", "Campo Teste: poços e dutos")
    p.click("#mi-salvar")
    assert "Dutos" in p.text_content("#dlg-corpo")                               # dado restrito: pergunta antes
    p.click("#dlg-pe .btn:has-text('Incluir')")
    janela.esperar("document.querySelector('#mi-resultado img') !== null", 60)
    rel = p.text_content("#mi-resultado button")
    assert rel.startswith("exportacoes/mapas/Campo_Teste") and rel.endswith(".png")
    dados = open(os.path.join(api._projeto.pasta, rel), "rb").read()
    largura, altura = struct.unpack(">II", dados[16:24])
    tela = p.evaluate("[mapa.getSize().x, mapa.getSize().y]")
    assert largura == 2 * tela[0] + 64 and altura > 2 * tela[1]                  # o dobro da tela, com a margem
    assert "Imagem do mapa salva" in p.text_content("#status")
    # os poços à vista vão para o Google Earth
    p.evaluate("mapa.setView([-5.2, -36.6], 8, {animate: false})")
    p.click("#mi-kml")
    janela.esperar("document.getElementById('status').textContent.includes('Google Earth')", 30)
    arq = re.search(r"exportacoes/mapas/\S+\.kml", p.text_content("#status")).group(0)
    texto = open(os.path.join(api._projeto.pasta, arq), encoding="utf-8").read()
    assert "<name>7-GMR-13-RN</name>" in texto and "<name>1-AURI-12-RN</name>" in texto
    assert not janela.erros_js, janela.erros_js


def _clicar_mapa(p, lat, lon, vezes=1):
    """Um clique de verdade do mouse nas coordenadas."""
    x, y = p.evaluate("([a, b]) => { const c = mapa.latLngToContainerPoint([a, b]), r = document.getElementById('mapa')"
                      ".getBoundingClientRect(); return [c.x + r.left, c.y + r.top]; }", [lat, lon])
    p.mouse.click(x, y, click_count=vezes)


def test_marcacoes_desenhar_mudar_desfazer_e_exportar(janela, tmp_path):
    from test_pocos import csv_exemplo
    p = janela.page
    abrir_projeto(janela)
    api = janela.api
    api._importar_cadastro(csv_exemplo(), "anp:teste")
    ir(p, "mapa")
    janela.esperar("document.getElementById('mapa-resumo').textContent.includes('poço')")
    p.select_option("#f-bacia", "Potiguar")
    janela.esperar("camadaPocos.getLayers().length === 2 && !mapa._animatingZoom")
    p.evaluate("mapa.setView([-5.11, -36.33], 12, {animate: false})")
    # ponto
    p.click("#mk-formas [data-forma='ponto']")
    assert "Clique no lugar" in p.text_content("#mk-instrucao")
    _clicar_mapa(p, -5.12, -36.31)
    janela.esperar("mk.lista.length === 1 && !document.getElementById('mk-dados').hidden")
    janela.esperar("document.getElementById('mk-medidas').textContent.includes('Poço mais perto')")
    assert "7-GMR-13-RN" in p.text_content("#mk-medidas") and "5,12" in p.text_content("#mk-medidas")
    p.fill("#mk-nome", "Afloramento <b>1</b>")
    p.select_option("#mk-tipo", "Afloramento")
    janela.esperar("mk.lista[0].tipo === 'Afloramento' && mk.lista[0].nome === 'Afloramento <b>1</b>'")
    assert p.locator("#mk-lista b, #mapa .rot-poco b").count() == 0
    # linha, terminada com dois cliques; o poço embaixo do cursor não abre a ficha
    poco = p.evaluate("(() => { const l = camadaPocos.getLayers()[0].getLatLng(); return [l.lat, l.lng]; })()")
    p.evaluate("([a, b]) => mapa.setView([a, b], 12, {animate: false})", poco)
    p.click("#mk-formas [data-forma='linha']")
    _clicar_mapa(p, *poco)
    assert p.evaluate("mk.pontos.length") == 1 and p.is_disabled("#mk-concluir")
    p.wait_for_timeout(500)
    _clicar_mapa(p, poco[0] + 0.02, poco[1] + 0.02, vezes=2)
    janela.esperar("mk.lista.length === 2")
    assert p.evaluate("mk.lista[1].geometry.coordinates.length") == 2 and "km" in p.text_content("#mk-medidas")
    assert p.locator("#mapa .mk-alca").count() == 2
    # arrastar um canto muda a medida; desfazer volta
    km = p.evaluate("mk.lista[1].km")
    c = p.locator("#mapa .mk-alca").nth(1).bounding_box()
    p.mouse.move(c["x"] + 7, c["y"] + 7)
    p.mouse.down()
    p.mouse.move(c["x"] + 60, c["y"] - 40, steps=5)
    p.mouse.up()
    janela.esperar(f"mk.lista[1].km > {km}")
    p.click("#mk-desfazer")
    janela.esperar(f"mk.lista[1].km === {km}")
    # área com “Concluir”; Esc cancela a seguinte
    p.click("#mk-formas [data-forma='area']")
    for d in ((-0.03, -0.03), (-0.03, 0.03), (0.03, 0.03), (0.03, -0.03)):
        p.wait_for_timeout(450)
        _clicar_mapa(p, poco[0] + d[0], poco[1] + d[1])
    p.click("#mk-concluir")
    janela.esperar("mk.lista.length === 3")
    janela.esperar("/Poços dentro\\D*[1-9]/.test(document.getElementById('mk-medidas').textContent)")
    p.click("#mk-formas [data-forma='area']")
    p.keyboard.press("Escape")
    assert p.evaluate("mk.forma") is None and p.evaluate("mk.lista.length") == 3
    # apagar e desfazer
    p.click("#mk-lista .mk-nome >> nth=1")
    p.click("#mk-apagar")
    janela.esperar("mk.lista.length === 2")
    p.click("#mk-desfazer")
    janela.esperar("mk.lista.length === 3")
    # exportar
    p.click("#mk-exportar")
    p.check("input[name='mk-formato'][value='shapefile']")
    p.click("#dlg-pe .btn:has-text('Exportar')")
    janela.esperar("document.getElementById('status').textContent.includes('3 marcação(ões) exportada')")
    arq = re.search(r"exportacoes/mapas/\S+\.zip", janela.status()).group(0)
    assert os.path.exists(os.path.join(api._projeto.pasta, arq))
    # ficou no projeto: a janela lê de novo
    p.evaluate("mk.lista = []; carregarMarcacoes()")
    janela.esperar("mk.lista.length === 3 && mk.camada.getLayers().length === 3")
    assert not janela.erros_js, janela.erros_js


def test_importar_shapefile_em_utm_copiar_e_dado_restrito(janela, tmp_path):
    from externos_util import _dbf, _shp
    from motor import utm
    p = janela.page
    abrir_projeto(janela)
    api = janela.api
    ir(p, "mapa")
    pts = []
    for lon, lat in ((-36.10, -9.70), (-36.12, -9.72)):
        x, y = utm.para_utm(lat, lon, 24, True)
        pts.append((float(x), float(y)))
    (tmp_path / "rede.shp").write_bytes(_shp(3, [[pts]]))
    (tmp_path / "rede.dbf").write_bytes(_dbf([("TRECHO", "C", 20), ("DN", "N", 5)], [{"TRECHO": "Trecho A", "DN": 8}]))
    api._janela.escolha = (str(tmp_path / "rede.shp"),)
    p.click("#cm-importar-minha-mapa")
    p.select_option("#cm-op-sistema", "sirgas:24S")               # sem .prj: a pessoa diz o fuso
    p.click("#dlg-pe .btn:has-text('Continuar')")
    janela.esperar("document.getElementById('cm-op-tema') !== null")
    assert p.is_checked("#cm-op-restrito") and p.is_hidden("#cm-op-viab")
    p.fill("#cm-op-nome", "Rede da empresa")
    p.select_option("#cm-op-tema", "dutos")
    p.select_option("#cm-op-coluna", "TRECHO")
    p.fill("#cm-op-cor", "#00aa55")
    p.check("#cm-op-viab")
    p.click("#dlg-pe .btn:has-text('Importar')")
    janela.esperar("sig.camadas.minha_rede && !mapa._animatingZoom", 30)
    assert p.evaluate("sig.camadas.minha_rede.getLayers()[0].options.color") == "#00aa55"
    assert "Restrito" in p.text_content("#cm-mapa")
    # copiar para as marcações leva a marca de restrito
    p.evaluate("sig.camadas.minha_rede.getLayers()[0].openPopup()")
    janela.esperar("document.querySelector('.leaflet-popup').textContent.includes('Comprimento medido')")
    assert "Trecho A" in p.text_content(".leaflet-popup")
    p.click(".leaflet-popup .btn:has-text('Copiar para minhas marcações')")
    janela.esperar("mk.lista.length === 1 && mk.lista[0].restrito && mk.lista[0].nome === 'Trecho A'")
    assert p.is_visible("#mk-restrito")
    # a imagem sem o dado restrito não cita nem a camada nem a cópia
    p.evaluate("() => { window.__leg = []; const f0 = itensLegendaImagem; itensLegendaImagem = (...a) => { const r = f0(...a);"
               " window.__leg.push(r.map((i) => i.nome).join('|')); return r; }; }")
    p.click("#mi-salvar")
    assert "Rede da empresa" in p.text_content("#dlg-corpo") and "Trecho A" in p.text_content("#dlg-corpo")
    p.click("#dlg-pe .btn:has-text('Salvar sem ele')")
    janela.esperar("document.querySelector('#mi-resultado img') !== null", 60)
    assert "Rede" not in p.evaluate("window.__leg[0]") and "Trecho A" not in p.evaluate("window.__leg[0]")
    p.click("#mi-salvar")
    p.click("#dlg-pe .btn:has-text('Incluir')")
    janela.esperar("window.__leg.length === 2", 60)
    assert "Rede da empresa" in p.evaluate("window.__leg[1]") and "Trecho A" in p.evaluate("window.__leg[1]")
    # editar: outra cor, sem nome por item e liberada
    p.click("#cm-mapa [data-editar='minha_rede']")
    p.fill("#cm-op-cor", "#aa0055")
    p.uncheck("#cm-op-restrito")
    assert p.is_checked("#cm-op-viab") and p.input_value("#cm-op-coluna") == "TRECHO"
    p.click("#dlg-pe .btn:has-text('Guardar')")
    janela.esperar("sig.camadas.minha_rede && sig.camadas.minha_rede.getLayers()[0].options.color === '#aa0055'")
    assert "Restrito" not in p.text_content("#cm-mapa")
    assert not janela.erros_js, janela.erros_js


@pytest.mark.interface
def test_bases_se_atualizam_sozinhas_e_dizem_o_que_mudou(janela, monkeypatch):
    """2.0: a janela confere a cópia mensal, avisa o que mudou, e Configurações desliga."""
    p = janela.page
    p.click("#ini-pasta")
    janela.esperar("projetoAberto")
    feito = {"copia_de": "22/12/2026", "cadastro": {"pocos": 30566, "com_coordenadas": 30566, "apelidos": 1},
             "producao": ["GUAMARÉ", "PEROÁ"]}
    p.evaluate("(r) => { api.bases_conferir = async () => ({ ok: true, ...r }); return conferirBases(); }", feito)
    janela.esperar("document.getElementById('status').textContent.includes('produção de GUAMARÉ, PEROÁ')")
    assert "copiados em 22/12/2026: cadastro (30.566 poços)" in janela.status()
    p.evaluate("() => basesAtualizando({ texto: 'Cadastro da ANP' })")
    assert p.text_content("#bases-andamento") == "Atualizando sozinho: Cadastro da ANP…"
    p.evaluate("() => basesAtualizando({ texto: '' })")
    assert p.evaluate("() => document.getElementById('bases-andamento').hidden")
    p.click("#btn-config")
    assert p.is_checked("#cfg-bases")
    p.click("#cfg-bases")
    janela.esperar("prefs.bases_automaticas === false")
    assert janela.api._preferencias().ler()["bases_automaticas"] is False
    assert janela.erros_js == []
