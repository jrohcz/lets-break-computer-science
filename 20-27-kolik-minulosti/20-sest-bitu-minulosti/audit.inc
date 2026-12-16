static uint32_t traverse20(uint32_t from) {
    for (unsigned to=0;to<64;to++) {
        move20(from); move20(to);
        const uint8_t *a=(const uint8_t *)g_active_cortex;
        const uint8_t *b=(const uint8_t *)&g_vault_slots[to];
        uint8_t delta=0;
        for (size_t i=0;i<sizeof(cortex_slot_t);i++) delta|=a[i]^b[i];
        if (delta || g_active_slot_id!=to) return 0xe0000000U|to;
    }
    return 64;
}
static const cortex_slot_t *select20(unsigned mode,uint32_t s) {
    if (mode==0) return &g_vault_slots[s];
    if (mode==1) {
        if (s!=g_active_slot_id) {
            (void)cortical_page_in_avx(g_active_cortex,&g_vault_slots[s]);
            g_active_slot_id=s;
        }
    } else move20(s);
    return g_active_cortex;
}
static uint16_t ids20[64];
static uint32_t trial20(unsigned mode,unsigned dwell,unsigned start) {
    uint32_t x=0;
    g_pos=0;
    for (unsigned i=0;i<64;i++) {
        unsigned s=(start+7*(i/dwell))&63;
        x=llm_forward_step_on(select20(mode,s),x,1);
        ids20[i]=(uint16_t)x;
    }
    return g_pos;
}
static uint32_t only20(unsigned mode,unsigned n) {
    for (unsigned i=0;i<n;i++) {
        const cortex_slot_t *s=select20(mode,((i+1)*7)&63);
        __asm__ volatile(""::"r"(s):"memory");
    }
    return g_active_slot_id;
}
