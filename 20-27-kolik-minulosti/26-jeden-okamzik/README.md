# 26 · Odstranili jsme jeden okamžik

Zůstalo všech 18 voleb, stejná věta, stejný slovník i jediná požadovaná odpověď. Po ` and farmer` má přijít **had**, nebo **was**. V [pokusu 25](../25-poradi-udalosti/README.md) jsme zjistili, že při předávání voleb po jednom bitu se výpočet v žádném pevném pořadí do bajtu nevejde.

Teď dostane příjemce dvě konkrétní volby společně. **Potřebná šířka klesla z devíti na osm bitů se známým časem a z jedenácti na deset, když má stroj poznat konec sám.** Ani jediný bit historie jsme nezahodili. Zmizel požadavek umět čekat mezi dvěma z nich.

[Plán](PLAN.md) · [Důkaz](results/proof.json) · [Osmibitové zapojení](pair_marked.v) · [Desetibitové zapojení](pair_own.v) · [Reprodukce](RUN.md)

**[Vyzkoušej si předání dvou bajtů](Dva-bajty.html)** nebo otevři [výsledky cesty Mac → Lenovo → Mac](PREDANI.md). Čtečka umí pokračovat od libovolného uloženého okamžiku.

## Který okamžik zmizel

Původní historie je už hotová a vysílač má k dispozici všech 18 voleb mezi variantami 4 a 20 modelu. Pořadí hlášení je předem pevné pro všechny možné historie. Využijeme jedno z pořadí, která v E25 dosáhla ostré meze 261.

```text
Pozice v původní historii podle pořadí příchodu

1   8   9   12   16   11   15   3   17   10   [7 a 18]   6   5   14   2   4   13
```

Na obou stranách známe tento seznam. Po deseti událostech může mít minulost 249 rozlišitelných významů. Když nyní pošleme zvlášť volbu u slova ` little` (pozice 7), musí jich být 261. Po přidání volby u ` box` (pozice 18) jich zůstane 161.

| Přenos stejné dvojice | Před ní | Po první části | Po obou |
|---|---:|---:|---:|
| Dvě samostatné události | 249 | **261** | 161 |
| Jediné společné vzorkování | 249 | žádné čekání | 161 |

Pravidlo pro nový pohyb získáme přímo. Pro každý z 249 stavů vypíšeme, co po obou volbách 00, 01, 10, 11 může ještě nastat. Z toho vyjdou čtyři možné cíle. Zápis mezi prvním a druhým bitem nikdy nenastane. Výsledný obvod neobsahuje pomocný registr pro první z dvojice.

## Proč se šířka opravdu změnila

Z [úplného výpočtu řezu](../25-poradi-udalosti/results/cuts.u16) známe nejmenší možný počet rozlišitelných případů po přijetí právě k různých voleb. Po devíti je nejméně 185, po deseti nejméně 249. Libovolné použití jedné společné dvojice vynechá právě jednu délku. Alespoň jedna z těchto dvou délek proto musí zůstat. Se sedmi bity umíme rozlišit jen 128 případů. **Nejméně osm** tedy platí i při libovolně jiné pevné permutaci a jiném místě společné dvojice.

Náš konkrétní přijímač má od začátku postupně tento počet tříd.

```text
1  2  4  8  16  31  51  82  128  185  249  161  63  23  9  5  3  2
```

Největší hodnota je 249. Osm bitů s časem zvenčí tedy stačí.

U stroje, který má sám poznat konec, jsou okamžiky navzájem rozlišitelné přečtením připravenosti po vhodném počtu dalších kroků. Počítáme se dvěma vstupními vodiči v každém kroku. Kromě společné události může být na druhém vodiči **libovolná hodnota**. Jeho přítomnost tedy neoznačuje čas. Při různých počátcích můžeme oběma strojům dodat tutéž posloupnost dvojic, například samé nuly. Jeden musí oznámit dokončení dřív. Počty tříd při různých délkách se proto opět sčítají.

Součet minim pro jednotlivé délky byl v E25 celkem 1 037. Vynechat můžeme právě jedno z těchto minim, nejvýše 249. Zůstává tedy alespoň **788** stavů. To přesahuje 512 možností devíti bitů. V uvedeném pořadí sečteme **1 023** stavů, o jeden méně než kapacita deseti bitů. Máme tak přesnou šířku deset. Čísla 249 a 1 023 uvádíme pro konkrétní konstrukci. Nehledali jsme jejich minima mezi všemi místy dvojice.

## Kolik se přesunulo na vstup

U 139 z 249 stavů před dvojicí mají všechny čtyři kombinace další odlišitelnou budoucnost. U 79 jsou to tři, u 29 dvě a u dvou jediná. Například po deseti bitech `0000000110` se čtyři další možnosti rozdělí do čtyř různých tříd. Pro každou z šesti dvojic existuje v [protokolu](results/proof.json) společný zbytek, kterým ji lze rozlišit. Bez vedlejšího kanálu tedy v tomto místě **nepostačí ani tři možné hodnoty vstupu**.

Společná událost má na vstupu dvě nezávislé binární hodnoty. Odesílatel je musí umět předložit současně. Pokud první bit přijde sám, odezní a druhý se má dozvědět až později, vítá nás opět původní otázka. Uložíme-li první hodnotu u příjemce do meziregistru, musíme ho započítat. Při průběžném vzniku příběhu není ani přeskupení pořadí zdarma.

### Když pořadí nesmíme změnit

V původním pořadí textu jsou největší dvě sousední šířky 430 a 396 po devíti a deseti volbách. Jediná dvojice může vynechat nejvýše jednu z nich. Při společném příchodu deváté až jedenácté volby lze přeskočit obě. Zůstává nejvýše 252 tříd v jednom okamžiku a jejich součet klesne z 1 713 na 887. Toto je odvození z řádků pro původní časové pořadí, bez samostatného měření obvodu se třemi vstupy.

## Skutečné ověření a případ, kdy se obvod splete

Přímá logika se známou fází má po syntéze **8 klopných obvodů a 2 065 čtyřvstupových tabulek**. Samostatná verze má **10 a 2 027**. Stejně jako v E25 jsme po syntéze zkontrolovali funkci každého vstupu registru a obou výstupů, včetně všech hodnot druhého vodiče v každém kroku. Obecné časové parametry fyzických součástek jsme neměřili.

Na skutečných CPU Macu i Lenova jsme pak vyhodnotili stejnou síť hradel pro všech 262 144 historií a oba návrhy. U správně předané dvojice odpovídají výstupy původnímu měření E24. Zkontrolovali jsme i každou ustálenou hodnotu paměťových prvků po každém z 17 kroků. Jde o výpočet funkce obvodu na procesoru, fyzické FPGA nebylo osazeno.

Při záporné kontrole jsme na druhém vodiči v rozhodujícím kroku nechali nulu a správný bit dodali až při příští události. Odpověď se změnila v **5 827** případech na každém návrhu. Historie číslo 513 má správný výsledek ` had` (364). Při opoždění jsme dostali ` was` (284), jako kdyby přišla historie 512. Tento test je přesně definovaná změna logických vstupů. Nesimuluje fyzikální průběh při porušení časování ani četnost takových poruch.

**V tomhle smyslu je součástí programu i to, mezi kterými dvěma událostmi musí být stroj schopen přestat a počkat.**
