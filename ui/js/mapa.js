// SIAPP — aba Mapa (mapa) (e o cadastro da ANP, em Dados): poços no mapa, filtros e ficha do poço.
"use strict";

let mapa = null;            // L.Map
let basesMapa = null;       // {ruas, satelite}: as duas bases (2.0: a imagem do mapa usa a que está ligada)
let camadaPocos = null;     // L.FeatureGroup com os marcadores
const marcadores = new Map();   // id → marcador, reaproveitado entre consultas (0.62)
let pocosMapa = [];         // [{id, lat, lon, ...}] da última consulta
let fichaAberta = null;

const CORES = { cad: "#9aa3a8", reate: "#0e5a62", baixado: "#c26a1b" };
const COR_SEM = "#b5bcc0";
// 1.8: os modos de "Cor dos poços". Cada um diz a classe de cada poço e a cor e o nome de cada classe; a legenda
// do mapa é montada daqui. `fraca`: a classe que fica com o marcador menor (o poço "sem nada" naquele critério).
const MODOS_COR = {
  neutra: { classes: [], classe: () => "" },
  pasta: { fraca: "cad", classe: (p) => (p.baixados ? "baixado" : p.reate ? "reate" : "cad"),
           classes: [["cad", "só no cadastro", CORES.cad], ["reate", "pasta no REATE", CORES.reate],
                     ["baixado", "arquivos baixados", CORES.baixado]] },
  acervo: { fraca: "nao", classe: (p) => p.acervo || "nao",
            classes: [["digital", "perfil digital", "#2f7d4f"], ["imagem", "só imagem", "#d08a1e"],
                      ["sem_perfil", "sem perfil", "#a3342b"], ["pendente", "falta conferir", "#8e7cc3"],
                      ["nao", "não levantado", CORES.cad]] },
  pronto: { fraca: "nada", classe: (p) => (p.pronto & 4 ? "bloco" : p.pronto & 1 ? "secao" : p.pronto & 2 ? "avaliacao" : "nada"),
            classes: [["bloco", "bloco 3D", "#5b3a8c", "AGP com topos e trajetória (dados direcionais)"],
                      ["secao", "seção", "#1f6fb2", "AGP com topos de formação"],
                      ["avaliacao", "avaliação", "#d9822b", "GR, densidade, neutrão e resistividade profunda no acervo"],
                      ["nada", "ainda não", COR_SEM]] },
  categoria: { fraca: "outros",
               classe: (p) => ({ 1: "pioneiro", 4: "pioneiro", 5: "pioneiro", 6: "pioneiro", 2: "estrat", 3: "extensao",
                                 7: "desenv", 8: "injecao" })[p.tipo] || "outros",
               classes: [["pioneiro", "pioneiro (1, 4, 5, 6)", "#1f6fb2"], ["estrat", "estratigráfico (2)", "#a3342b"],
                         ["extensao", "extensão (3)", "#6aa84f"], ["desenv", "desenvolvimento (7)", "#c26a1b"],
                         ["injecao", "injeção (8)", "#8e7cc3"], ["outros", "especial, outros ou sem", COR_SEM]] },
  situacao: { fraca: "sem", classe: (p) => p.situacao_grupo || "sem",
              classes: [["produzindo", "produzindo", "#2f7d4f"], ["injetando", "injetando", "#1f6fb2"],
                        ["fechado", "fechado", "#d08a1e"], ["abandonado", "abandonado ou arrasado", "#6b6b6b"],
                        ["outra", "outra", "#8e7cc3"], ["sem", "sem informação", COR_SEM]] },
  prof: { fraca: "sem",
          classe: (p) => (p.prof == null ? "sem" : p.prof < 1000 ? "p1" : p.prof < 2000 ? "p2" : p.prof < 3000 ? "p3" : "p4"),
          classes: [["p1", "até 1.000 m", "#c9e3ef"], ["p2", "1.000 a 2.000 m", "#86bcd6"],
                    ["p3", "2.000 a 3.000 m", "#3f8fb8"], ["p4", "mais de 3.000 m", "#0b4f78"],
                    ["sem", "sem informação", COR_SEM]] },
  decada: { fraca: "sem",
            classe: (p) => (!p.ano ? "sem" : p.ano < 1970 ? "d1" : p.ano < 1990 ? "d2" : p.ano < 2010 ? "d3" : "d4"),
            classes: [["d1", "antes de 1970", "#e3c07a"], ["d2", "1970 a 1989", "#c26a1b"],
                      ["d3", "1990 a 2009", "#8c3b1b"], ["d4", "2010 em diante", "#3d1d0f"],
                      ["sem", "sem data", COR_SEM]] },
};
// legenda clicável (Bloco 6 do teste da 0.29): classes escondidas em cada modo de cor
const legenda = { ocultas: {} };
const destaques = new Map();         // id → {cor, lat, lon, campo}
let camadaDestaques = null;
// 2.0: nomes escritos no mapa (poços e pontos das camadas que você importou). Só de perto e com um teto, para o
// mapa não travar com o cadastro inteiro.
let camadaNomes = null;
const ZOOM_NOMES = 12;
const MAX_NOMES = 600;
const rotulosSig = {};               // id da camada → [{lat, lon, nome}] (pontos com nome das suas camadas)

function criarMapa() {
  if (mapa || typeof L === "undefined") return;
  mapa = L.map("mapa", { preferCanvas: true, zoomControl: true }).setView([-8.5, -38.5], 6);
  const ruas = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18, attribution: "© colaboradores do OpenStreetMap" });
  const satelite = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
      maxZoom: 18, attribution: "Imagens © Esri, Maxar, Earthstar Geographics" });
  ruas.addTo(mapa);
  basesMapa = { ruas, satelite };
  mapa.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
  L.control.layers({ "Mapa": ruas, "Satélite": satelite }, null, { position: "topright" }).addTo(mapa);
  L.control.scale({ imperial: false }).addTo(mapa);
  adicionarBussola(mapa);
  // um só ouvinte para todos os poços (com ~30 mil marcadores, um por marcador pesava); o rótulo é criado na
  // primeira vez que o mouse passa (0.62)
  camadaPocos = L.featureGroup().addTo(mapa);
  camadaPocos.on("click", (e) => e.layer.pocoId && abrirFicha(e.layer.pocoId));
  camadaPocos.on("mouseover", (e) => {
    const m = e.layer;
    if (!m.pocoId || m.getTooltip()) return;
    m.bindTooltip(escaparHtml(`${m.pocoId}${m.campo ? " · " + m.campo : ""}`), { direction: "top" }).openTooltip();
  });
  camadaDestaques = L.layerGroup().addTo(mapa);
  camadaNomes = L.layerGroup().addTo(mapa);
  mapa.on("moveend", desenharNomes);
  mapa.on("moveend", () => recolorirFaixas());
  mapa.on("click", cliqueLinha);
  mapa.on("mousemove", moverLinha);
  desenharMarcacoes();
  mapa.on("dblclick", (ev) => { if (linhaMapa.desenhando) { L.DomEvent.stop(ev); concluirLinha(); } });
}

// 1.8: bússola (seta do norte) no canto do mapa. Os mapas do SIAPP são sempre com o norte para cima.
function adicionarBussola(m, posicao = "topright") {
  const Bussola = L.Control.extend({
    onAdd() {
      const d = L.DomUtil.create("div", "bussola");
      d.title = "Norte";
      d.setAttribute("aria-label", "Norte para cima");
      d.innerHTML = '<svg viewBox="0 0 28 40" width="28" height="40" aria-hidden="true">' +
        '<text x="14" y="10" text-anchor="middle" font-size="10" font-weight="700">N</text>' +
        '<path d="M14 13 L21 36 L14 30 Z" class="b-escura"/><path d="M14 13 L7 36 L14 30 Z" class="b-clara"/></svg>';
      return d;
    },
  });
  new Bussola({ position: posicao }).addTo(m);
}

async function carregarMapa() {
  if (!projetoAberto) {
    $("cad-info").textContent = "Abra o projeto primeiro (Início).";
    return;
  }
  criarMapa();
  setTimeout(() => mapa && mapa.invalidateSize(), 50);   // a aba estava oculta
  const r = await chamar(null, "cadastro_info");
  if (!r.ok) return;
  desenharCadastroInfo(r);
  preencherBacias(r.bacias);
  atualizarBaciaLevantamento();
  carregarLevantamento();
  if (r.cadastro) await consultarMapa(true);
}

// 2.0: o cadastro foi atualizado sem a pessoa pedir. O mapa mostra os dados novos sem sair do lugar.
async function cadastroMudouSozinho() {
  const primeiro = !$("mapa-vazio").hidden;
  if (primeiro) { carregarMapa(); return; }
  const r = await chamar(null, "cadastro_info");
  if (!r.ok) return;
  desenharCadastroInfo(r);
  consultarMapa(false);
}

function desenharCadastroInfo(r) {
  const c = r.cadastro;
  $("cad-info").textContent = c
    ? `${numero(c.pocos, 0)} poços, importado em ${dataCurta(c.importado_em)}. ` +
      (c.fonte === "anp:comunidade" ? "Dados da ANP, pela cópia mensal do SIAPP Comunidade. " : "") +
      "A ANP atualiza a tabela todo mês."
    : "Ainda não importado. Baixe a Tabela de Poços dos dados abertos da ANP.";
  $("mapa-vazio").hidden = Boolean(c || rs.camada || ls.camada || Object.keys(sig.camadas).length);
  $("btn-cadastro").textContent = c ? "Atualizar agora" : "Baixar o cadastro";
}

function preencherBacias(bacias) {
  const sel = $("f-bacia");
  const atual = sel.value;
  limpar(sel);
  sel.appendChild(new Option("todas", ""));
  for (const b of bacias) {
    const txt = `${b.bacia} (${numero(b.pocos, 0)}${b.no_reate ? ` · ${numero(b.no_reate, 0)} no REATE` : ""})`;
    sel.appendChild(new Option(txt, b.bacia));
  }
  // 1.8: todas as bacias por padrão; a escolhida pela pessoa fica
  sel.value = atual && bacias.some((x) => x.bacia === atual) ? atual : "";
}

function pilulasLigadas(id) {
  return [...document.querySelectorAll(`#${id} [aria-pressed="true"]`)].map((b) => b.dataset.v);
}

function mostrarMapa() { return pilulasLigadas("f-mostrar")[0] || "todos"; }

function filtrosMapa() {
  const mostrar = mostrarMapa();
  return {
    bacia: $("f-bacia").value, texto: $("f-texto").value.trim(), terra_mar: $("f-terra").value,
    tipo: $("f-tipo").value ? Number($("f-tipo").value) : null,
    so_reate: mostrar === "reate", so_baixados: mostrar === "baixados",
    acervo: $("f-acervo").value, familia: $("f-familia").value, situacao: $("f-situacao").value,
    prof_de: $("f-prof-de").value, prof_ate: $("f-prof-ate").value,
    ano_de: $("f-ano-de").value, ano_ate: $("f-ano-ate").value,
    prontos: pilulasLigadas("f-prontos"), so_dados: $("f-dados").checked,
  };
}

// "Mais filtros (n)": quantos dos filtros escondidos estão em uso
function contarMaisFiltros() {
  const n = ["f-terra", "f-tipo", "f-situacao", "f-acervo", "f-familia"].filter((id) => $(id).value).length +
            ($("f-prof-de").value || $("f-prof-ate").value ? 1 : 0) + ($("f-ano-de").value || $("f-ano-ate").value ? 1 : 0) +
            ($("f-dados").checked ? 1 : 0);
  $("f-mais").textContent = n ? `Mais filtros (${n})` : "Mais filtros";
  return n;
}

function abrirMaisFiltros(abrir) {
  $("f-mais-corpo").hidden = !abrir;
  $("f-mais").setAttribute("aria-expanded", String(abrir));
}

function limparFiltrosMapa() {
  $("f-texto").value = "";
  $("f-bacia").value = "";
  for (const id of ["f-terra", "f-tipo", "f-situacao", "f-acervo", "f-familia", "f-prof-de", "f-prof-ate", "f-ano-de", "f-ano-ate"]) {
    $(id).value = "";
  }
  $("f-dados").checked = false;
  for (const b of document.querySelectorAll("#f-prontos button")) b.setAttribute("aria-pressed", "false");
  legenda.ocultas = {};
  escolherMostrar("todos", false);
  contarMaisFiltros();
  consultarMapa(true);
}

// "Mostrar": uma opção por vez; "destacados" esconde os outros poços (como "Só os destacados")
function escolherMostrar(v, consultar = true) {
  const antes = mostrarMapa();
  for (const b of document.querySelectorAll("#f-mostrar button")) b.setAttribute("aria-pressed", String(b.dataset.v === v));
  soDestacados(v === "destacados");
  const precisa = (x) => x === "reate" || x === "baixados";
  if (consultar && (precisa(antes) || precisa(v))) consultarMapa();
  else atualizarResumoMapa();
}

let pedidoMapa = 0;
async function consultarMapa(enquadrar = false) {
  const meu = ++pedidoMapa;
  const r = await chamar(null, "pocos_mapa", filtrosMapa());
  if (!r.ok || meu !== pedidoMapa) return;
  // textos repetidos (campo, situação, acervo) vêm num dicionário; a linha traz o número (0.62)
  const cols = r.colunas, dic = cols.map((c) => (r.dicionarios || {})[c]);
  pocosMapa = r.linhas.map((l) => {
    const o = {};
    for (let i = 0; i < cols.length; i++) o[cols[i]] = dic[i] ? dic[i][l[i]] : l[i];
    return o;
  });
  mapaTruncado = Boolean(r.truncado);
  desenharMarcadores(enquadrar);
  desenharListaMapa();
}

let mapaTruncado = false;
// "N poços no mapa": os que passam nos filtros e na legenda (com "destacados", os destaques)
function atualizarResumoMapa() {
  const el = $("mapa-resumo");
  if (mostrarMapa() === "destacados") {
    el.textContent = destaques.size ? `${numero(destaques.size, 0)} poço(s) destacado(s) no mapa`
                                    : "Nenhum poço destacado: escolha em \"Destacar poços\", abaixo.";
    return;
  }
  const visiveis = pocosMapa.filter(pocoVisivel).length;
  const ocultos = pocosMapa.length - visiveis;
  el.textContent = `${numero(visiveis, 0)} poço(s) no mapa` +
    (ocultos ? ` · ${numero(ocultos, 0)} escondido(s) pela legenda` : "") +
    (mapaTruncado ? " · lista cortada: refine os filtros" : "");
  el.dataset.ocultos = ocultos;
}

function modoCor() { return MODOS_COR[$("f-cor").value] ? $("f-cor").value : "pasta"; }
function corPorAcervo() { return modoCor() === "acervo"; }
function ocultasDoModo(modo = modoCor()) { return legenda.ocultas[modo] || (legenda.ocultas[modo] = new Set()); }

function categoriaPoco(p) { return MODOS_COR[modoCor()].classe(p); }

function corPoco(p) {
  const modo = modoCor();
  if (modo === "neutra") return CORES.reate;
  const c = MODOS_COR[modo].classes.find((x) => x[0] === MODOS_COR[modo].classe(p));
  return c ? c[2] : COR_SEM;
}

function destaquePoco(p) {
  const m = MODOS_COR[modoCor()];
  return m.fraca ? m.classe(p) !== m.fraca : true;
}

function trocarCorMapa() {
  montarLegendaMapa();
  if (pocosMapa.length) { desenharMarcadores(false); desenharListaMapa(); }
}

// ------------------------------------------------ legenda clicável
function pocoVisivel(p) { return modoCor() === "neutra" || !ocultasDoModo().has(categoriaPoco(p)); }

function montarLegendaMapa() {
  const modo = modoCor();
  const caixa = limpar($("legenda-mapa"));
  caixa.dataset.modo = modo;
  caixa.hidden = modo === "neutra";        // neutra: todos na mesma cor, sem legenda (figura limpa)
  for (const [cat, rotulo, cor, dica] of MODOS_COR[modo].classes) {
    const b = el("button");
    b.type = "button";
    b.dataset.cat = cat;
    if (dica) b.title = dica;
    const bola = el("i", "bola");
    bola.style.background = cor;
    b.append(bola, document.createTextNode(rotulo + " "), el("span", "n"));
    let espera = null;
    b.onclick = () => {          // um clique: liga/desliga; dois cliques: só esta (o 1º clique espera o 2º)
      clearTimeout(espera);
      espera = setTimeout(() => alternarCategoria(modo, cat, false), 220);
    };
    b.ondblclick = () => { clearTimeout(espera); alternarCategoria(modo, cat, true); };
    caixa.appendChild(b);
  }
  // os anéis não são uma cor: só explicam (o filtro fica em "Mais filtros")
  for (const [cls, rotulo] of [["fatos", "anel roxo: dados transcritos"], ["comunidade", "anel azul: da comunidade"]]) {
    const s = el("span", "anel-info");
    s.dataset.anel = cls;
    s.append(el("i", `bola ${cls}`), document.createTextNode(rotulo));
    s.hidden = true;
    caixa.appendChild(s);
  }
}

function desenharLegendaMapa() {
  const modo = modoCor();
  if ($("legenda-mapa").dataset.modo !== modo || !$("legenda-mapa").childElementCount) montarLegendaMapa();
  const cont = {};
  for (const p of pocosMapa) { const c = categoriaPoco(p); cont[c] = (cont[c] || 0) + 1; }
  const ocultas = ocultasDoModo(modo);
  for (const b of document.querySelectorAll("#legenda-mapa [data-cat]")) {
    const cat = b.dataset.cat;
    b.querySelector(".n").textContent = pocosMapa.length ? `(${numero(cont[cat] || 0, 0)})` : "";
    const desligado = ocultas.has(cat);
    b.classList.toggle("desligado", desligado);
    b.setAttribute("aria-pressed", String(!desligado));
  }
  const anel = $("legenda-mapa").querySelectorAll("[data-anel]");
  if (anel.length) {
    anel[0].hidden = !pocosMapa.some((p) => p.fatos && !p.comunidade);
    anel[1].hidden = !pocosMapa.some((p) => p.comunidade);
  }
}

function alternarCategoria(modo, cat, so) {
  const ocultas = ocultasDoModo(modo);
  if (so) {
    const todas = MODOS_COR[modo].classes.map((c) => c[0]);
    const ja = ocultas.size === todas.length - 1 && !ocultas.has(cat);
    legenda.ocultas[modo] = ja ? new Set() : new Set(todas.filter((c) => c !== cat));   // de novo: mostra todas
  } else if (ocultas.has(cat)) ocultas.delete(cat);
  else ocultas.add(cat);
  desenharMarcadores(false);
  desenharListaMapa();
}

function estiloPoco(p) {
  if (modoCor() === "neutra") return { radius: 4, weight: 0.6, color: "#ffffff", fillColor: CORES.reate, fillOpacity: 0.8 };
  const destaque = destaquePoco(p);
  // anel: azul se há dado da comunidade (1.3), roxo se há dado transcrito seu
  const anel = p.comunidade ? "#1565c0" : p.fatos ? "#5b2f8f" : "";
  return { radius: destaque ? 5 : 3, weight: anel ? 2.5 : 0.6, color: anel || "#ffffff",
           fillColor: corPoco(p), fillOpacity: destaque ? 0.95 : 0.6 };
}

// 0.62: os marcadores são reaproveitados (por id) entre consultas e trocas de cor ou de legenda; só se cria o que é
// novo e só se tira o que saiu. Com o cadastro inteiro, recriar tudo a cada clique custava ~0,5 s.
function desenharMarcadores(enquadrar) {
  desenharLegendaMapa();
  const ficam = new Set();
  let n = 0, s = 90, w = 180, nn = -90, e = -180;
  for (const p of pocosMapa) {
    if (!pocoVisivel(p)) continue;
    let m = marcadores.get(p.id);
    const estilo = estiloPoco(p);
    if (!m) {
      m = L.circleMarker([p.lat, p.lon], estilo);
      m.pocoId = p.id;
      marcadores.set(p.id, m);
    } else {
      const ll = m.getLatLng();
      if (ll.lat !== p.lat || ll.lng !== p.lon) m.setLatLng([p.lat, p.lon]);
      const o = m.options;
      if (o.radius !== estilo.radius || o.weight !== estilo.weight || o.color !== estilo.color ||
          o.fillColor !== estilo.fillColor || o.fillOpacity !== estilo.fillOpacity) m.setStyle(estilo);
    }
    m.campo = p.campo;
    ficam.add(p.id);
    if (!camadaPocos.hasLayer(m)) camadaPocos.addLayer(m);
    n++;
    if (p.lat < s) s = p.lat; if (p.lat > nn) nn = p.lat;
    if (p.lon < w) w = p.lon; if (p.lon > e) e = p.lon;
  }
  for (const [id, m] of marcadores) {
    if (ficam.has(id)) continue;
    camadaPocos.removeLayer(m);
    if (marcadores.size > 60000) marcadores.delete(id);     // não acumula sem fim
  }
  if (enquadrar && n) mapa.fitBounds(L.latLngBounds([s, w], [nn, e]).pad(0.05), { maxZoom: 12 });
  desenharNomes();
  atualizarResumoMapa();
  const dl = limpar($("dq-lista-pocos"));
  for (const p of pocosMapa.slice(0, 3000)) dl.appendChild(new Option(p.campo || "", p.id));
}

function rotuloNome(lat, lon, nome) {
  const m = L.marker([lat, lon], { interactive: false, keyboard: false,
    icon: L.divIcon({ className: "rot-poco", html: `<span>${escaparHtml(nome)}</span>`, iconSize: null, iconAnchor: [-7, 0] }) });
  m.nomeTexto = nome;
  return m;
}

function desenharNomes() {
  if (!mapa || !camadaNomes) return;
  camadaNomes.clearLayers();
  const ajuda = $("f-nomes-ajuda");
  const ligado = $("f-nomes").checked;
  const perto = mapa.getZoom() >= ZOOM_NOMES;
  ajuda.hidden = !ligado || perto;
  if (ligado && !perto) ajuda.textContent = "Aproxime o mapa para ver os nomes.";
  if (!perto) return;
  const caixa = mapa.getBounds().pad(0.1);
  const pontos = [];
  if (ligado && mapa.hasLayer(camadaPocos)) {
    for (const p of pocosMapa) {
      if (!destaques.has(p.id) && pocoVisivel(p) && caixa.contains([p.lat, p.lon])) pontos.push([p.lat, p.lon, p.id]);
    }
  }
  for (const [id, lista] of Object.entries(rotulosSig)) {
    if (!sig.camadas[id]) continue;
    for (const r of lista) if (caixa.contains([r.lat, r.lon])) pontos.push([r.lat, r.lon, r.nome, id]);
  }
  if (pontos.length > MAX_NOMES) {
    ajuda.hidden = false;
    ajuda.textContent = `${numero(pontos.length, 0)} nomes nesta área: aproxime mais para ver (até ${MAX_NOMES}).`;
    return;
  }
  for (const [lat, lon, nome, id] of pontos) {
    const m = rotuloNome(lat, lon, nome);
    m.camadaSig = id;
    m.addTo(camadaNomes);
  }
}

async function ligarNomesPocos(ligar) {
  desenharNomes();
  if (Boolean(prefs && prefs.nomes_pocos) !== ligar) await guardarPreferencias({ nomes_pocos: ligar });
}

// ------------------------------------------------ destacar poços
function desenharDestaques() {
  if (!camadaDestaques) return;
  camadaDestaques.clearLayers();
  for (const [id, d] of destaques) {
    const m = L.circleMarker([d.lat, d.lon], { radius: 8, weight: 2.5, color: "#1c2227", fillColor: d.cor, fillOpacity: 1 });
    m.nomeTexto = id;
    m.bindTooltip(escaparHtml(id), { permanent: true, direction: "right", className: "rot-destaque", offset: [8, 0] });
    m.on("click", () => abrirFicha(id));
    m.addTo(camadaDestaques);
  }
  const chips = limpar($("dq-chips"));
  for (const [id, d] of destaques) {
    const c = el("span", "chip-dic");
    const bola = el("i", "bola");
    bola.style.background = d.cor;
    const x = el("button", "x", "×");
    x.type = "button";
    x.title = "Tirar o destaque";
    x.onclick = () => { destaques.delete(id); desenharDestaques(); };
    const nome = el("button", "link mono", id);
    nome.type = "button";
    nome.onclick = () => { mapa.setView([d.lat, d.lon], Math.max(mapa.getZoom(), 12)); abrirFicha(id); };
    c.append(bola, nome, x);
    chips.appendChild(c);
  }
  $("dq-acoes").hidden = !destaques.size;
  desenharNomes();
  atualizarResumoMapa();
}

async function destacarPocos(nomes, cor) {
  const ids = (nomes || []).map((x) => String(x).trim()).filter(Boolean);
  if (!ids.length) return;
  const r = await chamar(null, "pocos_posicoes", ids);
  if (!r.ok) return;
  for (const p of r.pocos) destaques.set(p.id, { cor, lat: p.lat, lon: p.lon, campo: p.campo });
  desenharDestaques();
  if (r.faltam.length) status(`Sem coordenadas no cadastro: ${r.faltam.join(", ")}.`, "erro");
  else status(`${r.pocos.length} poço(s) destacado(s).`, "ok");
  return r.pocos;
}

// "Só os destacados" (0.59): esconde a camada dos outros poços; a dos destaques continua
function soDestacados(ligar) {
  for (const b of document.querySelectorAll("#f-mostrar button")) {
    if (ligar) b.setAttribute("aria-pressed", String(b.dataset.v === "destacados"));
    else if (b.dataset.v === "destacados" && b.getAttribute("aria-pressed") === "true") {
      b.setAttribute("aria-pressed", "false");
      document.querySelector('#f-mostrar [data-v="todos"]').setAttribute("aria-pressed", "true");
    }
  }
  $("dq-so").setAttribute("aria-pressed", String(ligar));
  $("dq-so").classList.toggle("ativo", ligar);
  $("dq-so").textContent = ligar ? "Mostrar todos" : "Só os destacados";
  if (!mapa || !camadaPocos) return;
  if (ligar) mapa.removeLayer(camadaPocos);
  else if (!mapa.hasLayer(camadaPocos)) camadaPocos.addTo(mapa);
  desenharNomes();
}

function enquadrarDestaques() {
  const pts = [...destaques.values()].map((d) => [d.lat, d.lon]);
  if (pts.length === 1) mapa.setView(pts[0], Math.max(mapa.getZoom(), 12));
  else if (pts.length) mapa.fitBounds(L.latLngBounds(pts).pad(0.2), { maxZoom: 13 });
}

// ------------------------------------------------ seção por uma linha desenhada no mapa
const linhaMapa = { desenhando: false, pontos: [], camada: null, provisoria: null, resultado: null };

function iniciarLinhaMapa() {
  criarMapa();
  if (!linhaMapa.camada) linhaMapa.camada = L.layerGroup().addTo(mapa);
  linhaMapa.camada.clearLayers();
  linhaMapa.pontos = [];
  linhaMapa.resultado = null;
  cancelarMarca();
  linhaMapa.desenhando = true;
  mapa.doubleClickZoom.disable();
  $("mapa").classList.add("desenhando");
  $("mapa-linha").hidden = false;
  $("ml-instrucao").hidden = false;
  $("ml-resumo").textContent = "";
  limpar($("ml-lista"));
  $("ml-abrir").disabled = true;
  status("Clique no mapa para marcar o ponto A da linha.");
}

function fecharLinhaMapa() {
  linhaMapa.desenhando = false;
  if (mapa) mapa.doubleClickZoom.enable();
  $("mapa").classList.remove("desenhando");
  if (linhaMapa.camada) linhaMapa.camada.clearLayers();
  linhaMapa.provisoria = null;
  $("mapa-linha").hidden = true;
}

function desenharTracado() {
  linhaMapa.camada.clearLayers();
  const pts = linhaMapa.pontos;
  if (pts.length > 1) L.polyline(pts, { color: "#1c2227", weight: 2.5 }).addTo(linhaMapa.camada);
  pts.forEach((q, i) => {
    const rot = i === 0 ? "A" : i === pts.length - 1 && !linhaMapa.desenhando ? "B" : String(i);
    L.marker(q, { icon: L.divIcon({ className: "ml-ponto", html: `<span>${rot}</span>`, iconSize: [20, 20] }) })
      .addTo(linhaMapa.camada);
  });
}

function cliqueLinha(ev) {
  if (!linhaMapa.desenhando) return;
  linhaMapa.pontos.push([ev.latlng.lat, ev.latlng.lng]);
  desenharTracado();
  status(linhaMapa.pontos.length === 1 ? "Agora o ponto B (ou pontos intermediários). Dois cliques terminam."
    : `${linhaMapa.pontos.length} pontos. Dois cliques ou "Concluir" terminam.`);
}

function moverLinha(ev) {
  if (!linhaMapa.desenhando || !linhaMapa.pontos.length) return;
  const ult = linhaMapa.pontos[linhaMapa.pontos.length - 1];
  if (linhaMapa.provisoria) linhaMapa.provisoria.setLatLngs([ult, ev.latlng]);
  else linhaMapa.provisoria = L.polyline([ult, ev.latlng], { color: "#1c2227", weight: 1.5, dashArray: "4 4" }).addTo(linhaMapa.camada);
}

// faixa de `km` em volta da linha (retângulos nos trechos e círculos nas juntas)
function desenharFaixa(km) {
  const pts = linhaMapa.pontos, estilo = { color: "#e0218a", weight: 0, fillColor: "#e0218a", fillOpacity: 0.1 };
  for (let k = 0; k < pts.length - 1; k++) {
    const [a, b] = [pts[k], pts[k + 1]];
    const lat0 = (a[0] + b[0]) / 2, kx = 111.32 * Math.cos(lat0 * Math.PI / 180), ky = 110.57;
    const dx = (b[1] - a[1]) * kx, dy = (b[0] - a[0]) * ky, comp = Math.hypot(dx, dy) || 1;
    const nx = -dy / comp * km, ny = dx / comp * km;          // normal em km
    const desl = (q, s) => [q[0] + s * ny / ky, q[1] + s * nx / kx];
    L.polygon([desl(a, 1), desl(b, 1), desl(b, -1), desl(a, -1)], estilo).addTo(linhaMapa.camada);
  }
  for (const q of pts) L.circle(q, { radius: km * 1000, ...estilo }).addTo(linhaMapa.camada);
}

async function concluirLinha() {
  if (linhaMapa.pontos.length < 2) { status("Marque ao menos os pontos A e B.", "erro"); return; }
  linhaMapa.desenhando = false;
  mapa.doubleClickZoom.enable();
  $("mapa").classList.remove("desenhando");
  linhaMapa.provisoria = null;
  // dois cliques no fim marcam o mesmo ponto duas vezes: fica um
  const pts = linhaMapa.pontos;
  while (pts.length > 2 && Math.abs(pts[pts.length - 1][0] - pts[pts.length - 2][0]) < 1e-7 &&
         Math.abs(pts[pts.length - 1][1] - pts[pts.length - 2][1]) < 1e-7) pts.pop();
  await buscarPocosLinha();
}

async function buscarPocosLinha() {
  if (linhaMapa.pontos.length < 2) return;
  const km = Number($("ml-largura").value.replace(",", ".")) || 2;
  const r = await chamar($("ml-concluir"), "secao_linha", linhaMapa.pontos, km);
  if (!r.ok) return;
  linhaMapa.resultado = r;
  desenharTracado();
  desenharFaixa(km);
  const escolhidos = new Set(r.pocos.map((p) => p.id));
  for (const p of r.todos) {
    if (escolhidos.has(p.id)) continue;
    L.circleMarker([p.lat, p.lon], { radius: 4, weight: 1.5, color: "#e0218a", fillOpacity: 0 }).addTo(linhaMapa.camada);
  }
  r.pocos.forEach((p, i) => {
    L.marker([p.lat, p.lon], { icon: L.divIcon({ className: "ml-poco", html: `<span>${i + 1}</span>`, iconSize: [18, 18] }) })
      .bindTooltip(escaparHtml(`${i + 1}. ${p.id} · ${numero(p.t_km, 1)} km da ponta A`)).addTo(linhaMapa.camada);
  });
  $("ml-instrucao").hidden = true;
  $("ml-resumo").textContent = r.encontrados
    ? `${r.encontrados} poço(s) com topos no AGP a até ${numero(km, 1)} km da linha de ${numero(r.comprimento_km, 1)} km` +
      (r.encontrados > r.pocos.length ? `; ${r.pocos.length} escolhidos, espaçados por igual (a seção aceita até 20).` : ".")
    : `Nenhum poço com topos no AGP a até ${numero(km, 1)} km da linha. Aumente a distância ou leia os AGPs (Acervo › Levantamento).`;
  const ol = limpar($("ml-lista"));
  for (const p of r.pocos) {
    ol.appendChild(el("li", "", `${p.id} · ${numero(p.t_km, 1)} km da ponta A · a ${numero(p.dist_linha_km, 1)} km da linha`));
  }
  $("ml-abrir").disabled = r.pocos.length < 2;
  status(r.pocos.length >= 2 ? `${r.pocos.length} poço(s) na linha. "Abrir na Seção" monta a seção.` : "Poucos poços na linha.",
         r.pocos.length >= 2 ? "ok" : "erro");
}

function desenharListaMapa() {
  const ul = limpar($("lista-mapa"));
  const visiveis = pocosMapa.filter(pocoVisivel);
  // nomes de poço são ASCII: comparar direto é ~10× mais rápido que localeCompare com 30 mil poços (0.62)
  const ordem = visiveis.sort((a, b) => (b.baixados - a.baixados) || (b.reate - a.reate) ||
                                        (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  if (visiveis.length < pocosMapa.length) {
    ul.appendChild(el("li", "vazio-lista", `${numero(pocosMapa.length - visiveis.length, 0)} poço(s) escondido(s) pela legenda ` +
                                           "do mapa: clique nela para mostrar."));
  }
  for (const p of ordem.slice(0, 300)) {
    const b = el("button");
    b.append(el("i", "bola", ""), el("span", "mono", p.id),
             el("span", "ajuda", [p.campo, corPorAcervo() ? NOMES_SITUACAO[p.acervo] : p.situacao]
                                   .filter(Boolean).join(" · ")));
    if (p.comunidade) {
      const m = el("span", "marca-com", "comunidade");
      m.title = `${p.comunidade} dado(s) da comunidade`;
      b.appendChild(m);
    }
    b.firstChild.style.background = corPoco(p);
    b.onclick = () => { abrirFicha(p.id); mapa.setView([p.lat, p.lon], Math.max(mapa.getZoom(), 12)); };
    const li = el("li");
    li.appendChild(b);
    ul.appendChild(li);
  }
  if (ordem.length > 300) ul.appendChild(el("li", "vazio-lista", `… e mais ${numero(ordem.length - 300, 0)}. Refine os filtros.`));
}

// -------------------------------------------------------------- ficha
// Uma linha da ficha: o valor em destaque e, em letra menor, o que vem entre parênteses no fim dele ou em `detalhe`.
function linhaFicha(tabela, rotulo, valor, detalhe = "") {
  if (valor === null || valor === undefined || valor === "") return;
  const tr = el("tr"), td = el("td");
  const m = /^(.*\S) (\([^()]*\))$/.exec(String(valor));
  td.append(m ? m[1] : String(valor));
  if (m) td.append(" ", el("span", "fi-det", m[2]));
  if (detalhe) td.append(" ", el("span", "fi-det", detalhe));
  tr.append(el("th", "", rotulo), td);
  tabela.appendChild(tr);
}

function profundidade(m) { return m === null || m === undefined ? "" : `${numero(m, 1)} m`; }

// No cadastro da ANP, 0 (ou negativo) em profundidade, mesa ou cota quer dizer "sem o dado".
function medidaCadastro(m) { return m > 0 ? m : null; }

// A ANP escreve em maiúsculas: "SECO SEM INDÍCIOS" vira "Seco sem indícios".
function semCaixaAlta(t) {
  return t && t === t.toUpperCase() ? t[0] + t.slice(1).toLowerCase() : t || "";
}

// O nome do campo por extenso, para títulos: "FAZENDA SANTA ROSA" vira "Campo de Fazenda Santa Rosa". Siglas de estado no fim
// ("FAZENDA BELÉM CE"), códigos com número ("ÁREA DO BAS-48") e nomes de plano de avaliação ("PA-1…") ficam como a ANP escreve.
const LIGACOES_NOME = new Set(["de", "da", "do", "das", "dos", "e"]);
function campoPorExtenso(campo) {
  const t = String(campo || "").trim();
  if (!t || /^(PA|PRJ)-/.test(t)) return t;
  const parte = (x, i) => {
    const m = x.toLocaleLowerCase("pt-BR");
    if (i && LIGACOES_NOME.has(m)) return m;
    return m.replace(/^(d['’])?(\p{L})/u, (_, d, l) => (d || "") + l.toLocaleUpperCase("pt-BR"));
  };
  const palavras = t.split(/\s+/);
  const nome = palavras.map((x, i) => {
    if (/[\d_(]/.test(x) || x !== x.toLocaleUpperCase("pt-BR")) return x;
    if (i && i === palavras.length - 1 && /^(AL|AM|BA|CE|ES|MA|RJ|RN|SE|SP)$/.test(x)) return x;
    return x.split("-").map((y, j) => parte(y, i + j)).join("-");
  }).join(" ");
  return /^[ÁA]rea /i.test(nome) ? nome : `Campo de ${nome}`;
}

// Observação: letra menor e recuada, para não se confundir com o dado.
function notaFicha(texto, classe = "") { return el("p", "fi-nota " + classe, texto); }

// Explicação de como ler uma tabela: fechada, atrás de um link.
function comoLer(texto, titulo = "Como ler") {
  const d = el("details", "fi-como");
  d.append(el("summary", "", titulo), el("p", "", texto));
  return d;
}

// ------------------------------------------------ partes da ficha que abrem e fecham
// Fechada, a parte mostra o título e um resumo do que tem. O que a pessoa abre ou fecha com um clique no título vale para os
// próximos poços; ir pela etiqueta do topo abre só desta vez.
function lembrarAberta(d, chave, padrao) {
  const guardadas = (prefs && prefs.ficha_secoes) || {};
  d.open = chave in guardadas ? guardadas[chave] : padrao;
  d.dataset.secao = chave;
  d.querySelector("summary").addEventListener("click", () => setTimeout(() =>
    guardarPreferencias({ ficha_secoes: { ...((prefs && prefs.ficha_secoes) || {}), [chave]: d.open } })));
  return d;
}

function secaoFicha(corpo, id, titulo, resumo, aberta = false) {
  const d = el("details", "fi-secao"), sm = el("summary"), dentro = el("div", "fi-dentro");
  d.id = id;
  sm.append(el("h3", "", titulo), el("span", "fi-sec-resumo", resumo || ""));
  d.append(sm, dentro);
  corpo.appendChild(lembrarAberta(d, id.replace("fi-s-", ""), aberta));
  return dentro;
}

function irParaSecaoFicha(id) {
  const d = $(id);
  if (!d) return;
  d.open = true;
  d.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function abrirFicha(id) {
  fichaAberta = id;
  $("ficha").hidden = false;
  $("fi-titulo").textContent = id;
  limpar($("fi-campo"));
  $("fi-sub").textContent = "carregando…";
  const corpo = limpar($("fi-corpo"));
  const r = await chamar(null, "ficha_poco", id);
  if (!r.ok || fichaAberta !== id) return;
  const p = r.poco;
  if (p.campo) $("fi-campo").textContent = campoPorExtenso(p.campo);
  else if (r.no_cadastro) $("fi-campo").appendChild(comOrigem(el("span", "fi-sem-campo", "Sem campo no cadastro"), "anp.sem_campo", { origem: "" }));
  $("fi-sub").textContent = [p.bacia, p.operador].filter(Boolean).join(" · ") ||
                            (r.no_cadastro ? "" : "fora do cadastro da ANP");
  setTimeout(() => mapa && mapa.invalidateSize(), 50);

  const topo = el("div", "fi-topo"), secoes = el("div", "fi-secoes");
  topo.append(barraAcoesFicha(r, id));
  if (r.no_cadastro) topo.append(destaquesFicha(p));
  topo.append(resumoFicha(r), faltaFicha(r, id));
  corpo.append(topo, secoes);

  secaoToposFicha(secoes, r.topos, id);
  if (r.producao && r.producao.situacao === "ok") secaoProducaoFicha(secoes, r.producao, id);
  secaoDadosPocoFicha(secoes, r.dados_poco, id);
  secaoGeradoraFicha(secoes, r.geradora);
  secaoAgpFicha(secoes, r.agp);
  secaoFatosFicha(secoes, r.fatos);
  secaoCurvasFicha(secoes, r.curvas);
  secaoEsquemasFicha(secoes, r.esquemas, id);
  secaoReateFicha(secoes, r);
  secaoArquivosFicha(secoes, r.arquivos);
  secaoCadastroFicha(secoes, r);
}

// O que mais se procura num poço: o resultado, a situação, a profundidade e a data.
function destaquesFicha(p) {
  const caixa = el("div", "fi-fatos");
  caixa.id = "fi-fatos";
  const fato = (rotulo, valor, detalhe, ficha) => {
    if (!valor) return;
    const d = el("div"), rot = el("span", "fi-rot", rotulo);
    if (ficha) comOrigem(rot, ficha);
    d.append(rot, el("b", "", valor));
    if (detalhe) d.append(el("span", "fi-det", detalhe));
    caixa.appendChild(d);
  };
  const prof = medidaCadastro(p.prof_sondador) || medidaCadastro(p.prof_medida), vert = medidaCadastro(p.prof_vertical);
  const ambiente = p.terra_mar === "T" ? "em terra" : p.terra_mar === "M" ? "no mar" : p.terra_mar;
  fato("Resultado", semCaixaAlta(p.reclassificacao));
  fato("Situação", semCaixaAlta(p.situacao));
  if (prof) {
    fato("Profundidade final", profundidade(prof), vert && vert !== prof ? `${profundidade(vert)} na vertical` : "", "anp.prof_sondador");
  } else fato("Profundidade vertical", profundidade(vert), "", "anp.prof_vertical");
  fato("Perfuração", [p.inicio, p.termino].filter(Boolean).map(dataCurta).join(" → "));
  fato("Tipo", semCaixaAlta(p.categoria), [semCaixaAlta(p.direcao).toLowerCase(), ambiente].filter(Boolean).join(" · "));
  fato("Formação no fundo", semCaixaAlta(p.formacao_final));
  return caixa;
}

const NOMES_REGISTRO_ANP = {
  CDPE: "formulários", AGP: "AGP", PC: "perfil composto", PAG: "acompanhamento geológico", PERFIS_CONVENCIONAIS: "perfis convencionais",
  DURANTE_PERFURACAO: "perfis durante a perfuração", PERFIS_DIGITAIS: "perfis digitais", PERFIS_PROCESSADOS: "perfis processados",
  PERFIS_ESPECIAIS: "perfis especiais", AMOSTRA_LATERAL: "amostra lateral", SISMICA: "sísmica", TABELA_TEMPO_PROFUNDIDADE:
  "tabela tempo × profundidade", DADOS_DIRECIONAIS: "dados direcionais", TESTE_A_CABO: "teste a cabo",
  TESTE_DE_FORMACAO: "teste de formação", CANHONEIO: "canhoneio", TESTEMUNHO: "testemunho", GEOQUIMICA: "geoquímica",
};

function secaoCadastroFicha(secoes, r) {
  const p = r.poco;
  if (!r.no_cadastro && !r.apelidos.length) return;
  const corpo = secaoFicha(secoes, "fi-s-cadastro", "Cadastro ANP", r.no_cadastro ? "coordenadas, cotas e códigos" : "outros nomes");
  if (r.no_cadastro) {
    const t = el("table", "tabela ficha");
    linhaFicha(t, "Categoria", [p.tipo, p.categoria].filter(Boolean).join(" · "));
    linhaFicha(t, "Prof. sondador", profundidade(medidaCadastro(p.prof_sondador)));
    linhaFicha(t, "Prof. vertical", profundidade(medidaCadastro(p.prof_vertical)));
    linhaFicha(t, "Mesa rotativa", medidaCadastro(p.mesa_rotativa) ? `${numero(p.mesa_rotativa, 2)} m` : "", "acima do nível do mar");
    linhaFicha(t, "Cota", profundidade(medidaCadastro(p.cota_altimetrica)));
    linhaFicha(t, "Lâmina d'água", profundidade(medidaCadastro(p.lamina_agua)));
    linhaFicha(t, "Coordenadas", p.lat !== null ? `${numero(p.lat, 5)}, ${numero(p.lon, 5)}` : "", p.datum || "SIRGAS2000");
    linhaFicha(t, "Nº de cadastro", p.cadastro);
    corpo.appendChild(marcarOrigens(t, "cadastro"));
    const tem = Object.entries(NOMES_REGISTRO_ANP).filter(([k]) => /^(s|existe)$/i.test((p.dados_anp || {})[k] || "")).map(([, n]) => n);
    if (tem.length) corpo.appendChild(notaFicha(`A ANP registra que existem: ${tem.join(", ")}.`));
  }
  if (r.apelidos.length) {
    // de onde veio cada grafia (cadastro da ANP, formulários, PVT, teste, sísmica de poço, geoquímica…)
    const ORIGEM_APELIDO = { anp: "cadastro da ANP", cdpe: "formulários da ANP", pressoes: "teste de formação",
      pvt: "PVT", checkshot: "sísmica de poço", geoquimica: "geoquímica", pag: "PAG", local: "você", pacote: "comunidade", base: "comunidade" };
    const ap = r.apelidos_origem && r.apelidos_origem.length ? r.apelidos_origem.map((a) =>
      ORIGEM_APELIDO[a.origem] ? `${a.chave} (${ORIGEM_APELIDO[a.origem]})` : a.chave) : r.apelidos;
    const pa = notaFicha("Também escrito como: " + ap.join(", "));
    pa.id = "fi-apelidos";
    corpo.appendChild(pa);
  }
}

function secaoReateFicha(secoes, r) {
  const nPerfis = (r.acervo || []).length;
  if (!r.reate.length && !nPerfis) return;
  const corpo = secaoFicha(secoes, "fi-s-reate", "No portal REATE",
    [contar(r.reate.length, "pasta", "pastas"), nPerfis && contar(nPerfis, "arquivo de perfil", "arquivos de perfil")].filter(Boolean).join(" · "));
  for (const x of r.reate) {
    const linha = el("div", "linha ficha-reate"), txt = el("div");
    txt.append(el("span", "", `${x.bacia} · ${x.categoria}${x.parte ? " · " + x.parte : ""}`));
    // pasta num compartilhamento de outra bacia: pode ser real, mas vale conferir
    if (r.no_cadastro && r.poco.bacia && x.bacia !== r.poco.bacia)
      txt.append(notaFicha(`O cadastro da ANP põe o poço na bacia ${r.poco.bacia}.`));
    const b = el("button", "btn secundario pequeno", "Ver arquivos");
    b.onclick = () => abrirPocoNoCatalogo(x);
    linha.append(txt, b);
    corpo.appendChild(linha);
  }
  secaoAcervoFicha(corpo, r.acervo, (r.esquemas || {}).perfis);
}

function secaoArquivosFicha(secoes, arquivos) {
  if (!arquivos.length) return;
  const corpo = secaoFicha(secoes, "fi-s-arquivos", "Arquivos baixados", contar(arquivos.length, "arquivo", "arquivos"));
  const ul = el("ul", "dic-lista");
  for (const a of arquivos) {
    const li = el("li"), nome = el("span", "", a.rel.split("/").slice(3).join("/"));
    nome.append(" ", el("span", "fi-det", tamanho(a.bytes)));
    li.append(nome, botaoAbrir(a.rel, a.tipo));
    ul.appendChild(li);
  }
  corpo.appendChild(ul);
}

function secaoCurvasFicha(secoes, curvas) {
  if (!curvas.length) return;
  const n = curvas.reduce((s, c) => s + c.n, 0);
  const corpo = secaoFicha(secoes, "fi-s-curvas", "Curvas de perfil", `${contar(n, "curva", "curvas")} · ${curvas.map((c) => c.familia).join(", ")}`);
  const t = el("table", "tabela ficha");
  for (const c of curvas) linhaFicha(t, c.familia, `${profundidade(c.topo)} a ${profundidade(c.base)}`, contar(c.n, "curva", "curvas"));
  for (const th of t.querySelectorAll("th")) comOrigem(th, "ficha.curvas");
  corpo.appendChild(t);
}

// Os dados transcritos numa tabela; anotações e citações, que são texto, ficam embaixo, separadas.
function secaoFatosFicha(secoes, fatos) {
  if (!fatos.length) return;
  const nCom = fatos.filter((f) => f.origem !== "local").length;
  const corpo = secaoFicha(secoes, "fi-s-fatos", "Dados transcritos",
    contar(fatos.length, "dado", "dados") + (nCom ? `, ${nCom} da comunidade` : ""));
  const texto = (f) => f.tipo === "trecho" || (f.tipo === "observacao" && !f.valor);
  const dados = fatos.filter((f) => !texto(f)), textos = fatos.filter(texto);
  if (dados.length) corpo.appendChild(tabelaFatos(dados));
  if (textos.length) {
    const d = el("details", "dp-bloco fi-textos");
    d.append(el("summary", "", `Anotações e trechos (${textos.length})`), tabelaFatos(textos));
    corpo.appendChild(lembrarAberta(d, "trechos", !dados.length));
  }
}

function contar(n, um, varios) { return `${numero(n, 0)} ${n === 1 ? um : varios}`; }

function temToposFicha(r) { return !!(r.topos && (r.topos.unidades || []).length); }

// Ações do poço no topo da ficha (1.8): destacar, ver tudo junto e pôr/tirar da Correlação.
function barraAcoesFicha(r, id) {
  const barra = el("div", "fi-acoes");
  barra.id = "fi-acoes";
  const bd = el("button", "btn secundario pequeno", "Destacar no mapa");
  bd.onclick = () => destacarPocos([id], $("dq-cor").value);
  const bc = el("button", "btn secundario pequeno", "Dados consolidados");
  bc.id = "fi-consolidado";
  bc.title = "Todos os dados deste poço, por tipo, com a fonte de cada um (Acervo › Dados consolidados)";
  bc.onclick = () => verConsolidadoDoPoco(id);
  barra.append(bd, bc);
  if (temToposFicha(r)) {
    const bs = el("button", "btn secundario pequeno");
    bs.id = "fi-correlacao";
    const rotular = () => {
      const dentro = sec.pocos.includes(id);
      bs.textContent = dentro ? "Tirar da Correlação" : "Pôr na Correlação";
      bs.title = dentro ? `O poço está na lista da aba Correlação (posição ${sec.pocos.indexOf(id) + 1})`
                        : "Põe o poço na lista da aba Correlação (seção estratigráfica)";
      bs.classList.toggle("ativo", dentro);
    };
    bs.onclick = () => { alternarPocoSecao(id); rotular(); };
    rotular();
    barra.appendChild(bs);
  }
  return barra;
}

// O que o poço tem, num relance; cada item abre a parte da ficha (1.8).
function resumoFicha(r) {
  const caixa = el("div", "fi-resumo");
  caixa.id = "fi-resumo";
  const docs = ((r.dados_poco || {}).documentos || []).length;
  const itens = [
    [temToposFicha(r) && `topos de ${contar(r.topos.unidades.length, "unidade", "unidades")}`, "fi-s-topos"],
    [r.producao && r.producao.situacao === "ok" && "produção", "fi-s-producao"],
    [docs && contar(docs, "formulário ou análise", "formulários e análises"), "fi-s-dados-poco"],
    [r.geradora && "geoquímica da rocha", "fi-s-geradora"],
    [r.fatos.length && contar(r.fatos.length, "dado transcrito", "dados transcritos"), "fi-s-fatos"],
    [r.curvas.length && contar(r.curvas.reduce((s, c) => s + c.n, 0), "curva", "curvas"), "fi-s-curvas"],
    [r.reate.length && contar(r.reate.length, "pasta no REATE", "pastas no REATE"), "fi-s-reate"],
    [r.arquivos.length && contar(r.arquivos.length, "arquivo baixado", "arquivos baixados"), "fi-s-arquivos"],
  ];
  for (const [txt, alvo] of itens) {
    if (!txt) continue;
    const b = el("button", "fi-chip", txt);
    b.type = "button";
    b.onclick = () => irParaSecaoFicha(alvo);
    caixa.appendChild(b);
  }
  caixa.hidden = !caixa.children.length;
  return caixa;
}

// O que ainda não há, numa linha só, com o que dá para fazer.
function faltaFicha(r, id) {
  const caixa = el("div", "fi-falta"), pr = r.producao;
  caixa.id = "fi-falta";
  const falta = [!temToposFicha(r) && "topos", !r.curvas.length && "curvas", !r.fatos.length && "dados transcritos",
                 !r.arquivos.length && "arquivos baixados"].filter(Boolean);
  if (falta.length) caixa.appendChild(notaFicha(`Ainda sem ${falta.join(", ").replace(/, ([^,]*)$/, " e $1")}.`));
  if (!r.reate.length) {
    caixa.appendChild(notaFicha("Nenhuma pasta nas bacias já conectadas do REATE. Conecte a bacia do poço em Acervo › Catálogo do REATE."));
  }
  if (pr && pr.situacao === "campo_nao_baixado" && pr.campo) {
    // baixa ali mesmo (1.8): os últimos 5 anos do campo, com as zonas; depois a ficha se atualiza
    const bb = el("button", "btn secundario pequeno", `Baixar a produção de ${pr.campo} (últimos 5 anos)`);
    bb.id = "fi-baixar-producao";
    bb.type = "button";
    bb.title = "Dados abertos da ANP, por poço e por mês. Para outro período, use Acervo › Produção da ANP.";
    bb.onclick = async () => {
      const rr = await chamar(bb, "producao_baixar", pr.campo, "5", true);
      if (rr.ok && fichaAberta === id) abrirFicha(id);
    };
    caixa.appendChild(bb);
  } else if (pr && pr.situacao === "campo_sem_poco") {
    const n = notaFicha(`Sem produção no período baixado do campo ${pr.campo}. `);
    n.appendChild(linkProducaoCampo(pr.campo));
    caixa.appendChild(n);
  }
  return caixa;
}

function linkProducaoCampo(campo) {
  const b = el("button", "link", "Ver a produção do campo");
  b.type = "button";
  b.onclick = () => irPara("producao", "abrirProducaoCampo", campo);
  return b;
}

// ------------------------------------------------ produção do poço (dados abertos da ANP)
const FLUIDOS_PROD = [
  ["oleo_m3", "Óleo", "m³", "#2f7d4f"], ["gas", "Gás", "mil m³", "#c0392b"], ["agua_m3", "Água", "m³", "#2a78d6"],
];

function valorFluido(m, k) {
  if (k === "gas") {
    const a = m.gas_assoc_mil_m3, b = m.gas_nassoc_mil_m3;
    return a == null && b == null ? null : (a || 0) + (b || 0);
  }
  return m[k];
}

// linha mensal pequena (papel: fundo branco), com o máximo e o período
function sparkProducao(meses, k, cor) {
  const w = 300, h = 46, vals = meses.map((m) => valorFluido(m, k));
  const max = Math.max(0, ...vals.filter((v) => v != null));
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", `0 0 ${w} ${h}`);
  svg.setAttribute("class", "spark");
  if (max <= 0) return svg;
  let d = "";
  vals.forEach((v, i) => {
    if (v == null) return;
    const x = meses.length > 1 ? (i / (meses.length - 1)) * (w - 2) + 1 : w / 2;
    const y = h - 2 - (v / max) * (h - 6);
    d += `${d ? "L" : "M"}${x.toFixed(1)},${y.toFixed(1)}`;
  });
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", d);
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", cor);
  path.setAttribute("stroke-width", "1.4");
  svg.appendChild(path);
  return svg;
}

function mesAno(p) { return p ? `${p.slice(5, 7)}/${p.slice(0, 4)}` : "—"; }

function secaoProducaoFicha(secoes, pr, id) {
  const corpo = secaoFicha(secoes, "fi-s-producao", "Produção (ANP)", `${mesAno(pr.de)} a ${mesAno(pr.ate)}`, true);
  const a = pr.acumulado || {};
  const t = el("table", "tabela ficha");
  linhaFicha(t, "Óleo acumulado", a.oleo_m3 != null ? `${numero(a.oleo_m3, 0)} m³` : "");
  linhaFicha(t, "Gás acumulado", a.gas_total_mil_m3 != null ? `${numero(a.gas_total_mil_m3, 1)} mil m³` : "");
  linhaFicha(t, "Água acumulada", a.agua_m3 != null ? `${numero(a.agua_m3, 0)} m³` : "");
  linhaFicha(t, "Condensado acumulado", a.condensado_m3 ? `${numero(a.condensado_m3, 0)} m³` : "");
  if (pr.injetor) {
    const inj = [["inj_agua_rec_m3", "água (reinjeção)", "m³"], ["inj_agua_desc_m3", "água (descarte)", "m³"],
                 ["inj_gas_mil_m3", "gás", "mil m³"], ["inj_co2_mil_m3", "CO₂", "mil m³"], ["inj_vapor_t", "vapor", "t"]]
      .filter(([k]) => a[k]).map(([k, n, u]) => `${n} ${numero(a[k], 0)} ${u}`);
    linhaFicha(t, "Injeção acumulada", inj.join(" · "));
  }
  const u = pr.ultimo_mes || {};
  linhaFicha(t, `Último mês (${mesAno(u.periodo)})`, FLUIDOS_PROD.map(([k, n, un]) => {
    const v = valorFluido(u, k);
    return v != null ? `${n.toLowerCase()} ${numero(v, k === "gas" ? 1 : 0)} ${un}` : "";
  }).filter(Boolean).join(" · "));
  if (pr.zonas && pr.zonas.length) linhaFicha(t, "Zonas", pr.zonas.map((z) => z.zona).join(", "));
  linhaFicha(t, "Produziu", pr.primeira_producao ? `de ${mesAno(pr.primeira_producao)} a ${mesAno(pr.ultima_producao)}` : "não (só injeção ou zeros)");
  linhaFicha(t, "Período baixado", `${mesAno(pr.de)} a ${mesAno(pr.ate)} (${pr.n_meses} meses com registro)`);
  const memo = { tipo: "producao_poco", argumentos: { poco: id } };
  corpo.append(marcarOrigens(t, "producao_poco", { memorial: memo }), botaoMemorial(memo.tipo, memo.argumentos));
  const graf = el("div", "ficha-producao");
  for (const [k, n, un, cor] of FLUIDOS_PROD) {
    const vals = pr.meses.map((m) => valorFluido(m, k)).filter((v) => v != null);
    if (!vals.length || Math.max(...vals) <= 0) continue;
    const linha = el("div", "fp-linha");
    linha.append(el("span", "fp-nome", `${n} (${un}/mês)`), sparkProducao(pr.meses, k, cor),
                 el("span", "fp-max", `máx. ${numero(Math.max(...vals), k === "gas" ? 1 : 0)}`));
    graf.appendChild(linha);
  }
  if (graf.children.length) {
    const p = el("p", "ajuda");
    p.appendChild(comOrigem(el("span", "", `Mensal, de ${mesAno(pr.de)} a ${mesAno(pr.ate)}`), "prod.mensal"));
    graf.appendChild(p);
    corpo.appendChild(graf);
  }
  const pp = el("p", "ajuda");
  pp.appendChild(linkProducaoCampo(pr.campo));
  corpo.appendChild(pp);
}

// Ficha em página inteira (0.60): a ficha toma o lugar do mapa, com as seções em colunas. Fica lembrado.
function aplicarFichaCheia() {
  const cheia = Boolean(prefs && prefs.ficha_cheia);
  $("vista-mapa").classList.toggle("ficha-cheia", cheia);
  $("fi-cheia").setAttribute("aria-pressed", String(cheia));
  $("fi-cheia").textContent = cheia ? "Ao lado do mapa" : "Página inteira";
  setTimeout(() => mapa && mapa.invalidateSize(), 60);
}

function fecharFicha() {
  $("ficha").hidden = true;
  fichaAberta = null;
  setTimeout(() => mapa && mapa.invalidateSize(), 50);
}

// Leva o usuário à árvore de arquivos do poço (Acervo › Catálogo do REATE).
function abrirPocoNoCatalogo(x) { irPara("catalogo", "mostrarPocoNoCatalogo", x); }

// 0.65: "Ver arquivos" faz tudo sozinho — conecta à bacia (se preciso), mostra a categoria pela lista já salva (sem
// listar de novo no portal) e abre a gaveta do poço. Antes, com a bacia ainda não conectada, sobrava fazer tudo à mão.
async function mostrarPocoNoCatalogo(x) {
  status(`Abrindo ${x.nome_pasta} no catálogo (${x.bacia} · ${x.categoria})…`, "trab");
  const r = await chamar(null, "catalogo_abrir_poco", x.bacia, x.categoria, x.nome_pasta, x.caminho, x.parte || null);
  if (!r.ok) return;
  if (![...$("sel-bacia").options].some((o) => o.value === x.bacia)) $("sel-bacia").appendChild(new Option(x.bacia, x.bacia));
  $("sel-bacia").value = x.bacia;
  pedidoLista++;
  desenharConexao(r.conexao, x.bacia);
  desenharListaPocos(r.lista, x.categoria, x.bacia);
  $("filtro").value = r.poco.nome;
  desenharPocos();
  const botaoPoco = [...document.querySelectorAll("#grade-pocos button")].find((b) => b.firstChild.textContent === r.poco.nome);
  if (botaoPoco) {
    botaoPoco.scrollIntoView({ block: "nearest" });
    explorarPoco(r.poco, botaoPoco);
  }
}

async function baixarCadastro(botao, funcao) {
  const r = await chamar(botao, funcao);
  if (!r.ok || r.cancelado) return;
  status(`Cadastro importado: ${numero(r.resumo.pocos, 0)} poços, ${numero(r.resumo.com_coordenadas, 0)} com coordenadas.`, "ok");
  carregarMapa();
}


function ligarMapa() {
  $("btn-cadastro").onclick = () => baixarCadastro($("btn-cadastro"), "atualizar_cadastro_anp");
  $("btn-cadastro-arq").onclick = () => baixarCadastro($("btn-cadastro-arq"), "importar_cadastro_arquivo");
  $("fi-fechar").onclick = fecharFicha;
  $("fi-cheia").onclick = async () => {
    await guardarPreferencias({ ficha_cheia: !(prefs && prefs.ficha_cheia) });
    aplicarFichaCheia();
  };
  for (const id of ["f-bacia", "f-terra", "f-tipo", "f-situacao", "f-acervo", "f-familia", "f-dados",
                    "f-prof-de", "f-prof-ate", "f-ano-de", "f-ano-ate"]) {
    $(id).onchange = () => { contarMaisFiltros(); consultarMapa(id === "f-bacia"); };
  }
  for (const b of document.querySelectorAll("#f-mostrar button")) b.onclick = () => escolherMostrar(b.dataset.v);
  for (const b of document.querySelectorAll("#f-prontos button")) {      // pode ligar mais de um
    b.onclick = () => { b.setAttribute("aria-pressed", String(b.getAttribute("aria-pressed") !== "true")); consultarMapa(); };
  }
  $("f-mais").onclick = () => abrirMaisFiltros($("f-mais-corpo").hidden);
  $("f-limpar").onclick = limparFiltrosMapa;
  $("f-cor").onchange = trocarCorMapa;
  $("f-nomes").onchange = () => ligarNomesPocos($("f-nomes").checked);
  montarLegendaMapa();
  $("dq-form").onsubmit = (ev) => {
    ev.preventDefault();
    destacarPocos($("dq-poco").value.split(/[,;\s]+/), $("dq-cor").value);
    $("dq-poco").value = "";
  };
  $("dq-enquadrar").onclick = enquadrarDestaques;
  $("dq-limpar").onclick = () => {
    destaques.clear();
    if (mostrarMapa() === "destacados") escolherMostrar("todos");
    desenharDestaques();
  };
  $("dq-so").onclick = () => escolherMostrar($("dq-so").getAttribute("aria-pressed") !== "true" ? "destacados" : "todos");
  $("dq-dados").onclick = () => procurarDadosDosPocos([...destaques.keys()], `os ${destaques.size} poço(s) destacado(s) no mapa`);
  $("btn-mapa-linha").onclick = iniciarLinhaMapa;
  $("ml-fechar").onclick = fecharLinhaMapa;
  $("ml-concluir").onclick = () => (linhaMapa.desenhando ? concluirLinha() : buscarPocosLinha());
  $("ml-refazer").onclick = iniciarLinhaMapa;
  $("ml-largura").onchange = () => { if (!linhaMapa.desenhando) buscarPocosLinha(); };
  $("ml-abrir").onclick = () => {
    const r = linhaMapa.resultado;
    if (r && r.pocos.length >= 2) irPara("secao", "receberPocosSecao", r.pocos.map((p) => p.id), r.comprimento_km);
  };
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && linhaMapa.desenhando) { ev.stopPropagation(); fecharLinhaMapa(); }
  }, true);
  ligarLevantamento();
  let espera = null;
  $("f-texto").oninput = () => { clearTimeout(espera); espera = setTimeout(() => consultarMapa(), 350); };
}
