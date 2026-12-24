"""Cópia de segurança do projeto (2.0): salvar num .zip e restaurar como projeto novo."""
import json
import os
import sqlite3
import zipfile

import pytest

from motor import banco as mb
from motor import copia as mcs
from motor import projetos as mpj
from motor.projeto import Projeto


def _por(pasta, rel, conteudo=b"x"):
    caminho = os.path.join(pasta, *rel.split("/"))
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(conteudo)


@pytest.fixture
def projeto(tmp_path):
    raiz = tmp_path / "projetos"
    pasta = mpj.criar(str(raiz), "Tucano Sul", ["Tucano Sul"])
    mb.Banco(os.path.join(pasta, "projeto.sqlite")).vocab_definir("palavra", "Sergi")
    for rel in ("bruto/Tucano/1-AA-1-BA/perfil.dlis", "bruto/registro_downloads.json", "texto/Tucano/a.pdf.json",
                "texto/indice.sqlite", "pocos/1-AA-1-BA/curvas.json", "execucoes/secao_1/secao.json", "exportacoes/a.csv",
                "sig/ibge/ibge_dutos.geojson", "sig/importada/terras_indigenas.geojson", "fontes/anp/a.csv.gz",
                "anotacoes do usuario/nota.txt", "preferencias.json", "siapp.log", "bruto/Tucano/meio.part"):
        _por(pasta, rel, b"{}" if rel.endswith("registro_downloads.json") else b"x")
    _por(pasta, "sig/camadas.json", json.dumps({"camadas": {
        "ibge_dutos": {"arquivo": "sig/ibge/ibge_dutos.geojson"},
        "terras_indigenas": {"arquivo": "sig/importada/terras_indigenas.geojson"}}}).encode())
    return pasta


def _nomes(caminho):
    with zipfile.ZipFile(caminho) as z:
        return set(z.namelist())


def test_so_o_trabalho_deixa_os_baixados_de_fora(projeto, tmp_path):
    r = mcs.salvar(projeto, str(tmp_path / "c"))                        # sem .zip: o SIAPP põe
    nomes = _nomes(r["arquivo"])
    assert r["arquivo"].endswith("c.zip") and r["fora"] == [] and not os.path.exists(r["arquivo"] + ".part")
    assert {"siapp.json", "projeto.sqlite", "bruto/registro_downloads.json", "texto/Tucano/a.pdf.json", "exportacoes/a.csv",
            "execucoes/secao_1/secao.json", "sig/importada/terras_indigenas.geojson", "anotacoes do usuario/nota.txt"} <= nomes
    for fora in ("bruto/Tucano/1-AA-1-BA/perfil.dlis", "pocos/1-AA-1-BA/curvas.json", "fontes/anp/a.csv.gz",
                 "sig/ibge/ibge_dutos.geojson", "preferencias.json", "siapp.log", "texto/indice.sqlite"):
        assert fora not in nomes
    with zipfile.ZipFile(r["arquivo"]) as z:                            # o índice não cita camada que não foi
        assert list(json.loads(z.read("sig/camadas.json"))["camadas"]) == ["terras_indigenas"]
    t = mcs.tamanhos(projeto)
    assert t["trabalho"]["arquivos"] == r["arquivos"] and t["completa"]["arquivos"] > r["arquivos"]


def test_completa_leva_os_baixados_mas_nao_o_que_e_do_computador(projeto, tmp_path):
    nomes = _nomes(mcs.salvar(projeto, str(tmp_path / "c.zip"), "completa")["arquivo"])
    assert {"bruto/Tucano/1-AA-1-BA/perfil.dlis", "pocos/1-AA-1-BA/curvas.json", "sig/ibge/ibge_dutos.geojson"} <= nomes
    assert not nomes & {"preferencias.json", "siapp.log", "bruto/Tucano/meio.part", "texto/indice.sqlite"}


def test_ida_e_volta_com_o_banco_aberto(projeto, tmp_path):
    aberta = sqlite3.connect(os.path.join(projeto, "projeto.sqlite"))   # o que está só no -wal também vai
    aberta.execute("INSERT INTO meta VALUES ('teste', 'no wal')")
    aberta.commit()
    c = mcs.salvar(projeto, str(tmp_path / "c.zip"), nome="Tucano Sul")["arquivo"]
    aberta.close()
    p = mcs.previa(c)
    assert p["nome"] == "Tucano Sul" and p["modo"] == "trabalho" and p["criada"]
    antes = sorted(os.listdir(os.path.dirname(projeto)))
    nova = mcs.restaurar(c, os.path.dirname(projeto), "Tucano Sul")     # mesmo nome: outra pasta
    assert nova != projeto and sorted(os.listdir(os.path.dirname(projeto))) == sorted([*antes, os.path.basename(nova)])
    b = mb.Banco(os.path.join(nova, "projeto.sqlite"))
    assert b.meta("teste") == "no wal" and b.vocab_local()["palavras"] == ["Sergi"]
    assert mpj.resumo(nova)["bacias"] == ["Tucano Sul"]
    assert Projeto(nova).historico()[-1]["evento"] == "restaurou_copia"


def test_recusa_guardar_dentro_do_projeto(projeto):
    with pytest.raises(mpj.ErroProjeto, match="fora da pasta"):
        mcs.salvar(projeto, os.path.join(projeto, "exportacoes", "c.zip"))


def test_cancelar_nao_deixa_nada_nem_estraga_a_copia_antiga(projeto, tmp_path):
    destino = tmp_path / "c.zip"
    mcs.salvar(projeto, str(destino))
    antiga = destino.read_bytes()
    with pytest.raises(mcs.Cancelada):
        mcs.salvar(projeto, str(destino), cancelar=lambda: True)
    assert destino.read_bytes() == antiga and not os.path.exists(str(destino) + ".part")
    raiz = tmp_path / "outra"
    with pytest.raises(mcs.Cancelada):
        mcs.restaurar(str(destino), str(raiz), "Volta", cancelar=lambda: True)
    assert os.listdir(raiz) == []


def _forjar(origem, destino, trocar=None, por=()):
    """Refaz a cópia mudando o conteúdo de alguns arquivos (`trocar`) e pondo outros (`por`)."""
    with zipfile.ZipFile(origem) as a, zipfile.ZipFile(destino, "w") as b:
        for i in a.infolist():
            dados = (trocar or {}).get(i.filename, a.read(i))
            if dados is not None:
                b.writestr(i.filename, dados)
        for nome in por:
            b.writestr(nome, b"mau")
    return str(destino)


@pytest.mark.parametrize("nome", ["../fora.txt", "/fora.txt", "a/../../fora.txt", "C:/fora.txt", "a\\..\\fora.txt",
                                  "aux.txt", "pasta /a.txt", "SIAPP.json"])
def test_recusa_caminho_que_sai_da_pasta_ou_repete(projeto, tmp_path, nome):
    boa = mcs.salvar(projeto, str(tmp_path / "c.zip"))["arquivo"]
    ma = _forjar(boa, tmp_path / "ma.zip", por=[nome])
    with pytest.raises(mpj.ErroProjeto, match="caminho inválido"):
        mcs.restaurar(ma, str(tmp_path / "outra"), "Mau")
    assert not (tmp_path / "fora.txt").exists()


def test_recusa_o_que_nao_e_copia_ou_esta_estragado(projeto, tmp_path):
    boa = mcs.salvar(projeto, str(tmp_path / "c.zip"))["arquivo"]
    raiz = tmp_path / "outra"
    with zipfile.ZipFile(tmp_path / "qualquer.zip", "w") as z:
        z.writestr("a.txt", "a")
    (tmp_path / "texto.zip").write_text("nada")
    mais_novo = json.dumps({"formato": "siapp-copia", "versao": 99}).encode()
    casos = [(str(tmp_path / "qualquer.zip"), "não é uma cópia"), (str(tmp_path / "texto.zip"), "estragado"),
             (_forjar(boa, tmp_path / "n.zip", {mcs.MANIFESTO: mais_novo}), "mais novo"),
             (_forjar(boa, tmp_path / "s.zip", {"siapp.json": None}), "incompleta"),
             (_forjar(boa, tmp_path / "b.zip", {"projeto.sqlite": b"nao e banco" * 100}), "banco")]
    for caminho, erro in casos:
        with pytest.raises(mpj.ErroProjeto, match=erro):
            mcs.restaurar(caminho, str(raiz), "Volta")
    banco = tmp_path / "novo.sqlite"
    mb.Banco(str(banco)).definir_meta("versao_esquema", str(len(mb.MIGRACOES) + 1))
    with sqlite3.connect(banco) as c:
        c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    with pytest.raises(mpj.ErroProjeto, match="mais novo"):
        mcs.restaurar(_forjar(boa, tmp_path / "v.zip", {"projeto.sqlite": banco.read_bytes()}), str(raiz), "Volta")
    assert not raiz.exists() or os.listdir(raiz) == []                  # nenhuma pasta pela metade


def test_api_salvar_e_restaurar(api, tmp_path, monkeypatch):
    assert api.escolher_pasta()["ok"]
    aberto = api._projeto.pasta
    assert api.projeto_copia_opcoes(aberto)["tamanhos"]["trabalho"]["arquivos"] > 0
    assert not api.projeto_copia_salvar(str(tmp_path / "qualquer"), "trabalho")["ok"]
    assert not api.projeto_copia_restaurar("Sem escolher")["ok"]
    copia = str(tmp_path / "c.zip")
    monkeypatch.setattr(api._janela, "create_file_dialog", lambda *a, **k: (copia,))
    r = api.projeto_copia_salvar(aberto, "trabalho")
    assert r["ok"] and r["arquivo"] == copia
    e = api.projeto_copia_escolher()
    assert e["ok"] and e["nome_sugerido"] == f"{mpj.NOME_PRINCIPAL} (restaurado)"
    v = api.projeto_copia_restaurar(e["nome_sugerido"])
    assert v["ok"] and v["pasta"] in [p["pasta"] for p in api.projetos()["projetos"]]
    assert api.projeto_copia_escolher()["nome_sugerido"].endswith("(restaurado 2)")
    monkeypatch.setattr(api._janela, "create_file_dialog", lambda *a, **k: ())
    assert api.projeto_copia_salvar(aberto, "trabalho")["cancelado"]


def test_dado_restrito_fica_fora_se_a_pessoa_quiser(projeto, tmp_path):
    from motor import marcacoes as mmk
    idx = {"camadas": {"minha_rede": {"id": "minha_rede", "arquivo": "sig/minhas/minha_rede.geojson", "nome": "Rede",
                                      "fonte": "Minhas", "restrito": True},
                       "minha_livre": {"id": "minha_livre", "arquivo": "sig/minhas/minha_livre.geojson", "nome": "Livre",
                                       "fonte": "Minhas"}}}
    _por(projeto, "sig/camadas.json", json.dumps(idx).encode())
    for n in ("minha_rede.geojson", "minha_rede/rede.shp", "minha_livre.geojson"):
        _por(projeto, f"sig/minhas/{n}")
    for nome, restrito in (("copiada", True), ("minha", False)):
        mmk.salvar(projeto, {"nome": nome, "restrito": restrito, "geometry": {"type": "Point", "coordinates": [-36, -9]}})
    assert mcs.restritos(projeto) == {"camadas": ["Rede"], "marcacoes": 1, "blocos": 0}
    for modo in ("trabalho", "completa"):
        r = mcs.salvar(projeto, str(tmp_path / f"sem_{modo}.zip"), modo, sem_restritos=True)
        nomes = _nomes(r["arquivo"])
        assert "sig/minhas/minha_livre.geojson" in nomes
        assert not [n for n in nomes if "minha_rede" in n]
        with zipfile.ZipFile(r["arquivo"]) as z:
            assert list(json.loads(z.read("sig/camadas.json"))["camadas"]) == ["minha_livre"]
            marcas = json.loads(z.read("sig/marcacoes.geojson"))["features"]
        assert [m["properties"]["nome"] for m in marcas] == ["minha"]
    com = _nomes(mcs.salvar(projeto, str(tmp_path / "com.zip"))["arquivo"])
    assert {"sig/minhas/minha_rede.geojson", "sig/minhas/minha_rede/rede.shp"} <= com
    assert len(mmk.listar(projeto)) == 2                                     # o projeto não muda
