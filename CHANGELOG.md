# Histórico de versões

Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/);
versões seguem [Versionamento Semântico](https://semver.org/lang/pt-BR/).
Enquanto a versão for 0.x, a interface e os formatos de arquivo podem mudar.

## [2.5.0] — em preparo
### Novidades
- **Análises especiais de testemunho na ficha do poço.** O SIAPP agora lê as planilhas de petrofísica avançada do REATE. As que você já
  baixou são lidas sozinhas ao abrir o projeto.
  - **Permeabilidade relativa**: como a rocha deixa passar água, óleo e gás quando estão juntos, e quanto sobra preso nela.
  - **Pressão capilar**: a curva de cada amostra. Nos ensaios que a trazem, também a pressão de entrada, que ajuda a julgar um folhelho.
  - **a, m e n**: os valores medidos em laboratório para calcular a saturação de água.
  - O SIAPP avisa quando os números da planilha não combinam, como uma curva que volta ou uma vírgula perdida. Ele não corrige nada.
  - Dá para exportar as curvas em CSV.
- **a, m e n do laboratório na avaliação de formação.** Em Perfis, os valores medidos aparecem ao lado dos campos. Sem medida no poço, aparecem os
  de outros poços da bacia. Só entram na conta se você clicar em **Usar**.
- **CO₂ e hidrogênio.** Uma tela nova em Geologia e Reservatório para ver que formações de uma bacia poderiam guardar CO₂ ou hidrogênio.
  - Para cada formação, ela junta profundidade, espessura de reservatório, porosidade, permeabilidade, salinidade, pressão, temperatura e a rocha
    selante que fica em cima. Tudo sai do que o projeto já leu nos poços.
  - Cada valor aparece ao lado de limites publicados, com a fonte. A tela conta o que está a favor, o que pede atenção e o que está sem dado.
  - Você pode mudar os limites, usar os seus próprios valores e guardar a sua conclusão. O SIAPP não decide.
  - Mostra a que profundidade o CO₂ fica denso na bacia e quanto CO₂ caberia por km², com a faixa de incerteza.
  - Tem memorial de cálculo, os valores poço por poço e exportação em CSV.
- **Viabilidade: custo completo por tonelada.** Além do duto, a conta agora soma poços, compressão, operação e energia.
  - Uma tabela mostra cada parte do investimento e do custo por ano, e a tela diz o que não entra.
  - Poços novos, anos, taxa e câmbio ficam em Ajustes avançados. **Atualizar o câmbio** busca a última cotação do Banco Central.
  - Vale também em **Comparar campos**, inclusive para os campos que a infraestrutura já cruza.
- **Viabilidade: quanto o número pode mudar.** O SIAPP refaz a conta mil vezes, mudando o que ele supôs, e mostra o baixo, o médio e o
  alto. **O que mais pesa** diz qual valor vale a pena descobrir primeiro.
- **Viabilidade: usa o que já foi lido nos poços.** Profundidades, pressões e temperaturas dos documentos do campo entram na conta no
  lugar dos valores típicos, com o poço e o documento de cada uma. Dá para desligar.
- **Viabilidade: novos avisos.** O SIAPP avisa quando a maior parte do espaço vem de água produzida, quando o duto é pequeno para a vazão e
  quando há poucos poços para um campo grande.
- **Viabilidade no mar.** O custo do duto passa a usar referências de dutos no mar, e a temperatura do reservatório conta a partir do
  fundo do mar.
### Mudanças
- **A massa que o campo comporta ficou menor.** O SIAPP supõe agora que 75% do espaço é aproveitado, e não 100%, com base em estudo publicado
  sobre campos de óleo e gás. Se você tinha informado a eficiência, vale a sua.
### Correções
- **Viabilidade: profundidade dos poços no cadastro da ANP.** Milhares de poços têm a profundidade vertical escrita como cota negativa, e a conta
  os deixava de fora. Agora eles contam, e valores com erro de digitação são ignorados. Mais campos passam a ter resultado.

## [2.4.0] — 2026-12-30
### Novidades
- **A barra do alto agora é por área, sem números.** As telas de um mesmo assunto ficam juntas:
  - **Dados** abre Acervo e Documentos. **Geologia e Reservatório** abre Correlação, Modelagem e Rocha geradora.
  - **Mapa**, **Perfis**, **Viabilidade** e **Comunidade** têm botão próprio. O menu Mais deixou de existir.
  - Cada item do menu diz em uma linha o que a tela faz, e a área mostra qual delas está aberta.
  - Ctrl+1 a Ctrl+6 continuam abrindo as mesmas telas de antes.
- **Início por área.** Os módulos seguem a mesma divisão da barra, e a Rocha geradora e a Viabilidade também mostram como estão no projeto.
- **Ajuda e Tito em dia.** Como usar o SIAPP ganhou os assuntos **Geofísica** (linha sísmica, sismograma, temperatura, gravimetria e
  magnetometria) e **Rocha geradora**. O Tito passou a dar dicas também sobre isso e sobre as falhas.
- **Rocha geradora.** Uma tela nova para ver que formações de uma bacia podem ter gerado petróleo. O SIAPP baixa do REATE as análises de
  carbono orgânico (COT) e pirólise da bacia inteira, num arquivo pequeno, e liga cada amostra à formação pelos topos do poço.
  - **Comparar as formações**: quantas amostras de cada uma são ricas em matéria orgânica (COT) e quantas já esquentaram (Tmax). Ordene por qualquer coluna e busque pelo nome. Clique numa
    formação para ver as amostras por profundidade, o tipo de matéria orgânica e, em algumas bacias, o que a ANP publica sobre ela.
  - **Ler um poço**: COT, IH e Tmax por profundidade, ao lado das formações. Passe o mouse num gráfico para ver os valores da amostra.
  - O SIAPP não decide por você. Os limites são seus, dá para ver só testemunho, e **A sua conclusão** fica guardada com o seu nome.
  - A tela conta as amostras que ficaram sem formação e por quê. Quanto mais AGPs lidos, menos ficam de fora.
  - Dá para exportar as tabelas em CSV e abrir o memorial de cálculo. Vale para 23 bacias; o Pantanal não tem essa planilha no REATE.
- **Rocha geradora no Mapa.** Em Mapa, colore os poços pelo COT, pelo IH ou pelo Tmax de uma formação. Poço com poucas medidas aparece só
  com o contorno, e o SIAPP não pinta entre os poços.
- **Geoquímica na ficha do poço e em Perfis.** A ficha mostra os valores típicos por formação. Em Perfis, COT, IH e Tmax aparecem ao lado
  das curvas, na mesma profundidade.
- **Topos dos poços em cima da sísmica.** Abra uma linha sísmica, ponha-a no mapa e veja, na própria seção, em que tempo está cada formação.
  - **Poços na linha**: os topos dos poços perto da linha. Escolha a formação e passe o mouse para ver a profundidade e o tempo.
  - **Tempo de cada poço**: diz se o tempo foi medido no poço ou emprestado de um vizinho, a que distância e com que erro. Você pode trocar.
  - **Ajustar com o sismograma**: o sismograma do poço ao lado da linha. Mova-o até bater e guarde o ajuste, que vale para a linha toda.
  - O SIAPP agora lê a tabela de tempo dos AGPs, que poucos poços têm. Os AGPs que você já baixou são relidos sozinhos.
  - A linha lembra o sistema de coordenadas que você confirmou. Há também o memorial de cálculo.
- **Mais poços com sismograma no tempo certo.** O Sismograma sintético, em Perfis, usa a tabela de tempo do AGP quando não há sísmica de poço.
- **Tabelas iguais em todas as telas.** As tabelas do SIAPP seguem agora o mesmo desenho, com números à direita e linhas mais arejadas.
  - Clique no título de uma coluna para ordenar. Outro clique inverte, e o terceiro volta à ordem original. Quem não tem valor fica no fim.
  - Tabelas com 15 linhas ou mais ganham um campo de busca e dizem quantas linhas têm.
  - Ficam na ordem de leitura as tabelas do memorial de cálculo, a de topos da Correlação e as divididas em partes.
### Correções
- **Perfis DLIS que o SIAPP recusava agora abrem.** Bastava uma parte do arquivo estar medida em tempo para o arquivo inteiro ser recusado. Agora
  só essa parte fica de fora, e a tela diz qual.

## [2.3.0] — 2026-12-28
### Novidades
- **Doze mapas novos em 6 Modelagem › Camadas.** Além de Topo e Espessura, agora em quatro grupos de botões:
  - **Forma**: **Profundidade** (do terreno até a formação), **Inclinação** do topo, em graus, e **Altos e baixos** (o topo sem o
    mergulho geral da área).
  - **Reservatório**: **Net pay**, **N/G**, **Porosidade**, **Água (Sw)** e **HPV** (volume de óleo e gás por área), a partir da
    avaliação de formação dos poços, com o valor escrito ao lado de cada um.
  - **Confiança**: **Distância ao poço** mais próximo, **Incerteza** do topo (em blocos com krigagem) e **Erro em cada poço**, medido
    em Validar.
  - **Produção**: um círculo por poço com o óleo e a água acumulados, da ANP. Passe o mouse para ver também o gás e o período.
- **O que cada mapa pede.** O botão ao lado de Poços lado a lado abre uma lista com o que cada mapa mostra, o que ele precisa e se o
  seu bloco já tem. Ao lado do mapa ficam as mesmas explicações. Quando falta algo, a tela diz o que fazer.
- **Falhas e gravimetria por cima do mapa.** As falhas do projeto aparecem nos mapas: linha cheia para a que corta o bloco,
  tracejada para a que só está desenhada. A gravimetria mostra o valor de cada estação. Baixe as duas em 1 Acervo › Camadas geográficas.
- **Destacar uma cota.** No mapa de topo, escolha uma cota, como a de um contato óleo/água: o que está acima dela fica em cor, e a
  tela mostra a área e quantos poços caem ali.
- **Mais mapas para o QGIS.** Em Exportar › Mapas para SIG, uma caixa inclui também os mapas novos que têm superfície.
- **Sismograma sintético.** Em 3 Perfis, abaixo do gráfico, veja como cada topo de formação apareceria na sísmica. O SIAPP
  calcula com o sônico e a densidade do poço, que podem estar em arquivos diferentes, e mostra a velocidade, a impedância, a
  reflexão e o sismograma no mesmo eixo de tempo.
  - Uma tabela diz, para cada topo, o tempo, se ele dá pico ou vale, se o reflexo é forte ou fraco e a menor espessura que a
    sísmica consegue separar. Você escolhe a frequência, a polaridade e o trecho.
  - Se o poço tem sísmica de poço, o tempo é amarrado a ela. Sem ela, serve para comparar a forma, não o tempo.
  - Sem densidade, dá para estimá-la do sônico; a tela avisa que é estimativa.
  - Dá para exportar as tabelas em CSV e abrir o memorial de cálculo.
- **Mapa de temperatura.** Em 4 Mapa › Temperatura dos poços, veja o gradiente geotérmico de cada poço em terra, ou a temperatura
  numa profundidade que você escolhe, com um resumo por bacia. Vale para todas as bacias com AGP lido no projeto.
  - Você informa a temperatura do terreno. A tabela mostra a que as leituras da própria bacia apontam, para você conferir.
  - O SIAPP não dá temperatura abaixo da leitura mais funda do poço. Poço no mar fica de fora.
  - Clique num poço para ver a conta dele. Dá para exportar a tabela em CSV e abrir o memorial de cálculo.
- **Baixar sísmica do REATE.** Em 2 Documentos › Linhas sísmicas, escolha a bacia e o levantamento e baixe só as linhas que
  quiser. O tamanho de cada arquivo aparece antes, com o processamento dele (migrada, empilhada…). Depois de baixar, **Abrir** mostra a seção.
  - **Ver as linhas no mapa** desenha o levantamento 2D em 4 Mapa. Clique numa linha para baixar ou abrir a seção dela.
  - Na camada de sísmica da ANP, clique num levantamento e em **Procurar no REATE** para ver se dá para baixar.
  - O REATE só tem bacias em terra. Volumes 3D também baixam, mas são grandes, e os maiores não abrem no SIAPP.
- **Ver uma linha sísmica.** Em 4 Mapa › Linha sísmica, abra um arquivo SEG-Y (.sgy) e veja a seção: arraste para aproximar, mude as
  cores, o ganho e o contraste, leia o cabeçalho e salve a figura. Os que você baixou abrem também em Acervo › Meus arquivos.
  - Se o arquivo traz coordenadas, a linha vai para o mapa e os poços do cadastro perto dela aparecem na seção, cada um no seu
    lugar. Informe o sistema, o fuso e o datum: o SIAPP já preenche o que o cabeçalho disser.
  - O eixo é o tempo de ida e volta da onda, não a profundidade, menos nas linhas migradas em profundidade, que saem em metros. Volume 3D abre só como sequência de traços.
- **Magnetometria aérea em cores.** Em 4 Mapa › Camadas no mapa, ligue a figura do SGB, o Serviço Geológico do Brasil, por cima do
  mapa e escolha a força das cores. Ajuda a ver falhas, diques e bordas de bacia. Precisa de internet. O SGB publica só a figura:
  não há valores nem escala, e várias áreas estão em branco, inclusive parte da Potiguar em terra.
- **Onde existe sísmica.** Três camadas novas da ANP, do país inteiro, em 1 Acervo › Camadas geográficas: o traçado das linhas
  **2D**, as áreas de **3D** e as de magnetometria, gravimetria e eletromagnéticos. Depois de baixar, ligue em 4 Mapa › Camadas no mapa.
  - Clique numa linha ou área para ver o nome do levantamento, a empresa, as datas e se os dados são públicos. Traço interrompido
    quer dizer dado ainda confidencial.
  - As camadas mostram só onde houve levantamento; a sísmica em si se baixa em 2 Documentos › Linhas sísmicas. A de linhas 2D baixa uns 90 MB.
- **Escolher os poços do bloco no mapa.** Em 6 Modelagem › Montar, um mapa grande mostra os poços. Clique num poço para tirar do
  bloco ou pôr de volta. **Desfazer** volta um passo, e **Voltar ao campo inteiro** recomeça.
  - **Mostrar os vizinhos** traz os poços em volta. Os que já têm topos podem entrar no bloco; os cinza ainda precisam do AGP lido.
  - Passe o mouse num poço para ver o que ajuda a decidir: quantas formações têm topo, a diferença para os vizinhos, o poço mais
    perto e a profundidade. O SIAPP diz se vale conferir, manter ou se tanto faz, e por quê. Nenhum poço sai sozinho.
  - **Confira estes antes de montar** lista os poços com poucos topos ou com um topo longe do que os vizinhos indicam.

### Mudou
- **Falhas no mesmo mapa dos poços.** O mapa pequeno de Montar › Falhas saiu: clique na linha vermelha do mapa grande para usar a
  falha. A conta de poços de cada lado muda quando você tira ou põe um poço, e um desenho de exemplo mostra o que a falha faz com as
  camadas.
- **O gradiente escrito no AGP agora traz um aviso.** Ele conta desde 0 °F na superfície e sai bem maior que o real. O mapa de
  temperatura não o usa: refaz a conta com a temperatura do terreno.
- **Gravimetria com cores pela área à vista.** No Mapa, as cinco cores agora se dividem entre as estações que aparecem na tela,
  e mudam quando você aproxima ou arrasta. Numa bacia só, as diferenças ficam visíveis. Para comparar bacias, escolha **Brasil
  inteiro** na legenda da camada. A imagem do mapa diz qual das duas foi usada.
- As cores de cada mapa agora são escolhidas para o que ele mostra. Em **Cores**, você ainda pode usar uma só para todos.
- O intervalo das curvas que você digita vale só para aquele tipo de mapa.

### Corrigido
- **Janela mais larga que a tela.** Uma mensagem comprida no rodapé, com um download andando, empurrava os botões da direita para fora.
- **Sísmica de poço com tempos errados.** Alguns arquivos trazem os tiros de campo um a um, com tempos provisórios, e o SIAPP montava a
  tabela de tempo e profundidade com eles. Isso acontecia, por exemplo, no 7-CAM-1122-RN, 3-BRSA-345-RN, 3-BRSA-393-RN e
  6-BRSA-389-RN. Agora esses arquivos não geram tabela, e a ficha do poço diz por quê e onde está a tabela certa: no relatório da
  empresa. Ao abrir o projeto, a tabela errada sai sozinha. **Se você usou esses tempos, confira o que fez com eles.**
- A ficha avisa quando o arquivo de sísmica de poço não traz a correção até o datum sísmico. Nesse caso, os tempos podem diferir do
  relatório em alguns milissegundos.
- Um SEG-Y com extensão .tif não é mais confundido com perfil LIS.

### Cuidados
- As dicas sobre cada poço ajudam a decidir, mas não dizem que um topo está errado: uma diferença grande pode ser falha ou estrutura.
  Acima de 400 poços no bloco, a comparação com os vizinhos não é feita.
- Com menos de três poços avaliados, ou quase em linha, os mapas de Reservatório mostram só os valores nos poços, sem superfície.
- A produção é do poço inteiro, não de uma formação, e soma só os meses que você baixou.
- Destacar uma cota mostra a forma do topo. Não quer dizer que haja óleo ali.

## [2.2.0] — 2026-12-28
### Novidades
- **Falhas mapeadas do Brasil inteiro.** Em 1 Acervo › Camadas geográficas, baixe as **Falhas do IBGE** (1:250.000) e as
  **Falhas do SGB**, o Serviço Geológico do Brasil (1:1.000.000), que incluem falhas encobertas e outras interpretadas por
  geofísica. Elas aparecem no Mapa e na Modelagem. São de áreas em terra: quase não há falha pública no mar.
- **Gravimetria no Mapa.** A camada **Anomalia Bouguer (SGB)** mostra as estações medidas em terra, em cinco faixas de cor. Uma
  mudança brusca de valor pode indicar falha ou borda de bacia. Há bacias com poucas estações ou nenhuma.
- **Áreas com levantamento aerogeofísico (SGB).** Mostra onde já existe magnetometria e gamaespectrometria aéreas, com o ano e a
  situação de cada projeto.

### Mudou
- **Falhas na Modelagem explicadas passo a passo.** Em 6 Modelagem › Montar › Falhas, a própria tela diz o que é uma falha no
  bloco e o que fazer: trazer as linhas, marcar, informar o rejeito e montar. Dali mesmo você baixa as falhas públicas, vai
  desenhar no Mapa ou importa um arquivo.
- **Escolher a falha num mapa.** Um mapa pequeno mostra os poços do bloco e as linhas perto deles; clique na linha para marcar.
  A lista diz quantos poços há de cada lado e avisa quando são poucos para estimar o rejeito.

### Cuidados
- O traço das falhas públicas é aproximado: no mapa do IBGE, 1 mm são 250 m no terreno; no do SGB, 1 km. A falha é tratada como
  vertical, e no reservatório ela pode estar deslocada para o lado. Nenhuma vem marcada: você decide quais usar.

## [2.1.0] — 2026-12-27
### Novidades
- **Modelagem em cinco telas.** No alto de 6 Modelagem ficam **Montar**, **Bloco 3D**, **Camadas**, **Validar** e
  **Exportar**. Com o bloco montado, você vai de qualquer uma para qualquer outra, e cada tela volta como você a deixou.
  - A escolha dos poços e do método fica só em **Montar**, com um mapa dos poços escolhidos.
  - Nas outras telas, a **Coluna do bloco**, à esquerda, mostra as formações de cima para baixo. A formação em que você clica
    continua escolhida quando você troca de tela. No Bloco 3D ela fica em destaque; em Validar, a linha dela é marcada.
  - Se você mudar algo em Montar, um aviso diz que as telas ainda mostram o bloco anterior, com o botão **Montar de novo**.
- **Camadas: os mapas do bloco numa tela só deles.** Substitui o Mapa 2D. Clique numa formação da coluna, ou use as setas do
  teclado, para trocar de mapa, e escolha entre **Topo** e **Espessura**. O zoom fica onde estava.
  - **Comparar dois** põe dois mapas lado a lado, com uma cruz no mesmo ponto dos dois. **Todos** mostra as miniaturas.
  - Passe o mouse no mapa: a coluna mostra a cota e a espessura de todas as formações naquele ponto.
  - **Poços lado a lado** mostra as colunas dos poços na mesma régua de cota, com uma faixa ligando a mesma formação de um
    poço ao outro. Escolha até 8 poços no mapa pequeno ou na lista.
- **Validar e Exportar divididos.** Validar tem três partes: **Quanto erra**, **Qual método erra menos** e **Um ponto sem
  poço**, em que você clica no mapa. Exportar tem uma parte para cada saída. As caixas da coluna dizem quais formações entram
  nos mapas para SIG, no arquivo do simulador, na volumetria e no modelo 3D.
- **Reconhecer texto (OCR) numa janela própria.** Transforma as páginas escaneadas em texto, para a busca achar palavras dentro
  delas. Em 2 Documentos, escolha o tipo e clique em **Reconhecer texto (OCR)…**: a janela deixa marcar os documentos, um a um
  ou todos, e mostra antes de começar quantas páginas são e quanto tempo deve levar.
- **Ler os pendentes.** Lê de uma vez tudo o que ainda não tem texto no tipo escolhido. Quando são muitos documentos, o SIAPP
  avisa antes; dá para não mostrar o aviso de novo.

### Mudou
- **Ficha do poço mais fácil de ler.** No alto ficam o resultado, a situação, a profundidade e as datas do poço, em letra
  maior. O resto vira partes que abrem e fecham, cada uma com um resumo do que tem dentro. Só os topos e a produção começam
  abertos, e o que você abre ou fecha fica assim nos próximos poços. As etiquetas do alto mostram só o que o poço tem e
  levam direto à parte. Observações e explicações ficam em letra menor, separadas dos dados. O título traz também o nome do
  campo por extenso. O que são "fonte" e "qualidade" de um topo do AGP aparece ao passar o mouse no nome da coluna.
- **"Interpretado" agora diz por quem.** O cartão de origem mostra "Interpretado pela operadora", "pelo intérprete do teste"
  ou "pelo autor do documento". O que o SIAPP escolhe por regra aparece como Calculado: ele nunca interpreta.
- **Abas com nomes novos.** **4 Poços** agora é **4 Mapa**, e **6 Modelo 3D** agora é **6 Modelagem**. O mapa e a
  ficha dos poços continuam na 4; as novidades da Modelagem estão acima.
- **Acervo sem menu escondido.** Cadastro da ANP, Produção da ANP e Camadas geográficas são opções da barra do Acervo, como as
  outras. A data dos dados fica no alto de cada tela, e um ponto na opção avisa quando falta baixar ou atualizar.
- **Antes de montar o bloco**, o quadro com os pontos que não pedem decisão agora se chama **Resumo**.

### Corrigido
- **Destaques no modo escuro.** Na ficha do poço, etiquetas ficavam com letra clara em fundo claro. As cores de etiquetas,
  avisos e destaques foram revistas em todas as telas, nas sete paletas: também na transcrição, na memória da Viabilidade,
  na legenda da litologia, na régua e na lista de curvas dos Perfis.
- **Profundidade vertical de 0 m.** Quando o cadastro da ANP não traz a profundidade, a mesa rotativa ou a cota, ele grava
  zero. A ficha mostrava "0 m" como medida; agora a linha não aparece. Os filtros de profundidade do mapa também deixaram
  de contar esses poços como rasos.
- **O que a ANP registra do poço** (perfis, testemunho, teste, geoquímica) não aparecia na ficha. Agora está em Cadastro ANP.
- **Documentos não rola mais sozinho.** Escolher um tipo, filtrar, agrupar ou atualizar a lista levava a barra lateral para
  baixo. Agora ela fica onde você deixou, e os poços que você abriu ou fechou continuam assim.
- **Meus arquivos**: o botão **Apagar** aparece inteiro, também com nomes de arquivo compridos.

## [2.0.0] — 2026-12-26
### Novidades
- **Tela de Viabilidade refeita.** Em Mais › Viabilidade, escolha o campo, o fluido, até onde vai o duto e o diâmetro, e
  clique uma vez em **Calcular a viabilidade**. O resultado aparece ao lado do mapa: a distância, o custo do duto, quanto
  o campo comporta e o custo por unidade de espaço. O resto fica guardado em **Ajustes avançados**, que mostra quantos
  valores você mudou.
- **De onde vem cada número, em todo o SIAPP.** Passe o mouse no que tem um pontilhado embaixo, ou num valor de tabela: um
  cartão diz se ele é medido, interpretado, calculado, aproximado ou informado por você, de onde vem, como foi obtido e
  onde é usado. Vale na avaliação de formação, na ficha do poço, na correlação, no Modelo 3D, na produção, no levantamento,
  no banco do projeto e na Comunidade. Clique para manter o cartão aberto; Esc fecha. Pelo teclado, use Tab.
- **Formações com o nome por extenso.** O arquivo da ANP abrevia os nomes, e quase todas as formações de Sergipe e Alagoas e
  a maioria das de outras bacias apareciam só como sigla: MACEIO, PONGRO, NOLIND. Agora aparecem como Maceió, Ponta Grossa
  e Nova Olinda na ficha do poço, na correlação e no Modelo 3D, em todas as bacias terrestres em que a ANP publica as
  formações do poço. As formações principais das bacias novas também ganharam cor própria na correlação e no Modelo 3D.
  Não é preciso ler os arquivos de novo. No **Leitor de AGP**, clique no topo para ver a sigla do arquivo e de onde veio o nome.
- **Você decide o nome quando ele é interpretação.** Alguns nomes não estão publicados: são uma leitura da sigla, como CSO-3
  (Coqueiro Seco 3). Nesses casos a sigla continua como está e o SIAPP só sugere. Em **Ficha da bacia**, no quadro **Siglas
  sem nome confirmado**, use a sugestão, escreva outro nome ou mantenha a sigla. Dá também para trocar o nome de qualquer
  formação e para desfazer. A escolha vale para todos os poços daquela bacia no projeto.
- **Memorial de cálculo.** O botão **Memorial de cálculo** abre a conta inteira, com os valores usados, as unidades, as
  fontes e a fórmula com os números no lugar. Existe para a avaliação de formação, a tabela de vários poços, a volumetria,
  a validação do Modelo 3D, a seção, a produção, o gradiente de pressão, a sísmica de poço e o PVT. **Salvar e abrir para
  imprimir** guarda uma página em `exportacoes\memoriais` do projeto.
- **Selos na Viabilidade.** Cada valor da Viabilidade tem um selo: **Medido**, **Calculado**, **Aproximado**,
  **Informado por você** ou **Constante**. Clique num item para ver de onde ele vem, como foi obtido e onde é usado. Uma
  conta que depende de um valor aproximado avisa: "Calculado, com aproximação". Os selos também vão para a memória de
  cálculo e para o CSV.
- **Faixa do resultado.** Junto do número aparece entre quanto e quanto ele pode variar, do custo de referência mais baixo
  ao mais alto dos projetos da EPE e do duto em linha reta até 30% mais longo.
- **Antes de confiar.** A tela avisa quando o campo é raso para CO₂ (menos de 800 m), quando fica no mar (as referências
  de custo são de dutos em terra), quando há área protegida dentro do próprio campo e quando o gás dissolvido calculado
  passa de todo o gás que o campo produziu.
- **Comparar campos.** Em Mais › Viabilidade, a aba nova **Comparar campos** põe todos os campos do país numa tabela, do menor
  custo de duto por unidade de espaço para o maior, com a distância, o custo, a capacidade e o que merece atenção em cada
  um. Escolha o fluido, o destino e o diâmetro, iguais para todos.
  - Filtre por bacia, por terra ou mar e por nome, e ordene por qualquer coluna. No mapa, a cor mostra a posição de cada
    campo no filtro.
  - Clique num campo para abrir a conta completa dele em **Um campo**, com o mesmo resultado.
  - Para a capacidade, baixe uma vez a **produção de todos os campos**, ali mesmo (cerca de 75 MB). Ela serve a todos os
    projetos e depois se atualiza sozinha.
  - Pressão, profundidade e propriedades dos fluidos não passam de um campo para outro. Se quiser, informe um grau API
    suposto para os campos sem esse dado: a tabela marca quais usaram a suposição.
  - **CSV dos campos no filtro** guarda a tabela com as fontes e as contas.
- **Cadastro e produção da ANP se atualizam sozinhos.** Ao abrir um projeto, no máximo uma vez por dia, o SIAPP confere se
  os dados da ANP mudaram e traz só o que mudou: o cadastro de poços e a produção dos campos que você já baixou. Uma
  mensagem diz o que foi atualizado, e o menu Atualizar bases mostra **em dia** e a data da conferência. Nenhum campo novo é
  baixado sem você pedir. Para desligar: Configurações › Ao iniciar.
- **Tito, o guaxinim do SIAPP, agora ajuda em todas as abas.** Ele fica no rodapé, ao lado de Histórico, e na primeira vez
  em cada aba dá uma dica curta: o próximo passo, um atalho ou o que conferir. A dica depende do que você já fez no projeto.
  - **Mostrar onde** contorna o botão de que ele está falando. **Entendi** fecha a dica; clique nele para vê-la de novo.
  - Depois da primeira vez, ele só fala quando você clica. Se houver dica nova, aparece um ponto laranja. Ele não interrompe
    downloads, leituras nem cálculos.
  - Em Configurações › **Dicas do Tito**, escolha se ele fala sozinho, só quando você clicar, ou se fica escondido.
- **Downloads menores.** O cadastro e a produção agora vêm da cópia mensal que o SIAPP Comunidade faz dos dados da ANP: os
  últimos 5 anos de um campo caem de cerca de 60 MB para 20 MB, e todo o histórico, de 550 MB para 100 MB. Os valores são
  os da ANP. Se a cópia não responder, o SIAPP baixa do site da ANP, como antes; e, se o site da ANP estiver fora do ar, a
  produção continua chegando pela cópia.
- **Checagem dos poços antes de montar o Modelo 3D.** Ao clicar em **Montar o bloco**, o SIAPP confere os poços e mostra o
  que pode sair errado: a mesma formação escrita com dois nomes, formações em ordem trocada, um topo muito diferente do que
  os poços vizinhos indicam, uma formação que falta num poço. Os poços aparecem lado a lado com os vizinhos, para comparar.
  - Em cada ponto você escolhe: juntar os nomes, tirar o poço, manter como está ou abrir o arquivo do poço. Nada muda sem
    a sua escolha, e os topos guardados ficam como estavam.
  - Se não houver nada para decidir, o bloco é montado direto. O botão **Checar os poços** abre a checagem quando quiser.
- **Ficha da bacia.** Em 6 Modelo 3D e em 5 Correlação, o botão **Ficha da bacia** mostra a coluna de formações que os seus
  poços registram, com quantos poços têm cada uma. Ali você junta nomes repetidos, tira o que não é formação, escolhe a
  ordem das formações, a formação para nivelar a seção e guarda anotações. Vale para todos os blocos e seções da bacia
  naquele projeto, e cada escolha pode ser desfeita.
- **Falhas no Modelo 3D.** O bloco agora pode ser cortado por falhas. Desenhe a linha no mapa, em 4 Poços, com o tipo
  **Falha**, ou importe um arquivo com o tema **Falhas e geologia**. Em 6 Modelo 3D, abra **Falhas** e marque as que cortam
  o bloco: cada topo passa a ter um degrau ao longo da linha.
  - Informe o rejeito vertical, se souber, ou deixe o SIAPP estimar pelos poços dos dois lados. A tabela **Falhas neste bloco**
    mostra quanto cada formação deslocou, com o erro. Sem poços suficientes, a falha não corta aquela formação e o bloco avisa.
  - A falha é tratada como vertical. O SIAPP não descobre falhas: ele usa as linhas que você escolher.
  - Bloco com falha marcada como dado restrito pede confirmação antes de exportar.
- **Leitor de AGP.** Em 2 Documentos, aba **Leitor de AGP**, escolha um poço e veja tudo o que o arquivo de dados gerais
  da ANP traz: topos, testes, testemunhos, pressões, indícios, lama, temperatura, revestimentos, perfis e litologia.
  Clique num valor para ver de onde ele vem, como foi obtido, onde o SIAPP o usa e a linha do arquivo original. A tela
  também diz o que está no arquivo e o SIAPP ainda não lê. Na ficha do poço, o botão é **Ver no Leitor de AGP**.
- **Troque o destino sem calcular de novo.** Clique em qualquer linha de **Todas as infraestruturas medidas**: o resultado
  e o mapa mudam na hora. O mapa mostra a rede inteira do destino escolhido.
- **Documentos separados por tipo.** A aba Documentos agora tem um grupo para cada tipo: formulários da ANP, pasta do poço,
  esquema de ferramentas, perfil composto e gráfico, acompanhamento geológico, rocha e fluidos, e outros. A lista, a busca
  e o botão **Ler** valem para o tipo escolhido. Os arquivos continuam nas mesmas pastas do projeto.
  - **Pasta do poço**: marque só as pastas que quer ler e veja, antes de começar, quantas páginas são e quanto tempo deve
    levar.
  - **Esquema de ferramentas**: é lido pelo leitor de ferramentas, e o resultado aparece na ficha do poço e na aba Perfis.
  - **Trocar o tipo**: se um arquivo caiu no grupo errado, abra-o e escolha o **Tipo**. O que o SIAPP não reconhece fica em
    **Outros e não identificados**.
- **Nomes dos poços no mapa.** Em 4 Poços, marque **Nomes dos poços no mapa** (embaixo de Cor dos poços): de perto, o
  nome de cada poço aparece escrito ao lado do marcador, como no Google Earth. Para o mapa não travar, os nomes só
  aparecem com o mapa aproximado e com até 600 poços na tela; mais longe, a barra lateral pede para aproximar. A escolha
  fica guardada para a próxima vez.
- **Arquivos seus no mapa, de qualquer tema.** Em 4 Poços › Camadas no mapa (ou em Acervo › Atualizar bases › Camadas
  geográficas), **Importar arquivo seu…** traz dutos, blocos, falhas, estradas, locações ou o que você tiver, de um
  arquivo do **Google Earth (.kml ou .kmz)**, de um **shapefile (.shp ou .zip)** ou de um GeoJSON. Coordenadas em metros
  (UTM, em SIRGAS 2000, WGS 84 ou SAD 69) são convertidas; se o arquivo não disser o sistema, o SIAPP pergunta o fuso.
  - Antes de importar, você vê o que há no arquivo e escolhe o nome, o tema, a cor e a coluna que dá nome a cada item.
    **Editar** muda isso depois e **Remover** tira a camada do projeto. Importar de novo um arquivo de mesmo nome troca a
    camada.
  - No mapa, os pontos mostram o nome escrito ao lado (de perto), as linhas mostram o nome ao passar o mouse, e um
    clique mostra os dados do item e o comprimento ou a área dele.
  - Os seus dutos podem entrar nas distâncias da **Viabilidade**, ao lado dos dutos públicos.
  - **Dado restrito** já vem marcado. O SIAPP pergunta antes de pôr uma camada restrita numa imagem do mapa ou numa cópia
    de segurança. Restrita ou não, a camada fica só no seu projeto: nunca vai para a Comunidade.
- **Marcações no mapa.** Em 4 Poços › Minhas marcações, marque um **ponto**, uma **linha** ou uma **área** com nome, tipo,
  cor e nota: um ponto de interesse, uma locação, um traçado de duto, uma área de interesse.
  - O SIAPP mostra as coordenadas e o poço mais perto do ponto, o comprimento da linha, e o tamanho da área com os poços
    que ficam dentro dela.
  - Arraste o ponto ou os cantos para ajustar. **Desfazer** volta atrás enquanto o SIAPP está aberto, e tudo fica
    guardado no projeto na hora.
  - Clique num item de um arquivo importado e em **Copiar para minhas marcações** para mexer numa cópia: o arquivo não
    muda.
  - **Exportar…** leva as marcações para o Google Earth, o QGIS (shapefile ou GeoJSON) ou o Excel. Elas também saem na
    imagem do mapa, com legenda.
- **Imagem do mapa para relatórios.** Em 4 Poços › Imagem do mapa, **Salvar imagem do mapa** grava o que está na tela
  como PNG, com título, norte, barra de escala, coordenadas na borda, legenda (só as cores e camadas que aparecem) e as
  fontes dos dados. Sai no dobro do tamanho da tela (mais nítido) ou no tamanho da tela, com a base de ruas ou o
  satélite que estiver ligado, os nomes dos poços e as suas camadas. A imagem fica em `exportacoes\mapas` do projeto,
  com uma prévia na barra lateral.
- **Poços para o Google Earth.** **Exportar os poços à vista para o Google Earth** grava um .kml com os poços que estão
  na tela, cada um com o nome, a cor do mapa, o campo e a situação.
- **Banco do projeto.** Em 1 Acervo, a sub-aba nova **Banco do projeto** mostra tudo o que o SIAPP guarda do projeto:
  - **Indicadores**: poços com arquivo baixado, arquivos e espaço em disco, documentos, curvas, topos, dados transcritos,
    correções do OCR, produção e tamanho do banco. Clicar num deles abre a tabela.
  - **Crescimento do projeto**: o total acumulado de arquivos baixados, espaço, dados transcritos e correções, por dia
    nos projetos novos e por mês nos demais.
  - **Quanto veio da comunidade**: o que é seu, o que veio de pacotes importados e o que veio da base comunitária.
  - **Tabelas**: cada tabela com nome em português, busca (sem ligar para acento nem para a grafia do nome do poço),
    ordem por qualquer coluna, o registro inteiro em **ver tudo** e **Exportar CSV** para o Excel. Clicar no poço abre a
    ficha. É só consulta: nada ali muda os dados.
- **Cópia de segurança do projeto.** No Início, **salvar cópia** guarda o projeto num arquivo `.zip`: só o seu trabalho
  (transcrições, topos, textos lidos, seções, modelos, marcações, exportações) ou tudo, com os arquivos baixados. **Restaurar uma
  cópia de segurança…** traz o projeto de volta, neste ou em outro computador, sempre como um projeto novo: os que você
  já tem não mudam.
- **Avaliar vários poços de uma vez.** Em 3 Perfis, **Avaliar vários poços…** calcula a mesma formação em todos os poços
  que têm perfil lido e mostra uma tabela com net pay, N/G, porosidade e saturação de cada um, a média e o que ficou de
  fora, com o motivo. As formações vêm do AGP ou dos intervalos-alvo que você marcou, e cada poço pode ter o seu Rw. Dá
  para exportar em CSV, e as tabelas ficam guardadas no projeto.
- **Ajuda para escolher o Rw.** Na avaliação de formação, **Ajudar a escolher o Rw…** abre o gráfico de Pickett com as
  leituras dos intervalos marcados, ou de um trecho com água que você digita, e sugere um valor. Clique no gráfico para
  mover a reta e use o valor com um botão. O registro da avaliação guarda de onde veio o Rw.
- **Aviso quando o Rw não foi escolhido.** Calcular com o valor de partida (0,05) mostra um aviso junto do resultado: a
  saturação e o net pay dependem do Rw.
- **Intervalo-alvo com o que o documento diz dele.** Em Documentos › Dados do poço, o tipo **Intervalo-alvo** guarda
  também **grupo, formação, espessura, porosidade efetiva, Swm (saturação de água média) e fluido identificado**, todos
  opcionais. Clique num campo e desenhe a caixa em volta do valor na página: o que o OCR ler entra nele, para você
  conferir. Os valores aparecem na lista da página, na ficha do poço, nos dados consolidados e, em 3 Perfis, ao lado do
  intervalo na avaliação de formação, para comparar com o resultado (não entram no cálculo). Na contribuição para a
  Comunidade, eles vão escritos na observação do intervalo.

### Mudou
- **Só entra o que já existe.** A distância agora vai até o duto ou a UPGN mais próxima **em operação**. Antes, um gasoduto
  que ainda é só plano contava como se existisse. A tela diz quantos ficaram de fora, e em Ajustes avançados dá para
  incluir os planejados. **Um campo que você já mediu pode mudar de distância e de custo.**
- **Infraestrutura que já cruza o campo não tem mais indicador.** Aparecia zero, como se fosse o campo mais viável de todos.
  Agora a tela explica que não há duto novo a pagar.

### Corrigido
- **Ordem das formações no Modelo 3D e na Correlação.** Em áreas com muitos poços rasos, uma formação podia aparecer
  abaixo de outra que, nos próprios poços, está embaixo dela. No bloco, a formação trocada perdia espessura ou sumia, e o
  volume, o prognóstico e o arquivo do simulador saíam errados. Agora a ordem é a que a maioria dos poços mostra, e o
  aviso do bloco diz quais formações e quais poços discordam. **Para corrigir um bloco ou uma seção que você já tem, monte
  de novo**: o que está guardado não muda sozinho.
- **Modelo 3D no mar.** O topo do bloco ficava perto do nível da sonda, acima da água. Agora ele é o fundo do mar, pela
  lâmina d'água do cadastro da ANP, e a água aparece como uma camada azul, que você pode esconder e que não entra nos
  volumes de rocha. No prognóstico, a profundidade conta a partir do fundo do mar e a lâmina d'água aparece à parte.
- **Topos do AGP em poço direcional.** Em parte dos AGPs antigos, o topo usado era a profundidade vertical, e a linha saía
  acima do lugar certo no perfil: poucos metros na maioria dos poços, mais de cem nos muito inclinados. Agora o SIAPP usa
  a profundidade medida, a mesma do perfil. Em outros AGPs, o topo estava certo e a **cota** não; ela passa a ser
  calculada pela trajetória do poço, quando há, e a Correlação e o Modelo 3D mudam junto. Na ficha do poço, pare o mouse
  no topo para ver de onde ele veio. **Se você já fez avaliação, seção ou modelo com poço direcional, vale refazer.**
- **Mais dados do AGP na ficha do poço**: testemunhos, pressões e amostras do teste a cabo e, em cada teste de formação,
  o fluido recuperado, a pressão estática e a salinidade da água. A salinidade aparece também na avaliação de formação,
  como referência para o Rw. A ficha diz ainda o que o arquivo traz e o SIAPP não lê.
- Ao abrir um projeto pela primeira vez nesta versão, o SIAPP relê os AGPs já guardados nele, sem baixar de novo. Num
  projeto com milhares de poços, isso pode levar um ou dois minutos.
- **Avaliação de formação com intervalos sobrepostos**: quando você marcava um grupo e uma formação dentro dele, a formação
  saía com menos metros do que tem. Agora cada intervalo conta todas as suas leituras.
- **Produção da ANP: um projeto não apaga mais os meses do outro.** Na 1.8, se dois projetos tinham o mesmo campo e um
  deles baixava um período menor, o outro ficava só com esse período ao ser aberto. Agora os meses dos dois se juntam.
  Se faltarem meses num campo seu, baixe a produção dele de novo com o período maior.
- **Produção da ANP completa.** Faltavam meses, sem aviso, em arquivos que a ANP publicou em outro formato: em terra, o
  4º trimestre de 2025 e parte do 1º de 2018; no mar, parte de 2019, 2020 e 2021; e a produção por zona de 2014 a 2025.
  Agora tudo entra, e **os campos que você já tem são completados sozinhos** na primeira vez que abrir o projeto com
  internet (num campo com todo o histórico, são até 100 MB, uma vez só).
- **Atualizar a produção traz as correções da ANP.** O SIAPP agora confere se um arquivo já baixado mudou na ANP, mesmo
  quando o nome é o mesmo.
- **Os arquivos de produção são baixados uma vez só** e servem para todos os projetos do computador.
- Quando um arquivo da ANP falha no download, **Atualizar bases** diz que a produção daquele campo está incompleta, em
  vez de mostrar a data de hoje.
- **Medir as distâncias ficou muito mais rápido**: de mais de um minuto para poucos segundos.
- **Meses sem registro na ANP.** Um campo que passou meses sem produzir era tratado como se faltasse arquivo, e a água e a
  injeção saíam da conta. Agora, com todos os anos baixados, esses meses contam como sem produção e aparecem na tela. Se a
  soma ficar bem abaixo do acumulado do Plano de Desenvolvimento, vale o do Plano. Para aproveitar, baixe de novo a
  produção do campo com "todo o histórico".
- **CSV da viabilidade**: com o diâmetro calculado pela vazão, o arquivo trazia o diâmetro digitado, não o usado na conta.
- **Perfis compostos e gráficos muito compridos** davam erro na leitura. Agora o SIAPP lê o cabeçalho da folha, em cerca de
  meio minuto; as curvas ficam para ver na imagem.
- **Arquivos `.tif` que são perfil.** No REATE, a maioria dos `.tif` guarda curvas digitais (DLIS ou LIS), não imagens.
  Em Acervo › Meus arquivos, eles agora aparecem com o formato verdadeiro (por exemplo, "LIS (em .tif)") mesmo antes de
  serem abertos, e **Abrir** leva o perfil para a aba Perfis em vez de chamar outro programa do computador. O mesmo vale
  para `.dlis`, `.lis` e `.las`. O guia "O que tem em cada pasta do REATE" também foi corrigido.

### Segurança
- As figuras SVG mostradas pelo SIAPP passam a recusar também endereços `data:` e `vbscript:` dentro do desenho, além
  de `javascript:`.
- A troca de aba só aceita as abas que existem, mesmo quando o pedido vem de outra janela do SIAPP.

## [1.8.0] — 2026-12-15
### Novidades
- **Apagar um projeto**: no Início, o cartão de um projeto que não está aberto ganha **apagar**. A confirmação mostra o
  tamanho da pasta e o que vai junto (arquivos baixados, transcrições, seções e modelos), e a pasta inteira vai para a
  Lixeira do Windows: dá para restaurar. O projeto aberto e o projeto principal não se apagam.
- **O levantamento vale para todos os projetos do computador**: o que foi lido do portal numa bacia fica também no
  **Acervo comum**, ao lado dos projetos. Outro projeto que conectar a mesma bacia passa a usar esse levantamento na hora
  (o painel diz de qual projeto veio e quando), sem levantar tudo de novo; levantar de novo lê só o que mudou no portal.
  Downloads, correções e transcrições continuam só no projeto de cada um.
- **O levantamento mostra quanto tempo levou**: "Último levantamento: data, levou 4 min 2 s", com quantas pastas e
  arquivos leu. Fica guardado no projeto; nos levantamentos já feitos, o tempo vem do histórico do projeto.

- **Mapa: poços prontos para quê.** Em 4 Poços, **Prontos para** mostra só os poços que já servem para uma **seção**
  (têm AGP com topos), uma **avaliação** (têm GR, densidade, neutrão e resistividade profunda) ou o **bloco 3D** (AGP
  com topos e trajetória). Dá para ligar mais de um; o critério aparece ao passar o mouse.
- **Mapa: novas cores.** Cor dos poços ganha **pronto para quê**, **categoria do poço**, **situação na ANP**,
  **profundidade final**, **década de perfuração** e **neutra** (todos na mesma cor, sem legenda, para uma figura
  limpa). Em todas, a legenda mostra quantos poços há em cada cor e um clique esconde ou mostra aquela cor.
- **Mapa: filtros por situação na ANP, profundidade final e ano de perfuração**, em **Mais filtros**.

- **Correlação: escolher os poços no mapa, sem sair da aba.** Um minimapa mostra em azul os poços com topos de
  formação; clicar num poço põe ou tira ele da seção, e os escolhidos aparecem numerados.
- **Correlação: sugerir cortes alinhados.** Escolha a direção (oeste–leste, norte–sul, diagonais ou outro ângulo) e o
  SIAPP propõe até cinco cortes paralelos que juntam mais poços com topos. Clicar num corte leva os poços para a seção.
- **Correlação: unidade-alvo.** Escolha uma unidade (por exemplo, a Formação Sergi) e veja quais poços a atingem; os
  cortes sugeridos passam a usar só esses poços.
- **Correlação: colar vários poços de uma vez** no campo Adicionar. O SIAPP avisa quais não achou e quais entram sem
  topos.
- **Minhas seções**: cada seção ganha um nome, e dá para renomear e apagar (vai para a Lixeira).
- **Bússola** no mapa da aba Poços e no minimapa da Correlação.

- **Ficha do poço: baixar a produção ali mesmo.** Quando a produção do campo ainda não foi baixada, a ficha oferece
  **Baixar a produção de <campo> (últimos 5 anos)** e se atualiza sozinha ao terminar. Outros períodos continuam em
  Acervo › Atualizar bases › Produção da ANP.
- **Ficha do poço: o que o poço tem, num relance.** No topo, uma linha com o que existe para o poço (pastas no REATE,
  arquivos baixados, topos, curvas, produção, dados transcritos); clicar num item leva à parte da ficha.
- **Pôr na Correlação** direto da ficha (no lugar do antigo "Adicionar à seção"): aparece para poços com topos de
  formação e vira **Tirar da Correlação** quando o poço já está na lista.
- **Modelo 3D: Cortar o bloco.** Um botão ao lado dos modos de ver passa ao bloco fechado já cortado num quadrante;
  clicar de novo tira o corte. Os controles do corte ficam embaixo do bloco, com o título "Bloco fechado".
- **Cadastro, produção e camadas valem para todos os projetos do computador.** O que você baixar ou importar num
  projeto fica também no Acervo comum; ao abrir outro projeto, o SIAPP traz o que for mais novo, sem baixar de novo, e
  avisa na barra de status o que veio.
- **A ordem das fontes de topo muda onde ela pesa.** Na ficha do poço, na Correlação e no Modelo 3D, uma linha mostra
  qual fonte vale (por exemplo, 1. AGP → 2. RFP) e o botão **Mudar a ordem…** abre a lista ali mesmo. Continua também
  em Configurações › Fontes e prioridade.

### Mudanças
- **Correlação mais direta.** O desenho (título, estilo, ordem, unidades e eixo) fica à vista antes de montar; o resto
  vai para "Mais opções de desenho". A seção que vem da linha desenhada no mapa usa a ordem "ao longo da linha", como as
  outras.
- **Filtros do mapa reorganizados.** Ficam à vista Buscar, Bacia, Mostrar (todos, com pasta no REATE, baixados ou
  destacados), Prontos para e Cor dos poços. O resto fica em **Mais filtros**, que diz quantos estão em uso. Embaixo,
  sempre, quantos poços estão no mapa e **Limpar filtros**.
- O mapa abre com **todas as bacias**; a bacia escolhida no filtro continua até você trocar.
- "Com dados transcritos" e "da comunidade" saíram da legenda e viraram um filtro em Mais filtros; na legenda fica só a
  explicação dos anéis.
- **A bacia é escolhida uma vez só.** O botão "Catalogar a bacia conectada" saiu: ao clicar em **Conectar** pela
  primeira vez numa bacia, o SIAPP lista sozinho, em segundo plano, as pastas de poço dela (para o mapa marcar quem tem
  pasta no portal). Nas outras vezes, usa o que já tem e oferece **Listar de novo**.
- O **Levantamento** usa a bacia conectada no Catálogo do REATE (não há mais uma segunda escolha de bacia) e o botão
  agora diz para que serve: **Ver o que cada poço tem** (perfis, AGP, trajetória). O mesmo botão aparece como passo 3,
  ao lado das categorias.
- **Ficha do poço reorganizada.** Destacar no mapa, Dados consolidados e Pôr na Correlação ficam numa linha no topo; a
  produção desce para perto das curvas.
- **Modelo 3D: Validar em três perguntas.** "Quanto o bloco erra entre os poços?" (**Medir o erro**), "Qual método erra
  menos aqui?" (**Comparar os métodos**) e "O que esperar num ponto sem poço?" (**Prognóstico**), cada uma num cartão
  com o botão dela.
- **Acervo: "Mais" virou "Atualizar bases"** (Cadastro da ANP, Produção da ANP, Camadas geográficas). Cada item diz
  quando foi baixado ("de 02/12/2026", "nunca baixado"), e o menu ganha um ponto quando falta baixar o cadastro ou
  quando uma base tem mais de 90 dias. **Dados consolidados** saiu do menu e ficou à vista, ao lado de Meus arquivos.

### Segurança
- O instalador agora é montado sempre com as mesmas versões das bibliotecas, e cada arquivo é conferido antes de
  entrar. Uma biblioteca nova ou alterada só entra depois de testada.
- Cada versão traz a **lista de componentes** (`SIAPP-X.Y.Z-componentes.cdx.json`): as bibliotecas e versões exatas
  que vão dentro do SIAPP, para conferir se uma falha anunciada numa delas afeta a sua versão.

## [1.7.0] — 2026-12-02
### Adicionado
- **Pronto para a Microsoft Store.** Quando o SIAPP estiver na loja, dará para instalar sem o aviso de "editor
  desconhecido" e sem o bloqueio do Controle Inteligente de Aplicativos do Windows 11, porque a loja confere e assina
  o programa. As versões novas chegam pela própria loja, sozinhas.
- No SIAPP da loja, **Ajuda › Procurar versão nova** explica que quem atualiza é a loja, e as opções de aviso de
  versão nova saem de Configurações.
- Quem trocar o SIAPP do instalador pelo da loja continua com os mesmos projetos: na primeira vez, o da loja usa a
  pasta que você escolheu no instalador.
- **Política de privacidade** em linguagem simples: o que o SIAPP faz com a internet, e quando (em Documentação ›
  Privacidade, no repositório).
- No quadro da palavra, **Não é texto: tirar**: quando o SIAPP lê um logo, uma mancha ou um carimbo como letra, um
  clique tira aquilo do texto da página.
- **Juntar com a próxima**: palavra partida em duas (por exemplo, "pres são") vira uma só. Depois, se ainda estiver
  errada, é só corrigir.
- Esses dois ajustes valem só naquela página, aparecem acima do texto ("Nesta página: 1 marca tirada") e têm
  **Desfazer**. O que o OCR leu continua guardado.
- Enquanto o SIAPP trabalha num pedido seu (corrigir uma palavra em todos os documentos, por exemplo), o **cursor do
  mouse mostra que está carregando**. Assim dá para ver que o clique funcionou, sem procurar a mensagem lá embaixo.
### Alterado
- Em **Reescrever a página**, o botão **Salvar texto** fica no alto, ao lado de um aviso ("Alterações não salvas"), e
  **Ctrl+S** também salva. Antes ele ficava embaixo do texto e parecia que escrever já salvava.
### Removido
- O modo **Linha a linha** de Documentos saiu. A leitura fica só com a imagem e o texto lado a lado.
### Corrigido
- Deixar a forma certa em branco não dá mais erro: o quadro explica o que usar para tirar ou juntar.
- A mensagem depois de baixar documentos ficou mais curta: "Clique aqui para ver na pasta."
### Segurança
- Os arquivos baixados do portal ficam marcados como **vindos da internet** no Windows, como faz o navegador: o Word e
  o Excel os abrem em modo protegido, sem rodar macros.
- **Abrir no computador** só abre documentos, imagens, planilhas e dados, em todas as telas. Programas, scripts e
  atalhos ficam para "Mostrar na pasta", e você decide.
- A **base da comunidade** e os **pacotes de contribuição** passam por mais conferências antes de entrar no seu
  projeto. A base só vem do repositório Comunidade, conferida pelo GitHub. O que estiver fora do formato fica de fora,
  e a mensagem avisa quantos itens foram deixados.
- A **atualização automática** só instala o SIAPP publicado no repositório oficial, com o arquivo conferido, e nunca
  volta para uma versão mais antiga.
- A tela do programa não executa nada que venha de arquivos de fora (nomes de poço, camadas do mapa, figuras).
- Como avisar de uma falha sem expô-la: veja SECURITY.md no repositório.

## [1.6.0] — 2026-12-01
A tela de Documentos foi refeita para ler o texto junto com a imagem e deixar claro o que cada botão faz.
### Adicionado
- **Imagem e texto lado a lado**: ao abrir uma página, ela ocupa a tela toda. A imagem fica à esquerda e o texto à
  direita, cada lado rolando sozinho, sem precisar descer para reler. A busca sai da frente e volta por cima da página
  no botão **Busca** (Esc fecha).
- **Linha a linha**: cada linha da imagem aparece com o que o SIAPP leu logo embaixo, para conferir sem procurar. As
  linhas com palavra corrigida ou desconhecida ficam marcadas, e **Só as linhas com dúvida** mostra só elas.
- Ao clicar numa palavra, o SIAPP mostra **a palavra recortada da imagem** ao lado do que ele leu.
### Alterado
- O quadro da palavra separa as duas situações: **O SIAPP leu errado** (escreva a forma certa e corrija em todos os
  documentos) e **A leitura está certa** (ensine a palavra ao SIAPP). Ensinar uma palavra também a torna palavra-chave
  da busca; o quadro diz isso.
- "Dicionário do projeto" agora se chama **Palavras que o SIAPP conhece**, com as listas Palavras ensinadas,
  Correções, Lidas certo e Da comunidade, cada uma explicada.
- "Transcrever um dado desta página" virou a aba **Dados do poço**, ao lado do texto, em três passos: marque na imagem,
  diga o que é, confira e guarde. O padrão é **Anotação**, que só guarda o valor (sem pedir formação). Cada tipo mostra
  só os campos dele e diz em que ferramenta o dado aparece (por exemplo, topo de formação: Correlação e Perfis).
- "Editar o texto" virou **Reescrever a página**, para não confundir com corrigir uma palavra.

## [1.5.0] — 2026-12-01
Fica mais fácil achar o que o SIAPP grava e ler os perfis com calma.
### Adicionado
- **Mostrar na pasta**: toda mensagem que fala de um arquivo ou pasta (a linha de baixo da janela, o aviso no canto e
  o Histórico) agora leva até ele. Clique e o Windows abre a pasta com o arquivo já selecionado. Depois de baixar
  documentos, a linha de baixo diz "Clique aqui para ver na pasta".
- O botão de pasta no topo virou **Pastas**. Ele ganha um ponto quando sai arquivo novo e mostra primeiro o que
  **acabou de sair**. A lista agora inclui a pasta dos **arquivos baixados do REATE** (uma pasta por bacia e por poço).
- **Perfis em tela cheia**: botão **Tela cheia** acima das trilhas; **Esc** volta.
- **Régua de leitura nos perfis**: clique numa profundidade e aparece uma linha com o valor de todas as curvas naquele
  ponto. Clique de novo para tirar.
- **Arrastar no perfil** marca um trecho e oferece **Aproximar neste trecho** ou **Salvar como intervalo ou topo…**
  (preenche topo e base para você dar o nome). Dois cliques aproximam no ponto.
- **Andar para o lado nos perfis** quando há muitas trilhas: **Shift + roda** ou as setas ← →. A coluna de
  profundidade fica parada na tela. Um quadro abaixo das trilhas resume o que cada gesto do mouse faz.
- Um **?** ao lado de **passo** (na exportação e na avaliação) explica o que ele muda.
- Em Configurações, **Receber também as versões de teste**: para quem quer ajudar a testar as novidades antes de todo
  mundo. As versões de teste podem ter erros; quem não marca essa opção só recebe versões já testadas.
### Alterado
- O quadro com os valores ao passar o mouse no perfil ficou mais claro: as curvas vêm na ordem das trilhas e com
  casas decimais que dá para ler.
- **Testes de pressão a cabo (RFT, SFT, MDT…)** não aparecem mais como perfil que não abre. Eles ficam no fim da
  lista com o selo "pressões (teste a cabo)", e um clique leva às pressões na ficha do poço (4. Poços).
### Corrigido
- **Enviar para a comunidade**: quando o GitHub ainda não deixa o envio entrar, a mensagem agora explica o que houve,
  diz que nada foi perdido e sugere **Exportar pacote** enquanto isso.
- O título do envio para a comunidade usa singular e plural certos ("1 correção, 1 palavra").

## [1.4.0] — 2026-11-22
Agora dá para mandar o seu trabalho para a base comunitária sem sair do SIAPP.
### Adicionado
- **Enviar para a comunidade** (aba Comunidade › Contribuir): manda as suas correções de leitura, os dados que você
  transcreveu e as suas interpretações de perfil para a base que todos usam. Os arquivos do REATE não vão: eles já são
  públicos na ANP. Na primeira vez, você entra com uma conta do GitHub (gratuita): o SIAPP mostra um código, você abre
  o GitHub, cola o código e autoriza. Depois, é um clique. Antes de enviar, o SIAPP mostra o que vai, com o seu nome e
  os poços.
- **Seus envios**: mostra onde está cada envio ("Recebido, sendo conferido", "Em revisão", "O revisor pediu uma
  mudança", "Aceito" ou "Não passou na conferência", com o motivo) e o link para ver no GitHub. O SIAPP avisa quando
  a situação muda.
### Alterado
- O acesso à sua conta do GitHub fica guardado protegido no seu computador e sai quando você clica em **Sair**. O
  SIAPP só consegue abrir pedidos de envio na base comunitária: não mexe em mais nada da sua conta.
- Sem conta no GitHub, **Exportar pacote** continua gravando um arquivo com o seu trabalho para mandar a um mantenedor.

## [1.3.0] — 2026-11-21
O SIAPP passa a se atualizar com um clique e a mostrar o que a comunidade já fez em cada poço.
### Adicionado
- **Atualização com um clique**: ao abrir, o SIAPP confere se saiu versão nova (no máximo uma vez por dia). Se saiu,
  um aviso no canto diz "Saiu o SIAPP X.Y.Z" e **Ver e atualizar** mostra o que mudou. **Atualizar agora** baixa a
  versão nova, confere se o arquivo chegou inteiro e é o original, fecha o SIAPP, instala e abre de novo sozinho, com
  os seus projetos onde estavam. Também em **Ajuda › Procurar versão nova**. Dá para pular uma versão ou desligar o
  aviso em Configurações. Isso vale a partir desta versão: quem está na 1.2 instala a 1.3 pelo instalador uma última
  vez.
- **Aviso de base comunitária nova**: quando a base da comunidade ganha contribuições novas, a aba Comunidade ganha um
  ponto azul e mostra quem mandou o quê (nome, instituição, quantos dados e de quais poços). **Atualizar pela
  internet** traz tudo; **Procurar base nova** confere na hora; dá para desligar a consulta automática.
- **Poços com dados da comunidade marcados**: no mapa (anel azul e o filtro "da comunidade" na legenda), na lista ao
  lado do mapa, na lista de poços do catálogo (selo azul "C", com os autores na dica) e na ficha do poço.
- **O dado da comunidade aparece na página do documento**: o dado que outra pessoa transcreveu aparece na página certa
  assim que você baixa o mesmo documento, onde quer que ele fique guardado no seu computador. Na ficha do poço, a
  página do dado vira link para abrir o documento.
- Ao importar o pacote de outra pessoa, a prévia lista os poços e os documentos citados que você ainda não tem (só a
  lista: nada vem marcado para baixar).
- **Tela "Apoie o SIAPP" nova**: o mascote lembra que doar é opcional; "Quem faz o SIAPP" conta a história do projeto,
  com o LinkedIn do autor e os trabalhos publicados; o Pix tem valores prontos (Um cafezinho R$ 5, Um lanche R$ 15,
  Uma tarde de código R$ 30) ou outro valor, sempre com **QR Code** para pagar pelo celular; e a aba "Sem dinheiro"
  mostra outras formas de ajudar (estrela no GitHub, citar o SIAPP, compartilhar correções, relatar um problema,
  indicar a um colega).
### Alterado
- **Comunidade** virou aba própria no topo, depois de 6. Modelo 3D (antes ficava no menu Mais).
- A base comunitária passa a ser atualizada logo depois de cada contribuição aceita.
- Links do programa para o GitHub corrigidos.
- **Como usar o SIAPP** mais claro: "Primeiros passos" reescrito (o que é a categoria do poço e onde abrir cada tipo
  de arquivo); "Achar dados no acervo" organizado pelo que você quer fazer (achar um poço, ver os arquivos de um poço,
  mapear uma bacia, achar poços com um tipo de dado, achar uma informação nos documentos); "Ler documentos" explica
  que a segunda leitura das páginas ruins é mais lenta e a diferença entre corrigir uma palavra e adicionar ao
  dicionário.

## [1.2.0] — 2026-11-19
O mascote do SIAPP, a ajuda de como usar e a doação à vista.
### Adicionado
- **Mascote do SIAPP** no canto da tela inicial. Clicar nele abre a ajuda **Como usar o SIAPP**.
- **Como usar o SIAPP** (também em Ajuda › Como usar o SIAPP): um assunto por etapa do trabalho (primeiros passos,
  achar dados no acervo, documentos, perfis, poços, correlação, Modelo 3D, viabilidade, comunidade e o que fazer
  quando algo dá errado), com o caminho de botões e um atalho para a aba.
- **Doação à vista**: a xícara "Doe" fica ao lado dos projetos, no Início, e abre a mesma tela de Ajuda › Apoie o
  projeto. Só aparece quando a doação está configurada.
- **Assinatura digital** pelo SignPath (gratuita para código aberto), pronta no workflow do instalador: o `SIAPP.exe` e
  o instalador são enviados para assinatura e esperam a aprovação à mão; liga quando o repositório tiver o segredo
  `SIGNPATH_API_TOKEN`. Política em `CODE_SIGNING_POLICY.md`; configurações em `instalador/signpath/`.
- O instalador passa a ter nome e versão do produto nas propriedades do arquivo.
- Guia do instalador: o que fazer quando o Controle Inteligente de Aplicativos do Windows 11 bloqueia o SIAPP
  (código 4551).
### Corrigido
- Documentos: com a página em tela cheia (Ampliar), as setas ← → agora trocam de página. Com a página ampliada além
  da largura da tela, as setas continuam rolando para os lados.
- Windows: quem vinha da 1.0 com projetos em `projetos\` ficava com a pasta em minúsculas (no Windows, `projetos` e
  `Projetos` são a mesma pasta, e a mudança da 1.1 não acertava o nome). Agora a pasta passa a se chamar `Projetos`.
- Windows: dois arquivos novos na mesma pasta do projeto em menos de ~16 ms podiam não mudar a "marca" do projeto (a
  data da pasta ficava igual); a marca agora conta também os itens dessas pastas. (Os dois eram os testes que falhavam
  no GitHub desde a 1.1.)

## [1.1.0] — 2026-11-16
Pastas com nome de usuário e o GitHub arrumado.
### Alterado
- **Pastas de quem instala**: o projeto principal agora fica em `<pasta dos projetos>\Projetos\Projeto principal` e
  os outros projetos ao lado, em `Projetos\`. O nome `ambiente_teste` ficou só para o desenvolvimento. Quem veio da
  1.0 tem as pastas renomeadas sozinhas na primeira abertura (e os caminhos guardados nas preferências, corrigidos).
- A tela inicial e as mensagens de "Salvo em…" falam da pasta do projeto, não de `ambiente_teste`.
- O instalador explica que dentro da pasta escolhida ficam `Projetos\Projeto principal`.
- Endereços do projeto passam para a organização **SIAPP-Perfis** no GitHub.
### Adicionado
- README novo: o que é, o que faz, instalar, primeiros passos, dados e procedência, contribuir, apoiar e citar.
- `docs/README.md` (índice da documentação), `docs/funcionalidades.md` (a lista completa, aba por aba) e `SUPPORT.md`
  (onde pedir ajuda).
- Modelos de issue e de pull request revistos (áreas do SIAPP de hoje; o texto do Diagnóstico no relato de erro).
- A versão criada em Releases sem texto ganha sozinha o trecho do CHANGELOG e o "como instalar".

## [1.0.2] — 2026-11-16
### Corrigido
- No Windows, criar um arquivo no terceiro nível da pasta do projeto (ex.: um catálogo novo) às vezes não mudava a
  "marca" do projeto, e a aba não recarregava: a data da subpasta vinha da listagem da pasta-mãe, que o NTFS atualiza
  depois. Agora a data das pastas é lida direto. (Era o teste que falhava de vez em quando no GitHub.)

## [1.0.1] — 2026-11-16
### Corrigido
- O instalador da etiqueta v1.0.0 não saiu: no pacote, o lasio não achava os próprios metadados e procurava a versão
  com `git describe` na pasta de onde o SIAPP foi aberto; numa pasta com etiqueta git, quebrava ao importar. O pacote
  agora leva os metadados das bibliotecas, e `SIAPP.exe --verificar` confere que eles estão lá.

## [1.0.0] — 2026-11-16
**Primeira versão oficial do SIAPP**, com instalador para o Windows (`SIAPP-1.0.0-instalador.exe`).
### Adicionado
- **Instalador: "Pasta dos projetos"**. Na instalação o SIAPP pergunta onde guardar os projetos, os arquivos baixados e
  os resultados (padrão: Documentos\SIAPP). Quem já usa o SIAPP escolhe a pasta que tem o `ambiente_teste` e continua
  de onde parou. Numa atualização, a pasta escolhida antes vem marcada. Sem perguntas:
  `/VERYSILENT /PASTADADOS="D:\SIAPP"`. A pasta não é apagada ao desinstalar.
- O GitHub testa também isso: instala numa pasta escolhida e confere que o SIAPP usa essa pasta.
### Alterado
- A tela inicial mostra a pasta dos projetos de verdade (antes dizia sempre Documentos\SIAPP).
- Numeração: a partir daqui, 1.x (correção = 1.0.x; novidade = 1.x.0).

## [0.68.0] — 2026-11-16
Legenda de litologias da Petrobras na seção e esquemas de ferramentas que ainda escapavam.
### Adicionado
- **Seção estratigráfica, estilo clássico**: cores e padrões de rocha da legenda "Código das litologias" dos perfis
  compostos da Petrobras: 95 litologias (das siliciclásticas aos carbonatos de Dunham, evaporitos, vulcânicas e
  metamórficas), copiadas do vetor do perfil composto do 1-BRSA-1041D-AL para `recursos/litologias.json`. Cada
  quadradinho da legenda vira um ladrilho repetido na coluna litológica; a rocha da calha casa pelo nome mais longo
  ("ARENITO ARGILOSO" ≠ "ARENITO"). O carimbo cita a fonte.
- **Esquemas de ferramentas (dicionário v4)**: HRSC (testemunhador lateral rotativo) e PTMS da Halliburton; GEMT (raios
  gama, elementos e minerais) e o tipo de corrida novo **geoquímica**; SCBL e CSSM da Computer Sonics (cimentação). Cada
  verbete cita o esquema real de onde veio.
### Corrigido
- Quatro dos 51 esquemas do projeto saíam com o tipo errado; agora os 51 batem: o `hrsct` do 8-CP-1502-SE era lido como
  testador ("Power Sub for RDT/HRSC": o que vem depois de "for" não é outra ferramenta), o `gem` como correlação, o `CBL`
  do 3-GALP-35-SE sem fabricante e o `mcg` do 3-GALP-35-SE como imagem (código curto em minúscula no ruído do OCR, "Mie",
  não conta mais).
- **`docs/estrutura-da-pasta.md`**: revisão guiada da pasta: o que é cada pasta, arquivo, extensão e nome, o que pode ou
  não ser apagado, e o glossário da interface e do código ("árvore", "calha", "corrida", "marca"…).
- `docs/instalador.md`: como cada um recebe as versões novas (clone + atalho × instalador).
### Alterado
- Roteiro: validar a petrofísica em outros poços e a API/densidade de Guamaré saíram do escopo (decisão de 16/11/2026).

## [0.67.2] — 2026-11-15
### Alterado
- "Apoie o projeto": a chave Pix passou a ser uma chave aleatória (antes, o número de celular).

## [0.67.1] — 2026-11-14
"Apoie o projeto" ligado.
### Alterado
- Ajuda › **Apoie o projeto** agora aparece: chave Pix do autor (celular), com o "Pix copia e cola" pronto e o tipo da
  chave na tela.

## [0.67.0] — 2026-11-14
Instalador do Windows e tela "Apoie o projeto".
### Adicionado
- **Instalador do Windows** (`SIAPP-0.67.0-instalador.exe`, ~74 MB): instala sem Python e sem pedir administrador, em
  `%LOCALAPPDATA%\Programs\SIAPP`, com atalho no menu Iniciar (e na Área de Trabalho, se quiser) e desinstalador. Os
  projetos ficam em **Documentos\SIAPP** e continuam lá se desinstalar. Numa atualização, as bibliotecas da versão
  anterior são apagadas antes de copiar as novas.
- O instalador é montado pelo GitHub numa máquina Windows (Actions › instalador) e **testado antes de sair**: o pacote
  confere todos os módulos e as bibliotecas (`SIAPP.exe --verificar`), abre a janela de verdade e espera a interface
  responder (`--verificar-janela`), e depois instala, abre e desinstala sem perguntas. Com a etiqueta `vX.Y.Z`, o
  instalador e o código-fonte vão para a página da versão (Releases).
- **Código-fonte junto do instalador** e **AVISOS-DE-TERCEIROS.txt** com a licença de cada biblioteca que vai dentro
  (AGPL: quem recebe o instalador tem direito ao código).
- **Ajuda › Apoie o projeto**: chave Pix com "Pix copia e cola" (padrão do Banco Central) e links de doação. Fica
  escondida até o autor preencher `recursos/doacao.json`; nada é inventado. Também aparece como botão em Sobre.
### Alterado
- `CITATION.cff` (como citar o SIAPP; o Zenodo lê esse arquivo) estava parado na 0.16: agora acompanha a versão, e um
  teste confere.
- Instalado, o SIAPP guarda tudo em Documentos\SIAPP (ou na pasta da variável `SIAPP_DADOS`), inclusive o modelo de
  idioma do OCR; o texto do Início diz onde.
### Corrigido
- Os testes do GitHub falhavam desde a 0.62 por falta de bibliotecas (lasio, openpyxl) na máquina de teste.

## [0.66.0] — 2026-11-14
Dicionário de ferramentas da Baker e da Weatherford.
### Adicionado
- **Dicionário de ferramentas, versão 3**: Baker Atlas (DSL, XMF1, WGI e peças) e Weatherford, série Compact (MCG, MDN,
  MPD, MSS, MFE, MAI, MMR, MIE, MIM, MDM, MRD, MTD, MFT e peças), tirados de 29 esquemas reais do projeto, cada um
  com a fonte. Nomes de arquivo `cmi` (imagem) e `mft` (testador).
### Corrigido
- Esquemas da Weatherford saíam como Schlumberger (as frases do desenho são as mesmas); agora o fabricante vem do nome
  escrito, depois das ferramentas, e só por último do jeito do desenho.
- Ruído do OCR virava ferramenta em código curto ("OSN" = DSN, "DSL" lido como DSI); as trocas de letras parecidas só
  valem para código de 4+ letras ou com sufixo de peça.
- Esquema de uma página muito comprida (2.484 × 58.950 px) derrubava a leitura ("Image too large"); agora o OCR lê em
  faixas.

## [0.65.0] — 2026-11-14
"Ver arquivos" da ficha do poço num passo só.
### Alterado
- **Ficha do poço › Ver arquivos** abre o poço no catálogo sozinho: conecta à bacia se ainda não estiver conectada,
  mostra a categoria pela lista já salva (sem listar tudo de novo no portal) e abre a gaveta com os arquivos do poço.
  Se a categoria nunca foi listada, ela aparece só com este poço (o caminho dele no portal já é conhecido), com o aviso
  para clicar nela se quiser ver todos. Antes, com a bacia não conectada, era preciso conectar, abrir a categoria e
  procurar o poço à mão.

## [0.64.0] — 2026-11-13
Navegar melhor no perfil, nas caixas do Modelo 3D e no mapa 2D.
### Alterado
- **Perfis: a roda do mouse não "prende" mais a página.** Rolar a página por cima do perfil rola a página; para andar
  no perfil com a roda, clique nele (a borda fica destacada) ou segure Shift. Ctrl + roda dá zoom no ponto do mouse.
  Com o perfil ativo: ↑ ↓, PgUp PgDn, + − e Esc.
- **Perfis: navegador do poço inteiro** à esquerda do eixo, com a janela visível marcada; clique ou arraste para ir a
  outra profundidade. Botões ▲ ▼ (uma tela) e **escala** (1:100 a 1:5000) ao lado de + e −.
- **Perfis mais leves**: a janela busca uma faixa 3× maior que a vista e anda dentro dela sem voltar ao motor (antes,
  cada giro da roda pedia os dados de novo). A altura das trilhas acompanha o tamanho da janela (antes, 560 px fixos).
- **Modelo 3D: caixas que abrem acompanham a rolagem.** Abrir uma etapa (ou qualquer caixa numa coluna que rola) leva
  a coluna até ela, acima do pé fixo (Montar). O conteúdo também não aparece mais por baixo desse pé.
- **Mapa 2D do bloco**: zoom (Ctrl + roda, + −, duplo clique) e arraste; **Ajustar** volta ao mapa inteiro; embaixo do
  mouse, leste, norte, o valor do mapa e o poço mais perto; ◀ ▶ (ou [ ]) passam de um mapa a outro; opções menos usadas
  recolhidas em "Mais opções do desenho"; o mapa ocupa a altura da janela.

## [0.63.0] — 2026-11-13
Fontes e prioridade num lugar só, contagens com o critério ao lado e dicionário de ferramentas da Halliburton.
### Adicionado
- **Configurações › Fontes e prioridade**: a ordem das fontes de topo (AGP, transcrito, RFP, calha) e das zonas
  produtoras (tabela sua, marcados, canhoneados, testes, análise de perfis, fluido, zonas do AGP) numa tela só, gravada no
  projeto. As fontes das zonas deixam de se perder ao fechar o SIAPP. Dados consolidados e o Modelo 3D mostram o resumo e
  um botão para lá. Ver `docs/fontes.md`.
- **Como o SIAPP conta "perfil digital"**: na mesma tela, os três critérios lado a lado (conferido no portal, pasta no
  portal, baixado), com a explicação de cada um e por bacia.
- **Dicionário de ferramentas, versão 2**: 21 ferramentas da Halliburton (NGRT, SDL, DSN, FWS, HRID, SFT4, ASR, telemetria
  e acessórios…), cada uma com a fonte (o esquema real e a linha em que aparece). Tipo novo de corrida: **sísmica de poço**
  (checkshot, VSP). Nos 15 esquemas do projeto, os 12 da Halliburton saem com o tipo certo (antes, 4 não).
### Alterado
- Levantamento: ao lado da tabela de situações (que conta pastas do portal), o número de **poços** com perfil digital e o
  critério; "Procurar por tipo de dado" conta poços distintos, não pastas (um poço em duas categorias contava duas vezes).
- Painel da Comunidade: "Perfil digital" passa a usar o critério "baixado ou conferido no portal"; antes contava também
  pasta de perfil só com imagem.
### Corrigido
- Esquema da Halliburton com `DITS-ASR` não aparece mais com um laterolog da Schlumberger (DLT).

## [0.62.0] — 2026-11-13
Mapa de poços leve com o cadastro inteiro da ANP.
### Alterado
- **Mapa (4 Poços) mais rápido com muitos poços.** Medido com 32 mil poços sintéticos (o tamanho do cadastro da ANP),
  no navegador dos testes:

  | | antes | 0.62 |
  |---|---|---|
  | dados enviados à janela (todas as bacias) | 5,3 MB | 1,8 MB |
  | desenhar uma bacia grande (12 mil poços) | 0,63 s | 0,29 s |
  | desenhar todas as bacias | 1,52 s | 0,75 s |
  | trocar a cor ou clicar na legenda | 0,33 s | 0,10 s |

  Como: o motor manda só o que o mapa usa (a ficha pede o resto), com coordenadas em 5 casas (~1 m) e os textos que se
  repetem (campo, situação, acervo) uma vez só; a janela reaproveita os marcadores entre consultas e usa um só ouvinte
  de clique para todos; o rótulo do poço é criado quando o mouse passa por ele.

## [0.61.0] — 2026-11-12
Trocar de aba sem recarregar à toa; registros que crescem sem regravar o arquivo inteiro.
### Alterado
- **Trocar de aba só relê o que mudou**: o motor devolve uma "marca" barata da pasta do projeto (data e tamanho dos
  arquivos dos dois primeiros níveis); a aba só recarrega se a marca mudou desde a última vez (ou se já faz 5 minutos).
  Clicar na aba que já está à frente, ou apertar **F5** (novo atalho, "Reler a aba"), relê na hora. Início e Comunidade
  continuam relendo sempre.
- **Registro de downloads e resumo dos textos** (`bruto/registro_downloads.json`, `texto/resumo.json`): cada download
  ou documento processado vira uma linha num arquivo ao lado (`….mudancas.jsonl`), em vez de regravar o JSON inteiro;
  a cada 500 linhas tudo volta para o JSON. Os arquivos antigos continuam valendo, sem conversão.
### Corrigido
- Uma linha cortada no fim do histórico (o app fechou no meio da gravação) não engole mais o evento seguinte.

## [0.60.0] — 2026-11-12
Ficha do poço em página inteira e limpeza do código.
### Adicionado
- **Ficha do poço em página inteira**: na aba Poços, o botão **Página inteira** põe a ficha no lugar do mapa, com as seções
  em colunas; **Ao lado do mapa** volta. Fica lembrado; fechar a ficha mostra o mapa de novo.
### Alterado
- **Histórico do projeto** num arquivo próprio (`historico.jsonl`), uma linha por evento: o `siapp.json` deixa de ser
  regravado inteiro a cada ação (o histórico antigo passa para lá na primeira abertura, sem perder nada).
- Modelo 3D: os botões do pé da lateral (Montar, Trazer o campo e montar, Ler as trajetórias) não se espremem mais.
- Limpeza (revisão de 11/11): "tirar acento" num lugar só (`motor/texto.py`) para os leitores casarem nomes do mesmo jeito;
  8 funções sem uso apagadas; atributos da API declarados desde o começo; teste que acusa nome repetido entre as partes da
  API; `docs/roteiro.md` atualizado.

## [0.59.0] — 2026-11-12
Modelo 3D em "receita", OCR sem travar a janela e os pedidos pequenos das anotações.
### Alterado
- **Modelo 3D**: os passos da lateral vêm recolhidos, cada um com uma linha do que está escolhido (poços, método e escala,
  unidades e grade) e **Alterar**; **Montar o bloco** fica sempre à vista no pé da lateral, com **Ler as trajetórias**;
  "Blocos anteriores" recolhido. Sobre o visor, abas **Visualizar**, **Validar**, **Mapa 2D** e **Exportar**, cada uma com
  o seu grupo de botões e quadros (antes, tudo empilhado acima e abaixo do bloco).
- **OCR num processo à parte**: o reconhecimento de texto roda em outro processo do mesmo Python do app (no Windows, sem
  console). A janela continua respondendo enquanto os documentos são lidos ("Não respondendo" acabou) e **Cancelar** para
  na hora, no meio da página. Se o processo não puder ser criado, lê como antes.
- **Leituras sem fila**: o mapa, a ficha, a busca de poço, o resumo do levantamento e o Início leem o banco sem esperar o
  levantamento, os downloads ou o OCR terminarem de gravar.
- **Abertura mais rápida**: o tipo de cada arquivo baixado é conferido pelo conteúdo uma vez; depois, só nos arquivos que
  mudaram (antes, toda abertura relia o começo de todos).
- O SIAPP passa a **reabrir no arranjo padrão** (lembrar o arranjo das janelas vem desligado; liga em Configurações).
- O botão "Importar terras indígenas" saiu da tela (o código fica).
- Testes de interface com os eventos do motor na mesma ordem do pywebview (antes da resposta).
### Adicionado
- **Largura da barra lateral**: arraste a borda direita (240 a 720 px); fica guardada por aba. Dois cliques na borda voltam
  ao padrão.
- **Documentos**: **sumário do PDF** (os marcadores do arquivo, quando ele tem) para pular para a seção; **Reler os do
  filtro** lê de novo os documentos filtrados, também os já lidos (ex.: aplicar a segunda leitura a uma pasta); a página
  editada à mão aparece na legenda e com uma barra ao lado do texto.
- **Perfis**: filtro da lista de arquivos por poço ou nome, em qualquer grafia (`7-GMR-0013` acha o 7-GMR-13-RN).
- **Mapa**: **Só os destacados** esconde os outros poços.
- **Buscar por tipo**: **Todos os tipos** (com o campo preenchido, é "tudo do campo") e **Nenhum**.
- **Produção da ANP**: o que é cada número — soma do período, último mês, in place, produzido até — numa frase e ao passar
  o mouse.

## [0.58.0] — 2026-11-12
Projetos em pastas separadas, Início com o estado de cada módulo e o atalho que se atualiza sozinho.
### Adicionado
- **Projetos**: cada projeto é uma pasta com o seu banco, arquivos e modelos. O principal continua no `ambiente_teste`; os
  novos ficam em `projetos\<nome>`. No Início, cada projeto é um cartão com nome, bacias, números e um minimapa dos poços;
  **Novo projeto** pede nome e bacias. Abrir outro projeto reabre o SIAPP já nele, e ele passa a abrir da próxima vez.
- **Módulos no Início** com o estado real do projeto: bacias levantadas, documentos sem texto, perfis não lidos, cadastro da
  ANP, última seção e último modelo 3D, e o botão do próximo passo.
- **O atalho atualiza o SIAPP**: antes de abrir, traz a versão nova do GitHub (como um `git pull`, só quando é seguro: nada
  mudado à mão na pasta) e, se precisar, instala as bibliotecas novas. Desliga em Configurações.
- Ajuda › **Novidades desta versão** (do CHANGELOG) e o aviso "SIAPP atualizado: 0.57.0 → 0.58.0" na primeira abertura.
- Diagnóstico › **Botão fixado na barra de tarefas**: diz se o botão fixado do SIAPP está certo e corrige o que não tem a
  identidade do SIAPP (era ele que juntava o prompt de outra automação no ícone do SIAPP).
### Alterado
- O Início deixou de ter a lista "Etapas do trabalho" e o texto de boas-vindas; o nome do projeto no topo vem do projeto.
### Corrigido
- A leitura dos formulários ao abrir o projeto parava num teste a cabo com a temperatura máxima escrita com a unidade
  (`136.0000 DEGF`) e nenhum documento depois dele era lido. Agora o número é lido, e um arquivo com problema não impede os
  outros.

## [0.57.0] — 2026-11-12
Interface reorganizada pelo fluxo do trabalho: abas numeradas, busca de poço, atalhos, menu Ajuda e avisos onde importam.
### Adicionado
- **Busca de poço** no alto (**Ctrl+K**): acha o poço em qualquer grafia (`7-GMR-0013`, `gmr13`, nome do operador, apelido),
  no cadastro da ANP, nos apelidos e nas pastas do REATE; Enter abre a ficha. API nova `buscar_pocos`.
- **Atalhos de teclado editáveis** (Ajuda › Atalhos de teclado): Ctrl+0 a Ctrl+6 para as abas, Ctrl+Enter para a ação principal da
  tela, Ctrl+E, Ctrl+B, F1 e outros. Se a tecla nova já for de outra ação, as duas trocam. Ficam nas preferências.
- **Avisos de primeira vez** antes de processar documentos (OCR), calcular a avaliação e montar o modelo 3D: três frases sobre o
  que não dá para usar às cegas, com "Não mostrar de novo".
- **Menu Ajuda**: Guia do REATE e Limites e confiabilidade (saíram do Início), Atalhos, Diagnóstico e Sobre.
- **Nome do projeto** na barra do alto; clicar leva ao Início.
- Erros (e o fim de trabalhos longos) aparecem também no **canto da tela**.
- Documento novo: `docs/interface.md`.
### Alterado
- **Abas na ordem do trabalho**: Início, 1 Acervo, 2 Documentos, 3 Perfis, 4 Poços, 5 Correlação, 6 Modelo 3D; Viabilidade e
  Comunidade no menu **Mais**. Correlação e Modelo 3D viraram abas próprias (antes, Interpretação com duas subabas).
- **Acervo** (antigo Dados): subabas no topo da área; Cadastro, Produção, Camadas e Dados consolidados em "Mais". Sem lateral vazia.
- Barra do alto numa linha só até 1.180 px: Dividir e Abrir em janela foram para o menu **⋯**; os rótulos somem antes de quebrar.
- Telas do Acervo usam a largura toda (antes, um cartão na metade esquerda e a outra metade vazia).
- Textos de ajuda longos da lateral ficam atrás de um **?**; estados vazios com uma frase e "Saiba mais".
- Correlação: linha, desenho e seções anteriores recolhidos; **Montar a seção** sempre à vista.
- Um botão principal por tela: "Calcular a viabilidade" passou a principal; "LAS" (Perfis) e "Ler os intervalos" (Modelo 3D),
  secundários.
- Modelo 3D: "zonas produtoras (net pay)" virou "zonas produtoras (intervalos dos documentos)": não são o net pay da avaliação.
### Corrigido
- Ao abrir o projeto, a aba que estava na tela não carregava (só ao trocar de aba). O aviso "projeto aberto" chegava antes da
  resposta e marcava o projeto como aberto cedo demais.
- A subaba "Procurar por tipo" ou "Arquivos baixados" não era lembrada ao reabrir.
- Teste do lançador falhava fora do Windows (caminho montado com a barra do sistema; agora sempre a do Windows).

## [0.56.0] — 2026-11-04
Várias bacias no bloco 3D, tabela do usuário com nomes à mão e mapa 2D com curvas de nível.
### Adicionado
- **Bloco 3D › Poços › "todos os poços da bacia"**: a lista de bacias virou **caixas de marcação**, com a contagem de poços de
  cada uma. Dá para marcar Alagoas e Sergipe juntas (a bacia Sergipe-Alagoas) e montar um só bloco.
- **Tabela de zonas do usuário** (Bloco 3D › Unidades › zonas produtoras): o cabeçalho `ID_well` vale como coluna do poço, e os
  nomes são achados mesmo **sem a sigla do estado** (`7-GMR-28A` → `7-GMR-28A-RN`) e **com o número do intervalo no fim**
  (`7-GMR-8-1`, `7-GMR-8-2` → poço `7-GMR-8-RN`), como na tabela feita à mão do modelo de Guamaré.
- **Bloco 3D › "Mapa 2D com curvas de nível"**: vista de cima do terreno, do topo ou da espessura de cada camada ou zona
  produtora, no estilo dos mapas de artigo: cores por faixa, **curvas rotuladas** a cada N metros (automático ou o que você
  digitar), poços em círculos brancos (com ou sem nome), eixos em **metros a partir do centro do bloco** e barra de cores.
  Opções: paleta (viridis, plasma, azuis, relevo, cinza), inverter as cores, mostrar como **profundidade** (positiva para baixo, do nível do mar ou **da mesa rotativa**, como nas tabelas de poço),
  ligar ou desligar cores de fundo, curvas e poços, rotular 1 a cada N curvas e título. Salva em SVG, PNG (300 ppp) e PDF.
  Sem biblioteca de gráficos: as curvas saem de um marching squares próprio (`motor/bloco_mapa2d.py`).
### Alterado
- A API `bloco_selecionar` aceita `bacias` (lista); o texto único `bacia` continua valendo.

## [0.55.0] — 2026-11-01
Zonas produtoras (net pay) no bloco 3D.
### Adicionado
- **Bloco 3D › Unidades › "zonas produtoras (net pay)"**: em vez dos topos de formação do AGP, o bloco usa o **topo e a base de cada
  reservatório**, poço a poço. Cada reservatório gera uma superfície de **topo** e outra de **base**; a espessura (isópaca) sai da
  diferença. Os mapas (GeoTIFF e XYZ), o CSV, o bloco fechado, a validação cruzada, o ECLIPSE e o modelo 3D funcionam com elas.
- **Intervalos de várias fontes**: canhoneados (RFCP), testes de formação (RFP/TFR), análise de perfis do operador (RFP), amostra de
  fluido (PVT), zonas-reservatório do AGP, intervalos que você marcou e a **sua tabela**. A ordem das fontes é a prioridade, e dá para
  usar a de maior prioridade ou o **envelope** (do menor topo ao maior fim).
- **Mais de um reservatório**: os intervalos de todos os poços são agrupados pela profundidade (tolerância editável, 20 m) e numerados do
  mais raso ao mais fundo. Dá para **escolher quais reservatórios mostrar** (por exemplo, só o raso), renomeá-los e **mover, ignorar ou
  corrigir** cada intervalo.
- **Aviso de OCR**: cada intervalo diz se veio de página com texto digital ou lida por **OCR (conferir)**, com o documento e a página, e o
  resumo conta quantos dos intervalos usados vêm de OCR.
- **Sua tabela** (CSV ou Excel: poço, topo, base, reservatório opcional, lat/lon ou X/Y em UTM com zona): vira fonte, pode fornecer as
  coordenadas dos poços e é **comparada** com o que o SIAPP escolheu (diferença de topo e de base por poço).
- **CSV de zonas** (`<bloco>_zonas.csv`): um intervalo por linha (poço, reservatório, fonte, topo e base em profundidade medida e cota,
  espessura, lat/lon e UTM), no desenho da tabela que se faz à mão.
- `docs/zonas-produtoras.md`; testes (motor, saídas e interface).
### Limites
- O agrupamento é pela profundidade, não pela geologia: falhas podem dividir um reservatório. Aumente a tolerância ou mova os intervalos.
- "Zona produtora" aqui é o intervalo que os documentos indicam, não o net pay por corte de Vsh, φ e Sw (esse continua na avaliação).
- Os números de OCR erram: confira cada profundidade na imagem do documento.

## [0.54.0] — 2026-10-31
Dados › Arquivos baixados.
### Adicionado
- **Arquivos baixados**: tudo o que está em `ambiente_teste\bruto`, de qualquer formato (planilhas, SEG-Y, ZIP, textos… e não só
  PDF e perfis), em **árvore** (bacia › poço › pasta) e **lista**. Cada arquivo mostra formato, tamanho, data do download, **o que o
  SIAPP fez com ele** (lido, texto extraído, perfil inventariado, ainda não lido, sem leitor, com erro, incompleto) e **onde o
  dado aparece** (ficha do poço, Perfis, Documentos, Seção, Bloco 3D…). O AGP, os dados direcionais e os esquemas de
  ferramentas, lidos pelo levantamento, também aparecem como lidos.
- Busca por nome, poço ou pasta; filtros por tipo, "lido?" e bacia.
- **Abrir** (programa padrão do Windows; programas e scripts como `.exe`, `.bat`, `.vbs`, `.ps1`, `.lnk` **nunca** abrem pelo
  SIAPP), **Mostrar na pasta** (Explorer com o arquivo selecionado), **Ver na ficha** (ficha do poço no Mapa) e **Apagar**.
- **Apagar manda para a Lixeira do Windows** (dá para restaurar; se a Lixeira falhar, não apaga). Antes, a tela mostra o que sai do
  SIAPP (dados lidos do arquivo, perfil inventariado, texto extraído e a busca nele) e o que **fica** (suas transcrições e
  páginas corrigidas continuam no banco; só perdem o arquivo de origem). O registro de procedência dos downloads não pode ser apagado.
### Corrigido
- Na nova tela, a busca só reage ao digitar (não ao sair do campo): clicar num botão logo depois de digitar não perde mais o clique.

## [0.53.1] — 2026-10-31
### Corrigido
- **O atalho e a janela do SIAPP agora são o mesmo botão na barra de tarefas.** Antes, o `SIAPP.lnk` (que abre o `wscript` e
  o `SIAPP.vbs`) não tinha identidade (AppUserModelID), e as janelas tinham a `SIAPP.Pocos.SIAPP`: o Windows via dois programas.
  O atalho fixado ficava de um lado e a janela aberta, rotulada "Python" (o nome do `pythonw.exe`), do outro.
  Agora o atalho recebe a mesma identidade, e cada janela do SIAPP (principal, de aba e a janelinha de carregamento) recebe
  também o nome **SIAPP**, o ícone e o comando de reabertura pelo lançador silencioso. Fixar a janela aberta na barra cria um
  atalho que abre o SIAPP, não o `pythonw.exe`.
- O `SIAPP.lnk` da 0.47 (sem identidade) é refeito sozinho na próxima abertura.
### Para quem já fixou o SIAPP na barra
- O atalho **já fixado** é uma cópia que o Windows guardou: ele não ganha a correção. Desafixe (botão direito › Desafixar) e
  fixe de novo, a partir da janela aberta ou do `SIAPP.lnk` novo.

## [0.53.0] — 2026-10-31
Segunda leitura (OCR) das páginas ruins.
### Adicionado
- **Segunda passada do OCR**: nas páginas escaneadas em que a primeira leitura (300 dpi) tem menos de 60 % das palavras
  conhecidas pelo dicionário, o SIAPP lê de novo a 450 dpi com outro limiar de preto/branco (Otsu) e **fica com a leitura
  de mais palavras de verdade**, desde que ganhe pelo menos 3 pontos. As duas leituras ficam registradas na página
  (`ocr.passadas`, `ocr.escolhida`). Caixa "Segunda leitura das páginas ruins (mais lento)" em Documentos, ligada por padrão.
- Medido em 9 páginas escaneadas reais de uma pasta de poço: a segunda leitura melhorou 6 páginas (+7 a +15 pontos de
  legibilidade), piorou 2 (mantida a primeira) e empatou 1. Custo: uma página ruim leva cerca de 2× mais tempo.
### Alterado
- `VERSAO_EXTRACAO` passa a 2. Documentos já lidos **não são relidos sozinhos**: para aplicar a segunda leitura, processe-os
  de novo (Processar este documento).
### Observação
- Legibilidade é palavras conhecidas, não exatidão: números (profundidades, datas) continuam pouco confiáveis no OCR e
  seguem entrando no banco só por transcrição conferida na imagem.

## [0.52.0] — 2026-10-31
Viabilidade: diâmetro pela vazão, correção pela inflação e restrições ambientais.
### Adicionado
- **Diâmetro do duto pela vazão**: informando vazão (m³ padrão/dia), pressão e temperatura do duto e a velocidade máxima, o
  SIAPP calcula o diâmetro interno mínimo (continuidade, com a vazão levada da condição padrão à do duto pela densidade de
  Peng-Robinson) e, se quiser, sobe para o tamanho comercial (NPS) seguinte. Entra no custo e na memória de cálculo. A
  velocidade de 15 m/s é só um ponto de partida do SIAPP, declarado como tal; não considera queda de pressão nem parede.
- **Correção do custo pela inflação**: IPCA ou INCC-M, da data-base da referência de custo até o mês escolhido (padrão: o
  último da série). As séries vêm do Banco Central (SGS 433 e 192), são baixadas na hora e guardadas em
  `ambiente_teste/indices/`; sem internet, usa a cópia. O fator, o período e a data do download vão para a memória.
- **Restrições ambientais**: camada de **UCs federais** (ICMBio, via INDE) em Dados › Camadas geográficas e botão
  **Importar terras indígenas…** (shapefile em zip ou GeoJSON da FUNAI, porque o servidor da FUNAI não abriu com
  certificado válido). Na Viabilidade, **Restrições ambientais no traçado** lista as áreas atravessadas pela linha reta
  até cada infraestrutura, com o trecho dentro (amostrado de 0,1 em 0,1 km). É triagem, não traçado nem licenciamento.
- `docs/viabilidade.md`; testes com sessão falsa (sem rede) e uma conferência ao vivo da série do Banco Central.

## [0.51.0] — 2026-10-31
Download em lote por seção, campo e mapa.
### Adicionado
- **Procurar por tipo de dado, restrito a um grupo de poços**: pelo **campo** (caixa "Só os poços do campo", pelo
  cadastro da ANP), pelos **poços da Seção** (botão "Dados destes poços") ou pelos **poços destacados no Mapa** (mesmo
  botão). Os tipos mostram quantos poços *desse grupo* têm cada dado; dali se marca, vê no mapa, exporta CSV e **baixa
  só os arquivos do tipo** (nada vem marcado; confirmação com o total). A restrição aparece como uma etiqueta que se tira.
- Com isso o download em lote cobre seção, campo e mapa; o filtro por tipo evita baixar o poço inteiro.

## [0.50.0] — 2026-10-31
Testemunho × perfil.
### Adicionado
- **Avaliação de formação › Comparação com o testemunho**: a porosidade dos plugs (laboratório) ao lado da porosidade da
  avaliação, na mesma profundidade, com a diferença em pontos percentuais, erro médio, RMSE e correlação. Só aparece
  quando o poço tem plugs lidos (0.48). Diz o quanto diferem, não qual está certo.
- **Deslocamento do testemunho pelo gama**: com o gama do testemunho (COREGAMA), o SIAPP procura o deslocamento de
  profundidade (até ±5 m) que mais aproxima o gama do testemunho do gama do perfil (correlação de Pearson) e mostra a
  segunda comparação já com ele. Só dá o deslocamento como confiável com correlação ≥ 0,6, pico destacado e fora da
  borda da busca; senão avisa e não sugere aplicar.
- `motor/testemunho.py`; testes com dados sintéticos de deslocamento conhecido.

## [0.49.0] — 2026-10-31
Procurar poços por tipo de dado.
### Adicionado
- **Dados › Procurar por tipo de dado**: marque os tipos que procura (petrofísica básica e avançada, PVT, geoquímica,
  sísmica de poço, teste de formação, perfis, direcionais, AGP, PAG, esquemas, fotos de rocha…) e veja em quais poços
  há **todos** ou **pelo menos um** deles, com a quantidade e o tamanho dos arquivos de cada tipo. Responde pelo
  levantamento do acervo já feito: **não baixa nem pede nada ao portal**. Nada vem marcado.
- O tipo vem do nome da pasta, juntando as várias grafias que o REATE usa para a mesma pasta (inclusive a com erro
  `Petrofica_basica`).
- Com os poços que você marcar: **ver no mapa** (até 300), **baixar só os arquivos dos tipos procurados** (com total
  e confirmação, pela fila de downloads de sempre) e **exportar a busca em CSV** (um arquivo do portal por linha).
- `docs/tipos-de-dado.md`; testes de motor, de ponte e de interface.

## [0.48.1] — 2026-10-31
### Corrigido
- **Petrofísica básica: a pasta tem várias grafias no acervo.** O leitor da 0.48 só reconhecia `PETROFISICA_BASICA`
  (3 poços do acervo); o levantamento mostra 162 poços, a maioria em `PETROFISICABASICA`, e ainda `Petrofisica_basica`,
  `Petrofisicabasica` e `Petrofica_basica` (com erro de grafia). Agora todas são reconhecidas; a `PETROFISICAAVANCADA`
  (permeabilidade relativa, pressão capilar) continua fora, por ser outro tipo de dado.

## [0.48.0] — 2026-10-31
Petrofísica básica de testemunho (fecha o Bloco 9).
### Adicionado
- **Leitor de petrofísica básica** (`motor/petrofisica.py`), para a pasta `PETROFISICA_BASICA` do REATE:
  plugs (profundidade, porosidade, densidade, permeabilidade longitudinal, pressão, tipo, direção e número da
  amostra) e **gama do testemunho** (`*_COREGAMA.xls`). Lê `.xls` e `.xlsx`, acha as colunas pelo cabeçalho,
  entende números em texto com vírgula decimal ("206,39"; "1.234,5") e guarda colunas desconhecidas em
  `extra.colunas`, sem perder nada. Testado com as planilhas do 1-ALG-1-RN.
- **Ficha do poço**: blocos "Petrofísica de testemunho — plugs" (tabela, faixas de porosidade e permeabilidade) e
  "Gama do testemunho (COREGAMA)". Os mesmos plugs vindos em duas planilhas aparecem uma vez, com a outra em
  "também em".
- **Dados consolidados**: tema "Petrofísica de testemunho" com as duas fontes.
- `docs/petrofisica.md`; testes com planilhas sintéticas (`tests/petrofisica_util.py`).
### Observação
- A planilha não declara a unidade da **densidade**; o SIAPP a mostra como vem, sem unidade, e avisa na ficha.

## [0.47.0] — 2026-10-31
O SIAPP abre como um programa, sem a janela de prompt.
### Adicionado
- **Lançador silencioso** (`lancador/`, `SIAPP.pyw`, `SIAPP.vbs`): dois cliques no atalho abrem uma janelinha de
  carregamento com o ícone, o nome, a versão e uma barra de progresso, com os passos "Conferindo os arquivos",
  "Preparando os componentes" e "Abrindo o projeto". Ela some quando a janela principal aparece (o SIAPP avisa o
  lançador por um arquivo-sinal). Nenhum console aparece, nem na tela nem na barra de tarefas.
- A primeira abertura (sem `.venv`, ou com a `.venv` quebrada, por exemplo depois de renomear ou mover a pasta)
  passa pela janelinha: o ambiente é criado e as dependências instaladas escondidas; as dependências só são
  reinstaladas quando o `requirements.txt` muda.
- **Erros na própria janelinha**, em português simples, com **Copiar detalhes**; o detalhe vai para
  `ambiente_teste/lancador.log` (e o que o app imprimir, para `ambiente_teste/siapp-saida.log`).
- **`SIAPP - diagnóstico.bat`**: o antigo `iniciar.bat`, com console e cada passo, para investigar problemas.
- A janelinha e a janela principal usam o mesmo ícone e a mesma identidade na barra de tarefas
  (`SIAPP.Pocos.SIAPP`).
- Testes de unidade do lançador (`tests/test_lancador.py`), que rodam fora do Windows.
- `CLAUDE.md` com as regras do projeto e as fontes de contexto; `docs/roteiro.md` com o que falta.
### Alterado
- `iniciar.bat` não mostra mais o prompt: só chama o `SIAPP.vbs`.
- `SIAPP.lnk` abre o lançador silencioso e é **recriado** quando o destino ou a pasta não batem com a pasta atual.
- A pasta do app passa a se chamar **SIAPP** (era `siapp.vf`); as menções foram trocadas.

## [0.46.0] — 2026-10-30
O ícone do SIAPP.
### Adicionado
- **Ícone próprio**: um "S" formado pelas curvas de raios gama (verde) e resistividade (vermelho), com o amarelo do
  crossover entre elas, sobre papel de perfil com grade log e cortado por um marcador de topo de formação.
- `recursos/icone/siapp.ico` com 8 tamanhos (16 a 256 px), **cada faixa com o seu desenho**: a 16 e 20 px, sem
  grade, com borda e topo encaixados na grade de pixels e cores mais fortes; a 24–40 px, só as linhas principais
  da grade, cada uma numa coluna de pixel inteira. Fontes em SVG e um LEIA-ME na mesma pasta.
- No Windows, a janela principal e as janelas de aba mostram o ícone na barra de título, na barra de tarefas e no
  Alt+Tab (antes, o do `python.exe`). O SIAPP ganha identidade própria na barra de tarefas e não se agrupa mais com
  outros programas em Python.
- **Atalho com o ícone**: na primeira abertura no Windows, o SIAPP cria `SIAPP.lnk` na própria pasta (abre pelo
  `iniciar.bat`); dá para copiar para a Área de Trabalho ou fixar no Iniciar e na barra de tarefas.
- O ícone aparece também ao lado do nome SIAPP no topo da janela.

## [0.45.0] — 2026-10-29
Topos de várias fontes: ver as diferenças, saber de onde vem e escolher.
### Adicionado
- **Ficha › "Topos de formação — compare as fontes e escolha"**: por unidade, o topo do AGP, do transcrito, do RFP e
  da calha, a diferença entre eles (em vermelho acima de 5 m), o documento de cada valor e o topo usado; um seletor
  escolhe a fonte daquela unidade no poço ("padrão", uma fonte ou "não usar").
- **Ordem das fontes do projeto** (Dados › Dados consolidados): vale onde você não escolheu. Padrão: AGP →
  transcrito → RFP → calha.
- Migração 11: tabela `escolhas`. Toda escolha vai para o histórico do projeto.
### Mudado
- **Seção estratigráfica e bloco 3D usam o topo efetivo**, não só o do AGP: um poço sem AGP (como o 1-BRSA-1304-BA)
  entra na seção pelos topos do RFP nomeados pela calha, ou pelos transcritos. A coluna "fonte" diz de onde veio cada
  unidade. Onde há AGP e você não escolheu outra coisa, nada muda.
- O topo do RFP sem nome ganha o nome da formação da calha mais perto, um para um (antes, dois topos do RFP podiam
  receber o mesmo nome).

## [0.44.0] — 2026-10-29
O leitor final dos dados consolidados.
### Adicionado
- **Dados › Dados consolidados**: por tema (topos, intervalos de interesse, temperatura, pressão, fluidos, lama,
  litologia, curvas, interpretações, tempo × profundidade, trajetória, produção, outros nomes), cada fonte com
  quantos poços e registros tem no projeto, a tabela do banco onde fica e onde é usada; e os documentos lidos por
  leitor, com os que não foram lidos e os de outro poço.
- **Um poço**: os valores de cada fonte lado a lado (pelo nome em qualquer grafia), também pelo botão "Dados
  consolidados" da ficha.
- `docs/dados-consolidados.md`: o mesmo catálogo, e as lacunas que ele mostra (a seção e o bloco 3D só usam os topos
  do AGP; temperatura e lama são referência, não viram Rw sozinhas).

## [0.43.0] — 2026-10-29
Bloco 9, item 7: geoquímica e apelidos. Com ele, o bloco 9 está completo.
### Adicionado
- **Geoquímica**: a planilha da pasta GEOQUIMICADEFLUIDO (XML 2003 do Excel, xls ou xlsx) é lida pelo título das
  colunas — δ¹³C do metano, etano e propano por intervalo, com a leitura da origem do gás (termogênico, biogênico,
  misto; ordem normal ou invertida) — e, se houver, a geoquímica de rocha (COT, S1, S2, S3, Tmax, IH, IO, Ro).
  Um δ¹³C positivo por sinal duplo na fórmula (caso do 1-BRSA-1304-BA) é corrigido, com aviso.
- **Ficha**: seção de geoquímica; os avisos de cada documento aparecem na lista de documentos; "Também escrito como"
  diz de onde veio cada grafia do poço.
- A sigla da operadora na planilha de geoquímica vira apelido (os demais leitores já faziam).

## [0.42.0] — 2026-10-29
Bloco 9, item 6: sísmica de poço (checkshot).
### Adicionado
- **Checkshot do SEG-Y**: o cabeçalho de cada traço da sísmica de poço é lido (sem o sinal), pelas posições que o
  próprio cabeçalho textual declara. Sai a tabela tempo × profundidade: tempo vertical corrigido pelo afastamento da
  fonte e pela correção ao datum, TWT, velocidade média e intervalar. No 1-BRSA-1304-BA confere com o relatório da
  empresa.
- **Ficha**: tabela, gráficos TWT × profundidade e velocidade intervalar, e exportação da tabela em CSV para a
  sísmica de superfície.
- **Perfis**: a leitura do mouse mostra o TWT da profundidade.
- O registro de campo (tiro a tiro) aparece na lista de documentos; a sigla do poço na operadora vira apelido.

## [0.41.0] — 2026-10-29
Bloco 9, item 5: perfis já processados pela operadora.
### Adicionado
- **Famílias das curvas interpretadas** pela operadora: argilosidade (VSH, VCL…), porosidade efetiva e total (PHIE,
  PHIT), saturação de água (SW, SWE…) e permeabilidade (PERM, KINT…).
- **Pesquisa sem baixar**: o levantamento guarda a lista de curvas de cada arquivo, e as famílias são refeitas ao
  abrir o projeto quando o arquivo de mnemônicos muda. Em Dados › Levantamento, "Perfis já processados pela
  operadora" conta os poços e lista arquivos e curvas; no Mapa, o filtro "Com a curva" ganha "interpretação da
  operadora (Vsh, φ ou Sw)" e cada uma delas.
- **Avaliação × operadora**: com o perfil processado do poço aberto, cada avaliação mostra as médias de Vsh, φ e Sw do
  SIAPP e da operadora no intervalo e no net pay, com as diferenças grandes em destaque.

## [0.40.0] — 2026-10-29
Bloco 9, item 4: Perfil de Acompanhamento Geológico (PAG).
### Adicionado
- **Curvas do PAG** (`_PAG_curvas.las`): famílias novas na aba Perfis — taxa de penetração, gás total e
  cromatografia (C1…C5, CO₂, H₂S), peso, viscosidade e salinidade da lama, peso sobre broca, torque, rotação.
  O leitor tira as **zonas de gás** (acima de 3 × o fundo, com as razões de Haworth quando há cromatografia) e a
  **salinidade da lama**, com o Rw de uma solução de NaCl equivalente.
- **Descrição das amostras de calha** (`_PAG_DAC.xls`): rochas e porcentagens de cada amostra, fluorescência e corte,
  e a formação anotada pelo geólogo de poço → **topos pela calha**.
- **Ficha**: topos pela calha (com o topo constatado do RFP ao lado), gás na lama, fluorescência na calha,
  salinidade e o resumo da litologia. Os topos sem nome do RFP ganham o nome da formação da calha a até 10 m
  (no 1-BRSA-1304-BA: Pojuca, Marfim, Maracangalha, Candeias, Água Grande, Itaparica, Sergi, Aliança, Embasamento).
- **Perfis**: sem a litologia do AGP, a da calha faz a trilha "Litol. (calha)", com legenda.
- **Avaliação**: as zonas de gás entram como intervalos candidatos; a salinidade da lama entra na nota do Rw.
### Mudado
- Uma família de curva pode exigir unidades: DENS em lb/gal é o peso da lama, não a densidade da rocha. Os arquivos
  já inventariados são reclassificados ao abrir.
### Corrigido
- As planilhas do PVT (0.39) precisavam das bibliotecas `xlrd` e `openpyxl`, que não estavam na lista de
  dependências: num computador sem elas, a análise PVT não aparecia. Elas entraram no `requirements.txt` (o
  `iniciar.bat` instala ao abrir) e, se faltarem, o arquivo fica para ser lido na próxima abertura.

## [0.39.0] — 2026-10-29
Bloco 9, item 3: PVT.
### Adicionado
- **Análise PVT do laboratório**: as planilhas de liberação diferencial e de liberação flash da pasta "Dados De
  Rochas e Fluidos/PVT" são lidas, e a pressão de saturação é tomada como a do maior Bo. Acima dela, o SIAPP
  calcula a compressibilidade do óleo. As colunas são reconhecidas pelo título.
- **Ficha › Análise PVT**: amostra, saturação, dados do tanque, gráficos de Bo, Rs e viscosidade × pressão e a
  tabela dos estágios. **Composição** do fluido, de N₂ a C20+.
- **Viabilidade**: com uma análise PVT num poço do campo, o grau API e a densidade do gás vêm dela, antes do dado
  transcrito e da leitura automática. Bo, Rs e Bg vêm da tabela, interpolados na pressão do reservatório, no
  lugar de Standing e Sutton + Papay; a memória de cálculo diz de que poço veio cada valor. Bg sai da tabela só
  abaixo da saturação. O valor informado pelo usuário continua valendo sobre o medido.
- A sigla do poço na operadora, que vem na planilha, vira apelido.
### Mudado
- A seção da ficha passou a se chamar "Formulários da ANP, testes e análises de laboratório".

## [0.38.0] — 2026-10-29
Bloco 9, item 2: pressões.
### Adicionado
- **Teste de formação a cabo** (SFT, RFT, MDT…): o DLIS indexado por tempo é lido estação por estação. Para cada
  uma, o SIAPP tira a hidrostática da lama, a pressão da formação no último patamar, o patamar anterior, os
  pré-testes e a inclinação do fim do patamar, e diz se a pressão estabilizou. No 1-BRSA-1304-BA, a diferença para
  o RFP ficou em até 0,1 kgf/cm² nas 8 estações.
- **Teste de formação (TFR)**: o ZIP é lido por dentro, inclusive ZIPs dentro do ZIP. Do relatório de
  interpretação saem a estática, a pressão de fluxo, a vazão, o °API, a temperatura, o IP, a permeabilidade
  efetiva, o skin, o raio de investigação, o modelo, a conclusão, os fluxos e os parâmetros adotados. Dos
  manômetros (.TPR) saem a série e os extremos de cada um, com o registrador usado na interpretação marcado.
- **Ficha › Pressões × profundidade**:
  - gráfico com os pontos do teste a cabo, dos formulários e do TFR, e a lama;
  - tabela em que cada ponto vai para o grupo A ou B;
  - **gradiente** de cada grupo, com a densidade e o fluido compatível;
  - **contato** entre os dois grupos;
  - curva pressão × tempo de cada estação e de cada manômetro.

  No 1-BRSA-1304-BA, os grupos dão óleo (0,70 g/cm³) e água (1,05 g/cm³), com contato a 1.694 m.
- **Ficha › relatório do TFR**: tabela dos resultados e dos fluxos.
- Formulários CDPE novos: **Relatório de Descoberta**, **Relatório de Perfilagens Realizadas** e **Relatório de
  Reentrada**. Um CDPE de título desconhecido é guardado com o título e o texto, sem erro.
- O intervalo do TFR e as temperaturas do TFR e da sonda a cabo entram na avaliação de formação.
- A sigla do poço na operadora vira apelido. Ela vem do relatório do TFR, dos manômetros e do título do DLIS.
### Mudado
- O mesmo dado em dois formulários aparece uma vez, o do formulário de maior prioridade, com a anotação "também
  em" para o outro.
- Os leitores reconhecem o arquivo pelo caminho (nome e pasta), não só pelo nome.
- Leitor dos formulários na versão 2: os formulários já lidos são lidos de novo ao abrir o projeto.
### Corrigido
- Abrir o DLIS do teste a cabo na aba Perfis dava o erro "índice ETIM em unidade desconhecida". Agora a mensagem
  explica que o arquivo é indexado por tempo e indica onde ver os dados.

## [0.37.0] — 2026-10-29
Bloco 9, item 1: os formulários da ANP na pasta de poço.
### Adicionado
- **Leitura dos formulários CDPE da ANP** — Relatório Final de Poço (RFP), Relatório Final de Completação (RFCP) e
  Notificação/Relatório de Perfuração. São PDFs com texto e leiaute fixo; o SIAPP lê pela posição do texto, sem OCR,
  assim que o arquivo é baixado (e, ao abrir o projeto, os que já estavam baixados). Traz dados gerais e
  coordenadas, topos previstos × constatados, indícios, testemunhos, amostras laterais, análise de perfis, testes
  de formação (°API, vazão, pressão estática), temperaturas lidas e extrapoladas, amostragem de calha, revestimento
  e intervalos canhoneados, coluna de produção, teste na completação, fases da perfuração com o fluido e o peso
  da lama, e as observações.
- **Ficha do poço › Formulários da ANP**: tudo isso em tabelas, com °C e psi ao lado, e o botão "Ler os formulários
  de novo".
- **Avaliação de formação**: os intervalos da análise de perfis (RFP), os canhoneados (RFCP) e os testes com
  intervalo entram como intervalos candidatos; as temperaturas do RFP e o fluido/peso de cada fase aparecem como
  referência para o Rw, ao lado das do AGP.
- **Perfis**: topos constatados do RFP (marrom pontilhado; dão nome às unidades no eixo quando não há AGP) e faixa
  vermelha nos intervalos canhoneados.
- **Apelido automático**: a "sigla do poço na base do E&P" do RFCP (ex.: 1-BRSA-1304-BA = 1-FPA-1-BA) e o nome do
  poço para o operador viram outras grafias do poço — sem tomar o nome de outro poço do cadastro.
- Arcabouço comum dos leitores de dados do poço (`motor/dados_poco.py`, migração 10: `leituras` e `dados_poco`),
  com versão do leitor: um leitor melhorado relê sozinho os documentos lidos pelo anterior.

## [0.36.0] — 2026-10-29
Anotações de 29/10, antes do Bloco 9.
### Adicionado
- **Onde procurar o GR limpo e o da argila** (avaliação de formação): no arquivo inteiro, numa janela (topo e base)
  ou só nos intervalos; com P5 e P95 ou com mínimo e máximo. As duas linhas aparecem tracejadas na trilha do GR, o
  resultado mostra os valores e uma explicação na tela diz como cada opção funciona.
- **Legenda da litologia** dos perfis, com as classes de rocha do trecho visível.
### Mudado
- O GR limpo e o da argila automáticos passam a ser procurados **no arquivo inteiro** (antes: só nos intervalos).
  Num intervalo-alvo todo de arenito, o P95 dos intervalos não era folhelho e o Vsh saía alto demais. Avaliações
  antigas são refeitas do jeito antigo. Avisos quando o contraste entre os dois é pequeno.
### Corrigido
- O selo do arquivo ficava em "baixando" depois de terminar o download (o fim chegava, mas com o nome do evento
  trocado pelo tipo do arquivo). O arquivo já baixava certo; agora o selo vira "baixado" e o botão de abrir aparece.

## [0.35.1] — 2026-10-28
### Corrigido
- **"Resposta inesperada do portal: HTTP 503" ao conectar uma bacia**, enquanto o portal abria no navegador. O
  REATE tem dois servidores (200.237.2.133 e .134) e um deles estava respondendo 503 a tudo; o SIAPP caía sempre
  nele. Agora, diante de 502/503/504 ou de falha de conexão, tenta o outro servidor e fica no que responde. Se
  nenhum responder, a mensagem diz que o REATE está fora do ar e o que cada servidor respondeu.

## [0.35.0] — 2026-10-28
Bloco 8 do teste da 0.29: Comunidade.
### Adicionado
- **Painel de preenchimento e contribuição** (Comunidade › Painel): dos poços com pasta no REATE, quantos têm
  documentos, perfil, topos (AGP ou transcritos), dados transcritos, páginas revisadas, interpretações e
  produção — em número e porcentagem, no total e por bacia; quem contribuiu (dados, topos, correções do OCR,
  palavras, páginas, interpretações; poços; origem; período); atividade por mês; e onde ajudar (poços com
  perfil e sem topo, com documentos e sem dado transcrito).
- **Biblioteca de interpretações de perfil** (Comunidade › Biblioteca): a avaliação de formação calculada na
  aba Perfis pode ser compartilhada (título e comentário) com o arquivo (hash), as curvas, os métodos, os
  parâmetros e o resumo de cada intervalo — sem as curvas calculadas. Buscar por poço, autor, bacia e origem;
  ver os parâmetros; **comparar** de 2 a 6 lado a lado (intervalos casados pela profundidade, diferenças
  destacadas), inclusive com avaliações suas ainda não compartilhadas; **refazer nos Perfis** com os mesmos
  intervalos, curvas e parâmetros, e comparar o resultado com o original.
- **Formato de contribuição v3**: as interpretações vão no pacote e na base comunitária (tabela opcional
  `interpretacoes`), com autor e origem; importar, desfazer e aplicar a base valem para elas como para os
  dados transcritos. Os formatos 1 e 2 continuam aceitos. O SIAPP-dados (em `_publicar`) foi atualizado junto:
  esquema v3 (que também passa a aceitar o tipo `trecho`), validador e compilador.
- Na aba Perfis, uma nota avisa quando a biblioteca tem interpretações do poço aberto.
### Corrigido
- Duas avaliações de formação calculadas no mesmo segundo gravavam o mesmo registro em `execucoes/` (a segunda
  apagava a primeira). Agora a segunda ganha um sufixo.
- No modo escuro, os selos verdes ("ok") e vermelhos ficavam com fundo claro.

## [0.34.0] — 2026-10-28
Bloco 6 do teste da 0.29: Mapa e Seção.
### Adicionado
- **Legenda do mapa clicável**: um clique esconde ou mostra a categoria (só no cadastro, pasta no REATE, arquivos
  baixados; ou as do levantamento do acervo), dois cliques mostram só ela; "com dados transcritos" filtra só esses.
  A legenda mostra quantos poços há em cada categoria, e a lista avisa quantos estão escondidos.
- **Destacar poços**: um ou vários (pela barra lateral ou "Destacar no mapa" na ficha), com a cor escolhida,
  maiores e com o nome sempre à vista — mesmo fora do filtro. Enquadrar e limpar.
- **Produção na ficha do poço** (dados abertos da ANP já baixados do campo): período, primeiro e último mês
  produzindo, acumulados de óleo, gás, água e condensado, injeção, último mês, zonas e uma linha mensal de cada
  fluido. Sem a produção do campo, a ficha leva a Dados › Produção da ANP já no campo.
- **Seção pela linha desenhada no mapa**: cliques marcam A, os pontos intermediários (com curvas) e B; o mapa mostra
  a faixa de busca e numera os poços com topos no AGP ao longo da linha; "Abrir na Seção" monta a seção nessa ordem.
  Atalho também na aba Seção.

## [0.33.0] — 2026-10-28
Bloco 5 do teste da 0.29 (Perfis) e as cores do modo escuro.
### Adicionado
- **Sugerir curvas para um objetivo** (aba Perfis): litologia e correlação, porosidade, saturação de água,
  avaliação de formação, qualidade do poço, geomecânica. Marca a melhor curva de cada família que o arquivo
  tem, diz o porquê do conjunto e o que falta.
- **Buscar curva** por mnemônico, descrição, unidade ou família.
- **Faixa visível ao arrastar** sobre os perfis, em todas as trilhas, com topo, base e espessura.
- **"Fonte" e "qualidade" dos topos do AGP** explicadas na tela ("AGP antigo", "questionável"): na aba Perfis,
  na tabela da seção e na ficha do poço (que ganha a coluna Qualidade, com "questionável" em destaque). No
  eixo de profundidade dos perfis, o mouse num topo do AGP mostra nome, fonte e qualidade.
### Corrigido
- **Modo escuro**: textos e legendas dentro do visor do bloco 3D, da figura da seção, dos perfis, da página do
  documento e da legenda do mapa ficavam claros sobre fundo branco. Essas áreas agora são "papel": fundo branco
  e texto escuro em qualquer tema, como as figuras exportadas.
- **Cabeçalhos cortados nos perfis**: o nome da curva quebra a linha em vez de ser cortado, e todos os cabeçalhos
  têm a mesma altura (com cabeçalhos de alturas diferentes, as trilhas começavam em alturas diferentes e a
  profundidade não batia entre elas).

## [0.32.0] — 2026-10-28
Bloco 7 do teste da 0.29: Bloco 3D.
### Adicionado
- **Interpolação RBF** (funções de base radial): multiquádrica, multiquádrica inversa e gaussiana, com o
  plano de tendência. Raio (parâmetro de forma) e suavidade automáticos pela validação cruzada, ou fixos em
  Parâmetros avançados. Deixar um poço de fora atualiza os coeficientes sem refazer o sistema, como na spline.
  Entra na comparação dos métodos (multiquádrica e inversa).
- **Qual método usar?** no passo de interpolação: escolha o ambiente do reservatório (leque, fluvial,
  costeiro, carbonato, rifte com falhas, dobra suave ou "não sei") e a lista mostra cada método como
  indicado, possível ou evitar, com o motivo de cada um — pelo ambiente, pelos dados (quantos poços,
  espaçamento, agrupamento, mergulho regional) e, depois de "Comparar métodos", pelo erro nos seus poços
  (pesa mais que as regras). "Usar o indicado" preenche o formulário. As regras ficam em
  `recursos/guia_interpolacao.json`, editável.
- **Aparência dos poços** no visor: marcador da cabeça (forma, cor, tamanho), cor da linha, espessura e cores
  da trilha, discos nos topos, legenda e "poços por cima do bloco". Vale na hora, fica guardada e a figura
  estilo artigo usa a mesma.
- **O que é "deixar um poço de fora" e "comparar métodos"**: explicação na tela, passo a passo e com exemplo.
### Mudado
- Painel do bloco em quatro passos, na ordem do trabalho: 1 Poços → 2 Interpolação → 3 Grade e unidades →
  4 Montar ("Trazer o campo e montar" saiu do meio da escolha dos poços).
- No bloco fechado, os poços e as trilhas (pay, indícios) aparecem por cima do bloco: antes ficavam
  escondidos dentro dele, e trocar "Nos poços" parecia não fazer nada.
- A escolha de "Nos poços" (só a linha, pay, indícios) continua ao montar de novo.
- Legenda das trilhas no canto de baixo (cobria o nome de um poço).
### Corrigido
- A legenda das trilhas não sumia quando devia (o atributo `hidden` era ignorado pelo CSS).

## [0.31.0] — 2026-10-27
Blocos 3 e 4 do teste da 0.29: navegação nos documentos e texto do OCR.
### Adicionado
- **Texto arrumado das páginas** (`motor/layout.py`): o texto é remontado pelas posições das palavras
  na página, em vez de sair na ordem dos blocos do OCR (três palavras, quebra, uma letra, quebra…).
  - Pedaços da mesma linha voltam para a mesma linha ("Setor⏎de⏎Avaliação" → "Setor de Avaliação").
  - Formulários ficam em linhas e colunas ("POÇO: 7-GMR-13-RN    CAMPO: GUAMARÉ").
  - Texto corrido vira parágrafo; "cimen-⏎tação" vira "cimentação".
  - Palavra partida em duas peças é juntada quando a palavra inteira existe e uma das peças não
    ("Avalia ção" → "Avaliação"; "a ponta" continua separado).
  - Riscos, manchas e letras soltas na borda saem do texto (o original continua guardado).
  - Vale na página, na busca e nos trechos dos resultados. O índice é refeito sozinho na primeira
    abertura (estrutura nova).
- **"Como o OCR leu"**: alterna com o texto arrumado, para comparar.
- **Editar o texto da página** à mão (parágrafos, quebras, palavras): o texto revisado passa a valer na
  página e na busca, com selo "revisado", autor e data. O que o OCR leu continua guardado e também é
  achado pela busca. "Voltar ao texto automático" apaga a revisão (dois cliques). Não dá para trocar de
  página com uma edição por salvar. Tabela nova `paginas_revisadas` no banco.
- **Possíveis erros** de cada página: palavras fora de um dicionário de português (~385 mil palavras,
  com flexões), do vocabulário técnico e das palavras que o próprio acervo repete, com sugestão
  (letra trocada, faltando, sobrando e as confusões típicas do OCR: rn↔m, cl↔d, 1↔l…). Um clique abre o
  editor de correção já preenchido; a correção vale em todos os documentos, como antes.
- **Aviso de página pouco legível** quando menos de 40% das palavras são palavras conhecidas
  (manuscrito, gráfico, carimbo): o texto serve de pista, vale a imagem.
- **Transcrever um trecho de texto** (tipo novo "Trecho do texto (citação)"): a caixa desenhada na
  imagem traz o texto remontado e corrigido daquele pedaço; guarda as quebras de linha, até 4000
  caracteres.
- **Lista de documentos agrupada** por bacia › poço (com o campo do cadastro da ANP) ou bacia › poço
  › pasta, com filtro por texto, bacia, campo e situação (com texto, pendentes, com páginas revisadas).
- **Buscar em**: todos os documentos, só os do filtro da lista (ex.: um campo ou uma bacia) ou só o
  documento aberto (resultados em ordem de página).
- **Andar pelos achados**: "‹ anterior · achado 2 de 14 · próximo ›" no painel da página, de documento
  em documento (também F3 e Shift+F3).
- **Ir à página**: campo para pular direto para uma página do documento.

## [0.30.0] — 2026-10-27
Bloco 2 do teste da 0.29 (organização geral, navegação e configurações), pela maquete aprovada.
### Mudado
- **Abas pelo fluxo de trabalho**: Projeto · Dados · Mapa · Documentos · Perfis · Interpretação ·
  Viabilidade · Comunidade.
  - **Projeto** (era Início): abrir o projeto, números, últimas mensagens, etapas do trabalho; o guia do
    REATE fica recolhido.
  - **Dados** junta tudo o que se baixa, em sub-abas: Catálogo do REATE (com "Catalogar a bacia
    conectada"), Cadastro da ANP, Levantamento do acervo, Produção da ANP e Camadas geográficas. Saíram
    do Mapa e do Bloco 3D.
  - **Mapa** fica só para ver: filtros, camadas no mapa e a ficha do poço.
  - **Interpretação** reúne Seção e Bloco 3D (botões no alto da barra lateral).
  - **Viabilidade** ganha aba e mapa próprios (campo × infraestrutura, viabilidade econômica, blocos e
    campos × infraestrutura).
- O passo "Pasta do projeto" do Catálogo saiu (é o "Abrir o projeto" da aba Projeto).
### Adicionado
- **Abas em janelas próprias** ("Abrir em janela"): a aba vira uma janela do Windows, para outro monitor,
  maximizar ou encaixar (Win+setas). Todas as janelas usam o mesmo motor: downloads, OCR e mensagens
  aparecem em todas, e um pedido de uma aba que está noutra janela vai para lá (ex.: "Ver" um documento
  na ficha do Mapa abre na janela de Documentos). Fechar a janela (ou "Voltar para a principal") devolve
  a aba. Fechar a principal fecha o SIAPP.
- **Dividir** a janela principal em duas áreas lado a lado, com divisória arrastável (dois cliques:
  metade), escolha da aba da direita e troca de lados.
- **Arranjo lembrado** (pode desligar): posição, tamanho e monitor de cada janela, divisão, sub-abas e
  quais abas estavam destacadas voltam ao abrir. Janela cujo monitor não existe mais abre na tela
  principal.
- **Configurações** (engrenagem nova):
  - sete paletas, cada uma em claro e escuro — **Marinho e lima** é a padrão; as outras são Petróleo,
    Oceano, Arenito, Grafite, Floresta e Alto contraste;
  - tamanho do texto (pequeno, médio, grande);
  - abrir o projeto sozinho ao iniciar;
  - lembrar o arranjo das janelas.

  Ficam em `ambiente_teste/preferencias.json`. Mudar as cores muda todas as janelas juntas.
- **Diagnóstico**: versões (SIAPP, Python, pywebview, PyMuPDF…), tamanho do banco, OCR instalado, erros
  desta sessão, últimos erros do `siapp.log` com a causa, ações mais demoradas, e **Copiar para enviar**.
- **Exportações** no alto: as pastas `exportacoes`, `execucoes`, `sig` e `contribuicoes`, com quantos
  arquivos e o último, e "Abrir".
- **Barra lateral recolhível** em todas as abas (o estado fica guardado).
- **Histórico de mensagens**: clicar na mensagem do rodapé (ou em "Histórico") mostra todas as da
  sessão, inteiras, com a hora.
- **Abrindo o projeto**: tela com cada passo (pasta, banco, arquivos, catálogo, índice de texto) e o
  progresso.
### Corrigido
- O levantamento do acervo passa a colorir o Mapa pelo acervo mesmo quando termina com o Mapa fechado.
- A caixa "Filtrar" dos blocos × infraestrutura aparecia antes de medir.

## [0.29.1] — 2026-10-26
Bloco 1 das mudanças do teste da 0.29 (erros que afetam dados).
### Corrigido
- **Poço aparecendo em duas bacias na ficha** (ex.: 7-GMR-13-RN em "Alagoas · Categoria-7_parte28"
  e em "Potiguar"). Causa: a lista de uma categoria era gravada na bacia conectada no momento
  em que a listagem *terminava*. Listar a Categoria-7 da Potiguar (36 partes, alguns segundos)
  e conectar em Alagoas nesse meio-tempo gravava as 7.198 pastas da Potiguar como Alagoas — e a
  janela mostrava essa lista sob Alagoas, com "Pasta não encontrada" ao clicar. Agora cada
  ação do catálogo (listar, catalogar, abrir um poço, baixar) usa um retrato da conexão do
  começo, grava na bacia que foi listada, e recusa um pedido feito para a bacia anterior; a
  janela descarta a lista que chega depois da troca.
- **Reparo automático** dos projetos afetados, uma vez ao abrir: sai o registro repetido (mesma
  pasta, mesmo caminho, em duas bacias) quando o cadastro da ANP põe o poço na outra bacia — ou,
  sem o poço no cadastro, quando a leva listada é quase toda de poços de outra bacia. Pasta que
  só existe numa bacia nunca é apagada. Fica registrado no histórico (`reparou_catalogo`).
- Listar uma categoria de novo agora **substitui** o que estava guardado dela (pastas que sumiram
  do portal saem do catálogo).
- **Correções de OCR coloridas à vista.** As cores já eram aplicadas, mas depois de corrigir o
  texto voltava ao topo e a palavra (já azul) ficava fora da vista. Agora a página volta ao mesmo
  ponto, a palavra corrigida pisca, e **a imagem da página contorna as palavras corrigidas** nas
  mesmas cores (verde = dicionário, azul = você, roxo = comunidade).
- Corrigir para a mesma palavra lida não some mais num aviso cortado no rodapé: o editor explica;
  numa palavra corrigida pelo dicionário ou pela comunidade, isso vale como "o OCR estava certo".
### Adicionado
- A ficha avisa quando uma pasta do REATE está num compartilhamento de bacia diferente da do
  cadastro da ANP.

## [0.29.0] — 2026-10-18
### Adicionado
- **Grau API e densidade do gás a partir das pastas de poço** (`motor/fluidos.py`): para o
  campo da viabilidade, o SIAPP procura no texto (embutido ou OCR) dos documentos dos poços
  do campo valores como "28,5 °API", "Grau API: 30" e "densidade do gás 0,70", e lista as
  páginas que citam API, densidade do gás ou análise de óleo/gás sem número legível (formulários
  manuscritos). Cada leitura mostra poço, arquivo, página e trecho, e pode ser aberta,
  **confirmada** (vira dado transcrito com a página como fonte) ou **descartada**.
- Ordem de uso na viabilidade: o que o usuário digita → dados transcritos (mediana) → leitura
  automática (mediana, com aviso de que o OCR erra números) → nada (API) ou 0,65 (densidade).
  A memória de cálculo diz de qual poço, documento e página veio cada valor.
- Tipo de dado transcrito **Propriedade de fluido** (`propriedade_fluido`), com nomes
  sugeridos (Grau API do óleo, Densidade relativa do gás, RGO, Bo, viscosidade, BSW); "abrir e
  transcrever" leva à página com o tipo, o nome, o poço e a unidade já preenchidos. O esquema v2
  do SIAPP-dados aceita o tipo novo.
- "Processar os documentos pendentes" põe na fila de texto/OCR os documentos baixados dos
  poços do campo que ainda não têm texto.

## [0.28.0] — 2026-10-18
### Adicionado
- **Bo, Rs e Bg estimados por correlação** quando não informados (pode desligar): Rs e Bo por
  Standing (1947), a partir do grau API, da densidade do gás e de P e T do reservatório; Bg pelo Z
  de Papay (1968) com as pseudocríticas de Sutton (1985). Cada correlação é um passo da memória de
  cálculo (com as conversões de unidade à vista) e pode ser trocada como qualquer equação. Aviso
  quando o caso sai da faixa original da correlação. Campo de gás precisa só de Bg, que sai da
  profundidade dos poços e da densidade do gás (padrão 0,65, constante editável).
- **Blocos e campos × infraestrutura** (aba Mapa): para cada bloco exploratório (ou campo de
  produção), a distância geodésica até a feição mais próxima da camada escolhida (gasoduto de
  transporte por padrão) e o custo do duto pelos parâmetros da viabilidade. Mapa colorido por
  classe de distância (toca, até 10, 10–50, 50–100, mais de 100 km), tabela das 40 mais próximas
  com filtro, CSV com todas, as fórmulas e as entradas; cada medição gravada em
  `execucoes\viabilidade\`. Os 274 blocos contra o gasoduto: ~8 s.
### Alterado
- Na memória de cálculo, as condições do reservatório (P, T) vêm antes do espaço poroso, porque
  as correlações dependem delas.

## [0.27.0] — 2026-10-18
### Adicionado
- **Memória de cálculo** da viabilidade econômica: cada execução grava em
  `execucoes\viabilidade\` um JSON completo e uma página HTML (abre no navegador, imprime em PDF) com
  os dados de entrada e a fonte de cada um (arquivo da ANP, PD, camada, valor informado, constante
  padrão ou alterada), cada passo com a equação, a equação com os números e o resultado, a equação de
  estado com todos os valores intermediários (κ, α, a, b, A, B, raízes, Z, translação, volume
  molar) e o cálculo por infraestrutura. Na tela, "Memória de cálculo — passo a passo"; no CSV, a
  mesma memória em linhas.
- **Constantes editáveis**, cada uma com valor padrão, fonte e faixa aceita: fator de custo por
  fluido, gás por m³ de óleo equivalente, Bw, PCI do H₂, condição padrão, pressão na superfície e
  as propriedades críticas de CO₂, H₂ e CH₄.
- **Equações editáveis**: cada passo (custo por km, comprimento, custo do duto, espaço simples,
  gás livre, espaço poroso, pressão, temperatura, massa, massa útil, volume padrão, energia,
  indicador) é uma fórmula em texto. Dá para escolher uma alternativa pronta (custo afim ou por km
  informado; espaço só com óleo ou com a água; espaço poroso sem água) ou escrever a própria, com
  os símbolos listados e + − * / ^, min, max, abs, sqrt, exp, ln, log10. O leitor de fórmulas não
  executa código; variável desconhecida, divisão por zero ou erro de escrita dão mensagem clara.
  Equação ou constante alterada fica marcada na memória e nos avisos.
- Parâmetros novos: parcela fixa do custo (R$ mil/km) e densidade informada (no lugar de
  Peng-Robinson).

## [0.26.0] — 2026-10-18
### Adicionado
- **Viabilidade econômica** (`motor/economia.py`, aba Mapa, depois de medir as distâncias): para
  cada infraestrutura medida, o custo do duto até ela e o indicador **investimento ÷ capacidade de
  injeção** do campo, em três métodos:
  - **Simples (PIBIC)** — o espaço é o volume produzido, em m³ de óleo equivalente (óleo +
    condensado + gás ÷ 1.000). Vale para todo campo com produção baixada.
  - **Espaço poroso** — o volume liberado no reservatório, Np·Bo + (Gp − Np·Rs)·Bg + Wp − Wi − Gi·Bg.
    Pede Bo (campo com óleo) e Bg (campo com gás); Rs opcional. Água e injeção entram só com a
    série mensal completa.
  - **Pela molécula** — esse espaço cheio de CO₂, H₂ ou CH₄ nas condições do reservatório (Peng-Robinson
    com translação de volume; P e T informados ou por gradiente sobre a profundidade dos poços);
    em t de CO₂, t de H₂ útil (descontado o gás de colchão) e MWh, ou m³ de gás natural.
- Custo do duto: R$ por polegada·km de projetos reais dos Planos Indicativos de Gasodutos da EPE
  (PIG 2024 por padrão: R$ 488 mil/pol·km, jun/2024; PIG 2022 e 2019 como alternativas, ou valor
  próprio), × diâmetro × fator do fluido (CO₂ ×1,20; H₂ ×1,05) × fator de traçado.
- Produção acumulada: a série mensal se cobre todo o histórico sem buracos; senão a acumulada do
  PD (+ a produção mensal logo depois dela); senão o período baixado, avisando que subestima.
- Os parâmetros ficam guardados por campo; CSV em `exportacoes\producao\viabilidade_<campo>.csv`.

## [0.25.0] — 2026-10-18
### Adicionado
- **Camadas no mapa** (aba Mapa, "Mostrar no mapa"): cada camada baixada liga e desliga no
  mapa, com cor por tipo (gasoduto de transporte em vermelho, escoamento em laranja tracejado,
  hidrogênio verde em verde, campos em azul…) e os atributos ao clicar. Funciona mesmo sem o
  cadastro de poços.
- **Campo e infraestrutura** (`motor/viabilidade.py`, aba Mapa): para um campo, a distância do
  polígono da ANP até o gasoduto de transporte, o duto de escoamento, a UPGN, o city gate, o
  projeto de hidrogênio, a termelétrica (fonte de CO₂), o porto e a cidade mais próximos
  ("no campo" quando a feição atravessa o campo), com linhas tracejadas no mapa; e a
  **depleção** pelo sumário do PD (óleo e gás produzidos ÷ in place), atualizada com a
  produção mensal da ANP quando a série baixada começa logo depois da data do PD. CSV.
  Distância geodésica entre os pontos mais próximos (projeção azimutal equidistante centrada
  no campo para achá-los).

## [0.24.1] — 2026-10-17
### Adicionado
- Camada **Hidrogênio verde: unidades e projetos** (EPE, mapa de projetos de hidrogênio, edição
  mais recente publicada — out/2024): plantas piloto, P&D e projetos de H₂ verde e amônia
  (Pecém, Suape, Açu, Camaçari…) com capacidade (t/ano), finalidade, estágio e investimento.
  Marcada por padrão no quadro "Camadas geográficas".
### Corrigido
- Camadas da EPE de serviços que não paginam: consulta pelos ids, em lotes; feições sem
  coordenadas na fonte ficam de fora e são contadas.

## [0.24.0] — 2026-10-17
### Adicionado
- **Produção do campo pela ANP** (`motor/producao.py`, quadro "Produção do campo (ANP)" na aba
  Bloco 3D): produção e injeção mês a mês **por poço** (1941 até ~2 meses atrás), **por zona
  produtora** (2014 em diante), a ficha e o **polígono** do campo e o **sumário do Plano de
  Desenvolvimento** (volume in place, produção acumulada, poços, reservatórios). Os arquivos
  nacionais da ANP ficam numa cópia compactada e servem para os próximos campos; CSV.
  Tabelas `producao_poco`, `producao_zona`, `campos_anp` (migração 7). Só traz e guarda: as
  contas (depleção) ficam para a próxima versão.
- **Camadas geográficas** (`motor/camadas.py`, quadro "Camadas geográficas" na aba Mapa):
  gasodutos de transporte, de escoamento e de distribuição, UPGNs, city gates, compressão,
  GNL e termelétricas fósseis (EPE); campos de produção e blocos exploratórios (ANP); dutos,
  termelétricas, linhas de transmissão, subestações, portos, cidades, estados, ferrovias e
  rodovias (IBGE BC250, baixando só as camadas escolhidas de dentro do zip de 800 MB). GeoJSON
  e o shapefile original em `sig/`, para o QGIS. Leitor de shapefile próprio (sem GDAL).
- **Montar este campo**: um clique traz os poços do campo e monta o bloco com a escala de
  reservatório; escolher o campo já traz os poços.

## [0.23.0] — 2026-10-17
### Adicionado
- **Vários métodos de interpolação** (`motor/interpolacao.py`), um por campo — topos
  (estrutura), espessuras e propriedades: **linear** (o de antes), **inverso da distância**,
  **spline de placa fina** (suavidade 0–1 ou automática pela validação cruzada), **krigagem
  ordinária** (variograma esférico/exponencial/gaussiano ajustado nos poços, alcance, pepita,
  anisotropia) e **tendência + krigagem** (plano ou superfície de 2º grau + krigagem do
  resíduo). Na janela, cada método e cada parâmetro com uma explicação curta e "bom para".
- **Bloco fechado topo a topo**: cada limite interpolado direto dos poços, cortado para não
  passar acima do de cima — o erro não se acumula como no empilhamento por espessuras (que
  continua disponível). É o que faz spline e krigagem funcionarem no bloco fechado.
- **Mapa de incerteza da krigagem**: o σ de cada topo para colorir a superfície.
- **Comparar métodos**: a validação cruzada com seis combinações, tabela por unidade, o
  sugerido e **Usar o melhor e montar de novo**; CSV e figura estilo artigo (símbolos, escala
  log). Tirar um poço da spline/krigagem atualiza os coeficientes (Dubrule), sem refazer o sistema.
- **Escala: reservatório ou bacia** — ponto de partida para poços, margem, grade e métodos
  (reservatório: spline topo a topo; bacia: tendência + krigagem, 15 km, mapa de incerteza),
  escolhido pela comparação no Estreito e na Potiguar. Guia por tipo de reservatório em `docs/bloco.md`.
### Mudado
- Espessuras por métodos lisos multiplicadas pela presença interpolada linear (zeros onde a
  unidade falta); krigagem com menos de 8 poços vira linear, com aviso.
- O registro do bloco guarda a interpolação e a escala; blocos anteriores reabrem como
  linear por espessuras.
### Corrigido
- Bloco 3D: os campos dos outros modos de escolha (poço e raio, bacia) apareciam todos juntos.

## [0.22.0] — 2026-10-17
### Adicionado
- **Saídas do bloco** (quadro "Saídas do bloco", embaixo do visor):
  - **Mapas para SIG** (`motor/bloco_mapas.py`): terreno, topo e espessura (isópaca) de cada
    camada em **GeoTIFF** (um por mapa, float32, sem dado = −9999) e um **XYZ** com todos, em
    SIRGAS 2000 / UTM (fuso do centro do bloco, EPSG 31977–31985). GeoTIFF escrito pelo
    SIAPP (sem GDAL); conferido com o rasterio.
  - **Simulador** (`motor/bloco_eclipse.py`): deck no formato **ECLIPSE** (.DATA + .GRDECL +
    .inc) para tNavigator, OPM, Petrel. Grade corner-point em UTM, formações escolhidas (o
    embasamento fica de fora por padrão) divididas em camadas proporcionais à espessura;
    ACTNUM (fora do contorno ou mais fina que 0,1 m) com PINCH; **FIPNUM por formação**;
    **PORO e NTG da avaliação de formação**; poços com o caminho real, fechados.
    Permeabilidade, PVT, curvas relativas e contatos saem **provisórios**, marcados nos
    arquivos e no LEIA-ME. Teto de 275.625 células (licença acadêmica do tNavigator),
    ajustável; prévia do tamanho da grade antes de exportar. Conferido com o parser do OPM.
  - **Volumetria preliminar** (`motor/bloco_volumetria.py`): por formação, volume de rocha,
    N/G, φ, Sw (da avaliação ou digitados — cada valor diz de onde veio), volume poroso,
    hidrocarboneto, óleo in place (com Bo) e capacidade teórica de CO₂ (com E e ρ). CSV.
  - **Modelo 3D (.glb)** (`motor/bloco_glb.py`): o bloco fechado com as camadas ligadas, o
    exagero da tela e os poços, para o PowerPoint (Inserir → Modelos 3D) ou o Blender.
- `motor/utm.py`: UTM no SIRGAS 2000 (séries de Krüger), ida e volta; confere com o pyproj
  ao milímetro.

## [0.21.0] — 2026-10-17
### Adicionado
- **Validação cruzada do bloco** (`motor/bloco_validacao.py`), botão **Deixar um poço de
  fora**: cada poço sai do bloco, o bloco é refeito sem ele e prevê a cota de cada topo
  daquele poço, comparada com a do AGP. Nos dois modos (bloco fechado e superfícies), com as
  mesmas regras da montagem. Por unidade: viés, mediana do erro, erro que 68% não passam,
  máximo (e o poço); por faixa de distância ao poço mais próximo com a unidade; erro da
  espessura. Guardada no registro do bloco (reabre junto); CSV e **figura estilo artigo**
  (previsto × AGP, erro × distância, tabela). Tirar um ponto da triangulação só refaz a
  estrela dele (conferido igual a refazer tudo): 429 poços em ~12 s.
- **Prognóstico num ponto**: clicar no bloco (ou escrever lat, lon) mostra a coluna prevista
  — topo (cota e profundidade abaixo do terreno), espessura e base de cada camada,
  interpolado ou extrapolado, distância ao poço mais próximo com a unidade e, com a validação
  feita, a **incerteza** de cada topo (o erro que 68% das previsões não passaram, da unidade
  na mesma faixa de distância). Pino no visor; CSV.
- Na dica de cada topo dos poços: a cota prevista sem aquele poço e o erro.
### Corrigido
- **Topos abaixo do fundo do poço** (estimativas da operadora, não perfuradas — ex.:
  Embasamento a 6.134 m no 1-JD-2-RN, de 1.865 m) ficam fora do bloco, com aviso; base abaixo
  do fundo conta como não atingida. Na Potiguar (Cat. 1), 64 poços; a base automática do
  bloco regional subiu de −6.310 para −4.690 m.
- Base automática do bloco fechado pelo dado (fundos e limites observados), não pela
  interpolação.
- Pontos repetidos (poços do mesmo pad) entram uma vez, com a média.

## [0.20.0] — 2026-10-17
### Adicionado
- **Bloco fechado** (`motor/bloco_solido.py`): da mesma montagem do bloco, o volume inteiro
  — contorno convexo dos poços (+ margem), do **terreno** a uma **base plana** — fatiado nas
  unidades, com **paredes retas**. Os dois modos (*Superfícies* e *Bloco fechado*) trocam
  num clique, sem montar de novo.
  - Camadas **empilhadas por espessura** (isópacas): unidade ausente num poço que passou pela
    posição dela = espessura 0; poço que parou antes = desconhecida. Um limite de referência
    é interpolado direto e os outros somam/subtraem espessuras ≥ 0 — **as camadas nunca se
    cruzam** e passam pelos topos do AGP nos poços.
  - Terreno pela cota altimétrica do cadastro (0,0 = não informada → mesa rotativa menos a
    diferença mediana dos outros poços); camada cinza entre o terreno e o primeiro topo do AGP
    e abaixo da última unidade com base atingida. Base automática (abaixo do poço mais fundo)
    ou a cota pedida.
  - **Fora do contorno dos poços com a espessura, mais claro** (extrapolado: valor da borda
    mais próxima, contínuo). Por camada: área, espessura máxima, volume (km³) e % extrapolada.
  - **Corte**: tira um quadrante (sudoeste, sudeste, nordeste ou noroeste), com controles
    O–L e S–N; o corte é fechado por tampas com as camadas.
  - **Seção A–A′** como parede ao longo dos poços da aba Seção, prolongada até a borda; o
    bloco fica translúcido.
  - **Camadas afastadas** na vertical.
  - **Figura estilo artigo** do bloco fechado (com corte, camadas afastadas ou parede A–A′).
- Campo "Base do bloco fechado" nas opções do bloco.

## [0.19.0] — 2026-10-17
### Adicionado
- **Dados direcionais** (`motor/direcionais.py`): leitor dos 5 leiautes da pasta "Dados
  Direcionais" (antigo da Petrobras, novo com cabeçalho, tabulado, por coordenadas, relatório
  "Deviation data"); trajetória pela **curvatura mínima** a partir de prof. medida, inclinação
  e azimute (confere com a prof. vertical do arquivo); arquivo de outro poço na pasta é
  reconhecido pelo cabeçalho e não é usado. Tabela `direcionais` (migração 6), cópias em
  `ambiente_teste/direcionais/`. Lidos no levantamento (opção marcada) e pelo botão **Ler as
  trajetórias** da aba Bloco 3D.
- **Bloco 3D, etapa 2** (requisito 7.4 da Especificação):
  - poço desviado com trajetória: desenhado pelo caminho real, e **cada topo na posição real**
    (x, y na prof. medida do topo) — as superfícies usam essas posições;
  - **trilhas nos poços**: classes da avaliação de formação mais recente de cada poço
    (não reservatório · reservatório sem pay · pay · **pay com indício de gás** do AGP), em
    blocos de 2 m com prioridade de classe (um pay fino nunca some); ou os **indícios de
    óleo e gás** do AGP;
  - **propriedade no topo** de uma unidade: HPV, net pay, N/G, φ média ou Sw média da
    avaliação, interpolada entre os poços avaliados (3 ou mais), com escala de cor; as outras
    superfícies ficam translúcidas;
  - **figura estática no estilo artigo** da vista atual: projeção ortográfica, serifa,
    moldura, legenda, escala de cor, norte, notas de fonte e método; SVG, PDF e PNG 300 ppp.

## [0.18.0] — 2026-10-17
### Adicionado
- **Aba Bloco 3D**: poços no espaço e superfícies de topo das unidades pelos topos do AGP.
  - Poços de um campo (margem 0), em volta de um poço, todos da bacia (bloco regional) ou os
    da aba Seção; poço muito longe dos demais fica de fora, com aviso.
  - Superfícies por **interpolação linear** nos triângulos de Delaunay, só **dentro do
    contorno convexo** dos poços que têm a unidade; margem opcional preenchida pelo poço mais
    próximo; fora, nulo. **Área do contorno** pelo shoelace. Corte opcional por distância
    ao poço mais próximo. Sem superfície com menos de 3 poços ou poços quase alinhados.
  - Avisos de superfícies que se cruzam e de poços desviados (desenhados na vertical).
  - Visor 3D (three.js 0.160, em `ui/vendor/three/`): exagero vertical, opacidade, unidades
    liga/desliga, nomes, caixa com eixos (km e cota), norte, vistas prontas, dados do poço
    ao passar o mouse.
  - Registro em `execucoes/bloco_<data-hora>.json`, blocos anteriores, **PNG** com legenda e
    carimbo, **CSV** dos topos e da grade das superfícies. `docs/bloco.md`.
### Alterado
- A coluna de cada poço (unidades em cota, mesa, fundo) saiu de `secao.montar` para
  `secao.dados_poco` / `secao.coluna_poco`, usadas pela seção e pelo bloco.

## [0.17.0] — 2026-10-16
### Adicionado
- **Esquemas de ferramentas**: o SIAPP diz o que é cada arquivo de perfil do poço —
  perfilagem convencional, teste de formação a cabo, imagem, RMN, cimentação, correlação…
  — com nº da corrida, passada (principal/repetida) e fase.
  - Pelo **nome** (sem baixar nada): o esquema se liga aos perfis da mesma corrida
    (`raw1_toolstring.pdf` ↔ `raw1-10028.dlis`, `RFT_tool.pdf` ↔ `RFT1..8.DLIS`); 84% dos
    perfis da Potiguar ficam ligados só assim.
  - Pela **leitura do PDF**: texto embutido ou OCR (modelo inglês, baixado uma vez, ~4 MB;
    imagem de baixa resolução ampliada; página girada tratada). Ferramentas reconhecidas
    pelo dicionário `recursos/ferramentas.json` tolerando os erros típicos do OCR,
    fabricante, carimbo (data, poço, cadastro, operadora), diâmetro máximo.
- Ficha do poço: seção **Esquemas de ferramentas** (tipo, ferramentas, o que medem,
  perfis da corrida, abrir o PDF) e botão **Ler os esquemas**; rótulo da corrida em cada
  arquivo de perfil do acervo.
- Aba Perfis: rótulo da corrida na lista e no cabeçalho do perfil aberto, com as ferramentas.
- Levantamento: etapa 4 opcional, **ler os esquemas de ferramentas**; resumo por tipo.
- Tabela `esquemas` no banco (migração 5); cópias em `ambiente_teste/esquemas/`.
  `docs/ferramentas.md`. `docs/roteiro.md` com o que fica para o final.

## [0.16.0] — 2026-10-16
### Adicionado
- Seção estratigráfica no **estilo clássico (indústria)**, agora o padrão: coluna
  litológica com **padrões de rocha** a partir da calha do AGP, trilha GR e escala de
  profundidade medida em cada poço, corpos das formações em pastel com o nome, linhas de
  topo, **discordâncias** onduladas, indícios de óleo/gás, símbolo do poço pela
  classificação, pontas A–A′, escala gráfica, **mapa de localização** e **carimbo**.
- Opção **Estilo** na aba Seção (clássico / moderno); o estilo fica no registro e volta ao
  reabrir uma seção.
### Corrigido
- Duas seções montadas no mesmo segundo gravavam o mesmo registro.

## [0.15.0] — 2026-10-16
### Adicionado
- **Aba Seção — seção estratigráfica** a partir dos topos do AGP: poços lado a lado (até 20),
  correlacionados pela unidade registrada pela operadora; faixa de cada unidade entre
  vizinhos e linha do topo.
- Escolha dos poços um a um, pela ficha (**Adicionar à seção**) ou **ao longo de uma linha**
  A–B com distância máxima.
- Ordem ao longo da linha, pela direção de maior espalhamento (componente principal) ou
  na ordem da lista; espaçamento proporcional à distância ou igual.
- Eixo em **cota** (do AGP) ou **nivelado** no topo de uma unidade (datum); janela vertical.
- Formações, membros e camadas ou grupos; litologia de calha; **curva GR** dos perfis já
  lidos, convertida para cota (mesa − prof; poço desviado pelos pontos do AGP).
- Aviso de **saltos** do mesmo topo entre vizinhos acima de um limiar.
- Desenho no estilo de artigo (serifa, moldura, marcas para dentro, legenda com moldura,
  exagero vertical); cor fixa por unidade (`slot` em `recursos/estratigrafia.json`, paleta
  conferida para daltonismo).
- Registro em `execucoes/secao_<data-hora>.json` + `.svg`; reabrir seções anteriores;
  exportar **SVG, PNG 300 ppp, PDF e CSV** dos topos usados. `docs/secao.md`.

## [0.14.1] — 2026-10-16
### Corrigido
- **AGP no leiaute novo do BDEP** (`<poço>_dados.txt`, poços mais novos) era recusado como
  "Não parece um AGP" — 72 de 438 na Categoria 1 da Potiguar. Agora lê cabeçalho (com o nome
  antigo da Petrobras), unidades lito e cronoestratigráficas, sequências, discordâncias e
  marcos, lama e BHT por corrida, temperatura extrapolada, perfis corridos, indícios,
  litologia interpretada e revestimentos. Também o `_cabecalho.txt` (só perfilagem).
- Letra de nível **C (Camadas)**: "C PONTUB" (142 poços) virava uma unidade sem nível.
- Siglas com espaços repetidos ("ACU  4", "BFL  PEN") são normalizadas.
- Perfis corridos com colunas depois da base (amostras, níveis) eram ignorados.
- Contagem de AGPs no portal considerava só `*_agp*.txt`.
### Adicionado
- Levantar de novo relê os AGPs lidos por um leitor mais antigo **da cópia local**, sem baixar
  (coluna `leitor`, migração 4 do banco).
- Dicionário estratigráfico: 16 unidades da Potiguar (Apodi, Areia Branca, Agulha, Macau,
  Tibau, Guamaré, Ponta do Mel, Quebradas, Porto do Mangue, Upanema, Galinhos, Ponta do
  Tubarão, Açu 1 a 4).
- Ficha do poço: cota altimétrica e nome antigo (Petrobras) quando o AGP traz.

## [0.14.0] — 2026-10-16
### Adicionado
- **Leitura do AGP (Dados Gerais de Poço, ANP)** como 3ª etapa do Levantamento do acervo
  (opção *Ler os AGPs*): cabeçalho, revestimentos, topos das unidades estratigráficas,
  indícios de hidrocarboneto, dados de lama por corrida (Rm, Rmf, Rmc, BHT), temperatura
  extrapolada, zonas-reservatório, testes de formação (com salinidade) e litologia de calha.
  Cópia local em `agp/<bacia>/`; tabelas `agp` e `agp_unidades` (migração 3 do banco).
- AGP guardado na pasta de **outro poço** é associado ao poço do próprio AGP e sinalizado.
- Ficha do poço: seção *AGP — dados gerais do poço* e botão **Abrir o AGP**.
- Avaliação de formação: unidades e zonas do AGP como intervalos candidatos; Rm/Rmf/BHT do
  AGP como referência para o Rw.
- Gráfico de perfis: topos do AGP (linhas tracejadas) e trilha **Litol. (AGP)**.
- Exportação `<bacia>_topos.csv`; `recursos/estratigrafia.json` (siglas → nomes);
  `docs/agp.md`.

## [0.13.0] — 2026-10-16
### Adicionado
- **Avaliação de formação no intervalo-alvo** (aba Perfis): Vsh pelo GR (linear ou Larionov
  para rochas terciárias ou mais antigas), porosidade (densidade, densidade-nêutron com
  correção de gás, sônico de Wyllie; correção de argila opcional), Sw (Archie ou Simandoux),
  cortes de Vsh, φ e Sw, **reservatório, net pay, N/G e HPV** por intervalo.
- Controle de qualidade: arrombamento (cáliper − broca) e densidade suspeita (|DRHO|); o
  resumo mostra quanto do net pay cai em trechos suspeitos.
- Parâmetros automáticos quando deixados em branco (GR limpo e argila pelos percentis 5/95,
  Rsh, método de φ, passo), sempre registrados como automáticos.
- Cada cálculo grava `execucoes/avaliacao_<poço>_<data-hora>.json` (arquivo de origem com
  SHA-256, curvas, métodos, parâmetros, resumo, fórmulas) e as curvas calculadas; histórico no
  painel; exportação CSV e LAS 2.0.
- Trilhas calculadas no gráfico (Vsh, φ, Sw e faixas de reservatório, net pay e QC).
- `docs/avaliacao.md`: fórmulas, estimativas automáticas e limites.

## [0.12.0] — 2026-10-16
### Adicionado
- **Levantamento do acervo** (aba Mapa): para uma bacia — inteira ou algumas categorias —
  classifica cada poço em *perfil digital*, *só imagem*, *sem perfil* ou *falta conferir*,
  **pelo conteúdo** dos arquivos e sem baixá-los: lista cada pasta "parte" numa requisição
  (WebDAV `Depth: infinity`) e lê só o primeiro 1 KB de cada arquivo ambíguo (HTTP `Range`).
  Roda em segundo plano, com progresso; cancelar guarda o que já foi lido e a próxima vez
  continua de onde parou. Ver `docs/levantamento.md`.
- Opção **Listar as curvas**: lê até 256 KB de cada DLIS/LIS e lista os canais com o `dlisio`
  (famílias GR, RHOB, NPHI, DT…), sem baixar o arquivo.
- Mapa: cor dos poços pelo levantamento, filtros **No acervo** e **Com a curva**; ficha do
  poço com os arquivos de perfil do portal e o formato real de cada um.
- **Exportar CSV** do levantamento (um por poço, um por arquivo), para tabelas do artigo.
- `ClienteREATE.listar_arvore` (listagem recursiva) e `ClienteREATE.ler_inicio` (começo do
  arquivo com `Range`; se o servidor ignorar, para nos N bytes e fecha a conexão).
### Corrigido
- **`.tif` do REATE é LIS, não imagem**: o reconhecimento de formato da 0.11.1 tratava o
  envelope de fita (*Tape Image Format*) como TIFF. Agora reconhece o envelope (e o LIS ou
  DLIS dentro dele) e o LIS sem envelope. Esses arquivos saem da aba Documentos e vão para
  Perfis — conferido com o leitor de LIS num arquivo de exemplo no mesmo formato (38 curvas).
### Documentação
- `docs/acervo-reate.md`: corrigida a conclusão de que a geração antiga seria "só imagem".

## [0.11.1] — 2026-10-16
### Corrigido
- **"Não está abrindo o TIF"**: o `5PX__0011__RN_5PX__0011__RN.tif` do 5-PX-11-RN não é
  imagem — é um **DLIS** com extensão `.tif` (recuperação digital da Petrobras de 2020).
  O SIAPP agora reconhece o formato **pelo conteúdo** (`motor/formatos.py`: TIFF, PDF, PNG,
  JPEG, DLIS e LAS pelos primeiros bytes; LIS pela extensão), e um arquivo assim vai para a
  aba **Perfis**, com o selo "conteúdo DLIS". Arquivos já registrados no banco têm o tipo
  corrigido ao abrir o projeto.
- Um arquivo que o leitor de imagens não reconhece dá uma mensagem clara (e a sugestão de
  "No computador") em vez de "erro inesperado".
- Quadros só com curva de enchimento (`DUMM`, 0–3 m) não contam mais para o intervalo de
  profundidade do arquivo.
### Documentação
- `docs/acervo-reate.md`: o `.tif` da geração antiga pode ser DLIS; a contagem de poços
  "só com imagem" precisa ser refeita pelo conteúdo.

## [0.11.0] — 2026-10-16
### Adicionado
- **Abrir qualquer arquivo baixado.** PDF, TIF e imagens (PNG, JPG) abrem na aba
  Documentos **sem processar antes**: dá para ler, folhear, ampliar e transcrever olhando
  a imagem. "Processar este documento" extrai o texto quando a pessoa quiser, e a página
  aberta mostra o texto assim que o processamento termina.
- **Visor ampliado** (botão Ampliar ou duplo clique na página): tela cheia, Ctrl + roda
  para zoom no ponto do cursor, arrastar para mover, ajuste à largura e 1:1, páginas
  anteriores e seguintes. A página chega em faixas, só as que aparecem na tela: um perfil
  escaneado em TIF de dezenas de metros de papel abre sem travar.
- Botões **Ver / Ver perfil / Abrir** nos arquivos baixados — na árvore do poço (Catálogo)
  e na ficha do poço (Mapa). Documentos e imagens abrem no SIAPP, DLIS/LIS/LAS na aba
  Perfis, e o resto (planilhas, texto, ZIP…) no programa do computador.
### Corrigido
- Destaque da busca em **TIF já processado** falhava ("is no PDF"): o PyMuPDF só desenha
  em PDF. O destaque agora é pintado na imagem.
- A imagem da página no painel tem limite de pixels: um TIF muito comprido não pesa mais
  na janela.

## [0.10.0] — 2026-10-16
### Adicionado
- **Transcrição assistida** na página do documento: desenhe uma caixa em volta do valor
  na imagem e o SIAPP sugere o que o OCR leu ali (ignorando o nome do poço, priorizando
  números com decimal). Você confere na imagem, completa e salva.
- Cada dado transcrito guarda **a fonte inteira**: documento (SHA-256 e caminho no
  REATE), página e a caixa desenhada. A caixa fica marcada na imagem para quem conferir
  depois — inclusive outras pessoas, quando o dado vem pela base comunitária.
- Tipos de dado: topo de formação, intervalo-alvo, profundidade final, revestimento
  (sapata), teste de formação, canhoneio, mesa rotativa, contato de fluido, observação.
  Validação de profundidade (faixa, base abaixo do topo, campos obrigatórios por tipo).
- Os dados transcritos aparecem na ficha do poço (Mapa), no gráfico de perfis e entram
  no pacote de contribuição.
- Documentação: `docs/comunidade.md`, `docs/perfis.md`, arquitetura e guia de teste
  atualizados para as versões 0.7 a 0.10.
### Corrigido
- Datas do pacote de contribuição com fuso horário (exigência do formato RFC 3339 do
  esquema do SIAPP-dados).

## [0.9.0] — 2026-10-16
### Adicionado
- Aba **Perfis**: lê **DLIS, LIS e LAS** (dlisio e lasio). Cada quadro com seu passo, a
  profundidade convertida para metros (inclusive o índice em décimos de polegada dos
  DLIS da Schlumberger), nulos `-999.25` tratados como falha.
- **Famílias de curvas** (`recursos/mnemonicos.json`, editável): GR, SP, cáliper,
  resistividades profunda/média/rasa, densidade, neutrão, fotoelétrico, sônicos.
  A "visão padrão" escolhe uma curva por família.
- **Gráfico em trilhas** com escalas convencionais (resistividade em log, neutrão
  invertido), rolagem, aproximação, leitura dos valores sob o mouse e marcação de
  intervalo arrastando o mouse.
- **Intervalo-alvo, topo de formação e contato de fluido** salvos como dados do poço,
  com o arquivo de origem; aparecem no gráfico, na ficha do poço e na exportação.
- **Exportação em LAS 2.0 e CSV**: curvas escolhidas numa grade comum, em metros, sem
  inventar dado em falhas do original. O cabeçalho leva poço, campo e cadastro ANP.
- O inventário vai para o banco (perfis e curvas): a ficha do poço mostra que curvas
  existem e em que intervalo. Se o nº de cadastro gravado no DLIS não bater com o poço
  da pasta, o SIAPP avisa.
### Conferido com dado real
- `1-AURI-12-RN_AIT_P.DLIS` (192 MB): 9 quadros, 354 curvas, 23,5 a 2.155,2 m, cadastro
  ANP 72100021414, ferramentas HAIT/HILTD/DSLT-H. `_P` é a passada principal.

## [0.8.0] — 2026-10-16
### Adicionado
- **Identificador único de poço**: `7GMR_0013__RN`, `7GMR13RN` e `7-GMR-13-RN` passam a ser
  o mesmo poço (nome ANP, Resolução 699/2017), inclusive poços no mar (`-RJS`) e com sufixo
  (`26D`, `59H`). Arquivos já baixados ganham o id canônico.
- **Cadastro da ANP**: a Tabela de Poços dos dados abertos (~30 mil poços) é baixada e
  importada para o banco — coordenadas, campo, operador, categoria, situação, datas,
  profundidades, mesa rotativa e o número de cadastro. Importação de arquivo se o
  download falhar. O nome do poço no operador vira apelido.
- **Catálogo do REATE no banco**: toda lista de poços vista no portal fica registrada
  (inclusive as listadas no 0.6); "Catalogar a bacia conectada" lista todas as categorias.
- Aba **Mapa** (Leaflet, mapa ou satélite): poços coloridos pelo que existe — só no
  cadastro, com pasta no REATE, com arquivos baixados, com dados transcritos. Filtros
  por bacia, nome/campo/operador, terra/mar e categoria.
- **Ficha do poço**: cadastro, pastas no REATE (com atalho para os arquivos no Catálogo),
  arquivos baixados, curvas disponíveis e dados transcritos, num lugar só.

## [0.7.0] — 2026-10-16
### Adicionado
- **Banco do projeto** (`projeto.sqlite`), com o mesmo modelo da base comunitária. Cada
  dado guarda sua origem: feito aqui (local), de um pacote importado ou da base.
- **Exportar contribuição**: pacote JSON (formato v2) com autoria, correções, palavras e
  dados transcritos. Nenhum arquivo do REATE vai junto: documentos são citados pelo
  SHA-256 e pelo caminho no portal.
- **Importar contribuição** com prévia: o que entra, o que já existe e as correções que
  discordam das suas (as suas continuam valendo). Cada pacote pode ser desfeito inteiro.
- **Base comunitária**: atualizar pelas Releases do SIAPP-dados ou a partir de um arquivo.
- Correções da comunidade aparecem em roxo; "o OCR estava certo" também as desfaz localmente.
- Aba **Início**: o que é cada pasta e sufixo do REATE, qual arquivo baixar para cada
  finalidade, limites do OCR e números do projeto.
- Aba **Comunidade**: autoria (nome, instituição, ORCID), exportar, importar, base.
- Registro de erros em `ambiente_teste/siapp.log` (com rotação), para relatar problemas.
- Arquivos baixados entram no banco com SHA-256 (inclusive os baixados no 0.6).
- Testes da interface num navegador sem tela, ligados à API Python de verdade.
### Mudado
- Código reorganizado: `ponte/` (uma parte da API da janela por área), `ui/js/`
  (um script por aba), `pyproject.toml` com versão e dependências num lugar só.
- Caminhos relativos sempre com "/": a pasta de projeto funciona em qualquer sistema.
  O índice de busca é refeito uma vez, automaticamente.
- O vocabulário do projeto sai de `texto/vocabulario_projeto.json` para o banco
  (migrado na primeira abertura; o JSON fica como cópia).

## [0.6.0] — 2026-10-15
### Adicionado
- Repositório organizado: licença AGPL-3.0, testes automáticos (Windows e Linux),
  modelos de issue e pull request, revisão obrigatória (CODEOWNERS), Dependabot,
  política de segurança e código de conduta.
- Dicionário de domínio (`recursos/vocabulario_base.json`): ~110 termos em 7 categorias
  (operações de poço, fluidos, rochas, medições, formações das bacias Potiguar e
  Sergipe-Alagoas, tipos de documento), exibidos como atalhos de busca com contagem de páginas.
- Busca tolerante a erros de OCR: cada termo também procura palavras com 1–2 letras
  diferentes; a interface mostra as variações usadas.
- Correção de texto pelo usuário: clicar numa palavra e corrigir vale para todos os
  documentos; palavras próprias entram no dicionário; tudo é reversível.
- Correção automática pelo dicionário, auditada em 55 páginas reais (33 correções, todas legítimas).
### Alterado
- Índice de busca guarda texto corrigido e original; é recriado automaticamente quando
  sua estrutura muda.
- Títulos de página com cara de ruído de OCR deixam de ser exibidos.
### Segurança
- Correções globais de números isolados são bloqueadas (trocariam valores certos em outras páginas).

## [0.5.0] — 2026-10-15
### Adicionado
- Aba **Documentos**: texto de PDFs e TIFs baixados — direto quando há texto embutido,
  OCR local quando a página é imagem (Tesseract embutido no PyMuPDF; modelo de português
  baixado na primeira vez).
- Limpeza da grade das tabelas antes do OCR.
- Índice de busca (SQLite FTS5) sem acento; página exibida com o termo destacado.
- Botão para abrir o arquivo no leitor do sistema.

## [0.4.0] — 2026-10-15
### Adicionado
- Download dos arquivos escolhidos em segundo plano, com barra de progresso e cancelamento.
- Retomada por `Range` HTTP após cancelamento, queda de conexão ou janela fechada.
- Registro de procedência de cada arquivo (`bruto/registro_downloads.json`).
### Alterado
- Nenhum arquivo vem pré-selecionado: cada tipo (passada principal, repetida, teste de
  formação) serve a uma finalidade diferente.

## [0.3.0] — 2026-10-15
### Adicionado
- Painel do poço: árvore de pastas e arquivos com tamanhos, antes de baixar.

## [0.2.0] — 2026-10-15
### Adicionado
- Pasta de projeto fixa (`ambiente_teste/`) com estrutura padronizada.
- Categorias divididas em subpastas "parte" passam a ser lidas como uma lista única.

## [0.1.0] — 2026-10-14
### Adicionado
- Primeira versão da nova arquitetura: janela HTML (pywebview) + motor Python.
- Catálogo em tempo real das 24 bacias terrestres do REATE.
- `iniciar.bat` que encontra um Python válido e cria ambiente isolado.

[Não lançado]: https://github.com/SIAPP-Pocos/siapp/compare/v0.10.0...HEAD
[0.10.0]: https://github.com/SIAPP-Pocos/siapp/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/SIAPP-Pocos/siapp/compare/v0.8.0...v0.9.0
[0.8.0]: https://github.com/SIAPP-Pocos/siapp/compare/v0.7.0...v0.8.0
[0.7.0]: https://github.com/SIAPP-Pocos/siapp/compare/v0.6.0...v0.7.0
[0.6.0]: https://github.com/SIAPP-Pocos/siapp/releases/tag/v0.6.0
