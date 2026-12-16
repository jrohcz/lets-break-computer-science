"""Dedicated M92p bench. Exactly one experiment controls the node at a time."""
from common import CRC,SLOT,WEIGHTS,ensure
from prior.m92p_llm_client import M92pLLMClient
import random

class Chip(M92pLLMClient):
    def __init__(self):
        super().__init__()
        self.seq=random.SystemRandom().randrange(1,1<<29)
        self.sock.settimeout(4)
    def ask(self,op,a=0,b=0,c=0,payload=b"",expect=None):
        r=self.rpc(op,a,b,c,payload,retries=1)
        if expect is not None:ensure(r["result"]==expect,(op,a,b,c,r))
        return r
    def read(self,*args,**kwargs):return self.ask(*args,**kwargs)['result']
    def e17(self):
        self.read(1,0x1234,expect=0x1234^0x17172B2B)
        self.read(14,expect=CRC)
        self.read(20,0,0,1,expect=SLOT)
    def page(self,slot):
        r=self.ask(20,slot,1)
        ensure((r["result"]>>24)==slot,'page')
        return r
    def reset(self):
        self.read(12,expect=1)
    def step(self,x,output):
        v=self.read(13,x,int(output))
        ensure(0<=v<2048 and (output or v==0),'token')
        return v
