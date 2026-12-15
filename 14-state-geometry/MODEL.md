# Co platí hmota a co jsme jen ocenili

Toto je specifikovaný fyzikální model. Obě historie Ember jsou měření třetích stran. Zapojení pro iCE40 jsou výsledky syntézy a propojení. Žádné číslo energie či odolnosti modelovaného zařízení není laboratorním měřením. Bez konkrétní látky, geometrie, pohonu a odečítacího řetězce neexistuje jediná absolutní cena jedné změny.

## 1. Co se po každém příkazu platí

Stav drží částice na omezené přímce nebo úhel v periodickém potenciálu. Jedna stabilní souřadnice se smí přemístit do sousedního minima. Zbytek prostředí neposkytuje žádný nezapočtený trvalý stav. Přípravu, výběr směru, časování, zesílení, čtení a zachycení pulzu započítáváme jako další práci. Jediná změna na úrovni stabilních míst neznamená jediný pohyb elektronů v celé soustavě. Fázi představuje připnutý úhel vůči referenci. Volně běžící oscilátor by měl další náklady na synchronizaci, udržování a drift.

| Zkratka | Uložení obsazenosti | Čím se určí aktuální místo |
|---|---|---|
| B11 | Osm přímek o dvou polohách | Tři dvojpolohové přímky, cyklický Grayův sled z 13, zastavení u konstant |
| P3 | Osm krátkých přímek | Obvod čtverce 3 × 3, střed zakázán |
| P4 | Stejné | Obdélník 4 × 2 |
| P8 | Stejné | Obdélník 8 × 2, dvě reprezentace téhož času |
| C4 | Čtyři kruhy po čtyřech polohách | Čtyřkruh a přímka se dvěma polohami |
| C8 | Čtyři osmikruhy, stejný význam po půlotáčce | Osmikruh |
| Mix | Čtyři čtyřkruhy | Osmikruh |
| Rotor | Osm krátkých přímek | Osmikruh |
| Reliéf | Sedm krátkých přímek a společná plocha | Dvě přímky po šestnácti polohách sdílejí čas a poslední značku |

Návrhy s krátkými přímkami v tabulce dostávají ve svůj prospěch plný rozsah na každou dvojici. Všechny dlouhé přímky obsahují pouze lokální kroky ±1. Zvláště P8 ani Reliéf nepřecházejí mezi krajními polohami zkratkou. U každého návrhu činí průměr přes rozvrhy 254/256 změny na posun, u libovolné úpravy právě jednu. Náklady průměrujeme přes devět stejně pravděpodobných příkazů a rovnoměrné počáteční rozvrhy. Riziko porovnáváme v nejhorším případu.

## 2. Čtení

Energie je uvedena v násobcích kBT, při 300 K vychází kBT = 4,141947 × 10⁻²¹ J. Tato část porovnání vyžaduje stejnou převodní citlivost, stejnou kapacitu na kartézskou osu a stejný základní rozptyl nezávislého gaussovského šumu. Normalizace odpovídá CV²/2 a základní odchylce √(kBT/C). Celkové okno signálu Σ Aᵢ²/2 je 260 v těchto jednotkách při všech pokusech s pevným odečtem. A je poloviční rozsah přímky nebo poloměr kruhu v násobcích základní odchylky. Uvnitř přímky zůstává část rezervy nevyužita. Jde o shodné špičkové okno celé soustavy. Jednotlivé amplitudy se mohou lišit. Předpokládanou cenu plného nabití platíme i u menších okamžitých odchylek.

Šumový násobek η udává směrodatnou odchylku detektoru vůči zvolené jednotce. Je to společná podmínka pokusu. Zmenšení η by v laboratoři mohlo vyžadovat lepší snímač, jinou šířku pásma nebo delší dobu měření. Nepřičítáme ho jako bezplatnou výhodu jednomu návrhu. Zkoumáme řezy při stejném η. U plynulé nebo opakované integrace se naopak delší doba placeného měření účtuje.

Nejdřív umístíme polohy přesně do středů. Pro Pq je váha w = (q−1)², pro Cq je w = 1/sin²(π/q). Volíme Aᵢ² = 520 wᵢ / W, W = Σ wᵢ. Tím maximalizujeme nejmenší odstup m = √(520/W). Stejné poloměry a numerické přerozdělení uvnitř této rodiny pro minimalizaci nejhorší chyby při η = 1 jsou oddělené kontroly v channel.csv. Při dvou médiích přerozdělujeme zdroje mezi typy. Nejde o globální optimalizaci všech možných algoritmů.

Přímka má u kraje jednu chybovou stranu, uvnitř dvě. Q je horní chvost standardního normálního rozdělení. U pevných středů tak chyba vychází Q(m/η) nebo 2Q(m/η). Na kruhu měříme dvě kartézské složky a přikládáme q/2 půlicích přímek. Správný výsek je průnik dvou polorovin. Při chybě reference δ nahradíme m vzdálenostmi A sin(π/q ± δ). Chyby obou hran jsou u C4 nezávislé. U C8 jsou záporně korelované. Pro pevnou polohu počítáme průnik integrálem, pro tepelnou směs používáme konzervativní součet s omezením na 1. Sloupec overlap_bound v physics.csv omezuje zanedbaný překryv shora součtem součinů obou chvostů po podmínění na polohu. Čtyři rozhodnutí nad osmikruhem tedy nepovažujeme za čtyři nezávislé vzorky.

Riziko celého fyzického stavu je 1 − Π(1−pᵢ), přes přípustné polohy bereme maximum. Chybná identifikace a odmítnutí se počítají jako selhání. V prvních osmi návrzích vykazujeme i průměr při rovnoměrné fyzické poloze. U Reliéfu je standardní průměr v channel.csv geometrický přes celou plochu. Nezávislá kontrola v aliases.csv používá rovnoměrné rozvrhy a v každém rovnoměrně dosažitelné reprezentace. Uznává i záměny zachovávající rozvrh, zvlášť záměny zachovávající pouze aktuální odpověď. Přepočítává také nejlepší možné jednorázové rozhodnutí při tomto prioru po kvantování odečtu. Tato vstřícná kontrola neposkytuje zdarma skutečnou rozhodovací elektroniku.

## 3. Stabilita v klidu a chvění uvnitř polohy

Délku sousedního kroku označme a. Poloha u se měří od středu důlku v násobcích a. Uvnitř je U(u)/kBT = β sin²(πu), −1/2 ≤ u ≤ 1/2. Na kruhu se potenciál opakuje, na přímce se kraj nepropojuje. Po ustálení má výchylka hustotu úměrnou exp(−U/kBT). Při čtení přímky omezujeme výstup na jmenovitý rozsah. U kruhu přičítáme k odchylce reference ještě 2πu/q. Výsledky tvoří integrál přes rovnovážnou hustotu. Kontrola používá i vyšší řády kvadratury a nezávislé vzorkování vzácných událostí se změnou rozdělení a převážením. Na úrovni celé přímky se nepředstírá, že teplo pouze přičetlo nezávislý šum k detektoru.

Výška β je fyzikální náklad na vytvoření potenciálu. Nemusí se celá pokaždé disipovat. Omezujeme ji samostatným společným rozpočtem 550 kBT. Máme M prvků a L jednotlivých sousedních průchodů, u Pq je to q−1, u Cq je to q. Volíme

    β = 550 / [M + λ (L − M)].

Hodnota λ = 0 předpokládá společný zdroj připnutí pro celý prvek. Při λ = 1 je každý sousední průchod stejně nákladný jako vlastní prvek. Lineární přechod je scénář citlivosti, nikoli odvozená vlastnost konkrétního materiálu. V každém bodě mají všechny prostředky stejnou β. Parametr zahrnuje i předpoklad, jak drahé je dosáhnout dělení na více poloh. Pro konkrétní materiál se musí změřit.

Únik aproximujeme silně tlumeným Kramersovým modelem. Na přístupného souseda je rychlost π β D/a² · exp(−β), kde D je difuzivita. Pro klid t = 1 s účtujeme každý první únik včetně případů, které by se vrátily do výchozí polohy. Součet rychlostí Γ dává pravděpodobnost 1 − exp(−tΓ). Vně konců přímky není další stabilní soused. Kontrola ve sloupci diffusion_to_hopping_ratio v limits.csv porovnává efektivní difuzi pro nekonečný periodický potenciál podle Lifsonova a Jacksonova vztahu s přibližnou rychlostí. Není to přesný výpočet první pasáže na konečné přímce. Nejisté extrémy s nízkými bariérami nepoužíváme jako důkaz dobrého zařízení.

## 4. Posun a následné zachycení

Na dobu τ = 1 ns lokálně uvolníme potenciál vybraného prvku. Na přímce působí konstantní síla, na kruhu její tečná obdoba s konstantním momentem. Po pulzu se obnoví potenciál a bod se zachytí v nejbližším důlku. Přišly by v úvahu například polohy nabité částice nebo úhel magnetizace, ale netvrdíme, že konkrétní RRAM dovolí takto přepínat potenciál. Model předpokládá, že budicí pole jde vytvořit, aniž ruší sousedy.

Při tření γ a D = kBT/γ musí být síla F = γa/τ. Jmenovitá práce je Fa/kBT = a²/(Dτ) = Wₚ. Převodní délka je stejná pro všechny návrhy. Referenční rozteč a₀ je definována vztahem a₀²/(Dτ) = 800. Při stejném okně čtení pak pro přímku a²/a₀² = 11/W, na kruhu navíc násobíme [π/q / sin(π/q)]². Platíme délku oblouku. Pouhý rozdíl koncových napětí pohyb nepokrývá.

V jednotkách rozteče po pulzu leží bod na

    u + (1 + ε) + √[2(1 + ε)/Wₚ] Z,

kde Z je standardní normální veličina a ε relativní odchylka délky pulzu. Pod 0,5 jde o nedotažení. Nad 1,5 o přeskočení, pouze když za cílem existuje další stabilní poloha. Při zastavení na konci přímky se poloha nasytí. Pro růst síly o faktor k se úměrně zkracuje trvání, takže cílová dráha je stejná a práce se násobí k. U extrémního k může reálný pohon selhat na šířce pásma. Takto získaný výsledek je podmíněný.

Další kontrola používá princip reflexe pro Brownův pohyb s driftem. Přičte i možnost přechodného překročení hranice nežádoucí sousední polohy a pozdějšího návratu. Je to horní mez s možným dvojím započtením. Nezaměňujeme ji s počtem mikroskopických přechodů přes libovolnou rovinu v nepřipnuté fázi. Při čistě pasivních jednosměrných nezávislých přeskocích má počet skoků Poissonovo rozdělení. Pravděpodobnost právě jednoho je μ exp(−μ) ≤ 1/e. Tato kontrola vylučuje tento konkrétní způsob časování, nikoli všechny autonomní fyzikální oscilace.

## 5. Spolehlivost, další pozorování a opravy

Pro každý návrh požadujeme zvlášť nejvýše 10⁻⁹ pro nejhorší odečet, pro první únik za sekundu a pro jeden skutečný pohyb. To je volba experimentu. Dva odečty, držení a pohyb dávají společnou horní mez 4 × 10⁻⁹ pro tyto čtyři příležitosti. Nejde o garanci na celý život přístroje ani o měřené riziko celého systému. Vnější ovládání musí dodat přijatý příkaz, pracovat bez dalších chyb a před začátkem pohybu zachytit polaritu. Zvlášť jsme zkoušeli odchylky délky impulzu, úhlové reference a výšky bariér. Neznámou poruchovost samotného kontroléru nepřidáváme jako vymyšlené číslo.

Opakovaná měření průměrují analogový signál před prahovým rozhodnutím. Tepelná výchylka je během odběru pevná. Při společném podílu rozptylu ρ po r vzorcích zůstává faktor η √[ρ+(1−ρ)/r]. Pokud mez leží níž než tento zbytek, žádný počet vzorků nepomůže. Například osm přímých hladin v P8 vyžaduje při η = 1 a λ = 0 šest nezávislých vzorků, při ρ = 0,25 už nestačí ani nekonečno. Stejné selhání má Reliéf, který by při nezávislosti potřeboval 42 vzorků.

Lokální oprava sousední chyby bez znalosti minulosti je nemožná, jestliže soused je zároveň platným cílem se změněnou budoucností. Různé fyzické příčiny vedou do stejného stavu. Opravný kód potřebuje další informaci, zvláštní signál o očekávaném průběhu nebo další povolené změny. Tři nezávislé kopie s hlasováním by při úpravě měnily tři prvky. Nejsou přípustným kandidátem. Neplatné odečty odmítáme a tuto ztrátu započítáváme. Není žádný bezplatný přepis, opakování příkazu ani paměť vedle zařízení.

## 6. Viditelná elektronika a přepočet ceny

Experiment 13 se stejnou syntézou znovu dává 31 LUT4, 11 SB_DFFE a tři přenosové prvky. Má jiné rozhraní. Pro férové srovnání všechny návrhy včetně B11 nyní dostávají fyzické odečty, vydávají obsazenost a odmítnutí a pro každou souřadnici dvě vzájemně výlučné žádosti o pohyb. Při nesmyslném odečtu nepovolí žádnou. Na délku pulzu je třeba jejich volbu zachytit a odpojit zpětnou vazbu. Tato dočasná zařízení účtujeme zvlášť. Nejsou zahrnuta do LUT kombinatorického bloku a nemají poskytovat historii po příkazu.

| Návrh | Prvky | Měřené osy | Prahy | Směrové výstupy | LUT4 | Přenosy | Obsazené LC |
|---|---:|---:|---:|---:|---:|---:|---:|
| B11 | 11 | 11 | 11 | 22 | 47 | 2 | 49 |
| P3 | 10 | 10 | 12 | 20 | 45 | 2 | 47 |
| P4 | 10 | 10 | 12 | 20 | 49 | 2 | 51 |
| P8 | 10 | 10 | 16 | 20 | 66 | 2 | 68 |
| C4 | 6 | 11 | 11 | 12 | 37 | 2 | 39 |
| C8 | 5 | 10 | 20 | 10 | 54 | 2 | 56 |
| Mix | 5 | 10 | 12 | 10 | 34 | 2 | 36 |
| Rotor | 9 | 10 | 12 | 18 | 41 | 2 | 43 |
| Reliéf | 9 | 9 | 37 | 18 | 299 | 7 | 306 |

Yosys syntetizoval rozhraní bez blokové paměti. nextpnr pro iCE40 HX8K, CT256 a semena 19, 41, 73 vždy zvolil piny automaticky. Vodiče bez hodin jsou asynchronní. Odhad nejdelší cesty v logic.csv nesmí být interpretován jako doba fyzického zápisu ani jako maximální frekvence zařízení. Například výběr před 1ns pulzem může trvat mnohem déle než samotný pulz.

Pro prvních osm návrhů jsme prošli 18 153 472 kombinací vodičů. U Reliéfu je 41 vstupů. Redukovaný rozhodovací diagram dokládá maskování neplatných odečtů ve všech kombinacích. U všech 524 288 platných kombinací se pak simuluje skutečné mapované zapojení. Souhrnně prověřeno 1 310 720 platných kombinací včetně osmi podob časového příkazu. Kontrola úmyslně poškozených výstupů musí selhat.

Aktivita počítá změny po ustálení na výstupech LUT a přenosových prvků, vážené počtem připojených vstupů a výstupů. Nejprve se změní příkaz z nezávisle zvoleného předchozího příkazu, potom vstupy po pohybu se stálým příkazem. Doba, zátěž a spotřeba průběžných zákmitů jsou pro skutečné zapojení neznámé. U Reliéfu počítáme izolované příkazy z rovnoměrných rozvrhů s rovnoměrně zvoleným dosažitelným vnitřkem. Na rozdíl od ostatních osmi nemusí jít o stacionární rozdělení dlouhé historie.

### Přesný ceník vzorového scénáře

V násobcích kBT na příkaz. Čísla jsou předpoklady analýzy citlivosti, nikoli parametry komerčního výrobku. Písmeno r označuje počet nebo relativní dobu měření, S počet měřených kartézských složek, J počet prahů, M počet prvků, H počet kruhů, A zatíženou aktivitu a L počet fyzických průchodů.

| Položka | Vzorec |
|---|---|
| Dva odečty, před a po pohybu | 2r · (260 + 5 000 S) |
| Konečná prahová rozhodnutí | 2 · 2 000 J |
| Volba směru a dočasné zachycení | 2 M · (700 + 300) |
| Řídicí logika | 50 LC + 500 A |
| Úhlové reference a rezervy | 1 000 H + 10 L |
| Společné časování a řízení | 20 000 |
| Pohyb, příprava a opětovné připnutí | Průměr přes skutečné pohyby z jednotkového příkazu, vzorec níže |

Pro pohyb v prvku s l průchody platíme 2 500 + [k Wₚ + 2β (1 + λ(l−1))] / 0,25. Bez pohybu je tato část nula. Dostupná účinnost 25 % a dvojí úhrada výšky přes uvolnění a připnutí modelují zvolený nevratný pohon. Při účtování jednoho prvku i při účtování sedel jde o předpokládanou cenu buzení. Kramersova bariéra sama o sobě není disipací.

Pevný režim má r = k = 1. Celé vzorky zaokrouhlují r nahoru a společné zesílení všech kroků k je alespoň 1. Pro plynulé měření lze zkrátit i dobu pod jeden vzorek. Je to vstřícná mez za předpokladu škálování bílého šumu s dobou integrace. Počet prahových rozhodnutí a zbytek řízení přitom zůstávají pevné. Kvalifikační limit pro každý druh selhání zůstává stejný.

**Co není kalibrováno.** Nemáme změřené ceny magnetické vazby, trvalého napájení reference, zpětného působení čtení, závislosti na výrobním rozptylu, opotřebení, šířky pásma, chlazení nebo vazby na sousedy. Volíme pasivní klid. Rozdíl externího klidového příkonu ΔP se do výsledku přičte jako ΔP krát doba mezi příkazy. Chybějící rozdílové náklady ΔE se nesmějí zamlčet. V základním příkladu při η = 0,8 stačí proti Mix přidat 7,055 × 10⁻¹⁷ J na příkaz, tedy při jednom příkazu za sekundu stejný počet wattů, a vítězství je pryč. Stejného efektu dosáhne sleva 7,6864 % z účtu B11. Bez měření těchto rozdílů nelze vyhlásit vítěze pro fyzický hardware.

## 7. Co dodatečné zkoušky změnily

Původní porovnání zůstává reprodukovatelné ve svých podmínkách. [Zachycení a držení](ZACHYCENI.md) odstraňuje předpoklad jednoznačného návratu do nejbližšího důlku a omezuje riziko úniku bez předpokladu exponenciálního rozdělení. [Souboj drah](DRAHY.md) omezuje i tuhost, sílu a výšku bariér. [Výběr jediného místa](VYBER.md) mění způsob pozorování. Tyto zkoušky vznikly po úvodním srovnání.

## 8. Kontroly a původ

- [geometry.py](geometry.py), [relief.py](relief.py), [DUKAZ.md](DUKAZ.md) a [check_logic.py](check_logic.py) dovolují oddělit matematiku od přibližného fyzikálního účtu.
- [stress.py](stress.py) převažuje nezávislé výběry z alternativního rozdělení. Porovnává stejné rovnice, nepředstavuje nové fyzické měření. Ve 12 kontrolách je nejvyšší absolutní odchylka menší než dvě odhadované standardní chyby. Změnu teploty sledujeme při pevných rozměrech, mobilitě, potenciálu a kapacitě. Tím se tepelné členy změní, materiálová závislost mobility se ignoruje.
- [challenges.py](challenges.py) testuje přechodné překročení, 22 změn cen a výhodu levnějšího řízení reference. [billing.py](billing.py) také mění tvar dna potenciálu bez zvýšení bariéry přídavkem β c sin²(πu) cos²(πu). Při c ≈ 0,245 stačí B11 i při η = 1 jediný odečet. Jde o zkoušku odečtu. Nový tvar by vyžadoval vlastní měření všech pohybů a nové ceny.
- [Ember PBA](https://doi.org/10.1109/ICCAD57390.2023.10323967), Anjiang Wei a kol., ICCAD 2023. [Původní data](https://github.com/Anjiang-Wei/PBA/tree/966a64cbe8f2d67c67e1cf6112df1777ececc832/data), [výběr v projektu](https://github.com/jrohcz/lets-break-computer-science/tree/7ca00beb8f07c615891bb996c25e5de690eab84a/05-from-physics/rram) a [licence](ember/PBA-LICENSE.txt). Z každé adresy je 16 odečtů zhruba po sekundě. Volba programovaného okna je svázána s adresou. Nelze předpokládat 16 nezávislých vzorků na adresu ani přenášet mezi typy pamětí. Prahy se v tomto experimentu umisťují doprostřed mezi průměry prvního čipu pro rovnoměrné cíle. Záměrně se to liší od optimalizace v pokusu 05.
- Rovnice úniku navazují na Kramerse, Physica 7 (1940), [doi:10.1016/S0031-8914(40)90098-2](https://doi.org/10.1016/S0031-8914(40)90098-2). Kontrola dlouhodobé difuze využívá Lifsona a Jacksona, J. Chem. Phys. 36 (1962), [doi:10.1063/1.1732899](https://doi.org/10.1063/1.1732899). Tyto vztahy neposkytují empirické ceny zvoleného zařízení.
