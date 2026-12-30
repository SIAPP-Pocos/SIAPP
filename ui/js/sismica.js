// SIAPP — linha sísmica em SEG-Y: a seção numa janela, a linha no Mapa e os poços perto dela (motor/sismica.py).
"use strict";

const ls = { info: null, figura: null, mapa: null, pocos: [], camada: null, vez: 0, imagem: null, arrasto: null, sistema: {},
  aba: 0, ateKm: "1", formacao: "", comSis: false, semTopos: false, opcoes: { cores: "cinza", ganho: "nenhum", corte: "99" } };
const LS_M = { e: 62, d: 12, t: 66, b: 8 };                    // margens do desenho: esquerda, direita, topo, base
const LS_PALETAS = {
  cinza: (v) => { const g = Math.round(127.5 - v * 1.004); return [g, g, g]; },
  cores: (v) => { const f = 1 - Math.abs(v) / 127, a = Math.round(255 * f); return v > 0 ? [255, a, a] : [a, a, 255]; },
};

async function abrirSismica(rel = null, botao = null) {
  const r = await chamar(botao, "sismica_abrir", rel);
  if (!r.ok || r.cancelado) return;
  tirarSismicaDoMapa();
  esquecerAmarracao();
  Object.assign(ls, { info: r.linha, figura: null, mapa: null, pocos: [], imagem: null, aba: 0, comSis: false });
  if (r.linha.guardado) ls.sistema = r.linha.guardado;
  $("ls-ver").hidden = false;
  $("ls-nome").textContent = r.linha.nome;
  janelaSismica();
}

// ------------------------------------------------------------------ a janela
function campoLs(rotulo, id, valor, classe = "curto") {
  const l = el("label", "", rotulo + " "), i = document.createElement("input");
  i.type = "text"; i.inputMode = "decimal"; i.id = id; i.value = valor; i.className = classe;
  l.appendChild(i);
  return l;
}

function escolhaLs(rotulo, id, opcoes, valor) {
  const l = el("label", "", rotulo + " "), s = document.createElement("select");
  s.id = id;
  for (const [v, t] of opcoes) s.appendChild(new Option(t, v));
  s.value = valor;
  l.appendChild(s);
  return l;
}

function janelaSismica() {
  const i = ls.info, corpo = el("div", "ls");
  corpo.appendChild(el("p", "ls-resumo", `${numero(i.tracos, 0)} traços · ${numero(i.amostras, 0)} amostras a cada ${numero(i.intervalo_ms, 3)} ${i.unidade} · ` +
    `${numero(i.inicio_ms, 0)} a ${numero(i.fim_ms, 0)} ${i.unidade} · ${i.formato}`));
  if (i.avisos.length) {
    const ul = el("ul", "si-avisos");
    for (const a of i.avisos) ul.appendChild(el("li", "", a));
    corpo.appendChild(ul);
  }
  const partes = AM_ABAS.map(() => el("div", "ls-parte"));
  if (amPorTempo()) corpo.appendChild(abasAmarracao(partes));
  const barra = el("div", "linha ls-barra"), op = ls.opcoes;
  barra.append(
    escolhaLs("Cores", "ls-cores", [["cinza", "cinza"], ["cores", "azul e vermelho"]], op.cores),
    escolhaLs("Ganho", "ls-ganho", [["nenhum", "como está no arquivo"], ["traco", "igualar os traços"], ["agc", "igualar ao longo do tempo"]], op.ganho),
    escolhaLs("Contraste", "ls-corte", [["99.9", "fraco"], ["99", "médio"], ["95", "forte"], ["90", "muito forte"]], op.corte),
    campoLs("Traços de", "ls-traco0", "1"), campoLs("até", "ls-traco1", String(i.tracos)),
    campoLs(i.unidade === "m" ? "Profundidade de" : "Tempo de", "ls-t0", numero(i.inicio_ms, 0)), campoLs("até", "ls-t1", numero(i.fim_ms, 0)));
  const ver = botaoDialogo("Ver o trecho", "btn secundario pequeno", () => desenharSismica());
  const tudo = botaoDialogo("Ver tudo", "btn secundario pequeno", verTudoSismica);
  barra.append(ver, tudo);
  const tela = document.createElement("canvas");
  tela.id = "ls-tela";
  tela.width = 1140; tela.height = 560;
  const am0 = el("div", "ls-am");
  am0.id = "ls-am"; am0.hidden = true;
  partes[0].append(barra, am0, tela);
  const leitura = el("p", "ajuda ls-leitura", "Arraste um retângulo no desenho para aproximar." + (amPorTempo() ? " Pare o mouse perto de um poço para ler a profundidade." : ""));
  leitura.id = "ls-leitura";
  partes[0].append(leitura, blocoMapaSismica(), comoLer("Cada coluna é um traço. " + (i.unidade === "m" ? "A profundidade cresce para baixo, " +
    "calculada por quem processou a partir de um modelo de velocidades. " : "O tempo cresce para baixo: é o de ida e volta da onda, não a profundidade. ") + "Uma faixa contínua é um contraste de rocha que se repete de um traço ao outro; faixa interrompida e deslocada pode ser falha. " +
    "Em cinza, o positivo é escuro; em cores, é vermelho. O ganho e o contraste mudam só a figura: com ganho, não compare a força dos reflexos."));
  const cab = el("details", "fi-como"), pre = el("pre", "ls-texto", i.texto);
  cab.append(el("summary", "", "Cabeçalho do arquivo"), pre);
  partes[0].appendChild(cab);
  corpo.append(...partes);
  const guardar = () => { ls.opcoes = { cores: $("ls-cores").value, ganho: $("ls-ganho").value, corte: $("ls-corte").value }; am.sis = null; ls.comSis = false; };
  for (const s of barra.querySelectorAll("#ls-ganho, #ls-corte")) s.onchange = () => { guardar(); mostrarControlesAm(); desenharSismica(); };
  barra.querySelector("#ls-cores").onchange = () => { ls.opcoes.cores = $("ls-cores").value; pintarSismica(); };
  for (const c of barra.querySelectorAll("input")) c.onkeydown = (e) => { if (e.key === "Enter") desenharSismica(); };
  ligarTelaSismica(tela);
  aoFecharDialogo = null;
  abrirDialogo(`Linha sísmica: ${i.nome}`, corpo, [botaoDialogo("Salvar a figura", "btn secundario", salvarSismica),
    botaoDialogo("Fechar", "btn", fecharDialogo)], "ls-dlg");
  if (ls.figura) { preencherTrecho(ls.figura); pintarSismica(); } else desenharSismica();
  aoFecharDialogo = esconderCartaoAm;
  if (!amPorTempo()) return;
  irAbaLs(ls.aba);
  if (!ls.mapa && i.guardado) porSismicaNoMapa(null);                 // o sistema que a pessoa já informou para esta linha
}

const numeroLs = (id) => $(id).value.trim().replace(/\.(?=\d{3}(\D|$))/g, "");

function preencherTrecho(f) {
  $("ls-traco0").value = f.traco0; $("ls-traco1").value = f.traco1;
  $("ls-t0").value = numero(f.t0, 0); $("ls-t1").value = numero(f.t1, 0);
}

function verTudoSismica() {
  preencherTrecho({ traco0: 1, traco1: ls.info.tracos, t0: ls.info.inicio_ms, t1: ls.info.fim_ms });
  desenharSismica();
}

async function desenharSismica() {
  const tela = $("ls-tela"), vez = ++ls.vez;
  const r = await chamar(null, "sismica_figura", { traco0: numeroLs("ls-traco0"), traco1: numeroLs("ls-traco1"), t0: numeroLs("ls-t0"),
    t1: numeroLs("ls-t1"), ganho: $("ls-ganho").value, corte: $("ls-corte").value, largura: tela.width - LS_M.e - LS_M.d,
    altura: tela.height - LS_M.t - LS_M.b });
  if (vez !== ls.vez || !$("ls-tela")) return;
  if (!r.ok) { $("ls-leitura").textContent = r.erro; return; }
  ls.figura = r.figura;
  preencherTrecho(r.figura);
  $("ls-leitura").textContent = "Arraste um retângulo no desenho para aproximar." +
    (r.figura.passo > 1 ? ` Mostrando 1 traço a cada ${r.figura.passo}.` : "") +
    (r.figura.escala ? "" : " Só há zeros neste trecho.");
  pintarSismica();
}

// ------------------------------------------------------------------ o desenho
function passoRedondo(faixa, n) {
  const p = 10 ** Math.floor(Math.log10(faixa / n));
  return [1, 2, 5, 10].map((k) => k * p).find((k) => faixa / k <= n);
}

const xDoTraco = (n, w) => LS_M.e + (n - ls.figura.traco0 + 0.5) / (ls.figura.traco1 - ls.figura.traco0 + 1) * w;

// a seção em cores, guardada: mexer no ajuste redesenha só o que vai por cima
function imagemSismica(f, paleta) {
  if (f.img && f.img.paleta === paleta) return f.img.tela;
  const cor = LS_PALETAS[paleta], bytes = Uint8Array.from(atob(f.pontos), (c) => c.charCodeAt(0));
  const tabela = Array.from({ length: 256 }, (_, k) => cor(k > 127 ? k - 256 : k));
  const img = document.createElement("canvas");
  img.width = f.colunas; img.height = f.linhas;
  const gi = img.getContext("2d"), d = gi.createImageData(f.colunas, f.linhas);
  bytes.forEach((b, k) => { d.data.set(tabela[b], k * 4); d.data[k * 4 + 3] = 255; });
  gi.putImageData(d, 0, 0);
  f.img = { paleta, tela: img };
  return img;
}

function pintarSismica() {
  const f = ls.figura, tela = $("ls-tela");
  if (!f || !tela) return;
  const img = imagemSismica(f, ls.opcoes.cores), g = tela.getContext("2d"), w = tela.width - LS_M.e - LS_M.d, h = tela.height - LS_M.t - LS_M.b;
  g.fillStyle = "#fff"; g.fillRect(0, 0, tela.width, tela.height);
  g.imageSmoothingEnabled = f.colunas > w || f.linhas > h;
  g.drawImage(img, LS_M.e, LS_M.t, w, h);
  g.strokeStyle = g.fillStyle = "#1c2227"; g.lineWidth = 1; g.font = "11px Segoe UI, Arial, sans-serif";
  g.strokeRect(LS_M.e - 0.5, LS_M.t - 0.5, w + 1, h + 1);
  g.textAlign = "right"; g.textBaseline = "middle";
  const faixaT = f.t1 - f.t0 || 1, pt = passoRedondo(faixaT, 10);
  for (let t = Math.ceil(f.t0 / pt) * pt; t <= f.t1 + 1e-6; t += pt) {
    const y = LS_M.t + (t - f.t0) / faixaT * h;
    g.beginPath(); g.moveTo(LS_M.e - 5, y); g.lineTo(LS_M.e, y); g.stroke();
    g.fillText(numero(t, 1), LS_M.e - 8, y);
  }
  g.textAlign = "center"; g.textBaseline = "alphabetic";
  const n = f.traco1 - f.traco0 + 1, pn = Math.max(1, passoRedondo(n, 10));
  for (let t = Math.ceil(f.traco0 / pn) * pn; t <= f.traco1; t += pn) {
    const x = xDoTraco(t, w);
    g.beginPath(); g.moveTo(x, LS_M.t - 5); g.lineTo(x, LS_M.t); g.stroke();
    g.fillText(numero(t, 0), x, LS_M.t - 8);
  }
  g.textAlign = "left";
  g.fillText(ls.info.unidade, 6, LS_M.t - 8);
  g.fillText("traço", 6, LS_M.t - 22);
  // os poços perto: uma linha no traço mais próximo, com o nome quando cabe
  let livre = -Infinity;
  g.font = "600 11px Segoe UI, Arial, sans-serif";
  if (am.dados) {
    pintarPocosAm(g, (n) => xDoTraco(n, w), (t) => LS_M.t + (t - f.t0) / faixaT * h, { esq: LS_M.e, dir: LS_M.e + w, topo: LS_M.t, base: LS_M.t + h }, f);
  } else for (const p of ls.pocos) {
    if (p.traco < f.traco0 || p.traco > f.traco1) continue;
    const x = xDoTraco(p.traco, w), larg = g.measureText(p.poco).width;
    g.strokeStyle = "#c26a1b"; g.lineWidth = 1.5; g.setLineDash([6, 4]);
    g.beginPath(); g.moveTo(x, LS_M.t - 22); g.lineTo(x, LS_M.t + h); g.stroke();
    g.setLineDash([]);
    const x0 = Math.min(Math.max(x - larg / 2, 2), tela.width - larg - 2);
    if (x0 > livre) { g.fillStyle = "#8a4208"; g.fillText(p.poco, x0, LS_M.t - 28); livre = x0 + larg + 8; }
  }
  if (ls.mapa) { g.fillStyle = "#1c2227"; g.font = "11px Segoe UI, Arial, sans-serif"; g.textAlign = "left"; g.textBaseline = "alphabetic"; g.fillText(`${ls.info.nome} · ${numero(ls.mapa.km, 1)} km`, 6, 14); }
  ls.imagem = g.getImageData(0, 0, tela.width, tela.height);
}

function ligarTelaSismica(tela) {
  const ponto = (e) => {
    const r = tela.getBoundingClientRect();
    return [(e.clientX - r.left) * tela.width / r.width, (e.clientY - r.top) * tela.height / r.height];
  };
  const valor = ([x, y]) => {
    const f = ls.figura, w = tela.width - LS_M.e - LS_M.d, h = tela.height - LS_M.t - LS_M.b;
    const a = Math.min(Math.max((x - LS_M.e) / w, 0), 1), b = Math.min(Math.max((y - LS_M.t) / h, 0), 1);
    return [Math.min(f.traco1, f.traco0 + Math.floor(a * (f.traco1 - f.traco0 + 1))), f.t0 + b * (f.t1 - f.t0)];
  };
  tela.onpointerdown = (e) => { if (ls.figura) { ls.arrasto = ponto(e); tela.setPointerCapture(e.pointerId); } };
  tela.onpointermove = (e) => {
    if (!ls.figura) return;
    const p = ponto(e);
    if (ls.arrasto) {
      const g = tela.getContext("2d"), [x, y] = ls.arrasto;
      g.putImageData(ls.imagem, 0, 0);
      g.strokeStyle = "#c26a1b"; g.lineWidth = 1.5; g.strokeRect(x, y, p[0] - x, p[1] - y);
      return;
    }
    const [n, t] = valor(p);
    $("ls-leitura").textContent = `Traço ${numero(n, 0)} · ${numero(t, 0)} ${ls.info.unidade}`;
    lerPocoAm(e, n, t, tela.getBoundingClientRect().width / (ls.figura.traco1 - ls.figura.traco0 + 1));
  };
  tela.onpointerleave = esconderCartaoAm;
  tela.onpointerup = (e) => {
    const de = ls.arrasto, ate = ponto(e);
    ls.arrasto = null;
    if (!de || !ls.figura) return;
    tela.getContext("2d").putImageData(ls.imagem, 0, 0);
    if (Math.abs(ate[0] - de[0]) < 8 || Math.abs(ate[1] - de[1]) < 8) return;
    const [a, ta] = valor(de), [b, tb] = valor(ate);
    preencherTrecho({ traco0: Math.min(a, b), traco1: Math.max(a, b), t0: Math.min(ta, tb), t1: Math.max(ta, tb) });
    desenharSismica();
  };
}

async function salvarSismica() {
  if (!ls.figura) return;
  const ajuste = ls.aba === 2 && Boolean($("am-tela"));                // salva o que está na tela
  const r = await chamar(null, "mapa_salvar_png", (ajuste ? $("am-tela") : $("ls-tela")).toDataURL("image/png"), `${ajuste ? `sismograma ${am.sis.poco} na linha` : "sismica"} ${ls.info.nome}`);
  if (r.ok) status(`Figura salva na pasta do projeto: ${r.arquivo}.`, "ok");
}

// ------------------------------------------------------------------ no mapa, com os poços
function blocoMapaSismica() {
  const todas = ls.info.coordenadas, d = el("div", "ls-mapa");
  d.appendChild(el("h3", "", "No mapa, com os poços"));
  if (!Object.keys(todas).length) {
    d.appendChild(el("p", "ajuda", "Este arquivo não traz coordenadas que sirvam: não dá para pôr a linha no mapa."));
    return d;
  }
  const g = ls.info.sistema, s = ls.sistema, linha = el("div", "linha");
  const inicial = [s.sistema, g.sistema, "utm", "poli", "graus"].find((k) => k && todas[k]);
  const texto = el("p", "ajuda"), fuso = el("span", "ls-fusos");
  const mudar = (k) => {
    const c = todas[k];
    texto.textContent = `${k === "graus" ? "Longitude" : "Leste"} ${numero(c.x[0], 4)} a ${numero(c.x[1], 4)}, ` +
      `${k === "graus" ? "latitude" : "norte"} ${numero(c.y[0], 4)} a ${numero(c.y[1], 4)} (${c.origem}` +
      `${c.divididas_por === 10 || c.divididas_por === 100 ? `; o arquivo traz ${c.divididas_por} vezes mais` : ""}). ` +
      (g.fuso || g.datum || g.sistema ? "O que o cabeçalho diz já veio preenchido; confira." : "O arquivo não diz o sistema: informe.");
    fuso.hidden = k !== "utm";
  };
  const sis = escolhaLs("Sistema", "ls-sistema", [["utm", "UTM"], ["poli", "Policônica do Brasil"], ["graus", "graus"]].filter(([k]) => todas[k]), inicial);
  sis.querySelector("select").onchange = (e) => mudar(e.target.value);
  fuso.append(escolhaLs("Fuso", "ls-fuso", [["", "escolha"], ...[18, 19, 20, 21, 22, 23, 24, 25].map((z) => [String(z), String(z)])],
    String(s.fuso || g.fuso || "")), escolhaLs("Hemisfério", "ls-hem", [["S", "sul"], ["N", "norte"]], (s.fuso ? s.sul : g.sul) ? "S" : "N"));
  d.appendChild(texto);
  linha.append(sis, fuso, escolhaLs("Datum", "ls-datum", [["", "escolha"], ["sirgas", "SIRGAS 2000 ou WGS 84"], ["sad69", "SAD 69"]],
    s.datum || g.datum || ""));
  mudar(inicial);
  linha.append(campoLs("Poços até (km)", "ls-km", ls.ateKm));
  linha.append(botaoDialogo("Pôr no mapa e achar os poços", "btn secundario pequeno", (e) => porSismicaNoMapa(e.currentTarget)));
  const lista = el("p", "ajuda ls-pocos");
  lista.id = "ls-pocos";
  d.append(linha, lista);
  if (ls.mapa) setTimeout(textoPocosSismica, 0);
  return d;
}

function textoPocosSismica() {
  const cx = limpar($("ls-pocos"));
  cx.append(`Linha de ${numero(ls.mapa.km, 1)} km. ` + (ls.pocos.length ? `${ls.pocos.length} poço(s) perto, no traço mais próximo: ` : "Nenhum poço do cadastro perto dela."));
  if (ls.pocos.length) {
    cx.append(ls.pocos.slice(0, 40).map((p) => `${p.poco} (traço ${p.traco}, a ${numero(p.km * 1000, 0)} m)`).join("; ") +
      (ls.pocos.length > 40 ? `; e mais ${ls.pocos.length - 40}.` : "."));
  }
  cx.append(" ", botaoDialogo("Ver no mapa", "btn secundario pequeno", verSismicaNoMapa));
}

async function porSismicaNoMapa(botao) {
  const fuso = $("ls-fuso").value, sul = $("ls-hem").value === "S", datum = $("ls-datum").value, sistema = $("ls-sistema").value;
  const ateKm = $("ls-km").value.trim();
  const r = await chamar(botao, "sismica_no_mapa", { datum, sistema, fuso, sul, ate_km: ateKm });
  if (!$("ls-pocos")) return;
  if (!r.ok) { $("ls-pocos").textContent = r.erro; return; }
  ls.sistema = { datum, sistema, fuso: Number(fuso) || null, sul };
  ls.mapa = r.mapa;
  ls.pocos = r.pocos;
  ls.ateKm = ateKm;
  textoPocosSismica();
  pintarSismica();
  if (mapa) mostrarSismicaNoMapa();
  if (await carregarAmarracao() && $("ls-parte-0")) irAbaLs(ls.aba);
}

function tirarSismicaDoMapa() {
  if (ls.camada && mapa) mapa.removeLayer(ls.camada);
  ls.camada = null;
}

function esquecerSismica() {
  tirarSismicaDoMapa();
  esquecerAmarracao();
  Object.assign(ls, { info: null, figura: null, mapa: null, pocos: [], imagem: null });
  $("ls-ver").hidden = true;
}

function mostrarSismicaNoMapa() {
  tirarSismicaDoMapa();
  const linha = L.polyline(ls.mapa.pontos, { color: "#6a1b9a", weight: 4 });
  linha.bindTooltip(escaparHtml(`Linha sísmica ${ls.info.nome}. Clique para ver.`), { sticky: true });
  linha.on("click", (e) => { L.DomEvent.stop(e); janelaSismica(); });
  ls.camada = L.layerGroup([linha]).addTo(mapa);
  $("mapa-vazio").hidden = true;
}

function verSismicaNoMapa() {
  fecharDialogo();
  $("aba-mapa").click();
  setTimeout(() => {
    if (!mapa || !ls.mapa) return;
    mapa.invalidateSize();
    mostrarSismicaNoMapa();
    mapa.fitBounds(L.latLngBounds(ls.mapa.pontos).pad(0.2));
  }, 80);
}

function ligarSismica() {
  ligar("ls-abrir", "onclick", () => abrirSismica(null, $("ls-abrir")));
  ligar("ls-ver-de-novo", "onclick", janelaSismica);
}
