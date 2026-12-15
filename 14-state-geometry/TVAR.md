# Co se stane, když přestaneme předepisovat tvar jamky

Nejzajímavější předpoklad se schoval přímo v našem modelu hmoty. Na sinusové dráze při daných mezích nestačí pět prvků, i kdybychom úplně odpustili cenu snímačů. Stačí k původní prostorové vlně přidat slabou opačnou složku s třetinovou periodou. **Pět stejným krokem roztečených kruhů pak projde při stejné maximální síle, tuhosti, energetickém okně i délce pohonu.** Současně se dá dokázat, že na přímkách potřebujeme jedenáct prvků i při mnohem větší volnosti ve tvaru.

Právě pro takový případ bylo důležité nejdřív určit, jaké přechody rozvrh vůbec vyžaduje. Tvar pole cenu pohybu mění. Rozvrh zůstává stejný. Na konci se pět kruhů znovu pokusíme porazit.

## 1. Hladké řešení se dvěma složkami

Vezměme [čtyři kruhy se čtyřmi polohami a jeden s osmi](PET.md). Jde o tentýž Mix, včetně řízení. Volíme stejnou fyzickou rozteč na všech, x = (a/a₀)² = 0,8481691282. Nejdelší kruh má dvakrát větší poloměr. Součet 128x/π² je menší než 11 o méně než tři desetimiliardtiny. Tím vyčerpáme prakticky celé společné okno 260. Připomínám, že u je posun dělený roztečí. Následující průběh je **v prostoru**. Částice nemusí oscilovat v čase.

    V(u) = A sin²(πu) − H sin²(3πu)
    A = 5 280/119      H = 44/119      H/A = 1/120.

Při s = sin²(πu) jde o s[A − H(3−4s)²]. Pro A > 81H roste V od dna k sedlu bez další stabilní polohy. Součet V(u) + V(½−u) je vždy β = A−H = 44. Díky tomu stále platí výpočet tepelné hranice pro [návrat do jamky](ZACHYCENI.md).

### Proč to funguje

Při θ = 2πu je síla až na konstantu A sin θ − 3H sin 3θ. Jde o (A−9H) sin θ + 12H sin³ θ. Maximum absolutní hodnoty je A+3H. Pro změnu síly je odpovídající výraz A cos θ − 9H cos 3θ = (A+27H) cos θ − 36H cos³ θ. Roste s cos θ, protože A > 81H. Maximum je tedy A−9H.

| Veličina při stejném x | Čistý sinus na mezi | Dvě složky |
|---|---:|---:|
| Výška β v kBT | 42,40846 | 44 |
| Využití limitu sklonu | 92,10 % | 98,76 % |
| Využití limitu absolutní křivosti | 100 % | 96,78 % |
| Riziko prvního sedla za sekundu | nejméně 1,48269 × 10⁻⁹ | nejvýše 2,97567 × 10⁻¹⁰ |

Sinus se vyčerpá na křivosti u dna a u sedla, zatímco část povoleného sklonu uprostřed dráhy zůstává volná. Příměs přesune část sklonu právě tam. Rozhodující je integrál síly podél dráhy. Samotné snížení křivosti by přitom zhoršovalo rozptyl u dna. [Předchozí důkaz](HMOTA.md) vylučuje u čistého sinu i všechna jiná rozdělení roztečí pěti prvků.

Počítáme s absolutní cenou **obou** složek A+H, i když se ve výšce bariéry odčítají. Při λ = ⅓ činí připnutí (34/3)(A+H) = 507,048 kBT z přípustných 550. Vypnutí a opětovné připnutí platíme rovněž za obě. Další cenu vzniku a ovládání pole rozebereme v části 5.

### Celý příkaz

Podmínky z [materiálové zkoušky](HMOTA.md) ponecháváme. U stejné délky pohonu 1,12 ns stačí 82,23 % referenční síly. Uvažujeme oba odečty, první dosažení sedla v sekundě klidu, zásah mimo přípustnou dvojici jamek, tepelné sklouznutí a pozdní příchod ke dnu. Součet je horní mez selhání těchto mechanismů. Samostatnou chybovost elektrického řízení do něj nemůžeme přičíst bez dat.

| Vstup do zkoušky | Jeden úplný odečet nejvýš | Celý příkaz nejvýš |
|---|---:|---:|
| η = 0,70, jmenovité amplitudy | 2,953 × 10⁻¹² | 3,730 × 10⁻¹⁰ |
| η = 0,70, každá amplituda zvlášť ±1 % | 3,255 × 10⁻¹² | 5,579 × 10⁻¹⁰ |
| η = 0,70, pouze slabá složka ±30 % | 3,306 × 10⁻¹² | 4,312 × 10⁻¹⁰ |
| η = 0,79, každá amplituda zvlášť ±1 % | 1,727 × 10⁻¹⁰ | 8,966 × 10⁻¹⁰ |
| η = 0,80, jmenovité amplitudy | 2,555 × 10⁻¹⁰ | 8,780 × 10⁻¹⁰ |

Odchylky jsou meze přes všechny povolené kombinace. Pole je stálé, se stejnou periodou i symetrií v každé jamce na daném kruhu. Není tím pokryt rychlý drift ani vzájemně různé jamky jednoho kruhu. Pro příspěvek exp(−V) se použijí vždy krajní amplitudy v neprospěšném směru. Pro pohyb bereme oddělené horní meze obou tepelných rozdělení a dolní normalizace. Pro držení při stejných profilech podél všech period stačí

    G = ∫₀¹ exp(V) du · ∫₀¹ exp(−V) du = exp(β) [∫₀¹ exp(−V) du]².

Platí časové meze z [HMOTA.md](HMOTA.md) po náhradě I² výrazem G, jak ukáže další část. U η = 0,79 a 0,80 zpřesňujeme čtení tím, že integrujeme vzdálenost k oběma rozhraním včetně znaménka počáteční výchylky. [wave.py](wave.py) a [wavefront.py](wavefront.py) používají jednostranné součty s kontrolovaným zaokrouhlením. Výsledky [wave.json](results/wave.json) a [wavefront.json](results/wavefront.json) jsou oddělené od běžné numerické kvadratury.

## 2. Jak velkou volnost v materiálu můžeme dát soupeři

Na ose i nechme libovolný souměrný, pravidelně opakovaný profil. Od dna do poloviny rozteče roste, na obou koncích má nulový sklon. První derivace je spojitá a její změna na jednotku délky je omezená. Druhá může mít skoky. Rozměry a profily různých prvků se smějí lišit. Omezení nevylučují žádné skryté historie splňující graf úlohy. Zůstává pevné vedení v jedné dimenzi na prvek, společná citlivost odečtu a nezávislá tlumená difuze v lokální rovnováze. Vnější odrazivá stěna přímky je za půlkrokem.

Při vzdálenosti y v jednotkách a₀ leží sedlo v b = √x/2. Uprostřed intervalu musí platit současně

    V′(y) ≤ min(100π²κ y, 50πκ, 100π²κ (b−y)).                   (1)

První a poslední mez vycházejí z nulového sklonu na koncích. Tento největší průběh síly je dosažitelný. Plynule roste, případně má rovnou část a zase plynule klesá. Nazvěme jeho integrál V*. Zatím odpustíme horní mez výšky a společnou cenu bariér, což pomáhá soupeři.

Pro libovolnou dvojici vzdáleností od dna je absolutní rozdíl energií největší právě u V*. Součin G se dá vyjádřit jako dvojitý integrál cosh[V(u)−V(v)] po jamce délky jedné rozteče v proměnné u. Proto **G ≤ G***. Při dvou možnostech úniku se maximální střední doba do sedla rovná t₀ krát integrál přes trojúhelník 0 ≤ v ≤ u ≤ ½ s funkcí exp[V(u)−V(v)]. Je to nejvýš t₀ G/4 a nejméně t₀(G/4 − 1/8), protože na druhém trojúhelníku je funkce nanejvýš jedna. Při jediném úniku a odrazu na druhém konci dělí souměrnost celý čtverec přesně napůl. Střední maximum je t₀G/2. Mez odchylky od rovnováhy t₀/4 používá jen monotónnost, viz [odvození](ZACHYCENI.md).

Pro každou stranu každé jamky tak smíme použít místo bᵢ/dᵢ z předchozího důkazu nejmenší možnou hodnotu

    h(x) = 2 / (τ x G*).                                           (2)

S růstem x neklesne žádný rozdíl energií V* mezi dvěma danými relativními vzdálenostmi od středu. Po přechodu na u je totiž sklon minimem tří funkcí neklesajících s x. Proto h klesá.

**Jednoduchý důsledek.** Pro nejvýše deset přímek potřebujeme podle [věty o předělech](REZY.md) W ≥ 16. Na některé tak bude x ≤ 11/16. Při κ = 1 jediná možnost úniku na této ose stačí na riziko ≥ 1,47704 × 10⁻⁹. Tím je jedenáct přímek nutných ještě před zpoplatněním čtení a pohybu. Žádné omezení na sinusový tvar v tomto závěru není.

## 3. Kde se mění nejmenší počet prvků

K přesnější mezi použijeme všechny osy. Pro testované hodnoty κ už x ≤ ½ nesplní držení ani pro jediný směr. Při větší rozteči má průběh (1) vždy střední oblast s konstantní silou. V jednotkách t = πy je první úsek 0 až ½ s energií 50κt². Následuje 50κ(t−¼) a souměrné zakončení u sedla. Dostaneme výšku β* = 25κ(π√x−1). Položme

    c = 12,5κ
    P = ∫₀¹ᐟ² exp(−50κt²) dt + exp(−c)/(50κ)
    R = ∫₀¹ᐟ² exp(+50κt²) dt − exp(+c)/(50κ).

Přímou integrací tří úseků vychází √x ∫ exp(−V*) du = 2(P + R exp(−β*))/π. Symetrie sklonu okolo čtvrtiny rozteče dává V*(u) + V*(½−u) = β*. Tedy

    h(x) = π² exp(−β*) / [2τ (P + R exp(−β*))²].

Označme z = R exp(−β*)/P. Při x = ½ ověřujeme pro každou použitou hodnotu κ interval 0 < z < 0,1. S dalším růstem x klesá. První derivace h podle β* dělená h je −(1−z)/(1+z), druhá dělená h je (1−4z+z²)/(1+z)². Funkce h tedy v této oblasti klesá a je konvexní i v x, protože β* je rostoucí konkávní funkce x. Můžeme zopakovat [tečnový důkaz pro všechny rozteče](HMOTA.md).

| Rodina při volném tvaru | Ještě vyloučena při κ | Dolní mez rizika držení | Už dosažena při κ | Horní mez držení |
|---|---:|---:|---:|---:|
| Pět prvků na přímkách i kruzích | 0,89763 | 1,000089 × 10⁻⁹ | 0,89764 | 9,99728 × 10⁻¹⁰ |
| Deset přímek, W = 16 | 1,06829 | 1,000039 × 10⁻⁹ | 1,06830 | 9,99675 × 10⁻¹⁰ |
| W ≥ 18 na přímkách | 1,11605 | 1,00029 × 10⁻⁹ | — | — |

Při původním κ = 1 vyjde pro W = 16 nejméně 1,44982 × 10⁻⁸ a pro W ≥ 18 nejméně 6,12166 × 10⁻⁸. Tečny pro deset prvků používají stupně 1 a 1,5 podle dostupných poloh. U pěti prvků vyplývají váhy a stupně ze [struktury pěti kruhů](PET.md). Výsledky [envelope.py](envelope.py) používají zlomky a intervaly. V integrálech P a R se člen j rovná (±c)ʲ/[2 j! (2j+1)]. Od indexu 128 omezuje střídavý zbytek poslední člen, kladný zbytek geometrická řada. Délku dráhy i exponenciály uzavíráme z obou stran. Hodnoty [envelope.json](results/envelope.json) ověřují také skutečnou výšku β* ≤ 50 i cenu připnutí na dosažitelné straně.

**Konstrukce a časy.** Pro pět kruhů jsou čtverce roztečí x rovny 0,86600297 a 0,83033528 pro C4 a C8. Pro deset přímek jsou 0,69705523 a 0,67794477 pro P2 a P3. U obou profilů podle (1) je ukončení jamek symetrické a platí tepelná hranice ze [ZACHYCENI.md](ZACHYCENI.md). V obou případech se počítá η = 0,70. Strop délky pohonu je 1,12 ns a strop síly stejný pro všechny. Pro deset přímek využijeme kratší pulz 0,86 ns, nejvyšší sílu 97,1 % referenční. Při vynucení jediného času 1,12 ns tato konstrukce pro deset přímek neposkytuje důkaz. Ostatní mají 1,12 ns.

Jednotlivé limity 10⁻⁹ na držení, čtení a pohyb jsou splněny na obou dosažitelných stranách. Pro κ = 0,89 už stačí jedenáct přímek B11 nebo šest prvků C4 s původními roztečemi a β = 44,5. **Při společném rozpočtu času a síly** je tak od 0,89 do 0,89763 minimum šest prvků s povolením kruhů, od 0,89764 přesně pět. Na přímkách je od 0,89 do 1,06829 minimum jedenáct, od 1,06830 do 1,11605 přesně deset. Pro přísnější součet na celý příkaz máme pro pět prvků řešení už od 0,902 a pro deset přímek od 1,08. Tato dvě poslední čísla jsou dostatečné hodnoty. Nejsou dolními mezemi. Cenu výroby přesně lomeného profilu (1) neznáme. K porovnání cen proto slouží hladké řešení ze dvou složek.

## 4. Co hladké řešení zničí

Tři kontroly používají **dolní** mez chyby. Překročení horního součtu by samo o sobě k vyvrácení nestačilo.

| Změna oproti jmenovitému řešení | Stačí sledovat | Chyba nejméně |
|---|---|---:|
| Pohon delší o 4 % při stejné síle | Překročení při opětovném zachycení ve směru pohybu | 1,18736 × 10⁻⁹ |
| Natočení snímače o 5° při η = 0,70 | Jednu stranu osmičetného kruhu | 1,99182 × 10⁻⁹ |
| Zvýšení šumu na η = 1 | Jedinou stranu jednoho C4 | 3,16432 × 10⁻⁸ |

Pro dolní mez použije [wavefront.py](wavefront.py) menší hmotnosti dílků, větší normalizaci, větší odstup a Millsovu dolní mez. Pokud by k selhání při zachycení došlo na trajektorii, která už dříve překročila nepovolený mezník, takovou chybu již registrujeme. U jiných drah je výpočet tepelné hranice platný až do usazení. Jeden zkažený sektor znamená chybu určení fyzické polohy při zadaném čtení.

Samostatná numerická kvadratura [wave_cost.py](wave_cost.py) ukazuje, kde se mění konzervativní součet odhadovaných chyb. Při nulovém natočení je odečet sám pod limitem do η ≈ 0,83259. Celý příkaz do η ≈ 0,80610. Při η = 0,80 zbývá při samostatném vychýlení buď zhruba 0,82° chyby úhlové reference, nebo zkrácení pulzu o 2,63 %, nebo prodloužení o 1,98 %. Při změnách několika vlivů se tato rozpětí nesčítají. [Číselné meze](results/wave_limits.csv) slouží k návrhu zkoušky.

**Druhý úhel.** Zvlášť jsme posunuli fázi příměsi vůči hlavnímu poli. Pro potenciál [A(1−cos θ) − H(1−cos(3θ+φ))]/2 jsme maximalizovali |A cos θ − 9H cos(3θ+φ)|. Kladné maximum leží tam, kde |sin θ| ≤ 27H/A a cos θ > 0. Na tomto intervalu je funkce konkávní, protože A cos θ > 81H. Při φ = 45° už křivost převýší dovolenou hodnotu o 1,12 %. Mez křivosti vychází kolem 36,64°. Tento úhel není tolerancí spolehlivosti. Nenulový posun porušuje souměrnost profilu, takže pro něj certifikát zachycení z části 1 neplatí.

## 5. Účet, který dokáže obrátit vítěze

Ceny mají stejná pravidla jako [základní účet](MODEL.md). Jsou to předpoklady, nikde jsem neměřil energii výroby takového pole. Rozvrhy bereme rovnoměrně a devět příkazů se stejnou pravděpodobností. Na konstantních rozvrzích se čas fyzicky zastaví, takže průměrně dojde k pohybu při 1 151 z 1 152 příkazů.

### Co musí někdo vyrobit

V každém kruhu jsou dvě prostorové složky v pevném poměru. Jediný signál umožní společné uvolnění obou složek a jejich návrat. To není další časový krok ani trvale uložená informace. Zdroj stojí peníze i tehdy, když přijímá povel společně s prvním. Základ zahrnuje 10 měřených složek, 12 prahů, 10 řídicích směrů, 34 LUT4 a 36 obsazených logických buněk pro snímačové rozhraní. V původní čistě digitální B11 z pokusu 13 šlo o 31 LUT4 s vlastním stavem. Při stejném rozhraní se snímači a pohony je to u B11 47 LUT4 a 49 obsazených buněk. Obojí je opravdu syntetizované.

| Mix se dvěma složkami | kBT na příkaz |
|---|---:|
| Dva signály po 260, dvě sady po deseti převodech | 100 520,00 |
| Dvakrát dvanáct porovnání | 48 000,00 |
| Přechodová logika, aktivita s vahami připojených zátěží | 14 547,55 |
| Deset směrů s dočasným zachycením | 10 000,00 |
| Pět úhlových referencí | 5 000,00 |
| Společná obsluha a 24 sedel | 20 240,00 |
| Pohyb, ztráty, rozpojení i návrat obou složek | 5 686,89 |
| **Součet před dodatečnou obsluhou zdroje** | **203 994,43** |
| Navíc pět referencí pro slabou složku | 5 000,00 |
| Další buzení při pohybu | 2 497,83 |
| Dodatečné zatížení při náběhu a poklesu | 999,13 |
| Druhá rezerva na 24 sedel | 240,00 |
| **Celkem se společným povelem** | **212 731,40** |
| **Celkem při dalších deseti samostatně zachycených povolech** | **222 731,40** |

Poslední řádek je citlivost na další náklady. Kdyby nová povolení vyžadovala i vlastní výpočet směru, jeho cena by se ještě přičetla. Syntéza se vztahuje na realizaci se společným povelem. Simulované chyby zahrnují prostředí, snímače a pohyb. Pro samotné dočasné zachycení se počítá energie a předpokládá bezchybné rozhodnutí. Žádné automatické opravné zápisy. Částka za regeneraci skutečného zařízení ani klidové ztráty nejsou známé. Jakmile by výsledné rozdíly přesáhly níže uvedenou rezervu, závěr o úspoře by padl.

### Pokus porazit pět kruhů

Nejprve při plném využití okna, κ = 1, η = 0,8 a 1,12 ns. Přiřazené ceny jsou 221 253,51 kBT za B11, 212 865,15 za C4 a 212 731,40 za Mix se společným povelem. Poslední dva návrhy dělí jen 133,76 kBT. Všechny tři splnily i součet chyb 10⁻⁹. Jakmile zdroj potřebuje deset vlastních povolení, **Mix je dražší i než B11**.

Nyní dovolme všem použít méně místa. B11 a C4 nastavíme shodně na x = 0,89 a β = 44,5. Pro obě platí původní mez křivosti i sklonu. V ceně oběma necháme původních 260 za každý signál, i když by skutečná amplituda potřebovala méně. Srovnáváme s týmž Mixem pod stejným stropem a kontrolujeme i možnost zkrátit jeho dráhy.

| Úplné měření, η = 0,8 | Použitá část z 11 | Horní součet chyb | Cena s rezervou v kBT | Cena s využitou amplitudou |
|---|---:|---:|---:|---:|
| Kratší přímá B11 | 9,790 | 2,674 × 10⁻¹⁰ | 220 895,54 | 220 838,34 |
| Šest prvků C4, kratší dráhy | 8,104 | 6,392 × 10⁻¹⁰ | **211 815,70** | **211 678,80** |
| Pět kruhů Mix, společný povel | 11,000 | 8,780 × 10⁻¹⁰ | 212 731,40 | 212 731,40 |

**Šestice je o 4,11 % levnější než zkrácená B11** při účtování plné rezervy. Pětice je levnější o 3,70 %. Rozdílová spotřeba okolo 3,76 × 10⁻¹⁷ J na požadavek při 300 K vymaže výhodu šestice vůči přímé referenci. To je užitečné měřítko pro skutečné zařízení. Pouhé zlevnění o 16 logických buněk při daném ceníku představuje 800 kBT. Skutečná integrace do digitálního čipu může změnit především cenu čtení, povolení a zápisu. Její výhodu z uvedeného čísla vyčíst nelze.

### Může změna roztečí Mixu zachránit cenové vítězství?

Ponechme Mixu jeho snímače, propojení, počet sedel, dva zdroje a stejný ceník. Dovolme mu libovolně měnit rozteče a symetrické profily podle části 2. Sílu a délku pulzu omezujeme shora jako předtím. Získáme dvě nutné nerovnosti.

1. Každý kruh musí mít x > 0,70. Již v tomto bodě dává (2) za dva směry při κ = 1 pravděpodobnost alespoň 1,63859 × 10⁻⁹.
2. Každá bariéra musí mít β > 35. Protože G ≤ exp(β) a z omezení síly a délky pulzu plyne x ≤ 1,12², při β = 35 vychází nejméně 2,51319 × 10⁻⁹.

Mixu nyní účtujeme i za signál jen skutečně nutnou dolní mez. Dva odečty vyžadují nejméně 520 × 128 × 0,70 / (11π²) ≈ 429,16 kBT. Samotná práce pohonu je nejméně 800 × 0,70 / 1,12 = 500 za provedený krok. Po započtení pohybů v obou typech kruhů, ztrát a uvolnění jen minimální výšky vyjde pohyb celkem na více než 5 096,76 kBT. Výsledná cena Mixu je tak **vyšší než 212 050,43 kBT**, zatímco šestice má i s rezervou 211 815,70. Rozdíl přes 234 kBT tedy nerozhodne žádná změna roztečí či tvaru při zachování tohoto způsobu řízení a jeho cen. Podobně samotná pevná část B11 s buzením i bez ceny signálu, bariér a vlastní práce pohonu stojí 217 479,20 kBT.

Příplatek za druhý zdroj v modelu je 8 736,96 kBT. Kdyby se dal předem vytvarovat levněji, při příplatku **pod 7 821,26 kBT** jmenovitý Mix šestici s plnou rezervou poráží. Nad **8 502,23 kBT** už to za stejných pevných cen nedokáže ani s jiným tvarem pole. Pásmo mezi hodnotami zůstává otevřené pro výhodnější přerozdělení. Mez se nevztahuje na zcela jiný způsob výroby, odečtu nebo ovládání. [Přesné porovnání desetinných cen](compact.py) a [výstup](results/compact.json) jsou přiložené, stejně jako [rozpis energie a kontrolní integrály](results/wave_cost.json).

## Co tedy vyvrátil pokus

Jeden nepatrný člen v potenciálu změnil nejmenší dosažitelný počet prvků z šesti na pět. Po započtení zařízení, které má tento člen vytvářet, se vyplatilo znovu zvážit šest. A pokud má kalendář odpovědět jen na otázku „je právě teď obsazeno?“, lze napadnout i předpoklad, že se při každém příkazu musí zjišťovat poloha všeho. To je samostatný [pokus s místním odečtem](OBEH.md).
