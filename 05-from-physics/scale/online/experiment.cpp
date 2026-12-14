#include "stream.hpp"
#include <sys/mman.h>
#include <unistd.h>
#include <fstream>
#include <sstream>
#include <string>

namespace online {
struct Harness {
    V initial;
    std::unique_ptr<B,decltype(&std::free)> data;
    Seq output;
    std::unique_ptr<Scratch> scratch;
    explicit Harness():initial(max_n),data(static_cast<B*>(std::aligned_alloc(4096,max_n)),std::free),
                       output(1u<<21),scratch(new Scratch) {
        assert(data && sysconf(_SC_PAGESIZE)==4096);
        assert(madvise(data.get(),max_n,MADV_NOHUGEPAGE)==0);
        std::fill_n(scratch->slots,1u<<18,~0u);
        std::fill_n(scratch->hot,active,255);
    }
    void reset(U seed) {
        std::mt19937 g(seed^0xfba73247u);
        for(B& x:initial)x=g()&7;
    }
    template<bool Account>
    W run(Method k,const Job& j,Meter& stat) {
        std::fill_n(output.begin(),j.n,~0u);
        std::memcpy(data.get(),initial.data(),max_n);
        W start=now();
        U end=dispatch<Account>(k,data.get(),j.start,j.input.data(),j.n,output.data(),
                                *scratch,j.supplied.data(),stat);
        W stop=now();
        assert(stop>start && end==j.finish);
        assert(std::equal(j.answers.begin(),j.answers.end(),output.begin()));
        assert(std::memcmp(j.reference.data(),data.get(),max_n)==0);
        return stop-start;
    }
    void mapping() {
        // Only the guest page-size facts for our own allocation.
        std::ifstream f("/proc/self/smaps");
        std::string line;
        std::uintptr_t a=reinterpret_cast<std::uintptr_t>(data.get()),lo=0,hi=0;
        bool found=false,small=false,normal=false;
        while(std::getline(f,line)) {
            std::istringstream parser(line);
            if(line.starts_with("KernelPageSize:") || line.starts_with("AnonHugePages:")) {
                if(!found)continue;
                std::string key,unit;
                U amount;
                parser>>key>>amount>>unit;
                assert(unit=="kB");
                if(key=="KernelPageSize:")small=amount==4;
                if(key=="AnonHugePages:")normal=amount==0;
            } else {
                char dash;
                if(parser>>std::hex>>lo>>dash>>hi && dash=='-') {
                    if(found)break;
                    found=lo<=a && a+max_n<=hi;
                }
            }
        }
        assert(found && small && normal);
        std::fprintf(stderr,"canonical array: KernelPageSize 4 KiB, AnonHugePages 0 KiB\n");
    }
};

void validate(const Job& j,const std::array<Meter,METHODS>& all) {
    for(Method k:{TAG16,TAG18}) {
        auto& m=all[k];
        assert(m.hits+m.tagloads==j.n && m.tagloads==m.tagwrites);
    }
    for(Method k:{LEARN,TOLD}) {
        auto& m=all[k];
        assert(m.imports==m.exports && m.imports<=m.accepted && m.accepted<=m.samples);
        assert(m.hits<=j.n);
        if(k==TOLD && j.n>=epoch) {
            if(j.process==ADJACENT_IDS || j.process>=RANDOM_IDS)assert(!m.imports);
            if(j.process==COLUMNS || j.process==LINEAR || j.process==EXCEPTIONS)assert(m.imports==1);
        }
    }
}

std::array<Meter,METHODS> control(Harness& h,const Job& j) {
    std::array<Meter,METHODS> data{};
    for(U k=0;k<METHODS;++k)h.run<true>(Method(k),j,data[k]);
    validate(j,data);
    return data;
}

void cases(Harness& h) {
    constexpr U seed=911;
    h.reset(seed);
    for(U i=0;i<PROCESSES;++i) {
        Job j(Process(i),epoch*3+257,seed,h.initial);
        auto m=control(h,j);
        if(i==COLUMNS || i==LINEAR)assert(m[LEARN].imports==1 && m[LEARN].hits==j.n-sample);
        if(i==SWITCH)assert(m[LEARN].imports==2 && m[LEARN].exports==2);
        if(i==FULL || i==RANDOM_IDS || i==ADJACENT_IDS)assert(!m[LEARN].imports);
        Meter ignored;
        for(U k=0;k<METHODS;++k)h.run<false>(Method(k),j,ignored);
    }
    // A group with the same pivots as another but a different affine offset,
    // a rank-zero sample, then the original group again. Force writes to
    // both the active byte and another ID sharing its pivot bits.
    Source a(LINEAR,313);
    Job j(LINEAR,4*epoch+37,seed,h.initial);
    for(U i=0;i<j.n;++i) {
        U phase=i/epoch,slot=(i%epoch)%active;
        U key=a.keys[(slot*scrambled)&(active-1)];
        if(phase==1 || phase==3)key^=1;
        if(phase==2 && i%epoch<sample)key=mask;
        if(i%epoch==sample || i%epoch==epoch-1)key^=1;
        j.input[i]=key|((i%6)<<27);
    }
    j.rebuild(h.initial);
    // Told is deliberately given an unrelated but valid model here.
    auto m=control(h,j);
    assert(m[LEARN].imports==3 && m[LEARN].exports==3);
    for(U len:{1u,32u,255u,256u,257u}) {
        j.n=len;
        j.input.resize(len);
        j.answers.resize(len);
        for(U i=0;i<len;++i)j.input[i]=(i&1?mask:0u)|((i%6)<<27);
        j.rebuild(h.initial);
        control(h,j);
    }
    h.mapping();
    std::puts("PASS seven processes, partial periods, subspace shifts, repeated and aliasing keys, wrong hints and sample boundaries");
}

void timing(Harness& h) {
    std::puts("seed,process,ops,round,slot,method,hash,initial,final,ids,chunks64,regions4096,samples,accepted,imports,exports,hits,tagloads,tagwrites,elapsed_ns");
    for(U seed:{1061u,1063u,1069u}) {
        h.reset(seed);
        std::mt19937 rng(seed^0x7ec5b9adu);
        std::vector<std::pair<Process,U>> order;
        for(U i=0;i<PROCESSES;++i)for(U n:{1u<<15,1u<<19,1u<<21})
            order.emplace_back(Process(i),n);
        std::shuffle(order.begin(),order.end(),rng);
        for(auto [k,n]:order) {
            Job j(k,n,seed,h.initial);
            auto info=control(h,j); // logical costs, untimed
            std::array<Method,METHODS> choices;
            Meter ignored;
            for(U i=0;i<METHODS;++i) {
                choices[i]=Method(i);
                h.run<false>(Method(i),j,ignored); // discarded
            }
            for(U r=1;r<=9;++r) {
                std::shuffle(choices.begin(),choices.end(),rng);
                U slot=0;
                for(Method x:choices) {
                    W delta=h.run<false>(x,j,ignored);
                    auto m=info[x];
                    std::printf("%u,%s,%u,%u,%u,%s,%016llx,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%llu\n",
                                seed,processes[k],n,r,++slot,methods[x],(unsigned long long)j.digest,j.start,
                                j.finish,j.distinct,j.chunks,j.pages,m.samples,m.accepted,m.imports,m.exports,
                                m.hits,m.tagloads,m.tagwrites,(unsigned long long)delta);
                }
                std::fflush(stdout);
            }
            std::fprintf(stderr,"verified %u %s %u\n",seed,processes[k],n);
        }
        h.mapping();
    }
}
} // namespace online

int main(int argc,char** argv) {
    online::Harness h;
    if(argc==2 && std::string_view(argv[1])=="check")online::cases(h);
    else if(argc==1)online::timing(h);
    else return 1;
}
