/* Native arithmetic path from the previous experiment. Only add an observer. */
#define main original_host_main
#include "e18/build/arm.c"
#undef main

static uint32_t runner_up(uint32_t first){
    uint32_t best=0;
    float val=-1.e30f;
    for(uint32_t v=0;v<LLM_VOCAB;v++) if(v!=first){
        float logit=dot_i8_f32_384(g_emb_i8+(size_t)v*LLM_D,g_h)*g_emb_sc[v];
        if(logit>val){val=logit;best=v;}
    }
    return best;
}
static int read_ids(unsigned *a, int n) {
    for(int i=0;i<n;i++) if(scanf("%u",&a[i])!=1||a[i]>=2048) return 0;
    return 1;
}
int main(int argc, char **argv){
    if(argc!=2) return 1;
    FILE *f=fopen(argv[1],"rb");if(!f)return 2;
    init_llm_buffers();init_replay();
    size_t sz=fread(g_raw_buf,1,LLM_MAX_RAW,f);fclose(f);
    if(commit_loaded_model((uint32_t)sz)||g_model_crc!=0x2a9820a4U)return 3;
    unsigned a[256],p[256]; int n,k; char tag;
    while(scanf(" %c %d %d",&tag,&n,&k)==3){
        if(n<1||n>255||k<0||k>255||!read_ids(a,n))return 4;
        g_pos=0;
        uint32_t next=0;
        for(int i=0;i<n;i++){
            next=llm_forward_step(a[i],tag=='T'||i==n-1);
            if(tag=='T') printf("%u ",next);
        }
        if(tag=='D'){
            if(n!=2 || !read_ids(p,k)) return 9;
            for(int t=0;t<=252;t++){
                uint32_t pos=g_pos;
                for(int i=0;i<k;i++){
                    g_pos=pos;
                    printf("%u ",llm_forward_step(p[i],1));
                }
                g_pos=pos;
                if(next==1 || t==252) break;
                next=llm_forward_step(next,1);
            }
        }else if(tag=='A'){
            if(n!=2||!read_ids(p,k)) return 5;
            for(int i=0;i<8;i++){
                printf("%u ",next);
                if(next==1)break;
                if(i<7)next=llm_forward_step(next,1);
            }
            printf("|");
            for(int i=0;i<k;i++){
                /* K,V for the first two positions are unchanged by every branch. */
                g_pos=n;
                printf(" %u",llm_forward_step(p[i],1));
            }
        } else if(tag=='G' || tag=='B'){
            if(n+k>256||!k||(tag=='B'&&!read_ids(p,k)))return 6;
            for(int i=0;i<k;i++) {
                if(tag=='B'){
                    if(p[i]>1)return 7;
                    uint32_t second=runner_up(next);
                    printf("%u %u ",next,second);
                    next=p[i]?second:next;
                }else printf("%u ",next);
                if(next==1)break;
                if(i+1<k)next=llm_forward_step(next,1);
            }
        } else if(tag!='T') return 8;
        putchar('\n');fflush(stdout);
    }
    return 0;
}
