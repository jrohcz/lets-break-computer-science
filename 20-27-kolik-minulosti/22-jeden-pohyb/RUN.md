# Kontrola a opakování experimentu 22

Složky `20-sest-bitu-minulosti` a `22-jeden-pohyb` mají ležet vedle sebe. Tyto příkazy se spouštějí v adresáři 22. Kontrola hotových výsledků používá standardní knihovnu Pythonu. Volitelné přepočty vyžadují Clang nebo nástroje uvedené níže.

```sh
python3 -B verify22.py
python3 -B verify22.py --search
python3 -B hardware.py --san
python3 -B hardware.py --pxe
```

První příkaz zopakuje odvození zapojení z obou měření, zkontroluje aritmetický certifikát, konstrukce, všechny naměřené pohyby a odpovědi, ověří redukovaný záznam sítě a odmítne dva záměrně jiné výsledky. Druhý navíc přeloží a zopakuje hledání v rodině lineárních dekodérů a omezenou zkoušku kruhů. Třetí testuje C s AddressSanitizer a UndefinedBehaviorSanitizer. Poslední přepočítá chování na hostiteli a sestaví síťový obraz M92p pomocí shodného základu jako 20. Jiná verze překladače může změnit otisk obrazu. Archivní manifest je vhodné ověřit před sestavením nebo pracovat v jeho kopii.

## Ověření obvodu

`future.v` vzniká z přesných odpovědí původního měření. Tabulka 64 × 2 044 se nejprve porovná mezi Macem se všemi vahami a M92p s měnitelným sloupcem. Výsledný popis zapojení používá jednu hranu události a průběžné čtení. Počáteční hodnotu volíme nulovou. Vlastní přechodová rovnice platí pro libovolný počáteční zápis.

Záznam `results/lut.json.z` obsahuje po rozbalení zlib zapojení vstupů a výstupů, všech 63 dvojic Q a D a každý čtyřvstupový uzel jako čísla vodičů a 16bitovou tabulku. Při extrakci se kontroluje typ každé buňky i společný vstup události. Neobsahuje pomocná jména původního nástroje. Přepočet se v době měření podařil s Pythonem Homebrew 3.14 a stejným vydáním Yosys jako u 13. Pro izolovaný překlad jsme závislosti umístili pod `build/eda`. Do globální instalace nejsou potřeba.

```sh
python3 -m pip install --only-binary=:all: --target build/eda yowasp-yosys==0.71.0.0.post1285 yowasp-runtime==1.96 wasmtime==47.0.1
/opt/homebrew/bin/python3 -B generate.py --synth
/opt/homebrew/bin/python3 -B netcheck.py --fresh
```

V jiném prostředí uprav cestu k Pythonu. U zdejšího systémového Pythonu dva pokusy spustit Wasmtime skončily signálem SIGKILL. Na původ chyby nespoléháme. Překlad i zpracování jeho výstupu doběhly v druhém prostředí. Stejnou síť lze kdykoliv ověřit přímo z uložených dat bez Wasmtime.

Kontrola uvnitř `netcheck.py` má dvě části.

1. Z tabulek od každého vstupu Q odvodí afinní výrazy nad GF(2). U každého použitého hradla zkouší celou lokální tabulku pro přípustné stálé vstupy. Najde přesně požadovaných šest parit. Překladač používá jednu z nich také ve tvaru dvou dílčích parit. Kontrola připustí pro první část libovolnou pomocnou hodnotu, druhou určí podle jejich prokázaného XOR a prověří obě možnosti.
2. Za tímto řezem kontrola závislostí ověří, že každý vstup D používá nejvýše svůj vlastní nezpracovaný bit, paritní informace a příkaz. Čtečka vidí jen otázku a paritní informace. Pak se celá síť za řezem vyhodnotí pomocí přesných bitových tabulek. Jednotlivé vstupy D pokrývají 2¹⁵ kombinací, výstupy čtečky 2¹⁸. Patří sem i pomocný bit a nepoužívaná ID 0 až 3. Nejde o vzorkování 63bitové paměti. Důkaz používá omezení závislostí, takže nemusí procházet všechny fyzické zápisy jednotlivě.

Kontrola závisí na konkrétní struktuře sítě. Jiná optimalizace může vyžadovat přizpůsobení místa řezu. Samotné snížení počtu buněk není důkazem shody.

## Skutečný M92p

Pokud již samostatně běží čerstvý obraz `build/event.pxe` na vyhrazeném stroji z 15C, v prázdné kopii výstupních cest lze spustit

```sh
python3 -B bench22.py --live
python3 -B loops.py --live
```

První běh očekává počáteční nulu. Druhý začíná tam, kde první skončil. Nemění se žádný model, protože v obrazu není. Na původní laboratorní lince odpověděl identifikátor `0x22003f01`. Hostitel snímá obě části osmibajtového slova při zastavené posloupnosti změn a kontroluje vzdálenost, polohu i pozorovanou barvu. Závisí to na výhradním přístupu k tomu jedinému stroji. V protokolu zůstávají pomocná čtení vnitřního slova pro měření. Otázky definující pozorovatelné chování jsou pouze požadavky na ID. Pokud by člověk směl pozorovat i samotné vnitřní slovo, šlo by o jiné chování.
