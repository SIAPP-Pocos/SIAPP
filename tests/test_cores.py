"""Cores da interface: dá para ler o texto em todas as paletas, no claro e no escuro (2.1)."""
import os
import re

import pytest

CSS = open(os.path.join(os.path.dirname(__file__), "..", "ui", "estilo.css"), encoding="utf-8").read()
PALETAS = ("marinho", "petroleo", "oceano", "arenito", "grafite", "floresta", "contraste")
ETIQUETAS = ("verde", "azul", "roxo", "rosa", "ambar", "laranja", "vermelho", "cinza")
PARES = [("tinta", "painel"), ("tinta", "fundo"), ("tinta", "painel2"), ("tinta", "destaque-claro"), ("suave", "painel"), ("suave", "fundo"),
         ("destaque", "painel"), ("destaque", "destaque-claro"), ("sobre-destaque", "destaque"), ("erro", "painel"),
         ("tinta", "aviso-fundo"), *((f"{e}-letra", f"{e}-fundo") for e in ETIQUETAS)]


def _bloco(seletor: str) -> dict:
    corpo = re.search(r"^" + re.escape(seletor) + r" \{(.*?)\}", CSS, re.M | re.S)[1]
    return dict(re.findall(r"--([\w-]+):\s*(#[0-9a-f]{6})\b", corpo))


def _luz(cor: str) -> float:
    v = [int(cor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = (x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    claro, escuro = sorted((_luz(a), _luz(b)), reverse=True)
    return (claro + 0.05) / (escuro + 0.05)


@pytest.mark.parametrize("tema", ["claro", "escuro"])
@pytest.mark.parametrize("paleta", PALETAS)
def test_texto_legivel_em_toda_paleta(paleta, tema):
    cores = {**_bloco(":root"), **_bloco(f'html[data-paleta="{paleta}"]')}
    if tema == "escuro":
        cores.update(_bloco('html[data-tema="escuro"]'))
        cores.update(_bloco(f'html[data-paleta="{paleta}"][data-tema="escuro"]'))
    ruins = {(a, b): round(contraste(cores[a], cores[b]), 2) for a, b in PARES if contraste(cores[a], cores[b]) < 4.5}
    assert not ruins


def test_toda_cor_usada_existe():
    """var(--nome-errado, #cor clara) nunca muda no modo escuro: foi assim que os destaques ficaram ilegíveis."""
    usadas = set(re.findall(r"var\(--([\w-]+)", CSS))
    definidas = set(re.findall(r"--([\w-]+)\s*:", CSS))
    assert usadas - definidas <= {"tito-base"}                  # esta a tela define ao abrir
