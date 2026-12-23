# Texto para atualizar os scanners do PC

**Para que serve:** atualiza no PC as cópias dos 8 scanners e do manual, de uma vez, e faz um teste pequeno em cada scanner. Se algo só existir no PC, ele para e avisa.

**Como usar:** copie o bloco abaixo inteiro (botão de copiar no canto do bloco) e cole numa conversa nova do Claude no PC, aberta na pasta `C:\Users\mathe`. Alguns testes abrem o Chrome: não feche a janela.

**O que deve aparecer:** uma linha por pasta, uma linha por teste e o caminho de dois arquivos `abrir.html`. Aí ele para e espera você salvar as páginas e escrever "salvei".

Versão de 23/12/2026. Mudou em relação à de 22/12: a cópia dos selados vai para uma pasta nova a cada vez, a lista de sets da COMC volta ao original mesmo se o teste falhar, o eBay só roda com a rota paga conferida como desligada e cada tabela só sai da coleta feita na hora. Os comandos são testados em `tooling/test_roteiro_pc.py`. O que mudou nos scanners em 22/12 está no [registro da revisão](2026-12-22-revisao-dos-scanners.md).

```text
Atualize todas as cópias dos meus scanners neste PC, de uma vez, e depois faça um teste pequeno em cada um. Não perca nada que exista só aqui.

REGRAS
- Nunca use stash, reset, clean, checkout, rebase, pull comum nem apague arquivos. Se uma checagem falhar, pare só naquela pasta, me diga o motivo e siga para a próxima. Não tente consertar.
- Não instale nada. Não use serviço pago: nunca --firecrawl-pago, --pc-firecrawl nem os modos firecrawl ou scraperapi.
- Não abra, baixe nem leia o site PriceCharting por programa ou navegador. Quem abre e salva essas páginas sou eu.
- Não crie, desative nem mude tarefa agendada.
- Um teste por vez, uma vez cada. Se um falhar, mostre a mensagem e siga para o próximo. Não feche a janela do Chrome que um teste abrir.
- Nos testes, use .venv\Scripts\python.exe se existir na pasta; senão, python. Vale também para o python dentro dos comandos de PowerShell.
- Linha que começa com "PowerShell (nome):" é um comando só: rode inteiro no PowerShell, dentro da pasta do teste, sem dividir.
- Onde estiver DATA, ponha a data e a hora de agora (exemplo: 2026-12-23_1430), a mesma nas linhas daquele teste. Nunca reaproveite um nome que já existe.
- Tabela só da coleta feita agora. Se a coleta não criar o arquivo dela, diga "sem coleta nova" e não gere nem mostre tabela de arquivo antigo.

PARTE 1 - ATUALIZAR
Pastas em C:\Users\mathe\tcg. Pasta -> repositório em https://github.com/matheuscllm-projects/ (ramo):
- myp-arbitrage-scanner -> myp-arbitrage-scanner (main)
- card-trader-scanner -> card-trader-scanner (main)
- liga-pokemon-scanner -> liga-cards-scanner (main)
- scanner-comc -> scanner-comc (main)
- ebay-arbitrage-scanner -> ebay-arbitrage-scanner (main)
- sealed-arbitrage-scanner -> sealed-scanner (main)
- ptbr-sealed-scanner -> ptbr-sealed-scanner (main)
- integrated-scanner -> integrated-scanner (main)
- scanners-commons -> scanners-commons (master)
Se a pasta não existir, avise e não baixe outra cópia. Em cada pasta, nesta ordem:
a) git branch --show-current  -> precisa ser o ramo da lista.
b) git status --porcelain --untracked-files=no  -> precisa vir vazio. Se não vier, liste os arquivos.
c) git fetch https://github.com/matheuscllm-projects/REPOSITORIO.git RAMO  -> precisa terminar sem erro.
d) git rev-list --count FETCH_HEAD..HEAD  -> precisa ser 0 (nada gravado só neste PC).
e) git merge --ff-only --no-overwrite-ignore FETCH_HEAD  -> se recusar, pare nessa pasta.

Caso esperado: na pasta sealed-arbitrage-scanner, o próprio scanner regrava tabelas em data (us_reference.json, us_reference_onepiece.json, set_meta.json, set_meta_onepiece.json). Se SÓ esses arquivos aparecerem no passo b, pare nela e me pergunte: "Posso guardar uma cópia e atualizar?". Só com o meu sim, rode:
PowerShell (guardar cópia): $copia = 'results\copia-antes-de-atualizar-' + (Get-Date -Format 'yyyy-MM-dd_HHmmss'); try { New-Item -ItemType Directory $copia -ErrorAction Stop | Out-Null; foreach ($n in 'us_reference.json','us_reference_onepiece.json','set_meta.json','set_meta_onepiece.json') { Copy-Item "data\$n" "$copia\$n" -ErrorAction Stop; if ((Get-FileHash "data\$n").Hash -ne (Get-FileHash "$copia\$n").Hash) { throw "$n saiu diferente" } }; "COPIA OK: $copia" } catch { "COPIA FALHOU: $_" }
Se aparecer "COPIA OK", rode git restore apenas nos arquivos listados no passo b e continue no passo c. Se não aparecer, pare nessa pasta e não rode git restore.

Ao terminar, mostre uma linha por pasta: atualizada, já estava em dia ou parou (e por quê).

PARTE 2 - SÓ OLHAR
- Liste as tarefas agendadas do Windows que rodam algum scanner: nome, se está ativa e próxima execução.
- Se existir C:\Users\mathe\.claude\skills\sealed-scan\SKILL.md, diga se é igual ao da pasta sealed-arbitrage-scanner\.claude\skills\sealed-scan. Não troque.

PARTE 3 - TESTES (só nas pastas atualizadas)
1. MYP, em myp-arbitrage-scanner:
python myp_arbitrage_scanner.py --editions "Perfect Order" --max-products 20 --tcg-source tcgcsv --threshold 30 --min-price 50 --delay 1.5 -o results/teste-perfect-order-DATA.xlsx
python myp_summary.py results/teste-perfect-order-DATA.xlsx --type daily -o results/teste-perfect-order-DATA.md

2. CardTrader, em card-trader-scanner:
python cardtrader_scanner.py --sets por --threshold 0.30 --max-consecutive-misses 40 --output outputs/teste-por-DATA.xlsx
python cardtrader_postprocess.py --input outputs/teste-por-DATA.xlsx --output outputs/teste-por-DATA-relatorio.xlsx
Se o primeiro sair com código 20 a 23 e tiver criado o arquivo, rode o segundo mesmo assim.

3. Liga, em liga-pokemon-scanner (abre o Chrome):
python src/collect_liga_live.py --sets PRE --max-cards 5

4. Selados em inglês, em sealed-arbitrage-scanner (abre o Chrome):
python run_liga_local.py --categorias 10 --max-por-categoria 3 --no-refresh-refs --no-analise

5. Selados em português, em ptbr-sealed-scanner (abre o Chrome):
python run_liga_local.py --categorias 10 --max-por-categoria 3 --no-refresh-refs
Nos testes 4 e 5 os preços de venda podem estar velhos e nada sair verde. Aqui só quero ver se a leitura da Liga funciona.

6. COMC, em scanner-comc (abre uma janela de navegador):
Este comando confere os sets e devolve a lista original no fim, mesmo se a conferência falhar:
PowerShell (conferir sets): $o = 'comc_scanner\comc_set_slugs.json'; $d = Get-Date -Format 'yyyy-MM-dd_HHmmss'; $antes = "results\slugs-antes-$d.json"; try { Copy-Item $o $antes -ErrorAction Stop; try { python -m comc_scanner validate-slugs } finally { Copy-Item $o "results\slugs-conferidos-$d.json" -ErrorAction Continue; Copy-Item $antes $o -Force -ErrorAction Continue; if ((Get-FileHash $o).Hash -eq (Get-FileHash $antes).Hash) { 'LISTA RESTAURADA' } else { 'LISTA NAO VOLTOU' } } } catch { "CONFERENCIA FALHOU: $_" }
Depois rode sempre este, mesmo que o anterior tenha falhado, travado ou passado do tempo (antes, espere ele terminar ou feche-o):
PowerShell (garantir lista): $o = 'comc_scanner\comc_set_slugs.json'; git diff --quiet -- $o; if ($LASTEXITCODE -ne 0) { $antes = Get-ChildItem results\slugs-antes-*.json | Sort-Object Name | Select-Object -Last 1; if ($antes) { Copy-Item $antes.FullName $o -Force }; git diff --quiet -- $o }; if ($LASTEXITCODE -eq 0) { 'LISTA IGUAL' } else { 'LISTA DIFERENTE' }
Se aparecer "LISTA DIFERENTE", não rode a coleta da COMC e me avise.
Diga o resultado dos quatro sets: 151, Platinum, HeartGold SoulSilver e Silver Tempest.
Este faz a coleta e só gera a tabela do arquivo que ela criou:
PowerShell (coleta da COMC): $ini = Get-Date; python -m comc_scanner scan --sets "Base Set" --era vintage --max-pages 1 --paginas-salvas data/pricecharting; "Codigo da coleta: $LASTEXITCODE"; $novo = Get-ChildItem results\comc_deals_vintage_2*.json -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $ini } | Sort-Object LastWriteTime | Select-Object -Last 1; if ($novo) { python comc_summary.py $novo.FullName -o "results\teste-comc-$(Get-Date -Format 'yyyy-MM-dd_HHmmss').md" } else { 'SEM COLETA NOVA' }

7. eBay, em ebay-arbitrage-scanner. Antes, confira que o serviço pago está desligado:
PowerShell (rota paga): $l = @(Get-Content config.yaml -ErrorAction SilentlyContinue | Where-Object { $_ -match '^\s*paid_page_fallback\s*:' }); if ($l.Count -eq 1 -and $l[0] -match '^\s*paid_page_fallback\s*:\s*false\s*(#.*)?$') { 'ROTA PAGA DESLIGADA' } else { 'NAO RODE' }
Só continue se aparecer "ROTA PAGA DESLIGADA". Se não, pule o eBay, não mude o config.yaml e me avise.
python main.py --group 3 --max-pages 1 --max-cards 25 --paginas-salvas data/pricecharting --out results/teste-ebay-DATA.json --csv data/teste-ebay-DATA.csv
Nesta primeira vez, "FALTARAM PREÇOS" ou "NÃO CONSEGUI OS PREÇOS" é o esperado.

8. Integrado, em integrated-scanner. Só rode se MYP e CardTrader foram atualizados:
python run_integrated.py --sets PFO --sources myp,ct --myp-max-products 5

Depois, rode git status --porcelain --untracked-files=no em cada pasta e avise se algum teste mudou arquivo. Não desfaça.

PARTE 4 - RESPONDA E PARE
Em português simples: uma linha por teste (funcionou, veio incompleto ou falhou) e a tabela de cada um como saiu, com os avisos do topo. Zero oferta sem aviso é resultado válido.
Diga o caminho completo dos dois arquivos abrir.html, o da COMC e o do eBay, e PARE. Não continue sozinho.

PARTE 5 - SÓ QUANDO EU ESCREVER "salvei"
Eu abro até 3 links de cada abrir.html no Chrome, confiro a moeda USD e salvo com Ctrl+S, tipo "Página da web, somente HTML", na mesma pasta do abrir.html. Vale por 24 horas.
Quando eu escrever "salvei", repita as coletas e gere as tabelas:
- COMC: rode de novo o comando "coleta da COMC" do teste 6. Ele já gera a tabela.
- eBay: rode de novo o comando "rota paga" do teste 7. Só com "ROTA PAGA DESLIGADA", repita a coleta do teste 7 com uma DATA nova e depois:
python ebay_summary.py ARQUIVO_JSON -o results/teste-ebay-DATA.md
ARQUIVO_JSON é o caminho que esta coleta imprimir em "Artefato JSON". Se ela não imprimir, ou o arquivo não existir, diga "sem coleta nova" e não gere a tabela.
Mostre as tabelas, quantas páginas salvas foram lidas e o motivo de cada uma recusada. Como salvei poucas, "FALTARAM PREÇOS" para as outras cartas é normal.
```
