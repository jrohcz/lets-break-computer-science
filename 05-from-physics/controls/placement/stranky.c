/*
 * cc -O2 -std=c11 -Wall -Wextra -pedantic stranky.c -o stranky
 * ./stranky
 * A "page" here always means a logical, aligned 4 KiB input block.
 * This experiment does not time storage, model a cache, or count page faults.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <limits.h>
#include <string.h>

enum {
    USERS = 32768, MINUTES = 1440, BLOCK = 4096, BITS = 8 * BLOCK,
    TOTAL = USERS * MINUTES, PAGES = TOTAL / BITS,
    TILE_H = 1024, TILE_W = 32
};
_Static_assert(CHAR_BIT == 8 && USERS == BITS && TILE_H*TILE_W == BITS &&
               USERS % TILE_H == 0 && MINUTES % TILE_W == 0, "Invalid sizes");

enum layout { BY_USER, BY_TIME, TILES, RING };
static const char *names[] = {"by_user", "by_time", "tiles", "ring"};
static unsigned char data[TOTAL / 8];

static void check(int ok);

/*
 * 38x38 circular construction. Page p can serve minutes p through p+37
 * modulo 1440. Each user group g visits pages g+38*k for k=0,...,37.
 * The last window overlaps the first by four minutes. That slack allows
 * exact page filling with no duplicate cells. The arithmetic repeats every
 * 45 groups (32768/1440 = 1024/45). See README.md for the recurrence.
 * These optional address tables depend only on the dimensions, not on data.
 */
enum { PERIOD=45, K=38, SHORT=34, OVER=4 };
static uint16_t base[PERIOD][K];
static int move[PERIOD];
static unsigned first(unsigned g) { return g * USERS / MINUTES; }
static int group_size(unsigned g) { return (int)(first(g+1)-first(g)); }

static void init_ring(void) {
    unsigned p = 0;
    for (unsigned j = 0; j < PERIOD; j++) {
        unsigned next = (p+SHORT)%PERIOD;
        int used = 0;
        for (unsigned k = 0; k < K; k++) {
            unsigned g = (p+MINUTES-K*k)%MINUTES;
            used += (k == K-1 ? SHORT : K)*group_size(g);
        }
        int v = move[p] + BITS - used;
        if (next == 0) check(j==PERIOD-1 && v==0);
        move[next] = v;
        p = next;
    }
    for (p = 0; p < PERIOD; p++) {
        check(move[p]>=0 && move[p]<=OVER*group_size(p));
        int offset=0;
        for (unsigned k = 0; k < K; k++) {
            unsigned g = (p+MINUTES-K*k)%MINUTES;
            base[p][k]=(uint16_t)offset;
            offset += (k == K-1 ? SHORT : K)*group_size(g);
            if (k==0) offset -= move[p];
            if (k==K-1) offset += move[g%PERIOD];
        }
        check(offset==BITS);
    }
}

static unsigned ring_address(unsigned u, unsigned m) {
    unsigned g = ((u+1)*MINUTES-1)/USERS;
    unsigned i = u-first(g);
    unsigned d = (m+MINUTES-g)%MINUTES;
    unsigned t = (unsigned)move[g%PERIOD];
    /* Each user contributes up to four initial bits to the last page. */
    unsigned before = t < OVER*i ? t : OVER*i;
    unsigned cut = t-before < OVER ? t-before : OVER;
    if (d<cut) d+=MINUTES;
    unsigned k = d/K;
    unsigned p = (g+K*k)%MINUTES;
    unsigned b = base[p%PERIOD][k];
    b += (k==0) ? d-cut : d%K;
    if (k==0) b += K*i-before;
    else if (k==K-1) b += SHORT*i+before;
    else b += K*i;
    check(b<BITS);
    return p*BITS+b;
}

static unsigned address(enum layout l, unsigned u, unsigned m) {
    if (l == BY_USER) return u * MINUTES + m;
    if (l == BY_TIME) return m * USERS + u;
    if (l == RING) return ring_address(u,m);
    unsigned tile = (u / TILE_H) * (MINUTES / TILE_W) + m / TILE_W;
    return tile * BITS + (u % TILE_H) * TILE_W + m % TILE_W;
}

/* Synthetic bits, not actual user data. */
static unsigned busy(unsigned u, unsigned m) {
    uint32_t v = u * MINUTES + m + 1U;
    v ^= v >> 16;
    v *= UINT32_C(0x7feb352d);
    v ^= v >> 15;
    v *= UINT32_C(0x846ca68b);
    return (v ^ (v >> 16)) & 1;
}

static void check(int ok) {
    if (!ok) {
        fputs("Failed consistency check.\n", stderr);
        exit(EXIT_FAILURE);
    }
}

/* Verify that the layout is bijective, even if a duplicate bit had the same value. */
static void fill(enum layout l) {
    memset(data, 0, sizeof data);
    for (unsigned u = 0; u < USERS; ++u) {
        for (unsigned m = 0; m < MINUTES; ++m) {
            unsigned b = address(l, u, m);
            check(b < TOTAL);
            data[b / 8] |= (1U << (b % 8));
        }
    }
    for (unsigned i = 0; i < sizeof data; ++i) check(data[i] == 255);
    memset(data, 0, sizeof data);
    for (unsigned u = 0; u < USERS; ++u) {
        for (unsigned m = 0; m < MINUTES; ++m) {
            unsigned b = address(l, u, m);
            data[b / 8] |= busy(u,m) << (b % 8);
        }
    }
}

static uint64_t test(enum layout l, int one_user) {
    unsigned queries = one_user ? USERS : MINUTES;
    unsigned length = one_user ? MINUTES : USERS;
    unsigned seen[PAGES] = {0};
    unsigned min = PAGES, max = 0;
    uint64_t total = 0, ones = 0;
    for (unsigned q = 0; q < queries; ++q) {
        unsigned count = 0;
        for (unsigned i = 0; i < length; ++i) {
            unsigned u = one_user ? q : i;
            unsigned m = one_user ? i : q;
            unsigned b = address(l, u, m);
            unsigned value = (data[b/8] >> (b%8)) & 1;
            check(value == busy(u, m));
            ones += value;
            unsigned p = b / BITS;
            if (seen[p] != q+1) {
                ++count;
                seen[p] = q+1;
            }
        }
        min = count < min ? count : min;
        max = count > max ? count : max;
        total += count;
    }
    if (l == RING) check(min==K && max==K);
    printf("%s,%s,%u,%u,%.9f,%u,%llu,%llu\n", names[l],
           one_user ? "one_user" : "one_minute", queries, min,
           (double)total / queries, max, (unsigned long long)total,
           (unsigned long long)ones);
    return total;
}

int main(void) {
    init_ring();
    puts("layout,query,queries,min_pages,mean_pages,max_pages,total_pages,busy_bits");
    for (enum layout l = BY_USER; l <= RING; ++l) {
        fill(l);
        uint64_t rows = test(l, 1);
        uint64_t cols = test(l, 0);
        uint64_t bound = (uint64_t)PAGES * USERS * MINUTES;
        check(rows * cols >= bound);
        if (l == TILES || l == BY_TIME) check(rows * cols == bound);
        if (l == BY_USER) check(rows == USERS + PAGES - 32 && cols == MINUTES*PAGES);
        if (l == BY_TIME) check(rows == USERS*PAGES && cols == MINUTES);
        if (l == TILES) check(rows == USERS*45 && cols == MINUTES*32);
    }
    return 0;
}
