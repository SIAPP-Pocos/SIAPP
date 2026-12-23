// SIAPP — de onde vem cada valor: os selos (Medido, Interpretado, Calculado, Aproximado, Informado por você, Constante)
// e a lista que se abre com "De onde vem", "Como foi obtido" e "Onde é usado". Serve a qualquer tela; as categorias e
// as explicações vêm do motor (motor/origem.py).
"use strict";

let origemDados = null;       // {categorias: {id: {rotulo, explicacao}}, com_aproximacao}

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

// O selo de um valor. `comAproximacao`: a conta depende de algum valor aproximado.
function seloOrigem(categoria, comAproximacao) {
  const s = el("span", "selo-origem");
  if (!origemDados || !origemDados.categorias[categoria]) { s.hidden = true; return s; }
  s.dataset.origem = categoria;
  if (categoria === "calculado" && comAproximacao) s.dataset.aprox = "1";
  s.textContent = rotuloOrigem(categoria, comAproximacao);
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
