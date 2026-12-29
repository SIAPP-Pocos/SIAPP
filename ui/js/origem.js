// SIAPP — de onde vem cada valor: os selos (Medido, Interpretado, Calculado, Aproximado, Informado por você, Constante)
// e a lista que se abre com "De onde vem", "Como foi obtido" e "Onde é usado". Serve a qualquer tela; as categorias e
// as explicações vêm do motor (motor/origem.py).
// Aqui ficam também o tooltip de origem de qualquer número (comOrigem, com as fichas de motor/procedencia.py) e a janela do
// memorial de cálculo (motor/memorial.py). Que ficha vale em cada coluna ou linha: ui/js/origem_telas.js.
"use strict";

let origemDados = null;       // {categorias: {id: {rotulo, explicacao}}, com_aproximacao, fichas: {id: {titulo, origem, vem, …}}}

// Chame uma vez antes de desenhar selos (guarda a lista).
async function carregarOrigens() {
  if (origemDados) return origemDados;
  const r = await chamar(null, "origem_categorias");
  if (r.ok) origemDados = r;
  return origemDados;
}

function rotuloOrigem(categoria, comAproximacao) {
  if (categoria === "calculado" && comAproximacao) return origemDados.com_aproximacao;
  return (origemDados.categorias[categoria] || {}).rotulo || "";
}

// O selo de um valor. `comAproximacao`: a conta depende de algum valor aproximado. `por`: quem interpretou ("pela operadora").
function seloOrigem(categoria, comAproximacao, por = "") {
  const s = el("span", "selo-origem");
  if (!origemDados || !origemDados.categorias[categoria]) { s.hidden = true; return s; }
  s.dataset.origem = categoria;
  if (categoria === "calculado" && comAproximacao) s.dataset.aprox = "1";
  s.textContent = rotuloOrigem(categoria, comAproximacao) + (categoria === "interpretado" && por ? ` ${por}` : "");
  s.title = origemDados.categorias[categoria].explicacao +
    (s.dataset.aprox ? " Esta conta usa também pelo menos um valor aproximado." : "");
  return s;
}

// Lista de valores que se abrem. Cada item: {titulo, valor, origem, com_aproximacao, vem, como, usado, contas, aberto}.
// `contas`: linhas de fórmula, mostradas em letra de máquina.
function listaOrigem(itens) {
  const ul = el("ul", "lista-origem");
  for (const x of itens) {
    const li = el("li"), d = el("details"), sm = el("summary");
    d.open = Boolean(x.aberto);
    const dir = el("span", "lo-valor");
    dir.append(el("b", "", x.valor), seloOrigem(x.origem, x.com_aproximacao));
    sm.append(el("span", "lo-titulo", x.titulo), dir);
    d.appendChild(sm);
    const dl = el("dl");
    for (const [rot, txt] of [["De onde vem", x.vem], ["Como foi obtido", x.como], ["Onde é usado", x.usado]]) {
      if (txt) dl.append(el("dt", "", rot), el("dd", "", txt));
    }
    d.appendChild(dl);
    for (const c of x.contas || []) d.appendChild(el("code", "", c));
    li.appendChild(d);
    ul.appendChild(li);
  }
  return ul;
}

// O que cada selo quer dizer (só os que aparecem na tela, quando `usadas` vem).
function legendaOrigem(usadas) {
  const ul = el("ul", "legenda-origem");
  for (const [id, c] of Object.entries(origemDados.categorias)) {
    if (usadas && !usadas.has(id)) continue;
    const li = el("li");
    li.append(seloOrigem(id), document.createTextNode(" " + c.explicacao));
    ul.appendChild(li);
  }
  return ul;
}

// ------------------------------------------------ tooltip de origem
// O elemento marcado mostra o cartão ao parar o mouse, com Tab ou com um clique (o clique prende o cartão aberto).
const MARGEM_OG = 8;
const origemExtras = new WeakMap();      // elemento → {origem, com_aproximacao, vem, como, contas, memorial}
const og = { cartao: null, alvo: null, preso: false, abrir: null, fechar: null, titulo: "", memorial: null };

// `ficha`: id em motor/procedencia.py. `extra`: o que é próprio deste valor e troca o texto geral; `memorial`:
// {tipo, argumentos} ou uma função que os devolve; `foco: false` tira o elemento da ordem do Tab.
function comOrigem(no, ficha, extra = {}) {
  no.dataset.procedencia = ficha;
  no.classList.add("tem-origem");
  origemExtras.set(no, extra);
  if (extra.foco !== false && !/^(BUTTON|A|TD)$/.test(no.tagName) && !no.hasAttribute("tabindex")) no.tabIndex = 0;
  return no;
}

// O que mostrar para o ponto da tela: o elemento marcado ou, numa célula, a ficha do cabeçalho da linha ou da coluna.
function alvoOrigem(no) {
  const n = no && no.closest ? no.closest("[data-procedencia], td") : null;
  if (!n) return null;
  const controle = no.closest("button, a, select");
  if (controle && controle.classList.contains("tl-ordem")) {         // título que ordena: parar o mouse explica, clicar ordena
    const th = controle.closest("th[data-procedencia]");
    return th ? { no: controle, de: th, valor: "" } : null;
  }
  if (controle && controle !== n && n.contains(controle)) return null;
  if (n.tagName !== "TD") return { no: n, de: n, valor: n.tagName === "TH" ? valorDoCabecalho(n) : "" };
  const texto = n.textContent.trim();
  if ((!texto || texto === "—") && !n.querySelector("input")) return null;
  if (n.dataset.procedencia) return { no: n, de: n, valor: texto };
  const linha = n.parentElement, tabela = n.closest("table");
  let de = linha.querySelector(":scope > th[data-procedencia]");
  if (!de) {
    de = [...tabela.querySelectorAll("th[data-procedencia]")].find((h) => h.cellIndex === n.cellIndex && h.closest("table") === tabela &&
      !h.parentElement.querySelector(":scope > td"));
  }
  if (!de) return null;
  // "10,2" sob "Bruto (m)" vira "10,2 m"
  const un = /\(([^()]+)\)\s*$/.exec(de.textContent);
  return { no: n, de, valor: un && /^[+\-−]?[\d.,]+$/.test(texto) ? `${texto} ${un[1]}` : texto };
}

function valorDoCabecalho(th) {
  const td = th.nextElementSibling;
  return td && td.tagName === "TD" ? td.textContent.trim() : "";
}

function cartaoOrigem() {
  if (og.cartao) return og.cartao;
  const c = el("div", "dica-origem");
  c.id = "dica-origem";
  c.setAttribute("role", "tooltip");
  c.hidden = true;
  c.onmouseenter = () => clearTimeout(og.fechar);
  c.onmouseleave = () => agendarFecharOrigem();
  document.body.appendChild(c);
  og.cartao = c;
  return c;
}

async function mostrarOrigem(alvo, preso = false) {
  clearTimeout(og.abrir);
  clearTimeout(og.fechar);
  if (og.alvo === alvo.no) { og.preso = og.preso || preso; return; }
  if (!api || !(await carregarOrigens()) || !alvo.no.isConnected) return;
  const ficha = origemDados.fichas[alvo.de.dataset.procedencia];
  if (!ficha) return;
  esconderOrigem();
  const x = { ...ficha, ...(origemExtras.get(alvo.de) || {}) };
  const c = limpar(cartaoOrigem());
  const cab = el("div", "do-cab");
  cab.append(el("strong", "", x.titulo), seloOrigem(x.origem, x.com_aproximacao, x.por));
  c.appendChild(cab);
  if (alvo.valor && alvo.valor.length <= 60) c.appendChild(el("div", "do-valor", alvo.valor));
  const dl = el("dl");
  for (const [rot, txt] of [["De onde vem", x.vem], ["Como foi obtido", x.como], ["Onde é usado", x.usado]]) {
    if (txt) dl.append(el("dt", "", rot), el("dd", "", txt));
  }
  c.appendChild(dl);
  for (const f of x.contas || []) c.appendChild(el("code", "", f));
  if (alvo.no.title) {                                   // o detalhe que já existia no title entra no cartão
    og.titulo = alvo.no.title;
    alvo.no.removeAttribute("title");
    c.appendChild(el("p", "do-nota", og.titulo));
  }
  og.memorial = x.memorial || null;
  if (og.memorial) {
    const b = el("button", "link", "Ver o memorial de cálculo");
    b.type = "button";
    b.tabIndex = -1;                                     // pelo teclado, Enter no elemento abre o memorial
    b.onclick = abrirMemorialDoCartao;
    c.appendChild(b);
  }
  og.alvo = alvo.no;
  og.preso = preso;
  alvo.no.classList.add("origem-aberta");
  alvo.no.setAttribute("aria-describedby", "dica-origem");
  c.hidden = false;
  const r = alvo.no.getBoundingClientRect(), w = c.offsetWidth, h = c.offsetHeight;
  const embaixo = r.bottom + MARGEM_OG + h <= window.innerHeight || r.top - MARGEM_OG - h < 0;
  c.style.left = Math.max(MARGEM_OG, Math.min(r.left, window.innerWidth - w - MARGEM_OG)) + "px";
  c.style.top = Math.max(MARGEM_OG, Math.min(embaixo ? r.bottom + MARGEM_OG : r.top - MARGEM_OG - h, window.innerHeight - h - MARGEM_OG)) + "px";
}

function esconderOrigem() {
  clearTimeout(og.abrir);
  fecharCartaoOrigem();
}

// fecha o que está aberto sem cancelar o próximo, que já pode estar a caminho
function fecharCartaoOrigem() {
  clearTimeout(og.fechar);
  if (!og.alvo) return;
  og.alvo.classList.remove("origem-aberta");
  og.alvo.removeAttribute("aria-describedby");
  if (og.titulo) og.alvo.title = og.titulo;
  og.titulo = "";
  og.alvo = null;
  og.preso = false;
  og.cartao.hidden = true;
}

function agendarFecharOrigem() {
  clearTimeout(og.fechar);
  if (!og.preso) og.fechar = setTimeout(fecharCartaoOrigem, 220);      // tempo de levar o mouse até o cartão
}

function abrirMemorialDoCartao() {
  const m = typeof og.memorial === "function" ? og.memorial() : og.memorial;
  esconderOrigem();
  if (m) abrirMemorial(m.tipo, m.argumentos);
}

function ligarOrigens() {
  document.addEventListener("mouseover", (ev) => {
    if (og.preso || (og.cartao && og.cartao.contains(ev.target))) return;
    const alvo = alvoOrigem(ev.target);
    clearTimeout(og.abrir);
    if (!alvo) { agendarFecharOrigem(); return; }
    if (alvo.no === og.alvo) { clearTimeout(og.fechar); return; }
    agendarFecharOrigem();
    // na célula de tabela espera mais: quem só passa o mouse lendo não quer um cartão por célula
    og.abrir = setTimeout(() => mostrarOrigem(alvo), alvo.no.tagName === "TD" ? 550 : 300);
  });
  document.addEventListener("mouseleave", agendarFecharOrigem);
  document.addEventListener("focusin", (ev) => {
    const n = ev.target;
    if (n.closest && n.closest("[data-procedencia]") && (n.dataset.procedencia || n.classList.contains("tl-ordem")) && n.matches(":focus-visible")) mostrarOrigem(alvoOrigem(n));
    else if (og.alvo && !og.cartao.contains(n)) esconderOrigem();
  });
  document.addEventListener("click", (ev) => {
    if (og.cartao && og.cartao.contains(ev.target)) return;
    const n = ev.target.closest ? ev.target.closest("[data-procedencia]") : null;
    if (n && !n.closest("button, a") && !(og.preso && og.alvo === n)) mostrarOrigem(alvoOrigem(n), true);
    else esconderOrigem();
  });
  document.addEventListener("scroll", (ev) => { if (og.alvo && !og.cartao.contains(ev.target)) esconderOrigem(); }, true);
  // na janela, na captura: roda antes dos atalhos (aoTeclar), para o Esc fechar primeiro o que está por cima
  window.addEventListener("keydown", aoTeclarOrigem, true);
}

function aoTeclarOrigem(ev) {
  if (ev.key === "Escape" && og.alvo) { esconderOrigem(); ev.preventDefault(); ev.stopPropagation(); return; }
  const m = $("memorial");
  if (m) {
    ev.stopPropagation();                                          // os atalhos do programa não valem por trás do memorial
    if (ev.key === "Escape") { fecharMemorial(); ev.preventDefault(); }
    if (ev.key === "Tab") {
      const focos = [...m.querySelectorAll("button, summary")], k = focos.indexOf(document.activeElement);
      if (ev.shiftKey ? k <= 0 : k === focos.length - 1) { focos[ev.shiftKey ? focos.length - 1 : 0].focus(); ev.preventDefault(); }
    }
    return;
  }
  if (ev.key === "Enter" && og.alvo && og.memorial && og.alvo === document.activeElement) { ev.preventDefault(); abrirMemorialDoCartao(); }
}

// ------------------------------------------------ memorial de cálculo
let focoAntesDoMemorial = null;

function botaoMemorial(tipo, argumentos) {
  const b = el("button", "btn secundario pequeno mm-abrir", "Memorial de cálculo");
  b.type = "button";
  b.title = "A conta passo a passo, com os valores usados, as unidades e as fontes";
  b.onclick = () => abrirMemorial(tipo, typeof argumentos === "function" ? argumentos() : argumentos, b);
  return b;
}

async function abrirMemorial(tipo, argumentos, botao = null) {
  const antes = document.activeElement;
  if (!(await carregarOrigens())) return;
  const r = await chamar(botao, "memorial", tipo, argumentos);
  if (!r.ok) return;
  fecharMemorial();
  focoAntesDoMemorial = antes;
  const d = r.memorial;
  const fundo = el("div", "sobrepor");
  fundo.id = "memorial";
  const jan = el("div", "modal dialogo largo mm");
  jan.setAttribute("role", "dialog");
  jan.setAttribute("aria-modal", "true");
  jan.setAttribute("aria-label", d.titulo);
  const cab = el("div", "mm-cab"), tit = el("div");
  tit.append(el("strong", "", d.titulo), el("span", "ajuda", d.assunto));
  cab.appendChild(tit);
  const corpo = el("div", "mm-corpo");
  for (const a of d.avisos) corpo.appendChild(el("p", "aviso", a));
  if (d.entradas.length) corpo.appendChild(entradasMemorial(d.entradas));
  d.secoes.forEach((s, k) => corpo.appendChild(secaoMemorial(s, k < 3 || d.secoes.length <= 5)));
  if (d.notas.length) {
    const ul = el("ul", "mm-notas");
    for (const n of d.notas) ul.appendChild(el("li", "", n));
    corpo.appendChild(ul);
  }
  const pe = el("div", "mm-pe"), salvo = el("span", "ajuda");
  const salvar = botaoDialogo("Salvar e abrir para imprimir", "btn", async () => {
    const x = await chamar(salvar, "memorial_salvar", tipo, argumentos);
    salvo.textContent = x.ok ? `Salvo em ${x.arquivo}` : x.erro || "";
  });
  salvar.id = "mm-salvar";
  const fechar = botaoDialogo("Fechar", "btn secundario", fecharMemorial);
  fechar.id = "mm-fechar";
  pe.append(salvo, fechar, salvar);
  jan.append(cab, corpo, pe);
  fundo.appendChild(jan);
  fundo.onclick = (ev) => { if (ev.target === fundo) fecharMemorial(); };
  document.body.appendChild(fundo);
  fechar.focus();
}

function fecharMemorial() {
  const m = $("memorial");
  if (!m) return;
  m.remove();
  if (focoAntesDoMemorial && focoAntesDoMemorial.isConnected) focoAntesDoMemorial.focus();
  focoAntesDoMemorial = null;
}

function tabelaMemorial(cabecalho, linhas) {
  const t = el("table", "tabela"), tr = el("tr");
  t.dataset.tlOrdem = "nao";                 // o memorial se lê na ordem da conta
  for (const h of cabecalho) tr.appendChild(el("th", "", h));
  t.appendChild(tr);
  for (const ln of linhas) {
    const r = el("tr");
    for (const c of ln) {
      const td = el("td");
      td.append(c);
      r.appendChild(td);
    }
    t.appendChild(r);
  }
  const rol = el("div", "tabela-rolar");
  rol.appendChild(t);
  return rol;
}

function entradasMemorial(entradas) {
  const d = el("details", "mm-secao");
  d.open = true;
  d.appendChild(el("summary", "", "Dados de entrada"));
  const varios = new Set(entradas.map((x) => x.grupo)).size > 1;
  d.appendChild(tabelaMemorial([...(varios ? ["Grupo"] : []), "Dado", "Valor", "Tipo", "Fonte"], entradas.map((x, k) => [
    ...(varios ? [k && entradas[k - 1].grupo === x.grupo ? "" : x.grupo] : []), x.nome + (x.simbolo ? ` (${x.simbolo})` : ""),
    [x.valor, x.unidade].filter(Boolean).join(" "), seloOrigem(x.origem, x.com_aproximacao), x.fonte])));
  return d;
}

function secaoMemorial(s, aberta) {
  const d = el("details", "mm-secao");
  d.open = aberta;
  d.appendChild(el("summary", "", s.titulo));
  if (s.texto) d.appendChild(el("p", "ajuda", s.texto));
  for (const p of s.passos) {
    const x = el("div", "mm-passo"), cab = el("div", "mm-passo-cab");
    cab.append(el("span", "", p.titulo), seloOrigem(p.origem, p.com_aproximacao));
    if (p.resultado) cab.appendChild(el("b", "", p.resultado));
    x.appendChild(cab);
    for (const f of [p.formula, p.conta]) if (f) x.appendChild(el("code", "", f));
    if (p.texto) x.appendChild(el("p", "ajuda", p.texto));
    if (p.tabela) {
      x.appendChild(tabelaMemorial(p.tabela.cabecalho, p.tabela.linhas));
      if (p.tabela.fora) x.appendChild(el("p", "ajuda", `E mais ${p.tabela.fora} linhas.`));
    }
    d.appendChild(x);
  }
  return d;
}

ligarOrigens();
