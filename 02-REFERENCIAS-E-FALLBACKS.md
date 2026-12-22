# 02 — Referência de preço e fallbacks por scanner

"Referência de preço" = o valor de mercado contra o qual o preço de compra é comparado pra calcular a margem. "Fallback" = a fonte secundária quando a principal não tem o dado.

> **Mudança importante (2026-06):** `tcgcsv.com` virou a fonte de **preço real preferida na nuvem**, porque `api.pokemontcg.io` é bloqueado nos servidores do GitHub Actions. MYP migrou (v5.15; v5.16 ampliou o mapa de sets 26→106) e COMC já nasceu assim. O CardTrader passou a usar `tcgcsv.com` como **fallback** (v2.23) pros sets que a pokemontcg.io não precifica. Os demais (Liga/eBay/Selados) ainda usam pokemontcg.io/PriceCharting/TCGplayer — honesto e funcional; avaliar migração é backlog.

---

## MYP — `myp-arbitrage-scanner`
- **Compra:** ofertas na MYP Cards (Brasil, R$).
- **Referência (cadeia, flag `--tcg-source`):**
  1. **`tcgcsv.com`** (real) — usado na nuvem (`--tcg-source tcgcsv`). Casa o set por `abbreviation` exata; nome só aceita match ÚNICO (ambíguo → não casa, cai pro fallback). (v5.15; mapa ampliado na v5.16)
  2. **`pokemontcg.io`** (real) — secundário, no modo `auto`/local (usa `POKEMONTCG_API_KEY`).
  3. **`.estat-tcg`** = última venda estatística do próprio MYP — **FALLBACK, rotulado como tal**, nunca tratado como real.
- **Honestidade:** portão `_is_real` reconhece `tcgcsv` e `pokemontcg` como reais; `.estat-tcg`/`myp_estat` fica no balde de fallback. Cada preço leva a etiqueta da origem (coluna "TCG Source"). Deal apoiado em fallback sai do balde "limpos" pra um balde dedicado (v5.14.3).
- **Guarda anti-inflação:** sanity via `.estatistica-ultimo` + flag `tcg_suspect` (boundary inclusivo `>=`, pega exatamente-10×, v5.14.4).

## CardTrader — `card-trader-scanner`
- **Compra:** listings no CardTrader (Europa; preço em € convertido, e US$).
- **Atualização (vale sobre os itens abaixo):** desde 2026-11-24 a fonte padrão é **`tcgcsv.com`** (`--provider tcgcsv`) e a `pokemontcg.io` é a 2ª, só para preço que falta. O nome da oferta precisa bater com o da referência; se não bate, vai para "Sem Ref Compatível" (2026-12-22).
- **PriceCharting é opcional** (`--pc-refs N`, padrão 0). Se ele recusar acesso, só paga com `--pc-firecrawl N` (padrão 0 = nunca gasta).
- **Com `--provider pokemontcg`:** **`pokemontcg.io`** (`POKEMONTCG_API_KEY`), preço *per-expansion* cru **validado per-blueprint** (a versão exata da carta).
- **Fallback (v2.23):** **`tcgcsv.com`** — entra SÓ quando a pokemontcg.io não dá NENHUM preço no set inteiro (`set_tcg_hits == 0`), exatamente o caso de sets que ela lista mas não precifica (ex.: `asc`/Ascended Heroes, que sem isso cairia na skip-list e ficaria invisível). Resolução de set é *unique-match-only* (abbr exata; ambíguo → pula o fallback). O preço por carta reusa a MESMA escada de seleção de variante (`select_tcgplayer_variant_price`), **não** colapsa pro subtype mais barato. A fonte é rotulada (`price_source` / coluna `Fonte Preço`). Desliga com `--no-tcgcsv-fallback`. `JustTCG`/`TCGplayer` continuam sendo **stubs** (não implementados). Sem PriceCharting.
- **Plano B real = validação:** o guard contra falso positivo continua sendo o `validate_per_blueprint` (casa NM + variante exata) — o tcgcsv preenche cobertura, não substitui a validação.
- **Guardas anti-inflação:** `_rarity_is_holo` (variante), filtro Trainer/Galarian Gallery **em scan time** (regex `^(?:TG|GG)\d+` — antes só TG##), cache versionado (`PRICE_LOGIC_VERSION`).

## Liga — `liga-cards-scanner` (pasta local no PC: `liga-pokemon-scanner`)
- **Compra:** ofertas na Liga Pokémon (Brasil, R$), coletadas ao vivo (navegador headful + decodificação de sprite de preço).
- **Referência (cadeia):**
  1. **`tcgcsv.com`** (`LIGA_TCG_SOURCE=tcgplayer`, padrão do scan ao vivo desde 2026-12-22): preço da **versão anunciada** pelo vendedor (comum, reverse, Master Ball, 1ª edição). Versão que não bate ou sem preço → "validar".
  2. **`pokemontcg.io`**: reserva por coleção, pela versão de menor preço; usa `POKEMONTCG_API_KEY` se houver.
  3. **Sem preço nas duas → `n/d`.** Não usa MYP nem PriceCharting.
- **Honestidade:** se não acha preço, deixa `usd=None`/`margin=None`; coletor levanta erro em vez de inventar.

## COMC — `scanner-comc`
- **Compra:** listings no COMC (US, US$), coletados via navegador headful (grátis).
- **Referência:** **`tcgcsv.com`** (primário; campo de preço `market` → `mid` → `low`, rastreado em `price_field`).
- **Fallback (TCGdex):** se o tcgcsv cair (erro) ou vier vazio num set, o scanner degrada pro **TCGdex** (`tcgdex_client.py`) — que serve o **MESMO `marketPrice` do TCGplayer**, casado pelo MESMO `productId` (não é preço inventado nem estimativa; é outro espelho da mesma fonte). É fallback de emergência (1 request/carta → lento); liga sozinho só na falha do tcgcsv, por set; desliga com `TCGDEX_FALLBACK=0`. Se nenhuma das duas fontes precificar o set, o set é pulado (nunca inventa).
- **Honestidade no chat:** a tabela marca `· preço:<campo>` nas linhas apoiadas em `mid`/`low` (fallback dentro do tcgcsv) — uma linha de fallback fica visualmente diferente de uma apoiada em `market` real. Linhas `market` ficam limpas.
- Não usa pokemontcg.io. **PriceCharting:** é a única referência de carta graduada (slab), de carta solta LP e do modo `--grading`; na carta solta NM serve só de conferência e de link. Nunca usa rota paga.

## eBay — `ebay-arbitrage-scanner`
- **Compra:** anúncios no eBay (US, US$) via **eBay Browse API** (grátis).
- **Referência:** **PriceCharting** (scrape público, cache de 24h) — valor justo por raw NM e por nota (graded: PSA 10/9/8…).
- **Fallback de preço:** **nenhum** — se uma nota não tem preço no PriceCharting, o anúncio é **descartado** (não inventa).
- **Rota paga desligada por padrão (2026-12-22):** o Firecrawl só entra com `--firecrawl-pago` naquela execução ou `paid_page_fallback: true` no `config.yaml`, mesmo com a chave no computador. Regra do operador: nenhum custo adicional.
- **Idioma da venda (operador, 2026-12-22):** venda sem idioma no título conta quando está na página em inglês do PriceCharting; pista de outro idioma continua fora. Substitui o item (5) dos gotchas abaixo para a venda; o anúncio à venda segue a regra antiga.
- Não usa tcgcsv/pokemontcg.io (modelo estruturalmente diferente: raw+graded vs PriceCharting).
- **Guarda de honestidade:** "referência desalinhada" — comparando o valor justo com a mediana de ≥3 anúncios eBay limpos da mesma nota: se o justo for >1,5× a mediana, marca **REVISAR** (referência possivelmente inflada); se for <0,6×, adiciona flag (referência possivelmente defasada pra baixo).
- **Gotchas do PriceCharting (2026-09-12; valem também para COMC e outlook, que leem a mesma página):** (1) a **busca** (`search-products`) não resolve muitos slugs — use a URL direta da carta (`pc_url` da watchlist do eBay). (2) `VGPC.chart_data` (série mensal por grau, em centavos) é **preenchida para trás** com o primeiro valor em produto lançado depois de ago/2021 — ignore pontos anteriores ao lançamento. (3) A linha `sales_volume` usa `data-show-tab="completed-auctions-<grau>"` com hífen (`box-only`, `manual-only`): regex precisa de `[a-z-]+`. (4) Série PSA 10 de vintage tem ~1 venda/mês: ponto isolado pode ser outlier. (5) A regra do eBay PSA de **idioma explícito no título da venda** (nunca presumido) descarta a **maioria** das vendas PSA 10 da página — no piloto de 2026-09-12 o grupo WotC ficou com 0 candidatas por isso. É política de honestidade, não bug; só o operador muda.

## Selados — `sealed-scanner` (pasta local no PC: `sealed-arbitrage-scanner`)
- **Compra:** Liga / OLX / Amazon BR / Mercado Livre (produtos selados, R$).
- **Referência que classifica:** **vendas realizadas no eBay US** (mediana de 90 dias; GREEN exige 5 vendas avulsas, operador 2026-12-22). O **TCGplayer US** (Market, via `tcgcsv.com`) só informa. One Piece classifica pelo TCGplayer.
- **Rotas no padrão, todas grátis:** Liga `local`, OLX `urllib`, Mercado Livre `browser`; Amazon fica fora do padrão. Os modos `firecrawl` e `scraperapi` são pagos e só entram se alguém mudar o `config.yaml` ou definir `OLX_MODE`/`MERCADOLIVRE_MODE`.
- Guards FP-safe de referência US; gate de condição selado/usado.

---

## Resumo (quem usa o quê)

| Scanner | Fonte real principal | Fallback / 2ª fonte | Não-inventa-preço? |
|---|---|---|---|
| MYP | tcgcsv.com | pokemontcg.io → `.estat-tcg` (rotulado) | ✅ |
| CardTrader | tcgcsv.com (validação per-blueprint) | pokemontcg.io (só para preço que falta) | ✅ |
| Liga | tcgcsv.com (na versão da carta) | pokemontcg.io (por coleção); sem preço → `n/d` | ✅ |
| COMC | tcgcsv.com (market→mid→low) | TCGdex (mesmo marketPrice TCGplayer, por set, na falha) | ✅ |
| eBay | PriceCharting (páginas salvas à mão) | — (descarta se faltar) | ✅ |
| Selados EN | vendas realizadas no eBay US (mediana de 90 dias) | menor anúncio ativo, nunca GREEN; TCGplayer só informa | ✅ |
| Selados PT-BR | TCGplayer do produto em inglês × 0,50 | venda real, só para produto sem par em inglês | ✅ |

## Se o PriceCharting recusar acesso

As notas do scanner do eBay registram recusa a acesso automático (403) desde 2026-10-06. Pelo código:

| Scanner | O que acontece |
|---|---|
| eBay | depende dele por inteiro: sem página salva não sai candidato, e a entrega diz que faltaram preços |
| COMC | carta solta NM segue, sem a conferência com vendas reais; slabs, LP e `--grading` só com página salva |
| CardTrader | segue normal; só as colunas opcionais de `--pc-refs` ficam vazias, com o motivo |
| MYP, Liga, Selados EN e PT-BR | não usam |
| Integrado | não consulta; recebe só carta solta NM da COMC |

### Páginas salvas (eBay e COMC, opção `--paginas-salvas PASTA`)

1. A primeira busca grava `PASTA/abrir.html` com até 25 cartas que faltam.
2. **A pessoa** abre cada link no Chrome, confere a moeda USD e salva com Ctrl+S, tipo "Página da web, somente HTML", na mesma pasta.
3. Repetir o mesmo comando. Cada arquivo vale 24 horas, e a página salva para um scanner serve ao outro.

Nenhum programa abre ou baixa o PriceCharting: a recusa é uma checagem contra robôs do próprio site, e não é para ser contornada. Os termos do site pedem assinatura paga para uso em negócio; a decisão é do operador. Detalhes em `docs/PAGINAS_SALVAS.md` de cada repositório. Ainda não testado com um arquivo salvo de verdade.
