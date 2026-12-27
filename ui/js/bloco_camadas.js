// SIAPP — 6 Modelagem › Camadas: os mapas de topo e de espessura (um, dois lado a lado ou todos) e o mapa em que se
// escolhe um ponto sem poço, em Validar. Quem desenha é o motor (motor/bloco_mapa2d.py); as miniaturas saem da grade.
"use strict";

// de: bloco dos dados abaixo; ponto: [leste, norte] sob o mouse, em metros; par e lado: os dois mapas comparados e o que muda
const cam = { de: "", pedido: null, mapas: [], paletas: [], grade: null, pocos: [], ponto: null, par: [], lado: 0, vez: 0 };

// Os mapas e os valores do bloco atual, uma vez por bloco.
async function carregarMapasDoBloco() {
  const ident = bl.ultimo;
  if (cam.de === ident) return true;
  if (!cam.pedido || cam.pedido.ident !== ident) cam.pedido = { ident, r: chamar(null, "bloco_mapa2d_lista", ident) };
  const r = await cam.pedido.r;
  if (ident !== bl.ultimo) return false;
  if (!r.ok) { cam.pedido = null; return false; }
  if (cam.de === ident) return true;
  Object.assign(cam, { de: ident, mapas: r.mapas, grade: r.grade, pocos: r.pocos, paletas: r.paletas, ponto: null, par: [], lado: 0 });
  const sp = $("bl-m2d-paleta"), antes = sp.value;
  limpar(sp).append(...r.paletas.map((p) => new Option(p.nome, p.chave)));
  if (antes) sp.value = antes;
  valoresDaColuna();
  return true;
}

function mapaDaCamada(chave, qual) {
  return cam.mapas.find((m) => m.chave === chave && (m.tipo === "terreno" || m.tipo === qual));
}

function valorNoPonto(m, [leste, norte]) {
  const g = cam.grade, j = Math.floor((leste - g.xmin) / g.passo_m), i = Math.floor((g.ymax - norte) / g.passo_m);
  return i < 0 || j < 0 || i >= g.ny || j >= g.nx ? null : m.z[i * g.nx + j];
}

// Na coluna: topo e espessura no ponto do mouse ou, sem ele, a média do mapa.
function textoCotaEspessura(it, ponto) {
  if (cam.de !== bl.ultimo) return "";
  const v = (m) => (!m ? null : ponto ? valorNoPonto(m, ponto) : m.media);
  const topo = v(mapaDaCamada(it.chave, "topo")), esp = it.terreno ? null : v(mapaDaCamada(it.chave, "isopaca"));
  if (topo == null && esp == null) return ponto ? "ausente" : it.u ? "sem mapa: poucos poços" : "";
  return [topo == null ? "" : `cota ${numero(topo, 0)} m`, esp == null ? "" : `esp. ${numero(esp, 0)} m`].filter(Boolean).join(" · ");
}

function opcoesMapa2d() {
  const v = (id) => $("bl-m2d-" + id).value, c = (id) => $("bl-m2d-" + id).checked;
  return { intervalo: v("int").replace(",", "."), rotulo_cada: v("rot"), paleta: v("paleta"), inverter: c("inv"), profundidade: c("prof") || c("mesa"),
           desde_mesa: c("mesa"), preencher: c("preencher"), curvas: c("curvas"), pocos: c("pocos"), nomes_pocos: c("nomes"),
           titulo: bl.vistas.camadas === "um" ? v("titulo") : "" };
}

async function desenharTelaCamadas() {
  const vista = bl.vistas.camadas;
  if (cam.ponto) { cam.ponto = null; valoresDaColuna(); }
  if (vista === "pocos") { desenharPocosLado(); carregarMapasDoBloco(); return; }
  if (!(await carregarMapasDoBloco()) || bl.tela !== "camadas" || bl.vistas.camadas !== vista) return;
  if (vista === "dois" && !cam.par.length) {
    // ao lado do mapa escolhido: o outro mapa da mesma formação ou, se não houver, o da formação seguinte
    const este = mapaDaCamada(bl.sel, bl.qual), q = bl.qual === "topo" ? "isopaca" : "topo", par = mapaDaCamada(bl.sel, q);
    const k = cam.mapas.indexOf(este), m = par && par !== este ? par : cam.mapas[k + 1] || cam.mapas[k - 1] || este;
    const outra = m ? [m.chave, m.tipo === "terreno" ? bl.qual : m.tipo] : [bl.sel, q];
    cam.par = [[bl.sel, bl.qual], outra];
  }
  if (vista === "dois") cam.par[cam.lado] = [bl.sel, bl.qual];      // a formação escolhida em outra tela também vale aqui
  marcarCamada();
  for (const b of $("bl-qual-mapa").querySelectorAll("[data-qual]")) marcarBotao(b, b.dataset.qual === bl.qual);
  if (vista === "um") desenharMapa2d();
  if (vista === "dois") desenharDois();
  if (vista === "todos") desenharTodos();
}

// Outra formação na coluna: troca o mapa que está na tela.
function camadaMudou() {
  if (bl.vistas.camadas === "todos") { irTela("camadas", "um"); return; }
  desenharTelaCamadas();
}

function trocarQual(qual) {
  bl.qual = qual;
  desenharTelaCamadas();
}

function tituloDoMapa(chave, qual) {
  const m = mapaDaCamada(chave, qual), t = m ? m.titulo.replace(/ \((cota, )?m\)$/, "") : (bl.modelo.legenda.find((u) => u.chave === chave) || {}).nome || "";
  return t.charAt(0).toUpperCase() + t.slice(1);
}

const semMapa = (chave, qual) => `${qual === "isopaca" ? "Não há mapa de espessura" : "Não há mapa"} de ${(bl.modelo.legenda.find((u) => u.chave === chave) || {}).nome || chave}: ` +
  "poucos poços do bloco têm essa formação.";

// ---------------------------------------------------------------- um mapa: zoom, arraste e leitura
async function desenharMapa2d() {
  const m = mapaDaCamada(bl.sel, bl.qual), vez = ++cam.vez, ident = bl.ultimo;
  $("bl-m2d-titulo-mapa").textContent = tituloDoMapa(bl.sel, bl.qual);
  $("bl-m2d-leitura").textContent = LEITURA_M2D;
  if (!m) {
    limpar($("bl-m2d-fig"));
    bl.m2d = null;
    $("bl-m2d-info").textContent = semMapa(bl.sel, bl.qual);
    return;
  }
  const r = await chamar(null, "bloco_mapa2d", ident, m.nome, opcoesMapa2d(), "");
  if (!r.ok || vez !== cam.vez) return;                         // já escolheram outro
  const mesmoBloco = bl.m2d && bl.m2d.ident === ident;
  colocarSvg($("bl-m2d-fig"), r.svg);
  // os mapas de um bloco têm a mesma moldura: trocar de camada mantém o zoom, para comparar o mesmo lugar
  bl.m2d = { nome: m.nome, ident, leitura: r.leitura, vista: mesmoBloco ? bl.m2d.vista : null };
  $("bl-m2d-info").textContent = `De ${numero(r.min, 1)} a ${numero(r.max, 1)} m, ${r.n_curvas} curvas a cada ${numero(r.intervalo_m, 1)} m.`;
  if (bl.m2d.vista) aplicarVistaM2d(); else ajustarM2d();
}
const LEITURA_M2D = "Passe o mouse para ler o ponto na coluna. Arraste para mover; Ctrl + roda dá zoom.";

function tamanhoSvgM2d() {
  const svg = $("bl-m2d-fig").querySelector("svg");
  if (!svg) return null;
  const vb = svg.viewBox.baseVal;
  return { w: vb.width || svg.width.baseVal.value, h: vb.height || svg.height.baseVal.value, svg };
}

function aplicarVistaM2d() {
  const t = tamanhoSvgM2d(), v = bl.m2d && bl.m2d.vista;
  if (!t || !v) return;
  t.svg.setAttribute("width", t.w);
  t.svg.setAttribute("height", t.h);
  $("bl-m2d-fig").style.transform = `translate(${v.tx}px, ${v.ty}px) scale(${v.s})`;
}

function ajustarM2d() {
  const t = tamanhoSvgM2d(), caixa = $("bl-m2d-vista");
  if (!t || !bl.m2d || !caixa.clientWidth) return;
  const W = caixa.clientWidth, H = caixa.clientHeight;
  const s = Math.min(W / t.w, H / t.h);
  bl.m2d.vista = { s, tx: (W - t.w * s) / 2, ty: (H - t.h * s) / 2 };
  aplicarVistaM2d();
}

function zoomM2d(fator, px, py) {
  const v = bl.m2d && bl.m2d.vista, caixa = $("bl-m2d-vista");
  if (!v) return;
  if (px === undefined) { px = caixa.clientWidth / 2; py = caixa.clientHeight / 2; }
  const s = Math.max(0.2, Math.min(40, v.s * fator)), k = s / v.s;
  v.tx = px - (px - v.tx) * k;
  v.ty = py - (py - v.ty) * k;
  v.s = s;
  aplicarVistaM2d();
}

// Onde o mouse está, em metros do mapa; null fora da área desenhada. Vale com qualquer zoom.
function pontoNoMapa(ev, svg, L) {
  const p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(svg.getScreenCTM().inverse());
  if (p.x < L.x0 || p.y < L.y0 || p.x > L.x0 + L.larg || p.y > L.y0 + L.alt) return null;
  return [L.xmin + (p.x - L.x0) / L.esc, L.ymax - (p.y - L.y0) / L.esc];
}

function lerM2d(ev) {
  const t = tamanhoSvgM2d(), L = bl.m2d && bl.m2d.leitura, saida = $("bl-m2d-leitura");
  if (!L || !t) return;
  const ponto = pontoNoMapa(ev, t.svg, L);
  cam.ponto = ponto;
  valoresDaColuna();
  if (!ponto) { saida.textContent = LEITURA_M2D; return; }
  const [x, y] = ponto, perto = L.pocos.find((p) => Math.hypot(p.x - x, p.y - y) * L.esc * bl.m2d.vista.s < 9);
  const j = Math.min(L.nx - 1, Math.floor((x - L.xmin) / L.passo_m)), i = Math.min(L.ny - 1, Math.floor((L.ymax - y) / L.passo_m)), z = L.z[i * L.nx + j];
  saida.textContent = `Leste ${numero(x, 0)} m · Norte ${numero(y, 0)} m · ${z == null ? "sem valor" : `${numero(z, 1)} m`}${perto ? ` · poço ${perto.nome}` : ""}`;
}

function semPonto() {
  if (!cam.ponto) return;
  cam.ponto = null;
  $("bl-m2d-leitura").textContent = LEITURA_M2D;
  valoresDaColuna();
  for (const c of document.querySelectorAll("#bl-dois .bl-cruz")) c.remove();
}

function ligarMapa2dVista() {
  const caixa = $("bl-m2d-vista");
  let arraste = null;
  caixa.onwheel = (ev) => {
    if (!(ev.ctrlKey || ev.metaKey)) return;                 // sem Ctrl, a página rola
    ev.preventDefault();
    const r = caixa.getBoundingClientRect();
    zoomM2d(ev.deltaY > 0 ? 0.8 : 1.25, ev.clientX - r.left, ev.clientY - r.top);
  };
  caixa.onmousedown = (ev) => {
    if (!bl.m2d || !bl.m2d.vista) return;
    ev.preventDefault();
    caixa.focus({ preventScroll: true });
    arraste = { x: ev.clientX, y: ev.clientY, tx: bl.m2d.vista.tx, ty: bl.m2d.vista.ty };
    caixa.classList.add("arrastando");
  };
  window.addEventListener("mousemove", (ev) => {
    if (!arraste || !bl.m2d || !bl.m2d.vista) return;
    bl.m2d.vista.tx = arraste.tx + ev.clientX - arraste.x;
    bl.m2d.vista.ty = arraste.ty + ev.clientY - arraste.y;
    aplicarVistaM2d();
  });
  window.addEventListener("mouseup", () => { arraste = null; caixa.classList.remove("arrastando"); });
  caixa.onmousemove = lerM2d;
  caixa.onmouseleave = semPonto;
  caixa.ondblclick = (ev) => {
    const r = caixa.getBoundingClientRect();
    if (ev.shiftKey) ajustarM2d(); else zoomM2d(2, ev.clientX - r.left, ev.clientY - r.top);
  };
  caixa.onkeydown = (ev) => {
    const k = ev.key;
    if (k === "+" || k === "=") zoomM2d(1.25);
    else if (k === "-") zoomM2d(0.8);
    else if (k === "0") ajustarM2d();
    else if (k === "[" || k === "ArrowUp") andarNaColuna(-1);
    else if (k === "]" || k === "ArrowDown") andarNaColuna(1);
    else return;
    ev.preventDefault();
  };
  ligar("bl-m2d-mais", "onclick", () => zoomM2d(1.5));
  ligar("bl-m2d-menos", "onclick", () => zoomM2d(1 / 1.5));
  ligar("bl-m2d-ajustar", "onclick", ajustarM2d);
  window.addEventListener("resize", () => { if (bl.m2d && bl.tela === "camadas" && bl.vistas.camadas === "um") ajustarM2d(); });
}

// ---------------------------------------------------------------- dois mapas, com a cruz no mesmo ponto
function desenharCruz(svg, L, ponto) {
  for (const c of svg.querySelectorAll(".bl-cruz")) c.remove();
  if (!ponto) return;
  const x = L.x0 + (ponto[0] - L.xmin) * L.esc, y = L.y0 + (L.ymax - ponto[1]) * L.esc;
  svg.appendChild(noSvg("path", { class: "bl-cruz", d: `M${x - 14} ${y}H${x + 14}M${x} ${y - 14}V${y + 14}` }));
}

async function desenharDois() {
  const vez = ++cam.vez, ident = bl.ultimo, prontos = [], box = $("bl-dois");
  const rs = await Promise.all(cam.par.map(([chave, qual]) => {
    const m = mapaDaCamada(chave, qual);
    return m ? chamar(null, "bloco_mapa2d", ident, m.nome, opcoesMapa2d(), "") : null;
  }));
  if (vez !== cam.vez) return;
  const foco = box.contains(document.activeElement) && document.activeElement.dataset.qual ? [cam.lado, document.activeElement.dataset.qual] : null;
  limpar(box);
  cam.par.forEach(([chave, qual], i) => {
    const s = el("section", i === cam.lado ? "atual" : ""), cab = el("div", "bl-parte-cab"), fig = el("div", "bl-dois-fig");
    const escolher = () => { if (cam.lado !== i) { cam.lado = i; [bl.sel, bl.qual] = cam.par[i]; desenharTelaCamadas(); } };
    if (chave !== "terreno") {
      const g = el("span", "bl-modos");
      for (const [q, t] of [["topo", "Topo"], ["isopaca", "Espessura"]]) {
        const b = botaoDialogo(t, "btn secundario pequeno", (ev) => { ev.stopPropagation(); cam.lado = i; bl.sel = chave; trocarQual(q); });
        b.dataset.qual = q;
        marcarBotao(b, q === qual);
        g.appendChild(b);
      }
      cab.appendChild(g);
    }
    const nome = botaoDialogo(tituloDoMapa(chave, qual), "bl-dois-nome", escolher);
    nome.setAttribute("aria-pressed", String(i === cam.lado));
    nome.title = "Mudar este mapa pela coluna";
    cab.appendChild(nome);
    s.append(cab, fig);
    s.onclick = escolher;
    box.appendChild(s);
    const r = rs[i];
    if (!r) { fig.appendChild(el("p", "ajuda", semMapa(chave, qual))); return; }
    if (!r.ok) return;
    colocarSvg(fig, r.svg);
    const svg = fig.querySelector("svg");
    prontos.push([svg, r.leitura]);
    svg.onmousemove = (ev) => {
      cam.ponto = pontoNoMapa(ev, svg, r.leitura);
      for (const [q, L] of prontos) desenharCruz(q, L, cam.ponto);
      valoresDaColuna();
    };
    svg.onmouseleave = semPonto;
  });
  if (foco) {
    const b = box.children[foco[0]].querySelector(`[data-qual="${foco[1]}"]`);
    if (b) b.focus();
  }
}

// ---------------------------------------------------------------- todos os mapas, em miniatura
function desenharTodos() {
  const box = limpar($("bl-todos")), chaves = colunaDoBloco().filter((c) => c.u).map((c) => c.chave);
  if (bl.qual === "topo" && mapaDaCamada("terreno", "topo")) chaves.unshift("terreno");
  const mapas = chaves.map((c) => mapaDaCamada(c, bl.qual)).filter(Boolean);
  if (!mapas.length) box.appendChild(el("p", "ajuda", "Este bloco não tem mapas de espessura: eles saem do bloco fechado."));
  for (const m of mapas) {
    const b = botaoDialogo("", "bl-mini", () => { bl.sel = m.chave; irTela("camadas", "um"); }), cv = el("canvas");
    b.dataset.mapa = m.nome;
    b.append(el("span", "", tituloDoMapa(m.chave, bl.qual)), cv, el("small", "", `${numero(m.min, 0)} a ${numero(m.max, 0)} m`));
    box.appendChild(b);
    miniatura(cv, m);
  }
}

function corNaPaleta(t) {
  const op = opcoesMapa2d(), p = (cam.paletas.find((x) => x.chave === op.paleta) || cam.paletas[0]).cores;
  const f = Math.max(0, Math.min(1, op.inverter ? 1 - t : t)) * (p.length - 1), k = Math.min(p.length - 2, Math.floor(f));
  const c = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), a = c(p[k]), b = c(p[k + 1]);
  return a.map((v, i) => Math.round(v + (f - k) * (b[i] - v)));
}

function miniatura(cv, m) {
  const { nx, ny, passo_m: passo, xmin, ymax } = cam.grade, e = Math.min(440 / nx, 320 / ny), c = cv.getContext("2d");
  cv.width = 440;
  cv.height = 320;
  const dx = (440 - nx * e) / 2, dy = (320 - ny * e) / 2, o = el("canvas");
  o.width = nx;
  o.height = ny;
  const q = o.getContext("2d"), im = q.createImageData(nx, ny), faixa = m.max - m.min || 1;
  if ($("bl-m2d-preencher").checked) m.z.forEach((v, i) => { if (v !== null) im.data.set([...corNaPaleta((v - m.min) / faixa), 255], i * 4); });
  q.putImageData(im, 0, 0);
  c.imageSmoothingEnabled = false;
  c.drawImage(o, dx, dy, nx * e, ny * e);
  if ($("bl-m2d-curvas").checked && m.max > m.min) curvasDaMiniatura(c, m, dx, dy, e);
  if (!$("bl-m2d-pocos").checked) return;
  c.fillStyle = "#fff";
  c.strokeStyle = "#1c2227";
  c.lineWidth = 1.5;
  for (const p of cam.pocos) {
    c.beginPath();
    c.arc(dx + (p.x - xmin) / passo * e, dy + (ymax - p.y) / passo * e, cam.pocos.length > 80 ? 2 : 4, 0, 7);
    c.fill();
    c.stroke();
  }
}

// Umas seis curvas, sem rótulo: na miniatura, elas só dão a forma. As curvas de verdade são as do mapa grande.
function curvasDaMiniatura(c, m, dx, dy, e) {
  const { nx, ny } = cam.grade, z = m.z, passo = (m.max - m.min) / 7;
  c.strokeStyle = "rgba(28, 34, 39, .7)";
  c.lineWidth = 1.2;
  c.beginPath();
  for (let n = 1; n < 7; n++) {
    const nivel = m.min + n * passo;
    for (let i = 0; i < ny - 1; i++) {
      for (let j = 0; j < nx - 1; j++) {
        const v = [z[i * nx + j], z[i * nx + j + 1], z[(i + 1) * nx + j + 1], z[(i + 1) * nx + j]];
        if (v.includes(null)) continue;
        const canto = [[j, i], [j + 1, i], [j + 1, i + 1], [j, i + 1]], corta = [];
        for (let a = 0; a < 4; a++) {
          const b = (a + 1) % 4;
          if (v[a] > nivel === v[b] > nivel) continue;
          const f = (nivel - v[a]) / (v[b] - v[a]);
          corta.push(canto[a].map((q, k) => q + f * (canto[b][k] - q) + 0.5));
        }
        for (let k = 0; k + 1 < corta.length; k += 2) {
          c.moveTo(dx + corta[k][0] * e, dy + corta[k][1] * e);
          c.lineTo(dx + corta[k + 1][0] * e, dy + corta[k + 1][1] * e);
        }
      }
    }
  }
  c.stroke();
}

// ---------------------------------------------------------------- Validar: o ponto sem poço, escolhido no mapa
async function desenharMapaDoPonto() {
  if (bl.tela !== "validar" || bl.vistas.validar !== "ponto") return;
  const box = $("bl-mapa-ponto");
  if (!(await carregarMapasDoBloco())) return;
  const m = mapaDaCamada(bl.sel, "topo") || cam.mapas.find((x) => x.tipo === "topo"), vez = ++cam.vez;
  if (!m) { limpar(box); return; }
  const r = await chamar(null, "bloco_mapa2d", bl.ultimo, m.nome, { ...opcoesMapa2d(), profundidade: false, desde_mesa: false, titulo: "" }, "");
  if (!r.ok || vez !== cam.vez) return;
  colocarSvg(box, r.svg);
  const svg = box.querySelector("svg"), temSolido = !!(bl.modelo.solido && bl.modelo.solido.ok);
  desenharCruz(svg, r.leitura, bl.prog && [bl.prog.leste, bl.prog.norte]);
  svg.onclick = (ev) => {
    const p = temSolido && pontoNoMapa(ev, svg, r.leitura);
    if (p) preverBloco({ leste: p[0], norte: p[1] });
  };
}

// ---------------------------------------------------------------- salvar e ligar
async function salvarMapa(botao) {
  if (!(await carregarMapasDoBloco())) return;
  const m = mapaDaCamada(bl.sel, bl.qual);
  if (!m) { status(semMapa(bl.sel, bl.qual), "erro"); return; }
  const r = await chamar(botao, "bloco_mapa2d", bl.ultimo, m.nome, opcoesMapa2d(), botao.dataset.salvaMapa);
  if (!r.ok) return;
  $("bl-exportado").textContent = `Salvo na pasta do projeto: ${r.arquivo}`;
  status(`Mapa salvo: ${r.arquivo}`, "ok");
}

function ligarMapasDoBloco() {
  ligarMapa2dVista();
  for (const b of $("bl-qual-mapa").querySelectorAll("[data-qual]")) b.onclick = () => trocarQual(b.dataset.qual);
  for (const b of document.querySelectorAll("[data-salva-mapa]")) b.onclick = () => salvarMapa(b);
  for (const id of ["int", "rot", "paleta", "prof", "mesa", "inv", "preencher", "curvas", "pocos", "nomes", "titulo"]) {
    ligar("bl-m2d-" + id, "onchange", () => desenharTelaCamadas());
  }
}
