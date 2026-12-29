"""O modelo único das tabelas (ui/js/tabelas.js): toda tabela que entra na tela ordena, alinha e, se longa, busca."""
import pytest

pytestmark = pytest.mark.interface

CRIAR = """([cab, linhas, dados]) => {
  const caixa = document.createElement('div'), t = tabelaSimples(cab, linhas);
  caixa.id = 'teste-tab';
  Object.assign(t.dataset, dados || {});
  document.getElementById('teste-tab')?.remove();
  caixa.appendChild(t);
  document.querySelector('main').prepend(caixa);
}"""


def criar(janela, cab, linhas, dados=None):
    janela.page.evaluate(CRIAR, [cab, linhas, dados])
    janela.esperar("document.querySelector('#teste-tab table.tab-lista')")


def coluna(janela, i):
    return janela.page.evaluate(
        "(i) => [...document.querySelectorAll('#teste-tab tbody tr')].filter((r) => !r.classList.contains('tl-fora'))"
        ".map((r) => r.cells[i].textContent)", i)


def clicar(janela, texto):
    janela.page.evaluate("(x) => [...document.querySelectorAll('#teste-tab .tl-ordem')].find((b) => b.textContent === x).click()", texto)


def test_numero_como_se_escreve_no_brasil(janela):
    casos = {"1.234,5": 1234.5, "1.234": 1234, "0,25": 0.25, "12.5": 12.5, "≥ 3": 3, "45%": 45, "−152 ms": -152, "1.500 m": 1500,
             "2 MB": 2e6, "10,5–20,0": 10.5, "12,0 / 30,5": 12, "0 a 5 km": 0,
             "1-FBL-1-BA": None, "7-GMR-109-RN": None, "28/12/2026": None, "Pojuca": None, "": None}
    achado = janela.page.evaluate("(l) => l.map((x) => tlNumero(x))", list(casos))
    assert achado == list(casos.values())


def test_ordena_inverte_e_volta(janela):
    criar(janela, ["Poço", "Prof. (m)", "Data"], [["9-B-10-BA", "1.200,5", "02/01/2021"], ["9-B-9-BA", None, "15/12/2019"],
                                                  ["1-A-1-BA", "980", "03/01/2020"], ["1-C-2-BA", "3.050", None]])
    # número à direita, com o título junto; texto fica à esquerda
    assert janela.page.evaluate("[...document.querySelectorAll('#teste-tab th')].map((x) => x.classList.contains('nr'))") == [False, True, False]
    clicar(janela, "Prof. (m)")
    assert coluna(janela, 1) == ["3.050", "1.200,5", "980", "—"]            # do maior; sem valor, no fim
    clicar(janela, "Prof. (m)")
    assert coluna(janela, 1) == ["980", "1.200,5", "3.050", "—"]
    clicar(janela, "Prof. (m)")
    assert coluna(janela, 0) == ["9-B-10-BA", "9-B-9-BA", "1-A-1-BA", "1-C-2-BA"]       # a ordem em que a tela mostrou
    clicar(janela, "Poço")
    assert coluna(janela, 0) == ["1-A-1-BA", "1-C-2-BA", "9-B-9-BA", "9-B-10-BA"]
    clicar(janela, "Data")
    assert coluna(janela, 2) == ["15/12/2019", "03/01/2020", "02/01/2021", "—"]
    assert janela.page.get_attribute("#teste-tab th:nth-child(3)", "aria-sort") == "ascending"


def test_linha_nova_entra_na_ordem_escolhida(janela):
    criar(janela, ["Poço", "Valor"], [["a", 3], ["b", 1], ["c", 2]])
    clicar(janela, "Valor")
    janela.page.evaluate("""() => { const t = document.querySelector('#teste-tab table'), tr = document.createElement('tr');
      tr.innerHTML = '<td>d</td><td>9</td>'; t.appendChild(tr); }""")
    janela.esperar("document.querySelector('#teste-tab tbody tr').textContent === 'd9'")
    assert coluna(janela, 1) == ["9", "3", "2", "1"]


def test_total_no_fim_e_secoes_sem_ordenar(janela):
    criar(janela, ["Poço", "Valor"], [["a", 3], ["média", 90], ["b", 1], ["c", 2]])
    janela.page.evaluate("document.querySelectorAll('#teste-tab tbody tr')[1].classList.add('tl-fixa')")
    clicar(janela, "Valor")
    assert coluna(janela, 0) == ["a", "c", "b", "média"]
    # com a ordem travada pela tela, ou linha que ocupa a tabela inteira, o título não vira botão
    criar(janela, ["Passo", "Valor"], [["a", 3], ["b", 1], ["c", 2]], {"tlOrdem": "nao"})
    assert janela.page.locator("#teste-tab .tl-ordem").count() == 0


def test_busca_na_tabela_longa(janela):
    linhas = [[f"1-POÇO-{i}-BA", i] for i in range(1, 31)]
    criar(janela, ["Poço", "Valor"], linhas)
    p = janela.page
    assert "30 linhas" in p.text_content("#teste-tab .tl-barra")
    p.evaluate("""() => { const c = document.querySelector('#teste-tab .tl-barra input'); c.value = 'poco-2'; c.oninput(); }""")
    assert coluna(janela, 1) == ["2"] + [str(i) for i in range(20, 30)]
    assert "11 de 30" in p.text_content("#teste-tab .tl-barra")
    criar(janela, ["Poço", "Valor"], linhas[:5])
    assert p.locator("#teste-tab .tl-barra").count() == 0
    criar(janela, ["Poço", "Valor"], linhas, {"tlBusca": "nao"})
    assert p.locator("#teste-tab .tl-barra").count() == 0


def test_tabela_redesenhada_guarda_a_ordem(janela):
    for _ in range(2):
        criar(janela, ["Poço", "Valor"], [["a", 3], ["b", 1], ["c", 2]], {"tlChave": "teste"})
        if not _:
            clicar(janela, "Valor")
        assert coluna(janela, 1) == ["3", "2", "1"]


def test_titulo_que_ordena_mostra_a_origem(janela):
    p = janela.page
    criar(janela, ["Poço", "Topo (m)"], [["a", 3], ["b", 1], ["c", 2]])
    p.evaluate("marcarOrigens(document.querySelector('#teste-tab'), 'secao')")
    alvo = p.evaluate("""() => { const b = document.querySelectorAll('#teste-tab .tl-ordem')[1], a = alvoOrigem(b);
      return [a.no === b, a.de.dataset.procedencia]; }""")
    assert alvo == [True, "sec.topo"]


def test_rotulo_e_valor(janela):
    p = janela.page
    p.evaluate("""() => { const t = tabelaPares([['óleo (m³)', '1.200'], ['gás (mil m³)', '30']]); t.id = 'teste-pares';
      document.querySelector('main').prepend(t); }""")
    janela.esperar("document.querySelector('#teste-pares.tab-pares')")
    assert p.locator("#teste-pares .tl-ordem").count() == 0 and p.locator("#teste-pares thead").count() == 0
