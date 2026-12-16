/* Bench only. Eight-bit input choices are derived from the requested row.
   The machine itself receives only one bit and, for the marked version, k. */
static void put16_24(uint8_t *p,uint32_t v){
    p[0]=(uint8_t)v;p[1]=(uint8_t)(v>>8);
}
static uint32_t trace24(unsigned mode,unsigned first,unsigned count,uint8_t *out){
    if(mode>=4 || first>=262144 || !count || count>6 || count>262144-first)return BAD24;
    unsigned wide=mode>>1,autonomous=mode&1;
    unsigned n=0;
    for(uint32_t s=first;s<first+count;s++){
        held24=0;
        for(unsigned k=0;k<18;k++){
            unsigned stage=autonomous?SELF24:k;
            /* No reply is valid on an unfinished input. */
            if(result24(wide,stage,s%(62+wide))!=EARLY24)return BAD24;
            unsigned u=choose24(wide,stage,(s>>(17-k))&1U);
            if(u==BAD24 || u!=held24)return BAD24;
            put16_24(out+n,u);
            put16_24(out+n+2,u>>16);n+=4;
        }
        uint32_t v=held24;
        unsigned stage=autonomous?SELF24:18;
        for(unsigned i=0;i<62+wide;i++){
            unsigned y=result24(wide,stage,i);
            if(y>=2048 || v!=held24)return BAD24;
            put16_24(out+n,y);n+=2;
        }
        if(choose24(wide,stage,0)!=v || choose24(wide,stage,1)!=v || held24!=v)return BAD24;
    }
    return n;
}
