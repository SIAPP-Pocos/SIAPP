// SIAPP — Modelagem › Montar: o mapa grande onde se escolhem os poços do bloco e as falhas, com o que ajuda a decidir.
"use strict";

// trazidos: os poços como vieram do campo, do raio ou da bacia; info: o que o motor disse de cada poço (motor/escolha_pocos.py)
const bm = { trazidos: [], passado: [], info: new Map(), comum: null, comparado: false, vizinhos: null, aMais: 0, longe: false, sel: "", vez: 0,
             espera: null, xy: new Map(), raio: 7 };
const BM = { L: 1000, A: 760, margem: 56, perto_m: 150, sozinho_m: 500 };
const CORTE_CORES = ["#e2c98f", "#a9c5a0", "#d99a6c", "#8f9bb8"];

function pocosTrazidos() {
  Object.assign(bm, { trazidos: bl.pocos.slice(), passado: [], sel: "", longe: false, vizinhos: null });
}

function guardarPocosMontar() {
  bm.passado.push(bl.pocos.slice());
  if (bm.passado.length > 100) bm.passado.shift();
}

// Desenha já com o que se sabe e busca de novo: a comparação com os vizinhos muda quando os poços mudam.
function pocosMudaramMapa() {
  desenharMapaMontar();
  clearTimeout(bm.espera);
  bm.vez++;
  if (bl.pocos.length) bm.espera = setTimeout(buscarInfoPocos, 200);
}

async function buscarInfoPocos() {
  const vez = ++bm.vez;
  const r = await chamar(null, "bloco_mapa_pocos", bl.pocos, $("bl-nivel").value, bm.longe);
  if (!r.ok || vez !== bm.vez) return;
  for (const [id, p] of Object.entries(r.pocos)) bm.info.set(id, p);
  Object.assign(bm, { comum: r.comum, comparado: r.comparado });
  if (r.vizinhos) {
    // o que já se sabia de um poço tirado agora há pouco (a diferença para os vizinhos) continua valendo
    for (const [id, p] of Object.entries(r.vizinhos.pocos)) bm.info.set(id, { ...bm.info.get(id), ...p });
    bm.vizinhos = Object.keys(r.vizinhos.pocos);
    bm.aMais = r.vizinhos.a_mais;
  }
  desenharMapaMontar();
}

const temTopos = (id) => bl.onde.has(id);
const ondeEsta = (id) => { const p = bm.info.get(id); return bl.onde.get(id) || (p && p.lat != null ? [p.lat, p.lon] : null); };

function trocarPocoMontar(id) {
  bm.sel = id;
  if (!temTopos(id) && !bl.pocos.includes(id)) {
    marcarPocoMontar();
    status(`${id} ainda não tem topos. Leia o AGP dele no Acervo primeiro.`);
    return;
  }
  mudarPocosMontar(bl.pocos.includes(id) ? bl.pocos.filter((x) => x !== id) : [...bl.pocos, id]);
  status(bl.pocos.includes(id) ? `${id} entrou no bloco.` : `${id} saiu do bloco.`, "ok");
}

function mudarPocosMontar(novos, guardar = true) {
  if (guardar) guardarPocosMontar();
  bl.pocos = novos;
  desenharListaBloco();
  pedirGuia();
}

function kmEntre(a, b) {
  const k = Math.cos((a[0] + b[0]) / 2 * Math.PI / 180);
  return Math.hypot(a[0] - b[0], (a[1] - b[1]) * k) * 111.2;
}

// Metros até o poço do bloco mais próximo, ou null.
function maisPertoMontar(id) {
  const p = ondeEsta(id);
  let m = Infinity;
  if (p) for (const o of bl.pocos) if (o !== id && ondeEsta(o)) m = Math.min(m, kmEntre(p, ondeEsta(o)));
  return Number.isFinite(m) ? m * 1000 : null;
}

function problemaDoPoco(id) {
  const p = bm.info.get(id);
  if (!p || !temTopos(id)) return "";
  if (p.fora) return `Topo de ${p.desvio.nome} ${numero(Math.abs(p.desvio.m), 0)} m ${p.desvio.m > 0 ? "acima" : "abaixo"} do que os vizinhos indicam.`;
  return p.poucos ? `Só ${p.n_topos} ${p.n_topos === 1 ? "formação" : "formações"} com topo; o comum neste bloco é ${bm.comum}.` : "";
}

// Os motivos para manter, conferir ou não se importar. São ajuda para decidir: nada sai do bloco sozinho.
function motivosDoPoco(id) {
  const p = bm.info.get(id) || {}, dentro = bl.pocos.includes(id), out = [];
  if (!temTopos(id)) return [["Falta", "conferir", "Sem topos lidos, ele não ajuda o bloco. Leia o AGP dele no Acervo primeiro."]];
  const perto = maisPertoMontar(id);
  if (p.fora) out.push(["Conferir", "conferir", `${problemaDoPoco(id)} Pode ser topo digitado errado, falha ou estrutura de verdade. Confira o AGP antes de tirar.`]);
  if (p.poucos) out.push(["Conferir", "conferir", `${problemaDoPoco(id)} Ele pouco ajuda nas outras camadas.`]);
  if (perto != null && perto >= BM.sozinho_m && perto >= 2 * espacoTipico()) {
    out.push(["Manter", "manter", `É o único poço num raio de ${distanciaTexto(perto)}. Sem ele, essa parte fica por conta do cálculo.`]);
  }
  const f = dentro && [...fa.lista].sort((a, b) => Boolean(fa.escolhas[b.id]) - Boolean(fa.escolhas[a.id])).find((x) => (x.apoio || []).includes(id));
  if (f) out.push(["Manter", "manter", `É um dos ${fa.minLado} poços de um dos lados de “${f.nome}”. Sem ele, o SIAPP deixa de estimar o deslocamento dessa falha.`]);
  if (perto != null && perto < BM.perto_m && !p.fora && !f) out.push(["Tanto faz", "", `Há outro poço a ${distanciaTexto(perto)}. ${dentro ? "Tirar" : "Pôr"} este muda pouco.`]);
  if (!out.length && dentro && p.desvio) out.push(["Manter", "manter", "Combina com os vizinhos e tem a maioria das formações."]);
  return out;
}

// Distância típica entre poços vizinhos do bloco (mediana), em metros: num bloco de bacia, 500 m não é estar sozinho.
function espacoTipico() {
  const chave = bl.pocos.join();
  if (bm.espacoChave !== chave) {
    const d = bl.pocos.map(maisPertoMontar).filter((x) => x != null).sort((a, b) => a - b);
    Object.assign(bm, { espacoChave: chave, espaco: d.length ? d[Math.floor(d.length / 2)] : 0 });
  }
  return bm.espaco;
}

const distanciaTexto = (m) => (m >= 1000 ? `${numero(m / 1000, 1)} km` : m < 10 ? "menos de 10 m" : `${numero(Math.round(m / 10) * 10, 0)} m`);

// ---------------------------------------------------------------- o mapa
const falhasAbertas = () => $("bl-passo-falhas").open;

function desenharMapaMontar() {
  const box = $("bl-mapa-pocos"), foco = box.contains(document.activeElement);
  limpar(box);
  const ids = [...new Set([...bm.trazidos, ...bl.pocos])].filter(ondeEsta), viz = bm.longe && bm.vizinhos ? bm.vizinhos.filter(ondeEsta) : [];
  $("bl-vazio").hidden = ids.length > 0;
  $("bm").hidden = !ids.length;
  $("bm-titulo").textContent = bl.pocos.length ? `${numero(bl.pocos.length, 0)} poço${bl.pocos.length > 1 ? "s" : ""} no bloco` : "Poços do bloco";
  $("bl-escolhidos-dica").textContent = !ids.length ? "" : (bl.pocos.length < 3 ? "O bloco precisa de ao menos três poços. " : "") +
    (falhasAbertas() ? (fa.lista.length ? "Clique numa linha vermelha para usar a falha." : "Traga as linhas de falha no passo Falhas, ao lado.")
      : "Clique num poço para tirar ou pôr.");
  $("bm-desfazer").disabled = !bm.passado.length;
  $("bm-voltar").textContent = $("bl-modo").value === "campo" ? "Voltar ao campo inteiro" : "Voltar aos poços trazidos";
  $("bm-voltar").disabled = [...bm.trazidos].sort().join() === [...bl.pocos].sort().join();
  $("bm-vizinhos").textContent = bm.longe ? "Só o bloco" : "Mostrar os vizinhos";
  if (!ids.length) return;

  const todos = [...new Set([...ids, ...viz])], pts = todos.map(ondeEsta), las = pts.map((p) => p[0]), los = pts.map((p) => p[1]);
  const la0 = Math.min(...las), la1 = Math.max(...las), lo0 = Math.min(...los), lo1 = Math.max(...los), { L, A, margem } = BM;
  const kx = Math.cos((la0 + la1) / 2 * Math.PI / 180), lx = Math.max((lo1 - lo0) * kx, 0.005), ly = Math.max(la1 - la0, 0.005);
  const e = Math.min((L - 2 * margem) / lx, (A - 2 * margem) / ly), mx = (lo0 + lo1) / 2, my = (la0 + la1) / 2;
  const x = (lo) => L / 2 + (lo - mx) * kx * e, y = (la) => A / 2 - (la - my) * e;
  bm.raio = todos.length > 200 ? 5 : todos.length > 80 ? 7 : 9;
  const s = noSvg("svg", { viewBox: `0 0 ${L} ${A}`, role: "group", tabindex: 0,
    "aria-label": `Mapa dos poços do bloco. Setas passam de um poço a outro; Enter tira ou põe.` });
  for (const f of [...fa.lista].sort((a, b) => Boolean(fa.escolhas[a.id]) - Boolean(fa.escolhas[b.id]))) {
    const d = f.pontos.map((p) => `${x(p[1]).toFixed(1)},${y(p[0]).toFixed(1)}`).join(" ");
    const g = noSvg("g", { class: "fa-linha" + (fa.escolhas[f.id] ? " dentro" : "") });
    g.dataset.linha = f.id;
    g.append(noSvg("polyline", { points: d, class: "fa-alvo" }), noSvg("polyline", { points: d, class: "fa-traco" }), noSvg("title", {}, f.nome));
    g.onclick = () => trocarFalha(f);
    s.appendChild(g);
  }
  bm.xy = new Map();
  const dentro = new Set(bl.pocos);
  for (const id of [...todos].sort((a, b) => dentro.has(a) - dentro.has(b))) {        // os do bloco por cima
    const p = ondeEsta(id), px = x(p[1]), py = y(p[0]);
    bm.xy.set(id, [px, py]);
    const c = noSvg("circle", { cx: px.toFixed(1), cy: py.toFixed(1), r: bm.raio, class: "pl-ponto" + (dentro.has(id) ? " dentro" : "") +
      (!temTopos(id) ? " sem-topos" : problemaDoPoco(id) ? " conferir" : "") });
    c.dataset.poco = id;
    s.appendChild(c);
  }
  if (!bm.xy.has(bm.sel)) bm.sel = "";
  s.append(noSvg("circle", { class: "bm-aro", r: bm.raio + 6 }), noSvg("text", { class: "bm-aro-texto" }));
  s.appendChild(escalaENorte(e / 111.2));
  const doPonto = (ev) => ev.target.dataset && ev.target.dataset.poco;
  s.addEventListener("mouseover", (ev) => { const id = doPonto(ev); if (id && id !== bm.sel) { bm.sel = id; marcarPocoMontar(); } });
  s.addEventListener("click", (ev) => { const id = doPonto(ev); if (id) trocarPocoMontar(id); });
  s.addEventListener("keydown", andarNoMapaMontar);
  box.appendChild(s);
  if (foco) s.focus();
  legendaMontar(viz.length > 0);
  marcarPocoMontar();
  desenharLadoMontar();
}

// Barra de escala (e: pixels por quilômetro) e o norte.
function escalaENorte(e) {
  const m = [50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000].filter((v) => v / 1000 * e <= 220).pop() || 50, w = m / 1000 * e;
  const g = noSvg("g", {}), y = BM.A - 22, xn = BM.L - 34;
  g.append(noSvg("path", { d: `M24 ${y}v8h${w.toFixed(1)}v-8`, class: "bm-sinal" }), noSvg("text", { x: 24, y: y - 6 }, m >= 1000 ? `${numero(m / 1000, 0)} km` : `${m} m`),
    noSvg("path", { d: `M${xn} 54V20M${xn - 8} 31l8 -11l8 11`, class: "bm-sinal" }), noSvg("text", { x: xn, y: 74, "text-anchor": "middle" }, "N"));
  return g;
}

function legendaMontar(comVizinhos) {
  const box = limpar($("bm-legenda"));
  const item = (texto, ...nos) => {
    const s = el("span"), v = noSvg("svg", { viewBox: "0 0 26 14", width: 26, height: 14, "aria-hidden": "true" });
    v.append(...nos);
    s.append(v, texto);
    box.appendChild(s);
  };
  const ponto = (classe) => noSvg("circle", { cx: 13, cy: 7, r: 5.5, class: "pl-ponto " + classe });
  const linha = (classe) => { const g = noSvg("g", { class: "fa-linha " + classe }); g.appendChild(noSvg("polyline", { points: "0,7 26,7", class: "fa-traco" })); return g; };
  item("no bloco", ponto("dentro"));
  if (bl.pocos.some(problemaDoPoco)) item("no bloco, conferir", ponto("dentro conferir"));
  item("fora do bloco", ponto(""));
  if (comVizinhos) item("sem topos lidos", ponto("sem-topos"));
  if (fa.lista.length) { item("falha", linha("")); item("falha usada no bloco", linha("dentro")); }
  if (comVizinhos && bm.aMais) box.appendChild(el("span", "", `Há mais ${numero(bm.aMais, 0)} poços em volta; aqui estão os mais perto.`));
}

// Setas: o poço mais próximo naquela direção. Enter ou espaço: tira ou põe.
function andarNoMapaMontar(ev) {
  if ((ev.key === "Enter" || ev.key === " ") && bm.xy.has(bm.sel)) { ev.preventDefault(); trocarPocoMontar(bm.sel); return; }
  const d = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[ev.key];
  if (!d) return;
  ev.preventDefault();
  const de = bm.xy.get(bm.sel);
  let melhor = de ? "" : bm.xy.keys().next().value, nota = Infinity;
  if (de) {
    for (const [id, p] of bm.xy) {
      const vx = p[0] - de[0], vy = p[1] - de[1], frente = vx * d[0] + vy * d[1], lado = Math.abs(vx * d[1]) + Math.abs(vy * d[0]);
      if (id !== bm.sel && frente > 0 && frente + 2 * lado < nota) { nota = frente + 2 * lado; melhor = id; }
    }
  }
  if (melhor) { bm.sel = melhor; marcarPocoMontar(); }
}

// O poço sob o mouse: o aro e o nome no mapa, e o cartão ao lado. Não refaz o mapa.
function marcarPocoMontar() {
  const aro = $("bl-mapa-pocos").querySelector(".bm-aro"), t = $("bl-mapa-pocos").querySelector(".bm-aro-texto"), p = bm.xy.get(bm.sel);
  if (aro) {
    aro.style.display = t.style.display = p ? "" : "none";
    if (p) {
      const esq = p[0] > BM.L * 0.7, dx = bm.raio + 10;
      aro.setAttribute("cx", p[0]); aro.setAttribute("cy", p[1]);
      t.setAttribute("x", p[0] + (esq ? -dx : dx)); t.setAttribute("y", Math.max(18, p[1] - 8));
      t.setAttribute("text-anchor", esq ? "end" : "start");
      t.textContent = bm.sel;
    }
  }
  cartaoDoPoco();
}

// ---------------------------------------------------------------- ao lado do mapa
function cartaoDoPoco() {
  const box = $("bm-poco"), id = bm.sel;
  const foco = box.contains(document.activeElement) && document.activeElement.id === "bm-trocar";
  limpar(box);
  if (!id || !ondeEsta(id)) {
    box.appendChild(el("p", "", "Passe o mouse num poço para ver as informações. Clique nele para tirar do bloco ou pôr de volta."));
    return;
  }
  const p = bm.info.get(id) || {}, dentro = bl.pocos.includes(id), cab = el("div", "bm-poco-cab"), b = el("button", "btn pequeno");
  b.type = "button";
  b.id = "bm-trocar";
  b.disabled = !dentro && !temTopos(id);
  b.textContent = dentro ? "Tirar do bloco" : temTopos(id) ? "Pôr no bloco" : "Sem topos";
  b.onclick = () => trocarPocoMontar(id);
  cab.append(el("h3", "", id), b);
  const frase = [p.campo ? nomeCampo(p.campo) : "Sem campo", semCaixaAlta(p.resultado) || "sem resultado no cadastro", semCaixaAlta(p.situacao)];
  box.append(cab, el("p", "ajuda", frase.filter(Boolean).join(". ") + "."));
  const dl = el("dl", "bm-dados"), perto = maisPertoMontar(id);
  const dado = (nome, valor, nota, ficha, alerta) => {
    const d = el("div", alerta ? "alerta" : ""), dd = el("dd"), v = el("strong", "", valor);
    if (ficha && /\d/.test(valor)) comOrigem(v, ficha);
    dd.append(v, el("small", "", nota));
    d.append(el("dt", "", nome), dd);
    dl.appendChild(d);
  };
  dado("Formações com topo", !temTopos(id) ? "nenhuma" : p.n_topos == null ? "—" : String(p.n_topos),
    bm.comum && temTopos(id) ? `o comum neste bloco é ${bm.comum}` : "", "bl.mapa_topos", p.poucos);
  const dv = p.desvio;
  dado("Diferença para os vizinhos", dv ? `${dv.m >= 0.5 ? "+" : dv.m <= -0.5 ? "−" : ""}${numero(Math.abs(dv.m), 0)} m` : "—",
    dv ? `no topo de ${dv.nome}` : !temTopos(id) ? "" : !dentro ? "aparece com o poço no bloco" : bm.comparado ? "faltam poços para comparar" :
      bl.pocos.length > 400 ? "não se calcula acima de 400 poços" : "", "bl.desvio", p.fora);
  dado("Poço mais perto no bloco", perto == null ? "—" : distanciaTexto(perto), "em linha reta, na superfície", "bl.mapa_perto");
  dado("Profundidade", p.prof ? `${numero(p.prof, 0)} m` : "sem dado", p.ano ? `perfurado em ${p.ano}` : "sem data no cadastro", "anp.prof_sondador");
  box.appendChild(dl);
  for (const [k, classe, texto] of motivosDoPoco(id)) {
    const m = el("div", "bm-motivo");
    m.append(el("strong", classe, k), el("span", "", texto));
    box.appendChild(m);
  }
  if (foco) b.focus();
}

function desenharLadoMontar() {
  const emFalhas = falhasAbertas(), soFalhas = emFalhas && !$("bl-passo-1").open;
  $("bm-poco").hidden = emFalhas && !bm.sel;
  $("bm-corte").hidden = !emFalhas;
  $("bm-seguir").textContent = soFalhas ? "Voltar aos poços" : "Seguir para Falhas";
  if (emFalhas) desenharCorteDeExemplo();
  listaConferir(soFalhas);
}

function listaConferir(soFalhas) {
  const box = $("bm-conferir"), ids = [...new Set([...bl.pocos, ...bm.trazidos])].filter(problemaDoPoco).sort();
  const foco = box.contains(document.activeElement) ? document.activeElement.dataset.conferir : "";
  limpar(box);
  box.hidden = soFalhas || !ids.length;
  if (box.hidden) return;
  box.appendChild(el("h3", "", "Confira estes antes de montar"));
  for (const id of ids.slice(0, 12)) {
    const d = el("div", "bm-alerta"), t = el("div"), n = el("button", "nome", id), dentro = bl.pocos.includes(id);
    const b = el("button", "btn secundario pequeno", dentro ? "Tirar" : "Pôr");
    n.type = b.type = "button";
    n.title = "Mostrar no mapa";
    n.onclick = () => { bm.sel = id; marcarPocoMontar(); };
    b.dataset.conferir = id;
    b.setAttribute("aria-label", `${dentro ? "Tirar" : "Pôr"} ${id}`);
    b.onclick = () => trocarPocoMontar(id);
    t.append(n, el("small", "", problemaDoPoco(id)));
    d.append(t, b);
    box.appendChild(d);
    if (foco === id) b.focus();
  }
  if (ids.length > 12) box.appendChild(el("p", "ajuda", `E mais ${ids.length - 12}, em laranja no mapa.`));
}

// O que a falha faz com as camadas, num desenho de exemplo. Só o rejeito informado é um número de verdade aqui.
function desenharCorteDeExemplo() {
  const box = limpar($("bm-corte")), id = Object.keys(fa.escolhas).pop(), f = fa.lista.find((x) => x.id === id), e = f && fa.escolhas[id];
  box.appendChild(el("h3", "", "O que muda no bloco"));
  const r = e ? parseFloat(String(e.rejeito_m).replace(",", ".")) : NaN, informado = r > 0;
  const estima = !!f && Math.min(...(f.pocos || [0, 0])) >= fa.minLado, corta = informado || estima;
  const vira = !!f && /leste|^norte$/.test(f.lados[0]), lados = f ? (vira ? [f.lados[1], f.lados[0]] : f.lados) : ["", ""];   // oeste à esquerda
  box.appendChild(el("p", "ajuda", !f ? "Sem falha marcada, as camadas passam lisas de um lado ao outro."
    : informado ? `“${f.nome}” desloca todas as formações em ${numero(r, 0)} m, com o lado ${f.lados[e.alto]} mais alto.`
      : estima ? `“${f.nome}” pode deslocar as camadas. Quanto, e qual lado sobe, o SIAPP estima pelos topos ao montar.`
        : `“${f.nome}” está marcada, mas ainda não corta: faltam poços de um lado para estimar. Informe o rejeito, se souber.`));
  const altoNaEsquerda = informado ? (e.alto === 0) !== vira : true;
  const q = !corta ? 0 : (informado ? Math.max(4, Math.min(26, r * 0.35)) : 14) * (altoNaEsquerda ? 1 : -1), base = [46, 80, 114, 152];
  const linha = (k, a, z, o) => { const t = []; for (let x = a; x <= z; x += 10) t.push(`${x} ${(base[k] + 9 * Math.sin(x / 70) + o).toFixed(1)}`); return t; };
  const lado = (k, a, z, o) => `M${linha(k, a, z, o).concat(base[k + 1] ? linha(k + 1, a, z, o).reverse() : [`${z} 200`, `${a} 200`]).join("L")}Z`;
  const s = noSvg("svg", { viewBox: "0 0 400 204", class: "bm-corte-svg", role: "img", "aria-label": "Corte de exemplo das camadas de um lado e do outro da falha" });
  base.forEach((_, k) => s.appendChild(noSvg("path", { d: lado(k, 0, 200, -q) + lado(k, 200, 400, q), fill: CORTE_CORES[k], class: "camada" })));
  if (f) {
    s.append(noSvg("path", { d: "M200 20V200", class: "falha", "stroke-dasharray": informado ? "none" : "6 5" }), noSvg("text", { x: 4, y: 14 }, lados[0]),
      noSvg("text", { x: 396, y: 14, "text-anchor": "end" }, lados[1]),
      noSvg("text", { x: 200, y: 14, "text-anchor": "middle" }, informado ? `${numero(r, 0)} m` : estima ? "a estimar" : "não corta"));
  }
  box.append(s, el("p", "ajuda", "Desenho de exemplo, com camadas inventadas e altura exagerada."));
}

function ligarMapaMontar() {
  $("bm-vizinhos").onclick = () => {
    bm.longe = !bm.longe;
    $("bm-vizinhos").setAttribute("aria-pressed", String(bm.longe));
    desenharMapaMontar();
    if (bm.longe) buscarInfoPocos();
  };
  $("bm-desfazer").onclick = () => { if (bm.passado.length) mudarPocosMontar(bm.passado.pop(), false); };
  $("bm-voltar").onclick = () => mudarPocosMontar(bm.trazidos.slice());
  $("bm-seguir").onclick = () => {
    const ir = !falhasAbertas() || $("bl-passo-1").open;
    $("bl-passo-falhas").open = ir;
    $("bl-passo-1").open = !ir;
    $(ir ? "bl-passo-falhas" : "bl-passo-1").querySelector("summary").focus();
  };
  $("bl-passo-1").addEventListener("toggle", desenharLadoMontar);
  $("bl-nivel").addEventListener("change", pocosMudaramMapa);
  desenharMapaMontar();
}
