"""Offline, independent of any connected machine. Rebuild is optional."""
from generate import *
from bounds import bound,constructions
from netcheck import check
from bench22 import verify
from loops import verify_loops
import zlib,itertools
def replay():
    expected=(BASE/'PLAN.sha256').read_text().split()[0]
    require(hashlib.sha256((BASE/'PLAN.md').read_bytes()).hexdigest()==expected,'plan')
    require((BASE/'future.v').read_text()==emit(),'equations')
    saved=json.loads((OUT/'bounds.json').read_text())
    require(saved==dict(certificate=bound(),encoders=constructions()),'bound')
    proof=json.loads(zlib.decompress((OUT/'lut.json.z').read_bytes()))
    summary=check(proof)
    require(summary==json.loads((OUT/'synthesis.json').read_text()),'synthesis')
    # Negative control on both the read path and the state update.
    for wire in [proof['reg'][0],proof['keys']['answer'][0]]:
        wire=str(wire)
        original=proof['lut'][wire][1]
        proof['lut'][wire][1]^=65535
        try:check(proof)
        except RuntimeError:pass
        else:raise RuntimeError('unnoticed complement')
        proof['lut'][wire][1]=original
    verify()
    verify_loops()
    print('verified',summary)
def search():
    BUILD.mkdir(exist_ok=True)
    data=b''
    for width in [12,13]:
        p=BUILD/f'width{width}'
        subprocess.run(['clang','-Wall','-Wextra','-O3',f'-DWIDTH={width}',str(BASE/'basis.c'),'-o',str(p)],check=True)
        data+=subprocess.check_output([p])
    require(data==(OUT/'basis.txt').read_bytes(),'linear width')
    p=BUILD/'rings'
    subprocess.run(['clang','-O3',str(BASE/'rings.c'),'-o',str(p)],check=True)
    require(subprocess.check_output([p])==(OUT/'rings.txt').read_bytes(),'ring run')
    print('independent enumeration complete')
if __name__=='__main__':
    replay()
    if '--search' in sys.argv:search()
