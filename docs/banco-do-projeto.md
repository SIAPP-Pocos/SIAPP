# Banco do projeto: indicadores e consulta às tabelas

Tela em **1 Acervo › Banco do projeto**. Código: `motor/consulta_banco.py`, `ponte/consulta_banco.py` e
`ui/js/consulta_banco.js`. É só leitura: o motor abre o `projeto.sqlite` em modo de leitura, e a tela continua respondendo
enquanto um download ou o OCR grava.

## O que cada indicador conta

| Indicador | De onde sai |
|---|---|
| Poços com arquivo baixado | poços diferentes em `arquivos`; "com pasta no REATE" junta `reate` e `acervo_pocos` |
| Arquivos baixados | linhas de `arquivos` e a soma dos tamanhos |
| Documentos baixados | `arquivos` do tipo documento; os lidos automaticamente são os de `leituras` com algum dado |
| Curvas de perfil | linhas de `curvas` (só dos arquivos de perfil já abertos) |
| Topos de formação | unidades litoestratigráficas com topo em `agp_unidades`, mais os topos transcritos em `fatos` |
| Dados transcritos, Correções do OCR | `fatos` e as correções de `vocab`; "da comunidade" = veio de pacote ou da base |
| Poços com produção | poços diferentes em `producao_poco` |
| Tamanho do banco | o arquivo do banco e o seu registro de escrita; registros = soma de todas as tabelas |

O número de topos é de **linhas**, não de topos únicos: o mesmo topo no AGP e transcrito conta duas vezes. Quanto do
acervo está preenchido, por poço e por bacia, continua em Comunidade › Painel de preenchimento.

## Crescimento

Total acumulado em cada período, do primeiro ao último com novidade: por dia enquanto a história cabe em 45 dias, depois
por mês (os últimos 24). As correções do OCR contam só as suas, porque as da base comunitária recebem a data em que a base
foi aplicada, não a data em que alguém as fez. Data ilegível fica fora do gráfico.

## Tabelas

- O catálogo `TABELAS` dá o nome, a explicação, as colunas da lista e a ordem inicial. Tabela ou coluna fora dele não é
  consultada. **Tabela nova no banco precisa entrar no catálogo**: um teste confere.
- **Busca**: todas as palavras, nas colunas de texto da lista, sem diferenciar acento nem maiúscula. Se o texto for um nome
  de poço em outra grafia, acha também o poço.
- **Exportar CSV**: todas as colunas, em `exportacoes/banco/`, com ponto e vírgula e vírgula decimal. Texto que o Excel
  leria como fórmula ganha um apóstrofo na frente, porque pode ter vindo de um pacote de outra pessoa.
