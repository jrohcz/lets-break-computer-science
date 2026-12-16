# 27 · Můžu si to ještě rozmyslet?

Věta je pořád stejná. Model pořád stejný. Jediná otázka pořád stejná. Po ` and farmer` vyjde **was**, nebo **had**? Když už se rozhodnutí nesmí měnit, stačí předat jediný bit. Když smím opravit kterékoli jedno rozhodnutí, potřebuji ve zprávě **14 bitů**. Když smím opravit dvě, potřebuji už **18 bitů**.

Co se změnilo? Člověk dostal možnost zasáhnout do minulosti. Zatím žádnou opravu neprovedl.

[Plán](PLAN.md) · [Důkazní data](results/proof.json) · [Původní model na Lenovu](results/original.jsonl) · [Předání a opravy](results/exchange.json) · [Ověření](RUN.md)

**[Celý přepočet šířek na 29 řádcích](jen_odpovedi.py)** potřebuje jediný [soubor odpovědí modelu](../24-kdy-zmizela-minulost/results/and-farmer.u16). Nečte žádný jiný výsledek experimentu.

## Hned na předchozím pokusu

V [pokusu 26](../26-jeden-okamzik/PREDANI.md) dorazily na Mac dva bajty `0E 03`. Znamenají číslo **782**. Za stejným číslem se mohlo skrývat šest různých cest. U všech šesti byla pro každé ze 64 možných dokončení zaručena stejná odpověď. Doplňme šest nul.

Zkusíme si přát něco nového. Nechám stejnou větu i stejnou otázku. Pouze se vrátím ke čtení slova ` box`. V obou případech se tehdy použila dvacítka. V obou ji teď vyměním za čtyřku.

| Původní historie | Zpráva v pokusu 26 | Před opravou | Po opravě stejného místa |
|---|---|---|---|
| 513 | `0E 03` | had | **was** (historie 512) |
| 2 571 | `0E 03` | had | **had** (historie 2 570) |

Příjemce dostal stejné dva bajty, stejných šest dalších voleb a stejný pokyn k opravě. Teď by musel vydat dvě různé odpovědi. Ani dokonalejší přijímač už ze zprávy nepozná, která patří člověku. Ve chvíli, kdy jsme minulosti sloučili, jsme zároveň rozhodli, které budoucí přání nebude možné splnit.

## Jedna oprava ještě nic neprozradí

Uvažujme nyní historie **8 a 9**. Liší se opravdu jen původní volbou u ` box`. Před opravou dávají obě ` was`. Zkusíme každou z osmnácti přípustných oprav zvlášť. Všech osmnáct výsledků je v obou případech ` was`. Zprávu proto můžeme pro jednu povolenou opravu poslat shodnou.

| Po sobě provedené změny | První historie | Druhá historie |
|---|---|---|
| Žádná | 8 → was | 9 → was |
| Přepnout ` girl` na pozici 8 | 1 032 → was | 1 033 → was |
| Ještě přepnout `er` na pozici 15 | 1 024 → **was** | 1 025 → **had** |

Poslední místo je závěr slova `computer` rozděleného slovníkem na ` comp`, `ut` a `er`. Text sám se nemění. Měníme, která ze dvou variant modelu danou část přečetla. Výsledek porovnáváme vždy s novým čtením celé změněné historie. U obou příkladů proběhla i kontrola na původním modelu na M92p, před výměnou obrazu.

## Kolik informace musí přežít

Vstupem je osmnáct voleb mezi 4 a 20, od `Once` po ` box`, popsaných v [pokusu 21](../21-ktery-okamzik-zmizel/README.md). Používáme všech 262 144 měření z [pokusu 24](../24-kdy-zmizela-minulost/results/and-farmer.u16). Při předání jsou už všechny volby hotové. Tazatel vidí nynější odpověď a pak odpověď po každé změně. Smí se zastavit kdykoli v povoleném rozsahu. Příkaz nese jen číslo pozice, svou předchozí hodnotu neprozrazuje.

Pro každou historii vypíšeme vše, co lze ještě získat. Dva stejné řádky se mohou dělit o stav, neboť stejná první změna nechá stejné odpovědi na všechna zbývající pokračování. U dvou různých řádků některá dovolená volba požaduje jinou odpověď. Počet různých řádků je tudíž přesným minimem počtu stavů při předání.

| Co ještě smím udělat | Odpovědí v porovnávaném řádku | Různých řádků | Nejméně bitů |
|---|---:|---:|---:|
| Jen odečíst výsledek | 1 | 2 | **1** |
| Navíc nejvýš jedna oprava | 19 | 10 832 | **14** |
| Navíc nejvýš dvě opravy | 172 | 134 948 | **18** |
| Opravovat bez omezení | celá množina dosažitelných změn | 262 144 | **18** |

Dvojí přepnutí téže pozice ji vrátí. Přepnutí dvou různých pozic vede ve kterémkoli pořadí do stejné historie. Pro úplnou kontrolu tedy stačí dnešek, osmnáct prvních změn a 153 dvojic různých míst. Mezivýsledek je již mezi osmnácti prvními změnami. Řádky jsme porovnali beze zkracování na otisky. Druhý výpočet začíná dvěma barvami a dál rozlišuje jen barvy po jedné další změně. Výsledky se shodují v zařazení každé historie.

Dvě opravy přesahují kapacitu sedmnácti bitů o 3 876 stavů. Osmnáct fyzických přepínačů uchová přímo původní volby a každá oprava pohne jediným z nich. Dvě opravy ještě nerozlišují všechny historie. Rozlišují jich dost na to, aby kratší pevná zpráva nestačila.

Pro jednu opravu přenášíme číslo řádku. [Pevný slovník](once.e27) má 10 832 řádků po třech bajtech. Při opravě vybereme potřebný bit a přejdeme do jednoho ze dvou už existujících řádků se samými stejnými odpověďmi. Žádné počítadlo navíc. V tomto zadání další opravu nikdo nepožaduje. Tazatel dodržuje počet dovolených oprav. Nepotřebujeme mu hlásit odmítnutí.

## Proč poznáme všechno z jediného lichého čísla

Označme výsledný bit při nastavení x jako f(x). Opravy dovolují převrátit libovolnou množinu pozic. Kdyby se dvě původní nastavení a, b nedala nikdy rozlišit, muselo by pro každou množinu změn z platit

```text
f(a XOR z) = f(b XOR z).
```

Zvolme d = a XOR b. Každé nastavení x pak dává stejný výstup jako x XOR d. Při různých a, b je d nenulové. Všechna nastavení se tedy dají rozdělit do dvojic bez jediného zbytku a uvnitř dvojice mají stejnou barvu. Počet odpovědí „had“ by byl sudý.

Jenže jsme jich naměřili **138 139**. Žádná dvě nastavení proto nesmějí být sloučena. Pro tuto část důkazu stačí jediný součet a pravidlo, co si člověk smí rozmyslet. Platí pro jakýkoli počet přepínačů s lichým počtem kladných odpovědí.

### Co to udělá s tvarem stroje

Zde se vracíme k [osmidílnému kalendáři 13](https://github.com/jrohcz/physics-to-silicon/tree/90fcd1bd4a344475f033e7d5e414ba033961b184/13-calendar-from-behavior) a [geometrii 14](https://github.com/jrohcz/physics-to-silicon/tree/90fcd1bd4a344475f033e7d5e414ba033961b184/14-state-geometry). S libovolně mnoha opravami a právě osmnácti uloženými bity je každá bitová poloha celého stroje obsazena jedním významem. Žádná historie nemůže mít dvě vnitřní podoby.

Pokud každý úkon smí změnit právě jeden bit, musí jít z každého stavu osmnáct různých směrů k osmnácti různým sousedům. Na počátku tím přiřadíme každému tlačítku jediný fyzický směr. U dvojice tlačítek musí obě pořadí vést do stejného stavu. Čtyři různá nastavení tedy tvoří čtverec i ve fyzických bitech. Protilehlé hrany každého takového čtverce mění týž bit. Přes všechny čtverce dojdeme od prázdného nastavení ke každému dalšímu. Opakování téhož tlačítka se vrací po téže hraně.

**Každé tlačítko proto ovládá vždy tentýž fyzický bit.** Volnost zůstala v přejmenování bitů a v tom, kterým směrem označíme nulu. V omezení na osmnáct bitů a jeden pohyb je vlastní přepínač u každého místa vynucený chováním. Teprve tady víme, kam má vést který povel. Předpoklad jediné vnitřní podoby by při větší paměti nebyl oprávněný.

## Může slovo ukazovat jediný uložený bit?

Rozlišme výstupní vodič, jehož hodnotu určuje společná poloha přepínačů, a lampu, která má být sama jedním trvale uloženým bitem. Oba způsoby ukazují člověku jedinou odpověď.

- **Osmnáct uložených bitů.** Libovolné očíslování musí pro libovolně mnoho oprav využít všechny jejich kombinace. Kdybychom při čtení vždy vynechali tentýž bit, všechna kladná nastavení by se opět dala spárovat. Dokonce i při postupném rozhodování, který jednotlivý bit přečíst dál, musí někdy přijít řada na všech osmnáct. Jinak má každá konečná větev alespoň jeden volný bit a sudý počet případů. To není časová mez pro souběžné vedení signálu.
- **Přímá lampa a nejvýš jeden pohyb.** Z historie 512 máme „was“. Úprava pozice 18 dá 513 a úprava pozice 16 dá 516. Obě ukazují „had“. Každá z voleb by musela pohnout lampou, takže po žádné z nich by nezbyl pohyb na cokoli jiného. Oba fyzické stavy by byly totožné. Po následné společné změně pozice 1 však potřebujeme jednou „was“ a jednou „had“. Nemožnost platí i s libovolně mnoha pomocnými bity.
- **Přímá lampa a nejvýš dva pohyby.** Osmnáct bitů nestačí už kvůli lichému počtu výsledků. Devatenáct stačí. Změní se příslušný přepínač a případně také lampa. Zde je devatenáct přesné minimum pro opakované opravy s přímým čtením uloženého bitu.

## Od odpovědí k zapojení

Vezměme dvojice barev pro poslední volbu. Jsou-li obě stejné, necháme přímo jejich společný výsledek. Jsou-li odlišné, vytvoříme dvoucestný výběr ovládaný polohou posledního přepínače. Všechny stejné dvojice zapojíme jen jednou. Pokračujeme zpátky až k první volbě. Vznikne **1 677 dvoucestných výběrů**. Celá síť mezi ustálenými polohami a výstupním vodičem je pevná. Všechny polohy jsou k dispozici současně. Žádná položka nenese pořadové číslo času, žádný registr se neposouvá po seznamu instrukcí.

| Sestavený návrh | Trvale uložené bity | Nejvíc změn na opravu | Čtyřvstupové tabulky po syntéze |
|---|---:|---:|---:|
| [Společné čtení](read18.v) | 18 | 1 | 1 603 |
| [Přímo uložená odpověď](read19.v) | 19 | 2 | 1 582 |

Po syntéze jsme ověřili funkce skutečných hradel pro všech 262 144 poloh a každou jednotlivou opravu i nečinnost, tedy 4 980 736 případů na návrh. Počty tabulek nejsou minimální. Zapojení pro FPGA jsme syntetizovali a funkčně zkontrolovali. Žádné fyzické FPGA nebylo osazeno.

Mac a M92p vyhodnocují stejných 1 677 pevných výběrů jiným způsobem. CPU sleduje z výstupu jen vybranou větev. [Popis propojení](wires.e27) zabere 6 708 bajtů. Na obou CPU se porovnávají **všechna pořadí obou změn včetně návratů**. Každý z režimů 18 a 19 vrátí 262 144 × 343 odpovědí. U režimu 14 jde o 10 832 × 19 odpovědí. Dalších 164 samostatných předání zkouší skutečné čekání mezi příchodem zprávy a pozdějšími opravami. Na původním modelu na Lenovu kontrolujeme zvlášť 1 088 konkrétních historií. Celou tabulku modelu původně změřil Mac.

V těchto výsledcích se počítá informace, která musí vydržet mezi úkony. Ve skutečném programu pro procesory je vyhrazené 32bitové slovo, navíc kód, pravidla, síťová obsluha a měřicí vybavení. U zapojení počítáme změny uložených poloh po ustálení. Nejde o počet změn tranzistorů, spotřebu, časování ani výsledek pro libovolnou větu či model.
