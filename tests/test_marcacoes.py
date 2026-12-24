"""2.0: marcações do usuário no mapa (pontos, linhas e áreas)."""
import json
import os

import pytest

from motor import camadas as mca
from motor import marcacoes as mmk

PONTO = {"type": "Point", "coordinates": [-36.1, -9.7]}
LINHA = {"type": "LineString", "coordinates": [[-36.1, -9.7], [-36.12, -9.72], [-36.13, -9.72]]}
AREA = {"type": "Polygon", "coordinates": [[[-36.2, -9.8], [-36.1, -9.8], [-36.1, -9.7], [-36.2, -9.7], [-36.2, -9.8]],
                                           [[-36.16, -9.76], [-36.14, -9.76], [-36.14, -9.74], [-36.16, -9.74], [-36.16, -9.76]]]}


def test_criar_mudar_apagar_e_reler(tmp_path):
    pasta = str(tmp_path)
    assert mmk.listar(pasta) == []
    m = mmk.salvar(pasta, {"nome": "  Base\n1 ", "cor": "#ABCDEF", "geometry": PONTO})
    assert m["nome"] == "Base 1" and m["cor"] == "#abcdef" and m["tipo"] == "Ponto de interesse" and not m["restrito"]
    m2 = mmk.salvar(pasta, {**m, "nome": "Base 2", "cor": "vermelho"})
    assert m2["id"] == m["id"] and m2["cor"] == mmk.COR_PADRAO["Point"] and m2["criada_em"] == m["criada_em"]
    assert [x["nome"] for x in mmk.listar(pasta)] == ["Base 2"]
    mmk.apagar(pasta, m["id"])
    assert mmk.listar(pasta) == []
    with pytest.raises(mmk.ErroMarcacoes):
        mmk.apagar(pasta, m["id"])
    assert mmk.salvar(pasta, m2)["id"] == m["id"]                            # o desfazer devolve a mesma


@pytest.mark.parametrize("geo", [
    None, {"type": "Circle", "coordinates": [0, 0]}, {"type": "Point", "coordinates": [500000, 8900000]},
    {"type": "Point", "coordinates": [float("nan"), 0]}, {"type": "LineString", "coordinates": [[1, 1], [1, 1]]},
    {"type": "Polygon", "coordinates": [[[0, 0], [1, 1], [0, 0]]]}, {"type": "Polygon", "coordinates": []}])
def test_desenho_invalido_e_recusado(tmp_path, geo):
    with pytest.raises(mmk.ErroMarcacoes):
        mmk.salvar(str(tmp_path), {"geometry": geo})
    assert mmk.listar(str(tmp_path)) == []


def test_arquivo_estragado_nao_e_regravado(tmp_path):
    arq = tmp_path / "sig" / "marcacoes.geojson"
    arq.parent.mkdir()
    arq.write_text("{quebrado", encoding="utf-8")
    with pytest.raises(mmk.ErroMarcacoes, match="não foi alterado"):
        mmk.salvar(str(tmp_path), {"geometry": PONTO})
    assert arq.read_text(encoding="utf-8") == "{quebrado"


def test_medidas_iguais_as_do_pyproj():
    pyproj = pytest.importorskip("pyproj")
    g = pyproj.Geod(ellps="GRS80")
    xs, ys = zip(*LINHA["coordinates"])
    assert mmk.medidas(LINHA)["km"] == pytest.approx(g.line_length(xs, ys) / 1000, abs=0.001)
    fora, buraco = (abs(g.polygon_area_perimeter(*zip(*a))[0]) / 1e6 for a in AREA["coordinates"])
    assert mmk.medidas(AREA)["km2"] == pytest.approx(fora - buraco, rel=1e-4)
    dois = {"type": "MultiLineString", "coordinates": [LINHA["coordinates"]] * 2}
    assert mmk.medir_feicao(dois)["km"] == pytest.approx(2 * mmk.medidas(LINHA)["km"], abs=0.002)
    assert mmk.medir_feicao(PONTO) == {}


def test_poco_mais_perto_e_pocos_dentro(api):
    from test_pocos import csv_exemplo
    api.escolher_pasta()
    assert api.marcacao_pocos(PONTO)["sem_cadastro"]
    api._importar_cadastro(csv_exemplo(), "anp:teste")
    with api._banco.leitura() as c:
        r = c.execute("SELECT id, lat, lon FROM pocos WHERE id = '7-GMR-13-RN'").fetchone()
    lat, lon = r["lat"], r["lon"]
    perto = api.marcacao_pocos({"type": "Point", "coordinates": [lon, lat + 0.01]})
    assert perto["perto"] == "7-GMR-13-RN" and perto["perto_km"] == pytest.approx(1.106, abs=0.002)

    def quadro(d):
        return [[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]
    assert "7-GMR-13-RN" in api.marcacao_pocos({"type": "Polygon", "coordinates": [quadro(0.01)]})["nomes"]
    com_buraco = {"type": "Polygon", "coordinates": [quadro(0.01), quadro(0.005)]}
    assert "7-GMR-13-RN" not in api.marcacao_pocos(com_buraco)["nomes"]


@pytest.fixture
def tres(tmp_path):
    for nome, geo in (("Poço & <alvo>", PONTO), ("Traçado", LINHA), ("Área ção", AREA)):
        mmk.salvar(str(tmp_path), {"nome": nome, "nota": "ç" * 200, "geometry": geo})
    mmk.salvar(str(tmp_path), {"nome": "Copiada", "restrito": True, "geometry": PONTO})
    return str(tmp_path)


def _tipos(g):
    return sorted(f["geometry"]["type"].replace("Multi", "") for f in g["features"])


@pytest.mark.parametrize("formato, ext", [("kml", "kml"), ("geojson", "geojson")])
def test_exportar_e_ler_de_volta(tres, formato, ext):
    saida = os.path.join(tres, "m." + ext)
    r = mmk.exportar(tres, saida, formato)
    assert r["n"] == 3 and r["restritas_fora"] == 1
    g, _ = mca.ler_arquivo_sig(saida)
    assert _tipos(g) == ["LineString", "Point", "Polygon"]
    assert {f["properties"]["nome"] for f in g["features"]} == {"Poço & <alvo>", "Traçado", "Área ção"}
    assert mmk.exportar(tres, saida, formato, True)["n"] == 4


def test_exportar_shapefile_um_por_forma(tres, tmp_path):
    import zipfile
    saida = os.path.join(tres, "m.zip")
    r = mmk.exportar(tres, saida, "shapefile")
    assert r["notas_cortadas"] == 3
    with zipfile.ZipFile(saida) as z:
        shps = [n for n in z.namelist() if n.endswith(".shp")]
        z.extractall(tmp_path / "x")
    assert len(shps) == 3
    vistos = {}
    for n in shps:
        base = n[:-4]
        assert all(os.path.exists(tmp_path / "x" / (base + e)) for e in (".shx", ".dbf", ".prj", ".cpg"))
        g, _, info = mca.ler_arquivo(str(tmp_path / "x" / n))
        assert not info["convertido"]
        f = g["features"][0]
        vistos[f["properties"]["NOME"]] = f
    assert set(vistos) == {"Poço & <alvo>", "Traçado", "Área ção"}
    volta = vistos["Área ção"]["geometry"]
    aneis = volta["coordinates"][0] if volta["type"] == "MultiPolygon" else volta["coordinates"]
    assert len(aneis) == 2 and mmk.area_km2(aneis) == pytest.approx(mmk.area_km2(AREA["coordinates"]))


def test_exportar_csv_para_o_excel(tres):
    mmk.salvar(tres, {"nome": "=SOMA(A1)", "geometry": PONTO})
    saida = os.path.join(tres, "m.csv")
    mmk.exportar(tres, saida, "csv")
    linhas = open(saida, encoding="utf-8-sig").read().splitlines()
    assert linhas[0].startswith("nome;tipo;forma;latitude") and len(linhas) == 5
    assert any(x.startswith("'=SOMA") for x in linhas) and ";-9,700000;-36,100000;" in linhas[1]


def test_ponte_das_marcacoes(api):
    assert not api.marcacoes_listar()["ok"]                                  # sem projeto aberto
    api.escolher_pasta()
    m = api.marcacao_salvar({"nome": "A", "geometry": LINHA})["marcacao"]
    assert m["km"] > 3 and api.marcacoes_listar()["marcacoes"][0]["id"] == m["id"]
    assert not api.marcacao_salvar({"id": "../x", "geometry": PONTO})["ok"]
    r = api.marcacoes_exportar("kml")
    assert r["ok"] and r["arquivo"].startswith("exportacoes/mapas/marcacoes")
    assert not api.marcacoes_exportar("exe")["ok"]
    assert api.marcacao_apagar(m["id"])["ok"] and not api.marcacoes_exportar("kml")["ok"]
    json.dumps(api.marcacoes_listar())
