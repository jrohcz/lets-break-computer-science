# 23 · Jeden bit navíc, aby šlo zapomenout

Výchozí pozorování E22. Po změnách má fyzická minulost 0 mnoho možných zápisů. U každých dvou shodně čitelných zápisů se v použité konstrukci jejich fyzický rozdíl zachová po každé společné sérii příkazů.

## Předem určená zkouška

Zachováme všech 64 voleb cíle i všech 2 044 otázek. Změna cíle smí pohnout nejvýše jedním uloženým bitem. Po každé jednotlivé události musí být dostupná správná odpověď. Přidáme jediný požadavek. Má existovat předem pevná konečná posloupnost **obyčejných voleb**, která všechny možné počáteční zápisy přivede do téhož fyzického zápisu. Žádné čtení ven během rozhodování o posloupnosti, žádný nový příkaz a žádná informace o poloze v posloupnosti uvnitř stroje. Mezilehlé cíle jsou viditelné. Nejde o tajné ani okamžité vymazání celé fyzické paměti procesoru. Počítáme pouze paměť chování mezi ustálenými událostmi.

1. H1. S 63 bity to nedokáže žádný stroj z E22. Každý přechod mezi barvami je prosté párování, protože pro pohyb tam a zpět je jediný soused. Stejná posloupnost proto dva odlišné zápisy stejné minulosti nikdy nesloučí.
2. H2. Se 64 bity stačí dvě vrstvy téhož zápisu s různým čtením. Prvních 63 souřadnic nese XOR čísel zapnutých míst. Poslední bit přepíná význam výsledku podle lineární permutace f. Kandidát f je posun šestibitového slova s redukcí podle x⁶ + x + 1 nad GF(2). Ověřit cyklus všech 63 nenulových slov a vztah f⁶ = f + I.
3. H3. Pokud jsou hypotézy správné, vynulují všechny zápisy dva příkazy 0 následované 57 čtveřicemi tvaru s, f(s), 0, 0. Bereme s = fⁱ(1) od i = 56 dolů do nuly. Při cíli f(s) z první vrstvy s může pohyb překlopit buď polohu s XOR f(s), nebo jen významovou vrstvu. Volbu provést podle dnešního obsahu této polohy, bez historie řízení. Jedna cesta odstraní jedničku, druhá ponechá nulu. Vyšší již odstraněné pozice zůstanou v klidu.
4. Odvodit důkaz pro všechny zápisy i vstupy, znovu sestavit obvod a kontrolovat na M92p. Použít společné posloupnosti na E22 i E23 a kontrolovat fyzické slovo po každém jednotlivém příkazu. Zkusit zápornou kontrolu s přerušením posloupnosti. Zvlášť uvést počet kroků a potřebné externí vstupy. 230 je kandidát na horní mez, nehledáme nejkratší posloupnost.

Zastavit jakékoli vedlejší hledání lepší konstanty, jakmile bude vyřešena možnost a minimální počet prvků. Toto je otázka ceny zapomenutí informace, která již nepatří do lidského výstupu.
