// SIAPP — avaliação de formação em vários poços de uma vez (aba Perfis, 2.0).
// O cálculo é do motor (motor/avaliacao_lote.py); aqui ficam a escolha das formações e dos poços e a tabela.
"use strict";

const lote = { chaves: new Set(), pedido: 0, lendo: false };

function progressoLote(p) {
  const t = $("lt-andamento");
  if (t) t.textContent = `${p.poco} (${p.feitos + 1} de ${p.total})…`;
}

async function abrirLote() {
  if (!projetoAberto) { status("Abra o projeto primeiro (Início).", "erro"); return; }
  const r = await chamar($("pf-lote"), "lote_opcoes");
  if (!r.ok) return;
  const corpo = el("div", "lt");
  corpo.appendChild(el("p", "ajuda", "A mesma formação em cada poço, com os mesmos métodos e cortes. Cada poço ganha também a sua " +
    "avaliação, que você abre em 3 Perfis."));
  if (r.nao_lidos.length) corpo.appendChild(avisoNaoLidos(r.nao_lidos));
  if (!r.formacoes.length) {
    corpo.appendChild(el("p", "aviso-apagar", r.pocos
      ? "Os poços com perfil lido não têm formação com topo e base no AGP nem intervalo-alvo marcado. Leia os AGPs em Acervo › " +
        "Levantamento ou marque o intervalo no gráfico de cada poço."
      : "Nenhum perfil lido ainda. Abra os perfis em 3 Perfis ou leia todos com o botão acima."));
  } else {
    corpo.append(el("h4", "", "Formações"), escolhaFormacoes(r.formacoes));
    const pocos = el("div", "lt");
    pocos.id = "lt-pocos";
    corpo.appendChild(pocos);
  }
  if (r.sem_intervalo.length) {
    corpo.appendChild(el("p", "ajuda", `Sem formação com topo e base: ${r.sem_intervalo.join(", ")}.`));
  }
  if (r.lotes.length) corpo.appendChild(tabelasAnteriores(r.lotes));
  const calc = botaoDialogo("Calcular", "btn", rodarLote);
  calc.id = "lt-calcular";
  calc.disabled = true;
  abrirDialogo("Avaliar vários poços", corpo, [botaoDialogo("Fechar", "btn secundario", fecharDialogo), calc], "lote");
  const existem = new Set(r.formacoes.map((f) => f.chave));
  lote.chaves = new Set([...lote.chaves].filter((c) => existem.has(c)));
  if (lote.chaves.size) carregarPocosLote();
}

function avisoNaoLidos(lista) {
  const p = el("p", "aviso-apagar");
  p.append(document.createTextNode(`${lista.length} arquivo(s) de perfil ainda não lido(s) ficam de fora. `));
  const b = el("button", "link", "Ler todos agora");
  b.type = "button";
  b.id = "lt-ler";
  b.onclick = () => lerPerfisQueFaltam(lista);
  p.appendChild(b);
  return p;
}

async function lerPerfisQueFaltam(lista) {
  const corpo = el("div");
  const t = el("p", "", "");
  t.setAttribute("role", "status");
  corpo.append(t, el("p", "ajuda", "Arquivos grandes levam alguns segundos cada. O que já foi lido fica guardado."));
  lote.lendo = true;
  abrirDialogo("Lendo os perfis", corpo, [botaoDialogo("Parar", "btn secundario", fecharDialogo)]);
  aoFecharDialogo = () => { lote.lendo = false; };
  let erros = 0;
  for (const [k, a] of lista.entries()) {
    if (!lote.lendo) break;
    t.textContent = `${a.nome} (${k + 1} de ${lista.length})…`;
    const r = await chamar(null, "inventariar_perfil", a.rel);
    if (!r.ok) erros++;
  }
  carregarPerfis();
  if (!lote.lendo) { status("Leitura dos perfis interrompida.", "ok"); return; }
  aoFecharDialogo = null;
  await abrirLote();
  status(erros ? `Perfis lidos; ${erros} não abriu(ram).` : "Perfis lidos.", erros ? "erro" : "ok");
}

function escolhaFormacoes(formacoes) {
  const box = el("div", "lt-forms");
  for (const f of formacoes) {
    const l = el("label", "opcao");
    const c = el("input");
    c.type = "checkbox";
    c.value = f.chave;
    c.checked = lote.chaves.has(f.chave);
    c.onchange = () => {
      if (c.checked) lote.chaves.add(f.chave); else lote.chaves.delete(f.chave);
      carregarPocosLote();
    };
    l.append(c, el("span", "", `${f.nome}${f.origem === "AGP" ? "" : " (marcado por você)"} · ${f.pocos} poço(s)`));
    box.appendChild(l);
  }
  return box;
}

function tabelasAnteriores(lotes) {
  const d = el("details", "av-historico");
  d.appendChild(el("summary", "", "Tabelas anteriores"));
  const ul = el("ul", "dic-lista");
  for (const x of lotes) {
    const li = el("li");
    const b = el("button", "link", `${dataCurta(x.criado_em)} · ${x.pocos} poço(s) · ${x.formacoes.join(", ") || "nada calculado"}`);
    b.type = "button";
    b.onclick = async () => {
      const r = await chamar(b, "lote_abrir", x.id);
      if (r.ok) mostrarLote(r.lote);
    };
    li.appendChild(b);
    ul.appendChild(li);
  }
  d.appendChild(ul);
  return d;
}

async function carregarPocosLote() {
  const box = $("lt-pocos");
  const pedido = ++lote.pedido;
  $("lt-calcular").disabled = true;
  if (!lote.chaves.size) { limpar(box); return; }
  const r = await chamar(null, "lote_pocos", [...lote.chaves]);
  if (!r.ok || pedido !== lote.pedido || !$("lt-pocos")) return;              // já marcou outra formação
  limpar(box);
  const linha = el("div", "lt-linha");
  const rot = el("label", "", "Rw para todos (ohm·m)");
  const rw = el("input");
  rw.type = "text";
  rw.inputMode = "decimal";
  rw.id = "lt-rw";
  rw.placeholder = "0,05 (de partida)";
  rot.appendChild(rw);
  linha.append(rot, el("p", "ajuda", "Um poço com Rw próprio na tabela usa o dele. Onde você já escolheu um, ele vem preenchido."));
  const t = el("table", "lt-tabela");
  t.dataset.tlBusca = "nao";                 // um poço marcado e escondido pela busca seria avaliado sem ninguém ver
  const cab = el("tr");
  for (const [h, c] of [["", "esq"], ["Poço", "esq"], ["Intervalo", "esq"], ["Arquivo de perfil", "esq"], ["Rw", ""]]) cab.appendChild(el("th", c, h));
  t.appendChild(marcarOrigens(cab, "avaliacao"));
  for (const p of r.pocos) t.appendChild(linhaPocoLote(p));
  const rol = el("div", "lt-rolagem");
  rol.appendChild(t);
  box.append(linha, el("h4", "", "Poços"), rol, el("p", "ajuda", resumoParametrosLote()));
  $("lt-calcular").disabled = !r.pocos.some((p) => p.sugerido);
}

function linhaPocoLote(p) {
  const tr = el("tr", p.sugerido ? "" : "lt-sem");
  tr.dataset.poco = p.poco;
  const c = el("input");
  c.type = "checkbox";
  c.className = "lt-usar";
  c.checked = Boolean(p.sugerido);
  c.disabled = !p.sugerido;
  c.setAttribute("aria-label", `Avaliar ${p.poco}`);
  const td0 = el("td", "esq");
  td0.appendChild(c);
  const ints = el("td", "esq", p.intervalos.map((i) => `${numero(i.topo, 0)}–${numero(i.base, 0)} m`).join("; "));
  ints.title = p.intervalos.map((i) => i.nome).join("; ");
  const arq = el("td", "esq"), tdRw = el("td");
  if (p.sugerido) {
    const s = el("select");
    s.className = "lt-arquivo";
    for (const a of p.arquivos) s.appendChild(new Option(`${a.nome} · ${numero(a.topo, 0)}–${numero(a.base, 0)} m`, a.rel, false, a.rel === p.sugerido));
    arq.appendChild(s);
    const rw = el("input");
    rw.type = "text";
    rw.inputMode = "decimal";
    rw.className = "lt-rw";
    rw.placeholder = "o de todos";
    rw.setAttribute("aria-label", `Rw de ${p.poco}`);
    if (p.rw) { rw.value = textoParam(p.rw.rw); rw.title = `Da sua avaliação de ${dataCurta(p.rw.quando)}`; }
    tdRw.appendChild(rw);
  } else {
    arq.textContent = `não dá para avaliar: ${p.motivo}`;
  }
  tr.append(td0, el("td", "esq", p.poco), ints, arq, tdRw);
  return tr;
}

// Métodos e cortes: os do formulário da avaliação (se há um perfil aberto) ou os padrões
function parametrosLote() { return av.info ? lerParametros() : {}; }

function resumoParametrosLote() {
  if (!av.info) return "Métodos e cortes padrão do SIAPP. Para mudar, abra um perfil e ajuste a avaliação antes. GR limpo e da argila: estimados em cada poço.";
  const p = parametrosLote();
  const nome = (id) => $("av-" + id).selectedOptions[0].textContent.trim();
  return `Do formulário da avaliação: Vsh ${nome("vsh_metodo")}; φ ${nome("phi_metodo")}; Sw ${nome("sw_metodo")}; cortes Vsh ≤ ` +
    `${textoParam(p.corte_vsh)}, φ ≥ ${textoParam(p.corte_phi)}, Sw ≤ ${textoParam(p.corte_sw)}. GR limpo, GR da argila e Rsh são ` +
    "estimados em cada poço.";
}

async function rodarLote() {
  const itens = [...document.querySelectorAll("#lt-pocos tr[data-poco]")].filter((tr) => tr.querySelector(".lt-usar").checked)
    .map((tr) => ({ poco: tr.dataset.poco, rel: tr.querySelector(".lt-arquivo").value, rw: tr.querySelector(".lt-rw").value.trim() }));
  if (!itens.length) { status("Marque ao menos um poço.", "erro"); return; }
  const comum = $("lt-rw").value.trim();
  const p = { ...parametrosLote(), rw: comum || null, rw_origem: comum ? "digitado" : "padrao" };
  if (!comum) delete p.rw;
  const chaves = [...lote.chaves];
  const corpo = el("div");
  const t = el("p", "", "Preparando…");
  t.id = "lt-andamento";
  t.setAttribute("role", "status");
  corpo.append(t, el("p", "ajuda", "Se cancelar, os poços já calculados ficam na tabela."));
  abrirDialogo("Avaliando os poços", corpo, [botaoDialogo("Cancelar", "btn secundario", () => {
    t.textContent = "Terminando o poço atual…";
    chamar(null, "lote_cancelar");
  })]);
  const r = await chamar(null, "lote_rodar", chaves, itens, p);
  if (!r.ok) { const erro = r.erro; await abrirLote(); if (erro) status(erro, "erro"); return; }
  mostrarLote(r.lote);
  const n = new Set(r.lote.linhas.map((x) => x.poco)).size;
  status(`${r.lote.cancelado ? "Cancelado: " : ""}${n} poço(s) na tabela` +
    (r.lote.falhas.length ? `, ${r.lote.falhas.length} intervalo(s) ou poço(s) de fora.` : "."), n ? "ok" : "erro");
}

const COLUNAS_LOTE = [["bruto_m", "Bruto (m)", 1], ["reservatorio_m", "Reserv. (m)", 1], ["net_pay_m", "Net pay (m)", 1], ["ntg", "N/G", 2],
                      ["phi_media_pay", "φ pay", 3], ["sw_media_pay", "Sw pay", 2], ["hpv_m", "HPV (m)", 2]];

function mostrarLote(x) {
  const corpo = el("div", "lt");
  if (x.rw_de_partida.length) {
    corpo.appendChild(el("p", "aviso-apagar", `Rw de partida do SIAPP (0,05 ohm·m), não medido, em: ${x.rw_de_partida.join(", ")}. A Sw e o net ` +
      "pay desses poços dependem dele: escolha o Rw e calcule de novo."));
  }
  const t = el("table", "lt-tabela");
  const cab = el("tr");
  cab.append(el("th", "esq", "Formação"), el("th", "esq", "Poço"));
  for (const [, h] of COLUNAS_LOTE) cab.appendChild(el("th", "", h));
  cab.append(el("th", "", "Rw"), el("th", "", ""));
  t.appendChild(cab);
  const celulas = (tr, ln) => {
    for (const [campo, , casas] of COLUNAS_LOTE) tr.appendChild(el("td", campo === "net_pay_m" ? "destaque" : "", numero(ln[campo], casas)));
  };
  for (const m of x.medias) {
    for (const ln of x.linhas.filter((y) => y.formacao === m.formacao)) {
      const tr = el("tr");
      const nome = el("td", "esq", ln.poco);
      nome.title = `${numero(ln.topo, 1)}–${numero(ln.base, 1)} m · ${ln.arquivo}`;
      tr.append(el("td", "esq", ln.nome), nome);
      celulas(tr, ln);
      const rw = el("td", "", numeroRw(ln.rw));
      comOrigem(rw, "av.rw", { padrao: {}, pickett: { origem: "calculado", com_aproximacao: true, vem: "Gráfico de Pickett deste poço." } }[ln.rw_origem] ||
        { origem: "informado", vem: "Digitado por você para este poço." });
      const obs = el("td", "");
      const notas = [...ln.avisos];
      if (ln.com_dados_m < ln.bruto_m - 0.5) notas.push(`Só ${numero(ln.com_dados_m, 1)} m do intervalo têm todas as curvas.`);
      if (ln.pay_com_qc_m) notas.push(`${numero(ln.pay_com_qc_m, 1)} m do net pay com poço arrombado ou DRHO alto.`);
      if (notas.length) { obs.textContent = "⚠"; obs.title = notas.join("\n"); obs.setAttribute("aria-label", notas.join(" ")); }
      tr.append(rw, obs);
      t.appendChild(tr);
    }
    if (m.pocos > 1) {
      const tr = el("tr", "lt-media tl-fixa");
      tr.append(el("td", "esq", m.nome), el("td", "esq", `média de ${m.pocos} poços`));
      celulas(tr, m);
      const memo = { tipo: "lote", argumentos: { id: x.id } };
      for (const td of [...tr.cells].slice(2)) comOrigem(td, "lote.media", { memorial: memo });
      tr.append(el("td"), el("td"));
      t.appendChild(tr);
    }
  }
  if (x.linhas.length) {
    marcarOrigens(t, "avaliacao", { memorial: { tipo: "lote", argumentos: { id: x.id } } });
    const rol = el("div", "lt-rolagem");
    rol.appendChild(t);
    corpo.append(rol, el("p", "ajuda", "Na média: espessuras e HPV, média simples dos poços; N/G pelos metros somados; φ ponderada pelo net pay; " +
      "Sw pelo volume poroso."));
  } else corpo.appendChild(el("p", "aviso-apagar", "Nenhum poço pôde ser calculado."));
  if (x.falhas.length) {
    corpo.appendChild(el("h4", "", "Ficaram de fora"));
    const ul = el("ul", "lista-apagar");
    for (const f of x.falhas) ul.appendChild(el("li", "", `${f.poco}: ${f.motivo}`));
    corpo.appendChild(ul);
  }
  const pe = [botaoDialogo("Voltar", "btn secundario", abrirLote)];
  if (x.linhas.length) {
    pe.push(botaoMemorial("lote", { id: x.id }));
    pe.push(botaoDialogo("Exportar CSV", "btn", async (ev) => {
      const r = await chamar(ev.currentTarget, "lote_exportar", x.id);
      if (r.ok) status(`Tabela exportada: ${r.arquivo}`, "ok");
    }));
  }
  abrirDialogo(`Avaliação de vários poços · ${dataCurta(x.criado_em)}`, corpo, pe, "lote");
}
