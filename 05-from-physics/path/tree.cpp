#include "codec.hpp"

namespace hierarchy {
template<U B,U S,U Q>
void run(const Trace& tr,const Initial& original) {
    Codec<B,S,Q> c;
    std::cout<<"radix="<<B<<" mutable="<<S<<" query="<<Q<<" edit="<<c.path+Q
             <<" header_labels="<<c.labels<<" simulator_store_bytes="<<sizeof(typename Codec<B,S,Q>::State)
             <<" fixed_count_and_prefix_bytes="<<c.table_bytes<<'\n';
    for(Byte v:{Byte(0),Byte(7)}) {
        Initial raw{};
        raw.fill(v);
        auto state=c.build(raw);
        for(U i:{0u,1u,N/2-1,N/2,N-1})for(U j=0;j<3;++j) {
            Edit e{Small(i),Byte(j*2+(1-(v&1))),1};
            auto backup=state;
            auto w=c.put(state,e);
            assert(w.changes>0);
            raw[i]^=1u<<j;
            assert(c.inspect(state)==raw && c.build(raw)==state);
            auto dup=c.put(state,e);
            assert(dup.changes==0);
            e.op^=1; c.put(state,e);
            raw[i]^=1u<<j;
            assert(state==backup);
        }
    }
    {
        auto state=c.build(original);
        auto backup=state;
        auto raw=original;
        assert(original[N/2]==6);
        auto w=c.put(state,Edit{N/2,1,1});
        raw[N/2]=7;
        assert(c.inspect(state)==raw && c.build(raw)==state);
        W diff=0;
        for(U j=0;j<S;++j)diff+=backup.at(j)!=state.at(j);
        assert(diff==w.changes);
        std::cout<<"  same central edit 6 -> 7: changed="<<diff<<" fixed_table_terms="
                 <<w.accesses<<'\n';
        c.put(state,Edit{N/2,0,1});
        assert(backup==state);
    }

    auto state=c.build(tr.start);
    assert(c.inspect(state)==tr.start);
    W total=0,maximum=0,touched=0,most=0;
    U effective=0;
    Initial current=tr.start;
    std::vector<U> hist(c.path+Q+1);
    for(U t=0;t<tr.changes.size();++t){
        Edit e=tr.changes[t];
        Byte v=current[e.i];
        current[e.i]=replace(v,e.op);
        auto w=c.put(state,e);
        assert((w.changes!=0)==(current[e.i]!=v));
        total+=w.changes;
        effective+=w.changes!=0;
        maximum=std::max(maximum,w.changes);
        touched+=w.accesses;
        most=std::max(most,w.accesses);
        ++hist[w.changes];
        Work reading;
        assert(e.ask && c.query(state,reading)==tr.answers[t] && reading.reads==Q);
        if(t%4096==4095)assert(current==c.inspect(state) && c.build(current)==state);
    }
    assert(effective==32845 && c.inspect(state)==tr.finish);
    std::cout<<"  frequent 1009 PASS queries="<<tr.answers.size()<<" unchanged="<<hist[0]
             <<" changes="<<total<<" max="<<maximum<<" mean_per_effective="
             <<std::fixed<<std::setprecision(5)<<double(total)/effective<<'\n'
             <<"  counted immutable table terms per edit, mean="<<double(touched)/tr.changes.size()
             <<" maximum="<<most<<'\n';
    std::ofstream out("hist"+std::to_string(B)+".csv");
    out<<"changes,assignments\n";
    for(U i=0;i<hist.size();++i) if(hist[i])out<<i<<","<<hist[i]<<"\n";
    assert(out.good());
}

} // namespace hierarchy

#ifdef LOCALITY
#include "compare.hpp"
#endif
int main() {
    Trace tr(1009,"frequent");
    assert(tr.signature==0x0c4647b8b9443ec2ULL && tr.answers.size()==OPS);
    Initial original{};
    std::ifstream src("disruption.raw",std::ios::binary);
    src.read(reinterpret_cast<char*>(original.data()),N);
    assert(src.gcount()==N && original[N/2]==6);
#ifdef LOCALITY
    hierarchy::compare<2,98305,16>(tr,original);
    hierarchy::compare<5,42338,7>(tr,original);
#else
    hierarchy::run<2,98305,16>(tr,original);
    hierarchy::run<5,42338,7>(tr,original);
#endif
}
