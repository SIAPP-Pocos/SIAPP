"""Acervo comum do computador (1.8): o levantamento de uma bacia vale para todos os projetos."""
import os

from motor import acervo_comum as mac
from motor import agp as magp
from motor import levantamento as lv
from motor.banco import Banco
from test_levantamento import SUL_DLIS, ClienteFalso, portal


def _projeto(tmp_path, nome):
    pasta = tmp_path / nome
    pasta.mkdir()
    return Banco(str(pasta / "projeto.sqlite")), str(pasta)


def _levantar(banco, pasta, arqs, categorias=()):
    lev = lv.Levantamento(banco, "Alagoas", list(categorias), emitir=lambda e: None, cliente=ClienteFalso(arqs),
                          agp=True, pasta_agp=os.path.join(pasta, "agp"))
    return lev.executar()


def _portal_com_agp():
    with open(os.path.join(os.path.dirname(__file__), "dados", "agp_sintetico.txt"), "rb") as f:
        texto = f.read()
    arqs = portal()
    base = "/POCO/Categoria-7/Categoria-7_parte1/"
    arqs[base + "7-TST-1-RN/AGP/7TST0001RN_agp.txt"] = texto
    arqs[base + "7-TST-1-RN/Perfil Convencional/7tst.dlis"] = SUL_DLIS
    return arqs


def _contar(banco, tabela):
    with banco.leitura() as c:
        return c.execute(f"SELECT count(*) FROM {tabela} WHERE bacia = 'Alagoas'").fetchone()[0]


def test_outro_projeto_usa_o_levantamento_sem_levantar(tmp_path):
    comum = str(tmp_path / "Acervo comum")
    a, pa = _projeto(tmp_path, "a")
    b, pb = _projeto(tmp_path, "b")
    assert mac.publicar(a, pa, "A", comum, "Alagoas") is None              # nada levantado: nada a publicar
    _levantar(a, pa, _portal_com_agp())
    reg = mac.publicar(a, pa, "Tucano Sul", comum, "Alagoas")
    assert reg["projeto"] == "Tucano Sul" and reg["linhas"]["acervo_pocos"] == 6
    assert os.path.isfile(os.path.join(comum, "agp", "Alagoas", "7TST0001RN_agp.txt"))
    assert mac.usar(a, pa, comum, "Alagoas") is None                      # o próprio projeto: nada a fazer
    # B nunca levantou: passa a usar na hora, com os topos, a cópia do AGP e o tempo
    assert mac.situacao(b, comum, "Alagoas")["mais_novo"]
    usado = mac.usar(b, pb, comum, "Alagoas")
    assert usado["projeto"] == "Tucano Sul"
    for t in ("reate", "acervo_pocos", "acervo_arquivos", "agp", "agp_unidades"):
        assert _contar(b, t) == _contar(a, t) > 0, t
    assert [u["sigla"] for u in magp.unidades_do_poco(b, "7-TST-1-RN")][:3] == ["JANDAI", "A.JIQUIA", "ACU"]
    assert os.path.isfile(os.path.join(pb, "agp", "Alagoas", "7TST0001RN_agp.txt"))
    assert lv.resumo(b, "Alagoas")["situacoes"] == lv.resumo(a, "Alagoas")["situacoes"]
    assert lv.ultimo_tempo(b, "Alagoas")["de_outro_projeto"] == "Tucano Sul"
    assert lv.pastas_listadas(b, "Alagoas")["pocos"] == 6
    assert mac.origem(b, "Alagoas")["de"] == "Tucano Sul"
    assert mac.usar(b, pb, comum, "Alagoas") is None                      # já usa a mais nova
    # B levanta de novo: só lê o que mudou (nada)
    c = ClienteFalso(_portal_com_agp())
    lev = lv.Levantamento(b, "Alagoas", [], emitir=lambda e: None, cliente=c, agp=True,
                          pasta_agp=os.path.join(pb, "agp"))
    r = lev.executar()
    assert r["arquivos_lidos"] == 0 and r["agps_lidos"] == 0 and c.lidos == []


def test_juntar_nao_apaga_o_que_so_o_destino_tem(tmp_path):
    """B levantou só a Categoria-1 depois de A levantar tudo: A ganha a leitura nova sem perder o resto."""
    comum = str(tmp_path / "Acervo comum")
    a, pa = _projeto(tmp_path, "a")
    b, pb = _projeto(tmp_path, "b")
    _levantar(a, pa, portal())
    mac.publicar(a, pa, "A", comum, "Alagoas")
    arqs = portal()
    del arqs["/POCO/Categoria-7/Categoria-7_parte1/7-FU-1-AL/Perfil Convencional/7-fu-1-al.las"]   # sumiu do portal
    _levantar(b, pb, arqs, ["Categoria-7"])
    mac.publicar(b, pb, "B", comum, "Alagoas")
    assert mac.usar(a, pa, comum, "Alagoas")["projeto"] == "B"
    with a.leitura() as c:
        nomes = {r[0] for r in c.execute("SELECT nome FROM acervo_arquivos WHERE bacia = 'Alagoas'")}
        pastas = {r[0] for r in c.execute("SELECT nome_pasta FROM acervo_pocos WHERE bacia = 'Alagoas'")}
    assert "1-PX-11-AL" in pastas                       # da Categoria-1, que B não levantou: fica
    assert "7-fu-1-al.las" not in nomes and "7-fu-1-al.dlis" in nomes


def test_copia_local_nao_sai_das_pastas_do_acervo(tmp_path):
    assert mac._dentro(str(tmp_path), "agp/Alagoas/x.txt")
    for ruim in ("../fora.txt", "agp/../../fora.txt", "/etc/passwd", "C:/x.txt", "bruto/x.pdf", ""):
        assert mac._dentro(str(tmp_path), ruim) is None, ruim


def test_api_conectar_usa_o_acervo_comum(api, tmp_path, monkeypatch):
    from ponte import base
    from motor import reate
    falso = ClienteFalso(portal())
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia", classmethod(lambda cls, bacia, **kw: falso))
    outro, pasta_outro = _projeto(tmp_path, "outro")
    _levantar(outro, pasta_outro, portal())
    lv.marcar_pastas_listadas(outro, "Alagoas", 6)
    mac.publicar(outro, pasta_outro, "Tucano Sul", base.pasta_acervo_comum(), "Alagoas")
    assert api.escolher_pasta()["ok"]
    r = api.conectar("Alagoas")
    assert r["ok"] and r["acervo_comum"]["projeto"] == "Tucano Sul" and r["listar_pastas"] is False
    res = api.levantamento_resumo("Alagoas")["resumo"]
    assert res["pocos"] == 5 and res["origem"]["de"] == "Tucano Sul"
    assert any(e["evento"] == "usou_acervo_comum" for e in api._projeto.historico())
    assert api.conectar("Alagoas")["acervo_comum"] is None               # de novo: nada novo


def test_api_publica_o_que_foi_levantado_antes_da_1_8(api, tmp_path, monkeypatch):
    from ponte import base
    from motor import reate
    falso = ClienteFalso(portal())
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia", classmethod(lambda cls, bacia, **kw: falso))
    assert api.escolher_pasta()["ok"]
    _levantar(api._banco, api._projeto.pasta, portal())                  # como se fosse de antes da 1.8
    assert api.conectar("Alagoas")["ok"]
    assert mac.situacao(Banco(str(tmp_path / "x.sqlite")), base.pasta_acervo_comum(), "Alagoas")["tem"]
