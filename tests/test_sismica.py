"""Linha sísmica em SEG-Y: leitura dos formatos, trecho, ganho, coordenadas, poços perto e a tela. Arquivos inventados."""
import base64
import struct

import numpy as np
import pytest

from motor import sismica as mss
from motor import utm

FUSO, LAT, LON = 24, -5.3, -37.0
NT, NS, DT = 60, 200, 2000


def ibm(v):
    """Float → IBM de 32 bits, para o teste."""
    if v == 0:
        return 0
    s, v, e = (0x80000000, -v, 64) if v < 0 else (0, v, 64)
    while v >= 1:
        v, e = v / 16, e + 1
    while v < 1 / 16:
        v, e = v * 16, e - 1
    return s | e << 24 | int(v * 16777216)


def onda(nt=NT, ns=NS):
    """Um reflexo que desce 1 amostra por traço, a partir da amostra 50, com amplitude 1.000."""
    a = np.zeros((nt, ns))
    a[np.arange(nt), 50 + np.arange(nt)] = 1000.0
    return a


def gerar(caminho, a=None, *, fmt=5, ordem=">", texto=("LINHA TESTE", "SAD 69 UTM ZONA 24 S"), ebcdic=True, extras=0, coord="cdp", unidade=1,
          inicio=0, revisao=1, ns_cab=None, cdp=None, offset=0, il_xl=None):
    a = onda() if a is None else a
    nt, ns = a.shape
    linhas = [f"C{k + 1:2d} {texto[k] if k < len(texto) else ''}".ljust(80) for k in range(40)]
    b = bytearray(400)
    for pos, tipo, v in ((16, "H", DT), (20, "H", ns if ns_cab is None else ns_cab), (24, "H", fmt), (304, "h", extras)):
        struct.pack_into(ordem + tipo, b, pos, v)
    b[300] = revisao
    lat, lon = LAT + 0.0009 * np.arange(nt), np.full(nt, LON)                                 # ~100 m entre traços, rumo norte
    x, y = utm.para_utm(lat, lon, FUSO, True)
    if unidade == 3:
        x, y = lon * 1000, lat * 1000                                                        # vira milésimo de grau com o escalar
    with open(caminho, "wb") as f:
        f.write("".join(linhas).encode("cp037" if ebcdic else "ascii") + bytes(b) + b"\x40" * 3200 * extras)
        for k in range(nt):
            h = bytearray(240)

            def p(pos, tipo, v):
                struct.pack_into(ordem + tipo, h, pos, int(v))
            p(20, "i", cdp[k] if cdp is not None else 101 + k); p(36, "i", offset * k)
            p(88, "h", unidade); p(108, "h", inicio); p(114, "H", ns); p(116, "H", DT)
            p(70, "h", -1000 if unidade == 3 else -10)
            m = 1 if unidade == 3 else 10
            if coord == "cdp":
                p(180, "i", round(x[k] * m)); p(184, "i", round(y[k] * m))
            elif coord == "fonte_receptor":
                p(72, "i", round(x[k] * m) - 500); p(80, "i", round(x[k] * m) + 500)
                p(76, "i", round(y[k] * m)); p(84, "i", round(y[k] * m))
            if il_xl:
                p(188, "i", il_xl[0][k]); p(192, "i", il_xl[1][k])
            if fmt == 1:
                dados = b"".join(struct.pack(ordem + "I", ibm(v)) for v in a[k])
            else:
                dados = a[k].astype(np.dtype(ordem + mss.FORMATOS[fmt][1])).tobytes()
            f.write(bytes(h) + dados)
    return str(caminho)


def abrir(tmp_path, *args, **kw):
    return mss.Linha(gerar(tmp_path / "l.sgy", *args, **kw))


def pontos(f):
    return np.frombuffer(f["pontos"], np.int8).reshape(f["linhas"], f["colunas"])


@pytest.mark.parametrize("fmt", [1, 2, 3, 5, 6])
@pytest.mark.parametrize("ordem", [">", "<"])
def test_formatos_e_ordem_dos_bytes(tmp_path, fmt, ordem):
    ln = abrir(tmp_path, fmt=fmt, ordem=ordem)
    assert (ln.n, ln.ns, ln.dt_us, ln.formato, ln.ordem) == (NT, NS, DT, fmt, ordem) and not ln.avisos
    assert np.allclose(ln.amostras(np.arange(NT)), onda())


def test_sem_sinal_e_ibm_com_fracao(tmp_path):
    a = np.full((3, NS), 128.0)
    a[1, 10] = 200
    v = abrir(tmp_path, a, fmt=16).amostras(np.arange(3))
    assert v[1, 10] == 72 and v[0, 0] == 0                                                    # o zero é o meio da escala
    v = [-118.625, 0.0, 1e-3, 3.25e6]
    assert np.allclose(mss.ibm_para_float(np.array([ibm(x) for x in v], np.uint32)), v, rtol=1e-6)
    assert mss.ibm_para_float(np.array([0xC276A000], np.uint32))[0] == -118.625                # exemplo conhecido do padrão IBM


def test_cabecalhos_extras_inicio_e_amostras_so_no_traco(tmp_path):
    ln = abrir(tmp_path, extras=2, inicio=100, ns_cab=0, ebcdic=False)
    assert ln.ns == NS and np.allclose(ln.amostras(np.arange(NT)), onda()) and "LINHA TESTE" in ln.texto
    i = ln.info()
    assert (i["inicio_ms"], i["fim_ms"], i["cdp"]) == (100.0, 100 + 199 * 2, [101, 160])


def test_figura_no_lugar_certo(tmp_path):
    ln = abrir(tmp_path)
    q = pontos(mss.figura(ln, largura=600, altura=600))
    assert q.shape == (NS, NT) and all(q[50 + k, k] == 127 for k in range(NT)) and np.count_nonzero(q) == NT
    f = mss.figura(ln, traco0=11, traco1=20, t0=100, t1=200)                                   # 2 ms: amostras 50 a 100
    q = pontos(f)
    assert q.shape == (51, 10) and (f["t0"], f["t1"]) == (100.0, 200.0) and q[10, 0] == 127     # traço 11: amostra 60
    f = mss.figura(ln, largura=50, altura=50)
    assert (f["passo"], f["amostras_por_linha"], f["colunas"], f["linhas"]) == (2, 4, 30, 50)
    assert mss.figura(ln, t0=0, t1=50)["escala"] == 0                                         # só zeros: não divide por zero


def test_ganho(tmp_path):
    a = np.random.default_rng(1).normal(size=(NT, NS)) * np.linspace(1, 100, NT)[:, None]
    ln = abrir(tmp_path, a)
    m = [np.abs(pontos(mss.figura(ln, ganho=g)).astype(float)).mean(axis=0) for g in ("nenhum", "traco")]
    assert m[0][0] < m[0][-1] / 10 and m[1].std() / m[1].mean() < 0.1
    # o ganho por janela não muda com o trecho escolhido
    kw = dict(ganho="agc", janela_ms=100, corte=100)
    inteira, parte = mss.figura(ln, **kw), mss.figura(ln, t0=150, t1=250, **kw)
    x, y = pontos(inteira)[75:126] * inteira["escala"] / 127, pontos(parte) * parte["escala"] / 127
    assert np.abs(x - y).max() < 0.03 * inteira["escala"]


@pytest.mark.parametrize("kw", [{"traco0": 50, "traco1": 10}, {"t0": 5000, "t1": 6000}, {"ganho": "x"}, {"corte": float("nan")}, {"janela_ms": 1}])
def test_figura_recusa(tmp_path, kw):
    with pytest.raises(mss.ErroSismica):
        mss.figura(abrir(tmp_path), **kw)


def test_arquivos_ruins(tmp_path):
    def ruim(dados):
        (tmp_path / "r.sgy").write_bytes(dados)
        with pytest.raises(mss.ErroSismica) as e:
            mss.Linha(str(tmp_path / "r.sgy"))
        return str(e.value)
    bom = open(gerar(tmp_path / "b.sgy"), "rb").read()
    assert "curto" in ruim(b"abc") and "formato" in ruim(b"x" * 9000) and "nenhum traço" in ruim(bom[:3600])
    (tmp_path / "c.sgy").write_bytes(bom[:-300])
    ln = mss.Linha(str(tmp_path / "c.sgy"))
    assert ln.n == NT - 1 and any("cortado" in a for a in ln.info()["avisos"])


def test_copia_de_fita(tmp_path):
    with open(gerar(tmp_path / "a.sgy"), "rb") as f:
        dados = f.read()
    for corpo, frase in ((dados, "ainda não o abre"), (b"\x00\x84\x00\x00\x84\x00".ljust(4000), "aba Perfis")):
        arq = tmp_path / "fita.tif"
        arq.write_bytes(bytes(8) + (3212).to_bytes(4, "little") + corpo)
        with pytest.raises(mss.ErroSismica, match=frase):
            mss.Linha(str(arq))


def test_avisa_3d_e_nao_empilhado(tmp_path):
    k = np.arange(NT)
    assert any("volume 3D" in a for a in abrir(tmp_path, il_xl=(k // 10, k % 10)).info()["avisos"])
    assert any("não empilhado" in a for a in abrir(tmp_path, cdp=k // 6, offset=100).info()["avisos"])
    assert not abrir(tmp_path).info()["avisos"]
    assert not abrir(tmp_path, il_xl=(300 + k // 2, k * 7 % 50)).info()["avisos"]              # linha 2D com cota e outro número nesses bytes


@pytest.mark.parametrize("coord", ["cdp", "fonte_receptor"])
def test_coordenadas_e_pocos_perto(tmp_path, coord):
    ln = abrir(tmp_path, coord=coord)
    m = mss.no_mapa(ln, "sirgas", "utm", FUSO)
    assert np.allclose(m["pontos"][0], [LAT, LON], atol=2e-5) and m["km"] == pytest.approx(59 * 0.1001, rel=0.01)
    pocos = [{"poco": "PERTO", "lat": LAT + 0.0009 * 20, "lon": LON + 0.0045}, {"poco": "LONGE", "lat": LAT, "lon": LON + 0.05}]
    r = mss.pocos_perto(ln, pocos, "sirgas", "utm", FUSO)
    assert [(p["poco"], p["traco"]) for p in r] == [("PERTO", 21)] and r[0]["km"] == pytest.approx(0.498, abs=0.01)
    lat, lon = mss.no_mapa(ln, "sad69", "utm", FUSO)["pontos"][0]                                    # o outro datum desloca dezenas de metros
    assert 20 < np.hypot(lat - LAT, lon - LON) * 111_000 < 100
    for ruim in (("sirgas", "utm", None), ("", "utm", FUSO), ("sirgas", "utm", 40), ("sirgas", "poli"), ("sirgas", "x")):
        with pytest.raises(mss.ErroSismica):
            mss.no_mapa(ln, *ruim)
    with pytest.raises(mss.ErroSismica, match="fora do Brasil"):
        mss.no_mapa(ln, "sirgas", "utm", FUSO, False)


def test_policonica_com_escalar_errado(tmp_path):
    """Como numa linha pública do Tucano Central: CDP em policônica × 100, com o escalar 1, e a fonte em UTM."""
    x, y = 6657414.30, 8788641.50                                                            # conferido com o pyproj: −38,849028; −10,589639
    lat, lon = utm.de_policonica(x, y)
    assert (float(lat), float(lon)) == pytest.approx((-10.589638832, -38.849027522), abs=1e-8)
    ln = abrir(tmp_path, coord="fonte_receptor")
    ln.h["scalco"][:] = 1
    ln.h["cdpx"][:], ln.h["cdpy"][:] = round(x * 100), round(y * 100)
    ln.h["sx"][:], ln.h["gx"][:], ln.h["sy"][:], ln.h["gy"][:] = 516457, 516457, 8829328, 8829328
    c = ln.coordenadas_resumo()
    assert set(c) == {"poli", "utm"} and c["poli"]["divididas_por"] == 100 and c["poli"]["origem"] == "ponto médio, CDP"
    a, b = (mss.no_mapa(ln, "sad69", *s)["pontos"][0] for s in (("poli",), ("utm", 24)))
    assert np.hypot(a[0] - b[0], a[1] - b[1]) * 111_000 < 100


def test_policonica_confere_com_pyproj():
    pyproj = pytest.importorskip("pyproj")
    t = pyproj.Transformer.from_crs("+proj=longlat +a=6378160 +rf=298.25", "+proj=poly +lat_0=0 +lon_0=-54 +x_0=5000000 +y_0=10000000 +a=6378160 "
                                    "+rf=298.25", always_xy=True)
    lat, lon = (v.ravel() for v in np.meshgrid(np.linspace(-33, 4.9, 20), np.linspace(-73, -33, 20)))
    a, b = utm.de_policonica(*t.transform(lon, lat))
    assert np.abs(a - lat).max() < 1e-8 and np.abs(b - lon).max() < 1e-8


def test_coordenadas_em_graus_e_sem_coordenadas(tmp_path):
    ln = abrir(tmp_path, unidade=3)
    assert "graus" in ln.info()["coordenadas"] and np.allclose(mss.no_mapa(ln, "sirgas", "graus")["pontos"][0], [LAT, LON], atol=1e-3)
    ln = abrir(tmp_path, coord=None)
    assert ln.info()["coordenadas"] == {}
    with pytest.raises(mss.ErroSismica, match="não traz coordenadas"):
        mss.no_mapa(ln, "sirgas", "utm", FUSO)


@pytest.mark.parametrize("texto, espera", [
    ("DATUM: SAD-69  UTM ZONE 24S", ("sad69", 24, True)), ("SIRGAS 2000 FUSO 19 N", ("sirgas", 19, False)),
    ("SAD69 MC 39 W", ("sad69", 24, True)), ("WGS84", ("sirgas", None, True)), ("LINHA 0059-1234 SP 20 A 25", (None, None, True))])
def test_sistema_no_texto(texto, espera):
    r = mss.sistema_no_texto(texto)
    assert (r["datum"], r["fuso"], r["sul"]) == espera


def test_ponte(api, tmp_path):
    api.escolher_pasta()
    arq = gerar(tmp_path / "fora.sgy")
    assert "Abra um SEG-Y" in api.sismica_figura({})["erro"]
    api._janela.create_file_dialog = lambda tipo, **kw: None
    assert api.sismica_abrir()["cancelado"]
    api._janela.create_file_dialog = lambda tipo, **kw: (arq,)
    r = api.sismica_abrir()
    assert r["ok"] and r["linha"]["tracos"] == NT and r["linha"]["sistema"] == {"datum": "sad69", "sistema": "utm", "fuso": 24, "sul": True}
    f = api.sismica_figura({"traco0": "1", "traco1": "60", "t0": "0", "t1": "398"})["figura"]
    assert len(base64.b64decode(f["pontos"])) == NT * NS
    assert not api.sismica_figura({"traco0": "nan"})["ok"] and not api.sismica_figura({"t0": "abc"})["ok"]
    assert api.sismica_no_mapa({"datum": "sirgas", "sistema": "utm", "fuso": "24"})["ok"] and not api.sismica_no_mapa({"datum": "sirgas", "sistema": "utm", "fuso": "nan"})["ok"]
    assert not api.sismica_abrir("../../fora.sgy")["ok"]                                      # pelo nome, só o que está no projeto
    gerar(tmp_path / "fora.sgy", onda()[:40])                                                  # o arquivo mudou: lê de novo
    assert api.sismica_figura({})["figura"]["traco1"] == 40


@pytest.mark.interface
def test_tela(janela, tmp_path):
    from interface_util import foto
    from test_interface import abrir_projeto, ir
    p = janela.page
    abrir_projeto(janela)
    with janela.api._banco.conexao() as c:
        c.executemany("INSERT INTO pocos (id, lat, lon, campo) VALUES (?, ?, ?, 'CAMPO')",
                      [("1-LS-1-RN", LAT + 0.0009 * 100, LON + 0.003), ("1-LS-2-RN", LAT + 0.0009 * 400, LON), ("1-LS-3-RN", LAT, LON + 1)])
    nt, ns = 600, 1000
    r = np.random.default_rng(2)
    a, t = r.normal(size=(nt, ns)) * 40, np.arange(ns)
    for k in range(nt):
        for t0, amp in ((150, 300), (320, -400), (480, 500), (700, 350)):
            c0 = t0 + 40 * np.sin(k / 90) + (45 if k > 330 and t0 > 200 else 0)
            u = (np.pi * 0.05 * (t - c0)) ** 2
            a[k] += amp * (1 - 2 * u) * np.exp(-u)
    arq = gerar(tmp_path / "linha_teste.sgy", a)
    janela.api._janela.create_file_dialog = lambda tipo, **kw: (arq,)
    ir(p, "mapa")
    p.click("#ls-abrir")
    janela.esperar("ls.figura && ls.imagem")
    assert "600 traços" in p.text_content(".ls-resumo") and p.input_value("#ls-fuso") == "24" and p.input_value("#ls-datum") == "sad69"
    p.select_option("#ls-datum", "sirgas")
    p.click("text=Pôr no mapa e achar os poços")
    janela.esperar("document.getElementById('ls-pocos').textContent.includes('2 poço(s) perto')")
    assert "1-LS-1-RN (traço 101" in p.text_content("#ls-pocos")
    foto(janela, "sismica")
    p.select_option("#ls-cores", "cores")
    # arrastar aproxima
    c = p.locator("#ls-tela").bounding_box()
    p.mouse.move(c["x"] + c["width"] * 0.4, c["y"] + c["height"] * 0.3)
    p.mouse.down()
    p.mouse.move(c["x"] + c["width"] * 0.7, c["y"] + c["height"] * 0.7, steps=4)
    p.mouse.up()
    janela.esperar("ls.figura.traco0 > 150 && ls.figura.traco1 < 480 && ls.figura.t0 > 300")
    foto(janela, "sismica_perto")
    p.click("text=Salvar a figura")
    janela.esperar("document.getElementById('status').textContent.includes('Figura salva')")
    p.click("text=Ver no mapa")
    janela.esperar("ls.camada && mapa.hasLayer(ls.camada)")
    assert p.is_visible("#ls-ver") and p.evaluate("fontesImagem({}, () => true).some((t) => t.includes('linha_teste.sgy'))")
    p.click("#ls-ver-de-novo")
    janela.esperar("document.getElementById('ls-tela') && ls.figura.traco0 > 150")
    assert not janela.erros_js, janela.erros_js
