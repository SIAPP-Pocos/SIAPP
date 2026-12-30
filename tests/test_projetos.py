"""Projetos em pastas separadas (0.58)."""
import os
import sys

from motor import banco as mb
from motor import projetos as mpj
from motor.projeto import Projeto


def test_criar_nomear_e_listar(tmp_path):
    principal = tmp_path / "ambiente_teste"
    principal.mkdir()
    Projeto.abrir_ou_criar(str(principal))
    a = mpj.criar(str(tmp_path), "Guamaré — modelo 3D", ["Potiguar"])
    b = mpj.criar(str(tmp_path), "Guamaré — modelo 3D")                   # mesmo nome: outra pasta
    assert os.path.basename(a) == "guamare-modelo-3d" and os.path.basename(b) == "guamare-modelo-3d-2"
    assert mpj.nome_do_projeto(str(principal), str(principal)) == mpj.NOME_PRINCIPAL
    assert mpj.nome_do_projeto(a) == "Guamaré — modelo 3D"
    lista = mpj.conhecidos(str(principal), [a, a, str(tmp_path / "sumiu")], str(tmp_path))
    assert lista[0] == str(principal) and lista.count(a) == 1 and b in lista     # b achado em projetos/
    assert mpj.renomear(a, "Guamaré") == "Guamaré" and mpj.nome_do_projeto(a) == "Guamaré"
    r = mpj.resumo(str(tmp_path / "sumiu"))
    assert r["existe"] is False and r["pocos"] == 0


def test_resumo_le_o_banco_sem_travar(tmp_path):
    from test_pocos import csv_exemplo
    from motor import pocos as mpo
    pasta = mpj.criar(str(tmp_path), "Teste", [])
    b = mb.Banco(os.path.join(pasta, "projeto.sqlite"))
    mpo.importar_cadastro(b, mpo.ler_cadastro(csv_exemplo()), "anp:teste")
    mpo.registrar_reate(b, "Potiguar", "Categoria-1", [{"caminho": "/a/1-AURI-12-RN", "nome": "1-AURI-12-RN"},
                                                       {"caminho": "/a/7-GMR-13-RN", "nome": "7-GMR-13-RN"}])
    r = mpj.resumo(pasta)
    assert r["pocos"] == 2 and r["bacias"] == ["Potiguar"] and len(r["pontos"]) == 2
    assert mpj.resumo(pasta)["nome"] == "Teste"


def test_nome_vazio_recusado(tmp_path):
    import pytest
    with pytest.raises(mpj.ErroProjeto):
        mpj.criar(str(tmp_path), " ")


def test_api_abrir_outro_projeto_e_resumo_dos_modulos(api, tmp_path, monkeypatch):
    assert api.escolher_pasta()["ok"]
    r = api.inicio_resumo()
    assert r["ok"] and r["docs"]["total"] == 0 and r["secao"]["ultima"] is None and r["bloco"]["ultimo"] is None
    assert r["geradora"] == {"bacias": [], "amostras": 0, "pocos": 0} and r["viab"] == {"n": 0, "ultima": None}
    contas = os.path.join(api._projeto.pasta, "execucoes", "viabilidade")
    os.makedirs(contas, exist_ok=True)
    for nome in ("20261229-080000_comparacao_x.json", "20261230-101500_areas_a_b.json", "outro.json"):
        open(os.path.join(contas, nome), "w").close()
    assert api.inicio_resumo()["viab"] == {"n": 2, "ultima": "2026-12-30T10:15:00"}      # só contas, pela data do nome
    novo = api.projeto_criar("Sergipe", ["Sergipe"])
    assert novo["ok"] and os.path.isdir(novo["pasta"])
    lista = api.projetos()
    assert [p["nome"] for p in lista["projetos"]] == [mpj.NOME_PRINCIPAL, "Sergipe"]
    assert lista["projetos"][0]["aberto"] and lista["projetos"][1]["bacias"] == ["Sergipe"]
    # com downloads em andamento, não troca
    monkeypatch.setattr(type(api._fila), "ativa", property(lambda self: True))
    r = api.projeto_abrir(novo["pasta"])
    assert not r["ok"] and "downloads" in r["erro"]
    monkeypatch.setattr(type(api._fila), "ativa", property(lambda self: False))
    reaberto = []
    monkeypatch.setattr(type(api), "_reiniciar", lambda self: reaberto.append(1))
    assert api.projeto_abrir(novo["pasta"])["reiniciando"] and reaberto == [1]
    assert api._projeto_inicial() == novo["pasta"]
    assert not api.projeto_abrir(str(tmp_path / "qualquer"))["ok"]                    # só projetos conhecidos
    assert api.projeto_renomear(novo["pasta"], "SE")["nome"] == "SE"


def test_abre_o_ultimo_projeto_escolhido(api, tmp_path):
    from ponte import base
    os.makedirs(base.PASTA_PROJETO, exist_ok=True)
    pasta = mpj.criar(str(tmp_path), "Outro")
    api._preferencias().atualizar({"projeto_atual": pasta})
    r = api.abrir_projeto_padrao()
    assert r["ok"] and r["pasta"] == pasta
    assert api.estado()["existe_projeto"] is True


def test_abertura_reconfere_o_tipo_so_quando_precisa(api, tmp_path):
    """0.59 (A16 da revisão): a conferência do tipo pelo conteúdo roda inteira uma vez; depois, só arquivo que mudou."""
    from ponte import base
    assert api.escolher_pasta()["ok"]
    bruto = os.path.join(base.PASTA_PROJETO, "bruto", "Potiguar", "1-AA-1-RN")
    os.makedirs(bruto, exist_ok=True)
    arq = os.path.join(bruto, "perfil.tif")
    with open(arq, "wb") as f:
        f.write(b"texto qualquer, nao e imagem nem DLIS" * 10)
    api._migrar_downloads()
    tipo = api._banco.arquivos()[0]["tipo"]
    assert api._banco.meta("tipo_conferido") == "1"
    with api._banco.conexao() as c:
        c.execute("UPDATE arquivos SET tipo = 'documento'")
    api._migrar_downloads()                                   # mesma regra, mesmo tamanho: não reabre o arquivo
    assert api._banco.arquivos()[0]["tipo"] == "documento"
    with open(arq, "ab") as f:
        f.write(b"mais")                                      # mudou: confere de novo
    api._migrar_downloads()
    assert api._banco.arquivos()[0]["tipo"] == tipo


def test_nenhum_nome_publico_repetido_entre_as_partes_da_api():
    """A API é uma classe feita de 17 partes (mixins): um nome público repetido faria uma parte esconder a outra."""
    from ponte.api import API
    vistos = {}
    for parte in API.__mro__[1:]:
        if parte is object:
            continue
        for nome, valor in vars(parte).items():
            if nome.startswith("_") or not callable(valor):
                continue
            assert nome not in vistos, f"{nome} está em {vistos[nome]} e em {parte.__name__}"
            vistos[nome] = parte.__name__
    assert len(vistos) > 150


def test_instalado_passa_ambiente_teste_para_projetos(tmp_path):
    """1.1: a pasta de quem já usava (ambiente_teste e projetos/) vira Projetos\\Projeto principal e Projetos\\<nome>."""
    import json
    from ponte import base
    antigo = tmp_path / "ambiente_teste"
    antigo.mkdir()
    Projeto.abrir_ou_criar(str(antigo))
    outro = mpj.criar(str(tmp_path / "projetos"), "Guamaré")
    (antigo / "preferencias.json").write_text(json.dumps({"projeto_atual": outro, "projetos": [outro]}), encoding="utf-8")
    feito = base.migrar_pastas_antigas(str(tmp_path))
    novo = tmp_path / "Projetos" / "Projeto principal"
    assert len(feito) == 2 and (novo / "siapp.json").is_file() and not antigo.exists()
    # pela listagem, e não por exists(): no Windows, "projetos" e "Projetos" são a mesma pasta (1.2)
    assert (tmp_path / "Projetos" / "guamare" / "siapp.json").is_file()
    assert "Projetos" in os.listdir(tmp_path) and "projetos" not in os.listdir(tmp_path)
    prefs = json.loads((novo / "preferencias.json").read_text(encoding="utf-8"))
    assert prefs["projeto_atual"] == str(tmp_path / "Projetos" / "guamare") and prefs["projetos"] == [prefs["projeto_atual"]]
    assert base.migrar_pastas_antigas(str(tmp_path)) == []                       # de novo: nada a fazer
    # já existe o novo: não mexe no antigo
    antigo.mkdir()
    Projeto.abrir_ou_criar(str(antigo))
    assert base.migrar_pastas_antigas(str(tmp_path)) == [] and antigo.exists()


# ---------------------------------------------------------------- apagar projeto (1.8)
def test_apagar_projeto_manda_a_pasta_para_a_lixeira(tmp_path):
    import pytest
    principal = tmp_path / "ambiente_teste"
    principal.mkdir()
    Projeto.abrir_ou_criar(str(principal))
    a = mpj.criar(str(tmp_path), "Tucano Sul", ["Tucano Sul"])
    with open(os.path.join(a, "bruto.txt"), "wb") as f:
        f.write(b"x" * 1000)
    imp = mpj.impacto_apagar(a, str(principal))
    assert imp["nome"] == "Tucano Sul" and imp["bytes"] >= 1000 and imp["n_arquivos_pasta"] >= 2
    assert imp["secoes"] == 0 and imp["blocos"] == 0 and imp["transcritos"] == 0
    with pytest.raises(mpj.ErroProjeto, match="aberto"):
        mpj.apagar(a, aberto=a, pasta_principal=str(principal))
    with pytest.raises(mpj.ErroProjeto, match="principal"):
        mpj.apagar(str(principal), aberto=a, pasta_principal=str(principal))
    with pytest.raises(mpj.ErroProjeto, match="não é um projeto"):
        mpj.apagar(str(tmp_path / "qualquer"), pasta_principal=str(principal))
    enviados = []
    assert mpj.apagar(a, aberto=str(principal), pasta_principal=str(principal),
                      enviar=lambda p: enviados.append(p) or "lixeira") == "lixeira"
    assert enviados == [os.path.abspath(a)]
    esperado = "lixeira" if sys.platform == "win32" else "apagado"                          # fora do Windows, apaga
    assert mpj.apagar(a, aberto=str(principal), pasta_principal=str(principal)) == esperado
    assert not os.path.exists(a)


def test_api_apagar_projeto(api, tmp_path):
    assert api.escolher_pasta()["ok"]
    novo = api.projeto_criar("Sergipe", ["Sergipe"])
    imp = api.projeto_impacto_apagar(novo["pasta"])
    assert imp["ok"] and imp["nome"] == "Sergipe" and imp["aberto"] is False
    aberto = api._projeto.pasta
    r = api.projeto_apagar(aberto)
    assert not r["ok"]                                    # o aberto (e principal) não sai
    assert not api.projeto_apagar(str(tmp_path / "qualquer"))["ok"]
    r = api.projeto_apagar(novo["pasta"])
    assert r["ok"] and r["nome"] == "Sergipe" and not os.path.exists(novo["pasta"])
    assert [p["nome"] for p in api.projetos()["projetos"]] == [mpj.NOME_PRINCIPAL]
    assert novo["pasta"] not in api._preferencias().ler().get("projetos", [])
    assert any(e["evento"] == "apagou_projeto" for e in api._projeto.historico())
