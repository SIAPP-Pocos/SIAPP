// SIAPP — falhas na Modelagem: escolher as linhas do mapa que cortam o bloco e mostrar quanto cada topo deslocou.
"use strict";

const fa = { lista: [], pocos: [], publicas: [], limite: 0, minLado: 3, escolhas: {}, chave: "", espera: null };   // escolhas: {id: {rejeito_m: "", alto: 0 ou 1}}

function falhasEscolhidas() {
  return Object.entries(fa.escolhas).map(([id, e]) => ({ id, rejeito_m: e.rejeito_m, alto: e.alto }));
}

// Os poços mudaram: as linhas perto deles também. Só busca com a seção aberta.
function pocosMudaramFalhas() {
  resumirFalhas();
  if (!$("bl-passo-falhas").open) return;
  clearTimeout(fa.espera);
  fa.espera = setTimeout(carregarFalhasBloco, 150);
}

async function carregarFalhasBloco() {
  const r = await chamar(null, "bloco_falhas", bl.pocos);
  if (!r.ok) return;
  Object.assign(fa, { lista: r.falhas, pocos: r.pocos, publicas: r.publicas, limite: r.limite, minLado: r.min_lado });
  const existe = new Set(r.falhas.map((f) => f.id));
  for (const id of Object.keys(fa.escolhas)) if (!existe.has(id)) delete fa.escolhas[id];
  desenharFalhasBloco();
}

function trocarFalha(f) {
  if (fa.escolhas[f.id]) delete fa.escolhas[f.id];
  else fa.escolhas[f.id] = { rejeito_m: "", alto: 0 };
  desenharFalhasBloco();
}

// Falhas públicas: o que já está neste computador e o botão para baixar o que falta.
function desenharFalhasPublicas() {
  const box = limpar($("fa-publicas"));
  for (const c of fa.publicas) {
    const l = el("div", "fa-publica"), t = el("span", "", c.nome);
    t.appendChild(el("small", "ajuda", c.desc));
    l.appendChild(t);
    if (c.baixada) l.appendChild(el("span", "ajuda", "baixada"));
    else {
      const b = el("button", "btn secundario pequeno", "Baixar");
      b.type = "button";
      b.dataset.baixar = c.id;
      b.setAttribute("aria-label", `Baixar ${c.nome}`);
      b.onclick = () => baixarFalhasPublicas(c.id, b);
      l.appendChild(b);
    }
    box.appendChild(l);
  }
}

async function baixarFalhasPublicas(id, botao) {
  status("Baixando as falhas do país inteiro. Só na primeira vez…");
  const r = await chamar(botao, "camadas_baixar", [id]);
  if (!r.ok) return;
  atualizarListasCamadas(r.camadas);
  if (r.erros.length) { status(`Não consegui baixar: ${r.erros[0].erro}`, "erro"); return; }
  await carregarFalhasBloco();
  status(`${r.feitos[0].nome}: ${numero(r.feitos[0].feicoes, 0)} falhas guardadas.`, "ok");
}

// Os poços do bloco e as linhas perto deles, na mesma escala. Pelo teclado, a escolha se faz na lista.
function desenharMapaFalhas() {
  const box = limpar($("fa-mapa"));
  if (!fa.lista.length || !fa.pocos.length) return;
  const L = 340, A = 260, m = 34, las = fa.pocos.map((p) => p[0]), los = fa.pocos.map((p) => p[1]);
  const la0 = Math.min(...las), la1 = Math.max(...las), lo0 = Math.min(...los), lo1 = Math.max(...los);
  const kx = Math.cos((la0 + la1) / 2 * Math.PI / 180), lx = Math.max((lo1 - lo0) * kx, 0.005), ly = Math.max(la1 - la0, 0.005);
  const e = Math.min((L - 2 * m) / lx, (A - 2 * m) / ly), mx = (lo0 + lo1) / 2, my = (la0 + la1) / 2;
  const x = (lo) => L / 2 + (lo - mx) * kx * e, y = (la) => A / 2 - (la - my) * e;
  const s = noSvg("svg", { viewBox: `0 0 ${L} ${A}`, "aria-hidden": "true" });
  for (const p of fa.pocos) s.appendChild(noSvg("circle", { cx: x(p[1]), cy: y(p[0]), r: fa.pocos.length > 80 ? 2 : 3.5, class: "fa-poco" }));
  for (const f of [...fa.lista].sort((a, b) => Boolean(fa.escolhas[a.id]) - Boolean(fa.escolhas[b.id]))) {
    const pts = f.pontos.map((p) => `${x(p[1]).toFixed(1)},${y(p[0]).toFixed(1)}`).join(" ");
    const g = noSvg("g", { class: "fa-linha" + (fa.escolhas[f.id] ? " dentro" : "") });
    g.dataset.linha = f.id;
    g.append(noSvg("polyline", { points: pts, class: "fa-alvo" }), noSvg("polyline", { points: pts, class: "fa-traco" }), noSvg("title", {}, f.nome));
    g.onclick = () => trocarFalha(f);
    s.appendChild(g);
  }
  box.append(s, el("p", "ajuda", "Pontos: poços do bloco. Vermelho cheio: falha marcada."));
}

function textoPocosFalha(f) {
  const [e, d] = f.pocos || [0, 0], falta = Math.min(e, d) < fa.minLado;
  return `Poços: ${e} a ${f.lados[0]}, ${d} a ${f.lados[1]}.` + (falta ? " Poucos para estimar: sem o rejeito, ela não corta." : "");
}

function desenharFalhasBloco() {
  desenharFalhasPublicas();
  desenharMapaFalhas();
  const box = limpar($("bl-falhas"));
  if (!fa.lista.length) box.append(el("p", "ajuda", bl.pocos.length ? "Nenhuma linha perto destes poços ainda." : "Escolha os poços primeiro."));
  if (fa.lista.length >= fa.limite) box.append(el("p", "ajuda", `Há mais linhas nesta área. Aqui estão ${fa.limite}: as suas e as mais úteis para estes poços.`));
  if (fa.lista.some((f) => f.publica)) {
    box.append(el("p", "ajuda", "As falhas públicas vêm de mapas geológicos do país: o traço é aproximado e, no reservatório, " +
      "a falha pode estar deslocada para o lado. Confira com o que você sabe da área. Quando as duas fontes trazem a mesma falha, só a do IBGE aparece."));
  }
  for (const f of fa.lista) {
    const e = fa.escolhas[f.id], d = el("div", "fa-item"), rot = el("label", "opcao"), cb = el("input");
    cb.type = "checkbox";
    cb.checked = !!e;
    cb.dataset.falha = f.id;
    cb.onchange = () => {
      trocarFalha(f);
      const novo = [...box.querySelectorAll("[data-falha]")].find((x) => x.dataset.falha === f.id);
      if (novo) novo.focus();
    };
    const t = el("span", "", f.nome);
    t.appendChild(el("small", "ajuda", ` ${f.origem}${f.restrito ? " · dado restrito" : ""}` +
      (f.escala ? ` · 1 mm no mapa de origem = ${numero(f.escala / 1000, 0)} m` : "")));
    const lados = el("small", "ajuda fa-lados", textoPocosFalha(f));
    comOrigem(lados, "bl.falha_pocos");
    t.appendChild(lados);
    rot.append(cb, t);
    d.appendChild(rot);
    if (e) {
      const l = el("div", "fa-rejeito"), r1 = el("label", "", "Rejeito vertical (m) "), v = el("input", "curto"), lado = el("select");
      Object.assign(v, { type: "text", inputMode: "decimal", placeholder: "estimar", value: e.rejeito_m });
      v.oninput = () => { e.rejeito_m = v.value.trim(); lado.disabled = !e.rejeito_m; };
      r1.appendChild(v);
      lado.setAttribute("aria-label", `Lado mais alto de ${f.nome}`);
      f.lados.forEach((x, i) => lado.appendChild(new Option(`lado ${x} mais alto`, i, false, i === e.alto)));
      lado.disabled = !e.rejeito_m;
      lado.onchange = () => { e.alto = Number(lado.value); };
      l.append(r1, lado);
      d.appendChild(l);
    }
    box.appendChild(d);
  }
  resumirFalhas();
}

function resumirFalhas() {
  const n = Object.keys(fa.escolhas).length;
  $("bl-resumo-falhas").textContent = n ? `${n} escolhida(s)` : "nenhuma";
}

// Bloco reaberto: marca as falhas com que ele foi montado.
function falhasDoBloco(parametros) {
  fa.escolhas = {};
  for (const f of parametros.falhas || []) {
    fa.escolhas[f.id] = { rejeito_m: f.rejeito_m == null ? "" : String(Math.abs(f.rejeito_m)).replace(".", ","), alto: f.rejeito_m < 0 ? 1 : 0 };
  }
  pocosMudaramFalhas();
}

const ORIGEM_REJEITO = { informado: "informado por você", estimado: "estimado", sem_sinal: "sem deslocamento", sem_dado: "faltam poços" };

function mostrarRejeitos(m) {
  const box = limpar($("bl-rejeitos")), sups = (m.superficies || []).filter((s) => s.falhas);
  $("bl-falhas-ctl").hidden = box.hidden = !(m.falhas || []).length;
  $("bl-ver-falhas").checked = true;
  if (box.hidden) return;
  box.appendChild(el("h3", "", "Falhas neste bloco"));
  box.appendChild(el("p", "ajuda", "Cada falha é tratada como vertical, e o deslocamento diminui até as pontas dela."));
  const tab = el("table", "fa-tabela"), cab = el("tr");
  for (const t of ["Falha", "Topo", "Rejeito (m)", "Erro (± m)", "Lado mais alto", "Como"]) cab.appendChild(el("th", "", t));
  tab.appendChild(cab);
  m.falhas.forEach((f, i) => {
    for (const s of sups) {
      const r = s.falhas[i], tr = el("tr"), corta = r.origem === "informado" || r.origem === "estimado";
      for (const t of [f.nome, s.nome, corta ? numero(Math.abs(r.rejeito_m), 0) : "—", r.erro_m == null ? "—" : numero(r.erro_m, 0),
        r.alto || "—", ORIGEM_REJEITO[r.origem]]) tr.appendChild(el("td", "", t));
      tab.appendChild(tr);
    }
  });
  marcarOrigens(tab, "falhas");
  box.appendChild(tab);
}

// Exportar um bloco com falha restrita: a pessoa confirma uma vez por bloco.
function pedirSalvarMapaRestrito(ev, b, nomes) {
  if (fa.mapaLiberado === bl.ultimo) return;
  ev.stopPropagation();
  ev.preventDefault();
  const corpo = el("div");
  corpo.append(el("p", "", `O mapa tem falha com dado restrito desenhada por cima: ${nomes.slice(0, 5).join(", ")}${nomes.length > 5 ? "…" : ""}.`),
    el("p", "ajuda", "Para um arquivo sem ela, desligue Falhas em “Por cima do mapa”."));
  abrirDialogo("Salvar com dado restrito?", corpo, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo("Salvar", "btn", () => { fa.mapaLiberado = bl.ultimo; fecharDialogo(); b.click(); })]);
}

function pedirAntesDeExportar(ev) {
  const b = ev.target.closest("button");
  if (!b || !bl.modelo) return;
  // uma falha restrita que só está desenhada por cima do mapa também sairia no arquivo
  const soDesenhadas = b.matches("[data-salva-mapa]") && $("bl-m2d-falhas").checked ? cam.porCima.restritas || [] : [];
  if (!bl.modelo.falha_restrita && soDesenhadas.length) { pedirSalvarMapaRestrito(ev, b, soDesenhadas); return; }
  if (!bl.modelo.falha_restrita || fa.liberado === bl.ultimo) return;
  const exporta = b.matches("[data-figura], [data-validacao], [data-comparacao], #bl-png, #bl-csv, #bl-prog-csv, [data-salva-mapa], " +
    "#bl-mapas, #bl-ecl, #bl-vol-csv, #bl-glb");
  if (!exporta) return;
  ev.stopPropagation();
  ev.preventDefault();
  const nomes = bl.modelo.falhas.filter((f) => f.restrito).map((f) => f.nome), corpo = el("div");
  corpo.append(el("p", "", `Este bloco foi montado com dado restrito: ${nomes.slice(0, 5).join(", ")}${nomes.length > 5 ? "…" : ""}.`),
    el("p", "ajuda", "A forma das superfícies depende dessas falhas. Para um arquivo sem o dado restrito, monte outro bloco sem elas."));
  abrirDialogo("Exportar com dado restrito?", corpo, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo("Exportar", "btn", () => { fa.liberado = bl.ultimo; fecharDialogo(); b.click(); })]);
}

// Leva ao Mapa já com a ferramenta de linha ligada.
function desenharFalhaNoMapa() {
  irPara("mapa", "comecarMarca", "linha");
  status("Clique ao longo da falha e em Concluir. Escolha o tipo Falha, clique em Pronto e volte à Modelagem.", "ok");
}

function ligarFalhas() {
  $("fa-desenhar").onclick = desenharFalhaNoMapa;
  $("fa-importar").onclick = () => importarMinhaCamada($("fa-importar"), "geologia");
  $("bl-passo-falhas").addEventListener("toggle", () => { if ($("bl-passo-falhas").open) carregarFalhasBloco(); });
  $("bl-ver-falhas").onchange = () => window.BlocoVisor && window.BlocoVisor.falhas($("bl-ver-falhas").checked);
  $("bl-painel").addEventListener("click", pedirAntesDeExportar, true);
  resumirFalhas();
}
