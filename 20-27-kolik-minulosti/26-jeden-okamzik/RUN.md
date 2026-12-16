# Reprodukce 26

Příkazy se volají z adresáře 26. Udrž složky 20 až 26 vedle sebe jako v archivu. Pro kontrolu stačí standardní knihovna Pythonu na stroji little-endian.

```sh
python3 -B verify26.py
```

Program přepočítá počty, pořadí a všechny vztahy mezi třídami. Používá úplné řady budoucích odpovědí z E24, pro dolní mez i řezy z E25. Soubory těchto dvou předchozích pokusů mají vlastní ověřovače. `verify25.py --rebuild` znovu spočítá všechny řezy z původních odpovědí. `verify26.py` porovná Verilog i zapojení uložené v `results/pair_marked.json.z` a `results/pair_own.json.z`. U každého provede také dvě záporné kontroly s obrácenou lokální tabulkou v kopii zapojení.

## Překlad a kontrola

```sh
python3 -B together.py
python3 -B circuits26.py
python3 -B wire26.py --san
python3 -B wire26.py --capture
```

`together.py` spojuje dvojice přechodů ze stejné soustavy čísel jako E25. Výsledek kontroluje samostatně dosazením celých odpovědí pro každý společný konec po každém kroku. Při jednom samostatném bitu musí dvojice 00, 01 mít stejný účinek a totéž platí pro 10, 11. Při společné události vyžadujeme úplnou čtveřici. Mezi oběma bity nevzniká žádný uložený stav. Prvních deset kroků se počítá normálně, po jedenáctém už bylo doručeno dvanáct voleb. Dokončení nastane po sedmnácté události.

Opakování syntézy vyžaduje [izolované prostředí z 22](../22-jeden-pohyb/RUN.md). Stejně jako v E25 překladač voláme s `synth_ice40 -top bit25 -nobram`. Název hlavního modulu zůstává kvůli společné kontrole výstupních sítí. Příklady uvádějí použitou cestu k Pythonu Homebrew.

```sh
/opt/homebrew/bin/python3 -B circuits26.py --synth --fresh
```

U verze s vyznačenou fází máme celkem 15 volných bitů pro kontrolu jediného přechodu, tedy 32 768 možností. Jde o osm bitů současného zápisu, pět bitů vnějšího času a dvě volby. U samostatné verze je to deset stavových a dvě vstupní hodnoty, tedy 4 096 případů. Některé vzory se z počáteční nuly nikdy neobjeví, přesto u nich ověřujeme shodu s popisem.

## Na obou CPU

Záznamy `{arm,x86}-pair_{marked,own}[-late].z` jsou bloky zlib. Po rozbalení dostaneme 8 192 skupin po 32 paralelních cestách. Každý sloupec v 32bitovém slově náleží jednomu vstupnímu proudu. V rámci skupiny je nejprve dvojice signálů „připraveno“ a „had“. Následuje vždy osm nebo deset slov s hodnotami všech Q po události a další dvojice signálů. Celkem tedy 18 dvojic a 17 celých stavů na každou historii. Vše je little-endian. Vstupy můžeš přesně obnovit pomocí `pulses` ve `wire26.py`. Číslo proudu udává volby od nejvyššího bitu po nejnižší v **pořadí přenosu**. Při porovnání s původním modelem vracíme každou volbu na její původní pozici.

V kontrolním běhu `late` je přiváděná druhá hodnota při jedenácté události vždy nula. Správná hodnota se objeví na druhém vodiči při dvanácté. Při zbylých událostech dostává tento vodič pravidelně proměnlivý vzor nezávislý na příběhu. Zapojení, které pozná čas samo, nemá zvenčí číslo kroku ani značku souběhu. Pro každou ze dvou variant se ověřuje správný průchod i průchod s řízeným opožděním.

Na čerstvě spuštěném společném obrazu `build/event24.pxe` z [adresáře 24](../24-kdy-zmizela-minulost/RUN.md) použij po skončení měření 25 příkaz `python3 -B silicon26.py --live` a poté `python3 -B relay26.py --live`. Oba musí proběhnout dříve, než se nahrají tabulky 24. Vyžadují výhradní přístup k danému laboratornímu uzlu a nové cílové cesty. Záznamy obsahují stav před prvním a po posledním požadavku. Na tomto obrazu není žádný model. Potom lze spustit měření 24. Souhrn vzniká přes `python3 -B verify26.py --record`.

## Přenos mezi stroji

[Předání](PREDANI.md) se ověřuje také v `verify26.py`. Dodatečná kontrola skutečného kódu vloženého do stránky vyžaduje Node.js bez externích balíčků. Příklady příkazů jsou místní.

```sh
python3 -B portable.py
python3 -B relay26.py --node
node test-page.js
node receiver-cli.js 0000 0010000000
node receiver-cli.js results/messages/before.e26 01
node receiver-cli.js results/messages/after-01.e26 000000
node receiver-cli.js results/messages/after-01.e26 010000
```

`receiver-cli.js` funguje i v prázdné složce se souborem `Dva-bajty.html`. První argument jsou čtyři hexadecimální číslice v pořadí bajtů souboru nebo jméno dvoubajtového souboru. Druhý argument obsahuje zbývající volby v pořadí přenosu. V místě společné dvojice musí být zadány obě nebo žádná. `test-page.js` přehraje ovládací prvky obou větví a všech 1 023 uložení a načtení v jednoduché napodobenině prostředí stránky. Neověřuje vzhled v konkrétním prohlížeči.

`python3 -B relay26.py --local` spustí stejný postup s místním překladem v C, bez spojení s Lenovem, v dočasné složce. `python3 -B merges26.py --mac` ověří oba sliby z původních řádků na Macu. Pro nová reálná měření spusť `python3 -B merges26.py --live` **ještě s původním modelem na obrazu E21** po `model24.py --live`. `relay26.py --live` následuje až na obrazu 24, jak je uvedeno výše. Na archivační kopii žádný živý pokus nespouštěj.
