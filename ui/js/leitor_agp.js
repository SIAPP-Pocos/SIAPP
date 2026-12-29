// SIAPP — Leitor de AGP (2 Documentos): cada valor do AGP com a origem, como foi obtido, onde é usado e a linha do arquivo.
"use strict";

const ag = { dados: null, secao: "", linha: 0, pedido: 0, espera: null };

// As três telas de 2 Documentos: "docs" (PDFs e imagens), "agp" (Leitor de AGP) e "sismica" (linhas sísmicas)
function mostrarModoDocs(modo) {
  for (const m of ["docs", "agp", "sismica"]) {
    $("vista-docs").classList.toggle("modo-" + m, m === modo);
    $("docs-modo-" + m).classList.toggle("ativa", m === modo);
    $("docs-modo-" + m).setAttribute("aria-pressed", m === modo);
  }
  if (modo === "agp") listarAgps();
  if (modo === "sismica") abrirTelaSismica();
}

function mostrarModoAgp(sim) { mostrarModoDocs(sim ? "agp" : "docs"); }

async function listarAgps() {
  if (!projetoAberto) { $("ag-resumo").textContent = "Abra primeiro o projeto (Início)."; return; }
  const pedido = ++ag.pedido;
  const r = await chamar(null, "agp_listar", $("ag-filtro").value);
  if (!r.ok || pedido !== ag.pedido) return;       // chegou depois de outra busca
  const ul = limpar($("ag-pocos"));
  $("ag-resumo").textContent = r.total > r.agps.length ? `Mostrando ${r.agps.length} de ${numero(r.total, 0)}. Filtre para achar o seu.`
    : r.total ? `${numero(r.total, 0)} poço(s) com AGP` : $("ag-filtro").value ? "Nenhum poço com AGP bate com o filtro."
      : "Nenhum AGP lido. Em 1 Acervo › Levantamento, marque Ler os AGPs e levante a bacia.";
  for (const x of r.agps) {
    const b = el("button", "ag-poco");
    b.type = "button";
    b.dataset.poco = x.poco;
    b.append(el("b", "", x.poco), el("span", "ajuda", [x.campo, x.bacia].filter(Boolean).join(" · ")));
    b.onclick = () => abrirAgp(x.poco);
    ul.appendChild(b);
  }
  marcarPocoAgp();
  if (!ag.dados && !$("ag-centro").childElementCount) {
    $("ag-centro").appendChild(el("p", "ajuda", "Escolha um poço ao lado para ver o que o AGP dele traz."));
  }
}

function marcarPocoAgp() {
  for (const b of $("ag-pocos").children) {
    const on = Boolean(ag.dados) && b.dataset.poco === ag.dados.poco;
    b.classList.toggle("ativa", on);
    b.setAttribute("aria-pressed", on);
  }
}

// Chamada pela ficha do poço: abre o leitor já no poço.
function abrirLeitorAgp(poco, caminho) {
  mostrarModoAgp(true);
  return abrirAgp(poco, caminho);
}

async function abrirAgp(poco, caminho) {
  await carregarOrigens();
  const r = await chamar(null, "agp_ler", poco, caminho || "");
  if (!r.ok) return;
  ag.dados = r;
  ag.secao = r.secoes.length ? r.secoes[0].id : "";
  ag.linha = 0;
  marcarPocoAgp();
  desenharAgp();
}

function secaoAtualAgp() { return ag.dados.secoes.find((s) => s.id === ag.secao); }

function desenharAgp() {
  const d = ag.dados;
  $("ag-secoes-box").hidden = false;
  const nav = limpar($("ag-secoes"));
  for (const s of d.secoes) {
    const b = el("button", "ag-secao" + (s.id === ag.secao ? " ativa" : ""));
    b.type = "button";
    b.setAttribute("aria-pressed", s.id === ag.secao);
    b.append(el("span", "", s.nome), el("span", "", numero(s.linhas.length, 0)));
    b.onclick = () => { ag.secao = s.id; ag.linha = 0; desenharAgp(); };
    nav.appendChild(b);
  }
  if (!d.secoes.length) nav.appendChild(el("p", "ajuda", "Nenhuma seção com dados."));
  const fora = limpar($("ag-fora"));
  const nomes = [...d.nao_lidas, ...d.desconhecidas.map((x) => `${x} (seção nova para o SIAPP)`)];
  if (nomes.length) {
    fora.appendChild(el("h3", "", "Está no arquivo, mas o SIAPP não lê"));
    for (const n of nomes) fora.appendChild(el("p", "ajuda", n));
  }

  const c = limpar($("ag-centro"));
  c.append(el("h2", "ag-titulo", `AGP do ${d.poco}`), el("p", "ajuda", `Dados gerais do poço, publicados pela ANP · ${d.arquivo}`));
  if (d.confere === 0) c.appendChild(el("p", "agp-aviso", `Este AGP (${d.poco_agp}) estava na pasta de ${d.poco_pasta} no portal.`));
  if (d.outros.length > 1) {
    const sel = el("select");
    sel.setAttribute("aria-label", "Arquivo de AGP do poço");
    for (const o of d.outros) sel.appendChild(new Option(o.arquivo, o.caminho));
    sel.value = d.caminho;
    sel.onchange = () => abrirAgp(d.poco, sel.value);
    const l = el("label", "ajuda ag-outros", "Este poço tem mais de um AGP: ");
    l.appendChild(sel);
    c.appendChild(l);
  }
  const fatos = el("dl", "ag-fatos");
  for (const f of d.fatos) {
    const caixa = el("div");
    caixa.append(el("dt", "", f.rotulo), el("dd", "", f.valor));
    fatos.appendChild(caixa);
  }
  c.appendChild(fatos);
  const s = secaoAtualAgp();
  if (!s) { $("ag-detalhe").hidden = true; return; }
  const cartao = el("section", "ag-cartao");
  const cab = el("div", "ag-cartao-cab");
  cab.append(el("h3", "", s.nome), el("span", "ajuda", s.nota));
  const rolar = el("div", "ag-rolar");
  const t = el("table", "tabela ag-tabela"), th = el("thead"), tb = el("tbody"), tr0 = el("tr");
  for (const h of [...s.colunas, "Origem"]) { const x = el("th", "", h); x.scope = "col"; tr0.appendChild(x); }
  th.appendChild(tr0);
  s.linhas.forEach((ln, i) => {
    const tr = el("tr");
    ln.celulas.forEach((v, k) => {
      const td = el("td");
      if (k) td.textContent = v;
      else {
        const b = el("button", "ag-escolher", v);
        b.type = "button";
        td.appendChild(b);          // o clique sobe para a linha
      }
      tr.appendChild(td);
    });
    const o = el("td", "ag-selos");
    o.appendChild(seloOrigem(ln.origem, ln.com_aproximacao));
    if (ln.extra) {
      const x = seloOrigem(ln.extra.origem);
      x.textContent = `${ln.extra.rotulo}: ${x.textContent.toLowerCase()}`;
      o.appendChild(x);
    }
    tr.appendChild(o);
    tr.dataset.i = i;
    tr.onclick = () => { ag.linha = i; marcarLinhaAgp(); desenharDetalheAgp(); };
    tb.appendChild(tr);
  });
  t.append(th, tb);
  rolar.appendChild(t);
  cartao.append(cab, rolar);
  if (s.id === "unidades") {
    const l = el("p", "ajuda ag-nomes", d.sem_nome ? `${d.sem_nome} formação(ões) ainda com a sigla do arquivo. ` : "Quer trocar o nome de uma formação? ");
    const b = el("button", "link", d.sem_nome ? "Dar nome na ficha da bacia" : "Abrir a ficha da bacia");
    b.type = "button";
    b.onclick = () => abrirFichaBacia(d.bacia);
    l.appendChild(b);
    cartao.appendChild(l);
  }
  const usadas = new Set(s.linhas.flatMap((x) => [x.origem, x.extra && x.extra.origem]).filter(Boolean));
  c.append(cartao, legendaOrigem(usadas));
  marcarLinhaAgp();
  desenharDetalheAgp();
}

function marcarLinhaAgp() {
  document.querySelectorAll("#ag-centro .ag-tabela tbody tr").forEach((tr) => {
    const a = Number(tr.dataset.i) === ag.linha;         // a pessoa pode ter mudado a ordem das linhas
    tr.classList.toggle("ativa", a);
    tr.querySelector("button").setAttribute("aria-pressed", a);
  });
}

function desenharDetalheAgp() {
  const s = secaoAtualAgp(), ln = s.linhas[ag.linha], p = limpar($("ag-detalhe"));
  p.hidden = false;
  p.append(el("p", "ajuda", ln.celulas[0]), el("h3", "ag-valor", ln.valor), seloOrigem(ln.origem, ln.com_aproximacao, "pela operadora"));
  const dl = el("dl");
  for (const [r, v] of [["De onde vem", ln.vem], ["Como foi obtido", ln.como], ["Onde é usado", ln.usado]]) {
    dl.append(el("dt", "", r), el("dd", "", v));
  }
  p.append(dl, el("h4", "", "No texto do arquivo"));
  if (ln.linhas.length) {
    const pre = el("pre", "ag-texto");
    pre.tabIndex = 0;
    for (const x of ln.linhas) {
      const l = el("div");
      l.append(el("span", "ag-n", String(x.n)), document.createTextNode(x.texto));
      pre.appendChild(l);
    }
    p.appendChild(pre);
  } else {
    p.appendChild(el("p", "ajuda", ag.dados.arquivo_local ? "O SIAPP não achou a linha deste valor. Confira no texto completo."
      : "A cópia do arquivo não está no projeto. Levante a bacia de novo para guardar."));
  }
  if (ag.dados.arquivo_local) {
    const b = el("button", "btn secundario", "Abrir o texto completo");
    b.type = "button";
    b.onclick = () => chamar(b, "abrir_agp", ag.dados.arquivo_local);
    p.appendChild(b);
  }
}

function ligarLeitorAgp() {
  ligar("docs-modo-docs", "onclick", () => mostrarModoAgp(false));
  ligar("docs-modo-agp", "onclick", () => mostrarModoAgp(true));
  ligar("docs-modo-sismica", "onclick", () => mostrarModoDocs("sismica"));
  ligar("ag-filtro", "oninput", () => { clearTimeout(ag.espera); ag.espera = setTimeout(listarAgps, 200); });
}
