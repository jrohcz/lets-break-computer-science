# Zůstane změna skrytá, i když pozorovatel působí zpět?

V [původním řetězci](https://github.com/jrohcz/lets-break-computer-science/blob/8723d3b099dfdddf89d2a545cebd74bb737bc7b0/05-from-physics/resonance/ACCESS.md)
jsme porovnávali odezvy volně doznívající soustavy. Připojením dalšího
tělesa se vlastní kmity obou změní. Použít na spojenou soustavu beze
změny závěr o volné odezvě by byla chyba.

## Co připouštíme

V řetězci má každá vazba mezi sousedy velikost jedna, útlum amplitudy
γ = 1/10. Necháme 25 sousedních míst bez dalšího kontaktu. V jejich
středu d změníme rozladění z 0 na 16. Na obou stranách od d je šest
míst s rozladěním 48, potom šest míst s rozladěním 16. Okolí obou
pokusů je totožné. Požadované počty se liší o jednu.

Ke všem zbývajícím místům smíme připojit libovolně mnoho dalších
lineárních stupňů volnosti v konečném počtu. Připouštíme odrazy,
přemostění konců, bezeztrátové zásobníky i předem stanovené změny vazeb.
Označme P kolmou projekci na **celý vnějšek včetně druhého tělesa**,
R projekci na původní řetězec, Hⱼ jeho matici pro variantu j, doplněnou
nulami. Předpokládejme po částech spojité koeficienty

    w′ = Aⱼ(t) w,
    Aⱼ(t) = −i Hⱼ − γ R + B(t),
    B = P B P,    B + B† ≤ 0.

Křížek znamená sdruženou transpozici. Nerovnost znamená, že druhá
soustava ani vazba samy nezvyšují čtverec normy. Je to výslovný předpoklad
o zvolené fyzikální normalizaci. V obou případech je B stejné. Na začátku
je libovolné jednotkové buzení vně skrytého úseku. Nečerpáme další
energii z vnějšího zdroje.

**Výsledek.** Pro operátory časového vývoje Uⱼ a každý čas T platí

    ‖P [U₁(T,0) − U₀(T,0)] P‖ ≤ 16 δ² / γ³ < 7,61 × 10⁻⁸,
    δ = 1 / (14 · 8⁵).

Mez se týká přímo rozdílu fyzických stavů druhého tělesa včetně
zpětného působení. Není zapotřebí žádný měřicí přístroj. Odlišnost
nemusí být nulová. Teprve požadovaná odolnost rozhoduje, zda stačí.
Například dvě cílové oblasti vzdálené 2 × 10⁻⁶ tato dvojice zaručeně
nemůže zasáhnout každá zvlášť.

## Důkaz

**1. Kolik buzení může zůstat v řetězci.** Derivace čtverce normy je
nejvýše −2γ ‖Rw‖². Proto

    ∫₀^∞ ‖Rw(t)‖² dt ≤ 1/(2γ).

Je-li vazba dána jen do T, za tímto okamžikem ji položíme rovnu nule.
Odhad nevyžaduje, aby zaniklo vše uložené v druhém tělese.

**2. Jak velká může být amplituda uprostřed.** Prodloužíme průběhy
na řetězci nulou do záporných časů a vezmeme Fourierovu transformaci
s kladným znaménkem v exponentu. Vnitřních 25 rovnic má časově stálé
koeficienty, nulový počáteční stav a vstup pouze od sousedů. V těchto
rovnicích tedy pro skoro každou reálnou frekvenci x pracujeme s maticí
(x+iγ)I−H. Postačí transformace v prostoru kvadraticky integrovatelných
funkcí. Vnější rovnice transformovat nemusíme.

Z obou rozladění 16 a 48 je aspoň jedno od x vzdálené nejméně 16.
Vybereme obě šestice s tímto rozladěním a vše mezi nimi. Pro jednotlivou
odpojenou šestici má inverzní matice mezi konci prvek velikosti nejvýše

    Σ_{k≥5} 2ᵏ/16^(k+1) = δ.

V mocninném rozvoji je k překonání pěti hran třeba aspoň pět kroků.
Matice sousednosti má normu nejvýše dvě.

Nejprve obě šestice odpojíme od části mezi nimi. Vynutíme je skutečnými
amplitudami na sousedních místech zvenčí. Na vnitřních koncích tak
dostaneme nejvýše δ krát velikost příslušného vstupu. Po obnovení dvou
vazeb je opravný člen přesně inverze matice celého vybraného úseku
aplikovaná na tyto dva vnitřní zdroje. To plyne odečtením obou soustav
lineárních rovnic. Inverze má normu nejvýše 1/γ, neboť H je hermitovská.
Oba zdroje mohou mířit do téhož místa. Trojúhelníková a poté
Cauchyho nerovnost tedy dávají

    |ŵ_d(x)| ≤ √2 δ ‖Rŵ(x)‖ / γ.

Chybí-li na kraji soused, použijeme nulový vstup. Volba šestice smí
záviset na x. Po použití Parsevalovy rovnosti a kroku 1 dostáváme

    ∫₀^T |w_d(t)|² dt ≤ δ² / γ³.

**3. Dva průchody.** Zvolme jednotkové vnější vektory u, v. Rozdíl
generátorů je −16i e_d e_d†. Vzorec pro rozdíl vývojů dává

    |v†(U₁−U₀)u| ≤ 16 ∫₀^T |(U₁(T,t)†v)_d| · |(U₀(t,0)u)_d| dt.

První činitel se v obráceném čase řídí generátorem A₁(T−t)†.
Ten má stejnou ztrátovou nerovnost a opačná znaménka frekvencí,
takže vzdálenost mezi oběma rozladěními i odhad z kroku 2 zůstávají.
Cauchyho nerovnost v čase uzavírá důkaz. Volba u, v byla libovolná.

## Co závěr nevylučuje

Aktivní napájení, zesílení, nelineární přechod přes sedlo, přístup
uvnitř úseku nebo jiná počáteční energie mění předpoklady. Při zvětšení
počáteční normy se pravá strana úměrně zvětší. Nelze z toho vyvodit
obecnou nemožnost přímého působení hmoty na hmotu.

[Kontrola](kontrola.py) přímo násobí časové vývoje spojených matic
s proměnnou obousměrnou vazbou. Po zpřístupnění středu se při jednom
z testů rozdíl dostane nad jednotku. Konečný test sám o sobě nedokazuje
výrok o všech časech.
