/* Experiment 18. All packet inputs to replay are consumed tokens.
   No control ever emits a logit for an already-known token. */
#define D LLM_D
#define F LLM_DFF
#define KV LLM_KVDIM
#define SEQ LLM_MAX_SEQ
#define NL LLM_NL
#define E18_ID 0x183A0001U
#define BAD18 0xffffffffU
typedef struct {
    float x[8*D],h[8*D],q[8*D],att[8*D],out[8*D],ff[8*F];
    float ks[NL*SEQ*KV],vs[NL*SEQ*KV];
    uint32_t saved_n;
    uint32_t costs[2][9][9], calibrated;
    uint8_t pick[SEQ+1], take[SEQ+1];
    uint32_t last[9];
} replay_space;
static replay_space *ws;
static void init_replay(void) {
    ws=arena_alloc(sizeof(replay_space),64);
    memset(ws,0,sizeof(*ws));
    ws->saved_n=BAD18;
}

/* Return only causal state. No query, attention read, output projection
   or feed-forward of layer 6 can affect a later token's K or V. */
static void cut_last(const uint16_t *ids, int base, int n) {
    for(int t=0;t<n;t++) {
        const int8_t *row=g_emb_i8+(size_t)ids[t]*D;
        for(int j=0;j<D;j++) ws->x[t*D+j]=(float)row[j]*g_emb_sc[ids[t]];
    }
    for(int l=0;l<NL;l++) {
        const llm_layer_t *L=g_layers+l;
        float *keys=g_k_cache+(l*SEQ+base)*KV, *vals=g_v_cache+(l*SEQ+base)*KV;
        for(int t=0;t<n;t++) {
            float *x=ws->x+t*D,*h=ws->h+t*D;
            rmsnorm_w(h,x,L->attn_norm,D);
            gemv_atg_5trit_scaled(L->wk,h,keys+t*KV,KV,D,L->gamma_k);
            gemv_atg_5trit_scaled(L->wv,h,vals+t*KV,KV,D,L->gamma_v);
            apply_rope_vec(keys+t*KV,LLM_NKV,base+t);
            if(l==NL-1) continue;
            gemv_atg_5trit_scaled(L->wq,h,ws->q+t*D,D,D,L->gamma_q);
            apply_rope_vec(ws->q+t*D,LLM_NH,base+t);
            attend18(l,base+t,ws->q+t*D,ws->att+t*D);
            rmsnorm_w(h,ws->att+t*D,L->attn_sub_norm,D);
            gemv_atg_5trit_scaled(L->wo,h,ws->out+t*D,D,D,L->gamma_o);
            for(int j=0;j<D;j++) x[j]+=ws->out[t*D+j];
            rmsnorm_w(h,x,L->ffn_norm,D);
            float *ff=ws->ff+t*F;
            gemv_atg_5trit_scaled(L->wup,h,ff,F,D,L->gamma_up);
            for(int j=0;j<F;j++){ float z=ff[j]>0.0f?ff[j]:0.0f; ff[j]=z*z; }
            rmsnorm_w(ff,ff,L->ffn_sub_norm,F);
            gemv_atg_5trit_scaled(L->wdn,ff,ws->out+t*D,D,F,L->gamma_dn);
            for(int j=0;j<D;j++) x[j]+=ws->out[t*D+j];
        }
    }
}

typedef void (*project18)(const uint8_t *,float *,int,float *,int,int,int,float,int);
static void lanes18(const uint16_t *ids,int base,int n,project18 proj) {
    for(int t=0;t<n;t++) {
        const int8_t *row=g_emb_i8+(size_t)ids[t]*D;
        for(int j=0;j<D;j++) ws->x[t*D+j]=(float)row[j]*g_emb_sc[ids[t]];
    }
    for(int l=0;l<NL;l++) {
        const llm_layer_t *L=g_layers+l;
        float *keys=g_k_cache+(l*SEQ+base)*KV, *vals=g_v_cache+(l*SEQ+base)*KV;
        for(int t=0;t<n;t++) rmsnorm_w(ws->h+t*D,ws->x+t*D,L->attn_norm,D);
        proj(L->wk,ws->h,D,keys,KV,KV,D,L->gamma_k,n);
        proj(L->wv,ws->h,D,vals,KV,KV,D,L->gamma_v,n);
        for(int t=0;t<n;t++) apply_rope_vec(keys+t*KV,LLM_NKV,base+t);
        if(l==NL-1) break;
        proj(L->wq,ws->h,D,ws->q,D,D,D,L->gamma_q,n);
        for(int t=0;t<n;t++) {
            apply_rope_vec(ws->q+t*D,LLM_NH,base+t);
            /* Future keys can already exist but never enter the reduction. */
            attend18(l,base+t,ws->q+t*D,ws->att+t*D);
            rmsnorm_w(ws->h+t*D,ws->att+t*D,L->attn_sub_norm,D);
        }
        proj(L->wo,ws->h,D,ws->out,D,D,D,L->gamma_o,n);
        for(int j=0;j<n*D;j++) ws->x[j]+=ws->out[j];
        for(int t=0;t<n;t++) rmsnorm_w(ws->h+t*D,ws->x+t*D,L->ffn_norm,D);
        proj(L->wup,ws->h,D,ws->ff,F,F,D,L->gamma_up,n);
        for(int j=0;j<n*F;j++){ float z=ws->ff[j]>0.0f?ws->ff[j]:0.0f;ws->ff[j]=z*z; }
        for(int t=0;t<n;t++) rmsnorm_w(ws->ff+t*F,ws->ff+t*F,L->ffn_sub_norm,F);
        proj(L->wdn,ws->ff,F,ws->out,D,D,F,L->gamma_dn,n);
        for(int j=0;j<n*D;j++) ws->x[j]+=ws->out[j];
    }
}
static void block18(const uint16_t *ids,int p,int n,int w) {
    if(w==1) cut_last(ids,p,1);
    else lanes18(ids,p,n,w==4 ? project4:project8);
}
static uint64_t ticks18(void) {
#ifdef HOST18
    return host_ticks();
#else
    uint32_t lo,hi;
    __asm__ volatile ("lfence; rdtsc; lfence":"=a"(lo),"=d"(hi)::"memory");
    return ((uint64_t)hi<<32)|lo;
#endif
}
/* Independent calibration stream. Median of three timed trials after a warmup.
   Measure all valid occupancies, allowing a partially-filled last register. */
static uint32_t tune18(void) {
    if(!g_model_ready) return BAD18;
    uint16_t ids[SEQ];
    uint32_t x=0x18ad5e2b;
    for(int i=0;i<SEQ;i++){x=x*1664525u+1013904223u; ids[i]=(x>>12)&2047;}
    for(int b=0;b<=1;b++) {
        int p=b*192;
        if(p) for(int i=0;i<p;i+=8) block18(ids+i,i,8,8);
        for(int w=1;w<=8;w=w==1?4:w*2) for(int k=1;k<=w;k++) {
            uint32_t a[3];
            block18(ids+p,p,k,w);
            for(int j=0;j<3;j++) {
                uint64_t t0=ticks18();
                block18(ids+p+j*8,p,k,w);
                a[j]=(uint32_t)(ticks18()-t0);
            }
            for(int i=0;i<2;i++) for(int j=i+1;j<3;j++) if(a[j]<a[i]){
                uint32_t s=a[i];a[i]=a[j];a[j]=s;
            }
            ws->costs[b][w][k]=a[1];
        }
    }
    g_pos=0;
    ws->calibrated=1;
    return E18_ID;
}
/* Shortest path through known time. Edge cost interpolated from two positions. */
static void plan18(int n) {
    uint64_t dist[SEQ+1];
    dist[n]=0;
    for(int p=n-1;p>=0;p--) {
        dist[p]=UINT64_MAX;
        uint32_t q=p<192?p:192;
        for(int w=1;w<=8;w=w==1?4:w*2) for(int k=1;k<=w && p+k<=n;k++) {
            uint64_t edge=(uint64_t)(192-q)*ws->costs[0][w][k]+(uint64_t)q*ws->costs[1][w][k];
            if(edge+dist[p+k]<dist[p]) {
                dist[p]=edge+dist[p+k];ws->pick[p]=w;ws->take[p]=k;
            }
        }
    }
}
static uint32_t replay18(const uint16_t *ids, int n,int mode) {
    if(!g_model_ready||n<0||n>255||
       !(mode==0||mode==1||mode==4||mode==8||(mode==9&&ws->calibrated))) return BAD18;
    g_pos=0;
    memset(ws->last,0,sizeof(ws->last));
    if(mode==0) {
        for(int i=0;i<n;i++) llm_forward_step(ids[i],0);
        ws->last[0]=n;
    } else {
        if(mode==9) plan18(n);
        for(int p=0;p<n;) {
            int w=mode==9?ws->pick[p]:mode;
            int k=mode==9?ws->take[p]:(n-p<w?n-p:w);
            block18(ids+p,p,k,w);
            ws->last[w]++;
            p+=k;
        }
        g_pos=n;
    }
    return g_pos;
}
/* Only live entries participate. Poison both arrays between trials.
   The comparison copy is inaccessible to the projection and attention code. */
static uint32_t memory18(uint32_t what) {
    uint32_t n=g_pos, diff=0;
    if(what==2||what==3) {
        uint32_t bytes=NL*SEQ*KV*4;
        memset(g_k_cache,0xa5,bytes);memset(g_v_cache,0x5a,bytes);
        if(what==3) {
            memset(ws->ks,0,bytes);memset(ws->vs,0,bytes);ws->saved_n=BAD18;
            memset(ws->x,0,offsetof(replay_space,ks));
        }
        g_pos=0;
        return 0;
    }
    if(what>1 || (what==1 && ws->saved_n!=n)) return BAD18;
    for(int b=0;b<2;b++) for(int l=0;l<NL;l++) {
        size_t off=(size_t)l*SEQ*KV;
        uint8_t *a=(uint8_t*)((b?g_v_cache:g_k_cache)+off);
        uint8_t *ref=(uint8_t*)((b?ws->vs:ws->ks)+off);
        if(!what) memcpy(ref,a,n*KV*4);
        else for(uint32_t j=0;j<n*KV*4;j++) diff+=(a[j]!=ref[j]);
    }
    if(!what)ws->saved_n=n;
    return diff;
}

static uint32_t dispatch18(unsigned op,unsigned a,unsigned b,unsigned c,const uint8_t *buf,unsigned available) {
    if(op==24) return E18_ID;
    if(!g_model_ready) return BAD18;
    if(op==20) {
        if(a>255 || c!=(11*a+7)/8 || c>available) return BAD18;
        uint16_t ids[SEQ];uint32_t queue=0,bits=0,j=0;
        for(unsigned i=0;i<a;i++){
            while(bits<11){queue|=(uint32_t)buf[j++]<<bits;bits+=8;}
            ids[i]=queue&2047;queue>>=11;bits-=11;
        }
        if(queue) return BAD18;
        return replay18(ids,(int)a,(int)b);
    }
    if(op==21) return memory18(a);
    if(op==22) return tune18();
    if(op==23 && a<2 && b<=8 && c<=8) return ws->costs[a][b][c];
    if(op==25) return ws->last[1]|(ws->last[4]<<8)|(ws->last[8]<<16);
    if(op==26 && a<NL && b<2) return crc32_ieee((const uint8_t*)((b?g_v_cache:g_k_cache)+a*SEQ*KV),g_pos*KV*4);
    if(op==27) return g_pos;
    return BAD18;
}
#undef D
#undef F
#undef KV
#undef SEQ
#undef NL
