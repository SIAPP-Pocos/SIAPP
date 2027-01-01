// SIAPP — Início (0.58): o projeto aberto, os módulos com o estado de cada um e os outros projetos.
// Cada projeto é uma pasta com o seu banco e os seus arquivos (motor/projetos.py).
"use strict";

const ICONES_MODULO = {
  dados: '<path d="M2.5 4.5h11v8h-11z"/><path d="M2.5 7h11"/><path d="M6 9.5h4"/>',
  docs: '<path d="M4 1.8h5.5L12 4.3v9.9H4z"/><path d="M9.5 1.8v2.5H12"/><path d="M6 8h4M6 10.5h4"/>',
  perfis: '<path d="M4 2v12M8 2c-2 3 2 4 0 6s2 3 0 6M12 2v12"/>',
  mapa: '<path d="M8 14s-4.5-4.4-4.5-7.5a4.5 4.5 0 0 1 9 0C12.5 9.6 8 14 8 14z"/><circle cx="8" cy="6.5" r="1.6"/>',
  secao: '<path d="M3 2v12M8 2v12M13 2v12"/><path d="M3 5l5 1.5 5-1M3 9.5l5 1 5-.5"/>',
  bloco: '<path d="M8 1.8 13.5 5v6L8 14.2 2.5 11V5z"/><path d="M2.5 5 8 8.2 13.5 5M8 8.2v6"/>',
  viab: '<path d="M8 2 4.5 14M8 2l3.5 12M6 9h4M5.2 11.8h5.6M3 14h10"/>',
};
// 2.4: as áreas da barra do alto. Primeiro as que têm várias telas, depois as de uma tela só.
const AREAS_INICIO = [
  ["Dados", "dados", [["dados", "Acervo"], ["docs", "Documentos"]]],
  ["Geologia e Reservatório", "secao", [["secao", "Correlação"], ["bloco", "Modelagem"], ["geradora", "Rocha geradora"], ["armaz", "CO₂ e hidrogênio"]]],
  ["Mapa", "mapa", [["mapa", "Mapa"]]], ["Perfis", "perfis", [["perfis", "Perfis"]]],
  ["Viabilidade", "viab", [["viab", "Viabilidade"]]],
];
const EXTRAS = [["comunidade", "Comunidade", "Correções e dados compartilhados"]];

function svgIcone(caminhos) {
  return '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" ' +
         'stroke-linejoin="round" aria-hidden="true">' + caminhos + "</svg>";
}
const numInicio = (v) => numero(v || 0, 0);

let resumoInicio = null;       // a última resposta de inicio_resumo (o Tito usa para saber em que ponto o projeto está)

async function carregarInicio() {
  carregarProjetos();
  $("ini-sec-modulos").hidden = !projetoAberto;
  if (!projetoAberto) return;
  const r = await chamar(null, "inicio_resumo");
  if (!r.ok) return;
  resumoInicio = r;
  desenharModulos(r);
}

// ---------------------------------------------------------------- módulos
// Uma ou duas linhas com o estado de cada módulo e o próximo passo. `alerta`: há algo esperando por você.
function estadoModulo(k, r) {
  if (k === "dados") {
    const d = r.dados;
    return { linhas: [d.bacias.length ? `${d.bacias.join(", ")}: levantada(s)` : "Nenhuma bacia levantada ainda",
                      `${numInicio(d.pocos)} poços · ${numInicio(d.listados)} arquivos listados · ${numInicio(d.baixados)} baixados`],
             acao: d.bacias.length ? "Continuar" : "Começar" };
  }
  if (k === "docs") {
    const d = r.docs;
    if (!d.total) return { linhas: ["Nenhum documento baixado"], acao: "Abrir" };
    return { linhas: [`${numInicio(d.total)} documento(s)`, d.sem_texto ? `${numInicio(d.sem_texto)} sem texto (esperando o OCR)` : "Todos com texto"],
             acao: d.sem_texto ? "Processar" : "Abrir", alerta: d.sem_texto > 0 };
  }
  if (k === "perfis") {
    const d = r.perfis;
    if (!d.total) return { linhas: ["Nenhum arquivo de perfil baixado"], acao: "Abrir" };
    const falta = Math.max(0, d.total - d.lidos);
    return { linhas: [`${numInicio(d.total)} arquivo(s) de perfil`, falta ? `${numInicio(falta)} ainda não lido(s)` : "Todos lidos"],
             acao: "Abrir" };
  }
  if (k === "mapa") {
    const d = r.mapa;
    if (!d.cadastro) return { linhas: ["Cadastro da ANP não baixado", "Sem ele, o mapa fica vazio"], acao: "Baixar o cadastro",
                              ir: "cadastro", alerta: true };
    return { linhas: [`${numInicio(d.cadastro)} poços no cadastro da ANP`, `${numInicio(d.com_topos)} com topos de formação (AGP)`],
             acao: "Ver no mapa" };
  }
  if (k === "secao") {
    const d = r.secao;
    if (!d.ultima) return { linhas: ["Nenhuma seção montada"], acao: "Montar" };
    return { linhas: [`Última: ${dataCurta(d.ultima.quando)}, ${d.ultima.pocos} poço(s)`, `${d.n} seção(ões) no projeto`],
             acao: "Abrir" };
  }
  if (k === "geradora") {
    const d = r.geradora;
    if (!d.bacias.length) return { linhas: ["Geoquímica de nenhuma bacia baixada"], acao: "Começar" };
    return { linhas: [`${d.bacias.join(", ")}: geoquímica baixada`, `${numInicio(d.amostras)} amostras de ${numInicio(d.pocos)} poços`], acao: "Abrir" };
  }
  if (k === "armaz") {
    const d = r.armaz;
    if (!d.bacias) return { linhas: ["Falta ler os topos de uma bacia"], acao: "Abrir" };
    return { linhas: [`${contar(d.bacias, "bacia", "bacias")} com topos, em ${contar(d.pocos, "poço", "poços")}`,
      d.conclusoes ? `${contar(d.conclusoes, "conclusão guardada", "conclusões guardadas")}` : "Nenhuma conclusão guardada"], acao: "Abrir" };
  }
  if (k === "viab") {
    const d = r.viab;
    if (!d.ultima) return { linhas: ["Distância à infraestrutura e custo do duto", "Nenhuma conta guardada"], acao: "Abrir" };
    return { linhas: [`Última conta guardada: ${dataCurta(d.ultima)}`, `${d.n} conta(s) no projeto`], acao: "Abrir" };
  }
  const d = r.bloco;
  if (!d.ultimo) return { linhas: ["Nenhum modelo montado"], acao: "Montar" };
  return { linhas: [`Último: ${dataCurta(d.ultimo.quando)}, ${d.ultimo.pocos} poço(s)`, `${d.n} modelo(s) no projeto`],
           acao: "Abrir" };
}

function linhasModulo(e) {
  const ul = el("ul", "mod-linhas");
  e.linhas.forEach((t, i) => ul.appendChild(el("li", i === 1 && e.alerta ? "alerta" : "", t)));
  return ul;
}
function botaoModulo(k, nome, e) {
  const b = el("button", "btn secundario pequeno", e.acao);
  b.type = "button";
  b.setAttribute("aria-label", `${e.acao}: ${nome}`);
  b.onclick = () => trocarAba(e.ir || k);
  return b;
}

function desenharModulos(r) {
  const grade = limpar($("ini-modulos"));
  for (const [area, icone, telas] of AREAS_INICIO) {
    const c = el("div", "mod" + (telas.length > 1 ? " varias" : ""));
    const topo = el("div", "mod-topo");
    const ic = el("span", "mod-ic");
    ic.innerHTML = svgIcone(ICONES_MODULO[icone]);
    topo.append(ic, el("strong", "", area));
    c.appendChild(topo);
    if (telas.length === 1) {
      const [k, nome] = telas[0], e = estadoModulo(k, r);
      c.dataset.modulo = k;
      c.append(linhasModulo(e), botaoModulo(k, nome, e));
    } else {
      const lista = el("div");
      for (const [k, nome] of telas) {
        const e = estadoModulo(k, r), linha = el("div", "mod-tela"), texto = el("div");
        linha.dataset.modulo = k;
        texto.append(el("strong", "", nome), linhasModulo(e));
        linha.append(texto, botaoModulo(k, nome, e));
        lista.appendChild(linha);
      }
      c.appendChild(lista);
    }
    grade.appendChild(c);
  }
  const extras = limpar($("ini-extras"));
  for (const [k, nome, linha] of EXTRAS) {
    const b = el("button", "mod-extra");
    b.type = "button";
    b.append(el("strong", "", nome), el("span", "", linha));
    b.onclick = () => trocarAba(k);
    extras.appendChild(b);
  }
}

// ---------------------------------------------------------------- projetos
let projetosConhecidos = [];

async function carregarProjetos() {
  const r = await chamar(null, "projetos");
  if (!r.ok) return;
  projetosConhecidos = r.projetos;
  const aberto = r.projetos.find((p) => p.aberto);
  if (aberto) {
    $("ini-nome").textContent = aberto.nome;
    $("ini-rotulo").textContent = aberto.bacias.length ? `Projeto · ${aberto.bacias.join(", ")}` : "Projeto";
    mostrarProjetoNoTopo(aberto.pasta, aberto.nome);
  }
  const grade = limpar($("ini-projetos"));
  for (const p of r.projetos) grade.appendChild(cartaoProjeto(p));
  const novo = el("button", "proj proj-novo");
  novo.type = "button";
  novo.id = "ini-novo";
  novo.append(el("span", "proj-mais", "+"), el("strong", "", "Novo projeto"),
              el("span", "ajuda", "Uma pasta separada, com as suas bacias, arquivos e modelos."));
  novo.onclick = novoProjeto;
  grade.appendChild(novo);
  $("ini-restaurar").onclick = restaurarCopia;
}

// Minimapa: os poços do projeto (amostra) num retângulo, sem fundo: dá a forma da área de trabalho.
function miniMapa(pontos) {
  if (!pontos || !pontos.length) return '<svg viewBox="0 0 160 76" aria-hidden="true"></svg>';
  const xs = pontos.map((p) => p[0]), ys = pontos.map((p) => p[1]);
  let x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const kx = Math.cos(((y0 + y1) / 2) * Math.PI / 180);          // graus de longitude encolhem com a latitude
  let w = Math.max((x1 - x0) * kx, 0.02), h = Math.max(y1 - y0, 0.02);
  const esc = Math.min(144 / w, 64 / h);
  const ox = 8 + (144 - w * esc) / 2, oy = 6 + (64 - h * esc) / 2;
  const pts = pontos.map(([x, y]) =>
    `<circle cx="${(ox + (x - x0) * kx * esc).toFixed(1)}" cy="${(oy + (y1 - y) * esc).toFixed(1)}" r="1.8"/>`).join("");
  return `<svg viewBox="0 0 160 76" aria-hidden="true"><g class="mm-pocos">${pts}</g></svg>`;
}

function cartaoProjeto(p) {
  const c = el("div", "proj" + (p.aberto ? " aberto" : "") + (p.existe ? "" : " sumido"));
  c.dataset.pasta = p.pasta;
  const mapa = el("div", "proj-mapa");
  mapa.innerHTML = miniMapa(p.pontos);
  if (p.aberto) mapa.appendChild(el("span", "proj-selo", "aberto"));
  const corpo = el("div", "proj-corpo");
  const nome = el("div", "proj-nome");
  nome.append(el("strong", "", p.nome));
  const ren = el("button", "link proj-renomear", "renomear");
  ren.type = "button";
  ren.title = "Mudar o nome do projeto (a pasta continua a mesma)";
  ren.onclick = (ev) => { ev.stopPropagation(); renomearProjeto(p); };
  const acoes = el("span", "proj-acoes");
  acoes.appendChild(ren);
  if (p.existe) {
    const cop = el("button", "link proj-renomear proj-copia", "salvar cópia");
    cop.type = "button";
    cop.title = "Guardar o projeto num arquivo .zip, para restaurar depois ou em outro computador";
    cop.onclick = (ev) => { ev.stopPropagation(); salvarCopia(p); };
    acoes.appendChild(cop);
  }
  if (p.existe && !p.aberto && !p.principal) {       // 1.8: o aberto e o principal não se apagam
    const apg = el("button", "link proj-renomear proj-apagar", "apagar");
    apg.type = "button";
    apg.title = "Mandar a pasta do projeto para a Lixeira do Windows (dá para restaurar)";
    apg.onclick = (ev) => { ev.stopPropagation(); apagarProjeto(p); };
    acoes.appendChild(apg);
  }
  const bacias = el("div", "proj-bacias");
  for (const b of p.bacias.slice(0, 4)) bacias.appendChild(el("span", "proj-chip", b));
  if (!p.bacias.length) bacias.appendChild(el("span", "ajuda", "sem bacia ainda"));
  const nums = el("dl", "proj-n");
  for (const [v, rot] of [[p.pocos, "poços"], [p.arquivos, "arquivos"], [p.documentos, "documentos"], [p.perfis, "perfis"]]) {
    nums.append(el("dt", "", numInicio(v)), el("dd", "", rot));
  }
  corpo.append(nome, bacias, nums, acoes);
  if (!p.existe) corpo.appendChild(el("p", "ajuda", "Pasta não encontrada: foi movida ou apagada?"));
  c.append(mapa, corpo);
  c.title = p.pasta;
  if (!p.aberto && p.existe) {
    c.classList.add("clicavel");
    c.tabIndex = 0;
    c.setAttribute("role", "button");
    c.onclick = () => trocarProjeto(p);
    c.onkeydown = (ev) => { if (ev.key === "Enter") trocarProjeto(p); };
  }
  return c;
}

async function trocarProjeto(p) {
  if (!projetoAberto) {
    inicioAbertura();
    const r = await chamar(null, "projeto_abrir", p.pasta);
    fimAbertura();
    if (r.ok) { liberarProjeto(r); status(`Projeto aberto: ${p.nome}.`, "ok"); }
    return;
  }
  const corpo = el("div");
  corpo.append(el("p", "", `O SIAPP fecha e abre de novo, já em “${p.nome}”. Downloads e leituras em andamento precisam terminar antes.`));
  abrirDialogo(`Abrir ${p.nome}?`, corpo, [
    botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo("Abrir este projeto", "btn", async (ev) => {
      const r = await chamar(ev.currentTarget, "projeto_abrir", p.pasta);
      if (r.ok) { fecharDialogo(); status(`Abrindo ${p.nome}…`, "trab"); }
    }),
  ]);
}

function novoProjeto() {
  const f = el("form", "form-projeto");
  const rotNome = el("label", "", "Nome do projeto");
  const nome = el("input");
  nome.id = "np-nome";
  nome.maxLength = 60;
  nome.placeholder = "ex.: Guamaré — modelo 3D";
  rotNome.appendChild(nome);
  const caixa = el("fieldset", "np-bacias");
  caixa.appendChild(el("legend", "", "Bacias (pode mudar depois)"));
  for (const o of $("sel-bacia").options) {
    const r = el("label", "opcao");
    const c = el("input");
    c.type = "checkbox";
    c.value = o.value;
    r.append(c, el("span", "", o.value));
    caixa.appendChild(r);
  }
  f.append(rotNome, caixa, el("p", "ajuda", "Fica numa pasta própria, em projetos\\ ao lado do SIAPP: arquivos, banco e modelos separados dos outros projetos."));
  const criar = async (ev) => {
    if (ev) ev.preventDefault();
    const bacias = [...caixa.querySelectorAll("input:checked")].map((c) => c.value);
    const r = await chamar($("dlg-pe").querySelector(".btn:not(.secundario)"), "projeto_criar", nome.value, bacias);
    if (!r.ok) return;
    fecharDialogo();
    await carregarProjetos();
    const p = projetosConhecidos.find((x) => x.pasta === r.pasta);
    status(`Projeto “${r.nome}” criado.`, "ok");
    if (p) trocarProjeto(p);
  };
  f.onsubmit = criar;
  abrirDialogo("Novo projeto", f, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
                                   botaoDialogo("Criar", "btn", criar)]);
  nome.focus();
}

function renomearProjeto(p) {
  const f = el("form");
  const inp = el("input");
  inp.id = "rp-nome";
  inp.value = p.nome;
  inp.maxLength = 60;
  f.appendChild(inp);
  const salvar = async (ev) => {
    if (ev) ev.preventDefault();
    const r = await chamar(null, "projeto_renomear", p.pasta, inp.value);
    if (!r.ok) return;
    fecharDialogo();
    carregarProjetos();
  };
  f.onsubmit = salvar;
  abrirDialogo("Renomear o projeto", f, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
                                         botaoDialogo("Salvar", "btn", salvar)]);
  inp.select();
}

// 1.8: apagar um projeto. Mostra o que some e manda a pasta inteira para a Lixeira (dá para restaurar).
async function apagarProjeto(p) {
  const r = await chamar(null, "projeto_impacto_apagar", p.pasta);
  if (!r.ok) return;
  const corpo = el("div");
  corpo.appendChild(el("p", "", `A pasta inteira do projeto “${r.nome}” (${tamanho(r.bytes)}, ` +
    `${numInicio(r.n_arquivos_pasta)} arquivo(s)) vai para a Lixeira do Windows.`));
  const ul = el("ul", "lista-apagar");
  const itens = [[r.pocos, "poço(s) no projeto"], [r.arquivos, "arquivo(s) baixado(s)"],
                 [r.documentos, "documento(s)"], [r.perfis, "arquivo(s) de perfil"],
                 [r.transcritos, "dado(s) transcrito(s) por você"], [r.secoes, "seção(ões) de correlação"],
                 [r.blocos, "modelo(s) 3D"]].filter(([n]) => n);
  for (const [n, rot] of itens) ul.appendChild(el("li", "", `${numInicio(n)} ${rot}`));
  if (itens.length) corpo.appendChild(ul);
  corpo.appendChild(el("p", "ajuda", "Dá para restaurar pela Lixeira (restaure a pasta no mesmo lugar e ela volta à " +
    "lista). Os outros projetos não mudam. Se a pasta for grande demais para a Lixeira, o Windows avisa antes de apagar."));
  if (r.transcritos || r.secoes || r.blocos) {
    corpo.appendChild(el("p", "aviso-apagar", "Seu trabalho neste projeto (transcrições, seções e modelos) vai junto. " +
      "Para guardar, use antes “salvar cópia” no cartão do projeto."));
  }
  abrirDialogo(`Apagar o projeto “${r.nome}”?`, corpo, [
    botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo("Mandar para a Lixeira", "btn perigo", async (ev) => {
      const x = await chamar(ev.currentTarget, "projeto_apagar", p.pasta);
      if (!x.ok) return;
      fecharDialogo();
      status(x.destino === "lixeira" ? `O projeto “${x.nome}” foi para a Lixeira.` : `O projeto “${x.nome}” foi apagado.`, "ok");
      carregarProjetos();
    }),
  ]);
  $("dlg-pe").querySelector(".btn.secundario").focus();   // o padrão (Enter) é não apagar
}

// ---------------------------------------------------------------- cópia de segurança (2.0)
const MODOS_COPIA = [
  ["trabalho", "Só o meu trabalho", "Transcrições, topos, textos lidos, seções, modelos, avaliações e exportações. Os arquivos " +
    "baixados ficam de fora: dá para baixar de novo."],
  ["completa", "Tudo, com os arquivos baixados", "Também os documentos e perfis do REATE e os dados públicos. Pode ficar grande."],
];

function progressoCopia(p) {
  const t = $("copia-andamento");
  if (t) t.textContent = `${p.texto}: ${p.por_cento}%`;
}

// Enquanto copia, o diálogo mostra o andamento; fechar o diálogo cancela.
function dialogoCopia(titulo) {
  const corpo = el("div");
  const t = el("p", "", "Escolha o lugar na janela que abriu.");
  t.id = "copia-andamento";
  t.setAttribute("role", "status");
  corpo.appendChild(t);
  abrirDialogo(titulo, corpo, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo)]);
  aoFecharDialogo = () => api.projeto_copia_cancelar();
}

function fecharDialogoCopia() {
  if (!$("copia-andamento")) return;
  aoFecharDialogo = null;
  fecharDialogo();
}

async function salvarCopia(p) {
  const r = await chamar(null, "projeto_copia_opcoes", p.pasta);
  if (!r.ok) return;
  const corpo = el("div", "form-projeto");
  corpo.appendChild(el("p", "", "O projeto vira um arquivo .zip. Guarde em outro disco, pen drive ou nuvem."));
  for (const [modo, rotulo, texto] of MODOS_COPIA) {
    const t = r.tamanhos[modo];
    const linha = el("label", "opcao copia-opcao");
    const c = el("input");
    c.type = "radio";
    c.name = "copia-modo";
    c.value = modo;
    c.checked = modo === "trabalho";
    const txt = el("span");
    txt.append(el("strong", "", `${rotulo} (${tamanho(t.bytes)} antes de compactar)`), el("span", "ajuda", texto));
    linha.append(c, txt);
    corpo.appendChild(linha);
  }
  const x0 = r.restritos, temRestrito = x0.camadas.length + x0.marcacoes + x0.blocos > 0;
  const incluir = el("input");
  if (temRestrito) {
    Object.assign(incluir, { type: "checkbox", id: "copia-restritos" });
    const l = el("label", "opcao copia-opcao aviso-restrito"), t = el("span");
    const quais = [...x0.camadas, ...(x0.marcacoes ? [`${x0.marcacoes} marcação(ões) copiada(s) de dado restrito`] : []),
      ...(x0.blocos ? [`${x0.blocos} bloco(s) 3D com falha restrita`] : [])];
    t.append(el("strong", "", "Incluir também o dado restrito"), el("span", "ajuda", `${quais.join(", ")}. Sem marcar, fica fora da cópia. ` +
      "Imagens e relatórios já exportados vão de qualquer jeito."));
    l.append(incluir, t);
    corpo.appendChild(l);
  }
  abrirDialogo(`Salvar uma cópia de “${r.nome}”`, corpo, [
    botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo("Escolher onde guardar…", "btn", async () => {
      const modo = corpo.querySelector("input[name='copia-modo']:checked").value;
      dialogoCopia(`Salvando a cópia de “${r.nome}”`);
      const x = await chamar(null, "projeto_copia_salvar", p.pasta, modo, temRestrito && !incluir.checked);
      fecharDialogoCopia();
      if (!x.ok) return;
      if (x.cancelado) { status("Cópia cancelada: nada foi gravado."); return; }
      const falta = x.fora.length ? ` ${x.fora.length} arquivo(s) ficaram de fora: ${x.fora.slice(0, 3).join(", ")}.` : "";
      status(`Cópia salva e conferida (${tamanho(x.bytes)}): ${x.arquivo}.${falta}`, falta ? "erro" : "ok");
    }),
  ]);
}

async function restaurarCopia() {
  const r = await chamar($("ini-restaurar"), "projeto_copia_escolher");
  if (!r.ok || r.cancelado) return;
  const f = el("form", "form-projeto");
  f.appendChild(el("p", "", `Cópia de “${r.previa.nome}”, feita em ${dataCurta(r.previa.criada)}: ` +
    `${numInicio(r.previa.arquivos)} arquivo(s), ${tamanho(r.previa.bytes)}.`));
  if (r.previa.modo === "trabalho") {
    f.appendChild(el("p", "ajuda", "Esta cópia não tem os arquivos baixados. Os dados já lidos voltam; para abrir um " +
      "documento ou perfil original, baixe-o de novo no Acervo."));
  }
  const rot = el("label", "", "Nome do projeto");
  const nome = el("input");
  nome.id = "rc-nome";
  nome.maxLength = 60;
  nome.value = r.nome_sugerido;
  rot.appendChild(nome);
  f.append(rot, el("p", "ajuda", "Vira um projeto novo na lista. Os projetos que você já tem não mudam. " +
    "Restaure só cópias suas ou de quem você confia."));
  const restaurar = async (ev) => {
    if (ev) ev.preventDefault();
    const escolhido = nome.value;
    if (escolhido.trim().length < 2) { status("Dê um nome ao projeto (2 letras ou mais).", "erro"); return; }
    dialogoCopia("Restaurando a cópia");
    $("copia-andamento").textContent = "Preparando…";
    const x = await chamar(null, "projeto_copia_restaurar", escolhido);
    fecharDialogoCopia();
    if (!x.ok) return;
    if (x.cancelado) { status("Restauração cancelada: nenhum projeto foi criado."); return; }
    await carregarProjetos();
    status(`Projeto “${x.nome}” restaurado.`, "ok");
    const p = projetosConhecidos.find((y) => y.pasta === x.pasta);
    if (p) trocarProjeto(p);
  };
  f.onsubmit = restaurar;
  abrirDialogo("Restaurar uma cópia", f, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
                                          botaoDialogo("Restaurar", "btn", restaurar)]);
}

function ligarInicio() {}
