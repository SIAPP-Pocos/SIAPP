"""O instalador é montado só com bibliotecas de versão exata e conferidas por hash; as ações do GitHub, pelo SHA."""
import glob
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRAVADO = os.path.join(RAIZ, "instalador", "requirements-windows.txt")


def _nome(n: str) -> str:
    return re.sub(r"[-_.]+", "-", n).lower()


def _travadas(caminho: str) -> dict[str, tuple[str, int]]:
    """{nome: (versão, quantos hashes)} de um arquivo gerado com --generate-hashes."""
    texto = open(caminho, encoding="utf-8").read()
    r = {}
    for bloco in re.split(r"\n(?=[A-Za-z0-9])", texto):
        m = re.match(r"([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;\\]+)", bloco)
        if m:
            r[_nome(m.group(1))] = (m.group(2), len(re.findall(r"--hash=sha256:[0-9a-f]{64}", bloco)))
    return r


def test_cada_biblioteca_do_siapp_esta_travada_com_hash():
    travadas = _travadas(TRAVADO)
    with open(os.path.join(RAIZ, "requirements.txt"), encoding="utf-8") as f:
        pedidas = [re.split(r"[<>=!~ ;\[]", l.strip())[0] for l in f if l.strip() and not l.startswith("#")]
    for extra in ("pyinstaller", "pillow"):           # montam o .exe e o pacote da loja
        pedidas.append(extra)
    faltam = [p for p in pedidas if _nome(p) not in travadas]
    assert not faltam, f"rode o comando no topo de instalador/requirements-windows.in: faltam {faltam}"
    # as que só existem no Windows também precisam estar lá (o arquivo é gerado para o Windows)
    assert "pythonnet" in travadas and "pywin32-ctypes" in travadas
    sem_hash = [n for n, (_, h) in travadas.items() if h == 0]
    assert not sem_hash, sem_hash


def test_ferramentas_do_ci_travadas_com_hash():
    t = _travadas(os.path.join(RAIZ, ".github", "requirements-ci.txt"))
    assert {"pip-audit", "cyclonedx-bom"} <= set(t)
    assert all(h for _, h in t.values())


def test_instalador_so_instala_o_que_esta_travado():
    wf = open(os.path.join(RAIZ, ".github", "workflows", "instalador.yml"), encoding="utf-8").read()
    instalacoes = [l.strip() for l in wf.splitlines() if re.search(r"\bpip(\.exe)?\"? +install\b|-m pip install", l)]
    assert instalacoes, "o workflow instala as bibliotecas"
    for linha in instalacoes:
        assert "--require-hashes" in linha and " -r " in linha, linha
    assert "instalador/requirements-windows.txt" in wf
    assert "componentes.cdx.json" in wf               # a lista de componentes vai junto da versão


def test_acoes_do_github_fixadas_pelo_codigo_exato():
    soltas = []
    for wf in glob.glob(os.path.join(RAIZ, ".github", "workflows", "*.yml")):
        for n, linha in enumerate(open(wf, encoding="utf-8"), 1):
            m = re.search(r"uses:\s*([^\s#]+)", linha)
            if m and not m.group(1).startswith("./") and not re.search(r"@[0-9a-f]{40}$", m.group(1)):
                soltas.append(f"{os.path.basename(wf)}:{n} {m.group(1)}")
    assert not soltas, soltas
