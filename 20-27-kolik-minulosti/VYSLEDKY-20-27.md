# Kolik minulosti musí přežít

**Jakou možnost chce člověk ještě mít, až už původní události nebudou dostupné?** Zkoušeli jsme tuhle otázku převést až na počet poloh v paměti, na pohyb mezi nimi a na skutečné předání z Macu mini do starého Lenova a zpět.

Nejkratší cesta k výsledku vede přes [dva bajty mezi stroji](26-jeden-okamzik/PREDANI.md) a [právo rozmyslet si to](27-muzu-si-to-rozmyslet/README.md). [Čtečku](26-jeden-okamzik/Dva-bajty.html) lze otevřít místně bez serveru. Po otevření je na výběr dvojice `little` a `box`. Nejdřív nech obě hodnoty 4 a zvol „Dokončit se čtyřkami“. Vrať se před dvojici a u `box` nastav 20.

## Rozhodující příklad

Počet povolených oprav je známý při předání. Všechny možnosti čtení už byly zvoleny. Člověk se smí zeptat, které slovo by stejný natrénovaný model vybral po ` and farmer`. Pak smí změnit některou dřívější volbu a dostat novou odpověď. Sám text tím nemění.

| Co ještě smí člověk udělat | Rozlišitelných minulostí | Nejméně bitů v pevné zprávě |
|---|---:|---:|
| Přečíst odpověď | 2 | 1 |
| Případně jednu volbu opravit | 10 832 | 14 |
| Případně opravit i podruhé | 134 948 | 18 |
| Opravovat libovolně dlouho | 262 144 | 18 |

Sedmnáct bitů má 131 072 možných hodnot. Po dvou opravách by tak chybělo 3 876 míst. Některé historie pořád můžeme spojit. Při neomezených opravách už nezbývá ani jedna taková dvojice. Stačí si všimnout, že `had` vyšlo v lichém počtu případů. Kdyby se dvě různé historie nedaly rozlišit žádnými společnými opravami, všechny kladné odpovědi by se daly spárovat.

Z toho při osmnácti uložených bitech a nejvýše jednom pohybu na opravu vyjde překvapivě konkrétní zapojení. **Každá lidská volba musí ovládat stále tentýž přepínač.** Rozhodnout lze ještě o názvu a orientaci. Přes stavové čtverce to dokazuje [pokus 27](27-muzu-si-to-rozmyslet/README.md). Rozpoznání odpovědi zařídí pevné propojení mezi přepínači a výstupem.

## Co propojilo osm pokusů

| Pokus | Co jsme chtěli nechat zmizet | Kde jsme narazili na hranici |
|---|---|---|
| [20 · Šest bitů](20-sest-bitu-minulosti/README.md) | Banka 64 variant vah z pokusu 17 | Banka o 147 906 560 B šla odstranit. Po návratu k jediným vahám muselo podle dovolených otázek přežít 0, 1 nebo 6 bitů. |
| [21 · Okamžik](21-ktery-okamzik-zmizel/README.md) | Jednotlivé volby během téhož čtení | Volba na počáteční značce mizí. Při dostatečné nabídce pokračování je pro 18 dalších voleb nutných 18 bitů. Lenovo ověřilo 131 073 odlišitelných cest přes 2 164 256 odpovědí. |
| [22 · Pohyb](22-jeden-pohyb/README.md) | Přepis více poloh najednou | Šest bitů stačí k pojmenování 64 možností. Při svobodné změně na kteroukoli z nich jediným pohybem je potřeba přesně 63 binárních poloh. |
| [23 · Zapomenutí](23-jeden-bit-zapomneni/README.md) | Zbytky dřívějších cest v samotné paměti | Při 63 polohách je nelze sjednotit stejnou posloupností povolených voleb. Při 64 už ano, v předvedeném návrhu po 230 krocích. |
| [24 · Nová otázka](24-kdy-zmizela-minulost/README.md) | Rozdíl mezi pěti rozečtenými příběhy | Jediná nová otázka se dvěma odpověďmi vyžaduje při zachování dosavadních kódů až tři bity navíc. Nově odvozený celý zápis se známou fází se dál vejde do 16 bitů. |
| [25 · Pořadí](25-poradi-udalosti/README.md) | Jeden bit pracovní paměti při předávání 18 voleb | V žádném pevném pořadí při předávání po jedné volbě nestačí bajt. Chybí nejméně pět stavů. |
| [26 · Společný okamžik](26-jeden-okamzik/README.md) | Povinnost čekat mezi dvěma volbami | Při jediném souběhu pozic 7 a 18 v daném pořadí klesne nutná šířka z 9 na 8 bitů s fází zvenčí a z 11 na 10, když stroj poznává konec sám. |
| [27 · Oprava](27-muzu-si-to-rozmyslet/README.md) | Staré volby po hotové odpovědi | Vrátí je do hry už právo na opravu. Při neomezených opravách rozhoduje i to, zda má výsledek trvale ukazovat přímo jedna uložená poloha. |

Počítáme různé věci. V 25 a 26 během předávání původní volby teprve přicházejí. V 27 se předání odehrává po jejich dokončení. Šířka přenosu, počet fyzických pohybů a velikost pevných pravidel se nesmějí sčítat jako stejné veličiny.

## Jak odvodit potřebné chování

1. Uveď, co má člověk uvidět a které zásahy mu ještě zůstávají otevřené. Započítej i případnou možnost poznat, kolik času uběhlo.
2. Pro dvě možné minulosti vyzkoušej pokaždé stejnou budoucnost. Jediné odlišné požadované pozorování znamená, že je stroj už teď musí rozlišit.
3. Spoj jen ty minulosti, pro které se shodují všechny slíbené budoucí odpovědi. Jejich společná značka představuje vše, co je třeba přenést, pokud jsou na obou koncích tatáž pravidla. U měřené konečné úlohy lze přechody odvodit rozdělením odpovědí podle příštího zásahu.
4. Zeptej se, jaký pohyb hmota dovoluje. Nestačí spočítat počet různých případů. Musí mezi nimi vést i fyzicky povolené změny.
5. Odevzdej značku jinému příjemci. Další volbu dej až potom. Nakonec změň jediný předpoklad a najdi dvě cesty, které nový požadavek odliší. Tím zjistíš, co už z předání nejde získat.

Tento postup vychází z [kalendáře 13](https://github.com/jrohcz/physics-to-silicon/tree/90fcd1bd4a344475f033e7d5e414ba033961b184/13-calendar-from-behavior), [geometrie 14](https://github.com/jrohcz/physics-to-silicon/tree/90fcd1bd4a344475f033e7d5e414ba033961b184/14-state-geometry) a [skutečné konstrukce v pokusu 17](https://github.com/jrohcz/physics-to-silicon/blob/90fcd1bd4a344475f033e7d5e414ba033961b184/17-cortical-rup-silicon/payloads/zero_os_cortical_rup.c#L747-L765). Pokus 17 vytváří 64 předem daných variant jednoho natrénovaného modelu z 15C. Není zde 64 nezávislých tréninků. Udržovali jsme přesně určenou část chování skutečného modelu na pevné větě.

## Co bylo skutečně ověřeno

Původní model byl spuštěný na ARM i na x86. Úplná tabulka odpovědí pro ` and farmer` pochází z Macu. Vybraní svědci se přehráli také na Lenovu původním modelem. Z této tabulky odvozené přijímače pak prošly všechny své předepsané případy na obou CPU. V dalších obrazech Lenova už nebyly potřeba váhy. Všechny programy, zapojení, kontrolní případy i měření jsou v příslušných složkách. Pro FPGA proběhla syntéza a kontrola hradel, fyzické FPGA nebylo osazeno.

Pevné čtení ` and farmer` je záměrný výřez. Za pravidla, přístup ke vstupům a zkušební zařízení se platí zvlášť. Nejde o kompresi libovolného jazykového modelu, všeobecnou náhradu programování ani měření úspory energie u nenainstalovaného obvodu. Přesná tvrzení se vždy týkají konkrétních požadavků uvedených v daném pokusu.

### Ověření archivu

Po rozbalení v kořenové složce spusť `python3 -B overit.py`. Volba `--jen-soubory` kontroluje pouze SHA-256. Volba `--plne` opakuje i další nezávislé výpočty a zkouší skutečnou čtečku. Vyžaduje Clang a Node.js. Ověření je místní a Lenovo k němu není potřeba. Podrobnosti jsou v jednotlivých souborech `RUN.md`. [Stav zařízení po měření](STAV-LENOVO.md) je samostatný protokol.
