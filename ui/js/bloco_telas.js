// SIAPP — as cinco telas da Modelagem (Montar, Bloco 3D, Camadas, Validar, Exportar) e a coluna de formações, que é a
// mesma nas quatro últimas: a formação escolhida e as camadas desligadas acompanham a pessoa de uma tela para a outra.
"use strict";

// Cada tela lembra em que visão estava. data-em="tela" ou "tela:visão" diz onde um elemento aparece.
function irTela(tela, visao) {
  if (tela !== "montar" && !bl.modelo) tela = "montar";
  if (bl.tela === "bloco" && tela !== "bloco") destacarNoBloco("");
  if (tela !== bl.tela) $("bl-exportado").textContent = "";
  bl.tela = tela;
  if (visao) bl.vistas[tela] = visao;
  const aqui = `${tela}:${bl.vistas[tela] || ""}`;
  for (const e of $("vista-bloco").querySelectorAll("[data-em]")) {
    e.classList.toggle("fora-da-aba", !e.dataset.em.split(" ").some((x) => x === tela || x === aqui));
  }
  for (const b of document.querySelectorAll(".bl-aba")) {
    const sim = b.dataset.tela === tela;
    b.disabled = b.dataset.tela !== "montar" && !bl.modelo;
    b.title = b.disabled ? "Monte um bloco primeiro" : "";
    b.classList.toggle("ativa", sim);
    if (sim) b.setAttribute("aria-current", "page"); else b.removeAttribute("aria-current");
  }
  for (const b of document.querySelectorAll("[data-subvista]")) marcarBotao(b, b.dataset.subvista === aqui);
  for (const e of document.querySelectorAll(".bl-coluna, #bl-vistas")) e.hidden = !bl.modelo;
  $("bl-painel").hidden = tela === "montar" || !bl.modelo;
  conferirReceita();
  if (!bl.modelo || tela === "montar") return;
  desenharColuna();
  if (tela === "camadas") desenharTelaCamadas();
  if (tela === "validar" && bl.vistas.validar === "ponto") desenharMapaDoPonto();
  if (tela === "exportar") atualizarSaidas();
}

function marcarBotao(b, sim) {
  b.classList.toggle("ativo", sim);
  b.setAttribute("aria-pressed", String(sim));
}

// ---------------------------------------------------------------- receita e aviso de bloco antigo
// Tudo o que muda o resultado. O nome da escala e o ambiente só preenchem o formulário.
function receitaDoBloco() {
  const { escala, ambiente, ...muda } = opcoesBloco();
  return JSON.stringify([[...bl.pocos].sort(), muda]);
}

function conferirReceita() {
  $("bl-velho").hidden = !bl.modelo || receitaDoBloco() === bl.receita;
  if (!bl.modelo) return;
  const m = bl.modelo;
  $("bl-qual").textContent = [`${m.pocos.length} poços`, m.titulo, textoMetodos(m.parametros)].filter(Boolean).join(" · ");
}

// Montar: onde estão os poços escolhidos, antes de haver bloco.
function desenharPocosEscolhidos() {
  const box = limpar($("bl-mapa-pocos")), L = 900, A = 520, m = 46;
  const ps = bl.pocos.filter((id) => bl.onde.has(id)).map((id) => ({ id, lat: bl.onde.get(id)[0], lon: bl.onde.get(id)[1] }));
  $("bl-vazio").hidden = bl.pocos.length > 0;
  $("bl-escolhidos-dica").textContent = !bl.pocos.length ? "" : bl.pocos.length < 3 ? "O bloco precisa de ao menos três poços."
    : "Se algo nos poços pedir decisão, a checagem aparece aqui. Depois de montar, abre o Bloco 3D.";
  if (!ps.length) return;
  const k = Math.cos(ps.reduce((s, p) => s + p.lat, 0) / ps.length * Math.PI / 180);
  const xs = ps.map((p) => p.lon * k), ys = ps.map((p) => p.lat), x0 = Math.min(...xs), y1 = Math.max(...ys);
  const lx = Math.max(...xs) - x0, ly = y1 - Math.min(...ys), e = Math.min((L - 2 * m - 90) / (lx || 1e-6), (A - 2 * m) / (ly || 1e-6), 1e5);
  const dx = (L - 90 - lx * e) / 2, dy = (A - ly * e) / 2;
  const s = noSvg("svg", { viewBox: `0 0 ${L} ${A}`, role: "img", "aria-label": `Posição dos ${ps.length} poços escolhidos` });
  ps.forEach((p, i) => {
    const x = dx + (xs[i] - x0) * e, y = dy + (y1 - ys[i]) * e;
    const c = noSvg("circle", { cx: x, cy: y, r: ps.length > 120 ? 3.5 : 6, class: "pl-ponto dentro" });
    c.appendChild(noSvg("title", {}, p.id));
    s.appendChild(c);
    if (ps.length <= 40) s.appendChild(noSvg("text", { x: x + 10, y: y + 4 }, p.id));
  });
  box.appendChild(s);
}

// ---------------------------------------------------------------- coluna de formações
// De cima para baixo: as unidades da legenda (u) e, no bloco fechado (c), o que só existe nele (água, trecho sem descrição).
function colunaDoBloco() {
  const m = bl.modelo, sol = m.solido && m.solido.ok ? m.solido.camadas : [];
  const lista = m.legenda.map((u) => ({ chave: u.chave, nome: u.nome, cor: u.cor, u, s: m.superficies.find((x) => x.chave === u.chave && x.z) }));
  let antes = -1;
  for (const c of sol) {
    const i = lista.findIndex((x) => x.chave === c.chave);
    if (i >= 0) { lista[i].c = c; antes = i; } else lista.splice(++antes, 0, { chave: c.chave, nome: c.nome, cor: c.cor, c });
  }
  return lista;
}

function escolherInicial(m) {
  const serve = (k) => m.legenda.some((u) => u.chave === k) && m.superficies.some((s) => s.chave === k && s.z);
  if (serve(bl.sel)) return;
  const u = m.legenda.find((x) => serve(x.chave)) || m.legenda[0];
  bl.sel = u ? u.chave : "";
}

const DICA_COLUNA = {
  bloco: "Clique numa formação para destacá-la; clique de novo para voltar. A caixa liga e desliga a camada.",
  "camadas:pocos": "Clique numa formação para destacá-la nos poços. Valores médios.",
  "validar:ponto": "Topo e espessura previstos no ponto marcado.",
  validar: "Metade dos erros da formação fica até este valor.",
  exportar: "A caixa diz o que entra no arquivo.",
};

function desenharColuna() {
  const box = $("bl-unidades"), foco = box.contains(document.activeElement) ? document.activeElement : null;
  const volta = foco && { chave: foco.dataset.chave || foco.dataset.camada, caixa: foco.tagName === "INPUT" };
  limpar(box);
  const comCaixa = bl.tela === "bloco" || bl.tela === "exportar", fechado = bl.modo === "fechado";
  const itens = colunaDoBloco();
  if (bl.modelo.solido && bl.modelo.solido.ok) itens.unshift({ chave: "terreno", nome: "Terreno", terreno: true });
  for (const it of itens) {
    const linha = el("div", "bl-camada"), b = el("button", "bl-camada-b"), cor = el("i"), txt = el("span", "", it.nome);
    b.type = "button";
    b.dataset.camada = it.chave;
    b.disabled = !it.u && !it.terreno;
    if (it.cor) cor.style.background = it.cor; else cor.className = "chao";
    const esp = espessuraMedia(it);
    if (esp) b.style.minHeight = `${Math.max(50, Math.min(96, esp / 4))}px`;
    txt.appendChild(el("small"));
    b.append(cor, txt);
    b.onclick = () => escolherCamada(it.chave);
    linha.appendChild(b);
    // no modo que está na tela, só há o que ligar ou desligar onde a camada existe
    if (comCaixa && !it.terreno && (bl.tela === "exportar" ? it.u : fechado ? it.c : it.u)) {
      const cb = el("input");
      cb.type = "checkbox";
      cb.dataset.chave = it.chave;
      cb.checked = !bl.fora.has(it.chave);
      cb.setAttribute("aria-label", bl.tela === "exportar" ? `Pôr ${it.nome} no arquivo` : `Mostrar ${it.nome}`);
      cb.onchange = () => ligarCamada(it.chave, cb.checked);
      linha.appendChild(cb);
    }
    box.appendChild(linha);
  }
  valoresDaColuna();
  marcarCamada();
  if (volta) {
    const alvo = [...box.querySelectorAll(volta.caixa ? "input" : "button")].find((x) => (x.dataset.chave || x.dataset.camada) === volta.chave);
    if (alvo) alvo.focus();
  }
}

const espessuraMedia = (it) => (it.c && it.c.area_km2 ? it.c.volume_km3 / it.c.area_km2 * 1000 : null);

// O número embaixo de cada nome depende da tela; o resto da coluna não muda.
function valoresDaColuna() {
  if (!bl.modelo) return;
  const aqui = `${bl.tela}:${bl.vistas[bl.tela] || ""}`, porChave = new Map(colunaDoBloco().map((c) => [c.chave, c]));
  const geral = bl.tela === "camadas" && tipoDoMapa(bl.qual).geral;
  $("bl-coluna-dica").textContent = DICA_COLUNA[aqui] || DICA_COLUNA[bl.tela] ||
    (geral ? "Este mapa é o mesmo para todas as formações." : cam.ponto && bl.qual !== "erro" ? "Valores no ponto do mouse." : "Clique numa formação, ou use ↑ e ↓. Valores médios.");
  for (const b of $("bl-unidades").querySelectorAll("[data-camada]")) {
    const it = porChave.get(b.dataset.camada) || { terreno: true, chave: "terreno" };
    const no = b.querySelector("small"), ficha = fichaDaColuna(aqui, it.terreno);
    no.textContent = valorDaCamada(it, aqui);
    if (/\d/.test(no.textContent)) comOrigem(no, ficha, { foco: false });
    else { delete no.dataset.procedencia; no.classList.remove("tem-origem"); }
  }
}

const fichaDaColuna = (aqui, terreno) => (bl.tela === "camadas" && aqui !== "camadas:pocos" && !terreno && FICHA_MAPA[bl.qual] ? FICHA_MAPA[bl.qual] : bl.tela === "camadas" ? (cam.ponto ? "bl.coluna_ponto" : "bl.coluna_media")
  : aqui === "validar:ponto" ? (bl.prog ? "bl.coluna_ponto" : "bl.coluna_media") : bl.tela === "validar" ? "bl.val_mediana" : "bl.coluna_bloco");

// O erro que Validar mede para a formação: o do bloco fechado; sem ele, o das superfícies.
function erroDaUnidade(chave) {
  const v = bl.modelo.validacao && bl.modelo.validacao.unidades.find((x) => x.chave === chave);
  return v && (v.fechado.n ? v.fechado : v.superficie);
}

function valorDaCamada(it, aqui) {
  const m = bl.modelo;
  if (bl.tela === "camadas") return MAPAS_BASE.includes(bl.qual) || aqui === "camadas:pocos" ? textoCotaEspessura(it, cam.ponto) : textoDoTipo(it, cam.ponto);
  if (aqui === "validar:ponto") {
    if (!bl.prog) return textoCotaEspessura(it, null);
    if (it.terreno) return `cota ${numero(bl.prog.terreno, 0)} m`;
    const p = bl.prog.camadas.find((x) => x.chave === it.chave);
    return !p || !p.presente ? "ausente" : `cota ${numero(p.topo, 0)} m · esp. ${numero(p.espessura, 0)} m`;
  }
  if (bl.tela === "validar") {
    if (it.terreno || !it.u) return "";
    const e = erroDaUnidade(it.chave);
    return !m.validacao ? "ainda sem medida" : e && e.n ? `erro ${numero(e.mediana, 1)} m` : "sem comparação";
  }
  if (it.terreno) return `até ${numero(m.solido.cota_topo_max, 0)} m de cota`;
  const c = it.c, s = it.s;
  if (c && (bl.tela === "exportar" || bl.modo === "fechado")) {
    return `${numero(c.area_km2, 1)} km² · espessura máx. ${numero(c.espessura_max_m, 0)} m · ` +
      `${numero(c.volume_km3, c.volume_km3 < 1 ? 3 : 1)} km³` + (it.u ? ` · ${c.n_espessuras} poço(s)` : "") +
      (c.fracao_extrapolada > 0.005 ? ` · ${numero(c.fracao_extrapolada * 100, 0)}% extrapolada` : "");
  }
  if (!it.u) return "só no bloco fechado";
  return s ? `${it.u.n_pocos} poços · ${numero(s.area_km2, 1)} km² · cota ${numero(s.cota_max, 0)} a ${numero(s.cota_min, 0)} m`
    : `${it.u.n_pocos} poço(s) · só nos poços`;
}

function marcarCamada() {
  for (const b of $("bl-unidades").querySelectorAll("[data-camada]")) b.setAttribute("aria-pressed", String(b.dataset.camada === bl.sel));
  marcarLinhasDaCamada();
}

function marcarLinhasDaCamada() {
  for (const tr of $("bl-painel").querySelectorAll("tr[data-camada]")) tr.classList.toggle("escolhida", tr.dataset.camada === bl.sel);
}

function escolherCamada(chave) {
  const mesma = chave === bl.sel;
  bl.sel = chave;
  marcarCamada();
  if (bl.tela === "bloco") destacarNoBloco(mesma && bl.destaque ? "" : chave);
  if (bl.tela === "camadas") camadaMudou();
  if (bl.tela === "validar" && bl.vistas.validar === "ponto") desenharMapaDoPonto();
}

function destacarNoBloco(chave) {
  if (chave === "terreno") chave = "";
  bl.destaque = chave;
  if (window.BlocoVisor && bl.modelo) window.BlocoVisor.destacar(chave);
}

function ligarCamada(chave, sim) {
  if (sim) bl.fora.delete(chave); else bl.fora.add(chave);
  if (window.BlocoVisor) window.BlocoVisor.unidade(chave, sim);
  if (bl.tela === "exportar") atualizarSaidas();
}

function andarNaColuna(passo) {
  const chaves = [...$("bl-unidades").querySelectorAll("[data-camada]:not(:disabled)")].map((b) => b.dataset.camada);
  const nova = chaves[chaves.indexOf(bl.sel) + passo];
  if (nova) escolherCamada(nova);
  return nova;
}

function ligarTelasBloco() {
  for (const b of document.querySelectorAll(".bl-aba")) b.onclick = () => irTela(b.dataset.tela);
  for (const b of document.querySelectorAll("[data-subvista]")) b.onclick = () => irTela(...b.dataset.subvista.split(":"));
  ligar("bl-remontar", "onclick", () => montarBloco());
  $("bl-unidades").addEventListener("keydown", (ev) => {
    if (ev.target.tagName !== "BUTTON" || !["ArrowUp", "ArrowDown"].includes(ev.key)) return;
    ev.preventDefault();
    const nova = andarNaColuna(ev.key === "ArrowDown" ? 1 : -1);
    if (nova) [...$("bl-unidades").querySelectorAll("button")].find((b) => b.dataset.camada === nova).focus();
  });
  desenharPocosEscolhidos();
  irTela("montar");
}
