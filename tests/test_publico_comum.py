"""1.8: Cadastro, Produção e Camadas compartilhados entre os projetos pelo acervo comum (motor/publico_comum.py)."""
import json
import os
import time

from motor import camadas as mca
from motor import pocos as mpo
from motor import producao as mpr
from motor import publico_comum as mpc
from motor.banco import Banco
from test_pocos import csv_exemplo


def _projeto(tmp_path, nome):
    pasta = tmp_path / nome
    pasta.mkdir()
    return Banco(str(pasta / "projeto.sqlite")), str(pasta)


def test_cadastro_vai_e_volta(tmp_path):
    comum = str(tmp_path / "Acervo comum")
    a, _ = _projeto(tmp_path, "a")
    b, _ = _projeto(tmp_path, "b")
    with b.conexao() as c:          # poço do projeto, fora do cadastro: fica
        c.execute("INSERT INTO pocos (id, fonte) VALUES ('1-MEU-1-BA', 'catalogo')")
    assert mpc.usar_cadastro(b, comum) is None                       # comum vazio
    mpo.importar_cadastro(a, mpo.ler_cadastro(csv_exemplo()), "anp:teste")
    assert mpc.publicar_cadastro(a, comum) is True
    assert mpc.publicar_cadastro(a, comum) is False                  # já está lá
    r = mpc.usar_cadastro(b, comum)
    assert r["pocos"] == 4
    with b.leitura() as c:
        ids = {x[0] for x in c.execute("SELECT id FROM pocos")}
    assert {"1-AURI-12-RN", "7-GMR-13-RN", "1-MEU-1-BA"} <= ids
    assert mpo.resolver(b, "1AURI12RN") == "1-AURI-12-RN"             # apelido da ANP veio junto
    assert mpc.usar_cadastro(b, comum) is None                       # já tem o mesmo


def test_producao_por_campo(tmp_path):
    comum = str(tmp_path / "Acervo comum")
    a, _ = _projeto(tmp_path, "a")
    b, _ = _projeto(tmp_path, "b")
    mpr.guardar_poco(a, "Guamaré", [{"poco": "7-GMR-13-RN", "periodo": "2024-01", "instalacao": "",
                                      **{k: 1.0 for k in mpr.VOLUMES_POCO}}], "x.csv")
    mpr.guardar_campo(a, "Guamaré", nome="GUAMARÉ")
    assert mpc.publicar_producao(a, comum) == [mpr.chave_campo("Guamaré")]
    assert mpc.usar_producao(b, comum) == ["GUAMARÉ"]
    assert mpr.resumo(b, "Guamaré")["poco"]["pocos"] == 1
    assert mpc.usar_producao(b, comum) == []


def test_camadas_copiam_arquivo_e_indice(tmp_path):
    comum = str(tmp_path / "Acervo comum")
    _, pa = _projeto(tmp_path, "a")
    _, pb = _projeto(tmp_path, "b")
    item = {"id": "campos_prod", "nome": "Campos de produção", "fonte": "ANP", "tipo": "poligono"}
    geo = {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"n": 1},
                                                      "geometry": {"type": "Point", "coordinates": [-38, -10]}}]}
    mca._guardar(pa, item, geo, "teste", arquivos={"campos.shp": b"shp"})
    assert mpc.publicar_camadas(pa, comum) == ["Campos de produção"]
    assert mpc.usar_camadas(pb, comum) == ["Campos de produção"]
    assert "campos_prod" in mca.indice(pb)["camadas"]
    assert os.path.isfile(os.path.join(pb, "sig", "anp", "campos_prod.geojson"))
    assert os.path.isfile(os.path.join(pb, "sig", "anp", "campos_prod", "campos.shp"))
    assert mpc.usar_camadas(pb, comum) == []
    # caminho que sai da pasta sig não é copiado
    idx = mca.indice(pa)
    idx["camadas"]["mal"] = {**idx["camadas"]["campos_prod"], "id": "mal", "arquivo": "../fora.geojson",
                             "baixado_em": "2999-01-01"}
    with open(os.path.join(pa, "sig", "camadas.json"), "w", encoding="utf-8") as f:
        json.dump(idx, f)
    assert mpc.publicar_camadas(pa, comum) == []


def test_sincronizar_na_abertura(tmp_path):
    comum = str(tmp_path / "Acervo comum")
    a, pa = _projeto(tmp_path, "a")
    b, pb = _projeto(tmp_path, "b")
    mpo.importar_cadastro(a, mpo.ler_cadastro(csv_exemplo()), "anp:teste")
    assert mpc.sincronizar(a, pa, comum)["cadastro"] is None     # o projeto A só publica
    usado = mpc.sincronizar(b, pb, comum)
    assert usado["cadastro"]["pocos"] == 4 and usado["producao"] == [] and usado["camadas"] == []
    time.sleep(1.1)
    mpo.importar_cadastro(b, mpo.ler_cadastro(csv_exemplo())[:1], "anp:teste2")   # B importa de novo, mais novo
    mpc.sincronizar(b, pb, comum)
    assert mpc.sincronizar(a, pa, comum)["cadastro"]["pocos"] == 1


def test_situacao_das_bases(tmp_path):
    from datetime import datetime, timedelta
    a, pasta = _projeto(tmp_path, "a")
    s = mpc.situacao(a, pasta)
    assert s["cadastro"]["estado"] == "nunca" and s["producao"]["estado"] == "opcional" and s["atencao"]
    mpo.importar_cadastro(a, mpo.ler_cadastro(csv_exemplo()), "anp:teste")
    mpr.guardar_campo(a, "Guamaré", nome="GUAMARÉ")
    s = mpc.situacao(a, pasta)
    assert s["cadastro"]["estado"] == "ok" and s["producao"] == {**s["producao"], "n": 1, "estado": "ok"}
    assert not s["atencao"]
    depois = datetime.now().astimezone() + timedelta(days=mpc.DIAS_PARA_ATUALIZAR + 1)
    s = mpc.situacao(a, pasta, hoje=depois)
    assert s["cadastro"]["estado"] == "velha" and s["producao"]["estado"] == "velha" and s["atencao"]
