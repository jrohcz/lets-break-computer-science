"""Jednostranné meze s racionální aritmetikou, bez vnějších knihoven."""
from fractions import Fraction as Z
from math import factorial

N = 32768
SIRKA = 6
UTLUM = Z(1, 10)
CAS = 49
ZASOBA = 18 * 6 - 96 // 2 - 1
PRIPUSTNE = Z(1, 10**9)


def exp_dolu(x):
    """Pro x >= 0 je useknutá Taylorova řada dolní mez. Celá čísla umocníme."""
    x = Z(x)
    assert x >= 0
    k = int(x)
    zbytek = x-k
    return sum(Z(1, factorial(i)) for i in range(13))**k * sum(
        zbytek**i/factorial(i) for i in range(13))


def pasivni():
    prestup = Z(1, 14*8**(SIRKA-1))
    return 16*prestup**2/UTLUM**3


def vymena(rychlost=Z(1)):
    """Chyba po 48 a riziko nového přeskoku do času 49."""
    assert rychlost > 0
    return N/exp_dolu(48*rychlost) + (1+rychlost)*N**2/exp_dolu(ZASOBA)


def poloha(tah=Z(48)):
    """Chybná polovina v rovnováze a nedosažení cílového dorazu."""
    assert tah > 1
    return 1/(1+exp_dolu(tah/2)) + 1/exp_dolu((tah-1)**2/4)


def jamka():
    a = Z(1, 50)
    velka = Z(5280, 119)
    prevyseni = 44 - 2*velka*(Z(22, 7)*a)**2 - 24
    cekani_dolu = a*a*exp_dolu(prevyseni)
    # Na začátku správné rozdělení částic, poloha na opačném dorazu.
    uspech_nahoru = CAS/cekani_dolu + CAS*N**2/exp_dolu(ZASOBA)
    return cekani_dolu, uspech_nahoru


def vypis(popis, cislo):
    print(f'{popis} {float(cislo):.9g}'.replace('.', ','))


def kontrola():
    assert ZASOBA == 59
    chyba = vymena()+poloha()
    cekani, uspech = jamka()
    assert pasivni() < Z(761, 10**10)
    assert chyba < Z(38, 10**12) < PRIPUSTNE
    assert vymena() < Z(1, 10**16)
    assert cekani > 130000 and uspech < Z(4, 10000)
    assert vymena(Z(2, 3))+poloha(44) < PRIPUSTNE
    print('Racionální nerovnosti ověřeny. Zobrazené hodnoty jsou zaokrouhlené.')
    vypis('Pasivní vazba, horní mez rozdílu', pasivni())
    vypis('Rozdělení částic po celý poslední úsek, horní mez chyby', vymena())
    vypis('Hladká dráha při správném tahu, horní mez chyby', poloha())
    vypis('Obě služby najednou, horní mez chyby', chyba)
    vypis('Rychlost 2/3 a nejmenší tah 44, horní mez chyby',
          vymena(Z(2, 3))+poloha(44))
    vypis('Jamka při tahu 48, dolní mez střední doby k polovině', cekani)
    vypis('Jamka, horní mez úspěchu do času 49', uspech)
    vypis('Hranice obrácení tahu při společné chybě protisíly, K = 16 384 (ppm)',
          Z(10**6, 2*(N-16384)+1))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Spusťte bez přepínače -O.')
    kontrola()
