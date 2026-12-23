# Avaliação de formação

Aba **Perfis → Avaliação de formação no intervalo-alvo**. Calcula argilosidade, porosidade,
saturação de água e net pay **só dentro dos intervalos-alvo** do poço (marcados arrastando
sobre o gráfico ou transcritos de um documento). Código: `motor/avaliacao.py`.

## Curvas

| Papel | Famílias | |
|---|---|---|
| GR | GR | obrigatória |
| Rt | resistividade profunda (AT90, ILD, LLD, HDRS…) | obrigatória |
| RHOB, NPHI, DT | densidade, nêutron, sônico | pelo menos uma, conforme o método de φ |
| Cáliper, Broca, DRHO | | controle de qualidade |

O SIAPP sugere a curva de cada papel pela visão padrão (a de maior preferência da família;
empate: a com mais dados) e você pode trocar. Todas vão para uma grade comum com o passo do
GR (`perfis.reamostrar`; falhas maiores que 2,5 passos ficam nulas). Unidades: NPHI em % vira
fração; densidade em kg/m³ vira g/cm³; Δt em µs/m vira µs/pé; cáliper em mm/cm vira polegada.

## Fórmulas

| Grandeza | Método | Fórmula |
|---|---|---|
| Índice de GR | — | IGR = (GR − GR_limpo) / (GR_argila − GR_limpo), entre 0 e 1 |
| Vsh | linear | Vsh = IGR |
| | Larionov, rochas terciárias | Vsh = 0,083 · (2^(3,7·IGR) − 1) |
| | Larionov, rochas mais antigas | Vsh = 0,33 · (2^(2·IGR) − 1) |
| φ | densidade | φD = (ρma − ρb) / (ρma − ρf) |
| | densidade-nêutron | (φD + φN)/2; com efeito de gás (φN < φD): √((φD² + φN²)/2) |
| | sônico (Wyllie) | φS = (Δt − Δtma) / (Δtf − Δtma) |
| | correção de argila (opcional) | φe = φ − Vsh · φsh |
| Sw | Archie | Sw = (a·Rw / (φ^m · Rt))^(1/n) |
| | Simandoux (n = 2) | Sw = a·Rw/(2φ^m) · [√((Vsh/Rsh)² + 4φ^m/(a·Rw·Rt)) − Vsh/Rsh] |

**Cortes:** reservatório = Vsh ≤ corte e φ ≥ corte; **net pay** = reservatório e Sw ≤ corte.
**HPV** (coluna de hidrocarboneto) = Σ φ·(1 − Sw)·Δh no net pay, em metros.

**Controle de qualidade:** arrombamento quando cáliper − broca passa do limite (padrão 1 pol;
sem curva de broca, informe o diâmetro); densidade suspeita quando |DRHO| > 0,15 g/cm³. As
amostras suspeitas **não são excluídas** — o resumo mostra quantos metros do net pay caem nelas.

## Parâmetros automáticos

Deixados em branco, o SIAPP estima e registra como estimou:

| Parâmetro | Estimativa |
|---|---|
| GR limpo / GR argila | na janela de referência (padrão: o arquivo inteiro): P5 e P95 (padrão) ou mínimo e máximo — ver abaixo |
| método de φ | densidade-nêutron se houver RHOB e NPHI; senão densidade; senão sônico |
| Rsh (Simandoux) | mediana de Rt onde Vsh ≥ 0,8 nos intervalos |
| passo | o do GR |

### GR limpo e GR da argila (0.36)

IGR = (GR − GR limpo) / (GR argila − GR limpo). O GR limpo é a leitura do arenito mais limpo; o da
argila, a do folhelho. Em branco, o SIAPP procura os dois numa **janela de referência**:

- **arquivo inteiro** (padrão), **uma janela** (topo e base) ou **só os intervalos** (o único modo
  até a 0.35);
- **P5 e P95** (padrão) — o valor abaixo do qual ficam 5% e 95% das leituras, ou seja, o mínimo e
  o máximo sem os picos (mineral radioativo, leitura ruim) — ou **mínimo e máximo**, como nos
  livros (Asquith e Krygowski), que pega qualquer pico.

A janela precisa ter arenito **e** folhelho. Com só os intervalos, um intervalo-alvo todo de
arenito dava um "GR da argila" que ainda era arenito, e o Vsh saía alto demais. O SIAPP avisa
quando o limpo e a argila diferem menos de 20 API, e recusa quando a argila não fica acima do
limpo. As duas linhas aparecem tracejadas na trilha do GR, na janela usada. Avaliações antigas
(sem a janela no registro) são refeitas "só nos intervalos", para dar o mesmo número.

**O Rw nunca é estimado sozinho**: depende da água de formação (análise de água, SP ou
Pickett). O padrão 0,05 ohm·m é só um ponto de partida; calcular com ele mostra um aviso
no resultado (2.0).

### Escolher o Rw pelo gráfico de Pickett (2.0)

**Ajudar a escolher o Rw…**, ao lado do campo Rw, abre o gráfico de Pickett: resistividade
profunda no eixo x e porosidade no y, os dois em escala logarítmica, com as leituras dos
intervalos marcados ou de um **trecho com água** (topo e base) digitado ali.

- Numa rocha limpa com Sw = 1, Archie vira Rt = a·Rw/φ^m, uma reta. As tracejadas são Sw 0,5 e 0,3.
- **Sugestão**: percentil 5 da resistividade aparente da água, Rwa = Rt·φ^m/a, nas leituras
  limpas (Vsh até o corte, φ de 0,03 para cima, sem arrombamento nem DRHO alto). O a e o m são os
  do formulário.
- Clicar num ponto do gráfico passa a reta por ele; o Rw também pode ser digitado. **Usar este
  Rw** só preenche o campo: o cálculo continua no botão Calcular.
- **Limite**: se o trecho não tem água, o menor Rwa ainda é maior que o Rw e a sugestão sai alta.
  O SIAPP não tem como saber disso sozinho; o texto do diálogo avisa.
- O valor já está na temperatura da formação, porque sai da resistividade medida no poço.

O registro da avaliação guarda de onde veio o Rw (`rw_origem`: `padrao`, `digitado` ou `pickett`).

## Vários poços de uma vez (2.0)

**Avaliar vários poços…**, no alto da aba Perfis. Código: `motor/avaliacao_lote.py`.

- **Formações**: unidades do AGP com topo e base, e intervalos-alvo marcados à mão. Os dois ficam separados na lista: o do
  AGP é a formação inteira; o marcado costuma ser um pedaço dela.
- **Arquivo de cada poço**: o SIAPP sugere o que cobre mais metros da formação e tem GR, resistividade profunda e densidade
  ou sônico; dá para trocar. Arquivo ainda não lido fica de fora até ser lido (**Ler todos agora**).
- **Parâmetros**: métodos, matriz, a, m, n e cortes são os do formulário da avaliação, se há um perfil aberto, ou os padrões.
  GR limpo, GR da argila, Rsh, broca e passo são sempre estimados em cada poço.
- **Rw**: um para todos ou um por poço. Onde você já escolheu um Rw, ele vem preenchido. Poço calculado com o valor de
  partida é citado no alto da tabela.
- **Média da formação**: espessuras e HPV são médias simples dos poços; N/G é a soma do reservatório sobre a soma dos metros
  com dados; φ é ponderada pelo net pay e Sw, por φ × net pay.
- Um poço que falha aparece em "Ficaram de fora", com o motivo. Cancelar guarda os poços já calculados.
- **Registro**: cada poço ganha a sua avaliação em `execucoes/`, com o campo `lote`; a tabela fica em `lote_<data>.json`.

## Registro

Cada cálculo grava em `ambiente_teste/execucoes/`:

- `avaliacao_<poço>_<data-hora>.json` — arquivo de origem (com SHA-256), curvas usadas,
  métodos, **todos os parâmetros** (e quais foram automáticos), passo, resumo por intervalo,
  versão do SIAPP e as fórmulas;
- `avaliacao_<…>.npz` — as curvas calculadas (VSH, PHI, SW, RES, PAY, QC).

As avaliações anteriores ficam listadas no painel; clicar numa delas mostra o resultado no
gráfico e retoma os parâmetros. **Exportar** grava CSV ou LAS 2.0 em `exportacoes/<poço>/`
(só as profundidades dentro dos intervalos).

Intervalos sobrepostos (um grupo e uma formação dele) contam, cada um, todas as suas leituras (2.0); a leitura no limite
entre dois vizinhos conta só no de baixo.

**Compartilhar na biblioteca** (0.35) leva a avaliação para Comunidade › Biblioteca de
interpretações, com título e comentário: o arquivo (hash), as curvas, os métodos, os parâmetros e
o resumo de cada intervalo — sem as curvas calculadas. De lá, colegas comparam com as deles e
refazem o cálculo no mesmo arquivo. Ver `docs/comunidade.md`.

## Limites desta versão

- Uma litologia por cálculo (ρma e Δtma únicos): intervalos com arenito e carbonato pedem
  cálculos separados.
- Nêutron tratado como porosidade na matriz informada (sem correção de matriz calcária).
- Sem correção ambiental nem de invasão (Rt = resistividade profunda medida).
- Simandoux só na forma fechada com n = 2.
