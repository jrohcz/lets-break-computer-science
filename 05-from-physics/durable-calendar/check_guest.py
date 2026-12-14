"""Fresh PCs, adversarial record validation, live migration and staged cuts."""
from guest import Guest, NV, STOPPED, ROOT
from medium import DEFAULT, MAX_INTERVALS, provision, recover, writes, installed
from random import Random
import hashlib, re

LABELS=('Porada','Obed s Evou','Telefonat s Janem')


def hm(m):
    return f'{m//60:02}:{m%60:02}'


def summary(rows,minute):
    i=next((k for k,(_,end,_,_) in enumerate(rows) if minute<end),0)
    a,b,v,room=rows[i]
    return ('*' if a<=minute<b else '>')+f' {hm(a)}-{hm(b)} {LABELS[i]}'


def status(rows):
    return 'V '+''.join(str(v) for a,b,v,r in rows)+'  R '+''.join(str(r) for a,b,v,r in rows)


def verify(p,data,minute=711):
    rows,position,spare=recover(data)
    p.wait(lambda:p.sleeping() and p.row(12)==summary(rows,minute)
           and p.row(14)==status(rows) and p.stored()==data)
    assert p.read(NV,13)==data
    assert p.read(p.syms['spare'],1)==bytes([spare])
    assert 'esp=00007c00' in p.hmp('info registers').lower()
    raw=p.read(p.syms['events'],24)
    for i,(a,b,v,r) in enumerate(rows):
        expect=b''.join(int(hm(x).replace(':',''),16).to_bytes(2,'little') for x in (a,b))
        expect+=bytes([4*(v-1)+r,position[i]])
        assert raw[i*8:i*8+6]==expect
    # Code and all constant regions, including the second-stage image.
    before,after=p.image,p.read(0x7c00,1536)
    mod={p.syms['spare']}
    mod.update(p.syms['events']+8*i+j for i in range(3) for j in range(6))
    assert all(a==b or 0x7c00+i in mod for i,(a,b) in enumerate(zip(before,after)))


def time_command(i,a,b):
    return str(i+1)+(hm(a)+hm(b)).replace(':','')


def change(p,data,i,a,b,minute=711):
    old=recover(data)[0][i]
    expected=installed(data,i,(a,b,*old[2:]))
    command=time_command(i,a,b)
    p.text(command)
    p.wait(lambda:p.row(15)==command+' +')
    verify(p,expected,minute)
    return expected


def rotate(p,data,i,minute=711):
    a,b,v,r=recover(data)[0][i]
    expected=installed(data,i,(a,b,2,(r+1)%4))
    p.key('f'+str(i+3))
    verify(p,expected,minute)
    return expected


def upgrades(data):
    for i,(a,b,v,r) in enumerate(recover(data)[0]):
        if v==1:
            yield i,(a,b,2,0)


def converted(data):
    for i,row in upgrades(data):
        data=installed(data,i,row)
    return data


def boot_test():
    data=provision()
    with Guest(data) as p:
        p.ready()
        print(p.version)
        print('program',hashlib.sha256(p.image).hexdigest(),'bytes',len(p.image))
        verify(p,data)
        print('cold',p.row(12),p.row(14))
        data=change(p,data,1,720,765)
        data=rotate(p,data,1)
        p.text('212')
        p.key('f2')
        p.key('f5')
        p.wait(lambda:p.row(15)=='212')
        p.key('esc')
        p.wait(lambda:p.row(15)=='')
        verify(p,data)
        print('mixed',p.row(12),p.row(14),'draft commands ignored')
        assert p.cut()==data
    with Guest(data) as p:
        p.ready()
        verify(p,data)
        print('restarted',p.row(12),p.row(14))
        p.key('f2')
        data=converted(data)
        verify(p,data)
        assert p.row(14)=='V 222  R 010'
        data=change(p,data,1,705,720)
        for text in ['212001200','212601300','207001205','225001310','216301700','300000000']:
            p.text(text)
            p.wait(lambda:p.row(15)==text+' !')
            verify(p,data)
        print('upgrade',p.row(12),p.row(14),'6 invalid edits rejected')
        assert p.cut()==data
    with Guest(data) as p:
        p.ready()
        verify(p,data)
        print('restarted',p.row(12),p.row(14),data.hex())
        data=change(p,data,0,0,1)
        data=change(p,data,2,1438,1439)
        data=change(p,data,1,1,1438)
        for i in range(3):
            for _ in range(4):
                data=rotate(p,data,i)
        assert p.cut()==data
    with Guest(data) as p:
        p.ready()
        verify(p,data)
        print('extremes',p.row(12),p.row(14),'adjacent, day limits, all rooms')


def crash_tests():
    data=provision()
    plans=[
        ('edit',time_command(1,720,765),[(1,(720,765,1,0))]),
        ('room','f4',[(1,(795,840,2,1))]),
        ('migration','f2',list(upgrades(data))),
    ]
    for name,cmd,commands in plans:
        seen=[]
        for trip in range(1,5*len(commands)+1):
            # Five cut points per commit. Before any store, after each
            # payload byte, then immediately after the selector toggle.
            q,partial=divmod(trip-1,5)
            expected=data
            for i,new in commands[:q]:
                expected=installed(expected,i,new)
            x=bytearray(expected)
            for pos,b in writes(expected,*commands[q])[:partial]:
                x[pos]=b
            expected=bytes(x)
            with Guest(data,trip=trip) as p:
                p.ready()
                verify(p,data)
                if cmd[0]=='f':
                    p.key(cmd)
                else:
                    p.text(cmd)
                p.wait(lambda:p.read(STOPPED,1)==b'\x97')
                assert 'hlt=1' in p.hmp('info registers').lower()
                assert '+' not in p.row(15)
                snapshot=p.cut()
                assert snapshot==expected,(name,trip,snapshot.hex(),expected.hex())
            # No guest RAM, instruction state or uncommitted command is
            # carried into this regular uninstrumented machine.
            with Guest(snapshot) as p:
                p.ready()
                verify(p,expected)
                seen.append(p.row(14).split()[1] if name!='edit' else p.row(12)[2:7])
                if name=='migration':
                    p.key('f2')
                    p.wait(lambda:'+' in p.row(15))
                    verify(p,converted(snapshot))
                else:
                    change(p,snapshot,0,510,550)
        print('kill + fresh boot',name,len(seen),'cuts:',','.join(seen))


def invalid_images():
    data=provision()
    bad=[]
    for j in (0,1,6,9):
        x=bytearray(data)
        x[j]^=128
        bad.append(x)
    for raw in [0, (1<<22)+MAX_INTERVALS, 1440<<11, (1440<<11)+1441]:
        x=bytearray(data)
        x[1:4]=(raw+((raw.bit_count()&1)<<23)).to_bytes(3,'little')
        bad.append(x)
    x=bytearray(data)
    x[1:4]=x[4:7]
    bad.append(x)
    for b in bad:
        try:
            recover(b)
        except ValueError:
            pass
        else:
            raise AssertionError('reference accepted malformed medium')
        with Guest(b) as p:
            p.wait(lambda:p.sleeping('refuse') and p.row(12).startswith('?'))
            assert p.stored()==b
    x=bytearray(data)
    x[10:13]=b'\xff\x00\x01'
    with Guest(x) as p:
        p.ready()
        verify(p,x)
        change(p,x,2,1010,1030)
    print('rejected',len(bad),'malformed selected images; ignored malformed spare, then replaced it')


def stream():
    rng=Random(1709)
    data=provision(header=5,order=(2,0,1))
    seen=set()
    for block in range(4):
        with Guest(data) as p:
            p.ready()
            verify(p,data)
            for _ in range(16):
                rows=recover(data)[0]
                i=rng.randrange(3)
                if rng.randrange(4)==0:
                    data=rotate(p,data,i)
                else:
                    a,b=sorted(rng.sample(range(rows[i-1][1] if i else 0,
                               (rows[i+1][0] if i<2 else 1439)+1),2))
                    data=change(p,data,i,a,b)
                seen.add(data[0]&7)
            assert p.cut()==data
    assert len(seen)==8
    print('64 edits in four processes, all selector states; final',data.hex())


def boundary():
    data=provision()
    with Guest(data,start='11:59:54') as p:
        p.ready()
        verify(p,data,719)
        data=change(p,data,1,720,765,719)
        data=rotate(p,data,1,719)
        p.text('21203')
        p.wait(lambda:p.row(15)=='21203')
        before=p.row(12)
        def interrupts():
            values=re.findall(r'^\s*8:\s*([0-9]+)',p.hmp('info irq'),re.M)
            return int(values[-1]) if values else 0
        irq=interrupts()
        p.wait(lambda:interrupts()>irq,12)
        verify(p,data,720)
        assert p.row(15)=='21203'
        print('autonomous IRQ8',before,'->',p.row(12),'draft survived')
        p.text('1245')
        data=installed(data,1,(723,765,2,1))
        verify(p,data,720)
        assert p.cut()==data
    with Guest(data,start='12:04:01') as p:
        p.ready()
        verify(p,data,724)
        print('recovered after alarm',p.row(12),p.row(14))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    boot_test()
    crash_tests()
    invalid_images()
    stream()
    boundary()
    print('PASS')
