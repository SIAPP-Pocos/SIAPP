"""Profundidade, pressão e temperatura do reservatório pelo que foi lido nos poços (dados inventados, contas à mão)."""
import json

import pytest

from motor import condicoes as mco
from motor.banco import Banco

KGF = 0.980665


def poco(b, pid, *, campo="CAMPO A", mar=False, lamina=None, fim="2000-01-01", vertical=None, traj=None):
    with b.conexao() as c:
        c.execute("INSERT INTO pocos (id, campo, terra_mar, lamina_agua, termino, prof_vertical) VALUES (?, ?, ?, ?, ?, ?)",
                  (pid, campo, "M" if mar else "T", lamina, fim, vertical))
        if traj:
            c.execute("INSERT INTO direcionais (bacia, caminho, poco_id, dados, arquivo_local) VALUES ('B', ?, ?, ?, '')",
                      (pid, pid, json.dumps(traj)))


def item(b, pid, tipo, topo, base=None, valor=None, unidade=None, texto=None, extra=None, confere=1, doc="rfp"):
    rel = f"{pid}-{tipo}-{topo}.pdf"
    with b.conexao() as c:
        c.execute("INSERT INTO leituras (rel, poco_id, leitor, versao, documento, confere, lido_em) VALUES (?, ?, 'cdpe', 1, ?, ?, '')",
                  (rel, pid, doc, confere))
        c.execute("INSERT INTO dados_poco (rel, poco_id, tipo, ordem, prof_topo, prof_base, valor, unidade, texto, extra, pagina) "
                  "VALUES (?, ?, ?, 1, ?, ?, ?, ?, ?, ?, 3)", (rel, pid, tipo, topo, base, valor, unidade, texto, json.dumps(extra or {})))


def agp(b, pid, temperaturas=(), zonas=()):
    with b.conexao() as c:
        c.execute("INSERT INTO agp (bacia, caminho, poco_id, confere, tamanho, dados, lido_em) VALUES ('B', ?, ?, 1, 1, ?, '')",
                  (f"{pid}.agp", pid, json.dumps({"temperaturas": list(temperaturas), "zonas": list(zonas), "unidades": []})))


@pytest.fixture
def b(tmp_path):
    return Banco(str(tmp_path / "p.sqlite"))


def test_sem_leitura_nao_inventa(b):
    poco(b, "1-A-1-RN")
    r = mco.Leitor(b).campo("Campo A", 2005)
    assert r["profundidade"] is None and r["pressao"] is None and r["temperatura"] is None and r["pocos"] == 1


def test_profundidade_pela_primeira_fonte_de_cada_poco_e_na_vertical(b):
    poco(b, "1-A-1-RN")
    item(b, "1-A-1-RN", "canhoneado", 1000, 1020)
    item(b, "1-A-1-RN", "analise_perfil", 1500, 1600)                       # o canhoneado vale antes
    poco(b, "1-A-2-RN", traj={"md": [0, 1000, 3000], "tvd": [0, 1000, 2000], "norte": [0, 0, 0], "leste": [0, 0, 0], "md_final": 3000})
    item(b, "1-A-2-RN", "canhoneado", 1400, 1600)                           # 1.500 medidos = 1.250 na vertical
    poco(b, "1-A-3-RN", campo="OUTRO")
    item(b, "1-A-3-RN", "canhoneado", 4000, 4100)
    r = mco.Leitor(b).campo("campo a")["profundidade"]
    assert r["valor"] == pytest.approx((1010 + 1250) / 2) and r["pocos"] == 2 and r["faixa"] is None
    assert "1-A-1-RN" in r["fonte"] and r["origem"] == "calculado"


def test_pressao_so_a_original(b):
    poco(b, "1-A-1-RN", fim="1999-05-01")
    item(b, "1-A-1-RN", "teste_tfr", 1000, 1010, valor=110, extra={"prof_referencia": 1000}, doc="tfr")
    poco(b, "7-A-2-RN", fim="2015-01-01")
    item(b, "7-A-2-RN", "pressao_formacao", 1000, valor=60, texto="estabilizada")
    item(b, "7-A-2-RN", "pressao_formacao", 1100, valor=300, texto="não estabilizou")
    le = mco.Leitor(b)
    r = le.campo("CAMPO A", 2000)["pressao"]
    assert r["valor"] == pytest.approx((110 * KGF - 1.01325) / 1000) and r["inicial"] and r["usar"] and r["n"] == 1
    # só a medida de depois do início da produção, abaixo da hidrostática: não usa e diz por quê
    r = le.pressao(["7-A-2-RN"], 2000)
    assert not r["usar"] and "depletado" in r["nota"] and r["n"] == 1
    # documento de outro poço e medida impossível ficam de fora
    poco(b, "1-A-3-RN")
    item(b, "1-A-3-RN", "teste_formacao", 1000, 1010, valor=100, confere=0)
    item(b, "1-A-3-RN", "teste_formacao", 1200, 1210, valor=900)
    assert mco.Leitor(b).pressao(["1-A-3-RN"]) is None


def test_temperatura_em_terra_e_no_mar(b):
    poco(b, "1-A-1-RN")
    agp(b, "1-A-1-RN", [{"prof": 2000, "temperatura_f": 185.0, "metodo": "HORNER"},          # 85 °C → 30 °C/km
                        {"prof": 2000, "temperatura_f": 150.0, "metodo": "NAO REVISTO"}, {"prof": 100, "temperatura_f": 100}])
    item(b, "1-A-1-RN", "temperatura", 2000, valor=60, unidade="°C")                          # a máxima vale menos que o AGP
    r = mco.Leitor(b).campo("CAMPO A")["temperatura"]
    assert r["valor"] == pytest.approx(30) and r["nota"] is None
    poco(b, "1-M-1-RJS", campo="MAR", mar=True, lamina=1500)
    item(b, "1-M-1-RJS", "temperatura", 3500, valor=64, unidade="°C")                         # 4 °C no fundo do mar: 60 °C em 2 km
    r = mco.Leitor(b).campo("MAR")
    assert r["lamina_m"] == 1500 and r["temperatura"]["valor"] == pytest.approx(30) and "máximas" in r["temperatura"]["nota"]
    pt = mco.em_profundidade(b, ["1-M-1-RJS"], 2500)
    assert pt["temperatura"]["valor"] == pytest.approx(34) and pt["pressao"] is None
    assert mco.fundo_do_mar(25, 500) == pytest.approx(14.5) and mco.fundo_do_mar(25, None) == 25


def test_topo_da_formacao_que_mais_produz(b):
    poco(b, "1-A-1-RN")
    with b.conexao() as c:
        c.execute("INSERT INTO fatos (id, poco_id, tipo, nome, prof_topo, criado_em, origem) VALUES ('f1', '1-A-1-RN', 'topo_formacao', "
                  "'Formação Açu', 640, '', 'local')")
        c.execute("INSERT INTO producao_zona (campo, zona, poco_anp, periodo, oleo_m3) VALUES ('CAMPO A', 'AÇU0250 FSP-2', 'x', '2020-01', 10)")
        c.execute("INSERT INTO producao_zona (campo, zona, poco_anp, periodo, oleo_m3) VALUES ('CAMPO A', 'PENDENCIA100', 'x', '2020-01', 5)")
    r = mco.Leitor(b).campo("CAMPO A")["profundidade"]
    assert r["valor"] == 640 and r["como"] == "topo" and r["origem"] == "aproximado" and "AÇU0250" in r["fonte"]


def test_pressoes_do_agp(b):
    dados = {"formato": "antigo", "testes": [{"topo": 990, "base": 1010, "pressao_estatica": 102.0, "pressao_unidade": "kgf/cm2"},
                                             {"topo": 990, "base": 1010, "pressao_estatica": None, "pressao_unidade": ""}],
             "pressoes_cabo": [{"prof": 1000.0, "estatica": 1500.0, "unidade": "", "qualidade": "ESTABILIZADA"},       # sem unidade
                               {"prof": 1000.0, "estatica": 900.0, "unidade": "psi", "qualidade": "LONGE DA ESTABILIZACAO"},
                               {"prof": 1000.0, "estatica": 1470.0, "unidade": "psi", "qualidade": "ESTABILIZADA"}]}
    novo = {"formato": "novo", "testes": [{"topo": 990, "base": 1010, "pressao_estatica": 60.0, "pressao_unidade": "kgf/cm2"}]}
    with b.conexao() as c:
        for pid, d in (("1-A-1-RN", dados), ("3-A-2-RN", novo)):
            c.execute("INSERT INTO agp (bacia, caminho, poco_id, confere, tamanho, dados, lido_em) VALUES ('B', ?, ?, 1, 1, ?, '')",
                      (f"{pid}.agp", pid, json.dumps(d)))
    leitor = mco.Leitor(b)
    ps = leitor.poco("1-A-1-RN")["pressoes"]
    assert [round(x["bar"], 1) for x in ps] == [100.0, 101.4] and all("AGP" in x["texto"] for x in ps)
    assert leitor.poco("3-A-2-RN")["pressoes"] == []            # a do registrador não é a pressão estática do reservatório


def test_profundidade_errada_no_cadastro_nao_entra():
    f = mco.fim_do_poco
    assert f({"prof_vertical": 528084.0, "prof_sondador": 5617.0, "mesa_rotativa": 25}) == 5617.0
    assert f({"prof_vertical": 31880.0, "prof_sondador": 0.0, "mesa_rotativa": 25}) is None
    assert f({"prof_vertical": -2318.7, "prof_sondador": 8613.0, "mesa_rotativa": 30.0}) == pytest.approx(2348.7)      # cota do fundo
    assert f({"prof_vertical": 1950.0, "prof_sondador": 2000.0}) == 1950.0
    assert f({"prof_vertical": None, "prof_sondador": None}) is None
