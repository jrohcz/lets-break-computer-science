static uint32_t dispatch22(uint32_t op,uint32_t a,uint32_t b){
    if (op==70){
        if(!a)return 0x22003f01U;
        if(a==1)return sizeof(rules22);
        if(a==2)return sizeof(retained22);
        if(a==3)return (uint32_t)(g_arena_ptr-0x04000000ULL);
        if(a==4)return (uint32_t)g_tsc_mhz;
        if(a==5)return (uint32_t)g_rapl_esu;
    }
    if(op==71)return choose22(a,b);
    if(op==72 && a>=4 && a<=2047 && b>=4 && b<=2047){
        uint32_t u=answer22(a),v=answer22(b);
        return u|(v<<11);
    }
    if(op==73 && a<2)return (uint32_t)(retained22>>(32*a));
    return 0xffffffffU;
}
