"""Ke kontrole stačí tento soubor a and-farmer.u16 z měření modelu.
Vstupní ID jsou po 2 B, první bajt méně významný. Jen standardní Python.
Lze zadat i přímo cestu k souboru jako první argument.
"""
from pathlib import Path
from itertools import combinations
from struct import iter_unpack
from sys import argv

cesta = (Path(argv[1]) if len(argv) > 1 else
         Path(__file__).resolve().parents[1] / "24-kdy-zmizela-minulost/results/and-farmer.u16")
slova = [v for v, in iter_unpack("<H", cesta.read_bytes())]
if len(slova) != 2**18 or set(slova) != {284, 364}:
    raise ValueError("Je potřeba 262 144 odpovědí was nebo had.")
had = bytes(v == 364 for v in slova)

# Mění se jen seznam toho, co člověku ještě dovolíme.
jedna = [1 << i for i in range(18)]
dve = [a ^ b for a, b in combinations(jedna, 2)]
for opravy, moznosti in enumerate(([0], [0] + jedna, [0] + jedna + dve)):
    budoucnosti = {bytes(had[x ^ z] for z in moznosti) for x in range(len(had))}
    pocet = len(budoucnosti)
    print("Opravy", opravy, "· různých budoucností", pocet, "· počet bitů", (pocet - 1).bit_length())

# Kdyby dvě historie splynuly i pro všechny další opravy, jejich rozdíl
# by rozdělil každý výstup na dvojice. Lichý počet to vylučuje.
print("Počet had", sum(had))
if sum(had) % 2:
    print("Neomezené opravy,", len(had), "různých budoucností, 18 bitů")
