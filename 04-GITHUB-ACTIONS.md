# 04 — GitHub Actions (robôs) por scanner

GitHub Actions = robôs que rodam na nuvem. Dois tipos aqui: **`tests`/`CI`** (rodam os testes a cada mudança, pra avisar se quebrou) e **scans** (rodam o scanner de fato).

> ✅ **Todos os 6 repos são PÚBLICOS desde 2026-06-19** → Actions **grátis** (repo público não consome cota). **Exceções: `ptbr-sealed-scanner` (2026-10-17) e `ebay-arbitrage-scanner` são PRIVADOS** — o `tests` deles consome os 2.000 min/mês grátis da conta (suite pequena, ~1 min/run); se faltar cota, rode `python -m pytest -q` local. O bloqueio antigo por billing (que aparecia como "falha" fantasma) não deve mais ocorrer. Ver erro nº3 em [`01-ERROS-COMUNS.md`](01-ERROS-COMUNS.md).
>
> Os scans rodam por **disparo manual** (`workflow_dispatch`) — os crons automáticos foram removidos pra controlar custo/ruído. Disparar pela aba **Actions** do GitHub, ou: `gh workflow run <arquivo>.yml --repo matheuscllm-projects/<repo>`.

---

## MYP — `myp-arbitrage-scanner`
| Workflow | Tipo | Quando |
|---|---|---|
| `tests` | testes | push/PR no main |
| Daily MYP Quick Scan | scan | manual |
| Quick MYP Scan (chunked) | scan | manual |
| Weekly MYP Scan | scan | manual |
| Probe TCG price sources | sonda | manual (confere se a nuvem alcança tcgcsv/pokemontcg) |
- Python na nuvem: 3.14 (scans) / 3.12 (testes). Usa `--tcg-source tcgcsv` (a rota que funciona na nuvem).

## CardTrader — `card-trader-scanner`
| Workflow | Tipo | Quando |
|---|---|---|
| `tests` | testes | push/PR |
| Daily CT Scan | scan | manual |
| Weekly Scan (full scope) | scan | manual |
- **Corrigido em 22/06 (PR #32):** os scans estavam fixados em Python 3.14 (quebrava numpy/pandas) e a chave tinha BOM → agora Python **3.12** + chave limpa. Os scans agora rodam de verdade (108s pra ~37k listings).

## Liga — `liga-cards-scanner` (pasta local no PC: `liga-pokemon-scanner`)
| Workflow | Tipo | Quando |
|---|---|---|
| `CI` | testes + smoke mock | push/PR |
- Sem secrets (roda mock/offline). A coleta ao vivo (navegador headful) é **só local** — não dá pra rodar na nuvem.

## COMC — `scanner-comc`
| Workflow | Tipo | Quando |
|---|---|---|
| `tests` | testes | push/PR |
| Dependency Graph | infra | automático |
- Só testes. O scan roda no PC (navegador com janela, grátis).

## eBay — `ebay-arbitrage-scanner`
| Workflow | Tipo | Quando |
|---|---|---|
| `tests` | testes | push/PR |
- Só testes (offline). Não há scan na nuvem — o eBay roda local (usa as chaves do PC). Os testes não precisam das chaves (são mock/fixture).

## Selados — `sealed-scanner` (pasta local no PC: `sealed-arbitrage-scanner`)
| Workflow | Tipo | Quando |
|---|---|---|
| `tests` | testes | push/PR |
- Scan roda local (Liga/OLX/Amazon precisam headful). `main` é gateada (protegida).

---

## Como conferir o estado (qualquer repo)
```bash
gh workflow list --repo matheuscllm-projects/<repo>          # workflows ativos
gh run list --repo matheuscllm-projects/<repo> --limit 6     # últimas execuções + resultado
gh run view <run-id> --repo matheuscllm-projects/<repo> --log-failed   # ver por que falhou
```
Se um run aparecer "failure", confira **primeiro** se a mensagem é de billing (conta) e não de código — ver erro nº3.

## Selados PT-BR — `ptbr-sealed-scanner` (privado)
| Workflow | Tipo | Quando |
|---|---|---|
| `tests` | testes | push/PR no main |
- **Sem scan na nuvem**: a Liga bloqueia IP de datacenter no Cloudflare e a coleta exige Chrome com janela visível no PC do operador. Referências (eBay Browse API + tcgcsv) também são reconstruídas localmente antes de cada scan.
