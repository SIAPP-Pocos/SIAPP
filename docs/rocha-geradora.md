# Rocha geradora (2.4)

Tela **Rocha geradora**, camada no Mapa, parte da ficha do poço e faixas em Perfis. Código: `motor/rocha_geradora.py`,
`ponte/rocha_geradora.py`, `ui/js/rocha_geradora.js`. Testes: `tests/test_rocha_geradora.py`.

## De onde vem

As planilhas `GEOQUIMICA/COT_PIROLISE/GQ1_Bacia_*.xlsx` do REATE, uma ou mais por bacia, com até 1,5 MB. Em cinco bacias a pasta se chama
`COT_PIROLISe`; o SIAPP procura sem olhar maiúsculas. Conferidas em 28/12/2026: 23 bacias (o Pantanal não tem), cerca de 130 mil amostras de
2.150 poços, com o mesmo cabeçalho em todas. Vão para `bruto/<bacia>/GEOQUIMICA/COT_PIROLISE/` e para a tabela `geoquimica_bacia` (migração
15). Baixar de novo troca a bacia inteira. Amostras de fluido (13) ficam de fora.

## A formação de cada amostra

- A profundidade é o meio do intervalo da amostra.
- Vale a unidade mais fina que contém a profundidade, pelos topos em uso no projeto (os mesmos da ficha, com as suas escolhas). Com
  intervalos iguais, vale o nível mais fino: membro antes de formação.
- "Candeias (sem membro)" são as amostras da Candeias que não caíram em nenhum membro dela.
- Unidade que aparece mais de uma vez no AGP (falha, intercalação) conta em todas.
- Unidade sem base, em que o poço parou, vai até o próximo topo do mesmo nível, a base da unidade em volta ou o fim do poço.
- A ficha da bacia vale aqui: nomes juntados, unidades tiradas e a ordem.
- Sem topos, a amostra fica sem formação. A tela conta quantas são. Ler mais AGPs refaz a ligação, sem baixar de novo.

## As contas

| Número | Conta |
|---|---|
| COT, IH e Tmax típicos | mediana das amostras |
| ricas em matéria orgânica | amostras com COT igual ou maior que o limite ÷ amostras com COT |
| já esquentaram | amostras com Tmax igual ou maior que o limite ÷ amostras com Tmax que vale |

- Tmax fora de 380 a 600 °C e IH acima de 1.200 não entram: são impossíveis (há Tmax de até 737 °C e IH de até 27.478 nas planilhas).
- Tmax só vale com S2 igual ou maior que o mínimo. Com S2 baixo, o pico é pequeno e o valor não é confiável.
- A tela não usa as palavras "corte" e "mediana": diz "limite" e "típico", e mostra a contagem ("300 de 971"). A explicação fica no cartão de cada número.
- Limites de partida: COT 1%, Tmax 435 °C e S2 1 mg/g. São de uso geral, não da bacia. A pessoa muda, e o que ela escolhe vale em todas as telas.
- Com menos de 10 medidas de Tmax, a tabela mostra "poucas" e a contagem em vez da porcentagem.
- No mapa, poço com menos medidas que o mínimo fica vazado. Nada é pintado entre os poços.

## Por que o SIAPP não conclui

No Recôncavo, com o corte de 435 °C, 74% das amostras da Pojuca estariam aquecidas. A ANP diz que ela está acima da janela de geração em quase
toda a bacia. Na mesma bacia, a mediana do COT do Gomo e do Tauá fica entre 0,7 e 0,9%, contra 4% de média no folhelho segundo a ANP: a
calha mistura rochas, e a formação inteira não é só o folhelho. Por isso a tela mostra a distribuição, a profundidade e o tipo de amostra, e a
conclusão é da pessoa, com nome e data.

Na conferência com dados reais, a tela chegou ao que se conhece: Irati rica (10% das amostras acima de 5,5% de COT) e fria (10% acima do
corte), Pendência com COT de até 4% e, na maior parte, aquecida, e Alagamar fria em terra.

## O que a ANP descreve

`recursos/geradoras.json` tem textos curtos, conferidos nos sumários geológicos da 14ª Rodada: Recôncavo, Potiguar, Paraná e Parnaíba.
Nas outras bacias a tela não mostra nada. Para acrescentar, ponha o texto, a unidade como em `estratigrafia.json` e o documento em `fontes`.

## Limites

- Parte dos poços não tem AGP no REATE, ou o AGP não traz topos. No Recôncavo, 131 dos 345 poços com geoquímica ficam sem formação.
- A planilha não traz reflectância da vitrinita, então a maturação aqui se apoia só no Tmax.
- Profundidades são as medidas no poço, a partir da mesa rotativa.
- A planilha da bacia não entra nos pacotes de contribuição: quem baixa o mesmo arquivo tem os mesmos números.
