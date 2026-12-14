// A stateful service, single logical minute, external ordered commands.
// g++ -O3 -march=native -std=c++20 experiment.cpp -o experiment
#include <algorithm>
#include <array>
#include <bit>
#include <bitset>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <ctime>
#include <random>
#include <string>
#include <vector>

using U=std::uint32_t;
using W=std::uint64_t;
using Byte=std::uint8_t;
using Small=std::uint16_t;
constexpr U N=32768, M=N/64, OPS=65536;
using Initial=std::array<Byte,N>;
struct Edit { Small i; Byte op; Byte ask; }; // op = 2*source + value
static_assert(sizeof(Edit)==4);
constexpr Byte replace(Byte state, U op) {
    U source=op>>1;
    return Byte((state & ~(1u<<source)) | ((op&1u)<<source));
}
constexpr int eligible(Byte s) { return s==7; }
constexpr Small enc(Small x) { return x^(x>>1); }
constexpr Small dec(Small x) {
    x^=x>>1; x^=x>>2; x^=x>>4; x^=x>>8; return x;
}
struct Transition { Byte next; std::int8_t delta; };
constexpr auto make_table() {
    std::array<std::array<Transition,8>,6> t{};
    for (U op=0;op<6;++op) for(U v=0;v<8;++v) {
        Byte u=replace(v,op);
        t[op][v]={u,static_cast<std::int8_t>(eligible(u)-eligible(v))};
    }
    return t;
}
constexpr auto table=make_table();

struct Bits {
    W a[3][M];
    void init(const Initial& values) {
        for(U j=0;j<3;++j) for(U i=0;i<N;++i)
            a[j][i/64]|=W((values[i]>>j)&1)<<(i%64);
    }
    Byte cell(U i) const {
        return Byte(((a[0][i/64]>>(i%64))&1) |
                   (((a[1][i/64]>>(i%64))&1)<<1) |
                   (((a[2][i/64]>>(i%64))&1)<<2));
    }
    void put(Edit x) {
        W& word=a[x.op>>1][x.i/64];
        U shift=x.i%64;
        word=(word & ~(W(1)<<shift)) | (W(x.op&1)<<shift);
    }
    W match(U w) const { return a[0][w]&a[1][w]&a[2][w]; }
    template<U size> U sum(U start) const {
        U total=0;
        for(U j=0;j<size;++j) total+=std::popcount(match(start+j));
        return total;
    }
    U query() const { return sum<M>(0); }
};

template<bool gray> struct Maintained:Bits {
    Small state;
    void init(const Initial& s) {
        Bits::init(s);
        U v=Bits::query();
        state=gray?enc(v):v;
    }
    U query() const { return gray?dec(state):state; }
    void put(Edit x) {
        U shift=x.i%64, word=x.i/64;
        int old=(match(word)>>shift)&1;
        Bits::put(x);
        int now=(match(word)>>shift)&1;
        Small v=static_cast<int>(query())+now-old;
        state=gray?enc(v):v;
    }
};

enum Mode { SCAN, EARLY, TABLE, GRAY };
template<Mode mode> struct Bytes {
    Initial v;
    struct Empty {};
    [[no_unique_address]] std::conditional_t<mode==SCAN,Empty,Small> state;
    void init(const Initial& s) {
        v=s;
        if constexpr(mode!=SCAN) {
            U count=std::count(v.begin(),v.end(),Byte(7));
            state=mode==GRAY ? enc(count) : count;
        }
    }
    Byte cell(U i) const { return v[i]; }
    void put(Edit x) {
        auto& value=v[x.i];
        if constexpr(mode==TABLE) {
            auto t=table[x.op][value];
            value=t.next;
            state+=t.delta;
        } else {
            auto old=value;
            value=replace(old,x.op);
            if constexpr(mode!=SCAN) {
                Small c=int(query())+eligible(value)-eligible(old);
                state=mode==GRAY?enc(c):c;
            }
        }
    }
    U query() const {
        if constexpr(mode==SCAN) {
            U c=0;
            for(Byte b:v)c+=eligible(b);
            return c;
        } else if constexpr(mode==GRAY) return dec(state);
        else return state;
    }
};

// A generated family. Keep a summary per B words and defer reduction until asked.
template<U B> struct Deferred:Bits {
    static_assert(B>0 && M%B==0);
    static constexpr U blocks=M/B, flags=(blocks+63)/64;
    W dirty[flags];
    Small old[blocks], total;
    void init(const Initial& s) {
        Bits::init(s);
        for(U i=0;i<blocks;++i) {
            old[i]=sum<B>(B*i); total+=old[i];
        }
    }
    void put(Edit x) {
        Bits::put(x);
        U i=x.i/(64*B);
        dirty[i/64]|=W(1)<<(i%64);
    }
    U query() {
        for(U j=0;j<flags;++j) {
            W mask=dirty[j];
            while(mask) {
                U i=64*j+std::countr_zero(mask);
                U value=sum<B>(B*i);
                total=static_cast<int>(total)+int(value)-old[i];
                old[i]=value;
                mask&=mask-1;
            }
            dirty[j]=0;
        }
        return total;
    }
};

struct Trace {
    Initial start,finish;
    std::vector<Edit> changes;
    std::vector<Small> answers;
    std::uint64_t signature=14695981039346656037ULL;
    void push(U x){signature=(signature^x)*1099511628211ULL;}
    Trace(U seed,const std::string& kind) {
        std::mt19937 rnd(seed);
        std::bitset<N> inputs[3];
        for(U i=0;i<N;++i) {
            start[i]=rnd()%8;
            push(start[i]);
            for(U s=0;s<3;++s) inputs[s].set(i,(start[i]>>s)&1);
        }
        changes.reserve(OPS);
        U hot=rnd()%(N/64);
        for(U j=0;j<OPS;++j) {
            U i=rnd()%N;
            Byte op=Byte(std::uniform_int_distribution<U>(0,5)(rnd));
            bool ask=(j+1==OPS);
            if(kind=="frequent")ask=true;
            else if(kind=="sparse")ask|=((j+1)%1024==0);
            else if(kind=="cluster") {
                if(j%512==0)hot=rnd()%(N/64);
                i=64*hot+(i%64); ask|=((j+1)%32==0);
            } else if(kind=="shift") {
                // Starts in the regime with a single final read. Abrupt change.
                ask|=(j>=OPS/2);
            } else if(kind!="end")std::abort();
            changes.push_back({Small(i),op,Byte(ask)});
            push(i);push(op);push(ask);
            inputs[op/2].set(i,op%2);
            if(ask) {
                // Independent packed standard-library implementation of the oracle.
                Small count=(inputs[0]&inputs[1]&inputs[2]).count();
                answers.push_back(count);
                push(count);
            }
        }
        for(U i=0;i<N;++i) {
            finish[i]=Byte(inputs[0][i]+2*inputs[1][i]+4*inputs[2][i]);
            push(finish[i]);
        }
    }
};

static W now() {
    timespec t{};
    if(clock_gettime(CLOCK_MONOTONIC_RAW,&t))std::abort();
    return W(t.tv_sec)*1000000000+t.tv_nsec;
}
struct Stats { W setup,elapsed; };
using Runner = Stats(*)(const Trace&,Small*);
template<class Model>
[[gnu::noinline]] Stats run(const Trace& tr,Small* out) {
    W begin=now();
    alignas(64) Model model{};
    model.init(tr.start);
    asm volatile ("" : : "g"(&model) : "memory");
    W ready=now();
    Small* p=out;
    for(Edit x:tr.changes) {
        model.put(x);
        if (x.ask) *p++=model.query();
    }
    asm volatile ("" : : "g"(&model),"g"(out) : "memory");
    W end=now();
    if (p-out!=std::ptrdiff_t(tr.answers.size()) ||
        !std::equal(tr.answers.begin(),tr.answers.end(),out))std::abort();
    for(U i=0;i<N;++i) if(model.cell(i)!=tr.finish[i])std::abort();
    return {ready-begin,end-ready};
}

struct Candidate { const char* name; std::size_t bytes; Runner run; };
template<class Model> Candidate row(const char* label) {return {label,sizeof(Model),run<Model>};}
template<U... I> std::vector<Candidate> family(std::integer_sequence<U,I...>){
    static constexpr const char* label[]={"defer-64","defer-128","defer-256",
        "defer-512","defer-1024","defer-2048","defer-4096","defer-8192","defer-16384","defer-32768"};
    return {row<Bits>("bits-scan"),row<Maintained<false>>("bits-count"),
        row<Maintained<true>>("bits-gray"),row<Bytes<SCAN>>("byte-scan"),
        row<Bytes<EARLY>>("byte-count"),row<Bytes<TABLE>>("byte-table"),
        row<Bytes<GRAY>>("byte-gray"),row<Deferred<(1u<<I)>>(label[I])...};
}
int main(int argc,char** argv) {
    auto candidates=family(std::make_integer_sequence<U,10>{});
    std::string phase=argc>1?argv[1]:"check";
    if(phase!="train" && phase!="test" && phase!="check")return 2;
    bool test=phase=="test";
    std::vector<U> seeds=test?std::vector<U>{1009,1013,1019}:
        phase=="train"?std::vector<U>{101,103,107}:std::vector<U>{7};
    std::vector<std::string> workloads={"end","sparse","cluster","frequent"};
    if(test || phase=="check") workloads.push_back("shift");
    std::vector<Small> output(OPS);
    std::puts("phase,seed,regime,hash,round,position,name,bytes,edits,reads,setup_ns,batch_ns");
    for(U seed:seeds){
        std::mt19937 chooser(seed+11591);
        std::shuffle(workloads.begin(),workloads.end(),chooser);
        for(auto& regime:workloads) {
            Trace tr(seed,regime);
            U rounds=test?11:(phase=="train"?5:1);
            for(U r=0;r<=rounds;++r) {
                std::shuffle(candidates.begin(),candidates.end(),chooser);
                U pos=0;
                for(auto& c:candidates) {
                    std::fill(output.begin(),output.end(),Small(0xffff));
                    Stats z=c.run(tr,output.data());
                    if(r)std::printf("%s,%u,%s,%016llx,%u,%u,%s,%zu,%zu,%zu,%llu,%llu\n",
                        phase.c_str(),seed,regime.c_str(),(unsigned long long)tr.signature,r,pos,
                        c.name,c.bytes,tr.changes.size(),tr.answers.size(),
                        (unsigned long long)z.setup,(unsigned long long)z.elapsed);
                    ++pos;
                }
                std::fflush(stdout);
            }
        }
    }
}
