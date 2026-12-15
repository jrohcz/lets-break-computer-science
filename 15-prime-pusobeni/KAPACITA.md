# Jediné místo pohne břemenem

Po [zkoušce citlivosti](JAMKA.md) jsme změnili přijímač. Už po něm
nechceme téměř přesně vyvážit síly desítek tisíc částic. Umístíme
jednu pohyblivou hladinu do energetického pořadí ostatních. Její
obsazení určuje směr působení. Jde o fyzikální prahový prvek. Hranice
je vestavěná do počtu dostupných míst.

## Příklad s osmi částicemi

Chceme pohyb doprava při alespoň pěti shodách. V přijímači jsou tři
levnější pevná místa, pak jedno pohyblivé a čtyři dražší pevná místa.

| Shod | Zbude pro přijímač | Pohyblivé místo | Tah |
|---:|---:|---|---|
| 4 | 4 | obsazené | vlevo |
| 5 | 3 | volné | vpravo |
| 6 | 2 | volné | vpravo |

Pátá shoda uvolní pohyblivé místo. Pohyb zajišťuje předpětí, které
při obsazení přemůže jedna částice. Žádné měření počtu ani časovaný
příkaz k přepnutí nejsou potřeba. Zátěž se pohybuje už během výměny
částic, kdy smí dočasně zamířit i na nesprávnou stranu.

## Uspořádání

Zachováme n částic, obsazení nejvýš jedna na hladinu, lázeň a pohyb
z [první varianty](PRENOS.md). Pro výklad označíme pět skupin podle
rostoucí energie. Pozice energetických pásem zajišťuje matice a pevné
vazby. Zařízení nepotřebuje znát F ani řadit vlastní hodnoty.

| Skupina | Počet hladin | Energie při hladké dráze |
|---|---:|---:|
| Dolní pás prvního tělesa | F | ≤ −168 |
| Levná pevná místa přijímače | n−K | −108 ± 1 |
| Pohyblivé místo přijímače | 1 | h(u) od −48 do 48 |
| Drahá pevná místa přijímače | K−1 | 108 ± 1 |
| Horní pás prvního tělesa | n−F | ≥ 168 |

Volíme D = 28, h = 96(u−½). Pro [tvarovanou vazbu](JAMKA.md) volíme
D = 43, pevné skupiny na ±196 s odchylkou nejvýše jedna a h od −136 do
136. Obě volby drží jednotlivé skupiny nejméně 59 od sebe. Uvnitř
skupiny takový odstup nepotřebujeme.

Je-li pohyblivá hladina obsazená p = 1, jinak p = 0. Pohybová část
energie je V(u) + (p−q) h(u), kde q = ½ je předpětí. Při správném
rozdělení je p = 0 právě když F ≥ K. Působí síla

    −V′(u) + (q−p) h′(u).

Na hladké dráze přijmeme i relativní chybu q až 1/12 v obou směrech.
To znamená q od 11/24 do 13/24. I tehdy zůstane tah ve správném směru
aspoň 44. Tvarovanou vazbu posuzujeme s přesným q, při němž stačí
předchozí výpočet pro tah 48.

### Co jsme museli přidat

Každá dvojice hladin z různých těles a navíc každá dvojice uvnitř
přijímače umožňuje výměnu podle stejného zákona s ν = 1. Přímé
výměny uvnitř prvního tělesa nevyžadujeme. Tím připouštíme až
n² + n(n−1)/2 párů. Silně potlačené přechody, výběrová pravidla,
nedostatečné promíchání nebo ochlazování by mohly návrh vyřadit.
Příklad rovnoměrného překryvu z první varianty tyto rychlosti
pro nový přijímač nedokládá.

## Konečný čas bez předpokladu rovnováhy

Použijeme stejnou chybu L = a+b pro první těleso jako v [přenosu](PRENOS.md).
Její souhrnná rychlost klesání při přeskocích směrem dolů je aspoň L.
Přidáme chybu Y.

* Při F ≥ K je Y počet částic ve skupinách 3, 4, 5. Ve druhé skupině
  je nejméně Y−a volných míst, protože celková kapacita prvních dvou
  skupin je aspoň n. Každá z Y částic smí spadnout do kteréhokoli z nich.
* Při F < K je Y počet volných míst ve skupinách 1, 2, 3. Jejich celková
  kapacita je nejvýše n. Ve skupině 4 je tedy aspoň Y−b částic. Každá
  smí spadnout do kteréhokoli z těchto volných míst.

Přeskoky z kopce Y nezvyšují. Jejich souhrnný příspěvek k rychlosti
poklesu Y je aspoň max(0,Y−L), protože pro Y ≥ 1 platí
Y max(0,Y−L) ≥ max(0,Y−L). Při Z = 4L+Y je dohromady zaručeno

    4L + max(0,Y−L) ≥ (4/5) Z.

Pokud Z = 0, je správný celý počet v prvním tělese i obsazení
pohyblivé hladiny. Přeskok uvnitř téže skupiny na Z nic nezmění.
Opačné přeskoky mezi skupinami mohou zvýšit Z nejvýše o 5,
jejich souhrnná rychlost nepřesáhne 2n² exp(−59). Zpočátku Z ≤ 5n.
Pro střední hodnotu stačí řešit nerovnost

    d E Z / dt ≤ −(4/5) E Z + 10 n² exp(−59).

Ke střední hodnotě ve 48. jednotce přidáme riziko dalšího vzestupného
přeskoku v poslední jednotce. Riziko nesprávného obsazení kdykoli v této
poslední jednotce shora omezuje

    5n exp(−4·48/5) + (29/2) n² exp(−59).

Přičtením [meze chyby pohybu](PRENOS.md) dostáváme pro n = 32 768
a libovolný vstup v čase 49 následující horní meze společného selhání.

| Situace | Horní mez |
|---|---:|
| Hladká dráha či tvarovaná vazba při přesném předpětí | 4,12 × 10⁻¹¹ |
| Hladká dráha i při relativní odchylce předpětí o 1/12 | 2,83 × 10⁻¹⁰ |

## Dvě konkrétní poruchy

**Chybějící místo.** Při F = K a K < n přesuneme jedinou levnou pevnou
hladinu přijímače mezi drahé. I při nejnižší energii se pohyblivá
hladina obsadí a tah se obrátí. Přesný počet v prvním tělese přitom
zůstane správný. Tuto poruchu [zkoušíme přímo](kapacita.py).

**Pomalý kontakt.** V obou variantách vezměme F = n, v prvním tělese
jedinou volnou dolní hladinu, v přijímači jedinou částici. K dokončení
zbývá právě jeden možný skok mezi tělesy s intenzitou ν. Změny uvnitř
přijímače tuto intenzitu nemění. Dojde-li mezitím k jinému přeskoku
mezi tělesy, první takový skok musí být proti spádu. Při zpomalení
všech kontaktů na ν = 1/10 je pravděpodobnost, že k přenosu do času
49 nedojde, alespoň exp(−4,9) − 49ν n² exp(−59) > 0,0074.
Samotnou energetickou mezerou tedy časový požadavek nezachráníme.

Při přesném počtu volných míst se tento přijímač obejde bez sčítání
sil všech částic. Stále rozlišuje dvě možnosti obsazení jednoho místa.
Fyzikální rozlišení tu přímo mění pohyb. Informace o výsledku nezmizela.
