# Texto para atualizar os scanners do PC

**Para que serve:** atualiza no PC as cópias dos 8 scanners e do manual, de uma vez, e faz um teste pequeno em cada scanner. Se algo só existir no PC, ele para e avisa.

**Como usar:** copie o bloco abaixo inteiro (botão de copiar no canto do bloco) e cole numa conversa nova do Claude no PC, aberta na pasta `C:\Users\mathe`. Alguns testes abrem o Chrome: não feche a janela.

**O que deve aparecer:** uma linha por pasta, uma linha por teste e o caminho de dois arquivos `abrir.html`. Aí ele para e espera você salvar as páginas e escrever "salvei".

Versão de 24/12/2026. Mudou em relação à de 22/12: a cópia dos selados vai para uma pasta nova a cada vez e a troca não grava por cima de nada, a conferência dos sets da COMC trabalha numa cópia e nunca grava na lista original, a coleta da COMC só roda se essa conferência terminar com "LISTA IGUAL", o eBay só roda se o próprio comando confirmar a rota paga desligada, as coletas do MYP, do CardTrader, da Liga, da COMC e do eBay gravam cada uma numa pasta só dela, os selados gravam a nota numa pasta só da coleta, o teste do CardTrader fica pulado por enquanto, e refazer uma coleta interrompida não mexe no arquivo que permite continuar a anterior, e cada tabela só sai da coleta feita na hora. O teste da Liga usa a opção `--state`, que só existe depois do liga-cards-scanner #66: este texto só vale com ele já na main. Os comandos são testados em `tooling/test_roteiro_pc.py`. O que mudou nos scanners em 22/12 está no [registro da revisão](2026-12-22-revisao-dos-scanners.md).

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
- Para refazer a coleta do MYP, do CardTrader, da Liga, da COMC ou do eBay, rode o mesmo comando de novo: ele cria outra pasta. Não apague nem reaproveite a anterior.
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
PowerShell (guardar cópia e restaurar): function Ler-Hash($p) { $h = (Get-FileHash $p -ErrorAction Stop).Hash; if (-not $h) { throw "nao consegui conferir $p" }; $h }; $nomes = 'us_reference.json','us_reference_onepiece.json','set_meta.json','set_meta_onepiece.json'; $copia = 'results/copia-antes-de-atualizar-' + (Get-Date -Format 'yyyy-MM-dd_HHmmss') + "-$(Get-Random)"; $h = @{}; $foi = @(); try { if (@(Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" -ErrorAction Stop | Where-Object { $_.CommandLine -match 'run_liga_local|run_all_sources|sealed|build_us_reference|build_set_meta|watchdog' }).Count) { throw 'o scanner esta rodando agora' }; New-Item -ItemType Directory $copia -ErrorAction Stop | Out-Null; git checkout-index "--prefix=$copia/git/" -- data/us_reference.json data/us_reference_onepiece.json data/set_meta.json data/set_meta_onepiece.json; if ($LASTEXITCODE -ne 0) { throw 'o git nao entregou a versao dele' }; foreach ($n in $nomes) { $h[$n] = Ler-Hash "$copia/git/data/$n" }; foreach ($n in $nomes) { Move-Item "data/$n" "$copia/$n" -ErrorAction Stop; $foi += $n }; foreach ($n in $nomes) { Move-Item "$copia/git/data/$n" "data/$n" -ErrorAction Stop }; foreach ($n in $nomes) { if ((Ler-Hash "data/$n") -ne $h[$n]) { throw "$n mudou durante a troca" } }; git diff --quiet HEAD -- data/us_reference.json data/us_reference_onepiece.json data/set_meta.json data/set_meta_onepiece.json; if ($LASTEXITCODE -ne 0) { throw 'o git nao confirmou a troca' }; "COPIA OK: $copia" } catch { "COPIA FALHOU: $_"; foreach ($n in $foi) { try { if ((Test-Path "data/$n") -and (Ler-Hash "data/$n") -eq $h[$n]) { Move-Item "data/$n" "$copia/git/data/$n" -ErrorAction Stop }; Move-Item "$copia/$n" "data/$n" -ErrorAction Stop } catch { "NAO VOLTOU: $n esta em $copia" } } }
Ele tira os arquivos de data para a pasta da cópia e põe a versão do git no lugar, sem gravar por cima de nada. Se algo mudar no meio, ele desfaz a troca. Se aparecer "COPIA OK", continue no passo c. Se não, inclusive se o comando for interrompido, pare nessa pasta, não rode git restore por conta própria e me diga o que apareceu: o que não voltou para data está na pasta results\copia-antes-de-atualizar mais nova.

Ao terminar, mostre uma linha por pasta: atualizada, já estava em dia ou parou (e por quê).

PARTE 2 - SÓ OLHAR
- Liste as tarefas agendadas do Windows que rodam algum scanner: nome, se está ativa e próxima execução.
- Se existir C:\Users\mathe\.claude\skills\sealed-scan\SKILL.md, diga se é igual ao da pasta sealed-arbitrage-scanner\.claude\skills\sealed-scan. Não troque.

PARTE 3 - TESTES (só nas pastas atualizadas)
1. MYP, em myp-arbitrage-scanner. Este comando coleta numa pasta só dele e gera a tabela do que gravou ali. "COLETA INCOMPLETA" quer dizer que a tabela, se sair, é parcial: me avise.
PowerShell (coleta do MYP): try { $pasta = "results/coleta-myp-$(Get-Date -Format 'yyyy-MM-dd_HHmmss')-$(Get-Random)"; New-Item -ItemType Directory $pasta -ErrorAction Stop | Out-Null; "PASTA DO MYP: $pasta"; python myp_arbitrage_scanner.py --editions "Perfect Order" --max-products 20 --tcg-source tcgcsv --threshold 30 --min-price 50 --delay 1.5 -o "$pasta/myp.xlsx"; $cod = $LASTEXITCODE; "Codigo da coleta: $cod"; if ($cod -ne 0) { 'COLETA INCOMPLETA' }; if (Test-Path -LiteralPath "$pasta/myp.xlsx") { python myp_summary.py "$pasta/myp.xlsx" --type daily -o "$pasta/tabela.md"; if ($LASTEXITCODE -ne 0) { throw 'a tabela falhou' } } else { 'SEM COLETA NOVA' } } catch { "COLETA FALHOU: $_" }

2. CardTrader, em card-trader-scanner. PULE ESTE TESTE POR ENQUANTO: não rode o comando abaixo e não o adapte. Ele usa a pasta de estado real (%LOCALAPPDATA%\CardTraderScanner), limpa os preços guardados e pode deixar o set "por" fora das minhas coletas por 7 dias. Escreva "CardTrader: pulado, falta a pasta de estado separada" e siga para o teste 3. Também coleta numa pasta só dele; a planilha leva a data e a hora no nome porque o arquivo que permite continuar uma coleta fica numa pasta comum, com esse nome. "COLETA INCOMPLETA" vale como no MYP; com "SEM TABELA", a coleta parou no meio: me avise.
PowerShell (coleta do CardTrader): try { $nome = "coleta-cardtrader-$(Get-Date -Format 'yyyy-MM-dd_HHmmss')-$(Get-Random)"; $pasta = "outputs/$nome"; New-Item -ItemType Directory $pasta -ErrorAction Stop | Out-Null; "PASTA DO CARDTRADER: $pasta"; python cardtrader_scanner.py --sets por --threshold 0.30 --max-consecutive-misses 40 --output "$pasta/$nome.xlsx"; $cod = $LASTEXITCODE; "Codigo da coleta: $cod"; if ($cod -ne 0) { 'COLETA INCOMPLETA' }; if (-not (Test-Path -LiteralPath "$pasta/$nome.xlsx")) { 'SEM COLETA NOVA' } elseif ($cod -in 0, 20, 21, 22, 23) { python cardtrader_postprocess.py --input "$pasta/$nome.xlsx" --output "$pasta/$nome-relatorio.xlsx"; if ($LASTEXITCODE -ne 0) { throw 'a tabela falhou' } } else { 'SEM TABELA' } } catch { "COLETA FALHOU: $_" }

3. Liga, em liga-pokemon-scanner (abre o Chrome). Coleta numa pasta só dele e mostra a tabela sozinho. "COLETA INCOMPLETA" vale como no MYP. Se o programa disser que não conhece --state, o liga-pokemon-scanner não está atualizado: pule e me avise, não rode sem essa opção.
PowerShell (coleta da Liga): try { $pasta = "runs/coleta-liga-$(Get-Date -Format 'yyyy-MM-dd_HHmmss')-$(Get-Random)"; New-Item -ItemType Directory $pasta -ErrorAction Stop | Out-Null; "PASTA DA LIGA: $pasta"; python src/collect_liga_live.py --sets PRE --max-cards 5 --csv "$pasta/liga_offers.csv" --state "$pasta/estado.json"; $cod = $LASTEXITCODE; "Codigo da coleta: $cod"; if ($cod -ne 0) { 'COLETA INCOMPLETA' }; if (-not (Test-Path -LiteralPath "$pasta/liga_offers.csv")) { 'SEM COLETA NOVA' } } catch { "COLETA FALHOU: $_" }

4. Selados em inglês, em sealed-arbitrage-scanner (abre o Chrome). A nota com a tabela vai para uma pasta só desta coleta. "COLETA INCOMPLETA" ou "SEM NOTA": me avise. Se aparecer "uma coleta de selados esta aberta", pule este teste e me avise. "a nota falhou" depois de "Codigo da coleta: 0" pode querer dizer só "leu, mas nada serviu para a tabela": me mostre a mensagem e não rode outro programa.
PowerShell (coleta dos selados): try { if (@(Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" -ErrorAction Stop | Where-Object { $_.CommandLine -match '\b(run_liga_local|run_all_sources|build_us_reference|build_ebay_reference|build_sold_reference|build_set_meta|sealed_arbitrage_scanner|watchdog)\.py' }).Count) { throw 'uma coleta de selados esta aberta' }; $pasta = "snapshots/coleta-selados-$(Get-Date -Format 'yyyy-MM-dd_HHmmss')-$(Get-Random)"; New-Item -ItemType Directory $pasta -ErrorAction Stop | Out-Null; "PASTA DOS SELADOS: $pasta"; $antes = @(Get-ChildItem results -Filter 'unified_*' -Name -ErrorAction SilentlyContinue); python run_liga_local.py --categorias 10 --max-por-categoria 3 --no-refresh-refs --no-analise --no-snapshot; $cod = $LASTEXITCODE; "Codigo da coleta: $cod"; if ($cod -ne 0) { 'COLETA INCOMPLETA'; 'SEM NOTA' } else { $nova = @(Get-ChildItem results -Filter 'unified_*' -Name -ErrorAction Stop | Where-Object { $antes -notcontains $_ }); if ($nova.Count -ne 1) { throw 'nao sei qual pasta e desta coleta' }; "COLETA LIDA: results/$nova"; python -c "import pathlib, sys; sys.path.insert(0, 'scripts'); import snapshot, snapshot_friendly; snapshot.OUT_DIR = pathlib.Path('$pasta'); sys.argv[1:] = ['--scan-dir', 'results/$nova']; snapshot.main(); snapshot_friendly.main()"; if ($LASTEXITCODE -ne 0) { throw 'a nota falhou' } } } catch { "COLETA FALHOU: $_" }

5. Selados em português, em ptbr-sealed-scanner (abre o Chrome). Vale o mesmo do teste 4.
PowerShell (coleta dos selados em pt): try { if (@(Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" -ErrorAction Stop | Where-Object { $_.CommandLine -match '\b(run_liga_local|run_all_sources|build_us_reference|build_ebay_reference|build_sold_reference|build_set_meta|sealed_arbitrage_scanner|watchdog)\.py' }).Count) { throw 'uma coleta de selados esta aberta' }; $pasta = "snapshots/coleta-selados-$(Get-Date -Format 'yyyy-MM-dd_HHmmss')-$(Get-Random)"; New-Item -ItemType Directory $pasta -ErrorAction Stop | Out-Null; "PASTA DOS SELADOS: $pasta"; $antes = @(Get-ChildItem results -Filter 'unified_*' -Name -ErrorAction SilentlyContinue); python run_liga_local.py --categorias 10 --max-por-categoria 3 --no-refresh-refs --no-snapshot; $cod = $LASTEXITCODE; "Codigo da coleta: $cod"; if ($cod -ne 0) { 'COLETA INCOMPLETA'; 'SEM NOTA' } else { $nova = @(Get-ChildItem results -Filter 'unified_*' -Name -ErrorAction Stop | Where-Object { $antes -notcontains $_ }); if ($nova.Count -ne 1) { throw 'nao sei qual pasta e desta coleta' }; "COLETA LIDA: results/$nova"; python scripts/snapshot.py --scan-dir "results/$nova" --out-dir "$pasta"; if ($LASTEXITCODE -ne 0) { throw 'a nota falhou' } } } catch { "COLETA FALHOU: $_" }
Nos testes 4 e 5 os preços de venda podem estar velhos e nada sair verde. Aqui só quero ver se a leitura da Liga funciona.

6. COMC, em scanner-comc (abre uma janela de navegador):
Este comando confere os sets numa cópia da lista; a lista original não é gravada, mesmo se ele falhar, travar ou for interrompido:
PowerShell (conferir sets): function Ler-Hash($p) { $h = (Get-FileHash $p -ErrorAction Stop).Hash; if (-not $h) { throw "nao consegui conferir $p" }; $h }; try { $o = 'comc_scanner/comc_set_slugs.json'; $pasta = "results/conferencia-comc-$(Get-Date -Format 'yyyy-MM-dd_HHmmss')-$(Get-Random)"; New-Item -ItemType Directory $pasta -ErrorAction Stop | Out-Null; $h = Ler-Hash $o; Copy-Item $o "$pasta/sets.json" -ErrorAction Stop; if ((Ler-Hash "$pasta/sets.json") -ne $h) { throw 'a copia saiu diferente' }; python -c "import functools, pathlib, sys; import comc_scanner.__main__ as m; m.Scanner.validate_slugs = functools.partialmethod(m.Scanner.validate_slugs, catalog_path=pathlib.Path('$pasta/sets.json')); sys.exit(m.main())" validate-slugs; "Codigo da conferencia: $LASTEXITCODE"; if ((Ler-Hash $o) -eq $h) { 'LISTA IGUAL' } else { 'LISTA MUDOU' } } catch { "CONFERENCIA FALHOU: $_" }
Só rode a coleta se aparecer "LISTA IGUAL". Se aparecer "LISTA MUDOU" ou "CONFERENCIA FALHOU", ou se o comando for interrompido, pule a coleta e me avise.
Diga o resultado dos quatro sets: 151, Platinum, HeartGold SoulSilver e Silver Tempest.
Este faz a coleta numa pasta só dela e gera a tabela do último arquivo que ela gravou ali. "COLETA INCOMPLETA" quer dizer que a tabela, se sair, é parcial: me avise.
PowerShell (coleta da COMC): try { if (@(Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" -ErrorAction Stop | Where-Object { $_.CommandLine -match 'comc_scanner' }).Count) { throw 'o scanner esta rodando agora' }; $pasta = "results/coleta-comc-$(Get-Date -Format 'yyyy-MM-dd_HHmmss')-$(Get-Random)"; New-Item -ItemType Directory $pasta -ErrorAction Stop | Out-Null; python -c "import dataclasses, pathlib, sys; import comc_scanner.__main__ as m; ler = m.load_settings; m.load_settings = lambda: dataclasses.replace(ler(), results_dir=pathlib.Path('$pasta')); sys.exit(m.main())" scan --sets "Base Set" --era vintage --max-pages 1 --paginas-salvas data/pricecharting; $cod = $LASTEXITCODE; "Codigo da coleta: $cod"; if ($cod -ne 0) { 'COLETA INCOMPLETA' }; $novo = @(Get-ChildItem -LiteralPath $pasta -Filter 'comc_deals_vintage_2*.json' -ErrorAction Stop | Sort-Object Name); if ($novo.Count) { python comc_summary.py $novo[-1].FullName -o "$pasta/tabela.md"; if ($LASTEXITCODE -ne 0) { throw 'a tabela falhou' } } else { 'SEM COLETA NOVA' } } catch { "COLETA FALHOU: $_" }

7. eBay, em ebay-arbitrage-scanner. Este comando confere que o serviço pago está desligado e só então coleta, numa pasta só desta coleta:
PowerShell (coleta do eBay): $rota = ''; $rota = python -c "import yaml; c=yaml.safe_load(open('config.yaml',encoding='utf-8')); print('DESLIGADA' if isinstance(c,dict) and c.get('paid_page_fallback') is False else 'LIGADA')"; if ($LASTEXITCODE -eq 0 -and "$rota" -ceq 'DESLIGADA') { 'ROTA PAGA DESLIGADA'; try { $pasta = "results/coleta-ebay-$(Get-Date -Format 'yyyy-MM-dd_HHmmss')-$(Get-Random)"; New-Item -ItemType Directory $pasta -ErrorAction Stop | Out-Null; "PASTA DO EBAY: $pasta"; python main.py --group 3 --max-pages 1 --max-cards 25 --paginas-salvas data/pricecharting --out "$pasta/ebay.json" --csv "$pasta/ebay.csv"; $cod = $LASTEXITCODE; "Codigo da coleta: $cod"; if ($cod -ne 0) { 'COLETA INCOMPLETA' } } catch { "COLETA FALHOU: $_" } } else { 'NAO RODEI: rota paga ligada ou nao conferida' }
Se aparecer "NAO RODEI", pule o eBay, não rode main.py por fora deste comando, não mude o config.yaml e me avise.
"COLETA INCOMPLETA" vale como no MYP. Nesta primeira vez, "FALTARAM PREÇOS" ou "NÃO CONSEGUI OS PREÇOS" é o esperado.

8. Integrado, em integrated-scanner. Só rode se MYP e CardTrader foram atualizados. Este comando não roda se houver uma coleta do CardTrader aberta, porque as duas dividem o mesmo limite de acesso. Se aparecer "NAO RODEI", pule este teste, não rode run_integrated.py por fora deste comando e me avise.
PowerShell (integrado): try { if (@(Get-CimInstance Win32_Process -Filter "Name LIKE 'python%'" -ErrorAction Stop | Where-Object { $_.CommandLine -match 'cardtrader_scanner|op_scanner' }).Count) { throw 'ha uma coleta do CardTrader aberta' }; python run_integrated.py --sets PFO --sources myp,ct --myp-max-products 5; "Codigo da coleta: $LASTEXITCODE" } catch { "NAO RODEI: $_" }

Depois, rode git status --porcelain --untracked-files=no em cada pasta e avise se algum teste mudou arquivo. Não desfaça.

PARTE 4 - RESPONDA E PARE
Em português simples: uma linha por teste (funcionou, veio incompleto ou falhou) e a tabela de cada um como saiu, com os avisos do topo. Zero oferta sem aviso é resultado válido.
Diga o caminho completo dos dois arquivos abrir.html, o da COMC e o do eBay, como a coleta de agora mostrou em "FALTA SALVAR". Se uma delas não mostrou, diga "sem lista nova" e o motivo, e não me passe o abrir.html antigo.
Depois PARE. Não continue sozinho.

PARTE 5 - SÓ QUANDO EU ESCREVER "salvei"
Eu abro até 3 links de cada abrir.html no Chrome, confiro a moeda USD e salvo com Ctrl+S, tipo "Página da web, somente HTML", na mesma pasta do abrir.html. Vale por 24 horas.
Quando eu escrever "salvei", repita as coletas e gere as tabelas:
- COMC: só se a conferência do teste 6 mostrou "LISTA IGUAL", rode de novo o comando "coleta da COMC" do teste 6. Se mostrou "LISTA MUDOU" ou "CONFERENCIA FALHOU", pule e me avise. Ele já gera a tabela.
- eBay: rode de novo o comando "coleta do eBay" do teste 7 e depois:
python ebay_summary.py ARQUIVO_JSON -o PASTA_DO_EBAY/tabela.md
PASTA_DO_EBAY é a que esta coleta mostrou em "PASTA DO EBAY". ARQUIVO_JSON é o caminho que esta coleta imprimir em "Artefato JSON". Se ela não imprimir, ou o arquivo não existir, diga "sem coleta nova" e não gere a tabela.
Mostre as tabelas, quantas páginas salvas foram lidas e o motivo de cada uma recusada. Como salvei poucas, "FALTARAM PREÇOS" para as outras cartas é normal.
```
