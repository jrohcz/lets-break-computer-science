static const cortex_slot_t *original21(unsigned bit){
#ifdef HOST18
    return &g_vault_slots[column21(bit)];
#else
    move20(column21(bit));
    return g_active_cortex;
#endif
}
static uint32_t seed21(void){
    prepared21=0;
    if (!g_model_ready)return FAIL21;
    for (unsigned bit=0;bit<2;bit++){
        g_pos=0;
        const cortex_slot_t *C=original21(bit);
        for(unsigned p=0;p<NP20;p++){
            if (capture21(C,p20[p],bit))return FAIL21;
            if (p==0) {
                if (!bit)read_frame21(0,&book->bos);
                else if (mismatch21(0,&book->bos))return FAIL21-1;
            } else if (!bit)get21(p,0,&book->first[p-1]);
            else {
                kv21 t;
                get21(p,0,&t);
                if (!same21(&t,&book->first[p-1],sizeof(t)))return FAIL21-2;
            }
        }
    }
    move20(0);g_pos=0;
    prepared21=1;
    return sizeof(book21);
}
static uint32_t restore21(uint32_t code,int fold){
    if (!prepared21 || code>MAX21)return FAIL21;
    g_pos=0;
    if(fold){
        put_frame21(0,&book->bos);
        g_pos=1;
        for(unsigned p=1;p<NP20;p++)fold21(choice21(code,p));
    }else{
        for(unsigned p=0;p<NP20;p++)llm_forward_step_on(original21(choice21(code,p)),p20[p],0);
    }
    move20(0);
    return g_pos;
}
/* Compare each distinct nonempty binary prefix once. One reference
   warmup reconstructs the common ancestors at the start of each chunk. */
static uint32_t audit21(uint32_t start,uint32_t count){
    if (!prepared21 || start>MAX21 || !count || count>MAX21+1-start)return FAIL21;
    uint32_t seen=0;
    g_pos=0;
    llm_forward_step_on(original21(0),p20[0],0);
    if (mismatch21(0,&book->bos))return FAIL21-3;
    for(unsigned a=start;a<start+count;a++){
        unsigned first=1;
        if(a)while(first<NP20 && choice21(a,first)==choice21(a-1,first))first++;
        if(a==start){
            for(unsigned p=1;p<first;p++)llm_forward_step_on(original21(choice21(a,p)),p20[p],0);
        }
        for(unsigned p=first;p<NP20;p++){
            unsigned bit=choice21(a,p);
            g_pos=p;
            llm_forward_step_on(original21(bit),p20[p],0);
            read_frame21(p,tmp21);
            for(unsigned l=0;l<LLM_NL;l++){
                memset(key21(l,p),0xa5,sizeof(tmp21->row[l].k));
                memset(value21(l,p),0xa5,sizeof(tmp21->row[l].v));
            }
            g_pos=p;
            fold21(bit);
            uint32_t bad=mismatch21(p,tmp21);
            if(bad || g_pos!=p+1)return 0x80000000U|(bad<<24)|(p<<18)|a;
            seen++;
        }
    }
    move20(0);g_pos=0;
    return seen;
}
