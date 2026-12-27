"""De onde vem cada valor: as categorias de procedência, iguais em todas as telas do SIAPP.

Cada valor mostrado ganha uma categoria (o "selo") e três respostas: de onde vem, como foi obtido e onde é usado. Um
resultado calculado que depende, direta ou indiretamente, de um valor aproximado diz isso no próprio selo
("Calculado, com aproximação"), para ninguém tomar a conta por medida.

"Interpretado" é sempre escolha de uma pessoa, e a ficha diz de quem (`por`: "pela operadora", "pelo intérprete do teste").
O que o programa escolhe por regra é "Calculado".

A tela desenha os selos com `ui/js/origem.js`, que recebe esta mesma lista. O que está por trás de cada número de cada tela
(o texto dos tooltips) fica em `motor/procedencia.py`, e a conta aberta com os valores usados, em `motor/memorial.py`.
"""

from __future__ import annotations

MEDIDO, INTERPRETADO, CALCULADO = "medido", "interpretado", "calculado"
APROXIMADO, INFORMADO, CONSTANTE = "aproximado", "informado", "constante"

CATEGORIAS = {
    MEDIDO: {"rotulo": "Medido", "explicacao": "Lido de um documento, de um perfil ou de um registro oficial (ANP, EPE, "
                                               "laboratório). O SIAPP não mudou o valor."},
    INTERPRETADO: {"rotulo": "Interpretado", "explicacao": "Escolhido por uma pessoa a partir dos dados, como o geólogo da "
                                                           "operadora que marca o topo de uma formação. Nunca é o SIAPP que "
                                                           "interpreta. Outra pessoa pode chegar a outro valor."},
    CALCULADO: {"rotulo": "Calculado", "explicacao": "Resultado de uma conta ou de uma regra do SIAPP. A conta ou a regra "
                                                     "aparece junto."},
    APROXIMADO: {"rotulo": "Aproximado", "explicacao": "Valor típico, correlação ou substituto usado porque o dado do campo "
                                                       "não está disponível. Troque pelo valor real quando tiver."},
    INFORMADO: {"rotulo": "Informado por você", "explicacao": "Digitado ou escolhido por você nesta tela."},
    CONSTANTE: {"rotulo": "Constante", "explicacao": "Convenção, definição ou propriedade física publicada: vale igual para "
                                                     "qualquer campo."},
}
COM_APROXIMACAO = "Calculado, com aproximação"


def rotulo(categoria: str | None, com_aproximacao: bool = False) -> str:
    if categoria == CALCULADO and com_aproximacao:
        return COM_APROXIMACAO
    return CATEGORIAS[categoria]["rotulo"] if categoria in CATEGORIAS else ""


def para_tela() -> dict:
    return {"categorias": CATEGORIAS, "com_aproximacao": COM_APROXIMACAO}
