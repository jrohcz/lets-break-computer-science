# 18 · Čas v registrech

**Mac mini začal příběh. Původní proces skončil. Staré Lenovo pokračovalo z 192 bajtů a jiný proces na Macu příběh dokončil.** Všech 175 vygenerovaných tokenů včetně konce sekvence souhlasí s nepřerušeným během. Na obou strojích už byl dostupný stejný model.

15. prosince 2026 · Mac mini s Apple Silicon (arm64) a Lenovo ThinkCentre M92p Tiny (Ivy Bridge, x86-64, jedno jádro, AVX1), propojené přímo přes Ethernet. Výchozí [experiment 15C](https://github.com/jrohcz/lets-break-computer-science/tree/f2ea39fe7bd89f082b699689bcc4e44f4792bf36/15-zero-os-x86-datacenter), beze změny vah a slovníku. Zdrojový kód, obraz, data a ověření jsou přiložené. Experiment 18 je lokální označení.

## Kde přesně si počítače předaly slovo

| Poslední část textu v daném kroku | Kdo ji dopočítal | Nová ID | Soubor po kroku |
|---|---|---:|---:|
| *… She said, "I'm playing with my toys!"* | Mac, první proces | 109 | [192 B](results/story/1-mac.e18) |
| *… The little girl was so happy. She ran around the room,* | Lenovo | 43 | [252 B](results/story/2-lenovo.e18) |
| * playing with her toys and having lots of fun. She was so happy that she had found something so special.* | Mac, nový proces | 23 | [283 B](results/story/3-mac.e18) |

Ani uprostřed věty se text znovu netokenizuje. Vstup měl 20 ID včetně začátku sekvence. Z prvních 129 viditelných ID jich model už 128 zpracoval. Poslední vydané ID čeká na vstupu jako začátek dalšího kroku.

- **V souboru** zabere 128 × 11 bitů právě 176 B. Dvanáctibajtová hlavička obsahuje značku a verzi, CRC32 vah, počet zpracovaných ID a poslední vydané ID. Následuje historie a 4 B kontrolního součtu souboru. Celkem 192 B.
- **Ve výpočtu** představuje platná část K a V pro tuto historii 128 × 6 vrstev × 2 pole × 128 souřadnic × 4 B = 786 432 B. To je přesně 4 096násobek velikosti souboru v tomto bodě. Přepočet stojí čas a po obnově model znovu používá K a V. Soubor předpokládá stejný model, pořadí operací, pozice od nuly a deterministický výběr maxima.
- **Po síti** jde 176 B v požadavku na obnovu a poslední ID v požadavku na pokračování. Dvě hlavičky po 24 B dávají v součtu 224 B směrem k Lenovu. Potvrzení a první odpověď mají dohromady 96 B. Jde o aplikační data obnovy, bez IP, UDP, Ethernetu, předchozího nahrání modelu a pomocných kontrol. Soubor se na klientu rozbalí. Přímý přenos celého K a V jsme časově neporovnávali.

V prvním běhu [handoff.py](handoff.py) po ukončení procesu na Macu Lenovo přepsalo obě pole K a V i pracovní kopii a začalo od pozice nula. Při návratu proběhlo stejné vymazání a nový proces na Macu dostal pouze známá ID. Na pěti referencích proběhlo také jednosměrné předání po 1, 7, 30, 64 a 96 nových tokenech. Z 593 referenčních tokenů tak po předání dopočítalo Lenovo 395. Výsledek souhlasil u všech pěti textů. Na obou koncích šesti přenosů se shodlo všech 144 dvojic CRC32 platných K a V. Mezi architekturami porovnáváme kontrolní součty a ID, přímo na Lenovu každý platný bajt.

Druhý běh s [continue18.py](continue18.py) rozdělil práci do tří samostatných spuštění včetně řídicího programu. Spojovaly je jen uvedené soubory a předem dostupné váhy. Pevná šířka čtyři zde nepotřebuje kalibraci. [Záznam prvního běhu](results/handoff.json) obsahuje i text po částech, ID a kontrolní součty. [Ověření](verify.py) dekóduje všechny tři soubory a porovnává je s tímto záznamem.

## Co se dá vynechat

Když je minulost známá, potřebujeme z ní jen to, co změní budoucí výsledek. Tady má tato myšlenka z pokusů 13 a 14 dva konkrétní důsledky.

1. **Konec šesté vrstvy jde pro známé tokeny vynechat.** Další token z ní přečte pouze K a V. Stačí vstupní normalizace, projekce K a V a rotace K podle pozice. Dotaz, čtení pozornosti, výstupní projekce a obě matice dopředné sítě šesté vrstvy už nemohou ovlivnit následující token. Ušetří se průchod přes 1 081 344 ze 7 077 888 ternárních vah na pozici (15,28 %). V prvních pěti vrstvách tyto výstupy potřebuje vrstva následující. Referenční postup už vynechával čtení slovníku.
2. **Známé časové pozice lze zpracovat současně.** Jeden bajt vah zvolí jednu z 243 kombinací pětice tritů. Připravíme pro ni rovnou vektor čtyř nebo osmi výsledků pro různé pozice. V každé souřadnici zůstává stejné pořadí sčítání. Pozornost čte pouze pozice do aktuálního kroku včetně. Platí to i tehdy, když v paměti existují pozdější klíče. Neznámý další token dál čeká na předchozí.

[lanes.inc](lanes.inc) obsahuje vektorovou tabulku, [replay.c](replay.c) pořadí výpočtu, přepínač variant a měření. [build.py](build.py) přebírá smyčku pozornosti i původní krok přímo z přiložené verze 15C. Rozlišení plánu a skutečně provedených bloků ověřuje druhá implementace v Pythonu.

## Co měříme na čipu

Pro stejná ID a stejný jediný požadavek porovnáváme pět variant v jednom běžícím obrazu. Každá řádka níže je medián sedmi měření v milisekundách. Poslední sloupec je medián sedmi párových poměrů 0 / AUTO.

| Známá ID | 0 · krok 15C | 1 · zkrácená vrstva | 4 · čtveřice | 8 · osmice | AUTO | Zrychlení |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0,923 | 0,795 | 1,203 | 2,749 | 0,795 | 1,16× |
| 5 | 4,553 | 3,920 | 2,457 | 2,876 | 2,053 | 2,22× |
| 64 | 61,202 | 51,685 | 21,685 | 25,374 | 21,687 | 2,82× |
| 128 | 128,461 | 107,157 | 46,866 | 54,255 | 46,857 | 2,74× |
| 192 | 201,549 | 166,218 | 75,506 | 86,545 | 75,503 | 2,67× |
| 254 | 273,071 | 226,106 | 107,187 | 121,714 | 107,163 | 2,55× |

[Celých 21 délek v CSV](results/measurements.csv) · [735 jednotlivých měření s historií](results/run1/pairs.jsonl) · [výsledky hypotéz](results/metrics.json) · [plán před měřením](PLAN.md) s lokálním otiskem, bez nezávislého časového razítka.

**Čtyři porazily osm.** Při šířce čtyři zabírají čtyři tabulky po 256 místech dohromady 16 KiB. Největší pole průběžných součtů potřebuje dalších 16 KiB. Při šířce osm se oba rozměry v bajtech zdvojnásobí. M92p má 32 KiB L1D. To nabízí možné vysvětlení, ke změření příčiny by byly potřeba další varianty nebo hardwarové čítače. Plánovač mezi délkami 1 až 255 osmičku nikdy nevybral. Pro pět tokenů ušetřil čas kombinací jedné čtveřice a jednoho samostatného kroku. Pevná čtyřka zpracovala jeden plný blok a druhý s jedinou obsazenou pozicí.

### Předem určené podmínky

- **H1 vyšla.** Na každé z osmi měřených délek od 64 do 254 je medián párových poměrů času mezi 2,55× a 2,82×. Hranice byla 1,5×.
- **H2 vyšla.** Součet mediánů AUTO je 554,399 ms. Součet nejlepších pevných variant pro každou délku je 555,501 ms. Podíl 99,80 % splnil limit 110 %. AUTO může kombinovat různé šířky. Na délkách 1, 2, 7, 8, 16, 31, 63, 64, 96, 136 a 224 bylo pomalejší než nejlepší pevná varianta, nejvýše o 0,22 %. U tak malých rozdílů nerozlišujeme příčinu od rozptylu měření.
- **H3 vyšla.** Pro stejné délky jako v H1 je medián párového poměru energií 0 / AUTO podle Intel RAPL Package mezi 2,59 a 2,97. Při 128 známých ID klesl medián z 1 234,5 na 442,3 mJ, zhruba o 64 %. Měří se energie procesorového pouzdra během výpočtu. Chybí čekání mezi dotazy, zbytek počítače i Mac. Krátká měření jsou kvantovaná, někdy i nulová. U jediného ID byl medián AUTO mírně vyšší.
- **Kontrola stavu vyšla.** V základní sadě 21 délek × 5 variant × 7 opakování souhlasilo 311 377 920 z 311 377 920 porovnaných bajtů. Patří sem i opakovaná kontrola referenčního postupu proti vlastnímu snímku. [Změna jednoho bitu v ID na pozici 11](results/run1/negative.json) vedla ke 197 996 rozdílným bajtům. V doplňkové [kontrole všech délek 1 až 255](results/coverage/lengths.jsonl) nová ID, čtveřice a AUTO proti původnímu kroku přidaly dalších 401 080 320 shodných bajtů. Použila se původní kalibrace. Počty zahrnují opakovaná porovnání.

### Kolik stojí výběr

Při [kalibraci](results/run1/tune.json) čip změří každé obsazení bloku šíře 1, 4 nebo 8 na pozicích 0 a 192 na samostatných umělých ID. Po zahřátí bere medián tří běhů. Plánovač interpoluje cenu mezi těmito body a za 192 ji drží konstantní. Dynamické programování složí nejlevnější posloupnost pro danou délku. Čas plánování je v každém měření AUTO.

Jednorázová kalibrace stála **345,633 ms a 3,240 J**. S ní vychází součet pro jeden průchod 21 délkami z mediánů na 900,032 ms. Pevná čtyřka vychází na 555,909 ms bez kalibrace. Proto jednoduchý klient používá čtyřku. Většinu výhody přináší samotná změna výpočtu.

Pořadí délek a režimů je promíchané s pevným seedem. Čtyři opakování používají text z referencí, tři nezávisle vygenerovaná ID. Před každou variantou se aktivní K a V přepíšou vzory 0xa5 a 0x5a a pozice se vrátí na nulu. Uložení referenční kopie, přepis paměti a následná kontrola jsou mimo měřený interval. Váhy zůstávají načtené. TSC se převádí nominální frekvencí 2 900 MHz. Jde o měření jednoho stroje a jednoho modelu.

## Jak dlouho čekal člověk

Doplňkový [test přes kabel](wire.py) začíná se stejnou známou posloupností 128 ID a jedním očekávajícím ID, připraveným modelem a vymazaným kontextem. Měří Mac od zahájení volání do přijetí prvního nového tokenu. Každý postup proběhl jednou na zahřátí a devětkrát v náhodném pořadí. Ve všech případech se shodovalo první nové ID i platné K a V po jeho výpočtu.

| Postup v témže obrazu E18 | Aplikační požadavky | Medián do prvního nového tokenu |
|---|---:|---:|
| Původní postup klienta 15C, token po tokenu | 129 | 169,44 ms |
| Jedna zabalená historie, původní výpočet | 2 | 130,91 ms |
| Jedna zabalená historie, AUTO | 2 | 49,29 ms |

Změna počtu požadavků zkrátila medián o 38,5 ms. Dalších 81,6 ms připadá na změnu výpočtu při stejném počtu požadavků. Celkový poměr mediánů je 3,44×. [Syrový záznam](results/wire.json) obsahuje také zahřívací kolo označené −1. Čekání nezahrnuje start procesu na Macu, tokenizaci, kalibraci, přemazávání paměti ani pomocné žádosti o kontrolní součty.

**Průběžné generování** na původním obrazu dalo [593 správných ID při 839,0 tok/s](results/original.json). Po restartu do E18 dalo [593 správných ID při 821,6 tok/s](results/rebooted.json). Jde o součet tokenů dělený součtem časů jejich streamování přes pět referencí bez zpracování promptu. Pokles 2,1 % je pozorování z jednoho průchodu před a po restartu. Příčina zůstává otevřená.

## Meze výsledku

- Model M92P_BITNET_V1 má 7 877 760 parametrů. Jeho soubor má 2 267 088 B. CRC32 `0x2a9820a4` se počítá z obsahu za 64bajtovou hlavičkou, SHA-256 z celého souboru. Při shodné historii a vahách výsledek závisí i na aritmetice a pravidlu výběru dalšího ID. Náhodné vzorkování by k přesnému pokračování vyžadovalo také stav generátoru náhodných čísel.
- Ukázali jsme jeden dostačující popis pokračování. Důkaz minimální velikosti ani shoda všech logitů z toho neplyne. Aktivní model dál potřebuje paměť a zkušební obraz navíc obsahuje referenční kopii K a V. Rezidenci v L3 jsme přímo neměřili.
- Všechny varianty výkonového testu běžely bez OS. Z testu nelze oddělit vliv systému oproti Linuxu. Zrychlení obnovy se týká známých tokenů. Výsledek nepředpovídá výkon většího modelu.
- Soubor `.e18` obsahuje čitelnou historii ID. CRC zachytí chybu přenosu. Klient i UDP služba jsou určené pro jeden laboratorní počítač a přímé spojení. Na stroji je současně jediný kontext.

## Ověření a opakování

Všechny příkazy se spouštějí v tomto adresáři. Archiv obsahuje původní zdroje, export modelu, klienta a oba obrazy PXE. K ověření dat stačí Python 3.9 nebo novější. Ověřená sestava používala Python 3.9.6 a Apple clang 21.0.0 na arm64. Žádné instalování balíčků.

```sh
shasum -a 256 -c MANIFEST.sha256
python3 -B verify.py
python3 -B build.py --host-only
build/host upstream/m92p_bitnet_v1.bin check
python3 -B verify.py --host
```

První kontrola přepočte metriky ze záznamů, ověří pořadí, obsah vstupů a plány bloků. S přepínačem `--host` se navíc přepočítají texty a kontrolní součty. Pro sestavení nových obrazů slouží `python3 -B build.py`. Jiná verze překladače může změnit jejich otisky. Původní běh je vázaný na otisk v [boot.txt](results/boot.txt). [Přenos obrazu](results/transfer.log) a [odpověď aplikace včetně modelu](results/boot-model.log) jsou oddělené kontroly.

### Pokračování bez Lenova

```sh
python3 -B continue18.py --target mac --read results/story/1-mac.e18 --count 70 --out test-mac.e18
cmp test-mac.e18 results/story/3-mac.e18
```

### Předání přes kabel

Tato trojice potřebuje běžící M92p s obrazem E18 a nahraným modelem. Prostřední příkaz použije a pak vyčistí jediný kontext na Lenovu. Cílové soubory musejí mít nová jména.

```sh
python3 -B continue18.py --target mac --prompt 'Once upon a time, a little girl found a very old computer in a box.' --count 109 --out a.e18
python3 -B continue18.py --target lenovo --read a.e18 --count 43 --out b.e18
python3 -B continue18.py --target mac --read b.e18 --count 70 --out c.e18
cmp a.e18 results/story/1-mac.e18
cmp b.e18 results/story/2-lenovo.e18
cmp c.e18 results/story/3-mac.e18
```

### Nové měření na běžícím uzlu

`python3 -B link18.py` jen ověří experiment a model. Po novém startu s prázdnou RAM použij `python3 -B link18.py --load` pro nahrání modelu a regresi. Obraz `build/time18.pxe` má 87 896 B a identifikátor služby `0x183a0001`. Původní `build/stock.pxe` má 38 552 B. Ověřené přímé spojení vede z `10.92.0.1` na `10.92.0.10` přes UDP port 9292. Balíček nespouští restart ani nemění nastavení hostitele.

```sh
python3 -B benchmark.py run2 7
python3 -B handoff.py handoff2.json
python3 -B wire.py wire2.json handoff2.json
python3 -B sweep.py coverage2
```

Tyto příkazy vytvoří nové záznamy v `results/`. Kalibraci provede první z nich. `verify.py` je pevně navázaný na přiloženou sadu `run1`. V `pairs.jsonl` značí `mode` 0, 1, 4, 8 nebo 9 (AUTO). `blocks` uvádí počty bloků šířky 1, 4 a 8. Přípona `_us` označuje mikrosekundy a `_uj` mikrojouly. Jednotlivé položky `stream` v `handoff.json` mají postupně ID, tiky TSC, čas výpočtu v ns, energii pouzdra a jader v nJ a čas přijetí od startu streamu v ns.
