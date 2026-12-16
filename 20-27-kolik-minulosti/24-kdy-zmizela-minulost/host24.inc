int main(int argc,char **argv){
    if(argc!=4)return 10;
    rom24=calloc(1,sizeof(*rom24));
    if(!rom24)return 11;
    FILE *a=fopen(argv[1],"rb"),*b=fopen(argv[2],"rb");
    if(!a || !b || fread(&rom24->a,1,sizeof(rom24->a),a)!=sizeof(rom24->a) ||
        fread(&rom24->b,1,sizeof(rom24->b),b)!=sizeof(rom24->b))return 12;
    fclose(a);fclose(b);
    if(crc32_ieee((const uint8_t *)rom24,BYTES24)!=CRC24)return 13;
    unsigned mode=atoi(argv[3]);
    uint8_t buf[1200];
    for(uint32_t i=0;i<262144;i+=6){
        unsigned n=trace24(mode,i,(262144-i<6)?262144-i:6,buf);
        if(n==BAD24 || n>sizeof(buf) || fwrite(buf,1,n,stdout)!=n)return 14;
    }
    /* Every local number can be transferred without a prior history. */
    unsigned wide=mode>>1;
    const uint32_t *p=offset24(wide);
    for(unsigned k=0;k<=18;k++){
        for(unsigned i=0;i<p[k+1]-p[k];i++){
            unsigned stage=(mode&1)?SELF24:k;
            unsigned word=i+((mode&1)?p[k]:0);
            if(place24(wide,stage,word)!=word)return 15;
            for(unsigned j=0;j<62+wide;j++){
                unsigned u=answer24(wide,stage,j==62?rom24->b.lead:EARLY24,
                                    j==62?rom24->b.tail:rom24->a.answer[j][0]);
                if(u!=result24(wide,stage,j) || (k==18?u>=2048:u!=EARLY24))return 16;
            }
        }
    }
    free(rom24);
    return 0;
}
