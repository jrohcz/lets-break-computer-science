/* A compact witness that rows differ. Each internal node tests one observation.
   File format is documented in witness.py. Optimality of depth is not needed. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define M 94
struct record {uint32_t code;uint16_t answer[M];};
static struct record *item;
static uint16_t leader[M];
static unsigned *seq,*scratch,hist[2048],seen[2048],pos[2048],used[2048];
static void need(int x){if(!x)exit(2);}
static void out16(unsigned x){putchar(x&255);putchar((x>>8)&255);}
static void divide(unsigned lo,unsigned hi) {
    unsigned n=hi-lo;
    if(n==1){
        unsigned c=item[seq[lo]].code;
        putchar(255);out16(c);putchar(c>>16);
        return;
    }
    uint64_t best=0;
    unsigned split=M;
    for(unsigned j=0;j<M;j++){
        unsigned distinct=0;
        uint64_t sq=0;
        for(unsigned t=lo;t<hi;t++){
            unsigned y=item[seq[t]].answer[j];
            if(!hist[y])seen[distinct++]=y;
            sq+=1+2*hist[y]++;
        }
        for(unsigned k=0;k<distinct;k++)hist[seen[k]]=0;
        uint64_t score=((uint64_t)n*n-sq)*(leader[j]==65535 || used[leader[j]]?100U:92U);
        if(score>best){best=score;split=j;}
    }
    need(split<M);
    unsigned ids[32],bounds[33],d=0;
    for(unsigned t=lo;t<hi;t++)hist[item[seq[t]].answer[split]]++;
    bounds[0]=lo;
    for(unsigned y=0;y<2048;y++)if(hist[y]){
        need(d<32);ids[d]=y;pos[y]=bounds[d];bounds[d+1]=bounds[d]+hist[y];hist[y]=0;d++;
    }
    need(d>=2 && bounds[d]==hi);
    for(unsigned t=lo;t<hi;t++)scratch[pos[item[seq[t]].answer[split]]++]=seq[t];
    memcpy(seq+lo,scratch+lo,n*sizeof(*seq));
    putchar(split);putchar(d);
    if(leader[split]!=65535)used[leader[split]]++;
    for(unsigned k=0;k<d;k++){
        out16(ids[k]);
        divide(bounds[k],bounds[k+1]);
    }
    if(leader[split]!=65535)used[leader[split]]--;
}
int main(void) {
    uint32_t n=0;
    need(sizeof(struct record)==192);
    need(fread(&n,4,1,stdin)==1 && n>0 && n<=262144);
    need(fread(leader,2,M,stdin)==M);
    for(unsigned j=0;j<M;j++)need(leader[j]==65535 || leader[j]<2048);
    item=malloc(n*sizeof(*item));seq=malloc(n*4);scratch=malloc(n*4);
    need(item && seq && scratch && fread(item,sizeof(*item),n,stdin)==n);
    for(unsigned i=0;i<n;i++){
        seq[i]=i;
        for(unsigned j=0;j<M;j++)need(item[i].answer[j]<2048);
    }
    divide(0,n);
    free(item);free(seq);free(scratch);
    return 0;
}
