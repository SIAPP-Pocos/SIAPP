// SIAPP — falhas no Modelo 3D: escolher as linhas do mapa que cortam o bloco e mostrar quanto cada topo deslocou.
"use strict";

const fa = { lista: [], escolhas: {}, chave: "", espera: null };   // escolhas: {id: {rejeito_m: "", alto: 0 ou 1}}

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
  fa.lista = r.falhas;
  const existe = new Set(r.falhas.map((f) => f.id));
  for (const id of Object.keys(fa.escolhas)) if (!existe.has(id)) delete fa.escolhas[id];
  desenharFalhasBloco();
}

function desenharFalhasBloco() {
  const box = limpar($("bl-falhas"));
  if (!fa.lista.length) {
    box.append(el("p", "ajuda", bl.pocos.length ? "Nenhuma falha perto destes poços." : "Escolha os poços primeiro."),
      el("p", "ajuda", "Em 4 Poços, desenhe uma linha e escolha o tipo Falha, ou importe um arquivo com o tema Falhas e geologia."));
  }
  for (const f of fa.lista) {
    const e = fa.escolhas[f.id], d = el("div", "fa-item"), rot = el("label", "opcao"), cb = el("input");
    cb.type = "checkbox";
    cb.checked = !!e;
    cb.dataset.falha = f.id;
    cb.onchange = () => {
      if (cb.checked) fa.escolhas[f.id] = { rejeito_m: "", alto: 0 };
      else delete fa.escolhas[f.id];
      desenharFalhasBloco();
      const novo = [...box.querySelectorAll("[data-falha]")].find((x) => x.dataset.falha === f.id);
      if (novo) novo.focus();
    };
    const t = el("span", "", f.nome);
    t.appendChild(el("small", "ajuda", ` ${f.origem}${f.restrito ? " · dado restrito" : ""}`));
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
function pedirAntesDeExportar(ev) {
  const b = ev.target.closest("button");
  if (!b || !bl.modelo || !bl.modelo.falha_restrita || fa.liberado === bl.ultimo) return;
  const exporta = b.matches("[data-figura], [data-validacao], [data-comparacao], #bl-png, #bl-csv, #bl-prog-csv, #bl-m2d-svg, #bl-m2d-png, " +
    "#bl-m2d-pdf, #bl-mapas, #bl-ecl, #bl-vol-csv, #bl-glb");
  if (!exporta) return;
  ev.stopPropagation();
  ev.preventDefault();
  const nomes = bl.modelo.falhas.filter((f) => f.restrito).map((f) => f.nome), corpo = el("div");
  corpo.append(el("p", "", `Este bloco foi montado com dado restrito: ${nomes.slice(0, 5).join(", ")}${nomes.length > 5 ? "…" : ""}.`),
    el("p", "ajuda", "A forma das superfícies depende dessas falhas. Para um arquivo sem o dado restrito, monte outro bloco sem elas."));
  abrirDialogo("Exportar com dado restrito?", corpo, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo("Exportar", "btn", () => { fa.liberado = bl.ultimo; fecharDialogo(); b.click(); })]);
}

function ligarFalhas() {
  $("bl-passo-falhas").addEventListener("toggle", () => { if ($("bl-passo-falhas").open) carregarFalhasBloco(); });
  $("bl-ver-falhas").onchange = () => window.BlocoVisor && window.BlocoVisor.falhas($("bl-ver-falhas").checked);
  $("bl-painel").addEventListener("click", pedirAntesDeExportar, true);
  resumirFalhas();
}
