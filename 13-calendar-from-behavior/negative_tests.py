"""Ensure corrupted logic and encodings do not silently pass the verifier."""
from pathlib import Path
import tempfile, os, json
from verify import verify

base=Path(__file__).resolve().parent
def reject(name, needle):
    try:
        verify(name)
    except ValueError as e:
        if needle not in str(e):
            raise
        print('Rejected:',str(e))
    else:
        raise RuntimeError('mutation accepted')
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    Path('build').mkdir()
    path=Path('build/shift.json')
    original=(base/path).read_text()
    m=json.loads(original)
    m['modules']['top']['ports']['busy']['bits']=['0']
    path.write_text(json.dumps(m))
    reject('shift','output')
    m=json.loads(original)
    reg=next(c for c in m['modules']['top']['cells'].values() if c['type']=='SB_DFF')
    reg['connections']['D']=['0']
    path.write_text(json.dumps(m))
    reject('shift','transition')
    path.write_text(original)
    Path('shift.json').write_text(json.dumps([0]*256))
    reject('shift','reset/codebook')
    os.chdir(base)
