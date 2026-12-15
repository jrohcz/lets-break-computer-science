# Kdy už částice opravdu utekla?

Původní [účet](MODEL.md) používá pro klid Kramersovu aproximaci a pro závěr pulzu nejbližší minimum. Tato dodatečná zkouška odstraňuje obě zjednodušení v jedné přesně zadané rodině potenciálů. Nejde o nový soubor měření. Důležité jsou dva okamžiky.

- **Sedlo** je první dosažení vrcholu mezi výchozím a sousedním důlkem. Započteme i částici, která se okamžitě vrátí.
- **Sousední minimum** je první dosažení dna jiného důlku. Pozdější návrat neodčiní chybu.

Všechny rovnice zde používají silně tlumenou difuzi při pevné teplotě. Souřadnice u je délka po dráze v násobcích rozteče a. Důlek okolo nuly má bezrozměrnou energii V(u) = β sin²(πu), časovou jednotku t₀ = a²/D a generátor

    L f = (f″ − V′ f′) / t₀.

Hustota na [−½,½] je na začátku úměrná exp(−V). Samostatné souřadnice mají nezávislé zdroje šumu. Přímka končí odrazivou stěnou o půl kroku za krajním minimem. U kruhu lze před prvním únikem dráhu rozvinout do přímky. Vlastní energii a ztráty mechanických vedení tato idealizace neurčuje.

## 1. Kde se částice po pulzu zachytí

Po obnovení potenciálu může částice i z příznivé polohy sklouznout ke špatnému dnu. Mezi cílovým minimem 0 a sousedním minimem 1 řeší pravděpodobnost ztráty rovnici Lp = 0 s hodnotami 0 a 1 na krajích. Integrací dostaneme

    p(x) = ∫₀ˣ exp(V(y)) dy / ∫₀¹ exp(V(y)) dy.

Poloha za sousedním minimem je už ztracená. Na koncovém dorazu ve směru ven jiné minimum není. Protože sin²(π(½+u)) = 1 − sin²(πu), pravděpodobnost p(x) je rozdělením **náhodného prahu ½ + v**, kde v má stejné tepelné rozdělení jako počáteční výchylka u. Výchylky u a v jsou nezávislé. To dovoluje druhou integraci v [capture.py](capture.py). Nepoužíváme žádný ručně volený příplatek k šumu.

| Návrh při λ = 0 | Chyba podle nejbližšího dna | Po obnovení potenciálu | Tolerance délky pulzu po opravě |
|---|---:|---:|---:|
| B11 | 5,19 × 10⁻¹⁷ | 1,24 × 10⁻¹³ | ±10,33 % |
| P3 | 1,80 × 10⁻¹³ | 2,01 × 10⁻¹¹ | ±4,65 % |
| C4 | 9,76 × 10⁻²⁰ | 5,82 × 10⁻¹⁷ | ±14,75 % |
| Mix | 1,56 × 10⁻¹⁶ | 7,78 × 10⁻¹⁵ | ±9,97 % |
| Rotor | 8,27 × 10⁻¹⁵ | 1,25 × 10⁻¹² | ±7,00 % |
| Reliéf | 12,230 % | 12,380 % | nesplní ani bez odchylky |

Jde o nominální původní pulz 1 ns. Tolerance se týká samostatné chyby návratu do minima. Sloupec total_with_excursions v [capture.csv](results/capture.csv) přičítá navíc konzervativní mez krátkodobého překročení hranice během volného pohybu i pozdního návratu. Jejich překryv tak někdy počítáme dvakrát.

### Proč nepomůže libovolně prudký pulz

I při přesném přesunu o jednu rozteč zůstávají u a v. Položme

    J = ∫₀¹ᐟ² exp(V(x)) ∫ₓ¹ᐟ² exp(−V(y)) dy dx,   0 < J ≤ 1/8
    Z = ∫₀¹ exp(−V(y)) dy = exp(−β/2) I₀(β/2).

I₀ je modifikovaná Besselova funkce. Pro jednu chybovou stranu je při vymizení šumu pohonu chyba exp(−β) J / Z². To plyne z integrálu události u − v > ½, když nahradíme v proměnnou v + ½. Na dvou stranách se výsledek zdvojnásobí. Už tento mechanismus sám vyžaduje zhruba **20,47 kBT** na jednostranném a **21,17 kBT** na oboustranném cíli, má-li být chyba nejvýš 10⁻⁹. Pro klid trvající celou sekundu je potřeba mnohem víc.

### Jak dlouho musíme počkat

Největší střední doba dosažení jednoho ze dvou sousedních minim při startu mezi nimi je t₀ J. Řeší se LT = −1 s nulovou hodnotou v obou minimech. Ze symetrie je maximum uprostřed. Na vnějším dorazu platí stejná horní mez. Funkce V na první půlce roste, a proto je integrand v J nejvýše jedna.

Markovova nerovnost dá po dvojnásobku největší střední doby pravděpodobnost nedokončení nejvýše ½. Tento argument nezávisí na aktuální poloze. Silná Markovova vlastnost proto po čtyřiceti takových úsecích dává horní mez 2⁻⁴⁰. Bez dalšího výpočtu stačí 10 t₀. V tabulce počítáme i těsnější horní součet pro J s 4 096 dílky. V původním scénáři při λ = 0 vychází dostatečné okno pro první dosažení dna u B11 do 385 ns a u Mixu do 184 ns. To jsou konzervativní časové rezervy. **Jednonanosekundový pulz neurčuje rychlost zařízení.** Ještě chybí obsluha, odečet a doba opětovného ustálení rozdělení uvnitř důlku.

## 2. Držení bez předpokladu exponenciálního času úniku

Pro zvolenou hranici označme největší střední dobu prvního dosažení M. Vnější konec přímky odráží. Přístupných sousedů je k = 1 nebo 2. Píšeme I = I₀(β/2). Dvojí integrací LT = −1 dostaneme následující hodnoty.

| Kde je pohlcující hranice | k = 1 | k = 2 |
|---|---:|---:|
| Sedlo | t₀ I²/2 | t₀(I²/4 − J) |
| Sousední minimum | t₀(I² + J) | t₀ I²/2 |

Například pro dvě sedla použij symetrii u = 0. Integrál ∫₀¹ᐟ² exp(V(x)) ∫₀ˣ exp(−V(y)) dy dx je celá plocha obdélníku I²/4 minus trojúhelník J. Pro jeden odrazivý konec integrujeme od −½. Část od −½ do 0 přidá právě J, zbytek vnitřního integrálu navíc obsahuje Z/2. Přes celý jeden cyklus má obdélník plochu I². Jeho dvě trojúhelníkové části jsou shodné po záměně (x,y) za (1−y,1−x).

Pro výchozí rovnováhu ve vlastním důlku je průměrný rozdíl M − T(u) nejvýše δ = t₀/4. Pro u ≥ 0 je v části integrálu od 0 do u součin exp(V(x)−V(u)) nejvýše jedna. Vnitřní integrál je nejvýše Z. Po zprůměrování přes kladnou polovinu tak přibude nejvýše t₀/8. U krajního důlku přičteme t₀ J za úsek až k nule. U dvoustranného důlku lze použít stejnou mez na obě poloviny.

Označme dobu úniku H a pravděpodobnost H ≤ t jako p. Vztah pro proces zastavený v okamžiku H nebo t dává

    E[min(H,t)] = E[T(X₀)] − E[T(Xₜ) · 1{H>t}].

Pravá strana je aspoň Mp − δ. Odtud p ≤ (t+δ)/M. Pro sedla platí i opačný odhad. Rozdělení dosud neuniklých částic bez renormalizace je v každém místě nejvýše původní rovnovážná hustota. Důvodem je, že odrazivý proces v témže důlku má tuto hustotu stacionární a všechny dosud nezastavené trajektorie jsou jeho podmnožinou. Pravá strana je pak nejvýše Mp + δ. Levá je aspoň t(1−p). Tedy

    (t−δ)/(M+t) ≤ p_sedlo ≤ (t+δ)/M.

Pro sousední minimum použijeme dolní mez na dosažení sedla do času t − 10 t₀. Od sedla je pravděpodobnost dosažení vzdálenějšího dna před návratem přesně polovina. Na zpoždění odečteme 2⁻⁴⁰. Všechny meze ořízneme do [0,1]. Po souřadnicích využijeme nezávislost a poté vybereme nejhorší přípustnou polohu. [passage.py](passage.py) úmyslně používá o něco volnější verze uvedených mezí s J ≤ 1/8, aby nebyla nutná kvadratura. [Výsledky](results/passage.csv) uvádějí oba konce každého intervalu.

## 3. Stejná tuhost i při libovolném rozdělení rozsahu

Zkrátit rozteč při stejné hloubce nutí materiál k větší tuhosti. Maximální sklon je π β kBT/a. Druhá derivace má velikost až 2π² β kBT/a². Referenční rozteč a₀ z [modelu](MODEL.md) má bariéru 50 kBT. Horní mez tuhosti stanovíme na κ násobků této hodnoty.

Položme xᵢ = (aᵢ/a₀)². Stejná maximální energie odečtu dává Σ wᵢ xᵢ ≤ 11. Na Pq je w = (q−1)², na Cq je w = (q/π)². Toto jsou váhy skutečné délky oblouku, pro odstup od přímky rozhodování jsme dříve používali délku tětivy. Tuhost vynucuje βᵢ ≤ 50 κ xᵢ. Bez dalších omezení smí každý prvek dosáhnout své nejvyšší dovolené bariéry. Při nižší bariéře I₀ klesá.

Zaveďme funkci h(x) = 1 / [τ x I₀(25 κ x)²], kde τ = a₀²/D = 800 ns. Pro jakékoli rozdělení je t₀ ≤ tₘ = 11 τ. Horní mez 10⁻⁹ na celou soustavu označme L. Z předchozích dolních mezí plyne pro každou souřadnici pᵢ ≥ a kᵢ h(xᵢ)/(1 + 2t kᵢ h(xᵢ)) s následujícími a.

- Pro sedlo a = 2(t − tₘ/4).
- Pro sousední minimum a = (1 − 2 · 2⁻⁴⁰)(t − 10,25 tₘ).

Protože pᵢ ≤ L je nutné, po vynásobení jmenovatelem dostaneme pᵢ ≥ (a − 2tL) kᵢ h(xᵢ). Nezávislost dává nutnou podmínku

    Σ kᵢ h(xᵢ) ≤ −log(1−L) / (a − 2tL).

Pro P3 nelze navštívit oba vnitřky naráz. Bereme průměr dvou nejhorších dosažitelných kombinací (1,2) a (2,1) se stejnou vahou. V ostatních hodnocených návrzích lze použít společný nejhorší případ.

### Proč nepomůže žádné jiné rozdělení šířek

Funkce h je klesající a konvexní. Pišme z = 25 κ x a r = I₁(z)/I₀(z). Z derivací Besselových funkcí je r′ = 1 − r/z − r² a

    x² h″ / h = 2 + 6zr + 6z²r² − 2z².

Do z = 1 je výraz kladný. Pro z > 1 máme r > 1 − 1/z. V bodě 1 začíná r výš a při dotyku by měl derivaci 1/z větší než 1/z², takže nemůže přejít dolů. Dosazením dolní meze dostaneme 2(2z−1)(z−1) > 0.

Každá tečna h proto leží pod grafem. Pro libovolně navržené rozteče sᵢ v jednotkách x z toho plyne obecná dolní mez

    Σ kᵢ [h(sᵢ) − sᵢ h′(sᵢ)] + 11 minᵢ [kᵢ h′(sᵢ)/wᵢ].

Program najde rozdělení s téměř shodnými váženými derivacemi a vyhodnotí právě tuto mez. Dostačující tuhost naopak dokládá konkrétní rozdělení z horních mezí úniku. Pro každou uvedenou horní mez kontroluje Σ βᵢ ≤ 550 při λ = 0. Číselné intervaly jsou sestrojeny s běžnou přesností plovoucí řádové čárky. Nejde o formální certifikaci zaokrouhlování Besselových funkcí.

| Návrh | κ pro dosažení sousedního minima | κ pro dosažení vrcholu |
|---|---:|---:|
| B11 | 0,84061 až 0,84062 | 0,85481 až 0,85482 |
| P3 | 1,23042 až 1,23044 | 1,25108 až 1,25109 |
| P4 | 1,38335 až 1,38337 | 1,40659 až 1,40660 |
| P8 | 4,49960 až 4,49962 | 4,57447 až 4,57448 |
| C4 | 0,69261 až 0,69262 | 0,70436 až 0,70437 |
| C8 | 2,53725 až 2,53726 | 2,57909 až 2,57910 |
| Mix | 0,98737 až 0,98738 | 1,00412 až 1,00413 |
| Rotor | 1,10754 až 1,10755 | 1,12624 až 1,12625 |
| Reliéf | 37,3082 až 37,3083 | 37,8973 až 37,8974 |

Jde pouze o udržení během jedné sekundy v této rodině sinusových potenciálů. Všechny řádky používají původní geometrie a rovnoměrné rozteče uvnitř jednoho prvku. Při κ = 1 nemůže P3 projít ani při libovolném přerozdělení rozsahu mezi osy. **Mix je přesně mezi oběma definicemi ztráty.** Při původních rozměrech a omezené tuhosti překročí riziko sousedního minima 4,24 × 10⁻⁹. Po změně roztečí na 0,92846 a₀ pro čtyřpolohové a 0,91340 a₀ pro osmipolohový kruh vyjde asi 5,93 × 10⁻¹⁰. První dosažení sedla má riziko 1,186 × 10⁻⁹. Změnou rozteče už ho pod limit nedostaneme. Celý výpočet je v [material_limits.csv](results/material_limits.csv). Méně přesný Kramersův přepočet je pro kontrolu v [curvature.csv](results/curvature.csv).

Tato část odpovídá na otázku, kolik stojí zakřivení potenciálu. Omezení příkonu, čtení, maximální síly a ceny řízení přidává [souboj drah](DRAHY.md).
