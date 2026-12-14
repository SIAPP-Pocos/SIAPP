"""Levantamento do acervo: listagem recursiva, classificação pelo começo do arquivo."""
import csv
import json
import os

import pytest

from motor import levantamento as lv
from motor.banco import Banco
from motor.reate import ErroREATE

SUL_DLIS = b"   1V1.00RECORD16384RECALL TO DLIS DATA TRANSFER STORAGE SET ID " + b" " * 16
TIF_LIS = bytes.fromhex("000000000000000090000000008400008400") + b"RECALL      27/ 2/20" + b" " * 40
TIFF = b"II*\x00" + b"\x00" * 60
PDF = b"%PDF-1.4\n" + b"x" * 60
LAS = (b"~VERSION INFORMATION\n VERS. 2.0:\n~WELL\n STRT.M 100:\n~CURVE INFORMATION\n"
       b" DEPT.M  :\n GR  .GAPI :\n RHOB.G/C3 :\n NPHI.V/V :\n~ASCII\n100 50 2.3 0.2\n")


class ClienteFalso:
    """Portal em memória: {caminho: bytes} para arquivos; pastas implícitas."""

    def __init__(self, arquivos: dict, aceita_infinity=True):
        self.arquivos = arquivos
        self.aceita_infinity = aceita_infinity
        self.lidos: list[tuple[str, int]] = []
        self.arvores: list[str] = []

    def _itens(self, base, recursivo):
        base = base.rstrip("/") + "/"
        vistos = {}
        for cam, dados in self.arquivos.items():
            if not cam.startswith(base):
                continue
            partes = cam[len(base):].split("/")
            alcance = len(partes) if recursivo else 1
            for k in range(1, alcance + 1):
                sub = base + "/".join(partes[:k])
                eh_pasta = k < len(partes)
                vistos[sub + ("/" if eh_pasta else "")] = (partes[k - 1], eh_pasta, 0 if eh_pasta else len(dados))
        return [{"nome": n, "pasta": p, "tamanho": t, "modificado": "", "caminho": c}
                for c, (n, p, t) in sorted(vistos.items())]

    def descobrir_categorias(self):
        return "/POCO/", [i for i in self._itens("/POCO/", False) if i["pasta"]]

    def listar_pocos(self, caminho, progresso=None):     # o mesmo código do cliente de verdade, sobre listar()
        from motor.reate import ClienteREATE
        return ClienteREATE.listar_pocos(self, caminho, progresso)

    def listar(self, caminho):
        return self._itens(caminho, False)

    def listar_arvore(self, caminho):
        self.arvores.append(caminho)
        if not self.aceita_infinity and caminho.count("/") <= 4:
            raise ErroREATE("Depth infinity recusado")
        return self._itens(caminho, True)

    def ler_inicio(self, caminho, n=1024):
        self.lidos.append((caminho, n))
        return self.arquivos[caminho][:n]


def portal():
    p = "/POCO/Categoria-7/Categoria-7_parte1/"
    return {
        p + "7-CS-16-AL/Perfis_digitais/7CS__0016__AL_7CS__0016__AL.tif": TIF_LIS,       # LIS de fita
        p + "7-CS-16-AL/Pasta de Poco/7CS_pasta.pdf": PDF,
        p + "7-FU-1-AL/Perfil Convencional/7-fu-1-al.dlis": SUL_DLIS + b"\x00" * 100,
        p + "7-FU-1-AL/Perfil Convencional/7-fu-1-al.las": LAS,
        p + "7-XX-2-AL/Perfil Convencional/7XX_scan.tif": TIFF,                          # imagem de verdade
        p + "7-XX-3-AL/Pasta de Poco/relatorio.pdf": PDF,                                # sem perfil
        "/POCO/Categoria-1/1-PX-11-AL/Perfil Convencional/1PX.tif": SUL_DLIS + b"\x00" * 50,  # DLIS sem envelope
    }


@pytest.fixture
def banco(tmp_path):
    return Banco(str(tmp_path / "projeto.sqlite"))


def rodar(banco, cliente, categorias=(), **kw):
    eventos = []
    lev = lv.Levantamento(banco, "Alagoas", list(categorias), emitir=eventos.append, cliente=cliente, **kw)
    return lev.executar(), eventos


def test_agrupar_por_poco_separa_pastas_e_marca_candidatos():
    c = ClienteFalso(portal())
    base = "/POCO/Categoria-7/Categoria-7_parte1/"
    pocos = lv.agrupar_por_poco(base, c.listar_arvore(base))
    assert set(p["nome"] for p in pocos.values()) == {"7-CS-16-AL", "7-FU-1-AL", "7-XX-2-AL", "7-XX-3-AL"}
    cs = pocos[base + "7-CS-16-AL/"]["arquivos"]
    assert {(a["nome"], a["candidato"]) for a in cs} == {("7CS__0016__AL_7CS__0016__AL.tif", 1), ("7CS_pasta.pdf", 0)}


def test_levantamento_classifica_pelo_conteudo(banco):
    c = ClienteFalso(portal())
    r, eventos = rodar(banco, c)
    assert r["pocos"] == 5
    assert c.arvores[0] == "/POCO/Categoria-1/"            # categoria sem partes: uma listagem só
    assert "/POCO/Categoria-7/Categoria-7_parte1/" in c.arvores
    # só os ambíguos foram lidos (.tif); .dlis e .las confiam no nome
    assert sorted(cam.rsplit("/", 1)[1] for cam, _ in c.lidos) == ["1PX.tif", "7CS__0016__AL_7CS__0016__AL.tif",
                                                                    "7XX_scan.tif"]
    assert all(n == 1024 for _, n in c.lidos)
    with banco.conexao() as cx:
        sit = {row["nome_pasta"]: (row["situacao"], row["formatos"])
               for row in cx.execute("SELECT * FROM acervo_pocos")}
    assert sit == {"7-CS-16-AL": ("digital", "lis"), "7-FU-1-AL": ("digital", "dlis,las"),
                   "7-XX-2-AL": ("imagem", "tiff"), "7-XX-3-AL": ("sem_perfil", ""),
                   "1-PX-11-AL": ("digital", "dlis")}
    res = r["resumo"]
    assert res["situacoes"] == {"digital": 3, "imagem": 1, "sem_perfil": 1, "pendente": 0}
    assert res["extensao_enganosa"] == {".tif → LIS": 1, ".tif → DLIS": 1}
    assert res["formatos"]["lis-em-tif"] == 1
    assert eventos[-1]["tipo"] == "arquivo" and eventos[-1]["feito"] == 3
    # o catálogo de pastas do REATE também foi alimentado
    with banco.conexao() as cx:
        assert cx.execute("SELECT count(*) FROM reate WHERE bacia = 'Alagoas'").fetchone()[0] == 5
    # rodar de novo não lê nada outra vez
    c.lidos.clear()
    rodar(banco, c)
    assert c.lidos == []


def test_curvas_pelo_comeco_e_familias(banco):
    c = ClienteFalso(portal())
    familia = {"GR": "GR", "RHOB": "RHOB", "NPHI": "NPHI"}.get
    rodar(banco, c, ["Categoria-7"], curvas=True, familia=familia)
    las = [a for a in lv.arquivos_do_poco(banco, "7-FU-1-AL") if a["ext"] == ".las"][0]
    assert json.loads(las["curvas"]) == ["GR", "RHOB", "NPHI"] and las["curvas_completas"] == 1
    with banco.conexao() as cx:
        fams = cx.execute("SELECT familias FROM acervo_pocos WHERE nome_pasta = '7-FU-1-AL'").fetchone()[0]
    assert fams == "GR,NPHI,RHOB"
    # só a categoria pedida
    with banco.conexao() as cx:
        assert cx.execute("SELECT count(*) FROM acervo_pocos WHERE categoria = 'Categoria-1'").fetchone()[0] == 0


def test_portal_recusa_listagem_recursiva_cai_para_poco_a_poco(banco):
    c = ClienteFalso(portal(), aceita_infinity=False)
    r, _ = rodar(banco, c, ["Categoria-7"])
    assert r["pocos"] == 4
    assert any(cam.endswith("7-CS-16-AL/") for cam in c.arvores)


def test_arquivo_que_sumiu_ou_mudou_e_relido(banco):
    arqs = portal()
    c = ClienteFalso(arqs)
    rodar(banco, c, ["Categoria-7"])
    cam = "/POCO/Categoria-7/Categoria-7_parte1/7-XX-2-AL/Perfil Convencional/7XX_scan.tif"
    arqs[cam] = TIF_LIS + b"mais"                        # mudou de tamanho no portal
    del arqs["/POCO/Categoria-7/Categoria-7_parte1/7-FU-1-AL/Perfil Convencional/7-fu-1-al.las"]
    c.lidos.clear()
    rodar(banco, c, ["Categoria-7"])
    assert [x for x, _ in c.lidos] == [cam]
    assert [a["ext"] for a in lv.arquivos_do_poco(banco, "7-FU-1-AL")] == [".dlis"]
    with banco.conexao() as cx:
        assert cx.execute("SELECT situacao FROM acervo_pocos WHERE nome_pasta = '7-XX-2-AL'").fetchone()[0] == "digital"


def test_cancelar_deixa_pendente_e_continua_depois(banco):
    c = ClienteFalso(portal())
    eventos = []
    lev = lv.Levantamento(banco, "Alagoas", ["Categoria-7"], emitir=eventos.append, cliente=c)
    original = c.ler_inicio

    def ler_e_cancelar(caminho, n=1024):
        lev.cancelar.set()
        return original(caminho, n)
    c.ler_inicio = ler_e_cancelar
    lev._rodar()
    assert eventos[-1]["tipo"] == "cancelado"
    assert eventos[-1]["resumo"]["situacoes"]["pendente"] >= 1
    c.ler_inicio = original
    r, _ = rodar(banco, c, ["Categoria-7"])
    assert r["resumo"]["situacoes"]["pendente"] == 0


def test_tempo_do_levantamento_fica_guardado(banco):
    """1.8: quanto o levantamento levou, guardado no projeto; a bacia inteira marca as pastas como listadas."""
    c = ClienteFalso(portal())
    assert lv.ultimo_tempo(banco, "Alagoas") is None and lv.pastas_listadas(banco, "Alagoas") is None
    r, _ = rodar(banco, c)
    t = r["resumo"]["tempo"]
    assert r["duracao_s"] == t["duracao_s"] >= 0 and t["pocos"] == 5 and t["arquivos_lidos"] == 3
    assert t["interrompido"] is False and t["inicio"] <= t["fim"]
    assert lv.pastas_listadas(banco, "Alagoas")["pocos"] == 5
    # só uma categoria: o tempo muda, mas as pastas da bacia inteira não contam como listadas
    b2 = Banco(banco.caminho.replace("projeto.sqlite", "outro.sqlite"))
    r2, _ = rodar(b2, ClienteFalso(portal()), ["Categoria-7"])
    assert r2["resumo"]["tempo"]["categorias"] == ["Categoria-7"] and lv.pastas_listadas(b2, "Alagoas") is None


def test_tempo_cancelado_e_pelo_historico(banco):
    c = ClienteFalso(portal())
    lev = lv.Levantamento(banco, "Alagoas", [], emitir=lambda e: None, cliente=c)
    original = c.ler_inicio

    def ler_e_cancelar(caminho, n=1024):
        lev.cancelar.set()
        return original(caminho, n)
    c.ler_inicio = ler_e_cancelar
    lev._rodar()
    assert lv.ultimo_tempo(banco, "Alagoas")["interrompido"] is True
    # levantamentos de antes da 1.8: pelo histórico
    hist = [{"quando": "2026-12-10T09:00:00-03:00", "evento": "iniciou_levantamento", "bacia": "Tucano Sul",
             "categorias": []},
            {"quando": "2026-12-10T09:00:30-03:00", "evento": "conectou", "bacia": "Outra"},
            {"quando": "2026-12-10T09:04:02-03:00", "evento": "levantamento_fim", "bacia": "Tucano Sul", "pocos": 312}]
    t = lv.tempo_pelo_historico(hist, "Tucano Sul")
    assert t["duracao_s"] == 242 and t["pocos"] == 312 and t["do_historico"] and not t["interrompido"]
    assert lv.tempo_pelo_historico(hist, "Outra") is None


def test_exportar_csv(banco, tmp_path):
    rodar(banco, ClienteFalso(portal()))
    pocos_csv, arqs_csv = lv.exportar_csv(banco, "Alagoas", str(tmp_path / "exp"))
    with open(pocos_csv, encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    assert {x["poco"]: x["situacao"] for x in linhas}["7-CS-16-AL"] == "digital"
    with open(arqs_csv, encoding="utf-8-sig") as f:
        a = [x for x in csv.DictReader(f, delimiter=";") if x["nome"].startswith("7CS")][0]
    assert a["extensao"] == ".tif" and a["formato_real"] == "lis" and a["envelope"] == "tif"


def test_curvas_do_inicio_de_dlis_real():
    caminho = os.environ.get("SIAPP_DLIS_REAL")
    if not caminho:
        pytest.skip("defina SIAPP_DLIS_REAL com o caminho de um DLIS real")
    with open(caminho, "rb") as f:
        dados = f.read(256 * 1024)
    curvas = lv.curvas_do_inicio(dados, "dlis", completo=False)
    assert len(curvas) > 20 and "GR" in {c.upper() for c in curvas}


def test_levantamento_le_os_agps(banco, tmp_path):
    with open(os.path.join(os.path.dirname(__file__), "dados", "agp_sintetico.txt"), "rb") as f:
        texto_agp = f.read()
    arqs = portal()
    base = "/POCO/Categoria-7/Categoria-7_parte1/"
    arqs[base + "7-TST-1-RN/AGP/7TST0001RN_agp.txt"] = texto_agp
    arqs[base + "7-TST-1-RN/Perfil Convencional/7tst.dlis"] = SUL_DLIS
    c = ClienteFalso(arqs)
    r, eventos = rodar(banco, c, ["Categoria-7"], agp=True, pasta_agp=str(tmp_path / "agp"))
    assert r["agps_lidos"] == 1
    assert any(e["tipo"] == "agp" for e in eventos)
    from motor import agp as magp
    assert [u["sigla"] for u in magp.unidades_do_poco(banco, "7-TST-1-RN")][:3] == ["JANDAI", "A.JIQUIA", "ACU"]
    assert os.path.isfile(tmp_path / "agp" / "Alagoas" / "7TST0001RN_agp.txt")
    assert magp.do_poco(banco, "7-TST-1-RN")[0]["arquivo_local"] == "agp/Alagoas/7TST0001RN_agp.txt"
    assert r["resumo"]["agp_lidos"] == 1 and r["resumo"]["agp_com_topos"] == 1
    # o AGP foi lido inteiro (não só 1 KB)
    assert (base + "7-TST-1-RN/AGP/7TST0001RN_agp.txt", len(texto_agp)) in c.lidos
    # de novo: nada a ler
    c.lidos.clear()
    r, _ = rodar(banco, c, ["Categoria-7"], agp=True)
    assert r["agps_lidos"] == 0
    # leitor melhorou (versão maior): relê da cópia local, sem baixar
    with banco.conexao() as con:
        con.execute("UPDATE agp SET leitor = 1")
    r, _ = rodar(banco, c, ["Categoria-7"], agp=True, pasta_agp=str(tmp_path / "agp"))
    assert r["agps_lidos"] == 1 and not c.lidos
    assert magp.do_poco(banco, "7-TST-1-RN")[0]["leitor"] == magp.VERSAO_LEITOR
    pocos_csv, arqs_csv, topos_csv = lv.exportar_csv(banco, "Alagoas", str(tmp_path / "exp"))
    with open(topos_csv, encoding="utf-8-sig") as f:
        linhas = list(csv.DictReader(f, delimiter=";"))
    acu = next(x for x in linhas if x["sigla"] == "ACU")
    assert acu["poco"] == "7-TST-1-RN" and acu["topo_m"] == "300,00" and acu["agp_do_proprio_poco"] == "sim"


def test_levantamento_le_o_agp_do_leiaute_novo(banco, tmp_path):
    """<poço>_dados.txt na pasta AGP (BDEP, poços mais novos): também é AGP."""
    dados = os.path.join(os.path.dirname(__file__), "dados")
    arqs = portal()
    base = "/POCO/Categoria-7/Categoria-7_parte1/1-TST-2-RN/AGP/"
    with open(os.path.join(dados, "agp_sintetico_novo.txt"), "rb") as f:
        arqs[base + "1-TST-2-RN_dados.txt"] = f.read()
    with open(os.path.join(dados, "agp_sintetico_cabecalho.txt"), "rb") as f:
        arqs[base + "1-tst-2-rn_cabecalho.txt"] = f.read()
    r, _ = rodar(banco, ClienteFalso(arqs), ["Categoria-7"], agp=True, pasta_agp=str(tmp_path / "agp"))
    assert r["agps_lidos"] == 2
    assert r["resumo"]["agp_disponiveis"] == 2 and r["resumo"]["agp_com_topos"] == 1
    assert r["resumo"]["agp_de_outro_poco"] == 0
    from motor import agp as magp
    assert "PENDEN" in [u["sigla"] for u in magp.unidades_do_poco(banco, "1-TST-2-RN")]
