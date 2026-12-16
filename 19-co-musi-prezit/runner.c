#define main original_host_main
#include "e18/build/arm.c"
#undef main
#include "native19.c"

/* Each line is a byte string in hex. D returns the decoded positions, R restores
   K/V, C returns a new prediction, and B returns the top pair for one token. */
int main(int argc,char **argv){
    if(argc!=2)return 1;
    FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    init_llm_buffers();init_replay();
    size_t sz=fread(g_raw_buf,1,LLM_MAX_RAW,f);fclose(f);
    if(commit_loaded_model((uint32_t)sz)||g_model_crc!=0x2a9820a4U)return 3;
    char tag,hex[801];uint8_t b[400];
    while(scanf(" %c %800s",&tag,hex)==2){
        unsigned len=(unsigned)strlen(hex)/2;
        for(unsigned i=0;i<len;i++){
            unsigned val;
            if(sscanf(hex+2*i,"%2x",&val)!=1)return 4;
            b[i]=(uint8_t)val;
        }
        decoded19 d;
        if(tag=='D'){
            if(!decode19(b,len,&d)){puts("invalid");continue;}
            printf("%d %d",d.n,d.j);
            for(int i=1;i<=d.j;i++)printf(" %u",d.ids[i]);
            for(int i=d.j+1;i<=d.n;i++)if(d.other[i]<2047)printf(" %d %u",i,d.other[i]);
        } else if(tag=='R'||tag=='C'){
            memory18(3);
            uint32_t v=restore19(b,len,tag=='C');
            printf("%u %u",v,g_pos);
            if(v!=BAD18)for(unsigned z=0;z<2;z++)for(int l=0;l<6;l++)
                printf(" %u",dispatch18(26,l,z,0,NULL,0));
        } else if(tag=='B'&&len==2)printf("%u",top_two19((b[1]<<8)|b[0]));
        else return 5;
        putchar('\n');
    }
    return 0;
}
