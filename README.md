> **Regra vigente de entrega:** [DELIVERY_CHAT.md](DELIVERY_CHAT.md). Resultados somente no chat, referência clicável e coleta nova por solicitação; substitui orientações antigas de entrega via GitHub ou preços reutilizados.

# 📚 Manual da Frota de Scanners (pasta comum)

> **O que é isto:** o ponto único de consulta para os **6 scanners de arbitragem** (5 de singles + selados). Reúne, num lugar só, o que se repete entre eles: os **erros mais comuns**, qual **fonte de preço** cada um usa, quais **chaves de API** são necessárias, quais **fallbacks** (planos B) entram em ação, o **estado dos GitHub Actions** e o **modelo padrão de entrega** (tabela estilo MYP).
>
> Mantido por: auditoria cross-scanner de **2026-06-22**. Atualize quando algo mudar.

Termos rápidos (o operador é médico, não programador):
- **scanner** = o programa que compara o preço de compra (loja) com o de referência (mercado) e lista as cartas com margem boa.
- **API** = uma "porta" oficial de um site que devolve dados (preços) pra um programa.
- **chave de API (key)** = a senha que identifica você nessa porta.
- **fallback** = plano B: se a fonte principal falha, usa a secundária.
- **GitHub Actions / workflow** = robô que roda o scanner sozinho na nuvem (sem ligar seu PC).
- **secret** = a chave de API guardada de forma segura dentro do GitHub, pro robô usar.
- **CI / tests** = robô que roda os testes a cada mudança pra avisar se algo quebrou.

---

## Índice dos documentos

| Arquivo | Conteúdo |
|---|---|
| [`01-ERROS-COMUNS.md`](01-ERROS-COMUNS.md) | Os erros que mais se repetem + como evitar cada um |
| [`02-REFERENCIAS-E-FALLBACKS.md`](02-REFERENCIAS-E-FALLBACKS.md) | Qual preço de referência cada scanner usa e quais fallbacks |
| [`03-CHAVES-API.md`](03-CHAVES-API.md) | Todas as chaves de API necessárias, onde ficam, como conferir |
| [`04-GITHUB-ACTIONS.md`](04-GITHUB-ACTIONS.md) | Workflows ativos por scanner (todos públicos = Actions grátis) |
| [`05-MODELO-ENTREGA.md`](05-MODELO-ENTREGA.md) | O formato padrão da tabela de entrega (estilo MYP) |
| [`07-PLUGINS-CLAUDE-CODE.md`](07-PLUGINS-CLAUDE-CODE.md) | Plugins, skills e proxies do Claude Code: o que vale em todos os repos e no Cowork, os 5 do reel, script `tooling/setup_claude_plugins.ps1` |
| [`08-ESTILO-RESPOSTA.md`](08-ESTILO-RESPOSTA.md) | **Estilo de resposta da frota**: conciso, teto de 200 palavras, estrutura Objetivo → O que foi feito → Dependências (e o que fica fora do teto) |
| [`docs/registros/2026-12-22-revisao-dos-scanners.md`](docs/registros/2026-12-22-revisao-dos-scanners.md) | **Registro de 22/12/2026**: o que mudou em cada scanner, o que falta testar e o que está pendente |
| [`docs/registros/colar-no-claude-do-pc.md`](docs/registros/colar-no-claude-do-pc.md) | Texto pronto para atualizar e testar os scanners do PC |

---

## Visão geral dos scanners (tabela-mãe)

| Scanner | Pasta local | Repo GitHub | Compra (loja) | Referência de preço | Chaves necessárias |
|---|---|---|---|---|---|
| **MYP** | `myp-arbitrage-scanner` | `matheuscllm-projects/myp-arbitrage-scanner` | MYP Cards (BR, R$) | **tcgcsv.com** (real) → pokemontcg.io → `.estat-tcg` (fallback) | `POKEMONTCG_API_KEY` |
| **CardTrader** | `card-trader-scanner` | `matheuscllm-projects/card-trader-scanner` | CardTrader (Europa, €/US$) | **tcgcsv.com** (padrão desde 2026-11-24, + validação per-blueprint) → 2ª fonte **pokemontcg.io** | `CT_JWT`, `POKEMONTCG_API_KEY` |
| **Liga** | `liga-pokemon-scanner` | `matheuscllm-projects/liga-cards-scanner` | Liga Pokémon (BR, R$) | **tcgcsv.com**, na versão da carta (padrão ao vivo desde 2026-12-22) → **pokemontcg.io** de reserva, por coleção; sem preço → `n/d` | nenhuma obrigatória (`POKEMONTCG_API_KEY` só aumenta o limite da reserva) |
| **COMC** | `scanner-comc` | `matheuscllm-projects/scanner-comc` | COMC (US, US$) | **tcgcsv.com** (market→mid→low) | nenhuma (navegador próprio no PC, grátis) |
| **eBay** | `ebay-arbitrage-scanner` | `matheuscllm-projects/ebay-arbitrage-scanner` (privado) | eBay (US, US$) | **PriceCharting** (vendas de carta graduada), por páginas salvas à mão: ver [02](02-REFERENCIAS-E-FALLBACKS.md) | `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET` |
| **Selados** | `sealed-arbitrage-scanner` | `matheuscllm-projects/sealed-scanner` | Liga / OLX / Amazon BR / ML | **vendas realizadas no eBay US** (mediana de 90 dias, classifica) · **TCGplayer US** só informa · One Piece classifica pelo TCGplayer | nenhuma no padrão (`EBAY_CLIENT_ID`/`SECRET` só para o menor anúncio ativo; Firecrawl e ScraperAPI são pagos e ficam desligados) |
| **Selados PT-BR** | `ptbr-sealed-scanner` | `matheuscllm-projects/ptbr-sealed-scanner` (privado) | Liga Pokémon (produtos em **português**) | **estimativa pelo produto em inglês** (TCGplayer × 0,50, classifica) · venda real só classifica produto sem par em inglês · menor anúncio ativo só informa | `EBAY_CLIENT_ID`, `EBAY_CLIENT_SECRET` |

> A chave **`POKEMONTCG_API_KEY`** é a mesma pra todos (valor gerenciado nas variáveis de ambiente do Windows e nos secrets do GitHub — **o valor não é versionado**; ver [`03-CHAVES-API.md`](03-CHAVES-API.md) pra conferir/setar).

---

## Regras de ouro que valem pra TODOS os scanners

1. **Margem sobre a VENDA, 30% mínimo.** `Margem venda % = (referência − compra) / referência`. É ela que decide o corte. Nenhuma taxa embutida (frete, cartão, IOF — você calcula por fora).
   - **ROI sobre a aquisição** = `(referência − compra) / compra`. Só informativo: nunca filtra, classifica nem ordena.
   - O corte mantém o mesmo número, agora sobre a venda. **Nunca converter 30% de margem em 30% de ROI.**
   - Colunas: **"Margem venda %"** e **"ROI aquisição %"**.
   - Casos de ouro (o mesmo teste existe em todos os repos):
     - compra 75 / ref 100 → margem 25,0%, ROI 33,33% → não passa em 30;
     - compra 70 / ref 100 → margem 30,0%, ROI 42,86% → passa (fronteira);
     - compra 100 / ref 80 → margem −25,0%, ROI −20,0% → não passa;
     - compra ou ref ≤ 0 → sem margem.
   - Estado da migração: ver a seção **"Estado da migração"** abaixo. Relatórios antigos (base compra) e novos (base venda) **não são comparáveis**.
   - Piso de relevância: **R$50** (~US$10) — **só para cartas avulsas (singles)**; produtos **selados não têm piso** (decisão do operador, 2026-06-27: lá o único critério é a margem ≥30%). No CardTrader o mínimo de US$10 olha o **valor de mercado** da carta, não o preço de compra (operador, 2026-12-22).
2. **Só Near Mint (NM).** Condição lida de célula dedicada, match EXATO `== "NM"` — nunca "contém NM" (isso já vazou SP no passado).
3. **Nunca inventar preço.** Se a fonte falha, marca como fallback/erro e segue — jamais fabrica um número.
4. **Entrega = tabela markdown no chat.** Nunca arquivo XLSX por padrão (só se você pedir). Gerada pela ferramenta do repo, nunca montada à mão. Ver [`05-MODELO-ENTREGA.md`](05-MODELO-ENTREGA.md).
5. **Claude é o técnico, você decide o capital.** O scanner reporta margem, flags e fontes; não rankeia "compre isto".
6. **Mostrar TODOS os deals** (aprovados + rejeitados/near-miss), não uma amostra curada.
7. **Sem check-ins automáticos** (decisão do operador, 2026-09-12): nenhuma sessão Claude agenda `send_later`/Routine/cron para "re-checar" PR, CI ou tarefa, nem mantém acompanhamento automático de PR (subscribe + re-agendamento) por conta própria — **só quando o operador solicitar explicitamente**. A sessão termina quando o trabalho termina; se o harness assinou o PR sozinho ao criá-lo, cancele a assinatura. Acompanhamento é pedido, não default.

⚠️ **Cuidado com a convenção de threshold (pega muita gente):**
Tabela de cortes (todos sobre a **margem venda**; o valor e a unidade estão no scanner):

| Scanner | Corte | Unidade |
|---|---|---|
| MYP | 30 | inteiro (`--threshold 30`); `aggregate` recebe fração `0.30` |
| Liga | 30 | inteiro (`MIN_MARGIN_PERCENT 30`) |
| CardTrader | 0.30 | fração (`--threshold 0.30`) |
| COMC | 20 | inteiro, desconto sobre a referência (`--min-discount 20`) |
| Selados EN | 0.30 | fração (`min_total_margin_pct: 0.30`) |
| Selados PT-BR | 0.30 | fração; compra = custo-base Liga × 1,35; referência estimada = EN × 0,50 |
| eBay | 20 | inteiro (`min_gross_margin_percent: 20` no `config.yaml`), corte `>` estrito |
| Integrado | 30 | aplica 30% sobre a venda a todas as fontes; a COMC é coletada com o corte dela (20) |

> No CardTrader, `0.30` e `30` dão resultados absurdamente diferentes (`30` = 3000%, zero deals). eBay e Liga **não** têm flag `--threshold`: o limiar mora no `config.yaml`/constante do código.

## Estado da migração (2026-12-22): concluída

Todos os scanners calculam a margem sobre a venda na branch principal. Os **cortes continuam diferentes** (tabela acima): COMC e eBay em 20, os demais em 30. Relatórios anteriores à data de cada linha não são comparáveis.

| Repo / scanner | Estado | Observação |
|---|---|---|
| CardTrader Pokémon | ✅ na main | margem sobre a venda + ROI separado (PR #75) |
| CardTrader One Piece / Dragon Ball | ✅ na main | (PR #76) |
| MYP Pokémon / DBZ / OP | ✅ na main | (PR #107) |
| Liga | ✅ na main | (PR #59) |
| eBay | ✅ na main desde 2026-12-22 | (PR #3). O PR #70 tinha se perdido na mudança de organização, e até essa data a main calculava sobre a compra |
| COMC | ✅ na main | colunas renomeadas em 2026-12-22 (PR #46) |
| Selados PT-BR | ✅ na main | (PR #14; revisão no PR #18) |
| integrated-scanner | ✅ na main | (PR #38; revisão no PR #43) |
| Selados EN | ✅ na main desde 2026-12-22 | (PR #98). Teto de plausibilidade: 0,6667 sobre a venda (= ROI de 200%, o mesmo ponto de antes) |

## Coleta incompleta: onde cada scanner avisa (desde 2026-12-22)

Antes, várias falhas de leitura pareciam "0 ofertas". Agora leia o aviso antes de concluir que não há negócio:

| Scanner | Onde aparece |
|---|---|
| MYP | faixa no topo da entrega e `<xlsx>.status.json` |
| Liga | topo da tabela: cartas não lidas, idade da coleta, câmbio fixo |
| CardTrader | cabeçalho da entrega ("NÃO avaliados") e código 23; motivo na linha em REVISAR |
| COMC | funil e cobertura; set bloqueado ou com caminho não confirmado não vira "vazio"; `FALTARAM PREÇOS` quando falta página salva |
| eBay | `NÃO CONSEGUI OS PREÇOS` ou `FALTARAM PREÇOS` no topo, com código 1 |
| Selados EN / PT-BR | topo da entrega: coleta incompleta, câmbio de reserva |
| Integrado | fonte marcada como `parcial`, com o motivo |

## Sinais contra oferta falsa (desde 2026-12-22)

Nenhum destes sinais muda a margem ou o corte: eles tiram a linha dos aprovados e mostram o motivo.

| Scanner | Quando pede conferência |
|---|---|
| MYP | oferta abaixo de 50% da referência, ou referência a mais de 2× do menor anúncio do TCGplayer → tabela "preço a validar" |
| CardTrader | menor anúncio do TCGplayer igual ou abaixo do preço de compra, ou acima do dobro do mercado → coluna `Alerta Menor Anúncio`, REVISAR |
| COMC | mercado acima de 1,4× o preço médio dos anúncios, ou de 2× o menor (em set até 2019 o segundo só avisa) → MATCH_REVIEW |
| Liga | versão anunciada não bate com o preço, ou versão sem preço → "validar" |
| Selados EN | meia caixa, relacrado e réplica → RED; pré-venda, caixa amassada, case, kit e lote → YELLOW. GREEN exige 5 vendas avulsas no eBay em 90 dias |
| Selados PT-BR | meia caixa, relacrado, réplica e caixa amassada não entram |
| Integrado | tudo o que a fonte mandou conferir vai para "Validar manualmente" |

Os limites 1,4× e 2× da COMC ainda não foram medidos numa busca real.

## Coleção nova fora da lista

CardTrader, Liga, Selados EN e Integrado avisam na entrega quando sai uma coleção que ainda não está na lista deles. MYP, COMC, eBay e Selados PT-BR não têm esse aviso. O Integrado traz todas as raridades; `--chase-only` volta ao filtro das mais procuradas.

Nada disso foi conferido em site real: as mudanças de 2026-12-22 rodaram só com testes locais.

## Códigos de saída do scanner CardTrader

| Código | Significado |
|---|---|
| 0 | ok |
| 1 | erro fatal |
| 2 | argumentos inválidos, run-guard ou nenhum dos `--sets` pedidos existe (nada gravado) |
| 20 | validação de preço parcial |
| 21 | nenhum preço de checkout validado |
| 22 | API de validação falhou em todos |
| 23 | scan concluído com set(s) em falha operacional ou com parte dos `--sets` inexistente |
| 96 | postprocess falhou (launchers) |
| 130 | interrompido |

Nos códigos 20 a 23 a planilha é gravada e o relatório traz o aviso no cabeçalho.

**Em linguagem simples:** no CardTrader, o preço do scan vem em dólar e o checkout em reais sai cerca de 17,6% acima. Só a margem com preço validado no checkout vale para decisão.
