"""O que o documento diz de um intervalo-alvo, além de topo e base: grupo, formação, espessura, porosidade
efetiva, saturação de água média (Swm) e fluido identificado.

São valores **transcritos** (o que está escrito na página), não calculados pelo SIAPP. Ficam em JSON na coluna
`detalhes` da tabela `fatos`, só com os campos preenchidos: textos como foram escritos, números em m e em %.
"""

from __future__ import annotations

TEXTOS = {"grupo": "Grupo", "formacao": "Formação", "fluido": "Fluido"}
PORCENTAGENS = {"porosidade_pct": "Porosidade efetiva", "swm_pct": "Swm"}
CAMPOS = ("grupo", "formacao", "espessura_m", "porosidade_pct", "swm_pct", "fluido")
TEXTO_MAX = 120
FOLGA_ESPESSURA_M = 1.0          # arredondamento de topo e base no documento


class ErroDetalhes(ValueError):
    """Campo inválido, com mensagem para o usuário."""


def _numero(v, rotulo: str) -> float | None:
    t = str(v if v is not None else "").replace("%", "").strip()
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        x = float(t)
    except ValueError:
        x = float("nan")
    if not abs(x) < 1e9:                                   # também recusa nan e inf
        raise ErroDetalhes(f"{rotulo}: use um número (ex.: 21,5).")
    return x


def validar(dados: dict | None, topo: float | None = None, base: float | None = None) -> dict | None:
    """Os campos preenchidos, já limpos (None se nenhum). Porcentagem digitada como fração (0,21) é recusada em
    vez de convertida: quem transcreve confirma o número. Com o sinal (0,5%) o valor vale como está."""
    dados = dados if isinstance(dados, dict) else {}
    r: dict = {}
    for k in CAMPOS:
        v = dados.get(k)
        if k in TEXTOS:
            t = " ".join(str(v if v is not None else "").split())
            if len(t) > TEXTO_MAX:
                raise ErroDetalhes(f"{TEXTOS[k]}: texto longo demais (até {TEXTO_MAX} letras). Use a observação.")
            if t:
                r[k] = t
        elif k in PORCENTAGENS:
            rotulo = PORCENTAGENS[k]
            x = _numero(v, rotulo)
            if x is None:
                continue
            if not 0 <= x <= 100:
                raise ErroDetalhes(f"{rotulo}: a porcentagem vai de 0 a 100.")
            if 0 < x <= 1 and "%" not in str(v):
                certo = f"{x * 100:g}".replace(".", ",")
                raise ErroDetalhes(f"{rotulo}: escreva em porcentagem. Se o documento traz {str(v).strip()} como "
                                   f"fração, digite {certo}; se é mesmo porcentagem, digite {str(v).strip()}%.")
            r[k] = x
        else:
            x = _numero(v, "Espessura")
            if x is None:
                continue
            if x <= 0:
                raise ErroDetalhes("Espessura: use um número maior que zero.")
            if topo is not None and base is not None and x > base - topo + FOLGA_ESPESSURA_M:
                raise ErroDetalhes("Espessura: é maior que a distância entre o topo e a base. Confira os três números.")
            r[k] = x
    return r or None


def _pt(x: float) -> str:
    return f"{x:.10g}".replace(".", ",")


def texto(d: dict | None) -> str:
    """Uma linha para ler: "Grupo: … · Formação: … · Espessura: 12,5 m · …"."""
    d = d or {}
    partes = []
    for k in CAMPOS:
        if d.get(k) in (None, ""):
            continue
        if k in TEXTOS:
            partes.append(f"{TEXTOS[k]}: {d[k]}")
        elif k in PORCENTAGENS:
            partes.append(f"{PORCENTAGENS[k]}: {_pt(d[k])}%")
        else:
            partes.append(f"Espessura: {_pt(d[k])} m")
    return " · ".join(partes)
