"""Leitor de AGP: seções com a origem, a explicação e a linha do arquivo de cada valor (dados inventados)."""
import os

from motor import agp, leitor_agp
from motor.banco import Banco
from test_agp import _MEDIDAS, _SECOES_ANTIGO, _UNIDS, _agp_direcional


def _projeto(tmp_path, texto, monkeypatch=None, traj=None):
    b = Banco(str(tmp_path / "p.sqlite"))
    (tmp_path / "agp" / "Potiguar").mkdir(parents=True)
    dados = texto.encode("cp1252")
    (tmp_path / "agp" / "Potiguar" / "a_agp.txt").write_bytes(dados)
    agp.gravar(b, bacia="Potiguar", caminho="/P/7-XX-2D-RN/AGP/a_agp.txt", poco_caminho="/P/7-XX-2D-RN/", poco_pasta="7-XX-2D-RN",
               tamanho=len(dados), texto=texto, arquivo_local="agp/Potiguar/a_agp.txt")
    if traj:
        monkeypatch.setattr(agp.mdi, "do_poco", lambda banco, pid: traj)
    return b


def _sec(r, ident):
    return next(s for s in r["secoes"] if s["id"] == ident)


def test_cada_valor_tem_origem_e_linha_do_arquivo(tmp_path):
    b = _projeto(tmp_path, _agp_direcional(_MEDIDAS, extra=_SECOES_ANTIGO))
    r = leitor_agp.ler(b, str(tmp_path), "7-XX-2D-RN")
    texto = (tmp_path / "agp" / "Potiguar" / "a_agp.txt").read_text("cp1252").split("\n")
    for s in r["secoes"]:
        for x in s["linhas"]:
            assert len(x["celulas"]) == len(s["colunas"]) and x["origem"] and x["vem"] and x["como"] and x["usado"]
            assert x["linhas"], (s["id"], x["celulas"])
            assert all(texto[y["n"] - 1].startswith(y["texto"]) for y in x["linhas"])      # o número da linha confere
    ala = _sec(r, "unidades")["linhas"][1]
    assert ala["valor"] == "topo a 420 m" and "vertical, 400 m" in ala["como"] and "Unidades medidas" in ala["vem"]
    assert ["400.0", "420.0"] == [v for y in ala["linhas"] for v in ("400.0", "420.0") if f" {v}" in y["texto"][:45]][:2]
    t, a = _sec(r, "testes")["linhas"]
    assert t["celulas"][3] == "38.000 mg/L" and "38 mg/L de NaCl × 1000" in t["como"] and "não preenche o Rw" in t["usado"]
    assert a["celulas"][3] == "80 (sem unidade)"
    assert not any(y["texto"].lstrip().startswith("SALINIDADE") for y in t["linhas"])     # essa é a da lama
    assert _sec(r, "pressoes")["linhas"][0]["celulas"] == ["726", "1.102", "1.310", "não informada"]
    assert r["desconhecidas"] == ["SECAO NUNCA VISTA"]


def test_selos_do_que_o_siapp_calculou(tmp_path, monkeypatch):
    traj = {"md": [0.0, 400.0, 1400.0], "tvd": [0.0, 400.0, 1200.0], "norte": [0.0] * 3, "leste": [0.0] * 3}
    r = leitor_agp.ler(_projeto(tmp_path, _agp_direcional(), monkeypatch, traj), str(tmp_path), "7-XX-2D-RN")
    acu, _, pen = _sec(r, "unidades")["linhas"]
    assert (pen["origem"], pen["extra"]) == ("interpretado", {"rotulo": "Cota", "origem": "calculado"})
    assert "trajetória" in pen["como"] and acu["extra"] is None


def test_unidade_estimada_avisa_a_aproximacao(tmp_path):
    texto = _agp_direcional(_MEDIDAS, [*_UNIDS, ("APODI", "310000", 650.0, None)])
    r = leitor_agp.ler(_projeto(tmp_path, texto), str(tmp_path), "7-XX-2D-RN")
    apodi = next(x for x in _sec(r, "unidades")["linhas"] if "310000" in x["linhas"][0]["texto"])
    assert (apodi["origem"], apodi["com_aproximacao"], apodi["celulas"][1]) == ("calculado", True, "710")


def test_listar_filtra_e_sem_copia_ainda_mostra(tmp_path):
    b = _projeto(tmp_path, _agp_direcional())
    assert leitor_agp.listar(b)["total"] == 1 and leitor_agp.listar(b, "xx-2")["total"] == 1
    assert leitor_agp.listar(b, "potiguar")["total"] == 1 and leitor_agp.listar(b, "sergipe")["agps"] == []
    os.remove(tmp_path / "agp" / "Potiguar" / "a_agp.txt")
    r = leitor_agp.ler(b, str(tmp_path), "7-XX-2D-RN")
    assert r["arquivo_local"] == "" and _sec(r, "unidades")["linhas"][0]["linhas"] == []
    assert leitor_agp.ler(b, str(tmp_path), "9-NADA-1-RN") is None


def test_numeros_como_o_agp_escreve():
    t = leitor_agp._Texto("a 300. b\nc .1 d\ne 1285.00(-1249.00)\nf 13000 g")
    assert [t.achar(v)[0]["n"] for v in (300.0, 0.1, 1285.0)] == [1, 2, 3]
    assert t.achar(1300.0) == [] and t.achar(None) == []


def test_diz_a_sigla_do_arquivo_e_de_onde_veio_o_nome():
    info = {"fontes": {"RIACHU": "Feijó (1994)."}, "escolhidos": {"CSO-1": "Zona 1", "CSO-2": ""},
            "pendentes": {"CSO-3": {"sugestao": "Coqueiro Seco 3"}, "FLHCAP": {"sugestao": ""}}}

    def diz(sigla, nome=None, tip="L"):
        return leitor_agp._nome({"tip": tip, "sigla": sigla, "nome": nome or sigla}, info)
    assert diz("RIACHU", "Riachuelo").endswith("Nome por extenso: Feijó (1994).")
    assert "escolhido por você" in diz("CSO-1", "Zona 1") and "ficar com a sigla" in diz("CSO-2")
    assert "sugere “Coqueiro Seco 3”" in diz("CSO-3") and "não achou o nome" in diz("FLHCAP")
    assert diz("APTIANO", tip="C") == ""
