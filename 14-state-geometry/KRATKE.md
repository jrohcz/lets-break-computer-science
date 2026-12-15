# Co přesně brání kratším přímkám

V [hlavním důkazu](DUKAZ.md) devět os stačí, pokud na dvou z nich dovolíme šestnáct poloh. Můžeme je zkrátit? Odlišme samostatný čas, čas sdílený s událostmi a úplně volnou geometrii kalendáře.

## Silnější model sdílení

Z devíti os vyčleníme m os pro společný pohyb začátku čtení a m−1 nezávislých značek na **pevných** místech. Zbytek nese každou další značku samostatně. Na společné části přikazujeme buď posun o jednu z osmi fází se všemi značkami beze změny, nebo změnu jedné libovolné značky při zachované fázi. V této části tedy vyžadujeme celý graf těchto pohybů včetně posunu při každé kombinaci značek. I když na globálně konstantním rozvrhu můžeme zastavit, při stejném stavu společné části dokážeme zvolit ostatní místa tak, aby rozvrh konstantní nebyl, pokud zbývá aspoň jedno volné místo mimo tuto část a m ≥ 2. Význam společné části předpokládáme nezávislý na hodnotách mimo ni.

Nevynucujeme jedinou polohu pro danou kombinaci. Tvar dosažitelné oblasti, historie, směry jednotlivých kroků i to, které souřadnice mají jakou úlohu, jsou libovolné. Tato podmínka se netýká řešení, kde už samotná fáze a pevná místa přestanou mít smysl. Tam závazná zůstává pouze budoucí odpověď kalendáře.

## Tři polohy na ose. Důkaz pro libovolné m

**V součinu m třípolohových přímek nelze tímto způsobem nést osm fází společně s m−1 nezávislými značkami.** Platí i při kratších přímkách vložených do třípolohových. Následující argument připouští libovolnou neprázdnou množinu použitých bodů uzavřenou pod všemi požadovanými kroky.

Každý bod potřebuje m různých sousedů. Jednomu říkejme časový. Jeho fáze je o jednotku větší, ostatní mají stejnou fázi jako výchozí bod. Všechny fáze počítáme modulo osm.

1. **Roh je nutný.** Vybereme použitý bod s co nejvíce krajními souřadnicemi. Kdyby měl některou prostřední, nesměl by ji změnit. Počet dostupných sousedů by byl menší než m. V rohu tedy máme přesně m sousedů a **každého** musíme použít.
2. **První časový krok.** Z rohu A fáze 0 vede po ose i do středu hrany B fáze 1. B má m+1 fyzických sousedů. Nemůže se vrátit do A, proto musí použít všechny ostatní. Opačný roh D na téže hraně musí z B vzniknout úpravou. Kdyby do D vedl posun času do fáze 2, D by musel umět vrátit se k B do fáze 1. To je nemožné. D má tudíž fázi 1.
3. **Druhý časový krok.** Z B vede na střed stěny Z fáze 2 po nějaké ose j odlišné od i. Pokud žádná taková osa není, už jsme ve sporu. Na hraně A ve směru j leží střed C fáze 0. Z C se v jednom kroku nedostaneme k Z. Musíme tedy použít všech m ostatních sousedů C, včetně opačného rohu E. Ze stejného důvodu jako u D je tento přechod úprava. E má fázi 0.
4. **Směr času v D je vynucený.** Z D posuňme čas po ose k. Je to jiná osa než i, protože směrem i leží B stejné fáze. Nový střed hrany F fáze 2 musí použít všech m sousedů kromě D. Mezi nimi je i střed stěny os i,k, soused B. Také B musí tento bod použít. Z B lze přejít do fáze 1 nebo 2, z F do fáze 2 nebo 3. Společný bod má fázi 2. Z B vede pouze jeden takový krok, totiž do Z. Proto k = j.
5. **Spor na čtvrtém rohu.** Opačný roh G za F má fázi 2 podle stejného argumentu jako v kroku 2. Rohy E a G se liší v jediné souřadnici i. Oba musí použít střed společné hrany. Z E má fázi v množině {0,1}, z G v množině {2,3}. Společná možnost neexistuje.

Z toho vychází přesně deset os pro tři polohy v celé této rodině včetně případů, kdy čas sdílí libovolný počet pevných značek. Horní mez poskytne okraj čtverce 3 × 3 a osm krátkých přímek.

## Konečná vyloučení pro čtyři a osm poloh

| Počet poloh nejvýše | Společné osy m | Nezávislé značky vedle fáze | Výsledek společné části |
|---:|---:|---:|---|
| 8 | 2 | 1 | Nemožné |
| 4 | 3 | 2 | Nemožné |
| 3 | 4 | 3 | Nemožné i podle důkazu výše |

Výsledek pro m vylučuje také menší m při stejném horním omezení počtu poloh. Kdyby šlo sdílení na menší ploše, přidáme za každou chybějící osu další nezávislou značku na dvou sousedních polohách. Menší počet poloh se vždy vejde do delší přímky, nevyužité body stačí vynechat.

### Jak ověřit vyloučení

[short_axes.py](short_axes.py) sestaví úlohu splnitelnosti. Pro bod v a přípustné označení y zavede tvrzení X(v,y). Bod může mít nejvýše jedno označení, případně zůstane nepoužitý. Z X(v,y) musí pro každou předepsanou změnu na y′ vyplývat disjunkce X(w,y′) přes všechny sousední body w. Další podmínky popisují pouze zjednodušení zachovávající existenci řešení.

- Z neprázdné uzavřené množiny lze vybrat konečnou silně souvislou komponentu bez výstupů. Každý její bod má předchůdce. Komponentu můžeme posunout tak, že minimum na každé ose je nula. Nevynechá žádnou mezilehlou vrstvu.
- Každý příkaz obrací jak paritu součtu souřadnic, tak paritu fáze plus počtu značek. Jejich rozdíl je tedy na komponentě konstantní. Cyklickým posunem fáze a převrácením libovolné podmnožiny značek můžeme první použitý bod na první stěně označit prázdnými značkami a fází 0 nebo 1 podle parity jeho souřadnic. Tím je parita sladěna všude. Ani číslo označení, ani počáteční bod nejsou povinnou vlastností hledaného zařízení.

Generátor vytvoří výchozí klauzule znovu při každém ověření. [rup.cpp](rup.cpp) nezávisle prověří každý přiložený odvozený výrok metodou RUP. Dočasně předpokládá jeho negaci a z klauzulí s jedinou zbývající možností vyvozuje další nutné hodnoty až do sporu. Každý takový výrok tedy vyplývá z předchozích. Poslední odvozená klauzule je prázdná. Negativní kontrola zkusí tento poslední krok bez pomocných výroků a musí jej odmítnout.

[Záznam kontrol](results/short_axes.csv) obsahuje i otisky vstupů a nekomprimovaných důkazů. Stačí Python, standardní knihovna a překladač C++17. Volitelné zopakování hledání využívá Glucose 4 v python-sat. Ze záznamu se vynechávají pomocné pokyny ke smazání odvozených tvrzení.

```bash
python3 short_axes.py
python3 short_axes.py --search
```

Důkaz nic neříká o délce běhu jiných hledání. Časový limit při hledání nepovažujeme za vyloučení.
