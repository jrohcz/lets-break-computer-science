"""Synchronous sample of the two incoming wires. Outside event 11 the
second pin is unconstrained and cannot influence the next application state."""
from together import *
from circuit25 import synth
from net25 import extract,evaluate

def emit(name):
    width=KINDS[name]
    marked=(width==8)
    _,edges,off,_,_=join()
    w=width-1
    phase=' input [4:0] stage,' if marked else ''
    arg='{joint, stage, retained, choice}' if marked else '{joint, retained, choice}'
    n=width+2+(5 if marked else 0)
    lines=['// E26. Shared arrival of positions 7 and 18 at event 11.',
           f'module bit25(input commit, input choice, input joint,{phase} output ready, output had);',
           f"    reg [{w}:0] retained = {width}'d0;",
           f'    reg [{w}:0] updated;',
           '    always @(posedge commit) retained <= updated;',
           '    always @* begin',
           f'        case ({arg})']
    for k,layer in enumerate(edges):
        for i,row in enumerate(layer):
            for d,y in enumerate(row):
                address=((d&1)<<(n-1))+2*((k<<width)+i if marked else off[k]+i)+(d>>1)
                out=y if marked else off[min(k+1,17)]+y
                lines.append(f"            {n}'d{address}: updated = {width}'d{out};")
    lines+=[f"            default: updated = {width}'d0;",'        endcase','    end']
    if marked:lines+=["    assign ready = (stage == 5'd17);","    assign had = ready & retained[0];"]
    else:lines+=[f"    assign had = (retained == 10'd{off[17]+1});",
                 f"    assign ready = had | (retained == 10'd{off[17]});"]
    return '\n'.join(lines+['endmodule',''])

def check26(name,net):
    width=KINDS[name];marked=width==8
    _,edge,off,_,_=join()
    out=evaluate(net,width,marked,True)
    n=width+2+5*marked
    table=[bytearray(1<<(n-3)) for _ in range(width+2)]
    for i in range(1<<n):
        value=(i>>1)&((1<<width)-1)
        pair=((i&1)<<1)|(i>>(n-1))
        if marked:
            k=(i>>(1+width))&31
            ready=k==17;had=ready and value&1
            y=edge[k][value][pair] if k<=17 and value<len(edge[k]) else 0
        else:
            k=next((k for k in range(18) if value<off[k+1]),18)
            ready=k==17;had=value==off[-1]-1
            y=edge[k][value-off[k]][pair]+off[min(k+1,17)] if k<18 else 0
        result=y|(int(ready)<<width)|(int(had)<<(width+1))
        while result:
            z=result&-result
            table[z.bit_length()-1][i//8]|=1<<(i%8)
            result^=z
    for j,(actual,bits) in enumerate(zip(out,table)):
        ensure(actual==int.from_bytes(bits,'little'),(name,'wrong function',j))
    return dict(storage=width,LUT4=len(net['nodes']),DFFSR=sum(r!=0 for d,r,e in net['ff']),
                DFFE=sum(e!=1 for d,r,e in net['ff']),tested_rows=1<<n)

def data26(name):
    return json.loads(zlib.decompress((RESULT/(name+'.json.z')).read_bytes()))

def proof26(capture=False,fresh=False):
    stats={}
    for name in KINDS:
        ensure((ROOT/(name+'.v')).read_text()==emit(name),'source')
        if capture:
            obj=extract(name,TEMP,KINDS[name])
            check26(name,obj)
            (RESULT/(name+'.json.z')).write_bytes(zlib.compress(json.dumps(obj,separators=(',',':')).encode(),9))
        net=data26(name)
        stats[name]=check26(name,net)
        if fresh:ensure(extract(name,TEMP,KINDS[name])==net or check26(name,extract(name,TEMP,KINDS[name]))==stats[name],'rebuild')
        for point in (net['ff'][0][0],net['output'][1]):
            cell=net['nodes'][point-net['pins']]
            cell[4]^=65535
            try:check26(name,net)
            except RuntimeError as err:ensure('wrong function' in str(err),'control')
            else:raise RuntimeError('wrong function accepted')
            finally:cell[4]^=65535
        print(name,stats[name],flush=True)
    file=RESULT/'synthesis.json'
    if capture:file.write_text(json.dumps(stats,indent=2)+'\n')
    ensure(load(file)==stats,'synthesis')
if __name__=='__main__':
    if '--synth' in sys.argv:
        TEMP.mkdir(exist_ok=True)
        for name in KINDS:
            (ROOT/(name+'.v')).write_text(emit(name))
            synth(name,ROOT,TEMP)
    proof26('--capture' in sys.argv,'--fresh' in sys.argv)
