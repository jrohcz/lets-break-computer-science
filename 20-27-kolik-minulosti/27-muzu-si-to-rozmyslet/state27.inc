/* E27. One physical C storage location. Its meaning is fixed for the
   experiment (14, 18 or 19). The supervisor chooses the mode and loads a
   fresh message before changing that meaning. No counter or original input
   is retained here. The logical widths are not the CPU register width. */
#define BAD27 0xffffffffU
#define SIZE27 262144U
#define TAGS27 10832U
static volatile uint32_t held27=0;
static uint32_t row27(unsigned x){
    const uint8_t *p=book27+x*3;
    return p[0]+((unsigned)p[1]<<8)+((unsigned)p[2]<<16);
}
static uint32_t color27(unsigned x){
    /* Select the same source as the acyclic wiring in read18.v and
       read19.v. A CPU follows only the chosen branch of each selector. */
    unsigned line=START27;
    while(line>1){
        unsigned node=selector27[line-2];
        unsigned bit=(x>>(node>>22))&1;
        line=(node>>(11*bit))&2047;
    }
    return line;
}
static uint32_t set27(unsigned mode,unsigned v){
    if(mode==14){
        if(v>=TAGS27)return BAD27;
    }else if(mode==18 || mode==19){
        if(v>=SIZE27)return BAD27;
        if(mode==19)v|=color27(v)<<18;
    }else return BAD27;
    held27=v;
    return held27;
}
static uint32_t see27(unsigned mode){
    unsigned v=held27;
    if(mode==14 && v<TAGS27)return row27(v)&1;
    if(mode==18 && v<SIZE27)return color27(v);
    if(mode==19 && v<2*SIZE27)return v>>18;
    return BAD27;
}
static uint32_t change27(unsigned mode,unsigned pos){
    if(!pos||pos>18)return BAD27;
    unsigned v=held27;
    if(mode==14 && v<TAGS27){
        /* Entries 7 and 31 have all 19 answers equal to 0 and 1.
           Therefore a terminal state never needs a separate done bit. */
        held27=((row27(v)>>pos)&1)?31U:7U;
        return held27;
    }
    if((mode==18 && v<SIZE27)||(mode==19 && v<2*SIZE27)){
        unsigned w=(v&(SIZE27-1))^(1U<<(18-pos));
        if(mode==19)w|=color27(w)<<18;
        held27=w;
        return held27;
    }
    return BAD27;
}
