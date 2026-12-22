// SIAPP — avaliação de formação (aba Perfis): Vsh, φ, Sw e net pay no intervalo-alvo.
// O cálculo é do motor (motor/avaliacao.py); aqui ficam o formulário, o resumo
// e as trilhas calculadas no gráfico.
"use strict";

// bibId/bibRel: interpretação da biblioteca sendo refeita neste arquivo (0.35)
const av = { info: null, id: null, ultimo: null, bibId: null, bibRel: null };

const PARAMS_AV = ["vsh_metodo", "gr_limpo", "gr_argila", "gr_referencia", "gr_estatistica", "gr_ref_topo", "gr_ref_base", "phi_metodo", "rho_matriz", "rho_fluido", "dt_matriz",
                   "dt_fluido", "phi_argila", "sw_metodo", "rw", "rsh", "a", "m", "n", "corte_vsh", "corte_phi",
                   "corte_sw", "qc_cali_pol", "qc_drho", "bs_pol", "passo"];
const NOMES_PAPEL = { GR: "GR", RHOB: "RHOB", NPHI: "NPHI", DT: "DT", RT: "Rt", CALI: "Cáliper", BS: "Broca", DRHO: "DRHO" };

// Trilhas calculadas: escala, cor e posição (depois das trilhas medidas).
const FAMILIAS_AV = {
  AV_VSH: { nome: "Volume de argila", escala: [0, 1], cor: "#7a4a1f", trilha: 6 },
  AV_PHI: { nome: "Porosidade", escala: [0.5, 0], cor: "#2f6fa3", trilha: 7 },
  AV_SW: { nome: "Saturação de água", escala: [1, 0], cor: "#0e5a62", trilha: 8 },
  AV_RES: { nome: "Reservatório", escala: [0, 1], cor: "#d9b44a", trilha: 8.5, faixa: 0 },
  AV_PAY: { nome: "Net pay", escala: [0, 1], cor: "#2f7d4f", trilha: 8.5, faixa: 1 },
  AV_QC: { nome: "Qualidade suspeita", escala: [0, 1], cor: "#a3342b", trilha: 8.5, faixa: 2 },
};

function textoParam(v) { return v === null || v === undefined ? "" : String(v).replace(".", ","); }

async function carregarAvaliacao() {
  if (!pf.rel) return;
  if (av.bibRel !== pf.rel) { av.bibId = null; av.bibRel = null; }
  pf.grRef = null;
  const r = await chamar(null, "avaliacao_info", pf.rel, av.bibId);
  if (!r.ok) return;
  av.info = r;
  av.id = null;
  desenharIntervalosAv();
  desenharCurvasAv();
  if (r.biblioteca) aplicarInterpretacaoAv(r.biblioteca);
  else if (r.ultima) preencherParametros(r.ultima.parametros, r.ultima.parametros_automaticos || {});
  else preencherParametros(r.padrao);
  limpar($("av-resultado"));
  $("av-acoes").hidden = true;
  $("av-form-compart").hidden = true;
  desenharNotasBibAv();
  desenharHistoricoAv();
  janelaGrVisivel();
  if (r.ultima && !r.biblioteca) mostrarResultadoAv({ id: r.ultima.id, intervalos: r.ultima.intervalos,
                                     automaticos: r.ultima.parametros_automaticos, parametros: r.ultima.parametros,
                                     avisos: r.ultima.avisos, referencia_gr: r.ultima.referencia_gr,
                                     registro: `execucoes/${r.ultima.id}.json` }, true);
}

// ------------------------------------------------ biblioteca de interpretações (0.35)
// Vindo da Comunidade › Biblioteca: abre o arquivo e marca intervalos, curvas e parâmetros dela.
async function abrirInterpretacaoNosPerfis(id) {
  const r = await chamar(null, "interpretacao_refazer", id);
  if (!r.ok) return;
  av.bibId = id;
  av.bibRel = r.rel;
  await abrirPerfil({ rel: r.rel, nome: r.nome });
  $("pf-av").scrollIntoView({ behavior: "smooth", block: "start" });
}

function aplicarInterpretacaoAv(b) {
  for (const sel of document.querySelectorAll(".av-curva")) {
    const c = b.curvas_usadas[sel.dataset.papel];
    const ops = [...sel.options].filter((o) => o.value);
    if (!c) { if ([...sel.options].some((o) => o.value === "")) sel.value = ""; continue; }
    const igual = ops.find((o) => { const v = JSON.parse(o.value); return v.mnemonico === c.mnemonico && v.quadro === c.quadro; })
      || ops.find((o) => JSON.parse(o.value).mnemonico === c.mnemonico);
    if (igual) sel.value = igual.value;
  }
  preencherParametros(b.parametros, b.automaticos || {});
}

function desenharNotasBibAv() {
  const b = av.info && av.info.biblioteca;
  const p = $("av-bib-refazer");
  p.hidden = !b;
  if (b) {
    p.textContent = `Refazendo “${b.titulo || "sem título"}”, de ${b.autor || "autor sem nome"}: intervalos, curvas e ` +
      `parâmetros dela já estão marcados. Confira e clique em Calcular.` +
      (b.mesmo_arquivo ? "" : " Atenção: o seu arquivo não tem o mesmo hash do dela (outra versão ou outra corrida).");
  }
  const n = (av.info && av.info.na_biblioteca) || 0;
  const nota = limpar($("av-bib-nota"));
  nota.hidden = !n || Boolean(b);
  if (n && !b) {
    nota.append(document.createTextNode(`A biblioteca tem ${n} interpretação(ões) deste poço. `));
    const l = el("button", "link", "Ver e comparar");
    l.onclick = () => irPara("biblioteca", "mostrarBibliotecaDoPoco", pf.poco);
    nota.appendChild(l);
  }
}

function estadoCompartilhadaAv() {
  const pub = (av.info && av.info.publicadas) || {};
  const ja = Boolean(av.id && pub[av.id]);
  $("av-compartilhada").hidden = !ja;
  $("av-compartilhar").textContent = ja ? "Editar na biblioteca…" : "Compartilhar na biblioteca…";
  const b = av.info && av.info.biblioteca;
  $("av-comparar-bib").hidden = !(b && av.id && av.ultimo && !av.ultimo.anterior);
}

async function compartilharAvaliacao() {
  if (!av.id) return;
  formCompartilhar($("av-form-compart"), av.id, async () => {
    const h = await chamar(null, "avaliacao_info", pf.rel, av.bibId);
    if (h.ok) { av.info.publicadas = h.publicadas; av.info.na_biblioteca = h.na_biblioteca; }
    estadoCompartilhadaAv();
    desenharNotasBibAv();
  });
}

function caixaIntervalo(f, marcado) {
  const l = el("label", "opcao");
  const cb = el("input");
  cb.type = "checkbox";
  cb.checked = marcado;
  cb.value = f.id;
  cb.className = "av-int";
  l.append(cb, document.createTextNode(` ${f.nome || "sem nome"} · ${numero(f.prof_topo, 1)}–${numero(f.prof_base, 1)} m`));
  const doc = textoDetalhes(f.detalhes);
  if (doc) {
    const s = el("span", "fato-detalhes", ` (documento: ${doc})`);
    s.title = "Transcrito do documento, para comparar com o resultado. Não entra no cálculo.";
    l.appendChild(s);
  }
  return l;
}

function desenharIntervalosAv() {
  const box = limpar($("av-intervalos"));
  const ints = av.info ? av.info.intervalos : [];
  const doAgp = av.info ? (av.info.intervalos_agp || []) : [];
  const doForm = av.info ? (av.info.intervalos_formularios || []) : [];
  const bibl = av.info && av.info.biblioteca;
  if (bibl) {
    box.appendChild(el("p", "ajuda av-sub", `Da biblioteca (${bibl.autor || "sem autor"}):`));
    for (const f of bibl.intervalos) box.appendChild(caixaIntervalo(f, true));
  }
  if (!ints.length) {
    box.appendChild(el("p", "ajuda", doAgp.length || doForm.length
      ? "Nenhum intervalo marcado por você. Use um intervalo da operadora abaixo ou arraste sobre o gráfico."
      : "Nenhum intervalo-alvo neste poço. Arraste na vertical sobre o gráfico e salve como “Intervalo-alvo”."));
  }
  for (const f of ints) box.appendChild(caixaIntervalo(f, !bibl));
  if (doAgp.length) {
    const t = el("p", "ajuda av-sub", "Do AGP (topos interpretados pela operadora):");
    box.appendChild(t);
    for (const f of doAgp) box.appendChild(caixaIntervalo(f, false));
  }
  if (doForm.length) {
    box.appendChild(el("p", "ajuda av-sub", "Dos formulários da ANP (RFP/RFCP: análise de perfis, canhoneados, testes):"));
    for (const f of doForm) box.appendChild(caixaIntervalo(f, false));
  }
  desenharLamaAv();
}

// Referência para o Rw: o que o AGP registra da lama de cada corrida (°F).
function desenharLamaAv() {
  const p = $("av-lama");
  if (!p) return;
  const cs = (av.info && av.info.lama_agp) || [];
  const ts = (av.info && av.info.temperaturas_agp) || [];
  const tf = (av.info && av.info.temperaturas_formularios) || [];
  const ff = (av.info && av.info.fluido_formularios) || [];
  const sl = (av.info && av.info.salinidade_lama) || [];
  if (!cs.length && !ts.length && !tf.length && !ff.length && !sl.length) { p.hidden = true; return; }
  const partes = cs.map((c) => [`corrida ${c.corrida || "?"}`,
    c.rm != null ? `Rm ${numero(c.rm, 3)} a ${numero(c.t_rm, 1)} °F` : "",
    c.rmf != null ? `Rmf ${numero(c.rmf, 3)} a ${numero(c.t_rmf, 1)} °F` : "",
    c.bht != null ? `BHT ${numero(c.bht, 0)} °F` : "",
    c.prof_alcancada != null ? `até ${numero(c.prof_alcancada, 0)} m` : ""].filter(Boolean).join(", "));
  for (const t of ts) {
    partes.push(t.gradiente_f_m != null ? `gradiente ${numero(t.gradiente_f_m, 3)} °F/m (corrida ${t.corrida})`
      : `${numero(t.temperatura_f, 1)} °F extrapolada a ${numero(t.prof, 0)} m (corrida ${t.corrida})`);
  }
  const textos = [];
  if (partes.length) textos.push("No AGP: " + partes.join(" · ") + ".");
  if (tf.length) textos.push("No RFP: " + tf.map((t) => `${numero(t.valor, 1)} ${t.unidade || ""} ${t.tipo || ""} a ` +
    `${numero(t.prof, 0)} m${t.origem ? ` (${t.origem.length > 3 ? t.origem.toLowerCase() : "origem " + t.origem})` : ""}`).join(" · ") + ".");
  if (ff.length) textos.push("Fluido de perfuração: " + ff.map((f) => `${f.fase}${f.fluido ? " " + f.fluido.toLowerCase() : ""}` +
    `${f.peso_lb_gal != null ? ` ${numero(f.peso_lb_gal, 2)} lb/gal` : ""}${f.ate != null ? ` até ${numero(f.ate, 0)} m` : ""}`).join(" · ") + ".");
  if (sl.length) {
    const o = [...sl].sort((a, b) => a.prof - b.prof);
    const ult = o[o.length - 1];
    textos.push(`Salinidade da lama (PAG): ${o.map((s) => `${numero(s.ppm, 0)} ppm a ${numero(s.prof, 0)} m`).join(" · ")}` +
      (ult.rw75 != null ? ` — uma solução de NaCl com ${numero(ult.ppm, 0)} ppm tem ${numero(ult.rw75, 3)} Ω·m a 75 °F` +
        " (em lama base óleo, é a salinidade da fase aquosa; não há Rmf)." : "."));
  }
  p.textContent = textos.join(" ") + " Referência para escolher o Rw — o SIAPP não converte.";
  p.hidden = false;
}

async function atualizarIntervalosAv() {
  if (!pf.rel || !av.info) return;
  const r = await chamar(null, "avaliacao_info", pf.rel, av.bibId);
  if (r.ok) { av.info.intervalos = r.intervalos; desenharIntervalosAv(); }
}

function desenharCurvasAv() {
  const box = limpar($("av-curvas"));
  for (const [papel, d] of Object.entries(av.info.papeis)) {
    const rot = el("span", d.obrigatorio ? "obrig" : "", NOMES_PAPEL[papel] || papel);
    rot.title = d.obrigatorio ? "obrigatória" : "opcional";
    const sel = el("select");
    sel.dataset.papel = papel;
    sel.className = "av-curva";
    if (!d.obrigatorio || !d.opcoes.length) sel.appendChild(new Option(d.opcoes.length ? "— não usar —" : "— não há no arquivo —", ""));
    for (const o of d.opcoes) {
      const op = new Option(`${o.mnemonico} (${o.unidade || "—"}) · ${o.quadro}`, JSON.stringify(o));
      if (d.padrao && d.padrao.quadro === o.quadro && d.padrao.mnemonico === o.mnemonico) op.selected = true;
      sel.appendChild(op);
    }
    box.append(rot, sel);
  }
}

// Parâmetros estimados pelo motor (GR limpo, Rsh…) voltam como "auto: valor" no
// placeholder, não como valor fixo: mudando o intervalo, são estimados de novo.
function preencherParametros(p, automaticos = {}) {
  // avaliações de antes da 0.36 estimavam o GR só nos intervalos: refazer igual
  if (p && p.gr_limpo !== undefined && p.gr_referencia === undefined) p = { ...p, gr_referencia: "intervalos", gr_estatistica: "percentil" };
  for (const k of PARAMS_AV) {
    const campo = $("av-" + k);
    if (!campo) continue;
    const auto = k in automaticos;
    if (campo.dataset.ph === undefined) campo.dataset.ph = campo.placeholder || "";
    campo.placeholder = campo.dataset.ph;
    if (campo.tagName === "SELECT") {
      campo.value = auto ? "auto" : (p[k] || campo.options[0].value);
      if (!campo.value) campo.value = campo.options[0].value;      // valor que o select não tem (ex.: "auto" do GR)
    } else if (auto) {
      campo.value = "";
      campo.placeholder = `auto: ${textoParam(p[k])}`;
    } else {
      campo.value = textoParam(p[k]);
    }
  }
}

function janelaGrVisivel() {
  const sel = $("av-gr_referencia");
  if (sel) $("av-gr-janela").hidden = sel.value !== "janela";
}

function lerParametros() {
  const p = {};
  for (const k of PARAMS_AV) {
    const campo = $("av-" + k);
    if (!campo) continue;
    const v = campo.value.trim();
    p[k] = v === "" ? null : (campo.tagName === "SELECT" ? v : v.replace(",", "."));
  }
  return p;
}

async function calcularAvaliacao() {
  const curvas = {};
  for (const s of document.querySelectorAll(".av-curva")) if (s.value) curvas[s.dataset.papel] = JSON.parse(s.value);
  const ints = [...document.querySelectorAll(".av-int:checked")].map((c) => c.value);
  const r = await chamar($("av-calcular"), "avaliar_formacao", pf.rel, curvas, ints, lerParametros());
  if (!r.ok) return;
  mostrarResultadoAv(r);
  preencherParametros(r.parametros, r.automaticos || {});   // mostra os automáticos que o motor escolheu
  janelaGrVisivel();
  const pay = r.intervalos.reduce((t, i) => t + i.net_pay_m, 0);
  status(`Avaliação calculada: net pay ${numero(pay, 1)} m em ${r.intervalos.length} intervalo(s). Registro em ${r.registro}.`, "ok");
  const h = await chamar(null, "avaliacao_info", pf.rel, av.bibId);
  if (h.ok) { av.info.historico = h.historico; av.info.publicadas = h.publicadas; desenharHistoricoAv(); estadoCompartilhadaAv(); }
}

function mostrarResultadoAv(r, anterior = false) {
  av.id = r.id;
  av.ultimo = { ...r, anterior };
  $("av-form-compart").hidden = true;
  // as linhas do GR limpo e da argila na trilha do GR (desenharTrilhas)
  pf.grRef = r.parametros && r.parametros.gr_limpo != null
    ? { limpo: r.parametros.gr_limpo, argila: r.parametros.gr_argila, ...(r.referencia_gr || {}) } : null;
  const box = limpar($("av-resultado"));
  if (anterior) box.appendChild(el("p", "ajuda", `Última avaliação deste arquivo (${r.id.split("_").slice(-1)[0]}):`));
  const t = el("table");
  const cab = el("tr");
  for (const h of ["Intervalo", "Bruto (m)", "Reserv. (m)", "Net pay (m)", "N/G", "φ pay", "Sw pay", "Vsh médio", "HPV (m)", "QC (m)"]) cab.appendChild(el("th", "", h));
  const thead = el("thead");
  thead.appendChild(cab);
  t.appendChild(thead);
  const tb = el("tbody");
  for (const i of r.intervalos) {
    const tr = el("tr");
    const nome = el("td", "", `${i.nome || "—"} (${numero(i.topo, 1)}–${numero(i.base, 1)})`);
    const celulas = [nome, el("td", "", numero(i.bruto_m, 1)), el("td", "", numero(i.reservatorio_m, 1)),
      el("td", "destaque", numero(i.net_pay_m, 1)), el("td", "", i.ntg === null ? "—" : numero(i.ntg, 2)),
      el("td", "", numero(i.phi_media_pay, 3)), el("td", "", numero(i.sw_media_pay, 2)),
      el("td", "", numero(i.vsh_medio, 2)), el("td", "", numero(i.hpv_m, 2)),
      el("td", "", numero(i.qc_arrombado_m + i.qc_drho_m, 1))];
    celulas[9].title = `arrombado: ${numero(i.qc_arrombado_m, 1)} m · DRHO alto: ${numero(i.qc_drho_m, 1)} m · ` +
                       `net pay com QC suspeito: ${numero(i.pay_com_qc_m, 1)} m`;
    if (i.com_dados_m < i.bruto_m - 0.5) nome.title = `Só ${numero(i.com_dados_m, 1)} m do intervalo têm todas as curvas.`;
    tr.append(...celulas);
    tb.appendChild(tr);
  }
  t.appendChild(tb);
  box.appendChild(t);
  const auto = Object.entries(r.automaticos || {});
  if (r.parametros && r.parametros.gr_limpo != null) {
    box.appendChild(el("p", "ajuda av-auto", `GR limpo ${numero(r.parametros.gr_limpo, 1)} API · GR da argila ` +
      `${numero(r.parametros.gr_argila, 1)} API (linhas tracejadas na trilha do GR).`));
  }
  if (auto.length) {
    const p = el("p", "ajuda av-auto", "Estimado automaticamente: ");
    p.append(auto.map(([k, v]) => `${k} (${v})`).join("; "));
    box.appendChild(p);
  }
  for (const a of r.avisos || []) box.appendChild(el("p", "aviso av-avisos", a));
  if (av.info && Object.keys(av.info.operador || {}).length) {
    const op = el("div", "av-operador");
    op.id = "av-operador";
    box.appendChild(op);
    compararOperadorAv(op, r.id);
  }
  const te = el("div", "av-testemunho");
  te.id = "av-testemunho";
  box.appendChild(te);
  compararTestemunhoAv(te, r.id);
  $("av-acoes").hidden = false;
  $("av-registro").textContent = `Registro: ${r.registro}`;
  estadoCompartilhadaAv();
  if ($("av-mostrar").checked) atualizarGrafico();
}

// Plugs de testemunho × porosidade da avaliação (0.50). Sem plugs lidos no poço, não mostra nada.
async function compararTestemunhoAv(caixa, ident) {
  let r;
  try { r = await api.comparar_testemunho(ident); } catch (e) { return; }
  if (!r || !r.ok || av.id !== ident) return;
  limpar(caixa);
  caixa.appendChild(el("p", "av-sub", `Comparação com o testemunho (${r.sem_deslocamento.plugs.length} plug(s) de laboratório)`));
  const f = (v, c = 1) => (v == null ? "—" : numero(v, c));
  const tabela = (c, titulo) => {
    const e = c.estatisticas;
    caixa.appendChild(el("p", "ajuda", `${titulo}: ` + (e.n ? `${e.n} plug(s) cobertos pelo perfil; diferença média (perfil − plug) ` +
      `${f(e.diferenca_media_pp, 1)} pontos percentuais, erro absoluto médio ${f(e.erro_absoluto_medio_pp, 1)}, ` +
      `RMSE ${f(e.rmse_pp, 1)}` + (e.correlacao != null ? `, correlação ${f(e.correlacao, 2)}` : "") + "." :
      "nenhum plug cai dentro do perfil desta avaliação.")));
    const t = el("table", "tabela av-op-tabela");
    const cab = el("tr");
    for (const h of ["Prof. do plug (m)", "Prof. no perfil (m)", "Amostra", "φ plug (%)", "φ perfil (%)", "Dif. (pp)", "k (mD)"]) cab.appendChild(el("th", "", h));
    t.appendChild(cab);
    for (const p of c.plugs) {
      const tr = el("tr");
      tr.append(el("td", "", f(p.prof, 2)), el("td", "", f(p.prof_perfil, 2)), el("td", "", p.amostra || "—"), el("td", "", f(p.phi_pct, 1)),
                el("td", "", f(p.perfil_pct, 1)), el("td", "", f(p.diferenca_pp, 1)), el("td", "", f(p.perm_md, 2)));
      t.appendChild(tr);
    }
    caixa.appendChild(t);
  };
  tabela(r.sem_deslocamento, "Sem deslocamento");
  const d = r.deslocamento;
  if (d) {
    caixa.appendChild(el("p", d.confiavel ? "ajuda" : "aviso",
      d.deslocamento_m == null ? `Deslocamento do testemunho pelo gama: não calculado (${d.motivo}).` :
        `Deslocamento do testemunho pelo gama: ${f(d.deslocamento_m, 2)} m (perfil = testemunho + deslocamento), correlação ` +
        `${f(d.correlacao, 2)} com ${d.n} pontos; sem deslocamento seria ${f(d.correlacao_sem_deslocamento, 2)}.` +
        (d.confiavel ? "" : ` Pouco confiável: ${d.motivo}. Não aplique sem conferir no perfil.`)));
  } else if (r.n_gama) {
    caixa.appendChild(el("p", "ajuda", "Há gama do testemunho, mas esta avaliação não guardou a curva de GR do perfil para casar."));
  }
  if (r.com_deslocamento) tabela(r.com_deslocamento, `Com o deslocamento de ${f(r.deslocamento.deslocamento_m, 2)} m`);
  caixa.appendChild(el("p", "ajuda", "Plug e perfil medem escalas diferentes (alguns cm contra dezenas de cm) e podem diferir por " +
    "dano ao plug, calibração ou profundidade; a diferença mostra o quanto, não qual dos dois está certo."));
}

// SIAPP × operadora: as médias da avaliação ao lado das curvas interpretadas do perfil processado do poço.
async function compararOperadorAv(caixa, ident) {
  const r = await chamar(null, "comparar_operador", ident);
  if (!r.ok || av.id !== ident) return;
  limpar(caixa);
  const usadas = Object.entries(r.curvas).map(([k, c]) => `${{ vsh: "Vsh", phi: "φ", sw: "Sw" }[k]} = ${c.mnemonico} (${c.arquivo})`);
  caixa.appendChild(el("p", "av-sub", "Comparação com a interpretação da operadora: " + usadas.join(" · ")));
  const t = el("table", "tabela av-op-tabela");
  const cab = el("tr");
  for (const h of ["Intervalo", "Vsh SIAPP", "Vsh oper.", "φ SIAPP", "φ oper.", "φ no pay (S / O)", "Sw SIAPP", "Sw oper.", "Sw no pay (S / O)"])
    cab.appendChild(el("th", "", h));
  t.appendChild(cab);
  const f = (v, c = 3) => (v == null ? "—" : numero(v, c));
  for (const i of r.intervalos) {
    const tr = el("tr");
    const celula = (d, c) => {
      const td = el("td", d.diferenca != null && Math.abs(d.diferenca) > (c === "vsh" ? 0.15 : c === "phi" ? 0.05 : 0.15) ? "av-op-dif" : "", f(d.operador));
      if (d.diferenca != null) td.title = `SIAPP − operadora = ${numero(d.diferenca, 3)}`;
      return td;
    };
    tr.append(el("td", "", `${i.nome || "—"} (${numero(i.topo, 1)}–${numero(i.base, 1)})`),
              el("td", "", f(i.vsh.siapp)), celula(i.vsh, "vsh"),
              el("td", "", f(i.phi.siapp)), celula(i.phi, "phi"), el("td", "", `${f(i.phi.siapp_pay)} / ${f(i.phi.operador_pay)}`),
              el("td", "", f(i.sw.siapp)), celula(i.sw, "sw"), el("td", "", `${f(i.sw.siapp_pay)} / ${f(i.sw.operador_pay)}`));
    t.appendChild(tr);
  }
  caixa.appendChild(t);
  caixa.appendChild(el("p", "ajuda", "Médias no intervalo inteiro e no net pay do SIAPP. Em destaque, diferença grande " +
    "(Vsh ou Sw > 0,15; φ > 0,05): confira os parâmetros e as curvas usadas. Nenhuma das duas é a resposta certa por si." +
    (r.faltam.length ? ` A operadora não tem: ${r.faltam.map((k) => ({ vsh: "Vsh", phi: "φ", sw: "Sw" }[k])).join(", ")}.` : "")));
}

function desenharHistoricoAv() {
  const h = (av.info && av.info.historico) || [];
  $("av-historico").hidden = !h.length;
  const ul = limpar($("av-hist-lista"));
  for (const x of h) {
    const li = el("li");
    const pay = x.intervalos.reduce((t, i) => t + i.net_pay_m, 0);
    li.appendChild(el("span", "", `${dataCurta(x.criado_em)} · ${NOMES_METODO_AV(x.metodos)} · net pay ${numero(pay, 1)} m`));
    li.title = "Clique para ver no gráfico e retomar os parâmetros";
    li.onclick = () => {
      mostrarResultadoAv({ id: x.id, intervalos: x.intervalos, automaticos: x.parametros_automaticos,
                           parametros: x.parametros, avisos: x.avisos, referencia_gr: x.referencia_gr,
                           registro: `execucoes/${x.id}.json` });
      preencherParametros(x.parametros, x.parametros_automaticos || {});
      janelaGrVisivel();
    };
    ul.appendChild(li);
  }
}

function NOMES_METODO_AV(m) {
  const n = (av.info && av.info.nomes) || {};
  return [n[m.vsh] || m.vsh, n[m.phi] || m.phi, n[m.sw] || m.sw].join(" / ");
}

async function curvasAvaliacaoGrafico(topo = pf.topo, base = pf.base) {
  if (!av.id || !$("av-mostrar").checked) return [];
  const r = await chamar(null, "grafico_avaliacao", av.id, topo, base);
  return r.ok ? r.curvas : [];
}

async function exportarAvaliacao(formato, botao) {
  if (!av.id) return;
  const r = await chamar(botao, "exportar_avaliacao", av.id, formato);
  if (r.ok) status(`Avaliação exportada: ${r.arquivo} (${numero(r.amostras, 0)} profundidades).`, "ok");
}

function ligarAvaliacao() {
  ligar("av-calcular", "onclick", calcularAvaliacao);
  ligar("av-padrao", "onclick", () => { if (av.info) { preencherParametros(av.info.padrao); janelaGrVisivel(); } });
  ligar("av-gr_referencia", "onchange", janelaGrVisivel);
  ligar("av-mostrar", "onchange", () => atualizarGrafico());
  ligar("av-csv", "onclick", () => exportarAvaliacao("csv", $("av-csv")));
  ligar("av-las", "onclick", () => exportarAvaliacao("las", $("av-las")));
  ligar("av-compartilhar", "onclick", compartilharAvaliacao);
  ligar("av-comparar-bib", "onclick", () => av.info && av.info.biblioteca &&
    irPara("biblioteca", "compararInterpretacoes", [av.info.biblioteca.id, "exec:" + av.id]));
}
