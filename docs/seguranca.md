# Segurança

O SIAPP lê arquivos de terceiros (portal REATE, pacotes e base da comunidade, camadas de mapa) e se atualiza sozinho.
Este documento diz o que ele faz para que nada disso vire um risco para o computador de quem usa. Para avisar de uma
falha, veja [SECURITY.md](../SECURITY.md).

## A tela e o motor

A tela (HTML e JavaScript) conversa com o motor (Python) pela ponte do pywebview, e o motor tem acesso ao disco. Por
isso, o que vem de fora nunca entra na tela como código:

- **Política de conteúdo** (`ui/index.html`): só roda script dos arquivos do próprio SIAPP. Script escrito no meio do
  HTML e atributos como `onclick` são bloqueados pelo navegador. A exceção `unsafe-eval` existe porque a ponte do
  pywebview monta as funções com `new Function`; o código do SIAPP não usa `eval`. O único script em linha, o mapa de
  importação do Three.js, entra pelo seu hash (o teste `tests/test_seguranca.py` confere que o hash bate).
- **Texto de fora é texto**: a interface monta os elementos com `textContent`. As dicas do mapa (o Leaflet as trata
  como HTML) passam por `escaparHtml` (`ui/js/comum.js`).
- **Figuras SVG** do motor (seção estratigráfica, mapa 2D) entram por `colocarSvg`, que deixa só elementos de
  desenho (lista de permitidos: sem `<script>`, `<foreignObject>`, `<a>`, `<set>`, `<animate>`) e tira atributos
  `on…`, links que não sejam internos (`#…`), `url(http…)` e qualquer valor que comece com `javascript:`, `vbscript:`
  ou `data:` (1.8.0+, alerta do CodeQL).
- **Troca de aba** (`abrirAba`): só nomes que existem em `AO_ABRIR_ABA` (checado com `hasOwnProperty`), porque o
  nome vem das preferências e de outras janelas; o registro de quando cada aba foi lida é um `Map`.
- **Links para fora** (`hrefSeguro`): só endereços `https://`. O pywebview entrega o clique ao sistema, e outro esquema
  (`file:`, protocolos de programa) poderia abrir um programa.
- **A janela não sai da interface** (`_guardar_navegacao`, `ponte/janelas.py`): se algo levar a janela a uma página
  de fora, ela volta para a interface local; as janelas destacadas nascem sempre do endereço local. Uma página de fora
  nunca fica com acesso ao motor.
- **Preferências**: a tela só muda as preferências de aparência e comportamento (`PREFERENCIAS_DA_TELA`); as pastas de
  projeto e a geometria das janelas são do motor.
- A ponte só expõe métodos (nenhum objeto interno), e cada método que recebe um caminho confere que ele está dentro do
  projeto (`Projeto.caminho_seguro`, `realpath` + `commonpath`).

## Arquivos

- **Abrir no programa do computador** (`motor/seguranca.py`, `pode_abrir`): só uma lista de tipos permitidos —
  documentos, imagens, planilhas, dados, compactados. Programa, script, atalho ou tipo desconhecido não abre por aqui,
  em nenhuma tela (a regra fica no ponto comum, `_abrir_no_sistema`); a pessoa usa "Mostrar na pasta". Página HTML,
  SVG e XML abrem no navegador, onde script roda: só os que o próprio SIAPP gravou (`proprio=True`, como a memória de
  cálculo da viabilidade).
- **Marca "veio da internet"** (Windows): todo arquivo baixado do REATE ganha a marca `Zone.Identifier` (zona 3), a
  mesma que o navegador põe. O Office abre esses arquivos em modo protegido e não roda macro. Arquivo baixado antes da
  1.6.1 ganha a marca na primeira vez que é aberto pelo SIAPP. Tipo do Office que pode ter macro (`.xls`, `.xlsm`,
  `.doc`, `.ppt`) só abre pelo SIAPP se a marca foi gravada (em disco que não aceita a marca, como pendrive FAT, não
  abre por aqui).
- **Mostrar na pasta** chama o Explorador com uma lista de argumentos: o caminho nunca vira parte de um comando montado
  como texto.
- **Nomes vindos do REATE** viram caminhos limpos (`Projeto.destino_bruto`): sem `..`, sem caracteres proibidos, sempre
  dentro de `bruto/`. O download não passa do tamanho anunciado pelo portal.
- **ZIP** (camadas de mapa, testes de formação): leitura com limite de quantidade de arquivos, de tamanho de cada um e
  de tamanho total descompactado (`seguranca.ler_zip`); nada é extraído para o disco com o nome que vem no ZIP.

## Comunidade

- **Pacote de contribuição** (`comunidade.validar_pacote`): além do formato, confere tipos, quantidades (até 50 mil
  itens por lista) e tamanhos (palavra até 80 caracteres, texto até 2000; arquivo até 20 MB). O que não passa não é
  importado.
- **Base comunitária** (`comunidade.baixar_base` e `aplicar_base`): só baixa das versões do repositório
  `SIAPP-Pocos/Comunidade`, até 300 MB, e confere o SHA-256 que o GitHub publica para o arquivo. Antes de aplicar,
  confere que o arquivo é íntegro, tem as tabelas esperadas e nenhum gatilho ou visão, e passa cada linha pelas mesmas
  regras de um pacote; a linha que não passa fica de fora (e é contada na mensagem). Um item da base nunca toma o
  lugar de um dado seu ou de um pacote importado com o mesmo identificador. O esquema do arquivo não roda função
  (`trusted_schema = OFF`).
- **O que vai no pacote**: o documento é citado pelo endereço no REATE e pelo SHA-256, nunca pela pasta do computador
  (que pode ter o nome de usuário do Windows).
- **Acesso ao GitHub** para enviar contribuições: guardado cifrado pelo Windows (DPAPI), com o mínimo de permissão
  (pedidos no repositório Comunidade). Ver [comunidade.md](comunidade.md).

## Atualização

`motor/atualizacao.py` só baixa o instalador quando:

- o endereço é exatamente `https://github.com/SIAPP-Pocos/SIAPP/releases/download/vX.Y.Z/SIAPP-X.Y.Z-instalador.exe`
  (sem `..`, escapes ou consulta), da mesma versão anunciada;
- o endereço e o SHA-256 vêm de uma consulta nova ao GitHub na hora de baixar (não do que ficou guardado no disco);
- a versão é mais nova que a instalada (nunca volta para uma versão antiga);
- o GitHub publicou o SHA-256 do arquivo, e o arquivo baixado tem esse SHA-256 e o tamanho anunciado — conferido de
  novo logo antes de rodar o instalador.

Na versão da Microsoft Store (1.7), nada disso roda: o SIAPP não baixa nem instala versão nova, e quem atualiza é
a loja, com o pacote que ela mesma conferiu e assinou ([loja.md](loja.md)).

O SHA-256 garante que o arquivo chegou inteiro, não quem o publicou: quem controlar a conta do GitHub controla a
versão publicada. Por isso as contas e a organização usam verificação em duas etapas e as etiquetas `v*` são
protegidas.

## Cadeia de fornecimento

- As ações do GitHub (checkout, setup-python, upload-artifact) estão fixadas pelo código exato (SHA), com a versão em
  comentário; o Dependabot propõe as atualizações uma vez por mês, e os testes rodam antes de aceitar.
- O workflow de testes roda só com permissão de leitura.
- O workflow `loja` (envio à Microsoft Store) roda com permissão de leitura; as credenciais do Partner Center ficam em
  segredos do repositório e só entram nos comandos por variável de ambiente.
- **Bibliotecas travadas.** O instalador instala só o que está em `instalador/requirements-windows.txt`: versão exata
  de cada biblioteca (inclusive as que só existem no Windows, como `pythonnet`) e o SHA-256 de cada arquivo aceito
  (`pip install --require-hashes`). Uma versão nova publicada no PyPI, ou um arquivo trocado lá, não entra sozinha.
  O arquivo é gerado a partir de `instalador/requirements-windows.in` com o comando escrito no topo dele (uv, para o
  Windows e o Python 3.12). `requirements.txt` continua com as faixas (`>=`) para quem roda do código.
- **Atualização das travas.** O Dependabot propõe, uma vez por mês, as versões novas (das travas e das ferramentas do
  CI). Antes de aceitar, o workflow `segurança` confere que tudo instala no Windows com os hashes e que o motor abre.
- **Falhas conhecidas** (`segurança` › bibliotecas): o `pip-audit` confere as versões travadas contra o banco de falhas
  do PyPI e do OSV a cada mudança e toda segunda-feira. Uma falha nova deixa o workflow vermelho: atualizar a
  biblioteca (`uv pip compile … --upgrade-package NOME`) numa versão de correção.
  **Exceção em vigor (22/12/2026):** CVE-2026-137940, no `ImageMath` do Pillow 13.0.0, ainda sem versão corrigida. O
  SIAPP não usa o `ImageMath`: o Pillow só redimensiona os ícones do próprio SIAPP ao montar o pacote da loja. Quando
  sair a correção, atualizar o Pillow e tirar a exceção da verificação.
- **Segredos no histórico** (`segurança` › segredos): o `gitleaks` procura senha, token ou chave em todos os commits.
  Ele é baixado do projeto oficial e conferido pelo SHA-256 (a ação pronta pede licença para organizações). Falso
  alarme conferido à mão vai para `.gitleaksignore`, com o motivo. Achado de verdade: revogar o segredo primeiro
  (apagar do histórico não basta, o repositório é público) e seguir o [plano de incidente](incidentes.md).
- **Análise do código** (workflow `codeql`): CodeQL com as consultas `security-extended`, para o Python do motor e o
  JavaScript da tela; o resultado fica em Security › Code scanning. O Bandit foi avaliado e ficou de fora: aponta como
  "possível injeção de SQL" cada consulta montada com nomes fixos de tabela (mais de 30 falsos alarmes), e o CodeQL
  segue o caminho do dado de verdade.
- **Lista de componentes (SBOM).** Cada versão traz `SIAPP-X.Y.Z-componentes.cdx.json` (formato CycloneDX), com as
  bibliotecas e versões exatas do ambiente que montou o `SIAPP.exe`. Serve para responder "a minha versão usa a
  biblioteca com falha?" sem reinstalar nada.
