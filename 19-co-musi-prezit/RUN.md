# Ověření a opakování experimentu 19

Příkazy předpokládají aktuální adresář s tímto souborem. Na Macu mini byl použit systémový Python 3.9.6 a Apple clang 21.0.0. Skripty používají standardní knihovnu. Obsah `e18` uchovává verzi použitou při měření. Referenční export je odvozen z [15C, commit f2ea39f](https://github.com/jrohcz/lets-break-computer-science/tree/f2ea39fe7bd89f082b699689bcc4e44f4792bf36/15-zero-os-x86-datacenter).

## Bez připojeného Lenova

```sh
shasum -a 256 -c MANIFEST.sha256
python3 -B verify.py
python3 -B build19.py --host-only
python3 -B verify.py --native
```

První audit ověří otisky, výpočet tříd, dekódování všech tabulek, rozměry a shodu obou matic, evidenci všech měření a výběrové politiky. Nativní varianta navíc znovu spočítá matici, opožděné zásahy a vzorkování na místním CPU. Porovná i nezávislou implementaci rozbalení v C a Pythonu. Sestavení `python3 -B build19.py --san --host-only` a `python3 -B test_codec.py` zkontroluje nativní kód s AddressSanitizer a UndefinedBehaviorSanitizer. Poté opakuj sestavení bez `--san`.

### Samostatný stroj bez vah

Tyto tři příkazy vyžadují pouze `machine.py`, tabulku a Python. Volba 339 znamená vložení tokenu ` she` přímo po počátečním slově. První program může před volbou dalšího vstupu skončit.

```sh
state=$(python3 -B machine.py tables/17.bin --encode 958)
python3 -B machine.py tables/17.bin --state "$state"
python3 -B machine.py tables/17.bin --state "$state" --insert 339
```

Při absenci `--insert` stroj předpovídá přímo. Pro `tables/1.bin` je povolena pouze tato možnost. Pro další tabulky jsou povolené také první 1, 2 nebo všech 16 položek z `ACTIONS` za položkou `None`. Nové tabulky sestaví `python3 -B compile19.py results/answers.jsonl moje-tabulky`. Protokol přijímá právě jednu otázku po předání.

### Přenosný záznam

```sh
python3 -B pack19.py reference/1-mac.e18 zkouska.e19
cmp zkouska.e19 results/files/story-0.e19
python3 -B resume19.py zkouska.e19 --target mac --count 70
```

Vstupem může být i JSON pole známých ID včetně BOS na začátku. Všechna ID musejí být od 0 do 2047. Formát má prostor pro nejvýše 255 ID po BOS. Popis přímého pokračování předpokládá, že poslední ID čeká na zpracování, před EOS je v kontextu volné místo a model je shodný. Zvolit lze i `--split 75` pro delší doslovný úsek. Pokud už transcript končí EOS, je ukončený. Výstupní cesty skriptů pro nový pokus musí být volné.

## Laboratorní hardware

`python3 -B build19.py` vytvoří oba nativní programy a PXE obrazy. Soubor `build/time19.pxe` má v ověřené sestavě 93 208 B. [Otisk nasazeného obrazu](results/pxe.txt), [dokončený přenos](results/transfer.log) a [živá odpověď služby po startu](results/boot.log) jsou oddělené kontroly. Jiné překladače mohou dát jiné bajty. Před novým sestavením si ponech původní archiv.

Kód pro tento model M92p a konkrétní síťovou kartu je určený pro oddělený laboratorní kabel. Mac má adresu 10.92.0.1 a Lenovo 10.92.0.10, UDP port 9292. Na Lenovu je jediný kontext modelu. Pokusy vyžadují volný uzel, přepisují pracovní paměť a po dokončení ji uvolní. Následující příkazy předpokládají spuštěný obraz. Archiv neobsahuje konfiguraci vzdálené správy ani nezajišťuje restart.

```sh
python3 -B node19.py
python3 -B direct.py results/files/story-0.e19 --count 70
python3 -B fork19.py results/fork druha-vidlice.json
```

Po novém startu s prázdnou RAM spusť před nimi `python3 -B node19.py --load --golden`. Výchozí `node19.py` čte identifikátor experimentu a model. Služba E19 zachovává operace E18. Nové operace jsou uvedené níže.

| Číslo | Význam |
|---:|---|
| 28 | Obnoví ze souboru E19 platné K a V a vrátí čekající ID. |
| 29 | Obnoví a zpracuje i čekající ID. Vrátí první nový token. |
| 30 | Identifikátor obrazu 0x193a0001. |
| 31 | Zpracuje jedno vstupní ID a vrátí dva nejlepší kandidáty, každý v 11 bitech. |

### Nová sada měření

```sh
python3 -B measure.py nove-odpovedi.jsonl
python3 -B oracle.py nove-arm.txt
python3 -B prepare.py nove-soubory
python3 -B benchmark19.py nove-soubory novy-klient.jsonl
python3 -B onchip.py nove-soubory novy-cip
python3 -B scan.py nove-zasahy.jsonl
```

Měření 19A a původní klient proběhly s obrazem E18, přímá obnova, úplný průchod opožděnými zásahy a fyzické vzorkování s obrazem E19. Časová měření ovlivňuje i sestavení obrazu. `measure.py` a `scan.py` umí navázat na úplné řádky v rozpracovaném souboru. Nové výsledky zapisují do `results/`. Skript `verify.py` je svázaný s přiloženou pojmenovanou sadou. Pro nový úplný výpočet lze pracovat v samostatné kopii. Všechny soubory `.e19` a ID mohou obsahovat čitelný text. CRC slouží ke kontrole správnosti výpočtu a přenosu.
