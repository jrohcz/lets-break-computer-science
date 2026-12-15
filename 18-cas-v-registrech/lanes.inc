/* Instantiated twice, for 4 and 8 time coordinates. 
   A lookup returns one vector. Each lane keeps the scalar summation order. */
typedef float VEC __attribute__((vector_size(WIDTH * sizeof(float))));
static inline void LUT(VEC *t, VEC a, VEC b, VEC c, VEC d, VEC e) {
    t[0]=-a; t[1]=(VEC){0}; t[2]=a;
#define EXTEND(N,X) for(int i=0;i<N;i++){VEC u=t[i]; t[i+2*N]=u+(X);t[i+N]=u;t[i]=u-(X);}
    EXTEND(3,b)
    EXTEND(9,c)
    EXTEND(27,d)
    EXTEND(81,e)
#undef EXTEND
}

__attribute__((noinline))
static void PROJECT(const uint8_t *weights, float *input, int stride, float *output,
                    int outstride, int M, int K, float gamma, int count) {
    VEC tab[4][256] __attribute__((aligned(64)));
    VEC sums[LLM_DFF] __attribute__((aligned(64)));
    for(int r=0;r<M;r++) sums[r]=(VEC){0};
    for(int k=0;k<K;k+=20) {
        VEC a[20];
        for(int j=0;j<20;j++) {
            VEC v={0};
            if (k+j<K) {
                for(int s=0;s<WIDTH;s++) v[s]=input[stride*(s<count?s:0)+k+j];
            }
            a[j]=v*gamma;
        }
        for(int j=0;j<4;j++) LUT(tab[j],a[5*j],a[5*j+1],a[5*j+2],a[5*j+3],a[5*j+4]);
        const uint8_t *p=weights+(k/20)*M*4;
        for(int r=0;r<M;r++,p+=4) {
            sums[r]+=(tab[0][p[0]]+tab[1][p[1]])+(tab[2][p[2]]+tab[3][p[3]]);
        }
    }
    for(int r=0;r<M;r++)
        for(int s=0;s<WIDTH;s++) if(s<count) output[s*outstride+r]=sums[r][s];
}
