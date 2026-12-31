# CO₂ e hidrogênio por formação (2.5)

Tela **Geologia e Reservatório › CO₂ e hidrogênio**. Código: `motor/armazenamento.py`, `ponte/armazenamento.py`, `ui/js/armazenamento.js`.
Testes: `tests/test_armazenamento.py`. A tela põe cada formação de uma bacia ao lado de limites publicados e conta o que está a favor, o que
pede atenção e o que está sem dado. **Não há nota nem veredito**: a conclusão é da pessoa. Serve a qualquer bacia que tenha topos no projeto.

O custo do duto, a capacidade de um campo já produzido e a comparação de campos são da [Viabilidade](viabilidade.md).

## De onde vem cada medida

Primeiro o valor do meio de cada poço, depois o valor do meio entre os poços.

| Medida | Fonte, na ordem | Selo |
|---|---|---|
| Profundidade do topo | topos que valem no projeto; na vertical se há arquivo direcional | Interpretado |
| Espessura de reservatório | litologia do AGP: soma de arenito, areia, conglomerado, calcarenito, dolomito e coquina | Calculado |
| Rocha selante acima | litologia do AGP: folhelho, argilito, anidrita e sal | Calculado |
| Porosidade | plugs e ensaios; depois, avaliação de perfis (trechos de reservatório) | Medido ou Calculado |
| Permeabilidade | plugs horizontais e ensaios; depois, teste de formação | Medido ou Interpretado |
| Salinidade | água sem lama de teste ou amostra a cabo do AGP; depois, amostra com lama | Medido ou Aproximado |
| Pressão | medidas dentro da formação; depois, as da bacia; depois, coluna de água doce | Calculado ou Aproximado |
| Temperatura | poços que atravessam a formação; depois, os outros da bacia | Calculado |

Regras que evitam engano:

- A espessura só vale em poço que chega à base da formação e em que a litologia cobre pelo menos metade dela.
- **Selo**: a rocha selante entre uma camada de reservatório da formação e a próxima rocha-reservatório acima. Siltito, calcilutito e basalto não somam
  nem interrompem. Vale a melhor camada que tenha 10 m ou mais de reservatório da formação abaixo do selo. Sem rocha descrita acima, é "sem dado", não zero.
- Pressão medida menor que a da coluna de água doce parece de reservatório já produzido e não entra. Pressão que veio da coluna de água não serve para
  dizer que não há sobrepressão: o critério fica sem dado.
- Sem temperatura lida na bacia, não há valor. O SIAPP não supõe um gradiente.
- Grupo que se divide em formações não aparece. Formação com menos de 3 poços ou com menos de 10 m de reservatório fica recolhida, com aviso.

O que a pessoa informa em **Usar os seus valores** vale no lugar do que foi lido, só naquela formação, com o selo "Informado por você".

## Limites

Cada critério tem quatro números: atenção abaixo de, a favor desde, a favor até e atenção acima de. Entre eles, é intermediário. Todos podem ser
mudados na tela e valem no projeto inteiro.

- **CO₂**: Chadwick e outros (2008), *Best Practice for the Storage of CO2 in Saline Aquifers*, como reproduzido na tabela 5 do
  [IEAGHG 2009/10](https://publications.ieaghg.org/technicalreports/2009-10%20CCS%20Site%20Selection%20and%20Characterisation%20Criteria.pdf). O gradiente de
  pressão é da tabela 14 do mesmo relatório. O trabalho dá "10 a 100 mD ou menos" como sinal de cautela na permeabilidade; o SIAPP usa 100 mD.
- **Hidrogênio**: van Rooijen e Hajibeygi (2025), *Site Selection for Underground Hydrogen Storage in Porous Media*, Energy & Fuels,
  [10.1021/acs.energyfuels.5c03665](https://doi.org/10.1021/acs.energyfuels.5c03665). Para porosidade e espessura o trabalho só dá o mínimo (10% e 10 m).

Fora da tabela, porque o projeto não tem como medir: falhas, fechamento da estrutura, mergulho, poços antigos, micróbios e minerais. A tela diz isso.

## Contas

- **Estado do CO₂**: compara P e T com o ponto crítico (73,8 bar e 31 °C).
- **Densidades**: Peng-Robinson com a translação de Peneloux, a mesma da Viabilidade.
- **Energia do hidrogênio** por m³ de poro: densidade × 33,33 kWh/kg, sem descontar o colchão.
- **Capacidade de CO₂ por km²**: G = h · φ · ρ · E, de Goodman e outros (2011),
  [10.1016/j.ijggc.2011.03.010](https://doi.org/10.1016/j.ijggc.2011.03.010). Como h já é a espessura líquida, a eficiência é a da tabela 9, para espessura
  líquida e porosidade conhecidas (arenito 7,4, 14 e 24%; dolomito 16, 21 e 26%; calcário 10, 15 e 21%). Usar a da tabela 8 descontaria a espessura duas
  vezes. O resultado vale por km² **em que o reservatório existe**. Não há conta quando o CO₂ fica gasoso.

## O que fica guardado

Na tabela `meta` do projeto, chave `armazenamento`: limites mudados, valores informados e conclusões por bacia. **Exportar as tabelas** grava duas
planilhas em `exportacoes/co2_h2`: as formações, com a origem de cada número, e os valores poço por poço.
