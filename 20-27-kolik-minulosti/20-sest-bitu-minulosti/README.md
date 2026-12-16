# 20 · Šest bitů minulosti

**Co smí stroj zapomenout, když člověk teprve rozhodne, jak bude pokračovat?**

Na Lenovu M92p jsme odstranili banku 64 variant vah velkou 147 906 560 bajtů. Po návratu ke stejným vahám jsme však nemohli zapomenout všechno, co se stalo před návratem. Při stejném textu potřebujeme podle povolené budoucí volby přesně **0, 1 nebo 6 bitů** o tom, jak jej stroj přečetl.

[Plán před měřením](PLAN.md) · [Přepínání](switch.inc) · [Výsledky](results/summary.json) · [Reprodukce](RUN.md) · [Čtečka bez modelu](reader.py)

## Jedna věta, dvě minulosti

Při zápisu se ven nevydává žádná odpověď. Model čte BOS a první slova z pokusů 18 a 19, včetně posledního slova bez tečky.

> Once upon a time, a little girl found a very old computer in a box

V jednom případě čte se sloupcem 0, ve druhém se sloupcem 28. Pak v obou případech používá sloupec 0 a nechá minulá K a V na místě. Až teď může člověk dodat jedno ID. Stroj má vydat ID s nejvyšším skóre po doplnění.

| Co člověk doplní | Původní 0 | Původní 28 |
|---|---|---|
| `.` | ` She` (316) | ` She` (316) |
| ` was` | ` miss` (1981) | ` very` (387) |

Jde o jednotlivé části textu ze slovníku. Syntaktická správnost věty ani kvalita příběhu není kritériem.

Všechny možné minulosti v této hře mají stejný veřejný text o 19 ID. Liší se jediným skrytým číslem `s` od 0 do 63, použitým při jeho čtení. Pro každou minulost sestavíme řádek odpovědí na povolené vstupy. Dva řádky se mohou dělit o stav právě tehdy, když se shodují v každém sloupci. Jedna různá odpověď stačí k tomu, aby bylo nutné minulosti rozlišit. Naopak u shodných řádků stačí poslat označení jejich třídy.

| Povolená budoucnost | Různých řádků | Přesné minimum ve zprávě | Chyb při přehrání pod nulou |
|---|---:|---:|---:|
| Pouze tečka | 1 | 0 bitů | 0 z 64 |
| 16 voleb z E19 | 2 | 1 bit | 14 z 1 024 |
| Každé ID 4 až 2 047 | 64 | 6 bitů | 1 171 ze 130 816 |

Počítáme nejhorší pevnou délku bez vedlejšího kanálu. Všechna veřejná pravidla včetně textu jsou na obou stranách předem stejná. Při dvou třídách například stačí příznak, jestli na ` was` následuje ` very`. U plného rozhraní je horní mez realizovatelná prostým přenosem čísla `s`. Z něj si příjemce přehraje minulost. Uložení tohoto čísla v bajtu používá dva výplňové bity. Tvrzení se týká informace ve zprávě, nikoli všech pamětí stroje.

Příjemce bez vah může místo přehrání použít [3 999 B veřejných pravidel](rules.e20). Na každý vstup je připravena nejčastější odpověď o 11 bitech. U výjimek přidáváme číslo otázky, odlišnou odpověď a 64bitovou masku minulostí. Různé masky téže otázky jsou disjunktní. Je to 2 044 × 11 + 110 × 86 + 11 bitů, zaokrouhlení na bajty a 4 B hlavičky. [Kontrola](make_rules.py) rekonstruuje všechna ID. Soubor neobsahuje slovník, čtečku ani obecný generátor dalších tokenů. Jeho velikost nepovažujeme za minimální.

## Kolikrát musíme pozorovat stroj, abychom určili původní číslo

Při každé otázce se vracíme do **stejného okamžiku po slově box**. Tohle je jiné počítání než délka zprávy. Odpověď je vstupem do rozhodnutí o další otázce. Nepřidáváme ji do příběhu.

Z 2 044 otázek jich 1 938 nerozlišuje nic, 102 má dvě odpovědi a čtyři mají tři.

- **Osm předem určených otázek stačí.** ID 61, 869, 459, 676, 461, 1447, 330, 1873 rozdělí řádky postupně do 3, 6, 12, 23, 36, 50, 59 a 64 tříd. Tato sada zahrnuje i části slov. Pro čtenáře je k dispozici také dvanáct celých slov `could, magical, finally, Mommy, enjoy, good, light, was, suddenly, care, of, feel`, každé s úvodní mezerou. U sady celých slov minimum netvrdíme.
- **Sedm předem určených nestačí.** Konstanty můžeme zahodit a stejné rozklady sloučit. Zbývá 100 různých dvojic tříd a 4 trojice. [Úplná kontrola](questions.py) projde všech 16 možností výběru trojic a doplní je dvojicemi v pevném pořadí bez permutací. Pokud po rozdělení zbývá k binárních otázek, skupina s více než 2ᵏ členy už nemůže být rozlišena. Ostatní větve prohledáváme do konce. Kontrola navštívila 7 378 uzlů, žádný úspěšný. Kratší řešení by šlo doplnit na sedm.
- **Při výběru podle odpovědí stačí šest.** [Strom](results/decision_tree.json) začíná ` could`. Pět minulostí rozliší čtyřmi otázkami, 19 pěti a 40 šesti. Všechny listy jsme znovu ověřili [na Lenovu](results/observe.jsonl). Párové rozhraní posílá tentýž dotaz dvakrát jako kontrolu opakovatelnosti, oba výsledky se musely rovnat.
- **Pět nestačí ani s volbou podle odpovědí.** Vynechme jen pro dolní mez minulosti 30, 33, 43 a 48. Na zbylých 60 mají všechny otázky kromě 61 nejvýše dvě odpovědi. V každé ze tří skupin podle odpovědi na 61 má strom hloubky pět pouze binární účinné volby. Ještě ostřejší je přímo spočítat listy. Na jednom průchodu může 61 účinně rozvětvit nejvýše jednou. Strom hloubky pět s jedním takovým větvením na každé cestě má nejvýše 3 × 2⁴ = 48 listů. To je méně než 60.

## Která fyzická práce zmizela

[Pokus 17](https://github.com/jrohcz/physics-to-silicon/blob/90fcd1bd4a344475f033e7d5e414ba033961b184/17-cortical-rup-silicon/payloads/zero_os_cortical_rup.c#L747-L765) kopíruje jeden trénovaný model a vytváří 63 přesně předepsaných odchylek. Tyto varianty mají stejnou architekturu a společný původ. Výsledek nelze přenést na 64 nezávisle trénovaných modelů.

Každý nenulový sloupec mění v každé ze šesti matic Wq bajty na pozicích 17s, 17s + 257, … podle pravidla `b → 242−b` pro b ≤ 242. Ostatní hodnoty ponechá. Druhá aplikace vrátí původní bajt. Stačí tak odvolat působení starého čísla a provést působení nového. Dvanáct změněných škál vždy počítáme z uložených původních hodnot, aby se nehromadilo zaokrouhlení. Do stejného sloupce se nepřechází žádnou změnou.

Z každého správně sestaveného sloupce tak dostaneme jiný. Základní stav je přesný, indukcí platí invariant po libovolné konečné posloupnosti. V [důkazu RUP](proof/involution.rup) kontrolujeme konkrétní zákon pro všech 256 hodnot jediného bajtu. Využili jsme z pokusu 17 kontrolu jednotkovou propagací. Provedla 511 kroků. Při změně druhého zobrazení na `242 → 1` selhal první krok. Nezávislá implementace v Pythonu dala stejný verdikt. Toto osvědčení nepokrývá překladač, desetinné škály ani celou síť.

Na Macu mini i Lenovu jsme porovnali **4 096 × 2 311 040 = 9 466 019 840 B cílových stavů na každém stroji**, bez rozdílu. Proti nule se v nenulových sloupcích liší 642 až 721 bajtů. Na Lenovu pak běžel druhý obraz, ze kterého byla definice banky při sestavení odstraněna.

| Co počítáme | Kontrolní obraz | Samostatný obraz |
|---|---:|---:|
| Pracovní kopie | 2 311 040 B | 2 311 040 B |
| Další banka | 147 906 560 B | 0 B |
| Původní škály a číslo | 48 + 4 B | 48 + 4 B |
| Celá alokační oblast od 64 MiB | 156 599 944 B | 8 689 672 B |
| Obraz PXE | 59 264 B | 57 472 B |

Číslo a škály jsou ve statických datech. Oblast zahrnuje i síťové buffery, prostor pro nahrání modelu, K a V, pracovní pole a důkazovou kontrolu. Rozdíl obsahuje 3 712 bajtů zarovnání. Nezjišťovali jsme trvalý pobyt konkrétních řádků v L3.

## Jakou cenu mělo přepnutí

M92p, jedno jádro Ivy Bridge, TSC přepočtené při 2 900 MHz, RAPL za pouzdro. Samostatná série 128 úplných kopií vyšla na medián 301,333 µs a 3 558 µJ za přepnutí. U 8 192 přepisů rozdílů to bylo 3,024 µs a 30,88 µJ. Délky jsou násobky 64, stejný krok je 7. Při párování vychází poměr časů 99,76. **Tento poměr platí pro samotnou výměnu.**

V reálném výpočtu jde o 64 po sobě jdoucích predikcí od BOS bez předčasného zastavení na EOS. První sloupec se mezi koly mění. Před měřením každého režimu je pracovní sloupec 0, příprava leží mimo časované okno. Pro přímé čtení se pracovní kopie nepoužívá. Jedno zahřívací a jedenáct promíchaných párových kol. V tabulce jsou mediány z jedenácti kol v µs na token.

| Tokenů do další změny | Přímé čtení z banky | Kopie při změně | Přepis na místě |
|---:|---:|---:|---:|
| 1 | 1 142,24 | 1 406,91 | 1 101,49 |
| 2 | 1 133,44 | 1 251,46 | 1 100,54 |
| 4 | 1 125,73 | 1 174,51 | 1 099,50 |
| 8 | 1 118,69 | 1 137,76 | 1 099,09 |
| 16 | 1 112,19 | 1 119,48 | 1 098,70 |
| 32 | 1 107,48 | 1 107,19 | 1 097,69 |
| 64 | 1 097,77 | 1 102,52 | 1 097,58 |

Při změně po každém tokenu mělo přímé čtení 11,29 mJ na token, kopie 14,26 a přepis 10,61. Při délce 64 obě rychlejší varianty vykázaly 10,60 mJ. V sedmi z jedenácti párových běhů bylo přímé čtení při délce 64 rychlejší než přepis. Všech 16 128 ID včetně zahřívání souhlasilo s Macem. Data zahrnují měřený úsek na CPU a cenu pouzdra, spotřebu ze zásuvky jsme neměřili. [Surové běhy](results/audit.jsonl)

## Co bylo ověřeno odděleně

Na [původním obrazu 17](results/e17.jsonl) se každá z 1 024 otázek pokládala po novém přehrání celého textu. Na [samostatném obrazu 20](results/sky.jsonl) se přehrál text pro každou minulost jednou. Každý dotaz přepisuje jen vlastní poslední pozici, předchozí K a V zůstávají stejné. Celá matice se shodovala s výpočtem na arm64, který používal plnou banku. Obě architektury sdílejí velkou část zdrojové aritmetiky. Pět referenčních příběhů s celkem 593 generovanými ID se shodovalo na obou obrazech E20. Porovnávali jsme ID odpovědí, přesnou shodu všech logitů netvrdíme.
