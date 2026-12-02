"""1.7: SIAPP na Microsoft Store — pacote MSIX, envio automático e comportamento dentro do pacote."""

import importlib.util
import os
import re
import xml.etree.ElementTree as ET

import pytest

from motor import atualizacao as mat
from motor import projeto as mp

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _msix():
    spec = importlib.util.spec_from_file_location("msix_siapp", os.path.join(RAIZ, "instalador", "msix.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _ler(*partes):
    with open(os.path.join(RAIZ, *partes), encoding="utf-8") as f:
        return f.read()


# ------------------------------------------------------------------ pacote
def test_versao_do_pacote_tem_o_quarto_numero_zero():
    m = _msix()
    assert m.versao_msix("1.7.0") == "1.7.0.0"
    assert m.versao_msix("2.10.3") == "2.10.3.0"
    for ruim in ("1.7", "1.7.0.1", "1.7.x", "70000.0.0", ""):
        with pytest.raises(ValueError):
            m.versao_msix(ruim)


def test_manifesto_do_pacote():
    m = _msix()
    texto = m.manifesto("1234Fulano.SIAPP", "CN=ABCD-1234", "Ruan da Silva Nobre & cia", "1.7.0")
    raiz = ET.fromstring(texto.encode("utf-8"))
    ns = {"m": "http://schemas.microsoft.com/appx/manifest/foundation/windows10",
          "uap": "http://schemas.microsoft.com/appx/manifest/uap/windows10",
          "rescap": "http://schemas.microsoft.com/appx/manifest/foundation/windows10/restrictedcapabilities",
          "desktop": "http://schemas.microsoft.com/appx/manifest/desktop/windows10"}
    ident = raiz.find("m:Identity", ns)
    assert ident.get("Name") == "1234Fulano.SIAPP" and ident.get("Publisher") == "CN=ABCD-1234"
    assert ident.get("Version") == "1.7.0.0" and ident.get("ProcessorArchitecture") == "x64"
    assert raiz.find("m:Properties/m:PublisherDisplayName", ns).text == "Ruan da Silva Nobre & cia"
    app = raiz.find("m:Applications/m:Application", ns)
    assert app.get("Executable") == "SIAPP.exe" and app.get("EntryPoint") == "Windows.FullTrustApplication"
    assert raiz.find("m:Capabilities/rescap:Capability[@Name='runFullTrust']", ns) is not None
    # o atalho de comando "siapp" deixa o workflow abrir o SIAPP dentro do pacote com --verificar
    assert raiz.find(".//desktop:ExecutionAlias", ns).get("Alias") == "siapp.exe"
    # as imagens citadas no manifesto são as que o script gera
    citadas = set(re.findall(r"Assets\\(\w+)\.png", texto))
    assert citadas == set(m.IMAGENS)


@pytest.mark.parametrize("nome,editor,editor_nome", [
    ("ab", "CN=X", "Fulano"), ("nome com espaço", "CN=X", "Fulano"), ("Fulano.SIAPP", "X", "Fulano"),
    ("Fulano.SIAPP", 'CN=X"/><x', "Fulano"), ("Fulano.SIAPP", "CN=X", " "),
])
def test_identidade_invalida_nao_monta(nome, editor, editor_nome):
    with pytest.raises(ValueError):
        _msix().manifesto(nome, editor, editor_nome, "1.7.0")


def test_imagens_do_pacote(tmp_path):
    pytest.importorskip("PIL")
    from PIL import Image
    m = _msix()
    feitos = m.gerar_imagens(str(tmp_path))
    for nome, (w, h) in m.IMAGENS.items():
        assert Image.open(tmp_path / f"{nome}.png").size == (w, h)
        assert Image.open(tmp_path / f"{nome}.scale-200.png").size == (2 * w, 2 * h)
    for lado in m.TAMANHOS_ALVO:
        assert Image.open(tmp_path / f"Square44x44Logo.targetsize-{lado}.png").size == (lado, lado)
        assert f"Square44x44Logo.targetsize-{lado}_altform-unplated.png" in feitos
    # o ícone de 16 px é o desenho feito para 16 px (recursos/icone), não o grande reduzido
    with Image.open(m.ICONE_ICO) as ico:
        ico.size = (16, 16)
        ico.load()
        assert list(Image.open(tmp_path / "Square44x44Logo.targetsize-16.png").convert("RGBA").getdata()) == \
            list(ico.convert("RGBA").getdata())


def test_sem_identidade_monta_com_a_de_teste(monkeypatch, tmp_path):
    m = _msix()
    chamadas = []
    monkeypatch.setattr(m, "montar", lambda *a: chamadas.append(a))
    for v in ("MSIX_IDENTIDADE", "MSIX_EDITOR", "MSIX_EDITOR_NOME", "MSIX_NOME_NA_LOJA"):
        monkeypatch.delenv(v, raising=False)
    assert m.main(["--versao", "1.7.0", "--saida", str(tmp_path / "x.msix")]) == 0
    assert chamadas[0][3:7] == (*m.IDENTIDADE_TESTE, "SIAPP")
    monkeypatch.setenv("MSIX_IDENTIDADE", "1234Fulano.SIAPP")
    monkeypatch.setenv("MSIX_EDITOR", "CN=ABCD")
    monkeypatch.setenv("MSIX_EDITOR_NOME", "Fulano")
    monkeypatch.setenv("MSIX_NOME_NA_LOJA", "SIAPP Poços")
    m.main(["--versao", "1.7.0", "--saida", str(tmp_path / "x.msix")])
    assert chamadas[1][3:7] == ("1234Fulano.SIAPP", "CN=ABCD", "Fulano", "SIAPP Poços")


# ------------------------------------------------------------------ workflows
def test_workflow_instalador_monta_e_testa_o_pacote():
    wf = _ler(".github", "workflows", "instalador.yml")
    assert "instalador/msix.py" in wf and "Add-AppxPackage -Register" in wf and "--verificar-janela" in wf
    assert "Remove-AppxPackage" in wf
    # só guarda o pacote para a loja com a identidade de verdade e numa versão (etiqueta)
    assert "if: vars.MSIX_IDENTIDADE != '' && startsWith(github.ref, 'refs/tags/v')" in wf
    assert "name: SIAPP-${{ steps.versao.outputs.versao }}-msix" in wf
    # o pacote vem depois de anexar o instalador: se falhar, a versão no GitHub já saiu
    assert wf.index("Anexar à versão") < wf.index("Microsoft Store: montar o pacote")


def test_workflow_loja_so_envia_versao_liberada_e_com_acoes_fixadas():
    wf = _ler(".github", "workflows", "loja.yml")
    assert re.search(r"release:\s*\n\s*types: \[released\]", wf)          # pre-release (teste) não vai à loja
    assert "prereleased" not in wf and "published" not in wf
    for uso in re.findall(r"uses:\s*(\S+)", wf):
        assert re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", uso), uso
    assert "contents: read" in wf and "contents: write" not in wf
    assert "SIAPP-$v-msix" in wf                                            # o mesmo nome que o instalador guarda
    assert "msstore publish $env:MSIX --appId $env:APP_ID" in wf
    # os segredos só entram por variável de ambiente, nunca escritos no comando
    linhas_com_segredo = [l for l in wf.splitlines() if "secrets." in l]
    assert all(re.match(r"\s+(\w+): \$\{\{ secrets\.\w+ \}\}$", l) or "CONFIGURADO" in l for l in linhas_com_segredo)


# ------------------------------------------------------------------ dentro do pacote
def test_na_loja_quem_atualiza_e_a_loja(api, monkeypatch):
    from ponte import base
    monkeypatch.setattr(base, "NA_LOJA", True)
    monkeypatch.setattr(base, "INSTALADO", True)
    consultas = []
    monkeypatch.setattr(mat, "consultar", lambda *a, **k: consultas.append(a) or {})
    assert api.verificar_versao() == {"ok": True, "loja": True, "desligado": True, "atual": mp.VERSAO_SIAPP}
    assert api.verificar_versao(True) == {"ok": True, "loja": True, "desligado": False, "atual": mp.VERSAO_SIAPP}
    assert consultas == []                                                    # nem consulta o GitHub
    assert "Microsoft Store" in api.baixar_versao()["erro"]
    assert "Microsoft Store" in api.instalar_versao()["erro"]
    assert api._pode_instalar({"instalador": {"nome": "x"}}) is False
    assert api.info()["loja"] is True


def test_na_loja_a_pasta_dos_projetos_vem_do_siapp_instalado(monkeypatch, tmp_path):
    from ponte import base
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(base.sys, "executable", str(tmp_path / "WindowsApps" / "SIAPP" / "SIAPP.exe"))
    instalador = tmp_path / "Programs" / "SIAPP" / "pasta_dados.txt"
    instalador.parent.mkdir(parents=True)
    instalador.write_text("D:\\Faculdade\\SIAPP\n", encoding="utf-8")
    monkeypatch.setattr(base, "NA_LOJA", False)
    assert base._pasta_escolhida_no_instalador() == ""                         # fora da loja: só ao lado do .exe
    monkeypatch.setattr(base, "NA_LOJA", True)
    assert base._pasta_escolhida_no_instalador() == "D:\\Faculdade\\SIAPP"     # aproveita a do SIAPP instalado
    assert (tmp_path / "SIAPP" / "pasta_dados.txt").read_text(encoding="utf-8") == "D:\\Faculdade\\SIAPP"
    instalador.unlink()                                                        # desinstalou o outro: continua
    assert base._pasta_escolhida_no_instalador() == "D:\\Faculdade\\SIAPP"


def test_na_loja_a_janela_fica_com_a_identidade_do_pacote(monkeypatch):
    from ponte import base, icone
    monkeypatch.setattr(base, "NA_LOJA", True)
    monkeypatch.setattr(icone, "_no_windows", lambda: True)
    assert icone.preparar_processo() is False


def test_deteccao_do_pacote(monkeypatch):
    from ponte import base
    monkeypatch.setenv("SIAPP_LOJA", "1")
    assert base._empacotado() is True
    monkeypatch.delenv("SIAPP_LOJA")
    assert base._empacotado() is False                                         # rodando do código, nunca


def test_tela_na_loja_esconde_os_avisos_do_github():
    html = _ler("ui", "index.html")
    for id_ in ("cfg-versao-nova-linha", "cfg-versao-teste-linha", "cfg-loja-linha"):
        assert f'id="{id_}"' in html
    js = _ler("ui", "js", "versao.js")
    assert "if (r.loja)" in js
