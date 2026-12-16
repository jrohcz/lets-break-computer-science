# 26, přežije ve zprávě i otázka, kterou jsme neslíbili?

Dodatek k [plánu předání](PASS-PLAN.md) po rozboru tabulky z Macu, před novým měřením na původním modelu na Lenovu. Předvolený stav 547 po deseti krocích má jedinou minulost. Samotným přenosem tohoto stavu bychom ještě nedoložili, že se něčeho opravdu vzdáváme.

Za dvojicí jsou ale stavy 807 a 782. Ke stavu 807 vedou čtyři dvanáctibitové začátky, ke stavu 782 šest. Na obou zůstávají otevřené obě odpovědi. Pro každý z deseti začátků prozkoumáme všech 64 zbývajících možností. Přehrání celých 18 voleb na M92p bude původní, bez zkrácení ve druhé vrstvě. Měříme dvě alternativy ze stejného okamžiku za ` box`.

1. Slíbené ` and farmer` musí souhlasit v rámci každé skupiny při stejném dokončení. U 807 očekáváme 17 možností „had“ a 47 „was“, u 782 pak 49 a 15.
2. Vybraná odlišující otázka ` Everyone` z dřívějšího pokusu 21 se už do slibu nevejde. V obou skupinách po šesti nulách očekáváme u jednoho začátku ` else` a u ostatních ` said`. Dva příklady se stejnou zprávou a odlišnými správnými výsledky pro nový požadavek vyvrátí možnost obnovy tohoto požadavku ze zprávy. Nemá se vyvozovat četnost takového případu ani možnost obnovy nebo nemožnost obnovy libovolného jiného údaje.

V experimentu s přenosem po restartu máme už pouze malý přijímač. Pro obě skutečně vrácené zprávy ověříme v čerstvém místním čtenáři celý slib a zkusíme i jiné začátky, které končí stejnou zprávou. Zkoušku ukončíme tímto rozlišením.
