# 20 · Kolik z minulosti musí přežít přepnutí vah

Plán před prvními výpočty E20. Má lokální SHA-256 bez externího časového razítka. Výchozí zdroj je experiment 17 v jrohcz/physics-to-silicon, commit 90fcd1bd4a344475f033e7d5e414ba033961b184. Při převzetí Lenovo potvrdilo původní model 0x2a9820a4 a velikost sloupce 2 311 040 B.

## Fyzická reprezentace

Kód 17 vytváří 63 variant prvního modelu podle veřejného pravidla. V políčkách Wq na určitých pozicích provádí samoinverzní záměnu indexu, dvanáct škál násobí konstantou konkrétní varianty. Místo 64 rozbalených sloupců ponechat jeden měnitelný. Při přechodu obnovit záměny starého ID, provést záměny nového ID a škály vždy přepočítat z dvanácti původních hodnot. Pro návrat na nulu použít původní hodnoty beze změny. Zaplatit jednu kopii původních škál a číslo právě aktivní varianty.

- H1. Každý z 4 096 přechodů ze zdrojového čísla na cílové vyrobí všech 2 311 040 B přesně jako samostatná cílová kopie. Porovnat na Macu i Lenovu. Pro algebraický krok dodat certifikát RUP a nezávislou kontrolu. Cílem je také spustit obraz bez alokace banky.
- H2. Přepnutí změnou vah bude na M92p rychlejší než fyzické kopírování sloupce. Zahrnout souvislé série přepínání a reálný výpočet. Pro 64 generovaných ID porovnat tři možnosti při stejných vahách, vstupu a stejných pořadích variant. Přímý ukazatel do banky, kopie při změně ID a přepis rozdílů na místě. Délka setrvání 1, 2, 4, 8, 16, 32, 64. Krok mezi variantami 7 modulo 64, stejná počáteční varianta pro celý párový pokus. Alespoň sedm opakování, promíchané pořadí po zahřívacím kole. Uvést i případné prohry proti přímému čtení, RAPL celého pouzdra, samostatně cenu obnovy a členění paměti. Zrychlení celého generování vůči čtení z banky není podmínkou. Žádné tvrzení o 64 samostatně trénovaných modelech.

## Co musí přežít v historii

- Známe pevný text z E19 odpovídající prvním 19 ID souboru 1-mac.e18 od BOS po slovo box, bez tečky. Necháme jej uložit do K a V pod jednou ze 64 variant s. Vždy přepneme na základní 0. Uživatel teprve poté zvolí jediné ID q ze 4 až 2 047. Odpovědí je jediné další ID s nejvyšším skóre. Každá otázka začíná se stejnou minulostí dané varianty. Volba s ani stav K,V se nepřenášejí bočním kanálem. Měříme pouze bitovou cenu zprávy při veřejném modelu, textu a pravidlech.
- H3. Alespoň 33 různých řádků odpovědí si i při stejném textu a současném modelu vyžádá celých šest bitů původního čísla s. Minimum pro pevnou délku je horní celá část dvojkového logaritmu počtu tříd. I záporný výsledek má hodnotu. Určit přesný počet tříd a pro srovnání také výsledek při jediné tečce a při šestnácti volbách z E19. Všech 130 816 odpovědí zkontrolovat proti Macu, vybraných 1 024 také na původním obrazu 17 před restartem.
- Vyhledat co nejmenší společnou sadu otázek rozlišující pozorovatelné třídy. Výsledek bez dolní meze uvést pouze jako horní mez. Určit počet legitimních rozlišení se skutečnými vstupními tokeny. Srovnat s přehráním celé minulosti pod aktuální nulovou variantou. Tím oddělit možnost zapomenout kopie vah od možnosti zapomenout jejich minulé použití.

Nezávislé výpočty na Macu používají referenční aritmetiku odvozenou z téhož zdroje, proto je nelze považovat za druhou nezávislou implementaci specifikace Transformeru. Výsledky pokrývají právě tento model, hardware a zadané případy.
