"""E24A portable implementation. Needs only the fixed table, no other experiments."""
from pathlib import Path
import struct
NOT_YET=65535

class Choices:
    def __init__(self,path=None):
        data=Path(path or Path(__file__).with_name('choices.e24')).read_bytes()
        tag,n,*start=struct.unpack_from('<4sI20I',data)
        if tag!=b'F24\x01' or n!=62 or start[13]!=8191:raise ValueError('not E24')
        self.data=data
        self.off=start
        self.count=[b-a for a,b in zip(start,start[1:])]
        self.q={};self.values=[]
        for i in range(n):
            key,*options=struct.unpack_from('<4H',data,88+8*i)
            self.q[key]=i
            self.values.append(options)
        self.at=584+4*(start[18]-start[13])
        if len(data)!=self.at+8*self.count[-1]:raise ValueError('size')

    def clock(self,state):
        if not 0<=state<self.off[19]:raise ValueError('state')
        return next(i-1 for i,a in enumerate(self.off) if a>state)

    def advance(self,local,k,bit):
        if bit not in (0,1) or not 0<=k<=18 or not 0<=local<self.count[k]:raise ValueError('event')
        if k==18:return local
        if k<13:return 2*local+bit
        p=584+4*(self.off[k]-self.off[13]+local)+2*bit
        return struct.unpack_from('<H',self.data,p)[0]

    def step(self,state,bit):
        k=self.clock(state)
        if k==18:return state
        return self.off[k+1]+self.advance(state-self.off[k],k,bit)

    def read_at(self,local,k,question):
        if not 0<=k<=18 or not 0<=local<self.count[k]:raise ValueError('choice')
        if k<18:return NOT_YET
        j=self.q[question]
        row=struct.unpack_from('<Q',self.data,self.at+8*local)[0]
        p=(row&3) if j==0 else (row>>(j+1))&1
        return self.values[j][p]

    def read(self,state,question):
        k=self.clock(state)
        return self.read_at(state-self.off[k],k,question)

if __name__=='__main__':
    import sys
    d=Choices()
    if len(sys.argv)==2 and sys.argv[1]=='demo':
        for s in (3681,36449):
            for t in (0,1):
                y=d.advance(s,17,t)
                print('stage 17:',s,'choice:',t,'new state:',y,'answer to 459:',d.read_at(y,18,459))
    elif len(sys.argv)==4:
        s=int(sys.argv[1])
        for b in sys.argv[2]:s=d.step(s,int(b))
        print(s,d.read(s,int(sys.argv[3])))
    else:
        print('python3 receiver.py demo')
        print('python3 receiver.py <starting state, 0 initially> <bits> <question ID>')
