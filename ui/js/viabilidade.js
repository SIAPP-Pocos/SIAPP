// SIAPP — aba Viabilidade: um campo diante da infraestrutura. À esquerda, o que você escolhe; no meio, o resultado, os
// avisos e de onde vem cada número; à direita, o mapa. Cálculo no motor (motor/viabilidade.py e motor/economia.py); os
// blocos e campos em lote e os dados dos documentos ficam em externos.js.
"use strict";

// opcoes: listas do motor; preenchido: campo cujos valores guardados estão na tela; usados: os valores do último cálculo
const vbEco = { opcoes: null, preenchido: null, preenchendo: null, rel: null, av: null, erro: "", memoria: null, usados: null,
  metodo: "simples", modo: "campo", apiSuposto: null };
const METODOS_VB = { simples: "Volume produzido", poroso: "Espaço poroso", molecula: "Massa do fluido", completo: "Custo completo" };
const passoFinalVb = (l, k) => l.memoria.find((s) => (k === "completo" ? s.id === "custo_nivelado" : s.id === "indicador" && s.metodo === k));

async function carregarViabilidade() {
  criarMapaVb();
  setTimeout(() => mapaVb && mapaVb.invalidateSize(), 50);   // a aba estava oculta
  if (!projetoAberto) return;
  if (!$("pr-lista-campos").options.length) carregarProducao();   // lista de campos do "Campo"
  carregarAreas();
  if (!ext.camadas.length) carregarCamadas();                      // para o Tito avisar se ainda falta baixá-las
  if (!vbEco.preenchido) await preencherCampoVb();
}

function ligarViabilidade() {
  ligar("vb-avaliar", "onclick", avaliarViabilidade);
  ligar("vb-campo", "onchange", preencherCampoVb);
  ligar("vb-alvo", "onchange", desenharResultadoVb);
  ligar("vb-restricoes", "onclick", restricoesViabilidade);
  ligar("vb-csv", "onclick", () => exportarVb("vb-csv", "viabilidade_csv"));
  ligar("vb-eco-csv", "onclick", () => exportarVb("vb-eco-csv", "viabilidade_economia_csv"));
  ligar("vb-fonte-custo", "onchange", aplicarReferenciaCusto);
  ligar("vb-custo", "oninput", () => { $("vb-fonte-custo").value = "manual"; ajudaCustoVb(); });
  ligar("vb-diametro", "oninput", ajudaCustoVb);
  ligar("vb-cambio", "onclick", atualizarCambioVb);
  for (const id of ["vb-usd", "vb-eur"]) ligar(id, "oninput", () => { $("vb-data-cambio").value = ""; mostrarCambioVb(); });
  ligar("vb-fluido", "onchange", ajudaCustoVb);
  ligar("vb-eq-padrao", "onclick", () => preencherParametrosVb({ ...lerParametrosVb(), constantes: {}, equacoes: {} }));
  ligar("vb-mem-abrir", "onclick", () => vbEco.memoria && chamar($("vb-mem-abrir"), "viabilidade_abrir_memoria", vbEco.memoria.html));
  $("vb-etapa").addEventListener("input", marcarMudancaVb);
  $("vb-etapa").addEventListener("change", marcarMudancaVb);
  for (const b of document.querySelectorAll("[data-vb-modo]")) b.onclick = () => mostrarModoVb(b.dataset.vbModo);
  ligarComparacao();
}

// "Um campo", "Comparar campos" ou "Blocos e campos": troca o formulário, o resultado e o que está no mapa.
function mostrarModoVb(modo) {
  vbEco.modo = modo;
  for (const b of document.querySelectorAll("[data-vb-modo]")) {
    b.classList.toggle("ativa", b.dataset.vbModo === modo);
    b.setAttribute("aria-pressed", String(b.dataset.vbModo === modo));
  }
  const campo = modo === "campo";
  for (const [m, pre] of [["campo", "vb"], ["comparar", "cp"], ["areas", "ba"]]) {
    $(`${pre}-etapa`).hidden = m !== modo;
    if (m !== "campo") $(`${pre}-painel`).hidden = m !== modo;
  }
  $("vb-saida").hidden = !campo || !vbEco.rel;
  $("vb-vazio").hidden = !campo || Boolean(vbEco.rel);
  $("vb-painel").scrollTop = 0;
  if (modo === "comparar") carregarComparacao();
  if (!mapaVb) return;
  const mostrar = (c, sim) => { if (c) { if (sim) c.addTo(mapaVb); else mapaVb.removeLayer(c); } };
  mostrar(ba.camada, modo === "areas");
  mostrar(cp.camada, modo === "comparar");
  mostrar(sig.vb, campo);
  mostrar(sig.vbAlvo, false);
  if (campo && vbEco.rel) desenharAlvoNoMapa(medidasVb().find((x) => x.id === $("vb-alvo").value));
  if (modo === "comparar" && cp.resultado) { desenharAlvoNoMapa({ id: cp.resultado.alvo }); desenharComparacao(true); }
}

// ---------------------------------------------------------------- calcular
// Põe na tela os valores que você já usou neste campo. O cálculo espera isto terminar.
function preencherCampoVb() {
  const campo = $("vb-campo").value.trim();
  if (vbEco.preenchido === campo && vbEco.preenchendo) return vbEco.preenchendo;
  vbEco.preenchido = campo;
  vbEco.preenchendo = (async () => {
    if (!(await carregarOpcoesViabilidade())) { vbEco.preenchido = null; return; }
    const r = campo ? await chamar(null, "viabilidade_parametros", campo) : { ok: true, parametros: {} };
    if (r.ok && vbEco.preenchido === campo) preencherParametrosVb(r.parametros);
  })();
  return vbEco.preenchendo;
}

async function avaliarViabilidade() {
  const campo = $("vb-campo").value.trim();
  if (!campo) { status("Escolha o campo.", "erro"); return; }
  await preencherCampoVb();
  const p = lerParametrosVb();
  // grau API suposto na comparação: entra na conta, mas não fica guardado como dado do campo
  if (vbEco.apiSuposto && vbEco.apiSuposto.campo === campo && numeroBr(p.api) === vbEco.apiSuposto.valor) p.nao_guardar = ["api"];
  status(`Medindo as distâncias de ${campo}…`, "trab");
  const d = await chamar($("vb-avaliar"), "viabilidade_relatorio", campo, p);
  if (!d.ok) return;
  const r = await chamar($("vb-avaliar"), "viabilidade_economia", campo, p);
  Object.assign(vbEco, { rel: d.relatorio, av: r.ok ? r.avaliacao : null, memoria: r.ok ? r.memoria : null,
    erro: r.ok ? "" : r.erro || "", usados: { campo, p } });
  $("vb-desatualizado").hidden = true;
  $("vb-vazio").hidden = true;
  $("vb-saida").hidden = false;
  escolherAlvoVb();
  limpar($("vb-restricoes-resultado"));
  desenharDeplecaoVb(vbEco.rel);
  desenharResultadoVb();
  if (r.ok) desenharMemoria(r.avaliacao, r.memoria);
  $("vb-mem-caixa").hidden = $("vb-mem-abrir").hidden = $("vb-eco-csv").hidden = !r.ok;
  $("vb-painel").scrollTop = 0;
  carregarFluidos();
  if (!r.ok) return;                        // a mensagem do motor já está na barra e no resultado
  const feitos = Object.values(r.avaliacao.metodos).filter((m) => m.valor).length;
  status(`Viabilidade de ${campo}: ${feitos} de ${Object.keys(METODOS_VB).length} resultados com dados suficientes.`, "ok");
}

function marcarMudancaVb(e) {
  contarAjustesVb();
  if (e.target.id === "vb-alvo" || e.target.closest("#vb-fl")) return;
  $("vb-desatualizado").hidden = !vbEco.rel;
}

// quantos ajustes avançados estão diferentes do padrão
function contarAjustesVb() {
  if (!vbEco.opcoes) return;
  const p = lerParametrosVb(), pad = vbEco.opcoes.padroes;
  const n = [...document.querySelectorAll("#vb-ajustes [data-vb]")].filter((e) => {
    const x = p[e.dataset.vb], y = pad[e.dataset.vb];
    if (x == null) return false;
    return typeof y === "number" ? numeroBr(x) !== y : x !== y;
  }).length + Object.keys(p.constantes).length + Object.keys(p.equacoes).length;
  $("vb-ajustes-n").textContent = n ? `(${n} ${n === 1 ? "alterado" : "alterados"})` : "";
}

async function exportarVb(botao, fn) {
  const { campo, p } = vbEco.usados;
  const r = await chamar($(botao), fn, campo, p);
  if (r.ok) status(`Salvo na pasta do projeto: ${r.arquivo}`, "ok");
}

const medidasVb = () => vbEco.rel.distancias.filter((d) => d.baixada && d.distancia_km != null);

// Só dá para escolher o que foi medido; sem o gasoduto, fica a mais próxima.
function escolherAlvoVb() {
  const sel = $("vb-alvo"), medidas = medidasVb(), atual = sel.value;
  limpar(sel);                                           // os seus dutos entram e saem da lista entre um cálculo e outro
  for (const d of vbEco.rel.distancias) sel.appendChild(new Option(d.rotulo, d.id));
  sel.value = atual;
  for (const o of sel.options) {
    const d = vbEco.rel.distancias.find((x) => x.id === o.value);
    o.disabled = !medidas.includes(d);
    o.textContent = d.rotulo + (!d.baixada ? " (camada não baixada)" : d.distancia_km == null ? " (nenhuma)" : "");
  }
  if (!medidas.some((d) => d.id === sel.value) && medidas.length) {
    sel.value = medidas.reduce((a, b) => (b.distancia_km < a.distancia_km ? b : a)).id;
  }
}

// ---------------------------------------------------------------- resultado
const textoKm = (d) => (d.toca_o_campo ? "no campo" : `${numero(d.distancia_km, d.distancia_km < 10 ? 2 : 1)} km`);
const SITUACOES_VB = { planejada: "planejada, ainda não existe", parada: "fora de operação" };

function textoForaDaConta(fora, rotulo) {
  const partes = [];
  if (fora.planejada) partes.push(`${fora.planejada} só planejado(s)`);
  if (fora.parada) partes.push(`${fora.parada} fora de operação`);
  return partes.length ? `${rotulo}: ficaram de fora ${partes.join(" e ")}. Para incluir, abra Ajustes avançados.` : "";
}

function cartaoVb(rotulo, valor, sub, origem, aprox) {
  const c = el("div", "vb-cartao");
  c.append(el("span", "vb-cartao-rot", rotulo), el("b", "", valor), seloOrigem(origem, aprox), el("span", "vb-sub", sub));
  return c;
}

async function desenharResultadoVb() {
  if (!vbEco.rel || !(await carregarOrigens())) return;
  const { rel, av } = vbEco;
  const d = medidasVb().find((x) => x.id === $("vb-alvo").value);
  const linha = av && d ? av.linhas.find((l) => l.id === d.id) : null;
  const cab = limpar($("vb-cabecalho"));
  cab.appendChild(el("h2", "", rel.campo));
  cab.appendChild(el("p", "ajuda", `${rel.ambiente ? `Campo ${{ terra: "em terra", mar: "no mar" }[rel.ambiente] || "em terra e no mar"}. ` : ""}Limite do campo: ${rel.fonte_poligono}.`));
  const box = limpar($("vb-eco-resultado"));
  if (!d) {
    box.appendChild(el("p", "vb-nota", "Nenhuma infraestrutura medida. Baixe as camadas em Acervo › Camadas geográficas."));
  } else {
    const passo = linha && linha.memoria.find((s) => s.id === "custo_duto");
    const m = av && av.metodos[vbEco.metodo];
    const g = el("div", "vb-cartoes");
    g.appendChild(cartaoVb(`Distância até ${d.rotulo}`, textoKm(d), Object.values(d.feicao || {}).slice(0, 2).join(" · ") +
      (SITUACOES_VB[d.situacao] ? ` (${SITUACOES_VB[d.situacao]})` : ""), "calculado", false));
    if (linha) {
      g.appendChild(cartaoVb("Custo do duto", linha.toca_o_campo ? "sem duto novo" : `R$ ${numero(linha.custo_r / 1e6, linha.custo_r < 1e7 ? 2 : 0)} mi`,
        `${numero(av.custo.diametro_pol, 1)} pol, R$ ${numero(av.custo.r_por_km / 1e6, 2)} mi por km` +
        (av.custo.ambiente_referencia === "mar" ? ", referência de duto no mar" : ""), passo.origem, passo.com_aproximacao));
      const cap = vbEco.metodo === "completo" ? av.metodos.molecula : m;
      const f = cap.incerteza && cap.valor ? ` · pode ir de ${textoCapacidade(cap, cap.incerteza.baixo)} a ${textoCapacidade(cap, cap.incerteza.alto)}` : "";
      g.appendChild(cartaoVb("Quanto o campo comporta", textoCapacidade(cap) || "sem dados", detalheCapacidade(cap) + f, cap.origem, cap.com_aproximacao));
    }
    box.appendChild(g);
    if (vbEco.erro) box.appendChild(el("p", "vb-nota", vbEco.erro));
    if (linha) desenharIndicadorVb(box, linha, m);
  }
  if (av) desenharAvisosVb(box, d);
  desenharTabelaVb();
  $("vb-origem-caixa").hidden = !linha;
  if (linha) {
    const itens = cadeiaOrigem(av, linha, vbEco.metodo), o = limpar($("vb-origem"));
    o.appendChild(listaOrigem(itens));
    const det = el("details", "vb-avancado");
    det.append(el("summary", "", "O que cada selo quer dizer"), legendaOrigem(new Set(itens.map((i) => i.origem))));
    o.appendChild(det);
  }
  desenharViabilidadeNoMapa(rel, d);
}

function desenharIndicadorVb(box, l, m) {
  const sec = el("section", "vb-bloco");
  const completo = vbEco.metodo === "completo";
  sec.appendChild(el("h3", "", completo ? "Custo completo por tonelada" : "Custo do duto ÷ capacidade"));
  const grupo = el("div", "vb-metodos");
  grupo.setAttribute("role", "group");
  grupo.setAttribute("aria-label", "O que calcular");
  for (const [k, rot] of Object.entries(METODOS_VB)) {
    const b = el("button", "btn secundario pequeno" + (k === vbEco.metodo ? " ativa" : ""), rot);
    b.type = "button";
    b.dataset.vbMetodo = k;
    b.setAttribute("aria-pressed", String(k === vbEco.metodo));
    b.onclick = () => { vbEco.metodo = k; desenharResultadoVb(); };
    grupo.appendChild(b);
  }
  sec.appendChild(grupo);
  const v = l.indicadores[vbEco.metodo], un = vbEco.av.unidades_indicador[vbEco.metodo];
  if (l.toca_o_campo && !completo) {
    sec.appendChild(el("p", "vb-nota", "Esta infraestrutura já cruza o campo: não há duto novo a pagar e o indicador não se aplica. " +
      "Antes de dizer que é viável, confira se ela aceita o fluido e se tem capacidade livre. O Custo completo mostra o que ainda se paga."));
  } else if (v == null) {
    sec.appendChild(el("p", "vb-nota", m.falta ? `Faltam dados para este jeito de medir: ${m.falta.join(", ")}. Preencha em Ajustes avançados.`
      : "Não sobra espaço no campo por este método."));
  } else {
    const passo = passoFinalVb(l, vbEco.metodo);
    const r = el("p", "vb-indicador");
    r.append(el("b", "", reais(v)), document.createTextNode(` ${un} `), seloOrigem(passo.origem, passo.com_aproximacao));
    sec.appendChild(r);
    if (l.r_por_mwh != null && vbEco.metodo === "molecula") sec.appendChild(el("p", "ajuda", `Por energia útil: ${reais(l.r_por_mwh)} R$/MWh.`));
    if (completo) sec.appendChild(tabelaCustosVb(l, m));
    sec.appendChild(el("p", "ajuda", completo ? textoCompletoVb(m)
      : "Menor é melhor: menos investimento em duto por unidade de espaço. Serve para comparar campos."));
    if (l.incerteza[vbEco.metodo]) sec.appendChild(faixaVb(l.incerteza[vbEco.metodo], v, un));
  }
  box.appendChild(sec);
}

// O investimento e o que se paga por ano, para o Custo completo.
function tabelaCustosVb(l, m) {
  const { av } = vbEco, passo = (id) => (l.memoria.find((s) => s.id === id) || av.memoria.passos.find((s) => s.id === id) || {}).resultado;
  const mi = (v) => numero(v / 1e6, Math.abs(v) < 1e7 ? 2 : 0), inv = l.investimento_r, parcela = inv * passo("recuperacao");
  const t = el("table", "vb-ind vb-custos"), cab = el("tr");
  t.dataset.tlOrdem = "nao";
  for (const h of ["O que se paga", "R$ milhões", "Detalhe"]) cab.appendChild(el("th", "", h));
  t.appendChild(cab);
  const linha = (rot, v, det, forte) => {
    const tr = el("tr", forte ? "vb-soma" : "");
    tr.append(el("th", "", rot), el("td", "vb-km", mi(v)), el("td", "vb-det", det));
    t.appendChild(tr);
  };
  linha("Duto", l.custo_r, l.toca_o_campo ? "a infraestrutura já cruza o campo" : `${numero(l.comprimento_km, 1)} km`);
  linha("Poços", m.pocos_r, `${numero(m.n_pocos, 0)} ${m.n_pocos === 1 ? "poço novo" : "poços novos"}`);
  linha("Compressão", m.compressao_r, m.potencia_mw < 0.1 ? "menos de 0,1 MW" : `${numero(m.potencia_mw, 1)} MW`);
  linha("Investimento", inv, "a soma das três linhas", true);
  linha("Parcela do investimento, por ano", parcela, `${numero(av.parametros.anos, 0)} anos a ${numero(av.parametros.taxa, 2)}% ao ano`);
  linha("Operação e manutenção, por ano", passo("operacao"), "uma fração do investimento");
  linha("Energia da compressão, por ano", m.energia_r_ano, "");
  linha("Custo por ano", passo("custo_ano"), `para ${numero(m.massa_ano_t, 0)} t por ano`, true);
  const rol = el("div", "vb-rol pr-resumo");
  rol.appendChild(t);
  return rol;
}

function textoCompletoVb(m) {
  const co2 = vbEco.av.parametros.fluido === "co2";
  return (co2 ? "É o custo de transportar e guardar cada tonelada, enchendo o campo ao longo dos anos de operação. "
    : "É o custo de estocar cada tonelada, com o estoque entrando e saindo uma vez por ano. ") +
    `Não entram: ${m.nao_inclui.join("; ")}.`;
}

function faixaVb(inc, v, un) {
  const f = el("div", "vb-faixa"), tr = el("div", "vb-trilho"), barra = el("i"), marca = el("u");
  const ini = Math.min(inc.baixo, v), fim = Math.max(inc.alto, v), pos = (x) => (fim > ini ? ((x - ini) / (fim - ini)) * 100 : 0);
  barra.style.left = `${pos(inc.baixo)}%`;
  barra.style.width = `${pos(inc.alto) - pos(inc.baixo)}%`;
  marca.style.left = `${pos(v)}%`;
  tr.append(barra, marca);
  const niveis = el("div", "vb-niveis");
  for (const [k, rot] of [["baixo", "Baixo"], ["medio", "Médio"], ["alto", "Alto"]]) {
    const n = el("span", "", rot);
    n.appendChild(el("b", "", reais(inc[k])));
    niveis.appendChild(n);
  }
  f.append(el("h4", "", "Quanto este número pode mudar"), niveis, tr, el("p", "ajuda", "O SIAPP refaz a conta mil vezes, mudando os valores que supôs. " +
    `Em 8 de cada 10 vezes o resultado fica entre o baixo e o alto (${un}). A marca é o número de cima.` +
    (v < inc.baixo ? " Ele fica antes da faixa porque usa os valores mais favoráveis, como o duto em linha reta."
      : v > inc.alto ? " Ele fica depois da faixa porque usa os valores menos favoráveis." : "")));
  if (inc.pesos.length) {
    f.appendChild(el("h4", "", "O que mais pesa"));
    const t = el("table", "vb-ind vb-pesos"), cab = el("tr");
    t.dataset.tlOrdem = "nao";
    for (const h of ["Valor", "Se for de", "O resultado vai de"]) cab.appendChild(el("th", "", h));
    t.appendChild(cab);
    const curto = (x) => Number(x).toLocaleString("pt-BR", { maximumSignificantDigits: 3 });
    for (const w of inc.pesos.slice(0, 5)) {
      const tr2 = el("tr"), uni = w.unidade && w.unidade !== "—" ? ` ${w.unidade}` : "";
      tr2.append(el("th", "", w.rotulo[0].toUpperCase() + w.rotulo.slice(1)), el("td", "vb-km", `${curto(w.de)} a ${curto(w.ate)}${uni}`),
        el("td", "vb-km", `${reais(w.no_min)} a ${reais(w.no_max)}`));
      t.appendChild(tr2);
    }
    const rol = el("div", "vb-rol pr-resumo");
    rol.appendChild(t);
    f.appendChild(rol);
  }
  const det = el("details", "vb-avancado"), { av } = vbEco;
  det.appendChild(el("summary", "", "O que muda nesta conta e o que ficou parado"));
  const ul = el("ul", "vb-avisos");
  for (const x of av.faixa_premissas) ul.appendChild(el("li", "", x[0].toUpperCase() + x.slice(1) + "."));
  det.appendChild(ul);
  if (av.fora_da_faixa.length) {
    det.appendChild(el("p", "ajuda", `Também são aproximados, mas ficaram parados por falta de uma faixa publicada: ${av.fora_da_faixa.join("; ")}.`));
  }
  f.appendChild(det);
  return f;
}

function desenharAvisosVb(box, d) {
  const { av } = vbEco;
  const soPoroso = new Set(vbEco.metodo === "simples" ? av.avisos_poroso : []);
  const lista = av.avisos.filter((a) => !soPoroso.has(a) && !a.startsWith("\"No campo\""));
  if (d && SITUACOES_VB[d.situacao]) lista.unshift(`${d.rotulo}: a mais próxima está ${SITUACOES_VB[d.situacao]}.`);
  const sec = el("section", "vb-bloco");
  sec.id = "vb-antes-de-confiar";
  sec.appendChild(el("h3", "", "Antes de confiar"));
  if (lista.length) {
    const ul = el("ul", "vb-avisos");
    for (const a of lista) ul.appendChild(el("li", "", a));
    sec.appendChild(ul);
  } else sec.appendChild(el("p", "ajuda", "Nenhum aviso para este campo."));
  box.appendChild(sec);
}

function desenharTabelaVb() {
  const { rel, av } = vbEco;
  const box = limpar($("vb-resultado"));
  const fluido = av ? vbEco.opcoes.fluidos.find((f) => f.id === av.parametros.fluido).rotulo : "";
  const temMwh = av && av.linhas.some((l) => l.r_por_mwh != null);
  const rol = el("div", "vb-rol"), t = el("table", "vb-ind"), cab = el("tr");
  for (const h of ["Até", "Distância"].concat(av ? ["Duto (R$ mi)", "R$/m³ oe", "R$/m³ res", `R$/t ${fluido}`] : [], temMwh ? ["R$/MWh"] : [], av ? ["Completo (R$/t)"] : [])) {
    cab.appendChild(el("th", "", h));
  }
  t.appendChild(cab);
  const medidas = medidasVb().sort((a, b) => a.distancia_km - b.distancia_km);
  for (const d of medidas) {
    const l = av && av.linhas.find((x) => x.id === d.id);
    const tr = el("tr", d.id === $("vb-alvo").value ? "ativa" : "");
    const th = el("th"), b = el("button", "vb-ir", (l && l.origem_tipica ? "★ " : "") + d.rotulo);
    b.type = "button";
    b.title = "Mostrar o resultado até aqui";
    b.onclick = () => { $("vb-alvo").value = d.id; $("vb-painel").scrollTop = 0; desenharResultadoVb(); };
    th.append(b, el("span", "vb-sub", Object.values(d.feicao || {}).slice(0, 3).join(" · ") +
      (SITUACOES_VB[d.situacao] ? ` (${SITUACOES_VB[d.situacao]})` : "")));
    tr.append(th, el("td", "vb-km", textoKm(d)));
    if (l) {
      tr.appendChild(el("td", "", l.toca_o_campo ? "—" : numero(l.custo_r / 1e6, l.custo_r < 1e7 ? 2 : 0)));
      for (const k of ["simples", "poroso", "molecula"]) tr.appendChild(el("td", "vb-km", reais(l.indicadores[k])));
      if (temMwh) tr.appendChild(el("td", "vb-km", reais(l.r_por_mwh)));
      tr.appendChild(el("td", "vb-km", reais(l.indicadores.completo)));
    }
    t.appendChild(tr);
  }
  rol.appendChild(t);
  if (medidas.length) box.appendChild(rol);
  if (av) box.appendChild(el("p", "ajuda", "★ origem natural do fluido escolhido. Clique no nome para ver o resultado até ela."));
  const fora = rel.distancias.map((d) => textoForaDaConta(d.fora_da_conta || {}, d.rotulo)).filter(Boolean);
  for (const x of fora) box.appendChild(el("p", "ajuda", x));
  const faltam = rel.distancias.filter((d) => !d.baixada).map((d) => d.rotulo);
  if (faltam.length) {
    box.appendChild(el("p", "ajuda", `Sem a camada: ${faltam.join(", ")}. Baixe em Acervo › Camadas geográficas.`));
  }
}

function desenharDeplecaoVb(rel) {
  const box = limpar($("vb-deplecao"));
  const dep = rel.deplecao;
  if (!dep) {
    box.appendChild(el("p", "ajuda", "Baixe a produção do campo em Acervo › Produção da ANP para ter o sumário do " +
      "Plano de Desenvolvimento, que traz o volume in place."));
    return;
  }
  box.appendChild(el("p", "ajuda", `${dep.fonte || "Plano de Desenvolvimento"}${dep.data_pd ? ", " + dep.data_pd : ""}.`));
  const t = el("table");
  const linhaDep = (rot, sub, fracao) => {
    const tr = el("tr"), th = el("th", "", rot);
    th.appendChild(el("span", "vb-sub", sub));
    tr.append(th, el("td", "vb-km", fracao != null ? `${numero(fracao * 100, 1)}%` : "—"));
    t.appendChild(tr);
  };
  for (const [nome, rot] of [["oleo", "óleo"], ["gas", "gás"]]) {
    const d = dep[nome];
    if (!d) continue;
    linhaDep(`${rot}: produzido / in place`, `${numero(d.produzido_pd_milhoes_m3, 2)} de ${numero(d.in_place_milhoes_m3, 2)} milhões de m³`, d.fracao_pd);
    if (d.fracao_atual_estimada != null) {
      linhaDep(`${rot}: estimativa até ${d.ate.slice(5, 7)}/${d.ate.slice(0, 4)}`,
        `+ ${numero(d.produzido_depois_milhoes_m3, 3)} milhões de m³ na produção mensal da ANP`, d.fracao_atual_estimada);
    }
  }
  box.appendChild(t);
}

// ---------------------------------------------------------------- de onde vem cada número
// Do resultado para trás: cada conta e cada dado que entrou nela, com quem usa cada um.
function cadeiaOrigem(av, linha, metodo) {
  const passos = av.memoria.passos, itens = new Map(), fila = [];
  const pedir = (chave, monta, usadoPor) => {
    if (!itens.has(chave)) { itens.set(chave, { ...monta(), usos: new Set() }); fila.push(chave); }
    if (usadoPor) itens.get(chave).usos.add(usadoPor);
  };
  const dePasso = (s, onde) => ({ titulo: s.titulo, valor: `${num6(s.resultado)} ${s.unidade || ""}`.trim(), origem: s.origem,
    com_aproximacao: s.com_aproximacao, como: s.explicacao, vars: (s.variaveis || []).map((v) => v.simbolo), onde,
    contas: s.id === "nota" ? [] : [`${s.resultado_simbolo} = ${s.equacao}`, `${s.resultado_simbolo} = ${s.substituida}`] });
  const deEntrada = (x) => ({ titulo: x.descricao[0].toUpperCase() + x.descricao.slice(1), origem: x.origem,
    valor: x.valor == null ? "sem valor" : `${num6(x.valor)} ${x.unidade && x.unidade !== "—" ? x.unidade : ""}`.trim(),
    com_aproximacao: x.com_aproximacao, vem: x.fonte, como: (origemDados.categorias[x.origem] || {}).explicacao || "",
    vars: x.depende || [], onde: passos.length, contas: [] });
  const buscar = (simb, antes, por) => {
    if (simb === "capacidade") simb = av.metodos[metodo].simbolo;
    if (simb === "dist") {
      pedir("dist", () => ({ titulo: "Distância do campo", valor: textoKm(linha), origem: "calculado", com_aproximacao: false,
        vem: `Limite do campo (${vbEco.rel.fonte_poligono}) e ${linha.fonte_distancia}.`, vars: [], onde: 0, contas: [],
        como: "Linha reta entre os dois pontos mais próximos. O caminho real do duto não é conhecido." }), por);
      return;
    }
    const daLinha = linha.memoria.find((s) => s.resultado_simbolo === simb && s.id !== "indicador");
    if (daLinha) { pedir(`l:${daLinha.id}`, () => dePasso(daLinha, passos.length), por); return; }
    for (let i = Math.min(antes, passos.length) - 1; i >= 0; i--) {
      if (passos[i].resultado_simbolo === simb) { pedir(`p:${i}`, () => dePasso(passos[i], i), por); return; }
    }
    const x = av.memoria.entradas.find((e) => e.simbolo === simb);
    if (x) pedir(`e:${simb}`, () => deEntrada(x), por);
  };
  const raiz = passoFinalVb(linha, metodo);
  if (raiz) pedir("raiz", () => ({ ...dePasso(raiz, passos.length), aberto: true,
    valor: `${num6(raiz.resultado)} ${av.unidades_indicador[metodo]}` }), "");
  else for (const s of ["custo", "capacidade"]) buscar(s, passos.length, "");
  while (fila.length) {
    const it = itens.get(fila.shift());
    for (const s of it.vars) buscar(s, it.onde, it.titulo);
  }
  const nomes = new Map([...itens.values()].map((it) => [it.titulo, it]));
  for (const it of itens.values()) {
    if (it.vem || !it.vars.length) continue;
    const usa = [...nomes.values()].filter((o) => o.usos.has(it.titulo)).map((o) => o.titulo);
    it.vem = `Conta com: ${usa.join("; ")}. Estão nesta lista.`;
  }
  return [...itens.values()].map((it) => ({ ...it, usado: it.usos.size ? [...it.usos].join("; ") + "." : "É o resultado mostrado acima." }));
}

// ---------------------------------------------------------------- mapa
async function desenharViabilidadeNoMapa(rel, alvo) {
  criarMapaVb();
  if (!mapaVb || vbEco.modo !== "campo") return;
  if (sig.vb) mapaVb.removeLayer(sig.vb);
  const g = L.layerGroup();
  g.addLayer(L.polygon(rel.poligono, { color: "#f1c40f", weight: 3, fillOpacity: 0.08 }).bindTooltip(escaparHtml(rel.campo)));
  for (const d of medidasVb()) {
    if (d.toca_o_campo) continue;
    const e = estiloCamada(d.id), sel = alvo && d.id === alvo.id;
    const linha = L.polyline([d.ponto_campo, d.ponto_feicao], { color: e.cor, weight: sel ? 4 : 1.5, dashArray: sel ? null : "4 4", opacity: sel ? 1 : 0.6 });
    linha.bindTooltip(escaparHtml(`${d.rotulo}: ${textoKm(d)}`), { className: "vb-rotulo" });
    g.addLayer(linha);
    g.addLayer(L.circleMarker(d.ponto_feicao, { radius: sel ? 6 : 4, color: e.cor, fillOpacity: 1 }));
  }
  sig.vb = g.addTo(mapaVb);
  const pontos = rel.poligono.slice();
  if (alvo && !alvo.toca_o_campo) pontos.push(alvo.ponto_feicao);
  mapaVb.fitBounds(L.latLngBounds(pontos).pad(0.25));
  await desenharAlvoNoMapa(alvo);
}

// A camada até onde se mede, para ver a rede toda; o que é só plano aparece tracejado e claro.
async function desenharAlvoNoMapa(alvo) {
  const id = alvo ? alvo.id : null;
  if (sig.vbAlvoId === id && sig.vbAlvo) { sig.vbAlvo.addTo(mapaVb); return; }
  if (sig.vbAlvo) mapaVb.removeLayer(sig.vbAlvo);
  sig.vbAlvo = null;
  sig.vbAlvoId = id;
  if (!id) return;
  const r = await chamar(null, "sig_camada", id);
  if (!r.ok || sig.vbAlvoId !== id) return;
  const e = estiloCamada(id);
  const plano = (f) => /^(indicativ|previst|autorizad|planejad|projet|em constru|fora de opera|abandonad|destru|desativ)/i
    .test(String((f.properties || {}).Categoria || (f.properties || {}).Situacao || (f.properties || {}).situacaofi || ""));
  sig.vbAlvo = L.geoJSON(r.geojson, {
    style: (f) => ({ color: e.cor, weight: e.peso || 1.5, dashArray: plano(f) ? "2 6" : e.traco || null, opacity: plano(f) ? 0.45 : 0.9,
      fillColor: e.cor, fillOpacity: /Point/.test(f.geometry.type) ? (plano(f) ? 0.2 : 0.9) : 0.05 }),
    pointToLayer: (f, ll) => L.circleMarker(ll, { radius: e.raio || 4 }),
    onEachFeature: (f, l) => l.bindPopup(popupSig(f.properties, r.camada.nome)),
  });
  if (vbEco.modo !== "areas") sig.vbAlvo.addTo(mapaVb);
}

// Restrições ambientais (0.52): UCs federais e terras indígenas cruzadas pela linha reta até cada infraestrutura.
async function restricoesViabilidade() {
  const r = await chamar($("vb-restricoes"), "viabilidade_restricoes", vbEco.usados.campo, vbEco.usados.p);
  if (!r.ok) return;
  const box = limpar($("vb-restricoes-resultado"));
  const faltam = r.camadas.filter((c) => !r.linhas.length || !(r.linhas[0].camadas.find((x) => x.id === c.id) || {}).baixada);
  if (faltam.length) {
    box.appendChild(el("p", "vb-nota", `Camada(s) não baixada(s): ${faltam.map((c) => c.rotulo).join(", ")}. ` +
      "Baixe as UCs em Acervo › Camadas geográficas; as terras indígenas, importe o arquivo da FUNAI. Sem a camada, ela não entra na conta."));
  }
  box.appendChild(el("p", r.no_campo.length ? "vb-nota" : "ajuda", r.no_campo.length
    ? `Dentro do próprio campo: ${r.no_campo.map((a) => `${a.nome} (${a.rotulo}, cerca de ${numero(a.fracao * 100, 0)}% do campo)`).join("; ")}.`
    : "Dentro do próprio campo: nenhuma área protegida nas camadas baixadas."));
  if (!r.linhas.length) { box.appendChild(el("p", "ajuda", "Nenhuma infraestrutura fora do campo para testar o traçado.")); return; }
  const t = el("table", "tabela");
  const cab = el("tr");
  for (const h of ["Infraestrutura", "Distância (km)", "Áreas protegidas atravessadas (km dentro)"]) cab.appendChild(el("th", "", h));
  t.appendChild(cab);
  for (const l of r.linhas) {
    const tr = el("tr");
    const txt = l.cruza.length ? l.cruza.map((c) => `${c.nome} (${c.rotulo}, ${numero(c.km_dentro, 1)} km)`).join("; ") : "nenhuma nas camadas baixadas";
    tr.append(el("td", "", l.rotulo), el("td", "n", numero(l.distancia_km, 1)), el("td", l.cruza.length ? "vb-falta" : "", txt));
    t.appendChild(tr);
  }
  box.appendChild(t);
  box.appendChild(el("p", "ajuda", "É a linha reta do campo até a infraestrutura mais próxima, não um traçado real; o trecho dentro " +
    "é medido de 0,1 em 0,1 km. Serve de triagem: licenciamento e traçado de verdade pedem estudo próprio. Só entram UCs federais " +
    "(ICMBio) e as terras indígenas que você importou."));
}

// ---------------------------------------------------------------- formulário
const semEspaco = (f) => String(f || "").replace(/\s+/g, "").replace(/\^/g, "**");
const num6 = (v) => (v == null ? "—" : typeof v === "string" ? v
  : Number(v).toLocaleString("pt-BR", { maximumSignificantDigits: 6 }));

function numeroBr(s) {
  const t = String(s == null ? "" : s).trim();
  if (!t) return null;
  const n = Number(t.includes(",") ? t.replace(/\./g, "").replace(",", ".") : t);
  return Number.isFinite(n) ? n : null;
}

async function carregarOpcoesViabilidade() {
  if (vbEco.opcoes) return vbEco.opcoes;
  const r = await chamar(null, "viabilidade_opcoes");
  if (!r.ok) return null;
  vbEco.opcoes = r;
  const fl = limpar($("vb-fluido"));
  for (const f of r.fluidos) {
    const o = el("option", "", f.rotulo);
    o.value = f.id;
    fl.appendChild(o);
  }
  const fc = limpar($("vb-fonte-custo"));
  fc.appendChild(new Option("automático: duto em terra ou no mar, conforme o campo", "auto"));
  for (const [amb, rot] of [["terra", "Dutos em terra"], ["mar", "Dutos no mar"]]) {
    const g = document.createElement("optgroup");
    g.label = rot;
    for (const f of r.fontes_custo.filter((x) => x.ambiente === amb)) {
      g.appendChild(new Option(`${f.rotulo} — R$ ${numero(f.r_mil_pol_km, 0)} mil/pol·km`, f.id));
    }
    fc.appendChild(g);
  }
  const m = el("option", "", "informado por mim");
  m.value = "manual";
  fc.appendChild(m);
  const al = limpar($("vb-alvo"));
  for (const a of r.alvos) {
    const o = el("option", "", a.rotulo);
    o.value = a.id;
    al.appendChild(o);
  }
  montarConstantesVb(r.constantes);
  montarEquacoesVb(r.equacoes, r.simbolos);
  return r;
}

function montarConstantesVb(lista) {
  const box = limpar($("vb-constantes"));
  let grupo = null, grade = null;
  for (const c of lista) {
    if (c.grupo !== grupo) {
      grupo = c.grupo;
      box.appendChild(el("div", "vb-const-grupo", grupo));
      grade = el("div", "filtros vb-form");
      box.appendChild(grade);
    }
    const lab = el("label", "", `${c.rotulo}${c.unidade && c.unidade !== "—" ? " (" + c.unidade + ")" : ""}`);
    lab.title = `Padrão ${num6(c.valor)} — ${c.fonte}. Aceito: ${num6(c.faixa[0])} a ${num6(c.faixa[1])}.`;
    const inp = el("input", "curto");
    inp.type = "text";
    inp.inputMode = "decimal";
    inp.placeholder = num6(c.valor);
    inp.dataset.vbc = c.id;
    inp.oninput = () => { inp.classList.toggle("alterada", inp.value.trim() !== ""); ajudaCustoVb(); };
    lab.appendChild(inp);
    grade.appendChild(lab);
  }
}

function montarEquacoesVb(lista, simbolos) {
  const box = limpar($("vb-equacoes"));
  for (const q of lista) {
    const d = el("div", "vb-eq");
    d.appendChild(el("b", "", `${q.titulo} → ${q.resultado} (${q.unidade})`));
    const sel = document.createElement("select");
    sel.dataset.vbeSel = q.id;
    const op = (rot, val) => { const o = el("option", "", rot); o.value = val; sel.appendChild(o); };
    op(`padrão: ${q.padrao}`, "__padrao");
    q.alternativas.forEach((a, i) => op(`${a.nome}: ${a.formula}`, String(i)));
    op("a minha fórmula", "__propria");
    const inp = el("input");
    inp.type = "text";
    inp.dataset.vbe = q.id;
    inp.spellcheck = false;
    inp.value = q.padrao;
    sel.onchange = () => {
      if (sel.value === "__padrao") inp.value = q.padrao;
      else if (sel.value !== "__propria") inp.value = q.alternativas[Number(sel.value)].formula;
      else inp.focus();
      sincronizarEquacaoVb(q, sel, inp);
    };
    inp.oninput = () => sincronizarEquacaoVb(q, sel, inp);
    const vars = q.variaveis.map((v) => `${v} = ${(simbolos[v] || {}).descricao || v}` +
      ((simbolos[v] || {}).unidade ? ` (${simbolos[v].unidade})` : "")).join("; ");
    d.append(sel, inp, el("p", "ajuda", q.explicacao), el("p", "ajuda", `Variáveis: ${vars}.`));
    box.appendChild(d);
  }
  const t = limpar($("vb-simbolos"));
  for (const [k, v] of Object.entries(simbolos)) {
    const tr = document.createElement("tr");
    tr.append(el("td", "", k), el("td", "", `${v.descricao}${v.unidade ? " (" + v.unidade + ")" : ""}`));
    t.appendChild(tr);
  }
}

function sincronizarEquacaoVb(q, sel, inp) {
  const f = semEspaco(inp.value);
  if (f === semEspaco(q.padrao)) sel.value = "__padrao";
  else {
    const i = q.alternativas.findIndex((a) => semEspaco(a.formula) === f);
    sel.value = i >= 0 ? String(i) : "__propria";
  }
  inp.classList.toggle("alterada", sel.value !== "__padrao");
}

function preencherParametrosVb(guardados) {
  const g = guardados || {};
  const v = { ...vbEco.opcoes.padroes, ...g };
  for (const e of document.querySelectorAll("[data-vb]")) {
    const x = v[e.dataset.vb];
    e.value = x == null ? "" : typeof x === "number" ? String(x).replace(".", ",") : String(x);
  }
  if (g.custo_mil_pol_km == null || g.custo_mil_pol_km === "") aplicarReferenciaCusto();
  mostrarCambioVb();
  const cs = g.constantes || {};
  for (const e of document.querySelectorAll("[data-vbc]")) {
    const x = cs[e.dataset.vbc];
    e.value = x == null ? "" : String(x).replace(".", ",");
    e.classList.toggle("alterada", e.value !== "");
  }
  const eqs = g.equacoes || {};
  for (const q of vbEco.opcoes.equacoes) {
    const inp = document.querySelector(`[data-vbe="${q.id}"]`), sel = document.querySelector(`[data-vbe-sel="${q.id}"]`);
    inp.value = eqs[q.id] || q.padrao;
    sincronizarEquacaoVb(q, sel, inp);
  }
  ajudaCustoVb();
  contarAjustesVb();
}

function aplicarReferenciaCusto() {
  const f = vbEco.opcoes.fontes_custo.find((x) => x.id === $("vb-fonte-custo").value);
  if (f) $("vb-custo").value = String(f.r_mil_pol_km);
  else if ($("vb-fonte-custo").value === "auto") $("vb-custo").value = "";
  ajudaCustoVb();
}

function ajudaCustoVb() {
  if (!vbEco.opcoes) return;
  const fl = vbEco.opcoes.fluidos.find((x) => x.id === $("vb-fluido").value);
  const d = numeroBr($("vb-diametro").value), auto = $("vb-fonte-custo").value === "auto";
  const daRef = (amb) => vbEco.opcoes.fontes_custo.find((x) => x.id === vbEco.opcoes.referencia_auto[amb]).r_mil_pol_km;
  const custo = auto ? daRef("terra") : numeroBr($("vb-custo").value);
  if (!fl || custo == null || d == null) { $("vb-custo-ajuda").textContent = ""; return; }
  const alt = document.querySelector(`[data-vbc="f_${fl.id}"]`);
  const fator = (alt && numeroBr(alt.value)) || fl.fator;
  const porKm = (c) => `R$ ${numero(c * d * fator / 1000, 2)} milhões por km`;
  $("vb-custo-ajuda").textContent = `${porKm(custo)}${auto ? ` em terra e ${porKm(daRef("mar"))} no mar` : ""} pela equação padrão ` +
    `(×${numero(fator, 2)} por ser ${fl.rotulo}${fator === fl.fator ? "" : ", alterado por você"}).`;
  $("vb-custo-ajuda").title = fl.motivo;
}

async function atualizarCambioVb() {
  const r = await chamar($("vb-cambio"), "viabilidade_cambio");
  if (!r.ok) return;
  $("vb-usd").value = String(r.cambio.usd).replace(".", ",");
  $("vb-eur").value = String(r.cambio.eur).replace(".", ",");
  $("vb-data-cambio").value = r.cambio.data;
  mostrarCambioVb();
  contarAjustesVb();
  $("vb-desatualizado").hidden = !vbEco.rel;
}

function mostrarCambioVb() {
  const o = vbEco.opcoes, data = $("vb-data-cambio").value;
  const padrao = numeroBr($("vb-usd").value) === o.padroes.cambio_usd && numeroBr($("vb-eur").value) === o.padroes.cambio_eur;
  $("vb-cambio-texto").textContent = data || padrao ? `Cotação de venda de ${data || o.data_cambio_padrao}, do Banco Central (PTAX).`
    : "Cotação informada por você.";
}

function lerParametrosVb() {
  const p = {};
  for (const e of document.querySelectorAll("[data-vb]")) {
    if (e.value.trim() !== "") p[e.dataset.vb] = e.value.trim();
  }
  p.constantes = {};
  for (const e of document.querySelectorAll("[data-vbc]")) {
    if (e.value.trim() !== "") p.constantes[e.dataset.vbc] = e.value.trim();
  }
  p.equacoes = {};
  for (const q of (vbEco.opcoes || { equacoes: [] }).equacoes) {
    const f = document.querySelector(`[data-vbe="${q.id}"]`).value.trim();
    if (f && semEspaco(f) !== semEspaco(q.padrao)) p.equacoes[q.id] = f;
  }
  return p;
}

const reais = (v) => (v == null ? "—" : numero(v, v < 1 ? 3 : v < 100 ? 2 : 0));

function textoCapacidade(m, v = m.valor) {
  if (m.valor == null) return null;
  if (m.metodo === "molecula") {
    if (m.massa_mt != null) return `${numero(v / 1e6, v < 1e6 ? 3 : 2)} Mt de CO₂`;
    if (m.energia_util_mwh != null) return `${numero(v, 0)} t de H₂ úteis`;
    return `${numero(m.volume_padrao_util_milhoes_m3 * v / m.valor, 1)} milhões de m³ úteis`;
  }
  return m.valor >= 1e6 ? `${numero(v / 1e6, 3)} milhões de ${m.unidade}` : `${numero(v, 0)} ${m.unidade}`;
}

function detalheCapacidade(m) {
  if (m.falta) return `falta: ${m.falta.join(", ")}`;
  if (m.metodo === "molecula") {
    const c = m.condicoes;
    let t = `ρ = ${numero(m.densidade_kg_m3, 1)} kg/m³ a ${numero(c.pressao_bar, 0)} bar e ${numero(c.temperatura_c, 0)} °C ` +
      `(${c.origem_pressao === "informada" && c.origem_temperatura === "informada" ? "P e T informadas"
        : `${c.origem_pressao}; ${c.origem_temperatura}`}` + (c.origem_profundidade && c.origem_profundidade !== "informada"
        ? `; ${numero(c.profundidade_m, 0)} m pela ${c.origem_profundidade}` : "") + ")";
    if (m.energia_util_mwh != null) t += ` · ${numero(m.energia_util_mwh / 1000, 1)} GWh (PCI)`;
    if (m.colchao != null) t += ` · colchão ${numero(m.colchao * 100, 0)}%`;
    return t;
  }
  return m.metodo === "simples" ? "o volume de óleo, condensado e gás já produzido" : "o espaço que a produção liberou no reservatório";
}

// memória de cálculo na tela (a mesma que vai para o HTML e o JSON em execucoes/viabilidade)
const NOMES_METODO = { custo: "Custo do duto por km", simples: "Método simples (PIBIC)", poroso: "Espaço poroso",
  molecula: "Pela molécula", condicoes: "Condições do reservatório", pvt: "Propriedades dos fluidos (correlações)",
  completo: "Custos além do duto" };

function passoMemoria(s, curto) {
  const d = el("div", "passo");
  if (s.id === "nota") {
    d.appendChild(el("b", "", s.titulo));
    d.appendChild(el("div", "ajuda", s.explicacao));
    if (s.detalhes && s.detalhes.length) {
      const t = document.createElement("table");
      for (const x of s.detalhes) {
        const tr = document.createElement("tr");
        tr.append(el("td", "", x.grandeza), el("td", "", x.expressao), el("td", "", num6(x.valor)));
        t.appendChild(tr);
      }
      d.appendChild(t);
    }
    d.appendChild(el("div", "res", `= ${num6(s.resultado)} ${s.unidade || ""}`));
    return d;
  }
  const tit = el("b", "", s.titulo + (curto && s.metodo !== "linha" ? ` (${NOMES_METODO[s.metodo] || s.metodo})` : ""));
  d.appendChild(tit);
  if (s.alterada) {
    d.appendChild(document.createTextNode(" "));
    d.appendChild(el("span", "tag", s.alternativa ? `alternativa: ${s.alternativa}` : "fórmula do usuário"));
  }
  d.appendChild(el("code", s.alterada ? "alt" : "", `${s.resultado_simbolo} = ${s.equacao}`));
  d.appendChild(el("code", "", `${s.resultado_simbolo} = ${s.substituida}`));
  d.appendChild(el("div", "res", `${s.resultado_simbolo} = ${num6(s.resultado)} ${s.unidade}`));
  return d;
}

function desenharMemoria(av, arquivos) {
  const box = limpar($("vb-memoria"));
  const m = av.memoria;
  $("vb-mem-arquivo").textContent = arquivos ? `Gravada na pasta do projeto: ${arquivos.html} (e .json ao lado), com ` +
    `todos os dados, equações e resultados desta execução.` : "";
  box.appendChild(el("h5", "", "Dados de entrada e de onde vieram"));
  const t = document.createElement("table");
  for (const x of m.entradas) {
    const tr = document.createElement("tr");
    const th = el("td", "", x.simbolo);
    th.title = x.descricao;
    const fonte = el("td");
    fonte.append(seloOrigem(x.origem, x.com_aproximacao), document.createTextNode(" " + x.fonte));
    tr.append(th, el("td", "", `${num6(x.valor)} ${x.unidade || ""}`), fonte);
    t.appendChild(tr);
  }
  box.appendChild(t);
  let atual = null;
  for (const s of m.passos) {
    if (s.metodo !== atual) { atual = s.metodo; box.appendChild(el("h5", "", NOMES_METODO[atual] || atual)); }
    box.appendChild(passoMemoria(s, false));
  }
  for (const l of av.linhas) {
    const det = el("details");
    det.appendChild(el("summary", "", `${l.rotulo}: duto e indicadores`));
    det.appendChild(el("div", "ajuda", l.fonte_distancia));
    for (const s of l.memoria) det.appendChild(passoMemoria(s, true));
    box.appendChild(det);
  }
}
