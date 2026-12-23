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
