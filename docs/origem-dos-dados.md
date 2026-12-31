# De onde vem cada número: cartões e memoriais de cálculo

Todo número que o SIAPP mostra responde a três perguntas: de onde vem, como foi obtido e onde é usado. A resposta curta fica
num cartão, ao passar o mouse; a conta inteira fica no memorial de cálculo.

## Na tela

- **Cartão.** O que tem um pontilhado embaixo (cabeçalho de tabela, linha de ficha, campo da avaliação) abre um cartão ao
  passar o mouse, ao clicar (fica preso) ou ao chegar com Tab. Uma célula de tabela usa o cartão da sua linha ou coluna e
  mostra o valor com a unidade. Esc fecha.
- **Selo.** Medido, Interpretado, Calculado, Aproximado, Informado por você ou Constante, com os mesmos sentidos da
  Viabilidade (ver [Viabilidade](viabilidade.md)). "Calculado, com aproximação" quer dizer que pelo menos um valor da conta
  é típico ou estimado. "Interpretado" é sempre escolha de uma pessoa, e o cartão diz de quem (pela operadora, pelo intérprete
  do teste, pelo autor do documento); o que o SIAPP escolhe por regra é "Calculado". O selo segue o caso: um Rw digitado é Informado por você, o de partida do SIAPP é Aproximado.
- **Memorial de cálculo.** Botão na tela ou link no cartão. Traz os dados de entrada (valor, unidade, selo e fonte), cada
  passo com a fórmula, a mesma fórmula com os números, e o resultado. **Salvar e abrir para imprimir** grava uma página em
  `exportacoes/memoriais/` do projeto e a abre no navegador.

## Memoriais que existem

| Memorial | Onde abre | O que mostra |
|---|---|---|
| Avaliação de formação | Perfis, resultado da avaliação | uma leitura do perfil do começo ao fim (Vsh, φ, Sw) e as somas de cada intervalo |
| Vários poços | Perfis, tabela de vários poços | os valores de cada poço e as médias ponderadas por formação |
| Volumetria | Modelagem, Volumetria | rocha, volume poroso, hidrocarboneto, óleo in place e CO₂ de cada formação |
| Validação cruzada | Modelagem, Validação | topo previsto e observado de cada poço, erro, viés e percentis |
| Seção | Correlação, Topos usados | distâncias, cota de cada topo e espessuras |
| Produção | ficha do poço; produção do campo | soma por ano e total do período |
| Gradiente de pressão | ficha do poço, Pressões | a reta de cada grupo, a densidade e o contato |
| Sísmica de poço | ficha do poço | a conta de um nível e a tabela de todos |
| Temperatura | Mapa | a temperatura e o gradiente de um poço, e o resumo por bacia |
| Rocha geradora | Rocha geradora, embaixo de uma formação | os seus limites, quantas amostras entraram, os valores típicos (medianas) e a parte acima de cada limite |
| CO₂ e hidrogênio | CO₂ e hidrogênio, embaixo de uma formação | as medidas com a fonte, o estado e a densidade, cada critério com o limite e a capacidade de CO₂ por km² |
| Sismograma sintético | Perfis | do perfil ao tempo, a reflexão e a ondícula, e um topo de exemplo |
| PVT | ficha do poço | a pressão de saturação e a compressibilidade |

A Viabilidade continua com a memória dela, que tem fórmulas editáveis.

## Limites

- O memorial mostra a conta guardada; não calcula de outro jeito nem serve de validação independente.
- Numa avaliação feita por versão antiga, sem as curvas guardadas, saem os resultados e as fórmulas, sem o exemplo de uma
  leitura e sem as somas. O SIAPP só escreve uma conta com números quando ela dá o resultado mostrado.
- Tabelas do memorial têm até 400 linhas; o que passa disso é avisado embaixo.

## No código

- `motor/origem.py`: as categorias. `motor/procedencia.py`: a ficha de cada número (`av.net_pay`, `bl.grv`…), com título,
  selo, os três textos e as fórmulas. Ficha com selo Interpretado leva `por=`, quem interpretou.
- `motor/memorial.py`: uma função por memorial. Recebe o resultado já calculado e devolve um dicionário (`entradas`,
  `secoes` com `passos`, `notas`); `pagina()` faz o HTML.
- `ponte/memorial.py`: `memorial(tipo, argumentos)` e `memorial_salvar(tipo, argumentos)`.
- `ui/js/origem.js`: o cartão (`comOrigem`) e a janela do memorial (`botaoMemorial`, `abrirMemorial`).
- `ui/js/origem_telas.js`: que ficha vale em cada cabeçalho de cada tela. `marcarOrigens(tabela, "bloco", extra)` liga tudo;
  `extra` troca o que mudar no caso (selo, fonte) ou aponta o memorial.

**Número novo numa tela:** uma ficha em `procedencia.py`, uma linha em `origem_telas.js` e a chamada a `marcarOrigens`. O teste
`tests/test_memorial.py` falha se uma ficha citada não existe ou se uma ficha não é usada, e refaz cada conta escrita nos
memoriais para conferir o resultado ao lado.
