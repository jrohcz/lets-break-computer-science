"""Kontrola rozbaleného archivu bez připojení k síti nebo Lenovu.
python3 -B overit.py [--plne] [--jen-soubory] [--podrobne]
"""
from pathlib import Path
import argparse,hashlib,subprocess,sys,time

ROOT=Path(__file__).resolve().parent
DIRS={i:next(ROOT.glob(str(i)+'-*')) for i in range(20,28)}

def manifest():
    p=ROOT/'MANIFEST.sha256'
    rows=p.read_text().splitlines()
    checked=set()
    for entry in rows:
        digest,name=entry.split('  ',1)
        file=ROOT/name
        if not file.resolve().is_relative_to(ROOT) or file.is_symlink() or name in checked:
            raise RuntimeError('Nečekaná cesta '+name)
        if hashlib.sha256(file.read_bytes()).hexdigest()!=digest:raise RuntimeError('Nesouhlasí '+name)
        checked.add(name)
    for i,where in DIRS.items():
        name='verify.py' if i==20 else f'verify{i}.py'
        if (where/name).relative_to(ROOT).as_posix() not in checked:raise RuntimeError('Chybí '+name)
    print(f'SHA-256 souhlasí u {len(checked)} souborů.',flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plne',action='store_true',help='navíc zopakuje výpočty v C a spustí čtečku v Node.js')
    parser.add_argument('--jen-soubory',action='store_true',help='zkontroluje pouze SHA-256')
    parser.add_argument('--podrobne',action='store_true',help='vypíše jednotlivá měření a kontroly')
    args=parser.parse_args()
    if not __debug__ or sys.byteorder!='little':raise SystemExit('Spusť bez -O a na stroji little-endian.')
    manifest()
    if args.jen_soubory:return
    def execute(i,cmd):
        res=subprocess.run(cmd,cwd=DIRS[i],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if args.podrobne or res.returncode:print(res.stdout,flush=True)
        res.check_returncode()
    for i in DIRS:
        start=time.monotonic()
        command=[sys.executable,'-B','verify.py' if i==20 else f'verify{i}.py']
        if args.plne and i==22:command.append('--search')
        if args.plne and i==25:command.append('--rebuild')
        execute(i,command)
        if args.plne and i==26:
            execute(i,[sys.executable,'-B','relay26.py','--node'])
            execute(i,['node','test-page.js'])
        if args.plne and i==27:execute(i,[sys.executable,'-B','jen_odpovedi.py'])
        print('Pokus',i,'prošel za %.1f s'%(time.monotonic()-start),flush=True)
    manifest()
    print('Ověřeno všech osm pokusů. Žádné nové měření na Lenovu nebylo vyžádáno.',flush=True)
if __name__=='__main__':main()
