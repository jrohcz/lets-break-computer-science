# Srovnání pro jeden den se dvěma úlohami

Denní scénář obsahuje jednu šestisekundovou připomínku a jeden šedesátisekundový metronom. **Oba přístupy mají doručit shodných 2 292 bajtů do stejného přijímače.** Oba začínají dvěma předem syntetizovanými pakety. Zkoumáme, kolik stojí přidat mezi hotové pakety a jejich spotřebitele trvale dostupnou aplikaci s databází a API.

Linuxovou referenci tvoří [48 řádků Pythonu](tests/stack.py) v Dockeru, dvě položky SQLite v paměti, HTTP server a lokální klient. Běží bez přístupu k vnější síti. Každý požadavek vybere jeden BLOB podle ID a klient porovná odpověď s původním paketem. Výsledky platí pro tuto konkrétní malou službu. Vynechali jsme externí databázový server, přihlašování, TLS a synchronizaci kalendářů. Přímá varianta neposkytuje ani tyto služby, ani vzdálené API.

## Co musí být přítomné

| Vlastnost | Linux + Docker + SQLite + aplikace + HTTP | Přímý přenos PD6 |
|---|---|---|
| Cesta k displeji | Dva záznamy v DB → dvě HTTP GET → klient → UART → přijímač | Ověřené bajty z Macu → UART → přijímač |
| Dodatečný server | Image Pythonu **119 430 474 B** dle Dockeru, skript **1 897 B**, serializovaná SQLite DB **8 192 B** | Žádný server, kontejner ani DB |
| Firmware stejného cíle | Pro stejné výstupy se připočítává týž přijímač | **2 640 B** včetně hlaviček, zarovnání a checksumu |
| RAM na cíli | Stejná jako vpravo | 2 492 B IRAM, 108 B inicializované DRAM, 1 296 B BSS. Celkem staticky 3 896 B, zásobník navíc |
| Program / počáteční obraz | DB drží oba celé pakety | A má 32 B kódu, B má 192 B. Každý přináší 1 024 B obrazu a 10 B obálky |
| Uživatelská data na zařízení | Podle zvolené DB na serveru. Cíl má stejné chování jako vpravo | Jeden buffer 1 290 B v RAM, žádný zápis úloh do flash. RAM se při startu inicializuje, zhasnutí neznamená bezpečné vymazání |
| Aktivní rozhraní navíc | Jeden TCP listener na loopbacku, dvě povolené cesty GET, HTTP parser, SQL knihovna, klient, Python, kontejner a hostitelské jádro | Na desce jeden UART, jedna obálka, pět typů instrukcí, žádný síťový socket. Zůstává flashovací ROM, fyzické piny, ovladače a důvěra v Mac |
| Přírůstek instrukcí služby za den | Přibližně **1 658 980 x86-64** při běžícím procesu, **1 571 379 285** při jednom studeném startu | Tato služba se nespouští. Příprava a odeslání na Macu mají vlastní náklady |
| Příjemce za den | Shodný se sloupcem vpravo | **312 vykonaných slov PD6**. V simulaci **175 166 instrukcí LX106** uvnitř `receiver.c`, bez ovladačů |
| Rozsah Z3 | U stejných ověřených bajtů platí tentýž důkaz. SQL, HTTP, Docker a klient jsou mimo něj | Ukončení, meze přístupu k obrazu a kódu, limit kroků a podmíněný strop energie pro konkrétní program |
| Co zůstává otevřené | Navíc správnost služby, dostupnost, verze DB a oprávnění k datům | Správnost implementace, identita odesílatele, nástěnný čas, fyzický displej, hodiny, napájení a skutečný hluboký spánek |

Velikost image neobsahuje jádro Linuxu ani Docker daemon a nevyjadřuje spotřebu RAM. Skript byl do kontejneru připojen jen pro čtení. Obě varianty v tomto pokusu používají tentýž hostitelský syntetizátor. Samotné soubory balíčku `z3-solver 4.13.4.0` ve zdejším linuxovém prostředí zaberou 45 936 046 B podle záznamů `RECORD` uvnitř site-packages bez `.pyc`. Python, Z3 a sériový ovladač zůstávají na hostiteli. Přesun těchto nákladů je důležitý, když se posuzuje celý systém.

## Co se opravdu počítalo

| Úroveň | A · Schůzka | B · Dýchání | Součet pro tento den |
|---|---:|---:|---:|
| Slova programu uložená v paketu | 8 | 48 | 56 |
| Vykonaná slova včetně opakování a spánku | 29 | 283 | **312** |
| LX106, QEMU, `receiver.c`, GCC 13.3 | 73 134 | 102 032 | **175 166** |
| LX106, QEMU, `receiver.c`, GCC 10.3 | 76 363 | 106 003 | **182 366** |
| x86-64, Callgrind, nativní C test včetně modelu panelu a startu procesu | 278 635 | 367 639 | **646 274** |
| Nominální délka časové osy v taktech při 80 MHz | 480 000 000 | 4 800 000 000 | **5 280 000 000** |
| Podmíněný energetický strop od GO do žádosti o spánek | 16,45875 J | 160,419 J | **176,87775 J** |

**Slova programu, takty a instrukce procesoru jsou tři různé veličiny.** Procesor v aktuálním ovladači aktivně čeká, obsluhuje watchdog a mění piny I²C. Za 66 sekund uběhne nominálně 5,28 miliardy taktů. Převod na instrukce bez měření nebo přesného časového modelu by byl zavádějící. Do měření `receiver.c` nepatří časovací smyčky, kód GPIO, UART, ROM, start, reset ani spánek. Počet instrukcí celého Macu, jádra Linuxu a skutečného ESP8266 za 24 hodin zůstává neznámý. Řádky s různými architekturami se nesčítají.

### Reprodukce na LX106

Je potřeba překladač z [návodu k firmwaru](firmware/README.md) a `qemu-system-xtensa` s CPU `lx106`. Zde byl použit QEMU 10.0.13 z balíčku `qemu-system-misc` na Debianu 13.

```sh
python tests/lx106.py
```

Skript přeloží [receiver.c](firmware/receiver.c) jako samostatný objekt se stejnými příznaky jako pro flash. Přilinkuje [náhrady periferií a dělení z ROM](tests/lx106.c), zpracuje oba pakety a porovná časy, LED, stav panelu, příznak usnutí a obsah všech stránek s emulátorem. Model načítá testovací ELF. Výroba `receiver.bin` má oddělený cíl bez testovacích funkcí.

QEMU používá `one-insn-per-tb=on` a `exec,nochain`. Počítáme vstupy do bloků s jedinou instrukcí, jejichž PC spadá do symbolů z `core.o` podle `nm -S`. Pro GCC 13.3 se součet rozpadá následovně.

| Funkce | A | B |
|---|---:|---:|
| `pd_session` | 9 626 | 11 066 |
| `packet_size` | 50 | 50 |
| `pd_valid` včetně CRC | 57 579 | 67 253 |
| `pd_run` včetně interpretace | 5 879 | 23 663 |

### Reprodukce linuxové reference

Použitý obraz pro `linux/amd64` obsahoval Python 3.12.16 a SQLite 3.46.1. Počty instrukcí v uživatelském prostoru pocházejí z události `Ir` nástroje Callgrind 3.24.0. Službu spouštíme jednou pro jednu dvojici a podruhé pro 101 dvojic ve stejném procesu. Rozdíl dělený stem odhaduje mezní cenu další dvojice. Zahrnuje klienta, přijetí dvou požadavků, oba SQL dotazy, odpovědi a kontrolu bajtů. Žádné skutečné čekání mezi dny se nesimuluje.

| Průběh | Medián ze 3 běhů | Rozsah |
|---|---:|---:|
| 1 dvojice od startu procesu | 1 571 379 285 | 1 571 379 091 až 1 571 379 285 |
| 101 dvojic od startu procesu | 1 737 277 252 | 1 737 277 252 ve všech bězích |
| Přírůstek na den | (1 737 277 252 − 1 571 379 285) / 100 = 1 658 979,67 | Odhad včetně amortizovaných režijních nákladů |

Velký rozdíl mezi prvním a dalším dnem pochází hlavně ze startu interpretu a importů. Následující příkazy z adresáře `06-polymorphic-device/` používají pro měření další vrstvu s nástroji. Velikost výše patří původnímu image. Při měření byly nástroje připojeny jako soubory jen pro čtení. Verze knihoven, překladače, cesty a prostředí mají na přesné počty vliv.

```sh
BASE=python@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
docker pull --platform linux/amd64 "$BASE"
docker image inspect --format '{{.Id}} {{.Size}}' "$BASE"
OUT="$(mktemp -d)"
python host.py make meeting "$OUT/meeting.pd6"
python host.py make breathe "$OUT/breathe.pd6"
cp tests/stack.py "$OUT/"
cc -std=c11 -O2 -Wall -Wextra -Werror -pedantic -Ifirmware \
  tests/native.c firmware/receiver.c -o "$OUT/native"
docker build --platform linux/amd64 -t pd6-counter - <<EOF
FROM $BASE
RUN apt-get update && apt-get install -y --no-install-recommends valgrind libc6-dbg
EOF
docker run --rm --platform linux/amd64 --network none --read-only --cap-drop=ALL \
  --tmpfs /tmp:rw,size=128m -e PYTHONHASHSEED=0 -v "$OUT:/test:ro" -w /test \
  pd6-counter sh -ec '
  count_ir() {
    valgrind --quiet --tool=callgrind --callgrind-out-file=/tmp/count "$@"
    grep "^summary:" /tmp/count
  }
  for run in 1 2 3; do
    for name in meeting breathe; do
      (cat "$name.pd6"; printf G) | count_ir ./native
    done
    count_ir python -S -B stack.py . 1
    count_ir python -S -B stack.py . 101
  done'
```

Příkazy s `cc` výše předpokládají linuxového hostitele x86-64 s glibc. Použili jsme GCC 14.2.0. Nativní test vytváří dva čerstvé procesy se simulovaným displejem, jednou pro každý paket. Čísla pro HTTP měří pouze službu a klienta, samostatně od těchto procesů. Ani jedna z hodnot nezahrnuje hostitelský důkaz Z3.

## Jaký závěr čísla dovolují

Při výměně úlohy lze na čipu zachovat stejný firmware a změnit pouze 1 066 nebo 1 226 bajtů vstupu. Pro lokální demonstraci lze vynechat běžící HTTP službu a dotazy do databáze. Cena za tuto volbu je fyzický přístup k UART a přítomnost Macu při startu. Snížení fyzické spotřeby celého systému z uvedených dat odvodit nelze. Přesné předpoklady důkazu a jeho hranice jsou v [SPEC.md](SPEC.md).
