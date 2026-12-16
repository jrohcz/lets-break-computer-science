/* Clang vectors mirror the explicit AVX1 reduction order in 15C.
   Only the math is used on the host. No hardware ports or ring-0 code. */
#include <stdint.h>
#include <stddef.h>
#include <time.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include <math.h>
#define HOST18 1
typedef float __m128 __attribute__((vector_size(16)));
typedef float __m256 __attribute__((vector_size(32)));
static inline __m256 _mm256_loadu_ps(const float *p){ __m256 r;memcpy(&r,p,32);return r; }
static inline void _mm256_storeu_ps(float *p,__m256 r){ memcpy(p,&r,32); }
static inline __m256 _mm256_set1_ps(float a){ return (__m256){a,a,a,a,a,a,a,a}; }
#define _mm256_setzero_ps() ((__m256){0})
#define _mm256_add_ps(a,b) ((a)+(b))
#define _mm256_sub_ps(a,b) ((a)-(b))
#define _mm256_mul_ps(a,b) ((a)*(b))
#define _mm_add_ps(a,b) ((a)+(b))
#define _mm256_extractf128_ps(a,n) __builtin_shufflevector(a,a,4,5,6,7)
#define _mm256_castps256_ps128(a) __builtin_shufflevector(a,a,0,1,2,3)
#define _mm_movehl_ps(a,b) __builtin_shufflevector(b,a,2,3,6,7)
#define _mm_shuffle_ps(a,b,n) __builtin_shufflevector(a,b,1,0,4,4)
static inline __m128 _mm_add_ss(__m128 a,__m128 b){ a[0]+=b[0];return a; }
#define _mm_cvtss_f32(a) ((a)[0])
static inline float hw_sqrtf(float x){return sqrtf(x);}
static inline uint64_t host_ticks(void) {
    struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
    return 1000000000ULL*t.tv_sec+t.tv_nsec;
}
static void *arena_alloc(uint64_t bytes,uint64_t align) {
    void *p=NULL;if(posix_memalign(&p,align,bytes))abort();return p;
}
#define puts_raw(x) ((void)0)
#define put_hex(x,n) ((void)0)
#define put_dec(n) ((void)0)
