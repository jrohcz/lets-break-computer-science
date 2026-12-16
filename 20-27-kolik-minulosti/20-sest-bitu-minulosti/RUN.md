# Reprodukce E20

Složka obsahuje zdroje, vstupy, záznamy a sestavené obrazy pro konkrétní laboratorní počítač. Offline část používá standardní knihovnu Pythonu. Nativní kód v této verzi byl přeložen Clangem na arm64 macOS. Ověření souborů a opakování výpočtu jsou dvě různé kontroly.

## Bez připojeného počítače

Spouštěj ze složky experimentu. Nejprve ověř manifest.

```sh
shasum -a 256 -c MANIFEST.sha256
python3 -B verify.py
python3 -B reader.py 0 284
python3 -B reader.py 28 284
```

Čtečka používá pouze `reader.py` a `rules.e20`. Očekávané výstupy jsou 1981 a 387. Rozhraní zadává čísla ID, slovní převod je v `prior/vocab_list.json`. `verify.py` čte uložené běhy, znovu odvozuje třídy, kontroluje dolní meze, celý rozhodovací strom, formuli a důkaz, všechna srovnání výsledných ID i výpočet statistik. Pro nové měření nech původní záznamy nedotčené.

```sh
python3 -B repeat.py
python3 -B build20.py --pxe
```

První příkaz přeloží kontrolu i s AddressSanitizer a UndefinedBehaviorSanitizer, zopakuje všechna porovnání a následně s běžným překladem spočte i celou matici na hostiteli. Druhý vytvoří `build/audit.pxe` a `build/one.pxe`. Výstup překladu jinou verzí překladače se může lišit. Před novým překladem proto ověř manifest originálního balíčku. Při shodném překladu `verify.py` prověří i otisky obrazů, pokud jsou přítomny.

## Na původním samostatném laboratorním M92p

Obrazy jsou svázané s konkrétním procesorem, rozvržením paměti, síťovým adaptérem a izolovanou linkou jako u 15C. Nespouštěj na běžném pracovním počítači. Žádné automatické řízení napájení ani přístupové údaje zde nejsou. Následující příkazy předpokládají již zvolený a nabootovaný správný obraz. Každý potřebuje výhradní přístup k experimentu. `one` a `audit` nejprve ověří identifikaci, načtou model a ověří pět příběhů.

1. Na původním 17 s modelem spusť `python3 -B original.py new17.jsonl`.
2. Po samostatném spuštění `audit.pxe` spusť `python3 -B bench.py audit new-audit.json` a `python3 -B bench.py bench new-audit.jsonl`.
3. Po samostatném spuštění `one.pxe` spusť `python3 -B bench.py one new-one.json`, `python3 -B bench.py grid new-sky.jsonl` a `python3 -B observe.py new-observe.jsonl`.

Výstupy vznikají pod `results/`. Nové běhy při měření kontrolují odpovědi vůči stejným referencím. `grid` umí navázat po celých řádcích. Na pomalém přechodu mezi obrazy vyčkej na novou verzi. Samotné dokončení TFTP neprokazuje, že stroj už vykonává nový výpočet.

## Původ zdrojů

- [Experiment 17 ve verzi 90fcd1b](https://github.com/jrohcz/physics-to-silicon/tree/90fcd1bd4a344475f033e7d5e414ba033961b184/17-cortical-rup-silicon) dodal modelové operace, varianty, přímou kopii, síťový základ a ověřovač RUP. `source17/upstream.sha256` je původní soupis celého experimentu. Z něj jsou zkopírovány a kontrolovány tři použité soubory. Číslované úseky jsou v `build20.py`. Ve verzi bez banky se její deklarace, kopírování i konstrukce vynechávají. Pro RUP se přebírají údaje klauzulí, propagace a kontrola kroků se zmenšenými kapacitami, nová úloha se vytváří místně.
- [Experiment 15C](https://github.com/jrohcz/lets-break-computer-science/tree/f2ea39fe7bd89f082b699689bcc4e44f4792bf36/15-zero-os-x86-datacenter) dodal model s CRC32 `0x2a9820a4` za 64B hlavičkou, slovník, referenční výstupy, klienta a sestavení. Z E18 přebíráme převod explicitního pořadí AVX na vektory Clangu a `1-mac.e18`. Prvních 19 ID je společný prefix. E19 určil zúženou množinu 16 vstupů. `prior/answers19.jsonl` slouží jako záznam původu.
- Zařazené zdrojové soubory a SHA-256 umožňují opakování nezávislé na budoucím stavu větve main. Samotné lokální otisky nejsou nezávislým časovým razítkem.
