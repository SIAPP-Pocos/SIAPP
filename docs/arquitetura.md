# Arquitetura

## Visão geral

```
┌──────────────────────────── janela (pywebview) ─────────────────────────────┐
│  ui/index.html + ui/js/<aba>.js        HTML, CSS e JavaScript puros           │
│        │  window.pywebview.api.<função>()        ▲ eventoDownload(…)          │
│        ▼                                         │ eventoDocumento(…)         │
│                                                  │ eventoLevantamento(…)      │
│  ponte/  API da janela, uma parte por aba (catalogo, pocos, documentos,       │
│          vocabulario, fatos, perfis, comunidade, levantamento, secao,         │
│          ferramentas, bloco, externos, janelas) — valida,                     │
│          chama o motor, devolve dicionários; nunca deixa exceção chegar ao JS │
└──────────────┬───────────────────────────────────────────────────────────────┘
               ▼
  motor/  (não conhece a interface; pode ser usado por script ou notebook)
    reate.py        portal REATE via WebDAV          banco.py       projeto.sqlite
    downloads.py    fila em segundo plano            pocos.py       nome canônico, cadastro ANP
    tipos_documento.py  tipo de cada documento (nome > pasta; a escolha do usuário manda)
    documentos.py   texto/OCR, índice FTS5           perfis.py      DLIS/LIS/LAS → metros
    layout.py       texto da página remontado pelas caixas das palavras (linhas, colunas, parágrafos)
    dicionario.py   dicionário de português: palavra partida, possíveis erros, sugestões, legibilidade
    vocabulario.py  correção de OCR em camadas       comunidade.py  pacotes (formato v3) e base
    painel.py       preenchimento do acervo, quem contribuiu, onde ajudar (só leitura)
    biblioteca.py   interpretações de perfil compartilhadas: do registro da avaliação, validar, comparar
    projeto.py      pasta de projeto, procedência    registro.py    siapp.log
    preferencias.py cores, tamanho do texto, arranjo das janelas (preferencias.json)
    formatos.py     formato pelo conteúdo (1 KB)     levantamento.py  acervo da bacia, sem baixar
    acervo_comum.py o levantamento de cada bacia para todos os projetos do computador (Acervo comum\acervo.sqlite)
    publico_comum.py cadastro, produção e camadas para todos os projetos (no mesmo acervo.sqlite e em Acervo comum\sig)
    avaliacao.py    Vsh, φ, Sw, net pay no intervalo-alvo (registro em execucoes/)
    agp.py          AGP da ANP: topos, lama, testes, litologia (tabelas agp, agp_unidades)
    dados_poco.py   leitores de dados do poço em documentos (bloco 9): leituras, dados_poco, apelidos
    rfp.py          formulários CDPE da ANP pela posição do texto: RFP, RFCP, Perfuração, ND, NPR, Reentrada
    pressoes.py     teste a cabo (DLIS por tempo → estações), TFR (relatório + manômetros no ZIP), gradiente
    pvt.py          análise PVT (liberação diferencial e flash): saturação, Bo/Rs/Bg × pressão, composição
    topos.py        topos de várias fontes: candidatos por unidade, diferença, escolha do usuário, precedência
    consolidado.py  dados consolidados: por tema, as fontes, a tabela onde ficam e os módulos que as usam
    consulta_banco.py  Banco do projeto: indicadores, crescimento, origem dos dados e consulta às tabelas (só leitura)
    geoquimica.py   geoquímica: δ¹³C dos gases (planilha XML 2003, xls, xlsx), geoquímica de rocha
    sismica.py      linha sísmica em SEG-Y: figura da seção, coordenadas e poços perto
    sismica_reate.py  sísmica de superfície do REATE: levantamentos, posição das linhas (P1/90) e nomes locais
    rocha_geradora.py  geoquímica da bacia inteira (REATE): amostra ligada à formação, contas, cortes e conclusões
    armazenamento.py  CO₂ e hidrogênio por formação: rocha, selo, medidas, limites publicados, capacidade e conclusões
    temperatura.py  temperatura dos AGPs: gradiente por poço, temperatura numa profundidade e resumo por bacia
    sintetico.py    sismograma sintético: sônico e densidade → impedância, reflexão e sismograma em tempo
    tempo.py        tempo × profundidade de cada poço (sísmica de poço, AGP ou vizinho), ajuste da linha e semelhança
    checkshot.py    sísmica de poço: cabeçalhos do SEG-Y → tabela tempo × profundidade, TWT, CSV
    operador.py     perfis processados pela operadora: famílias do levantamento refeitas, pesquisa, comparação
    pag.py          PAG: zonas de gás e salinidade da lama (LAS), descrição de calha (xls): litologia, topos, fluorescência
    secao.py        seção estratigráfica pelos topos do AGP → SVG (PNG/PDF pelo PyMuPDF)
    secao_classica.py  estilo clássico: padrões de rocha, carimbo, mapa de localização
    bloco.py        bloco 3D: contorno convexo, Delaunay, superfícies de topo (só numpy) → janela com three.js
    ordem.py        ordem das unidades pela comparação par a par entre os poços
    checagem.py     o que pode sair errado no bloco, antes de montar; a coluna da bacia
    falhas.py       falhas verticais: linhas do mapa, rejeito estimado ou informado, degrau nos topos
    nomes.py        nome por extenso das siglas do AGP: o seguro, o sugerido e o que a pessoa escolheu na ficha da bacia
    ficha_bacia.py  ajustes da pessoa por bacia: nomes juntados, ordem, formação para nivelar, anotações
    bloco_solido.py bloco fechado: limites das camadas em grade (topo a topo ou espessuras), malha do contorno, perfil A–A′
    interpolacao.py linear, IDW, spline, RBF, krigagem, tendência + krigagem; variograma; "sem um poço" de cada um; escalas
    guia_interpolacao.py qual método usar: ambiente (recursos/guia_interpolacao.json) + dados + comparação nos poços
    bloco_validacao.py deixar um poço de fora, comparação dos métodos (tabela, figura) e prognóstico
    bloco_mapas.py  grade UTM regular → GeoTIFF (escrito à mão, chaves GeoTIFF do EPSG) e XYZ
    bloco_eclipse.py deck ECLIPSE: GRDECL corner-point em UTM, FIPNUM, PORO/NTG, poços; o resto em .inc provisórios
    bloco_volumetria.py rocha × N/G × φ × (1 − Sw) por formação, cada parâmetro com a origem
    bloco_glb.py    glTF binário (JSON + buffer) do bloco fechado
    utm.py          SIRGAS 2000 / UTM, séries de Krüger (6ª ordem)
    bloco_figura.py figura estática do bloco (SVG → PDF/PNG pelo PyMuPDF)
    copia_anp.py    cópia mensal dos dados da ANP no repositório Comunidade (cadastro e produção), com cache comum
    producao.py     produção da ANP por campo (por poço, por zona, PD) → producao_poco, producao_zona, campos_anp
    camadas.py      camadas geográficas: EPE (ArcGIS REST), ANP (zip), IBGE BC250 (Range) → sig/*.geojson
    marcacoes.py    pontos, linhas e áreas do usuário no mapa: guardar, medir, poços por perto, exportar → sig/marcacoes.geojson
    viabilidade.py  campo × infraestrutura: polígono do campo, distância à feição mais próxima de cada camada, depleção;
                    todas as áreas de uma camada (blocos exploratórios, campos) contra uma infraestrutura, com poda por limites
    comparacao.py   comparar campos: produção do país somada por campo e mês (banco no Acervo comum) e a conta da
                    viabilidade repetida campo a campo
    fluidos.py      grau API e densidade do gás dos documentos dos poços do campo: dados transcritos (propriedade_fluido),
                    leitura automática no índice de texto, páginas que citam sem número
    leitor_agp.py   Leitor de AGP: seções do AGP com a origem e a linha do arquivo de cada valor; tela em ui/js/leitor_agp.js
    origem.py       categorias de procedência dos valores (selos), comuns a todas as telas; desenho em ui/js/origem.js
    procedencia.py  de onde vem, como é obtido e onde é usado cada número (cartões da tela)
    memorial.py     memoriais de cálculo: fórmula, valores usados, unidades e fontes
    economia.py     viabilidade econômica: custo do duto (R$/pol·km da EPE × diâmetro × fator do fluido), capacidade
                    de injeção em três métodos (volume produzido, espaço poroso, massa pela molécula — Peng-Robinson).
                    Cada passo é uma fórmula em texto (leitor seguro, sem eval) com memória de cálculo gravada em
                    execucoes/viabilidade/ (JSON + HTML); constantes e equações editáveis
    direcionais.py  dados direcionais: 5 leiautes, curvatura mínima (tabela direcionais)
    ferramentas.py  esquemas de ferramentas: tipo da corrida, ferramentas, vínculo com os perfis (tabela esquemas)
    doacao.py       tela "Apoie o projeto": lê recursos/doacao.json e monta o Pix copia e cola (BR Code do Banco Central),
                    com valor e QR Code (segno)
               ▼
  ambiente_teste/  — pasta de projeto (contrato entre as partes)
```

## Janelas (0.30)

A janela principal tem as abas (Projeto, Dados, Mapa, Documentos, Perfis, Interpretação,
Rocha geradora, CO₂ e hidrogênio, Viabilidade, Comunidade) e pode se dividir em duas áreas. Qualquer aba (menos Projeto) abre
numa **janela própria** do Windows: `ponte/janelas.py` cria a janela com a mesma página
(`index.html?janela=<aba>`) e a **mesma API**. Consequências:

- os eventos do motor (download, OCR, levantamento, status) vão para **todas** as janelas
  (`BaseAPI._js`); cada uma mostra o que lhe cabe;
- uma janela pede a outra que mostre algo com `janela_chamar(alvo, "irPara", [...])` — no JS,
  `irPara(aba, função, ...args)` decide se a aba está nesta janela, na própria ou na principal;
- posição, tamanho, monitor, divisão, barras recolhidas e abas destacadas ficam em
  `ambiente_teste/preferencias.json` (`motor/preferencias.py`, validado chave a chave) e voltam
  ao abrir; janela cujo monitor sumiu abre na tela principal;
- fechar a principal fecha as outras (e lembra quais estavam abertas);
- ícone (0.46): no Windows o pywebview usa o ícone do `python.exe`; `ponte/icone.py` dá ao processo
  um AppUserModelID próprio e, quando cada janela aparece (`events.shown`), troca o ícone pelo
  `recursos/icone/siapp.ico` com `WM_SETICON`; na primeira abertura cria `SIAPP.lnk` (PowerShell, em segundo
  plano). Qualquer falha é ignorada — o ícone é cosmético.

## O banco do projeto

`ambiente_teste/projeto.sqlite` tem **o mesmo modelo de dados da base comunitária**.
Em vez de "dados locais" e "dados da comunidade" em lugares diferentes, cada linha
diz de onde veio:

| `origem` | O que é | Como sai |
|---|---|---|
| `local` | feito neste computador | é exportado como contribuição |
| `pacote` | veio de um pacote importado (com o id do pacote) | "Desfazer" remove o pacote inteiro |
| `base` | veio da base comunitária publicada | substituído a cada atualização da base |

Precedência quando discordam: **local > pacote > base**. Exportar = "o que é local";
importar = inserir com outra origem. Um código só para os dois lados.

| Tabela | Conteúdo |
|---|---|
| `vocab` | palavras, correções de OCR e exceções ("o OCR estava certo") |
| `pocos` | cadastro oficial da ANP, uma linha por poço; `id` = nome canônico |
| `apelidos` | outras grafias → id canônico (nome do operador, nomes de arquivo antigos) |
| `reate` | pastas de poço vistas no portal (bacia, categoria, parte, caminho) |
| `arquivos` | arquivos baixados, com caminho no portal, data e SHA-256 |
| `perfis`, `curvas` | inventário dos DLIS/LIS/LAS: quadros, curvas, família, unidade, intervalo |
| `fatos` | dados com fonte: topo de formação, intervalo-alvo, revestimento, teste… |
| `pacotes` | contribuições exportadas e importadas, bases aplicadas |
| `paginas_revisadas` | texto de página revisado à mão (vale no lugar do texto remontado) |
| `interpretacoes` | biblioteca de interpretações de perfil (local, pacote ou base) |
| `escolhas` | a fonte escolhida pelo usuário quando várias trazem o mesmo dado (topo da unidade no poço) ([`topos.md`](topos.md)) |
| `leituras`, `dados_poco` | documentos lidos por um leitor de dados do poço (RFP, RFCP…) e o que cada um trouxe, por profundidade; só leitura, refeito ao reler ([`formularios-anp.md`](formularios-anp.md)) |

**Leituras sem fila (0.59).** As escritas passam uma de cada vez (`Banco.conexao()`, com trava). As consultas que a tela
faz enquanto um trabalho longo grava (mapa, ficha, busca de poço, resumo do levantamento, Início) usam
`Banco.leitura()`: conexão só de leitura, sem a trava; com o banco em WAL, elas não esperam o levantamento, os downloads
ou o OCR terminarem de gravar.

**Abertura (0.59).** A conferência do tipo de cada arquivo pelo conteúdo (`mp.tipo_arquivo`) roda inteira uma vez por
versão da regra (`TIPO_CONFERIDO` em `ponte/api.py`, guardada em `meta`); nas aberturas seguintes, só nos arquivos cujo
tamanho mudou.

**Histórico (0.60).** Cada evento do projeto (`Projeto.registrar`) é uma linha em `historico.jsonl`; o `siapp.json` guarda só
a configuração. O histórico antigo, que ficava dentro do `siapp.json`, passa para o arquivo de linhas na primeira abertura.

**Registros que só crescem (0.61).** `registro_downloads.json` e `texto/resumo.json` são `MapaEmDisco`
(`motor/projeto.py`): o JSON base de sempre mais um `….mudancas.jsonl` com uma linha por mudança; a cada 500 linhas tudo
volta para o JSON. Linhas cortadas são ignoradas e nunca engolem a seguinte (`acrescentar_linhas`).

**Recarregar só o que mudou (0.61).** `Projeto.marca()` resume data e tamanho dos arquivos e pastas dos dois primeiros
níveis do projeto (sem preferências, logs e temporários); `marca_dados` a devolve à janela, e `abrirAba` (janelas.js) só
chama o `AO_ABRIR_ABA` da aba se a marca mudou desde a última carga dela ou se passaram 5 minutos. F5 força.

**Testes de interface (0.59).** Como no pywebview, o que o motor manda para a página durante uma chamada roda antes de a
resposta chegar (`tests/interface_util.py`). Foi essa diferença de ordem que escondeu o erro da aba que não recarregava ao
abrir o projeto.

Migrações numeradas (`motor/banco.py:MIGRACOES`) atualizam o banco de quem já usa o
SIAPP sem perder nada. Nunca se edita uma migração publicada: acrescenta-se outra.

## O identificador do poço

O mesmo poço aparece como `7-GMR-13-RN` (REATE, ANP), `7GMR_0013__RN` (arquivos antigos)
e `7GMR13RN` (operador). `motor/pocos.py:canonico()` reduz todas ao nome ANP
(Resolução 699/2017): `<tipo>-<sigla>-<número><sufixo>-<UF>`, inclusive poços no mar
(`-RJS`) e com sufixo (`26D`, `59H`). Nomes fora do padrão usam uma chave só com letras e
números; apelidos conhecidos resolvem para o id certo.

O DLIS grava o **número de cadastro da ANP** do poço (`well_id`): o SIAPP confere com o
cadastro e avisa se o arquivo estiver na pasta de outro poço.

## Decisões

| Decisão | Motivo |
|---|---|
| Janela HTML com motor Python (pywebview), não navegador puro | O REATE não libera acesso cruzado (CORS) e não há leitor maduro de DLIS em JavaScript |
| WebDAV direto, sem automação de navegador | O portal é um Nextcloud público; o protocolo é mais leve e estável |
| Pasta de projeto fixa ao lado do aplicativo | Ao compactar a pasta, os dados vão junto e ficam no mesmo lugar para todos |
| Downloads um por vez, com pausa | O portal pede para não baixar vários grupos simultaneamente |
| Nenhum arquivo pré-selecionado para download | Passada principal, repetida e teste de formação servem a finalidades diferentes |
| OCR local com Tesseract embutido no PyMuPDF | Gratuito, offline, sem instalar programa extra |
| Correções como camada sobre o OCR original | O original nunca se perde; tudo é reversível e auditável |
| Números só por transcrição conferida, nunca por regra global | Num teste real, 6 de 18 profundidades lidas por OCR estavam erradas |
| Mesmo modelo de dados no banco local e na base comunitária | Exportar e importar viram consultas, não conversões |
| Caminhos relativos sempre com "/" | A pasta de projeto funciona igual no Windows, Linux e macOS |
| three.js copiado para `ui/vendor/three/` (módulo ES, carregado por *import map*) | O bloco 3D abre sem internet; a geometria é toda do motor, a janela só desenha |
| Leaflet copiado para `ui/vendor/` | O mapa abre mesmo sem acesso a CDN; só o fundo do mapa precisa de internet |
| Escrita atômica (`.tmp` + troca) em todo JSON | Interrupção nunca deixa arquivo pela metade |

## Pasta de projeto

```
ambiente_teste/
├── siapp.json                         configuração (autor, última bacia) + histórico de cada ação
├── projeto.sqlite                     banco do projeto
├── siapp.log                          registro de erros (o que enviar quando algo falhar)
├── catalogo/<Bacia>/                  o que existe no portal (só listagem)
│   ├── categorias.json, <Categoria>.json
│   └── arvores/<poço>.json
├── bruto/                             arquivos baixados, intocados
│   ├── <Bacia>/<poço>/<pastas do portal>/<arquivo>
│   └── registro_downloads.json        origem de cada arquivo
├── texto/                             texto extraído
│   ├── <mesmo caminho de bruto>.json  texto + posição das palavras, por página
│   ├── resumo.json
│   └── indice.sqlite                  índice de busca (derivado; pode ser apagado)
├── pocos/<poço>/                      cache das curvas (.npz) e inventário de cada perfil
├── cadastro/tabela-pocos.csv          última Tabela de Poços baixada da ANP
├── exportacoes/<poço>/                LAS e CSV exportados
├── fontes/anp/comunidade/             cópia mensal da ANP baixada da Comunidade (no Acervo comum)
├── fontes/anp/producao/               cópia compactada dos CSVs nacionais de produção da ANP; no Acervo comum, também
│                                      producao_campos.sqlite (produção de todos os campos, para a comparação)
├── sig/                               camadas geográficas (GeoJSON + shapefile original) e camadas.json
├── contribuicoes/                     pacotes exportados por este computador
└── comunidade/siapp-dados.sqlite      última base comunitária baixada
```

## Armadilhas já encontradas

- O OCR embutido do PyMuPDF devolve **texto vazio, sem erro**, se receber imagem em tons de cinza.
- No Windows, `python` pode apontar para a cópia incompleta do Python do MySQL Shell — o
  lançador (`lancador/`) e o `SIAPP - diagnóstico.bat` nunca usam `python` puro nem `activate.bat`
  (ver [`lancador.md`](lancador.md)).
- `"CONVENCIONAIS"` não contém `"CONVENCIONAL"`: a busca de pasta usa o radical `CONVENCION`.
- Servidor que ignora `Range` e responde 200 corromperia o arquivo se o download fosse anexado.
- Categorias grandes do REATE vêm divididas em subpastas `…_parteN`.
- DLIS da Schlumberger: índice de profundidade em **décimos de polegada** (`0.1 in`).
- `GREZ` começa com "GR" mas é uma função de custo, não raio gama; `DCAL` é cáliper
  diferencial, não diâmetro do poço. As famílias usam lista de preferência, e padrões
  só onde são seguros.
- A Tabela de Poços da ANP usa `;`, vírgula decimal (às vezes ponto), datas `dd/mm/aaaa hh:mm`
  e espaços sobrando nos campos (`"7 "`).

## Instalador (0.67)

Além do clone com o lançador, o SIAPP sai como instalador do Windows, montado pelo PyInstaller e pelo Inno Setup no
GitHub e testado lá (pacote, janela, instalar e desinstalar). Instalado, `ponte/base.py` aponta a interface para a pasta
do PyInstaller e os dados para `Documentos\SIAPP`. Detalhes em [`instalador.md`](instalador.md).
