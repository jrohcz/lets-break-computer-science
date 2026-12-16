# 23 · Jeden bit navíc, aby šlo zapomenout

Dvě minulosti dávají na každou dovolenou otázku stejnou odpověď. Uvnitř se liší v 57 uložených bitech. **Lze tu stopu odstranit obyčejným používáním stroje tak, že předem nevíme, kterou z těch minulostí měl?**

Na Lenovu jsme na dvě různá počáteční slova pustili týž seznam 230 voleb. U stroje s 63 místy se rozdíl ani jednou nezmenšil. U nového stroje se 64 místy zbýval po předposlední volbě jediný rozdíl. Po poslední oba skončily na samých nulách. Stejné cíle dávaly u obou strojů stejné odpovědi. Přitom nikdo stroji nesdělil, že probíhá zapomínání.

[Plán](PLAN.md) · [Důkaz pro každou mocninu dvou](RODINA.md) · [Postup ověření](RUN.md) · [Pravidlo pro Lenovo](state23.inc) · [Přímé zapojení](future23.v)

## Přesná otázka

V [E20](../20-sest-bitu-minulosti/README.md) vzniklo 64 rozlišitelných reakcí na pokračování stejného textu. Každou z nich určuje úplný řádek 2 044 ID. Jako v [E22](../22-jeden-pohyb/README.md) může člověk kdykoli zvolit kterýkoli řádek, pak z něho libovolně číst a znovu jej změnit. Výběr smí změnit nanejvýš jeden uložený bit. Po každé jednotlivé události musí být čitelný právě vybraný řádek. Příkaz nemusí zůstat k dispozici.

Přidáváme jedinou podmínku. Musí existovat **jeden pevný seznam běžných voleb**, který všechny možné počátky svede do stejného fyzického zápisu. Vysílač volby posílá bez zpětné vazby. Nový stroj nemá žádný zvláštní povel pro zapomenutí, polohu v seznamu ani druhou proměnlivou paměť. Mezi volbami se smějí objevit různé veřejné řádky. Toto omezení má význam. Kdybychom požadovali, aby i během zapomínání stále zůstával vidět jeden a týž řádek, řešili bychom těžší úlohu.

## Co je vynucené bez ohledu na provedení

Každý dosažitelný zápis musí mít po ruce 63 jiných sousedů pro ostatní cíle. Přesně 63 bitů znamená, že každý soused je využitý. Každé barvě patří 2⁵⁷ fyzických slov. Z libovolného slova barvy s vede jediná hrana k požadované jiné barvě t. Zpět vede jediná možná hrana k s, tedy přesně ta samá. Požadavek s na s musí zůstat na místě.

Proto pro jakoukoli dvojici barev vznikne vzájemně jednoznačné párování. Žádná společná posloupnost nedokáže dva odlišné zápisy téže barvy spojit. To platí i pro jiný nelineární stroj s 63 bity. Stálá velikost rozdílu 57 je už vlastností konkrétního E22. Obecně máme dokázanou jen nenulovost.

Přidáme jeden bit a změníme pravidlo výběru. Následující konstrukce dokazuje přesné minimum **64 uložených bitů**. Samotné přidání nevyužitého bitu by nepomohlo. Jeho úlohou je umožnit dvě různé cesty ke stejné odpovědi.

## Jak se dá zapomenutí odvodit

Očíslujme spodní místa 1 až 63. Označme a XOR všech čísel u zapnutých míst. Změna místa d tak změní a na a XOR d. Pohyb na místě 0 vždy znamená klid. Poslední bit b rozhoduje o významu. Dole (b = 0) čteme a. Nahoře (b = 1) čteme f(a).

Pro Lenovo jsme zvolili f(a) jako posun o bit vlevo v šesti bitech s následným XOR 3, když se ztrácí nejvyšší jednička. Je to permutace. Začíná cyklem 1, 2, 4, 8, 16, 32, 3, 6, 12, … a projde všemi 63 nenulovými hodnotami. Nula se nemění. Pro všech 64 hodnot platí f⁶(a) = a XOR f(a). Obě tvrzení se dají přímo [ověřit](law.py).

**Při každé volbě t platí stále stejné pravidlo.**

1. Dole obvykle otoč místo d = a XOR t. Pokud je však a nenulové, t = f(a) a místo d je vypnuté, přepni pouze b. Nové čtení samo dá požadované t.
2. Nahoře otoč místo a XOR f⁻¹(t). Jedinou výjimkou je a = t = 0. Tehdy se vrať dolů přepnutím b, čtení dál dává nulu.

Dvě nuly vždy dostanou stroj dolů se součtem a = 0. To ještě neznamená prázdnou paměť.

Nyní pro i od 56 do 0 vezměme s = fⁱ(1), t = f(s) a d = s XOR t = fⁱ⁺⁶(1). Zadejme **s, t, 0, 0**. Před každou čtveřicí jsme dole se součtem nula.

| Původní místo d | Otočená místa po řadě | Účinek |
|---|---|---|
| 1 | s, d, t, žádné | d zhasne, změní se dvě místa s nižším indexem v cyklu |
| 0 | s, b, s, b | vše se vrátí do původního stavu |

První pohyb nemění d. V prostředním kroku se o cestě rozhodne z jeho skutečné hodnoty. Obě cesty končí dole se součtem nula. Protože postupujeme sestupně, vyšší vyřízené polohy zůstávají vyřízené. Po 57 čtveřicích mohou zbýt jen místa 1, 2, 4, 8, 16, 32. Jejich XOR je nula pouze tehdy, když jsou všechna vypnutá. **Dvě nuly a 57 čtveřic stačí pro všech 2⁶⁴ slov.** Kratší seznamy jsme nevylučovali.

Naopak z nuly lze každé slovo připravit běžnými volbami. Vektory změn {s,t,d} jsou nezávislé díky poslednímu místu d a pokrývají všechna slova se součtem nula. Požadavky t, s, 0 každou trojici přičtou bez zvláštní větve, protože f(t) ≠ s. Nahoře se totéž provede s f(t), f(s), 0. Horní patro s prázdným spodkem lze zvolit pomocí 1, 2, 0. Pro požadovaný zápis s nenulovým a si připravíme zápis s otočeným místem a a toto místo nakonec vrátíme. [Generátor počátků](law.py) používá tuto cestu. Měření nepotřebuje příkaz pro přímý zápis do paměti.

## Co bylo skutečně změřeno

| Počet voleb | 0 | 2 | 42 | 82 | 122 | 162 | 202 | 226 | 229 | 230 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Rozdíl ve slovech E22 | 57 | 57 | 57 | 57 | 57 | 57 | 57 | 57 | 57 | 57 |
| Rozdíl ve slovech E23 | 57 | 57 | 47 | 37 | 27 | 17 | 7 | 3 | 1 | 0 |

- Dvě počáteční slova na obou obrazech byla `6727776813577002333` a `189752216211595816`. Pocházejí z [předchozího fyzického běhu](results/before.json). Na E23 jsme použili celkem 16 počátků včetně nul, samých jedniček a druhé vrstvy. Po každém kroku jsme získali celé slovo zpět a ověřili odpovědi na ID 17 a 284. Zvolený seznam nepotřeboval tato čtení. Po 229 požadavcích zůstala v souboru počátků dvě slova, po 230 jen nulové. [Všech 16 cest](results/merge.jsonl)
- Na M92p proběhlo samostatně všech [4 096 dvojic voleb](results/moves.jsonl) a [130 816 čtení](results/answers.jsonl) bez rozdílu proti E20. U každého řádku byl zápis před čtením i po něm stejný. Na konci jsme znovu použili 230 voleb a [přečetli úplnou nulu](results/last.json).
- Obraz pro x86 má 12 296 B včetně startu, sítě a pravidel odpovědí o 3 999 B. Obě implementace na CPU rezervují pro stav osm bajtů. E22 využívá 63 bitů, E23 všech 64. Hammingovu vzdálenost měříme mezi ustálenými hodnotami tohoto slova. Celý CPU, buffery nebo počet pohybů tranzistorů tento účet nepopisuje.
- [Syntéza pro iCE40](results/synthesis.json) dává 64 klopných obvodů a 3 180 tabulek se čtyřmi vstupy bez blokové RAM. [Samostatná kontrola](net23.py) ověřila funkci výsledného zapojení pro všechna počáteční slova, povely i otázky. Fyzicky běžel x86. Desku FPGA jsme neprogramovali.
- [Obecný důkaz](RODINA.md) ukazuje stejnou cenu jednoho bitu navíc pro 4, 8, 16, 32, 64, … rozlišitelných možností. Používá jiné uspořádání pozic, takže výsledek nezávisí na šťastném výběru šestibitového polynomu.

**Co se ztratilo a co zůstává.** Člověku byla cesta nerozlišitelná už před pokusem. Teď se může ztratit i z vlastního uloženého slova. Vstupy posloupnosti jsou v tomto pokusu viditelné a stojí 230 běžných voleb. Nic zde nedokazuje smazání ostatních stop ve stroji, cenu v joulech ani vlastnost obecného jazykového modelu.
