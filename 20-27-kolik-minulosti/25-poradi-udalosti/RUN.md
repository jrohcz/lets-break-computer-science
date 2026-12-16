# Reprodukce 25

Příkazy se volají z adresáře 25 se sousedními experimenty. Pro běžnou kontrolu není potřeba síť, syntéza ani konkrétní počítač. Archivní manifest je vhodné kontrolovat před lokálními překlady.

```sh
python3 -B verify25.py
python3 -B verify25.py --rebuild
```

První příkaz potřebuje standardní knihovnu Pythonu s little-endian pořadím. Přepočítá optima nad uloženými počty, nezávislé schéma výpočtu od druhého konce, celé výstupní řady zvolených pořadí, serializované přechody, vstupní Verilog, funkce skutečných hradel a všechny změřené průběhy. Druhý navíc sestaví pomocí Clangu dva nezávislé výpočty a přímo z odpovědí znovu odvodí i každé vstupní číslo certifikátu.

## Všechny pevné permutace bez průchodu každou z nich

Množina S určuje, které původní pozice už přišly. Její maska používá nejvyšší bit 17 pro `Once` a nejnižší bit 0 pro ` box`. Označme w(S) počet různých řad odpovědí pro všechny možné hodnoty zatím přijatých bitů. Každá řada zahrnuje všechny hodnoty dosud nepřijatých bitů ve společném pořadí. Budoucí rozhodující otázka je stále stejná. Výpočet celých řad není nutný pro každý krok.

Známe-li rozdělení pro S, vyberme j ∈ S. Třídu pro S bez j určuje přesně uspořádaná dvojice čísel tříd pro j = 0 a j = 1. Dvě dřívější řady se shodují právě při shodě obou částí. Úplná množina začíná dvěma různými výsledky. Od ní lze vyřazovat jednotlivé pozice v libovolném pořadí.

[cuts.c](cuts.c) bere postupně všechny výběry vyřazených pozic, nejprve v rostoucím, podruhé v klesajícím pořadí. Každá podmnožina vznikne v každém průchodu právě jednou. V obou průchodech se musejí shodovat všechny počty. Čísla dvou potomků jsou zabalená přímo ve 32bitovém klíči. Při shodě adresy v pomocné tabulce musí souhlasit celý klíč, jinak se zkouší další volné místo. Nejde o porovnání pouhých otisků. I při 14 známých bitech je nejvýše 2¹⁴ přiřazení, při 15 už zbývají jen tři neznámé bity a nejvýše 2⁸ různých osmibitových řad. Typ u16 stačí pro všechna čísla tříd na této úloze. Dokončení obou průchodů vyžaduje 2 × (3¹⁸ − 2¹⁸) zpracovaných dvojic.

`results/cuts.u16` má v pořadí podle masky S všech 262 144 hodnot w(S). Pro srozumitelnou nezávislou kontrolu [direct.c](direct.c) sestaví celých 256 výstupních bitů každé řady u všech 43 758 množin velikosti deset. Řadí je po plných 32 bajtech. Při nejvýše 260 možnostech přímo vyzkouší každé rozšíření na jedenáct pozic. V [přímém protokolu](results/direct.txt) je vždy maska, počet tříd a pak osm dvojic pozice a počet tříd po jejím přidání. Na konci jsou počty desítek a výjimek.

Pro minimum největšího řezu postupujeme od prázdné množiny. Každá poslední přijatá pozice i ∈ S mohla přijít po S bez i. Označíme-li minimum dosavadního maxima M a minimum součtu L, získáme

```text
M(∅) = L(∅) = w(∅) = 1
M(S) = max(w(S), min M(S bez i))
L(S) = w(S) + min L(S bez i)
```

Obě minima jsou přes i ∈ S. Uložením nejlepší předchozí množiny získáme konkrétní pořadí. Při požadavku minimálního součtu mezi nejlepšími maximy znovu počítáme L a povolíme jen w(S) ≤ 261. Pouhé lámání shody v prvním výpočtu by optimální součet nezaručilo. Opačný průchod od plné množiny nezávisle znovu ověří oba výsledky.

## Zdrojová data a syntéza

```sh
python3 -B orders.py --build
python3 -B orders.py --san
python3 -B arrive.py
python3 -B net25.py
python3 -B wire25.py --san
python3 -B wire25.py --capture
```

Volba `--san` používá AddressSanitizer a UndefinedBehaviorSanitizer. Soubory `*.e25` mají čtyři bajty značky, osmnáct bajtů pořadí a dvacet počátků intervalů v u16. Dále jsou vždy dva absolutní cíle v u16 na každý stav, včetně smyček na konci. Příjemce bez samostatného času začíná nulou, při příchodu bitu d nahradí číslo s hodnotou u16 od bajtu 62 + 4s + 2d. Předposlední stav dává ` was`, poslední ` had`, ostatní ještě čekají. K samotnému přehrání stačí tento formát a žádné znalosti o síti nebo textu.

Pro zopakování samotné syntézy je potřeba [izolovaná instalace Yosys ze složky 22](../22-jeden-pohyb/RUN.md). Příklad používá původní Python Homebrew 3.14.

```sh
/opt/homebrew/bin/python3 -B circuit25.py --synth
/opt/homebrew/bin/python3 -B net25.py --fresh
```

Syntéza běží s `synth_ice40 -top bit25 -nobram`. Běžná kontrola používá uložené sítě `results/{marked,own,natural}.json.z`. U každé obsahuje zlib komprimovaný JSON vstupní vodiče, všechny čtyřvstupové tabulky v pořadí závislostí, tři vstupy každého klopného obvodu (data, synchronní nulování, povolení) a oba výstupy. Výchozí stav je nula. Registr se synchronním nulováním při aktivním R přebírá nulu, registr s povolením při neaktivním E drží obsah. Ostatní při události převezmou D. Vstupy bez dané funkce mají nastavenou odpovídající konstantu. Extrakce ověřuje společnou hranu a všechny typy použitých buněk. Kontrola převrací také záměrně jeden vstup registru a jeden výstup, obojí jen v místní kopii. Volba `--capture` u `net25.py` by přepsala původní síť novou optimalizací. K běžné kontrole není potřeba.

## Samostatné přehrání na obou CPU

Na Macu i na M92p vyhodnocujeme přímo jednotlivá hradla. Jedna pozice 32bitového slova patří vždy nezávislé historii. Po dosazení současných vstupů se nejprve spočítá celé kombinační zapojení, potom se současně změní všechny uchovávané bity Q. Číslo kroku z měřicího cyklu smí do zapojení jen u varianty `marked`. Očekávané Q odvozujeme samostatně z tabulky budoucích odpovědí.

Soubory `results/{arm,x86}-*.z` obsahují 8 192 skupin po 32 cestách. Každá skupina má 19 dvojic slov pro signály připravenosti a odpovědi. Mezi nimi je vždy devět nebo jedenáct slov po přijetí právě jednoho vstupu. Slova jsou u32 little-endian. Tato data dovolují znovu porovnat každý bit každé cesty s předpovědí. Pořadí čísel označuje skutečně přijímané proudy. Až permutace přiřazuje každou pozici proudu původní pozici v příběhu.

Pro nové živé měření po čerstvém společném startu [E24](../24-kdy-zmizela-minulost/RUN.md) a před nahráním dat E24 na výhradně používaném M92p se spouští `python3 -B silicon25.py --live` z adresáře 25. Nové záznamy vyžadují prázdné cílové cesty. Na stejném obrazu se nejprve dokončí i E26 a až poté se nahrají tabulky E24. Stav před i po vlastním měření potvrzuje, že ještě nepřišel ani bajt z nich. Souhrn vzniká přes `python3 -B verify25.py --record`. Všechny síťové zprávy jsou pomocná měřicí infrastruktura. Bajty přenášené mezi dvěma CPU ani prostředky simulátoru hradel se neztotožňují s pamětí samotného obvodu.
