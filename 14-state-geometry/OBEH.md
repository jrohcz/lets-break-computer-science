# Kterých částí se při obsluze dotknout?

[Změňte cenu směru a šum](hmota.html#focus) · [Změňte jen sled požadavků](hmota.html#workload) · [Výsledky](results/focus_best.csv)

Představ si, že vidíš jen neznámou hmotu. Některé její části se po pohybu ustálí. Jiné stačí přidržet na okamžik. Co opravdu potřebuješ zjišťovat, když jedinou odpovědí zařízení je dnešní obsazenost?

Po [úplném odečtu](DRAHY.md) a [směrování jediného dotazu](VYBER.md) zkusíme ještě jednu možnost. Čas zjistíme jednou a na okamžik ho přidržíme. Výsledek stále odečteme ze skutečné polohy po provedení příkazu. Každý pomocný údaj po použití uvolníme. Tato zkouška přibyla až po prvním porovnání. Je to návrh konkrétního způsobu obsluhy, nikoli odvození nejnižší energie všech možných zařízení.

## 1. Dvě různé práce mohou vyžadovat dva různé tvary

| Znak | Jak se přepíná obsazenost | Jak se posunuje čas |
|---|---|---|
| B | Osm přímek o dvou polohách | Tři stejné přímky |
| A | Osm otevřených oblouků mezi protilehlými póly | Tři stejné oblouky |
| R | Osm uzavřených kruhů se dvěma póly, vždy půlotáčka vpřed | Tři stejné kruhy |
| Q | Čtyři kruhy se čtyřmi polohami, každý pro dvě místa | Jeden čtyřpolohový kruh a jedna přímá dvojice |

První znak vybírá způsob pohybu osmi značek, druhý vybírá čas. Například **BQ** má osm samostatných dvojic a dvě pohyblivé části pro čas. Zařízení BB drží vše na jedenácti přímých dvojicích, QQ potřebuje šest částí. Otevřený oblouk a přímka vyžadují stejné volby směru. Je tedy šestnáct fyzikálních kombinací, ale jen devět různých rodin řídicí logiky.

1. Na začátku příkazu zachytíme tři znaménka časové části. Nikde se nepřebírá číslo dneška zvenčí.
2. U úpravy vybereme potřebné místo. U B a A zjistíme jeho polohu kvůli správnému směru pohybu. U Q zjistíme dvě znaménka jednoho páru, která společně určují směr. R prohodí polohy stejným směrem, před úpravou se na značku nemusíme dívat.
3. Na dobu pulzu zachytíme právě jeden povolený směr. Při posunu času se pohne vždy jedna časová část i u konstantních rozvrhů. Místní odečet by jejich rozpoznání zdarma nedovolil. U úpravy se pohne jedna část se značkou. Cílem je vždy sousední poloha.
4. Po zachycení v novém minimu vybereme jediné místo odpovídající dnešku. Z původního natočení a příkazu známe jeho zamýšlenou polohu. Fyzicky čteme jedno znaménko. Čas znovu neměříme. Chybný pohyb včetně chybného posunu času proto započítáme jako selhání, i kdyby odpověď náhodou vyšla. Potom se všechny dočasné údaje vymažou.

Limit jednoho pohybu se týká přechodu mezi dvěma ustálenými stavy nosiče stejně jako v pokusu 13. Pokud by zahrnoval i všechny okamžité změny v detektoru a napájení, nesplní jej ani původní zapojení. Externí příkaz je během obsluhy stabilní. Při úpravě držíme jeho původní vstup. Hodinový vstup nepřináší fázi.

## 2. Osm fází dvěma jednoduchými pohyby

Předepíšeme pouze cestu procházející všemi osmi rozlišitelnými kombinacemi tří znamének. Každý krok, včetně zavření cesty, změní jedno z nich. Fixujeme první polohu. Ze 7! = 5 040 pořadí vyhovuje dvanáct. Z nich čtyři umožní na čtyřpolohovém kruhu vždy stejný směr. Ukázkou je oběh číslo 3, zvolený pro BQ při devíti stejně častých příkazech.

| Čas | Kruh | Přímka | Další krok |
|---:|---:|---:|---|
| 0 | 0 | dole | Kruh vpřed |
| 1 | 1 | dole | Nahoru |
| 2 | 1 | nahoře | Kruh vpřed |
| 3 | 2 | nahoře | Dolů |
| 4 | 2 | dole | Kruh vpřed |
| 5 | 3 | dole | Nahoru |
| 6 | 3 | nahoře | Kruh vpřed |
| 7 | 0 | nahoře | Dolů |

Kruh postupuje jen dopředu. Při čtení obou jeho průmětů v pořadí 00, 01, 11, 10 a třetího znaménka jako horní polohy přímky vyjdou pro ověření čísla 0, 1, 5, 7, 3, 2, 6, 4. U původního oběhu je potřeba i zpětný směr. Úspora jednoho výstupu tedy plyne z průběhu fyzického pohybu.

Při syntéze jsme pro každou rodinu použili také původní pořadí s přímým výpočtem fáze z postupných parit, označené −1. Stejné pořadí nese číslo 0 s obecně generovanou logikou. Celkem máme 9 × (1 + 12) = **117 skutečně mapovaných zapojení** pro tuto část. Pro každý tvar pohybu dostala vlastní volbu i binární rodina. Větev A přebírá logiku B, náklady dráhy, reference, pohonu a změnu odečtu platí zvlášť.

[Generátor](focus.py) · [Všechna pořadí](sweep.py) · [Skutečné obvody](results/tours.csv) · [Kontrola](check_focus.py)

Pro každé zapojení prošlo všech 65 536 vzorů vodičů. Nevybrané snímače mohou při rozhodování vracet cokoli. Ve všech 18 432 stavech s příkazem kontrola provede fyzický pohyb, znovu vybere přítomnost, ověří pozorování i obnovu správné budoucnosti. Výběr, rozhodnutí o pohybu a ustálený výstup jsou oddělené části ověření. Zkouška odmítá tři úmyslná poškození. Celkem jde o 7 667 712 surových kombinací a 2 156 544 požadavků s kontrolou pohybu.

## 3. Základní porovnání včetně spolehlivosti

Užíváme [meze materiálu a síly](DRAHY.md) včetně délky pulzu π/2 ns. Pevná doba měření, η = 1, λ = ⅓, přesné natočení i časování, 300 K. U všech sestav je jedenáct instalovaných prahů a stejné špičkové okno 260 kBT. Vypnuté čidlo neodebírá v modelu dynamickou energii. Jeho nevyužitou amplitudu nepřidáváme jinému čidlu. Při konečném měření jediného průmětu Q platíme celou rezervu obou složek kruhu.

Pro tuto zkoušku zpřísňujeme podmínku. Chceme **nejvýše 10⁻⁹ dohromady na jeden požadavek** v rámci započtených jevů. Součtová mez zahrnuje nejhorší předběžnou volbu času a případného cíle, konečný odečet, první dosažení sedla za sekundu klidu, chybu průchodu, sklouznutí a pozdní příchod k minimu. Když přidělíme každému dočasnému kanálu riziko e, přičteme jejich počet krát e. Nezávislost jednotlivých kroků obsluhy se pro součet nevyžaduje. Uvnitř předběžného odečtu mají jednotlivé prvky nezávislé tepelné výchylky a šum. U dvou průmětů stejného kruhu nejprve sdílíme úhlovou výchylku a až pod její podmínkou použijeme nezávislé chyby. Základní e je nula. Neznámé poruchy řízení, nedostatečné ustálení po předchozím požadavku, výroba a zpětné působení čtení musejí projít měřením. Předpokládáme ustálený stav, žádnou korekci přeskoku další změnou.

| Návrh | Prvků | Směrů | LUT4 / LC | Odečtené prahy průměrně | Mez chyby na příkaz | Cena v kBT |
|---|---:|---:|---:|---:|---:|---:|
| BB | 11 | 22 | 57 / 59 | 4,889 | 9,407 × 10⁻¹⁰ | 176 681 |
| **BQ** | **10** | **19** | **54 / 56** | **4,889** | **7,103 × 10⁻¹⁰** | **174 725** |
| QQ | 6 | 11 | 49 / 51 | 5,778 | 5,395 × 10⁻¹⁰ | 181 337 |

Tyto řádky užívají stejně časté časové kroky a každou jednotlivou úpravu. Z devíti příkazů je tedy právě jeden časový v průměru. Při původním oběhu a jeho speciální logice vyšel náskok BQ vůči BB 1,24 %. Po hledání nejlevnějšího oběhu pro každého zvlášť se snížil na **1,1073 %**. Rozdíl 1 956,33 kBT při 300 K odpovídá 8,103 × 10⁻¹⁸ J na příkaz. Právě tolik rozdílové spotřeby mimo model dokáže výsledek obrátit. Klidový příkon je v příkladu nulový. Při jednom požadavku za sekundu by stačil stejný počet wattů.

### Kam odešla energie u BQ

| Položka | kBT na příkaz |
|---|---:|
| Signál a měření | 24 560,00 |
| Prahová rozhodnutí | 9 777,78 |
| 19 směrů i s dočasným zachycením | 19 000,00 |
| Tři dočasně přidržená znaménka fáze | 900,00 |
| Osm povolení míst a časování obou stupňů | 12 000,00 |
| Logika podle osazených LC a zatížené aktivity | 82 370,99 |
| Jedna úhlová reference | 1 000,00 |
| Společná obsluha a 13 průchodů | 20 130,00 |
| Pohyb a obnova potenciálu | 4 985,85 |

Zvolená cena snímače, komparátoru, směrového povelu, krátkodobého zachycení i logické aktivity vychází z [ceníku](MODEL.md). Aktivita počítá také vypnutí detektorů a změny pomocných povelů. Skutečné přechodové kmity, zátěž rozvodů a napětí se zatím v křemíku neměřily. Vlastní délka pulzu neudává rychlost obsluhy. Jen asynchronní rozhodovací cesty mají při rozmístění řádově desítky ns. Přidává se i doba čtení a zachycení částice.

[Účet](focus_cost.py) · [Výběr oběhu](best_focus.py) · [Údaje pro všechna pořadí](results/focus_tours.csv) · [Hranice](results/focus_bounds.csv)

## 4. Pokusy o vyvrácení

**Šum.** Při pevném měření a e = 0 dosáhne společná mez pro celý požadavek 10⁻⁹ v BB při η = 1,001970, v BQ při 1,011056, v QQ při 1,019606. Samostatná podmínka pro jednotlivé mechanismy by připustila vyšší čísla. Sloupec `eta_for_one_event` používá součet. Sloupec `eta_for_one_mechanism` a pro porovnatelnost s prvními pokusy také sloupec `ok` v širokém souboru `focus_best.csv` mají volnější definici. Laboratoř v oddílu 07 a tabulka výše používají přísnější součet. Pro přesnou úhlovou referenci při η = 1 a λ = ⅓ vyhoví oběma definicím stejné kombinace.

**Dočasné údaje.** Pro BB zbývá na jeden z 25 kanálů nejvýše 2,374 × 10⁻¹², u BQ na jeden z 22 kanálů 1,317 × 10⁻¹¹ a u QQ na jeden ze 14 kanálů 3,289 × 10⁻¹¹. Jde o dostupnou rezervu součtové meze při rovnoměrném přidělení. Při e = 3 × 10⁻¹¹ vyhrává v tomto porovnání QQ. Žádné skutečné měření tak nízké chybovosti nemáme.

**Pohon.** Měňme pouze cenu každého směru včetně jeho dočasného zachycení. Její výchozí hodnota je 1 000 kBT. Každé zapojení dává přímku danou zbytkem ceny a počtem směrů. Nejnižší ze všech přípustných přímek je

    BB    154 680,95 + 22 d    při d pod 347,89
    BQ    155 724,62 + 19 d    od 347,89 do 1 826,56
    QQ    170 337,12 + 11 d    nad 1 826,56.

Přesné průsečíky a další samostatné změny ceníku jsou v [focus_prices.csv](results/focus_prices.csv). V samotném bodě zvratu je remíza. Při zachování ostatních cen převrátí pořadí ve prospěch BB i zvýšení ceny jedné úhlové reference nad 2 956,33 kBT. Čistě binární reference z pokusu 13 s vestavěným držením měla 31 LUT4. Požaduje jiné rozhraní. Přímý převod těchto 31 LUT4 na energii nelze z měření vyvodit. Stačí, aby její integrace snížila celkový účet oproti námi oceněnému BB o více než 1,1073 %, a BQ už nejlevnější nebude.

## 5. Změň jen provoz

Jak často se opravdu stane, že jedna časová událost připadá na osm úprav? Teď neměníme nic v hmotě. Zvolíme libovolný stacionární sled obou druhů příkazů. Nechť p je podíl časových kroků a u pravděpodobnost, že dva sousední příkazy jsou oba časové. Úpravy volí každé místo rovnoměrně a nezávisle. Počáteční vnitřní poloha je rovnoměrná a nezávislá na požadavcích. Každý příkaz permutuje polohy. Tím jejich rovnoměrnost zůstane i po libovolné předepsané historii. Platí

    max(0, 2p−1) ≤ u ≤ p.

Každý bod trojúhelníku je přípustný. Četnosti sousedních dvojic (úprava–úprava, úprava–čas, čas–úprava, čas–čas) jsou 1−2p+u, p−u, p−u a u. Lze z nich vytvořit stacionární dvoustavový Markovův řetězec dělením každého řádku jeho součtem. Při u = p žijí oba druhy odděleně. Jde i o limitu velmi dlouhých úseků.

U všech mapovaných zapojení spočítáme aktivitu z 81 dvojic příkazů včetně změny z předchozího ukončení na nový požadavek. Zbylé části ceny se mění jen s p. Za stejných požadavků na spolehlivost jako výše má každá kombinace tvar **a + b p + c u**. Nejlevnější je vždy dolní obálka těchto ploch. Průniky polorovin lze spočítat přímo bez náhodné časové řady. V každém bodě se znovu vybírá nejlepší oběh i pro BB. Používáme nezkrácené vážené aktivity. Od starší tabulky zaokrouhlené na osm desetinných míst se cena liší nanejvýš o 0,000003 kBT.

| λ = ⅓, η = 1 | BQ přechází do QQ | U QQ se mění oběh 3 na 1 |
|---|---:|---:|
| Co nejčetnější střídání druhů příkazů | 36,6668 % | 60,2415 % |
| Nezávislé příkazy, u = p² | **37,6275 %** | **60,2415 %** |
| Velmi dlouhé souvislé úseky | 39,3359 % | 60,2415 % |

Při stejných 38 % časových kroků tak při nezávislém výběru vyjde QQ a při dlouhých souvislých úsecích BQ. Při 90 % časových kroků a nezávislém výběru vychází QQ na 162 785 kBT, BB na 180 186 kBT. Výhoda je 9,66 %. Při λ = 1 vyjde na celém trojúhelníku nejlevněji BB. Sled příkazů rozhoduje vedle samotného šumu a fyziky bariér. Výsledek se nevztahuje na záměrný výběr obsazených termínů ani na prázdný kalendář s výhradně časovými kroky.

[Výpočet](demand.py) · [Koeficienty](results/demand.csv) · [Oblasti](results/demand_regions.json) · [Řezy](results/demand_ranges.csv) · [Příklady](results/demand_cases.csv)
