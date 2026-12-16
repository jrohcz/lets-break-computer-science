static frame21 whole[2][NP20];
static void must21(int truth){if(!truth){fprintf(stderr,"E21 mismatch\n");exit(1);}}
static void naive21(void){
    for (unsigned bit=0;bit<2;bit++){
        g_pos=0;
        for(unsigned p=0;p<NP20;p++){
            llm_forward_step_on(original21(bit),p20[p],0);
            read_frame21(p,&whole[bit][p]);
        }
    }
    uint32_t a,q;
    while(scanf("%u%u",&a,&q)==2){
        must21(a<=MAX21 && q>=4 && q<LLM_VOCAB);
        must21(restore21(a,0)==NP20);
        uint32_t wrong[LLM_NL]={0};
        for (unsigned p=0;p<NP20;p++) {
            frame21 full;
            read_frame21(p,&full);
            for (unsigned l=0;l<LLM_NL;l++){
                if (!same21(&full.row[l],&whole[choice21(a,p)][p].row[l],sizeof(kv21)))wrong[l]|=1U<<p;
            }
        }
        must21(!wrong[0]&&!wrong[1]);
        uint32_t correct=llm_forward_step_on(g_active_cortex,q,1);
        for(unsigned p=0;p<NP20;p++)put_frame21(p,&whole[choice21(a,p)][p]);
        g_pos=NP20;
        uint32_t guessed=llm_forward_step_on(g_active_cortex,q,1);
        must21(restore21(a,1)==NP20);
        uint32_t folded=llm_forward_step_on(g_active_cortex,q,1);
        must21(folded==correct);
        printf("%u %u %u %u %u",a,q,correct,guessed,folded);
        for(unsigned l=0;l<LLM_NL;l++)printf(" %u",wrong[l]);
        putchar('\n');
    }
}
int main(int argc,char **argv){
    must21(argc>=3);
    init_arenas();
    book=arena_alloc(sizeof(book21),64);tmp21=arena_alloc(sizeof(frame21),64);
    FILE *f=fopen(argv[1],"rb");must21(f!=NULL);
    size_t n=fread(g_raw_buf,1,LLM_MAX_RAW,f);fclose(f);
    must21(n==2267088 && commit_loaded_model(n)==0 && g_model_crc==0x2a9820a4);
    must21(seed21()==sizeof(*book));
    put_frame21(0,&book->bos);
    key21(0,0)[0]+=10.0f;
    must21(mismatch21(0,&book->bos)==1);
    put_frame21(0,&book->bos);
    if (!strcmp(argv[2],"audit") && argc==5) {
        unsigned start=atoi(argv[3]),count=atoi(argv[4]);
        uint32_t result=audit21(start,count);
        printf("%u %u %u\n",start,count,result);fflush(stdout);
        must21(result<=(2U<<18)-2);
    }else if(!strcmp(argv[2],"naive"))naive21();
    else return 2;
    return 0;
}
