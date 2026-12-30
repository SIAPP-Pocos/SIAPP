// SIAPP — aba Perfis: inventário de DLIS/LIS/LAS, gráfico em trilhas, intervalo-alvo e exportação.
"use strict";

const pf = {
  rel: null, poco: "", inv: null, familias: {}, fatos: [],
  selecao: [],              // [{quadro, mnemonico, familia, unidade}]
  topo: null, base: null,   // janela visível (m)
  limites: [0, 0],          // intervalo total do arquivo
  dados: [],                // última resposta do motor
};

// ------------------------------------------------------------------ lista
async function carregarPerfis() {
  if (!projetoAberto) { $("pf-resumo").textContent = "Abra o projeto primeiro (Início)."; return; }
  const r = await chamar(null, "perfis");
  if (!r.ok) return;
  const ul = limpar($("lista-perfis"));
  const nTestes = r.perfis.filter((p) => p.teste_cabo).length;
  $("pf-resumo").textContent = r.perfis.length
    ? `${r.perfis.length - nTestes} arquivo(s) de perfil baixado(s)` +
      (nTestes ? ` e ${nTestes} teste(s) de formação a cabo (pressões, no fim da lista).` : ".")
    : "Nenhum DLIS, LIS ou LAS baixado ainda. Baixe na Acervo › Catálogo do REATE (pasta de perfis do poço).";
  for (const p of r.perfis) {
    if (p.teste_cabo) { ul.appendChild(itemTesteCabo(p)); continue; }
    const b = el("button");
    b.dataset.rel = p.rel;
    if (pf.rel === p.rel) b.classList.add("ativo");
    const info = el("span", "d-info");
    info.append(el("span", "", p.poco || "—"), el("span", "", tamanho(p.bytes)));
    if (p.formato && extensao(p.nome) !== "." + p.formato) {
      const s = el("span", "selo conv", `conteúdo ${p.formato.toUpperCase()}`);
      s.title = `O nome termina em ${extensao(p.nome)}, mas o conteúdo do arquivo é ${p.formato.toUpperCase()}.`;
      info.appendChild(s);
    }
    const sc = seloCorrida(p.corrida);
    if (sc) info.appendChild(sc);
    info.append(
      el("span", "selo" + (p.inventariado ? " ok" : ""),
         p.inventariado ? `${p.n_curvas} curvas · ${numero(p.topo_m, 0)}–${numero(p.base_m, 0)} m` : "não lido"));
    b.append(el("span", "d-nome", p.nome), info);
    b.title = p.rel;
    b.onclick = () => abrirPerfil(p);
    const li = el("li");
    li.dataset.chave = chaveBuscaPoco(`${p.poco || ""} ${p.nome}`);
    li.dataset.poco = p.poco || "";
    li.appendChild(b);
    ul.appendChild(li);
  }
  filtrarPerfisPorPoco();
}

// 1.5: teste de formação a cabo (RFT, SFT, MDT…): é DLIS, mas registra a pressão no tempo, parado em cada
// profundidade, e não curvas ao longo do poço. Não abre como perfil: leva às pressões, na ficha do poço.
function itemTesteCabo(p) {
  const b = el("button", "pf-teste-cabo");
  b.dataset.rel = p.rel;
  const info = el("span", "d-info");
  info.append(el("span", "", p.poco || "—"), el("span", "", tamanho(p.bytes)),
              el("span", "selo pressao", "pressões (teste a cabo)"));
  b.append(el("span", "d-nome", p.nome), info);
  b.title = "Teste de formação a cabo (RFT, SFT, MDT…): a sonda para em cada profundidade e mede a pressão da " +
            "formação. Não é um perfil ao longo do poço, por isso não abre aqui. Clique para ver as pressões na " +
            "ficha do poço (Mapa).";
  b.onclick = () => {
    if (!p.poco) { status("Não sei de que poço é este teste. Abra o poço no Mapa.", "erro"); return; }
    status(`${p.nome}: teste de formação a cabo. As pressões estão na ficha do poço ${p.poco}, em "Pressões".`, "ok");
    irPara("mapa", "abrirFicha", p.poco);
  };
  const li = el("li");
  li.dataset.chave = chaveBuscaPoco(`${p.poco || ""} ${p.nome}`);
  li.appendChild(b);
  return li;
}

// Filtro da lista de arquivos (0.59): por poço ou nome, em qualquer grafia (7-GMR-0013 = gmr13)
function chaveBuscaPoco(t) {
  return String(t || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase()
    .replace(/[^A-Z0-9 ]/g, "").replace(/(^|[^0-9])0+(?=[0-9])/g, "$1");
}
function filtrarPerfisPorPoco() {
  const alvo = chaveBuscaPoco($("pf-poco-busca").value).replace(/ /g, "");
  const itens = [...document.querySelectorAll("#lista-perfis > li")];
  let n = 0;
  for (const li of itens) {
    const ok = !alvo || li.dataset.chave.replace(/ /g, "").includes(alvo);
    li.hidden = !ok;
    if (ok) n++;
  }
  $("pf-poco-n").hidden = !alvo;
  $("pf-poco-n").textContent = n ? `${n} de ${itens.length} arquivo(s)` : "Nenhum arquivo desse poço.";
}

async function abrirPerfil(p) {
  pf.rel = p.rel;
  document.querySelectorAll("#lista-perfis button").forEach((b) => b.classList.toggle("ativo", b.dataset.rel === p.rel));
  let r = await chamar(null, "curvas_perfil", p.rel);
  if (!r.ok) return;
  if (!r.inventario) {
    status(`Lendo ${p.nome}… arquivos grandes levam alguns segundos.`, "trab");
    const botao = document.querySelector(`#lista-perfis button[data-rel="${CSS.escape(p.rel)}"]`);
    r = await chamar(botao, "inventariar_perfil", p.rel);
    if (!r.ok) return;
    carregarPerfis();
  }
  mostrarPerfil(r);
}

function mostrarPerfil(r) {
  pf.poco = r.poco;
  pf.inv = r.inventario;
  pf.familias = { ...(r.familias || pf.familias), ...FAMILIAS_AV };
  pf.fatos = r.fatos || [];
  pf.toposAgp = r.topos_agp || [];
  pf.form = r.formularios || { topos: [], canhoneados: [] };
  pf.litoAgp = r.litologia_agp || [];
  pf.litoFonte = "AGP";
  // sem litologia no AGP: a descrição de calha do PAG (geólogo de poço) faz a trilha
  if (!pf.litoAgp.length && (pf.form.litologia_calha || []).length) { pf.litoAgp = pf.form.litologia_calha; pf.litoFonte = "calha"; }
  pf.selecao = r.padrao.slice();
  pf.regua = null;
  mostrarBarraRegua();
  pf.limites = [r.inventario.topo_m, r.inventario.base_m];
  pf.topo = pf.limites[0];
  pf.base = pf.limites[1];
  $("pf-vazio").hidden = true;
  $("pf-painel").hidden = false;
  $("pf-curvas-box").hidden = false;
  const c = r.inventario.cabecalho || {};
  $("pf-titulo").textContent = `${r.poco || c.poco || "—"} · ${r.inventario.arquivo}`;
  $("pf-sub").textContent = [c.empresa, c.campo, c.produtor && `perfilagem: ${c.produtor}`,
    // o campo UWI às vezes traz o nome do poço ("5PX  0011  RN"), não o nº de cadastro
    c.cadastro && (/^\d{6,}$/.test(c.cadastro.trim()) ? `cadastro ANP ${c.cadastro}` : `UWI ${c.cadastro}`),
    `${numero(pf.limites[0], 1)} a ${numero(pf.limites[1], 1)} m`,
    `${r.inventario.quadros.length} quadro(s)`].filter(Boolean).join(" · ");
  $("pf-avisos").hidden = !(c.avisos || []).length;             // quadro em tempo ou estragado: os outros valem
  limpar($("pf-avisos")).append(...(c.avisos || []).map((a) => el("li", "", a.charAt(0).toUpperCase() + a.slice(1))));
  const co = r.corrida;
  $("pf-corrida").hidden = !(co && co.rotulo);
  $("pf-corrida").textContent = co && co.rotulo
    ? `Corrida: ${co.rotulo}` + (co.ferramentas && co.ferramentas.length ? ` · ferramentas: ${co.ferramentas.join(" ")}` : "") +
      (co.esquemas && co.esquemas.length ? ` (esquema ${co.esquemas.join(", ")})` : ` (pelo ${co.fonte})`)
    : "";
  $("pf-aviso").hidden = !r.aviso;
  $("pf-aviso").textContent = r.aviso || "";
  const so = $("pf-objetivo"), atualO = so.value;
  limpar(so).appendChild(new Option("— escolha um objetivo —", ""));
  for (const [k, n] of Object.entries(r.objetivos || {})) so.appendChild(new Option(n, k));
  so.value = atualO && (r.objetivos || {})[atualO] ? atualO : "";
  $("pf-sugestao").hidden = true;
  $("pf-nota-agp").hidden = !(pf.toposAgp || []).length;
  if ((pf.toposAgp || []).length) notaFonteAgp($("pf-nota-agp").querySelector(".nota-agp-texto"));
  const principal = r.inventario.quadros.find((q) => q.curvas.some((x) => x.familia === "GR")) || r.inventario.quadros[0];
  $("pf-passo").value = principal && principal.passo_m ? String(principal.passo_m).replace(".", ",") : "";
  desenharListaCurvas();
  desenharFatosPerfil();
  carregarAvaliacao();
  carregarSintetico();
  carregarGeoquimicaPerfil();
  atualizarGrafico();
  status(`${r.inventario.arquivo}: ${pf.selecao.length} curva(s) na visão padrão.`, "ok");
}

// busca por mnemônico, descrição, unidade ou família ("densidade" acha RHOB)
function curvaCasa(c, termo) {
  if (!termo) return true;
  const fam = c.familia && pf.familias[c.familia] ? pf.familias[c.familia].nome : "";
  return norm([c.mnemonico, c.descricao, c.unidade, c.familia, fam].filter(Boolean).join(" ")).includes(termo);
}

function desenharListaCurvas() {
  const box = limpar($("pf-curvas"));
  const marcadas = new Set(pf.selecao.map((s) => s.quadro + "|" + s.mnemonico));
  const termo = norm($("pf-busca").value.trim());
  let achadas = 0;
  for (const q of pf.inv.quadros) {
    const reconhecidas = q.curvas.filter((c) => c.familia).length;
    const visiveis = q.curvas.filter((c) => curvaCasa(c, termo));
    achadas += visiveis.length;
    if (termo && !visiveis.length) continue;
    const det = el("details", "pf-quadro");
    det.open = termo ? true : q.curvas.some((c) => marcadas.has(q.nome + "|" + c.mnemonico));
    const sum = el("summary");
    sum.append(el("strong", "mono", q.nome),
      el("span", "ajuda", ` ${q.curvas.length} curvas · passo ${numero(q.passo_m, 4)} m${reconhecidas ? ` · ${reconhecidas} reconhecida(s)` : ""}`));
    det.appendChild(sum);
    const ul = el("ul", "pf-lista-curvas");
    for (const c of visiveis) {
      const li = el("li");
      const lab = el("label");
      const cb = el("input");
      cb.type = "checkbox";
      cb.disabled = c.dimensao !== 1 || !c.n_validas;
      cb.checked = marcadas.has(q.nome + "|" + c.mnemonico);
      cb.onchange = () => alternarCurva(q.nome, c, cb.checked);
      const nome = el("span", "mono", c.mnemonico);
      if (c.familia && pf.familias[c.familia]) nome.style.borderLeftColor = pf.familias[c.familia].cor;
      lab.append(cb, nome, el("span", "ajuda", [c.unidade, c.familia && pf.familias[c.familia] ? pf.familias[c.familia].nome : "", c.dimensao !== 1 ? `matriz ${c.dimensao}` : "", !c.n_validas ? "sem dados" : ""].filter(Boolean).join(" · ")));
      lab.title = [c.descricao, c.topo_m !== null ? `${numero(c.topo_m, 1)}–${numero(c.base_m, 1)} m` : ""].filter(Boolean).join("\n");
      li.appendChild(lab);
      ul.appendChild(li);
    }
    det.appendChild(ul);
    box.appendChild(det);
  }
  $("pf-busca-n").hidden = !termo;
  $("pf-busca-n").textContent = termo ? (achadas ? `${achadas} curva(s) para “${$("pf-busca").value.trim()}”.`
    : `Nenhuma curva com “${$("pf-busca").value.trim()}” neste arquivo.`) : "";
  $("pf-n-sel").textContent = pf.selecao.length;
}

async function sugerirCurvas() {
  const ob = $("pf-objetivo").value;
  if (!ob || !pf.rel) { $("pf-sugestao").hidden = true; return; }
  const r = await chamar($("pf-objetivo"), "sugerir_curvas", pf.rel, ob);
  if (!r.ok) return;
  const p = limpar($("pf-sugestao"));
  p.append(el("strong", "", `${r.nome}: `), document.createTextNode(r.porque + " "));
  if (r.curvas.length) {
    p.append(document.createTextNode("Marcadas: "), el("span", "mono", r.curvas.map((c) => c.mnemonico).join(", ")), document.createTextNode(". "));
  }
  if (r.faltam.length) p.append(el("em", "", `Este arquivo não tem: ${r.faltam.map((f) => f.nome).join(", ")}.`));
  p.hidden = false;
  if (!r.curvas.length) { status("Nenhuma curva deste objetivo no arquivo.", "erro"); return; }
  pf.selecao = r.curvas.slice();
  $("pf-busca").value = "";
  desenharListaCurvas();
  atualizarGrafico();
  status(`${r.curvas.length} curva(s) marcada(s) para: ${r.nome}.`, "ok");
}

function alternarCurva(quadro, c, marcar) {
  pf.selecao = pf.selecao.filter((s) => !(s.quadro === quadro && s.mnemonico === c.mnemonico));
  if (marcar) pf.selecao.push({ quadro, mnemonico: c.mnemonico, familia: c.familia, unidade: c.unidade });
  $("pf-n-sel").textContent = pf.selecao.length;
  atualizarGrafico();
}

// ----------------------------------------------------------------- gráfico
let pedidoGrafico = 0;
let esperaGrafico = null;
function atualizarGrafico(imediato = true) {
  clearTimeout(esperaGrafico);
  esperaGrafico = setTimeout(buscarGrafico, imediato ? 0 : 120);
}

// 0.64: busca uma faixa 3× maior que a janela (uma janela acima e uma abaixo) e redesenha sem ir ao motor enquanto a
// janela anda dentro dela; antes, cada giro da roda pedia os dados de novo.
async function buscarGrafico() {
  if (!pf.rel) return;
  mostrarJanelaNosCampos();
  const meu = ++pedidoGrafico;
  const f = pf.base - pf.topo;
  const [lo, hi] = pf.limites || [pf.topo, pf.base];
  const bt = Math.max(lo, pf.topo - f), bb = Math.min(hi, pf.base + f);
  const pontos = Math.round(2500 * (bb - bt) / Math.max(f, 1e-6));
  const r = await chamar(null, "grafico_perfil", pf.rel, pf.selecao, bt, bb, pontos);
  if (!r.ok || meu !== pedidoGrafico) return;
  const calculadas = await curvasAvaliacaoGrafico(bt, bb);
  if (meu !== pedidoGrafico) return;
  pf.dados = r.curvas.concat(calculadas);
  pf.buf = { topo: bt, base: bb, faixa: f, chave: chaveSelecao() };
  desenharTrilhas();
  buscarMiniatura();
}

function chaveSelecao() {
  return pf.rel + "|" + pf.selecao.map((s) => s.quadro + ":" + s.mnemonico).join(",") + "|" + (($("av-mostrar") || {}).checked ? "av" : "");
}

function mostrarJanelaNosCampos() {
  $("pf-topo").value = numero(pf.topo, 1);
  $("pf-base").value = numero(pf.base, 1);
  const esc = $("pf-escala");
  if (esc) {
    const pxm = ALTURA_TRILHAS / Math.max(pf.base - pf.topo, 1e-6);      // pixels por metro
    const n = Math.round(PX_POR_MM * 1000 / pxm);
    const casa = [...esc.options].find((o) => o.value && Math.abs(Number(o.value) - n) / n < 0.03);
    esc.value = casa ? casa.value : "";
    esc.options[0].textContent = casa ? "escala" : `1:${numero(n, 0)}`;
  }
}

// Miniatura do poço inteiro (uma curva, poucos pontos) para o navegador ao lado do eixo.
async function buscarMiniatura() {
  if (!pf.rel || !pf.limites || !pf.selecao.length) { pf.mini = null; return; }
  const curva = pf.selecao.find((s) => /^(GR|SGR|CGR|ECGR|HCGR|GRC|GRD)/i.test(s.mnemonico)) || pf.selecao[0];
  const chave = pf.rel + "|" + curva.quadro + ":" + curva.mnemonico;
  if (pf.mini && pf.mini.chave === chave) return;
  const r = await chamar(null, "grafico_perfil", pf.rel, [curva], pf.limites[0], pf.limites[1], 600);
  if (!r.ok || !r.curvas.length) return;
  pf.mini = { chave, curva: r.curvas[0] };
  desenharNavegador();
}

function trilhasDe(curvas) {
  const grupos = new Map();
  for (const c of curvas) {
    const fam = pf.familias[c.familia] || {};
    const chave = fam.trilha ? "t" + fam.trilha : "c" + c.quadro + c.mnemonico;
    if (!grupos.has(chave)) grupos.set(chave, { ordem: fam.trilha || 9, curvas: [] });
    grupos.get(chave).curvas.push(c);
  }
  return [...grupos.values()].sort((a, b) => a.ordem - b.ordem);
}

function escalaDe(c) {
  const fam = pf.familias[c.familia] || {};
  let esc = fam.escala ? fam.escala.slice() : null;
  const vals = c.valores.filter((v) => v !== null);
  if (c.familia === "NPHI" && vals.length && vals.sort((a, b) => a - b)[Math.floor(vals.length / 2)] > 1.5) esc = [45, -15];
  if (!esc) {   // sem escala fixa: do 2º ao 98º percentil dos dados visíveis
    const v = c.valores.filter((x) => x !== null).sort((a, b) => a - b);
    esc = v.length ? [v[Math.floor(v.length * 0.02)], v[Math.ceil(v.length * 0.98) - 1]] : [0, 1];
    if (esc[0] === esc[1]) esc = [esc[0] - 1, esc[1] + 1];
  }
  return { min: esc[0], max: esc[1], log: Boolean(fam.log), cor: fam.cor || "#1c2227", tracejado: Boolean(fam.tracejado) };
}

function xDe(v, e, largura) {
  if (v === null) return null;
  let t;
  if (e.log) {
    if (v <= 0) return null;
    t = (Math.log10(v) - Math.log10(e.min)) / (Math.log10(e.max) - Math.log10(e.min));
  } else {
    t = (v - e.min) / (e.max - e.min);
  }
  return Math.max(-2, Math.min(largura + 2, t * largura));
}

function passoGrade(faixa) {
  const alvo = faixa / 8;
  const p = Math.pow(10, Math.floor(Math.log10(alvo)));
  return [1, 2, 5, 10].map((m) => m * p).find((x) => x >= alvo);
}

// 0.64: a altura acompanha a janela (antes, 560 px fixos); sobra sempre espaço para a página rolar.
let ALTURA_TRILHAS = 560;
const PX_POR_MM = 96 / 25.4;          // tela padrão do Windows (96 ppp)

function calcularAlturaTrilhas() {
  // 1.5: na tela cheia, as trilhas ocupam a janela toda (menos o cabeçalho e a linha das legendas)
  if ($("pf-painel") && $("pf-painel").classList.contains("pf-tela-cheia")) {
    return Math.round(Math.max(360, window.innerHeight - 200 - ($("pf-regua").hidden ? 0 : $("pf-regua").offsetHeight)));
  }
  return Math.round(Math.max(360, Math.min(1400, window.innerHeight - 230)));
}

function alternarTelaCheiaPerfil(ligar) {
  const painel = $("pf-painel");
  const sim = ligar === undefined ? !painel.classList.contains("pf-tela-cheia") : ligar;
  painel.classList.toggle("pf-tela-cheia", sim);
  document.body.classList.toggle("sem-rolagem", sim);
  $("pf-tela-cheia").querySelector("span").textContent = sim ? "Sair da tela cheia" : "Tela cheia";
  if (pf.dados.length) desenharTrilhas();
}

function desenharTrilhas() {
  ALTURA_TRILHAS = calcularAlturaTrilhas();
  const box = limpar($("pf-trilhas"));
  const trilhas = trilhasDe(pf.dados);
  if (!trilhas.length) { box.appendChild(el("p", "ajuda", "Marque curvas ao lado para ver o gráfico.")); return; }
  const faixa = pf.base - pf.topo;
  const yDe = (prof) => ((prof - pf.topo) / faixa) * ALTURA_TRILHAS;
  const grade = passoGrade(faixa);

  // navegador: o poço inteiro, com a janela visível marcada (clique ou arraste para ir; a roda anda)
  const nav = el("div", "pf-trilha pf-navegador");
  const cabN = el("div", "pf-cab-trilha", "Poço");
  cabN.title = "O poço inteiro. Clique ou arraste para ir a outra profundidade; a roda do mouse aqui anda pelo poço.";
  nav.appendChild(cabN);
  const cvNav = document.createElement("canvas");
  cvNav.id = "pf-nav";
  nav.appendChild(cvNav);
  box.appendChild(nav);
  // eixo de profundidade
  const eixo = el("div", "pf-trilha pf-eixo");
  eixo.appendChild(el("div", "pf-cab-trilha", "Prof. (m)"));
  const ce = document.createElement("canvas");
  eixo.appendChild(ce);
  box.appendChild(eixo);
  const telas = [[ce, null]];
  // litologia descrita no AGP (amostras de calha): o gabarito para o GR
  let cvLito = null;
  if ((pf.litoAgp || []).length) {
    const dl = el("div", "pf-trilha pf-trilha-lito");
    const cabL = el("div", "pf-cab-trilha");
    cabL.appendChild(el("div", "pf-legenda", `Litol. (${pf.litoFonte})`));
    cabL.title = pf.litoFonte === "AGP" ? "Litologia descrita nas amostras de calha (AGP da ANP). Passe o mouse para ver a rocha."
      : "Litologia da descrição das amostras de calha (PAG, geólogo de poço): a rocha principal de cada amostra.";
    dl.appendChild(cabL);
    cvLito = document.createElement("canvas");
    dl.appendChild(cvLito);
    box.appendChild(dl);
  }
  for (const t of trilhas) {
    const div = el("div", "pf-trilha");
    if (t.curvas.every((c) => (pf.familias[c.familia] || {}).faixa !== undefined)) div.classList.add("pf-trilha-flags");
    const cab = el("div", "pf-cab-trilha");
    for (const c of t.curvas) {
      const e = escalaDe(c);
      c._e = e;
      const fam = pf.familias[c.familia] || {};
      if (fam.faixa !== undefined) {          // trilha de indicadores (reservatório, pay, QC)
        const linha = el("div", "pf-legenda");
        linha.style.borderBottom = `6px solid ${e.cor}`;
        linha.append(el("strong", "", fam.nome));
        cab.appendChild(linha);
        continue;
      }
      // nome em cima (quebra a linha em vez de cortar), escala embaixo
      const linha = el("div", "pf-legenda");
      linha.style.color = e.cor;
      linha.style.borderBottom = `2px ${e.tracejado ? "dashed" : "solid"} ${e.cor}`;
      linha.title = [`${c.mnemonico} (${c.unidade || "—"})`, (pf.familias[c.familia] || {}).nome,
                     `escala ${numero(e.min, 2)} a ${numero(e.max, 2)}${e.log ? " (log)" : ""}`].filter(Boolean).join(" · ");
      comOrigem(linha, /^AV_/.test(c.familia || "") ? "curva.calculada" : "curva.medida", { foco: false });
      const esc = el("div", "pf-escala");
      esc.append(el("span", "", numero(e.min, 2)), el("span", "", numero(e.max, 2)));
      linha.append(el("strong", "", `${c.mnemonico} (${c.unidade || "—"})`), esc);
      cab.appendChild(linha);
    }
    div.appendChild(cab);
    const cv = document.createElement("canvas");
    div.appendChild(cv);
    box.appendChild(div);
    telas.push([cv, t]);
  }
  const geo = trilhasGeoquimica(box);        // rocha_geradora.js: COT, IH e Tmax, se o poço tem
  // cabeçalhos da mesma altura: senão as trilhas começam em alturas diferentes e a profundidade desalinha
  const cabs = [...box.querySelectorAll(".pf-cab-trilha")];
  const altura = Math.max(64, ...cabs.map((c) => c.scrollHeight));
  for (const c of cabs) c.style.height = altura + "px";
  const dpr = window.devicePixelRatio || 1;
  if (cvLito) desenharLitologia(cvLito, yDe, dpr);
  desenharLegendaLitologia();
  desenharNavegador();
  for (const [cv, t] of telas) {
    const w = cv.parentElement.clientWidth;
    cv.width = w * dpr; cv.height = ALTURA_TRILHAS * dpr;
    cv.style.width = w + "px"; cv.style.height = ALTURA_TRILHAS + "px";
    const g = cv.getContext("2d");
    g.scale(dpr, dpr);
    g.fillStyle = "#fff"; g.fillRect(0, 0, w, ALTURA_TRILHAS);
    // linhas de profundidade
    g.strokeStyle = "#e6e4dd"; g.fillStyle = "#5f6b73"; g.font = "11px Consolas, monospace"; g.lineWidth = 1;
    for (let p = Math.ceil(pf.topo / grade) * grade; p <= pf.base; p += grade) {
      const y = Math.round(yDe(p)) + 0.5;
      g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke();
      if (!t) g.fillText(numero(p, grade < 1 ? 1 : 0), 4, y - 2);
    }
    desenharRegua(g, w, yDe);
    if (!t) {          // eixo: nome das unidades do AGP no topo de cada uma
      g.fillStyle = "#2f7d4f"; g.font = "600 10px Segoe UI, system-ui, sans-serif";
      for (const u of pf.toposAgp || []) {
        if (u.tip !== "L" || u.topo < pf.topo || u.topo > pf.base) continue;
        g.fillText(String(u.nome).slice(0, 10), 2, Math.round(yDe(u.topo)) + 10);
      }
      // sem AGP: os topos constatados do RFP (só os que têm nome) dão nome às unidades
      if (!(pf.toposAgp || []).some((u) => u.tip === "L")) {
        g.fillStyle = "#8a5a2b";
        for (const u of (pf.form && pf.form.topos) || []) {
          if (!u.com_nome || u.topo < pf.topo || u.topo > pf.base) continue;
          g.fillText(String(u.nome).replace(/^FM\.?\s*/i, "").slice(0, 10), 2, Math.round(yDe(u.topo)) + 10);
        }
      }
      continue;
    }
    // linhas verticais (décadas nas escalas logarítmicas)
    const e0 = t.curvas[0]._e;
    g.strokeStyle = "#efede7";
    if (e0.log) {
      for (let d = Math.ceil(Math.log10(e0.min)); d <= Math.log10(e0.max); d++) {
        const x = Math.round(xDe(Math.pow(10, d), e0, w)) + 0.5;
        g.beginPath(); g.moveTo(x, 0); g.lineTo(x, ALTURA_TRILHAS); g.stroke();
      }
    } else {
      for (let i = 1; i < 4; i++) { const x = Math.round((w * i) / 4) + 0.5; g.beginPath(); g.moveTo(x, 0); g.lineTo(x, ALTURA_TRILHAS); g.stroke(); }
    }
    desenharFatosNaTrilha(g, w, yDe);
    for (const c of t.curvas) {
      const fam = pf.familias[c.familia] || {};
      if (fam.faixa !== undefined) {          // 1 = pinta a faixa da coluna
        const col = w / 3, x0 = fam.faixa * col;
        g.fillStyle = c._e.cor;
        for (let i = 0; i < c.prof.length - 1; i++) {
          if (c.valores[i] !== 1) continue;
          const y0 = yDe(c.prof[i]), y1 = yDe(c.prof[i + 1]);
          g.fillRect(x0 + 1, y0, col - 2, Math.max(1, y1 - y0));
        }
        continue;
      }
      g.strokeStyle = c._e.cor; g.lineWidth = 1.2;
      g.setLineDash(c._e.tracejado ? [5, 3] : []);
      g.beginPath();
      let aberto = false;
      for (let i = 0; i < c.prof.length; i++) {
        const x = xDe(c.valores[i], c._e, w);
        if (x === null) { aberto = false; continue; }
        const y = yDe(c.prof[i]);
        if (aberto) g.lineTo(x, y); else { g.moveTo(x, y); aberto = true; }
      }
      g.stroke();
      g.setLineDash([]);
    }
    desenharReferenciaGr(g, w, yDe, t);
  }
  desenharTrilhasGeoquimica(geo, yDe, grade);
  ligarInteracao(box, yDe);
}

const CORES_ROCHA = [
  [/ARENITO|AREIA|CONGLOMERADO/, "#f2d16b", "Arenito, conglomerado"],
  [/FOLHELHO|ARGILITO|SILTITO|MARGA/, "#8fa58a", "Folhelho, argilito, siltito"],
  [/CALC|DOLOMIT|COQUINA/, "#8fb8d9", "Calcário, dolomito"], [/EVAPORIT|HALITA|ANIDRITA|SAL/, "#d9a3c9", "Evaporito"],
  [/GRANITO|GNAISSE|EMBASAMENTO|BASALTO|DIABASIO/, "#c98f7a", "Embasamento, ígnea"], [/CARVAO|LINHITO/, "#3d3d3d", "Carvão"],
];
const ROCHA_OUTRA = ["#d5d3cc", "Outra / não classificada"];

function classeRocha(rocha) {
  const r = (rocha || "").toUpperCase();
  for (const [re, cor, nome] of CORES_ROCHA) if (re.test(r)) return [cor, nome];
  return ROCHA_OUTRA;
}

function corRocha(rocha) { return classeRocha(rocha)[0]; }

// Legenda da trilha de litologia: só as classes que aparecem no trecho visível, com as rochas do AGP de cada uma.
function desenharLegendaLitologia() {
  const box = $("pf-lito-legenda");
  if (!box) return;
  const vis = (pf.litoAgp || []).filter((c) => c.topo != null && c.base != null && c.base >= pf.topo && c.topo <= pf.base);
  box.hidden = !vis.length;
  limpar(box);
  if (!vis.length) return;
  box.appendChild(el("strong", "", `Litologia (${pf.litoFonte || "AGP"}):`));
  const classes = new Map();
  for (const c of vis) {
    const [cor, nome] = classeRocha(c.rocha);
    if (!classes.has(nome)) classes.set(nome, { cor, rochas: new Set() });
    classes.get(nome).rochas.add(String(c.rocha || "?").trim());
  }
  const ordem = [...CORES_ROCHA.map((x) => x[2]), ROCHA_OUTRA[1]];
  for (const nome of ordem) {
    const k = classes.get(nome);
    if (!k) continue;
    const s = el("span");
    const i = el("i");
    i.style.background = k.cor;
    s.append(i, document.createTextNode(nome));
    s.title = (pf.litoFonte === "calha" ? "Na calha: " : "No AGP: ") + [...k.rochas].slice(0, 12).join(", ");
    box.appendChild(s);
  }
}

function desenharLitologia(cv, yDe, dpr) {
  const w = cv.parentElement.clientWidth;
  cv.width = w * dpr; cv.height = ALTURA_TRILHAS * dpr;
  cv.style.width = w + "px"; cv.style.height = ALTURA_TRILHAS + "px";
  const g = cv.getContext("2d");
  g.scale(dpr, dpr);
  g.fillStyle = "#fff"; g.fillRect(0, 0, w, ALTURA_TRILHAS);
  for (const c of pf.litoAgp) {
    if (c.topo == null || c.base == null || c.base < pf.topo || c.topo > pf.base) continue;
    const y0 = Math.max(0, yDe(c.topo)), y1 = Math.min(ALTURA_TRILHAS, yDe(c.base));
    g.fillStyle = corRocha(c.rocha);
    g.fillRect(0, y0, w, Math.max(1, y1 - y0));
  }
  cv.onmousemove = (ev) => {
    const prof = pf.topo + (ev.offsetY / ALTURA_TRILHAS) * (pf.base - pf.topo);
    const c = pf.litoAgp.find((x) => x.topo <= prof && prof <= x.base);
    cv.title = c ? `${numero(c.topo, 1)}–${numero(c.base, 1)} m: ${c.rocha} ${c.descricao || ""}${c.formacao ? ` (${c.formacao})` : ""}` : "";
  };
}

// GR limpo e GR da argila da avaliação mostrada: linhas tracejadas na trilha do GR, na janela usada.
function desenharReferenciaGr(g, w, yDe, t) {
  const r = pf.grRef;
  const mostrar = $("av-mostrar") ? $("av-mostrar").checked : true;
  const c = t.curvas.find((x) => x.familia === "GR");
  if (!r || !mostrar || !c) return;
  const y0 = Math.max(0, r.topo != null ? yDe(r.topo) : 0);
  const y1 = Math.min(ALTURA_TRILHAS, r.base != null ? yDe(r.base) : ALTURA_TRILHAS);
  if (y1 <= y0) return;
  g.save();
  g.lineWidth = 1.4;
  g.setLineDash([6, 4]);
  g.font = "600 10px Segoe UI, system-ui, sans-serif";
  for (const [v, cor, rot] of [[r.limpo, "#b8860b", "limpo"], [r.argila, "#4f6b4a", "argila"]]) {
    const x = xDe(v, c._e, w);
    if (x === null) continue;
    g.strokeStyle = cor; g.fillStyle = cor;
    g.beginPath(); g.moveTo(x + 0.5, y0); g.lineTo(x + 0.5, y1); g.stroke();
    g.fillText(`${rot} ${numero(v, 0)}`, Math.min(Math.max(2, x + 3), w - 52), y0 + 12);
  }
  g.restore();
}

function desenharFatosNaTrilha(g, w, yDe) {
  // topos do AGP (ANP): verde tracejado; marcos mais claros
  for (const u of pf.toposAgp || []) {
    if (u.topo < pf.topo || u.topo > pf.base) continue;
    g.strokeStyle = u.tip === "L" ? "#2f7d4f" : "#9bbfa7";
    g.setLineDash([2, 3]); g.lineWidth = 1;
    const y = Math.round(yDe(u.topo)) + 0.5;
    g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke();
    g.setLineDash([]);
  }
  // topos constatados do RFP: marrom tracejado; canhoneados (RFCP): faixa vermelha na borda direita
  const form = pf.form || { topos: [], canhoneados: [] };
  for (const u of form.topos) {
    if (u.topo < pf.topo || u.topo > pf.base) continue;
    g.strokeStyle = "#b08050"; g.setLineDash([1, 3]); g.lineWidth = 1;
    const y = Math.round(yDe(u.topo)) + 0.5;
    g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke();
    g.setLineDash([]);
  }
  for (const c of form.canhoneados) {
    if (c.base < pf.topo || c.topo > pf.base) continue;
    g.fillStyle = "rgba(192, 57, 43, .55)";
    g.fillRect(w - 5, yDe(c.topo), 5, Math.max(2, yDe(c.base) - yDe(c.topo)));
  }
  for (const f of pf.fatos) {
    if (f.prof_topo === null) continue;
    if (f.tipo === "intervalo_alvo" && f.prof_base !== null) {
      g.fillStyle = "rgba(255, 210, 60, .22)";
      g.fillRect(0, yDe(f.prof_topo), w, yDe(f.prof_base) - yDe(f.prof_topo));
    } else {
      g.strokeStyle = f.tipo === "contato_fluido" ? "#2f6fa3" : "#5b2f8f";
      g.setLineDash([4, 3]); g.lineWidth = 1;
      const y = yDe(f.prof_topo);
      g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke();
      g.setLineDash([]);
    }
  }
}

// ------------------------------------------------------------------ leitura de valores (1.5)
// Os valores de todas as curvas numa profundidade, na ordem das trilhas, com cor, unidade e casas decimais legíveis.
function casasLegiveis(v) {
  const a = Math.abs(v);
  return a >= 1000 ? 0 : a >= 100 ? 1 : a >= 10 ? 2 : a >= 1 ? 3 : 4;
}

function leituraEm(prof) {
  const linhas = [];
  for (const t of trilhasDe(pf.dados)) {
    for (const c of t.curvas) {
      let melhor = Infinity, v = null;
      for (let i = 0; i < c.prof.length; i++) {
        const d = Math.abs(c.prof[i] - prof);
        if (d < melhor) { melhor = d; v = c.valores[i]; }
      }
      const fam = pf.familias[c.familia] || {};
      const e = c._e || escalaDe(c);
      linhas.push({ mnem: c.mnemonico, nome: fam.nome || "", unidade: c.unidade || "", cor: e.cor,
                    tracejado: e.tracejado, bandeira: fam.faixa !== undefined,
                    texto: v === null ? "sem leitura" : fam.faixa !== undefined ? (v === 1 ? "sim" : "não")
                                      : numero(v, casasLegiveis(v)) });
    }
  }
  return linhas;
}

function cartaoLeitura(caixa, prof, extra) {
  limpar(caixa);
  const cab = el("div", "pf-leit-cab");
  cab.appendChild(el("strong", "", `${numero(prof, 2)} m`));
  const twt = twtNaProf(prof);
  if (twt !== null) cab.appendChild(el("span", "", `TWT ${numero(twt, 1)} ms`));
  if (pf.regua !== null && pf.regua !== undefined && extra !== "regua") {
    const d = prof - pf.regua;
    cab.appendChild(el("span", "pf-leit-delta", `${d >= 0 ? "+" : "−"}${numero(Math.abs(d), 2)} m da régua`));
  }
  caixa.appendChild(cab);
  const tol = (4 / ALTURA_TRILHAS) * (pf.base - pf.topo);
  const topoAgp = (pf.toposAgp || []).find((u) => Math.abs(u.topo - prof) <= tol);
  if (topoAgp) {
    caixa.appendChild(el("div", "pf-leit-topo", `Topo (AGP): ${topoAgp.nome}` +
      [topoAgp.fonte, topoAgp.qualidade].filter(Boolean).map((x) => ` · ${x}`).join("")));
  }
  if (extra === "regua") {                                   // na barra da régua: em linha, para caber
    const lista = el("div", "pf-regua-lista");
    for (const l of leituraEm(prof)) {
      const item = el("span", "pf-regua-item");
      const nome = el("strong", "", l.mnem);
      nome.style.color = l.cor;
      item.append(nome, document.createTextNode(` ${l.texto}${l.bandeira || !l.unidade ? "" : " " + l.unidade}`));
      if (l.nome) item.title = l.nome;
      lista.appendChild(item);
    }
    caixa.appendChild(lista);
    return;
  }
  const grade = el("div", "pf-leit-grade");
  for (const l of leituraEm(prof)) {
    const amostra = el("span", "pf-leit-amostra");
    amostra.style.borderTop = `2px ${l.tracejado ? "dashed" : "solid"} ${l.cor}`;
    const nome = el("span", "pf-leit-mnem", l.mnem);
    nome.style.color = l.cor;
    if (l.nome) nome.title = l.nome;
    grade.append(amostra, nome, el("span", "pf-leit-valor", l.texto), el("span", "pf-leit-un", l.bandeira ? "" : l.unidade));
  }
  caixa.appendChild(grade);
}

function posicionarCartao(caixa, x, y) {
  const w = caixa.offsetWidth, h = caixa.offsetHeight;
  const esq = x + 16 + w > window.innerWidth - 8 ? x - 16 - w : x + 16;
  const cima = y + 14 + h > window.innerHeight - 8 ? Math.max(8, y - 14 - h) : y + 14;
  caixa.style.left = Math.max(8, esq) + "px";
  caixa.style.top = cima + "px";
}

// Régua: uma profundidade fixada com um clique; a barra acima das trilhas mostra os valores ali.
function desenharRegua(g, w, yDe) {
  if (pf.regua === null || pf.regua === undefined || pf.regua < pf.topo || pf.regua > pf.base) return;
  const y = Math.round(yDe(pf.regua)) + 0.5;
  g.save();
  g.strokeStyle = "#c0392b"; g.lineWidth = 1.6; g.setLineDash([7, 4]);
  g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke();
  g.restore();
}

function mostrarBarraRegua() {
  const barra = $("pf-regua");
  if (!barra) return;
  const tem = pf.regua !== null && pf.regua !== undefined;
  barra.hidden = !tem;
  if (!tem) return;
  limpar(barra);
  const corpo = el("div", "pf-regua-corpo");
  cartaoLeitura(corpo, pf.regua, "regua");
  const tirar = el("button", "link-botao", "Tirar a régua");
  tirar.type = "button";
  tirar.onclick = () => { pf.regua = null; mostrarBarraRegua(); desenharTrilhas(); };
  barra.append(el("span", "pf-regua-rotulo", "Régua"), corpo, tirar);
}

// ------------------------------------------------------------------ mouse e teclado no perfil
// Clique: fixa a régua · arraste: marca um trecho (aproximar ou salvar como intervalo) · dois cliques: aproxima ·
// roda (depois de clicar no perfil): anda · Ctrl + roda: zoom · Shift + roda: rola para o lado.
function ligarInteracao(box, yDe) {
  const faixa = pf.base - pf.topo;
  const profDe = (y) => pf.topo + (y / ALTURA_TRILHAS) * faixa;
  let leitura = $("pf-leitura");
  if (!leitura) { leitura = el("div", "pf-leitura"); leitura.id = "pf-leitura"; document.body.appendChild(leitura); }
  let arraste = null;
  const yNa = (ev) => {
    const cv0 = box.querySelector("canvas");
    return Math.max(0, Math.min(ALTURA_TRILHAS, ev.clientY - cv0.getBoundingClientRect().top));
  };
  const faixaSel = () => {
    let f = $("pf-faixa-sel");
    if (!f) {
      f = el("div", "pf-faixa-sel");
      f.id = "pf-faixa-sel";
      f.appendChild(el("span", "pf-faixa-rotulo"));
    }
    if (f.parentElement !== box) box.appendChild(f);
    return f;
  };
  const mostrarFaixa = (y0, y1) => {
    const f = faixaSel(), cv0 = box.querySelector("canvas");
    const topoCv = cv0.getBoundingClientRect().top - box.getBoundingClientRect().top;
    const a = Math.min(y0, y1), b = Math.max(y0, y1);
    f.style.top = topoCv + a + "px";
    f.style.height = Math.max(1, b - a) + "px";
    f.style.width = box.scrollWidth + "px";
    f.hidden = false;
    f.firstChild.textContent = `${numero(profDe(a), 2)} – ${numero(profDe(b), 2)} m (${numero(profDe(b) - profDe(a), 2)} m)`;
    return f;
  };
  const esconderFaixa = () => {
    const f = $("pf-faixa-sel");
    if (f) f.hidden = true;
    const a = $("pf-acoes-faixa");
    if (a) a.remove();
  };
  // depois de arrastar: o que fazer com o trecho marcado
  const acoesFaixa = (a, b) => {
    const f = mostrarFaixa((a - pf.topo) / faixa * ALTURA_TRILHAS, (b - pf.topo) / faixa * ALTURA_TRILHAS);
    const barra = el("div", "pf-acoes-faixa");
    barra.id = "pf-acoes-faixa";
    const botao = (rotulo, classe, acao) => {
      const x = el("button", classe, rotulo);
      x.type = "button";
      x.onmousedown = (e) => e.stopPropagation();
      x.onclick = (e) => { e.stopPropagation(); acao(); };
      barra.appendChild(x);
      return x;
    };
    botao("Aproximar neste trecho", "btn pequeno", () => { esconderFaixa(); definirJanela(a, b); });
    botao("Salvar como intervalo ou topo…", "btn secundario pequeno", () => {
      esconderFaixa();
      $("pf-int-topo").value = numero(a, 2);
      $("pf-int-base").value = numero(b, 2);
      $("pf-int-nome").scrollIntoView({ block: "center", behavior: "smooth" });
      $("pf-int-nome").focus({ preventScroll: true });
      status(`Trecho ${numero(a, 2)}–${numero(b, 2)} m: escolha o tipo, dê um nome e salve.`, "ok");
    });
    botao("×", "fechar", esconderFaixa).title = "Desmarcar (Esc)";
    barra.style.top = (parseFloat(f.style.top) + parseFloat(f.style.height) + 6) + "px";
    barra.style.left = (box.scrollLeft + 110) + "px";
    box.appendChild(barra);
  };
  box.tabIndex = 0;
  const ativar = (sim) => { pf.ativo = sim; box.classList.toggle("ativo", sim); if (sim) box.focus({ preventScroll: true }); };
  ativar(!!pf.ativo && document.activeElement === box);
  box.onmouseleave = () => { if (arraste) { arraste = null; esconderFaixa(); } leitura.hidden = true; ativar(false); };
  box.onkeydown = (ev) => {
    const k = ev.key;
    if (k === "Escape") {
      if ($("pf-acoes-faixa")) esconderFaixa();
      else if (pf.ativo) ativar(false);
      else return;
    } else if (!pf.ativo) return;
    else if (k === "ArrowDown" || k === "ArrowUp") andarJanela(k === "ArrowDown" ? 0.1 : -0.1);
    else if (k === "ArrowRight" || k === "ArrowLeft") box.scrollLeft += k === "ArrowRight" ? 160 : -160;
    else if (k === "PageDown" || k === "PageUp") andarJanela(k === "PageDown" ? 0.9 : -0.9);
    else if (k === "+" || k === "=") zoomJanela(0.8);
    else if (k === "-") zoomJanela(1.25);
    else return;
    ev.preventDefault();
    ev.stopPropagation();
  };
  for (const cv of box.querySelectorAll("canvas:not(#pf-nav)")) {
    cv.onwheel = (ev) => {
      if (ev.ctrlKey || ev.metaKey) {
        ev.preventDefault();
        zoomJanela(ev.deltaY > 0 ? 1.25 : 0.8, profDe(ev.offsetY));
        return;
      }
      // para o lado (Shift + roda, ou o gesto lateral do touchpad): o navegador rola as trilhas
      if (ev.shiftKey || Math.abs(ev.deltaX) > Math.abs(ev.deltaY)) return;
      if (!pf.ativo) { dicaRodaPerfil(box); return; }                       // deixa a página rolar
      ev.preventDefault();
      andarJanela(0.15 * Math.sign(ev.deltaY));
    };
    cv.onmousedown = (ev) => {
      if (ev.button !== 0) return;
      ev.preventDefault();
      if ($("pf-acoes-faixa")) esconderFaixa();
      ativar(true);
      arraste = { y0: yNa(ev) };
    };
    cv.onmouseup = (ev) => {
      if (!arraste) return;
      const y = yNa(ev);
      const y0 = arraste.y0;
      arraste = null;
      if (Math.abs(y - y0) > 6) {                                   // arrastou: trecho marcado
        acoesFaixa(profDe(Math.min(y0, y)), profDe(Math.max(y0, y)));
      } else {                                                      // clicou: fixa ou tira a régua
        const prof = profDe(y);
        const tol = (5 / ALTURA_TRILHAS) * faixa;
        pf.regua = pf.regua !== null && pf.regua !== undefined && Math.abs(pf.regua - prof) <= tol ? null : prof;
        mostrarBarraRegua();
        desenharTrilhas();
      }
    };
    cv.ondblclick = (ev) => { ev.preventDefault(); pf.regua = null; mostrarBarraRegua(); zoomJanela(0.5, profDe(yNa(ev))); };
    cv.onmouseleave = () => { leitura.hidden = true; };
    cv.onmousemove = (ev) => {
      if (arraste && Math.abs(yNa(ev) - arraste.y0) > 2) mostrarFaixa(arraste.y0, yNa(ev));
      cartaoLeitura(leitura, profDe(yNa(ev)));
      leitura.hidden = false;
      posicionarCartao(leitura, ev.clientX, ev.clientY);
    };
  }
}

// TWT (ms) pelo checkshot do poço, por interpolação entre os níveis (fora deles: nada).
function twtNaProf(prof) {
  const cs = (pf.form && pf.form.checkshot) || [];
  for (let k = 1; k < cs.length; k++) {
    const a = cs[k - 1], b = cs[k];
    if (prof >= a.md && prof <= b.md) return b.md === a.md ? a.twt : a.twt + (b.twt - a.twt) * (prof - a.md) / (b.md - a.md);
  }
  return null;
}

function definirJanela(topo, base) {
  const [lo, hi] = pf.limites;
  let faixa = Math.max(1, Math.min(base - topo, hi - lo));
  topo = Math.max(lo, Math.min(topo, hi - faixa));
  pf.topo = topo;
  pf.base = topo + faixa;
  const b = pf.buf;
  const dentro = b && b.chave === chaveSelecao() && pf.topo >= b.topo - 1e-6 && pf.base <= b.base + 1e-6 &&
                 faixa >= b.faixa * 0.6 && faixa <= b.faixa * 1.5;
  if (dentro) {
    // redesenha já com o que tem; perto da borda da faixa buscada, busca a próxima sem pressa
    cancelAnimationFrame(pf.quadro);
    pf.quadro = requestAnimationFrame(() => { desenharTrilhas(); mostrarJanelaNosCampos(); });
    const folga = b.faixa * 0.25;
    if ((pf.topo - b.topo < folga && b.topo > lo) || (b.base - pf.base < folga && b.base < hi)) atualizarGrafico(false);
  } else {
    atualizarGrafico(false);
  }
}

function andarJanela(fracao) {
  const f = pf.base - pf.topo;
  definirJanela(pf.topo + f * fracao, pf.base + f * fracao);
}

function zoomJanela(fator, centro = (pf.topo + pf.base) / 2) {
  definirJanela(centro - (centro - pf.topo) * fator, centro + (pf.base - centro) * fator);
}

function desenharNavegador() {
  const cv = $("pf-nav");
  if (!cv || !pf.limites) return;
  const dpr = window.devicePixelRatio || 1, w = cv.parentElement.clientWidth, h = ALTURA_TRILHAS;
  cv.width = w * dpr; cv.height = h * dpr; cv.style.width = w + "px"; cv.style.height = h + "px";
  const g = cv.getContext("2d");
  g.scale(dpr, dpr);
  const [lo, hi] = pf.limites, yN = (p) => ((p - lo) / Math.max(hi - lo, 1e-6)) * h;
  g.fillStyle = "#f6f5f1"; g.fillRect(0, 0, w, h);
  const c = pf.mini && pf.mini.curva;
  if (c) {
    const vs = c.valores.filter((v) => v !== null && Number.isFinite(v)).sort((a, b) => a - b);
    if (vs.length) {
      const a = vs[Math.floor(vs.length * 0.02)], b = vs[Math.floor(vs.length * 0.98)] || a + 1;
      g.strokeStyle = "#8a9399"; g.lineWidth = 1; g.beginPath();
      let aberto = false;
      for (let i = 0; i < c.prof.length; i++) {
        const v = c.valores[i];
        if (v === null) { aberto = false; continue; }
        const x = 3 + Math.max(0, Math.min(1, (v - a) / ((b - a) || 1))) * (w - 6), y = yN(c.prof[i]);
        if (aberto) g.lineTo(x, y); else { g.moveTo(x, y); aberto = true; }
      }
      g.stroke();
    }
  }
  const y0 = yN(pf.topo), y1 = yN(pf.base);
  g.fillStyle = "rgba(14, 90, 98, 0.18)"; g.fillRect(0, y0, w, Math.max(3, y1 - y0));
  g.strokeStyle = "#0e5a62"; g.lineWidth = 1.5; g.strokeRect(0.75, y0 + 0.75, w - 1.5, Math.max(3, y1 - y0) - 1.5);
  g.fillStyle = "#5f6b73"; g.font = "9px Consolas, monospace";
  g.fillText(numero(lo, 0), 2, 10); g.fillText(numero(hi, 0), 2, h - 3);
  const irPara = (ev) => {
    const prof = lo + (Math.max(0, Math.min(h, ev.clientY - cv.getBoundingClientRect().top)) / h) * (hi - lo);
    const f = pf.base - pf.topo;
    definirJanela(prof - f / 2, prof + f / 2);
  };
  cv.onmousedown = (ev) => {
    ev.preventDefault();
    irPara(ev);
    const mover = (e) => irPara(e);
    const soltar = () => { window.removeEventListener("mousemove", mover); window.removeEventListener("mouseup", soltar); };
    window.addEventListener("mousemove", mover);
    window.addEventListener("mouseup", soltar);
  };
  cv.onwheel = (ev) => { ev.preventDefault(); andarJanela(0.15 * Math.sign(ev.deltaY || ev.deltaX)); };
}

function lerNumero(id) {
  const v = $(id).value.trim().replace(/\./g, "").replace(",", ".");
  return v === "" ? null : Number(v);
}

// Aviso discreto (uma vez por ida ao perfil) de como rolar a profundidade.
function dicaRodaPerfil(box) {
  if (pf.dicaMostrada && Date.now() - pf.dicaMostrada < 8000) return;
  pf.dicaMostrada = Date.now();
  let d = $("pf-dica-roda");
  if (!d) { d = el("div", "pf-dica-roda"); d.id = "pf-dica-roda"; }
  d.textContent = "Para andar no perfil com a roda: clique nele primeiro. Ctrl + roda: zoom. Shift + roda: rola para o lado.";
  if (d.parentElement !== box) box.appendChild(d);
  d.hidden = false;
  clearTimeout(pf.esperaDica);
  pf.esperaDica = setTimeout(() => { d.hidden = true; }, 2500);
}

// ------------------------------------------------------ fatos e exportação
function desenharFatosPerfil() {
  const box = limpar($("pf-fatos"));
  if (!pf.fatos.length) { box.appendChild(el("p", "ajuda", "Nenhum intervalo ou topo marcado neste poço.")); return; }
  box.appendChild(tabelaFatos(pf.fatos, async (f) => {
    const r = await chamar(null, "remover_fato", f.id);
    if (r.ok) { pf.fatos = pf.fatos.filter((x) => x.id !== f.id); desenharFatosPerfil(); desenharTrilhas(); atualizarIntervalosAv(); }
  }));
}

async function salvarIntervalo(ev) {
  ev.preventDefault();
  const dados = { tipo: $("pf-int-tipo").value, nome: $("pf-int-nome").value,
                  prof_topo: $("pf-int-topo").value.replace(/\./g, ""),
                  prof_base: $("pf-int-base").value.replace(/\./g, "") };
  const r = await chamar(null, "salvar_intervalo", pf.rel, dados);
  if (!r.ok) return;
  pf.fatos.push(r.fato);
  pf.fatos.sort((a, b) => (a.prof_topo ?? 1e12) - (b.prof_topo ?? 1e12));
  $("pf-int-nome").value = $("pf-int-topo").value = $("pf-int-base").value = "";
  desenharFatosPerfil();
  desenharTrilhas();
  atualizarIntervalosAv();
  status(`${TIPOS_FATO[r.fato.tipo]} “${r.fato.nome}” salvo no poço ${r.fato.poco_id}.`, "ok");
}

async function exportarCurvas(formato, botao) {
  const r = await chamar(botao, "exportar_perfil", pf.rel, pf.selecao, formato, $("pf-passo").value.trim());
  if (!r.ok) return;
  $("pf-exportado").textContent = `${r.arquivo}: ${r.curvas} curva(s), ${numero(r.amostras, 0)} profundidades, passo ${numero(r.passo_m, 4)} m.`;
  status("Curvas exportadas.", "ok");
}

function ligarPerfis() {
  ligarAvaliacao();
  ligarSintetico();
  ligar("pf-lote", "onclick", abrirLote);
  ligar("pf-poco-busca", "oninput", filtrarPerfisPorPoco);
  $("pf-padrao").onclick = async () => {
    const r = await chamar(null, "curvas_perfil", pf.rel);
    if (r.ok && r.inventario) { pf.selecao = r.padrao.slice(); desenharListaCurvas(); atualizarGrafico(); }
  };
  $("pf-limpar").onclick = () => { pf.selecao = []; desenharListaCurvas(); atualizarGrafico(); };
  $("pf-busca").oninput = () => pf.inv && desenharListaCurvas();
  $("pf-objetivo").onchange = sugerirCurvas;
  $("pf-aplicar").onclick = () => {
    const a = lerNumero("pf-topo"), b = lerNumero("pf-base");
    if (a !== null && b !== null && b > a) definirJanela(a, b);
  };
  $("pf-tudo").onclick = () => definirJanela(pf.limites[0], pf.limites[1]);
  $("pf-mais").onclick = () => zoomJanela(0.5);
  $("pf-menos").onclick = () => zoomJanela(2);
  $("pf-sobe").onclick = () => andarJanela(-0.9);
  $("pf-desce").onclick = () => andarJanela(0.9);
  $("pf-escala").onchange = () => {
    const n = Number($("pf-escala").value);
    if (!n) return;
    const f = ALTURA_TRILHAS / (PX_POR_MM * 1000 / n), c = (pf.topo + pf.base) / 2;      // metros na tela
    definirJanela(c - f / 2, c + f / 2);
  };
  $("pf-form-int").onsubmit = salvarIntervalo;
  $("pf-las").onclick = () => exportarCurvas("las", $("pf-las"));
  $("pf-tela-cheia").onclick = () => alternarTelaCheiaPerfil();
  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && $("pf-painel").classList.contains("pf-tela-cheia") && !$("pf-acoes-faixa") && !pf.ativo) {
      alternarTelaCheiaPerfil(false);
    }
  });
  $("pf-csv").onclick = () => exportarCurvas("csv", $("pf-csv"));
  window.addEventListener("resize", () => { if (!$("vista-perfis").hidden && pf.dados.length) desenharTrilhas(); });
}
