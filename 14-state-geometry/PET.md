# Pět pohyblivých prvků vynutí ukazatel času

Může se při posunu kalendáře v každém okamžiku pohnout úplně jiný prvek? U nejmenšího uspořádání z přímek a kruhů jde překvapivě daleko dojít jen z požadavků na chování. Tato část vznikla po prvním porovnání kandidátů.

**Věta.** Mezi libovolnými pěti konečnými přímkami a kruhy existuje řešení právě tehdy, když lze prvky uspořádat tak, že

- jeden je kruh s počtem poloh dělitelným osmi,
- zbývající čtyři jsou kruhy s počtem poloh dělitelným čtyřmi.

Navíc je v každé časové poloze každý ze čtyř kruhů vyhrazen dvojici míst. Další časová poloha přetočí celý význam o jedno místo. Požadujeme jen [původní službu](DUKAZ.md), libovolný počet podob rozvrhu a nejvýše jeden pohyb do sousední polohy. Jednotlivé značky, dělení rolí, periodu interního pohybu ani samostatný čas jsme nepředepsali.

## 1. Kde se nesmí časová dráha ohnout

Obsaď dvě sousední místa a od té chvíle už jen posouvej čas. Sleduj úsek pěti po sobě jdoucích poloh. V prostřední je třeba obsazeno {0,1}. Každá vnitřní poloha na této dlouhé cestě má přesně deset fyzických sousedů. Osm využívají různé úpravy. Další dva jsou předchozí a následující poloha. Pět prvků nabízí nejvýše deset směrů. Žádné volné sousedství tedy nezbývá.

Podívej se na dva sousedy prostřední polohy v čase. Jejich ostatních devět sousedů na každé straně se překrývat nesmí.

| O okamžik dřív | O okamžik později |
|---|---|
| Obsazeno {1,2} | Obsazeno {7,0} |
| Osm možností změnit jedno místo | Osm možností změnit jedno místo |
| Ještě dřívější {2,3} | Ještě pozdější {6,7} |

Rozvrhy {1,2} a {7,0} se liší ve čtyřech místech. Jednou úpravou z každé strany nedosáhneme stejného výsledku. Zbylé dva konce jsou různé a mají sudý počet značek.

Kdyby se dva po sobě jdoucí časové kroky odehrály na různých osách, šly by jako geometrické pohyby provést i v opačném pořadí. V prostoru existuje čtvrtý roh čtverce. Byl by sousedem obou prostředních sousedů. Oba už musí využívat všechny své směry, takže tomuto rohu by byly předepsány dva odlišné rozvrhy. Spor. Nežádáme, aby skutečné příkazy šly obracet.

Čas proto po úvodním úseku pokračuje po jediné ose. Obrat zpět by vrátil předchozí polohu, a tím i její rozvrh. Konečná přímka by skončila. Na kruhu se po oběhu musíme vrátit ke stejnému rozvrhu. Jeho perioda je osm. **Našli jsme celý kruh s délkou dělitelnou osmi.**

## 2. Proč teď potřebujeme všechny příčné polohy

Při pevném nastavení ostatních prvků nazveme všechny polohy na právě nalezeném kruhu jednou řadou. Máme celou dosažitelnou řadu, v níž se počet značek při každém kroku zachová. Pro následující argument stačí stejná sudost tohoto počtu.

Na každém bodě řady mají oba sousedé podél ní tutéž sudost. Přepnutí místa sudost vždy změní. Všech osm ostatních směrů tedy musí být použitelných, každý pro jinou úpravu. Dostaneme všechny sousední řady, opět celé, s opačnou sudostí. Postup můžeme opakovat i u zcela plného nebo prázdného rozvrhu. Ve čtyřech příčných souřadnicích dojdeme do každé polohy. Kdyby byla některá z nich přímka, na jejím konci by chyběl jeden směr. **Všechny čtyři příčné prvky jsou kruhy a celý součin je dosažitelný.**

## 3. Proč se značky sdružují právě do dvojic

Zastavme se u jedné polohy času. Každou příčnou hranu označme místem, jehož obsazenost změní. V jednom bodě se všech osm označení liší. Když obejdeme čtverec na dvou různých osách, musíme po návratu dostat stejný rozvrh. Každé místo tedy změnilo obsazenost suděkrát. Sousední strany čtverce jsou různé, proto **protilehlé mají stejné označení**.

Posun po jiných osách tedy nezmění označení dané hrany. Na každé ose záleží jen na její vlastní poloze. Souřadnice lze volit nezávisle, takže dvě osy nemohou používat stejné označení ani v různých místech. Každá potřebuje nejméně dvě možná označení. Čtyři osy si tak rozdělí osm míst přesně po dvou. Na kruhu se obě označení střídají. Po oběhu se každé musí použít suděkrát. **Délka každého ze čtyř kruhů je dělitelná čtyřmi.**

Naopak takové kruhy stačí. Dvojice obíhají čtyřmi podobami podle [konstrukce Mix](DUKAZ.md) a delší kruhy mohou stejný vzor opakovat. Časový kruh používá opakování po osmi. Na konstantách je dovoleno zůstat stát.

## 4. Je sousední časová vrstva opravdu otočením celé předchozí?

Vraťme se do výchozí časové řady a přepněme jedno místo. U souseda v příčném směru jsou všechny příčné kroky opět úpravy. Potřebný posun času zachovává počet značek, musí proto vést podél časového kruhu. Směrem dozadu to nejde. Tamní rozvrh je jednou úpravou předchozí podoby jádra, zatímco správný výsledek je jednou úpravou následující podoby jádra. Tyto možnosti se podle prvního kroku vylučují. Dopředný soused tedy opravdu představuje časové otočení upraveného rozvrhu.

Mezi každými dvěma po sobě jdoucími vrstvami známe správné otočení na bodě původní řady i na jeho osmi příčných sousedech. Tím známe i otočení všech označení hran z tohoto bodu. Na každé příčné ose se střídají právě dvě označení a nic dalšího o nich nerozhoduje. Stejná souvislost se proto rozšíří po všech příčných hranách. Známe-li rozvrh v jednom bodě a změny po cestě, známe jej všude.

To určuje význam vrstev. U rozvrhu s krátkou periodou mohou směr či nehybnost některých skutečných příkazů zůstat volitelné. Z důkazu neplyne konkrétní tvar řídicí elektroniky.

## 5. Co stojí pět prvků u skutečného odečtu

Každá taková sestava má alespoň 4⁴ · 8 = 2 048 dosažitelných fyzických poloh. Na všech obvodech potřebujeme rozlišit sousedy. Na časovém kruhu postačí k tomuto tvrzení původní řada s periodou osm. Na příčných kruzích má každá hrana význam úpravy.

Na kruhu s q polohami je nejmenší úhlový odstup nejvýše 2π/q, i kdybychom místa rozmístili nerovnoměrně. Při poloměru A je polovina nejkratší tětivy nejvýše A sin(π/q). Chceme-li zaručit odstup m, dostáváme

    Σ A² ≥ [4 / sin²(π/4) + 1 / sin²(π/8)] m² = (12 + 2√2) m².

V [modelu společného okna](MODEL.md) při Σ A² = 520 vyjde m ≤ 5,921806. Už jedna nutně rozlišitelná dvojice při jednotkovém šumu dává **nejhorší chybu ≥ 1,5921 × 10⁻⁹** při jediném odečtu celé budoucnosti. Výsledek platí pro přesné středy v izotropním gaussovském šumu. Platí také pro pravidelné kruhy, má-li úhlová výchylka stejné rozdělení v každé poloze daného kruhu a je nezávislá na ostatních prvcích. Kdyby pozorovatel předem znal náhodné pootočení, mohl by měření otočit zpět. Taková znalost mu může jen pomoci.

Požadavek 10⁻⁹ vylučuje všech pět prvků už nad η = 0,987328… při tomto okně. Ekvivalentní nutné okno při η = 1 je alespoň 266,7166 kBT. U pravidelných sinusových potenciálů platí navíc [mez držení](ZACHYCENI.md) pro Mix i pro každé takové delší uspořádání. Delší kruhy zdraží stejnou rozteč a počet únikových směrů zůstane dva. Zvětšením počtu poloh se potřebná tuhost pod mez Mixu nedostane.

**V pásmu η od 0,995 do 1,007 je tedy přesné minimum při spolehlivém úplném odečtu šest prvků** v této rodině přímek a pravidelných kruhů. [Kontrola](PRIMKY.md) ukazuje, že pět čtyřpolohových kruhů a jedna přímá dvojice stačí. Čtyři prvky nestačí už počtem směrů. Požaduje se nezávislý detektor se stejnou základní citlivostí a jediný pevný odečet. Místní dotaz, delší měření, nekruhová dráha nebo odlišný převod polohy jsou jiné úlohy.

Program [five.py](five.py) ověřuje místní předpoklady důkazu, všech 192 možných středů daného typu, označení čtverců a oba celé konkrétní příklady. [Výstup](results/five.json). Obecný výsledek o všech délkách plyne z důkazu výše.
