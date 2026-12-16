/* One actual carried application word. No caller-supplied step number.
   Gates match gates26(), but one history and one event are presented at a time. */
static volatile uint16_t pocket26=0;
static uint32_t event26(unsigned first,unsigned second,unsigned advance){
    const net25 *c=&circuits26[1];
    if(first>1 || second>1 || c->marked || c->width!=10)return 0xffffffffU;
    uint32_t *v=scratch25,word=pocket26;
    v[0]=0;v[1]=1;v[2]=first;
    for(unsigned i=0;i<10;i++)v[i+3]=(word>>i)&1U;
    v[c->pins-1]=second;
    for(unsigned j=0;j<c->count;j++)v[c->pins+j]=lut25(v,c->nodes+j)&1U;
    if(!advance)return word|(v[c->ready]<<16)|(v[c->had]<<17);
    uint32_t y=0;
    for(unsigned j=0;j<10;j++){
        const ff25 *r=c->ff+j;
        y|=((select25(v[r->enable],v[3+j],v[r->data])&~v[r->reset])&1U)<<j;
    }
    pocket26=(uint16_t)y;
    return pocket26;
}
