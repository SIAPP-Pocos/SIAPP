"""Documentos por tipo: reconhecimento (nome, pasta, escolha da pessoa), leitura própria de cada tipo e estimativa."""
import os

import pymupdf
import pytest

from motor import documentos as md
from motor import tipos_documento as mtd

# nomes de pasta e de arquivo como aparecem no portal em Potiguar, Sergipe, Alagoas e Tucano Sul
CASOS = [
    ("1BRN_0001__BA_pasta_poco_pub.pdf", "Pasta de Poco", "pasta_poco", "nome"),
    ("7PIR_0016__AL_pasta_poco_pub.pdf", "Dados_direcionais", "pasta_poco", "nome"),       # a pasta engana
    ("1-ALG-1-RN_CDPE_1_Perfuracao.pdf", "Pasta de Poco", "formulario", "nome"),
    ("1-ALG-1-RN_CDPE_2_NPR_1.pdf", "Pasta de Poco", "formulario", "nome"),
    ("3-GMR-34-RN_perfil_composto.pdf", "Perfil Composto", "folha_perfil", "nome"),
    ("1-IMET-22-RN_PC.pdf", "Perfil Composto", "folha_perfil", "pasta"),
    ("1-POTI-4-RN_CBL.tif", "Grafico de Perfil", "folha_perfil", "pasta"),
    ("1-IMET-22-RN_8.5in_esq_2.pdf", "Esquema de Ferramnetas", "esquema", "pasta"),        # erro de digitação do portal
    ("x.pdf", "Esquema_ferrramentas", "esquema", "pasta"),
    ("7-cam-1130-rn_raw_toolstring.pdf", "Esquema de Ferramentas", "esquema", "nome"),
    ("1-ALV-12-BA_ANP09.pdf", "Perfil de Acompanhamento Geologico", "pag", "pasta"),
    ("PVT-TESTEMP-01-P.pdf", "Dados de Rochas e Fluidos/PVT", "rocha_fluidos", "pasta"),
    ("1-AURI-3A-RN_Boletim_Geologico.pdf", "Pasta de Poco", "pasta_poco", "pasta"),
    ("7-FZB-671-CE_1063386269.pdf", "", "outro", ""),
]


@pytest.mark.parametrize("nome,pasta,tipo,origem", CASOS)
def test_tipo_pelo_nome_e_depois_pela_pasta(nome, pasta, tipo, origem):
    r = mtd.classificar(nome, pasta)
    assert (r["tipo"], r["origem"]) == (tipo, origem)


def test_escolha_da_pessoa_vale_mais_e_pasta_sem_grupo_diz_qual_e():
    assert mtd.classificar("1BRN_pasta_poco.pdf", "Pasta de Poco", "pag") == {"tipo": "pag", "origem": "voce", "detalhe": ""}
    assert mtd.classificar("a_pasta_poco.pdf", "", "tipo_que_nao_existe")["tipo"] == "pasta_poco"
    r = mtd.classificar("1-AURI-2-RN_canhoneio.pdf", "Dados de Canhoneio")
    assert r["tipo"] == "outro" and r["detalhe"] == "Dados de canhoneio"
    assert mtd.classificar("a.pdf", "Perfil Convencional")["tipo"] == "outro"               # parecido não é igual
    assert mtd.so_para_ver("rocha_fluidos", "Dados de Rochas e Fluidos/FOTOS")
    assert not mtd.so_para_ver("rocha_fluidos", "Dados de Rochas e Fluidos/PVT")


def _pagina(largura, altura):
    return pymupdf.open().new_page(width=largura, height=altura)


def test_corte_do_cabecalho_so_na_folha_comprida():
    assert md._corte_do_cabecalho(_pagina(595, 842), True) is None                          # A4: lê inteira
    r = md._corte_do_cabecalho(_pagina(840, 4800), True)
    assert (r.width, r.height) == (840, pytest.approx(840 * md.ALTURA_CABECALHO))
    assert md._corte_do_cabecalho(_pagina(840, 4800)) is None                               # outro tipo: cabe no OCR, lê inteira
    assert md._corte_do_cabecalho(_pagina(840, 9700)) is not None                           # alta demais para o Tesseract
    for w, h in ((840, 9700), (9700, 840)):                                                 # nenhum lado passa do limite
        pix = md._imagem_para_ocr(_pagina(w, h), 450)
        assert max(pix.width, pix.height) <= md.LADO_MAXIMO_OCR + 2


def test_posicoes_do_cabecalho_sao_da_pagina_inteira(monkeypatch, tmp_path):
    (tmp_path / "por.traineddata").write_bytes(b"0" * 1_100_000)
    pg = _pagina(500, 5000)

    def falso(page, tessdata, dpi=300, limiar="fixo", corte=None):
        assert corte.height == 900
        f = pymupdf.open().new_page(width=500, height=900)
        return f, "PERFIL COMPOSTO", [(50, 450, 200, 460, "COMPOSTO", 0, 0, 0)]
    monkeypatch.setattr(md, "_ocr_pagina", falso)
    r = md.extrair_pagina(pg, str(tmp_path), so_cabecalho=True)
    assert r["parcial"] == "cabecalho" and r["palavras"][0][1] == pytest.approx(450 / 5000)


def test_velocidade_medida_ou_faixa_de_referencia():
    assert md.velocidade_ocr([{"ocr": 50}]) == {"segundos_por_pagina": [9, 35], "medida": False, "documentos_medidos": 0}
    resumos = [{"segundos": 200, "ocr": 10}, {"segundos": 100, "ocr": 10}, {"segundos": 300, "ocr": 10},
               {"segundos": 900, "ocr": 1}, {"segundos": 900, "ocr": 10, "parcial": "cabecalho"},
               {"segundos": 900, "ocr": 10, "leitura": "esquema"}]
    assert md.velocidade_ocr(resumos) == {"segundos_por_pagina": [20, 20], "medida": True, "documentos_medidos": 3}


# ------------------------------------------------------------------- na API
POCO = "bruto/Potiguar/7-XX-1-RN"
ESQUEMA = f"{POCO}/Esquema de Ferramnetas/7-xx-1-rn_raw_esq.pdf"
FORMULARIO = f"{POCO}/Pasta de Poco/7-XX-1-RN_CDPE_4_RFP.pdf"


def _pdf(raiz, rel, linhas):
    caminho = os.path.join(raiz, *rel.split("/"))
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    doc = pymupdf.open()
    pg = doc.new_page()
    for i, t in enumerate(linhas):
        pg.insert_text((60, 80 + 20 * i), t)
    doc.save(caminho)


def montar(api):
    api.escolher_pasta()
    raiz = api._projeto.pasta
    _pdf(raiz, ESQUEMA, ["DOWNHOLE EQUIPMENT", "HILTB-FTB  HILTB-FTB", "DSLT-H  DSLT-H", "HGNS-B  HGNS", "DTC-H",
                         "MAXIMUM STRING DIAMETER 4.77 IN"])
    _pdf(raiz, FORMULARIO, ["RELATORIO FINAL DE POCO", "perda de circulacao na fase intermediaria do poco"])
    _pdf(raiz, f"{POCO}/Dados Direcionais/7XX_0001__RN_pasta_poco_pub.pdf", ["relatorio semanal com perda de circulacao no poco"])
    _pdf(raiz, f"{POCO}/Dados de Rochas e Fluidos/FOTOS/foto.pdf", [""])
    _pdf(raiz, f"{POCO}/7-XX-1-RN_10633.pdf", ["documento sem pista no nome nem na pasta do portal"])
    api._abrir_projeto(raiz)
    remoto = "/POCO/7-XX-1-RN/Esquema de Ferramnetas/7-xx-1-rn_raw_esq.pdf"
    with api._banco.conexao() as c:
        c.execute("INSERT OR REPLACE INTO arquivos(rel, bacia, poco_id, caminho_remoto, bytes, tipo, baixado_em) "
                  "VALUES (?,?,?,?,?,?,?)", (ESQUEMA, "Potiguar", "7-XX-1-RN", remoto, 10, "documento", "2026-12-23T08:00:00"))
    return raiz


def _ler(api, rels):
    import threading
    fim, erros = threading.Event(), []
    api._fila_docs._emitir = lambda e: (erros.append(e) if e["tipo"] == "erro" else None,
                                        fim.set() if e["tipo"] == "ocioso" else None)
    assert api.processar_documentos(rels)["enfileirados"] == len(rels)
    assert fim.wait(60) and not erros, erros


def test_api_lista_tipos_e_corrige_o_tipo_sem_mexer_no_arquivo(api):
    raiz = montar(api)
    r = api.documentos()
    tipos = {d["nome"]: d["tipo"] for d in r["documentos"]}
    assert list(r["tipos"]) == list(mtd.TIPOS)
    assert tipos == {"7-xx-1-rn_raw_esq.pdf": "esquema", "7-XX-1-RN_CDPE_4_RFP.pdf": "formulario",
                     "7XX_0001__RN_pasta_poco_pub.pdf": "pasta_poco", "foto.pdf": "rocha_fluidos", "7-XX-1-RN_10633.pdf": "outro"}
    assert next(d for d in r["documentos"] if d["nome"] == "foto.pdf")["so_ver"] is True
    rel = f"{POCO}/7-XX-1-RN_10633.pdf"
    assert api.definir_tipo_documento(rel, "pag")["tipo_origem"] == "voce"
    api._abrir_projeto(raiz)                                                       # a escolha fica guardada no projeto
    assert api.ver_pagina(rel, 1)["tipo"] == "pag" and os.path.isfile(os.path.join(raiz, *rel.split("/")))
    assert api.definir_tipo_documento(rel, "")["tipo"] == "outro"
    assert "desconhecido" in api.definir_tipo_documento(rel, "nada")["erro"]
    assert not api.definir_tipo_documento("../fora.pdf", "pag")["ok"]


def test_esquema_usa_o_leitor_de_ferramentas_e_vale_na_ficha(api):
    montar(api)
    _ler(api, [ESQUEMA, FORMULARIO])
    r = api.ver_pagina(ESQUEMA, 1)
    codigos = {f["codigo"] for f in r["esquema"]["ferramentas"]}
    assert r["processado"] and {"DSLT", "HGNS"} <= codigos
    with api._banco.conexao() as c:
        assert c.execute("SELECT count(*) FROM esquemas WHERE dados IS NOT NULL").fetchone()[0] == 1
    lista = {d["rel"]: d for d in api.documentos()["documentos"]}
    assert lista[ESQUEMA]["ferramentas_lidas"] and lista[ESQUEMA]["situacao"] == "processado"
    assert lista[FORMULARIO]["embutido"] == 1
    assert "esquema" not in api.ver_pagina(FORMULARIO, 1)
    achados = {x["doc"] for x in api.buscar_documentos("DSLT")["resultados"]}
    assert achados == {ESQUEMA}                                                      # o esquema também entra na busca


def test_estimar_leitura_conta_paginas_e_diz_se_mediu(api):
    montar(api)
    r = api.estimar_leitura([FORMULARIO, f"{POCO}/sumiu.pdf"])
    assert r["paginas"] == {FORMULARIO: 1, f"{POCO}/sumiu.pdf": None} and r["medida"] is False


def test_esquema_so_imagem_sem_o_modelo_de_ocr_da_erro_e_nao_conta_como_lido(tmp_path):
    from PIL import Image

    from ponte.ferramentas import CAMINHO_FERRAMENTAS
    f = tmp_path / "raw_esq.png"
    Image.new("RGB", (400, 500), "white").save(f)
    with pytest.raises(md.ErroDocumento, match="OCR em inglês"):
        md.ler(str(f), str(tmp_path), leitura="esquema", esquema={"dicionario": CAMINHO_FERRAMENTAS})
