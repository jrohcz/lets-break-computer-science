# Výsledky na virtuálním stroji

V každém z 93 kol je základ 1,00 pro přímé zpracování bez kopie. Čísla uvádějí medián poměrů dob běhu párových dávek. Menší je lepší. Všechna měření pracují s daty v paměti.

## Samotné dotazy

| Uspořádání | Stejná minuta | Náhodné minuty dne | Náhodné minuty 30 dní |
|---|---:|---:|---:|
| Přímá indexovaná smyčka | 1,00 | 1,00 | 1,00 |
| Přímá smyčka přes prvky | 0,95 | 0,92 | 0,98 |
| Čtyři funkce pracující s pohledy na data | 0,99 | 0,94 | 1,03 |
| Kopie 4 KiB a výpočet | 1,43 | 1,35 | 1,17 |
| Volání pread do vlastního prostoru a výpočet | 5,68 | 3,23 | 1,89 |

Dvě varianty se shodnými těly funkcí (range a views) vyšly časově mírně odlišně. Malé rozdíly jsou v prostředí s takovým rozptylem neprůkazné. Dolní a horní kvartily jsou v summary.csv.

## Zápisy a čtení s průběžným počtem volných lidí

| Jak často se ptáme | Čas s počítadlem / bez něj | Prostřední polovina poměrů | V kolika kolech pomohlo |
|---|---:|---:|---:|
| Nikdy | 1,37 | 0,82 až 2,34 | 35 z 93 |
| Po 100 zápisech | 0,90 | 0,67 až 1,42 | 50 z 93 |
| Po 10 zápisech | 0,31 | 0,20 až 0,55 | 88 z 93 |
| Po každém zápisu | 0,06 | 0,04 až 0,10 | 93 z 93 |

Každá dávka obsahuje 120 000 žádostí o nastavení obsazenosti jedné osoby v jedné minutě. Při dotazu po 100 zápisech je výsledek blízko remíze. Při dotazu po každém zápisu bylo udržování počtu ve všech kolech rychlejší. Měření přesně neurčuje, při jakém poměru zápisů a čtení se výhoda obrací.

[Metoda a reprodukce](README.md) · [Podrobné výsledky](summary.csv) · [Kód výpočtu](count.cpp)
