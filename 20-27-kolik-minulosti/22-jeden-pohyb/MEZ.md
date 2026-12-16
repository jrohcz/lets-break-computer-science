# Dvě změny vyžadují nejméně dvanáct bitů

Tady je samostatný důkaz dolní meze v otázce 2. Zahrnuje nepoužité polohy, nadbytečné zápisy téže minulosti i nelineární dekodéry. Vznikl až po plánu pokusu. Malé výpočty a všechna použitá čísla reprodukuje [kontrola](bounds.py).

## Co musí platit lokálně

Označme 64 rozlišitelných budoucností jako barvy. Po každé libovolně dlouhé historii musí být dostupná každá barva na vzdálenost nejvýše dvě změny. V deseti bitech je takových míst včetně středu jen 1 + 10 + 45 = 56. Zkusme jedenáct.

V jedenáctirozměrné binární krychli vezmeme **jen dosažitelné** vrcholy S. Jejich počet je M. Každý vrchol v S má jednu barvu. Uzavřená koule B(x) do vzdálenosti dvě má 67 vrcholů. V každém bodě krychle, i mimo S, označíme počty vrcholů barvy c v kouli jako F_c(x). Mimo S nemusí být přítomny všechny barvy. Pro x z S platí

$$F_c(x)\ge1,\qquad h(x)=67-\sum_c F_c(x)\in\{0,1,2,3\}.$$

Počet h(x) je počet nedosažitelných míst v kouli. Označme jeho průměr na S jako u. Dvě koule mají podle vzdálenosti středů 0, 1, 2, 3, 4, … průnik velikosti 67, 22, 22, 6, 6, 0, … To lze ověřit vypsáním dvojic nebo prostým počítáním.

**Lokální krok.** V žádném dosažitelném středu se neopakuje jeho vlastní barva do vzdálenosti dvě. Žádná barva nemůže mít v téže kouli čtyři výskyty.

Pro h = 3 je to okamžité, na každou barvu zbývá přesně jedno místo. Pro h ≤ 2 položme

$$Z_c=\sum_{y\in B(x)}F_c(y).$$

Každá barva je vidět z každého dosažitelného y, takže Z_c ≥ 65. Součet všech Z_c je nejvýše 67² = 4 489. Podle průniků koulí přispívá střed x vlastní barvě 67, každý další výskyt v B(x) přispěje 22 a každý výskyt ve vzdálenosti 3 či 4 přispěje 6.

Pro c odlišnou od barvy středu jsou proto při jednom až čtyřech blízkých výskytech dolní meze Z_c postupně **70, 68, 66, 88**. Například 22 + 7 × 6 = 64 nestačí. Při jednom výskytu každé barvy je základ 67 + 63 × 70 = 4 477. Zbývá nejvýše 12. Máme nanejvýš tři dodatečné výskyty. Čtvrtý výskyt jedné jiné barvy potřebuje všechny tři a zvýší základ o 18. Druhý výskyt vlastní barvy stojí 22 a dva zbývající mohou ušetřit nanejvýš 4. Obojí je nemožné. To dokazuje lokální krok.

## Dvojí horní odhad překryvů

Počítejme na celé krychli normalizovaný počet uspořádaných párů různých bodů téže barvy ve stejné kouli.

$$T=\frac1M\sum_{x\text{ v celé krychli}}\sum_c F_c(x)(F_c(x)-1).$$

Pro středy v S máme při h = 0, 1, 2, 3 nanejvýš 8, 6, 2, 0 takových párů. Největší povolená četnost je tři. Příspěvek uvnitř S po dělení M tedy nepřesáhne 8 − 2u.

- V kouli kolem **libovolného** středu je nejvýše šest výskytů téže barvy. Jejich vzájemná vzdálenost je aspoň tři. Po přesunutí středu do nuly tedy mohou tvořit nejvýše pět disjunktních dvojic zapnutých bitů a jeden samostatný bit. Pokud je přítomen střed sám, není tam spolu s ním žádný další stejné barvy. Mimo S tak pro každé c platí F_c(F_c−1) ≤ 5F_c. Součet všech F_c mimo S je přesně Mu díky symetrii sousednosti. Dostáváme **T ≤ 8 + 3u**.
- Každá dvojice, kterou počítáme, má vzdálenost tři nebo čtyři. Patří do přesně šesti koulí. Nanejvýš tři jejich středy mohou být mimo S, protože všechny leží v kouli kolem jednoho z dosažitelných členů dvojice. Příspěvek vně je tedy nejvýše stejný jako uvnitř. Odtud **T ≤ 16 − 4u**.

## Dolní odhad bez předpokladu pravidelného rozmístění

Pro libovolnou množinu A bodů krychle použijme znaménka

$$\chi_I(x)=(-1)^{\sum_{i\in I}x_i}.$$

Součin dvou znamének závisí na rozdílu bodů. Součet součinů přes všechny množiny I velikosti r je při vzdálenosti d roven

$$K_r(d)=\sum_{j=0}^r(-1)^j{d\choose j}{11-d\choose r-j}.$$

Binomické koeficienty s neplatným počtem jsou nulové. Pro libovolné r tedy platí

$$\sum_{x,y\in A} K_r(d(x,y))=\sum_{|I|=r}\left(\sum_{x\in A}\chi_I(x)\right)^2\ge0.$$

Kombinace s malými celočíselnými koeficienty dává přesný kontrolovatelný odhad.

$$P=120+65(K_1+K_{11})+20(K_2+K_{10})+3(K_3+K_9).$$

Hodnoty P na vzdálenostech 0 až 11 jsou postupně

```text
2880  1280  1280  384  384  0  0  -64  -64  0  0  0
```

Vezměme jednu barvu s m body. Žádné dva její body nemají vzdálenost 1 ani 2. Je-li N počet uspořádaných dvojic té barvy na vzdálenost 3 či 4, dostaneme

$$120m^2\le\sum_{x,y}P(d(x,y))\le2880m+384N.$$

Sečteme přes barvy. Součet čtverců jejich velikostí je alespoň M²/64. Každá započítaná dvojice patří do šesti koulí. Pro podíl chybějících bodů t = 1 − M/2048 proto platí

$$T\ge\frac{6\cdot5}{16}\left(\frac M{64}-24\right)=15-60t.$$

Zbývá navázat t na chybějící sousedy u. Nechť L nahrazuje hodnotu součtem přes kouli B. Znaménko se při překlopení bitu ze své množiny obrátí. Proto je každé χ_I vlastním vektorem L s vlastním číslem

$$1+(11-2r)+\frac{(11-2r)^2-11}{2},\qquad r=|I|.$$

Pro konstantu je to 67, pro ostatní nejvýše 45. Znaménka jsou ortogonální, protože pro dvě různé množiny lze spárovat body překlopením bitu z jejich symetrického rozdílu. Je jich 2¹¹, takže tvoří bázi. Indikátor S má konstantní složku se čtvercem normy M²/2048 a zbytek se čtvercem normy M − M²/2048. Tedy

$$M(67-u)=\langle 1_S,L1_S\rangle\le67 M^2/2048+45(M-M^2/2048).$$

Odtud u ≥ 22t, a tedy **T ≥ 15 − 30u/11**.

První horní mez nyní vyžaduje u ≥ 11/9, druhá u ≤ 11/14. Tato dvě omezení jsou neslučitelná. **Jedenáct bitů nestačí.**

## Co zůstává otevřené

Třináct stačí pomocí [konkrétní konstrukce](README.md). U dvanácti jsme vyloučili dekódování lineární přes XOR. Obecnou možnost s dvanácti tím nevylučujeme. Návrh polynomu vzešel z malého hledání lineárním programováním. V důkazu ani v kontrole žádný řešič nepotřebujeme.
