/* E23. No knowledge of the synchronizing word. No time, step index,
   or special command. A single conditional coordinate update. */
static volatile uint64_t retained22=0;
static uint32_t base23(uint64_t word){
    uint32_t s=0;
    for (unsigned j=0;j<6;j++)s|=((uint32_t)__builtin_parityll(word&masks22[j]))<<j;
    return s;
}
static inline uint32_t mul23(uint32_t s){
    return ((s<<1)&63U)^((s>>5)*3U);
}
static uint32_t sense22(uint64_t word){
    uint32_t a=base23(word);
    return word>>63?mul23(a):a;
}
static uint32_t choose22(unsigned target,unsigned reserved){
    if (target>=64 || reserved)return 0xffffffffU;
    uint64_t w=retained22;
    uint32_t a=base23(w);
    uint32_t up=(uint32_t)(w>>63);
    uint32_t goal=up?((target>>1)^((target&1U)*33U)):target;
    uint32_t d=a^goal;
    uint64_t bit=d?(1ULL<<(d-1)):0;
    if (up) {
        if (!a && !target)bit=1ULL<<63;
    } else if (a && target==mul23(a) && !(w&bit))bit=1ULL<<63;
    if (bit)retained22=w^bit;
    return bit!=0;
}
