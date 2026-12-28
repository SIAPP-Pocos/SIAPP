# Produção da ANP, camadas geográficas e viabilidade de injeção (0.24–0.26)

Dados públicos de **fora do REATE** para comparar a distância de um campo à infraestrutura com
o espaço que a produção liberou no reservatório — a viabilidade de injetar CO₂, H₂… (0.24 baixa
e guarda; 0.25 mede distâncias e depleção; 0.26 calcula custo ÷ capacidade).

Código: `motor/producao.py`, `motor/camadas.py`, `motor/viabilidade.py`, `motor/economia.py`,
`ponte/externos.py`, `ui/js/externos.js`, `ui/js/viabilidade.js`.

## Produção do campo (aba Bloco 3D)

| Fonte (ANP, dados abertos) | O que vem | Período | Formato |
|---|---|---|---|
| Produção por poço — "Produção de Petróleo e Gás Natural Nacional" | óleo, condensado, gás associado e não associado, água; injeção de água (recuperação e descarte), gás, CO₂, N₂, vapor, polímeros — por poço e mês | 1941 até ~2 meses atrás (terra e mar em arquivos separados) | CSV nacional por ano, semestre ou trimestre (2–7 MB) |
| Produção por zona | o mesmo por **zona produtora** (o reservatório, ex. `AÇU0250 FSP-2`) | 10/2014 em diante | CSV nacional mensal (~2 MB) no ano corrente e um ZIP por ano nos anteriores, em m³/d |
| Ficha dos campos e vértices | operador, ambiente, situação, início da produção; **polígono** da área do campo | atual | CSV |
| Sumário executivo do Plano de Desenvolvimento | **volume in place** e **produção acumulada** numa data (do BAR), poços perfurados/produtores/injetores, área, reservatórios, mecanismo de produção | o PD mais recente | PDF de 1–3 páginas |

### De onde os arquivos vêm (2.0)

`motor/copia_anp.py` (`CopiaANP`) lê a cópia mensal publicada pelo repositório Comunidade na etiqueta `dados-anp`: um
`indice.json` e um `.csv.gz` por ano (terra e mar juntos), com o SHA-256 de cada arquivo. O formato é descrito em
`docs/dados-anp.md` daquele repositório. Os valores são os da ANP; a fonte a citar é a ANP.

- `indice(horas)` baixa o índice (ou usa o guardado há menos de `horas`); `arquivos("poco" | "zona", de, até)` lista um item
  por ano; `bytes(item)` devolve o CSV aberto. O arquivo é conferido com o SHA-256 ao baixar e ao ler, e fica em
  `Acervo comum\fontes\anp\comunidade\`; a versão anterior do mesmo ano é apagada.
- `producao.baixar` pede primeiro a cópia. O ano que ela não tem ou cujo arquivo não confere vem da ANP. Se a cópia tem mais
  de 90 dias, o ano corrente e o anterior vêm da ANP. A ficha, o polígono e o sumário do PD vêm sempre da ANP; se ela não
  responder, viram aviso e a produção segue (desde que o campo exista no cadastro ou já esteja no projeto).
- Num arquivo da cópia, os meses que ele cobre são **trocados** no campo: some a linha que a ANP tirou.
- `campos_anp.dados` guarda de onde veio cada ano: `copia` (começo do SHA-256) ou `anp_em` (data do download na ANP).

**Atualização automática** (`ponte/bases.py`, API `bases_conferir`): pouco depois de abrir o projeto e a cada 6 horas com o
SIAPP aberto; o índice só é baixado uma vez por dia. `publico_comum.cadastro_pendente` e `producao.pendencias` comparam o
índice com o que o projeto tem, e `producao.atualizar_campos` traz só os anos que mudaram, lendo cada arquivo uma vez para
todos os campos. Só entram os campos e os anos já baixados; quem baixou até o ano corrente ganha os anos novos. O que foi
baixado direto da ANP, ou importado de um arquivo, depois da data da cópia não volta para trás. Campo baixado antes da 2.0
não tem a origem anotada e é trazido de novo uma vez. Um clique em baixar passa na frente. O arquivo que falhar continua
pendente. Preferência: `bases_automaticas`.

A produção de **todos** os campos, usada em Viabilidade › Comparar campos, vem dos mesmos arquivos e está descrita em
`docs/viabilidade.md`. A atualização automática também a mantém em dia, para quem já a baixou.

### Direto da ANP (reserva)

- o SIAPP lê a página de dados abertos e pega os arquivos que cobrem o período pedido (não
  há lista fixa de nomes: a ANP muda o padrão — `producao-terra-2015-2sem.csv`,
  `producao_por_poco_terra_2026_2_trim.csv`…);
- cada arquivo é **nacional**: o SIAPP baixa, fica só com as linhas do campo (pelo nome sem
  acento: GUAMARÉ = Guamaré) e guarda uma **cópia compactada** em
  `Acervo comum\fontes\anp\producao\` — o próximo campo, de qualquer projeto, não baixa de novo (até a 1.8 a cópia
  ficava em `fontes\anp\producao\` do projeto; ela passa para o acervo comum quando é usada);
- a ANP corrige dados mantendo o nome do arquivo: ao baixar um campo, o SIAPP pergunta se a cópia mudou (1 dia depois da
  última conferência para arquivos deste ano e do anterior, 30 dias para os outros) por ETag, Last-Modified ou tamanho, e só
  baixa de novo o que mudou. Ao lado de cada cópia fica um `.json` com essas informações;
- a ANP muda de formato de um arquivo para outro. O SIAPP lê a linha inteira entre aspas (terra no 1º trimestre de 2018,
  mar de 2019 a 2021), o mês por extenso (`nov/2025`, terra no 4º trimestre de 2025) e o ZIP anual da produção por zona.
  Se mais de 1% das linhas de um arquivo não puder ser lido, ele vira aviso e entra em `faltaram`;
- se um arquivo falha, o campo guarda a lista `faltaram`, e a data do download não muda;
- unidades gravadas: óleo, condensado e água em **m³**; gás em **mil m³** (o "Mm³" da ANP);
  vapor em t. A produção por zona vem em vazão média (m³/d) e é gravada como volume do mês
  (× dias do mês);
- tabelas `producao_poco`, `producao_zona` e `campos_anp` no `projeto.sqlite` (migração 7);
  o poço também é gravado pelo id canônico do SIAPP (`poco_id`), para cruzar com o bloco;
- **CSV** exporta as duas tabelas para `exportacoes\producao\`.

Período: último ano, 5 anos (padrão, ~20 MB na primeira vez), 10 anos ou todo o histórico
(desde o início do campo; até ~100 MB numa primeira vez, porque cada arquivo é do país inteiro).

> A consulta nova da ANP (CDP, 2024 em diante) pede captcha: o SIAPP não a usa. A série
> nacional por poço já cobre até o trimestre mais recente.

O quadro mostra o que foi guardado, sem contas: soma do período por fluido, o último mês
publicado (poços produzindo e injetando), as zonas e os números do PD (in place, acumulada,
poços, reservatórios).

## Produção na ficha do poço (0.34)

A ficha do poço (aba Mapa) mostra a produção dele com o que já foi baixado do campo: período,
primeiro e último mês produzindo, acumulados de óleo, gás (associado + não associado), água e
condensado, injeção acumulada (se for injetor), o último mês e as zonas, com uma linha mensal
de cada fluido. Os números são os da ANP somados por mês (as instalações de um mesmo mês se
somam), sem outra conta (`motor/producao.py:do_poco`). Se o campo ainda não foi baixado, a
ficha diz isso e leva a Dados › Produção da ANP já no campo; se foi baixado e o poço não
aparece, é porque não produziu no período baixado.

## Um campo, um clique

Em **Poços do bloco**, com "os poços de um campo": escolher o campo já traz os poços, e
**Montar este campo** traz os poços, põe a escala de reservatório e o título ("Campo de
Guamaré") e monta o bloco. O campo da produção acompanha o campo do bloco.

## Camadas geográficas (aba Mapa)

| Fonte | Camadas | Observação |
|---|---|---|
| **EPE** — WebMap (serviço ArcGIS) | gasodutos de transporte (diâmetro, pressão, transportadora), dutos de escoamento da produção (relação de dutos da ANP: diâmetro, fluido, origem e destino), gasodutos de distribuição, UPGNs, estações de compressão, city gates, terminais de GNL, termelétricas fósseis | a melhor fonte para a distância ao gasoduto; baixada em páginas de 1.000 feições |
| **EPE** — mapa de projetos de hidrogênio (0.24.1) | **unidades e projetos de hidrogênio verde e amônia**: nome, capacidade (t/ano), finalidade, estágio (piloto, P&D, MoU, pré-contrato), local, investimento (R$ milhões) | o SIAPP pega a edição mais recente do serviço `SEE/H2_PROJETOS_AAAAMM` (out/2024: 31 registros, 2 sem coordenadas na fonte). É a fonte que a própria página de hidrogênio da ANP indica. São sobretudo **projetos** — as unidades em operação ainda são pilotos (EDP em Pecém, Unifei, USP) |
| **ANP** — dados georreferenciados | campos de produção, blocos exploratórios sob contrato | shapefiles pequenos (0,3–0,5 MB) |
| **IBGE** — BC250 (versão mais recente) | dutos, termelétricas, linhas de transmissão, subestações, portos, cidades, estados, ferrovias, rodovias | o zip nacional tem ~800 MB: o SIAPP lê o índice e baixa **só** as camadas marcadas (HTTP Range). Os dutos do IBGE são poucos (111 trechos, sem o Nordestão nem o Gasfor) |

| **IBGE** — BDiA, geologia 1:250.000 (WFS `CREN:brasil_geol_falha`, 2.2) | falhas do país: tipo, traçado (definida ou inferida, encoberta ou não), sentido, mergulho | 72.252 linhas (em 28/12/2026), ~37 MB guardados |
| **SGB** — `geologia/Estruturas_GIS_Brasil_2004` (ArcGIS, 1:1.000.000, 2.2) | só as estruturas cujo tipo começa com "Falha", inclusive "falha ou fratura" e as interpretadas pela geofísica | 20.936 linhas, ~10 MB |
| **SGB** — `geofisica/gravimetria` e `geofisica/aerogeofisica` (ArcGIS, 2.2) | estações com anomalia Bouguer e ar livre (densidade 2,67 g/cm³, diz a fonte); contorno dos levantamentos aéreos | 20.407 estações e 395 projetos |
| **ANP** — programas exploratórios (shapefiles, 2.3) | onde há sísmica 2D (linhas), sísmica 3D (áreas) e levantamentos não sísmicos (áreas) | 2.349, 3.721 e 732 feições (em 28/12/2026); 93, 23 e 0,4 MB para baixar; 13, 2,4 e 0,4 MB guardados |

Cada camada vira `ambiente_teste\sig\<fonte>\<camada>.geojson` (SIRGAS 2000, EPSG 4674) e,
quando veio como shapefile, o shapefile original fica em `sig\<fonte>\<camada>\` (abre direto
no QGIS). `sig\camadas.json` registra a origem, a data, o número de feições e a caixa de cada uma.
O leitor de shapefile é do SIAPP (ponto, multiponto, linha e polígono com buracos; codificação
do `.cpg` ou do byte de idioma do `.dbf`) — sem GDAL.

**Falhas e geofísica (2.2).** O IBGE e o SGB entregam a mesma falha em pedaços: `juntar_linhas` une os que têm os mesmos atributos e
se encontram ponta com ponta, sem mover nenhum ponto; onde três ou mais se encontram, nenhum é unido. Os campos ganham nome
legível e os vazios saem. O SIAPP baixa direto do órgão, no computador de quem usa, e não redistribui: não achamos uma licença
escrita para essas camadas. Cite o órgão ao publicar.

- As duas fontes de falhas não são independentes: no Recôncavo e Tucano Sul, 83 das 105 falhas do IBGE com mais de 5 km têm 90% do
  traço a menos de 2 km de uma do SGB, com distância mediana de 0,09 km. Concordarem não confirma a posição.
- Não há falha pública sobre os campos marítimos de Campos, Santos e Espírito Santo. Dos campos com 8 poços ou mais no
  cadastro, têm ao menos uma falha com 3 poços de cada lado: Potiguar 9 de 60, Recôncavo 7 de 59, Parnaíba 5 de 9, Alagoas 1 de 6;
  nas outras bacias, nenhum.
- As faixas de cor da gravimetria têm o mesmo número de estações cada uma. Desde a 2.3, contam as estações à vista no mapa
  (ou o país inteiro, se a pessoa escolher ou se houver menos de 20 à vista). Cores de duas vistas diferentes não se comparam.
- **Magnetometria em cores (2.3).** `ui/js/magnetometria.js` mostra por cima do Mapa a camada 1 (`AM_Brasil.tif`) do serviço
  `Mapas_Tern_Mag_MIL1` do SGB, pedida por pedaço de tela. É uma figura em vermelho, verde e azul: o serviço não devolve os valores em nT
  nem a legenda, por isso o SIAPP não mostra número. O branco (sem levantamento na figura) vira transparente. Nada é guardado.
- O SGB publica também as falhas do rifte Potiguar (`p3m:vw_cprm_rn_estr_rift`), mas em 28/12/2026 aquele servidor não abria com
  certificado válido. Dá para baixar pelo navegador e importar.

### Onde existe sísmica (2.3)

- São os shapefiles "sísmica 2D", "sísmica 3D" e "não sísmico" da página de dados georreferenciados da ANP. Trazem o traçado ou o
  contorno, não a sísmica. Muitas áreas 3D se sobrepõem: cada reprocessamento é uma feição.
- O 2D vem em zip dividido (`.z01`, `.z02`, `.zip`). O SIAPP baixa primeiro o `.zip`, que é a última parte e diz quantas existem, e junta
  tudo na memória (`juntar_zip`), conferindo o CRC de cada arquivo.
- **O traço é simplificado** (Douglas-Peucker, `_simplificar`): saem os vértices a menos de 0,0003 grau (uns 33 m) do traço que fica. O 2D
  cai de 7,2 milhões para 564 mil vértices. Serve para saber onde há dado, não para medir. O shapefile original não é guardado.
- Ficam o nome do levantamento, a situação dos dados (`dados`: Público ou Confidencial), a tecnologia, a categoria, o processamento, a
  empresa, a operadora, o início, o término, a data de publicação e o campo. "Não informado" e a data 01/01/1970, que a ANP usa no lugar da
  que falta, ficam vazios.
- Parte dos textos chega com o acento gravado duas vezes: o SIAPP conserta. Onde a letra já se perdeu na fonte, aparece "?" (`CAMA?ARI`).

## Suas camadas: Google Earth, shapefile e GeoJSON (2.0)

**Importar arquivo seu…** (aba Mapa › Camadas no mapa, ou Acervo › Camadas geográficas) guarda um
arquivo seu como camada em `sig\minhas\minha_<nome do arquivo>.geojson`, com `fonte: "Minhas"` no `sig\camadas.json`.
Aceita:

- **KML** e **KMZ** do Google Earth (do KMZ, o `doc.kml` ou o primeiro `.kml`). O leitor é do SIAPP: `Point`,
  `LineString`, `LinearRing`, `Polygon` (com buracos) e `MultiGeometry` (vira uma feição por parte, com os mesmos
  dados). De cada `Placemark` ficam o `name` (`nome`), as pastas (`pasta`, "Poços / Norte"), a `description` curta e
  sem HTML (`descricao`) e o `ExtendedData` (`Data` e `SimpleData`). A cor e a espessura vêm do `Style` do próprio
  Placemark ou do `styleUrl` (com `StyleMap`, o estilo "normal"), em `_estilo` (`linha`, `preench`, `icone`, `peso`).
  Arquivos com `DOCTYPE`/`ENTITY` são recusados (KML não usa); o arquivo pode ter até 300 MB.
- **Shapefile** (`.shp` com `.dbf`, `.prj` e `.cpg` ao lado, ou `.zip` com um shapefile só) e **GeoJSON**. Sem `.dbf`, entram
  só os desenhos.

**Coordenadas** (`motor/utm.py`): o `.prj` (ou o `crs` do GeoJSON) diz o sistema. Graus entram direto; transversa de Mercator
em metros é convertida pelas séries de Krüger. Datum SIRGAS 2000 e WGS 84 são tratados como iguais; SAD 69 é deslocado para
SIRGAS 2000 pelos parâmetros oficiais do IBGE (translação geocêntrica). Outro datum ou projeção é recusado, com o caminho
pelo QGIS. Em metros sem `.prj`, a tela pede o sistema e o fuso (`ErroSistema`).

A importação tem dois passos: `camadas_ler_minha` lê o arquivo e devolve a prévia, sem gravar; `camadas_importar_minha` grava
com as escolhas. No `sig\camadas.json`, a camada guarda `nome`, `tema` (dutos, areas, locacoes, acessos, geologia, outro),
`cor`, `coluna_nome`, `restrito`, `viabilidade` e `coordenadas`. `camadas_editar_minha` muda essas escolhas sem mexer nos dados.
Importar de novo um arquivo de mesmo nome troca a camada e propõe as escolhas de antes.

- **Viabilidade**: tema dutos com `viabilidade` ligada entra em `viabilidade.alvos`, com o rótulo "<nome> (arquivo seu)".
- **Dado restrito** (ligado por padrão): a imagem do mapa pergunta se inclui; a cópia de segurança só leva se a pessoa marcar
  (`copia.salvar(..., sem_restritos=True)` tira a camada, o shapefile original, o registro e as marcações copiadas dela).
  Exportações já feitas vão na cópia do jeito que estão.
- Nenhuma camada sua vai para o acervo comum nem para a Comunidade, restrita ou não, e elas não contam no menu "Atualizar
  bases". **Remover** apaga os arquivos e o registro.

No mapa, cada feição usa a cor do KML; sem ela, a cor da camada. O nome vem da coluna escolhida (camadas importadas antes
dessa escolha: `nome`, `name`, `NOME`, `poco` ou `id`): nas linhas e polígonos, ao passar o mouse; nos pontos, escrito ao
lado, de perto (mesma regra dos nomes dos poços, abaixo). A camada é enquadrada ao ser ligada.

## Marcações do usuário (2.0)

Aba Poços › Minhas marcações (`motor/marcacoes.py`, `ponte/marcacoes.py`, `ui/js/marcacoes.js`). Pontos, linhas e áreas ficam em
`sig\marcacoes.geojson` (graus, SIRGAS 2000), regravado a cada mudança; o QGIS abre direto. Um arquivo que não dá para ler
nunca é regravado. Limites: 5.000 marcações, 20.000 pontos por desenho; até 200 cantos dá para arrastar no mapa.

- **Medidas**: não são guardadas, saem da geometria. Comprimento: soma dos trechos retos, cada um numa transversa de Mercator
  centrada nele (GRS 80). Área: contorno plano numa transversa de Mercator centrada na área, menos os buracos. Conferidas
  com o `pyproj` (geodésicas) nos testes.
- **Poços**: o mais perto do ponto e os que ficam dentro da área, de todo o cadastro (os filtros do mapa não contam).
- **Copiar de uma camada**: cada parte vira uma marcação (até 20). A cópia de camada restrita leva `restrito`: fica fora da
  exportação, da imagem e da cópia de segurança se a pessoa não disser o contrário.
- **Exportar** (`exportacoes\mapas\marcacoes_*`): KML, shapefile (`.zip` com pontos, linhas e áreas separados; notas cortadas
  em 254 bytes, limite do formato), GeoJSON e CSV (`;` e vírgula decimal).
- **Desfazer**: na memória da janela, até 100 passos.

## Imagem do mapa e poços para o Google Earth (2.0)

**Salvar imagem do mapa** (aba Mapa › Imagem do mapa) não tira foto da tela: redesenha num canvas o que está à vista,
na escala escolhida (1× ou 2× a tela). No 2×, o fundo vem do zoom seguinte do servidor de mapas (OpenStreetMap ou Esri
World Imagery, o que estiver ligado), então fica nítido, não ampliado. Por cima vêm, nesta ordem, as camadas ligadas,
os poços (com a cor e o tamanho da tela), os destaques, a linha da seção e os nomes. O norte, a barra de escala (medida
no centro da imagem, que na Mercator muda com a latitude) e as marcas de latitude/longitude na borda (passo de 1′ a
10°, escolhido para dar ~4 marcas) são desenhados pelo SIAPP. A legenda mostra só as classes de cor com algum poço na
imagem e as camadas ligadas; a nota de rodapé dá as fontes, a versão do SIAPP e a data. Pedaço do fundo que não
carrega (sem internet) fica cinza e o aviso conta quantos faltaram; se o servidor não liberar o uso da imagem, o fundo
sai inteiro em cinza. O PNG vai para `exportacoes\mapas\<título>_<data-hora>.png` (até 60 MB; a ponte confere que é PNG).

**Exportar os poços à vista para o Google Earth** grava `exportacoes\mapas\<título>_<data-hora>.kml` com um
`Placemark` por poço dentro da tela (até 20 mil): nome, cor do mapa (estilo por cor), e `ExtendedData` com campo,
situação e a classe da legenda. O próprio leitor de KML do SIAPP lê esse arquivo de volta.

## Nomes dos poços no mapa (2.0)

**Nomes dos poços no mapa** (embaixo de Cor dos poços) escreve o nome de cada poço visível ao lado do marcador. Para o
mapa não travar com o cadastro inteiro (~30 mil poços), os nomes só aparecem a partir do zoom 12 e com até 600 nomes na
área (poços e pontos das suas camadas somados); são redesenhados a cada movimento do mapa, só para a área à vista. Os
poços destacados já têm o nome e não se repetem. A escolha fica nas preferências (`nomes_pocos`).

## No mapa e diante de um campo (0.25)

- **Mostrar no mapa**: as camadas baixadas ligam e desligam no mapa (cor por tipo; clique
  para os atributos).
- **Um campo**: escolha o campo e **Calcular a viabilidade** (tela descrita em `docs/viabilidade.md`). O polígono é o da ANP
  (vértices guardados ao baixar a produção); sem ele, o da camada "Campos de produção"; sem
  ela, o contorno convexo dos poços do cadastro — o quadro diz qual. Para cada camada
  baixada, a feição mais próxima, a distância e os atributos que importam (diâmetro e
  transportadora do gasoduto, capacidade da UPGN, estágio do projeto de H₂, combustível da
  termelétrica). "No campo" = a feição toca ou atravessa o polígono.
- Como mede: projeção azimutal equidistante centrada no campo (exata para distâncias a partir
  do centro) para achar o par de pontos mais próximo; a distância informada é a geodésica
  (haversine, esfera de 6.371 km) entre esses dois pontos.
- **Depleção**: óleo e gás produzidos ÷ in place pelo sumário do PD (data do BAR). Se a
  produção mensal baixada começa no mês seguinte à data do PD, soma o que veio depois e
  mostra a fração atualizada como **estimativa** (o in place é o do PD; não se recalcula).
  Com um buraco na série, não soma.

Guamaré, com os dados reais (camadas da EPE e da ANP, vértices e PD 2023): o Gasfor
(Guamaré–Pecém, 12") e dutos de escoamento atravessam o campo, a UPGN da 3R Potiguar fica a
2,7 km, o city gate e a termelétrica Vale do Açu a 43 km; óleo produzido 10,1% do in place,
gás 42,2% (BAR/2021).

## Viabilidade econômica (0.26)

Depois de medir as distâncias, o quadro **Viabilidade econômica** dá, para cada infraestrutura
medida, o custo do duto até ela e o indicador do PIBIC: **investimento no duto ÷ capacidade de
injeção do campo**. Menor = mais viável. Código: `motor/economia.py`.

**Custo do duto** = distância × fator de traçado × custo por km, com custo por km = (R$ por
polegada·km) × diâmetro × fator do fluido.

| Referência (EPE, Plano Indicativo de Gasodutos) | Projeto | R$ mil por pol·km |
|---|---|---|
| PIG 2024 (padrão), data-base jun/2024 | Porto Murtinho–Campo Grande: 392 km, 32″, R$ 6.119 mi | 488 |
| PIG 2022 | Brasil Central (São Carlos–Brasília): 893 km, 18–20″, R$ 11.152 mi (contado a 18″) | 694 |
| PIG 2019, jun/2019, relevo plano | Uruguaiana–Triunfo: 594 km, 24″, R$ 4.634 mi | 325 |
| PIG 2019, jun/2019, Serra do Mar | Siderópolis–Porto Alegre: 249 km, 16″, R$ 1.819 mi | 457 |

- Conta do SIAPP: CAPEX total ÷ (extensão × diâmetro). A EPE estima com precisão de −20/−50% a
  +30/+100% (classe conceitual, AACEI). Entre 2019 e 2022 os custos subiram 52–61%. Gasodutos curtos
  ficam mais caros por km (ramais de terminais de GNL chegaram a ~US$ 140 mil/pol·km).
- Literatura brasileira (GESEL/UFRJ, 2020): US$ 50 a 150 mil por pol·km, conforme o terreno.
- **Fator do fluido**: CO₂ ×1,20 — em fase densa o duto trabalha a ~150 bar contra ~100 do gás e
  pede ~50% mais aço; a tubulação é ~45% do CAPEX no PIG 2024 (estimativa do SIAPP). H₂ ×1,05 —
  aço ~10% mais caro, +1,4 a 4,6% por pol·milha (EPRI, 2023).
- **Fator de traçado**: 1 = a distância em linha reta (como no PIBIC); um traçado real costuma ser
  10–30% mais longo.
- O modelo é linear no diâmetro: para dutos finos (< 6″) tende a subestimar.

**Capacidade de injeção** — três níveis, do que funciona para todo campo ao mais específico:

| Método | Espaço | Precisa de | Indicador |
|---|---|---|---|
| Simples (PIBIC) | volume produzido em m³ de óleo equivalente: óleo + condensado + gás ÷ 1.000 | só a produção | R$/m³ oe |
| Espaço poroso | Np·Bo + (Gp − Np·Rs)·Bg + Wp − Wi − Gi·Bg (m³ de reservatório) | Bo e/ou Bg; Rs opcional | R$/m³ res |
| Pela molécula | espaço poroso × ρ(P, T) × eficiência (× (1 − colchão) para H₂ e CH₄) | o anterior + P e T (ou a profundidade) | R$/t, R$/MWh (H₂) |

- **Produção acumulada**: a série mensal da ANP quando cobre todo o histórico sem meses
  faltando (só aí entram água produzida e fluidos injetados); senão a acumulada do sumário do PD,
  somando a produção mensal que vem logo depois; senão o período baixado, com aviso de que
  subestima.
- Sem Rs, todo o gás produzido conta como gás livre (superestima num campo de óleo). Sem influxo
  de aquífero: com aquífero ativo, o espaço real é menor. É o método "baseado na produção" de
  Bachu et al. (CSLF, 2007) para capacidade de CO₂ em campos depletados.
- **Densidade**: Peng-Robinson com translação de volume (Peneloux). Contra as equações de
  referência (NIST/CoolProp): CO₂ dentro de ~7% (o pior perto do ponto crítico, 100 bar e 40 °C),
  H₂ e CH₄ dentro de ~4%. P e T: informados, ou hidrostática (0,1 bar/m) e 25 °C + 30 °C/km sobre a
  profundidade — a informada ou a mediana da profundidade final dos poços do campo.
- **Eficiência** (padrão 1 = teórica) e **gás de colchão** (padrão 0,5, usual em armazenamento
  de gás em campo depletado) ficam para o usuário calibrar.
- Guamaré (PD 2023, BAR/2021): 1,65 milhão de m³ oe produzidos. Com valores de exemplo (Bo 1,1,
  Bg 0,012, Rs 30, 80 bar e 35 °C): 4,06 milhões de m³ de reservatório e 1,68 Mt de CO₂.

É triagem para comparar campos e rotas: pressão e injetividade só a simulação responde.

## Bo, Rs e Bg por correlação (0.28)

Quando Bo, Rs ou Bg não são informados, o SIAPP os estima nas condições do reservatório (P e T
informados ou pela profundidade), a menos que "Estimar o que faltar" esteja em "não":

| Grandeza | Correlação | Pede | Faixa original |
|---|---|---|---|
| Rs (scf/STB → m³/m³) | Standing (1947): `gg · ((Ppsia/18,2 + 1,4) · 10^(0,0125·API − 0,00091·TF))^1,2048` | API, densidade do gás, P, T | 16,5–63,8 °API; 100–258 °F |
| Bo | Standing (1947): `0,9759 + 0,00012 · (Rs_scf·(gg/go)^0,5 + 1,25·TF)^1,2` | o mesmo | idem |
| Tpc, Ppc | Sutton (1985), pela densidade do gás | densidade do gás | gás natural |
| Z | Papay (1968): `1 − 3,52·Ppr/10^(0,9813·Tpr) + 0,274·Ppr²/10^(0,8157·Tpr)` | Tpr, Ppr | Tpr 1,2–3; Ppr até ~8 |
| Bg | `Z·(T + 273,15)/P · Pp/(Tp + 273,15)` (condição padrão da ANP) | Z, P, T | — |

- Rs é o da pressão de bolha igual à pressão inicial (óleo saturado); sem o API, Rs fica 0 (todo o
  gás conta como livre) e Bo fica faltando.
- A densidade do gás, quando não informada, é a constante `gg_padrao` = 0,65.
- Cada correlação é uma equação da lista (pode ser trocada) e aparece na memória com as conversões
  de unidade; caso fora da faixa original gera aviso.

## API e densidade do gás nas pastas de poço (0.29)

As correlações pedem o grau API do óleo e a densidade relativa do gás. O SIAPP procura esses
números nos documentos dos poços do campo (pastas de poço do REATE já baixadas e com texto):

| Nível | O que é | Como entra na viabilidade |
|---|---|---|
| Digitado | o valor no campo Grau API / Densidade do gás | "informado pelo usuário" |
| Dado transcrito | tipo **Propriedade de fluido**: caixa desenhada na página, número conferido | mediana; fonte com poço, documento e página |
| Leitura automática | o texto da página traz "28,5 °API", "Grau API: 30", "densidade do gás 0,70"… | mediana, com aviso: o OCR erra números — confira e confirme ou descarte |
| Página que cita | "API", "DENS.(CNTP)", "análise do óleo/gás", "cromatografia", "PVT" sem número legível | lista para abrir e transcrever |

- Leitura: texto sem acento; padrões para "N °API", "grau/densidade API: N", "API = N", "API
  gravity N", "densidade (relativa) do gás (ar = 1): 0,NN", "gravidade específica do gás",
  "gas specific gravity". Recusa especificação de tubo ("API 5CT", "API 5L"), frações de
  polegada ("5 1/2 API") e valores fora da faixa (API 5–70; densidade 0,55–1,8).
- Poços do campo: os do cadastro com aquele campo; o nome da pasta do REATE é casado pelo nome
  canônico (7GMR_0013__RN = 7-GMR-13-RN).
- Leituras descartadas ficam guardadas no campo.
- Nas pastas do Potiguar, os formulários de análise de óleo e de teste de formação costumam ter
  o valor manuscrito: o OCR acha a página ("análise do óleo produzido"), mas não o número — por
  isso a lista de páginas para transcrever.

## Blocos e campos × infraestrutura (0.28)

O estudo do PIBIC em lote: para **cada** bloco exploratório (ou campo de produção) da camada da
ANP, a distância até a feição mais próxima da camada escolhida e o custo do duto até ela.

- Distância: a mesma do campo (pontos mais próximos na projeção azimutal centrada na área;
  geodésica entre eles; 0 quando a feição toca ou atravessa a área). Os anéis internos (buracos)
  dos polígonos não são considerados.
- Custo: `L = dist × f_tracado` e `custo = L × custo_km`, com o custo por km e os parâmetros do
  quadro da viabilidade (ou os padrões, se ele ainda não foi aberto).
- Desempenho: busca por caixa que se expande e poda dos segmentos pelo limite inferior
  (distância a um extremo − comprimento do segmento); os 274 blocos contra o gasoduto em ~8 s.
- Saídas: legenda por faixa, tabela das 40 mais próximas (com filtro), mapa colorido, CSV com
  todas as áreas e o JSON da medição em `execucoes\viabilidade\`.

## Auditoria: memória de cálculo, constantes e equações (0.27)

**Memória de cálculo.** Cada "Calcular a viabilidade" grava em `execucoes\viabilidade\` um
`AAAAMMDD-HHMMSS_<campo>.json` (tudo: parâmetros, entradas, passos, resultados) e um `.html`
legível, com:

1. **dados de entrada e de onde vieram** — símbolo, o que é, valor, unidade e fonte (arquivo da
   ANP e data do PD, camada e feição, "informado pelo usuário", "padrão — <fonte>" ou "alterada
   pelo usuário (padrão X)"); dado ausente aparece como tal ("indisponível — usado 0", "não
   informado");
2. **passo a passo** — para cada equação: o texto da fórmula, a fórmula com os números
   substituídos e o resultado com unidade; a equação de estado com cada valor intermediário;
3. **por infraestrutura** — comprimento, custo do duto e cada indicador, com a fonte da distância;
4. **diferenças em relação ao padrão** — equações e constantes alteradas.

Com o .html dá para refazer qualquer número à mão ou no Excel. O histórico do projeto
(`siapp.json`) registra cada execução, o arquivo da memória e o que foi alterado.

**Constantes** (quadro "Constantes"): cada uma com padrão, fonte e faixa aceita.

| Constante | Padrão | Fonte |
|---|---|---|
| gás por m³ de óleo equivalente | 1.000 m³/m³ | ANP |
| Bw | 1,0 | aproximação usual |
| pressão na superfície; condição padrão | 1,01325 bar; 1,01325 bar e 20 °C | 1 atm; ANP |
| PCI do H₂ | 33,33 kWh/kg | 120 MJ/kg |
| fator de custo CO₂ / H₂ / CH₄ | 1,20 / 1,05 / 1,00 | estimativa do SIAPP / EPRI 2023 / referência |
| Tc, Pc, ω, M, Z_RA de CO₂, H₂, CH₄ | — | NIST, DIPPR, Reid-Prausnitz-Poling |

**Equações** (quadro "Equações"): cada passo é uma fórmula em texto. O seletor traz o padrão, as
alternativas prontas e "a minha fórmula".

| Passo | Resultado | Padrão | Alternativas |
|---|---|---|---|
| Custo do duto por km | custo_km (R$/km) | `custo_pol_km * 1000 * D * f_fluido` | afim `(custo_fixo_km + custo_pol_km * D) * 1000 * f_fluido`; por km `custo_fixo_km * 1000 * f_fluido` |
| Comprimento | L (km) | `dist * f_tracado` | |
| Custo do duto | custo (R$) | `L * custo_km` | |
| Espaço simples (PIBIC) | oe (m³ oe) | `Np + Gp / gas_por_oe` | `Np`; `Np + Gp / gas_por_oe + max(0, Wp - Wi)` |
| Gás livre | Gl (m³) | `max(0, Gp - Np * Rs)` | |
| Espaço poroso | V (m³ res) | `Np * Bo + Gl * Bg + (Wp - Wi) * Bw - Gi * Bg` | `Np * Bo + Gl * Bg` |
| Pressão | P (bar) | `p_atm + grad_p * prof` | |
| Temperatura | T (°C) | `t_sup + grad_t * prof / 1000` | |
| Massa | m (t) | `V * rho * ef / 1000` | |
| Massa útil | m_util (t) | `m * (1 - colchao)` | |
| Volume padrão | Vp (m³) | `m_util * 1000 / rho_padrao` | |
| Energia (H₂) | E (MWh) | `m_util * pci_h2` | |
| Indicador | ind | `custo / capacidade` | |

- A fórmula do usuário pode usar qualquer símbolo já conhecido naquele passo (a lista "Símbolos"
  diz o que é cada um e a unidade), números, `+ − * / ^`, parênteses e `min, max, abs, sqrt, exp,
  ln, log10`. O leitor é próprio (árvore sintática com lista do que é permitido): não executa
  código, não acessa arquivos.
- Erros dizem onde: "Equação «Espaço poroso…»: variável desconhecida Zz" (com a lista do que está disponível quando o símbolo existe mas ainda não foi calculado naquele passo),
  divisão por zero com a conta substituída, escrita inválida.
- A unidade do resultado é a do passo: quem escreve a fórmula responde pela coerência das unidades.
- A equação de estado (Peng-Robinson + Peneloux) não é uma fórmula editável; dá para trocar as
  suas constantes ou informar a densidade diretamente.
- Equações, constantes e parâmetros ficam guardados no campo e voltam quando ele é medido de novo.

Unidades de conservação (ICMBio) e terras indígenas (FUNAI) não estão na BC250 2025;
podem entrar depois como restrição ambiental.

## Compartilhado entre os projetos (1.8)

`motor/publico_comum.py`. Cadastro da ANP, produção por campo e camadas geográficas são dados públicos, iguais em
qualquer projeto. Por isso, desde a 1.8, ficam também no **Acervo comum** do computador (o mesmo `acervo.sqlite` do
levantamento compartilhado, e a pasta `sig\` ao lado dele):

- **Ao importar ou baixar** (cadastro, produção de um campo, camada baixada ou importada), o projeto publica a sua
  cópia no comum, se ela for mais nova que a de lá. Uma falha aqui só vai para o registro: o projeto já tem os dados.
- **Ao abrir um projeto**, o SIAPP traz do comum o que for mais novo que o do projeto: o cadastro (pela data de
  importação; os poços que não vieram do cadastro ficam), a produção de cada campo (**mês a mês**: os meses que faltam
  entram; nos meses que os dois têm, vale o campo atualizado por último; nenhum mês é apagado por faltar no outro lado)
  e as camadas (pela data de download de cada uma). Depois publica no comum o que o projeto tem de mais novo. A barra
  de status diz o que veio.
- O projeto guarda sempre a própria cópia: apagar o Acervo comum não tira nada de nenhum projeto.

A ficha do poço baixa a produção do campo ali mesmo (últimos 5 anos, com as zonas): é a mesma chamada de Acervo ›
Produção da ANP com o período padrão.

## Data e aviso de cada base no Acervo

`publico_comum.situacao` (API `bases_situacao`) diz, para cada base, quando foi baixada e o estado: `nunca` (só o
cadastro, que o mapa exige), `opcional` (produção ou camadas nunca baixadas), `velha` (mais de
`DIAS_PARA_ATUALIZAR` = 90 dias) ou `ok`. Para a produção e as camadas vale a data da mais antiga. Os 90 dias são um
prazo do SIAPP para lembrar de atualizar, não um prazo de publicação da ANP. A produção também fica `velha` quando a
última atualização de algum campo não trouxe todos os arquivos (`incompletos`). A data aparece no alto da tela de cada base, e a opção
dela no Acervo ganha um ponto quando está `nunca` ou `velha`. O SIAPP relê as datas ao abrir o projeto e depois de cada download ou importação de base.

Desde a 2.0, o cadastro e a produção iguais à cópia da Comunidade ficam `ok`, com `conferido_em`, mesmo que tenham sido
baixados há mais de 90 dias (se a cópia e a conferência não tiverem passado desse prazo).
