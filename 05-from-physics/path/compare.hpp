namespace hierarchy {
struct StatsPath {
    W terms=0,endpoints=0,search=0,changes=0,most=0,peak=0;
    void add(Work w) {
        terms+=w.accesses; endpoints+=w.endpoints; search+=w.search; changes+=w.changes;
        most=std::max(most,w.changes);
        peak=std::max(peak,w.accesses);
    }
    void report(std::string name) const {
        std::cout<<"  "<<name<<" coefficient terms mean="<<double(terms)/OPS
                 <<" max="<<peak<<" run endpoints mean="<<double(endpoints)/OPS
                 <<" binary-search comparisons mean="<<double(search)/OPS
                 <<" changes="<<changes<<" max changes="<<most<<'\n';
    }
};

template<U B,U S,U Q> void compare(const Trace& tr,const Initial& original) {
    Codec<B,S,Q,0> flat;
    Codec<B,S,Q,1> runs;
    Codec<B,S,Q,2> mid;
    std::cout<<std::fixed<<std::setprecision(3);
    std::cout<<"radix="<<B<<" dense table bytes="<<flat.table_bytes
             <<" compressed table bytes="<<runs.table_bytes
             <<" coefficient runs=";
    U groups=0;
    for(const auto& row:runs.compact.runs)groups+=row.coefficient.size();
    std::cout<<groups<<'\n';
    // Every header and every admissible count gets checked.
    for(U i=0;i<flat.labels;++i) {
        Work w;
        Record a=flat.unpack(i,w),b=runs.unpack(i,w);
        assert(a.count==b.count && a.label==b.label && runs.pack(a,w)==i);
        assert(mid.pack(a,w)==i);
    }
    for(U h=0;h<=HEIGHT;++h){
        assert(runs.level[h].r.empty() && mid.level[h].r.empty());
        const auto& row=runs.compact.runs[h];
        for(U i=0;i<flat.level[h].r.size();++i){
            Work w;
            assert(row.coefficient[row.locate(row.first,i,w)]==flat.level[h].r[i]);
        }
    }
    assert(runs.prefix.empty() && mid.prefix.empty());
    // Reversal, low/high extremes and a costly split in each direction.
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
        auto a=flat.build(src),b=runs.build(src),c=mid.build(src);
        assert(a==b && mid.inspect(c)==src);
        auto wa=flat.put(a,e),wb=runs.put(b,e),wc=mid.put(c,e);
        src[e.i]=replace(src[e.i],e.op);
        assert(a==b && a==flat.build(src) && mid.build(src)==c && mid.inspect(c)==src);
        assert(wa.changes==wb.changes);
        std::cout<<"  scenario "<<scenario<<" coefficient terms dense/runs/centered="
                 <<wa.accesses<<"/"<<wb.accesses<<"/"<<wc.accesses
                 <<" changes lexicographic/centered="<<wa.changes<<"/"<<wc.changes<<'\n';
        e.op^=1;
        runs.put(b,e);mid.put(c,e);
        src[e.i]=replace(src[e.i],e.op);
        assert(runs.inspect(b)==src && mid.inspect(c)==src);
    }
    auto a=flat.build(tr.start),b=runs.build(tr.start),c=mid.build(tr.start);
    assert(a==b);
    Initial data=tr.start;
    StatsPath da,db,dc;
    for(U t=0;t<OPS;++t) {
        auto e=tr.changes[t];
        auto wa=flat.put(a,e),wb=runs.put(b,e),wc=mid.put(c,e);
        data[e.i]=replace(data[e.i],e.op);
        da.add(wa);db.add(wb);dc.add(wc);
        assert(a==b && wa.changes==wb.changes && wa.reads==wb.reads && wb.reads==wc.reads);
        Work q1,q2;
        assert(runs.query(b,q1)==tr.answers[t] && mid.query(c,q2)==tr.answers[t]);
        assert(q1.reads==Q && q2.reads==Q);
        if(t%4096==4095)assert(data==mid.inspect(c) && data==runs.inspect(b) && c==mid.build(data));
    }
    assert(data==tr.finish);
    da.report("dense");
    db.report("runs");
    dc.report("centered");
    std::cout<<"  PASS all headers, coefficients, five boundary cases, full replay, identical lexicographic arrays\n";
}
} // namespace hierarchy
