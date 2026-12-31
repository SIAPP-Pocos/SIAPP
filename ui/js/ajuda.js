// SIAPP — "Como usar o SIAPP" (1.2): a ajuda do programa, aberta pelo mascote no canto do Início ou por
// Ajuda › Como usar o SIAPP. Um assunto por etapa do trabalho, com o caminho de botões e um atalho para a aba.
//
// Os nomes entre ** ** são os rótulos que aparecem na tela: se um botão mudar de nome, mude aqui também
// (tests/test_ajuda.py confere que cada um existe na tela). Tela que fica dentro de uma área da barra vai com o caminho
// inteiro na primeira vez: **Dados** › **Acervo**.
"use strict";

const COMO_USAR = [
  {
    id: "inicio", titulo: "Primeiros passos", pose: "acenando",
    fala: "Oi! Eu sou o Tito e mostro o caminho. Escolha um assunto ao lado.",
    intro: "O SIAPP busca os dados públicos de poços da ANP (portal REATE) e organiza tudo numa pasta de projeto, no " +
      "seu computador. O caminho mais comum é este:",
    passos: [
      "Em **Início**, abra um projeto ou crie um em **Novo projeto**. Tudo o que você baixar e fizer fica na pasta dele.",
      "Em **Dados** › **Acervo** › **Catálogo do REATE**, escolha a bacia, clique em **Conectar** e escolha uma categoria de poço " +
        "(Categoria-1 a Categoria-7: o número é o primeiro do nome do poço, como 1 = pioneiro e 7 = desenvolvimento).",
      "Abra um poço para ver as pastas e os arquivos dele, marque o que quer e clique em **Baixar selecionados**.",
      "Cada tipo de arquivo tem o seu lugar. Os documentos, em PDF ou em imagem escaneada (relatórios, boletins, " +
        "perfis em papel), abrem em **Dados** › **Documentos**. Os perfis digitais, em DLIS, LIS ou LAS, abrem em **Perfis**. " +
        "Planilhas e outros formatos ficam guardados em **Meus arquivos**, no Acervo.",
      "Em **Mapa**, verifique o posicionamento dos poços no mapa em relação a outros pontos de interesse e abra a " +
        "ficha de cada um.",
      "Com as informações registradas nas etapas anteriores, abra **Geologia e Reservatório**: monte a seção " +
        "estratigráfica em **Correlação** e o bloco 3D em **Modelagem**, compare as formações em **Rocha geradora** e veja quais poderiam guardar gás em **CO₂ e hidrogênio**.",
      "Em **Viabilidade**, meça a distância do campo até a infraestrutura e o custo do duto.",
    ],
    dica: "Na barra do alto, **Dados** e **Geologia e Reservatório** abrem uma lista de telas. Não há ordem obrigatória: vá direto à que quiser.",
    ir: ["Ir ao Catálogo do REATE", "catalogo"],
  },
  {
    id: "acervo", titulo: "Achar dados no acervo", pose: "lupa", porObjetivo: true,   // lista por objetivo, sem ordem
    fala: "Dá para saber o que cada poço tem antes de baixar um único arquivo.",
    intro: "Tudo o que se baixa está em **Dados** › **Acervo**. O caminho depende do que você procura:",
    passos: [
      "__Para achar um poço pelo nome__: clique em **Buscar poço** (Ctrl+K), no alto da tela, e escreva o nome em " +
        "qualquer grafia. O SIAPP abre a ficha do poço no mapa.",
      "__Para ver e baixar os arquivos de um poço__: em **Catálogo do REATE**, escolha a bacia, clique em **Conectar**, " +
        "escolha a categoria de poço e abra o poço. Você vê as pastas, os arquivos e o tamanho de cada um antes de baixar.",
      "__Para mapear o que existe numa bacia inteira__: conecte a bacia em **Catálogo do REATE** e, em " +
        "**Levantamento**, clique em **Ver o que cada poço tem**. O SIAPP lê só o começo de cada arquivo e diz quais " +
        "poços têm perfil digital, só imagem ou nada, e quanto tempo levou.",
      "__Para achar os poços que têm um tipo de dado__ (por exemplo, PVT e perfis digitais juntos): depois do " +
        "levantamento, em **Buscar por tipo**, marque os tipos, escolha **todos os tipos marcados** em " +
        "**Mostrar poços que têm**, escreva o campo, se quiser, e clique em **Procurar**. Nada é baixado para procurar.",
      "__Para achar uma informação dentro dos documentos__ (por exemplo, perda de circulação ou cimentação): baixe os " +
        "documentos do poço e use a busca de **Documentos**.",
      "__Para rever o que já baixou__: **Meus arquivos** lista tudo o que está no projeto, de qualquer formato.",
      "__Para cadastro, produção e mapas da ANP__: use **Cadastro da ANP**, **Produção da ANP** e " +
        "**Camadas geográficas** (baixados uma vez, valem para todos os projetos do computador).",
      "__Para ver tudo de um poço junto, com a fonte de cada dado__: **Dados consolidados**.",
      "__Para ver os números do projeto e consultar ou exportar cada tabela__: **Banco do projeto**.",
    ],
    dica: "Os downloads correm em segundo plano e, se a internet cair, continuam de onde pararam. " +
      "Em quase toda tabela, clique no título de uma coluna para ordenar.",
    ir: ["Ir ao Acervo", "catalogo"],
  },
  {
    id: "documentos", titulo: "Ler documentos", pose: "apontando",
    fala: "O OCR encontra a página. O número, você confere na imagem.",
    intro: "Relatórios, boletins e perfis escaneados abrem em **Dados** › **Documentos**.",
    passos: [
      "Os PDFs e as imagens baixados aparecem separados por **tipo**: formulários da ANP, pasta do poço, esquema de " +
        "ferramentas, perfil composto e gráfico, acompanhamento geológico, rocha e fluidos. Escolha um tipo para ver só os dele.",
      "**Reconhecer texto (OCR)** transforma as páginas escaneadas em texto, para a busca achar palavras dentro delas. Marque os " +
        "documentos ou use **Marcar todos**; o tempo aparece antes de começar. **Ler os pendentes** lê tudo o que falta de uma vez.",
      'Se um arquivo caiu no grupo errado ou em "Outros e não identificados", abra-o e troque o **Tipo**. Ele muda de ' +
        "grupo, mas continua na mesma pasta do projeto.",
      "A opção **Segunda leitura das páginas ruins (mais lento)** vem marcada: as páginas escaneadas que saíram ruins " +
        "são lidas de novo, em resolução maior. A leitura fica melhor, mas essas páginas levam cerca de duas vezes mais " +
        "tempo. Com muitos documentos e pouca pressa de qualidade, desmarque para terminar antes.",
      "Escreva na busca (por exemplo, cimentação ou perda de circulação) e clique em **Buscar**. A busca ignora " +
        "acentos e tolera erros do OCR.",
      "Clique num resultado para abrir a página: a imagem fica à esquerda e o texto à direita, cada lado rolando " +
        "sozinho. **Busca** " +
        "traz a busca de volta por cima da página, e **Ampliar** mostra a página em tela cheia, com zoom.",
      "Clique numa palavra do texto. Se o SIAPP **leu errado**, escreva a forma certa e clique em **Corrigir em todos " +
        "os documentos**: aquela leitura errada é trocada em todos os documentos do projeto (a palavra fica azul).",
      "Se a leitura **está certa** e é um termo do seu trabalho (um nome de formação, uma sigla), clique em " +
        "**Ensinar a palavra ao SIAPP**. Ela vai para **Palavras que o SIAPP conhece**, vira palavra-chave da busca e o SIAPP " +
        "passa a corrigir sozinho leituras parecidas (essas ficam verdes).",
      "Para guardar um número ou nome do poço, abra **Dados do poço** (ao lado do texto), desenhe uma caixa em volta " +
        "do valor, escolha o que é e confira cada dígito na imagem. **Anotação** só guarda o valor; os outros tipos " +
        "dizem em que ferramenta o dado aparece.",
      "Em **Leitor de AGP**, no alto da página, veja os dados gerais do poço publicados pela ANP. Clique num valor para " +
        "saber de onde ele vem, onde é usado e em que linha do arquivo está.",
      "Em **Linhas sísmicas**, escolha a bacia e clique em **Ver os levantamentos** para baixar a sísmica do REATE. Só vem o que " +
        "você escolher, e o tamanho aparece antes.",
    ],
    dica: "Resumindo: corrigir troca o que o OCR leu errado; ensinar diz ao SIAPP que uma palavra certa existe. Se uma " +
      "correção automática (verde) estiver errada, clique nela e use **Desfazer a correção automática**.",
    ir: ["Ir a Documentos", "docs"],
  },
  {
    id: "perfis", titulo: "Perfis e avaliação", pose: "pensando",
    fala: "Escolha as curvas, marque o intervalo e calcule.",
    intro: "Os perfis digitais (DLIS, LIS e LAS) abrem em **Perfis**, já em metros e com as curvas separadas por família.",
    passos: [
      "Em **Arquivos de perfil**, escolha um arquivo baixado.",
      "**Visão padrão** mostra uma curva de cada família. Roda do mouse rola, Ctrl + roda aproxima e arrastar na " +
        "vertical marca um intervalo.",
      "Em **Intervalo-alvo ou topo de formação**, dê um nome, o topo e a base e clique em **Salvar**.",
      "Em **Avaliação de formação no intervalo-alvo**, confira os parâmetros e clique em **Calcular**: argilosidade, " +
        "porosidade, saturação e net pay, com cada parâmetro registrado.",
      "Em **Sismograma sintético**, clique em **Calcular o sismograma** para ver como cada topo apareceria na sísmica. Precisa " +
        "do sônico do poço.",
      "Exporte as curvas marcadas em **LAS** ou **CSV**.",
    ],
    dica: "No gráfico, as linhas verdes tracejadas são os topos de formação do AGP.",
    ir: ["Ir a Perfis", "perfis"],
  },
  {
    id: "pocos", titulo: "Poços no mapa", pose: "apontando",
    fala: "Clique num poço: a ficha junta tudo o que já se sabe dele.",
    intro: "A aba **Mapa** mostra os poços no mapa, com cores pelo que há no acervo.",
    passos: [
      "O mapa usa o cadastro de poços da ANP. Baixe uma vez em **Dados** › **Acervo** › **Cadastro da ANP**, no " +
        "botão **Baixar o cadastro**. Depois disso, ele se atualiza sozinho quando a ANP muda a tabela.",
      "Use os **Filtros** para ver só os poços que interessam.",
      "Clique num poço para abrir a ficha: cadastro, pastas no REATE, arquivos baixados, curvas, AGP e esquemas de " +
        "ferramentas.",
      "Em **Destacar poços**, escreva os nomes para deixá-los maiores e com o nome sempre à vista.",
      "**Desenhar a linha da seção** leva os poços perto da linha para a Correlação.",
    ],
    dica: "Ctrl+K busca um poço pelo nome em qualquer aba.",
    ir: ["Ir ao Mapa", "mapa"],
  },
  {
    id: "geofisica", titulo: "Geofísica", pose: "campo", porObjetivo: true,
    fala: "Sísmica, temperatura, gravimetria e magnetometria: dá para ver tudo junto dos poços.",
    intro: "Os dados de geofísica aparecem na aba **Mapa**, na barra ao lado. O que fazer depende do que você procura:",
    passos: [
      "__Para ver uma linha sísmica__: em **Linha sísmica**, clique em **Escolher no REATE** para achar e baixar uma, ou em " +
        "**Abrir um SEG-Y…** se o arquivo já está no computador. Você vê a seção, a linha no mapa e os poços perto dela.",
      "__Para saber como um topo aparece na sísmica__: em **Perfis**, use o **Sismograma sintético**. Ele é calculado com o " +
        "sônico e a densidade do poço.",
      "__Para ver os topos dos poços em cima da sísmica__: abra a linha, confira o sistema de coordenadas e clique em " +
        "**Pôr no mapa e achar os poços**. Em **Poços na linha**, cada topo aparece no tempo dele. **Tempo de cada poço** diz se esse tempo foi " +
        "medido no poço ou emprestado de um vizinho, e **Ajustar com o sismograma** ajuda a conferir.",
      "__Para saber onde o subsolo é mais quente__: em **Temperatura dos poços**, escolha o gradiente ou a temperatura numa " +
        "profundidade e clique em **Mostrar no mapa**. As leituras vêm dos AGPs que você já leu.",
      "__Para ver a gravimetria__: baixe a do SGB em **Dados** › **Acervo** › **Camadas geográficas** e ligue-a em " +
        "**Camadas no mapa**. Em **Modelagem** › **Camadas**, a caixa **Gravimetria (SGB)** põe as estações por cima do mapa do bloco.",
      "__Para ver a magnetometria__: em **Camadas no mapa**, ligue **Magnetometria aérea, só em cores (SGB)**. Não precisa " +
        "baixar, mas precisa de internet. Compare áreas vizinhas: a figura não traz valores.",
    ],
    dica: "Gravimetria e magnetometria ajudam a ver bordas de bacia e falhas grandes. Não dizem se há petróleo.",
    ir: ["Ir ao Mapa", "mapa"],
  },
  {
    id: "correlacao", titulo: "Montar uma seção", pose: "apontando",
    fala: "Os topos de formação ligam um poço ao outro.",
    intro: "A seção estratigráfica, em **Geologia e Reservatório** › **Correlação**, usa os topos de formação do AGP de cada poço.",
    passos: [
      "Os topos vêm do AGP: leia os AGPs em **Dados** › **Acervo** › **Levantamento**.",
      "Em **Poços da seção**, escreva o nome do poço e clique em **Adicionar** (até 20 poços). Ou, em " +
        "**Achar poços ao longo de uma linha**, escolha os poços das pontas e clique em **Buscar poços na linha**.",
      "Clique em **Montar a seção**. Ela pode ficar em cota ou nivelada num datum.",
      "Exporte a figura em **SVG**, **PNG** (300 ppp) ou **PDF**, e os topos usados em **CSV**.",
    ],
    dica: "O SIAPP avisa quando um topo salta muito entre poços vizinhos: vale conferir no documento.",
    ir: ["Ir a Correlação", "secao"],
  },
  {
    id: "modelo", titulo: "Modelagem", pose: "joinha",
    fala: "Um clique monta o bloco de um campo.",
    intro: "Em **Geologia e Reservatório** › **Modelagem**, os topos de formação viram superfícies e um bloco em três dimensões.",
    passos: [
      "Em **Poços do bloco**, escolha de onde vêm os poços (um campo, em volta de um poço, a bacia toda ou os poços da " +
        "seção) e clique em **Trazer os poços**.",
      "Escolha o método de interpolação. **Qual método usar?** explica cada um, e **Usar o indicado** preenche por você.",
      "No mapa, clique num poço para tirar do bloco ou pôr de volta. Passe o mouse para ver o que ajuda a decidir.",
      "Se uma falha corta a área, abra **Falhas** e clique na linha vermelha do mapa: os passos estão na própria tela. Dá para usar falhas públicas, desenhar ou importar.",
      "Clique em **Montar o bloco**. **Trazer o campo e montar** faz os dois passos de uma vez.",
      "Se algo nos poços pedir decisão (nome repetido, ordem trocada, topo fora do padrão), a checagem aparece antes. " +
        "O que vale para a bacia toda fica na **Ficha da bacia**.",
      "Com o bloco montado, ande pelas telas do alto, em qualquer ordem: **Bloco 3D**, **Camadas** (mapas de forma, reservatório, confiança e " +
        "produção, e os poços lado a lado), **Validar** (quanto o bloco erra) e **Exportar** (figuras, QGIS, simulador, volumetria e modelo 3D).",
      "Em **Camadas**, **O que cada mapa pede** diz o que falta para cada um. No mapa de topo, **Destacar uma cota** mostra a área acima dela.",
      "A **Coluna do bloco**, à esquerda, é a mesma nas quatro telas: a formação que você clica continua escolhida quando troca de tela.",
    ],
    dica: "O bloco é contexto espacial, não resultado: confira com o que se sabe da geologia da área.",
    ir: ["Ir à Modelagem", "bloco"],
  },
  {
    id: "geradora", titulo: "Rocha geradora", pose: "laboratorio",
    fala: "Que formações podem ter gerado petróleo? As amostras ajudam, e quem conclui é você.",
    intro: "A tela **Geologia e Reservatório** › **Rocha geradora** junta as análises de COT e pirólise que a ANP publica no REATE, da bacia inteira, e liga " +
      "cada amostra à formação em que ela está.",
    passos: [
      "Escolha a bacia e clique em **Baixar a geoquímica da bacia**. É rápido, e não precisa baixar os poços antes.",
      "Para saber de que formação é cada amostra, o SIAPP usa os topos dos poços. Se muitas ficarem sem formação, clique em " +
        "**Ler os topos dos poços** e leia os AGPs da bacia no Levantamento.",
      "Em **Comparar as formações**, veja quantas amostras são ricas em matéria orgânica (COT) e quantas já esquentaram (Tmax). " +
        "Clique numa formação para ver as amostras dela por profundidade e o tipo de matéria orgânica.",
      "**Os seus limites**, à esquerda, dizem a partir de que valor uma amostra conta como rica ou já aquecida. Mude-os, ou veja só testemunho, em que a profundidade é certa.",
      "Escolha **A sua conclusão** e clique em **Guardar a conclusão**. Ela aparece no mapa e na ficha dos poços.",
      "**Ver no mapa** colore os poços pela formação. **Ler um poço** mostra as medidas por profundidade, e em **Perfis** elas " +
        "aparecem ao lado das curvas.",
    ],
    dica: "COT baixo em amostra de calha não descarta a formação: a calha mistura rochas de várias profundidades.",
    ir: ["Ir a Rocha geradora", "geradora"],
  },
  {
    id: "armazenamento", titulo: "CO₂ e hidrogênio", pose: "pensando",
    fala: "Que formações poderiam guardar CO₂ ou hidrogênio? Veja o que está a favor e o que ainda falta saber.",
    intro: "A tela **Geologia e Reservatório** › **CO₂ e hidrogênio** junta o que o projeto já leu nos poços e põe cada formação ao lado de limites publicados.",
    passos: [
      "Leia os AGPs da bacia em **Dados** › **Acervo** › **Levantamento**. Eles dão os topos, as rochas, a temperatura e a salinidade.",
      "Escolha a bacia. A tabela conta, em cada formação, quantos critérios estão a favor, quantos pedem atenção e quantos estão sem dado.",
      "Clique numa formação para ver critério por critério, com o valor, de onde ele veio e o limite usado.",
      "Se você tem um valor melhor, abra **Usar os seus valores**. Ele fica marcado como informado por você.",
      "Abra **Ver poço por poço** para conferir de que poços saiu cada número.",
      "**Os limites e de onde vêm**, no fim da tela, mostra a fonte de cada limite e deixa você mudar.",
      "Escolha **A sua conclusão** e clique em **Guardar a conclusão**. Em **Exportar as tabelas (CSV)**, sai tudo com a origem de cada número.",
    ],
    dica: "Muitos critérios sem dado não querem dizer formação ruim. Querem dizer que falta ler ou medir.",
    ir: ["Ir a CO₂ e hidrogênio", "armaz"],
  },
  {
    id: "viabilidade", titulo: "Viabilidade", pose: "pensando",
    fala: "Quão longe o campo está da infraestrutura, e quanto custa o duto?",
    intro: "Em **Viabilidade**, o SIAPP mede o campo contra a infraestrutura. Ele usa as camadas e a " +
      "produção baixadas em **Dados** › **Acervo**.",
    passos: [
      "Em **Um campo**, escreva o campo, escolha o fluido e até onde vai o duto, e clique em **Calcular a viabilidade**. " +
        "O resultado aparece ao lado do mapa: distância, custo do duto, quanto o campo comporta e a faixa em que o número pode variar.",
      "Em **Custo completo**, o SIAPP soma ao duto os poços, a compressão e a operação e mostra quanto custa cada tonelada. " +
        "Embaixo ficam o baixo, o médio, o alto e **O que mais pesa** no resultado.",
      "Se os documentos dos poços do campo já foram lidos, a conta usa as profundidades, as pressões e as temperaturas deles. " +
        "Sem isso, usa valores típicos, marcados como aproximados.",
      "Leia **Antes de confiar** e abra os itens de **De onde vem cada número**: cada valor diz se foi medido, calculado, " +
        "aproximado ou informado por você. O resto se muda em **Ajustes avançados**.",
      "Em **Comparar campos**, veja todos os campos do país numa tabela, do menor custo por unidade de capacidade para o maior. " +
        "Baixe uma vez a produção de todos os campos, filtre por bacia e clique num campo para abrir a conta completa.",
      "Em **Blocos e campos**, **Medir todas** mede todas as áreas de uma vez.",
    ],
    dica: "Antes, baixe as camadas em **Dados** › **Acervo** › **Camadas geográficas**.",
    ir: ["Ir a Viabilidade", "viab"],
  },
  {
    id: "comunidade", titulo: "Compartilhar", pose: "joinha",
    fala: "Sua correção poupa o trabalho do próximo colega.",
    intro: "Na aba **Comunidade**, no topo, suas correções, transcrições e interpretações viram um pacote para compartilhar.",
    passos: [
      "Em **Contribuir**, **Enviar para a comunidade** manda o que você fez para a base, pelo GitHub. Na primeira " +
        "vez, o SIAPP mostra um código: abra o GitHub, cole e autorize. Em **Seus envios** você acompanha a revisão.",
      "Sem conta no GitHub, **Exportar pacote** junta o que você fez num arquivo, para mandar a um mantenedor.",
      "Envie o arquivo para quem quiser. Quem recebe usa **Escolher pacote…** e vê o que entra antes de confirmar. " +
        "Se uma correção do pacote discordar de uma sua, a sua continua valendo.",
      "Quando sai uma base comunitária nova, a aba **Comunidade** ganha um ponto azul e mostra quem mandou o quê. " +
        "**Atualizar pela internet** traz tudo; **Procurar base nova** confere na hora.",
      "Em **Mapa**, o anel azul marca os poços com dados da comunidade. Na ficha, clique na página " +
        "do dado para abrir o documento, se você já o tiver baixado.",
      "**Painel de preenchimento** mostra quanto do acervo já foi preenchido e quem contribuiu. " +
        "**Biblioteca de interpretações** guarda avaliações de perfil para comparar.",
    ],
    dica: "Correções da comunidade nunca apagam o original e podem ser desfeitas.",
    ir: ["Ir a Comunidade", "comunidade"],
  },
  {
    id: "problemas", titulo: "Quando algo dá errado", pose: "ops",
    fala: "Calma, quase sempre tem jeito.",
    intro: "Se algo não saiu como esperado:",
    passos: [
      "As mensagens do programa ficam em **Início** › **Últimas mensagens** (**Ver todas** mostra a sessão inteira).",
      "O portal REATE às vezes fica lento ou fora do ar. Tente de novo mais tarde: os downloads continuam de onde pararam.",
      "**Ajuda** › **Diagnóstico** mostra o estado do programa. **Copiar para enviar** copia tudo para você mandar " +
        "junto com a dúvida.",
      "**Ajuda** › **Limites e confiabilidade** explica o que o OCR consegue e o que não consegue.",
      "**Ajuda** › **Atalhos de teclado** lista e deixa mudar os atalhos.",
      "Muitos problemas já foram corrigidos numa versão nova: **Ajuda** › **Procurar versão nova** confere e, se houver, " +
        "atualiza com um clique, sem perder nada dos projetos.",
    ],
    dica: "Ainda com dúvida? Escreva em github.com/SIAPP-Pocos/SIAPP (Discussions ou Issues).",
    ir: null,
  },
];

// "texto com **rótulo**" → nós de texto e <strong>, sem innerHTML. __destaque__ também sai em negrito, mas não é
// rótulo da tela (o teste não procura): serve para os objetivos ("Para achar um poço…").
function comRotulos(texto) {
  const f = document.createDocumentFragment();
  texto.split(/\*\*(.+?)\*\*|__(.+?)__/).forEach((parte, i) => {
    if (!parte) return;
    const k = i % 3;
    f.appendChild(k === 0 ? document.createTextNode(parte) : el("strong", k === 2 ? "cu-objetivo" : "", parte));
  });
  return f;
}

function paragrafo(classe, texto) {
  const p = el("p", classe);
  p.appendChild(comRotulos(texto));
  return p;
}

function desenharTema(caixa, t) {
  limpar(caixa);
  const cab = el("div", "cu-cab");
  const img = el("img", "cu-masc");
  img.src = `img/mascote/${t.pose}.png`;
  img.alt = "";
  img.dataset.pose = t.pose;
  cab.append(img, el("p", "cu-fala", t.fala));
  caixa.append(cab, el("h3", "cu-titulo", t.titulo), paragrafo("", t.intro));
  const ol = el(t.porObjetivo ? "ul" : "ol", t.porObjetivo ? "cu-passos cu-objetivos" : "cu-passos");
  for (const passo of t.passos) {
    const li = el("li");
    li.appendChild(comRotulos(passo));
    ol.appendChild(li);
  }
  caixa.appendChild(ol);
  if (t.dica) caixa.appendChild(paragrafo("cu-dica", t.dica));
  if (t.ir) {
    const b = el("button", "btn secundario pequeno cu-ir", t.ir[0]);
    b.type = "button";
    b.onclick = () => { fecharDialogo(); trocarAba(t.ir[1]); };
    caixa.appendChild(b);
  }
  caixa.scrollTop = 0;
}

function abrirComoUsar(qual = "inicio") {
  const c = el("div", "cu");
  const nav = el("nav", "cu-temas");
  nav.setAttribute("aria-label", "Assuntos");
  const tema = el("article", "cu-tema");
  tema.id = "cu-tema";
  const escolher = (t) => {
    for (const b of nav.children) b.setAttribute("aria-current", String(b.dataset.tema === t.id));
    desenharTema(tema, t);
  };
  for (const t of COMO_USAR) {
    const b = el("button", "cu-tema-btn", t.titulo);
    b.type = "button";
    b.dataset.tema = t.id;
    b.onclick = () => escolher(t);
    nav.appendChild(b);
  }
  c.append(nav, tema);
  abrirDialogo("Como usar o SIAPP", c, [], "largo como-usar");
  escolher(COMO_USAR.find((t) => t.id === qual) || COMO_USAR[0]);
}
