"""Petrofísica avançada de testemunho (2.5): permeabilidade relativa, pressão capilar e a, m, n."""

import os

import pytest

import petrofisica_avancada_util as u
from motor import dados_poco as mdp
from motor import petrofisica as pf
from motor import petrofisica_avancada as pa

PASTA = f"bruto/Potiguar/{u.POCO}/Dados de Rochas e Fluidos/PETROFISICAAVANCADA"


def test_reconhece_a_pasta_em_qualquer_grafia_e_deixa_o_coregama_para_o_outro_leitor():
    for p in ("Dados de Rochas e Fluidos/PETROFISICAAVANCADA/x.xls", "Dados_de_Rochas_e_Fluidos/Petrofisica_avancada/00610.09.xlsx"):
        assert pa.reconhece("a/" + p) and mdp.leitor_para("a/" + p) == "petrofisica_avancada"
    assert not pa.reconhece("a/PETROFISICAAVANCADA/x.pdf") and not pa.reconhece("a/PETROFISICA_BASICA/x.xls")
    rel = "a/PETROFISICAAVANCADA/7-X-1-RN_COREGAMA.xls"
    assert not pa.reconhece(rel) and mdp.leitor_para(rel) == "petrofisica" and pf.tipo_pelo_nome(rel) == "petrofisica_gama"


def test_permeabilidade_relativa_em_ordem_e_com_as_pontas(tmp_path):
    d = pa.ler(u.kr(str(tmp_path / "a.xlsx"), embaralhar=True))
    (e,) = d["ensaios"]
    assert d["gerais"]["poco"] == u.POCO and e["tipo"] == pa.KR and e["k_md"] == 150 and e["avisos"] == []
    assert [p["s"] for p in e["pontos"]] == sorted(p["s"] for p in e["pontos"]) and len(e["pontos"]) == 8
    assert e["extremos"] == {"s_ini": 25.0, "s_fim": 75.0, "kr_deslocado_ini": 90.0, "kr_deslocante_fim": 20.0, "deslocado_residual": 25.0}


def test_os_dois_modelos_de_planilha_dao_o_mesmo_ensaio(tmp_path):
    a = pa.itens(pa.ler(u.kr(str(tmp_path / "a.xlsx"))))[0]
    b = pa.itens(pa.ler(u.kr_outro_modelo(str(tmp_path / "b.xlsx"))))[0]
    assert a["extra"]["pontos"] == b["extra"]["pontos"] and a["extra"]["chave"] == b["extra"]["chave"] and a["prof_topo"] == b["prof_topo"] == 1000.5


def test_avisa_valor_trocado_sem_corrigir(tmp_path):
    c = u.curva_kr()
    ruim = list(c)
    ruim[2] = (c[2][0], c[2][1], c[2][2] * 10, c[2][3])                      # vírgula perdida na planilha
    (e,) = pa.ler(u.kr(str(tmp_path / "a.xlsx"), ruim))["ensaios"]
    assert e["pontos"][2]["kr_deslocante"] == pytest.approx(c[2][2] * 10)      # o valor fica como veio
    assert any("curvas volta" in a for a in e["avisos"]) and any("1 de " in a and "fluxo" in a for a in e["avisos"])
    # a mesma amostra duas vezes na planilha: são duas curvas, e só a ruim leva aviso
    dois = pa.ler(u.kr(str(tmp_path / "b.xlsx"), ruim, extra=c))["ensaios"]
    assert [x["vez"] for x in dois] == [1, 2] and dois[0]["avisos"] and not dois[1]["avisos"]


def test_pressao_capilar_diz_de_que_fluido_e_a_saturacao(tmp_path):
    ao_contrario = [(p, 100 - s) for p, s in u.PC_HG]
    d = pa.ler(u.pc(str(tmp_path / "a.xlsx"), (1000.5, "óleo", "água", "Membrana", u.PC_AGUA), (1002.0, "Mercúrio", "Gás", "Mercúrio", u.PC_HG),
                    (1003.0, "Mercúrio", "Gás", "Mercúrio", ao_contrario), (1004.0, "gás", "óleo", "Centrífuga", u.PC_AGUA),
                    (1005.0, "óleo", "água", "Membrana", u.PC_AGUA + [(1.5, 30.0), (3.0, 90.0)]), (1006.0, "gás", "óleo", "Centrífuga", [(0.0, 1.0)] * 3)))
    assert [e["s_de"] for e in d["ensaios"]] == ["água", "Mercúrio", "Gás", "óleo", ""]                 # um ponto repetido não é curva
    assert [bool(e["avisos"]) for e in d["ensaios"]] == [False, False, False, False, True]
    assert d["ensaios"][0]["extremos"] == {"pc_max_psi": 32.0, "s_pc_max": 26.0}


def test_relatorios_da_core_lab(tmp_path):
    d = pa.ler(u.core_lab(str(tmp_path / "a.xlsx")))
    kr, pc = d["ensaios"]
    assert d["gerais"]["poco"] == u.POCO and (kr["tipo"], pc["tipo"]) == (pa.KR, pa.PC)
    assert kr["prof"] == 1500 and any("em pés" in a for a in kr["avisos"]) and kr["phi_pct"] == 18
    assert kr["pontos"][-1] == {"s": 60, "kr_deslocante": None, "kr_deslocado": 5, "fluxo": None}
    assert pc["s_de"] == "Salmoura" and pc["pontos"][-1] == {"pc_psi": 4.5, "s": 40}
    (hg,) = pa.ler(u.mercurio(str(tmp_path / "b.xlsx")))["ensaios"]
    assert hg["prof"] == 1803.8 and hg["entrada_psi"] == 2021.5 and hg["k_md"] == 0.002 and len(hg["pontos"]) == 4 and hg["s_de"] == "Mercúrio"


def test_planilha_de_outro_modelo_da_erro_claro(tmp_path):
    u._gravar(str(tmp_path / "x.xlsx"), [["DRX", "Quartzo"], [1, 2]])
    with pytest.raises(pa.ErroPetrofisicaAvancada, match="ainda não lê"):
        pa.ler(str(tmp_path / "x.xlsx"))
    (tmp_path / "y.xls").write_bytes(b"nada")
    with pytest.raises(pa.ErroPetrofisicaAvancada, match="ilegível"):
        pa.ler(str(tmp_path / "y.xls"))


@pytest.fixture
def com_planilhas(api):
    def montar(a):
        a.escolher_pasta()
        pasta = os.path.join(a._projeto.pasta, *PASTA.split("/"))
        os.makedirs(pasta)
        u.kr(os.path.join(pasta, "kr.xlsx"))
        u.kr_outro_modelo(os.path.join(pasta, "kr de novo.xlsx"))
        u.pc(os.path.join(pasta, "pc.xlsx"))
        u.eletrica(os.path.join(pasta, "eletrica.xlsx"))
        u.eletrica(os.path.join(pasta, "eletrica 2.xlsx"), fluido="óleo")          # os mesmos ensaios, com o fluido escrito de outro jeito
        a._abrir_projeto(a._projeto.pasta)
        return a
    return montar(api)


def test_no_projeto_sem_repeticao_csv_e_amn(com_planilhas):
    api = com_planilhas
    it = api.ficha_poco(u.POCO)["dados_poco"]["itens"]
    assert (len(it["perm_relativa"]), len(it["pressao_capilar"]), len(it["eletrica_testemunho"])) == (1, 2, 3)
    assert it["perm_relativa"][0]["tambem_em"]
    r = pa.amn(api._banco, u.POCO)
    assert r["deste_poco"] and r["tipico"] == {"a": 1.0, "m": 1.9, "n": 1.9} and r["faixa"]["m"] == [1.8, 2.0] and len(r["amostras"]) == 3
    x = api.exportar_petrofisica_avancada(u.POCO)
    texto = open(os.path.join(api._projeto.pasta, x["arquivo"]), encoding="utf-8-sig").read().splitlines()
    assert len(texto) - 1 == x["pontos"] == 8 + 7 + 5 + 9
    assert texto[1].startswith("1-SIAPP-1-RN;perm_relativa;1000,5;") and all(ln.count(";") == texto[0].count(";") for ln in texto)


def test_sem_medida_no_poco_sugere_os_vizinhos_da_bacia_e_diz(com_planilhas):
    b = com_planilhas._banco
    with b.conexao() as c:
        for pid, bacia in ((u.POCO, "Potiguar"), ("1-VIZ-1-RN", "Potiguar"), ("1-LONGE-1-BA", "Recôncavo")):
            c.execute("INSERT OR IGNORE INTO pocos(id) VALUES (?)", (pid,))
            c.execute("UPDATE pocos SET bacia = ? WHERE id = ?", (bacia, pid))
    r = pa.amn(b, "1-VIZ-1-RN")
    assert r["deste_poco"] is False and r["pocos"] == [u.POCO] and pa.amn(b, "1-LONGE-1-BA") == {}


@pytest.mark.interface
def test_tela_ficha_e_avaliacao(janela, tmp_path):
    from interface_util import foto
    from test_avaliacao import las_reservatorio
    from test_interface import abrir_partes, abrir_projeto
    p = janela.page
    abrir_projeto(janela)
    raiz = tmp_path / "ambiente_teste" / "bruto" / "Potiguar" / u.POCO
    pasta = raiz / "Dados de Rochas e Fluidos" / "PETROFISICAAVANCADA"
    pasta.mkdir(parents=True)
    ruim = u.curva_kr()
    ruim[2] = (ruim[2][0], ruim[2][1], ruim[2][2] * 10, ruim[2][3])
    u.kr(str(pasta / "kr ruim.xlsx"), ruim, prof=990.0)
    u.kr(str(pasta / "kr.xlsx"))
    u.pc(str(pasta / "pc.xlsx"))
    u.eletrica(str(pasta / "el.xlsx"))
    (raiz / "Perfil Convencional").mkdir()
    las_reservatorio(raiz / "Perfil Convencional" / "siapp.las")
    janela.api._abrir_projeto(str(tmp_path / "ambiente_teste"))
    p.click("#aba-mapa")
    p.evaluate(f"abrirFicha('{u.POCO}')")
    janela.esperar("document.getElementById('fi-corpo').textContent.includes('Permeabilidade relativa')")
    abrir_partes(p)
    bloco = p.locator(".dp-bloco", has=p.locator("summary", has_text="Permeabilidade relativa"))
    assert "Água → óleo" in bloco.text_content() and "agp-aviso" not in bloco.inner_html()       # começa pela curva sem aviso
    assert bloco.locator("svg polyline").count() == 2
    bloco.locator("svg").scroll_into_view_if_needed()
    cx = bloco.locator("svg circle").nth(3).bounding_box()
    p.mouse.move(cx["x"] + 2, cx["y"] + 2)
    janela.esperar("document.getElementById('rg-leitura') && !document.getElementById('rg-leitura').hidden")
    assert "kr" in p.text_content("#rg-leitura") and "Saturação de água" in p.text_content("#rg-leitura")
    foto(janela, "pa_1_kr")
    bloco.locator("select").select_option("0")
    assert "990 m: Uma das curvas volta" in bloco.text_content()
    p.mouse.move(2, 2)
    cap = p.locator(".dp-bloco", has=p.locator("summary", has_text="Pressão capilar"))
    cap.locator("select").select_option("1")
    assert "Saturação de mercúrio" in cap.locator("svg").text_content()
    cap.locator("svg").scroll_into_view_if_needed()
    foto(janela, "pa_2_pc")
    p.click("#aba-perfis")
    janela.esperar("document.querySelectorAll('#lista-perfis button').length >= 1")
    p.click("#lista-perfis button")
    janela.esperar("!document.getElementById('av-amn').hidden", 30)
    assert "3 amostras de testemunho deste poço: a 1, m de 1,8 a 2, n de 1,8 a 2,1" in p.text_content("#av-amn")
    assert p.input_value("#av-m") == "2"                                    # nada muda sem a pessoa escolher
    p.click("#av-amn button")
    assert [p.input_value(f"#av-{k}") for k in "amn"] == ["1", "1,9", "1,9"]
    assert not janela.erros_js, janela.erros_js
