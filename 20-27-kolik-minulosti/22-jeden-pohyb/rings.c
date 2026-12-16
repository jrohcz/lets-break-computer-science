/* Search additive mixtures of C4 and bits. A Gray step changes one bit. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef uint64_t U;
#define ONE(x) (UINT64_C(1)<<(x))
static unsigned neg[64],add[64][64],x[12];
static int best=0;
static U plus(int n,unsigned a,U seen) {
    for(int i=0;i<n;i++)seen|=ONE(add[x[i]][a]);
    seen|=ONE(a);x[n]=a;
    return seen;
}
static int scan(int i,unsigned start,U seen) {
    int w=__builtin_popcountll(seen);
    if(w>best) {
        best=w;
        if(best==64){
            for(int j=0;j<i;j++)printf("%u ",x[j]);
            printf("\n");return 1;
        }
    }
    if(i==12 || w+(12-i)*(13+i)/2<64)return 0;
    for(unsigned a=start;a<64;a++){
        if(a>neg[a] || (a!=neg[a] && i>10))continue;
        int skip=0;
        for(int p=0;p<i;p++)skip|=(x[p]==a);
        if(skip)continue;
        U b=plus(i,a,seen);
        if(a==neg[a]){
            if(scan(i+1,a+1,b))return 1;
        }else{
            b=plus(i+1,neg[a],b)|ONE(add[a][a]);
            if(scan(i+2,a+1,b))return 1;
        }
    }
    return 0;
}
int main(void){
    for(int dim=3;dim>=1;dim--){
        best=0;
        for(unsigned a=0;a<64;a++)for(unsigned b=0;b<64;b++){
            unsigned carry=((a&b)&(21U & ((1U<<(2*dim))-1)))<<1;
            unsigned sum=a^b^carry;
            add[a][b]=sum;
            if(!sum)neg[a]=b;
        }
        U mask=1;
        for(int k=0;k<dim;k++){
            unsigned a=1U<<(2*k);
            mask=plus(k*2,a,mask);
            mask=plus(k*2+1,neg[a],mask)|ONE(add[a][a]);
        }
        int solved=scan(2*dim,1,mask);
        printf("C4 factors %d best %d solved %d\n",dim,best,solved);
    }
}
