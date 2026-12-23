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
# função do PowerShell engole o "--"; o git de verdade o recebe
GIT_RESTORE = "function git { [Console]::Out.WriteLine('GIT ' + ($args -join ' ')); $global:LASTEXITCODE = 0 }; "
HASH_MUDO = "function Get-FileHash { [CmdletBinding()] param($Path) }; "
HASH_COM_ERRO = "function Get-FileHash { [CmdletBinding()] param($Path) Write-Error 'sem leitura' }; "


def selados(tmp_path, texto="primeira"):
    for nome in DADOS:
        escrever(tmp_path / "data" / nome, texto)
    (tmp_path / "results").mkdir(exist_ok=True)


def copias(tmp_path):
    return sorted((tmp_path / "results").glob("copia-antes-de-atualizar-*"))


@precisa_ps
def test_copia_dos_selados_guarda_e_depois_restaura(tmp_path):
    selados(tmp_path)
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path, antes=GIT_RESTORE)
    assert "COPIA OK" in saida
    assert "GIT restore " + " ".join(f"data/{n}" for n in DADOS) in saida
    (copia,) = copias(tmp_path)
    assert {c.name: c.read_text(encoding="utf-8") for c in copia.iterdir()} == dict.fromkeys(DADOS, "primeira")


@precisa_ps
def test_copia_dos_selados_nao_sobrescreve_a_do_mesmo_segundo(tmp_path):
    relogio = "function Get-Date { '2026-12-23_143000' }; "
    selados(tmp_path)
    cmd = comando("guardar cópia e restaurar")
    assert "COPIA OK" in rodar(cmd, tmp_path, antes=GIT_RESTORE + relogio)
    selados(tmp_path, "segunda")
    saida = rodar(cmd, tmp_path, antes=GIT_RESTORE + relogio)
    assert "COPIA FALHOU" in saida and "GIT restore" not in saida
    (copia,) = copias(tmp_path)
    assert (copia / "set_meta.json").read_text(encoding="utf-8") == "primeira"


@precisa_ps
def test_copia_dos_selados_incompleta_nao_restaura(tmp_path):
    escrever(tmp_path / "data/us_reference.json", "x")
    (tmp_path / "results").mkdir()
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path, antes=GIT_RESTORE)
    assert "COPIA OK" not in saida and "COPIA FALHOU" in saida and "GIT restore" not in saida


@precisa_ps
def test_arquivo_regravado_durante_a_copia_nao_e_descartado(tmp_path):
    """O scanner regrava o 1º arquivo enquanto o último ainda está sendo copiado."""
    selados(tmp_path)
    regrava = ("function Copy-Item { [CmdletBinding()] param($Path, $Destination) "
               "Microsoft.PowerShell.Management\\Copy-Item $Path $Destination; "
               "if ($Path -like '*set_meta_onepiece*') { [IO.File]::WriteAllText((Join-Path $PWD 'data\\us_reference.json'), 'nova') } }; ")
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path, antes=GIT_RESTORE + regrava)
    assert "COPIA FALHOU" in saida and "GIT restore" not in saida
    assert (tmp_path / "data/us_reference.json").read_text(encoding="utf-8") == "nova"


@precisa_ps
def test_selados_rodando_impede_a_copia(tmp_path):
    selados(tmp_path)
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path, antes=GIT_RESTORE,
                  processo="python run_liga_local.py")
    assert "COPIA FALHOU" in saida and "GIT restore" not in saida and not copias(tmp_path)


@precisa_ps
@pytest.mark.parametrize("sem_hash", [HASH_MUDO, HASH_COM_ERRO])
def test_sem_hash_nada_e_dado_como_conferido(tmp_path, sem_hash):
    selados(tmp_path)
    saida = rodar(comando("guardar cópia e restaurar"), tmp_path, antes=GIT_RESTORE + sem_hash)
    assert "COPIA OK" not in saida and "COPIA FALHOU" in saida and "GIT restore" not in saida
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


@precisa_ps
def test_erro_do_git_nao_vira_lista_igual_nem_restaura(tmp_path):
    orig = escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS)
    escrever(tmp_path / f"results/slugs-antes-{DATA}.json", '{"outra": 1}')
    saida = rodar(comando("garantir lista"), tmp_path, antes="function git { $global:LASTEXITCODE = 128 }; ")
    assert "NAO CONFERI A LISTA" in saida and "LISTA IGUAL" not in saida
    assert orig.read_text(encoding="utf-8") == SLUGS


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
def test_ebay_nao_coleta_se_o_python_da_trava_falhar(tmp_path):
    escrever(tmp_path / "config.yaml", "paid_page_fallback: false\n")
    falso = "if ($args[0] -eq '-c') { throw 'sem python' } else { 'COLETA' }"
    assert not re.search(r"^COLETA", rodar(comando("coleta do eBay"), tmp_path, falso), re.M)


def test_ebay_so_e_chamado_pelo_comando_com_trava():
    """main.py aparece uma vez como comando, dentro da trava; a 2ª rodada reusa o mesmo comando."""
    assert BLOCO.count("python main.py") == 1
    assert "python main.py" in comando("coleta do eBay")
    assert 'comando "coleta do eBay"' in BLOCO.split("PARTE 5", 1)[1]


# --- resumo só da coleta de agora -------------------------------------------

@precisa_ps
def test_resumo_da_comc_usa_so_o_arquivo_desta_coleta(tmp_path):
    escrever(tmp_path / "results/comc_deals_vintage_20260101T000000Z.json", "velha")
    escrever(tmp_path / "results/comc_deals_vintage_latest.json", "velha")
    falso = ("if ($args -contains 'scan') { Set-Content results\\comc_deals_vintage_20261223T120000Z.json nova;"
             " Set-Content results\\comc_deals_vintage_latest.json nova } else { 'RESUMO: ' + ($args -join ' ') }")
    saida = rodar(comando("coleta da COMC"), tmp_path, falso)
    assert re.search(r"RESUMO: .*comc_deals_vintage_20261223T120000Z\.json", saida)


@precisa_ps
def test_coleta_da_comc_que_falha_nao_gera_resumo_velho(tmp_path):
    escrever(tmp_path / "results/comc_deals_vintage_20260101T000000Z.json", "velha")
    escrever(tmp_path / "results/comc_deals_vintage_latest.json", "velha")
    falso = "if ($args -notcontains 'scan') { 'RESUMO: ' + ($args -join ' ') }"
    saida = rodar(comando("coleta da COMC"), tmp_path, falso)
    assert "SEM COLETA NOVA" in saida and not re.search(r"^RESUMO", saida, re.M)


@precisa_ps
def test_arquivo_antigo_com_data_futura_nao_vira_coleta_nova(tmp_path):
    velho = escrever(tmp_path / "results/comc_deals_vintage_20260101T000000Z.json", "velha")
    os.utime(velho, (4102444800, 4102444800))  # 2100
    falso = "if ($args -notcontains 'scan') { 'RESUMO: ' + ($args -join ' ') }"
    saida = rodar(comando("coleta da COMC"), tmp_path, falso)
    assert "SEM COLETA NOVA" in saida and not re.search(r"^RESUMO", saida, re.M)


@precisa_ps
def test_duas_coletas_novas_nao_geram_tabela(tmp_path):
    (tmp_path / "results").mkdir()
    falso = ("if ($args -contains 'scan') { 1..2 | ForEach-Object { Set-Content"
             " results\\comc_deals_vintage_2026122${_}T120000Z.json nova } } else { 'RESUMO' }")
    saida = rodar(comando("coleta da COMC"), tmp_path, falso)
    assert "MAIS DE UMA COLETA NOVA" in saida and not re.search(r"^RESUMO", saida, re.M)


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
