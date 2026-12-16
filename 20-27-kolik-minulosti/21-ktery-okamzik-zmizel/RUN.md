# Reprodukce 21

Složky `20-sest-bitu-minulosti` a `21-ktery-okamzik-zmizel` musejí být vedle sebe. Příkazy se volají z adresáře 21. Archivní manifest ověř před sestavováním. Hotové záznamy zahrnují vstupy i vrácená ID, takže k jejich kontrole není potřeba původní počítač.

## Nejkratší kontrola

```sh
python3 -B verify21.py
```

Použije pouze standardní knihovnu Pythonu na stroji little-endian s dvoubajtovým `unsigned short`. Ověří oba plány, vstupy z E20, piloty a jejich průniky, počet tříd ze skutečných řádků, výběr obou sad otázek, všech 18 jednotlivých svědků i měření BOS, záporné kontroly, oba úplné průchody prefixy, časy, oba starty a všechny oddělující cesty na Macu i Lenovu. Porovnává přímo odpovědi. SHA-256 slouží pro identitu souborů. Součástí jsou změny v kopii důkazu a jednoho získaného ID v paměti, které ověřovač musí odmítnout.

Samostatně lze zkontrolovat opakování a úplný soubor listů.

```sh
python3 -B fresh.py
python3 -B repeat_witness.py
```

Při novém měření je průběžná kontrola dosud zapsaných bloků možná pomocí `python3 -B verify21.py --pending`. Tento režim nevytváří závěrečný souhrn a nenahrazuje úplnou kontrolu.

## Formáty

- `single/` pod `results/` má 64 bloků, každý 4 096 historií. Název souboru je první číslo historie v šestnáctkové soustavě. Řádky jsou po 62 hodnotách unsigned 16 little-endian v pořadí `single.json`. `65535` na prvním místě otázky znamená, že se žádný první token nepřidává.
- `pairs32/` má 42 bloků. Název je pořadové číslo bloku v šestnáctkové soustavě, tentokrát od nuly do `29`. Po zlib jde o 4 096 řádků po 32 hodnotách ve stejném formátu. Otázky určuje `pairs32.json`. Výsledný vektor jedné historie získáš spojením příslušných dvou řádků. Počítání odlišných řádků v Pythonu využívá množinu bajtových řetězců s přesným porovnáním obsahu.
- `pilot.u16` obsahuje po 2 044 hodnotách pro historie z `study.pilots()`. `after-*.u16` použijí `collect.pilots2()` a první ID z názvu. `star.u16` obsahuje jeden řádek po 62 hodnotách pro každou historii z `events.star()`. `residual.u16` má v pořadí seřazených kódů z dvojic v `residual.json` řádky pro 744 kandidátních pokračování.
- `separate.z` je strom v pořadí od kořene, zlib. Vnitřní uzel má dva bajty pro číslo otázky a počet větví. Následují dvojice výstupní ID v u16 a celý podstrom. ID musejí být přísně vzestupná. První bajt 255 označuje list, za ním tři bajty pro číslo historie. Na jedné cestě se žádná otázka neopakuje. Kontrola ověřuje i úplnost všech listů bez přebytečného konce. Výběr [partition.c](partition.c) dává přednost dělení do různých skupin a opakovanému využití prvního tokenu. Platnost důkazu na této heuristice nezávisí.
- `leaves/` obsahuje zlib bloky po 512 případech z Lenova a poslední jediný případ. Po rozbalení jsou vždy tři bajty pro historii, jeden pro počet odpovědí a příslušná u16 v rostoucím pořadí sloupců na cestě. V `fresh/` je druhé měření Macu v opačném pořadí listů i otázek, pouze u16 v blocích po 2 048 listech a poslední jeden list. Hranice se rekonstruují ze stromu.
- `naive.txt` uvádí postupně číslo historie, dotaz, správný výstup, výstup při slepení všech vrstev, výstup při správném řezu a šest masek pozic s alespoň jedním rozdílem K,V v každé vrstvě. Maska používá bit p pro pozici p. `induction.txt` obsahuje číslo prvního listu v části, počet listů a počet různých ověřených předpon přiřazených tomuto rozsahu. Stejné údaje pro Lenovo obsahuje `tree.jsonl`. Uzlu délky k patří právě jeho první list, jehož index je dělitelný 2^(18−k).

## Nový propočet na hostiteli

Pro nové výsledky použij oddělenou kopii se založenou prázdnou složkou `results` a původními vstupy E20. Některé programy zakládají soubory výhradně v režimu nového souboru, jiné navazují na úplné bloky. Následující pořadí stačí pro nový výpočet. Při navazování v jiném adresáři znovu sestav závislé lokální programy.

```sh
python3 -B study.py
python3 -B events.py star
python3 -B collect.py first
python3 -B collect.py second
python3 -B residual.py pilot
python3 -B residual.py rank
python3 -B extend.py 2
python3 -B witness.py
python3 -B fresh.py --san
python3 -B fresh.py --run
python3 -B make21.py --pxe
python3 -B cross.py
```

Používáme Clang s vypnutou kontrakcí a rychlou přibližnou matematikou nepovolenou. Přepočet `make21.py --san` sestaví také `build/san21`, pro omezenou zkoušku lze volat `build/san21 ../20-sest-bitu-minulosti/prior/m92p_bitnet_v1.bin audit 0 128`. První pokus s větší hostitelskou alokací skončil signálem SIGKILL. Příčina nebyla určena. Pro zkoušky řezu a opakování jsme pak ponechali v referenčním poli prostor jen do indexu 20 a plnili jen potřebné části 0, 4 a 20. Shodu proti plné verzi kontroluje `residual.compact()`. Ověření s AddressSanitizer a UndefinedBehaviorSanitizer na omezených bězích i normální plné měření poté proběhly.

## Původní fyzický příjemce

Při novém fyzickém měření musí být M92p vyhrazený pro tento jediný experiment. První samostatné dvojice `python3 -B events.py device` se sbíraly ještě na obrazu E20 s jednou kopií a načteným modelem. Po přípravě čerstvého `build/cut.pxe` a ověření startu na M92p jsou příkazy následující.

```sh
python3 -B silicon.py boot
python3 -B silicon.py cases
python3 -B silicon.py tree
```

Příkaz `boot` nejprve ověřuje živý identifikátor `0x21001201`, načte stejný soubor s modelem jako E20, ověří pět příběhů a připraví obě trajektorie. Příkazy start nevyvolávají. Pro druhou část původního měření se po E22 a E23 znovu spustil shodný obraz v čistém stavu. Druhý záznam a samotné měření odpovědí vznikly takto.

```sh
python3 -B -c "from silicon import activate, RESULT; activate(RESULT/'chip2.json')"
python3 -B repeat_witness.py --live
python3 -B verify21.py --record
```

Do `results/pxe-cut.txt` a `results/pxe-cut-2.txt` se při každém nasazení uložil čas a SHA-256 skutečně nabídnutého obrazu. Souhrn očekává oba protokoly. Živý přenos používá stávající laboratorní propojení z E20. Program `repeat_witness.py` po přerušení zkontroluje dokončené bloky, před každou historií obnoví stejný počátek a při úspěšném konci vrátí kontext do nuly. Úspěch posledního bloku nenahrazuje kontrolu předchozích bloků.

Ve všech měřeních používáme jeden model a pevný pořádek sčítání. Přenesená tříbajtová událost bez veřejného textu a předem sdílených pravidel nestačí. Ani přesná tabulka pro tuto množinu zásahů neslouží jako plnohodnotný generátor jiných vět.
