# Kolik lidí má v danou minutu volno?

[Tabulky výsledků](vysledky.md) · [1. série](raw-1149.csv) · [2. série](raw-3012.csv) · [3. série](raw-8891.csv) · [Metoda v kódu](bench.cpp)

Počet vrstev ve zdrojovém kódu je slabá míra práce hardwaru. Tady se dá nezávisle zkontrolovat, které konstrukce překladač odstraňuje, kdy se vynucuje kopie a kdy pomůže průběžně udržovaná odpověď.

## Proč právě tato otázka

Každá minuta obsahuje 32 768 bitů obsazenosti. Jednička znamená obsazeno. Pro výpis všech volných osob je potřeba zachovat jejich identity. V tomto testu vracíme pouze počet volných. Samostatnou odpověď lze v pevné délce zakódovat do 16 bitů, protože výsledků včetně nuly je 32 769. Běžný den má 1 440 minut. K původním 5 898 240 bajtům tedy stačí přidat 2 880 bajtů počítadel na den.

Pokud potřebuji znát jména nebo najít jednu osobu na několik minut za sebou, součty nestačí. Když je v první minutě volná jen Eva a ve druhé jen Petr, počty jsou stejné, jako kdyby byla v obou volná jen Eva. V prvním případě nemůže přijít nikdo na celé dvě minuty.

## Čtení

Každá metoda vrací přesně stejný počet. Jednotkou měření je dávka 43 200 dotazů. Před měřením program vloží stejná syntetická data do linuxového souboru v paměti (memfd) a namapuje jej přes mmap. Neměří fyzický disk. Vstupy se týkají jedné opakované minuty, dne nebo 30 dní. Při měření jednoho dne se každá minuta v dávce objeví třicetkrát. Metody dostanou v jednom kole stejné promíchané pořadí minut.

| Název | Co se děje |
|---|---|
| direct | Indexovaná smyčka přes 512 slov po 64 bitech a počítání jedniček v bitovém doplňku. Základ párového porovnání. |
| range | Totéž pomocí cyklu přes prvky pole. |
| views | Pohled na data, převrácení bitů, počet jedniček, součet. Čtyři funkce C++20 bez explicitního mezivýsledku v poli. |
| copy | Před stejným výpočtem jako direct se 4 KiB zkopírují do jediného znovu používaného cíle. Kopii lze po návratu zkontrolovat. |
| pread | Pro každou minutu jedno systémové volání pread do stejného cíle, pak direct. Cena zahrnuje volání jádra, práci s paměťovým souborem a kopii. |
| count | Přečte předem udržovaný dvoubajtový údaj. Samostatné čtení nezahrnuje sestavení ani aktualizace. |

Funkce jsou ve zvláštním překladovém modulu a bez optimalizace při spojování. U count může překladač optimalizovat dotazy napříč dávkou. Časy na dotaz jsou podíly času dávky a délky. Nevyjadřují latenci jednoho izolovaného požadavku.

### Kontrola kódu

V dodaném experimentu se u range_loop a views shodují všechny bajty oddílů funkcí objektového souboru (155 B na funkci) i relokace na stejnou konstantu. GCC neměl povoleno slučování totožných funkcí. Indexovaný direct se liší v jednom bajtu, který prohodí pořadí operandů porovnání před skokem při nerovnosti. U copied je skutečné volání memcpy. Viz count.cpp, instructions.txt a sections.sha256. Jiné překladače, procesory a nastavení mohou vyrobit odlišné instrukce.

## Čtení se zápisy

V každé dávce je 120 000 požadavků na nastavení jednoho bitu v náhodné minutě jednoho dne. Nová hodnota je také náhodná, takže přibližně polovina zápisů žádá původní hodnotu. Obě varianty zapisují do téže struktury z totožného počátečního stavu. Varianta count navíc upravuje počet volných o starý bit obsazenosti minus nový bit. Testuje se bez dotazů a s jedním dotazem na každý 1., 10. nebo 100. zápis. Minuta dotazu je nezávislá na zápisu. Jednotkou pro porovnání je celá dávka včetně zápisů a dotazů.

Test je jednovláknový. Neřeší transakce, synchronizaci více zapisujících, perzistenci, obnovu po pádu ani oprávnění. Pomocné pole se staví už při načtení. Pro jednorázové dotazy nad nepřipravenými daty je nutné započítat i jeho vytvoření.

## Kontroly a interpretace

- Zdrojové bity mají deterministický vzorec. U prvního dne se ověřuje i stejný kontrolní součet jako v předchozím pokusu (23 592 459 obsazených dvojic).
- Před měřením se pro každou z 43 200 minut porovná každá metoda s referencí vytvořenou po jednotlivých bitech a ověří se obsah kopií. Dále se testuje volno pro všechny, obsazeno pro všechny a střídavá maska.
- Součty odpovědí se porovnávají v každé dávce. Po aktualizacích se u count mimo měřený úsek znovu přepočítá všech 1 440 minut.
- Každá série má jedno nezapočtené kolo k zahřátí a 31 měřených kol pro každý scénář. V každém kole se losuje pořadí metod. Používají se tři počáteční hodnoty generátoru. Původní běh 1149 měl tuto hodnotu přímo ve zdroji, další běhy používají argument programu.
- Ve výsledcích je ns_median medián časů na dotaz nebo zápis včetně příslušného podílu dotazů. ratio_median je medián 93 poměrů času varianty k času direct ve stejném kole. Hodnota menší než 1 znamená rychlejší variantu. Q1 a Q3 popisují prostřední polovinu pozorování. Soubor summary.csv vzniká z raw-*.csv.
- Běhy na stejném virtualizovaném stroji kolísají i při totožném kódu. Hodnoty nelze přenášet na jiné počítače jako konstanty. Nebyly dostupné čítače energie ani provozu na fyzické paměťové sběrnici. Velikost 4 KiB označuje logický obsah, který se při copy kopíruje. Část dat může zůstat v cache.

## Reprodukce

Na Linuxu x86-64 s GCC podporujícím C++20, GNU binutils, taskset a Pythonem 3 spusť

```sh
sh run.sh
```

Skript potřebuje nový výstupní adresář (výchozí run) a přibližně 200 MiB paměti za běhu. Volitelně lze vybrat číslo dostupného CPU přes proměnnou CPU a adresář předat jako argument. Samotné statistiky původních dat přepočítáš příkazem `python3 stats.py`.

Měřeno s GCC 14.2.0, GNU binutils 2.44, -O3 -march=native, Linux x86-64 ve virtuálním stroji KVM s hlášeným Intel Xeon Platinum 8370C. Proces byl připnut na virtuální CPU 2. Čas byl snímán pomocí CLOCK_MONOTONIC_RAW.
