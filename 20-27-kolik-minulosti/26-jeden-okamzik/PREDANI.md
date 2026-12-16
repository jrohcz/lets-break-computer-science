# Dva bajty mezi dvěma čipy

[Otevřít čtečku](Dva-bajty.html) · [Před dvojicí](results/messages/before.e26) · [Po 00](results/messages/after-00.e26) · [Po 01](results/messages/after-01.e26) · [Záznam přenosu](results/relay.json)

Čtečka je soběstačná. Lze ji otevřít místně, uložit stav během čtení a soubor otevřít v další kopii čtečky. Zobrazené počty dokončení jsou počty možných zbývajících voleb. Nejde o pravděpodobnosti modelu.

## Rozhodnutí, které přišlo až po přenosu

1. Na Macu začal první proces od nuly. Dostal jen volby `0010000000` v pořadí [pokusu 26](README.md). Vydal číslo **547**. Proces skončil.
2. Lenovo dostalo ve zprávě `23 02` a potvrdilo stav 547. Potom jsme odděleně odečetli, že čeká. Teprve další zpráva určila, jak číst ` little` a ` box`. Na Lenovu běžela vlastní realizace desetibitového zapojení. Při tomto pokusu nemělo načtené ani tabulky z 24, ani váhy modelu.
3. Na Macu jsme z odpovědi vzali hodnotu stavu. Do prázdného pracovního adresáře jsme uložili stále stejnou čtečku a soubor `word.e26` se dvěma bajty. Nový proces dostal tento soubor a šest dalších voleb. Žádné dřívější vstupy, počet kroků ani čekající správná odpověď. Dokončení rozpoznal sám.

| Krok u dvojice | Vrácený stav | Soubor v hexadecimálním zápisu | Šest nul | Možnosti „was“ | Možnosti „had“ |
|---|---:|---|---|---:|---:|
| 4 a 4 | 807 | `27 03` | was | 47 | 17 |
| 4 a 20 | 782 | `0e 03` | had | 15 | 49 |

**Ani při návratu zpráva ještě neurčovala výsledné slovo.** Z 807 zkus místo šesti nul `000001`. Ze 782 zkus `010000`. V obou případech se výsledek otočí. Ověřili jsme všech 64 dokončení u obou skutečně vrácených stavů.

### Co se do zprávy nevešlo

Číslo 547 má ve své fázi jediný možný začátek. Předání právě tohoto čísla by samo ještě neukázalo, že se dá něco zapomenout. Po společné události existují následující cesty se stejnou zprávou. Zápisy v seznamu jsou už přijaté bity, nikoli pořadí slov ve větě.

| Stav | Prvních dvanáct voleb předávaných v jedenácti krocích |
|---|---|
| 807 | `001000000000`, `001110000101`, `101000010111`, `101110010110` |
| 782 | `000010000111`, `001000000001`, `001000101011`, `010110101011`, `011100110011`, `111000000101` |

Každou z deseti cest jsme doplnili všech 64 způsoby. Celé historie jsme převedli do časového pořadí a před změnou obrazu je ještě přehráli od začátku v [původním modelu na M92p](results/merge-model.jsonl). Vždy dvě alternativní otázky ze stejného okamžiku. Po ` and farmer` souhlasí při stejném dokončení všechny výsledky v dané skupině. Při jiné otázce ` Everyone` už se uvnitř skupiny liší výsledky u 38 ze 64 dokončení pro 807 a 21 ze 64 pro 782.

Například po stejných šesti nulách při 807 mohou za zprávou stát historie 512 i 837. Obě po ` and farmer` odpoví ` was`. Po ` Everyone` vrátí první ` else` a druhá ` said`. Z pouhého čísla 807 už obě správné odpovědi na novou otázku získat nelze. Ještě zajímavější je ponechat stejnou otázku a změnit jen právo člověka [opravit jedno dřívější rozhodnutí](../27-muzu-si-to-rozmyslet/README.md).

## Účet a hranice

- Dvoubajtový soubor obsahuje jedinou hodnotu od 0 do 1 022, nižší bajt napřed. Využito je deset bitů. Není tu označení verze ani kontrolní součet. Stejná pravidla jsou předem dohodnutá.
- Tabulka čtečky má **5 148 B**. Obsahuje 60 B záhlaví, dvě navazující čísla pro každý z 1 023 stavů a další dvě pro každý z 249 stavů před společnou dvojicí. Každé číslo leží ve dvou bajtech. Pravidla se sdílejí mezi všemi historiemi. Rozhraní stránky a její text jsou navíc.
- **Po síti nešly pouhé dva bajty.** U příchozího stavu přidává měření 24 B vlastní hlavičky, odpověď má 48 B včetně čtyřbajtového výsledkového pole. Při vrácení používáme ze čtyř bajtů spodní dva, vyšší jsou nulové. Pro jednu větev v záznamu jsou čtyři požadavky celkem 98 B a čtyři odpovědi celkem 192 B před UDP, IP a Ethernetem. Stav přišel odděleně od volby. Experiment neměří minimální provoz na drátu.
- [Úplný přenos všech stavů](results/relay-all.bin) má 4 092 záznamů, každý 8 B. Pořadí je podle výchozího stavu, uvnitř podle vstupů 00, 01, 10, 11. První a druhé číslo u16 jsou vložený a vrácený stav. Poslední u32 je nový stav se signálem dokončení na bitu 16 a odpovědí „had“ na bitu 17. Vše little-endian. Závěrečný stav jsme vrátili na nulu.
- Vznik a přenos odpovědi jsou oddělené od diagnostiky. Celé záznamy cest pro ověřování nepatří do stavu přijímače. Čtečka, pravidla, síťová obsluha, pracovní mezivýsledky a kontrolní vybavení zabírají vlastní paměť. Nejde o tvrzení, že v počítači zůstaly fyzicky jen dva bajty nebo že lze tímto souborem přenést libovolný rozhovor.

[Plán přenosu](PASS-PLAN.md) · [Doplnění kontroly ztráty](MERGE-PLAN.md) · [Čtečka](receiver26.js) · [Reprodukce](RUN.md)
