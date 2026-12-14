"""Denní rozvrh -> tabulka okamžiků, kdy se mění obrazovka, a celý boot sektor."""
import csv, re, subprocess
from pathlib import Path

def over(t):
    if not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', t):
        raise ValueError(f'Chybný čas {t!r}')
    return t.replace(':','')

def vytvor(radky):
    data = sorted(radky)
    if not data:
        raise ValueError('Chybí schůzka')
    tab = ['tabulka:']
    texty = ['konec:']
    posledni = ''
    for i, (od, do, jmeno) in enumerate(data):
        if not (posledni <= od < do):
            raise ValueError('Překryv nebo neplatné pořadí časů')
        posledni = do
        if not jmeno.isascii() or not jmeno.isprintable() or not jmeno.strip():
            raise ValueError('Pro VGA zvol viditelný název v ASCII')
        for druh, mez, uvod in [('p', od, 'PRISTE'), ('t', do, 'TED   ')]:
            label = f'{druh}{i}'
            tab.append(f'  .word 0x{over(mez)}, {label}')
            text = f'{uvod}   {od}-{do}   {jmeno}'
            if len(text)>48:
                raise ValueError('Příliš dlouhý řádek')
            texty.append(label+': .byte '+','.join(map(str,text.encode('ascii')+b'\0')))
    return '\n'.join(tab+texty+['data_end:',''])

if __name__ == '__main__':
    with open('den.csv', encoding='utf-8', newline='') as f:
        Path('tabulka.inc').write_text(vytvor(csv.reader(f)))
    subprocess.run(['as','--32','-o','hodiny.o','hodiny.S'],check=True)
    subprocess.run(['ld','-m','elf_i386','-Ttext','0x7c00','--oformat','binary',
                    '-o','hodiny.bin','hodiny.o'],check=True)
    b = Path('hodiny.bin').read_bytes()
    assert len(b)==512 and b[-2:]==b'\x55\xaa'
    print('hodiny.bin',len(b),'B')
