"""Tipo de cada documento da aba Documentos: formulário da ANP, pasta do poço, esquema de ferramentas, folha de perfil…

Cada tipo é lido de um jeito, então a aba separa a lista por tipo. **Nenhum arquivo muda de lugar**: o tipo é só uma
etiqueta, decidida nesta ordem:

1. **a escolha da pessoa**, quando ela corrige o tipo de um arquivo (`texto/tipos_documento.json`, no projeto);
2. **o nome do arquivo**: no REATE a pasta engana. Em quatro bacias levantadas até dezembro de 2026 (Potiguar, Sergipe,
   Alagoas e Tucano Sul), 1.311 dos 1.321 PDFs de "Dados direcionais" são, pelo nome, pastas de poço escaneadas;
3. **a pasta do portal**, tolerando erro de digitação ("Esquema de Ferramnetas", "Esquema_ferrramentas").

O que não é reconhecido fica em "Outros e não identificados", à vista, para a pessoa escolher. Por isso uma bacia com
nomes novos funciona desde o primeiro dia.
"""

from __future__ import annotations

import difflib
import functools
import re

from . import rfp
from .tipos_dado import _POR_CHAVE, _compacto, tipos_da_pasta

FORMULARIO, PASTA, ESQUEMA, FOLHA, PAG, ROCHA, OUTRO = (
    "formulario", "pasta_poco", "esquema", "folha_perfil", "pag", "rocha_fluidos", "outro")
TIPOS = {
    FORMULARIO: "Formulários da ANP",
    PASTA: "Pasta do poço",
    ESQUEMA: "Esquema de ferramentas",
    FOLHA: "Perfil composto e gráfico",
    PAG: "Acompanhamento geológico",
    ROCHA: "Rocha e fluidos",
    OUTRO: "Outros e não identificados",
}
ORIGENS = {"voce": "escolhido por você", "nome": "reconhecido pelo nome do arquivo",
           "pasta": "reconhecido pela pasta do portal", "": "o nome e a pasta não dizem o que é"}

_RE_FORMULARIO = re.compile(r"(?:^|[_\-\s])(NPR|RFAP)(?:[_\-\s.]|\d|$)", re.I)
# tipo do documento a partir do tipo de dado da pasta (motor/tipos_dado.py), do mais específico ao mais geral
_DA_PASTA = (("esquema_ferramentas", ESQUEMA), ("perfil_composto", FOLHA), ("grafico_perfil", FOLHA), ("pag", PAG),
             ("pvt", ROCHA), ("geoquimica", ROCHA), ("petrofisica_basica", ROCHA), ("petrofisica_avancada", ROCHA),
             ("geomecanica", ROCHA), ("petrografia", ROCHA), ("laminas_fotos", ROCHA), ("amostras_laterais", ROCHA),
             ("outras_analises", ROCHA), ("pasta_poco", PASTA))
# nomes de pasta aceitos com erro de digitação (parecidos, não iguais)
_PARECIDOS = {"ESQUEMADEFERRAMENTAS": ESQUEMA, "ESQUEMAFERRAMENTAS": ESQUEMA, "PERFILCOMPOSTO": FOLHA,
              "GRAFICODEPERFIL": FOLHA, "PERFILDEACOMPANHAMENTOGEOLOGICO": PAG, "DADOSDEROCHASEFLUIDOS": ROCHA}
_SEMELHANCA = 0.88


def pelo_nome(nome: str) -> str:
    c = _compacto(nome)
    if "PASTAPOCO" in c or "PASTADEPOCO" in c:
        return PASTA
    if rfp.reconhece_nome(nome) or (str(nome).lower().endswith(".pdf") and _RE_FORMULARIO.search(nome)):
        return FORMULARIO
    if "PERFILCOMPOSTO" in c:
        return FOLHA
    if "TOOLSTRING" in c or "ESQUEMADEFERRAMENTAS" in c or "ESQFER" in c:
        return ESQUEMA
    return ""


@functools.lru_cache(maxsize=4096)
def pela_pasta(pasta: str) -> str:
    tipos = tipos_da_pasta(pasta)
    for chave, tipo in _DA_PASTA:
        if chave in tipos:
            return tipo
    for seg in reversed([_compacto(s) for s in str(pasta or "").replace("\\", "/").split("/") if s]):
        achado = difflib.get_close_matches(seg, _PARECIDOS, n=1, cutoff=_SEMELHANCA)
        if achado:
            return _PARECIDOS[achado[0]]
    return ""


def classificar(nome: str, pasta: str = "", escolhido: str | None = None) -> dict:
    """{"tipo", "origem": voce | nome | pasta | "", "detalhe": o que a pasta diz, quando não há leitura própria}."""
    if escolhido in TIPOS:
        return {"tipo": escolhido, "origem": "voce", "detalhe": ""}
    t = pelo_nome(nome)
    if t:
        return {"tipo": t, "origem": "nome", "detalhe": ""}
    t = pela_pasta(pasta or "")
    if t:
        return {"tipo": t, "origem": "pasta", "detalhe": ""}
    # pasta conhecida, mas sem grupo próprio (canhoneio, sísmica, teste de formação…): diz qual é
    conhecidos = sorted(_POR_CHAVE[c][1] for c in tipos_da_pasta(pasta or ""))
    return {"tipo": OUTRO, "origem": "", "detalhe": conhecidos[0] if conhecidos else ""}


def so_para_ver(tipo: str, pasta: str) -> bool:
    """Fotos e lâminas de rocha: não há texto para ler, ficam fora da leitura em lote."""
    return tipo == ROCHA and "laminas_fotos" in tipos_da_pasta(pasta or "")
