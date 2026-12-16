"""Small client for the E19 extension of an already booted lab M92p."""
import sys
import time
from common import Chip,CRC,MODEL,ensure,wipe
from stock import check as golden

ID19=0x193a0001

def identity(c):
    return c.call(30,expect=ID19)

def restore(c,blob,predict=False):
    return c.call(29 if predict else 28,len(blob),0,0,blob)

def check_chip(c,load=False):
    c.sock.settimeout(0.65)
    for trial in range(24):
        try:
            r=identity(c)
            break
        except OSError:
            if trial==23:raise
            time.sleep(.5)
    print('Service',hex(r['result']),'RTT',r['rtt_us'],'us',flush=True)
    c.sock.settimeout(3)
    current=c.call(14)['result']
    if load and current==0:
        ensure(c.load_weights(MODEL)==CRC,'weight load')
    c.ready()
    print('Ready',hex(CRC),'position',c.call(27)['result'],flush=True)

if __name__=='__main__':
    c=Chip()
    check_chip(c,'--load' in sys.argv)
    if '--golden' in sys.argv:
        c.call(27,expect=0)
        try:
            rows=golden(c)
            print('Reference IDs',sum(len(r['gen_ids']) for r in rows),flush=True)
        finally:
            wipe(c)
    c.sock.close()
