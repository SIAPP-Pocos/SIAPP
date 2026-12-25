"""AGP da ANP: leitura das seções e gravação no banco.

O arquivo de exemplo (tests/dados/agp_sintetico.txt) tem o MESMO leiaute do AGP
real, com poço e valores inventados — arquivos do REATE não entram no repositório.
"""
import json
import os

import pytest

from motor import agp
from motor.banco import Banco

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXEMPLO = os.path.join(RAIZ, "tests", "dados", "agp_sintetico.txt")


@pytest.fixture
def texto():
    with open(EXEMPLO, "rb") as f:
        return agp.decodificar(f.read())


@pytest.fixture
def est():
    return agp.ler_estratigrafia(os.path.join(RAIZ, "recursos", "estratigrafia.json"))


def test_cabecalho(texto):
    c = agp.ler(texto)["cabecalho"]
    assert c["poco_id"] == "7-TST-1-RN" and c["bacia"] == "POTIGUAR (T)"
    assert c["mesa_rotativa"] == 50.0 and c["prof_final"] == 1200.0
    assert c["lat"] == pytest.approx(-5.2) and c["lon"] == pytest.approx(-36.5)
    assert c["formacao_pf"] == "F PENDEN" and c["direcional"] == "VERTICAL"


def test_unidades_verticalizadas(texto, est):
    us = agp.ler(texto, est)["unidades"]
    porsig = {u["sigla"]: u for u in us}
    acu = porsig["ACU"]
    assert (acu["nome"], acu["nivel"], acu["codigo"], acu["topo"], acu["base"]) == ("Açu", "F", "312010", 300.0, 700.0)
    assert acu["cota_topo"] == -250.0 and acu["fonte"] == "A.G.P. ANTIGO" and acu["data"] == "01/01/1900"
    assert porsig["MORCHA"]["nivel"] == "M" and porsig["MORCHA"]["nome"] == "Morro do Chaves"
    assert porsig["ALAGAM"]["desc_topo"] == "DISCORDANCIA" and porsig["ALAGAM"]["desc_base"] == "FALH.INTERNA"
    assert porsig["PENDEN"]["base"] is None                       # última unidade: sem base
    assert porsig["MARCO L"]["tip"] == "M" and porsig["MARCO L"]["nivel"] == ""
    # espaços repetidos na sigla viram um só ("BFL  PEN" → "BFL PEN")
    assert porsig["BFL PEN"]["fonte"] == "E&P RNCE GEXP/GEINT" and porsig["BFL PEN"]["data"] == "27/07/1993"
    assert len(us) == 8


def test_linha_sem_letra_de_nivel_e_topo_sem_zero():
    # visto em AGPs reais: 4 espaços antes do nome e topo ".1"
    u = agp.unidades([" L   B    SPA    010004      .1(   50.0)                 3.0 (   47.)"
                      "                E        A.G.P.  ANTIGO               01/01/1900"])[0]
    assert (u["sigla"], u["nivel"], u["topo"], u["base"]) == ("SPA", "", 0.1, 3.0)


def test_letra_de_nivel_camadas():
    # visto em 142 poços da Potiguar: "C PONTUB" = Camadas Ponta do Tubarão
    est = agp.ler_estratigrafia(os.path.join(RAIZ, "recursos", "estratigrafia.json"))
    u = agp.unidades([" L   B  C PONTUB 325042  1176.0(-1164.0)              1176.0 (-1164.)"
                      "                B        A.G.P.  ANTIGO               01/01/1900"], est)[0]
    assert (u["nivel"], u["sigla"], u["nome"]) == ("C", "PONTUB", "Ponta do Tubarão")


def test_corridas_temperaturas_e_zonas(texto):
    r = agp.ler(texto)
    assert len(r["corridas"]) == 1                                 # repetições do mesmo dado viram uma
    c = r["corridas"][0]
    assert (c["rm"], c["t_rm"], c["rmf"], c["t_rmf"], c["bht"]) == (0.156, 102.9, 0.162, 74.8, 136.0)
    assert c["tipo_lama"] == "NACL C/ ACRILAMIDA" and c["data"] == "04/04/1990" and c["prof_alcancada"] == 1200.0
    assert r["temperaturas"] == [{"corrida": "01", "metodo": "DADO NAO REVISTO", "temperatura_f": 144.0,
                                  "prof": 1200.0, "gradiente_f_m": 0.053}]
    assert [(z["codigo"], z["topo"], z["base"]) for z in r["zonas"]] == [("751/ACU0210", 520.0, 548.0),
                                                                       ("757/ACU0230", 560.0, 570.0)]
    assert [(p["tipo"], p["topo"], p["base"]) for p in r["perfis"]] == [("IEL", 100.0, 1199.0), ("CDL", 100.0, 1199.0)]


def test_revestimentos_indicios_testes(texto):
    r = agp.ler(texto)
    assert [(x["tipo"], x["prof"], x["diametro"]) for x in r["revestimentos"]] == [
        ("REV. SUPERFICIE", 100.0, "13 3/8"), ("REV. PRODUCAO", 1195.0, "5 1/2")]
    assert [(i["fluido"], i["topo"], i["base"]) for i in r["indicios"]] == [("óleo", 529.0, 546.0), ("gás", 565.0, 568.0)]
    t = r["testes"][0]
    assert (t["topo"], t["base"], t["salinidade_ppm"]) == (668.5, 684.0, 20000.0)
    assert "AGUA DE FORMACAO" in t["observacoes"]


def test_gravar_no_banco_e_agp_de_outro_poco(tmp_path, texto, est):
    b = Banco(str(tmp_path / "p.sqlite"))
    agp.gravar(b, bacia="Potiguar", caminho="/POCO/x/7-TST-1-RN/AGP/7TST0001RN_agp.txt", poco_caminho="/POCO/x/7-TST-1-RN/",
               poco_pasta="7-TST-1-RN", tamanho=len(texto), texto=texto, estratigrafia=est)
    assert [u["sigla"] for u in agp.unidades_do_poco(b, "7-TST-1-RN")][:3] == ["JANDAI", "A.JIQUIA", "ACU"]
    g = agp.do_poco(b, "7-TST-1-RN")[0]
    assert g["confere"] == 1 and g["dados"]["corridas"][0]["rmf"] == 0.162
    # o portal às vezes guarda na pasta de um poço o AGP de outro
    agp.gravar(b, bacia="Potiguar", caminho="/POCO/x/3-AP-10-RN/AGP/7TST0001RN_agp.txt", poco_caminho="/POCO/x/3-AP-10-RN/",
               poco_pasta="3-AP-10-RN", tamanho=len(texto), texto=texto, estratigrafia=est)
    assert agp.unidades_do_poco(b, "3-AP-10-RN") == []
    assert [x["confere"] for x in agp.do_poco(b, "7-TST-1-RN")] == [1, 0]
    freq = {u["sigla"]: u["pocos"] for u in agp.unidades_frequentes(b)}
    assert freq["ACU"] == 1


def test_texto_que_nao_e_agp(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    agp.gravar(b, bacia="P", caminho="/x/lixo_agp.txt", poco_caminho="/x/", poco_pasta="1-A-1-RN", tamanho=3,
               texto="qualquer coisa\nsem formato")
    with b.conexao() as c:
        assert c.execute("SELECT erro FROM agp").fetchone()[0].startswith("Não parece um AGP")


def test_eh_agp():
    assert agp.eh_agp("1FL0001RN_agp.txt") and agp.eh_agp("dados.txt", "AGP")
    assert agp.eh_agp("x.txt", "Arquivo_geral_de_poco") and not agp.eh_agp("x.pdf", "AGP")
    assert not agp.eh_agp("leia-me.txt", "Pasta de Poco")


def test_campo_vazio_no_cabecalho_e_litologia(texto):
    r = agp.ler(texto)
    assert r["cabecalho"]["bap"] == 45.0 and r["cabecalho"]["campos"]["QUADRICULA"] == ""
    assert [(x["topo"], x["base"], x["rocha"]) for x in r["litologia"]] == [
        (5.0, 8.0, "CALCARENITO"), (8.0, 13.5, "ARENITO"), (13.5, 20.0, "ARGILITO")]


# ------------------------------------------------ leiaute novo (BDEP, <poço>_dados.txt)
NOVO = os.path.join(RAIZ, "tests", "dados", "agp_sintetico_novo.txt")
SO_CABECALHO = os.path.join(RAIZ, "tests", "dados", "agp_sintetico_cabecalho.txt")


def _ler_arquivo(caminho):
    with open(caminho, "rb") as f:
        return agp.decodificar(f.read())


def test_leiaute_novo_cabecalho(est):
    d = agp.ler(_ler_arquivo(NOVO), est)
    c = d["cabecalho"]
    assert d["formato"] == "novo"
    assert (c["poco_id"], c["sigla_pais_id"], c["cadastro_anp"]) == ("1-TST-2-RN", "1-XYZ-2-RN", "99999999999")
    assert (c["lat"], c["lon"], c["mesa_rotativa"], c["bap"], c["prof_final"]) == (-5.25, -36.75, 46.0, 40.0, 1500.0)
    assert c["reclassificacao"] == "PRODUTOR SUBCOMERCIAL DE OLEO" and c["datum"] == "SIRGAS2000"


def test_leiaute_novo_unidades(est):
    us = agp.ler(_ler_arquivo(NOVO), est)["unidades"]
    porsig = {(u["tip"], u["sigla"]): u for u in us}
    assert [u["tip"] for u in us].count("L") == 6 and {u["tip"] for u in us} == {"L", "C", "Q", "D", "M"}
    acu4 = porsig[("L", "ACU 4")]
    assert (acu4["nivel"], acu4["nome"], acu4["codigo"], acu4["topo"], acu4["base"]) == ("M", "Açu 4", "312510", 300.0, 420.0)
    pen = porsig[("L", "PENDEN")]
    assert (pen["desc_topo"], pen["desc_base"], pen["base"], pen["cota_base"]) == ("D", "N", 1500.0, -1454.0)
    assert porsig[("L", "PONTUB")]["nivel"] == "C" and porsig[("L", "PONTUB")]["base"] is None
    assert porsig[("Q", "SEQ2 PEN")]["metodo"] == "PERFIL" and porsig[("M", "SIM PEN")]["topo"] == 1250.0
    assert porsig[("D", "ALS")]["fonte"] == "UN-TESTE/ABC" and porsig[("C", "A. ARATU")]["data"] == "01/06/1997"


def test_leiaute_novo_lama_litologia_e_outros(est):
    d = agp.ler(_ler_arquivo(NOVO), est)
    c1, c2 = d["corridas"]
    assert (c1["corrida"], c1["rm"], c1["t_rm"], c1["rmf"], c1["t_rmf"], c1["bht"]) == ("01", 0.153, 91.0, 0.123, 93.0, 122.0)
    assert c1["data"] == "10/03/2005" and c1["tipo_lama"] == "NACL COM POLIMEROS" and c1["prof_alcancada"] == 600.0
    assert c2["bht"] == 180.0 and c2.get("rm") is None                  # o maior BHT entre os grupos
    assert d["temperaturas"][0]["temperatura_f"] == 185.0
    assert [(p["tipo"], p["topo"], p["base"]) for p in d["perfis"]] == [("GR", 5.0, 590.0), ("AITH", 590.0, 1495.0)]
    assert [(i["fluido"], i["topo"]) for i in d["indicios"]] == [("óleo", 540.0), ("gás", 889.0)]
    assert d["litologia"][2] == {"topo": 300.0, "base": 320.0, "codigo": "", "rocha": "ARENITO",
                                 "descricao": "CINZA ESBRANQUICADO FINO SUBARREDONDADO"}
    assert [(r["prof"], r["diametro"]) for r in d["revestimentos"]] == [(146.7, "13 3/8"), (1495.0, "5 1/2")]


def test_leiaute_novo_no_banco(tmp_path, est):
    b = Banco(str(tmp_path / "p.sqlite"))
    # pasta com o nome novo (ANP) e o AGP também: confere
    agp.gravar(b, bacia="Potiguar", caminho="/P/1-TST-2-RN/AGP/1-TST-2-RN_dados.txt", poco_caminho="/P/1-TST-2-RN/",
               poco_pasta="1-TST-2-RN", tamanho=9000, texto=_ler_arquivo(NOVO), estratigrafia=est)
    # o _cabecalho.txt só tem o nome antigo da Petrobras: fica no poço da pasta
    agp.gravar(b, bacia="Potiguar", caminho="/P/1-TST-2-RN/AGP/1-tst-2-rn_cabecalho.txt", poco_caminho="/P/1-TST-2-RN/",
               poco_pasta="1-TST-2-RN", tamanho=3000, texto=_ler_arquivo(SO_CABECALHO), estratigrafia=est)
    gs = agp.do_poco(b, "1-TST-2-RN")
    assert [g["caminho"].rsplit("/", 1)[1] for g in gs] == ["1-TST-2-RN_dados.txt", "1-tst-2-rn_cabecalho.txt"]
    assert [g["confere"] for g in gs] == [1, None] and gs[1]["poco_agp"] == "1XYZ 0002 RN"
    with b.conexao() as c:
        assert {r[0] for r in c.execute("SELECT leitor FROM agp")} == {agp.VERSAO_LEITOR}
    assert len(agp.unidades_do_poco(b, "1-TST-2-RN")) == 11
    # pasta com o nome antigo (SIGLA DO PAIS) também confere
    agp.gravar(b, bacia="Potiguar", caminho="/P/1-XYZ-2-RN/AGP/x_dados.txt", poco_caminho="/P/1-XYZ-2-RN/",
               poco_pasta="1-XYZ-2-RN", tamanho=9001, texto=_ler_arquivo(NOVO), estratigrafia=est)
    assert agp.do_poco(b, "1-TST-2-RN")[0]["confere"] == 1


# ------------------------------------------------ profundidade medida e cota (poço direcional)
_V = " L   B  F {n:<7}{c} {t:>8}(  {ct:>6.1f})              {b}                A        A.G.P.  ANTIGO               01/01/1900"
_UNIDS = [("ACU", "312010", 5.0, 400.0), ("ALAGAM", "318742", 400.0, 900.0), ("PENDEN", "416548", 900.0, None)]


def _agp_direcional(medidas="", unids=_UNIDS, extra=""):
    """AGP antigo sintético do 7-XX-2D-RN (mesa a 50 m)."""
    linhas = [_V.format(n=n, c=c, t=t, ct=50 - t, b=f"{b:>7} ({50 - b:>6.0f}.)" if b else " " * 17) for n, c, t, b in unids]
    return ("                 AGP: Dados Gerais de Poços\n POÇO           :   7XX 0002D RN\n"
            " BACIA          :   POTIGUAR\n MESA ROTATIVA  :     50.0                                  P.F.SONDADOR   :   1200.0\n"
            "\n UNID.VERTICALIZADAS -\n -------------------\n" + "\n".join(linhas) + "\n" + medidas + extra)


_MEDIDAS = """ UNIDADES MEDIDAS    -                                      /7XX 0002D RN
 -------------------
 TIP QL MET N O M E  CODIGO   TOPO    DESC. TOPO    BASE    DESC. BASE     E/W     N/S    FONTE DE INTERPRETACAO        DATA
 L   B   E  F ACU    312010      5.0  DISCORDANCIA    420.0                               A.G.P.  ANTIGO                01/01/1900
 L   B   A  F ALAGAM 318742    420.0  FALH.INTERNA   1000.0                - 102  -   7   A.G.P.  ANTIGO                01/01/1900
 L   B   A  F PENDEN 416548   1000.0                                       - 145  +   7   A.G.P.  ANTIGO                01/01/1900
"""


def test_topo_medido_vem_da_tabela_unidades_medidas():
    us = {u["sigla"]: u for u in agp.ler(_agp_direcional(_MEDIDAS))["unidades"]}
    assert (us["ALAGAM"]["topo"], us["ALAGAM"]["base"]) == (420.0, 1000.0)
    assert (us["ALAGAM"]["topo_vertical"], us["ALAGAM"]["base_vertical"]) == (400.0, 900.0)
    assert us["ALAGAM"]["cota_topo"] == -350.0 and us["ALAGAM"]["referencia"] == "medida"    # a cota do arquivo está certa
    assert (us["PENDEN"]["topo"], us["PENDEN"]["base"]) == (1000.0, None)                     # afastamento não é base


def test_unidade_fora_da_tabela_medida():
    unids = [*_UNIDS, ("APODI", "310000", 650.0, None), ("TIBAU", "044000", 400.0, 900.0), ("FUNDO", "999999", 1100.0, None)]
    us = {u["sigla"]: u for u in agp.ler(_agp_direcional(_MEDIDAS, unids))["unidades"]}
    assert (us["TIBAU"]["topo"], us["TIBAU"]["base"], us["TIBAU"]["referencia"]) == (420.0, 1000.0, "medida")
    assert (us["APODI"]["topo"], us["APODI"]["referencia"]) == (710.0, "aproximada")      # no meio de 420 e 1.000
    assert (us["FUNDO"]["topo"], us["FUNDO"]["referencia"]) == (1100.0, "vertical")       # abaixo de tudo: sem como saber


def _banco_direcional(tmp_path, monkeypatch, texto):
    b = Banco(str(tmp_path / "p.sqlite"))
    agp.gravar(b, bacia="Potiguar", caminho="/P/7-XX-2D-RN/AGP/a_agp.txt", poco_caminho="/P/7-XX-2D-RN/",
               poco_pasta="7-XX-2D-RN", tamanho=len(texto), texto=texto)
    # vertical até 400 m; depois, 100 m medidos descem 80 m
    traj = {"md": [0.0, 400.0, 1400.0], "tvd": [0.0, 400.0, 1200.0], "norte": [0.0, 0.0, 600.0], "leste": [0.0, 0.0, 0.0]}
    monkeypatch.setattr(agp.mdi, "do_poco", lambda banco, pid: traj)
    return b


def test_sem_a_tabela_medida_o_topo_fica_e_a_cota_vem_da_trajetoria(tmp_path, monkeypatch):
    b = _banco_direcional(tmp_path, monkeypatch, _agp_direcional())
    for us in (agp.unidades_do_poco(b, "7-XX-2D-RN"), agp.do_poco(b, "7-XX-2D-RN")[0]["dados"]["unidades"]):
        us = {u["sigla"]: u for u in us}
        assert (us["PENDEN"]["topo"], us["PENDEN"]["cota_topo"]) == (900.0, -750.0)      # 50 − 800
        assert us["PENDEN"]["cota_origem"] == "trajetoria"
        assert us["ACU"]["cota_topo"] == 45.0 and "cota_origem" not in us["ACU"]        # trecho vertical: a do arquivo
    # AGP lido por um leitor antigo: não se sabe qual dos dois casos é, então nada muda até reler
    with b.conexao() as c:
        c.execute("UPDATE agp SET leitor = 2")
    assert {u["sigla"]: u["cota_topo"] for u in agp.unidades_do_poco(b, "7-XX-2D-RN")}["PENDEN"] == -850.0


def test_so_vertical_usa_a_trajetoria(tmp_path, monkeypatch):
    unids = [*_UNIDS, ("FUNDO", "999999", 1100.0, None)]
    b = _banco_direcional(tmp_path, monkeypatch, _agp_direcional(_MEDIDAS, unids))
    us = {u["sigla"]: u for u in agp.unidades_do_poco(b, "7-XX-2D-RN")}
    assert (us["FUNDO"]["topo"], us["FUNDO"]["cota_topo"], us["FUNDO"]["referencia"]) == (1275.0, -1050.0, "trajetoria")
    assert us["ALAGAM"]["topo"] == 420.0                     # a tabela do AGP vale mais que a trajetória


def test_reler_pendentes_usa_a_copia_do_projeto(tmp_path, monkeypatch):
    b = _banco_direcional(tmp_path, monkeypatch, _agp_direcional(_MEDIDAS))
    dados = _agp_direcional(_MEDIDAS).encode("cp1252")
    (tmp_path / "agp" / "Potiguar").mkdir(parents=True)
    (tmp_path / "agp" / "Potiguar" / "a_agp.txt").write_bytes(dados)
    with b.conexao() as c:
        c.execute("UPDATE agp SET leitor = 2, arquivo_local = 'agp/Potiguar/a_agp.txt', tamanho = ?", (len(dados),))
        c.execute("UPDATE agp_unidades SET topo = 1, referencia = NULL")
    assert agp.reler_pendentes(b, str(tmp_path)) == 1 and agp.reler_pendentes(b, str(tmp_path)) == 0
    assert [u["topo"] for u in agp.unidades_do_poco(b, "7-XX-2D-RN")] == [5.0, 420.0, 1000.0]
    # sem a cópia, ou com um caminho para fora da pasta: não mexe
    with b.conexao() as c:
        c.execute("UPDATE agp SET leitor = 2, arquivo_local = 'agp/../p.sqlite'")
    assert agp.reler_pendentes(b, str(tmp_path)) == 0


# ------------------------------------------------ testes, testemunhos e teste a cabo
_SECOES_ANTIGO = """---------------
 TESTEMUNHOS -
---------------
     TIPO DO TESTEMUNHO           NUMERO       TOPO / COTA        BASE / COTA     RECUPERADO  FLAG.EXISTENCIA      LITOTECA
  CONVENCIONAL (BROCA DIAMANTE )   001       975.0 ( -925.0)    993.0 ( -943.0)      5.94           1             E&P-SE/AL
  CONVENCIONAL (BROCA ROLAMENTO)   002       993.0 ( -943.0)   1011.0 ( -961.0)                     1             E&P-SE/AL
------------------------------------------------
 PERFIS: DADOS DE PRE-TESTES (TOMADAS DE PRESSAO)
------------------------------------------------
 TIPO DE PERFIL:              RFT     NUMERO DA CORRIDA:           02     NUMERO DO PRE-TESTE:         02
 PROFUNDIDADE MEDIDA:     726.0   (  -676.0)
 PRESSAO HIDROSTATICA:     1310.0     PRESSAO ESTATICA:          1102.0     QUAL. DA ESTATICA:  ESTABILIZADA
-----------------------------------------------
 PERFIS: DADOS DE TESTES (AMOSTRAGEM E ANALISE)
-----------------------------------------------
 TIPO DE PERFIL:              RFT     NUMERO DA CORRIDA:           02
 PROF. DO TESTE:          726.0       FLUIDO RECUPERADO:     FILTRADO     TEMPO AMOSTRAGEM:
 SALINIDADE FASE AQUOSA:       80     PH:
----------------------
 SECAO NUNCA VISTA -
----------------------
 TESTES DE FORMACAO -
 -------------------
 NUMERO - TFC 01
 -----------------------
 DATA : 22/03/1992         TIPO : CONVENCIONAL                      CIA : PETROBRAS
 TOPO : 1184.1 M           BASE : 1197.1M                           PROF. POCO TESTE :  1200.0 M
 TEMP. MAX. TESTE :        FONTE DA TEMP. MAX. : DADO NAO REVISTO
 RESULTADO : CONCLUSIVO (QUALITATIVO OU QUANTITATIVO)
 FLUIDO RECUPERADO :     AGUA SALGADA CORTADA POR GAS              VOLUME :  0.73M3       MODO DE RECUPERACAO : DADO NAO REVISTO
 CONCENTRACAO SALINIDADE DA AMOSTRA :   38 MG/L DE NA CL * 1000    RW A 75 F :  0.171
 PRESSAO ESTATICA EXTRAPOLADA :  210.8 KGF/CM2
"""


def test_testemunhos_teste_a_cabo_e_salinidade_do_leiaute_antigo():
    d = agp.ler(_agp_direcional(extra=_SECOES_ANTIGO))
    assert d["testemunhos"][0] == {"numero": "001", "tipo": "CONVENCIONAL (BROCA DIAMANTE)", "topo": 975.0, "base": 993.0,
                                   "recuperado_m": 5.94}
    assert [t["recuperado_m"] for t in d["testemunhos"]] == [5.94, None] and d["indicios"] == []
    p, = d["pressoes_cabo"]
    # o arquivo não diz a unidade da pressão nem a da salinidade: o SIAPP também não
    assert (p["prof"], p["estatica"], p["hidrostatica"], p["unidade"]) == (726.0, 1102.0, 1310.0, "")
    a, = d["amostras_cabo"]
    assert (a["fluidos"], a["salinidade_mg_l"], a["salinidade_arquivo"]) == (["FILTRADO"], None, 80.0)
    t, = d["testes"]
    assert (t["salinidade_mg_l"], t["rw_75f"], t["temp_max"]) == (38000.0, 0.171, "")
    assert t["fluidos"] == ["AGUA SALGADA CORTADA POR GAS"]
    assert (t["pressao_estatica"], t["pressao_unidade"]) == (210.8, "kgf/cm2")
    assert d["desconhecidas"] == ["SECAO NUNCA VISTA"]


@pytest.mark.parametrize("bruto,mg_l", [(38, 38000.0), (149.029, 149029.0), (18150, 18150.0), (900000, None), (0, None), (None, None)])
def test_salinidade_em_mg_l(bruto, mg_l):
    assert agp.salinidade_mg_l(bruto) == mg_l


_SECOES_NOVO = """ __________________________________________
 DADOS DE PRE-TESTES (REGISTROS DE PRESSAO)
 __________________________________________
  TIPO DE PERFIL      : MDT      NUMERO DA PERFILAGEM  : 02     NUM. PRE-TESTE : 001
  PROF. MEDIDA        : 1125.50 (-1079.50)
  PRESSAO HIDROST     : 1815.0 psi    PRESSAO ESTATICA : 1657.6 psi    QUALIDADE ESTATICA : ESTABILIZADA
 _________________________________
 TESTE DE FORMACAO - Dados Gerais
 _________________________________
  NUMERO DO TESTE     : 01
  TIPO DO TESTE       : CONVENCIONAL
  TOPO DO TESTE       : 1285.00(-1239.00)
  BASE DO TESTE       : 1295.00(-1249.00)
  RESULTADO TESTE     : CONCLUSIVO
 ________________________________________
 TESTE DE FORMACAO - Amostra do Teste
 ________________________________________
  CONCENTRACAO DA SALINIDADE :12.600 (Campo) 14.900 (Laboratorio)   Unidade :mg/l naclx1000
 _________________________________
 TESTEMUNHAGEM
 _________________________________
N.SIDE   NUM.   TOPO     COTA       BASE     COTA       RECUPERADO DATA AMOSTRAGEMDIAMETRO   TIPO TESTEMUNHO        DESCRICAO
   00      01   1185.00 (-1139.00)  1193.20 (-1147.20)  7.71       24/02/2008      4         CONVENCIONAL (BROCA DIAMANTE)   ARN CNZ
  CTN AVM,FNO,SNG
 _______________________
 DADOS DE TAMPONAMENTO
 _______________________
"""


def test_testes_e_testemunhos_do_leiaute_novo(est):
    d = agp.ler(_ler_arquivo(NOVO).rstrip("\n") + "\n" + _SECOES_NOVO, est)
    t, = d["testes"]
    assert (t["numero"], t["topo"], t["base"], t["salinidade_mg_l"]) == ("01", 1285.0, 1295.0, 14900.0)    # laboratório
    p, = d["pressoes_cabo"]
    assert (p["prof"], p["estatica"], p["unidade"], p["qualidade"]) == (1125.5, 1657.6, "psi", "ESTABILIZADA")
    c, = d["testemunhos"]
    assert (c["topo"], c["base"], c["recuperado_m"], c["tipo"]) == (1185.0, 1193.2, 7.71, "CONVENCIONAL (BROCA DIAMANTE)")
    assert d["nao_lidas"] == ["tamponamento"] and "CTN AVM,FNO,SNG" not in d["desconhecidas"]
    assert len(d["litologia"]) == 3                       # o resto do arquivo continua lido


def test_dicionario_tem_fonte_e_nao_repete():
    caminho = os.path.join(RAIZ, "recursos", "estratigrafia.json")
    with open(caminho, encoding="utf-8") as f:
        d = json.load(f)
    siglas = [u["sigla"] for u in d["unidades"]]
    codigos = [c for u in d["unidades"] for c in u["codigos"]]
    assert len(siglas) == len(set(siglas)) and len(codigos) == len(set(codigos))
    assert all(len(c) == 6 and c.isdigit() for c in codigos)
    assert {u["fonte"] for u in d["unidades"] if u.get("fonte")} == set(d["fontes"])      # nem fonte solta, nem faltando
    est = agp.ler_estratigrafia(caminho)
    assert (est["RIACHU"], est["344042"], est["SPA"]) == ("Riachuelo", "Riachuelo", "Praias e aluviões")
    assert "437048" not in est and "CSO-3" not in est             # leitura do SIAPP: só com a confirmação da pessoa
    assert "Feijó" in agp.fontes_estratigrafia(caminho)["RIACHU"] and "FLHCAP" not in est


def test_nome_novo_chega_ao_agp_ja_lido(tmp_path, texto, est):
    """Dicionário maior: os AGPs gravados com a sigla ganham o nome sem ler o arquivo; as escolhas de topo continuam."""
    from motor import topos
    b = Banco(str(tmp_path / "p.sqlite"))
    agp.gravar(b, bacia="Potiguar", caminho="/a.txt", poco_caminho="/P/", poco_pasta="7-TST-1-RN", tamanho=len(texto), texto=texto)
    with b.conexao() as c:
        pid = c.execute("SELECT poco_id FROM agp").fetchone()[0]
        assert c.execute("SELECT count(*) FROM agp_unidades WHERE nome = 'Jandaíra'").fetchone()[0] == 0
    topos.escolher(b, pid, "MARIZAL", "rfp")
    assert agp.atualizar_nomes(b, est) > 0 and agp.atualizar_nomes(b, est) == 0
    assert "Jandaíra" in {u["nome"] for u in agp.unidades_do_poco(b, pid)}
    assert "Jandaíra" in {u["nome"] for u in agp.do_poco(b, pid)[0]["dados"]["unidades"]}
    assert topos.escolhas(b, pid) == {"MARIZA": "rfp"}
