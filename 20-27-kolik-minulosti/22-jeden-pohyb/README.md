# 22 · Jeden pohyb

**Jakou paměť si vynutí stejný soubor budoucností, když se smí po každé události změnit jediná poloha?**

Na začátku mělo Lenovo všech 63 bitů nulových. Po sérii voleb se vrátilo k téže pozorovatelné minulosti 0. Uvnitř mělo **31 jedniček**. Změřili jsme všech 2 044 možných odpovědí a dostali přesně to, co při samých nulách. Zápisy se lišily a všechny povolené budoucnosti jim zůstaly společné.

[Plán](PLAN.md) · [Důkaz pro čtení](RIDIC.md) · [Dvě změny](MEZ.md) · [Obvod](future.v) · [Měření M92p](results/answers.jsonl) · [Reprodukce](RUN.md)

## Co člověk smí chtít

V [experimentu 20](../20-sest-bitu-minulosti/README.md) zůstalo po stejném textu a návratu ke stejnému modelu 64 rozlišitelných minulostí. Člověk může pokračovat každým ID od 4 do 2 047 a dostane jedno nejvýše hodnocené ID. Ze všech 64 řádků a 2 044 sloupců vychází tento pokus.

Nové rozhraní dovoluje libovolně často vybrat **kteroukoli z těchto minulostí**, pak z ní číst i opakovaně a později ji znovu změnit. Každé čtení se týká stejného okamžiku po slově „box“. Není to pokračování ve volném psaní. Odpověď se k textu nepřipojuje. Příkaz nemusí zůstat po změně dostupný. Počítáme všechny uložené polohy mezi událostmi při pevném veřejném pravidle.

## Výsledky

| Omezení na jednu změnu minulosti | Kolik uložených prvků stačí a kolik je nutných |
|---|---|
| Libovolný zápis do binární paměti | Přesně 6 bitů |
| Změnit nanejvýš jeden bit | Přesně 63 bitů |
| Posun o jeden krok na jedné z konečných přímek | Přesně 63 přímek i při neomezené délce každé z nich |
| Posun o jeden krok na jednom z kruhů | Přesně 32 kruhů, stačí čtyři polohy na kruhu |
| Změnit nanejvýš dva bity | 12 až 13 bitů obecně, přesně 13 pro dekodéry lineární přes XOR |

Nejmenší počet stavů, počet pohyblivých prvků a množství informace pro řízení jsou různé veličiny. Kruh má dva směry. Na konečné přímce se v soustavě všech dosažitelných stavů nakonec musí projevit kraj. Nikde nepředpokládáme, že tutéž budoucnost nelze zapsat více způsoby.

## Jak odvodit 63 bitů bez návrhu instrukcí

Po ustálení každé minulosti je nutné mít možnost přejít do 63 různých dalších. Dva odlišné cíle nemohou skončit v tomtéž fyzickém stavu, protože aspoň jedna pozdější odpověď by pak byla špatně. Jeden bit nabízí nejvýše jeden sousední stav. To dává dolní mez 63. Bez omezení pohybu stačí index z šesti bitů.

Označme pozice čísly 1 až 63. Význam paměti je XOR čísel u zapnutých bitů. Prázdný zápis znamená nulu. Například samotný bit 28 představuje stejnou minulost jako dvojice 4 a 24, protože 4 XOR 24 = 28. Tato konstrukce je známá jako syndrom binárního Hammingova kódu.

Pro přechod ze současného významu s do t převrátíme bit s XOR t. Je-li rozdíl nula, neuděláme nic. Každý z 63 skutečných pohybů tak odpovídá jiné budoucnosti. Výsledek platí pro každý obsah paměti. Po libovolném konečném sledu voleb stačí znovu číst tentýž význam a použít pevné pravidlo pro příslušnou otázku.

U libovolného řešení s právě 63 bity platí ještě něco silnějšího. Z každého dosažitelného bodu musíme využít **všech 63 sousedů**. Jelikož z kteréhokoli bodu lze postupným převracením bitů dojít do každého jiného, jsou dosažitelné všechny zápisy. Každá uzavřená koule o poloměru jedna má právě jeden zápis každé barvy. Dvojím spočtením dvojic střed a člen koule tedy každé barvě nutně přísluší 2⁶³ / 64 = **2⁵⁷ fyzických zápisů**. Tento počet vyplývá už z rozhraní a minima 63.

### Přímky a kruhy

Na konečných přímkách vezměme dosažitelný stav s nejvyšším součtem souřadnic. Není z něj dosažitelný žádný soused o krok výš. Každá osa nabídne už jen jeden směr, takže potřebujeme aspoň 63 os. Dvě polohy na každé stačí podle konstrukce výše.

Na kruzích má každá osa nejvýše dva sousedy, takže je potřeba alespoň 32 kruhů. Dvojice bitů lze umístit na čtyři polohy v pořadí 00, 01, 11, 10. Každé překlopení právě jednoho z dvojice je sousední krok. Poslední bit využije dvě sousední polohy posledního kruhu.

### Dva bity v jednom kroku

Při dvou změnách se do 11 bitů na první pohled vejde dost sousedů. Je jich 67 včetně středu. [Samostatný důkaz](MEZ.md) ukazuje rozpor mezi nutnými překryvy a dostupnými místy i s nepoužitými zápisy a skrytým stavem. Tak získáme obecnou dolní mez 12.

Pro 13 stačí sloupce `1, 2, 4, 8, 16, 32, 3, 5, 6, 24, 40, 48, 63`. Opět čteme XOR označení zapnutých poloh. Rozdíl od cíle je vždy XOR nejvýše dvou označení. Číslo rozdělíme na dvě trojice bitů. Samostatně máme hodnoty 1 až 6 v obou polovinách. Pokud jedna polovina obsahuje 7 a druhá některou z 1 až 6, použijeme 63 a doplněk druhé poloviny. Samotnou 7 složíme z 1 a 6. Dvě sedmičky jsou 63.

Dvanáct lineárních sloupců nestačí. Musely by obsahovat šest nezávislých, které lze změnou báze převést na jednotlivé mocniny dvou. Opakování a nuly nic nepřidají, chybějící sloupce lze doplnit. [Úplný průchod](basis.c) zkouší ostatní ve vzestupném pořadí. Větev odřízne pouze tehdy, když ani samé nové součty nemohou pokrýt 64 hodnot. [Výstup](results/basis.txt) potvrzuje 4 536 331 navštívených uzlů pro šířku 12 bez řešení. Samostatně jsme zkusili i omezenou rodinu se součty na čtyřpolohových kruzích. Nejvíce jsme pokryli 63 hodnot. [Tento dílčí neúspěch](results/rings.txt) nevylučuje jiné konstrukce. Obecný případ 12 zůstává otevřený v tomto pokusu.

## Co musí při změně vědět řadič

| Co skutečně přijde zvenku | Nutné čtení při jednom pohybu |
|---|---|
| Cíl t, společné čidlo s libovolnou funkcí minulosti | Přesně 6 bitů na výstupu čidla. Každá ze šesti parit v tomto návrhu čte 32 uložených bitů. |
| Cíl t, přímo připojená pevná podmnožina uložených bitů | Přesně 63 pozic |
| Cíl t, místo čidla jen původní odpovědi E20 | Přesně osm předem daných nebo nejvýše šest postupně zvolených čtení, šest je v nejhorším případě nutných |
| Relativní změna d | Žádné čtení současné barvy, přímo se převrátí pozice d |

[Důkaz](RIDIC.md) počítá s možností jediného převrácení, jednoho předepsání konstanty nebo ponechání stavu. Příkaz, který už je vyjádřen jako rozdíl, má jiný význam než požadavek vybrat cíl. Pokud někdo musí rozdíl nejprve spočítat, čtení pouze přešlo na něj.

## Co se skutečně stalo na křemíku

- Na Macu vznikla z měření obou strojů přímá rovnice pro příští stav a výstup v [jazyce Verilog](future.v). Yosys ji převedl na 63 klopných obvodů a 2 980 čtyřvstupových tabulek iCE40 bez blokové RAM. [Nezávislá kontrola výstupní sítě](netcheck.py) odvodila šest parit přímo z pravdivostních tabulek hradel. Za nimi ověřila každý vstup každého paměťového prvku a všechny výstupní bity pro všechna potřebná ohodnocení. Výsledek platí pro všechny zápisy. Fyzickou desku FPGA jsme neprogramovali.
- Na fyzickém Lenovu M92p běžela samostatná [realizace pro x86](state.inc) bez modelu, načítání vah a K,V. PXE obraz má 12 168 B včetně startu i obsluhy sítě. Obsahuje 3 999 B pravidel z E20. Osmibajtové aplikační slovo využívá 63 bitů. Síťové buffery a zarovnání zabírají samostatnou oblast 270 336 B. Další strojový stav je nutný pro chod samotného x86 a síťového rozhraní.
- U všech [4 096 dvojic nastavení a dalších 512 relativních událostí](results/moves.jsonl) jsme přečetli skutečný zápis zpět. Změnila se přesně předepsaná pozice, případně žádná. Pro všech [130 816 vstupů](results/answers.jsonl) se vrátila stejná ID jako v E20. Význam se odvozuje ze zápisu, další šestibitové číslo mezi operacemi neuchováváme. U CPU jde o Hammingovu vzdálenost dvou ustálených hodnot. Z toho neodvozujeme fyzický počet přepnutých tranzistorů ani spotřebu.

### Kdy mohu minulost vymazat z chování a přitom ji ponechat v hmotě

Po měření jsme měli při významu nula uvnitř 31 jedniček. Přečetli jsme všech 2 044 odpovědí. Potom jsme jednotlivými relativními událostmi dostali do paměti samé nuly a měření zopakovali. Následovaly trojice **absolutních** voleb.

Pro každou pozici j, která není mocninou dvou, vezmeme její nejnižší zapnutý bit a. Z nuly zadáme postupně a, j, 0. Otočí se polohy a, j XOR a, j. Význam je opět nula. Nejvyšší změněná pozice je vždy j. Takto získaných 57 změnových vektorů je nezávislých, protože v každé neprázdné kombinaci zůstane nejvyšší z příslušných j zapnuté. Na Lenovu jsme prošli všech 57 trojic a po každé vyžádali všechny odpovědi. [Celkem 120 596 dalších výstupů](results/loops.jsonl) souhlasilo.

V této konkrétní konstrukci dvěma různým zápisům stejného významu připadá při libovolném dalším společném příkazu stejná změna. Jejich rozdíl se tedy zachová libovolně dlouho. **Paměť může fyzicky nést, kudy jsme přišli, aniž to smí ovlivnit jedinou odpověď.** To není důkaz, že ji lze při podmínce jednoho pohybu zmenšit. Právě tato volnost dovolí z každého stavu dosáhnout každého cíle.
