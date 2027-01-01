# Guia de teste

Roteiro para validar o SIAPP no Windows, aba por aba. Marque o que funcionou; se algo
falhar, envie a mensagem da barra inferior **e** o arquivo `ambiente_teste\siapp.log`.

## Como rodar

1. Dê **dois cliques em `SIAPP.lnk`** (ou em `iniciar.bat`; sem janela de prompt desde a 0.47; para ver o console, use
   `SIAPP - diagnóstico.bat`). Na primeira vez (e quando a lista de dependências
   muda, como agora), ele instala o que falta no ambiente `.venv`: `dlisio` e `lasio` são
   novos na 0.9. Leva um ou dois minutos.
   *Se mover a pasta do SIAPP de lugar, apague a `.venv` — ela é recriada sozinha.*
2. A janela abre na aba **Projeto**. Clique em **Abrir o projeto** e confirme a pasta
   `ambiente_teste` (o diálogo já abre nela).

Alternativa pelo terminal: `.venv\Scripts\python.exe siapp.py --debug` (F12 abre o inspetor).

## Em toda versão de teste: segurança

Antes do resto da seção da versão. Leva uns cinco minutos; qualquer "não" é motivo para **não** liberar para todos.

- [ ] Na página da versão (Releases), os arquivos anexados são os de sempre: `SIAPP-X.Y.Z-instalador.exe`,
      `SIAPP-X.Y.Z-codigo-fonte.zip` e `SIAPP-X.Y.Z-componentes.cdx.json`. Nada a mais, nada a menos, e quem
      anexou foi o `github-actions`.
- [ ] Em Actions, o `instalador` desta etiqueta terminou verde, e os workflows `testes`, `segurança` e `codeql` do
      commit da versão também.
- [ ] Em Security, nenhum alerta novo aberto (Dependabot, Code scanning, Secret scanning). Se houver, mande para o
      Claude antes de liberar.
- [ ] Atualizando de dentro do SIAPP (Ajuda › Procurar versão nova), o aviso mostra a versão certa, e o instalador
      baixado roda sem nenhum aviso de erro do SIAPP.
- [ ] As notas da versão (o texto da página) falam só do que mudou para quem usa, sem endereço estranho nem pedido
      de senha.
- [ ] Na Comunidade, a última base (Releases do repositório Comunidade) é a que você espera, e a aba Comunidade do
      SIAPP mostra o mesmo número.

## 0.7 — banco do projeto e comunidade

Na primeira abertura, o SIAPP cria `ambiente_teste\projeto.sqlite`, registra os arquivos que
você já tinha baixado (com SHA-256) e refaz o índice de busca uma vez.

- [ ] **Início**: os números do projeto aparecem (3 arquivos baixados, 2 documentos com texto).
- [ ] **Documentos**: a busca continua achando `barreiras`, `cimento`, `calha`.
- [ ] Corrigir uma palavra (clique nela no texto da página) continua funcionando.
- [ ] **Comunidade**: preencher nome e instituição e **Salvar**.
- [ ] **Exportar pacote**: aparece `contribuicoes\AAAA-MM-DD_nobre_siapp.json`; **Abrir a pasta** abre o Explorer.
- [ ] Exportar de novo com "só o que é novo" marcado: avisa que não há nada novo.
- [ ] **Escolher pacote…** com o arquivo exportado: a prévia mostra autor, itens e o que você já tem.
- [ ] Depois de importar, o pacote aparece em "Pacotes importados"; **Desfazer** remove.
- [ ] **Atualizar pela internet**: enquanto o repositório Comunidade não publicar a base, deve dizer que a base
      ainda não foi publicada (é o comportamento certo).
- [ ] `siapp.log` existe em `ambiente_teste`.

## 0.8 — poços, cadastro da ANP e mapa

- [ ] **Mapa** → **Baixar da ANP**: baixa a Tabela de Poços (~12 MB) e diz quantos poços importou.
      *É o primeiro contato do SIAPP com o site de dados abertos da ANP a partir do seu computador.*
      Se falhar, baixe o CSV pelo navegador em
      [dados abertos da ANP](https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/acervo-de-dados-tecnicos)
      e use **Importar CSV…**.
- [ ] O mapa mostra a bacia Potiguar; os poços que você já listou no Catálogo aparecem em verde-escuro,
      os com arquivos baixados em laranja (1-AURI-12-RN, 3-BRSA-1151-RN, 7-GMR-13-RN).
- [ ] O fundo do mapa carrega (precisa de internet); "Satélite" troca a imagem.
- [ ] Filtrar por nome (`GMR`), campo ou operador; terra/mar; categoria.
- [ ] Clicar num poço abre a **ficha**: cadastro (campo, operador, datas, profundidade, mesa rotativa,
      coordenadas, nº de cadastro), pastas no REATE, arquivos baixados.
- [ ] **Ver arquivos** na ficha leva à árvore do poço na aba Catálogo.
- [ ] Catálogo → conectar Potiguar → Mapa → **Catalogar a bacia conectada**: lista todas as categorias
      (leva alguns minutos na Potiguar: são mais de 7 mil poços só na categoria 7) e marca no mapa.

## 0.9 — perfis

- [ ] **Perfis**: aparece o `1-AURI-12-RN_AIT_P.DLIS`. Clicar: o SIAPP lê o arquivo (10–30 s na
      primeira vez) e mostra **354 curvas, 23,5 a 2.155,2 m**, cadastro ANP 72100021414.
- [ ] O gráfico mostra trilhas de GR/SP/cáliper, resistividades (escala log), densidade/neutrão,
      fotoelétrico e sônico.
- [ ] Roda do mouse rola; Ctrl + roda aproxima; "de/até" + **Ir** vai a um intervalo; **Tudo** volta.
- [ ] Passar o mouse mostra profundidade e valores.
- [ ] Marcar e desmarcar curvas na lista à esquerda muda o gráfico.
- [ ] Arrastar na vertical sobre o gráfico preenche topo e base; dar um nome e **Salvar** — a faixa
      amarela aparece no gráfico e o dado aparece na ficha do poço (Mapa).
- [ ] **LAS** e **CSV** gravam em `ambiente_teste\exportacoes\1-AURI-12-RN\`. Abrir o LAS num
      programa de perfis (ou no Bloco de Notas) e o CSV no Excel.
- [ ] Reabrir o arquivo é instantâneo (cache em `ambiente_teste\pocos\`).

## 0.10 — transcrição assistida

- [ ] **Documentos** → 7GMR_0013 → página 28 (teste de formação).
- [ ] Abrir **Transcrever um dado desta página**, escolher "Teste de formação".
- [ ] Desenhar uma caixa na imagem em volta de `INT.: 590,0-610.5`: o SIAPP mostra o que o OCR leu e
      sugere topo 590,0 e base 610.5 (campos em amarelo = sugestão).
- [ ] **Conferir os números na imagem**, dar um nome e **Salvar**: a caixa fica marcada na imagem
      com o rótulo, e o dado aparece na lista da página.
- [ ] O dado aparece na ficha do 7-GMR-13-RN (Mapa) e entra no próximo **Exportar pacote**.
- [ ] Tentar salvar topo de formação sem profundidade, ou base acima do topo: o SIAPP recusa e explica.

## 0.11 — abrir qualquer arquivo

- [ ] **Documentos**: um PDF ou TIF ainda não processado aparece como "sem texto — clique
      para ver". Clicar abre a página na hora, com o aviso amarelo e o botão
      **Ler este documento**.
- [ ] TIF de várias páginas: **‹ ›** passam as páginas.
- [ ] **Ampliar** (ou duplo clique na imagem): tela cheia. Ctrl + roda aproxima no ponto do
      mouse; arrastar move; **Largura** e **1:1**; **Esc** fecha.
- [ ] Com um perfil escaneado em TIF (pasta de perfis do poço): rolar até o fim no visor —
      as faixas vão aparecendo, sem travar a janela.
- [ ] **Ler este documento**: quando termina, o texto aparece na mesma página.
- [ ] Buscar `barreiras` e abrir o resultado de um TIF já processado: o destaque amarelo
      aparece (antes dava erro).
- [ ] **Catálogo** → abrir um poço: os arquivos baixados têm o botão **Ver** (PDF/TIF),
      **Ver perfil** (DLIS/LAS) ou **Abrir** (outros: abre no programa do Windows).
- [ ] **Mapa** → ficha do poço → **Arquivos baixados**: os mesmos botões.
- [ ] Transcrever num documento ainda não processado: desenhar a caixa avisa que não há
      texto; digitar os valores e salvar funciona.

## 0.12 — levantamento do acervo

Precisa de internet. Comece por uma categoria pequena para ver o tempo.

- [ ] **Mapa → Levantamento do acervo**: bacia **Potiguar**, **Escolher categorias…**, marcar só
      **Cat. 1**, **Levantar**. A barra mostra "1/2 · Listando…" e depois "2/2 · Conferindo
      arquivos pelo conteúdo".
- [ ] No fim: painel com a fração de poços com perfil digital, só imagem e sem perfil, e a
      tabela **O nome engana** (deve aparecer `.tif → LIS`).
- [ ] O mapa troca para **Cor dos poços: levantamento do acervo**; o filtro **No acervo: perfil
      digital** deixa só os verdes.
- [ ] Ficha de um poço levantado: seção **No acervo do REATE** com o formato real de cada arquivo
      (ex.: "LIS em fita" num `.tif`).
- [ ] **Cancelar** no meio e **Levantar** de novo: continua sem reler o que já foi lido.
- [ ] Com **Listar as curvas** marcado (mais lento): a ficha mostra "N curva(s)"; passando o
      mouse, a lista. O filtro **Com a curva: RHOB** funciona.
- [ ] **Exportar CSV** → **Abrir a pasta**: dois CSV que abrem no Excel (`;`).
- [ ] O `5PX__0011__RN_5PX__0011__RN.tif` continua na aba Perfis; um `.tif` LIS baixado também
      vai para Perfis (não para Documentos) e abre o gráfico.
- [ ] Para o artigo: levantar a bacia inteira (sem marcar categorias) e anotar o tempo.

## 0.13 — avaliação de formação

- [ ] **Perfis** → `1-AURI-12-RN_AIT_P.DLIS`. Marque um intervalo-alvo arrastando sobre o gráfico
      (ou digitando topo e base) e **Salvar**: ele aparece em **Avaliação de formação → Intervalos-alvo**.
- [ ] As curvas sugeridas: GR, RHOZ, NPHI, DT, AHT90 (Rt), HCAL, BS, HDRA. Troque uma e volte.
- [ ] Informe um **Rw** (o padrão 0,05 é só ponto de partida) e **Calcular**: tabela com bruto,
      reservatório, net pay, N/G, φ e Sw médios no pay, Vsh, HPV e QC.
- [ ] GR limpo e argila ficam como "auto: …" (estimados); "Estimado automaticamente" explica como.
- [ ] O gráfico ganha as trilhas VSH, PHI, SW e as faixas Reservatório / Net pay / Qualidade.
- [ ] Trocar para **Simandoux**: o Rsh é estimado e o Sw cai em trechos argilosos.
- [ ] Mudar um corte (ex.: φ ≥ 0,12) e calcular de novo: o net pay muda; as duas execuções
      aparecem em **Avaliações anteriores**, e clicar numa volta os parâmetros dela.
- [ ] `ambiente_teste\execucoes\avaliacao_1-AURI-12-RN_….json` tem os parâmetros e o resumo.
- [ ] **Exportar CSV** e **LAS**: arquivos em `exportacoes\1-AURI-12-RN\`.
- [ ] Sem intervalo marcado, **Calcular** explica que precisa de um intervalo-alvo.
- [ ] Repetir no `5PX__0011__RN_5PX__0011__RN.tif` (DLIS de 2020).

## Próxima versão (em preparação) — tela "Apoie o SIAPP"

- [ ] Ajuda › Apoie o projeto (ou a xícara "Doe" do Início): abre com o Tito acenando e a fala dizendo que é opcional.
- [ ] "Quem faz o SIAPP": o seu texto, em parágrafos, os trabalhos dos PIBICs (cada título abre os anais) e o link
      "Fale comigo no LinkedIn" (abre no navegador).
- [ ] Nenhum valor vem escolhido. Clique em "Um lanche": o botão fica marcado e o QR Code e o copia e cola passam a
      ter R$ 15,00. Leia o QR com o app do banco: o valor deve vir preenchido (não precisa concluir o Pix).
- [ ] Digite 7,50 em "Outro valor" › Gerar Pix: o QR passa a ter R$ 7,50.
- [ ] Aba "Sem dinheiro": os links abrem no navegador; "Abrir a Comunidade" fecha a tela e vai à aba.
- [ ] Nada fica cortado: a tela inteira aparece sem rolar, nas duas abas (inclusive no notebook).
- [ ] Como usar o SIAPP › Primeiros passos: as abas aparecem como "1. Acervo", "4. Mapa"…; o passo 4 diz onde abre
      cada tipo de arquivo. "Achar dados no acervo" vem por objetivo ("Para achar um poço pelo nome"…), sem números.
- [ ] Tema escuro: textos, botões e o QR continuam legíveis.

## 2.5.0 — viabilidade completa e reservatórios para CO₂ e hidrogênio

### Análises especiais de testemunho

- [ ] Em Dados › Acervo, **Procurar por tipo de dado**, marque **Petrofísica avançada** e baixe os arquivos de um poço. Na Potiguar, o 7-PTS-5-RN
      serve. Em Sergipe, o 7-CL-44-SE.
- [ ] Abra a ficha do poço, **Formulários da ANP, testes e análises**: aparecem **Permeabilidade relativa** e **Pressão capilar** (e
      **Propriedades elétricas**, no 7-CL-44-SE).
- [ ] No gráfico, passe o mouse nos pontos: o cartão mostra os valores. Troque a amostra na lista.
- [ ] No 7-PTS-5-RN, escolha a amostra de 1.180,58 m que diz "1ª vez na planilha": o aviso explica o que está estranho. A "2ª vez" não tem aviso.
- [ ] Pare o mouse nos títulos das colunas: a explicação ajuda quem não conhece o ensaio?
- [ ] Clique em **Exportar as curvas (CSV)** e abra no Excel: os números vêm certos, um ponto por linha.
- [ ] Em Perfis, **Avaliação de formação**, num poço de Sergipe: abaixo de a, m e n aparece o que o laboratório mediu. Clique em **Usar** e calcule.

### Tela CO₂ e hidrogênio

- [ ] Abra **Geologia e Reservatório** › **CO₂ e hidrogênio**, num projeto com AGPs lidos. Escolha uma bacia que você conhece. Demora quanto para abrir?
- [ ] As formações que você sabe que são reservatório aparecem com espessura parecida com a que você conhece? As de folhelho ficam recolhidas?
- [ ] Clique numa formação e pare o mouse em cada valor: dá para entender de onde ele veio? O selo (Medido, Calculado, Aproximado) faz sentido?
- [ ] Abra **Ver poço por poço** e compare um poço com o AGP dele: topo, metros de reservatório e rocha selante.
- [ ] Abra **Usar os seus valores**, escreva uma porosidade e clique em **Usar estes valores**: o selo muda para "Informado por você" e a capacidade aparece.
- [ ] Em **Os limites e de onde vêm**, mude um limite: a contagem da tabela muda. **Voltar ao publicado** desfaz.
- [ ] Passe o mouse no gráfico: o cartão mostra densidade, pressão e temperatura. A profundidade em que o CO₂ fica denso é razoável?
- [ ] Guarde **A sua conclusão**, abra o **Memorial de cálculo** e **Exporte as tabelas (CSV)**.
- [ ] Os limites publicados são os que você usaria no TCC? Anote os que mudaria.

### Viabilidade: custo completo, faixa e dados dos poços

- [ ] Em **Viabilidade** › **Um campo**, calcule um campo em terra que você conhece e clique em **Custo completo**. A tabela separa duto, poços e
      compressão. Dá para entender sem explicação?
- [ ] Leia **Quanto este número pode mudar** e **O que mais pesa**. O primeiro da lista faz sentido para esse campo?
- [ ] Num campo com documentos já lidos, abra **De onde vem cada número**: a profundidade, a pressão e a temperatura dizem o poço e o documento?
      Confira uma delas no documento.
- [ ] Em **Ajustes avançados** › **Pela molécula**, troque **Usar o que foi lido nos poços** para não e calcule: voltam os valores típicos.
- [ ] Em **Ajustes avançados** › **Custos além do duto**, clique em **Atualizar o câmbio**: aparecem a cotação e a data. Mude os poços novos para 5 e
      calcule: o custo sobe.
- [ ] Calcule um campo no mar: o cartão do duto diz que usou uma referência de duto no mar.
- [ ] Em **Comparar campos**, clique em **Custo completo**. Os campos que a infraestrutura já cruza também têm número?
- [ ] Num campo que você já tinha calculado antes, os valores que você digitou continuam lá?

## 2.4.0 — barra por área, rocha geradora e tabelas

Instale por cima da versão anterior. Precisa de internet. Traz também tudo da 2.3.0, na seção abaixo.

### Barra por área, Início, Ajuda e Tito

- [ ] No alto: Início, Dados, Mapa, Perfis, Geologia e Reservatório, Viabilidade e Comunidade, sem números. Tudo cabe numa linha na sua tela?
- [ ] Clique em **Dados** e em **Geologia e Reservatório**: a lista abre, com uma linha dizendo o que cada tela faz. Esc fecha.
- [ ] Abra a Modelagem: o botão da área acende e mostra "Geologia e Reservatório · Modelagem" (em janela estreita, só acende).
- [ ] Ctrl+1 a Ctrl+6 abrem Acervo, Documentos, Perfis, Mapa, Correlação e Modelagem. Se você tinha trocado algum atalho, ele continua valendo?
- [ ] Divida a janela (menu ⋯) com uma tela de cada área: as duas áreas ficam marcadas.
- [ ] Início › Módulos: os números de cada tela batem com o seu projeto? O botão de cada linha abre a tela certa?
- [ ] Como usar o SIAPP: leia **Primeiros passos** e **Geofísica**. Os caminhos batem com a tela?
- [ ] Clique no Tito no Mapa, em Perfis, em Documentos e na Modelagem. As dicas servem para o que está na tela? **Mostrar onde** aponta o lugar certo?
- [ ] Repita uma volta rápida no tema escuro.

### Tela Rocha geradora

- [ ] Abra **Rocha geradora**, escolha uma bacia que você conhece e clique em **Baixar a geoquímica da bacia**. Baixa em poucos segundos?
- [ ] Sem AGP lido, a tela diz que as amostras ficaram sem formação, e **Ler os topos dos poços** leva ao Levantamento. Leia os AGPs e
      volte: as formações aparecem sem baixar de novo.
- [ ] A tabela diz quantas amostras de cada formação são ricas em matéria orgânica e quantas já esquentaram. Dá para entender sem explicação?
- [ ] Clique no título de uma coluna: ordena do maior para o menor; de novo, inverte; no terceiro clique, volta à ordem das camadas. Ao
      parar o mouse no título, abre a explicação. A busca acha a formação pelo nome.
- [ ] A tabela vai da formação mais nova para a mais antiga. A ordem está certa para a sua bacia?
- [ ] Clique numa geradora conhecida (no Recôncavo, Gomo ou Tauá; no Paraná, Irati; na Potiguar, Pendência). Passe o mouse nos pontos: aparece o poço e os
      valores da amostra. Os gráficos e os textos ajudam
      a chegar ao que já se sabe dela?
- [ ] No Recôncavo, a maioria das amostras da Pojuca aparece em "Já esquentaram", mas a ANP diz que ela está acima da janela de geração.
      A tela deixa claro que esse número sozinho não basta?
- [ ] Em **Os seus limites**, mude o COT e o Tmax: a tabela e os gráficos acompanham. **Voltar aos sugeridos** desfaz.
- [ ] Em Amostras, escolha **Só testemunho**: sobram menos amostras. Volte para calha e testemunho.
- [ ] Escolha **A sua conclusão**, escreva o porquê e guarde. Feche e abra o SIAPP: continua lá.
- [ ] **Ler um poço**: escreva o nome de um poço e passe o mouse no desenho. Os valores batem com a planilha baixada (Acervo › Meus arquivos)?
- [ ] **Memorial de cálculo** abre a conta; **Exportar as tabelas (CSV)** grava duas tabelas que abrem no Excel.

### Topos dos poços em cima da sísmica

Use uma bacia com linha sísmica e AGPs lidos. O Recôncavo e o Paraná têm mais poços com tabela de tempo.

- [ ] Mapa › Linha sísmica: abra uma linha, confira o sistema de coordenadas e clique em **Pôr no mapa e achar os poços**. Aparecem três abas?
- [ ] **Poços na linha**: os topos caem perto de refletores? Linha cheia é tempo medido no poço; tracejada, emprestado de um vizinho.
- [ ] Escolha uma formação em **Topos** e passe o mouse sobre um poço: o cartão mostra a profundidade, o tempo e de onde ele vem.
- [ ] **Tempo de cada poço**: dá para entender de onde veio o tempo de cada um e quanto pode estar errado? Troque o vizinho de um poço e volte à
      primeira aba: os topos dele mudam.
- [ ] **Ajustar com o sismograma**: escolha um poço com sônico já aberto em Perfis. Mova o ajuste, use **Achar o mais parecido** e confira com os olhos.
      Guarde, feche a linha e abra de novo: o ajuste continua.
- [ ] **Salvar a figura** grava a seção com os topos. O memorial de cálculo bate com a tela?
- [ ] Em Perfis, abra um DLIS que antes era recusado por ser medido em tempo (no Recôncavo, o do 1-FBL-1-BA). Ele abre, com um aviso no alto?
- [ ] No tema escuro, as três abas continuam legíveis.

### Tabelas em todas as telas

- [ ] Abra tabelas de telas diferentes (Meus arquivos, ficha do poço, Validar na Modelagem, Comparar campos). O desenho é o mesmo?
- [ ] Clique no título de uma coluna com números: ordena do maior para o menor; de novo, inverte; no terceiro clique, volta como estava.
- [ ] Numa tabela com 15 linhas ou mais, escreva parte de um nome na busca. A contagem ao lado acompanha?
- [ ] Na ficha do poço, a tabela cabe no painel, sem cortar a última coluna?

### No Mapa, na ficha e em Perfis

- [ ] **Ver no mapa**: os poços ganham cor. Troque a medida e o mínimo de amostras por poço. Salve a imagem do mapa: a fonte aparece.
- [ ] Clique num poço colorido e em **Abrir a ficha**: a parte **Geoquímica da rocha** mostra os valores típicos e a sua conclusão.
- [ ] Em Perfis, abra um perfil de um poço com geoquímica: COT, IH e Tmax aparecem à direita das curvas. A caixa acima liga e desliga.
- [ ] No tema escuro, tudo continua legível.
- [ ] Como usar o SIAPP › **Rocha geradora**: os passos bastam para quem nunca usou? O Tito fala na tela nova.

## 2.3.0 — doze mapas novos, sismograma sintético, geofísica no Mapa e poços escolhidos no mapa

Instale por cima da versão anterior. Traz também tudo da 2.2.0, na seção abaixo.

### Doze mapas novos em Camadas

Use um campo em terra com três ou mais poços avaliados em 3 Perfis, se tiver.

- [ ] Modelagem › monte um bloco › Camadas: os botões aparecem em quatro grupos (Forma, Reservatório, Confiança, Produção).
- [ ] Passe por todos. Cada mapa abre em poucos segundos, e o texto ao lado basta para entender o que ele mostra?
- [ ] **O que cada mapa pede**: a coluna "Neste bloco" confere com o que você fez? Clique num nome da lista: o mapa abre.
- [ ] Profundidade: compare com o topo de um poço no AGP, descontando a altura da mesa.
- [ ] Reservatório: o número ao lado do poço é o mesmo da avaliação dele em 3 Perfis. Poço sem avaliação fica em preto. Uma formação
      com um ou dois poços avaliados mostra só os números; uma sem nenhum diz o que fazer.
- [ ] Incerteza: num bloco com krigagem, o mapa aparece; com outro método, a tela explica que falta a krigagem.
- [ ] Erro em cada poço: antes de medir, o botão leva a Validar. Depois de medir, volte: vermelho é "previu alto demais", azul é "baixo
      demais", e a coluna mostra o mesmo valor de Validar.
- [ ] Produção dos poços: baixe a produção do campo no Acervo e volte. Os círculos aparecem sem montar o bloco de novo.
- [ ] Falhas: a que corta o bloco sai cheia, as outras tracejadas. Gravimetria: com a camada baixada, a caixa libera e as estações
      saem com o valor; sem ela, a tela diz onde baixar.
- [ ] Topo › **Destacar uma cota**: arraste a régua e digite uma cota. A área e o número de poços fazem sentido?
- [ ] Comparar dois: ponha Net pay de um lado e Topo do outro. Todos: as miniaturas acompanham o botão escolhido.
- [ ] Salve um dos mapas novos em PDF e em PNG: título, legenda, cores e falhas saem como na tela.
- [ ] Exportar › Mapas para SIG, com a caixa dos outros mapas marcada: abra a inclinação e o net pay no QGIS.

### Sismograma sintético

- [ ] Perfis › abra um arquivo com sônico (DT, DTCO, AC). Abaixo do gráfico, o quadro **Sismograma sintético** já traz a curva de
      sônico. Se a densidade está em outro arquivo do poço, abra os dois: as duas aparecem nas listas.
- [ ] **Calcular o sismograma**: as curvas, a reflexão e o sismograma aparecem lado a lado, com os topos em tracejado verde. Passe
      o mouse: a linha embaixo mostra o tempo, a profundidade e os valores.
- [ ] A tabela diz o reflexo de cada topo (pico ou vale; forte, média ou fraca). Faz sentido com o que você sabe do poço?
- [ ] Mude a frequência de 30 para 60 Hz: os reflexos ficam mais finos e a espessura mínima cai pela metade.
- [ ] No 1-BRSA-1304-BA, se o perfil tiver sônico: a tela diz que o tempo será amarrado à sísmica de poço, e o tempo de cada
      topo bate com o TWT que aparece ao passar o mouse no gráfico de cima.
- [ ] Num poço sem sísmica de poço, um aviso diz que o tempo começa em zero no topo do perfil.
- [ ] **Memorial de cálculo** abre a conta; **Exportar as tabelas (CSV)** grava duas tabelas que abrem no Excel.

### Geofísica no Mapa

- [ ] Mapa › ligue a **Anomalia Bouguer (SGB)** e aproxime de uma bacia em terra: as cinco cores se redistribuem e os números da
      legenda mudam. Arrastar o mapa continua leve?
- [ ] Na legenda, troque para **Brasil inteiro**: as cores voltam à escala do país. Salve uma imagem: as fontes dizem qual escala
      foi usada.
- [ ] Mapa › **Temperatura dos poços** › **Mostrar no mapa**: os poços com temperatura no AGP ganham cor, e a tabela traz um resumo
      por bacia. Demora com muitos AGPs lidos?
- [ ] Os valores fazem sentido? Bacias terrestres costumam ficar entre uns 20 e 40 °C por km.
- [ ] Clique num poço e abra o **Memorial de cálculo**: a conta mostra a temperatura do AGP e a profundidade usada.
- [ ] Mude a temperatura do terreno para a da coluna **Terreno** e atualize. O gradiente muda mais nos poços rasos?
- [ ] Escolha **temperatura numa profundidade**, 1.000 m: some do mapa o poço que não chega lá, e a tela diz quantos são.
- [ ] Mapa › Camadas no mapa › **Magnetometria aérea, só em cores (SGB)**: a figura aparece por cima do mapa, na posição certa (compare a
      costa com o mapa de fundo). Arraste, aproxime e mude a **Força das cores**.
- [ ] Salve uma imagem do mapa com ela ligada: a figura sai na imagem e o SGB aparece nas fontes.
- [ ] Documentos › **Linhas sísmicas**: escolha uma bacia e clique em **Ver os levantamentos**. A lista aparece em alguns segundos, com linhas,
      arquivos e tamanho. Nada é baixado sozinho.
- [ ] Escolha um levantamento 2D pequeno e clique em **Baixar** numa linha. O botão passa por **Na fila** e **Baixando…** e vira **Abrir**.
- [ ] **Baixar os … da lista** pergunta antes, com o total. Cancele.
- [ ] **Ver as linhas no mapa**: as linhas aparecem na bacia certa, em verde, e as já baixadas em laranja. Clique numa, baixe outra e abra a seção.
      **Tirar do mapa** (na lateral, em Linha sísmica) apaga todas.
- [ ] **Ver as já baixadas**: a lista mostra o que está no computador, e **Abrir** funciona. Feche e abra o SIAPP: continuam lá.
- [ ] Mapa › camada **Sísmica 2D** da ANP: clique num levantamento em terra e em **Procurar no REATE**. Ele abre em Documentos? Num do mar, a
      tela diz que o REATE não tem.
- [ ] Mapa › **Linha sísmica** › **Abrir um SEG-Y…**: abra uma linha 2D do seu computador. A seção aparece em poucos segundos.
- [ ] Arraste um retângulo: a seção aproxima, e **Ver tudo** volta. Troque as cores, o ganho e o contraste. **Salvar a figura** grava um
      PNG em `exportacoes\mapas`.
- [ ] Confira o sistema, o fuso e o datum com o **Cabeçalho do arquivo** e clique em **Pôr no mapa e achar os poços**. A linha roxa cai na bacia
      certa? Os poços da lista passam mesmo perto dela?
- [ ] Acervo › Meus arquivos: o **Abrir** de um `.sgy` de sísmica de poço mostra os traços na mesma janela.
- [ ] Baixe a pasta `Sismica de Poco` do **7-CAM-1122-RN** (Potiguar) e abra a ficha dele: não há mais tabela de sísmica de poço, e um aviso
      em vermelho manda usar o relatório da empresa. Se o projeto já tinha essa tabela, ela sumiu ao abrir.
- [ ] No **3-BRSA-1283-AL** (Alagoas), a tabela aparece, com 20 níveis e um aviso sobre a correção até o datum.
- [ ] Acervo › Camadas geográficas › **ANP**: há três camadas novas, **Sísmica 2D**, **Sísmica 3D** e **Magnetometria, gravimetria e
      eletromagnéticos**, sem vir marcadas. Baixe as três. A de 2D baixa uns 90 MB em partes e leva mais meio minuto para preparar.
- [ ] Mapa › Camadas no mapa: ligue a **Sísmica 2D** e aproxime da sua bacia. O mapa continua respondendo ao arrastar? Clique numa linha:
      aparecem o levantamento, a empresa, as datas e se os dados são públicos. As confidenciais têm o traço interrompido.

### Poços e falhas no mapa de Montar

- [ ] Modelagem › Montar: escolha um campo que você conhece. O mapa grande mostra os poços, e o número no alto confere?
- [ ] Passe o mouse em alguns poços. As informações ao lado ajudam a decidir quem fica? Falta alguma que você usaria?
- [ ] Clique num poço: ele fica vazado e o número diminui. Clique de novo, ou em **Desfazer**: ele volta.
- [ ] **Mostrar os vizinhos**: aparecem os poços em volta. Um com topos entra no bloco com um clique; um cinza não entra, e a mensagem diz o que falta.
- [ ] **Confira estes antes de montar**: abra o AGP de um poço da lista. O aviso faz sentido?
- [ ] **Seguir para Falhas**: as linhas aparecem no mesmo mapa. Clique numa: ela fica cheia e a caixa dela é marcada na lista.
- [ ] Digite um rejeito e troque o lado mais alto: o desenho de exemplo acompanha.
- [ ] Tire poços de um lado da falha até sobrarem menos de 3: a lista avisa que são poucos para estimar.
- [ ] Monte o bloco e volte a Montar: os poços e as falhas escolhidos continuam lá.
- [ ] Num bloco da bacia inteira, o mapa continua respondendo ao clique?

## 2.2.0 — falhas públicas, gravimetria e passo a passo das falhas

Instale por cima da 2.1.0. Precisa de internet para baixar as camadas.

- [ ] Acervo › Camadas geográficas: aparece o grupo **SGB**, com três camadas, e **Falhas (IBGE, 1:250.000)** no grupo IBGE. Nenhuma
      delas vem marcada.
- [ ] Baixe as quatro. As falhas do IBGE são as maiores (uns 35 MB). Ao terminar, cada uma mostra a data e o número de feições.
- [ ] Mapa › Camadas no mapa: ligue as falhas do IBGE. O mapa continua respondendo ao arrastar e aproximar? Clique numa linha:
      aparecem o tipo e o traçado.
- [ ] Ligue a gravimetria: os pontos têm cinco cores e a legenda, em mGal, fica embaixo do nome da camada. Salve uma imagem do
      mapa: a legenda da imagem traz as mesmas faixas.
- [ ] Modelagem › Montar › escolha os poços de um campo em terra (por exemplo Buracica, no Recôncavo, ou Canto do Amaro, no
      Potiguar) e abra **Falhas**. Os quatro passos bastam para entender o que fazer, sem ajuda de fora?
- [ ] O mapa ao lado mostra os poços e as linhas. Clique numa linha: ela fica grossa e a caixa dela é marcada na lista.
- [ ] A lista diz quantos poços há de cada lado. Marque uma com 3 ou mais dos dois lados, deixe o rejeito em branco e monte: o
      quadro **Falhas neste bloco** mostra o rejeito estimado ou diz que os poços não mostram deslocamento.
- [ ] **Desenhar no mapa** abre o Mapa já pronto para desenhar a linha. Desenhe, escolha o tipo Falha, volte: ela está na lista.
- [ ] **Importar arquivo seu…** já vem com o tema Falhas e geologia.

## 2.1.0 — ficha do poço, Modelagem em cinco telas, reconhecimento de texto e modo escuro

Instale por cima da 2.0.0. Depois desta seção, siga na 2.0.0 o que ainda não testou: os nomes das telas de lá já são os da 2.1.0.

**Nomes das abas**
- [ ] No alto aparecem **4 Mapa** e **6 Modelagem**. As ajudas, as dicas do Tito e o Ctrl+K falam das abas por esses nomes.

**Ficha do poço, origem dos dados e modo escuro**
- [ ] Mapa › abra a ficha de um poço com AGP e formulários: resultado, situação, profundidade e datas aparecem no alto, sem
      rolar. As outras partes estão fechadas, menos Topos de formação e Produção.
- [ ] O título da ficha traz o código do poço e o nome do campo por extenso ("7-FSR-3D-BA Campo de Fazenda Santa Rosa").
      Num poço sem campo, aparece "Sem campo no cadastro"; passe o mouse para ver por quê.
- [ ] No AGP, passe o mouse em **Fonte** e **Qualidade**, no alto da tabela de unidades: o cartão explica cada uma.
- [ ] Abra **Cadastro ANP** e vá para outro poço: a parte continua aberta. Feche e troque de novo: continua fechada.
- [ ] Clique numa etiqueta do alto (por exemplo, "17 curvas"): a parte abre e a ficha vai até ela.
- [ ] Observações dos formulários estão juntas, em **Observações dos documentos**, separadas dos dados.
- [ ] 7-FSR-3D-BA: não aparece mais "Prof. vertical 0 m".
- [ ] Passe o mouse num topo do AGP: o cartão diz "Interpretado pela operadora". Num teste de formação, "pelo intérprete do teste".
- [ ] Configurações › modo escuro: confira etiquetas e avisos na ficha, no Acervo, em Documentos, em Perfis e na Comunidade.
      Repita com outra paleta.

**Modelagem: as cinco telas** (com uns 10 poços)
- [ ] Sem bloco, só **Montar** está ligada. Traga os poços: eles aparecem no mapa ao lado da receita.
- [ ] Monte o bloco: abre **Bloco 3D**, com a **Coluna do bloco** à esquerda. Clique numa formação: ela fica forte e as outras
      apagadas. Clique de novo para voltar.
- [ ] Vá para **Camadas**, **Validar** e **Exportar** em qualquer ordem: a formação escolhida continua marcada, e cada tela
      volta como você a deixou.
- [ ] Mude o método em **Montar** e volte a Camadas: aparece **Você mudou a receita**. **Montar de novo** refaz o bloco.
- [ ] Abra um bloco em **Blocos anteriores**: as telas passam a mostrar esse bloco, sem o aviso.
- [ ] Camadas › **Um mapa**: troque de formação na coluna e com as setas ↑ e ↓. Dê zoom (Ctrl + roda), arraste e troque de mapa: o
      zoom fica onde estava. Passe o mouse: a coluna mostra a cota e a espessura de todas as formações naquele ponto.
- [ ] Camadas › **Comparar dois**: clique num dos mapas e depois numa formação. Só o mapa com contorno muda. A cruz marca o
      mesmo ponto nos dois.
- [ ] Camadas › **Todos**: clique numa miniatura para abri-la grande. Compare com o que você conhece da área.
- [ ] Camadas › **Poços lado a lado**: ponha e tire poços pelo mapa pequeno. O 9º poço não entra, e uma mensagem explica.
- [ ] Validar: **Quanto erra** mostra o erro de cada formação também na coluna. Em **Um ponto sem poço**, clique no mapa e confira
      a tabela.
- [ ] Exportar: desmarque uma formação na coluna e exporte os **Mapas para SIG**. Ela não sai na pasta. Em **Volumetria**, ela sai
      da tabela e do total.
- [ ] Repita com a janela estreita e no modo escuro. Anote o que ficar apertado ou difícil de ler.
- [ ] Os pontos que não pedem decisão ficam embaixo de **Resumo**.

**Reconhecer texto (OCR)** (2 Documentos)
- [ ] Desça a lateral até o meio e escolha um tipo, filtre, mude o agrupamento e clique em **↻**: a lateral não desce sozinha.
      Feche um poço da lista e clique em **↻**: ele continua fechado.
- [ ] **Pasta do poço** › **Reconhecer texto (OCR)…**: abre uma janela que explica o que é, com nada marcado. Marque uma pasta:
      aparecem as páginas e o tempo. Sem leituras anteriores, o tempo é uma faixa e diz "aproximação"; depois de ler uma
      pasta, usa a velocidade do seu computador.
- [ ] Na mesma janela, filtre um poço e use **Marcar todos**: marca só o que o filtro mostra. Limpe o filtro e use **Marcar
      todos** com mais de 50 pastas: um aviso diz quantas são. **Cancelar** volta para a janela sem perder o que estava marcado.
- [ ] **Ler os N pendentes**: com muitos documentos, o aviso aparece antes. Marque **Não mostrar de novo** e repita (cancele a
      leitura embaixo da tela): o aviso não volta.

**Acervo: opções e Meus arquivos** (1 Acervo)
- [ ] **Cadastro da ANP**, **Produção da ANP** e **Camadas geográficas** são opções da barra, como as outras. A tela de cada uma
      diz, no alto, de quando são os dados neste computador.
- [ ] **Meus arquivos**: os botões de cada linha, até o **Apagar**, aparecem inteiros, também com a janela mais estreita e com
      arquivos de nome comprido.

## 2.0.0 — Viabilidade, Leitor de AGP, Documentos por tipo, mapa, banco do projeto e avaliação de vários poços

A versão junta tudo o que mudou desde a 1.8.0. Comece pelo que mexe em resultados que você já tem: a produção, os topos do
AGP e a viabilidade.

**Viabilidade: antes de começar.** Os botões das seções antigas mudaram: **Medir as distâncias** e **Calcular a
viabilidade** agora são um só. Em Acervo › Camadas geográficas, baixe as camadas da EPE e da ANP e, de novo, a produção do
campo com "todo o histórico". Use pelo menos dois campos de bacias diferentes, um em terra e um no mar.

**Viabilidade: calcular**
- [ ] Mais › Viabilidade › **Um campo**: escreva o campo e clique em **Calcular a viabilidade**. Leva poucos segundos.
- [ ] O resultado aparece no meio e o mapa à direita, com o campo em amarelo e uma linha grossa até o destino.
- [ ] Troque **Até**: resultado e mapa mudam sem calcular de novo. O mesmo ao clicar num nome de **Todas as infraestruturas
      medidas**.
- [ ] Mude o diâmetro: aparece o aviso de que o resultado ficou para trás. Calcule de novo e ele some.
- [ ] Escolha **Espaço poroso** e **Massa do fluido**: ou aparece o número, ou o que falta preencher.
- [ ] Um campo cruzado pelo gasoduto: em vez de zero, a tela diz que não há duto novo a pagar.
- [ ] Feche e abra o SIAPP: os valores que você usou no campo voltam ao escolher o campo.

**Viabilidade: só o que existe**
- [ ] Embaixo da tabela, a tela diz quantos dutos e UPGNs planejados ficaram de fora.
- [ ] Ajustes avançados › Infraestrutura, custo e traçado › **também o planejado e o fora de operação**: calcule e veja se a
      distância diminui em algum campo. No mapa, o que é só plano aparece tracejado e claro.

**Viabilidade: de onde vem cada número**
- [ ] Abra cada item da lista: "De onde vem", "Como foi obtido" e "Onde é usado" fazem sentido para quem não conhece a conta.
- [ ] Digite o custo de referência e o fator de traçado: os itens passam a "Informado por você" e a faixa muda ou some.
- [ ] **O que cada selo quer dizer** explica os selos da lista.
- [ ] **Abrir a memória (HTML)**: a tabela de dados de entrada tem a coluna "Tipo do dado".

**Viabilidade: antes de confiar**
- [ ] Campo raso com CO₂, campo no mar e campo com área protegida dentro: cada um traz o seu aviso.
- [ ] Campo com meses parados: os meses aparecem listados. Confira um deles na produção da ANP.
- [ ] **Restrições ambientais no traçado**: diz também o que há dentro do próprio campo.

**Viabilidade: comparar campos**
- [ ] Na aba **Comparar campos**, clique em **Baixar a produção de todos os campos** (cerca de 75 MB, um ou dois minutos).
      Cancele no meio e baixe de novo: continua de onde parou.
- [ ] Escolha fluido, destino e diâmetro e clique em **Comparar os campos**. A tabela traz os campos de todas as bacias, em
      terra e no mar, e o mapa mostra um ponto colorido para cada um.
- [ ] Filtre por bacia, por terra ou mar e por nome: a tabela, as posições e as cores do mapa acompanham. Clique nos títulos
      das colunas para ordenar.
- [ ] Clique num campo: ele abre em **Um campo** com a mesma distância, o mesmo custo e o mesmo indicador da tabela. Repita
      com um campo de outra bacia.
- [ ] **Espaço poroso** e **Massa do fluido**: digite um **Grau API suposto**, compare de novo e veja que mais campos ganham
      número, com "API suposto" na coluna Atenção.
- [ ] Abra **Quem ficou sem indicador e o que não entrou na conta** e os itens de **De onde vem cada coluna**: dá para entender
      sem conhecer a conta?
- [ ] **CSV dos campos no filtro**: abre no Excel só com os campos do filtro.

**Viabilidade: blocos e campos**
- [ ] Na aba **Blocos e campos**, **Medir todas**: tabela no meio, áreas coloridas no mapa. Voltar a **Um campo** traz de
      volta o resultado do campo.
- [ ] Tema escuro e janela estreita: tudo continua legível; o mapa vai para baixo do resultado.

**Dicas do Tito** (o guaxinim, em todas as abas)

- [ ] Abra um projeto: o Tito do Início fala uma dica no lugar do balão "Dúvidas? Clique em mim.". **Entendi** fecha, e o
      clique nele volta a abrir **Como usar o SIAPP**.
- [ ] Vá a cada aba: na primeira vez, ele sobe do rodapé e fala da situação daquela aba. Volte a ela: ele fica quieto,
      ao lado de **Histórico**.
- [ ] **Mostrar onde** contorna em laranja o botão certo; **Esconder** tira o contorno.
- [ ] Clique no Tito do rodapé: a dica volta. Com mais de uma, as setas trocam ("1 de 2").
- [ ] Em Acervo, conecte uma bacia sem levantamento: aparece um ponto laranja no Tito, sem balão. Clique: ele fala do
      Levantamento.
- [ ] Baixe um arquivo ou leia um documento e troque de aba: ele não fala enquanto o trabalho anda.
- [ ] **Só falar quando eu clicar**: nas abas ainda não visitadas, ele fica quieto. Em Configurações › **Dicas do Tito**, as
      três opções funcionam, também numa aba em janela própria.
- [ ] As dicas ajudam ou atrapalham? Anote as que você mudaria, com a aba.
- [ ] Tema escuro, texto grande e janela estreita: o balão cabe na tela e dá para ler.

**De onde vem cada número** (todas as telas, com poços de mais de uma bacia)
- [ ] 3 Perfis, depois de calcular uma avaliação: pare o mouse no **Net pay** e num valor da tabela. O cartão mostra o
      valor com a unidade, o selo, de onde vem, como foi obtido e onde é usado. Clique: ele fica aberto. Esc fecha.
- [ ] No formulário da avaliação, pare o mouse em **Rw**: com o valor de partida o selo é "Aproximado"; depois de digitar
      outro, "Informado por você".
- [ ] 4 Mapa, ficha de um poço com dados lidos: cadastro, topos, pressões, PVT, geoquímica e produção têm cartão, e os
      textos fazem sentido para quem não conhece a conta.
- [ ] 1 Acervo (levantamento e Banco do projeto), 5 Correlação, 6 Modelagem e Comunidade: os cabeçalhos com pontilhado
      abrem o cartão. Anote qualquer número que não tenha cartão ou cujo texto esteja errado.
- [ ] O cartão não atrapalha a leitura nem o clique nos botões, e some ao rolar a tela.

**Memorial de cálculo**
- [ ] Na avaliação, **Memorial de cálculo**: confira uma conta com a calculadora. Os valores típicos do SIAPP aparecem como
      "Aproximado", e os que você digitou, como "Informado por você".
- [ ] Abra também o memorial da tabela de vários poços, da volumetria, da validação, da seção, da produção, do gradiente de
      pressão, da sísmica de poço e do PVT (os que você tiver).
- [ ] **Salvar e abrir para imprimir**: a página abre no navegador e fica em `exportacoes\memoriais`.
- [ ] Tema escuro e janela estreita: cartão e memorial continuam legíveis.

**Modelagem: ordem das formações** (de preferência Alagoas ou Sergipe, com muitos poços)
- [ ] Abra um bloco que você já tinha e anote a lista de camadas e os volumes. Clique em **Montar de novo** e compare: a
      ordem deve ser a que você conhece da coluna da bacia, com o embasamento por último.
- [ ] Se aparecer o aviso **Ordem das unidades**, ele diz quais formações e quais poços discordam. Abra um desses poços no
      Leitor de AGP e confira os topos.
- [ ] 5 Correlação: monte uma seção com poços rasos e fundos. A legenda segue a mesma ordem.

**Modelagem: checagem antes de montar** (faça em mais de uma bacia; no Potiguar, Canto do Amaro tem casos)
- [ ] Escolha os poços e clique em **Montar o bloco**. Se houver algo para decidir, aparece **Antes de montar o bloco**, com os
      pontos à esquerda e os poços lado a lado à direita. Se não houver, o bloco é montado direto.
- [ ] Abra um ponto de topo **fora do padrão**: o poço está com contorno e os vizinhos ao lado. A diferença dita no texto é a
      que você vê na figura? **Abrir no Leitor de AGP** leva ao arquivo daquele poço.
- [ ] Clique em **Tirar o poço** e depois em **Montar com N poços**: nos avisos do bloco aparece quem ficou fora por sua escolha.
- [ ] Numa formação que **falta** num poço, compare os blocos com **Ela some ali** e com **Só não foi descrita**.
- [ ] Clique em **Montar o bloco** de novo com os mesmos poços: ele não pergunta outra vez. **Checar os poços** reabre a checagem.
- [ ] Anote avisos que não fazem sentido para a geologia da área: servem para ajustar quando o SIAPP avisa.

**Nomes das formações** (num projeto com AGPs já lidos, de preferência de Sergipe ou Alagoas)
- [ ] Abra o projeto: na ficha de um poço, as unidades do AGP aparecem com o nome por extenso, sem refazer o levantamento.
- [ ] No **Leitor de AGP**, clique num topo: o texto diz a sigla que está no arquivo e de onde veio o nome.
- [ ] 5 Correlação e 6 Modelagem: a lista e a legenda usam os mesmos nomes.
- [ ] Em Sergipe ou Alagoas, CSO-3 aparece como **CSO-3**, não como Coqueiro Seco 3: esse nome é só sugestão.
- [ ] 6 Modelagem › **Ficha da bacia** › **Siglas sem nome confirmado**: clique em **Usar** numa sugestão. O nome muda na ficha
      do poço, na correlação e na Modelagem. **Desfazer** devolve a sigla.
- [ ] Escreva um nome seu para uma sigla sem sugestão (FLHCAP, por exemplo) e, em outra, clique em **Manter a sigla**.
- [ ] Em **Trocar o nome de**, troque o nome de uma formação que já tinha nome e desfaça.
- [ ] No **Leitor de AGP**, embaixo das formações, o link abre a ficha da bacia daquele poço.
- [ ] Se puder, levante uma bacia fora do Nordeste (Paraná ou Amazonas): os nomes por extenso e as cores aparecem na correlação.

**Ficha da bacia**
- [ ] 6 Modelagem › **Ficha da bacia**: confira se a coluna está na ordem que você conhece. Troque a bacia no alto.
- [ ] Junte dois nomes: a contagem de poços soma, e aparece **Separar** para desfazer. Monte o bloco: o aviso diz o que foi juntado.
- [ ] Escolha a **formação para nivelar a seção**. Em 5 Correlação, com poços da bacia, ela já vem escolhida ao nivelar.
- [ ] Feche e abra o SIAPP: os ajustes e as anotações continuam lá. Em outro projeto, a ficha começa vazia.

**Modelagem: falhas** (numa área em que você conheça uma falha, com poços dos dois lados)
- [ ] 4 Mapa: desenhe uma linha e escolha o tipo **Falha**. Ou importe um arquivo com o tema **Falhas e geologia**.
- [ ] 6 Modelagem: escolha os poços e abra **Falhas**. A linha aparece na lista, desmarcada. Marque e monte o bloco.
- [ ] No visor, os topos têm um degrau na falha. Em **Falhas neste bloco**, o rejeito e o lado mais alto batem com o que você
      conhece da área? Marque e desmarque **Falhas** para esconder o plano vermelho.
- [ ] Informe um rejeito e o lado mais alto, monte de novo e confira na tabela: **informado por você**.
- [ ] **Validar**: compare o erro do bloco com e sem a falha.
- [ ] Camadas: a falha aparece como uma linha vermelha no mapa.
- [ ] Com uma falha de dado restrito, exportar pede confirmação.

**Modelagem: no mar** (precisa de pelo menos 3 poços de mar com AGP lido)
- [ ] O bloco mostra uma camada azul, **água do mar**, e o topo da rocha é o fundo do mar. Desmarque a camada: a água some.
- [ ] Faça um prognóstico num ponto: aparecem o fundo do mar e a lâmina d'água, e a profundidade conta a partir do fundo.
- [ ] A água não aparece na volumetria nem na lista de formações do simulador.
- [ ] Um bloco em terra não mostra água e tem o mesmo topo de antes.

**Leitor de AGP** (num projeto com o levantamento já feito, com poços de duas bacias)
- [ ] 2 Documentos › **Leitor de AGP**: a lista mostra os poços com AGP. Filtre pelo nome do poço, pelo campo e pela bacia.
- [ ] Escolha um poço: aparecem a mesa rotativa, a profundidade final e a tabela de topos. À esquerda, **O que este AGP
      traz** com a quantidade de cada parte.
- [ ] Clique num topo: à direita aparecem de onde vem, como foi obtido, onde é usado e a linha do arquivo. Clique em **Abrir
      o texto completo** e confira se o número da linha e o valor batem.
- [ ] Num poço direcional, veja o selo **Cota: calculado** (ou, no detalhe, a profundidade vertical ao lado da medida).
- [ ] Em **Testes e amostras**, confira uma salinidade com o texto do arquivo.
- [ ] Na ficha de um poço (4 Mapa), **Ver no Leitor de AGP** abre o mesmo poço aqui.
- [ ] Com o leitor aberto, volte a **PDFs e imagens**, e também abra um PDF pela ficha do poço: o documento aparece.
- [ ] Tema escuro e janela estreita: tudo continua legível.

**AGP: topos, testes e testemunhos** (ficha do poço e 3 Perfis)
- [ ] Abrir um projeto com AGPs já lidos: a tela "Abrindo o projeto" mostra "Relendo os AGPs com o leitor novo", e na
      segunda abertura isso não aparece mais.
- [ ] **1-CF-2-BA**, ficha: o topo da Sergi é 2.962 m; com o mouse parado nele, aparece a vertical no AGP, 2.954,2 m.
- [ ] 3 Perfis, 1-CF-2-BA: a linha da Sergi está em 2.962 m e bate com a mudança no GR.
- [ ] **6-FMT-2-BA**, ficha: o Embasamento continua em 4.326 m, e a cota é −4.032,5 m, "calculada pela trajetória do poço"
      (precisa da trajetória lida no levantamento).
- [ ] **1-FSR-1-BA**, ficha: os testes mostram o fluido recuperado e a salinidade (38.000 mg/L no TFC 01A). Em 3 Perfis, a
      nota perto do Rw mostra as mesmas salinidades.
- [ ] **1-CF-1-BA**, ficha: aparecem 4 testemunhos com as profundidades.
- [ ] Um AGP com seção que o SIAPP não lê mostra "Este AGP também traz, e o SIAPP ainda não lê: …".
- [ ] 5 Correlação com um poço direcional (por exemplo, 1-CON-1-BA): o topo não aparece deslocado do GR.

**Documentos por tipo** (2 Documentos)
- [ ] Aba **Documentos**: os tipos aparecem no alto da lateral, com a quantidade de cada um. Escolher um tipo muda a lista.
- [ ] **Formulários da ANP** › **Ler os pendentes**: termina em segundos, sem o aviso de muitos documentos.
- [ ] **Esquema de ferramentas** › **Ler os pendentes**: abra um esquema lido; as ferramentas reconhecidas aparecem acima da página e
      na ficha do poço.
- [ ] **Perfil composto e gráfico** › **Reconhecer texto (OCR)…** num perfil bem comprido (ex.: 1-CF-2-BA, 3-PIR-13-AL): termina sem erro e avisa
      que só o cabeçalho foi lido. **Ampliar** mostra a folha inteira.
- [ ] Abra um arquivo de **Outros e não identificados** e troque o **Tipo**: ele muda de grupo. **voltar ao automático**
      desfaz. Feche e abra o projeto: a escolha continua.
- [ ] **Buscar** com um tipo escolhido: em "Buscar em", dá para procurar só nesse tipo. Cada resultado mostra o tipo.
- [ ] Confira pelo menos um poço de cada bacia que você tem baixada.

**Arquivos `.tif` que são perfil** (1 Acervo › Meus arquivos)
- [ ] Acervo › **Meus arquivos**, busque `.tif`: um perfil ainda não aberto aparece como "LIS (em .tif)" ou
      "DLIS (em .tif)", não como "imagem TIFF".
- [ ] **Abrir** nesse arquivo → a aba **Perfis** abre com as curvas, sem chamar outro programa do Windows.
- [ ] **Abrir** num `.dlis` ou `.lis` → também abre na aba Perfis. Num PDF, continua abrindo no programa do Windows.
- [ ] Baixe um `.tif` de uma pasta de gráfico de perfil (há em Potiguar): aparece como "imagem TIFF" e, em
      Documentos, abre no visor.
- [ ] No guia do SIAPP, "O que tem em cada pasta do REATE" explica os dois casos.

**Banco do projeto** (1 Acervo, no projeto Tucano Sul)
- [ ] Os dez indicadores aparecem. Confira dois: "Arquivos baixados" com o total de **Meus arquivos** e "Poços no
      cadastro da ANP" com **Cadastro da ANP**.
- [ ] Clique em "Topos de formação": a tela desce até a tabela **Topos do AGP**.
- [ ] Crescimento: troque **Mostrar** entre as quatro opções. Passe o mouse numa barra: aparece o total e o que entrou.
      **Ver os números** abre os mesmos valores numa tabela.
- [ ] Quanto veio da comunidade: aplique a base em Comunidade › Contribuir, volte e veja a versão da base e as barras.
- [ ] Tabelas: escolha **Cadastro de poços da ANP**, busque por um campo sem acento e por um poço em outra grafia
      (ex.: `7gmr13`). Clique no título de uma coluna: ordena; de novo: inverte. **Anterior** e **Próxima** passam as páginas.
- [ ] Clique no nome de um poço: abre a ficha. **ver tudo** mostra o registro inteiro.
- [ ] **Exportar CSV** com uma busca feita: abra o arquivo no Excel. Só vêm as linhas da busca, os acentos estão certos e
      os números têm vírgula. Com o arquivo aberto no Excel, exporte de novo: o SIAPP pede para fechar.
- [ ] Tema escuro e janela estreita: tudo continua legível.

**Nomes dos poços** (4 Mapa)
- [ ] Embaixo de **Cor dos poços**, marque **Nomes dos poços no mapa**. Com o mapa longe, nenhum nome aparece e a barra
      lateral diz "Aproxime o mapa para ver os nomes".
- [ ] Aproxime num campo (ex.: Pilar ou Furado): o nome de cada poço aparece ao lado do marcador, em branco com contorno
      escuro, legível no **Mapa** e no **Satélite** (botão de camadas no canto).
- [ ] Arraste e aproxime/afaste: os nomes acompanham sem travar. Numa área com mais de 600 poços na tela, a barra diz
      para aproximar mais.
- [ ] Esconda uma cor na legenda: os nomes dos poços escondidos somem. Um poço destacado mostra o nome só uma vez.
- [ ] Feche e abra o SIAPP: a opção continua marcada.

**Imagem do mapa** (4 Mapa › Imagem do mapa)
- [ ] Aproxime num campo, ligue os nomes e uma camada, escreva um título e **Salvar imagem do mapa**: aparece a prévia
      na barra lateral e o nome do arquivo (clique para abrir). A imagem tem título, norte, escala, coordenadas na borda,
      legenda e fontes; os nomes e as cores batem com a tela.
- [ ] Troque para **Satélite** e salve de novo: o fundo é a imagem de satélite e a fonte muda na nota de rodapé.
- [ ] **Tamanho: o da tela**: a imagem sai menor. Desmarque legenda e coordenadas: somem da imagem.
- [ ] Sem internet: a imagem sai com fundo cinza e o aviso diz que o fundo não carregou.
- [ ] **Abrir a pasta**: abre `exportacoes\mapas` do projeto.
- [ ] **Exportar os poços à vista para o Google Earth**: abra o .kml no Google Earth; os poços aparecem com nome e a cor
      do mapa, e o clique mostra campo e situação.

**Camadas suas: KML/KMZ do Google Earth** (4 Mapa › Camadas no mapa)
- [ ] No Google Earth, salve uma pasta com dutos e poços como .kmz (botão direito › Salvar lugar como…). No SIAPP,
      **Importar arquivo seu…** e escolha o .kmz: a camada aparece na hora, enquadrada, com as cores do Google Earth, e
      fica marcada na lista com o nome do arquivo.
- [ ] De perto, os pontos (poços, locações) mostram o nome ao lado. Passe o mouse num duto: aparece o nome dele. Clique:
      a janela mostra o nome, a pasta do Google Earth e os dados que houver.
- [ ] Desmarque a camada: dutos e nomes somem. Marque de novo: voltam.
- [ ] Antes de importar, a janela mostra o que há no arquivo e deixa escolher nome, o que é, coluna do nome e cor. Importe um
      .kml, um .geojson, um shapefile em .zip e um **.shp solto** (com o .dbf e o .prj na mesma pasta).
- [ ] Importe um shapefile em **UTM**: ele cai no lugar certo (confira no satélite). Apague o .prj e importe de novo: o SIAPP
      pergunta o fuso.
- [ ] **Editar**, ao lado da camada: mude a cor e a coluna do nome; o mapa muda na hora.
- [ ] Importe dutos com "Usar também nas distâncias da Viabilidade": em Viabilidade, depois de calcular um campo, eles aparecem
      na lista com "(arquivo seu)".
- [ ] Deixe **Dado restrito** marcado e ligue a camada. **Salvar imagem do mapa** pergunta antes; "Salvar sem ele" faz a imagem
      sem a camada e sem o nome dela na legenda.
- [ ] No Início, **salvar cópia** avisa do dado restrito. Sem marcar "Incluir também o dado restrito", restaure a cópia: a camada
      não está nela.
- [ ] Importe de novo o mesmo arquivo: a camada é trocada, não duplicada.
- [ ] Acervo › Camadas geográficas: a camada aparece em **Minhas camadas**, com o número de feições e
      a data; **Remover** tira do mapa e do projeto. O ponto de "hora de atualizar" das Camadas geográficas não conta as
      suas camadas, e outro projeto não as recebe.

**Minhas marcações** (4 Mapa › Minhas marcações)
- [ ] **Ponto**: clique no mapa; o painel mostra coordenadas e o poço mais perto. Dê nome, tipo, cor e nota. Arraste o ponto.
- [ ] **Linha**: clique em alguns lugares e termine com dois cliques; aparece o comprimento. Clicar em cima de um poço, desenhando,
      não abre a ficha dele. Arraste um canto: o comprimento muda.
- [ ] **Área**: clique nos cantos e em **Concluir**; aparecem os km² e os poços de dentro. **Esc** cancela um desenho no meio.
- [ ] **Apagar** e **Desfazer**: a marcação volta. Feche e abra o SIAPP: tudo continua lá.
- [ ] Clique num item de um arquivo importado › **Copiar para minhas marcações**: a cópia se deixa mudar e o original não.
- [ ] **Exportar…**: abra o .kml no Google Earth, o shapefile no QGIS e o .csv no Excel (acentos e vírgulas certos).
- [ ] **Salvar imagem do mapa**: as marcações saem no desenho e na legenda.
- [ ] No tema escuro, a lista, o painel e as janelas estão legíveis.

**Intervalo-alvo completo** (2 Documentos › Dados do poço)
- [ ] Documentos › abra uma página com a análise de um intervalo › **Dados do poço** › O que é: **Intervalo-alvo**.
      Aparecem Grupo, Formação, Espessura, Porosidade efetiva, Swm e Fluido identificado; nos outros tipos, não.
- [ ] Preencha nome, topo e base. Clique em **Porosidade efetiva** e desenhe a caixa em volta do valor na imagem: o
      número entra nesse campo, em amarelo, e os outros não mudam. Repita com o Swm.
- [ ] Guarde só com alguns campos preenchidos: funciona, e a lista embaixo mostra o que foi preenchido.
- [ ] Digite 0,21 na porosidade: o SIAPP pede para escrever 21. Digite uma espessura maior que a distância entre o topo
      e a base: ele pede para conferir.
- [ ] 4 Mapa › ficha do poço: o intervalo mostra os mesmos valores. 3 Perfis › Avaliação de formação: eles aparecem ao
      lado do intervalo, e o resultado do cálculo não muda.
- [ ] Um intervalo guardado antes desta versão continua aparecendo como antes.

**Bases que se atualizam sozinhas** (1 Acervo)
- [ ] Abra, com internet, um projeto que já tinha produção baixada em versão anterior. Em alguns segundos o Acervo mostra
      "Atualizando sozinho…" e, no fim, a barra de baixo diz o que foi atualizado e a data da cópia. Nenhum campo novo aparece.
- [ ] Depois disso, as telas Cadastro da ANP e Produção da ANP mostram "em dia (conferido em …)". Feche e abra: nada é baixado de novo.
- [ ] Crie um projeto novo: o cadastro da ANP chega sozinho e o mapa mostra os poços.
- [ ] Com o mapa aproximado numa área, uma atualização do cadastro não tira o mapa do lugar.
- [ ] Baixe a produção de um campo: a mensagem diz "da cópia de dd/mm/aaaa dos dados da ANP".
- [ ] Clique em baixar um campo enquanto aparece "Atualizando sozinho…": o seu pedido passa na frente.
- [ ] Desligue a internet e abra um projeto: ele abre normalmente, sem mensagem de erro.
- [ ] Em Configurações › Ao iniciar, desmarque "Atualizar sozinho o cadastro e a produção da ANP": ao abrir de novo, nada é
      conferido. Os botões de baixar continuam funcionando.

**Produção completa** (1 Acervo › Produção da ANP)
- [ ] Baixe de novo a produção de um campo em terra, com os últimos 5 anos: outubro, novembro e dezembro de 2025 aparecem,
      e a produção por zona tem meses de antes de 2026. Nenhum aviso de arquivo que não pôde ser lido.

**Produção entre projetos** (1 Acervo › Produção da ANP)
- [ ] No projeto A, baixe a produção de um campo com **10 anos**. No projeto B, baixe o mesmo campo com o **último ano**.
      Abra o A de novo: o período do campo continua o de 10 anos.
- [ ] Ainda no B, baixe outro campo da mesma bacia com o último ano: termina rápido (usa os arquivos já baixados).
- [ ] Desligue a internet no meio de um download da produção: a tela **Produção da ANP** mostra "incompleta" naquele campo
      ou o download para com um aviso. Baixe de novo com a internet ligada: volta a mostrar a data.

**Cópia de segurança** (Início)
- [ ] No Início, passe o mouse no cartão de um projeto e clique em **salvar cópia**. Escolha **Só o meu trabalho** e
      guarde na Área de Trabalho. A barra de status diz "Cópia salva e conferida" e o tamanho.
- [ ] Clique em **Restaurar uma cópia de segurança…**, escolha o arquivo e confirme. Aparece um projeto novo, com
      "(restaurado)" no nome; o original continua igual.
- [ ] Abra o restaurado: transcrições, seções e modelos estão lá.
- [ ] Repita com **Tudo, com os arquivos baixados** num projeto pequeno e abra um documento no projeto restaurado.
- [ ] Tente restaurar um `.zip` qualquer: o SIAPP avisa que não é uma cópia dele.

**Escolher o Rw** (3 Perfis › Avaliação de formação)
- [ ] Em 3 Perfis, abra um perfil com GR, resistividade e densidade e clique em **Calcular** sem mexer no Rw: o resultado
      traz um aviso sobre o Rw de 0,05.
- [ ] Clique em **Ajudar a escolher o Rw…**, digite o topo e a base de um arenito que você sabe ter água e **Atualizar**.
      A reta cheia (Sw 1) passa rente aos pontos de menor resistividade.
- [ ] Clique noutro ponto do gráfico: a reta e o Rw mudam. **Voltar à sugestão** desfaz.
- [ ] **Usar este Rw** e **Calcular**: o aviso some.

**Avaliar vários poços** (3 Perfis)
- [ ] Em 3 Perfis, clique em **Avaliar vários poços…**. Se houver perfis não lidos, **Ler todos agora**.
- [ ] Marque uma formação (por exemplo, a Formação Sergi): aparecem os poços que a têm, com o arquivo sugerido. Os que não
      dá para avaliar dizem o que falta.
- [ ] Digite um Rw para todos, outro diferente num dos poços e **Calcular**. Confira uma linha da tabela com a avaliação
      do mesmo poço em 3 Perfis: os números são os mesmos.
- [ ] **Exportar CSV** e abra no Excel: uma linha por poço, com vírgula decimal.
- [ ] Feche e abra de novo: a tabela está em **Tabelas anteriores**.

## 1.8.0 — projetos, levantamento, aba Poços, Correlação, ficha e Modelo 3D

**Apagar projeto** (Início)
- [ ] Crie um projeto de teste (Novo projeto). No cartão dele aparece **apagar** (passe o mouse); no projeto aberto e no
      principal, não.
- [ ] **apagar**: a janela mostra o tamanho da pasta e o que vai junto; Enter (ou Esc) não apaga.
- [ ] **Mandar para a Lixeira**: o cartão some e a pasta aparece na Lixeira do Windows. Restaure a pasta: o projeto volta
      à lista.

**Bacia escolhida uma vez só** (1 Acervo › Catálogo do REATE)
- [ ] Não há mais o botão "Catalogar a bacia conectada".
- [ ] Num projeto novo, conecte uma bacia: as categorias aparecem na hora e, embaixo do Conectar, "Listando as pastas
      de poço…"; depois, "N pastas de poço listadas em …". No mapa, os poços com pasta no REATE ficam marcados.
- [ ] Conecte de novo a mesma bacia: não lista outra vez. **Listar de novo** lista.
- [ ] Num projeto antigo que já tinha catalogado ou levantado a bacia inteira, Conectar não lista de novo.
- [ ] Passo 3, **Ver o que cada poço tem**: abre o Levantamento, que mostra a bacia conectada (sem escolha de bacia).
      Sem bacia conectada, o botão fica cinza e há um atalho para conectar.

**Levantamento compartilhado entre projetos** (acervo comum)
- [ ] Abra o projeto Tucano Sul e conecte a bacia: na pasta do SIAPP (ao lado de `Projetos\`) aparece `Acervo comum\`.
- [ ] Crie um projeto novo, abra e conecte a mesma bacia: a mensagem diz que o levantamento feito no Tucano Sul já vale
      aqui; não lista as pastas de novo. No mapa, a cor "levantamento do acervo" e os topos do AGP já aparecem.
- [ ] Levantamento desse projeto novo: o painel diz "Lido no projeto “Tucano Sul” …". **Ver o que cada poço tem**
      termina rápido (não lê nada de novo).
- [ ] Abra uma ficha com AGP no projeto novo: **Abrir o AGP** funciona.

**Quanto tempo o levantamento levou** (1 Acervo › Levantamento)
- [ ] No projeto Tucano Sul, sem levantar de novo: aparece "Último levantamento: 10/12…, levou 4 min 2 s" (vem do
      histórico).
- [ ] Levante uma categoria pequena: a mensagem do fim diz quanto levou, e a linha do último levantamento muda.
- [ ] Cancele no meio: a linha diz "(interrompido)".

**Filtros e cores** (4 Mapa, no projeto Tucano Sul)
- [ ] O mapa abre com **todas as bacias**. Escolha Tucano Sul: fica escolhida ao trocar de aba e voltar.
- [ ] À vista: Buscar, Bacia, Mostrar, Prontos para, Cor dos poços, **Mais filtros** (fechado) e, embaixo, "N poço(s) no
      mapa" e **Limpar filtros**.
- [ ] Mostrar: **com pasta no REATE**, **baixados**, **destacados** (destaque um poço antes) e **todos**: um por vez. O
      botão "Só os destacados" de Destacar poços acompanha.
- [ ] Prontos para: passe o mouse em cada um e leia o critério. **seção** deixa só poços com AGP com topos (abra a
      ficha de um e confira o AGP); ligue também **bloco 3D**: sobram os que têm trajetória. **avaliação**: confira na
      ficha de um poço que há GR, densidade, neutrão e resistividade.
- [ ] Cor dos poços: passe pelas oito. Em cada uma (menos **neutra**, que não tem legenda), a legenda tem a contagem por
      cor, um clique esconde a cor e dois cliques deixam só ela; "N poço(s) no mapa" acompanha.
- [ ] Mais filtros: Situação na ANP, Profundidade final de/até e Ano de/até filtram; o botão diz "Mais filtros (n)".
- [ ] Com dados transcritos ou da comunidade: só ficam os poços com anel.
- [ ] **Limpar filtros**: volta tudo (bacia em todas, Mostrar em todos, nada em Prontos para, Mais filtros sem número).
- [ ] A **bússola** aparece no canto superior direito do mapa.

**Correlação** (5 Correlação, no projeto Tucano Sul)
- [ ] À vista: Poços da seção, Escolher no mapa, Sugerir cortes alinhados, Desenho (título, estilo, ordem, unidades,
      eixo), Nome da seção com Montar e Minhas seções. Ordem: "ao longo da linha".
- [ ] Minimapa: os poços com topos em azul, os outros da bacia em cinza, e a bússola. Clique num azul: entra na lista,
      numerado no mapa; clique de novo: sai.
- [ ] Cole no campo Adicionar uma lista (ex.: três poços do Guia Tucano Sul, separados por vírgula ou linha): entram
      todos. Ponha um nome errado na lista: o aviso diz qual não achou. Um poço sem topos aparece como "entra vazio".
- [ ] Unidade-alvo: escolha Sergi. O texto diz quantos poços a atingem e eles ficam em laranja; na lista, os outros
      dizem "não atinge SERGI".
- [ ] Sugerir cortes: oeste–leste e norte–sul. Os cortes aparecem no mapa e na lista; clique num: a lista de poços
      troca e fica na ordem do corte. Compare com as seções A–A′ e B–B′ do Guia Tucano Sul.
- [ ] Desenhe a linha na aba Mapa e abra na Seção: a ordem continua "ao longo da linha".
- [ ] Monte com um nome: aparece em Minhas seções. **renomear** e **apagar** (vai para a Lixeira; restaure pela
      Lixeira e reabra a aba: ela volta).

**Ficha do poço** (4 Mapa, no projeto Tucano Sul)
- [ ] Abra a ficha de um poço com AGP lido: no topo, **Destacar no mapa**, **Dados consolidados** e **Pôr na
      Correlação**. Clique em Pôr na Correlação: o botão vira **Tirar da Correlação** e o poço aparece na lista da aba
      5 Correlação. Num poço sem topos, o botão não aparece.
- [ ] Logo abaixo, a linha do que o poço tem (pastas no REATE, arquivos, topos, curvas, produção, transcritos). Os itens
      que o poço tem ficam destacados; clicar em um rola a ficha até a parte dele.
- [ ] Num poço de um campo cuja produção não foi baixada: **Baixar a produção de <campo> (últimos 5 anos)**. Ao
      terminar, a ficha se atualiza com o período, os acumulados e os gráficos.
- [ ] Na parte dos topos, **Mudar a ordem…** abre a lista das fontes ali mesmo; mude a ordem e confira que a ficha se
      atualiza. **Pronto** fecha.

**Modelagem** (6 Modelagem, bloco de Iraí)
- [ ] Monte o bloco. **Cortar o bloco** (ao lado dos modos de ver) passa ao bloco fechado já cortado; o botão fica
      marcado. Clique de novo: o corte sai. Embaixo do bloco, o quadro "Bloco fechado" tem o quadrante e os controles.
- [ ] Aba **Validar**: três cartões com uma pergunta cada. **Medir o erro**, **Comparar os métodos** e o prognóstico
      (clicar no bloco ou digitar latitude e longitude) funcionam como antes.
- [ ] No passo 3 (Unidades e grade), a linha "Topos usados…" com **Mudar a ordem…**. O mesmo na aba 5 Correlação,
      embaixo de Desenho.

**Cadastro, produção e camadas compartilhados entre projetos** (dois projetos)
- [ ] No 1 Acervo, as subabas são Catálogo, Levantamento, Buscar por tipo, Meus arquivos, Dados consolidados,
      Banco do projeto, Cadastro da ANP, Produção da ANP e Camadas geográficas.
- [ ] Num projeto novo, sem cadastro: Cadastro da ANP tem um ponto, e a tela dele diz "nunca baixado". Depois de baixar, o
      ponto some e a tela diz "de" e a data. Produção e camadas dizem quantos campos e camadas há e de quando é a mais
      antiga.
- [ ] No projeto Tucano Sul, importe o cadastro da ANP (ou baixe a produção de um campo, ou uma camada). Abra outro
      projeto: a barra de status diz "Do acervo comum do computador, sem baixar de novo: …" e o mapa já mostra os poços.

## 1.7.0 — Microsoft Store

A 1.6.1 não saiu sozinha: a 1.7.0 traz tudo o que está na lista da 1.6.1, logo abaixo. Teste as duas listas.

**No SIAPP de sempre (instalador .exe)**
- [ ] Ajuda › Procurar versão nova: funciona como antes. Configurações mostra "Avisar quando sair versão nova" e
      "Receber também as versões de teste".
- [ ] No GitHub, Actions › instalador (a execução da v1.7.0): os passos "Microsoft Store: montar o pacote" e
      "Microsoft Store: testar o pacote" ficam verdes e terminam com "o pacote abriu, percebeu que é da loja e
      mostrou a janela: ok".

**Fazendo de conta que é o da loja** (sem instalar nada): feche o SIAPP, abra o Prompt de Comando e rode
`set "SIAPP_LOJA=1" && "%LOCALAPPDATA%\Programs\SIAPP\SIAPP.exe"`
- [ ] Configurações: no lugar das duas opções de versão nova, aparece "Este SIAPP veio da Microsoft Store: as versões
      novas chegam pela própria loja."
- [ ] Ajuda › Procurar versão nova: a linha de baixo diz que a loja traz as versões novas.
- [ ] Nenhum aviso "Saiu o SIAPP…" aparece ao abrir. Feche e abra pelo menu Iniciar: tudo volta ao normal.

**Depois que o SIAPP estiver na loja** (ver docs/loja.md para a configuração)
- [ ] Instale pela loja e abra: os projetos aparecem (a mesma pasta do SIAPP do instalador).
- [ ] A janela aberta e o ícone do menu Iniciar ficam num botão só na barra de tarefas.
- [ ] Desinstale o SIAPP do instalador; abra o da loja de novo: os projetos continuam lá.

## 1.6.1 — tirar o que não é texto, juntar palavras partidas e segurança

- [ ] Numa página com logo ou carimbo lido como letra: clique na "letra" › **Não é texto: tirar**. Ela some do texto e,
      acima dele, aparece "Nesta página: 1 marca tirada". As outras páginas não mudam.
- [ ] Numa palavra partida em duas: clique na primeira parte › **Juntar com a próxima**. Aparece junta; se ainda
      estiver errada, corrija normalmente.
- [ ] **Desfazer** (acima do texto): as palavras voltam a ser como o OCR leu.
- [ ] Clique numa palavra, apague a forma certa e clique em Corrigir: o quadro explica o que usar, sem erro.
- [ ] Baixe um documento: a linha de baixo diz só "Clique aqui para ver na pasta."
- [ ] Abra uma página em Documentos: não há mais o botão "Linha a linha"; o botão **Busca** fica à direita da barra.

**Segurança**
- [ ] Baixe um .xls ou .doc do portal e abra pelo SIAPP (Arquivos baixados › Abrir, ou "No computador" em Documentos):
      o Office abre em **modo protegido** (faixa amarela). Botão direito no arquivo › Propriedades: aparece
      "Este arquivo veio de outro computador".
- [ ] Um arquivo antigo (baixado antes desta versão), aberto pelo SIAPP: ganha a mesma marca.
- [ ] Coloque um arquivo `teste.bat` ou `teste.xyz` numa pasta de `bruto` e tente abrir pela lista de Arquivos
      baixados: aparece "Por segurança, o SIAPP só abre por aqui documentos, imagens…"; "Mostrar na pasta" funciona.
- [ ] Comunidade › Baixar a base mais recente: aplica normalmente (a mensagem só fala de itens deixados de fora se
      houver algum).
- [ ] Mapa, seção estratigráfica e Modelagem › mapa 2D: tudo aparece como antes (dicas dos poços, figuras, mapas de
      fundo das ruas e do satélite).
- [ ] Ajuda › Procurar versão nova: continua achando a versão (com "Receber versões de teste" marcado, acha a de
      teste).
- [ ] Corrija uma palavra em todos os documentos: enquanto trabalha, o cursor do mouse mostra que está carregando.
- [ ] **Reescrever a página**: o Salvar fica no alto. Escreva algo: aparece "Alterações não salvas". Ctrl+S salva.

## 1.6 — Documentos: imagem e texto juntos, palavras e dados do poço

Use um documento escaneado já processado (com texto) e um ainda sem texto.

**Leitura**
- [ ] 2. Documentos › clique num documento: a página ocupa a tela, com a imagem à esquerda e o texto à direita. Role
      cada lado: um não mexe no outro. A busca e as palavras-chave saíram da frente.
- [ ] **Busca**: a busca aparece por cima da página. Busque algo e clique num resultado: a página abre e a busca some.
      **Busca** de novo e depois **Esc** (ou o ×): volta à página.
- [ ] **Linha a linha**: cada linha da imagem aparece com o texto embaixo, letras do mesmo tamanho em todas. Marque **Só
      as linhas com dúvida**. Clique numa palavra: o quadro abre logo abaixo da linha. **Lado a lado** volta.
- [ ] Documento sem texto: abre direto em **Dados do poço**; "Texto da página" e "Linha a linha" ficam apagados.

**Palavras**
- [ ] Clique numa palavra: aparece o recorte dela na imagem, e duas colunas, "O SIAPP leu errado" e "A leitura está
      certa". Corrija uma palavra lida errado: ela fica azul nesta e nas outras páginas.
- [ ] Numa palavra certa que o SIAPP não conhecia (nome de formação), **Ensinar a palavra ao SIAPP**: ela aparece em
      "Palavras que o SIAPP conhece › Palavras ensinadas" e nas palavras-chave da busca.
- [ ] Numa palavra verde (corrigida pelo SIAPP), **Desfazer a correção automática**: ela vai para "Lidas certo".
- [ ] "Reescrever a página" (no quadro da palavra ou acima do texto) abre a edição da página inteira.

**Dados do poço**
- [ ] Aba **Dados do poço**: o tipo já vem em "Anotação: só guardar o valor". Desenhe uma caixa em volta de um número:
      ele vai para **Valor**. Escreva o que é, guarde: aparece em "Guardados desta página" e na ficha do poço.
- [ ] Troque o tipo: cada um mostra só os campos dele e diz onde aparece (Topo de formação pede formação e topo e
      cita Correlação e Perfis; Canhoneio, só topo e base).
- [ ] Viabilidade › um fluido › abrir a página: a aba Dados do poço abre com "Propriedade de fluido" preenchida.

## 1.5 — achar o que foi gravado, perfis mais fáceis de ler e versões de teste

Esta é a primeira versão publicada como teste ("Set as a pre-release"). Como a 1.4 ainda não conhece o canal de
teste, instale a 1.5.0 uma vez pelo instalador (página da versão › `SIAPP-1.5.0-instalador.exe`).

**Versões de teste**
- [ ] Configurações: marque **Receber também as versões de teste**. Ajuda › Procurar versão nova: "Você já tem a
      versão mais nova do SIAPP (1.5.0)".
- [ ] Desmarque a opção: continua igual (a 1.5.0 já é a mais nova). A partir da próxima versão de teste, só quem
      marcou recebe o aviso "Saiu o SIAPP … (versão de teste)".

**Achar o arquivo**
- [ ] 1. Acervo: baixe um documento. No fim, a linha de baixo diz "Clique aqui para ver na pasta". Clique: o
      Explorer abre na pasta do poço, com o arquivo selecionado.
- [ ] O botão **Pastas** (ícone de pasta no topo) ganhou um ponto. Abra: "Acabou de sair" lista o arquivo; "Mostrar
      na pasta" funciona; a lista "Pastas do projeto" começa por **bruto** (arquivos baixados). O ponto some.
- [ ] Exporte algo (por exemplo, uma seção ou uma planilha): o aviso no canto tem **Mostrar na pasta**.
- [ ] Histórico (canto de baixo): as linhas que citam arquivo têm **Mostrar na pasta**.

**Perfis**
- [ ] Abra um perfil com várias curvas. **Clique** numa profundidade: aparece a linha vermelha tracejada e, acima das
      trilhas, o valor de cada curva naquela profundidade. Clique de novo: some.
- [ ] Passe o mouse: o quadro de valores segue a ordem das trilhas e não mostra números com casas demais.
- [ ] **Arraste** num trecho: aparecem "Aproximar neste trecho" e "Salvar como intervalo ou topo…". O segundo
      preenche topo e base no formulário de intervalos. **Dois cliques** aproximam.
- [ ] Com muitas trilhas (ou a janela estreita): **Shift + roda** e as setas ← → andam para o lado; a coluna de
      profundidade fica parada.
- [ ] **Tela cheia**: as trilhas ocupam a janela; **Esc** volta.
- [ ] O **?** ao lado de "passo" (exportar e avaliação) mostra a explicação ao passar o mouse.
- [ ] Um poço com RFT/MDT baixado (pasta "Teste de Formacao a Cabo"): o arquivo fica no fim da lista, com o selo
      "pressões (teste a cabo)", e o clique leva à ficha do poço.

**Comunidade** (se ainda não fez na 1.4)
- [ ] No GitHub, organização SIAPP-Pocos › Settings › GitHub Apps › **SIAPP Comunidade** › Configure. Em
      "Permissions" deve aparecer **Read and write access to issues**; em "Repository access", só **Comunidade**.
- [ ] Comunidade › Contribuir › **Enviar para a comunidade**: "Enviado para a comunidade (pedido nº …)". O título do
      pedido no GitHub usa singular e plural certos.

## 1.4 — enviar para a comunidade pelo GitHub

Antes: no repositório Comunidade, Settings › Actions › General › Workflow permissions, marque **Allow GitHub Actions
to create and approve pull requests** (o robô precisa abrir o pull request).

- [ ] Comunidade › Contribuir, com o seu nome preenchido e algo novo (uma correção ou um dado transcrito): **Enviar
      para a comunidade**. Aparece "Entrar com o GitHub" com um código grande. **Copiar o código e abrir o GitHub**
      abre o navegador; cole, Continue, Authorize. Volte ao SIAPP: a janela fecha sozinha e a barra de baixo diz
      "Conta do GitHub conectada: @…".
- [ ] A confirmação mostra o seu nome, o que vai e os poços. **Enviar**: "Enviado para a comunidade (pedido nº …)".
      No cartão, "Seus envios" mostra "Recebido, sendo conferido".
- [ ] No GitHub, repositório Comunidade › Issues: o pedido com o resumo e os comentários com as partes. Em Actions,
      "receber pacote" roda; em minutos, um comentário do robô diz que virou pull request.
- [ ] De volta ao SIAPP, reabra a aba Comunidade (ou espere 2 minutos): "Em revisão". Aceite o pull request no GitHub
      (Merge): o SIAPP mostra "Aceito" e avisa; logo depois sai a base nova (o ponto azul da 1.3).
- [ ] Enviar de novo sem nada novo: "Nada novo para enviar desde a última vez."
- [ ] Conta do GitHub: … · **Sair**: o próximo envio pede o código de novo.
- [ ] Sem internet, **Enviar** dá um erro claro e nada muda no projeto.

## 1.3 — Comunidade no topo, aviso de base nova, atualização com um clique e tela de apoio

- [ ] Instale a 1.3 por cima da 1.2, à mão (a 1.2 ainda não sabe se atualizar). Abra: Ajuda › **Procurar versão
      nova** diz "Você já tem a versão mais nova do SIAPP (1.3.0)". Configurações: "Avisar quando sair versão nova do
      SIAPP" vem marcada; a opção do `git pull` não aparece no SIAPP instalado.
- [ ] Quando sair a próxima versão (1.3.1 ou 1.4.0): ao abrir o SIAPP 1.3, aparece no canto "Saiu o SIAPP …" e um
      ponto verde no botão Ajuda. **Ver e atualizar** mostra o que mudou. **Atualizar agora**: a barra de baixo mostra
      o download em %; o SIAPP fecha, aparece só a barra de progresso do instalador, e o SIAPP abre de novo sozinho com
      "SIAPP atualizado: 1.3.0 → …". Os projetos estão iguais.
- [ ] Com um download do REATE em andamento, **Atualizar agora** avisa antes ("Atualizar mesmo assim").
- [ ] **Pular esta versão**: o ponto some e o aviso não volta ao reabrir; Ajuda › "Atualizar o SIAPP para a …"
      continua lá.

- [ ] A aba **Comunidade** fica no topo, depois de 6. Modelagem, com o desenho de duas pessoas. **Mais ▾** só tem a
      Viabilidade.
- [ ] Abra o projeto com internet. Enquanto o repositório Comunidade não tiver nenhum pacote aceito, nada aparece.
      Comunidade › **Procurar base nova**: "A base da comunidade ainda não foi publicada…".
- [ ] Exporte um pacote seu (Comunidade › Exportar pacote) e mande para o repositório Comunidade pelo site (Add file ›
      Upload files em `contribuicoes/`, como pull request). Aceite o pull request: em Actions, "publicar base" roda e
      cria a Release `v2026.11.0` com `siapp-dados.sqlite`, `vocabulario.json` e `resumo.json`.
- [ ] No SIAPP, **Procurar base nova**: a aba Comunidade ganha um ponto azul e o cartão "Base comunitária" mostra
      "Base nova: v2026.11.0" com o seu nome, quantos dados e de quais poços. **Atualizar pela internet**: o ponto some.
- [ ] Feche e abra o SIAPP no mesmo dia: não consulta de novo (o aviso volta só se houver base nova). Desmarque
      "Procurar sozinho ao abrir o projeto" e reabra: nada é consultado.
- [ ] Num projeto que recebeu um dado da comunidade (pela base ou por um pacote de outra pessoa): 4. Mapa mostra o
      poço com anel azul; na legenda, "da comunidade" filtra só esses. A lista ao lado do mapa mostra "comunidade".
- [ ] Acervo › Catálogo, na categoria desse poço: o botão do poço tem o selo azul "C"; a dica diz quantos dados e de
      quem.
- [ ] Baixe o documento citado pelo dado (mesmo que fique noutra pasta): em Documentos, a página do dado mostra o dado
      transcrito pela outra pessoa. Na ficha do poço, "pág. N" vira link e abre a página.
- [ ] Comunidade › Escolher pacote…: a prévia lista os poços e, em "documento(s) citado(s) que você ainda não tem", os
      arquivos que faltam (nada marcado para baixar).
- [ ] Ajuda › Apoie o projeto: o Tito, "Doar é opcional…", "Quem faz o SIAPP" com o LinkedIn e o trabalho do
      CILAMCE; os valores (Um cafezinho, Um lanche, Uma tarde de código, Outro valor) mudam o QR Code e o copia e cola.
      A aba "Sem dinheiro" mostra as cinco formas de ajudar. Tudo cabe sem rolar numa tela de notebook.
- [ ] Ajuda › Como usar o SIAPP › Compartilhar: fala da aba Comunidade no topo e do ponto azul.

## 1.2 — Tito, ajuda e doação à vista

- [ ] Início: o Tito, o guaxinim, aparece no canto de baixo, à direita, com o balão "Dúvidas? Clique em mim." (numa janela
      estreita, só ele, menor). Desde a 2.0, nas outras abas ele fica no rodapé.
- [ ] Clique no Tito: abre **Como usar o SIAPP**, em "Primeiros passos", com ele acenando.
- [ ] Clique em cada assunto da lista à esquerda: muda a pose do Tito, a fala e os passos. O botão do fim (ex.: "Ir a
      Documentos") fecha a ajuda e leva à aba.
- [ ] Ajuda › **Como usar o SIAPP** abre a mesma ajuda.
- [ ] Siga os passos de um assunto que você conhece bem: os nomes dos botões batem com a tela?
- [ ] Início: a xícara **Doe** fica à direita dos projetos, na mesma linha. Clique: abre a tela de Pix de Ajuda ›
      Apoie o projeto.
- [ ] Tema escuro (Configurações › Cores): o Tito, o balão e a xícara continuam legíveis.
- [ ] Documentos › abra um PDF de várias páginas › **Ampliar**: ← e → trocam de página. Aproxime com + até a página
      passar da largura: aí as setas rolam para os lados.

## 1.1 — pastas com nome de usuário

- [ ] Instale a 1.1 por cima. Na primeira abertura, a pasta dos projetos (`...\PIBIC\SIAPP`) passa a ter
      `Projetos\Projeto principal` com tudo o que estava em `ambiente_teste` (e `ambiente_teste` some).
- [ ] O projeto abre igual: poços, documentos, perfis, seções e blocos. A tela inicial diz "Os seus projetos ficam em
      …\Projetos".
- [ ] Início › Novo projeto: a pasta nova aparece em `Projetos\`, ao lado do Projeto principal.
- [ ] Exporte uma seção: a mensagem diz "Salvo na pasta do projeto: exportacoes\…".
- [ ] No GitHub: o README novo, Issues › New issue mostra "Relatar erro", "Sugerir melhoria", "Dúvida de uso" e
      "Documentação".

## 1.0.2 — marca do projeto no Windows

- [ ] Crie a versão pelo site (Releases › Draft a new release › etiqueta `v1.0.2` › Publish) e espere o instalador
      aparecer nela (~5 min).
- [ ] Instale por cima da 1.0.1: a página "Pasta dos projetos" já vem com a sua pasta; o projeto abre igual.
- [ ] Baixe algo novo no Acervo e troque de aba: a aba Documentos mostra o arquivo novo sem precisar fechar o SIAPP.

## 1.0.1 — instalador da versão oficial

- [ ] GitHub › Releases › **v1.0.1** traz `SIAPP-1.0.1-instalador.exe` e `SIAPP-1.0.1-codigo-fonte.zip`. Siga a seção
      1.0 abaixo com esse instalador (a v1.0.0 ficou sem instalador).
- [ ] Configurações › Diagnóstico mostra as versões das bibliotecas (lasio, dlisio, PyMuPDF…), não "?".

## 1.0 — primeira versão oficial (instalador com a pasta dos projetos)

- [ ] Baixe `SIAPP-1.0.0-instalador.exe` (GitHub › Releases › v1.0.0, depois de criar a etiqueta; ou Actions ›
      instalador › Artifacts) e dê dois cliques.
- [ ] A página **Pasta dos projetos** aparece depois da pasta de instalação, com Documentos\SIAPP marcado. Troque
      pela pasta onde está o seu `ambiente_teste` (depois da arrumação: `...\PIBIC\SIAPP`).
- [ ] Ao abrir, a tela inicial diz "Tudo fica na pasta ambiente_teste, em <a pasta escolhida>" e o projeto abre com
      tudo o que você já tinha (poços, perfis, seções, blocos).
- [ ] Menu Iniciar › SIAPP › "Pasta dos projetos do SIAPP" abre a pasta escolhida.
- [ ] Instale o mesmo instalador de novo: a página já vem com a pasta escolhida da primeira vez.
- [ ] Ajuda › Sobre mostra 1.0.0.

## 0.68 — legenda Petrobras na seção e esquemas

- [ ] Correlação › monte uma seção com poços que tenham AGP (ex.: os da Potiguar). Estilo **clássico**: a coluna
      litológica de cada poço mostra as cores e os padrões do perfil composto da Petrobras (arenito amarelo com
      bolinhas, folhelho verde com traços, calcilutito azul-claro com tijolo e traço, calcarenito azul com tijolo e ponto…).
- [ ] Compare com a legenda "Código das litologias" do perfil composto do 1-BRSA-1041D-AL (Documentos): mesmas cores e
      mesmos desenhos. Passe o mouse numa camada: a dica mostra a rocha da calha.
- [ ] Legenda da seção (rodapé, "Litologia (calha)"): só as rochas que aparecem, com o nome da legenda Petrobras
      ("Arenito, areia", "Calcarenito"…). O carimbo traz "Cores e padrões de rocha: legenda dos perfis compostos da
      Petrobras".
- [ ] Exportar PNG e PDF: os padrões saem iguais aos da tela.
- [ ] Ficha do 8-CP-1502-SE e do 3-GALP-35-SE › Esquemas de ferramentas › **Ler os esquemas (OCR)**: `hrsct` =
      amostragem lateral; `gem` = geoquímica; `CBL` = cimentação, Computer Sonics; `mcg_toolsketch` = perfilagem
      convencional.

## 0.67.2 — chave Pix aleatória

- [ ] Ajuda › Apoie o projeto mostra "Chave (aleatória)" com 5c09b50e-2b2d-41d6-a844-855a0f7c8913, e não mais o celular.
- [ ] No app do banco, Pix › Pix copia e cola: o código copiado mostra **Ruan da Silva Nobre**. Cancele sem pagar.

## 0.67.1 — "Apoie o projeto" ligado

- [ ] Ajuda › **Apoie o projeto** aparece (e o botão de mesmo nome em Ajuda › Sobre).
- [ ] A tela mostra a chave Pix e o "Pix copia e cola". Copiar põe o texto na área de
      transferência.
- [ ] No app do banco: Pix › Pix copia e cola › cole o código. Confira que aparece **Ruan da Silva Nobre** e que o valor
      fica em aberto. Não precisa pagar: cancele depois de conferir.

## 0.67 — instalador do Windows e "Apoie o projeto"

- [ ] GitHub › SIAPP › Actions › **instalador**: a última execução está verde; em *Artifacts*, baixe
      `SIAPP-0.67.0-instalador` (vem em .zip) e extraia o `.exe`. (Se você já criou a etiqueta v0.67.0, ele está em
      Releases.)
- [ ] Dê dois cliques no instalador. Se o Windows avisar "editor desconhecido": **Mais informações › Executar assim
      mesmo**. Não deve pedir administrador. Aceite a licença, marque o atalho na Área de Trabalho e conclua com
      "Abrir o SIAPP agora".
- [ ] A janela abre com o título **SIAPP 0.67.0** e o ícone do SIAPP na barra de tarefas (não o do Python). O texto do
      Início diz que os projetos ficam em **Documentos\SIAPP**.
- [ ] Abra o projeto, conecte a uma bacia, abra um PDF escaneado em Documentos e rode o OCR (o modelo de português é
      baixado na primeira vez) e abra um DLIS em Perfis: tudo como no SIAPP pelo código.
- [ ] Menu Iniciar › SIAPP abre o programa; Menu Iniciar › "Pasta de dados do SIAPP" abre Documentos\SIAPP.
- [ ] Fixe o SIAPP na barra de tarefas, feche e abra pelo botão fixado: um botão só.
- [ ] Configurações do Windows › Aplicativos › SIAPP › Desinstalar: o programa sai, **Documentos\SIAPP fica**.
- [ ] Ajuda › "Apoie o projeto": na 0.67 ainda não aparecia (arquivo de doação vazio); a 0.67.1 liga (seção acima).

## 0.66 — ferramentas da Baker e da Weatherford

- [ ] Ficha do **7-PQO-1-RN** (aba Mapa) › esquemas de ferramentas: leia os esquemas. O de "MAI-MFE-MSS-MDN-MPD-MCG"
      sai **Weatherford**, convencional, com raios gama, nêutron, densidade, sônico, indução; o "CMI" sai **imagem**.
- [ ] **7-PML-38-RN**: "mft" sai teste de formação a cabo (Weatherford).
- [ ] **1-IMET-17-AL**: os esquemas saem **Baker Atlas**; o "GR-RCI" (arquivo grande, 4 MB) lê sem erro e sai testador.
- [ ] **8-CP-1502-SE**: "mrex" sai RMN (Baker); os outros, Halliburton.

## 0.65 — "Ver arquivos" da ficha num passo só

- [ ] Feche e abra o SIAPP (para nenhuma bacia estar conectada). Ctrl+K, procure um poço que esteja no REATE (ex.:
      7-GMR-13-RN) e, na ficha, em "No portal REATE", clique **Ver arquivos**: o catálogo abre conectado à bacia, com a
      categoria marcada e a gaveta do poço já mostrando as pastas e arquivos.
- [ ] Se a categoria ainda não tinha sido listada, aparece "só este poço…"; clique na categoria, à esquerda, para ver
      todos os poços dela.
- [ ] Volte à ficha e clique de novo: abre na hora, sem reconectar.

## 0.64 — navegar no perfil, nas caixas do Modelo 3D e no mapa 2D

- [ ] **3 Perfis**, um perfil aberto: com o mouse em cima do perfil, gire a roda: a **página** rola (aparece uma dica).
      Clique no perfil (a borda fica verde) e gire: agora o perfil anda. Ctrl + roda: zoom onde está o mouse.
- [ ] Com o perfil ativo: ↑ ↓, PgUp PgDn, + e −. Esc ou tirar o mouse desativa.
- [ ] Coluna **Poço** (à esquerda do eixo): a faixa escura é o que está na tela; clique ou arraste nela para ir a outra
      profundidade. Teste ▲ ▼ e a **escala** (1:500, 1:200…).
- [ ] Ande pelo perfil: deve ficar mais fluido que antes (não pisca a cada giro).
- [ ] **6 Modelagem**: com as etapas 1 e 2 abertas, abra a 3 (ou "Montagens anteriores"): a lateral desce sozinha e a
      caixa aparece acima do botão Montar. Nada aparece por baixo do botão.
- [ ] Monte um bloco e abra **Mapa 2D**: Ctrl + roda (zoom), arraste (move), **Ajustar**, duplo clique. Passe o mouse:
      aparecem leste, norte e o valor. ◀ ▶ trocam de mapa. "Mais opções do desenho" abre as opções.

## 0.63 — fontes e prioridade, critérios de contagem, ferramentas da Halliburton

- [ ] **Configurações** (engrenagem) › **Fontes e prioridade**: aparecem as fontes de topo e as de zonas, numeradas. Suba
      uma fonte com ↑: o rodapé diz a ordem nova. Feche e abra o SIAPP: a ordem continua.
- [ ] Nas zonas, desmarque "Análise de fluido". Vá à **6 Modelagem** › nível "Zonas produtoras": o resumo das fontes
      mostra essa fonte como "não usada".
- [ ] **1 Acervo › Dados consolidados**: o quadro dos topos mostra a ordem e o botão "Mudar em Fontes e prioridade…".
- [ ] Ainda em Fontes e prioridade, "Como o SIAPP conta perfil digital": três números (conferido no portal, pasta no
      portal, baixado). Troque a bacia para Potiguar: os números mudam.
- [ ] **1 Acervo › Levantamento** (Potiguar): abaixo da tabela, "N poço(s) com perfil digital — critério: …" e a nota
      de que a tabela conta pastas.
- [ ] Ficha do **3-BRSA-407-RN** (aba Mapa) › esquemas de ferramentas: leia os esquemas. "sft" sai como **teste de
      formação a cabo** e a corrida "mfsdg" mostra HRI, FWS, DSN, SDL. No **1-BRSA-1304-BA**, o "asr-3" sai como
      **sísmica de poço**.

## 0.62 — mapa leve com o cadastro inteiro

- [ ] **4 Mapa**, com o cadastro da ANP importado: escolha **todas** as bacias. O mapa aparece em cerca de um segundo
      ou menos (antes demorava o dobro).
- [ ] Troque a **cor** (pasta ↔ acervo) e clique nos itens da legenda: os pontos mudam na hora.
- [ ] Passe o mouse num poço: aparece o nome e o campo. Clique: abre a ficha.
- [ ] Volte para uma bacia só: os poços das outras somem.

## 0.61 — trocar de aba sem recarregar à toa

- [ ] Abra **3 Perfis**, vá para **2 Documentos** e volte: a tela de Perfis aparece na hora, sem piscar "carregando".
- [ ] Baixe um arquivo (ou processe um documento) e volte para a outra aba: ela relê e mostra a novidade.
- [ ] Clique de novo na aba que já está aberta, ou aperte **F5**: ela relê (o rodapé diz "Abas relidas do projeto").
- [ ] Depois de baixar arquivos, em `ambiente_teste\bruto` aparece `registro_downloads.mudancas.jsonl`; a lista de
      **Arquivos baixados** continua mostrando de onde veio cada um.

## 0.60 — ficha do poço em página inteira

- [ ] **4 Mapa**: abra a ficha de um poço (clique no mapa ou Ctrl+K) e clique **Página inteira**: a ficha ocupa o lugar do
      mapa, em colunas. **Ao lado do mapa** volta. Feche a ficha: o mapa aparece. Feche e abra o SIAPP: a escolha continua.
- [ ] **6 Modelagem**: no pé da lateral, "Montar o bloco" ocupa a largura toda e "Ler as trajetórias" fica pequeno ao lado
      da explicação.
- [ ] Na pasta do projeto aparece `historico.jsonl`; o `siapp.json` fica pequeno (sem o histórico).

## 0.59 — Modelo 3D em receita, OCR sem travar e pedidos pequenos

**Modelagem**
- [ ] A lateral mostra 1 Poços, 2 Método, 3 Unidades e grade, cada um com uma linha do que está escolhido e "Alterar".
      **Montar o bloco** fica no pé da lateral, sempre à vista.
- [ ] Mude o método ou o número de células: a linha do passo muda na hora.
- [ ] Monte um bloco: o botão vira **Montar de novo**. Sobre o visor: **Visualizar**, **Validar** (deixar um poço de fora,
      comparar métodos, prognóstico), **Mapa 2D** (abre o mapa sozinho) e **Exportar** (figura, PNG, CSV, SIG, .DATA).

**Janela e barras**
- [ ] Arraste a borda direita de qualquer barra lateral: ela alarga. Feche e abra o SIAPP: a largura continua. Dois cliques
      na borda: volta ao padrão.
- [ ] Feche o SIAPP com a janela dividida e abra de novo: abre no arranjo padrão (Configurações › "Lembrar o arranjo" liga
      de volta).

**OCR**
- [ ] **Documentos › Reconhecer texto (OCR)… › Ler** num PDF escaneado de muitas páginas. Enquanto roda, troque de aba, abra a ficha
      de um poço, role a lista: a janela responde (antes: "Não respondendo").
- [ ] **Cancelar** no rodapé: para na hora. No Gerenciador de Tarefas, um segundo "Python" aparece durante o OCR e some
      quando a fila termina.
- [ ] Com o levantamento rodando, o mapa e a ficha abrem sem esperar. Abrir o projeto fica mais rápido da segunda vez.

**Pedidos pequenos**
- [ ] Documentos: um PDF com marcadores mostra **Sumário (n)** ao lado das setas; escolher uma seção pula para a página.
- [ ] Documentos: filtre por um poço e use **Reler os N do filtro**.
- [ ] Documentos: numa página que você editou à mão, a legenda explica "texto revisado" e o texto tem uma barra ao lado.
- [ ] Perfis: digite `gmr13` no filtro: só os arquivos desse poço ficam na lista.
- [ ] Poços: destaque dois poços e clique **Só os destacados**: os outros somem; **Mostrar todos** volta.
- [ ] Acervo › Buscar por tipo: preencha um campo e clique **Todos os tipos** › Procurar: aparecem todos os poços do campo
      com algum dado.
- [ ] Acervo › Produção da ANP: passe o mouse em "óleo in place" e "produzido até".

## 0.58 — projetos, módulos no Início e o atalho que se atualiza

Esta é a última vez que você precisa do `git pull`: a partir dela, o atalho traz cada versão nova.

- [ ] Abra pelo **atalho**. A janelinha mostra "Procurando versão nova"; o SIAPP abre normalmente.
- [ ] **Início**: o cartão "Projeto principal" aparece marcado "aberto", com as bacias, os números e o minimapa dos poços.
- [ ] **Módulos**: cada um diz o que tem (ex.: Documentos com "N sem texto"); o botão leva à aba certa.
- [ ] **Novo projeto**: nome "Teste" e uma bacia. Crie e escolha **Abrir este projeto**: o SIAPP fecha e abre de novo já em
      "Teste" (vazio). Feche e abra pelo atalho: abre em "Teste".
- [ ] No Início, clique no cartão "Projeto principal": volta para os seus dados de sempre.
- [ ] **renomear** (passe o mouse no cartão) muda o nome, não a pasta.
- [ ] Com um download em andamento, tente trocar de projeto: aparece o aviso para esperar.
- [ ] **Ajuda › Novidades desta versão** mostra a 0.58 e a 0.57.
- [ ] **Configurações › Diagnóstico**: aparecem "Atalho: atualização: …" e, se o SIAPP estiver fixado na barra de tarefas,
      "Botão fixado na barra de tarefas". Se disser que falta a identidade, clique **Corrigir o botão fixado**. Depois rode a
      sua automação em Python de novo: o prompt dela não deve mais aparecer no ícone do SIAPP. Se ainda aparecer, desafixe o
      SIAPP e fixe de novo o `SIAPP.lnk` da pasta.
- [ ] O log não mostra mais "leitura dos dados do poço na abertura falhou … 136.0000 DEGF".
- [ ] Quando eu publicar a próxima versão: abra pelo atalho e veja "SIAPP atualizado: 0.58.0 → 0.59.0".

## 0.57 — interface pelo fluxo, busca de poço, atalhos e avisos

- [ ] A barra do alto, na janela padrão, fica **numa linha só**: pasta do projeto, Início, 1 Acervo … 6 Modelagem, Mais, lupa, ⋯,
      pasta, ?, engrenagem.
- [ ] **Abra o SIAPP com a última aba sendo Documentos** (ou Perfis): ao terminar de abrir o projeto, a lista aparece sozinha,
      sem trocar de aba (era o erro "só atualiza se eu trocar de uma para outra").
- [ ] **5 Correlação** e **6 Modelagem** abrem cada um a sua tela; só a aba clicada fica marcada.
- [ ] **Mais ▾** › Viabilidade: a aba "Mais" passa a dizer "Viabilidade".
- [ ] **1 Acervo**: subabas no topo. "Mais ▾" › Cadastro da ANP: a lateral some e o cartão ocupa a largura toda.
- [ ] **Ctrl+K**, digite `7-GMR-0013` (ou `gmr13`): aparece 7-GMR-13-RN; Enter abre a ficha no mapa.
- [ ] **Ctrl+3** vai a Perfis, **Ctrl+0** ao Início, **Ctrl+Enter** em Acervo › Catálogo conecta à bacia.
- [ ] **Ajuda › Atalhos de teclado**: mude "3 · Perfis" para outra tecla e use; dê a uma ação a tecla de outra (as duas trocam);
      **Restaurar os padrões**.
- [ ] **Documentos › Reconhecer texto (OCR)… › Ler**: aparece "Antes de ler documentos escaneados". **Cancelar** não processa. De novo,
      marque **Não mostrar de novo** e **Entendi**: processa, e não aparece mais (nem depois de fechar e abrir o SIAPP).
- [ ] O mesmo em **Perfis › Calcular** e **Modelagem › Montar o bloco**.
- [ ] **Ajuda › Guia do REATE** e **Limites e confiabilidade** abrem numa janela; **Esc** fecha. **Sobre** mostra a versão 0.57.0.
- [ ] Um **?** ao lado de "Pastas do REATE" (Acervo › Catálogo) mostra e esconde a explicação.
- [ ] Um erro qualquer (ex.: Conectar sem internet) aparece também no **canto superior direito** e some sozinho.
- [ ] **Correlação**: "Achar poços ao longo de uma linha", "Desenho" e "Seções anteriores" vêm fechados; **Montar a seção** fica
      no pé da lateral mesmo rolando.
- [ ] **⋯ › Dividir a janela** e **⋯ › Abrir em janela** funcionam como antes.

## 0.56 — várias bacias no bloco 3D e tabela com nomes à mão

- [ ] **Bloco 3D › Poços › "todos os poços da bacia"**: aparecem **caixas de marcação**, uma por bacia, com o número de poços.
- [ ] Sem marcar nada, **Selecionar** avisa "Marque ao menos uma bacia."
- [ ] Marque **Alagoas e Sergipe** juntas: a contagem de poços selecionados é a soma das duas e o bloco monta com poços das duas.
- [ ] **Zonas produtoras › importar tabela**: use `guamare_modelo\dados\pocos_estrutural.csv` (cabeçalho `ID_well`, nomes como
      `7-GMR-8-1`). A tela deve dizer que achou **26 poços** (sem aviso de "não reconheceu") e a coluna `formação` vira o reservatório.
- [ ] **Mapa 2D com curvas de nível** (quadro novo, abaixo da validação): abra com um bloco montado. Aparece o mapa do primeiro
      topo, com cores, curvas rotuladas, poços brancos e eixos em metros.
- [ ] Troque o **mapa** (topo, base, espessura, terreno), o **intervalo das curvas** (ex.: 15), a **paleta** e **inverter as cores**:
      o desenho muda na hora. Marcado "profundidade" + "inverter as cores" + viridis dá o estilo do seu modelo à mão.
- [ ] Marque **contada da mesa rotativa**: o mapa 2A do Guamaré deve ir de ~572 a ~688 m, como o seu modelo à mão.
- [ ] Desligue **poços**, **cores de fundo** e **curvas**; ligue **nomes dos poços**. Rotular "2" mostra um rótulo a cada duas curvas.
- [ ] **Salvar SVG, PNG e PDF**: os três arquivos saem em `exportacoes/blocos/` e abrem certo.
- [ ] Com o bloco de zonas do Guamaré (tabela importada), compare o mapa do topo do reservatório 2A com a figura do seu modelo.
- [ ] Na linha `7-GMR-18-9` a coluna `formação` está vazia (o `O` do fluido ficou no lugar): corrija no CSV antes de importar.

## 0.55 — zonas produtoras (net pay) no bloco 3D

Use o **1-BRSA-1304-BA** (tem canhoneado, teste e análise de perfis lidos) e, para o Guamaré, os poços que você baixar.

- [ ] **Bloco 3D › Unidades › zonas produtoras (net pay)**: aparece o passo 3b com as fontes, a regra e a tolerância.
- [ ] Escolha 3 ou mais poços e **Ler os intervalos dos poços**: a tela mostra os **reservatórios** e todos os **intervalos candidatos**
      (fonte, topo, base, leitura digital ou **OCR: conferir**, reservatório, usado).
- [ ] Confira **2 ou 3 intervalos na imagem do documento** (a coluna Leitura mostra o documento e a página ao passar o mouse). Anote
      quantos números do OCR estavam errados: é o argumento para revisar as profundidades.
- [ ] **Corrija um número** na tabela (topo ou base) e veja o intervalo ficar "(editado)"; **mova** um intervalo para outro
      reservatório; **ignore** outro.
- [ ] **Importe a sua tabela** do Guamaré (poço, topo, base e coordenadas; informe a zona UTM, 24, se for UTM): a seção
      **Sua tabela × o que o SIAPP escolheu** mostra as diferenças poço a poço.
- [ ] Marque a tabela como fonte (e "usar as coordenadas da minha tabela") e **monte só o reservatório raso**: o mapa de topo e o de base
      devem parecer com os que você fez em Python. Compare os valores nos poços.
- [ ] Monte o **reservatório fundo** à parte e o **bloco com os dois**. Confira o aviso de "pouco controle" no fundo.
- [ ] Exporte os mapas (topo, base e isópaca) e o CSV de zonas; abra o `_zonas.csv` no Excel.

## 0.54 — Arquivos baixados

- [ ] **Dados › Arquivos baixados**: a árvore mostra as bacias (Alagoas, Potiguar, Recôncavo, Sergipe) com a quantidade e o tamanho;
      clique numa bacia, depois num poço e numa pasta: a lista à direita mostra só aquilo.
- [ ] A lista traz **todos** os formatos (planilhas, SEG-Y, ZIP, textos), com a situação e **onde o dado aparece**. Confira o
      1-ALG-1-RN: as planilhas de petrofísica aparecem como "lido" com "Ficha do poço › Petrofísica de testemunho".
- [ ] Os `_agp.txt` e `_dados_direcionais.txt` aparecem como lidos pelo levantamento (não como "sem leitor").
- [ ] **Busca** (ex.: `coregama`) e os filtros **Tipo**, **Lido?** e **Bacia** funcionam; "Limpar filtros" volta ao todo.
- [ ] **Abrir** num PDF e numa planilha abre no programa padrão. **Mostrar na pasta** abre o Explorer **com o arquivo selecionado**.
- [ ] **Ver na ficha** abre a ficha do poço no Mapa.
- [ ] **Apagar** (use um arquivo de teste que você possa baixar de novo): a confirmação mostra o que sai e o que fica; **Cancelar** não faz
      nada; **Mandar para a Lixeira** tira da lista e o arquivo está na **Lixeira do Windows** (dá para restaurar). Se o arquivo tinha
      dados na ficha, eles somem da ficha.
- [ ] Digite na busca e, em seguida, clique num botão da lista: o primeiro clique funciona.

## 0.53.1 — atalho e janela são o mesmo botão na barra de tarefas

- [ ] **Desafixe** o SIAPP da barra de tarefas (botão direito › Desafixar da barra de tarefas), se estiver fixado.
- [ ] Abra o SIAPP pelo `SIAPP.lnk` (ele é refeito na primeira abertura; a janelinha e a janela principal devem aparecer sob
      **um** botão chamado **SIAPP**, com o ícone do SIAPP, e **não** "Python").
- [ ] Passe o mouse no botão: o nome é SIAPP. Botão direito no botão › **Fixar na barra de tarefas**.
- [ ] Feche o SIAPP: o botão fixado continua, com o ícone do SIAPP. Clique nele: o SIAPP abre (janelinha e janela) **e o botão
      fixado vira o botão da janela aberta** (fica destacado), sem um segundo botão "Python" ao lado.
- [ ] Abra uma aba em janela própria: ela fica no mesmo grupo SIAPP.
- [ ] Se aparecer um segundo botão, anote: o nome, o ícone e se ele surge só durante a janelinha.

## 0.53 — segunda leitura (OCR) das páginas ruins

- [ ] Em **Documentos**, a caixa **Segunda leitura das páginas ruins (mais lento)** aparece ligada.
- [ ] Escolha um PDF escaneado (ex.: a pasta de poço do 3-FGT-4-AL) e **Ler este documento**: leva mais tempo que
      antes nas páginas ruins, mas termina.
- [ ] Compare o texto de uma página ruim com a imagem: deve estar melhor ou igual ao de antes (números continuam a conferir
      na imagem).
- [ ] Desligue a caixa e processe outro documento: volta a ser rápido (só a primeira leitura).

## 0.52 — viabilidade: diâmetro, inflação e restrições ambientais

Use um campo com produção, camadas e distâncias já medidas (Viabilidade › Medir as distâncias).

- [ ] **Diâmetro pela vazão**: abra "Diâmetro pela vazão e correção pela inflação", escolha *calculado pela vazão*, informe
      vazão (ex.: 2.000.000 m³/d), pressão e temperatura do duto e calcule: o resumo mostra o diâmetro "(pela vazão)" e a
      memória traz os passos (vazão no duto, diâmetro em m e em pol). Troque para *tamanho comercial*: o diâmetro sobe para
      o próximo tamanho e a memória diz isso. Sem vazão/pressão/temperatura, a mensagem diz o que falta.
- [ ] **Inflação**: escolha IPCA e calcule: o resumo diz "corrigido pelo IPCA de 2024-06 a 20xx-xx (×1,xxxx)". Compare com
      INCC-M. Confira com o IPCA acumulado do IBGE no período (deve bater). Em `ambiente_teste\indices\` ficam as séries.
- [ ] Desligue a internet e repita: usa a cópia guardada e avisa.
- [ ] **UCs**: em Dados › Camadas geográficas, marque "Unidades de Conservação federais (ICMBio)" e baixe (demora).
- [ ] **Terras indígenas**: baixe o shapefile no site da FUNAI e use "Importar terras indígenas…".
- [ ] Na Viabilidade, **Restrições ambientais no traçado**: lista as áreas atravessadas pela linha reta até cada
      infraestrutura. Confira uma no mapa/QGIS.
- [ ] **API e densidade de Guamaré**: Dados › Procurar por tipo de dado › campo Guamaré › marque *Pasta de poço* (e *PVT*) ›
      procure › marque os poços › baixe; depois confirme os valores achados em Viabilidade › fluidos do campo.

## 0.51 — download em lote por seção, campo e mapa

- [ ] **Campo**: em Dados › Procurar por tipo de dado, digite um campo (ex.: Guamaré) em "Só os poços do campo": os
      números dos tipos mudam para só os poços do campo. Procure petrofísica básica e confira.
- [ ] **Seção**: monte uma seção com 3 ou 4 poços e clique em **Dados destes poços**: abre a busca com a etiqueta
      "Só os N poço(s) da seção"; **×** na etiqueta volta a mostrar todos.
- [ ] **Mapa**: destaque 2 ou 3 poços e clique em **Dados destes poços** (painel de destaques).
- [ ] Marque um poço do resultado e **Baixar os arquivos dos marcados**: confirma com o total e baixa só os arquivos do tipo.

## 0.50 — testemunho × perfil

Use o 1-ALG-1-RN (1 plug a 2.021,1 m; gama do testemunho de 2.016 a 2.026,8 m).

- [ ] Abra o perfil do 1-ALG-1-RN, marque o intervalo do testemunho (2.016–2.027 m) e **calcule a avaliação**.
- [ ] Abaixo do resultado aparece **Comparação com o testemunho**: 1 plug, φ do plug 20,6 %, φ do perfil e a
      diferença em pontos percentuais.
- [ ] Se o perfil de GR do arquivo cobre o testemunho, aparece o **deslocamento pelo gama**, com a correlação. Confira no
      gráfico se faz sentido (picos de gama do testemunho e do perfil alinham com o deslocamento sugerido). Se vier
      "pouco confiável", o motivo aparece.
- [ ] Um poço sem plugs lidos **não** mostra o bloco (sem mensagem de erro).

## 0.49 — procurar por tipo de dado

Precisa do levantamento do acervo já feito (o seu tem 9.447 poços: Potiguar e Alagoas).

- [ ] **Dados › Procurar por tipo de dado**: a lista de tipos aparece com poços, arquivos e tamanho de cada um
      (ex.: petrofísica básica ≈ 161 poços, PVT ≈ 13, sísmica de poço ≈ 104). **Nenhum tipo vem marcado.**
- [ ] Marque **Petrofísica básica** e clique **Procurar**: lista ≈ 161 poços; **nenhum poço vem marcado**.
- [ ] Marque também **PVT** com "todos os tipos marcados": sobra(m) só o(s) poço(s) com os dois (ex.: 1-BRSA-1034-RN).
      Troque para "pelo menos um": a lista cresce.
- [ ] Troque a bacia para **Alagoas**: os números mudam (petrofísica básica ≈ 11 poços).
- [ ] Marque 2 poços, **Ver os marcados no mapa**: eles ficam destacados no mapa.
- [ ] **Exportar a busca (CSV)**: abre no Excel, um arquivo do portal por linha, em
      `ambiente_teste\exportacoes\tipos_de_dado\`.
- [ ] Marque 1 poço com petrofísica (ex.: 1-ALG-1-RN) e **Baixar os arquivos dos marcados**: mostra o total e pede
      confirmação; **Cancelar** não baixa nada. Confirmando, só os arquivos de PETROFISICA entram na fila e caem em
      `bruto\…\Dados de Rochas e Fluidos\PETROFISICA…`.
- [ ] Depois de baixar, a ficha do poço mostra os blocos de petrofísica (0.48/0.48.1).
- [ ] **Abra um poço de outra grafia da pasta** (ex.: 1-BRSA-1006-RN ou 7-ET-854-RN, pasta `PETROFISICABASICA`/
      `Petrofisica_basica`): confira se as planilhas abrem; se alguma não abrir, mande-a.

## 0.48 — petrofísica básica de testemunho

Use o poço **1-ALG-1-RN** (já baixado: pasta Dados de Rochas e Fluidos › PETROFISICA_BASICA).

- [ ] Abra o projeto; a leitura dos documentos novos roda sozinha. Em **Dados › Dados consolidados**, o tema
      **Petrofísica de testemunho** aparece com as duas fontes e a contagem de itens.
- [ ] Abra a **ficha do 1-ALG-1-RN**: bloco **"Petrofísica de testemunho — plugs"** com 1 plug a 2.021,10 m
      (porosidade 20,6 %, permeabilidade 206,39 mD, densidade 2,65, pressão 2.330 psi, amostra "1 VH1", tipo Plug).
      Os dois arquivos de plugs (`…Petrofisica Basica.xls` e `00610.119452.xls`) aparecem **uma vez**, com a outra
      planilha em "também em".
- [ ] Bloco **"Gama do testemunho (COREGAMA)"**: 55 pontos, de 2.016,00 a 2.026,80 m, gama entre 4,6 e 25,1 API.
- [ ] O aviso da densidade (a planilha não diz a unidade) aparece na ficha.
- [ ] Os valores com vírgula (206,39) saem certos, sem virar 20639 nem erro.
- [ ] Baixe outro poço com `PETROFISICA_BASICA` (162 têm) e confira se abre; se alguma planilha não abrir, mande-a.

## 0.47 — abrir como um programa, sem janela de prompt

Antes: renomeie a pasta do SIAPP para **`SIAPP`** no Explorer (era `siapp.vf`). A `.venv` antiga deixa de funcionar
e o atalho antigo aponta para o caminho velho — os dois são refeitos sozinhos.

- [ ] Dois cliques em **`SIAPP.vbs`** (ou em `iniciar.bat`): **nenhum console** aparece, nem na tela nem na barra de
      tarefas. Surge uma janelinha com o ícone, **SIAPP**, a versão (0.47.0) e uma barra de progresso.
- [ ] Na primeira abertura depois de renomear a pasta, a janelinha mostra "Refazendo os componentes — leva alguns
      minutos" e, depois, "Preparando os componentes". Sem nenhuma janela preta.
- [ ] A janelinha mostra "Conferindo os arquivos", "Preparando os componentes", "Abrindo o projeto" e **some quando
      a janela principal aparece**.
- [ ] Nas aberturas seguintes (nada novo para instalar) o carregamento é rápido.
- [ ] Na barra de tarefas, janelinha e janela principal têm o **mesmo ícone** e ficam no mesmo botão (sem duplicar).
- [ ] Depois da primeira abertura, **`SIAPP.lnk`** é recriado apontando para esta pasta (botão direito ›
      Propriedades: destino `wscript.exe //nologo "…\SIAPP.vbs"`). Dois cliques nele abrem o SIAPP sem console.
      Fixar na barra de tarefas e no Iniciar continua funcionando.
- [ ] **Erro claro**: renomeie `requirements.txt` para `requirements.txt.bak` e abra: a janelinha diz que faltam
      arquivos, com **Copiar detalhes** (cole num bloco de notas para conferir) e **Fechar**; nenhum console pisca.
      Desfaça o nome depois. O detalhe também fica em `ambiente_teste\lancador.log`.
- [ ] **`SIAPP - diagnóstico.bat`** abre o console com cada passo (o que o `iniciar.bat` fazia antes).
- [ ] Se algum antivírus reclamar do `SIAPP.vbs`, anote qual e a mensagem.

## 0.46 — ícone do SIAPP

- [ ] A janela abre com o ícone novo na **barra de título** (canto superior esquerdo) e na **barra de tarefas**,
      não mais o do Python. Passe o mouse e confira que o SIAPP aparece separado de outros programas em Python.
- [ ] **Alt+Tab** mostra o ícone novo.
- [ ] Abra uma aba em janela própria (ex.: Mapa › abrir em janela): a janela nova também tem o ícone.
- [ ] No topo do SIAPP, o ícone aparece à esquerda do nome, alinhado.
- [ ] Depois da primeira abertura aparece **`SIAPP.lnk`** na pasta do SIAPP, com o ícone. Dois cliques nele abrem o
      SIAPP; botão direito › *Fixar em Iniciar* / *Fixar na barra de tarefas* também funciona. Pode copiá-lo para a
      Área de Trabalho.

## 0.45 — topos de várias fontes

- [ ] Ficha do **1-BRSA-1304-BA** › "Topos de formação — compare as fontes e escolha": colunas RFP e Calha (PAG), 10
      unidades; Pojuca em vermelho (453 × 459 m); o RFP em negrito (vale pela ordem do projeto).
- [ ] Mude Pojuca para "Calha (PAG)": o negrito passa para 459. Volte para "padrão".
- [ ] Num poço com AGP, transcreva um topo de uma formação do AGP com outra profundidade: as duas colunas aparecem, com
      a diferença; o AGP continua valendo até você escolher o transcrito.
- [ ] Interpretação › Seção: o 1-BRSA-1304-BA aparece entre os poços com topos (antes ficava de fora por não ter
      AGP). Com outro poço do Recôncavo que tenha topos (AGP ou transcritos), monte a seção: a coluna "fonte" do 1304
      mostra RFP.
- [ ] Dados › Dados consolidados › "Topos: qual fonte vale quando você não escolhe": suba a Calha para o primeiro lugar
      e salve; a ficha do 1304 passa a usar a calha nas unidades sem escolha.

## 0.44 — dados consolidados

- [ ] Dados › Dados consolidados: a tabela "No projeto" lista os 13 temas; confira alguns números (ex.: "AGP da
      ANP" com os poços de AGP lidos; "RFP (topos constatados)" com os 3 poços de formulários do `ambiente_teste`).
- [ ] A coluna "Onde é usado" bate com o que você vê no SIAPP? (ex.: a seção só com os topos do AGP.)
- [ ] Digite **1-FPA-1-BA** e "Ver o poço": abre o 1-BRSA-1304-BA, com RFP, calha, TFR, teste a cabo, PVT,
      checkshot e geoquímica nos temas certos.
- [ ] Na ficha de qualquer poço, o botão "Dados consolidados" leva direto ao poço nessa tela.

## 0.43 — geoquímica e apelidos

- [ ] Ficha do **1-BRSA-1304-BA** › "Geoquímica — isótopos de carbono do gás": 1.680–1.684 m, gás, δ¹³C
      **−47,39 / −31,61 / −27,38 ‰**, "gás termogênico; ordem normal". Na lista de documentos, a planilha traz o
      aviso do sinal duplo (`=--47.39`); confira na nota técnica (PDF da mesma pasta).
- [ ] "Também escrito como": **1-FPA-1-BA**, com a origem (o primeiro documento que gravou; 1FPA1BA e
      1-FPA-0001-BA são a mesma grafia para o SIAPP). Em Mapa › Destacar poços, 1-FPA-0001-BA cai no 1-BRSA-1304-BA.

## 0.42 — sísmica de poço (checkshot)

- [ ] Ficha do **1-BRSA-1304-BA** › "Sísmica de poço — tempo × profundidade (checkshot)": 23 níveis, de 90,6 a
      1.944 m; na última linha TWT **1.276,9 ms**, Vméd **3.032 m/s**, Vint **4.263 m/s**. Confira com a tabela
      "FULL PROFILE DATA" do relatório (`1-brsa-1304-ba_asr-3_field_report.pdf`, págs. 24 e 25).
- [ ] Os dois gráficos (TWT e velocidade intervalar × profundidade) descem com a profundidade.
- [ ] "Exportar a tabela (CSV)": o arquivo `exportacoes\1-BRSA-1304-BA\checkshot_tempo_profundidade.csv` abre no
      Excel com MD, TVD, TVDSD, Tcorr, TWT, Vméd, Vint.
- [ ] Perfis › um perfil do 1-BRSA-1304-BA: o mouse a 1.680 m mostra "TWT ≈ 1.148 ms".
- [ ] Na lista de documentos da ficha, o `_raw.sgy` aparece como "registro de campo (tiro a tiro)".

## 0.41 — perfis já processados pela operadora

- [ ] Abra o projeto (as famílias do levantamento são refeitas nessa abertura). Dados › Levantamento › Potiguar:
      a seção "Perfis já processados pela operadora" diz quantos poços têm Vsh/φ/Sw; "Listar os poços" mostra, entre
      outros, **1-BRSA-1348-RN** (PHIE, SW, VSH no `1-brsa-1348-rn_adic.las`).
- [ ] Mapa › Com a curva › "interpretação da operadora": só esses poços ficam no mapa.
- [ ] Baixe o 1-BRSA-1348-RN (o `_conv.las` e o `_adic.las`). Perfis › abra o `_adic.las` (PHIE, SW e VSH aparecem
      como "interpretação"); depois o `_conv.las` › Avaliação › marque um intervalo e calcule: abaixo do resultado
      aparece "Comparação com a interpretação da operadora", com as médias das duas.
- [ ] Mude o Rw e recalcule: a coluna do SIAPP muda, a da operadora não; diferença grande fica em vermelho.

## 0.40 — PAG (curvas de lama e gás, descrição de calha)

- [ ] Abra o SIAPP pelo `iniciar.bat` (ele instala `xlrd` e `openpyxl`). Confira na ficha do **1-BRSA-1304-BA**
      que a "Análise PVT" aparece (se não aparecia na 0.39, era a falta dessas bibliotecas).
- [ ] Ficha › "Topos pela descrição de calha (PAG)": Sao Sebastiao 9 m, Pojuca 459, Marfim 1.134, Maracangalha
      1.257, Candeias 1.527, Agua Grande 1.680, Itaparica 1.695, Sergi 1.704, Alianca 1.815, Embasamento 1.905,
      cada um com o topo do RFP ao lado (453, 1.132, 1.255…).
- [ ] Ficha › "Topos estratigráficos" (RFP): os topos sem nome mostram "≈ Pojuca (calha, 459 m)" etc.
- [ ] "Gás na lama (PAG)": 9 zonas, entre elas 1.683–1.694 m (8,5 × o fundo) e 874–882 m (50 × o fundo);
      "sem cromatografia". "Fluorescência e corte na calha": amostras da Água Grande com EP 20 %.
- [ ] "Salinidade da lama": 7 leituras (148.000 ppm a 530 m … 211.000 ppm), com o Rw de NaCl.
- [ ] Perfis › `1-BRSA-1304-BA_PAG_curvas.las`: HYDC aparece como gás total, DENS como peso da lama (não como
      densidade), ROP como taxa de penetração.
- [ ] Perfis › um perfil do 1-BRSA-1304-BA (sem AGP lido no projeto): a trilha "Litol. (calha)" aparece com a legenda;
      o mouse mostra a rocha e a formação.
- [ ] Avaliação: os intervalos "Gás na lama · …" (origem PAG) aparecem com os dos formulários; a nota do Rw traz
      a salinidade da lama.

## 0.39 — análise PVT

- [ ] Abra o projeto `ambiente_teste` e a ficha do **1-BRSA-1304-BA** › "Análise PVT — liberação diferencial
      (1.680–1.684 m)". Esperado: saturação **155,4 kgf/cm²** (152,4 bar), **Bo 1,4013**, **Rs 125,37 m³/m³**, µo
      0,79 cP; tanque 38,59 °API, RGO 117,83; três gráficos com a linha tracejada na saturação; 13 estágios.
      Confira contra a planilha.
- [ ] "Composição do fluido — liberação flash": 24 componentes, de N₂ a C20; C1 = 36,03 % no fluido do reservatório.
- [ ] Viabilidade › um campo que tenha um poço com PVT baixado (o 1-BRSA-1304-BA é exploratório: só vale se o
      cadastro da ANP o ligar a um campo): a nota dos fluidos diz "Análise PVT de laboratório…", o grau API vem
      "(PVT)", e na memória de cálculo Bo e Rs aparecem como "medido: PVT do poço…".
- [ ] Informe Bo à mão: a memória passa a dizer "informado pelo usuário".

## 0.38 — pressões (teste a cabo e TFR) e mais formulários

- [ ] Abra o projeto `ambiente_teste`. Na abertura, o SIAPP lê o `1-brsa-1304-ba_sft-2.dlis` e o
      `1BRSA1304BA_TFR.zip` do 1-BRSA-1304-BA, e de novo os formulários (leitor novo).
- [ ] Ficha do **1-BRSA-1304-BA** › "Pressões × profundidade": 8 estações do teste a cabo (círculos azuis), os PT e TC
      do RFP (quadrados laranja) e a estática do TFR (quadrado vermelho); a lama em círculos cinza. Confira na tabela:
      1.681,21 m → **167,70**; 1.754,83 m → **174,98** kgf/cm²; todas "estabilizada" (a de 1.728,5 m "quase estável").
- [ ] Ponha as quatro estações de 1.681–1.688 m no grupo **A** e as de 1.717–1.755 m no **B** → **Calcular
      gradiente**. Esperado: A ≈ **0,70 g/cm³, óleo**; B ≈ **1,05 g/cm³, água**; contato ≈ **1.694 m** (linha
      vermelha no gráfico).
- [ ] Botão "curva" numa estação: o gráfico pressão × tempo mostra a lama, as quedas dos pré-testes e o patamar
      (linha tracejada vermelha).
- [ ] Bloco "Teste de formação TFR-01 — relatório": estática **168,88 kgf/cm²** a 1.683,13 m, **k = 258 mD**,
      skin **7**, IP 8,4, 36,6 °API, 83,5 °C; quatro fluxos (F1 e três aberturas no F2). Botão do manômetro
      **30768 (usado na interpretação)**: curva de ~176 h com os dois fluxos e as duas estáticas.
- [ ] Na mesma ficha: "Relatório de Descoberta", "Relatório de Reentrada 1" (motivo, operações, resultado) e
      "Perfilagens realizadas" (50 linhas: as convencionais com intervalo, as SFT e ASR com a profundidade de cada
      ponto). Nenhum formulário "não lido".
- [ ] Perfis › clique no `1-brsa-1304-ba_sft-2.dlis`: a mensagem diz que o arquivo é indexado por tempo e manda
      para a ficha (antes: erro de "unidade desconhecida").
- [ ] Avaliação num perfil do 1-BRSA-1304-BA: a nota do Rw inclui "83,5 °C" (TFR) e "178 °F" (sonda a cabo).

## 0.37 — formulários da ANP (RFP, RFCP, Perfuração)

- [ ] Abra o projeto `ambiente_teste` (que já tem os formulários de 1-BRSA-1304-BA, 3-BRSA-1151-RN e 1-AURI-12-RN
      baixados). A tela de abertura mostra "Lendo os dados do poço nos formulários da ANP" por um instante.
- [ ] Mapa › ficha de **1-BRSA-1304-BA** › "Formulários da ANP": três documentos lidos (Relatório Final de Poço,
      de Completação e de Perfuração). Confira na tela contra o PDF (botão "Ver"):
      prof. final do sondador **1.944 m**, do perfil **1.948,5 m (cota −1.854,4)**, mesa rotativa **90,6 m**;
      12 topos (sem nome no formulário: aparece o aviso); teste **TFR 1.680–1.684 m, óleo, 36,6 °API,
      88,5 m³/d, 168,9 kgf/cm²**; temperaturas **110, 178 e 191 °F**; canhoneado **FM. AGUA GRANDE
      1.679–1.693,5 m**, HSD, 5 tiros/pé.
- [ ] Na mesma ficha, embaixo: "Também escrito como" inclui **1-FPA-1-BA** (a sigla antiga do RFCP). No mapa, em
      "Destacar poços", digite 1-FPA-1-BA e clique em Destacar: o destacado é o 1-BRSA-1304-BA.
- [ ] Ficha de **1-AURI-12-RN**: os topos têm nome (FM BARREIRAS… FM PENDÊNCIA) e diferença prevista × constatada;
      30 indícios (bloco fechado: clique para abrir); testes TCA-1 e TCA-2 com "FILTRADO/ ÁGUA FORMAÇÃO".
- [ ] Ficha de **3-BRSA-1151-RN**: observações do RFP e do RFCP; amostragem de calha (SEM AMOSTRAGEM, 9 X 9…);
      apelido 3-ARG-790-RN.
- [ ] Perfis › um perfil do 1-BRSA-1304-BA › Avaliação: na lista de intervalos aparece "Dos formulários da ANP"
      com a análise de perfis (1.679–1.693,5 m, ARENITO), o canhoneado e o TFR. Marque um e calcule.
- [ ] Na mesma tela, a nota de referência do Rw traz "No RFP: …" e o fluido de cada fase (quando o formulário de
      perfuração traz).
- [ ] No gráfico dos perfis do 1-BRSA-1304-BA: linhas marrons pontilhadas nos topos do RFP e faixa vermelha
      à direita entre 1.679 e 1.693,5 m.
- [ ] Botão "Ler os formulários de novo" na ficha: a mensagem diz quantos foram lidos.

## 0.36 — referência do GR, legenda da litologia, selo do download

- [ ] Dados › Catálogo: baixe um arquivo pequeno de um poço. O selo vai de "na fila" a "baixando" e termina em
      **"baixado"**, com o botão de abrir.
- [ ] Perfis › `1-brsa-1304-ba_raw-2.dlis` (Recôncavo) › Avaliação: GR limpo e GR argila em branco. "Procurar em"
      = arquivo inteiro, "Usar" = P5 e P95 → **Calcular**: o resultado mostra os dois valores e a trilha do GR
      ganha duas linhas tracejadas (limpo e argila).
- [ ] Troque para "mín. e máx." e calcule: os valores mudam e aparece o aviso dos picos. Troque para "janela" e
      informe topo e base: as linhas ficam só nesse trecho.
- [ ] "Só intervalos" com um intervalo todo de arenito: o SIAPP avisa (ou recusa) por falta de folhelho.
- [ ] Abra "Como o GR limpo e o da argila são escolhidos" e leia: está claro?
- [ ] Num poço com AGP (ex.: 1-AURI-12-RN), a legenda da litologia aparece embaixo dos perfis; o mouse numa classe
      mostra as rochas do AGP.

## 0.35.1 — conexão com o REATE

- [ ] Dados › Catálogo do REATE: conectar o **Recôncavo** (e a Potiguar). Conecta mesmo quando um dos dois servidores
      do portal está com defeito; o `siapp.log` registra "REATE: servidor com defeito … usando 200.237.2.134".
- [ ] Sem internet, conectar diz "Sem conexão com o REATE"; se os dois servidores estiverem fora, "O REATE está
      fora do ar" com o que cada um respondeu.

## 0.35 — comunidade: painel e biblioteca de interpretações

- [ ] Comunidade: a barra lateral tem **Contribuir**, **Painel de preenchimento** e **Biblioteca de interpretações**.
      A parte escolhida fica lembrada ao fechar o SIAPP.
- [ ] **Painel**: os números de poços com documentos, perfil, topos, dados transcritos, páginas revisadas,
      interpretações e produção, com a porcentagem. Escolha a bacia Potiguar no filtro (ou clique nela na tabela).
- [ ] "Quem contribuiu" mostra você (com o selo "você") e, se você aplicou a base ou importou um pacote, os outros
      autores. Passe o mouse nos cabeçalhos curtos: aparece o nome inteiro.
- [ ] "Onde ajudar": clique num poço — abre a ficha no mapa.
- [ ] **Perfis** › `1-AURI-12-RN_AIT_P.DLIS` › Avaliação de formação: **Calcular**, depois **Compartilhar na
      biblioteca…**: escreva um título (ex.: "Açu, Archie, Rw 0,05") e um comentário. Aparece o selo "na biblioteca".
- [ ] Mude o Rw e **Calcular** de novo (esta fica sem compartilhar).
- [ ] **Biblioteca**: a interpretação aparece agrupada pelo poço; embaixo, "Suas avaliações ainda não
      compartilhadas" com a segunda. Marque as duas e **Comparar as marcadas**: "Diferem em: Rw", a linha do Rw
      destacada e o net pay de cada uma no mesmo intervalo.
- [ ] Clique na interpretação: parâmetros (os estimados com "auto"), curvas, intervalos, comentário; "você tem
      este arquivo (mesmo hash)". **Refazer nos Perfis**: abre o arquivo com o intervalo dela marcado e os mesmos
      parâmetros; **Calcular** dá o mesmo net pay; **Comparar com a da biblioteca** põe as duas lado a lado.
- [ ] Buscar por "Archie" e pelo nome do poço; filtrar Origem = "Da base comunitária" (vazio, se não houver base).
- [ ] Contribuir › **Exportar pacote**: o resumo conta a interpretação; o JSON tem `"versao_formato": 3` e a
      lista `interpretacoes` (sem curvas). Importe o pacote em outra pasta de projeto: a interpretação aparece na
      biblioteca como "pacote"; **Desfazer** tira.
- [ ] **Tirar da biblioteca** (só nas suas): avisa se ela já foi num pacote exportado.
- [ ] Modo escuro: painel, biblioteca e comparação legíveis.

## 0.34 — mapa e seção

- [ ] Mapa, bacia Potiguar: clique em "só no cadastro" na legenda — esses poços somem (a legenda fica riscada e a lista
      diz quantos estão escondidos). Clique de novo: voltam. Dois cliques em "pasta no REATE": só esses. Clique em
      "com dados transcritos": só os que têm dados.
- [ ] **Destacar poços**: digite `7-GMR-13-RN, 1-AURI-12-RN`, escolha uma cor e "Destacar": ficam grandes, com o nome.
      Mude o filtro: continuam. "Enquadrar" e "Limpar".
- [ ] Ficha de um poço de Guamaré (com a produção do campo baixada em Dados › Produção da ANP): **Produção (ANP)** com
      acumulados e as linhas mensais de óleo, gás e água. Num poço de campo sem produção baixada: o atalho para baixar.
- [ ] **Desenhar a linha da seção**: clique A, um ponto no meio (faça uma curva) e B; dois cliques terminam. Os poços com
      topos aparecem numerados ao longo da linha. Mude a distância (km): a lista muda. **Abrir na Seção**: a seção monta
      na ordem da linha.
- [ ] Aba Seção › "desenhe a linha no mapa": vai para o Mapa já no modo de desenhar. Esc cancela.

## 0.33 — perfis e modo escuro

- [ ] Configurações › modo **escuro**. Mapa (legenda embaixo), Seção (figura e tabela), Bloco 3D (nomes dos poços,
      eixos, legenda e escala de cor), Perfis (cabeçalhos) e Documentos (página): texto escuro sobre branco, legível.
- [ ] Perfis: abra um DLIS com várias curvas. Os nomes nos cabeçalhos aparecem inteiros (quebram a linha) e as trilhas
      começam todas na mesma altura.
- [ ] **Sugerir para** "Saturação de água (Sw)": as curvas certas ficam marcadas; a explicação diz o porquê e o que falta.
      Teste também "Qualidade do poço".
- [ ] **Buscar curva**: digite "densidade" (acha RHOB/RHOZ) e um mnemônico.
- [ ] Arraste na vertical sobre o gráfico: a faixa amarela aparece enquanto arrasta, com topo, base e espessura.
- [ ] Passe o mouse no eixo de profundidade sobre uma linha verde tracejada: nome, fonte e qualidade do topo do AGP.
      Abra "O que são fonte e qualidade…" (Perfis, tabela da Seção e ficha do poço no Mapa).

## 0.32 — bloco 3D: RBF, qual método usar, aparência dos poços

- [ ] Interpretação › Bloco 3D: o painel tem os passos **1 Poços → 2 Interpolação → 3 Grade e unidades → 4 Montar**.
- [ ] Escolha os poços de um campo. Em **Qual método usar?**, troque o ambiente: em **Leque**, a RBF aparece como
      indicada; em **Fluvial**, a spline e a RBF como "evitar"; em **Rifte**, a linear. Clique num método para ver ou
      esconder os motivos.
- [ ] **Usar o indicado**: os métodos abaixo mudam (sem montar). Monte.
- [ ] **Comparar métodos**: a tabela tem RBF multiquádrica e inversa. Depois, a lista "Qual método usar?" passa a ter
      motivos "seus poços" (o que menos errou sobe).
- [ ] Parâmetros avançados com RBF: **Função** e **Raio**. Vazio = automático (o resumo do bloco diz o raio escolhido).
- [ ] **Aparência dos poços** (abaixo do visor): troque o marcador para cubo, a cor, a espessura e a cor do pay — muda na
      hora. Desligue a legenda. Feche e abra o SIAPP: a aparência continua. Exporte a figura PDF: com a mesma aparência.
- [ ] **Bloco fechado** com "Nos poços: pay": as trilhas dos poços de dentro aparecem por cima do bloco. Em "Poços por
      cima do bloco: nunca", voltam a ficar escondidas.
- [ ] Troque "Nos poços" para "só a linha" e monte de novo: continua "só a linha".
- [ ] Abra **O que é "deixar um poço de fora" e "comparar métodos"?** e confira se a explicação está clara.

## 0.31 — texto arrumado, revisão de página e busca por escopo

- [ ] Ao abrir o projeto, o índice de texto é refeito (passo "Refazendo o índice de texto"). Pode levar alguns segundos.
- [ ] Documentos → `7GMR_0013__RN_pasta_poco_pub.pdf`, pág. 27: o texto mostra "Setor de Avaliação" numa linha e
      "POÇO: …" numa linha. Clique em **Como o OCR leu** para comparar com o texto antigo (uma palavra por linha).
- [ ] Pág. 10 (revestimento/cimentação): campos do formulário na mesma linha. Abra **Possíveis erros**: palavras
      como `POCUMENTO → DOCUMENTO`, `adiiivos → aditivos`. Clique numa: o editor de correção abre com a sugestão.
- [ ] Numa página de gráfico ou manuscrita (ex.: 7AG, pág. 8), aparece o aviso **Texto pouco legível**.
- [ ] **Editar o texto** de uma página: arrume dois parágrafos e salve. Aparece o selo **revisado**, a lista mostra
      "1 revisada(s)" e a busca acha uma palavra que você digitou. Tente mudar de página antes de salvar: o SIAPP
      pede para salvar ou cancelar. **Voltar ao texto automático** (dois cliques) desfaz.
- [ ] Transcrever → tipo **Trecho do texto (citação)**: desenhe uma caixa em volta de um parágrafo; o texto aparece
      já arrumado. Salve e confira na tabela da página.
- [ ] Lista de documentos agrupada por bacia › poço, com o campo ao lado do poço. Filtre por **campo** (GUAMARÉ):
      "N de M documento(s) no filtro".
- [ ] **Buscar em** "só os do filtro ao lado" e busque `revestimento`: só documentos do campo. "Só o documento
      aberto": resultados em ordem de página.
- [ ] Clique num resultado: no painel aparece "achado 1 de N"; **próximo ›** (ou F3) vai ao seguinte, mesmo em outro
      documento; Shift+F3 volta.
- [ ] **ir à** 40 + Enter: vai para a pág. 40.

## 0.30 — abas novas, janelas, divisão, cores e configurações

- [ ] Abra o SIAPP: com o projeto já criado, ele **abre sozinho** e mostra a tela "Abrindo o projeto" com os
      passos. As cores são **Marinho e lima**.
- [ ] Abas: Projeto · Dados · Mapa · Documentos · Perfis · Interpretação · Viabilidade · Comunidade. Em **Dados**,
      as sub-abas Catálogo do REATE, Cadastro da ANP, Levantamento do acervo, Produção da ANP e Camadas geográficas.
      Em **Interpretação**, os botões Seção e Bloco 3D no alto da barra lateral. **Viabilidade** tem mapa próprio.
- [ ] **Dividir**: Mapa à esquerda e Documentos à direita. Arraste a divisória; dois cliques voltam à metade. Troque a
      aba da direita ("à direita") e os lados (⇄). Clique na aba da direita: ela passa para a esquerda.
- [ ] Na aba **Mapa** → **Abrir em janela**: o Mapa vira uma janela própria. Arraste para o outro monitor, maximize,
      encaixe com Win+←/→. Na principal, a aba aparece em itálico com "janela"; clicar nela traz a janela para a frente.
- [ ] Com Documentos numa janela própria, abra a ficha de um poço no Mapa e clique em **Ver** num PDF: o documento abre
      na janela de Documentos.
- [ ] Feche a janela do Mapa (ou "Voltar para a principal"): a aba volta. Deixe uma aba destacada, feche o SIAPP e abra
      de novo: as janelas voltam onde estavam (desligue em Configurações › "Lembrar o arranjo").
- [ ] **Recolher** a barra lateral (seta no canto): fica uma faixa com o nome; abre de novo pela seta. Continua recolhida
      depois de reabrir o SIAPP.
- [ ] **Engrenagem** → Configurações: troque a paleta, o modo (escuro) e o tamanho do texto; com uma aba destacada, as
      duas janelas mudam juntas. → **Diagnóstico**: versões, erros e tempos; **Copiar para enviar** e cole num e-mail.
- [ ] **Exportações** (no alto): as quatro pastas, com quantos arquivos; **Abrir** abre no Explorador.
- [ ] Clique na mensagem do rodapé: o histórico da sessão, com as mensagens inteiras.

## 0.29.1 — bacias misturadas e cores das correções

- [ ] Ao abrir o projeto, a ficha do `7-GMR-13-RN` (Mapa → clique no poço) mostra **só** "Potiguar · Categoria-7 ·
      Categoria-7_parte28" no portal REATE. No `siapp.json`, o histórico tem `reparou_catalogo` com quantos
      registros saíram.
- [ ] Catálogo → Potiguar → **Conectar** → clique em Categoria-7 e, antes de a lista aparecer, troque para Alagoas
      → **Conectar**. A lista da Potiguar não aparece sob Alagoas (o rodapé diz que ela foi guardada na Potiguar).
      Liste a Categoria-7 de Alagoas: ~510 poços, todos `-AL`.
- [ ] Documentos → abra uma página com OCR, role o texto até o meio, clique numa palavra errada, digite a forma
      certa → **Corrigir em todos os documentos**: o texto fica no mesmo ponto, a palavra aparece **azul** e pisca, e
      na imagem a palavra ganha um contorno azul (as corrigidas pelo dicionário, verde).
- [ ] Clique numa palavra e envie sem mudar nada: o editor explica que é igual ao lido (em vez de só o rodapé).

## 0.29 — API e densidade do gás nas pastas de poço

- [ ] Com pastas de poço de Guamaré baixadas (aba Catálogo) → Mapa → `GUAMARÉ` → **Medir as distâncias** → abra
      "Espaço poroso": o quadro **Nos documentos dos poços do campo** diz quantos poços, documentos baixados e com
      texto. Se houver pendentes: **Processar os documentos pendentes** (acompanhe na aba Documentos) e depois
      **Procurar de novo**.
- [ ] Valores lidos: cada um com poço, arquivo, página e o trecho lido. **abrir** leva à página na aba Documentos com
      "Transcrever" aberto e o tipo "Propriedade de fluido" preenchido. **confirmar** vira dado transcrito;
      **descartar** risca a leitura (e **voltar** desfaz).
- [ ] "Páginas que citam sem número legível": no 7-GMR-13-RN aparece a pág. 43 ("análise do óleo produzido", com os
      campos API e DENS.(CNTP) do formulário). **abrir e transcrever**, desenhe a caixa no valor, salve; volte e
      **Procurar de novo**: o API passa a "dado transcrito" e o campo Grau API mostra o valor em cinza.
- [ ] Calcular a viabilidade: na memória, a entrada API diz "dado transcrito: 7-GMR-13-RN (… p. 43) = …".

## 0.28 — Bo, Rs e Bg por correlação; blocos × gasoduto

- [ ] `GUAMARÉ`, sem Bo/Bg/Rs, com o **Grau API** do óleo preenchido (em "Espaço poroso") → Calcular: o espaço
      poroso tem valor e os avisos dizem "Estimados por correlação: Rs (Standing), Bo (Standing), Bg (Sutton +
      Papay)". Na memória, o bloco "Propriedades dos fluidos (correlações)" com cada conta (psia, °F, Rs, Bo, Tpc,
      Ppc, Z, Bg). Sem o API: só o Bg é estimado e falta "Bo (ou o grau API, para estimar)".
- [ ] "Estimar o que faltar" = não: volta a pedir Bo e Bg.
- [ ] **Blocos e campos × infraestrutura**: com Blocos exploratórios e Gasodutos de transporte baixados →
      **Medir todas** (alguns segundos): legenda com quantos blocos em cada faixa, tabela dos mais próximos (POT-T
      cruzados pelo Gasfor aparecem como "toca"), blocos coloridos no mapa. Filtre por `Potiguar`. Clique num nome:
      o mapa vai até ele. **CSV**: todas as áreas, com as fórmulas e as entradas do custo no cabeçalho.
- [ ] Troque Áreas para Campos de produção e Até para Dutos de escoamento: mede de novo.

## 0.27 — memória de cálculo, constantes e equações editáveis

- [ ] `GUAMARÉ` → **Calcular a viabilidade**: aparece **Memória de cálculo — passo a passo**. Abra: cada dado de
      entrada com a fonte (Np e Gp "Plano de Desenvolvimento (BAR/2021…)", custo "EPE PIG 2024…", f_fluido
      "padrão — estimativa do SIAPP…"); cada passo com a equação, a equação com os números e o resultado; a
      densidade do CO₂ com κ, α, a, b, A, B, Z… **Abrir a memória (HTML)**: a mesma página no navegador
      (Ctrl+P → PDF). Em `ambiente_teste\execucoes\viabilidade\` ficam o .html e o .json de cada execução.
- [ ] **Equações** → Custo do duto por km → "afim: parcela fixa + por polegada"; em **Parcela fixa** ponha 500.
      Calcular: o custo por km muda, e a memória marca "alternativa: afim…".
- [ ] Em Espaço — método simples, escreva a sua fórmula (ex.: `Np + 2 * Gp / gas_por_oe`): a caixa fica vermelha
      e o seletor vira "a minha fórmula". Calcular: a memória marca "fórmula do usuário". Escreva `Np * Zz`: a
      barra de status diz "variável desconhecida Zz".
- [ ] **Constantes** → Fator de custo do duto — CO₂ = 1,3: o texto do custo mostra ×1,3; os avisos dizem
      "1 constante(s) alterada(s)". **Voltar tudo ao padrão** limpa equações e constantes.
- [ ] Meça o campo de novo: equações e constantes alteradas voltam preenchidas (ficam guardadas no campo).

## 0.26 — viabilidade econômica

- [ ] **Mapa** → **Campo e infraestrutura** → `GUAMARÉ` → **Medir as distâncias**: abaixo aparece **Viabilidade
      econômica**, com CO₂, custo do PIG 2024 (488) e 8″. O texto embaixo diz "R$ 4,68 milhões por km (×1,2 …)".
- [ ] **Calcular a viabilidade** só com a produção: "Simples (PIBIC)" ≈ 1,65 milhão de m³ de óleo equivalente
      (acumulada do PD, BAR/2021); poroso e molécula dizem o que falta. Na tabela, UPGN a 2,7 km ≈ R$ 13 mi de
      duto, ≈ R$ 7,7 por m³ oe; termelétrica (★, origem do CO₂) a 43 km ≈ R$ 201 mi, ≈ R$ 122 por m³ oe.
- [ ] Abra **Espaço poroso** e **Pela molécula**, preencha Bo, Bg, Rs do campo e P/T (ou só a profundidade) →
      Calcular: os três métodos com valor e a capacidade em Mt de CO₂. Troque o fluido para H₂: aparece R$/MWh e
      o ★ vai para os projetos de hidrogênio (se a camada estiver baixada).
- [ ] Meça de novo o campo: os parâmetros voltam preenchidos. **CSV** → `exportacoes\producao\viabilidade_guamare.csv`.
- [ ] Troque a referência de custo (PIG 2019 — relevo plano): 325; digite outro valor: a referência vira
      "informado por mim".

## 0.25 — camadas no mapa e campo × infraestrutura

- [ ] **Mapa** → em "Camadas geográficas", depois de baixar, aparece **Mostrar no mapa**: marque gasodutos de
      transporte, dutos de escoamento, UPGNs e campos de produção. Clique num gasoduto: diâmetro, transportadora.
- [ ] **Campo e infraestrutura** → `GUAMARÉ` (com a produção baixada no Bloco 3D) → **Medir as distâncias**: polígono
      "ANP — vértices"; Gasfor e escoamento "no campo", UPGN a ~2,7 km, city gate e termelétrica a ~43 km; depleção
      do PD: óleo 10,1%, gás 42,2%. No mapa, o campo em amarelo e linhas tracejadas até cada feição. **CSV**.
- [ ] Um campo sem produção baixada: usa a camada Campos de produção (ou os poços) e avisa que falta o PD.

## 0.24 — produção da ANP, camadas e um campo num clique

- [ ] **Bloco 3D** → Escolher "os poços de um campo" → troque o **Campo** para `ESTREITO`: os poços vêm sozinhos.
      **Montar este campo**: o bloco aparece com o título "Campo de Estreito" e a escala de reservatório.
- [ ] **Produção do campo (ANP)**: o campo já vem preenchido. Período "últimos 5 anos" → **Baixar a produção**
      (a barra de status mostra arquivo por arquivo; ~60 MB na primeira vez). O quadro mostra a soma do período
      (óleo, gás, água, injeção de vapor), o último mês, as zonas (ALG, AÇU…) e o PD 2019 (óleo in place 133,35
      milhões de m³, acumulada 16,26 até 31/12/2018; 2025 poços perfurados).
- [ ] Baixe de novo: termina em segundos (cópia local em `ambiente_teste\fontes\anp\producao\`). Troque para
      `GUAMARÉ` e baixe: só baixa o que faltar (os arquivos nacionais já estão guardados). **CSV**: dois arquivos
      em `exportacoes\producao\`.
- [ ] **Cancelar** no meio de um "todo o histórico": para, e o que já veio fica.
- [ ] **Mapa** → **Camadas geográficas**: as marcadas por padrão (gasodutos de transporte e escoamento, UPGNs,
      termelétricas, campos, blocos, dutos e portos do IBGE…). **Baixar as marcadas**: cada uma diz "baixada em …
      · N feições". **Abrir a pasta** → `sig\epe\epe_gasodutos_transporte.geojson`; no **QGIS**, arraste o
      GeoJSON e o shapefile de `sig\anp\anp_campos_producao\` — caem no lugar (SIRGAS 2000). Nordestão e Gasfor
      aparecem saindo de Guamaré.
- [ ] (0.24.1) **Hidrogênio verde: unidades e projetos** já vem marcada: baixada, diz "29 feições (2 sem coordenadas
      na fonte)"; no QGIS, os pontos se concentram em Pecém (CE), Suape (PE), Açu (RJ) e Rio Grande (RS).

## 0.23 — interpolação e escala

- [ ] **Bloco 3D**: a **Escala** abre em "reservatório": o quadro **Interpolação** mostra spline nos topos e
      nas espessuras, IDW nas propriedades, bloco fechado topo a topo; o texto embaixo explica o método.
      Clique em cada método: a explicação muda ("Bom para: …").
- [ ] Troque para **bacia**: escolha vira "todos da bacia", corte de 15 km, tendência + krigagem; em
      **Parâmetros avançados** aparecem variograma, alcance, azimute, razão e grau (passe o mouse: o que cada
      um faz). Mexa em qualquer campo: a escala vira "personalizada".
- [ ] `ESTREITO`, escala reservatório → Montar: o resumo diz "por spline de placa fina"; **Bloco fechado**:
      "topo a topo · spline de placa fina".
- [ ] **Comparar métodos**: em segundos, a tabela com 6 colunas (mediana / 68%), negrito no menor de cada
      unidade e o sugerido (no Estreito, tendência + krigagem ~9 m contra 15 m da linear). **Figura → PDF**:
      um símbolo por método, cheio = o melhor da linha. **CSV**.
- [ ] **Usar o melhor e montar de novo**: o formulário troca os métodos e o bloco é montado de novo.
- [ ] Monte com tendência + krigagem (escala bacia, mas com os poços do campo) → **Colorir o topo de**
      Jandaíra **por incerteza do topo**: claro nos poços, escuro longe (σ de ~3 a ~17 m).
- [ ] Reabra um bloco em *Blocos anteriores*: a interpolação dele volta para o formulário; um bloco da 0.22
      volta como linear por espessuras.
- [ ] Bacia inteira (Potiguar): **Comparar métodos** leva ~3 min (a barra de status diz qual método está
      rodando); o sugerido é a linear por espessuras (~15 m), a spline topo a topo fica perto (~16 m).
- [ ] Modo de escolha "um campo": os campos de poço/raio e de bacia não aparecem.

## 0.22 — saídas do bloco

Abra **Saídas do bloco** (embaixo do visor) num bloco do `ESTREITO`.

- [ ] **Exportar os mapas** → pasta `exportacoes\blocos\bloco_…_mapas\`: um `.tif` por mapa (terreno,
      topo_…, isopaca_…), o XYZ e o LEIA-ME. No **QGIS**: arraste `topo_acu.tif` — cai no lugar certo
      (SIRGAS 2000 / UTM 24S), cores pela cota; o XYZ abre como texto delimitado (`;`).
- [ ] **Simulador**: a prévia mostra a grade (ex.: 232 × 78 × 15 = 271.440 células, teto 275.625). Desmarque
      uma formação ou mude Camadas/Célula: a prévia muda. **Exportar o .DATA**.
- [ ] No **tNavigator**: abra o `.DATA` da pasta `bloco_…_eclipse\`. A grade aparece no lugar, uma região
      por formação (FIPNUM), os poços (fechados). O deck roda com os valores provisórios (veja o LEIA-ME:
      permeabilidade, PVT, curvas relativas e contatos marcados para trocar).
- [ ] **Volumetria**: a tabela mostra área, espessura média e volume de rocha; onde há avaliação de
      formação, N/G e φ aparecem em cinza (passe o mouse: "da avaliação (n poços)"). Digite Sw e Bo numa
      formação e **Calcular**: volume poroso, hidrocarboneto e óleo in place. Com E = 0,02 e ρ = 650:
      capacidade de CO₂ em Mt. **CSV**.
- [ ] **Exportar o .glb** → `bloco_….glb`. No **PowerPoint**: Inserir → Modelos 3D → Este dispositivo: o bloco
      aparece colorido e gira com o mouse.

## 0.21 — validação cruzada e prognóstico

- [ ] **Bloco 3D** → `ESTREITO` → Montar → **Deixar um poço de fora**: em segundos, o quadro "Validação
      cruzada" com o resumo (metade dos erros até ~15 m), a tabela por unidade e a tabela por distância.
- [ ] Passe o mouse no disco de um topo de um poço: "sem este poço: bloco fechado … (erro …)".
- [ ] **CSV** e **Figura → PDF** da validação em `exportacoes\blocos\bloco_…_validacao.*`.
- [ ] Feche e reabra o bloco em *Blocos anteriores*: a validação volta junto.
- [ ] **Clicar no bloco** → clique num ponto entre os poços (sem arrastar): o quadro "Prognóstico" com a
      coluna prevista (topo, profundidade abaixo do terreno, ±, espessura) e um pino vermelho no visor.
- [ ] Escreva `-5,40; -36,85` e **Prever** (ou Enter). **CSV** do prognóstico. **Limpar** tira o pino.
- [ ] Bacia inteira (Potiguar, Cat. 1): a validação leva ~15 s; o aviso "Topos abaixo do fundo do poço"
      lista os poços com o topo estimado (ex.: 1-JD-2-RN); a base do bloco fica perto de −4.700 m.

## 0.20 — bloco fechado

- [ ] **Bloco 3D** → `ESTREITO` → Montar → botão **Bloco fechado**: um bloco opaco com paredes retas,
      Barreiras (laranja) no topo, Jandaíra aflorando perto do 1-SS-1-RN e do 1-RP-3-RN, embaixo Açu,
      Alagamar e Embasamento até a base em −610 m. O resumo diz a base e a referência.
- [ ] A lista de unidades mostra área, espessura máxima, volume (km³) e % extrapolada.
- [ ] **Corte** → o quadrante sudoeste some e as tampas mostram as camadas por dentro; troque o quadrante
      e mova **O–L** e **S–N**.
- [ ] **Afastar as camadas**: as camadas se separam; os poços somem. Volte a zero.
- [ ] Na aba Seção, ponha 3 poços do Estreito; volte e marque **Seção A–A′**: parede pelos poços, de borda
      a borda, com A e A′; o bloco fica translúcido.
- [ ] Com margem de 2 km: a faixa da margem aparece **mais clara** (extrapolada).
- [ ] **Base do bloco fechado** = −1000 → Montar: o Embasamento vai até −1000 m.
- [ ] **Figura → PDF** no modo bloco fechado, com corte: as tampas e os poços no quadrante tirado.
- [ ] **Superfícies** volta ao modo anterior (opacidade 0,85), sem montar de novo.
- [ ] Um bloco montado na 0.19 (em Blocos anteriores) abre só no modo Superfícies.

## 0.19 — bloco 3D, etapa 2

Antes: levantar a Potiguar de novo (Cat. 1 basta) com **Ler os dados direcionais** marcado
(já vem marcado) — lê só os arquivos de trajetória, ~5 KB por poço.

- [ ] O resumo do levantamento ganha "Dados direcionais (trajetória)": no portal, lidos, com trajetória.
- [ ] **Bloco 3D** → em volta do `1-FG-2D-RN`, 15 km → Montar. O 1-FG-2D-RN aparece curvo (afasta ~1 km
      para o norte); passe o mouse: "trajetória dos dados direcionais · afastamento 1.052 m".
      O aviso lista os poços com trajetória.
- [ ] Sem ter levantado de novo: escolha os poços e **Ler as trajetórias**; depois monte de novo.
- [ ] **Nos poços** → *indícios de óleo e gás (AGP)*: trechos verdes (óleo) e vermelhos (gás) ao
      longo dos poços, com legenda no canto.
- [ ] Faça uma avaliação de formação (aba Perfis) num poço do bloco, no intervalo de uma formação, e
      monte o bloco de novo: **Nos poços** → *pay (avaliação de formação)* mostra não reservatório /
      reservatório / pay / pay com indício de gás.
- [ ] Com 3 ou mais poços avaliados na mesma formação: **Colorir o topo de** → a formação → por HPV:
      superfície em azul claro→escuro com a escala; as outras ficam translúcidas. Troque para N/G, φ, Sw.
      Com menos de 3: só as esferas coloridas nos poços ("só nos poços").
- [ ] **Figura → PDF** (e SVG, PNG): a mesma vista em projeção ortográfica, estilo artigo, em
      `exportacoes\blocos\bloco_…_figura.pdf`. Gire o bloco e exporte de novo: a figura acompanha.

## 0.18 — bloco 3D

Antes: AGPs lidos (Cat. 1 da Potiguar basta).

- [ ] **Bloco 3D** → Escolher *os poços de um campo* → `ESTREITO` → **Trazer os poços** (14) →
      **Montar o bloco**. Aparecem os poços, as superfícies de Barreiras, Jandaíra, Açu, Alagamar
      e Embasamento e o resumo "contorno dos poços 149,4 km²".
- [ ] Girar com o mouse, aproximar com a roda; **De cima** mostra o mapa dos poços; a seta do
      norte acompanha.
- [ ] **Exagero vertical**: de 1× (real) a 60×. **Opacidade**: ver as superfícies de baixo.
- [ ] Desmarcar *Formação Jandaíra* na lista: a superfície e os discos somem.
- [ ] Passar o mouse num disco: poço, unidade, profundidade e cota do topo.
- [ ] Avisos embaixo: Ponta do Mel em 1 poço (sem superfície); onde duas superfícies se cruzam.
- [ ] **PNG**: `exportacoes\blocos\bloco_….png` com legenda e carimbo. **CSV**: topos e grade.
- [ ] *Todos da bacia* → Potiguar, com "Esconder onde o poço mais próximo está a mais de 15 km":
      o bloco regional (429 poços; o `1-BRSA-264-ES` fica de fora com aviso). Os nomes vêm
      desligados (muitos poços).
- [ ] *Em volta de um poço*: `1-BRSA-276-RN`, 10 km. *Os poços da aba Seção*: a lista da Seção.
- [ ] Margem 1 km num campo: a superfície passa um pouco do contorno (valor do poço mais próximo).
- [ ] **Blocos anteriores**: reabre sem recalcular.

## 0.17 — esquemas de ferramentas

Antes: o levantamento da Potiguar já feito (Cat. 1 basta). Sem marcar nada novo.

- [ ] **Mapa** → ficha do `1-AURI-12-RN`: seção **Esquemas de ferramentas (2)** — `AIT_tool`
      como *Perfil de resistividade* e `RFT_tool` como *Teste de formação a cabo*, pelo nome.
- [ ] Em **No acervo do REATE**, embaixo de cada arquivo: `AIT_P` → *passada principal*,
      `AIT_R` → *passada repetida*, `RFT1`…`RFT8` → *Teste de formação a cabo · corrida N*.
- [ ] **Ler os esquemas (OCR)**: na primeira vez baixa o modelo de OCR em inglês (~4 MB).
      Depois de alguns segundos o `AIT_tool` vira *Perfilagem convencional* com as ferramentas
      (HGNS, HILTB, MCFL, HRCC, DSLT, HAIT), "Mede: raios gama, nêutron, densidade…",
      Schlumberger, Ø máx. 4,63". Passe o mouse num código: nome, como foi lido, o que mede.
- [ ] **Abrir o PDF**: abre a cópia em `ambiente_teste\esquemas\Potiguar\1-AURI-12-RN\` —
      confira se as ferramentas batem com o desenho.
- [ ] Outros poços para olhar: `8-PV-14-RN` (Tucker: GRT + FTT = testador), `3-BRSA-590-RN`
      (FMI + GPIT = imagem), `7-CAM-1130-RN` (PDF com texto: lê sem OCR).
- [ ] **Perfis**: um DLIS baixado de um poço com esquema mostra o rótulo na lista e, aberto,
      "Corrida: … · ferramentas: …" embaixo do título.
- [ ] Levantamento com **Ler os esquemas de ferramentas** marcado numa categoria pequena: a
      etapa 4 aparece na barra e o resumo ganha "Esquemas de ferramentas" por tipo.
- [ ] Sem internet: o botão ainda lê os PDFs com texto e avisa que faltou o OCR.

## 0.16 — seção no estilo clássico

- [ ] **Seção** → Estilo **clássico (indústria)** (já vem marcado) → montar a seção de Estreito
      (A = `1-SP-2-RN`, B = `1-FL-1-RN`, 3 km), nivelada no topo do Açu.
- [ ] Cada poço com a coluna litológica em padrões (calcário em tijolo no Jandaíra, arenito
      pontilhado no Açu, embasamento em cruzes), escala de profundidade medida e faixa da formação.
- [ ] Entre poços: corpos em pastel com "Fm. Jandaíra", "Fm. Açu"…; linha vermelha do DATUM.
- [ ] No topo: símbolo de cada poço (óleo / seco), MR e PF, distâncias, A (W) e A′ (E).
- [ ] Embaixo: legenda só com o que aparece, mapa de localização com A–A′ e o carimbo
      (seu nome sai em "Elaboração" se estiver preenchido na aba Comunidade).
- [ ] Estilo **moderno** → montar: a versão anterior, colorida. Em **Seções anteriores**, cada
      uma reabre no seu estilo.
- [ ] **PNG** e **PDF**: os padrões de rocha aparecem iguais à tela.

## 0.15 — seção estratigráfica

Antes: levantar a Potiguar (pelo menos a Cat. 1) com **Ler os AGPs** na 0.14.1.

- [ ] **Seção**: o texto do topo diz quantos poços têm topos no AGP. Digite `1-SP-2-RN` e
      **Adicionar**; depois, pela ficha de outro poço (aba Mapa), **Adicionar à seção**.
- [ ] **Poços ao longo de uma linha**: A = `1-SP-2-RN`, B = `1-FL-1-RN`, 3 km → **Buscar**: ~16
      poços do campo de Estreito, em ordem.
- [ ] **Montar a seção** (cota, formações): colunas Jandaíra (azul), Açu (laranja),
      Alagamar, Embasamento; faixas e linhas entre vizinhos; tooltip com topo, cota e fonte.
- [ ] Eixo **nivelado** no topo da **Formação Açu**: o topo do Açu fica reto em 0.
- [ ] **Unidades: membros e camadas**: aparecem Açu 1–4, Galinhos, Upanema, Ponta do Tubarão
      (nos poços que têm).
- [ ] Um perfil (DLIS/LIS) de um desses poços aberto na aba Perfis → montar de novo: a
      curva GR aparece ao lado da coluna, em cota.
- [ ] Avisos abaixo da figura (saltos de topo entre vizinhos) e tabela **Topos usados**.
- [ ] **SVG / PNG / PDF / CSV** → **Abrir a pasta**: os quatro em `exportacoes\secoes\`; o PNG
      serve para o artigo (300 ppp); o CSV abre no Excel.
- [ ] **Seções anteriores**: clicar reabre a seção sem recalcular.
- [ ] `execucoes\secao_….json` tem os poços, os parâmetros e cada topo com a fonte.

## 0.14.1 — AGP no leiaute novo

- [ ] **Mapa → Levantamento do acervo**: Potiguar, **Cat. 1**, **Ler os AGPs**, **Levantar** de
      novo. A etapa 3/3 passa rápido (relê da cópia local, sem baixar) e o resumo mostra os
      AGPs lidos subindo de ~366 para ~438 e nenhum "Não parece um AGP".
- [ ] Ficha do **1-BRSA-276-RN**: unidades (Jandaíra, Açu, Alagamar, **Camadas Ponta do
      Tubarão**, Pendência), nome antigo **1-TRO-1-RN**, corridas com Rm/Rmf/BHT.
- [ ] Ficha do **1-AE-1-RN** (leiaute antigo): "Camadas Ponta do Tubarão" com nome por extenso.
- [ ] Ficha do **1-BRSA-264-ES**: aviso de que o AGP estava na pasta do 1-BRSA-354-RN.
- [ ] Perfis de um 1-BRSA com DLIS: trilha **Litol. (AGP)** com a litologia interpretada.

## 0.14 — AGP (dados gerais do poço)

- [ ] **Mapa → Levantamento do acervo**: Potiguar, **Escolher categorias…** → só **Cat. 1**,
      **Ler os AGPs** marcado, **Levantar**. A barra passa por 1/3, 2/3 e **3/3 · Lendo os AGPs**.
- [ ] No fim, o resumo mostra quantos AGPs existem, quantos foram lidos, quantos têm topos e
      quantos estavam na pasta de outro poço.
- [ ] Ficha do **1-FL-1-RN** (ou outro pioneiro): seção **AGP — dados gerais do poço** com
      mesa rotativa, tabela de unidades (Jandaíra, Açu, Embasamento…), corrida com Rm/Rmf em °F
      e **Abrir o AGP** abrindo o texto.
- [ ] Ficha do **3-AP-10-RN**: aviso de que o AGP da pasta é de outro poço.
- [ ] **Perfis** → um perfil de poço com AGP: linhas tracejadas verdes nos topos, nome da
      unidade no eixo, trilha **Litol. (AGP)** colorida; o mouse mostra a rocha.
- [ ] **Avaliação de formação**: "Do AGP" lista as formações e zonas (desmarcadas); marcar
      uma e **Calcular** funciona como um intervalo seu. A caixa cinza mostra Rm/Rmf/BHT.
- [ ] **Exportar CSV** do levantamento: aparece também `Potiguar_topos.csv`.
- [ ] Repetir o levantamento: os AGPs já lidos não são baixados de novo.
- [ ] Opcional (para o artigo): levantar a Potiguar inteira com AGP e anotar tempo e totais.

## O que continua valendo das versões anteriores

- Catálogo em tempo real das 24 bacias, junção das subpastas "parte", árvore do poço com tamanhos.
- Download retomável (cancelar no meio e pedir de novo continua de onde parou), registro de procedência.
- OCR de documentos escaneados, busca tolerante a erro de OCR, atalhos de palavras-chave.
- Correção global de número é recusada ("87" → "83" estragaria valores certos em outras páginas).
