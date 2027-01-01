// SIAPP — dados de fora do REATE: produção da ANP por campo (Acervo), camadas geográficas
// do IBGE, EPE e ANP (abas Dados e Mapa), o campo diante da infraestrutura e a viabilidade econômica.
"use strict";

const ext = { campos: [], camadas: [], fontes: {} };

// ---------------------------------------------------------------- produção
async function carregarProducao() {
  if (!projetoAberto) return;
  const r = await chamar(null, "producao_campos");
  if (!r.ok) return;
  ext.campos = r.campos;
  const dl = limpar($("pr-lista-campos"));
  for (const c of r.campos) {
    const o = document.createElement("option");
    o.value = c;
    if (r.guardados.includes(c)) o.label = "produção guardada";
    dl.appendChild(o);
  }
  if (!$("pr-campo").value && $("bl-campo").value) {
    $("pr-campo").value = $("bl-campo").value;
    $("pr-campo").dataset.doBloco = "1";                // segue o campo do bloco até ser trocado à mão
  }
  if ($("pr-campo").value) mostrarResumoProducao();
}

// Da ficha do poço (Mapa): abre Acervo › Produção da ANP já no campo do poço.
function abrirProducaoCampo(campo) {
  if (!campo) return;
  $("pr-campo").value = campo;
  $("pr-campo").dataset.doBloco = "0";
  mostrarResumoProducao();
}

async function mostrarResumoProducao() {
  const campo = $("pr-campo").value.trim();
  if (!campo) { limpar($("pr-resumo")); $("pr-csv").hidden = true; return; }
  const r = await chamar(null, "producao_resumo", campo);
  if (r.ok) desenharResumoProducao(r.resumo);
}

const n0 = (v) => (v == null ? "—" : numero(v, 0));
const n1 = (v) => (v == null ? "—" : numero(v, v < 10 ? 2 : 1));
const mes = (p) => (p ? `${p.slice(5, 7)}/${p.slice(0, 4)}` : "—");

function tabelaPares(pares) {
  const t = document.createElement("table");
  for (const [rot, val, dica] of pares) {
    if (val == null || val === "—") continue;
    const tr = document.createElement("tr");
    const th = el("th", dica ? "com-dica" : "", rot);
    if (dica) th.title = dica;                       // 0.59: o que é cada número, ao passar o mouse
    tr.append(th, el("td", "", String(val)));
    t.appendChild(tr);
  }
  return t;
}

function desenharResumoProducao(r) {
  const box = limpar($("pr-resumo"));
  const p = r.poco, f = r.ficha || {}, pd = f.pd, fi = f.ficha;
  $("pr-csv").hidden = !p && !r.zona;
  if (!p && !pd && !fi) {
    box.appendChild(el("p", "ajuda", `Nada guardado de ${r.campo} ainda.`));
    return;
  }
  if (fi) {
    box.appendChild(el("h4", "", `${fi.nome} — ${fi.bacia || ""}${fi.estado ? ", " + fi.estado : ""}`));
    box.appendChild(el("p", "ajuda", [fi.operador, fi.ambiente, fi.situacao,
      fi.inicio_producao ? `produz desde ${fi.inicio_producao}` : "",
      f.poligono ? `polígono com ${f.poligono.length} vértices` : ""].filter(Boolean).join(" · ")));
  }
  if (p) {
    box.appendChild(el("h4", "", `Produção por poço, ${mes(p.de)} a ${mes(p.ate)} (soma do período)`));
    box.appendChild(el("p", "ajuda", "Soma, mês a mês, do que cada poço do campo declarou à ANP no período escolhido " +
      "(dados abertos). Não é o acumulado desde o início do campo: esse está no Plano de Desenvolvimento, abaixo."));
    const memo = { tipo: "producao_campo", argumentos: { campo: r.campo } };
    box.appendChild(marcarOrigens(tabelaPares([
      ["poços com registro", n0(p.pocos), "Poços do campo com ao menos um mês declarado no período"],
      ["óleo (m³)", n0(p.oleo_m3)], ["condensado (m³)", p.condensado_m3 ? n0(p.condensado_m3) : null],
      ["gás associado (mil m³)", n0(p.gas_assoc_mil_m3)],
      ["gás não associado (mil m³)", p.gas_nassoc_mil_m3 ? n0(p.gas_nassoc_mil_m3) : null],
      ["água produzida (m³)", n0(p.agua_m3)],
      ["água injetada, recuperação (m³)", p.inj_agua_rec_m3 ? n0(p.inj_agua_rec_m3) : null],
      ["água injetada, descarte (m³)", p.inj_agua_desc_m3 ? n0(p.inj_agua_desc_m3) : null],
      ["vapor injetado (t)", p.inj_vapor_t ? n0(p.inj_vapor_t) : null],
      ["gás injetado (mil m³)", p.inj_gas_mil_m3 ? n0(p.inj_gas_mil_m3) : null],
      ["CO₂ injetado (mil m³)", p.inj_co2_mil_m3 ? n0(p.inj_co2_mil_m3) : null],
    ]), "producao_campo", { memorial: memo }));
    box.appendChild(botaoMemorial(memo.tipo, memo.argumentos));
    const u = r.ultimo_mes;
    if (u) {
      box.appendChild(el("h4", "", `Último mês publicado: ${mes(u.periodo)}`));
      box.appendChild(el("p", "ajuda", "O mês mais recente que a ANP publicou para o campo: um retrato de agora."));
      box.appendChild(marcarOrigens(tabelaPares([["poços produzindo", n0(u.produtores)], ["poços injetando", n0(u.injetores)],
        ["óleo (m³)", n0(u.oleo_m3)], ["gás (mil m³)", n1((u.gas_assoc_mil_m3 || 0) + (u.gas_nassoc_mil_m3 || 0))],
        ["água (m³)", n0(u.agua_m3)]]), "ultimo_mes"));
    }
  }
  if (r.zona) {
    box.appendChild(el("h4", "", `Por zona produtora: ${r.zona.zonas} zona(s), ${mes(r.zona.de)} a ${mes(r.zona.ate)}`));
    box.appendChild(el("p", "ajuda", r.zonas.slice(0, 6).map((z) => `${z.zona} (${n0(z.oleo_m3)} m³ de óleo)`).join(" · ") +
      (r.zonas.length > 6 ? ` · e mais ${r.zonas.length - 6}` : "")));
  }
  if (pd) {
    const vip = pd.in_place || {}, acu = pd.acumulada || {};
    const gas = (d) => d.gas_total_milhoes_m3 ?? ((d.gas_associado_milhoes_m3 || 0) + (d.gas_nao_associado_milhoes_m3 || 0) || null);
    box.appendChild(el("h4", "", `Plano de Desenvolvimento ${pd.ano || ""}${pd.fonte ? " (" + pd.fonte + ")" : ""}`));
    box.appendChild(el("p", "ajuda", "Números do sumário do Plano de Desenvolvimento que a operadora entregou à ANP. " +
      "In place: o volume que havia no reservatório na data (estimativa da operadora), não o que dá para tirar. " +
      "Produzido até: o acumulado desde o início da produção."));
    const DICA_VIP = "Volume original de hidrocarboneto no reservatório (VOIP/VGIP), estimado pela operadora na data indicada";
    const DICA_ACU = "Produção acumulada desde o início do campo até a data indicada, segundo o Plano de Desenvolvimento";
    box.appendChild(marcarOrigens(tabelaPares([
      [`óleo in place, ${vip.data || ""} (milhões de m³)`, vip.oleo_milhoes_m3 != null ? n1(vip.oleo_milhoes_m3) : null, DICA_VIP],
      [`gás in place, ${vip.data || ""} (milhões de m³)`, gas(vip) != null ? n1(gas(vip)) : null, DICA_VIP],
      [`óleo produzido até ${acu.data || ""} (milhões de m³)`, acu.oleo_milhoes_m3 != null ? n1(acu.oleo_milhoes_m3) : null, DICA_ACU],
      [`gás produzido até ${acu.data || ""} (milhões de m³)`, gas(acu) != null ? n1(gas(acu)) : null, DICA_ACU],
      ["área (km²)", pd.area_km2 != null ? n1(pd.area_km2) : null],
      [`poços perfurados (${(pd.pocos || {}).data || ""})`, (pd.pocos || {}).perfurados != null ? n0(pd.pocos.perfurados) : null],
      ["produtores / injetores", pd.pocos ? `${n0(pd.pocos.produtores)} / ${n0(pd.pocos.injetores)}` : null],
    ]), "plano"));
    if (pd.reservatorios) box.appendChild(el("p", "ajuda", pd.reservatorios));
  }
}

// De onde vieram os arquivos: a cópia mensal da Comunidade, o site da ANP ou os dois. Os dados são sempre os da ANP.
function origemProducao(f) {
  if (!f.da_copia) return " do site da ANP";
  const copia = ` da cópia de ${f.copia_de} dos dados da ANP`;
  return f.da_copia === f.arquivos ? copia : `${copia} e do site da ANP`;
}

async function baixarProducao() {
  const campo = $("pr-campo").value.trim();
  if (!campo) { status("Escolha o campo.", "erro"); return; }
  $("pr-cancelar").hidden = false;
  status(`Baixando a produção de ${campo}…`, "trab");
  const r = await chamar($("pr-baixar"), "producao_baixar", campo, $("pr-periodo").value, $("pr-zona").checked);
  $("pr-cancelar").hidden = true;
  if (!r.ok) return;
  desenharResumoProducao(r.resumo);
  const f = r.feito;
  const avisos = f.avisos.length ? ` Avisos: ${f.avisos.join(" ")}` : "";
  status(`Produção de ${campo}: ${numero(f.linhas_poco, 0)} linhas por poço, ${numero(f.linhas_zona, 0)} por zona, ` +
         `de ${f.arquivos} arquivo(s)${origemProducao(f)} (${numero(f.mb_baixados, 0)} MB baixados agora).${avisos}`, "ok");
  carregarProducao();
}

async function exportarProducao() {
  const r = await chamar($("pr-csv"), "producao_exportar_csv", $("pr-campo").value.trim());
  if (r.ok) status(`Salvo na pasta do projeto: ${r.arquivos.join(" e ")}`, "ok");
}

// ---------------------------------------------------------------- camadas
async function carregarCamadas() {
  const r = await chamar(null, "camadas_catalogo");
  if (!r.ok) return;
  ext.camadas = r.camadas;
  ext.fontes = r.fontes;
  desenharCamadas();
  desenharListaMapaCamadas();
  if (!$("vb-campo").value && $("pr-campo").value) $("vb-campo").value = $("pr-campo").value;
  carregarAreas();
}

function desenharCamadas() {
  const box = $("cm-lista");
  const marcadas = new Set([...box.querySelectorAll("input:checked")].map((c) => c.value));
  const primeira = !box.querySelector("input");
  limpar(box);
  for (const fonte of ["EPE", "ANP", "IBGE", "SGB"]) {
    box.appendChild(el("h4", "", ext.fontes[fonte] || fonte));
    for (const c of ext.camadas.filter((x) => x.fonte === fonte)) {
      const lab = el("label");
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.value = c.id;
      cb.checked = primeira ? (c.padrao && !c.baixada) : marcadas.has(c.id);
      lab.title = c.desc;
      const b = c.baixada;
      lab.append(cb, el("span", "", c.nome),
                 el("small", b ? "ok" : "", b ? `baixada em ${(b.baixado_em || "").slice(0, 10)} · ${numero(b.feicoes, 0)} feições` +
                                                   (b.sem_coordenadas ? ` (${b.sem_coordenadas} sem coordenadas na fonte)` : "")
                                               : c.desc));
      box.appendChild(lab);
    }
  }
  desenharMinhasCamadas();
}

// 2.0: camadas suas (Google Earth, shapefile, GeoJSON), com editar e remover
function desenharMinhasCamadas() {
  const box = limpar($("cm-minhas"));
  const minhas = ext.camadas.filter((c) => c.fonte === "Minhas");
  box.appendChild(el("h4", "", ext.fontes.Minhas || "Minhas camadas"));
  if (!minhas.length) {
    box.appendChild(el("p", "ajuda", "Nenhuma ainda. Use “Importar arquivo seu…” para trazer dutos, blocos, falhas, estradas ou qualquer " +
      "outro tema de um arquivo do Google Earth (.kml ou .kmz), de um shapefile (.shp ou .zip) ou de um GeoJSON."));
    return;
  }
  for (const c of minhas) {
    const b = c.baixada;
    const x = el("button", "btn secundario pequeno", "Remover");
    x.type = "button";
    x.dataset.remover = c.id;
    x.onclick = () => removerMinhaCamada(c.id, x);
    const linha = el("div", "cm-minha");
    linha.append(el("span", "", c.nome), ...(b.restrito ? [el("span", "cm-restrito", "Restrito")] : []),
                 el("small", "", `${numero(b.feicoes, 0)} feições · importada em ${(b.baixado_em || "").slice(0, 10)}`), botaoEditarCamada(c), x);
    box.appendChild(linha);
  }
}

function botaoEditarCamada(c) {
  const b = el("button", "btn secundario pequeno", "Editar");
  b.type = "button";
  b.dataset.editar = c.id;
  b.onclick = () => dialogoMinhaCamada(c.baixada, null);
  return b;
}

const camadaDe = (id) => ext.camadas.find((c) => c.id === id) || {};

// Cor e traço de uma camada: os da tabela, ou a cor que você deu à sua.
function estiloCamada(id) {
  const b = camadaDe(id).baixada;
  return ESTILO_CAMADA[id] || (b && b.cor ? { cor: b.cor, peso: 2 } : { cor: "#333", peso: 1 });
}

function atualizarListasCamadas(camadas) {
  ext.camadas = camadas;
  desenharCamadas();
  desenharListaMapaCamadas();
  if ($("bl-passo-falhas").open) carregarFalhasBloco();
}

// `tema`: o que a tela que pediu espera do arquivo (a pessoa pode trocar).
async function importarMinhaCamada(botao, tema = "") {
  const r = await chamar(botao, "camadas_ler_minha");
  if (!r.ok || r.cancelado) return;
  dialogoMinhaCamada(tema && r.previa.opcoes ? { ...r.previa.opcoes, tema } : r.previa.opcoes, r.previa);
}

const TEMAS_CAMADA = [["dutos", "Dutos"], ["areas", "Áreas e blocos"], ["locacoes", "Locações e poços"], ["acessos", "Estradas e acessos"],
  ["geologia", "Falhas e geologia"], ["outro", "Outro"]];

// O que há no arquivo e o que fazer com ele. Sem `previa`, edita uma camada que já está no projeto.
function dialogoMinhaCamada(op, previa, sistema = "") {
  const corpo = el("div", "form-projeto cm-form");
  const campo = (rotulo, no) => { const l = el("label", "", rotulo); l.appendChild(no); return l; };
  const lista = (id, itens, valor) => {
    const s = el("select");
    s.id = id;
    for (const [v, t] of itens) s.appendChild(new Option(t, v));
    s.value = valor;
    return s;
  };
  const marca = (id, texto, ligada) => {
    const l = el("label", "opcao copia-opcao"), c = el("input");
    Object.assign(c, { type: "checkbox", id, checked: Boolean(ligada) });
    l.append(c, el("span", "", texto));
    return l;
  };
  if (previa && previa.precisa_sistema) {
    corpo.append(el("p", "", `${previa.arquivo}: ${previa.motivo}`),
                 campo("Sistema de coordenadas", lista("cm-op-sistema", previa.sistemas.map((s) => [s.id, s.nome]), "sirgas:24S")),
                 el("p", "ajuda", "Pergunte a quem fez o arquivo. O fuso errado põe tudo centenas de quilômetros fora do lugar; confira no mapa."));
    abrirDialogo("Importar arquivo seu", corpo, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
      botaoDialogo("Continuar", "btn", async (ev) => {
        const s = $("cm-op-sistema").value, r = await chamar(ev.currentTarget, "camadas_ler_minha", s);
        if (r.ok) dialogoMinhaCamada(r.previa.opcoes, r.previa, s);
      })]);
    return;
  }
  if (previa) {
    const partes = [[previa.pontos, "ponto(s)"], [previa.linhas, "linha(s)"], [previa.areas, "área(s)"]].filter(([n]) => n)
      .map(([n, t]) => `${numero(n, 0)} ${t}`).join(", ");
    corpo.append(el("p", "", `${previa.arquivo}: ${partes}.`),
                 el("p", "ajuda", `Coordenadas: ${previa.coordenadas}.${previa.convertido ? " O SIAPP converte para graus em SIRGAS 2000." : ""}`));
    for (const a of previa.avisos) corpo.appendChild(el("p", "vb-nota", a));
    if (previa.substitui) corpo.appendChild(el("p", "vb-nota", `Vai entrar no lugar da camada “${previa.substitui}”, importada antes de um arquivo de mesmo nome.`));
  }
  const nome = el("input");
  Object.assign(nome, { type: "text", id: "cm-op-nome", maxLength: 80, value: op.nome });
  const cor = el("input");
  Object.assign(cor, { type: "color", id: "cm-op-cor", value: op.cor || COR_MINHA });
  const colunas = previa ? previa.colunas.map((c) => [c.id, `${c.id} (ex.: ${c.exemplo})`]) : (op.campos || []).filter((c) => c !== "_estilo").map((c) => [c, c]);
  const grade = el("div", "cm-grade");
  grade.append(campo("Nome da camada", nome), campo("O que é", lista("cm-op-tema", TEMAS_CAMADA, op.tema || "outro")),
               campo("O nome de cada item vem de", lista("cm-op-coluna", [["", "(sem nome)"], ...colunas], op.coluna_nome || "")), campo("Cor", cor));
  const viab = marca("cm-op-viab", "Usar também nas distâncias da Viabilidade, ao lado dos dutos públicos", op.viabilidade);
  const restrito = marca("cm-op-restrito", "Dado restrito: não pode ser divulgado", op.restrito);
  const aviso = el("p", "aviso-restrito", "O SIAPP pergunta antes de incluir esta camada numa imagem do mapa ou numa cópia de segurança.");
  corpo.append(grade, ...(previa && previa.cores_do_arquivo ? [el("p", "ajuda", "As cores do arquivo são mantidas; esta vale para o que não tem cor.")] : []),
               viab, restrito, aviso, el("p", "ajuda", "Restrita ou não, a camada fica só neste projeto, no seu computador. O SIAPP nunca a envia para a Comunidade."));
  const tema = grade.querySelector("#cm-op-tema"), cbR = restrito.querySelector("input");
  const acertar = () => { viab.hidden = tema.value !== "dutos"; aviso.hidden = !cbR.checked; };
  tema.onchange = cbR.onchange = acertar;
  acertar();
  const escolhas = () => ({ nome: nome.value, tema: tema.value, cor: cor.value, coluna_nome: $("cm-op-coluna").value,
                            restrito: cbR.checked, viabilidade: tema.value === "dutos" && $("cm-op-viab").checked });
  abrirDialogo(previa ? "Importar arquivo seu" : `Editar “${op.nome}”`, corpo, [botaoDialogo("Cancelar", "btn secundario", fecharDialogo),
    botaoDialogo(previa ? "Importar" : "Guardar", "btn", async (ev) => {
      const b = ev.currentTarget;
      const r = previa ? await chamar(b, "camadas_importar_minha", escolhas(), sistema) : await chamar(b, "camadas_editar_minha", op.id, escolhas());
      if (!r.ok) return;
      fecharDialogo();
      await mostrarCamadaMudada(r, Boolean(previa));
    })]);
}

async function mostrarCamadaMudada(r, nova) {
  const id = r.camada.id, ligada = Boolean(sig.camadas[id]);
  if (ligada && mapa) { mapa.removeLayer(sig.camadas[id]); delete sig.camadas[id]; }   // importou de novo ou mudou a cor
  if (sig.vbAlvoId === id) sig.vbAlvoId = null;
  if (mapa && (nova || ligada)) {
    ext.camadas = r.camadas;
    await mostrarCamadaSig(id, true, nova);
  }
  atualizarListasCamadas(r.camadas);
  carregarAreas();
  status(nova ? `${r.camada.nome}: ${numero(r.camada.feicoes, 0)} feição(ões) importada(s). Ligue e desligue no Mapa, em “Camadas no mapa”.`
    : `${r.camada.nome}: mudanças guardadas.`, "ok");
}

async function removerMinhaCamada(id, botao) {
  if (sig.camadas[id] && mapa) { mapa.removeLayer(sig.camadas[id]); delete sig.camadas[id]; }
  delete rotulosSig[id];
  const r = await chamar(botao, "camadas_remover_minha", id);
  if (!r.ok) return;
  atualizarListasCamadas(r.camadas);
  desenharNomes();
  status("Camada removida do projeto.", "ok");
}

async function baixarCamadas() {
  const ids = [...$("cm-lista").querySelectorAll("input:checked")].map((c) => c.value);
  if (!ids.length) { status("Marque ao menos uma camada.", "erro"); return; }
  status(`Baixando ${ids.length} camada(s)…`, "trab");
  const r = await chamar($("cm-baixar"), "camadas_baixar", ids);
  if (!r.ok) return;
  ext.camadas = r.camadas;
  for (const cb of $("cm-lista").querySelectorAll("input")) cb.checked = false;
  desenharCamadas();
  desenharListaMapaCamadas();
  carregarAreas();
  const ul = limpar($("cm-erros"));
  for (const e of r.erros) ul.appendChild(el("li", "", `${e.nome || e.id}: ${e.erro}`));
  status(`${r.feitos.length} camada(s) guardada(s) na pasta sig do projeto` +
         (r.erros.length ? `; ${r.erros.length} com erro (veja a lista).` : "."), r.erros.length ? "erro" : "ok");
}

function ligarExternos() {
  ligar("pr-baixar", "onclick", baixarProducao);
  ligar("pr-cancelar", "onclick", () => chamar(null, "producao_cancelar"));
  ligar("pr-csv", "onclick", exportarProducao);
  ligar("pr-campo", "onchange", () => { $("pr-campo").dataset.doBloco = "0"; mostrarResumoProducao(); });
  ligar("cm-baixar", "onclick", baixarCamadas);
  ligar("cm-pasta", "onclick", () => chamar(null, "abrir_pasta_sig"));
  ligar("cm-importar-ti", "onclick", importarTerrasIndigenas);
  ligar("cm-importar-minha", "onclick", () => importarMinhaCamada($("cm-importar-minha")));
  ligar("cm-importar-minha-mapa", "onclick", () => importarMinhaCamada($("cm-importar-minha-mapa")));
  ligar("ba-medir", "onclick", medirAreas);
  ligar("vb-fl-buscar", "onclick", () => carregarFluidos($("vb-fl-buscar")));
  ligar("vb-fl-processar", "onclick", async () => {
    const r = await chamar($("vb-fl-processar"), "fluido_processar_campo", $("vb-campo").value.trim());
    if (r.ok) status(`${r.enfileirados} documento(s) na fila de texto/OCR — acompanhe na aba Documentos; depois clique em ` +
                     `"Procurar de novo".`, "ok");
  });
  ligar("ba-csv", "onclick", async () => {
    const r = await chamar($("ba-csv"), "areas_csv");
    if (r.ok) status(`Salvo na pasta do projeto: ${r.arquivo}`, "ok");
  });
  ligar("ba-filtro", "oninput", () => ba.resultado && desenharAreas(ba.resultado));
  ligarViabilidade();
  ligarTemperatura();
  ligarGeradora();
  ligarArmazenamento();
  ligarMagnetometria();
  ligarSismica();
  ligarSismicaReate();
}

// ---------------------------------------------------------------- camadas no mapa
// cor e traço por camada (gasoduto de transporte em vermelho, escoamento em laranja, H₂ em verde…)
const ESTILO_CAMADA = {
  epe_gasodutos_transporte: { cor: "#c0392b", peso: 3 },
  epe_dutos_escoamento: { cor: "#e67e22", peso: 2, traco: "6 4" },
  epe_gasodutos_distribuicao: { cor: "#8e44ad", peso: 1.5 },
  epe_upgn: { cor: "#1b1f23", raio: 6 },
  epe_compressao: { cor: "#7f8c8d", raio: 5 },
  epe_citygates: { cor: "#c0392b", raio: 4 },
  epe_terminais_gnl: { cor: "#2471a3", raio: 6 },
  epe_termeletricas_fosseis: { cor: "#4d4d4d", raio: 6 },
  epe_h2_projetos: { cor: "#1e9e5a", raio: 7 },
  anp_campos_producao: { cor: "#1f6fb2", peso: 1.5, preench: 0.12 },
  anp_blocos_exploratorios: { cor: "#9a6a2f", peso: 1.2, traco: "4 3", preench: 0.05 },
  ibge_dutos: { cor: "#95a5a6", peso: 2 },
  ibge_termeletricas: { cor: "#4d4d4d", raio: 4 },
  ibge_linhas_transmissao: { cor: "#f1c40f", peso: 1 },
  ibge_subestacoes: { cor: "#b7950b", raio: 3 },
  ibge_portos: { cor: "#1a3d6d", raio: 5 },
  ibge_cidades: { cor: "#555", raio: 2.5 },
  ibge_estados: { cor: "#555", peso: 1, preench: 0 },
  ibge_ferrovias: { cor: "#5d4037", peso: 1.5, traco: "2 3" },
  ibge_rodovias: { cor: "#b0b0b0", peso: 1 },
  ibge_falhas: { cor: "#c92a2a", peso: 1.5 },
  sgb_falhas: { cor: "#7a1f5c", peso: 1.8 },
  sgb_gravimetria: { cor: "#5e6b75", raio: 4, valor: "bouguer_mGal", unidade: "mGal" },
  sgb_aerogeofisica: { cor: "#4b7f52", peso: 1.2, preench: 0.06 },
  anp_sismica_2d: { cor: "#1c6e8c", peso: 1.2 },
  anp_sismica_3d: { cor: "#b3541e", peso: 1.2, preench: 0.04 },
  anp_nao_sismicos: { cor: "#6b7a1f", peso: 1.2, preench: 0.04 },
};
const sig = { camadas: {}, faixas: {}, escala: "vista", vb: null };

// Mapa da aba Viabilidade: o campo, as linhas até a infraestrutura e as áreas coloridas.
let mapaVb = null;
function criarMapaVb() {
  if (mapaVb || typeof L === "undefined") return;
  mapaVb = L.map("mapa-vb", { preferCanvas: true, zoomControl: true }).setView([-8.5, -38.5], 6);
  const ruas = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18, attribution: "© colaboradores do OpenStreetMap" });
  const satelite = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}", {
      maxZoom: 18, attribution: "Imagens © Esri, Maxar, Earthstar Geographics" });
  ruas.addTo(mapaVb);
  mapaVb.attributionControl.setPrefix('<a href="https://leafletjs.com">Leaflet</a>');
  L.control.layers({ "Mapa": ruas, "Satélite": satelite }, null, { position: "topright" }).addTo(mapaVb);
  L.control.scale({ imperial: false }).addTo(mapaVb);
}

function desenharListaMapaCamadas() {
  const box = limpar($("cm-mapa"));
  const baixadas = ext.camadas.filter((c) => c.baixada);
  if (!baixadas.length) return;
  box.appendChild(el("h4", "", "Mostrar no mapa"));
  for (const c of baixadas) {
    const e = estiloCamada(c.id);
    const lab = el("label");
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.dataset.camada = c.id;
    cb.checked = Boolean(sig.camadas[c.id]);
    cb.onchange = () => mostrarCamadaSig(c.id, cb.checked, c.fonte === "Minhas");
    const amostra = el("i", `cm-amostra ${c.tipo === "ponto" ? "ponto" : c.tipo === "poligono" ? "poligono" : ""}`);
    amostra.style.borderColor = e.cor;
    if (e.traco && c.tipo === "linha") amostra.style.borderTopStyle = "dashed";
    lab.append(cb, amostra, el("span", "", c.nome));
    if (c.fonte !== "Minhas") {
      box.appendChild(lab);
      if (sig.faixas[c.id]) box.appendChild(legendaFaixas(c.id));
      continue;
    }
    const linha = el("div", "cm-linha");
    linha.append(lab, ...(c.baixada.restrito ? [el("span", "cm-restrito", "Restrito")] : []), botaoEditarCamada(c));
    box.appendChild(linha);
  }
}

function popupSig(props, nome) {
  const linhas = Object.entries(props || {}).filter(([k, v]) => k !== "_estilo" && v !== null && v !== "" && v !== " " &&
                                                                typeof v !== "object").slice(0, 12)
    .map(([k, v]) => `<tr><th>${escaparHtml(k)}</th><td>${escaparHtml(String(v))}</td></tr>`).join("");
  return `<strong>${escaparHtml(nome)}</strong><table class="pp-tabela">${linhas}</table>`;
}

// 2.0: o nome de uma feição das suas camadas (KML: <name>; shapefile/GeoJSON: o primeiro campo com cara de nome)
const CAMPOS_NOME = ["nome", "name", "Name", "NOME", "NAME", "poco", "POCO", "Poço", "id", "ID"];
function nomeFeicao(props, coluna) {
  if (coluna !== undefined) return coluna && props && props[coluna] != null ? String(props[coluna]).trim() : "";
  for (const k of CAMPOS_NOME) {
    const v = props && props[k];
    if (v !== undefined && v !== null && String(v).trim()) return String(v).trim();
  }
  return "";
}

// Um item de uma camada sua: os dados do arquivo, a medida e a cópia para as marcações.
function popupMinha(f, camada, n) {
  const d = el("div");
  d.innerHTML = popupSig(f.properties, n ? `${n} · ${camada.nome}` : camada.nome);
  if (camada.restrito) d.appendChild(el("p", "aviso-restrito", "Dado restrito: não divulgue."));
  if (!/Point/.test(f.geometry.type)) {
    const medida = el("div", "pr-resumo");
    d.appendChild(medida);
    chamar(null, "marcacao_medir", f.geometry).then((r) => {
      if (r.ok) medida.appendChild(marcarOrigens(tabelaPares([["Comprimento medido", r.km != null ? kmMarca(r.km) : null],
        ["Área medida", r.km2 != null ? `${numero(r.km2, r.km2 < 1 ? 4 : 2)} km²` : null]]), "marcacao"));
    });
  }
  const b = el("button", "btn secundario pequeno", "Copiar para minhas marcações");
  b.type = "button";
  b.onclick = () => copiarParaMarcacoes(f, camada, n);
  d.appendChild(b);
  return d;
}

// Camada com número por ponto (gravimetria): cinco faixas de cor com a mesma quantidade de pontos em cada uma.
const CORES_FAIXA = ["#2c5aa0", "#7fb2d9", "#e8e2c0", "#ee9b5a", "#b3261e"];
function faixasDaCamada(feats, campo) {
  const v = feats.map((f) => (f.properties || {})[campo]).filter((n) => typeof n === "number").sort((a, b) => a - b);
  return v.length ? [0, 0.2, 0.4, 0.6, 0.8, 1].map((q) => v[Math.round(q * (v.length - 1))]) : null;
}
const corDaFaixa = (lim, n) => (typeof n === "number" ? CORES_FAIXA[[1, 2, 3, 4].filter((i) => n > lim[i]).length] : "#999");

// 2.3: as faixas são refeitas com os pontos à vista, para uma bacia só não ficar com uma ou duas cores. Com poucos
// pontos à vista, ou se a pessoa escolher, valem os do Brasil inteiro.
const MIN_PONTOS_VISTA = 20;
function escalaFaixas(id) {
  const campo = estiloCamada(id).valor, feats = [];
  sig.camadas[id].eachLayer((l) => { if (typeof l.feature.properties[campo] === "number") feats.push(l); });
  const area = mapa.getBounds(), vista = feats.filter((l) => area.contains(l.getLatLng()));
  const usaVista = sig.escala === "vista" && vista.length >= MIN_PONTOS_VISTA;
  return { lim: faixasDaCamada((usaVista ? vista : feats).map((l) => l.feature), campo), vista: usaVista,
           n: usaVista ? vista.length : feats.length, poucos: sig.escala === "vista" && !usaVista };
}

function recolorirFaixas() {
  for (const id of Object.keys(sig.faixas)) {
    const campo = estiloCamada(id).valor, antes = String(sig.faixas[id].lim);
    sig.faixas[id] = escalaFaixas(id);
    const lim = sig.faixas[id].lim;
    if (String(lim) !== antes) {
      sig.camadas[id].eachLayer((l) => {
        const cor = lim ? corDaFaixa(lim, l.feature.properties[campo]) : "#999";
        if (l.options.fillColor !== cor) l.setStyle({ fillColor: cor });
      });
    }
    const velha = document.querySelector(`.cm-faixas[data-faixas="${id}"]`);
    if (velha) preencherFaixas(velha, id);
  }
}

const textoFaixa = (lim, i) => {
  const casas = lim[5] - lim[0] < 25 ? 1 : 0;
  return `${numero(lim[i], casas)} a ${numero(lim[i + 1], casas)}`;
};

function preencherFaixas(d, id) {
  const { lim, vista, n, poucos } = sig.faixas[id], unidade = estiloCamada(id).unidade || "";
  let cores = d.querySelector(".cm-cores");
  if (!cores) {
    const rot = el("label", "cm-escala", "Cores por ");
    const s = document.createElement("select");
    s.append(new Option("área à vista", "vista"), new Option("Brasil inteiro", "brasil"));
    s.value = sig.escala;
    s.onchange = () => {
      sig.escala = s.value;
      for (const o of document.querySelectorAll(".cm-escala select")) o.value = s.value;
      recolorirFaixas();
    };
    rot.appendChild(s);
    cores = el("div", "cm-cores");
    d.append(rot, cores);
  }
  limpar(cores);
  CORES_FAIXA.forEach((cor, i) => {
    const s = el("span"), q = el("i");
    q.style.background = cor;
    s.append(q, textoFaixa(lim, i));
    cores.appendChild(s);
  });
  cores.appendChild(el("small", "", `${unidade} · ${numero(n, 0)} pontos ${vista ? "à vista" : "no Brasil"}` +
    (poucos ? `. Há menos de ${MIN_PONTOS_VISTA} à vista: valem as cores do Brasil inteiro.` : "")));
}

function legendaFaixas(id) {
  const d = el("div", "cm-faixas");
  d.dataset.faixas = id;
  preencherFaixas(d, id);
  return d;
}

async function mostrarCamadaSig(id, ligar, enquadrar = false) {
  if (!mapa) return;
  if (!ligar) {
    if (sig.camadas[id]) { mapa.removeLayer(sig.camadas[id]); delete sig.camadas[id]; }
    if (sig.faixas[id]) { delete sig.faixas[id]; desenharListaMapaCamadas(); }
    desenharNomes();
    return;
  }
  const guardada = camadaDe(id).baixada;
  if (guardada && guardada.bytes > 2e7) status(`Abrindo ${guardada.nome}. É a camada do país inteiro: leva alguns segundos…`);
  const r = await chamar(null, "sig_camada", id);
  if (!r.ok) return;
  if (r.camada.fonte === "Minhas") return mostrarMinhaCamada(id, r, enquadrar);
  const e = estiloCamada(id);
  const nome = r.camada.nome;
  const lim = e.valor ? faixasDaCamada(r.geojson.features, e.valor) : null;
  const camada = L.geoJSON(r.geojson, {
    // levantamento da ANP com dados ainda confidenciais: tracejado
    style: (f) => (lim ? {} : { color: e.cor, weight: e.peso || 1.5,
                    dashArray: (f.properties || {}).dados === "Confidencial" ? "5 4" : e.traco || null,
                    fillColor: e.cor, fillOpacity: e.preench ?? 0 }),
    pointToLayer: (f, ll) => L.circleMarker(ll, { radius: e.raio || 4, color: "#fff", weight: lim ? 0.4 : 1,
                                                  fillColor: lim ? corDaFaixa(lim, f.properties[e.valor]) : e.cor, fillOpacity: 0.95 }),
    onEachFeature: (f, l) => l.bindPopup(() => (TIPO_SISMICA[id] ? popupSismicaAnp(f.properties, nome, TIPO_SISMICA[id]) : popupSig(f.properties, nome))),   // montado só ao clicar: há camadas com dezenas de milhares de linhas
  });
  sig.camadas[id] = camada.addTo(mapa);
  if (lim) { sig.faixas[id] = { lim }; recolorirFaixas(); desenharListaMapaCamadas(); }
  $("mapa-vazio").hidden = true;                 // as camadas valem mesmo sem o cadastro de poços
  status(`${nome}: ${numero(r.geojson.features.length, 0)} feições no mapa.`, "ok");
}

// Suas camadas: a cor de cada feição vem do KML (quando há); os dutos mostram o nome ao passar o mouse e os pontos
// têm o nome escrito ao lado, de perto (como no Google Earth).
const COR_MINHA = "#f0641e";
function mostrarMinhaCamada(id, r, enquadrar) {
  const nome = r.camada.nome, cor = r.camada.cor || COR_MINHA;
  const rotulos = [];
  const camada = L.geoJSON(r.geojson, {
    style: (f) => {
      const es = (f.properties && f.properties._estilo) || {};
      if (/Point/.test(f.geometry.type)) {                    // o L.geoJSON aplica o style também aos pontos
        return { radius: 5, color: "#1c2227", weight: 1.5, fillColor: es.icone || cor, fillOpacity: 1 };
      }
      const poli = /Polygon/.test(f.geometry.type);
      return { color: es.linha || cor, weight: es.peso || 2, fillColor: es.preench || es.linha || cor,
               fillOpacity: poli ? 0.15 : 0 };
    },
    pointToLayer: (f, ll) => L.circleMarker(ll),
    onEachFeature: (f, l) => {
      const n = nomeFeicao(f.properties, r.camada.coluna_nome);
      l.bindPopup(() => popupMinha(f, r.camada, n));
      if (!n) return;
      if (f.geometry.type === "Point") {
        const [lon, lat] = f.geometry.coordinates;
        rotulos.push({ lat, lon, nome: n });
      } else {
        l.bindTooltip(escaparHtml(n), { sticky: true });
      }
    },
  });
  sig.camadas[id] = camada.addTo(mapa);
  rotulosSig[id] = rotulos;
  $("mapa-vazio").hidden = true;
  if (enquadrar && camada.getBounds().isValid()) mapa.fitBounds(camada.getBounds().pad(0.05));
  desenharNomes();
  status(`${nome}: ${numero(r.geojson.features.length, 0)} feições no mapa` +
         (rotulos.length ? "; os nomes dos pontos aparecem de perto." : "."), "ok");
}

async function importarTerrasIndigenas() {
  const r = await chamar($("cm-importar-ti"), "camadas_importar", "terras_indigenas");
  if (!r.ok || r.cancelado) return;
  ext.camadas = r.camadas;
  desenharCamadas();
  desenharListaMapaCamadas();
  status(`Terras indígenas importadas: ${numero(r.camada.feicoes, 0)} feição(ões).`, "ok");
}

// ---------------------------------------------------------------- blocos e campos × infraestrutura (0.28)
const ba = { resultado: null, camada: null };
const CLASSES_DIST = [[0, "toca ou atravessa", "#1a7f37"], [10, "até 10 km", "#4caf50"], [50, "10–50 km", "#c9b800"],
  [100, "50–100 km", "#e67e22"], [Infinity, "mais de 100 km", "#c0392b"]];

function classeDist(km) {
  if (km == null) return null;
  if (km === 0) return CLASSES_DIST[0];
  return CLASSES_DIST.slice(1).find(([lim]) => km <= lim);
}

async function carregarAreas() {
  if (!projetoAberto) return;
  const r = await chamar(null, "areas_opcoes");
  if (!r.ok) return;
  for (const [id, lista, padrao] of [["ba-areas", r.areas, "anp_blocos_exploratorios"],
    ["ba-alvo", r.alvos, "epe_gasodutos_transporte"]]) {
    const sel = $(id), atual = sel.value;
    limpar(sel);
    for (const a of lista) {
      const o = el("option", "", a.baixada ? a.rotulo : `${a.rotulo} (não baixada)`);
      o.value = a.id;
      o.disabled = !a.baixada;
      sel.appendChild(o);
    }
    const ok = (v) => lista.some((a) => a.id === v && a.baixada);
    sel.value = ok(atual) ? atual : ok(padrao) ? padrao : (lista.find((a) => a.baixada) || {}).id || "";
  }
}

async function medirAreas() {
  const areas = $("ba-areas").value, alvo = $("ba-alvo").value;
  if (!areas || !alvo) { status("Baixe a camada de áreas e a de infraestrutura no quadro Camadas geográficas.", "erro"); return; }
  const parametros = lerParametrosVb();
  status("Medindo as distâncias de todas as áreas…", "trab");
  const r = await chamar($("ba-medir"), "areas_distancias", areas, alvo, parametros);
  if (!r.ok) return;
  ba.resultado = r.resultado;
  $("ba-csv").hidden = false;
  $("ba-filtro-caixa").hidden = false;
  desenharAreas(r.resultado);
  await desenharAreasNoMapa(r.resultado);
  status(`${r.resultado.linhas.length} áreas medidas até ${r.resultado.rotulo_alvo}.`, "ok");
}

function desenharAreas(res) {
  const box = limpar($("ba-resultado"));
  const c = res.custo, mar = (res.por_ambiente || {}).terra && res.por_ambiente.mar;
  box.appendChild(el("p", "ajuda", `${res.rotulo_areas} até ${res.rotulo_alvo}. Duto: R$ ${numero(c.r_por_km / 1e6, 2)} ` +
    `milhões por km (${c.referencia}${c.data_base ? ", " + c.data_base : ""}; ${numero(c.diametro_pol, 1)}″, ` +
    `×${numero(c.fator_fluido, 2)} pelo fluido). ` + (mar ? `Nas áreas no mar: R$ ${numero(mar.custo.r_por_km / 1e6, 2)} milhões por km (${mar.custo.referencia}). ` : "") +
    `${res.formulas.comprimento}; ${res.formulas.custo_duto}.`));
  const cont = CLASSES_DIST.map(() => 0);
  for (const l of res.linhas) {
    const k = classeDist(l.distancia_km);
    if (k) cont[CLASSES_DIST.indexOf(k)]++;
  }
  if (res.fora_da_conta && Object.keys(res.fora_da_conta).length) {
    box.appendChild(el("p", "ajuda", textoForaDaConta(res.fora_da_conta, res.rotulo_alvo)));
  }
  const leg = el("p", "ajuda");
  CLASSES_DIST.forEach(([, rot, cor], i) => {
    const sp = el("span", "cm-amostra ponto");
    sp.style.borderColor = cor;
    sp.style.background = cor;
    leg.append(sp, document.createTextNode(` ${rot}: ${cont[i]}  `));
  });
  box.appendChild(leg);
  const filtro = $("ba-filtro").value.trim().toLowerCase();
  const casa = (l) => !filtro || [l.nome, ...Object.values(l.atributos || {})].join(" ").toLowerCase().includes(filtro);
  const lista = res.linhas.filter((l) => l.distancia_km != null && casa(l))
    .sort((a, b) => a.distancia_km - b.distancia_km);
  const t = document.createElement("table");
  t.className = "vb-ind";
  const cab = document.createElement("tr");
  for (const h of ["Área", "km", "Duto R$ mi"]) cab.appendChild(el("th", "", h));
  t.appendChild(cab);
  for (const l of lista.slice(0, 40)) {
    const tr = document.createElement("tr");
    const th = el("th", "", l.nome);
    const a = l.atributos || {};
    th.appendChild(el("span", "vb-sub", [a.NOM_BACIA, a.OPERADOR_C, Object.values(l.feicao || {})[0]].filter(Boolean).join(" · ")));
    th.style.cursor = "pointer";
    th.onclick = () => { if (mapaVb && l.ponto_area) mapaVb.setView(l.ponto_area, 9); };
    tr.append(th, el("td", "vb-km", l.toca ? "toca" : numero(l.distancia_km, l.distancia_km < 10 ? 1 : 0)),
      el("td", "", numero(l.custo_r / 1e6, l.custo_r < 1e7 ? 2 : 0)));
    t.appendChild(tr);
  }
  box.appendChild(t);
  box.appendChild(el("p", "ajuda", `${lista.length} área(s)${filtro ? " no filtro" : ""}; a tabela mostra as 40 mais ` +
    `próximas (clique no nome para ir até ela). O CSV traz todas, com as fórmulas e as entradas. Gravado na pasta ` +
    `do projeto: ${res.arquivo}.`));
}

async function desenharAreasNoMapa(res) {
  criarMapaVb();
  if (!mapaVb) return;
  const r = await chamar(null, "sig_camada", res.areas);
  if (!r.ok) return;
  if (ba.camada) mapaVb.removeLayer(ba.camada);
  const porIndice = new Map(res.linhas.map((l) => [l.indice, l]));
  const pos = new Map(r.geojson.features.map((f, k) => [f, k]));
  ba.camada = L.geoJSON(r.geojson, {
    style: (f) => {
      const l = porIndice.get(pos.get(f)), k = l ? classeDist(l.distancia_km) : null;
      return { color: k ? k[2] : "#999", weight: 1, fillColor: k ? k[2] : "#999", fillOpacity: 0.35 };
    },
    onEachFeature: (f, camada) => {
      const l = porIndice.get(pos.get(f));
      if (l) camada.bindTooltip(escaparHtml(`${l.nome}: ${l.toca ? "toca ou atravessa" : numero(l.distancia_km, 1) + " km"}` +
        ` até ${res.rotulo_alvo} · R$ ${numero(l.custo_r / 1e6, 1)} mi`));
    },
  }).addTo(mapaVb);
  mapaVb.fitBounds(ba.camada.getBounds().pad(0.05));
}

// ---------------------------------------------------------------- API e densidade nos documentos (0.29)
const fl = { dados: null, grandezas: {} };

async function carregarFluidos(botao) {
  const campo = $("vb-campo").value.trim();
  if (!campo) return;
  const r = await chamar(botao || null, "fluidos_campo", campo);
  if (!r.ok) return;
  fl.grandezas = r.grandezas;
  desenharFluidos(r.fluidos);
}

function desenharFluidos(d) {
  fl.dados = d;
  const box = limpar($("vb-fl-resultado"));
  const doc = d.documentos;
  box.appendChild(el("p", "ajuda", `${d.n_pocos} poço(s) do campo no cadastro; ${doc.total} documento(s) baixado(s) ` +
    `deles, ${doc.processados} com texto. ${d.leituras.length} leitura(s) de valor; ${d.n_paginas} página(s) que citam ` +
    `API ou densidade sem número legível.`));
  $("vb-fl-processar").hidden = !doc.pendentes.length;
  $("vb-fl-processar").textContent = `Processar os ${doc.pendentes.length} documento(s) pendente(s)`;
  for (const g of ["api", "densidade_gas"]) {
    const e = d.escolha[g], inp = document.querySelector(`[data-vb="${g}"]`);
    if (inp) inp.placeholder = e ? `${numero(e.valor, 3)} (${e.origem === "medido" ? "PVT" : e.origem === "transcrito" ? "transcrito" : "documentos"})`
      : (g === "densidade_gas" ? "0,65" : "");
    const rot = fl.grandezas[g].rotulo;
    box.appendChild(el("p", e ? "em-uso" : "ajuda", e
      ? `${rot}: ${numero(e.valor, 3)} — ${e.fonte}`
      : `${rot}: nada nos documentos — ${g === "api" ? "sem ele, Bo e Rs não são estimados" : "usa 0,65"}.`));
  }
  const pv = d.escolha.pvt;
  if (pv) {
    const sat = pv.saturacao || {};
    box.appendChild(el("p", "em-uso", `Análise PVT de laboratório — ${pv.fonte}: pressão de saturação ` +
      `${numero(sat.p_bar, 1)} bar, Bo ${numero(sat.bo, 4)}, Rs ${numero(sat.rs, 1)} m³/m³ na saturação. ` +
      "Bo, Rs e Bg vêm da tabela, na pressão do reservatório, no lugar das correlações (se você não informar)." +
      ((pv.outros || []).length ? ` Outras análises: ${pv.outros.join("; ")}.` : "")));
    for (const [g, v] of [["bo", sat.bo], ["rs", sat.rs]]) {
      const inp = document.querySelector(`[data-vb="${g}"]`);
      if (inp && v != null) inp.placeholder = `PVT (${numero(v, g === "bo" ? 4 : 1)} na saturação)`;
    }
  }
  if (d.leituras.length) {
    box.appendChild(el("h5", "", "Valores lidos nos documentos"));
    const t = document.createElement("table");
    for (const x of d.leituras) {
      const tr = document.createElement("tr");
      if (x.descartada) tr.className = "descartada";
      const th = el("td", "", `${fl.grandezas[x.grandeza].rotulo}: ${numero(x.valor, 3)}`);
      th.appendChild(el("span", "vb-sub", `${x.poco} · ${x.arquivo} p. ${x.pagina}${x.metodo === "ocr" ? " · OCR" : ""} · «${x.lido}»`));
      th.title = x.trecho;
      const acoes = el("td");
      const b1 = el("button", "btn secundario", "abrir");
      b1.onclick = () => abrirPaginaFluido(x, x.grandeza);
      const b2 = el("button", "btn secundario", "confirmar");
      b2.title = "Conferiu na página? Vira dado transcrito, com a página como fonte";
      b2.onclick = async () => {
        const r = await chamar(b2, "fluido_confirmar", $("vb-campo").value.trim(), x);
        if (r.ok) { desenharFluidos(r.fluidos); status(`Guardado como dado transcrito do poço ${r.fato.poco_id}.`, "ok"); }
      };
      const b3 = el("button", "btn secundario", x.descartada ? "voltar" : "descartar");
      b3.onclick = async () => {
        const r = await chamar(b3, "fluido_descartar", $("vb-campo").value.trim(), x.chave, x.descartada);
        if (r.ok) desenharFluidos(r.fluidos);
      };
      acoes.append(b1, b2, b3);
      tr.append(th, acoes);
      t.appendChild(tr);
    }
    box.appendChild(t);
  }
  if (d.fatos.length) {
    box.appendChild(el("h5", "", "Dados transcritos (propriedade de fluido)"));
    const t = document.createElement("table");
    for (const f of d.fatos) {
      const tr = document.createElement("tr");
      const td = el("td", "", `${f.nome}: ${f.valor}${f.unidade ? " " + f.unidade : ""}`);
      td.appendChild(el("span", "vb-sub", `${f.poco_id}${f.fonte_rel ? " · " + f.fonte_rel.split("/").pop() : ""}` +
        `${f.pagina ? " p. " + f.pagina : ""}${f.grandeza ? "" : " · não usado na viabilidade"}`));
      tr.appendChild(td);
      t.appendChild(tr);
    }
    box.appendChild(t);
  }
  if (d.paginas.length) {
    const det = el("details");
    det.appendChild(el("summary", "", `Páginas que citam sem número legível (${d.n_paginas}) — abra e transcreva`));
    const t = document.createElement("table");
    for (const x of d.paginas.slice(0, 30)) {
      const tr = document.createElement("tr");
      const td = el("td", "", `${x.poco} · ${x.arquivo} p. ${x.pagina}`);
      td.appendChild(el("span", "vb-sub", x.trecho));
      const b = el("button", "btn secundario", "abrir e transcrever");
      b.onclick = () => abrirPaginaFluido(x, /gas|cntp|gravidade/.test(x.termo) ? "densidade_gas" : "api");
      const acoes = el("td");
      acoes.appendChild(b);
      tr.append(td, acoes);
      t.appendChild(tr);
    }
    det.appendChild(t);
    box.appendChild(det);
  }
}

function abrirPaginaFluido(x, grandeza) {
  irPara("docs", "prepararPaginaFluido", x, grandeza, fl.grandezas[grandeza] || {});
}

// Na janela de Documentos (esta ou outra): abre a página com a transcrição preenchida.
async function prepararPaginaFluido(x, grandeza, info) {
  await abrirPagina(x.doc, x.pagina, grandeza === "api" ? "API" : "densidade");
  mostrarAbaPagina("dados");
  $("tr-tipo").value = "propriedade_fluido";
  ajustarCamposTranscricao();
  $("tr-nome").value = info.rotulo || "";
  $("tr-poco").value = x.poco;
  $("tr-unidade").value = info.unidade || "";
  status("Desenhe a caixa em volta do valor na imagem, confira e guarde. Depois volte à aba Viabilidade e clique em " +
         "\"Procurar de novo\".", "ok");
}
