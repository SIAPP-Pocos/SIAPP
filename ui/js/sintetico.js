// SIAPP — sismograma sintético, na aba Perfis (motor/sintetico.py).
"use strict";

const si = { rel: null, info: null, dados: null, params: null, vez: 0 };
const SI_GARDNER = "gardner";

async function carregarSintetico() {
  const rel = pf.rel, vez = ++si.vez;
  si.rel = rel;
  si.info = si.dados = null;
  limpar($("si-resultado"));
  const r = await chamar(null, "sintetico_info", rel);
  if (vez !== si.vez) return;
  $("si-form").hidden = true;
  $("si-falta").hidden = false;
  if (!r.ok) { $("si-falta").textContent = r.erro; return; }
  if (!r.curvas.DT.length) {
    $("si-falta").textContent = "Nenhum perfil aberto deste poço tem sônico (DT, DTCO, AC…). Se houver outro arquivo do poço na lista, abra-o e volte aqui.";
    return;
  }
  si.info = r;
  $("si-falta").hidden = true;
  $("si-form").hidden = false;
  const rotulo = (c) => `${c.mnemonico} · ${numero(c.topo_m, 0)}–${numero(c.base_m, 0)} m · ${c.arquivo}`;
  for (const [id, fam] of [["si-dt", "DT"], ["si-rho", "RHOB"]]) {
    const s = limpar($(id));
    r.curvas[fam].forEach((c, k) => s.appendChild(new Option(rotulo(c), String(k))));
  }
  $("si-rho").appendChild(new Option("estimar do sônico (Gardner)", SI_GARDNER));
  if (!r.curvas.RHOB.length) $("si-rho").value = SI_GARDNER;
  $("si-f").value = numero(r.frequencia, 1);
  $("si-topo").value = $("si-base").value = "";
  $("si-tempo").textContent = r.checkshot > 1
    ? (r.fonte_tempo === "agp" ? `O AGP deste poço traz uma tabela de tempo (${r.checkshot} níveis bons): o tempo será amarrado a ela.`
      : `Este poço tem sísmica de poço (${r.checkshot} níveis): o tempo será amarrado a ela.`)
    : "Este poço não tem sísmica de poço lida: o tempo começará em zero no topo do perfil. Dá para comparar a forma com a sísmica, não o tempo.";
}

function parametrosSintetico() {
  const c = si.info.curvas, rho = $("si-rho").value, n = (id) => { const v = lerNumero(id); return v === null ? "" : v; };
  return { DT: c.DT[Number($("si-dt").value)], RHOB: rho === SI_GARDNER ? null : c.RHOB[Number(rho)], gardner: rho === SI_GARDNER,
           frequencia: $("si-f").value.trim(), polaridade: $("si-pol").value, topo: n("si-topo"), base: n("si-base") };
}

async function calcularSintetico() {
  const rel = si.rel, params = parametrosSintetico();
  const r = await chamar($("si-calcular"), "sintetico_calcular", rel, params);
  if (!r.ok || rel !== si.rel) return;
  si.dados = r.sismograma;
  si.params = params;
  mostrarSintetico();
  status(`Sismograma sintético de ${r.poco} calculado.`, "ok");
}

function mostrarSintetico() {
  const d = si.dados, box = limpar($("si-resultado"));
  if (d.avisos.length) {
    const ul = el("ul", "si-avisos");
    for (const a of d.avisos) ul.appendChild(el("li", "", a));
    box.appendChild(ul);
  }
  box.appendChild(el("p", "si-resumo", `Com ${numero(d.frequencia, 1)} Hz e velocidade média de ${numero(d.v_media, 0)} m/s, a sísmica separa ` +
    `topo e base de camadas com mais de ${numero(d.resolucao_m, 0)} m, aproximadamente.`));
  const rolo = el("div", "si-rolo");
  rolo.appendChild(desenhoSintetico(d));
  const leitura = el("p", "ajuda si-leitura", "Passe o mouse no desenho para ler os valores.");
  leitura.id = "si-leitura";
  box.append(rolo, leitura);
  const memo = { tipo: "sintetico", argumentos: { rel: si.rel, parametros: si.params } };
  if (d.topos.length) {
    const t = tabelaSimples(["Topo", "Fonte", "Prof. (m)", "TWT (ms)", "Z acima", "Z abaixo", "R", "Reflexo", "Espessura mínima (m)"],
      d.topos.map((x) => [x.nome, x.fonte, numero(x.md, 1), numero(x.twt, 0), numero(x.z_acima, 0), numero(x.z_abaixo, 0), numero(x.r, 3),
        x.reflexo ? `${x.reflexo}, ${x.forca}` : "sem perfil no topo", numero(x.resolucao_m, 0)]), "si-topos");
    box.appendChild(marcarOrigens(t, "sintetico", { memorial: memo }));
    box.appendChild(comoLer("Um topo com reflexo forte costuma dar para seguir na sísmica; um fraco se perde entre os vizinhos. Um pico " +
      "quer dizer que a rocha de baixo tem impedância maior (na polaridade normal). O reflexo soma as camadas próximas, por isso pode " +
      "ter sinal diferente do R do topo."));
  } else {
    box.appendChild(el("p", "ajuda", "Este poço não tem topos de formação dentro do trecho. Leia o AGP dele ou marque os topos no perfil."));
  }
  const exportar = el("button", "btn secundario pequeno", "Exportar as tabelas (CSV)");
  exportar.type = "button";
  exportar.onclick = async () => {
    const r = await chamar(exportar, "sintetico_exportar", si.rel, si.params);
    if (r.ok) status(`Sismograma sintético exportado: ${r.arquivos[0]}.`, "ok");
  };
  const linha = el("div", "linha");
  linha.append(exportar, botaoMemorial(memo.tipo, memo.argumentos));
  box.appendChild(linha);
}

// Trilhas com o mesmo eixo de tempo (para baixo): velocidade, densidade, impedância, R e o sismograma repetido em cinco traços.
function desenhoSintetico(d) {
  const T = d.tempo, t0 = T[0], t1 = T[T.length - 1], H = Math.max(420, Math.min(1500, (t1 - t0) * 0.8)), topo = 46, W = 900;
  const y = (t) => topo + ((t - t0) / (t1 - t0)) * H;
  const svg = svgEl("svg", { class: "si-svg", viewBox: `0 0 ${W} ${topo + H + 8}`, role: "img", "aria-label": "Sismograma sintético e curvas em tempo" });
  const texto = (x, yy, s, classe = "si-txt", ancora = "middle") => {
    const t = svgEl("text", { x, y: yy, class: classe, "text-anchor": ancora });
    t.textContent = s;
    svg.appendChild(t);
    return t;
  };
  const grade = passoGrade(t1 - t0), x0 = 104, xNome = 758;
  texto(26, 16, "TWT (ms)"); texto(78, 16, "Prof. (m)");
  const marcas = [];
  for (let t = Math.ceil(t0 / grade) * grade; t <= t1; t += grade) marcas.push(t);
  const trilha = (x, larg, nome, unid, v, classe, lim) => {
    svg.appendChild(svgEl("rect", { x, y: topo, width: larg, height: H, class: "si-area" }));
    for (const t of marcas) svg.appendChild(svgEl("line", { x1: x, x2: x + larg, y1: y(t), y2: y(t), class: "si-grade" }));
    texto(x + larg / 2, 16, nome);
    const ord = v.slice().sort((a, b) => a - b), a = lim ? lim[0] : ord[0], b = lim ? lim[1] : ord[ord.length - 1];
    if (unid !== null) {
      texto(x + 2, 40, numero(a, b < 10 ? 2 : 0), "si-txt menor", "start");
      texto(x + larg - 2, 40, numero(b, b < 10 ? 2 : 0), "si-txt menor", "end");
      texto(x + larg / 2, 29, unid, "si-txt menor");
    }
    const esc = (k) => x + 2 + ((k - a) / ((b - a) || 1)) * (larg - 4);
    if (classe) svg.appendChild(svgEl("polyline", { points: T.map((t, i) => `${esc(v[i]).toFixed(1)},${y(t).toFixed(1)}`).join(" "), class: `si-curva ${classe}` }));
    return esc;
  };
  for (const t of marcas) {
    texto(46, y(t) + 3, numero(t, 0), "si-txt menor", "end");
    texto(98, y(t) + 3, numero(d.md[Math.min(T.length - 1, Math.max(0, Math.round(t - t0)))], 0), "si-txt menor", "end");
  }
  trilha(x0, 100, "Velocidade", "m/s", d.vel, "vel");
  trilha(x0 + 108, 100, d.gardner ? "Densidade (est.)" : "Densidade", "g/cm³", d.rho, "rho");
  trilha(x0 + 216, 100, "Impedância", "ρ · V", d.z, "imp");
  const rm = Math.max(...d.r.map(Math.abs), 1e-6), er = trilha(x0 + 324, 100, "Reflexão (R)", "", d.r, "", [-rm, rm]);
  svg.appendChild(svgEl("path", { d: d.r.map((v, i) => `M${er(0).toFixed(1)} ${y(T[i]).toFixed(1)}H${er(v).toFixed(1)}`).join(""), class: "si-curva r" }));
  // sismograma: cinco traços iguais, com os picos pintados
  const xs = x0 + 432, larg = xNome - xs - 6, passo = larg / 6, sm = Math.max(...d.sintetico.map(Math.abs), 1e-9);
  trilha(xs, larg, "Sismograma sintético", null, d.sintetico, "");
  texto(xs + larg / 2, 29, `Ricker ${numero(d.frequencia, 1)} Hz, polaridade ${d.polaridade}`, "si-txt menor");
  for (let k = 1; k <= 5; k++) {
    const c = xs + k * passo, px = (v) => (c + (v / sm) * passo * 0.95).toFixed(1);
    svg.appendChild(svgEl("polygon", { points: `${c},${y(t0)} ` + T.map((t, i) => `${px(Math.max(0, d.sintetico[i]))},${y(t).toFixed(1)}`).join(" ") + ` ${c},${y(t1)}`, class: "si-pico" }));
    svg.appendChild(svgEl("polyline", { points: T.map((t, i) => `${px(d.sintetico[i])},${y(t).toFixed(1)}`).join(" "), class: "si-traco" }));
  }
  for (const f of d.falhas) {
    const a = Math.max(t0, f.twt_topo), b = Math.min(t1, f.twt_base);
    if (b > a) svg.appendChild(svgEl("rect", { x: x0, y: y(a), width: xNome - 6 - x0, height: y(b) - y(a), class: "si-falha" }));
  }
  // nomes dos topos: afastados quando ficam em cima um do outro, com um traço até o lugar certo
  let livre = topo;
  const vis = d.topos.filter((x) => x.twt >= t0 && x.twt <= t1);
  vis.forEach((x, k) => {
    const yy = y(x.twt), ty = Math.min(Math.max(yy, livre + 6), topo + H - (vis.length - 1 - k) * 12);
    livre = ty + 6;
    svg.appendChild(svgEl("line", { x1: x0, x2: xNome - 6, y1: yy, y2: yy, class: "si-topo" }));
    svg.appendChild(svgEl("line", { x1: xNome - 6, x2: xNome + 2, y1: yy, y2: ty, class: "si-topo" }));
    const t = texto(xNome + 5, ty + 3, x.nome.length > 22 ? x.nome.slice(0, 21) + "…" : x.nome, "si-txt nome", "start");
    const dica = svgEl("title", {});
    dica.textContent = `${x.nome}: ${numero(x.md, 1)} m, ${numero(x.twt, 0)} ms`;
    t.appendChild(dica);
  });
  const mira = svgEl("line", { x1: x0, x2: xNome - 6, y1: 0, y2: 0, class: "si-mira", visibility: "hidden" });
  svg.appendChild(mira);
  svg.onmousemove = (ev) => {
    const cx = svg.getBoundingClientRect(), yy = ((ev.clientY - cx.top) / cx.height) * (topo + H + 8);
    const i = Math.round(((yy - topo) / H) * (T.length - 1));
    if (i < 0 || i >= T.length) return;
    mira.setAttribute("y1", y(T[i])); mira.setAttribute("y2", y(T[i]));
    mira.setAttribute("visibility", "visible");
    $("si-leitura").textContent = `TWT ${numero(T[i], 0)} ms · ${numero(d.md[i], 1)} m · V ${numero(d.vel[i], 0)} m/s · ρ ${numero(d.rho[i], 2)} g/cm³ · ` +
      `Z ${numero(d.z[i], 0)} · R ${numero(d.r[i], 3)} · amplitude ${numero((100 * d.sintetico[i]) / sm, 0)}% da maior`;
  };
  svg.onmouseleave = () => mira.setAttribute("visibility", "hidden");
  return svg;
}

function ligarSintetico() {
  $("si-calcular").onclick = calcularSintetico;
}
