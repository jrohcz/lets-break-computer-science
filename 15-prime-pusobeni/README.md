# 15 · Může výsledek rovnou pohnout dalším tělesem?

**Ano, v konkrétním modelu.** Jediné místo v přijímači rozhoduje o směru
síly podle toho, zda je obsazené částicí. První soustava přitom drží
úplný počet shod. Nikde mezi oběma tělesy ho nemusíme změřit, zaokrouhlit
ani předat jako povel. Přenos závisí na přesné kapacitě, energetických
mezerách a možnosti výměny částic. Jde o výpočet a simulaci, bez
laboratorního měření.

[Česká ukázka pro osm částic](tah.html) · [Původní plán](PLAN.md) ·
[Dodatečná předpověď](DODATEK.md) · [Záznam kontrol](vysledky.txt)

## Pokus na osm míst

Otevři si místní kopii souboru `tah.html`. Nastav pět shod a pak
přesuň jedno levné místo mezi drahá. Počet částic v prvním tělese
zůstane pět. Táhlo se vydá opačným směrem. Stačí sledovat oranžové
místo. Přímé působení může selhat i při správném přenosu počtu.

Ukázka hledá nejnižší energii v prostřední poloze táhla. Tři podmínky
každého sloupce mění diagonálu matice. Vlastní hladiny hledáme půlením
intervalu s počítáním záporných pivotů. Obsazujeme osm nejnižších
hladin obou těles. Směr síly určí obsazení pohyblivého místa. Samostatný
výpočet počtu shod slouží pouze ke kontrole. Tento postup v prohlížeči
simuluje výsledek. Vlastní fyzikální model níže používá místní změny
obsazení v čase, žádné řazení hladin.

## Co vedlo ke změně

[Předchozí pokus s vlnami](https://github.com/jrohcz/lets-break-computer-science/tree/8723d3b099dfdddf89d2a545cebd74bb737bc7b0/05-from-physics/resonance)
ukázal, že spektrum může obsahovat přesný počet. Označme ho F.
Použitý přijímač jej skutečně dopočítával ze 48 způsobů buzení a 57
časových vzorků. Šlo o jeden dostačující postup. Nepotřebnost jiných
postupů ani nutnost právě 2 736 vzorků jsme nedokázali.

V aktualizaci [f23d4140](https://github.com/jrohcz/lets-break-computer-science/commit/f23d41402cf374a92e8d91b3c0a9f43f7a8863b8)
jsou pro pokračování podstatné zejména tři věci.

1. [Kalendář](../13-calendar-from-behavior/CTI.md) ukazuje, že požadované
   chování a omezení pohybu jsou dva různé předpoklady. Plný počet
   a působení při překročení hranice proto hodnotíme odděleně.
2. [Dvě role jedné polohy](../14-state-geometry/VYBER.md) ukazují, jak
   natočení samo zaměří signál. Zde obsazení jednoho místa samo mění sílu.
3. [Tvar jamky](../14-state-geometry/TVAR.md) a
   [zachycení částice](../14-state-geometry/ZACHYCENI.md) ukazují rozdíl
   mezi stabilitou a včasnou změnou. Přebíráme jejich profil a zkoušíme,
   zda se břemeno pohne i proti němu.

## Přímé spojení ve třech krocích

| Konstrukce | Co působí na druhou soustavu | Výsledek a cena |
|---|---|---|
| [Připojení k okrajům](PASIVNI.md) | Vlny včetně všech odrazů a zpětné vazby | Jedna změna může zůstat pod rozlišovací mezí i pro přímo připojené pasivní těleso. |
| [Součet sil](PRENOS.md) | Každá z přenesených částic přispěje k tahu | Zachová F, ale kolem poloviny rozsahu může už odchylka předpětí asi 31 miliontin otočit směr. |
| [Přijímač s pevnou kapacitou](KAPACITA.md) | Sílu mění obsazení jediného pohyblivého místa | Na hladké dráze snese relativní odchylku předpětí ±1/12. Vyžaduje správný počet pevných míst a další přechody. |

Pro druhý a třetí krok měníme fyzikální předpoklady. Ponecháváme
původní spektrální úlohu, přidáváme n částic s nejvýše jednou
na stav a tepelnou výměnu napříč oběma tělesy. V každém okamžiku
pohyb mění energie přijímače a obsazení zpětně mění pohyb. Závěr
pro pasivní vlny tím zůstává v platnosti.

**Zkouška na 32 768 místech je analytická.** Pro každé počáteční
rozložení správného celkového počtu částic a libovolnou výchozí polohu
dostáváme u kapacitního přijímače na hladké dráze při odchylce předpětí
do 1/12 pravděpodobnost nesprávného počtu nebo nesprávné strany v čase
49 pod 2,83 × 10⁻¹⁰. Čas je v jednotkách difuze. Vstupy se po dobu
zkoušky nemění. Nejde o nulovou chybovost ani záruku na celou dobu života.

## Proč správný výsledek nemusí pohnout břemenem

Vezměme [jamku z pokusu 14](JAMKA.md). Pokud je třeba vyjet z opačného
dorazu při nejslabším správném tahu, původní přímá vazba selže i při
správném rozdělení částic na začátku. Do konce pokusu je šance na
úspěch menší než 0,036 %. Vazba řízená samotným tvarem dráhy umí tuto
překážku odstranit. Pro obousměrnou záruku okamžitého tahu 48 musí za
daných předpokladů obsadit energetické rozpětí alespoň 272 místo 96.
Odvozený profil této meze dosahuje. Vyžaduje také zvětšit odstupy pásem.

## Co jsme neodstranili

- Tři nezávislé vstupní podmínky pro každé místo, jejich fyzické přiřazení
  a držení, přípravu přesně n částic a pevné nastavení požadované hranice.
- Rozlišitelné obsazení hladin, prostorově rozloženou vazbu, přenos
  energie do lázně a čas na výměnu. Pohyblivá hladina je sama
  dvoustavová. Zátěž je součástí společné energie.
- Požadavek na výstup. Pokud má člověk uvidět číslo, potřebuje
  samostatný odečet. Táhlo řeší následný fyzický úkol, číslo neukazuje.

Výměnné rychlosti, rušení, proveditelnost konstrukce a spotřeba nejsou
změřeny. V novém nosiči není prokázána výhoda oproti počítači. Přímé
spojení by v laboratoři vyžadovalo nejprve ověřit obsazovací omezení,
překryv módů, rychlosti oběma směry a změny energie s polohou pod zátěží.

## Jak kontrolu zopakovat

Pro racionální meze a počty případů stačí Python 3. Pro společnou
simulaci potřebujeme i NumPy a SciPy. Použité verze jsou 3.12.14,
2.3.5 a 1.17.0. Spuštění z této složky nepotřebuje síť.

    python3 -B meze.py
    python3 -B kapacita.py
    sh overit.sh

Poslední příkaz spouští i oba předchozí. [Meze](meze.py) používají
jen zlomky, dolní Taylorovy odhady exponenciály a π < 22/7.
[Kontrola kapacity](kapacita.py) projde 81 536 skupinových obsazení
do n = 12 a 144 případů poruchy kapacity. [Nezávislá simulace](kontrola.py)
kontroluje přímo spojenou vlnovou soustavu a řeší časový vývoj pro
tři částice v šesti hladinách. Zahrnuje všech 20 rozmístění částic a
odrazivou dráhu. Diskretizuje tepelnou difuzi přechody s poměrem
Boltzmannových vah a použije implicitní Eulerův krok. Zkouší 80 dílů
dráhy a 196 časových kroků, poté 160 dílů a 784 kroků. Počet shod
ani cílová strana do generátoru nevstupují. Polovinu hmotnosti ve středu
přidělujeme každé straně. Zaokrouhlená jednička v [záznamu](vysledky.txt)
neznamená dokonalou spolehlivost. Mez pro velkou soustavu pochází z
důkazu, nikoli z extrapolace této simulace.
