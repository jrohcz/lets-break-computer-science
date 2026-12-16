static rup_ws_t *ws20;
static uint32_t law20(unsigned negative) {
    rup_ws_t *w=ws20;
    rup_ws_reset(w); w->num_vars=33;
    int32_t row[9]={1};
    if (!rup_add_clause(w,row,1)) return 0xffffffffU;
    for (int base=2;base<=10;base+=8) {
        for (unsigned x=0;x<256;x++) {
            unsigned next=invert20((uint8_t)x);
            if (negative && base==10 && x==242) next=1;
            for (int b=0;b<8;b++) row[b]=((x>>b)&1)?-(base+b):base+b;
            for (int b=0;b<8;b++) {
                row[8]=((next>>b)&1)?base+8+b:-(base+8+b);
                if (!rup_add_clause(w,row,9)) return 0xffffffffU;
            }
        }
    }
    for (int i=0;i<8;i++) {
        int32_t a=2+i,b=18+i,d=26+i;
        rup_c3(w,a,b,-d); rup_c3(w,-a,-b,-d);
        rup_c3(w,-a,b,d); rup_c3(w,a,-b,d);
        row[i]=d;
    }
    if (!rup_add_clause(w,row,8) || w->num_clauses!=4130) return 0xffffffffU;
    w->num_orig_clauses=w->num_clauses;
    rup_verdict_t verdict=check20(w,ruplit20,sizeof(ruplit20)/sizeof(ruplit20[0]));
    return (verdict.status<<24)|verdict.rup_steps;
}
