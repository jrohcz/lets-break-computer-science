/* E19. Decode one finite-rank history on the target, with no external state.
   11*(j+k) + (n-j) <= 3060 bits. Arithmetic is unsigned, little endian. */
#define ID19 0x193a0001u
#define WORDS19 96
typedef struct { uint32_t limb[WORDS19]; } big19;
static int less19(const big19 *a,const big19 *b){
    for(int i=WORDS19-1;i>=0;i--)
        if(a->limb[i]!=b->limb[i])return a->limb[i]<b->limb[i];
    return 0;
}
static void subtract19(big19 *a,const big19 *b){
    uint64_t borrow=0;
    for(int i=0;i<WORDS19;i++){
        uint64_t x=a->limb[i],y=b->limb[i]+borrow;
        a->limb[i]=(uint32_t)(x-y);
        borrow=x<y;
    }
}
static void multiply19(big19 *a,uint32_t k){
    uint64_t carry=0;
    for(int i=0;i<WORDS19;i++){
        uint64_t next=(uint64_t)a->limb[i]*k+carry;
        a->limb[i]=(uint32_t)next;
        carry=next>>32;
    }
}
static uint32_t divide19(big19 *a,uint32_t k){
    uint64_t rem=0;
    for(int i=WORDS19-1;i>=0;i--){
        uint64_t next=(rem<<32)|a->limb[i];
        a->limb[i]=(uint32_t)(next/k);
        rem=next%k;
    }
    return (uint32_t)rem;
}
static int bits19(const big19 *a){
    for(int i=WORDS19-1;i>=0;i--)if(a->limb[i])
        return i*32+32-__builtin_clz(a->limb[i]);
    return 0;
}
static void choose19(big19 *a,int n,int k){
    memset(a,0,sizeof(*a));
    if(k<0||n<k)return;
    a->limb[0]=1;
    if(k>n-k)k=n-k;
    for(int i=1;i<=k;i++){
        multiply19(a,(uint32_t)(n-k+i));
        divide19(a,(uint32_t)i);
    }
}
static uint32_t word19(const uint8_t *p){
    return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
typedef struct {
    uint16_t ids[256],other[256];
    int n,j;
} decoded19;

static int decode19(const uint8_t *file,uint32_t len,decoded19 *d){
    if(len<16||len>400 || word19(file)!=0x01393145u || word19(file+4)!=g_model_crc)return 0;
    int n=file[8],j=file[9],k=file[10],end=file[11];
    if(j>n||k>n-j||end>n||(k?end<j+k:end!=j))return 0;
    big19 rank={{0}},capacity,one={{1}};
    if(k)choose19(&capacity,end-j-1,k-1);
    else choose19(&capacity,0,0);
    for(int i=0;i<k;i++)multiply19(&capacity,2047);
    for(unsigned i=0;i<len-16;i++)rank.limb[i/4]|=(uint32_t)file[12+i]<<(8*(i%4));
    d->ids[0]=0;
    d->n=n;d->j=j;
    for(int i=1;i<=j;i++)d->ids[i]=(uint16_t)divide19(&rank,2048);
    if(!less19(&rank,&capacity))return 0;
    subtract19(&capacity,&one);
    if((unsigned)((11*j+bits19(&capacity)+7)/8)!=len-16)return 0;
    memset(d->other,0xff,sizeof(d->other));
    if(!k)return bits19(&rank)==0;
    uint16_t digits[256];
    for(int i=k-1;i>=0;i--)digits[i]=(uint16_t)divide19(&rank,2047);
    d->other[end]=digits[k-1];
    /* Below the known last correction, remaining positions are a ranked subset.
       C(x-1,i)=C(x,i)*(x-i)/x, C(x-1,i-1)=C(x,i)*i/x. */
    int x=end-j-2;
    big19 c;
    choose19(&c,x,k-1);
    for(int i=k-1;i>0;i--){
        while(less19(&rank,&c)){
            if(x<i)return 0;
            multiply19(&c,(uint32_t)(x-i));divide19(&c,(uint32_t)x);
            x--;
        }
        if(x<i-1||x+j+1>=end)return 0;
        subtract19(&rank,&c);
        d->other[x+j+1]=digits[i-1];
        if(i>1){
            multiply19(&c,(uint32_t)i);divide19(&c,(uint32_t)x);
            x--;
        }
    }
    return bits19(&rank)==0;
}

static uint32_t restore19(const uint8_t *file,uint32_t len,int predict){
    decoded19 d;
    if(!g_model_ready||!decode19(file,len,&d)||(predict&&d.n>=255))return BAD18;
    if(replay18(d.ids,d.j,4)!=(uint32_t)d.j)return BAD18;
    for(int i=d.j+1;i<=d.n;i++){
        uint32_t pred=llm_forward_step(d.ids[i-1],1);
        uint32_t alt=d.other[i];
        if(pred>=2048u){g_pos=0;return BAD18;}
        d.ids[i]=(uint16_t)(alt==65535u?pred:alt+(alt>=pred));
    }
    uint8_t check[400+512];
    memcpy(check,file,len-4);
    for(int i=0;i<=d.n;i++){
        check[len-4+2*i]=(uint8_t)d.ids[i];
        check[len-3+2*i]=(uint8_t)(d.ids[i]>>8);
    }
    if(crc32_ieee(check,len-4+2*(d.n+1))!=word19(file+len-4)){
        g_pos=0;
        return BAD18;
    }
    return predict?llm_forward_step(d.ids[d.n],1):d.ids[d.n];
}

static uint32_t top_two19(uint32_t token){
    if(!g_model_ready||token>=2048u||g_pos>=255u)return BAD18;
    uint32_t first=llm_forward_step(token,1),second=0;
    float val=-1.e30f;
    for(uint32_t v=0;v<LLM_VOCAB;v++) if(v!=first){
        float score=dot_i8_f32_384(g_emb_i8+(size_t)v*LLM_D,g_h)*g_emb_sc[v];
        if(score>val){val=score;second=v;}
    }
    return first|(second<<11);
}
