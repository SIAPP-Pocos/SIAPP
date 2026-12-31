"""Viabilidade econômica de injetar num campo depletado: quanto custa o duto até a
infraestrutura mais próxima, dividido por quanto o campo comporta (o indicador do PIBIC).

Tudo aqui é **auditável e editável**:

- cada número de entrada entra na *memória de cálculo* com a sua fonte (arquivo da ANP, PD,
  camada, valor informado ou constante padrão);
- cada passo é uma **equação escrita** (texto), avaliada por um leitor seguro de fórmulas
  (`compilar`/`avaliar_formula`: só números, variáveis conhecidas, + − × ÷ ^ e min, max, abs,
  sqrt, exp, ln, log10 — nada de código). A memória guarda a equação, a equação com os números
  substituídos e o resultado;
- as **constantes** (fator do fluido, gás por óleo equivalente, Bw, PCI, propriedades críticas…)
  têm valor padrão e fonte, e podem ser trocadas;
- as **equações** podem ser trocadas por uma alternativa pronta ou por uma fórmula escrita pelo
  usuário, com as mesmas variáveis. Equação alterada fica marcada na memória.

Custo do duto (padrão)
    custo_km = custo_pol_km × 1000 × D × f_fluido;  L = dist × f_tracado;  custo = L × custo_km.
    Referências de R$ por polegada·km dos Planos Indicativos de Gasodutos da EPE (FONTES_CUSTO).

Capacidade de injeção — três níveis, do que funciona para todo campo ao mais específico
    1. **Simples (PIBIC)**: volume produzido em m³ de óleo equivalente, Np + Gp ÷ 1.000.
    2. **Espaço poroso** (voidage): Np·Bo + Gl·Bg + (Wp − Wi)·Bw − Gi·Bg, com Gl = max(0, Gp − Np·Rs).
    3. **Pela molécula**: V × ρ(P, T) × eficiência [× (1 − colchão) para H₂ e CH₄]; ρ por
       Peng-Robinson com translação de volume de Peneloux, ou informada.

Custo completo (2.5): soma ao duto os poços, a compressão e a operação, espalha o investimento pelos anos de operação e divide
pela massa injetada por ano (R$/t). Usa a capacidade "pela molécula". O que não entra está em FORA_DO_COMPLETO.

Incerteza (2.5): cada valor que o SIAPP supôs tem uma faixa publicada (FAIXAS) ou a diferença entre os poços; a conta é refeita
muitas vezes em `incerteza.py`.

Nada aqui substitui simulação: o limite real pode ser pressão ou injetividade, não espaço.
É uma triagem para comparar campos.
"""

from __future__ import annotations

import ast
import html
import json
import math
import os
import re
from datetime import datetime
from statistics import median

import numpy as np

from . import origem as mor
from . import producao as mpr
from . import pvt as mpvt
from .banco import Banco

# ====================================================================== custo do duto
# R$ mil por polegada de diâmetro por km, calculado de projetos reais da EPE (CAPEX total ÷
# (extensão × diâmetro)); valores da data-base de cada estudo, sem correção.
URL_PIPE2023 = ("https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-798/"
                "EPE%202023%20-%20PIPE%202023_08.04.24_SPG.pdf")
FONTES_CUSTO = [
    {"id": "pig2024", "ambiente": "terra", "r_mil_pol_km": 488, "data_base": "jun/2024",
     "rotulo": "EPE PIG 2024 — Porto Murtinho–Campo Grande (392 km, 32″, R$ 6,12 bi)",
     "url": "https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/plano-indicativo-de-gasodutos-de-transporte-pig"},
    {"id": "pig2022", "ambiente": "terra", "r_mil_pol_km": 694, "data_base": "2022",
     "rotulo": "EPE PIG 2022 — Brasil Central, São Carlos–Brasília (893 km, 18–20″, R$ 11,15 bi)",
     "url": "https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/plano-indicativo-de-gasodutos-de-transporte-pig"},
    {"id": "pig2019_plano", "ambiente": "terra", "r_mil_pol_km": 325, "data_base": "jun/2019",
     "rotulo": "EPE PIG 2019 — Uruguaiana–Triunfo (594 km, 24″, relevo plano, R$ 4,63 bi)",
     "url": "https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/plano-indicativo-de-gasodutos-de-transporte-pig"},
    {"id": "pig2019_serra", "ambiente": "terra", "r_mil_pol_km": 457, "data_base": "jun/2019",
     "rotulo": "EPE PIG 2019 — Siderópolis–Porto Alegre (249 km, 16″, Serra do Mar, R$ 1,82 bi)",
     "url": "https://www.epe.gov.br/pt/publicacoes-dados-abertos/publicacoes/plano-indicativo-de-gasodutos-de-transporte-pig"},
    # dutos submarinos de escoamento: só o duto, sem a UPGN (Plano Indicativo de Processamento e Escoamento)
    {"id": "pipe2023_mexilhao", "ambiente": "mar", "r_mil_pol_km": 581, "data_base": "abr/2023",
     "rotulo": "EPE PIPE 2023 — Bacalhau–Mexilhão (112 km, 16″, R$ 1,04 bi)", "url": URL_PIPE2023},
    {"id": "pipe2023_merluza", "ambiente": "mar", "r_mil_pol_km": 549, "data_base": "abr/2023",
     "rotulo": "EPE PIPE 2023 — Bacalhau–Merluza (141 km, 16″, R$ 1,24 bi)", "url": URL_PIPE2023},
    {"id": "pipe2023_gato", "ambiente": "mar", "r_mil_pol_km": 490, "data_base": "abr/2023",
     "rotulo": "EPE PIPE 2023 — Gato do Mato–Mexilhão (135 km, 20″, R$ 1,32 bi)", "url": URL_PIPE2023},
    {"id": "pipe2023_raia", "ambiente": "mar", "r_mil_pol_km": 602, "data_base": "abr/2023",
     "rotulo": "EPE PIPE 2023 — Raia–Cabiúnas (200 km, 16″, R$ 1,93 bi)", "url": URL_PIPE2023},
    {"id": "pipe2023_rpbc", "ambiente": "mar", "r_mil_pol_km": 473, "data_base": "abr/2023",
     "rotulo": "EPE PIPE 2023 — Bacalhau–Cubatão (360 km, 16″, R$ 2,73 bi)", "url": URL_PIPE2023},
    {"id": "pipe2023_foz", "ambiente": "mar", "r_mil_pol_km": 646, "data_base": "abr/2023",
     "rotulo": "EPE PIPE 2023 — Foz do Amazonas (350 km, 32″, R$ 7,24 bi)", "url": URL_PIPE2023},
    {"id": "pipe2023_seap", "ambiente": "mar", "r_mil_pol_km": 1032, "data_base": "abr/2023",
     "rotulo": "EPE PIPE 2023 — Sergipe Águas Profundas (131 km, 16 e 18″, conta com 17″, R$ 2,30 bi)", "url": URL_PIPE2023},
]
# a referência que vale quando ninguém escolhe outra: no mar, a do meio entre as sete
REFERENCIA_AUTO = {"terra": "pig2024", "mar": "pipe2023_mexilhao"}

# ====================================================================== constantes (editáveis)
# valor padrão, unidade, rótulo, fonte, faixa aceita, grupo
def _c(valor, unidade, rotulo, fonte, faixa, grupo):
    return {"valor": valor, "unidade": unidade, "rotulo": rotulo, "fonte": fonte, "faixa": faixa, "grupo": grupo}


CONSTANTES = {
    "gas_por_oe": _c(1000.0, "m³/m³", "Gás por m³ de óleo equivalente",
                     "ANP: 1.000 m³ de gás natural = 1 m³ de óleo equivalente", (1, 1e5), "Gerais"),
    "bw": _c(1.0, "m³/m³", "Bw — fator volume-formação da água",
             "aproximação usual: água pouco compressível", (0.9, 1.2), "Gerais"),
    "p_atm": _c(1.01325, "bar", "Pressão na superfície", "1 atm", (0.5, 2), "Gerais"),
    "p_padrao": _c(1.01325, "bar", "Pressão da condição padrão", "ANP: 1 atm", (0.5, 2), "Gerais"),
    "t_padrao": _c(20.0, "°C", "Temperatura da condição padrão", "ANP: 20 °C", (0, 30), "Gerais"),
    "pci_h2": _c(33.33, "kWh/kg", "PCI do H₂", "120 MJ/kg (poder calorífico inferior)", (30, 40), "Gerais"),
    "gg_padrao": _c(0.65, "—", "Densidade relativa do gás (ar = 1), quando não informada",
                    "valor típico de gás natural; informe a do campo", (0.55, 1.8), "Gerais"),
    "f_co2": _c(1.20, "—", "Fator de custo do duto — CO₂",
                "estimativa do SIAPP: CO₂ em fase densa (~150 bar contra ~100 do gás) pede ~50% mais aço; a "
                "tubulação é ~45% do CAPEX no PIG 2024 → ≈ +20%", (0.5, 3), "Fatores de custo"),
    "f_h2": _c(1.05, "—", "Fator de custo do duto — H₂",
               "EPRI (2023): aço ~10% mais caro → +1,4 a 4,6% por polegada·milha; arredondado para +5%",
               (0.5, 3), "Fatores de custo"),
    "f_ch4": _c(1.00, "—", "Fator de custo do duto — CH₄", "gás natural: a própria referência", (0.5, 3),
                "Fatores de custo"),
    "poco_usd_m_terra": _c(2074.0, "US$/m", "Poço em terra, por metro perfurado",
                           "ANP, Relatório Anual de Exploração 2025, tabela 2.2: média dos poços exploratórios de 2016 a 2025",
                           (100, 50000), "Custos além do duto"),
    "poco_usd_m_mar": _c(16469.0, "US$/m", "Poço no mar, por metro perfurado",
                         "ANP, Relatório Anual de Exploração 2025, tabela 2.2: média dos poços exploratórios de 2016 a 2025",
                         (100, 100000), "Custos além do duto"),
    "comp_eur_mw": _c(5.10, "milhões de €/MW", "Estação de compressão (CO₂ e CH₄)",
                      "ACER, custos unitários de infraestrutura de 2026, tabela I.4: média das estações de gás natural de 10 a "
                      "50 MW; para CO₂ é uma aproximação", (0.1, 50), "Custos além do duto"),
    "comp_eur_mw_h2": _c(3.4, "milhões de €/MW", "Estação de compressão (H₂)",
                         "European Hydrogen Backbone (abril de 2021), tabela 2: valor médio", (0.1, 50), "Custos além do duto"),
    "ef_comp": _c(0.75, "—", "Eficiência dos compressores", "McCollum e Ogden (2006), compressão de CO₂", (0.3, 1),
                  "Custos além do duto"),
    "n_estagios": _c(5.0, "—", "Estágios de compressão", "McCollum e Ogden (2006), compressão de CO₂", (1, 10),
                     "Custos além do duto"),
    "t_entrada": _c(40.0, "°C", "Temperatura na entrada de cada estágio", "McCollum e Ogden (2006): 313,15 K", (0, 80),
                    "Custos além do duto"),
    "rho_bomba": _c(630.0, "kg/m³", "Densidade do CO₂ no bombeamento", "McCollum e Ogden (2006)", (200, 1100),
                    "Custos além do duto"),
    "p_ent_co2": _c(1.0, "bar", "Pressão com que o CO₂ chega à compressão",
                    "McCollum e Ogden (2006): CO₂ capturado sai a 0,1 MPa", (0.5, 500), "Custos além do duto"),
    "p_ent_h2": _c(30.0, "bar", "Pressão com que o H₂ chega à compressão",
                   "estimativa do SIAPP, sem fonte publicada: informe a do seu projeto", (0.5, 500), "Custos além do duto"),
    "p_ent_ch4": _c(40.0, "bar", "Pressão com que o CH₄ chega à compressão",
                    "estimativa do SIAPP, sem fonte publicada: informe a do seu gasoduto", (0.5, 500), "Custos além do duto"),
    "k_co2": _c(1.289, "—", "CO₂: razão entre os calores específicos (Cp/Cv)", "NIST, gás ideal a 25 °C", (1.01, 1.7),
                "Custos além do duto"),
    "k_h2": _c(1.405, "—", "H₂: razão entre os calores específicos (Cp/Cv)", "NIST, gás ideal a 25 °C", (1.01, 1.7),
               "Custos além do duto"),
    "k_ch4": _c(1.304, "—", "CH₄: razão entre os calores específicos (Cp/Cv)", "NIST, gás ideal a 25 °C", (1.01, 1.7),
                "Custos além do duto"),
    "energia_eur_mwh": _c(50.0, "€/MWh", "Preço da energia elétrica",
                          "European Hydrogen Backbone (abril de 2021), tabela 2: valor médio, na Europa; informe o seu contrato",
                          (0, 1000), "Custos além do duto"),
    "om_duto": _c(2.5, "% ao ano", "Operação e manutenção do duto e dos poços, sobre o investimento",
                  "McCollum e Ogden (2006), dutos; para os poços é uma aproximação", (0, 30), "Custos além do duto"),
    "om_comp": _c(4.0, "% ao ano", "Operação e manutenção da compressão, sobre o investimento",
                  "McCollum e Ogden (2006)", (0, 30), "Custos além do duto"),
    "dias_estoque": _c(200.0, "dias/ano", "Dias de injeção por ano (H₂ e CH₄ armazenados)",
                       "NETL, projeto SHASTA (2022): estocagem em campo depletado injeta de 200 a 250 dias por ano", (1, 365),
                       "Custos além do duto"),
}
_FLUIDOS_BASE = {          # Tc (K), Pc (bar), ω, M (g/mol), Z_RA (Rackett) — DIPPR/NIST
    "co2": ("CO₂", 304.1282, 73.773, 0.22394, 44.0095, 0.27256),
    "h2": ("H₂", 33.145, 12.964, -0.219, 2.01588, 0.3048),
    "ch4": ("CH₄", 190.564, 45.992, 0.01142, 16.0428, 0.28766),
}
for _k, (_r, _tc, _pc, _w, _m, _z) in _FLUIDOS_BASE.items():
    CONSTANTES[f"{_k}_tc"] = _c(_tc, "K", f"{_r}: temperatura crítica", "NIST", (1, 1000), f"Fluido {_r}")
    CONSTANTES[f"{_k}_pc"] = _c(_pc, "bar", f"{_r}: pressão crítica", "NIST", (1, 500), f"Fluido {_r}")
    CONSTANTES[f"{_k}_w"] = _c(_w, "—", f"{_r}: fator acêntrico ω", "DIPPR", (-1, 2), f"Fluido {_r}")
    CONSTANTES[f"{_k}_m"] = _c(_m, "g/mol", f"{_r}: massa molar", "NIST", (1, 500), f"Fluido {_r}")
    CONSTANTES[f"{_k}_zra"] = _c(_z, "—", f"{_r}: Z de Rackett (translação de Peneloux)", "Reid, Prausnitz e Poling",
                                 (0.1, 0.5), f"Fluido {_r}")

# constantes que são só um valor típico; as demais são convenção, definição ou propriedade física publicada
CONSTANTES_APROXIMADAS = {"bw", "gg_padrao", "f_co2", "f_h2", "poco_usd_m_terra", "poco_usd_m_mar", "comp_eur_mw",
                          "comp_eur_mw_h2", "ef_comp", "n_estagios", "t_entrada", "rho_bomba", "p_ent_co2", "p_ent_h2",
                          "p_ent_ch4", "energia_eur_mwh", "om_duto", "om_comp", "dias_estoque"}
# passos que são correlação empírica, não uma conta exata: o resultado é aproximado mesmo com entradas medidas
EQUACOES_CORRELACAO = {"rs_scf", "bo", "tpc", "ppc", "z_gas"}
# faixas da incerteza (motor/incerteza.py): quanto pode variar cada valor que o SIAPP supôs. As dos valores lidos nos poços vêm
# da diferença entre os poços. O traçado até 30% mais longo é premissa do SIAPP, não é norma.
TRACADO_MAX_FAIXA = 1.3
FAIXAS = {
    "grad_p": (0.09792, 0.10516, "gradiente de pressão da água doce à água salgada (SLB, 0,0979 a 0,1052 bar/m)"),
    "grad_t": (19.0, 33.0, "gradiente geotérmico de 19 a 33 °C/km (bacias sedimentares brasileiras, Gomes e Hamza, 2005)"),
    "ef": (0.45, 1.0, "eficiência de 0,45 a 1 (IEAGHG 2009/01: capacidade prática até a teórica)"),
    "colchao": (0.5, 0.8, "gás de colchão de 50% a 80% (NETL, projeto SHASTA, 2022)"),
    "usd_m_mar": (13555.0, 17347.0, "poço no mar entre US$ 13.555 e 17.347 por metro (ANP: média do pós-sal e do pré-sal)"),
    "eur_mw": (4.77, 5.45, "compressão entre 4,77 e 5,45 milhões de € por MW (ACER, 2026)"),
    "eur_mw_h2": (2.2, 6.7, "compressão entre 2,2 e 6,7 milhões de € por MW (European Hydrogen Backbone, 2021)"),
    "energia": (40.0, 90.0, "energia entre 40 e 90 € por MWh (European Hydrogen Backbone, 2021)"),
}
AGUA_DEMAIS = 0.5                # água acima de metade do espaço poroso: o SIAPP avisa (limite do SIAPP, sem fonte)
CO2_POR_POCO_T = 1e6             # t por ano; acima disso o SIAPP avisa (limite do SIAPP, sem fonte)
PROF_MIN_CO2_M = 800.0          # IPCC (2005), relatório especial sobre captura e armazenamento de CO₂
CUSTO_EM_TERRA = "a referência de custo usada é de duto em terra"

FLUIDOS = {"co2": {"rotulo": "CO₂", "armazenado": False},
           "h2": {"rotulo": "H₂", "armazenado": True},
           "ch4": {"rotulo": "CH₄ (gás natural)", "armazenado": True}}
# camadas que são a origem natural de cada fluido (o quadro marca)
ORIGENS = {
    "co2": {"epe_termeletricas_fosseis", "ibge_termeletricas", "epe_upgn"},
    "h2": {"epe_h2_projetos"},
    "ch4": {"epe_gasodutos_transporte", "epe_dutos_escoamento", "epe_upgn"},
}

PADROES = {
    "fonte_custo": "auto", "custo_mil_pol_km": None, "custo_fixo_km": 0.0, "diametro_pol": 8.0,
    "fator_tracado": 1.0, "fluido": "co2", "bo": None, "bg": None, "rs": None,
    "profundidade_m": None, "pressao_bar": None, "temperatura_c": None, "densidade_kg_m3": None,
    "t_superficie_c": 25.0, "gradiente_t_c_km": 30.0, "gradiente_p_bar_m": 0.1,
    "eficiencia": 0.75, "colchao": 0.5, "api": None, "densidade_gas": None, "estimar_pvt": "sim",
    # diâmetro pela vazão (0.52)
    "diametro_modo": "informado", "vazao_sm3_d": None, "p_duto_bar": None, "t_duto_c": None, "vel_max_m_s": 15.0,
    # correção pela inflação (0.52): o fator é calculado fora (indices.py) e chega aqui
    "corrigir_inflacao": "nao", "data_ref": None, "data_base_custo": None, "fator_inflacao": 1.0,
    # que infraestrutura entra na medição (viabilidade.py): só a que existe, ou também a planejada e a parada
    "infraestrutura": "existente",
    # profundidade, pressão e temperatura lidas nos documentos dos poços (condicoes.py) no lugar dos valores típicos
    "usar_lidos": "sim",
    # custos além do duto (2.5): poços, compressão e operação. Câmbio: PTAX de venda do Banco Central
    "n_pocos": 1.0, "anos": 30.0, "taxa": 7.63, "cambio_usd": 5.6768, "cambio_eur": 6.0288, "data_cambio": None,
}
DATA_CAMBIO_PADRAO = "30/12/2026"
FONTES_PADRAO = {               # de onde vem o valor de partida de cada parâmetro que tem fonte publicada
    "eficiencia": "padrão do SIAPP: IEAGHG 2009/01, capacidade efetiva = 75% da teórica em campos de óleo e gás",
    "colchao": "padrão do SIAPP: NETL, projeto SHASTA (2022), pelo menos 50% em campo depletado",
    "taxa": "padrão do SIAPP: ANP, taxa de retorno real do transporte de gás no ciclo tarifário de 2026 a 2030",
    "anos": "padrão do SIAPP: menor vida útil de duto do European Hydrogen Backbone (2021), 30 a 55 anos",
    "n_pocos": "padrão do SIAPP: o mínimo possível",
}
MODOS_DIAMETRO = ("informado", "vazao", "vazao_comercial")
INFRAESTRUTURAS = ("existente", "todas")
INDICES_INFLACAO = ("nao", "ipca", "incc")
# Tamanhos nominais usuais de tubo de aço (NPS, polegadas). Confira com o fornecedor/projeto.
DIAMETROS_COMERCIAIS_POL = (2, 3, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 46, 48)
LIMITES = {
    "custo_mil_pol_km": (0, 100000), "custo_fixo_km": (0, 1e6), "diametro_pol": (1, 60), "fator_tracado": (1, 3),
    "bo": (0.8, 5), "bg": (0.0001, 0.5), "rs": (0, 5000),
    "profundidade_m": (50, 8000), "pressao_bar": (1, 1500), "temperatura_c": (0, 250), "densidade_kg_m3": (0.01, 2000),
    "t_superficie_c": (-10, 50), "gradiente_t_c_km": (5, 80), "gradiente_p_bar_m": (0.05, 0.3),
    "eficiencia": (0.01, 1), "colchao": (0, 0.95), "api": (5, 70), "densidade_gas": (0.55, 1.8),
    "vazao_sm3_d": (1, 1e10), "p_duto_bar": (1, 500), "t_duto_c": (-20, 150), "vel_max_m_s": (0.1, 60),
    "fator_inflacao": (0.5, 20), "n_pocos": (0, 1000), "anos": (1, 100), "taxa": (0.1, 40), "cambio_usd": (0.1, 100),
    "cambio_eur": (0.1, 100),
}
ROTULOS = {"custo_mil_pol_km": "Custo (R$ mil por polegada·km)", "custo_fixo_km": "Parcela fixa (R$ mil por km)",
           "diametro_pol": "Diâmetro (pol)", "fator_tracado": "Fator de traçado", "bo": "Bo", "bg": "Bg", "rs": "Rs",
           "profundidade_m": "Profundidade (m)", "pressao_bar": "Pressão (bar)", "temperatura_c": "Temperatura (°C)",
           "densidade_kg_m3": "Densidade (kg/m³)", "t_superficie_c": "Temperatura na superfície (°C)",
           "gradiente_t_c_km": "Gradiente de temperatura (°C/km)", "gradiente_p_bar_m": "Gradiente de pressão (bar/m)",
           "eficiencia": "Eficiência", "colchao": "Gás de colchão (fração)", "api": "Grau API do óleo",
           "densidade_gas": "Densidade relativa do gás", "vazao_sm3_d": "Vazão (m³ padrão/dia)",
           "p_duto_bar": "Pressão de operação do duto (bar)", "t_duto_c": "Temperatura de operação do duto (°C)",
           "vel_max_m_s": "Velocidade máxima no duto (m/s)", "fator_inflacao": "Fator de correção pela inflação",
           "n_pocos": "Número de poços novos", "anos": "Anos de operação", "taxa": "Taxa de desconto (% ao ano)",
           "cambio_usd": "Dólar (R$)", "cambio_eur": "Euro (R$)"}

# ====================================================================== símbolos e equações
SIMBOLOS = {
    "custo_pol_km": ("custo de gasoduto por polegada de diâmetro e por km", "R$ mil/(pol·km)"),
    "custo_fixo_km": ("parcela fixa do custo por km (ou o custo por km informado)", "R$ mil/km"),
    "D": ("diâmetro do duto", "pol"), "f_fluido": ("fator de custo do fluido", "—"),
    "custo_km": ("custo do duto por km", "R$/km"),
    "dist": ("distância do campo à infraestrutura (geodésica)", "km"), "f_tracado": ("fator de traçado", "—"),
    "L": ("comprimento do duto", "km"), "custo": ("custo do duto", "R$"),
    "Np": ("óleo + condensado produzidos (acumulado)", "m³"), "Gp": ("gás produzido (acumulado)", "m³"),
    "Wp": ("água produzida (acumulado)", "m³"), "Wi": ("água e outros líquidos injetados (acumulado)", "m³"),
    "Gi": ("gás injetado (acumulado)", "m³"), "gas_por_oe": ("gás por m³ de óleo equivalente", "m³/m³"),
    "Bo": ("fator volume-formação do óleo", "m³/m³"), "Bg": ("fator volume-formação do gás", "m³/m³"),
    "Rs": ("razão de solubilidade inicial", "m³/m³"), "Bw": ("fator volume-formação da água", "m³/m³"),
    "Gl": ("gás livre produzido (fora o dissolvido no óleo)", "m³"),
    "oe": ("espaço pelo método simples", "m³ oe"), "V": ("espaço poroso liberado", "m³ de reservatório"),
    "p_atm": ("pressão na superfície", "bar"), "grad_p": ("gradiente de pressão", "bar/m"),
    "prof": ("profundidade do reservatório", "m"), "t_sup": ("temperatura na superfície", "°C"),
    "grad_t": ("gradiente geotérmico", "°C/km"), "P": ("pressão do reservatório", "bar"),
    "T": ("temperatura do reservatório", "°C"), "rho": ("densidade do fluido no reservatório", "kg/m³"),
    "rho_padrao": ("densidade do fluido na condição padrão", "kg/m³"), "ef": ("eficiência de ocupação", "—"),
    "colchao": ("fração de gás de colchão", "—"), "m": ("massa que cabe no espaço poroso", "t"),
    "m_util": ("massa útil (descontado o colchão)", "t"), "pci_h2": ("PCI do H₂", "kWh/kg"),
    "capacidade": ("capacidade do método", "unidade do método"),
}


def _e(titulo, resultado, unidade, padrao, explicacao, alternativas=None):
    return {"titulo": titulo, "resultado": resultado, "unidade": unidade, "padrao": padrao,
            "explicacao": explicacao, "alternativas": alternativas or {}}


EQUACOES = {
    "custo_km": _e("Custo do duto por km", "custo_km", "R$/km", "custo_pol_km * 1000 * D * f_fluido",
                   "Custo de um gasoduto de gás natural por polegada de diâmetro e por km (projetos da EPE), vezes o "
                   "diâmetro e o fator do fluido. Linear no diâmetro: para dutos finos tende a subestimar.",
                   {"afim: parcela fixa + por polegada": "(custo_fixo_km + custo_pol_km * D) * 1000 * f_fluido",
                    "valor por km informado": "custo_fixo_km * 1000 * f_fluido"}),
    "comprimento": _e("Comprimento do duto", "L", "km", "dist * f_tracado",
                      "Distância em linha reta (geodésica) vezes o fator de traçado (1 = linha reta, como no PIBIC)."),
    "custo_duto": _e("Custo do duto", "custo", "R$", "L * custo_km", "Comprimento vezes o custo por km."),
    "espaco_simples": _e("Espaço — método simples (PIBIC)", "oe", "m³ oe", "Np + Gp / gas_por_oe",
                         "Volume produzido em m³ de óleo equivalente: óleo e condensado mais o gás convertido pela "
                         "convenção da ANP. Vale para todo campo com produção.",
                         {"só óleo e condensado": "Np",
                          "com a água líquida (produzida − injetada)": "Np + Gp / gas_por_oe + max(0, Wp - Wi)"}),
    "gas_livre": _e("Gás livre produzido", "Gl", "m³", "max(0, Gp - Np * Rs)",
                    "Gás produzido menos o que estava dissolvido no óleo (Np·Rs): é o gás que ocupava poros como "
                    "gás livre. Sem Rs, todo o gás conta como livre."),
    "espaco_poroso": _e("Espaço poroso liberado (voidage)", "V", "m³ de reservatório",
                        "Np * Bo + Gl * Bg + (Wp - Wi) * Bw - Gi * Bg",
                        "Volume que a produção liberou no reservatório, em condições de reservatório (método baseado "
                        "na produção, Bachu et al., CSLF 2007). Não considera influxo de aquífero.",
                        {"sem água e injeção": "Np * Bo + Gl * Bg"}),
    "pressao": _e("Pressão do reservatório", "P", "bar", "p_atm + grad_p * prof",
                  "Pressão hidrostática inicial na profundidade do reservatório: a pressão a que o reservatório "
                  "volta com a injeção."),
    "temperatura": _e("Temperatura do reservatório", "T", "°C", "t_sup + grad_t * max(0, prof - lamina) / 1000",
                      "Temperatura na superfície mais o gradiente geotérmico. No mar, parte da temperatura do fundo do mar e "
                      "conta só a rocha, sem a lâmina d'água."),
    "massa": _e("Massa que cabe no espaço poroso", "m", "t", "V * rho * ef / 1000",
                "Espaço poroso vezes a densidade do fluido nas condições do reservatório e a eficiência de ocupação."),
    "massa_util": _e("Massa útil", "m_util", "t", "m * (1 - colchao)",
                     "Para gás armazenado (H₂, CH₄), parte fica no reservatório como gás de colchão para manter a "
                     "pressão. CO₂ é armazenamento permanente: colchão = 0."),
    "volume_padrao": _e("Volume na condição padrão", "Vp", "m³", "m_util * 1000 / rho_padrao",
                        "A massa útil expressa em volume a 20 °C e 1 atm."),
    "energia": _e("Energia útil (H₂)", "E", "MWh", "m_util * pci_h2",
                  "Massa útil (t) vezes o PCI (kWh/kg): t × kWh/kg = MWh."),
    "indicador": _e("Indicador: custo ÷ capacidade", "ind", "R$ por unidade de capacidade", "custo / capacidade",
                    "O indicador do PIBIC: investimento no duto por unidade de espaço. Menor = mais viável."),
}
SIMBOLOS.update({"Vp": ("volume útil na condição padrão", "m³"), "E": ("energia útil", "MWh"),
                 "ind": ("indicador", "R$ por unidade"),
                 "Tc": ("temperatura crítica do fluido", "K"), "Pc": ("pressão crítica do fluido", "bar"),
                 "w": ("fator acêntrico ω do fluido", "—"), "M": ("massa molar do fluido", "g/mol"),
                 "Z_RA": ("Z de Rackett do fluido (Peneloux)", "—"),
                 "API": ("grau API do óleo", "°API"), "gg": ("densidade relativa do gás (ar = 1)", "—"),
                 "go": ("densidade relativa do óleo (água = 1)", "—"), "Ppsia": ("pressão do reservatório", "psia"),
                 "TF": ("temperatura do reservatório", "°F"), "Rs_scf": ("razão de solubilidade", "scf/STB"),
                 "Tpc": ("temperatura pseudocrítica do gás", "K"), "Ppc": ("pressão pseudocrítica do gás", "bar"),
                 "Tpr": ("temperatura pseudorreduzida do gás", "—"), "Ppr": ("pressão pseudorreduzida do gás", "—"),
                 "Zg": ("fator de compressibilidade do gás do reservatório", "—"),
                 "p_padrao": ("pressão da condição padrão", "bar"), "t_padrao": ("temperatura da condição padrão", "°C")})

SIMBOLOS.update({
    "Qstd": ("vazão na condição padrão", "m³/d"), "rho_std": ("densidade do fluido na condição padrão", "kg/m³"),
    "rho_op": ("densidade do fluido nas condições do duto", "kg/m³"), "Qop": ("vazão nas condições do duto", "m³/d"),
    "v": ("velocidade máxima admitida no duto", "m/s"), "Dm": ("diâmetro interno mínimo", "m"),
    "Dcalc": ("diâmetro interno mínimo", "pol"), "f_infl": ("fator de correção pela inflação", "—"),
})

SIMBOLOS.update({
    "lamina": ("lâmina d'água (0 em terra)", "m"), "anos": ("anos de operação", "anos"), "dias": ("dias de injeção por ano", "dias/ano"),
    "m_ano": ("massa injetada por ano", "t/ano"), "m_kg_s": ("vazão mássica nos dias de injeção", "kg/s"),
    "P_ent": ("pressão com que o fluido chega à compressão", "bar"), "P_comp": ("pressão na saída dos compressores", "bar"),
    "n_est": ("estágios de compressão", "—"), "k_gas": ("Cp/Cv do fluido", "—"), "T_ent": ("temperatura na entrada de cada estágio", "°C"),
    "ef_comp": ("eficiência dos compressores", "—"), "W": ("potência de compressão", "MW"),
    "rho_bomba": ("densidade do CO₂ no bombeamento", "kg/m³"), "eur_mw": ("custo da estação de compressão", "milhões de €/MW"),
    "cambio_eur": ("euro", "R$/€"), "cambio_usd": ("dólar", "R$/US$"), "usd_m": ("custo do poço por metro perfurado", "US$/m"),
    "n_pocos": ("poços novos", "—"), "c_pocos": ("custo dos poços", "R$"), "c_comp": ("custo da compressão", "R$"),
    "energia_eur": ("preço da energia elétrica", "€/MWh"), "c_energia": ("gasto com energia", "R$/ano"),
    "taxa": ("taxa de desconto real", "% ao ano"), "frc": ("parcela anual do investimento (recuperação do capital)", "por ano"),
    "om_duto": ("operação e manutenção do duto e dos poços", "% ao ano"),
    "om_comp": ("operação e manutenção da compressão", "% ao ano"), "invest": ("investimento total", "R$"),
    "c_om": ("operação e manutenção", "R$/ano"), "c_ano": ("custo por ano", "R$/ano"),
    "nivelado": ("custo completo por tonelada", "R$/t"),
})
EQUACOES.update({
    "massa_ano": _e("Massa injetada por ano (CO₂)", "m_ano", "t/ano", "m_util / anos",
                    "Enche o campo ao longo dos anos de operação, com a mesma quantidade por ano."),
    "massa_ano_estoque": _e("Massa injetada por ano (gás armazenado)", "m_ano", "t/ano", "m_util",
                            "O estoque útil entra e sai uma vez por ano, para ser usado nos meses de maior consumo."),
    "massa_ano_vazao": _e("Massa injetada por ano, limitada pela vazão", "m_ano", "t/ano", "min(m_ano, Qstd * rho_std * dias / 1000)",
                          "Se você informou a vazão do duto, não entra por ano mais do que ela leva."),
    "vazao_massa": _e("Vazão mássica", "m_kg_s", "kg/s", "m_ano * 1000 / (dias * 86400)", "Massa do ano nos dias de injeção."),
    "p_saida_co2": _e("Pressão na saída dos compressores (CO₂)", "P_comp", "bar", "min(P, Pc)",
                      "Até a pressão crítica o CO₂ é comprimido como gás. Daí em diante é bombeado como líquido "
                      "(McCollum e Ogden, 2006)."),
    "p_saida": _e("Pressão na saída dos compressores", "P_comp", "bar", "P",
                  "A pressão do reservatório. O peso do fluido no poço ajuda a injetar e não é descontado: a potência fica "
                  "um pouco acima da real."),
    "potencia": _e("Potência de compressão", "W", "MW",
                   "m_kg_s / (M / 1000) * 8.314462618 * (T_ent + 273.15) * n_est * k_gas / (k_gas - 1) * "
                   "(max(1, P_comp / P_ent) ^ ((k_gas - 1) / (k_gas * n_est)) - 1) / ef_comp / 1000000",
                   "Compressão em estágios iguais, com resfriamento entre eles, para gás ideal."),
    "potencia_bomba": _e("Potência com o bombeamento do CO₂", "W", "MW",
                         "W + m_kg_s * max(0, P - max(P_comp, P_ent)) * 100000 / (rho_bomba * ef_comp) / 1000000",
                         "Soma a bomba que leva o CO₂ denso da pressão crítica até a do reservatório."),
    "custo_pocos": _e("Custo dos poços", "c_pocos", "R$", "n_pocos * prof * usd_m * cambio_usd",
                      "Metros perfurados até o reservatório vezes o custo médio por metro. Se você vai reaproveitar poços do campo, "
                      "ponha 0 ou o número de poços novos."),
    "custo_compressao": _e("Custo da estação de compressão", "c_comp", "R$", "W * eur_mw * 1000000 * cambio_eur",
                           "Potência vezes o custo por MW instalado."),
    "energia_compressao": _e("Gasto com energia por ano", "c_energia", "R$/ano", "W * 24 * dias * energia_eur * cambio_eur",
                             "A potência, ligada o dia todo nos dias de injeção."),
    "recuperacao": _e("Parcela anual do investimento", "frc", "por ano",
                      "(taxa / 100) * (1 + taxa / 100) ^ anos / ((1 + taxa / 100) ^ anos - 1)",
                      "Fator de recuperação do capital: espalha o investimento em parcelas iguais, com a taxa de desconto."),
    "investimento": _e("Investimento total", "invest", "R$", "custo + c_pocos + c_comp", "Duto, poços e compressão."),
    "operacao": _e("Operação e manutenção por ano", "c_om", "R$/ano",
                   "(custo + c_pocos) * om_duto / 100 + c_comp * om_comp / 100", "Uma fração do investimento por ano."),
    "custo_ano": _e("Custo por ano", "c_ano", "R$/ano", "invest * frc + c_om + c_energia",
                    "Parcela do investimento, operação e energia."),
    "custo_nivelado": _e("Custo completo por tonelada", "nivelado", "R$/t", "c_ano / m_ano",
                         "Quanto custa cada tonelada injetada, com duto, poços, compressão e operação."),
})

_ST = "Standing (1947), correlação para óleos da Califórnia; faixa original: 16,5–63,8 °API, 100–258 °F. "
EQUACOES.update({
    "vazao_operacao": _e("Vazão nas condições do duto", "Qop", "m³/d", "Qstd * rho_std / rho_op",
                         "A vazão pedida está na condição padrão; na pressão e temperatura do duto o mesmo fluido ocupa "
                         "menos (ou mais) volume. Conserva a massa: Q·ρ é o mesmo nas duas condições."),
    "diametro_vazao": _e("Diâmetro mínimo pela vazão", "Dm", "m", "sqrt(4 * Qop / (3.141592653589793 * v * 86400))",
                         "Continuidade: Q = v·π·D²/4, resolvida para D. Dá o diâmetro **interno** mínimo para não passar "
                         "da velocidade máxima. Não considera queda de pressão ao longo do duto nem espessura da parede."),
    "diametro_pol": _e("Diâmetro mínimo em polegadas", "Dcalc", "pol", "Dm / 0.0254", "1 pol = 0,0254 m."),
    "custo_km_corrigido": _e("Custo do duto por km, corrigido pela inflação", "custo_km", "R$/km", "custo_km * f_infl",
                             "Leva o custo da data-base da referência até a data escolhida, multiplicando pelo "
                             "fator acumulado do índice (IPCA ou INCC-M). Só entra se você pedir a correção."),
    "p_psia": _e("Pressão em psia", "Ppsia", "psia", "P * 14.5038", "Conversão de bar para psia (as correlações "
                 "são em unidades de campo)."),
    "t_f": _e("Temperatura em °F", "TF", "°F", "T * 1.8 + 32", "Conversão de °C para °F."),
    "go": _e("Densidade relativa do óleo", "go", "—", "141.5 / (131.5 + API)", "Definição do grau API."),
    "rs_scf": _e("Razão de solubilidade (Standing)", "Rs_scf", "scf/STB",
                 "gg * ((Ppsia / 18.2 + 1.4) * 10 ^ (0.0125 * API - 0.00091 * TF)) ^ 1.2048",
                 _ST + "Supõe o óleo saturado na pressão inicial do reservatório (Rs na pressão de bolha = P)."),
    "rs": _e("Razão de solubilidade em m³/m³", "Rs", "m³/m³", "Rs_scf * 0.178108",
             "1 scf/STB = 0,178108 m³/m³."),
    "bo": _e("Fator volume-formação do óleo (Standing)", "Bo", "m³/m³",
             "0.9759 + 0.00012 * (Rs_scf * (gg / go) ^ 0.5 + 1.25 * TF) ^ 1.2", _ST + "Bo na pressão de bolha."),
    "tpc": _e("Temperatura pseudocrítica do gás (Sutton)", "Tpc", "K", "(169.2 + 349.5 * gg - 74 * gg ^ 2) / 1.8",
              "Sutton (1985), gás natural pela densidade relativa; a fórmula original dá °R (÷ 1,8 → K)."),
    "ppc": _e("Pressão pseudocrítica do gás (Sutton)", "Ppc", "bar", "(756.8 - 131 * gg - 3.6 * gg ^ 2) / 14.5038",
              "Sutton (1985); a fórmula original dá psia (÷ 14,5038 → bar)."),
    "tpr": _e("Temperatura pseudorreduzida", "Tpr", "—", "(T + 273.15) / Tpc", "Temperatura absoluta ÷ pseudocrítica."),
    "ppr": _e("Pressão pseudorreduzida", "Ppr", "—", "P / Ppc", "Pressão ÷ pseudocrítica."),
    "z_gas": _e("Fator de compressibilidade do gás (Papay)", "Zg", "—",
                "1 - 3.52 * Ppr / 10 ^ (0.9813 * Tpr) + 0.274 * Ppr ^ 2 / 10 ^ (0.8157 * Tpr)",
                "Papay (1968): forma explícita do gráfico de Standing-Katz; boa para Tpr entre 1,2 e 3 e Ppr até ~8."),
    "bg": _e("Fator volume-formação do gás", "Bg", "m³/m³", "Zg * (T + 273.15) / P * p_padrao / (t_padrao + 273.15)",
             "Volume no reservatório ÷ volume na condição padrão: Bg = Z·T·Pp ÷ (P·Tp)."),
})

# ====================================================================== leitor seguro de fórmulas
_FUNCOES = {"min": min, "max": max, "abs": abs, "sqrt": math.sqrt, "exp": math.exp, "ln": math.log,
            "log10": math.log10}
_OPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
        ast.Div: lambda a, b: a / b, ast.Pow: lambda a, b: a ** b}


class ErroEconomia(ValueError):
    pass


def compilar(expr: str, titulo: str = "fórmula") -> ast.Expression:
    """Lê a fórmula e recusa tudo que não seja número, variável, + − × ÷ ^ e as funções permitidas."""
    texto = (expr or "").strip().replace("^", "**").replace("×", "*").replace("÷", "/").replace("−", "-")
    if not texto:
        raise ErroEconomia(f"{titulo}: fórmula vazia.")
    if len(texto) > 500:
        raise ErroEconomia(f"{titulo}: fórmula longa demais.")
    try:
        arvore = ast.parse(texto, mode="eval")
    except SyntaxError:
        raise ErroEconomia(f"{titulo}: fórmula com erro de escrita: {expr}") from None
    for no in ast.walk(arvore):
        if isinstance(no, (ast.Expression, ast.Load, ast.operator, ast.unaryop)):
            if isinstance(no, ast.operator) and type(no) not in _OPS:
                raise ErroEconomia(f"{titulo}: operador não permitido em {expr} (use + − * / ^).")
            if isinstance(no, ast.unaryop) and not isinstance(no, (ast.USub, ast.UAdd)):
                raise ErroEconomia(f"{titulo}: operador não permitido em {expr}.")
            continue
        if isinstance(no, ast.BinOp) or isinstance(no, ast.UnaryOp) or isinstance(no, ast.Name):
            continue
        if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)) and not isinstance(no.value, bool):
            continue
        if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id in _FUNCOES and not no.keywords:
            continue
        raise ErroEconomia(f"{titulo}: só números, variáveis, + − * / ^ e {', '.join(_FUNCOES)}: {expr}")
    return arvore


def nomes(arvore: ast.Expression) -> set[str]:
    funcs = {n.func.id for n in ast.walk(arvore) if isinstance(n, ast.Call)}
    return {n.id for n in ast.walk(arvore) if isinstance(n, ast.Name)} - (funcs & set(_FUNCOES))


def avaliar_formula(arvore: ast.Expression, valores: dict) -> float:
    def ev(no):
        if isinstance(no, ast.Expression):
            return ev(no.body)
        if isinstance(no, ast.Constant):
            return float(no.value)
        if isinstance(no, ast.Name):
            return float(valores[no.id])
        if isinstance(no, ast.UnaryOp):
            v = ev(no.operand)
            return -v if isinstance(no.op, ast.USub) else v
        if isinstance(no, ast.BinOp):
            return _OPS[type(no.op)](ev(no.left), ev(no.right))
        if isinstance(no, ast.Call):
            return float(_FUNCOES[no.func.id](*[ev(a) for a in no.args]))
        raise ErroEconomia("fórmula inválida")
    v = ev(arvore)
    if isinstance(v, complex) or not math.isfinite(v):
        raise ValueError("resultado não é um número finito")
    return v


def fmt(v) -> str:
    """Número para a memória: até 6 algarismos significativos, vírgula decimal."""
    if v is None:
        return "—"
    if isinstance(v, str):
        return v
    v = float(v)
    if v == 0:
        return "0"
    a = abs(v)
    if 1e-3 <= a < 1e12:
        casas = max(0, 5 - int(math.floor(math.log10(a))))
        t = f"{v:,.{casas}f}"
        if "." in t:
            t = t.rstrip("0").rstrip(".")
        return t.replace(",", "§").replace(".", ",").replace("§", ".")
    m, e = f"{v:.5e}".split("e")
    return f"{m.rstrip('0').rstrip('.').replace('.', ',')}×10^{int(e)}"


def substituir(expr: str, valores: dict) -> str:
    """A fórmula com cada variável trocada pelo seu valor (os parênteses do usuário ficam)."""
    def troca(m):
        nome = m.group(1)
        if nome in _FUNCOES or nome not in valores:
            return nome
        v = valores[nome]
        t = fmt(v)
        return f"({t})" if isinstance(v, (int, float)) and v < 0 else t
    return re.sub(r"(?<![\w.])([A-Za-z_]\w*)\b(?!\s*\()", troca, expr)


# ====================================================================== memória de cálculo
class Falta(Exception):
    """Um dado necessário não existe (o método fica sem valor, com a lista do que falta)."""


class Memoria:
    """Registro de tudo que entrou e de cada passo: é o que torna o cálculo auditável."""

    def __init__(self, equacoes: dict):
        self.equacoes = equacoes            # id → fórmula escolhida
        self.valores: dict = {}
        self.entradas: list[dict] = []
        self.passos: list[dict] = []
        self.origens: dict = {}             # símbolo → (categoria, símbolos aproximados de que depende)
        self.faixas: dict = {}              # símbolo → {min, max, texto}: o que varia na faixa de incerteza

    def variar(self, simb: str, menor: float, maior: float, texto: str):
        if maior > menor:
            self.faixas[simb] = {"min": float(menor), "max": float(maior), "texto": texto}

    def entrada(self, simb: str, valor, fonte: str, grupo: str = "", unidade: str | None = None,
                origem: str | None = None, depende: list[str] | None = None):
        """`origem`: a categoria de `motor/origem.py` (None quando o valor falta ou não se aplica). `depende`: para um
        valor calculado fora das equações, os símbolos que entraram nele."""
        desc, un = SIMBOLOS.get(simb, (simb, ""))
        self.valores[simb] = valor
        aprox = self.aproximados(depende or [])
        self.origens[simb] = (origem, aprox)
        self.entradas.append({"simbolo": simb, "descricao": desc, "valor": valor, "unidade": unidade or un,
                              "fonte": fonte, "grupo": grupo, "origem": origem, "com_aproximacao": bool(aprox),
                              "depende": list(depende or [])})

    def aproximados(self, simbolos: list[str], locais: dict | None = None) -> list[str]:
        """Os símbolos aproximados que estão por trás destes, diretos ou por meio de outra conta."""
        saida: list[str] = []
        for s in simbolos:
            cat, atras = (locais or {}).get(s) or self.origens.get(s) or (None, [])
            for x in ([s] if cat == mor.APROXIMADO else []) + atras:
                if x not in saida:
                    saida.append(x)
        return saida

    def calcular(self, eq: str, metodo: str, local: dict | None = None, guardar: bool = True,
                 destino: list | None = None, origens: dict | None = None) -> float:
        """`origens`: a procedência dos valores de `local`, no formato de `self.origens`; ganha a do resultado."""
        info = EQUACOES[eq]
        expr = self.equacoes.get(eq) or info["padrao"]
        arvore = compilar(expr, info["titulo"])
        valores = {**self.valores, **(local or {})}
        desconhecidas = sorted(n for n in nomes(arvore) if n not in valores)
        if desconhecidas:
            raise ErroEconomia(f"Equação «{info['titulo']}»: variável desconhecida {', '.join(desconhecidas)}. "
                               f"Disponíveis aqui: {', '.join(sorted(k for k, v in valores.items() if v is not None))}.")
        vazias = sorted((n for n in nomes(arvore) if valores[n] is None), key=lambda n: _posicao(expr, n))
        if vazias:
            raise Falta(vazias)
        try:
            v = avaliar_formula(arvore, valores)
        except ZeroDivisionError:
            raise ErroEconomia(f"Equação «{info['titulo']}»: divisão por zero ({substituir(expr, valores)}).") from None
        except (ValueError, OverflowError) as e:
            raise ErroEconomia(f"Equação «{info['titulo']}»: {e} ({substituir(expr, valores)}).") from None
        usados = sorted(nomes(arvore), key=lambda n: _posicao(expr, n))
        alternativa = next((k for k, f in info["alternativas"].items() if _norm(f) == _norm(expr)), None)
        alterada = _norm(expr) != _norm(info["padrao"])
        passo = {"id": eq, "metodo": metodo, "titulo": info["titulo"], "explicacao": info["explicacao"],
                 "resultado_simbolo": info["resultado"], "equacao": expr, "padrao": info["padrao"],
                 "alterada": alterada, "alternativa": alternativa,
                 "personalizada": alterada and alternativa is None,
                 "variaveis": [{"simbolo": n, "valor": valores[n], "descricao": SIMBOLOS.get(n, (n, ""))[0],
                                "unidade": SIMBOLOS.get(n, ("", ""))[1]} for n in usados],
                 "substituida": substituir(expr, valores), "resultado": v, "unidade": info["unidade"]}
        aprox = self.aproximados(usados, origens)
        categoria = mor.APROXIMADO if eq in EQUACOES_CORRELACAO and not alterada else mor.CALCULADO
        passo.update(origem=categoria, com_aproximacao=bool(aprox), aproximados=aprox)
        (destino if destino is not None else self.passos).append(passo)
        if guardar:
            self.valores[info["resultado"]] = v
            self.origens[info["resultado"]] = (categoria, aprox)
        elif origens is not None:
            origens[info["resultado"]] = (categoria, aprox)
        return v

    def nota(self, titulo: str, metodo: str, texto: str, detalhes: list | None = None, resultado=None,
             unidade: str = "", simbolo: str | None = None, depende: list[str] | None = None):
        """Passo que não é uma fórmula editável (ex.: a equação de estado), com o detalhe intermediário. Com `simbolo`,
        o resultado passa a valer nas contas seguintes, com a procedência herdada de `depende`."""
        aprox = self.aproximados(depende or [])
        self.passos.append({"id": "nota", "metodo": metodo, "titulo": titulo, "explicacao": texto,
                            "detalhes": detalhes or [], "resultado": resultado, "unidade": unidade, "alterada": False,
                            "resultado_simbolo": simbolo, "origem": mor.CALCULADO, "com_aproximacao": bool(aprox),
                            "aproximados": aprox,
                            "variaveis": [{"simbolo": n, "valor": self.valores.get(n),
                                           "descricao": SIMBOLOS.get(n, (n, ""))[0],
                                           "unidade": SIMBOLOS.get(n, ("", ""))[1]} for n in depende or []]})
        if simbolo:
            self.valores[simbolo] = resultado
            self.origens[simbolo] = (mor.CALCULADO, aprox)


def _posicao(expr: str, nome: str) -> int:
    m = re.search(rf"(?<![\w.]){re.escape(nome)}\b", expr)
    return m.start() if m else len(expr)


def _norm(expr: str) -> str:
    return re.sub(r"\s+", "", (expr or "").replace("^", "**"))


# ====================================================================== parâmetros
def _num(v):
    if v is None or (isinstance(v, str) and not v.strip()):
        return None
    if isinstance(v, str):
        v = v.strip().replace(" ", "")
        v = v.replace(".", "").replace(",", ".") if "," in v else v
    try:
        x = float(v)
    except (TypeError, ValueError):
        raise ErroEconomia(f"Número inválido: {v!r}.") from None
    if not math.isfinite(x):
        raise ErroEconomia(f"Número inválido: {v!r}.")
    return x


def guardados(salvos: dict | None) -> dict:
    """Os valores que a pessoa usou no campo. Até a 2.4 a tela gravava também os padrões da época: sem isto, a eficiência 1 e a
    referência em terra voltariam como se tivessem sido escolhidas."""
    g = dict(salvos or {})
    if g and "usar_lidos" not in g:
        if _num(g.get("eficiencia")) == 1:
            g.pop("eficiencia")
        if g.get("fonte_custo") == "pig2024" and _num(g.get("custo_mil_pol_km")) in (None, 488):
            g.pop("fonte_custo")
            g.pop("custo_mil_pol_km", None)
    return g


def _para_mar(ambiente: str | None) -> bool:
    """Campo só no mar. Em parte em terra, vale a referência em terra, com aviso."""
    return (ambiente or "").strip().lower() == "mar"


def parametros(dados: dict | None, ambiente: str | None = None) -> dict:
    """Os parâmetros do usuário sobre os padrões, conferidos (inclusive constantes e equações). `ambiente` ("terra", "mar"…)
    escolhe a referência de custo quando ela é automática."""
    dados = dados or {}
    p = dict(PADROES)
    for k, v in dados.items():
        if k not in PADROES:
            continue
        if k in ("fonte_custo", "fluido", "estimar_pvt", "diametro_modo", "corrigir_inflacao", "infraestrutura",
                 "usar_lidos"):
            p[k] = str(v) if v else PADROES[k]
            continue
        if k in ("data_ref", "data_base_custo", "data_cambio"):
            p[k] = str(v).strip() if v else None
            continue
        x = _num(v)
        if x is None:
            p[k] = PADROES[k]
            continue
        lo, hi = LIMITES[k]
        if not lo <= x <= hi:
            raise ErroEconomia(f"{ROTULOS[k]}: {x:g} fora do intervalo aceito ({lo:g} a {hi:g}).")
        p[k] = x
    if p["fluido"] not in FLUIDOS:
        raise ErroEconomia(f"Fluido desconhecido: {p['fluido']}.")
    if p["estimar_pvt"] not in ("sim", "nao"):
        raise ErroEconomia("Estimar Bo, Rs e Bg: use sim ou nao.")
    if p["diametro_modo"] not in MODOS_DIAMETRO:
        raise ErroEconomia(f"Diâmetro: use {', '.join(MODOS_DIAMETRO)}.")
    if p["corrigir_inflacao"] not in INDICES_INFLACAO:
        raise ErroEconomia(f"Correção pela inflação: use {', '.join(INDICES_INFLACAO)}.")
    if p["infraestrutura"] not in INFRAESTRUTURAS:
        raise ErroEconomia(f"Infraestrutura: use {', '.join(INFRAESTRUTURAS)}.")
    if p["usar_lidos"] not in ("sim", "nao"):
        raise ErroEconomia("Usar o que foi lido nos poços: use sim ou nao.")
    p["inflacao"] = dados.get("inflacao") if isinstance(dados.get("inflacao"), dict) else None
    p["referencia_auto"] = p["fonte_custo"] == "auto"
    if p["referencia_auto"]:
        p["fonte_custo"] = REFERENCIA_AUTO["mar" if _para_mar(ambiente) else "terra"]
        por_amb = dados.get("inflacao_mar")
        if _para_mar(ambiente) and isinstance(por_amb, dict):       # cada referência tem a sua data-base, logo o seu fator
            p["inflacao"], p["fator_inflacao"] = por_amb, float(por_amb["fator"])
    fonte = next((f for f in FONTES_CUSTO if f["id"] == p["fonte_custo"]), None)
    if fonte is None and p["fonte_custo"] != "manual":
        raise ErroEconomia(f"Referência de custo desconhecida: {p['fonte_custo']}.")
    if fonte is not None:            # custo não informado → o da referência; informado e diferente → manual
        if _num(dados.get("custo_mil_pol_km")) is None:
            p["custo_mil_pol_km"] = float(fonte["r_mil_pol_km"])
        elif abs(p["custo_mil_pol_km"] - fonte["r_mil_pol_km"]) > 1e-9:
            p["fonte_custo"] = "manual"
            p["referencia_auto"] = False
    elif p["custo_mil_pol_km"] is None:
        raise ErroEconomia("Informe o custo por polegada·km ou escolha uma referência.")
    # constantes
    const = {}
    for k, v in (dados.get("constantes") or {}).items():
        if k not in CONSTANTES:
            raise ErroEconomia(f"Constante desconhecida: {k}.")
        x = _num(v)
        if x is None:
            continue
        lo, hi = CONSTANTES[k]["faixa"]
        if not lo <= x <= hi:
            raise ErroEconomia(f"{CONSTANTES[k]['rotulo']}: {x:g} fora do intervalo aceito ({lo:g} a {hi:g}).")
        if abs(x - CONSTANTES[k]["valor"]) > 1e-12:
            const[k] = x
    p["constantes"] = const
    # equações: só as diferentes do padrão; conferidas (escrita e variáveis)
    eqs = {}
    for k, v in (dados.get("equacoes") or {}).items():
        if k not in EQUACOES:
            raise ErroEconomia(f"Equação desconhecida: {k}.")
        texto = str(v or "").strip()
        if not texto or _norm(texto) == _norm(EQUACOES[k]["padrao"]):
            continue
        arv = compilar(texto, EQUACOES[k]["titulo"])
        estranhas = sorted(n for n in nomes(arv) if n not in SIMBOLOS)
        if estranhas:
            raise ErroEconomia(f"Equação «{EQUACOES[k]['titulo']}»: variável desconhecida {', '.join(estranhas)}.")
        if EQUACOES[k]["resultado"] in nomes(arv):
            raise ErroEconomia(f"Equação «{EQUACOES[k]['titulo']}»: o resultado não pode aparecer na própria fórmula.")
        eqs[k] = texto
    p["equacoes"] = eqs
    return p


def constante(p: dict, k: str) -> float:
    return p["constantes"].get(k, CONSTANTES[k]["valor"])


def _fonte_const(p: dict, k: str) -> str:
    c = CONSTANTES[k]
    if k in p["constantes"]:
        return f"alterada pelo usuário (padrão {fmt(c['valor'])} — {c['fonte']})"
    return f"padrão — {c['fonte']}"


def _origem_const(p: dict, k: str) -> str:
    if k in p["constantes"]:
        return mor.INFORMADO
    return mor.APROXIMADO if k in CONSTANTES_APROXIMADAS else mor.CONSTANTE


# ====================================================================== produção acumulada
def _ano(texto) -> int | None:
    m = re.search(r"(19|20)\d{2}", str(texto or ""))
    return int(m.group(0)) if m else None


_SOMAS = ("SUM(COALESCE(oleo_m3, 0) + COALESCE(condensado_m3, 0)) AS np, "
          "SUM(COALESCE(gas_assoc_mil_m3, 0) + COALESCE(gas_nassoc_mil_m3, 0)) * 1000 AS gp, "
          "SUM(COALESCE(agua_m3, 0)) AS wp, "
          "SUM(COALESCE(inj_agua_rec_m3, 0) + COALESCE(inj_agua_desc_m3, 0) + COALESCE(inj_polimeros_m3, 0) + "
          "COALESCE(inj_outros_m3, 0) + COALESCE(inj_vapor_t, 0)) AS wi, "
          "SUM(COALESCE(inj_gas_mil_m3, 0) + COALESCE(inj_co2_mil_m3, 0) + COALESCE(inj_n2_mil_m3, 0)) * 1000 AS gi")


def acumulados(banco: Banco, campo: str) -> dict:
    """Óleo, gás, água produzidos e injetados desde o início do campo — o melhor que os dados
    guardados permitem — e de onde veio cada número. Volumes em m³ (gás em m³ padrão)."""
    chave = mpr.chave_campo(campo)
    ficha = mpr.campo_guardado(banco, campo) or {}
    pd = ficha.get("pd") or {}
    acu = pd.get("acumulada") or {}
    inicio = _ano((ficha.get("ficha") or {}).get("inicio_producao")) or _ano(pd.get("inicio_producao"))
    with banco.conexao() as c:
        s = c.execute(f"SELECT MIN(periodo) AS de, MAX(periodo) AS ate, COUNT(*) AS n, "
                      f"COUNT(DISTINCT periodo) AS meses, {_SOMAS} FROM producao_poco WHERE campo = ?",
                      (chave,)).fetchone()
    serie = dict(s) if s and s["n"] else None
    avisos: list[str] = []
    lacunas: list[str] = []
    if serie:                         # meses sem nenhuma linha no meio da série
        lacunas = _lacunas(banco, chave, serie["de"], serie["ate"])
        serie["meses_faltando"] = len(lacunas)
    # com todos os arquivos daqueles anos lidos, mês sem linha é mês sem registro na ANP, não arquivo que faltou
    lidos = ficha.get("anos_lidos")
    sem_registro = bool(lacunas and lidos and lidos[0] <= int(lacunas[0][:4]) and int(lacunas[-1][:4]) <= lidos[1])
    oleo_pd = sum(acu.get(k) or 0 for k in ("oleo_milhoes_m3", "condensado_milhoes_m3")) * 1e6
    if acu.get("gas_total_milhoes_m3") is not None:
        gas_pd = acu["gas_total_milhoes_m3"] * 1e6
    else:
        gas_pd = sum(acu.get(k) or 0 for k in ("gas_associado_milhoes_m3", "gas_nao_associado_milhoes_m3")) * 1e6
    tem_pd = bool(oleo_pd or gas_pd)
    # os meses sem registro só contam como zero se o acumulado do Plano de Desenvolvimento não desmentir
    contradiz_pd = sem_registro and tem_pd and _contradiz_pd(banco, chave, acu.get("data") or "", oleo_pd + gas_pd / 1000)
    # sem data de início, a série é completa se o SIAPP leu tudo o que a ANP publica, desde 1941
    desde_o_inicio = bool(serie and (int(serie["de"][:4]) <= inicio if inicio else lidos and lidos[0] <= ANO_INICIAL_ANP))
    completa = bool(desde_o_inicio and (not lacunas or (sem_registro and not contradiz_pd)))
    out = {"inicio_producao": inicio, "serie": serie, "serie_completa": completa,
           "meses_sem_registro": lacunas if completa else []}

    if completa:
        out.update(np=serie["np"], gp=serie["gp"], wp=serie["wp"], wi=serie["wi"], gi=serie["gi"],
                   fonte=f"produção mensal da ANP, {_mes(serie['de'])} a {_mes(serie['ate'])} (todo o histórico)",
                   ate=serie["ate"], origem=mor.MEDIDO)
        if lacunas:
            avisos.append(f"{_n_meses(len(lacunas))} sem nenhum registro na ANP no meio da série ({_trechos(lacunas)}). "
                          "O SIAPP conta como sem produção: se o campo produziu nesses meses, a capacidade está subestimada.")
    elif tem_pd:
        data = acu.get("data") or ""
        out.update(np=oleo_pd, gp=gas_pd, wp=None, wi=None, gi=None, ate=None, origem=mor.MEDIDO,
                   fonte=f"produção acumulada do Plano de Desenvolvimento ({pd.get('fonte') or 'BAR'}"
                         f"{', ' + data if data else ''})")
        if len(data) == 10:
            corte = f"{data[6:10]}-{data[3:5]}"
            out["ate"] = corte
            with banco.conexao() as c:
                d = c.execute(f"SELECT MAX(periodo) AS ate, COUNT(*) AS n, {_SOMAS} FROM producao_poco "
                              "WHERE campo = ? AND periodo > ?", (chave, corte)).fetchone()
                continua = c.execute("SELECT COUNT(*) FROM producao_poco WHERE campo = ? AND periodo = ?",
                                     (chave, _mes_seguinte(corte))).fetchone()[0]
            if d and d["n"] and continua:
                out["np"] += d["np"] or 0
                out["gp"] += d["gp"] or 0
                out["ate"] = d["ate"]
                out["fonte"] += f" + produção mensal até {_mes(d['ate'])}"
        avisos.append("Água produzida e fluidos injetados ficam de fora do espaço poroso: só existem na série "
                      "mensal, que não cobre todo o histórico do campo. "
                      + ("A soma dos meses registrados na ANP fica bem abaixo do acumulado do Plano de Desenvolvimento, por "
                         "isso vale o do Plano." if contradiz_pd else _como_completar(serie, inicio, lacunas, lidos)))
    elif serie:
        out.update(np=serie["np"], gp=serie["gp"], wp=None, wi=None, gi=None, ate=serie["ate"], origem=mor.APROXIMADO,
                   fonte=f"produção mensal da ANP, {_mes(serie['de'])} a {_mes(serie['ate'])} — só o período baixado")
        if desde_o_inicio:
            motivo = f"sem dados de {_n_meses(len(lacunas))} no meio da série: {_trechos(lacunas)}"
        else:
            motivo = (f"a série baixada começa em {_mes(serie['de'])}"
                      + (f", mas o campo produz desde {inicio}" if inicio else " e o início do campo é desconhecido"))
        avisos.append(f"Produção incompleta ({motivo}): a capacidade fica subestimada. "
                      + _como_completar(serie, inicio, lacunas, lidos))
    else:
        raise ErroEconomia(f"Nada da produção de {campo} guardado: baixe em Acervo › "
                           "Produção da ANP.")
    out["avisos"] = avisos
    return out


def _contradiz_pd(banco: Banco, chave: str, data: str, oe_pd: float) -> bool:
    """A série mensal até a data do Plano de Desenvolvimento soma menos de 90% do acumulado que ele declara (em óleo
    equivalente)? Então os meses sem registro não eram zero."""
    if len(data) != 10 or oe_pd <= 0:
        return False
    with banco.conexao() as c:
        r = c.execute(f"SELECT {_SOMAS} FROM producao_poco WHERE campo = ? AND periodo <= ?",
                      (chave, f"{data[6:10]}-{data[3:5]}")).fetchone()
    return (r["np"] or 0) + (r["gp"] or 0) / 1000 < 0.9 * oe_pd


ANO_INICIAL_ANP = 1941             # primeiro ano da produção por poço publicada pela ANP


def _lacunas(banco: Banco, chave: str, de: str, ate: str) -> list[str]:
    """Meses entre o primeiro e o último da série sem nenhuma linha de produção do campo."""
    with banco.conexao() as c:
        tem = {r[0] for r in c.execute("SELECT DISTINCT periodo FROM producao_poco WHERE campo = ?", (chave,))}
    fora, m = [], de
    while m < ate:
        if m not in tem:
            fora.append(m)
        m = _mes_seguinte(m)
    return fora


def _trechos(meses: list[str], maximo: int = 4) -> str:
    """["2010-02", "2010-03", "2012-05"] → "02/2010 a 03/2010, 05/2012"."""
    grupos: list[list[str]] = []
    for m in meses:
        if grupos and _mes_seguinte(grupos[-1][1]) == m:
            grupos[-1][1] = m
        else:
            grupos.append([m, m])
    textos = [_mes(a) if a == b else f"{_mes(a)} a {_mes(b)}" for a, b in grupos[:maximo]]
    resto = len(grupos) - maximo
    return ", ".join(textos) + (f" e mais {resto} trecho(s)" if resto > 0 else "")


def _n_meses(n: int) -> str:
    return "1 mês" if n == 1 else f"{n} meses"


def _como_completar(serie: dict | None, inicio: int | None, lacunas: list[str], lidos: list | None = None) -> str:
    onde = "em Acervo › Produção da ANP"
    if serie and inicio and int(serie["de"][:4]) <= inicio and lacunas:
        return (f"Baixe de novo a produção com \"todo o histórico\" {onde}: com todos os arquivos lidos, o SIAPP sabe se "
                "esses meses faltam na ANP ou só no projeto.")
    if serie and inicio and lidos and lidos[0] <= inicio:
        return ("Todos os arquivos da ANP desde o início do campo já foram lidos, e não há nada com este nome antes disso. O campo "
                "pode ter mudado de nome.")
    return f"Baixe a produção com \"todo o histórico\" {onde}."


def _mes(p: str | None) -> str:
    return f"{p[5:7]}/{p[:4]}" if p else "—"


def _mes_seguinte(p: str) -> str:
    a, m = int(p[:4]), int(p[5:7])
    return f"{a + (m == 12)}-{m % 12 + 1:02d}"



# ====================================================================== densidade (Peng-Robinson)
R = 8.314462618                     # J/(mol·K)


def densidade(fluido: str, pressao_bar: float, temperatura_c: float, p: dict | None = None,
              detalhes: list | None = None) -> float:
    """kg/m³ por Peng-Robinson (1976) com translação de volume de Peneloux (1982). Contra as
    equações de referência (NIST/CoolProp): CO₂ dentro de ~7% (o pior perto do ponto crítico),
    H₂ e CH₄ dentro de ~5%, entre 60 e 300 bar. As propriedades críticas vêm das constantes
    (editáveis); `detalhes` recebe cada valor intermediário, para a memória de cálculo."""
    p = p or {"constantes": {}}
    tc, pc = constante(p, f"{fluido}_tc"), constante(p, f"{fluido}_pc") * 1e5
    w, M, zra = constante(p, f"{fluido}_w"), constante(p, f"{fluido}_m") / 1000, constante(p, f"{fluido}_zra")
    T, P = temperatura_c + 273.15, pressao_bar * 1e5
    k = 0.37464 + 1.54226 * w - 0.26992 * w ** 2
    alfa = (1 + k * (1 - math.sqrt(T / tc))) ** 2
    a = 0.45724 * R ** 2 * tc ** 2 / pc * alfa
    b = 0.07780 * R * tc / pc
    A, B = a * P / (R * T) ** 2, b * P / (R * T)
    coef = [1.0, -(1 - B), A - 3 * B * B - 2 * B, -(A * B - B * B - B ** 3)]
    raizes = np.roots(coef)
    reais = [float(z.real) for z in raizes if abs(z.imag) < 1e-9 and z.real > B]
    s2 = math.sqrt(2)

    def g(Z):                        # energia de Gibbs residual (ln φ): fica a raiz estável
        return Z - 1 - math.log(Z - B) - A / (2 * s2 * B) * math.log((Z + (1 + s2) * B) / (Z + (1 - s2) * B))
    Z = min(reais, key=g)
    c = 0.40768 * (0.29441 - zra) * R * tc / pc
    v = Z * R * T / P - c
    rho = M / v
    if detalhes is not None:
        detalhes += [
            ("T (K)", "T + 273,15", T), ("Tr", "T / Tc", T / tc),
            ("κ", "0,37464 + 1,54226·ω − 0,26992·ω²", k), ("α", "[1 + κ·(1 − √Tr)]²", alfa),
            ("a (Pa·m⁶/mol²)", "0,45724·R²·Tc²/Pc·α", a), ("b (m³/mol)", "0,07780·R·Tc/Pc", b),
            ("A", "a·P/(R·T)²", A), ("B", "b·P/(R·T)", B),
            ("raízes reais de Z", "Z³ − (1−B)Z² + (A−3B²−2B)Z − (AB−B²−B³) = 0", ", ".join(fmt(z) for z in reais)),
            ("Z", "raiz de menor energia de Gibbs", Z),
            ("c (m³/mol)", "0,40768·(0,29441 − Z_RA)·R·Tc/Pc (Peneloux)", c),
            ("v (m³/mol)", "Z·R·T/P − c", v), ("ρ (kg/m³)", "M / v", rho)]
    return float(rho)


def profundidade_campo(banco: Banco, campo: str) -> float | None:
    """Mediana da profundidade vertical final dos poços do campo no cadastro."""
    from . import condicoes as mco
    alvo = mpr.chave_campo(campo)
    with banco.conexao() as c:
        rows = c.execute("SELECT campo, prof_vertical, prof_sondador, mesa_rotativa FROM pocos WHERE campo IS NOT NULL").fetchall()
    profs = [mco.fim_do_poco(r) for r in rows if mpr.chave_campo(r["campo"] or "") == alvo]
    profs = [x for x in profs if x and x > 0]
    return float(median(profs)) if profs else None


def _arquivos_producao(banco: Banco, campo: str) -> list[str]:
    with banco.conexao() as c:
        return [r[0] for r in c.execute("SELECT DISTINCT arquivo FROM producao_poco WHERE campo = ? ORDER BY arquivo",
                                        (mpr.chave_campo(campo),)) if r[0]]


# ====================================================================== avaliação
ROTULO_FALTA = {"Bo": "Bo", "Bg": "Bg", "prof": "profundidade ou P e T", "V": "espaço poroso"}
ROTULO_FALTA_EST = {"Bo": "Bo (ou o grau API, para estimar)", "Bg": "Bg (ou profundidade ou P e T, para estimar)"}


def _informado(p: dict, k: str) -> str:
    return "informado pelo usuário" if p.get(k) != PADROES.get(k) else FONTES_PADRAO.get(k, "padrão do SIAPP")


def _origem_param(p: dict, k: str) -> str:
    return mor.INFORMADO if p.get(k) != PADROES.get(k) else mor.APROXIMADO


def _custo_por_km(mem: "Memoria", p: dict):
    """Entradas e passo do custo do duto por km (comum ao campo e às áreas em lote)."""
    fl = p["fluido"]
    ref = next((f for f in FONTES_CUSTO if f["id"] == p["fonte_custo"]), None)
    G = "Custo do duto"
    mem.entrada("custo_pol_km", p["custo_mil_pol_km"],
                f"{ref['rotulo']}, data-base {ref['data_base']}" if ref else "informado pelo usuário", G,
                origem=mor.APROXIMADO if ref else mor.INFORMADO)
    if ref and p["corrigir_inflacao"] == "nao":          # corrigido, cada referência teria a sua data-base: fica fixo
        vs = [f["r_mil_pol_km"] for f in FONTES_CUSTO if f["ambiente"] == ref["ambiente"]]
        onde = "no mar" if ref["ambiente"] == "mar" else "em terra"
        mem.variar("custo_pol_km", min(vs), max(vs),
                   f"custo de referência de R$ {fmt(min(vs))} a {fmt(max(vs))} mil por pol·km (projetos da EPE {onde})")
    mem.entrada("custo_fixo_km", p["custo_fixo_km"], _informado(p, "custo_fixo_km"), G,
                origem=_origem_param(p, "custo_fixo_km"))
    D, fonte_D, origem_D, atras_D = _diametro(mem, p)
    p["diametro_usado_pol"] = D
    mem.entrada("D", D, fonte_D, G, origem=origem_D, depende=atras_D)
    mem.entrada("f_fluido", constante(p, f"f_{fl}"), f"constante f_{fl}: " + _fonte_const(p, f"f_{fl}"), G,
                origem=_origem_const(p, f"f_{fl}"))
    mem.entrada("f_tracado", p["fator_tracado"], _informado(p, "fator_tracado"), G,
                origem=_origem_param(p, "fator_tracado"))
    if p["fator_tracado"] == PADROES["fator_tracado"]:
        mem.variar("f_tracado", 1.0, TRACADO_MAX_FAIXA,
                   f"duto da linha reta até {round((TRACADO_MAX_FAIXA - 1) * 100)}% mais longo")
    custo = mem.calcular("custo_km", "custo")
    if p["corrigir_inflacao"] != "nao" and abs(p["fator_inflacao"] - 1.0) > 1e-12:
        inf = p.get("inflacao") or {}
        mem.entrada("f_infl", p["fator_inflacao"],
                    (f"{inf.get('rotulo', p['corrigir_inflacao'].upper())}, de {inf.get('de', '?')} a {inf.get('ate', '?')} "
                     f"({inf.get('meses', '?')} meses; série baixada em {str(inf.get('baixado_em', '?'))[:10]})"), G,
                    origem=mor.CALCULADO)
        custo = mem.calcular("custo_km_corrigido", "custo")
    return custo, ref


def _diametro(mem: "Memoria", p: dict) -> tuple[float, str, str, list[str]]:
    """Diâmetro usado no custo (o informado ou o calculado pela vazão, com passos na memória), a fonte, a procedência
    e os símbolos de que depende."""
    modo = p["diametro_modo"]
    if modo == "informado":
        return p["diametro_pol"], _informado(p, "diametro_pol"), _origem_param(p, "diametro_pol"), []
    faltam = [ROTULOS[k] for k in ("vazao_sm3_d", "p_duto_bar", "t_duto_c") if p[k] is None]
    if faltam:
        raise ErroEconomia("Diâmetro pela vazão: informe " + ", ".join(faltam) + ".")
    fl, G = p["fluido"], "Diâmetro pela vazão"
    p_std, t_std = constante(p, "p_padrao"), constante(p, "t_padrao")
    rho_std, rho_op = densidade(fl, p_std, t_std, p), densidade(fl, p["p_duto_bar"], p["t_duto_c"], p)
    mem.entrada("Qstd", p["vazao_sm3_d"], "informada pelo usuário", G, origem=mor.INFORMADO)
    mem.entrada("rho_std", rho_std,
                f"Peng-Robinson com translação de Peneloux a {p_std:g} bar e {t_std:g} °C (condição padrão da ANP)", G,
                origem=mor.CALCULADO)
    mem.entrada("rho_op", rho_op,
                f"Peng-Robinson com translação de Peneloux a {p['p_duto_bar']:g} bar e {p['t_duto_c']:g} °C (informadas)", G,
                origem=mor.CALCULADO)
    mem.entrada("v", p["vel_max_m_s"], "informada pelo usuário" if p["vel_max_m_s"] != PADROES["vel_max_m_s"]
                else "valor de partida do SIAPP, não é norma nem limite de projeto: informe o do seu duto", G,
                origem=_origem_param(p, "vel_max_m_s"))
    mem.calcular("vazao_operacao", "diametro")
    mem.calcular("diametro_vazao", "diametro")
    calc = mem.calcular("diametro_pol", "diametro")
    if modo == "vazao":
        return calc, f"calculado pela vazão (diâmetro interno mínimo, {calc:.2f} pol)", mor.CALCULADO, ["Dcalc"]
    cm = next((d for d in DIAMETROS_COMERCIAIS_POL if d >= calc), None)
    if cm is None:
        raise ErroEconomia(f"O diâmetro calculado ({calc:.1f} pol) passa do maior tamanho comercial da lista "
                           f"({DIAMETROS_COMERCIAIS_POL[-1]} pol): reduza a vazão ou aumente a pressão do duto.")
    mem.nota("Tamanho comercial", "diametro",
             f"Primeiro tamanho nominal (NPS) da lista usual de tubos de aço igual ou maior que {calc:.2f} pol: {cm} pol. "
             "Tamanho nominal não é diâmetro interno: confira com o fornecedor.", resultado=cm, unidade="pol")
    return float(cm), f"{cm} pol: tamanho comercial acima do diâmetro calculado ({calc:.2f} pol)", mor.CALCULADO, ["Dcalc"]


def _resumo_custo(p: dict, custo_km: float, ref) -> dict:
    fl = p["fluido"]
    return {"r_por_km": custo_km, "fator_fluido": constante(p, f"f_{fl}"),
            "motivo_fator": CONSTANTES[f"f_{fl}"]["fonte"], "r_mil_pol_km": p["custo_mil_pol_km"],
            "diametro_pol": p.get("diametro_usado_pol", p["diametro_pol"]), "diametro_modo": p["diametro_modo"],
            "referencia": ref["rotulo"] if ref else "informado pelo usuário",
            "data_base": ref["data_base"] if ref else None, "ambiente_referencia": ref["ambiente"] if ref else None,
            "fator_inflacao": p["fator_inflacao"] if p["corrigir_inflacao"] != "nao" else 1.0,
            "inflacao": p.get("inflacao") if p["corrigir_inflacao"] != "nao" else None}


def custos_duto(dados: dict | None, distancias_km: list, ambientes: list | None = None) -> dict:
    """Custo do duto para uma lista de distâncias (áreas em lote), com a memória do custo por km. `ambientes`: "terra", "mar"…
    de cada uma. Com a referência automática, o que está no mar usa a do mar; `por_ambiente` traz a conta de cada uma."""
    ambientes = ambientes or [None] * len(distancias_km)
    contas: dict = {}
    for mar in sorted({_para_mar(a) for a in ambientes} or {False}):
        p = parametros(dados, "mar" if mar else None)
        if not p["referencia_auto"] and contas:
            contas[mar] = contas[False]
            continue
        mem = Memoria(p["equacoes"])
        custo_km, ref = _custo_por_km(mem, p)
        contas[mar] = {"p": p, "mem": mem, "custo": _resumo_custo(p, custo_km, ref)}
    linhas = []
    for d, a in zip(distancias_km, ambientes):
        if d is None:
            linhas.append((None, None))
            continue
        mem, lixo = contas[_para_mar(a)]["mem"], []
        L = mem.calcular("comprimento", "linha", {"dist": d}, guardar=False, destino=lixo)
        c = mem.calcular("custo_duto", "linha", {"dist": d, "L": L}, guardar=False, destino=lixo)
        linhas.append((L, c))
    base = contas.get(False) or contas[True]
    p = base["p"]
    out = {"parametros": p, "custo": base["custo"], "linhas": linhas,
           "memoria": {"entradas": base["mem"].entradas, "passos": base["mem"].passos}, "por_ambiente": {},
           "formulas": {k: f"{EQUACOES[k]['resultado']} = {p['equacoes'].get(k) or EQUACOES[k]['padrao']}"
                        for k in ("custo_km", "comprimento", "custo_duto")}}
    if p["referencia_auto"]:
        out["por_ambiente"] = {("mar" if m else "terra"): {"custo": c["custo"], "memoria": {
            "entradas": c["mem"].entradas, "passos": c["mem"].passos}} for m, c in contas.items()}
    return out


def ano_inicio(banco: Banco, campo: str) -> int | None:
    """Ano em que o campo começou a produzir: ficha da ANP, Plano de Desenvolvimento ou, com todo o histórico lido, a série."""
    ficha = mpr.campo_guardado(banco, campo) or {}
    ano = _ano((ficha.get("ficha") or {}).get("inicio_producao")) or _ano((ficha.get("pd") or {}).get("inicio_producao"))
    if ano or not ficha.get("anos_lidos") or ficha["anos_lidos"][0] > ANO_INICIAL_ANP:
        return ano
    with banco.leitura() as c:
        r = c.execute("SELECT MIN(periodo) FROM producao_poco WHERE campo = ?", (mpr.chave_campo(campo),)).fetchone()
    return int(r[0][:4]) if r and r[0] else None


def avaliar(banco: Banco, campo: str, distancias: list[dict], dados: dict | None,
            sugeridos: dict | None = None, contexto: dict | None = None) -> dict:
    """Custo do duto até cada infraestrutura medida e o indicador (R$ ÷ capacidade) em cada
    método, com a memória de cálculo completa. `sugeridos`: API e densidade do gás achados nos
    documentos dos poços ({"api": {"valor", "fonte", "origem"}, "densidade_gas": {...}}), usados
    quando o usuário não informa. `contexto`: o relatório de `viabilidade.relatorio`, de onde saem os avisos sobre o
    ambiente (terra ou mar) e as áreas protegidas dentro do campo; pode trazer também `profundidade_m`, a mediana do fim
    dos poços já calculada, e `condicoes`, o que foi lido nos poços (`condicoes.Leitor.campo`)."""
    from . import __version__
    from . import condicoes as mco
    from . import incerteza as min_
    contexto = contexto or {}
    ambiente = contexto.get("ambiente")
    p = parametros(dados, ambiente)
    lido = (contexto.get("condicoes") or {}) if p["usar_lidos"] == "sim" else {}
    fl = p["fluido"]
    mem = Memoria(p["equacoes"])
    avisos: list[str] = []
    # ------------------------------------------------ custo do duto
    custo_km, ref = _custo_por_km(mem, p)
    # ------------------------------------------------ produção acumulada
    ac = acumulados(banco, campo)
    avisos += ac["avisos"]
    G = "Produção acumulada"
    mem.entrada("Np", ac["np"] or 0.0, ac["fonte"], G, origem=ac["origem"])
    mem.entrada("Gp", ac["gp"] or 0.0, ac["fonte"], G, origem=ac["origem"])
    for s, k in (("Wp", "wp"), ("Wi", "wi"), ("Gi", "gi")):
        if ac[k] is None:
            mem.entrada(s, 0.0, "indisponível (a série mensal não cobre todo o histórico) — usado 0", G,
                        origem=mor.APROXIMADO)
        else:
            mem.entrada(s, ac[k], ac["fonte"], G, origem=ac["origem"])
    mem.entrada("gas_por_oe", constante(p, "gas_por_oe"), _fonte_const(p, "gas_por_oe"), "Constantes",
                origem=_origem_const(p, "gas_por_oe"))
    metodos: dict = {}
    # ------------------------------------------------ 1. simples
    try:
        oe = mem.calcular("espaco_simples", "simples")
        metodos["simples"] = {"valor": oe}
    except Falta as f:
        metodos["simples"] = {"valor": None, "falta": [ROTULO_FALTA.get(n, n) for n in f.args[0]]}
    metodos["simples"].update(metodo="simples", rotulo="Simples (PIBIC): volume produzido", unidade="m³ de óleo equivalente",
                              formula=p["equacoes"].get("espaco_simples") or EQUACOES["espaco_simples"]["padrao"])
    # ------------------------------------------------ condições do reservatório (molécula e correlações)
    G = "Condições do reservatório"
    cond: dict = {}
    falta_pt: list[str] = []
    precisa_prof = p["pressao_bar"] is None or p["temperatura_c"] is None
    lp, fim = lido.get("profundidade"), (contexto.get("condicoes") or {}).get("fim")
    if p["profundidade_m"] is not None:
        prof, origem, cat, como = p["profundidade_m"], "informada pelo usuário", mor.INFORMADO, "informada"
    elif lp:
        prof, origem, cat, como = lp["valor"], lp["fonte"], lp["origem"], lp["como"]
        if lp["faixa"]:
            mem.variar("prof", *lp["faixa"], f"profundidade de {fmt(round(lp['faixa'][0]))} a {fmt(round(lp['faixa'][1]))} m "
                                             "(a diferença entre os poços do campo)")
    else:
        prof = contexto["profundidade_m"] if "profundidade_m" in contexto else profundidade_campo(banco, campo)
        origem = ("mediana da profundidade vertical final dos poços do campo (cadastro)" if prof is not None
                  else "não informada e sem poços do campo com profundidade no cadastro")
        cat, como = (mor.APROXIMADO, "fim") if prof is not None else (None, None)
        if fim and fim["faixa"] and prof is not None:
            mem.variar("prof", *fim["faixa"], f"profundidade de {fmt(round(fim['faixa'][0]))} a {fmt(round(fim['faixa'][1]))} m "
                                              "(onde terminam os poços do campo)")
    mem.entrada("prof", prof, origem, G, origem=cat)
    if precisa_prof:
        cond.update(profundidade_m=prof, origem_profundidade=origem if prof is not None else None, como_profundidade=como)
    # gradientes: o seu, o medido nos poços ou o típico, nesta ordem
    ts, t_fonte, t_cat = p["t_superficie_c"], _informado(p, "t_superficie_c"), _origem_param(p, "t_superficie_c")
    lamina = (contexto.get("condicoes") or {}).get("lamina_m") or 0.0
    if ambiente and "mar" not in ambiente.split():
        lamina = 0.0
    if lamina and t_cat != mor.INFORMADO:
        ts = mco.fundo_do_mar(ts, lamina)
        t_fonte = (f"aproximação do SIAPP para o fundo do mar a {fmt(lamina)} m: cai de {fmt(p['t_superficie_c'])} °C na superfície a "
                   f"{fmt(mco.FUNDO_DO_MAR_C)} °C a {fmt(mco.LAMINA_FUNDA_M)} m ou mais")
    grads: dict = {}
    for simb, chave_p, chave_l in (("grad_p", "gradiente_p_bar_m", "pressao"), ("grad_t", "gradiente_t_c_km", "temperatura")):
        li = lido.get(chave_l)
        if _origem_param(p, chave_p) == mor.INFORMADO:
            grads[simb] = (p[chave_p], "informado pelo usuário", mor.INFORMADO, [])
        elif li and li.get("usar", True):
            grads[simb] = (li["valor"], li["fonte"], mor.CALCULADO, ["t_sup"] if simb == "grad_t" else [])
            if li["faixa"]:
                a, b = li["faixa"]
                nome, un = ("pressão", "bar/m") if simb == "grad_p" else ("temperatura", "°C/km")
                mem.variar(simb, a, b, f"gradiente de {nome} de {fmt(float(f'{a:.3g}'))} a {fmt(float(f'{b:.3g}'))} {un} (a diferença "
                                       "entre os poços medidos)")
        else:
            grads[simb] = (p[chave_p], _informado(p, chave_p), _origem_param(p, chave_p), [])
            mem.variar(simb, *FAIXAS[simb])
        if li and li.get("nota") and p[{"grad_p": "pressao_bar", "grad_t": "temperatura_c"}[simb]] is None:
            avisos.append(li["nota"])
    medido = {k: v[2] == mor.CALCULADO for k, v in grads.items()}
    lamina_fonte = ("mediana da lâmina d'água dos poços do campo (cadastro da ANP)" if lamina else
                    "campo em terra, ou sem lâmina d'água no cadastro: não se aplica (0)")
    for simb, chave_p, eq, rot, extras in (
            ("P", "pressao_bar", "pressao", "pressao_bar",
             (("p_atm", constante(p, "p_atm"), _fonte_const(p, "p_atm"), _origem_const(p, "p_atm"), []),
              ("grad_p", *grads["grad_p"]))),
            ("T", "temperatura_c", "temperatura", "temperatura_c",
             (("t_sup", ts, t_fonte, t_cat, []),
              ("lamina", lamina, lamina_fonte, mor.MEDIDO if lamina else None, []), ("grad_t", *grads["grad_t"])))):
        if p[chave_p] is not None:
            mem.entrada(simb, p[chave_p], "informada pelo usuário", G, origem=mor.INFORMADO)
            cond[rot] = p[chave_p]
            cond["origem_" + ("pressao" if simb == "P" else "temperatura")] = "informada"
            continue
        for s, v, fonte, cat, atras in extras:
            mem.entrada(s, v, fonte, G, origem=cat, depende=atras)
        try:
            cond[rot] = mem.calcular(eq, "condicoes")
            cond["origem_" + ("pressao" if simb == "P" else "temperatura")] = \
                (("pelas pressões medidas nos poços" if medido["grad_p"] else "hidrostática pela profundidade") if simb == "P" else
                 "pelas temperaturas lidas nos poços" if medido["grad_t"] else "gradiente geotérmico pela profundidade")
        except Falta:
            mem.valores[simb] = None
            if "profundidade ou P e T" not in falta_pt:
                falta_pt.append("profundidade ou P e T")
    # ------------------------------------------------ 2. espaço poroso (Bo, Rs, Bg informados ou estimados)
    n_avisos = len(avisos)
    G = "Dados do reservatório"
    np_, gp, gi = mem.valores["Np"], mem.valores["Gp"], mem.valores["Gi"]
    estimar = p["estimar_pvt"] == "sim"
    tem_pt = mem.valores.get("P") is not None and mem.valores.get("T") is not None
    precisa = {"Bo": p["bo"] is None and np_ > 0, "Rs": p["rs"] is None and np_ > 0 and gp > 0,
               "Bg": p["bg"] is None and (gp > 0 or gi > 0)}
    estimados: list[str] = []
    rotulos_falta = ROTULO_FALTA_EST if estimar else ROTULO_FALTA
    sug = sugeridos or {}
    if p["api"] is not None:
        api_v, api_f, api_o = p["api"], "informado pelo usuário", mor.INFORMADO
    elif sug.get("api"):
        api_v, api_f, api_o = sug["api"]["valor"], sug["api"]["fonte"], mor.MEDIDO
    else:
        api_v, api_f, api_o = None, "não informado (nem transcrito, nem lido nos documentos dos poços do campo)", None
    if p["densidade_gas"] is not None:
        gg_v, gg_f, gg_o = p["densidade_gas"], "informada pelo usuário", mor.INFORMADO
    elif sug.get("densidade_gas"):
        gg_v, gg_f, gg_o = sug["densidade_gas"]["valor"], sug["densidade_gas"]["fonte"], mor.MEDIDO
    else:
        gg_v, gg_f = constante(p, "gg_padrao"), "constante gg_padrao: " + _fonte_const(p, "gg_padrao")
        gg_o = _origem_const(p, "gg_padrao")
    if estimar and tem_pt and any(precisa.values()):
        GF = "Dados dos fluidos (para as correlações)"
        mem.entrada("gg", gg_v, gg_f, GF, origem=gg_o)
        mem.entrada("API", api_v, api_f, GF, origem=api_o)
        mem.calcular("p_psia", "pvt")
        mem.calcular("t_f", "pvt")
        for g, rot in (("api", "grau API"), ("densidade_gas", "densidade do gás")):
            usado = (p["api"] is None) if g == "api" else (p["densidade_gas"] is None)
            if usado and sug.get(g, {}).get("origem") == "leitura":
                avisos.append(f"O {rot} veio de leitura automática dos documentos dos poços (o OCR pode errar "
                              "números): confira as páginas e confirme ou descarte cada leitura.")
    tem_api = estimar and tem_pt and api_v is not None
    # análise PVT de laboratório de um poço do campo (0.39): vale antes das correlações
    pvt_med = sug.get("pvt")
    p_res = mem.valores.get("P")

    def do_pvt(chave: str):
        if not pvt_med or not pvt_med.get("tabela"):
            return None, ""
        tab = pvt_med["tabela"]
        sat = pvt_med.get("saturacao") or {}
        if p_res is None:
            if chave == "bg":
                return None, ""
            v, onde = sat.get(chave), f"na pressão de saturação ({fmt(sat.get('p_bar'))} bar)"
        else:
            pk = p_res / mpvt.KGF_BAR
            faixa = [r["p_kgf_cm2"] for r in tab if r.get(chave) is not None]
            if chave == "bg" and (not faixa or pk > max(faixa) or pk < min(faixa)):
                return None, ""            # acima da saturação não há gás livre medido: fica a correlação
            v, onde = mpvt.interpolar(tab, chave, pk), f"interpolado a {fmt(p_res)} bar"
        if v is None:
            return None, ""
        return v, f"medido: {pvt_med['fonte']}, {onde}"
    # Rs
    rs_pvt, rs_f = do_pvt("rs")
    if p["rs"] is not None:
        mem.entrada("Rs", p["rs"], "informado pelo usuário", G, origem=mor.INFORMADO)
    elif precisa["Rs"] and rs_pvt is not None:
        mem.entrada("Rs", rs_pvt, rs_f, G, origem=mor.MEDIDO)
    elif precisa["Rs"] and tem_api:
        mem.calcular("rs_scf", "pvt")
        mem.calcular("rs", "pvt")
        estimados.append("Rs (Standing)")
    else:
        mem.entrada("Rs", 0.0, "não informado — usado 0: todo o gás produzido conta como gás livre", G,
                    origem=mor.APROXIMADO if np_ > 0 and gp > 0 else None)
        if np_ > 0 and gp > 0:
            avisos.append("Sem Rs: todo o gás produzido conta como gás livre no reservatório (superestima num campo de "
                          "óleo). Informe a razão de solubilidade inicial ou o grau API para estimá-la.")
    # Bo
    bo_pvt, bo_f = do_pvt("bo")
    if p["bo"] is not None:
        mem.entrada("Bo", p["bo"], "informado pelo usuário", G, origem=mor.INFORMADO)
    elif np_ == 0:
        mem.entrada("Bo", 0.0, "sem óleo produzido: não se aplica (0)", G)
    elif bo_pvt is not None:
        mem.entrada("Bo", bo_pvt, bo_f, G, origem=mor.MEDIDO)
    elif tem_api:
        if "Rs_scf" not in mem.valores:
            mem.entrada("Rs_scf", mem.valores["Rs"] / 0.178108, "Rs (m³/m³) ÷ 0,178108",
                        "Dados dos fluidos (para as correlações)", origem=mor.CALCULADO, depende=["Rs"])
        mem.calcular("go", "pvt")
        mem.calcular("bo", "pvt")
        estimados.append("Bo (Standing)")
    else:
        mem.entrada("Bo", None, "não informado" + (" (informe o grau API para estimar)" if estimar else ""), G)
    # Bg
    bg_pvt, bg_f = do_pvt("bg")
    if p["bg"] is not None:
        mem.entrada("Bg", p["bg"], "informado pelo usuário", G, origem=mor.INFORMADO)
    elif not precisa["Bg"]:
        mem.entrada("Bg", 0.0, "sem gás produzido nem injetado: não se aplica (0)", G)
    elif bg_pvt is not None:
        mem.entrada("Bg", bg_pvt, bg_f, G, origem=mor.MEDIDO)
    elif estimar and tem_pt:
        mem.entrada("p_padrao", constante(p, "p_padrao"), _fonte_const(p, "p_padrao"), "Constantes",
                    origem=_origem_const(p, "p_padrao"))
        mem.entrada("t_padrao", constante(p, "t_padrao"), _fonte_const(p, "t_padrao"), "Constantes",
                    origem=_origem_const(p, "t_padrao"))
        for eq in ("tpc", "ppc", "tpr", "ppr", "z_gas", "bg"):
            mem.calcular(eq, "pvt")
        estimados.append("Bg (Sutton + Papay)")
    else:
        mem.entrada("Bg", None, "não informado", G)
    if estimados:
        avisos.append("Estimados por correlação, nas condições do reservatório: " + ", ".join(estimados)
                      + ". Confira com dados do campo (análise PVT) quando houver.")
        v = mem.valores
        if "Bo (Standing)" in estimados or "Rs (Standing)" in estimados:
            if not 16.5 <= v["API"] <= 63.8 or not 100 <= v["TF"] <= 258:
                avisos.append(f"Standing fora da faixa original (16,5–63,8 °API e 100–258 °F): API {fmt(v['API'])}, "
                              f"{fmt(v['TF'])} °F.")
        if "Bg (Sutton + Papay)" in estimados and (not 1.2 <= v["Tpr"] <= 3 or v["Ppr"] > 8):
            avisos.append(f"Papay fora da faixa recomendada (Tpr 1,2–3; Ppr até 8): Tpr {fmt(v['Tpr'])}, Ppr {fmt(v['Ppr'])}.")
    mem.entrada("Bw", constante(p, "bw"), _fonte_const(p, "bw"), "Constantes", origem=_origem_const(p, "bw"))
    falta_poroso: list[str] = []
    try:
        mem.calcular("gas_livre", "poroso")
        if mem.valores["Rs"] and np_ * mem.valores["Rs"] > gp:
            avisos.append(f"O gás dissolvido no óleo (Np · Rs = {fmt(np_ * mem.valores['Rs'] / 1e6)} milhões de m³) passa de "
                          f"todo o gás produzido ({fmt(gp / 1e6)} milhões de m³). O Rs está alto demais para este campo, ou "
                          "parte do gás não foi declarada: o gás livre ficou em zero. Confira o Rs e o grau API.")
        V = mem.calcular("espaco_poroso", "poroso")
        agua = _espaco_da_agua(p, mem.valores)
        if agua > 0:                # o aquífero pode ter reposto de nada a quase toda a água produzida
            wp, sobra = mem.valores["Wp"], mem.valores["Wp"] - mem.valores["Wi"]
            mem.variar("Wp", wp - sobra * min(1.0, 0.98 / agua), wp, "a água que um aquífero pode ter reposto, de nada a toda a água "
                       "produzida que não foi reinjetada")
        if V <= 0:
            avisos.append("A injeção já repôs todo o volume produzido: não sobra espaço pelo método do espaço poroso.")
            mem.valores["V"] = 0.0
        metodos["poroso"] = {"valor": max(V, 0.0)}
        metodos["poroso"]["fracao_agua"] = agua
        avisos.append("Espaço poroso sem influxo de aquífero (We): com aquífero ativo o espaço disponível é menor." if agua <= AGUA_DEMAIS else
                      f"{fmt(min(100, round(100 * agua)))}% do espaço poroso vem de água produzida. Tanta água costuma chegar de um aquífero, que ocupa de "
                      "novo esse espaço, então o campo deve comportar bem menos do que a conta mostra. Para ver o resultado sem ela, "
                      "escolha \"sem água e injeção\" em Equações, no espaço poroso.")
    except Falta as f:
        falta_poroso = [rotulos_falta.get(n, ROTULO_FALTA.get(n, n)) for n in f.args[0]]
        metodos["poroso"] = {"valor": None, "falta": falta_poroso}
        mem.valores["V"] = None
    metodos["poroso"].update(metodo="poroso", rotulo="Espaço poroso liberado (voidage)", unidade="m³ de reservatório",
                             formula=p["equacoes"].get("espaco_poroso") or EQUACOES["espaco_poroso"]["padrao"],
                             estimados=estimados)
    avisos_poroso = avisos[n_avisos:]         # só importam para quem usa o espaço poroso (ou a massa, que sai dele)
    G = "Fluido"
    mem.entrada("ef", p["eficiencia"], _informado(p, "eficiencia"), G, origem=_origem_param(p, "eficiencia"))
    if p["eficiencia"] == PADROES["eficiencia"]:
        mem.variar("ef", *FAIXAS["ef"])
    if FLUIDOS[fl]["armazenado"]:
        mem.entrada("colchao", p["colchao"], _informado(p, "colchao"), G, origem=_origem_param(p, "colchao"))
        if p["colchao"] == PADROES["colchao"]:
            mem.variar("colchao", *FAIXAS["colchao"])
    else:
        mem.entrada("colchao", 0.0, "CO₂: armazenamento permanente, sem gás de colchão", G, origem=mor.CONSTANTE)
    mol: dict = {"metodo": "molecula", "rotulo": f"Pela molécula ({FLUIDOS[fl]['rotulo']})", "fluido": fl,
                 "condicoes": cond, "formula": p["equacoes"].get("massa") or EQUACOES["massa"]["padrao"]}
    falta_mol = falta_poroso + falta_pt
    if falta_mol:
        mol.update(valor=None, falta=falta_mol)
    else:
        P, T = mem.valores["P"], mem.valores["T"]
        if p["densidade_kg_m3"] is not None:
            rho = p["densidade_kg_m3"]
            mem.entrada("rho", rho, "informada pelo usuário", G, origem=mor.INFORMADO)
            metodo_rho = "informada"
        else:
            for simb, k in (("Tc", "tc"), ("Pc", "pc"), ("w", "w"), ("M", "m"), ("Z_RA", "zra")):
                mem.entrada(simb, constante(p, f"{fl}_{k}"), f"constante {fl}_{k}: " + _fonte_const(p, f"{fl}_{k}"),
                            "Constantes do fluido", origem=_origem_const(p, f"{fl}_{k}"))
            det: list = []
            rho = densidade(fl, P, T, p, det)
            mem.nota(f"Densidade do {FLUIDOS[fl]['rotulo']} a {fmt(P)} bar e {fmt(T)} °C", "molecula",
                     "Equação de estado de Peng-Robinson (1976) com translação de volume de Peneloux (1982); "
                     "propriedades críticas nas constantes. R = 8,314462618 J/(mol·K).",
                     [{"grandeza": n, "expressao": e, "valor": v} for n, e, v in det], rho, "kg/m³", "rho",
                     ["P", "T", "Tc", "Pc", "w", "M", "Z_RA"])
            metodo_rho = "Peng-Robinson + Peneloux"
        tp, pp = constante(p, "t_padrao"), constante(p, "p_padrao")
        rho_p = densidade(fl, pp, tp, p)
        mem.nota(f"Densidade na condição padrão ({fmt(pp)} bar, {fmt(tp)} °C)", "molecula",
                 "Mesma equação de estado na condição padrão da ANP.", [], rho_p, "kg/m³", "rho_padrao")
        m = mem.calcular("massa", "molecula")
        mu = mem.calcular("massa_util", "molecula")
        vp = mem.calcular("volume_padrao", "molecula")
        mol.update(densidade_kg_m3=rho, densidade_metodo=metodo_rho, eficiencia=p["eficiencia"], massa_total_t=m)
        if FLUIDOS[fl]["armazenado"]:
            mol.update(valor=mu, unidade=f"t de {FLUIDOS[fl]['rotulo']} (gás útil)", colchao=p["colchao"],
                       volume_padrao_util_milhoes_m3=vp / 1e6)
            if fl == "h2":
                mem.entrada("pci_h2", constante(p, "pci_h2"), _fonte_const(p, "pci_h2"), "Constantes",
                            origem=_origem_const(p, "pci_h2"))
                mol["energia_util_mwh"] = mem.calcular("energia", "molecula")
        else:
            mol.update(valor=mu, unidade="t de CO₂", massa_mt=mu / 1e6, volume_padrao_milhoes_m3=vp / 1e6)
    metodos["molecula"] = mol
    metodos["completo"] = _custos_alem_do_duto(mem, p, mol, _para_mar(ambiente))
    avisos += [a for a in (_duto_pequeno(p, metodos["completo"], mem.valores), _poucos_pocos(p, metodos["completo"])) if a]
    # ------------------------------------------------ por infraestrutura
    linhas = []
    for d in distancias:
        if not d.get("baixada") or d.get("distancia_km") is None:
            continue
        passos: list = []
        local = {"dist": d["distancia_km"]}
        orig = {"dist": (mor.CALCULADO, [])}
        no_campo = d.get("toca_o_campo", False)
        L = mem.calcular("comprimento", "linha", local, guardar=False, destino=passos, origens=orig)
        custo = mem.calcular("custo_duto", "linha", {**local, "L": L}, guardar=False, destino=passos, origens=orig)
        ind: dict = {}
        for nome, mt in metodos.items():
            v = mt.get("valor")
            if nome == "completo":              # também vale no campo: os poços e a compressão continuam sendo pagos
                loc = {**local, "L": L, "custo": custo}
                for eq in ("investimento", "operacao", "custo_ano", "custo_nivelado") if v else ():
                    loc[EQUACOES[eq]["resultado"]] = mem.calcular(eq, nome, loc, guardar=False, destino=passos, origens=orig)
                ind[nome] = loc.get("nivelado")
                continue
            # no campo não há duto a pagar: 0 ÷ capacidade diria "o mais viável de todos", e não é isso que se mediu
            if not v or no_campo:
                ind[nome] = None
                continue
            orig["capacidade"] = mem.origens.get(SIMBOLO_CAPACIDADE[nome], (mor.CALCULADO, []))
            ind[nome] = mem.calcular("indicador", nome, {**local, "L": L, "custo": custo, "capacidade": v},
                                     guardar=False, destino=passos, origens=orig)
        extra: dict = {"investimento_r": loc.get("invest")}
        if mol.get("energia_util_mwh") and not no_campo:
            orig["capacidade"] = mem.origens["E"]
            extra["r_por_mwh"] = mem.calcular("indicador", "molecula_mwh",
                                              {**local, "L": L, "custo": custo, "capacidade": mol["energia_util_mwh"]},
                                              guardar=False, destino=passos, origens=orig)
        feicao = "; ".join(f"{k}={v}" for k, v in (d.get("feicao") or {}).items())
        linhas.append({"id": d["id"], "rotulo": d["rotulo"], "distancia_km": d["distancia_km"],
                       "toca_o_campo": no_campo, "situacao": d.get("situacao"), "comprimento_km": L, "custo_r": custo,
                       "indicadores": ind, **extra, "origem_tipica": d["id"] in ORIGENS.get(fl, set()),
                       "fonte_distancia": f"camada {d['rotulo']} ({d.get('fonte') or 'sig'}); feição mais próxima: "
                                          f"{feicao or '—'}; distância geodésica entre os pontos mais próximos",
                       "memoria": passos})
    faixas = min_.calcular(mem, p, linhas, metodos, SIMBOLO_CAPACIDADE)
    if any(l["toca_o_campo"] for l in linhas):
        avisos.append("\"No campo\": a infraestrutura já cruza o polígono, então não há duto novo a pagar neste modelo e o "
                      "indicador não se aplica. Falta saber se ela aceita o fluido e se tem capacidade livre.")
    avisos += _avisos_do_campo(p, cond, contexto)
    alteradas = [{"id": k, "titulo": EQUACOES[k]["titulo"], "equacao": v, "padrao": EQUACOES[k]["padrao"]}
                 for k, v in p["equacoes"].items()]
    if alteradas:
        avisos.insert(0, f"{len(alteradas)} equação(ões) diferente(s) do padrão: "
                         + ", ".join(a["titulo"] for a in alteradas) + ".")
    if p["constantes"]:
        avisos.insert(0, f"{len(p['constantes'])} constante(s) alterada(s): "
                         + ", ".join(CONSTANTES[k]["rotulo"] for k in p["constantes"]) + ".")
    for nome, mt in metodos.items():
        cat, aprox = mem.origens.get(SIMBOLO_CAPACIDADE[nome], (None, []))
        mt.update(origem=cat if mt.get("valor") is not None else None, com_aproximacao=bool(aprox), aproximados=aprox,
                  simbolo=SIMBOLO_CAPACIDADE[nome])
    ficha = mpr.campo_guardado(banco, campo) or {}
    meta = {"campo": campo, "quando": datetime.now().isoformat(timespec="seconds"), "versao_siapp": __version__,
            "fluido": FLUIDOS[fl]["rotulo"], "fonte_producao": ac["fonte"],
            "arquivos_producao": _arquivos_producao(banco, campo), "url_pd": (ficha.get("pd") or {}).get("url"),
            "equacoes_alteradas": alteradas,
            "constantes_alteradas": [{"id": k, "rotulo": CONSTANTES[k]["rotulo"], "valor": v,
                                      "padrao": CONSTANTES[k]["valor"]} for k, v in p["constantes"].items()]}
    return {"campo": campo, "parametros": p,
            "custo": _resumo_custo(p, custo_km, ref),
            "acumulados": {k: v for k, v in ac.items() if k != "avisos"}, "metodos": metodos, "linhas": linhas,
            "avisos": avisos, "avisos_poroso": avisos_poroso,
            "unidades_indicador": {"simples": "R$/m³ oe", "poroso": "R$/m³ res", "molecula": "R$/t", "completo": "R$/t"},
            "faixa_premissas": [f["texto"] for f in mem.faixas.values()], "fora_da_faixa": faixas["fora"], "ambiente": ambiente,
            "memoria": {"meta": meta, "entradas": mem.entradas, "passos": mem.passos}}


SIMBOLO_CAPACIDADE = {"simples": "oe", "poroso": "V", "molecula": "m_util", "completo": "m_util"}


FORA_DO_COMPLETO = ("compra do gás de colchão", "reaproveitamento ou fechamento de poços antigos", "monitoramento",
                    "captura do CO₂ ou produção do hidrogênio", "licenças e impostos")


def _custos_alem_do_duto(mem: "Memoria", p: dict, mol: dict, mar: bool) -> dict:
    """Poços, compressão e operação: tudo que não depende do destino. O duto entra depois, em cada infraestrutura."""
    fl, G = p["fluido"], "Custos além do duto"
    out = {"metodo": "completo", "rotulo": "Custo completo: duto, poços, compressão e operação", "valor": None, "unidade": mol.get("unidade"),
           "formula": p["equacoes"].get("custo_nivelado") or EQUACOES["custo_nivelado"]["padrao"],
           "nao_inclui": (["plataforma no mar"] if mar else []) + (["compressão para devolver o gás ao duto"] if FLUIDOS[fl]["armazenado"]
                                                                            else []) + list(FORA_DO_COMPLETO)}
    if not mol.get("valor"):
        return {**out, "falta": mol.get("falta") or ["espaço livre no campo"]}
    if mem.valores.get("prof") is None:
        return {**out, "falta": ["profundidade"]}
    guardado = FLUIDOS[fl]["armazenado"]

    def const(simb: str, k: str, grupo: str = G):
        mem.entrada(simb, constante(p, k), f"constante {k}: " + _fonte_const(p, k), grupo, origem=_origem_const(p, k))

    def param(simb: str, k: str):
        mem.entrada(simb, p[k], _informado(p, k), G, origem=_origem_param(p, k))
    for simb, k in (("anos", "anos"), ("taxa", "taxa"), ("n_pocos", "n_pocos")):
        param(simb, k)
    for simb in ("cambio_usd", "cambio_eur"):
        if p["data_cambio"]:
            mem.entrada(simb, p[simb], f"PTAX de venda de {p['data_cambio']}, Banco Central", G, origem=mor.MEDIDO)
        elif p[simb] == PADROES[simb]:
            mem.entrada(simb, p[simb], f"PTAX de venda de {DATA_CAMBIO_PADRAO}, Banco Central", G, origem=mor.APROXIMADO)
        else:
            param(simb, simb)
    if guardado:
        const("dias", "dias_estoque")
    else:
        mem.entrada("dias", 365.0, "injeção o ano todo", G, origem=mor.APROXIMADO)
    if "M" not in mem.valores:                  # densidade informada: a massa molar ainda não entrou
        const("M", f"{fl}_m", "Constantes do fluido")
    if fl == "co2" and "Pc" not in mem.valores:
        const("Pc", "co2_pc", "Constantes do fluido")
    mem.calcular("massa_ano_estoque" if guardado else "massa_ano", "completo")
    if p["vazao_sm3_d"] is not None:
        if "Qstd" not in mem.valores:
            mem.entrada("Qstd", p["vazao_sm3_d"], "informada pelo usuário", G, origem=mor.INFORMADO)
            mem.entrada("rho_std", mem.valores["rho_padrao"], "a densidade na condição padrão, já calculada", G,
                        origem=mor.CALCULADO, depende=["rho_padrao"])
        mem.calcular("massa_ano_vazao", "completo")
    mem.calcular("vazao_massa", "completo")
    for simb, k in (("P_ent", f"p_ent_{fl}"), ("T_ent", "t_entrada"), ("n_est", "n_estagios"), ("k_gas", f"k_{fl}"),
                    ("ef_comp", "ef_comp")):
        const(simb, k)
    mem.calcular("p_saida_co2" if fl == "co2" else "p_saida", "completo")
    mem.calcular("potencia", "completo")
    if fl == "co2":
        const("rho_bomba", "rho_bomba")
        mem.calcular("potencia_bomba", "completo")
    k_poco, k_comp = "poco_usd_m_mar" if mar else "poco_usd_m_terra", "comp_eur_mw_h2" if fl == "h2" else "comp_eur_mw"
    const("usd_m", k_poco)
    if mar and k_poco not in p["constantes"]:
        mem.variar("usd_m", *FAIXAS["usd_m_mar"])
    const("eur_mw", k_comp)
    if k_comp not in p["constantes"]:
        mem.variar("eur_mw", *FAIXAS["eur_mw_h2" if fl == "h2" else "eur_mw"])
    const("energia_eur", "energia_eur_mwh")
    if "energia_eur_mwh" not in p["constantes"]:
        mem.variar("energia_eur", *FAIXAS["energia"])
    const("om_duto", "om_duto")
    const("om_comp", "om_comp")
    for eq in ("custo_pocos", "custo_compressao", "energia_compressao", "recuperacao"):
        mem.calcular(eq, "completo")
    v = mem.valores
    return {**out, "valor": mol["valor"], "massa_ano_t": v["m_ano"], "vazao_kg_s": v["m_kg_s"], "potencia_mw": v["W"],
            "pocos_r": v["c_pocos"], "compressao_r": v["c_comp"], "energia_r_ano": v["c_energia"], "n_pocos": p["n_pocos"]}


def _espaco_da_agua(p: dict, valores: dict) -> float:
    """Que parte do espaço poroso (0 a 1) vem da água produzida menos a injetada. Só com a equação padrão, que a soma."""
    V = valores.get("V") or 0
    if V <= 0 or p["equacoes"].get("espaco_poroso") or valores.get("Wp") is None:
        return 0.0
    return max(0.0, (valores["Wp"] - valores.get("Wi", 0)) * valores.get("Bw", 1) / V)


def _poucos_pocos(p: dict, completo: dict) -> str | None:
    """Um poço só é o mínimo; num campo grande, a vazão por poço fica fora do que já se fez."""
    if p["fluido"] != "co2" or not p["n_pocos"] or completo.get("massa_ano_t") is None:
        return None
    por_poco = completo["massa_ano_t"] / p["n_pocos"]
    if por_poco <= CO2_POR_POCO_T:
        return None
    return (f"Poucos poços para o custo completo: cada poço receberia {fmt(round(por_poco / 1e6, 1))} milhões de t de CO₂ por ano. Em In "
            "Salah, na Argélia, três poços juntos recebiam até 1,2 milhão (IPCC, 2005). Aumente os poços novos em Ajustes avançados.")


def _duto_pequeno(p: dict, completo: dict, valores: dict) -> str | None:
    """O custo completo supõe uma vazão; se ela não passa no diâmetro usado, o custo do duto está baixo demais."""
    if completo.get("vazao_kg_s") is None:
        return None
    rho = densidade(p["fluido"], valores["P_comp"], valores["T_ent"], p)
    pol = math.sqrt(4 * completo["vazao_kg_s"] / (rho * math.pi * p["vel_max_m_s"])) / 0.0254
    usado = p.get("diametro_usado_pol", p["diametro_pol"])
    if pol <= usado:
        return None
    return (f"Duto pequeno para o custo completo: levar {fmt(completo['massa_ano_t'])} t por ano pede uns {math.ceil(pol)} pol, e a conta "
            f"usa {fmt(usado)} pol (a até {fmt(p['vel_max_m_s'])} m/s, na pressão de saída dos compressores). Aumente o diâmetro.")


def _avisos_do_campo(p: dict, cond: dict, contexto: dict) -> list[str]:
    """O que o usuário precisa saber do campo antes de confiar no número."""
    avisos = []
    prof, P, T = cond.get("profundidade_m"), cond.get("pressao_bar"), cond.get("temperatura_c")
    if p["fluido"] == "co2":
        if prof is not None and prof < PROF_MIN_CO2_M:
            de_onde = " (mediana do fim dos poços)" if cond.get("como_profundidade") == "fim" else ""
            avisos.append(f"Campo raso para CO₂: {fmt(prof)} m{de_onde}. A menos de uns 800 m de profundidade o CO₂ costuma "
                          "ficar em forma de gás e ocupa muito mais espaço (IPCC, 2005).")
        elif P is not None and T is not None and P < constante(p, "co2_pc"):
            avisos.append(f"A {fmt(P)} bar o CO₂ fica em forma de gás ou líquido comum, abaixo da pressão crítica "
                          f"({fmt(constante(p, 'co2_pc'))} bar): cabe bem menos massa do que num reservatório mais fundo.")
    ref = next((f for f in FONTES_CUSTO if f["id"] == p["fonte_custo"]), None)
    if "mar" in (contexto.get("ambiente") or "").split() and ref and ref["ambiente"] == "terra":
        avisos.append(f"Campo no mar: {CUSTO_EM_TERRA}. Um duto submarino costuma custar mais. Escolha uma referência no "
                      "mar em Ajustes avançados ou informe o seu custo.")
    for a in (contexto.get("protegidas") or {}).get("areas", []):
        parte = f"{round(a['fracao'] * 100)}% do campo" if a["fracao"] >= 0.01 else "menos de 1% do campo"
        avisos.append(f"Área protegida dentro do campo: {a['nome']} ({a['rotulo']}), cerca de {parte}.")
    return avisos


# ====================================================================== saídas
COLUNAS_CSV = ["infraestrutura", "situacao", "distancia_km", "comprimento_km", "custo_milhoes_r", "r_por_m3_oe",
               "r_por_m3_reservatorio", "r_por_t", "r_por_mwh", "investimento_total_milhoes_r", "custo_completo_r_por_t",
               "custo_completo_baixo", "custo_completo_alto", "origem_tipica"]


def linhas_csv(av: dict) -> list[list]:
    out = []
    for l in av["linhas"]:
        i = l["indicadores"]
        out.append([l["rotulo"], "no campo" if l["toca_o_campo"] else l.get("situacao") or "", l["distancia_km"], round(l["comprimento_km"], 3), round(l["custo_r"] / 1e6, 3),
                    _r(i.get("simples")), _r(i.get("poroso")), _r(i.get("molecula")), _r(l.get("r_por_mwh")),
                    None if l.get("investimento_r") is None else round(l["investimento_r"] / 1e6, 3), _r(i.get("completo")),
                    *[_r(v) for v in (l["faixa"].get("completo") or [None, None])], "sim" if l["origem_tipica"] else ""])
    return out


def linhas_csv_memoria(av: dict) -> list[list]:
    """A memória de cálculo em linhas (para o Excel): entradas e passos."""
    out = [["# entradas"], ["símbolo", "descrição", "valor", "unidade", "tipo do dado", "fonte"]]
    for e in av["memoria"]["entradas"]:
        out.append([e["simbolo"], e["descricao"], e["valor"], e["unidade"],
                    mor.rotulo(e.get("origem"), e.get("com_aproximacao")), e["fonte"]])
    out += [[], ["# passos"], ["método", "passo", "equação", "com os valores", "resultado", "unidade", "alterada"]]
    for s in av["memoria"]["passos"]:
        if s["id"] == "nota":
            out.append([s["metodo"], s["titulo"], s["explicacao"], "", s.get("resultado"), s.get("unidade"), ""])
            for d in s.get("detalhes", []):
                out.append(["", "  " + d["grandeza"], d["expressao"], "", d["valor"], "", ""])
            continue
        out.append([s["metodo"], s["titulo"], f"{s['resultado_simbolo']} = {s['equacao']}", s["substituida"],
                    s["resultado"], s["unidade"], "sim" if s["alterada"] else ""])
    for l in av["linhas"]:
        for s in l["memoria"]:
            out.append([f"{l['rotulo']} · {s['metodo']}", s["titulo"], f"{s['resultado_simbolo']} = {s['equacao']}",
                        s["substituida"], s["resultado"], s["unidade"], "sim" if s["alterada"] else ""])
    return out


def _r(v):
    return None if v is None else round(v, 4)


_CSS = """body{font:14px/1.45 Georgia,serif;color:#1b1f23;max-width:1000px;margin:24px auto;padding:0 16px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:26px 0 6px;border-bottom:1px solid #ccc}
h3{font-size:14.5px;margin:16px 0 2px}table{border-collapse:collapse;width:100%;font-size:12.5px;margin:6px 0}
th,td{border-bottom:1px solid #e3e3e3;padding:3px 6px;text-align:left;vertical-align:top}th{color:#555;font-weight:600}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}code,.eq{font-family:Consolas,monospace;font-size:12.5px}
.eq{display:block;background:#f6f6f4;padding:4px 8px;margin:2px 0;border-left:3px solid #9aa}
.alt{border-left-color:#c0392b}.tag{font:600 11px sans-serif;color:#fff;background:#c0392b;padding:1px 5px;border-radius:3px}
.sub{color:#666;font-size:12.5px}.res{font-weight:700}ul{margin:4px 0}"""


def memoria_html(av: dict) -> str:
    """A memória de cálculo como página HTML independente (abre no navegador, imprime em PDF)."""
    e = html.escape
    m = av["memoria"]
    me = m["meta"]
    out = [f"<!doctype html><html lang='pt-BR'><meta charset='utf-8'><title>Memória de cálculo — {e(av['campo'])}</title>"
           f"<style>{_CSS}</style><body>",
           f"<h1>Memória de cálculo — viabilidade de injeção</h1>",
           f"<p class='sub'>Campo <b>{e(av['campo'])}</b> · fluido {e(me['fluido'])} · {e(me['quando'])} · "
           f"SIAPP {e(me['versao_siapp'])}</p>"]
    if av["avisos"]:
        out.append("<h2>Avisos</h2><ul>" + "".join(f"<li>{e(a)}</li>" for a in av["avisos"]) + "</ul>")
    out.append("<h2>Resultado</h2><table><tr><th>Método</th><th>Capacidade</th><th>Equação usada</th></tr>")
    for mt in av["metodos"].values():
        val = (f"{fmt(mt['valor'])} {e(mt.get('unidade') or '')}" if mt.get("valor") is not None
               else "falta: " + e(", ".join(mt.get("falta", []))))
        out.append(f"<tr><td>{e(mt['rotulo'])}</td><td class='n'>{val}</td><td><code>{e(mt.get('formula') or '')}</code></td></tr>")
    out.append("</table>")
    out.append("<table><tr><th>Até</th><th>Distância (km)</th><th>Duto (R$)</th><th>R$/m³ oe</th><th>R$/m³ res</th>"
               "<th>R$/t</th><th>R$/MWh</th><th>Custo completo (R$/t)</th></tr>")
    for l in av["linhas"]:
        i = l["indicadores"]
        out.append(f"<tr><td>{'★ ' if l['origem_tipica'] else ''}{e(l['rotulo'])}</td><td class='n'>{fmt(l['distancia_km'])}</td>"
                   f"<td class='n'>{fmt(l['custo_r'])}</td><td class='n'>{fmt(i.get('simples'))}</td>"
                   f"<td class='n'>{fmt(i.get('poroso'))}</td><td class='n'>{fmt(i.get('molecula'))}</td>"
                   f"<td class='n'>{fmt(l.get('r_por_mwh'))}</td><td class='n'>{fmt(i.get('completo'))}</td></tr>")
    out.append("</table>")
    if av.get("faixa_premissas"):
        out.append("<h2>Faixa de incerteza</h2><p class='sub'>Baixo, médio e alto: em 8 de cada 10 combinações dos valores abaixo, o "
                   "resultado fica entre o baixo e o alto. Só varia o que é suposição do SIAPP ou muda de um poço para outro.</p><ul>"
                   + "".join(f"<li>{e(x)}</li>" for x in av["faixa_premissas"]) + "</ul>")
        if av.get("fora_da_faixa"):
            out.append(f"<p class='sub'>Também são aproximados, mas ficaram fixos: {e('; '.join(av['fora_da_faixa']))}.</p>")
        out.append("<table><tr><th>Até</th><th>Resultado</th><th>Baixo</th><th>Médio</th><th>Alto</th><th>O que mais pesa</th></tr>")
        for l in av["linhas"]:
            for k, x in l["incerteza"].items():
                pesa = "; ".join(f"{w['rotulo']} ({fmt(w['no_min'])} a {fmt(w['no_max'])})" for w in x["pesos"][:3])
                out.append(f"<tr><td>{e(l['rotulo'])}</td><td>{e(av['metodos'][k]['rotulo'])} ({e(av['unidades_indicador'][k])})</td>"
                           + "".join(f"<td class='n'>{fmt(x[c])}</td>" for c in ("baixo", "medio", "alto")) + f"<td>{e(pesa)}</td></tr>")
        out.append("</table>")
    # entradas
    out.append("<h2>1. Dados de entrada e de onde vieram</h2>")
    out.append("<p class='sub'>" + " ".join(f"<b>{e(c['rotulo'])}</b>: {e(c['explicacao'])}"
                                            for c in mor.CATEGORIAS.values()) + "</p>")
    grupos: dict = {}
    for x in m["entradas"]:
        grupos.setdefault(x["grupo"] or "Outros", []).append(x)
    for g, xs in grupos.items():
        out.append(f"<h3>{e(g)}</h3><table><tr><th>Símbolo</th><th>O que é</th><th>Valor</th><th>Unidade</th><th>Tipo do dado</th><th>Fonte</th></tr>")
        for x in xs:
            out.append(f"<tr><td><code>{e(x['simbolo'])}</code></td><td>{e(x['descricao'])}</td>"
                       f"<td class='n'>{fmt(x['valor'])}</td><td>{e(x['unidade'])}</td>"
                       f"<td>{e(mor.rotulo(x.get('origem'), x.get('com_aproximacao')))}</td><td>{e(x['fonte'])}</td></tr>")
        out.append("</table>")
    if me.get("arquivos_producao") or me.get("url_pd"):
        out.append("<p class='sub'>Arquivos da ANP usados: " + e(", ".join(me.get("arquivos_producao") or ["—"]))
                   + (f" · sumário do PD: {e(me['url_pd'])}" if me.get("url_pd") else "") + "</p>")
    # passos
    out.append("<h2>2. Passo a passo</h2>")
    nomes_m = {"custo": "Custo do duto por km", "simples": "Método simples (PIBIC)", "poroso": "Espaço poroso",
               "molecula": "Pela molécula", "condicoes": "Condições do reservatório",
               "pvt": "Propriedades dos fluidos (correlações)", "completo": "Custos além do duto"}
    atual = None
    for s in m["passos"]:
        if s["metodo"] != atual:
            atual = s["metodo"]
            out.append(f"<h3>{e(nomes_m.get(atual, atual))}</h3>")
        out.append(_passo_html(s))
    out.append("<h2>3. Por infraestrutura</h2>")
    for l in av["linhas"]:
        out.append(f"<h3>{e(l['rotulo'])}</h3><p class='sub'>{e(l['fonte_distancia'])}</p>")
        for s in l["memoria"]:
            out.append(_passo_html(s, curto=True))
    if me.get("equacoes_alteradas") or me.get("constantes_alteradas"):
        out.append("<h2>4. Diferenças em relação ao padrão</h2><ul>")
        for a in me.get("equacoes_alteradas", []):
            out.append(f"<li>{e(a['titulo'])}: <code>{e(a['equacao'])}</code> (padrão <code>{e(a['padrao'])}</code>)</li>")
        for a in me.get("constantes_alteradas", []):
            out.append(f"<li>{e(a['rotulo'])}: {fmt(a['valor'])} (padrão {fmt(a['padrao'])})</li>")
        out.append("</ul>")
    out.append("<p class='sub'>Triagem para comparar campos e rotas: pressão e injetividade só a simulação responde. "
               "Os mesmos dados estão no arquivo .json ao lado desta página.</p></body></html>")
    return "\n".join(out)


def _passo_html(s: dict, curto: bool = False) -> str:
    e = html.escape
    if s["id"] == "nota":
        det = "".join(f"<tr><td>{e(d['grandeza'])}</td><td><code>{e(d['expressao'])}</code></td>"
                      f"<td class='n'>{fmt(d['valor'])}</td></tr>" for d in s.get("detalhes", []))
        return (f"<p><b>{e(s['titulo'])}</b><br><span class='sub'>{e(s['explicacao'])}</span></p>"
                + (f"<table><tr><th>Grandeza</th><th>Expressão</th><th>Valor</th></tr>{det}</table>" if det else "")
                + f"<p class='res'>= {fmt(s.get('resultado'))} {e(s.get('unidade') or '')}</p>")
    tag = ""
    if s["alterada"]:
        tag = " <span class='tag'>" + ("alternativa: " + e(s["alternativa"]) if s["alternativa"] else "fórmula do usuário") \
              + "</span>"
    rot = {"simples": " (simples)", "poroso": " (espaço poroso)", "molecula": " (molécula)",
           "molecula_mwh": " (molécula, por MWh)", "completo": " (custo completo)"}.get(s["metodo"], "") if curto else ""
    expl = "" if curto else f"<br><span class='sub'>{e(s['explicacao'])}</span>"
    return (f"<p><b>{e(s['titulo'])}{rot}</b>{tag}{expl}"
            f"<span class='eq{' alt' if s['alterada'] else ''}'>{e(s['resultado_simbolo'])} = {e(s['equacao'])}</span>"
            f"<span class='eq'>{e(s['resultado_simbolo'])} = {e(s['substituida'])}</span>"
            f"<span class='res'>{e(s['resultado_simbolo'])} = {fmt(s['resultado'])} {e(s['unidade'])}</span></p>")


def salvar_memoria(pasta_projeto: str, av: dict) -> dict:
    """Grava a memória de cálculo (JSON completo + página HTML) em execucoes/viabilidade/."""
    pasta = os.path.join(pasta_projeto, "execucoes", "viabilidade")
    os.makedirs(pasta, exist_ok=True)
    carimbo = av["memoria"]["meta"]["quando"].replace(":", "").replace("-", "").replace("T", "-")
    base = f"{carimbo}_{mpr.chave_campo(av['campo']).replace(' ', '_').lower()}"
    cj, ch = os.path.join(pasta, base + ".json"), os.path.join(pasta, base + ".html")
    with open(cj, "w", encoding="utf-8") as f:
        json.dump(av, f, ensure_ascii=False, indent=1, default=float)
    with open(ch, "w", encoding="utf-8") as f:
        f.write(memoria_html(av))
    rel = lambda c: os.path.relpath(c, pasta_projeto).replace(os.sep, "/")  # noqa: E731
    return {"json": rel(cj), "html": rel(ch)}
