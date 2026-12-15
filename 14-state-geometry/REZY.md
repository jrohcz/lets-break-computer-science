# Lze složit dvě rozhraní do jedné přímky?

**Jedenáct nestačí, jakmile se mají dvě z nich řadit za sebe.** Soustava libovolných konečných přímých drah s jedním místním pohybem na příkaz musí překračovat aspoň 12 různých předělů, jestliže na některé z nich používá alespoň tři polohy. Dvanáct stačí. Výrok zahrnuje i návrhy, v nichž se význam polohy mění podle historie.

To je silnější než [původní počítání dvojic](DUKAZ.md). Původní argument nedokáže rozlišit jedenáct nezávislých předělů od devíti samostatných a dvou v pořadí za sebou. Ty druhé nabízejí 1 536 poloh a místy i 11 sousedů. Způsob, jak se potkávají čas a úpravy rozvrhu, je přesto vyloučí.

## 1. Kde se při skládání ztratí možnost

Změňme jen popis. Každý předěl má dvě strany. Stav všech stran jednoznačně určuje polohu. Při jednom pohybu se mění právě jedna strana. Na každé dráze počítáme jen dosažený rozsah. Z jediné počáteční polohy se nelze dostat k vzdálenému konci přes nepoužitý předěl. Posun na prázdném a plném rozvrhu lze vždy zastavit. Kdyby se tam stroj pohyboval, můžeme ho pro dolní mez nechat na místě a zahodit přebytečná pokračování. Zůstává řešením stejné úlohy.

U dvou různých předělů na téže přímce nelze být současně vlevo od prvního a vpravo od druhého. Dvojice tedy připouští nanejvýš tři kombinace a její graf je obsažen v cestě o třech místech P3. Zbývajícím devíti stranám dovolme všechny kombinace, označme je Q9. Dokážeme nemožnost i v takto zvětšeném prostoru **Q9 × P3**. Pak v každém řešení s jedenácti změnitelnými stranami musí každá dvojice nabývat všech čtyř kombinací. Deset stran vylučuje už [46 odlišných konců dvou kroků](DUKAZ.md).

Pokud pro samotné prohlášení o dosažených předělech počítáme i dobrovolné kroky na konstantách, můžeme je ponechat. Důkaz nemožnosti níže žádný takový krok nevyužívá. Pro mez rozlišitelnosti používáme zúžený dosažitelný prostor bez dobrovolných kroků. Tam má každá použitá hrana různé budoucnosti na obou koncích.

## 2. Střed se dvěma skutečnými předchůdci

T je posun o krok, E(y) je množina osmi jednotlivých úprav rozvrhu y. Vzdálenost dvou rozvrhů udává počet míst, v nichž se liší. Nazvěme y vhodným, má-li periodu osm a liší-li se od T²y alespoň na čtyřech místech. Takových rozvrhů je 192, otočení vhodnost zachovává.

Vezměme dráhu vzniklou pouhým posouváním času u vhodného rozvrhu. Po prvním posunu potřebuje každý její bod minimálně deset fyzických sousedů. Osm pro úpravy a dva pro skutečného předchůdce a následníka. Zpětný příkaz nikde nepožadujeme.

Označíme-li po nejméně dvou posunech fyzický bod Y a jeho rozvrh y, sousedé v čase musejí každý kromě Y sousedit s devíti různými výsledky. Jejich dvě množiny jsou

    L = E(T⁻¹y) ∪ {T⁻²y}       R = E(Ty) ∪ {T²y}.

Jsou disjunktní. Množiny úprav se nemohou překrýt kvůli vzdálenosti alespoň čtyři mezi T⁻¹y a Ty. Čisté posuny mají jinou sudost počtu značek než úpravy a mezi sebou se liší díky periodě osm. Také 28 dvojitých úprav y má od obou množin i samotného y odlišné výsledky. Dvojitá úprava má vzdálenost dva, čisté dvojí posuny alespoň čtyři. Všech 46 výsledků leží dvě hrany od Y. Naše geometrie střídá po každé hraně sudost součtu souřadnic, takže nemohou ležet ve vzdálenosti jedna.

## 3. Proč čas nemůže chodit po vnějším patře

Představme si tři patra P3 nad sebou. Vodorovně je všude devět směrů. Uprostřed jsou navíc dva svislé směry, na krajích jen jeden. Vnější bod na sledované časové dráze od prvního posunu dál tedy využívá všech deset možností.

**Od druhého posunu dál musí ve vnějším patře jeden časový krok vést vodorovně a druhý svisle.** Dva svislé směry tam nejsou. Při dvou vodorovných krocích by předchůdce a následník sdíleli další roh čtverce. Oba by ho museli využít, jenže L a R nemají společný výsledek.

Kdyby tedy dráha od druhého posunu kdekoliv navštívila vnější patro, existovala by po sobě jdoucí dvojice vnějších bodů X, Y, kde X má aspoň jeden a Y aspoň dva předchozí posuny. Následující bod Q musí ležet uprostřed nad Y. Nad X leží bod D.

    druhé vnější patro                  Z ─ W
                                        │   │
    střední patro               D ····· Q   V
                                │       │
    první vnější patro          X ───── Y

Obrázek znázorňuje časové kroky X → Y → Q a dále vynucené Q → Z → W → V. D leží nad X a V pod W. Vodorovný směr Z → W je zatím neznámý. Tečky znamenají fyzické sousedství.

1. X využívá všechny své směry, takže D nese výsledek z L. Q jej nesmí použít pro svých deset nutných sousedů, protože výsledky v R jsou jiné. D je proto **jediný vynechaný směr Q**.
2. Dvě hrany od Y je přesně 46 pozic. Jde o 45 dvojic různých směrů a jeden dvojitý svislý krok. Sousedé X a Q kromě Y pokrývají 18 z nich, včetně společného D započteného jen na straně X. Zbylých 28 jsou úhlopříčky mezi osmi vodorovnými směry úprav z Y. Všechny musejí nést dvojité úpravy.
3. Nechť U je kterýkoliv z osmi sousedů po úpravě z Y. Jeho časový posun má výsledek z E(Ty). Nemůže to být Y ani úhlopříčka kvůli sudosti, ani soused X kvůli L. Zbývá přesně jediná možnost, **svislé spojení nad U**. Těchto osm míst tedy zabírá všech osm úprav u Q. Kromě nich má Q souseda Y a vynechává D. Následující posun z Q musí pokračovat svisle až na protější kraj do Z.
4. Ze Z zbývá pro čas jedině vodorovný krok do W. Z W se musí vrátit kolmo do prostředního patra do V. Q a W jsou nyní časoví sousedé kolem Z. Znovu mají disjunktní požadavky. V je nutný soused W a současně fyzický soused Q. Proto ho Q musí vynechat. **Tedy V = D.** Jenže V nese T³y, což není v L. Od T⁻²y se liší periodou a od úprav T⁻¹y sudostí.

Tím je návštěva vnějšího patra po alespoň dvou posunech vyloučena.

## 4. Proč nestačí vyhradit prostřední patro času

Rozvrh r = {0, 1, 2, 3} je vhodný a všech osm jeho úprav také. Tuto vlastnost má 32 rozvrhů. Vytvořme r a posuňme osmkrát. Předchůdce, dosažený bod S a následník musejí být všichni uprostřed. Dva z devíti vodorovných směrů jsou tím zabrané pro čas. Alespoň jedna úprava tedy vyjde svisle ven.

Po takové úpravě s výsledkem u musí první časový krok jít vodorovně. Jediný svislý návrat by vedl do S a změnil by počet značek. Po druhém posunu už víme, že bod musí ležet uprostřed. Je tedy vodorovným sousedem S. Jeho rozvrh T²u se od r liší alespoň na třech místech a má jinou sudost. Nemůže být žádným z deseti potřebných sousedů S.

Ztrátou tohoto vodorovného směru zbývá jen šest vodorovných úprav. S musí použít **obě** svislé úpravy. Každá z nich vynutí jiného nepoužitelného vodorovného souseda, protože T² je prosté zobrazení. S má 11 sousedů, potřebuje 10 a už ztratil dva. Spor.

## 5. Účet za šířku okna

Předěly na jedné přímce musí ležet za sebou. Při společném minimálním polovičním odstupu m stojí kᵢ předělů na ose i aspoň kᵢ² m² v součtu čtverců poloměrů. Pro W = Σ kᵢ² vyjde z nejrovnoměrnějšího rozdělení nejméně dvanácti předělů tento výsledek. Každý pár počtů lišící se o dva či víc by šlo vyrovnat a tím součet čtverců snížit.

| Aktivní přímky, nejméně jedna s třemi polohami | Nejlevnější rozdělení předělů podle meze | W alespoň | Nutné E při η = 1 |
|---|---|---:|---:|
| 9 | 6 × 1 a 3 × 2 | 18 | 323,7632 |
| 10 | 8 × 1 a 2 × 2 | 16 | 287,7895 |
| 11 | 10 × 1 a 1 × 2 | 14 | 251,8158 |
| 12 a více | m os, na jedné přinejmenším dva | m + 3 | 269,8026 nebo více |

Poslední sloupec je nutná dolní mez z rozlišení **pouhé dvojice** při jediném odečtu celé budoucnosti, v jednotkách E = Σ A²/2. Počítá W [Q⁻¹(10⁻⁹)]²/2, bez tepelné výchylky. Dávám i soupeři s nerovnými rozestupy možnost nejlepšího společného rozhodnutí. Jedenáct samostatných dvojic splní stejný cíl při E ≈ 223,591. Pro srovnání je sdílené okno experimentu 260.

- Deset os a W = 16 skutečně jde. Osm dvoupolohových drah nese obsazenosti a dvojice třípolohových drah obíhá okraj čtverce 3 × 3. Tím je dosaženo i přesně 12 předělů.
- Jedenáct os a W = 14 jde při více fyzických polohách pro stejný význam. U jedné značky rozlišuj „uprostřed“ od „na kraji“. Při odchodu ze středu vyber kraj podle sudosti právě platné polohy času. Totéž původní chování tak navštíví oba kraje.
- Pro devět os je W = 18 pouze dolní mez. Konstrukce [Reliéf](DUKAZ.md) má W = 457. Zde se nedokazuje možnost devíti krátkých drah. Už samotná mez ale vylučuje jedno spolehlivé úplné pozorování za uvedených podmínek.

Výpočet [rigidity.py](rigidity.py) bez vnějších knihoven ověřuje všechny konečné předpoklady důkazu včetně 1 536 bodů, 36 864 vodorovných dvojic, 9 216 rozložení mezi patry, 82 944 protějších zatáček a 27 648 příkazů konstrukce s W = 14. [Výstup](results/rigidity.json) obsahuje také seznamy vhodných rozvrhů. Obecnost pro libovolně dlouhou minulost plyne z argumentu výše. Důsledek pro skutečný difuzní pohyb rozebírá [mez materiálu](HMOTA.md).
