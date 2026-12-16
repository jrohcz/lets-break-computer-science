/* E21. The paired trajectories are public, the choices between them private.
   All positions use the same fixed token regardless of the choices. */
#define MAX21 ((1U<<18)-1)
#define FAIL21 0xffffffffU
typedef struct {float k[LLM_KVDIM],v[LLM_KVDIM];} kv21;
typedef struct {kv21 row[LLM_NL];} frame21;
typedef struct {float x[LLM_D],q[LLM_D];kv21 kv;} local21;
typedef struct {
    frame21 bos;
    kv21 first[NP20-1];
    local21 second[2][NP20-1];
} book21;
_Static_assert(NP20==19 && sizeof(book21)==172032,"fixed text and model");
static book21 *book;
static frame21 *tmp21;
static int prepared21=0;
static inline float *key21(unsigned l,unsigned p){return g_k_cache+((size_t)l*LLM_MAX_SEQ+p)*LLM_KVDIM;}
static inline float *value21(unsigned l,unsigned p){return g_v_cache+((size_t)l*LLM_MAX_SEQ+p)*LLM_KVDIM;}
static void get21(unsigned p,unsigned l,kv21 *kv){
    memcpy(kv->k,key21(l,p),sizeof(kv->k));memcpy(kv->v,value21(l,p),sizeof(kv->v));
}
static void put21(unsigned p,unsigned l,const kv21 *kv){
    memcpy(key21(l,p),kv->k,sizeof(kv->k));memcpy(value21(l,p),kv->v,sizeof(kv->v));
}
static void read_frame21(unsigned p,frame21 *dst){
    for (unsigned l=0;l<LLM_NL;l++)get21(p,l,&dst->row[l]);
}
static void put_frame21(unsigned p,const frame21 *src){
    for (unsigned l=0;l<LLM_NL;l++)put21(p,l,&src->row[l]);
}
static int same21(const void *a,const void *b,size_t size){
    const uint8_t *x=a,*y=b;uint8_t d=0;
    for(size_t i=0;i<size;i++)d|=x[i]^y[i];
    return d==0;
}
static uint32_t mismatch21(unsigned p,const frame21 *dst){
    for (unsigned l=0;l<LLM_NL;l++){
        if (!same21(dst->row[l].k,key21(l,p),sizeof(dst->row[l].k)))return 1+2*l;
        if (!same21(dst->row[l].v,value21(l,p),sizeof(dst->row[l].v)))return 2+2*l;
    }
    return 0;
}
static inline uint32_t choice21(unsigned code,unsigned pos){return (code>>(18-pos))&1U;}
static inline uint32_t column21(unsigned bit){return bit?20U:4U;}
/* No observations during the prefix. Capture exactly at the input to
   the second attention, before it mixes choices across positions. */
static void snapshot21(unsigned bit,unsigned p) {
    local21 *r=&book->second[bit][p-1];
    memcpy(r->x,g_x,sizeof(r->x));memcpy(r->q,g_q,sizeof(r->q));
    get21(p,1,&r->kv);
}
