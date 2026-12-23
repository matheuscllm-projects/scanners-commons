"""Testes do texto que o operador cola no PC (docs/registros/colar-no-claude-do-pc.md).

Os trechos "PowerShell:" são executados de verdade numa pasta temporária, com um
`python` de mentira. Nenhum scanner roda e nada fora da pasta temporária é tocado.

Rodar:  python -m pytest tooling/test_roteiro_pc.py -q
"""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
BLOCO = re.search(r"```text\n(.*?)```", (RAIZ / "docs/registros/colar-no-claude-do-pc.md")
                  .read_text(encoding="utf-8"), re.S).group(1)
PS = shutil.which("powershell") or shutil.which("pwsh")
precisa_ps = pytest.mark.skipif(not PS, reason="PowerShell ausente")
SLUGS, SLUGS_CONFERIDOS = '{"original": 1}', '{"conferido": 1}'


def comando(nome: str) -> str:
    m = re.search(rf"^PowerShell \({re.escape(nome)}\): (.+)$", BLOCO, re.M)
    assert m, f"o texto não traz o comando '{nome}'"
    return m.group(1)


def rodar(cmd: str, pasta: Path, python_falso: str = "") -> str:
    script = f"function python {{ {python_falso} }}\n{cmd}\n"
    r = subprocess.run([PS, "-NoProfile", "-NonInteractive", "-Command", script], cwd=pasta,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    return r.stdout + r.stderr


def escrever(caminho: Path, texto: str) -> Path:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(texto, encoding="utf-8")
    return caminho


# --- cópia antes de atualizar os selados -----------------------------------

@precisa_ps
def test_copia_dos_selados_nao_sobrescreve_a_anterior(tmp_path):
    dados = ("us_reference.json", "us_reference_onepiece.json", "set_meta.json", "set_meta_onepiece.json")
    for nome in dados:
        escrever(tmp_path / "data" / nome, "primeira")
    (tmp_path / "results").mkdir()
    cmd = comando("guardar cópia")
    assert "COPIA OK" in rodar(cmd, tmp_path)
    for nome in dados:
        escrever(tmp_path / "data" / nome, "segunda")
    rodar("Start-Sleep -Milliseconds 1100; " + cmd, tmp_path)
    copias = sorted((tmp_path / "results").glob("copia-antes-de-atualizar-*"))
    assert [(c / "set_meta.json").read_text(encoding="utf-8") for c in copias] == ["primeira", "segunda"]
    assert all(len(list(c.iterdir())) == 4 for c in copias)


@precisa_ps
def test_copia_dos_selados_incompleta_nao_diz_ok(tmp_path):
    escrever(tmp_path / "data/set_meta.json", "x")
    (tmp_path / "results").mkdir()
    saida = rodar(comando("guardar cópia"), tmp_path)
    assert "COPIA OK" not in saida and "COPIA FALHOU" in saida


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


@precisa_ps
def test_lista_da_comc_volta_depois_de_interrupcao(tmp_path):
    """Processo morto não passa pelo finally: o segundo comando restaura."""
    orig = escrever(tmp_path / "comc_scanner/comc_set_slugs.json", SLUGS_CONFERIDOS)
    escrever(tmp_path / "results/slugs-antes-2026-12-22_100000.json", '{"velha": 1}')
    escrever(tmp_path / "results/slugs-antes-2026-12-23_100000.json", SLUGS)
    git = "function git { $global:LASTEXITCODE = [int]((Get-Content -Raw comc_scanner\\comc_set_slugs.json) -ne '%s') }; " % SLUGS
    assert "LISTA IGUAL" in rodar(git + comando("garantir lista"), tmp_path)
    assert orig.read_text(encoding="utf-8") == SLUGS


# --- trava da rota paga do eBay ----------------------------------------------

@precisa_ps
@pytest.mark.parametrize("config, livre", [
    ("a: 1\npaid_page_fallback: false\n", True),
    ("pricing:\n  paid_page_fallback: false  # só com ok\n", True),
    ("paid_page_fallback: true\n", False),
    ("paid_page_fallback: false\npaid_page_fallback: true\n", False),
    ("# paid_page_fallback: false\n", False),
    ("a: 1\n", False),
    (None, False),
])
def test_ebay_so_roda_com_a_rota_paga_desligada(tmp_path, config, livre):
    if config is not None:
        escrever(tmp_path / "config.yaml", config)
    saida = rodar(comando("rota paga"), tmp_path)
    assert ("ROTA PAGA DESLIGADA" in saida) is livre
    assert ("NAO RODE" in saida) is not livre


def test_trava_do_ebay_vale_nas_duas_rodadas():
    teste7 = BLOCO.split("7. eBay", 1)[1].split("8. Integrado", 1)[0]
    assert teste7.index("PowerShell (rota paga)") < teste7.index("python main.py")
    assert "rota paga" in BLOCO.split("PARTE 5", 1)[1]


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
