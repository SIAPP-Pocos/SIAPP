# Roteiro

Decidido em 16/10/2026: primeiro as **funcionalidades novas**; as melhorias do que já
existe e a validação científica ficam **para o final**.

**1.0 lançada em 16/11/2026** (primeira versão oficial, com instalador). O que ainda está aberto abaixo segue na 2.x.

## Agora — funcionalidades novas

- [x] **Esquema de ferramentas** (0.17): ler os PDFs da pasta "Esquema de Ferramentas",
      reconhecer as ferramentas da coluna e rotular os perfis do poço (passada principal,
      repetida, testador de formação, imagem, RMN…). Ver `docs/ferramentas.md`.
- [x] **Bloco 3D** (0.18): poços e superfícies de topo pelos topos do AGP, dentro do
      contorno dos poços; visor 3D; PNG e CSV. Ver `docs/bloco.md`.
- [x] Bloco 3D, etapa 2 (0.19): trajetória real dos poços desviados (Dados Direcionais);
      pay e indícios ao longo dos poços; HPV/net pay/N/G/φ/Sw sobre o topo (requisito 7.4);
      figura estática no estilo artigo.
- [x] **Bloco fechado** (0.20): o volume do terreno a uma base plana, camadas por espessura,
      corte, seção A–A′, camadas afastadas; figura dos dois modos.
- [x] **Validação cruzada e prognóstico** (0.21): quanto o bloco erra sem cada poço, por
      unidade e por distância; coluna prevista num ponto com incerteza.
- [x] **Saídas do bloco** (0.22): `.DATA`/`.GRDECL` no formato ECLIPSE (grade corner-point,
      uma região por formação, poços com a trajetória), para tNavigator e afins; mapas de topo
      e isópaca (XYZ, GeoTIFF) para o QGIS; volumetria preliminar por formação; modelo `.glb`.
- [x] **Interpolação e escala** (0.23): linear, IDW, spline, krigagem, tendência + krigagem, um método
      por campo, com explicação; bloco fechado topo a topo; mapa de incerteza; comparação dos métodos
      pela validação cruzada (tabela, figura, "usar o melhor"); escala reservatório ou bacia.
- [x] **Dados de fora do REATE** (0.24): produção da ANP por campo (por poço, por zona, sumário do PD,
      polígono); camadas da EPE, ANP e IBGE (gasodutos, campos, blocos…) guardadas em `sig/`; um clique
      monta o bloco de um campo.
- [x] **Camadas no mapa e campo × infraestrutura** (0.25): distâncias do campo ao gasoduto, UPGN, H₂, fonte
      de CO₂; depleção pelo PD.
- [x] **Viabilidade econômica** (0.26): custo do duto pelos PIGs da EPE, capacidade de injeção em três métodos
      (simples/PIBIC, espaço poroso com Bo/Bg, pela molécula CO₂/H₂/CH₄), indicador investimento ÷ capacidade.
- [x] **Viabilidade auditável** (0.27): memória de cálculo de cada execução (entradas com fonte, equação,
      números substituídos, resultado) em JSON e HTML; constantes com padrão e fonte; equações trocáveis por
      alternativas prontas ou por fórmula do usuário.
- [x] **API e densidade do gás das pastas de poço** (0.29): dados transcritos (tipo propriedade_fluido) e leitura
      automática do texto dos documentos dos poços do campo, com a página como fonte.
- [x] Viabilidade — refinamentos (0.52): diâmetro pela vazão, correção do custo pela inflação (IPCA/INCC) e restrições
      ambientais (UCs federais e terras indígenas importadas). Ver `docs/viabilidade.md`. (API e densidade de Guamaré: fora
      do escopo, decisão de 16/11/2026.)
- [x] **Viabilidade refeita** (2.0): tela com o resultado ao lado do mapa, origem de cada número, faixa, avisos do campo e
      só a infraestrutura que existe. Ver `docs/viabilidade.md`.
- [x] **Viabilidade — comparar campos** (2.0): tabela e mapa com todos os campos do país, por distância, custo e indicador.
- [x] **Gasodutos e blocos exploratórios** (0.28): distância de cada bloco exploratório (ou campo) à feição mais
      próxima da camada escolhida e o custo do duto; mapa colorido por distância; CSV com fórmulas e entradas.
- [x] **Bo, Rs e Bg estimados por correlação** (0.28): Standing (pede o API) e Sutton + Papay, com aviso de faixa.
- [x] **Painel de preenchimento e biblioteca de interpretações** (0.35): quanto do acervo está preenchido e
      quem contribuiu; avaliações de formação compartilhadas, comparadas e refeitas com os mesmos parâmetros.
- [x] **Zonas produtoras no bloco 3D** (0.55): topo e base de cada reservatório (canhoneado, teste, análise de perfis, fluido,
      AGP, marcados e a tabela do usuário), vários reservatórios com escolha de quais mostrar, comparação com a tabela feita à mão e
      aviso de OCR por intervalo. Ver `docs/zonas-produtoras.md`.
- [x] **Abrir como um software** (0.47): dois cliques no atalho abrem uma janelinha de carregamento, sem console.
      Ver `docs/lancador.md`.
- [x] **Tela para ver o banco de dados do projeto** (pedido de 01/12/2026): Acervo › Banco do projeto, com indicadores,
      crescimento, quanto veio da comunidade e consulta a cada tabela. Ver `docs/banco-do-projeto.md`.
- [ ] **OCR de formulários** (01/12/2026, proposta em discussão): ler as caixas impressas dos formulários antigos
      (rótulo e valor, tabela de amostras) em vez de juntar tudo o que está na mesma altura da página.

## Em aberto — o que falta (atualizado na 0.60)

- [ ] **Validar no Windows as versões 0.37–0.60** pelo `docs/guia-de-teste.md` (o Ruan testa; o Claude corrige). Depois da
      apresentação (11/11), o foco é melhorar o próprio aplicativo; a validação científica fica para depois.
- [x] **Bloco 9 — petrofísica básica** (0.48): plugs (porosidade, permeabilidade, densidade) e gama do testemunho
      (planilhas `_COREGAMA.xls` / `Petrofisica Basica.xls`; 162 poços). Visto só no 1-ALG-1-RN; ver `docs/petrofisica.md`.
      Comparação plug × perfil feita na 0.50. **Validar em outros poços: fora do escopo** (decisão de 16/11/2026).
- [x] **Dados › Arquivos baixados** (0.54; pedido de 31/10, "achar e abrir o que já existe"): tudo o que foi baixado, de
      qualquer formato (CSV, XLS, ZIP, SEG-Y…), em níveis bacia › poço › pasta, com tipo, formato, tamanho, data, se
      algum leitor leu e onde o dado aparece; botões **Abrir**, **Mostrar na pasta** (Explorer com o arquivo selecionado)
      e **Ver na ficha**; busca e filtro. O usuário não deve precisar fuçar as pastas do projeto. **Mostrar o desenho
      ao Ruan antes de programar.**
- [x] **Bloco 4 — leitura do OCR** (0.53): segunda passada (450 dpi, limiar de Otsu) nas páginas ruins, escolhida pela
      legibilidade. Ver `docs/ocr.md`. Falta medir em mais documentos e tratar tabelas/manuscrito (limites antigos).
- [-] ~~**Viabilidade**: transcrever API e densidade de Guamaré~~: **fora do escopo** (decisão de 16/11/2026).
- [ ] **Pendências que dependem do Ruan**: Rw de referência por formação; conferir os números antigos do
      relatório (LIS convertidos); disponibilidade de RHOB/NPHI/DT pelo levantamento do acervo.
- [ ] **Pendência do Ruan (19/11)**: completar os trabalhos dos PIBICs na tela "Apoie o SIAPP"
      (`recursos/doacao.json` › `publicacoes`: título, evento e link dos anais). Já está o CILAMCE 2024 (Maceió).
      Faltam: MeComPE 2024 (Recife), COBEQ 2025 (dois trabalhos; um com Helem da Costa Mello como primeira autora)
      e Rio Oil & Gas 2026. O Ruan ainda vai descobrir onde estão publicados.

## Melhorias do aplicativo (revisão de 11/11, relatório do Fable)

- [x] **Interface pelo fluxo** (0.57): abas numeradas, busca de poço, atalhos editáveis, menu Ajuda, avisos de primeira vez,
      erros no canto da tela; corrige a aba que não recarregava ao abrir o projeto (E1), as telas na metade da largura
      (E2) e o teste do lançador fora do Windows (E4). Ver `docs/interface.md`.
- [x] **Projetos em pastas e Início com módulos** (0.58); o atalho traz a versão nova do GitHub (`docs/lancador.md`).
- [x] **Modelo 3D em receita, OCR num processo à parte (E3), leituras sem fila, abertura rápida, pedidos pequenos**
      (0.59). Ver `docs/bloco.md`, `docs/ocr.md`.
- [x] **Ficha do poço em página inteira; limpeza do código** (funções sem uso, "tirar acento" num lugar só, atributos da
      API declarados) (0.60).
- [x] Histórico do projeto num arquivo de linhas (`historico.jsonl`) em vez de dentro do `siapp.json` (0.60, parte da A15).
- [x] Resumo dos textos e registro de downloads sem regravar o JSON inteiro a cada arquivo (resto da A15) (0.61).
- [x] Recarregar só o que mudou ao trocar de aba (A17) (0.61).
- [x] Medir o mapa com o cadastro inteiro (A25) e deixá-lo leve (0.62): todas as bacias em ~0,75 s.
- [x] Uma tela de fontes e prioridade (topos e zonas) e contagens com o critério ao lado (A12, A13) (0.63).

## Anotado em 16/11/2026 (noite) — juntar na próxima versão, não lançar sozinho

- [x] Documentos: as setas do teclado (← →) não trocam de página quando o PDF está em tela cheia. (1.2)
- [x] Início: doação à vista, num espaço pequeno reservado no canto direito, ao lado dos projetos (xícara de café
      desenhada e a palavra "Doe"). (1.2, junto com o mascote e a ajuda "Como usar o SIAPP")
- [ ] Mascote: dicas curtas e pré-determinadas dentro de cada aba (hoje ele fica só no Início e abre a ajuda geral).
- [ ] Achar o arquivo que acabou de baixar (29/11, anotado para depois). Hoje dá para abrir as pastas pelo botão de
      pasta no topo, mas nada indica isso. Ideias do Ruan: (1) quando um download termina, o botão de pasta ganha um
      sinal de novidade, como uma notificação, até a pessoa abrir; (2) a linha de baixo, que diz a última ação ("Baixado
      tal item…") e mostra o caminho, vira link: clicar nela abre a pasta do arquivo (o Ruan tentou isso por intuição e
      não funcionou); (3) pensar em outras formas de deixar claro onde ficou o que foi baixado (por exemplo, "Abrir a
      pasta" no aviso de download concluído e no histórico).
- [x] Documentos: repensar o desenho do editor de palavra e do Dicionário do projeto (20/11; feito na 1.6: "O SIAPP leu errado" × "A leitura está certa", "Palavras que o SIAPP conhece"). Quem usa não sabe se está
      corrigindo a leitura do OCR ("Corrigir em todos os documentos") ou ensinando uma palavra certa ao SIAPP ("Adicionar
      ao dicionário"), porque os dois botões ficam juntos no mesmo editor. Por enquanto, só a ajuda "Como usar o
      SIAPP" explica a diferença.
- [x] Comunidade fora do menu **Mais** (20/11; feito na 1.3, aba própria no topo): é a parte que o SIAPP mais divulga (a comunidade entre universidades),
      então merece um lugar à vista no topo, como as abas numeradas, em vez de ficar escondida em Mais.
- [x] Comunidade (feito na 1.3, pelo SHA-256 ou pelo caminho no REATE): o dado transcrito que chega por pacote ou pela base não aparece marcado na página quando o documento é
      baixado depois (a busca é pelo caminho local de quem transcreveu; ligar pelo SHA-256 ou pelo caminho no REATE). A
      prévia da importação deve listar os poços e quais arquivos faltam (nada pré-selecionado para baixar).
- [ ] **Assinatura digital (urgente, 18/11):** um usuário com o Controle Inteligente de Aplicativos do Windows 11 não
      consegue abrir o SIAPP (código 4551). Pronto no workflow (SignPath, com aprovação manual; `docs/instalador.md`).
      **A SignPath Foundation recusou em 21/11** (o projeto ainda não tem visibilidade pública suficiente: estrelas,
      forks, colaboradores, citações externas, apoio institucional); dá para pedir de novo depois. **Adiado (decisão de
      21/11).** Caminhos quando for retomar: (1) pedir de novo à Foundation com mais sinais (DOI no Zenodo, página na
      UFAL/NIT, trabalhos publicados, posts e citações); (2) certificado "Open Source Code Signing" da Certum em nuvem
      (SimplySign, pessoa física, cerca de € 49), que exige assinar no computador do Ruan com o código do celular, ou
      seja, um passo manual na montagem; (3) assinatura paga da SignPath. O Artifact Signing da Microsoft não aceita
      pessoa física fora dos EUA e do Canadá. Enquanto isso, o guia do instalador explica como liberar o SIAPP no 4551.
- [ ] Perfis: nomes de topos próximos se sobrepõem na coluna de profundidade (ex.: "Penedo" e "PDO-1" no 3-PIR-13-AL).
- [ ] Modelo 3D, PNG exportado: os rótulos dos eixos ("norte (km)", números) caem por cima da legenda embaixo.
- [ ] Comunidade pelo GitHub, direto do app. Decidido em 21/11: conta do GitHub obrigatória para enviar pelo app (a
      exportação em arquivo continua para quem não tem); no começo só o Ruan aprova; a base sai logo depois de cada aceite.
      - [x] Fase 1 (1.3): puxar e mostrar. O repositório Comunidade publica a base sozinho a cada aceite (com
        `resumo.json`); o SIAPP avisa da base nova (uma vez por dia), mostra quem mandou o quê e marca os poços com dados
        da comunidade no mapa, no catálogo e na ficha.
      - [x] Fase 2 (1.4): enviar pelo app. Aplicativo do GitHub "SIAPP Comunidade" (criado em 22/11, instalado só no
        Comunidade; entrada por código), envio como issue e robô que abre o pull request; "Seus envios" acompanha.

## No final — melhorias do que já existe

- [x] **Procurar por tipo de dado** (0.49): em quais poços há petrofísica, PVT, etc., pelo levantamento; ver no mapa,
      baixar só os arquivos do tipo e exportar CSV. Ver `docs/tipos-de-dado.md`.
- [x] **Download em lote** (0.49 por tipo de dado; 0.51 por seção, campo e mapa): baixar os perfis dos poços de uma seção, de um campo ou do filtro
      do mapa, com uma tabela por poço (nada pré-marcado; atalhos só para marcar) e leitura
      automática ao terminar. Os rótulos de corrida da 0.17 ajudam a escolher (ex.: só a
      perfilagem convencional, passada principal).
- [x] **Seção pelo mapa** (0.34): a linha desenhada no mapa (A, pontos intermediários, B) escolhe os
      poços e abre a seção nessa ordem.
- [x] **Instalador para Windows** (0.67): .exe que roda sem instalar Python, montado e testado pelo GitHub
      (ver `docs/instalador.md`). Falta: assinatura digital do .exe (o Windows avisa "editor desconhecido").
- [x] Estilo clássico da seção (0.68): **cores e padrões de rocha da legenda dos perfis compostos da Petrobras** (95
      litologias, copiadas do vetor do perfil composto do 1-BRSA-1041D-AL). Ver `docs/secao.md`.
- [x] Esquemas: dicionário de ferramentas da **Halliburton** ampliado com esquemas reais (0.63; ver `docs/ferramentas.md`).
- [x] Esquemas: Baker e Weatherford (0.66; 29 esquemas reais, ver `docs/ferramentas.md`).

## No final — validação científica

- [ ] Avaliação de formação contra valores publicados (poço com Rw conhecido).
- [ ] Seções estratigráficas conferidas com a carta estratigráfica e a geologia do campo.
- [ ] Avaliação em lote por formação (tabela poço × formação) — depende do download em lote.
- [ ] Esquemas: conferir uma amostra maior (ex.: 100 esquemas sorteados) contra o PDF.

## No final — por último (decidido em 28/10/2026)

- [ ] **Análise de um perfil no SIAPP × feita à mão**: escolher o poço juntos e comparar os
      resultados da avaliação de formação com a análise manual (validação científica).
- [x] **Revisão guiada da pasta do projeto** (feita em 16/11/2026, 0.68; pedido de 31/10; junto com a análise à mão do 1-BRSA-1304-BA, Recôncavo,
      arenito de 1.679–1.693,5 m, Fm Água Grande): explicar o que é cada pasta, arquivo, extensão e nome, e para que
      serve; **glossário** dos termos da interface e do código (ex.: "árvore"). O resultado também vira
      `docs/estrutura-da-pasta.md`.
- [ ] **Bibliografia de tudo**: métodos (Archie, Larionov, krigagem, RBF de Hardy, Rippa,
      Dubrule, Clark e Evans…), fontes de dados (ANP/REATE, EPE, IBGE) e softwares e
      bibliotecas usados, com as referências completas.

## Antes de divulgar (a 1.0 saiu antes destes, por decisão de 16/11/2026)

- [ ] Conversar com o NIT da UFAL (titularidade, licença, doações, registro no INPI).
- [ ] Termos de uso dos dados da ANP (consulta sobre a base comunitária); DOI (Zenodo); repositórios públicos.
- [ ] Assinatura digital do instalador (o Windows avisa "editor desconhecido").
