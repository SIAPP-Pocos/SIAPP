"""O que está por trás de cada número mostrado no SIAPP: o catálogo dos tooltips.

Cada ficha tem o título, a categoria (os selos de `motor/origem.py`) e as três respostas que a tela dá: de onde vem, como
foi obtido e onde é usado. `contas` são as fórmulas. A tela recebe o catálogo inteiro uma vez (`para_tela`) e
`ui/js/origem_telas.js` diz a que coluna, linha ou campo de cada tela cada ficha pertence.

A ficha descreve o caso geral. Quando a categoria depende do valor (um Rw digitado ou o de partida, uma pressão lida do
teste a cabo ou do formulário), a tela troca a categoria e a origem daquele valor. O texto precisa dizer o que o código faz:
ao mudar uma conta, mude a ficha dela aqui.
"""

from __future__ import annotations

from .origem import APROXIMADO, CALCULADO, INFORMADO, INTERPRETADO, MEDIDO

CAMPOS = ("titulo", "origem", "por", "vem", "como", "usado", "contas", "com_aproximacao")


def _f(titulo: str, origem: str, vem: str, como: str, usado: str, *contas: str, aprox: bool = False,
       por: str = "") -> dict:
    """`por`: quem interpretou ("pela operadora"); obrigatório quando a origem é INTERPRETADO."""
    return {"titulo": titulo, "origem": origem, "por": por, "vem": vem, "como": como, "usado": usado, "contas": list(contas),
            "com_aproximacao": aprox}


_LIDO = "Lido do documento, sem mudar o valor."
_FICHA = "Só mostrado na ficha do poço."
_TOPOS = "Correlação, Modelagem e intervalos da avaliação de perfis, quando esta fonte é a escolhida para a unidade."
_CADASTRO = "Cadastro de poços da ANP, importado em Acervo › Cadastro da ANP."
_RFP = "Formulário da ANP do poço (RFP, RFCP ou de perfuração)."
_TFR = "Relatório do teste de formação (TFR) do poço."
_PVT = "Relatório de análise PVT do poço, ensaio de liberação diferencial."
_PROD = "Dados abertos de produção da ANP, por poço e por mês, baixados em Acervo › Produção da ANP."
_SOMA = "Soma dos meses baixados. Mês sem registro na ANP não entra; se faltar baixar algum período, a soma fica menor."
_PD = "Sumário executivo do Plano de Desenvolvimento do campo, publicado pela ANP."
_OPERADORA, _INTERPRETE = "pela operadora", "pelo intérprete do teste"
_PA = "Planilha de petrofísica avançada do laboratório (REATE)."
_GQ = "Planilhas de geoquímica da bacia (COT e pirólise) da ANP, no REATE."
_BANCO = "Banco de dados do projeto aberto."

FICHAS: dict[str, dict] = {
    # ------------------------------------------------------------ avaliação de formação (Perfis)
    "av.bruto": _f("Espessura bruta", CALCULADO, "Topo e base do intervalo-alvo.", "Base menos topo, em profundidade medida. "
                   "Em poço inclinado, é maior que a espessura vertical.", "Comparação com o reservatório e o net pay.",
                   "bruto = base − topo"),
    "av.reservatorio": _f("Reservatório", CALCULADO, "Curvas de Vsh e φ calculadas neste intervalo.",
                          "Conta as leituras que passam nos cortes de Vsh e de φ e multiplica pelo passo entre leituras.",
                          "N/G e net pay.", "reservatório = nº de leituras (Vsh ≤ corte e φ ≥ corte) × passo", aprox=True),
    "av.net_pay": _f("Net pay", CALCULADO, "Curvas de Vsh, φ e Sw calculadas neste intervalo.",
                     "Das leituras de reservatório, conta as que têm Sw até o corte e multiplica pelo passo. Muda com o Rw e com "
                     "os cortes escolhidos.", "φ e Sw médias, HPV e médias de vários poços.",
                     "net pay = nº de leituras (reservatório e Sw ≤ corte) × passo", aprox=True),
    "av.ntg": _f("N/G (net to gross)", CALCULADO, "Reservatório deste intervalo.",
                 "Fração das leituras com todas as curvas que é reservatório. Trecho sem dado não entra na conta.",
                 "Volumetria da Modelagem.", "N/G = leituras de reservatório ÷ leituras com dados", aprox=True),
    "av.phi": _f("Porosidade média no net pay", CALCULADO, "Curva de densidade, nêutron ou sônico, conforme o método escolhido.",
                 "Calcula φ em cada leitura e tira a média simples das leituras de net pay. φ fica limitada entre 0 e 0,5.",
                 "HPV, médias de vários poços e volumetria da Modelagem.", "densidade: φ = (ρma − ρb) / (ρma − ρf)",
                 "sônico: φ = (Δt − Δtma) / (Δtf − Δtma)", aprox=True),
    "av.sw": _f("Saturação de água média no net pay", CALCULADO, "Resistividade profunda do perfil, φ calculada e Rw.",
                "Calcula Sw em cada leitura (Archie ou Simandoux) e tira a média simples das leituras de net pay. Depende "
                "diretamente do Rw.", "HPV, médias de vários poços e volumetria da Modelagem.",
                "Archie: Sw = (a·Rw / (φ^m · Rt))^(1/n)", aprox=True),
    "av.vsh": _f("Argilosidade média", CALCULADO, "Curva de raios gama (GR), GR limpo e GR da argila.",
                 "Calcula Vsh em cada leitura e tira a média do intervalo inteiro, não só do net pay.",
                 "Corte de reservatório.", "IGR = (GR − GR limpo) / (GR argila − GR limpo)", "linear: Vsh = IGR", aprox=True),
    "av.hpv": _f("Coluna de hidrocarboneto (HPV)", CALCULADO, "φ e Sw de cada leitura de net pay.",
                 "Soma, leitura a leitura, o espaço poroso ocupado por óleo ou gás. É a altura de hidrocarboneto puro, em metros.",
                 "Comparação entre intervalos e poços.", "HPV = Σ φ · (1 − Sw) · passo", aprox=True),
    "av.qc": _f("Metros com leitura suspeita", CALCULADO, "Cáliper, broca e correção de densidade (DRHO) do perfil.",
                "Soma os metros com poço arrombado e os metros com DRHO alto. A leitura continua na conta: é um aviso. Um metro com "
                "os dois problemas conta duas vezes.", "Só para você julgar a confiança no resultado.",
                "arrombado: cáliper − broca > limite", "DRHO alto: |DRHO| > limite"),
    "av.gr_limpo": _f("GR limpo", APROXIMADO, "Curva de raios gama na janela de referência.",
                      "Sem valor digitado, é o percentil 5 (ou o mínimo) do GR da janela: representa o arenito mais limpo.",
                      "Argilosidade (Vsh)."),
    "av.gr_argila": _f("GR da argila", APROXIMADO, "Curva de raios gama na janela de referência.",
                       "Sem valor digitado, é o percentil 95 (ou o máximo) do GR da janela: representa o folhelho.",
                       "Argilosidade (Vsh)."),
    "av.rho_matriz": _f("Densidade da matriz", APROXIMADO, "Valor típico do SIAPP: 2,65 g/cm³, arenito de quartzo.",
                        "Troque conforme a rocha: calcário 2,71 e dolomito 2,87, ou o valor do laboratório.",
                        "Porosidade por densidade."),
    "av.rho_fluido": _f("Densidade do fluido", APROXIMADO, "Valor típico do SIAPP: 1,0 g/cm³, água doce.",
                        "É o fluido que a ferramenta de densidade enxerga perto da parede do poço, em geral o filtrado da lama.",
                        "Porosidade por densidade."),
    "av.dt_matriz": _f("Δt da matriz", APROXIMADO, "Valor típico do SIAPP: 55,5 µs/pé, arenito.",
                       "Tempo de trânsito da rocha sem poros.", "Porosidade pelo sônico (Wyllie)."),
    "av.dt_fluido": _f("Δt do fluido", APROXIMADO, "Valor típico do SIAPP: 189 µs/pé, água.",
                       "Tempo de trânsito do fluido dos poros.", "Porosidade pelo sônico (Wyllie)."),
    "av.phi_argila": _f("φ da argila", APROXIMADO, "Sem valor digitado, 0: nenhuma correção.",
                        "Porosidade aparente que a argila mostra no perfil. Com ela, o SIAPP desconta a argila da porosidade.",
                        "Porosidade efetiva.", "φe = φ − Vsh · φ da argila"),
    "av.rw": _f("Resistividade da água de formação (Rw)", APROXIMADO, "Ponto de partida do SIAPP: 0,05 ohm·m. Não é dado deste poço.",
                "Escolha pelo gráfico de Pickett, por uma análise de água ou digite. Precisa estar na temperatura da formação.",
                "Saturação de água e, por ela, net pay e HPV."),
    "av.rsh": _f("Resistividade da argila (Rsh)", APROXIMADO, "Curva de resistividade profunda nos intervalos-alvo.",
                 "Sem valor digitado, é a mediana de Rt onde Vsh passa de 0,8. Sem leitura assim, usa os 10% mais argilosos.",
                 "Saturação por Simandoux."),
    "av.a": _f("Fator de tortuosidade (a)", APROXIMADO, "Valor típico do SIAPP: 1.",
               "Constante da equação de Archie. O valor do seu reservatório vem de ensaio elétrico em testemunho.",
               "Saturação de água e gráfico de Pickett."),
    "av.m": _f("Expoente de cimentação (m)", APROXIMADO, "Valor típico do SIAPP: 2.",
               "Expoente da porosidade na equação de Archie. O valor do seu reservatório vem de ensaio elétrico em testemunho.",
               "Saturação de água e gráfico de Pickett."),
    "av.n": _f("Expoente de saturação (n)", APROXIMADO, "Valor típico do SIAPP: 2.",
               "Expoente da saturação na equação de Archie. A forma de Simandoux usada aqui trabalha sempre com n = 2.",
               "Saturação de água."),
    "av.corte_vsh": _f("Corte de Vsh", APROXIMADO, "Valor de partida do SIAPP: 0,5.",
                       "Leitura mais argilosa que isto não conta como reservatório. Ajuste ao seu campo.", "Reservatório e net pay."),
    "av.corte_phi": _f("Corte de φ", APROXIMADO, "Valor de partida do SIAPP: 0,08.",
                       "Leitura menos porosa que isto não conta como reservatório. Ajuste ao seu campo.", "Reservatório e net pay."),
    "av.corte_sw": _f("Corte de Sw", APROXIMADO, "Valor de partida do SIAPP: 0,6.",
                      "Reservatório com mais água que isto não conta como net pay. Ajuste ao seu campo.", "Net pay."),
    "av.qc_cali_pol": _f("Limite de arrombamento", APROXIMADO, "Valor de partida do SIAPP: 1 polegada.",
                         "Diferença entre o cáliper e a broca a partir da qual a leitura é marcada como suspeita.",
                         "Controle de qualidade."),
    "av.qc_drho": _f("Limite do DRHO", APROXIMADO, "Valor de partida do SIAPP: 0,15 g/cm³.",
                     "Correção da ferramenta de densidade a partir da qual a leitura é marcada como suspeita.", "Controle de qualidade."),
    "av.bs_pol": _f("Diâmetro da broca", MEDIDO, "Curva BS do perfil, quando existe.",
                    "Sem a curva e sem valor digitado, o arrombamento não é verificado.", "Controle de qualidade."),
    "av.passo": _f("Passo entre leituras", CALCULADO, "Profundidades da curva de GR.",
                   "Sem valor digitado, é a mediana da distância entre duas leituras do GR.", "Todas as espessuras: cada leitura vale um passo."),
    "av.dist_operadora": _f("Média da operadora", INTERPRETADO, "Curva interpretada pela operadora, no perfil processado do poço.",
                            "Média das leituras no mesmo intervalo, postas nas mesmas profundidades do SIAPP. O SIAPP não sabe que "
                            "parâmetros a operadora usou.", "Só para comparar com a sua avaliação.", por=_OPERADORA),
    "av.media_siapp": _f("Média do SIAPP", CALCULADO, "Curva calculada nesta avaliação.",
                         "Média das leituras do intervalo inteiro. O φ e a Sw daqui não são os do net pay.",
                         "Só para comparar com a operadora.", aprox=True),
    "av.pay_dos_dois": _f("Médias no net pay", CALCULADO, "Curvas do SIAPP (S) e da operadora (O).",
                          "Média das duas curvas nas mesmas leituras: as que o SIAPP marcou como net pay.",
                          "Só para comparar com a operadora.", aprox=True),
    "av.rw_pickett": _f("Rw sugerido pelo gráfico de Pickett", CALCULADO, "Resistividade profunda e φ das leituras limpas do trecho.",
                        "Calcula a resistividade aparente da água em cada leitura limpa e pega o percentil 5, perto dos menores "
                        "valores. Só vale se houver água em algum lugar do trecho.", "Saturação de água, se você usar a sugestão.",
                        "Rwa = Rt · φ^m / a", "Rw = percentil 5 de Rwa", aprox=True),
    # ------------------------------------------------------------ vários poços
    "lote.media": _f("Média dos poços", CALCULADO, "Linhas dos poços desta formação, na mesma tabela.",
                     "Espessuras e HPV: média simples. N/G: metros de reservatório somados ÷ metros com dados somados. φ: ponderada "
                     "pelo net pay. Sw: ponderada pelo volume poroso (φ × net pay).", "Comparação entre formações.",
                     "φ média = Σ (φ · net pay) ÷ Σ net pay", "Sw média = Σ (Sw · φ · net pay) ÷ Σ (φ · net pay)", aprox=True),
    # ------------------------------------------------------------ plugs de testemunho
    "tc.prof": _f("Profundidade do plug", MEDIDO, "Planilha de petrofísica do laboratório.", "Profundidade do testemunho, sem ajuste.",
                  "Comparação com o perfil na mesma profundidade."),
    "tc.prof_perfil": _f("Profundidade no perfil", CALCULADO, "Profundidade do plug e deslocamento do testemunho.",
                         "Soma o deslocamento encontrado ao casar o gama do testemunho com o GR do perfil. Sem deslocamento, é a "
                         "mesma do plug.", "Onde a porosidade do perfil é lida.", "prof. no perfil = prof. do plug + deslocamento"),
    "tc.phi_plug": _f("Porosidade do plug", MEDIDO, "Planilha de petrofísica do laboratório.", _LIDO,
                      "Referência para a porosidade do perfil."),
    "tc.phi_perfil": _f("Porosidade do perfil", CALCULADO, "Curva de φ desta avaliação.",
                        "Lida perto da profundidade do plug, a até 0,3 m.", "Comparação com o plug.", aprox=True),
    "tc.dif": _f("Diferença", CALCULADO, "Porosidade do perfil e do plug.",
                 "Perfil menos plug, em pontos percentuais. Os dois medem volumes de rocha diferentes.",
                 "Diferença média, erro absoluto médio e RMSE.", "diferença = φ perfil − φ plug", aprox=True),
    "tc.k": _f("Permeabilidade do plug", MEDIDO, "Planilha de petrofísica do laboratório.", _LIDO, _FICHA),
    # ------------------------------------------------------------ curvas do gráfico
    "curva.medida": _f("Curva do perfil", MEDIDO, "Arquivo de perfil do poço (DLIS, LIS ou LAS).",
                       "Leitura da ferramenta como está no arquivo. Com o gráfico afastado, o desenho mostra menos pontos que o arquivo.",
                       "Gráfico e avaliação de formação."),
    "curva.calculada": _f("Curva calculada", CALCULADO, "Avaliação de formação mostrada no gráfico.",
                          "Calculada em cada leitura, só dentro dos intervalos-alvo.", "Resumo da avaliação.", aprox=True),
    # ------------------------------------------------------------ cadastro da ANP
    "anp.prof_sondador": _f("Profundidade do sondador", MEDIDO, _CADASTRO, "Medida pela sonda, em profundidade medida. " + _LIDO,
                            "Fundo do poço quando não há AGP nem formulário."),
    "anp.prof_vertical": _f("Profundidade vertical", MEDIDO, _CADASTRO, _LIDO, _FICHA),
    "anp.mesa": _f("Mesa rotativa", MEDIDO, _CADASTRO, "Altura da mesa acima do nível do mar. " + _LIDO,
                   "Cotas da Correlação e da Modelagem, quando o AGP não traz a mesa."),
    "anp.cota": _f("Cota do terreno", MEDIDO, _CADASTRO, _LIDO, _FICHA),
    "anp.sem_campo": _f("Sem campo no cadastro", MEDIDO, _CADASTRO, "O cadastro não liga este poço a um campo de produção. É comum em "
                        "poço exploratório.", "Sem o campo, o SIAPP não tem como buscar a produção do poço."),
    "anp.coordenadas": _f("Coordenadas", MEDIDO, _CADASTRO, "Latitude e longitude como a ANP publica, no datum indicado.",
                          "Mapa, distâncias da Correlação e posição na Modelagem."),
    # ------------------------------------------------------------ AGP
    "agp.prof_final": _f("Profundidade final (sondador)", MEDIDO, "Arquivo de dados gerais do poço (AGP) da ANP.", _LIDO,
                         "Fundo do poço na Correlação e na Modelagem."),
    "agp.mesa": _f("Mesa rotativa", MEDIDO, "Arquivo de dados gerais do poço (AGP) da ANP.",
                   "Altura da mesa acima do nível do mar. " + _LIDO, "Transforma profundidade em cota na Correlação e na Modelagem."),
    "agp.cota": _f("Cota altimétrica", MEDIDO, "Arquivo de dados gerais do poço (AGP) da ANP.", _LIDO, _FICHA),
    "agp.topo": _f("Topo da unidade", INTERPRETADO, "Arquivo de dados gerais do poço (AGP) da ANP.",
                   "Escolhido pelo geólogo da operadora. Em poço inclinado, o SIAPP mostra a profundidade medida, a mesma do perfil.",
                   _TOPOS, por=_OPERADORA),
    "agp.base": _f("Base da unidade", INTERPRETADO, "Arquivo de dados gerais do poço (AGP) da ANP.",
                   "Escolhida pelo geólogo da operadora.", _TOPOS, por=_OPERADORA),
    "agp.fonte": _f("Fonte do topo", MEDIDO, "Arquivo de dados gerais do poço (AGP) da ANP.",
                    "Diz de onde veio o topo, como o AGP registra: perfil, amostra de calha. \"AGP antigo\" é o arquivo de texto da "
                    "época da Petrobras: os topos são os mesmos, só o registro muda.", _FICHA),
    "agp.qualidade": _f("Qualidade do topo", INTERPRETADO, "Arquivo de dados gerais do poço (AGP) da ANP.",
                        "É a nota de confiança no topo. Bom: o intérprete confia. Regular: alguma dúvida. Questionável: confira no perfil "
                        "antes de usar. Inferido: deduzido, não observado. Dado não revisto: a ANP ainda não revisou.", _FICHA,
                        por="pelo intérprete do AGP"),
    # ------------------------------------------------------------ topos por fonte
    "topo.agp": _f("Topo pelo AGP", INTERPRETADO, "Arquivo de dados gerais do poço (AGP) da ANP.",
                   "Escolhido pelo geólogo da operadora.", _TOPOS, por=_OPERADORA),
    "topo.transcrito": _f("Topo transcrito", INTERPRETADO, "Documento do poço, transcrito por você ou pela comunidade.",
                          "Quem escolheu o topo foi o autor do documento, em geral a operadora. Você ou alguém da comunidade só "
                          "copiou o valor. Confira na página indicada.", _TOPOS, por="pelo autor do documento"),
    "topo.rfp": _f("Topo pelo formulário", INTERPRETADO, _RFP, "Topo constatado, informado pela operadora.", _TOPOS,
                      por=_OPERADORA),
    "topo.calha": _f("Topo pela calha", APROXIMADO, "Descrição das amostras de calha no acompanhamento geológico (PAG).",
                     "Primeira amostra descrita na formação. O topo real fica entre ela e a amostra de cima.", _TOPOS),
    "topo.diferenca": _f("Diferença entre as fontes", CALCULADO, "Topos da mesma unidade nas fontes ao lado.",
                         "Topo mais fundo menos topo mais raso.", "Destaca as unidades que precisam de conferência.",
                         "diferença = maior topo − menor topo"),
    # ------------------------------------------------------------ formulários da ANP
    "form.prof_sondador": _f("Profundidade final (sondador)", MEDIDO, _RFP, "Medida pela sonda. " + _LIDO,
                             "Fundo do poço quando não há AGP."),
    "form.prof_perfil": _f("Profundidade final (perfil)", MEDIDO, _RFP, "Medida pela perfilagem. " + _LIDO, _FICHA),
    "form.mesa": _f("Mesa rotativa", MEDIDO, _RFP, _LIDO, "Cotas da Correlação e da Modelagem quando não há AGP."),
    "form.elevacao": _f("Elevação do terreno", MEDIDO, _RFP, _LIDO, _FICHA),
    "form.prevista": _f("Profundidade prevista", INTERPRETADO, _RFP, "Previsão da operadora antes de perfurar.", _FICHA,
                      por=_OPERADORA),
    "form.coordenadas": _f("Coordenadas", MEDIDO, _RFP, _LIDO, _FICHA),
    "form.topo_previsto": _f("Topo previsto", INTERPRETADO, _RFP, "Previsão da operadora antes de perfurar.", "Diferença ao lado.",
                      por=_OPERADORA),
    "form.topo_constatado": _f("Topo constatado", INTERPRETADO, _RFP, "Topo que a operadora escolheu depois de perfurar.", _TOPOS,
                      por=_OPERADORA),
    "form.topo_cota": _f("Cota do topo", MEDIDO, _RFP, "Profundidade em relação ao nível do mar; negativa abaixo dele. " + _LIDO,
                         "Correlação e Modelagem, quando o RFP é a fonte do topo."),
    "form.topo_diferenca": _f("Diferença", CALCULADO, "Topo previsto e topo constatado do formulário.",
                              "Positiva quando o topo veio mais fundo que o previsto.", _FICHA, "diferença = constatado − previsto"),
    "form.valor": _f("Valor do formulário", MEDIDO, _RFP, _LIDO, _FICHA),
    "form.teste_pressao": _f("Pressão estática", MEDIDO, _RFP, "Lida em kgf/cm². Os psi ao lado são só conversão.",
                             "Gráfico de pressões × profundidade.", "psi = kgf/cm² × 14,2233"),
    "form.temperatura": _f("Temperatura", MEDIDO, _RFP, "Lida em °F; os °C ao lado são só conversão. A coluna ao lado diz se foi lida "
                           "no poço ou extrapolada.", "Referência para escolher o Rw na avaliação.", "°C = (°F − 32) × 5 / 9"),
    "form.intervalo": _f("Intervalo", INTERPRETADO, _RFP, "Escolhido pela operadora.", _FICHA, por=_OPERADORA),
    # ------------------------------------------------------------ pressões
    "pr.prof": _f("Profundidade do ponto", MEDIDO, "Teste a cabo, formulário da ANP ou TFR, conforme a coluna Origem.",
                  "Profundidade medida do registrador ou da sonda.", "Gráfico e gradiente."),
    "pr.pressao": _f("Pressão da formação", MEDIDO, "Teste a cabo, formulário da ANP ou TFR, conforme a coluna Origem.",
                     "Como o documento traz.", "Gráfico, gradiente e contato entre fluidos.", "psi = kgf/cm² × 14,2233"),
    "pr.lama": _f("Pressão da lama", CALCULADO, "Registro de pressão do teste a cabo (DLIS).",
                  "Mediana dos primeiros 15 segundos da estação, com a sonda ainda na lama.", "Gráfico de pressões."),
    "pr.gradiente": _f("Gradiente de pressão", CALCULADO, "Pontos que você marcou no grupo.",
                       "Reta de mínimos quadrados de pressão por profundidade. A densidade é a do fluido que daria essa reta. Usa "
                       "profundidade medida: em poço inclinado, o gradiente sai menor que o real.",
                       "Fluido compatível e contato.", "p = b · z + c", "densidade = b × 10 (g/cm³)"),
    "pr.contato": _f("Contato provável", CALCULADO, "Retas dos grupos A e B.", "Profundidade em que as duas retas se cruzam. Vale se os "
                     "dois grupos estão no mesmo reservatório.", _FICHA, "z = (c_B − c_A) / (b_A − b_B)"),
    # ------------------------------------------------------------ teste de formação
    "tfr.estatica": _f("Pressão estática extrapolada", INTERPRETADO, _TFR,
                       "O intérprete do teste prolongou a curva de pressão até a formação em repouso.",
                       "Gráfico de pressões × profundidade e gradiente.", por=_INTERPRETE),
    "tfr.medido": _f("Medida do teste", MEDIDO, _TFR, _LIDO, _FICHA),
    "tfr.interpretado": _f("Resultado da interpretação do teste", INTERPRETADO, _TFR,
                           "Saiu do modelo que o intérprete ajustou à curva de pressão. O SIAPP não refaz esse ajuste.", _FICHA,
                      por=_INTERPRETE),
    "tfr.adotado": _f("Parâmetros adotados", INTERPRETADO, _TFR, "Espessura, φ e Sw que o intérprete usou no ajuste.",
                      "Base da permeabilidade mostrada no relatório.", por=_INTERPRETE),
    # ------------------------------------------------------------ PVT
    "pvt.psat": _f("Pressão de saturação", CALCULADO, _PVT,
                   "É a pressão do estágio com o maior Bo da tabela: abaixo dela, o óleo começa a soltar gás.",
                   "Viabilidade e linha tracejada dos gráficos."),
    "pvt.na_saturacao": _f("Propriedades na saturação", MEDIDO, _PVT, "Lidas no estágio da pressão de saturação.", _FICHA),
    "pvt.co": _f("Compressibilidade do óleo", CALCULADO, _PVT,
                 "Variação do Bo entre o estágio mais alto da tabela e o de saturação.", _FICHA,
                 "co = −(ΔBo / Δp) ÷ Bo médio dos dois estágios"),
    "pvt.medido": _f("Valor da análise PVT", MEDIDO, _PVT, _LIDO, "A Viabilidade interpola esta tabela na pressão do reservatório."),
    "pvt.composicao": _f("Composição do fluido", MEDIDO, "Relatório de análise PVT do poço, ensaio de liberação flash.", _LIDO, _FICHA),
    # ------------------------------------------------------------ PAG
    "pag.topo_calha": _f("Topo pela calha", APROXIMADO, "Descrição das amostras de calha (PAG).",
                         "Primeira amostra descrita na formação. O topo real fica entre ela e a amostra de cima.", _TOPOS),
    "pag.acima": _f("Última amostra acima", MEDIDO, "Descrição das amostras de calha (PAG).",
                    "Última amostra ainda na formação de cima.", "Mostra a incerteza do topo pela calha."),
    "pag.rfp": _f("Topo do formulário", INTERPRETADO, _RFP, "O topo constatado mais próximo, a até 10 m.", "Só para comparar com a calha.",
                      por=_OPERADORA),
    "pag.gas": _f("Gás total máximo", MEDIDO, "Registro de gás na lama (PAG).", "Maior leitura de gás dentro da zona.", "Indício de "
                  "intervalo com gás ou óleo."),
    "pag.vezes_fundo": _f("Vezes acima do fundo", CALCULADO, "Registro de gás na lama (PAG).",
                          "Gás máximo da zona dividido pelo fundo, que é a mediana do gás do poço. Uma zona tem mais de 3 vezes o fundo "
                          "em pelo menos 2 m.", "Escolha das zonas desta lista.", "vezes = gás máximo ÷ mediana do poço"),
    "pag.haworth": _f("Razões de Haworth", CALCULADO, "Cromatografia do gás na lama (PAG), C1 a C5.",
                      "Usa a média de cada gás na zona. A leitura (gás, óleo…) segue as faixas de Haworth (1985): é indício.",
                      _FICHA, "Wh = 100 · (C2+C3+C4+C5) ÷ (C1+C2+C3+C4+C5)", "Bh = (C1+C2) ÷ (C3+C4+C5)"),
    "pag.salinidade": _f("Salinidade da lama", MEDIDO, "Acompanhamento geológico do poço (PAG).", _LIDO, "Rw equivalente ao lado."),
    "pag.rw75": _f("Rw equivalente a 75 °F", CALCULADO, "Salinidade da lama (PAG).",
                   "Correlação de Bateman e Konen (1977) para uma solução só de NaCl. É da lama, não da água da formação.",
                   "Referência na avaliação de perfis.", "Rw = 0,0123 + 3647,5 ÷ ppm^0,955", aprox=True),
    "pag.amostras": _f("Contagem de amostras", CALCULADO, "Descrição das amostras de calha (PAG).",
                       "Conta as amostras com cada rocha principal. A porcentagem é das amostras, não dos metros.", _FICHA),
    # ------------------------------------------------------------ sísmica de poço
    "ck.md": _f("Profundidade medida", MEDIDO, "Cabeçalho de cada traço do SEG-Y da sísmica de poço.", _LIDO, "Tempo × profundidade."),
    "ck.tvd": _f("Profundidade abaixo do datum sísmico", CALCULADO, "Profundidade vertical, mesa e datum do SEG-Y.",
                 "Tira da vertical a distância entre a mesa e o datum.", "Velocidades.", "TVD do datum = TVD − (mesa − datum)"),
    "ck.tempo": _f("Tempo vertical", CALCULADO, "Tempo de chegada (pick), afastamento da fonte e correção do SEG-Y.",
                   "Endireita o raio, tratado como reta, e soma a correção da fonte ao datum.", "TWT e velocidades.",
                   "Tv = Tt · dz ÷ √(dz² + afastamento²)", "tempo vertical = Tv + correção"),
    "ck.twt": _f("Tempo de ida e volta (TWT)", CALCULADO, "Tempo vertical ao lado.", "O dobro do tempo vertical, em milissegundos.",
                 "Cursor da aba Perfis e ligação com a sísmica.", "TWT = 2 × tempo vertical × 1000"),
    "ck.vmed": _f("Velocidade média", CALCULADO, "Profundidade e tempo vertical do mesmo nível.", "Do datum até o nível.", _FICHA,
                  "Vméd = TVD do datum ÷ tempo vertical"),
    "ck.vint": _f("Velocidade intervalar", CALCULADO, "Dois níveis vizinhos.", "Só do trecho entre o nível de cima e este.", _FICHA,
                  "Vint = Δ TVD ÷ Δ tempo vertical"),
    "ck.referencias": _f("Referências da aquisição", MEDIDO, "Cabeçalho do SEG-Y da sísmica de poço.", _LIDO,
                         "Tempo vertical e profundidade abaixo do datum."),
    # ------------------------------------------------------------ sismograma sintético
    "si.twt": _f("Tempo de ida e volta do topo", CALCULADO, "Sônico do poço e, quando há, a tabela da sísmica de poço.",
                 "Soma o tempo de cada meio pé do sônico, na vertical, e corrige para passar pelos níveis da sísmica de poço. Sem ela, conta "
                 "a partir do topo do perfil.", "Posição do topo no sismograma.", "TWT = Σ 2.000 · Δz ÷ V"),
    "si.z": _f("Impedância acústica", CALCULADO, "Sônico e densidade do poço.",
               "Densidade vezes velocidade. Aqui, a média dos 10 m acima ou abaixo do topo.", "Coeficiente de reflexão.", "Z = ρ · V",
               "V = 304.800 ÷ Δt"),
    "si.r": _f("Coeficiente de reflexão do topo", CALCULADO, "Impedâncias ao lado.",
               "Positivo quando a rocha de baixo tem impedância maior. Quanto mais longe de zero, mais forte o reflexo.",
               "Força esperada do topo na sísmica.", "R = (Z₂ − Z₁) ÷ (Z₂ + Z₁)"),
    "si.reflexo": _f("Reflexo no sismograma", CALCULADO, "Sismograma sintético desta tela.",
                     "O pico ou o vale mais forte a até um quarto de período do topo. Forte: ao menos 50% do maior reflexo do trecho; "
                     "média: ao menos 20%. Os dois limites são escolha do SIAPP. Camadas vizinhas somam no mesmo reflexo.",
                     "Dizer se dá para seguir o topo na sísmica.", aprox=True),
    "si.resolucao": _f("Espessura mínima", CALCULADO, "Velocidade nos 10 m abaixo do topo e a frequência escolhida.",
                       "Um quarto do comprimento de onda. Camada mais fina que isso não separa o topo da base.",
                       "Saber que camada a sísmica consegue mostrar.", "λ ÷ 4 = V ÷ (4 · f)", aprox=True),
    # ------------------------------------------------------------ poços na linha sísmica, em tempo
    "am.distancia": _f("Distância da linha", CALCULADO, "Coordenadas do poço no cadastro da ANP e as da linha, no sistema que você informou.",
                       "Da cabeça do poço até o traço mais próximo. Poço inclinado sai do lugar em profundidade.", "Escolher que poços entram na linha."),
    "am.tempo": _f("Tempo do poço", MEDIDO, "Sísmica de poço, em SEG-Y ou na tabela “Dados de referência sísmica” do AGP.",
                   "Medido quando a tabela é do próprio poço; aproximado quando vem de outro. O AGP não diz se o tempo é só de ida: o SIAPP decide pela "
                   "velocidade média e dobra o de ida. Tempo que não cresce com a profundidade fica de fora.",
                   "Colocar os topos e o sismograma na linha sísmica.", "ida e volta = 2 × ida"),
    "am.fonte": _f("De onde vem o tempo", INFORMADO, "A tabela do próprio poço; sem ela, a do poço que você escolher.",
                   "Até você trocar, vale a do poço mais perto, a no máximo 20 km. A tabela emprestada entra pela profundidade vertical.",
                   "Tempo dos topos na linha."),
    "am.erro": _f("Quanto pode errar", CALCULADO, "As tabelas de tempo dos poços deste projeto.",
                  "Compara as tabelas duas a duas, na mesma profundidade vertical, e mostra a maior diferença entre poços tão próximos quanto este e "
                  "o que emprestou. Tabela que ainda precisa de conferência não entra.", "Barra vertical dos topos na linha.",
                  "metros = ms × velocidade média ÷ 2.000", aprox=True),
    "am.ajuste": _f("Ajuste do tempo", INTERPRETADO, "Você, ao comparar o poço com a linha.",
                    "Soma o mesmo tempo a todos os poços desta linha. Serve quando o zero do tempo da linha não é o mesmo do poço. Fica guardado com o "
                    "nome de quem usa o SIAPP.", "Topos e sismograma nesta linha.", por="por você"),
    "am.semelhanca": _f("Semelhança", CALCULADO, "Sismograma do poço e os traços da linha ao lado dele.",
                        "Correlação entre as duas curvas no trecho comparado, com o ajuste atual. Um número alto por si só não prova a amarração: "
                        "reflexos se repetem, e mais de um ajuste pode dar valores parecidos.", "Ajudar a escolher o ajuste.",
                        "soma(s · t) ÷ √(soma(s²) · soma(t²)), sem as médias", aprox=True),
    # ------------------------------------------------------------ temperatura no mapa
    "tp.fundo": _f("Temperatura no fundo do poço", INTERPRETADO, "AGP do poço, temperatura extrapolada em perfilagem.",
                   "A leitura mais funda. Lida em °F e só convertida para °C. O AGP diz se ela foi corrigida para o equilíbrio ou se é dado não "
                   "revisto.", "Gradiente e mapa de temperatura.", "°C = (°F − 32) × 5 / 9", por=_OPERADORA),
    "tp.gradiente": _f("Gradiente geotérmico", CALCULADO, "Temperatura no fundo do poço e a temperatura do terreno que você informou.",
                       "Quanto a temperatura sobe por quilômetro, do terreno até a leitura mais funda. Não é o gradiente escrito no AGP, que conta desde "
                       "0 °F.", "Mapa de temperatura.", "G = (T − Ts) ÷ z × 1000", aprox=True),
    "tp.mediana": _f("Mediana da bacia", CALCULADO, "Poços desta bacia que estão no mapa.",
                     "Metade dos poços fica abaixo e metade acima.", "Comparar bacias.", aprox=True),
    "tp.faixa": _f("Metade dos poços entre", CALCULADO, "Poços desta bacia que estão no mapa.",
                   "De 25% a 75% dos poços, em ordem. Só com 4 poços ou mais.", "Ver quanto o valor varia na bacia.", aprox=True),
    "tp.reta": _f("Temperatura do terreno pela reta", CALCULADO, "Todas as leituras da bacia que estão no mapa.",
                  "Onde a reta de temperatura por profundidade cruza a superfície. Só com 10 poços ou mais e 1.000 m de diferença entre a leitura mais "
                  "rasa e a mais funda.", "Conferir a temperatura do terreno que você informou.", "T = Ts + G · z", aprox=True),
    # ------------------------------------------------------------ rocha geradora
    "rg.medida": _f("Análise de laboratório da amostra", MEDIDO, _GQ, "O valor é o da planilha. Na conta não entram Tmax fora de 380 a "
                    "600 °C nem IH acima de 1.200, que são impossíveis.", "Contas da Rocha geradora, Mapa e Perfis."),
    "rg.formacao": _f("Formação da amostra", INTERPRETADO, "Topos do poço: AGP, transcrito, RFP ou calha, na ordem do projeto.",
                      "O SIAPP procura a unidade mais fina que contém a profundidade da amostra. A planilha da ANP não diz a formação.",
                      "Agrupa as amostras da Rocha geradora.", por="por quem marcou os topos"),
    "rg.amostras": _f("Amostras e poços", CALCULADO, _GQ, "Conta as amostras do tipo escolhido que caem nesta formação.",
                      "Julgar se há medida bastante."),
    "rg.cot": _f("COT típico", CALCULADO, _GQ, "Metade das amostras tem mais que isso e metade tem menos (é a mediana). COT é a quantidade de "
                 "matéria orgânica da rocha. Calha mistura rochas vizinhas e costuma baixar o COT.", "Comparar as formações; Mapa."),
    "rg.cot_acima": _f("Amostras ricas em matéria orgânica", CALCULADO, _GQ, "Quantas amostras têm COT igual ou maior que o limite que você escolheu.",
                       "Comparar as formações.", "100 × nº de amostras com COT ≥ limite ÷ nº de amostras com COT"),
    "rg.ih": _f("IH típico", CALCULADO, _GQ, "Metade das amostras tem mais que isso e metade tem menos (é a mediana). Cai à medida que a rocha gera petróleo.",
                "Comparar as formações; Mapa.", "IH = 100 × S2 ÷ COT (já vem na planilha)"),
    "rg.tmax": _f("Tmax típico", CALCULADO, _GQ, "Metade das amostras tem mais que isso e metade tem menos (é a mediana). Só entram as com S2 suficiente.",
                  "Comparar os poços."),
    "rg.tm_acima": _f("Amostras que já esquentaram", CALCULADO, _GQ, "Quantas amostras têm Tmax igual ou maior que o limite que você escolheu. Só "
                      "entram as que têm S2 igual ou maior que o mínimo: com pouco S2, o Tmax não é confiável.",
                      "Ver onde a rocha aqueceu; Mapa.", "100 × nº com Tmax ≥ limite ÷ nº com Tmax e S2 ≥ mínimo"),
    "rg.corte": _f("Os seus limites", INFORMADO, "Você, nesta tela. Os sugeridos são COT 1%, Tmax 435 °C e S2 1 mg/g.",
                   "São pontos de partida. O valor certo muda com o tipo de matéria orgânica e com a bacia.",
                   "Tabela, Mapa, ficha do poço e Perfis desta bacia."),
    "rg.conclusao": _f("A sua conclusão", INTERPRETADO, "Você, na tela Rocha geradora.", "O SIAPP mostra as medidas e não decide.",
                       "Mapa e ficha do poço.", por="por você"),
    # ------------------------------------------------------------ CO₂ e hidrogênio
    "ar.poco": _f("Poços da formação", CALCULADO, "Topos que valem no projeto (AGP, transcrito, RFP ou calha).", "Conta os poços que têm o topo desta "
                  "formação. Só os que chegam à base dizem a espessura.", "Julgar se há poço bastante."),
    "ar.prof": _f("Profundidade do topo", INTERPRETADO, "Topos que valem no projeto (AGP, transcrito, RFP ou calha).", "O valor do meio entre os poços. "
                  "É vertical quando o poço tem arquivo direcional, e contada da mesa rotativa.", "Pressão, temperatura e critérios de CO₂ e hidrogênio.",
                  por="por quem marcou os topos"),
    "ar.res": _f("Espessura de reservatório", CALCULADO, "Litologia descrita no AGP.", "Soma as camadas de arenito, areia, conglomerado, calcarenito, "
                 "dolomito e coquina dentro da formação. É o valor do meio entre os poços que chegam à base.", "Critérios e capacidade de CO₂."),
    "ar.selo": _f("Rocha selante acima", CALCULADO, "Litologia descrita no AGP.", "Soma folhelho, argilito, anidrita e sal logo acima de uma camada de "
                  "reservatório da formação, até a próxima rocha-reservatório. Vale a melhor camada do poço que tem 10 m ou mais de reservatório embaixo do selo.",
                  "Critérios de CO₂ e hidrogênio."),
    "ar.phi": _f("Porosidade", MEDIDO, "Plugs e ensaios de laboratório.", "Primeiro o valor do meio de cada poço, depois o valor do meio entre os poços. Sem "
                 "ensaio, vale a avaliação de perfis. Quem corta testemunho escolhe a melhor rocha, e isso puxa o valor para cima.",
                 "Critérios e capacidade de CO₂."),
    "ar.k": _f("Permeabilidade", MEDIDO, "Plugs e ensaios de laboratório.", "Primeiro o valor do meio de cada poço, depois o valor do meio entre os poços. Plugs "
               "verticais ficam de fora. Sem ensaio, vale a do teste de formação.", "Critérios de CO₂ e hidrogênio."),
    "ar.sal": _f("Salinidade da água", MEDIDO, "Água recuperada em teste de formação ou a cabo (AGP).", "Só entra amostra de água sem lama. Se não houver, "
                 "entram as que vieram com lama, e o valor aparece como aproximado.", "Critérios de CO₂ e hidrogênio."),
    "ar.p": _f("Pressão no topo da formação", CALCULADO, "Pressões medidas nos poços.", "Leva as medidas ao topo da formação pelo gradiente de cada uma.",
               "Densidade do CO₂ e do hidrogênio; critérios.", "P = 1,01 bar + gradiente × profundidade", aprox=True),
    "ar.gp": _f("Gradiente de pressão", CALCULADO, "Pressões medidas nos poços.", "Quanto a pressão cresce por metro. Água doce dá 9,8 kPa/m.",
                "Critério de CO₂.", "gradiente = (P − 1,01 bar) ÷ profundidade"),
    "ar.t": _f("Temperatura no topo da formação", CALCULADO, "Temperaturas lidas nos poços.", "Leva as leituras ao topo da formação pelo gradiente da bacia.",
               "Densidade do CO₂ e do hidrogênio; critérios.", "T = temperatura do terreno + gradiente × profundidade", aprox=True),
    "ar.estado": _f("Como o CO₂ fica", CALCULADO, "Pressão e temperatura no topo da formação.", "Compara com o ponto crítico do CO₂: 73,8 bar e 31 °C. Acima dos "
                    "dois ele é supercrítico: denso como um líquido.", "Critério de CO₂.", aprox=True),
    "ar.rocha": _f("Rocha do reservatório", CALCULADO, "Litologia descrita no AGP.", "Compara os metros de arenito com os de carbonato em todos os poços.",
                   "Critério de hidrogênio e eficiência da capacidade de CO₂."),
    "ar.situacao": _f("Quantos critérios estão a favor", CALCULADO, "As medidas desta formação e os limites publicados, que você pode mudar.", "Conta os "
                      "critérios a favor. Não é nota nem veredito: um só critério ruim pode bastar para descartar.", "Comparar as formações.", aprox=True),
    "ar.densidade": _f("Densidade no reservatório", CALCULADO, "Pressão e temperatura no topo da formação.", "Equação de Peng-Robinson com a correção de volume "
                       "de Peneloux. Erra até cerca de 7% no CO₂ e 5% no hidrogênio.", "Capacidade de CO₂ e energia do hidrogênio.", aprox=True),
    "ar.energia": _f("Energia do hidrogênio", CALCULADO, "Densidade do hidrogênio no reservatório.", "Energia que cabe em um metro cúbico de poro cheio de "
                     "hidrogênio. Parte dele fica como colchão e não volta.", "Só mostrado nesta tela.", "energia = densidade × 33,33 kWh/kg", aprox=True),
    "ar.capacidade": _f("Capacidade de CO₂ por área", CALCULADO, "Espessura de reservatório, porosidade e densidade desta formação.", "Método do Departamento "
                        "de Energia dos Estados Unidos (Goodman e outros, 2011). A eficiência diz que parte do poro o CO₂ consegue ocupar.",
                        "Só mostrado nesta tela.", "massa por km² = espessura × porosidade × densidade × eficiência", aprox=True),
    "ar.limite": _f("Limites", INFORMADO, "Trabalhos publicados, indicados na linha.", "São pontos de partida. O que você mudar vale em todas as bacias deste "
                    "projeto.", "Critérios de CO₂ e hidrogênio."),
    "ar.conclusao": _f("A sua conclusão", INTERPRETADO, "Você, na tela CO₂ e hidrogênio.", "O SIAPP mostra as medidas e não decide.",
                       "Tabela das formações e arquivo exportado.", por="por você"),
    # ------------------------------------------------------------ geoquímica e petrofísica
    "geo.valor": _f("Análise geoquímica", MEDIDO, "Planilha de geoquímica do laboratório.", _LIDO, _FICHA),
    "geo.leitura": _f("Leitura da origem do gás", CALCULADO, "δ¹³C do metano, ao lado.",
                      "O SIAPP aplica as faixas de Schoell (1983) e Whiticar (1999). É indício, não prova.", _FICHA),
    "plug.valor": _f("Ensaio em plug", MEDIDO, "Planilha de petrofísica básica do laboratório.", _LIDO,
                     "A porosidade é comparada com a da avaliação, em Perfis."),
    "plug.gama": _f("Gama do testemunho", MEDIDO, "Planilha COREGAMA do laboratório.", _LIDO,
                    "Casar a profundidade do testemunho com a do perfil."),
    "pa.medido": _f("Ensaio especial em plug", MEDIDO, _PA, _LIDO, _FICHA),
    "pa.k": _f("Permeabilidade absoluta da amostra", MEDIDO, _PA, "Muitas planilhas escrevem % no título desta coluna. O valor é em mD: os mesmos "
               "ensaios aparecem em outra planilha com mD.", _FICHA),
    "pa.extremo": _f("Maior pressão do ensaio", MEDIDO, _PA, "O ponto de maior pressão da curva medida.", _FICHA),
    "pa.inicio": _f("Saturação no começo do ensaio", MEDIDO, _PA, "Do fluido que entra, no primeiro ponto da curva. Com água entrando, é a água que já "
                    "estava presa na rocha.", _FICHA),
    "pa.kr": _f("Maior permeabilidade relativa", MEDIDO, _PA, "A de quem sai é lida no primeiro ponto da curva, e a de quem entra, no último. Em % da "
                "permeabilidade absoluta da amostra.", _FICHA),
    "pa.sobra": _f("O que sobra na rocha", CALCULADO, _PA, "Saturação do fluido que sai no fim do ensaio. É o que não foi possível empurrar.", _FICHA,
                   "sobra = 100 − saturação final do fluido que entra"),
    "pa.s_de": _f("Saturação na maior pressão", MEDIDO, _PA,
                  "Entre parênteses, de que fluido ela é. A planilha não diz, e o SIAPP deduz pelo sentido da curva. A do fluido que molha a rocha cai quando a pressão sobe; a do outro sobe.", _FICHA),
    "pa.entrada": _f("Pressão de entrada", INTERPRETADO, _PA, "Pressão em que o mercúrio começa a entrar de verdade nos poros, escolhida pelo laboratório na "
                     "curva.", _FICHA, por="pelo laboratório"),
    "pa.amn": _f("a, m e n", MEDIDO, _PA, "Ajustados pelo laboratório às resistividades medidas no plug. " + _LIDO,
                 "Sugestão na avaliação de formação, em Perfis, se você aceitar."),
    "pa.avisos": _f("Avisos", CALCULADO, "Os pontos da própria curva.", "Quantas coisas estranhas o SIAPP achou no ensaio: curva que volta, saturação "
                    "impossível, fluxo que não combina. O valor não é corrigido.", "Só para você julgar o ensaio."),
    # ------------------------------------------------------------ dados transcritos e curvas do poço
    "fato.valor": _f("Dado transcrito", MEDIDO, "Página do documento indicada em Fonte.",
                     "Alguém leu na página e digitou, com ou sem ajuda do OCR. Confira na imagem antes de usar.",
                     "Topos e intervalos-alvo entram na Correlação, na Modelagem e na avaliação."),
    "ficha.curvas": _f("Curvas do poço", MEDIDO, "Perfis baixados e já abertos no projeto.",
                       "Conta as curvas de cada família e mostra a menor e a maior profundidade com leitura.", "Aba Perfis."),
    # ------------------------------------------------------------ produção
    "prod.oleo": _f("Óleo produzido", CALCULADO, _PROD, _SOMA, "Viabilidade e fração já produzida do campo.", "óleo = Σ óleo de cada mês"),
    "prod.gas": _f("Gás produzido", CALCULADO, _PROD, "Gás associado mais gás não associado. " + _SOMA, "Viabilidade.",
                   "gás = Σ (associado + não associado)"),
    "prod.gas_parte": _f("Gás produzido, por tipo", CALCULADO, _PROD, _SOMA, "Total de gás do campo."),
    "prod.agua": _f("Água produzida", CALCULADO, _PROD, _SOMA, "Viabilidade, no espaço poroso liberado."),
    "prod.condensado": _f("Condensado produzido", CALCULADO, _PROD, _SOMA, _FICHA),
    "prod.injecao": _f("Volume injetado", CALCULADO, _PROD, _SOMA, "Viabilidade, no espaço poroso liberado."),
    "prod.pocos": _f("Contagem de poços", CALCULADO, _PROD, "Poços diferentes com ao menos um registro no período.", "Só mostrado aqui."),
    "prod.ultimo": _f("Último mês", MEDIDO, _PROD, "Valores do mês mais recente já baixado.", "Só mostrado aqui."),
    "prod.mensal": _f("Produção de cada mês", MEDIDO, _PROD, "Um ponto por mês, como a ANP publica para o poço.", _FICHA),
    "prod.periodo": _f("Período", CALCULADO, _PROD, "Do primeiro ao último mês com registro.", "Diz a que meses a soma se refere."),
    "pd.in_place": _f("Volume in place", INTERPRETADO, _PD, "Estimativa da operadora para o volume original no reservatório. Não é o que dá "
                      "para produzir.", "Viabilidade e fração já produzida.", por=_OPERADORA),
    "pd.produzido": _f("Produção acumulada", MEDIDO, _PD, "Acumulado desde o início do campo até a data indicada. " + _LIDO,
                       "Viabilidade e fração já produzida."),
    "pd.valor": _f("Dado do Plano de Desenvolvimento", MEDIDO, _PD, _LIDO, "Só mostrado aqui."),
    # ------------------------------------------------------------ correlação
    "sec.distancia": _f("Distância", CALCULADO, "Coordenadas dos poços.",
                        "Posição do poço ao longo da linha da seção, a partir da ponta. Na ordem da lista, soma a distância em linha reta "
                        "de um poço ao seguinte.", "Espaçamento dos poços na figura."),
    "sec.topo": _f("Topo", INTERPRETADO, "Fonte indicada na última coluna.", "Profundidade medida do topo da unidade. AGP e formulário: "
                   "escolha da operadora. Transcrito: do autor do documento. Calha: aproximado pelas amostras. A fonte segue a "
                   "ordem do projeto ou a sua escolha na ficha do poço.", "Cota do topo e figura da seção.",
                      por="pela fonte da última coluna"),
    "sec.base": _f("Base", INTERPRETADO, "Fonte indicada na última coluna.", "Sem base na fonte, vale o topo da unidade seguinte ou, na "
                   "última, o fundo do poço (não atingida).", "Espessura e figura da seção.", por="pela fonte da última coluna"),
    "sec.cota": _f("Cota do topo", CALCULADO, "Topo e altura da mesa rotativa.",
                   "Em relação ao nível do mar; negativa abaixo dele. Se a fonte já traz a cota (poço inclinado, por exemplo), vale a dela. "
                   "A mesa vem do AGP e, na falta, do cadastro da ANP.", "Posição vertical na seção e na Modelagem.",
                   "cota = mesa rotativa − topo"),
    "sec.espessura": _f("Espessura", CALCULADO, "Topo e base ao lado.", "Em profundidade medida: em poço inclinado, é maior que a "
                        "espessura vertical.", "Só mostrada na tabela.", "espessura = base − topo"),
    # ------------------------------------------------------------ modelo 3D
    "bl.coluna_bloco": _f("Números da formação no bloco", CALCULADO, "Superfícies do bloco, interpoladas dos topos dos poços.",
                          "Área, cotas, espessura e volume dentro do bloco.", "Só mostrados aqui.", aprox=True),
    "bl.coluna_media": _f("Cota e espessura médias", CALCULADO, "Mapas de topo e de espessura do bloco.",
                          "Média de todos os pontos do mapa em que a formação existe.", "Só mostradas aqui.", aprox=True),
    "bl.coluna_ponto": _f("Cota e espessura no ponto", CALCULADO, "Topos dos poços do bloco.",
                          "Lidas na superfície interpolada, no ponto do mapa em que você está. Entre os poços é estimativa, não medida.",
                          "Só mostradas aqui.", aprox=True),
    "bl.mapa_topo_esp": _f("Valores do mapa", CALCULADO, "Topos dos poços do bloco.",
                           "Menor e maior valor da superfície interpolada. Entre os poços é estimativa, não medida.", "Só mostrados aqui.",
                           aprox=True),
    "bl.mapa_profundidade": _f("Profundidade até a formação", CALCULADO, "Mapa do terreno (no mar, do fundo do mar) e mapa do topo.",
                               "Metros na vertical, do terreno ao topo. Os dois mapas são interpolados entre os poços.",
                               "Mapa de Camadas e mapas para SIG.", "profundidade = cota do terreno − cota do topo", aprox=True),
    "bl.mapa_inclinacao": _f("Inclinação do topo", CALCULADO, "Mapa do topo.",
                             "Quanto o topo desce de um ponto do mapa para o vizinho. Com poucos poços, reflete mais o método de interpolação "
                             "do que a rocha.", "Mapa de Camadas e mapas para SIG.",
                             "inclinação = arco-tangente do gradiente do topo", aprox=True),
    "bl.mapa_residuo": _f("Altos e baixos do topo", CALCULADO, "Mapa do topo.",
                          "O topo menos o plano que melhor se ajusta a ele no bloco inteiro (mínimos quadrados). Muda se os poços do bloco mudam.",
                          "Mapa de Camadas e mapas para SIG.", "resíduo = cota do topo − cota do plano", aprox=True),
    "bl.mapa_net_pay": _f("Net pay no mapa", CALCULADO, "Avaliações de formação dos poços do bloco.",
                          "O valor de cada poço avaliado, interpolado entre eles. Só dentro da área desses poços.",
                          "Mapa de Camadas, cor do Bloco 3D e mapas para SIG.", aprox=True),
    "bl.mapa_ntg": _f("N/G no mapa", CALCULADO, "Avaliações de formação dos poços do bloco.",
                      "O valor de cada poço avaliado, interpolado entre eles. Só dentro da área desses poços.",
                      "Mapa de Camadas, cor do Bloco 3D, simulador e mapas para SIG.", aprox=True),
    "bl.mapa_porosidade": _f("Porosidade no mapa", CALCULADO, "Avaliações de formação dos poços do bloco.",
                             "A φ média do net pay de cada poço avaliado, interpolada entre eles. Só dentro da área desses poços.",
                             "Mapa de Camadas, cor do Bloco 3D, simulador e mapas para SIG.", aprox=True),
    "bl.mapa_agua": _f("Saturação de água no mapa", CALCULADO, "Avaliações de formação dos poços do bloco.",
                       "A Sw média do net pay de cada poço avaliado, interpolada entre eles. Depende do Rw usado em cada avaliação.",
                       "Mapa de Camadas, cor do Bloco 3D e mapas para SIG.", aprox=True),
    "bl.mapa_hpv": _f("Volume de óleo e gás por área (HPV)", CALCULADO, "Avaliações de formação dos poços do bloco.",
                      "Calculado em cada poço avaliado e interpolado entre eles, nas condições do reservatório.",
                      "Mapa de Camadas, cor do Bloco 3D e mapas para SIG.", "HPV = net pay × φ × (1 − Sw)", aprox=True),
    "bl.mapa_distancia": _f("Distância ao poço mais próximo", CALCULADO, "Coordenadas dos poços do bloco.",
                            "Em linha reta, no mapa, de cada ponto à boca do poço mais próximo.", "Mapa de Camadas e mapas para SIG."),
    "bl.mapa_incerteza": _f("Incerteza do topo", CALCULADO, "Krigagem dos topos dos poços.",
                            "Um desvio-padrão da krigagem. Depende do variograma ajustado e não inclui erro de leitura do topo.",
                            "Mapa de Camadas, cor do Bloco 3D e mapas para SIG.", aprox=True),
    "bl.mapa_producao": _f("Produção acumulada do poço", CALCULADO, _PROD, _SOMA + " É do poço inteiro, não de uma formação. O óleo inclui "
                           "o condensado.", "Mapa de Camadas."),
    "bl.corte_area": _f("Área acima da cota", CALCULADO, "Mapa do topo e a cota que você escolheu.",
                        "Soma das células do mapa em que o topo está acima da cota, e os poços que caem nelas. Não diz se há óleo.",
                        "Só mostrada aqui.", aprox=True),
    "bl.area_vol": _f("Área da formação", CALCULADO, "Bloco fechado da Modelagem.", "Área em que a camada existe dentro do bloco.",
                      "Espessura média.", aprox=True),
    "bl.espessura_vol": _f("Espessura média", CALCULADO, "Volume de rocha e área da camada.", "Volume dividido pela área.",
                           "Só mostrada na tabela.", "espessura = volume de rocha ÷ área", aprox=True),
    "bl.grv": _f("Volume de rocha", CALCULADO, "Superfícies interpoladas do bloco fechado.",
                 "Soma área × espessura em cada célula da malha. Inclui a parte extrapolada, fora do contorno dos poços.",
                 "Volume poroso.", "rocha = Σ área da célula × espessura", aprox=True),
    "bl.ntg": _f("N/G", CALCULADO, "Avaliações de formação dos poços do bloco.", "Média simples dos poços avaliados. O que você digita vale "
                 "no lugar.", "Volume poroso.", aprox=True),
    "bl.phi": _f("Porosidade", CALCULADO, "Avaliações de formação dos poços do bloco.", "Média simples da φ do net pay dos poços avaliados. "
                 "O que você digita vale no lugar.", "Volume poroso.", aprox=True),
    "bl.sw": _f("Saturação de água", CALCULADO, "Avaliações de formação dos poços do bloco.", "Média simples da Sw do net pay dos poços "
                "avaliados. O que você digita vale no lugar.", "Volume de hidrocarboneto.", aprox=True),
    "bl.bo": _f("Fator volume do óleo (Bo)", INFORMADO, "Digitado por você. O SIAPP não sugere valor.",
                "Quantos m³ de óleo no reservatório dão 1 m³ na superfície. Vem da análise PVT.", "Óleo in place."),
    "bl.vp": _f("Volume poroso", CALCULADO, "Volume de rocha, N/G e φ desta linha.", "Espaço dos poros da parte reservatório.",
                "Volume de hidrocarboneto e CO₂.", "poroso = rocha × N/G × φ", aprox=True),
    "bl.hc": _f("Volume de hidrocarboneto", CALCULADO, "Volume poroso e Sw desta linha.", "Parte dos poros sem água, nas condições do "
                "reservatório. Supõe a formação inteira com a mesma Sw.", "Óleo in place.", "HC = poroso × (1 − Sw)", aprox=True),
    "bl.voip": _f("Óleo in place", CALCULADO, "Volume de hidrocarboneto e Bo desta linha.", "Volume de óleo medido na superfície. Sem Bo, a "
                  "conta não sai.", "Compare com o do Plano de Desenvolvimento.", "óleo = HC ÷ Bo", aprox=True),
    "bl.co2": _f("Capacidade teórica de CO₂", CALCULADO, "Volume poroso, eficiência e densidade do CO₂ que você digitou.",
                 "Massa de CO₂ que caberia na fração do espaço poroso dada pela eficiência.", "Comparação entre formações.",
                 "CO₂ = poroso × eficiência × densidade ÷ 1000 (t)", aprox=True),
    "bl.val_n": _f("Topos comparados", CALCULADO, "Poços do bloco com a unidade.", "Quantos topos foram previstos sem o próprio poço.",
                   "Quanto mais, mais confiável é o erro."),
    "bl.val_vies": _f("Viés", CALCULADO, "Erros da validação cruzada.", "Média dos erros com sinal. Positivo: o bloco prevê o topo mais "
                      "raso do que é.", "Mostra se o bloco erra sempre para o mesmo lado.", "erro = cota prevista − cota do poço"),
    "bl.val_mediana": _f("Mediana do erro", CALCULADO, "Erros da validação cruzada.", "Metade dos erros, sem o sinal, fica até este valor.",
                         "Comparação entre métodos de interpolação."),
    "bl.val_p68": _f("68% dos erros", CALCULADO, "Erros da validação cruzada.", "68% dos erros, sem o sinal, ficam até este valor.",
                     "Incerteza (±) do prognóstico."),
    "bl.val_max": _f("Maior erro", CALCULADO, "Erros da validação cruzada.", "O maior erro, sem o sinal. Pode ser AGP errado ou mudança "
                     "real, como uma falha.", "Aponta o poço a conferir."),
    "bl.val_espessura": _f("Erro médio da espessura", CALCULADO, "Validação cruzada do bloco fechado.",
                           "Média da diferença, sem o sinal, entre a espessura prevista e a do poço.", "Só mostrado aqui."),
    "bl.comparacao": _f("Erro com este método", CALCULADO, "Validação cruzada refeita com cada método.",
                        "Mediana e 68% dos erros, sem o sinal, em metros. O menor fica destacado.", "Escolha do método de interpolação."),
    "bl.rejeito": _f("Rejeito vertical da falha", CALCULADO, "Topos dos poços dos dois lados da falha, ou o valor que você informou.",
                     "O deslocamento que mais reduz a diferença entre cada poço e o plano dos 8 vizinhos dele. Pede 3 poços de cada lado e só "
                     "vale se passar de 2 erros-padrão.",
                     "Superfícies e bloco fechado da Modelagem, validação e prognóstico.", aprox=True),
    "bl.falha_pocos": _f("Poços de cada lado da falha", CALCULADO, "Coordenadas dos poços do bloco e o traço da falha.",
                         "Conta os poços ao lado da linha, a até um comprimento dela. Inclui poços sem o topo de alguma formação.",
                         "Só para ajudar a escolher. A estimativa do rejeito conta de novo, formação por formação."),
    "bl.mapa_topos": _f("Formações com topo", CALCULADO, "Topos do poço no projeto (AGP e outras fontes).",
                        "Conta as formações com topo, já com a ficha da bacia aplicada. O comum é a mediana dos poços do bloco.",
                        "Só para ajudar a escolher os poços. Uma formação a menos pode faltar no arquivo ou não existir ali."),
    "bl.mapa_perto": _f("Poço mais perto no bloco", CALCULADO, "Coordenadas da ANP.",
                        "Distância em linha reta, na superfície, até o poço do bloco mais próximo.",
                        "Só para ajudar a escolher os poços."),
    "bl.rejeito_erro": _f("Erro do rejeito", CALCULADO, "Topos dos poços dos dois lados da falha.",
                          "Erro-padrão do ajuste do rejeito. Não inclui o erro na posição da linha nem a inclinação da falha.",
                          "Decide se a falha corta aquele topo.", aprox=True),
    "bl.desvio": _f("Topo fora do padrão", CALCULADO, "Topos dos poços vizinhos.",
                    "Diferença entre o topo do poço e o previsto pelos 8 vizinhos, sem ele: por um plano e pela média com peso da "
                    "distância. Vale a menor. Só avisa acima de 40 m e de 6 vezes o desvio típico da formação no bloco, mais "
                    "60 m por quilômetro até os vizinhos.",
                    "Checagem antes de montar e escolha dos poços no mapa, que mostra o maior de cada poço.", "desvio = topo no poço − topo previsto pelos vizinhos", aprox=True),
    "fb.usados": _f("Poços na conta", CALCULADO, "Topos dos poços da bacia neste projeto.",
                    "Conta os poços com coordenadas e pelo menos uma formação com topo.", "Ficha da bacia."),
    "fb.pocos": _f("Poços com a formação", CALCULADO, "Topos dos poços da bacia neste projeto.",
                   "Conta os poços que registram a formação, já com os nomes que você juntou.", "Coluna da ficha da bacia."),
    "fb.contrarios": _f("Poços que discordam da ordem", CALCULADO, "Topos dos poços da bacia neste projeto.",
                        "Conta os poços em que uma formação aparece acima de outra que a maioria dos poços põe por cima.",
                        "Ficha da bacia e avisos da Modelagem."),
    "bl.prog_topo": _f("Topo previsto", CALCULADO, "Topos dos poços do bloco.", "Interpolado no ponto que você escolheu. Fora do contorno dos "
                       "poços, é extrapolado.", "Profundidade e espessura previstas.", aprox=True),
    "bl.prog_prof": _f("Profundidade prevista", CALCULADO, "Terreno (no mar, o fundo do mar) e topo previsto.",
                       "Contada do terreno, não da mesa rotativa. No mar, conta do fundo do mar, sem a lâmina d'água.",
                       "Planejamento preliminar.", "profundidade = cota do terreno − cota do topo", aprox=True),
    "bl.prog_incerteza": _f("Incerteza do topo", CALCULADO, "Validação cruzada deste bloco.", "68% dos erros da unidade na mesma faixa de "
                            "distância ao poço mais próximo. Com menos de 5 comparações, usa todas as unidades.",
                            "Leia como topo previsto ± este valor."),
    "bl.prog_espessura": _f("Espessura prevista", CALCULADO, "Topo e base previstos.", "Diferença entre as duas cotas.", "Só mostrada aqui.",
                            "espessura = cota do topo − cota da base", aprox=True),
    "bl.prog_distancia": _f("Distância ao poço mais próximo", CALCULADO, "Coordenadas dos poços com a unidade.", "Em linha reta, no mapa.",
                            "Escolha da faixa de incerteza."),
    "zona.cota": _f("Cota média", CALCULADO, "Intervalos usados neste reservatório.", "Média, entre os intervalos, da cota do meio de cada um.",
                    "Ordem dos reservatórios."),
    "zona.espessura": _f("Espessura média", CALCULADO, "Intervalos usados neste reservatório.", "Média de cota do topo menos cota da base.",
                         "Só mostrada aqui."),
    "zona.pocos": _f("Poços no reservatório", CALCULADO, "Intervalos usados neste reservatório.", "Poços diferentes com ao menos um intervalo.",
                     "Mostra se dá para montar a superfície."),
    "zona.intervalo": _f("Topo e base do intervalo", INTERPRETADO, "Fonte e documento indicados na linha.",
                         "Quem escolheu foi o autor do documento, em geral a operadora. O SIAPP só lê, às vezes por OCR. O que você corrige aqui vale no lugar.", "Topo e base do reservatório na Modelagem.",
                      por="pelo autor do documento"),
    "zona.siapp": _f("Intervalo escolhido pelo SIAPP", CALCULADO, "Outras fontes do projeto, sem a sua tabela.", "Escolhido por regra: o "
                     "SIAPP agrupa os intervalos pela profundidade. Ninguém interpretou.", "Só para comparar com a sua tabela."),
    "zona.tabela": _f("Intervalo da sua tabela", INFORMADO, "Tabela que você importou.", "Como está no arquivo.",
                      "Topo e base do reservatório na Modelagem."),
    "zona.diferenca": _f("Diferença", CALCULADO, "Os dois intervalos ao lado.", "Positiva quando o SIAPP é mais fundo.", "Só para conferir.",
                         "diferença = SIAPP − sua tabela"),
    # ------------------------------------------------------------ marcações e camadas do usuário no mapa
    "mk.coordenadas": _f("Coordenadas", INFORMADO, "O lugar que você marcou no mapa.", "Graus decimais em SIRGAS 2000. A precisão é a do "
                         "clique: aproxime o mapa para marcar melhor.", "Exportação das marcações e poço mais perto."),
    "mk.comprimento": _f("Comprimento", CALCULADO, "O desenho no mapa, seu ou do arquivo importado.", "Soma dos trechos retos entre os pontos, "
                         "no elipsoide GRS 80. Não considera o relevo.", "Só mostrado no mapa e na exportação.",
                         "comprimento = Σ distância entre pontos seguidos"),
    "mk.area": _f("Área", CALCULADO, "O desenho no mapa, seu ou do arquivo importado.", "Área plana do contorno, numa projeção centrada "
                  "nele (elipsoide GRS 80), menos os buracos. Não considera o relevo.", "Só mostrada no mapa e na exportação."),
    "mk.poco_perto": _f("Poço mais perto", CALCULADO, _CADASTRO, "Menor distância horizontal do ponto à coordenada de cada poço do "
                        "cadastro, mesmo os escondidos pelos filtros.", "Só mostrado aqui."),
    "mk.pocos_dentro": _f("Poços dentro", CALCULADO, _CADASTRO, "Poços do cadastro com a coordenada dentro da área, mesmo os escondidos "
                          "pelos filtros.", "Só mostrado aqui."),
    # ------------------------------------------------------------ acervo e comunidade
    "lv.situacao": _f("Pastas de poço por situação", CALCULADO, "Pastas do portal REATE lidas no levantamento.",
                      "Classificadas pelo conteúdo dos arquivos, não pelo nome. Um poço pode ter mais de uma pasta.",
                      "Cores do mapa e filtros de poços."),
    "lv.contagem": _f("Contagem do levantamento", CALCULADO, "Pastas do portal REATE lidas no levantamento.",
                      "Conta o que foi encontrado na última vez que você levantou esta bacia.", "Só mostrada aqui."),
    "bd.indicador": _f("Indicador do projeto", CALCULADO, _BANCO, "Contagem feita agora, na hora de abrir a tela.", "Só mostrado aqui."),
    "com.indicador": _f("Preenchimento dos poços", CALCULADO, _BANCO + " Inclui o que veio da comunidade.",
                        "Poços com esse dado, e quanto eles são do total de poços conhecidos na bacia escolhida.",
                        "Mostra onde ainda falta dado.", "porcentagem = poços com o dado ÷ poços conhecidos"),
    "com.contribuicao": _f("Contribuições", CALCULADO, _BANCO, "Conta cada registro pelo autor gravado nele.", "Só mostrado aqui."),
    "co.registros": _f("Poços e registros", CALCULADO, _BANCO, "O primeiro número conta poços diferentes; o segundo, os registros.",
                       "A última coluna diz onde o dado é usado."),
    "co.valor": _f("Dado consolidado", MEDIDO, "Fonte indicada na primeira coluna.", "Como está guardado no banco do projeto. Resultados de "
                   "avaliação e de produção já passaram por conta: a tela de cada um mostra a conta.", "Lista abaixo da tabela."),
}


def para_tela() -> dict:
    return FICHAS
