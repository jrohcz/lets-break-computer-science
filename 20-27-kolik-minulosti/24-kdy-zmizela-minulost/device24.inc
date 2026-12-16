/* Bench control and fixed rule upload. The two tables become read-only
   for the duration of a run. Responses after the 48-byte envelope contain
   only the measured application words and answer IDs from trace24(). */
static unsigned loaded24=0,ready24=0,extra_len24=0;
static uint8_t extra24[1200];
static uint32_t dispatch24(unsigned op,unsigned a,unsigned b,unsigned c,const uint8_t *d,unsigned n){
    uint8_t *blob=(uint8_t *)rom24;
#ifdef SENSOR26
    if(op==91 && n>=2){
        unsigned word=d[0]+((unsigned)d[1]<<8);
        if(word>=1023)return BAD24;
        pocket26=(uint16_t)word;
        return word;
    }
    if(op==92)return event26(a,b,1);
    if(op==93)return event26(0,0,0);
    if(op==90){
        if(!a)return 0x2600080aU;
        if(a<=2)return circuits26[a-1].count;
        return BAD24;
    }
    if(op==89 && a<2 && n>=136){
        unsigned len=gates26(a,d,extra24);
        if(len>sizeof(extra24))return BAD24;
        extra_len24=len;
        return len;
    }
#endif
#ifdef SENSOR25
    if(op==88){
        if(!a)return 0x2500090bU;
        if(a==1)return sizeof(scratch25);
        if(a>=2 && a<5)return circuits25[a-2].count;
        return BAD24;
    }
    if(op==87 && a<3 && n>=72){
        unsigned len=gates25(a,d,extra24);
        if(len>sizeof(extra24))return BAD24;
        extra_len24=len;
        return len;
    }
#endif
    if(op==80){
        switch(a){
            case 0:return 0x24001201U;
            case 1:return BYTES24;
            case 2:return ready24;
            case 3:return loaded24;
            case 4:return held24;
            case 5:return g_arena_ptr-0x04000000ULL;
            case 6:return sizeof(held24);
            case 7:return ready24?CRC24:0U;
            case 8:return g_tsc_mhz;
        }
    }
    if(op==81 && !ready24 && a<=BYTES24 && b<=1024 && b && b<=n && b<=BYTES24-a){
        if(a==loaded24){
            memcpy(blob+a,d,b);
            loaded24+=b;
        }else if(a+b==loaded24){
            for(unsigned j=0;j<b;j++)if(d[j]!=blob[a+j])return BAD24;
        }else return BAD24;
        return loaded24;
    }
    if(op==82 && loaded24==BYTES24){
        uint32_t crc=crc32_ieee(blob,BYTES24);
        if(crc!=CRC24){loaded24=0;ready24=0;return BAD24;}
        ready24=1;
        return crc;
    }
    if(!ready24)return BAD24;
    if(op==83){
        unsigned amount=(a==SELF24)?3:2;
        if(n<amount || b>1 || a>SELF24)return BAD24;
        uint32_t w=d[0]+((uint32_t)d[1]<<8);
        if(amount==3)w+=(uint32_t)d[2]<<16;
        return place24(b,a,w);
    }
    if(op==84)return choose24(b,a,c);
    if(op==85 && b<2)return answer24(b,a,c>>16,c&65535U);
    if(op==86){
        unsigned len=trace24(a,b,c,extra24);
        if(len==BAD24 || len>sizeof(extra24))return BAD24;
        extra_len24=len;
        return len;
    }
    return BAD24;
}
