// SIAPP — checagem dos poços antes de montar o bloco (aba 6 Modelagem) e ficha da bacia (6 Modelagem e 5 Correlação).
"use strict";

const ck = { chave: "", r: null, aberto: null, escolhas: {}, feitos: [] };
const CK_CINZAS = ["#a9a294", "#7f8c8d", "#b7a27a", "#8d9f87", "#9a8fa8", "#c2b59b", "#6f8796", "#b08f86"];

function chaveChecagem() { return JSON.stringify([bl.pocos, $("bl-nivel").value]); }

// O que a pessoa decidiu e vale só para este bloco. O que é da bacia já ficou na ficha dela.
function escolhasDaChecagem() {
  const tirar = new Set(), nao_descritas = {};
  if (ck.chave === chaveChecagem()) {
    for (const a of Object.values(ck.escolhas)) {
      for (const p of a.tirar || []) tirar.add(p);
      for (const [c, ids] of Object.entries(a.nao_descrita || {})) nao_descritas[c] = ids;
    }
  }
  return { tirar: [...tirar], nao_descritas };
}

// Montar: na primeira vez com estes poços, confere antes. Com algo a decidir, mostra a checagem em vez de montar.
async function podeMontarBloco() {
  const chave = chaveChecagem();
  if ($("bl-nivel").value === "zonas" || ck.chave === chave) return true;
  status("Conferindo os poços…", "trab");
  const r = await chamar($("bl-montar"), "bloco_checar", bl.pocos, $("bl-nivel").value);
  if (!r.ok) return true;                          // a montagem diz o que houve
  receberChecagem(r, chave, true);
  const n = precisamDeVoce().length;
  if (!n) return true;
  mostrarChecagem();
  status(n === 1 ? "Há um ponto para decidir antes de montar." : `Há ${n} pontos para decidir antes de montar.`);
  return false;
}

async function checarPocosBloco() {
  if (bl.pocos.length < 3) { status("Escolha ao menos três poços.", "erro"); return; }
  if ($("bl-nivel").value === "zonas") { status("Nas zonas produtoras, confira os intervalos no passo 3b."); return; }
  const chave = chaveChecagem();
  const r = await chamar($("bl-checar"), "bloco_checar", bl.pocos, $("bl-nivel").value);
  if (!r.ok) return;
  receberChecagem(r, chave, ck.chave !== chave);
  mostrarChecagem();
  status(r.avisos.length ? `${r.avisos.length} ponto(s) nos poços.` : "Nada de estranho nos poços.", "ok");
}

function receberChecagem(r, chave, nova) {
  if (nova) { ck.escolhas = {}; ck.feitos = []; }
  ck.r = r;
  ck.chave = chave;
  ck.aberto = proximoAviso();
}

function precisamDeVoce() { return ck.r.avisos.filter((a) => a.grupo === "precisa" && !ck.escolhas[a.id]); }
function proximoAviso() {
  const a = precisamDeVoce()[0] || (Object.keys(ck.escolhas).length ? null : ck.r.avisos[0]);
  return a ? a.id : null;
}

function fecharChecagem() {
  $("bl-checagem").hidden = true;
  $("bl-vazio").hidden = !!bl.ultimo;
  $("bl-painel").hidden = !bl.ultimo;
}

function mostrarChecagem(foco = true) {
  const s = limpar($("bl-checagem")), r = ck.r;
  $("bl-vazio").hidden = $("bl-painel").hidden = true;
  s.hidden = false;
  const esq = el("div", "ck-lista"), dir = el("div", "ck-figura");
  const tit = el("h2", "", "Antes de montar o bloco");
  tit.id = "ck-titulo";
  tit.tabIndex = -1;
  esq.append(tit, el("p", "ajuda", `${r.n_pocos} poço(s) conferido(s). As escolhas não mudam os topos guardados.`));
  for (const [g, nome] of [["precisa", "Precisa de você"], ["olhar", "Resumo"]]) {
    const as = r.avisos.filter((a) => a.grupo === g);
    if (!as.length) continue;
    esq.appendChild(el("h3", "", nome));
    for (const a of as) esq.appendChild(cartaoChecagem(a));
    if (g === "precisa" && r.desvios_a_mais) {
      esq.appendChild(el("p", "ajuda", `Mais ${r.desvios_a_mais} poço(s) também têm topo fora do padrão. Aparecem aqui os maiores.`));
    }
  }
  if (!r.avisos.length) esq.appendChild(el("p", "", "Nada de estranho nos nomes, na ordem nem nos topos destes poços."));
  if (ck.feitos.length) esq.appendChild(feitosChecagem());
  const faltam = precisamDeVoce().length, fora = escolhasDaChecagem().tirar.length;
  const linha = el("div", "linha ck-pe");
  const montar = botaoDialogo(faltam ? `Montar assim mesmo (${faltam} sem resposta)` : `Montar com ${r.n_pocos - fora} poços`, "btn", () => montarBloco());
  montar.id = "ck-montar";
  linha.append(montar, botaoDialogo(bl.ultimo ? "Voltar ao bloco" : "Fechar", "btn secundario", fecharChecagem));
  esq.appendChild(linha);
  figuraChecagem(dir);
  s.append(esq, dir);
  if (foco) { tit.focus(); s.scrollIntoView({ block: "nearest" }); }
}

function cartaoChecagem(a) {
  const d = el("div", "ck-item" + (ck.aberto === a.id ? " aberto" : "")), feita = ck.escolhas[a.id];
  const b = botaoDialogo("", "ck-cab", () => { ck.aberto = ck.aberto === a.id ? null : a.id; mostrarChecagem(false); focarAviso(a.id); });
  b.dataset.aviso = a.id;
  b.setAttribute("aria-expanded", String(ck.aberto === a.id));
  b.append(el("span", "", a.titulo));
  if (feita) b.append(el("span", "ck-selo feito", feita.rotulo));
  else if (a.grupo === "precisa") b.append(el("span", "ck-selo", "decidir"));
  d.appendChild(b);
  if (ck.aberto !== a.id) return d;
  const p = el("p", "", a.texto);
  if (a.tipo === "desvio") {
    p.append(" ", comOrigem(el("span", "", "Como foi calculado"), "bl.desvio"));
  }
  d.appendChild(p);
  if (a.acoes.length) {
    const l = el("div", "linha");
    for (const x of a.acoes) {
      const bx = botaoDialogo(x.rotulo, "btn secundario pequeno" + (feita && feita.id === x.id ? " ativo" : ""), () => escolherChecagem(a, x));
      bx.dataset.acao = x.id;
      bx.setAttribute("aria-pressed", String(!!feita && feita.id === x.id));
      l.appendChild(bx);
    }
    d.appendChild(l);
    if (a.acoes.some((x) => x.ficha)) d.appendChild(el("p", "ajuda", "Fica guardado na ficha da bacia e vale para os próximos blocos e seções."));
  }
  return d;
}

function focarAviso(id) {
  const b = [...document.querySelectorAll("#bl-checagem .ck-cab")].find((x) => x.dataset.aviso === id);
  (b || $("ck-montar")).focus();
}

async function escolherChecagem(a, x) {
  if (x.abrir_agp) { abrirLeitorAgp(x.abrir_agp); return; }
  if (x.ler_trajetorias) { await lerDirecionaisBloco(); return; }
  if (x.ficha) {
    const { bacia, acao, de, em, nome, chave, sugestao, acima, abaixo } = x;
    if (!(await mudarFicha(bacia, acao, { de, em, nome, chave, sugestao, acima, abaixo }))) return;
    ck.feitos.push({ texto: `${a.titulo} ${x.rotulo}.`, desfazer: desfazerFicha(x) });
    await rechecar();
    return;
  }
  if (ck.escolhas[a.id] && ck.escolhas[a.id].id === x.id) delete ck.escolhas[a.id];
  else ck.escolhas[a.id] = x;
  ck.aberto = ck.escolhas[a.id] ? proximoAviso() || a.id : a.id;
  mostrarChecagem(false);
  focarAviso(ck.aberto);
}

async function rechecar() {
  const chave = chaveChecagem();
  const r = await chamar(null, "bloco_checar", bl.pocos, $("bl-nivel").value);
  if (!r.ok) return;
  receberChecagem(r, chave, false);
  mostrarChecagem(false);
  focarAviso(ck.aberto);
}

// A mudança contrária, para o "Desfazer".
function desfazerFicha(x) {
  if (x.acao === "juntar") return [x.bacia, "separar", { de: x.de }];
  if (x.acao === "tirar") return [x.bacia, "devolver", { chave: x.chave }];
  if (x.acao === "recusar") return [x.bacia, "aceitar_de_novo", { sugestao: x.sugestao }];
  return [x.bacia, "sem_ordem", { acima: x.acima, abaixo: x.abaixo }];
}

function feitosChecagem() {
  const caixa = el("div", "ck-feitos");
  caixa.appendChild(el("h3", "", "Guardado na ficha da bacia"));
  ck.feitos.forEach((f, i) => {
    const l = el("div", "ck-feito");
    l.append(el("span", "", f.texto), botaoDialogo("Desfazer", "btn secundario pequeno", async () => {
      if (!(await mudarFicha(...f.desfazer))) return;
      ck.feitos.splice(i, 1);
      await rechecar();
    }));
    caixa.appendChild(l);
  });
  return caixa;
}

// ---------------------------------------------------------------- colunas dos poços, lado a lado
function corDaUnidade(c) {
  if (ck.r.cores[c]) return ck.r.cores[c];
  return CK_CINZAS[Math.max(0, ck.r.ordem.indexOf(c)) % CK_CINZAS.length];
}

function noSvg(tag, atributos, texto) {
  const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(atributos)) n.setAttribute(k, v);
  if (texto !== undefined) n.textContent = texto;
  return n;
}

function figuraChecagem(dir) {
  const a = ck.r.avisos.find((x) => x.id === ck.aberto);
  dir.appendChild(el("h2", "", "Os poços, lado a lado"));
  const ids = a ? [...a.pocos.slice(0, 3), ...a.comparar].filter((p) => ck.r.colunas[p] && ck.r.colunas[p].unidades.length).slice(0, 6) : [];
  if (!ids.length) { dir.appendChild(el("p", "ajuda", "Abra um ponto da lista para ver os poços dele e os vizinhos.")); return; }
  dir.appendChild(el("p", "ajuda", "Topos em cota (m, nível do mar = 0). Com contorno, os poços do ponto aberto; os outros são vizinhos."));
  const tirados = new Set(escolhasDaChecagem().tirar);
  dir.appendChild(colunasLadoALado(ids.map((p) => ({ id: p, unidades: ck.r.colunas[p].unidades, alvo: a.pocos.includes(p), fora: tirados.has(p) })),
    { cor: (u) => corDaUnidade(u.chave), quais: new Set(a.unidades) }));
}

// Os poços em colunas, na mesma régua de cota. `quais`: unidades em destaque; `ligar`: une a mesma unidade em poços vizinhos.
// Usada na checagem e em Poços lado a lado (bloco_pocos.js). pocos: [{id, unidades, alvo, fora}].
function colunasLadoALado(pocos, { cor, quais, ligar = false }) {
  const todas = pocos.flatMap((p) => p.unidades), topo = Math.max(...todas.map((u) => u.cota_topo)), base = Math.min(...todas.map((u) => u.cota_base));
  const L = 118 * pocos.length + 84, A = 520, y0 = 34, Y = (z) => y0 + (topo - z) / (topo - base || 1) * (A - y0 - 12);
  const s = noSvg("svg", { viewBox: `0 0 ${L} ${A}`, role: "img", "aria-label": `Colunas de ${pocos.map((p) => p.id).join(", ")}` });
  const bruto = (topo - base) / 6, dez = 10 ** Math.floor(Math.log10(bruto || 1)), passo = [1, 2, 5, 10].map((k) => k * dez).find((k) => k >= bruto) || dez;
  for (let z = Math.ceil(base / passo) * passo; z <= topo; z += passo) {
    s.append(noSvg("line", { x1: 48, x2: L, y1: Y(z), y2: Y(z), class: "ck-grade" }), noSvg("text", { x: 44, y: Y(z) + 4, "text-anchor": "end", class: "ck-eixo" }, numero(z, 0)));
  }
  const X = (i) => 58 + i * 118, altura = (u) => Math.max(1.5, Y(u.cota_base) - Y(u.cota_topo));
  if (ligar) {
    pocos.slice(0, -1).forEach((p, i) => {
      for (const u of p.unidades) {
        const v = pocos[i + 1].unidades.find((w) => w.chave === u.chave);
        if (!v) continue;
        const a = X(i) + 28, b = X(i + 1), y1 = Y(u.cota_topo), y2 = Y(v.cota_topo);
        s.appendChild(noSvg("path", { d: `M${a} ${y1}L${b} ${y2}L${b} ${y2 + altura(v)}L${a} ${y1 + altura(u)}Z`, fill: cor(u),
          class: "ck-ligacao" + (quais.has(u.chave) ? " alvo" : "") }));
      }
    });
  }
  pocos.forEach((p, i) => {
    const x = X(i), g = noSvg("g", { opacity: p.fora ? 0.3 : 1 });
    g.appendChild(noSvg("text", { x: x, y: 18, class: "ck-poco" + (p.alvo ? " alvo" : "") }, p.fora ? `${p.id} (fora)` : p.id));
    let livre = 0;
    for (const u of p.unidades) {
      const y1 = Y(u.cota_topo), h = altura(u);
      const r = noSvg("rect", { x, y: y1, width: 28, height: h, fill: cor(u), class: "ck-camada" + (quais.size && !quais.has(u.chave) ? " apagada" : "") });
      r.dataset.chave = u.chave;
      r.appendChild(noSvg("title", {}, `${u.nome}: topo a ${numero(u.topo, 1)} m, cota ${numero(u.cota_topo, 1)} m`));
      g.appendChild(r);
      const yt = Math.max(y1 + Math.min(h / 2, 20) + 4, livre);
      if (quais.has(u.chave) || (h > 15 && y1 + h / 2 + 4 >= livre)) {
        const nome = u.nome.replace(/^(Formação|Membro|Grupo|Camada) /, "");
        g.appendChild(noSvg("text", { x: x + 33, y: yt, class: "ck-nome" + (quais.has(u.chave) ? " alvo" : "") }, nome.length > 13 ? nome.slice(0, 12) + "…" : nome));
        livre = yt + 14;
      }
    }
    if (p.alvo) {
      const us = p.unidades, y1 = Y(us[0].cota_topo);
      g.appendChild(noSvg("rect", { x: x - 4, y: y1 - 4, width: 36, height: Y(Math.min(...us.map((u) => u.cota_base))) - y1 + 8, class: "ck-moldura" }));
    }
    s.appendChild(g);
  });
  const q = el("div", "ck-quadro");
  q.appendChild(s);
  return q;
}

// ================================================================ ficha da bacia
const fb = { bacia: "", mudou: false, antes: null };

async function mudarFicha(bacia, acao, dados) {
  const limpos = Object.fromEntries(Object.entries(dados).filter(([, v]) => v !== undefined));
  const r = await chamar(null, "ficha_bacia_mudar", bacia, acao, limpos);
  return !!r.ok;
}

async function abrirFichaBacia(bacia = "", pocos = []) {
  const antes = document.activeElement;
  if (!(await carregarOrigens())) return;
  status("Lendo os poços da bacia…", "trab");
  const r = await chamar(null, "ficha_bacia", bacia, pocos || []);
  if (!r.ok) return;
  status(`Ficha da bacia ${r.bacia}: ${r.n_pocos} poço(s).`, "ok");
  if (!$("ficha-bacia")) {
    Object.assign(fb, { mudou: false, antes });
    const fundo = el("div", "sobrepor"), jan = el("div", "modal dialogo lote fb");
    fundo.id = "ficha-bacia";
    jan.setAttribute("role", "dialog");
    jan.setAttribute("aria-modal", "true");
    jan.setAttribute("aria-label", "Ficha da bacia");
    jan.tabIndex = -1;
    fundo.appendChild(jan);
    fundo.onclick = (ev) => { if (ev.target === fundo) fecharFichaBacia(); };
    fundo.onkeydown = (ev) => { if (ev.key === "Escape") { ev.stopPropagation(); fecharFichaBacia(); } };
    document.body.appendChild(fundo);
    jan.focus();
  }
  fb.bacia = r.bacia;
  desenharFichaBacia(r);
}

function fecharFichaBacia() {
  if (!$("ficha-bacia")) return;
  $("ficha-bacia").remove();
  if (fb.antes && fb.antes.isConnected) fb.antes.focus();
  if (!fb.mudou) return;
  if (!$("bl-checagem").hidden) rechecar();
  else ck.chave = "";                             // a próxima montagem confere de novo
  if (!$("sec-datum-box").hidden) carregarDatumSecao();
  if (ag.dados && $("vista-docs").classList.contains("modo-agp")) abrirAgp(ag.dados.poco, ag.dados.caminho);
  status("Ficha guardada. Monte de novo o bloco ou a seção para usar.", "ok");
}

function desenharFichaBacia(r) {
  const jan = limpar($("ficha-bacia").firstChild), f = r.ficha;
  const mudar = async (acao, dados) => {
    if (!(await mudarFicha(r.bacia, acao, dados))) return;
    fb.mudou = true;
    await abrirFichaBacia(r.bacia);
  };
  const cab = el("div", "mm-cab"), tit = el("div"), sel = el("select");
  sel.id = "fb-bacia";
  for (const b of r.bacias) sel.appendChild(new Option(b, b, false, b === r.bacia));
  sel.onchange = () => abrirFichaBacia(sel.value);
  const rot = el("label", "", "Bacia ");
  rot.appendChild(sel);
  tit.append(el("strong", "", "Ficha da bacia"), el("span", "ajuda", "O que os seus poços mostram e o que você ajustou. Vale para os blocos e as seções deste projeto."));
  cab.append(tit, rot);
  const corpo = el("div", "mm-corpo fb-corpo"), esq = el("div"), dir = el("div");

  const kpi = el("table", "fb-kpi");
  for (const [n, t] of [[r.n_pocos, "poços na conta"], [r.n_contrarios, "poços que discordam da ordem"]]) {
    const tr = el("tr");
    tr.append(el("th", "", t), el("td", "", numero(n, 0)));
    kpi.appendChild(tr);
  }
  marcarOrigens(kpi, "ficha_bacia");
  esq.appendChild(kpi);

  if (r.siglas.length || r.nomes_escolhidos.length) esq.appendChild(quadroSiglas(r, mudar));
  esq.appendChild(el("h3", "", "Nomes repetidos"));
  if (!r.sugestoes.length && !r.juntadas.length && !r.de_fora.length) esq.appendChild(el("p", "ajuda", "Nenhum nome repetido encontrado."));
  for (const s of r.sugestoes) {
    const l = el("div", "fb-linha"), de = s.nomes.join(" e ");
    l.appendChild(el("span", "", s.tipo === "fora" ? `“${de}” não parece formação (${s.pocos.length} poço(s)).`
      : s.tipo === "nome" ? `${de} parece ${s.nome} (${s.pocos.length} poço(s)).`
        : `${de} no mesmo lugar de ${s.nome}, em poços diferentes (${s.pocos.length} poço(s)).`));
    const bs = el("div", "linha");
    bs.append(s.tipo === "fora" ? botaoDialogo("Deixar de fora", "btn pequeno", () => mudar("tirar", { chave: s.de[0] }))
      : botaoDialogo("Juntar", "btn pequeno", () => mudar("juntar", { de: s.de, em: s.em, nome: s.nome })),
    botaoDialogo("Manter", "btn secundario pequeno", () => mudar("recusar", { sugestao: s.id })));
    l.appendChild(bs);
    esq.appendChild(l);
  }
  for (const j of r.juntadas) esq.appendChild(linhaFeita(`${j.nome_de} conta como ${j.nome_em}.`, "Separar", () => mudar("separar", { de: [j.de] })));
  for (const x of r.de_fora) esq.appendChild(linhaFeita(`${x.nome} fica de fora.`, "Devolver", () => mudar("devolver", { chave: x.chave })));
  if (f.separados.length) {
    esq.appendChild(linhaFeita(`${f.separados.length} sugestão(ões) recusada(s).`, "Ver de novo", async () => {
      for (const s of f.separados) if (!(await mudarFicha(r.bacia, "aceitar_de_novo", { sugestao: s }))) return;
      fb.mudou = true;
      abrirFichaBacia(r.bacia);
    }));
  }
  const op = () => [new Option("escolha…", ""), ...r.coluna.map((u) => new Option(u.nome, u.chave))];
  const a = el("select"), b = el("select"), manual = el("div", "linha fb-manual");
  a.id = "fb-de"; b.id = "fb-em";
  a.setAttribute("aria-label", "Formação que muda de nome");
  b.setAttribute("aria-label", "Formação que recebe");
  a.append(...op()); b.append(...op());
  manual.append(el("span", "", "Juntar"), a, el("span", "", "em"), b, botaoDialogo("Juntar", "btn secundario pequeno", () => {
    if (!a.value || !b.value || a.value === b.value) { status("Escolha duas formações diferentes.", "erro"); return; }
    mudar("juntar", { de: [a.value], em: b.value, nome: b.selectedOptions[0].textContent });
  }));
  esq.appendChild(manual);

  const tr = el("select"), novo = el("input"), trocar = el("div", "linha fb-manual");
  tr.id = "fb-trocar"; novo.id = "fb-novo";
  novo.type = "text";
  novo.maxLength = 60;
  tr.setAttribute("aria-label", "Formação para trocar o nome");
  novo.setAttribute("aria-label", "Nome novo");
  novo.placeholder = "nome novo";
  tr.append(...op());
  trocar.append(el("span", "", "Trocar o nome de"), tr, el("span", "", "por"), novo, botaoDialogo("Trocar", "btn secundario pequeno", () => {
    if (!tr.value || !novo.value.trim()) { status("Escolha a formação e escreva o nome novo.", "erro"); return; }
    mudar("nomes", { nomes: { [tr.value]: novo.value.trim() } });
  }));
  esq.appendChild(trocar);

  esq.appendChild(el("h3", "", "Ordem das formações"));
  if (!r.conflitos.length && !r.ordem_escolhida.length) esq.appendChild(el("p", "ajuda", "Nenhum poço discorda da ordem ao lado."));
  for (const c of r.conflitos) {
    const l = el("div", "fb-linha");
    l.appendChild(el("span", "", `${c.nome_abaixo} acima de ${c.nome_acima} em ${c.n} poço(s): ${c.pocos.join(", ")}${c.n > c.pocos.length ? "…" : ""}.` +
      (c.fixa ? " O embasamento fica sempre no fundo." : ` Em ${c.a_favor}, é o contrário.`)));
    if (!c.fixa) l.appendChild(botaoDialogo(`Pôr ${c.nome_abaixo} em cima`, "btn secundario pequeno", () => mudar("ordem", { acima: c.abaixo, abaixo: c.acima })));
    esq.appendChild(l);
  }
  for (const o of r.ordem_escolhida) {
    esq.appendChild(linhaFeita(`${o.nome_acima} acima de ${o.nome_abaixo}, por sua escolha.`, "Voltar à maioria", () => mudar("sem_ordem", { acima: o.acima, abaixo: o.abaixo })));
  }

  const dat = el("select"), rd = el("label", "fb-campo", "Formação para nivelar a seção na Correlação");
  dat.id = "fb-datum";
  dat.append(new Option("nenhuma em especial", ""), ...r.coluna.map((u) => new Option(u.nome, u.chave)));
  dat.value = f.datum;
  dat.onchange = () => mudar("datum", { chave: dat.value });
  rd.appendChild(dat);
  const nt = el("textarea"), rn = el("label", "fb-campo", "Suas anotações sobre a bacia");
  nt.id = "fb-notas";
  nt.rows = 4;
  nt.maxLength = 4000;
  nt.value = f.notas;
  nt.onchange = async () => { if (await mudarFicha(r.bacia, "notas", { texto: nt.value })) status("Anotações guardadas.", "ok"); };
  rn.appendChild(nt);
  esq.append(el("h3", "", "Seus padrões"), rd, rn);

  dir.append(el("h3", "", `Coluna de ${r.bacia}`), el("p", "ajuda", "Da mais rasa para a mais funda, na ordem que a maioria dos poços mostra."));
  const tab = el("table", "fb-coluna"), th = el("tr"), maior = Math.max(1, ...r.coluna.map((u) => u.pocos));
  th.append(el("th", "", "Formação"), el("th", "", "Poços"), el("th"));
  marcarOrigens(th, "ficha_bacia");
  tab.appendChild(th);
  for (const u of r.coluna) {
    const tr = el("tr"), nome = el("td", "", u.nome), bar = el("td", "fb-barra"), i = el("i");
    if (u.juntou.length) nome.appendChild(el("small", "", `com ${u.juntou.join(", ")}`));
    i.style.width = `${Math.max(1, u.pocos / maior * 100)}%`;
    if (u.cor) i.style.background = u.cor;
    bar.appendChild(i);
    tr.append(nome, el("td", "fb-n", numero(u.pocos, 0)), bar);
    tab.appendChild(tr);
  }
  dir.appendChild(tab);
  corpo.append(esq, dir);
  const pe = el("div", "mm-pe"), fechar = botaoDialogo("Fechar", "btn", fecharFichaBacia);
  fechar.id = "fb-fechar";
  pe.append(el("span", "ajuda", "Cada mudança é guardada na hora."), fechar);
  jan.append(cab, corpo, pe);
}

// Siglas do arquivo da ANP sem nome seguro: o SIAPP sugere, quando tem o que sugerir, e a pessoa decide.
function quadroSiglas(r, mudar) {
  const q = el("section", "fb-siglas"), com = r.siglas.filter((s) => s.sugestao);
  q.append(el("h3", "", "Siglas sem nome confirmado"));
  if (r.siglas.length) {
    q.appendChild(el("p", "ajuda", "O arquivo da ANP abrevia os nomes. Estas siglas ficam como estão até você confirmar ou escrever o nome."));
  }
  if (com.length > 1) {
    const b = botaoDialogo(`Usar as ${com.length} sugestões`, "btn secundario pequeno",
      () => mudar("nomes", { nomes: Object.fromEntries(com.map((s) => [s.sigla, s.sugestao])) }));
    b.id = "fb-usar-todas";
    q.appendChild(b);
  }
  for (const s of r.siglas) {
    const l = el("form", "fb-sigla"), nome = el("input");
    l.dataset.sigla = s.sigla;
    nome.type = "text";
    nome.value = s.sugestao;
    nome.maxLength = 60;
    nome.placeholder = "escreva o nome";
    nome.setAttribute("aria-label", `Nome por extenso de ${s.sigla}`);
    const usar = botaoDialogo("Usar", "btn pequeno", null);
    usar.type = "submit";
    l.onsubmit = (ev) => {
      ev.preventDefault();
      if (!nome.value.trim()) { status("Escreva o nome ou clique em Manter a sigla.", "erro"); return; }
      mudar("nomes", { nomes: { [s.sigla]: nome.value.trim() } });
    };
    l.append(el("strong", "", s.sigla), el("span", "ajuda", `${s.nivel ? `${s.nivel.toLowerCase()}, ` : ""}${s.pocos} poço(s)`), nome, usar,
      botaoDialogo("Manter a sigla", "btn secundario pequeno", () => mudar("nomes", { nomes: { [s.sigla]: "" } })));
    if (s.porque) l.appendChild(el("small", "", s.porque));
    q.appendChild(l);
  }
  for (const x of r.nomes_escolhidos) {
    q.appendChild(linhaFeita(x.nome ? `${x.sigla} aparece como ${x.nome}.` : `${x.sigla} fica com a sigla.`, "Desfazer",
      () => mudar("nomes", { nomes: { [x.sigla]: null } })));
  }
  return q;
}

function linhaFeita(texto, rotulo, fn) {
  const l = el("div", "fb-linha feita");
  l.append(el("span", "", texto), botaoDialogo(rotulo, "btn secundario pequeno", fn));
  return l;
}
