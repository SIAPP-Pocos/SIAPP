// SIAPP — Acervo › Banco do projeto: indicadores, crescimento, parte da comunidade e consulta às tabelas (só leitura).

const bd = { tabela: "", busca: "", ordem: "", pagina: 1, crescimento: [], pedido: 0 };
const TIPOS_AGP_BD = { L: "litoestratigráfica", C: "cronoestratigráfica", E: "cronoestratigráfica especial",
  S: "crono-sísmica", Q: "sequência", D: "discordância", M: "marco" };
const FONTES_BD = { anp: "ANP" };
const ORIGENS_BD = [["local", "Você"], ["pacote", "Pacotes importados"], ["base", "Base comunitária"]];
const VALORES_BD = {      // códigos do banco que ganham nome na lista; o registro mostra o valor como está
  topo_formacao: "topo de formação", intervalo_alvo: "intervalo-alvo", propriedade_fluido: "propriedade do fluido",
  correcao: "correção", ignorar: "exceção (o OCR estava certo)", sem_perfil: "sem perfil",
};

async function carregarBanco() {
  if (!api || !projetoAberto) return;
  const r = await chamar(null, "banco_resumo");
  if (!r.ok) return;
  desenharKpisBanco(r.indicadores);
  bd.crescimento = r.crescimento;
  const sel = $("bd-medida"), atual = sel.value;
  limpar(sel);
  for (const s of r.crescimento) sel.appendChild(new Option(s.nome, s.chave));
  if (r.crescimento.some((s) => s.chave === atual)) sel.value = atual;
  desenharCrescimento();
  $("bd-base").textContent = r.base ? `Base comunitária em uso: ${r.base.versao}, aplicada em ${dataCurta(r.base.aplicada_em).slice(0, 10)}.`
    : "Nenhuma base comunitária aplicada ainda (Comunidade › Contribuir).";
  desenharOrigensBanco(r.origens);
  desenharTabelasBanco(r);
  if (!bd.tabela || !r.tabelas.some((t) => t.chave === bd.tabela)) {
    bd.tabela = (r.tabelas.find((t) => t.chave === "arquivos" && t.registros) || r.tabelas.find((t) => t.registros) || r.tabelas[0]).chave;
  }
  await lerTabelaBanco();
}

const valorBanco = (v, tipo) => (tipo === "bytes" ? tamanho(v).replace(".", ",") : numero(v, 0));

function desenharKpisBanco(itens) {
  const box = limpar($("bd-kpis"));
  for (const i of itens) {
    const c = el(i.tabela ? "button" : "div", "pn-kpi bd-kpi");
    c.dataset.ind = i.chave;
    if (i.tabela) {
      c.type = "button";
      c.title = "Ver a tabela";
      c.onclick = () => { abrirTabelaBanco(i.tabela); $("bd-consulta").scrollIntoView({ block: "start" }); };
    }
    const num = el("span", "pn-kpi-num");
    num.appendChild(el("strong", "", valorBanco(i.valor, i.tipo)));
    const nome = el("span", "pn-kpi-nome", i.nome);
    comOrigem(nome, "bd.indicador", { titulo: i.nome, foco: !i.tabela });      // dentro de um botão, o Tab fica no botão
    c.append(num, nome, el("small", "", i.detalhe));
    box.appendChild(c);
  }
}

// ---------------------------------------------------------------- crescimento
// "2026-12" → "12/2026"; "2026-12-15" → "15/12/2026"; curto: "12/26" e "15/12"
const periodoBanco = (p) => p.split("-").reverse().join("/");
const periodoCurto = (p) => (p.length === 10 ? p.slice(5) : p.slice(2)).split("-").reverse().join("/");

function svgBanco(tag, atributos, texto) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(atributos)) n.setAttribute(k, v);
  if (texto !== undefined) n.textContent = texto;
  return n;
}

// Uma barra por dia (projeto novo) ou por mês, com o total acumulado; o que entrou no período aparece ao passar o mouse e na tabela.
function desenharCrescimento() {
  const box = limpar($("bd-crescimento"));
  const s = bd.crescimento.find((x) => x.chave === $("bd-medida").value);
  if (!s) return;
  if (!s.pontos.length) { box.appendChild(el("p", "ajuda", "Nada ainda. Aparece aqui conforme o projeto cresce.")); return; }
  const cada = s.por === "dia" ? "dia" : "mês";
  const L = 460, A = 170, esq = 8, dir = 8, alto = 22, baixo = 22;
  const passo = Math.min((L - esq - dir) / s.pontos.length, 56), larg = Math.min(24, passo - 2);
  const max = Math.max(...s.pontos.map((m) => m.total), 1);
  const yDe = (v) => A - baixo - (A - baixo - alto) * v / max;
  const svg = svgBanco("svg", { viewBox: `0 0 ${L} ${A}`, class: "pn-svg", role: "img", "aria-label": `${s.nome}: total em cada ${cada}` });
  svg.appendChild(svgBanco("line", { x1: esq, x2: L - dir, y1: yDe(0), y2: yDe(0), class: "pn-grade" }));
  const pulo = Math.ceil(s.pontos.length / 8), ultimo = s.pontos.length - 1;
  s.pontos.forEach((m, k) => {
    const x = esq + k * passo + (passo - larg) / 2, y = yDe(m.total), h = Math.max(1, yDe(0) - y), r = Math.min(4, h, larg / 2);
    const g = svgBanco("g", { class: "bd-mes" });
    g.appendChild(svgBanco("title", {}, `${periodoBanco(m.periodo)}: ${valorBanco(m.total, s.tipo)} no total, ${valorBanco(m.novos, s.tipo)} no ${cada}`));
    g.appendChild(svgBanco("rect", { x: esq + k * passo, y: 0, width: passo, height: A, class: "bd-alvo" }));
    g.appendChild(svgBanco("path", { class: "bd-barra",
      d: `M${x} ${y + h}V${y + r}Q${x} ${y} ${x + r} ${y}H${x + larg - r}Q${x + larg} ${y} ${x + larg} ${y + r}V${y + h}Z` }));
    svg.appendChild(g);
    const meio = x + larg / 2;
    if ((ultimo - k) % pulo === 0) {
      svg.appendChild(svgBanco("text", { x: meio, y: A - 6, "text-anchor": "middle", class: "pn-eixo" }, periodoCurto(m.periodo)));
    }
    if (k === ultimo) {
      const perto = meio > L - 40;
      svg.appendChild(svgBanco("text", { x: perto ? L - dir : meio, y: y - 6, "text-anchor": perto ? "end" : "middle", class: "bd-rotulo" },
        valorBanco(m.total, s.tipo)));
    }
  });
  box.append(svg, el("p", "ajuda", `Total acumulado em cada ${cada}. ${s.explicacao}`));
  const d = el("details", "bd-numeros");
  d.append(el("summary", "", "Ver os números"),
           tabelaSimples([cada === "dia" ? "Dia" : "Mês", `No ${cada}`, "Total"], [...s.pontos].reverse().map((m) => [periodoBanco(m.periodo), valorBanco(m.novos, s.tipo), valorBanco(m.total, s.tipo)])));
  box.appendChild(d);
}

function desenharOrigensBanco(origens) {
  const box = limpar($("bd-origens"));
  const leg = el("div", "pn-legenda");
  for (const [k, nome] of ORIGENS_BD) {
    const it = el("span");
    it.append(el("i", `bd-o-${k}`), document.createTextNode(nome));
    leg.appendChild(it);
  }
  box.appendChild(leg);
  for (const o of origens) {
    const ln = el("div", "bd-origem");
    ln.dataset.origem = o.chave;
    const cab = el("div", "bd-origem-cab");
    const com = o.pacote + o.base;
    cab.append(el("span", "", o.nome),
               el("span", "ajuda", o.total ? `${numero(com, 0)} de ${numero(o.total, 0)} (${numero(100 * com / o.total, 0)}%)` : "nenhum ainda"));
    const barra = el("div", "bd-pilha");
    for (const [k, nome] of ORIGENS_BD) {
      if (!o[k]) continue;
      const s = el("span", `bd-o-${k}`);
      s.style.flexGrow = o[k];
      s.title = `${nome}: ${numero(o[k], 0)}`;
      barra.appendChild(s);
    }
    ln.append(cab, barra);
    box.appendChild(ln);
  }
}

// ---------------------------------------------------------------- tabelas
function desenharTabelasBanco(r) {
  const box = limpar($("bd-tabelas"));
  for (const g of r.grupos) {
    const doGrupo = r.tabelas.filter((t) => t.grupo === g);
    if (!doGrupo.length) continue;
    box.appendChild(el("h3", "", g));
    for (const t of doGrupo) {
      const b = el("button", "bd-tabela" + (t.registros ? "" : " vazia"));
      b.type = "button";
      b.dataset.tabela = t.chave;
      b.title = t.explicacao;
      b.append(el("span", "", t.nome), el("span", "bd-n", numero(t.registros, 0)));
      b.onclick = () => abrirTabelaBanco(t.chave);
      box.appendChild(b);
    }
  }
}

function abrirTabelaBanco(chave) {
  Object.assign(bd, { tabela: chave, busca: "", ordem: "", pagina: 1 });
  $("bd-busca").value = "";
  return lerTabelaBanco();
}

async function lerTabelaBanco() {
  const pedido = ++bd.pedido;
  const r = await chamar(null, "banco_linhas", bd.tabela, bd.busca, bd.ordem, bd.pagina);
  if (!r.ok || pedido !== bd.pedido) return;       // outra tabela foi aberta enquanto esta era lida
  bd.pagina = r.pagina;
  bd.ordem = r.ordem;
  for (const b of $("bd-tabelas").querySelectorAll("button")) {
    b.classList.toggle("ativa", b.dataset.tabela === r.tabela);
    b.setAttribute("aria-pressed", b.dataset.tabela === r.tabela);
  }
  $("bd-nome").textContent = r.nome;
  $("bd-explicacao").textContent = r.explicacao;
  desenharLinhasBanco(r);
  const de = (r.pagina - 1) * r.por_pagina;
  $("bd-contagem").textContent = r.total ? `${numero(de + 1, 0)} a ${numero(de + r.linhas.length, 0)} de ${numero(r.total, 0)}` : "";
  $("bd-anterior").disabled = r.pagina <= 1;
  $("bd-proxima").disabled = r.pagina >= r.paginas;
  $("bd-csv").disabled = !r.total;
}

function desenharLinhasBanco(r) {
  const box = limpar($("bd-linhas"));
  box.scrollLeft = 0;
  if (!r.total) {
    box.appendChild(el("p", "ajuda", bd.busca ? `Nada com “${bd.busca}” nesta tabela.` : "Esta tabela ainda está vazia neste projeto."));
    return;
  }
  const t = el("table", "tabela bd-lista");
  const thead = el("thead"), cab = el("tr");
  for (const c of r.colunas) {
    const th = el("th", ehNumeroBanco(c.tipo) ? "nr" : "");
    const crescente = r.ordem === c.chave, decrescente = r.ordem === "-" + c.chave;
    th.setAttribute("aria-sort", crescente ? "ascending" : decrescente ? "descending" : "none");
    const b = el("button", "bd-ordenar", c.nome + (crescente ? " ▲" : decrescente ? " ▼" : ""));
    b.type = "button";
    b.title = "Ordenar por esta coluna";
    b.onclick = () => { bd.ordem = (crescente ? "-" : "") + c.chave; bd.pagina = 1; lerTabelaBanco(); };
    th.appendChild(b);
    cab.appendChild(th);
  }
  cab.appendChild(el("th", "", ""));
  thead.appendChild(cab);
  const tb = el("tbody");
  for (const ln of r.linhas) {
    const tr = el("tr");
    r.colunas.forEach((c, i) => tr.appendChild(celulaBanco(c, ln.valores[i])));
    const td = el("td");
    const ver = el("button", "link", "ver tudo");
    ver.type = "button";
    ver.title = "Ver o registro inteiro, com todas as colunas";
    ver.onclick = () => verRegistroBanco(r.tabela, ln.id);
    td.appendChild(ver);
    tr.appendChild(td);
    tb.appendChild(tr);
  }
  t.append(thead, tb);
  box.appendChild(t);
}

const ehNumeroBanco = (tipo) => ["num", "int", "bytes"].includes(tipo);

function textoBanco(tipo, v) {
  if (v === null || v === undefined || v === "") return "—";
  if (tipo === "bytes") return valorBanco(v, "bytes");
  if (ehNumeroBanco(tipo) && typeof v === "number") return numero(v, tipo === "int" ? 0 : 4);
  if (tipo === "data") return /^\d{4}-\d\d-\d\d/.test(v) ? dataCurta(v) : String(v);
  if (tipo === "simnao") return v ? "sim" : "não";
  if (tipo === "origem") return (ORIGENS_BD.find(([k]) => k === v) || [v, FONTES_BD[v] || String(v)])[1];
  if (tipo === "tip") return TIPOS_AGP_BD[v] || String(v);
  return VALORES_BD[v] || String(v);
}

function celulaBanco(c, v) {
  const td = el("td", ehNumeroBanco(c.tipo) ? "nr" : "");
  const texto = textoBanco(c.tipo, v);
  if (c.tipo === "poco" && v) {
    const b = el("button", "link", texto);
    b.type = "button";
    b.title = "Abrir a ficha do poço";
    b.onclick = () => irPara("mapa", "abrirFicha", v);
    td.appendChild(b);
  } else if (c.tipo === "arquivo" && v) {
    td.textContent = texto.split("/").pop();
    td.title = texto;
  } else {
    td.textContent = texto;
    if (texto.length > 40) td.title = texto;
  }
  return td;
}

async function verRegistroBanco(tabela, id) {
  const r = await chamar(null, "banco_linha", tabela, id);
  if (!r.ok) return;
  const t = el("table", "tabela ficha bd-registro");
  const vazios = r.campos.filter((c) => c.valor === null || c.valor === "");
  for (const c of r.campos) {
    if (vazios.includes(c)) continue;
    const tr = el("tr");
    const th = el("th", "", c.nome || c.coluna);
    if (c.nome) th.title = `No banco: ${c.coluna}`;
    const td = el("td");
    let texto = c.nome && c.tipo !== "texto" ? textoBanco(c.tipo, c.valor) : String(c.valor);
    if (/^[[{]/.test(texto) && !c.cortado) { try { texto = JSON.stringify(JSON.parse(texto), null, 1); } catch (e) { /* fica como está */ } }
    if (c.cortado) texto += "\n… (cortado aqui; o CSV leva o texto inteiro)";
    td.appendChild(el("div", texto.length > 200 || texto.includes("\n") ? "bd-longo" : "", texto));
    tr.append(th, td);
    t.appendChild(tr);
  }
  const corpo = el("div");
  corpo.appendChild(t);
  if (vazios.length) corpo.appendChild(el("p", "ajuda", `Sem valor: ${vazios.map((c) => c.nome || c.coluna).join(", ")}.`));
  abrirDialogo(r.nome, corpo, [botaoDialogo("Fechar", "btn secundario", fecharDialogo)], "largo");
}

function ligarBanco() {
  ligar("bd-medida", "onchange", desenharCrescimento);
  ligar("bd-form", "onsubmit", (ev) => {
    ev.preventDefault();
    bd.busca = $("bd-busca").value.trim();
    bd.pagina = 1;
    lerTabelaBanco();
  });
  // o "x" do campo de busca limpa e volta à tabela inteira
  ligar("bd-busca", "oninput", () => { if (!$("bd-busca").value && bd.busca) $("bd-form").requestSubmit(); });
  ligar("bd-anterior", "onclick", () => { bd.pagina -= 1; lerTabelaBanco(); });
  ligar("bd-proxima", "onclick", () => { bd.pagina += 1; lerTabelaBanco(); });
  ligar("bd-csv", "onclick", async () => {
    const r = await chamar($("bd-csv"), "banco_exportar", bd.tabela, bd.busca, bd.ordem);
    if (r.ok) status(`${numero(r.linhas, 0)} linha(s) salvas na pasta do projeto: ${r.arquivo}`, "ok", r.arquivo);
  });
}
