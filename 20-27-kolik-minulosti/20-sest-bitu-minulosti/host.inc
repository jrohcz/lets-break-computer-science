static void require20(int ok,const char *msg) {
    if (!ok) { fprintf(stderr,"Error: %s\n",msg); exit(1); }
}
static void check20(void) {
    const size_t size=sizeof(cortex_slot_t);
    for (int b=0;b<256;b++) {
        require20(invert20(invert20(b))==b,"involution");
        if (b<243) {
            unsigned x=b, y=invert20(b);
            for (int k=0;k<5;k++) {require20(x%3+y%3==2,"trits");x/=3;y/=3;}
        } else require20(invert20(b)==b,"reservation");
    }
    g_active_cortex->layers[0].wq[1]^=1;
    require20(memcmp(g_active_cortex,g_vault_slots,size)!=0,"negative");
    g_active_cortex->layers[0].wq[1]^=1;
    for (unsigned s=0;s<64;s++) {
        for (unsigned t=0;t<64;t++) {
            move20(s);
            require20(g_active_slot_id==s && !memcmp(g_active_cortex,&g_vault_slots[s],size),"from");
            move20(t);
            require20(g_active_slot_id==t && !memcmp(g_active_cortex,&g_vault_slots[t],size),"to");
        }
        unsigned diff=0;
        for (size_t i=0;i<size;i++) diff+=((uint8_t*)&g_vault_slots[s])[i]!=((uint8_t*)g_vault_slots)[i];
        printf("%u %u %u\n",s,64U,diff);
    }
}
static void grid20(int begin,int end) {
    for (int s=begin;s<end;s++) {
        g_pos=0;
        for (size_t i=0;i<NP20;i++) llm_forward_step_on(&g_vault_slots[s],p20[i],0);
        printf("%d",s);
        for (unsigned q=4;q<2048;q++) {
            g_pos=NP20;
            printf(" %u",llm_forward_step_on(&g_vault_slots[0],q,1));
        }
        putchar('\n');fflush(stdout);
    }
}
static void schedule20(int nr) {
    for (int r=-1;r<nr;r++) {
        unsigned start=(13U+17U*(r+1))&63U;
        for (unsigned dwell=1;dwell<=64;dwell*=2) {
            g_pos=0;uint32_t x=0;
            printf("%d %u %u",r,dwell,start);
            for (unsigned i=0;i<64;i++) {
                unsigned s=(start+7U*(i/dwell))&63;
                x=llm_forward_step_on(&g_vault_slots[s],x,1);
                printf(" %u",x);
            }
            putchar('\n');fflush(stdout);
        }
    }
}
int main(int argc,char **argv) {
    require20(argc>=3,"weights mode");
    init_arenas();
    FILE *f=fopen(argv[1],"rb");require20(f!=NULL,"open");
    size_t n=fread(g_raw_buf,1,LLM_MAX_RAW,f);fclose(f);
    require20(n==2267088 && commit_loaded_model(n)==0 && g_model_crc==0x2a9820a4,"model");
    if (!strcmp(argv[2],"check")) check20();
    else if (!strcmp(argv[2],"grid") && argc==5) {
        int a=atoi(argv[3]),b=atoi(argv[4]);require20(a>=0 && a<b && b<=64,"range");grid20(a,b);
    } else if (!strcmp(argv[2],"schedule") && argc==4) schedule20(atoi(argv[3]));
    else return 2;
    return 0;
}
