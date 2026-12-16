/* Execute one fixed, mapped gate network on 32 independent inputs in
   parallel. A bit position in each uint32_t belongs to one history.
   No stage number reaches either autonomous network. Each step reads the
   current 32 choices and registered bits, and writes all registers together. */
static inline uint32_t select25(uint32_t s,uint32_t a,uint32_t b){
    return a^(s&(a^b));
}
static inline uint32_t pair25(uint32_t a,uint32_t b,uint32_t t){
    uint32_t x=select25(a,0U-(t&1U),0U-((t>>1)&1U));
    uint32_t y=select25(a,0U-((t>>2)&1U),0U-((t>>3)&1U));
    return select25(b,x,y);
}
static uint32_t lut25(const uint32_t *v,const gate25 *g){
    uint32_t a=v[g->a],b=v[g->b],c=v[g->c],d=v[g->d],t=g->table;
    uint32_t x=select25(c,pair25(a,b,t),pair25(a,b,t>>4));
    uint32_t y=select25(c,pair25(a,b,t>>8),pair25(a,b,t>>12));
    return select25(d,x,y);
}
static void put25(uint8_t *dst,uint32_t a){
    for(unsigned j=0;j<4;j++)dst[j]=(uint8_t)(a>>(8*j));
}
static uint32_t get25(const uint8_t *src){
    uint32_t a=0;
    for(unsigned j=0;j<4;j++)a|=(uint32_t)src[j]<<(8*j);
    return a;
}
static uint32_t scratch25[2600];
static uint32_t gates25(unsigned design,const uint8_t *sequence,uint8_t *out){
    if(design>=3)return 0xffffffffU;
    const net25 *c=&circuits25[design];
    uint32_t *v=scratch25, next[11];
    v[0]=0;v[1]=0xffffffffU;
    for(unsigned j=0;j<c->width;j++)v[3+j]=0;
    unsigned n=0;
    for(unsigned k=0;k<=18;k++){
        v[2]=k<18?get25(sequence+4*k):0;
        if(c->marked)for(unsigned j=0;j<5;j++)v[3+c->width+j]=0U-((k>>j)&1U);
        for(unsigned j=0;j<c->count;j++)v[c->pins+j]=lut25(v,c->nodes+j);
        put25(out+n,v[c->ready]);n+=4;
        put25(out+n,v[c->had]);n+=4;
        if(k==18)break;
        for(unsigned j=0;j<c->width;j++){
            const ff25 *r=c->ff+j;
            next[j]=select25(v[r->enable],v[3+j],v[r->data])&~v[r->reset];
        }
        for(unsigned j=0;j<c->width;j++){
            v[3+j]=next[j];put25(out+n,next[j]);n+=4;
        }
    }
    return n;
}
