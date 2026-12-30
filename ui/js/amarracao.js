// SIAPP — os poços na linha sísmica em tempo: topos na seção, de onde vem o tempo de cada poço e o ajuste com o sismograma
// (motor/tempo.py). As três telas ficam na janela da linha (ui/js/sismica.js).
"use strict";

const am = { dados: null, ajuste: 0, cores: new Map(), sis: null, poco: "", vez: 0, imagem: null };
const AM_CORES = ["#e8a100", "#2f9e44", "#c2410c", "#a21caf", "#0b7285", "#1d4ed8", "#be123c", "#4d7c0f", "#7c3aed", "#9a5b13", "#e11d9b", "#0891b2", "#64748b", "#111827"];
const AM_ABAS = ["Poços na linha", "Tempo de cada poço", "Ajustar com o sismograma"];
const AM_TIPOS = { agp: "Tabela do AGP", checkshot: "Sísmica de poço (SEG-Y)" };
const AM_FORMACOES = "", AM_TODOS = "*";
const AM_BOTAO_MS = 60;                                          // até onde o botão procura
const amPorTempo = () => ls.info && ls.info.unidade !== "m";
const amPoco = (id) => am.dados && am.dados.pocos.find((p) => p.poco === id);
const sinalMs = (v) => (v > 0 ? "+" : v < 0 ? "−" : "") + numero(Math.abs(v), 0) + " ms";

function esquecerAmarracao() {
  Object.assign(am, { dados: null, ajuste: 0, sis: null, poco: "", imagem: null });
  am.cores.clear();
}

// ------------------------------------------------------------------ as abas da janela
function abasAmarracao(partes) {
  const nav = el("div", "sub-topo ls-abas");
  nav.setAttribute("role", "tablist");
  AM_ABAS.forEach((nome, k) => {
    const b = botaoDialogo(nome, "sub-btn", () => irAbaLs(k));
    b.id = `ls-aba-${k}`;
    b.setAttribute("role", "tab");
    nav.appendChild(b);
    partes[k].id = `ls-parte-${k}`;
    partes[k].setAttribute("role", "tabpanel");
  });
  return nav;
}

function irAbaLs(k) {
  if (!$("ls-aba-0")) return;
  ls.aba = k;
  AM_ABAS.forEach((_n, i) => {
    $(`ls-aba-${i}`).classList.toggle("ativa", i === k);
    $(`ls-aba-${i}`).setAttribute("aria-selected", String(i === k));
    $(`ls-parte-${i}`).hidden = i !== k;
  });
  if (k === 0) { mostrarControlesAm(); pintarSismica(); }
  if (k === 1) telaTempos();
  if (k === 2) telaAjuste();
}

function faltaLinhaNoMapa(cx) {
  limpar(cx).appendChild(el("p", "ajuda", "O SIAPP ainda não sabe que poços estão nesta linha. Em Poços na linha, confira o sistema das coordenadas e clique em " +
    "Pôr no mapa e achar os poços."));
  cx.appendChild(botaoDialogo("Ir para Poços na linha", "btn secundario pequeno", () => irAbaLs(0)));
}

async function carregarAmarracao() {
  if (!amPorTempo() || !ls.mapa) return false;
  const vez = ++am.vez, r = await chamar(null, "sismica_amarrar", { ...ls.sistema, ate_km: ls.ateKm });
  if (vez !== am.vez || !r.ok || !(await carregarOrigens())) return false;
  const primeira = !am.dados;
  am.dados = r;
  if (primeira) am.ajuste = r.ajuste_ms;
  coresDosTopos();
  if (!amPoco(am.poco)) am.poco = "";
  return true;
}

// uma cor por nome, na ordem de profundidade; formações primeiro, para as mais usadas não repetirem cor
function coresDosTopos() {
  am.cores.clear();
  const soma = new Map();
  for (const p of am.dados.pocos) for (const t of p.topos) {
    const s = soma.get(t.nome) || { n: 0, md: 0, f: t.nivel === "F" };
    s.n += 1; s.md += t.md;
    soma.set(t.nome, s);
  }
  [...soma].sort((a, b) => (b[1].f - a[1].f) || a[1].md / a[1].n - b[1].md / b[1].n)
    .forEach(([nome], k) => am.cores.set(nome, AM_CORES[k % AM_CORES.length]));
}

// Poço sem topo lido só enche a figura: fica de fora até a pessoa pedir.
function pocosNaTela() {
  const com = am.dados.pocos.filter((p) => p.topos.length || p.tem_tabela);
  return ls.semTopos || !com.length ? am.dados.pocos : com;
}

function toposNaTela(p) {
  const q = ls.formacao || AM_FORMACOES, com = p.topos.filter((t) => t.twt !== null), vistos = new Set();
  const quer = (t) => (q === AM_TODOS ? true : q === AM_FORMACOES ? t.nivel === "F" || !t.nivel : t.nome === q);
  return com.filter((t) => quer(t) && !vistos.has(t.nome) && vistos.add(t.nome));      // o mesmo nome, só no topo mais raso
}

// ------------------------------------------------------------------ 1. poços na linha
function mostrarControlesAm() {
  const cx = $("ls-am");
  if (!cx) return;
  limpar(cx);
  cx.hidden = !am.dados || !am.dados.pocos.length;
  if (cx.hidden) return;
  const nomes = [...am.cores.keys()].filter((n) => am.dados.pocos.some((p) => p.topos.some((t) => t.nome === n && t.twt !== null)));
  const linha = el("div", "linha ls-barra");
  const sel = escolhaLs("Topos", "ls-formacao", [[AM_FORMACOES, "só as formações"], [AM_TODOS, "todos"], ...nomes.map((n) => [n, n])], AM_FORMACOES);
  if (nomes.includes(ls.formacao) || ls.formacao === AM_TODOS) sel.querySelector("select").value = ls.formacao;
  else ls.formacao = AM_FORMACOES;
  sel.querySelector("select").onchange = (e) => { ls.formacao = e.target.value; legendaTopos(); pintarSismica(); };
  linha.append(sel, controleAjuste("ls-ajuste", () => { pintarSismica(); }));
  const comSis = am.dados.pocos.filter((p) => p.fonte && p.tem_sonico);
  if (comSis.length) {
    const alvo = am.poco || (comSis.find((p) => p.tem_tabela) || comSis[0]).poco, l = el("label", "ls-marca"), c = document.createElement("input");
    c.type = "checkbox"; c.id = "ls-com-sis"; c.checked = Boolean(ls.comSis && am.sis);
    c.onchange = async () => {
      ls.comSis = c.checked;
      if (c.checked && !am.sis) { am.poco = alvo; ls.comSis = await calcularNaLinha(null); c.checked = ls.comSis; }
      pintarSismica();
    };
    l.append(c, ` Sismograma no ${alvo}`);
    linha.appendChild(l);
  }
  const mudos = am.dados.pocos.filter((p) => !p.topos.length && !p.tem_tabela).length;
  if (mudos && mudos < am.dados.pocos.length) {
    const l = el("label", "ls-marca"), c = document.createElement("input");
    c.type = "checkbox"; c.id = "ls-sem-topos"; c.checked = Boolean(ls.semTopos);
    c.onchange = () => { ls.semTopos = c.checked; legendaTopos(); pintarSismica(); };
    l.append(c, ` Mostrar também ${contar(mudos, "poço sem topos lidos", "poços sem topos lidos")}`);
    linha.appendChild(l);
  }
  cx.append(linha);
  const leg = el("div", "ls-legenda");
  leg.id = "ls-legenda";
  cx.appendChild(leg);
  legendaTopos();
}

function legendaTopos() {
  const cx = $("ls-legenda");
  if (!cx) return;
  limpar(cx);
  const pocos = pocosNaTela(), nomes = new Set(pocos.flatMap((p) => toposNaTela(p).map((t) => t.nome)));
  for (const [n, cor] of am.cores) {
    if (!nomes.has(n)) continue;
    const s = el("span", "ls-cor"), i = el("i");
    i.style.background = cor;
    s.append(i, n);
    cx.appendChild(s);
  }
  const semTempo = pocos.filter((p) => !p.fonte).length, chave = (classe, texto) => {
    const s = el("span", "ls-cor");
    s.append(el("i", classe), texto);
    cx.appendChild(s);
  };
  if (pocos.some((p) => p.fonte && p.fonte.de === p.poco)) chave("cheia", "tempo medido no próprio poço");
  if (pocos.some((p) => p.fonte && p.fonte.de !== p.poco)) chave("tracejada", "tempo emprestado de outro poço");
  if (pocos.some((p) => p.erro)) chave("barra", "quanto o topo pode sair do lugar");
  if (semTempo) chave("apagada", `sem tempo (${semTempo})`);
}

function controleAjuste(id, aoMudar) {
  const l = el("label", "ls-ajuste"), i = document.createElement("input"), b = el("b", "", sinalMs(am.ajuste));
  const g = el("button", "btn secundario pequeno", "Guardar o ajuste");
  i.type = "range"; i.id = id; i.min = -200; i.max = 200; i.step = 2; i.value = am.ajuste;
  b.id = `${id}-valor`;
  g.type = "button"; g.id = `${id}-guardar`;
  const mostrar = () => { b.textContent = sinalMs(am.ajuste); g.hidden = am.ajuste === am.dados.ajuste_ms; };
  i.oninput = () => { am.ajuste = Number(i.value); mostrar(); aoMudar(); };
  g.onclick = async () => { await guardarAjuste(g); mostrar(); };
  const t = el("span", "", "Ajuste do tempo: ");
  t.appendChild(b);
  l.append(comOrigem(t, "am.ajuste"), i);
  const cx = el("span", "ls-ajuste-cx");
  cx.append(l, g);
  cx.atualizar = () => { i.value = am.ajuste; mostrar(); };
  mostrar();
  return cx;
}

async function guardarAjuste(botao) {
  const r = await chamar(botao, "sismica_guardar_ajuste", am.ajuste);
  if (!r.ok) return false;
  Object.assign(am.dados, { ajuste_ms: r.ajuste_ms, ajuste_autor: r.ajuste_autor, ajustado_em: r.ajustado_em });
  status(`Ajuste de ${sinalMs(r.ajuste_ms)} guardado. Vale para os poços desta linha.`, "ok");
  if ($("am-guardado")) $("am-guardado").replaceWith(quemAjustou());
  return true;
}

// Desenha poços, topos e o sismograma sobre a seção. `x(traço)` e `y(tempo)` são da figura; `area`: {esq, dir, topo, base}.
function pintarPocosAm(g, x, y, area, f) {
  const visivelNo = pocosNaTela().filter((p) => p.traco >= f.traco0 && p.traco <= f.traco1), rotulos = [];
  const aj = am.ajuste, livre = [-Infinity, -Infinity], dentro = (t) => t >= f.t0 && t <= f.t1;
  const uma = ls.formacao && ls.formacao !== AM_TODOS;
  // os nomes dos poços medidos têm a preferência
  const ordem = [...visivelNo].sort((a, b) => (Number(b.tem_tabela) - Number(a.tem_tabela)) || a.traco - b.traco), ocupado = [[], []];
  g.save();
  for (const p of ordem) {
    const px = x(p.traco), proprio = p.fonte && p.fonte.de === p.poco, fim = p.niveis.length ? p.niveis.filter(([md]) => !p.pf || md <= p.pf).pop() : null;
    const yFim = fim ? Math.min(area.base, Math.max(area.topo, y(fim[1] + aj))) : area.topo + 26;
    g.setLineDash([]);
    g.strokeStyle = proprio ? "rgba(255,255,255,.9)" : "rgba(255,255,255,.6)"; g.lineWidth = 4;
    g.beginPath(); g.moveTo(px, area.topo - 8); g.lineTo(px, yFim); g.stroke();
    g.strokeStyle = proprio ? "#111827" : p.fonte ? "#4b5563" : "#9aa3ab"; g.lineWidth = 1.8;
    g.setLineDash(proprio ? [] : p.fonte ? [6, 4] : [2, 3]);
    g.beginPath(); g.moveTo(px, area.topo - 8); g.lineTo(px, yFim); g.stroke();
    g.setLineDash([]);
    g.font = `${proprio ? 700 : 400} 11px Segoe UI, Arial, sans-serif`;
    const larg = g.measureText(p.poco).width, x0 = Math.min(Math.max(px - larg / 2, 2), area.dir - larg);
    const fila = ocupado.findIndex((o) => o.every(([a, b]) => x0 > b + 6 || x0 + larg < a - 6));
    if (fila >= 0) {
      ocupado[fila].push([x0, x0 + larg]);
      g.fillStyle = proprio ? "#111827" : "#4b5563"; g.textAlign = "left";
      g.fillText(p.poco, x0, area.topo - 26 - fila * 13);
    }
  }
  g.beginPath(); g.rect(area.esq, area.topo, area.dir - area.esq, area.base - area.topo); g.clip();
  for (const p of ordem) {
    const px = x(p.traco), proprio = p.fonte && p.fonte.de === p.poco;
    for (const t of toposNaTela(p)) {
      const ms = t.twt + aj, cor = am.cores.get(t.nome);
      if (!dentro(ms)) continue;
      if (p.erro) {
        g.strokeStyle = cor; g.globalAlpha = 0.75; g.lineWidth = 1.8;
        g.beginPath();
        for (const d of [-p.erro.ms, p.erro.ms]) { g.moveTo(px - 5, y(ms + d)); g.lineTo(px + 5, y(ms + d)); }
        g.moveTo(px, y(ms - p.erro.ms)); g.lineTo(px, y(ms + p.erro.ms)); g.stroke();
        g.globalAlpha = 1;
      }
      g.fillStyle = "#fff"; g.fillRect(px - 12, y(ms) - 4, 24, 8);
      g.fillStyle = cor; g.fillRect(px - 11, y(ms) - 2.5, 22, 5);
      if (proprio || (uma && !rotulos.length)) rotulos.push([t.nome, px, y(ms), cor]);
    }
  }
  if (ls.comSis && am.sis) {
    const p = amPoco(am.sis.poco), s = am.sis.sismograma, m = Math.max(...s.sintetico.map(Math.abs), 1e-9);
    if (p && p.traco >= f.traco0 && p.traco <= f.traco1) {
      g.strokeStyle = "#c81e1e"; g.lineWidth = 1.4; g.beginPath();
      s.tempo.forEach((t, i) => g.lineTo(x(p.traco) + 28 + (s.sintetico[i] / m) * 13, y(t + aj)));
      g.stroke();
    }
  }
  placasTopos(g, rotulos, area);
  g.restore();
}

// nomes ao lado do poço, sem um cobrir o outro
function placasTopos(g, rotulos, area) {
  const postos = [];
  g.font = "600 11.5px Segoe UI, Arial, sans-serif";
  g.textBaseline = "middle"; g.textAlign = "left";
  for (const [nome, px, yy, cor] of rotulos.sort((a, b) => a[2] - b[2])) {
    const larg = g.measureText(nome).width + 8, x0 = px - 16 - larg < area.esq ? px + 16 : px - 16 - larg;
    let y0 = yy;
    for (const q of postos) if (x0 < q.x1 && x0 + larg > q.x0 && Math.abs(y0 - q.y) < 17) y0 = q.y + 17;
    if (y0 > area.base - 6) continue;
    postos.push({ x0, x1: x0 + larg, y: y0 });
    g.fillStyle = "rgba(255,255,255,.93)"; g.fillRect(x0, y0 - 8.5, larg, 17);
    g.fillStyle = cor; g.fillText(nome, x0 + 4, y0);
  }
}

// ---- o cartão que segue o mouse, o mesmo de Perfis
function cartaoAm(ev, titulo, extra, linhas) {
  let c = $("ls-cartao");
  if (!c) { c = el("div", "pf-leitura ls-cartao"); c.id = "ls-cartao"; document.body.appendChild(c); }
  limpar(c);
  const cab = el("div", "pf-leit-cab");
  cab.appendChild(el("strong", "", titulo));
  if (extra) cab.appendChild(el("span", "", extra));
  c.appendChild(cab);
  for (const [r, v] of linhas) {
    const d = el("div", "ls-cartao-linha");
    d.append(el("span", "", r), el("b", "", v));
    c.appendChild(d);
  }
  c.hidden = false;
  posicionarCartao(c, ev.clientX, ev.clientY);
}

function esconderCartaoAm() { if ($("ls-cartao")) $("ls-cartao").hidden = true; }

function entre(pares, v, de, para) {
  for (let i = 1; i < pares.length; i++) {
    const a = pares[i - 1], b = pares[i];
    if (v >= a[de] && v <= b[de]) return a[para] + (b[para] - a[para]) * (v - a[de]) / ((b[de] - a[de]) || 1);
  }
  return null;
}

function textoFonte(p) {
  if (!p.fonte) return "sem tempo";
  return p.fonte.de === p.poco ? "medido no poço" : `do ${p.fonte.de}, a ${numero(p.fonte.km, 1)} km`;
}

function lerPocoAm(ev, traco, ms, porTraco) {
  if (!am.dados) { esconderCartaoAm(); return; }
  let p = null;
  for (const q of pocosNaTela()) if (!p || Math.abs(q.traco - traco) < Math.abs(p.traco - traco)) p = q;
  if (!p || Math.abs(p.traco - traco) * porTraco > 18) { esconderCartaoAm(); return; }
  const md = entre(p.niveis, ms - am.ajuste, 1, 0), linhas = [["Distância da linha", `${numero(p.km * 1000, 0)} m`], ["Tempo", `${numero(ms, 0)} ms`]];
  if (p.fonte) {
    linhas.push(["Profundidade", md === null ? "fora da tabela" : `${numero(md, 0)} m`]);
    const u = md === null ? null : p.topos.filter((t) => t.md <= md && (t.nivel === "F" || !t.nivel)).pop();
    const perto = md === null ? null : p.topos.reduce((m, t) => (Math.abs(t.md - md) < Math.abs((m ? m.md : 1e9) - md) ? t : m), null);
    if (u) linhas.push(["Formação", u.nome]);
    if (perto) linhas.push(["Topo mais perto", `${perto.nome}, a ${numero(perto.md, 0)} m`]);
    if (p.erro) linhas.push(["Pode sair do lugar", `até ${numero(p.erro.ms, 0)} ms`]);
  }
  linhas.push(["Origem do tempo", textoFonte(p)]);
  cartaoAm(ev, p.poco, "", linhas);
}

// ------------------------------------------------------------------ 2. de onde vem o tempo
function telaTempos() {
  const cx = $("ls-parte-1");
  if (!am.dados) { faltaLinhaNoMapa(cx); return; }
  limpar(cx);
  const d = am.dados;
  cx.append(el("h3", "", "De onde vem o tempo de cada poço"), el("p", "ajuda", "O AGP de alguns poços traz uma tabela de profundidade e tempo, feita com sísmica de " +
    `poço. Neste projeto, ${contar(d.n_tabelas, "poço tem", "poços têm")} uma que serve. Quem não tem usa a do poço mais perto, a até ${numero(d.empresta_km, 0)} km, até você trocar.`));
  if (!d.pocos.length) { cx.appendChild(el("p", "ajuda", "Nenhum poço perto desta linha. Em Poços na linha, aumente a distância.")); return; }
  const t = el("table", "ag-tabela"), th = el("thead"), tr = el("tr"), tb = el("tbody");
  t.dataset.tlChave = "sismica-tempo"; t.dataset.tlBusca = "nao";
  for (const c of ["Poço", "Distância da linha", "Tempo", "De onde vem", "Quanto pode errar"]) tr.appendChild(el("th", "", c));
  th.appendChild(tr);
  for (const p of d.pocos) {
    const ln = el("tr"), proprio = p.fonte && p.fonte.de === p.poco, dist = el("td", "", `${numero(p.km * 1000, 0)} m`), selo = el("td");
    ln.dataset.poco = p.poco;
    dist.dataset.valor = p.km;
    selo.appendChild(p.fonte ? seloOrigem(proprio ? "medido" : "aproximado") : el("span", "ajuda", "sem tempo"));
    ln.append(el("td", "ls-poco", p.poco), dist, selo, celulaFonte(p, proprio));
    const e = el("td", "", !p.fonte ? "—" : proprio ? "só o erro da medida" : p.erro ? `até ${numero(p.erro.ms, 0)} ms, uns ${numero(p.erro.metros, 0)} m` : "não dá para estimar aqui");
    e.dataset.valor = !p.fonte ? 1e9 : proprio ? 0 : p.erro ? p.erro.ms : 1e6;
    ln.appendChild(e);
    tb.appendChild(ln);
  }
  t.append(th, tb);
  cx.appendChild(cartaoTabela(marcarOrigens(t, "amarracao")));
  const lado = el("div", "ls-lado");
  lado.append(graficoTabelas(), painelConferir());
  cx.append(lado, comoLer(textoDiferencas(), "Como sabemos quanto pode errar"));
}

function celulaFonte(p, proprio) {
  const td = el("td"), tab = am.dados.tabelas.find((x) => x.poco === p.poco);
  if (proprio) {
    td.textContent = AM_TIPOS[p.fonte.tipo] + (p.n_niveis < p.n_total ? `, ${p.n_niveis} de ${p.n_total} níveis` : `, ${p.n_niveis} níveis`);
    return td;
  }
  const s = document.createElement("select"), escolhido = p.fonte ? p.fonte.de : "nenhuma";
  s.setAttribute("aria-label", `Tempo do ${p.poco}`);
  if (p.fonte && !p.opcoes.some((o) => o.poco === escolhido)) s.appendChild(new Option(`${escolhido}, a ${numero(p.fonte.km, 1)} km`, escolhido));
  for (const o of p.opcoes) s.appendChild(new Option(`${o.poco}, a ${numero(o.km, 1)} km`, o.poco));
  s.appendChild(new Option("Não mostrar na linha", "nenhuma"));
  s.value = escolhido;
  s.onchange = async () => { const r = await chamar(null, "sismica_tempo_fonte", p.poco, s.value); if (r.ok) await refazerTempos(p.poco); else s.value = escolhido; };
  td.appendChild(s);
  const motivo = p.motivo || (tab && tab.motivo);
  if (motivo) td.appendChild(el("div", "ajuda", `O AGP deste poço tem uma tabela, mas ela não serve: ${motivo}.`));
  return td;
}

async function refazerTempos(poco) {
  if (am.sis && (am.sis.poco === poco || (am.sis.fonte && am.sis.fonte.de === poco))) am.sis = null;
  if (await carregarAmarracao() && ls.aba === 1) telaTempos();
}

function textoDiferencas() {
  const com = am.dados.faixas.filter((f) => f.ms !== null);
  const base = "O SIAPP compara, duas a duas, as tabelas dos poços deste projeto na mesma profundidade vertical. A diferença é o que se erraria usando uma no lugar da outra. ";
  if (!com.length) return base + "Aqui não há dois poços com tabela a menos de 20 km um do outro, então não dá para estimar.";
  return base + com.map((f) => `Até ${numero(f.ate_km, 0)} km: ${contar(f.pares, "par", "pares")} de poços, diferença de até ${numero(f.ms, 0)} ms`).join(". ") +
    ". Com poucos poços, é uma ideia do tamanho do erro, não uma garantia. Os metros usam a velocidade média da tabela emprestada.";
}

const corTabela = (t) => (t.conferir ? "var(--laranja-letra)" : t.usada ? "var(--azul-letra)" : "var(--suave)");

function graficoTabelas() {
  const cx = el("div", "ls-quadro"), tabs = am.dados.tabelas.filter((t) => t.niveis.length);
  cx.append(el("h3", "", "As tabelas da bacia"), el("p", "ajuda", "Em azul, as usadas nesta linha. Curvas próximas entre si são bom sinal. Em laranja, a que precisa de conferência."));
  if (!tabs.length) { cx.appendChild(el("p", "ajuda", "Nenhuma tabela de tempo por aqui. Ela vem do AGP: leia os da bacia em Acervo › Levantamento.")); return cx; }
  const W = 560, H = 360, E = 58, B = 40, tMax = Math.max(...tabs.map((t) => t.niveis[t.niveis.length - 1][1])), zMax = Math.max(...tabs.map((t) => t.niveis[t.niveis.length - 1][0]));
  const X = (t) => E + (t / tMax) * (W - E - 14), Y = (z) => 10 + (z / zMax) * (H - B - 10);
  const svg = svgEl("svg", { viewBox: `0 0 ${W} ${H}`, class: "ls-svg", role: "img", "aria-label": "Profundidade por tempo dos poços com tabela" });
  const texto = (x, y, s, ancora, extra = {}) => { const t = svgEl("text", { x, y, "text-anchor": ancora, class: "si-txt", ...extra }); t.textContent = s; svg.appendChild(t); };
  for (let t = 0, p = passoGrade(tMax); t <= tMax; t += p) {
    svg.appendChild(svgEl("line", { x1: X(t), x2: X(t), y1: 10, y2: H - B, class: "si-grade" }));
    texto(X(t), H - B + 15, numero(t, 0), "middle");
  }
  for (let z = 0, p = passoGrade(zMax); z <= zMax; z += p) {
    svg.appendChild(svgEl("line", { x1: E, x2: W - 14, y1: Y(z), y2: Y(z), class: "si-grade" }));
    texto(E - 6, Y(z) + 4, numero(z, 0), "end");
  }
  texto((E + W) / 2, H - 6, "Tempo de ida e volta (ms)", "middle");
  texto(13, (H - B) / 2, "Profundidade vertical (m)", "middle", { transform: `rotate(-90 13 ${(H - B) / 2})` });
  for (const t of [...tabs].sort((a, b) => (a.usada + 2 * a.conferir) - (b.usada + 2 * b.conferir))) {
    const pontos = t.niveis.map(([z, ms]) => `${X(ms).toFixed(1)},${Y(z).toFixed(1)}`).join(" ");
    const forte = t.usada || t.conferir, l = svgEl("polyline", { points: pontos, fill: "none", "stroke-width": forte ? 2.4 : 1.2, opacity: forte ? 1 : 0.6 });
    l.style.stroke = corTabela(t);
    const alvo = svgEl("polyline", { points: pontos, fill: "none", stroke: "transparent", "stroke-width": 12, "data-poco": t.poco });
    alvo.onpointermove = (ev) => {
      const r = svg.getBoundingClientRect(), ms = ((ev.clientX - r.left) / r.width * W - E) / (W - E - 14) * tMax, z = entre(t.niveis, ms, 1, 0);
      l.setAttribute("stroke-width", 4);
      cartaoAm(ev, t.poco, "", [["Tempo", `${numero(ms, 0)} ms`], ["Profundidade vertical", z === null ? "—" : `${numero(z, 0)} m`],
        ["Níveis usados", `${t.niveis.length} de ${t.total}`]]);
    };
    alvo.onpointerleave = () => { l.setAttribute("stroke-width", forte ? 2.4 : 1.2); esconderCartaoAm(); };
    svg.append(l, alvo);
  }
  cx.appendChild(svg);
  return cx;
}

function painelConferir() {
  const cx = el("div", "ls-quadro"), agp = am.dados.tabelas.filter((t) => t.fonte === "agp" && t.niveis.length);
  const conferir = agp.filter((t) => t.conferir || t.escolhido), fora = agp.filter((t) => t.fora.some((x) => x.motivo !== "repetido"));
  cx.append(el("h3", "", conferir.length ? "Confira só ida ou ida e volta" : "Só ida ou ida e volta?"), el("p", "ajuda", "O AGP não diz se o tempo é só de ida ou de ida e volta. O SIAPP descobre " +
    "pela velocidade: a média até o fundo costuma passar de 2.500 m/s."));
  const ok = agp.filter((t) => !t.conferir && !t.escolhido && t.velocidade_ida), v = ok.map((t) => t.velocidade_ida);
  if (ok.length) cx.appendChild(el("p", "", `${contar(ok.length, "tabela", "tabelas")} como só ida: ` + (ok.length === 1 ? `${numero(v[0], 0)} m/s.` : `${numero(Math.min(...v), 0)} a ${numero(Math.max(...v), 0)} m/s.`)));
  for (const t of conferir) {
    const l = el("div", "ls-conferir"), s = escolhaLs(t.poco, `ls-sentido-${t.poco}`, [["", "como o SIAPP calculou"], ["ida_e_volta", "ida e volta"], ["ida", "só ida"]], t.escolhido || "");
    s.querySelector("select").onchange = async (e) => { const r = await chamar(null, "sismica_tempo_sentido", t.poco, e.target.value); if (r.ok) await refazerTempos(t.poco); };
    l.append(s, el("p", "ajuda", `Se fosse só ida, seriam ${numero(t.velocidade_ida, 0)} m/s até o fundo. Agora vale: ${t.sentido === "ida" ? "só ida" : "ida e volta"}.`));
    cx.appendChild(l);
  }
  if (fora.length) {
    const d = el("details", "fi-como"), ul = el("ul");
    d.append(el("summary", "", `Tempos que ficaram de fora em ${contar(fora.length, "tabela", "tabelas")}`), el("p", "", "O tempo tem de crescer com a profundidade. O que quebra a ordem parece erro " +
      "do arquivo e não entra na conta."), ul);
    for (const t of fora) {
      const x = t.fora.filter((y) => y.motivo !== "repetido");
      ul.appendChild(el("li", "", `${t.poco}: ${x.length} de ${t.total}. ` + x.slice(0, 12).map((y) => `${numero(y.tempo, 1)} ms a ${numero(y.md, 0)} m`).join("; ") + (x.length > 12 ? "…" : ".")));
    }
    cx.appendChild(d);
  }
  return cx;
}

// ------------------------------------------------------------------ 3. o sismograma contra a linha
function telaAjuste() {
  const cx = $("ls-parte-2");
  if (!am.dados) { faltaLinhaNoMapa(cx); return; }
  limpar(cx);
  const com = am.dados.pocos.filter((p) => p.fonte && p.tem_sonico);
  cx.append(el("h3", "", "O sismograma do poço bate com a linha?"), el("p", "ajuda", "O sismograma é calculado com o sônico do poço e colocado no tempo pela tabela dele. " +
    "Se os refletores não baterem, mova o sismograma e guarde o ajuste."));
  if (!com.length) {
    cx.appendChild(el("p", "", am.dados.pocos.some((p) => p.fonte) ? "Nenhum poço desta linha tem sônico em um perfil já aberto. Abra em Perfis um arquivo de um destes poços e volte aqui: " +
      am.dados.pocos.filter((p) => p.fonte).slice(0, 12).map((p) => p.poco).join(", ") + "." : "Nenhum poço desta linha tem tempo. Veja em Tempo de cada poço."));
    return;
  }
  if (!com.some((p) => p.poco === am.poco)) { am.poco = (com.find((p) => p.tem_tabela) || com[0]).poco; am.sis = null; }
  const barra = el("div", "linha ls-barra"), sel = escolhaLs("Poço", "am-poco", com.map((p) => [p.poco, `${p.poco} (${p.fonte.de === p.poco ? "tempo medido" : "tempo emprestado"})`]), am.poco);
  sel.querySelector("select").onchange = (e) => { am.poco = e.target.value; am.sis = null; telaAjuste(); };
  barra.appendChild(sel);
  const alvo = el("div");
  alvo.id = "am-resultado";
  cx.append(barra, alvo);
  if (am.sis) montarAjuste(); else calcularNaLinha(null).then((ok) => { if (ok && ls.aba === 2) montarAjuste(); });
}

function parametrosAm() {
  const s = am.sis, v = (id) => ($(id) ? $(id).value.trim() : ""), curva = (id, fam) => (s && $(id) && s.curvas[fam][Number($(id).value)]) || null;
  const mesmo = s && s.poco === am.poco, rho = $("am-rho") ? $("am-rho").value : "";
  return { poco: am.poco, traco: amPoco(am.poco).traco, ganho: ls.opcoes.ganho, corte: ls.opcoes.corte,
    DT: mesmo ? curva("am-dt", "DT") : null, RHOB: mesmo && rho !== "gardner" ? curva("am-rho", "RHOB") : null, gardner: Boolean(mesmo && rho === "gardner"),
    frequencia: mesmo ? v("am-f") : "", polaridade: (mesmo && v("am-pol")) || "normal", de: mesmo ? v("am-de") : "", ate: mesmo ? v("am-ate") : "" };
}

async function calcularNaLinha(botao) {
  const poco = am.poco, params = parametrosAm(), r = await chamar(botao, "sismica_sismograma", params);
  if (poco !== am.poco || !am.dados) return false;
  if (!r.ok) { const cx = $("am-resultado"); if (cx && !am.sis) limpar(cx).appendChild(el("p", "ajuda", r.erro)); return false; }
  am.sis = { ...r, params };
  return true;
}

const semelhancaEm = (ms) => { const c = am.sis.semelhanca, k = c.ajustes.indexOf(ms); return k < 0 ? null : c.valores[k]; };

function melhorAjuste(ate) {
  const c = am.sis.semelhanca;
  let m = null;
  c.ajustes.forEach((a, k) => { if (Math.abs(a) <= ate && c.valores[k] !== null && (!m || c.valores[k] > m.v)) m = { a, v: c.valores[k] }; });
  return m;
}

function montarAjuste() {
  const cx = limpar($("am-resultado")), s = am.sis, d = s.sismograma;
  if (d.avisos.length) {
    const ul = el("ul", "si-avisos");
    for (const a of d.avisos) ul.appendChild(el("li", "", a));
    cx.appendChild(ul);
  }
  const lado = el("div", "ls-lado am-lado"), tela = document.createElement("canvas"), painel = el("div", "am-painel");
  tela.id = "am-tela"; tela.width = 1240; tela.height = 1100;
  tela.setAttribute("role", "img");
  tela.setAttribute("aria-label", `Sismograma do ${s.poco} entre dois pedaços da linha sísmica`);
  const ajuste = controleAjuste("am-ajuste", pintarAjuste);
  const zero = botaoDialogo("Sem ajuste", "btn secundario pequeno", () => { am.ajuste = 0; ajuste.atualizar(); pintarAjuste(); });
  const melhor = botaoDialogo("Achar o mais parecido", "btn secundario pequeno", () => { const m = melhorAjuste(AM_BOTAO_MS); if (m) am.ajuste = m.a; ajuste.atualizar(); pintarAjuste(); });
  const bts = el("div", "linha");
  bts.append(zero, melhor);
  const tit = el("h3", "", "Semelhança"), valor = el("p", "am-valor");
  valor.id = "am-semelhanca";
  const texto = el("p", "ajuda");
  texto.id = "am-texto";
  painel.append(el("h3", "", "Ajuste"), ajuste, bts, comOrigem(tit, "am.semelhanca"), valor, texto, el("p", "aviso-restrito",
    `Confira sempre com os olhos. O botão procura só até ${AM_BOTAO_MS} ms para cada lado.`), quemAjustou(), opcoesSismograma());
  lado.append(tela, painel);
  cx.append(lado, comoLer("No meio, o sismograma do poço, repetido em cinco traços; dos dois lados, a linha em volta do poço. Pico pintado de vermelho deve cair em faixa " +
    "escura da linha (na paleta cinza). Se os principais refletores ficam deslocados pela mesma distância, um ajuste resolve. Se uns batem e outros não, o problema é outro: a tabela de " +
    "tempo, a frequência, a polaridade ou a qualidade do sônico."), botaoMemorial("amarracao", () => ({ ...am.sis.params, ajuste_ms: am.ajuste })));
  tela.onpointermove = (ev) => lerAjuste(ev, tela);
  tela.onpointerleave = esconderCartaoAm;
  pintarAjuste();
}

const duasCasas = (v) => v.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).replace("-", "−");

function quemAjustou() {
  const d = am.dados;
  const p = el("p", "ajuda", d.ajustado_em ? `Guardado: ${sinalMs(d.ajuste_ms)}${d.ajuste_autor ? `, por ${d.ajuste_autor}` : ""}, em ${new Date(d.ajustado_em).toLocaleDateString("pt-BR")}.`
    : "Nenhum ajuste guardado para esta linha.");
  p.id = "am-guardado";
  return p;
}

function opcoesSismograma() {
  const s = am.sis, d = s.sismograma, cx = el("details", "fi-como"), g = el("div", "si-campos");
  const rotulo = (c) => `${c.mnemonico} · ${numero(c.topo_m, 0)}–${numero(c.base_m, 0)} m · ${c.arquivo}`;
  const qual = (fam) => Math.max(0, s.curvas[fam].findIndex((c) => d.curvas[fam] && ["arquivo", "quadro", "mnemonico"].every((k) => c[k] === d.curvas[fam][k])));
  const campo = (l) => { l.classList.add("am-campo"); return l; };
  g.append(campo(escolhaLs("Sônico", "am-dt", s.curvas.DT.map((c, k) => [String(k), rotulo(c)]), String(qual("DT")))),
    campo(escolhaLs("Densidade", "am-rho", [...s.curvas.RHOB.map((c, k) => [String(k), rotulo(c)]), ["gardner", "estimar do sônico (Gardner)"]], d.gardner ? "gardner" : String(qual("RHOB")))),
    campo(campoLs("Frequência (Hz)", "am-f", numero(d.frequencia, 1))),
    campo(escolhaLs("Polaridade", "am-pol", [["normal", "normal"], ["inversa", "inversa"]], d.polaridade)),
    campo(campoLs("Comparar de (ms)", "am-de", String(s.semelhanca.de))), campo(campoLs("até (ms)", "am-ate", String(s.semelhanca.ate))));
  const b = botaoDialogo("Calcular de novo", "btn secundario pequeno", async (e) => { if (await calcularNaLinha(e.currentTarget)) { am.sisAberto = true; montarAjuste(); } });
  b.id = "am-calcular";
  cx.append(el("summary", "", "Mudar o sismograma"), g, b);
  cx.open = Boolean(am.sisAberto);
  am.sisAberto = false;
  return cx;
}

function medidasAm(tela) {
  const f = am.sis.figura, e = 104, topo = 52, w = tela.width - e - 16, h = tela.height - topo - 16, meio = Math.min(320, w * 0.26), lateral = (w - meio) / 2;
  return { f, e, topo, w, h, meio, lateral, y: (t) => topo + (t - f.t0) / (f.t1 - f.t0) * h };
}

function pintarAjuste() {
  const tela = $("am-tela");
  if (!tela || !am.sis) return;
  const { f, e, topo, h, meio, lateral, y } = medidasAm(tela), s = am.sis.sismograma, g = tela.getContext("2d"), aj = am.ajuste;
  g.fillStyle = "#fff"; g.fillRect(0, 0, tela.width, tela.height);
  const img = imagemSismica(f, ls.opcoes.cores), k = Math.min(Math.max(am.sis.traco - f.traco0 + 0.5, 1), f.colunas - 1);       // o traço do poço, na divisa
  g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high";
  g.drawImage(img, 0, 0, k, f.linhas, e, topo, lateral, h);
  g.drawImage(img, k, 0, f.colunas - k, f.linhas, e + lateral + meio, topo, lateral, h);
  g.fillStyle = g.strokeStyle = "#1c2227"; g.lineWidth = 2; g.font = "22px Segoe UI, Arial, sans-serif";
  g.textAlign = "right"; g.textBaseline = "middle";
  for (let p = passoRedondo(f.t1 - f.t0, 10), t = Math.ceil(f.t0 / p) * p; t <= f.t1; t += p) g.fillText(numero(t, 0), e - 10, y(t));
  g.textAlign = "center"; g.font = "600 23px Segoe UI, Arial, sans-serif";
  g.fillText("Sísmica", e + lateral / 2, 26); g.fillText("Sismograma", e + lateral + meio / 2, 26); g.fillText("Sísmica", e + lateral * 1.5 + meio, 26);
  g.textAlign = "right"; g.font = "20px Segoe UI, Arial, sans-serif"; g.fillText("ms", e - 10, 26);
  g.save();
  g.beginPath(); g.rect(e, topo, tela.width - e - 16, h); g.clip();
  const m = Math.max(...s.sintetico.map(Math.abs), 1e-9), passo = meio / 5;
  for (let c = 0; c < 5; c++) {
    const x0 = e + lateral + passo * (c + 0.5), px = (v) => x0 + (v / m) * passo * 0.5;
    g.beginPath(); g.moveTo(x0, y(s.tempo[0] + aj));
    s.tempo.forEach((t, i) => g.lineTo(px(Math.max(0, s.sintetico[i])), y(t + aj)));
    g.lineTo(x0, y(s.tempo[s.tempo.length - 1] + aj)); g.closePath();
    g.fillStyle = "#c81e1e"; g.fill();
    g.beginPath(); s.tempo.forEach((t, i) => g.lineTo(px(s.sintetico[i]), y(t + aj)));
    g.strokeStyle = "#7f1212"; g.lineWidth = 1.6; g.stroke();
  }
  let livre = -Infinity;
  g.font = "600 22px Segoe UI, Arial, sans-serif"; g.textAlign = "left";
  const vistos = new Set();
  for (const t of s.topos) {
    if (vistos.has(t.nome) || !topoVale(t.nome)) continue;
    vistos.add(t.nome);
    const yy = y(t.twt + aj), cor = am.cores.get(t.nome) || "#1c2227";
    if (yy < topo || yy > topo + h) continue;
    g.strokeStyle = "#fff"; g.lineWidth = 7; g.beginPath(); g.moveTo(e + lateral - 50, yy); g.lineTo(e + lateral + meio + 50, yy); g.stroke();
    g.strokeStyle = cor; g.lineWidth = 4; g.stroke();
    const larg = g.measureText(t.nome).width + 14, ty = Math.max(yy, livre + 32);
    if (ty > topo + h - 12) continue;
    g.fillStyle = "rgba(255,255,255,.93)"; g.fillRect(e + lateral - 58 - larg, ty - 16, larg, 32);
    g.fillStyle = cor; g.fillText(t.nome, e + lateral - 51 - larg, ty);
    livre = ty;
  }
  g.restore();
  g.strokeStyle = "#1c2227"; g.lineWidth = 1.5; g.strokeRect(e, topo, tela.width - e - 16, h);
  const v = semelhancaEm(aj), melhor = melhorAjuste(AM_BOTAO_MS), geral = melhorAjuste(200);
  $("am-semelhanca").textContent = v === null ? "—" : duasCasas(v);
  const c = am.sis.semelhanca;
  $("am-texto").textContent = `De −1 a 1; perto de 1, mais parecidos. Compara o sismograma com a média dos traços ${c.tracos[0]} a ${c.tracos[1]}. ` +
    (melhor ? `Até ${AM_BOTAO_MS} ms, o mais parecido fica em ${sinalMs(melhor.a)} (${duasCasas(melhor.v)})${melhor.v < 0.4 ? ", e o valor é baixo" : ""}. ` : "") +
    (geral && melhor && Math.abs(geral.a) > AM_BOTAO_MS && geral.v >= melhor.v * 0.9 ? `Em ${sinalMs(geral.a)} há outro tão bom ou quase (${duasCasas(geral.v)}): a semelhança sozinha não decide.` : "");
}

// os topos do sismograma que a pessoa escolheu ver na linha (as formações, por padrão)
function topoVale(nome) {
  const p = amPoco(am.sis.poco);
  return !p || toposNaTela(p).some((t) => t.nome === nome);
}

function lerAjuste(ev, tela) {
  const r = tela.getBoundingClientRect(), { f, topo, h } = medidasAm(tela), yy = (ev.clientY - r.top) * tela.height / r.height;
  if (yy < topo || yy > topo + h) { esconderCartaoAm(); return; }
  const t = f.t0 + (yy - topo) / h * (f.t1 - f.t0), s = am.sis.sismograma, i = Math.round(t - am.ajuste - s.tempo[0]), dentro = i >= 0 && i < s.tempo.length;
  const u = dentro ? s.topos.filter((x) => x.md <= s.md[i]).pop() : null;
  cartaoAm(ev, `${numero(t, 0)} ms`, am.ajuste ? `${numero(t - am.ajuste, 0)} ms no poço` : "", [["Profundidade", dentro ? `${numero(s.md[i], 0)} m` : "fora do sônico"], ...(u ? [["Último topo", u.nome]] : [])]);
}
