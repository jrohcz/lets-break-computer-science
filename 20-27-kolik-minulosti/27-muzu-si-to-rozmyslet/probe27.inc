/* Diagnostic layer only. Runs each hypothesis separately from the same
   word. Return the unmodified output followed by the outcome of every
   single edit. Also include all 18x18 ordered pairs, including returns. */
static uint8_t extra27[1200];
static unsigned size27=0;
static unsigned batch27(unsigned m,unsigned first,unsigned count){
    unsigned n=(m==14)?TAGS27:SIZE27;
    unsigned step=m==14?3:43;
    if((m!=14 && m!=18 && m!=19)||!count||first>=n||count>n-first||count>sizeof(extra27)/step)return BAD27;
    for(unsigned q=0;q<step*count;q++)extra27[q]=0;
    for(unsigned offset=0;offset<count;offset++){
        unsigned x=first+offset;
        uint8_t *out=extra27+step*offset;
        unsigned origin=set27(m,x);
        out[0]=(uint8_t)see27(m);
        for(unsigned j=1;j<=18;j++){
            held27=origin;
            unsigned u=change27(m,j);
            unsigned a=see27(m);
            if(a>1)return BAD27;
            out[j>>3]|=(uint8_t)(a<<(j&7));
            if(m==14){
                if(u!=(a?31U:7U))return BAD27;
                continue;
            }
            if((u&(SIZE27-1))!=(x^(1U<<(18-j))))return BAD27;
            for(unsigned k=1;k<=18;k++){
                held27=u;
                unsigned v=change27(m,k);
                unsigned b=see27(m);
                if(b>1 || (v&(SIZE27-1))!=((u&(SIZE27-1))^(1U<<(18-k))))return BAD27;
                if(j==k && v!=origin)return BAD27;
                unsigned t=19+18*(j-1)+(k-1);
                out[t>>3]|=(uint8_t)(b<<(t&7));
            }
        }
    }
    held27=0;
    return count*step;
}

static uint32_t dispatch27(unsigned op,unsigned a,unsigned b,unsigned c,const uint8_t *data,unsigned len){
    if(op==94){
        if(!a)return 0x27001201U;
        if(a==1)return sizeof(selector27);
        if(a==2)return sizeof(book27);
        if(a==3)return sizeof(held27);
        if(a==4)return held27;
    }
    if(op==95 && len>=(a==14?2U:3U)){
        unsigned x=data[0]+((unsigned)data[1]<<8);
        if(a!=14)x+=(unsigned)data[2]<<16;
        return set27(a,x);
    }
    if(op==96)return change27(a,b);
    if(op==97)return see27(a);
    if(op==98){
        unsigned amount=batch27(a,b,c);
        if(amount==BAD27)return BAD27;
        size27=amount;
        return amount;
    }
    return BAD27;
}
