# Devět přímek, pět kruhů, jedenáct rozlišitelných směrů

Důkaz je pro stejnou službu jako v pokusu 13. Uvažujeme libovolně dlouhou historii. Vnitřní stav nemusí být určen rozvrhem jednoznačně. Nezáleží na způsobu řízení ani na tom, zda je návrh čitelný člověkem.

## Co musí hmota rozlišit

Počáteční rozvrh je prázdný. Příkaz buď posune čas o jedno políčko s opakováním po osmi, nebo přepne jediné políčko v poloze 0 až 7 vzhledem k přítomnosti. Po ustálení má být dostupná obsazenost právě teď. Žádné datum, vnější index, pomocná historie či další volný krok.

Označme rozvrh množinou obsazených míst. Změna místa j je symetrický rozdíl s {j}. Čas T odečte od každého místa jedničku modulo osm. Všechny rozvrhy lze vytvořit úpravami. Odečet právě teď a po sedmi dalších krocích odhalí celý rozvrh. Dva různé rozvrhy tak musí mít různé fyzické stavy. Totéž platí, pokud sdílejí aktuální odpověď.

Modelujeme konečné polohy v potenciálových jamách. Přípustný krok nechá všechno stát, nebo změní jednu souřadnici o jeden sousední důlek. Na úsečce Pq se krajní polohy nedotýkají. Na kruhu Cq spolu sousedí. Čísla udávají počet poloh. Počítáme změny mezi ustálenými stavy. Pokud se při ovládání musí přepnout další pomocné prvky, nesmějí zdarma uchovat informaci pro příští příkaz. Energeticky je účtujeme zvlášť.

## A. Pět kruhů je přesné minimum při osmi polohách na kruhu

Rozvrh {0,1} má osm různých sousedů po úpravách a další dva sousedy v čase, {1,2} a {7,0}. Do středu jsme mohli přijít ze skutečné historie. Není nutný příkaz zpět. Všech deset sousedů se liší. Kruh má dva směry, čtyři kruhy dávají nejvýš osm sousedů. Je tedy potřeba alespoň pět kruhů, dokonce i kdybychom dovolili mnohem víc poloh.

Konstrukce **Mix** používá čtyři kruhy o čtyřech polohách. Na jednom takovém kruhu jsou dvě sousední časová místa. Kolem dokola leží „obě volná“, „jen první obsazené“, „obě obsazená“, „jen druhé obsazené“. Každá úprava vede o jeden krok vpravo či vlevo. Pátý kruh o osmi polohách ukazuje začátek čtení. Posun se zastaví u prázdného i plného rozvrhu. V homogenní verzi C8 přiřadíme na prvních čtyřech kruzích po půlotáčce stejný význam. Obě konstrukce dosahují pěti.

Pro **pouhé čtyřpolohové kruhy** je třeba šest. Každý čtyřcyklus má přesně tvar čtverce se dvěma nezávislými znaménky. Pět takových kruhů by dalo 10 znamének, což vyloučí část C. Šest stačí. U posledního kruhu stačí používat dvě sousední polohy. Ve variantě C4 používáme přímo přímku P2 na tomto místě, aby se neskrývaly náklady za nevyužité stabilní směry.

## B. Konečné přímky potřebují nejméně devět os

Tato část se týká i návrhů, které mění význam souřadnic v průběhu času.

Očíslujme polohy na každé přímce po jedné. Výška bodu je součet čísel jeho souřadnic. Není to energie. Při každém skutečném kroku se výška změní o jednotku. Uvažujme pouze dosažitelné body. V nejvyšším bodě vedou všechny dosažitelné kroky dolů. Už osm úprav proto vyžaduje alespoň osm os.

**Předpokládejme osm os.** Konstantní rozvrh znamená všechno volné nebo všechno obsazené. Má osm různých cílů úprav. Každý jiný rozvrh vyžaduje devátého souseda pro posun času. Ten zachová počet obsazených míst a změní rozvrh, zatímco úpravy počet vždy změní.

Vybereme jednu pevnou osu i. Pro výšku h označíme nejmenší dosaženou souřadnici i v této výšce jako a(h). Jednotkový krok po ose j značíme eⱼ. Od nejvyšší výšky postupujeme dolů a vždy prokážeme dvě tvrzení.

1. Každý bod s ve výšce h na minimu a(h) má konstantní rozvrh. Jeho osm sousedů s − eⱼ jsou jednotlivé odchylky od konstanty. Každá se v čase posune právě do s − 2eⱼ.
2. Výška h − 1 musí existovat a a(h − 1) ≤ a(h) − 2.

Předpokládejme platnost tvrzení pro všechny vyšší vrstvy. V nejvyšší vrstvě zmínky o vyšších vrstvách jednoduše odpadají.

Bod s nemůže mít dosažitelného souseda nahoře. Z druhého tvrzení pro vyšší vrstvu by takový bod musel mít na ose i souřadnici alespoň a(h)+2. Proto je s konstantní. Všechny dolní směry musí dát osm odlišných odchylek.

Vezměme y = s − eⱼ. Nahoru se z něj může jít nejvýš na souřadnici a(h)+1. Všechny horní body se souřadnicí a(h) jsou konstantní, jak jsme právě ukázali. Co když je horní soused v na a(h)+1 nekonstantní? Potřebuje devět sousedů, takže aspoň jednoho výš. Tím může být jen v + eᵢ na minimu vyšší vrstvy. Z prvního tvrzení pro tuto vrstvu se v musí v čase posunout do v − eᵢ, tedy právě do y. Opačným směrem to nejde. Jedna odchylka putuje s periodou osm a dvě různé odchylky se liší ve dvou místech. Z y tak nelze jedním příkazem zpět do v.

Nahoru může vést jediný druh potřebného výsledku, a to vrácení odchylky zpět na konstantu. Zbylých osm výsledků z y musí obsadit všech osm dolních směrů.

Pro různé osy j a k musí být s − eⱼ − eₖ společným nekonstantním cílem obou jednotlivých odchylek. Jedinou možností je dvojitá odchylka v těchto dvou místech. Jejich časové posuny jsou navzájem různé. Pro časový posun z y zbývá jen přímý krok do s − 2eⱼ. Tím je dokázáno první tvrzení.

Nakonec zvolme j = i. Bod s − 2eᵢ je opět jediná odchylka. Potřebuje devět různých sousedů, tedy alespoň jeden použitelný krok nahoru. Jeho časový předchůdce je nepoužitelný ze stejného důvodu jako výše. Každá jiná horní možnost má souřadnici a(h) − 2. Druhé tvrzení platí také.

Mohli bychom tak sestupovat bez konce. To v konečném prostoru nejde. **Ani osm libovolně dlouhých konečných přímek nestačí.**

### Konstrukce na devíti osách

Sedm krátkých přímek nese sedm obsazeností. Dvě zbývající souřadnice x,y společně určují jeden bod na ploše 16 × 16. Na ploše je funkce p(x,y) s hodnotami 0 až 7. Čas určuje p a osmou značku určuje parita součtu x + y + p. Ověřená plocha je v [relief16.txt](relief16.txt). Každý její bod má dva potřebné sousedy.

- U jednoho je p stejné. Změna x nebo y o jednotku přepne osmou značku, čas stojí.
- U druhého vzroste p o jednotku modulo osm. Změní se také sudost x + y, takže osmá značka zůstane stejná.

Úprava j míří na fyzické místo (p + j) modulo osm. Jen osmé místo sáhne na plochu. U ostatních úprav se pohne jedna ze sedmi krátkých přímek. U konstantního rozvrhu zůstane časový krok stát. Výchozí poloha je v rohu [0,0].

Plochu našlo hledání s omezením na čtvrtotáčkovou symetrii, při níž se p posune o dvě. Symetrie zmenšila prostor hledání, důkaz platnosti ji nepotřebuje. Zkontrolovat konstrukci znamená ověřit dva sousedy u každého z 256 bodů. Další kontrola prochází všech 32 768 poloh a devět příkazů včetně nedosažitelných kombinací. Z prázdného začátku je dosažitelných 32 640 poloh. Dvě osy spolu skutečně sdílejí dvě role. Zbývající levné polohy lze také vložit do sedmi delších přímek, když jsou dostupné jen stejně dlouhé prvky. Energetické srovnání dává konstrukci výhodnějších sedm krátkých prvků.

**Tím je obecná mez devět přesná.** Pokud délku každé přímky předem omezíme na 3, 4 nebo 8 poloh, máme bez omezení vnitřních rolí interval 9 až 10. U oddělené části pro čas je deset přesná mez. Pro úpravy potřebujeme osm os opět podle nejvyššího bodu. Samotné časové posuny u rozvrhu periody osm potřebují dvě další. Při opakování jediného příkazu musí v konečném prostoru časem vzniknout cyklus délky dělitelné osmi. Na jedné přímce je jednoduchý cyklus délky nejvýš dva. Dvě osy stačí například k oběhnutí okraje 3 × 3, obdélníku 4 × 2 nebo delšího obdélníku 8 × 2 se dvěma oběhy významu.

[Silnější výsledek pro krátké osy](KRATKE.md) vylučuje u tří poloh sdílení času s libovolným počtem pevných značek, pokud vždy rozlišujeme všechny jejich kombinace s osmi fázemi. Pro čtyři a osm poloh jsou přiložena další konečná vyloučení. Obecný důkaz devíti os nic z této struktury nevyžaduje.

## C. Kolik přechodů je nutné fyzicky rozlišit

Pro důkaz přiřadíme každému rozhraní mezi sousedními polohami na přímce jedno znaménko. Na pravidelném kruhu se sudým počtem poloh jej přiřadíme dvojici protilehlých rozhraní. Každá poloha má jednoznačný podpis. Jediný sousední pohyb změní právě jedno znaménko. Jde o geometrickou projekci. Počet skutečných měřidel se může lišit, například pokud jedno měřidlo používáme opakovaně v čase.

Začněme ve stavu {0,1} po dvou krocích z {2,3}. Počítáme sousedy vzdálené přesně dvě změny podpisu.

| Cesta | Počet |
|---|---:|
| Dvě různé úpravy nyní | 28 |
| Jedna úprava o krok dřív nebo později | 16 |
| Bod o dva časové kroky dřív nebo později | 2 |

Pohled do minulosti je pohled na dosažená místa, žádnou zpětnou operaci nevyžadujeme. Prvních 28 má sudý počet značek a rozdíl proti středu ve dvou místech. Dalších 16 má lichý počet a dvě výchozí podoby jsou samy o čtyři místa od sebe. Poslední dva mají sudý počet a čtyři rozdíly proti středu. Všech 46 konců je různých a liší se i od středu. Obě změny na každé cestě musely být na různých znaménkách. Deset znamének nabízí pouze 45 dvojic. **Alespoň 11 odlišných rozhraní nebo jejich protilehlých párů musí nést skutečně různé budoucnosti.** Argument nevyžaduje, aby všechny polohy byly dosažitelné.

## D. Přesná mez odstupu při sdíleném okně

Předpokládejme stejný rozptyl nezávislého šumu v každém kartézském směru. Měříme vzdálenost v jednotkách tohoto referenčního šumu. Poloměr A označuje polovinu rozsahu přímky nebo poloměr kruhu. Zdroje omezíme součtem A². Toto je konkrétní izotropní model, nikoli obecný fyzikální zákon.

Požadujeme, aby polovina vzdálenosti sousedních poloh s různou budoucností dosahovala aspoň m.

- Přímka s k skutečně potřebnými předěly vyžaduje A ≥ k m i při nerovných rozestupech.
- Pravidelný čtyřkruh vyžaduje A ≥ √2 m a nabízí nejvýš dvě znaménka.
- Pravidelný osmikruh vyžaduje A ≥ m / sin(π/8) a nabízí nejvýš čtyři znaménka.

Součet A² je proto aspoň 11 m² a mez je dosažitelná. Čtyřkruhy mohou remizovat, protože dvě kolmé projekce kruhu tvoří čtverec. Přímka, na níž vyžadujeme dva různé předěly s různou budoucností, přidá aspoň 4 − 2 = 2 navíc. Aktivní osmikruh přidá aspoň 1/sin²(π/8) − 4 = 2,8284. Pro méně používaných projekcí je tato přirážka ještě větší. Fyzickou náročnost neodvozujeme z počtu jmen přidělených polohám.

Už dvojice stejně pravděpodobných sousedů při gaussovském šumu dává dolní mez na nejhorší chybu při **jediném společném odečtu**. Nejlepší dělicí rovina je uprostřed. I kdybychom předem věděli, že stav je jedním z této dvojice, chybujeme s pravděpodobností Q(m), kde Q je horní chvost standardního normálního rozdělení. Aspoň jeden z dvojice se musí mýlit tak často i v obecnějším problému. Platí pro obnovu celé budoucnosti z odečtu. Pokud je úlohou pouze jednorázová okamžitá odpověď nebo máme další zdroj měření či bezplatnou paměť, závěr se mění.

Při E = Σ A² / 2 a požadavku 10⁻⁹ na nejhorší odečet stačí 11 samostatným znaménkům E = 223,5909. Zde 1 − (1 − Q(√(2E/11)))¹¹ = 10⁻⁹. Každá realizace vyžadující dva skutečné předěly na jedné přímce potřebuje nejméně 13 [Q⁻¹(10⁻⁹)]² / 2 = 233,8290. Aktivní pravidelný osmikruh vyžaduje alespoň 248,7298. Tato dvě čísla jsou dolní meze, nikoli příslib dosažitelnosti. Mezi nezávislými znaménky je rovnoměrné rozdělení optimální, protože log Φ(√(2E)) je rostoucí konkávní funkce energie. Z toho neodvozujeme univerzální optimum pro libovolnou látku, společný šum, jiné krajiny ani typ pozorování.

Numerické kontroly najdeš v [hard_limits.py](hard_limits.py) a [results/limits.json](results/limits.json). Po zahrnutí tepelné výchylky a ceny pohybu se pořadí může změnit, jak popisuje [technický účet](MODEL.md).
