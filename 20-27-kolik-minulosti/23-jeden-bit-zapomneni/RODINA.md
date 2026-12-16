# Kolik poloh je třeba k zapomenutí cesty

Pro každé r ≥ 2 vezměme N = 2ʳ rozlišitelných možností. Stačí, že pro každou dvojici existuje pozorování, které je odliší. Různé dvojice mohou mít různé svědky. Každý požadavek vybere libovolnou z možností. Před dalším požadavkem ji musí jít správně číst. Každý výběr smí změnit nejvýše jeden uložený bit. Zápis mezi událostmi zahrnuje vše, čím stroj později ovlivní chování. Nezapočítáváme pevné zapojení, momentální vstup ani výpočet před ustálením.

**Přesné minimum je N − 1 bitů.** Požadujeme-li navíc jediný pevný konečný seznam běžných voleb, který pošle všechny dosažitelné zápisy do téhož zápisu, je přesné minimum **N bitů**. Mezilehlé cíle se smějí lišit a musejí být po každé volbě správně čitelné. Vysílač zná seznam, zařízení nikdy nedostává index ani zvláštní signál. Pro N = 2 je jediný bit už sám jednoznačný, pro N = 1 není třeba nic.

## Nutnost

Každý dosažitelný zápis má nejméně N − 1 odlišných dosažitelných sousedů. Každý jiný cíl totiž musí dostat jiný zápis než současný a než kterýkoli další cíl. V méně než N − 1 bitech to nejde.

Je-li míst právě N − 1, všechna sousední slova jsou dosažitelná. Postupnými kroky se tedy dostaneme do celé krychle. V každém bodě se včetně středu objeví každá ze všech N možností právě jednou. Cíl totožný s dnešním ponechá stav na místě. Přechod do jiné barvy vynutí konkrétního souseda. Z něj je zase původní slovo jediným sousedem s původní barvou. Přechod z jedné barvy do jiné je proto prostý na celé původní barvě. Zpětný přechod je jeho inverzí.

Stejný seznam požadavků tudíž nikdy nesloučí dva různé zápisy téže barvy. Takové zápisy existují, protože 2^(N−1) > N. Důkaz používá jen počet sousedů a rozlišitelnost barev, bez předpokladu lineárního čtení.

## Postačující počet

S N − 1 místy označíme souřadnice všemi nenulovými r-bitovými čísly. Barvu a určí XOR označení zapnutých míst. Pro cíl t otočíme místo a XOR t. Nula v označení pohybu znamená klid. Tím je první výsledek úplný.

Nyní přidáme místo b s vlastní interpretací. Použijeme pořadí gᵢ = i XOR ⌊i/2⌋ pro i = 1,…,N−1. Obsahuje všechna nenulová čísla právě jednou, protože ze zápisu g lze postupně obnovit i od nejvyššího bitu. Dvě sousední čísla v tomto pořadí se liší právě v jednom bitu. Při zvětšení i o jedna se totiž převrátí celý nejnižší souvislý úsek bitů, který po XOR s vlastním posunem zanechá jediný rozdíl. Funkce f posouvá nenulová čísla cyklicky o jedno místo dopředu a nechává nulu na místě. Nemusí být lineární.

Výsledkem čtení je a pro b = 0, případně f(a) pro b = 1. Pravidlo pro běžnou volbu t zní následovně.

- Dole (b = 0) při a ≠ 0, t = f(a) a vypnutém místě **t** otoč pouze b. Jinak otoč a XOR t.
- Nahoře (b = 1) při a = t = 0 otoč pouze b. Jinak otoč a XOR f⁻¹(t).

V obou zvláštních případech se mění jen čtení, v ostatních jen jeden sčítanec v XOR, případně žádný. Výsledek je vždy t.

## Jediný seznam pro všechny zápisy

Dvě nuly dostanou jakýkoli zápis dolů se součtem a = 0. Teď bereme pozice t = gᵢ v sestupném pořadí indexu i a přeskočíme všechny mocniny dvou. Začínáme tedy vždy s i ≥ 2. Položme s = gᵢ₋₁. Hodnota d = s XOR t je mocnina dvou. Proveďme čtyři běžné požadavky **s, t, 0, 0**.

| Místo t na začátku | Otočená místa po řadě | Konec |
|---|---|---|
| 1 | s, d, t, žádné | t zhaslo, součet je 0, b = 0 |
| 0 | s, b, s, b | vše beze změny |

Volba druhého kroku se řídí bitem t, protože první krok se dotkl odlišného místa s. Vyšší již vyřízené pozice zůstávají nedotčeny. Místo s leží dříve a d je jedna z vynechaných mocnin dvou. Po poslední čtveřici zůstanou jen mocniny dvou. Jejich XOR je nula jedině při samých nulách. Stačí tedy **2 + 4(N − 1 − r)** obyčejných voleb. Nejkratší seznam tím neurčujeme.

## Dosažitelnost a kontrola

Trojice míst {s,d,t} mají nulový XOR a každá přináší vlastní poslední místo t. Každý spodní zápis se součtem nula lze zredukovat výše popsaným sestupem a je tedy součtem takových trojic. Z nulového součtu lze trojici přičíst požadavky t, s, 0. Druhý krok nevyvolá přechod nahoru, protože cyklus má délku alespoň tři a f(t) ≠ s. Nahoře lze totéž udělat s f(t), f(s), 0. Z úplné nuly se nahoru s prázdným spodkem dostaneme volbami 1, f(1), 0. K libovolnému požadovanému spodnímu zápisu nejprve přičteme místo jeho součtu, připravíme tím určený zápis s nulovým součtem a poslední volbou přidané místo opět otočíme. Při nulovém součtu tento poslední krok vynecháme. Dostaneme tedy jakýkoli fyzický zápis pouze běžnými volbami.

[Nezávislá realizace](family.py) prošla pro N = 4, 8, 16 postup přípravy i zapomínání ze všech 16, 256 a 65 536 slov. U N = 32 až 1 024 ověřila všechny místní trojice a šestnáct počátků na každou velikost. [Výstup](results/family.json) rozlišuje úplné a výběrové kontroly. Obecné tvrzení stojí na důkazu.

Na fyzickém Lenovu jsme měřili jinou konstrukci pro N = 64. Tam se rozhoduje podle místa d a pořadí vytváří lineární permutace. Obě konstrukce mají stejnou délku seznamu i počet míst. Funkce f a konkrétní seznamy jsou odlišné.
