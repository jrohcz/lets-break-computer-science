"""Small physical-rule receiver. Only receiver and supplied fixed rules
needed. python3 reader.py 18 8 8 15   or   python3 reader.py 14 90 18"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent

class Receiver:
    def __init__(self,width,number):
        if width not in (14,18,19):raise ValueError('Zadej 14, 18 nebo 19.')
        self.width=width
        if not (0<=number<(10832 if width==14 else 262144)):raise ValueError('Stav je mimo rozsah.')
        if width==14:
            self.rules=(ROOT/'once.e27').read_bytes()
            if len(self.rules)!=32496:raise ValueError('Velikost pravidel')
        else:
            self.rules=(ROOT/'wires.e27').read_bytes()
            if len(self.rules)!=6708:raise ValueError('Velikost pravidel')
            edges=[]
            for j in range(0,len(self.rules),4):
                t=int.from_bytes(self.rules[j:j+4],'little')
                a,b,i=t&2047,(t>>11)&2047,t>>22
                if max(a,b)>=2+len(edges) or i>=18:raise ValueError('Neplatné zapojení')
                edges.append((i,a,b))
            self.edges=edges
        self.word=self.load(number)

    def circuit(self,x):
        j=1+len(self.edges)
        while j>1:
            i,a,b=self.edges[j-2]
            j=b if x>>i&1 else a
        return j

    def load(self,x):
        if self.width==19:x|=self.circuit(x)<<18
        return x

    def row(self):
        i=self.word*3
        return int.from_bytes(self.rules[i:i+3],'little')

    def sense(self):
        if self.width==14:return self.row()&1
        if self.width==19:return self.word>>18
        return self.circuit(self.word)

    def change(self,position):
        if not 1<=position<=18:raise ValueError('Pozice 1 až 18')
        if self.width==14:self.word=31 if (self.row()>>position)&1 else 7
        else:self.word=self.load((self.word&262143)^(1<<(18-position)))
        return self.sense()

if __name__=='__main__':
    if len(sys.argv)<3:raise SystemExit('python3 reader.py 18 8 8 15')
    width,word,*actions=map(int,sys.argv[1:])
    if width==14 and len(actions)>1:raise SystemExit('Čtrnáctibitová zpráva dovoluje jedinou opravu.')
    c=Receiver(width,word)
    for j in [None]+actions:
        before=c.word
        if j is not None:c.change(j)
        print('start' if j is None else 'oprava '+str(j),str(c.word),['was','had'][c.sense()],
              'změn bitů',bin(c.word^before).count('1'))
