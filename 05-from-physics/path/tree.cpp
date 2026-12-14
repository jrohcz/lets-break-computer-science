// Fixed binary tree. Immutable counts and ordinary scratch work are charged
// separately. The only input-dependent state between operations is Store.
#include "trace.hpp"
#include "levels.hpp"
#include <cassert>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>


namespace hierarchy {
constexpr unsigned HEIGHT=15;
static_assert(N==(1u<<HEIGHT));

struct Record { U count, label; };
struct Work {
    W reads=0, changes=0, accesses=0, search=0, endpoints=0;
};

// A quint is represented by a byte in this simulator. The binary version
// actually packs the bits, with seven unused final padding bits.
template<unsigned B,unsigned S> struct Store {
    static_assert(B==2 || B==5);
    std::array<Byte,B==2?(S+7)/8:S> memory{};
    unsigned at(U i) const {
        assert(i<S);
        if constexpr(B==2) return (memory[i/8]>>(i%8))&1;
        return memory[i];
    }
    void set(U i,U v) {
        assert(i<S && v<B);
        if constexpr(B==2) memory[i/8]=(memory[i/8]&~(1u<<(i%8)))|(v<<(i%8));
        else memory[i]=v;
    }
    W read(U pos,U len,Work& w) const {
        W x=0;
        w.reads+=len;
        while(len) x=B*x+at(pos+--len);
        return x;
    }
    void replace_field(U pos,U len,W old,W next,Work& w) {
        for(U j=0;j<len;++j) {
            U digit=next%B;
            if(old%B!=digit) {set(pos+j,digit);++w.changes;}
            next/=B;old/=B;
        }
        assert(!old && !next);
    }
    bool operator==(const Store&) const = default;
};

struct Level {
    U digits=0,subtree=0;
    W radix=1;
    std::vector<U> r;
};

#include "runs.hpp"

template<U B,U S,U Q,int Mode=0> struct Codec {
    // Mode 0 is the dense reference. Mode 1 preserves its ordering with
    // compressed runs. Mode 2 starts each split search at the midpoint.
    Compact compact;
    U labels=0;
    using State=Store<B,S>;
    std::array<Level,HEIGHT+1> level;
    std::vector<U> prefix;
    U path=0;
    W table_bytes=0;

    Codec() {
        level[0].r={7,1};
        table_bytes=2*sizeof(U);
        for(U h=1;h<=HEIGHT;++h){
            Level& curr=level[h];
            auto& prev=level[h-1];
            auto plan=plans[B==2?0:1][h-1];
            U n=1u<<h;
            curr.digits=plan.digits;
            curr.subtree=curr.digits+2*prev.subtree;
            path+=curr.digits;
            for(U i=0;i<curr.digits;++i)curr.radix*=B;
            W total=std::accumulate(prev.r.begin(),prev.r.end(),W(0));
            assert(total<=std::numeric_limits<U>::max());
            // Independent, straightforward convolution, including all
            // unreachable low-digit configurations in the rounded model.
            std::vector<W> v(n+1,0);
            for(U i=0;i<=n/2;++i)
                for(U j=0;j<=n/2;++j) v[i+j]+=W(prev.r[i])*prev.r[j];
            assert(std::accumulate(v.begin(),v.end(),W(0))==total*total);
            W check=14695981039346656037ULL;
            curr.r.reserve(n+1);
            for(W x:v){
                W y=x/curr.radix+(x%curr.radix!=0);
                assert(y>0 && y<=std::numeric_limits<U>::max());
                curr.r.push_back(U(y));
                check=(check^y)*1099511628211ULL;
            }
            assert(check==plan.hash);
            table_bytes+=curr.r.size()*sizeof(U);
        }
        assert(level.back().subtree+Q==S);
        prefix.push_back(0);
        for(U r:level.back().r) prefix.push_back(prefix.back()+r);
        W header=1;
        for(U i=0;i<Q;++i)header*=B;
        assert(prefix.back()<=header);
        table_bytes+=prefix.size()*sizeof(U);
        labels=prefix.back();
        if constexpr(Mode) table_bytes=compact.init(level,prefix);
    }

    Record unpack(W x,Work& w) const {
        if constexpr(Mode) return compact.unpack(x,w);
        assert(x<prefix.back());
        U k=U(std::upper_bound(prefix.begin(),prefix.end(),U(x))-prefix.begin())-1;
        return {k,U(x)-prefix[k]};
    }
    W pack(Record x,Work& w) const {
        if constexpr(Mode) return compact.pack(x,w);
        assert(x.count<=N && x.label<level.back().r[x.count]);
        return prefix[x.count]+x.label;
    }
    U query(const State& mem,Work& w) const {
        return unpack(mem.read(0,Q,w),w).count;
    }

    // Child labels are ordered first by left count, then by left residual,
    // with the right residual changing fastest.
    W rank(U h,Record a,Record b,Work& w) const {
        if constexpr(Mode) return compact.walk<Mode==2,true>(h,a.count+b.count,a,b,0,w);
        const auto& r=level[h-1].r;
        U k=a.count+b.count;
        U m=1u<<(h-1);
        assert(a.count<=m && b.count<=m);
        assert(a.label<r[a.count] && b.label<r[b.count]);
        W x=W(a.label)*r[b.count]+b.label;
        U lower=k>m?k-m:0;
        for(U i=lower;i<a.count;++i)x+=W(r[i])*r[k-i];
        w.accesses+=2*(a.count-lower)+1;
        return x;
    }
    std::pair<Record,Record> split(U h,U k,W rank,Work& w) const {
        if constexpr(Mode) {
            Record a{},b{};
            compact.walk<Mode==2,false>(h,k,a,b,rank,w);
            return {a,b};
        }
        const auto& r=level[h-1].r;
        U m=1u<<(h-1);
        U lower=k>m?k-m:0;
        for(U i=lower;i<=std::min(k,m);++i){
            U width=r[k-i];
            W size=W(r[i])*width;
            w.accesses+=2;
            if(rank<size)return {{i,U(rank/width)},{k-i,U(rank%width)}};
            rank-=size;
        }
        std::abort();
    }

    Record encode(State& mem,U pos,U h,const Byte* src,Work& w) const {
        if(!h)return {*src==7,U(*src==7?0:*src)};
        const auto& l=level[h];
        U left=pos+l.digits;
        auto a=encode(mem,left,h-1,src,w);
        auto b=encode(mem,left+level[h-1].subtree,h-1,src+(1u<<(h-1)),w);
        W x=rank(h,a,b,w);
        mem.replace_field(pos,l.digits,0,x%l.radix,w);
        return {a.count+b.count,U(x/l.radix)};
    }
    State build(const Initial& values) const {
        State mem{};
        Work w;
        Record top=encode(mem,Q,HEIGHT,values.data(),w);
        mem.replace_field(0,Q,0,pack(top,w),w);
        return mem;
    }
    void decode(const State& mem,U pos,U h,Record s,Byte* out,Work& w) const {
        if(!h){
            assert((s.count==1 && s.label==0)||(s.count==0 && s.label<7));
            *out=Byte(s.count?7:s.label);
            return;
        }
        const auto& l=level[h];
        W low=mem.read(pos,l.digits,w);
        auto [a,b]=split(h,s.count,l.radix*s.label+low,w);
        U left=pos+l.digits;
        decode(mem,left,h-1,a,out,w);
        decode(mem,left+level[h-1].subtree,h-1,b,out+(1u<<(h-1)),w);
    }
    Initial inspect(const State& mem) const {
        Initial out{};
        Work w;
        decode(mem,Q,HEIGHT,unpack(mem.read(0,Q,w),w),out.data(),w);
        assert(w.reads==S);
        return out;
    }

    Record edit(State& mem,U pos,U h,Record s,Edit e,Work& w) const {
        if(!h) {
            U bit=1u<<(e.op/2);
            U z=s.count?7:s.label;
            z=(e.op%2)?z|bit:z&~bit;
            return {z==7,z==7?0:z};
        }
        const auto& l=level[h];
        W low=mem.read(pos,l.digits,w);
        auto [a,b]=split(h,s.count,l.radix*s.label+low,w);
        U left=pos+l.digits;
        if(e.i&(1u<<(h-1)))b=edit(mem,left+level[h-1].subtree,h-1,b,e,w);
        else a=edit(mem,left,h-1,a,e,w);
        W x=rank(h,a,b,w);
        mem.replace_field(pos,l.digits,low,x%l.radix,w);
        return {a.count+b.count,U(x/l.radix)};
    }
    Work put(State& mem,Edit e) const {
        Work w;
        W old=mem.read(0,Q,w);
        Record s=edit(mem,Q,HEIGHT,unpack(old,w),e,w);
        mem.replace_field(0,Q,old,pack(s,w),w);
        assert(w.reads==path+Q && w.changes<=w.reads);
        return w;
    }
};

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
