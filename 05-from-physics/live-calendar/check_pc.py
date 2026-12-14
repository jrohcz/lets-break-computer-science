"""Full-system checks. The host samples outputs and injects keys only via QMP."""
from pathlib import Path
from pc import PC
from time import monotonic,sleep
from random import Random
import hashlib,re

IMAGE=Path('live.bin')
ORIGINAL=((540,570),(795,840),(1000,1020))
LABEL=('Porada','Obed s Evou','Telefonat s Janem')
SYMS={s[2]:int(s[0],16) for s in (line.split() for line in Path('symbols.txt').read_text().splitlines())}
IDLE=f"EIP={0x7c00+SYMS['idle']+1:08x}"

def hm(m):
    return f'{m//60:02}:{m%60:02}'

def digits(m):
    return hm(m).replace(':','')

def display(events,minute):
    i=next((i for i,(_,end) in enumerate(events) if minute<end),0)
    a,b=events[i]
    return ('*' if a<=minute<b else '>')+f' {hm(a)}-{hm(b)} {LABEL[i]}'

def stable(p):
    regs=p.hmp('info registers').lower()
    return IDLE.lower() in regs and 'hlt=1' in regs and 'esp=00007c00' in regs

def until(p,condition,timeout=4):
    limit=monotonic()+timeout
    while monotonic()<limit:
        if condition():return
        sleep(.025)
    raise RuntimeError((p.row(12),p.row(15),p.hmp('info registers')[:230],p.hmp('info irq')))

def boot(start):
    p=PC(IMAGE,start)
    try: until(p,lambda:stable(p),6)
    except Exception:
        p.close()
        raise
    return p

def events_in_ram(p):
    b=p.read(0x7c00+SYMS['events'],18)
    def minute(off):
        a,bh=(int(f'{x:02x}') for x in b[off:off+2])
        assert 0<=a<60 and 0<=bh<24
        return 60*bh+a
    return tuple((minute(off),minute(off+2)) for off in (0,6,12))

def irq(p,index):
    vals=re.findall(r'^\s*'+str(index)+r':\s*([0-9]+)',p.hmp('info irq'),re.M)
    return int(vals[-1]) if vals else 0

def verify(p,events,minute):
    until(p,lambda:stable(p) and p.row(12)==display(events,minute))
    assert tuple(events)==events_in_ram(p)
    # The only guest mutations in the sector are the three pairs of times.
    before,after=IMAGE.read_bytes(),p.read(0x7c00,512)
    changes=set(i for i,(a,b) in enumerate(zip(before,after)) if a!=b)
    assert changes <= {SYMS['events']+6*j+i for j in range(3) for i in range(4)}

def cases():
    with boot('11:51:01') as p:
        print(p.version)
        original=IMAGE.read_bytes()
        print('sha256',hashlib.sha256(original).hexdigest(),'bytes',len(original))
        verify(p,ORIGINAL,711)
        print('cold boot',p.row(12),IDLE,'HLT=1 SP=7c00')
        assert events_in_ram(p)==ORIGINAL
        p.text("212001245")
        until(p,lambda:p.row(15)=="212001245 +")
        events=list(ORIGINAL)
        events[1]=(720,765)
        verify(p,events,711)
        print('valid edit',p.row(12),p.row(15))
        p.cmd('screendump',filename=str(Path('edit.png').resolve()),format='png')
        p.text('21203')
        p.key('esc')
        until(p,lambda:not p.row(15))
        verify(p,events,711)
        p.key('f3')
        p.key('9')
        p.key('0')
        until(p,lambda:stable(p))
        assert not p.row(15)
        verify(p,events,711)
        print('escape, ignored keys, no partial mutations OK')
        invalid=['225001405','212608001','213001260','210000999','212001200','214001300',
                 '209001400','211301641','307001800','112001300','320002400']
        for seq in invalid:
            p.text(seq)
            until(p,lambda:p.row(15)==seq+' !')
            verify(p,events,711)
        print(len(invalid),'invalid or overlapping edits rejected')
        for seq,i,a,b in [('209301640',1,570,1000),('300000000',2,None,None),('100000930',0,0,570),('316402359',2,1000,1439)]:
            p.text(seq)
            if a is not None:events[i]=(a,b)
            until(p,lambda:p.row(15)==seq+(' +' if a is not None else ' !'))
            verify(p,events,711)
        print("adjacency, midnight start, last minute and all three slots OK")
    # Restart from the file is deliberately volatile.
    with boot('11:51:01') as p:verify(p,ORIGINAL,711)
    print("edits do not survive restart (explicit scope)")

def boundary(start,seq,events,before,after,partial=False):
    with boot(start) as p:
        verify(p,ORIGINAL,before)
        alarm=irq(p,8)
        keyboard=irq(p,1)
        if seq:
            p.text(seq)
            until(p,lambda:p.row(15)==seq+('' if partial else ' +'))
        verify(p,events,before)
        row=p.row(12)
        until(p,lambda:irq(p,8)>alarm,10)
        verify(p,events,after)
        if partial:
            assert p.row(15)==seq
            p.text('1245')
            changed=list(events)
            changed[1]=(720,765)
            until(p,lambda:p.row(15)==seq+'1245 +')
            verify(p,changed,after)
        print(start,repr(row),'->',repr(p.row(12)), 'IRQ1 +',irq(p,1)-keyboard,
              'IRQ8 +',irq(p,8)-alarm,'partial preserved' if partial else 'OK')

def postpone():
    with boot('08:59:54') as p:
        verify(p,ORIGINAL,539)
        n=irq(p,8)
        p.text('109010930')
        events=((541,570),*ORIGINAL[1:])
        until(p,lambda:p.row(15)=='109010930 +')
        verify(p,events,539)
        # PIT pulses remain countable at the PIC even though IRQ0 is masked.
        ticks=irq(p,0)
        until(p,lambda:irq(p,0)-ticks>=129,12)
        assert irq(p,8)==n
        verify(p,events,540)
        print("postponing 09:00 to 09:01 suppressed the stale IRQ8 (129+ PIT pulses)")

def stream():
    rng=Random(1703)
    with boot('11:51:02') as p:
        events=list(ORIGINAL)
        accepts=0
        for j in range(100):
            i=rng.randrange(3)
            if j%2==0:
                lo=0 if i==0 else events[i-1][1]
                hi=1439 if i==2 else events[i+1][0]
                a=rng.randrange(lo,hi)
                b=rng.randrange(a+1,hi+1)
            else:
                a,b=rng.randrange(1440),rng.randrange(1440)
            seq=str(i+1)+digits(a)+digits(b)
            valid=a<b and (i==0 or events[i-1][1]<=a) and (i==2 or events[i+1][0]>=b)
            if valid:
                events[i]=a,b
                accepts+=1
            p.text(seq,delay=.009)
            until(p,lambda:p.row(15)==seq+(' +' if valid else ' !'))
            verify(p,events,711)
        print('100 edits in one guest, accepted',accepts,'rejected',100-accepts,'verified after each')

if __name__=='__main__':
    if not __debug__: raise RuntimeError('run without -O')
    cases()
    boundary('08:59:55','21200',ORIGINAL,539,540,True)
    boundary('08:58:55','108590930',((539,570),*ORIGINAL[1:]),538,539)
    boundary('09:29:55','',ORIGINAL,569,570)
    boundary('23:59:55','100000030',((0,30),*ORIGINAL[1:]),1439,0)
    postpone()
    stream()
    print('PASS')
