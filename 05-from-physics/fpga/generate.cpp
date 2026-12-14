// The runner extracts the frozen experiment up to (but excluding) main.
#include "trace.hpp"
#include <cassert>
#ifndef PEOPLE_PER_GROUP
#define PEOPLE_PER_GROUP 2
#endif
constexpr unsigned CLEAR=N/PEOPLE_PER_GROUP;

// Independent of the RTL. Recompute the entire AND and population count
// after every transaction. All outputs below describe the post-edge state.
struct Stimulus {
    std::bitset<N> inputs[3];
    unsigned remaining=0, cycles=0, accepted=0, resets=0, delivered=0;
    bool pending=false;
    unsigned reply=0, total=0;

    void step(bool reset, bool valid, unsigned id, unsigned mask, bool value) {
        assert(id<N && mask<8);
        bool show=false;
        if(reset) {
            ++resets;
            remaining=CLEAR;
            pending=false;
            total=reply=0;
            for(auto& bits:inputs)bits.reset();
        } else if(remaining) {
            --remaining;
        } else {
            show=pending;
            delivered+=show;
            total=reply;
            pending=valid;
            if(valid) {
                ++accepted;
                for(unsigned j=0;j<3;++j) if(mask & (1u<<j)) inputs[j].set(id,value);
                reply=(inputs[0]&inputs[1]&inputs[2]).count();
            }
        }
        // 39 bits: R V id[15] mask[3] b ready result_valid count[16].
        W data=(((W(reset)*2+valid)*N+id)*8+mask)*2+value;
        data=((data*2+(remaining==0))*2+show)*65536+total;
        std::printf("%010llx\n",static_cast<unsigned long long>(data));
        ++cycles;
    }
    void blank(){ step(false,false,N-1,7,true); }
    void start(){
        step(true,true,N-1,7,true);
        for(unsigned j=0;j<CLEAR;++j)step(false,true,N-1,7,true);
    }
    void put(unsigned id, unsigned mask, bool value) {
        step(false,true,id,mask,value);
    }
    void read(){ put(0,0,false); }
    void replay(const Trace& tr){
        start();
        for(unsigned j=0;j<N;++j)put(j,tr.start[j],true);
        unsigned ask=0;
        for(auto x:tr.changes) {
            put(x.i,1u<<(x.op/2),x.op%2);
            if(x.ask)assert(reply==tr.answers.at(ask++));
        }
        blank();
        assert(ask==tr.answers.size());
        for(unsigned i=0;i<N;++i)for(unsigned j=0;j<3;++j)
            assert(inputs[j][i]==bool((tr.finish[i]>>j)&1));
        std::fprintf(stderr,"frequent 1009 hash=%016llx answers=%u final=%u\n",
                     (unsigned long long)tr.signature,ask,total);
    }
};

int main() {
    Stimulus d;
    d.start();
#ifdef SWEEP
    // A one-hot, idempotent assignment at every address. No forwarded writes.
    for(unsigned i=0;i<N;++i)d.put(i,1,0);
    d.blank();
    assert(d.total==0);
#endif
    d.put(0,1,1); d.put(0,2,1); d.put(0,4,1); d.read(); d.blank();
    assert(d.total==1);
    // Deliberately address the other half of the same word.
    d.put(1,7,1); d.put(0,1,0); d.put(1,2,0); d.read(); d.blank();
    assert(d.total==0);
    for(unsigned i=0;i<N;++i)d.put(i,7,1);
    d.read(); d.blank();
    assert(d.total==N);
    for(unsigned i=N;i>0;--i)d.put(i-1,1u<<(i%3),0);
    d.read(); d.blank();
    assert(d.total==0);
    std::mt19937 rng(481);
    for(unsigned j=0;j<16384;++j) {
        unsigned id=rng()%(j%2?N:4), mask=rng()%8;
        bool value=rng()%2;
        d.step(false,(rng()%9)!=0,id,mask,value);
        if(j%8==0)d.put(id^1u,mask,!value);
    }
    // Discard a pending transaction. Interrupt one clearing pass, too.
    d.put(0,7,1); d.step(true,true,83,4,1);
    for(unsigned j=0;j<17;++j)d.blank();
    d.replay(Trace(1009,"frequent"));
    d.blank();
    std::fprintf(stderr,"cycles=%u resets=%u accepted=%u delivered=%u canceled=%u\n",
        d.cycles,d.resets,d.accepted,d.delivered,d.accepted-d.delivered);
    assert(d.accepted-d.delivered==1);
}
