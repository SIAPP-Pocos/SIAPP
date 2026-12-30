# Linha sísmica em SEG-Y (2.3)

Documentos › **Linhas sísmicas**, Mapa › **Linha sísmica** ou Acervo › Meus arquivos › **Abrir** num `.sgy`. Código: `motor/sismica.py`, `ponte/sismica.py`,
`ui/js/sismica.js`. Testes: `tests/test_sismica.py`, com arquivos inventados.

## O que lê

- SEG-Y das revisões 0, 1 e 2, nas duas ordens de bytes, com cabeçalhos de texto extras. Amostras em IBM ou IEEE de 4 bytes, IEEE de 8 e
  inteiros de 1, 2 e 4 bytes. Todos os traços com o mesmo número de amostras.
- Até 200.000 traços. Os cabeçalhos são lidos uma vez; da onda, só os traços e o tempo que estão na tela.
- O arquivo não é copiado para o projeto nem alterado.

## A figura

- Com mais traços que colunas, mostra um a cada tantos (a tela diz quantos). Com mais amostras que linhas, a média de cada grupo.
- Contraste: o percentil da amplitude que vira a cor mais forte (99,9, 99, 95 ou 90).
- Ganho: nenhum; igualar os traços (divide cada um pela sua média quadrática no trecho); igualar ao longo do tempo (divide cada amostra pela
  média quadrática de 500 ms em volta dela, contando o que está fora do trecho, para a figura não mudar com o zoom).

## As coordenadas

O SEG-Y não diz a projeção, o fuso nem o datum. O SIAPP procura no cabeçalho de texto e preenche; a pessoa confirma.

- Campos, em ordem: ponto médio (CDP X e Y, bytes 181 e 185), meio entre fonte e receptor, fonte, receptor. Cada um é testado contra os limites
  do Brasil em UTM, na Policônica do Brasil e em graus, como veio e dividido por 10 e por 100: há arquivos com o escalar errado. A tela diz de onde
  veio e por quanto dividiu.
- Datum: SIRGAS 2000 (ou WGS 84) e SAD 69. Córrego Alegre e Aratu não: a linha pode cair a algumas centenas de metros do lugar.
- A policônica inversa confere com o pyproj em 1.517 pontos do Brasil (diferença menor que 10⁻⁸ grau).
- O poço aparece no traço mais próximo da cabeça dele. Poço inclinado sai do lugar em profundidade.

Conferido em 28/12/2026 com três linhas públicas do REATE (duas do Tucano Sul, UTM em SIRGAS 2000; uma do Tucano Central, policônica em SAD 69
com as coordenadas 100 vezes maiores) e um VSP da Potiguar, que não traz coordenadas de verdade nos traços.

Abertos também, em 28/12/2026, os 110 SEG-Y de sísmica de poço dos levantamentos de Potiguar, Sergipe, Alagoas e Tucano Sul (109 em IBM, um em
IEEE), sem erro. São dados de poço: não têm coordenadas de linha, salvo os do 7-CLD-1-RN, que repetem a da fonte. Quando o cabeçalho
declara profundidades de receptor, os bytes de inline e crossline guardam outra coisa, e o aviso de volume 3D não aparece.

## Baixar do REATE

Documentos › **Linhas sísmicas**. Código: `motor/sismica_reate.py`, `ponte/sismica_reate.py`, `ui/js/sismica_reate.js`. Testes:
`tests/test_sismica_reate.py`.

- **Lista.** `SISMICA_2D` e `SISMICA_3D` ficam na raiz de cada bacia, uma pasta por levantamento, com o mesmo nome da camada da ANP na maioria dos
  casos. A árvore inteira de uma bacia vem em poucos segundos e fica em `sig/reate/<bacia>/levantamentos.json` até a pessoa clicar em **Atualizar**.
- **Posição das linhas.** A pasta `NAVEGACAO` traz arquivos UKOOA P1/90, texto de 80 colunas: nome da linha (colunas 2 a 13), latitude (26 a 35) e
  longitude (36 a 46). O SIAPP os lê só quando a pessoa pede o mapa, do menor ao maior, e para quando todas as linhas com sísmica têm lugar. O
  original não é guardado; fica o traço simplificado (0,0001 grau, uns 11 m). Arquivo em datum diferente de SIRGAS 2000 ou WGS 84 fica de fora, com aviso.
- **Qual arquivo é de qual linha.** Pelo nome: `LEV.0026-1808.MIG_FIN.14.sgy` é a linha 0026-1808. Zeros à esquerda e o R de reprocessada não contam.
  O que não casa fica só na lista de Documentos.
- **Processamento.** Lido do nome do arquivo e das pastas (`MIG_FIN`, `STK_FIN`, `PSTM`, `POSTSTM`, `PSDM`). Sem reconhecer, "processamento não informado".
- **Download.** Pela mesma fila dos poços, com retomada, em `bruto/<bacia>/SISMICA_2D/<levantamento>/`. As pastas `TEMPO` e `SISMICA`, iguais em todos,
  saem do caminho por causa do limite do Windows. Arquivo sem extensão ganha `.sgy`. Antes, confere o espaço no disco.
- **Migrada em profundidade.** Quando a pasta ou o nome diz `PSDM` ou `PROFUNDIDADE`, o eixo sai em metros. O campo do intervalo guarda milímetros: no
  0303-0440 (Parnaíba), vale 5.000 e o cabeçalho diz "SAMPLE INTERVAL 5M".

Conferido em 28/12/2026: listagem de 23 das 24 bacias (Barreirinhas não respondeu), 21 com linhas 2D; 48 arquivos de navegação de várias bacias, todos em
SIRGAS; e o caminho completo com o levantamento 0284_POT_T_525_564_565_792_2D (Potiguar), em que a linha 0284-0256 pela navegação e pelas coordenadas
do SEG-Y (SAD 69, convertidas pelo SIAPP) ficou a menos de 1 m nas pontas.

O portal responde erro 503 de vez em quando em algumas bacias. Ao procurar um levantamento, a tela diz em quais ele não respondeu.

## Poços na linha, em tempo (2.4)

Ao pôr a linha no mapa, a janela dela ganha três abas. Código: `motor/tempo.py`, `ponte/amarracao.py`, `ui/js/amarracao.js`. Testes:
`tests/test_tempo.py`. O sistema de coordenadas confirmado fica guardado por linha.

- **Poços na linha.** Os topos de cada poço no tempo deles, sobre a seção. Linha cheia: tempo medido no poço. Tracejada: emprestado.
- **Tempo de cada poço.** De onde vem o tempo, quantos níveis valem e o que ficou de fora. Dá para trocar o vizinho ou não mostrar o poço.
- **Ajustar com o sismograma.** O sismograma do poço ao lado da linha, um ajuste único em ms para a linha toda (até ±200 ms) e a semelhança.

De onde vem o tempo, em ordem: sísmica de poço, tabela "DADOS DE REFERENCIA SISMICA" do AGP, tabela do vizinho mais perto (até 20 km sozinho; mais
longe, só se a pessoa escolher). O empréstimo é pela profundidade vertical. Nada é esticado para fora da tabela.

Limpeza da tabela do AGP: fica a maior sequência em que o tempo cresce com a profundidade, para um valor alto errado não levar os bons seguintes. Vale
com 4 níveis bons, 200 m de extensão e 60% de aproveitamento; senão, a tela diz por que não serve.

Ida ou ida e volta: o AGP não diz. O SIAPP supõe só ida e dobra, salvo quando isso daria velocidade média abaixo de 2.300 m/s (1.600 m/s em tabela
com menos de 1.000 m), descontada a lâmina d'água a 1.500 m/s. Perto do limite, a tela pede para conferir. A pessoa pode trocar.

Erro do empréstimo: a maior diferença, na mesma profundidade, entre pares de poços do projeto com tabela, a até 5, 10 e 20 km. Sem pares, a tela diz
que não dá para estimar. Semelhança: correlação normalizada do sismograma com a média de cinco traços em volta do poço. Ela não decide sozinha: a tela
avisa quando há outro ajuste quase tão bom.

Conferido em 30/12/2026 com a linha 0026-1161 (R0018_RECONCAVO_2006) e 13 tabelas do Recôncavo: os topos do 1-FBL-1-BA caem junto do refletor forte
sem ajuste, com o mais parecido em +6 ms e semelhança baixa (0,25). Diferença entre poços: 77 ms até 5 km (2 pares), 116 ms até 10 km (6) e 222 ms
até 20 km (11). A tabela existe em poucos AGPs: 13 de 256 no Recôncavo, 24 de 104 no Paraná e 1 de 40 na Potiguar, nas amostras lidas.

Não corrige a diferença de datum entre a linha e o poço (o ajuste único serve para isso) nem o desvio lateral de poço inclinado.

## Limites

- SEG-Y dentro do envelope de fita (`.tif`) é reconhecido, mas não abre. Nenhum real foi achado.

- Tempo, não profundidade, salvo na migrada em profundidade. Para comparar com o poço, use a sísmica de poço ou o sismograma sintético, e confira o datum sísmico e a polaridade no
  cabeçalho: o SIAPP não os corrige.
- Volume 3D: só como sequência de traços, com aviso. Traços de tamanhos diferentes não abrem direito.
