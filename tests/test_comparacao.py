"""Comparar todos os campos (2.0): produção somada por campo e mês, e o mesmo resultado da tela de um campo."""
import os

import numpy as np
import pytest
from externos_util import (
    DUTO,
    PT_ANTIGO,
    PT_NOVO,
    PT_SEM,
    URL_PM,
    URL_PT_NOVO,
    SessaoFalsa,
    camadas_para_comparar,
    publicar_copia,
    quadrado,
)

from motor import comparacao as mcf
from motor import copia_anp as mcp
from motor import economia as mec
from motor import producao as mpr
from motor import viabilidade as mvi
from motor.banco import Banco

@pytest.fixture
def lugar(tmp_path):
    """Projeto com as camadas (o duto passa a ~11 km de CAMPO TESTE e cruza TIGRE) e o acervo comum vazio."""
    pasta, comum = str(tmp_path / "proj"), str(tmp_path / "comum")
    camadas_para_comparar(pasta)
    return Banco(os.path.join(pasta, "projeto.sqlite")), pasta, comum


def test_soma_por_campo_e_mes_sem_contar_linha_repetida():
    r = {k: None for k in mpr.VOLUMES_POCO}
    linha = {**r, "campo": "Alfa", "poco": "1", "periodo": "2020-01", "instalacao": "", "ambiente": "TERRA", "oleo_m3": 10.0}
    somas = mcf._somar([linha, dict(linha), {**linha, "poco": "2", "oleo_m3": 5.0}, {**linha, "periodo": "2020-02"}])
    i = mpr.VOLUMES_POCO.index("oleo_m3")
    assert somas[("ALFA", "2020-01", "TERRA")][i] == 15 and somas[("ALFA", "2020-02", "TERRA")][i] == 10
    assert somas[("ALFA", "2020-01", "TERRA")][mpr.VOLUMES_POCO.index("agua_m3")] is None          # sem dado não é zero


def test_baixar_soma_igual_a_producao_de_um_campo_e_nao_rele(lugar):
    banco, pasta, comum = lugar
    s = SessaoFalsa()
    assert mcf.situacao(comum) == {"campos": 0}
    feito = mcf.baixar_producao(pasta, comum, sessao=s)
    assert feito["lidos"] == 3 and not feito["faltaram"]
    sit = mcf.situacao(comum)
    assert sit["ate"] == "2026-06" and sit["campos"] == 4                           # teste, outro, tigre e mar
    mpr.baixar(banco, pasta, "CAMPO TESTE", sessao=s, pasta_comum=comum, pd=False, zona=False)
    a, b = mec.acumulados(banco, "CAMPO TESTE"), mec.acumulados(mcf.totais(comum), "CAMPO TESTE")
    assert all(a[k] == pytest.approx(b[k]) for k in ("np", "gp", "wp", "wi", "gi"))
    assert mcf.baixar_producao(pasta, comum, sessao=s)["lidos"] == 0


def test_arquivo_que_sai_da_pagina_nao_soma_duas_vezes(lugar):
    _, pasta, comum = lugar
    s = SessaoFalsa()
    mcf.baixar_producao(pasta, comum, sessao=s)
    antes = mec.acumulados(mcf.totais(comum), "CAMPO TESTE")["np"]
    novo = URL_PT_NOVO.replace("_2_trim", "")
    s.arquivos[mpr.PAGINA_PRODUCAO] = s.arquivos[mpr.PAGINA_PRODUCAO].replace(b"_2_trim", b"")
    s.arquivos[novo] = s.arquivos.pop(URL_PT_NOVO)
    mcf.baixar_producao(pasta, comum, sessao=s)
    assert mec.acumulados(mcf.totais(comum), "CAMPO TESTE")["np"] == pytest.approx(antes)


def test_cancelar_guarda_o_que_ja_veio(lugar):
    _, pasta, comum = lugar
    vistos = []
    with pytest.raises(mpr.Cancelado):
        mcf.baixar_producao(pasta, comum, sessao=SessaoFalsa(), progresso=vistos.append,
                            cancelar=lambda: any("2015" in t for t in vistos))
    assert mcf.situacao(comum)["ate"] == "1983-01"
    mcf.baixar_producao(pasta, comum, sessao=SessaoFalsa())
    assert mcf.situacao(comum)["ate"] == "2026-06"


def test_arquivo_que_falha_nao_vira_mes_sem_producao(lugar):
    _, pasta, comum = lugar
    s = SessaoFalsa()
    del s.arquivos[URL_PM]
    assert mcf.baixar_producao(pasta, comum, sessao=s)["faltaram"] == ["producao-mar-2026.csv"]
    assert not mec.acumulados(mcf.totais(comum), "CAMPO TESTE")["serie_completa"]


COPIA = {1983: PT_ANTIGO, 2015: PT_SEM, 2026: PT_NOVO}


@pytest.fixture
def com_copia(monkeypatch):
    """Solta a cópia da Comunidade, que o conftest bloqueia, com arquivos falsos."""
    def baixar(self, nome, limite, rotulo=""):
        r = self.sessao.get(mcp.PREFIXO + nome)
        if r.status_code != 200:
            raise mcp.ErroCopia(nome)
        return r.content
    monkeypatch.setattr(mcp.CopiaANP, "_baixar", baixar)
    s = SessaoFalsa()
    publicar_copia(s, COPIA, {})
    return s


def test_producao_vem_da_copia_e_so_o_ano_mudado_e_lido_de_novo(lugar, com_copia):
    _, pasta, comum = lugar
    s = com_copia
    del s.arquivos[mpr.PAGINA_PRODUCAO]                     # não precisa do site da ANP
    copia = lambda: mcp.CopiaANP(comum, sessao=s)           # noqa: E731
    assert mcf.atualizar_da_copia(comum, copia()) == 0      # quem não usa a comparação não baixa nada
    r = mcf.baixar_producao(pasta, comum, sessao=s)
    assert r["lidos"] == 3 and r["copia_de"] and not r["faltaram"]
    antes = mec.acumulados(mcf.totais(comum), "CAMPO TESTE")
    assert antes["serie_completa"] and antes["np"] == pytest.approx(858.1 + 100.5 + 186.18 + 36.08 + 180)
    publicar_copia(s, {**COPIA, 2026: PT_NOVO.replace("186,18", "286,18")}, {})
    assert mcf.atualizar_da_copia(comum, copia()) == 1
    assert mec.acumulados(mcf.totais(comum), "CAMPO TESTE")["np"] == pytest.approx(antes["np"] + 100)
    assert not mcf.pendentes(mcf.totais(comum), copia())


def test_ano_que_falha_na_copia_vem_da_anp(lugar, com_copia):
    _, pasta, comum = lugar
    ind = publicar_copia(com_copia, COPIA, {})
    del com_copia.arquivos[mcp.PREFIXO + ind["producao_poco"]["2015"]["arquivo"]]
    r = mcf.baixar_producao(pasta, comum, sessao=com_copia)
    assert r["lidos"] == 3 and not r["faltaram"]
    with mcf.totais(comum).leitura() as c:
        arquivos = {x[0] for x in c.execute("SELECT DISTINCT arquivo FROM producao_poco")}
    assert "producao-terra-2015-2sem.csv" in arquivos and len(arquivos) == 3


def test_copia_parada_deixa_os_anos_recentes_com_a_anp(lugar, com_copia):
    _, pasta, comum = lugar
    publicar_copia(com_copia, COPIA, {}, gerado_em="2026-01-01T00:00:00Z")
    mcf.baixar_producao(pasta, comum, sessao=com_copia)
    with mcf.totais(comum).leitura() as c:
        por_ano = dict(c.execute("SELECT substr(periodo, 1, 4), arquivo FROM producao_poco").fetchall())
    assert "producao-mar-2026.csv" in por_ano["2026"] and por_ano["1983"].endswith(".csv.gz")


def test_comparacao_da_o_mesmo_numero_da_tela_de_um_campo(lugar):
    banco, pasta, comum = lugar
    mcf.baixar_producao(pasta, comum, sessao=SessaoFalsa())
    r = mcf.comparar(banco, pasta, comum, DUTO, {"fluido": "h2", "diametro_pol": 10})
    por = {x["campo"]: x for x in r["linhas"]}
    x = por["CAMPO TESTE"]
    rel = mvi.relatorio(banco, pasta, "CAMPO TESTE")
    av = mec.avaliar(mcf.fonte_producao(banco, mcf.totais(comum), "CAMPO TESTE"), "CAMPO TESTE", rel["distancias"],
                     {"fluido": "h2", "diametro_pol": 10}, None, rel)
    li = next(z for z in av["linhas"] if z["id"] == DUTO)
    assert x["distancia_km"] == li["distancia_km"] and x["custo_r"] == pytest.approx(li["custo_r"])
    assert x["metodos"]["simples"]["indicador"] == pytest.approx(li["indicadores"]["simples"])
    assert x["metodos"]["simples"]["faixa"] == pytest.approx(li["faixa"]["simples"])
    # cruzado pelo duto: sem indicador; sem produção: distância e custo, e no fim da ordem
    assert por["Tigre"]["toca"] and por["Tigre"]["metodos"]["simples"]["indicador"] is None
    assert por["SEM NADA"]["sem_producao"] and por["SEM NADA"]["custo_r"] > 0
    assert "no mar" in por["CAMPO MAR"]["atencao"]
    ordem = [z["campo"] for z in mcf.ordenar(r["linhas"], "simples")]
    assert set(ordem[:2]) == {"CAMPO TESTE", "CAMPO MAR"}
    linhas = mcf.linhas_csv(r, "simples")
    assert [z[0] for z in linhas] == [1, 2, None, None] and len(linhas[0]) == len(mcf.COLUNAS_CSV)


def test_dado_do_reservatorio_nao_passa_de_um_campo_para_outro(lugar):
    banco, pasta, comum = lugar
    mcf.baixar_producao(pasta, comum, sessao=SessaoFalsa())
    mpr.guardar_campo(banco, "CAMPO TESTE", viabilidade={"bo": "1,2", "bg": "0,006", "rs": "10", "diametro_pol": "20"})
    r = mcf.comparar(banco, pasta, comum, DUTO, {"bo": "1,5", "bg": "0,01", "rs": "1"})
    por = {x["campo"]: x for x in r["linhas"]}
    assert por["CAMPO TESTE"]["metodos"]["poroso"]["capacidade"] is not None and por["CAMPO TESTE"]["dados_seus"] == ["bg", "bo", "rs"]
    assert por["CAMPO MAR"]["metodos"]["poroso"]["falta"]                 # o Bo digitado era de outro campo
    assert r["custo"]["diametro_pol"] == 8                                # o diâmetro é o da comparação, não o do campo
    with banco.conexao() as c:
        c.execute("INSERT INTO pocos (id, campo, prof_vertical) VALUES ('p', 'CAMPO MAR', 2500)")
    r = mcf.comparar(banco, pasta, comum, DUTO, {"api_para_todos": 30})
    por = {x["campo"]: x for x in r["linhas"]}
    atencao = {z[1]: z[18] for z in mcf.linhas_csv(r, "molecula")}
    assert "API suposto" in atencao["CAMPO MAR"] and "API suposto" not in atencao["CAMPO TESTE"]
    assert not any("API suposto" in z[18] for z in mcf.linhas_csv(r, "simples"))
    assert por["CAMPO MAR"]["api_suposto"] and por["CAMPO MAR"]["metodos"]["molecula"]["indicador"] > 0


def test_sem_producao_de_todos_vale_a_do_projeto(lugar):
    banco, pasta, comum = lugar
    mpr.baixar(banco, pasta, "CAMPO TESTE", sessao=SessaoFalsa(), pd=False, zona=False)
    por = {x["campo"]: x for x in mcf.comparar(banco, pasta, comum, DUTO, {})["linhas"]}
    assert por["CAMPO TESTE"]["metodos"]["simples"]["indicador"] > 0 and por["CAMPO MAR"]["sem_producao"]


def test_fonte_da_producao_fica_com_a_serie_mais_completa(lugar):
    banco, pasta, comum = lugar
    s = SessaoFalsa()
    mpr.baixar(banco, pasta, "CAMPO TESTE", ano_ini=2026, sessao=s, zona=False)     # só um pedaço, mas traz o PD
    mcf.baixar_producao(pasta, comum, sessao=s)
    todos = mcf.totais(comum)
    mcf.fonte_producao(banco, todos, "CAMPO TESTE")
    assert mpr.campo_guardado(todos, "CAMPO TESTE")["pd"]                          # o acumulado do Plano confere a série
    mpr.baixar(banco, pasta, "CAMPO MAR", sessao=s, zona=False, pd=False)
    assert mcf.fonte_producao(banco, todos, "CAMPO MAR") is banco                   # empate: a do projeto
    assert mcf.fonte_producao(banco, None, "CAMPO TESTE") is banco


def test_campo_sem_data_de_inicio_com_tudo_lido_esta_completo(tmp_path):
    b = Banco(str(tmp_path / "b.sqlite"))
    with b.conexao() as c:
        c.execute("INSERT INTO producao_poco (campo, poco_anp, periodo, oleo_m3) VALUES ('X', 'p', '2020-01', 5)")
    mpr.guardar_campo(b, "X", ficha={}, anos_lidos=[1941, 2026])
    assert mec.acumulados(b, "X")["serie_completa"]
    mpr.guardar_campo(b, "X", ficha={"inicio_producao": "01/01/2010"})
    a = mec.acumulados(b, "X")
    assert not a["serie_completa"] and "mudado de nome" in a["avisos"][0]


def test_poda_pelas_caixas_nao_muda_a_distancia():
    rng = np.random.default_rng(3)
    linhas = [np.cumsum(rng.normal(0, 0.05, (40, 2)), axis=0) + rng.uniform(-3, 3, 2) for _ in range(30)]
    alvo = mvi._indice_alvo({"features": [{"geometry": {"type": "LineString", "coordinates": x.tolist()}} for x in linhas]})
    for _ in range(12):
        x, y = rng.uniform(-3, 3, 2)
        anel = np.array(quadrado(x, y, 0.1)[0])
        km = mvi.distancia_area([anel], alvo)[0]
        plano = mvi.Plano(float(anel[:, 1].mean()), float(anel[:, 0].mean()))
        pts = np.vstack([anel[i] + (anel[i + 1] - anel[i]) * t for i in range(4) for t in np.linspace(0, 1, 60)])
        px, py = plano.xy(pts[:, 1], pts[:, 0])
        ax, ay = plano.xy(alvo["sa"][:, 1], alvo["sa"][:, 0])
        bx, by = plano.xy(alvo["sb"][:, 1], alvo["sb"][:, 0])
        bruta = mvi._menor(px, py, ax, ay, bx, by)[0]                     # sem poda nenhuma, por amostras da borda
        assert km <= bruta * 1.01 + 0.01 and (km == 0 or km >= bruta * 0.97 - 0.1)
