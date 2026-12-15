# Z paměti se může stát překážka

Přebíráme prostorový profil z [pokusu 14](../14-state-geometry/TVAR.md).
Zkoušíme jej na dráze mezi dnem jedné jamky a dnem sousední jamky s odrazivými dorazy
v 0 a 1. Neměníme koeficienty. Nové je zatížení dráhy druhou soustavou.
Původní meze síly a křivosti celého zařízení tím automaticky nepřebíráme.

    V(u) = A sin²(πu) − H sin²(3πu)
    A = 5280/119,    H = 44/119.

V roste od nuly k hodnotě 44 v polovině a pak souměrně klesá.
Platí V(½−u) = 44−V(u) pro 0 ≤ u ≤ ½. Čas a energie mají stejné
jednotky jako v [přenosu](PRENOS.md). Čas 49 je délka zkoušky.

## Selhání s původní vazbou

Zvolme F = K, pohyb doprava a původní vazbu h(u) = 96(u−½).
Už při startu nechme částice správně rozdělené. Pohyblivá část je
v u = 0. Dokud rozdělení zůstane správné, působí výsledný potenciál

    W(u) = V(u) − 48u

až na konstantu. Ze zpětné rovnice m″ − W′m′ = −1 s m′(0) = 0 a
m(½) = 0 plyne pro střední dobu prvního dosažení středu

    m(0) = ∫₀^{½} dy exp(W(y)) ∫₀ʸ dz exp(−W(z)).

Stačí obdélník 0 ≤ z ≤ a, ½−a ≤ y ≤ ½ pro a = 1/50. Protože
V(a) ≤ Aπ²a², máme

    m(0) ≥ a² exp(44 − 2Aπ²a² − 24) > 130 000.

Numerická kvadratura vychází asi 62,2 milionu. Samotný velký průměr
by obecně rychlé přechody nevylučoval. Tady ale m(0) je maximum
přes všechny počáteční polohy nalevo od středu, jak je vidět z integrálu
s vnější dolní mezí u. Pro první dotyk τ rozložíme dobu čekání v čase t.

    m(0) = E min(τ,t) + E[1_{τ>t} m(u(t))] ≤ t + P(τ>t) m(0).

Proto P(τ ≤ t) ≤ t/m(0). Pravděpodobnost alespoň jednoho vzestupného
přeskoku částic za celý pokus je nejvýše 49 n² exp(−59). Po přičtení
této možnosti je pravděpodobnost správné strany v čase 49 **menší než
0,0004**. Pro číselnou mez 0,000359 používá [kontrola](meze.py)
přesnější hodnotu dolního odhadu m(0). Počítáme i doteky, po nichž se
částice vrátila. Pro opačný nejmenší tah a druhý doraz platí totéž.

## Dodatečný výsledek · když vazba kopíruje sklon

Chceme na celé dráze zaručit po ustálení počtu tah aspoň c správným
směrem, a to pro obě sousední hodnoty F = K a F = K−1. Předpětí zůstává
úměrné téže funkci h, jamku ponecháme beze změny. Obě podmínky jsou

    −V′ + h′/2 ≥ c,        V′ + h′/2 ≥ c.

Tedy přesně h′ ≥ 2(c + |V′|). Pro libovolnou absolutně spojitou vazbu
s tímto požadavkem skoro všude dostáváme

    h(1) − h(0) ≥ 2c + 2 ∫₀¹ |V′| du = 2c + 176.

Mez je dosažitelná. Pro c = 48 stačí

    h(u) = 96(u−½) + 2 znaménko(u−½) [44−V(u)].

V polovině je h = 0. Po levé straně se při pohybu doprava vyruší právě
nepříznivý sklon. Po pravé straně sklon pomáhá. Při opačné volbě se
strany prohodí. Jde o předem pevně danou závislost energie na vzdálenosti.
Žádný další snímač polohy není v rovnicích. Návrh neřeší výrobu tohoto
pole. Minimum platí pro tento požadavek na **okamžitý tah všude**,
nikoli pro všechna zařízení s předepsanou konečnou chybou.

| Dráha a vazba | Rozpětí h | Největší velikost h | D při součtu sil |
|---|---:|---:|---:|
| Hladká, původní | 96 | 48 | 18 |
| Jamka, původní | 96 | 48 | 18 |
| Jamka, podle sklonu | 272 | 136 | 33 |

U posledního řádku je mezera 6 × 33 − 136 − 1 = 61. Ponechat D = 18
by porušilo oddělení pásem. Se zvětšenou mezerou opět platí celý důkaz
pro tah aspoň 48. Vyšší rozpětí je cenou této konstrukce, nikoli odhadem
spotřebované práce. Změnily se i špičkové síly a požadovaná přesnost
výroby. Původní energetickou soutěž v pokusu 14 tím nevyhráváme.

## Kde se vrátila přesnost

Pro h′ = 96 a K = 16 384 se v [první variantě](PRENOS.md) odečítají
příspěvky 16 384,5 a 16 384. Relativní snížení předpětí o
1/32 769, tedy přibližně 30,52 miliontiny, zruší nejmenší kladný tah.
Větší chyba v témže směru jej obrátí. Pro zaručený tah aspoň 44 při
obou sousedních počtech je dovolená odchylka ještě menší,
1/(24 × 16 384,5), asi 2,54 miliontiny. Toto je chyba celkového
předpětí při pevných ostatních vazbách. [Následující návrh](KAPACITA.md)
mění příčinu rozhodnutí.
