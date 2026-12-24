"""2.0: camadas suas (KML/KMZ do Google Earth, shapefile, GeoJSON) e os nomes dos poços no mapa."""
import json
import os
import zipfile

import pytest

from motor import camadas as mca
from motor import preferencias as mpf
from motor import publico_comum as mpc

KML = """<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2">
<Document>
  <name>campo de teste</name>
  <Style id="duto"><LineStyle><color>ff1e64f0</color><width>3</width></LineStyle></Style>
  <Style id="poco_n"><IconStyle><color>ff00ff00</color></IconStyle></Style>
  <StyleMap id="poco"><Pair><key>normal</key><styleUrl>#poco_n</styleUrl></Pair>
    <Pair><key>highlight</key><styleUrl>#duto</styleUrl></Pair></StyleMap>
  <Folder><name>Poços</name>
    <Placemark><name>7-TST-1-AL</name><styleUrl>#poco</styleUrl>
      <Point><coordinates>-36.10,-9.70,0</coordinates></Point></Placemark>
    <Placemark><name>7-TST-2D-AL</name>
      <ExtendedData><Data name="situacao"><value>produzindo</value></Data></ExtendedData>
      <Point><coordinates>-36.11,-9.71</coordinates></Point></Placemark>
  </Folder>
  <Folder><name>Dutos</name>
    <Placemark><name>Linha 7-TST-1 → estação</name><styleUrl>#duto</styleUrl>
      <LineString><coordinates>-36.10,-9.70,0 -36.12,-9.72,0 -36.13,-9.72,0</coordinates></LineString></Placemark>
    <Placemark><name>Dois trechos</name>
      <MultiGeometry>
        <LineString><coordinates>-36.10,-9.70 -36.09,-9.69</coordinates></LineString>
        <LineString><coordinates>-36.09,-9.69 -36.08,-9.68</coordinates></LineString>
      </MultiGeometry></Placemark>
    <Placemark><name>Locação</name>
      <Polygon><outerBoundaryIs><LinearRing><coordinates>-36.1,-9.7 -36.1,-9.69 -36.09,-9.69 -36.1,-9.7</coordinates>
      </LinearRing></outerBoundaryIs></Polygon></Placemark>
  </Folder>
</Document>
</kml>
""".encode("utf-8")


def test_kml_vira_geojson_com_nome_pasta_dados_e_cor():
    g = mca.kml_geojson(KML)
    fs = g["features"]
    assert [f["geometry"]["type"] for f in fs] == ["Point", "Point", "LineString", "LineString", "LineString", "Polygon"]
    p1, p2, duto = fs[0]["properties"], fs[1]["properties"], fs[2]["properties"]
    assert p1["nome"] == "7-TST-1-AL" and p1["pasta"] == "Poços" and p1["_estilo"] == {"icone": "#00ff00"}
    assert fs[0]["geometry"]["coordinates"] == [-36.10, -9.70]
    assert p2["situacao"] == "produzindo" and "_estilo" not in p2
    assert duto["pasta"] == "Dutos" and duto["_estilo"] == {"linha": "#f0641e", "peso": 3.0}
    assert len(fs[2]["geometry"]["coordinates"]) == 3
    assert fs[3]["properties"]["nome"] == fs[4]["properties"]["nome"] == "Dois trechos"   # MultiGeometry
    assert mca._tipo_camada(g) == "misto"


def test_kml_recusa_doctype_e_xml_quebrado():
    with pytest.raises(mca.ErroCamadas, match="DOCTYPE"):
        mca.kml_geojson(b'<?xml version="1.0"?><!DOCTYPE kml [<!ENTITY x "y">]><kml>&x;</kml>')
    with pytest.raises(mca.ErroCamadas, match="XML"):
        mca.kml_geojson(b"<kml><Placemark>")
    with pytest.raises(mca.ErroCamadas, match="pontos, linhas"):
        mca.kml_geojson(b'<kml xmlns="http://www.opengis.net/kml/2.2"><Document/></kml>')


def test_importar_kmz_lista_e_remove(tmp_path):
    pasta = str(tmp_path / "proj")
    os.makedirs(pasta)
    kmz = tmp_path / "Dutos Pilar.kmz"
    with zipfile.ZipFile(kmz, "w") as z:
        z.writestr("doc.kml", KML)
        z.writestr("files/icone.png", b"x")
    reg = mca.importar_minha(pasta, str(kmz))
    assert reg["id"] == "minha_dutos_pilar" and reg["fonte"] == "Minhas" and reg["feicoes"] == 6
    assert reg["arquivo"] == "sig/minhas/minha_dutos_pilar.geojson"
    minhas = [c for c in mca.catalogo_com_estado(pasta) if c["fonte"] == "Minhas"]
    assert [c["nome"] for c in minhas] == ["Dutos Pilar"] and minhas[0]["baixada"]["feicoes"] == 6
    # importar de novo o mesmo arquivo troca a camada (não duplica)
    mca.importar_minha(pasta, str(kmz))
    assert len([c for c in mca.catalogo_com_estado(pasta) if c["fonte"] == "Minhas"]) == 1
    # não vai para o acervo comum nem conta em "Atualizar bases"
    comum = str(tmp_path / "comum")
    assert mpc.publicar_camadas(pasta, comum) == []
    with pytest.raises(mca.ErroCamadas):
        mca.remover_minha(pasta, "ibge_dutos")
    mca.remover_minha(pasta, "minha_dutos_pilar")
    assert not os.path.exists(os.path.join(pasta, reg["arquivo"]))
    assert "minha_dutos_pilar" not in mca.indice(pasta)["camadas"]


def test_importar_kml_e_geojson_e_recusas(tmp_path):
    pasta = str(tmp_path)
    kml = tmp_path / "linhas.kml"
    kml.write_bytes(KML)
    assert mca.importar_minha(pasta, str(kml))["tipo"] == "misto"
    gj = tmp_path / "pocos.geojson"
    gj.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [-36.1, -9.7]}, "properties": {"name": "A"}}]}))
    assert mca.importar_minha(pasta, str(gj))["tipo"] == "ponto"
    fora = tmp_path / "metros.geojson"
    fora.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [500000, 8900000]}, "properties": {}}]}))
    with pytest.raises(mca.ErroCamadas, match="graus"):
        mca.importar_minha(pasta, str(fora))
    with pytest.raises(mca.ErroCamadas, match="Google Earth"):
        mca.importar_minha(pasta, str(tmp_path / "x.txt"))
    vazio = tmp_path / "vazio.kmz"
    with zipfile.ZipFile(vazio, "w") as z:
        z.writestr("leia.txt", b"nada")
    with pytest.raises(mca.ErroCamadas, match="nenhum .kml"):
        mca.importar_minha(pasta, str(vazio))


def test_situacao_das_bases_ignora_minhas_camadas(tmp_path):
    from motor.banco import Banco
    pasta = str(tmp_path)
    kml = tmp_path / "linhas.kml"
    kml.write_bytes(KML)
    mca.importar_minha(pasta, str(kml))
    banco = Banco(os.path.join(pasta, "siapp.db"))
    assert mpc.situacao(banco, pasta)["camadas"]["n"] == 0


def test_preferencia_nomes_dos_pocos():
    assert mpf.normalizar({})["nomes_pocos"] is False
    assert mpf.normalizar({"nomes_pocos": True})["nomes_pocos"] is True
    assert mpf.normalizar({"nomes_pocos": "sim"})["nomes_pocos"] is False


def test_pocos_para_o_google_earth_e_de_volta():
    pocos = [{"id": "7-TST-1-AL", "lat": -9.7, "lon": -36.1, "cor": "#c26a1b", "campo": "PILAR", "situacao": "produzindo",
              "classe": "arquivos baixados"},
             {"id": "A&B <1>", "lat": -9.71, "lon": -36.11, "cor": "lixo"},
             {"id": "sem coordenada", "lat": None, "lon": -36.1}]
    kml = mca.pocos_kml(pocos, "Campo de Pilar")
    assert b"<name>Campo de Pilar</name>" in kml and b"ff1b6ac2" in kml          # #c26a1b → aabbggrr
    g = mca.kml_geojson(kml)                                                     # o próprio SIAPP lê de volta
    fs = g["features"]
    assert [f["properties"]["nome"] for f in fs] == ["7-TST-1-AL", "A&B <1>"]
    assert fs[0]["properties"]["Campo"] == "PILAR" and fs[0]["properties"]["_estilo"] == {"icone": "#c26a1b"}
    assert fs[0]["geometry"]["coordinates"] == [-36.1, -9.7]


def test_ponte_salva_imagem_e_kml_do_mapa(api):
    import base64
    api.escolher_pasta()
    png = "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\n" + b"0" * 20).decode()
    r = api.mapa_salvar_png(png, "Campo de Pilar: poços")
    assert r["ok"] and r["arquivo"].startswith("exportacoes/mapas/Campo_de_Pilar_po") and r["arquivo"].endswith(".png")
    assert open(os.path.join(api._projeto.pasta, r["arquivo"]), "rb").read().startswith(b"\x89PNG")
    assert not api.mapa_salvar_png("data:image/png;base64,QUJD", "")["ok"]          # não é PNG
    assert not api.mapa_salvar_png("data:text/html;base64,QUJD", "")["ok"]
    k = api.mapa_exportar_kml([{"id": "7-TST-1-AL", "lat": -9.7, "lon": -36.1, "cor": "#0e5a62"}], "")
    assert k["ok"] and k["pocos"] == 1 and k["arquivo"].startswith("exportacoes/mapas/mapa_") and k["arquivo"].endswith(".kml")
    assert not api.mapa_exportar_kml([], "")["ok"]
    assert not api.mapa_abrir_imagem("../siapp.db")["ok"]


# ---------------------------------------------------------------- 2.0: shapefile solto, UTM e as escolhas da pessoa
PRJ_UTM = ('PROJCS["SIRGAS_2000_UTM_Zone_24S",GEOGCS["GCS_SIRGAS_2000",DATUM["D_SIRGAS_2000",SPHEROID["GRS_1980",6378137.0,'
           '298.257222101]],PRIMEM["Greenwich",0.0],UNIT["Degree",0.0174532925199433]],PROJECTION["Transverse_Mercator"],'
           'PARAMETER["False_Easting",500000.0],PARAMETER["False_Northing",10000000.0],PARAMETER["Central_Meridian",-39.0],'
           'PARAMETER["Scale_Factor",0.9996],PARAMETER["Latitude_Of_Origin",0.0],UNIT["Meter",1.0]]')
PONTOS = [(-36.10, -9.70), (-36.12, -9.72)]


def shapefile_utm(pasta, nome="Dutos da empresa", prj=PRJ_UTM):
    from externos_util import _dbf, _shp
    from motor import utm
    pts = [tuple(float(v) for v in utm.para_utm(lat, lon, 24, True)) for lon, lat in PONTOS]
    (pasta / f"{nome}.shp").write_bytes(_shp(3, [[pts]]))
    (pasta / f"{nome}.dbf").write_bytes(_dbf([("TRECHO", "C", 20), ("DN", "N", 5)], [{"TRECHO": "Trecho A", "DN": 8}]))
    if prj:
        (pasta / f"{nome}.prj").write_text(prj)
    return str(pasta / f"{nome}.shp")


def _coords(pasta, reg):
    with open(os.path.join(pasta, reg["arquivo"]), encoding="utf-8") as f:
        return json.load(f)["features"][0]["geometry"]["coordinates"]


def test_shp_solto_em_utm_vira_graus_e_guarda_as_escolhas(tmp_path):
    pasta = str(tmp_path / "p")
    os.makedirs(pasta)
    shp = shapefile_utm(tmp_path)
    v = mca.ler_minha(pasta, shp)
    assert v["convertido"] and "UTM 24S" in v["coordenadas"] and v["linhas"] == 1 and v["substitui"] == ""
    assert v["opcoes"]["tema"] == "dutos" and v["opcoes"]["restrito"] is True and not v["opcoes"]["viabilidade"]
    assert {c["id"]: c["exemplo"] for c in v["colunas"]}["TRECHO"] == "Trecho A"
    assert mca.indice(pasta)["camadas"] == {}                                # só leu
    reg = mca.importar_minha(pasta, shp, {**v["opcoes"], "nome": "Rede", "cor": "#00aa55", "coluna_nome": "TRECHO",
                                          "viabilidade": True})
    assert (reg["nome"], reg["cor"], reg["coluna_nome"], reg["viabilidade"]) == ("Rede", "#00aa55", "TRECHO", True)
    for (x, y), (lon, lat) in zip(_coords(pasta, reg), PONTOS):
        assert abs(x - lon) < 2e-7 and abs(y - lat) < 2e-7
    assert mca.ler_minha(pasta, shp)["substitui"] == "Rede"
    reg = mca.editar_minha(pasta, reg["id"], {"tema": "geologia", "restrito": False, "cor": "lixo"})
    assert reg["nome"] == "Rede" and reg["cor"] == mca.COR_MINHA and not reg["restrito"] and not reg["viabilidade"]
    assert mca.minhas_restritas(pasta) == []


def test_metros_sem_sistema_pede_o_fuso(tmp_path):
    pasta = str(tmp_path)
    shp = shapefile_utm(tmp_path, "sem prj", prj="")
    v = mca.ler_minha(pasta, shp)
    assert v["precisa_sistema"] and {"sirgas:24S", "sad69:24S"} <= {s["id"] for s in v["sistemas"]}
    with pytest.raises(mca.ErroCamadas):
        mca.importar_minha(pasta, shp)
    sirgas = _coords(pasta, mca.importar_minha(pasta, shp, None, "sirgas:24S"))
    sad = _coords(pasta, mca.importar_minha(pasta, shp, None, "sad69:24S"))
    assert abs(sirgas[0][0] - PONTOS[0][0]) < 2e-7
    assert 30 < abs(sad[0][0] - sirgas[0][0]) * 110000 < 80                  # o SAD 69 fica a dezenas de metros
    with pytest.raises(mca.ErroCamadas, match="desconhecido"):
        mca.ler_minha(pasta, shp, "sirgas:99S")


def test_prj_que_o_siapp_nao_converte_e_zip_com_dois(tmp_path):
    assert mca.sistema_prj("") is None
    assert mca.sistema_prj('GEOGCS["SIRGAS 2000",DATUM["SIRGAS"]]')["tm"] is None
    with pytest.raises(mca.ErroCamadas, match="datum"):
        mca.sistema_prj('GEOGCS["Corrego Alegre",DATUM["Corrego_Alegre"]]')
    with pytest.raises(mca.ErroCamadas, match="projeção"):
        mca.sistema_prj(PRJ_UTM.replace("Transverse_Mercator", "Lambert_Conformal_Conic"))
    z = tmp_path / "dois.zip"
    with zipfile.ZipFile(z, "w") as f:
        for n in ("a.shp", "a.dbf", "b.shp", "b.dbf"):
            f.writestr(n, b"x")
    with pytest.raises(mca.ErroCamadas, match="2 shapefiles"):
        mca.ler_minha(str(tmp_path), str(z))


def test_utm_para_graus_igual_ao_pyproj():
    pyproj = pytest.importorskip("pyproj")
    from motor import utm
    t = pyproj.Transformer.from_crs(31984, 4674, always_xy=True)
    lon, lat = t.transform(400000.0, 8800000.0)
    la, lo = utm.de_tm(400000.0, 8800000.0, -39.0, utm.K0, utm.FALSO_LESTE, utm.FALSO_NORTE_SUL, (utm.A, utm.F))
    assert abs(la - lat) < 1e-9 and abs(lo - lon) < 1e-9


def test_dutos_seus_entram_nas_distancias_da_viabilidade(tmp_path):
    from motor import viabilidade as mvi
    pasta = str(tmp_path)
    reg = mca.importar_minha(pasta, shapefile_utm(tmp_path), {"nome": "Rede", "tema": "dutos", "viabilidade": True})
    poli = mvi._fechar([[-9.70, -36.20], [-9.72, -36.20], [-9.72, -36.18], [-9.70, -36.18]])
    d = {x["id"]: x for x in mvi.distancias(pasta, poli)}[reg["id"]]
    assert d["rotulo"] == "Rede (arquivo seu)" and 5 < d["distancia_km"] < 8
    mca.editar_minha(pasta, reg["id"], {"viabilidade": False})
    assert reg["id"] not in {x["id"] for x in mvi.distancias(pasta, poli)}


def test_ponte_le_antes_de_importar(api, tmp_path):
    api.escolher_pasta()
    assert not api.camadas_importar_minha({})["ok"]                          # nada lido ainda
    api._janela.arquivo = (shapefile_utm(tmp_path),)
    v = api.camadas_ler_minha()["previa"]
    r = api.camadas_importar_minha(v["opcoes"])
    assert r["ok"] and r["camada"]["restrito"] is True
    assert api.camadas_editar_minha(r["camada"]["id"], {"nome": "Outra"})["camada"]["nome"] == "Outra"
    assert not api.camadas_editar_minha("ibge_dutos", {"nome": "x"})["ok"]
    api._janela.arquivo = ()
    assert api.camadas_ler_minha()["cancelado"]
