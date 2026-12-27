# Documentos, OCR e correção de texto

_Como o SIAPP trata cada tipo de arquivo, com os testes em documentos reais e os limites do reconhecimento de texto._

> [!NOTE]
> **Para que serve esta nota**
> Plano de **o que o SIAPP faz com cada tipo de arquivo** do acervo REATE: como mostrar, o que extrair e onde aquilo é usado. O inventário dos tipos está em *SIAPP — Estrutura do Acervo REATE*.
>
> Princípio que vale para todos: **nada extraído automaticamente perde o vínculo com a origem.** Todo número ou texto extraído aponta para o arquivo e a página/profundidade de onde veio, para ser conferido. Ver regra 2 de *SIAPP — Decisões e Armadilhas*.

---

> Esquemas de ferramentas (0.17) usam o mesmo OCR com o modelo **inglês "fast"**
> (`eng.traineddata`, ~4 MB): ver [`ferramentas.md`](ferramentas.md).

## O OCR roda num processo à parte (0.59)

O Tesseract, chamado pelo PyMuPDF, não solta a trava global do Python enquanto lê uma página. Rodando numa linha de execução
do próprio app, ele parava a janela por segundos a cada página: o Windows mostrava "Não respondendo" (medido na revisão de
11/11: até 5,4 s parado). Desde a 0.59, a fila de documentos (`motor/documentos.py`, `FilaDocumentos`) manda cada
documento para um **processo trabalhador** (`motor/ocr_processo.py`):

- é o mesmo Python do app (no Windows, o `pythonw.exe` da `.venv`, sem console), criado na primeira tarefa e reaproveitado
  pela fila inteira; quando a fila esvazia, ele é encerrado e devolve a memória;
- o progresso (página k de n) volta por uma fila; o texto da página volta pronto e é gravado pelo app, como antes;
- **Cancelar** encerra o processo na hora, no meio da página; o próximo documento abre outro;
- um documento com erro não para a fila; se o processo morrer (falta de memória), o documento sai como erro;
- se o processo não puder ser criado, a fila lê na linha de execução, como antes (e registra no log). A variável de
  ambiente `SIAPP_OCR_THREAD=1` força esse modo antigo.

## Visão geral

| Tipo | O que é | Ver | Extrair | Usado em |
|---|---|---|---|---|
| **DLIS / LIS** — passada principal (`_raw`, `_P`) | Perfil digital | Visualizador de perfis (trilhas) | Curvas → Parquet padronizado | Petrofísica, seção, modelo 3D |
| **DLIS** — passada repetida (`_R`) | Perfil digital, trecho curto | Sobreposto à principal | Curvas | Controle de qualidade da curva |
| **DLIS** — testador de formação (`RFT`, `sft`, `rft`) | Pressões pontuais | Gráfico pressão × profundidade | Tabela de pontos | Gradiente de fluido, contatos, pressão de poros |
| **TIF** em `Perfis_digitais` | Quase sempre curvas digitais (DLIS ou LIS), não imagem: ver [acervo-reate.md](acervo-reate.md) | Visualizador de perfis (trilhas) | Curvas | Petrofísica, seção, modelo 3D |
| **TIF** ou **PDF** em `Gráfico de Perfil` | Imagem do perfil em papel | Visualizador de imagem com zoom | Cabeçalho via OCR (escalas, ferramentas, data) | Contexto; curva só com digitalização |
| **PDF** — Pasta do poço | Documento escaneado (relatórios antigos) | Visualizador de PDF | **OCR → texto pesquisável** | Busca, topos de formação, eventos de perfuração |
| **PDF** — Perfil composto | Perfil final consolidado | Visualizador de PDF | Texto (direto ou OCR) | Topos, litologia descrita |
| **PDF** — Esquema de ferramentas | Coluna de ferramentas da corrida | Visualizador de PDF | **Nome das ferramentas** | Identificar automaticamente o tipo de cada DLIS |
| **PDF** — Dados direcionais | Tabela de trajetória | Visualizador de PDF | Tabela MD × inclinação × azimute (OCR de tabela) | Trajetória 3D real do poço (TVD) |
| **PDF** — Geoquímica de fluido | Laudos | Visualizador de PDF | OCR → texto pesquisável | Busca |

> [!TIP]
> **Duas conexões que valem ouro**
> - **Esquema de ferramentas → tipo do DLIS.** O PDF da coluna de ferramentas tem o mesmo sufixo do DLIS (`tsc_raw.pdf` ↔ `raw.dlis`) e lista as ferramentas (AIT, RFT…). Ler esse texto permite **rotular cada DLIS automaticamente** e confirmar as hipóteses de sufixo, sem depender do nome.
> - **Dados direcionais → modelo 3D.** O SIAPP anterior tratava todo poço como vertical. Com a trajetória, os poços direcionais (`D` no nome, ex.: 7-PIR-174D-AL) entram com a posição real em profundidade.

---

## OCR — reconhecimento de texto nos documentos escaneados

### Viabilidade — testado em 15/10/2026

| Pergunta | Resposta |
|---|---|
| Precisa instalar programa no computador do usuário? | **Não.** O PyMuPDF traz o motor do Tesseract embutido; só precisa do arquivo de idioma (`por.traineddata`, alguns MB), que pode ir dentro da `SIAPP` |
| Funciona sem internet? | Sim, é 100% local |
| Velocidade | ~0,6 s por página no teste (página sintética); documentos reais escaneados devem levar mais |
| Dá a posição das palavras? | Sim — permite destacar o termo encontrado na imagem da página |
| Gera PDF pesquisável? | Sim — imagem original + camada de texto invisível (Ctrl+F funciona em qualquer leitor) |
| Licença | PyMuPDF é AGPL-3.0: compatível com distribuir o SIAPP com código aberto |

> [!WARNING]
> **Limites reais — declarar na tela e no artigo**
> - **Manuscrito:** o Tesseract praticamente não lê. Anotações à mão ficam de fora.
> - **Escaneamento ruim** (torto, manchado, baixa resolução, datilografia gasta): erros de caractere. Números são o ponto mais sensível — `8` ↔ `3`, `1` ↔ `l`, vírgula decimal perdida.
> - **Tabelas** saem como texto solto; reconstruir linhas e colunas exige trabalho extra.
> - O teste foi feito com página **sintética** e idioma inglês (o português não pôde ser baixado no ambiente de teste). Validar com uma pasta de poço real e `por` antes de prometer qualidade.

### Teste com documentos reais — 15/10/2026

| Documento | Natureza | Resultado |
|---|---|---|
| `3-BRSA-1151-RN_CDPE_1_Perfuracao.pdf` (geração nova, 2 pág.) | **Nasceu digital** (Crystal Reports) — texto embutido | Texto sai completo **sem OCR**. Porém fora de ordem: todos os rótulos primeiro, depois todos os valores → associar rótulo↔valor exige usar a **posição** das palavras na página |
| `7GMR_0013__RN_pasta_poco_pub.pdf` (geração antiga, 2002, 55 pág.) | **Só imagem escaneada** (~220 dpi), nenhum texto | Precisa OCR |

**Conteúdo da pasta antiga (7-GMR-13-RN):** formulários datilografados — descrição de amostras de calha (litologia a cada 9 m), dados de revestimento e cimentação, tampões, relatórios de completação, testes de formação com cartas de pressão, mapa de contorno estrutural — e muita anotação à mão.

**OCR na página 1 (descrição de amostras de calha):**

| Configuração | Título e palavras comuns | Linhas da tabela | Coluna de profundidade |
|---|---|---|---|
| OCR direto | legíveis | quebradas pelas linhas da grade | perdida no meio do ruído |
| Pré-tratamento (binarizar + apagar grade) + modo bloco | legíveis | **saem inteiras e em ordem** | **erra vários valores**: `09`→`5`, `27`→`37`, `72`→`79`, `81`→`gl`, `297`→`997` |

Outros erros típicos: `CRE`→`ORE`, `QTZ`→`QT2`/`QUZ`, nome do poço `7-GRM-13-RN`→`q@=GRMW13-RN`. Teste feito com idioma **inglês** (acentos perdidos: DESCRICAO); com `por` deve melhorar o texto, não os números.

> [!IMPORTANT]
> **Conclusão do teste**
> - **Busca e classificação de páginas: viável e útil.** Os títulos dos formulários e os termos-chave saem legíveis — dá para saber automaticamente que a página 1 é "Descrição de amostras de calha" e achar "cimento", "revestimento", "completação".
> - **Extração automática de números de tabela: NÃO confiável.** A profundidade — o campo mais importante — erra em várias linhas. Qualquer número vindo de OCR precisa de conferência humana.
> - **Leitura por IA com visão** (ex.: Claude via API) lê esse formulário corretamente, inclusive a tabela — testado lendo a imagem da página 1 nesta conversa. Custo: internet, chave de API, custo por página, e ainda pede conferência.

> [!TIP]
> **Valor científico inesperado**
> A **descrição de amostras de calha** é litologia observada a cada ~9 m. É o "gabarito" para validar a litologia que o SIAPP infere do GR (Vsh) — exatamente a validação que faltava no trabalho anterior.

> [!WARNING]
> **Metadado antigo ≠ nome atual**
> O formulário de 1983 do 7-GMR-13-RN (Campo de Guamaré, RN) diz **"Bacia: CEARÁ"**. Documentos antigos usam nomenclatura da época; nunca usar campo de documento antigo para sobrescrever o cadastro atual da ANP.

### Primeira execução real no SIAPP — 15/10/2026 (idioma português)

Processado no computador do Ruan com o SIAPP v0.5: CDPE (2 pág., texto embutido) + pasta do 7-GMR-13-RN (55 pág., OCR).

| Aspecto | Resultado |
|---|---|
| Download do idioma `por` | funcionou (8,2 MB, ~30 s) |
| Tempo de OCR | ~9,5 s por página (55 pág. em ~9 min) — ~2,4× mais lento que o modelo inglês do teste |
| Acentos | saem: RELATÓRIO GEOLÓGICO, TAMPÕES, COMPLETAÇÃO, CANHONEIO |
| Títulos de página | legíveis em ~40 das 55 páginas; ruído nas páginas de gráfico e manuscritas |
| **Profundidades da pág. 1** (18 valores conferidos na imagem) | **12 certas, 6 erradas** (`09`, `27`, `090`, `243`→`2435`, `252`→`212`, `288`→`268`) |
| Cabeçalho da pág. 1 | GUAMARE, CEARÁ, MARCELO certos; data `30.11.83`→`30.11.87`; poço `7-GRM-13-RN`→`T-GRMAA3-RN` |

**Busca no índice real:** descrição, calha, cimentação, completação, canhoneio, pressão (18 pág.), gradiente, revestimento, perfilagem, Guamaré, Jandaíra — todas encontram as páginas certas. **Falham** quando o OCR deforma a palavra: `Barreiras` (lido BARIGIRAS) e `amostra contaminada` (lido CONTLMINDAS) dão zero.

> [!WARNING]
> **O erro mais perigoso é o plausível**
> `288` → `268` e `30.11.83` → `30.11.87` são valores válidos e errados. Ninguém desconfia lendo só o texto. Confirma a regra: **número de OCR nunca entra em cálculo sem conferência na imagem.**

**Melhorias identificadas:**
1. **Busca tolerante a erro de OCR** — expandir cada termo para as palavras do índice a 1–2 letras de distância (`Barreiras` ↔ `BARIGIRAS`). Barato, alto impacto.
2. **Transcrição assistida (3d)** para as tabelas — o caminho para os números.
3. Esconder o "título provável" quando ele for ruído.

### Vocabulário, busca tolerante e correção pelo usuário — v0.6 (15/10/2026)

**Três camadas de texto por página**, nesta ordem de prioridade — o OCR original nunca é alterado:
1. Correções **do usuário** (clicou na palavra e corrigiu) — valem para todos os documentos
2. Correções **automáticas** pelo dicionário de domínio (`recursos/vocabulario_base.json` + palavras do usuário)
3. Texto **original** do OCR

O índice guarda o texto corrigido **e** o original: uma correção automática errada nunca impede de achar a página.

**Regras da correção automática** (auditadas nos 55 textos reais do 7-GMR-13-RN):

| Regra | Por quê |
|---|---|
| Só palavras feitas de letras, com 6+ letras | **número nunca é corrigido automaticamente** |
| 1 erro em palavras de 6–8 letras, 2 em 9+ | 2 erros em 8 letras trocava RELATIVA→ROTATIVA |
| Mesma inicial, sem empate entre candidatos | evita escolhas arbitrárias |
| **Não corrige flexão** (diferença só na terminação: -S, -IS, -ADO, -O/-A…) | a 1ª versão trocava AMOSTRAS→AMOSTRA, CANHONEADO→CANHONEIO, ESTÁTICO→ESTÁTICA |

Resultado da auditoria: **68 correções na 1ª versão → 33 na final, todas legítimas** (`cimonto`→cimento, `BARIGIRAS`→BARREIRAS, `CECULACÃO`→CIRCULAÇÃO, `Clmantação`→Cimentação…).

**Correção pelo usuário:** bloqueada para números e palavras de 1–2 letras — `87`→`83` trocaria todo "87" de todas as páginas. Números ficam para a transcrição assistida (página a página).

**Busca tolerante:** cada termo também procura palavras do índice com 1 letra de diferença (5–8 letras) ou 2 (9+). `amostras contaminadas`: busca exata 0 páginas → tolerante 1 (achou `contlmindas`).

### Texto arrumado, revisão e possíveis erros — v0.31 (27/10/2026)

O texto que o PyMuPDF devolve do PDF de OCR vem **um bloco do Tesseract por linha**: "Setor⏎de⏎Avaliação",
colunas de formulário lidas de cima para baixo. Mas cada palavra tem a sua caixa na página, e com elas
`motor/layout.py` remonta o texto como está no papel, sem refazer o OCR (milissegundos por página):

1. todas as palavras de uma linha do Tesseract têm **a mesma caixa vertical** — esse é o primeiro agrupamento
   (as caixas são mais altas que as letras e se sobrepõem entre linhas vizinhas, então sobreposição não basta);
2. pedaços na mesma altura e sem sobreposição horizontal viram a mesma linha;
3. espaço grande entre palavras vira separador de coluna (4 espaços);
4. palavra partida: peças coladas juntam sempre; com espaço pequeno, só se a palavra inteira for conhecida
   e alguma das peças não for;
5. espaço vertical acima do passo típico (quartil de baixo) abre parágrafo; linha de texto corrido que
   continua é emendada, e hífen de fim de linha some.

**Texto final** de cada página: revisão à mão (`paginas_revisadas`) > texto remontado > texto do OCR. É ele que
o índice guarda na coluna corrigida; a coluna `original` continua com o que o OCR leu.

**Dicionário**: lista de português do pyspellchecker (MIT), ~385 mil palavras com flexões, em
`recursos/palavras_pt.txt.gz` (1 MB; ~60 MB de memória quando carregado). Usado para juntar peças, para a
lista de possíveis erros (com o vocabulário técnico e as palavras que o acervo repete 3+ vezes) e para a
legibilidade da página. Nas pastas antigas, páginas manuscritas ou de gráfico dão 10–35% de palavras
conhecidas; formulários datilografados, 50–85%; PDFs com texto embutido, 90–100%. Descrições de amostra em
inglês (pastas dos anos 60) aparecem como possíveis erros: é só "Ensinar a palavra ao SIAPP".

### Documentos por tipo, cada um com a sua leitura (23/12/2026)

A aba Documentos separa a lista por tipo. Nenhum arquivo muda de lugar. Código: `motor/tipos_documento.py`.

**Como o tipo é decidido**, nesta ordem: a escolha do usuário (`texto/tipos_documento.json`), o **nome do arquivo** e a
**pasta do portal**, com tolerância a erro de digitação. O nome vem antes porque a pasta engana: nos levantamentos de
Potiguar, Sergipe, Alagoas e Tucano Sul, 1.311 dos 1.321 PDFs em "Dados direcionais" são pastas de poço escaneadas. O que
não é reconhecido fica em "Outros e não identificados". As regras foram conferidas nos nomes dos cerca de 36 mil PDFs e
imagens desses levantamentos; as outras bacias ainda não foram levantadas.

| Tipo | Leitura |
|---|---|
| Formulários da ANP | texto embutido (OCR só se faltar) |
| Pasta do poço | OCR em português |
| Esquema de ferramentas | leitor próprio, OCR em inglês ([ferramentas.md](ferramentas.md)); vale também na ficha e na aba Perfis |
| Perfil composto e gráfico | texto embutido; na folha comprida escaneada, OCR **só do cabeçalho** |
| Acompanhamento geológico, rocha e fluidos | texto embutido ou OCR; fotos e lâminas ficam só para ver |

**Folha comprida**: página com altura maior que 3× a largura. O OCR lê o topo, até 1,8× a largura: em 17 perfis compostos
e gráficos reais de cinco bacias, o cabeçalho com a legenda acaba antes disso. As curvas não viram texto útil. Uma folha
alta demais para o Tesseract (mais de 32 mil pontos a 300 dpi) antes dava erro; agora, em qualquer tipo, lê o cabeçalho.
Medido em três perfis compostos reais, dois deles altos demais: 27 a 31 s cada.

**Escolher o que ler**: **Reconhecer texto (OCR)…** abre uma janela com tudo o que ainda não tem texto, por tipo e com filtro;
nada vem marcado, e "Marcar todos" vale para o que o filtro mostra. **Ler os pendentes** põe na fila tudo o que falta no tipo e no
filtro da lista. As duas avisam antes quando são muitos ([interface.md](interface.md), "Avisos de primeira vez").

**Tempo estimado**: páginas × segundos por página. Com leituras feitas no projeto (5 páginas ou mais por OCR), usa a
mediana delas. Sem elas, mostra a faixa de 9 a 35 s por página, observada em pastas reais, e avisa que é aproximação.

### Como funcionaria no SIAPP

```
1. Detectar   O PDF já tem texto embutido?  → usa direto (instantâneo, sem erro de OCR)
                                  Não?      → é imagem: segue para OCR
2. Reconhecer OCR página por página, em segundo plano (mesma ideia da fila de downloads)
              Resultado guardado: texto + posição das palavras + confiança por página
3. Indexar    Índice de busca de texto completo (SQLite FTS5) com TODOS os documentos do projeto
4. Buscar     "cimentação", "perda de circulação", "topo Açu" → lista de poços/páginas,
              clique abre a página com o termo destacado na imagem original
```

Saídas na pasta de projeto:

```
ambiente_teste/
└── texto/<Bacia>/<poço>/<arquivo>.json   texto por página + posições + confiança + método (embutido|ocr)
└── texto/indice.sqlite                   busca em todos os documentos
```

### Extração de dados estruturados (fase seguinte)

Três níveis, do mais barato ao mais robusto — o resultado é sempre **candidato a conferir**, com link para a página:

1. **PDF nascido digital** (CDPE e similares): campos extraídos pela posição rótulo↔valor. Confiável.
2. **Transcrição assistida** de tabelas escaneadas: tela com a imagem da página ao lado do texto do OCR, editável; o usuário corrige e confirma. Local e gratuito; trabalho humano reduzido, não eliminado.
3. **IA com visão** (opcional, chave de API do usuário): preenche a transcrição automaticamente; o usuário só confere.

---

## Ordem sugerida de implementação

| Passo | Entrega | Por quê nessa ordem |
|---|---|---|
| 3b | **Abrir** qualquer arquivo baixado (PDF/TIF no visualizador do sistema) | Trivial; destrava o uso imediato |
| 3c | **OCR + busca** nos PDFs | Maior ganho de tempo manual; independente do resto |
| 4 | Mapa do catálogo (cadastro ANP) | Já previsto |
| 5 | **Leitura de DLIS/LIS** → Parquet + rótulo de tipo (principal/repetida/RFT) pelo conteúdo e pelo esquema de ferramentas | Base de toda a petrofísica |
| 6 | Visualizador de perfis + intervalo-alvo | Já previsto |
| — | Pressão × profundidade (RFT), trajetória direcional, digitalização de TIF | Depois do núcleo; digitalização de TIF é um projeto à parte |

## Pendências

- [x] Baixar 1 pasta de poço real e testar OCR (7-GMR-13-RN, 15/10) — ver "Teste com documentos reais"
- [x] PDFs `_pub` antigos têm texto embutido? **Não** — são só imagem. Os CDPE novos sim.
- [ ] Repetir o teste com o idioma `por` no computador do Ruan (o download do arquivo de idioma foi bloqueado no ambiente de teste)
- [ ] Confirmar que o SQLite do Python do Windows tem FTS5 habilitado

## Segunda leitura das páginas ruins (0.53)

- **Quando**: página sem texto embutido cuja primeira leitura (300 dpi, limiar fixo 150) tem legibilidade abaixo de 60 %
  (% das palavras com 5+ letras que são palavras de verdade; `motor/dicionario.py: legibilidade`). Páginas com poucas
  palavras (menos de 12) não são julgadas e não ganham segunda leitura.
- **O que muda na segunda**: 450 dpi e limiar de Otsu (calculado na própria página, limitado a 100–200) no lugar do 150
  fixo; a limpeza das linhas de grade é a mesma.
- **Escolha**: fica a leitura com maior legibilidade, se a segunda ganhar pelo menos 3 pontos; senão, a primeira. Nada é
  inventado: o texto é sempre o de uma das duas leituras.
- **Registro**: em cada página lida por OCR, `ocr: {passadas: [{dpi, limiar, legibilidade}…], escolhida: 1|2}`.
- **Medida (31/10/2026, 9 páginas escaneadas reais, 3FGT-4-AL)**: 1ª → 2ª legibilidade: 39→49, 47→62, 47→57, 51→41, 55→53,
  44→51, 58→59, 53→68, 46→55; a segunda foi escolhida em 6 páginas. Amostra pequena de um só documento: indica que ajuda,
  não prova quanto.
- **Custo**: cada página que entra na segunda leitura leva cerca de 2× o tempo (na medida, ~17–23 s por página com as duas
  passadas). A caixa "Segunda leitura das páginas ruins" em Documentos desliga isso.
- **Limites que continuam**: manuscrito, tabela e carimbo; números do OCR não são confiáveis (ver acima).
- Documentos já lidos não são relidos sozinhos.

## Leitura da página, palavras e dados do poço (1.6.0)

**Leitura.** Com uma página aberta, `#vista-docs` ganha a classe `lendo`: a coluna da busca (`.principal`) some e o
painel da página (`#painel-pagina`) ocupa o espaço, dividido em duas colunas que rolam sozinhas (`#pg-col-img` com a
imagem, `#pg-col-lado` com as abas **Texto da página** e **Dados do poço**). O botão **Busca** põe a busca por cima
(`mostra-busca`); Esc ou × fecha; abrir um resultado também fecha. Documento sem texto abre direto em Dados do poço.

**Editor de palavra.** Duas perguntas separadas: **O SIAPP leu errado** (forma certa → `corrigir_palavra`, vale em todos
os documentos; "Reescrever a página" para mudar só uma página) e **A leitura está certa** (`adicionar_palavra`: a
palavra vira conhecida e palavra-chave da busca, deixa de ser possível erro e o corretor passa a puxar leituras
parecidas para ela; `manter_original` desfaz uma correção automática). Em cima, o recorte da palavra na imagem: a
n-ésima ocorrência da palavra (na ordem do texto) entre as caixas do OCR; sem caixa, o recorte não aparece. A lateral
"Dicionário do projeto" virou **Palavras que o SIAPP conhece** (Palavras ensinadas, Correções, Lidas certo, Da
comunidade).

**Dados do poço** (antes "Transcrever um dado"). Três passos: marcar a caixa, escolher o que é, conferir e guardar. O
padrão é **Anotação** (tipo `observacao`): só guarda nome, valor, unidade e profundidade, sem exigir formação. Cada tipo
mostra só os seus campos (`CAMPOS_FATO`, fatos.js) e diz onde o dado aparece:

| Tipo | Onde aparece |
|---|---|
| Anotação, Elevação da mesa rotativa | só no poço (ficha do poço); nenhuma ferramenta usa |
| Topo de formação | Correlação (seção), trilhas de Perfis, comparação de topos do poço |
| Intervalo-alvo | Perfis (avaliação por intervalo), zonas produtoras do Modelo 3D |
| Propriedade de fluido | Viabilidade (fluidos do campo) |
| Revestimento, Teste de formação, Canhoneio, Contato de fluido, Profundidade final | marca na trilha de Perfis |
| Trecho do texto | no poço, como citação |

**Intervalo-alvo completo.** Além de nome, topo e base, guarda o que o documento diz do intervalo (`motor/intervalo.py`),
tudo opcional, na coluna `detalhes` da tabela `fatos` (JSON, migração 13):

| Campo | Chave | Regra |
|---|---|---|
| Grupo, Formação, Fluido identificado | `grupo`, `formacao`, `fluido` | texto, até 120 letras |
| Espessura (m) | `espessura_m` | maior que zero e não maior que base − topo (folga de 1 m) |
| Porosidade efetiva (%) | `porosidade_pct` | 0 a 100 |
| Swm: saturação de água média (%) | `swm_pct` | 0 a 100 |

Porcentagem digitada como fração (0,21) é recusada com a explicação, não convertida; com o sinal (0,5%) vale como está.
Com o cursor num desses campos, a caixa desenhada preenche só ele, e a caixa guardada como fonte passa a cobrir todas as
que foram desenhadas. São valores transcritos: a avaliação de formação os mostra ao lado do intervalo e não os usa.
Na contribuição eles vão como texto, na observação, porque o formato 3 não tem campos próprios.

Campo escondido para o tipo escolhido não é enviado. A sugestão do OCR vai para o valor (anotação, propriedade, mesa
rotativa) ou para topo/base (os tipos de profundidade).

**Ajustes nas palavras do OCR (1.6.1).** Tabela `ajustes_palavra` (migração 12): por página, na ordem em que foram
feitos, `apagar` (logo, mancha, carimbo lido como letra) e `juntar` (palavra partida: emenda com a seguinte da mesma
linha, `layout.proxima_na_linha`). `layout.aplicar_ajustes` os refaz sobre as palavras guardadas sempre que a página é
montada (texto, imagem, índice de busca, caixa de transcrição); ajuste que não acha mais a sua caixa
(documento processado de novo) é ignorado. A palavra é achada pela caixa do recorte mostrado no editor, então o que
sai é o que a pessoa viu. Não vale em página reescrita à mão (sem caixas) e não vai para a comunidade.
