"""Encode the autonomous E26 machine in its own portable table and local reader.
The application does not look up the original history or access a network."""
from together import *
import base64,hashlib
TABLE=ROOT/'reader.r26'
PAGE=ROOT/'Dva-bajty.html'
MAIL=RESULT/'messages'

def table():
    _,branches,off,_,_=join()
    raw=bytearray(struct.pack('<4s18B19H',b'R26\x01',*ORDER,*off))
    ensure(len(raw)==60,'header')
    for k,level in enumerate(branches):
        for row in level:
            use=row if k==TWO else row[::2]
            for z in use:raw.extend(struct.pack('<H',z+off[min(k+1,17)]))
    ensure(len(raw)==5148,'portable size')
    return bytes(raw)

def content():
    raw=table()
    template=(ROOT/'reader-template.html').read_text()
    ensure(template.count('ENGINE_SOURCE')==template.count('PUBLIC_TABLE')==1,'template')
    return template.replace('ENGINE_SOURCE',(ROOT/'receiver26.js').read_text()).replace(
        'PUBLIC_TABLE',base64.b64encode(raw).decode('ascii'))

def generate(write=False):
    for p,data in [(TABLE,table()),(PAGE,content().encode())]:
        if write:p.write_bytes(data)
        ensure(p.read_bytes()==data,'reader source')
    print('portable rules',TABLE.stat().st_size,'self-contained page',PAGE.stat().st_size)

if __name__=='__main__':generate('--write' in sys.argv)
