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
DATA = "2026-12-23_1430"
SLUGS, SLUGS_CONFERIDOS = '{"original": 1}', '{"conferido": 1}'


def comando(nome: str) -> str:
    m = re.search(rf"^PowerShell \({re.escape(nome)}\): (.+)$", BLOCO, re.M)
    assert m, f"o texto não traz o comando '{nome}'"
    return m.group(1).replace("DATA", DATA)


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
def test_copia_dos_selados_nao_sobrescreve_a_do_mesmo_segundo(tmp_path):
    relogio = "function Get-Date { '2026-12-23_143000' }; "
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
    recria = ("function Move-Item { [CmdletBinding()] param($Path, $Destination) "
              "Microsoft.PowerShell.Management\\Move-Item $Path $Destination; if ($Path -eq 'data/us_reference.json') "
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
    assert "LISTA RESTAURADA" not in saida and "CONFERENCIA FALHOU" in saida
    assert not re.search(r"^RODOU", saida, re.M)


# --- lista de sets da COMC --------------------------------------------------

@precisa_ps
@pytest.mark.parametrize("fim", ["", "throw 'falhou no meio'", "cmd /c exit 1"])
def test_lista_da_comc_volta_mesmo_se_o_teste_falhar(tmp_path, fim):
    orig = escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS)
    (tmp_path / "results").mkdir()
    falso = f"[IO.File]::WriteAllText('comc_scanner\\comc_set_slugs.json', '{SLUGS_CONFERIDOS}'); {fim}"
    saida = rodar(comando("conferir sets"), tmp_path, falso)
    assert orig.read_text(encoding="utf-8") == SLUGS
    assert "LISTA RESTAURADA" in saida
    conferidos = list((tmp_path / "results").glob("slugs-conferidos-*.json"))
    assert [c.read_text(encoding="utf-8") for c in conferidos] == [SLUGS_CONFERIDOS]


@precisa_ps
def test_sem_copia_da_lista_a_conferencia_nem_comeca(tmp_path):
    escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS)  # falta a pasta results
    saida = rodar(comando("conferir sets"), tmp_path, "'RODOU'")
    assert not re.search(r"^RODOU", saida, re.M) and "CONFERENCIA FALHOU" in saida


GIT_DIFF = ("function git { $global:LASTEXITCODE = [int]((Get-Content -Raw comc_scanner\\comc_set_slugs.json)"
            " -ne '%s') }; " % SLUGS)


@precisa_ps
def test_lista_da_comc_volta_depois_de_interrupcao(tmp_path):
    """Processo morto não passa pelo finally: o segundo comando restaura a cópia DESTA rodada."""
    orig = escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS_CONFERIDOS)
    escrever(tmp_path / f"results/slugs-antes-{DATA}.json", SLUGS)
    escrever(tmp_path / "results/slugs-antes-2027-01-01_100000.json", '{"relogio adiantado": 1}')
    assert "LISTA IGUAL" in rodar(comando("garantir lista"), tmp_path, antes=GIT_DIFF)
    assert orig.read_text(encoding="utf-8") == SLUGS


@precisa_ps
def test_sem_copia_desta_rodada_nao_restaura_a_de_outra(tmp_path):
    orig = escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS_CONFERIDOS)
    escrever(tmp_path / "results/slugs-antes-2026-12-22_1000.json", '{"velha": 1}')
    assert "LISTA DIFERENTE" in rodar(comando("garantir lista"), tmp_path, antes=GIT_DIFF)
    assert orig.read_text(encoding="utf-8") == SLUGS_CONFERIDOS


GIT_128 = "function git { $global:LASTEXITCODE = 128 }; "


@precisa_ps
@pytest.mark.parametrize("atual", [SLUGS_CONFERIDOS, '{"pela metade', None])
def test_copia_valida_volta_mesmo_com_erro_do_git(tmp_path, atual):
    orig = tmp_path / "comc_scanner/comc_set_slugs.json"
    orig.parent.mkdir()
    if atual is not None:
        escrever(orig, atual)
    escrever(tmp_path / f"results/slugs-antes-{DATA}.json", SLUGS)
    saida = rodar(comando("garantir lista"), tmp_path, antes=GIT_128)
    assert "NAO CONFERI A LISTA" in saida and "LISTA IGUAL" not in saida
    assert orig.exists() and orig.read_text(encoding="utf-8") == SLUGS
    guardados = [p.read_text(encoding="utf-8") for p in (tmp_path / "results").glob("slugs-interrompidos-*")]
    assert guardados == ([] if atual is None else [atual])


@precisa_ps
def test_erro_do_git_sem_copia_nao_vira_lista_igual(tmp_path):
    orig = escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS)
    saida = rodar(comando("garantir lista"), tmp_path, antes=GIT_128)
    assert "NAO CONFERI A LISTA" in saida and "LISTA IGUAL" not in saida
    assert orig.read_text(encoding="utf-8") == SLUGS


@precisa_ps
@pytest.mark.parametrize("falha", [HASH_COM_ERRO, "function Copy-Item { }; "])
def test_lista_que_nao_voltou_bloqueia_a_coleta(tmp_path, falha):
    escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS_CONFERIDOS)
    escrever(tmp_path / f"results/slugs-antes-{DATA}.json", SLUGS)
    git_diz_igual = "function git { $global:LASTEXITCODE = 0 }; "
    saida = rodar(comando("garantir lista"), tmp_path, antes=git_diz_igual + falha)
    assert "NAO CONFERI A LISTA" in saida and "LISTA IGUAL" not in saida


@precisa_ps
def test_conferencia_ainda_rodando_bloqueia_a_coleta(tmp_path):
    escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS)
    saida = rodar(comando("garantir lista"), tmp_path, antes=GIT_DIFF,
                  processo="python -m comc_scanner validate-slugs")
    assert "NAO CONFERI A LISTA" in saida and "LISTA IGUAL" not in saida


@precisa_ps
def test_conferir_sets_nao_reaproveita_data(tmp_path):
    escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS)
    velha = escrever(tmp_path / f"results/slugs-antes-{DATA}.json", '{"velha": 1}')
    saida = rodar(comando("conferir sets"), tmp_path, "'RODOU'")
    assert not re.search(r"^RODOU", saida, re.M) and "CONFERENCIA FALHOU" in saida
    assert velha.read_text(encoding="utf-8") == '{"velha": 1}'


# --- trava da rota paga do eBay ----------------------------------------------

@precisa_ps
@pytest.mark.parametrize("config, livre", [
    ("a: 1\npaid_page_fallback: false\n", True),
    ("pricing:\n  paid_page_fallback: false  # só com ok\n", True),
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


def test_ebay_so_e_chamado_pelo_comando_com_trava():
    """main.py aparece uma vez como comando, dentro da trava; a 2ª rodada reusa o mesmo comando."""
    assert BLOCO.count("python main.py") == 1
    assert "python main.py" in comando("coleta do eBay")
    assert 'comando "coleta do eBay"' in BLOCO.split("PARTE 5", 1)[1]


# --- resumo só da coleta de agora -------------------------------------------

PYTHON_REAL = f"& '{sys.executable}' @args"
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
    escrever(tmp_path / f"results/coleta-comc-2026-12-23_143000/{NOVO}", "velha")
    saida = rodar(comando("coleta da COMC"), tmp_path, PYTHON_REAL, antes="function Get-Date { '2026-12-23_143000' }; ")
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
