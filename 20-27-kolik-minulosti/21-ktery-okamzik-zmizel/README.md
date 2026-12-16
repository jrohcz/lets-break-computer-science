# 21 · Který okamžik zmizel

**Jedno rozhodnutí z devatenácti smí zmizet úplně. Zbylých osmnáct může být potřeba do posledního bitu, ačkoli na obou koncích vidíme stejný text a stejný model.** Rozhoduje to, co člověku ještě dovolíme udělat.

[První plán](PLAN.md) · [Druhý plán](FOLD-PLAN.md) · [Přesné výsledky](results/summary.json) · [Otázky](results/single.json) · [Dodatky](results/pairs32.json) · [Kontrola](RUN.md)

## Co se odehrálo

Necháme model z 15C přečíst tento pevný vstup bez tečky.

> Once upon a time, a little girl found a very old computer in a box

Obsahuje 19 ID včetně počáteční značky BOS. Například `computer` zabírá tři ID. Při čtení **každého jednotlivého ID** může okolí nezávisle zvolit variantu 4 nebo 20 vytvořenou podle pokusu 17. Ani jedna nic nevypisuje. Po ` box` se vždy vracíme k původním vahám 0. Zůstává historie čtení. Až teď přijde otázka člověka. Přidá jedno vstupní ID nebo určenou dvojici a dostane jediné ID s nejvyšším skóre. Každá zkušební otázka začíná ze stejného okamžiku po slově ` box`.

Dvojici 4 a 20 jsme vybrali podle dat [E20](../20-sest-bitu-minulosti/README.md). Liší se výhradně v projekcích dotazu Wq. Proti nule se změnilo 680 a 674 bajtů. Ze skupiny se stejnými škálami dávaly při stálé variantě po celý text nejvíc různých odpovědí, 39 z 2 044. Jde o vybrané svědky, z nichž nelze odhadovat četnost podobného jevu v jazyce.

## Jeden rozhodující krok

Při prvním čtení používáme pořád čtyřku. Podruhé zvolíme dvacítku jen u ` girl` na pozici 8. Znak po značce BOS má pozici 1. Při otázce ` Everyone` (ID 1232) vychází poprvé ` else` (1498), podruhé ` said` (331). Na vstupu je v obou případech stále stejná věta. Přepnutí varianty u jediné části věty později změní odpověď.

Takové dvojice jsme našli pro **každé** z 18 míst za počáteční značkou. Ověřili jsme je na [starém obrazu 20](results/E20-pairs.jsonl) při obou volbách BOS i na [novém obrazu](results/observed.jsonl) dvěma způsoby obnovy. Každé rozhodnutí někdy vadí. Z toho samotného ale ještě neplyne potřeba osmnácti bitů současně.

### Proč lze zapomenout právě první volbu

Při BOS je v každé vrstvě jediná položka, které lze přiřadit pozornost. Dostane váhu jedna. Vlastní klíč K a hodnota V téže vrstvy se počítají bez závislosti na dotazu Q. Rozdíl ve Wq proto nemá kudy ovlivnit výsledek. Po první vrstvě dostaneme opět stejný vstup do další. Po všech šesti vrstvách máme na BOS týž kontext. Při dalších stejných volbách a veřejném textu jsou tedy výsledky stejné, ať přijde kterékoli povolené pokračování.

Na Macu jsme po této pozici porovnali [1 536 hodnot K a V](results/bos.txt) po jednotlivých 32bitových zápisech. Mezi variantami 0, 4 a 20 není ani jeden rozdíl. Varianta 1 mění i škály a dává oproti 0 celkem 1 278 odlišných hodnot, přestože bezprostřední výstupní ID zůstává stejné. Tyto odlišné vnitřní hodnoty samy nestačí jako důkaz odlišné budoucí odpovědi. Ověření stejného rámce BOS proběhlo také na Lenovu při přípravě obou krajních drah.

## Přesná šířka zprávy

Veřejný text, pravidla, okamžik předání i sada otázek jsou na obou stranách známé. Přenáší se pouze rozdíl mezi běhy. Počítáme pevnou šířku, bez časování a jiných vedlejších kanálů. Dvěma minulostem můžeme přiřadit stejný zápis právě tehdy, když dávají stejné ID na každou dovolenou otázku. Pro R různých řádků tedy stačí i je nutných ⌈log₂ R⌉ bitů.

| Dovolené otázky | Kolik minulostí jsme přímo prošli na Macu | Počet rozlišitelných případů | Přesná šířka |
|---|---:|---:|---:|
| 62 předem vybraných jednotlivých ID | 262 144 ze 262 144 | 27 727 | 15 bitů |
| Stejných 62 a dalších 32 dvojic | 172 032 ze 262 144 | alespoň 133 109 | 18 bitů |

První soubor vznikl z 128 zkušebních průběhů a všech 2 044 jednotlivých ID. Ponechali jsme 62 otázek, u nichž se někdy změnila odpověď v tomto vzorku. Následně jsme **všech 62** položili po každé z 262 144 historií. Celkem 16 252 928 ID. Jen jedna historie připadá na 9 464 tříd, největší zahrnuje 2 178 historií. Přesná hodnota 15 se týká právě těchto 62 jednotlivých vstupů. Pro všech 2 044 jednotlivých vstupů jsme tím prokázali mez 15 až 18 bitů.

Pro šestnáct počátečních ID ze staršího pokusu jsme vyzkoušeli navazující vstupy a v pilotu získali 744 proměnlivých dvojic. Na 320 dvojicích minulostí, které dosud vypadaly stejně, jsme vybrali [32 dodatečných otázek](results/pairs32.json). S nimi jsme přidávali bloky po 4 096 historiích. Po 41 blocích bylo různých řádků 129 953. Po 42. bloku se jejich počet dostal nad 2¹⁷ = 131 072. Tím byl požadavek na šířku rozhodnutý a další bloky nebyly potřeba.

**Horní mez je stále 18.** Počáteční značku přehrajeme vždy pod variantou 4. Dalších 18 voleb stačí doslova. Bit 17 určuje `Once`, bit 0 určuje ` box`. Nula znamená variantu 4, jednička variantu 20. Příjemce na Lenovu dostává tyto volby ve třech bajtech v pořadí od nejnižšího, šest nejvyšších bitů posledního bajtu je nulových. Žádné tokeny textu, klíče, hodnoty ani očekávaná odpověď nejsou součástí tohoto pole. Protokol má zvlášť hlavičku a budoucí dotazy.

Shodná osmnáctibitová mez platí i při rozšíření o další vstupy, pokud všechny již povolené otázky zůstávají a vše ostatní závisí jen na tomto zápisu a společných pravidlech. Tento výsledek nevyžaduje, aby všech 262 144 minulostí bylo různých.

### Jak se podařilo ověřit dolní mez i na druhém čipu

Změříme pro každou minulost pouze takové odpovědi, které stačí k prokázání její odlišnosti od všech ostatních vybraných. [Strom](results/separate.z) má 131 073 listů. Každý vnitřní uzel určuje jednu otázku a každá větev jiné vrácené ID. Libovolné dva listy se poprvé oddělí na otázce se dvěma různými odpověďmi. To dává samostatný důkaz, že 17 bitů nestačí. Ani jedna otázka nemění okamžik, z něhož klademe ostatní. Pro důkaz by stačila práva uživatele vybrat jen jednu z nich. Strom organizuje měření mnoha takových alternativ.

Mac nejprve prošel celé vybrané řádky s původním výpočtem. Při [opakování od nuly](fresh.py) mění volbu BOS, obrací pořadí, nepřebírá ani společný začátek předchozí historie ani mezivýsledek předchozí dvojice. Lenovo obnovuje každou historii z tří bajtů níže popsaným skládáním. [Návratové hodnoty](results/leaves/) se porovnávají jednotlivě proti cestě ve stromu. Souhrn ověření lze vytvořit až po záznamu všech 2 164 256 předepsaných odpovědí z obou opakování. Přidané kontrolní opakování posledního ID pro lichý počet dotazů v párovém rozhraní se do tohoto čísla nepočítá. [Hloubky a počty](results/separate.json)

## Jedna hranice uvnitř výpočtu

Postavme si jen dvě předem známé krajní dráhy. První přečte celý vstup se čtyřkou, druhá s dvacítkou. Nabízí se prostě z obou drah vybrat pro každou pozici hotová K a V podle příslušného bitu. To selhalo. Už u příkladu s ` girl` by tak vzniklo chybné ` else`. Z [33 cílených kontrol](results/naive.txt) bylo devět viditelně špatně. Jde o záměrný výběr a ne o odhad chybovosti.

V první vrstvě má zadaný token při dané poloze vždy stejné K a V. Jeho Q závisí jen na volbě v dané poloze. Všechny položky K a V, na které se tato vrstva dívá, jsou stejné pro každou předchozí volbu. Výstup první vrstvy je proto funkcí **jediné současné volby**. Totéž platí pro místní vstup x, Q, K a V druhé vrstvy. Teprve její pozornost může přenést dřívější volbu z jiné pozice. Chybná K a V se při naivním spojení objevila od třetí vrstvy.

[Skutečný řez](make21.py) převezme z jedné z krajních drah právě tolik, kolik zatím závisí jen na této volbě. Od první vazby mezi volbami počítá zbytek. U poslední vrstvy známého vstupu skončí po vytvoření K a V. Při všech 19 pozicích si totiž nikdo nevyžádal logity.

| Předpočítaná část | Velikost |
|---|---:|
| Jediný BOS pro všech šest vrstev | 6 144 B |
| 18 společných dvojic K a V první vrstvy | 18 432 B |
| 2 × 18 místních stavů při vstupu do pozornosti druhé vrstvy | 147 456 B |
| Celkem pevně pro tento text a dvojici variant | 172 032 B |

Vznikl jednorázový náklad za místo a přípravu. Základní model, pracovní pole a kontext při přehrávání zůstávají. Pro přípravu i kontrolu potřebujeme stále stejnou základní aritmetiku, jakou měly předchozí pokusy.

Na [Macu](results/induction.txt) i [Lenovu](results/tree.jsonl) jsme prošli všech 524 286 neprázdných předpon 18 voleb. V každém uzlu se nejprve spočítala původní verze a její poslední rámec se odložil. Na místo výpočtu jsme zapsali vzor `0xa5`, znovu spočítali rámec skládáním a porovnali všech 6 144 B. Dřívější pozice se nemění. Od shodného BOS proto shoda po uzlech stačí pro všechny cesty. Na každé architektuře šlo o **3 221 213 184 B bez rozdílu** mezi oběma výpočty na téže architektuře. Mezi architekturami porovnáváme výstupní ID.

## Kolik se skutečně ušetřilo na M92p

| Obnovení z téhož tříbajtového pole | CPU | Odezva s přenosem | RAPL za pouzdro |
|---|---:|---:|---:|
| Plné přehrání | 17,318 ms | 17,541 ms | 162,613 mJ |
| Složení po přípravě | 10,593 ms | 10,791 ms | 104,370 mJ |

Po jednom zahřívacím kole se měřilo [21 párů v promíchaném pořadí](results/time.jsonl). V tabulce jsou mediány. Medián párových poměrů časů CPU vyšel 1,635. Příprava krajních drah trvala při dvou spuštěních 34,556 a 34,547 ms. Započteme-li první přípravu, jako odhad z těchto mediánů se čas začne vracet od šestého obnovení stejné rodiny. Pro jedinou obnovu by se příprava nevyplatila. Samotné časované obnovení končí před další otázkou. Spotřeba celého počítače ani příprava dat na Macu se neměřily.

Obraz pro x86 má 123 856 B, mimo něj se načítá soubor s modelem. Po obou spuštěních se shodovalo 593 referenčních ID [poprvé](results/chip.json) i [podruhé](results/chip2.json). Obě architektury sdílejí aritmetiku ze stejného zdroje. Přesnost zde znamená zachování pozorovaných odpovědí při zmíněných pravidlech. Nehodnotíme kvalitu příběhů.
