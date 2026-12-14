# 06 · Jeden přijímač, dva záměry

Na IdeaSpark ESP8266MOD se **jednou** nahraje [2 640bajtový firmware](firmware/receiver.bin). Zbytek určuje krátký binární paket z Macu. Úloha A ukáže 14:00, čtyřikrát pulzuje a po šesti sekundách usne. Úloha B vede 60 sekund dýchání v rytmu 4 + 6 s. Mezi nimi se deska resetuje. Firmware, zapojení i protokol zůstávají stejné.

**Bez desky** si stáhni [oled.html](oled.html) a otevři ho v prohlížeči. Přepínej mezi schůzkou a dýcháním, posuň časovou osu nebo zvol měřítko 1 ∶ 1. Soubor funguje offline. Přehrává snímky vygenerované z obou ověřených programů.

**S deskou** začni [nahráním z Macu mini](firmware/README.md). Používáme USB–UART, OLED na GPIO12/14 a modrou LED na GPIO2. Přijímač neobsahuje kalendář, dýchací režim ani síťový stack. Mac vybírá okamžik startu, program běží od přijetí `G` na čipu.

| | Kde začít |
|---|---|
| Architektura a formální ověření | [SPEC.md](SPEC.md) · [Z3](verify.py) · [formát paketu](machine.py) |
| Syntéza a kontrola pixelů | [host.py](host.py) · [záměry](intents.py) · [emulátor](emulator.py) · [testy](tests/test_device.py) |
| C a holý LX106 | [Zapojení, build a flash](firmware/README.md) · [přijímač](firmware/receiver.c) · [ovladače](firmware/board.c) |
| Srovnání s Linuxem, Dockerem, DB a HTTP | [COMPARISON.md](COMPARISON.md) |

## Vyzkoušení bez hardwaru

V adresáři `06-polymorphic-device/` potřebuješ Python 3.12 a pro nativní testy překladač C11 dostupný jako `cc`. Na Macu ho poskytují Xcode Command Line Tools.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python host.py make meeting /tmp/meeting.pd6
python host.py make breathe /tmp/breathe.pd6
python verify.py /tmp/breathe.pd6
```

`Z3 UNSAT` znamená, že solver v daném modelu nenašel žádný možný protipříklad. Každé `send` zopakuje důkaz nad odesílanými bajty před otevřením portu. Po změně grafiky nebo programu obnov vložené snímky příkazem `python emulator.py`.

## Po prvním nahrání

Použij `PORT` nastavený podle [návodu](firmware/README.md). První příkaz předvede připomínku okamžitě. Bez `--now` se čeká na nejbližší 14:00 v Praze. Druhý příkaz spustí metronom.

```sh
python host.py send meeting --port "$PORT" --now
python host.py send breathe --port "$PORT"
```

**Ověřeno na fyzické desce (14. 12. 2026).** Přiložený 2 640bajtový `firmware/receiver.bin` byl bez úprav nahrán a ověřen (`verify_flash` OK) na skutečné desce IdeaSpark ESP8266MOD (`ESP8266EX`, 26 MHz krystal, 4 MB flash, CH340 USB-UART). Oba Z3-ověřené pakety (`meeting` 32 B kódu i `breathe` 192 B kódu) proběhly za sebou bez přeflashování až do `DONE | sleep requested` - SSD1306 na `0x3C` (GPIO12/14) vykreslil obraz pixelově přesně a modrá LED na GPIO2 fungovala správně (aktivní v nule). Zbývá pouze změřit skutečný odběr proudu v hlubokém spánku ampérmetrem.

| Úloha A: `meeting` (32 B kódu + 1 024 B OLED) | Úloha B: `breathe` (192 B kódu + 1 024 B OLED, stejný 2 640B přijímač) |
|---|---|
| ![Fyzická deska IdeaSpark ESP8266MOD zobrazující 14:00 SCHŮZKA](hardware-meeting.jpg) | ![Stejná deska přepnutá bez přeflashování na 60s dýchací metronom se svítící modrou LED](hardware-breathe.jpg) |

*Také ověřeno na počítači:* Z3, nativní C včetně sanitizérů, překlad pro LX106 dvěma verzemi GCC, kontrola obrazu přes esptool, běh jádra v QEMU a shoda všech 130 stavů OLED. Energetický strop je podmíněný limity příkonu a doby jednotlivých operací uvedenými v [důkazu](SPEC.md).
