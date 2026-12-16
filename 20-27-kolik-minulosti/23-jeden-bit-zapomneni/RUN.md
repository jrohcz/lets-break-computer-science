# Reprodukce 23

Vedle této složky zachovej `20-sest-bitu-minulosti` a `22-jeden-pohyb`. Začni kontrolou manifestu celého archivu. Následující příkazy se volají z adresáře 23.

## Bez připojeného zařízení

```sh
python3 -B verify23.py
```

Stačí standardní knihovna Pythonu. Skript ověří otisk plánu, dosadí skutečné hodnoty všech zaznamenaných slov a odpovědí ze dvou obrazů, překontroluje přípravu počátků, algebraické vztahy a odvození zapojení. Poté zopakuje samostatný důkaz funkce sítě, zkontroluje odmítnutí tří záměrných změn a ověří další velikosti. Test předčasného konce je součástí ověření měření.

Přepočet důkazu pro 64 možností a druhé konstrukce pro obecné N lze pustit zvlášť.

```sh
python3 -B law.py
python3 -B family.py
python3 -B net23.py
```

První program ověří 16 384 místních případů. Pro každou vrstvu, součet a cíl zkusí dva zápisy. Při nulovém rozdílu jsou oba stejné, při nenulovém mají obě hodnoty vybraného bitu. To jsou všechny údaje, které mohou rozhodnutí ovlivnit. Dále ověří obě možnosti u každé z 57 trojic. Obecný důkaz posloupnosti viz [README](README.md) a [RODINA](RODINA.md).

## C a skutečné zapojení po syntéze

```sh
python3 -B build23.py --san
python3 -B build23.py --pxe
```

První příkaz testuje C s AddressSanitizer a UndefinedBehaviorSanitizer. Hostitelská kontrola porovná obsah slova a odpověď na vstup 284 po každém z 45 824 kroků. Druhý příkaz sestaví i obraz pomocí prostředků z E20. Jiná verze překladače může změnit otisk. Překlady doporučujeme spouštět na kopii archivu.

Při opakování syntézy se používá společná izolovaná instalace Yosys ze [složky 22](../22-jeden-pohyb/RUN.md). Samotná kontrola připravené sítě ji nepotřebuje.

```sh
/opt/homebrew/bin/python3 -B circuit.py --synth
/opt/homebrew/bin/python3 -B net23.py --fresh
```

Uprav cestu k Pythonu podle prostředí. Sestavení používá `synth_ice40 -top future -nobram`. Soubor `results/lut.json.z` obsahuje po rozbalení zlib úplné vstupy, výstupy, dvojice Q a D registrů a zapojení i pravdivostní tabulky každého hradla. Při extrakci byla ověřena společná hrana všech registrů. Nástroj `net23.py --capture` přepíše archivní data novým překladem. Pro pouhou kontrolu ho nepoužívej.

**Jak lze ověřit 2⁶⁴ slov bez jejich výčtu**

1. Z přesných 16bitových tabulek hradel odvoď afinní výrazy nad spodními 63 bity tam, kde to lze. Pro každé takové hradlo ověř lokální rovnici ve všech přípustných bodech. Pokud se výraz odvodit nedá, použij původní hradlo.
2. Na cestě k D se objevuje šest parit a jejich jedna další lineární kombinace. Dosadíme každou ze 64 hodnot a, obě vrstvy a všech 64 cílů. Pro každý případ ponecháme všech 63 přímých vstupů jako nezávislé proměnné. To připouští i více možností, než je fyzicky konzistentních s dosazeným a. Redukovaný uspořádaný binární rozhodovací diagram ověří funkci každého vstupu D. V jediné větvi závislé na stávajícím pivotu je jeho nový obsah vždy nula a nový horní bit je negací starého pivotu. Tím není třeba kopírovat popis hardwaru řádek po řádku.
3. Na cestě k odpovědi je hodnost spodních lineárních forem 11. Zvolíme šest požadovaných parit a pět nezávislých dílčích hodnot. Přidáme horní bit. Každý ze 197 vodičů na hranici před spojením s otázkou má úplnou tabulku 4 096 případů. Kontrola ověří, že při stejném a a b nezáleží na žádném z pěti zbylých údajů. Pak stačí 128 možností a 2 048 otázek. Všech 11 výstupů se pro každou kombinaci porovná s měřením E20. Rezervovaná ID 0 až 3 mají v obvodu nulový výstup, do množiny 2 044 otázek nepatří.
4. V kopii v paměti zkusíme převrátit tabulku před prvním spodním bitem, horním bitem a prvním výstupem čtečky. Každá změna musí být odhalena. Analýza řezu využívá strukturu tohoto konkrétního výstupu syntézy. Jiná optimalizace může funkci zachovat a změnit místo vhodné pro kontrolu.

## Měření na vyhrazeném stroji

Původní běh navazuje na konec měření E22. Při jeho opakování zachovej zdrojová data pro kontrolu, pro nové záznamy použij v pracovní kopii dosud neobsazené výstupní cesty. Na stejném stroji s výhradním přístupem nejprve musí doběhnout `bench22.py --live` a `loops.py --live` z E22. Na nezměněném obrazu E22 následuje `python3 -B old.py --live`. Zde se z posledního zápisu E22 postupně provedou dva stejné seznamy voleb. Teprve pak je potřeba čerstvý obraz `build/event23.pxe` s nulovým stavem. Poslední část se spouští pomocí `python3 -B silicon23.py --live`. Na původním stroji vrátil obraz identifikátor `0x23004001`. Načítání vah odpadá.

Snímání dvou polovin slova probíhá po ustálení bez jiné souběžné změny stavu. Příprava počátků se liší, navazující seznam je vždy tentýž. V měření se fyzické slovo čte zvenku pro kontrolu. Zpětná vazba neurčuje obsah příští volby. Zdrojovou i cílovou identitu určuje výhradně řádek odpovědí. Pokud by člověk chtěl vidět také diagnostiku slova, šlo by o jinou otázku.
