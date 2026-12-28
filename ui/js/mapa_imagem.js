// SIAPP — aba Mapa: imagem do mapa (2.0). Redesenha num canvas o que está na tela (base de ruas ou satélite, camadas,
// poços, destaques e nomes) com título, norte, escala, coordenadas na borda, legenda e fontes, e grava um PNG na pasta
// do projeto. Também exporta os poços visíveis para o Google Earth (KML).
"use strict";

const FONTE_IMG = "Segoe UI, Arial, sans-serif";
const TINTA_IMG = "#1c2227";
const SUAVE_IMG = "#5f6b73";

function carregarTile(url, ms = 10000) {
  return new Promise((ok) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    const fim = setTimeout(() => { img.src = ""; ok(null); }, ms);
    img.onload = () => { clearTimeout(fim); ok(img); };
    img.onerror = () => { clearTimeout(fim); ok(null); };
    img.src = url;
  });
}

// A base que está ligada (ruas ou satélite), na escala da imagem: no dobro, os tiles vêm do zoom seguinte (nítidos).
async function desenharBase(g, W, H, zt, origemNO) {
  const base = basesMapa && (mapa.hasLayer(basesMapa.satelite) ? basesMapa.satelite : basesMapa.ruas);
  if (!base) return { base: null, faltaram: 0 };
  const tz = Math.min(zt, base.options.maxZoom || 18);
  const f = 2 ** (zt - tz);
  const o = mapa.project(origemNO, tz);
  const x0 = Math.floor(o.x / 256), x1 = Math.floor((o.x + W / f) / 256);
  const y0 = Math.floor(o.y / 256), y1 = Math.floor((o.y + H / f) / 256);
  const n = 2 ** tz;
  const pedidos = [];
  for (let tx = x0; tx <= x1; tx++) {
    for (let ty = y0; ty <= y1; ty++) {
      if (ty < 0 || ty >= n) continue;
      const url = L.Util.template(base._url, { x: ((tx % n) + n) % n, y: ty, z: tz, s: "a", r: "" });
      pedidos.push(carregarTile(url).then((img) => ({ img, tx, ty })));
    }
  }
  let faltaram = 0;
  for (const { img, tx, ty } of await Promise.all(pedidos)) {
    if (!img) { faltaram++; continue; }
    g.drawImage(img, (tx * 256 - o.x) * f, (ty * 256 - o.y) * f, 256 * f, 256 * f);
  }
  const nome = faltaram === pedidos.length ? null : base === basesMapa.satelite ? "satelite" : "ruas";
  return { base: nome, faltaram, total: pedidos.length };
}

function caminhoAneis(g, aneis, px, fechar) {
  for (const anel of aneis) {
    anel.forEach((ll, k) => { const p = px(ll); if (k) g.lineTo(p.x, p.y); else g.moveTo(p.x, p.y); });
    if (fechar) g.closePath();
  }
}

// Aplaina os latlngs de um Polyline/Polygon do Leaflet (simples, com buracos ou multi) em uma lista de anéis.
function aneisDe(lls) {
  if (!lls.length) return [];
  if (lls[0] instanceof L.LatLng) return [lls];
  return lls.flatMap((x) => aneisDe(x));
}

function desenharCamadaLeaflet(g, camada, px, s, dentro) {
  if (camada instanceof L.Marker) {                         // o pino de uma marcação
    if (!camada.options.marcaCor || !dentro(camada.getLatLng())) return;
    const p = px(camada.getLatLng());
    g.save(); g.translate(p.x - 13 * s, p.y - 35 * s); g.scale(s, s);
    const c = new Path2D("M13 35C9 25 2 21 2 13a11 11 0 0 1 22 0c0 8-7 12-11 22Z");
    g.fillStyle = camada.options.marcaCor; g.fill(c); g.strokeStyle = "#fff"; g.lineWidth = 2; g.stroke(c);
    g.restore();
    return;
  }
  if (camada instanceof L.CircleMarker) {
    const ll = camada.getLatLng();
    if (!dentro(ll)) return;
    const o = camada.options, p = px(ll);
    g.beginPath();
    g.arc(p.x, p.y, (o.radius || 4) * s, 0, 2 * Math.PI);
    if (o.fill !== false) { g.globalAlpha = o.fillOpacity ?? 0.2; g.fillStyle = o.fillColor || o.color; g.fill(); }
    if (o.stroke !== false && o.weight) {
      g.globalAlpha = o.opacity ?? 1; g.strokeStyle = o.color; g.lineWidth = o.weight * s; g.stroke();
    }
    g.globalAlpha = 1;
    return;
  }
  if (camada instanceof L.Polyline) {
    const o = camada.options;
    const poli = camada instanceof L.Polygon;
    g.beginPath();
    caminhoAneis(g, aneisDe(camada.getLatLngs()), px, poli);
    if (poli && o.fill !== false && (o.fillOpacity ?? 0.2) > 0) {
      g.globalAlpha = o.fillOpacity ?? 0.2; g.fillStyle = o.fillColor || o.color; g.fill("evenodd");
    }
    if (o.stroke !== false) {
      g.globalAlpha = o.opacity ?? 1; g.strokeStyle = o.color; g.lineWidth = (o.weight ?? 3) * s;
      g.lineJoin = "round"; g.lineCap = "round";
      g.setLineDash(o.dashArray ? String(o.dashArray).split(/[ ,]+/).map((v) => Number(v) * s) : []);
      g.stroke();
      g.setLineDash([]);
    }
    g.globalAlpha = 1;
    return;
  }
  if (camada.eachLayer) camada.eachLayer((l) => desenharCamadaLeaflet(g, l, px, s, dentro));
}

function textoComContorno(g, t, x, y, s) {
  g.font = `600 ${11 * s}px ${FONTE_IMG}`;
  g.textBaseline = "middle";
  g.lineJoin = "round";
  g.lineWidth = 3 * s; g.strokeStyle = "rgba(0,0,0,.85)"; g.strokeText(t, x, y);
  g.fillStyle = "#fff"; g.fillText(t, x, y);
}

function rotuloCaixa(g, t, x, y, s) {
  g.font = `600 ${11 * s}px ${FONTE_IMG}`;
  g.textBaseline = "middle";
  const w = g.measureText(t).width + 10 * s, h = 17 * s;
  g.fillStyle = "rgba(255,255,255,.95)"; g.strokeStyle = "rgba(0,0,0,.35)"; g.lineWidth = 1;
  g.beginPath(); g.rect(x, y - h / 2, w, h); g.fill(); g.stroke();
  g.fillStyle = TINTA_IMG; g.fillText(t, x + 5 * s, y);
}

function passoBonito(alvo, lista) {
  return lista.reduce((m, v) => (Math.abs(Math.log(v / alvo)) < Math.abs(Math.log(m / alvo)) ? v : m), lista[0]);
}

function grauMin(v, pos, neg) {
  const a = Math.abs(v);
  let gr = Math.floor(a), mi = Math.round((a - gr) * 60 * 10) / 10;
  if (mi >= 60) { gr += 1; mi = 0; }
  const m = Number.isInteger(mi) ? String(mi).padStart(2, "0") : mi.toFixed(1).padStart(4, "0").replace(".", ",");
  return `${gr}°${m}′ ${v >= 0 ? pos : neg}`;
}

// Marcas de latitude e longitude na borda (na Mercator, x só depende da longitude e y só da latitude).
function desenharCoordenadas(g, W, H, s, ll, px) {
  const PASSOS = [1 / 60, 2 / 60, 5 / 60, 10 / 60, 15 / 60, 0.5, 1, 2, 5, 10];
  const no = ll(0, 0), se = ll(W, H);
  const pLon = passoBonito((se.lng - no.lng) / 4, PASSOS), pLat = passoBonito((no.lat - se.lat) / 4, PASSOS);
  const faixa = 16 * s;
  g.fillStyle = "rgba(255,255,255,.82)";
  g.fillRect(0, 0, W, faixa); g.fillRect(0, faixa, faixa, H - faixa);
  g.strokeStyle = TINTA_IMG; g.fillStyle = TINTA_IMG; g.lineWidth = Math.max(1, s * 0.8);
  g.font = `${10 * s}px ${FONTE_IMG}`; g.textBaseline = "middle"; g.textAlign = "center";
  for (let k = Math.ceil(no.lng / pLon); k * pLon <= se.lng; k++) {
    const v = k * pLon, x = px([no.lat, v]).x;
    if (x < faixa + 30 * s || x > W - 30 * s) continue;
    g.beginPath(); g.moveTo(x, faixa); g.lineTo(x, faixa + 5 * s); g.stroke();
    g.fillText(grauMin(v, "L", "O"), x, faixa / 2);
  }
  for (let k = Math.ceil(se.lat / pLat); k * pLat <= no.lat; k++) {
    const v = k * pLat, y = px([v, no.lng]).y;
    if (y < faixa + 30 * s || y > H - 30 * s) continue;
    g.beginPath(); g.moveTo(faixa, y); g.lineTo(faixa + 5 * s, y); g.stroke();
    g.save(); g.translate(faixa / 2, y); g.rotate(-Math.PI / 2); g.fillText(grauMin(v, "N", "S"), 0, 0); g.restore();
  }
}

function desenharNorte(g, W, s) {
  const x = W - 26 * s, y = 26 * s;
  g.fillStyle = "rgba(255,255,255,.9)"; g.strokeStyle = "rgba(0,0,0,.25)"; g.lineWidth = 1;
  g.beginPath(); g.rect(x - 16 * s, y - 16 * s, 32 * s, 44 * s); g.fill(); g.stroke();
  g.fillStyle = TINTA_IMG; g.font = `700 ${11 * s}px ${FONTE_IMG}`; g.textAlign = "center"; g.textBaseline = "middle";
  g.fillText("N", x, y - 7 * s);
  g.beginPath(); g.moveTo(x, y); g.lineTo(x + 7 * s, y + 23 * s); g.lineTo(x, y + 17 * s); g.closePath(); g.fill();
  g.fillStyle = "#9aa3a8";
  g.beginPath(); g.moveTo(x, y); g.lineTo(x - 7 * s, y + 23 * s); g.lineTo(x, y + 17 * s); g.closePath(); g.fill();
}

function desenharEscala(g, H, s, metrosPorPx) {
  const alvo = 120 * s * metrosPorPx;
  const NICE = [10, 20, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000, 20000, 25000, 50000, 100000, 200000, 500000];
  const m = NICE.filter((v) => v <= alvo).pop() || NICE[0];
  const w = m / metrosPorPx;
  const x = 24 * s, y = H - 20 * s;
  g.fillStyle = "rgba(255,255,255,.85)";
  g.fillRect(x - 6 * s, y - 20 * s, w + 12 * s + 40 * s, 28 * s);
  g.fillStyle = TINTA_IMG;
  g.fillRect(x, y - 4 * s, w / 2, 5 * s);
  g.strokeStyle = TINTA_IMG; g.lineWidth = Math.max(1, s);
  g.strokeRect(x, y - 4 * s, w, 5 * s);
  g.font = `${10 * s}px ${FONTE_IMG}`; g.textBaseline = "bottom";
  const rot = (v) => (m >= 1000 ? `${numero(v / 1000, 1)} km` : `${numero(v, 0)} m`);
  g.textAlign = "left"; g.fillText("0", x - 2 * s, y - 6 * s);
  g.textAlign = "center"; g.fillText(rot(m / 2), x + w / 2, y - 6 * s);
  g.textAlign = "left"; g.fillText(rot(m), x + w - 4 * s, y - 6 * s);
}

// Itens da legenda: as cores dos poços (as classes à vista no modo escolhido) e as camadas ligadas.
// Só entram as cores que aparecem na imagem (poços dentro da área).
const camadaRestrita = (id) => Boolean((camadaDe(id).baixada || {}).restrito);

// O que está no mapa e foi marcado como dado restrito.
function restritosNoMapa() {
  const camadas = Object.keys(sig.camadas).filter((id) => mapa.hasLayer(sig.camadas[id]) && camadaRestrita(id)).map((id) => camadaDe(id).nome);
  const marcas = mk.lista.filter((m) => m.restrito && mk.desenhos.has(m.id)).map((m) => m.nome);
  return [...camadas, ...marcas];
}

// A linha ou área aparece na imagem? (a caixa dela cruza a da imagem)
const tocaImagem = (d, dentro) => dentro.caixa.intersects(d.getBounds());

function itensLegendaImagem(dentro, semRestritos = false) {
  const itens = [];
  const modo = modoCor();
  const vistos = mapa.hasLayer(camadaPocos) ? pocosMapa.filter((p) => pocoVisivel(p) && dentro([p.lat, p.lon])) : [];
  if (vistos.length) {
    if (modo === "neutra") itens.push({ tipo: "ponto", cor: CORES.reate, nome: "poços (cadastro da ANP)" });
    else {
      const presentes = new Set(vistos.map(categoriaPoco));
      for (const [cl, nome, cor] of MODOS_COR[modo].classes) {
        if (presentes.has(cl)) itens.push({ tipo: "ponto", cor, nome });
      }
    }
  }
  if (destaques.size) itens.push({ tipo: "ponto", cor: [...destaques.values()][0].cor, nome: "poços destacados", borda: true });
  if (mk.camada && mk.camada.getLayers().length) {
    for (const m of mk.lista) {
      if (!mk.desenhos.has(m.id) || (m.restrito && semRestritos)) continue;
      const [x, y] = m.geometry.type === "Point" ? m.geometry.coordinates : [null, null];
      if (x !== null ? !dentro([y, x]) : !tocaImagem(mk.desenhos.get(m.id), dentro)) continue;
      itens.push({ tipo: { Point: "ponto", LineString: "linha", Polygon: "poligono" }[m.geometry.type], cor: m.cor, nome: m.nome, traco: m.geometry.type === "LineString" });
    }
  }
  for (const [id, camada] of Object.entries(sig.camadas)) {
    if (!mapa.hasLayer(camada) || (semRestritos && camadaRestrita(id))) continue;
    const c = (ext.camadas || []).find((x) => x.id === id) || { nome: id, tipo: "linha" };
    const e = estiloCamada(id), lim = (sig.faixas[id] || {}).lim;
    if (lim) {
      CORES_FAIXA.forEach((cor, i) => itens.push({ tipo: "ponto", cor, nome: `${textoFaixa(lim, i)} ${e.unidade}` }));
      continue;
    }
    itens.push({ tipo: c.tipo === "misto" ? "linha" : c.tipo, cor: e.cor, nome: c.nome, traco: e.traco });
  }
  return itens;
}

function fontesImagem(infoBase, dentro, semRestritos = false) {
  const f = [];
  if (mapa.hasLayer(camadaPocos) && pocosMapa.some((p) => pocoVisivel(p) && dentro([p.lat, p.lon]))) {
    f.push("Poços: cadastro de poços da ANP");
  }
  for (const id of Object.keys(sig.camadas)) {
    const c = (ext.camadas || []).find((x) => x.id === id);
    if (id === TG_ID) f.push(`Temperatura: AGP dos poços (ANP, REATE), com o terreno a ${numero(tg.dados.superficie, 1)} °C; cores pelos pontos ` +
                             (sig.faixas[id].vista ? "à vista" : "de todas as bacias"));
    if (id === RG_ID) f.push(`${rg.mapa.rotulo} da ${rg.mapa.nome}: geoquímica da bacia e topos dos poços (ANP, REATE)`);
    if (!c || (semRestritos && camadaRestrita(id))) continue;
    f.push(c.fonte === "Minhas" ? `${c.nome}: arquivo do usuário` : `${c.nome}: ${(ext.fontes || {})[c.fonte] || c.fonte}`);
    if (sig.faixas[id]) f.push(`Cores de ${c.nome}: divididas ${sig.faixas[id].vista ? "pelos pontos à vista no mapa" : "pelos pontos do Brasil inteiro"}`);
  }
  if (ls.camada) f.push(`Linha sísmica (roxo): ${ls.info.nome}`);
  if (rs.camada) f.push(`Linhas do levantamento ${rs.noMapa.nome} (verde, não baixada; laranja, já baixada): REATE/ANP`);
  if (mg.camada && !infoBase.semMagnetometria) f.push("Magnetometria aérea: SGB; figura em cores, sem escala de valores");
  if (mk.lista.some((m) => mk.desenhos.has(m.id) && !(semRestritos && m.restrito))) f.push("Marcações: feitas pelo usuário");
  if (infoBase.base === "satelite") f.push("Imagem de satélite: © Esri, Maxar, Earthstar Geographics");
  else if (infoBase.base === "ruas") f.push("Base: © colaboradores do OpenStreetMap");
  return f;
}

// Quebra um texto em linhas que cabem em `largura`.
function quebrar(g, texto, largura) {
  const linhas = [];
  let atual = "";
  for (const p of texto.split(" ")) {
    const t = atual ? atual + " " + p : p;
    if (g.measureText(t).width > largura && atual) { linhas.push(atual); atual = p; } else atual = t;
  }
  if (atual) linhas.push(atual);
  return linhas;
}

async function imagemDoMapa(op = {}) {
  const s = op.escala === 1 ? 1 : 2;
  const tam = mapa.getSize();
  const W = tam.x * s, H = tam.y * s;
  const z = Math.round(mapa.getZoom());
  const zt = z + (s === 2 ? 1 : 0);
  const origemNO = mapa.containerPointToLatLng([0, 0]);
  const o = mapa.project(origemNO, zt);
  const px = (ll) => mapa.project(ll, zt).subtract(o);
  const ll = (x, y) => mapa.unproject(o.add([x, y]), zt);
  const caixa = L.latLngBounds(ll(-20 * s, H + 20 * s), ll(W + 20 * s, -20 * s));
  const dentro = Object.assign((p) => caixa.contains(p), { caixa });
  const sem = Boolean(op.semRestritos);

  // 1. o mapa
  const cm = document.createElement("canvas");
  cm.width = W; cm.height = H;
  const g = cm.getContext("2d");
  g.fillStyle = "#e8e6e1"; g.fillRect(0, 0, W, H);
  let infoBase = await desenharBase(g, W, H, zt, origemNO);
  try { g.getImageData(0, 0, 1, 1); } catch (e) {            // algum tile sem permissão: sem a base
    g.fillStyle = "#e8e6e1"; g.fillRect(0, 0, W, H);
    infoBase = { base: null, faltaram: infoBase.total || 0, total: infoBase.total || 0 };
  }
  for (const [id, camada] of Object.entries(sig.camadas)) {
    if (mapa.hasLayer(camada) && !(sem && camadaRestrita(id))) desenharCamadaLeaflet(g, camada, px, s, dentro);
  }
  if (mapa.hasLayer(camadaPocos)) desenharCamadaLeaflet(g, camadaPocos, px, s, dentro);
  desenharCamadaLeaflet(g, camadaDestaques, px, s, dentro);
  if (rs.camada) desenharCamadaLeaflet(g, rs.camada, px, s, dentro);
  if (ls.camada) desenharCamadaLeaflet(g, ls.camada, px, s, dentro);
  if (linhaMapa.camada && mapa.hasLayer(linhaMapa.camada)) desenharCamadaLeaflet(g, linhaMapa.camada, px, s, dentro);
  const marcas = mk.lista.filter((m) => mk.desenhos.has(m.id) && !(sem && m.restrito));
  const ordem = { Polygon: 0, LineString: 1, Point: 2 };
  for (const m of [...marcas].sort((a, b) => ordem[a.geometry.type] - ordem[b.geometry.type])) {
    const d = mk.desenhos.get(m.id);
    desenharCamadaLeaflet(g, d, px, s, dentro);
    const c = d.getLatLng ? d.getLatLng() : d instanceof L.Polygon ? d.getBounds().getCenter() : null;
    if (c && dentro(c)) { const p = px(c); g.textAlign = "left"; textoComContorno(g, m.nome, p.x + 7 * s, p.y, s); }
  }
  camadaNomes.eachLayer((m) => {
    if (!m.nomeTexto || (sem && m.camadaSig && camadaRestrita(m.camadaSig))) return;
    const p = px(m.getLatLng());
    g.textAlign = "left"; textoComContorno(g, m.nomeTexto, p.x + 7 * s, p.y, s);
  });
  camadaDestaques.eachLayer((m) => {
    if (!m.nomeTexto || !dentro(m.getLatLng())) return;
    const p = px(m.getLatLng());
    g.textAlign = "left"; rotuloCaixa(g, m.nomeTexto, p.x + 12 * s, p.y, s);
  });
  if (op.coordenadas !== false) desenharCoordenadas(g, W, H, s, ll, px);
  desenharNorte(g, W, s);
  const c = mapa.getSize().divideBy(2);
  const metrosPorPx = mapa.distance(mapa.containerPointToLatLng(c), mapa.containerPointToLatLng(c.add([100, 0]))) / 100 / s;
  desenharEscala(g, H, s, metrosPorPx);

  infoBase.semMagnetometria = !(await desenharMagnetometria(g, W, H, zt, origemNO));

  // 2. a folha: título em cima, o mapa com moldura, legenda e fontes embaixo
  const margem = 16 * s;
  const titulo = (op.titulo || "").trim();
  const altTitulo = titulo ? 34 * s : 0;
  const rascunho = document.createElement("canvas").getContext("2d");
  const itens = op.legenda !== false ? itensLegendaImagem(dentro, sem) : [];
  const fontes = op.legenda !== false ? fontesImagem(infoBase, dentro, sem) : [];
  const nota = `${fontes.join(" · ")}${fontes.length ? " · " : ""}Coordenadas geográficas (WGS84/SIRGAS 2000) · ` +
               `${$("versao") ? "SIAPP " + $("versao").textContent.trim() : "SIAPP"} · ${new Date().toLocaleDateString("pt-BR")}`;
  rascunho.font = `${10 * s}px ${FONTE_IMG}`;
  const linhasNota = quebrar(rascunho, nota, W);
  // legenda em linhas
  rascunho.font = `${11 * s}px ${FONTE_IMG}`;
  const posLeg = [];
  let lx = 0, ly = 0;
  for (const it of itens) {
    const w = 22 * s + rascunho.measureText(it.nome).width + 16 * s;
    if (lx && lx + w > W) { lx = 0; ly += 18 * s; }
    posLeg.push([it, lx, ly]);
    lx += w;
  }
  const altLeg = itens.length ? ly + 18 * s + 8 * s : 0;
  const altNota = linhasNota.length * 14 * s;
  const LW = W + 2 * margem, LH = margem + altTitulo + H + 10 * s + altLeg + altNota + margem;
  const folha = document.createElement("canvas");
  folha.width = LW; folha.height = LH;
  const f = folha.getContext("2d");
  f.fillStyle = "#fff"; f.fillRect(0, 0, LW, LH);
  let y = margem;
  if (titulo) {
    f.fillStyle = TINTA_IMG; f.font = `700 ${17 * s}px ${FONTE_IMG}`; f.textBaseline = "middle"; f.textAlign = "left";
    f.fillText(titulo, margem, y + 12 * s);
    y += altTitulo;
  }
  f.drawImage(cm, margem, y);
  f.strokeStyle = TINTA_IMG; f.lineWidth = Math.max(1, s); f.strokeRect(margem, y, W, H);
  y += H + 10 * s;
  f.font = `${11 * s}px ${FONTE_IMG}`; f.textBaseline = "middle"; f.textAlign = "left";
  for (const [it, x0, y0] of posLeg) {
    const x = margem + x0, yy = y + y0 + 8 * s;
    f.strokeStyle = it.cor; f.fillStyle = it.cor;
    if (it.tipo === "ponto") {
      f.beginPath(); f.arc(x + 7 * s, yy, 5 * s, 0, 2 * Math.PI); f.fill();
      if (it.borda) { f.strokeStyle = TINTA_IMG; f.lineWidth = 1.5 * s; f.stroke(); }
    } else if (it.tipo === "poligono") {
      f.globalAlpha = 0.25; f.fillRect(x, yy - 5 * s, 15 * s, 10 * s); f.globalAlpha = 1;
      f.lineWidth = 1.5 * s; f.strokeRect(x, yy - 5 * s, 15 * s, 10 * s);
    } else {
      f.lineWidth = 2.5 * s; f.setLineDash(it.traco ? [5 * s, 3 * s] : []);
      f.beginPath(); f.moveTo(x, yy); f.lineTo(x + 16 * s, yy); f.stroke(); f.setLineDash([]);
    }
    f.fillStyle = TINTA_IMG; f.fillText(it.nome, x + 22 * s, yy);
  }
  y += altLeg;
  f.fillStyle = SUAVE_IMG; f.font = `${10 * s}px ${FONTE_IMG}`; f.textBaseline = "top";
  linhasNota.forEach((t, k) => f.fillText(t, margem, y + k * 14 * s));
  return { url: folha.toDataURL("image/png"), largura: LW, altura: LH, base: infoBase };
}

// Com dado restrito no mapa, a pessoa decide antes se ele entra na imagem.
function salvarImagemMapa() {
  if (!mapa) return;
  const restritos = restritosNoMapa();
  if (!restritos.length) return gravarImagemMapa(false);
  const corpo = el("div");
  corpo.append(el("p", "", `O mapa mostra dado restrito: ${restritos.slice(0, 5).join(", ")}${restritos.length > 5 ? "…" : ""}.`),
               el("p", "ajuda", "Uma imagem é fácil de repassar. Confira se você pode divulgar."));
  const ir = (sem) => () => { fecharDialogo(); gravarImagemMapa(sem); };
  abrirDialogo("Incluir dado restrito na imagem?", corpo, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo("Incluir", "btn secundario", ir(false)), botaoDialogo("Salvar sem ele", "btn", ir(true))]);
}

async function gravarImagemMapa(semRestritos) {
  const botao = $("mi-salvar");
  botao.disabled = true;
  status("Montando a imagem do mapa…", "trab");
  let img;
  try {
    img = await imagemDoMapa({ titulo: $("mi-titulo").value, escala: Number($("mi-escala").value),
                               legenda: $("mi-legenda").checked, coordenadas: $("mi-coord").checked, semRestritos });
  } finally { botao.disabled = false; }
  const r = await chamar(botao, "mapa_salvar_png", img.url, $("mi-titulo").value);
  if (!r.ok) return;
  const box = limpar($("mi-resultado"));
  const fig = document.createElement("img");
  fig.src = img.url; fig.alt = "Imagem do mapa salva"; fig.className = "mi-previa";
  const abrir = el("button", "link", r.arquivo);
  abrir.type = "button";
  abrir.onclick = () => chamar(abrir, "mapa_abrir_imagem", r.arquivo);
  box.append(fig, el("span", "ajuda", `${img.largura} × ${img.altura} px · `), abrir);
  const falta = (img.base.faltaram ? ` ${img.base.faltaram} de ${img.base.total} pedaço(s) do fundo não carregaram (sem internet?).` : "") +
    (mg.camada && img.base.semMagnetometria ? " A magnetometria não carregou e ficou fora da imagem." : "");
  status(`Imagem do mapa salva na pasta do projeto: ${r.arquivo}.${falta}`, falta ? "erro" : "ok");
}

// Os poços à vista no mapa (dentro da tela, com a cor de cada um) para abrir no Google Earth.
async function exportarPocosKml() {
  if (!mapa) return;
  const caixa = mapa.getBounds();
  const pocos = pocosMapa.filter((p) => pocoVisivel(p) && caixa.contains([p.lat, p.lon])).slice(0, 20000)
    .map((p) => ({ id: p.id, lat: p.lat, lon: p.lon, cor: corPoco(p), campo: p.campo || "", situacao: p.situacao || "",
                   classe: modoCor() === "neutra" ? "" : (MODOS_COR[modoCor()].classes.find((c) => c[0] === categoriaPoco(p)) || [])[1] || "" }));
  if (!pocos.length) { status("Nenhum poço à vista no mapa para exportar.", "erro"); return; }
  const r = await chamar($("mi-kml"), "mapa_exportar_kml", pocos, $("mi-titulo").value);
  if (r.ok) status(`${numero(r.pocos, 0)} poço(s) exportado(s) para o Google Earth: ${r.arquivo}`, "ok");
}

function ligarImagemMapa() {
  ligarMarcacoes();
  ligar("mi-salvar", "onclick", salvarImagemMapa);
  ligar("mi-kml", "onclick", exportarPocosKml);
  ligar("mi-pasta", "onclick", () => chamar($("mi-pasta"), "mapa_abrir_pasta"));
}
