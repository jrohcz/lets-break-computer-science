# Co se stane, když se smí otáčet i bit

Vezmi dvě místa stejně daleko od sebe. V jednom pokusu mezi nimi klouže částice. Ve druhém to jsou opačné póly kruhového vedení. Při malém pohybu o délku s u prvního pólu se měřená poloha na přímce změní o s. U oblouku s poloměrem R se průmět změní jen o R · (1 − cos(s/R)), tedy přibližně s²/(2R). Naopak celá dráha mezi póly je π/2 krát delší než jejich přímá vzdálenost.

Tohle je samostatný pokus o vyvrácení výsledku [základního srovnání](MODEL.md). Do důsledků sledujeme dvě otázky. Umí více poloh porazit přímou dvojici při stejných mezích materiálu? A vydrží výsledek, když výhodu geometrie dostane i dvojice?

## 1. Co mají soupeři společné

- Všechny splňují stejný graf kalendáře, zastavují na konstantách a vyžadují nejvýše jeden pohyb. Sčítáme skutečné rozteče po dráze.
- Při úplném odečtu používají jedenáct kartézských složek a jedenáct prahů. Žádné bezplatné opravy ani vnější časová poloha. Stejné celkové okno Σ A²/2 = 260 kBT, stejná citlivost podél fyzické délky před projekcí, stejný šum η a stejná pohyblivost. Při pohybu po kruhu předpokládáme pevné radiální vedení. Poddajnost tohoto vedení by vyžadovala další model.
- Rozpočet na připnutí je maximálně 550 kBT. V této části navíc omezujeme výšku každé bariéry na 50 kBT, největší sklon na 50π kBT/a₀ a absolutní hodnotu druhé derivace na 100π² kBT/a₀². Těchto hodnot dosahuje přímá reference s roztečí a₀.
- Pracujeme s prvním dosažením **sedla** v klidu po dobu jedné sekundy. Během volného pohybu počítáme i možné překročení nežádoucího předělu a při opětovném připnutí tepelné sklouznutí a pozdní příchod k minimu. Konzervativní součet může některé chyby započíst dvakrát. Odvození je v [ZACHYCENI.md](ZACHYCENI.md).
- Porovnáváme pevnou dobu jednoho odečtu a samostatně placenou plynulou dobu. Druhá předpokládá, že bílý šum při delším měření klesá s odmocninou času a tepelná výchylka je po dobu měření neměnná. Teplota je 300 K.
- Ochranná hranice 10⁻⁹ pro jednotlivé mechanismy je zadání tohoto pokusu. Zůstává další nejistota v řízení, životnosti a reálném provedení.

## 2. Dolní mez pro přímou B11

Tvrzení se týká všech jedenácti nezávislých dvoupolohových přímek B11 se symetrickými jamami a lineárním odečtem, který se u obou vnějších konců nasytí. Přípustné jsou jiné šířky a jiné tvary jednotlivých jam. Obě jamky jedné souřadnice mají zrcadlově shodné tepelné rozdělení, symetrické kolem daného dna na intervalu délky jedné rozteče. Měříme jednou bez předchozí znalosti skutečné polohy a chceme obnovit celou polohu. Obnovení pouhého „teď“ je jiná úloha.

### Proč může stačit důkaz při rovnoměrném rozdělení

Všech 2 048 kombinací nastává. Nejhorší chyba libovolného odečtu je nejméně tak velká jako jeho průměr na rovnoměrné sadě. Pro rovnoměrnou sadu je optimální společné rozhodnutí součinem jednotlivých optimálních rozhodnutí. Kladné znaménko dává směs gaussovských měření s nezápornými středy, záporné směs se zrcadlově obrácenými středy. Na kladné polopřímce má první směs alespoň takovou hustotu jako druhá. Přesná rozhodovací hranice je tedy nula. Nevyžadujeme konkrétní obvod pro dekódování.

### Jak volně smí částice kmitat

Označme xᵢ = (aᵢ/a₀)². Platí Σ xᵢ ≤ 11. Jednotková rozteč dává poloviční rozsah m = √(520/11) = 6,8755165. Na j-té přímce odpovídá středu m√xⱼ. Pišme y pro fyzickou výchylku v násobcích a₀, K = 100π² pro limit tuhosti. V minimální poloze platí U′(0) = 0. Z U″ ≤ K vyplývá U′(y) ≤ Ky pro y ≥ 0. Energie U je zde v násobcích kBT.

Poměr tepelné hustoty k hustotě exp(−Ky²/2) má neklesající logaritmus, protože jeho derivace je Ky − U′(y) ≥ 0. Po normalizaci je tedy skutečná velikost výchylky stochasticky alespoň tak velká jako absolutní hodnota normální veličiny s rozptylem 1/K oříznutá na stejnou půlku jamky. Hustoty mají nanejvýš jedno pořadí přechodu od menší k větší. Pro odečet pomáhá menší výchylka. Směrem ven signál zůstane na krajní hodnotě, směrem dovnitř se zhorší.

Zaveďme G = 2m/√K a Q jako horní chvost standardního normálního rozdělení. Má-li každý směr splnit alespoň mez L = 10⁻⁹, už při umístění přesně doprostřed musí m√xᵢ ≥ η Q⁻¹(L). Od η = 0,9 výš je to více než 10 G. Můžeme tedy pro **všechny** použitelné jamky ve prospěch přímky oříznout srovnávací normální výchylku až na deset směrodatných odchylek. Pro menší rozteč je úloha vyloučena rovnou. Označme Z absolutní hodnotu standardní normální veličiny podmíněnou Z ≤ 10.

    g(x) = ½ Q(m√x / η) + ½ E[Q((m√x − GZ) / η)].

Chyba j-té osy je aspoň g(xⱼ). V potřebné oblasti jsou všechny argumenty nezáporné, Q je klesající a konvexní, odmocnina konkávní. Složení je tedy konvexní v x. Totéž platí po integraci. Jensenova nerovnost dá průměrnou chybu složky alespoň g(1). Geometrický průměr pravděpodobností správné odpovědi nepřevyšuje jejich aritmetický průměr. Pro celý stav tedy platí

    nejhorší chyba B11 ≥ 1 − [1 − g(1)]¹¹.

Tento krok nepředpokládá stejnou šířku, rovnoměrné rozdělení energie ani sinusový tvar. Potřebuje výše uvedenou symetrii, omezenou tuhost, nezávislost a způsob měření. Důkaz nepokrývá nelineární převod polohy na odečet, jinou fyzikální dráhu, další měření nebo libovolný kalendář s menším počtem použitých vnitřních poloh.

### Výsledek bez převodu logiky na energii

Pro η = 1 se srovnávací mez B11 nachází mezi 1,66482 a 1,66558 v násobcích 10⁻⁹. Konkrétní kruhová C4 s pěti čtyřpolohovými prvky a jedním dvojpolohovým má chybu mezi 0,77060 a 0,77113 ve stejných jednotkách. Pro sinusovou B11 vychází 1,92237. [strict.py](strict.py) vedle kvadratury samostatně počítá horní a dolní součty na 131 072 úsecích. Při monotónním úbytku tepelné hustoty na kladné polovině používá pro každý chvost správný kraj úseku. Tím kontroluje diskretizaci, nikoli každé strojové zaokrouhlení.

Pro úplný odečet vychází při pevné době a bez úhlové odchylky tyto hranice η.

| Případ | Horní mez šumu |
|---|---:|
| B11 se sinusovým potenciálem | 0,980857 |
| Jakákoli výše popsaná symetrická přímá B11 | nejvýš 0,985339 |
| Konkrétní C4, výška 50 kBT | 1,007310 |

Například celé pásmo **0,986 až 1,007** je pro C4 dosažitelné a pro uvedenou B11 vyloučené. To je fyzikální rozdíl v tomto modelu i při libovolné ceně logiky. Zatím jsme ale nechali přímku přímkou.

## 3. Pokus zrušit výhodu čtyř poloh

Dáváme binárnímu ukazateli dvě protilehlé polohy s měřením průmětu na osu. Šum detektoru zůstává stejný. Pohyb u od pólu v jednotkách rozteče změní výstup na m cos(πu + δ), kde δ je chyba úhlové reference. Druhý pól dává zrcadlový výsledek. Pořád měříme jedinou složku na prvek. Amplituda průmětu nikdy nepřevyšuje m.

- **Arc11** má otevřenou dráhu mezi dvěma opačnými póly. Při pohybu volí směr stejně jako B11. Matematicky jde o úsečku s jedním průchodem, odrazem za krajními minimy a kosinovým převodem do snímače. Lze si ji představit i jako kruhové vedení přerušené v protilehlém sedle. Dráha se na koncích neuzavírá. Předpokládanou výrobu dorazu neskrýváme v tvrzení o účinnosti. Její dodatečná cena není změřená.
- **Ring11** má dvě cesty mezi póly. Při změně stačí vždy dopředný půlobrat. Zbývá jeden řízený směr na prvek. Zároveň je tu druhé sedlo a další cesta úniku. Rozhraní po syntéze má 31 LUT4, dva přenosové prvky a jedenáct aktivních směrových výstupů. Zbylých jedenáct vodičů společného rozhraní je vynuceně nulových. [Kontrola](ring.py) prošla všech 32 768 kombinací. Podobnost s číslem 31 v pokusu 13 je náhodná, tehdy návrh obsahoval i vlastní vnitřní stav.

Obě dráhy měří π/2 násobku referenční vzdálenosti. Aby žádný soupeř nepřekročil sílu původního 1ns pulzu, používáme **pro všechny čtyři** délku 1,570796 ns. Včetně práce po oblouku, ztrát buzení, čtení, povolení směru a dočasného zachycení se ceny počítají podle [MODEL.md](MODEL.md). Úhlová reference stojí v příkladu 1 000 kBT na prvek. Pro Arc11 ji platíme také. U obou nových návrhů je časová část přesně původní Grayův sled.

### Stejné zdroje, η = 1, λ = ⅓, pevný odečet

| Návrh | Prvky | Prahy | LUT4 | Riziko odečtu | Cena v tis. kBT |
|---|---:|---:|---:|---:|---:|
| B11 | 11 | 11 | 47 | 1,922 × 10⁻⁹ | nesplní odečet |
| C4 | 6 | 11 | 37 | 7,709 × 10⁻¹⁰ | **211,86** |
| Arc11 | 11 | 11 | 47 | 4,746 × 10⁻¹¹ | 234,42 |
| Ring11 | 11 | 11 | 31 | 5,771 × 10⁻¹¹ | nesplní držení |

Při λ = ⅓ dostanou přímá B11, C4 i Arc11 stejnou výšku 50 kBT a stejně vyčerpají rozpočet 550 kBT na připnutí. Ring11 vyčerpá totéž při nižší výšce 37,5 kBT. U C4 je nejhorší riziko dosažení vrcholu během jedné sekundy nejvýš 6,83 × 10⁻¹³ a konzervativní riziko pohybu pod 6,61 × 10⁻¹¹. Druhým vyhovujícím řešením je Arc11. Jeho odečet je přibližně 16,24krát spolehlivější podle poměru chyb, platí ale za delší cestu a více samostatných směrů. **C4 je v tomto scénáři o 9,62 % levnější než Arc11.**

Při η = 0,8 a stejném pevném odečtu projdou C4 i přímá B11. Účet C4 je nižší o **3,89 %**. Při η = 1 a plynulém měření přímá B11 dosáhne cíle prodloužením na 1,0394 násobku doby. Pro C4 stačí 0,9855 násobku. Modelová cena vyjde 224,79 a 210,26 tisíce kBT. To už závisí na cenách snímačů i řízení.

### Kdy výsledek padne

- **Natočení.** Při η = 1 a výšce 50 kBT vyřadí C4 odchylka nad 1,04791°. Obě protilehlé polohy vydrží až 15,9586°. Při chybě 1,1° a pevném odečtu v uvedeném příkladu zůstane jen Arc11.
- **Cena bariér.** Při λ = 0 a plynulém měření za η = 1 poráží Ring11 sestavu C4 o 4,01 %. Při λ nad přibližně 0,17576 přestane Ring11 držet stejně bezpečně. U C4 je samostatná mez držení přibližně 0,46179. Při λ = 1 a pevném odečtu v η = 0,8 vítězí přímá B11. Při η = 1 vydrží z této čtveřice jen Arc11.
- **Cena reference.** Pro λ = 0 za pevnou dobu a η = 1 se Ring11 vyplatí vůči C4, stojí-li úhlová reference méně než 302,8 kBT na prvek a příkaz. Pro plynulé čtení se mez posune na 2 404,35 kBT. Tyto ceny jsme neměřili.
- **Cena mimo účet.** V základním souboji C4 proti Arc11 činí rozdíl 22 561,31 kBT neboli 9,345 × 10⁻¹⁷ J na požadavek při 300 K. Tak malá dodatečná rozdílová spotřeba stačí vítězství vymazat. U η = 0,8 proti přímé B11 je to jen 3,552 × 10⁻¹⁷ J. O reálném výherci bez měření klidového příkonu, snímačů, radiální vazby a přenosu povelu rozhodnout nelze.

[duel.csv](results/duel.csv) a [duel_cross.csv](results/duel_cross.csv) obsahují souboj čtyř drah. [duel_limits.csv](results/duel_limits.csv) uvádí samostatné mezní hodnoty. [strict_bill.csv](results/strict_bill.csv) je dřívější mezikontrola pouze B11 a C4 se společnou délkou 1,11072 ns. Její ceny se se soubojem čtyř drah nemíchají. [strict_read.csv](results/strict_read.csv) kontroluje nezávislé meze odečtu.

**Závěr pro fyziku.** V tomto pokusu lze při stejném počtu rozlišovacích měření vyhrát vhodnou geometrií pohybu. Výhodu při snímání lze získat i se dvěma polohami. Pokud se každé další sedlo musí vytvořit a každý kruh vyžaduje přesnou referenci, může se vyplatit úplně jiná dráha. Graf budoucích odpovědí sám ceny těchto služeb neurčuje.
