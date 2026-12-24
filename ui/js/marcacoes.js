// SIAPP — aba Poços: suas marcações no mapa (2.0). Pontos, linhas e áreas com nome, tipo, cor e nota, guardados no projeto
// a cada mudança (motor/marcacoes.py). O desfazer vale enquanto o SIAPP está aberto.
"use strict";

const mk = { lista: [], tipos: {}, cores: {}, ocultas: new Set(), desfazer: [], sel: null, forma: null, pontos: [], camada: null,
             rotulos: null, alcas: null, tracado: null, desenhos: new Map(), pressionado: null };
const FORMAS_MK = { ponto: "Point", linha: "LineString", area: "Polygon" };
const MAX_ALCAS = 200;
const ll2 = ([x, y]) => [y, x];

async function carregarMarcacoes() {
  if (!projetoAberto) return;
  const r = await chamar(null, "marcacoes_listar");
  if (!r.ok) return;
  Object.assign(mk, { lista: r.marcacoes, tipos: r.tipos, cores: r.cores });
  desenharMarcacoes();
}

const marcacaoSel = () => mk.lista.find((m) => m.id === mk.sel) || null;

// ---------------------------------------------------------------- no mapa
function pinoSvg(cor, forte) {
  return `<svg viewBox="0 0 26 36" width="26" height="36" aria-hidden="true"><path d="M13 35C9 25 2 21 2 13a11 11 0 0 1 22 0c0 8-7 12-11 22Z" ` +
    `fill="${cor}" stroke="${forte ? "#1c2227" : "#fff"}" stroke-width="2"/></svg>`;
}

function desenharMarcacoes() {
  if (mapa && !mk.camada) {
    mk.camada = L.layerGroup().addTo(mapa);
    mk.rotulos = L.layerGroup().addTo(mapa);
    mk.alcas = L.layerGroup().addTo(mapa);
    mk.tracado = L.layerGroup().addTo(mapa);
  }
  if (mapa) {
    mk.camada.clearLayers(); mk.rotulos.clearLayers(); mk.desenhos.clear();
    const ordem = { Polygon: 0, LineString: 1, Point: 2 };
    for (const m of [...mk.lista].sort((a, b) => ordem[a.geometry.type] - ordem[b.geometry.type])) {
      if (!mk.ocultas.has(m.id)) desenharMarca(m);
    }
    desenharAlcas();
  }
  desenharListaMarcacoes();
}

function desenharMarca(m) {
  const g = m.geometry, sel = m.id === mk.sel;
  let d, onde;
  if (g.type === "Point") {
    onde = ll2(g.coordinates);
    d = L.marker(onde, { draggable: sel, title: m.nome, marcaCor: m.cor, zIndexOffset: sel ? 1000 : 500,
      icon: L.divIcon({ className: "mk-pino", html: pinoSvg(m.cor, sel), iconSize: [26, 36], iconAnchor: [13, 35] }) });
    d.on("dragend", () => {
      const p = d.getLatLng().wrap();
      guardarMarcacao({ ...m, geometry: { type: "Point", coordinates: [p.lng, p.lat] } }, "Marcação movida.");
    });
  } else if (g.type === "LineString") {
    d = L.polyline(g.coordinates.map(ll2), { color: m.cor, weight: sel ? 5 : 3, dashArray: "9 5" });
  } else {
    d = L.polygon(g.coordinates.map((a) => a.map(ll2)), { color: m.cor, weight: sel ? 4 : 2, fillColor: m.cor, fillOpacity: 0.18 });
    onde = d.getBounds().getCenter();
  }
  d.marcaId = m.id;
  if (g.type !== "Point") d.bindTooltip(escaparHtml(m.nome), { sticky: true });
  d.on("click", (e) => { L.DomEvent.stopPropagation(e); escolherMarcacao(m.id); });
  mk.camada.addLayer(d);
  mk.desenhos.set(m.id, d);
  if (onde) { onde = L.latLng(onde); mk.rotulos.addLayer(rotuloNome(onde.lat, onde.lng, m.nome)); }
}

// Os cantos da linha ou área escolhida, para arrastar.
function desenharAlcas() {
  mk.alcas.clearLayers();
  const m = marcacaoSel(), d = m && mk.desenhos.get(m.id);
  if (!d || m.geometry.type === "Point" || mk.forma) return;
  const poli = m.geometry.type === "Polygon";
  const pts = (poli ? m.geometry.coordinates[0].slice(0, -1) : m.geometry.coordinates).map((p) => p.slice(0, 2));
  if (pts.length > MAX_ALCAS) return;
  const buracos = poli ? m.geometry.coordinates.slice(1) : [];
  pts.forEach((p, i) => {
    const a = L.marker(ll2(p), { draggable: true, zIndexOffset: 1200, keyboard: false,
      icon: L.divIcon({ className: "mk-alca", iconSize: [14, 14] }) });
    a.on("drag", () => {
      const q = a.getLatLng();
      pts[i] = [q.lng, q.lat];
      d.setLatLngs(poli ? [pts.map(ll2), ...buracos.map((b) => b.map(ll2))] : pts.map(ll2));
    });
    a.on("dragend", () => guardarMarcacao({ ...m, geometry: { type: m.geometry.type,
      coordinates: poli ? [[...pts, pts[0]], ...buracos] : pts } }, "Canto movido."));
    mk.alcas.addLayer(a);
  });
}

// ---------------------------------------------------------------- lista na barra lateral
function desenharListaMarcacoes() {
  const box = limpar($("mk-lista"));
  for (const m of mk.lista) {
    const linha = el("div", "mk-item" + (m.id === mk.sel ? " ativo" : ""));
    const cb = el("input");
    cb.type = "checkbox";
    cb.checked = !mk.ocultas.has(m.id);
    cb.setAttribute("aria-label", `Mostrar ${m.nome} no mapa`);
    cb.onchange = () => {
      if (cb.checked) mk.ocultas.delete(m.id); else mk.ocultas.add(m.id);
      desenharMarcacoes();
    };
    const am = el("i", `cm-amostra ${{ Point: "ponto", Polygon: "poligono" }[m.geometry.type] || ""}`);
    am.style.borderColor = m.cor;
    const b = el("button", "mk-nome");
    b.type = "button";
    b.append(el("span", "", m.nome), el("small", "", m.tipo));
    b.onclick = () => { mk.ocultas.delete(m.id); escolherMarcacao(m.id, true); };
    linha.append(cb, am, b);
    if (m.restrito) linha.appendChild(el("span", "cm-restrito", "Restrito"));
    box.appendChild(linha);
  }
  $("mk-desfazer").disabled = !mk.desfazer.length;
  $("mk-exportar").disabled = !mk.lista.length;
  for (const b of document.querySelectorAll("#mk-formas button")) b.setAttribute("aria-pressed", String(b.dataset.forma === mk.forma));
}

// ---------------------------------------------------------------- criar, mudar, apagar, desfazer
async function guardarMarcacao(m, texto, anotar = true) {
  const antes = mk.lista.find((x) => x.id === m.id) || null;
  const r = await chamar(null, "marcacao_salvar", m);
  if (!r.ok) { desenharMarcacoes(); return null; }
  const nova = r.marcacao;
  if (antes) mk.lista[mk.lista.indexOf(antes)] = nova; else mk.lista.push(nova);
  if (anotar) mk.desfazer.push({ id: nova.id, antes });
  if (mk.desfazer.length > 100) mk.desfazer.shift();
  desenharMarcacoes();
  if (mk.sel === nova.id) desenharMedidasMarca(nova);
  if (texto) status(texto, "ok");
  return nova;
}

async function apagarMarcacao(id, anotar = true) {
  const m = mk.lista.find((x) => x.id === id);
  if (!m) return false;
  const r = await chamar(null, "marcacao_apagar", id);
  if (!r.ok) return false;
  mk.lista = mk.lista.filter((x) => x.id !== id);
  if (anotar) mk.desfazer.push({ id, antes: m });
  fecharPainelMarca();
  status("Marcação apagada. “Desfazer” traz de volta.", "ok");
  return true;
}

async function desfazerMarcacao() {
  const d = mk.desfazer.pop();
  if (!d) return;
  const feito = d.antes ? await guardarMarcacao(d.antes, null, false) : await apagarMarcacao(d.id, false);
  if (!feito) mk.desfazer.push(d);
  fecharPainelMarca();
  if (feito) status("Desfeito.", "ok");
}

// ---------------------------------------------------------------- desenhar
// Durante o desenho, os cliques são pegos antes do Leaflet: assim um poço ou uma área embaixo do cursor não atrapalha.
function comecarMarca(forma) {
  if (!projetoAberto) { status("Abra o projeto primeiro (Início).", "erro"); return; }
  if (mk.forma === forma) { cancelarMarca(); return; }
  criarMapa();
  if (!mapa) return;
  fecharLinhaMapa();
  mapa.closePopup();
  $("mapa-vazio").hidden = true;
  Object.assign(mk, { forma, pontos: [], sel: null });
  mapa.doubleClickZoom.disable();
  $("mapa").classList.add("desenhando");
  desenharMarcacoes();
  desenharTracadoMarca();
  mostrarPainelMarca();
}

function cancelarMarca() {
  Object.assign(mk, { forma: null, pontos: [] });
  if (mapa) mapa.doubleClickZoom.enable();
  $("mapa").classList.remove("desenhando");
  if (mk.tracado) mk.tracado.clearLayers();
  fecharPainelMarca();
}

const minimoMarca = () => ({ ponto: 1, linha: 2, area: 3 }[mk.forma]);

function desenharTracadoMarca(cursor = null) {
  mk.tracado.clearLayers();
  const pts = cursor ? [...mk.pontos, cursor] : mk.pontos;
  const estilo = { color: "#1c2227", weight: 2.5, dashArray: "4 4", interactive: false };
  if (mk.forma === "area" && pts.length > 2) mk.tracado.addLayer(L.polygon(pts, { ...estilo, fillOpacity: 0.08 }));
  else if (pts.length > 1) mk.tracado.addLayer(L.polyline(pts, estilo));
  for (const p of mk.pontos) mk.tracado.addLayer(L.circleMarker(p, { radius: 4, color: "#fff", weight: 1.5, fillColor: "#1c2227", fillOpacity: 1, interactive: false }));
}

function cliqueMarca(ev) {
  if (!mk.forma || ev.target.closest(".leaflet-control")) return;
  ev.stopImmediatePropagation();
  ev.preventDefault();
  const p = mk.pressionado;
  if (p && Math.hypot(ev.clientX - p[0], ev.clientY - p[1]) > 5) return;       // arrastou o mapa
  if (ev.detail > 1) return;                                                   // o segundo clique do duplo
  mk.pontos.push(mapa.mouseEventToLatLng(ev).wrap());
  if (mk.forma === "ponto") { concluirMarca(); return; }
  desenharTracadoMarca();
  mostrarPainelMarca();
}

async function concluirMarca() {
  if (!mk.forma || mk.pontos.length < minimoMarca()) return;
  const tipo = FORMAS_MK[mk.forma], pts = mk.pontos.map((p) => [p.lng, p.lat]);
  const m = { id: "", nome: { ponto: "Novo ponto", linha: "Nova linha", area: "Nova área" }[mk.forma], tipo: mk.tipos[tipo][0], cor: mk.cores[tipo],
              nota: "", geometry: { type: tipo, coordinates: tipo === "Point" ? pts[0] : tipo === "LineString" ? pts : [[...pts, pts[0]]] } };
  cancelarMarca();
  const nova = await guardarMarcacao(m, "Marcação criada e guardada no projeto.");
  if (nova) { escolherMarcacao(nova.id); $("mk-nome").select(); }
}

// ---------------------------------------------------------------- painel sobre o mapa
function escolherMarcacao(id, enquadrar = false) {
  fecharLinhaMapa();
  mk.sel = id;
  if (enquadrar) { criarMapa(); $("mapa-vazio").hidden = true; }
  desenharMarcacoes();
  mostrarPainelMarca();
  const d = mk.desenhos.get(id);
  if (!enquadrar || !d) return;
  if (d.getBounds) mapa.fitBounds(d.getBounds().pad(0.4), { maxZoom: 14 });
  else mapa.setView(d.getLatLng(), Math.max(mapa.getZoom(), 12));
}

function fecharPainelMarca() {
  mk.sel = null;
  $("mapa-marca").hidden = true;
  desenharMarcacoes();
}

function mostrarPainelMarca() {
  const m = marcacaoSel();
  $("mapa-marca").hidden = !m && !mk.forma;
  $("mk-desenho").hidden = !mk.forma;
  $("mk-dados").hidden = Boolean(mk.forma) || !m;
  if (mk.forma) {
    $("mk-titulo").textContent = { ponto: "Marcar um ponto", linha: "Marcar uma linha", area: "Marcar uma área" }[mk.forma];
    $("mk-instrucao").textContent = mk.forma === "ponto" ? "Clique no lugar do ponto. Esc cancela."
      : `Clique em cada ${mk.forma === "linha" ? "ponto da linha" : "canto da área"}. Dois cliques ou “Concluir” terminam. Esc cancela.`;
    $("mk-concluir").hidden = $("mk-voltar").hidden = mk.forma === "ponto";
    $("mk-concluir").disabled = mk.pontos.length < minimoMarca();
    $("mk-voltar").disabled = !mk.pontos.length;
    return;
  }
  if (!m) return;
  $("mk-titulo").textContent = "Marcação";
  $("mk-nome").value = m.nome;
  $("mk-cor").value = m.cor;
  $("mk-nota").value = m.nota;
  const sel = limpar($("mk-tipo"));
  for (const t of new Set([...mk.tipos[m.geometry.type], m.tipo])) sel.appendChild(new Option(t, t));
  sel.value = m.tipo;
  $("mk-restrito").hidden = !m.restrito;
  const ajuda = $("mk-mover");
  ajuda.textContent = m.geometry.type === "Point" ? "Arraste o ponto no mapa para mover."
    : (m.geometry.type === "Polygon" ? m.geometry.coordinates[0].length - 1 : m.geometry.coordinates.length) > MAX_ALCAS
      ? "O desenho tem pontos demais para arrastar um a um." : "Arraste os cantos no mapa para ajustar.";
  desenharMedidasMarca(m);
}

const grausMarca = (v, pos, neg) => `${Math.abs(v).toLocaleString("pt-BR", { minimumFractionDigits: 5, maximumFractionDigits: 5 })}° ${v < 0 ? neg : pos}`;
const kmMarca = (v) => (v < 1 ? `${numero(v * 1000, 0)} m` : `${numero(v, 2)} km`);

async function desenharMedidasMarca(m) {
  const box = limpar($("mk-medidas")), g = m.geometry;
  const mostrar = (pares) => { limpar(box).appendChild(marcarOrigens(tabelaPares(pares), "marcacao")); };
  if (g.type === "LineString") { mostrar([["Comprimento", kmMarca(m.km)]]); return; }
  const base = g.type === "Point" ? ["Coordenadas", `${grausMarca(g.coordinates[1], "N", "S")}, ${grausMarca(g.coordinates[0], "L", "O")}`]
    : ["Área", `${numero(m.km2, m.km2 < 1 ? 4 : 2)} km²`];
  mostrar([base]);
  const r = await chamar(null, "marcacao_pocos", g);
  if (!r.ok || mk.sel !== m.id || marcacaoSel() !== m) return;
  if (r.sem_cadastro) { box.appendChild(el("p", "ajuda", "Baixe o cadastro da ANP para ver os poços por perto.")); return; }
  if (g.type === "Point") { mostrar([base, ["Poço mais perto", `${r.perto}, a ${kmMarca(r.perto_km)}`]]); return; }
  mostrar([base, ["Poços dentro", r.dentro ? numero(r.dentro, 0) : "nenhum"]]);
  if (r.dentro) box.appendChild(el("p", "ajuda mk-pocos", r.nomes.join(", ") + (r.dentro > r.nomes.length ? "…" : "")));
}

async function mudarCampoMarca() {
  const m = marcacaoSel();
  if (!m) return;
  const novo = { ...m, nome: $("mk-nome").value, tipo: $("mk-tipo").value, cor: $("mk-cor").value, nota: $("mk-nota").value };
  if (["nome", "tipo", "cor", "nota"].some((k) => novo[k].trim() !== m[k])) await guardarMarcacao(novo, "Marcação guardada.");
}

// ---------------------------------------------------------------- copiar de uma camada e exportar
async function copiarParaMarcacoes(feicao, camada, nome) {
  const { type, coordinates } = feicao.geometry;
  const partes = type.startsWith("Multi") ? coordinates : [coordinates], simples = type.replace("Multi", "");
  if (!mk.tipos[simples] || partes.length > 20) { status("Este item tem partes demais para virar marcação.", "erro"); return; }
  mapa.closePopup();
  let ultima = null;
  for (const [i, c] of partes.entries()) {
    ultima = await guardarMarcacao({ id: "", nome: `${nome || camada.nome}${partes.length > 1 ? ` (${i + 1})` : ""}`, tipo: "Outro",
      cor: mk.cores[simples], nota: `Copiado de ${camada.nome}.`, restrito: Boolean(camada.restrito), geometry: { type: simples, coordinates: c } });
    if (!ultima) return;
  }
  escolherMarcacao(ultima.id);
  status("Copiado para as suas marcações. O arquivo importado não muda.", "ok");
}

const FORMATOS_MK = [["kml", "Google Earth (.kml)", "Com nomes, cores e notas."],
  ["shapefile", "Shapefile (.zip)", "Para QGIS e ArcGIS. Pontos, linhas e áreas em arquivos separados."],
  ["geojson", "GeoJSON", "Para QGIS e outros programas de mapa."],
  ["csv", "Tabela para o Excel (.csv)", "Coordenadas, comprimento e área, sem o desenho."]];

function dialogoExportarMarcacoes() {
  const corpo = el("div", "form-projeto");
  corpo.appendChild(el("p", "", `${mk.lista.length} marcação(ões) deste projeto. As camadas importadas não entram.`));
  for (const [id, nome, texto] of FORMATOS_MK) {
    const linha = el("label", "opcao copia-opcao"), c = el("input"), t = el("span");
    Object.assign(c, { type: "radio", name: "mk-formato", value: id, checked: id === "kml" });
    t.append(el("strong", "", nome), el("span", "ajuda", texto));
    linha.append(c, t);
    corpo.appendChild(linha);
  }
  const restritas = mk.lista.filter((m) => m.restrito).length;
  const inclui = el("input");
  inclui.type = "checkbox";
  inclui.id = "mk-com-restritas";
  if (restritas) {
    const l = el("label", "opcao copia-opcao aviso-restrito");
    l.append(inclui, el("span", "", `Incluir ${restritas} marcação(ões) copiada(s) de dado restrito`));
    corpo.appendChild(l);
  }
  abrirDialogo("Exportar marcações", corpo, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo("Exportar", "btn", async () => {
      const r = await chamar(null, "marcacoes_exportar", corpo.querySelector("input[name='mk-formato']:checked").value, inclui.checked);
      if (!r.ok) return;
      fecharDialogo();
      status(`${r.n} marcação(ões) exportada(s): ${r.arquivo}` + (r.restritas_fora ? ` · ${r.restritas_fora} de dado restrito ficaram de fora` : "") +
        (r.notas_cortadas ? ` · ${r.notas_cortadas} nota(s) longa(s) cortada(s): o shapefile só guarda 254 caracteres` : ""), "ok");
    })]);
}

function ligarMarcacoes() {
  for (const b of document.querySelectorAll("#mk-formas button")) b.onclick = () => comecarMarca(b.dataset.forma);
  ligar("mk-desfazer", "onclick", desfazerMarcacao);
  ligar("mk-exportar", "onclick", dialogoExportarMarcacoes);
  ligar("mk-fechar", "onclick", () => (mk.forma ? cancelarMarca() : fecharPainelMarca()));
  ligar("mk-pronto", "onclick", async () => { await mudarCampoMarca(); fecharPainelMarca(); });
  ligar("mk-apagar", "onclick", () => apagarMarcacao(mk.sel));
  ligar("mk-concluir", "onclick", concluirMarca);
  ligar("mk-voltar", "onclick", () => { mk.pontos.pop(); desenharTracadoMarca(); mostrarPainelMarca(); });
  for (const id of ["mk-nome", "mk-tipo", "mk-cor", "mk-nota"]) ligar(id, "onchange", mudarCampoMarca);
  const area = $("mapa");
  area.addEventListener("mousedown", (e) => { mk.pressionado = [e.clientX, e.clientY]; }, true);
  area.addEventListener("click", cliqueMarca, true);
  area.addEventListener("dblclick", (e) => {
    if (!mk.forma || e.target.closest(".leaflet-control")) return;
    e.stopImmediatePropagation();
    concluirMarca();
  }, true);
  area.addEventListener("mousemove", (e) => {
    if (mk.forma && mk.forma !== "ponto" && mk.pontos.length) desenharTracadoMarca(mapa.mouseEventToLatLng(e));
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && mk.forma) { e.stopPropagation(); cancelarMarca(); }
  }, true);
}
