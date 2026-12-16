static int ready20=0;
static uint32_t dispatch20(uint32_t op,uint32_t a,uint32_t b,uint32_t c,const uint8_t *payload,size_t n) {
    const uint32_t bad=0xffffffffU;
    if (op==40) {
        switch (a) {
            case 0:return 0x20300100U+AUDIT20;
            case 1:return (uint32_t)(g_arena_ptr-0x04000000ULL);
            case 2:return sizeof(cortex_slot_t);
            case 3:return sizeof(rup_ws_t);
            case 4:return g_tsc_mhz;
            case 5:return g_rapl_esu;
            case 6:return g_active_slot_id;
            case 7:return g_pos;
            case 8:return sizeof(original20);
            case 9:return LLM_MAX_RAW;
            case 10:return AUDIT20?64U:0U;
        }
        return bad;
    }
    if (op==42 && a<2) return law20(a);
    if (!g_model_ready) return bad;
    if (op==41 && ready20 && a>=4 && a<LLM_VOCAB && b>=4 && b<LLM_VOCAB) {
        g_pos=NP20;
        uint32_t u=llm_forward_step_on(g_active_cortex,a,1);
        g_pos=NP20;
        uint32_t v=llm_forward_step_on(g_active_cortex,b,1);
        return u|(v<<11);
    }
    ready20=0;
    if (op==43 && a<64) {move20(a);return g_active_slot_id;}
    if ((op==44 && a<64) || (op==52 && n>=NP20)) {
        g_pos=0;
        for (size_t i=0;i<NP20;i++) {
            uint32_t s=op==44?a:payload[i];
            if (s>=64) return bad;
            move20(s);
            llm_forward_step_on(g_active_cortex,p20[i],0);
        }
        move20(0);
        ready20=1;
        return g_pos;
    }
#if AUDIT20
    if (op==45 && a<3 && b>0 && b<=64 && c<64 && !g_active_slot_id) return trial20(a,b,c);
    if (op==46 && a>=1 && a<=2 && b>0 && b<=(a==1?512U:32768U) && !g_active_slot_id) return only20(a,b);
    if (op==47 && a<32) return (uint32_t)ids20[2*a]|((uint32_t)ids20[2*a+1]<<11);
    if (op==48 && a<64) return traverse20(a);
#else
    (void)c;
#endif
    return bad;
}
