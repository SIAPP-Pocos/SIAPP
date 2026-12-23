// SIAPP — dados transcritos ("fatos"): cada valor com a fonte (documento, página, caixa).
"use strict";

const TIPOS_FATO = {
  topo_formacao: "Topo de formação",
  intervalo_alvo: "Intervalo-alvo",
  profundidade_final: "Profundidade final",
  revestimento: "Revestimento (sapata)",
  teste_formacao: "Teste de formação",
  canhoneio: "Canhoneio",
  mesa_rotativa: "Elevação da mesa rotativa",
  contato_fluido: "Contato de fluido",
  propriedade_fluido: "Propriedade de fluido (API, densidade do gás…)",
  observacao: "Anotação",
  trecho: "Trecho do texto (citação)",
};

const ORIGEM_FATO = { local: "seu", pacote: "pacote", base: "comunidade" };

// 1.6.0: o formulário mostra só os campos do tipo escolhido e diz onde o dado aparece.
// nome: [rótulo, exemplo]; topo: rótulo da profundidade; base/valor/trecho: mostra o campo.
const PERFIS_TRILHA = "Aparece como marca na trilha de profundidade em 3. Perfis.";
const CAMPOS_FATO = {
  observacao: { opcao: "Anotação: só guardar o valor", nome: ["O que é", "ex.: pressão estática, peso da lama, nível de óleo"],
                topo: "Profundidade (m), se tiver", base: true, valor: true,
                uso: "Só fica guardado no poço, para achar e conferir depois. Nenhuma ferramenta usa sozinha." },
  topo_formacao: { nome: ["Formação", "ex.: Formação Açu, Membro Mossoró"], topo: "Topo (m)",
                   uso: "Usado em 5. Correlação (seção estratigráfica), nas trilhas de 3. Perfis e na comparação de topos do poço." },
  intervalo_alvo: { nome: ["Nome do intervalo", "ex.: Reservatório A"], topo: "Topo (m)", base: true, detalhes: true,
                    uso: "Usado em 3. Perfis (avaliação por intervalo) e nas zonas produtoras do 6. Modelo 3D." },
  propriedade_fluido: { nome: ["Propriedade", "ex.: Grau API do óleo"], topo: "Profundidade (m), se tiver", base: true, valor: true,
                        lista: true, uso: "Usado na Viabilidade (fluidos do campo)." },
  revestimento: { nome: ["Descrição", "ex.: sapata 9 5/8 pol"], topo: "Profundidade da sapata (m)", uso: PERFIS_TRILHA },
  teste_formacao: { nome: ["Descrição", "ex.: TF nº 1, recuperou óleo"], topo: "Topo (m)", base: true, valor: true, uso: PERFIS_TRILHA },
  canhoneio: { topo: "Topo (m)", base: true, uso: PERFIS_TRILHA },
  contato_fluido: { nome: ["Contato", "ex.: contato óleo-água"], topo: "Profundidade (m)", uso: PERFIS_TRILHA },
  profundidade_final: { topo: "Profundidade final (m)", uso: PERFIS_TRILHA },
  mesa_rotativa: { valor: true, uso: "Só fica guardado no poço. Nenhuma ferramenta usa ainda." },
  trecho: { nome: ["Assunto", "ex.: perda de circulação na fase de 12 1/4 pol"], trecho: true,
            uso: "Fica guardado no poço como citação, com a página." },
};
const GRUPOS_FATO = [
  [null, ["observacao"]],
  ["Usados nas ferramentas do SIAPP", ["topo_formacao", "intervalo_alvo", "propriedade_fluido", "revestimento",
                                       "teste_formacao", "canhoneio", "contato_fluido", "profundidade_final"]],
  ["Só guardar", ["mesa_rotativa", "trecho"]],
];

// 2.0: o que o documento diz do intervalo-alvo, numa linha para ler
function textoDetalhes(d) {
  if (!d) return "";
  const n = (x) => String(x).replace(".", ",");
  return [d.grupo && `Grupo: ${d.grupo}`, d.formacao && `Formação: ${d.formacao}`,
          d.espessura_m != null && `Espessura: ${n(d.espessura_m)} m`,
          d.porosidade_pct != null && `Porosidade efetiva: ${n(d.porosidade_pct)}%`,
          d.swm_pct != null && `Swm: ${n(d.swm_pct)}%`,
          d.fluido && `Fluido: ${d.fluido}`].filter(Boolean).join(" · ");
}

function profFato(f) {
  const t = f.prof_topo, b = f.prof_base;
  if (t === null && b === null) return "";
  if (t !== null && b !== null && b !== t) return `${numero(t, 2)}–${numero(b, 2)} m`;
  return `${numero(t !== null ? t : b, 2)} m`;
}

// Tabela de fatos; `aoRemover(f)` opcional mostra um × nos fatos locais.
function tabelaFatos(fatos, aoRemover) {
  const t = el("table", "tabela fatos");
  const cab = el("tr");
  for (const h of ["Tipo", "Nome / valor", "Profundidade", "Fonte", ""]) cab.appendChild(el("th", "", h));
  t.appendChild(cab);
  marcarOrigens(t, "fatos");
  for (const f of fatos) {
    const tr = el("tr");
    const valor = [f.nome, f.valor && `${f.valor}${f.unidade ? " " + f.unidade : ""}`].filter(Boolean).join(" · ");
    const fonte = f.pagina ? `pág. ${f.pagina}` : (f.fonte_rel || f.fonte_caminho ? "documento" : "—");
    const tdFonte = el("td");
    const quem = [f.autor && `por ${f.autor}`, ORIGEM_FATO[f.origem]].filter(Boolean);
    // 1.3: com o documento neste projeto (o seu, ou o mesmo que outra pessoa transcreveu: pelo SHA-256 ou
    // pelo caminho no REATE), a fonte vira link para a página
    if (f.doc_local) {
      const b = el("button", "link-botao", fonte);
      b.type = "button";
      b.title = [`Abrir ${f.doc_local.split("/").pop()}${f.pagina ? ", página " + f.pagina : ""}`, ...quem].join("\n");
      b.onclick = () => irPara("docs", "abrirPagina", f.doc_local, f.pagina || 1, "");
      tdFonte.appendChild(b);
    } else {
      tdFonte.textContent = fonte;
      const falta = f.origem !== "local" && f.fonte_caminho && f.doc_local === null
        ? `Documento ainda não baixado: ${f.fonte_caminho} (Acervo › Catálogo do REATE)` : f.fonte_rel || f.fonte_caminho;
      tdFonte.title = [falta, ...quem].filter(Boolean).join("\n");
    }
    const tdAcao = el("td");
    if (aoRemover && f.origem === "local") {
      const x = el("button", "x", "×");
      x.title = "Apagar este dado";
      x.onclick = () => aoRemover(f);
      tdAcao.appendChild(x);
    } else if (f.origem !== "local") {
      tdAcao.appendChild(el("span", "selo", ORIGEM_FATO[f.origem]));
    }
    const texto = valor || f.observacao || "—";
    const tdValor = el("td", f.tipo === "trecho" ? "trecho" : "",
                       f.tipo === "trecho" ? [f.nome, f.observacao].filter(Boolean).join(" — ") : texto);
    if (f.tipo === "trecho" && f.observacao && f.observacao.length > 240) {
      tdValor.textContent = (f.nome ? f.nome + " — " : "") + f.observacao.slice(0, 240) + "…";
      tdValor.title = f.observacao;
    }
    const detalhes = textoDetalhes(f.detalhes);
    if (detalhes) tdValor.appendChild(el("div", "fato-detalhes", detalhes));
    tr.append(el("td", "", TIPOS_FATO[f.tipo] || f.tipo), tdValor,
              el("td", "mono", profFato(f)), tdFonte, tdAcao);
    t.appendChild(tr);
  }
  return t;
}

// ======================================================= transcrição assistida
// Na página de um documento: desenhar uma caixa na imagem, conferir a sugestão do
// OCR e salvar o dado com a fonte (documento, página, caixa).
const RE_NOME_POCO = /^\d{1,2}-?[A-Z]{1,7}-?\d{1,5}[A-Z]{0,3}-?[A-Z]{2,3}$/i;
const tr = { rel: null, pagina: null, palavras: [], caixa: null, fatos: [], arraste: null };

function iniciarTranscricao(r) {
  const outroDoc = tr.rel !== r.rel;
  Object.assign(tr, { rel: r.rel, pagina: r.pagina, palavras: r.palavras || [], fatos: r.fatos || [] });
  if (outroDoc || !$("tr-poco").value) $("tr-poco").value = r.poco_id || r.poco || "";
  limparCaixa();
  desenharFatosPagina();
}

function desenharFatosPagina() {
  $("tr-n").textContent = tr.fatos.length;
  const lista = limpar($("tr-lista"));
  if (!tr.fatos.length) lista.appendChild(el("p", "ajuda", "Nenhum ainda."));
  else {
    lista.appendChild(tabelaFatos(tr.fatos, async (f) => {
      const r = await chamar(null, "remover_fato", f.id);
      if (r.ok) { tr.fatos = tr.fatos.filter((x) => x.id !== f.id); desenharFatosPagina(); }
    }));
  }
  const caixas = limpar($("pg-caixas"));
  for (const f of tr.fatos) {
    if (!f.caixa) continue;
    const d = el("div", "pg-caixa salva" + (f.caixa[0] > 0.55 ? " direita" : ""));
    posicionar(d, f.caixa);
    d.appendChild(el("span", "", [TIPOS_FATO[f.tipo], f.nome, profFato(f)].filter(Boolean).join(" · ")));
    caixas.appendChild(d);
  }
  if (tr.caixa) caixas.appendChild(caixaAtual());
}

function posicionar(div, [x0, y0, x1, y1]) {
  div.style.left = 100 * x0 + "%";
  div.style.top = 100 * y0 + "%";
  div.style.width = 100 * (x1 - x0) + "%";
  div.style.height = 100 * (y1 - y0) + "%";
}

function caixaAtual() {
  const d = el("div", "pg-caixa nova");
  d.id = "tr-caixa";
  posicionar(d, tr.caixa);
  return d;
}

function limparCaixa() {
  tr.caixa = null;
  $("tr-caixa-info").textContent = "Desenhe uma caixa em volta do valor, na imagem ao lado.";
  const atual = $("tr-caixa");
  if (atual) atual.remove();
}

function pontoNormalizado(ev) {
  const r = $("pg-img").getBoundingClientRect();
  return [Math.min(1, Math.max(0, (ev.clientX - r.left) / r.width)),
          Math.min(1, Math.max(0, (ev.clientY - r.top) / r.height))];
}

// Tipo "trecho": o texto da caixa vem remontado em linhas pelo motor, com as correções
async function sugerirTrecho(caixa) {
  if (!docAtual || !docAtual.processado) {
    $("tr-caixa-info").textContent = "Documento ainda sem texto: digite o trecho olhando a imagem.";
    return;
  }
  const r = await chamar(null, "texto_caixa", tr.rel, tr.pagina, caixa);
  if (!r.ok) return;
  $("tr-caixa-info").textContent = r.texto ? "Trecho lido na caixa: confira com a imagem." : "O OCR não leu nada na caixa.";
  if (r.texto && !$("tr-trecho").value.trim()) {
    $("tr-trecho").value = r.texto;
    $("tr-trecho").classList.add("sugestao");
  }
}

function ajustarCamposTranscricao() {
  const c = CAMPOS_FATO[$("tr-tipo").value] || CAMPOS_FATO.observacao;
  const mostrar = (id, sim) => { $(id).closest("label").hidden = !sim; };
  mostrar("tr-nome", Boolean(c.nome));
  if (c.nome) { $("tr-nome-txt").textContent = c.nome[0]; $("tr-nome").placeholder = c.nome[1]; }
  if (c.lista) $("tr-nome").setAttribute("list", "tr-nomes-fluido"); else $("tr-nome").removeAttribute("list");
  mostrar("tr-topo", Boolean(c.topo));
  if (c.topo) $("tr-topo-txt").textContent = c.topo;
  mostrar("tr-base", Boolean(c.base));
  $("tr-detalhes").hidden = !c.detalhes;
  mostrar("tr-valor", Boolean(c.valor));
  mostrar("tr-unidade", Boolean(c.valor));
  mostrar("tr-trecho", Boolean(c.trecho));
  $("tr-uso").textContent = c.uso;
}

// Dados do poço só aceitam caixa desenhada com a aba aberta.
function transcrevendo() { return !$("tr-box").hidden; }

function camposDetalhe() { return [...document.querySelectorAll("#tr-detalhes input")]; }
function campoDetalheAtivo() {
  return $("tr-detalhes").hidden ? null : camposDetalhe().find((i) => i === document.activeElement) || null;
}

function sugerirDoOCR(caixa) {
  if ($("tr-tipo").value === "trecho") { sugerirTrecho(caixa); return; }
  const [x0, y0, x1, y1] = caixa;
  const dentro = tr.palavras.filter(([a, b, c, d]) => {
    const cx = (a + c) / 2, cy = (b + d) / 2;
    return cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1;
  }).sort((p, q) => (Math.abs(p[1] - q[1]) > 0.008 ? p[1] - q[1] : p[0] - q[0]));
  const texto = dentro.map((p) => p[4]).join(" ").trim();
  $("tr-caixa-info").textContent = texto ? `O OCR leu na caixa: “${texto}”`
    : docAtual && !docAtual.processado ? "Documento ainda sem texto: digite o valor olhando a imagem."
    : "O OCR não leu nada na caixa.";
  if (!texto) return;
  // nome de poço (7-GMR-13-RN) não é profundidade; números com decimal ou 2+ dígitos primeiro
  const util = dentro.map((p) => p[4]).filter((w) => !RE_NOME_POCO.test(w)).join(" ");
  const todos = util.match(/\d+(?:[.,]\d+)?/g) || [];
  const numeros = [...todos.filter((n) => /[.,]|\d{2,}/.test(n)), ...todos.filter((n) => !/[.,]|\d{2,}/.test(n))];
  const letras = util.replace(/[\d.,:;/()-]+/g, " ").replace(/\s+/g, " ").trim();
  // campo do intervalo com o cursor: a caixa é para ele, e troca o que havia
  const alvo = campoDetalheAtivo();
  if (alvo) {
    const v = alvo.inputMode === "decimal" ? numeros[0] : util.replace(/^[\s:.\-–]+|[\s:.\-–]+$/g, "");
    if (v) { alvo.value = v; alvo.classList.add("sugestao"); }
    return;
  }
  const sugerir = (id, valor) => {
    if (!valor || $(id).value) return;
    $(id).value = valor;
    $(id).classList.add("sugestao");
  };
  const c = CAMPOS_FATO[$("tr-tipo").value] || CAMPOS_FATO.observacao;
  // anotação, propriedade, mesa rotativa: o número é o valor; os outros tipos guardam profundidades
  if (c.valor && !c.base || $("tr-tipo").value === "observacao" || $("tr-tipo").value === "propriedade_fluido") {
    sugerir("tr-valor", numeros[0]);
  } else {
    if (c.topo) sugerir("tr-topo", numeros[0]);
    if (c.base && numeros.length > 1) sugerir("tr-base", numeros[1]);
  }
  if (c.nome && letras.length >= 3) sugerir("tr-nome", letras);
}

function ligarTranscricao() {
  const sel = $("tr-tipo");
  for (const [grupo, tipos] of GRUPOS_FATO) {
    const destino = grupo ? sel.appendChild(Object.assign(document.createElement("optgroup"), { label: grupo })) : sel;
    for (const k of tipos) destino.appendChild(new Option(CAMPOS_FATO[k].opcao || TIPOS_FATO[k], k));
  }
  for (const inp of document.querySelectorAll("#tr-form input, #tr-form textarea")) inp.addEventListener("input", () => inp.classList.remove("sugestao"));
  sel.addEventListener("change", ajustarCamposTranscricao);
  ajustarCamposTranscricao();

  const quadro = $("pg-quadro");
  quadro.onmousedown = (ev) => {
    if (!transcrevendo() || ev.button !== 0) return;
    ev.preventDefault();
    tr.arraste = pontoNormalizado(ev);
    tr.caixaAntes = tr.caixa;
  };
  quadro.onmousemove = (ev) => {
    if (!tr.arraste) return;
    const [a, b] = tr.arraste, [c, d] = pontoNormalizado(ev);
    tr.caixa = [Math.min(a, c), Math.min(b, d), Math.max(a, c), Math.max(b, d)];
    const atual = $("tr-caixa");
    if (atual) posicionar(atual, tr.caixa); else $("pg-caixas").appendChild(caixaAtual());
  };
  const terminar = () => {
    if (!tr.arraste) return;
    tr.arraste = null;
    if (!tr.caixa || (tr.caixa[2] - tr.caixa[0]) * (tr.caixa[3] - tr.caixa[1]) < 0.00005) { limparCaixa(); return; }
    tr.caixa = tr.caixa.map((x) => Math.round(x * 10000) / 10000);
    sugerirDoOCR(tr.caixa);
    // vários valores do mesmo intervalo: a fonte guardada é a área que cobre todas as caixas
    if (campoDetalheAtivo() && tr.caixaAntes) {
      const a = tr.caixaAntes, b = tr.caixa;
      tr.caixa = [Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[2], b[2]), Math.max(a[3], b[3])];
      posicionar($("tr-caixa"), tr.caixa);
    }
  };
  quadro.onmouseup = terminar;
  quadro.onmouseleave = terminar;

  $("tr-limpar").onclick = () => {
    for (const id of ["tr-nome", "tr-topo", "tr-base", "tr-valor", "tr-unidade", "tr-obs", "tr-trecho",
                      ...camposDetalhe().map((i) => i.id)]) {
      $(id).value = "";
      $(id).classList.remove("sugestao");
    }
    limparCaixa();
  };
  $("tr-form").onsubmit = async (ev) => {
    ev.preventDefault();
    if (!tr.rel) return;
    // campo escondido para o tipo escolhido não vai (sobra de outro tipo)
    const val = (id) => ($(id).closest("label").hidden ? "" : $(id).value);
    const num = (id) => val(id).trim().replace(/\.(?=\d{3}(\D|$))/g, "");
    const dados = { tipo: $("tr-tipo").value, poco: $("tr-poco").value, nome: val("tr-nome"),
                    prof_topo: num("tr-topo"), prof_base: num("tr-base"), valor: val("tr-valor"),
                    unidade: val("tr-unidade"), observacao: $("tr-obs").value, caixa: tr.caixa };
    if (!$("tr-detalhes").hidden) {
      dados.detalhes = Object.fromEntries(camposDetalhe().map((i) => [i.dataset.campo, i.value]));
    }
    if (dados.tipo === "trecho") {
      dados.observacao = $("tr-trecho").value;
      dados.valor = dados.unidade = "";
      if ($("tr-obs").value.trim()) dados.nome = [dados.nome, $("tr-obs").value].filter((x) => x.trim()).join(" — ");
    }
    const r = await chamar(null, "salvar_fato_pagina", tr.rel, tr.pagina, dados);
    if (!r.ok) return;
    tr.fatos = r.fatos;
    $("tr-limpar").click();
    desenharFatosPagina();
    status(`${TIPOS_FATO[r.fato.tipo]} guardado no poço ${r.fato.poco_id} (pág. ${r.fato.pagina}).`, "ok");
  };
}
