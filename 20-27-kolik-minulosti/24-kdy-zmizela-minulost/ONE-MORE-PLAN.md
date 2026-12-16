# 24b · Jedna další lidská volba

Po základním výpočtu 24. Pro prefixy 4 573 a 70 109 vznikly po 17 vstupních událostech kódy 3 681 a 36 449. Jsou odlišné nejvyšším bitem. Po poslední volbě 0 dávají oba na všech původních 62 otázek přesně totéž. Po poslední volbě 1 je rozliší otázka ` could`. Při prohlídce existujících dat 21 jsme také zjistili, že z 32 dvoutokenových otázek rozliší první dvojici po nule právě jedna. Má ID 268 a 1 777, tedy ` and` a ` farmer`. První odpověď je ` had`, druhá ` was`.

Před analýzou ostatních řádků tedy přidáváme **právě tuto jednu možnost**. Otázku si člověk smí vybrat až po všech událostech. Bude nutné zachovat další bit pro úplný konec, pro přenos kteréhokoliv rozpracovaného okamžiku nebo pro stroj s vlastní informací o připravenosti? Změříme přesně i případ, že počet rozlišitelných případů vzroste málo a šířka se nezmění.

1. Pro všech 262 144 historií získat ID po novém pokračování. U 172 032 z nich existuje výsledek z 21. Přepočítat i překryv a výsledky porovnat přesně. U svědka zkontrolovat na M92p i původní model. Znovu spočítat řezy oběma metodami. Žádné hledání jiné otázky podle výsledku.
2. Pokud už starý konečný kód nestačí, určit přesně, kolik dodatečných bitů je nutné předat ke **stávajícímu** kódu pro novou odpověď. Určit, ve kterých okamžicích je potřeba víc, pokud příjemce stále nezná zbývající vstupy. Rozlišit možnost přepsat celé rozdělení od omezení nechat starý kód nedotčený.
3. Na fyzickém příjemci ověřit, že přenos bez přístupu k modelu může pokračovat správně i po změně této jediné podmínky, a uvést zvlášť účet za pevná pravidla. Toto je konec rozšiřování otázek. Nehledáme umělý práh volbou vhodného dalšího slova.
