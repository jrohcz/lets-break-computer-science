# 24 · Kdy může zmizet minulost

## Co chceme odstranit

V E21 už víme, že pro 62 vybraných pokračování stačí po poslední události 15 bitů. Stačí tak malá paměť už v každém dřívějším okamžiku? Umí stroj přijímat samotné volby zvenku a přestat je držet přesně tehdy, když přestanou mít vliv na budoucnost? Co když mu člověk neposílá čas?

Zachováme celý veřejný text, varianty 4 a 20, pořadí 18 viditelných rozhodnutí ze hry 21 a všech 62 předem daných otázek `results/single.json` z E21. Po každé z 18 událostí se rozhoduje o dalších až dodatečně. Teprve na konci přijde jedna z otázek, stroj vrací jedno ID. Konečný vstup lze číst opakovaně ze stejného okamžiku. Žádné skóre ani otisky. Před měřením známe výsledky E21 včetně počtu 27 727 různých konců. Počty rozlišitelných nedokončených minulostí jsme ještě nepočítali.

1. Pro každý okamžik k od 0 do 18 určit přesný počet rozlišitelných dosavadních cest. Dva dosavadní průběhy lze sloučit, právě když je nerozliší žádný společný budoucí sled voleb a následná otázka. Kontrolovat dvěma postupy. Ukázat konkrétní dvojici, u které teprve další volba rozhodne o tom, zda bylo možné rozdíl zapomenout. Přiznat, pokud příklad nebo překročení hranice 15 bitů nenajdeme.
2. S veřejně dodaným okamžikem (například samostatná poloha vstupu pro každou přicházející volbu) musí stroj pojmout největší počet současně rozlišitelných cest. Když zvenku přicházejí jen dvě značky, spočítat také cenu znalosti času. Definujeme v tomto případě ještě trvale čitelný stav „lze už odpovídat“, před každou osmnáctou událostí nepravdivý. Poslední přijatý krok i neplatné další značky ponechají hotový výsledek čitelný. Předčasné otázky vracejí „ještě ne“. Ukázat, co přesně stojí tato podmínka.
3. Ze samotných pozorování sestavit příjemce, který nemá model, mezivýsledky modelu ani počítadlo mimo účtovanou paměť. Vyzkoušet na dvou strojích. Započítat veškerá pevná pravidla v bajtech. Ověřit každou dovolenou cestu a odpověď. Použít přesné výstupy. Rozlišit porovnání stroje s naměřenou tabulkou od nezávislého nového měření původního modelu.
4. Navazující test bude mít lidské rozhodnutí o pokračování až po přenosu nedokončené minulosti na druhý čip. Příjemce má pokračovat z čísla bez předchozích událostí. Zkusit i odebrání bitu v doloženém svědkovi spodní meze.

Neřešíme minimalizaci pevné velikosti čtečky ani obvyklé zrychlování jazyka či překladače. Omezíme hledání na tento jediný předem vybraný rozsah a ukončíme je po důkazu minim a ověření skutečného chování. Neprovádět restart uprostřed běžícího ověřování E21.
