static int frozen21=0;
static uint16_t results21[128];
static unsigned available21=0;
static uint32_t dec16_21(const uint8_t *p){return (uint32_t)p[0]+((uint32_t)p[1]<<8);}
static uint32_t probe21(unsigned lead,unsigned last,unsigned *previous){
    if (last<4 || last>=LLM_VOCAB || (lead!=65535U && (lead<4 || lead>=LLM_VOCAB)))return FAIL21;
    g_pos=NP20;
    if (lead!=65535U){
        if (lead==*previous)g_pos++;
        else llm_forward_step_on(g_active_cortex,lead,0);
    }
    *previous=lead;
    return llm_forward_step_on(g_active_cortex,last,1);
}
static uint32_t dispatch21(uint32_t op,uint32_t a,uint32_t b,uint32_t c,const uint8_t *p,size_t n){
    if (op==60) {
        switch(a) {
            case 0:return 0x21001201U;
            case 1:return (uint32_t)(g_arena_ptr-0x04000000ULL);
            case 2:return sizeof(book21);
            case 3:return sizeof(frame21);
            case 4:return g_tsc_mhz;
            case 5:return g_rapl_esu;
            case 6:return g_active_slot_id;
            case 7:return g_pos;
            case 8:return prepared21;
        }
        return FAIL21;
    }
    if (!g_model_ready)return FAIL21;
    if (op==67 && frozen21 && a<available21 && a+1<available21)
        return results21[a]|((uint32_t)results21[a+1]<<11);
    available21=0;
    unsigned previous=0;
    if (op==64 && frozen21){
        uint32_t u=probe21(a,b,&previous),v=probe21(a,c,&previous);
        return (u|v)>=LLM_VOCAB?FAIL21:u|(v<<11);
    }
    if (op==66 && frozen21 && a>0 && a<=128 && !(a&1) && n>=4*a){
        for (unsigned j=0;j<a;j++){
            uint32_t u=probe21(dec16_21(p+4*j),dec16_21(p+4*j+2),&previous);
            if (u>=LLM_VOCAB)return FAIL21;
            results21[j]=(uint16_t)u;
        }
        return available21=a;
    }
    frozen21=0;
    if (op==61)return seed21();
    if (!prepared21)return FAIL21;
    if (op==62 && b<=256)return audit21(a,b);
    if (op==63 && n>=3 && a<=1 && p[2]<4) {
        uint32_t code=dec16_21(p)+((uint32_t)p[2]<<16);
        uint32_t result=restore21(code,(int)a);
        frozen21=(result==NP20);
        return result;
    }
    return FAIL21;
}
