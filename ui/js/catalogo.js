// SIAPP — Acervo › Catálogo do REATE: bacias, categorias, poços, árvore de arquivos e downloads.
"use strict";

let pocosAtuais = [];

async function escolherPasta(ev) {
  inicioAbertura();
  const r = await chamar((ev && ev.currentTarget) || $("ini-pasta"), "escolher_pasta");
  fimAbertura();
  if (!r.ok || r.cancelado) return;
  liberarProjeto(r);
  status(r.bacia_anterior
    ? `Projeto existente aberto (última bacia: ${r.bacia_anterior}).`
    : "Projeto criado — siapp.json gravado na pasta.", "ok");
}

// Abre a pasta do projeto sem o diálogo (preferência "abrir ao iniciar").
async function abrirProjetoSozinho() {
  inicioAbertura();
  const r = await chamar(null, "abrir_projeto_padrao");
  fimAbertura();
  if (!r.ok) return false;
  liberarProjeto(r);
  status(`Projeto aberto: ${r.pasta.split(/[\\/]/).pop()}` +
         (r.bacia_anterior ? ` (última bacia: ${r.bacia_anterior})` : "") + ". Abre sozinho ao iniciar (Configurações).", "ok");
  return true;
}

// O projeto ficou aberto (nesta janela ou em outra): libera as abas.
function liberarProjeto(r) {
  const primeiraVez = !projetoAberto;
  projetoAberto = true;
  if (tg.dados) tirarTemperatura();              // era de outro projeto
  esquecerGeradora();
  esquecerArmazenamento();
  if (ls.info) esquecerSismica();
  esquecerLevantamentos();
  if (r.bacia_anterior) baciaAnterior = r.bacia_anterior;
  aoAbrirProjeto(r);
  liberar("etapa-bacia");
  $("sel-bacia").disabled = false;
  $("btn-conectar").disabled = false;
  if (r.bacia_anterior) $("sel-bacia").value = r.bacia_anterior;
  if (primeiraVez) aplicarLayout(new Set(abasVisiveis()));
  if (r.do_acervo_comum) setTimeout(() => avisarAcervoComum(r.do_acervo_comum), 0);   // depois do aviso de quem abriu
  atualizarBasesAcervo();
  agendarBases();
}

// 2.0: cadastro e produção da ANP chegam sozinhos quando a cópia mensal da Comunidade muda. Confere pouco depois de abrir
// o projeto e a cada 6 horas com o SIAPP aberto (o motor só vai à internet uma vez por dia).
let relogioBases = null;
function agendarBases(ms = 4000) {
  if (MODO_JANELA) return;                       // só a janela principal confere
  clearTimeout(relogioBases);
  relogioBases = setTimeout(async () => { await conferirBases(); agendarBases(6 * 3600 * 1000); }, ms);
}

async function conferirBases() {
  let r;
  try { r = await api.bases_conferir(); } catch (e) { return; }
  if (!r || !r.ok) return;
  atualizarBasesAcervo();
  const partes = [];
  if (r.cadastro) partes.push(`cadastro (${numero(r.cadastro.pocos, 0)} poços)`);
  const n = (r.producao || []).length;
  if (n) partes.push(`produção de ${n <= 3 ? r.producao.join(", ") : n + " campos"}`);
  if (r.todos_os_campos) partes.push("produção de todos os campos (Viabilidade › Comparar campos)");
  if (!partes.length) return;
  status(`Bases atualizadas com os dados da ANP copiados em ${r.copia_de}: ${partes.join(" e ")}.`, "ok");
  if (r.cadastro && mapa) cadastroMudouSozinho();
  if (n && $("pr-campo").value) mostrarResumoProducao();
}

// o motor avisa o que está baixando (texto vazio = acabou)
function basesAtualizando(d) {
  if ($("bases-andamento")) {
    $("bases-andamento").hidden = !d.texto;
    $("bases-andamento").textContent = d.texto ? `Atualizando sozinho: ${d.texto}…` : "";
  }
}

// Cadastro, produção e camadas: a data de cada base na tela dela e um ponto na opção do Acervo quando falta baixar o
// cadastro ou quando a base já passou do prazo do SIAPP para lembrar de atualizar.
async function atualizarBasesAcervo() {
  if (!projetoAberto || !$("bases-cadastro")) return;
  const r = await api.bases_situacao();
  if (!r || !r.ok) return;
  const quando = (b) => b.estado === "nunca" ? "nunca baixado" : b.estado === "opcional" ? "nada baixado" :
    b.conferido_em ? `em dia (conferido em ${dataCurta(b.conferido_em)})` :
    `${b.estado === "velha" ? "atualize: " : ""}de ${dataCurta(b.em)}`;
  const txt = {
    cadastro: quando(r.cadastro),
    producao: (r.producao.incompletos || []).length ? `incompleta: ${r.producao.incompletos.join(", ")} (baixe de novo)`
      : r.producao.n ? `${r.producao.n} campo(s), ${quando(r.producao)}` : quando(r.producao),
    camadas: r.camadas.n ? `${r.camadas.n} camada(s), ${quando(r.camadas)}` : quando(r.camadas),
  };
  for (const k of ["cadastro", "producao", "camadas"]) {
    const s = $("bases-" + k);
    if (!s) continue;
    s.textContent = txt[k];
    const atencao = r[k].estado === "nunca" || r[k].estado === "velha";
    s.classList.toggle("atencao", atencao);
    $("bases-aviso-" + k).hidden = !atencao;
    document.querySelector(`.sub-base[data-sub="${k}"]`).title = (!atencao ? ""
      : r[k].estado === "nunca" ? "Falta baixar o cadastro da ANP (o mapa depende dele). "
      : k === "producao" && (r.producao.incompletos || []).length ? "A última atualização da produção não trouxe todos os arquivos. "
      : `Tem mais de ${r.dias} dias: vale atualizar. `) + "Vale para todos os projetos deste computador." +
      (r.automatica && k !== "camadas" ? " Atualiza sozinho quando os dados mudam." : "");
  }
}

// 1.8: o que veio pronto de outro projeto do computador (cadastro, produção, camadas), sem baixar de novo
function avisarAcervoComum(u) {
  const partes = [];
  if (u.cadastro) partes.push(`o cadastro da ANP (${numero(u.cadastro.pocos, 0)} poços, importado em ${dataCurta(u.cadastro.importado_em)})`);
  if ((u.producao || []).length) partes.push(`a produção de ${u.producao.length === 1 ? "um campo" : u.producao.length + " campos"} (${u.producao.join(", ")})`);
  if ((u.camadas || []).length) partes.push(`${u.camadas.length} camada(s) geográfica(s)`);
  if (partes.length) status(`Do acervo comum do computador, sem baixar de novo: ${partes.join("; ")}.`, "ok");
}

async function conectar() {
  const bacia = $("sel-bacia").value;
  status(`Conectando ao REATE — Bacia ${bacia}…`, "trab");
  const r = await chamar($("btn-conectar"), "conectar", bacia);
  if (!r.ok) return;
  status(r.acervo_comum
    ? `Conectado à Bacia ${bacia}. O levantamento dela feito no projeto “${r.acervo_comum.projeto}” em ` +
      `${dataCurta(r.acervo_comum.quando)} já vale aqui (acervo comum do computador).`
    : `Conectado à Bacia ${bacia}. Catálogo salvo em ${r.salvo_em}.`, "ok");
  desenharConexao(r, bacia);       // na primeira vez, a lista das pastas segue em segundo plano (com a mensagem dela)
}

// Desenha as categorias de uma conexão (do clique em Conectar ou do "Ver arquivos" da ficha, 0.65).
function desenharConexao(r, bacia) {
  baciaConectada = bacia;
  // a lista e a gaveta abertas eram da bacia anterior: some com elas
  pedidoLista++;
  fecharGaveta();
  pocosAtuais = [];
  baciaDaLista = "";
  $("painel-pocos").hidden = true;
  $("vazio").hidden = false;

  const lista = $("lista-cat");
  lista.innerHTML = "";
  for (const c of r.categorias) {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.textContent = c.nome;
    b.onclick = () => listarPocos(c.nome, b);
    li.appendChild(b);
    lista.appendChild(li);
  }
  liberar("etapa-categoria");
  liberar("etapa-cada-poco");
  $("ajuda-categoria").textContent =
    `${r.categorias.length} categorias em ${r.base}. Clique para listar os poços.`;
  atualizarBaciaLevantamento();
  if (r.listar_pastas) listarPastasBacia(bacia);
  else if (r.pastas) mostrarPastas(r.pastas, bacia);
}

// 1.8: sem o botão "Catalogar". Na primeira vez que a bacia é conectada no projeto, o SIAPP lista sozinho as pastas
// de poço de todas as categorias (só a lista; nada é baixado), para o mapa marcar quem tem pasta no REATE.
let listandoPastas = "";
async function listarPastasBacia(bacia) {
  if (listandoPastas === bacia) return;
  listandoPastas = bacia;
  const info = limpar($("pastas-info"));
  info.hidden = false;
  info.textContent = "Listando as pastas de poço da bacia (só na primeira vez; nada é baixado)…";
  status(`Listando as pastas de poço de ${bacia} em segundo plano. Pode usar o resto do SIAPP enquanto isso.`, "trab");
  const r = await chamar(null, "catalogar_bacia", bacia);
  listandoPastas = "";
  if (baciaConectada !== bacia) return;
  if (!r.ok) {
    info.textContent = "Não deu para listar as pastas de poço agora. ";
    info.appendChild(botaoListarDeNovo(bacia));
    return;
  }
  mostrarPastas(r.pastas, bacia);
  status(`${bacia}: ${numero(r.pocos, 0)} pastas de poço listadas em ${r.categorias} categoria(s).`, "ok");
  if (!$("vista-mapa").hidden) consultarMapa();
}

function mostrarPastas(p, bacia) {
  const info = limpar($("pastas-info"));
  info.hidden = false;
  info.append(`${numero(p.pocos || 0, 0)} pastas de poço listadas em ${dataCurta(p.quando)}. `);
  info.appendChild(botaoListarDeNovo(bacia));
}

function botaoListarDeNovo(bacia) {
  const b = el("button", "link", "Listar de novo");
  b.type = "button";
  b.id = "pastas-de-novo";
  b.title = "Lista de novo as pastas de poço de todas as categorias (o portal pode ter pastas novas)";
  b.onclick = () => listarPastasBacia(bacia);
  return b;
}

// Listar uma categoria grande leva segundos. Se nesse meio-tempo o usuário listar
// outra categoria ou conectar em outra bacia, a resposta antiga é descartada.
let pedidoLista = 0;
let baciaDaLista = "";    // bacia da lista de poços que está na tela

async function listarPocos(categoria, botao) {
  document.querySelectorAll(".lista-cat button").forEach((b) => b.classList.remove("ativa"));
  botao.classList.add("ativa");
  status(`Listando poços de "${categoria}"…`, "trab");

  const meu = ++pedidoLista;
  const bacia = baciaConectada;
  const r = await chamar(null, "listar_pocos", categoria, bacia);
  if (meu !== pedidoLista || bacia !== baciaConectada) {
    if (r.ok) status(`A lista de "${categoria}" (${bacia}) chegou depois da troca e foi guardada na bacia ${bacia}, sem aparecer aqui.`, "ok");
    return;
  }
  if (!r.ok) return;
  desenharListaPocos(r, categoria, bacia);
  status(`${r.pocos.length} poços em "${categoria}". Lista salva em ${r.salvo_em}.`, "ok");
}

function desenharListaPocos(r, categoria, bacia) {
  document.querySelectorAll(".lista-cat button").forEach((b) => b.classList.toggle("ativa", b.textContent === categoria));
  fecharGaveta();
  listaParcial = !!r.parcial;
  pocosAtuais = r.pocos;
  comunidadeLista = r.comunidade || {};
  baciaDaLista = r.bacia || bacia;
  $("vazio").hidden = true;
  $("painel-pocos").hidden = false;
  $("titulo-pocos").textContent = categoria;
  resumoBase = `${r.pocos.length} poços`;
  if (r.partes.length) resumoBase += ` · reunidos de ${r.partes.length} subpastas "parte"`;
  if (r.duplicados.length) resumoBase += ` · ${r.duplicados.length} repetido(s) entre partes`;
  if (r.arquivos_soltos.length) resumoBase += ` · ${r.arquivos_soltos.length} arquivo(s) solto(s)`;
  if (r.parcial) resumoBase = "só este poço (a categoria ainda não foi listada: clique nela, à esquerda, para ver todos)";
  else if (r.pocos.length) resumoBase += " · clique num poço para ver os arquivos";
  $("filtro").value = "";
  desenharPocos();
}

let resumoBase = "";
let comunidadeLista = {};     // 1.3: {nome da pasta: dados da comunidade}, só dos poços que têm
let listaParcial = false;     // 0.65: categoria mostrada só com o poço aberto pela ficha

function desenharPocos() {
  const termo = $("filtro").value.trim().toUpperCase();
  const visiveis = termo ? pocosAtuais.filter((p) => p.nome.toUpperCase().includes(termo)) : pocosAtuais;
  $("resumo-pocos").textContent = termo && !listaParcial ? `${visiveis.length} de ${pocosAtuais.length} poços` : resumoBase;
  const grade = $("grade-pocos");
  grade.innerHTML = "";
  const frag = document.createDocumentFragment();
  for (const p of visiveis) {
    const li = document.createElement("li");
    const b = document.createElement("button");
    b.textContent = p.nome;
    b.title = (p.parte ? `${p.nome}\nem ${p.parte}` : p.nome) + "\nClique para ver os arquivos";
    const com = comunidadeLista[p.nome];
    if (com) {
      const n = com.fatos + com.interpretacoes;
      b.appendChild(el("span", "marca-com", "C"));
      b.title += `\n${n} dado(s) da comunidade` + (com.autores.length ? ` (${com.autores.join(", ")})` : "");
      b.setAttribute("aria-label", `${p.nome}, com dados da comunidade`);
    }
    if (pocoAberto === p.nome) b.classList.add("ativo");
    b.onclick = () => explorarPoco(p, b);
    li.appendChild(b);
    frag.appendChild(li);
  }
  grade.appendChild(frag);
}

// ------------------------------------------------------- explorar um poço
let pedidoAtual = 0;      // descarta respostas de cliques antigos
let pocoAberto = null;

function abrirGaveta() { $("gaveta").hidden = false; }
function fecharGaveta() {
  $("gaveta").hidden = true;
  pocoAberto = null;
  pedidoAtual++;
  document.querySelectorAll("#grade-pocos button.ativo").forEach((b) => b.classList.remove("ativo"));
}

async function explorarPoco(p, botao) {
  document.querySelectorAll("#grade-pocos button.ativo").forEach((b) => b.classList.remove("ativo"));
  botao.classList.add("ativo");
  pocoAberto = p.nome;
  const meu = ++pedidoAtual;

  $("g-titulo").textContent = p.nome;
  $("g-sub").textContent = [$("titulo-pocos").textContent, p.parte].filter(Boolean).join(" · ");
  $("g-resumo").innerHTML = "";
  $("g-arvore").innerHTML = "";
  $("g-arvore").appendChild(el("li", "carregando", "Lendo as pastas do poço no portal…"));
  $("g-rodape").textContent = "";
  $("g-acoes").hidden = true;
  arquivosGaveta = new Map();
  abrirGaveta();
  status(`Mapeando ${p.nome}…`, "trab");

  const r = await chamar(null, "explorar_poco", p.nome, p.caminho, $("titulo-pocos").textContent, p.parte, baciaDaLista);
  if (meu !== pedidoAtual) return;          // usuário já clicou em outro poço
  $("g-arvore").innerHTML = "";
  if (!r.ok) {
    $("g-arvore").appendChild(el("li", "erro-arvore", r.erro || "Falha ao ler o poço."));
    return;
  }

  // resumo
  const res = $("g-resumo");
  res.append(el("span", "chip forte", `${r.resumo.n_arquivos} arquivos`),
             el("span", "chip forte", tamanho(r.resumo.tamanho_total)));
  for (const [ext, n] of Object.entries(r.resumo.por_extensao)) {
    const perfil = [".dlis", ".lis", ".las"].includes(ext);
    res.appendChild(el("span", "chip" + (perfil ? " perfil" : ""), `${ext.replace(".", "").toUpperCase()} ${n}`));
  }

  // árvore (começa pelos filhos: a raiz é o próprio poço)
  const raiz = $("g-arvore");
  if (!r.arvore.filhos.length) raiz.appendChild(el("li", "carregando", "Pasta vazia no portal."));
  for (const f of r.arvore.filhos) raiz.appendChild(noArvore(f));
  $("g-acoes").hidden = arquivosGaveta.size === 0;
  atualizarSelecao();

  const avisos = [`${r.resumo.n_pastas_lidas} pasta(s) lida(s). Árvore salva em ${r.salvo_em}.`];
  if (r.incompleto) avisos.push("Atenção: a árvore é grande demais e foi lida só em parte.");
  $("g-rodape").textContent = avisos.join(" ");
  const nBaixados = [...arquivosGaveta.values()].filter((a) => a.no.baixado).length;
  status(`${p.nome}: ${r.resumo.n_arquivos} arquivos, ${tamanho(r.resumo.tamanho_total)}` +
         (nBaixados ? ` · ${nBaixados} já baixado(s).` : "."), "ok");
}

function noArvore(n) {
  const li = el("li");
  if (n.pasta) {
    const det = el("details");
    det.open = true;
    const sum = el("summary", "pasta" + (n.preferida ? " conv" : ""));
    sum.title = n.nome;
    sum.append(el("span", "nome", n.nome));
    if (n.preferida) sum.appendChild(el("span", "selo conv", "pasta de perfis"));
    if (n.nao_lida) sum.appendChild(el("span", "selo", "não lida"));
    sum.appendChild(el("span", "tam", `${n.n_arquivos} arq · ${tamanho(n.tamanho)}`));
    const ul = el("ul");
    for (const f of n.filhos) ul.appendChild(noArvore(f));
    det.append(sum, ul);
    li.appendChild(det);
  } else {
    const linha = el("label", "arquivo");
    linha.title = `${n.nome}\n${tamanho(n.tamanho)}`;
    const cb = el("input");
    cb.type = "checkbox";
    cb.checked = false;   // a escolha é sempre do usuário: cada tipo de arquivo serve a uma finalidade
    cb.onchange = atualizarSelecao;
    const selo = el("span", "selo", "");
    selo.hidden = true;
    linha.append(cb, el("span", "nome", n.nome));
    linha.append(selo, el("span", "tam", tamanho(n.tamanho)));
    li.appendChild(linha);
    const item = { no: n, cb, linha, selo };
    arquivosGaveta.set(n.caminho, item);
    if (n.baixado) marcarArquivo(item, "baixado");
    else if (n.parcial) marcarArquivo(item, "parcial");
  }
  return li;
}

// ---------------------------------------------------------------- download
let arquivosGaveta = new Map();   // caminho remoto -> {no, cb, linha, selo} do poço aberto

const SELOS = {
  baixado:   ["selo ok", "baixado"],
  parcial:   ["selo", "parcial — retoma"],
  fila:      ["selo", "na fila"],
  baixando:  ["selo trab", "baixando"],
  erro:      ["selo err", "erro"],
  cancelado: ["selo", "cancelado"],
};

function marcarArquivo(item, estado) {
  const [classe, texto] = SELOS[estado];
  item.selo.className = classe;
  item.selo.textContent = texto;
  item.selo.hidden = false;
  if (estado === "baixado") {
    item.no.baixado = true;
    item.cb.checked = false;
    item.cb.disabled = true;
    item.linha.title = `${item.no.nome}\n${tamanho(item.no.tamanho)}\nJá está na pasta bruto do projeto`;
    if (item.no.rel && !item.abrir) {
      item.abrir = botaoAbrir(item.no.rel, item.no.tipo);
      item.selo.after(item.abrir);
    }
  } else if (estado === "fila" || estado === "baixando") {
    item.cb.checked = false;
    item.cb.disabled = true;
  } else {
    item.cb.disabled = false;
  }
  atualizarSelecao();
}

function selecionados() {
  return [...arquivosGaveta.values()].filter((a) => a.cb.checked && !a.cb.disabled);
}

function atualizarSelecao() {
  const sel = selecionados();
  const bytes = sel.reduce((t, a) => t + (a.no.tamanho || 0), 0);
  $("btn-baixar").disabled = sel.length === 0;
  $("g-selecao").textContent = sel.length
    ? `${sel.length} arquivo(s) · ${tamanho(bytes)}`
    : "Marque os arquivos que quer baixar.";
}

async function baixarSelecionados() {
  const sel = selecionados();
  if (!sel.length || !pocoAberto) return;
  const pedido = sel.map((a) => ({ caminho: a.no.caminho, nome: a.no.nome,
                                   tamanho: a.no.tamanho, pasta_relativa: a.no.pasta_relativa }));
  const r = await chamar($("btn-baixar"), "baixar", pocoAberto, pedido, baciaDaLista);
  if (!r.ok) return;
  for (const a of sel) marcarArquivo(a, "fila");
  status(`${r.enfileirados} arquivo(s) na fila de download.`, "trab");
}


let ultimoBaixado = null;      // 1.5: o último arquivo que terminou de baixar (a mensagem final leva até ele)

// Chamado pelo motor (siapp.py → evaluate_js) a cada evento da fila.
window.eventoDownload = function (ev) {
  const item = arquivosGaveta.get(ev.caminho);   // só existe se o poço estiver aberto
  const painel = $("dl");
  sismicaBaixando(ev);
  if (ev.tipo === "inicio") {
    painel.hidden = false;
    $("dl-nome").textContent = `${ev.indice}/${ev.total} · ${ev.nome}`;
    $("dl-nome").title = `${ev.poco} / ${ev.nome}`;
    $("dl-num").textContent = tamanho(ev.tamanho);
    $("dl-barra").style.width = "0%";
    if (item) marcarArquivo(item, "baixando");
  } else if (ev.tipo === "progresso") {
    const pct = ev.total ? Math.min(100, (100 * ev.feito) / ev.total) : 0;
    $("dl-barra").style.width = pct.toFixed(1) + "%";
    $("dl-num").textContent = `${tamanho(ev.feito)} de ${tamanho(ev.total)} · ${tamanho(ev.velocidade)}/s`;
  } else if (ev.tipo === "fim") {
    $("dl-barra").style.width = "100%";
    if (item) { item.no.rel = ev.arquivo_local; item.no.tipo = ev.tipo_arquivo; marcarArquivo(item, "baixado"); }
    if (ev.arquivo_local) { ultimoBaixado = ev.arquivo_local; lembrarArquivoNovo(ev.arquivo_local, ev.nome); }
  } else if (ev.tipo === "erro") {
    if (item) { marcarArquivo(item, "erro"); item.selo.title = ev.erro; }
    status(ev.erro, "erro");
  } else if (ev.tipo === "cancelado") {
    if (item) marcarArquivo(item, "cancelado");
  } else if (ev.tipo === "ocioso") {
    painel.hidden = true;
    const partes = [];
    if (ev.baixados) partes.push(`${ev.baixados} baixado(s), ${tamanho(ev.bytes)}`);
    if (ev.ja_existiam) partes.push(`${ev.ja_existiam} já existia(m)`);
    if (ev.cancelados) partes.push(`${ev.cancelados} cancelado(s)`);
    if (ev.erros) partes.push(`${ev.erros} com erro`);
    const alvo = ultimoBaixado || "bruto";
    ultimoBaixado = null;
    status(`Downloads encerrados: ${partes.join(" · ") || "nada a fazer"}. ` +
           "Clique aqui para ver na pasta.", ev.erros ? "erro" : "ok", alvo);
  }
};

async function cancelarDownloads() {
  await chamar($("dl-cancelar"), "cancelar_downloads");
  status("Cancelando… o que já foi baixado fica salvo para continuar depois.", "trab");
}
