# Dodatečná předpověď po zkoušce protisíly

První návrh vyžaduje téměř přesné rušení dvou velkých sil. Po jeho
rozboru přidáváme druhý návrh. Tentokrát nastaví hranici přímo kapacita
přijímače. Jeden přechodný stav je pohyblivý a ostatní sílu nepřenášejí.

Před číselnou kontrolou požadujeme při n = 32 768 současně zachovat
přenos počtu a pohnout břemenem. Na hladké dráze zkusíme relativní
chybu předpětí až 1/12 v obou směrech. Dovolujeme navíc přechody uvnitř
přijímače. Dva pevné pásy budou na ±108 s odchylkou nejvýše 1, měřítko
první soustavy D = 28. U tvarované vazby zkusíme ±196 a D = 43 při
přesném předpětí. Ponecháme stejný čas i mez rizika. Ověříme obě
strany každé celočíselné hranice na malých případech. Ztráta jednoho
místa v dolním pásu má být schopna obrátit správný výsledek.

Tato zkouška nebyla v původním plánu. Kladný výsledek by kupoval
toleranci předpětí přesným počtem stavů, větším energetickým rozpětím a
dalšími cestami výměny.
