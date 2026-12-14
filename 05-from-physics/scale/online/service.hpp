#pragma once
#include "scale_types.hpp"
#include <immintrin.h>

namespace online {
constexpr U mask=max_n-1, epoch=1u<<17, sample=256;
constexpr U coordinates=27, dimensions=15;
static_assert(max_n==1u<<coordinates && active==1u<<dimensions);

enum Method: U {DIRECT,AHEAD,TAG16,TAG18,LEARN,TOLD,METHODS};
constexpr std::array methods={"direct","ahead","tag16","tag18","learn","told"};
struct alignas(64) Scratch {
    // Methods have disjoint working sets. Only the chosen one is used.
    alignas(64) B hot[active];
    alignas(64) U slots[1u<<18];
};
struct Meter {
    U samples=0,accepted=0,imports=0,exports=0,hits=0,tagloads=0,tagwrites=0;
};

// Canonical affine family with the highest independent coordinates as pivots.
// The basis at step j has a 1 at pivot j and 0 at all other pivots.
struct Space {
    U pivot=0,offset=0;
    std::array<U,dimensions> rows{};
    bool operator==(const Space&) const = default;
    bool aligned() const { return pivot==active-1; }
    bool plain() const {
        U live=0;
        for(U x:rows)live|=x;
        return live==pivot;
    }
    U inverse(U index) const {
        U x=offset;
        while(index) {
            x^=rows[std::countr_zero(index)];
            index&=index-1;
        }
        return x;
    }
};

inline Space basis(const U* observations,U length) {
    U origin=observations[0]&mask;
    U rank=0;
    std::array<U,coordinates> by_bit{};
    for(U i=1;i<length;++i) {
        U x=(observations[i]&mask)^origin;
        while(x) {
            U b=std::bit_width(x)-1;
            if(by_bit[b])x^=by_bit[b];
            else {
                if(++rank>dimensions)return {};
                by_bit[b]=x;
                break;
            }
        }
    }
    if(rank!=dimensions)return {};
    Space out;
    U j=0;
    for(U b=0;b<coordinates;++b)if(by_bit[b]) {
        U bit=1u<<b;
        for(U k=b+1;k<coordinates;++k)if(by_bit[k]&bit)by_bit[k]^=by_bit[b];
        if(origin&bit)origin^=by_bit[b];
        out.rows[j++]=by_bit[b];
        out.pivot|=bit;
    }
    out.offset=origin;
    return out;
}

inline Space infer(const U* past) {
    for(U off=0;off<sample;off+=32) {
        Space m=basis(past+off,32);
        if(!m.pivot)continue;
        U misses=0;
        for(U i=0;i<sample && misses<=32;++i) {
            U id=past[i]&mask;
            misses+=id!=m.inverse(_pext_u32(id,m.pivot));
        }
        if(misses<=32)return m;
    }
    return {};
}

struct Address {
    Space map;
    bool plain=false;
    U lo[256],hi[128];
    void make(const Space& next) {
        map=next;
        plain=next.plain();
        if(!next.pivot)return;
        lo[0]=next.offset;
        for(U i=1;i<256;++i)lo[i]=lo[i&(i-1)]^next.rows[std::countr_zero(i)];
        hi[0]=0;
        for(U i=1;i<128;++i)hi[i]=hi[i&(i-1)]^next.rows[8+std::countr_zero(i)];
    }
    U owner(U slot) const { return lo[slot&255]^hi[slot>>8]; }
};

template<bool Prefetch>
__attribute__((noipa)) U direct(B* __restrict__ data,U total,const U* __restrict__ input,
                                U n,U* __restrict__ out) {
    for(U t=0;t<n;++t) {
        if constexpr(Prefetch) {
            if(t+32<n)__builtin_prefetch(data+(input[t+32]&mask),1,3);
        }
        U command=input[t];
        total+=Unit<BYTE>::apply(data,command&mask,command>>27);
        out[t]=total;
    }
    return total;
}

template<U log,bool Account>
__attribute__((noipa)) U tagged(B* __restrict__ data,U total,const U* __restrict__ input,
                                U n,U* __restrict__ out,U* __restrict__ slots,Meter& stat) {
    constexpr U valid=1u<<31,limit=1u<<log;
    std::fill_n(slots,limit,0u);
    for(U t=0;t<n;++t) {
        U cmd=input[t],id=cmd&mask;
        U& cell=slots[(id*scrambled)>>(32-log)];
        U old=cell;
        B state;
        if((old&(valid|mask))==(valid|id)) {
            state=(old>>27)&7;
            if constexpr(Account)++stat.hits;
        } else {
            if(old&valid) {
                data[old&mask]=(old>>27)&7;
                if constexpr(Account)++stat.tagwrites;
            }
            state=data[id];
            if constexpr(Account)++stat.tagloads;
        }
        Step next=one[cmd>>27][state];
        cell=valid|id|(U(next.state)<<27);
        total+=next.delta;
        out[t]=total;
    }
    for(U i=0;i<limit;++i)if(slots[i]&valid) {
        data[slots[i]&mask]=(slots[i]>>27)&7;
        if constexpr(Account)++stat.tagwrites;
    }
    return total;
}

template<bool Plain,bool Account>
inline U active_span(const Address& a,B* __restrict__ hot,B* __restrict__ data,U total,
                     const U* __restrict__ input,U n,U* __restrict__ out,Meter& stat) {
    const auto& m=a.map;
    for(U t=0;t<n;++t) {
        U cmd=input[t],id=cmd&mask;
        U q=_pext_u32(id,m.pivot);
        bool match=Plain?(id&~m.pivot)==m.offset:a.owner(q)==id;
        B* cell=match?hot+q:data+id;
        Step next=one[cmd>>27][*cell];
        *cell=next.state;
        total+=next.delta;
        out[t]=total;
        if constexpr(Account)stat.hits+=match;
    }
    return total;
}

template<bool Supplied,bool Account>
__attribute__((noipa)) U group(B* data,U total,const U* input,U n,U* out,B* hot,
                               const Space* supplied,Meter& stat) {
    Address a;
    auto span=[&](U start,U len) {
        if(!a.map.pivot)total=direct<false>(data,total,input+start,len,out+start);
        else if(a.plain)total=active_span<true,Account>(a,hot,data,total,input+start,len,out+start,stat);
        else total=active_span<false,Account>(a,hot,data,total,input+start,len,out+start,stat);
    };
    auto flush=[&]() {
        if(a.map.pivot) {
            for(U q=0;q<active;++q)data[a.owner(q)]=hot[q];
            if constexpr(Account)++stat.exports;
        }
    };
    for(U t=0;t<n;t+=epoch) {
        U len=std::min(n-t,epoch);
        U used=std::min(sample,len);
        span(t,used);
        if(len==used)continue;
        // The entire observation prefix has already been serviced.
        Space next=Supplied?supplied[t/epoch]:infer(input+t);
        if constexpr(Account) {
            ++stat.samples;
            stat.accepted+=bool(next.pivot);
        }
        if(next.aligned())next={};
        if(!(a.map==next)) {
            flush();
            a.make(next);
            if(next.pivot) {
                for(U q=0;q<active;++q)hot[q]=data[a.owner(q)];
                if constexpr(Account)++stat.imports;
            }
        }
        span(t+used,len-used);
    }
    flush();
    return total;
}

template<bool Account>
U dispatch(Method k,B* data,U total,const U* input,U n,U* out,Scratch& scratch,
           const Space* supplied,Meter& stat) {
    switch(k) {
        case DIRECT:return direct<false>(data,total,input,n,out);
        case AHEAD:return direct<true>(data,total,input,n,out);
        case TAG16:return tagged<16,Account>(data,total,input,n,out,scratch.slots,stat);
        case TAG18:return tagged<18,Account>(data,total,input,n,out,scratch.slots,stat);
        case LEARN:return group<false,Account>(data,total,input,n,out,scratch.hot,nullptr,stat);
        case TOLD:return group<true,Account>(data,total,input,n,out,scratch.hot,supplied,stat);
        default:std::abort();
    }
}
} // namespace online
