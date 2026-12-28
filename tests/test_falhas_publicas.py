"""Falhas mapeadas (IBGE, SGB) e gravimetria: baixar, juntar os pedaços e oferecer na Modelagem. Dados inventados."""

import json

import pytest

from motor import camadas as mca
from motor import falhas as mfa


def _linha(coords, **props):
    return {"type": "Feature", "properties": props, "geometry": {"type": "LineString", "coordinates": coords}}


def _colecao(*feats):
    return {"type": "FeatureCollection", "features": list(feats)}


class _Resposta:
    def __init__(self, corpo, status=200):
        self.status_code, self._corpo = status, corpo

    def json(self):
        return json.loads(json.dumps(self._corpo))


class Sessao:
    def __init__(self, corpo):
        self.corpo, self.pedidos = corpo, []

    def get(self, url, params=None, **_):
        self.pedidos.append((url, params))
        return _Resposta(self.corpo)


def test_junta_so_o_que_continua_sem_duvida():
    a, b, c, d, e = [0, 0], [0, 1], [0, 2], [1, 1], [0, 3]
    r = mca.juntar_linhas(_colecao(_linha([a, b], tipo="x"), _linha([c, b], tipo="x"), _linha([c, e], tipo="y")))
    linhas = {f["properties"]["tipo"]: f["geometry"]["coordinates"] for f in r["features"]}
    assert len(r["features"]) == 2 and linhas["x"] in ([a, b, c], [c, b, a]) and linhas["y"] == [c, e]
    # três pontas no mesmo lugar: ninguém é juntado; linha repetida na fonte conta uma vez
    r = mca.juntar_linhas(_colecao(_linha([a, b]), _linha([b, a]), _linha([b, c]), _linha([b, d])))
    assert len(r["features"]) == 3
    # um anel fechado não entra em laço sem fim
    assert len(mca.juntar_linhas(_colecao(_linha([a, b]), _linha([b, d]), _linha([d, a])))["features"]) == 1


def test_baixar_falhas_do_ibge(tmp_path):
    s = Sessao(_colecao(_linha([[-38.4, -11.0], [-38.4, -11.1]], classif="falha normal", forma="definida e encoberta", nm_falha=None, cd_fcim="SC24"),
                        _linha([[-38.4, -11.1], [-38.4, -11.2]], classif="falha normal", forma="definida e encoberta", nm_falha=None, cd_fcim="SD24"),
                        _linha([[-38.0, -11.1], [-38.0, -11.2]], classif="falha normal", forma="definida e não encobert", cd_fcim="SD24")))
    r = mca.baixar(str(tmp_path), ["ibge_falhas"], sessao=s)
    assert not r["erros"] and r["feitos"][0]["feicoes"] == 2 and r["feitos"][0]["tema"] == "geologia"
    assert s.pedidos[0][1]["typeName"] == "CREN:brasil_geol_falha"
    g = json.loads((tmp_path / "sig" / "ibge" / "ibge_falhas.geojson").read_text(encoding="utf-8"))
    assert {f["properties"]["traçado"] for f in g["features"]} == {"definida e encoberta", "definida e não encoberta"}
    assert all("cd_fcim" not in f["properties"] for f in g["features"])


def test_baixar_do_sgb_com_filtro_e_erro_com_o_nome_certo(tmp_path):
    s = Sessao(_colecao(_linha([[-38.4, -11.0], [-38.4, -11.1]], TIPO_ESTRU="Falha encoberta", MERGULHO=0, NMESTRUTUR=" ")))
    r = mca.baixar(str(tmp_path), ["sgb_falhas"], sessao=s)
    assert r["feitos"][0]["feicoes"] == 1 and "Falha%" in s.pedidos[0][1]["where"]
    g = json.loads((tmp_path / "sig" / "sgb" / "sgb_falhas.geojson").read_text(encoding="utf-8"))
    assert g["features"][0]["properties"] == {"tipo": "Falha encoberta"}
    ponto = {"type": "Feature", "properties": {"anom_bougu": -63.29, "objectid": 1}, "geometry": {"type": "Point", "coordinates": [-38.4, -9.0]}}
    mca.baixar(str(tmp_path), ["sgb_gravimetria"], sessao=Sessao(_colecao(ponto)))
    g = json.loads((tmp_path / "sig" / "sgb" / "sgb_gravimetria.geojson").read_text(encoding="utf-8"))
    assert g["features"][0]["properties"] == {"bouguer_mGal": -63.29}
    erro = mca.baixar(str(tmp_path), ["sgb_falhas"], sessao=Sessao({"error": {"message": "x"}}))["erros"][0]["erro"]
    assert "SGB" in erro and "EPE" not in erro
    assert "nenhuma" in mca.baixar(str(tmp_path), ["sgb_falhas"], sessao=Sessao(_colecao()))["erros"][0]["erro"]


def test_nada_novo_vem_marcado_para_baixar():
    novas = [c for c in mca.CATALOGO if c["id"] in ("ibge_falhas", "sgb_falhas", "sgb_gravimetria", "sgb_aerogeofisica")]
    assert len(novas) == 4 and not any(c["padrao"] for c in novas)


@pytest.fixture
def pasta(tmp_path):
    """Uma falha a oeste dos poços nas duas fontes, uma no meio só no SGB e uma longe."""
    s = Sessao(_colecao(_linha([[-38.40, -11.10], [-38.40, -11.00]], classif="falha normal", forma="definida e encoberta"),
                        _linha([[-50.0, -20.0], [-50.0, -21.0]], classif="falha normal")))
    mca.baixar(str(tmp_path), ["ibge_falhas"], sessao=s)
    s = Sessao(_colecao(_linha([[-38.401, -11.10], [-38.401, -11.00]], TIPO_ESTRU="Falha"),
                        _linha([[-38.35, -11.10], [-38.35, -11.00]], TIPO_ESTRU="Falha encoberta")))
    mca.baixar(str(tmp_path), ["sgb_falhas"], sessao=s)
    return str(tmp_path)


def test_falhas_publicas_perto_dos_pocos(pasta):
    lats = [-11.03, -11.05, -11.07] * 2
    lons = [-38.39] * 3 + [-38.32] * 3
    r = mfa.disponiveis(pasta, lats, lons)
    # a do meio vem primeiro (3 poços de cada lado); a que está nas duas fontes aparece uma vez, a do IBGE
    assert [f["nome"] for f in r] == ["Falha encoberta (11 km)", "Falha normal, encoberta (11 km)"]
    assert r[0]["pocos"] == [3, 3] and min(r[1]["pocos"]) == 0 and r[0]["publica"] and not r[0]["restrito"]
    assert r[0]["escala"] == 1_000_000 and r[1]["escala"] == 250_000
    assert mfa.disponiveis(pasta) == []                              # sem poços, não lista o país
    assert mfa.escolhidas(r, [{"id": r[0]["id"]}])[0]["pontos"] == r[0]["pontos"]
    # baixada de novo em outra ordem, a falha continua com o mesmo id
    ids = {f["id"] for f in r}
    s = Sessao(_colecao(_linha([[-38.35, -11.10], [-38.35, -11.00]], TIPO_ESTRU="Falha encoberta")))
    mca.baixar(pasta, ["sgb_falhas"], sessao=s)
    assert {f["id"] for f in mfa.disponiveis(pasta, lats, lons)} == ids


def test_camada_publica_estragada_nao_derruba_a_lista(pasta, tmp_path):
    (tmp_path / "sig" / "ibge" / "ibge_falhas.geojson").write_text("{", encoding="utf-8")
    assert len(mfa.disponiveis(pasta, [-11.0, -11.1], [-38.45, -38.3])) == 2
