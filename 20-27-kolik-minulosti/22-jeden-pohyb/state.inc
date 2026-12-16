/* E22. One persistent application word. Bit 63 is always zero.
   Other mutable objects in the x86 image belong to the carrier (NIC, clock).
   Inputs are read or processed directly. The six-bit label is never retained. */
static volatile uint64_t retained22=0;
static uint32_t sense22(uint64_t word){
    uint32_t code=0;
    for (unsigned j=0;j<6;j++)code|=((uint32_t)__builtin_parityll(word&masks22[j]))<<j;
    return code;
}
static uint32_t choose22(unsigned target,unsigned relative){
    if (target>=64 || relative>1)return 0xffffffffU;
    uint64_t old=retained22;
    uint32_t change=target;
    if (!relative)change^=sense22(old);
    if (!change)return 0;
    retained22=old^(1ULL<<(change-1));
    return 1;
}
static unsigned bits22(unsigned pos){
    unsigned j=4+(pos>>3);
    return ((rules22[j]|((uint32_t)rules22[j+1]<<8)|((uint32_t)rules22[j+2]<<16))>>(pos&7))&2047U;
}
static uint32_t answer22(unsigned q){
    if(q<4 || q>2047)return 0xffffffffU;
    unsigned s=sense22(retained22);
    q-=4;
    for(unsigned j=0;j<110;j++){
        unsigned pos=2044*11+j*86,at=bits22(pos);
        if(at>q)break;
        unsigned bit=pos+22+s;
        if(at==q && ((rules22[4+(bit>>3)]>>(bit&7))&1U))return bits22(pos+11);
    }
    return bits22(q*11);
}
