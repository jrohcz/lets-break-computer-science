# Kolik musí vědět ten, kdo mění stav

Jedna změna může vyžadovat mnoho přečtení. Rozlišme příkaz „nastav na 28“ a událost „změň o masku 28“. U obou musí po ustálení následovat správné odpovědi na všech 2 044 otázek. Liší se tím, jaké údaje poskytuje okolí.

## Rozhraní, jehož cenu počítáme

Máme konečný soubor S všech dosažitelných ustálených binárních zápisů. Uvnitř může být libovolné množství nadbytečné informace. Každý zápis má jednu ze 64 barev, tedy jednu ze 64 pozorovatelných budoucností. Různost barev dokládá [měření 20](../20-sest-bitu-minulosti/results/sky.jsonl).

Řadič dostane cíl a případný údaj z čidla. Čidlo čte pouze starý stav a slouží společně pro všechny cíle. Přechod může ponechat stav, převrátit jeden určený bit nebo předepsat jednomu určenému bitu pevnou hodnotu. Určení bitu a operace může využít pouze cíl a údaj z čidla. Předepsání stejné hodnoty neznamená fyzickou změnu. Tím připouštíme i operaci, při níž se dva zápisy sloučí.

Bez dalšího čtení cílová volba nefunguje. Dokážeme i přesnou cenu pro dva druhy čtení. Omezení na jednu operaci je důležité. Model nepočítá teplo ani celkový počet přepnutí hradel uvnitř čidla.

## Libovolná funkce jako čidlo potřebuje aspoň 64 výsledků

Nechť C je největší skupina zápisů se stejnou hodnotou čidla. Označme S_y všechny zápisy cílové barvy y a C_y jejich část v C. Pro pevné y provede řadič nad celým C stejnou operaci.

Pokud pouze převrací bit nebo ponechává zápis, je operace prostá. Pokud předepisuje hodnotu, může dvojici sloučit, ale jeden její člen už tuto hodnotu měl, takže zůstal nezměněn a musí být barvy y. Dvě různá sloučení využijí dva různé členy C_y. Všechny výsledky musí ležet v S_y. Proto

$$|S_y|\ge |C|-|C_y|,\qquad |S|\ge63|C|.$$

To už vylučuje pětibitové čidlo. Pro úplnost vyloučíme i mezní případ přesně 63 různých výsledků.

Pak by všechny skupiny měly stejnou velikost a všude by musela platit rovnost. Pro každou barvu y by velikost C_y byla stejná v každé skupině, protože by se rovnala |C| − |S_y|. Každá barva je dosažitelná, takže se každá vyskytuje v každé skupině. Aby operace pro y dosáhla rovnosti, musela by předepsat hodnotu jednomu bitu a každý člen C_y by se musel skutečně sloučit s dalším členem C.

V takové skupině tedy musí existovat souřadnice, na níž mají právě členové C_y předepsanou hodnotu. Každá barva musí mít jinou takovou souřadnici, protože dvě opačné hodnoty stejného bitu by vyčerpaly celou skupinu a třetí barva by neměla místo. Zápisy různých barev se tak liší alespoň na dvou souřadnicích. To vylučuje potřebné sloučení změnou jediného bitu.

**Šedesát čtyři výsledků stačí.** Stačí číst šest parit popsaných v [konstrukci](README.md). Jejich společná hodnota je číslo současné budoucnosti. Od cíle jej odliší právě číslo souřadnice, kterou máme převrátit. Jde o šest výstupů se dvěma hodnotami. Každý v tomto zapojení čte 32 uložených bitů.

## Při přímém připojení ke stále stejným pozicím potřebujeme všech 63

Teď čidlo pouze přebírá hodnoty r pevně vybraných bitů, bez předchozího skládání. Uvažujme znovu libovolnou neprázdnou skupinu C se stejným pozorováním.

- Operace, která pozorování nechá stejné, zobrazuje celou skupinu dovnitř C a sloučí nejvýše dvojice. Její výsledek má alespoň |C|/2 různých zápisů. Uvnitř mohou být tedy cílem nejvýše dvě různé barvy.
- Operace opouštějící skupinu musí převrátit jednu z r viditelných souřadnic. Pro danou souřadnici je výsledný zápis z každého stavu jednoznačný. Máme nejvýše r dalších cílových barev.

Nutně r ≥ 62. Kdyby r = 62, z každé skupiny by bylo třeba dosáhnout uvnitř přesně dvou barev, obou na polovině zápisů. Zbývajících 62 cílů by vyžadovalo všechny viditelné souřadnice. Vyberme jednu z nich. Převrácení je prosté a musí poslat celou skupinu C do jediné barvy sousední skupiny D. Proto |C| ≤ |D|/2. Stejnou souřadnici však musí využívat i D, odkud vede zpět do C. Tím bychom dostali |D| ≤ |C|/2, což je spor. Stačí r = 63 díky přímému zapojení.

Výsledek platí i při přidání libovolného počtu dalších skrytých bitů. Předpokládá společný pevný výběr čtených pozic. Jiný druh snímání či několik po sobě jdoucích operací by vyžadovaly jiné meze.

## Když čidlem smějí být jen skutečné odpovědi

Jestliže se před každou změnou smíme zeptat pouze na odpovědi téže historie, dva zápisy stejné barvy poskytnou totožné pozorování. První důkaz vyžaduje minimálně 64 rozlišených pozorování. Musíme tedy poznat barvu přesně. [Osm pevných otázek nebo šest postupně vybíraných](../20-sest-bitu-minulosti/results/decision_tree.json) stačí a méně nelze. Jde o počet dotazů v nejhorším případě. Výchozí stav mezi čteními zůstává stejný. Nepřičítáme hypotetickému čidlu další paměť mezi událostmi.

## Co když změnu nese sama událost

Při příkazu s relativní maskou d má být nová barva rovna staré barvě XOR d. Událost d = 0 nechá stav stát. Pro d od 1 do 63 převrátíme přímo souřadnici d bez jediného čtení staré barvy. Předání relativní masky od někoho, kdo zná právě jen cílovou barvu, by ovšem vyžadovalo zjistit rozdíl jinde. Úspora vzniká tam, kde relativní změna opravdu je tím, co se stalo.

Tento rozdíl běží i ve výsledném obvodu. Stejná paměť a čtečka mají dva různé zdroje řídicího signálu. Na základě měření samotných se výkon obecného čidla dokázat nedá, proto jsou zde uvedeny samostatné důkazy.
