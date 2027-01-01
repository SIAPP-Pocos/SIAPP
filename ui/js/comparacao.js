// SIAPP — Viabilidade › Comparar campos: todos os campos do país diante de um destino, em tabela e no mapa. O cálculo é o
// mesmo da tela de um campo (motor/comparacao.py). Filtrar, ordenar e trocar o jeito de medir não calcula de novo.
"use strict";

// ordem: [coluna, 1 ou -1]; campos: a camada da ANP, para o contorno
const cp = { resultado: null, metodo: "simples", ordem: ["indicador", 1], camada: null, marcas: new Map(), producao: null };
const COLUNAS_CP = {
  campo: ["Campo", (x) => x.campo],
  distancia: ["Distância", (x) => x.distancia_km],
  custo: ["Duto (R$ mi)", (x) => (x.toca ? null : x.custo_r)],
  capacidade: ["Capacidade", (x) => dadosCp(x).capacidade],
  indicador: ["Custo ÷ capacidade", (x) => dadosCp(x).indicador],
};
const CORES_CP = ["#1a7f37", "#7cb342", "#c9b800", "#e67e22", "#c0392b"];
const dadosCp = (x) => x.metodos[cp.metodo] || {};

function ligarComparacao() {
  ligar("cp-comparar", "onclick", compararCampos);
  ligar("cp-baixar", "onclick", baixarProducaoCampos);
  ligar("cp-cancelar", "onclick", () => chamar(null, "producao_cancelar"));
  ligar("cp-csv", "onclick", exportarCamposComparados);
  for (const id of ["cp-bacia", "cp-ambiente"]) ligar(id, "onchange", () => desenharComparacao(true));
  ligar("cp-busca", "oninput", () => desenharComparacao(true));
  for (const tipo of ["input", "change"]) $("cp-form").addEventListener(tipo, () => { $("cp-desatualizado").hidden = !cp.resultado; });
}

// Fluido, destino e diâmetro começam com o que está em "Um campo"; depois cada tela tem os seus.
async function carregarComparacao() {
  if (!projetoAberto || !(await carregarOpcoesViabilidade()) || !(await carregarOrigens())) return;
  if (!vbEco.preenchido) await preencherCampoVb();
  const r = await chamar(null, "comparacao_situacao");
  if (!r.ok) return;
  if (!$("cp-fluido").options.length) {
    for (const f of vbEco.opcoes.fluidos) $("cp-fluido").appendChild(new Option(f.rotulo, f.id));
    $("cp-fluido").value = $("vb-fluido").value;
    $("cp-diametro").value = $("vb-diametro").value;
  }
  const sel = $("cp-alvo"), atual = sel.value;
  limpar(sel);
  for (const a of r.alvos) {
    const o = new Option(a.baixada ? a.rotulo : `${a.rotulo} (camada não baixada)`, a.id);
    o.disabled = !a.baixada;
    sel.appendChild(o);
  }
  const tem = (id) => r.alvos.some((a) => a.id === id && a.baixada);
  sel.value = [atual, $("vb-alvo").value, "epe_gasodutos_transporte"].find(tem) || (r.alvos.find((a) => a.baixada) || {}).id || "";
  $("cp-comparar").disabled = !r.tem_campos || !sel.value;
  if ($("cp-comparar").disabled) {
    limpar($("cp-resultado")).appendChild(el("p", "vb-nota", `Falta a camada ${r.tem_campos ? "da infraestrutura" : "Campos de produção"}. ` +
      "Baixe em Acervo › Camadas geográficas."));
  } else if (!cp.resultado) {
    limpar($("cp-resultado")).appendChild(el("p", "ajuda", "Escolha o fluido e o destino ao lado e clique em Comparar os campos."));
  }
  mostrarProducaoCampos(r.producao);
  const n = $("vb-ajustes-n").textContent;
  $("cp-ajustes").textContent = `Custo de referência, traçado, poços, constantes e equações são os de Um campo › Ajustes avançados${n ? " " + n : ""}. ` +
    "Pressão, profundidade, Bo, Bg, Rs e grau API não passam de um campo para outro: valem os que você já usou em cada um e, sem eles, os lidos nos documentos dos poços.";
}

function mostrarProducaoCampos(p) {
  cp.producao = p;
  const mes = (x) => `${x.slice(5, 7)}/${x.slice(0, 4)}`;
  $("cp-producao-texto").textContent = p.campos
    ? `${numero(p.campos, 0)} campos, de ${mes(p.de)} a ${mes(p.ate)}. Baixada em ${new Date(p.baixado_em).toLocaleDateString("pt-BR")}.` +
      (p.faltaram.length ? ` Faltaram ${p.faltaram.length} arquivo(s): baixe de novo para completar.` : "")
    : "Ainda não baixada. Sem ela, só têm indicador os campos com produção baixada neste projeto; os outros mostram a " +
      "distância e o custo do duto. Vem dos arquivos por poço da ANP, desde 1941, e serve a todos os seus projetos.";
  $("cp-baixar").textContent = p.campos ? "Atualizar" : "Baixar a produção de todos os campos";
}

async function baixarProducaoCampos() {
  $("cp-cancelar").hidden = false;
  status("Baixando a produção de todos os campos…", "trab");
  const r = await chamar($("cp-baixar"), "comparacao_baixar_producao");
  $("cp-cancelar").hidden = true;
  if (!r.ok) return;
  mostrarProducaoCampos(r.producao);
  $("cp-desatualizado").hidden = !cp.resultado;
  status(`Produção de ${numero(r.producao.campos, 0)} campos pronta.` +
    (r.feito.faltaram.length ? ` Não vieram ${r.feito.faltaram.length} arquivo(s): tente de novo mais tarde.` : ""), "ok");
}

async function compararCampos() {
  const p = { ...lerParametrosVb(), fluido: $("cp-fluido").value, diametro_pol: $("cp-diametro").value.trim(),
    api_para_todos: numeroBr($("cp-api").value) };
  status("Medindo todos os campos…", "trab");
  const r = await chamar($("cp-comparar"), "comparacao_campos", $("cp-alvo").value, p);
  if (!r.ok) return;
  cp.resultado = r.resultado;
  $("cp-desatualizado").hidden = true;
  limpar($("cp-resultado"));
  $("cp-saida").hidden = false;
  const sel = $("cp-bacia"), atual = sel.value;
  limpar(sel).appendChild(new Option("todas", ""));
  for (const b of [...new Set(r.resultado.linhas.map((x) => x.bacia).filter(Boolean))].sort((a, b) => a.localeCompare(b, "pt"))) {
    sel.appendChild(new Option(b, b));
  }
  sel.value = [...sel.options].some((o) => o.value === atual) ? atual : "";
  $("cp-arquivo").textContent = `A comparação ficou gravada na pasta do projeto: ${r.resultado.arquivo}.`;
  desenharComparacao(true);
  await desenharAlvoNoMapa({ id: r.resultado.alvo });
  status(`${r.resultado.linhas.length} campos comparados até ${r.resultado.rotulo_alvo}.`, "ok");
}

// ---------------------------------------------------------------- filtro e ordem
const semAcentoCp = (t) => String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

function filtradosCp() {
  const bacia = $("cp-bacia").value, amb = $("cp-ambiente").value, busca = semAcentoCp($("cp-busca").value.trim());
  return cp.resultado.linhas.filter((x) => (!bacia || x.bacia === bacia) && (!amb || (x.ambiente || "").includes(amb)) &&
    (!busca || semAcentoCp(`${x.campo} ${x.operador}`).includes(busca)));
}

// Sem valor na coluna, o campo vai para o fim, na ordem crescente ou na decrescente.
function ordenadosCp(lista) {
  const [col, sentido] = cp.ordem, v = COLUNAS_CP[col][1];
  return [...lista].sort((a, b) => {
    const x = v(a), y = v(b);
    if (x == null || y == null) return (x == null) - (y == null) || (a.distancia_km ?? Infinity) - (b.distancia_km ?? Infinity);
    return (typeof x === "string" ? x.localeCompare(y, "pt") : x - y) * sentido;
  });
}

// Cor pela posição entre os campos do filtro que têm indicador: cada cor é um quinto deles.
function posicoesCp(lista) {
  const com = lista.filter((x) => dadosCp(x).indicador != null).sort((a, b) => dadosCp(a).indicador - dadosCp(b).indicador);
  return new Map(com.map((x, i) => [x.indice, { pos: i + 1, cor: CORES_CP[Math.floor((i * 5) / com.length)] }]));
}

// ---------------------------------------------------------------- tabela
function desenharComparacao(enquadrar) {
  const res = cp.resultado;
  if (!res) return;
  const lista = filtradosCp(), pos = posicoesCp(lista);
  const bacia = $("cp-bacia").value, fluido = vbEco.opcoes.fluidos.find((f) => f.id === res.parametros.fluido).rotulo;
  $("cp-titulo").textContent = `${numero(lista.length, 0)} ${lista.length === 1 ? "campo" : "campos"}${bacia ? ` em ${bacia}` : ""}`;
  const grupo = limpar($("cp-metodos"));
  for (const [k, rot] of Object.entries(METODOS_VB)) {
    const b = el("button", "btn secundario pequeno" + (k === cp.metodo ? " ativa" : ""), rot);
    b.type = "button";
    b.dataset.cpMetodo = k;
    b.setAttribute("aria-pressed", String(k === cp.metodo));
    b.onclick = () => { cp.metodo = k; desenharComparacao(false); };
    grupo.appendChild(b);
  }
  resumoComparacao(lista, pos, fluido);
  tabelaComparacao(ordenadosCp(lista), pos);
  origemComparacao();
  mapaComparacao(lista, pos, enquadrar);
}

function resumoComparacao(lista, pos, fluido) {
  const res = cp.resultado, n = (f) => lista.filter(f).length;
  const completo = cp.metodo === "completo";
  const cruzados = completo ? 0 : n((x) => x.toca), sem = n((x) => x.sem_producao && (completo || !x.toca)), resto = lista.length - pos.size - cruzados - sem;
  const mar = (res.por_ambiente || {}).mar, porKm = (c) => `R$ ${numero(c.r_por_km / 1e6, 2)} mi por km`;
  $("cp-resumo").textContent = `${fluido} até ${res.rotulo_alvo}, duto de ${numero(res.custo.diametro_pol, 1)} pol (${porKm(res.custo)}${mar ? ` em terra e ${porKm(mar.custo)} no mar` : ""}). ` +
    `${pos.size} de ${lista.length} campos com indicador.`;
  const partes = [];
  if (cruzados) partes.push(`${cruzados} já cruzado(s) pela infraestrutura: não há duto novo a pagar.`);
  if (sem) partes.push(`${sem} sem produção ${cp.producao && cp.producao.campos ? "registrada na ANP com este nome" : "baixada"}.`);
  if (resto > 0) partes.push(`${resto} sem dados para este jeito de medir${cp.metodo === "simples" ? "" : " (um grau API suposto, ao lado, costuma resolver)"}.`);
  const fora = textoForaDaConta(res.fora_da_conta || {}, res.rotulo_alvo);
  if (fora) partes.push(fora.replace("abra Ajustes", "abra Um campo › Ajustes"));
  const ul = limpar($("cp-sem").querySelector("ul"));
  for (const x of partes) ul.appendChild(el("li", "", x));
  $("cp-sem").hidden = !partes.length;
  $("cp-sem").querySelector("summary").textContent = "Quem ficou sem indicador e o que não entrou na conta";
}

function tabelaComparacao(lista, pos) {
  const un = cp.resultado.unidades_indicador[cp.metodo] || "";
  const t = el("table", "cp-tab"), cab = el("tr"), cabeca = el("thead"), corpo = el("tbody");
  cab.appendChild(el("th", "cp-pos", "nº"));
  for (const [id, [rotulo]] of Object.entries(COLUNAS_CP)) {
    const rot = id === "indicador" && cp.metodo === "completo" ? "Custo completo" : rotulo;
    const th = el("th"), ativa = cp.ordem[0] === id;
    th.scope = "col";
    th.setAttribute("aria-sort", !ativa ? "none" : cp.ordem[1] > 0 ? "ascending" : "descending");
    const b = el("button", "tl-ordem", rot);
    b.type = "button";
    b.dataset.cpOrdem = id;
    b.onclick = () => { cp.ordem = [id, ativa ? -cp.ordem[1] : 1]; desenharComparacao(false); };
    th.appendChild(b);
    if (id === "capacidade") th.appendChild(el("span", "vb-sub", { simples: "m³ oe", poroso: "m³ res", molecula: "t", completo: "t" }[cp.metodo]));
    if (id === "indicador" && un) th.appendChild(el("span", "vb-sub", un));
    cab.appendChild(th);
  }
  cab.appendChild(el("th", "", "Atenção"));
  cabeca.appendChild(cab);
  for (const x of lista) {
    const m = dadosCp(x), p = pos.get(x.indice), tr = el("tr");
    const nPos = el("td", "cp-pos", p ? String(p.pos) : "");
    if (p) nPos.style.borderLeftColor = p.cor;
    const th = el("th"), b = el("button", "vb-ir", x.campo);
    th.scope = "row";
    b.type = "button";
    b.title = "Abrir em Um campo, com a conta completa";
    b.onclick = () => abrirCampoComparado(x);
    th.append(b, el("span", "vb-sub", [x.bacia, x.operador].filter(Boolean).join(" · ")));
    const km = el("td", "vb-km", x.toca ? "já cruza" : x.distancia_km == null ? "—" : `${numero(x.distancia_km, x.distancia_km < 10 ? 2 : 1)} km`);
    km.title = Object.values(x.feicao).slice(0, 2).join(" · ");
    const ind = el("td", "vb-km", reais(m.indicador));
    if (m.faixa) ind.appendChild(el("span", "vb-sub", `${reais(m.faixa[0])} a ${reais(m.faixa[1])}`));
    else if ((!x.toca || cp.metodo === "completo") && m.falta) ind.appendChild(el("span", "vb-sub", "falta " + m.falta.map((f) => f.replace(/ \(.*/, "")).join(", ")));
    const suposto = x.api_suposto && cp.metodo !== "simples" && m.capacidade != null;
    const at = el("td", "cp-atencao", [...x.atencao.filter((a) => cp.metodo !== "simples" || !a.startsWith("muita água")), ...(suposto ? ["API suposto"] : [])].join(", "));
    at.title = x.avisos.join("\n\n");
    tr.append(nPos, th, km, el("td", "", x.toca || x.custo_r == null ? "—" : numero(x.custo_r / 1e6, x.custo_r < 1e7 ? 2 : 0)),
      el("td", "", capacidadeCp(m.capacidade)), ind, at);
    tr.onmouseenter = () => destacarCp(x.indice, true);
    tr.onmouseleave = () => destacarCp(x.indice, false);
    corpo.appendChild(tr);
  }
  t.append(cabeca, corpo);
  limpar($("cp-tabela")).appendChild(lista.length ? t : el("p", "ajuda", "Nenhum campo neste filtro."));
}

function capacidadeCp(v) {
  if (v == null) return "—";
  if (v >= 1e6) return `${numero(v / 1e6, v < 1e7 ? 2 : 1)} mi`;
  return v >= 1e3 ? `${numero(v / 1e3, v < 1e4 ? 1 : 0)} mil` : numero(v, 0);
}

// ---------------------------------------------------------------- de onde vem cada coluna
const refCp = (c) => `${c.referencia}${c.data_base ? ", " + c.data_base : ""}`;

function origemComparacao() {
  const res = cp.resultado, f = res.formulas, ent = (s) => res.memoria.entradas.find((e) => e.simbolo === s) || {};
  const ex = res.linhas.map(dadosCp).find((m) => m.indicador != null) || {}, usado = "No custo do duto e na ordem da tabela.";
  const itens = [
    { titulo: cp.metodo === "completo" ? "Custo completo" : "Custo ÷ capacidade", valor: "menor é melhor", origem: "calculado", com_aproximacao: ex.indicador_aprox ?? true,
      vem: "As duas colunas ao lado.", como: (cp.metodo === "completo" ? "Duto, poços, compressão, operação e energia, por tonelada. "
        : "O investimento no duto dividido por quanto o campo comporta. ") + "Embaixo do número, o baixo e o alto: em 8 de cada 10 combinações o resultado " +
        `fica entre eles. O que muda: ${res.faixa_premissas.join("; ")}.`, usado: "Na ordem e nas cores do mapa." },
    { titulo: "Distância", valor: "linha reta", origem: "calculado", vem: `Limite dos campos: ${res.fonte_areas}. ${res.rotulo_alvo}: ${res.fonte_alvo}.`,
      como: "Entre os dois pontos mais próximos. O caminho real do duto não é conhecido.", usado },
    { titulo: "Custo do duto", valor: `R$ ${numero(res.custo.r_por_km / 1e6, 2)} mi por km`, origem: "calculado", com_aproximacao: true,
      vem: `Referência de custo: ${refCp(res.custo)}. ` + ((res.por_ambiente || {}).mar && res.por_ambiente.terra
        ? `Nos campos só no mar: ${refCp(res.por_ambiente.mar.custo)}.` : "É igual para todos os campos."),
      como: "Custo por km vezes a distância. Um campo em parte no mar usa a referência em terra.",
      usado: "No indicador.", contas: [f.custo_km, f.comprimento, f.custo_duto].filter(Boolean) },
    { titulo: "Capacidade", valor: METODOS_VB[cp.metodo === "completo" ? "molecula" : cp.metodo], origem: "calculado", com_aproximacao: ex.aprox,
      vem: cp.producao && cp.producao.campos ? "Produção mensal por poço da ANP, somada por campo." : "Produção baixada neste projeto.",
      como: cp.metodo === "simples" ? "Óleo, condensado e gás já produzidos, em óleo equivalente."
        : "Do volume produzido, levado às condições do reservatório. Usa a profundidade, a pressão e a temperatura lidas nos poços do campo; sem elas, o fim dos poços e valores típicos.",
      usado: "No indicador.", contas: [f[cp.metodo === "completo" ? "molecula" : cp.metodo]].filter(Boolean) },
    { titulo: "Diâmetro do duto", valor: `${numero(res.custo.diametro_pol, 1)} pol`, origem: ent("D").origem, vem: ent("D").fonte, usado },
    { titulo: "Fator de traçado", valor: numero(res.parametros.fator_tracado, 2), origem: ent("f_tracado").origem, vem: ent("f_tracado").fonte, usado },
  ];
  if (res.api_para_todos) {
    itens.push({ titulo: "Grau API suposto", valor: numero(res.api_para_todos, 1), origem: "informado", vem: "Digitado por você nesta tela.",
      como: "Vale só para os campos sem grau API seu nem lido nos documentos.", usado: "No espaço poroso e na massa do fluido." });
  }
  limpar($("cp-origem")).appendChild(listaOrigem(itens));
}

// ---------------------------------------------------------------- mapa
function mapaComparacao(lista, pos, enquadrar) {
  criarMapaVb();
  if (!mapaVb) return;
  if (cp.camada) mapaVb.removeLayer(cp.camada);
  cp.marcas.clear();
  const g = L.layerGroup(), pontos = [];
  // os de menor indicador por cima
  for (const x of ordenadosCp(lista).sort((a, b) => ((pos.get(b.indice) || {}).pos || 1e9) - ((pos.get(a.indice) || {}).pos || 1e9))) {
    if (!x.ponto) continue;
    const p = pos.get(x.indice), m = dadosCp(x);
    const marca = L.circleMarker(x.ponto, { radius: 5, weight: 1, color: "#1b1f23", fillColor: p ? p.cor : x.toca ? "#2980b9" : "#9aa0a6", fillOpacity: 0.9 });
    marca.bindTooltip(escaparHtml(`${x.campo}: ${x.toca && !p ? "a infraestrutura já cruza o campo" : p
      ? `${p.pos}º, ${reais(m.indicador)} ${cp.resultado.unidades_indicador[cp.metodo]}` : "sem indicador"}`));
    marca.on("click", () => abrirCampoComparado(x));
    g.addLayer(marca);
    cp.marcas.set(x.indice, marca);
    pontos.push(x.ponto);
  }
  cp.camada = g;
  if (vbEco.modo !== "comparar") return;
  g.addTo(mapaVb);
  if (enquadrar && pontos.length) mapaVb.fitBounds(L.latLngBounds(pontos).pad(0.1), { maxZoom: 11 });
  legendaComparacao(pos.size);
}

function legendaComparacao(n) {
  const leg = el("p", "ajuda cp-legenda");
  const item = (cor, texto) => {
    const s = el("span", "cm-amostra ponto");
    s.style.borderColor = s.style.background = cor;
    const i = el("span");
    i.append(s, document.createTextNode(" " + texto));
    leg.appendChild(i);
  };
  if (n) CORES_CP.forEach((cor, i) => item(cor, ["menor indicador", "", "do meio", "", "maior indicador"][i]));
  item("#2980b9", "já cruzado");
  item("#9aa0a6", "sem indicador");
  $("cp-tabela").prepend(leg);
}

function destacarCp(indice, sim) {
  const m = cp.marcas.get(indice);
  if (!m) return;
  m.setStyle({ weight: sim ? 3 : 1, radius: sim ? 9 : 5 });
  if (sim) m.bringToFront().openTooltip(); else m.closeTooltip();
}

// ---------------------------------------------------------------- abrir um campo e exportar
// Leva a "Um campo" o fluido, o destino e o diâmetro da comparação e calcula. O que você já usou no campo continua valendo.
async function abrirCampoComparado(x) {
  const res = cp.resultado, custo = lerParametrosVb();
  $("vb-campo").value = x.campo;
  mostrarModoVb("campo");
  await preencherCampoVb();
  const guardado = lerParametrosVb(), comuns = {};
  for (const [k, v] of Object.entries(custo)) if (!DO_CAMPO_CP.includes(k)) comuns[k] = v;
  for (const k of DO_CAMPO_CP) if (guardado[k] != null) comuns[k] = guardado[k];
  if (x.api_suposto) {
    comuns.api = res.api_para_todos;
    vbEco.apiSuposto = { campo: x.campo, valor: res.api_para_todos };
  }
  preencherParametrosVb({ ...comuns, fluido: res.parametros.fluido, diametro_pol: res.parametros.diametro_pol });
  $("vb-alvo").value = res.alvo;
  vbEco.metodo = cp.metodo;
  await avaliarViabilidade();
}
const DO_CAMPO_CP = ["bo", "bg", "rs", "api", "densidade_gas", "profundidade_m", "pressao_bar", "temperatura_c", "densidade_kg_m3"];

async function exportarCamposComparados() {
  const r = await chamar($("cp-csv"), "comparacao_csv", cp.metodo, filtradosCp().map((x) => x.indice));
  if (r.ok) status(`Salvo na pasta do projeto: ${r.arquivo}`, "ok");
}
