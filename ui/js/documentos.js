// SIAPP — aba Documentos: texto/OCR, busca, página, correções e dicionário.
"use strict";

let docs = [];                 // lista vinda do motor
let docAtual = null;           // {rel, pagina, n_paginas} da página aberta no painel
let termoAtual = "";
let paginaAtual = null;        // resposta de ver_pagina da página aberta
let achados = [];              // resultados da última busca, na ordem mostrada
let achadoAtual = -1;          // índice em `achados` da página aberta (-1: nenhum)
let verTexto = "final";        // "final" (arrumado) | "ocr" (como o OCR leu)
const gruposMexidos = new Map();   // grupos que o usuário abriu ou fechou: {chave: aberto}

// Tipos de documento (motor/tipos_documento.py): cada um tem a sua leitura. "" = todos.
let tipoDoc = "";
let tiposDoc = {};                  // {chave: rótulo}, na ordem da tela
const marcadosLer = new Set();      // documentos escolhidos na janela "Reconhecer texto" (nada vem marcado)
let estimativa = { paginas: {}, segundos_por_pagina: null, medida: false };
const ORIGEM_TIPO = { voce: "Escolhido por você.", nome: "Reconhecido pelo nome do arquivo.",
  pasta: "Reconhecido pela pasta do portal." };
// [singular, plural, o que a leitura faz]
const LEITURA_TIPO = {
  pasta_poco: ["pasta", "pastas", "Costumam ter muitas páginas escaneadas: é a leitura mais demorada. O tempo aparece ao marcar."],
  formulario: ["formulário", "formulários", "Quase todos têm texto próprio: levam segundos."],
  esquema: ["esquema", "esquemas", "Usa o leitor de ferramentas (OCR em inglês) e liga as ferramentas às corridas na aba Perfis."],
  folha_perfil: ["folha", "folhas", "Nas folhas compridas escaneadas, lê só o cabeçalho. As curvas ficam para ver."],
  pag: ["perfil", "perfis", "Extrai o texto para a busca. Os dados de lama e calha ficam na ficha do poço."],
  rocha_fluidos: ["arquivo", "arquivos", "Laudos viram texto. Fotos e lâminas ficam só para ver."],
  outro: ["arquivo", "arquivos", "O SIAPP não sabe o tipo destes arquivos. Abra um e escolha o tipo, ou leia assim mesmo."],
};

const SITUACAO = {
  pendente: "sem texto — clique para ver",
  desatualizado: "arquivo mudou — ler de novo",
  processado: "",
};

function descreverDoc(d) {
  if (d.situacao !== "processado")
    return d.ferramentas_lidas ? "ferramentas lidas" : d.so_ver ? "só para ver" : SITUACAO[d.situacao];
  if (d.parcial) return `${d.n_paginas} pág · cabeçalho lido`;
  const partes = [`${d.n_paginas} pág`];
  if (d.embutido) partes.push(`${d.embutido} com texto`);
  if (d.ocr) partes.push(`${d.ocr} por OCR`);
  return partes.join(" · ");
}

// Falta ler? Foto de rocha não tem texto, e o esquema já lido pela ficha ou pelo levantamento não precisa de novo.
function faltaLer(d) { return d.situacao !== "processado" && !d.so_ver && !d.ferramentas_lidas; }

async function carregarDocumentos() {
  if (!projetoAberto) {
    $("docs-resumo").textContent = "Abra primeiro o projeto (Início).";
    return;
  }
  if ($("vista-docs").classList.contains("modo-agp")) listarAgps();
  if ($("vista-docs").classList.contains("modo-sismica")) abrirTelaSismica();
  const r = await chamar(null, "documentos");
  if (!r.ok) return;
  docs = r.documentos;
  tiposDoc = r.tipos;
  const pend = docs.filter(faltaLer);
  $("docs-resumo").textContent = docs.length
    ? `${docs.length} documento(s) · ${pend.length} ainda não lido(s)`
    : "Nenhum PDF, TIF ou imagem baixado ainda. Baixe na Acervo › Catálogo do REATE.";
  idiomaPronto = r.idioma_ok;
  preencherFiltrosDocs();
  desenharDocs();
  carregarAtalhos();
  carregarDicionario();
}

// ---------------------------------------------------- lista: filtro e grupos
function preencherFiltrosDocs() {
  const opcoes = (id, valores, rotuloTodos) => {
    const sel = $(id);
    const atual = sel.value;
    limpar(sel).appendChild(new Option(rotuloTodos, ""));
    for (const v of valores) sel.appendChild(new Option(v, v));
    sel.value = valores.includes(atual) ? atual : "";
  };
  const unicos = (f) => [...new Set(docs.map(f).filter(Boolean))].sort((a, b) => a.localeCompare(b, "pt-BR"));
  opcoes("df-bacia", unicos((d) => d.bacia), "Todas as bacias");
  const bacia = $("df-bacia").value;
  opcoes("df-campo", unicos((d) => (!bacia || d.bacia === bacia) ? d.campo : ""), "Todos os campos");
}

function filtroDocs() {
  return { texto: norm($("df-texto").value.trim()), bacia: $("df-bacia").value, campo: $("df-campo").value,
           situacao: $("df-situacao").value };
}

// Os campos do filtro (o tipo escolhido em cima conta à parte)
function filtroPreenchido() {
  const f = filtroDocs();
  return Boolean(f.texto || f.bacia || f.campo || f.situacao);
}

function filtroAtivo() { return Boolean(tipoDoc) || filtroPreenchido(); }

// Só os campos do filtro, sem o tipo
function passaFiltroDocs(d, f = filtroDocs()) {
  if (f.bacia && d.bacia !== f.bacia) return false;
  if (f.campo && d.campo !== f.campo) return false;
  if (f.situacao === "revisado" ? !d.revisadas
      : f.situacao === "pendente" ? !faltaLer(d)
      : f.situacao && d.situacao !== f.situacao) return false;
  if (f.texto && !norm(`${d.nome} ${d.poco} ${d.pasta} ${d.campo}`).includes(f.texto)) return false;
  return true;
}

function docsFiltrados() {
  const f = filtroDocs();
  return docs.filter((d) => (!tipoDoc || d.tipo === tipoDoc) && passaFiltroDocs(d, f));
}

function botaoDoc(d) {
  const li = el("li");
  const b = el("button");
  b.dataset.rel = d.rel;
  b.title = `${d.rel}\n${tamanho(d.tamanho)}`;
  if (docAtual && docAtual.rel === d.rel) b.classList.add("ativo");
  const info = el("span", "d-info");
  if (!tipoDoc) info.append(el("span", "d-tipo", tiposDoc[d.tipo] || ""));
  if (!$("df-agrupar").value) info.append(el("span", "", d.poco || "—"));
  const sel = el("span", "selo" + (d.situacao === "processado" || d.ferramentas_lidas ? " ok" : ""), descreverDoc(d));
  sel.id = "sit-" + d.rel;
  info.appendChild(sel);
  if (d.revisadas) info.appendChild(el("span", "selo rev", `${d.revisadas} revisada(s)`));
  b.append(el("span", "d-nome", d.nome), info);
  b.onclick = () => abrirPagina(d.rel, 1, d.situacao === "processado" ? termoAtual : "");
  li.appendChild(b);
  return li;
}

function grupoDocs(chave, classe, rotulo, sub, n, abertoPadrao) {
  const g = el("details", "grupo-docs " + classe);
  g.dataset.chave = chave;
  // com filtro, tudo começa aberto; o que a pessoa abriu ou fechou fica assim quando a lista é redesenhada
  const guarda = (filtroPreenchido() ? "filtro:" : "") + chave;
  g.open = gruposMexidos.has(guarda) ? gruposMexidos.get(guarda) : filtroPreenchido() || abertoPadrao;
  const s = el("summary");
  s.append(el("span", "g-nome", rotulo));
  if (sub) s.append(el("span", "g-campo", sub));
  s.append(el("span", "contagem", String(n)));
  g.appendChild(s);
  s.onclick = () => gruposMexidos.set(guarda, !g.open);
  return g;
}

// Redesenha a lista sem mexer na rolagem: a coluna inteira rola junto, e esvaziar a lista a levaria a outro ponto.
function desenharDocs() {
  const coluna = $("vista-docs").querySelector(".lateral"), rolagem = coluna.scrollTop;
  montarListaDocs();
  coluna.scrollTop = rolagem;
}

function montarListaDocs() {
  const caixa = limpar($("lista-docs"));
  const lista = docsFiltrados();
  const agrupar = $("df-agrupar").value;
  const filtrando = filtroPreenchido();
  const doTipo = tipoDoc ? docs.filter((d) => d.tipo === tipoDoc).length : docs.length;
  desenharTiposDoc();
  desenharLeitura();
  $("df-resumo").textContent = filtrando ? `${lista.length} de ${doTipo} documento(s) no filtro.` : "";
  $("df-limpar").hidden = !filtrando;
  $("btn-reler-filtro").hidden = !filtrando || !lista.length;
  $("btn-reler-filtro").textContent = `Reler os ${lista.length} do filtro`;
  atualizarEscopo();
  if (!lista.length) {
    if (docs.length) caixa.appendChild(el("p", "ajuda", filtrando ? "Nenhum documento neste filtro." : "Nenhum documento deste tipo."));
    return;
  }
  if (!agrupar) {
    const ul = el("ul", "lista-docs");
    for (const d of lista) ul.appendChild(botaoDoc(d));
    caixa.appendChild(ul);
    return;
  }
  const porBacia = new Map();
  for (const d of lista) {
    const b = d.bacia || "Sem bacia";
    if (!porBacia.has(b)) porBacia.set(b, new Map());
    const pocos = porBacia.get(b);
    const p = d.poco || "—";
    if (!pocos.has(p)) pocos.set(p, []);
    pocos.get(p).push(d);
  }
  const muitos = lista.length > 40;
  for (const [bacia, pocos] of [...porBacia].sort((a, b) => a[0].localeCompare(b[0], "pt-BR"))) {
    const nb = [...pocos.values()].reduce((n, x) => n + x.length, 0);
    const gb = grupoDocs("b:" + bacia, "bacia", bacia, "", nb, true);
    for (const [poco, ds] of [...pocos].sort((a, b) => a[0].localeCompare(b[0], "pt-BR"))) {
      const temAtivo = docAtual && ds.some((d) => d.rel === docAtual.rel);
      const gp = grupoDocs(`p:${bacia}/${poco}`, "poco", poco, ds[0].campo || "", ds.length, !muitos || temAtivo);
      if (agrupar === "pasta") {
        const porPasta = new Map();
        for (const d of ds) {
          const k = d.pasta || "(raiz do poço)";
          if (!porPasta.has(k)) porPasta.set(k, []);
          porPasta.get(k).push(d);
        }
        for (const [pasta, dd] of [...porPasta].sort((a, b) => a[0].localeCompare(b[0], "pt-BR"))) {
          const gq = grupoDocs(`q:${bacia}/${poco}/${pasta}`, "pasta", pasta, "", dd.length, true);
          const ul = el("ul", "lista-docs");
          for (const d of dd) ul.appendChild(botaoDoc(d));
          gq.appendChild(ul);
          gp.appendChild(gq);
        }
      } else {
        const ul = el("ul", "lista-docs");
        for (const d of ds) ul.appendChild(botaoDoc(d));
        gp.appendChild(ul);
      }
      gb.appendChild(gp);
    }
    caixa.appendChild(gb);
  }
}

// ---------------------------------------------------- tipos: escolher, ler e corrigir
function desenharTiposDoc() {
  const caixa = limpar($("docs-tipos"));
  if (!docs.length) return;
  const botao = (chave, rotulo, n) => {
    const b = el("button", "tipo-doc" + (tipoDoc === chave ? " ativo" : "") + (chave === "outro" && n ? " avisa" : ""));
    b.type = "button";
    b.dataset.tipo = chave;
    b.setAttribute("aria-pressed", String(tipoDoc === chave));
    b.append(el("span", "", rotulo), el("span", "contagem", numero(n, 0)));
    b.onclick = () => escolherTipoDoc(chave);
    caixa.appendChild(b);
  };
  botao("", "Todos", docs.length);
  for (const [chave, rotulo] of Object.entries(tiposDoc)) botao(chave, rotulo, docs.filter((d) => d.tipo === chave).length);
}

function escolherTipoDoc(chave) {
  tipoDoc = chave;
  desenharDocs();
}

function duracao(s) {
  if (s < 90) return "1 minuto";
  if (s < 5400) return `${Math.round(s / 60)} minutos`;
  return `${numero(s / 3600, s < 36000 ? 1 : 0)} horas`;
}

// O tempo do OCR das pastas: pela velocidade medida aqui ou, sem leituras anteriores, pela faixa de referência
function textoTempo(paginas) {
  const [a, b] = estimativa.segundos_por_pagina || [9, 35];
  const [de, ate] = [duracao(paginas * a), duracao(paginas * b)];
  if (estimativa.medida) return `cerca de ${de}, pela velocidade das leituras já feitas neste projeto`;
  return `${de === ate ? `cerca de ${de}` : `entre ${de} e ${ate}`} (aproximação: ${a} a ${b} s por página)`;
}

let idiomaPronto = true;       // o idioma português do OCR já está no computador
function desenharLeitura() {
  const falta = docsFiltrados().filter(faltaLer);
  // o esquema tem OCR próprio, em inglês; os formulários já trazem o texto
  $("aviso-idioma").hidden = idiomaPronto || !falta.length || ["esquema", "formulario"].includes(tipoDoc);
  $("doc-segunda").parentElement.hidden = tipoDoc === "esquema";
  $("docs-ler").hidden = !docs.length;
  const n = numero(falta.length, 0), onde = filtroAtivo() ? " nesta lista" : "";
  $("ler-texto").textContent = falta.length
    ? `${n} ${falta.length === 1 ? "documento ainda sem texto" : "documentos ainda sem texto"}${onde}: a busca não procura dentro ${falta.length === 1 ? "dele" : "deles"}.`
    : docsFiltrados().length ? `Nada por ler${onde}.` : "Nenhum documento deste tipo baixado ainda.";
  $("btn-ocr").disabled = !docs.some(faltaLer);
  $("btn-ler-pendentes").hidden = !falta.length;
  $("btn-ler-pendentes").textContent = falta.length === 1 ? "Ler o pendente" : `Ler os ${n} pendentes`;
}

// ------------------------------------------------- janela "Reconhecer texto (OCR)": escolher o que ler
const MAX_LISTADOS = 300;             // linhas desenhadas; "Marcar todos" vale também para as que não aparecem
const MUITOS_DOCS = 50, MUITAS_PAGINAS = 500;      // acima disto, avisa antes (os formulários não contam: levam segundos)
const TIPOS_POR_PAGINA = new Set(["pasta_poco", "pag", "rocha_fluidos", "outro"]);   // lidos página a página
let janelaLer = null;                 // {tipo, texto, aceito, contando} enquanto a janela está aberta

function docsMarcados() { return docs.filter((d) => marcadosLer.has(d.rel) && faltaLer(d)); }

function paginasPorLer(lista) {
  return lista.reduce((n, d) => n + (TIPOS_POR_PAGINA.has(d.tipo) ? estimativa.paginas[d.rel] || 0 : 0), 0);
}

function semContagem(lista) {
  return lista.filter((d) => TIPOS_POR_PAGINA.has(d.tipo) && !(d.rel in estimativa.paginas));
}

function saoMuitos(lista) {
  return lista.filter((d) => d.tipo !== "formulario").length > MUITOS_DOCS || paginasPorLer(lista) > MUITAS_PAGINAS;
}

// Conta as páginas aos poucos, para a janela responder enquanto isso. `quais` é relida a cada volta.
async function contarPaginas(quais, continua = () => true, aoAndar = () => {}) {
  for (;;) {
    const rels = semContagem(quais()).slice(0, 25).map((d) => d.rel);
    if (!rels.length || !continua()) return;
    const r = await chamar(null, "estimar_leitura", rels);
    if (!r.ok) return;
    const vazias = Object.fromEntries(rels.map((x) => [x, null]));
    estimativa = { ...r, paginas: { ...estimativa.paginas, ...vazias, ...r.paginas } };
    aoAndar();
  }
}

function itensAvisoMuitos(lista) {
  const n = lista.length, paginas = paginasPorLer(lista), [a, b] = estimativa.segundos_por_pagina || [9, 35];
  const quantos = `${numero(n, 0)} ${n === 1 ? "documento" : "documentos"}`;
  const contou = !semContagem(lista).length;
  return [
    paginas && contou ? `${quantos}, com ${numero(paginas, 0)} páginas: ${textoTempo(paginas)}.`
      : `${quantos}. O SIAPP ainda não contou as páginas de todos. Cada página escaneada leva ` +
        (estimativa.medida ? `cerca de ${numero(a, 0)} s, pela velocidade das leituras já feitas neste projeto.`
          : `de ${a} a ${b} s (aproximação).`),
    "A leitura segue enquanto você usa o SIAPP, um documento por vez. Dá para cancelar a qualquer momento: o que já foi lido fica guardado.",
    "Para esperar menos, escolha só os poços de que precisa agora.",
  ];
}

function abrirReconhecer(manter = false) {
  if (!manter) marcadosLer.clear();
  const j = manter && janelaLer ? janelaLer : { tipo: tipoDoc, texto: "", aceito: false };
  janelaLer = j;
  const corpo = el("div", "ocr-dlg");
  corpo.append(el("p", "", "O SIAPP olha a imagem de cada página escaneada e escreve o texto que está nela. Depois disso, a busca "
    + "acha palavras dentro do documento. O arquivo original não muda."));
  const base = () => docs.filter((d) => faltaLer(d) && passaFiltroDocs(d));
  const tipo = el("select");
  tipo.id = "ler-tipo-sel";
  tipo.setAttribute("aria-label", "Tipo de documento");
  const pendentes = base();
  tipo.appendChild(new Option(`Todos os tipos (${numero(pendentes.length, 0)})`, ""));
  for (const [chave, rotulo] of Object.entries(tiposDoc)) {
    const n = pendentes.filter((d) => d.tipo === chave).length;
    if (n) tipo.appendChild(new Option(`${rotulo} (${numero(n, 0)})`, chave));
  }
  tipo.value = j.tipo;
  if (tipo.selectedIndex < 0) tipo.value = j.tipo = "";
  const texto = el("input");
  texto.id = "ler-filtro";
  texto.type = "search";
  texto.placeholder = "Filtrar: nome, poço ou pasta";
  texto.autocomplete = "off";
  texto.value = j.texto;
  const campos = el("div", "ocr-campos");
  campos.append(tipo, texto);
  corpo.appendChild(campos);
  if (filtroPreenchido()) corpo.appendChild(el("p", "ajuda", "Só aparecem os documentos do filtro que está na lista ao lado."));
  const explica = el("p", "ajuda ocr-explica");
  const marcar = botaoDialogo("", "btn secundario pequeno", marcarTodos);
  marcar.id = "ler-marcar";
  const desmarcar = botaoDialogo("Desmarcar todos", "btn secundario pequeno", () => { marcadosLer.clear(); j.aceito = false; listar(); });
  desmarcar.id = "ler-desmarcar";
  const acoes = el("div", "linha ocr-acoes");
  acoes.append(marcar, desmarcar);
  const lista = el("div", "ler-pastas");
  lista.id = "ler-pastas";
  const tempo = el("p", "ocr-tempo");
  tempo.id = "ler-tempo";
  tempo.setAttribute("role", "status");
  corpo.append(explica, acoes, lista, tempo);
  const ler = botaoDialogo("Ler", "btn", () => lerDocumentos(docsMarcados(), j.aceito, () => abrirReconhecer(true)));
  ler.id = "btn-processar";

  let mostrados = [];
  const visiveis = () => {
    const t = norm(j.texto.trim());
    return base().filter((d) => (!j.tipo || d.tipo === j.tipo) && (!t || norm(`${d.nome} ${d.poco} ${d.pasta} ${d.campo}`).includes(t)))
      .sort((a, b) => (a.poco || a.nome).localeCompare(b.poco || b.nome, "pt-BR", { numeric: true }));
  };
  const medida = (d) => { const n = estimativa.paginas[d.rel]; return n ? `${numero(n, 0)} pág` : tamanho(d.tamanho); };

  function resumir() {
    const m = docsMarcados(), paginas = paginasPorLer(m), faltam = semContagem(m).length;
    ler.disabled = !m.length;
    ler.textContent = m.length ? `Ler ${numero(m.length, 0)} ${m.length === 1 ? "documento" : "documentos"}` : "Ler";
    desmarcar.disabled = !m.length;
    tempo.textContent = !m.length ? "Nenhum marcado."
      : faltam ? `Contando as páginas… faltam ${numero(faltam, 0)} ${faltam === 1 ? "documento" : "documentos"}.`
      : paginas ? `${numero(paginas, 0)} ${paginas === 1 ? "página" : "páginas"}: ${textoTempo(paginas)}. Páginas que já têm texto levam segundos.`
      : "";
    for (const l of lista.querySelectorAll("label")) l.lastChild.textContent = medida(l.doc);
  }

  async function contar() {
    if (j.contando) return;
    j.contando = true;
    await contarPaginas(() => [...docsMarcados(), ...mostrados.slice(0, 100)], () => corpo.isConnected, resumir);
    j.contando = false;
    if (corpo.isConnected) resumir();
  }

  function listar() {
    const todos = visiveis(), rolagem = lista.scrollTop;
    mostrados = todos.slice(0, MAX_LISTADOS);
    explica.textContent = j.tipo ? LEITURA_TIPO[j.tipo][2] : "";
    explica.hidden = !explica.textContent;
    marcar.textContent = `Marcar todos (${numero(todos.length, 0)})`;
    marcar.disabled = !todos.length || todos.every((d) => marcadosLer.has(d.rel));
    limpar(lista);
    for (const d of mostrados) {
      const l = el("label"), c = el("input"), nome = el("span", "lp-nome", d.poco || d.nome);
      c.type = "checkbox";
      c.checked = marcadosLer.has(d.rel);
      c.dataset.rel = d.rel;
      c.onchange = () => {
        if (c.checked) marcadosLer.add(d.rel); else marcadosLer.delete(d.rel);
        marcar.disabled = todos.every((x) => marcadosLer.has(x.rel));
        resumir();
        contar();
      };
      if (d.poco) nome.append(" ", el("span", "ajuda", d.nome));
      l.title = d.rel;
      l.doc = d;
      l.append(c, nome);
      if (!j.tipo) l.append(el("span", "ajuda", tiposDoc[d.tipo] || ""));
      l.append(el("span", "ajuda", medida(d)));
      lista.appendChild(l);
    }
    if (!todos.length) lista.appendChild(el("p", "ajuda", "Nenhum documento sem texto aqui."));
    if (todos.length > mostrados.length)
      lista.appendChild(el("p", "ajuda", `Mais ${numero(todos.length - mostrados.length, 0)} não cabem na lista: filtre pelo nome ou pelo poço. “Marcar todos” inclui estes também.`));
    lista.scrollTop = rolagem;
    resumir();
    contar();
  }

  function marcarTodos() {
    const novos = visiveis();
    const marcarJa = () => { for (const d of novos) marcadosLer.add(d.rel); };
    const juntos = [...new Set([...docsMarcados(), ...novos])];
    if (j.aceito || avisoDispensado("ocr_muitos") || !saoMuitos(juntos)) { marcarJa(); listar(); return; }
    pedirAviso("São muitos documentos de uma vez", itensAvisoMuitos(juntos), ["ocr_muitos"],
      () => { marcarJa(); j.aceito = true; abrirReconhecer(true); }, () => abrirReconhecer(true));
  }

  tipo.onchange = () => { j.tipo = tipo.value; lista.scrollTop = 0; listar(); };
  texto.oninput = () => { j.texto = texto.value; lista.scrollTop = 0; listar(); };
  j.contando = false;
  abrirDialogo("Reconhecer texto (OCR)", corpo, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo), ler], "largo");
  listar();
}

// Ler: avisa antes quando é a primeira leitura com OCR ou quando são muitos (`aceito`: já avisado ao marcar)
async function lerDocumentos(lista, aceito = false, voltar = fecharDialogo) {
  if (!lista.length) return;
  const demorados = lista.filter((d) => d.tipo !== "formulario");
  const itens = [], chaves = [];
  let titulo = "";
  if (!aceito && !avisoDispensado("ocr_muitos")) {
    if (demorados.length <= MUITOS_DOCS) await contarPaginas(() => demorados);
    if (saoMuitos(lista)) {
      titulo = "São muitos documentos de uma vez";
      itens.push(...itensAvisoMuitos(lista));
      chaves.push("ocr_muitos");
    }
  }
  if (demorados.length && !avisoVisto("ocr")) {
    titulo = titulo || AVISOS_PRIMEIRA_VEZ.ocr.titulo;
    itens.push(...AVISOS_PRIMEIRA_VEZ.ocr.itens);
    chaves.push("ocr");
  }
  const rels = lista.map((d) => d.rel);
  if (itens.length) pedirAviso(titulo, itens, chaves, () => enfileirarLeitura(rels), voltar);
  else enfileirarLeitura(rels);
}

async function enfileirarLeitura(rels) {
  fecharDialogo();
  const r = await chamar($("btn-ler-pendentes"), "processar_documentos", rels, segundaPassadaOcr());
  if (!r.ok) return;
  marcadosLer.clear();
  desenharLeitura();
  status(`${numero(r.enfileirados, 0)} documento(s) na fila de leitura.`, "trab");
}

function lerPendentes() { lerDocumentos(docsFiltrados().filter(faltaLer)); }

// Tipo do documento aberto: mostra de onde veio e deixa corrigir
function desenharTipoPagina(r) {
  tiposDoc = r.tipos || tiposDoc;         // a página pode abrir (vinda de outra aba) antes de a lista carregar
  const sel = limpar($("pg-tipo"));
  for (const [chave, rotulo] of Object.entries(tiposDoc)) sel.appendChild(new Option(rotulo, chave));
  sel.value = r.tipo;
  $("pg-tipo-origem").textContent = ORIGEM_TIPO[r.tipo_origem]
    || (r.tipo_detalhe ? `Da pasta ${r.tipo_detalhe}, sem grupo próprio.` : "O nome e a pasta não dizem o que é.");
  $("pg-tipo-auto").hidden = r.tipo_origem !== "voce";
  const f = limpar($("pg-ferramentas"));
  f.hidden = !r.esquema;
  if (!r.esquema) return;
  const lista = r.esquema.ferramentas;
  f.append(lista.length ? "Ferramentas reconhecidas: " : r.esquema.aviso || "Nenhuma ferramenta reconhecida.");
  for (const x of lista) { const c = el("span", "chip", x.codigo); c.title = x.nome; f.append(c, " "); }
}

async function mudarTipoPagina(tipo) {
  if (!docAtual) return;
  const rel = docAtual.rel;
  const r = await chamar(null, "definir_tipo_documento", rel, tipo);
  if (!r.ok) { desenharTipoPagina(paginaAtual); return; }
  const novo = { tipo: r.tipo, tipo_origem: r.tipo_origem, tipo_detalhe: r.tipo_detalhe, so_ver: r.so_ver };
  const d = docs.find((x) => x.rel === rel);
  if (d) Object.assign(d, novo, r.tipo === "esquema" ? {} : { ferramentas_lidas: false });
  if (paginaAtual && paginaAtual.rel === rel) {
    Object.assign(paginaAtual, novo, r.tipo === "esquema" ? {} : { esquema: null });
    desenharTipoPagina(paginaAtual);
  }
  if (tipoDoc) tipoDoc = r.tipo;          // a lista acompanha o arquivo para o grupo novo
  desenharDocs();
  status(`Tipo: ${tiposDoc[r.tipo]}. Vale só para este arquivo, que continua na mesma pasta.`, "ok");
}

function limparFiltroDocs() {
  $("df-texto").value = "";
  $("df-bacia").value = $("df-campo").value = $("df-situacao").value = "";
  preencherFiltrosDocs();
  desenharDocs();
}

// "Buscar em": o rótulo diz quantos documentos entram em cada escopo
function atualizarEscopo() {
  const sel = $("busca-escopo");
  const n = docsFiltrados().filter((d) => d.situacao === "processado").length;
  sel.options[1].textContent = !filtroAtivo() ? "só os do filtro ao lado"
    : filtroPreenchido() ? `só os do filtro ao lado (${n})` : `só em ${tiposDoc[tipoDoc]} (${n})`;
  sel.options[1].disabled = !filtroAtivo();
  sel.options[2].disabled = !(docAtual && docAtual.processado);
  sel.options[2].textContent = docAtual ? `só o documento aberto (${(docs.find((d) => d.rel === docAtual.rel) || {}).nome || "…"})` : "só o documento aberto";
  if (sel.selectedOptions[0] && sel.selectedOptions[0].disabled) sel.value = "todos";
}

function ligarDocumentos() {
  $("pg-tipo").onchange = () => mudarTipoPagina($("pg-tipo").value);
  $("pg-tipo-auto").onclick = () => mudarTipoPagina("");
  ligar("btn-reler-filtro", "onclick", relerFiltro);
  ligar("pg-sumario", "onchange", () => { const v = Number($("pg-sumario").value); if (v && docAtual) abrirPagina(docAtual.rel, v); });
  $("df-texto").oninput = desenharDocs;
  $("df-bacia").onchange = () => { preencherFiltrosDocs(); desenharDocs(); };
  for (const id of ["df-campo", "df-situacao", "df-agrupar"]) $(id).onchange = desenharDocs;
  $("df-limpar").onclick = limparFiltroDocs;
  $("busca-escopo").onchange = () => termoAtual && $("busca").value.trim() && buscar();
  $("pg-ir-form").onsubmit = (ev) => {
    ev.preventDefault();
    const n = parseInt($("pg-ir").value, 10);
    if (docAtual && n >= 1) abrirPagina(docAtual.rel, Math.min(n, docAtual.n_paginas), termoAtual);
  };
  $("ac-ant").onclick = () => irAchado(-1);
  $("ac-prox").onclick = () => irAchado(1);
  $("pg-ver-final").onclick = () => trocarVerTexto("final");
  $("pg-ver-ocr").onclick = () => trocarVerTexto("ocr");
  $("pg-editar").onclick = abrirEdicaoPagina;
  $("pg-copiar").onclick = copiarTextoPagina;
  $("pg-edicao-salvar").onclick = salvarEdicaoPagina;
  $("pg-edicao-cancelar").onclick = cancelarEdicaoPagina;
  $("pg-edicao-auto").onclick = voltarTextoAutomatico;
  // 1.6.0: leitura com a imagem e o texto lado a lado
  $("pg-aba-texto").onclick = () => mostrarAbaPagina("texto");
  $("pg-aba-dados").onclick = () => mostrarAbaPagina("dados");
  $("pg-busca").onclick = () => mostrarBuscaSobrePagina(!$("vista-docs").classList.contains("mostra-busca"));
  $("pg-edicao-texto").addEventListener("input", marcarEdicaoPagina);
  $("pg-edicao-texto").addEventListener("keydown", (ev) => {
    if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === "s") { ev.preventDefault(); salvarEdicaoPagina(); }
  });
  $("busca-fechar").onclick = () => mostrarBuscaSobrePagina(false);
  $("ed-so-pagina").onclick = abrirEdicaoPagina;
}

// ------------------------------------------------- leitura (1.6.0)
// A página aberta ocupa o lugar da busca: imagem à esquerda, texto ou dados do poço à
// direita, cada lado rolando sozinho. A busca volta por cima, no botão "Busca".
let abaPagina = "texto";        // "texto" | "dados"

function mostrarAbaPagina(pedida) {
  // documento sem texto: só os dados do poço, sem esquecer a aba que a pessoa escolheu
  const aba = pedida === "texto" && paginaAtual && !paginaAtual.processado ? "dados" : pedida;
  if (aba === pedida) abaPagina = aba;
  const texto = aba === "texto";
  $("pg-aba-texto").classList.toggle("ativa", texto);
  $("pg-aba-texto").setAttribute("aria-selected", String(texto));
  $("pg-aba-dados").classList.toggle("ativa", !texto);
  $("pg-aba-dados").setAttribute("aria-selected", String(!texto));
  $("pg-texto-box").hidden = !texto || !(paginaAtual && paginaAtual.processado);
  $("tr-box").hidden = texto;
  $("pg-quadro").classList.toggle("marcando", !texto);
  if (texto) limparCaixa(); else fecharEditor();
}

function mostrarBuscaSobrePagina(ligar) {
  $("vista-docs").classList.toggle("mostra-busca", Boolean(ligar) && !$("painel-pagina").hidden);
  $("pg-busca").classList.toggle("ativo", $("vista-docs").classList.contains("mostra-busca"));
  if (ligar) $("busca").focus();
}

// Recorte da imagem da página: um elemento com a página de fundo, posicionada na caixa.
// `caixa` em 0–1; `folga` (fração da altura da caixa) em volta. A altura sai da largura
// (aspect-ratio), então o recorte acompanha a coluna.
// `largura`: px do recorte quando a página inteira tivesse `largura` px de largura (escala
// de leitura fixa); `alturaMax`: limita a altura (o recorte encolhe, sem deformar).
function recorteDaPagina(elem, caixa, folga = 0.35, { largura = null, alturaMax = null } = {}) {
  const img = $("pg-img");
  const nw = img.naturalWidth || 1, nh = img.naturalHeight || 1;
  const h = caixa[3] - caixa[1];
  const fx = Math.min(0.02, folga * h * nh / nw), fy = folga * h;
  const x0 = Math.max(0, caixa[0] - fx), x1 = Math.min(1, caixa[2] + fx);
  const y0 = Math.max(0, caixa[1] - fy), y1 = Math.min(1, caixa[3] + fy);
  const w = Math.max(x1 - x0, 1e-3), hh = Math.max(y1 - y0, 1e-3);
  elem.style.backgroundImage = `url("${img.src}")`;
  elem.style.backgroundSize = `${100 / w}% ${100 / hh}%`;
  elem.style.backgroundPosition = `${w < 1 ? 100 * x0 / (1 - w) : 0}% ${hh < 1 ? 100 * y0 / (1 - hh) : 0}%`;
  elem.style.aspectRatio = `${w * nw} / ${hh * nh}`;
  const aspecto = (w * nw) / (hh * nh);
  let px = largura ? w * largura : null;
  if (alturaMax) px = Math.min(px || alturaMax * aspecto, alturaMax * aspecto);
  if (px) elem.style.width = `${Math.round(px)}px`;
}

// A caixa "Segunda leitura das páginas ruins" (0.53): ligada por padrão.
function segundaPassadaOcr() {
  const c = $("doc-segunda");
  return c ? c.checked : true;
}

async function processarEste() {
  if (!docAtual) return;
  const r = await chamar($("pg-processar"), "processar_documentos", [docAtual.rel], segundaPassadaOcr());
  if (!r.ok) return;
  $("pg-processar").disabled = true;
  status("Documento na fila de processamento. O texto aparece aqui quando terminar.", "trab");
}

// Reler os documentos do filtro, inclusive os já lidos (0.59): ex.: aplicar a segunda leitura (0.53) a uma pasta
async function relerFiltro() {
  const rels = docsFiltrados().map((d) => d.rel);
  if (!rels.length) return;
  const r = await chamar($("btn-reler-filtro"), "processar_documentos", rels, segundaPassadaOcr());
  if (r.ok) status(`${r.enfileirados} documento(s) na fila para ler de novo.`, "trab");
}

// Escopo da busca: todos, os documentos do filtro da lista (bacia, campo, poço, pasta…)
// ou só o documento aberto. null = todos.
function docsDoEscopo() {
  const escopo = $("busca-escopo").value;
  if (escopo === "este" && docAtual) return [docAtual.rel];
  if (escopo === "filtrados" && filtroAtivo())
    return docsFiltrados().filter((d) => d.situacao === "processado").map((d) => d.rel);
  return null;
}

async function buscar(ev) {
  if (ev) ev.preventDefault();
  const termo = $("busca").value.trim();
  if (!termo) return;
  termoAtual = termo;
  $("atalhos-box").open = false;   // abre espaço para os resultados; um clique reabre
  const escopo = docsDoEscopo();
  const r = await chamar($("btn-buscar"), "buscar_documentos", termo, $("tolerante").checked, escopo);
  if (!r.ok) return;
  const ul = $("resultados");
  ul.innerHTML = "";
  const resumo = $("busca-resumo");
  const onde = escopo === null ? "" : escopo.length === 1 && docAtual && escopo[0] === docAtual.rel
    ? " neste documento" : ` nos ${escopo.length} documento(s) ${filtroPreenchido() ? "do filtro" : `de ${tiposDoc[tipoDoc]}`}`;
  resumo.textContent = r.resultados.length
    ? `${r.resultados.length} página(s) em ${r.documentos} documento(s) para “${termo}”${onde}.`
    : `Nada encontrado para “${termo}”${onde}. Os documentos ainda não lidos não entram na busca.`;
  if (r.expansoes && r.expansoes.length) {
    const v = el("span", "variacoes", " Também procurei, como possível erro de OCR: ");
    r.expansoes.forEach((e, i) => {
      if (i) v.appendChild(document.createTextNode(" · "));
      e.variacoes.forEach((x, j) => {
        if (j) v.appendChild(document.createTextNode(", "));
        v.appendChild(el("code", "", x));
      });
    });
    resumo.appendChild(v);
  }
  // num documento só, na ordem das páginas; em vários, por relevância
  achados = escopo && escopo.length === 1 ? [...r.resultados].sort((a, b) => a.pagina - b.pagina) : r.resultados;
  achadoAtual = -1;
  achados.forEach((res, i) => {
    const li = el("li");
    const b = el("button");
    b.dataset.i = i;
    const cab = el("span", "r-cab");
    cab.append(el("strong", "", res.poco || "—"), el("span", "", res.arquivo),
               el("span", "", `pág ${res.pagina}`),
               el("span", "selo conv", tiposDoc[(docs.find((d) => d.rel === res.doc) || {}).tipo] || ""),
               el("span", "selo" + (res.metodo === "ocr" ? "" : " ok"), res.metodo === "ocr" ? "OCR" : "texto"));
    b.appendChild(cab);
    if (res.titulo) b.appendChild(el("span", "r-titulo", res.titulo));
    b.appendChild(trechoComDestaque(res.trecho));
    b.onclick = () => irAchado(0, i);
    li.appendChild(b);
    ul.appendChild(li);
  });
  if (docAtual) marcarAchado(docAtual.rel, docAtual.pagina);
}

// Anda pelos achados da busca, de documento em documento (‹ anterior · próximo ›).
function irAchado(delta, indice) {
  if (!achados.length) return;
  const i = indice !== undefined ? indice : Math.max(0, Math.min(achados.length - 1, achadoAtual + delta));
  if (indice === undefined && achadoAtual < 0 && delta < 0) return;
  const res = achados[i];
  achadoAtual = i;
  abrirPagina(res.doc, res.pagina, termoAtual);
}

function marcarAchado(rel, pagina) {
  const i = achados.findIndex((x) => x.doc === rel && x.pagina === pagina);
  if (i >= 0) achadoAtual = i;
  document.querySelectorAll(".resultados button.ativo").forEach((x) => x.classList.remove("ativo"));
  const box = $("pg-achados");
  box.hidden = !achados.length;
  if (!achados.length) return;
  const noAchado = i >= 0;
  $("ac-num").textContent = noAchado ? `achado ${i + 1} de ${achados.length}` : `${achados.length} achado(s)`;
  $("ac-termo").textContent = `“${termoAtual}”` + (noAchado ? "" : " — esta página não está entre eles");
  $("ac-ant").disabled = !noAchado ? achadoAtual < 0 : i <= 0;
  $("ac-prox").disabled = noAchado ? i >= achados.length - 1 : false;
  if (noAchado) {
    const b = document.querySelector(`.resultados button[data-i="${i}"]`);
    if (b) { b.classList.add("ativo"); b.scrollIntoView({ block: "nearest" }); }
  }
}

// O motor marca o termo com \x01 … \x02. Montamos o destaque com nós de texto
// (nunca innerHTML): o texto vem de OCR e pode conter qualquer caractere.
function trechoComDestaque(trecho) {
  const p = el("span", "r-trecho");
  for (const pedaco of trecho.split("\x01")) {
    const [marcado, resto] = pedaco.includes("\x02") ? pedaco.split("\x02") : [null, pedaco];
    if (marcado !== null) p.appendChild(el("mark", "", marcado));
    if (resto) p.appendChild(document.createTextNode(resto));
  }
  return p;
}

let pedidoPagina = 0;
async function abrirPagina(rel, pagina, termo) {
  if (edicaoPaginaSuja()) {
    mensagemEdicao("Salve ou cancele a edição do texto antes de sair desta página.");
    $("pg-edicao-texto").focus();
    return;
  }
  mostrarModoAgp(false);            // quem pede uma página quer vê-la, mesmo com o Leitor de AGP aberto
  const meu = ++pedidoPagina;
  $("painel-pagina").hidden = false;
  $("vista-docs").classList.add("lendo");
  mostrarBuscaSobrePagina(false);
  $("pg-num").textContent = "carregando…";
  const r = await chamar(null, "ver_pagina", rel, pagina, termo || "");
  if (meu !== pedidoPagina || !r.ok) return;
  paginaAtual = r;
  docAtual = { rel: r.rel, pagina: r.pagina, n_paginas: r.n_paginas, processado: r.processado };
  $("pg-nome").textContent = r.nome;
  $("pg-sub").textContent = r.titulo || "";
  $("pg-num").textContent = `pág ${r.pagina} de ${r.n_paginas}`;
  $("pg-ir").value = "";
  $("pg-ir").max = r.n_paginas;
  $("pg-ir").placeholder = String(r.pagina);
  $("pg-ir-form").hidden = r.n_paginas < 3;
  $("pg-ant").disabled = r.pagina <= 1;
  $("pg-prox").disabled = r.pagina >= r.n_paginas;
  $("pg-aviso").hidden = r.metodo !== "ocr";
  $("pg-pendente").hidden = r.processado;
  $("pg-parcial").hidden = r.parcial !== "cabecalho";
  desenharTipoPagina(r);
  $("pg-processar").disabled = false;
  $("pg-img").src = r.imagem;
  $("pg-aba-texto").disabled = !r.processado;
  $("pg-aba-texto").title = r.processado ? "" : "Documento ainda sem texto: processe para ver o texto";
  desenharSumario(r);
  iniciarTranscricao(r);
  fecharEditor();
  fecharEdicaoPagina();
  mostrarAbaPagina(abaPagina);
  mostrarAjustesPagina(r);
  desenharTextoPagina();
  if (aposRedesenhar) { const f = aposRedesenhar; aposRedesenhar = null; f(); }
  document.querySelectorAll("#lista-docs button").forEach((b) => b.classList.toggle("ativo", b.dataset.rel === r.rel));
  marcarAchado(r.rel, r.pagina);
  atualizarEscopo();
}

// Sumário do PDF (0.59): os marcadores do arquivo, quando ele tem, para pular para a seção.
function desenharSumario(r) {
  const s = $("pg-sumario");
  const itens = r.sumario || [];
  s.hidden = !itens.length;
  if (s.dataset.rel === r.rel && s.options.length) { marcarSumario(r.pagina); return; }
  s.dataset.rel = r.rel;
  limpar(s);
  if (!itens.length) return;
  s.appendChild(new Option(`Sumário (${itens.length})`, ""));
  for (const it of itens) {
    const o = new Option(`${"\u2003".repeat(Math.max(0, it.nivel - 1))}${it.titulo} · p. ${it.pagina}`, String(it.pagina));
    s.appendChild(o);
  }
  marcarSumario(r.pagina);
}
function marcarSumario(pagina) {
  const s = $("pg-sumario");
  let melhor = "";
  for (const o of s.options) if (o.value && Number(o.value) <= pagina) melhor = o.value;
  s.value = melhor;
}

function fecharPagina() {
  if (edicaoPaginaSuja()) {
    mensagemEdicao("Salve ou cancele a edição do texto antes de fechar a página.");
    return;
  }
  fecharEdicaoPagina();
  $("painel-pagina").hidden = true;
  $("vista-docs").classList.remove("lendo", "mostra-busca");
  docAtual = null;
  paginaAtual = null;
  pedidoPagina++;
  document.querySelectorAll("#lista-docs button.ativo, .resultados button.ativo").forEach((b) => b.classList.remove("ativo"));
  atualizarEscopo();
}

// ------------------------------------------- texto da página: arrumado, OCR, edição
const MODO_TEXTO = {
  remontado: ["texto arrumado", "Linhas, colunas e parágrafos remontados pelas posições das palavras na página"],
  ocr: ["como o OCR leu", ""],
  revisado: ["revisado", ""],
};

function desenharTextoPagina() {
  const r = paginaAtual;
  if (!r || !r.processado) return;
  const modo = MODO_TEXTO[r.modo_texto] || MODO_TEXTO.ocr;
  const selo = $("pg-modo");
  selo.className = "selo" + (r.modo_texto === "revisado" ? " revisado" : "");
  selo.textContent = modo[0];
  selo.title = r.revisao
    ? `Texto revisado à mão${r.revisao.autor ? " por " + r.revisao.autor : ""} em ${r.revisao.criado_em.slice(0, 16).replace("T", " ")}`
    : modo[1];
  $("pg-ver-final").classList.toggle("ativo", verTexto === "final");
  $("pg-ver-ocr").classList.toggle("ativo", verTexto === "ocr");
  $("pg-ver-final").textContent = r.modo_texto === "revisado" ? "Texto revisado" : "Texto arrumado";
  $("pg-texto").classList.toggle("revisado", r.modo_texto === "revisado");   // 0.59: a página editada à mão fica marcada
  const corpo = $("pg-texto");
  corpo.classList.toggle("ocr", verTexto === "ocr");
  if (verTexto === "ocr") {
    corpo.textContent = r.texto_ocr || "";
  } else {
    desenharTexto(r.segmentos);
  }
  $("pg-legenda").hidden = verTexto === "ocr";
  $("pg-corr-resumo").textContent = verTexto === "final" && r.n_corrigidas
    ? `${r.n_corrigidas} palavra(s) corrigida(s) nesta página` : "";
  const leg = r.legibilidade;
  $("pg-ilegivel").hidden = !(leg !== null && leg !== undefined && leg < 40);
  $("pg-ilegivel").textContent = `Texto pouco legível: só ${leg}% das palavras são palavras conhecidas `
    + "(página manuscrita, gráfico, carimbo ou imagem ruim). Use o texto como pista e confira tudo na imagem.";
  desenharErros(r.possiveis_erros || []);
}

function trocarVerTexto(modo) {
  verTexto = modo;
  fecharEditor();
  desenharTextoPagina();
}

async function copiarTextoPagina() {
  const texto = $("pg-texto").innerText;
  try {
    await navigator.clipboard.writeText(texto);
    status("Texto da página copiado.", "ok");
  } catch (e) {
    const sel = window.getSelection();
    const rng = document.createRange();
    rng.selectNodeContents($("pg-texto"));
    sel.removeAllRanges();
    sel.addRange(rng);
    status("Texto selecionado: use Ctrl+C para copiar.");
  }
}

// Palavras fora do dicionário: um clique abre o editor de correção com a sugestão
function desenharErros(erros) {
  const box = $("pg-erros-box");
  box.hidden = !erros.length || verTexto === "ocr";
  $("pg-erros-n").textContent = erros.length;
  const lista = limpar($("pg-erros"));
  for (const e of erros) {
    const c = el("button", "chip-erro");
    c.type = "button";
    c.append(e.palavra);
    if (e.vezes > 1) c.append(el("span", "sug", `×${e.vezes}`));
    if (e.sugestoes.length) c.append(el("span", "sug", "→ " + e.sugestoes[0]));
    c.title = e.sugestoes.length ? `Sugestões: ${e.sugestoes.join(", ")}` : "Sem sugestão no dicionário";
    c.onclick = () => corrigirPossivelErro(e);
    lista.appendChild(c);
  }
}

function corrigirPossivelErro(e) {
  if (verTexto !== "final") trocarVerTexto("final");
  const alvo = norm(e.palavra);
  const span = [...document.querySelectorAll("#pg-texto .pal, #pg-texto .corr")].find((x) => norm(x.textContent) === alvo);
  if (!span) return;
  const caixa = $("pg-texto");
  const topo = span.getBoundingClientRect().top - caixa.getBoundingClientRect().top + caixa.scrollTop;
  caixa.scrollTop = Math.max(0, topo - caixa.clientHeight / 2);
  abrirEditor(span, e.palavra, null, e.sugestoes[0] || e.palavra);
}

let textoAntesDaEdicao = null;

function edicaoPaginaSuja() {
  return !$("pg-edicao").hidden && textoAntesDaEdicao !== null && $("pg-edicao-texto").value !== textoAntesDaEdicao;
}

function mensagemEdicao(texto, erro = true) {
  const m = $("pg-edicao-msg");
  m.textContent = texto || "";
  m.hidden = !texto;
  m.style.color = erro ? "" : "var(--suave)";
}

function abrirEdicaoPagina() {
  if (!paginaAtual || !paginaAtual.processado) return;
  fecharEditor();
  textoAntesDaEdicao = paginaAtual.texto_editavel || "";
  $("pg-edicao-texto").value = textoAntesDaEdicao;
  $("pg-edicao-auto").hidden = !paginaAtual.revisao;
  $("pg-edicao-auto").textContent = "Voltar ao texto automático";
  delete $("pg-edicao-auto").dataset.confirmar;
  mensagemEdicao("");
  marcarEdicaoPagina();
  $("pg-edicao").hidden = false;
  $("pg-editar").disabled = true;
  $("pg-texto").hidden = true;
  $("pg-erros-box").hidden = true;
  $("pg-legenda").hidden = true;
  const area = $("pg-edicao-texto");
  area.focus();
  area.setSelectionRange(0, 0);
  area.scrollTop = 0;
}

// Diz, no alto da edição, se há texto escrito e ainda não salvo.
function marcarEdicaoPagina() {
  const suja = textoAntesDaEdicao !== null && $("pg-edicao-texto").value !== textoAntesDaEdicao;
  $("pg-edicao-estado").textContent = suja ? "Alterações não salvas" : "Nada mudou ainda";
  $("pg-edicao-estado").classList.toggle("suja", suja);
}

function fecharEdicaoPagina() {
  $("pg-edicao").hidden = true;
  $("pg-editar").disabled = false;
  $("pg-texto").hidden = false;
  $("pg-legenda").hidden = verTexto === "ocr";
  textoAntesDaEdicao = null;
}

function cancelarEdicaoPagina() {
  fecharEdicaoPagina();
  desenharTextoPagina();
}

async function salvarEdicaoPagina() {
  if (!docAtual) return;
  const texto = $("pg-edicao-texto").value;
  const r = await chamar($("pg-edicao-salvar"), "salvar_texto_pagina", docAtual.rel, docAtual.pagina, texto);
  if (!r.ok) { mensagemEdicao(r.erro); return; }
  fecharEdicaoPagina();
  verTexto = "final";
  status(`Texto da página ${r.pagina} revisado: já vale na busca.`, "ok");
  const d = docs.find((x) => x.rel === docAtual.rel);
  if (d && !(paginaAtual && paginaAtual.revisao)) { d.revisadas = (d.revisadas || 0) + 1; desenharDocs(); }
  abrirPagina(docAtual.rel, docAtual.pagina, termoAtual);
}

// Dois cliques (sem diálogo do navegador): o primeiro pede confirmação no próprio botão.
async function voltarTextoAutomatico() {
  const b = $("pg-edicao-auto");
  if (!b.dataset.confirmar) {
    b.dataset.confirmar = "1";
    b.textContent = "Confirmar: apagar a revisão desta página";
    setTimeout(() => { if (b.dataset.confirmar) { delete b.dataset.confirmar; b.textContent = "Voltar ao texto automático"; } }, 5000);
    return;
  }
  delete b.dataset.confirmar;
  const r = await chamar(b, "descartar_texto_pagina", docAtual.rel, docAtual.pagina);
  if (!r.ok) { mensagemEdicao(r.erro); return; }
  fecharEdicaoPagina();
  status(`A página ${r.pagina} voltou ao texto arrumado automaticamente.`, "ok");
  const d = docs.find((x) => x.rel === docAtual.rel);
  if (d && r.removida && d.revisadas) { d.revisadas -= 1; desenharDocs(); }
  abrirPagina(docAtual.rel, docAtual.pagina, termoAtual);
}

// ------------------------------------------- texto clicável e correções
// Tokens clicáveis: letras, dígitos, "_" e "-" (mesma fronteira que o motor usa
// para aplicar uma correção: "T-GRMAA3-RN" é um token só).
const RE_TOKEN = /[\p{L}\p{N}_-]+/gu;

function desenharTexto(segmentos) {
  const corpo = $("pg-texto");
  corpo.innerHTML = "";
  pintarSegmentos(corpo, segmentos);
}

// Texto clicável: palavras corrigidas coloridas, as outras abrem o editor ao clicar.
function pintarSegmentos(destino, segmentos) {
  const frag = document.createDocumentFragment();
  for (const sg of segmentos) {
    if (typeof sg !== "string") {
      const c = el("span", "corr " + sg.tipo, sg.t);
      c.dataset.orig = sg.orig;
      c.title = `O OCR leu: ${sg.orig}` + ORIGEM_CORRECAO[sg.tipo];
      c.onclick = () => abrirEditor(c, sg.orig, sg.tipo, sg.t);
      frag.appendChild(c);
      continue;
    }
    let pos = 0;
    for (const m of sg.matchAll(RE_TOKEN)) {
      if (m.index > pos) frag.appendChild(document.createTextNode(sg.slice(pos, m.index)));
      const w = el("span", "pal", m[0]);
      w.onclick = () => abrirEditor(w, m[0], null, m[0]);
      frag.appendChild(w);
      pos = m.index + m[0].length;
    }
    if (pos < sg.length) frag.appendChild(document.createTextNode(sg.slice(pos)));
  }
  destino.appendChild(frag);
}

const ORIGEM_CORRECAO = {
  auto: " (corrigida pelo SIAPP)",
  usuario: " (corrigida por você)",
  comunidade: " (corrigida pela comunidade)",
};

let edicao = null;   // {orig, tipo}

function abrirEditor(span, orig, tipo, atual) {
  document.querySelectorAll("#pg-texto .sel").forEach((x) => x.classList.remove("sel"));
  span.classList.add("sel");
  edicao = { orig, tipo };
  mostrarRecortePalavra(span, orig);
  $("ed-orig").textContent = orig;
  $("ed-estado").textContent = tipo === "auto" ? `→ corrigida pelo SIAPP para “${atual}”`
                             : tipo === "usuario" ? `→ você corrigiu para “${atual}”`
                             : tipo === "comunidade" ? `→ corrigida pela comunidade para “${atual}”` : "";
  $("ed-para").value = atual;
  const erro = paginaAtual && (paginaAtual.possiveis_erros || []).find((e) => norm(e.palavra) === norm(orig));
  const sug = limpar($("ed-sugestoes"));
  sug.hidden = !(erro && erro.sugestoes.length);
  if (erro && erro.sugestoes.length) {
    sug.appendChild(el("span", "ajuda", "Sugestões do dicionário:"));
    for (const x of erro.sugestoes) {
      const b = el("button", "chip-busca", x);
      b.type = "button";
      b.onclick = () => { $("ed-para").value = x; $("ed-para").focus(); };
      sug.appendChild(b);
    }
  }
  $("ed-manter").hidden = !(tipo === "auto" || tipo === "comunidade");
  $("ed-desfazer").hidden = tipo !== "usuario";
  mensagemEditor("");
  $("editor").hidden = false;
  $("ed-para").focus();
  $("ed-para").select();
}

function fecharEditor() {
  $("editor").hidden = true;
  edicao = null;
  document.querySelectorAll("#pg-texto .sel").forEach((x) => x.classList.remove("sel"));
}

// A palavra na imagem, ao lado do que o SIAPP leu: acha a caixa da n-ésima ocorrência
// (na ordem do texto) entre as palavras do OCR. Sem caixa (texto revisado à mão, palavra
// partida), o recorte não aparece.
function mostrarRecortePalavra(span, orig) {
  const rec = $("ed-recorte");
  const palavras = (paginaAtual && paginaAtual.palavras) || [];
  const alvo = norm(orig);
  const raiz = span.closest("#pg-texto");
  const antes = raiz ? [...raiz.querySelectorAll(".pal, .corr")].filter((x) => x.compareDocumentPosition(span) & 4) : [];
  let n = 0;
  if (raiz) n = antes.filter((x) => norm(x.dataset.orig || x.textContent) === alvo).length;
  const iguais = palavras.filter((w) => norm(String(w[4]).replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, "")) === alvo);
  const caixa = iguais[Math.min(n, iguais.length - 1)];
  rec.hidden = !caixa;
  $("ed-recorte-rotulo").hidden = !caixa;
  $("ed-leu-txt").hidden = Boolean(caixa);
  if (caixa) recorteDaPagina(rec, caixa, 0.25, { alturaMax: 64 });
  if (edicao) edicao.caixa = caixa ? caixa.slice(0, 4) : null;
  // tirar e juntar dependem de achar a palavra na imagem; texto reescrito à mão não tem caixas
  $("ed-so-aqui").hidden = !caixa || (paginaAtual && paginaAtual.modo_texto === "revisado");
}

// Chamado uma vez depois que a página é redesenhada (ver abrirPagina).
let aposRedesenhar = null;

// Depois de qualquer mudança no vocabulário: o motor já reindexou tudo.
// A página volta para o mesmo ponto do texto, e a palavra mexida pisca — sem isso o
// texto voltava ao topo e a correção (já colorida) ficava fora da vista.
async function aposVocabulario(r, msg, palavra) {
  if (!r.ok) { mensagemEditor(r.erro); return; }
  desenharDicionario(r);
  status(`${msg} ${r.paginas_atualizadas} página(s) atualizadas em todos os documentos.`, "ok");
  carregarAtalhos();
  reabrirPaginaNoMesmoPonto(palavra);
  if (termoAtual && $("busca").value.trim()) buscar();
}

// Reabre a página atual (texto novo) sem perder o ponto onde a pessoa estava lendo.
function reabrirPaginaNoMesmoPonto(palavra) {
  if (docAtual) {
    const rolaveis = ["pg-texto", "painel-pagina", "pg-col-img", "pg-col-lado"];
    const rolagem = Object.fromEntries(rolaveis.map((id) => [id, $(id).scrollTop]));
    const voltar = () => { for (const id of rolaveis) $(id).scrollTop = rolagem[id]; };
    aposRedesenhar = () => {
      voltar();
      // a imagem nova ainda carrega e muda a altura do painel: volta de novo quando chegar
      if (!$("pg-img").complete) $("pg-img").addEventListener("load", voltar, { once: true });
      if (palavra) realcarPalavra(palavra);
    };
    abrirPagina(docAtual.rel, docAtual.pagina, termoAtual);
  }
}

function realcarPalavra(palavra) {
  const alvo = norm(palavra);
  const achada = [...document.querySelectorAll("#pg-texto .corr, #pg-texto .pal")]
    .find((x) => norm(x.textContent) === alvo);
  if (!achada) return;
  achada.classList.add("piscar");
  const caixa = $("pg-texto");
  const topo = achada.getBoundingClientRect().top - caixa.getBoundingClientRect().top + caixa.scrollTop;
  if (topo < caixa.scrollTop || topo > caixa.scrollTop + caixa.clientHeight - 20)
    caixa.scrollTop = Math.max(0, topo - caixa.clientHeight / 2);
  setTimeout(() => achada.classList.remove("piscar"), 2400);
}

function norm(t) { return (t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase(); }

// Recusa ou aviso dentro do editor: a mensagem do rodapé pode ficar cortada.
function mensagemEditor(texto) {
  $("ed-msg").textContent = texto || "";
  $("ed-msg").hidden = !texto;
}

async function salvarCorrecao(ev) {
  ev.preventDefault();
  if (!edicao) return;
  const para = $("ed-para").value.trim();
  if (!para) {
    mensagemEditor("Escreva a forma certa. Se o que o SIAPP leu não é texto (logo, mancha, carimbo), use "
      + "“Não é texto: tirar”; se é metade de uma palavra partida, “Juntar com a próxima”.");
    $("ed-apagar").focus();
    return;
  }
  if (para === edicao.orig) {
    // igual ao que o OCR leu: numa palavra corrigida pelo dicionário/comunidade, é
    // "o OCR estava certo"; numa palavra comum, não há o que mudar
    if (edicao.tipo === "auto" || edicao.tipo === "comunidade") return manterOriginal();
    mensagemEditor("A forma correta é igual ao que o OCR leu. Digite como a palavra deveria ser lida — ou feche, se já está certa.");
    return;
  }
  const r = await chamar($("ed-form").querySelector("button[type=submit]"), "corrigir_palavra", edicao.orig, para);
  aposVocabulario(r, `“${edicao.orig}” agora é lida como “${para}”.`, para);
}

// 1.6.1: ajustes nas palavras do OCR, só nesta página (a caixa vem do recorte da imagem)
async function ajustarPalavra(acao) {
  if (!edicao || !docAtual) return;
  if (!edicao.caixa) {
    mensagemEditor("Não achei esta palavra na imagem. Use “Reescrever a página” para mudar o texto à mão.");
    return;
  }
  const botao = $(acao === "apagar" ? "ed-apagar" : "ed-juntar");
  const r = await chamar(botao, "ajustar_palavra", docAtual.rel, docAtual.pagina, acao, edicao.caixa);
  if (!r.ok) return;
  status(acao === "apagar" ? `“${edicao.orig}” saiu do texto desta página (não é texto).`
    : `Juntei ${r.texto} nesta página. Se a palavra junta ainda estiver errada, clique nela para corrigir.`, "ok");
  reabrirPaginaNoMesmoPonto(acao === "juntar" ? r.texto.split(" + ").join("") : null);
}

async function desfazerAjustesPagina() {
  if (!docAtual) return;
  const r = await chamar($("pg-ajustes-desfazer"), "desfazer_ajustes_pagina", docAtual.rel, docAtual.pagina);
  if (!r.ok) return;
  status("As palavras desta página voltaram a ser como o OCR leu.", "ok");
  reabrirPaginaNoMesmoPonto(null);
}

function mostrarAjustesPagina(r) {
  const a = (r && r.ajustes) || { apagadas: 0, juntadas: 0 };
  const partes = [];
  if (a.apagadas) partes.push(`${a.apagadas} ${a.apagadas === 1 ? "marca tirada" : "marcas tiradas"} (não é texto)`);
  if (a.juntadas) partes.push(`${a.juntadas} ${a.juntadas === 1 ? "palavra juntada" : "palavras juntadas"}`);
  $("pg-ajustes").hidden = !partes.length;
  $("pg-ajustes-txt").textContent = `Nesta página: ${partes.join(", ")}.`;
}

async function manterOriginal() {
  if (!edicao) return;
  const orig = edicao.orig;
  const r = await chamar($("ed-manter"), "manter_original", orig);
  aposVocabulario(r, `“${orig}” não será mais corrigida automaticamente.`, orig);
}

async function desfazerCorrecao() {
  if (!edicao) return;
  const orig = edicao.orig;
  const r = await chamar($("ed-desfazer"), "remover_correcao", orig);
  aposVocabulario(r, `Correção de “${orig}” desfeita.`, orig);
}

async function adicionarDoEditor() {
  const palavra = $("ed-para").value.trim();
  if (!palavra) return;
  const r = await chamar($("ed-adicionar"), "adicionar_palavra", palavra);
  aposVocabulario(r, `O SIAPP agora conhece “${palavra}” (também é palavra-chave da busca).`, palavra);
}

// ------------------------------------------------ palavras-chave (atalhos)
async function carregarAtalhos() {
  if (!projetoAberto) return;
  const r = await chamar(null, "palavras_chave");
  if (!r.ok) return;
  const caixa = $("atalhos");
  caixa.innerHTML = "";
  let algum = false;
  for (const c of r.categorias) {
    const minhas = c.categoria === "Minhas palavras";
    const termos = c.termos.filter((t) => t.paginas > 0 || minhas);
    if (!termos.length) continue;
    algum = true;
    const linha = el("div", "cat");
    linha.appendChild(el("span", "cat-nome", c.categoria));
    for (const t of termos) {
      const b = el("button", "chip-busca" + (t.paginas ? "" : " zero"));
      b.type = "button";
      b.append(el("span", "", t.termo), el("span", "n", String(t.paginas)));
      b.title = `${t.paginas} página(s) — clique para buscar`;
      b.onclick = () => { $("busca").value = t.termo; buscar(); };
      linha.appendChild(b);
    }
    caixa.appendChild(linha);
  }
  if (!algum) caixa.appendChild(el("p", "ajuda", "Leia documentos para ver as palavras-chave encontradas neles."));
}

// ------------------------------------------------------- dicionário
async function carregarDicionario() {
  if (!projetoAberto) return;
  const r = await chamar(null, "dicionario");
  if (r.ok) desenharDicionario(r);
}

function itemDic(texto, aoRemover, dica) {
  const li = el("li");
  const t = el("span", "", texto);
  const x = el("button", "x", "×");
  x.type = "button";
  x.title = dica;
  x.onclick = aoRemover;
  li.append(t, x);
  return li;
}

function desenharDicionario(d) {
  const chips = $("dic-palavras");
  chips.innerHTML = "";
  for (const p of d.palavras) {
    const c = el("span", "chip-dic", p);
    const x = el("button", "x", "×");
    x.type = "button";
    x.title = "Esquecer esta palavra (deixa de ser palavra-chave)";
    x.onclick = async () => aposVocabulario(await chamar(null, "remover_palavra", p), `O SIAPP esqueceu “${p}”.`);
    c.appendChild(x);
    chips.appendChild(c);
  }
  const corr = $("dic-correcoes");
  corr.innerHTML = "";
  const pares = Object.entries(d.correcoes);
  $("n-corr").textContent = pares.length;
  for (const [de, para] of pares) {
    corr.appendChild(itemDic(`${de} → ${para}`, async () =>
      aposVocabulario(await chamar(null, "remover_correcao", de), `Correção de “${de}” desfeita.`),
      "Desfazer esta correção"));
  }
  if (!pares.length) corr.appendChild(el("li", "vazio-lista", "Nenhuma ainda."));
  const ign = $("dic-ignorar");
  ign.innerHTML = "";
  $("n-ign").textContent = d.ignorar.length;
  for (const w of d.ignorar) {
    ign.appendChild(itemDic(w, async () =>
      aposVocabulario(await chamar(null, "remover_ignorar", w), `“${w}” volta a ser corrigida pelo SIAPP.`),
      "Voltar a corrigir automaticamente"));
  }
  if (!d.ignorar.length) ign.appendChild(el("li", "vazio-lista", "Nenhuma."));
  const com = $("dic-comunidade");
  com.innerHTML = "";
  const lista = d.correcoes_comunidade || [];
  $("n-com").textContent = lista.length;
  for (const c of lista.slice(0, 400)) {
    com.appendChild(itemDic(`${c.de} → ${c.para}`, async () =>
      aposVocabulario(await chamar(null, "manter_original", c.de),
                      `“${c.de}” fica como o OCR leu neste computador.`),
      "O OCR estava certo: não aplicar esta correção aqui"));
  }
  if (!lista.length) com.appendChild(el("li", "vazio-lista", "Nenhuma. Importe pacotes ou a base na aba Comunidade."));
}

async function adicionarPalavra(ev) {
  ev.preventDefault();
  const palavra = $("nova-palavra").value.trim();
  if (!palavra) return;
  const r = await chamar(null, "adicionar_palavra", palavra);
  if (r.ok) $("nova-palavra").value = "";
  aposVocabulario(r, `O SIAPP agora conhece “${palavra}” (também é palavra-chave da busca).`);
}

// Chamado pelo motor a cada evento da fila de processamento.
window.eventoDocumento = function (ev) {
  const painel = $("ocr");
  if (ev.tipo === "idioma") {
    painel.hidden = false;
    $("ocr-nome").textContent = `Baixando o idioma ${ev.idioma || "português"} do OCR (só na primeira vez)`;
    $("ocr-barra").style.width = ev.total ? (100 * ev.feito / ev.total).toFixed(1) + "%" : "0%";
    $("ocr-num").textContent = tamanho(ev.feito) + (ev.total ? ` de ${tamanho(ev.total)}` : "");
  } else if (ev.tipo === "inicio") {
    painel.hidden = false;
    $("ocr-nome").textContent = `${ev.indice}/${ev.total} · ${ev.nome}`;
    $("ocr-nome").title = ev.doc;
    $("ocr-barra").style.width = "0%";
    $("ocr-num").textContent = "";
  } else if (ev.tipo === "pagina") {
    $("ocr-barra").style.width = (100 * ev.pagina / ev.paginas).toFixed(1) + "%";
    $("ocr-num").textContent = `pág ${ev.pagina} de ${ev.paginas}`;
    const sel = document.getElementById("sit-" + ev.doc);
    if (sel) { sel.className = "selo trab"; sel.textContent = `processando ${ev.pagina}/${ev.paginas}`; }
  } else if (ev.tipo === "fim") {
    const d = docs.find((x) => x.rel === ev.doc);
    if (d) {
      Object.assign(d, { situacao: "processado", n_paginas: ev.n_paginas, embutido: ev.embutido, ocr: ev.ocr });
      const sel = document.getElementById("sit-" + ev.doc);
      if (sel) { sel.className = "selo ok"; sel.textContent = descreverDoc(d); }
    }
    if (docAtual && docAtual.rel === ev.doc) abrirPagina(docAtual.rel, docAtual.pagina, termoAtual);
  } else if (ev.tipo === "erro") {
    const sel = document.getElementById("sit-" + ev.doc);
    if (sel) { sel.className = "selo err"; sel.textContent = "erro"; sel.title = ev.erro; }
    status(ev.erro, "erro");
  } else if (ev.tipo === "ocioso") {
    painel.hidden = true;
    const p = [];
    if (ev.processados) p.push(`${ev.processados} processado(s)`);
    if (ev.cancelados) p.push(`${ev.cancelados} cancelado(s)`);
    if (ev.erros) p.push(`${ev.erros} com erro`);
    status(`Processamento encerrado: ${p.join(" · ") || "nada a fazer"}. Os documentos já entram na busca.`,
           ev.erros ? "erro" : "ok");
    if (!$("vista-docs").hidden) carregarDocumentos();
  }
};
