"""Produção da ANP por campo e camadas geográficas (IBGE, EPE, ANP) — servidores falsos,
arquivos sintéticos nos formatos reais (nenhum arquivo original da ANP/IBGE/EPE no git)."""
import json
import os

import numpy as np
import pytest

from motor import camadas as mca
from motor import producao as mpr
from motor.banco import Banco
from externos_util import (CAMPOS, PT_ANTIGO, PT_NOVO, URL_PT_NOVO, VERTICES, ZONA, SessaoFalsa, _dbf, _shp,
                           pdf_pd, shapefile_campos, zipar)


# ------------------------------------------------------------------ leitores
def test_numeros_e_chaves():
    assert mpr.numero("2.619,83") == 2619.83 and mpr.numero(",0035") == 0.0035 and mpr.numero("7") == 7
    assert mpr.numero("") is None and mpr.numero("abc") is None and mpr.numero("0,000") == 0
    assert mpr.chave_campo("Guamaré") == mpr.chave_campo("GUAMARÉ") == "GUAMARE"
    assert mpr.chave_campo("Canto do Amaro") == "CANTO DO AMARO"


def test_producao_por_poco_nos_dois_cabecalhos():
    novo = mpr.ler_producao_poco(PT_NOVO.encode("utf-8"), "campo teste")
    assert len(novo) == 4 and {r["periodo"] for r in novo} == {"2026-05", "2026-06"}
    r = next(x for x in novo if x["poco"] == "1-AA-1-RN" and x["periodo"] == "2026-05")
    assert r["oleo_m3"] == 186.18 and r["gas_assoc_mil_m3"] == 0.23 and r["agua_m3"] == 2619.83
    assert r["inj_agua_rec_m3"] is None and r["instalacao"] == "Estação Coletora A"
    inj = next(x for x in novo if x["poco"] == "8-AA-9-RN")
    assert inj["oleo_m3"] is None and inj["inj_agua_rec_m3"] == 1500 and inj["inj_agua_desc_m3"] == 8.9
    antigo = mpr.ler_producao_poco(PT_ANTIGO.encode("utf-8"))
    assert len(antigo) == 2 and antigo[0]["oleo_m3"] == 858.1 and antigo[0]["periodo"] == "1983-01"
    # cp1252 sem BOM (como alguns arquivos da ANP)
    cp = mpr.ler_producao_poco(PT_NOVO.replace("﻿", "").encode("cp1252"), "CAMPO TESTE")
    assert len(cp) == 4 and cp[0]["instalacao"] == "Estação Coletora A"
    with pytest.raises(mpr.ErroProducao):
        mpr.ler_producao_poco(b"a,b,c\n1,2,3\n")


def test_producao_por_zona_vira_volume_do_mes():
    z = mpr.ler_producao_zona(ZONA.encode("utf-8"), "Campo Teste")
    assert len(z) == 2 and z[0]["zona"] == "AÇU0250 FSP-2" and z[0]["dias"] == 31
    assert z[0]["oleo_m3"] == pytest.approx(62.0) and z[0]["agua_m3"] == pytest.approx(310.0)


def test_ficha_e_poligono_do_campo():
    f = {c["chave"]: c for c in mpr.ler_campos(CAMPOS.encode("utf-8"))}
    assert f["CAMPO TESTE"]["inicio_producao"] == "31/01/1983" and f["CAMPO MAR"]["ambiente"] == "Mar"
    v = mpr.ler_vertices(VERTICES.encode("utf-8"), "Campo Teste")
    assert v == [[-5.0, -37.0], [-5.0, -36.95], [-5.05, -36.95]]                # na ordem dos vértices


def test_sumario_do_pd():
    d = mpr.ler_pd(pdf_pd())
    assert d["titulo"] == "Campo Teste" and d["ano"] == 2023 and d["resolucao"] == "0030/2023"
    assert d["area_km2"] == 70.17 and d["inicio_producao"] == "01/1983" and d["bacia"] == "Potiguar"
    assert d["pocos"] == {"data": "12/2022", "perfurados": 148, "produtores": 77, "injetores": 5}
    assert d["in_place"] == {"data": "31/12/2021", "oleo_milhoes_m3": 13.8, "gas_total_milhoes_m3": 596.38}
    assert d["acumulada"]["oleo_milhoes_m3"] == 1.4 and d["acumulada"]["gas_total_milhoes_m3"] == 251.72
    assert d["fonte"] == "BAR/2021" and "Formação Açu" in d["reservatorios"]


def test_lista_de_arquivos_e_periodos():
    from externos_util import pagina_producao
    a = mpr.arquivos_producao(pagina_producao())
    tipos = sorted((x["tipo"], x["ambiente"], x["ano_ini"], x["ano_fim"]) for x in a)
    assert ("poco", "terra", 1983, 1983) in tipos and ("poco", "terra", 2015, 2015) in tipos
    assert ("poco", "mar", 2026, 2026) in tipos and sum(1 for t in tipos if t[0] == "zona") == 2
    assert [x["ano_ini"] for x in mpr.escolher(a, "poco", "terra", 2010, 2026)] == [2015, 2026]
    assert mpr._anos("x/pt/2024/producao-por-poco-terra-trim-3.csv") == (2024, 2024)
    assert mpr._anos("x/pt/2019/producaoterra20191trim.csv") == (2019, 2019)
    assert mpr._anos("x/pt/1982-1941/producao-terra-1981-1982.csv") == (1981, 1982)
    assert mpr.url_pd('<a href="/anp/pd/guamare_sudeste.pdf">x</a>', "Guamaré Sudeste").endswith("guamare_sudeste.pdf")


# ------------------------------------------------------------------ baixar e guardar
def test_baixar_producao_guarda_no_banco_e_reaproveita(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    s = SessaoFalsa()
    msgs = []
    f = mpr.baixar(b, str(tmp_path), "Campo Teste", progresso=msgs.append, sessao=s)
    assert f["ambiente"] == "terra" and f["ano_ini"] == 1983 and f["pd"] is True
    assert f["linhas_poco"] == 1 + 1 + 4 and f["linhas_zona"] == 4 and f["arquivos"] == 5 and not f["avisos"]
    r = mpr.resumo(b, "CAMPO TESTE")
    assert r["poco"]["de"] == "1983-01" and r["poco"]["ate"] == "2026-06" and r["poco"]["pocos"] == 3
    assert r["poco"]["oleo_m3"] == pytest.approx(858.1 + 100.5 + 186.18 + 36.08 + 180)
    assert r["ultimo_mes"]["periodo"] == "2026-06" and r["ultimo_mes"]["produtores"] == 1
    assert r["ultimo_mes"]["injetores"] == 1
    assert r["zona"]["zonas"] == 2 and r["zona"]["de"] == "2026-04"
    assert r["ficha"]["pd"]["in_place"]["oleo_milhoes_m3"] == 13.8 and len(r["ficha"]["poligono"]) == 3
    assert [a["ano"] for a in r["anos"]] == ["1983", "2015", "2026"]
    with b.conexao() as c:
        assert c.execute("SELECT poco_id FROM producao_poco WHERE poco_anp = '1-AA-1-RN' LIMIT 1").fetchone()[0] == "1-AA-1-RN"
    # cópia local: baixar de novo não pede os CSVs da ANP outra vez, nem duplica linhas
    n_antes = len([p for p in s.pedidos if p.endswith(".csv") and "/pt/" in p])
    f2 = mpr.baixar(b, str(tmp_path), "Campo Teste", sessao=s)
    assert f2["mb_baixados"] < 0.01
    assert len([p for p in s.pedidos if p.endswith(".csv") and "/pt/" in p]) == n_antes
    assert mpr.resumo(b, "Campo Teste")["poco"]["linhas"] == 6
    assert os.path.exists(tmp_path / mpr.PASTA_CACHE)
    cols, linhas = mpr.linhas_csv(b, "Campo Teste")
    assert len(linhas) == 6 and cols[0] == "poco_anp"


def test_baixar_periodo_mar_e_erros(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    f = mpr.baixar(b, str(tmp_path), "Campo Teste", ano_ini=2020, zona=False, pd=False, sessao=SessaoFalsa())
    assert f["ano_ini"] == 2020 and f["arquivos"] == 1 and f["linhas_zona"] == 0
    m = mpr.baixar(b, str(tmp_path), "Campo Mar", zona=False, sessao=SessaoFalsa())
    assert m["ambiente"] == "mar" and m["linhas_poco"] == 3
    assert any("Plano de Desenvolvimento" in a for a in m["avisos"])
    with pytest.raises(mpr.ErroProducao):
        mpr.baixar(b, str(tmp_path), "Campo Inexistente", sessao=SessaoFalsa())
    # cancelar no meio
    with pytest.raises(mpr.Cancelado):
        mpr.baixar(b, str(tmp_path / "outro"), "Campo Teste", sessao=SessaoFalsa(), cancelar=lambda: True)


def test_arquivo_que_falha_vira_aviso(tmp_path):
    s = SessaoFalsa()
    del s.arquivos[URL_PT_NOVO]
    f = mpr.baixar(Banco(str(tmp_path / "p.sqlite")), str(tmp_path), "Campo Teste", sessao=s)
    assert any("404" in a for a in f["avisos"]) and f["linhas_poco"] == 2
    assert f["faltaram"] == [URL_PT_NOVO.rsplit("/", 1)[-1]]


def test_formatos_diferentes_da_anp():
    """Linha inteira entre aspas (terra 2018, mar 2019 a 2021) e mês por extenso (terra, 4º trimestre de 2025)."""
    from externos_util import CAB
    normal = "2019,02/2019,Alagoas,Alagoas,PARU,4-ALS-39-AL,Mar,Estação,0,1,0,2,3,,,,,,,,\n"
    aspas = '"2019,01/2019,Alagoas,Alagoas,PARU,4-ALS-39-AL,Mar,Estação,0,""624,251"",0,""5557,15"",""334,501"",,,,,,,,"\n'
    a, b = mpr.ler_producao_poco((CAB + "\n" + aspas + normal).encode(), "Paru")
    assert a["periodo"] == "2019-01" and a["poco"] == "4-ALS-39-AL" and a["instalacao"] == "Estação"
    assert (a["oleo_m3"], a["condensado_m3"], a["gas_nassoc_mil_m3"], a["agua_m3"]) == (0, 624.251, 5557.15, 334.501)
    assert b["periodo"] == "2019-02"
    [c] = mpr.ler_producao_poco((CAB + "\n" + normal.replace("02/2019", "nov/2025")).encode(), "Paru")
    assert c["periodo"] == "2025-11"
    # formato desconhecido: avisa, em vez de perder as linhas calado (mesmo que as do campo estejam boas)
    with pytest.raises(mpr.ErroProducao, match="1 de 2 linhas"):
        mpr.ler_producao_poco((CAB + "\n" + normal + normal.replace("02/2019", "2019T1")).encode(), "Paru")


def test_zona_de_anos_passados_vem_em_zip(tmp_path):
    from externos_util import URL_ZONA
    s = SessaoFalsa()
    url = URL_ZONA.rsplit("/", 1)[0] + "/2025.zip"
    pagina = s.arquivos[mpr.PAGINA_PRODUCAO].decode().replace("</body>", f'<a href="{url}">2025</a></body>')
    s.arquivos[mpr.PAGINA_PRODUCAO] = pagina.encode()
    s.arquivos[url] = zipar({"zona_01.csv": ZONA.replace("05/2026", "01/2025").encode(),
                             "zona_02.csv": ZONA.replace("05/2026", "02/2025").encode()}, "2025/")
    b = Banco(str(tmp_path / "p.sqlite"))
    f = mpr.baixar(b, str(tmp_path), "Campo Teste", sessao=s)
    assert not f["avisos"] and f["linhas_zona"] == 4 + 4
    assert mpr.resumo(b, "Campo Teste")["zona"]["de"] == "2025-01"
    # ZIP estragado vira aviso, e o campo fica marcado como incompleto
    s.arquivos[url] = b"PK\x03\x04estragado"
    f = mpr.baixar(Banco(str(tmp_path / "q.sqlite")), str(tmp_path / "outro"), "Campo Teste", sessao=s)
    assert f["faltaram"] == ["2025.zip"] and f["linhas_zona"] == 4


class _Servidor:
    """Um arquivo da ANP que pode mudar mantendo o nome. `modo`: o que o servidor informa na resposta."""

    def __init__(self, modo="etag"):
        self.modo, self.versao, self.dados, self.corpos, self.pedidos, self.fora = modo, 1, b"versao 1", 0, 0, False

    def get(self, url, timeout=None, headers=None, stream=False):
        import requests
        from externos_util import Resposta
        self.pedidos += 1
        if self.fora:
            raise requests.exceptions.ConnectionError("fora do ar")
        etag = f'"{self.versao}"'
        if self.modo == "etag" and headers.get("If-None-Match") == etag:
            return Resposta(304)
        cab = {"etag": {"ETag": etag}, "tamanho": {"Content-Length": str(len(self.dados))}, "nada": {}}[self.modo]
        r, dono = Resposta(200, self.dados, cab), self
        ler = r.iter_content

        def iter_content(n):
            dono.corpos += 1
            return ler(n)
        r.iter_content = iter_content
        return r


def _envelhecer(pasta, dias):
    import json
    import time
    for f in pasta.rglob("*.gz.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        d["conferido"] = time.time() - dias * 86400
        f.write_text(json.dumps(d), encoding="utf-8")


@pytest.mark.parametrize("modo", ["etag", "tamanho", "nada"])
def test_arquivo_corrigido_pela_anp_com_o_mesmo_nome(tmp_path, modo):
    from datetime import date
    url = f"https://www.gov.br/anp/x/arquivos/producao_por_poco_terra_{date.today().year}_1_trim.csv"
    s = _Servidor(modo)
    bx = mpr.Baixador(str(tmp_path / "a"), sessao=s, pasta_comum=str(tmp_path / "comum"))
    assert bx.bytes(url) == b"versao 1" and bx.bytes(url) == b"versao 1"
    assert s.pedidos == 1                                  # no mesmo dia, nem pergunta
    _envelhecer(tmp_path, 2)
    assert bx.bytes(url) == b"versao 1" and s.pedidos == 2
    assert s.corpos == (2 if modo == "nada" else 1)        # não mudou: só baixa de novo se não der para saber
    s.versao, s.dados = 2, b"versao 2, corrigida"
    _envelhecer(tmp_path, 2)
    assert bx.bytes(url) == b"versao 2, corrigida"
    # sem a ANP, a cópia continua valendo
    s.fora = True
    _envelhecer(tmp_path, 2)
    assert bx.bytes(url) == b"versao 2, corrigida"


def test_arquivo_da_anp_serve_a_todos_os_projetos(tmp_path):
    url = "https://www.gov.br/anp/x/arquivos/producao-terra-2015-2sem.csv"
    s = _Servidor()
    mpr.Baixador(str(tmp_path / "a"), sessao=s).bytes(url)               # cópia de antes, na pasta do projeto
    comum = str(tmp_path / "comum")
    assert mpr.Baixador(str(tmp_path / "a"), sessao=s, pasta_comum=comum).bytes(url) == b"versao 1"
    assert mpr.Baixador(str(tmp_path / "b"), sessao=s, pasta_comum=comum).bytes(url) == b"versao 1"
    assert s.pedidos == 1 and not list((tmp_path / "a").rglob("*.gz"))


# ------------------------------------------------------------------ camadas
def test_shapefile_poligono_com_buraco_e_dbf():
    a = shapefile_campos()
    g = mca.shapefile_geojson(a["CAMPOS.shp"], a["CAMPOS.dbf"])
    assert len(g["features"]) == 1
    f = g["features"][0]
    assert f["geometry"]["type"] == "Polygon" and len(f["geometry"]["coordinates"]) == 2      # externo + buraco
    assert f["properties"] == {"NOM_CAMPO": "CAMPO TESTE", "AREA": 70}
    assert mca.caixa(g) == [-37.0, -5.05, -36.95, -5.0]
    pts = mca.shapefile_geojson(_shp(1, [(-36.5, -5.5)]), _dbf([("nome", "C", 20)], [{"nome": "Usina Açu"}]))
    assert pts["features"][0]["geometry"] == {"type": "Point", "coordinates": [-36.5, -5.5]}
    assert pts["features"][0]["properties"]["nome"] == "Usina Açu"                          # cp1252 pelo LDID


def test_zip_remoto_le_so_os_pedacos():
    s = SessaoFalsa()
    z = mca.ZipRemoto(s.zip_ibge_url, s)
    nome = z.procurar("/dut_trecho_duto_l.dbf")
    assert nome == "bc250/dut_trecho_duto_l.dbf"
    dbf = z.ler(nome)
    assert mca.ler_dbf(dbf)[0]["nome"] == "Gasoduto Nordestão"
    assert all("[bytes=" in p or p.startswith("HEAD") for p in s.pedidos if s.zip_ibge_url in p)


def test_epe_em_paginas():
    s = SessaoFalsa()
    g = mca.epe_feicoes(55, s)
    assert len(g["features"]) == 1500 and sum(1 for p in s.pedidos if "/55/query" in p) == 2
    assert "OBJECTID" not in g["features"][0]["properties"] and g["features"][0]["properties"]["Diam_Pol_x"] == "14"


def test_baixar_camadas_guarda_geojson_shapefile_e_indice(tmp_path):
    s = SessaoFalsa()
    r = mca.baixar(str(tmp_path), ["epe_gasodutos_transporte", "anp_campos_producao", "ibge_dutos",
                                   "anp_blocos_exploratorios", "ibge_rodovias"], sessao=s)
    feitos = {f["id"]: f for f in r["feitos"]}
    assert set(feitos) == {"epe_gasodutos_transporte", "anp_campos_producao", "ibge_dutos"}
    assert {e["id"] for e in r["erros"]} == {"anp_blocos_exploratorios", "ibge_rodovias"}
    assert feitos["ibge_dutos"]["feicoes"] == 2 and feitos["epe_gasodutos_transporte"]["feicoes"] == 1500
    g = json.load(open(tmp_path / "sig" / "ibge" / "ibge_dutos.geojson", encoding="utf-8"))
    assert g["features"][1]["geometry"]["type"] == "MultiLineString"
    assert g["features"][0]["properties"]["nome"] == "Gasoduto Nordestão"
    assert (tmp_path / "sig" / "ibge" / "ibge_dutos" / "dut_trecho_duto_l.shp").exists()
    assert (tmp_path / "sig" / "anp" / "anp_campos_producao" / "CAMPOS.prj").exists()
    idx = mca.indice(str(tmp_path))
    assert set(idx["camadas"]) == set(feitos) and idx["camadas"]["ibge_dutos"]["caixa"]
    cat = {c["id"]: c for c in mca.catalogo_com_estado(str(tmp_path))}
    assert cat["ibge_dutos"]["baixada"]["feicoes"] == 2 and cat["ibge_estados"]["baixada"] is None
    with pytest.raises(mca.ErroCamadas):
        mca.baixar(str(tmp_path), ["nao_existe"], sessao=s)


def test_zip_sem_range_da_erro_claro():
    class SemRange(SessaoFalsa):
        def _get(self, url, params=None, headers=None):
            r = super()._get(url, params, None)
            return r
    s = SemRange()
    with pytest.raises(mca.ErroCamadas, match="pedaço"):
        mca.ZipRemoto(s.zip_ibge_url, s)
    assert zipar({"a": b"1"})[:2] == b"PK"


def test_hidrogenio_verde_edicao_mais_recente_sem_paginacao(tmp_path):
    s = SessaoFalsa()
    assert mca.servico_epe("SEE/H2_PROJETOS_*", s).endswith("SEE/H2_PROJETOS_202410/MapServer/")
    g = mca.epe_feicoes(0, s, servico=mca.servico_epe("SEE/H2_PROJETOS_*", s))
    assert len(g["features"]) == 2 and g["sem_coordenadas"] == 1                 # a AES veio sem coordenadas
    p = g["features"][0]["properties"]
    assert p == {"Id": 2, "Nome": "Fortescue", "Capacidade": 305505, "Finalidade": "H2V", "Estagio": "Pré-contrato",
                 "Local": "Porto de Pecém-CE", "valor": 6000}
    r = mca.baixar(str(tmp_path), ["epe_h2_projetos"], sessao=s)
    reg = r["feitos"][0]
    assert reg["feicoes"] == 2 and reg["sem_coordenadas"] == 1 and "H2_PROJETOS_202410" in reg["origem"]
    salvo = json.load(open(tmp_path / "sig" / "epe" / "epe_h2_projetos.geojson", encoding="utf-8"))
    assert "sem_coordenadas" not in salvo and len(salvo["features"]) == 2
    assert mca.POR_ID["epe_h2_projetos"]["padrao"] is True


# ------------------------------------------------------------------ campo × infraestrutura
def _sig_falso(pasta, camadas_geo):
    """Grava camadas em sig/ como o baixar faria (índice + GeoJSON)."""
    for ident, feats in camadas_geo.items():
        item = mca.POR_ID[ident]
        mca._guardar(str(pasta), item, {"type": "FeatureCollection", "features": feats}, "teste")


def _f(geo, **props):
    return {"type": "Feature", "geometry": geo, "properties": props}


def test_distancias_do_campo_a_infraestrutura(tmp_path):
    from motor import viabilidade as mvi
    poli = mvi._fechar([[0.0, 0.0], [0.0, 0.05], [-0.05, 0.05], [-0.05, 0.0]])
    _sig_falso(tmp_path, {
        # a 0,1° ao sul da borda sul (-0,05): 11,1 km
        "epe_gasodutos_transporte": [_f({"type": "LineString", "coordinates": [[-1, -0.15], [1, -0.15]]},
                                        Nome_Dut_1="Nordestão", Diam_Pol_x="12"),
                                     _f({"type": "LineString", "coordinates": [[-1, -3], [1, -3]]}, Nome_Dut_1="Longe")],
        # atravessa o campo
        "epe_dutos_escoamento": [_f({"type": "MultiLineString", "coordinates": [[[0.02, 1], [0.02, -1]]]}, DUTO_ID="D1")],
        # ponto dentro e ponto fora (0,2° a leste da borda leste em lat -0,025: 22,2 km)
        "epe_upgn": [_f({"type": "Point", "coordinates": [0.25, -0.025]}, Nome="UPGN X")],
        "epe_h2_projetos": [_f({"type": "Point", "coordinates": [0.01, -0.01]}, Nome="Piloto", Capacidade=10)],
    })
    d = {x["id"]: x for x in mvi.distancias(str(tmp_path), poli)}
    assert d["epe_gasodutos_transporte"]["distancia_km"] == pytest.approx(11.12, abs=0.05)
    assert d["epe_gasodutos_transporte"]["feicao"] == {"Nome_Dut_1": "Nordestão", "Diam_Pol_x": "12"}
    assert d["epe_dutos_escoamento"]["toca_o_campo"] and d["epe_dutos_escoamento"]["distancia_km"] == 0
    assert d["epe_upgn"]["distancia_km"] == pytest.approx(22.24, abs=0.05)
    assert d["epe_upgn"]["ponto_campo"][1] == pytest.approx(0.05, abs=1e-6)
    assert d["epe_h2_projetos"]["toca_o_campo"]
    assert d["ibge_portos"]["baixada"] is False
    rel = {"distancias": list(d.values())}
    assert len(mvi.linhas_csv(rel)) == 4


def test_poligono_do_campo_e_deplecao(tmp_path):
    from motor import viabilidade as mvi
    b = Banco(str(tmp_path / "p.sqlite"))
    with pytest.raises(mvi.ErroViabilidade):
        mvi.poligono_campo(b, str(tmp_path), "Campo Teste")
    # 1) contorno dos poços do cadastro
    with b.conexao() as c:
        for k, (la, lo) in enumerate([(-5.0, -37.0), (-5.0, -36.9), (-5.1, -36.95), (-5.05, -36.95)]):
            c.execute("INSERT INTO pocos (id, lat, lon, campo) VALUES (?, ?, ?, 'CAMPO TESTE')", (f"P{k}", la, lo))
    p, fonte = mvi.poligono_campo(b, str(tmp_path), "campo teste")
    assert "poços" in fonte and len(p) == 4 and p[0] == p[-1]
    # 2) a camada Campos de produção da ANP vence o contorno
    _sig_falso(tmp_path, {"anp_campos_producao": [_f({"type": "Polygon", "coordinates": [[[-37, -5], [-36.8, -5], [-36.8, -5.2], [-37, -5]]]},
                                                     NOM_CAMPO="CAMPO TESTE")]})
    assert "Campos de produção" in mvi.poligono_campo(b, str(tmp_path), "Campo Teste")[1]
    # 3) com a produção baixada: vértices da ANP e depleção do PD, atualizada pela produção mensal
    mpr.baixar(b, str(tmp_path), "Campo Teste", sessao=SessaoFalsa())
    rel = mvi.relatorio(b, str(tmp_path), "Campo Teste")
    assert rel["fonte_poligono"].startswith("ANP — vértices") and len(rel["poligono"]) == 4
    dep = rel["deplecao"]
    assert dep["data_pd"] == "31/12/2021" and dep["fonte"] == "BAR/2021"
    assert dep["oleo"]["fracao_pd"] == pytest.approx(1.40 / 13.80, abs=1e-4)
    assert dep["gas"]["fracao_pd"] == pytest.approx(251.72 / 596.38, abs=1e-4)
    # a série mensal baixada não começa em 01/2022 (só 2026): nada de somar um buraco
    assert "fracao_atual_estimada" not in dep["oleo"]
    with b.conexao() as c:
        c.execute("INSERT INTO producao_poco (campo, poco_anp, periodo, instalacao, oleo_m3, gas_assoc_mil_m3) "
                  "VALUES ('CAMPO TESTE', '1-AA-1-RN', '2022-01', '', 10000, 500)")
    dep = mvi.deplecao(b, "Campo Teste")
    extra = (10000 + 186.18 + 36.08 + 180) / 1e6
    assert dep["oleo"]["produzido_depois_milhoes_m3"] == pytest.approx(extra, abs=1e-4)
    assert dep["oleo"]["fracao_atual_estimada"] == pytest.approx((1.40 + extra) / 13.80, abs=1e-4)
    assert dep["oleo"]["ate"] == "2026-06"


def test_plano_azimutal_bate_com_a_geodesica():
    from motor import viabilidade as mvi
    pl = mvi.Plano(-5.17, -36.45)
    for la, lo in [(-3.55, -38.82), (-8.4, -34.97), (-5.2, -36.4)]:
        x, y = pl.xy(la, lo)
        assert float(np.hypot(x, y)) == pytest.approx(mvi.haversine_km(-5.17, -36.45, la, lo), rel=1e-9)
        a, b2 = pl.latlon(x, y)
        assert float(a) == pytest.approx(la, abs=1e-9) and float(b2) == pytest.approx(lo, abs=1e-9)


def test_areas_em_lote_contra_o_gasoduto(tmp_path):
    from motor import viabilidade as mvi
    q = lambda lo, la, d: {"type": "Polygon", "coordinates": [[[lo, la], [lo + d, la], [lo + d, la + d], [lo, la + d], [lo, la]]]}  # noqa: E731
    _sig_falso(tmp_path, {
        "anp_blocos_exploratorios": [
            _f(q(-1.0, 0.1, 0.2), NOM_BLOCO="ATRAVESSA", NOM_BACIA="Teste"),        # o duto em lat 0,2 cruza
            _f(q(-1.0, 0.3, 0.1), NOM_BLOCO="LONGE", NOM_BACIA="Teste"),            # borda sul a 0,1° do duto
            _f({"type": "MultiPolygon", "coordinates": [q(4.0, -1.0, 2.0)["coordinates"]]},
               NOM_BLOCO="CONTEM", OPERADOR_C="X"),                                # o trecho curto fica dentro
            _f(None, NOM_BLOCO="SEM GEOMETRIA")],
        "epe_gasodutos_transporte": [
            _f({"type": "LineString", "coordinates": [[-2, 0.2], [2, 0.2]]}, Nome_Dut_1="Tronco"),
            _f({"type": "LineString", "coordinates": [[4.5, -0.5], [5.0, -0.4]]}, Nome_Dut_1="Ramal")]})
    r = mvi.distancias_areas(str(tmp_path), "anp_blocos_exploratorios", "epe_gasodutos_transporte")
    d = {l["nome"]: l for l in r["linhas"]}
    assert set(d) == {"ATRAVESSA", "LONGE", "CONTEM"}
    assert d["ATRAVESSA"]["toca"] and d["ATRAVESSA"]["distancia_km"] == 0
    assert d["LONGE"]["distancia_km"] == pytest.approx(11.12, abs=0.05) and not d["LONGE"]["toca"]
    assert d["LONGE"]["feicao"] == {"Nome_Dut_1": "Tronco"}
    assert d["CONTEM"]["toca"] and d["CONTEM"]["feicao"]["Nome_Dut_1"] == "Ramal"
    assert d["CONTEM"]["atributos"] == {"OPERADOR_C": "X"}
    with pytest.raises(mvi.ErroViabilidade):
        mvi.distancias_areas(str(tmp_path), "anp_campos_producao", "epe_gasodutos_transporte")


def test_distancia_area_bate_com_forca_bruta():
    """Polígono irregular contra uma linha sinuosa: o mínimo bate com amostragem densa."""
    from motor import viabilidade as mvi
    rng = np.random.default_rng(7)
    ang = np.sort(rng.uniform(0, 2 * np.pi, 25))
    rad = rng.uniform(0.2, 0.5, 25)
    anel = np.c_[-37 + rad * np.cos(ang), -5 + rad * np.sin(ang)]
    anel = np.vstack([anel, anel[:1]])
    xs = np.linspace(-36.0, -35.0, 40)
    linha = np.c_[xs, -4.6 + 0.3 * np.sin(xs * 7)]
    alvo = mvi._indice_alvo({"features": [_f({"type": "LineString", "coordinates": linha.tolist()})]})
    km, pa, pf, fi, toca = mvi.distancia_area([anel], alvo)
    # força bruta: bordas e linha amostradas a cada ~100 m
    def densa(P):
        out = []
        for a, b in zip(P[:-1], P[1:]):
            n = max(2, int(np.hypot(*(b - a)) / 0.001))
            out.append(np.linspace(a, b, n))
        return np.vstack(out)
    A, B = densa(anel), densa(linha)
    bruto = min(mvi.haversine_km(a[1], a[0], b[1], b[0]) for a in A[::3] for b in B[::3])
    assert not toca and km == pytest.approx(bruto, abs=0.5) and km <= bruto + 1e-6


def test_producao_de_um_poco_para_a_ficha(tmp_path):
    b = Banco(str(tmp_path / "p.sqlite"))
    assert mpr.do_poco(b, "1-AA-1-RN", None)["situacao"] == "sem_campo"
    assert mpr.do_poco(b, "1-AA-1-RN", "CAMPO TESTE")["situacao"] == "campo_nao_baixado"
    mpr.baixar(b, str(tmp_path), "Campo Teste", sessao=SessaoFalsa())
    d = mpr.do_poco(b, "1-AA-1-RN", "CAMPO TESTE")
    assert d["situacao"] == "ok" and d["meses"] and d["de"] <= d["ate"]
    assert d["acumulado"]["oleo_m3"] == pytest.approx(sum(m["oleo_m3"] or 0 for m in d["meses"]))
    assert d["ultimo_mes"]["periodo"] == d["ate"] and d["n_meses"] == len(d["meses"])
    assert mpr.do_poco(b, "9-NAO-9-RN", "CAMPO TESTE")["situacao"] == "campo_sem_poco"
