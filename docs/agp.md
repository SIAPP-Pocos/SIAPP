# AGP — Dados Gerais de Poço

O **AGP** (arquivo geral de poço, ANP/SDT/BDEP) é um texto de largura fixa que acompanha
parte dos poços do REATE, na pasta `AGP` ou `Arquivo_geral_de_poco` (~20–300 KB). É o resumo oficial do poço: cabeçalho, revestimentos, **topos das unidades
estratigráficas**, indícios de hidrocarboneto, **dados de lama de cada corrida de perfilagem**,
temperatura, zonas-reservatório, testes de formação e litologia das amostras de calha.

O SIAPP 0.14 lê o AGP durante o **Levantamento do acervo** (aba Mapa) e usa o conteúdo na
ficha do poço, na avaliação de formação e no gráfico de perfis.

## Dois leiautes

| | Antigo | Novo (BDEP) |
|---|---|---|
| Arquivo | `<poço>_agp.txt` (ex.: `1FL0001RN_agp.txt`) | `<poço>_dados.txt`; às vezes também `<poço>_cabecalho.txt` só com a perfilagem |
| Poços | perfurados até ~2000 | mais novos (ex.: 1-BRSA-…) |
| Identificação | `POÇO: 1FL 0001 RN` | `PREFIXO ANP: 1-BRSA-276-RN` e `SIGLA DO PAIS: 1-TRO-1-RN` (nome antigo da Petrobras) |
| Unidades | uma tabela "UNID.VERTICALIZADAS", tipo na 1ª coluna, código de 6 dígitos | tabelas separadas: litoestratigráficas, cronoestratigráficas, **sequências**, discordâncias, marcos; sem código |
| Lama | "PERFIS: REGISTRO DE CABECALHO DE PERFIS" | "PERFILAGEM DADOS GERAIS" + "GRUPO DE PERFIS COMBINADOS" (BHT por grupo; o SIAPP guarda o maior) |
| Litologia | "LITOLOGIA" (calha, código de rocha) | "LITOLOGIA INTERPRETADA" (rocha, cor, tonalidade, granulometria) |
| Testes | "TESTES DE FORMACAO"; teste a cabo em "PERFIS: DADOS DE PRE-TESTES" e "DADOS DE TESTES" (sem unidade de pressão nem de salinidade) | "TESTE DE FORMACAO - …" em várias tabelas; pré-testes em psi e amostragem com unidade |
| Testemunhos | "TESTEMUNHOS" | tabela com a coluna "TIPO TESTEMUNHO" |

Na Categoria 1 da Potiguar, 72 de 438 AGPs (16%) estão no leiaute novo. O SIAPP 0.14.0 só
lia o antigo; a 0.14.1 lê os dois. Quando o leitor melhora, o levantamento relê os AGPs
**da cópia local** (sem baixar de novo). Desde a 2.0.0, isso acontece sozinho ao abrir o projeto
(`agp.reler_pendentes`) e ao usar o que outro projeto levantou.

## Onde existe

Levantamento da Bacia Potiguar (16/10/2026, parcial):

| Categoria | Poços com AGP |
|---|---|
| 1 (pioneiro) | 366 de 581 (63%) |
| 3 (extensão) | 218 de 400 |
| 4 | 70 de 92 |
| 7 (desenvolvimento) | 557 de 7.257 (8%) |
| 8 | 15 de 94 |
| 9 | 71 de 130 |
| **Total** | **1.310 poços, 54 MB** — 897 deles também têm perfil digital |

O AGP cobre bem os pioneiros e as extensões e pouco os poços de desenvolvimento.

## Como o SIAPP lê

- **Etapa 3/3 do levantamento** (opção *Ler os AGPs*, marcada por padrão): para cada AGP novo
  ou que mudou de tamanho, baixa o texto inteiro (`Range`, até 4 MB), guarda uma cópia em
  `ambiente_teste/agp/<bacia>/` e grava o resultado nas tabelas `agp` e `agp_unidades`.
  Cancelar e recomeçar não relê o que já foi lido.
- **Codificação**: UTF-8, cp1252 ou latin-1, o que decodificar primeiro.
- **Formato pelo conteúdo**: um `.txt` que não tem as seções de um AGP é registrado com
  erro ("Não parece um AGP") e não entra em nada.
- **AGP de outro poço**: o portal às vezes guarda na pasta de um poço o AGP de outro (ex.: a
  pasta do 1-BRSA-354-RN contém o AGP do 1-BRSA-264-ES). O SIAPP associa os dados ao poço
  **do próprio AGP** (cabeçalho), marca `confere = 0` e mostra o aviso na ficha. No leiaute
  novo, a pasta com o nome antigo (`SIGLA DO PAIS`) também conta como o mesmo poço; o
  `_cabecalho.txt`, que só traz o nome antigo, fica no poço da pasta.

### O que é extraído

| Seção do AGP | Campos |
|---|---|
| Cabeçalho | identificador, bacia, classificação, mesa rotativa, prof. final, formação na prof. final, coordenadas, datum, direcional… (todos os pares `CHAVE: valor`, também guardados crus) |
| REVESTIMENTOS | tipo, profundidade, cota, diâmetro |
| UNID.VERTICALIZADAS | tipo (TIP), qualidade, nome/sigla, código, topo e base (m e cota), descrição do contato, método, fonte, data |
| INDICIOS DE HIDROCARBONETOS | óleo/gás, origem, amostra, topo, base |
| PERFIS: REGISTRO DE CABECALHO | por corrida: Rm, Rmf, Rmc com as temperaturas, BHT, tipo e densidade da lama, salinidade, prof. alcançada, data |
| PERFIS: AQUISICAO/PROCESSAMENTO | perfis corridos (IEL, CDL, …) e intervalo |
| TEMPERATURA EXTRAPOLADA | temperatura, profundidade, gradiente |
| DADOS DE REFERENCIA SISMICA (2.4) | profundidade medida, cota e tempo, como estão no arquivo; ida ou ida e volta e limpeza em [sismica.md](sismica.md) |
| ZONAS RESERVATORIO | código, topo, base, fonte |
| UNIDADES MEDIDAS | topo e base em profundidade medida (ver "Medida, vertical e cota") |
| TESTES DE FORMACAO | intervalo, resultado, observações, fluido recuperado, pressão estática extrapolada, Rw a 75 °F, salinidade (campo próprio, em mg/L, ou `SAL= 20.000 PPM` nas observações) |
| TESTEMUNHOS | número, tipo, topo, base, metros recuperados |
| Teste a cabo | pré-testes (profundidade, pressões estática e hidrostática, qualidade) e amostras (fluido, salinidade) |
| LITOLOGIA | camadas (topo, base, rocha, descrição) |

Seções que existem no arquivo e o SIAPP conhece mas não lê (tamponamento, falhas, perdas de circulação,
amostras laterais, objetivos e resultados…) ficam em `nao_lidas`; títulos nunca vistos, em `desconhecidas`. A
ficha do poço mostra as duas listas.

### Medida, vertical e cota (2.0.0)

O perfil está em profundidade **medida** (ao longo do poço). O AGP antigo tem dois casos, conferidos em 23/12/2026 nas
bacias Potiguar, Alagoas, Sergipe e Tucano Sul, comparando os topos com os contatos da litologia e com a trajetória:

| AGP antigo | O que "UNID.VERTICALIZADAS" traz | O que o SIAPP faz |
|---|---|---|
| **com** a tabela "UNIDADES MEDIDAS" (96 de 2.478) | profundidade vertical; cota certa | topo e base da tabela medida; a vertical fica em `topo_vertical` / `base_vertical` |
| **sem** ela | profundidade já medida, apesar do título; a cota é "mesa − medida", errada em poço inclinado | mantém topo e base; a cota sai da trajetória (`cota_origem = "trajetoria"`), se o poço tiver uma e a diferença passar de 1 m |

Unidade que só está na tabela vertical (comum nas cronoestratigráficas): se outra unidade tem a mesma profundidade
vertical, vale a medida dela; senão, a trajetória do poço; sem trajetória, a interpolação entre as vizinhas que estão nas
duas tabelas (`referencia = "aproximada"`); fora desse intervalo, fica `"vertical"`, com aviso na ficha. A litologia
também se diz "verticalizada", mas é medida (a última base é a profundidade final). O leiaute novo escreve "Profundidades
MEDIDAS" e traz a cota própria: nada é recalculado.

A correção pela trajetória é feita na consulta (`agp.unidades_do_poco`, `agp.do_poco`), não gravada: baixar a trajetória
depois do AGP já basta. Quem consulta a tabela `agp_unidades` direto vê o que está no arquivo.

### Salinidade

O campo do AGP é em "mg/L de NaCl × 1000". Parte dos arquivos novos traz o valor já em mg/L (18150, 13200): o que
passaria da saturação do sal com o × 1000 (360 g/L) é lido como mg/L, e o que nem assim cabe não é usado. O número
original fica em `salinidade_arquivo`. No teste a cabo do leiaute antigo não há unidade escrita, e o SIAPP mostra o número
sem converter. No leiaute novo, a análise do laboratório vale mais que a do campo. A amostra pode ter filtrado da lama:
não é a salinidade da formação.

### Dicionário de códigos (do próprio AGP)

- **TIP**: L litoestratigrafia, D discordância, C cronoestratigrafia, E crono especial,
  S crono-sísmica, M marco, N nanofóssil, P palinologia, O ostracodes, F foraminífero,
  X estéril, T ambiente, G dinoflagelados.
- **Qualidade**: B bom, R regular, Q questionável, I inferido, X dado não revisto.
- **Nível** (letra antes do nome, só em TIP L): F formação, M membro, G grupo, S supergrupo,
  C camadas (ex.: `C PONTUB`, Camadas Ponta do Tubarão).
- **Leiaute novo**: o tipo vem da tabela; sequências estratigráficas recebem o tipo `Q`
  (código do SIAPP, não do AGP). Qualificadores depois do topo e da base (`D`, `N`, `K`, `R`,
  `M`) são guardados como estão, em `desc_topo` / `desc_base`.

### Nome por extenso das siglas

`recursos/estratigrafia.json` (301 unidades na 2.0.0) separa dois casos, cada um com a fonte em `fontes`:

- **nome seguro**: a sigla foi vista em AGPs reais e o nome está publicado (Boletim de Geociências da Petrobras, na maioria).
  Aparece sozinho. `SOLEIR` e `DIQUE` entram por outra prova: a coluna de litologia dos poços dá diabásio em 98% da
  espessura marcada com elas. SPA são os sedimentos de praias e aluviões;
- **sugestão** (`"sugestao": true`): leitura do SIAPP. A sigla fica como está até a pessoa decidir na ficha da bacia. São os
  níveis numerados (`CSO-1` a `CSO-5`, `PDO-n`, `BIT.n`), as siglas que juntam duas unidades (`RPTPDO`, `BONPRE`), as que têm
  leitura provável sem publicação encontrada (`DOURAD`, `AFUA`) e formações do cadastro da ANP cuja sigla ainda não foi vista.

`motor/nomes.py` junta o dicionário às escolhas da pessoa (`nomes` na ficha da bacia, `motor/ficha_bacia.py`), que valem mais e
só para aquela bacia. Sigla fora do dicionário também ganha sugestão, se abreviar uma única formação que o cadastro da ANP dá
para a bacia. Ao abrir o projeto ou mudar a ficha, `agp.atualizar_nomes` passa os AGPs já lidos para os nomes, sem ler os
arquivos de novo; nome que deixou de valer volta a ser sigla.

**Conferência com arquivos reais (dezembro de 2026).** O REATE publica 24 bacias, todas em terra; Santos e Campos não estão
nele, e as siglas delas são só sugestão. Foram lidos os 2.738 AGPs de Potiguar, Sergipe, Alagoas e Tucano Sul e uma amostra das
outras 20 (até 260 por bacia). Linhas de unidade litoestratigráfica:

| Bacia | AGPs lidos | linhas | com nome seguro | com sugestão |
|---|---|---|---|---|
| Sergipe | 791 | 6.822 | 89,6% | 6,2% |
| Potiguar | 1.468 | 4.629 | 98,4% | 1,6% |
| Paraná | 120 | 3.851 | 97,2% | 2,5% |
| Amazonas | 213 | 3.327 | 100,0% | 0,0% |
| Alagoas | 369 | 2.248 | 83,7% | 13,7% |
| Espírito Santo | 260 | 1.890 | 95,8% | 4,2% |
| Recôncavo | 260 | 1.747 | 99,4% | 0,6% |
| Tucano Sul | 110 | 763 | 92,5% | 7,5% |
| Barreirinhas | 87 | 743 | 78,7% | 21,3% |
| Solimões | 235 | 532 | 100,0% | 0,0% |
| Parnaíba | 41 | 500 | 98,6% | 1,4% |
| Marajó | 19 | 97 | 59,8% | 40,2% |
| Acre - Madre de Dios | 11 | 75 | 92,0% | 8,0% |
| Tucano Central | 10 | 64 | 93,8% | 6,2% |
| São Luís | 18 | 54 | 98,1% | 1,9% |
| Pantanal | 13 | 12 | 100,0% | 0,0% |
| Tacutu | 2 | 9 | 100,0% | 0,0% |
| Bragança - Vizeu | 2 | 7 | 100,0% | 0,0% |
| São Francisco | 23 | 2 | 100,0% | 0,0% |
| **Total** | 4.063 | 27.372 | 94,1% | 4,6% |

Araripe, Jatobá, Parecis e Tucano Norte têm AGP, mas sem formações descritas; no São Francisco só 2 dos 23 têm, e apenas o
embasamento; no Rio do Peixe não há AGP com conteúdo. Nenhum código de unidade significou coisas diferentes em duas bacias.
Continuam sem sugestão: `FLHCAP` (Muribeca), `ARNPIL` e `SBASAL` (Coqueiro Seco), `BETUMI` (Maceió), `ALCLAG` e `BSTTLG` (Paraná).

Acrescentar uma unidade é editar o JSON (sigla, código, nome, nível, bacias, fonte).

## Onde aparece

- **Ficha do poço** (Mapa): parte *AGP: dados gerais do poço* com cabeçalho, tabela de
  unidades (topo, base, fonte; o mouse mostra qualidade e método), corridas com Rm/Rmf/BHT,
  testes com salinidade e o botão **Abrir o AGP** (abre a cópia local).
- **Leitor de AGP** (Documentos, 2.0.0): ver abaixo.
- **Avaliação de formação** (Perfis): as unidades com topo e base e as zonas-reservatório
  viram **intervalos candidatos** ("Do AGP: topos interpretados pela operadora"),
  desmarcados por padrão. O painel mostra Rm, Rmf, BHT e gradiente do AGP como
  **referência para escolher o Rw** — o SIAPP não converte.
- **Gráfico de perfis**: topos do AGP como linhas tracejadas verdes, com o nome no eixo de
  profundidade, e a trilha **Litol. (AGP)** com a litologia das amostras de calha
  (arenito amarelo, folhelho/argilito verde-acinzentado, carbonato azul, evaporito rosa,
  embasamento marrom, outras cinza).
- **Exportar CSV** do levantamento: também `<bacia>_topos.csv` com todas as unidades lidas.

## Leitor de AGP (2.0.0)

Tela em Documentos › **Leitor de AGP** (e botão **Ver no Leitor de AGP** na ficha do poço). `motor/leitor_agp.py` monta as
seções a partir do que o levantamento já gravou no banco; `ui/js/leitor_agp.js` só desenha. Cada linha de tabela leva:

| Campo | O que é |
|---|---|
| `origem` | selo de `motor/origem.py`: topo da operadora = Interpretado; medida estimada pelo desvio = Calculado, com aproximação |
| `extra` | segundo selo, quando só a cota foi refeita pela trajetória |
| `vem`, `como`, `usado` | tabela do AGP, conta ou critério, e telas do SIAPP que usam o valor |
| `linhas` | número e texto das linhas do arquivo em que o valor foi achado |

A linha do arquivo é procurada na cópia local (`agp/<bacia>/`) no momento da abertura, pelo valor e pela sigla. Sem a cópia, a
tela mostra os valores e avisa que não há o texto. Nos testes, o campo `SALINIDADE :` sozinho é o da lama de perfuração e não é
mostrado como salinidade da água. Conferido em 58 AGPs originais das quatro bacias: toda linha das tabelas achou a sua no arquivo.

## Limites

- **Temperaturas em °F** e profundidades em metros, como no AGP. Não há conversão.
- Os topos são a **interpretação registrada pela operadora** (fonte e data na tabela), não
  uma verdade: a qualidade X ("dado não revisto") é comum em poços antigos.
- A profundidade do AGP é a do sondador; o perfil pode ter deslocamento de alguns metros.
- Leiaute de largura fixa: o antigo foi conferido em 40 AGPs reais (Potiguar, Alagoas e
  Sergipe; 194 linhas de unidade) e, na 0.14.1, em mais 51 da Potiguar comparando com a
  0.14.0 linha a linha; o novo, nos 72 da Categoria 1 da Potiguar (todas as 1.114 linhas de
  unidade lidas). Um leiaute novo pode deixar uma seção vazia — a cópia
  local fica sempre disponível para conferir.
- A leitura das seções da 2.0.0 (testemunhos, testes, teste a cabo, unidades medidas) foi conferida em 58 AGPs originais
  das quatro bacias (48 antigos e 10 novos).
- Avaliações e intervalos já gravados com o topo antigo não mudam sozinhos: refaça os de poços direcionais.
