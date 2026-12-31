// SIAPP — CO₂ e hidrogênio (motor/armazenamento.py): comparar as formações da bacia para guardar CO₂ ou hidrogênio, critério por critério.
// A tela conta o que está a favor, o que pede atenção e o que falta; quem conclui é a pessoa.
"use strict";

// o cartão de origem de cada medida
const AR_FICHAS = { prof: "ar.prof", res: "ar.res", selo: "ar.selo", phi: "ar.phi", k: "ar.k", sal: "ar.sal", p: "ar.p", gp: "ar.gp", t: "ar.t",
  rocha: "ar.rocha", estado: "ar.estado" };
const ar = { info: null, bacia: "", tabela: null, curva: null, chave: "", formacao: null, todas: false, vez: 0 };
const AR_CO2 = "#2a62b8", AR_H2 = "#1e7b45";                    // sobre papel branco, nos dois temas

const arMedida = (f, k) => f.medidas[k];
const arTexto = (x, casas = 0) => (x ? numero(x.v, casas) : "—");

// ---------------------------------------------------------------- bacia
async function carregarArmazenamento() {
  if (!projetoAberto) return;
  await carregarOrigens();                                      // os selos da tabela de critérios
  const r = await chamar(null, "armaz_bacias");
  if (!r.ok) return;
  ar.info = r;
  const tem = new Set(r.bacias.map((b) => b.bacia));
  if (!tem.has(ar.bacia)) ar.bacia = tem.has(r.atual) ? r.atual : r.bacias.length ? r.bacias.reduce((a, b) => (b.pocos > a.pocos ? b : a)).bacia : "";
  const s = limpar($("ar-bacia"));
  if (!r.bacias.length) s.appendChild(new Option("Nenhuma bacia com topos", ""));
  for (const b of r.bacias) s.appendChild(new Option(`${b.bacia} (${contar(b.pocos, "poço", "poços")})`, b.bacia));
  s.value = ar.bacia;
  s.disabled = !r.bacias.length;
  await abrirBaciaArmaz();
}

async function abrirBaciaArmaz() {
  const vez = ++ar.vez, tem = Boolean(ar.bacia);
  $("ar-vazio").hidden = tem;
  $("ar-exportar").hidden = $("ar-ler").hidden = !tem;
  if (!tem) { ar.tabela = null; $("ar-corpo").hidden = true; return; }
  const r = await chamar(null, "armaz_formacoes", ar.bacia);
  if (!r.ok || vez !== ar.vez) return;
  ar.tabela = r.tabela;
  ar.curva = r.curva;
  $("ar-corpo").hidden = false;
  const vistas = r.tabela.formacoes, boas = vistas.filter((f) => !f.poucos && !f.sem_reservatorio);
  if (!vistas.some((f) => f.chave === ar.chave)) ar.chave = ((boas.length ? boas : vistas)[0] || {}).chave || "";
  desenharFormacoesArmaz();
  desenharLimitesArmaz();
  if (ar.chave) await carregarDetalheArmaz(); else limpar($("ar-detalhe"));
}

// ---------------------------------------------------------------- a tabela das formações
function celulaMedidaArmaz(f, k, casas) {
  const x = arMedida(f, k), td = el("td", "nr", arTexto(x, casas));
  if (!x) { td.dataset.valor = ""; return td; }
  td.dataset.valor = String(x.v);
  if (x.origem === "informado" || x.origem === "aproximado") td.append(" ", el("small", "", x.origem === "informado" ? "seu valor" : "aproximado"));
  return comOrigem(td, AR_FICHAS[k], origemMedidaArmaz(x));
}

function origemMedidaArmaz(x) {
  const partes = [x.fonte];
  if (x.pocos) partes.push(`${contar(x.pocos, "poço", "poços")}${x.n > x.pocos ? `, ${contar(x.n, "medida", "medidas")}` : ""}.`);
  if (x.faixa) partes.push(`Em 80% dos poços fica entre ${numero(x.faixa[0], 1)} e ${numero(x.faixa[1], 1)}.`);
  return { origem: x.origem, vem: partes.join(" ") };
}

function celulaUsoArmaz(f, uso) {
  const u = f.usos[uso], total = u.itens.length, td = el("td", "nr", `${u.favor} de ${total}`), resto = [];
  if (u.atencao) resto.push(`${u.atencao} de atenção`);
  if (u.sem) resto.push(`${u.sem} sem dado`);
  td.dataset.valor = String(u.favor);
  for (const r of resto) td.append(" ", el("small", "ar-linha", r));
  return td;
}

function conclusaoArmaz(c) {
  const td = el("td");
  const partes = c ? Object.entries(ar.info.usos).filter(([u]) => c[u]).map(([u, nome]) => [`${nome}: ${ar.info.conclusoes[c[u]].toLowerCase()}`, c[u]]) : [];
  if (!partes.length) td.textContent = c && c.nota ? "Só anotação" : "—";
  for (const [t, k] of partes) td.append(el("span", `rg-etiqueta ar-c-${k}`, t), " ");
  return td;
}

function desenharFormacoesArmaz() {
  const t = ar.tabela, box = limpar($("ar-tabela")), recolhidas = t.formacoes.filter((f) => f.poucos || f.sem_reservatorio);
  const ha = recolhidas.length && recolhidas.length < t.formacoes.length;
  $("ar-titulo").textContent = `Formações da bacia: ${t.bacia}`;
  $("ar-todas-caixa").hidden = !ha;
  $("ar-todas-texto").textContent = `Mostrar também ${contar(recolhidas.length, "formação", "formações")} com menos de 3 poços ou menos de 10 m de reservatório`;
  const lista = ar.todas || !ha ? t.formacoes : t.formacoes.filter((f) => !recolhidas.includes(f) || f.chave === ar.chave);
  const tab = el("table", "tabela ar-linhas"), cab = el("tr");
  tab.dataset.tlChave = "armazenamento";
  for (const h of ["Formação", "Poços", "Topo (m)", "Reservatório (m)", "Selo (m)", "Porosidade (%)", "Permeabilidade (mD)", "CO₂: a favor", "Hidrogênio: a favor", "A sua conclusão"]) cab.appendChild(el("th", "", h));
  tab.appendChild(cab);
  for (const f of lista) {
    const tr = el("tr", f.chave === ar.chave ? "ativa" : ""), nome = el("td"), b = el("button", "link", f.nome);
    tr.dataset.chave = f.chave;
    b.type = "button";
    b.setAttribute("aria-pressed", String(f.chave === ar.chave));
    nome.appendChild(b);
    tr.onclick = () => escolherFormacaoArmaz(f.chave);
    tr.append(nome, el("td", "nr", numero(f.pocos, 0)), celulaMedidaArmaz(f, "prof", 0), celulaMedidaArmaz(f, "res", 0), celulaMedidaArmaz(f, "selo", 0),
      celulaMedidaArmaz(f, "phi", 1), celulaMedidaArmaz(f, "k", 0), celulaUsoArmaz(f, "co2"), celulaUsoArmaz(f, "h2"), conclusaoArmaz(f.conclusao));
    tab.appendChild(tr);
  }
  box.appendChild(marcarOrigens(tab, "armazenamento", { foco: false }));
  $("ar-conta").textContent = `${contar(lista.length, "formação", "formações")}, da mais nova, em cima, para a mais antiga.`;
}

function escolherFormacaoArmaz(chave) {
  ar.chave = chave;
  for (const tr of document.querySelectorAll("#ar-tabela tr[data-chave]")) {
    const a = tr.dataset.chave === chave;
    tr.classList.toggle("ativa", a);
    tr.querySelector("button").setAttribute("aria-pressed", String(a));
  }
  carregarDetalheArmaz(true);
}

// ---------------------------------------------------------------- uma formação
async function carregarDetalheArmaz(rolar = false) {
  const bacia = ar.bacia, chave = ar.chave, r = await chamar(null, "armaz_detalhe", bacia, chave);
  if (!r.ok || bacia !== ar.bacia || chave !== ar.chave) return;
  ar.formacao = r.formacao;
  desenharDetalheArmaz();
  if (rolar) $("ar-detalhe").scrollIntoView({ block: "nearest" });
}

// "a favor de 1.000 a 2.500; atenção abaixo de 800 ou acima de 2.500"
function fraseLimiteArmaz([a, b, c, d]) {
  const n = (v) => numero(v, 1), favor = b !== null && c !== null ? `a favor de ${n(b)} a ${n(c)}` : b !== null ? `a favor a partir de ${n(b)}` : c !== null ? `a favor até ${n(c)}` : "";
  const ruim = [a !== null && `abaixo de ${n(a)}`, d !== null && `acima de ${n(d)}`].filter(Boolean).join(" ou ");
  return [favor, ruim && `atenção ${ruim}`].filter(Boolean).join("; ");
}

function celulaSituacaoArmaz(f, uso, k) {
  const td = el("td"), i = f.usos[uso].itens.find((x) => x.medida === k);
  if (!i) { td.appendChild(el("span", "ajuda", "não entra")); return td; }
  const s = ar.info.situacoes[i.situacao], lim = ar.tabela.limites[uso][k];
  td.appendChild(el("span", `ar-sit ar-${i.situacao}`, s[0].toUpperCase() + s.slice(1)));
  td.appendChild(el("small", "", lim ? fraseLimiteArmaz(lim) : k === "estado" ? "a favor se supercrítico; atenção se gasoso" : "a favor se arenito; atenção se carbonato"));
  if (ar.info.porque[`${uso}.${k}`]) td.title = ar.info.porque[`${uso}.${k}`];
  return td;
}

function tabelaCriteriosArmaz(f) {
  const tab = el("table", "tabela ar-criterios"), cab = el("tr");
  tab.dataset.tlOrdem = tab.dataset.tlBusca = "nao";
  for (const h of ["Critério", "Nesta formação", "Para CO₂", "Para hidrogênio"]) cab.appendChild(el("th", "", h));
  tab.appendChild(cab);
  const linha = (k, nome, valor, x, extra) => {
    const tr = el("tr"), td = el("td");
    tr.dataset.medida = k;
    td.append(comOrigem(el("span", "ar-valor", valor), AR_FICHAS[k], extra || {}));
    if (x) td.append(" ", seloOrigem(x.origem, x.origem === "calculado" && (k === "p" || k === "t")));
    if (x && x.pocos) td.append(el("small", "", `em ${contar(x.pocos, "poço", "poços")}`));
    tr.append(el("td", "", nome), td, celulaSituacaoArmaz(f, "co2", k), celulaSituacaoArmaz(f, "h2", k));
    tab.appendChild(tr);
  };
  for (const [k, [nome, un, casas]] of Object.entries(ar.info.medidas)) {
    const x = arMedida(f, k);
    if (k === "gp" && !x) { linha(k, nome, "Sem pressão medida", null, { origem: "calculado" }); continue; }
    linha(k, nome, x ? `${numero(x.v, casas)} ${un}` : "Sem dado no projeto", x, x ? origemMedidaArmaz(x) : {});
  }
  linha("rocha", "Rocha do reservatório", f.rocha ? `${f.pct_arenito >= 50 ? "Arenito" : f.rocha === "dolomito" ? "Dolomito" : "Calcário"} (${numero(Math.max(f.pct_arenito, 100 - f.pct_arenito), 0)}% dos metros)` : "Sem dado no projeto", null);
  linha("estado", "Como o CO₂ fica", f.estado ? ar.info.estados[f.estado][0].toUpperCase() + ar.info.estados[f.estado].slice(1) : "Falta a temperatura", null);
  return tab;
}

function frasesArmaz(f) {
  const itens = [], m = f.medidas, c = f.capacidade, item = (texto, ficha, extra) => itens.push(ficha ? comOrigem(el("span", "", texto), ficha, extra) : el("span", "", texto));
  if (m.prof.pocos) item(`Em ${numero(f.na_profundidade, 0)} de ${contar(f.pocos, "poço", "poços")}, o topo está numa profundidade que não pede atenção para CO₂.`);
  if (f.estado) {
    item(`No topo da formação, o CO₂ teria ${numero(f.densidade.co2, 0)} kg/m³ e o hidrogênio, ${numero(f.densidade.h2, 1)} kg/m³.`, "ar.densidade");
    item(`Cada metro cúbico de poro cheio de hidrogênio guardaria ${numero(f.energia_h2, 0)} kWh.`, "ar.energia");
  }
  if (c.mt_km2) {
    item(`Onde o reservatório existe, caberiam perto de ${numero(c.mt_km2[1], 2)} milhões de toneladas de CO₂ por km² (de ${numero(c.mt_km2[0], 2)} a ${numero(c.mt_km2[2], 2)}).`, "ar.capacidade");
    for (const a of c.avisos) item(a);
  } else item(c.motivo || `Para estimar quanto CO₂ cabe, falta: ${c.falta.join(", ")}.`);
  return itens;
}

function desenharDetalheArmaz() {
  const f = ar.formacao, box = limpar($("ar-detalhe"));
  box.appendChild(el("h2", "", f.nome));
  box.appendChild(el("p", "ajuda", `${contar(f.pocos, "poço tem", "poços têm")} o topo desta formação; ${numero(f.atravessada, 0)} ${f.atravessada === 1 ? "chega" : "chegam"} à base dela.`));
  const rolo = el("div", "tl-rolo ar-inteira");
  rolo.appendChild(tabelaCriteriosArmaz(f));
  box.append(rolo, el("p", "ajuda", "Falhas, fechamento da estrutura, poços antigos mal abandonados, micróbios e reação com os minerais não entram nesta tabela. Eles também decidem."));
  const dois = el("div", "rg-dois rg-fim"), nums = el("div"), ul = el("ul");
  for (const x of frasesArmaz(f)) { const li = el("li"); li.appendChild(x); ul.appendChild(li); }
  nums.append(el("h3", "", "O que os números mostram"), ul);
  if (ar.curva) nums.appendChild(caixaCurvaArmaz());
  const linha = el("div", "linha");
  linha.appendChild(botaoMemorial("armaz", { bacia: ar.bacia, chave: f.chave }));
  nums.appendChild(linha);
  const lado = el("div");
  lado.append(caixaConclusaoArmaz(f), caixaValoresArmaz(f));
  dois.append(nums, lado);
  box.append(dois, pocosArmaz(f));
  desenharCurvaArmaz();
}

function caixaConclusaoArmaz(f) {
  const d = el("div"), atual = f.conclusao || {}, nota = el("textarea"), selects = {};
  d.append(comOrigem(el("h3", "", "A sua conclusão"), "ar.conclusao"), el("p", "ajuda", "O SIAPP não decide. Poucos critérios a favor podem ser só falta de dado."));
  for (const [u, nome] of Object.entries(ar.info.usos)) {
    const l = el("label", "ar-campo", `Para ${u === "co2" ? nome : nome.toLowerCase()}`), s = el("select");
    s.id = `ar-conclusao-${u}`;
    s.appendChild(new Option("Ainda não decidi", ""));
    for (const [k, v] of Object.entries(ar.info.conclusoes)) s.appendChild(new Option(v, k));
    s.value = atual[u] || "";
    selects[u] = s;
    l.appendChild(s);
    d.appendChild(l);
  }
  nota.id = "ar-nota";
  nota.rows = 3;
  nota.maxLength = 2000;
  nota.placeholder = "Por quê? (opcional)";
  nota.setAttribute("aria-label", "Por quê");
  nota.value = atual.nota || "";
  const salvar = el("button", "btn", "Guardar a conclusão"), linha = el("div", "linha");
  salvar.type = "button";
  salvar.id = "ar-guardar";
  salvar.onclick = async () => {
    const r = await chamar(salvar, "armaz_concluir", ar.bacia, f.chave, selects.co2.value, selects.h2.value, nota.value);
    if (!r.ok) return;
    status(r.conclusao ? `Conclusão sobre ${f.nome} guardada.` : `${f.nome} ficou sem conclusão.`, "ok");
    abrirBaciaArmaz();
  };
  linha.appendChild(salvar);
  d.append(nota, el("p", "ajuda", atual.quando ? `Guardada em ${dataCurta(atual.quando)}${atual.autor ? ` por ${atual.autor}` : ""}.` : ""), linha);
  return d;
}

// Quem sabe um valor melhor que o do projeto escreve aqui; vazio volta ao que foi lido.
function caixaValoresArmaz(f) {
  const d = el("details", "ar-valores"), grade = el("div", "filtros"), campos = {}, meus = Object.keys(f.informados).length;
  d.id = "ar-valores";
  d.open = meus > 0;
  d.append(el("summary", "", meus ? `Os seus valores (${meus})` : "Usar os seus valores"),
    el("p", "ajuda", "Se você tem um valor melhor que o do projeto, escreva aqui. Ele vale só para esta formação. Vazio volta ao que o projeto tem."), grade);
  for (const k of ar.info.informaveis) {
    const [nome, un, casas] = ar.info.medidas[k], l = el("label"), i = el("input"), lido = f.lidas[k];
    i.type = "text";
    i.inputMode = "decimal";
    i.id = `ar-v-${k}`;
    i.value = f.informados[k] === undefined ? "" : numero(f.informados[k], 3);
    i.placeholder = lido ? `${numero(lido.v, casas)} no projeto` : "sem dado";
    campos[k] = i;
    l.append(el("span", "", `${nome} (${un})`), " ", i);
    grade.appendChild(l);
  }
  const guardar = el("button", "btn secundario pequeno", "Usar estes valores"), apagar = el("button", "btn secundario pequeno", "Voltar aos do projeto"), linha = el("div", "linha");
  guardar.type = apagar.type = "button";
  guardar.id = "ar-usar";
  apagar.id = "ar-apagar";
  const mandar = async (b, valores) => {
    const r = await chamar(b, "armaz_informar", ar.bacia, f.chave, valores);
    if (!r.ok) return;
    status(Object.keys(r.valores).length ? `${f.nome}: os seus valores entraram na conta.` : `${f.nome}: voltaram os valores do projeto.`, "ok");
    abrirBaciaArmaz();
  };
  guardar.onclick = () => mandar(guardar, Object.fromEntries(Object.entries(campos).map(([k, i]) => [k, i.value.trim()])));
  apagar.onclick = () => mandar(apagar, {});
  apagar.hidden = !meus;
  linha.append(guardar, apagar);
  d.appendChild(linha);
  return d;
}

function pocosArmaz(f) {
  const d = el("details", "ar-pocos"), rolo = el("div", "tl-rolo");
  d.appendChild(el("summary", "", `Ver poço por poço (${numero(f.pocos, 0)})`));
  const t = tabelaSimples(["Poço", "Topo (m)", "Espessura (m)", "Reservatório (m)", "Selo (m)", "Porosidade (%)", "Permeabilidade (mD)", "Salinidade (g/L)"],
    f.por_poco.map((p) => [p.poco, numero(p.topo, 0), numero(p.esp, 0), numero(p.res, 0), numero(p.selo, 0), numero(p.phi, 1), numero(p.k, 1), numero(p.sal, 0)]), "tab-lista");
  rolo.appendChild(marcarOrigens(t, "armazenamento", { foco: false }));
  d.append(el("p", "ajuda", "Um traço quer dizer que o projeto não tem o dado. Sem espessura, o poço parou dentro da formação. Formação repetida no mesmo poço aparece em mais de uma linha."), rolo);
  return d;
}

// ---------------------------------------------------------------- densidade com a profundidade
function caixaCurvaArmaz() {
  const c = ar.curva, d = el("div"), cv = document.createElement("canvas");
  cv.id = "ar-curva";
  cv.className = "rg-grafico";
  cv.setAttribute("role", "img");
  cv.setAttribute("aria-label", "Densidade do CO₂ e do hidrogênio com a profundidade");
  const leg = el("div", "rg-legenda");
  for (const [cor, t] of [[AR_CO2, "CO₂"], [AR_H2, "hidrogênio"]]) { const s = el("span"), i = el("i"); i.style.background = cor; s.append(i, t); leg.appendChild(s); }
  const linha = el("span"), marca = el("i", "corte");
  linha.append(marca, "topo desta formação");
  leg.appendChild(linha);
  d.append(comOrigem(el("h3", "", "A que profundidade o CO₂ fica denso"), "ar.densidade"), el("p", "ajuda", (c.denso_desde
    ? `Nesta bacia, a partir de uns ${numero(c.denso_desde, 0)} m. Mais denso, o mesmo CO₂ ocupa menos espaço.` : "Nesta bacia, só abaixo de 4.000 m.") +
    " A curva usa a coluna de água doce e as temperaturas dos poços."), cv, leg);
  return d;
}

function desenharCurvaArmaz() {
  const cv = $("ar-curva"), c = ar.curva;
  if (!cv || !c || !cv.clientWidth) return;
  const H = 280, E = 58, B = 38, T = 10, D = 14, { g, w } = telaDesenho(cv, H), fundo = c.pontos[c.pontos.length - 1][0];
  const xs = escalaRedonda(Math.max(...c.pontos.map((p) => p[3])), 4), ys = escalaRedonda(fundo, 4), xm = xs[xs.length - 1], ym = ys[ys.length - 1];
  const X = (v) => E + (v / xm) * (w - E - D), Y = (v) => T + (v / ym) * (H - T - B);
  g.strokeStyle = "#e6e4dd";
  g.fillStyle = "#5f6b73";
  g.textAlign = "center";
  for (const v of xs) { g.beginPath(); g.moveTo(X(v), T); g.lineTo(X(v), H - B); g.stroke(); g.fillText(numero(v, 0), X(v), H - B + 15); }
  g.fillText("Densidade (kg/m³)", (E + w - D) / 2, H - 5);
  g.textAlign = "right";
  for (const v of ys) { g.beginPath(); g.moveTo(E, Y(v)); g.lineTo(w - D, Y(v)); g.stroke(); g.fillText(numero(v, 0), E - 6, Y(v) + 4); }
  g.save();
  g.translate(12, (H - B) / 2);
  g.rotate(-Math.PI / 2);
  g.textAlign = "center";
  g.fillText("Profundidade (m)", 0, 0);
  g.restore();
  g.lineWidth = 2;
  for (const [i, cor] of [[3, AR_CO2], [4, AR_H2]]) {
    g.strokeStyle = cor;
    g.beginPath();
    c.pontos.forEach((p, n) => (n ? g.lineTo(X(p[i]), Y(p[0])) : g.moveTo(X(p[i]), Y(p[0]))));
    g.stroke();
  }
  const topo = ar.formacao && ar.formacao.medidas.prof.v;
  if (topo && topo <= ym) {
    g.setLineDash([6, 4]);
    g.strokeStyle = RG_CORTE;
    g.lineWidth = 1.6;
    g.beginPath(); g.moveTo(E, Y(topo)); g.lineTo(w - D, Y(topo)); g.stroke();
    g.setLineDash([]);
  }
  cv.onmousemove = (ev) => {
    const r = cv.getBoundingClientRect(), z = (((ev.clientY - r.top) * H) / r.height - T) / (H - T - B) * ym;
    if (z < 0 || z > ym) { esconderLeituraGq(); return; }
    const p = c.pontos.reduce((a, b) => (Math.abs(b[0] - z) < Math.abs(a[0] - z) ? b : a));
    lerAmostraEm(`${numero(p[0], 0)} m`, `CO₂ ${ar.info.estados[p[5]]}`, [["CO₂", numero(p[3], 0), "kg/m³"], ["Hidrogênio", numero(p[4], 1), "kg/m³"],
      ["Pressão", numero(p[1], 0), "bar"], ["Temperatura", numero(p[2], 0), "°C"]], "", ev);
  };
  cv.onmouseleave = esconderLeituraGq;
}

// ---------------------------------------------------------------- limites
function desenharLimitesArmaz() {
  const box = limpar($("ar-limites")), i = ar.info;
  for (const [uso, nome] of Object.entries(i.usos)) {
    const tab = el("table", "tabela ar-tab-limites"), cab = el("tr");
    tab.dataset.tlOrdem = tab.dataset.tlBusca = "nao";
    for (const h of [`Critério para ${uso === "co2" ? nome : nome.toLowerCase()}`, "Atenção abaixo de", "A favor desde", "A favor até", "Atenção acima de", "De onde vem", ""]) cab.appendChild(el("th", "", h));
    tab.appendChild(cab);
    for (const [k, v] of Object.entries(ar.tabela.limites[uso])) {
      const tr = el("tr"), [rot, un] = i.medidas[k], campos = [], publicado = i.publicados[uso][k], mudou = v.some((x, n) => x !== publicado[n]);
      tr.dataset.limite = `${uso}.${k}`;
      const nomeTd = el("td", "", `${rot} (${un})`);
      nomeTd.title = i.porque[`${uso}.${k}`] || "";
      tr.appendChild(nomeTd);
      v.forEach((x, n) => {
        const td = el("td"), c = el("input");
        c.type = "text";
        c.inputMode = "decimal";
        c.value = x === null ? "" : numero(x, 2);
        c.setAttribute("aria-label", `${rot}, ${nome}: ${["atenção abaixo de", "a favor desde", "a favor até", "atenção acima de"][n]}`);
        c.onchange = async () => {
          const r = await chamar(null, "armaz_limite", uso, k, campos.map((y) => y.value.trim()));
          if (r.ok) abrirBaciaArmaz(); else c.value = x === null ? "" : numero(x, 2);
        };
        campos.push(c);
        td.appendChild(c);
        tr.appendChild(td);
      });
      const fonte = el("td"), voltar = el("td");
      if (mudou) {
        const b = el("button", "link", "Voltar ao publicado");
        b.type = "button";
        b.onclick = async () => { if ((await chamar(b, "armaz_limite", uso, k, null)).ok) abrirBaciaArmaz(); };
        voltar.appendChild(b);
        fonte.appendChild(seloOrigem("informado"));
      } else {
        const f = i.fontes[`${uso}.${k}`], a = linkExterno(f.titulo.split(",")[0], f.endereco);
        a.title = f.titulo;
        fonte.appendChild(a);
      }
      tr.append(fonte, voltar);
      tab.appendChild(tr);
    }
    const rolo = el("div", "tl-rolo");
    rolo.appendChild(marcarOrigens(tab, "armazenamento_limites", { foco: false }));
    box.appendChild(rolo);
  }
}

function esquecerArmazenamento() {              // outro projeto
  Object.assign(ar, { info: null, bacia: "", tabela: null, curva: null, chave: "", formacao: null });
}

function ligarArmazenamento() {
  ligar("ar-bacia", "onchange", () => { ar.bacia = $("ar-bacia").value; ar.chave = ""; abrirBaciaArmaz(); });
  ligar("ar-todas", "onchange", () => { ar.todas = $("ar-todas").checked; desenharFormacoesArmaz(); });
  ligar("ar-acervo", "onclick", () => irPara("levantamento"));
  ligar("ar-exportar-csv", "onclick", async () => {
    const r = await chamar($("ar-exportar-csv"), "armaz_exportar", ar.bacia);
    if (r.ok) status(`Tabelas exportadas: ${r.arquivos.join(" e ")}.`, "ok");
  });
  window.addEventListener("resize", desenharCurvaArmaz);
}
