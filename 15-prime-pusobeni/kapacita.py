"""Konečné protipokusy a racionální kontrola přijímače s pohyblivou hladinou."""
from itertools import combinations, product
from meze import N, Z, exp_dolu, poloha, vypis, PRIPUSTNE


def riziko(nejmensi_tah):
    rozdeleni = 5*N/exp_dolu(Z(4, 5)*48) + Z(29, 2)*N**2/exp_dolu(59)
    return rozdeleni+poloha(nejmensi_tah)


def velikost_chyby(stav, f, k, n):
    # Očíslování skupin od nejnižší energie, stav jsou počty ve skupinách.
    a, d, p, h, b = stav
    puvodni = f-a+b
    vedlejsi = (p+h+b) if f >= k else ((f-a)+(n-k-d)+(1-p))
    return 4*puvodni+vedlejsi


def over_pokles():
    pocet = 0
    for n in range(1, 13):
        for f, k in product(range(n+1), range(1, n+1)):
            velikosti = (f, n-k, 1, k-1, n-f)
            for stav in product(*(range(v+1) for v in velikosti)):
                if sum(stav) != n:
                    continue
                z = velikost_chyby(stav, f, k, n)
                if z == 0:
                    assert stav[0]+stav[4] == f and stav[2] == (f < k)
                pokles = 0
                for dolni, horni in combinations(range(5), 2):
                    if (dolni, horni) == (0, 4):
                        continue
                    rychlost = (velikosti[dolni]-stav[dolni])*stav[horni]
                    if not rychlost:
                        continue
                    jiny = list(stav)
                    jiny[dolni] += 1
                    jiny[horni] -= 1
                    rozdil = z-velikost_chyby(jiny, f, k, n)
                    assert 0 <= rozdil <= 5
                    pokles += rychlost*rozdil
                assert 5*pokles >= 4*z
                pocet += 1
    print('Kontrola poklesu při každém rozdělení částic do n = 12, případů', pocet)


def naplneni(n, pocet_shod, dolni, posun):
    # Krajní hodnoty energií nejblíže společné mezeře. Hledáme základní stav.
    hladiny = ([-168]*pocet_shod + [168]*(n-pocet_shod) +
               [-107]*dolni + [posun] + [107]*(n-dolni-1))
    obsazene = sorted(range(2*n), key=hladiny.__getitem__)[:n]
    return sum(i < n for i in obsazene), int(n+dolni in obsazene)


def over_poruchu():
    pocet = poruchy = 0
    for n in (1, 2, 8, 41):
        for f, k, x in product(range(n+1), range(1, n+1), (-48, 0, 48)):
            vysledek, p = naplneni(n, f, n-k, x)
            assert vysledek == f and p == (f < k)
            pocet += 1
            if f == k and k < n:
                # Přesun jednoho pevného místa z dolní do horní skupiny.
                vysledek, vadne = naplneni(n, f, n-k-1, x)
                assert vysledek == f and vadne != p
                poruchy += 1
    print('Nastavení přijímače', pocet, 'a záměrně obrácených účinků', poruchy)


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Spusťte bez přepínače -O.')
    assert 6*28-109 == 107-48 == 59
    assert min(6*43-197, 195-136) == 59
    assert riziko(48) < riziko(44) < PRIPUSTNE
    vypis('Kapacitní vazba, horní mez chyby', riziko(48))
    vypis('S odchylkou předpětí 1/12 na hladké dráze', riziko(44))
    over_pokles()
    over_poruchu()
