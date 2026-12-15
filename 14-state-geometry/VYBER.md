# Dvě role jedné polohy

Představ si, že najdeme datacentrum, aniž bychom věděli, k čemu jsou jednotlivé součástky. Vidíme cesty, po kterých se dá přesouvat náboj nebo světlo. Umíme zjistit, co se stane, když některou cestu pootočíme. Dokáže poloha, která drží čas, současně doručit dotaz ke správné události?

V [první části](MODEL.md) každou operaci provázelo dvojí pozorování celé sestavy. Kalendář navenek vydává jedinou odpověď. V této části dáváme **všem** přístup jen k potřebné části. Měníme způsob obsluhy a znovu počítáme logiku i finance. Jde o dodatečnou zkoušku po prvním měření, která nebyla plánována v PLAN.md.

## Místo výpočtu součtu zaměření signálu

Osm pevných přijímačů leží kolem dokola. Kolem téže osy se natáčí jediná pevně spojená soustava s osmi vstupy. Vstup j způsobí, že signál vyjde v jejím vlastním směru j · 45°. Při pootočení o p · 45° dopadne do pevné výseče (p + j) modulo osm. Jde o složení dvou otočení. Samotné p nikdo nemusí zjišťovat. Čtení přítomnosti používá vždy vstup 0. Uvnitř soustavy předpokládáme pevné vzájemné úhly. Přidaná setrvačnost, tření a ztráty nejsou vlastností bezhmotného ukazatele.

Jednou možnou představou je osm soustředných vstupních prstenců se sběrači na rotující části, z nichž každý má vlastní pevný výstupní směr. Alternativou je optický přenos. Model stanovuje účinek rozvaděče včetně šumu a ceny. Technologii sběračů, mechanismus vazby, přeslechy a toleranci výroby musí ověřit prototyp. Směr nezískáváme z vynechaného vnějšího čítače.

**Sektor** používá osm pevných značek a jednu natočenou část. **Sektor4** sdružuje značky do čtyř prvků se čtyřmi polohami. Každý pár sousedních přijímačů patří jednomu prvku. Výběr ze dvou členů páru závisí na zasaženém přijímači. Oproti tomu **Rotor** a **Mix** mají stejnou geometrii, ale z úhlu vyhodnotí čtyři prahové vztahy a místo zvolí elektronicky. Srovnáváme i ostatní řešení se samostatnou částí pro čas včetně B11. Sdílený Reliéf posuzujeme v první části, jeho pohyb závisí na celé poloze na ploše.

## Jak obsloužit příkaz

1. U úpravy vybereme fyzický cíl podle současného začátku a požadovaného posunu. Pozorujeme jedinou značku nebo jeden pár a určíme polaritu. U časového kroku osmiúhlová část prostě postoupí ve stále stejném směru. Ostatní uspořádání musí předem pozorovat polohu časové části.
2. Zachytíme povolený směr a provedeme jeden pohyb. Neplatný měřený vzor včetně žádného nebo více současných zásahů pohyb zablokuje. Nepoužité kanály smějí vrátit cokoli. Rozhodnutí se během pohonu nemění.
3. Po ustálení zjistíme aktuální obsazenost výběrem s posunem nula. Mezivýsledky se mezi požadavky nenesou. Technické přepínání při obsluze účtujeme, stejně jako v první části.

**Cena za omezení pozorování** je ztráta možnosti zdarma rozpoznat zcela prázdný nebo plný rozvrh. Čas posuneme vždy, odpovědi se nezmění. Průměr stoupne z 254/256 na jeden pohyb při časovém kroku a z 1 151/1 152 na jeden pohyb přes devět stejně častých příkazů. Všechna okolní zapojení v tomto srovnání poskytují stejnou službu a dodržují limit jednoho sousedního pohybu. Liší se od základního běhu. Výsledky obou způsobů obsluhy nelze libovolně křížit.

## Účet pozorování a logiky

Okno 260 kBT je stále rezervováno pro celou sestavu, stejným dílem podle čtverce požadovaných poloměrů jako v první části. Šetříme proud vypnutím nepotřebných cest. Uvolněnou amplitudu nepřeléváme navíc do vybraného snímače. Za vypnutý a klidný kanál nepředpokládáme dynamický odběr. Cena jeho existence zůstává viditelná v počtu instalovaných prahů a výběrových výstupech.

Průměrně jsou potřeba 1 + 8/9 pozorování značky nebo páru. Časovou část pozorujeme dvakrát, kromě čistého pohybu osmiúhlového ukazatele, který nepotřebuje znát výchozí polohu. U něj tedy stačí 1 + 8/9 pozorování v průměru přes všechny příkazy. Například B11 potřebuje 2 · 3 + 17/9 = 7,889 odečtených složek a stejně tolik prahových rozhodnutí. Má pořád jedenáct instalovaných prahů.

Riziko počítáme pro záměnu potřebného místa nebo chybné přečtení jedné jeho fyzické polohy. Každé chybné zaměření započítáme i při stejné obsazenosti obou míst. Chybný posun, přeskočení a ztráta v klidu se týkají i nadále **celé** sestavy. Mez 10⁻⁹ platí pro každou ze tří tříd odděleně. Předpokládáme strobování po ustálení, bezchybný příkaz a současně nejvýše jeden bodový signál. Pozorování vnějšího světa může udělat chybu i při správně fungujícím digitálním odmítnutí.

Používáme [výchozí ceník](MODEL.md) a navíc 1 000 kBT za povolovací výstup, 4 000 kBT za celkové časování dvou stupňů výběru a 2 500 kBT za každé vyslání směrovaného signálu. Rozpad je v [local_bill.csv](results/local_bill.csv) a [local_prices.json](results/local_prices.json). Činnost logiky při místním výběru účtujeme i při rozběhu, návratu snímačů k nule, přepnutí z úpravy na výstup a na další nezávislý požadavek. Každý ustálený výstup je vážen skutečným počtem připojených vstupů a výstupů v mapovaném zapojení. Tento způsob obsluhy má jiný časový průběh než plné čtení. Rozložení náboje, průběžné kmity a cena zdrojů jsou neznámé.

| Návrh | Instalované prahy | LUT4 | Obsazené LC | Mez šumu η pro čtení | Celkem v tis. kBT |
|---|---:|---:|---:|---:|---:|
| B11 | 11 | 47 | 49 | 1,01084 | 190,43 |
| P3 | 12 | 49 | 51 | 0,84607 | 184,96 |
| P4 | 12 | 51 | 53 | 0,79768 | nesplní |
| P8 | 16 | 77 | 79 | 0,44438 | nesplní |
| C4 | 11 | 40 | 42 | 1,06215 | 192,91 |
| C8 | 20 | 57 | 59 | 0,60651 | nesplní |
| Mix | 12 | 42 | 44 | 0,92443 | 181,53 |
| Rotor | 12 | 47 | 49 | 0,89780 | **180,41** |
| Sektor | 16 | 60 | 65 | 0,89780 | 255,02 |
| Sektor4 | 16 | 49 | 55 | 0,92443 | 245,32 |

Použité podmínky jsou η = 0,8, λ = 0, pevná doba měření, přesná orientace i délka pulzu, průchod beze ztrát, shodné tření a plný odběr všech osmi přijímačů. Nejlevnější je Rotor o 5,26 % před B11. Při η = 1 vede B11. Jeho limit se při výběrovém čtení skutečně zvýšil. Přesná pořadí při spojité změně šumu jsou v [hranicích](results/frontiers.csv).

## Podmínka vítězství natočené soustavy

Vnější signál chápeme jako bod v rovině se stejnou směrodatnou odchylkou v obou směrech jako u elektronického zaměření fáze. Špičková amplituda je stejná, násobená odmocninou z energetické prostupnosti. Uvnitř jednoho průchodu uvažujeme stejnou tepelnou výchylku úhlu jako v první části. Po obou stranách výseče můžeme vyříznout nepoužitelný okraj g. Zásah mimo zbývající úhel ±(22,5° − g) je chyba. Uvádíme konzervativní součet obou chvostů, po započtení pohybu uvnitř minima. Tření násobíme zvlášť a s ním zvyšujeme sílu i práci nutnou k dodržení doby kroku. Případný příznivý účinek na klidové úniky nezapočítáváme.

Označme ρ podíl energie jednoho nezasaženého přijímače vůči aktivnímu při dotazu. Nejde o korelaci detektoru z jiné zkoušky. Při jednom zásahu se cena snímání a prahů násobí 1 + 7ρ. V osmi přijímačích jsou započítány přijímací cesty i rozhodnutí. Zbytek ceny zůstává. Získáme při výše uvedeném pracovním bodu

    Sektor4 = 152 765,54 + 92 555,56 ρ   [kBT na příkaz]
    Rotor   = 180 412,64                  [kBT na příkaz]

Sektor4 je levnější než nejlepší elektronický výběr právě při **ρ < 0,298708**. Při ideálním probouzení má náskok 15,32 %, při plném odběru všech osmi prohrává o 35,98 %. Hranice proti výběrovému B11 je ρ < 0,406937. Neznámá dodatečná cena rozdílu přístrojů Δ v kBT odečte od hranice přesně Δ / 92 555,56. Vyšší cena řízení nebo stálého příkonu tedy může vymazat i výhodu dokonale spících přijímačů.

**Druhý pokus o vyvrácení.** Samostatně vyřadí Sektor4 v tomto režimu chyba natočení nad 3,53646°, mrtvý okraj nad 3,17907° na každé straně nebo prostupnost pod 72,743 %. Nepoužívej tyto tři meze současně. Při prostupnosti 90 %, mrtvém okraji 1° a dvojnásobném tření činí horní odhad rizika 1,084 × 10⁻¹⁰. S 80 %, 2° a čtyřnásobkem tření je to 5,237 × 10⁻⁹. Druhý případ nesplní zadání ani při nulové ceně nečinných přijímačů. Viz [local_limits.csv](results/local_limits.csv), [local_contact.csv](results/local_contact.csv), [local_cross.csv](results/local_cross.csv) a [local_direct.csv](results/local_direct.csv).

## Ověření a co by rozhodlo v laboratoři

Mapovaná elektronika druhého pokusu prošla 40 501 248 surovými kombinacemi. Dalších 479 232 případů ověřuje prostor skutečných stavů a devítici příkazů včetně pohybu na konstantních rozvrzích. Záměrně poškozený výběr, vodič zdroje a odmítnutí musí v kontrole selhat. [Logika](results/local_logic.csv), [generátor](local_read.py), [nezávislá kontrola](check_local.py), [fyzikální výpočet](local_cost.py).

U skutečného vzorku potřebujeme změřit spotřebu nezasažených přijímačů, úhlovou odezvu a přeslechy při všech 64 kombinacích natočení a vstupu. Dále potřebujeme energii samotné vazby, rušení natočení měřením, tření a úspěšnost sousedního kroku pod zátěží. U obou soupeřů je nutné měřit na stejném napájecím rozhraní včetně napájení mezi požadavky. Pro představu při nulovém počtu chyb v nezávislých Bernoulliho pokusech potřebujeme k jednostranné 95% horní mezi 10⁻⁹ alespoň 2 995 732 273 pokusů v dané podmínce. Dvě desítky dobře vypadajících průběhů to nemohou nahradit.
