/* Source process. Consume a prompt, then feed the greedy output back.
   The final returned prediction has not yet been consumed. */
static int emit(unsigned n,int more) {
    if(!n || n>255 || more<0 || n+more>255) return 9;
    uint32_t id=0;
    for(unsigned i=0;i<n;i++) {
        unsigned v;
        if(scanf("%u",&v)!=1||v>=2048) return 10;
        id=llm_forward_step(v,i==n-1);
    }
    printf("%u",id);
    for(int j=0;j<more;j++){
        id=llm_forward_step(id,1);
        printf(" %u",id);
    }
    printf("\n");
    for(int b=0;b<2;b++)for(int l=0;l<LLM_NL;l++)
        printf("%u ",dispatch18(26,l,b,0,NULL,0));
    printf("\n");
    return 0;
}
static int selftest(void) {
    uint16_t ids[256];
    for(int k=0;k<256;k++)ids[k]=(k*k+31*k+123)%2048;
    if(tune18()!=E18_ID) return 12;
    int ns[]={1,2,3,4,5,6,7,8,9,13,16,31,32,63,64,96,128,136,160,192,224,254,255};
    int modes[]={1,4,8,9};
    unsigned long bytes=0;
    for(unsigned i=0;i<sizeof(ns)/sizeof(ns[0]);i++) {
        int n=ns[i];memory18(3);
        if(replay18(ids,n,0)!=n || memory18(0)!=0) return 13;
        for(int j=0;j<4;j++) {
            memory18(2);
            if(replay18(ids,n,modes[j])!=n)return 14;
            unsigned bad=memory18(1);
            if(bad){fprintf(stderr,"Mismatch n=%d mode=%d bytes=%u\n",n,modes[j],bad);return 15;}
            bytes+=(unsigned long)n*6144;
        }
    }
    ids[0]^=1;replay18(ids,255,9);
    unsigned bad=memory18(1);
    if(!bad)return 16;
    printf("Correct: %lu KV bytes, negative control %u different bytes.\n",bytes,bad);
    return 0;
}
int main(int argc,char **argv){
    if(argc<3)return 1;
    FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    init_llm_buffers();init_replay();
    size_t sz=fread(g_raw_buf,1,LLM_MAX_RAW,f);fclose(f);
    if(commit_loaded_model((uint32_t)sz)||g_model_crc!=0x2a9820a4U)return 3;
    if(!strcmp(argv[2],"check"))return selftest();
    if(argc!=4)return 4;
    return emit(atoi(argv[2]),atoi(argv[3]));
}
