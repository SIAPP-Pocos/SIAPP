// SIAPP — 6 Modelagem › Camadas: os mapas do bloco (um, dois lado a lado ou todos) e o mapa em que se escolhe um ponto sem
// poço, em Validar. Quem calcula e desenha é o motor (motor/mapas_camadas.py, motor/bloco_mapa2d.py); as miniaturas saem da grade.
"use strict";

// de: bloco dos dados abaixo; tipos: o catálogo dos mapas; carregados: os tipos já lidos; ponto: [leste, norte] sob o mouse, em
// metros; par e lado: os dois mapas comparados e o que muda; intervalos: o que se digitou, por tipo; cortes: cota em destaque, por formação
const cam = { de: "", pedido: null, mapas: [], tipos: [], paletas: [], porCima: {}, carregados: new Set(), grade: null, pocos: [], ponto: null,
              par: [], lado: 0, vez: 0, intervalos: {}, cortes: {}, destacar: false, espera: null };
const MAPAS_BASE = ["topo", "isopaca"];
const MAPAS_QUE_MUDAM = ["erro", "producao"];                   // dependem de Validar e do Acervo: lidos de novo a cada vez
const FICHA_MAPA = {
  profundidade: "bl.mapa_profundidade", inclinacao: "bl.mapa_inclinacao", residuo: "bl.mapa_residuo", net_pay: "bl.mapa_net_pay",
  ntg: "bl.mapa_ntg", porosidade: "bl.mapa_porosidade", agua: "bl.mapa_agua", hpv: "bl.mapa_hpv", distancia: "bl.mapa_distancia",
  incerteza: "bl.mapa_incerteza", erro: "bl.val_mediana", producao: "bl.mapa_producao",
};

// Os mapas de topo e espessura e o catálogo dos outros. De volta à Modelagem, lê de novo: a pessoa pode ter baixado algo no Acervo.
async function carregarMapasDoBloco() {
  const ident = bl.ultimo;
  if (cam.de === ident) return true;
  if (!cam.pedido || cam.pedido.ident !== ident) cam.pedido = { ident, r: chamar(null, "bloco_mapa2d_lista", ident) };
  const r = await cam.pedido.r;
  if (ident !== bl.ultimo) return false;
  if (!r.ok) { cam.pedido = null; return false; }
  if (cam.de === ident) return true;
  if (cam.dono !== ident) Object.assign(cam, { dono: ident, ponto: null, par: [], lado: 0, cortes: {} });
  Object.assign(cam, { de: ident, pedido: null, mapas: r.mapas, tipos: r.tipos, grade: r.grade, pocos: r.pocos, paletas: r.paletas, porCima: r.por_cima,
                       carregados: new Set(MAPAS_BASE) });
  const sp = $("bl-m2d-paleta"), antes = sp.value;
  limpar(sp).append(...r.paletas.map((p) => new Option(p.nome, p.chave)));
  if (antes) sp.value = antes;
  desenharBotoesDosMapas();
  desenharPorCima();
  valoresDaColuna();
  return true;
}

// Os outros tipos só são calculados quando a pessoa pede.
async function carregarTipo(qual) {
  if (cam.carregados.has(qual)) return true;
  const ident = bl.ultimo, r = await chamar(null, "bloco_mapa2d_lista", ident, qual);
  if (!r.ok || ident !== bl.ultimo || cam.de !== ident) return false;
  cam.mapas = cam.mapas.filter((m) => m.tipo !== qual).concat(r.mapas);
  if (!MAPAS_QUE_MUDAM.includes(qual)) cam.carregados.add(qual);
  return true;
}

const tipoDoMapa = (qual) => cam.tipos.find((t) => t.tipo === qual) || { tipo: qual, unidade: "m", casas: 0, paleta: "viridis" };

function mapaDaCamada(chave, qual) {
  if (chave === "terreno" && MAPAS_BASE.includes(qual)) return cam.mapas.find((m) => m.tipo === "terreno");
  const geral = tipoDoMapa(qual).geral;
  return cam.mapas.find((m) => m.tipo === qual && (geral || m.chave === chave));
}

const comUnidade = (v, casas, un) => numero(v, casas) + (un === "°" ? "°" : un ? ` ${un}` : "");
const inteiro = (v) => numero(Math.round(v) || 0, 0);                                    // sem "-0"
const casasDoMapa = (t) => (t.unidade === "m" ? Math.max(1, t.casas) : t.casas);

function desenharBotoesDosMapas() {
  const box = limpar($("bl-qual-mapa"));
  for (const g of new Set(cam.tipos.map((t) => t.grupo))) {
    const d = el("div", "bl-grupo"), linha = el("span", "bl-modos");
    linha.setAttribute("role", "group");
    linha.setAttribute("aria-label", g);
    for (const t of cam.tipos.filter((x) => x.grupo === g)) {
      const b = botaoDialogo(t.botao, "btn secundario pequeno", () => trocarQual(t.tipo));
      b.dataset.qual = t.tipo;
      b.title = t.mostra;
      marcarBotao(b, t.tipo === bl.qual);
      linha.appendChild(b);
    }
    d.append(el("span", "ajuda", g), linha);
    box.appendChild(d);
  }
}

// Falhas e gravimetria: a caixa só fica livre quando há o que mostrar; senão, diz o que falta.
function desenharPorCima() {
  const p = cam.porCima, nf = p.falhas + p.cortam;
  $("bl-m2d-falhas").disabled = !nf;
  $("bl-m2d-falhas-dica").textContent = nf ? "" : "nenhuma perto destes poços";
  $("bl-m2d-grav").disabled = !p.estacoes;
  $("bl-m2d-grav-dica").textContent = p.estacoes ? "" : p.estacoes === 0 ? "nenhuma estação nesta área" : "baixe em 1 Acervo › Camadas geográficas";
}

// O que cada mapa mostra, o que pede e o que este bloco já tem.
function abrirListaDeMapas() {
  const corpo = el("div", "bl-rolar"), t = el("table", "bl-tabela bl-lista-mapas"), cab = el("tr");
  for (const x of ["Mapa", "O que mostra", "O que pede", "Neste bloco"]) cab.appendChild(el("th", "", x));
  t.appendChild(cab);
  for (const c of cam.tipos) {
    const tr = el("tr"), nome = el("td");
    const b = botaoDialogo(c.botao, "btn secundario pequeno", () => { fecharDialogo(); trocarQual(c.tipo); });
    b.dataset.lista = c.tipo;
    nome.appendChild(b);
    tr.append(nome, el("td", "", c.mostra), el("td", "", c.pede),
              el("td", "", !c.n ? "ainda não tem" : c.geral || c.n === c.de ? "pronto" : `pronto em ${c.n} de ${c.de} formações`));
    t.appendChild(tr);
  }
  corpo.appendChild(t);
  corpo.appendChild(el("p", "ajuda", "“Pronto” quer dizer que há mapa com superfície. Nos de Reservatório, com menos de três poços avaliados aparece o valor em cada poço."));
  abrirDialogo("O que cada mapa pede", corpo, [botaoDialogo("Fechar", "btn", fecharDialogo)], "largo");
}

function valorNoPonto(m, [leste, norte]) {
  const g = cam.grade, j = Math.floor((leste - g.xmin) / g.passo_m), i = Math.floor((g.ymax - norte) / g.passo_m);
  return i < 0 || j < 0 || i >= g.ny || j >= g.nx ? null : m.z[i * g.nx + j];
}

// Na coluna: topo e espessura no ponto do mouse ou, sem ele, a média do mapa.
function textoCotaEspessura(it, ponto) {
  if (cam.de !== bl.ultimo) return "";
  const v = (m) => (!m ? null : ponto ? valorNoPonto(m, ponto) : m.media);
  const topo = v(mapaDaCamada(it.chave, "topo")), esp = it.terreno ? null : v(mapaDaCamada(it.chave, "isopaca"));
  if (topo == null && esp == null) return ponto ? "ausente" : it.u ? "sem mapa: poucos poços" : "";
  return [topo == null ? "" : `cota ${numero(topo, 0)} m`, esp == null ? "" : `esp. ${numero(esp, 0)} m`].filter(Boolean).join(" · ");
}

// Na coluna, nos outros mapas: o valor no ponto do mouse ou o resumo do mapa daquela formação.
function textoDoTipo(it, ponto) {
  const t = tipoDoMapa(bl.qual);
  if (cam.de !== bl.ultimo || t.geral || (!it.u && !it.terreno)) return "";
  if (it.terreno) return textoCotaEspessura(it, ponto);
  if (bl.qual === "erro") {
    const e = erroDaUnidade(it.chave);
    return !bl.modelo.validacao ? "ainda sem medida" : e && e.n ? `metade até ${numero(e.mediana, 1)} m` : "sem comparação";
  }
  const m = mapaDaCamada(it.chave, bl.qual);
  if (!m) return t.grupo === "Reservatório" ? "nenhum poço avaliado" : "sem mapa";
  if (!m.z) return `${Object.keys(m.pontos).length} poço(s) avaliado(s), sem mapa`;
  if (ponto) { const v = valorNoPonto(m, ponto); return v == null ? "fora do mapa" : comUnidade(v, t.casas, t.unidade); }
  if (bl.qual === "residuo") return `${inteiro(m.min)} a ${m.max >= 0.5 ? "+" : ""}${inteiro(m.max)} m`;
  return `média ${comUnidade(m.media, t.casas, t.unidade)}`;
}

function opcoesMapa2d(qual = bl.qual, chave = bl.sel) {
  const v = (id) => $("bl-m2d-" + id).value, c = (id) => $("bl-m2d-" + id).checked, um = bl.vistas.camadas === "um";
  return { intervalo: (cam.intervalos[qual] || "").replace(",", "."), rotulo_cada: v("rot"), paleta: v("paleta"), inverter: c("inv"),
           profundidade: c("prof") || c("mesa"), desde_mesa: c("mesa"), preencher: c("preencher"), curvas: c("curvas"), pocos: c("pocos"),
           nomes_pocos: c("nomes"), falhas: c("falhas"), gravimetria: c("grav"), titulo: um ? v("titulo") : "",
           corte: um && cam.destacar && qual === "topo" && chave !== "terreno" ? cam.cortes[chave] : null };
}

async function desenharTelaCamadas() {
  clearTimeout(cam.espera);                      // a cota recém-digitada não pode atropelar o mapa escolhido em seguida
  const vista = bl.vistas.camadas;
  if (cam.ponto) { cam.ponto = null; valoresDaColuna(); }
  if (vista === "pocos") { desenharPocosLado(); carregarMapasDoBloco(); return; }
  if (!(await carregarMapasDoBloco()) || bl.tela !== "camadas" || bl.vistas.camadas !== vista) return;
  if (bl.sel === "terreno" && !MAPAS_BASE.includes(bl.qual)) bl.qual = "topo";       // o terreno só tem um mapa
  const quais = new Set([bl.qual, ...(vista === "dois" ? cam.par.map((p) => p[1]) : [])]), vez = ++cam.vez;
  if ((await Promise.all([...quais].map(carregarTipo))).includes(false) || vez !== cam.vez) return;
  if (vista === "dois" && !cam.par.length) {
    // ao lado do mapa escolhido: o outro mapa da mesma formação ou, se não houver, o da formação seguinte
    const este = mapaDaCamada(bl.sel, bl.qual), q = bl.qual === "topo" && mapaDaCamada(bl.sel, "isopaca") ? "isopaca" : "topo", par = mapaDaCamada(bl.sel, q);
    const k = cam.mapas.indexOf(este), m = par && par !== este ? par : cam.mapas[k + 1] || cam.mapas[k - 1] || este;
    const outra = m ? [m.chave, m.tipo === "terreno" ? bl.qual : m.tipo] : [bl.sel, q];
    cam.par = [[bl.sel, bl.qual], outra];
  }
  if (vista === "dois") cam.par[cam.lado] = [bl.sel, bl.qual];      // a formação escolhida em outra tela também vale aqui
  marcarCamada();
  for (const b of $("bl-qual-mapa").querySelectorAll("[data-qual]")) marcarBotao(b, b.dataset.qual === bl.qual);
  valoresDaColuna();
  if (vista === "um") desenharMapa2d();
  if (vista === "dois") desenharDois();
  if (vista === "todos") desenharTodos();
}

// Outra formação na coluna: troca o mapa que está na tela.
function camadaMudou() {
  if (bl.vistas.camadas === "todos") { irTela("camadas", "um"); return; }
  desenharTelaCamadas();
}

function trocarQual(qual) {
  bl.qual = qual;
  if (bl.sel === "terreno" && !MAPAS_BASE.includes(qual)) bl.sel = bl.modelo.legenda[0].chave;
  desenharTelaCamadas();
}

const nomeDaFormacao = (chave) => (bl.modelo.legenda.find((u) => u.chave === chave) || {}).nome || chave;

function tituloDoMapa(chave, qual) {
  const m = mapaDaCamada(chave, qual), t = m ? m.curto : MAPAS_BASE.includes(qual) ? nomeDaFormacao(chave) : `${tipoDoMapa(qual).botao}: ${nomeDaFormacao(chave)}`;
  return t.charAt(0).toUpperCase() + t.slice(1);
}

function semMapa(chave, qual) {
  if (qual === "erro" && bl.modelo.validacao) return `Não deu para comparar o topo de ${nomeDaFormacao(chave)}: poucos poços têm essa formação.`;
  if (!MAPAS_BASE.includes(qual) && tipoDoMapa(qual).falta) return tipoDoMapa(qual).falta;
  return `${qual === "isopaca" ? "Não há mapa de espessura" : "Não há mapa"} de ${nomeDaFormacao(chave)}: poucos poços do bloco têm essa formação.`;
}

// ---------------------------------------------------------------- um mapa: zoom, arraste e leitura
async function desenharMapa2d() {
  const m = mapaDaCamada(bl.sel, bl.qual), vez = ++cam.vez, ident = bl.ultimo, t = tipoDoMapa(bl.qual);
  desenharSobreOMapa(m);
  $("bl-m2d-vazio").hidden = !!m;
  $("bl-m2d-um").classList.toggle("sem-mapa", !m);
  $("bl-m2d-titulo-mapa").textContent = tituloDoMapa(bl.sel, bl.qual);
  $("bl-m2d-leitura").textContent = LEITURA_M2D;
  if (!m) {
    limpar($("bl-m2d-fig"));
    bl.m2d = null;
    $("bl-m2d-info").textContent = "";
    $("bl-m2d-vazio-texto").textContent = semMapa(bl.sel, bl.qual);
    $("bl-m2d-medir").hidden = bl.qual !== "erro" || !!bl.modelo.validacao;
    return;
  }
  const r = await chamar(null, "bloco_mapa2d", ident, m.nome, opcoesMapa2d(), "");
  if (!r.ok || vez !== cam.vez) return;                         // já escolheram outro
  const mesmoBloco = bl.m2d && bl.m2d.ident === ident;
  colocarSvg($("bl-m2d-fig"), r.svg);
  // os mapas de um bloco têm a mesma moldura: trocar de camada mantém o zoom, para comparar o mesmo lugar
  bl.m2d = { nome: m.nome, ident, leitura: r.leitura, vista: mesmoBloco ? bl.m2d.vista : null };
  const c = casasDoMapa(t), un = t.unidade, info = $("bl-m2d-info");
  info.textContent = m.z ? `De ${numero(r.min, c)} a ${comUnidade(r.max, c, un)}, ${r.n_curvas} curvas a cada ` +
    `${comUnidade(r.intervalo_m, casasDoPasso(r.intervalo_m), un)}.` : `${r.n_pontos} poço(s) com valor.`;
  comOrigem(info, FICHA_MAPA[m.tipo] || "bl.mapa_topo_esp");
  if (r.corte) {
    $("bl-m2d-area").textContent = `Acima de ${numero(r.corte.cota, 0)} m: ${numero(r.corte.area_km2, 1)} km² e ${r.corte.pocos} poço(s).`;
    comOrigem($("bl-m2d-area"), "bl.corte_area");
  }
  if (bl.m2d.vista) aplicarVistaM2d(); else ajustarM2d();
}
const casasDoPasso = (v) => [0, 1, 2, 3].find((c) => Math.abs(v * 10 ** c - Math.round(v * 10 ** c)) < 1e-6) ?? 4;

// Ao lado do mapa: o que ele mostra, de onde vem e o que pede; no topo, o destaque de uma cota.
function desenharSobreOMapa(m) {
  const box = limpar($("bl-m2d-sobre")), t = tipoDoMapa(bl.qual), terreno = bl.sel === "terreno";
  if (m && m.pontos && !m.z && t.grupo === "Reservatório") {
    box.append(el("h3", "", "Sem superfície, só os poços"),
      el("p", "ajuda", `${Object.keys(m.pontos).length} poço(s) com esta formação avaliada. São poucos, ou estão quase em linha, para desenhar uma superfície. ` +
        "O número ao lado do poço é o valor dele."));
  }
  const textos = terreno ? [["O que mostra", "A altitude do terreno e, no mar, a cota do fundo."], ["De onde vem", "Cadastro da ANP e altura da mesa rotativa."]]
    : [["O que mostra", t.mostra], ["De onde vem", t.vem], ["O que pede", t.pede]];
  for (const [h, p] of textos) if (p) box.append(el("h3", "", h), el("p", "ajuda", p));
  const pode = Boolean(m) && bl.qual === "topo" && !terreno;
  $("bl-m2d-corte").hidden = !pode;
  $("bl-m2d-unidade").textContent = t.unidade ? `(${t.unidade === "°" ? "graus" : t.unidade})` : "";
  $("bl-m2d-int").value = cam.intervalos[bl.qual] || "";
  $("bl-m2d-area").textContent = "";
  if (!pode) return;
  const a = Math.ceil(m.min), b = Math.floor(m.max), rg = $("bl-m2d-corte-regua");
  if (cam.cortes[bl.sel] == null) cam.cortes[bl.sel] = Math.round(m.min + (m.max - m.min) * 0.72);
  Object.assign(rg, { min: a, max: Math.max(a, b), value: cam.cortes[bl.sel] });
  $("bl-m2d-destacar").checked = cam.destacar;
  $("bl-m2d-corte-campos").hidden = !cam.destacar;
  if (document.activeElement !== $("bl-m2d-corte-cota")) $("bl-m2d-corte-cota").value = numero(cam.cortes[bl.sel], 0);
}

function mudarCorte(texto) {
  const v = Number(String(texto).replace(/\./g, "").replace(",", ".").replace("−", "-"));
  if (!String(texto).trim() || !Number.isFinite(v)) return;
  cam.cortes[bl.sel] = v;
  clearTimeout(cam.espera);
  cam.espera = setTimeout(desenharMapa2d, 120);
}

const LEITURA_M2D = "Passe o mouse para ler o ponto na coluna. Arraste para mover; Ctrl + roda dá zoom.";

function tamanhoSvgM2d() {
  const svg = $("bl-m2d-fig").querySelector("svg");
  if (!svg) return null;
  const vb = svg.viewBox.baseVal;
  return { w: vb.width || svg.width.baseVal.value, h: vb.height || svg.height.baseVal.value, svg };
}

function aplicarVistaM2d() {
  const t = tamanhoSvgM2d(), v = bl.m2d && bl.m2d.vista;
  if (!t || !v) return;
  t.svg.setAttribute("width", t.w);
  t.svg.setAttribute("height", t.h);
  $("bl-m2d-fig").style.transform = `translate(${v.tx}px, ${v.ty}px) scale(${v.s})`;
}

function ajustarM2d() {
  const t = tamanhoSvgM2d(), caixa = $("bl-m2d-vista");
  if (!t || !bl.m2d || !caixa.clientWidth) return;
  const W = caixa.clientWidth, H = caixa.clientHeight;
  const s = Math.min(W / t.w, H / t.h);
  bl.m2d.vista = { s, tx: (W - t.w * s) / 2, ty: (H - t.h * s) / 2 };
  aplicarVistaM2d();
}

function zoomM2d(fator, px, py) {
  const v = bl.m2d && bl.m2d.vista, caixa = $("bl-m2d-vista");
  if (!v) return;
  if (px === undefined) { px = caixa.clientWidth / 2; py = caixa.clientHeight / 2; }
  const s = Math.max(0.2, Math.min(40, v.s * fator)), k = s / v.s;
  v.tx = px - (px - v.tx) * k;
  v.ty = py - (py - v.ty) * k;
  v.s = s;
  aplicarVistaM2d();
}

// Onde o mouse está, em metros do mapa; null fora da área desenhada. Vale com qualquer zoom.
function pontoNoMapa(ev, svg, L) {
  const p = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(svg.getScreenCTM().inverse());
  if (p.x < L.x0 || p.y < L.y0 || p.x > L.x0 + L.larg || p.y > L.y0 + L.alt) return null;
  return [L.xmin + (p.x - L.x0) / L.esc, L.ymax - (p.y - L.y0) / L.esc];
}

function lerM2d(ev) {
  const t = tamanhoSvgM2d(), L = bl.m2d && bl.m2d.leitura, saida = $("bl-m2d-leitura");
  if (!L || !t) return;
  const ponto = pontoNoMapa(ev, t.svg, L);
  cam.ponto = ponto;
  valoresDaColuna();
  if (!ponto) { saida.textContent = LEITURA_M2D; return; }
  const [x, y] = ponto, perto = L.pocos.find((p) => Math.hypot(p.x - x, p.y - y) * L.esc * bl.m2d.vista.s < 9);
  const tipo = tipoDoMapa(bl.qual), j = Math.min(L.nx - 1, Math.floor((x - L.xmin) / L.passo_m)), i = Math.min(L.ny - 1, Math.floor((L.ymax - y) / L.passo_m));
  const z = L.z && L.z[i * L.nx + j], valor = !L.z ? "" : z == null ? "sem valor" : comUnidade(z, casasDoMapa(tipo), tipo.unidade);
  saida.textContent = [`Leste ${numero(x, 0)} m · Norte ${numero(y, 0)} m`, valor, perto && `poço ${perto.nome}`, perto && perto.texto].filter(Boolean).join(" · ");
}

function semPonto() {
  if (!cam.ponto) return;
  cam.ponto = null;
  $("bl-m2d-leitura").textContent = LEITURA_M2D;
  valoresDaColuna();
  for (const c of document.querySelectorAll("#bl-dois .bl-cruz")) c.remove();
}

function ligarMapa2dVista() {
  const caixa = $("bl-m2d-vista");
  let arraste = null;
  caixa.onwheel = (ev) => {
    if (!(ev.ctrlKey || ev.metaKey)) return;                 // sem Ctrl, a página rola
    ev.preventDefault();
    const r = caixa.getBoundingClientRect();
    zoomM2d(ev.deltaY > 0 ? 0.8 : 1.25, ev.clientX - r.left, ev.clientY - r.top);
  };
  caixa.onmousedown = (ev) => {
    if (!bl.m2d || !bl.m2d.vista) return;
    ev.preventDefault();
    caixa.focus({ preventScroll: true });
    arraste = { x: ev.clientX, y: ev.clientY, tx: bl.m2d.vista.tx, ty: bl.m2d.vista.ty };
    caixa.classList.add("arrastando");
  };
  window.addEventListener("mousemove", (ev) => {
    if (!arraste || !bl.m2d || !bl.m2d.vista) return;
    bl.m2d.vista.tx = arraste.tx + ev.clientX - arraste.x;
    bl.m2d.vista.ty = arraste.ty + ev.clientY - arraste.y;
    aplicarVistaM2d();
  });
  window.addEventListener("mouseup", () => { arraste = null; caixa.classList.remove("arrastando"); });
  caixa.onmousemove = lerM2d;
  caixa.onmouseleave = semPonto;
  caixa.ondblclick = (ev) => {
    const r = caixa.getBoundingClientRect();
    if (ev.shiftKey) ajustarM2d(); else zoomM2d(2, ev.clientX - r.left, ev.clientY - r.top);
  };
  caixa.onkeydown = (ev) => {
    const k = ev.key;
    if (k === "+" || k === "=") zoomM2d(1.25);
    else if (k === "-") zoomM2d(0.8);
    else if (k === "0") ajustarM2d();
    else if (k === "[" || k === "ArrowUp") andarNaColuna(-1);
    else if (k === "]" || k === "ArrowDown") andarNaColuna(1);
    else return;
    ev.preventDefault();
  };
  ligar("bl-m2d-mais", "onclick", () => zoomM2d(1.5));
  ligar("bl-m2d-menos", "onclick", () => zoomM2d(1 / 1.5));
  ligar("bl-m2d-ajustar", "onclick", ajustarM2d);
  window.addEventListener("resize", () => { if (bl.m2d && bl.tela === "camadas" && bl.vistas.camadas === "um") ajustarM2d(); });
}

// ---------------------------------------------------------------- dois mapas, com a cruz no mesmo ponto
function desenharCruz(svg, L, ponto) {
  for (const c of svg.querySelectorAll(".bl-cruz")) c.remove();
  if (!ponto) return;
  const x = L.x0 + (ponto[0] - L.xmin) * L.esc, y = L.y0 + (L.ymax - ponto[1]) * L.esc;
  svg.appendChild(noSvg("path", { class: "bl-cruz", d: `M${x - 14} ${y}H${x + 14}M${x} ${y - 14}V${y + 14}` }));
}

async function desenharDois() {
  const vez = ++cam.vez, ident = bl.ultimo, prontos = [], box = $("bl-dois");
  const rs = await Promise.all(cam.par.map(([chave, qual]) => {
    const m = mapaDaCamada(chave, qual);
    return m ? chamar(null, "bloco_mapa2d", ident, m.nome, opcoesMapa2d(qual, chave), "") : null;
  }));
  if (vez !== cam.vez) return;
  limpar(box);
  cam.par.forEach(([chave, qual], i) => {
    const s = el("section", i === cam.lado ? "atual" : ""), cab = el("div", "bl-parte-cab"), fig = el("div", "bl-dois-fig");
    const escolher = () => { if (cam.lado !== i) { cam.lado = i; [bl.sel, bl.qual] = cam.par[i]; desenharTelaCamadas(); } };
    const nome = botaoDialogo(tituloDoMapa(chave, qual), "bl-dois-nome", escolher);
    nome.setAttribute("aria-pressed", String(i === cam.lado));
    nome.title = "Mudar este mapa pela coluna ou pelos botões";
    cab.appendChild(nome);
    s.append(cab, fig);
    s.onclick = escolher;
    box.appendChild(s);
    const r = rs[i];
    if (!r) { fig.appendChild(el("p", "ajuda", semMapa(chave, qual))); return; }
    if (!r.ok) return;
    colocarSvg(fig, r.svg);
    const svg = fig.querySelector("svg");
    prontos.push([svg, r.leitura]);
    svg.onmousemove = (ev) => {
      cam.ponto = pontoNoMapa(ev, svg, r.leitura);
      for (const [q, L] of prontos) desenharCruz(q, L, cam.ponto);
      valoresDaColuna();
    };
    svg.onmouseleave = semPonto;
  });
}

// ---------------------------------------------------------------- todos os mapas, em miniatura
async function desenharTodos() {
  const box = limpar($("bl-todos")), t = tipoDoMapa(bl.qual), vez = ++cam.vez, ident = bl.ultimo;
  const chaves = t.geral ? [""] : colunaDoBloco().filter((c) => c.u).map((c) => c.chave);
  if (bl.qual === "topo" && mapaDaCamada("terreno", "topo")) chaves.unshift("terreno");
  const mapas = chaves.map((c) => mapaDaCamada(c, bl.qual)).filter(Boolean);
  if (t.geral && mapas.length) box.appendChild(el("p", "ajuda", "Este mapa é o mesmo para todas as formações."));
  if (!mapas.length) box.appendChild(el("p", "ajuda", t.falta || "Este bloco não tem mapas deste tipo."));
  for (const m of mapas) {
    const b = botaoDialogo("", "bl-mini", () => { if (m.chave) bl.sel = m.chave; irTela("camadas", "um"); });
    b.dataset.mapa = m.nome;
    const fig = m.z ? el("canvas") : el("span", "bl-mini-fig");
    b.append(el("span", "", tituloDoMapa(m.chave, bl.qual)), fig,
             el("small", "", m.z ? `${m.tipo === "residuo" ? inteiro(m.min) : numero(m.min, t.casas)} a ${comUnidade(m.max, t.casas, t.unidade)}` : `${Object.keys(m.pontos).length} poço(s) com valor`));
    box.appendChild(b);
    if (m.z) { miniatura(fig, m); continue; }
    // sem superfície: a figura é a do mapa grande, com os círculos ou os números nos poços
    chamar(null, "bloco_mapa2d", ident, m.nome, { ...opcoesMapa2d(bl.qual, m.chave), nomes_pocos: false }, "")
      .then((r) => { if (r.ok && vez === cam.vez) colocarSvg(fig, r.svg); });
  }
}

function corNaPaleta(t, qual) {
  const op = opcoesMapa2d(), chave = op.paleta && op.paleta !== "auto" ? op.paleta : tipoDoMapa(qual).paleta;
  const p = (cam.paletas.find((x) => x.chave === chave) || cam.paletas[1]).cores;
  const f = Math.max(0, Math.min(1, op.inverter ? 1 - t : t)) * (p.length - 1), k = Math.min(p.length - 2, Math.floor(f));
  const c = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)), a = c(p[k]), b = c(p[k + 1]);
  return a.map((v, i) => Math.round(v + (f - k) * (b[i] - v)));
}

function miniatura(cv, m) {
  const { nx, ny, passo_m: passo, xmin, ymax } = cam.grade, e = Math.min(440 / nx, 320 / ny), c = cv.getContext("2d");
  cv.width = 440;
  cv.height = 320;
  const dx = (440 - nx * e) / 2, dy = (320 - ny * e) / 2, o = el("canvas");
  o.width = nx;
  o.height = ny;
  const q = o.getContext("2d"), im = q.createImageData(nx, ny), [de, ate] = m.faixa, faixa = ate - de || 1;
  if ($("bl-m2d-preencher").checked) m.z.forEach((v, i) => { if (v !== null) im.data.set([...corNaPaleta((v - de) / faixa, m.tipo), 255], i * 4); });
  q.putImageData(im, 0, 0);
  c.imageSmoothingEnabled = false;
  c.drawImage(o, dx, dy, nx * e, ny * e);
  if ($("bl-m2d-curvas").checked && m.max > m.min) curvasDaMiniatura(c, m, dx, dy, e);
  if (!$("bl-m2d-pocos").checked) return;
  c.fillStyle = "#fff";
  c.strokeStyle = "#1c2227";
  c.lineWidth = 1.5;
  for (const p of cam.pocos) {
    c.beginPath();
    c.arc(dx + (p.x - xmin) / passo * e, dy + (ymax - p.y) / passo * e, cam.pocos.length > 80 ? 2 : 4, 0, 7);
    c.fill();
    c.stroke();
  }
}

// Umas seis curvas, sem rótulo: na miniatura, elas só dão a forma. As curvas de verdade são as do mapa grande.
function curvasDaMiniatura(c, m, dx, dy, e) {
  const { nx, ny } = cam.grade, z = m.z, passo = (m.max - m.min) / 7;
  c.strokeStyle = "rgba(28, 34, 39, .7)";
  c.lineWidth = 1.2;
  c.beginPath();
  for (let n = 1; n < 7; n++) {
    const nivel = m.min + n * passo;
    for (let i = 0; i < ny - 1; i++) {
      for (let j = 0; j < nx - 1; j++) {
        const v = [z[i * nx + j], z[i * nx + j + 1], z[(i + 1) * nx + j + 1], z[(i + 1) * nx + j]];
        if (v.includes(null)) continue;
        const canto = [[j, i], [j + 1, i], [j + 1, i + 1], [j, i + 1]], corta = [];
        for (let a = 0; a < 4; a++) {
          const b = (a + 1) % 4;
          if (v[a] > nivel === v[b] > nivel) continue;
          const f = (nivel - v[a]) / (v[b] - v[a]);
          corta.push(canto[a].map((q, k) => q + f * (canto[b][k] - q) + 0.5));
        }
        for (let k = 0; k + 1 < corta.length; k += 2) {
          c.moveTo(dx + corta[k][0] * e, dy + corta[k][1] * e);
          c.lineTo(dx + corta[k + 1][0] * e, dy + corta[k + 1][1] * e);
        }
      }
    }
  }
  c.stroke();
}

// ---------------------------------------------------------------- Validar: o ponto sem poço, escolhido no mapa
async function desenharMapaDoPonto() {
  if (bl.tela !== "validar" || bl.vistas.validar !== "ponto") return;
  const box = $("bl-mapa-ponto");
  if (!(await carregarMapasDoBloco())) return;
  const m = mapaDaCamada(bl.sel, "topo") || cam.mapas.find((x) => x.tipo === "topo"), vez = ++cam.vez;
  if (!m) { limpar(box); return; }
  const r = await chamar(null, "bloco_mapa2d", bl.ultimo, m.nome, { ...opcoesMapa2d("topo"), profundidade: false, desde_mesa: false, titulo: "", corte: null }, "");
  if (!r.ok || vez !== cam.vez) return;
  colocarSvg(box, r.svg);
  const svg = box.querySelector("svg"), temSolido = !!(bl.modelo.solido && bl.modelo.solido.ok);
  desenharCruz(svg, r.leitura, bl.prog && [bl.prog.leste, bl.prog.norte]);
  svg.onclick = (ev) => {
    const p = temSolido && pontoNoMapa(ev, svg, r.leitura);
    if (p) preverBloco({ leste: p[0], norte: p[1] });
  };
}

// ---------------------------------------------------------------- salvar e ligar
async function salvarMapa(botao) {
  if (!(await carregarMapasDoBloco()) || !(await carregarTipo(bl.qual))) return;
  const m = mapaDaCamada(bl.sel, bl.qual);
  if (!m) { status(semMapa(bl.sel, bl.qual), "erro"); return; }
  const r = await chamar(botao, "bloco_mapa2d", bl.ultimo, m.nome, opcoesMapa2d(), botao.dataset.salvaMapa);
  if (!r.ok) return;
  $("bl-exportado").textContent = `Salvo na pasta do projeto: ${r.arquivo}`;
  status(`Mapa salvo: ${r.arquivo}`, "ok");
}

function ligarMapasDoBloco() {
  ligarMapa2dVista();
  ligar("bl-m2d-lista", "onclick", abrirListaDeMapas);
  ligar("bl-m2d-medir", "onclick", () => irTela("validar", "erro"));
  ligar("bl-m2d-int", "onchange", () => { cam.intervalos[bl.qual] = $("bl-m2d-int").value.trim(); desenharTelaCamadas(); });
  ligar("bl-m2d-destacar", "onchange", () => { cam.destacar = $("bl-m2d-destacar").checked; desenharMapa2d(); });
  ligar("bl-m2d-corte-regua", "oninput", () => { $("bl-m2d-corte-cota").value = numero(Number($("bl-m2d-corte-regua").value), 0); mudarCorte($("bl-m2d-corte-regua").value); });
  ligar("bl-m2d-corte-cota", "onchange", () => mudarCorte($("bl-m2d-corte-cota").value));
  for (const b of document.querySelectorAll("[data-salva-mapa]")) b.onclick = () => salvarMapa(b);
  for (const id of ["rot", "paleta", "prof", "mesa", "inv", "preencher", "curvas", "pocos", "nomes", "falhas", "grav", "titulo"]) {
    ligar("bl-m2d-" + id, "onchange", () => desenharTelaCamadas());
  }
}
