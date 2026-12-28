"""Linhas sísmicas do REATE (2.3): lista por bacia, posição pela navegação P1/90 e download só do escolhido. Tudo inventado."""

import os
import threading

import pytest

from motor import copia, reate
from motor import sismica_reate as msr
from test_sismica import gerar

LEV, LEV3 = "0099_2D_POTIGUAR_TESTE", "0099_3D_CUBO"
DIR = f"/SISMICA_2D/{LEV}/TEMPO"


def gms(v, n):
    """Graus decimais no jeito do P1/90: espaço no lugar do zero à esquerda."""
    letra = ("N" if v >= 0 else "S") if n == 2 else ("E" if v >= 0 else "W")
    t = round(abs(v) * 360000)
    return f"{t // 360000:>{n}d}{t // 6000 % 60:2d}{t % 6000 / 100:5.2f}{letra}"


def p190(linhas, datum="SIRGAS2000"):
    """{nome: [(lon, lat)…]} → texto de 80 colunas."""
    t = ["H0100SURVEY AREA                TESTE".ljust(80), ("H1500".ljust(32) + datum).ljust(80)]
    for nome, pts in linhas.items():
        for k, (lon, lat) in enumerate(pts):
            t.append(("C" + nome.ljust(12) + " " * 6 + f"{k + 1:6d}" + gms(lat, 2) + gms(lon, 3)).ljust(80))
    return ("\r\n".join(t) + "\r\nEOF").encode()


class Falso:
    """Um REATE de mentira: {caminho: bytes}."""
    def __init__(self, arquivos):
        self.arquivos, self.pedidos, self.erro = arquivos, [], None

    def _entrada(self, c, pasta, n=0):
        return {"nome": c.strip("/").rsplit("/", 1)[-1], "caminho": c, "pasta": pasta, "tamanho": n}

    def listar(self, caminho):
        self.pedidos.append(caminho)
        if self.erro:
            raise reate.ErroREATE(self.erro)
        filhos = {c[len(caminho):].split("/")[0]: "/" in c[len(caminho):] for c in self.arquivos if c.startswith(caminho)}
        if not filhos:
            raise reate.ErroREATE(f"Pasta não encontrada no portal: {caminho}")
        return [self._entrada(caminho + n + ("/" if p else ""), p) for n, p in filhos.items()]

    def listar_arvore(self, caminho):
        self.pedidos.append(caminho)
        return [self._entrada(c, False, len(d)) for c, d in self.arquivos.items() if c.startswith(caminho)]

    def baixar(self, caminho, destino, tamanho=None, progresso=None, cancelar=None):
        self.pedidos.append(caminho)
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "wb") as f:
            f.write(self.arquivos[caminho])
        if progresso:
            progresso(tamanho, tamanho)
        return {"status": "baixado", "bytes": len(self.arquivos[caminho])}


@pytest.fixture
def portal(tmp_path, monkeypatch):
    segy = open(gerar(tmp_path / "x.sgy"), "rb").read()
    linhas = {"0099-0001": [(-37.0, -5.5), (-36.9, -5.4), (-36.8, -5.3)], "0099-0002": [(-37.0, -5.3), (-36.8, -5.5)]}
    potiguar = Falso({
        f"{DIR}/SISMICA/{LEV}.0099-0001.MIG_FIN.1.sgy": segy, f"{DIR}/SISMICA/{LEV}.0099-0001.STK_FIN.1.sgy": segy,
        f"{DIR}/SISMICA/0099-2": segy,                                                          # sem extensão, sem os zeros
        f"{DIR}/SISMICA/sem_nome.sgy": segy, f"{DIR}/SISMICA/num_arquivos": b"4",
        f"{DIR}/NAVEGACAO/UKOOAP190.1": p190({k: v for k, v in list(linhas.items())[:1]}),
        f"{DIR}/NAVEGACAO/UKOOAP190.2": p190(linhas) + b" " * 200,
        f"/SISMICA_3D/{LEV3}/PROFUNDIDADE/SISMICA/cubo.sgy": segy,
        "/POCO/Categoria-1/x.pdf": b"x" * 500})
    falsos = {b: Falso({"/POCO/a/b.pdf": b"x" * 500}) for b in reate.BACIAS}
    falsos["Potiguar"] = potiguar
    monkeypatch.setattr(reate.ClienteREATE, "da_bacia", classmethod(lambda cls, b, **kw: falsos[b]))
    from ponte.sismica_reate import SismicaReateAPI
    monkeypatch.setattr(SismicaReateAPI, "_clientes_sismica", {})
    potiguar.todos = falsos
    return potiguar


@pytest.fixture
def ap(api, portal):
    api.escolher_pasta()
    return api


# ------------------------------------------------------------------ motor
def test_lista_a_bacia_sem_baixar_nada(portal):
    a, b = msr.listar(portal)
    assert (a["nome"], a["tipo"], len(a["sismica"]), len(a["navegacao"])) == (LEV, "2D", 4, 2) and b["tipo"] == "3D"
    r = msr.resumo(a)
    assert r["linhas"] == 2 and r["bytes"] == sum(x["tamanho"] for x in a["sismica"])
    assert portal.pedidos == ["/", "/SISMICA_2D/", "/SISMICA_3D/"]


def test_nomes():
    assert msr.chave_linha("0026-01799") == msr.chave_linha("R026-1799") == "26-1799"
    assert msr.linha_do_arquivo("/a/b/LEV.0026-1808.MIG_FIN.14.sgy") == "26-1808" and msr.linha_do_arquivo("/a/b/outro.sgy") is None
    assert msr.processo(f"{DIR}/SISMICA/{LEV}.0099-0001.MIG_FIN.1.sgy") == "migrada, versão final"
    assert msr.processo("/SISMICA_2D/R0303_X_PSTM/TEMPO/SISMICA/0303-1.sgy") == "migrada antes de empilhar"
    assert msr.processo("/SISMICA_2D/X/PROFUNDIDADE/SISMICA/1.sgy") == "migrada em profundidade"
    assert msr.processo("/SISMICA_2D/X/TEMPO/SISMICA/1.sgy") == ""
    assert msr.nome_local(f"{DIR}/SISMICA/0099-2") == (LEV, "0099-2.sgy")
    assert msr.nome_local("/SISMICA_2D/X/PROFUNDIDADE/SISMICA/1.SGY") == ("X/PROFUNDIDADE", "1.SGY")
    assert msr.ordem_das_bacias("0104_TUCANO_SUL_1", ["Potiguar", "Tucano Norte", "Tucano Sul"])[0] == "Tucano Norte"


def test_navegacao():
    n = msr.ler_navegacao(p190({"0099-0001": [(-37.0, -5.5), (-36.95, -5.45), (-36.9, -5.4)], "FORA": [(12.0, 40.0), (12.1, 40.1)]}))
    assert n["datum"] == "SIRGAS2000" and list(n["linhas"]) == ["0099-0001"]
    assert n["linhas"]["0099-0001"] == [[-37.0, -5.5], [-36.9, -5.4]]                            # reta: só as pontas
    assert msr.ler_navegacao(b"lixo\n" * 20 + b"C" * 60)["linhas"] == {}
    assert msr.datum_serve("SIRGAS 2000") and msr.datum_serve("WGS 84") and not msr.datum_serve("SAD69")


def test_junta_as_linhas_e_para_quando_achou_todas(portal):
    lev = msr.listar(portal)[0]
    lidos = []
    r = msr.montar_linhas(lev, lambda a: lidos.append(a["caminho"]) or portal.arquivos[a["caminho"]])
    assert [(x["nome"], len(x["arquivos"])) for x in r["linhas"]] == [("0099-0001", 2), ("0099-0002", 1)]
    assert [a["caminho"].rsplit("/", 1)[-1] for a in r["sem_lugar"]] == ["sem_nome.sgy"] and len(lidos) == 2
    lev["sismica"] = lev["sismica"][:1]                                                         # só a linha 1: basta o menor
    lidos.clear()
    msr.montar_linhas(lev, lambda a: lidos.append(1) or portal.arquivos[a["caminho"]])
    assert len(lidos) == 1


def test_posicao_em_outro_datum_fica_de_fora(portal):
    lev = msr.listar(portal)[0]
    r = msr.montar_linhas(lev, lambda a: p190({"0099-0001": [(-37, -5), (-36, -5)]}, "SAD69"))
    assert r["linhas"] == [] and "SAD69" in r["avisos"][0] and len(r["sem_lugar"]) == 4


# ------------------------------------------------------------------ ponte
def test_lista_guardada_e_atualizada(ap, portal):
    r = ap.sismica_reate_listar("Potiguar")
    assert [v["nome"] for v in r["levantamentos"]] == [LEV, LEV3]
    portal.pedidos.clear()
    assert ap.sismica_reate_listar("Potiguar")["listado_em"] == r["listado_em"] and not portal.pedidos
    assert ap.sismica_reate_listar("Potiguar", True)["ok"] and portal.pedidos
    assert not ap.sismica_reate_listar("Lua")["ok"]
    assert ap.sismica_reate_listar("Acre - Madre de Dios" if "Acre - Madre de Dios" in reate.BACIAS else "Alagoas")["levantamentos"] == []


def test_linhas_e_download(ap, portal):
    r = ap.sismica_reate_linhas("Potiguar", LEV)
    assert len(r["linhas"]) == 2 and not any(a["rel"] for x in r["linhas"] for a in x["arquivos"])
    pasta = os.path.join(ap._projeto.pasta, "sig", "reate", "Potiguar")
    assert not [n for n in os.listdir(pasta) if not n.endswith(".json")]                       # o P1/90 não fica guardado
    assert not copia._entra(f"sig/reate/Potiguar/{LEV}.json", "trabalho")
    fim, emitir = threading.Event(), ap._fila._emitir
    ap._fila._emitir = lambda ev: (emitir(ev), ev["tipo"] == "ocioso" and fim.set())
    alvo = r["linhas"][1]["arquivos"][0]["caminho"]
    portal.pedidos.clear()
    assert ap.sismica_reate_baixar("Potiguar", LEV, "2D", [alvo])["enfileirados"] == 1 and fim.wait(10)
    assert portal.pedidos == [alvo]
    a = ap.sismica_reate_linhas("Potiguar", LEV)["linhas"][1]["arquivos"][0]
    assert a["rel"] == f"bruto/Potiguar/SISMICA_2D/{LEV}/0099-2.sgy"
    assert ap.sismica_abrir(a["rel"])["linha"]["tracos"] > 0
    assert [x["rel"] for x in ap.sismica_baixadas()["arquivos"]] == [a["rel"]]
    with ap._banco.conexao() as c:
        assert c.execute("SELECT COUNT(*) FROM pocos").fetchone()[0] == 0                       # a pasta não vira poço


def test_baixar_recusa(ap, portal, monkeypatch):
    for caminhos in ([], ["/POCO/Categoria-1/x.pdf"], [f"{DIR}/SISMICA/0099-2", "/outro"]):
        assert "fora deste levantamento" in ap.sismica_reate_baixar("Potiguar", LEV, "2D", caminhos)["erro"]
    import shutil
    monkeypatch.setattr(shutil, "disk_usage", lambda p: shutil._ntuple_diskusage(10, 9, 1))
    assert "Não cabe no disco" in ap.sismica_reate_baixar("Potiguar", LEV, "2D", [f"{DIR}/SISMICA/0099-2"])["erro"]


def test_procurar_a_bacia(ap, portal):
    assert ap.sismica_reate_procurar(LEV.lower(), "2D")["bacia"] == "Potiguar"
    portal.todos["Alagoas"].erro = "O portal respondeu 503."
    r = ap.sismica_reate_procurar("0001_CAMPOS_1", "2D")
    assert r["bacia"] == "" and r["sem_resposta"] == ["Alagoas"]


def test_migrada_em_profundidade_em_metros(ap, tmp_path):
    from motor import sismica as mss
    (tmp_path / "SISMICA_2D" / "PROFUNDIDADE").mkdir(parents=True)
    i = mss.Linha(gerar(tmp_path / "SISMICA_2D" / "PROFUNDIDADE" / "a.sgy")).info()
    assert i["unidade"] == "m" and any("metros" in a for a in i["avisos"])
    assert mss.Linha(gerar(tmp_path / "b.sgy")).info()["unidade"] == "ms"


# ------------------------------------------------------------------ tela
@pytest.mark.interface
def test_tela(janela, portal):
    from interface_util import foto
    from test_interface import abrir_projeto, ir
    p = janela.page
    abrir_projeto(janela)
    ir(p, "docs")
    p.click("#docs-modo-sismica")
    janela.esperar("document.getElementById('rs-painel').textContent.includes('Nenhuma ainda')")
    p.select_option("#rs-bacia", "Potiguar")
    p.click("#rs-listar")
    janela.esperar("document.querySelectorAll('#rs-lista .ag-poco').length === 2")
    p.click(f"#rs-lista >> text={LEV}")
    janela.esperar("document.querySelectorAll('#rs-arquivos tbody tr').length === 4")
    p.fill("#rs-filtro-arq", "migrada")
    janela.esperar("document.querySelectorAll('#rs-arquivos tbody tr').length === 1")
    p.fill("#rs-filtro-arq", "")
    p.click("#rs-todos")
    assert "4 arquivos" in p.text_content("#dlg-corpo")                                          # vários: pergunta antes, com o total
    p.click("#dlg-pe >> text=Cancelar")
    foto(janela, "sismica_reate")
    assert not portal.pedidos or not any(c.endswith(".sgy") for c in portal.pedidos)
    p.click("text=Ver as linhas no mapa")
    janela.esperar("rs.camada && mapa.hasLayer(rs.camada) && rs.tracos.length === 2")
    assert p.is_visible("#rs-no-mapa")
    p.evaluate("rs.tracos[0].openPopup()")
    p.click(".rs-popup >> text=Baixar >> nth=0")
    janela.esperar("document.querySelector('.rs-popup button').textContent === 'Abrir' && rs.tracos[0].options.color === CORES.baixado")
    foto(janela, "sismica_reate_mapa")
    assert p.evaluate("fontesImagem({}, () => true).some((t) => t.includes('0099_2D'))")
    p.click(".rs-popup >> text=Abrir")
    janela.esperar("ls.figura && ls.imagem")
    p.click("#dlg-pe >> text=Fechar")
    p.click("#rs-tirar")
    assert p.evaluate("rs.camada === null") and not p.is_visible("#rs-no-mapa")
    # mensagem comprida com um download andando: a janela não pode alargar
    p.evaluate("status('O REATE está fora do ar: nenhum servidor respondeu. '.repeat(4), 'erro')")
    p.evaluate("eventoDownload({ tipo: 'inicio', indice: 1, total: 1, nome: 'nome_comprido_'.repeat(6), poco: 'x', tamanho: 1, caminho: '/a' })")
    assert p.evaluate("document.body.scrollWidth <= innerWidth")
    p.evaluate("document.getElementById('dl').hidden = true")
    # da camada da ANP para o REATE, e as já baixadas
    p.evaluate(f"document.body.appendChild(popupSismicaAnp({{ nome: '{LEV}' }}, 'Sísmica 2D', '2D')).id = 'pop-teste'")
    p.evaluate("document.querySelector('#pop-teste button').click()")
    janela.esperar("rs.lev && rs.lev.bacia === 'Potiguar' && document.querySelectorAll('#rs-arquivos tbody tr').length === 4")
    p.click("#rs-baixadas")
    janela.esperar("document.querySelectorAll('#rs-painel tbody tr').length === 1")
    p.click("#docs-modo-docs")
    assert p.is_visible("#form-busca") and not p.is_visible("#rs-painel")
    assert not janela.erros_js, janela.erros_js
