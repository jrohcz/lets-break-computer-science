# Kolik bitů stojí čas?

**Pokus 13 · 15. prosince 2026**  
[Otevřít českou ukázku](kalendar.html) · [Číselné výsledky](results.csv) · [Technická zpráva a návod](README.md)

Co z konstrukce počítače se znovu objeví, když předepíšeme pouze chování zařízení? Zkusil jsem malý kalendář. U něj lze projít úplně všechny situace a u některých otázek dokonce vyloučit všechna lepší řešení.

## Zařízení zná jedinou odpověď

„Je teď obsazeno?“ Osm políček se opakuje dokola. Začínají prázdná. Zvenčí můžeš posunout čas o jeden krok nebo přepnout obsazenost kteréhokoli políčka počítaného od této chvíle. Třeba „za tři kroky“. Libovolné příkazy smíš střídat donekonečna. Stroj nedostává číslo aktuálního políčka. Zdroj časových impulzů je mimo něj.

Je to výsek chování kalendáře. Chybí jména, datum, rozhraní i uchování při výpadku. Díky tomu přesně víme, co porovnáváme.

## Kde se vezme osm bitů

Každý rozvrh umíš vytvořit úpravami. Stačí si přečíst odpověď teď a po každém z dalších sedmi posunů. Znáš celý rozvrh. Dva různé rozvrhy se proto nikdy nesmějí slít do jednoho vnitřního stavu. Je jich 256. Sedm bitů rozliší jen 128 možností. Osm stačí, pokud při posunu přetočíme celý rozvrh o jednu pozici.

## Co když se může změnit jen jeden bit?

Přidej jediné pravidlo. Mezi dvěma po sobě jdoucími ustálenými stavy se smí změnit nejvýš jedna vnitřní binární paměťová buňka. Počítáme i skrytou paměť. Necháváme úplnou volnost v tom, co který bit znamená, i kolika různými způsoby si zařízení může uložit stejný rozvrh.

V prázdném rozvrhu obsaď pozice 2 a 3 a posuň čas dvakrát. Obsazené jsou teď pozice 0 a 1. Stojíš uprostřed konkrétní historie stroje. Spočítej, kam až musí sahat jeho sousedství.

| Který rozvrh vezmeš | Kolik různých výsledků získáš |
|---|---:|
| Teď změníš dvě různá políčka | 28 |
| O krok dřív změníš jedno políčko | 8 |
| O krok později změníš jedno políčko | 8 |
| Podíváš se o dva kroky zpátky nebo dopředu | 2 |
| **Celkem** | **46** |

Cesta zpět je jen způsob počítání vzdálenosti. Známe skutečný předchozí stav. Mohli jsme z něj pokračovat jiným příkazem. Zařízení nepotřebuje umět vracet čas.

Žádné dva výsledky se neslijí. Po jedné úpravě je počet obsazených políček lichý. Rozvrhy o krok dřív a o krok později se liší ve čtyřech políčkách, takže jedinou úpravou z každé strany nelze dojít ke stejnému výsledku. Po dvou úpravách je počet sudý a rozdíl proti středu jsou dvě políčka. O dva časové kroky vedle je počet také sudý, ale rozdíl proti středu jsou čtyři políčka. Poslední dva rozvrhy se navzájem liší.

Každý z obou kroků na těchto cestách musí změnit právě jeden bit, protože změní budoucí odpovědi. Dvakrát přepnout stejný bit by nás vrátilo do výchozího stavu. Všechny výsledky tedy leží přesně dvě změny od středu.

**Deset bitů nabízí jen 45 různých dvojic. Potřebujeme jich 46.** Tím padá každý desetibitový návrh. A jedenáct opravdu stačí. Rozvrh necháme na místě a třemi bity označíme, odkud číst. Z 5 040 očíslování s nulou na začátku splní požadavek přesně 12. Jedním je cyklický Grayův kód. Při zcela plném nebo prázdném rozvrhu může ukazatel stát.

Tenhle důkaz vynucuje tři bity navíc. Neříká, že každý návrh musí mít zvláštní počítadlo. Neplatí automaticky pro analogové stavy, jiné abecedy nebo zařízení, které dostává polohu času zvenčí.

## Co když zrušíme omezení pro úpravy?

Pak zase stačí osm bitů. Rozvrhy lze seskupit podle toho, jak se opakují při posouvání času. Každý takový cyklus dostane skupinu značek. I při návratu na začátek cyklu se změní jediný bit. Jen plná a prázdná agenda zůstanou beze změny. To dává 254 změn přes 256 rozvrhů, místo 1 024 při běžném posuvu. Lepší výsledek pro posun není možný.

Problém se přestěhoval do úprav. Hledání zlepšilo průměr z 4,012 na 2,617 změny při úpravě. Obvod po syntéze pořád potřeboval 1 813 čtyřvstupových logických tabulek. Obyčejný posuv jich měl 16. Tahle čísla platí pro konkrétní realizace. Pro počet tabulek nemáme důkaz minima.

## Co z toho plyne pro větší otázku

Ukazatel času můžeme odstranit. Když začneme omezovat změny paměti, přebytečná kapacita najednou dostane měřitelný účel. O tom, co je zbytečné, rozhoduje i to, kterou fyzickou operaci považujeme za drahou.

Na návrhu se podílela AI. Použili jsme cílené hledání a známé matematické postupy. Experiment neměří schopnost AI bez předchozích znalostí znovu objevit informatiku. Závěr o využití kapacity datacenter z něj udělat nelze.

**Kontrola.** Všech šest zapojení po syntéze prošlo kontrolou 110 592 kombinací paměti a vstupních vodičů. Zopakoval jsem syntézu i všech 18 rozmístění a propojení pro FPGA v čisté složce. Data se shodují po bajtech. Spotřebu na fyzickém čipu jsem neměřil. Při stejném zastoupení devíti příkazů měl nejjednodušší posuv v použitém modelu v průměru 6,57 změny výstupů paměti a logiky na příkaz. Jedenáctibitový návrh s pauzou měl 7,70. Nezapočítáváme přechodné zákmity, rozvody hodin ani různé kapacity vodičů.

Samotný důkaz lze přepočítat příkazem `python3 proof.py`. Kompletní kontrola přiložených výsledků běží přes `bash run.sh` bez připojení k internetu. Ukázku stačí otevřít v prohlížeči.
