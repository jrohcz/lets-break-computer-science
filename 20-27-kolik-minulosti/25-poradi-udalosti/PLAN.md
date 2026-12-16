# 25 · Kolik paměti potřebuje jediná odpověď

V pokusu 24 jsme přidali otázku ` and farmer`, ID 268 a 1 777. Původní model po ní na všech 262 144 historiích vrací jen ` had` nebo ` was`. Od této chvíle člověk chce právě tuto jedinou odpověď. Konečný výsledek má jeden bit. Naprogramujeme příjemce doslova z toho, které dřívější události může v budoucnu odlišit.

## Fyzické zadání

Historie na straně původního modelu má stále stejné časové pořadí a stejných 18 binárních voleb ze hry 21. Již hotovou historii předáváme po jednom bitu. Nemusí být možné ji načíst naráz. Každý bit odezní a jeho pozice se neopakuje. Vysílač pouze předává skutečně zaznamenané volby na určených místech. Neposílá předem vypočtený výsledek. Pořadí je veřejné, pevné a stejné pro všechny historie. Není dovoleno nést další data časováním. Budou-li volby vznikat teprve během příjmu, lze bez dalšího použít jen přirozené pořadí. Při jiném pořadí je nutný přístup k dřívějšímu záznamu u odesílatele. Tuto cenu uvedeme.

1. Zjistit přesný počet rozlišitelných případů v každém okamžiku v původním pořadí. Předpokládáme, že během příjmu bude potřeba víc než jediný bit. Určit, co se stane, když se smí změnit jen pořadí příchodu stejných 18 bitů. Žádné průměrování nebo tolerovaná chyba.
2. Pokud to půjde, najít ostré minimum přes všechna pevná pořadí. Dva případy. Buď se stroj o okamžiku dozví zvenčí, nebo má sám po 18. volbě hlásit připravenost a vracet odpověď. V druhém případě nesmí být mimo započtené bity počítadlo. Nehotové čtení vrací „ještě ne“. Hotový stav se dalším vstupem nemění. Zastavit hledání, jakmile bude známá šířka pro obě zadání. Zpětné dotazy a pořadí závislé na datech nezkoumat.
3. Připravit samostatné zapojení, které nepotřebuje model ani žádné obecné operace nad textem. Uvést proměnlivou paměť, pevná pravidla a vstupy odděleně. Zkoušet každou z 262 144 původních historií v původním i zvoleném pořadí. Prokazatelně ověřit, že přeházení bez změny příjemce není totéž. Odlišit skutečný vstup 18 postupných voleb od možnosti mít všech 18 vodičů současně.
4. Výpočet obecné meze kontrolovat druhým pořadím odvozování a vybrané cesty nezávislým srovnáním všech skutečných pokračování. Přestat po ověření vztahu mezi pořadím, časem a potřebným počtem fyzických míst. Nehledat další text, výhodnější otázku ani nejlepší rychlost běžného procesoru.
