// Controlled change of data footprint and permutation of record addresses.
#include <algorithm>
#include <array>
#include <atomic>
#include <bit>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <ctime>
#include <memory>
#include <numeric>
#include <random>
#include <string_view>
#include <vector>

using B = std::uint8_t;
using V = std::vector<B>;
using U = std::uint32_t;
using W = std::uint64_t;
using Seq = std::vector<U>;
constexpr U active=1u<<15, ops=1u<<19, max_n=1u<<27, scrambled=0x9e3779b1u;
static_assert(std::endian::native == std::endian::little);
static_assert((scrambled&1u)==1);
#ifdef NDEBUG
#error Assertions required for this benchmark
#endif

struct Step { B state; std::int8_t delta; };
template<U density> constexpr auto generate() {
    constexpr U variants=1u<<(3*density);
    std::array<std::array<Step,variants>,6*density> table{};
    for (U j=0;j<density;j++)
        for (U op=0;op<6;op++)
            for (U x=0;x<variants;x++) {
                U mask=1u<<(3*j+(op>>1));
                U next=(x&~mask)|((op&1u)*mask);
                U group=7u<<(3*j);
                int delta=int((next&group)==group)-int((x&group)==group);
                table[6*j+op][x]={B(next),std::int8_t(delta)};
            }
    return table;
}
constexpr auto one=generate<1>();
constexpr auto pair=generate<2>();
static_assert(sizeof(one)==96 && sizeof(pair)==1536);

enum Layout : U { BYTE, PAIR, DENSE, WORD, TYPES };
enum Pattern : U { UNIFORM, ADJACENT, SCATTERED, PATTERNS };
constexpr std::array names={"byte","pair","dense","word"};
constexpr std::array modes={"uniform","adjacent","scattered"};

template<Layout k> struct Unit {
    using Word = std::conditional_t<k==WORD,W,std::uint16_t>;
    static constexpr U pos(U i) {
        if constexpr(k==BYTE) return i;
        if constexpr(k==PAIR) return i>>1;
        if constexpr(k==DENSE) return (3*i)>>3;
        return (i/21)*8;
    }
    static constexpr U width=(k==DENSE?2:k==WORD?8:1);
    static int apply(B* buf,U i,U op) {
        B* cell=buf+pos(i);
        if constexpr(k==PAIR || k==BYTE) {
            Step step=k==PAIR ? pair[6*(i&1)+op][*cell] : one[op][*cell];
            *cell=step.state;
            return step.delta;
        } else {
            Word w;
            std::memcpy(&w,cell,sizeof w);
            U shift=k==WORD ? 3*(i%21) : (3*i)&7;
            U old=(w>>shift)&7;
            Step step=one[op][old];
            w ^= Word(old^step.state)<<shift;
            std::memcpy(cell,&w,sizeof w);
            return step.delta;
        }
    }
};

// One specialization per storage layout. The address multiplier is a
// runtime parameter in each of the four kernels, including identity maps.
template<Layout k>
__attribute__((noipa)) U service(B* __restrict__ data, U total, U mask, U mult,
                                const U* __restrict__ edits, U length, U* __restrict__ out) {
    auto buf=std::assume_aligned<64>(data);
    for(U t=0;t<length;t++) {
        U x=edits[t];
        U i=(x*mult)&mask;
        int change=Unit<k>::apply(buf,i,x>>27);
        total+=change;
        out[t]=total;
    }
    return total;
}

W now() {
    timespec ts{};
    std::atomic_signal_fence(std::memory_order_seq_cst);
    assert(clock_gettime(CLOCK_MONOTONIC_RAW,&ts)==0);
    std::atomic_signal_fence(std::memory_order_seq_cst);
    return W(ts.tv_sec)*1000000000+ts.tv_nsec;
}

struct Images {
    std::array<V,TYPES> image;
    U total;
    // Independent encoder, with no transition lookup and separate
    // packing logic. Multiplication by the inverse obtains source indices.
    Images(const V& raw,U mult) {
        const U n=raw.size();
        U inv=1;
        for(int i=0;i<5;i++)inv*=2-mult*inv;
        assert(inv*mult==1 && std::has_single_bit(n));
        V& b=image[BYTE];
        b.resize(n);
        for(U j=0;j<n;j++) b[j]=raw[(j*inv)&(n-1)];
        total=std::count(b.begin(),b.end(),B(7));
        image[PAIR].resize(n/2);
        for(U j=0;j<n/2;j++) image[PAIR][j]=B(b[2*j]+8*b[2*j+1]);
        image[DENSE].resize(3*n/8+1,0); // last byte is an initialized guard
        for(U j=0;j<n;j+=8) {
            U word=0;
            for(U r=0;r<8;r++) word+=U(b[j+r])<<(3*r);
            auto dst=&image[DENSE][(j/8)*3];
            dst[0]=B(word);dst[1]=B(word>>8);dst[2]=B(word>>16);
        }
        image[WORD].resize(((n+20)/21)*8,0);
        for(U j=0;j<n;j+=21) {
            W word=0;
            for(U r=0;r<21 && j+r<n;r++) word+=W(b[j+r])<<(3*r);
            std::memcpy(&image[WORD][(j/21)*8],&word,8);
        }
    }
};

struct Trace {
    Seq edits,answers;
    W hash=14695981039346656037ull;
    V final;
    Trace(const V& raw,U seed,U bound,U length):edits(length),answers(length),final(raw) {
        std::mt19937 rng(seed ^ 0xb36517cdU);
        U total=std::count(raw.begin(),raw.end(),B(7));
        for (U t=0;t<length;t++) {
            U index=rng()&(bound-1);
            U field=std::uniform_int_distribution<U>(0,2)(rng);
            U value=rng()&1u;
            U op=field*2+value;
            edits[t]=index|(op<<27);
            // Logical, independent of all layouts and address maps.
            B& x=final[index];
            if (x==7) --total;
            if (value) x|=B(1u<<field);
            else x&=B(~(1u<<field));
            if (x==7) ++total;
            answers[t]=total;
            hash=(hash^edits[t])*1099511628211ull;
            hash=(hash^total)*1099511628211ull;
        }
        assert(total==std::count(final.begin(),final.end(),B(7)));
    }
};

struct Job {
    Layout layout;
    Pattern mode;
    const Trace& trace;
    const Images& src;
    const Images& dst;
    U mult;
    U touched=0;
    template<Layout k> U coverage() const {
        std::vector<B> chunks((src.image[k].size()+63)/64,0);
        for(U x:trace.edits) {
            U i=(x*mult)&(U(src.image[BYTE].size())-1);
            U pos=Unit<k>::pos(i);
            assert(pos+Unit<k>::width<=src.image[k].size());
            chunks[pos/64]=1;
            chunks[(pos+Unit<k>::width-1)/64]=1;
        }
        return std::count(chunks.begin(),chunks.end(),B(1));
    }
    U coverage() const {
        switch(layout) {
            case BYTE:return coverage<BYTE>();
            case PAIR:return coverage<PAIR>();
            case DENSE:return coverage<DENSE>();
            case WORD:return coverage<WORD>();
            default: std::abort();
        }
    }
    W run(B* data,Seq& out) const {
        auto& start=src.image[layout];
        auto& finish=dst.image[layout];
        assert(start.size()==finish.size() && out.size()==trace.edits.size());
        std::fill(out.begin(),out.end(),~U(0));
        std::memcpy(data,start.data(),start.size());
        constexpr std::array kernels={service<BYTE>,service<PAIR>,service<DENSE>,service<WORD>};
        auto kernel=kernels[layout];
        U mask=src.image[BYTE].size()-1;
        W a=now();
        U total=kernel(data,src.total,mask,mult,trace.edits.data(),out.size(),out.data());
        W b=now();
        assert(total==dst.total && out==trace.answers);
        assert(!std::memcmp(data,finish.data(),finish.size()));
        return b-a;
    }
};

void series(U n,U seed,bool small) {
    U length=small?32768:ops;
    V raw(n);
    std::mt19937 rng(seed ^ n);
    for(B& x:raw) x=B(rng()&7u);
    Trace full(raw,seed,n,length), hot(raw,seed,std::min(n,active),length);
    Images start(raw,1), sparse(raw,scrambled);
    Images full_end(full.final,1), hot_end(hot.final,1), sparse_end(hot.final,scrambled);
    assert(start.total==sparse.total && hot_end.total==sparse_end.total);
    Seq out(length);
    std::vector<Job> jobs;
    for(Layout k:{BYTE,PAIR,DENSE,WORD}) {
        jobs.push_back({k,UNIFORM,full,start,full_end,1});
        jobs.push_back({k,ADJACENT,hot,start,hot_end,1});
        jobs.push_back({k,SCATTERED,hot,sparse,sparse_end,scrambled});
    }
    std::array<U,U(TYPES)*U(PATTERNS)> order;
    std::iota(order.begin(),order.end(),0);
    auto data=std::unique_ptr<B,decltype(&std::free)>(
        static_cast<B*>(std::aligned_alloc(64,((n+63u)/64)*64)),std::free);
    assert(data);
    for(Job& j:jobs) {
        assert(j.src.image[j.layout].size()<=n);
        j.touched=j.coverage();
        j.run(data.get(),out);
    }
    if(small)return;
    std::mt19937 ordering(seed ^ n ^ 0xfedcb389U);
    for(U round=1;round<=9;round++) {
        std::shuffle(order.begin(),order.end(),ordering);
        U slot=0;
        for(U ix:order) {
            const Job& j=jobs[ix];
            W elapsed=j.run(data.get(),out);
            std::printf("%u,%u,%u,%u,%s,%s,%zu,%u,%u,%016llx,%u,%llu\n",
                        n,seed,round,++slot,modes[j.mode],names[j.layout],
                        j.src.image[j.layout].size()+sizeof(U),j.touched,
                        length,(unsigned long long)j.trace.hash,j.dst.total,
                        (unsigned long long)elapsed);
        }
        std::fflush(stdout);
    }
}

int main(int argc,char** argv) {
    if(argc==2 && std::string_view(argv[1])=="check") {
        for(U n:{8u,16u,32u,64u,128u,1024u,32768u,65536u})
            series(n,919,true);
        std::puts("PASS eight sizes, 12 cases each, 32768 commands, all answers and final images");
        return 0;
    }
    if(argc!=1) return 1;
    std::puts("n,seed,round,slot,mode,layout,state_bytes,chunks64,ops,stream,final,elapsed_ns");
    std::array<U,5> powers={15,19,23,26,27};
    for(U seed:{1021u,1031u,1033u}) {
        std::mt19937 schedule(seed ^ 0xd947bd8c);
        std::shuffle(powers.begin(),powers.end(),schedule);
        for(U log:powers)series(1u<<log,seed,false);
    }
}
