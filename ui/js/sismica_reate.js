// SIAPP — linhas sísmicas do REATE: escolher e baixar em 2 Documentos › Linhas sísmicas, ver o traçado no Mapa (motor/sismica_reate.py).
"use strict";

const rs = { bacia: "", levs: [], lev: null, arquivos: [], estados: new Map(), vez: 0, noMapa: null, camada: null, tracos: [] };
const RS_MAX = 300;                                             // linhas da tabela de uma vez
const TIPO_SISMICA = { anp_sismica_2d: "2D", anp_sismica_3d: "3D" };

const mesmoLev = (a, b) => Boolean(a && b) && a.nome === b.nome && a.tipo === b.tipo;
const nomeProcesso = (a) => a.processo || "processamento não informado";

// ------------------------------------------------------------------ a tela
function abrirTelaSismica() {
  const sel = $("rs-bacia");
  if (sel.options.length < 2) for (const o of $("sel-bacia").options) if (o.value) sel.appendChild(new Option(o.value, o.value));
  if (!projetoAberto) { limpar($("rs-painel")).appendChild(el("p", "ajuda", "Abra primeiro o projeto (Início).")); return; }
  if (!sel.value && baciaAnterior) sel.value = baciaAnterior;
  if (!rs.lev) mostrarBaixadas();
}

async function mostrarBaixadas(botao = null) {
  const vez = ++rs.vez;
  rs.lev = null;
  marcarLevantamento();
  const r = await chamar(botao, "sismica_baixadas");
  if (!r.ok || vez !== rs.vez) return;
  const cx = limpar($("rs-painel"));
  cx.appendChild(el("h2", "", "Linhas sísmicas já baixadas"));
  if (!r.arquivos.length) {
    cx.appendChild(el("p", "ajuda", "Nenhuma ainda. Escolha a bacia ao lado e clique em Ver os levantamentos."));
    return;
  }
  cx.appendChild(el("p", "ajuda", `${numero(r.arquivos.length, 0)} arquivo(s), ${tamanho(r.arquivos.reduce((s, a) => s + a.tamanho, 0))} no computador.`));
  const t = tabelaSismica(["Bacia", "Levantamento", "Arquivo", "Tamanho", ""]);
  for (const a of r.arquivos) {
    const tr = el("tr");
    tr.append(el("td", "", a.bacia), el("td", "", `${a.levantamento} (${a.tipo})`), el("td", "rs-nome", a.nome), el("td", "rs-num", tamanho(a.tamanho)));
    const td = el("td");
    td.appendChild(botaoDialogo("Abrir", "btn secundario pequeno", (e) => abrirSismica(a.rel, e.currentTarget)));
    tr.appendChild(td);
    t.tBodies[0].appendChild(tr);
  }
  cx.appendChild(cartaoTabela(t));
}

function cartaoTabela(t) {
  const c = el("div", "ag-cartao ag-rolar");
  c.appendChild(t);
  return c;
}

function tabelaSismica(colunas) {
  const t = el("table", "ag-tabela rs-tabela"), th = el("thead"), tr = el("tr");
  t.dataset.tlBusca = "nao";
  for (const c of colunas) tr.appendChild(el("th", c === "Tamanho" ? "rs-num" : "", c));
  th.appendChild(tr);
  t.append(th, el("tbody"));
  return t;
}

async function listarLevantamentos(botao = null, atualizar = false) {
  const bacia = $("rs-bacia").value;
  if (!bacia) { status("Escolha a bacia primeiro.", "erro"); return false; }
  const r = await chamar(botao, "sismica_reate_listar", bacia, atualizar);
  if (!r.ok || $("rs-bacia").value !== bacia) return false;
  if (rs.bacia !== bacia) $("rs-filtro").value = "";
  Object.assign(rs, { bacia, levs: r.levantamentos, listadoEm: r.listado_em });
  $("rs-lista-box").hidden = false;
  desenharLevantamentos();
  status(r.levantamentos.length ? `${bacia}: ${r.levantamentos.length} levantamento(s) de sísmica no REATE.` : `O REATE não tem sísmica de superfície em ${bacia}.`, "ok");
  return true;
}

function desenharLevantamentos() {
  const q = norm($("rs-filtro").value).trim(), ul = limpar($("rs-lista"));
  const vistos = rs.levs.filter((v) => norm(`${v.nome} ${v.tipo}`).includes(q));
  const res = limpar($("rs-resumo"));
  res.append(`${vistos.length} de ${rs.levs.length} levantamento(s). Lista de ${dataBr(rs.listadoEm)}. `);
  const b = botaoDialogo("Atualizar", "link", (e) => listarLevantamentos(e.currentTarget, true));
  res.appendChild(b);
  for (const v of vistos) {
    const x = el("button", "ag-poco");
    x.type = "button";
    x.append(el("b", "", v.nome), el("span", "ajuda", `${v.tipo} · ` + (v.tipo === "2D" && v.linhas ? `${numero(v.linhas, 0)} linha(s) · ` : "") +
      `${numero(v.arquivos, 0)} arquivo(s) · ${tamanho(v.bytes)}`));
    x.onclick = () => abrirLevantamento(v);
    x._lev = v;
    ul.appendChild(x);
  }
  marcarLevantamento();
}

function marcarLevantamento() {
  for (const b of $("rs-lista").children) b.classList.toggle("ativa", mesmoLev(b._lev, rs.lev));
}

async function abrirLevantamento(v) {
  const vez = ++rs.vez, bacia = rs.bacia;
  rs.lev = { ...v, bacia };
  marcarLevantamento();
  const r = await chamar(null, "sismica_reate_arquivos", bacia, v.nome, v.tipo);
  if (!r.ok || vez !== rs.vez) return;
  rs.arquivos = r.arquivos;
  const cx = limpar($("rs-painel")), acoes = el("div", "rs-acoes");
  cx.append(el("h2", "", v.nome), el("p", "ajuda", `${bacia} · sísmica ${v.tipo} · ${numero(v.arquivos, 0)} arquivo(s) · ${tamanho(v.bytes)} ao todo`));
  if (v.tipo === "3D") {
    cx.appendChild(el("p", "ajuda", "Sísmica 3D vem em arquivos grandes. O SIAPP baixa todos, mas só abre os de até " +
      "200 mil traços (em geral, menos de 1 GB), na ordem do arquivo e sem montar o cubo. Os maiores pedem um programa de interpretação sísmica."));
  } else if (v.bytes_navegacao) {
    acoes.appendChild(botaoDialogo("Ver as linhas no mapa", "btn", () => irPara("mapa", "mostrarLinhasReate", bacia, v.nome)));
  } else {
    cx.appendChild(el("p", "ajuda", "O REATE não traz a posição das linhas deste levantamento, então elas não vão para o mapa."));
  }
  const filtro = document.createElement("input");
  filtro.type = "search"; filtro.id = "rs-filtro-arq"; filtro.placeholder = "Filtrar: linha ou processamento";
  filtro.setAttribute("aria-label", "Filtrar os arquivos");
  filtro.oninput = desenharArquivosSismica;
  const todos = botaoDialogo("", "btn secundario", baixarVarios);
  todos.id = "rs-todos";
  acoes.append(filtro, todos);
  const t = tabelaSismica(["Linha", "Processamento", "Arquivo", "Tamanho", ""]);
  t.id = "rs-arquivos";
  const resto = el("p", "ajuda");
  resto.id = "rs-resto";
  cx.append(acoes, cartaoTabela(t), resto, comoLer("A mesma linha costuma vir em mais de um processamento. Empilhada: os traços foram somados, mas os mergulhos ainda " +
    "aparecem fora do lugar. Migrada: os reflexos foram levados para perto da posição certa, e é a que se usa para interpretar. Migrada em profundidade: " +
    "o eixo vertical é profundidade em metros, não tempo.", "Qual escolher"));
  desenharArquivosSismica();
}

function arquivosDoFiltro() {
  const q = norm($("rs-filtro-arq").value).trim();
  return rs.arquivos.filter((a) => norm(`${a.linha} ${nomeProcesso(a)} ${a.nome}`).includes(q))
    .sort((a, b) => !a.linha - !b.linha || a.linha.localeCompare(b.linha, "pt", { numeric: true }) || a.nome.localeCompare(b.nome));
}

function desenharArquivosSismica() {
  const lista = arquivosDoFiltro(), corpo = limpar($("rs-arquivos").tBodies[0]);
  for (const a of lista.slice(0, RS_MAX)) {
    const tr = el("tr"), td = el("td");
    td.appendChild(botaoArquivoSismica(rs.lev, a));
    tr.append(el("td", "", a.linha || "—"), el("td", "", nomeProcesso(a)), el("td", "rs-nome", a.nome), el("td", "rs-num", tamanho(a.tamanho)), td);
    corpo.appendChild(tr);
  }
  $("rs-resto").textContent = lista.length > RS_MAX ? `Mostrando ${RS_MAX} de ${numero(lista.length, 0)}. Filtre para achar os outros.`
    : lista.length ? "" : "Nenhum arquivo com este filtro.";
  const faltam = lista.filter((a) => !a.rel);
  $("rs-todos").hidden = !faltam.length;
  $("rs-todos").textContent = `Baixar os ${numero(faltam.length, 0)} da lista (${tamanho(faltam.reduce((s, a) => s + a.tamanho, 0))})`;
}

// Baixar, na fila, Baixando… ou Abrir: o mesmo botão na tabela e no balão do mapa
function botaoArquivoSismica(lev, a) {
  const b = botaoDialogo("", "btn secundario pequeno", () => (a.rel ? abrirSismica(a.rel, b) : baixarSismica(lev, [a])));
  b.dataset.caminho = a.caminho;
  pintarBotaoSismica(b, a);
  return b;
}

function pintarBotaoSismica(b, a) {
  const e = rs.estados.get(a.caminho);
  b.textContent = a.rel ? "Abrir" : e === "fila" ? "Na fila" : e === "baixando" ? "Baixando…" : e === "erro" ? "Tentar de novo" : "Baixar";
  b.disabled = !a.rel && (e === "fila" || e === "baixando");
}

async function baixarSismica(lev, arquivos) {
  const r = await chamar(null, "sismica_reate_baixar", lev.bacia, lev.nome, lev.tipo, arquivos.map((a) => a.caminho));
  if (!r.ok) return;
  for (const a of arquivos) if (!a.rel && !rs.estados.has(a.caminho)) rs.estados.set(a.caminho, "fila");
  repintarSismica();
  status(`${r.enfileirados} arquivo(s) na fila de download.`, "trab");
}

function baixarVarios() {
  const lista = arquivosDoFiltro().filter((a) => !a.rel), lev = rs.lev;
  const total = tamanho(lista.reduce((s, a) => s + a.tamanho, 0));
  if (lista.length < 2) { baixarSismica(lev, lista); return; }
  abrirDialogo("Baixar vários arquivos", el("p", "", `São ${numero(lista.length, 0)} arquivos, ${total} ao todo. Dá para cancelar no meio e continuar depois.`),
    [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
      botaoDialogo(`Baixar ${total}`, "btn", () => { fecharDialogo(); baixarSismica(lev, lista); })]);
}

// Cada evento da fila de downloads passa aqui (catalogo.js, eventoDownload)
function sismicaBaixando(ev) {
  if (ev.tipo === "ocioso") { if (rs.estados.size) { rs.estados.clear(); repintarSismica(); } return; }
  if (!/^\/SISMICA_[23]D\//i.test(ev.caminho || "") || ev.tipo === "progresso") return;
  if (ev.tipo === "inicio") rs.estados.set(ev.caminho, "baixando");
  else if (ev.tipo === "erro") rs.estados.set(ev.caminho, "erro");
  else rs.estados.delete(ev.caminho);
  if (ev.tipo === "fim" && ev.arquivo_local) {
    for (const a of todosArquivosSismica()) if (a.caminho === ev.caminho) a.rel = ev.arquivo_local;
    colorirLinhasReate();
  }
  repintarSismica();
}

function todosArquivosSismica() {
  const m = rs.noMapa;
  return [...rs.arquivos, ...(m ? m.linhas.flatMap((l) => l.arquivos) : [])];
}

function repintarSismica() {
  const por = new Map(todosArquivosSismica().map((a) => [a.caminho, a]));
  for (const b of document.querySelectorAll("button[data-caminho]")) {
    const a = por.get(b.dataset.caminho);
    if (a) pintarBotaoSismica(b, a);
  }
}

// ------------------------------------------------------------------ da camada da ANP para o REATE
function popupSismicaAnp(props, nome, tipo) {
  const d = el("div");
  d.innerHTML = popupSig(props, nome);
  const lev = props && props.nome;
  if (lev) d.appendChild(botaoDialogo("Procurar no REATE", "btn secundario pequeno", () => irPara("docs", "procurarNoReate", lev, tipo)));
  return d;
}

async function procurarNoReate(nome, tipo) {
  rs.lev = { nome, tipo };                                      // a tela não abre nas já baixadas
  mostrarModoDocs("sismica");
  const vez = ++rs.vez, cx = limpar($("rs-painel"));
  cx.append(el("h2", "", nome), el("p", "ajuda", "Procurando nas bacias do REATE…"));
  const r = await chamar(null, "sismica_reate_procurar", nome, tipo);
  if (vez !== rs.vez) return;
  if (!r.ok || !r.bacia) {
    cx.lastChild.textContent = r.ok ? (r.sem_resposta.length ? `Não achei. O portal não respondeu em ${r.sem_resposta.join(", ")}: tente de novo mais tarde.`
      : `O REATE não tem a sísmica ${tipo} deste levantamento. O portal só guarda bacias em terra, e parte dos levantamentos ainda não está lá.`) : r.erro;
    return;
  }
  $("rs-bacia").value = r.bacia;
  if (!(await listarLevantamentos()) || vez !== rs.vez) return;
  const v = rs.levs.find((x) => x.nome === r.nome && x.tipo === tipo);
  if (v) abrirLevantamento(v);
  else cx.lastChild.textContent = `O levantamento está na bacia ${r.bacia}, mas sem arquivo de sísmica.`;
}

// ------------------------------------------------------------------ no mapa
async function mostrarLinhasReate(bacia, nome) {
  const r = await chamar(null, "sismica_reate_linhas", bacia, nome);
  if (!r.ok) return;
  if (!r.linhas.length) { status(`Não achei a posição das linhas de ${nome}. ${r.avisos.join(" ")}`, "erro"); return; }
  if (!mapa) criarMapa();
  if (!mapa) return;
  tirarLinhasReate();
  rs.noMapa = { bacia, nome, tipo: "2D", linhas: r.linhas };
  rs.tracos = r.linhas.map((l) => {
    const t = L.polyline(l.pontos.map(([x, y]) => [y, x]), { weight: 3 });
    t._linha = l;
    t.bindTooltip(escaparHtml(`Linha ${l.nome}`), { sticky: true });
    return t.bindPopup(() => popupLinhaReate(l), { maxWidth: 420 });
  });
  colorirLinhasReate();
  rs.camada = L.featureGroup(rs.tracos).addTo(mapa);
  $("mapa-vazio").hidden = true;
  $("rs-no-mapa").hidden = false;
  $("rs-no-mapa-nome").textContent = `${nome}: ${numero(r.linhas.length, 0)} linha(s) no mapa. Verde: não baixada. Laranja: já baixada.`;
  setTimeout(() => {
    if (!rs.camada) return;
    mapa.invalidateSize();
    mapa.fitBounds(rs.camada.getBounds().pad(0.1));
  }, 80);
  status(`${nome}: ${numero(r.linhas.length, 0)} linha(s) no mapa. Clique numa para baixar ou abrir.` +
    (r.sem_lugar.length ? ` ${numero(r.sem_lugar.length, 0)} arquivo(s) sem posição ficam só em Documentos.` : ""), "ok");
}

// as mesmas cores da legenda dos poços: pasta no REATE e arquivos baixados
function colorirLinhasReate() {
  for (const t of rs.tracos) t.setStyle({ color: t._linha.arquivos.some((a) => a.rel) ? CORES.baixado : CORES.reate });
}

function popupLinhaReate(l) {
  const d = el("div", "rs-popup"), lev = rs.noMapa;
  d.append(el("strong", "", `Linha ${l.nome}`), el("span", "ajuda", `${lev.nome} · ${lev.bacia}`));
  for (const a of l.arquivos) {
    const x = el("div");
    x.append(el("span", "", `${nomeProcesso(a)}, ${tamanho(a.tamanho)}`), botaoArquivoSismica(lev, a));
    d.appendChild(x);
  }
  return d;
}

function tirarLinhasReate() {
  if (rs.camada && mapa) mapa.removeLayer(rs.camada);
  Object.assign(rs, { camada: null, noMapa: null, tracos: [] });
  $("rs-no-mapa").hidden = true;
}

function esquecerLevantamentos() {                              // outro projeto aberto
  tirarLinhasReate();
  rs.vez++;
  Object.assign(rs, { bacia: "", levs: [], lev: null, arquivos: [] });
  rs.estados.clear();
  $("rs-lista-box").hidden = true;
  limpar($("rs-painel"));
}

function ligarSismicaReate() {
  ligar("rs-listar", "onclick", () => listarLevantamentos($("rs-listar")));
  ligar("rs-bacia", "onchange", () => { $("rs-lista-box").hidden = true; });
  ligar("rs-filtro", "oninput", desenharLevantamentos);
  ligar("rs-abrir", "onclick", () => abrirSismica(null, $("rs-abrir")));
  ligar("rs-baixadas", "onclick", () => mostrarBaixadas($("rs-baixadas")));
  ligar("rs-tirar", "onclick", tirarLinhasReate);
  ligar("ls-reate", "onclick", () => irPara("docs", "mostrarModoDocs", "sismica"));
}
