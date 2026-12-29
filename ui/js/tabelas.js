// SIAPP — o modelo único das tabelas, aplicado sozinho a toda tabela que aparece na tela.
// Quem desenha a tabela só cria as linhas. Aqui ela ganha: título em letra normal que fica no alto ao rolar e ordena com um
// clique (↕ ▲ ▼), número à direita e, quando é longa, busca e contagem. Tabela sem linha de títulos é de rótulo e valor ("pares").
//
// O que a tela pode pedir na própria <table>:
//   data-tl-ordem="nao"   a ordem das linhas faz parte da leitura (camadas, passos) ou a tela tem a sua ordenação
//   data-tl-busca="nao"   a tela já tem busca ou filtro
//   data-tl-chave="x"     a tela redesenha a tabela a cada mudança: a ordem e a busca da pessoa voltam depois
// Na linha, a classe "tl-fixa" (média, total) a deixa sempre no fim, e "tl-junto" a mantém embaixo da linha de cima. Na célula, data-valor é o que ordena, se não for o texto.

const TL_BUSCA_A_PARTIR = 15;
const tlOrdemDeChegada = new WeakMap();      // linha → posição em que a tela a desenhou
const tlEstado = new WeakMap();              // tabela → {coluna, sentido, busca, barra}
const tlGuardado = new Map();                // data-tl-chave → {coluna, sentido, busca}
let tlContador = 0, tlVigia = null;

// "1.234,5 m", "≥ 3", "45%" → número. Texto que só começa com número ("1-FBL-1-BA", "10–20") não é número.
const TL_NUMERO = /^[≤≥<>~±]?\s*([+\-−]?)\s*(\d[\d.]*(?:,\d+)?)\s*(mi|mil|KB|MB|GB)?\s*(?:%|°?[A-Za-zµμ³²⁶/°]{1,8})?$/;
const TL_FAIXA = /^([+\-−]?\d[\d.,]*)(?:\s*–\s*|\s+[/a]\s+)[+\-−]?\d[\d.,]*(?:\s*[A-Za-z%]{1,3})?$/;        // "10,5–20 m", "12 / 30", "0 a 5 km": vale o começo
const TL_ESCALA = { mil: 1e3, mi: 1e6, KB: 1e3, MB: 1e6, GB: 1e9 };

function tlNumero(texto) {
  const faixa = TL_FAIXA.exec(texto), m = TL_NUMERO.exec(faixa ? faixa[1] : texto);
  if (!m) return null;
  let n = m[2];
  if (n.includes(",") || /^\d{1,3}(\.\d{3})+$/.test(n)) n = n.replace(/\./g, "").replace(",", ".");
  const v = Number(n);
  return Number.isFinite(v) ? v * (TL_ESCALA[m[3]] || 1) * (m[1] && m[1] !== "+" ? -1 : 1) : null;
}

// O texto que vale para a célula: o do campo, se há um, ou o da primeira linha, sem o detalhe miúdo de baixo.
function tlTexto(td) {
  if (!td) return "";
  if (td.dataset.valor != null) return td.dataset.valor;
  const campo = td.querySelector("input, select");
  if (campo) return campo.type === "checkbox" ? (campo.checked ? "1" : "0") : campo.tagName === "SELECT" ? (campo.selectedOptions[0] || {}).text || "" : campo.value.trim();
  let alvo = td;
  if (td.querySelector("small, .vb-sub")) {
    alvo = td.cloneNode(true);
    for (const x of alvo.querySelectorAll("small, .vb-sub")) x.remove();
  }
  const t = alvo.textContent.trim();
  return /^[—–-]?$/.test(t) ? "" : t;
}

// Data em ordem de calendário: "28/12/2026" e "12/2026" viram "2026-12-28" e "2026-12".
function tlTextoOrdenavel(t) {
  const d = /^(?:(\d\d)\/)?(\d\d)\/(\d{4})\b(.*)$/.exec(t);
  return d ? `${d[3]}-${d[2]}-${d[1] || "00"}${d[4]}` : t;
}

const tlLinhas = (t) => [...t.tBodies].flatMap((b) => [...b.rows]).filter((r) => !r.matches(".tl-vazia, .tl-junto"));

function arrumarTabela(t) {
  if (!t.isConnected || t.closest("[data-tl='nao']")) return;
  const soltas = [...t.children].filter((x) => x.tagName === "TR");
  const primeira = t.tHead ? t.tHead.rows[0] : t.rows[0];
  if (!primeira) return;
  if (!t.tHead && ![...primeira.cells].every((c) => c.tagName === "TH")) { t.classList.add("tab-pares"); return; }
  if (!t.tHead) {
    t.prepend(document.createElement("thead"));
    t.tHead.appendChild(primeira);
  }
  // as linhas penduradas direto na tabela vão para o corpo, para o título poder ficar parado no alto
  const corpoSolto = soltas.filter((r) => r !== primeira);
  if (corpoSolto.length) (t.tBodies[0] || t.createTBody()).append(...corpoSolto);
  t.classList.remove("tab-pares");
  t.classList.add("tab-lista");
  const linhas = tlLinhas(t), titulos = [...t.tHead.rows[t.tHead.rows.length - 1].cells];
  for (const r of linhas) if (!tlOrdemDeChegada.has(r)) tlOrdemDeChegada.set(r, tlContador++);
  alinharNumeros(t, titulos, linhas);
  if (podeOrdenar(t, titulos, linhas)) ligarOrdem(t, titulos);
  const st = tlEstado.get(t);
  if (st && st.coluna != null) aplicarOrdem(t);
  ligarBusca(t, linhas);
}

// Uma coluna é de números quando pelo menos metade do que está preenchido é número ("ausente" ou "não medido" podem aparecer).
function ehColunaNumerica(textos) {
  const cheios = textos.filter(Boolean);
  return cheios.length > 0 && cheios.filter((x) => tlNumero(x) !== null).length * 2 >= cheios.length;
}

// Número à direita, com o título junto. A primeira coluna é o nome da linha e fica à esquerda. Coluna com campo de digitar fica como a tela fez.
function alinharNumeros(t, titulos, linhas) {
  titulos.forEach((th, i) => {
    if (!i || th.colSpan > 1) return;
    const cel = linhas.filter((r) => r.cells.length === titulos.length).map((r) => r.cells[i]).filter((c) => !c.querySelector("input, select, button"));
    const textos = cel.map((c) => (c.tagName === "TD" ? tlTexto(c) : "")), vazia = cel.length && !textos.some(Boolean);
    // sem nenhum valor, vale o título: "Topo (m)" ou "R$/t" é coluna de número
    if (!(vazia ? /\(.+\)$|R\$/.test(th.textContent.trim()) : ehColunaNumerica(textos))) return;
    th.classList.add("nr");
    for (const c of cel) c.classList.add("nr");
  });
}

function podeOrdenar(t, titulos, linhas) {
  if (t.dataset.tlOrdem === "nao" || t.tHead.rows.length > 1 || linhas.filter((r) => !r.classList.contains("tl-fixa")).length < 3) return false;
  if (t.tHead.querySelector("button:not([data-tl])")) return false;                             // a tela já ordena, ou usa o título
  return linhas.every((r) => r.cells.length === titulos.length);                                // linha de seção: a ordem é a leitura
}

function ligarOrdem(t, titulos) {
  if (!tlEstado.has(t)) {
    const g = tlGuardado.get(t.dataset.tlChave);
    tlEstado.set(t, { coluna: g ? g.coluna : null, sentido: g ? g.sentido : 1, busca: g ? g.busca : "" });
  }
  titulos.forEach((th, i) => {
    if (!th.textContent.trim() || th.querySelector("button, input, select, a")) return;
    const b = document.createElement("button");
    b.type = "button";
    b.className = "tl-ordem";
    b.dataset.tl = "1";
    b.append(...th.childNodes);
    b.onclick = () => clicarTitulo(t, i);
    th.appendChild(b);
    th.scope = "col";
    th.setAttribute("aria-sort", "none");
    if (th.dataset.procedencia) th.removeAttribute("tabindex");           // o foco do teclado fica no botão
  });
}

// Um clique ordena (número do maior, texto de A a Z), outro inverte e o terceiro volta à ordem em que a tela mostrou.
function clicarTitulo(t, i) {
  const st = tlEstado.get(t), primeiro = colunaNumerica(t, i) ? -1 : 1;
  if (st.coluna !== i) { st.coluna = i; st.sentido = primeiro; }
  else if (st.sentido === primeiro) st.sentido = -primeiro;
  else st.coluna = null;
  guardarTabela(t);
  aplicarOrdem(t);
  tlVigia.takeRecords();
}

function colunaNumerica(t, i) {
  return ehColunaNumerica(tlLinhas(t).map((r) => tlTexto(r.cells[i])));
}

function aplicarOrdem(t) {
  const { coluna, sentido } = tlEstado.get(t), numerica = coluna !== null && colunaNumerica(t, coluna);
  const chave = (r) => {
    const x = tlTexto(r.cells[coluna]);
    return !x ? null : numerica ? tlNumero(x) : tlTextoOrdenavel(x);                              // "ausente" numa coluna de números: no fim
  };
  const chegada = (a, b) => tlOrdemDeChegada.get(a) - tlOrdemDeChegada.get(b);
  for (const corpo of t.tBodies) {
    const junto = new Map(), linhas = [];
    for (const r of corpo.rows) {
      if (r.classList.contains("tl-junto") && linhas.length) junto.set(linhas[linhas.length - 1], r); else linhas.push(r);
      if (!tlOrdemDeChegada.has(r)) tlOrdemDeChegada.set(r, tlContador++);
    }
    linhas.sort(chegada);
    if (coluna !== null) {
      const v = new Map(linhas.map((r) => [r, chave(r)])), fixa = (r) => Number(r.classList.contains("tl-fixa"));
      linhas.sort((a, b) => {
        const x = v.get(a), y = v.get(b);
        if (fixa(a) !== fixa(b)) return fixa(a) - fixa(b);
        if (fixa(a)) return chegada(a, b);
        if (x === null || y === null) return (x === null) - (y === null) || chegada(a, b);       // sem valor, no fim nos dois sentidos
        return (numerica ? x - y : x.localeCompare(y, "pt", { numeric: true })) * sentido || chegada(a, b);
      });
    }
    const foco = corpo.contains(document.activeElement) ? document.activeElement : null;
    corpo.append(...linhas.flatMap((r) => (junto.has(r) ? [r, junto.get(r)] : [r])));
    if (foco) foco.focus({ preventScroll: true });
  }
  [...t.tHead.rows[0].cells].forEach((th, i) => {
    if (th.querySelector(".tl-ordem")) th.setAttribute("aria-sort", i !== coluna ? "none" : sentido > 0 ? "ascending" : "descending");
  });
}

function guardarTabela(t) {
  const st = tlEstado.get(t);
  if (t.dataset.tlChave) tlGuardado.set(t.dataset.tlChave, { coluna: st.coluna, sentido: st.sentido, busca: st.busca });
}

// ---------------------------------------------------------------- busca nas tabelas longas
function ligarBusca(t, linhas) {
  const st = tlEstado.get(t);
  if (!st || t.dataset.tlBusca === "nao" || (!st.barra && linhas.length < TL_BUSCA_A_PARTIR)) return;
  if (!st.barra) {
    st.barra = el("div", "tl-barra");
    const campo = el("input");
    campo.type = "search";
    campo.placeholder = "Buscar nesta tabela";
    campo.setAttribute("aria-label", "Buscar nesta tabela");
    campo.value = st.busca;
    campo.oninput = () => { st.busca = campo.value; guardarTabela(t); filtrarTabela(t); tlVigia.takeRecords(); };
    const conta = el("span", "ajuda");
    conta.setAttribute("role", "status");
    st.barra.append(conta, campo);
    // fora da caixa que rola de lado, para a busca não sair da tela
    const caixa = t.parentElement, rola = caixa.children.length === 1 && /auto|scroll/.test(getComputedStyle(caixa).overflowX);
    (rola ? caixa : t).before(st.barra);
  }
  filtrarTabela(t);
}

const tlSemAcento = (s) => s.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

function filtrarTabela(t) {
  const st = tlEstado.get(t), busca = tlSemAcento(st.busca.trim()), linhas = tlLinhas(t);
  let n = 0, total = 0;
  for (const r of linhas) {
    const fixa = r.classList.contains("tl-fixa");
    const acha = !busca || (!fixa && tlSemAcento([...r.cells].map((c) => (c.querySelector("input, select") ? tlTexto(c) : c.textContent)).join(" ")).includes(busca));
    r.classList.toggle("tl-fora", !acha);
    if (!fixa) { total++; n += Number(acha); }
  }
  st.barra.firstChild.textContent = !busca ? `${numero(total, 0)} linhas. Clique no título de uma coluna para ordenar.`
    : n ? `${numero(n, 0)} de ${numero(total, 0)} linhas` : `Nada com “${st.busca.trim()}” nesta tabela.`;
}

// ---------------------------------------------------------------- toda tabela que entra na tela
function ligarTabelas() {
  const arrumar = (lista) => {
    for (const t of lista) arrumarTabela(t);
    tlVigia.takeRecords();                                     // o que esta função mudou não conta como tabela nova
  };
  tlVigia = new MutationObserver((mudancas) => {
    const lista = new Set();
    for (const m of mudancas) {
      if (!m.addedNodes.length) continue;
      const dona = m.target.closest && m.target.closest("table");
      if (dona) lista.add(dona);
      for (const n of m.addedNodes) {
        if (n.nodeType !== 1) continue;
        if (n.tagName === "TABLE") lista.add(n);
        else if (n.firstElementChild) for (const t of n.querySelectorAll("table")) lista.add(t);
      }
    }
    if (lista.size) arrumar(lista);
  });
  tlVigia.observe(document.body, { childList: true, subtree: true });
  arrumar(document.querySelectorAll("table"));
}

ligarTabelas();
