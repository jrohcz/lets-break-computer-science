# Reprodukce 27

## Hned vyzkoušet

Pro samostatnou kontrolu čtyř hlavních čísel spusť `python3 -B jen_odpovedi.py`. Skript se obejde bez ostatních modulů, z celé řady potřebuje jen původní odpovědi. Můžeš jej spustit jinde s cestou k `and-farmer.u16` jako argumentem.

Čísla pozic jdou od 1 pro `Once` po 18 pro ` box`. V celém osmnáctibitovém čísle je první pozice nejvyšší bit. Hodnota 0 označuje variantu 4, hodnota 1 variantu 20. Parametry čtečky jsou šířka, výchozí číslo a seznam pozic k přepnutí.

```sh
python3 -B reader.py 18 8 8 15
python3 -B reader.py 18 9 8 15
python3 -B reader.py 19 9 8 15
python3 -B reader.py 14 90 18
python3 -B reader.py 14 416 18
```

První trojice začíná historií 8 nebo 9. Stroj s 18 přepínači i stroj s 19 přepínači ukáže při témže vstupu totéž slovo. Při změně odpovědi je na druhém stroji vidět navíc změna uloženého bitu na místě 18, tedy číselný přírůstek nebo úbytek 262 144. V obou případech se jako vstup předává jen číslo historie, světlo si druhý stroj rozsvítí ze stejného pevného pravidla. U posledních dvou příkazů jsou první čísla 90 a 416 identifikátory tříd ze slovníku pro jednu opravu. Týkají se historií 513 a 2 571.

Pro použití v čisté složce stačí `reader.py` a buď `wires.e27` pro libovolně mnoho oprav, nebo `once.e27` pro jedinou opravu. Čtečka pracuje bez vah modelu a bez připojení k síti.

## Úplná kontrola bez zařízení

```sh
python3 -B verify27.py
```

Python se standardní knihovnou, little-endian. Ponech složky 20 až 27 vedle sebe jako v archivu. Kontrola načte původní měření 24 a znovu odvodí třídy dvěma postupy. Křížově kontroluje také číslo 782 a konkrétní předání v pokusu 26. Ověří všechny odečty na obou CPU i výsledky syntézy. Výpočet nepoužívá síť. Jen přepínačem `--pending` vznikne omezená předběžná kontrola bez Lenova. Tu nelze zaznamenat jako úplný výsledek.

### Soubory a číslování

- `past.py` používá pevné [pořadí otázek](../24-kdy-zmizela-minulost/ONE-MORE-PLAN.md). Hodnoty 284 a 364 převádí na 0 a 1. Soubory čísel jsou little-endian.
- `answer.e27` obsahuje původní měření ve 32 768 B. U historie x se čte bit x mod 8 v bajtu s indexem ⌊x/8⌋. Tento přímý zápis se používá při kontrole. V cílovém obrazu je ověřena jeho nepřítomnost v této souvislé podobě.
- `once.e27` obsahuje pro každý ze 10 832 stavů po třech bajtech. Bit 0 je odpověď nyní. Bit j je odpověď po opravě j. Stavy 7 a 31 mají všech devatenáct odpovědí stejných, samé nuly a samé jedničky. Používají se i po vyčerpání jediné opravy.
- `wires.e27` má pro každý ze 1 677 dvoucestných výběrů jedno číslo u32. Bity 0 až 10 a 11 až 21 jsou čísla levého a pravého vstupu, bity 22 až 26 index řídicího bitu od nuly, takže ` box` má index 0. Zbytek je nulový. Vodiče 0 a 1 mají pevnou hodnotu. Další výběry od čísla 2 čtou jen dřívější vstupy. Výsledek je na vodiči 1 678.
- `results/original.jsonl` obsahuje přehrání unikátních historií z okolí osmi počátečních případů do vzdálenosti dvou oprav. Počáteční případy jsou vybraní svědci, nejde o náhodný vzorek.
- `results/exchange.json` čte po každém úkonu vrácenou hodnotu slova, nový kontrolní odečet stejného slova a samostatný odečet odpovědi. V záznamu jsou i dva případy ztráty nejvyššího bitu. Ve zprávě pro jedinou opravu se z 8 193 stane 1. Aktuální výsledek je v obou případech „was“, změna pozice 1 dá „had“ a „was“. Ve zprávě pro opakované opravy se z historie 131 076 stane 4, což změní už aktuální odpověď.
- `results/{arm,x86}-{14,18,19}.z` jsou surové odpovědi komprimované zlib. Řádky stavu 14 mají 3 B ve formátu `once.e27`. U 18 a 19 je na každou historii 43 B. Prvních 19 bitů je ve stejném pořadí jako pro jedinou opravu. Následuje 324 dvojic v pořadí (1,1), (1,2), …, (18,18). Poslední bit v řádku je nula. Oba záznamy 18 a 19 mají shodné odpovědi. Obsahují výsledek, nikoli otisk celé cesty. Uvnitř měřicího zařízení se při těchto dávkách navíc kontrolují předepsané výsledné polohy, včetně návratu při dvojím stisku stejného tlačítka. Přímá měření vrácených stavů jsou zvlášť v `exchange.json`.

### Pevná zapojení a místní překlad

```sh
python3 -B past.py
python3 -B wires.py
python3 -B check_wires.py
python3 -B build27.py --san
python3 -B silicon27.py --local
```

První dva příkazy znovu odvodí vstupní soubory a porovnají je. Při čisté stavbě v pracovní kopii vytvoří chybějící tabulky `past.py --record` a `wires.py --write`. Příkaz `check_wires.py` načte uložené výstupy syntézy. Pro každý jednotlivý stisk a nečinnost nahradí každý signál vektorem jeho hodnot při všech 262 144 polohách. Porovná všech osmnáct nových bitů i výstup, případně vstup pro novou hodnotu lampy. Staré světlo u 19 nesmí mít vliv na výpočet. Pro kontrolu změní jednu tabulku na cestě do registru a jednu na cestě k výsledku, vždy jen v pracovní kopii. Obě chyby se musí projevit u každého návrhu.

Pro novou syntézu je potřeba [prostředí pokusu 22](../22-jeden-pohyb/RUN.md) a k překladu kódu pro CPU Clang. Na původním stroji byly provedeny i tyto kroky.

```sh
/opt/homebrew/bin/python3 -B wires.py --synth
python3 -B check_wires.py --fresh
python3 -B build27.py --pxe --capture
```

Pro první záznam síťových souborů v pracovní kopii se použije `check_wires.py --record`. Překlad obrazu sestaví také části síťové obsluhy z [původního kódu z pokusu 17](../20-sest-bitu-minulosti/source17/zero_os_cortical_rup.c). Clang hlásil dvě nepoužité položky `put_dec` a `rpc_total`. Obsah cílového obrazu je vázaný na konkrétní sestavení. Při změně verze překladače vždy použij samostatnou pracovní kopii. Porovnání hotového archivu nic nepřekládá.

## Pořadí skutečných měření

Pouze pro vyhrazený laboratorní M92p a novou sadu souborů měření. Skripty samy zařízení nerestartují.

1. Ještě na spuštěném modelu E21 po měřeních 24 a 26 zadej `python3 -B model27.py --live`. Po přehrání všech 1 088 historií se kontext vrací na nulu.
2. Po dokončení společného obrazu pro 24 až 26 spusť samostatný obraz `build/change.pxe` pro 27. Soubor `results/pxe-change.txt` zaznamenává čas předání a skutečný SHA-256 z nabídnuté kopie. Nový obraz nevyžaduje nahrát žádný model.
3. Na připojeném Macu použij `python3 -B silicon27.py --live`. Po kontrole identity, velikostí a prázdného stavu odešle jednotlivé zprávy a až dalším požadavkem volí opravu. Poté u všech počátečních stavů projde dávky odpovědí. Končí opět nulou. Závěrečný odečet provede `python3 -B readback.py --live cesta/k/boot.pxe` s cestou ke skutečně nabízenému souboru PXE. Spustí ještě jednou příklady 8 a 9, vrátí slovo na nulu a porovná obsah obrazu. Výsledek a obě sady odpovědí ověř přes `python3 -B verify27.py --record`.
4. Výsledná velikost samostatného obrazu na Lenovu je 52 160 B. Při měření posíláme pole pro stav ve dvou nebo třech bajtech, k nim patří samostatná měřicí obálka stejně jako v [26](../26-jeden-okamzik/PREDANI.md). Číslo 14, 18 nebo 19 označuje veřejnou variantu pravidla. Mezi následnými opravami se nepřepíná. V dávkách se počáteční slovo generuje ve zkušebním kódu a svěřuje přijímači. Do měření proměnlivého stavu nepočítáme výstupy diagnostiky ani pracovní paměť procesoru.
