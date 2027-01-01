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
| Espessura de reservatório | litologia do AGP: soma de arenito, areia, conglomerado, calcarenito, dolomito, calcário e coquina | Calculado |
| Rocha selante acima | litologia do AGP: folhelho, argilito, argila, anidrita e sais | Calculado |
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

## Escolhas para rever

Decididas sem o Ruan em 31/12/2026, para ele conferir quando puder. As da Viabilidade estão em [Viabilidade](viabilidade.md#escolhas-para-rever).

1. **Limites publicados.** CO₂ de Chadwick (2008) e hidrogênio de van Rooijen e Hajibeygi (2025). Mudam na tela e valem no projeto inteiro, não por bacia.
2. **Permeabilidade para CO₂**: atenção abaixo de 100 mD. O trabalho original fala em "10 a 100 mD ou menos".
3. **O que é reservatório**: arenito, areia, conglomerado, calcarenito, dolomito, calcário e coquina.
4. **O que é selo**: folhelho, argilito, argila, anidrita e sais. Siltito, calcilutito e basalto não contam, e por isso bacias em que o selo é um deles
   (a do Paraná, por exemplo) aparecem com selo fino.
5. **Selo da melhor camada** com 10 m ou mais de reservatório abaixo, até a próxima rocha-reservatório acima.
6. **Valores no topo da formação**, e o típico é o valor do meio entre os poços, não a média.
7. **Laboratório antes de perfil.** Porosidade e permeabilidade medidas em plug valem antes das calculadas. Plugs verticais ficam de fora.
8. **Pressão abaixo da coluna de água** é tratada como de reservatório já produzido e trocada pela da coluna de água, com o selo "Aproximado".
9. **Capacidade de CO₂ por km² de reservatório**, sem estimar o volume total. Para hidrogênio só há densidade e energia por m³ de poro.
10. **Formações recolhidas** quando têm menos de 3 poços ou menos de 10 m de reservatório.
11. **Lugar da tela**: Geologia e Reservatório. O combinado antes era pôr CO₂ e hidrogênio na Viabilidade; os custos continuam lá.
12. **a, m e n do laboratório** só entram na avaliação de formação quando a pessoa clica em Usar. As planilhas com número estranho recebem aviso, sem correção.

Possíveis próximos passos, não feitos: mapa por formação, altura de CO₂ ou hidrogênio que o selo segura (pela pressão capilar) e falhas perto do poço.
