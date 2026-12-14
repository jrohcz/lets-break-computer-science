"""Ověření přesných bajtů v Unicornu, včetně probuzení. RTC a IRQ modeluje test."""
from pathlib import Path
from struct import pack,unpack
import csv
from unicorn import Uc, UC_ARCH_X86, UC_MODE_16, UC_HOOK_INSN
from unicorn.x86_const import (UC_X86_INS_IN, UC_X86_INS_OUT, UC_X86_REG_IP,
    UC_X86_REG_SP, UC_X86_REG_EFLAGS, UC_X86_REG_CS)

image=Path('hodiny.bin').read_bytes()
assert len(image)==512 and image[-2:]==b'\x55\xaa'
def hm(m):
    return f'{m//60:02}:{m%60:02}'
def bcd(x):
    return int(str(x),16)

class PC:
    def __init__(self):
        self.u=Uc(UC_ARCH_X86,UC_MODE_16)
        self.u.mem_map(0,0x100000)
        self.u.mem_write(0x7c00,image)
        self.u.hook_add(UC_HOOK_INSN,self.vstup,None,1,0,UC_X86_INS_IN)
        self.u.hook_add(UC_HOOK_INSN,self.vystup,None,1,0,UC_X86_INS_OUT)
        self.rtc={10:0,12:0}
        self.pic={}
        self.start=0x7c00
        self.skoc=None
    def vstup(self,u,port,size,data):
        assert port==0x71 and size==1
        v=self.rtc[self.index]
        if self.index==12: self.rtc[12]=0
        return v
    def vystup(self,u,port,size,v,data):
        assert size==1
        if port==0x70: self.index=v
        elif port==0x71:
            self.rtc[self.index]=v
            if self.index==5 and self.skoc is not None:
                self.nastav(self.skoc)
                self.skoc=None
        elif port in [0x21,0xa1,0x20,0xa0]: self.pic[port]=v
        else: raise AssertionError(port)
    def nastav(self,m):
        self.rtc.update({2:bcd(m%60),4:bcd(m//60)})
    def spust(self,m):
        self.nastav(m)
        u=self.u
        u.emu_start(self.start,0xffff,count=10000)
        ip=u.reg_read(UC_X86_REG_IP)
        assert u.mem_read(ip-1,1)==b'\xf4' and u.reg_read(UC_X86_REG_EFLAGS)&512
        assert u.reg_read(UC_X86_REG_SP)==0x7c00
        assert self.pic[0x21]==0xfb and self.pic[0xa1]==0xfe
        assert self.rtc[11]==0x22 and self.rtc[1]==0 and self.rtc[12]==0
        radek=bytes(u.mem_read(0xb8000+12*160,160)[::2]).decode('ascii').strip()
        budik=f'{self.rtc[5]:02x}:{self.rtc[3]:02x}'
        return radek,budik
    def probud(self,m):
        assert self.rtc[5]==bcd(m//60) and self.rtc[3]==bcd(m%60)
        u=self.u
        self.rtc[12]=0xa0
        sp=u.reg_read(UC_X86_REG_SP)-6
        u.mem_write(sp,pack('<HHH',*[u.reg_read(r) for r in
            [UC_X86_REG_IP,UC_X86_REG_CS,UC_X86_REG_EFLAGS]]))
        u.reg_write(UC_X86_REG_SP,sp)
        u.reg_write(UC_X86_REG_EFLAGS,2)
        self.start,cs=unpack('<HH',bytes(u.mem_read(0x70*4,4)))
        assert cs==0
        self.pic[0xa0]=self.pic[0x20]=0
        result=self.spust(m)
        assert self.pic[0xa0]==self.pic[0x20]==0x20
        return result

def ocekavano(m,den):
    t=hm(m)
    for od,do,jmeno in den+den[:1]:
        if t<od: return f'PRISTE   {od}-{do}   {jmeno}',od
        if t<do: return f'TED      {od}-{do}   {jmeno}',do
    od,do,jmeno=den[0]
    return f'PRISTE   {od}-{do}   {jmeno}',od

if __name__=='__main__':
    with open('den.csv',newline='') as f: den=sorted(csv.reader(f))
    pc=PC()
    for m in range(1440):
        v=pc.spust(m)
        assert v==ocekavano(m,den),(m,v)
    print('OK  1 440 startů, jeden pro každou minutu. Text VGA a čas alarmu souhlasí.')
    pc=PC()
    v=pc.spust(0)
    for i in range(2*len(den)+1):
        a,b=map(int,v[1].split(':'))
        m=a*60+b
        v=pc.probud(m)
        print(f'{hm(m)}   {v[0]:48}   budík {v[1]}')
        assert v==ocekavano(m,den)
    print('OK  Navazující přerušení včetně dalšího dne.')
    pc=PC()
    m=int(den[0][0][:2])*60+int(den[0][0][3:])
    pc.skoc=m
    assert pc.spust((m-1)%1440)==ocekavano(m,den)
    print('OK  Přechod přes začátek schůzky během zápisu alarmu.')
