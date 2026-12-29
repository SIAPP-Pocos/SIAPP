// SIAPP — aba Seção: poços lado a lado, correlacionados pelos topos do AGP.
// O desenho (SVG) vem pronto do motor (motor/secao.py), o mesmo que é exportado.
"use strict";

const sec = { pocos: [], disponiveis: new Map(), ultima: null, unidades: [], alvo: "", atingem: null, cortes: [] };
// minimapa da aba (1.8): escolher os poços pela posição
const secMapa = { mapa: null, camadaTopos: null, camadaFundo: null, camadaEscolhidos: null, camadaCortes: null,
                  pontos: [], fundoDe: null };

async function carregarSecao() {
  if (!projetoAberto) return;
  const r = await chamar(null, "secao_pocos");
  if (r.ok) {
    sec.lidos = true;
    sec.disponiveis = new Map(r.pocos.map((p) => [p.id, p]));
    const dl = limpar($("sec-lista-pocos"));
    for (const p of r.pocos) {
      const o = document.createElement("option");
      o.value = p.id;
      o.label = [p.campo, `${p.n_unidades} unidade(s)`].filter(Boolean).join(" · ");
      dl.appendChild(o);
    }
    $("sec-disponiveis").textContent = r.total
      ? `${numero(r.total, 0)} poço(s) com topos de formação no AGP e coordenadas no cadastro.`
      : "Nenhum poço com topos ainda: leia os AGPs no Levantamento do acervo (Acervo).";
  }
  desenharListaSecao();
  carregarHistoricoSecao();
  carregarEscolhaSecao();
  preencherLinhaFontes($("sec-fontes"), "topos");
}

// ------------------------------------------------ minimapa e unidade-alvo (1.8)
function criarMapaSecao() {
  if (secMapa.mapa || typeof L === "undefined" || !$("sec-mapa")) return;
  const m = L.map("sec-mapa", { preferCanvas: true, zoomControl: true, attributionControl: true }).setView([-10, -38.5], 6);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 18, attribution: "© OpenStreetMap" }).addTo(m);
  m.attributionControl.setPrefix(false);
  L.control.scale({ imperial: false }).addTo(m);
  adicionarBussola(m);
  secMapa.camadaFundo = L.layerGroup().addTo(m);
  secMapa.camadaCortes = L.layerGroup().addTo(m);
  secMapa.camadaTopos = L.featureGroup().addTo(m);
  secMapa.camadaEscolhidos = L.layerGroup().addTo(m);
  secMapa.camadaTopos.on("click", (e) => e.layer.pocoId && alternarPocoSecao(e.layer.pocoId));
  secMapa.mapa = m;
}

async function carregarEscolhaSecao(enquadrar = true) {
  if (!projetoAberto) return;
  criarMapaSecao();
  setTimeout(() => secMapa.mapa && secMapa.mapa.invalidateSize(), 50);   // a aba estava oculta
  const r = await chamar(null, "secao_escolha", sec.alvo);
  if (!r.ok) return;
  secMapa.pontos = r.pocos;
  sec.atingem = sec.alvo ? new Set(r.pocos.filter((p) => p.atinge).map((p) => p.id)) : null;
  preencherAlvoSecao(r.unidades);
  desenharMapaSecao(enquadrar);
  desenharFundoSecao();
  desenharListaSecao();
}

function preencherAlvoSecao(unidades) {
  const sel = $("sec-alvo");
  limpar(sel);
  sel.appendChild(new Option("nenhuma (todos os poços com topos)", ""));
  for (const u of unidades) {
    sel.appendChild(new Option(`${u.sigla}${u.nome && u.nome.toUpperCase() !== u.sigla ? " · " + u.nome : ""} (${numero(u.pocos, 0)} poço(s))`, u.sigla));
  }
  sel.value = unidades.some((u) => u.sigla === sec.alvo) ? sec.alvo : "";
  const n = secMapa.pontos.length;
  $("sec-alvo-res").textContent = sec.alvo && sec.atingem
    ? `${numero(sec.atingem.size, 0)} de ${numero(n, 0)} poço(s) com topos atingem ${sec.alvo} (em laranja no mapa).`
    : "";
}

function desenharMapaSecao(enquadrar) {
  if (!secMapa.mapa) return;
  secMapa.camadaTopos.clearLayers();
  for (const p of secMapa.pontos) {
    const atinge = !sec.atingem || sec.atingem.has(p.id);
    const m = L.circleMarker([p.lat, p.lon], {
      radius: atinge ? 5 : 3, weight: 0.8, color: "#ffffff",
      fillColor: sec.atingem ? (atinge ? "#d9822b" : "#9aa3a8") : "#1f6fb2", fillOpacity: atinge ? 0.95 : 0.6 });
    m.pocoId = p.id;
    m.bindTooltip(escaparHtml(`${p.id}${p.campo ? " · " + p.campo : ""} · ${p.n_unidades} unidade(s)`), { direction: "top" });
    secMapa.camadaTopos.addLayer(m);
  }
  desenharEscolhidosSecao();
  if (enquadrar && secMapa.pontos.length) {
    secMapa.mapa.fitBounds(secMapa.camadaTopos.getBounds().pad(0.08), { maxZoom: 11 });
  }
}

// os outros poços da bacia, em cinza (só para situar): da bacia conectada
async function desenharFundoSecao() {
  const bacia = (typeof baciaConectada !== "undefined" && baciaConectada) || baciaAnterior || "";
  if (!secMapa.mapa || !bacia || secMapa.fundoDe === bacia) return;
  const r = await chamar(null, "pocos_mapa", { bacia });
  if (!r.ok) return;
  secMapa.fundoDe = bacia;
  secMapa.camadaFundo.clearLayers();
  const i = r.colunas.indexOf("lat"), j = r.colunas.indexOf("lon");
  for (const l of r.linhas) {
    secMapa.camadaFundo.addLayer(L.circleMarker([l[i], l[j]], { radius: 2, weight: 0, fillColor: "#9aa3a8",
                                                                  fillOpacity: 0.45, interactive: false }));
  }
}

function desenharEscolhidosSecao() {
  if (!secMapa.mapa) return;
  secMapa.camadaEscolhidos.clearLayers();
  const pos = new Map(secMapa.pontos.map((p) => [p.id, p]));
  sec.pocos.forEach((id, k) => {
    const p = pos.get(id);
    if (!p) return;
    const icone = L.divIcon({ className: "sec-num", html: `<span>${k + 1}</span>`, iconSize: [20, 20] });
    const m = L.marker([p.lat, p.lon], { icon: icone, title: id, zIndexOffset: 1000 });
    m.on("click", () => alternarPocoSecao(id));
    m.addTo(secMapa.camadaEscolhidos);
  });
}

function alternarPocoSecao(id) {
  const i = sec.pocos.indexOf(id);
  if (i >= 0) {
    sec.pocos.splice(i, 1);
    desenharListaSecao();
    status(`${id} saiu da seção (${sec.pocos.length} poço(s)).`);
  } else adicionarPocoSecao(id);
}

// ------------------------------------------------ cortes alinhados (1.8)
async function sugerirCortesSecao() {
  const dir = $("sec-direcao").value;
  const az = dir === "outra" ? $("sec-angulo").value : dir;
  const r = await chamar($("sec-sugerir"), "secao_sugerir_cortes", az, $("sec-cortes-largura").value, sec.alvo);
  if (!r.ok) return;
  sec.cortes = r.cortes;
  desenharCortesSecao();
  $("sec-cortes-res").textContent = r.cortes.length
    ? `${r.cortes.length} corte(s) entre ${numero(r.candidatos, 0)} poço(s) com topos${sec.alvo ? ` que atingem ${sec.alvo}` : ""}. ` +
      "Clique num corte para levar os poços para a seção."
    : `Nenhum corte com 3 ou mais poços nessa direção${sec.alvo ? ` entre os que atingem ${sec.alvo}` : ""}. ` +
      "Aumente a distância da reta ou tente outra direção.";
}

const CORES_CORTES = ["#c2185b", "#6a1b9a", "#00838f", "#ef6c00", "#2e7d32"];

function desenharCortesSecao(escolhido = -1) {
  const ul = limpar($("sec-cortes"));
  if (secMapa.camadaCortes) secMapa.camadaCortes.clearLayers();
  sec.cortes.forEach((c, k) => {
    const cor = CORES_CORTES[k % CORES_CORTES.length];
    if (secMapa.camadaCortes) {
      const ln = L.polyline(c.linha, { color: cor, weight: k === escolhido ? 5 : 3, opacity: escolhido < 0 || k === escolhido ? 0.9 : 0.35 });
      ln.bindTooltip(`Corte ${k + 1} · ${c.encontrados} poço(s)`, { sticky: true });
      ln.on("click", () => usarCorteSecao(k));
      secMapa.camadaCortes.addLayer(ln);
    }
    const b = el("button", "link");
    b.type = "button";
    const bola = el("i", "bola");
    bola.style.background = cor;
    b.append(bola, document.createTextNode(` Corte ${k + 1}: ${c.encontrados} poço(s), ${numero(c.comprimento_km, 1)} km ` +
                                           `(${c.pontas[0]}–${c.pontas[1]})` +
                                           (c.pocos.length < c.encontrados ? `; ${c.pocos.length} escolhidos, espaçados por igual` : "")));
    b.title = c.pocos.join(", ");
    b.onclick = () => usarCorteSecao(k);
    const li = el("li");
    if (k === escolhido) li.classList.add("escolhido");
    li.appendChild(b);
    ul.appendChild(li);
  });
}

function usarCorteSecao(k) {
  const c = sec.cortes[k];
  if (!c) return;
  sec.pocos = c.pocos.slice(0, 20);
  $("sec-ordem").value = "linha";
  desenharListaSecao();
  desenharCortesSecao(k);
  if (secMapa.mapa) secMapa.mapa.fitBounds(L.latLngBounds(c.linha).pad(0.25), { maxZoom: 12 });
  status(`Corte ${k + 1}: ${sec.pocos.length} poço(s) na seção, de ${c.pontas[0]} para ${c.pontas[1]}.`, "ok");
}

// ------------------------------------------------ lista de poços
// 1.8: aceita vários de uma vez (colados), separados por vírgula, ponto e vírgula, espaço ou linha
async function adicionarVariosSecao(texto) {
  const nomes = [...new Set(String(texto || "").split(/[\s,;]+/).map((x) => x.trim()).filter(Boolean))];
  if (!nomes.length) return;
  const r = await chamar(null, "pocos_posicoes", nomes);
  if (!r.ok) return;
  const antes = sec.pocos.length;
  let cheio = false;
  for (const p of r.pocos) {
    if (sec.pocos.includes(p.id)) continue;
    if (sec.pocos.length >= 20) { cheio = true; break; }
    sec.pocos.push(p.id);
  }
  desenharListaSecao();
  const novos = sec.pocos.slice(antes);
  const semTopos = novos.filter((id) => !sec.disponiveis.has(id));
  const partes = [`${novos.length} poço(s) adicionado(s) (${sec.pocos.length} na seção)`];
  if (semTopos.length) partes.push(`entram sem topos: ${semTopos.join(", ")}`);
  if (r.faltam.length) partes.push(`não achei no cadastro: ${r.faltam.join(", ")}`);
  if (cheio) partes.push("a seção chegou a 20 poços, o máximo");
  status(partes.join("; ") + ".", r.faltam.length || semTopos.length || cheio ? "erro" : "ok");
}

function adicionarPocoSecao(id) {
  id = (id || "").trim().toUpperCase();
  if (!id) return;
  if (sec.pocos.includes(id)) { status(`${id} já está na seção.`); return; }
  if (sec.pocos.length >= 20) { status("No máximo 20 poços por seção.", "erro"); return; }
  sec.pocos.push(id);
  desenharListaSecao();
  status(`${id} na seção (${sec.pocos.length} poço(s)).`);
}

function desenharListaSecao() {
  const ol = limpar($("sec-lista"));
  $("sec-n").textContent = sec.pocos.length;
  sec.pocos.forEach((id, i) => {
    const li = el("li");
    const info = sec.disponiveis.get(id);
    const nome = el("span", "sec-nome", id);
    if (info) {
      nome.title = `${info.campo || "sem campo"} · ${info.n_unidades} unidade(s): ${info.siglas || ""}`;
    } else {
      nome.classList.add("sem-topos");
      nome.title = "Sem topos litoestratigráficos no AGP lido";
    }
    const marcas = [];
    if (!info) marcas.push(el("span", "sec-marca", "entra vazio"));
    else if (sec.atingem && !sec.atingem.has(id)) marcas.push(el("span", "sec-marca", `não atinge ${sec.alvo}`));
    const acoes = el("span", "sec-acoes");
    for (const [rot, dica, fn] of [["↑", "Subir", () => moverPocoSecao(i, -1)], ["↓", "Descer", () => moverPocoSecao(i, 1)],
                                   ["×", "Tirar da seção", () => { sec.pocos.splice(i, 1); desenharListaSecao(); }]]) {
      const b = el("button", "sec-mini", rot);
      b.type = "button";
      b.title = dica;
      b.onclick = fn;
      acoes.appendChild(b);
    }
    li.append(nome, ...marcas, acoes);
    ol.appendChild(li);
  });
  $("sec-nome").placeholder = nomePadraoSecao(sec.pocos);
  desenharEscolhidosSecao();
  if (!$("sec-datum-box").hidden) carregarDatumSecao();
}

function nomePadraoSecao(pocos) {
  if (!pocos.length) return "Seção de … a …";
  return pocos.length > 1 ? `Seção de ${pocos[0]} a ${pocos[pocos.length - 1]}` : `Seção de ${pocos[0]}`;
}

function moverPocoSecao(i, d) {
  const j = i + d;
  if (j < 0 || j >= sec.pocos.length) return;
  [sec.pocos[i], sec.pocos[j]] = [sec.pocos[j], sec.pocos[i]];
  desenharListaSecao();
}

async function carregarDatumSecao() {
  const sel = $("sec-datum");
  const atual = sel.value;
  limpar(sel);
  if (sec.pocos.length < 2) return;
  const r = await chamar(null, "secao_unidades", sec.pocos);
  if (!r.ok) return;
  for (const u of r.unidades) {
    const o = document.createElement("option");
    o.value = u.chave;
    o.textContent = `${u.nome} (${u.pocos} de ${sec.pocos.length} poços)`;
    sel.appendChild(o);
  }
  const tem = (ch) => [...sel.options].some((o) => o.value === ch);
  if (tem(atual)) sel.value = atual;
  else if (r.datum && tem(r.datum)) sel.value = r.datum;       // a formação para nivelar, da ficha da bacia
}

async function buscarCorredorSecao() {
  const a = $("sec-a").value.trim(), b = $("sec-b").value.trim();
  if (!a || !b) { status("Escolha os poços das duas pontas.", "erro"); return; }
  const r = await chamar($("sec-corredor"), "secao_corredor", a, b, $("sec-largura").value.replace(",", "."));
  if (!r.ok) return;
  sec.pocos = r.pocos.map((p) => p.id);
  $("sec-ordem").value = "linha";
  desenharListaSecao();
  $("sec-corredor-res").textContent =
    `${r.encontrados} poço(s) a até ${$("sec-largura").value} km da linha de ${numero(r.comprimento_km, 1)} km` +
    (r.encontrados > r.pocos.length ? `; ${r.pocos.length} escolhidos, espaçados por igual.` : ".");
}

// Da linha desenhada no mapa: os poços já vêm na ordem ao longo da linha.
async function receberPocosSecao(ids, comprimento) {
  if (!Array.isArray(ids) || ids.length < 2) return;
  if (!sec.disponiveis.size) await carregarSecao();
  sec.pocos = ids.slice(0, 20);
  $("sec-ordem").value = "linha";
  desenharListaSecao();
  $("sec-corredor-res").textContent = `${sec.pocos.length} poço(s) da linha desenhada no mapa` +
    (comprimento ? ` (${numero(comprimento, 1)} km), na ordem ao longo dela.` : ".");
  await montarSecao();
}

function opcoesSecao() {
  return {
    estilo: $("sec-estilo").value,
    ordem: $("sec-ordem").value, nivel: $("sec-nivel").value, eixo: $("sec-eixo").value,
    datum: $("sec-eixo").value === "nivelado" ? $("sec-datum").value : "",
    espacamento: $("sec-espacamento").value, gr: $("sec-gr").checked, litologia: $("sec-litologia").checked,
    y_topo: $("sec-ytopo").value, y_base: $("sec-ybase").value, limiar: $("sec-limiar").value,
    titulo: $("sec-titulo").value, nome: $("sec-nome").value.trim(),
  };
}

async function montarSecao() {
  if (sec.pocos.length < 2) { status("Escolha ao menos dois poços.", "erro"); return; }
  status("Montando a seção…");
  const r = await chamar($("sec-montar"), "secao_montar", sec.pocos, opcoesSecao());
  if (!r.ok) return;
  mostrarSecao(r);
  status(`“${r.nome}”: ${r.pocos.length} poço(s), ${numero(r.comprimento_km, 1)} km. Fica em Minhas seções.`, "ok");
  carregarHistoricoSecao();
}

function mostrarSecao(r) {
  sec.ultima = r.id;
  $("sec-vazio").hidden = true;
  $("sec-painel").hidden = false;
  $("sec-exportado").textContent = "";
  // o SVG é gerado pelo próprio SIAPP (motor/secao.py), com todo texto escapado
  colocarSvg($("sec-figura"), r.svg);
  // seção larga (muitos poços): tamanho real com rolagem, senão o texto fica ilegível
  const svg = $("sec-figura").querySelector("svg");
  const larga = svg && Number(svg.getAttribute("width")) > $("sec-figura").clientWidth * 1.35;
  $("sec-figura").classList.toggle("ajustada", !larga);
  const ul = limpar($("sec-avisos"));
  for (const a of r.avisos || []) ul.appendChild(el("li", "", a));
  desenharTabelaSecao(r.pocos && r.pocos.length && typeof r.pocos[0] === "object" ? r.pocos : null);
}

function desenharTabelaSecao(pocos) {
  const t = limpar($("sec-tabela"));
  t.dataset.tlOrdem = "nao";                 // o poço só aparece na primeira linha dele
  if (!pocos) { t.appendChild(el("caption", "ajuda", "Abra o CSV para ver os topos desta seção.")); return; }
  const cab = el("tr");
  for (const h of ["Poço", "Distância (km)", "Unidade", "Topo (m)", "Base (m)", "Cota do topo (m)", "Espessura (m)", "Fonte"]) {
    cab.appendChild(el("th", "", h));
  }
  t.appendChild(cab);
  marcarOrigens(t, "secao", { memorial: () => ({ tipo: "secao", argumentos: { id: sec.ultima } }) });
  for (const p of pocos) {
    p.unidades.forEach((u, k) => {
      const tr = el("tr");
      tr.append(el("td", "", k ? "" : p.id), el("td", "", k ? "" : numero(p.x_km, 2)), el("td", "", u.nome),
                el("td", "", numero(u.topo, 1)),
                el("td", "", numero(u.base, 1) + (u.base_atingida ? "" : " (não atingida)")),
                el("td", "", numero(u.cota_topo, 1)),
                el("td", "", u.base == null ? "—" : numero(u.base - u.topo, 1)),
                el("td", "", [u.fonte, u.data !== "01/01/1900" ? u.data : "", u.qualidade].filter(Boolean).join(" · ")));
      t.appendChild(tr);
    });
  }
  const cap = el("caption", "nota-agp-cap");
  const nota = el("details", "nota-agp");
  nota.append(el("summary", "", "O que são \"fonte\" e \"qualidade\" (ex.: \"AGP antigo\", \"questionável\")?"),
              notaFonteAgp(el("div", "nota-agp-texto")));
  cap.appendChild(nota);
  t.appendChild(cap);
}

async function carregarHistoricoSecao() {
  const r = await chamar(null, "secao_execucoes");
  if (!r.ok) return;
  const ul = limpar($("sec-historico"));
  if (!r.execucoes.length) { ul.appendChild(el("li", "ajuda", "Nenhuma ainda. Cada seção montada fica guardada aqui.")); return; }
  for (const h of r.execucoes) {
    const li = el("li");
    if (h.id === sec.ultima) li.classList.add("aberta");
    const b = el("button", "link sec-hist-nome", h.nome);
    b.type = "button";
    b.title = `Reabrir · ${h.pocos.join(", ")}`;
    b.onclick = () => abrirSecaoAnterior(h.id);
    const info = el("span", "ajuda", `${(h.criado_em || "").slice(0, 16).replace("T", " ")} · ${h.pocos.length} poços`);
    const acoes = el("span", "sec-hist-acoes");
    const ren = el("button", "link", "renomear");
    ren.type = "button";
    ren.onclick = () => renomearSecao(h);
    const apg = el("button", "link proj-apagar", "apagar");
    apg.type = "button";
    apg.title = "Mandar esta seção para a Lixeira (as figuras já exportadas ficam)";
    apg.onclick = () => apagarSecao(h);
    acoes.append(ren, apg);
    li.append(b, info, acoes);
    ul.appendChild(li);
  }
}

function renomearSecao(h) {
  const f = el("form");
  const inp = el("input");
  inp.id = "sec-ren-nome";
  inp.value = h.nome;
  inp.maxLength = 120;
  f.appendChild(inp);
  const salvar = async (ev) => {
    if (ev) ev.preventDefault();
    const r = await chamar(null, "secao_renomear", h.id, inp.value);
    if (!r.ok) return;
    fecharDialogo();
    status(`Seção renomeada: “${r.nome}”.`, "ok");
    carregarHistoricoSecao();
  };
  f.onsubmit = salvar;
  abrirDialogo("Renomear a seção", f, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
                                       botaoDialogo("Salvar", "btn", salvar)]);
  inp.select();
}

function apagarSecao(h) {
  const corpo = el("div");
  corpo.appendChild(el("p", "", `“${h.nome}” (${h.pocos.length} poços) sai de Minhas seções e vai para a Lixeira do ` +
                                "Windows: dá para restaurar por lá. As figuras que você já exportou continuam na pasta."));
  abrirDialogo(`Apagar a seção “${h.nome}”?`, corpo, [
    botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo("Mandar para a Lixeira", "btn perigo", async (ev) => {
      const r = await chamar(ev.currentTarget, "secao_apagar", h.id);
      if (!r.ok) return;
      fecharDialogo();
      if (sec.ultima === h.id) {
        sec.ultima = null;
        $("sec-painel").hidden = true;
        $("sec-vazio").hidden = false;
      }
      status(r.como === "lixeira" ? `“${h.nome}” foi para a Lixeira.` : `“${h.nome}” foi apagada.`, "ok");
      carregarHistoricoSecao();
    }),
  ]);
  $("dlg-pe").querySelector(".btn.secundario").focus();   // o padrão (Enter) é não apagar
}

async function abrirSecaoAnterior(ident) {
  const r = await chamar(null, "secao_abrir", ident);
  if (!r.ok) return;
  sec.pocos = r.pocos.slice();
  const p = r.parametros || {};
  for (const [id, k] of [["sec-estilo", "estilo"], ["sec-ordem", "ordem"], ["sec-nivel", "nivel"], ["sec-eixo", "eixo"],
                         ["sec-espacamento", "espacamento"]]) {
    if (p[k]) $(id).value = p[k];
  }
  $("sec-datum-box").hidden = $("sec-eixo").value !== "nivelado";
  $("sec-nome").value = r.nome || "";
  desenharListaSecao();
  mostrarSecao({ ...r, pocos: null });
  carregarHistoricoSecao();
  status(`“${r.nome}” reaberta (sem recalcular).`);
}

async function exportarSecao(botao) {
  if (!sec.ultima) return;
  const r = await chamar(botao, "secao_exportar", sec.ultima, botao.dataset.formato);
  if (r.ok) {
    $("sec-exportado").textContent = `Salvo na pasta do projeto: ${r.arquivo}`;
    status(`Seção exportada: ${r.arquivo}`);
  }
}

function ligarSecao() {
  ligar("sec-form-poco", "onsubmit", (ev) => {
    ev.preventDefault();
    const texto = $("sec-poco").value;
    $("sec-poco").value = "";
    adicionarVariosSecao(texto);
  });
  ligar("sec-limpar", "onclick", () => { sec.pocos = []; desenharListaSecao(); });
  ligar("sec-dados", "onclick", () => procurarDadosDosPocos(sec.pocos, `os ${sec.pocos.length} poço(s) da seção`));
  ligar("sec-corredor", "onclick", buscarCorredorSecao);
  ligar("sec-no-mapa", "onclick", () => irPara("mapa", "iniciarLinhaMapa"));
  ligar("sec-montar", "onclick", montarSecao);
  ligar("sec-memorial", "onclick", () => abrirMemorial("secao", { id: sec.ultima }, $("sec-memorial")));
  ligar("sec-sugerir", "onclick", sugerirCortesSecao);
  ligar("sec-direcao", "onchange", () => { $("sec-angulo-box").hidden = $("sec-direcao").value !== "outra"; });
  ligar("sec-alvo", "onchange", () => {
    sec.alvo = $("sec-alvo").value;
    sec.cortes = [];
    desenharCortesSecao();
    $("sec-cortes-res").textContent = "";
    carregarEscolhaSecao(false);
  });
  // colar uma lista no campo já adiciona (sem precisar do botão)
  ligar("sec-poco", "onpaste", (ev) => {
    const txt = (ev.clipboardData || window.clipboardData).getData("text");
    if (/[\s,;]/.test(txt.trim())) { ev.preventDefault(); adicionarVariosSecao(txt); }
  });
  ligar("sec-ficha", "onclick", () => abrirFichaBacia("", sec.pocos));
  ligar("sec-eixo", "onchange", () => {
    $("sec-datum-box").hidden = $("sec-eixo").value !== "nivelado";
    if (!$("sec-datum-box").hidden) carregarDatumSecao();
  });
  ligar("sec-ajustar", "onclick", () => $("sec-figura").classList.add("ajustada"));
  ligar("sec-real", "onclick", () => $("sec-figura").classList.remove("ajustada"));
  ligar("sec-pasta", "onclick", () => chamar(null, "abrir_pasta_secoes"));
  for (const b of document.querySelectorAll("#sec-painel [data-formato]")) b.onclick = () => exportarSecao(b);
}
