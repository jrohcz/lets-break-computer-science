# IdeaSpark ESP8266MOD · Nahrání z Macu mini

Přiložený [receiver.bin](receiver.bin) je jediný obraz pro adresu `0x00000`. Přijme oba programy přes USB–UART. Wi-Fi ani ESP-NOW se neinicializují. K prvnímu nahrání stačí Python a datový kabel. Křížový překladač je potřeba až ke změně firmwaru.

> **Stav ověření.** Obraz prošel kontrolou formátu ESP8266 a kontrolního součtu, běžel nativně i na CPU modelu LX106 a **14. 12. 2026 byl ověřen na fyzické desce IdeaSpark ESP8266MOD** (`ESP8266EX`, 26 MHz, 4 MB flash, CH340): boot z `0x00000`, OLED SSD1306 na `0x3C` (GPIO12/14), modrá LED na GPIO2 (aktivní v nule) i oba Z3-ověřené pakety (`meeting` a `breathe`) za sebou bez přeflashování až do `DONE | sleep requested`. Měření skutečného poklesu proudu v hlubokém spánku ampérmetrem zatím zbývá.

## 1. Zkontroluj variantu

| Součást | Pro jakou variantu je obraz sestaven |
|---|---|
| MCU | ESP8266MOD, jádro Xtensa LX106, krystal 26 MHz, CPU 80 MHz |
| Flash | 4 MB, DIO, 40 MHz, formát ROM v1 |
| OLED | Integrovaný 0,96″ SSD1306, 128 × 64, adresa I²C `0x3C` v sedmibitovém zápisu |
| I²C na desce | SDA = D6 / GPIO12, SCL = D5 / GPIO14. Linky se stahují k zemi a jinak se uvolňují |
| Modrá LED | Předpokládaný GPIO2 / D4, svítí při logické nule |
| USB–UART | UART0, TX GPIO1, RX GPIO3, 115 200 bit/s, 8N1 |
| Reset | Pro tuto demonstraci nech D0 / GPIO16 a RST nepropojené |

Příkazy níže spouštěj z adresáře `06-polymorphic-device/`. Použij Python 3.12, například z Homebrew. Je-li aktivní prostředí z [hlavního návodu](../README.md), instalaci přeskoč.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m serial.tools.list_ports -v
```

Vypiš porty před připojením a po něm. Vyber nově přidaný port `/dev/cu.*`, typicky `cu.usbserial-*` nebo `cu.wchusbserial*`. V příkladu nahraď název podle svého Macu. Zavři ostatní sériové monitory.

```sh
export PORT=/dev/cu.usbserial-110
python -m esptool --chip esp8266 --port "$PORT" flash_id
python -m esptool --chip esp8266 image_info firmware/receiver.bin
shasum -a 256 firmware/receiver.bin
```

Očekáváme čip ESP8266, krystal 26 MHz a detekovanou flash 4 MB. U přiloženého souboru zkontroluj velikost 2 640 B, vstupní adresu `0x40100004`, dva segmenty, platný checksum `af` a následující SHA-256.

```text
e3f85843200c0efdc787548a3c43f2c97fdc994d7e02af361dc97a48d5e54fa6
```

Pokud se kapacita liší, před zápisem uprav `--flash_size` v [Makefile](Makefile) a sestav nový obraz. Jiný krystal vyžaduje změnu inicializace hodin. OLED s jiným řadičem, adresou či pořadím pinů vyžaduje odpovídající změnu ovladače. Pouhý název modulu ESP8266MOD variantu celé desky neurčuje.

## 2. Záloha, zápis a ověření

Zápis na adresu nula přepíše původní startovací kód. Pokud ho chceš uchovat, nejdřív ulož obsah celé flash mimo repozitář. Původní obraz může obsahovat soukromá data.

```sh
BACKUP="$HOME/ideaspark-$(date +%Y%m%d-%H%M%S).bin"
python -m esptool --chip esp8266 --port "$PORT" read_flash 0 ALL "$BACKUP"
wc -c "$BACKUP"
```

U varianty se 4 MB má úplná záloha 4 194 304 B. K nahrání stačí jeden soubor. Příkaz nemaže celou flash. Starší data mimo zapisovaný sektor mohou na desce zůstat.

```sh
IMAGE=firmware/receiver.bin
python -m esptool --chip esp8266 --port "$PORT" --baud 115200 write_flash \
  --flash_mode keep --flash_freq keep --flash_size keep 0x00000 "$IMAGE"
python -m esptool --chip esp8266 --port "$PORT" verify_flash 0x00000 "$IMAGE"
```

Pokud automatický vstup do zavaděče nefunguje, drž FLASH / BOOT (GPIO0), krátce stiskni RST a FLASH uvolni, jakmile se `esptool` připojí. Pro běžný start už GPIO0 nedrž. Při správném běhu je po resetu OLED zhasnutý. Bez přijatého paketu přijímač po 20 s požádá o spánek.

## 3. Stejná deska, dvě úlohy

První dvojice příkazů spustí obě ukázky hned po sobě. Každé `send` nejdřív ověří paket přes Z3 a pak zkusí nový hardwarový reset přes RTS. Firmware se podruhé nepřepisuje.

```sh
python host.py send meeting --port "$PORT" --now
python host.py send breathe --port "$PORT"
```

- **Schůzka.** Čas 14:00 zůstane vidět po dobu 6 s. Čtyřikrát se rozsvítí modrá LED a linka pod časem.
- **Dýchání.** Šestkrát se vystřídají čtyři sekundy nádechu se svítící LED a šest sekund výdechu se zhasnutou LED. Pruh mění délku po půl sekundě.
- **Konec.** Po hlášení `DONE` jsou výstupy vypnuté. Sériový přenos sám ze spánku nebudí. Pokud převodník neovládá reset, přidej `--manual-reset` a po výzvě `Press RST now.` stiskni RST.

Pro skutečný čas schůzky spusť příkaz s předstihem. `caffeinate` udrží Mac vzhůru do konce procesu. Do posledních šesti sekund před 14:00 může deska spát. Při ručním resetu je nutné být v tu chvíli u ní.

```sh
caffeinate -i python host.py send meeting --port "$PORT"
```

| Příznak | Co ověřit |
|---|---|
| Port chybí | Datový kabel a podporu daného USB převodníku v macOS |
| `no PD6 READY` | Port, uvolněný FLASH, `--manual-reset` a reset až po výzvě. ROM může při startu na 74 880 bit/s vypsat nečitelné znaky |
| `PD6 BAD` | Verzi protokolu, úplnost paketu, CRC, rozsah instrukcí a rozpočet |
| `PD6 OLED` | Řadič, adresu `0x3C`, SDA a SCL dané revize. Firmware kontroluje ACK a má časový limit |
| `PD6 TIMEOUT` | Dvacetisekundovou lhůtu na paket a desetisekundovou lhůtu na `G` po `ARMED` |
| OLED funguje, LED nikoli | Umístění a polaritu LED konkrétní desky v [board.c](board.c) |

## 4. Sestavení ze zdrojů

Na Macu potřebuješ `make` z Xcode Command Line Tools. Následující balíček obsahuje GCC 10.3 pro hostitele macOS x86-64. Na Apple Silicon vyžaduje tento konkrétní překladač Rosettu 2. Python a přiložený obraz ji nepotřebují. Odkaz a kontrolní součet vycházejí z [indexu nástrojů ESP8266 3.1.2](https://github.com/esp8266/Arduino/blob/3.1.2/package/package_esp8266com_index.template.json).

```sh
TOOLS="$(mktemp -d)"
ARCHIVE=x86_64-apple-darwin14.xtensa-lx106-elf-e5f9fec.220621.tar.gz
curl -fL "https://github.com/earlephilhower/esp-quick-toolchain/releases/download/3.1.0-gcc10.3/$ARCHIVE" \
  -o "$TOOLS/toolchain.tar.gz"
echo "e58d166d4c9925585bea67b69dd82b295d86faaac2fe7c74b26ca61e87249e1d  $TOOLS/toolchain.tar.gz" \
  | shasum -a 256 -c - && tar -xzf "$TOOLS/toolchain.tar.gz" -C "$TOOLS"
GCC="$(find "$TOOLS" -name xtensa-lx106-elf-gcc -print -quit)"
export PATH="$(dirname "$GCC"):$PATH"
xtensa-lx106-elf-gcc --version
make -C firmware inspect
```

Výsledek je `firmware/build/receiver.bin`. Pro zápis vlastního sestavení změň v kroku 2 hodnotu `IMAGE` na tuto cestu. Jiný překladač může vytvořit jiné bajty. Ověřená linuxová varianta téže řady GCC 10.3 vytvořila 2 704 B. Samotný macOS build jsme zde nespouštěli.

Přiložený obraz pochází z Debianu 13 pro amd64 s `gcc-xtensa-lx106 13.3.0-16+14+b4`, `binutils-xtensa-lx106 2.44-3+6+b2` a `esptool 4.8.1`. S uvedenými balíčky v PATH a aktivním prostředím lze původní sestavení porovnat přímo.

```sh
make -B -C firmware inspect
cmp firmware/build/receiver.bin firmware/receiver.bin
xtensa-lx106-elf-size -A firmware/build/receiver.elf
xtensa-lx106-elf-nm -u firmware/build/receiver.elf
```

## Co startuje na čipu

[start.S](start.S) nastaví zásobník a vypne přerušení. [esp8266.ld](esp8266.ld) umísťuje kód do IRAM od `0x40100000` a data do DRAM od `0x3FFE8000`. [board.c](board.c) nuluje BSS, nastaví PLL, UART a GPIO. Pro časování čte `CCOUNT`. I²C používá uvolnění výstupu pro vysokou úroveň, kontrolu ACK a omezenou dobu čekání na SCL. [receiver.c](receiver.c) zpracuje jediný program. Žádné volání operačního systému, alokace haldy, přilinkované SDK ani zápis přijaté úlohy do flash.

Na konci přijímač pošle `AE 8D 10` pro vypnutí OLED a jeho nábojové pumpy, dokončí vysílání UART a vyžádá hluboký spánek zápisem do RTC. Použitá nízkoúrovňová sekvence nastaví alarm zhruba na hodinu. Bez propojení GPIO16 → RST tím nevzniká automatický reset. Převodník USB, regulátor a případná napájecí LED mohou odebírat proud i během spánku čipu. Úspěšnou změnu režimu ověří až měření proudu.

### Podklady pro zapojení a registry

- [IdeaSpark 0,96″ a piny OLED](https://draeger-it.blog/esp8266-programmierung-mit-096-oled-display-von-ideaspark-eine-schritt-fuer-schritt-anleitung/) a [příručka desky](https://manuals.plus/asin/B0BVM3H46B.pdf).
- Espressif [GPIO a IO_MUX](https://github.com/espressif/ESP8266_NONOS_SDK/blob/8e1386548cdca53f24e4758b5fc8494791ee060b/include/eagle_soc.h), [UART](https://github.com/espressif/ESP8266_NONOS_SDK/blob/8e1386548cdca53f24e4758b5fc8494791ee060b/driver_lib/include/driver/uart_register.h) a [adresy funkcí v ROM](https://github.com/espressif/ESP8266_NONOS_SDK/blob/8e1386548cdca53f24e4758b5fc8494791ee060b/ld/eagle.rom.addr.v6.ld).
- [Nastavení PLL bez SDK](https://github.com/cnlohr/nosdk8266/blob/c1628f15eee2f8f0ad8de9193a0b6c800b547d2e/src/nosdk8266.c) a [komunitní postup pro RTC](https://github.com/esp8266/Arduino/issues/6007#issuecomment-578811346). Přímé zápisy do RTC jsou závislé na revizi čipu.
