# Schůzky v 512 bajtech

Maličký experiment pro klasické PC x86 s BIOSem. Tři fiktivní schůzky se denně opakují. Schůzka platí od minuty začátku včetně do minuty konce výlučně. Mimo schůzky se ukazuje příští, po poslední opět první z dalšího dne. V čase 09:30 už porada skončila.

## Princip

Při sestavení se každá schůzka změní na dva řádky s koncem platnosti. Procesor přečte hodiny, vybere první dosud platný řádek, nastaví hardwarový budík na jeho hranici a zapíše text přímo do paměti VGA. Instrukce HLT pak čeká na přerušení. Řadič obrazovky dál zobrazuje řádek bez pomoci CPU.

V dodaném hodiny.bin je na offsetech 0–200 kód, 201–224 šest čtyřbajtových záznamů, 225–436 texty s nulou na konci, 437–509 výplň a 510–511 značka 55 AA. Záznam obsahuje minutu a hodinu v BCD a 16bitovou adresu textu od báze 0x7c00, nižší bajt první. Velikost sektoru neudává spotřebu RAM. Kód využívá i zásobník, tabulku vektorů přerušení a videopaměť.

## Reprodukce

Na Linuxu s GNU binutils pro x86 a Pythonem 3 spusť ve složce s tímto souborem následující příkazy. První příkaz sestaví sektor z den.csv a hodiny.S. Pokud chceš jen ověřit dodanou binární podobu, můžeš ho vynechat.

```sh
python3 sestav.py
python3 -m venv .venv
.venv/bin/python -m pip install unicorn==2.1.4
.venv/bin/python over.py
```

Skript over.py načte přímo hodiny.bin do emulované paměti. Pro každou minutu vstoupí do kódu od začátku a porovná zobrazení a alarm s nezávislým výpočtem z den.csv. Potom simuluje navazující přerušení včetně dalšího dne a změnu minuty během nastavování. Záznam testu je v souboru vysledek.txt.

Unicorn emuluje instrukce x86. Test modeluje porty hodin, ověřuje zápisy do řadičů přerušení a doručuje IRQ8. Neověřuje vlastní start BIOSu, reálné časování periferií ani spotřebu. Prohlížečová ukázka ukazka.html čte data ze zabudované kopie původního sektoru a neaktualizuje se po změnách CSV.

## Rozsah

Počítá se s klasickým BIOSem, obrazovkou VGA 80×25 v textovém režimu, výchozím mapováním obou PIC a platným lokálním 24hodinovým časem RTC v BCD. Jen denní rozvrh bez překryvů a přechodů přes půlnoc. Změny v den.csv vyžadují nové sestavení, musí se vejít do sektoru a používají tisknutelné znaky ASCII. Pro síťovou synchronizaci, změny časového pásma ani zabezpečení není podpora. Jde o demonstraci pro emulátor. Nezapisuj sektor na fyzický disk.
