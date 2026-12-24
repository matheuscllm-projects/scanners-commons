# 03 — Chaves de API necessárias

Duas camadas: **(A)** chaves no seu PC (variáveis de ambiente do Windows) — usadas quando você roda local; **(B)** secrets no GitHub — usados pelos robôs (Actions) na nuvem.

> A `POKEMONTCG_API_KEY` é a mesma em todo lugar. **O valor não é versionado** — fica nas variáveis de ambiente do Windows e nos secrets do GitHub. Confira com os comandos abaixo.

---

## (A) No seu PC — variáveis de ambiente do Windows (User)

Conferidas presentes em 2026-06-22:

| Variável | Pra que serve | Usada por |
|---|---|---|
| `POKEMONTCG_API_KEY` | preço de referência pokemontcg.io | MYP, CardTrader, Liga (lê quando presente, PR #30), local |
| `FIRECRAWL_API_KEY` | serviço **pago** por página | desligado em todos por padrão. eBay só com `--firecrawl-pago`; CardTrader só com `--pc-firecrawl N`; MYP só em `drift_check.py`; Selados só se o modo for trocado |
| `OPENAI_API_KEY` | ASI-Evolve / experimentos de LLM | ferramentas auxiliares |
| `EBAY_CLIENT_ID` | login na eBay Browse API | eBay |
| `EBAY_CLIENT_SECRET` | senha da eBay Browse API | eBay |

Conferir uma chave (PowerShell). Responde só `presente` ou `ausente`: o valor não aparece na tela nem no histórico da conversa.
```powershell
if ([System.Environment]::GetEnvironmentVariable('POKEMONTCG_API_KEY','User')) { 'presente' } else { 'ausente' }
```

O CardTrader também lê **`CT_JWT`** (token da API do CardTrader) — fica no arquivo `.env` do repo do CT, não nas variáveis globais.

---

## (B) No GitHub — secrets por repositório (estado em 2026-06-24)

Gravados em **Actions E Codespaces** (`--app actions` e `--app codespaces`), todos BOM-safe via `printf '%s'`.

| Repo | Secrets configurados | Observação |
|---|---|---|
| `myp-arbitrage-scanner` | `POKEMONTCG_API_KEY`, `FIRECRAWL_API_KEY` | Pokémon resetado limpo (sem BOM) em 22/06 |
| `card-trader-scanner` | `CT_JWT`, `POKEMONTCG_API_KEY` | Pokémon resetado limpo (sem BOM) em 22/06 |
| `liga-cards-scanner` | `POKEMONTCG_API_KEY` | CI roda mock/offline, mas a key sobe o limite quando a coleta usa pokemontcg.io |
| `scanner-comc` | *(nenhum)* | só testes na nuvem; o scan roda no PC |
| `ebay-arbitrage-scanner` | `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET`, `EBAY_DEV_ID`, `EBAY_ENV`, `EBAY_MARKETPLACE_ID`, `EBAY_SCOPE` | gravadas 24/06; CI é offline (não precisa), mas ficam disponíveis p/ Codespaces e runs na nuvem |
| `sealed-scanner` | *(nenhum)* | roda local headful; não precisa de chave no padrão |

Outros repos da frota com `POKEMONTCG_API_KEY` (não são os 6 scanners de cima, mas usam a key): `pokemon-longterm-outlook`, `integrated-scanner`. Os repos da ASI (`asi-evolve`, `asi-main`, `github.com-GAIR-NLP-ASI-Evolve`) têm **só** `OPENAI_API_KEY` (chave OpenAI direta `sk-proj-…`, gerada no platform.openai.com em 24/06; usa o endpoint padrão `api.openai.com/v1` — **sem** `OPENAI_BASE_URL`). O antigo `ASI_EVOLVE_API_KEY` (chave estilo roteador `key_…`) foi removido — não era chave OpenAI.

⚠️ Esses repos são **públicos** — secret de produção em repo público não vaza em log/PR de fork por padrão, mas considere repos privados pros que guardam chave sensível (eBay PRD, ASI).

Listar/setar secret (sem BOM — ver erro nº1 em [`01-ERROS-COMUNS.md`](01-ERROS-COMUNS.md)):
```bash
gh secret list --repo matheuscllm-projects/<repo>                       # Actions
gh secret list --repo matheuscllm-projects/<repo> --app codespaces      # Codespaces
printf '%s' 'A_CHAVE' | gh secret set NOME --repo matheuscllm-projects/<repo>                 # Actions
printf '%s' 'A_CHAVE' | gh secret set NOME --repo matheuscllm-projects/<repo> --app codespaces
```

---

## Regras sobre chaves
1. **Nunca** colar chave dentro do código (hardcode). Sempre ler de variável de ambiente / secret. (Conferido: nenhum dos scanners tem chave hardcoded.)
2. **Nunca** editar `.env` com o Claude Code observando o terminal (o file-watcher ecoa a credencial). Use confirmação por palavra + smoke sanitizado.
3. Ao setar secret, **cuidado com BOM** (ver erro nº1). Use `printf '%s'`.
4. Chave que existe mas o código não usa é problema (perde-se o limite maior de requisições). Era o caso da Liga, **já resolvido** (PR #30: passou a mandar `X-Api-Key` quando a key está presente). Ao adicionar uma fonte, confira que a chave dela é de fato lida no código.
