/* Completely independent of the cuts recurrence. At ten known positions,
   each complete residual response is exactly 256 bits. At eleven, pad the
   128 remaining bits by zeros. Compare the full responses by sorting. */
#include <stdio.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define FULL ((1U<<18)-1)
static uint16_t ids[1U<<18],cnts[1U<<18];
static uint8_t truth25[1U<<18];
typedef struct {uint64_t w[4];} row_t;
static row_t rows[2048];
static int compare(const void *p,const void *q){return memcmp(p,q,sizeof(row_t));}
static void check(int ok){if(!ok)abort();}
static unsigned scatter(unsigned *table,unsigned s){
    unsigned n=1;
    table[0]=0;
    for(unsigned bit=1;bit<=FULL;bit<<=1)if(bit&s){
        for(unsigned j=0;j<n;j++)table[n+j]=table[j]|bit;
        n*=2;
    }
    return n;
}
static unsigned count(unsigned s){
    unsigned given[2048],freep[256];
    unsigned n=scatter(given,s),m=scatter(freep,FULL^s);
    check((n==1024 && m==256)||(n==2048 && m==128));
    for(unsigned i=0;i<n;++i){
        const uint8_t *f=&truth25[given[i]];
        row_t r={{0,0,0,0}};
        for(unsigned j=0;j<m;j+=64){
            uint64_t v=0;
            for(unsigned k=0;k<64;++k)v=(v<<1)|f[freep[j+k]];
            r.w[j>>6]=v;
        }
        rows[i]=r;
    }
    qsort(rows,n,sizeof(row_t),compare);
    unsigned total=1;
    for(unsigned i=1;i<n;i++)total+=!!compare(&rows[i-1],&rows[i]);
    check(total==cnts[s]);
    return total;
}
int main(void){
    check(fread(ids,2,FULL+1,stdin)==FULL+1);
    check(fread(cnts,2,FULL+1,stdin)==FULL+1);
    for(unsigned i=0;i<=FULL;i++){
        check(ids[i]==284 || ids[i]==364);
        truth25[i]=(ids[i]==364);
    }
    unsigned checked=0,under=0;
    for(unsigned s=0;s<=FULL;s++){
        if(__builtin_popcount(s)!=10)continue;
        unsigned r=count(s);
        checked++;
        if(r<=260){
            unsigned best=1U<<18;
            printf("%u %u",s,r);under++;
            for(unsigned i=1;i<=18;i++){
                unsigned bit=1U<<(18-i);
                if(bit&s)continue;
                unsigned v=count(s|bit);
                printf(" %u %u",i,v);
                if(v<best)best=v;
            }
            printf("\n");
            check(best>=261);
        }
    }
    check(checked==43758 && under==2);
    printf("%u %u\n",checked,under);
    return 0;
}
