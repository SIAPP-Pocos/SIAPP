# SIAPP na Microsoft Store

Desde a 1.7, o SIAPP também pode ser instalado pela Microsoft Store. A loja confere e assina cada versão, então o
Windows instala sem o aviso de "editor desconhecido" (SmartScreen) e sem o bloqueio do Controle Inteligente de
Aplicativos, que barram o instalador `.exe` enquanto ele não tem assinatura digital (ver [instalador.md](instalador.md)).

## Para quem usa

- **Instalar:** procure "SIAPP" na Microsoft Store e clique em Obter. Não pede administrador.
- **Versões novas:** chegam pela própria loja, sozinhas (ou em Microsoft Store › Biblioteca › Obter atualizações).
  O SIAPP da loja não procura versão no GitHub: em Configurações, os avisos de versão nova não aparecem, e
  Ajuda › Procurar versão nova explica onde atualizar. A versão chega à loja alguns dias depois de sair no GitHub,
  porque a Microsoft confere cada uma antes.
- **Versões de teste** não vão para a loja: quem testa usa o instalador `.exe`.
- **Projetos:** ficam em `Documentos\SIAPP`, como no instalador. Quem já usava o SIAPP instalado pelo `.exe` com
  outra pasta continua com ela: na primeira vez que abre, o SIAPP da loja usa a mesma pasta e a guarda.
- **Trocar do `.exe` para a loja:** instale pela loja, abra uma vez (para ele guardar a pasta dos projetos) e só então
  desinstale o outro em Configurações do Windows › Aplicativos. Os projetos não mudam. Enquanto os dois estiverem
  instalados, aparecem dois "SIAPP" no menu Iniciar.
- **Desinstalar:** Configurações do Windows › Aplicativos › SIAPP, ou clique com o botão direito no menu Iniciar. A
  pasta dos projetos fica.
- O que o SIAPP faz com a internet: [política de privacidade](privacidade.md).

## Como uma versão chega à loja

Nada é feito à mão a cada versão:

1. Ao criar a versão `vX.Y.Z` no GitHub, o workflow `instalador` monta o instalador `.exe` e, depois, o pacote da
   loja (`SIAPP-X.Y.Z.msix`, por `instalador/msix.py`). O pacote é instalado na máquina do GitHub, aberto com
   `--verificar` e `--verificar-janela` (o SIAPP tem de perceber que está na loja e mostrar a janela) e desinstalado.
   Se passar, fica guardado na execução do workflow por 90 dias. Ele não vai para a página da versão: sem a
   assinatura da loja, não instala com dois cliques.
2. Quando a versão é liberada para todos (Edit › desmarcar pre-release › "Set as the latest release"), o workflow
   `loja` pega esse pacote e o envia ao Partner Center com a ferramenta da Microsoft (`msstore publish`). O envio novo
   copia a página da loja do último publicado e troca só o pacote.
3. A Microsoft confere (de algumas horas a 3 dias) e publica. Quem tem o SIAPP da loja recebe a versão sozinho.

Reenviar uma versão (se o envio falhou, por exemplo): Actions › loja › Run workflow › versão `X.Y.Z`.

A versão do pacote é `X.Y.Z.0` (a loja exige o quarto número zero). Uma versão só entra na loja se for maior que a
que já está lá.

## Dentro do pacote

O SIAPP percebe que roda dentro de um pacote do Windows (`GetCurrentPackageFullName`, `ponte/base.py`, `NA_LOJA`) e
então:

- não procura nem instala versão nova pelo GitHub (`ponte/atualizacao.py`): quem atualiza é a loja;
- não troca a identidade da janela na barra de tarefas (`ponte/icone.py`): o pacote já tem a dele, e o atalho do
  menu Iniciar e a janela aberta ficam num botão só;
- sem instalador que pergunte a pasta dos projetos, lê a escolha guardada nos dados do aplicativo (o Windows guarda
  por pacote) ou, na primeira vez, a do SIAPP instalado pelo `.exe` (`%LOCALAPPDATA%\Programs\SIAPP\pasta_dados.txt`).

A pasta do programa (`C:\Program Files\WindowsApps\…`) é só de leitura; o SIAPP não grava nada nela (os dados ficam
na pasta dos projetos, e os do WebView2 numa pasta temporária). O pacote pede `runFullTrust` (programa de área de
trabalho comum, como qualquer `.exe`) e `internetClient`. O atalho de comando `siapp` (menu Iniciar ou terminal)
serve ao teste automático e abre o SIAPP normalmente.

`SIAPP_LOJA=1` faz de conta que está na loja (para testar a tela fora do pacote).

## Configurar uma vez (dono do repositório)

### 1. Conta de desenvolvedor e nome

1. Em [developer.microsoft.com/microsoft-store/register](https://developer.microsoft.com/microsoft-store/register),
   abra uma conta **individual** (sem custo para pessoa física). Pede um documento com foto para confirmar a
   identidade.
2. No Partner Center: Aplicativos e jogos › Novo produto › Aplicativo MSIX ou PWA › reserve o nome **SIAPP** (se
   estiver tomado, um nome parecido, como "SIAPP Poços").
3. Em Gerenciamento de produto › Identidade do produto, copie três valores e crie as **variáveis** do repositório
   (GitHub › Settings › Secrets and variables › Actions › Variables):

   | Variável | Valor (Identidade do produto) |
   |---|---|
   | `MSIX_IDENTIDADE` | Package/Identity/Name (ex.: `12345RuandaSilvaNobre.SIAPP`) |
   | `MSIX_EDITOR` | Package/Identity/Publisher (começa com `CN=`) |
   | `MSIX_EDITOR_NOME` | Package/Properties/PublisherDisplayName |
   | `MSIX_NOME_NA_LOJA` | o nome reservado, só se não for "SIAPP" |

   E a variável `STORE_APP_ID` com o ID da Loja (12 caracteres, começa com `9`), da mesma página.

### 2. Primeiro envio (à mão)

A ferramenta automática só atualiza um aplicativo que já tem um envio publicado. O primeiro é pelo site:

1. Com as variáveis do passo 1 já criadas, crie a próxima versão de teste (`vX.Y.Z`, pre-release) como sempre. Quando
   o workflow `instalador` terminar, baixe `SIAPP-X.Y.Z-msix` em Artifacts da execução e descompacte (sai o
   `SIAPP-X.Y.Z.msix`). Só a versão criada por etiqueta guarda o pacote, e só com as variáveis criadas antes.
2. No Partner Center, comece o envio e preencha:
   - **Preços e disponibilidade:** gratuito; mercados à escolha (o Brasil, ou todos).
   - **Propriedades:** categoria Produtividade (ou Educação); política de privacidade
     `https://github.com/SIAPP-Pocos/SIAPP/blob/main/docs/privacidade.md`; site
     `https://github.com/SIAPP-Pocos/SIAPP`; contato de suporte: a página de issues.
   - **Classificação etária:** o questionário (sem violência, sem compras, sem conversa entre usuários; o
     aplicativo acessa a internet).
   - **Pacotes:** envie o `SIAPP-X.Y.Z.msix`.
   - **Listagem da loja (português do Brasil):** descrição, ao menos uma captura de tela (1366×768 ou maior), recursos.
   - **Opções de envio › Capacidades restritas:** a justificativa do `runFullTrust`, por exemplo: "O SIAPP é um
     aplicativo de área de trabalho (Python com WebView2) que lê e grava arquivos de dados de poço na pasta escolhida
     pelo usuário e baixa documentos públicos do portal da ANP. Precisa rodar como aplicativo de área de trabalho
     comum."
3. Envie para certificação. Depois de publicado, os próximos vão sozinhos.

### 3. Envio automático (só conta de empresa)

O envio automático entra no Partner Center como um aplicativo do Microsoft Entra ID, e só a conta de desenvolvedor de
**empresa** (com CNPJ) pode cadastrar um: na conta **individual**, a aba Aplicativos do Microsoft Entra não aparece
em Gerenciamento de usuários (conferido em 16/12/2026). Uma conta individual não vira de empresa; seria outra conta.
Por isso o SIAPP, hoje numa conta individual, usa o envio manual descrito no fim desta seção. Com uma conta de
empresa:

1. Partner Center › Configurações da conta › Gerenciamento de locatários: associe um diretório do Microsoft Entra ID
   (se não tiver, crie um ali mesmo, sem custo).
2. Configurações da conta › Gerenciamento de usuários › aba Aplicativos do Microsoft Entra › Adicionar aplicativo do
   Microsoft Entra › Criar aplicativo do Microsoft Entra: nome (ex.: "SIAPP GitHub"); a URL de resposta pode ser
   `https://github.com/SIAPP-Pocos/SIAPP` (o envio não a usa, mas o campo é obrigatório); função **Gerente**. Quem
   cria precisa ser Gerente no Partner Center e administrador do diretório do Entra ID (quem criou o diretório já é).
3. Na página do aplicativo: copie a ID do locatário e a ID do cliente; em Chaves, crie uma chave (vale até 2 anos;
   anote quando vence) e copie o valor na hora (não aparece de novo).
4. Configurações da conta › Informações legais: copie a ID do vendedor (Seller ID).
5. No GitHub › Settings › Secrets and variables › Actions › **Secrets**, crie:
   `PARTNER_CENTER_TENANT_ID`, `PARTNER_CENTER_CLIENT_ID`, `PARTNER_CENTER_CLIENT_SECRET` e
   `PARTNER_CENTER_SELLER_ID`.
6. Teste: Actions › loja › Run workflow com a próxima versão (maior que a da loja), já liberada para todos. O envio
   aparece no Partner Center e vai para a conferência. Se o passo "Enviar à loja" falhar logo ao entrar, confira os
   segredos; se falhar no envio, o Partner Center mostra o motivo.

Quando a chave vencer, o workflow `loja` falha ao entrar: crie outra chave (passo 3) e troque o segredo
`PARTNER_CENTER_CLIENT_SECRET`.

**Envio manual (conta individual):** a cada versão liberada, abra Actions › instalador › a execução da etiqueta
`vX.Y.Z` › Artifacts › `SIAPP-X.Y.Z-msix` (fica 90 dias), descompacte e, no Partner Center, abra o SIAPP ›
Atualizar › Pacotes › envie o `SIAPP-X.Y.Z.msix` › apague o pacote antigo da lista › Salvar › Enviar para a
Store. Sem os segredos, o workflow `loja` só avisa que não está configurado e não envia nada.

## Limites

- O texto "Novidades desta versão" da página da loja não muda sozinho: o envio automático copia o do último envio.
- Só x64 (como o instalador).
- O pacote não é assinado aqui: quem assina é a loja, ao publicar. Por isso o `.msix` do workflow não instala com
  dois cliques fora da loja.
