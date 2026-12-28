"""Magnetometria em cores no Mapa: os pedidos ao SGB, o branco que vira transparente e a imagem do mapa. Figura inventada."""
import math
from urllib.parse import parse_qs, urlparse

import pytest

pytestmark = pytest.mark.interface


def _figura():
    """512 × 512: a metade de cima branca (sem levantamento), a de baixo vermelha."""
    import fitz
    d = fitz.open()
    pg = d.new_page(width=512, height=512)
    pg.draw_rect(fitz.Rect(0, 256, 512, 512), color=(1, 0, 0), fill=(1, 0, 0), width=0)
    return pg.get_pixmap().tobytes("png")


def test_magnetometria_em_cores(janela):
    from interface_util import foto
    from test_interface import abrir_projeto, ir
    p, pedidos, corpo, no_ar = janela.page, [], _figura(), [True]

    def responder(rota):
        pedidos.append(rota.request.url)
        if no_ar[0]:
            rota.fulfill(status=200, content_type="image/png", headers={"Access-Control-Allow-Origin": "*"}, body=corpo)
        else:
            rota.abort()
    p.route("https://geoportal.sgb.gov.br/**", responder)
    abrir_projeto(janela)
    ir(p, "mapa")
    assert not pedidos and p.is_hidden("#mg-opcoes")                         # nada vai ao SGB sem a pessoa ligar
    p.evaluate("mapa.setView([-5.4, -37], 8, { animate: false })")
    p.check("#mg-ligar")
    janela.esperar("document.querySelectorAll('#mapa canvas.leaflet-tile-loaded').length > 2")
    for u in pedidos:
        q = parse_qs(urlparse(u).query)
        x0, y0, x1, y1 = map(float, q["bbox"][0].split(","))
        assert q["layers"] == ["show:1"] and x1 - x0 == pytest.approx(y1 - y0, abs=0.1)
        assert x1 - x0 == pytest.approx(2 * math.pi * 6378137 / 2 ** 8 * 2, abs=0.1)      # 512 pontos no zoom 8
    # um dos pedaços cobre o ponto do meio da tela, na coordenada certa
    xc, yc = p.evaluate("(() => { const c = L.CRS.EPSG3857.project(mapa.getCenter()); return [c.x, c.y]; })()")
    caixas = [list(map(float, parse_qs(urlparse(u).query)["bbox"][0].split(","))) for u in pedidos]
    assert sum(a <= xc < c and b <= yc < d for a, b, c, d in caixas) == 1
    ponto = "(y) => [...document.querySelector('#mapa canvas.leaflet-tile-loaded').getContext('2d').getImageData(100, y, 1, 1).data]"
    assert p.evaluate(ponto, 100)[3] == 0 and p.evaluate(ponto, 400) == [255, 0, 0, 255]
    p.evaluate("(() => { const f = document.getElementById('mg-forca'); f.value = 30; f.oninput(); })()")
    assert p.evaluate("mg.camada.options.opacity") == 0.3
    p.locator("#mg-ligar").scroll_into_view_if_needed()
    foto(janela, "magnetometria")
    r = p.evaluate("imagemDoMapa({ escala: 1 }).then((r) => [r.url.length, r.base.semMagnetometria])")
    assert r[0] > 1000 and r[1] is False
    assert p.evaluate("fontesImagem({}, () => true).some((t) => t.includes('sem escala de valores'))")
    no_ar[0] = False
    p.evaluate("mapa.setView([-9, -38], 8, { animate: false })")             # outro lugar: nada guardado pelo navegador
    assert p.evaluate("imagemDoMapa({ escala: 1 }).then((r) => r.base.semMagnetometria)")
    p.uncheck("#mg-ligar")
    p.check("#mg-ligar")
    janela.esperar("document.getElementById('status').textContent.includes('não mandou parte da magnetometria')")
    p.uncheck("#mg-ligar")
    assert p.evaluate("mg.camada === null") and p.is_hidden("#mg-opcoes")
