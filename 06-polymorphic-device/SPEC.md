# PD6 v1 · Co přesně smí paket udělat

**Jeden firmware pro oba záměry.** Mac zná místní čas, text, grafiku a význam jednotlivých fází. Přijímač umí změnit souvislý úsek jedné stránky displeje, nastavit dva výstupy, počkat, opakovat celé tělo a usnout. Po resetu v něm není uložený žádný záměr.

```text
Mac     záměr → sestavení bajtů → Z3 → tentýž neměnný paket ─────┐
                                                               UART
LX106   reset → READY → kontrola C → nahrání zhasnutého OLED ←───┘
                          │               │
                          │             ARMED → G → RUN → … → DONE → RTC
                          └─ vadný vstup → BAD / TIMEOUT → RTC
```

Na zařízení neběží operační systém, síťová knihovna, HTTP, JSON, databáze, prostředí pro aplikace ani font. Mechanismus tvoří startovací kód, několik funkcí maskové ROM, kontroly paketu, interpret a ovladače. Jediným lidsky čitelným přenosem jsou krátké stavové značky UART. Číslice a nápisy na OLED dorazí jako pixely.

## Přesná úloha obou programů

| | A · Schůzka ve 14:00 | B · Dýchání |
|---|---|---|
| Kdy přijde `G` | Nejbližší 14:00 v `Europe/Prague` nebo hned s `--now` | Hned po `ARMED` |
| Co je na OLED | Čas a nápis SCHŮZKA. Dolní proužek pulzuje s LED | Ukazatel roste 4 s a klesá 6 s. Zvýraznění určuje fázi |
| Jedna perioda | 250 ms rozsvíceno, 1 250 ms pauza. Čas zůstává vidět | 8 přírůstků po 15 px, 12 úbytků po 10 px, každých 500 ms |
| Počet period | 4 | 6 |
| Konec | 6 000 ms, oba výstupy vypnuté, požadavek na spánek | 60 000 ms, oba výstupy vypnuté, požadavek na spánek |
| Tělo / celý kód / paket | 6 slov / 32 B / 1 066 B | 46 slov / 192 B / 1 226 B |
| Vykonaná slova včetně konce | 29 | 283 |

Čas připomínky řeší [host.py](host.py). Při běžném spuštění čeká Mac do šesti sekund před cílem, otevře port, resetuje desku a předá jí paket. Pak pošle jediný bajt `G`. Při zpoždění přes jednu sekundu program start odmítne. Prošvihnuté termíny po uspání Macu se nedohrávají. Po 14:00 se při novém spuštění volí následující den. ESP8266 nemá v tomto návrhu nástěnné hodiny. Od `G` je při zachovaném napájení samostatný.

## Přenos

UART0, 115 200 bit/s, 8N1, bez řízení toku. Jeden start desky přijme právě jeden paket. Čísla s více bajty mají pořadí little-endian.

| Offset | Délka | Obsah |
|---:|---:|---|
| 0 | 4 | `50 44 36 01` v hexadecimálním zápisu, identifikátor a verze |
| 4 | 2 | `L`, velikost kódu v bajtech. Násobek 4 v rozsahu 12 až 256 |
| 6 | L | Program, slova po čtyřech bajtech |
| 6 + L | 1 024 | Počáteční obsah GDDRAM, osm stránek po 128 sloupcích |
| 1 030 + L | 4 | CRC-32/ISO-HDLC předchozích bajtů, kompatibilní se `zlib.crc32` |

Celek má `1 034 + L` bajtů. C přečte šestibajtovou hlavičku, omezí délku dříve, než podle ní začne číst, a pro celé přijetí použije jediný statický buffer o velikosti 1 290 B. Po kontrole CRC a programu mění už jen oblast framebufferu. Přepočítávat CRC za běhu nelze, protože obraz se mění. Host ověřuje přesnou délku uzavřeného paketu. Na sériové lince patří bajt za CRC už další fázi protokolu.

```text
deska → Mac       PD6 READY\n
Mac → deska       paket                     do 20 s od READY, včetně hlavičky
deska → Mac       PD6 ARMED\n                při vypnutém panelu je nahraný obraz
Mac → deska       47 hex (G)                do 10 s od ARMED
deska → Mac       PD6 RUN\n
deska → Mac       PD6 DONE\n                 OLED a LED vypnuté, následuje požadavek na RTC
```

`PD6 BAD` značí zamítnutí paketu před prvním přístupem k displeji. `PD6 OLED` značí chybu přenosu I²C. `PD6 TIMEOUT` znamená vypršení lhůty nebo chybný spouštěcí bajt. Chyba ukončí sezení, další pokus vyžaduje reset. Po selhání sběrnice nemusí panel fyzicky přijmout ani povel ke zhasnutí. `DONE` potvrzuje ukončení programu a odeslání vypínací sekvence. Odběr ve spánku potvrdí až měření.

## Instrukční sada

Platný program obsahuje aspoň jedno slovo těla, za ním právě jedno `REPEAT` a jedno `SLEEP`. Poslední slovo těla je `WAIT`. V tabulce jsou operační kódy v šestnáctkové soustavě. Rezervované bajty musí být nulové.

| Bajty | Účinek | Horní mez účtovaná v ms |
|---|---|---:|
| `01 f 00 00` | `SET` nastaví celý stav. Bit 0 zapíná panel, bit 1 LED. Povolené hodnoty 0 až 3 | 2 |
| `02 lo hi 00` | `WAIT` přidá k časové ose `d = lo + 256·hi` ms, 50 až 20 000 | d + 1 |
| `10…13 a n v` | `FILL` zapíše `n` kopií bajtu `v` od `o = 256·(op − 0x10) + a` do RAM a na OLED | 3 + ⌈n/5⌉ |
| `03 N 00 00` | `REPEAT` počítá celkové průchody včetně prvního. `1 ≤ N ≤ 32` | 1 |
| `FF 00 00 00` | `SLEEP` ukončí interpret, zhasne výstupy a předá řízení obsluze RTC | 50 |

Každý `FILL` má délku 1 až 128 B a celý leží v jedné stránce. Pixel `(x, y)` je bit `y mod 8` bajtu `128·⌊y/8⌋ + x`. SSD1306 používá horizontální adresování, `A1` a `C8`. [Emulátor](emulator.py) zachycuje stabilní stav při každém `WAIT` a po vypnutí. [Prohlížeč](oled.html) přehrává přesně tyto snímky včetně LED. Během skutečného zápisu I²C mohou být na okamžik vidět i mezistavy. Jas, odezva a optika panelu nejsou simulované.

Časovač přičítá každý interval k předchozímu termínu. Práce před `WAIT` včetně rezervy 1 ms na samotné čekání musí vejít do intervalu. První interval navíc rezervuje 1 ms pro přechod mezi periodami. Při 80 MHz je nejdelší jednotlivý skok 1 600 000 000 taktů, pod polovinou rozsahu 32bitového `CCOUNT`. Rozdíl termínů se počítá modulo 2³². To umožňuje 60s běh i přes přetečení čítače po přibližně 53,69 s. Ovladač aktivně čeká a obsluhuje watchdog.

## Co dokazuje Z3

[verify.py](verify.py) nejprve ověří v Pythonu typ `bytes`, obálku, přesnou délku a CRC. Ze skutečných slov vytvoří podmínky pro jednotlivé adresy programu. Čítač zbývajících průchodů, bajt instrukce, index zápisu a doba kroku zůstávají symbolické. Z3 hledá protipříklad k libovolné z povinností. Pouze `unsat` povolí přenos. `sat`, `unknown` i vypršení limitu 5 s zastaví odeslání. SHA-256 ve výstupu identifikuje celý prokázaný paket.

**Ukončení.** Nechť `m` je počet slov těla, `i` index slova a `r` počet zbývajících průchodů včetně právě běžícího. Vstup je `(0,N)`. V těle a na `REPEAT` platí `0 ≤ i ≤ m` a `1 ≤ r ≤ N`. Jediný stav `SLEEP` má `(i,r) = (m+1,0)`. Po něm už není žádné načítání. Pořadová funkce je

```text
R(i,r) = r·(m+1) − i + 1      pro tělo a REPEAT
R      = 1                    na SLEEP
R      = 0                    po skončení
```

Pro každé slovo a obě větve `REPEAT` se dokazuje zachování invariantu a pokles `R` přesně o 1. Vstupní `R = N·(m+1)+1 ≤ 1 024`. Začínat s nulovým počítadlem, vracet se uprostřed těla a skákat na libovolnou adresu nelze. Nezávisle na tom má C ještě pevnou pojistku 1 024 kroků. Terminální čekání procesoru na RTC leží mimo stavový prostor programu.

**Paměť.** Pro libovolný platný stav a bajt `b ∈ [0,4)` musí být `4·i+b` v kódu. Zápis i následné čtení `FILL` vyžadují pro každé celé `0 ≤ j < n` současně `0 ≤ o+j < 1 024` a `⌊(o+j)/128⌋ = ⌊o/128⌋`. Dále se kontroluje posunutí do fyzického bufferu paketu včetně celé úvodní kopie pro OLED. Přetečení přes hranici stránky je chyba i tehdy, když další stránka existuje. C před výpočtem součinů omezuje velikost a počítá v 32 bitech. I hrubá horní mez `32·(1+62·20 001)+50 = 39 682 066` ms je v rozsahu.

**Čas a energie.** Součet požadovaných čekání přes všechny průchody je nejvýše 60 000 ms. Označme `C` součet cen těla a `REPEAT` a `Sᵢ` součet od slova `i` včetně po `REPEAT` včetně. Zbývající časový rozpočet v ms je `P(i,r) = (r−1)·C + Sᵢ + 50`, na `SLEEP` je 50, po konci 0. Pro každou hranu a jakýkoli reálný čas kroku `0 ≤ dt ≤ cena` ověřovač vyžaduje `dt + P' ≤ P`. Náklady práce uvnitř intervalů se pro jistotu počítají i vedle celé doby čekání.

Na USB vstupu **předpokládáme** po celou dobu nejvýše 5,25 V a 0,50 A. Pak `Pmax = 2 625 mW` a `E ≤ 2 625 · (N·C + 50) µJ ≤ 165 000 000 µJ`. Příjemce nezávisle porovná rozpočet s celočíselným podílem `165 000 000 / 2 625`. Rozsah začíná spuštěním po `G` a končí požadavkem na RTC. Zahrnuje závěrečnou režii za předpokladu dodržení cen kroků.

| Prokázaný paket | Časová osa | Konzervativní rozpočet | Podmíněný strop |
|---|---:|---:|---:|
| Schůzka | 6 000 ms | 6 270 ms | 16 458 750 µJ |
| Dýchání | 60 000 ms | 61 112 ms | 160 419 000 µJ |

**Hranice důkazu.** Napětí, proud a časy operací jsou předpoklady modelu, které na této desce ještě nikdo v rámci testu nezměřil. Důkaz nepokrývá boot, příjem, přípravu panelu před `G`, pobyt ve spánku, Mac ani vadný hardware. Z3 dokazuje vlastnosti dekódovaného programu. Správnost parseru, překladače, C, zásobníku, maskové ROM, registrů a hodin vyžaduje samostatnou kontrolu. C na desce zopakuje strukturální a rozpočtové kontroly bez Z3. CRC zachytí chybu přenosu, kdokoli s fyzickým přístupem ale může vytvořit nový platný paket nebo desku přeprogramovat.

## Reprodukce

Z adresáře `06-polymorphic-device/` po instalaci [závislostí](README.md) lze ověřit každý paket samostatně.

```sh
python host.py make meeting /tmp/meeting.pd6
python host.py make breathe /tmp/breathe.pd6
python verify.py /tmp/meeting.pd6
python verify.py /tmp/breathe.pd6
python -m unittest discover -s tests -v
```

Testy sestaví skutečný [receiver.c](firmware/receiver.c) proti [modelu SSD1306](tests/panel.h). Porovnávají bajty RAM, výstupy a čas při všech 130 stavech, kontrolují rezervované bity, přetečení, lhůty, přechody letního času, neznámý výsledek solveru i pokusy o cyklus. Záměrně vadné programy mají až na testy obálky nové platné CRC. Volitelný [test LX106](tests/lx106.py) jde ještě přes křížový překladač a QEMU. Postup a rozsah měření shrnuje [srovnání](COMPARISON.md).
