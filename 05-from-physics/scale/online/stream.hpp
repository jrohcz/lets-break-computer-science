#pragma once
#include "service.hpp"
#include <unordered_set>

namespace online {
enum Process: U {ADJACENT_IDS,COLUMNS,LINEAR,EXCEPTIONS,SWITCH,RANDOM_IDS,FULL,PROCESSES};
constexpr std::array processes={"adjacent","columns","linear","exceptions","switch","random","uniform"};

struct Source {
    std::array<U,active> keys{};
    Space space;
    Source(Process k,U seed) {
        std::mt19937 g(seed);
        if(k==RANDOM_IDS) {
            std::unordered_set<U> used;
            for(U& v:keys) {
                do { v=g()&mask; } while(!used.insert(v).second);
            }
            return;
        }
        if(k==FULL)return;
        if(k==COLUMNS || k==ADJACENT_IDS) {
            std::array<U,21> bits;
            std::iota(bits.begin(),bits.end(),6);
            std::shuffle(bits.begin(),bits.end(),g);
            std::sort(bits.begin(),bits.begin()+dimensions);
            for(U i=0;i<dimensions;++i) {
                U one=1u<<(k==COLUMNS?bits[i]:i);
                space.pivot|=one;
                space.rows[i]=one;
            }
            space.offset=(g()&mask)&~space.pivot;
            for(U i=0;i<active;++i) {
                U value=space.offset;
                for(U j=0;j<dimensions;++j)if(i&(1u<<j))value+=space.rows[j];
                keys[i]=value;
            }
        } else {
            // Derive low coordinates by dot products, independently of
            // the XOR-table and inversion used in the active implementation.
            space.offset=g()&4095;
            space.pivot=mask&~4095u;
            std::array<U,12> parity;
            for(U& x:parity)do{x=g()&(active-1);}while(x==0);
            for(U h=0;h<dimensions;++h) {
                space.rows[h]=1u<<(12+h);
                for(U j=0;j<12;++j)space.rows[h]|=((parity[j]>>h)&1)<<j;
            }
            for(U i=0;i<active;++i) {
                U value=(i<<12)|space.offset;
                for(U j=0;j<12;++j)value^=(std::popcount(i&parity[j])&1u)<<j;
                keys[i]=value;
            }
        }
        assert(basis(keys.data(),active)==space);
        Address address;
        address.make(space);
        for(U i=0;i<active;++i) {
            assert(keys[i]<=mask && _pext_u32(keys[i],space.pivot)==i);
            assert(address.owner(i)==keys[i] && space.inverse(i)==keys[i]);
        }
    }
};

struct Job {
    Process process;
    U n;
    Seq input,answers;
    std::vector<Space> supplied;
    V reference;
    W digest=14695981039346656037ull;
    U start=0,finish=0,distinct=0,chunks=0,pages=0;
    Job(Process k,U length,U seed,const V& init):
        process(k),n(length),input(n),answers(n),reference(init) {
        assert(init.size()==max_n && n>0);
        const Source a(k,seed^0x49713a95u),b(k,seed^0x97e5ad1bu);
        U cut=k==SWITCH?U(3*W(n)/7):n;
        for(U i=0;i<n;i+=epoch)supplied.push_back((std::min(n,i+sample)-1<cut?a:b).space);
        std::mt19937 ids(seed^0x01fa5ebdu),props(seed^0xc84002edu),noise(seed^0x8db7e7bfu);
        std::uniform_int_distribution<U> feature(0,2),percent(0,99);
        for(U i=0;i<n;++i) {
            U j=ids()&mask;
            U x=k==FULL?j:(i<cut?a:b).keys[j&(active-1)];
            if(k==EXCEPTIONS && percent(noise)<2)x=noise()&mask;
            U attr=feature(props),value=props()&1;
            input[i]=x|((2*attr+value)<<27);
        }
        rebuild(init);
    }
    void rebuild(const V& init) {
        reference=init;
        start=std::count(init.begin(),init.end(),B(7));
        U count=start;
        digest=14695981039346656037ull;
        std::vector<bool> flags(max_n),bytes64(max_n/64),bytes4096(max_n/4096);
        for(U i=0;i<n;++i) {
            U id=input[i]%max_n;
            U op=input[i]/max_n;
            assert(op<6);
            B& x=reference[id];
            if(x==7)--count;
            if(op%2)x|=B(1u<<(op/2));
            else x&=B(~(1u<<(op/2)));
            if(x==7)++count;
            answers[i]=count;
            digest=(digest^input[i])*1099511628211ull;
            digest=(digest^count)*1099511628211ull;
            flags[id]=true;
            bytes64[id/64]=true;
            bytes4096[id/4096]=true;
        }
        finish=count;
        assert(finish==U(std::count(reference.begin(),reference.end(),B(7))));
        auto pop=[](const auto& v) {
            return U(std::count(v.begin(),v.end(),true));
        };
        distinct=pop(flags);
        chunks=pop(bytes64);
        pages=pop(bytes4096);
    }
};
} // namespace online
