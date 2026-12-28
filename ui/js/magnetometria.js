// SIAPP — magnetometria aérea em cores, sobre o Mapa. É uma imagem pronta do SGB, buscada da internet pedaço por pedaço: ela não
// traz os valores (nT) nem a escala das cores.
"use strict";

const MG_URL = "https://geoportal.sgb.gov.br/server/rest/services/Mapas_Tern_Mag_MIL1/MapServer/export";
const MG_LIMITES = [[-33.01, -69.22], [4.68, -31.33]];         // extensão da camada no SGB
const MG_LADO = 512;
const mg = { camada: null, avisou: false };

// Endereço da imagem de uma caixa em metros (Web Mercator).
function urlMagnetometria(x0, y0, x1, y1, larg, alt) {
  return `${MG_URL}?${new URLSearchParams({ bbox: [x0, y0, x1, y1].map((v) => v.toFixed(2)).join(","), bboxSR: "3857", imageSR: "3857",
    size: `${larg},${alt}`, layers: "show:1", format: "png24", f: "image" })}`;
}

// Onde não há levantamento a imagem vem branca: vira transparente.
function tirarBranco(tela) {
  const g = tela.getContext("2d"), im = g.getImageData(0, 0, tela.width, tela.height), d = im.data;
  for (let i = 0; i < d.length; i += 4) if (d[i] > 249 && d[i + 1] > 249 && d[i + 2] > 249) d[i + 3] = 0;
  g.putImageData(im, 0, 0);
}

function criarMagnetometria() {
  const Camada = L.GridLayer.extend({
    createTile(c, pronto) {
      const tela = L.DomUtil.create("canvas");
      tela.width = tela.height = MG_LADO;
      const m = 2 * Math.PI * 6378137, passo = m * MG_LADO / (256 * 2 ** c.z);
      const x = c.x * passo - m / 2, y = m / 2 - c.y * passo;
      carregarTile(urlMagnetometria(x, y - passo, x + passo, y, MG_LADO, MG_LADO)).then((img) => {
        if (!img) { pronto(new Error("sem resposta"), tela); return; }
        tela.getContext("2d").drawImage(img, 0, 0);
        tirarBranco(tela);
        pronto(null, tela);
      });
      return tela;
    },
  });
  const camada = new Camada({ tileSize: MG_LADO, bounds: MG_LIMITES, minZoom: 4, maxNativeZoom: 10, zIndex: 50, updateWhenZooming: false,
    updateWhenIdle: true, keepBuffer: 1, opacity: Number($("mg-forca").value) / 100, attribution: "Magnetometria: SGB" });
  camada.on("tileerror", () => {
    if (mg.avisou) return;
    mg.avisou = true;
    status("O SGB não mandou parte da magnetometria. Confira a internet e ligue a camada de novo.", "erro");
  });
  return camada;
}

function ligarMagnetometriaNoMapa(ligada) {
  if (ligada && !mapa) { $("mg-ligar").checked = false; status("Abra o projeto primeiro (Início).", "erro"); return; }
  $("mg-opcoes").hidden = !ligada;
  mg.avisou = false;
  if (mg.camada) { mapa.removeLayer(mg.camada); mg.camada = null; }
  if (ligada) { mg.camada = criarMagnetometria().addTo(mapa); $("mapa-vazio").hidden = true; }
}

// Na imagem do mapa: a mesma camada, pedida de uma vez para a área toda.
async function desenharMagnetometria(g, W, H, zt, origemNO) {
  if (!mg.camada) return true;
  const o = mapa.project(origemNO, zt), m = 2 * Math.PI * 6378137, r = m / (256 * 2 ** zt);
  const f = Math.min(1, 2048 / Math.max(W, H)), x = o.x * r - m / 2, y = m / 2 - o.y * r;
  const img = await carregarTile(urlMagnetometria(x, y - H * r, x + W * r, y, Math.round(W * f), Math.round(H * f)));
  if (!img) return false;
  const tela = document.createElement("canvas");
  tela.width = img.width; tela.height = img.height;
  tela.getContext("2d").drawImage(img, 0, 0);
  tirarBranco(tela);
  g.save();
  g.globalAlpha = mg.camada.options.opacity;
  g.drawImage(tela, 0, 0, W, H);
  g.restore();
  return true;
}

function ligarMagnetometria() {
  ligar("mg-ligar", "onchange", () => ligarMagnetometriaNoMapa($("mg-ligar").checked));
  ligar("mg-forca", "oninput", () => mg.camada && mg.camada.setOpacity(Number($("mg-forca").value) / 100));
}
