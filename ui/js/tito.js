// SIAPP — Tito, o guaxinim que mora no rodapé (2.0): dicas curtas em cada aba, conforme a situação dela.
//
// Fala sozinho uma vez em cada aba; depois, só quando a pessoa clica nele. Se a situação mudar, ganha um ponto. Não fala
// com janela aberta nem durante cálculo, leitura ou download. No Início, quem fala é o Tito grande do canto, uma vez por
// dica; o clique nele continua abrindo "Como usar o SIAPP" (ajuda.js).
//
// O que já foi dito fica nas preferências (chave "tito"), então vale para todas as janelas. Os nomes entre ** ** são
// rótulos da tela: se um botão mudar de nome, mude aqui também (tests/test_tito.py confere).
"use strict";

const tito = { vista: "", voltou: false, falando: false, lista: [], atual: 0, alvo: null, espera: null };

const naTela = (...candidatos) => candidatos.map((c) => document.querySelector(c)).find((e) => visivel(e)) || null;
const pocosComPerfil = () => new Set([...document.querySelectorAll("#lista-perfis > li")].map((li) => li.dataset.poco).filter(Boolean));
const paginaNaTela = () => Boolean(paginaAtual) && visivel($("painel-pagina"));

// aba (a vista) → dicas. `quando`: a situação em que vale (só olha o que já está na tela, não pede nada ao motor);
// `alvo`: o que "Mostrar onde" contorna (o primeiro que estiver à vista); `volta`: só a partir da segunda visita.
const DICAS_TITO = {
  projeto: [
    { id: "inicio-acervo", tipo: "Próximo passo", pose: "acenando",
      texto: "Comece pelo Acervo. Lá você escolhe a bacia e vê o que cada poço tem antes de baixar.",
      quando: () => resumoInicio && !resumoInicio.dados.pocos && !resumoInicio.dados.bacias.length,
      alvo: () => naTela("#ini-modulos [data-modulo='dados'] button") },
    { id: "inicio-busca", tipo: "Atalho", pose: "joinha",
      texto: () => {
        const tecla = teclaDe(ATALHOS.find((a) => a.id === "busca"));
        return `Já sabe o nome do poço? ${tecla ? `Aperte ${mostrarTecla(tecla)} em qualquer aba` : "Clique em **Buscar poço**"} ` +
          "e escreva o nome.";
      },
      quando: () => resumoInicio && resumoInicio.dados.pocos > 0,
      alvo: () => naTela("#btn-busca") },
    { id: "inicio-areas", tipo: "Atalho", pose: "mapa",
      texto: "Acervo e Documentos ficam em **Dados**. Correlação, Modelagem, Rocha geradora e CO₂ e hidrogênio, em **Geologia e Reservatório**.",
      quando: () => resumoInicio && resumoInicio.dados.pocos > 0,
      alvo: () => naTela("#area-dados") },
  ],
  dados: [
    { id: "acervo-conectar", tipo: "Próximo passo", pose: "caixa",
      texto: "Escolha a bacia e clique em **Conectar**. Nada é baixado nessa hora: o SIAPP só lista as pastas de poço.",
      quando: () => !baciaConectada,
      alvo: () => naTela("#btn-conectar", ".sub-btn[data-sub='catalogo']") },
    { id: "acervo-levantar", tipo: "Próximo passo", pose: "apontando",
      texto: "Antes de baixar, faça o **Levantamento**. Ele lê só o começo de cada arquivo e diz quais poços têm perfil digital.",
      quando: () => baciaConectada && !lvAtivo && $("lv-resumo").firstChild && $("lv-acoes").hidden,
      alvo: () => naTela("#lv-iniciar", ".sub-btn[data-sub='levantamento']") },
    { id: "acervo-tipos", tipo: "Atalho", pose: "lupa",
      texto: "Procura PVT e perfil digital no mesmo poço? Depois do levantamento, marque os dois em **Buscar por tipo**.",
      quando: () => !$("lv-acoes").hidden,
      alvo: () => naTela(".sub-btn[data-sub='tipos']") },
  ],
  docs: [
    { id: "docs-ocr", tipo: "Confira", pose: "lendo",
      texto: "O OCR ajuda a achar a página. O número, confira na imagem antes de guardar.",
      quando: () => paginaNaTela() && !$("pg-aviso").hidden,
      alvo: () => naTela("#pg-img") },
    { id: "docs-guardar", tipo: "Próximo passo", pose: "anotando",
      texto: "Achou um número útil? Em **Dados do poço**, desenhe uma caixa em volta dele. O valor fica guardado junto com a página.",
      quando: () => paginaNaTela() && paginaAtual.processado && !tr.fatos.length,
      alvo: () => naTela("#pg-aba-dados") },
    { id: "docs-ensinar", tipo: "Atalho", pose: "joinha",
      texto: "A leitura está certa? Clique na palavra e use **Ensinar a palavra ao SIAPP**. Ele passa a reconhecê-la nos outros documentos.",
      quando: () => paginaNaTela() && !$("pg-erros-box").hidden,
      alvo: () => naTela("#pg-erros-box") },
    { id: "docs-sismica", tipo: "Atalho", pose: "apontando", volta: true,
      texto: "Procura sísmica? Em **Linhas sísmicas**, você escolhe o que baixar do REATE e vê o tamanho antes.",
      quando: () => !paginaNaTela() && !visivel($("rs-listar")) && !$("vista-docs").classList.contains("modo-agp"),
      alvo: () => naTela("#docs-modo-sismica") },
    { id: "docs-sismica-bacia", tipo: "Próximo passo", pose: "lupa",
      texto: "Escolha a bacia e clique em **Ver os levantamentos**. Nada é baixado nessa hora.",
      quando: () => visivel($("rs-listar")) && !rs.levs.length,
      alvo: () => naTela("#rs-listar") },
  ],
  perfis: [
    { id: "perfis-andar", tipo: "Atalho", pose: "apontando",
      texto: "Clique no gráfico e use a roda do mouse para andar. Com Ctrl, a roda aproxima.",
      quando: () => Boolean(pf.inv),
      alvo: () => naTela("#pf-trilhas") },
    { id: "perfis-rw", tipo: "Confira", pose: "laboratorio",
      texto: "O Rw de 0,05 é só ponto de partida. Use um valor publicado para a sua formação.",
      quando: () => pf.inv && av.rwOrigem === "padrao" && $("av-acoes").hidden && pf.fatos.some((f) => f.tipo === "intervalo_alvo"),
      alvo: () => naTela("#av-rw") },
    { id: "perfis-lote", tipo: "Próximo passo", pose: "calculadora",
      texto: "Tem a mesma formação em vários poços? **Avaliar vários poços** calcula todos e junta os resultados numa tabela.",
      quando: () => pocosComPerfil().size > 1,
      alvo: () => naTela("#pf-lote") },
    { id: "perfis-sismograma", tipo: "Atalho", pose: "espiando",
      texto: "Quer saber como os topos apareceriam na sísmica? Este poço tem sônico: use **Calcular o sismograma**.",
      quando: () => Boolean(si.info) && !si.dados && visivel($("si-calcular")),
      alvo: () => naTela("#si-calcular") },
    { id: "perfis-sismograma-densidade", tipo: "Confira", pose: "pensando",
      texto: "Neste sismograma, a densidade foi estimada pelo sônico. Se o poço tiver a curva medida, prefira a medida.",
      quando: () => Boolean(si.dados) && Boolean(si.dados.gardner) && visivel($("si-rho")),
      alvo: () => naTela("#si-rho") },
  ],
  mapa: [
    { id: "pocos-cadastro", tipo: "Próximo passo", pose: "mapa",
      texto: "O mapa precisa do cadastro da ANP. Baixe uma vez, e ele vale para todos os projetos deste computador.",
      quando: () => $("bases-cadastro").textContent === "nunca baixado" && !$("mapa-vazio").hidden,
      alvo: () => naTela("#mapa-vazio .btn") },
    { id: "pocos-ficha", tipo: "Confira", pose: "lupa",
      texto: "Esta ficha junta o que já se sabe do poço. Em **Dados consolidados**, você vê a fonte de cada valor.",
      quando: () => visivel($("ficha")) && $("fi-corpo").firstChild,
      alvo: () => naTela("#fi-consolidado") },
    { id: "pocos-linha", tipo: "Atalho", pose: "campo",
      texto: "Desenhe uma linha no mapa, e os poços perto dela vão para a Correlação.",
      quando: () => $("mapa-vazio").hidden && pocosMapa.length > 0 && !sec.ultima && !(resumoInicio && resumoInicio.secao.ultima),
      alvo: () => naTela("#btn-mapa-linha") },
    { id: "pocos-terreno", tipo: "Confira", pose: "laboratorio",
      texto: "Os 25 °C do terreno são só um valor de partida. Use a média da sua região: ela muda o gradiente.",
      quando: () => Boolean(tg.dados) && $("tg-superficie").value.trim() === "25",
      alvo: () => naTela("#tg-superficie") },
    { id: "pocos-gravimetria", tipo: "Confira", pose: "pensando",
      texto: "A gravimetria mostra onde há rocha mais ou menos densa embaixo. Sozinha, não separa formações nem aponta petróleo.",
      quando: () => Boolean(sig.faixas.sgb_gravimetria),
      alvo: () => naTela(".cm-faixas[data-faixas='sgb_gravimetria']", "#cm-mapa") },
    { id: "pocos-magnetometria", tipo: "Confira", pose: "lupa",
      texto: "Na magnetometria, procure mudanças bruscas de cor e compare vizinhos. A figura não traz valores.",
      quando: () => Boolean(mg.camada),
      alvo: () => naTela("#mg-forca", "#mg-ligar") },
    { id: "pocos-temperatura", tipo: "Atalho", pose: "mapa", volta: true,
      texto: "**Temperatura dos poços** colore o mapa pelo calor do subsolo, com as leituras dos AGPs que você já leu.",
      quando: () => $("mapa-vazio").hidden && pocosMapa.length > 0 && !tg.dados,
      alvo: () => naTela("#tg-mostrar") },
    { id: "pocos-sismica", tipo: "Atalho", pose: "apontando", volta: true,
      texto: "Uma linha sísmica também entra no mapa. Em **Escolher no REATE**, você acha as da sua bacia.",
      quando: () => $("mapa-vazio").hidden && pocosMapa.length > 0 && !ls.info,
      alvo: () => naTela("#ls-reate") },
    { id: "pocos-amarrar", tipo: "Próximo passo", pose: "campo",
      texto: "Com a linha no mapa, abra a seção em **Ver a seção**: os topos dos poços perto dela aparecem em tempo.",
      quando: () => Boolean(ls.info && ls.pocos.length),
      alvo: () => naTela("#ls-ver") },
  ],
  secao: [
    { id: "secao-topos", tipo: "Próximo passo", pose: "campo",
      texto: "A seção usa os topos de formação do AGP. Leia os AGPs no **Levantamento**, em Acervo.",
      quando: () => sec.lidos && !sec.disponiveis.size,
      alvo: () => naTela("#aba-dados", "#area-dados") },
    { id: "secao-saltos", tipo: "Confira", pose: "testemunho",
      texto: "Um topo que salta muito entre poços vizinhos pode estar errado. Confira no documento antes de usar a seção.",
      quando: () => visivel($("sec-painel")),
      alvo: () => naTela("#sec-avisos:not(:empty)", "#sec-figura") },
    { id: "secao-figura", tipo: "Atalho", pose: "joinha", volta: true,
      texto: "A figura vai para um artigo? SVG e PDF continuam nítidos em qualquer tamanho.",
      quando: () => visivel($("sec-painel")),
      alvo: () => naTela("#sec-painel [data-formato='svg']") },
  ],
  bloco: [
    { id: "bloco-campo", tipo: "Próximo passo", pose: "apontando",
      texto: "Escolha um campo e clique em **Trazer o campo e montar**. Um clique faz os dois passos.",
      quando: () => bl.tela === "montar" && !bl.modelo && $("bl-campo").options.length > 0,
      alvo: () => naTela("#bl-montar-campo") },
    { id: "bloco-falhas", tipo: "Confira", pose: "campo",
      texto: "Há falhas mapeadas perto destes poços. Em **Falhas**, marque as que cortam o bloco. Sem nenhuma, as camadas passam lisas.",
      quando: () => bl.tela === "montar" && fa.lista.length > 0 && !falhasEscolhidas().length,
      alvo: () => naTela("#bl-passo-falhas") },
    { id: "bloco-validar", tipo: "Confira", pose: "bloco",
      texto: "Entre os poços, a superfície é interpolação, não dado. Em **Validar**, veja quanto o bloco erra sem cada poço.",
      quando: () => Boolean(bl.modelo),
      alvo: () => naTela("#bl-aba-validar") },
    { id: "bloco-camadas", tipo: "Atalho", pose: "apontando", volta: true,
      texto: "Clique numa formação da coluna e use as setas ↑ e ↓ para passar pelos mapas.",
      quando: () => Boolean(bl.modelo) && bl.tela === "camadas" && bl.vistas.camadas !== "pocos",
      alvo: () => naTela("#bl-unidades") },
    { id: "bloco-gravimetria", tipo: "Atalho", pose: "mapa", volta: true,
      texto: "Ligue **Gravimetria (SGB)** e veja se os altos do topo batem com os valores das estações.",
      quando: () => Boolean(bl.modelo) && bl.tela === "camadas" && !$("bl-m2d-grav").disabled && !$("bl-m2d-grav").checked,
      alvo: () => naTela("#bl-m2d-grav") },
    { id: "bloco-exagero", tipo: "Atalho", pose: "joinha", volta: true,
      texto: "As camadas parecem planas? Aumente o **Exagero vertical**. Ele muda só o desenho, não os valores.",
      quando: () => Boolean(bl.modelo) && bl.tela === "bloco",
      alvo: () => naTela("#bl-exagero") },
  ],
  comunidade: [
    { id: "com-pacote", tipo: "Atalho", pose: "joinha",
      texto: "Sem conta no GitHub? **Exportar pacote** junta o que você fez num arquivo, para mandar a um mantenedor.",
      quando: () => comunidadeLocal && Object.values(comunidadeLocal).some((n) => n > 0),
      alvo: () => naTela("#btn-exportar", ".sub-btn[data-com='contribuir']") },
    { id: "com-base", tipo: "Próximo passo", pose: "comemorando",
      texto: "**Atualizar pela internet** traz para cá as correções e os dados que a comunidade já aceitou.",
      quando: () => novidadeBase && novidadeBase.ha_novidade,
      alvo: () => naTela("#btn-base", ".sub-btn[data-com='contribuir']") },
  ],
  geradora: [
    { id: "geradora-baixar", tipo: "Próximo passo", pose: "apontando",
      texto: "Escolha a bacia e clique em **Baixar a geoquímica da bacia**. É um arquivo pequeno, com todos os poços dela.",
      quando: () => Boolean(rg.info) && !temGeradora(rg.bacia),
      alvo: () => naTela("#rg-baixar") },
    { id: "geradora-topos", tipo: "Próximo passo", pose: "lendo",
      texto: "Muitas amostras ficaram sem formação. **Ler os topos dos poços** leva aos AGPs, que dizem onde cada uma começa.",
      quando: () => Boolean(rg.tabela) && rg.modo === "formacoes" && rg.tabela.sem_topos > rg.tabela.amostras / 2,
      alvo: () => naTela("#rg-fora button") },
    { id: "geradora-corte", tipo: "Confira", pose: "pensando",
      texto: "Passar do limite de Tmax não prova que a rocha gerou. Veja também a profundidade e o tipo de amostra.",
      quando: () => Boolean(rg.tabela) && rg.modo === "formacoes" && visivel($("rg-detalhe")),
      alvo: () => naTela("#rg-cortes") },
    { id: "geradora-poco", tipo: "Atalho", pose: "testemunho", volta: true,
      texto: "Em **Ler um poço**, as medidas aparecem por profundidade, ao lado das formações.",
      quando: () => Boolean(rg.tabela) && rg.modo === "formacoes",
      alvo: () => naTela("#rg-modos [data-rg-modo='poco']") },
  ],
  armaz: [
    { id: "armaz-topos", tipo: "Próximo passo", pose: "apontando",
      texto: "Falta ler os AGPs de uma bacia. **Ir ao Levantamento** leva até lá.",
      quando: () => Boolean(ar.info) && !ar.info.bacias.length,
      alvo: () => naTela("#ar-acervo") },
    { id: "armaz-sem-dado", tipo: "Confira", pose: "pensando",
      texto: "Esta formação tem vários critérios sem dado. Se você conhece algum valor, escreva em **Usar os seus valores**.",
      quando: () => Boolean(ar.formacao) && visivel($("ar-detalhe")) && ar.formacao.usos.co2.sem >= 3 && !Object.keys(ar.formacao.informados).length,
      alvo: () => naTela("#ar-valores summary") },
    { id: "armaz-limites", tipo: "Atalho", pose: "lupa", volta: true,
      texto: "Em **Os limites e de onde vêm** está a fonte de cada limite. Você pode mudar todos.",
      quando: () => Boolean(ar.tabela) && visivel($("ar-corpo")),
      alvo: () => naTela("#ar-limites-caixa summary") },
  ],
  viab: [
    { id: "viab-camadas", tipo: "Próximo passo", pose: "mapa",
      texto: "Baixe antes as **Camadas geográficas**, no Acervo. As distâncias são medidas com elas.",
      quando: () => ext.camadas.length > 0 && !ext.camadas.some((c) => c.baixada && c.fonte !== "Minhas"),
      alvo: () => naTela("#aba-dados", "#area-dados") },
    { id: "viab-faixa", tipo: "Confira", pose: "calculadora",
      texto: "O custo é uma faixa, não um valor exato. Leia **Antes de confiar** antes de usar o número.",
      quando: () => vbEco.av && visivel($("vb-saida")),
      alvo: () => naTela("#vb-antes-de-confiar") },
    { id: "viab-selos", tipo: "Confira", pose: "lupa", volta: true,
      texto: "O selo diz se o número foi calculado, aproximado ou informado por você. A conta fica em **De onde vem cada número**.",
      quando: () => vbEco.av && visivel($("vb-origem-caixa")),
      alvo: () => naTela("#vb-origem-caixa") },
  ],
};
const AJUDA_DA_VISTA = { projeto: "inicio", dados: "acervo", docs: "documentos", perfis: "perfis", mapa: "pocos",
  secao: "correlacao", bloco: "modelo", geradora: "geradora", armaz: "armazenamento", viab: "viabilidade", comunidade: "comunidade" };

// ---------------------------------------------------------------- o que dizer
function titoDicas() {
  if (!projetoAberto) return [];
  return (DICAS_TITO[tito.vista] || []).filter((d) => (!d.volta || tito.voltou) && d.quando());
}

const titoTrabalhando = () => visivel($("dl")) || visivel($("ocr")) || lvAtivo;

// Clicaram nele e a aba não tem dica: diz isso e oferece o passo a passo.
function titoFalaGeral() {
  if (!projetoAberto) return { id: "", tipo: "Próximo passo", pose: "acenando", texto: "Abra um projeto no Início, e eu acompanho você daqui." };
  if (titoTrabalhando()) {
    return { id: "", tipo: "Em andamento", pose: "cafe", passos: true,
             texto: "O trabalho continua em segundo plano. Pode usar o resto do SIAPP enquanto isso." };
  }
  return { id: "", tipo: "Tudo certo", pose: "joinha", passos: true,
           texto: "Não tenho dica nova para agora. Quer rever o passo a passo desta aba?" };
}

// Hora ruim para falar sozinho: janela ou menu aberto, trabalho em andamento, tela cheia, alguém digitando.
function titoNaoInterrompe() {
  if (titoTrabalhando() || document.querySelector(".rodape").classList.contains("trab")) return true;
  if (typeof linhaMapa !== "undefined" && linhaMapa.desenhando) return true;
  if ($("pf-painel").classList.contains("pf-tela-cheia")) return true;
  const foco = document.activeElement;
  if (foco && (foco.tagName === "TEXTAREA" || (foco.tagName === "INPUT" && !["checkbox", "radio", "range", "color"].includes(foco.type)))) return true;
  return [...document.querySelectorAll(".sobrepor, .visor, .popover, .menu-pop")].some((e) => !e.hidden && e.getClientRects().length);
}

// ---------------------------------------------------------------- quando falar
// Chamado depois de cada pedido ao motor, clique ou troca de aba. Espera a tela assentar antes de decidir.
function titoConferir(ms = 700) {
  if (tito.espera) return;
  tito.espera = setTimeout(() => {
    tito.espera = null;
    if (pedidosEmAndamento) titoConferir();
    else titoAvaliar();
  }, ms);
}

function titoAvaliar() {
  if (!prefs || !prefs.tito) return;
  const { modo, abas, dicas } = prefs.tito;
  const vista = vistaAtual();
  if (tito.vista !== vista) {
    titoCalar();
    tito.vista = vista;
    tito.voltou = Boolean(abas[vista]);
  }
  const noInicio = vista === "projeto";
  $("tito").hidden = noInicio || modo === "esconder";
  const lista = titoDicas();
  if (tito.falando) {
    const agora = tito.lista[tito.atual];
    if (modo === "esconder" || (agora.id && !lista.includes(agora))) titoCalar();      // a situação mudou: a dica não vale mais
    else if (agora.id && lista.length !== tito.lista.length) {
      tito.lista = lista;
      tito.atual = lista.indexOf(agora);
      titoDesenhar();
    }
  }
  const nova = lista.some((d) => !dicas[d.id]);
  if (!tito.falando && modo === "primeira" && nova && (noInicio || !abas[vista]) && !titoNaoInterrompe()) {
    titoFalar(noInicio ? lista.filter((d) => !dicas[d.id]) : lista);
    return;
  }
  const ponto = nova && !tito.falando;
  $("tito-ponto").hidden = !ponto;
  $("tito").title = ponto ? "Tito tem uma dica nova" : "Tito: dicas desta aba";
  $("tito").setAttribute("aria-label", $("tito").title);
}

// ---------------------------------------------------------------- falar e calar
function titoFalar(lista) {
  tito.falando = true;
  tito.lista = lista;
  tito.atual = 0;
  $("tito-ponto").hidden = true;
  document.body.classList.add("tito-falando");
  $("tito-fala").hidden = false;
  titoDesenhar();
}

function titoCalar() {
  if (!tito.falando) return;
  const tinhaFoco = $("tito-fala").contains(document.activeElement);
  tito.falando = false;
  titoContornar(null);
  document.body.classList.remove("tito-falando");
  $("tito-fala").hidden = true;
  if (tinhaFoco && visivel($("tito"))) $("tito").focus();
}

function titoDesenhar() {
  const d = tito.lista[tito.atual];
  titoContornar(null);
  $("tito-pose").src = `img/mascote/${d.pose}.png`;
  $("tito-pose").dataset.pose = d.pose;
  $("tito-tipo").textContent = d.tipo;
  $("tito-tipo").dataset.dica = d.id;
  limpar($("tito-texto")).appendChild(comRotulos(typeof d.texto === "function" ? d.texto() : d.texto));
  const n = tito.lista.length;
  $("tito-contador").hidden = n < 2;
  $("tito-n").textContent = `${tito.atual + 1} de ${n}`;
  $("tito-mostrar").hidden = !(d.alvo && d.alvo());
  $("tito-passos").hidden = !d.passos;
  titoTextoModo();
  // a base do balão acompanha a altura do rodapé
  $("tito-fala").style.setProperty("--tito-base", `${Math.round(innerHeight - document.querySelector(".rodape").getBoundingClientRect().top)}px`);
  titoLembrar();
}

// Guarda que ele já falou nesta aba e que dicas a pessoa já viu (as desta conversa inteira).
function titoLembrar() {
  const { abas, dicas } = prefs.tito;
  const novas = tito.lista.filter((d) => d.id && !dicas[d.id]).map((d) => [d.id, true]);
  const aba = tito.lista[0].id && !abas[tito.vista] ? { [tito.vista]: true } : {};
  if (!novas.length && !Object.keys(aba).length) return;
  Object.assign(dicas, Object.fromEntries(novas));
  Object.assign(abas, aba);
  guardarPreferencias({ tito: { abas: aba, dicas: Object.fromEntries(novas) } });
}

function titoContornar(alvo) {
  if (tito.alvo) tito.alvo.classList.remove("tito-alvo");
  tito.alvo = alvo;
  $("tito-mostrar").textContent = alvo ? "Esconder" : "Mostrar onde";
  if (!alvo) return;
  alvo.classList.add("tito-alvo");
  alvo.scrollIntoView({ block: "nearest", inline: "nearest" });
}

function titoTextoModo() {
  $("tito-modo").textContent = prefs.tito.modo === "primeira" ? "Só falar quando eu clicar" : "Voltar a falar sozinho";
}

async function mudarModoTito(modo) {
  prefs.tito.modo = modo;
  if (tito.falando) titoTextoModo();
  await guardarPreferencias({ tito: { modo } });      // o motor avisa as outras janelas
  titoConferir(0);
}

function ligarTito() {
  ligar("tito", "onclick", () => {
    titoAvaliar();
    if (tito.falando) return;
    const lista = titoDicas();
    titoFalar(lista.length ? lista : [titoFalaGeral()]);
    $("tito-entendi").focus();
  });
  ligar("tito-entendi", "onclick", titoCalar);
  const passar = (k) => () => { tito.atual = (tito.atual + k + tito.lista.length) % tito.lista.length; titoDesenhar(); };
  ligar("tito-ant", "onclick", passar(-1));
  ligar("tito-prox", "onclick", passar(1));
  ligar("tito-mostrar", "onclick", () => { const d = tito.lista[tito.atual]; titoContornar(tito.alvo ? null : d.alvo()); });
  ligar("tito-passos", "onclick", () => { titoCalar(); abrirComoUsar(AJUDA_DA_VISTA[tito.vista]); });
  ligar("tito-modo", "onclick", () => mudarModoTito(prefs.tito.modo === "primeira" ? "clique" : "primeira"));
  ligar("cfg-tito", "onchange", () => mudarModoTito($("cfg-tito").value));
  $("tito-fala").addEventListener("keydown", (e) => {
    if (e.key === "Escape") { e.stopPropagation(); titoCalar(); }
  });
  for (const ev of ["click", "keyup", "focusout"]) document.addEventListener(ev, () => titoConferir());
  titoConferir();
}
