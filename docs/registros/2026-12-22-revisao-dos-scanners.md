# Registro de 22/12/2026: revisão e melhoria dos scanners

> **Em uma frase:** os 8 scanners foram revisados, corrigidos e ganharam cinco melhorias. Tudo está publicado no GitHub, mas **nada foi testado ainda em site real**: isso só dá para fazer no PC, com [este texto](colar-no-claude-do-pc.md).

Palavras usadas aqui:
- **PR** = pacote de mudanças publicado no GitHub. O número é o link para ver o que mudou.
- **Referência** = o preço de mercado com que a oferta é comparada.
- **Carta graduada** = carta avaliada e lacrada por uma empresa, com nota (ex.: PSA 10).
- **Coleção (set)** = o lançamento a que a carta pertence.

## O que foi feito, em ordem

1. **Revisão dos 8 scanners.** Cada um foi lido, corrigido e revisado uma segunda vez.
2. **Três decisões do dono, aplicadas no mesmo dia:**
   - eBay: venda sem "English" no título passa a contar, se estiver na página da carta em inglês;
   - CardTrader: o mínimo de US$ 10 olha o valor de mercado da carta, não o preço de compra;
   - Selados em inglês: verde só com 5 vendas no eBay em 90 dias (antes, 2).
3. **Cinco melhorias:**
   1. sinais contra oferta falsa;
   2. preços do PriceCharting lidos de páginas salvas à mão;
   3. Liga com o preço da versão certa da carta;
   4. aviso de coleção nova;
   5. integrado com todas as raridades e com os alertas dos outros scanners.

**O que não mudou:** os cortes de margem (COMC e eBay em 20%, os demais em 30%), as taxas e a regra de só Near Mint. No eBay e nos selados em inglês, o corte continua com o mesmo número, mas a conta passou a ser sobre a venda, como nos outros.

## O que mudou em cada scanner

### COMC
PRs [46](https://github.com/matheuscllm-projects/scanner-comc/pull/46), [47](https://github.com/matheuscllm-projects/scanner-comc/pull/47) e [48](https://github.com/matheuscllm-projects/scanner-comc/pull/48)
- Cada carta é comparada só com a própria coleção, versão, idioma e nota. Antes, algumas usavam o preço de outra.
- Falha de leitura aparece no resumo, em vez de parecer "0 ofertas".
- Carta solta com preço de mercado inflado vai para revisão manual.
- Carta graduada volta a ser avaliada, com as páginas do PriceCharting que você salvar.

### MYP
PRs [111](https://github.com/matheuscllm-projects/myp-arbitrage-scanner/pull/111) e [112](https://github.com/matheuscllm-projects/myp-arbitrage-scanner/pull/112)
- Aparecem ofertas que ficavam escondidas (vendedor na 2ª página, acabamento mais valioso, linhas depois da 50ª).
- Coleta interrompida sai com aviso no topo.
- Oferta abaixo da metade da referência vai para a tabela "preço a validar". Na prática, toda margem acima de 50% pede conferência.

### Liga
PRs [64](https://github.com/matheuscllm-projects/liga-cards-scanner/pull/64) e [65](https://github.com/matheuscllm-projects/liga-cards-scanner/pull/65)
- Preço que não dá para ler com certeza é descartado. Antes, R$ 1.299,90 podia virar R$ 299,90.
- Cada oferta é comparada com a versão anunciada (comum, Reverse, Master Ball, 1ª edição), pela tabela diária gratuita do TCGplayer.
- A lista foi de 27 para 129 coleções. A maioria dos códigos novos ainda não foi vista funcionando na Liga, e a entrega avisa quais.

### CardTrader
PRs [82](https://github.com/matheuscllm-projects/card-trader-scanner/pull/82), [83](https://github.com/matheuscllm-projects/card-trader-scanner/pull/83) e [84](https://github.com/matheuscllm-projects/card-trader-scanner/pull/84)
- Carta assinada ou alterada, de outro idioma ou de outra versão não sai mais como compra.
- Carta barata que vale mais de US$ 10 no mercado passa a aparecer.
- Oferta que não combina com o menor anúncio do TCGplayer vai para REVISAR, com o motivo.

### eBay
PRs [3](https://github.com/matheuscllm-projects/ebay-arbitrage-scanner/pull/3), [4](https://github.com/matheuscllm-projects/ebay-arbitrage-scanner/pull/4), [5](https://github.com/matheuscllm-projects/ebay-arbitrage-scanner/pull/5), [6](https://github.com/matheuscllm-projects/ebay-arbitrage-scanner/pull/6) e [7](https://github.com/matheuscllm-projects/ebay-arbitrage-scanner/pull/7) (repositório privado)
- Reconhece mais jeitos de escrever o nome da carta e calcula a margem sobre a venda.
- O serviço pago de leitura (Firecrawl) fica desligado, mesmo com a chave no computador.
- Os preços vêm das páginas do PriceCharting que você salvar. Sem elas, a entrega diz "FALTARAM PREÇOS", e não "0 ofertas".

### Selados em inglês
PRs [98](https://github.com/matheuscllm-projects/sealed-scanner/pull/98), [99](https://github.com/matheuscllm-projects/sealed-scanner/pull/99) e [100](https://github.com/matheuscllm-projects/sealed-scanner/pull/100)
- Margem sobre a venda. Relatórios antigos, sobre a compra, não servem para comparar.
- 29 produtos que nunca achavam preço de venda voltam a ser avaliados, e a Liga é lida em todas as páginas.
- Meia caixa, relacrado e réplica saem vermelhos. Pré-venda, caixa amassada e lote saem amarelos.

### Selados em português
PRs [18](https://github.com/matheuscllm-projects/ptbr-sealed-scanner/pull/18) e [19](https://github.com/matheuscllm-projects/ptbr-sealed-scanner/pull/19) (repositório privado)
- Preço ilegível é descartado, e coleta parcial aparece no topo.
- Referência vencida tira o verde.
- Meia caixa, relacrado, réplica e caixa amassada não entram.

### Integrado (junta MYP, CardTrader, Liga e COMC)
PRs [43](https://github.com/matheuscllm-projects/integrated-scanner/pull/43), [44](https://github.com/matheuscllm-projects/integrated-scanner/pull/44), [45](https://github.com/matheuscllm-projects/integrated-scanner/pull/45) e [46](https://github.com/matheuscllm-projects/integrated-scanner/pull/46)
- Volta a ler o que os outros scanners entregam hoje e diz o que cada um não conseguiu ler.
- Traz todas as raridades. O filtro das mais procuradas virou opção.
- Tudo o que um scanner mandou conferir vai para "Validar manualmente".
- Precisa das cópias novas dos outros scanners. Por isso o PC é atualizado todo de uma vez.

### Manual
PRs [34](https://github.com/matheuscllm-projects/scanners-commons/pull/34) e [35](https://github.com/matheuscllm-projects/scanners-commons/pull/35)
- Conferido com o código. Os detalhes estão no [README](../../README.md) e em [02-REFERENCIAS-E-FALLBACKS](../../02-REFERENCIAS-E-FALLBACKS.md).

## Por que as páginas do PriceCharting são salvas à mão

O site recusa programas desde outubro de 2026. Passar por essa recusa com um robô seria contornar o bloqueio, então o scanner só lista os links, você abre e salva, e ele lê os arquivos do seu computador. Cada página vale por 24 horas.

## O que ainda não foi testado

Os testes automáticos passaram em todos os scanners, mas eles usam dados guardados. **Nenhuma busca rodou em site real depois das mudanças.** Em especial, falta ver:
- uma página do PriceCharting salva pelo Chrome sendo lida pelos scanners da COMC e do eBay;
- os endereços de quatro coleções na COMC: 151, Platinum, HeartGold SoulSilver e Silver Tempest;
- os códigos novos das coleções na Liga;
- se os sinais contra oferta falsa mandam cartas demais para revisão. Os limites da COMC (1,4 vez a média e 2 vezes o menor anúncio) nunca foram medidos.

## O que continua pendente

**No PC**
1. Colar o [texto de atualização](colar-no-claude-do-pc.md) numa conversa nova do Claude. Até lá, o PC roda as versões antigas.
2. Salvar até 3 páginas do PriceCharting da COMC e 3 do eBay, e escrever "salvei".

**Decisões em aberto**
1. Selados em português: quando as vendas reais do eBay contradizem uma oferta verde, ela passa para amarela ou fica só o aviso?
2. eBay: manter o limite de 30% de variação entre as vendas? Melhor decidir depois da primeira busca real.
3. Manter os cortes diferentes (COMC e eBay em 20%, os demais em 30%)?

**Depois da primeira busca real**
- Incluir as coleções novas no CardTrader e nos selados em inglês, quando os códigos aparecerem.
- Publicar os endereços da COMC que forem confirmados.
- Selados em inglês: avaliar tirar do GitHub as tabelas que o próprio scanner regrava. São elas que podem fazer a atualização do PC parar para perguntar.
