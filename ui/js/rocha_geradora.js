// SIAPP — rocha geradora (motor/rocha_geradora.py): comparar as formações da bacia, ler um poço, a camada no Mapa e a parte da ficha.
// A tela tem vista própria ("geradora"): para mudar o lugar dela, basta mudar o botão de aba no index.html.
"use strict";

const RG_ID = "siapp_geradora";
const RG_CALHA = "#2a62b8", RG_TESTEMUNHO = "#d9541e", RG_CORTE = "#b3261e";       // sobre papel branco, nos dois temas
const rg = { ordem: [null, 1], info: null, bacia: "", tabela: null, chave: "", formacao: null, modo: "formacoes", poucos: false, poco: null, mapa: null,
             mapaParams: null, vez: 0 };

const rgPct = (v) => (v === null || v === undefined ? "—" : `${numero(v, 0)}%`);
const rgNum = (v, casas = 2) => (v === null || v === undefined ? "—"
  : Number(v).toLocaleString("pt-BR", { minimumFractionDigits: casas, maximumFractionDigits: casas }));

// ---------------------------------------------------------------- bacia, download e cortes
async function carregarGeradora() {
  if (!projetoAberto) return;
  const r = await chamar(null, "geradora_bacias");
  if (!r.ok) return;
  rg.info = r;
  const tem = new Map(r.no_projeto.map((b) => [b.bacia, b]));
  if (!rg.bacia || !r.reate.includes(rg.bacia)) {
    rg.bacia = tem.has(r.atual) ? r.atual : r.no_projeto.length ? r.no_projeto[0].bacia : r.atual;
  }
  const s = limpar($("rg-bacia"));
  s.appendChild(new Option("Escolha a bacia", ""));
  for (const b of r.reate) s.appendChild(new Option(tem.has(b) ? `${b} (${numero(tem.get(b).amostras, 0)} amostras)` : b, b));
  s.value = rg.bacia;
  preencherOpcoes("rg-tipo", r.tipos);
  await abrirBaciaGeradora();
}

function preencherOpcoes(id, opcoes) {
  const s = $(id), atual = s.value;
  limpar(s);
  for (const [k, v] of Object.entries(opcoes)) s.appendChild(new Option(v, k));
  if (atual in opcoes) s.value = atual;
}

const temGeradora = (bacia) => Boolean(rg.info && rg.info.no_projeto.some((b) => b.bacia === bacia));

async function abrirBaciaGeradora() {
  const vez = ++rg.vez, tem = temGeradora(rg.bacia);
  $("rg-baixar").textContent = tem ? "Baixar de novo" : "Baixar a geoquímica da bacia";
  $("rg-baixar").classList.toggle("secundario", tem);
  $("rg-baixar").disabled = !rg.bacia;
  for (const id of ["rg-cortes", "rg-modos"]) $(id).hidden = !tem;
  $("rg-exportar").hidden = !tem;
  $("rg-vazio").hidden = tem;
  $("rg-formacoes").hidden = $("rg-poco-painel").hidden = true;
  if (!tem) { rg.tabela = null; return; }
  const r = await chamar(null, "geradora_formacoes", rg.bacia);
  if (!r.ok || vez !== rg.vez) return;
  rg.tabela = r.tabela;
  mostrarCortes(r.tabela.cortes);
  const vistas = r.tabela.formacoes;
  if (!vistas.some((f) => f.chave === rg.chave)) {
    const p = vistas.filter((f) => !f.poucos);
    rg.chave = ((p.length ? p : vistas)[0] || {}).chave || "";
  }
  mostrarModoGeradora(rg.modo);
}

async function baixarGeradora() {
  const bacia = rg.bacia, r = await chamar($("rg-baixar"), "geradora_baixar", bacia);
  if (!r.ok) return;
  status(`${bacia}: ${numero(r.amostras, 0)} amostras de rocha de ${contar(r.pocos, "poço", "poços")}.`, "ok");
  await carregarGeradora();
}

function mostrarCortes(c) {
  $("rg-cot").value = numero(c.cot, 2);
  $("rg-tmax").value = String(c.tmax).replace(".", ",");
  $("rg-s2").value = numero(c.s2, 2);
  $("rg-tipo").value = c.tipo;
}

async function mudarCortesGeradora(sugeridos = false) {
  const cortes = sugeridos === true ? null : { cot: $("rg-cot").value.trim(), tmax: $("rg-tmax").value.trim(), s2: $("rg-s2").value.trim(), tipo: $("rg-tipo").value };
  const r = await chamar(null, "geradora_cortes", rg.bacia, cortes);
  if (!r.ok) { if (rg.tabela) mostrarCortes(rg.tabela.cortes); return; }
  if (rg.mapa && rg.mapa.bacia === rg.bacia) refazerMapaGeradora();
  await abrirBaciaGeradora();
}

function mostrarModoGeradora(modo) {
  rg.modo = modo;
  for (const b of document.querySelectorAll("#rg-modos button")) {
    const a = b.dataset.rgModo === modo;
    b.classList.toggle("ativa", a);
    b.setAttribute("aria-pressed", String(a));
  }
  $("rg-formacoes").hidden = modo !== "formacoes";
  $("rg-poco-painel").hidden = modo !== "poco";
  if (modo === "formacoes") desenharFormacoes();
  else carregarPocosGeradora();
}

// ---------------------------------------------------------------- comparar as formações
// As colunas: [título, valor que ordena, célula]. Sem coluna escolhida, vale a ordem das camadas.
const RG_COLUNAS = [
  ["Formação", (f) => f.nome, null],
  ["Amostras", (f) => f.n, (f) => celulaDupla(numero(f.n, 0), `em ${contar(f.pocos, "poço", "poços")}`)],
  ["COT típico (%)", (f) => f.cot, (f) => celulaDupla(rgNum(f.cot))],
  ["Ricas em matéria orgânica", (f) => f.cot_acima, (f) => celulaParte(f.n_cot_acima, f.n_cot)],
  ["Já esquentaram", (f) => (f.n_tm < 10 ? null : f.tm), (f) => celulaParte(f.n_tm_acima, f.n_tm)],
  ["A sua conclusão", (f) => (f.conclusao && f.conclusao.conclusao ? rg.info.conclusoes[f.conclusao.conclusao] : null),
    (f) => { const td = el("td"); td.appendChild(etiquetaConclusao(f.conclusao)); return td; }],
];

// Número em cima e a explicação curta embaixo.
function celulaDupla(valor, embaixo) {
  const td = el("td", "nr", valor);
  if (embaixo) td.append(" ", el("small", "", embaixo));
  return td;
}

// "31%, 300 de 971": quantas amostras do total. Com menos de 10 medidas a porcentagem engana, e só a contagem aparece.
function celulaParte(quantas, total) {
  if (!total) return celulaDupla("—", "sem medida");
  const td = celulaDupla(total < 10 ? "poucas" : rgPct((100 * quantas) / total), `${numero(quantas, 0)} de ${numero(total, 0)}`);
  td.classList.toggle("forte", total >= 10);
  return td;
}

function etiquetaConclusao(c) {
  const k = c && c.conclusao;
  return k ? el("span", `rg-etiqueta ${k}`, rg.info.conclusoes[k]) : document.createTextNode("—");
}

// Um clique põe do maior para o menor (ou de A a Z), outro inverte e o terceiro volta à ordem das camadas.
function ordenarFormacoes(coluna) {
  const [c, sentido] = rg.ordem, primeiro = coluna === 0 || coluna === 5 ? 1 : -1;
  rg.ordem = c !== coluna ? [coluna, primeiro] : sentido === primeiro ? [coluna, -primeiro] : [null, 1];
  desenharTabelaFormacoes();
  const b = document.querySelectorAll("#rg-tabela thead button")[coluna];
  if (b) b.focus({ preventScroll: true });
}

function formacoesNaTela() {
  const t = rg.tabela, muitas = t.formacoes.filter((f) => !f.poucos), busca = semAcentoCp($("rg-busca").value.trim()), [c, sentido] = rg.ordem;
  // quem procura pelo nome quer achar a formação mesmo que ela tenha poucos poços
  const lista = (rg.poucos || busca || !muitas.length ? t.formacoes : muitas).filter((f) => !busca || semAcentoCp(f.nome).includes(busca));
  if (c === null) return lista;
  const v = RG_COLUNAS[c][1];
  return [...lista].sort((a, b) => {
    const x = v(a), y = v(b);
    if (x === null || y === null) return (x === null) - (y === null);              // sem valor, no fim nos dois sentidos
    return (typeof x === "string" ? x.localeCompare(y, "pt") : x - y) * sentido;
  });
}

function desenharFormacoes() {
  const t = rg.tabela, c = t.cortes, muitas = t.formacoes.filter((f) => !f.poucos), raras = t.formacoes.length - muitas.length;
  $("rg-titulo").textContent = `Formações da bacia: ${t.bacia}`;
  $("rg-poucos-caixa").hidden = !raras || !muitas.length;
  $("rg-poucos-texto").textContent = `Mostrar também ${contar(raras, "formação", "formações")} com menos de 5 poços`;
  $("rg-limites").textContent = `Rica: COT de ${numero(c.cot, 2)}% ou mais. Já esquentou: Tmax de ${numero(c.tmax, 0)} °C ou mais. ` +
    "Você muda esses limites ao lado. Eles são indícios, não provas.";
  desenharTabelaFormacoes();
  limpar($("rg-fora")).appendChild(foraDaConta(t));
  if (rg.chave) carregarDetalheGeradora(); else limpar($("rg-detalhe"));
}

function desenharTabelaFormacoes() {
  const box = limpar($("rg-tabela")), lista = formacoesNaTela(), [col, sentido] = rg.ordem;
  const tab = el("table", "tabela tab-lista rg-linhas"), cabeca = el("thead"), cab = el("tr"), corpo = el("tbody");
  RG_COLUNAS.forEach(([titulo], i) => {
    const th = el("th", i > 0 && i < 5 ? "nr" : ""), b = el("button", "tl-ordem", titulo);
    th.scope = "col";
    th.setAttribute("aria-sort", i !== col ? "none" : sentido > 0 ? "ascending" : "descending");
    b.type = "button";
    b.onclick = () => ordenarFormacoes(i);
    th.appendChild(b);
    cab.appendChild(th);
  });
  cabeca.appendChild(cab);
  for (const f of lista) {
    // o recuo mostra o membro embaixo da formação dele: só na ordem das camadas
    const tr = el("tr", col === null && (f.nivel === "M" || f.nivel === "C") ? "membro" : ""), b = el("button", "link", f.nome), nome = el("td");
    tr.dataset.chave = f.chave;
    tr.classList.toggle("ativa", f.chave === rg.chave);
    b.type = "button";
    b.setAttribute("aria-pressed", String(f.chave === rg.chave));
    nome.appendChild(b);
    tr.onclick = () => escolherFormacao(f.chave);
    tr.append(nome, ...RG_COLUNAS.slice(1).map((c) => c[2](f)));
    corpo.appendChild(tr);
  }
  if (!lista.length) {
    const tr = el("tr", "tl-vazia"), td = el("td", "", rg.tabela.formacoes.length ? "Nenhuma formação com esse nome." : "Nenhuma amostra caiu numa formação.");
    td.colSpan = RG_COLUNAS.length;
    tr.appendChild(td);
    corpo.appendChild(tr);
  }
  tab.append(cabeca, corpo);
  marcarOrigens(tab, "geradora", { foco: false });
  // o botão do título também abre o cartão: parar o mouse explica, clicar ordena
  for (const th of cabeca.querySelectorAll("th[data-procedencia]")) comOrigem(th.firstChild, th.dataset.procedencia);
  box.appendChild(tab);
  $("rg-conta").textContent = `${contar(lista.length, "formação", "formações")}. ` + (col === null
    ? "Da mais nova, em cima, para a mais antiga. Clique no título de uma coluna para ordenar."
    : `Em ordem de “${RG_COLUNAS[col][0]}”. Clique de novo para inverter ou voltar à ordem das camadas.`);
}

// Quantas amostras não entraram e o que dá para fazer. Nada fica de fora sem aviso.
function foraDaConta(t) {
  const d = el("div", "rg-fora"), n = t.sem_topos + t.fora_dos_topos;
  if (n) {
    const partes = [t.sem_topos && `${numero(t.sem_topos, 0)} são de ${contar(t.pocos_sem_topos.length, "poço", "poços")} sem topos no projeto`,
      t.fora_dos_topos && `${numero(t.fora_dos_topos, 0)} estão fora da profundidade dos topos`].filter(Boolean);
    d.appendChild(el("p", "", `${numero(n, 0)} de ${numero(t.amostras, 0)} amostras ficaram sem formação: ${partes.join("; ")}.`));
  }
  if (t.sem_topos) {
    const b = el("button", "btn secundario pequeno", "Ler os topos dos poços");
    b.type = "button";
    b.title = "Abre o Levantamento do Acervo, onde o SIAPP lê os AGPs da bacia";
    b.onclick = () => irPara("levantamento");
    d.append(el("p", "ajuda", "Os topos vêm dos AGPs. Conecte a bacia no Acervo, faça o levantamento e leia os AGPs. Alguns poços não têm AGP " +
      "no REATE, ou o AGP deles não traz topos."), b);
  }
  if (t.tmax_fora || t.tmax_s2) {
    d.appendChild(el("p", "ajuda", [t.tmax_s2 && `${numero(t.tmax_s2, 0)} medidas de Tmax não entraram porque o S2 é menor que o seu mínimo.`,
      t.tmax_fora && `${numero(t.tmax_fora, 0)} estão fora de 380 a 600 °C, o que é impossível.`].filter(Boolean).join(" ")));
  }
  return d;
}

function escolherFormacao(chave) {
  rg.chave = chave;
  for (const tr of document.querySelectorAll("#rg-tabela tr[data-chave]")) {
    const a = tr.dataset.chave === chave;
    tr.classList.toggle("ativa", a);
    tr.querySelector("button").setAttribute("aria-pressed", String(a));
  }
  carregarDetalheGeradora(true);
}

async function carregarDetalheGeradora(rolar = false) {
  const bacia = rg.bacia, chave = rg.chave;
  const r = await chamar(null, "geradora_detalhe", bacia, chave);
  if (!r.ok || bacia !== rg.bacia || chave !== rg.chave) return;
  rg.formacao = r.formacao;
  desenharDetalheGeradora();
  if (rolar) $("rg-detalhe").scrollIntoView({ block: "nearest" });
}

function frasesGeradora(f) {
  const c = f.cortes, out = [];
  if (f.n_cot) {
    out.push(`Metade das amostras tem COT abaixo de ${rgNum(f.cot)}%. As 10% mais ricas passam de ${rgNum(f.rico)}%.`);
out.push(`${numero(f.n_cot_acima, 0)} de ${numero(f.n_cot, 0)} amostras são ricas em matéria orgânica: têm COT de ${numero(c.cot, 2)}% ou mais.`);
  }
  if (f.n_ih) out.push(`Metade das amostras tem IH abaixo de ${numero(f.ih, 0)}.`);
  if (!f.n_tm) out.push("Nenhuma medida de Tmax com o S2 mínimo que você escolheu.");
  else {
    out.push(`${numero(f.n_tm_acima, 0)} de ${numero(f.n_tm, 0)} amostras já esquentaram: têm Tmax de ${numero(c.tmax, 0)} °C ou mais.`);
    if (f.prof_acima) out.push(`Das que já esquentaram, metade está abaixo de ${numero(f.prof_acima[1], 0)} m, contados do alto do poço. Compare com a profundidade em que a bacia começa a gerar.`);
  }
  if (c.tipo !== "calha") {
    out.push(f.n_testemunho ? `No testemunho, em que a profundidade é certa, metade das amostras tem COT abaixo de ${rgNum(f.cot_testemunho)}% (${contar(f.n_testemunho, "amostra", "amostras")}).`
      : "Não há testemunho: tudo é calha, que mistura rochas de várias profundidades.");
  }
  return out;
}

function desenharDetalheGeradora() {
  const f = rg.formacao, box = limpar($("rg-detalhe"));
  box.appendChild(el("h2", "", `${f.nome}: ${contar(f.n, "amostra", "amostras")} em ${contar(f.pocos, "poço", "poços")}`));
  if (!f.n) { box.appendChild(el("p", "ajuda", "Nenhuma amostra deste tipo nesta formação.")); return; }
  const dois = el("div", "rg-dois");
  const grafico = (id, titulo, texto, rotulo) => {
    const d = el("div"), cv = document.createElement("canvas");
    cv.id = id;
    cv.className = "rg-grafico";
    cv.setAttribute("role", "img");
    cv.setAttribute("aria-label", rotulo);
    const h = el("h3");
    h.appendChild(comOrigem(el("span", "", titulo), "rg.medida"));
    d.append(h, el("p", "ajuda", texto), cv);
    dois.appendChild(d);
  };
  if (f.pontos.length) {
    grafico("rg-g-prof", "Aqueceu o bastante?", "Tmax por profundidade. À direita da linha tracejada, a amostra já esquentou.", "Tmax por profundidade");
    grafico("rg-g-ih", "Que tipo de matéria orgânica?", "IH por Tmax. IH alto indica mais tendência a óleo; baixo, a gás ou a pouca geração. O IH também cai quando a rocha já gerou.",
      "Índice de hidrogênio por Tmax");
    box.append(dois, legendaAmostras());
  }
  const fim = el("div", "rg-dois rg-fim"), nums = el("div"), ul = el("ul");
  for (const t of frasesGeradora(f)) ul.appendChild(el("li", "", t));
  nums.append(el("h3", "", "O que os números mostram"), ul);
  if (f.publicado) {
    const p = el("div", "rg-publicado"), a = linkExterno(f.publicado.titulo, f.publicado.endereco);
    p.append(el("strong", "", "O que a ANP descreve: "), `${f.publicado.texto} `, a);
    nums.appendChild(p);
  }
  nums.append(comoLer("COT é a quantidade de matéria orgânica. S2 é o petróleo que a rocha ainda pode gerar. Tmax mostra quanto ela já esquentou. " +
    "Nenhum deles sozinho diz que uma rocha gerou petróleo. Calha é fragmento que sobe com a lama e mistura camadas, o que costuma baixar o COT. " +
    "Uma formação com muito arenito também fica com COT baixo, mesmo que os folhelhos dela sejam ricos."));
  const linha = el("div", "linha");
  linha.appendChild(botaoMemorial("geradora", { bacia: rg.bacia, chave: f.chave }));
  nums.appendChild(linha);
  fim.append(nums, caixaConclusao(f));
  box.appendChild(fim);
  desenharGraficosGeradora();
}

function caixaConclusao(f) {
  const d = el("div"), h = el("h3", "", "A sua conclusão"), atual = f.conclusao || {};
  comOrigem(h, "rg.conclusao");
  const s = el("select"), nota = el("textarea");
  s.id = "rg-conclusao";
  s.setAttribute("aria-label", `A sua conclusão sobre ${f.nome}`);
  s.appendChild(new Option("Ainda não decidi", ""));
  for (const [k, v] of Object.entries(rg.info.conclusoes)) s.appendChild(new Option(v, k));
  s.value = atual.conclusao || "";
  nota.id = "rg-nota";
  nota.rows = 3;
  nota.maxLength = 2000;
  nota.placeholder = "Por quê? (opcional)";
  nota.setAttribute("aria-label", "Por quê");
  nota.value = atual.nota || "";
  const quem = el("p", "ajuda", atual.quando ? `Guardada em ${dataCurta(atual.quando)}${atual.autor ? ` por ${atual.autor}` : ""}.` : "");
  const salvar = el("button", "btn", "Guardar a conclusão"), ver = el("button", "btn secundario", "Ver no mapa");
  salvar.type = ver.type = "button";
  salvar.id = "rg-guardar";
  ver.id = "rg-ver-mapa";
  salvar.onclick = async () => {
    const r = await chamar(salvar, "geradora_concluir", rg.bacia, f.chave, s.value, nota.value);
    if (!r.ok) return;
    status(r.conclusao ? `Conclusão sobre ${f.nome} guardada.` : `${f.nome} ficou sem conclusão.`, "ok");
    const t = await chamar(null, "geradora_formacoes", rg.bacia);
    if (!t.ok) return;
    rg.tabela = t.tabela;
    if (rg.mapa && rg.mapa.chave === f.chave) refazerMapaGeradora();
    desenharFormacoes();
  };
  ver.onclick = () => irPara("mapa", "mostrarGeradoraNoMapa", rg.bacia, f.chave);
  const linha = el("div", "linha");
  linha.append(salvar, ver);
  d.append(h, el("p", "ajuda", "O SIAPP não decide. O que você guardar aparece no mapa e na ficha dos poços."), s, nota, quem, linha);
  return d;
}

// ---------------------------------------------------------------- gráficos (sempre em papel branco, como os perfis)
function legendaAmostras() {
  const d = el("div", "rg-legenda");
  for (const [cor, t] of [[RG_CALHA, "calha e outras"], [RG_TESTEMUNHO, "testemunho"], [RG_CORTE, "o limite que você escolheu"]]) {
    const s = el("span"), i = el("i");
    if (cor === RG_CORTE) i.className = "corte";
    else i.style.background = cor;
    s.append(i, t);
    d.appendChild(s);
  }
  return d;
}

function telaDesenho(cv, altura) {
  const w = cv.clientWidth, dpr = window.devicePixelRatio || 1;
  cv.width = w * dpr;
  cv.height = altura * dpr;
  cv.style.height = `${altura}px`;
  const g = cv.getContext("2d");
  g.scale(dpr, dpr);
  g.fillStyle = "#fff";
  g.fillRect(0, 0, w, altura);
  g.font = "12px Segoe UI, system-ui, sans-serif";
  return { g, w };
}

function dispersao(cv, pontos, { x, y, x0, x1, y0, y1, xs, ys, nomeX, nomeY, corte }) {
  if (!cv || !cv.clientWidth) return;
  const H = 320, E = 62, B = 38, T = 10, D = 14, { g, w } = telaDesenho(cv, H);
  const X = (v) => E + ((v - x0) / (x1 - x0)) * (w - E - D), Y = (v) => T + ((v - y0) / (y1 - y0)) * (H - T - B);
  g.strokeStyle = "#e6e4dd";
  g.fillStyle = "#5f6b73";
  g.textAlign = "center";
  for (const v of xs) { g.beginPath(); g.moveTo(X(v), T); g.lineTo(X(v), H - B); g.stroke(); g.fillText(numero(v, 0), X(v), H - B + 15); }
  g.fillText(nomeX, (E + w - D) / 2, H - 5);
  g.textAlign = "right";
  for (const v of ys) { g.beginPath(); g.moveTo(E, Y(v)); g.lineTo(w - D, Y(v)); g.stroke(); g.fillText(numero(v, 0), E - 6, Y(v) + 4); }
  g.save();
  g.translate(12, (H - B) / 2);
  g.rotate(-Math.PI / 2);
  g.textAlign = "center";
  g.fillText(nomeY, 0, 0);
  g.restore();
  g.save();
  g.beginPath();
  g.rect(E, T, w - E - D, H - T - B);
  g.clip();
  for (const te of [0, 1]) {                       // o testemunho por cima: são poucos e valem mais
    g.fillStyle = te ? RG_TESTEMUNHO : RG_CALHA;
    g.globalAlpha = te ? 0.95 : pontos.length > 800 ? 0.4 : 0.65;
    for (const p of pontos) if (p[2] === te) { g.beginPath(); g.arc(X(x(p)), Y(y(p)), te ? 3.4 : 2.3, 0, 7); g.fill(); }
  }
  g.restore();
  g.setLineDash([6, 4]);
  g.strokeStyle = RG_CORTE;
  g.lineWidth = 1.6;
  g.beginPath();
  g.moveTo(X(corte), T);
  g.lineTo(X(corte), H - B);
  g.stroke();
  g.setLineDash([]);
  cv.onmousemove = (ev) => {
    const r = cv.getBoundingClientRect(), mx = ((ev.clientX - r.left) * w) / r.width, my = ((ev.clientY - r.top) * H) / r.height;
    let perto = null, d = 12;                      // só quem está a até 12 pixels do mouse
    for (const p of pontos) { const q = Math.hypot(X(x(p)) - mx, Y(y(p)) - my); if (q < d) { d = q; perto = p; } }
    if (!perto) { esconderLeituraGq(); return; }
    lerAmostraEm(perto[0], perto[2] ? "testemunho" : "calha e outras",
      [["Prof.", numero(perto[1], 1), "m"], ["Tmax", numero(perto[3], 0), "°C"], ["IH", numero(perto[4], 0), "mg HC/g COT"]], "", ev);
  };
  cv.onmouseleave = esconderLeituraGq;
}

function escalaRedonda(max, partes = 5) {
  const p = Math.pow(10, Math.floor(Math.log10(max / partes))), passo = [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].map((m) => m * p).find((m) => m * partes >= max);
  return Array.from({ length: partes + 1 }, (_, i) => i * passo);
}

function desenharGraficosGeradora() {
  const f = rg.formacao;
  if (!f || !f.pontos.length) return;
  // a escala cobre 98% das amostras; o resto fica fora do desenho e o título do gráfico diz quantas são
  const tm = f.pontos.map((p) => p[3]).sort((a, b) => a - b), q = (k) => tm[Math.round(k * (tm.length - 1))];
  const x0 = Math.max(380, Math.min(400, Math.floor((q(0.01) - 5) / 20) * 20)), x1 = Math.max(480, Math.min(600, Math.ceil((q(0.99) + 5) / 20) * 20));
  const xs = [];
  for (let v = x0; v <= x1; v += x1 - x0 > 120 ? 40 : 20) xs.push(v);
  const profs = escalaRedonda(Math.max(...f.pontos.map((p) => p[1]), 100)), ihs = f.pontos.filter((p) => p[4] !== null);
  const alto = escalaRedonda(Math.max(600, ...ihs.map((p) => p[4])), 4);
  const fora = f.pontos.filter((p) => p[3] < x0 || p[3] > x1).length;
  const base = { x: (p) => p[3], x0, x1, xs, nomeX: `Tmax (°C)${fora ? ` · ${contar(fora, "amostra", "amostras")} fora do desenho` : ""}`, corte: f.cortes.tmax };
  dispersao($("rg-g-prof"), f.pontos, { ...base, y: (p) => p[1], y0: 0, y1: profs[profs.length - 1], ys: profs, nomeY: "Profundidade (m)" });
  dispersao($("rg-g-ih"), ihs, { ...base, y: (p) => p[4], y0: alto[alto.length - 1], y1: 0, ys: alto, nomeY: "IH (mg HC/g COT)" });
}

// ---------------------------------------------------------------- ler um poço
async function carregarPocosGeradora() {
  const bacia = rg.bacia, r = await chamar(null, "geradora_pocos", bacia);
  if (!r.ok || bacia !== rg.bacia) return;
  const lista = limpar($("rg-lista-pocos"));
  for (const p of r.pocos) { const o = new Option(`${contar(p.amostras, "amostra", "amostras")}`, p.poco); lista.appendChild(o); }
  const ids = new Set(r.pocos.map((p) => p.poco));
  if (!rg.poco || !ids.has(rg.poco.poco)) {
    const maior = r.pocos.reduce((a, b) => (b.amostras > a.amostras ? b : a));
    await abrirPocoGeradora(maior.poco);
  } else await abrirPocoGeradora(rg.poco.poco);
}

async function abrirPocoGeradora(nome) {
  if (!nome) return;
  const r = await chamar(null, "geradora_poco", nome);
  if (!r.ok) return;
  if (!r.poco) { status(`${nome} não tem geoquímica de rocha no projeto.`, "erro"); return; }
  rg.poco = r.poco;
  $("rg-poco").value = r.poco.poco;
  desenharPocoGeradora();
}

// Da ficha do poço ou de outra janela: abre a tela já no poço.
async function abrirGeradoraNoPoco(bacia, poco) {
  rg.bacia = bacia;
  rg.modo = "poco";
  rg.poco = { poco };
  await carregarGeradora();
}

function desenharPocoGeradora() {
  const p = rg.poco, box = limpar($("rg-poco-saida"));
  if (!p || !p.amostras) return;
  box.appendChild(el("h2", "", `${p.poco}: geoquímica por profundidade`));
  box.appendChild(el("p", "ajuda", `${contar(p.amostras.length, "amostra", "amostras")}${p.sem_formacao && p.topos ? `, ${numero(p.sem_formacao, 0)} sem formação` : ""}.`));
  if (!p.topos) {
    box.appendChild(el("p", "rg-aviso", "Este poço não tem topos no projeto. As medidas aparecem, mas o SIAPP não diz de que formação elas são."));
  }
  if (!p.amostras.length) return;
  const cv = document.createElement("canvas");
  cv.id = "rg-faixas";
  cv.className = "rg-grafico";
  cv.setAttribute("role", "img");
  cv.setAttribute("aria-label", "Formações, COT, IH e Tmax por profundidade");
  box.append(cv, legendaAmostras(), el("p", "ajuda", "Passe o mouse no desenho para ver os valores de cada amostra. Pontos claros no Tmax: o S2 é baixo e a medida é pouco confiável."));
  if (p.formacoes.length) box.appendChild(tabelaGeradora(p));
  desenharFaixasPoco();
}

// O valor do meio por formação de um poço e, embaixo, o que a pessoa já concluiu sobre elas.
function tabelaGeradora(p) {
  const box = el("div", "rg-medianas"), concluidas = p.formacoes.filter((f) => f.conclusao && f.conclusao.conclusao);
  const t = tabelaSimples(["Formação", "Amostras", "COT típico (%)", "IH típico", "Tmax típico (°C)"],
    p.formacoes.map((f) => [f.nome, numero(f.n, 0), rgNum(f.cot), numero(f.ih, 0), numero(f.tmax, 0)]), "tab-lista");
  for (const c of t.querySelectorAll("tr > :not(:first-child)")) c.classList.add("nr");
  box.appendChild(marcarOrigens(t, "geradora"));
  if (concluidas.length) {
    const q = el("p");
    q.append(comOrigem(el("strong", "", "A sua conclusão"), "rg.conclusao"),
      `: ${concluidas.map((f) => `${f.nome}, ${p.conclusoes[f.conclusao.conclusao].toLowerCase()}`).join("; ")}.`);
    box.appendChild(q);
  }
  return box;
}

const RG_CORES_COLUNA = ["#cfe0c3", "#f1dfa9", "#f3c7a5", "#bcd6e6", "#d9c8e6", "#e8b8b8", "#b9d9cf", "#e0d3bd"];
// As três faixas: o que mostram, a escala e quando a medida vale menos.
function faixasGeoquimica(p) {
  const maior = (k, min) => Math.max(min, ...p.amostras.map((a) => a[k] || 0));
  return [{ nome: "COT (%)", k: "cot", min: 0, max: Math.ceil(Math.min(maior("cot", 4), 20)), corte: p.cortes.cot },
    { nome: "IH", k: "ih", min: 0, max: Math.ceil(maior("ih", 600) / 300) * 300 },
    { nome: "Tmax (°C)", k: "tmax", min: 400, max: 480, corte: p.cortes.tmax, vale: "tmax_vale" }];
}

function desenharFaixaGq(g, x, largura, f, amostras, yDe, y0, y1) {
  const X = (v) => x + ((Math.max(f.min, Math.min(f.max, v)) - f.min) / (f.max - f.min)) * largura;
  for (const te of [false, true]) {
    g.fillStyle = te ? RG_TESTEMUNHO : RG_CALHA;
    for (const a of amostras) {
      if (a.testemunho !== te || a[f.k] === null) continue;
      const y = yDe(a.z);
      if (y < y0 - 3 || y > y1 + 3) continue;
      g.globalAlpha = f.vale && !a[f.vale] ? 0.22 : 0.85;
      g.beginPath();
      g.arc(X(a[f.k]), y, 2.6, 0, 7);
      g.fill();
    }
  }
  g.globalAlpha = 1;
  if (f.corte !== undefined && f.corte >= f.min && f.corte <= f.max) {
    g.setLineDash([6, 4]);
    g.strokeStyle = RG_CORTE;
    g.lineWidth = 1.5;
    g.beginPath(); g.moveTo(X(f.corte), y0); g.lineTo(X(f.corte), y1); g.stroke();
    g.setLineDash([]);
  }
}

// O cartão que segue o mouse nos gráficos, igual ao de Perfis. `linhas`: [nome, valor, unidade].
function lerAmostraEm(titulo, sub, linhas, nota, ev) {
  let c = $("rg-leitura");
  if (!c) { c = el("div", "pf-leitura"); c.id = "rg-leitura"; document.body.appendChild(c); }
  limpar(c);
  const cab = el("div", "pf-leit-cab"), grade = el("div", "pf-leit-grade rg-leit-grade");
  cab.append(el("strong", "", titulo), el("span", "", sub));
  for (const [nome, valor, un] of linhas) grade.append(el("span", "pf-leit-mnem", nome), el("span", "pf-leit-valor", valor), el("span", "pf-leit-un", un));
  c.append(cab, grade);
  if (nota) c.appendChild(el("div", "pf-leit-un", nota));
  c.hidden = false;
  posicionarCartao(c, ev.clientX, ev.clientY);
}

function esconderLeituraGq() { if ($("rg-leitura")) $("rg-leitura").hidden = true; }

// Uma amostra de um poço, na tela Rocha geradora e em Perfis.
function lerAmostra(a, ev) {
  if (!a) { esconderLeituraGq(); return; }
  lerAmostraEm(`${numero(a.z, 1)} m`, `${a.formacao || "sem formação"} · ${a.tipo.replace(" (Rocha)", "").toLowerCase()}`,
    [["COT", rgNum(a.cot), "%"], ["S2", rgNum(a.s2), "mg/g"], ["IH", numero(a.ih, 0), "mg HC/g COT"], ["Tmax", numero(a.tmax, 0), "°C"]],
    a.tmax !== null && !a.tmax_vale ? "S2 baixo: Tmax pouco confiável" : "", ev);
}

function amostraPerto(amostras, z) {
  return amostras.reduce((m, a) => (!m || Math.abs(a.z - z) < Math.abs(m.z - z) ? a : m), null);
}

function desenharFaixasPoco() {
  const cv = $("rg-faixas"), p = rg.poco;
  if (!cv || !cv.clientWidth) return;
  const H = 720, T = 44, { g, w } = telaDesenho(cv, H), grade = [];
  const fundo = Math.max(...p.amostras.map((a) => a.z), ...p.coluna.map((u) => u.base), 100) * 1.01, passo = passoGrade(fundo);
  const y = (z) => T + (z / fundo) * (H - T - 6);
  for (let z = 0; z <= fundo; z += passo) grade.push(z);
  g.textAlign = "right";
  g.fillStyle = "#5f6b73";
  for (const z of grade) g.fillText(numero(z, 0), 46, y(z) + 4);
  const xc = 54, lc = Math.min(180, w * 0.25), nomes = [...new Set(p.coluna.map((u) => u.chave))];
  g.textAlign = "left";
  g.fillStyle = "#1c2227";
  g.fillText("Formação", xc, 16);
  let livre = -99;
  for (const u of p.coluna) {
    const a = y(u.topo), h = y(u.base) - a;
    g.fillStyle = RG_CORES_COLUNA[nomes.indexOf(u.chave) % RG_CORES_COLUNA.length];
    g.fillRect(xc, a, lc, h);
    g.strokeStyle = "#8a8f94";
    g.lineWidth = 0.7;
    g.strokeRect(xc, a, lc, h);
    if (h >= 13 && a + h / 2 - livre > 13) { g.fillStyle = "#1c2227"; g.fillText(u.nome, xc + 6, a + h / 2 + 4, lc - 10); livre = a + h / 2; }
  }
  if (!p.coluna.length) { g.fillStyle = "#5f6b73"; g.fillText("sem topos", xc + 6, T + 18); }
  const larg = (w - xc - lc - 30) / 3;
  faixasGeoquimica(p).forEach((f, i) => {
    const x = xc + lc + 10 + i * (larg + 8);
    g.strokeStyle = "#e6e4dd";
    g.lineWidth = 1;
    g.strokeRect(x, T, larg, H - T - 6);
    for (const z of grade) { g.beginPath(); g.moveTo(x, y(z)); g.lineTo(x + larg, y(z)); g.stroke(); }
    g.fillStyle = "#1c2227";
    g.textAlign = "left";
    g.fillText(f.nome, x, 16);
    g.fillStyle = "#5f6b73";
    g.fillText(numero(f.min, 0), x, 36);
    g.textAlign = "right";
    g.fillText(numero(f.max, 0), x + larg, 36);
    desenharFaixaGq(g, x, larg, f, p.amostras, y, T, H - 6);
  });
  cv.onmousemove = (ev) => {
    const caixa = cv.getBoundingClientRect(), a = amostraPerto(p.amostras, (((ev.clientY - caixa.top) * (H / caixa.height) - T) / (H - T - 6)) * fundo);
    lerAmostra(a, ev);
  };
  cv.onmouseleave = esconderLeituraGq;
}

// ---------------------------------------------------------------- 3 Perfis: as mesmas faixas ao lado das curvas
const gqPerfil = { poco: null, dados: null };
async function carregarGeoquimicaPerfil() {
  const poco = pf.poco;
  gqPerfil.poco = poco;
  gqPerfil.dados = null;
  $("pf-geo-caixa").hidden = true;
  if (!poco) return;
  const r = await chamar(null, "geradora_poco", poco);
  if (!r.ok || pf.poco !== poco || !r.poco || !r.poco.amostras.length) return;
  gqPerfil.dados = r.poco;
  const n = r.poco.amostras.filter((a) => a.z >= pf.limites[0] && a.z <= pf.limites[1]).length;
  $("pf-geo-caixa").hidden = false;
  $("pf-geo-texto").textContent = `Mostrar a geoquímica da rocha (COT, IH e Tmax): ${contar(n, "amostra", "amostras")} neste intervalo`;
  if ($("pf-geo").checked && pf.dados) desenharTrilhas();
}

// Chamada por desenharTrilhas (perfis.js): põe as faixas no fim das trilhas e devolve [canvas, faixa] para desenhar depois.
function trilhasGeoquimica(box) {
  const p = gqPerfil.dados;
  if (!p || gqPerfil.poco !== pf.poco || !$("pf-geo").checked) return [];
  return faixasGeoquimica(p).map((f) => {
    const div = el("div", "pf-trilha pf-trilha-geo"), cab = el("div", "pf-cab-trilha"), leg = el("div", "pf-legenda"), esc = el("div", "pf-escala");
    leg.style.color = RG_CALHA;
    leg.style.borderBottom = `2px solid ${RG_CALHA}`;
    esc.append(el("span", "", numero(f.min, 0)), el("span", "", numero(f.max, 0)));
    leg.append(el("strong", "", f.nome), esc);
    comOrigem(leg, "rg.medida", { foco: false });
    cab.appendChild(leg);
    const cv = document.createElement("canvas");
    div.append(cab, cv);
    box.appendChild(div);
    return [cv, f];
  });
}

function desenharTrilhasGeoquimica(telas, yDe, grade) {
  const dpr = window.devicePixelRatio || 1;
  for (const [cv, f] of telas) {
    const w = cv.parentElement.clientWidth, g = cv.getContext("2d");
    cv.width = w * dpr; cv.height = ALTURA_TRILHAS * dpr;
    cv.style.width = `${w}px`; cv.style.height = `${ALTURA_TRILHAS}px`;
    g.scale(dpr, dpr);
    g.fillStyle = "#fff"; g.fillRect(0, 0, w, ALTURA_TRILHAS);
    g.strokeStyle = "#e6e4dd";
    for (let z = Math.ceil(pf.topo / grade) * grade; z <= pf.base; z += grade) {
      const y = Math.round(yDe(z)) + 0.5;
      g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke();
    }
    desenharFatosNaTrilha(g, w, yDe);
    desenharFaixaGq(g, 0, w, f, gqPerfil.dados.amostras, yDe, 0, ALTURA_TRILHAS);
    cv.addEventListener("mousemove", (ev) => {
      const a = amostraPerto(gqPerfil.dados.amostras, pf.topo + (ev.offsetY / ALTURA_TRILHAS) * (pf.base - pf.topo));
      lerAmostra(a && a.z >= pf.topo && a.z <= pf.base ? a : null, ev);
    });
    cv.addEventListener("mouseleave", esconderLeituraGq);
  }
}

// ---------------------------------------------------------------- ficha do poço
function secaoGeradoraFicha(secoes, p) {
  if (!p) return;
  const corpo = secaoFicha(secoes, "fi-s-geradora", "Geoquímica da rocha", contar(p.n, "amostra", "amostras"));
  if (p.formacoes.length) corpo.appendChild(tabelaGeradora(p));
  else corpo.appendChild(el("p", "ajuda", p.topos ? "Nenhuma amostra caiu numa formação deste poço." : "Este poço não tem topos no projeto: o SIAPP não sabe a formação das amostras."));
  const b = el("button", "btn secundario pequeno", "Ver por profundidade");
  b.type = "button";
  b.onclick = () => irPara("geradora", "abrirGeradoraNoPoco", p.bacia, p.poco);
  corpo.appendChild(b);
}

// ---------------------------------------------------------------- 4 Mapa
function tirarGeradoraDoMapa() {
  rg.mapa = null;
  if (sig.camadas[RG_ID]) mapa.removeLayer(sig.camadas[RG_ID]);
  delete sig.camadas[RG_ID];
  delete sig.faixas[RG_ID];
  limpar($("rgm-resultado"));
  $("rgm-tirar").hidden = true;
  $("rgm-mostrar").textContent = "Mostrar no mapa";
}

// As escolhas do Mapa: as bacias com geoquímica e as formações da escolhida.
async function prepararMapaGeradora() {
  if (!projetoAberto) return;
  const r = await chamar(null, "geradora_bacias");
  if (!r.ok) return;
  rg.info = r;
  const tem = r.no_projeto.length > 0, s = $("rgm-bacia"), antes = s.value;
  $("rgm-form").hidden = !tem;
  $("rgm-falta").hidden = tem;
  if (!tem) return;
  preencherOpcoes("rgm-medida", r.medidas);
  limpar(s);
  for (const b of r.no_projeto) s.appendChild(new Option(b.bacia, b.bacia));
  s.value = r.no_projeto.some((b) => b.bacia === antes) ? antes : temGeradora(r.atual) ? r.atual : r.no_projeto[0].bacia;
  await listarFormacoesDoMapa();
}

async function listarFormacoesDoMapa() {
  const bacia = $("rgm-bacia").value, s = $("rgm-formacao"), antes = s.value;
  const r = await chamar(null, "geradora_formacoes", bacia);
  if (!r.ok || bacia !== $("rgm-bacia").value) return;
  limpar(s);
  for (const f of r.tabela.formacoes) s.appendChild(new Option(`${f.nome} (${contar(f.pocos, "poço", "poços")})`, f.chave));
  if (r.tabela.formacoes.some((f) => f.chave === antes)) s.value = antes;
}

async function mostrarGeradoraNoMapa(bacia, chave) {
  await prepararMapaGeradora();
  $("rgm-bacia").value = bacia;
  await listarFormacoesDoMapa();
  $("rgm-formacao").value = chave;
  await colorirPelaGeradora(true);
}

function refazerMapaGeradora() {
  if (rg.mapa && sig.camadas[RG_ID]) colorirPelaGeradora(false);
}

async function colorirPelaGeradora(enquadrar) {
  if (!mapa) { status("Abra o projeto primeiro (Início).", "erro"); return; }
  if (!$("rgm-formacao").value) { status("Nenhuma formação com amostras nesta bacia.", "erro"); return; }
  const r = await chamar($("rgm-mostrar"), "geradora_mapa", $("rgm-bacia").value, $("rgm-formacao").value, $("rgm-medida").value, $("rgm-minimo").value.trim());
  if (!r.ok) return;
  tirarGeradoraDoMapa();
  rg.mapa = r.mapa;
  desenharGeradoraNoMapa(enquadrar);
}

function popupGeradora(w) {
  const m = rg.mapa, d = el("div", "tg-popup");
  d.appendChild(el("strong", "", w.poco));
  const linhas = [["Formação", m.nome], ["Amostras", numero(w.n, 0)], ["COT típico (%)", rgNum(w.cot)], ["COT das 10% mais ricas (%)", rgNum(w.rico)],
    ["IH típico", numero(w.ih, 0)], ["Tmax típico (°C)", numero(w.tmax, 0)]];
  if (w.n_tm) linhas.push(["Já esquentaram", `${numero(w.tm, 0)}% de ${numero(w.n_tm, 0)}`]);
  d.appendChild(marcarOrigens(tabelaPares(linhas), "geradora"));
  if (w.valor === null) d.appendChild(el("p", "ajuda", `Só ${contar(w.medidas, "medida", "medidas")}: menos que o seu mínimo, por isso não tem cor.`));
  const b = el("button", "btn secundario pequeno", "Abrir a ficha");
  b.type = "button";
  b.onclick = () => abrirFicha(w.poco);
  d.appendChild(b);
  return d;
}

function desenharGeradoraNoMapa(enquadrar) {
  const m = rg.mapa, box = limpar($("rgm-resultado")), com = m.pocos.filter((w) => w.valor !== null), sem = m.pocos.length - com.length;
  if (!m.pocos.length) { box.appendChild(el("p", "ajuda", "Nenhum poço com coordenadas tem amostra desta formação.")); return; }
  Object.assign(ESTILO_CAMADA, { [RG_ID]: { cor: CORES_FAIXA[4], raio: 6, valor: "valor", unidade: m.unidade } });
  const camada = L.geoJSON({ type: "FeatureCollection", features: m.pocos.map((w) => ({
    type: "Feature", properties: w, geometry: { type: "Point", coordinates: [w.lon, w.lat] } })) }, {
    pointToLayer: (x, ll) => (x.properties.valor === null ? L.circleMarker(ll, { radius: 4, color: "#5f6b73", weight: 1.4, fillColor: "#999", fillOpacity: 0 })
      : L.circleMarker(ll, { radius: 7, color: "#1c2227", weight: 1, fillColor: "#999", fillOpacity: 0.95 })),
    onEachFeature: (x, l) => l.bindPopup(() => popupGeradora(x.properties), { minWidth: 250 }),
  });
  sig.camadas[RG_ID] = camada.addTo(mapa);
  if (com.length) { sig.faixas[RG_ID] = { lim: null }; recolorirFaixas(); }
  $("mapa-vazio").hidden = true;
  $("rgm-mostrar").textContent = "Atualizar";
  $("rgm-tirar").hidden = false;
  if (enquadrar) mapa.fitBounds(camada.getBounds().pad(0.1), { animate: false, maxZoom: 12 });
  box.appendChild(el("p", "", `${m.nome}: ${m.rotulo.toLowerCase().replace("cot", "COT").replace("ih", "IH").replace("tmax", "Tmax")}.`));
  if (m.conclusao && m.conclusao.conclusao) box.appendChild(comOrigem(el("p", "", `Sua conclusão: ${rg.info.conclusoes[m.conclusao.conclusao].toLowerCase()}.`), "rg.conclusao"));
  if (com.length) box.appendChild(legendaFaixas(RG_ID));
  const partes = [`${contar(com.length, "poço", "poços")} com cor.`];
  if (sem) partes.push(`${numero(sem, 0)} sem cor, só com o contorno: têm menos de ${m.minimo} medidas.`);
  if (m.sem_lugar) partes.push(`${numero(m.sem_lugar, 0)} sem coordenadas no cadastro.`);
  box.appendChild(el("p", "ajuda", `${partes.join(" ")} O SIAPP não pinta entre os poços.`));
  status(`${m.nome}: ${contar(com.length, "poço", "poços")} no mapa.`, "ok");
}

function esquecerGeradora() {              // outro projeto
  if (rg.mapa) tirarGeradoraDoMapa();
  Object.assign(rg, { info: null, bacia: "", tabela: null, chave: "", formacao: null, poco: null });
}

function redesenharGeradora() {
  if (visivel($("rg-formacoes"))) desenharGraficosGeradora();
  else if (visivel($("rg-poco-painel"))) desenharFaixasPoco();
}

function ligarGeradora() {
  ligar("rg-bacia", "onchange", () => { rg.bacia = $("rg-bacia").value; rg.chave = ""; $("rg-busca").value = ""; abrirBaciaGeradora(); });
  ligar("rg-baixar", "onclick", baixarGeradora);
  for (const [id, titulo, vem] of [["rg-cot", "COT: quanta matéria orgânica", "COT é o carbono orgânico da rocha, em porcentagem do peso."],
    ["rg-tmax", "Tmax: quanto a rocha já esquentou", "Tmax é a temperatura, no laboratório, em que a amostra mais solta petróleo. Sobe com o calor que a rocha já sofreu."],
    ["rg-s2", "S2: o petróleo que ainda pode sair", "Com pouco S2, o laboratório não mede bem o Tmax. Abaixo deste valor, o Tmax da amostra não entra na conta."]]) {
    comOrigem($(id).closest("label").querySelector("span"), "rg.corte", { foco: false, titulo, vem });
  }
  for (const id of ["rg-cot", "rg-tmax", "rg-s2", "rg-tipo"]) ligar(id, "onchange", () => mudarCortesGeradora());
  ligar("rg-sugeridos", "onclick", () => mudarCortesGeradora(true));
  for (const b of document.querySelectorAll("#rg-modos button")) b.onclick = () => mostrarModoGeradora(b.dataset.rgModo);
  ligar("rg-poucos", "onchange", () => { rg.poucos = $("rg-poucos").checked; desenharFormacoes(); });
  ligar("rg-busca", "oninput", () => rg.tabela && desenharTabelaFormacoes());
  ligar("rg-poco", "onchange", () => abrirPocoGeradora($("rg-poco").value.trim()));
  ligar("rg-exportar-csv", "onclick", async () => {
    const r = await chamar($("rg-exportar-csv"), "geradora_exportar", rg.bacia);
    if (r.ok) status(`Tabelas exportadas: ${r.arquivos.join(" e ")}.`, "ok");
  });
  ligar("rgm-bacia", "onchange", listarFormacoesDoMapa);
  ligar("rgm-mostrar", "onclick", () => colorirPelaGeradora(true));
  ligar("rgm-tirar", "onclick", tirarGeradoraDoMapa);
  ligar("rgm-ir", "onclick", () => irPara("geradora"));
  ligar("pf-geo", "onchange", () => pf.dados && desenharTrilhas());
  window.addEventListener("resize", redesenharGeradora);
}
