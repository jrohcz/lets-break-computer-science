# 19 · Co musí přežít

**Kolik informace o minulosti musí přejít na druhý počítač, když o další akci rozhodne člověk až potom?**

Na Macu mini (arm64) a Lenovu ThinkCentre M92p (Ivy Bridge, x86-64, jedno jádro, RAM po PXE) jsme použili stejný [BitNet z experimentu 15C](https://github.com/jrohcz/lets-break-computer-science/tree/f2ea39fe7bd89f082b699689bcc4e44f4792bf36/15-zero-os-x86-datacenter). Původní experiment 18 obnovoval model z historie ID. Tady zkoumáme, zda může historie sama být kratší, co ještě musí příjemce vědět a kolik za rekonstrukci zaplatí. 15. prosince 2026.

[Jak experiment zopakovat](RUN.md) · [Plán před měřením](PLAN.md) · [Audit výsledků](results/summary.json) · [Samostatný program bez modelu](machine.py) · [29bajtový příběh](results/files/story-0.e19)

## Mezera, která se projeví po 241 tokenech

Vezměme dvě možné minulosti. První začíná po značce BOS tokenem `Let` (ID 958). Ve druhé je před stejným slovem jedna mezera, ` Let` (ID 1273). Pak vždy vybíráme token s nejvyšším skóre.

Model v obou případech napsal příběh o návštěvě zoo. **Všech dalších 254 ID bylo shodných** až do limitu tohoto rozhraní. Příběh ještě nedospěl k EOS. Z hlediska čtenáře, který dostane jen zbytek automaticky generovaného textu, můžeme mezi těmito dvěma počátky úplně zapomenout rozdíl.

Teď necháme model vytvořit prvních 241 společných tokenů. Před dalším krokem smíme přidat jediný nový vstup.

| Původní token | Další ID bez zásahu | Další ID po vložení ` to` (269) |
|---|---|---|
| `Let` | ` Tom` (501) | ` Tom` (501) |
| ` Let` | ` Tom` (501) | ` Lily` (363) |

Připravili jsme dva nezávislé soubory [0.e19](results/fork/0.e19) a [1.e19](results/fork/1.e19) po 18 B. Každý obsahuje jen jednu opravu vůči modelu. Lenovo v obou případech přepsalo aktivní cache, obnovilo minulost a znovu dalo tyto odpovědi. Souhlasilo i zbývajících 13 automatických ID. [Přímé měření po obnovení](results/fork.json)

### Proč je tady minimum přesně jeden bit

Pro naši dvojici nechť jsou model, obě možné minulosti, aktuální okamžik a povolené akce veřejné. Přenáší se pouze rozdíl mezi běhy. Bez možnosti zasáhnout stačí **0 bitů**. Příjemce může vždy použít stejnou z obou minulostí. Pokud může člověk po přenosu vložit ` to` po 241 krocích, nulabitový příjemce by na stejné zadání musel dát dvě různé odpovědi. Potřebuje nejméně jeden bit. Jeden bit také stačí výběrem počátku. Náklady na veřejný popis zůstávají. Praktické soubory výše jsou obecnější a obsahují hlavičku.

Na obou architekturách jsme prošli 253 okamžiků t = 0 až 252 a 16 voleb vloženého ID. Při každém testu jsme použili shodný automatický prefix délky t a přečetli právě jednu odpověď na zvolený vstup. Z 4 048 párových testů se odpověď lišila ve 111 případech na 70 různých pozicích. Pro samotné ` to` se to stalo v krocích **7, 29 a 241**. Odpověď na tentýž zásah ve všech krocích 30 až 240 tedy souhlasila.

To dává přesnou úlohu s čekáním. Dokud lze pokračovat bez zásahu a položit jednu z povolených otázek později, bit je nutné udržet až do kroku 241 včetně. Od kroku 242 už může za těchto pravidel zmizet. Zásah ukončuje test po jedné odpovědi. Změna množiny otázek, délky odpovědi nebo horizontu může hranici změnit.

[Mac a všechny vypočtené odpovědi](results/depth.json) · [Lenovo a přehrání každého bodu](results/depth_x86.jsonl) · [První ověření obou běhů](results/physical_witness.json)

Dvojici jsme vyhledali podle výsledků. Z původně předem zadaného testu osmi pokračování jsme vybrali kandidáty s čitelnými prvními tokeny. [Vyhledávání](classes.py) pak zkusilo delší průběhy a [další pokus](witness.py) změřil pozdní zásahy. Je to důkaz existence. Záměrný výběr nedává odhad četnosti v běžných textech.

## Přesná cena možnosti volby

Uvažujme nyní všech 2 044 historií `[BOS, x]` pro x = 4 až 2047. Po přenosu přijde jedna otázka. Příjemce buď vrátí další token, nebo nejprve vloží zvolené ID a vrátí token po něm. Tím tato úloha končí. Počet ID zahrnuje i dílčí znaky a části slov.

Každému x patří řádek odpovědí na všechny povolené otázky. Označme počet různých řádků R. Dvěma odlišným řádkům musíme přidělit dva stavy, protože jeden ze sloupců je rozliší. Shodné řádky mohou dostat společné číslo. Pro pevnou šířku zprávy je proto přesné minimum **⌈log₂ R⌉ bitů**. Důkaz předpokládá společný kód a žádný další způsob, jímž by se příjemce o x dozvěděl.

| Povolené volby po předání | R | Minimum | Tabulka na straně odesílatele | Tabulka příjemce | Celý soubor s 8 B hlavičky |
|---|---:|---:|---:|---:|---:|
| Jen další token | 310 | 9 bitů | 2 300 B | 427 B | [2 735 B](tables/1.bin) |
| Navíc tečka | 547 | 10 bitů | 2 555 B | 1 505 B | [4 068 B](tables/2.bin) |
| Navíc i čárka | 1 043 | 11 bitů | 2 811 B | 4 303 B | [7 122 B](tables/3.bin) |
| Bez zásahu nebo jedno ze 16 ID | 1 920 | 11 bitů | 2 811 B | 44 880 B | [47 699 B](tables/17.bin) |

Už 1 043 řádků přesahuje 1 024 možností deseti bitů. Původní x se vejde do 11 bitů. Tím máme pro tuto rodinu také přesných 11 bitů při jakémkoli bohatším rozhraní, které zahrnuje první tři volby a jehož ostatní stav je dán x a veřejnými pravidly. Při samotném čtení tří automaticky pokračujících tokenů jsme samostatně naměřili 1 086 tříd.

[Mac](results/native.txt) a [Lenovo](results/answers.jsonl) se shodly na 49 056 ID včetně osmi automatických kroků pro každý vstup. [Kompilátor](compile19.py) z těchto dat sestavil čtyři konečné stroje. [Jejich samostatný interpret](machine.py) čte pouze binární tabulku. Největší provedení bylo vyčerpávajícím způsobem ověřeno na všech 34 748 kombinacích. Souborové velikosti nezahrnují interpret. Textový výpis bitů z příkazové řádky slouží člověku, uvnitř tabulky jsou hodnoty bitově zabalené. Tabulky pokrývají právě vymezené jednorázové otázky. [Rozklady včetně reprezentantů tříd](results/partitions.json)

## Ze 192 bajtů na 29

V původním [záznamu 18](reference/1-mac.e18) bylo 20 ID promptu včetně BOS a 109 vygenerovaných ID. Známe tedy posledních 128 rozhodnutí po BOS. Při přehrávání zkusíme na každém místě předpověď téhož modelu. Uložíme jen odchylky. Je jich osm na pozicích 6, 9, 11, 12, 13, 16, 17 a 18. Všechny nastaly už v promptu. Odchylka označuje rozdíl od predikce bez ohledu na původ tokenu.

**Dvanáctibajtová hlavička** obsahuje formát, CRC32 obsahu modelu, délku n, doslovnou část j, počet oprav k a pozici poslední opravy e. Číslujeme od 1 po BOS. Prvních j tokenů zapíšeme po 11 bitech. Známe poslední opravu, takže při k > 0 zbývá vybrat k−1 pozic z e−j−1. Každá oprava má 2 047 hodnot, protože predikovaný token je vyloučený. Model se v každém kroku řídí již opravenou historií.

Pro pevné n, j, k a e má zbytek přesně `C(e−j−1,k−1) × 2047^k` možností, když dovolíme všechny posloupnosti ID včetně vynuceného pokračování. U k = 0 je možnost jediná. Číslo kombinace a pořadí oprav lze zakódovat společným indexem. U příběhu s j = 0 je to `C(17,7) × 2047^8`, tedy **103 bitů** po zaokrouhlení nahoru. Se zarovnáním jde o 13 B dat. K tomu 12 B hlavičky a 4 B CRC32 vypočteného ze zápisu i rekonstruovaných ID. Celkem [29 B](results/files/story-0.e19). Jedná se o nejkratší soubor z vyzkoušených řezů této rodiny kódů. Obecné minimum pro konkrétní příběh neznáme.

Model a pravidla vyhodnocení už musely být na obou stranách. Přenesená data dovolila rekonstruovat všech 129 známých ID a zbývajících 66 výstupů včetně EOS. Původní výpočet a nové zařízení nepotřebují sdílet živou paměť. Pro pět dalších příběhů s 96 vygenerovanými tokeny vyšly nejkratší soubory na 16, 27, 26, 25 a 26 B. U prvního model sám doplnil i prompt. Tři pozdější zásahy v hlavním příběhu při zachování původního zbytku vedly k 26 odchylkám a 63 B. Náhodná kontrola potřebovala všech 192 B. [Všechny řezy a opravy](results/files/sizes.json)

### Cena v čase, přenosu a energii

Nejprve řídil přehrávání klient na Macu přes rozhraní 18. Obnova z 29 B v něm vyžadovala přenos 240 B tam a 6 192 B zpět, protože staré rozhraní vracelo každý přepočítaný token. [Nový dekodér v C](native19.c) počítá přímo na x86 bez OS. Až po přepočtu ověří kontrolní součet. Při požadavku 29 odpovídá rovnou prvním novým ID.

| Doslovně zapsaná ID po BOS | Soubor | Odesláno | Zpět | Jen obnova | Do nového ID | Energie pouzdra do ID |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 29 B | 53 B | 48 B | 150,64 ms | 151,82 ms | 1 471 mJ |
| 19 | 43 B | 67 B | 48 B | 136,72 ms | 137,94 ms | 1 334 mJ |
| 43 | 76 B | 100 B | 48 B | 118,14 ms | 119,38 ms | 1 156 mJ |
| 75 | 120 B | 144 B | 48 B | 92,51 ms | 93,65 ms | 900 mJ |
| 107 | 164 B | 188 B | 48 B | 65,72 ms | 67,01 ms | 641 mJ |
| 128 | 192 B | 216 B | 48 B | 47,58 ms | 48,72 ms | 454 mJ |

Pro známou část používáme čtveřice z experimentu 18. Pro dopočítání chybějících ID se musí postupovat po jednotlivých krocích. **Menší soubor tu stojí asi trojnásobný čas a energii při obnově.** Když se rozdíl 163 B přenáší jednou po domácím gigabitu a záleží na odezvě, vychází lépe doslovný záznam. Krátký záznam má smysl tam, kde se mnoho stavů ukládá a málo jich je potřeba oživit.

Časy jsou mediány sedmi pokusů po jednom zahřátí v promíchaném pořadí. Oba sloupce času měří nezávislé požadavky na klientu. Energie je Intel RAPL Package během výpočtu na Lenovu až do prvního nového ID. Nezahrnuje Mac, čekání nebo celý počítač. Bajty zahrnují aplikační hlavičky daného požadavku a odpovědi. Mimo jsou UDP/IP, Ethernet, řízení testu, načtení vah, čtení souboru, vymazání paměti, kontroly a následné streamování. Cena vytvoření souboru na odesílateli se do obnovy nepočítá. Zpětné odvození oprav z hotových ID vyžaduje průchod modelem.

[Klientem řízené měření](results/costs.jsonl) · [Přímé měření na Lenovu](results/onchip.jsonl) · [Pokračování přímo ze souboru](results/direct.json). Při 195 kontrolách jsme proti referenčnímu kroku 15C na Lenovu porovnali celkem 149 876 736 platných bajtů K a V včetně opakování. Rozdíl byl nulový. Srovnání mezi procesory sleduje ID a kontrolní součty. Shodu každého logitu jsme netestovali.

## Dvě hranice přesné obnovy

**Stejný text může mít dvě různé historie ID.** Ve větě *Once upon a time, a little girl found a very old computer in a box.* jednou rozdělíme token `Once` na `On` a `ce`, podruhé ` girl` na ` g` a `irl`. V obou případech má model 21 vstupních ID se stejnou poslední tečkou. Z jedné podoby pokračoval ` She`, z druhé ` It`. Jde o platné posloupnosti ID se stejnou dekódovanou větou, jednu z nich bychom mohli vytvořit postupným skládáním textu. Při jednotné kanonické tokenizaci celé věty se tato volba neobjeví. [Vstupy a výstupy](results/same_text.json)

**Ani stejná ID nemusejí určit budoucnost, má-li řadič vlastní stav.** Přidali jsme přesně určený test výběru ze dvou kandidátů. Počáteční 16bitové číslo volí přes veřejnou funkci šestnáct postupných rozhodnutí mezi prvním a druhým kandidátem. Je to účelově malá vzorkovací politika s úplným výčtem. Původní běh E18 vždy vybíral první možnost.

Z 65 536 výchozích čísel vedlo 256 ke stejným prvním osmi volbám i ID. Mezi těmito případy bylo **163 různých odpovědí v dalších osmi krocích**. Se sdílenou historií vyžaduje jejich přesné rozlišení alespoň osm dalších bitů. Osm také stačí výběrem jedné ze zbývajících 256 možností. Při počátečních číslech 1 158 a 417 se shodla všechna ID před předáním i dvanáct kontrolních součtů K a V. Následující volby byly ` inside` a ` in`. Mac řídil výběr, Lenovo přepočítalo pořadí obou kandidátů pro všechny odlišné větve. Při jiném požadavku, například zachování rozdělení místo přesného zopakování jedné cesty, by šlo o jinou úlohu.

[Pravidlo a úplný výčet](sampler.py) · [Data na Macu](results/sampler.json) · [Odpovědi Lenova](results/onchip_samples.json)

## Co z výsledků vyplývá

Přesnější verze původní myšlenky zní takto. **Při společných pravidlech musí přežít právě tolik informace, aby šlo rozlišit minulosti, od kterých některá povolená budoucí interakce vyžaduje odlišnou odpověď.** U konečného souboru historií, veřejné tabulky a pevné délky zprávy jsme tuto cenu spočítali přesně. U bohatšího stroje záleží také na tom, kolik společných pravidel už má druhé zařízení, zda jsou viditelné časování a vedlejší účinky a jak dlouho smí trvat obnova. Zde se za stejný výsledek považují stejná ID.

To vysvětluje, proč nejsou v rozporu nulová cena rozlišení dvou počátků, nutný jeden bit po povolení zásahu a soubor o 29 B pro obnovu celé historie. Každé číslo odpovídá jiné otázce. Program i model tvoří součást společné znalosti. V příběhové části byl předem dostupný model o 2 267 088 B. V omezené jednorázové části jsme jej mohli nahradit konečnou tabulkou.

### Souvislosti a omezení

Rozlišování stavů pomocí budoucích vstupů formálně popsal [Edward F. Moore v roce 1956](https://www.cs.cmu.edu/~cdm/resources/Moore1956-gedanken-experiments.pdf). Příbuzná otázka prediktivně dostačujících stavů pro stochastické procesy je v [práci Shaliziho a Crutchfielda](https://csc.ucdavis.edu/~cmg/papers/cmppss.pdf). V našem testu vybírá budoucí vstup pozorovatel a výstup je přesné ID. Zápis odchylek navazuje na princip [deterministického přehrávání](https://www.usenix.org/legacy/event/osdi02/tech/full_papers/dunlap/dunlap_html/index.html). Číslování možností používá princip [enumerativního kódování podle Covera](https://isl.stanford.edu/~cover/papers/transIT/0073cove.pdf). Přínosem tohoto pokusu je konkrétní realizace, kontrolovatelné svědectví a cenové srovnání na dvou strojích. Historickou prioritu si nenárokujeme.

Předem zadané H1 až H4 vyšly. [Plán](PLAN.md) má lokální otisk bez externího časového razítka. Přímý firmware E19, rozsáhlý test opožděného zásahu, výběr konkrétní dvojice, kompilace konečné tabulky a podrobnosti vzorkování vznikly při následném zkoumání. Výsledky platí pro tento export, pravidlo aritmetiky a omezené horizonty. Vyzkoušeli jsme jeden fyzický M92p. Experiment neměří obecnou výhodu odstranění operačního systému.

Další otázka je, jak se změní minimum, když současně stanovíme cenu veřejné tabulky a termín odpovědi. Například v naší šestičlenné nabídce se do mediánu 100 ms vešel nejkratší soubor se 120 B. U 29 B by bylo potřeba čekat déle. Takové omezení už propojuje počet rozlišitelných stavů s fyzickou cenou výpočtu.
