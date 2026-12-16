/* E24. The whole variable application word between choices lives in held24.
   A fixed instance supplies family A or B. With an external stage we keep
   a local number. Otherwise the only control input is the choice bit. */
#define BAD24 0xffffffffU
#define EARLY24 65535U
#define SELF24 19U
#define FIRST24 8191U
typedef struct {
    uint32_t magic,n,off[20];
    uint16_t answer[62][4];
    uint16_t edge[165766][2];
    uint64_t row[27727];
} tableA24;
typedef struct {
    uint32_t magic,n,off[20];
    uint16_t answer[62][4];
    uint16_t lead,tail,extra[2];
    uint16_t edge[EDGES24][2];
    uint64_t row[EXITS24];
} tableB24;
typedef struct {tableA24 a;tableB24 b;} fixed24;
_Static_assert(sizeof(tableA24)==885464U,"fixed A");
_Static_assert(sizeof(tableB24)==SIZEB24,"fixed B");
static fixed24 *rom24;
static volatile uint32_t held24=0;
static inline const uint32_t *offset24(unsigned wide){
    return wide?rom24->b.off:rom24->a.off;
}
static inline uint32_t phase24(const uint32_t *bounds,uint32_t word){
    /* All the position information comes from the current word. */
    for(unsigned k=0;k<19;++k)if(word<bounds[k+1])return k;
    return BAD24;
}
static inline uint32_t valid24(unsigned wide,unsigned k,uint32_t code){
    if(wide>1 || k>SELF24)return 0;
    const uint32_t *p=offset24(wide);
    return k==SELF24?(code<p[19]):(code<p[k+1]-p[k]);
}
static uint32_t place24(unsigned wide,unsigned k,uint32_t code){
    if(!valid24(wide,k,code))return BAD24;
    held24=code;
    return code;
}
static uint32_t choose24(unsigned wide,unsigned stage,unsigned b){
    uint32_t code=held24;
    if(b>1 || !valid24(wide,stage,code))return BAD24;
    const uint32_t *p=offset24(wide);
    unsigned k=(stage==SELF24)?phase24(p,code):stage;
    if(k==18)return code;
    uint32_t local=code-(stage==SELF24?p[k]:0);
    uint32_t i=p[k]+local;
    uint32_t y;
    if(k<13)y=2*local+b;
    else if(wide)y=rom24->b.edge[i-FIRST24][b];
    else y=rom24->a.edge[i-FIRST24][b];
    held24=y+(stage==SELF24?p[k+1]:0);
    return held24;
}
static uint32_t result24(unsigned wide,unsigned stage,unsigned j){
    uint32_t code=held24;
    if(j>=62+wide || !valid24(wide,stage,code))return BAD24;
    const uint32_t *p=offset24(wide);
    if(stage==SELF24){
        if(code<p[18])return EARLY24;
        code-=p[18];
    }else if(stage<18)return EARLY24;
    uint64_t r=wide?rom24->b.row[code]:rom24->a.row[code];
    if(j==62)return rom24->b.extra[r>>63];
    unsigned v=j?(unsigned)((r>>(j+1))&1U):(unsigned)(r&3U);
    return wide?rom24->b.answer[j][v+1]:rom24->a.answer[j][v+1];
}
static uint32_t answer24(unsigned wide,unsigned stage,unsigned lead,unsigned tail){
    if(wide==1 && lead==rom24->b.lead && tail==rom24->b.tail)return result24(wide,stage,62);
    if(lead==EARLY24)for(unsigned j=0;j<62;j++)
        if(tail==(wide?rom24->b.answer[j][0]:rom24->a.answer[j][0]))return result24(wide,stage,j);
    return BAD24;
}
