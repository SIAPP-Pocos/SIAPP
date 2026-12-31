// SIAPP — ficha do poço: permeabilidade relativa, pressão capilar e a, m, n medidos em testemunho (2.5).
// Os valores são os da planilha do laboratório. O que parece errado nela aparece como aviso, sem correção.

const PA_CORES = ["#2a78d6", "#c0392b"];

function fluidosPa(x) { return x.extra.deslocante && x.extra.deslocado ? `${maiuscula(x.extra.deslocante)} → ${x.extra.deslocado.toLowerCase()}` : "—"; }

function maiuscula(t) { return t ? t[0].toUpperCase() + t.slice(1).toLowerCase() : ""; }

function secaoPetrofisicaAvancada(caixa, it, id) {
  const kr = it.perm_relativa || [], pc = it.pressao_capilar || [], el3 = it.eletrica_testemunho || [];
  if (kr.length) {
    const c = el("div");
    c.appendChild(tabelaSimples(["Prof. (m)", "Entra → sai", "k (mD)", "φ (%)", "Começa em (%)", "Sobra (%)", "Maior kr de quem sai (%)",
      "Maior kr de quem entra (%)", "Avisos"],
      kr.map((x) => [numero(x.prof_topo, 2), fluidosPa(x), numero(x.extra.k_md, 2), numero(x.extra.phi_pct, 1), numero(x.extra.extremos.s_ini, 1),
                     numero(x.extra.extremos.deslocado_residual, 1), numero(x.extra.extremos.kr_deslocado_ini, 1),
                     numero(x.extra.extremos.kr_deslocante_fim, 1), x.extra.avisos.length || ""])));
    c.appendChild(curvasPa(kr, "Permeabilidade relativa", (x) => ({
      nomeX: `Saturação de ${x.extra.deslocante.toLowerCase()} (%)`, nomeY: "kr (% da permeabilidade absoluta)", x0: 0, x1: 100, y0: 0,
      series: [{ nome: `kr ${x.extra.deslocante.toLowerCase()} (entra)`, un: "%", pts: x.extra.pontos.map((p) => [p.s, p.kr_deslocante]) },
               { nome: `kr ${x.extra.deslocado.toLowerCase()} (sai)`, un: "%", pts: x.extra.pontos.map((p) => [p.s, p.kr_deslocado]) }] })));
    c.appendChild(comoLer("O laboratório enche o plug com um fluido e o empurra com outro. kr diz quanto da permeabilidade da rocha sobra para cada um, " +
      "conforme a saturação muda. O ponto em que o fluido que sai para de andar é a sobra (saturação residual)."));
    c.appendChild(botaoCurvasPa(id));
    blocoDp(caixa, "Permeabilidade relativa", kr.length, marcarOrigens(c, "petrofisica_avancada"));
  }
  if (pc.length) {
    const comEntrada = pc.some((x) => x.extra.entrada_psi != null);
    const c = el("div");
    c.appendChild(tabelaSimples(["Prof. (m)", "Entra → sai", "Método", "k (mD)", "φ (%)", "Maior pressão (psi)", "Saturação nela (%)",
      ...(comEntrada ? ["Pressão de entrada (psi)"] : []), "Avisos"],
      pc.map((x) => [numero(x.prof_topo, 2), fluidosPa(x), [x.extra.metodo, x.extra.curva].filter(Boolean).join(" · "), numero(x.extra.k_md, 3),
                     numero(x.extra.phi_pct, 1), numero(x.extra.extremos.pc_max_psi, 1), `${numero(x.extra.extremos.s_pc_max, 1)}${x.extra.s_de ? ` (${x.extra.s_de.toLowerCase()})` : ""}`, ...(comEntrada ? [numero(x.extra.entrada_psi, 1)] : []), x.extra.avisos.length || ""])));
    c.appendChild(curvasPa(pc, "Pressão capilar", (x) => {
      const log = /merc/i.test(x.extra.deslocante) || x.extra.deslocante.toLowerCase() === "hg";
      return { nomeX: `Saturação${x.extra.s_de ? " de " + x.extra.s_de.toLowerCase() : ""} (%)`, nomeY: "Pressão capilar (psi)", x0: 0, x1: 100, log,
               y0: log ? null : Math.min(0, ...x.extra.pontos.map((p) => p.pc_psi || 0)),
               series: [{ nome: "Pressão capilar", un: "psi", pts: x.extra.pontos.map((p) => [p.s, log && !(p.pc_psi > 0) ? null : p.pc_psi]) }] };
    }));
    c.appendChild(comoLer("É a pressão a mais que o fluido que entra precisa ter para ocupar os poros. Quanto mais alta a curva, menores os poros. A de " +
      "mercúrio serve para comparar rochas; para água e óleo, gás ou CO₂ no reservatório, ela precisa ser convertida. Num folhelho, a pressão de entrada diz " +
      "quanto ele segura."));
    c.appendChild(botaoCurvasPa(id));
    blocoDp(caixa, "Pressão capilar", pc.length, marcarOrigens(c, "petrofisica_avancada"));
  }
  if (el3.length) {
    const c = el("div");
    c.appendChild(tabelaSimples(["Prof. (m)", "k (mD)", "φ (%)", "a", "m", "n", "Avisos"],
      el3.map((x) => [numero(x.prof_topo, 2), numero(x.extra.k_md, 2), numero(x.extra.phi_pct, 1), numero(x.extra.a, 2), numero(x.extra.m, 2),
                      numero(x.extra.n, 2), x.extra.avisos.length || ""])));
    c.appendChild(avisosPa(el3));
    c.appendChild(comoLer("São os expoentes da equação de Archie, que dá a saturação de água pelos perfis. Em Perfis › Avaliação de formação, o SIAPP mostra " +
      "estes valores ao lado dos campos, e você escolhe se usa."));
    c.appendChild(botaoCurvasPa(id));
    blocoDp(caixa, "Propriedades elétricas (a, m, n)", el3.length, marcarOrigens(c, "petrofisica_avancada"));
  }
}

function avisosPa(lista) {
  const caixa = el("div");
  for (const x of lista) for (const a of x.extra.avisos) caixa.appendChild(el("div", "agp-aviso dp-aviso", `${numero(x.prof_topo, 2)} m: ${a}`));
  return caixa;
}

function botaoCurvasPa(id) {
  const b = el("button", "btn secundario pequeno", "Exportar as curvas (CSV)");
  b.onclick = async () => {
    const r = await chamar(b, "exportar_petrofisica_avancada", id);
    if (r.ok) status(`Curvas de laboratório (${contar(r.pontos, "ponto", "pontos")}) em ${r.arquivo}.`, "ok");
  };
  return b;
}

// Uma curva por vez, escolhida numa lista: juntas, com fluidos e rochas diferentes, não se leem.
function curvasPa(lista, nome, descrever) {
  const caixa = el("div", "pa-curvas"), linha = el("label", "pa-escolha", "Amostra "), sel = el("select");
  sel.setAttribute("aria-label", `Amostra: ${nome}`);
  lista.forEach((x, i) => sel.appendChild(new Option([`${numero(x.prof_topo, 2)} m`, fluidosPa(x), x.extra.k_md != null ? `${numero(x.extra.k_md, 2)} mD` : "",
    x.extra.metodo || "", x.extra.vez ? `${x.extra.vez}ª vez na planilha` : "", x.extra.avisos.length ? "com aviso" : ""].filter(Boolean).join(" · "), i)));
  linha.appendChild(sel);
  const svg = svgEl("svg", { class: "dp-svg pa-svg", role: "img", "aria-label": nome }), legenda = el("div", "dp-legenda pa-legenda"), notas = el("div");
  const desenhar = () => {
    const x = lista[Number(sel.value)], d = descrever(x);
    graficoPa(svg, d, `${numero(x.prof_topo, 2)} m`);
    limpar(legenda);
    if (d.series.length > 1) d.series.forEach((s, k) => {
      if (!s.pts.some((p) => p[1] != null)) return;
      const q = el("span", "pa-cor");
      q.style.background = PA_CORES[k];
      legenda.append(q, ` ${s.nome}  `);
    });
    limpar(notas).append(avisosPa([x]), el("div", "dp-arquivo", x.rel.split("/").pop()));
  };
  sel.onchange = desenhar;
  // começa pela primeira sem aviso
  sel.value = String(Math.max(0, lista.findIndex((x) => !x.extra.avisos.length)));
  desenhar();
  caixa.append(linha, svg, legenda, notas);
  return caixa;
}

// O menor passo redondo (1, 2, 2,5, 5 ou 10 vezes uma potência de 10) que cobre `v`.
function passoRedondoPa(v) {
  if (!(v > 0)) return 0.25;
  const p = 10 ** Math.floor(Math.log10(v));
  return p * [1, 2, 2.5, 5, 10].find((k) => k * p >= v * 0.999);
}

function graficoPa(svg, d, titulo) {
  limpar(svg);
  const W = 460, H = 260, m = { e: 54, d: 12, t: 10, b: 36 };
  svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
  const ys = d.series.flatMap((s) => s.pts.map((p) => p[1])).filter((v) => v != null);
  if (!ys.length) return;
  const lg = (v) => (d.log ? Math.log10(v) : v);
  const y0 = d.log ? Math.floor(lg(Math.min(...ys))) : d.y0, y1 = d.log ? Math.ceil(lg(Math.max(...ys))) : y0 + 4 * passoRedondoPa((Math.max(...ys) - d.y0) / 4);
  const X = escalaLinear(d.x0, d.x1, m.e, W - m.d), Y = escalaLinear(y0, y1, H - m.b, m.t);
  const texto = (x, y, t, ancora) => { const e = svgEl("text", { x, y, "text-anchor": ancora, class: "dp-graf-txt" }); e.textContent = t; svg.appendChild(e); return e; };
  svg.appendChild(svgEl("rect", { x: m.e, y: m.t, width: W - m.e - m.d, height: H - m.t - m.b, class: "dp-graf-area" }));
  const marcas = d.log ? Array.from({ length: y1 - y0 + 1 }, (_, i) => y0 + i) : [0, 1, 2, 3, 4].map((i) => y0 + ((y1 - y0) * i) / 4);
  for (const v of marcas) {
    svg.appendChild(svgEl("line", { x1: m.e, x2: W - m.d, y1: Y(v), y2: Y(v), class: "pa-grade" }));
    const real = d.log ? 10 ** v : v;
    texto(m.e - 4, Y(v) + 3, numero(real, d.log ? Math.max(0, -v) : Math.abs(y1 - y0) < 8 ? 1 : 0), "end");
  }
  for (const v of [0, 20, 40, 60, 80, 100]) texto(X(v), H - m.b + 13, numero(v, 0), "middle");
  texto((m.e + W - m.d) / 2, H - 5, d.nomeX, "middle");
  texto(12, H / 2 - 10, d.nomeY, "middle").setAttribute("transform", `rotate(-90 12 ${H / 2 - 10})`);
  d.series.forEach((s, k) => {
    const pts = s.pts.filter((p) => p[1] != null && p[0] != null);
    svg.appendChild(svgEl("polyline", { points: pts.map(([a, b]) => `${X(a).toFixed(1)},${Y(lg(b)).toFixed(1)}`).join(" "), fill: "none", stroke: PA_CORES[k], "stroke-width": 1.6 }));
    for (const [a, b] of pts) svg.appendChild(svgEl("circle", { cx: X(a), cy: Y(lg(b)), r: 2.2, fill: PA_CORES[k] }));
  });
  const mira = svgEl("circle", { r: 5, fill: "none", stroke: "currentColor", "stroke-width": 1.5, visibility: "hidden" });
  svg.appendChild(mira);
  svg.onmousemove = (ev) => {
    const cx = svg.getBoundingClientRect(), mx = ((ev.clientX - cx.left) / cx.width) * W, my = ((ev.clientY - cx.top) / cx.height) * H;
    let perto = null;
    d.series.forEach((s) => s.pts.forEach((p, i) => {
      if (p[0] == null || p[1] == null) return;
      const q = (X(p[0]) - mx) ** 2 + (Y(lg(p[1])) - my) ** 2;
      if (!perto || q < perto.q) perto = { q, i, p };
    }));
    if (!perto || perto.q > 900) { esconderLeituraGq(); mira.setAttribute("visibility", "hidden"); return; }
    mira.setAttribute("cx", X(perto.p[0])); mira.setAttribute("cy", Y(lg(perto.p[1]))); mira.setAttribute("visibility", "visible");
    lerAmostraEm(titulo, "", [[d.nomeX.replace(" (%)", ""), numero(perto.p[0], 1), "%"],
      ...d.series.filter((s) => s.pts[perto.i][1] != null).map((s) => [s.nome, numero(s.pts[perto.i][1], 2), s.un])], "", ev);
  };
  svg.onmouseleave = () => { esconderLeituraGq(); mira.setAttribute("visibility", "hidden"); };
}

// ------------------------------------------------ Avaliação de formação: a, m e n do laboratório ao lado dos campos
function desenharAmnAv() {
  const p = limpar($("av-amn")), r = av.info && av.info.laboratorio_amn;
  p.hidden = !(r && r.amostras);
  if (p.hidden) return;
  const faixa = (k) => (!r.faixa[k] ? "" : r.faixa[k][0] === r.faixa[k][1] ? `${k} ${numero(r.faixa[k][0], 2)}`
    : `${k} de ${numero(r.faixa[k][0], 2)} a ${numero(r.faixa[k][1], 2)}`);
  const usaveis = ["a", "m", "n"].filter((k) => r.tipico[k] != null);
  p.append(`Medido em ${contar(r.amostras.length, "amostra", "amostras")} de testemunho ` +
    (r.deste_poco ? "deste poço" : `de ${contar(r.pocos.length, "outro poço da bacia", "outros poços da bacia")} (${r.pocos.slice(0, 4).join(", ")}${r.pocos.length > 4 ? "…" : ""})`) +
    `: ${usaveis.map(faixa).join(", ")}. `);
  const b = el("button", "link", `Usar ${usaveis.map((k) => `${k} = ${numero(r.tipico[k], 2)}`).join(", ")}`);
  b.type = "button";
  b.title = "O valor do meio das amostras. Troque se a sua rocha for outra.";
  b.onclick = () => {
    for (const k of usaveis) $("av-" + k).value = textoParam(r.tipico[k]);
    status("a, m e n do laboratório nos campos. Clique em Calcular para usar.", "ok");
  };
  p.appendChild(b);
}
