// SIAPP — poços lado a lado no bloco montado (6 Modelagem › Camadas › Poços lado a lado): a mesma figura da checagem, com os
// poços que a pessoa escolher no mapinha ou na lista.
"use strict";

const PL_MAX = 8, PL_INICIO = 6;
const pl = { bloco: null, ids: [] };

function pocosComTopo() { return bl.modelo ? bl.modelo.pocos.filter((p) => p.unidades.length) : []; }

// Bloco novo: até seis poços bem espalhados de oeste para leste. O mesmo bloco guarda a escolha.
function prepararPocosLado() {
  if (pl.bloco === bl.ultimo) return;
  const ps = pocosComTopo().sort((a, b) => a.x - b.x), n = Math.min(PL_INICIO, ps.length);
  pl.bloco = bl.ultimo;
  pl.ids = n < 2 ? ps.map((p) => p.id) : Array.from({ length: n }, (_, i) => ps[Math.round(i * (ps.length - 1) / (n - 1))].id);
}

function mudarPocoLado(id) {
  if (pl.ids.includes(id)) pl.ids = pl.ids.filter((x) => x !== id);
  else if (pl.ids.length >= PL_MAX) { status(`Cabem até ${PL_MAX} poços. Tire um para pôr outro.`, "erro"); return; }
  else pl.ids.push(id);
  desenharPocosLado();
}

function desenharPocosLado() {
  prepararPocosLado();
  const todos = pocosComTopo(), ps = todos.filter((p) => pl.ids.includes(p.id)).sort((a, b) => a.x - b.x);
  const daColuna = ps.some((p) => p.unidades.some((u) => u.chave === bl.sel)) ? [bl.sel] : [];
  const mais = limpar($("bl-pl-mais"));
  mais.append(new Option("adicionar poço…", ""), ...todos.filter((p) => !pl.ids.includes(p.id)).map((p) => new Option(p.id, p.id)));
  mais.disabled = pl.ids.length >= PL_MAX || mais.options.length === 1;

  const lista = limpar($("bl-pl-lista"));
  for (const p of ps) {
    const b = botaoDialogo(`${p.id} ×`, "btn secundario pequeno", () => { mudarPocoLado(p.id); $("bl-pl-mais").focus(); });
    b.setAttribute("aria-label", `Tirar ${p.id}`);
    lista.appendChild(b);
  }
  const fig = limpar($("bl-pl-figura"));
  if (!ps.length) fig.appendChild(el("p", "ajuda", "Escolha os poços no mapa ou na lista."));
  else {
    const q = colunasLadoALado(ps, { cor: (u) => u.cor, quais: new Set(daColuna), ligar: true });
    for (const r of q.querySelectorAll(".ck-camada")) {
      r.onclick = () => escolherCamada(r.dataset.chave);
    }
    fig.appendChild(q);
  }
  desenharMapinhaLado(todos);
}

// Onde estão os poços: clique para pôr ou tirar. Pelo teclado, o mesmo se faz na lista ao lado.
function desenharMapinhaLado(todos) {
  const box = limpar($("bl-pl-mapa")), L = 300, A = 220, m = 16;
  const xs = todos.map((p) => p.x), ys = todos.map((p) => p.y), x0 = Math.min(...xs), y1 = Math.max(...ys);
  const lx = Math.max(...xs) - x0, ly = y1 - Math.min(...ys), e = Math.min((L - 2 * m) / (lx || 1e-6), (A - 2 * m) / (ly || 1e-6), 1e6);
  const dx = (L - lx * e) / 2, dy = (A - ly * e) / 2, s = noSvg("svg", { viewBox: `0 0 ${L} ${A}`, "aria-hidden": "true" });
  const r = todos.length > 80 ? 3.5 : 6;
  for (const p of [...todos].sort((a, b) => pl.ids.includes(a.id) - pl.ids.includes(b.id))) {
    const c = noSvg("circle", { cx: dx + (p.x - x0) * e, cy: dy + (y1 - p.y) * e, r, class: "pl-ponto" + (pl.ids.includes(p.id) ? " dentro" : "") });
    c.dataset.poco = p.id;
    c.appendChild(noSvg("title", {}, p.id));
    c.onclick = () => mudarPocoLado(p.id);
    s.appendChild(c);
  }
  box.appendChild(s);
}

function ligarPocosLado() {
  ligar("bl-pl-mais", "onchange", () => { if ($("bl-pl-mais").value) mudarPocoLado($("bl-pl-mais").value); });
}
