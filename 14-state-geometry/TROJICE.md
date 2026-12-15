# Přesně deset přímek o nejvýše třech polohách

**Devět nestačí ani s úplně neomezenou skrytou historií uvnitř těchto drah.** Neurčujeme, kde má být čas, jak se poznají schůzky, zda mají vlastní souřadnice ani kolika vnitřními polohami se smí jeden rozvrh vyjádřit. Přípustný je jediný sousední pohyb. Horní mez deset dává osm krátkých přímek a oběh po kraji čtverce 3 × 3. Zde vyřešíme i případ, na který [dřívější důkaz s pevnými značkami](KRATKE.md) nedosáhl.

Důkaz je kombinací ručního zmenšení a konečného ověření nesplnitelnosti šesti soustav. Je možné ho přehrát bez vyhledávacího programu. Přiložený kód v [ternary.py](ternary.py) generuje **jen nutné podmínky**. Dostaneme-li spor i po úlevách pro soupeře, je původní problém vyloučen.

## 1. Hrany, rohy a výřezy

Jakékoli menší uspořádání můžeme vložit do devíti přímek s polohami 0, 1, 2. Na jedné ose se lze přesouvat z 0 do 1 nebo z 1 do 2 a zpátky. Označme k počet souřadnic v poloze 1. Bod sousedí s 9 + k dalšími body. **Roh** má k = 0, střed hrany k = 1, střed čtverce k = 2.

Vezmeme všechny polohy dosažitelné z počátku. Na konstantním rozvrhu, tedy prázdném a plném, můžeme nahradit posun času stáním. Každé dosažitelné poloze přísluší jeden rozvrh x, protože dvě různé budoucnosti postupné dotazy rozliší. Opačný směr jednoznačný být nemusí. V případě více možností si pro každý požadovaný výsledek zvolíme jedno fyzické pokračování.

Osm změn označme Eⱼx, j = 0 až 7, a otočení T. Množinu předepsaných odlišných cílů N(x) tvoří osm úprav, navíc Tx pro nekonstantní x. Při úpravě se mění počet obsazených míst, při otočení se zachovává.

- Nekonstantní bod vynechá ze všech svých sousedů nejvýše k. V rohu tedy využívá každého.
- Konstantní může vynechat nejvýše k + 1.
- Když si ze soustavy vyřízneme jakoukoli část, musí tatáž mez platit i pro počet vynechaných sousedů **uvnitř** výřezu. Každého vnějšího souseda tak dovolujeme prohlásit za užitečného, aniž bychom ověřili jeho existenci, význam či slučitelnost s dalšími požadavky.

Zbývá zjistit, co se může objevit v rohu. Kolem zvoleného rohu můžeme osy obrátit a přejmenovat. Časová místa můžeme přetočit a obsazenost všech míst současně obrátit. Jde o symetrie místních podmínek. Přetočení jen přejmenuje požadavky na úpravy. Výřez nemá předepsanou počáteční polohu. Obě konstanty mají stejná pravidla. Ze všech 256 rozvrhů zbývá 20 typů. Pro seznamy níže používáme číslo Σ 2ʲ přes obsazená j a nejmenšího zástupce typu. Číslo je jméno pro kontrolu případu.

## 2. Co vynutí dva kroky času

Předpokládejme dosažitelný roh A s rozvrhem x takovým, že T²x ≠ x. Označme D(x) množinu míst, v nichž se x a T²x liší. Její velikost je sudá.

Prvním časovým krokem dojdeme do středu hrany B s rozvrhem Tx. B nemůže použít A. Nemá tam ani úpravu, ani další čas. Ze svých deseti sousedů proto využije **všech devět ostatních**. Druhý časový krok nemůže pokračovat toutéž osou k protějšímu rohu. Takový roh s T²x by musel použít B, ale ani to nejde. Druhý posun tedy odbočí a skončí ve středu čtverce Z.

Ostatních osm os z A pojmenujme podle osmi úprav, které po nich vedou. Střed hrany z A po ose j je Cⱼ a jeho rozvrh je Eⱼx. Nechť druhý krok času zabočí právě po ose j. Body B a Cⱼ mají společné sousedy A a Z. Pro každou jinou osu k označme střed čtverce časové osy a osy k jako Fₖ.

### Kdy třetí směr známe bez hádání

Předpokládejme, že T²x **není** jednou úpravou Eⱼx. To platí vždy pro |D(x)| ≥ 4. Pro |D(x)| = 2 to platí přesně při j mimo D(x).

1. Cⱼ má periodu delší než dva. Kdyby ji neměl, rozvrhy x a T²x by se lišily nanejvýš v j a jeho otočení o dva kroky. Tím by se porušil předpoklad.
2. Cⱼ nemůže použít Z. Úpravu vylučuje předpoklad, posun času sudost počtu obsazených míst. Proto musí použít všech ostatních devět sousedů. Čas z Cⱼ nemůže jít ani do A, ani do protějšího rohu, protože protější roh by ho nemohl použít zpět. Zbývá střed čtverce os j a k pro nějaké k odlišné od j. Nese TEⱼx.
3. Cₖ tento střed čtverce nemůže použít. Sudost nesedí pro úpravu a TEₖx je odlišné od TEⱼx. Pokud Cₖ není konstantní, musí tedy použít všech zbývajících devět sousedů včetně Fₖ. Z B do Fₖ vede úprava, neboť jediný časový pohyb vedl do Z. Z Cₖ do Fₖ musí vést čas, protože rozvrh v Fₖ má stejnou sudost jako Eₖx. Tedy Fₖ nese TEₖx. Při konstantním Eₖx tento poslední závěr nepoužijeme.

Tak jsme určili malý prostor tří os s několika již vynucenými vztahy. Nic neříkáme o ostatních osách. Jestliže tři nestačí ke sporu, můžeme přidat kteroukoliv čtvrtou osu. V A jsou totiž zastoupeny všechny jednotlivé úpravy.

## 3. Šest konečných vyloučení

Každá řádka závisí jen na předchozích. Pro jednotlivé podmínky „zvolený krok“ v zápisu používáme pouze kroky vynucené předchozí úvahou. Nezavádíme požadavek na návrat do téže fyzické polohy při zpětné úpravě.

| Řádek | Poloh ve výřezu | Případů | Zkoušená možnost |
|---|---:|---:|---|
| wide3 | 27 | 832 | Roh s alespoň čtyřmi rozdíly, všechny trojice x,j,k kromě následujících osmi |
| wide4 | 81 | 8 | Zbylých osm trojic po přidání jedné další úpravy |
| narrow3 | 27 | 125 | Dva rozdíly, odbočení j mimo D(x), kromě následující trojice |
| narrow4 | 81 | 1 | Zbývající (1,4,0) s přidáním úpravy 2 |
| pair | 135 | 2 | Roh typu 5 a odbočení do jednoho ze dvou dovolených směrů |
| last | 135 | 5 | Dvě odbočení pro typ 1, dvě pro typ 21 a případ periody dva |

Pro první dvě řádky je 15 typů x, u každého 8 možných j a 7 možných k. Zbylých osm trojic (x,j,k) s přidanou úpravou l je následujících.

    (3,6,1) → 0      (3,7,0) → 1       (9,1,0) → 2       (9,6,3) → 0
    (17,0,6) → 1     (17,2,0) → 1      (17,4,2) → 1      (17,6,4) → 0

Po prvním vyloučení proto smíme u všech rohů druhé řádky ponechat jen typy 3, 9, 17 a všechny s nejvýše dvěma rozdíly. Po druhém zbude 52 rozvrhů pěti typů **0, 1, 5, 21, 85**. Při dvou rozdílech jsou to tři typy x a šest možností odbočit mimo D(x). Po zvolení k je to 3 × 6 × 7 = 126 případů. Vyloučením třetí a čtvrté řádky tedy dokážeme také následující pravidlo.

**Kdekoli v celé soustavě z nekonstantního rohu s T²x ≠ x musí druhý časový krok zabočit do osy označené jednou ze dvou úprav z D(x).**

### Jak spojit sedm výřezů

První časová osa a odbočení j určují plochu 3 × 3. Nechme vedle této plochy současně existovat všech sedm možností, kterou další osu přibereme. Výřezy se musejí shodnout na společné ploše. Každý přidá 18 dalších poloh. Celkem jich tedy je 9 + 7 × 18 = 135. V každém bodě společné plochy už vidíme všechny fyzické sousedy. Na ostatních bodech dál ponecháváme maximální úlevu.

Pro případ periody dva, tedy zástupce 85, může druhý krok jít zpět. Zde jako osu vedle časové vezmeme osu úpravy 0 a **druhý krok vůbec nepředepisujeme**. V páté řádce se vyloučí obě možnosti u typu 5. V poslední lze pak ve všech rozích ponechat jen typy 0, 1, 21 a 85.

Po obou vyloučeních by už mohly být v rozích pouze konstanty.

## 4. Proč ani samotné konstanty v rozích nestačí

Každý nekonstantní střed hrany musí použít alespoň jeden roh. Má jen osm sousedních středů čtverců. Při konstantách v rozích tak může mít jen **jedinou odchylku** od prázdného nebo plného rozvrhu. Zpět do konstanty lze provést jedinou úpravu. Proto musí použít všech osm sousedních středů čtverců. Je-li střed hrany sám konstantní, musí rovněž použít všech osm, neboť žádná jeho úprava do konstanty nevede.

Musí existovat aspoň jeden dosažitelný střed hrany. Kdyby nebyl dosažen ani roh, zvolíme bod s minimálním k. Z něj lze při zachování minimality odejít nejvýše 9−k směry, protože z prostřední polohy každé osy se vždy jen sníží k. Osm úprav vyžaduje k ≤ 1. Kdyby byl dosažen roh, každá jeho úprava vede do středu hrany.

Od středu hrany s jedinou odchylkou pokračujme časem. Z konstantního středu hrany stačí udělat jednu úpravu. Oběma způsoby získáme **střed čtverce s jedinou odchylkou y**. Musí odtud vést alespoň dvě různá pokračování ke středům hran, protože do vyššího k má jen sedm možností. Mezi konstantami a jedinými odchylkami jsou jedinými možnými výsledky návrat ke konstantě a Ty. Některý střed hrany tedy musí nést Ty. Ten nutně použije všechny své sousední středy čtverců včetně původního y. Jenže odchylka putuje s periodou osm a úprava ji nemůže přesunout. Z Ty se tudíž k y jedním pohybem nedostaneme. **Spor.**

## 5. Jak přezkoumat strojovou část

Pro každý bod výřezu se ptáme, zda je použit. Osm značek popisuje jen jeho pozorovatelnou budoucnost. Pro každou orientovanou hranu zavedeme otázku, zda byla vybrána pro pokračování, a kterou z devíti operací má představovat.

- Vybraná hrana vyžaduje použité konce a předepsaný rozdíl značek nebo otočení. Posun na konstantě se nezadává. Z jednoho bodu nelze vybrat stejný příkaz pro dva směry. Pokud je stejná hrana vybrána také zpět, musí jít o tutéž úpravu nebo o čas v obou směrech.
- V každé skupině k + 1 sousedů nekonstantního bodu musí být aspoň jeden vybrán. Na konstantě použijeme k + 2. To přesně vyjadřuje omezení počtu vynechaných sousedů bez předpokladu, že známe směry mimo výřez.
- Ve větších výřezech výpočet urychlují redundantní důsledky. Aktivní nekonstantní střed hrany musí dosáhnout alespoň jednoho přípustného rohu. Pokud mezi jeho cíli existuje jediný takový rozvrh, musí použít všechny sousední středy čtverců. Pravidlo odbočení z části 3 se použije pouze tam, kde všechny příslušné body výřez obsahuje. Na úplně obklopeném místě požadujeme všechny příkazy výslovně.

Každý řádek odpovídá jedné formuli. Musí být vybrán alespoň jeden ze zkoušených případů. Volba případu vynutí popsané podmínky. Pokud by existovalo skutečné řešení, jeho omezení na příslušný výřez po přejmenování os by splnilo všechny výroky aspoň v jedné odpovídající formuli. Proto stačí pro každou odvodit spor.

[Ověřovač](rup.cpp) je oddělený od vyhledávání. Každý doplněný výrok kontroluje sporem po předpokladu jeho negace a opakovaném dosazení jednoznačných zbývajících hodnot. Poslední výrok je prázdný. Přehrání přímo od posledního výroku bez předchozích kroků musí jako záporná kontrola selhat. [Výsledky](results/ternary.csv) obsahují počty i otisky vstupů a odvození.

```bash
python3 ternary.py
python3 ternary.py --search
```

První příkaz potřebuje standardní Python a překladač C++17. Druhý volitelně zopakuje také hledání Glucose 4 v python-sat. Tato část se vztahuje pouze na omezení počtu poloh na tři. U delších přímek jsou dvě nebo více různých vnitřních poloh a pohyb mezi nimi může zachovat k. Tím se rozbije základ poslední části důkazu.
