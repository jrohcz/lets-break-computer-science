/* Exact equality of all remaining binary futures. Two opposite elimination
   orders must give the same number for every set of received positions. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define N 18u
#define FULL ((1u<<N)-1u)
#define H (1u<<15)
static uint16_t *layer[19];
static uint16_t counts[1u<<N];
static uint32_t key[H],generation[H],serial;
static uint16_t index25[H];
static uint64_t pairs;
static void check(int ok){if(!ok)abort();}

static unsigned compact(const uint16_t *src, uint16_t *dest, unsigned len, unsigned pos){
    unsigned step=1u<<pos,colors=0,out=0;
    ++serial;
    for(unsigned base=0;base<len;base+=2u*step){
        for(unsigned j=0;j<step;++j){
            uint32_t k=src[base+j]+((uint32_t)src[base+j+step]<<16);
            uint32_t at=(k*2654435761u)>>(32-15);
            while(generation[at]==serial && key[at]!=k)at=(at+1)&(H-1u);
            if(generation[at]!=serial){
                check(colors<16384u);
                generation[at]=serial;key[at]=k;
                index25[at]=(uint16_t)colors++;
            }
            dest[out++]=index25[at];
        }
    }
    check(2*out==len);
    pairs+=out;
    return colors;
}
/* S is the set of positions fixed by the sender. layer[n] holds a class
   number for each assignment of S in increasing order of the packed bits. */
static void visit(unsigned set,unsigned allowed,unsigned n,unsigned colors){
    check(!counts[set] && colors);
    counts[set]=(uint16_t)colors;
    while(allowed){
        unsigned bit=allowed&(0u-allowed);
        allowed^=bit;
        unsigned rank=(unsigned)__builtin_popcount(set&(bit-1u));
        unsigned y=compact(layer[n],layer[n-1],1u<<n,rank);
        visit(set^bit,allowed,n-1,y);
    }
}
static void backwards(unsigned set,unsigned allowed,unsigned n,unsigned colors){
    check(colors==counts[set]);
    while(allowed){
        unsigned bit=1u<<(31-__builtin_clz(allowed));
        allowed^=bit;
        unsigned rank=(unsigned)__builtin_popcount(set&(bit-1u));
        unsigned y=compact(layer[n],layer[n-1],1u<<n,rank);
        backwards(set^bit,allowed,n-1,y);
    }
}
int main(void){
    for(unsigned i=0;i<=N;i++){layer[i]=malloc((size_t)2<<i);check(layer[i]!=NULL);}
    check(fread(layer[N],2,1u<<N,stdin)==1u<<N);
    for(unsigned i=0;i<=FULL;i++)check(layer[N][i]==284 || layer[N][i]==364);
    visit(FULL,FULL,N,2);
    check(pairs==387420489ULL-(1u<<N));
    backwards(FULL,FULL,N,2);
    check(pairs==2*(387420489ULL-(1u<<N)));
    check(serial==2*FULL);
    for(unsigned i=0;i<=FULL;i++)check(counts[i]);
    check(fwrite(counts,2,1u<<N,stdout)==1u<<N);
    for(unsigned i=0;i<=N;i++)free(layer[i]);
    return 0;
}
