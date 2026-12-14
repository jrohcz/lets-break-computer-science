# Kolik stránek musí navštívit dva různé dotazy?

[Interaktivní obrázek](kalendare.html) se otevře v prohlížeči bez sítě. Přepínej mezi otázkami a měň čas nebo osobu. Oranžové čtverečky ukazují, kde jsou uloženy bity odpovědi. [Zdrojový kód](stranky.c) umožňuje nezávisle přepočítat [výsledky](vysledky.csv).

## Model

Máme U = 32 768 osob a M = 1 440 minut běžného dne. Pro každou dvojici ukládáme jeden nezávislý bit obsazenosti na pevné adrese. Můžeme libovolně změnit pořadí bitů. Každý bit má právě jedno místo a nemáme další informace o obsazenosti. Vznikne 47 185 920 bitů neboli 5,625 MiB. Dělíme je na 1 440 plných vstupních stránek po 4 096 bajtech. Jedna stránka pojme U bitů.

Chceme vždy vrátit buď celou řádku (průběh dne jedné osoby), nebo celý sloupec (obsazenost všech osob v jedné minutě). Pouhý počet lidí by byl jiný problém. Cena dotazu je počet různých logických stránek, na kterých leží požadované bity. Neměříme čas, přenos přes sběrnici, spotřebu, fyzické operace disku ani stránkové chyby. Program nečte reálné kalendáře.

| Uspořádání | Den jedné osoby | Všichni v jedné minutě | Nejhorší případ |
|---|---:|---:|---:|
| Po lidech | 1 až 2 | 1 440 | 1 440 |
| Po minutách | 1 440 | 1 | 1 440 |
| Obdélníky 1 024 × 32 | 45 | 32 | 45 |
| Po kruhu | 38 | 38 | 38 |

V prvním případě zabírá den člověka 180 bajtů a někdy překročí hranici stránky. Ve druhém případě přesně vyplní jednu stránku všichni lidé v jedné minutě. Ve třetím případě dělíme počet minut číslem 32 a počet osob číslem 1 024.

## Důkaz dolní meze

Na stránce p se vyskytuje rₚ různých osob a cₚ různých minut. Každý z U bitů patří jiné dvojici. Proto rₚ cₚ ≥ U. Položme xₚ = rₚ/U a yₚ = cₚ/M. Pak xₚ yₚ ≥ 1/M.

Každou stránku při sčítání cen všech osobních dotazů započítáme jednou za každou osobu, která na ní má data. Průměrná cena osobního dotazu je tedy A = Σ xₚ. Obdobně pro minuty B = Σ yₚ. Z Cauchyho–Schwarzovy nerovnosti dostaneme

    A B ≥ (Σ √(xₚ yₚ))² ≥ (M / √M)² = M = 1 440.

Aspoň jeden z průměrů je tedy větší nebo roven √1 440 ≈ 37,95. Nejhorší jednotlivý dotaz stojí aspoň 38 stránek. Dolní mez platí pro každou permutaci bitů v tomto modelu.

## Jak dosáhnout 38

Číslujeme od nuly a minuty i stránky počítáme modulo 1 440. Stránka p smí obsahovat jen minuty p až p+37. Tím má každá minuta nejvýše 38 možných stránek.

1. Skupina g začíná osobou floor(g U/M) a končí před floor((g+1) U/M). Má n(g) = 22 nebo 23 osob. Skupin je 1 440.
2. Skupina g uloží svůj den na stránky g + 38 k pro k od 0 do 37. Na první stránce začne minutou g. Prvních 37 oken má po 38 minutách, na poslední zbývá 34 minut. Celkem 37 × 38 + 34 = 1 440.
3. Poslední okno může obsahovat i první čtyři minuty skupiny. Využijeme tento překryv pro přesné vyplnění stránek. Přesuneme t(g) bitů z první stránky skupiny na její poslední, nejvýše čtyři počáteční minuty od každého člověka. Začínáme první osobou, po čtyřech bitech postupujeme k další. Bity se nekopírují.

Před přesuny je zatížení stránky p

    L(p) = 38 Σ[k=0..36] n(p−38k) + 34 n(p+34).

Stránka p posílá t(p) bitů na jinou stránku a přijímá t(p+34). K přesnému vyplnění U bitů stačí splnit

    t(p+34) = t(p) + U − L(p).

Poměr U/M je 1 024/45. Počty osob i zatížení se opakují po 45 stránkách. Začneme t(0) = 0, přičítáme 34 modulo 45 a projdeme všech 45 zbytků, protože 34 a 45 jsou nesoudělné. Funkce init_ring v programu kontroluje návrat k nule, přípustnost každého přesunu a přesnou velikost stránek. Vyjde 0 ≤ t(g) ≤ 64, při kapacitě alespoň 4 × 22 = 88. Všechna okna zůstanou neprázdná. Na všech stránkách zůstávají zastoupené všechny minuty jejich okna, protože prostřední skupiny využívají vždy plných 38 minut.

Ani osoba, ani minuta se tedy nerozprostře na více než 38 stránek. Spolu s dolní mezí to dává přesné optimum nejhoršího případu.

## Co se do ceny nepočítá

Kruhová varianta potřebuje složitější výpočet adresy. V C používá pomocné tabulky odvozené pouze z rozměrů, 3 420 bajtů pro počáteční pozice a 180 bajtů pro přesuny při čtyřbajtovém int. Neobsahují uživatelská data. Počet stránek dat nezahrnuje kód, tyto tabulky, výstup, ani pomocnou paměť testu.

Při převaze jediného typu dotazu může vyhrát jednoduché řazení. Při možnosti držet dvě kopie lze zaplatit dvojnásobným místem a nutností udržet obě kopie aktuální. Skutečné kalendáře navíc mívají dlouhé souvislé úseky a mohou těžit z uložení intervalů. Na disku mohou být souvislé stránky výhodnější než stejný počet rozptýlených stránek. Hodnota 38 je optimální pouze pro popsané kritérium.

## Reprodukce

Na Linuxu s překladačem C11 spusť ve složce experimentu

```sh
cc -std=c11 -O2 -Wall -Wextra -pedantic stranky.c -o stranky
./stranky > kontrola.csv
diff -u vysledky.csv kontrola.csv
```

Program pro každé uspořádání nejdřív ověří pokrytí všech adres stejným počtem vstupů a tím i jednoznačnost. Pak uloží stejná syntetická data. U všech 32 768 osobních a 1 440 časových dotazů ověří každý bit podle vstupního vzorce a spočítá počet různých stránek. Interaktivní obrázek využívá přímo množiny čísel stránek, kód C počítá úplné bitové adresy.

## Další čtení

- [Burks, Goldstine, von Neumann, Preliminary Discussion of the Logical Design of an Electronic Computing Instrument](https://www.cs.princeton.edu/courses/archive/fall12/cos375/Burks.pdf) vysvětlují historický důvod paměťové hierarchie.
- [Yüksel a kol., 2024](https://arxiv.org/abs/2405.06081) experimentálně zkoumají většinové operace přímo v DDR4 se zvláštním řadičem.
- [Salamat a kol., NASCENT](https://par.nsf.gov/servlets/purl/10345551) zkoumají řazení dat na programovatelném obvodu u SSD.

Tyto práce jsou kontext k hardwaru. Výpočet se 38 stránkami je samostatný příklad odvozený pro uvedené rozměry.
