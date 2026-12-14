// One three-position decoder is shared by the root and all lower fields.
#include "../codec.hpp"
#include "mixed.hpp"
using hierarchy::Work;
constexpr U SIZE=41931, QUERY=7;
constexpr W FIXED=sizeof(single)+sizeof(digits)+sizeof(simple)+sizeof(classify)+sizeof(::decode);

// Choose an allowed reading without passing state, address or target to
// either of the readout functions. The rotating stimulus is external.
template<U Chip> struct Fixture {
    std::array<Byte,SIZE> targets{};
    inline static W reads=0;
    Byte raw(U pos) const {
        assert(pos<SIZE);
        Byte x=targets[pos];
        assert(x<60);
        ++reads;
        return outcomes[Chip][x][(reads+7*pos)%sizes[Chip][x]];
    }
    void drive(U pos,Byte old,Byte next,Work& w) {
        assert(pos<SIZE && targets[pos]==old && next<60);
        if(next!=old) {
            targets[pos]=next;
            ++w.changes;
        }
    }
    bool operator==(const Fixture&) const = default;
};

Byte blocks(Byte a,Byte b,Byte c) {
    U key=(classify[a]*12+classify[b])*12+classify[c];
    Byte v=::decode[key];
    assert(v<131);
    return v;
}

template<U Chip> class Medium {
    Fixture<Chip> m;
public:
    Medium() {
        // Initialize every field with its zero codeword. The first seven
        // positions contain two full words and one single. The next eight
        // contain two full words and two singles. The remaining fields
        // consist solely of three-position words.
        for(U start:{0u,7u,15u}) {
            U end=start==0?7:start==7?15:SIZE;
            U j=start;
            for(;j+3<=end;j+=3)
                for(U k=0;k<3;++k)m.targets[j+k]=digits[0][k];
            for(;j<end;++j)m.targets[j]=single[0];
        }
    }
    W read(U pos,U len,Work& w) const {
        assert(pos+len<=SIZE);
        W v=0,factor=1;
        w.reads+=len;
        while(len>=3) {
            Byte a=m.raw(pos),b=m.raw(pos+1),c=m.raw(pos+2);
            v+=factor*blocks(a,b,c);
            factor*=131;
            pos+=3;
            len-=3;
        }
        for(U j=0;j<len;++j) {
            v+=factor*simple[m.raw(pos+j)];
            factor*=5;
        }
        return v;
    }
    void replace_field(U pos,U len,W old,W next,Work& w) {
        while(len>=3) {
            auto& a=digits[old%131];
            auto& b=digits[next%131];
            for(U j=0;j<3;++j)m.drive(pos+j,a[j],b[j],w);
            pos+=3;
            len-=3;
            old/=131;
            next/=131;
        }
        for(U j=0;j<len;++j) {
            m.drive(pos+j,single[old%5],single[next%5],w);
            old/=5;
            next/=5;
        }
        assert(!old && !next);
    }
    bool operator==(const Medium&) const = default;
    // The test harness uses this to check all 41,931 final targets
    // against a fresh reconstruction. The query and update logic never do.
    W differences(const Medium& other) const {
        W count=0;
        for(U i=0;i<SIZE;++i)count+=m.targets[i]!=other.m.targets[i];
        return count;
    }
};

template<U Chip> struct Layout {
    using State=Medium<Chip>;
    using Key=U;
    static Plan step(U h) {return mixed[h-1];}
    static W capacity(U n) {
        W value=1;
        for(;n>=3;n-=3)value*=131;
        for(U i=0;i<n;++i)value*=5;
        return value;
    }
};

template<U Chip> std::vector<U> trial(const Trace& tr,const Initial& original) {
    using Tree=hierarchy::Codec<131,SIZE,QUERY,2,Layout<Chip>>;
    static_assert(sizeof(Medium<Chip>)==SIZE);
    Tree c;
    assert(c.labels==83365 && c.path+QUERY==111);
    std::cout<<"chip="<<Chip+1<<" coefficient_and_prefix_bytes="<<c.table_bytes
             <<" fixed_readout_bytes="<<FIXED<<" insertion_path="<<c.path+QUERY
             <<" query="<<QUERY<<" size="<<sizeof(Medium<Chip>)<<'\n';
    for(U i=0;i<c.labels;++i) {
        Work w;
        auto pair=c.unpack(i,w);
        assert(pair.count<=N && c.pack(pair,w)==i);
    }
    for(U total=0;total<=N;++total) {
        Work w;
        auto x=c.pack({total,0},w);
        assert(c.unpack(x,w).count==total);
        Medium<Chip> m;
        m.replace_field(0,QUERY,0,x,w);
        assert(c.query(m,w)==total && w.reads==QUERY);
    }
    for(U scenario=0;scenario<5;++scenario) {
        Initial src=original;
        Edit e{N/2,1,1};
        if(scenario==1 || scenario==2) {
            src.fill(scenario==1?0:7);
            e=Edit{N-1,Byte(scenario==1?1:0),1};
        }
        if(scenario>=3) {
            for(U i=0;i<N;++i)src[i]=((i<N/2)==(scenario==3))?6:7;
            e=Edit{Small(scenario==3?0:N-1),1,1};
        }
        auto before=c.build(src);
        auto m=before;
        assert(c.inspect(m)==src);
        Work edit=c.put(m,e);
        src[e.i]=replace(src[e.i],e.op);
        assert(c.inspect(m)==src && c.build(src)==m && before.differences(m)==edit.changes);
        assert(c.put(m,e).changes==0);
        std::cout<<"  scenario "<<scenario<<" changes="<<edit.changes<<" coefficient_terms="<<edit.accesses<<'\n';
        e.op^=1;
        c.put(m,e);
        assert(m==before);
    }
    auto m=c.build(tr.start);
    Initial data=tr.start;
    std::vector<U> hist(112);
    W total=0,maximum=0,touched=0,probes=0;
    for(U t=0;t<OPS;++t) {
        auto e=tr.changes[t];
        Byte prev=data[e.i];
        data[e.i]=replace(prev,e.op);
        W start=Fixture<Chip>::reads;
        Work w=c.put(m,e);
        assert((w.changes!=0)==(data[e.i]!=prev));
        Work q;
        assert(c.query(m,q)==tr.answers[t] && q.reads==QUERY);
        assert(w.reads==111 && Fixture<Chip>::reads-start==111+QUERY);
        probes+=w.reads+q.reads;
        ++hist.at(w.changes);
        total+=w.changes;
        maximum=std::max(maximum,w.changes);
        touched+=w.accesses;
        if(t%4096==4095)assert(data==c.inspect(m) && m==c.build(data));
    }
    assert(data==tr.finish && OPS-hist[0]==32845);
    std::cout<<std::fixed<<std::setprecision(5)
             <<"  PASS assignments="<<OPS<<" queries="<<OPS<<" effective="<<OPS-hist[0]
             <<" total_probes="<<probes<<" changes="<<total<<" maximum="<<maximum
             <<" mean_per_effective="<<double(total)/(OPS-hist[0])
             <<" mean_coefficient_terms_per_edit="<<double(touched)/OPS<<'\n';
    return hist;
}

int main() {
    Trace tr(1009,"frequent");
    assert(tr.signature==0x0c4647b8b9443ec2ULL && tr.answers.size()==OPS);
    Initial original{};
    std::ifstream src("disruption.raw",std::ios::binary);
    src.read(reinterpret_cast<char*>(original.data()),N);
    assert(src.gcount()==N && original[N/2]==6);
    auto a=trial<0>(tr,original);
    auto b=trial<1>(tr,original);
    assert(a==b);
    std::ofstream out("hist.csv");
    out<<"changes,assignments\n";
    for(U i=0;i<a.size();++i) if(a[i])out<<i<<","<<a[i]<<"\n";
    assert(out.good());
}
