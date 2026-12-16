# 24 · Kdy může zmizet minulost

Vezmi pět rozečtených příběhů. Vypadají stejně a mají shodné každé možné pokračování, které jsme v tomto pokusu původně dovolili. Stroj jim dal jediné číslo **988**. Pak jsme dovolili člověku položit jednu otázku navíc. Dostane na ni jen jednu ze dvou odpovědí. Přesto musíme odlišit všech pět rozečtených příběhů.

**Jedna nová otázka se dvěma odpověďmi může vyžadovat tři bity navíc, pokud zachováme starý zápis. Při novém odvození celého zápisu se tady šířka pracovní paměti vůbec nezmění.**

[Plán](PLAN.md) · [Plán druhé části](ONE-MORE-PLAN.md) · [Původní třídy](results/counts.json) · [Po přidání jedné otázky](results/one-more.json) · [Kontrola](RUN.md)

## Co musí člověk dostat

Z [experimentu 21](../21-ktery-okamzik-zmizel/README.md) bereme stejnou větu končící `in a box`. Při čtení každého z 18 ID po BOS se nezávisle zvolila varianta 4 nebo 20. Těchto osmnáct voleb představuje všechna proměnlivá vstupní data, po řadě od první po poslední. Na začátku neznáme žádnou z nich. Po každé události musí přicházející volba smět zmizet.

Po poslední volbě je v původním modelu opět aktivní varianta 0. Člověk si až teď zvolí jednu z [62 otázek](../21-ktery-okamzik-zmizel/results/single.json). Přidává jediné ID. Výstupem je ID s nejvyšším skóre. Smí se ptát opakovaně ze stejného okamžiku. Odpověď se do textu nezapisuje. V části B je dovoleno navíc doplnit dvojici ` and` a ` farmer` a dostat jediné ID po této dvojici. Toto rozhraní jsme zvolili jako přesně ověřitelný výřez skutečného chování modelu.

## Při jediné poslední volbě může přestat záležet na té první

Čísla 4 573 a 70 109 jsou dva sedmnáctibitové záznamy předešlých voleb. Liší se jediným bitem, volbou u **prvního slova Once**. Zbytek je stejný. Zbývá volba u posledního ` box`. V původní hře se dosavadní záznamy dají zastoupit čísly **3 681 a 36 449**. Jejich rozdíl je právě nejvyšší bit šestnáctibitového slova.

| Co následuje | První historie | Druhá historie |
|---|---|---|
| U ` box` zvolíme 4 | konečný stav 1 245 | konečný stav 1 245 |
| U ` box` zvolíme 20 | konečný stav 3 762 | konečný stav 2 217 |
| Po variantě 20 se zeptáme ` could` | ` be` (335) | ` prin` (1260) |

` prin` je část slova ze slovníku. Při poslední volbě 4 se všech **62** odpovědí shoduje. Při volbě 20 je odlišuje právě uvedená jediná otázka. Dokud poslední volba nepřišla, není dovoleno rozdíl zahodit. Při jejím příchodu může zaniknout.

Fyzický příjemce dostal na zkoušku místo 36 449 jen spodních 15 bitů, tedy 3 681. Na stejnou další volbu a otázku vydal ID 335 místo 1260. [Záznam](results/drop.json) ověřuje konkrétní ztrátu informace u našeho číslování. Žádné jiné patnáctibitové očíslování nestačí už podle počtu tříd níže.

### Jak jsme zvolili jedinou další otázku

V původní hře se po variantě 4 obě historie slily do stavu 1 245. Prohlédli jsme dosavadní měření 32 dvojic vstupů z 21. Po ` and farmer` vyšlo jednou **had** a podruhé **was**. Mezi vyzkoušenými dvojicemi to byla jediná, která tyto konkrétní historie rozlišila. Tím vznikla otázka pro B. Vybrali jsme ji podle příkladu a [před měřením celého souboru](ONE-MORE-PLAN.md) výběr uzavřeli.

Model jsme na Macu nechali odpovědět na všech 262 144 historií. Vrátil 138 139krát ` had` (364) a 124 005krát ` was` (284). Překryv 172 032 historií se starším experimentem souhlasil v každém ID. [Všechna ID](results/and-farmer.u16) jsou v pořadí podle původních voleb. Zkoumáme funkci modelu, anglická gramatika žádné z vět není kritériem.

## Pět významů jednoho čísla

Vraťme se o dva kroky před konec. Počítáme všechny čtyři možné dvojice zbývajících voleb. Nula v záhlaví znamená variantu 4, jednička variantu 20. Všech pět uvedených prefixů se v A shoduje na každé ze 4 × 62 budoucích odpovědí.

| Prvních 16 voleb jako číslo | Starý kód | Nový kód | 00 | 01 | 10 | 11 |
|---:|---:|---:|---|---|---|---|
| 1 029 | 988 | 999 | had | had | had | had |
| 17 413 | 988 | 16 392 | was | had | had | had |
| 33 797 | 988 | 29 953 | was | was | was | had |
| 50 181 | 988 | 43 866 | was | was | was | was |
| 58 373 | 988 | 50 040 | was | was | had | had |

V žádném sloupci není pět různých slov. Přesto při pohledu na celé řádky rozlišíme všech pět případů. **Příjemce zatím neví, který sloupec bude člověk potřebovat.** Pevná zpráva se dvěma dodatečnými bity umí rozlišit čtyři případy. K samotnému 988 tedy potřebujeme nejméně tři další bity. Pokud už někde zbylo pouze 988, nedají se z něho zpětně dopočítat.

Pro každou starou třídu jsme spočítali, na kolik nových se rozdělí. Největší počet při 16 rozhodnutích je skutečně pět a takových starých tříd je sedm. Trojice bitů také vždy stačí, protože můžeme uvést pořadové číslo nové podtřídy uvnitř staré. Toto je pevná mez pro zachování původního kódu a připojení dodatku v daném okamžiku. Kdybychom dál používali celé původní šestnáctibitové pole, potřebovali bychom s pevným dodatkem 19 bitů.

| Dosud přijatých voleb | Možné záznamy voleb | Rozlišitelných případů A | B | Nejvíc nových tříd uvnitř jedné staré | Dodatek |
|---:|---:|---:|---:|---:|---:|
| 13 | 8 192 | 8 192 | 8 192 | 1 | 0 bitů |
| 14 | 16 384 | 16 381 | 16 383 | 2 | 1 bit |
| 15 | 32 768 | 32 317 | 32 503 | 3 | 2 bity |
| 16 | 65 536 | 52 784 | 55 400 | 5 | 3 bity |
| 17 | 131 072 | 56 092 | 63 375 | 3 | 2 bity |
| 18 | 262 144 | 27 727 | 34 635 | 2 | 1 bit |

Při novém společném číslování se mění i samotná čísla. Pro 55 400 případů pořád stačí 16 bitů, stejně jako předtím pro 52 784. Zachovat starý kód je skutečné dodatečné omezení konstrukce. Přechod na novou soustavu čísel je možný včas, když jsou potřebné informace ještě k dispozici. Neumí napravit dřívější ztrátu.

## Kolik stojí vědět, kdy je hotovo

V okamžiku k si představme dvě dosavadní cesty. Vyzkoušíme **všechny** společné konce o délce 18 − k a každou povolenou otázku. Shodné řádky budoucích výsledků lze sloučit, odlišné je nutné uchovat odděleně. Označme jejich počet Rₖ.

- Na konci stačí a je nutné rozlišit R₁₈ možností. To je **15 bitů v A a 16 bitů v B**.
- Při známém okamžiku zvenčí musí stroj pojmout největší Rₖ. V A je to 56 092, v B 63 375. V obou případech tedy **16 bitů**. Stačí číslovat každé k od nuly, stejná čísla lze v jiných okamžicích znovu použít.
- Bez známého času musí stroj navíc průběžně rozlišit „ještě ne“ a „hotovo“. Dvě různé délky k a j s k < j jsou vždy odlišitelné. Po libovolných společných 18 − j volbách může druhá historie odpovědět a první ještě nemůže. Všechny okamžiky tedy potřebují navzájem oddělené zápisy. Jejich součet vychází 201 684 pro A a 218 679 pro B. **Přesně 18 bitů v obou případech.** Stačí sestavit jednu řadu čísel s navazujícími rozsahy pro jednotlivé okamžiky. Číslo určuje i rozpracovanost. Další počítadlo není potřeba.

Samostatná informace o připravenosti je součástí tohoto posledního tvrzení. Pokud by člověk před koncem nikdy nesměl číst a čas by byl znám jen jemu, argument s dvěma délkami by nebyl automaticky platný.

## Ze skutečného chování rovnou na čip

Výpočet tříd jsme provedli dvěma způsoby. První přímo porovná celou budoucnost. Druhý vychází z posledních odpovědí a postupuje zpátky. Každý dřívější stav určuje uspořádaná dvojice následujících tříd. Shoda obou složek dovoluje sloučit dnešní stav, jediná neshoda ukazuje, kterou budoucí volbu ještě potřebujeme. Tím vznikly i hotové přechody. Prvních třináct událostí nemá žádné shody, takže do té doby stačí připojovat bity. První tři dvojice se v A slily po čtrnácté události.

- [Příjemce A](choices.e24) používá 885 464 B pevných pravidel, [příjemce B](extension.e24) 981 088 B. B je úplná samostatná náhrada A. Při fyzickém porovnávání byly nahrány současně. Obě pravidla obsahují přechody a pevnou čtečku. Nepotřebují váhy, text, slovník, operace nad logity ani původní K a V.
- [Původní model na Lenovu](results/on-original.jsonl) jsme u 155 vybraných historií nechali provést plné i složené přehrání a vrátit všech 63 odpovědí. Jde o 19 530 ID. Mezi nimi jsou všechna čtyři dokončení výše uvedených pěti prefixů. To je oddělená kontrola skutečného výchozího modelu.
- U hotových přijímačů jsme na [Macu](results/arm/) i [Lenovu](results/x86/) zkusili obě hry a oba režimy času. U každého ze 4 × 262 144 průběhů jsme přenesli a porovnali i slovo po každé z 18 událostí. Na každý stroj připadlo **18 874 368 stavů a 65 536 000 výstupních ID**. Tyto výsledky ověřují čtečky proti celému naměřenému souboru. Nejde o tolik nových vyhodnocení neuronové sítě.
- [596 předání](results/handoff.jsonl) zkusilo i nedokončené historie. Příjemce dostal dvoubajtové číslo se známým časem nebo tříbajtové bez něj. Zbývající volby a dotaz přišly v dalších požadavcích. Mezi událostmi držel kód v jednom 32bitovém aplikačním slově. Šířky 15, 16 a 18 popisují požadovaný počet bitů v tomto slově, ne velikost celého fyzického počítače.

**Co jsme zaplatili za volnost změnit zadání.** Při nové otázce bylo nutné vrátit se k původním pozorováním a v tomto případě i k modelu pro ještě neznámé výsledky. Jednou odvozený malý stav zaručuje jen budoucnosti, podle kterých jsme ho odvodili. V [pokusu 25](../25-poradi-udalosti/README.md) necháváme z celého zadání právě jednu dvouhodnotovou otázku.
