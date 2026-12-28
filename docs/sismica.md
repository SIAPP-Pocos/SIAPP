# Linha sísmica em SEG-Y (2.3)

Mapa › **Linha sísmica** ou Acervo › Meus arquivos › **Abrir** num `.sgy`. Código: `motor/sismica.py`, `ponte/sismica.py`,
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

## Limites

- SEG-Y dentro do envelope de fita (`.tif`) é reconhecido, mas não abre. Nenhum real foi achado.

- Tempo, não profundidade. Para comparar com o poço, use a sísmica de poço ou o sismograma sintético, e confira o datum sísmico e a polaridade no
  cabeçalho: o SIAPP não os corrige.
- Volume 3D: só como sequência de traços, com aviso. Traços de tamanhos diferentes não abrem direito.
