/* E20. The only scales kept separately are the twelve unrounded originals.
   Precondition: active == reference(active_id). sid is always in [0,63]. */
_Static_assert(sizeof(cortex_slot_t)==2311040,"E17 layout");
static float original20[LLM_NL][2];
static void remember20(void) {
    for (unsigned l=0;l<LLM_NL;l++) {
        original20[l][0]=g_active_cortex->layers[l].gamma_o;
        original20[l][1]=g_active_cortex->layers[l].gamma_dn;
    }
}
static inline uint8_t invert20(uint8_t b) {
    return b<=242U ? (uint8_t)(242U-b) : b;
}
static inline void flip20(uint32_t s) {
    if (!s) return;
    for (unsigned l=0;l<LLM_NL;l++) {
        cortex_layer_t *a=&g_active_cortex->layers[l];
        for (uint32_t i=s*17U;i<sizeof(a->wq);i+=257U) a->wq[i]=invert20(a->wq[i]);
    }
}
__attribute__((noinline)) static void move20(uint32_t next) {
    if (g_active_slot_id==next) return;
    flip20(g_active_slot_id);
    flip20(next);
    float scale=1.f+0.0005f*(float)((int)(next&7U)-4);
    for (unsigned l=0;l<LLM_NL;l++) {
        cortex_layer_t *a=&g_active_cortex->layers[l];
        a->gamma_o=next ? original20[l][0]*scale : original20[l][0];
        a->gamma_dn=next ? original20[l][1]*scale : original20[l][1];
    }
    g_active_slot_id=next;
}
