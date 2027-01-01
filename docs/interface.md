# Interface: Início, projetos, abas, menus, busca, atalhos e avisos

Desde a 0.57 (Início e projetos: 0.58). Código em `ui/js/interface.js` (menus, diálogo, ajuda, busca, atalhos, avisos), `ui/js/janelas.js` (abas e
layout) e `ui/estilo.css` (seção "interface (0.57)").

## Abas por área (2.4)

Até a 2.3, as abas eram numeradas de 1 a 6, na ordem do trabalho, e o resto ficava num menu **Mais**. Desde a 2.4 não há número nem
Mais: as telas de um mesmo assunto ficam no menu da área.

| Botão da barra | Telas | O que tem |
|---|---|---|
| Início | | projetos e módulos por área |
| Dados ▾ | Acervo | catálogo e levantamento do REATE, busca por tipo, meus arquivos, dados consolidados, banco do projeto, cadastro da ANP, produção da ANP, camadas geográficas |
| | Documentos | ler (imagem e texto lado a lado), buscar, corrigir e ensinar palavras, guardar dados do poço, Leitor de AGP, linhas sísmicas |
| Mapa | | mapa, filtros, ficha do poço, camadas, temperatura, linha sísmica |
| Perfis | | curvas, intervalo-alvo, avaliação, sismograma sintético |
| Geologia e Reservatório ▾ | Correlação | seção estratigráfica |
| | Modelagem | bloco 3D, camadas, falhas, volumetria e exportação para simulador |
| | Rocha geradora | COT e pirólise por formação |
| | CO₂ e hidrogênio | critérios para guardar CO₂ ou hidrogênio em cada formação |
| Viabilidade | | campo × infraestrutura |
| Comunidade | | contribuir, painel, biblioteca (com um ponto azul quando há base nova) |

- **Área** (`.menu-area`, em `ui/index.html`): um botão que abre a lista de telas, cada uma com uma linha que diz o que ela tem. A
  área acende com a tela aberta e escreve o nome dela ("Dados · Acervo"); abaixo de 1.320 px o nome fica só na dica e no menu
  (`aplicarLayout`, em `janelas.js`). O item da tela aberta leva `aria-current`.
- **Tela nova**: entra na área do assunto. Só vira botão próprio se for um assunto à parte. Também entra em `AREAS_INICIO`
  (`inicio.js`), com o estado dela em `inicio_resumo`.
- **Nos textos**: a tela vai pelo nome, sem número ("em Acervo › Levantamento"). A ajuda usa o caminho inteiro
  ("**Dados** › **Acervo**").
- **Nos testes de interface**: `clicar_aba` (`tests/interface_util.py`) abre o menu da área antes de clicar.

Por dentro, Correlação e Modelagem continuam sendo a mesma aba (`interp`, com `ui.subInterp`): a divisão da janela, as janelas
destacadas e as preferências não mudaram. Cada botão do topo tem `data-sub-interp` e só fica marcado com a sua sub-aba.

As subabas do Acervo e da Comunidade ficam no topo da área principal. Quando a subaba do Acervo não tem nada na lateral, a lateral
some (classe `sem-lateral`).

## Barra do alto

- **Nome do projeto** (a pasta): leva ao Início.
- **Buscar poço** (Ctrl+K): nome em qualquer grafia — `7-GMR-0013`, `gmr13`, nome do operador, apelido. Procura no cadastro da
  ANP, nos apelidos e nas pastas do REATE fora do cadastro (`motor/pocos.py`, `buscar`; API `buscar_pocos`). Enter abre a ficha.
- **⋯**: Dividir a janela, Abrir em janela.
- **Pastas** (o que você baixou e o que o SIAPP gravou; ganha um ponto quando sai algo novo), **Ajuda** e **Configurações**.
- Cabe numa linha até 1.180 px de largura: primeiro somem os rótulos dos botões, depois a tecla da busca e o nome "SIAPP".

Menu **Ajuda**: Como usar o SIAPP (1.2), Guia do REATE (saiu do Início), Limites e confiabilidade (idem), Atalhos de
teclado, Diagnóstico, Novidades, Sobre (com a versão, que saiu da barra) e Apoie o projeto.

## Atalhos de teclado

| Ação | Padrão |
|---|---|
| Buscar poço | Ctrl+K |
| Início | Ctrl+0 |
| Acervo, Documentos, Perfis, Mapa, Correlação e Modelagem | Ctrl+1 … Ctrl+6, nessa ordem |
| Ação principal da tela (Conectar, Processar, Calcular, Montar…) | Ctrl+Enter |
| Pastas | Ctrl+E |
| Configurações | Ctrl+, |
| Menu Ajuda | F1 |
| Recolher ou abrir a barra lateral | Ctrl+B |
| Buscar no documento (Documentos) | Ctrl+F |
| Página anterior e próxima (Documentos, página aberta) | ← → |
| Próximo e anterior achado da busca (fixo) | F3, Shift+F3 |
| Fechar janela, menu ou painel (fixo) | Esc |

Ajuda › Atalhos de teclado › **Alterar**: aperte a nova combinação. Se ela já for de outra ação, as duas trocam. Só o que
mudou fica nas preferências (`"atalhos": {"m3": "Ctrl+Alt+P"}`); **Restaurar os padrões** apaga tudo. Dentro de um campo de
texto, teclas sem Ctrl ou Alt (as setas) ficam com o campo.

## Avisos de primeira vez

Antes de três ações em que o limite muda o que você faz, aparece um aviso curto:

| Ação | Botão | O aviso |
|---|---|---|
| Reconhecer texto (OCR) | `btn-processar` e `btn-ler-pendentes` | OCR acha a página, não fornece números (6 de 18 profundidades erradas num teste real); número só entra transcrito e conferido |
| Calcular a avaliação | `av-calcular` | Rw sem estimativa automática (0,05 é ponto de partida; **Ajudar a escolher o Rw…** abre o gráfico de Pickett); comparar com o referencial teórico e com a operadora; caliper e DRHO ruins ficam marcados |
| Montar o modelo 3D | `bl-montar` | Entre os poços é interpolação; conferir o erro em Validar; com menos de 8 poços a krigagem vira linear |

O aviso do OCR é chamado por `lerDocumentos` (documentos.js), que o junta, quando for o caso, ao de **muitos documentos de uma
vez** (`ocr_muitos`): mais de 50 documentos, sem contar os formulários, ou mais de 500 páginas já contadas. Os dois limites são
uma escolha do SIAPP. Esse segundo aviso aparece sempre, também ao clicar em **Marcar todos**, até ser dispensado.

Aparece uma vez por sessão até você marcar **Não mostrar de novo** (preferência `avisos_vistos`). Para ver de novo, apague a
chave em `preferencias.json`. Os mesmos limites ficam sempre em Ajuda › Limites e confiabilidade.

## Avisos no canto e explicações

- **Erro** aparece também no canto superior direito por 7 s. **Concluído** só aparece lá quando encerra um trabalho de mais de 3 s
  (download, levantamento, OCR…). Clique para fechar. O rodapé e o Histórico continuam com todas as mensagens.
- Textos de ajuda longos da lateral (90 caracteres ou mais, sem botão dentro) ficam atrás de um **?** ao lado do título.
- Estados vazios: uma frase e, quando há, o botão da ação. O resto em **Saiba mais**.
- Correlação (1.8): à vista ficam Poços da seção, Escolher no mapa (minimapa e unidade-alvo), Sugerir cortes alinhados,
  Desenho (título, estilo, ordem, unidades, eixo), o nome com **Montar a seção** (sempre à vista no pé da lateral) e
  Minhas seções. Recolhidos: "Achar poços ao longo de uma linha" e "Mais opções de desenho".
- Bússola (1.8): os mapas Leaflet (aba Mapa e minimapa da Correlação) têm a seta do norte no canto superior direito
  (`adicionarBussola` em `ui/js/mapa.js`); o norte é sempre para cima.

## Início e projetos (0.58)

O Início mostra o **projeto aberto** (nome, bacias, pasta), os **projetos** em cartões e os **módulos** com o estado de cada um.

- **Projeto** é uma pasta com o seu banco (`projeto.sqlite`), arquivos baixados, textos e execuções. O principal continua
  sendo `ambiente_teste\`; os novos ficam em `projetos\<nome>\`, ao lado do SIAPP, fora do git. Uma pasta de projeto
  copiada para `projetos\` aparece sozinha.
- **Cartão**: nome (renomear muda só o nome, não a pasta), bacias, poços levantados, arquivos, documentos e perfis, e um
  minimapa com até 300 poços do projeto. Os números vêm do banco de cada projeto, lido em modo somente leitura
  (`motor/projetos.py`, `resumo`).
- **Novo projeto**: nome e bacias. Depois de criar, o SIAPP oferece abrir.
- **Apagar** (1.8): no cartão de um projeto que não está aberto (o principal não tem). A confirmação mostra o tamanho da
  pasta e o que some (poços, arquivos, transcrições, seções e modelos), com o botão padrão em **Cancelar**; a pasta
  inteira vai para a Lixeira do Windows (`SHFileOperationW` com desfazer e com aviso se for grande demais para a
  Lixeira) e sai da lista de projetos. API `projeto_impacto_apagar` e `projeto_apagar` (`motor/projetos.py`, `apagar`).
- **Cópia de segurança** (2.0): **salvar cópia**, no cartão, grava o projeto num `.zip`. Há dois tipos: **só o meu
  trabalho** (banco, textos lidos, execuções, exportações e camadas importadas por você) e **tudo, com os arquivos
  baixados**. O banco é copiado íntegro mesmo com o projeto aberto, e o SIAPP relê o `.zip` inteiro antes de dar como
  pronto. Preferências e registros de erro não entram (são do computador), nem o índice de busca (o SIAPP refaz).
  Se há camada ou marcação de dado restrito, a janela avisa e só a inclui se você marcar.
  **Restaurar uma cópia de segurança…**, embaixo dos cartões, mostra o que há no arquivo e cria um projeto novo; nunca
  escreve por cima de um que existe. Recusa arquivo que não é cópia do SIAPP, caminho que sai da pasta, banco estragado
  e cópia de versão mais nova. Lógica em `motor/copia.py`; API `projeto_copia_*`.
- **Abrir outro projeto**: com um projeto aberto, o SIAPP fecha e abre de novo já no outro (pelo lançador, quando existe):
  tudo começa limpo, sem dado de um projeto vazando para o outro. Com downloads ou OCR em andamento, recusa e explica.
  O escolhido fica em `projeto_atual` (preferências) e é o que abre da próxima vez.
- **Módulos**: agrupados pelas áreas da barra (2.4). Dados e Geologia e Reservatório têm uma linha por tela; Mapa, Perfis e
  Viabilidade, um cartão cada. Cada tela tem uma ou duas linhas com números do projeto (API `inicio_resumo`) e o botão do próximo passo. O ponto antes da
  linha marca o que está esperando você (documentos sem texto, cadastro da ANP não baixado).

As preferências (cores, atalhos, arranjo, lista de projetos) são do computador, não do projeto: ficam em
`ambiente_teste\preferencias.json` para todos os projetos.

Ajuda › **Novidades desta versão** mostra as três últimas versões do `CHANGELOG.md`.

## Largura da barra lateral (0.59)

Arraste a borda direita de qualquer barra lateral (o cursor vira ↔) para alargar ou estreitar, de 240 a 720 px. Fica
guardado por aba (preferência `larguras`); dois cliques na borda voltam ao padrão.

## Ficha do poço: três níveis (2.1)

1. **O principal** (`destaquesFicha`): resultado, situação, profundidade final, perfuração e tipo, em letra maior. O título traz o código do
   poço e o campo por extenso (`campoPorExtenso`).
2. **O dado**: tabelas com o rótulo claro e o valor em negrito (`linhaFicha`; o que vem entre parênteses sai em letra menor).
3. **A observação**: `notaFicha` (pequena e recuada) e `comoLer` (explicação fechada atrás de um link). Observação nunca vai
   numa linha de tabela nem num título de parte.

As partes são criadas por `secaoFicha` (título e resumo do conteúdo) e, dentro delas, as tabelas por `blocoDp`. Abrir ou fechar
pelo título fica na preferência `ficha_secoes`; ir pela etiqueta do alto abre só daquela vez. Parte sem dados não aparece: o que
falta sai numa linha só (`faltaFicha`).

No cadastro da ANP, 0 em profundidade, mesa ou cota quer dizer "sem o dado" (`medidaCadastro`).

## Cores que mudam no modo escuro (2.1)

Etiqueta ou aviso colorido usa as variáveis `--verde-fundo`, `--verde-letra` e `--verde-linha` (e azul, roxo, rosa, ambar,
laranja, vermelho, cinza), definidas para os dois temas no alto de `ui/estilo.css`. Fundo claro fixo com letra do tema fica
ilegível no escuro. `tests/test_cores.py` confere o contraste (4,5 para 1) nas sete paletas e recusa variável que não existe.

## Ficha do poço em página inteira (0.60)

Na ficha (aba Mapa), **Página inteira** põe a ficha no lugar do mapa, com as seções em colunas de ~460 px; **Ao lado do
mapa** volta à gaveta. A escolha fica nas preferências (`ficha_cheia`). Com a ficha fechada, o mapa aparece sempre.

## Trocar de aba (0.61)

Mostrar uma aba relê os dados só se algo mudou na pasta do projeto desde a última vez (ou depois de 5 minutos). Clicar na
aba que já está à frente, ou **F5** ("Reler a aba", trocável em Ajuda › Atalhos de teclado), relê na hora. Início e Comunidade
relêem sempre.

## Mapa com o cadastro inteiro (0.62)

`pocos_mapa` (motor/pocos.py) devolve só `id, lat, lon, campo, situacao, reate, baixados, fatos, acervo` (e, desde a 1.8,
`comunidade, tipo, situacao_grupo, prof, ano, pronto`), com lat/lon
arredondadas em 5 casas, e `dicionarios` para campo, situação e acervo (a linha leva o número; `linhas_mapa` desfaz no
Python). Na janela, `marcadores` (id → marcador) é reaproveitado entre consultas e trocas de cor ou legenda: só se cria
o que é novo e só se tira o que saiu. Um só ouvinte no `L.featureGroup` abre a ficha; o rótulo é criado no primeiro
`mouseover`. Medição (32 mil poços sintéticos, navegador dos testes): todas as bacias 0,75 s; uma bacia de 12 mil,
0,29 s; trocar a cor, 0,10 s.

## Filtros e cores da aba Mapa (1.8)

Painel de filtros, de cima para baixo: **Buscar**, **Bacia** (todas por padrão; não segue mais a bacia conectada),
**Mostrar** (todos, com pasta no REATE, baixados, destacados: uma opção por vez; "destacados" é o antigo "Só os
destacados", que continua em Destacar poços), **Prontos para** (seção, avaliação, bloco 3D: pode ligar mais de um, e o
critério aparece ao passar o mouse), **Cor dos poços** e **Mais filtros**, recolhido, com o número de filtros em uso
(ambiente, categoria, situação na ANP, no acervo, com a curva, profundidade final de/até, ano de perfuração de/até, com
dados transcritos ou da comunidade). Embaixo, sempre: "N poço(s) no mapa" (os que passam nos filtros e na legenda) e
**Limpar filtros**.

Critérios de "pronto" (coluna `pronto` de `pocos_mapa`, soma de bits): 1 = seção, AGP com pelo menos um topo
(`agp_unidades.topo`); 2 = avaliação, as famílias GR, RHOB, NPHI e RES_PROF no levantamento (`acervo_pocos.familias`);
4 = bloco 3D, AGP com topo e trajetória lida sem erro (`direcionais.dados`). O filtro pede todos os bits ligados.

Modos de cor (`MODOS_COR` em `ui/js/mapa.js`): neutra (sem legenda), pasta no REATE e downloads, levantamento do
acervo, pronto para quê (a melhor tarefa: bloco 3D, seção, avaliação, ainda não), categoria (tipo da ANP: pioneiro
1/4/5/6, estratigráfico 2, extensão 3, desenvolvimento 7, injeção 8, outros), situação na ANP (agrupada no motor em
`GRUPOS_SITUACAO`: produzindo, injetando, fechado, abandonado ou arrasado, outra, sem informação), profundidade final
(sondador, senão medida, senão vertical: até 1.000, 1.000–2.000, 2.000–3.000, mais de 3.000 m) e década de perfuração
(pela data de início: antes de 1970, 1970–1989, 1990–2009, 2010 em diante). A legenda (`#legenda-mapa`) é montada a partir
do modo, com contagem por classe; um clique esconde a classe, dois cliques deixam só ela. Os anéis (dados transcritos,
da comunidade) só são explicados na legenda; o filtro deles foi para "Mais filtros".

## Navegação (0.64)

- **Roda do mouse**: em perfis e mapas, a roda rola a página; o gráfico só a usa depois de clicado (perfil) ou com Ctrl
  (zoom). Assim, rolar a página nunca fica preso num gráfico.
- **Perfis** (`ui/js/perfis.js`): navegador do poço inteiro (`#pf-nav`, miniatura de uma curva com 600 pontos), faixa
  buscada 3× maior que a vista (`pf.buf`; `grafico_perfil` aceita `max_pontos`), altura das trilhas pela janela,
  escala vertical (96 ppp), teclado com o perfil ativo.
- **Caixas que abrem** (`acompanharAbertura`, interface.js): numa coluna que rola, a coluna desce até mostrar a caixa
  inteira, acima do pé fixo, sem passar do título dela. Só vale para a caixa que a pessoa clicou: uma lista redesenhada com as
  caixas já abertas também dispara `toggle`, e a coluna descia sozinha. `desenharDocs` também guarda a rolagem da coluna.
- **Mapas do bloco** (Modelagem › Camadas, `ui/js/bloco_camadas.js`): o SVG do motor é ampliado e arrastado por CSS (sem refazer o desenho); o
  motor manda junto a posição da área do mapa e a grade reduzida (≤ 160 × 160) para a leitura sob o mouse.

## "Ver arquivos" da ficha (0.65)

`mostrarPocoNoCatalogo` (mapa.js) chama `catalogo_abrir_poco` (ponte/catalogo.py) com bacia, categoria, nome e caminho
da pasta (tabela `reate`). A ponte conecta se a bacia não está conectada, lê `catalogo/<bacia>/<categoria>.json` se
existir (senão devolve só este poço, `parcial`), e a janela desenha conexão e lista com as mesmas funções do clique
manual (`desenharConexao`, `desenharListaPocos`, catalogo.js) e abre a gaveta (`explorarPoco`).

## Tito no Início, "Como usar o SIAPP" e doação à vista (1.2)

- **Tito** (nome desde a 2.0; nos arquivos e ids, "mascote"): o guaxinim de capacete, no canto de baixo à direita do Início (`#mascote-ajuda`, fora do fluxo da página;
  o Início ganha espaço embaixo para nada ficar atrás dele). Em janela estreita (até 1.000 px), fica menor e sem o
  balão. Nas outras abas, ele fica no rodapé (seção seguinte).
- **Como usar o SIAPP** (`ui/js/ajuda.js`): clicar no Tito do Início ou em Ajuda › Como usar o SIAPP. Um assunto por
  tela ou etapa do trabalho; cada um com uma pose dele, uma fala curta, os passos e, quando cabe, um botão que fecha a
  ajuda e leva à aba (`trocarAba`). Os rótulos de botão aparecem entre `**` no texto e saem em negrito;
  `tests/test_ajuda.py` confere que cada um existe na tela, então renomear um botão sem atualizar a ajuda quebra o teste.
  "Achar dados no acervo" é
  organizado por objetivo ("Para achar um poço pelo nome", "Para mapear o que existe numa bacia inteira"…), em lista
  sem números; os objetivos vão entre `__` (negrito, mas não são rótulos da tela).
- **Poses** em `ui/img/mascote/` (acenando, apontando, pensando, joinha, lupa, ops e, desde a 2.0, lendo, anotando, caixa, mapa,
  testemunho, bloco, calculadora, comemorando, cafe, espiando e os modelos campo e laboratorio): PNG com fundo transparente, 320 px
  de altura e 256 cores (menos de 27 KB cada). Desenhadas no Masko a partir do mascote do autor, com o S do SIAPP em
  pixel no capacete.
- **Doe**: a xícara à direita dos projetos (`#ini-doe`) abre a mesma tela de Ajuda › Apoie o projeto
  (`abrirDoacao`). Aparece e some junto com o item do menu: só quando `recursos/doacao.json` tem chave Pix ou link.
- **Setas no visor**: com a página em tela cheia, ← → (os mesmos atalhos de "Página anterior/Próxima página") trocam a
  página do visor (`paginaVisor`, visor.js), a não ser que a página ampliada passe da largura da tela: aí as setas rolam.

## Tito nas abas: dicas curtas (2.0)

`ui/js/tito.js`. Quieto, ele espia do rodapé (`#tito`, à esquerda de Histórico) e não cobre nada; falando, fica em pé sobre
o rodapé, com o balão ao lado (`#tito-fala`). No Início não há Tito no rodapé: o do canto dá a dica no próprio lugar.

- **Dicas**: 42, em `DICAS_TITO`, por aba. Cada uma tem `quando` (a situação em que vale), `alvo` (o que **Mostrar onde**
  contorna; sem alvo à vista, o botão some), `tipo` (Próximo passo, Atalho, Confira) e pose. `volta: true` só vale da
  segunda visita à aba em diante. `quando` olha o que a tela já carregou e nunca chama o motor. Rótulos de botão vão entre
  `**`, e `tests/test_tito.py` confere que existem na tela.
- **Quando fala**: `titoConferir` roda depois de cada pedido ao motor, mensagem, clique ou troca de aba. Ele fala sozinho uma
  vez por aba (no Início, uma vez por dica). Depois, dica nova só acende o ponto. Se a situação muda e a dica deixa de valer,
  ele se cala. Não fala sozinho com janela, menu ou visor aberto, com levantamento, leitura, download ou cálculo em
  andamento, com o perfil em tela cheia, durante o desenho da linha no mapa nem com o cursor num campo de texto.
- **Sem dica para a situação**, o clique diz isso e oferece o passo a passo da aba (`abrirComoUsar`).
- **Preferências** (`tito`): `modo` (`primeira`, o padrão; `clique`; `esconder`), `abas` em que já falou e `dicas` já vistas. Cada
  janela grava só o que mostrou, e o motor soma. Mudar o modo avisa as outras janelas.
- **Testes de interface**: o arranjo de teste usa `clique`, para o balão não cobrir botões; `tests/test_tito.py` liga a fala.

## Tela "Apoie o SIAPP" (1.3)

`ui/js/apoio.js`, aberta por Ajuda › Apoie o projeto, pela xícara "Doe" do Início e pelo botão do "Sobre". Tudo o que
ela mostra vem de `recursos/doacao.json` (lido por `motor/doacao.py`); sem chave Pix nem link, a tela fica escondida.

- **Abertura**: o Tito acenando, a fala (`texto`) e, logo abaixo, "Doar é opcional: o SIAPP é gratuito e continua
  igual para todos".
- **Quem faz o SIAPP** (`sobre`, uma lista de parágrafos) e o link **Fale comigo no LinkedIn** (`linkedin`; só aceita
  `https://www.linkedin.com/in/...`, e sem ele o link não aparece). Sem foto: o Tito representa o autor. Logo abaixo,
  **Trabalhos publicados nos PIBICs** (`publicacoes`: título, evento e link para os anais).
- **Lado direito, em duas abas** ("Com um Pix" e "Sem dinheiro"), para a tela inteira caber sem rolar numa tela de
  notebook (1366 × 768; o teste confere).
- **Com um Pix**: os botões de `valores` (padrão: Um cafezinho R$ 5, Um lanche R$ 15, Uma tarde de código R$ 30) e
  "Outro valor". Cada escolha pede ao motor (`doacao_pix`) o "copia e cola" com o valor (campo 54 do BR Code) e o **QR
  Code** em SVG, feito pelo `segno` (BSD-3-Clause, sem internet). A tela abre sem valor escolhido: o QR e o código são
  os de sempre, e o valor fica para o app do banco.
- **Sem dinheiro**: estrela no GitHub, citar o SIAPP ("Cite this repository"), compartilhar
  correções pela Comunidade (botão que leva à aba), relatar um problema e indicar a um colega.
- Não há mural de apoiadores (talvez no futuro, só com nomes autorizados).

## Tabelas (2.4)

`ui/js/tabelas.js` aplica o modelo único a toda `<table>` que entra na página (um `MutationObserver`). A tela só cria as linhas.

- Com uma linha de `th` em cima, a tabela vira `tab-lista`: título parado no alto, número à direita, ordenação por clique (três ou mais
  linhas) e busca (15 ou mais). Sem ela, vira `tab-pares` (rótulo e valor). O estilo das duas está no fim de `ui/estilo.css`.
- Na `<table>`: `data-tl-ordem="nao"` (a ordem é a leitura), `data-tl-busca="nao"` (a tela já filtra) e `data-tl-chave="x"` (a tela
  redesenha a tabela, e a ordem e a busca da pessoa voltam).
- Na linha: `tl-fixa` (média, total) fica no fim; `tl-junto` acompanha a linha de cima. Na célula, `data-valor` troca o texto na ordenação.
- Uma tabela com botão próprio no título (Banco do projeto, Comparar campos, Rocha geradora) ordena por conta dela, com a classe
  `tl-ordem` para ter as mesmas setas.
- Quem liga a linha da tela a um dado não pode contar pela posição: a pessoa pode ter mudado a ordem. Guarde o índice em `dataset`.

Testes: `tests/test_tabelas.py`.
