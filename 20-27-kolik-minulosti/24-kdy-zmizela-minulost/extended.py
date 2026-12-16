"""E24B. Standalone public rules. The last bit of the answer word
is used for precisely the new continuation."""
from one_more import *
WIDER=HERE/'extension.e24'

def extension(report,edges):
    start=[0]
    for layer in edges:start.append(start[-1]+len(layer))
    ensure(start[13]==8191 and max(report['widths'])<=16,'prefix')
    earlier=RULES.read_bytes()
    out=bytearray(struct.pack('<4sI20I',b'B24\x01',63,*start))
    out.extend(earlier[88:584])
    ids=sorted({y for _,y in edges[18]})
    ensure(len(ids)==2,'alphabet')
    out.extend(struct.pack('<4H',*EXTRA,*ids))
    for k in range(13,18):
        for a,b in edges[k]:out.extend(struct.pack('<HH',a,b))
    out.extend(bytes((-len(out))%8))
    for old,y in edges[18]:
        r=struct.unpack_from('<Q',earlier,663648+8*old)[0]
        ensure(r<1<<63,'spare bit')
        out.extend(struct.pack('<Q',r|(ids.index(y)<<63)))
    ensure(len(out)==596+4*(start[18]-8191)+8*len(edges[18]),'size')
    return bytes(out)

def build():
    report,labels,rep,edges,old=compute()
    ensure(report==load(OUT/'one-more.json'),'new counts')
    data=extension(report,edges)
    if not WIDER.exists():
        with WIDER.open('xb') as f:f.write(data)
    ensure(WIDER.read_bytes()==data,'new table')
    a=RULES.read_bytes()
    obj=dict(bytes_A=len(a),bytes_extension=len(data),total=len(a)+len(data),
             add_edges=sum(report['counts'][13:18]),exit_pairs=report['counts'][18],
             crc32=zlib.crc32(a+data),sha256=hashlib.sha256(a+data).hexdigest())
    file=OUT/'layout.json'
    if not file.exists():save(file,obj)
    ensure(load(file)==obj,'layout')
    print(obj)
if __name__=='__main__':build()
