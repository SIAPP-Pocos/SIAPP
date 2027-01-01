# Viabilidade: tela, origem dos números, diâmetro, inflação e restrições ambientais

Complementa a viabilidade econômica (`motor/economia.py`, `motor/viabilidade.py`; ver também `docs/producao-e-camadas.md`).
Tudo entra na **memória de cálculo** (entradas com fonte, equação, números substituídos). A tela é `ui/js/viabilidade.js`.

## Tela (2.0)

- **Um campo**: à esquerda, campo, fluido, destino e diâmetro; o resto em Ajustes avançados. "Calcular a viabilidade" mede as
  distâncias e calcula, numa vez só. Sem produção guardada, as distâncias aparecem mesmo assim, com o motivo da falta.
- Trocar o destino ou o resultado (os três jeitos de medir a capacidade e o custo completo) não recalcula: o resultado já traz todos.
- **Comparar campos**: todos os campos do país contra um destino, com custo e capacidade (seção abaixo).
- **Blocos e campos**: todas as áreas de uma camada contra um destino.

## Comparar campos (2.0)

`motor/comparacao.py`, `ui/js/comparacao.js`; na ponte, `comparacao_situacao`, `comparacao_baixar_producao`,
`comparacao_campos` e `comparacao_csv`.

**Produção de todos os campos.** Os arquivos nacionais por poço (1941 até hoje) são lidos uma vez e somados por campo, mês e
ambiente em `Acervo comum\fontes\anp\producao\producao_campos.sqlite`. É a mesma tabela `producao_poco` do projeto, com
"(todos os poços)" no lugar do poço, e por isso `economia.acumulados` serve sem mudança. A origem é a cópia mensal da
Comunidade (`copia_anp.py`), um arquivo por ano; o ano que falhar vem do site da ANP, onde os arquivos que cobrem o mesmo
período são lidos juntos, para cada poço contar uma vez só. O SHA-256 de cada ano fica guardado: só o que mudou é lido de
novo, e o ano inteiro é trocado. Em cada campo vale a série mais completa, a do projeto ou a de todos (`fonte_producao`).

**A conta** é a de Um campo (`economia.avaliar`), repetida campo a campo. O que muda é de onde vêm os valores:

| Valor | De onde vem na comparação |
|---|---|
| Fluido, destino, diâmetro, custo, traçado, constantes e equações | os mesmos para todos os campos |
| Pressão, temperatura, profundidade, densidades, Bo, Bg, Rs e grau API | o que você já usou em cada campo; depois o lido nos poços e as correlações, como em Um campo |
| Grau API suposto | digitado na tela; vale só para o campo sem API seu nem lido nos documentos, e a tabela marca quais usaram |

Conferência com dados reais (dezembro de 2026, 428 campos): em 25 campos sorteados, a comparação e a tela de Um campo deram o
mesmo resultado nos três jeitos de medir a capacidade.

**Limites**
- A ordem compara campos com a mesma conta; não diz que um campo é viável.
- Com a referência automática, o campo no mar usa um custo de duto no mar; o que está em terra e mar usa o de terra.
- O campo que mudou de nome pode aparecer sem produção ou com a série incompleta: a ANP publica a produção antiga com um nome
  e a camada de campos com outro. A coluna Atenção avisa quando a série começa depois do início da produção do campo.
- A camada da ANP pode trazer mais de uma área para o mesmo campo; cada área é uma linha.
- Áreas protegidas e restrições no traçado só são vistas em Um campo.
- As cores do mapa dividem em cinco partes iguais os campos do filtro que têm indicador: mudam com o filtro.

## Que infraestrutura conta (2.0)

As camadas da EPE misturam o que existe e o que é plano. `situacao_feicao` lê o atributo da própria camada (`Categoria` nos
gasodutos de transporte e dutos de escoamento, `Situacao` nas UPGNs, `situacaofi` nos dutos do IBGE):

| Situação | Valores | Entra na conta |
|---|---|---|
| existente | os demais (Existente, Em operação…) | sempre |
| planejada | Indicativo, Previsto, Autorizado, Planejado, Projeto, Em construção | só se você pedir |
| parada | Fora de operação, Abandonado, Destruído, Desativado | só se você pedir |

Camada sem esse atributo (city gate, porto, distribuição, projetos de hidrogênio) entra inteira: confira o estágio.

A distância de um campo usa a mesma rotina do lote (`distancia_area`), com busca por caixa e poda. Em Iraí (Tucano), caiu de
83 s para cerca de 1 s com o mesmo resultado nas quatro camadas testadas.

## De onde vem cada valor (2.0)

As categorias ficam em `motor/origem.py` e valem para o SIAPP inteiro: **Medido**, **Interpretado**, **Calculado**,
**Aproximado**, **Informado por você** e **Constante**. A tela usa `ui/js/origem.js` (`carregarOrigens`, `seloOrigem`,
`listaOrigem`, `legendaOrigem`), que não depende da viabilidade.

- Cada entrada da memória leva a sua categoria (`origem`). Um valor padrão do SIAPP é aproximado; trocado por você, passa a
  informado. Convenções da ANP e propriedades do NIST são constantes.
- Cada conta herda as aproximações das variáveis que usa, em qualquer profundidade (`aproximados`). As correlações (Standing,
  Sutton, Papay) são aproximadas mesmo com entradas medidas.
- "Medido" diz de onde o número veio, não que ele está certo: a produção é a declarada à ANP, e um valor lido por OCR
  continua com o aviso para conferir.

## O que foi lido nos poços (2.5)

`motor/condicoes.py`. Sem valor digitado, a conta procura no campo, nesta ordem. Cada valor leva o poço e o documento de onde saiu,
e **Usar o que foi lido nos poços: não** volta aos valores típicos.

| Valor | Primeiro | Depois | Por fim |
|---|---|---|---|
| Profundidade | meio dos intervalos lidos nos documentos | topo da formação mais produtora | onde os poços terminam |
| Pressão | medidas de poços anteriores à produção do campo, levadas à profundidade da conta | — | hidrostática (0,1 bar/m) |
| Temperatura | temperaturas lidas, com o gradiente do campo | — | superfície + 30 °C/km |

- As pressões vêm dos documentos do poço (teste a cabo e teste de formação) e, sem eles, do AGP: a estática extrapolada dos testes de
  formação e os testes a cabo com unidade e qualidade escritas. A do registrador, no AGP novo, fica de fora.
- O cadastro da ANP tem profundidades com erro de digitação (um poço de Lapa aparece com 528.084 m). A vertical que passa da medida, ou
  de 10.000 m, não entra. Em 4.835 poços a vertical vem negativa: é a cota do fundo, e a mesa rotativa é somada a ela.
- Medida de poço terminado depois do início da produção pode estar abaixo da pressão original. Só entra se não houver outra e se
  estiver na hidrostática ou acima dela.
- No mar, a profundidade conta a partir do nível do mar e o gradiente térmico começa no fundo. A temperatura do fundo é uma
  aproximação do SIAPP: cai em linha reta da superfície até 4 °C a 1.000 m de lâmina d'água.
- `condicoes.em_profundidade` dá pressão e temperatura numa profundidade qualquer, para outras telas.

## Quanto o número pode mudar (2.5)

`motor/incerteza.py`. O SIAPP refaz a conta mil vezes, mudando ao mesmo tempo todos os valores que ele supôs. **Baixo** e **alto**
deixam entre eles 8 de cada 10 resultados; **médio** é o do meio. **O que mais pesa** move um valor por vez, de ponta a ponta. Os
sorteios são sempre os mesmos: a mesma entrada dá a mesma faixa.

| O que muda | De | Até | Fonte |
|---|---|---|---|
| Custo do duto em terra | 325 mil | 694 mil R$/pol·km | EPE, PIG 2019, 2022 e 2024 |
| Custo do duto no mar | 473 mil | 1.032 mil R$/pol·km | EPE, PIPE 2023, tabelas 5, 11, 14 e 15 |
| Traçado | linha reta | 30% mais longo | premissa do SIAPP, sem fonte |
| Eficiência | 0,45 | 1 | IEAGHG 2009/01 |
| Gás de colchão | 50% | 80% | NETL, projeto SHASTA (2022) |
| Gradiente de pressão | 0,0979 | 0,1052 bar/m | SLB Energy Glossary |
| Gradiente geotérmico | 19 | 33 °C/km | Gomes e Hamza (2005) |
| Poço no mar | 13.555 | 17.347 US$/m | ANP, exploração 2025 (pós-sal e pré-sal) |
| Compressão, CO₂ e CH₄ | 4,77 | 5,45 mi €/MW | ACER (2026), 3 estações |
| Compressão, H₂ | 2,2 | 6,7 mi €/MW | European Hydrogen Backbone (2021) |
| Energia elétrica | 40 | 90 €/MWh | European Hydrogen Backbone (2021) |

- **Água produzida**: a que não foi reinjetada pode ter dado lugar a água de um aquífero. A faixa vai de nenhuma reposição (o número
  principal) até a reposição de toda ela. Acima de metade do espaço, a tela avisa.
- Profundidade, pressão e temperatura lidas em mais de um poço variam conforme a diferença entre os poços.
- Valor informado por você fica parado, e o custo do duto também, quando há correção pela inflação. O que é aproximado mas não tem
  faixa publicada fica parado e aparece na lista "O que muda nesta conta e o que ficou parado".
- O número principal pode ficar antes da faixa: a linha reta e o colchão de 50% são os valores mais favoráveis.
- Os valores variam cada um por si. Se dois sobem juntos na prática (câmbio e preço do aço, por exemplo), a faixa real é maior.

## Custo completo (2.5)

Custo por tonelada (R$/t), com duto, poços, compressão, operação e energia:
`(investimento · recuperação + operação + energia) ÷ toneladas por ano`. As fórmulas estão na memória e se trocam em Equações.

- **CO₂**: a capacidade do campo é enchida em partes iguais ao longo dos anos de operação.
- **H₂ e CH₄**: o gás útil entra e sai uma vez por ano, com 200 dias de injeção. É custo por tonelada estocada em cada ciclo.
- Com vazão informada, vale a menor das duas massas por ano.
- **Compressão**: cinco estágios (McCollum e Ogden, 2006). O CO₂ é comprimido até a pressão crítica e bombeado daí em diante.
- Onde a infraestrutura já cruza o campo o duto custa zero, e o resto continua sendo pago.
- Se o diâmetro não comporta a vazão da conta, um aviso diz o diâmetro aproximado.
- Se cada poço receberia mais de 1 milhão de t de CO₂ por ano, um aviso pede mais poços. Em In Salah, três poços recebiam juntos até
  1,2 milhão (IPCC, 2005, capítulo 5).

| Valor | Padrão | Fonte |
|---|---|---|
| Duto no mar | 581 mil R$/pol·km | EPE, PIPE 2023, Bacalhau–Mexilhão (abr/2023) |
| Poço em terra / no mar | 2.074 / 16.469 US$/m | ANP, Relatório Anual de Exploração 2025, tabela 2.2 |
| Compressão, CO₂ e CH₄ / H₂ | 5,10 / 3,4 mi €/MW | ACER (2026), tabela I.4 / European Hydrogen Backbone (2021), tabela 2 |
| Energia elétrica | 50 €/MWh | European Hydrogen Backbone (2021), tabela 2 |
| Manutenção: duto e poços / compressão | 2,5% / 4% ao ano | McCollum e Ogden (2006) |
| Taxa de desconto | 7,63% ao ano, sem inflação | ANP, transporte de gás, ciclo 2026–2030 |
| Anos de operação | 30 | European Hydrogen Backbone (2021), dutos de 30 a 55 anos |
| Câmbio | US$ 5,6768 e € 6,0288 | PTAX de venda de 30/12/2026; "Atualizar o câmbio" busca a última |

**Não entram:** compressão para devolver o gás ao duto (H₂ e CH₄), gás de colchão, reaproveitamento ou fechamento de poços antigos, monitoramento, captura do CO₂ ou produção do
hidrogênio, licenças e impostos. No mar, também não entra a plataforma. As datas-base das fontes são diferentes e não são igualadas.

Fontes: [EPE, PIPE 2023](https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-798/EPE%202023%20-%20PIPE%202023_08.04.24_SPG.pdf) ·
[ANP, exploração 2025](https://www.gov.br/anp/pt-br/assuntos/exploracao-e-producao-de-oleo-e-gas/fase-de-exploracao/relatorio-anual-exploracao-2025.pdf) ·
[ANP, taxa do transporte de gás](https://www.gov.br/anp/pt-br/centrais-de-conteudo/apresentacoes-palestras/2026/arquivos/2026.04.simrevisaotarifariaciclo20262030.pdf) ·
[European Hydrogen Backbone](https://www.ehb.eu/files/downloads/European-Hydrogen-Backbone-April-2021-V3.pdf) ·
[McCollum e Ogden](https://escholarship.org/uc/item/1zg00532).

## Conferência com campos reais (31/12/2026)

Produção da ANP de todos os campos (cópia da Comunidade de 22/12/2026) e 261 AGPs do REATE em 15 campos de cinco bacias em terra (Potiguar,
Recôncavo, Sergipe, Alagoas e Solimões; do Parnaíba e do Espírito Santo só a produção). Destino de teste, não a rede real de dutos.

- Comparação completa de 428 campos: 369 com custo completo, 34 sem produção, o resto sem dado suficiente. Leva cerca de 12 s.
- No mar não há documentos de poço no REATE. Os nove campos conferidos usaram a produção, a lâmina d'água e o fim dos poços do cadastro.
- O que a conferência mudou: pressões do AGP entram na conta; profundidade errada no cadastro sai e a negativa é convertida; água produzida entra na faixa e vira
  aviso; aviso de poucos poços em campos grandes.
- Sem conferência: preço de projeto real. Não há, para comparar, custo publicado de um armazenamento de CO₂ ou H₂ em campo brasileiro.

## Escolhas para rever

Decididas sem o Ruan em 31/12/2026, para ele conferir quando puder. Todas se mudam na tela ou num só lugar do código.

1. **Eficiência de 0,75 em vez de 1.** A capacidade em massa ficou 25% menor que na 2.4 (IEAGHG 2009/01, campos de óleo e gás).
2. **Custo do duto automático.** Em terra, EPE PIG 2024 (488); no mar, Bacalhau–Mexilhão (581). Campo em terra e mar usa a de terra.
3. **Pressões medidas depois do início da produção ficam de fora** quando estão abaixo da hidrostática.
4. **Profundidade do reservatório**: meio dos intervalos lidos, depois o topo da formação mais produtora, depois o fim dos poços.
5. **Temperatura do fundo do mar** estimada em linha reta até 4 °C a 1.000 m, sem fonte.
6. **Faixa de 8 em cada 10 combinações**, com valores do meio mais prováveis que os das pontas. O traçado até 30% mais longo não tem fonte.
7. **Um poço novo.** É o mínimo; o número certo depende da injetividade.
8. **30 anos e 7,63% ao ano.** A taxa é a do transporte de gás; armazenamento de CO₂ pode pedir outra.
9. **Um ciclo por ano para H₂ e CH₄**, com 200 dias de injeção.
10. **Pressão na chegada à compressão**: 30 bar (H₂) e 40 bar (CH₄), estimativas do SIAPP.
11. **Energia e compressão com preços europeus**, por falta de fonte brasileira aberta por MW.
12. **Diâmetro de 8 pol como padrão**, igual ao de antes. O SIAPP avisa quando é pequeno, mas não troca sozinho.
13. **A água produzida continua na conta**, como na 2.4. Em 75 dos 428 campos ela passa de metade do espaço, e o aquífero pode tê-la reposto.
    O SIAPP avisa e alarga a faixa, mas não tira a água sozinho. Esses campos ainda podem aparecer no alto da comparação.
14. **Limites dos avisos**: metade do espaço vindo de água, e 1 milhão de t de CO₂ por ano em cada poço. São do SIAPP, sem fonte.
15. **O indicador do PIBIC não mudou**: custo do duto ÷ volume produzido. O custo completo é um resultado a mais.

## Avisos do campo (2.0)

- **Raso para CO₂**: profundidade menor que 800 m (IPCC, 2005, relatório especial sobre captura e armazenamento de CO₂). Sem
  profundidade informada nem lida nos poços, usa a mediana de onde eles terminam, que não é a do reservatório.
- **No mar**: pela ficha da ANP, senão pela camada de campos, senão pelo cadastro de poços.
- **Área protegida dentro do campo**: malha de 60 × 60 pontos; a parte do campo é aproximada.
- **Np · Rs maior que Gp**: o Rs não combina com a produção; o gás livre fica em zero.

## Meses sem registro na ANP (2.0)

Ao baixar a produção, o SIAPP guarda os anos em que todos os arquivos por poço foram lidos (`anos_lidos`). Dentro deles, mês
sem linha é mês sem registro na ANP e conta como sem produção, com aviso. Fora deles, a série continua incompleta. Se a série
até a data do Plano de Desenvolvimento somar menos de 90% do acumulado declarado nele, vale o do Plano. Produção baixada
antes da 2.0 não tem essa marca: baixe de novo com "todo o histórico".

## Diâmetro pela vazão (0.52)

Escolha, em "Diâmetro pela vazão e correção pela inflação": *calculado pela vazão* ou *pela vazão, no tamanho comercial acima*.

1. Vazão na condição padrão (m³/d, informada), pressão e temperatura do duto (informadas).
2. Densidade do fluido na condição padrão (1 atm e 20 °C, ANP) e nas condições do duto, por Peng-Robinson com translação
   de Peneloux (a mesma da capacidade "pela molécula").
3. `Qop = Qstd · ρstd / ρop` (conserva a massa).
4. `D = √(4·Qop / (π·v·86400))` (continuidade, v em m/s) e `Dpol = D / 0,0254`.
5. Tamanho comercial: primeiro NPS da lista usual (2, 3, 4, 6, 8, 10, 12, 14 … 48 pol) igual ou maior. Tamanho nominal não
   é diâmetro interno: confira com o fornecedor.

**Limites:** não calcula queda de pressão ao longo do duto, espessura da parede, compressão nem normas; é o diâmetro interno
mínimo para não passar da velocidade. A velocidade padrão (15 m/s) é um ponto de partida do SIAPP, **não** uma norma: use a
do seu projeto (a memória diz se foi a padrão).

## Correção pela inflação

- Índices: **IPCA** (variação mensal, IBGE, via Banco Central/SGS série 433) e **INCC-M** (FGV, SGS série 192).
- Convenção: custo de data-base *jun/2024* está nos preços de junho de 2024; leva-se a um mês Z multiplicando
  (1 + variação) de julho/2024 até Z. O padrão de Z é o último mês da série.
- Data-base vem da referência de custo escolhida. Referência só com o ano (ex.: "2022") assume junho e avisa. Custo
  informado por você pede a "Data-base do custo".
- A série é baixada quando você pede a correção e fica em `ambiente_teste/indices/<índice>.json` com a data do download. Sem
  internet usa a cópia (e avisa). Falta de mês na série é erro: o SIAPP nunca completa a série sozinho.
- Passo extra na memória: `custo_km_corrigido = custo_km · f_infl`. Sem pedir a correção, nada muda.
- Exemplo medido em 31/10/2026: de jun/2024 a set/2026, IPCA ×1,1087 e INCC-M ×1,162 (27 meses). São valores da série
  naquela data, não constantes do SIAPP.
- INCC-M mede o custo da construção civil; um gasoduto tem aço, terraplenagem e montagem: nenhum índice é "o certo". A
  escolha e a data ficam registradas para quem for auditar.

## Restrições ambientais

- **UCs federais**: Dados › Camadas geográficas › "Unidades de Conservação federais (ICMBio)" (WFS do ICMBio publicado na
  INDE; camada `limiteucsfederais_a`). Só as federais: **UCs estaduais e municipais não estão**. Pode passar de 20 MB.
- **Terras indígenas**: o servidor de mapas da FUNAI não abriu com certificado válido neste computador, e o SIAPP não
  desliga a verificação do certificado. Baixe o shapefile (zip) ou GeoJSON no site da FUNAI e use **Importar terras
  indígenas…** (coordenadas em graus, WGS84 ou SIRGAS 2000; em metros, reprojete no QGIS antes).
- **Viabilidade › Restrições ambientais no traçado**: para cada infraestrutura medida, a linha reta do ponto do campo ao ponto
  mais próximo da feição, amostrada de 0,1 em 0,1 km; lista as áreas atravessadas e os km dentro (erro de até ~0,1 km por
  entrada). Camada não baixada/importada não entra na conta, e a tela avisa.
- **Dentro do próprio campo** (2.0): as áreas protegidas que cobrem o campo, com a parte aproximada dele.
- **Não é** traçado nem licenciamento: o duto real contorna, e há outras restrições (APP, quilombolas, patrimônio, zonas
  de amortecimento) que não estão aqui.
