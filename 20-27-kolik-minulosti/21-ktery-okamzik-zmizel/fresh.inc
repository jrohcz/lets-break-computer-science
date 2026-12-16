/* Replay in a different order with no reuse between histories, the other
   BOS choice and full forward steps. No answer is passed to the executable. */
static int pass21(unsigned id,unsigned slot,int logits){
    unsigned y=llm_forward_step_on(&g_vault_slots[slot],id,logits);
    if(y>=LLM_VOCAB)abort();
    return (int)y;
}
int main(int argc,char **argv){
    if(argc!=2)return 2;
    init_arenas();
    FILE *f=fopen(argv[1],"rb");if(!f)return 3;
    size_t n=fread(g_raw_buf,1,LLM_MAX_RAW,f);fclose(f);
    if(n!=2267088 || commit_loaded_model(n) || g_model_crc!=0x2a9820a4)return 4;
    uint32_t v[2];
    while(fread(v,4,2,stdin)==2){
        if(v[0]>=(1U<<18) || !v[1] || v[1]>94)return 5;
        g_pos=0;
        pass21(p20[0],20,0);
        for(unsigned j=1;j<NP20;j++)pass21(p20[j],(v[0]&(1U<<(18-j)))?20:4,0);
        for(unsigned i=0;i<v[1];i++){
            uint16_t q[2],y;
            if(fread(q,2,2,stdin)!=2)return 6;
            g_pos=NP20;
            if(q[0]!=65535)pass21(q[0],0,0);
            y=(uint16_t)pass21(q[1],0,1);
            if(fwrite(&y,2,1,stdout)!=1)return 7;
        }
    }
    return ferror(stdin)||ferror(stdout);
}
