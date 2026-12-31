// SIAPP — que ficha de origem (motor/procedencia.py) vale em cada coluna, linha ou campo de cada tela.
// A chave é o texto do cabeçalho como a tela o escreve; com * no fim, basta o começo. Tela nova: um bloco aqui e uma
// chamada a marcarOrigens(tabela, "bloco") depois de desenhar. Um teste confere se toda ficha citada existe.
"use strict";

const ORIGENS_TELA = {
  avaliacao: { "Bruto*": "av.bruto", "Reserv.*": "av.reservatorio", "Net pay*": "av.net_pay", "N/G": "av.ntg", "φ pay": "av.phi",
    "Sw pay": "av.sw", "Vsh*": "av.vsh", "HPV*": "av.hpv", "QC (m)": "av.qc", Rw: "av.rw" },
  comparacao: { "Espessura bruta (m)": "av.bruto", "Reservatório (m)": "av.reservatorio", "Net pay (m)": "av.net_pay", "φ média no pay": "av.phi",
    "Sw média no pay": "av.sw", "Vsh médio": "av.vsh", "HPV (m)": "av.hpv", "Rw (ohm·m)": "av.rw" },
  operadora: { "Vsh SIAPP": "av.media_siapp", "φ SIAPP": "av.media_siapp", "Sw SIAPP": "av.media_siapp", "Vsh oper.": "av.dist_operadora",
    "φ oper.": "av.dist_operadora", "Sw oper.": "av.dist_operadora", "φ no pay*": "av.pay_dos_dois", "Sw no pay*": "av.pay_dos_dois" },
  plugs: { "Prof. do plug*": "tc.prof", "Prof. no perfil*": "tc.prof_perfil", "φ plug*": "tc.phi_plug", "φ perfil*": "tc.phi_perfil",
    "Dif. (pp)": "tc.dif", "k (mD)": "tc.k" },
  cadastro: { "Prof. sondador": "anp.prof_sondador", "Prof. vertical": "anp.prof_vertical", "Mesa rotativa": "anp.mesa", Cota: "anp.cota",
    Coordenadas: "anp.coordenadas" },
  agp: { "Prof. final (sondador)": "agp.prof_final", "Mesa rotativa": "agp.mesa", "Cota altimétrica": "agp.cota",
    "Topo medido (m)": "agp.topo", "Base medida (m)": "agp.base", Fonte: "agp.fonte", Qualidade: "agp.qualidade" },
  marcacao: { Coordenadas: "mk.coordenadas", "Comprimento*": "mk.comprimento", "Área*": "mk.area", "Poço mais perto": "mk.poco_perto",
    "Poços dentro": "mk.pocos_dentro" },
  topos: { AGP: "topo.agp", Transcrito: "topo.transcrito", RFP: "topo.rfp", "Calha (PAG)": "topo.calha", "Diferença (m)": "topo.diferenca" },
  formularios: { "Prof. final (sondador)": "form.prof_sondador", "Prof. final (perfil)": "form.prof_perfil", "Mesa rotativa": "form.mesa",
    "Elevação do terreno": "form.elevacao", "Prof. prevista": "form.prevista", "Coord. d*": "form.coordenadas",
    "Prevista (m)": "form.topo_previsto", "Constatada (m)": "form.topo_constatado", "Cota (m)": "form.topo_cota",
    "Diferença (m)": "form.topo_diferenca", "Pressão estática": "form.teste_pressao", Temperatura: "form.temperatura",
    "Intervalo (m)": "form.intervalo", "Prof. (m)": "form.valor", "°API": "form.valor", "Vazão (m³/d)": "form.valor", "Gás total": "form.valor",
    "Até (m)": "form.valor", "Peso (lb/gal)": "form.valor", "Peso (lb/pé)": "form.valor", "Diâmetro (pol)": "form.valor", "BSW (%)": "form.valor",
    "Pressão de fluxo": "form.valor", "Profundidade final (m)": "form.valor" },
  pressoes: { "Prof. (m)": "pr.prof", "Pressão (kgf/cm²)": "pr.pressao", Lama: "pr.lama" },
  tfr: { "Pressão estática (extrapolada)": "tfr.estatica", "Pressão de fluxo final": "tfr.medido", Vazão: "tfr.medido", Intervalo: "tfr.medido",
    "Fluido · °API": "tfr.medido", "Permeabilidade efetiva": "tfr.interpretado", "Transmissibilidade*": "tfr.interpretado",
    "Mobilidade*": "tfr.interpretado", "Efeito de película*": "tfr.interpretado", "Índice de produtividade": "tfr.interpretado",
    "Raio de investigação": "tfr.interpretado", "Temperatura máxima": "tfr.medido", "Espessura · φ · Sw adotadas": "tfr.adotado",
    "Vazão (m³/d)": "tfr.medido", "RGO (m³/m³)": "tfr.medido", "P. fluxo final": "tfr.medido", "Abertura*": "tfr.medido", Duração: "tfr.medido" },
  pvt: { "Pressão de saturação": "pvt.psat", "Na saturação": "pvt.na_saturacao", "Compressibilidade do óleo": "pvt.co", Tanque: "pvt.medido",
    "Gás da liberação diferencial": "pvt.medido", "p (kgf/cm²)": "pvt.medido", Bo: "pvt.medido", Rs: "pvt.medido", "Visc. óleo (cP)": "pvt.medido",
    "Massa esp. (g/cm³)": "pvt.medido", Bg: "pvt.medido", Z: "pvt.medido" },
  composicao: { "Óleo estabilizado (%)": "pvt.composicao", "Gás (%)": "pvt.composicao", "Fluido do reservatório (%)": "pvt.composicao" },
  pag: { "Topo pela calha (m)": "pag.topo_calha", "Última amostra acima (m)": "pag.acima", "RFP constatado (m)": "pag.rfp",
    "Gás total máx. (ppm)": "pag.gas", "Acima do fundo": "pag.vezes_fundo", "Razões (Haworth)": "pag.haworth", "Salinidade (ppm)": "pag.salinidade",
    "Rw de NaCl equivalente*": "pag.rw75", Amostras: "pag.amostras", "Das amostras": "pag.amostras" },
  checkshot: { Referências: "ck.referencias", "MD (m)": "ck.md", "TVD abaixo do datum (m)": "ck.tvd", "Tempo vertical (s)": "ck.tempo",
    "TWT (ms)": "ck.twt", "Vméd (m/s)": "ck.vmed", "Vint (m/s)": "ck.vint" },
  sintetico: { "TWT (ms)": "si.twt", "Z acima": "si.z", "Z abaixo": "si.z", R: "si.r", Reflexo: "si.reflexo",
    "Espessura mínima (m)": "si.resolucao" },
  amarracao: { "Distância da linha": "am.distancia", Tempo: "am.tempo", "De onde vem": "am.fonte", "Quanto pode errar": "am.erro" },
  temperatura: { "Temperatura no fundo": "tp.fundo", Gradiente: "tp.gradiente", "Mediana*": "tp.mediana", "Metade entre": "tp.faixa",
    "Terreno (°C)": "tp.reta" },
  geradora: { Formação: "rg.formacao", Amostras: "rg.amostras", "COT típico (%)": "rg.cot", "COT das 10%*": "rg.cot",
    "Ricas em matéria orgânica": "rg.cot_acima", "IH típico": "rg.ih", "Tmax típico (°C)": "rg.tmax", "Já esquentaram": "rg.tm_acima",
    "A sua conclusão": "rg.conclusao" },
  armazenamento: { "Poços": "ar.poco", "Topo (m)": "ar.prof", "Reservatório (m)": "ar.res", "Selo (m)": "ar.selo", "Porosidade (%)": "ar.phi",
    "Permeabilidade (mD)": "ar.k", "Salinidade (g/L)": "ar.sal", "CO₂: a favor": "ar.situacao", "Hidrogênio: a favor": "ar.situacao",
    "A sua conclusão": "ar.conclusao" },
  armazenamento_limites: { "De onde vem": "ar.limite" },
  geoquimica: { "δ¹³C*": "geo.valor", Leitura: "geo.leitura", "COT (%)": "geo.valor", S1: "geo.valor", S2: "geo.valor", S3: "geo.valor",
    "Tmax (°C)": "geo.valor", IH: "geo.valor", IO: "geo.valor", "Ro (%)": "geo.valor" },
  petrofisica: { "Porosidade (%)": "plug.valor", "Permeabilidade long. (mD)": "plug.valor", Densidade: "plug.valor", "Pressão (psi)": "plug.valor",
    "Gama (API)": "plug.gama" },
  petrofisica_avancada: { "k (mD)": "pa.k", "φ (%)": "pa.medido", "Método": "pa.medido", "Começa em (%)": "pa.inicio",
    "Sobra (%)": "pa.sobra", "Maior kr*": "pa.kr", "Maior pressão (psi)": "pa.extremo", "Saturação nela (%)": "pa.s_de",
    "Pressão de entrada (psi)": "pa.entrada", a: "pa.amn", m: "pa.amn", n: "pa.amn", Avisos: "pa.avisos" },
  fatos: { "Nome / valor": "fato.valor", Profundidade: "fato.valor" },
  producao_poco: { "Período baixado": "prod.periodo", "Óleo acumulado": "prod.oleo", "Gás acumulado": "prod.gas", "Água acumulada": "prod.agua",
    "Condensado acumulado": "prod.condensado", "Injeção acumulada": "prod.injecao", "Último mês*": "prod.ultimo" },
  producao_campo: { "poços com registro": "prod.pocos", "óleo (m³)": "prod.oleo", "condensado (m³)": "prod.condensado",
    "gás associado*": "prod.gas_parte", "gás não associado*": "prod.gas_parte", "água produzida*": "prod.agua", "água injetada*": "prod.injecao",
    "vapor injetado*": "prod.injecao", "gás injetado*": "prod.injecao", "CO₂ injetado*": "prod.injecao" },
  ultimo_mes: { "poços produzindo": "prod.ultimo", "poços injetando": "prod.ultimo", "óleo (m³)": "prod.ultimo", "gás (mil m³)": "prod.ultimo",
    "água (m³)": "prod.ultimo" },
  plano: { "óleo in place*": "pd.in_place", "gás in place*": "pd.in_place", "óleo produzido até*": "pd.produzido",
    "gás produzido até*": "pd.produzido", "área (km²)": "pd.valor", "poços perfurados*": "pd.valor", "produtores / injetores": "pd.valor" },
  secao: { "Distância (km)": "sec.distancia", "Topo (m)": "sec.topo", "Base (m)": "sec.base", "Cota do topo (m)": "sec.cota",
    "Espessura (m)": "sec.espessura" },
  falhas: { "Rejeito (m)": "bl.rejeito", "Erro (± m)": "bl.rejeito_erro" },
  ficha_bacia: { Poços: "fb.pocos", "poços na conta": "fb.usados", "poços que discordam da ordem": "fb.contrarios" },
  volumetria: { "área (km²)": "bl.area_vol", "esp. média (m)": "bl.espessura_vol", "rocha (10⁶ m³)": "bl.grv", "N/G": "bl.ntg", φ: "bl.phi",
    Sw: "bl.sw", Bo: "bl.bo", "poroso (10⁶ m³)": "bl.vp", "HC (10⁶ m³)": "bl.hc", "óleo in place (10⁶ m³)": "bl.voip", "CO₂ (Mt)": "bl.co2" },
  validacao: { n: "bl.val_n", topos: "bl.val_n", viés: "bl.val_vies", mediana: "bl.val_mediana", "68% ≤*": "bl.val_p68", "máx.": "bl.val_max",
    "espessura, erro médio": "bl.val_espessura" },
  prognostico: { "topo (cota, m)": "bl.prog_topo", "prof. abaixo do terreno (m)": "bl.prog_prof", "± (m)": "bl.prog_incerteza",
    "espessura (m)": "bl.prog_espessura", "base (cota, m)": "bl.prog_topo", "poço mais próximo*": "bl.prog_distancia" },
  zonas: { Poços: "zona.pocos", "Cota média (m)": "zona.cota", "Espessura média (m)": "zona.espessura", "Topo (m)": "zona.intervalo",
    "Base (m)": "zona.intervalo", "Sua tabela*": "zona.tabela", "SIAPP (topo–base)": "zona.siapp", "Dif. topo": "zona.diferenca",
    "Dif. base": "zona.diferenca" },
  consolidado: { "De onde vem (poços · registros)": "co.registros", Valor: "co.valor" },
};

function fichaDoRotulo(mapa, rotulo) {
  const k = Object.keys(mapa).find((c) => (c.endsWith("*") ? rotulo.startsWith(c.slice(0, -1)) : rotulo === c));
  return k ? mapa[k] : "";
}

// Marca os cabeçalhos (de coluna ou de linha) de `raiz` que têm ficha no bloco. O que já está marcado fica como está, por isso
// um bloco de dentro pode ser marcado antes, com o mapa dele. `extra`: ver comOrigem (o memorial, por exemplo).
function marcarOrigens(raiz, bloco, extra = {}) {
  const mapa = ORIGENS_TELA[bloco];
  for (const th of raiz.querySelectorAll("th:not([data-procedencia])")) {
    const ficha = fichaDoRotulo(mapa, th.textContent.trim());
    if (ficha) comOrigem(th, ficha, extra);
  }
  return raiz;
}

// Campos do formulário da avaliação: o texto do rótulo ganha a ficha, sem entrar na ordem do Tab. A categoria segue o que está
// no campo: vazio é estimado, igual ao padrão é valor típico, outro é seu.
function marcarCamposAvaliacao() {
  for (const k of PARAMS_AV) {
    const campo = $("av-" + k), rotulo = campo && campo.closest("label");
    if (!rotulo || campo.tagName === "SELECT" || /^gr_ref_/.test(k) || rotulo.querySelector(".tem-origem")) continue;
    const texto = rotulo.firstChild, s = el("span", "", texto.textContent.trim());
    rotulo.replaceChild(s, texto);
    s.after(document.createTextNode(" "));
    comOrigem(s, "av." + k, { foco: false });
    s.addEventListener("mouseenter", () => comOrigem(s, "av." + k, { foco: false, ...origemCampoAvaliacao(k, campo.value.trim()) }));
  }
}

function origemCampoAvaliacao(k, texto) {
  if (!texto) return {};
  if (k === "rw" && av.rwOrigem === "pickett") return { origem: "calculado", com_aproximacao: true, vem: "Gráfico de Pickett, escolhido por você." };
  const padrao = av.info && av.info.padrao[k];
  const igual = padrao != null && Number(texto.replace(",", ".")) === padrao && !(k === "rw" && av.rwOrigem === "digitado");
  return igual ? {} : { origem: "informado", vem: "Digitado por você neste formulário." };
}

// Uma conta só com valores digitados ou medidos não leva "com aproximação" no selo.
function avaliacaoTemAproximacao(r) {
  const p = r.parametros || {}, auto = r.automaticos || r.parametros_automaticos || {}, padrao = (av.info && av.info.padrao) || {};
  if (r.rw_origem !== "digitado" && r.rw_origem !== "pickett") return true;
  const entram = ["gr_limpo", "gr_argila", "a", "m", "corte_vsh", "corte_phi", "corte_sw", p.sw_metodo === "simandoux" ? "rsh" : "n",
    ...(p.phi_metodo === "sonico" ? ["dt_matriz", "dt_fluido"] : ["rho_matriz", "rho_fluido"])];
  return entram.some((k) => k in auto || (padrao[k] != null && p[k] === padrao[k]));
}
