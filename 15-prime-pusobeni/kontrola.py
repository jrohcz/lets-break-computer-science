"""Nezávislé konečné kontroly vazby, obsazení i společného pohybu."""
import os
for promenna in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[promenna] = '1'

from itertools import combinations, product
import numpy as np
from scipy.linalg import expm
from scipy.integrate import quad
from scipy.sparse import coo_matrix, eye
from scipy.sparse.linalg import splu
from meze import pasivni, poloha, vymena, PRIPUSTNE, Z


def retez(vstupy, prevod):
    # Každý zdroj přispívá samostatně. Výsledek se zde nepočítá.
    n = len(vstupy[0])
    sousedi = np.diag(np.ones(n-1), 1)
    h = sousedi+sousedi.T-8*np.eye(n)
    for zdroj in vstupy:
        h += 16*np.diag(1-np.asarray(zdroj))
    return np.linalg.eigh(prevod*h)


def pasivni_zkouska():
    # Dva připojené rezonátory s vlastním přemostěním obou konců.
    # Během pokusu se několikrát změní síla i fáze vazby.
    pulka = [0, 2, 1, 0] + [1]*6 + [3]*6
    n = 2*len(pulka)+1
    d = n//2
    otevrene = list(range(4))+list(range(n-4, n+2))
    for stred in (False, True):
        vyber = otevrene + ([d] if stred else [])
        nejvic = 0.
        for sila in (.25, 2., 12.):
            vyvoj = [np.eye(n+2, dtype=complex) for _ in range(2)]
            for j in range(18):
                for z in range(2):
                    h = np.diag(np.array(pulka+[z]+pulka[::-1]+[0, 1], complex)*16)
                    for i in range(n-1):
                        h[i, i+1] = h[i+1, i] = 1
                    h[n, n+1] = h[n+1, n] = 2.
                    for i, k in ((3, n), (n-4, n+1)):
                        h[i, k] = sila*np.exp(1j*(i+j))
                        h[k, i] = h[i, k].conjugate()
                    utlum = np.diag([.1]*n+[0., .02])
                    vyvoj[z] = expm((-1j*h-utlum)*(.2+j/50)) @ vyvoj[z]
                rozdil = (vyvoj[0]-vyvoj[1])[np.ix_(vyber, vyber)]
                nejvic = max(nejvic, np.linalg.norm(rozdil, 2))
        if stred:
            assert nejvic > 1
        else:
            assert nejvic < float(pasivni())
    print('Pasivní vazba, 54 průběžných kontrol pod mezí. S přístupem do středu rozdíl nad 1.')


def kontrola_stavu():
    # Přímá minimalizace přes všechna rozmístění částic. Pouze malá soustava.
    n = 3
    obsazeni = np.zeros((20, 2*n))
    for j, radek in enumerate(combinations(range(2*n), n)):
        obsazeni[j, list(radek)] = 1
    pocet = 0
    for znaky in product((0, 1), repeat=3*n):
        vstup = np.array(znaky).reshape(3, n)
        hladiny, v = retez(vstup, 18)
        shody = int(np.all(vstup==1, axis=0).sum())
        # Vlastní vektory přijímače mají stejnou absolutní hodnotu.
        faze = np.fft.fft(np.eye(n))/np.sqrt(n)
        prekryv = n*((abs(v)**2).T @ abs(faze)**2)
        assert np.allclose(prekryv, 1., atol=1e-12, rtol=0)
        for posun in (-48., 0., 48.):
            energie = np.r_[hladiny, np.array([-.8, -.2, 1.])+posun]
            ceny = obsazeni@energie
            vybrane = obsazeni[ceny <= ceny.min()+1e-10]
            assert np.all(vybrane[:, n:].sum(axis=1) == n-shody)
            pocet += 1
    print('Přímá kontrola minima energie a překryvů pro', pocet, 'nastavení.')


def jamka(u):
    return (5280*np.sin(np.pi*u)**2 - 44*np.sin(3*np.pi*u)**2)/119


def doba_do_stredu():
    def potencial(u):
        return jamka(u)-48*u
    def cast(y):
        return np.exp(potencial(y))*quad(lambda x: np.exp(-potencial(x)), 0, y)[0]
    doba = quad(cast, 0, .5)[0]
    assert doba > 130000
    print('Kvadratura, střední doba prvního dotyku středu ze špatného dorazu',
          f'{doba:.3f}'.replace('.', ','))


def profil(u, druh):
    v = jamka(u)
    if druh == 'hladká':
        return np.zeros_like(u), 96*(u-.5), 18
    if druh == 'pevná':
        return v, 96*(u-.5), 18
    if druh == 'tvarovaná':
        # Integrál absolutní derivace od středu, se znaménkem.
        return v, 96*(u-.5)+2*np.sign(u-.5)*(44-v), 33
    raise ValueError(druh)


def vyvoj(vstupy, hranice, druh, dilu, kroku, start, kapacita=False, odchylka=0):
    """Pravděpodobnosti všech obsazení a poloh. Do generátoru nevstupuje počet shod."""
    n = len(vstupy[0])
    konfigurace = list(combinations(range(2*n), n))
    index = {x:i for i, x in enumerate(konfigurace)}
    u = np.linspace(0, 1, dilu+1)
    krajina, posun, prevod = profil(u, druh)
    if kapacita:
        prevod, pasmo = (43, 196) if druh == 'tvarovaná' else (28, 108)
        prijimac = np.concatenate((np.full(n-hranice, -pasmo),
                                   [0], np.full(hranice-1, pasmo)))
        pohyb = np.zeros(2*n)
        pohyb[2*n-hranice] = 1
        protitah = .5*(1+odchylka)
    else:
        prijimac = np.array([-.8, -.2, 1.])
        pohyb = np.r_[np.zeros(n), np.ones(n)]
        protitah = n-hranice+.5
    vlastni, _ = retez(vstupy, prevod)
    energie = np.r_[vlastni, prijimac][:, None]+pohyb[:, None]*posun
    velikost = len(konfigurace)*len(u)
    cil, zdroj, miry = [], [], []

    def prechod(od, kam, mira):
        zdroj.extend(od)
        cil.extend(kam)
        miry.extend(mira)

    for i, z in enumerate(konfigurace):
        body = np.arange(len(u))+i*len(u)
        # Každý povolený jednotlivý přechod mezi oběma tělesy.
        for a in z:
            for b in range(2*n):
                if b in z or (a<n and b<n) or (a>=n and b>=n and not kapacita):
                    continue
                nove = tuple(sorted((set(z)-{a})|{b}))
                prechod(body, body+(index[nove]-i)*len(u),
                        np.exp(-np.maximum(energie[b]-energie[a], 0.)))
        # Připojení částic a změny krajiny jsou v téže energii.
        rozsah = sum(pohyb[j] for j in z)
        potencial = krajina+(rozsah-protitah)*posun
        for smer in (1, -1):
            rozdil = np.diff(potencial[::smer])
            rychlost = dilu**2*np.divide(rozdil, np.expm1(rozdil),
                                          out=np.ones_like(rozdil), where=rozdil!=0)
            rychlost[0] *= 2  # poloviční buňka u odrazivého okraje
            prechod(body[::smer][:-1], body[::smer][1:], rychlost)

    q = coo_matrix((miry, (cil, zdroj)), shape=(velikost, velikost)).tocsc()
    q.setdiag(-np.asarray(q.sum(axis=0)).ravel())
    assert np.abs(np.asarray(q.sum(axis=0))).max() < 1e-8
    krok = splu(eye(velikost, format='csc') - (49/kroku)*q)
    p = np.zeros(velikost)
    # Na levém dorazu jsou všechny částice v přijímači a naopak.
    p[-len(u) if start == 0 else len(u)-1] = 1
    for _ in range(kroku):
        p = krok.solve(p)
    assert abs(p.sum()-1) < 1e-7 and p.min() > -1e-10
    p /= p.sum()
    poloha_pravd = p.reshape(len(konfigurace), len(u)).sum(axis=0)
    return poloha_pravd[u>.5].sum()+.5*poloha_pravd[dilu//2]


def test_pohybu():
    assert 33*6-136-1 >= 59
    assert vymena()+poloha(48) < PRIPUSTNE
    print('Směr | vazba a dráha | pravděpodobnost správné strany na dvou sítích')
    for pravy in (False, True):
        data = np.ones((3, 3), int)
        data[0, 0] = 0
        data[1, 1] = int(pravy)
        for druh, kapacita in [('hladká', False), ('pevná', False), ('tvarovaná', False),
                               ('hladká', True), ('tvarovaná', True)]:
            odchylka = (1-2*int(pravy))/12 if kapacita and druh == 'hladká' else 0
            vysledky = []
            for dilu, kroku in ((80, 196), (160, 784)):
                vpravo = vyvoj(data, 2, druh, dilu, kroku, 0 if pravy else 1,
                               kapacita, odchylka)
                vysledky.append(vpravo if pravy else 1-vpravo)
            if druh == 'pevná':
                assert max(vysledky) < .001
            else:
                assert min(vysledky) > .99999
            assert abs(vysledky[0]-vysledky[1]) < 1e-5
            print('vpravo' if pravy else 'vlevo', ('kapacitní ' if kapacita else 'součet ')+druh,
                  *(f'{x:.12f}'.replace('.', ',') for x in vysledky), sep=' | ')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Spusťte bez přepínače -O.')
    pasivni_zkouska()
    kontrola_stavu()
    doba_do_stredu()
    test_pohybu()
