# Levantamento do acervo

Aba **1 Acervo → Levantamento** (botão **Ver o que cada poço tem**). Usa a **bacia conectada** no Catálogo do REATE
(1.8: a bacia é escolhida uma vez só; para levantar outra, conecte-se a ela). Responde, para uma bacia inteira ou
algumas categorias: **quais poços têm perfil digital, quais só têm imagem e quais não têm perfil** —
olhando o conteúdo dos arquivos, sem baixá-los.

## Como funciona

1. **Listagem.** Para cada categoria, o SIAPP pede ao portal a árvore inteira de cada pasta
   "parte" numa requisição só (WebDAV `PROPFIND` com `Depth: infinity`). Uma parte com 100
   poços (1.739 itens) volta em ~3 s. Se o portal recusar, lista poço a poço.
2. **Classificação.** Para cada arquivo que pode ser perfil (dentro de uma pasta de perfis —
   `Perfil Convencional`, `Perfis_digitais`… — ou com extensão de perfil), lê **só o primeiro
   1 KB** (`Range: bytes=0-1023`; o portal responde `206`) e reconhece o formato pela
   assinatura (`motor/formatos.py`):

   | Começo do arquivo | Formato |
   |---|---|
   | `   1V1.00RECORD` | DLIS |
   | 8 bytes zero + posição do próximo bloco | envelope TIF de fita → LIS (ou DLIS) dentro |
   | registro físico LIS (tipo 128–133) | LIS |
   | `~V` | LAS |
   | `II*\0` / `MM\0*` | imagem TIFF |
   | `%PDF` | PDF |

   Por padrão só lê o que o nome não garante (sobretudo `.tif`); `.dlis`, `.lis`, `.las` e
   `.pdf` confiam na extensão. A opção **Conferir também `.dlis` e `.las`** lê todos.
3. **Situação do poço:** *perfil digital* (algum DLIS/LIS/LAS), *só imagem* (só TIFF/PDF na
   pasta de perfis), *sem perfil* (nenhum arquivo de perfil) ou *falta conferir* (o
   levantamento foi interrompido antes de ler algum `.tif`).

### Lista de curvas (opcional)

Com **Listar as curvas**, o SIAPP lê até 256 KB de cada DLIS/LIS (32 KB de LAS). DLIS e LIS
descrevem os canais antes dos dados, então o `dlisio` lê o pedaço cortado e devolve os
mnemônicos; cada um é classificado na família (GR, RHOB, NPHI, DT…, de
`recursos/mnemonicos.json`). Arquivos com várias corridas repetem a descrição mais adiante:
nesse caso a lista é **parcial** (a ficha mostra "N curva(s)+"). Exemplo medido: no
`1-AURI-12-RN_AIT_P.DLIS` (192 MB), os 685 canais já estão nos primeiros 256 KB.

### Dados direcionais (0.19, marcado de saída)

Com **Ler os dados direcionais**, depois dos AGPs, o SIAPP baixa os arquivos de texto da pasta
"Dados Direcionais" (~1–10 KB cada; na Potiguar, 1.384 arquivos) e calcula a trajetória de
cada poço (ver [`bloco.md`](bloco.md)). Os PDFs da mesma pasta (pasta do poço) não são baixados.

### Esquemas de ferramentas (opcional, 0.17)

Com **Ler os esquemas de ferramentas**, a etapa 4 baixa cada PDF da pasta "Esquema de
Ferramentas" (~200 KB) e lê as ferramentas (texto ou OCR, ~2 s cada) — ver
[`ferramentas.md`](ferramentas.md). Na bacia inteira são milhares: o normal é ler poço a
poço, pela ficha. Mesmo sem ler, o **nome** dos esquemas já rotula os perfis.

## Custo

| | Requisições | Dados |
|---|---|---|
| Listagem de uma categoria com N partes | N + 1 | ~5 KB por poço |
| Classificação | 1 por arquivo ambíguo | 1 KB cada |
| Com lista de curvas | 1 por arquivo de perfil | até 256 KB cada |
| Com dados direcionais | 1 por arquivo de texto | ~5 KB cada |
| Com esquemas de ferramentas | 1 por esquema | ~200 KB cada (+ ~2 s de OCR) |

Entre requisições o SIAPP espera 0,3 s (cortesia com o servidor). A Bacia Potiguar
(~8.800 pastas de poço no catálogo) lista em poucos minutos; a classificação depende de
quantos `.tif` houver. **Cancelar** guarda o que já foi lido; levantar de novo continua de
onde parou, e só relê um arquivo se o tamanho dele mudou no portal.

## Pastas de poço ao conectar (1.8)

Até a 1.7, o botão **Catalogar a bacia conectada** listava as pastas de poço de todas as categorias (para o mapa marcar
quem tem pasta no REATE). Ele saiu: ao **Conectar** uma bacia pela primeira vez no projeto, a janela pede
`catalogar_bacia` sozinha, em segundo plano. Depois, o Conectar usa o que já tem e mostra "N pastas de poço listadas em
…" com **Listar de novo**. A marca fica no banco (`meta`, chave `pastas_listadas:<bacia>`) e também é gravada por um
levantamento da bacia inteira (que lista as mesmas pastas). Projetos de antes da 1.8: vale o histórico (o antigo
`catalogou_bacia` ou um levantamento sem categorias escolhidas, até o fim).

## Acervo comum do computador (1.8)

O que vem do portal é público e igual para qualquer projeto, então dois projetos na mesma bacia não precisam levantar
tudo duas vezes (`motor/acervo_comum.py`). Fica em `Acervo comum\acervo.sqlite`, ao lado dos projetos (instalado: ao
lado de `Projetos\`), com o mesmo esquema do banco do projeto, e as cópias locais pequenas (AGP, direcionais,
esquemas) em `Acervo comum\agp\…`, `…\direcionais\…`, `…\esquemas\…`.

- **Publicar** (projeto → comum): ao fim ou no cancelamento de um levantamento, depois de listar as pastas de poço da
  bacia e, para projetos levantados antes da 1.8, no primeiro Conectar.
- **Usar** (comum → projeto): ao Conectar, se o comum tem uma leitura mais nova (data e número da publicação) que a que o
  projeto usa. A cópia vai para as mesmas tabelas do projeto (`reate`, `acervo_pocos`, `acervo_arquivos`, `agp`,
  `agp_unidades`, `esquemas`, `direcionais`), então mapa, ficha, seção e bloco funcionam igual; o tempo e as pastas
  listadas vêm junto. A janela diz "O levantamento dela feito no projeto … já vale aqui", e o painel do levantamento
  mostra de onde veio.
- A cópia **junta**, nos dois sentidos: linha com a mesma chave (bacia, caminho no portal) vem da origem; o que só o
  destino tem fica (um projeto que levantou só uma categoria não apaga as outras). Para cada poço que a origem listou,
  os arquivos que ela não viu saem (sumiram do portal).
- Fica só no projeto: downloads, cadastro e produção da ANP, camadas, correções, transcrições e interpretações.
- Levantar de novo continua lendo só o que mudou: com o acervo do outro projeto, um levantamento logo em seguida não
  lê nada.

## Quanto tempo levou (1.8)

Ao terminar (ou ser cancelado), o levantamento guarda no banco (`meta`, chave `levantamento_tempo:<bacia>`) o início, o
fim, a duração em segundos, as categorias e quanto leu (pastas, arquivos conferidos, AGPs, direcionais, esquemas). O
painel mostra "Último levantamento: …, levou 4 min 2 s"; a mensagem do fim também. Levantamentos de antes da 1.8: a
duração sai do histórico do projeto (`historico.jsonl`, eventos `iniciou_levantamento` e `levantamento_fim`).

## Resultados

- Painel com a fração de poços por situação, a tabela "o nome engana" (ex.: `.tif → LIS`),
  as famílias de curvas e a divisão por categoria.
- Mapa: **Cor dos poços → levantamento do acervo** e **pronto para quê**, **Prontos para** e, em Mais filtros, **No acervo**
  e **Com a curva**.
- Ficha do poço: cada arquivo de perfil com o formato real e, se listadas, as curvas.
- **Exportar CSV** grava em `ambiente_teste/exportacoes/levantamento/`:
  `levantamento_<bacia>_<data>_pocos.csv` (um poço por linha, com `tem_GR`, `tem_RHOB`…,
  coordenadas da ANP) e `_arquivos.csv` (um arquivo por linha, extensão × formato real).

Tudo fica no banco do projeto (`acervo_pocos`, `acervo_arquivos`) e alimenta também o
catálogo de pastas do REATE (a lista "No portal REATE" da ficha).
