"""Onde existe sísmica (ANP): zip dividido em partes, traço simplificado e textos da fonte. Dados inventados."""

import json
import os
import struct
import zlib

import numpy as np
import pytest

from externos_util import Resposta, _dbf, _shp, zipar
from motor import camadas as mca

IDS = ("anp_sismica_2d", "anp_sismica_3d", "anp_nao_sismicos")


def _dividir(arquivos: dict[str, bytes], corte: int) -> list[bytes]:
    """Um zip dividido como os da ANP: cada posição é contada do começo da parte em que o item está."""
    corpo, indice = b"PK\x07\x08", b""
    for nome, dados in arquivos.items():
        c = zlib.compressobj(9, zlib.DEFLATED, -15)
        z, n, crc = c.compress(dados) + c.flush(), nome.encode(), zlib.crc32(dados)
        parte, pos = divmod(len(corpo), corte)
        corpo += struct.pack("<IHHHHHIIIHH", 0x04034B50, 20, 0, 8, 0, 33, crc, len(z), len(dados), len(n), 0) + n + z
        indice += struct.pack("<IHHHHHHIIIHHHHHII", 0x02014B50, 20, 20, 0, 8, 0, 33, crc, len(z), len(dados), len(n), 0, 0,
                              parte, 0, 0, pos) + n
    disco, pos = divmod(len(corpo), corte)
    tudo = corpo + indice
    ultimo = len(tudo) // corte
    tudo += struct.pack("<IHHHHIIH", 0x06054B50, ultimo, disco, len(arquivos), len(arquivos), len(indice), pos, 0)
    return [tudo[i * corte:(i + 1) * corte] for i in range(ultimo)] + [tudo[ultimo * corte:]]


def _linhas() -> dict[str, bytes]:
    reta = [(-38.0 + k * 0.001, -11.0 + (0.00001 if k % 2 else 0)) for k in range(400)]      # tremida de 1 m
    canto = [(-38.0, -12.0), (-37.9, -12.0), (-37.9, -11.9)]
    campos = [("PROJETO", "C", 40), ("CONF", "C", 20), ("TECNOLOGIA", "C", 40), ("INICIO", "C", 20), ("CAMPO", "C", 40), ("ATO_NORM", "C", 10)]
    return {"S2D.shp": _shp(3, [[reta, canto], [canto]]), "S2D.shx": os.urandom(3000), "S2D.prj": b'GEOGCS["SIRGAS 2000"]',
            "S2D.dbf": _dbf(campos, [
                {"PROJETO": "LINHA_A", "CONF": "Público", "TECNOLOGIA": "SÃ\xadsmica 2D", "INICIO": "01/01/1970",
                 "CAMPO": "(NÃO INFORMADO)", "ATO_NORM": "Normal"},
                {"PROJETO": "LINHA_B", "CONF": "Confidencial", "TECNOLOGIA": "Sísmica 2D", "INICIO": "10/10/2020",
                 "CAMPO": "CAMAÃ¿ARI", "ATO_NORM": "Normal"}], ldid=0, enc="utf-8"),
            "S2D.cpg": b"UTF-8"}


class Sessao:
    def __init__(self, arquivos):
        self.arquivos, self.pedidos = arquivos, []

    def get(self, url, **_):
        nome = url.rsplit("/", 1)[1]
        self.pedidos.append(nome)
        return Resposta(200, self.arquivos[nome]) if nome in self.arquivos else Resposta(404)


def _servidor(corte=1500) -> dict[str, bytes]:
    *antes, ultimo = _dividir(_linhas(), corte)
    assert len(antes) >= 2
    return {"shapefile-sismica2d.zip": ultimo, **{f"shapefile-sismica2d.z{i:02d}": p for i, p in enumerate(antes, 1)}}


def test_no_catalogo_sem_vir_marcadas_e_sem_nome_da_fonte_nas_colunas():
    for i in IDS:
        c = mca.POR_ID[i]
        assert c["padrao"] is False and c["fonte"] == "ANP"
        assert all(n == n.lower() for n in c["colunas"].values())


@pytest.mark.parametrize("corte", [900, 1500, 1777])
def test_baixa_as_partes_junta_e_guarda_so_o_que_interessa(tmp_path, corte):
    arquivos = _servidor(corte)
    s, avisos = Sessao(arquivos), []
    r = mca.baixar(str(tmp_path), ["anp_sismica_2d"], sessao=s, progresso=avisos.append)
    assert not r["erros"], r
    assert s.pedidos[0] == "shapefile-sismica2d.zip" and sorted(s.pedidos) == sorted(arquivos)
    assert any("parte 1 de" in a for a in avisos)
    pasta = tmp_path / "sig" / "anp"
    a, b = json.loads((pasta / "anp_sismica_2d.geojson").read_text(encoding="utf-8"))["features"]
    # acento consertado; "não informado" e 01/01/1970 não viram dado; a letra perdida na fonte vira "?"
    assert a["properties"] == {"nome": "LINHA_A", "dados": "Público", "tecnologia": "Sísmica 2D"}
    assert b["properties"] == {"nome": "LINHA_B", "dados": "Confidencial", "tecnologia": "Sísmica 2D", "início": "10/10/2020",
                               "campo": "CAMA?ARI"}
    # a reta de 400 vértices fica com as pontas; o canto continua lá
    assert [len(p) for p in a["geometry"]["coordinates"]] == [2, 3]
    assert b["geometry"] == {"type": "LineString", "coordinates": [[-38.0, -12.0], [-37.9, -12.0], [-37.9, -11.9]]}
    assert not (pasta / "anp_sismica_2d").exists()          # o shapefile original não é guardado


def test_parte_que_falta_vira_mensagem(tmp_path):
    arquivos = _servidor()
    del arquivos["shapefile-sismica2d.z02"]
    r = mca.baixar(str(tmp_path), ["anp_sismica_2d"], sessao=Sessao(arquivos))
    assert "HTTP 404" in str(r["erros"])
    with pytest.raises(mca.ErroCamadas):
        mca.partes_do_zip(b"isto nao e um zip")


def test_poligono_simplificado_mantem_o_buraco_e_o_pequeno(tmp_path):
    lado = np.linspace(0, 1, 101)[:-1]
    quadrado = np.array([[t, 0] for t in lado] + [[1, -t] for t in lado] + [[1 - t, -1] for t in lado] + [[0, t - 1] for t in lado] + [[0, 0]])
    externo = [tuple(p) for p in quadrado + [-38, -11]]                           # horário
    buraco = [tuple(p) for p in quadrado[::-1] * 0.2 + [-37.6, -11.4]]            # anti-horário
    pequeno = [tuple(p) for p in quadrado * 0.0001 + [-36, -11]]                  # uns 10 m: não pode sumir
    arqs = {"P.shp": _shp(5, [[externo, buraco], [pequeno]]), "P.shx": b"",
            "P.dbf": _dbf([("LEVANT", "C", 20)], [{"LEVANT": "GRANDE"}, {"LEVANT": "PEQUENO"}])}
    r = mca.baixar(str(tmp_path), ["anp_nao_sismicos"], sessao=Sessao({"shapefile-naosismico.zip": zipar(arqs)}))
    assert not r["erros"], r
    g, p = json.loads((tmp_path / "sig" / "anp" / "anp_nao_sismicos.geojson").read_text(encoding="utf-8"))["features"]
    assert g["geometry"]["type"] == "Polygon" and [len(a) for a in g["geometry"]["coordinates"]] == [5, 5]
    assert g["geometry"]["coordinates"][0][0] == g["geometry"]["coordinates"][0][-1]
    assert len(p["geometry"]["coordinates"][0]) >= 4


def test_o_traco_simplificado_nunca_se_afasta_mais_que_a_tolerancia():
    rng = np.random.default_rng(7)
    pts = np.cumsum(rng.normal(0, 0.001, (600, 2)), axis=0)
    curta = mca._simplificar(pts, 0.002)
    assert 2 < len(curta) < len(pts)
    a, d = curta[:-1], np.diff(curta, axis=0)
    t = np.clip(((pts[:, None] - a) * d).sum(2) / (d * d).sum(1), 0, 1)
    dist = np.linalg.norm(pts[:, None] - (a + t[..., None] * d), axis=2).min(axis=1)
    assert dist.max() <= 0.002 + 1e-12
