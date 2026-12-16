/* External stimulus has two pins at all times. No "this is the joint
   event" signal to the autonomous design. Both pins are sampled together. */
static uint32_t gates26(unsigned design,const uint8_t *sequence,uint8_t *out){
    if(design>=2)return 0xffffffffU;
    const net25 *c=&circuits26[design];
    uint32_t *v=scratch25, next[10];
    v[0]=0;v[1]=0xffffffffU;
    for(unsigned j=0;j<c->width;j++)v[3+j]=0;
    unsigned n=0;
    for(unsigned k=0;k<=17;k++){
        v[2]=k<17?get25(sequence+8*k):0;
        v[c->pins-1]=k<17?get25(sequence+8*k+4):0;
        if(c->marked)for(unsigned j=0;j<5;j++)v[3+c->width+j]=0U-((k>>j)&1U);
        for(unsigned j=0;j<c->count;j++)v[c->pins+j]=lut25(v,c->nodes+j);
        put25(out+n,v[c->ready]);n+=4;
        put25(out+n,v[c->had]);n+=4;
        if(k==17)break;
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
