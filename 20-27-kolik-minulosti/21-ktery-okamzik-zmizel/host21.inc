/* Replay fixed inputs along the tree. Rewind g_pos only to the first
   divergence. The forward transition never reads beyond its own position. */
static void need21(int ok,const char *label) {
    if (!ok) { fprintf(stderr,"Error: %s\n",label);exit(1); }
}
static uint32_t sid21(unsigned bit) {return bit?20:4;}
static void step21(unsigned s,unsigned x){
    need21(llm_forward_step_on(&g_vault_slots[s],x,0)==0,"step");
}
static void check21(void){
    const size_t width=LLM_KVDIM*sizeof(float);
    const size_t slot=sizeof(cortex_slot_t);
    for (unsigned s=4;s<=20;s+=16) {
        memcpy(g_active_cortex,&g_vault_slots[s],slot);
        size_t delta=0;
        for (int l=0;l<LLM_NL;l++) {
            cortex_layer_t *a=&g_active_cortex->layers[l], *b=&g_vault_slots[0].layers[l];
            for (size_t j=0;j<sizeof(a->wq);j++)delta+=(a->wq[j]!=b->wq[j]);
            memcpy(a->wq,b->wq,sizeof(a->wq));
        }
        need21(delta>0 && !memcmp(g_active_cortex,&g_vault_slots[0],slot),"Q-only");
        printf("slot %u diff Wq %zu other 0\n",s,delta);
    }
    for (unsigned s=0;s<64;s++) {
        float kv[2][LLM_NL][LLM_KVDIM];
        g_pos=0;uint32_t ref=llm_forward_step_on(&g_vault_slots[0],0,1);
        for (int l=0;l<LLM_NL;l++) {
            size_t off=(size_t)l*LLM_MAX_SEQ*LLM_KVDIM;
            memcpy(kv[0][l],g_k_cache+off,width);
            memcpy(kv[1][l],g_v_cache+off,width);
        }
        g_pos=0;
        uint32_t y=llm_forward_step_on(&g_vault_slots[s],0,1);
        unsigned different=0;
        for (int l=0;l<LLM_NL;l++) {
            size_t off=(size_t)l*LLM_MAX_SEQ*LLM_KVDIM;
            for (int i=0;i<LLM_KVDIM;i++) {
                different+=!!memcmp(kv[0][l]+i,g_k_cache+off+i,sizeof(float));
                different+=!!memcmp(kv[1][l]+i,g_v_cache+off+i,sizeof(float));
            }
        }
        if (s==0 || s%8==4)need21(!different && y==ref,"forgotten BOS");
        printf("BOS %u %u %u %u\n",s,different,ref,y);
    }
}
static void respond21(void) {
    uint32_t dims[2];
    need21(fread(dims,4,2,stdin)==2 && dims[0] && dims[1] && dims[0]<=524288 && dims[1]<=65536,"shape");
    uint16_t (*queries)[2]=malloc(dims[1]*sizeof(*queries)),*answers=malloc(dims[1]*2);
    need21(queries && answers && fread(queries,4,dims[1],stdin)==dims[1],"queries");
    uint32_t prev=0;
    for (uint32_t i=0;i<dims[0];i++){
        uint32_t code;
        need21(fread(&code,4,1,stdin)==1 && code<(1U<<NP20),"history");
        unsigned pos=0;
        if (i)while (pos<NP20 && !(((code^prev)>>(NP20-1-pos))&1U)) pos++;
        g_pos=pos;
        for (;pos<NP20;pos++)step21(sid21((code>>(NP20-1-pos))&1U),p20[pos]);
        prev=code;
        int previous=-1;
        for (uint32_t k=0;k<dims[1];k++){
            unsigned lead=queries[k][0],last=queries[k][1];
            need21((lead==65535 || (lead>=4 && lead<2048)) && last>=4 && last<2048,"query");
            g_pos=NP20;
            if (lead!=65535) {
                if (previous!=(int)lead)step21(0,lead);
                else g_pos=NP20+1;
            }
            previous=(int)lead;
            answers[k]=(uint16_t)llm_forward_step_on(&g_vault_slots[0],last,1);
            need21(answers[k]<2048,"answer");
        }
        need21(fwrite(answers,2,dims[1],stdout)==dims[1],"output");
    }
    free(queries);free(answers);
}
int main(int argc,char **argv){
    need21(argc==3,"weights mode");
    init_arenas();
    FILE *f=fopen(argv[1],"rb");need21(f!=NULL,"weights");
    size_t n=fread(g_raw_buf,1,LLM_MAX_RAW,f);fclose(f);
    need21(n==2267088 && commit_loaded_model(n)==0 && g_model_crc==0x2a9820a4,"crc");
    if (!strcmp(argv[2],"check"))check21();
    else if (!strcmp(argv[2],"rows"))respond21();
    else return 2;
    return 0;
}
