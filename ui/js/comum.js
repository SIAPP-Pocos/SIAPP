// SIAPP — funções comuns da interface. Carregado antes dos outros scripts.
// Toda ação passa por window.pywebview.api (motor Python), via chamar().
"use strict";

const $ = (id) => document.getElementById(id);
let api = null;
let projetoAberto = false;
let baciaAnterior = "";     // última bacia usada neste projeto (siapp.json)
let baciaConectada = "";    // bacia conectada agora (Acervo › Catálogo)

// ------------------------------------------------------------------ status
// 1.5: uma mensagem que fala de um arquivo ou pasta do projeto ("Salvo na pasta do projeto: exportacoes/x.csv") leva
// até ele: clicar na linha de baixo, no aviso ou no histórico abre o Explorador com o arquivo selecionado.
const RE_ALVO = /\b((?:exportacoes|execucoes|sig|contribuicoes|catalogo|bruto|texto)(?:[\\/][^\s,;:()"“”]+)+)/;
let alvoStatus = null;

function alvoDoTexto(texto) {
  const m = RE_ALVO.exec(String(texto || ""));
  return m ? m[1].replace(/[\\]/g, "/").replace(/\.+$/, "") : null;
}

function status(texto, tipo = "", alvo = null) {
  if (tipo !== "trab" && tipo !== "erro") alvo = alvo || alvoDoTexto(texto);
  else alvo = alvo || null;
  alvoStatus = alvo;
  const s = $("status");
  s.textContent = texto;
  s.classList.toggle("com-pasta", Boolean(alvo));
  s.title = alvo ? `${texto}\n(clique para mostrar na pasta: ${alvo})` : `${texto}\n(clique para ver as mensagens desta sessão)`;
  document.querySelector(".rodape").className = "rodape " + tipo;
  if (typeof anotarStatus === "function") anotarStatus(texto, tipo, alvo);
  if (typeof mostrarAviso === "function") mostrarAviso(texto, tipo, alvo);
  if (alvo && typeof lembrarArquivoNovo === "function") lembrarArquivoNovo(alvo, texto);
  if (typeof titoConferir === "function") titoConferir();        // um trabalho pode ter começado ou terminado
}

async function mostrarNaPasta(rel) {
  const r = await chamar(null, "mostrar_na_pasta", rel);
  if (r.ok && typeof marcarPastasVistas === "function") marcarPastasVistas();
  return r;
}

function liberar(idEtapa) { $(idEtapa).classList.remove("bloqueada"); }

// Enquanto o motor trabalha num pedido da pessoa, o cursor vira o de "carregando" na tela
// toda (1.6.1): quem clicou não precisa procurar a mensagem lá embaixo para saber que
// a ação está andando. Só aparece se passar de 150 ms, para não piscar nos pedidos rápidos.
let pedidosEmAndamento = 0;
let cursorEsperando = null;
function marcarOcupado(ligar) {
  pedidosEmAndamento = Math.max(0, pedidosEmAndamento + (ligar ? 1 : -1));
  if (pedidosEmAndamento && !cursorEsperando) {
    cursorEsperando = setTimeout(() => { if (pedidosEmAndamento) document.body.classList.add("aguardando"); }, 150);
  } else if (!pedidosEmAndamento) {
    clearTimeout(cursorEsperando);
    cursorEsperando = null;
    document.body.classList.remove("aguardando");
  }
}

// Chamadas que mudam uma base pública: depois delas, o menu "Atualizar bases" relê as datas (1.8)
const MUDAM_BASES = new Set(["atualizar_cadastro_anp", "importar_cadastro_arquivo", "producao_baixar", "camadas_baixar",
                             "camadas_importar"]);

async function chamar(botao, fn, ...args) {
  if (botao) { botao.disabled = true; botao.classList.add("ocupado"); }
  marcarOcupado(true);
  try {
    const r = await api[fn](...args);
    if (!r.ok) status(r.erro, "erro");
    else if (MUDAM_BASES.has(fn) && typeof atualizarMenuBases === "function") atualizarMenuBases();
    return r;
  } catch (e) {
    status("Falha na comunicação com o motor: " + e, "erro");
    return { ok: false };
  } finally {
    marcarOcupado(false);
    if (botao) { botao.disabled = false; botao.classList.remove("ocupado"); }
    if (typeof titoConferir === "function") titoConferir();      // a situação da aba pode ter mudado
  }
}

function tamanho(bytes) {
  if (!bytes) return "0 B";
  const un = ["B", "KB", "MB", "GB", "TB"];
  let i = 0, v = bytes;
  while (v >= 1024 && i < un.length - 1) { v /= 1024; i++; }
  return (i === 0 ? v : v.toFixed(v < 10 ? 1 : 0)) + " " + un[i];
}

// Cria um elemento com classe e texto. Texto sempre por textContent (nunca
// innerHTML): nomes de arquivo e texto de OCR podem conter qualquer caractere.
function el(tag, classe, texto) {
  const e = document.createElement(tag);
  if (classe) e.className = classe;
  if (texto !== undefined && texto !== null) e.textContent = texto;
  return e;
}

function numero(v, casas = 1) {
  if (v === null || v === undefined || v === "" || Number.isNaN(Number(v))) return "—";
  return Number(v).toLocaleString("pt-BR", { maximumFractionDigits: casas });
}

function limpar(no) { while (no.firstChild) no.removeChild(no.firstChild); return no; }

// "2026-10-16T10:05:00" → "16/10/2026 10:05"; "2026-10-16" → "16/10/2026".
function dataCurta(iso) {
  if (!iso) return "—";
  const [d, h] = String(iso).split("T");
  return d.split("-").reverse().join("/") + (h ? " " + h.slice(0, 5) : "");
}

// --------------------------------------------- abrir um arquivo baixado
// PDF, TIF e imagens abrem no SIAPP (aba Documentos, mesmo sem processar);
// perfis, na aba Perfis; o resto (planilha, texto, ZIP…) no programa do computador.
const EXT_VISOR = [".pdf", ".tif", ".tiff", ".png", ".jpg", ".jpeg"];
const EXT_PERFIL = [".dlis", ".lis", ".las"];

function extensao(nome) {
  const m = /\.[^./\\]+$/.exec(nome || "");
  return m ? m[0].toLowerCase() : "";
}

// `tipo` vem do motor, que olha o conteúdo ("documento", "perfil", "outro"): o
// REATE tem DLIS com extensão .tif. Sem ele, decide pela extensão.
function tipoPorExtensao(rel) {
  const ext = extensao(rel);
  return EXT_VISOR.includes(ext) ? "documento" : EXT_PERFIL.includes(ext) ? "perfil" : "outro";
}

async function abrirBaixado(rel, botao, tipo) {
  const nome = rel.split("/").pop();
  tipo = tipo || tipoPorExtensao(rel);
  if (tipo === "documento") {
    irPara("docs", "abrirPagina", rel, 1, "");
  } else if (tipo === "perfil") {
    irPara("perfis", "abrirPerfil", { rel, nome });
  } else {
    const r = await chamar(botao || null, "abrir_arquivo", rel);
    if (r.ok) status(`${nome} aberto no programa do computador.`, "ok");
  }
}

function botaoAbrir(rel, tipo) {
  tipo = tipo || tipoPorExtensao(rel);
  const [rotulo, dica] = tipo === "documento" ? ["Ver", "Ver no SIAPP (aba Documentos)"]
    : tipo === "perfil" ? ["Ver perfil", "Abrir na aba Perfis"]
    : ["Abrir", "Abrir no programa do computador"];
  const b = el("button", "btn-abrir", rotulo);
  b.type = "button";
  b.title = dica;
  b.onclick = (ev) => { ev.preventDefault(); ev.stopPropagation(); abrirBaixado(rel, b, tipo); };
  return b;
}

// "Fonte" e "qualidade" dos topos do AGP (Bloco 5 do teste da 0.29): os termos são da ANP, não do SIAPP.
const QUALIDADES_AGP = [["bom", "o intérprete confia no topo"], ["regular", "aceitável, com alguma dúvida"],
  ["questionável", "a ANP pede para conferir antes de usar"], ["inferido", "não observado: deduzido (ex.: de poço vizinho)"],
  ["dado não revisto", "a ANP ainda não revisou"]];

function notaFonteAgp(caixa) {
  limpar(caixa);
  caixa.append(el("p", "", "Os dois vêm do próprio AGP da ANP, não de um cálculo do SIAPP."));
  const ul = el("ul");
  const fonte = el("li");
  fonte.append(el("strong", "", "Fonte: "), document.createTextNode(
    "de onde veio o topo, como o AGP registra (ex.: perfil, amostra de calha). \"AGP antigo\" é o leiaute antigo do " +
    "AGP — o arquivo de texto da época da Petrobras, que o SIAPP lê de outro jeito; os topos são os mesmos, só a " +
    "origem do registro muda."));
  const ql = el("li");
  ql.append(el("strong", "", "Qualidade: "), document.createTextNode("a nota que o intérprete da ANP deu ao topo — "));
  QUALIDADES_AGP.forEach(([n, d], i) => {
    if (i) ql.append(document.createTextNode("; "));
    ql.append(el("em", "", n), document.createTextNode(` (${d})`));
  });
  ql.append(document.createTextNode(". \"Questionável\" não é erro do SIAPP: é um aviso para conferir esse topo no perfil."));
  ul.append(fonte, ql);
  caixa.appendChild(ul);
  return caixa;
}


// ------------------------------------------------------------- segurança (1.6.1)
// Texto que veio de fora (nome de poço, camada do mapa, base da comunidade) nunca entra na tela
// como HTML: o Leaflet põe as dicas do mapa como HTML, então elas passam por aqui.
function escaparHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", "\"": "&quot;", "'": "&#39;" }[c]));
}

// Figuras SVG que o motor desenha (seção, mapa 2D): entram na tela só com os elementos de desenho
// (lista de permitidos) e sem nada que execute código ou navegue — sem atributos on*, sem links nem
// animações que troquem atributos (1.6.1).
const SVG_PERMITIDOS = new Set(["svg", "g", "defs", "rect", "line", "polyline", "polygon", "path", "circle",
  "ellipse", "text", "tspan", "title", "desc", "pattern", "clippath", "mask", "lineargradient", "radialgradient",
  "stop", "marker", "symbol", "use"]);

function svgLimpo(texto) {
  const doc = new DOMParser().parseFromString(String(texto || ""), "image/svg+xml");
  const raiz = doc.documentElement;
  if (!raiz || raiz.nodeName.toLowerCase() !== "svg" || doc.getElementsByTagName("parsererror").length) return null;
  for (const n of [...raiz.querySelectorAll("*")]) {
    if (!SVG_PERMITIDOS.has(n.nodeName.toLowerCase())) n.remove();
  }
  for (const n of [raiz, ...raiz.querySelectorAll("*")]) {
    for (const a of [...n.attributes]) {
      const nome = a.name.toLowerCase(), valor = a.value.replace(/\s+/g, "").toLowerCase();
      if (nome.startsWith("on") || ((nome === "href" || nome.endsWith(":href")) && !valor.startsWith("#"))
          || /^(javascript|vbscript|data):/.test(valor) || valor.includes("url(http") || valor.includes("url(//")) {
        n.removeAttribute(a.name);
      }
    }
  }
  return document.importNode(raiz, true);
}

function colocarSvg(destino, texto) {
  limpar(destino);
  const svg = svgLimpo(texto);
  if (svg) destino.appendChild(svg);
}

// Link para fora: só endereço https:// (o pywebview entrega o clique ao sistema, e outro esquema — file:,
// ms-…, um protocolo de programa — poderia abrir um programa). Endereço que não é https fica sem link (1.6.1).
function hrefSeguro(a, url) {
  const u = String(url || "");
  if (/^https:\/\/[^\s/@\\]+(\/|$)/i.test(u)) a.href = u;
  else a.removeAttribute("href");
  a.target = "_blank";
  a.rel = "noopener";
  return a;
}
