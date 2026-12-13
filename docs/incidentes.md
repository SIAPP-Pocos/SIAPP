# Plano de incidente

O que fazer quando algo dá errado de um jeito que afeta quem usa o SIAPP. A ordem importa: **primeiro parar o estrago,
depois corrigir, depois avisar**. Quem decide e executa é o mantenedor (hoje, o Ruan); o Claude ajuda a preparar a
correção e os textos.

| Situação | Exemplo | Seção |
|---|---|---|
| Versão com defeito grave | a versão nova não abre, apaga ou estraga dados de projeto | [1](#1-versão-com-defeito-grave) |
| Conta ou repositório comprometido | alguém entrou numa conta do GitHub, apareceu versão, etiqueta ou commit que ninguém fez | [2](#2-conta-ou-repositório-comprometido) |
| Segredo vazado | token, senha ou chave apareceu num commit, num log ou numa conversa | [3](#3-segredo-vazado) |
| Base comunitária ruim | dados errados, falsos ou ofensivos na base publicada | [4](#4-base-comunitária-ruim) |
| Falha anunciada numa biblioteca | o workflow `segurança` ficou vermelho, ou chegou alerta do Dependabot | [5](#5-falha-numa-biblioteca) |

## 1. Versão com defeito grave

1. **Tirar do ar** (minutos). Em Releases, na versão com problema: Edit › marcar **Set as a pre-release** › Update.
   A versão anterior volta a ser a "última", e o SIAPP de quem ainda não atualizou para de oferecer a ruim. Se foi
   versão de teste, pode apagar a versão (e a etiqueta, em Tags).
2. **Microsoft Store**: se a versão já foi enviada à loja, no Partner Center, abrir o envio em andamento e cancelar
   (se ainda está na conferência). Se já foi publicada, a correção vai por um envio novo: a loja não volta versão.
3. **Corrigir.** O SIAPP nunca volta para uma versão mais velha sozinho, então quem já instalou a ruim só sai dela com
   uma versão **mais nova**: `X.Y.Z+1`, de novo como versão de teste, testada pelo guia e liberada.
4. **Avisar** (ver [Avisar quem usa](#avisar-quem-usa)).

## 2. Conta ou repositório comprometido

1. **Trancar a conta** (minutos): trocar a senha; Settings › Sessions › encerrar todas as outras; conferir a
   verificação em duas etapas. Fazer o mesmo nas outras contas com acesso à organização `SIAPP-Pocos`.
2. **Revogar acessos**: Settings › Applications (OAuth Apps e GitHub Apps autorizados), Personal access tokens, SSH and
   GPG keys; em cada repositório, Settings › Deploy keys e Settings › Secrets. Apagar o que não reconhecer.
3. **Trocar os segredos dos repositórios**, porque quem entrou pode tê-los lido pelos workflows: o token do SignPath e
   o segredo do aplicativo do Partner Center (gerar um novo no Entra ID e apagar o antigo), e qualquer outro em
   Settings › Secrets and variables.
4. **Ver o que foi feito**: Organização › Settings › Audit log (filtrar pelos últimos dias); em cada repositório,
   commits no `main`, etiquetas `v*`, Releases (arquivos anexados e quem anexou), mudanças em `.github/workflows/` e
   em Settings › Rules.
5. **Tirar do ar** toda versão que não foi você que publicou (seção 1, passo 1) e apagar a etiqueta. Se o `main`
   recebeu commit estranho, desfazer por pull request (Revert) e conferir de novo os workflows.
6. **Avisar**, dizendo de quando a quando houve risco e qual versão é a boa.

## 3. Segredo vazado

1. **Revogar primeiro**, no serviço dono do segredo (GitHub, SignPath, Partner Center/Entra ID). Apagar o commit não
   basta: o repositório é público e cópias ficam em caches e clones.
2. Gerar um novo e guardar só em Settings › Secrets do repositório.
3. Conferir, no serviço, se o segredo foi usado enquanto estava exposto (registro de acessos).
4. Se o vazamento foi para o git, o workflow `segurança` (gitleaks) e o secret scanning do GitHub devem acusar.
   Depois de revogado, o achado pode ir para `.gitleaksignore` com o motivo.

## 4. Base comunitária ruim

Passo a passo no repositório Comunidade, em `docs/moderacao.md` (seção "Desfazer uma base ruim"). Resumo: a base
anterior volta a ser a última na hora; a definitiva sai desfazendo o pull request do pacote, que publica uma base nova
sem ele. O SIAPP, ao aplicar a base nova, troca tudo o que veio da anterior.

## 5. Falha numa biblioteca

1. Ver se a falha atinge o que o SIAPP usa (o alerta diz a função ou o tipo de arquivo afetado; a lista de
   componentes de cada versão, `SIAPP-X.Y.Z-componentes.cdx.json`, diz quais versões estão em cada instalador).
2. Atualizar a trava: `uv pip compile instalador/requirements-windows.in --upgrade-package NOME …` (o comando completo
   está no topo do arquivo) e sair numa versão de correção.
3. Se a falha é grave e já explorada, tratar como a seção 1 (tirar do ar a versão afetada enquanto a correção não sai).

## Avisar quem usa

- **Notas da versão de correção** (o `CHANGELOG.md`, seção "Segurança"): o que aconteceu, em linguagem simples, quem
  foi afetado e o que fazer ("atualize para a X.Y.Z"). Sem detalhe que ensine a repetir o ataque.
- **Aviso fixado**: uma issue no repositório SIAPP com o mesmo texto, fixada (Pin issue) até a maioria atualizar.
- **Falha de segurança no SIAPP**: Security › Advisories › New draft security advisory, publicada junto com a
  correção (dá o registro oficial da falha e avisa quem acompanha o repositório).

## Depois

- Registrar no Vault (Segurança) o que aconteceu, quando, o que foi feito e o que falta.
- Todo incidente vira um teste automático ou uma conferência no guia de teste, para não voltar.
