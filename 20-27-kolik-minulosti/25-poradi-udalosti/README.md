# 25 · Jeden bit odpovědi se nevejde do bajtu během čtení

Člověk chce vědět jediné. Po pokračování ` and farmer` vyjde **had**, nebo **was**?

Výsledek se vejde do jednoho bitu. Hotovou historii předáváme po jednom z osmnácti bitů a příjemce ji nesmí číst znovu. **V žádném pevném pořadí příjmu nestačí osm bitů vnitřní paměti.** Nejlepší možné pořadí potřebuje v nejtěžším okamžiku 261 rozlišitelných stavů. Do bajtu jich chybí pět.

[Plán](PLAN.md) · [Všechna pořadí přes řezy](results/orders.json) · [Krátké vyloučení bajtu](results/direct.txt) · [Zapojení s časem](marked.v) · [Zapojení bez počítadla](own.v) · [Reprodukce](RUN.md)

## Co se smí a co se nesmí změnit

V [E24](../24-kdy-zmizela-minulost/README.md) jsme skutečnému modelu předložili 262 144 historií stejné věty. Jednotlivé historie se liší v tom, zda bylo každé z 18 ID po BOS zpracováno variantou 4 nebo 20. Na jedinou nyní přípustnou otázku vyšlo ve všech případech právě jedno ze dvou ID. Přiřadíme ` was` (284) nulu a ` had` (364) jedničku. Veškerá další pravidla tohoto stroje odvozujeme jen z těchto [naměřených odpovědí](../24-kdy-zmizela-minulost/results/and-farmer.u16).

Historie má stále stejný význam. Měníme **pořadí příchodu informace o ní**. Například bit původně použitý při čtení slova ` box` může přijít dřív než bit při čtení ` little`. Příjemce dopředu zná celé pevné pořadí. Každý bit dostane právě jednou, samostatně a při dalším kroku už předchozí vstup nemusí existovat. Odesílatel nepřidává žádnou pomocnou informaci a nesmí si předem vypočítat odpověď. Pořadí se neřídí hodnotami. Při průběžném vzniku příběhu bez mezipaměti u zdroje jde použít pouze přirozené pořadí.

Zkoušíme dvě fyzická rozhraní.

- **Čas přichází zvenčí.** Příjemce má informaci, kolik vstupů už přišlo. Počítáme všechny jeho ostatní uložené bity. Zapojení pro tuto variantu má pět externích vodičů pro číslo okamžiku.
- **Stroj sám pozná konec.** Příjemce dostává jen volbu a hranu události. Až po osmnácté události musí ukázat hotovo. Před ní není možné výsledek přečíst. Po dokončení se už při další události nezmění. V ceně je každý bit potřebný pro rozpoznání času.

## Pět chybějících míst

Představ si deset už doručených bitů. Můžeme si je rozložit na stůl v 1 024 různých vzorech. Zbývá osm bitů. Pro každý vzor tedy existuje přesně 256 možných dokončení. Vypíšeme 256 budoucích odpovědí jako řadu nul a jedniček.

Pokud dva vzory mají odlišné řady, někdo ještě smí vybrat dokončení s různými odpověďmi. Příjemce je musí rozlišit už teď. Pokud se řady shodují, tentýž stav stačí. Počet různých řad je tedy přesný počet potřebných stavů.

Z osmnácti pozic můžeme prvních deset vybrat **43 758 způsoby**. V každém případě jsme všech 1 024 plných řad o 256 bitech sestavili a porovnali přímo. Pořadí uvnitř již přijaté desítky nemění počet různých řad. Řady se jen přeuspořádají. Totéž platí o společném přeuspořádání zbývajících sloupců.

Jen dvě desítky mají nejvýše 260 různých řad.

| Pozice již doručené po deseti krocích | Stavů teď | Nejlepší další pozice | Stavů potom |
|---|---:|---|---:|
| 1, 3, 8, 9, 10, 11, 12, 15, 16, 17 | 249 | 7, ` little` | 261 |
| 1, 3, 7, 8, 9, 11, 12, 15, 16, 17 | 252 | 10, ` a` | 261 |

Zkusili jsme každou z osmi zbývajících pozic u obou desítek. Žádná dvojice desátého a jedenáctého okamžiku se nevejde do 260 míst. Tím je dokázána dolní mez bez potřeby vyzkoušet všech 18! permutací jednu po druhé. [Nezávislé srovnání řad](direct.c) a [výsledky všech šestnácti možností](results/direct.txt).

Zvlášť v jednotlivých okamžicích může bajt vypadat dostatečně. Nejlepší desítka má 249 stavů, nejlepší jedenáctka dokonce jen 144. Nelze se ale z té první dostat do té druhé přijetím jediného dalšího bitu. **Záleží i na tom, které stavy mohou po sobě skutečně následovat.**

### Jedno pořadí, které mez dosahuje

Číslujeme původní ID od 1 pro `Once` po 18 pro ` box`. Například `computer` je rozděleno na tři části.

```text
pořadí      1   8   9  12  16  11  15   3  17  10   7  18   6   5  14   2   4  13
případů     2   4   8  16  31  51  82 128 185 249 261 161  63  23   9   5   3   2
```

Na začátku je jediný prázdný případ. V každém dalším kroku stačí přejít z čísla současné třídy do čísla třídy určené příchozím bitem. Shodná budoucnost musí mít shodné obě poloviny podle příští volby. Přechod je proto dobře definovaný pro každou minulost se stejným číslem. V okamžiku s největším počtem stavů potřebujeme devět bitů. Výsledek stále zabírá jediný bit.

## Když musí stroj držet i čas

Dvě rozpracované cesty různé délky lze vždy odlišit. Po doplnění kratšího z obou zbývajících úseků jedna už ukáže hotovo a druhá ještě ne. Namísto maxima se tak všechny počty tříd sčítají. Šířka je zaokrouhlený logaritmus součtu. Vnitřní čas nemusí být samostatné číslo. Může být už součástí výběru fyzického stavu jako v [kalendáři 13](https://github.com/jrohcz/physics-to-silicon/tree/90fcd1bd4a344475f033e7d5e414ba033961b184/13-calendar-from-behavior).

| Pevné pořadí předávání | Nejvíc tříd naráz | Součet včetně začátku a obou konců |
|---|---:|---:|
| Původní časové pořadí | 430 | 1 713 |
| Obrácené | 426 | 1 738 |
| Nejmenší maximum a při něm nejmenší součet | 261 | 1 284 |
| Nejmenší součet | 279 | 1 235 |

Pro všechny možné výběry právě k přijatých pozic vyjdou při k od 0 do 18 jednotlivá minima 1, 2, 4, 8, 16, 31, 51, 82, 128, 185, 249, 144, 67, 33, 17, 9, 5, 3, 2. Součet 1 037 už přesahuje 1 024. To samo stačí na důkaz, že deset bitů nestačí. Jediná společná posloupnost potřebuje nejméně 1 235 stavů. Jedenáct uložených bitů stačí i v původním pořadí.

Přes všech 6 402 373 705 728 000 pevných pořadí jsme se tak změnou pořadí nedostali z devíti na osm ani z jedenácti na deset bitů. Přínosem bylo snížení počtu požadovaných stavů. U jiných fyzických prvků to může být rozhodující. Například sedm dvoupolohových a jeden třípolohový prvek má 384 společných stavů. V nejlepším pořadí se známým časem by tato kapacita stačila, v původním by nestačila. To je výpočet kapacity při volných přechodech. Žádný třípolohový prvek jsme zde fyzicky neměřili.

## Pět kilobajtů pro příjemce, který sám pozná konec

[Nejmenší součet](smallest_sum.e25) lze realizovat jako 1 235 dvojic cílových stavů. Kód používá na každý cíl dva bajty. Dalších 62 B nese značku, pořadí a počátky skupin. Celkem **5 002 B pevných dat**. Alternativní fyzický návrh zcela rozepíše vztah mezi vstupem a dalšími hodnotami registrů do hradel. V popsané datové cestě není procesor ani programová paměť. Návrhové a měřicí nástroje samozřejmě běží na obecných procesorech.

| Syntéza pro iCE40 | Uložené bity | Čtyřvstupové tabulky |
|---|---:|---:|
| [Přímo po pořadí textu](natural.v), sám pozná konec | 11 | 2 453 |
| [Nejmenší maximum](marked.v), okamžik zvenčí | 9 | 2 521 |
| [Nejmenší součet](own.v), sám pozná konec | 11 | 1 869 |

Pevnou logiku zde měříme počtem tabulek po syntéze, její minimum netvrdíme. Počet klopných obvodů a složitost pevného zapojení jsou různé výsledky. Úspora dvou uložených bitů v tomto příkladu zvýšila počet tabulek proti nejmenšímu součtu.

[Kontrola po syntéze](net25.py) ověřila každý vstup registru, připravenost a odpověď pro 32 768 kombinací u devítibitové verze a pro 4 096 u každé jedenáctibitové, včetně nepoužívaných případů. Každá z 262 144 původních historií pak prošla všemi třemi sítěmi na obou CPU. Na [Macu i Lenovu](results/) jsme porovnali i stavy po každé hraně. Přiřazení bitů k původním pozicím odpovídalo měření E24. Při záměně pořadí a příjemce se odpověď lišila ve 113 684 nebo 116 280 případech podle zvoleného pořadí. Změna pořadí bez změny zapojení tedy není totéž.

Na fyzických CPU jsme vyhodnocovali hradla po 32 nezávislých průbězích najednou. M92p tehdy ještě nemělo načtené tabulky 24 ani model. Zapojení pro FPGA jsme syntetizovali a funkčně ověřili. Neosazovali jsme fyzické FPGA a neměřili zpoždění hradel.

## Meze tvrzení

Kdyby všech 18 bitů bylo současně na vstupních vodičích, lze odpověď získat kombinační funkcí a žádný vnitřní stav mezi událostmi není nutný. Pokud by vysílač sám směl vypočítat odpověď, mohl by poslat právě jeden bit. Pokud pořadí závisí na samotných datech, může nést další informaci. Nic z toho do zdejšího zadání nepatří.

[Experiment 26](../26-jeden-okamzik/README.md) zkouší podstatně menší změnu. Co když pouhé dvě z osmnácti voleb přijdou v témže okamžiku?
