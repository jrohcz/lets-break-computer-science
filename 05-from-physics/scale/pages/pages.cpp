// Use the same one-byte transition table, trace generator and timer.
#include "scale_types.hpp"
#include <fstream>
#include <immintrin.h>
#include <set>
#include <string>
#include <sys/mman.h>
#include <unistd.h>

constexpr U extent=1u<<27, sets=4;
constexpr std::array<U,sets> masks={
    0xfffu | (7u<<24), 0x03fu | (511u<<18), 0xfc0u | (511u<<18), 32767u<<12
};

inline U place(U x,U mask) {
    U pos=_pdep_u32(x,mask);
    return pos^(((pos>>12)*0x9e3779b1u)>>20);
}

__attribute__((noipa)) U placed(B* __restrict__ data, U total, U mask,
                                const U* __restrict__ moves,U len,U* __restrict__ out) {
    for(U t=0;t<len;t++) {
        U x=moves[t];
        B& cell=data[place(x,mask)];
        Step step=one[x>>27][cell];
        cell=step.state;
        total+=step.delta;
        out[t]=total;
    }
    return total;
}

struct Map {
    U mask,chunks,areas;
    Seq offsets;
    std::set<U> pages;
    explicit Map(U j):mask(masks[j]),offsets(active) {
        assert(std::popcount(mask)==15);
        std::set<U> addresses,lines;
        for(U i=0;i<active;i++) {
            // Derive positions separately without PDEP.
            U region=0,local=0;
            switch(j) {
              case 0: region=(i>>12)<<12;local=i%4096; break;
              case 1: region=(i>>6)<<6;local=i%64; break;
              case 2: region=(i>>6)<<6;local=(i%64)*64; break;
              case 3: region=i;break;
            }
            U h=U(W(region)*2654435761ull);
            U addr=region*4096 + (local^(h>>20));
            assert(addr==place(i,mask) && addr<extent);
            offsets[i]=addr;
            addresses.insert(addr);
            lines.insert(addr/64);
            pages.insert(addr/4096);
        }
        chunks=lines.size();areas=pages.size();
        constexpr std::array<U,sets> c={512,512,32768,32768}, p={8,512,512,32768};
        assert(addresses.size()==active && chunks==c[j] && areas==p[j]);
    }
};

void mapping(B* mem) {
    std::ifstream f("/proc/self/smaps");
    bool found=false,sizes=false,huge=false;
    for(std::string line;std::getline(f,line);) {
        unsigned long a,b;
        if(std::sscanf(line.c_str(),"%lx-%lx",&a,&b)==2) {
            if(found)break;
            auto p=reinterpret_cast<unsigned long>(mem);
            if(a<=p && p+extent<=b)found=true;
        }
        if(!found)continue;
        if(line.starts_with("KernelPageSize:") || line.starts_with("MMUPageSize:") ||
           line.starts_with("AnonHugePages:") || line.starts_with("THPeligible:"))
            std::fprintf(stderr,"%s\n",line.c_str());
        unsigned long kb;
        if(std::sscanf(line.c_str(),"KernelPageSize: %lu kB",&kb)==1) sizes=kb==4;
        if(std::sscanf(line.c_str(),"AnonHugePages: %lu kB",&kb)==1) huge=kb==0;
    }
    assert(found && sizes && huge);
}

int main(int argc,char** argv) {
    bool check=(argc==2 && std::string_view(argv[1])=="check");
    if(argc>1 && !check)return 1;
    assert(sysconf(_SC_PAGESIZE)==4096);
    auto buf=static_cast<B*>(mmap(nullptr,extent,PROT_READ|PROT_WRITE,
                                  MAP_PRIVATE|MAP_ANONYMOUS,-1,0));
    assert(buf!=MAP_FAILED);
    assert(madvise(buf,extent,MADV_NOHUGEPAGE)==0);
    std::memset(buf,0x55,extent);
    mapping(buf);
    std::array<Map,sets> maps={Map(0),Map(1),Map(2),Map(3)};
    assert(maps[1].pages==maps[2].pages);
    if(!check)std::puts("seed,round,slot,layout,chunks64,regions4096,ops,stream,final,elapsed_ns");
    for(U seed:{1039u,1049u,1051u}) {
        U len=check?65536:1u<<20;
        V raw(active);
        std::mt19937 rng(seed ^ 0x81311909u);
        for(B& x:raw)x=rng()&7u;
        U start=std::count(raw.begin(),raw.end(),B(7));
        Trace tr(raw,seed,active,len);
        V seen(active,0);
        for(U x:tr.edits) seen[x&(active-1)]=1;
        if(!check)assert(std::all_of(seen.begin(),seen.end(),[](B x){return x;}));
        Seq out(len);
        std::array<U,sets> order={0,1,2,3};
        std::mt19937 schedule(seed ^ 0x5bb781f7u);
        for(U rep=0;rep<=(check?0u:21u);rep++) {
            std::shuffle(order.begin(),order.end(),schedule);
            U slot=0;
            for (U j:order) {
                const Map& m=maps[j];
                std::fill(out.begin(),out.end(),~U(0));
                for(U i=0;i<active;i++) buf[m.offsets[i]]=raw[i];
                W a=now();
                U end=placed(buf,start,m.mask,tr.edits.data(),len,out.data());
                W b=now();
                assert(out==tr.answers && end==out.back());
                for(U i=0;i<active;i++)assert(buf[m.offsets[i]]==tr.final[i]);
                if(rep)std::printf("%u,%u,%u,%c,%u,%u,%u,%016llx,%u,%llu\n",
                       seed,rep,++slot,'A'+j,m.chunks,m.areas,len,
                       (unsigned long long)tr.hash,end,(unsigned long long)(b-a));
            }
        }
        std::fflush(stdout);
    }
    mapping(buf);
    assert(munmap(buf,extent)==0);
    std::fprintf(stderr,"PASS maps, permuted final records and every output\n");
    return 0;
}
