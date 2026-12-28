// SIAPP — temperatura dos poços no Mapa (motor/temperatura.py).
"use strict";

const TG_ID = "siapp_temperatura";
const tg = { dados: null, params: null, vez: 0 };

function parametrosTemperatura() {
  const modo = $("tg-modo").value;
  return { modo, profundidade: modo === "temperatura" ? $("tg-prof").value.trim() : "", superficie: $("tg-superficie").value.trim(),
           prof_minima: $("tg-minima").value.trim(), so_revistas: $("tg-revistas").checked };
}

function tirarTemperatura() {
  tg.vez++;
  tg.dados = null;
  if (sig.camadas[TG_ID]) mapa.removeLayer(sig.camadas[TG_ID]);
  delete sig.camadas[TG_ID];
  delete sig.faixas[TG_ID];
  limpar($("tg-resultado"));
  $("tg-mostrar").textContent = "Mostrar no mapa";
  $("tg-tirar").hidden = true;
}

async function mostrarTemperatura() {
  if (!mapa) { status("Abra o projeto primeiro (Início).", "erro"); return; }
  const params = parametrosTemperatura();
  tirarTemperatura();
  const vez = tg.vez;
  const r = await chamar($("tg-mostrar"), "temperatura_mapa", params);
  if (!r.ok || vez !== tg.vez) return;
  tg.dados = r.mapa;
  tg.params = params;
  desenharTemperatura();
}

function popupTemperatura(w) {
  const d = el("div", "tg-popup"), m = tg.dados;
  d.appendChild(el("strong", "", w.poco));
  const linhas = [["Campo", w.campo], ["Temperatura no fundo", `${numero(w.t, 1)} °C a ${numero(w.z, 0)} m`],
    ["Gradiente", `${numero(w.gradiente, 1)} °C/km`]];
  if (m.modo === "temperatura") linhas.push([`A ${numero(m.profundidade, 0)} m`, `${numero(w.valor, 1)} °C`]);
  linhas.push(["No AGP", w.revista ? w.metodo : "dado não revisto: pode estar fria"], ["Profundidade", w.vertical ? "vertical" : "medida"]);
  d.appendChild(marcarOrigens(tabelaPares(linhas), "temperatura"));
  const b = el("button", "btn secundario pequeno", "Abrir a ficha");
  b.type = "button";
  b.onclick = () => abrirFicha(w.poco);
  const linha = el("div", "linha");
  linha.append(b, botaoMemorial("temperatura", { parametros: tg.params, poco: w.poco }));
  d.appendChild(linha);
  return d;
}

function desenharTemperatura() {
  const m = tg.dados, box = limpar($("tg-resultado")), unidade = m.modo === "gradiente" ? "°C/km" : "°C";
  const f = m.fora, faltas = [];
  if (f.rasos) faltas.push(`${numero(f.rasos, 0)} sem leitura abaixo de ${numero(m.prof_minima, 0)} m${m.so_revistas ? " ou sem correção" : ""}`);
  if (f.sem_alcance) faltas.push(`${numero(f.sem_alcance, 0)} que não chegam a essa profundidade`);
  if (f.mar) faltas.push(`${numero(f.mar, 0)} no mar`);
  if (f.improvaveis) faltas.push(`${numero(f.improvaveis, 0)} com valor improvável`);
  const deFora = faltas.length ? ` Ficaram de fora: ${faltas.join("; ")}.` : "";
  if (!m.pocos.length) {
    box.appendChild(el("p", "ajuda", m.lidos ? `Nenhum poço serve com estas escolhas.${deFora}`
      : "Nenhum AGP lido traz temperatura. Leia os AGPs da bacia em 1 Acervo e volte aqui."));
    return;
  }
  Object.assign(ESTILO_CAMADA, { [TG_ID]: { cor: CORES_FAIXA[4], raio: 6, valor: "valor", unidade } });
  const camada = L.geoJSON({ type: "FeatureCollection", features: m.pocos.map((w) => ({
    type: "Feature", properties: w, geometry: { type: "Point", coordinates: [w.lon, w.lat] } })) }, {
    pointToLayer: (x, ll) => L.circleMarker(ll, { radius: 6, color: "#1c2227", weight: 1, fillColor: "#999", fillOpacity: 0.95 }),
    onEachFeature: (x, l) => l.bindPopup(() => popupTemperatura(x.properties), { minWidth: 260 }),
  });
  sig.camadas[TG_ID] = camada.addTo(mapa);
  sig.faixas[TG_ID] = { lim: null };
  recolorirFaixas();
  $("mapa-vazio").hidden = true;
  $("tg-mostrar").textContent = "Atualizar";
  $("tg-tirar").hidden = false;
  box.appendChild(legendaFaixas(TG_ID));
  box.appendChild(el("p", "ajuda", `${numero(m.pocos.length, 0)} poço(s) no mapa.${deFora}`));
  const casas = 1, faixa = (b) => (b.p25 === null ? "poucos poços" : `${numero(b.p25, casas)} a ${numero(b.p75, casas)}`);
  const t = tabelaSimples(["Bacia", "Poços", `Mediana (${unidade})`, "Metade entre", "Terreno (°C)"],
    m.bacias.map((b) => [b.bacia, numero(b.n, 0), numero(b.mediana, casas), faixa(b), b.reta ? numero(b.reta.superficie, 1) : "—"]), "tg-bacias");
  const rolo = el("div", "tg-rolo");
  rolo.appendChild(t);
  box.appendChild(rolo);
  marcarOrigens(t, "temperatura", { memorial: { tipo: "temperatura", argumentos: { parametros: tg.params } } });
  box.appendChild(comoLer("O gradiente é quanto a temperatura sobe a cada quilômetro. Ele depende da temperatura do terreno que você informou, " +
    "mais nos poços rasos. A coluna Terreno ajuda a escolher: é a temperatura do terreno que as próprias leituras da bacia apontam, " +
    "numa reta de temperatura por profundidade. Se ela der um valor sem sentido, como 5 ou 45 °C, os poços da bacia não seguem uma " +
    "reta só: não a use. O gradiente escrito no AGP não é usado, porque ele conta desde 0 °F e sai alto demais."));
  const exportar = el("button", "btn secundario pequeno", "Exportar a tabela (CSV)");
  exportar.type = "button";
  exportar.onclick = async () => {
    const r = await chamar(exportar, "temperatura_exportar", tg.params);
    if (r.ok) status(`Temperatura de ${numero(r.pocos, 0)} poço(s) exportada: ${r.arquivo}.`, "ok");
  };
  const linha = el("div", "linha");
  linha.append(exportar, botaoMemorial("temperatura", { parametros: tg.params }));
  box.appendChild(linha);
  status(`Temperatura: ${numero(m.pocos.length, 0)} poço(s) no mapa.`, "ok");
}

function ligarTemperatura() {
  ligar("tg-mostrar", "onclick", mostrarTemperatura);
  ligar("tg-tirar", "onclick", tirarTemperatura);
  ligar("tg-modo", "onchange", () => { $("tg-prof-caixa").hidden = $("tg-modo").value !== "temperatura"; });
}
