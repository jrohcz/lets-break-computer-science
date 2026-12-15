# Změna nosiče · místo čtení spektra se přelévají částice

Toto je druhý model. Přebírá matici a otázku z pokusu s rezonátory.
Přidává fyziku obsazování hladin, tepelnou lázeň a pohyblivou soustavu
s kontakty po celé délce. Z původních klasických vln nelze bez dalšího
odvodit pravidlo jedné částice na stav.

## 1. Kde je vstup a co se má stát

Máme n = 32 768 míst a tři nezávislé sady podmínek. Po ustálení vstupu
držíme po dobu působení podmínky pevné. F je počet míst, kde jsou splněny
všechny tři. Dva cíle odlišujeme předem.

* **Přenos.** Počet částic v prvním tělese má být F. Ve druhém zbude n−F.
  Tím zůstává k dispozici plný výsledek, i když ho nikdo nezměří.
* **Účinek.** Pro pevné K od 1 do n má pohyblivá část skončit na pravé
  polovině dráhy, jestliže F ≥ K, jinak na levé. Tento pohyb sám všech
  n+1 možností nerozlišuje.

Vstup se může před novým pokusem změnit i celý. Pro úspěšné konstrukce
níže není nutné znát počáteční rozmístění částic ani polohu. Celkový
počet částic musí být přesně n. Písmena F a K používáme v důkazu.
Pohybové rovnice nepotřebují údaj F. K určuje pevnou mechanickou předpjatost.

## 2. Jedna energie pro obě tělesa

Všechny energie dělíme kBT. V prvním tělese použijeme jednočásticové
hladiny matice

    M = D [16 diag(m) + E − 8I].

Každá chybějící podmínka nezávisle přidá 16 na příslušnou diagonálu.
m je zápis těchto příspěvků. Matice E je hermitovská s operátorovou
normou nejvýše 2. Připouští například vazby sousedů v řetězci.
Protože se každá uspořádaná vlastní hodnota posune nejvýše o 2D,
přesně F hladin má energii nejvýše −6D a ostatní nejméně 6D.

Druhé těleso má n hladin s energiemi bⱼ + h(u), kde |bⱼ| ≤ 1.
Souřadnice u ∈ [0,1] je skutečná poloha s odrazivými dorazy. Pro každou
ze 2n hladin dovolujeme nejvýše jednu částici. Uvažujeme například
nerozlišitelné fermiony bez další degenerace. Mezi částicemi nepřidáváme
přímé interakce. Počet částic ve druhém tělese označíme r.

Celková energie včetně předpětí je

    součet energií všech obsazených hladin + V(u) − (n−K+½) h(u).

Při daném obsazení je síla ve směru u

    f(u,r) = −V′(u) + (n−K+½−r) h′(u).

Každá částice druhého tělesa přispívá stejnou silou −h′(u).
Předpětí působí proti nim. Nikde se nemusí vytvořit signál nesoucí r.
Zpětný účinek je v téže rovnici energie. Jak se u pohne, změní se
přechodové rychlosti. Ideální předpětí včetně profilu h je významný
konstrukční předpoklad.

## 3. Dynamika bez zjišťování výsledku

Čas měříme v jednotkách délka dráhy na druhou dělená difuzním
koeficientem. Při pevném obsazení běží mezi dorazy silně tlumený pohyb

    du = f(u,r) dt + √2 dW,

s odrazem na obou koncích. W je standardní Brownův pohyb. Současně smí
částice přeskočit z obsazené hladiny do volné hladiny druhého tělesa.
Pro rozdíl energií po přeskoku a před ním je intenzita pro každou takovou
dvojici

    λ = ν min(1, exp(−rozdíl energie)).

Používáme ν = 1, pokud není uvedeno jinak. Výměna i pohyb mají stejnou
teplotu a poměr protisměrných rychlostí odpovídá Boltzmannovým vahám.
Výsledek níže nepotřebuje předpoklad okamžité tepelné rovnováhy ani
zastavení pohybu při výměně. Přeskok nemění okamžitě u.

**Co znamenají kontakty.** Úplná síť přechodů mezi hladinami je
předpoklad. Jedna možnost, jak získat stejný geometrický činitel
bez zjišťování vlastních vektorů, jsou nezávislá místa výměny i mezi
dvěma stejně dlouhými tělesy. Jestliže se rychlosti z různých míst
sčítají nekoherentně, geometrický činitel je

    Σᵢ |vᵢα|² |wᵢβ|² = 1/n,

když normalizovaný mód v prvním tělese je libovolný a každý mód druhého
má rovnoměrnou intenzitu 1/n, například postupná vlna na ideálním kruhu.
Přidání h(u)I nemění tvar těchto módů. Pro koherentní součet amplitud
toto obecně neplatí. Ani rovnoměrný překryv nezajišťuje ploché spektrum
lázně či zvolenou rychlost. Pro ν = 1 vyžaduje tento příklad předřazený
činitel n na jednotku difuzního času. V modelu je až n² dvojic.
Právě zde by se mohla skrýt podstatná cena skutečného zařízení.

## 4. Proč to funguje i během pohybu

Pro hladkou dráhu V = 0 volíme D = 18 a h = 96(u−½).
Každá hladina přijímače zůstává pro všechna u alespoň

    G = 6D − max |h| − 1 = 59

nad spodními a pod horními hladinami prvního tělesa. Rozmístění nejnižší
energie při libovolném u tedy obsadí všech F dolních hladin a žádnou
horní. Zbytek je ve druhém tělese. Obsazení jednotlivých hladin přijímače
nemusí být jednoznačné.

### Přenos v konečném čase

Nechť a je počet děr dole a b počet obsazených horních hladin. Z chybných
obsazení sestavíme nezápornou veličinu L = a+b ≤ n. Platí

    r = n−F+a−b,    r ≥ a,    n−r ≥ b.

Přeskoky z kopce snižují L rychlostí ν[ar + b(n−r)] ≥ ν(a²+b²) ≥ νL.
Přeskoky do kopce ji zvyšují celkem nejvýše rychlostí νn² exp(−G).
Odhad platí v každé poloze. Z diferenciální nerovnosti pro střední
hodnotu plyne

    E L(t) ≤ n exp(−νt) + n² exp(−G).

Pravděpodobnost alespoň jedné chyby ve 48. jednotce je nejvýše E L(48).
Přičteme možnost přeskoku do kopce v poslední jednotce. Po celé období
[48,49] jsou tedy částice správně s výjimkou pravděpodobnosti nejvýše

    n exp(−48ν) + (1+ν)n² exp(−G) < 10⁻¹⁶      pro ν = 1, G ≥ 59.

Nevyžadujeme, aby někdo tento okamžik oznámil zařízení. Rozdělení
intervalu je jen postup důkazu. Stejná mez funguje v kterémkoli předem
zvoleném pozdějším okamžiku se zmrazeným vstupem. Není to záruka
bezchybnosti po nekonečnou dobu.

### Pohyb v konečném čase

Při správném obsazení je r = n−F. Ve správném směru tedy působí na
hladké dráze tah alespoň 48. Stačí analyzovat nejhorší počáteční
polohu a poslední jednotku času. Otočme dráhu správným směrem.

Uvažujme pomocný odražený pohyb s konstantním tahem c > 1 z bodu 0,
buzený stejnými Brownovými přírůstky. Dokud je tah skutečné soustavy
všude aspoň c, pomocný pohyb ji nemůže předběhnout. Jde o jednorozměrné
porovnání. Při kontaktu má skutečný pohyb aspoň stejný drift a odraz na
krajích zachovává pořadí. Pomocný pohyb definujeme pro všechny průběhy,
**nepodmiňujeme** rozdělení šumu tím, že nedošlo k přeskoku.

Porovnejme ještě pomocný pohyb s jeho stacionární kopií se stejným
šumem. Jakmile dolní pohyb dosáhne 1, obě polohy splynou. Před prvním
dotykem 1 může odraz v nule pouze pomoci. Nedosažení 1 do jednotky času
proto vyžaduje c + √2 W(1) < 1. Pravděpodobnost je nejvýše
exp(−(c−1)²/4). Stacionární hustota je úměrná exp(cu), takže hmotnost
na špatné polovině je 1/(1+exp(c/2)).

Po přičtení rizika chyby přenosu je pro c = 48 celková pravděpodobnost
selhání v čase 49 **menší než 3,8 × 10⁻¹¹** na jeden povel.
Při ν = 2/3 a garantovaném tahu pouze 44 je horní mez 6,94 × 10⁻¹⁰.
Bezrozměrný čas není údaj v sekundách.

[Proč na překážce selže stejný tah a jak upravit vazbu](JAMKA.md)
· [Racionální kontrola](meze.py)
