# Pokus 15 · Může jedna soustava přímo pohnout druhou?

Plán z 15. prosince 2026 před číselnými zkouškami. Analytická konstrukce,
směr očekávaného výsledku a parametry jsou už známé.

1. Navázat na [řetězec s 25 skrytými místy](https://github.com/jrohcz/lets-break-computer-science/blob/8723d3b099dfdddf89d2a545cebd74bb737bc7b0/05-from-physics/resonance/ACCESS.md).
   Přidat pasivní lineární soustavu s obousměrnou vazbou mimo skrytý
   úsek. Hledat mez rozdílu pro všechny časy při jednotkové počáteční
   normě. Prověřit přímo spojené matice a kontrolu s přístupem do středu.
2. Změnit nosič. Vstupy nastavují spektrum jako dříve. Máme n = 32 768
   částic, obsazení každého stavu nejvýš jedna. Druhá soustava má n
   hladin, společný pohyb mění jejich energii. Jejich obsazení naopak
   působí na polohu. Bez předání počtu do řídicí logiky.
3. Rozlišit dvě služby. Zachovat přesný počet v rozdělení částic.
   Přímo pohnout břemenem podle jedné pevné hranice. Požadovat obě
   věci současně v bezrozměrném čase 49 s modelovým rizikem pod 10⁻⁹
   na jeden příkaz. Pro hladkou dráhu připustit každý počáteční stav.
4. Energie v kBT. Jednotka původní matice je 18, střed mezery 8 před
   přepočtem. Posun hladin přijímače je 96(u−½), jejich vlastní
   odchylky jsou nejvýš 1. Intenzita každého přechodu z kopce mezi
   dvěma soustavami je jedna za jednotku difuzního času. Opačný směr
   je tepelně potlačen. Neodvozovat rychlost ze samotné geometrie.
5. Zatížit pohyb [tvarem jamky z pokusu 14](../14-state-geometry/TVAR.md).
   Při nejmenším správném tahu odstartovat na chybném dorazu. Zkusit
   vyloučit včasný přechod i tehdy, když už jsou částice správně rozdělené.
   Prověřit také chybu protisíly a omezenou rychlost výměny.

Nehodnotíme rychlost vůči procesoru. Nejde o měření. Kontroly mají
odhalit chybu odvození a nenahrazují důkaz přes všechny vstupy.
