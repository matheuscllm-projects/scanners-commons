"""Testes do texto que o operador cola no PC (docs/registros/colar-no-claude-do-pc.md).

Os trechos "PowerShell (nome):" são executados de verdade numa pasta temporária, com um
`python` de mentira. Nenhum scanner roda e nada fora da pasta temporária é tocado.

Rodar:  python -m pytest tooling/test_roteiro_pc.py -q
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
BLOCO = re.search(r"```text\n(.*?)```", (RAIZ / "docs/registros/colar-no-claude-do-pc.md")
                  .read_text(encoding="utf-8"), re.S).group(1)
PS = shutil.which("powershell") or shutil.which("pwsh")
precisa_ps = pytest.mark.skipif(not PS, reason="PowerShell ausente")
PYTHON_REAL = f"& '{sys.executable}' @args"
# relógio e sorteio parados: a pasta da coleta sai sempre com o mesmo nome
PARADO = "function Get-Date { '2026-12-23_143000' }; function Get-Random { '7' }; "
SLUGS, SLUGS_CONFERIDOS = '{"original": 1}', '{"conferido": 1}'


def comando(nome: str) -> str:
    m = re.search(rf"^PowerShell \({re.escape(nome)}\): (.+)$", BLOCO, re.M)
    assert m, f"o texto não traz o comando '{nome}'"
    return m.group(1)


def rodar(cmd: str, pasta: Path, python_falso: str = "", antes: str = "", processo: str = "") -> str:
    """`processo` é a linha de comando do único python "em execução" no PC de mentira."""
    lista = f"[pscustomobject]@{{ CommandLine = '{processo}' }}" if processo else ""
    # o módulo entra antes: ao carregar sozinho, ele recolocaria o Get-FileHash verdadeiro
    script = (f"Import-Module Microsoft.PowerShell.Utility\nfunction python {{ {python_falso} }}\nfunction Get-CimInstance {{ {lista} }}\n"
              f"{antes}\n{cmd}\n")
    r = subprocess.run([PS, "-NoProfile", "-NonInteractive", "-Command", script], cwd=pasta,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    return r.stdout + r.stderr


def escrever(caminho: Path, texto: str) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8")
    return caminho


# --- cópia antes de atualizar os selados -----------------------------------

DADOS = ("us_reference.json", "us_reference_onepiece.json", "set_meta.json", "set_meta_onepiece.json")
HASH_MUDO = "function Get-FileHash { [CmdletBinding()] param($Path) }; "
HASH_COM_ERRO = "function Get-FileHash { [CmdletBinding()] param($Path) Write-Error 'sem leitura' }; "
# grava "nova" num arquivo de data logo depois do primeiro hash
REGRAVA_NO_1O_HASH = ("$global:vez = 0; function Get-FileHash { [CmdletBinding()] param($Path) "
                      "Microsoft.PowerShell.Utility\\Get-FileHash $Path; $global:vez++; if ($global:vez -eq 1) "
                      "{ [IO.File]::WriteAllText((Join-Path $PWD 'data\\us_reference.json'), 'nova') } }; ")


def git(pasta, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=pasta,
                          capture_output=True, text=True, check=True).stdout


def selados(tmp_path, texto="local"):
    """Repositório de verdade: a versão do git é "git"; a do PC, regravada pelo scanner, é `texto`."""
    for nome in DADOS:
        escrever(tmp_path / "data" / nome, "git\n")
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "core.autocrlf", "true")
    git(tmp_path, "add", "data")
    git(tmp_path, "commit", "-qm", "base")
    for nome in DADOS:
        escrever(tmp_path / "data" / nome, texto)
    (tmp_path / "results").mkdir()


def copias(tmp_path):
    return sorted((tmp_path / "results").glob("copia-antes-de-atualizar-*"))


def lidos(pasta):
    return {n: (pasta / n).read_text(encoding="utf-8") for n in DADOS if (pasta / n).exists()}


def tudo(pasta):
    return [p.read_text(encoding="utf-8") for p in pasta.rglob("*.json")]


@precisa_ps
def test_copia_dos_selados_guarda_e_depois_restaura(tmp_path):
    selados(tmp_path)
    assert "COPIA OK" in rodar(comando("guardar cópia e restaurar"), tmp_path)
    (copia,) = copias(tmp_path)
    assert lidos(copia) == dict.fromkeys(DADOS, "local")
    assert lidos(tmp_path / "data") == dict.fromkeys(DADOS, "git\n")
    assert git(tmp_path, "status", "--porcelain", "--untracked-files=no") == ""


@precisa_ps
def test_copia_dos_selados_nao_sobrescreve_pasta_que_ja_existe(tmp_path):
    relogio = PARADO
    selados(tmp_path)
    cmd = comando("guardar cópia e restaurar")
    assert "COPIA OK" in rodar(cmd, tmp_path, antes=relogio)
    for nome in DADOS:
        escrever(tmp_path / "data" / nome, "segunda")
    assert "COPIA FALHOU" in rodar(cmd, tmp_path, antes=relogio)
    (copia,) = copias(tmp_path)
    assert lidos(copia) == dict.fromkeys(DADOS, "local")
    assert lidos(tmp_path / "data") == dict.fromkeys(DADOS, "segunda")


@precisa_ps
def test_duas_copias_dos_selados_no_mesmo_segundo_ficam_as_duas(tmp_path):
    selados(tmp_path)
    for texto in ("local", "segunda"):
        for nome in DADOS:
            escrever(tmp_path / "data" / nome, texto)
        saida = rodar(comando("guardar cópia e restaurar"), tmp_path, antes="function Get-Date { '2026-12-23_143000' }; ")
        assert "COPIA OK" in saida
    assert sorted(lidos(c)["set_meta.json"] for c in copias(tmp_path)) == ["local", "segunda"]


@precisa_ps
def test_copia_dos_selados_incompleta_nao_restaura(tmp_path):
    selados(tmp_path)
    (tmp_path / "data/set_meta.json").unlink()
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path)
    assert "COPIA OK" not in saida and "COPIA FALHOU" in saida
    assert lidos(tmp_path / "data") == {n: "local" for n in DADOS if n != "set_meta.json"}


@precisa_ps
def test_arquivo_regravado_depois_do_primeiro_hash_nao_e_descartado(tmp_path):
    selados(tmp_path)
    rodar(comando("guardar cópia e restaurar"), tmp_path, antes=REGRAVA_NO_1O_HASH)
    assert "nova" in tudo(tmp_path)


@precisa_ps
def test_arquivo_recriado_no_meio_da_troca_fica_e_a_copia_tambem(tmp_path):
    """O scanner recria o 1º arquivo logo depois de ele sair de data: nada é gravado por cima."""
    selados(tmp_path)
    # aceita -Force como o verdadeiro: sem isso, um -Force no roteiro falharia aqui por engano
    recria = ("function Move-Item { [CmdletBinding()] param($Path, $Destination, [switch]$Force) "
              "Microsoft.PowerShell.Management\\Move-Item @PSBoundParameters; if ($Path -eq 'data/us_reference.json') "
              "{ [IO.File]::WriteAllText((Join-Path $PWD $Path), 'nova') } }; ")
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path, antes=recria)
    (copia,) = copias(tmp_path)
    assert "COPIA OK" not in saida and "NAO VOLTOU: us_reference.json" in saida
    assert lidos(tmp_path / "data") == {**dict.fromkeys(DADOS, "local"), "us_reference.json": "nova"}
    assert lidos(copia) == {"us_reference.json": "local"}


@precisa_ps
def test_arquivo_aberto_por_outro_processo_desfaz_a_troca(tmp_path):
    selados(tmp_path)
    with open(tmp_path / "data/set_meta_onepiece.json", "a", encoding="utf-8"):
        saida = rodar(comando("guardar cópia e restaurar"), tmp_path)
    assert "COPIA OK" not in saida and "COPIA FALHOU" in saida
    assert lidos(tmp_path / "data") == dict.fromkeys(DADOS, "local")


@precisa_ps
def test_alteracao_ja_marcada_com_git_add_nao_vira_copia_ok(tmp_path):
    selados(tmp_path)
    git(tmp_path, "add", "data")
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path)
    assert "COPIA OK" not in saida and "COPIA FALHOU" in saida
    assert lidos(tmp_path / "data") == dict.fromkeys(DADOS, "local")


@precisa_ps
def test_falha_ao_por_a_versao_do_git_desfaz_a_troca(tmp_path):
    selados(tmp_path)
    falha = ("function Move-Item { [CmdletBinding()] param($Path, $Destination) "
             "if ($Path -like '*/git/data/set_meta.json') { Write-Error 'sem disco'; return }; "
             "Microsoft.PowerShell.Management\\Move-Item $Path $Destination }; ")
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path, antes=falha)
    assert "COPIA FALHOU" in saida and "NAO VOLTOU" not in saida
    assert lidos(tmp_path / "data") == dict.fromkeys(DADOS, "local")


@precisa_ps
@pytest.mark.parametrize("processo", ["python run_liga_local.py", "python build_set_meta.py", "python.exe watchdog.py"])
def test_selados_rodando_impede_a_copia(tmp_path, processo):
    selados(tmp_path)
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path, processo=processo)
    assert "COPIA FALHOU" in saida and not copias(tmp_path)
    assert lidos(tmp_path / "data") == dict.fromkeys(DADOS, "local")


@precisa_ps
@pytest.mark.parametrize("sem_hash", [HASH_MUDO, HASH_COM_ERRO])
def test_sem_hash_nada_e_dado_como_conferido(tmp_path, sem_hash):
    selados(tmp_path)
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path, antes=sem_hash)
    assert "COPIA OK" not in saida and "COPIA FALHOU" in saida
    assert lidos(tmp_path / "data") == dict.fromkeys(DADOS, "local")
    escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS)
    saida = rodar(comando("conferir sets"), tmp_path, "'RODOU'", antes=sem_hash)
    assert "LISTA IGUAL" not in saida and "CONFERENCIA FALHOU" in saida
    assert not re.search(r"^RODOU", saida, re.M)


# --- lista de sets da COMC --------------------------------------------------

LISTA = "comc_scanner/comc_set_slugs.json"
LIGACAO = """
import json, pathlib, sys

class Scanner:
    def validate_slugs(self, revalidate=False, catalog_path=None):
        path = catalog_path or pathlib.Path(__file__).with_name("comc_set_slugs.json")
        print("LI", path.read_text(encoding="utf-8"))
        %s
        path.write_text('{"conferido": 1}', encoding="utf-8")

def main():
    assert sys.argv[1:] == ["validate-slugs"]
    Scanner().validate_slugs(revalidate=False)
"""


def lista_comc(tmp_path, durante="pass"):
    """Scanner de mentira com a ligação do verdadeiro: main -> Scanner().validate_slugs(catalog_path=None)."""
    escrever(tmp_path / "comc_scanner/__init__.py", "")
    escrever(tmp_path / "comc_scanner/__main__.py", LIGACAO % durante)
    (tmp_path / "results").mkdir(exist_ok=True)
    return escrever(tmp_path / LISTA, SLUGS)


@precisa_ps
@pytest.mark.parametrize("durante, codigo", [("pass", 0), ("raise RuntimeError('no meio')", 1), ("sys.exit(3)", 3)])
def test_conferencia_da_comc_so_grava_na_copia(tmp_path, durante, codigo):
    orig = lista_comc(tmp_path, durante)
    saida = rodar(comando("conferir sets"), tmp_path, PYTHON_REAL)
    assert "LI " + SLUGS in saida and f"Codigo da conferencia: {codigo}" in saida and "LISTA IGUAL" in saida
    assert orig.read_text(encoding="utf-8") == SLUGS
    copia, = (tmp_path / "results").glob("conferencia-comc-*/sets.json")
    assert copia.read_text(encoding="utf-8") == (SLUGS if codigo else SLUGS_CONFERIDOS)


@precisa_ps
def test_alteracao_local_na_lista_da_comc_nunca_e_sobrescrita(tmp_path):
    """Alguém muda a lista durante a conferência: o comando avisa e não grava por cima."""
    orig = lista_comc(tmp_path, "pathlib.Path(__file__).with_name('comc_set_slugs.json').write_text('{\"local\": 1}')")
    saida = rodar(comando("conferir sets"), tmp_path, PYTHON_REAL)
    assert "LISTA MUDOU" in saida and "LISTA IGUAL" not in saida
    assert orig.read_text(encoding="utf-8") == '{"local": 1}'


@precisa_ps
@pytest.mark.parametrize("falha", ["sem results", "copia", "pasta repetida"])
def test_sem_copia_da_lista_a_conferencia_nem_comeca(tmp_path, falha):
    orig = lista_comc(tmp_path)
    antes = PARADO
    if falha == "sem results":
        (tmp_path / "results").rmdir()
        (tmp_path / "results").write_text("arquivo")
    elif falha == "copia":
        antes += "function Copy-Item { [CmdletBinding()] param($Path, $Destination) Write-Error 'sem disco' }; "
    else:
        (tmp_path / "results/conferencia-comc-2026-12-23_143000-7").mkdir()
    saida = rodar(comando("conferir sets"), tmp_path, PYTHON_REAL, antes=antes)
    assert "CONFERENCIA FALHOU" in saida and "LI " not in saida
    assert orig.read_text(encoding="utf-8") == SLUGS


def test_as_duas_coletas_da_comc_so_rodam_com_lista_igual():
    primeira = BLOCO.split("\n6. COMC", 1)[1].split("PowerShell (coleta da COMC)", 1)[0]
    repetida = re.search(r"^- COMC: .+$", BLOCO.split("PARTE 5", 1)[1], re.M).group(0)
    assert 'Só rode a coleta se aparecer "LISTA IGUAL"' in primeira
    assert 'só se a conferência do teste 6 mostrou "LISTA IGUAL"' in repetida
    for trecho in (primeira, repetida):
        assert "CONFERENCIA FALHOU" in trecho.replace('"CONFERENCIA FALHOU: $_"', "") and "LISTA MUDOU" in trecho
    assert "Nos outros casos, siga" not in BLOCO


# --- trava da rota paga do eBay ----------------------------------------------

@precisa_ps
@pytest.mark.parametrize("config, livre", [
    ("a: 1\npaid_page_fallback: false\n", True),
    ("pricing:\n  paid_page_fallback: false  # só com ok\n", False),      # o scanner só lê a chave da raiz
    ("- paid_page_fallback: false\n", False),
    ("'paid_page_fallback': false\n", True),
    ("paid_page_fallback: true\n", False),
    ("paid_page_fallback: false\npaid_page_fallback: true\n", False),
    ("nota: |\n  paid_page_fallback: false\n'paid_page_fallback': true\n", False),
    ("a:\n  paid_page_fallback: false\nb:\n  - {paid_page_fallback: true}\n", False),
    ("paid_page_fallback: 'false'\n", False),
    ("paid_page_fallback: 0\n", False),
    ("paid_page_fallback:\n", False),
    ("# paid_page_fallback: false\n", False),
    ("paid_page_fallback: false\nquebrado: [\n", False),
    ("a: 1\n", False),
    (None, False),
])
def test_ebay_so_coleta_com_a_rota_paga_desligada(tmp_path, config, livre):
    if config is not None:
        escrever(tmp_path / "config.yaml", config)
    # a trava usa o python de verdade (lê o YAML); a coleta só é anotada
    falso = f"if ($args[0] -eq '-c') {{ & '{sys.executable}' @args }} else {{ 'COLETA: ' + ($args -join ' ') }}"
    saida = rodar(comando("coleta do eBay"), tmp_path, falso)
    assert bool(re.search(r"^COLETA: main\.py ", saida, re.M)) is livre
    assert ("NAO RODEI" in saida) is not livre


@precisa_ps
@pytest.mark.parametrize("trava, livre", [
    ('cmd /c "echo DESLIGADA& exit 0"', True),
    ('cmd /c "echo DESLIGADA& exit 1"', False),
    ('cmd /c "echo DESLIGADA& exit 9009"', False),
    ('cmd /c "exit 1"', False),
    ('cmd /c "echo LIGADA& exit 0"', False),
])
def test_ebay_so_coleta_se_a_trava_terminar_sem_erro(tmp_path, trava, livre):
    falso = f"if ($args[0] -eq '-c') {{ {trava} }} else {{ [Console]::Out.WriteLine('COLETA') }}"
    saida = rodar(comando("coleta do eBay"), tmp_path, falso)
    assert bool(re.search(r"^COLETA", saida, re.M)) is livre
    assert ("NAO RODEI" in saida) is not livre


@precisa_ps
def test_ebay_sem_python_nao_usa_a_resposta_anterior(tmp_path):
    """A mesma janela já tinha uma conferência boa e o python da trava não abre."""
    falso = "if ($args[0] -eq '-c') { python-que-nao-existe } else { [Console]::Out.WriteLine('COLETA') }"
    cmd = comando("coleta do eBay").replace("= python -c", "= python-que-nao-existe -c")
    saida = rodar(cmd, tmp_path, falso, antes="$rota = 'DESLIGADA'; $global:LASTEXITCODE = 0")
    assert not re.search(r"^COLETA", saida, re.M) and "NAO RODEI" in saida


CHAMA_MAIN = r"""python[\w.]*["']?\s+(?:-\S+\s+)*["']?(?:\S*[\\/])?main\.py"""


def test_ebay_so_e_chamado_pelo_comando_com_trava():
    """main.py aparece uma vez como comando, dentro da trava; a 2ª rodada reusa o mesmo comando."""
    assert re.search(CHAMA_MAIN, r".venv\Scripts\python.exe main.py --group 3")
    assert len(re.findall(CHAMA_MAIN, BLOCO)) == 1
    assert re.search(CHAMA_MAIN, comando("coleta do eBay"))
    assert 'comando "coleta do eBay"' in BLOCO.split("PARTE 5", 1)[1]


@precisa_ps
def test_ebay_grava_numa_pasta_nova_e_nunca_por_cima(tmp_path):
    escrever(tmp_path / "config.yaml", "paid_page_fallback: false\n")
    relogio = PARADO
    falso = f"if ($args[0] -eq '-c') {{ & '{sys.executable}' @args }} else {{ [Console]::Out.WriteLine('COLETA: ' + ($args -join ' ')) }}"
    saida = rodar(comando("coleta do eBay"), tmp_path, falso, antes=relogio)
    pasta = "results/coleta-ebay-2026-12-23_143000-7"
    assert f"--out {pasta}/ebay.json --csv {pasta}/ebay.csv" in saida and f"PASTA DO EBAY: {pasta}" in saida
    velho = escrever(tmp_path / pasta / "ebay.batch.json", "velho")
    saida = rodar(comando("coleta do eBay"), tmp_path, falso, antes=relogio)
    assert "COLETA FALHOU" in saida and "COLETA: " not in saida and velho.read_text() == "velho"


@precisa_ps
@pytest.mark.parametrize("codigo", [0, 1])
def test_ebay_mostra_o_codigo_e_avisa_coleta_incompleta(tmp_path, codigo):
    escrever(tmp_path / "config.yaml", "paid_page_fallback: false\n")
    falso = f"if ($args[0] -eq '-c') {{ & '{sys.executable}' @args }} else {{ cmd /c \"exit {codigo}\" }}"
    saida = rodar(comando("coleta do eBay"), tmp_path, falso)
    assert f"Codigo da coleta: {codigo}" in saida and ("COLETA INCOMPLETA" in saida) is bool(codigo)


# --- resumo só da coleta de agora -------------------------------------------

NOVO = "comc_deals_vintage_20261223T120000Z.json"


def comc(tmp_path, scan: str):
    """Scanner de mentira com a mesma ligação do verdadeiro: Settings.results_dir, load_settings, main.

    `scan` é o corpo da coleta; `s.results_dir` é a pasta de saída e `geral` é a results comum.
    """
    escrever(tmp_path / "comc_scanner/__init__.py", "")
    escrever(tmp_path / "comc_scanner/__main__.py", f"""
import dataclasses, pathlib, sys

@dataclasses.dataclass(slots=True)
class Settings:
    results_dir: pathlib.Path = pathlib.Path("results")
    comc: str = "do .env"

def load_settings():
    return Settings()

def main():
    s, geral = load_settings(), pathlib.Path("results")
    print("SCAN", sys.argv[1:], s.comc)
    {scan}

if __name__ == "__main__":
    sys.exit(main())
""")
    escrever(tmp_path / "comc_summary.py", """
import pathlib, sys
print("RESUMO:", pathlib.Path(sys.argv[1]).name, pathlib.Path(sys.argv[1]).read_text())
pathlib.Path(sys.argv[sys.argv.index("-o") + 1]).write_text("tabela")
""")
    escrever(tmp_path / "results/comc_deals_vintage_20260101T000000Z.json", "velha")
    escrever(tmp_path / "results/comc_deals_vintage_latest.json", "velha")


def resumos(saida):
    return re.findall(r"^RESUMO: (.+?)\s*$", saida, re.M)


@precisa_ps
def test_resumo_da_comc_usa_so_o_arquivo_desta_coleta(tmp_path):
    comc(tmp_path, f'(s.results_dir / "{NOVO}").write_text("nova")')
    saida = rodar(comando("coleta da COMC"), tmp_path, PYTHON_REAL)
    assert resumos(saida) == [f"{NOVO} nova"] and "COLETA INCOMPLETA" not in saida
    assert "['scan', '--sets', 'Base Set', '--era', 'vintage', '--max-pages', '1'," in saida and "do .env" in saida


@precisa_ps
def test_coleta_da_comc_que_falha_nao_gera_resumo_velho(tmp_path):
    comc(tmp_path, "return 2")
    velho = tmp_path / "results/comc_deals_vintage_20260101T000000Z.json"
    os.utime(velho, (4102444800, 4102444800))  # 2100
    saida = rodar(comando("coleta da COMC"), tmp_path, PYTHON_REAL)
    assert "Codigo da coleta: 2" in saida and "SEM COLETA NOVA" in saida and not resumos(saida)


@precisa_ps
def test_erro_passageiro_na_primeira_listagem_nao_traz_json_velho(tmp_path):
    comc(tmp_path, "pass")
    falha = ("$global:vez = 0; function Get-ChildItem { [CmdletBinding()] param($Path, $LiteralPath, $Filter) "
             "$global:vez++; if ($global:vez -eq 1) { Write-Error 'rede fora'; return }; "
             "Microsoft.PowerShell.Management\\Get-ChildItem @PSBoundParameters }; ")
    saida = rodar(comando("coleta da COMC"), tmp_path, PYTHON_REAL, antes=falha)
    assert "Codigo da coleta: 0" in saida and "COLETA FALHOU" in saida and not resumos(saida)


@precisa_ps
def test_arquivo_de_outra_coleta_nao_vira_o_desta(tmp_path):
    comc(tmp_path, f'(geral / "{NOVO}").write_text("de outra")')
    saida = rodar(comando("coleta da COMC"), tmp_path, PYTHON_REAL)
    assert "SEM COLETA NOVA" in saida and not resumos(saida)


@precisa_ps
def test_gravacoes_parciais_da_mesma_coleta_usam_a_ultima(tmp_path):
    comc(tmp_path, f'(s.results_dir / "{NOVO}").write_text("final"); '
                   '(s.results_dir / "comc_deals_vintage_20261223T115900Z.json").write_text("parcial"); '
                   '(s.results_dir / "comc_deals_vintage_latest.json").write_text("final"); return 2')
    saida = rodar(comando("coleta da COMC"), tmp_path, PYTHON_REAL)
    assert resumos(saida) == [f"{NOVO} final"] and "COLETA INCOMPLETA" in saida


@precisa_ps
def test_pasta_da_coleta_que_ja_existe_nao_e_reaproveitada(tmp_path):
    comc(tmp_path, "pass")
    escrever(tmp_path / f"results/coleta-comc-2026-12-23_143000-7/{NOVO}", "velha")
    saida = rodar(comando("coleta da COMC"), tmp_path, PYTHON_REAL, antes=PARADO)
    assert "COLETA FALHOU" in saida and "SCAN" not in saida and not resumos(saida)


@precisa_ps
def test_tabela_que_falha_e_avisada(tmp_path):
    comc(tmp_path, f'(s.results_dir / "{NOVO}").write_text("nova")')
    escrever(tmp_path / "comc_summary.py", "raise SystemExit(1)")
    assert "COLETA FALHOU: a tabela falhou" in rodar(comando("coleta da COMC"), tmp_path, PYTHON_REAL)


@precisa_ps
def test_comc_ja_rodando_impede_a_coleta(tmp_path):
    (tmp_path / "results").mkdir()
    saida = rodar(comando("coleta da COMC"), tmp_path, "'RODOU'", processo="python -m comc_scanner scan")
    assert "COLETA FALHOU" in saida and not re.search(r"^RODOU", saida, re.M)


# --- MYP, CardTrader e Liga: refazer a coleta não perde a retomada ------------------

# mesma regra dos scanners: o MYP guarda a retomada ao lado da planilha e a apaga quando termina;
# o CardTrader guarda numa pasta comum, com o NOME da planilha, e tira do lugar a de mesmo nome
MYP = """
import os, pathlib, sys
saida = sys.argv[sys.argv.index("-o") + 1]
print("SCAN", saida)
retomada = pathlib.Path(saida + ".resume.json")
retomada.parent.mkdir(parents=True, exist_ok=True)
retomada.write_text(os.environ["VEZ"])
if os.environ["CODIGO"] == "0":
    retomada.unlink()
if "PLANILHA" in os.environ:
    pathlib.Path(saida).write_text(os.environ["VEZ"])
sys.exit(int(os.environ["CODIGO"]))
"""
CARDTRADER = """
import os, pathlib, sys
saida = pathlib.Path(sys.argv[sys.argv.index("--output") + 1])
print("SCAN", saida.as_posix())
retomada = pathlib.Path("estado", saida.name + ".checkpoint.jsonl")
retomada.parent.mkdir(exist_ok=True)
if retomada.exists():
    os.replace(retomada, str(retomada) + ".prev")
retomada.write_text(os.environ["VEZ"])
if "PLANILHA" in os.environ:
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(os.environ["VEZ"])
sys.exit(int(os.environ["CODIGO"]))
"""
# a Liga tem retomada e ofertas em caminho fixo, gravados por cima, e faz a própria tabela
LIGA = """
import argparse, os, pathlib, sys
p = argparse.ArgumentParser()
p.add_argument("--sets"); p.add_argument("--max-cards"); p.add_argument("--resume", action="store_true")
p.add_argument("--csv", type=pathlib.Path, default=pathlib.Path("data/liga_offers.csv"))
p.add_argument("--state", type=pathlib.Path, default=pathlib.Path("data/liga_live_state.json"))
a = p.parse_args()
print("SCAN", a.csv.as_posix())
a.state.parent.mkdir(exist_ok=True)
a.state.write_text(os.environ["VEZ"])
if "PLANILHA" in os.environ:
    a.csv.write_text(os.environ["VEZ"])
sys.exit(int(os.environ["CODIGO"]))
"""
RESUMO = """
import pathlib, sys
entrada = sys.argv[sys.argv.index("--input") + 1] if "--input" in sys.argv else sys.argv[1]
print("RESUMO:", entrada, pathlib.Path(entrada).read_text())
"""
LOJAS = {"MYP": ("1. MYP", "myp_arbitrage_scanner.py", MYP, "myp_summary.py"),
         "CardTrader": ("2. CardTrader", "cardtrader_scanner.py", CARDTRADER, "cardtrader_postprocess.py"),
         "Liga": ("3. Liga", "src/collect_liga_live.py", LIGA, None)}
duas_lojas = pytest.mark.parametrize("loja", ["MYP", "CardTrader"])


def coletar(tmp_path, monkeypatch, loja, vez, codigo=0, planilha=True, segundo="00"):
    """Roda todos os comandos do teste daquela loja, como o texto manda, com scanners de mentira."""
    titulo, scanner, corpo, resumo = LOJAS[loja]
    escrever(tmp_path / scanner, corpo)
    if resumo:
        escrever(tmp_path / resumo, RESUMO)
    monkeypatch.setenv("VEZ", vez)
    monkeypatch.setenv("CODIGO", str(codigo))
    if planilha:
        monkeypatch.setenv("PLANILHA", "1")
    else:
        monkeypatch.delenv("PLANILHA", raising=False)
    trecho = BLOCO.split(f"\n{titulo}", 1)[1].split("\n\n", 1)[0]
    cmds = re.findall(r"^(?:PowerShell \([^)]*\): )?((?:try|python) .+)$", trecho, re.M)
    assert cmds
    return rodar("\n".join(cmds), tmp_path, PYTHON_REAL,
                 antes=f"function Get-Date {{ '2026-12-23_1430{segundo}' }}; function Get-Random {{ '7' }}; ")


def arquivos(tmp_path):
    return {p.relative_to(tmp_path).as_posix(): p.read_text() for p in tmp_path.rglob("*")
            if p.is_file() and p.suffix != ".py"}


@precisa_ps
@pytest.mark.parametrize("loja", list(LOJAS))
@pytest.mark.parametrize("segundo", ["00", "01"])
def test_refazer_a_coleta_nao_mexe_na_retomada_da_interrompida(tmp_path, monkeypatch, loja, segundo):
    coletar(tmp_path, monkeypatch, loja, "interrompida", codigo=2)
    antes = arquivos(tmp_path)
    assert any(re.search(r"(\.resume\.json|\.checkpoint\.jsonl|/estado\.json|/liga_live_state\.json)$", a) for a in antes)
    saida = coletar(tmp_path, monkeypatch, loja, "refeita", segundo=segundo)
    depois = arquivos(tmp_path)
    assert {a: depois.get(a) for a in antes} == antes
    if segundo == "00":      # mesma pasta: nem começa
        assert "COLETA FALHOU" in saida and "SCAN" not in saida and depois == antes
    else:
        assert "refeita" in depois.values()


@precisa_ps
@duas_lojas
def test_resumo_le_a_planilha_que_a_propria_coleta_gravou(tmp_path, monkeypatch, loja):
    saida = coletar(tmp_path, monkeypatch, loja, "nova")
    gravada, = re.findall(r"^SCAN (\S+)", saida, re.M)
    assert resumos(saida) == [f"{gravada} nova"] and "COLETA INCOMPLETA" not in saida
    assert f"PASTA DO {loja.upper()}: {gravada.rsplit('/', 1)[0]}" in saida


@precisa_ps
@duas_lojas
def test_sem_planilha_nova_nao_ha_resumo(tmp_path, monkeypatch, loja):
    coletar(tmp_path, monkeypatch, loja, "velha")
    saida = coletar(tmp_path, monkeypatch, loja, "nova", codigo=1, planilha=False, segundo="01")
    assert "COLETA INCOMPLETA" in saida and "SEM COLETA NOVA" in saida and not resumos(saida)


@precisa_ps
@pytest.mark.parametrize("loja, codigo, tem_resumo", [
    ("MYP", 2, True),              # parcial: o próprio resumo do MYP avisa no topo
    ("CardTrader", 20, True), ("CardTrader", 23, True),
    ("CardTrader", 130, False), ("CardTrader", 1, False),      # parou no meio
])
def test_coleta_incompleta_e_avisada(tmp_path, monkeypatch, loja, codigo, tem_resumo):
    saida = coletar(tmp_path, monkeypatch, loja, "nova", codigo=codigo)
    assert "COLETA INCOMPLETA" in saida and bool(resumos(saida)) is tem_resumo


@precisa_ps
def test_liga_nao_toca_na_retomada_nem_nas_ofertas_de_uma_coleta_feita_por_fora(tmp_path, monkeypatch):
    """A coleta grande do dono grava nos caminhos fixos de data; o teste do roteiro não chega lá."""
    velhos = [escrever(tmp_path / "data" / n, "do dono") for n in ("liga_live_state.json", "liga_offers.csv")]
    saida = coletar(tmp_path, monkeypatch, "Liga", "nova")
    assert [v.read_text() for v in velhos] == ["do dono"] * 2
    pasta = re.search(r"^PASTA DA LIGA: (\S+)", saida, re.M).group(1)
    assert {p.name: p.read_text() for p in (tmp_path / pasta).iterdir()} == {"estado.json": "nova", "liga_offers.csv": "nova"}
    assert "Codigo da coleta: 0" in saida and "COLETA INCOMPLETA" not in saida and "SEM COLETA NOVA" not in saida


@precisa_ps
def test_liga_que_falha_e_avisada(tmp_path, monkeypatch):
    saida = coletar(tmp_path, monkeypatch, "Liga", "nova", codigo=2, planilha=False)
    assert "Codigo da coleta: 2" in saida and "COLETA INCOMPLETA" in saida and "SEM COLETA NOVA" in saida


@precisa_ps
@pytest.mark.parametrize("nome", re.findall(r"^PowerShell \((coleta [^)]+|conferir sets)\):", BLOCO, re.M))
def test_duas_coletas_no_mesmo_segundo_usam_pastas_diferentes(tmp_path, nome):
    escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS)
    falso = "if ($args[1] -match 'import yaml') { 'DESLIGADA' }; if ($args[0] -eq 'run_liga_local.py') { $null = mkdir \"results/unified_$(New-Guid)\" }; cmd /c 'exit 0'"
    relogio = "function Get-Date { '2026-12-23_143000' }; "
    for _ in range(2):
        assert "FALHOU" not in rodar(comando(nome), tmp_path, falso, antes=relogio)
    assert len(list(tmp_path.glob("*/co*-2026-12-23_143000*"))) == 2


# --- selados: a nota leva só hora e minuto no nome -----------------------------

RUN_LIGA = """
import os, pathlib, sys
print("SCAN", sys.argv[1:])
nova = pathlib.Path("results/unified_" + os.environ["VEZ"])
if os.environ["CODIGO"] == "0":
    nova.mkdir(parents=True)
    (nova / "preco.txt").write_text(os.environ["VEZ"])
    for antiga in nova.parent.glob("unified_*"):    # uma planilha aberta no Excel mexe na pasta antiga
        if antiga != nova:
            os.utime(antiga, (4e9, 4e9))
if "--no-snapshot" not in sys.argv:          # como o verdadeiro: a nota sai no fim, em snapshots/
    import runpy
    sys.argv = ["x"]
    runpy.run_path("scripts/snapshot.py", run_name="__main__")
sys.exit(int(os.environ["CODIGO"]))
"""
# mesma ligação dos verdadeiros: OUT_DIR no módulo, "-friendly" usa o OUT_DIR do outro; só o ptbr tem --out-dir;
# sem --scan-dir, os dois leem a pasta mexida por último
SNAPSHOT = """
import argparse, os, pathlib
OUT_DIR = pathlib.Path("snapshots")
def opcoes(*nomes):
    p = argparse.ArgumentParser()
    for n in ("--scan-dir", *nomes):
        p.add_argument(n)
    return p.parse_args()
def preco(a):
    scan = a.scan_dir or max(pathlib.Path("results").glob("unified_*"), key=os.path.getmtime)
    return (pathlib.Path(scan) / "preco.txt").read_text()
def main():
    a = opcoes(*(["--out-dir"] if os.environ["REPO"] == "pt" else []))
    pasta = pathlib.Path(getattr(a, "out_dir", None) or OUT_DIR)
    pasta.mkdir(exist_ok=True)
    (pasta / "scan-2026-12-23-1430.md").write_text(preco(a))
if __name__ == "__main__":
    main()
"""
FRIENDLY = """
import snapshot as snap
def main():
    (snap.OUT_DIR / "scan-2026-12-23-1430-friendly.md").write_text(snap.preco(snap.opcoes()))
"""


def coletar_selados(tmp_path, monkeypatch, repo, vez, codigo=0, processo=""):
    escrever(tmp_path / "run_liga_local.py", RUN_LIGA)
    escrever(tmp_path / "scripts/snapshot.py", SNAPSHOT)
    if repo == "en":
        escrever(tmp_path / "scripts/snapshot_friendly.py", FRIENDLY)
    for k, v in {"REPO": repo, "VEZ": vez, "CODIGO": str(codigo)}.items():
        monkeypatch.setenv(k, v)
    trecho = BLOCO.split({"en": "\n4. Selados", "pt": "\n5. Selados"}[repo], 1)[1].split("\n\n", 1)[0]
    cmd, = re.findall(r"^(?:PowerShell \([^)]*\): )?((?:try|python) .+)$", trecho, re.M)
    return rodar(cmd, tmp_path, PYTHON_REAL, antes="function Get-Date { '2026-12-23_143000' }; ", processo=processo)


@precisa_ps
@pytest.mark.parametrize("repo", ["en", "pt"])
def test_duas_notas_dos_selados_no_mesmo_minuto_ficam_as_duas(tmp_path, monkeypatch, repo):
    for vez in ("primeira", "segunda"):
        saida = coletar_selados(tmp_path, monkeypatch, repo, vez)
        assert "--max-por-categoria" in saida and "COLETA INCOMPLETA" not in saida and "FALHOU" not in saida
    notas = sorted((p.name, p.read_text()) for p in (tmp_path / "snapshots").rglob("*.md"))
    nomes = ["scan-2026-12-23-1430-friendly.md"] * (repo == "en") + ["scan-2026-12-23-1430.md"]
    assert notas == [(n, vez) for n in nomes for vez in ("primeira", "segunda")]


@precisa_ps
@pytest.mark.parametrize("repo", ["en", "pt"])
def test_coleta_dos_selados_que_falha_nao_gera_nota(tmp_path, monkeypatch, repo):
    saida = coletar_selados(tmp_path, monkeypatch, repo, "nova", codigo=3)
    assert "Codigo da coleta: 3" in saida and "COLETA INCOMPLETA" in saida and "SEM NOTA" in saida
    assert not list(tmp_path.rglob("*.md"))


@precisa_ps
@pytest.mark.parametrize("repo", ["en", "pt"])
def test_pasta_antiga_mexida_no_meio_nao_vira_a_nota(tmp_path, monkeypatch, repo):
    escrever(tmp_path / "results/unified_antiga/preco.txt", "antiga")
    saida = coletar_selados(tmp_path, monkeypatch, repo, "nova")
    assert "COLETA LIDA: results/unified_nova" in saida
    assert {p.read_text() for p in tmp_path.rglob("*.md")} == {"nova"}


@precisa_ps
@pytest.mark.parametrize("repo", ["en", "pt"])
@pytest.mark.parametrize("programa", ["run_liga_local", "run_all_sources", "build_us_reference", "build_ebay_reference",
                                      "build_sold_reference", "build_set_meta", "sealed_arbitrage_scanner", "watchdog"])
def test_coleta_de_selados_aberta_barra_o_teste(tmp_path, monkeypatch, repo, programa):
    saida = coletar_selados(tmp_path, monkeypatch, repo, "nova", processo=f"python {programa}.py --chave SEGREDO")
    assert "uma coleta de selados esta aberta" in saida and "SCAN" not in saida and "SEGREDO" not in saida
    assert not (tmp_path / "snapshots").exists()


@precisa_ps
@pytest.mark.parametrize("repo", ["en", "pt"])
def test_python_de_outro_projeto_nao_barra_os_selados(tmp_path, monkeypatch, repo):
    saida = coletar_selados(tmp_path, monkeypatch, repo, "nova", processo="python scripts/build_site.py --watchdog")
    assert "COLETA LIDA" in saida and "FALHOU" not in saida


def test_o_texto_explica_a_nota_que_falha_com_codigo_0():
    trecho = BLOCO.split("\n4. Selados", 1)[1].split("\nPowerShell", 1)[0]
    assert '"a nota falhou"' in trecho and "leu, mas nada serviu para a tabela" in trecho


# --- CardTrader: uma coleta por vez, e nunca na pasta de estado real -----------

PULE = ('PULE ESTE TESTE POR ENQUANTO: não rode o comando abaixo e não o adapte. Ele usa a pasta de estado real '
        '(%LOCALAPPDATA%\\CardTraderScanner), limpa os preços guardados e pode deixar o set "por" fora das minhas coletas por '
        '7 dias. Escreva "CardTrader: pulado, falta a pasta de estado separada" e siga para o teste 3.')


def test_cardtrader_fica_pulado_enquanto_usar_a_pasta_de_estado_real():
    assert "--state-dir" in comando("coleta do CardTrader") or f"\n2. CardTrader, em card-trader-scanner. {PULE}" in BLOCO


@precisa_ps
@pytest.mark.parametrize("programa", ["cardtrader_scanner", "op_scanner"])
def test_integrado_nao_roda_com_uma_coleta_do_cardtrader_aberta(tmp_path, programa):
    saida = rodar(comando("integrado"), tmp_path, "'RODOU'", processo=f"python {programa}.py --chave SEGREDO")
    assert "NAO RODEI: ha uma coleta do CardTrader aberta" in saida
    assert "RODOU" not in saida and "SEGREDO" not in saida


@precisa_ps
def test_integrado_roda_sem_coleta_aberta_e_so_pelo_comando_com_trava(tmp_path):
    saida = rodar(comando("integrado"), tmp_path, "'RODOU ' + (($args | % { $_ -join ',' }) -join ' '); $global:LASTEXITCODE = 0", processo="python outro.py")
    assert "RODOU run_integrated.py --sets PFO --sources myp,ct --myp-max-products 5" in saida
    assert "Codigo da coleta: 0" in saida
    assert not re.findall(r"^python run_integrated", BLOCO, re.M)


def test_o_resumo_do_ebay_le_o_que_a_coleta_imprimiu():
    # o do eBay vem do que a própria coleta imprimiu
    assert re.findall(r"^python ebay_summary\.py (\S+)", BLOCO, re.M) == ["ARQUIVO_JSON"]
    assert 'ARQUIVO_JSON é o caminho que esta coleta imprimir em "Artefato JSON"' in BLOCO


def test_nenhum_resumo_le_nome_fixo():
    assert "_latest" not in BLOCO
    for fixo in ("teste-perfect-order.", "teste-por.", "teste-por-relatorio.", "teste-comc.", "teste-ebay."):
        assert fixo not in BLOCO, fixo


# --- 03-CHAVES-API.md --------------------------------------------------------

@precisa_ps
def test_conferir_chave_nao_mostra_o_valor(tmp_path):
    texto = (RAIZ / "03-CHAVES-API.md").read_text(encoding="utf-8")
    cmd = re.search(r"Conferir uma chave.*?```powershell\n(.*?)```", texto, re.S).group(1)
    # PATH existe em todo Windows: serve de valor real sem tocar em chave nenhuma
    cmd = cmd.replace("'POKEMONTCG_API_KEY','User'", "'PATH','Process'")
    assert rodar(cmd, tmp_path).strip() == "presente"
    assert rodar(cmd.replace("'PATH'", "'NAO_EXISTE_XYZ'"), tmp_path).strip() == "ausente"
