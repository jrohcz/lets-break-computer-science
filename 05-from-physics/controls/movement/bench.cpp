#include "count.hpp"
#include <algorithm>
#include <array>
#include <bit>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <iostream>
#include <numeric>
#include <random>
#include <string>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>
#include <vector>

using U = std::uint32_t;
using Wide = std::uint64_t;
using Tally = std::uint16_t;
constexpr U day = 1440, month = 30*day;
constexpr U samples = 31, queries = month;
static_assert(sizeof(Tally) == 2 && people <= UINT16_MAX);

void check(bool valid) {
    if (!valid) { std::fputs("mismatch\n", stderr); std::abort(); }
}
void die(const char* msg) { std::perror(msg); std::exit(1); }
Wide clock_ns() {
    timespec t;
    if (clock_gettime(CLOCK_MONOTONIC_RAW, &t)) die("clock_gettime");
    return static_cast<Wide>(t.tv_sec)*1000000000+t.tv_nsec;
}
U artificial(U user, U minute) {
    // Match stranky.c for the first 1,440 minutes, then vary the day.
    U v = user * day + minute % day + 1U + (minute/day) * U(people*day);
    v ^= v >> 16;
    v *= 0x7feb352dU;
    v ^= v >> 15;
    v *= 0x846ca68bU;
    return (v ^ (v >> 16)) & 1;
}

struct Store {
    int fd;
    Page* pages;
    std::vector<Tally> free_n;
    alignas(64) Page scratch{};
    explicit Store(U count) : free_n(count) {
        fd=memfd_create("calendar-data", MFD_CLOEXEC);
        if(fd<0) die("memfd_create");
        std::size_t size = sizeof(Page)*count;
        if(ftruncate(fd,size)) die("ftruncate");
        void *buf=mmap(nullptr,size,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
        if(buf==MAP_FAILED) die("mmap");
        pages=::new(buf) Page[count];
        for(U m=0;m<count;m++) {
            Page& page = pages[m];
            U free_count=0;
            for (U j=0;j<words;++j) {
                Word w=0;
                for(U k=0;k<64;++k) {
                    U bit=artificial(j*64+k,m);
                    w|=Word(bit)<<k;
                    free_count+=1-bit;
                }
                page.busy[j]=w;
            }
            free_n[m]=static_cast<Tally>(free_count);
        }
    }
    Store(const Store&)=delete;
    ~Store(){munmap(pages,free_n.size()*sizeof(Page)); close(fd);}
};

enum Way {DIRECT, RANGE, VIEWS, COPY, PREAD, COUNT, WAYS};
const char* methods[WAYS]={"direct","range","views","copy","pread","count"};
template<Way way> inline Count ask(Store& s,U m) {
    if constexpr(way==DIRECT) return direct(s.pages[m]);
    if constexpr(way==RANGE) return range_loop(s.pages[m]);
    if constexpr(way==VIEWS) return views(s.pages[m]);
    if constexpr(way==COPY) return copied(s.pages[m],s.scratch);
    if constexpr(way==PREAD) {
        auto n=pread(s.fd,&s.scratch,sizeof(Page),off_t(m)*sizeof(Page));
        if(n!=ssize_t(sizeof(Page))) die("short pread");
        return direct(s.scratch);
    }
    if constexpr(way==COUNT) return s.free_n[m];
}
void validate(Store& s) {
    for(U m=0;m<s.free_n.size();++m) {
        U ref=s.free_n[m];
        check(ask<DIRECT>(s,m)==ref && ask<RANGE>(s,m)==ref && ask<VIEWS>(s,m)==ref);
        check(ask<COPY>(s,m)==ref && !memcmp(&s.pages[m],&s.scratch,sizeof(Page)));
        check(ask<PREAD>(s,m)==ref && !memcmp(&s.pages[m],&s.scratch,sizeof(Page)));
    }
    Wide occupied=day*people-std::accumulate(s.free_n.begin(),s.free_n.begin()+day,Wide{0});
    check(occupied==23592459);
    Page edge{};
    for(auto val : {Word(0),Word(-1),Word(0xAAAAAAAAAAAAAAAAULL)}) {
        for(auto& x:edge.busy)x=val;
        auto ref = val==0 ? people : val==Word(-1) ? 0U : people/2;
        check(ref==direct(edge) && ref==views(edge) && ref==range_loop(edge));
    }
}
template<Way way> [[gnu::noinline]] Wide read_batch(Store& s,const std::vector<U>& order) {
    Wide sum=0;
    for(U m:order) sum+=ask<way>(s,m);
    return sum;
}
void reads(Store& s,U n,std::mt19937& rng) {
    std::vector<U> order(queries);
    for(U j=0;j<queries;j++) order[j]=n==1 ? 711 : j%n;
    std::array<Way,WAYS> ways{DIRECT,RANGE,VIEWS,COPY,PREAD,COUNT};
    auto dispatch=std::array{read_batch<DIRECT>,read_batch<RANGE>,read_batch<VIEWS>,
                             read_batch<COPY>,read_batch<PREAD>,read_batch<COUNT>};
    Wide ref=read_batch<COUNT>(s,order);
    for(U r=0;r<=samples;r++) {
        std::shuffle(ways.begin(),ways.end(),rng);
        std::shuffle(order.begin(),order.end(),rng);
        for(Way way:ways) {
            Wide t=clock_ns();
            Wide result=dispatch[way](s,order);
            Wide elapsed=clock_ns()-t;
            check(ref==result);
            if(r) std::printf("read,%u,0,%u,%s,%u,%llu,%llu\n",n,r,methods[way],queries,
                             (unsigned long long)elapsed,(unsigned long long)result);
        }
    }
}

struct Change { U m, person, busy, query; };
template<bool indexed> inline void update(Page* data,Tally* sums,const Change& c) {
    Word& word=data[c.m].busy[c.person/64];
    U shift=c.person%64;
    if constexpr(indexed) {
        int old=static_cast<int>((word>>shift)&1U);
        sums[c.m]=static_cast<Tally>(int(sums[c.m])+old-int(c.busy));
    }
    word=(word & ~(Word(1)<<shift))|(Word(c.busy)<<shift);
}

// Each operation writes one bit. Every 'period' writes, ask about one
// independently chosen minute after the write. A zero period disables reads.
template<bool indexed> [[gnu::noinline]]
Wide edit_batch(Page* data,Tally* sums,const std::vector<Change>& changes,U period) {
    Wide result=0;
    U left=period;
    for(auto& c:changes) {
        update<indexed>(data,sums,c);
        if(period && --left==0) {
            if constexpr(indexed) result+=sums[c.query];
            else result+=direct(data[c.query]);
            left=period;
        }
    }
    return result;
}
void edits(Store& s,std::mt19937& rng) {
    constexpr U nops=120000;
    std::vector<Page> work(day);
    std::vector<Tally> sums(day);
    std::vector<Change> changes(nops);
    std::uniform_int_distribution<U> minute(0,day-1),person(0,people-1),binary(0,1);
    auto reset=[&](){
        std::copy_n(s.pages,day,work.begin());
        std::copy_n(s.free_n.begin(),day,sums.begin());
    };
    for(U period:{0U,100U,10U,1U}) {
        for(U r=0;r<=samples;r++) {
            for(auto& c:changes)c={minute(rng),person(rng),binary(rng),minute(rng)};
            Wide totals[2]={},elapsed[2]={};
            auto first=rng()&1;
            for(U w=0;w<2;++w) {
                U index=(w+first)%2;
                reset();
                Wide start=clock_ns();
                if(index) totals[1]=edit_batch<true>(work.data(),sums.data(),changes,period);
                else totals[0]=edit_batch<false>(work.data(),sums.data(),changes,period);
                elapsed[index]=clock_ns()-start;
                if(index) {
                    for(U m=0;m<day;m++) check(sums[m]==direct(work[m]));
                }
            }
            check(totals[0]==totals[1]);
            if(r) for(U index=0;index<2;index++)
                std::printf("edit,%u,%u,%u,%s,%u,%llu,%llu\n",day,period,r,index?"count":"direct",
                            nops,(unsigned long long)elapsed[index],(unsigned long long)totals[index]);
        }
    }
}
int main(int argc, char** argv) {
    std::mt19937 rng(argc > 1 ? static_cast<U>(std::stoul(argv[1])) : 1149U);
    Store s(month);
    validate(s);
    std::puts("kind,pages,read_period,round,method,operations,ns,checksum");
    for(U n:{1U,day,month})reads(s,n,rng);
    edits(s,rng);
}
