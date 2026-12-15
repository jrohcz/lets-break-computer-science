# Kolik prvků unese zadaná hmota

Změňme jen jednu věc. Jak velkou sílu umí prostředí vyvinout při vychýlení z jamky a jak rychle se při pohybu tato síla smí měnit? Délku dráhy, šum, čtení i pohon počítáme současně. Nejprve dáme všem jamkám sinusový profil. Pak [toto omezení odstraníme](TVAR.md). Výsledky se změní.

**Při původních mezích a sinusovém profilu je přesné minimum 11 přímek nebo 6 prvků při povolení kruhů.** Následující tabulka uvádí první přechody při zvyšování obou materiálových mezí společným činitelem κ. V prostředním sloupci menší počet ještě zaručeně nestačí. V posledním už máme ověřené řešení. Šířka nerozhodnutého pásma je 0,00001. Jde o hranici proveditelnosti v modelu. Energetickou cenu vyhodnotíme zvlášť.

| Sinusové jamky | Vyloučeno až do κ včetně | Dosaženo od κ včetně |
|---|---:|---:|
| Pět prvků na libovolných přímkách a kruzích | 1,00412 | 1,00413 |
| Deset nebo méně přímek | 1,25108 | 1,25109 |
| Devět nebo méně přímek | 1,33488 | horní strana neurčena |

Na přímkách tedy platí minimum 11 od κ = 1 do 1,25108 a přesně 10 od 1,25109 do 1,33488. Výsledek se týká i krátkých přímek s horní mezí 3, 4 nebo 8 poloh, pokud jsou dostupné také kratší prvky. Při povolení kruhů platí minimum 6 od κ = 1 do 1,00412 a přesně 5 od 1,00413 výš. Menší počet než pět vylučuje už [graf chování](PET.md).

## 1. Co se přesně porovnává

Částice se pohybují po nezávislých konečných přímkách nebo pravidelných kruzích. Jedna dráha má všude stejnou rozteč a. V jedné operaci přejde nejvýš jedna částice do sousední stabilní polohy. Připouštíme libovolný počet vnitřních podob stejné budoucnosti. Význam poloh se smí v čase měnit. Žádná další paměť mezi operacemi. Podrobnosti jsou v [zadání a důkazu](DUKAZ.md).

- Uvnitř jamky je bezrozměrná poloha u = vzdálenost od dna dělená a. Energie v kBT je V(u) = β sin²(πu), od −½ do +½, se souměrným rozdělením úměrným exp(−V). Konce přímky za poslední jamkou odrážejí. Rozdílné dráhy smějí mít různou rozteč i hloubku. Teplota je 300 K.
- Pišme x = (a/a₀)². Časová jednotka pro difuzi je t₀ = τx, kde τ = a₀²/D = 800 ns. U přímky s q polohami je váha w = (q−1)². U kruhu je w = (q/π)², protože jde o délku oblouku. Společný rozpočet Σ wx ≤ 11 odpovídá signálovému oknu Σ A²/2 ≤ 260. Průmět při čtení se řídí tětivou. Nesmí se zaměnit s délkou pohybu.
- Výška β ≤ 50. Kolik potřebujeme na připnutí, počítáme jako β[1 + (ℓ−1)/3], kde ℓ je počet sedel daného prvku. U přímky q−1, u kruhu q. Součet nejvýše 550. V [původním modelu](MODEL.md) tomu odpovídá λ = ⅓.
- V jednotkách kBT a a₀ jsou mez sklonu 50πκ a mez absolutní křivosti 100π²κ. Pro sinusový profil to vyžaduje současně **β ≤ 50κ√x a β ≤ 50κx**. U referenční B11 jsou obě nerovnosti při κ = 1 rovnostmi.
- Jedno pevné měření všech poloh má nezávislou normální chybu o směrodatné odchylce η = 0,70 na kartézskou složku. Jednotka je šum [společného kanálu](MODEL.md). Bez vychýlení úhlové reference. Volný pohyb po vypnutí krajiny trvá všem 1,12 ns, jednoznačná střední dráha je jedna rozteč. Síla vůči pohonu B11 na 1 ns je √x/1,12 ≤ 1. Cena pohybu zahrnuje i návrat bariér a účinnost 25 %.
- Selhání v klidu je první dosažení sedla během jedné sekundy. Selhání pohybu zahrnuje opuštění povolené dvojice jamek, zachycení ve špatné jamce i pozdní příchod ke dnu. U čtení se vyžaduje správná celá poloha. Každý ze tří mechanismů má nejprve vlastní mez 10⁻⁹ podle [předem sepsaného plánu](PLAN.md). Úplný příkaz vyžaduje dva odečty. Přísnější společný limit pro ně i oba další mechanismy je níže.

Přesné závěry patří modelu s dosaženou lokální tepelnou rovnováhou před čtením, udržováním i pohybem. Vlastní doba přípravy, cena rozhraní se světem, zbytkové chyby ovládání a neideální stěny vyžadují měření. Doba pulzu sama o sobě neurčuje rychlost zařízení.

## 2. Dolní mez v klidu bez Kramersovy aproximace

Podrobný výpočet je v [ZACHYCENI.md](ZACHYCENI.md). Pracujeme v sekundách při pozorování po dobu jedné sekundy. Pro prvek s d možnými směry úniku, d = 1 nebo 2, pišme I = I₀(β/2) a

    b = 2d / (τ x I²)            α = 1 − 11τ/4.

Nejdelší střední čas do sedla M leží mezi τx(I²/(2d) − 1/8) a τxI²/(2d). Každá z uvažovaných drah má x ≤ 11. Z konečného časového odhadu vychází pravděpodobnost úniku p ≥ αb/(1+b) a p ≤ (1+τx/4)/M.

Nechť B je součet hodnot b pro jeden dosažitelný stav. Nezávislost drah dává pravděpodobnost alespoň jednoho selhání nejméně 1 − exp(−Σp). Protože Σp ≥ αB/(1+B) a 1 − exp(−z) ≥ z/(1+z), platí

    riziko soustavy ≥ αB / [1 + (1+α) B].

Tato funkce roste s B. Stačí tak najít dolní mez B aspoň pro jeden stav. Naopak pro konstrukci stačí sečíst horní meze p pro každou možnou kombinaci stran.

### Přímky

Podle [důkazu o dvanácti předělech](REZY.md) má každé uspořádání se skutečnou třetí polohou W = Σ w ≥ 14. Alespoň jedna jeho rozteč splňuje x ≤ 11/14. Již tato jediná osa při κ = 1 a d = 1 dává dolní mez rizika 3,36367 × 10⁻⁹. U W ≥ 18 je stejný výpočet s x ≤ 11/18 ještě silnější, při κ = 1 dává 2,07288 × 10⁻⁵. Při κ = 1,33488 stále vychází více než 1,00008 × 10⁻⁹.

U nejvýše deseti os s W < 18 zbývá přesně osm dvoupolohových a dvě třípolohové přímky. V obou delších drahách se musí aspoň jednou navštívit střed. Nejnepříznivější B je alespoň průměr z těchto dvou situací. Pro dolní mez proto použijeme d = 1,5 na každé delší dráze. Pokud jsou obě někdy uprostřed současně, nárok se ještě zvýší. Konkrétní konstrukce P3 se společnému středu vyhne.

Při omezení samotné křivosti je b ≥ 2d/[τx I₀(25κx)²]. Pravá strana je klesající a konvexní funkcí x. [Důkaz konvexity](ZACHYCENI.md) umožní použít tečnu v každém zvoleném bodě s. Označme pravou stranu jako fᵢ. Pro všechna rozdělení zdrojů pak platí

    B ≥ Σ [fᵢ(sᵢ) − sᵢ fᵢ′(sᵢ)] + 11 minᵢ fᵢ′(sᵢ)/wᵢ.

Volíme s poblíž shody vážených derivací. Na přesnosti vyhledání nezávisí platnost nerovnosti. Pro W = 16 dostaneme při κ = 1 riziko ≥ 4,4648 × 10⁻⁶. Při κ = 1,25108 a s = 0,69534219361 na krátkých, 0,67965780639 na dlouhých vychází ≥ 1,00021 × 10⁻⁹.

**Když úplně odpustíme omezení křivosti**, samotný původní limit sklonu stále vyloučí úsporu přímek při sinusovém profilu. Funkce h(x) = 2/[τx I₀(25√x)²] je konvexní. Derivace log I₀(25√x) je násobek I₁(z)/[z I₀(z)] pro z = 25√x. Tento poměr je polovinou váženého průměru 1/(j+1) s vahami (z²/4)ʲ/(j!)². S rostoucím z vzrůstají relativní váhy vyšších j, takže průměr klesá. Logaritmus h je pak konvexní a h také. U W = 16 platí Σ h(xᵢ) ≥ Σ wᵢ h(xᵢ)/4 ≥ 4 h(11/16). Dolní mez selhání je 1,85017 × 10⁻⁹. Při W ≥ 18 stačí jedna dráha a vyjde 5,24943 × 10⁻⁹.

### Kruhy

Podle [nutného tvaru každého řešení s pěti prvky](PET.md) musejí čtyři kruhy nést násobky čtyř poloh a jeden násobek osmi. Vždy d = 2. Nejmenší váhy jsou 16/π² čtyřikrát a 64/π² jednou. Větší kruhy mohou spotřebovat jen více z rozpočtu. Stejná tečna pro κ = 1 dává riziko ≥ 1,18614 × 10⁻⁹. Při κ = 1,00412 a s = 0,86197938642 a 0,83435887001 vychází ≥ 1,00015 × 10⁻⁹. Ani libovolné přerozdělení okna nepomůže.

## 3. Konstrukce na druhé straně

| Návrh | κ | x podle druhu dráhy | Připnutí v kBT | Držení nejvýš | Odečet nejvýš | Pohyb nejvýš |
|---|---:|---|---:|---:|---:|---:|
| B11 | 1 | P2 1 | 550 | 8,25 × 10⁻¹³ | 2,75 × 10⁻¹⁵ | 2,27 × 10⁻¹² |
| C4 | 1 | C4 1,233701, P2 1 | 550 | 6,83 × 10⁻¹³ | 4,31 × 10⁻¹⁶ | 2,27 × 10⁻¹² |
| Mix | 1,00413 | C4 0,861979, C8 0,834359 | 485,85 | 9,99745 × 10⁻¹⁰ | 2,09 × 10⁻¹² | 9,60 × 10⁻¹¹ |
| P3 | 1,25109 | P2 0,695342, P3 0,679658 | 461,35 | 9,99879 × 10⁻¹⁰ | 2,32 × 10⁻¹¹ | 9,25 × 10⁻¹⁰ |

Tabulka zkracuje rozměry. Pro přesné zlomky použij [substance.json](results/substance.json). B11 a C4 používají β = 50, u obou zbylých je β = 50κx. Všechny splní i sklon a horní mez jednotlivé bariéry.

**Ověření držení.** [substance.py](substance.py) počítá I₀ a I₁ kladnou řadou do indexu 80, zbytek omezuje geometrickou řadou od poměru dalšího členu. Výpočty mezí používají zlomky včetně sklonů tečen. Na běžná čísla se převádí až výstup.

**Ověření odečtu.** [settle.py](settle.py) rozděluje celý interval jedné jamky na 2 048 dílků. Pro hmotnost dílku použije horní hodnotu exp(−V) a pro normalizaci dolní součet. Poloviční odstup na přímce má spodní mez m√x(1−2|u|). Na kruhu je to m√x(q/π) sin[π(1−2|u|)/q], kde m = √(520/11). Odstup se dělí η. Pro oboustranný případ stačí sečíst dva chvosty u bližšího rozhraní. Na koncovém dorazu stačí jeden. [Použité obálky chvostu a funkcí](PRIMKY.md) mají celočíselnou přesnost 10⁻³⁰.

**Ověření pohybu.** Během volného pohybu je práce v jednotkách kBT rovna Wₚ = 800x/1,12 a rozptyl v násobcích rozteče σ² = 2/Wₚ. Po návratu potenciálu dává tepelná hranice [odvozená dříve](ZACHYCENI.md) oboustrannou pravděpodobnost chybného zachycení 2 E Q[(½−u−v)/σ], kde v je nezávislá výchylka se stejným rozdělením. Na dorazu počítáme pro jistotu i neexistující druhou stranu. Dvojitý součet počítáme přes součet indexů obou dílků. Celočíselné váhy uložené v soustavě o základu 2²⁵⁶ stačí umocnit na druhou. Žádný součinitel součtu součinů se nepřenese, protože 2048 × 10⁶⁰ < 2²⁵⁶. Slouží to jen ke zrychlení číselné kontroly.

Navíc počítáme riziko návratu před původní mez a dotyku se vzdálenějším krajem cílové jamky. Pro volnou trajektorii s celkovým driftem μ a rozptylem σ² je podle principu zrcadlení pravděpodobnost dosažení vzdálenosti a

    Q((a−μ)/σ) + exp(2aμ/σ²) Q((a+μ)/σ).

Vpřed je μ = 1 a a = 1,5−u ≥ 1. Druhý člen je nejvýš φ((a−1)/σ) σ/2 podle Millsovy nerovnosti. Vzadu je μ = −1, a = ½+u a stačí Q(1/σ) + exp(−Wₚa). Přidáváme i konečnou polohu před cílovým sedlem a 2⁻⁴⁰ za pozdní příchod. Některé cesty se tak počítají víckrát. Stačí časové okno 10 t₀ pro první dosažení minima. Přísnější numerická kontrola používá kratší okno podle integrálu J. Kontrola [transition.py](transition.py) porovnává s nezávislou Gaussovou kvadraturou a přímo dosazeným vzorcem zrcadlení. [Výstup mezí](results/settle.json) uvádí složky odděleně.

## 4. Společná spolehlivost a cena

Pro kontrolu celého příkazu sčítáme dvě horní meze odečtu, držení a pohyb. Nepředpokládáme nezávislost těchto událostí. Musí platit popsané podmínky rozdělení na začátku jednotlivých etap. Pokud součet přesáhne mez, je výsledek nerozhodnutý, dokud nemáme dolní mez chyby.

| Návrh | κ | Horní součet pro příkaz | Náklad v kBT na příkaz |
|---|---:|---:|---:|
| B11 | 1 | 3,10 × 10⁻¹² | 221 254 |
| C4 | 1 | 2,95 × 10⁻¹² | 212 865 |
| Mix | 1,00413 | 1,100 × 10⁻⁹ | 203 996 |
| Mix | 1,007 | 9,851 × 10⁻¹⁰ | 203 998 |
| P3 | 1,25109 | 1,971 × 10⁻⁹ | 208 815 |
| P3 | 1,30 | 9,172 × 10⁻¹⁰ | 208 829 |

Ceny používají [stejný účet](MODEL.md) s novou dobou pohonu a skutečnými roztečemi. Rozpis v [transition.csv](results/transition.csv) obsahuje samostatně zásobu pro přechody, komparátory, řízení včetně připojených zátěží, reference, pohon i cenu dvou úplných odečtů. Jde o scénář cen. Přesná část výpočtu dokazuje splnění stanovených mezí v modelu.

Do tohoto místa jsme fyzice stále předepisovali sinus. [Pokus o vyvrácení pomocí tvaru pole](TVAR.md) přinese při původním κ = 1 i pět prvků a vyčíslí, kolik taková změna smí stát.
