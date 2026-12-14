// Included in namespace hierarchy. Store one coefficient and its first
// count per constant run. All endpoints, except a possibly wider root prefix, fit in U16.
struct RunTable {
    std::vector<Small> first;
    std::vector<U> coefficient;

    void make(const std::vector<U>& r) {
        for(U i=0;i<r.size();++i) if(!i || r[i]!=r[i-1]) {
            first.push_back(Small(i)); coefficient.push_back(r[i]);
        }
        assert(r.size()<=std::numeric_limits<Small>::max());
        first.push_back(Small(r.size()));
        first.shrink_to_fit(); coefficient.shrink_to_fit();
    }
    W bytes() const { return first.size()*sizeof(Small)+coefficient.size()*sizeof(U); }
    template<class Key> static U locate(const std::vector<Key>& keys,U value,Work& w) {
        assert(keys.size()>=2 && value<keys.back());
        U a=0,b=U(keys.size()-1);
        while(b-a>1) {
            U mid=(a+b)/2;
            ++w.search;
            if(keys[mid]<=value)a=mid;
            else b=mid;
        }
        return a;
    }
};

template<class Key> struct Compact {
    std::array<RunTable,HEIGHT+1> runs;
    std::vector<Key> header;
    W init(std::array<Level,HEIGHT+1>& level,std::vector<U>& prefix) {
        W size=0;
        for(U h=0;h<=HEIGHT;++h){
            runs[h].make(level[h].r);
            size+=runs[h].bytes();
            std::vector<U>{}.swap(level[h].r);
        }
        assert(prefix.back()<=std::numeric_limits<Key>::max());
        for(U key:runs.back().first)header.push_back(Key(prefix[key]));
        header.shrink_to_fit();
        std::vector<U>{}.swap(prefix);
        return size+header.size()*sizeof(Key);
    }
    Record unpack(W word,Work& w) const {
        const auto& root=runs.back();
        U x=U(word);
        U i=RunTable::locate(header,x,w);
        U d=x-header[i];
        U span=root.coefficient[i];
        return {root.first[i]+d/span,d%span};
    }
    W pack(Record x,Work& w) const {
        const auto& root=runs.back();
        U i=RunTable::locate(root.first,x.count,w);
        U span=root.coefficient[i];
        assert(x.label<span);
        return header[i]+(x.count-root.first[i])*span+x.label;
    }

    // Visit each pair of constant intervals once. In centered order visit
    // both (i,j) and (j,i) before advancing away from the midpoint.
    template<bool Centered,bool Encode>
    W walk(U h,U k,Record& a,Record& b,W x,Work& w) const {
        const auto& r=runs[h-1];
        const U m=1u<<(h-1);
        U i=Centered?(k+1)/2:(k>m?k-m:0);
        U j=k-i;
        U ri=RunTable::locate(r.first,i,w),rj=RunTable::locate(r.first,j,w);
        W offset=0;
        for(;;){
            w.accesses+=2;
            w.endpoints+=2;
            U L=r.coefficient[ri],R=r.coefficient[rj];
            U length=std::min<U>(r.first[ri+1]-i,j-r.first[rj]+1);
            if(Centered && i==j)length=1;
            U ways=Centered && i!=j?2:1;
            W size=W(L)*R, volume=W(length)*ways*size;
            if constexpr(Encode) {
                bool reversed=Centered && a.count<b.count;
                U target=reversed?b.count:a.count;
                assert(target>=i);
                U step=target-i;
                if(step<length) {
                    assert(a.label<(reversed?R:L) && b.label<(reversed?L:R));
                    return offset+(W(step)*ways+reversed)*size+
                           W(a.label)*(reversed?L:R)+b.label;
                }
            } else {
                if(x-offset<volume) {
                    W pos=x-offset;
                    U ordinal=U(pos/size);
                    U step=ordinal/ways;
                    bool reversed=ordinal%ways;
                    W low=pos%size;
                    U left=reversed?j-step:i+step;
                    U width=reversed?L:R;
                    a={left,U(low/width)};
                    b={k-left,U(low%width)};
                    return 0;
                }
            }
            offset+=volume;
            assert(length<=j && i+length<=m);
            i+=length;j-=length;
            if(i==r.first[ri+1])++ri;
            if(j<r.first[rj])--rj;
        }
    }
};
