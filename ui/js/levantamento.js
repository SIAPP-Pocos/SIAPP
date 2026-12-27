// SIAPP — levantamento do acervo (Acervo): o que cada poço tem no portal,
// pelo conteúdo dos arquivos. O trabalho roda no motor, em segundo plano.
"use strict";

const CORES_ACERVO = { digital: "#2f7d4f", imagem: "#d08a1e", sem_perfil: "#a3342b", pendente: "#8e7cc3" };
const NOMES_SITUACAO = { digital: "perfil digital", imagem: "só imagem", sem_perfil: "sem perfil",
                         pendente: "falta conferir" };
const NOMES_FORMATO = { dlis: "DLIS", lis: "LIS", las: "LAS", tiff: "imagem TIFF", pdf: "PDF",
                        png: "imagem PNG", jpg: "imagem JPEG" };
let lvAtivo = false;

// 1.8: a bacia é escolhida uma vez só, no Catálogo do REATE (Conectar); o levantamento usa a conectada.
function atualizarBaciaLevantamento() {
  const bacia = baciaConectada || baciaAnterior || "";
  const mudou = $("lv-bacia").value !== bacia;
  $("lv-bacia").value = bacia;
  const info = limpar($("lv-bacia-info"));
  if (baciaConectada) {
    info.append("Bacia: ", el("strong", "", baciaConectada), " (a conectada no Catálogo do REATE; para trocar, conecte outra lá).");
  } else if (bacia) {
    info.append("Bacia: ", el("strong", "", bacia), " (a última conectada). Para levantar, conecte-se a ela. ");
    const b = el("button", "btn secundario pequeno", `Conectar a ${bacia}`);
    b.type = "button";
    b.id = "lv-conectar";
    b.onclick = () => { $("sel-bacia").value = bacia; conectar(); };
    info.appendChild(b);
  } else {
    info.append("Escolha a bacia e clique em Conectar no Catálogo do REATE. ");
    const b = el("button", "btn secundario pequeno", "Ir ao Catálogo do REATE");
    b.type = "button";
    b.onclick = () => trocarAba("catalogo");
    info.appendChild(b);
  }
  $("lv-iniciar").disabled = !baciaConectada;
  $("lv-iniciar").title = baciaConectada ? "" : "Conecte-se à bacia primeiro (Catálogo do REATE)";
  if (mudou) { reiniciarCategorias(); carregarLevantamento(); }
}

async function carregarLevantamento() {
  if (!projetoAberto || !$("lv-bacia").value) return;
  const r = await chamar(null, "levantamento_resumo", $("lv-bacia").value);
  if (!r.ok) return;
  lvAtivo = r.ativo;
  mostrarAtivo(r.ativo);
  desenharResumoLevantamento(r.resumo);
}

function mostrarAtivo(ativo) {
  $("lv-iniciar").hidden = ativo;
  $("lv-cancelar").hidden = !ativo;
  $("lv-progresso").hidden = !ativo;
}

function reiniciarCategorias() {
  const caixa = limpar($("lv-cats"));
  const b = el("button", "btn secundario pequeno", "Escolher categorias…");
  b.id = "lv-carregar";
  b.onclick = carregarCategoriasLevantamento;
  caixa.append(b, el("span", "ajuda", "sem escolher, levanta a bacia inteira"));
}

async function carregarCategoriasLevantamento() {
  const bacia = $("lv-bacia").value;
  const r = await chamar($("lv-carregar"), "levantamento_categorias", bacia);
  if (!r.ok) return;
  const caixa = limpar($("lv-cats"));
  for (const c of r.categorias) {
    const l = el("label", "opcao");
    const cb = el("input");
    cb.type = "checkbox";
    cb.value = c;
    cb.className = "lv-cat";
    l.append(cb, document.createTextNode(c.replace("Categoria-", "Cat. ")));
    caixa.appendChild(l);
  }
  caixa.appendChild(el("span", "ajuda", "nenhuma marcada = todas"));
}

async function iniciarLevantamento() {
  const bacia = baciaConectada;
  if (!bacia) return;
  const cats = [...document.querySelectorAll(".lv-cat:checked")].map((c) => c.value);
  const r = await chamar($("lv-iniciar"), "levantar_acervo", bacia, cats,
                         $("lv-curvas").checked, $("lv-todos").checked, $("lv-agp").checked,
                         $("lv-esquemas").checked, $("lv-direcionais").checked);
  if (!r.ok) return;
  lvAtivo = true;
  mostrarAtivo(true);
  $("lv-texto").textContent = `Começando o levantamento de ${bacia}…`;
  $("lv-barra").style.width = "0%";
  status(`Levantamento de ${bacia} em andamento. Pode usar o resto do SIAPP enquanto isso.`, "trab");
}

// 1.8: "4 min 2 s", "1 h 5 min", "35 s"
function duracaoTexto(seg) {
  if (seg == null || !isFinite(seg)) return "";
  const s = Math.round(seg);
  if (s < 60) return `${s} s`;
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), r = s % 60;
  return h ? `${h} h${m ? ` ${m} min` : ""}` : `${m} min${r ? ` ${r} s` : ""}`;
}

// 1.8: quanto o último levantamento da bacia levou (guardado no projeto)
function linhaTempoLevantamento(t) {
  if (!t || t.duracao_s == null) return null;
  const partes = [`${t.interrompido ? "Último levantamento (interrompido)" : "Último levantamento"}: ` +
                  `${dataCurta(t.fim || t.inicio)}, levou ${duracaoTexto(t.duracao_s)}`];
  if (t.pocos != null) partes.push(`${numero(t.pocos, 0)} pasta(s) de poço`);
  if (t.arquivos_lidos) partes.push(`${numero(t.arquivos_lidos, 0)} arquivo(s) conferido(s)`);
  if (t.agps_lidos) partes.push(`${numero(t.agps_lidos, 0)} AGP(s)`);
  if (t.categorias && t.categorias.length) partes.push(`categorias: ${t.categorias.join(", ")}`);
  const p = el("p", "lv-tempo", partes.join(" · "));
  if (t.do_historico) p.title = "Calculado pelo histórico do projeto (início e fim do levantamento)";
  return p;
}

function pct(n, total) { return total ? `${numero((100 * n) / total, 0)}%` : "—"; }

function desenharResumoLevantamento(r) {
  const box = limpar($("lv-resumo"));
  $("lv-acoes").hidden = !r || !r.pocos;
  if (!r || !r.pocos) {
    box.appendChild(el("p", "ajuda", "Ainda não levantada neste projeto."));
    return;
  }
  const total = r.pocos;
  box.appendChild(el("p", "", `${numero(total, 0)} pasta(s) de poço em ${r.bacia} · ` +
    `${numero(r.arquivos_conferidos, 0)} de ${numero(r.arquivos_candidatos, 0)} arquivo(s) de perfil conferidos pelo conteúdo`));
  const tempo = linhaTempoLevantamento(r.tempo);
  if (tempo) box.appendChild(tempo);
  if (r.origem && r.origem.de && r.origem.de !== "este projeto") {      // 1.8: acervo comum do computador
    const o = el("p", "lv-tempo", `Lido no projeto “${r.origem.de}” (${dataCurta(r.origem.quando)}) e usado aqui pelo ` +
      "acervo comum do computador: não precisou levantar de novo. Levantar de novo lê só o que mudou no portal.");
    o.id = "lv-origem";
    box.appendChild(o);
  }
  const barra = el("div", "barra-sit");
  for (const [s, n] of Object.entries(r.situacoes)) {
    if (!n) continue;
    const i = el("i");
    i.style.width = (100 * n) / total + "%";
    i.style.background = CORES_ACERVO[s];
    i.title = `${NOMES_SITUACAO[s]}: ${n}`;
    barra.appendChild(i);
  }
  box.appendChild(barra);
  const t = el("table");
  for (const [s, n] of Object.entries(r.situacoes)) {
    const tr = el("tr");
    const th = el("th");
    const b = el("i", "bola");
    b.style.background = CORES_ACERVO[s];
    th.append(b, document.createTextNode(" " + NOMES_SITUACAO[s]));
    tr.append(th, el("td", "n", numero(n, 0)), el("td", "n", pct(n, total)));
    t.appendChild(tr);
  }
  box.appendChild(t);
  // 0.63 (A13): a tabela acima conta pastas do portal; o número de poços vem com o critério ao lado
  if (r.perfil_digital) {
    const pd = el("p", "criterio", "");
    pd.append(el("strong", "", `${numero(r.perfil_digital.n, 0)} poço(s) com perfil digital`),
              ` — critério: ${r.perfil_digital.rotulo}. `);
    pd.title = r.perfil_digital.explicacao;
    if (r.pocos_distintos && r.pocos_distintos !== total) {
      pd.appendChild(el("span", "ajuda", `A tabela conta pastas do portal (${numero(total, 0)} pastas para ` +
        `${numero(r.pocos_distintos, 0)} poços: alguns poços têm mais de uma). `));
    }
    pd.appendChild(botaoMudarCriterios());
    box.appendChild(pd);
  }
  if (Object.keys(r.extensao_enganosa || {}).length) {
    box.appendChild(el("h3", "", "O nome engana"));
    const tt = el("table");
    for (const [k, n] of Object.entries(r.extensao_enganosa)) {
      const tr = el("tr");
      tr.append(el("th", "", k), el("td", "n", numero(n, 0)));
      tt.appendChild(tr);
    }
    box.appendChild(tt);
  }
  if (r.pocos_com_curvas) {
    box.appendChild(el("h3", "", `Curvas (${numero(r.pocos_com_curvas, 0)} poço(s) com lista)`));
    const tf = el("table");
    for (const [f, n] of Object.entries(r.familias)) {
      const tr = el("tr");
      tr.append(el("th", "", f), el("td", "n", numero(n, 0)), el("td", "n", pct(n, r.pocos_com_curvas)));
      tf.appendChild(tr);
    }
    box.appendChild(tf);
  }
  if (r.pocos_com_interpretacao) {
    box.appendChild(el("h3", "", "Perfis já processados pela operadora"));
    box.appendChild(el("p", "ajuda", `${numero(r.pocos_com_interpretacao, 0)} poço(s) com curvas interpretadas ` +
      "(Vsh, φ, Sw ou k), pela lista de curvas do levantamento — não precisa baixar. No mapa: filtro “Com a curva” › " +
      "interpretação da operadora."));
    const b = el("button", "btn secundario pequeno", "Listar os poços");
    b.id = "lv-processados";
    const lista = el("div", "lv-processados");
    b.onclick = async () => {
      const x = await chamar(b, "perfis_processados", r.bacia);
      if (!x.ok) return;
      limpar(lista);
      lista.appendChild(el("p", "ajuda", `${x.n_pocos} poço(s), ${x.n_arquivos} arquivo(s); ` +
        `${x.completos} com Vsh, φ e Sw (dá para comparar com a avaliação do SIAPP).`));
      const t = el("table", "tabela");
      const cab = el("tr");
      for (const h of ["Poço", "Categoria", "Curvas da operadora", "Arquivo(s)", ""]) cab.appendChild(el("th", "", h));
      t.appendChild(cab);
      for (const p of x.pocos) {
        const tr = el("tr");
        const bf = el("button", "btn secundario pequeno", "Ficha");
        bf.onclick = () => { $("aba-mapa").click(); abrirFicha(p.poco); };
        const td = el("td");
        td.appendChild(bf);
        tr.append(el("td", "", p.poco), el("td", "", p.categoria || "—"), el("td", "", p.familias.join(", ")),
                  el("td", "lv-arqs", p.arquivos.map((a) => a.nome).join(" · ")), td);
        t.appendChild(tr);
      }
      lista.appendChild(t);
    };
    box.append(b, lista);
  }
  const cats = Object.entries(r.por_categoria || {});
  if (cats.length > 1) {
    box.appendChild(el("h3", "", "Por categoria (digital / só imagem / sem perfil / falta)"));
    const tc = el("table");
    for (const [c, v] of cats) {
      const tr = el("tr");
      tr.append(el("th", "", c), el("td", "n", `${v.digital} / ${v.imagem} / ${v.sem_perfil} / ${v.pendente}`));
      tc.appendChild(tr);
    }
    box.appendChild(tc);
  }
  if (r.agp_disponiveis) {
    box.appendChild(el("h3", "", "AGP (topos de formação)"));
    const ta = el("table");
    for (const [rot, n] of [["AGPs no portal", r.agp_disponiveis], ["lidos", r.agp_lidos],
                            ["com topos de formação", r.agp_com_topos], ["de outro poço (pasta trocada)", r.agp_de_outro_poco]]) {
      const tr = el("tr");
      tr.append(el("th", "", rot), el("td", "n", numero(n, 0)));
      ta.appendChild(tr);
    }
    box.appendChild(ta);
  }
  if (r.direcionais_disponiveis) {
    box.appendChild(el("h3", "", "Dados direcionais (trajetória)"));
    const td = el("table");
    for (const [rot, n] of [["Arquivos no portal", r.direcionais_disponiveis], ["lidos", r.direcionais_lidos],
                            ["com trajetória", r.direcionais_com_trajetoria]]) {
      const tr = el("tr");
      tr.append(el("th", "", rot), el("td", "n", numero(n, 0)));
      td.appendChild(tr);
    }
    box.appendChild(td);
  }
  if (r.esquemas_disponiveis) {
    box.appendChild(el("h3", "", "Esquemas de ferramentas"));
    const te = el("table");
    const linhas = [["Esquemas no portal", r.esquemas_disponiveis], ["lidos", r.esquemas_lidos],
                    ["com ferramentas reconhecidas", r.esquemas_com_ferramentas]];
    for (const [tipo, n] of Object.entries(r.esquemas_por_tipo || {}).sort((a, b) => b[1] - a[1])) {
      linhas.push([`· ${NOMES_TIPO_CORRIDA[tipo] || tipo}`, n]);
    }
    for (const [rot, n] of linhas) {
      const tr = el("tr");
      tr.append(el("th", "", rot), el("td", "n", numero(n, 0)));
      te.appendChild(tr);
    }
    box.appendChild(te);
  }
  for (const th of box.querySelectorAll("th")) comOrigem(th, th.querySelector(".bola") ? "lv.situacao" : "lv.contagem", { titulo: th.textContent.trim() });
  if (r.atualizado_em) box.appendChild(el("p", "ajuda", `Atualizado em ${dataCurta(r.atualizado_em)}.`));
}

async function exportarLevantamento() {
  const r = await chamar($("lv-exportar"), "exportar_levantamento", $("lv-bacia").value);
  if (r.ok) status(`Exportado: ${r.arquivos.join(" e ")}`, "ok");
}

// Chamado pelo motor a cada passo do levantamento.
window.eventoLevantamento = function (ev) {
  if (ev.tipo === "etapa") {
    $("lv-texto").textContent = ev.texto;
  } else if (["listagem", "arquivo", "agp", "direcional", "esquema"].includes(ev.tipo)) {
    const fase = { listagem: "1 · ", arquivo: "2 · ", agp: "3 · ", direcional: "3 · ", esquema: "4 · " }[ev.tipo];
    $("lv-texto").textContent = `${fase}${ev.texto} (${numero(ev.feito, 0)} de ${numero(ev.total, 0)})`;
    $("lv-texto").title = ev.texto;
    $("lv-barra").style.width = ev.total ? (100 * ev.feito / ev.total).toFixed(1) + "%" : "0%";
    if (ev.tipo === "listagem" && ev.feito === ev.total && !$("vista-mapa").hidden) consultarMapa();
  } else if (["fim", "cancelado", "erro"].includes(ev.tipo)) {
    lvAtivo = false;
    mostrarAtivo(false);
    if (ev.tipo === "fim") {
      status(`Levantamento concluído${ev.duracao_s != null ? ` em ${duracaoTexto(ev.duracao_s)}` : ""}: ${numero(ev.pocos, 0)} poço(s), ${numero(ev.arquivos_lidos, 0)} arquivo(s) conferidos pelo conteúdo` +
             (ev.agps_lidos ? `, ${numero(ev.agps_lidos, 0)} AGP(s) lidos` : "") +
             (ev.direcionais_lidos ? `, ${numero(ev.direcionais_lidos, 0)} arquivo(s) de dados direcionais` : "") +
             (ev.esquemas_lidos ? `, ${numero(ev.esquemas_lidos, 0)} esquema(s) de ferramentas lidos.` : "."), "ok");
    } else if (ev.tipo === "cancelado") {
      status("Levantamento cancelado. O que já foi lido fica salvo; levante de novo para continuar.", "ok");
    } else {
      status(`Levantamento interrompido: ${ev.erro}. O que já foi lido fica salvo.`, "erro");
    }
    carregarLevantamento();
    $("f-cor").value = "acervo";       // o Mapa passa a colorir pelo acervo
    trocarCorMapa();
  }
};

// ------------------------------------------------ ficha do poço: o que há no portal
function secaoAcervoFicha(corpo, acervo, corridas) {
  if (!acervo || !acervo.length) return;
  corpo.appendChild(el("p", "dp-sub", `Arquivos de perfil no acervo (${acervo.length})`));
  const ul = el("ul", "dic-lista acervo-lista");
  for (const a of acervo) {
    const li = el("li");
    const fmt = a.formato || "";
    const conferido = a.verificado === "conteudo";
    const tipoFmt = ["dlis", "lis", "las"].includes(fmt) ? "perfil" : ["tiff", "pdf", "png", "jpg"].includes(fmt) ? "documento" : "outro";
    const selo = el("span", "fmt " + tipoFmt, (NOMES_FORMATO[fmt] || (fmt || "?")) + (a.envelope === "tif" ? " em fita" : ""));
    selo.title = conferido ? "Conferido pelo conteúdo do arquivo" : "Pela extensão (não conferido)";
    if (!conferido) selo.textContent += " ?";
    const nome = el("span", "", `${a.pasta ? a.pasta + "/" : ""}${a.nome} · ${tamanho(a.tamanho)}`);
    nome.title = a.caminho;
    li.append(selo, nome);
    const sc = seloCorrida((corridas || {})[a.nome]);
    if (sc) nome.append(el("br"), sc);
    const lista = a.curvas ? JSON.parse(a.curvas) : [];
    if (lista.length) {
      const c = el("span", "ajuda", `${lista.length} curva(s)${a.curvas_completas ? "" : "+"}`);
      c.title = lista.join(" ") + (a.curvas_completas ? "" : "\n(lista do começo do arquivo; pode haver mais)");
      li.appendChild(c);
    }
    if (a.erro) li.appendChild(el("span", "ajuda", a.erro));
    ul.appendChild(li);
  }
  corpo.appendChild(ul);
}

// ------------------------------------------------ ficha do poço: AGP da ANP
const NIVEL_AGP = { F: "Formação", M: "Membro", G: "Grupo", S: "Supergrupo", C: "Camadas" };
const TIP_AGP = { L: "litoestratigráfica", C: "cronoestratigráfica", M: "marco", D: "discordância", O: "ostracodes",
                  Q: "sequência estratigráfica" };

// De onde saiu a profundidade medida da unidade (o AGP antigo de poço direcional traz a vertical)
const REFERENCIA_AGP = {
  medida: "Profundidade medida, da tabela \"unidades medidas\" do AGP",
  trajetoria: "Profundidade medida, calculada da vertical do AGP pela trajetória do poço",
  aproximada: "Aproximada: o AGP só traz a vertical desta unidade; medida estimada entre as unidades vizinhas",
  vertical: "Atenção: profundidade vertical; faltam dados para passar à medida",
};

function secaoAgpFicha(secoes, agps) {
  if (!agps || !agps.length) return;
  const g = agps[0];
  const n = (g.unidades || []).filter((u) => u.tip === "L").length;
  const corpo = secaoFicha(secoes, "fi-s-agp", "AGP: dados gerais do poço", [g.confere === 0 && "confira o poço", n && contar(n, "unidade", "unidades"),
    (g.testes || []).length && contar(g.testes.length, "teste", "testes"),
    (g.indicios || []).length && contar(g.indicios.length, "indício", "indícios")].filter(Boolean).join(" · "));
  if (g.confere === 0) {
    corpo.appendChild(el("p", "agp-aviso", `Este AGP (${g.cabecalho.poco_agp}) estava na pasta de ${g.poco_pasta} no portal.`));
  }
  const c = g.cabecalho || {};
  const t = el("table", "tabela ficha");
  linhaFicha(t, "Classificação", [c.classificacao, c.reclassificacao].filter(Boolean).join(" · "));
  linhaFicha(t, "Prof. final (sondador)", c.prof_final != null ? `${numero(c.prof_final, 1)} m` : "");
  linhaFicha(t, "Formação na prof. final", c.formacao_pf);
  linhaFicha(t, "Mesa rotativa", c.mesa_rotativa != null ? `${numero(c.mesa_rotativa, 1)} m` : "");
  linhaFicha(t, "Datum", c.datum);
  linhaFicha(t, "Cota altimétrica", c.bap != null ? `${numero(c.bap, 1)} m` : "");
  if (c.sigla_pais && c.sigla_pais_id !== c.poco_id) linhaFicha(t, "Nome antigo (Petrobras)", c.sigla_pais);
  corpo.appendChild(marcarOrigens(t, "agp"));
  const us = (g.unidades || []).filter((u) => u.tip === "L");
  if (us.length) {
    const tu = el("table", "tabela agp-tabela");
    const cab = el("tr");
    for (const h of ["Unidade", "Topo medido (m)", "Base medida (m)", "Fonte", "Qualidade"]) cab.appendChild(el("th", "", h));
    tu.appendChild(cab);
    for (const u of us) {
      const tr = el("tr");
      const nome = el("td", "", `${NIVEL_AGP[u.nivel] || ""} ${u.nome}`.trim());
      nome.title = `${u.sigla}${u.codigo ? ` · código ${u.codigo}` : ""} · ${u.tipo_desc || TIP_AGP[u.tip] || u.tip}` +
        (u.qualidade ? ` · qualidade: ${u.qualidade}` : "") + (u.metodo_desc ? ` · método: ${u.metodo_desc}` : "") +
        (u.desc_topo ? ` · topo: ${u.desc_topo}` : "");
      const tdTopo = el("td", ["aproximada", "vertical"].includes(u.referencia) ? "ql-questionavel" : "", numero(u.topo, 1));
      tdTopo.title = [REFERENCIA_AGP[u.referencia] || "Profundidade medida, como está no AGP",
        u.topo_vertical != null ? `vertical no AGP: ${numero(u.topo_vertical, 1)} m` : "",
        u.cota_topo != null ? `cota ${numero(u.cota_topo, 1)} m${u.cota_origem ? ", calculada pela trajetória do poço" : ""}` : ""]
        .filter(Boolean).join(" · ");
      tr.append(nome, tdTopo, el("td", "", u.base == null ? "—" : numero(u.base, 1)),
                el("td", "", [u.fonte, u.data && u.data !== "01/01/1900" ? u.data : ""].filter(Boolean).join(" · ")),
                el("td", u.qualidade === "questionável" ? "ql-questionavel" : "", u.qualidade || "—"));
      tu.appendChild(tr);
    }
    const quadro = el("div");
    const nota = el("details", "nota-agp");
    nota.append(el("summary", "", "O que são \"fonte\" e \"qualidade\"?"), notaFonteAgp(el("div", "nota-agp-texto")));
    quadro.append(marcarOrigens(tu, "agp"), nota);
    blocoDp(corpo, "Unidades, com fonte e qualidade", us.length, quadro);
  }
  const extras = [];
  if ((g.zonas || []).length) extras.push(`${g.zonas.length} zona(s)-reservatório`);
  if ((g.indicios || []).length) extras.push(`${g.indicios.length} indício(s) de hidrocarboneto`);
  if ((g.testemunhos || []).length) {
    extras.push(`${g.testemunhos.length} testemunho(s): ${g.testemunhos.slice(0, 6)
      .map((x) => `${numero(x.topo, 1)}–${numero(x.base, 1)} m`).join(", ")}${g.testemunhos.length > 6 ? "…" : ""}`);
  }
  if ((g.pressoes_cabo || []).length) extras.push(`${g.pressoes_cabo.length} pressão(ões) de teste a cabo`);
  if ((g.revestimentos || []).length) extras.push(`${g.revestimentos.length} revestimento(s)`);
  if ((g.litologia || []).length) extras.push(`litologia descrita em ${g.litologia.length} camada(s) (trilha na aba Perfis)`);
  for (const cr of g.corridas || []) {
    const partes = [];
    if (cr.rm != null) partes.push(`Rm ${numero(cr.rm, 3)}${cr.t_rm != null ? ` a ${numero(cr.t_rm, 1)} °F` : ""}`);
    if (cr.rmf != null) partes.push(`Rmf ${numero(cr.rmf, 3)}${cr.t_rmf != null ? ` a ${numero(cr.t_rmf, 1)} °F` : ""}`);
    if (cr.bht != null) partes.push(`BHT ${numero(cr.bht, 0)} °F`);
    if (partes.length) extras.push(`corrida ${cr.corrida}: ${partes.join(", ")}`);
  }
  // testes e amostras: o que é e onde em destaque, o resto em letra menor
  const ensaios = el("ul", "fi-lista");
  const ensaio = (titulo, detalhe, dica = "") => {
    const li = el("li");
    li.append(el("b", "", titulo), " ", el("span", "fi-det", detalhe));
    li.title = dica;
    ensaios.appendChild(li);
  };
  for (const ts of (g.testes || []).slice(0, 5)) {
    ensaio(`Teste ${ts.numero}, ${numero(ts.topo, 1)}–${numero(ts.base, 1)} m: ${semCaixaAlta(ts.resultado) || "—"}`,
      [ts.data, (ts.fluidos || []).length && `recuperado: ${ts.fluidos.join(", ").toLowerCase()}`,
       ts.pressao_estatica && `pressão estática ${numero(ts.pressao_estatica, 1)} ${ts.pressao_unidade}`,
       ts.salinidade_mg_l ? `salinidade ${numero(ts.salinidade_mg_l, 0)} mg/L de NaCl`
         : ts.salinidade_ppm && `salinidade ${numero(ts.salinidade_ppm, 0)} ppm`].filter(Boolean).join(" · "), ts.observacoes || "");
  }
  for (const a of g.amostras_cabo || []) {
    ensaio(`Amostra a cabo a ${numero(a.prof, 1)} m: ${(a.fluidos || []).join(", ").toLowerCase() || "—"}`,
      a.salinidade_mg_l ? `salinidade ${numero(a.salinidade_mg_l, 0)} mg/L de NaCl`
        : a.salinidade_arquivo ? `salinidade ${numero(a.salinidade_arquivo, 1)} (o AGP não diz a unidade)` : "");
  }
  if (ensaios.children.length) blocoDp(corpo, "Testes e amostras", (g.testes || []).length + (g.amostras_cabo || []).length, ensaios);
  if ((g.testes || []).length > 5) extras.unshift(`mostrados 5 de ${g.testes.length} testes; os outros estão no Leitor de AGP`);
  if (extras.length) {
    const ul = el("ul", "fi-lista");
    for (const x of extras) ul.appendChild(el("li", "", x));
    blocoDp(corpo, "O que mais há neste AGP", null, ul);
  }
  const fora = [...(g.nao_lidas || []), ...(g.desconhecidas || []).map((x) => `"${x}" (seção nova para o SIAPP)`)];
  if (fora.length) corpo.appendChild(notaFicha(`Está no texto completo, mas o SIAPP ainda não lê: ${fora.join(", ")}.`));
  const pe = el("div", "fi-pe");
  corpo.appendChild(pe);
  const bl = el("button", "btn secundario pequeno", "Ver no Leitor de AGP");
  bl.type = "button";
  bl.title = "Cada valor do AGP com a origem e a linha do arquivo";
  bl.onclick = () => irPara("docs", "abrirLeitorAgp", g.poco, g.caminho);
  pe.appendChild(bl);
  if (g.arquivo_local) {
    const b = el("button", "btn secundario pequeno", "Abrir o AGP");
    b.type = "button";
    b.title = "Abrir o texto completo no programa do computador";
    b.onclick = () => chamar(b, "abrir_agp", g.arquivo_local);
    pe.appendChild(b);
  }
}

function ligarLevantamento() {
  ligar("lv-carregar", "onclick", carregarCategoriasLevantamento);
  ligar("lv-iniciar", "onclick", iniciarLevantamento);
  ligar("lv-cancelar", "onclick", async () => {
    await chamar($("lv-cancelar"), "cancelar_levantamento");
    $("lv-texto").textContent = "Cancelando… termina o arquivo atual.";
  });
  ligar("lv-exportar", "onclick", exportarLevantamento);
  ligar("lv-pasta", "onclick", () => chamar($("lv-pasta"), "abrir_pasta_levantamento"));
}
