/* Find twelve nonzero columns whose sums of weight <= 2 cover all six-bit words.
   Only a witness is needed. The lower bound does not assume a linear encoding. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <inttypes.h>
#ifndef WIDTH
#define WIDTH 12
#endif
static int columns[WIDTH]={1,2,4,8,16,32};
static uint64_t visits=0;
static uint64_t extend(uint64_t a,int n,int x){
    a|=UINT64_C(1)<<x;
    for(int j=0;j<n;j++)a|=UINT64_C(1)<<(x^columns[j]);
    return a;
}
static int solve(int n,int start,uint64_t used) {
    visits++;
    if(n==WIDTH)return used==UINT64_MAX;
    if(__builtin_popcountll(used)+(WIDTH-n)*(1+WIDTH+n)/2<64)return 0;
    for (int x=start;x<64;x++){
        if((x&(x-1))==0)continue;
        columns[n]=x;
        if(solve(n+1,x+1,extend(used,n,x)))return 1;
    }
    return 0;
}
int main(void){
    uint64_t a=1;
    for(int i=0;i<6;i++)a=extend(a,i,columns[i]);
    int ok=solve(6,1,a);
    printf("width=%d visits=%" PRIu64 " success=%d\n",WIDTH,visits,ok);
    if(ok)for(int i=0;i<WIDTH;i++)printf("%d%c",columns[i],i==WIDTH-1?'\n':' ');
    return 0;
}
