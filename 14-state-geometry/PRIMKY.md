# Lze stejnou přesnost získat libovolným přeuspořádáním přímek?

V [souboji drah](DRAHY.md) známe konkrétní B11, její rozměry i použité fyzické polohy. Teď dáme přímým drahám volnost ve volbě počtu prvků i významu a počtu poloh. Ponecháme jen graf kalendáře, měřenou veličinu, pravidelnost jednotlivých přímek a fyzikální meze. Jde o dodatečný důkaz po původním experimentu.

**Výsledek.** Při η ≥ 0,995 žádná níže popsaná soustava přímek nesplní nejhorší chybu 10⁻⁹ pro jediný pevný odečet celé budoucnosti. Při η = 1 nesplní ani 1,2 × 10⁻⁹. Konkrétní sestava C4 má při η = 1 chybu pod 7,76 × 10⁻¹⁰ a při η = 1,007 stále pod 10⁻⁹. Obě strany jsou kontrolovány se zaokrouhlením směrem do bezpečí. Žádné ocenění elektroniky v tomto tvrzení není.

## Podmínky

- Libovolný konečný počet přímých drah. Na ose i je qᵢ stejně vzdálených poloh s roztečí aᵢ. Počty, rozteče a tvary jamek mohou být na každé ose jiné. V každé poloze jedné osy je stejný souměrný potenciál od −aᵢ/2 po +aᵢ/2 se středem v minimu. Nezávislé tepelné výchylky mají rovnovážnou hustotu. Vnější doraz se měří se saturací na koncovém středu.
- Na všech osách platí stejná převodní citlivost podél fyzické délky. Nezávislá chyba detektoru na složku má rozdělení N(0,η²). Měříme jednou bez předchozí znalosti skutečného stavu. Přípustné je libovolné společné rozhodnutí a bezplatná výpočetní práce při vyhodnocení. Stačí ovšem správně určit rozvrh, může zůstat nejasné, která z jeho mnoha fyzických podob nastala.
- Píšeme xᵢ = (aᵢ/a₀)², m = √(520/11). Jedna sousední dvojice má středy vzdálené 2m√xᵢ v jednotkách šumu při η = 1. Společný rozpočet Σ Aᵢ²/2 ≤ 260 znamená Σ (qᵢ−1)² xᵢ ≤ 11. Rezervujeme celý rozsah každého prvku. Druhá derivace potenciálu v jednotkách kBT a délky a₀ je nejvýše K = 100π². Pro snazší úkol soupeři odpouštíme meze výšky, sklonu, držení, ceny a síly.
- Platí [původní graf](DUKAZ.md). Počítáme všechny dosažitelné polohy, včetně pomocné historie. Můžeme vynechat časové příkazy u konstant. Takto zúžená množina dostupných poloh je stále uzavřena vůči všem úpravám a všem potřebným posunům času. Mezi jejími sousedy s odlišným rozvrhem počítáme jen skutečně vyžádané přechody. Osa, po které se nikdy nepohneme, nepřidá informaci a můžeme ji vypustit.

Tvrzení nezahrnuje nelineární odečet podél oblouku, pozorování jediného místa, více nezávislých měření, záměrnou vazbu mezi prvky, různé tvary jamek na téže ose, neustálený vývoj nebo odlišné fyzikální okno. Právě některé z těchto změn umožní výsledek překonat.

## Nejdřív jednoduchá překážka pro devět os

Podle [důkazu s 46 konci](DUKAZ.md) potřebujeme nejméně jedenáct skutečně překračovaných předělů. Když na osu i připadne kᵢ takových předělů, cena udržení stejného nejmenšího odstupu roste s Σ kᵢ². Přesunutí jednoho předělu z početnější skupiny na menší tuto cenu snižuje, pokud se velikost skupin liší o více než jednu. Devět os tak potřebuje váhu aspoň 2² + 2² + 7 = **15**, deset aspoň 2² + 9 = **13**.

U devíti os připadá při okně 260 na nejhorší dvojici poloviční odstup nejvýše √(520/15) = 5,88784. Při η = 1 má už tato dvojice v přesných středech chybu nejméně 1,956 × 10⁻⁹. Tato překážka platí i při nerovných roztečích v ose. Sebelepší nová konstrukce na devíti krátkých přímkách by proto sama o sobě nevyřešila cenu odečtu.

## 1. Kolik chybových sousedství se sčítá

Každá fyzická poloha má osm sousedních cílů úprav. Čas přidá dopředný směr, často i protisměr, ale některé polohy mohou být ve velkém počtu zastoupeny právě tam, kde čas stojí. Potřebujeme mez nezávislou na tomto rozdělení.

Označme d(a) pro rozvrh a. Je rovno 2 na dvou konstantách, 1 na dvou střídavých rozvrzích a 0 jinde. Každému vyžádanému posunu času přiřadíme váhu 2 − d(a). Je 2, jestliže opačným směrem časový příkaz nemůže vést zpět. U periody dva počítáme po 1. U konstant vynecháme pohyb. Hrana posunu tak celkem dostane nejvýše 2.

Úpravě z rozvrhu a do b přiřadíme váhu 1 + h(a) − h(b). Funkci h zvolíme tak, aby pro všech 256 rozvrhů současně platilo

    Σ přes osm b [h(a) − h(b)] = d(a) − 6/256.

Přímá konstrukce používá počet různých obsazeností r(a,b). Zavedeme funkci g(8) = 0, rozdíly uⱼ = g(j) − g(j+1), u₀ = 255/2048 a (8−j)uⱼ − j uⱼ₋₁ = −1/256 pro j od 1 do 7. Při jediné úpravě se od zvoleného rozvrhu v j případech přiblížíme a v 8−j vzdálíme. Součet změn g tedy dává 255/256 v tomto rozvrhu a −1/256 ve všech ostatních včetně j = 8. Stačí vzít

    h(a) = Σ přes čtyři výjimky b [d(b) g(r(a,b))].

Všechny váhy úprav jsou mezi 771/1024 a 1277/1024. Zpětná úprava doplní váhu hrany do 2. Čas a úprava nemohou používat stejnou hranu, protože pouze úprava změní počet obsazených míst. Součet odchozích vah v každém fyzickém bodě je přesně 10 − 6/256. Každá neorientovaná hrana unese nejvýše 2.

**Průměrný počet odlišných sousedů s potřebnou odlišnou budoucností je nejméně D = 1277/128 = 9,9765625.** Průměrujeme rovnoměrně přes dosažitelné fyzické polohy. Zařízení nemusí mít toto rozdělení při provozu. Nejhorší chyba musí být vždy nejméně tak velká jako průměrná chyba při libovolně zvoleném rozdělení.

## 2. Tepelná výchylka a záměna jedné dvojice

Uvažujme dva potřebné sousedy s různými rozvrhy. Známe-li předem, že jde o jeden z nich se stejnou pravděpodobností, ostatní osy nepomohou. Dokonce můžeme pro dolní mez odhalit skutečnou velikost tepelné výchylky v projekci b a zda míří k druhému středu nebo od něj. Obě znamení mají pravděpodobnost ½ v obou hypotézách. Při polovičním odstupu a = m√x tak chyba nesmí klesnout pod střední hodnotu

    ½ [ Q((a−b)/η) + Q((a+b)/η) ].

Vnější saturace může vzdálenost jen zkrátit. Výraz roste s b od nuly do a. Nutně tak máme aspoň Q(a/η). Q značí horní chvost standardního normálního rozdělení. Pro cíle L v tabulce níže už odtud vychází a > 10 G pro G = 2m/√K.

Podle [srovnání s parabolickou jamkou](DRAHY.md) je velikost výchylky stochasticky alespoň G|Z| s normální Z podmíněnou |Z| ≤ 10. Uvolníme-li toto oříznutí v průměru, můžeme z výsledku pro jistotu odečíst ε = 2 × 10⁻²³, což je více než 2Q(10). Součet nezávislé normální výchylky a šumu detektoru vede na mez

    s = √(η² + G²),   f(x) = Q(m√x / s),   chyba dvojice ≥ f(x) − ε.

Vybereme z tak, aby Q(z) − ε > L. Má-li být nejhorší chyba ≤ L, každá aktivní osa potřebuje x ≥ x₀ = (zs/m)². V obou ověřovaných případech 13 x₀ > 11. Máme aspoň jedenáct předělů a jakákoli využitá osa se třemi nebo více polohami by vyžadovala váhu alespoň 13 včetně ostatních os. **Zbývá jedenáct nebo dvanáct dvoupolohových os.**

## 3. Jak při sčítání nezaměnit dvě chyby za dvě různá měření

Na zbývající dvoupolohové ose je přirozeným předělem nula. Obě měření mají zrcadlová rozdělení. Pro kladný střed je to směs normálních hustot s nezápornými středy, na kladné polopřímce proto dominuje oproti zrcadlové směsi. Rozhodnutí podle znaménka je pro dvojici optimální. Chyba znaménka musí být na každé ose nejvýše L.

Kolem nuly vymezíme na jedné ose pás |Y| ≤ cη pro c = 1,6. V ostatních směrech bereme jen měření za tímto pásem na správné straně. Takové oblasti jsou pro všechny fyzické hrany navzájem disjunktní. Poloha jediného pásu určí osu a zbývající znaménka určí konce hrany. Na každé oblasti musí sebelepší rozhodnutí zaplatit nejméně překryv hustot příslušné dvojice. I kdyby vzdálený bod měl stejný rozvrh jako jeden z jejích konců, pořád nelze současně správně určit oba konce.

Jakou část chyby tím zachováme?

1. Pro střed μ ≥ 0 je pravděpodobnost spadnout do nesprávné poloviny pásu Q(μ/η) − Q(μ/η+c). Klesá s μ. Proto můžeme opět použít tutéž menší tepelnou výchylku směrem dovnitř. Venku je u dvojice odečet saturovaný, pro dolní mez mu dovolíme i další pohyb ven. Získáme nejméně f(x) − Q(m√x/s + cη/s) − ε. Pro oříznutý normální příspěvek je argument u obou znamének kladný. Odstranění oříznutí opět stojí nejvýše ε.
2. Pro t ≥ z a r = cη/s platí Q(t+r) ≤ exp(−zr−r²/2) Q(t) přímo z poměru hustot. V obou případech je ztracený podíl menší než 0,0001.
3. Na každé jiné ose je pravděpodobnost chybného znaménka při daném středu p. Pravděpodobnost, že správné znaménko nedosáhne za pás, je Φ(Φ⁻¹(p)+c). Tato funkce p je rostoucí a konkávní, její derivace je exp(−c Φ⁻¹(p) − c²/2). Po zprůměrování tedy ztratíme nejvýše Q(z−c) na takovou osu. Díky nezávislosti zbývá přes všech nejvýše jedenáct ostatních os více než 0,9999.

## 4. Přerozdělení celého rozsahu

Označme eᵢ průměrný počet potřebných sousedů podél osy i. Každá ze zbývajících n os má právě dvě polohy, proto eᵢ ≤ 1. Položme d = Σ eᵢ ≥ D. Při průměrování přes fyzické polohy se překryv dvojice počítá za oba konce. Dostáváme

    chyba ≥ 0,9999 Σ eᵢ [0,9999 f(xᵢ) − ε].

Funkce f je konvexní a klesající. Využijeme Σ xᵢ ≤ 11 a povinné minimum xᵢ ≥ x₀. Pro váženou střední rozteč pak platí

    Σ eᵢ xᵢ / d ≤ x₀ + (11 − n x₀)/d ≤ x₀ + (11 − 11 x₀)/D = x*.

Jensenova nerovnost dá nejméně 0,9999 D [0,9999 f(x*) − ε]. Následující tabulka uvádí dolní mez s bezpečným zaokrouhlením za předpokladu, že by neznámý stroj dosáhl cíle L.

| η | Předpokládané L | z | x₀ nejméně | m√x* / s nejvýše | Odvozená chyba větší než |
|---:|---:|---:|---:|---:|---:|
| 0,995 | 10⁻⁹ | 5,990 | 0,89684 | 6,359 | 1,0116 × 10⁻⁹ |
| 1 | 1,2 × 10⁻⁹ | 5,966 | 0,89718 | 6,332 | 1,2056 × 10⁻⁹ |

V obou řádcích vznikl spor. Zaručená obecná mez je **větší než předpokládané L**. Poslední sloupec je součástí důkazu sporem. Odmítnutí platí i při vyšším šumu, protože pozorovatel s lepším snímačem by si mohl potřebný nezávislý šum sám doplnit. Zde se nedokazuje přesné supremum šumu celé rodiny pod 0,995.

## 5. Kontrola opačné strany pro C4

Pět čtyřpolohových kruhů a jednu dvojici čteme v jedenácti kartézských směrech. Nezjišťujeme tím žádný pomocný čas zvenčí. Používáme výšku 50 kBT, přesnou úhlovou referenci a [popsané rozměry](DRAHY.md). Pro u mezi 0 a ½ je váha w(u) = exp(−50 sin²(πu)). Podmíněné riziko celé sestavy je nejvýše

    ½ [ Q(m/η) + Q(m(1−2u)/η) ]
    + 5 [ Q(m(cos v − sin v)/η) + Q(m(cos v + sin v)/η) ],   v = πu/2.

Výraz zapisuje součet příspěvků po složkách, po integraci jde o sjednocovací mez. Výchylky jednotlivých prvků nemusí být stejné. Tepelné rozdělení je souměrné. Na 8 192 úsecích používáme pro každou rostoucí či klesající část horší konec, pro váhu vlevo horní a pro normalizační integrál vpravo dolní hodnotu. Při η = 1 vyjde nejvýše 7,750848 × 10⁻¹⁰. Při η = 1,007 nejvýše 9,944781 × 10⁻¹⁰. Při nižším šumu se žádný ze započtených chvostů nezvětší.

**Důsledkem je celé pásmo 0,995 až 1,007.** Uprostřed v η = 1 je vyloučena jakákoli ze zadaných přímých realizací i pro identifikaci rozvrhu. Konkrétní C4 během stejného pozorování dokáže rozlišit i celou fyzickou polohu. [Pět prvků](PET.md) v tomto pásmu nestačí. Tím je za uvedených podmínek dosažena přesná mez šesti pohyblivých prvků. Materiálové náklady a pohyb jsou vyhodnocené v [souboji drah](DRAHY.md). Cenu a účinek omezení na místní odečet tento důkaz neřeší.

### Kontrola numerických nerovností

[line_theorem.py](line_theorem.py) ověřuje všechny přidělené váhy na grafu a obě vyloučení pomocí racionálních čísel. [circle_bound.py](circle_bound.py) používá celá čísla v jednotkách 10⁻³⁰. Dolní hodnoty zaokrouhluje dolů, horní nahoru. Odhad π vychází z Machinova vztahu π = 16 arctan(1/5) − 4 arctan(1/239) a střídavých řad. Pro sinus, kosinus a exponenciálu v malém intervalu používáme střídavé řady zakončené kladným a záporným členem. V prvním skriptu stačí pro exp(x) také kladná řada s geometrickou mezí zbytku.

Pro normální chvost s hustotou φ používáme pro t > 0

    t / (1+t²) < Q(t)/φ(t) < (2+t²) / [t (3+t²)].

Obě nerovnosti dostaneme z kladnosti integrálů Iⱼ = ∫₀^∞ yʲ exp(−ty−y²/2) dy pro j = 2 a 3. Platí I₀ = Q(t)/φ(t), I₁ = 1 − tI₀, Iⱼ = (j−1)Iⱼ₋₂ − tIⱼ₋₁. Pro t = 0 je Q(0) = ½.

Výstupy [lines.json](results/lines.json) a [circle_certificate.json](results/circle_certificate.json) obsahují i zlomky a bezpečné horní meze. Samostatnou přesnější numerickou integraci najdeš v [strict_read.csv](results/strict_read.csv). Oba nové důkazy se týkají **odečtu**. Formální kontrolu fyzických měření, výroby, ceny, opotřebení nebo budicích polí nepředstavují.
