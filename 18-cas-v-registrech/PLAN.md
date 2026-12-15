# 18 · Čas v registrech

Zadání přenesené z 13, 14 a 16–17 na skutečný M92P_BITNET_V1 z 15C. Po přerušení musí mít nový stroj při stejných vahách, pořadí aritmetiky a historii stejné budoucí odpovědi. Může zapomenout vše, co k nim nepotřebuje. Výstupy ze známé historie už nikdo nečte.

## Předem vybraná měření

- Kontrola na původním 15C. Pět referencí, 593 vygenerovaných tokenů. Po změně obrazu zopakovat. Žádné změny vah, opět použít export s CRC32 0x2a9820a4.
- Pět postupů na skutečném Ivy Bridge, v každém jedna UDP žádost se stejnou historií 11bitových ID. Režim 0 provádí 15C bez čtení slovníku. Režim 1 ukončuje poslední vrstvu po vytvoření K a V. Režimy 4 a 8 navíc přesunou čas do vektorových registrů. AUTO plánuje posloupnost bloků z předchozího měření na čipu. Žádné znovupoužití shodného prefixu.
- První trénink plánovače na umělých ID a oddělené hodnocení na jiných vstupech. Zahrnout délky 1, 2, 3, 4, 5, 7, 8, 9, 13, 16, 31, 32, 63, 64, 96, 128, 136, 160, 192, 224 a 254. Alespoň 5 náhodně uspořádaných opakování. Uvést i všechny prohry. Měřit TSC, energii celého pouzdra RAPL a koncový čas na klientu. Energie po jednotlivých krátkých dotazech podléhá kvantování.
- Hypotéza H1. Pro každou z délek od 64 výše bude medián poměrů času 0 / AUTO vyšší než 1,5. H2. Součet mediánů časů AUTO bude menší než 110 % součtu nejlepších mediánů pevných variant pro každou délku. Účet za kalibraci vést zvlášť. H3. Pro každou délku od 64 výše spotřebuje AUTO proti 0 méně energie na pouzdře podle mediánu párových poměrů. Žádný závěr o příkonu celého PC.
- Jakýkoliv rozdíl v platných bajtech K nebo V proti referenci diskvalifikuje variantu. Dále změnit jeden vstup úmyslně a ověřit, že kontrola reaguje. Při srovnání mezi procesory použít kontrolní součty a všechna následující ID. Tokeny lze přehrát i tehdy, když jsou vzorkované, při generování dalších odpovědí se předpokládá deterministický argmax.
- Přenos mezi počítači. Původní proces na Macu vydá prefix a skončí. Lenovo zrekonstruuje stav a dokončí text. Stejná úloha jako při nepřerušeném běhu. Přenos započítat i s hlavičkami aplikace. Vypočtenou velikost stavu porovnávat s platnou částí K a V. Nesrovnávat se skutečně změřenou rychlostí přenosu K a V bez kontrolního přenosu.
- Pro délku n je přenášená historie posloupnost n již spotřebovaných ID. Nejnovější ještě nespotřebované ID pro první pokračování jde zvlášť. Jedna sekvence na zařízení, bez trvalého zápisu. Žádná optimalizace volného generování budoucích tokenů se v H1–H3 nepředpokládá.
