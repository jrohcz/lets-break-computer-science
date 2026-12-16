# Reprodukce 24

Nech složky experimentů 20 až 26 vedle sebe jako v archivu. Příkazy se volají z adresáře 24. Kontroly čtou původní data. Překlady doporučujeme spouštět na jiné kopii než té, jejíž manifest chceš potom ověřovat.

## Čistá kontrola výsledků

```sh
python3 -B verify24.py
python3 -B receiver.py demo
```

První příkaz vystačí se standardní knihovnou Pythonu na stroji little-endian. Odvodí obě soustavy čísel ze zdrojových pozorování. Ověří odlišnost všech tříd a jejich přechody, porovná celá data obou strojů včetně všech mezistavů, ověří přenosy a dvanáctkrát vyzkouší chybný bajt v kopii měření. Součástí je kontrola pěti tříd schovaných pod původním číslem 988 i jednoho ztraceného bitu.

Druhý příkaz spustí samostatnou čtečku. Pro ni stačí přenést jen `receiver.py` a `choices.e24`, nejsou potřeba jiné skripty, model ani data experimentu. V ukázce se začíná až před poslední volbou. Když chceš zadat přímo kus cesty stroji, který sám pozná konec, použij tři argumenty. První je dosavadní číslo (0 na úplném začátku), druhý řetězec nul a jedniček, třetí dotaz. Výstup je nové číslo a ID, případně 65 535 pro nedokončené čtení.

```sh
python3 -B receiver.py 0 000000000000000000 459
python3 -B receiver.py 0 000001 459
```

## Pevná pravidla a původ dat

```sh
python3 -B choices.py
python3 -B one_more.py
python3 -B extended.py
```

Bez přepínačů se používá záznam modelu z 21 a již uložené dodatečné pozorování `results/and-farmer.u16`. Druhý příkaz s `--measure` nejprve znovu spočítá všech 262 144 odpovědí původního modelu na Macu. Pro první sestavení se používá `residual.compact()` z 21 s pevnou aritmetikou, varianty 0, 4 a 20. Výběr otázky je zaznamenán v `ONE-MORE-PLAN.md`. Srovnává se i překryv 172 032 řádků se starším měřením. Příprava a výpočet trvaly na původním hostiteli několik minut.

Obě tabulky jsou little-endian. Za 4 B značky a 4 B počtu otázek následuje 20 počátků intervalů po 4 B. Poslední položka je celkový počet tříd. Za nimi leží pro každé z 62 vstupních ID čtyři 16bitová čísla. První je číslo otázky, zbytek kóduje povolené výsledky. Jediná otázka 61 má tři pozorované odpovědi a zabírá dva bity. Ostatních 61 má každá dvě odpovědi a stačí jim po jednom bitu. Do 64bitového záznamu třídy se tedy vejde ještě jedna dvouhodnotová odpověď. Tabulka B má před přechody navíc dvojici nových vstupních ID a obě výstupní ID po dvou bajtech.

Po třinácté události už následují skutečné tabulkové přechody. Pro místní stav se načte dvojice následujících místních čísel po dvou bajtech. Při chybějícím externím okamžiku určí vybraný interval, jaké přičíst posunutí. Konečné řádky jsou zarovnány na násobek osmi bajtů.

| Položka | A | B |
|---|---:|---:|
| Identifikace, hranice, slovník odpovědí | 584 B | 592 B |
| Přechody | 663 064 B | 703 412 B |
| Výplň | 0 B | 4 B |
| Konečné řádky | 221 816 B | 277 080 B |
| Celkem | 885 464 B | 981 088 B |

Znalost úlohy má jinou cenu než proměnlivá minulost. Uvedené velikosti pevných pravidel nepovažujeme za minimální.

## Fyzické provedení

```sh
python3 -B build24.py --san
python3 -B build24.py --pxe --only-pxe --alone
python3 -B build24.py --pxe --capture
python3 -B dry24.py
```

Hostitelský běh sestaví C pomocí Clangu a ověří čtyři režimy, včetně pomocné kontroly každého místního stavu a vstupu. Přepínač `--san` používá AddressSanitizer a UndefinedBehaviorSanitizer. `--capture` uloží případné chybějící bloky arm64, jinak je srovná. Varianta `--alone` vytvoří samostatný obraz E24 o 17 472 B. Na Lenovu se měřila společná varianta o 142 768 B obsahující také pevná zapojení E25 a E26 a přijímač dvou bajtů, aby mezi pokusy nebyl potřeba další restart. Při sestavení hlásil Clang dvě nepoužité položky přejaté obsluhy, `rpc_total` a `put_dec`. Součástí žádného z těchto dvou obrazů není jazykový model. Ověření `dry24.py` volá totéž rozhraní v izolovaném lokálním překladu před přenosem na Lenovo.

Pro opakování na fyzickém stroji použij prázdné cílové cesty pro nová měření, zachovej zdrojové soubory a předem ověř, že právě ty řídíš vyhrazený uzel. Živé skripty samy neprovádějí restart. K pořadí měření patří následující kroky.

1. Ještě na běžícím obrazu E21 po jeho posledním měření a s připraveným modelem spusť `python3 -B model24.py --live`. Vrátí kontext do nuly. Před restartem proveď na témže modelu také kontrolní otázky `merges26.py --live` a `model27.py --live` z adresářů 26 a 27.
2. Pro další část je potřeba nový `build/event24.pxe`. Při nabídnutí obrazu zapiš čas a jeho skutečný SHA-256 do `results/pxe-event24.txt`. Po startu nejprve proveď měření obvodů 25 a 26 z jejich vlastních složek podle jejich návodů. Obě probíhají ještě před nahráním dat E24.
3. Na stejném obrazu spusť `python3 -B silicon24.py --live`. Soubory obou soustav pravidel mají společně 1 866 552 B. Přenášejí se po částech, po kontrole se už při výpočtu nemění. V režimu s časem musí odesílatel při každé volbě i čtení dodat správnou pozici. V samostatném režimu dostává příjemce vždy stejné označení režimu a proměnlivý je jen samotný vstupní bit. Pozici pozná z uloženého slova. Výstupní část nevidí původní prefix ani diagnostické záznamy.
4. Výsledek nové sady ověří a shrne `python3 -B verify24.py --record`. Samotné `--pending` před dokončením zkontroluje jen výpočty a hostitele, závěrečný souhrn tím nevznikne.

### Co přesně čteme zpět

`results/arm` a `results/x86` mají čtyři režimy v pořadí A s vnějším časem, A samostatně, B s vnějším časem a B samostatně. Každý obsahuje 64 bloků po 4 096 cestách. Po rozbalení zlib má záznam jedné cesty osmnáct 32bitových slov po jednotlivých krocích, pak 62 nebo 63 výstupních ID po dvou bajtech. Vše v pořadí od nejnižšího bajtu. Očekávané hodnoty počítáme z původních voleb a měřených odpovědí, nezískáváme je čtením vyrobeného pevného pravidla.

U hromadné kontroly vede připojený měřicí kód vstupy v pořadí podle čísla historie a čte každou odpověď. Číslo cesty patří zkušebnímu zařízení. Přijímač state24.inc dostává pouze právě zvolený bit, pevné označení varianty a případně externí polohu. U předání uprostřed čtení posílá klient teprve dalšími jednotlivými zprávami zbývající volby. Kontrolní záznamy, strojový kód, mezivýsledky výpočtu, síťové buffery a měřicí infrastruktura nejsou započtené jako proměnlivá informace o přečteném příběhu.
