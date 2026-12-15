# Jeden nosič a 1 277 průchodů

[Vyzkoušejte v laboratoři](hmota.html#particle) · [Všech 2 304 požadavků](results/junction_edges.csv) · [Tepelná zkouška](results/junction_thermal.csv)

V předchozích důkazech se každá samostatná poloha mohla měnit jen podél přímky nebo kruhu. Co když místo toho necháme jedno zrnko cestovat krajinou s rozcestími? Uvažujme jeden důlek za každou rozeznatelnou budoucnost. Právě jeden důlek je v každém okamžiku obsazený. Každý přechod do jiné budoucnosti projde jediným přímým průchodem bez dalšího stabilního zastavení. V této části tedy měníme přípustné sousedství. Pořád máme stejnou vnější službu a jeden krok.

Není potřeba zvláštní těleso odměřující čas. Veškerou práci lze geometricky předepsat tvarem sítě. Tohle je kandidát proti našemu vlastnímu předpokladu nezávislých souřadnic. Následující výpočet odděluje nutné podmínky sítě, podmíněný fyzikální model a jeden konkrétní návrh ovládání.

## 1. Přesná velikost sítě

Rozvrhy jsou rozlišitelné osmi po sobě jdoucími odečty. Potřebujeme nejméně 256 jamek. Každá z osmi úprav vždy vede do jiného rozvrhu a je sama sobě inverzí. Na jednu úpravu proto potřebujeme 128 různých neorientovaných průchodů, celkem 1 024. Čas má dva pevné body. Ze zbylých 254 směrů sdílejí právě dva tentýž průchod, protože pouze dvojice střídavých rozvrhů má přesně periodu dva. Už pro čas jich tedy potřebujeme 253. Úpravy mění počet obsazených míst, čas ho zachová. Nemají společné hrany.

**Přesně 256 jamek a 1 277 průchodů stačí.** Spojíme příslušné dvojice. Předepsaný směr zapneme jen u výchozí jamky. Počet skutečných pohybů je při posunu času 254/256, při úpravě jeden. Dostáváme 2 302 řízených směrů, pokud má každý vlastní ovládání. Při povolení několika fyzických podob každé budoucnosti žádnou nutnou dvojici rozvrhů z grafu neodstraníme. Důkaz o počtu průchodů předpokládá, že každý průchod spojuje pevnou dvojici jamek. Přestavitelné výhybky, větve sdílející dlouhý úsek nebo časově proměnná spojení vyžadují zvláštní analýzu.

## 2. Proč nestačí rovná plocha

Ponechme jen dosažitelné jamky a pro každý potřebný příkaz z každé jamky jedinou realizující hranu. U konstantního rozvrhu smíme vynechat čas a znovu omezit množinu na dosažitelnou. Odstraníme vícenásobné hrany a zapomeneme směry. Zůstane jednoduchý souvislý graf s V ≥ 256 vrcholy a E hranami. I kdybychom dovolili libovolně mnoho různých podob každé budoucnosti, [vážení přechodů](PRIMKY.md) dává E ≥ 1277 V / 256. Při tomto vážení potřebujeme jen odlišné cíle, žádnou konkrétní geometrii.

V každém trojúhelníku musí být sudý počet změn obsazenosti, protože každá obrátí sudost počtu schůzek. Čistě časové trojúhelníky nemohou vzniknout. Každý časový krok po neustálené oběžné dráze obrací paritu pořadí na cyklu délky 2, 4 nebo 8, i když jde v obráceném směru. Zbývají dvě úpravy a jeden časový krok.

Časová hrana trojúhelníku tedy spojuje dva rozvrhy lišící se přesně ve dvou místech. To nastává, když je kolem kalendáře jediný souvislý úsek obsazenosti s délkou 1 až 7. Takových rozvrhů je 8 × 7 = 56. Zbývajících 200 rozvrhů se takového časového kroku neúčastní. Z každé jamky máme nejvýše jeden vybraný časový krok, takže nejvýše **V − 200** hran může být časovou stranou trojúhelníku. Každá taková hrana může v nakreslení bez křížení sousedit nanejvýš se dvěma trojúhelníkovými stěnami.

Na orientovatelné ploše rodu g označme počet stěn F. Stačí uvažovat buněčné vnoření minimálního rodu. Každá netrojúhelníková stěna má délku alespoň 4, včetně započítání obou stran mostů. Graf je jednoduchý, souvislý a má více než dva vrcholy. Sečteme délky hranic a použijeme Eulerův vztah.

    2 E ≥ 4 F − 2(V − 200)
    V − E + F = 2 − 2g
    E ≤ 3 V − 204 + 4g
    4g ≥ (1277/256 − 3)V + 204 ≥ 713.

Je tedy třeba **g ≥ 179**. To je dolní mez. Žádné tvrzení o dosažitelnosti 179 zde neděláme.

V kresbě v rovině v obecné poloze smažme z každého křížení jednu z jeho dvou hran. Odstraníme nejvýše tolik hran, kolik bylo křížení. Oddělené části výsledné kresby lze v rovině spojit mosty bez dalších trojúhelníků. Pro tuto kresbu platí stejná horní mez s g = 0. Původní cesty proto musejí vytvořit nejméně **713 párových křížení mimo jamky**. Ve třech rozměrech lze cesty vést nad sebou. Tyto meze neurčují počet potřebných výrobních vrstev ani cenu jednoho křížení. Křížení, kde se cesty skutečně mísí, by změnilo model samostatných průchodů.

## 3. Kdy nedokážeme ani říct, kde částice je

Dovolme nejprve ideálně přesné středy v prostoru a jediné měření tří souřadnic s nezávislým gaussovským šumem η = 1. Při [stejném okně](MODEL.md) leží středy v kouli s poloměrem R = √520. Aby vůbec nejlepší společné rozhodnutí dokázalo odlišit každou dvojici s nejhorší chybou nejvýše 10⁻⁹, musejí být od sebe nejméně 2m, kde m = Q⁻¹(10⁻⁹) = 5,997807… Z každé budoucnosti vyberme jednoho zástupce. Vnitřky koulí poloměru m kolem zástupců se nesmějí protínat. Všechny se vejdou do koule poloměru R + m.

    N ≤ (1 + R/m)³ < 111.

Vyhovělo by tedy nejvýše 110 různých středů. Nutné okno pro 256 je alespoň 514,75 kBT. To je velkorysá objemová mez. Nezkoušíme hustě vyskládat prostor ani měřit hmotu jinou veličinou. Pro pouhé zjištění aktuální obsazenosti tento argument neplatí.

Zkusíme proto zrnko zjišťovat lokálně. Do každé jamky dáme jeden samostatný snímač. V centrální polovině dané jamky ideálně vidíme na právě jednom místě signál √520 a jinde nulu. Nejvyšší součet čtverců je stále 520, protože částice je jediná. Detektorů je však 256. Stejné prahy v půli amplitudy dávají při η = 1 součtovou mez 256 Q(√520/2) < 5,25 × 10⁻²⁸. Mimo centrální polovinu přičteme celou pravděpodobnost tepelné výchylky. Při výšce 50 kBT vychází navíc 2,21 × 10⁻¹². Skutečné spojení čidla se zrnkem, možnost ploché odezvy, přeslechy a šum společné reference neznáme.

## 4. Přesný účet bariér v jedné rodině drah

Uvažujeme stejně dlouhé samostatné průchody délky a. Na každé větvi je potenciál β sin²(πu), měřený v kBT, u je vzdálenost podél větve v jednotkách a. Před prvním dosažením sedla je vzdálenost od střední jamky jednorozměrná difuze s odrazem v nule. Při průchodu středem se mohou vybrat různé větve. Všechny mají z pohledu vzdálenosti stejnou délku, pohyblivost a potenciál. **Počet větví riziko nenásobí.** V tomto modelu sdílejí i celkovou pravděpodobnost pobytu v jamce. Symetrická rovnováha vyžaduje stejnou váhu na každé větvi.

Proto lze použít vzorec pro dvě strany ze [zkoušky držení](ZACHYCENI.md). Současně jde o jeden pohyblivý prvek s 1 277 oddělenými sedly. Použijeme stejný strop 50 kBT i celkový rozpočet 550 kBT jako v [souboji drah](DRAHY.md). Pro dobu klidu 1 s a t₀ = a²/D platí

    β = min(50, 550 / (1 + 1 276 λ))
    M ≤ M₊ = t₀ I₀(β/2)²/4
    P(H ≤ 1 s) ≥ max(1 − M₊ / 1 s, (1 s − t₀/4)/(M₊ + 1 s)).

První mez je Markovova nerovnost pro nezápornou dobu do prvního sedla. Druhá používá počáteční tepelnou rovnováhu. Jestliže přechod má trvat nejvýše π/2 ns při referenční síle, ve společném modelu konstantního pohonu smí být délka nejvýše π a₀/2. Volíme i tuto nejpříznivější délku pro klid.

| Délka | Dolní mez úniku při λ = ⅓ | Nejvyšší přípustná λ pro držení při 10⁻⁹ |
|---|---:|---:|
| a₀ | 0,9999997550 | 0,00973091283 až 0,00973091295 |
| π a₀/2 | 0,9999993955 | 0,00997399923 až 0,00997399951 |

U kratší dráhy je při λ = 0,0095 horní mez 4,074 × 10⁻¹⁰. Při λ = 0,0100 je dolní mez 2,711 × 10⁻⁹. I u nejdelší dráhy překročí při jednom procentu 1,098 × 10⁻⁹. Jde o první dosažení sedla, včetně možného návratu. Hranice se vztahuje na stejné sinusové průchody a zvolený způsob ocenění připnutí. Není obecnou vlastností částic.

## 5. Platíme i řízení a přepínání

Konkrétní provedení **Tube** používá šestnáct místních bloků po šestnácti jamkách. Každý ohlásí zásah, více zásahů a obsazenost aktuálního místa. Společný blok povolí pohon jen při právě jednom zásahu v celé síti. Zvolený směr se dočasně zachytí a další rozhodnutí se během pulzu odpojí. Poté znovu proběhne skutečný odečet. Během každého příkazu smí být aktivní nejvýše jeden směr. Při časovém kroku na dvou konstantách zůstane vše stát.

| Co se mapovalo | Kopií | LUT4 na kopii | LC na kopii | Řízené směry na kopii |
|---|---:|---:|---:|---:|
| Blok obsahující prázdný rozvrh | 1 | 183 | 185 | 143 |
| Prostřední bloky | 14 | 183 | 185 | 144 |
| Blok obsahující plný rozvrh | 1 | 183 | 185 | 143 |
| Společné povolení | 1 | 36 | 38 | 0 |
| **Součet** | **17** | **2 964** | **2 998** | **2 302** |

Každý ze čtyř různých bloků se syntetizoval i propojil samostatně. Celá sestava se všemi směry by se jako samostatné vnější kontakty na jeden použitý obvod nevešla. Radiální pohon, externí vedení, cena synchronizace více čipů, rozměry a odbočky nejsou technologicky ověřené. Výsledek součtu nelze označit za ověřené rozložení celého zařízení.

Ve [stejném ceníku](MODEL.md) stojí dva odečty 3 584 520 kBT. Na směrové výstupy a jejich zachycení vychází 2 302 000, na logiku 364 059, na řízení a rezervy 32 770. Celkem před pohybem **6 283 349 kBT**. Výpočet nezahrnuje neznámou spotřebu navíc mezi bloky. Jde o cenu jednoho konkrétního návrhu, počet potřebných aktivních vodičů při jiném principu směrování může být nižší.

Zkusme navíc příznivou podmínku pro pohyb. Ideální dočasné vedení při pulzu promítne cestu do jediné přímé dráhy k cíli. Výchozí kladná výchylka na požadované větvi má váhu 1/k a na všech ostatních dohromady záporná váhu (k−1)/k. Počáteční hustota na žádné straně nepřevyšuje 1,8násobek symetrické hustoty, protože k ≤ 10. Uvolnění, přesun a návrat do první jamky proběhnou po této dráze podle [modelu zachycení](ZACHYCENI.md). Horní mez chyb návratu a průchodu proto násobíme 1,8 a přičteme zpoždění. Tato podmínka je silná. Přípravu výhybky, její vedení v rozcestí a jejich dodatečné ztráty by fyzická realizace musela ještě zaplatit a ověřit.

Při λ = 0, η = 1 a délce a₀ je v tomto vstřícném modelu chyba pohybu nejvýše 2,36 × 10⁻¹⁰. Cenu pohonu se společnou účinností 25 % a dvojím příspěvkem bariér přidáváme za 1 151 z 1 152 příkazů v průměru. Vyjde 6 288 282 kBT celkem oproti 211 471 kBT za C4 při stejných základních podmínkách úplného odečtu. **Rozdíl je téměř třicetinásobný.** I při vynulování veškeré elektroniky by v podmínce λ = ⅓ samotné držení v této rodině selhalo.

[Generátor](cells.py) · [Kontrola zapojení](junction_logic.py) · [Kontrola geometrie a difuze](junction.py) · [Hranice](results/junction.json) · [Zapojení](results/junction_logic.csv) · [Cena před pohybem](results/junction_cost.json) · [Rozpis včetně modelu výhybky](results/junction_bill.csv)

U každého typu místního bloku se vyzkoušelo všech 2²¹ možností. O společném bloku rozhoduje redukovaný diagram pro 2⁴⁸ možností. Výstupy hlášení každého místního bloku jsou ve skutečně mapovaném zapojení nezávislé na povolení. Tím je rozhodování o právě jednom zásahu ověřeno složením pro všech 256 vstupních čidel. Ověřili jsme i skutečná spojení pro 4 096 platných kombinací včetně osmi podob časového kroku. Tři úmyslně poškozené varianty kontrolou neprošly.
