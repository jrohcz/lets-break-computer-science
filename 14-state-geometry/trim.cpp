// Optional backwards proof slicer. Replaying a slice does not require this
// program. A separate, much smaller checker (rup.cpp) verifies its output.
#include <iostream>
#include <string>
#include <vector>
#include <stdexcept>
using namespace std;

class Slice {
    int vars, original, stop=0;
    vector<vector<int>> clauses, watches;
    vector<int> unit, trail, bits, reason;
    vector<bool> seen, selected;
    int lit(int x) const {return x<0?-bits[-x]:bits[x];}
    void premise(int i) {
        if (i<0) return;
        if (i>=stop) throw runtime_error("noncausal premise");
        selected[i]=true;
        for(int x:clauses[i]) seen[abs(x)]=true;
    }
    void explain() {
        for(auto it=trail.rbegin();it!=trail.rend();++it) {
            int v=abs(*it);
            if(seen[v]) premise(reason[v]);
            seen[v]=false;
        }
    }
    bool imply(int x,int source) {
        if(lit(x)==1) return true;
        if(lit(x)==-1) {
            premise(source);
            seen[abs(x)]=true;
            explain();
            return false;
        }
        bits[abs(x)]=x<0?-1:1;
        reason[abs(x)]=source;
        trail.push_back(x);
        return true;
    }
    bool propagate(int x) {
        vector<int> &ids=watches[x+vars];
        for(size_t j=0;j<ids.size();) {
            int i=ids[j];
            if(i>=stop){ids[j]=ids.back();ids.pop_back();continue;}
            auto &c=clauses[i];
            if(c[1]==x)swap(c[0],c[1]);
            if(c[0]!=x)throw runtime_error("bad watch");
            if(lit(c[1])>0){++j;continue;}
            size_t k=2;
            while(k<c.size()&&lit(c[k])<0)++k;
            if(k==c.size()){
                if(!imply(c[1],i))return false;
                ++j;
            }else{
                swap(c[k],c[0]);
                watches[c[0]+vars].push_back(i);
                ids[j]=ids.back();ids.pop_back();
            }
        }
        return true;
    }
    bool conflict(int current) {
        stop=current;
        for(int x:trail)bits[abs(x)]=0;
        trail.clear();
        for(int i:unit) {
            if(i>=stop)break;
            if(!imply(clauses[i][0],i))return true;
        }
        for(int x:clauses[stop])if(!imply(-x,-1))return true;
        for(size_t p=0;p<trail.size();++p)if(!propagate(-trail[p]))return true;
        return false;
    }
public:
    Slice(int n,int m):vars(n),original(m),watches(2*n+1),bits(n+1),reason(n+1),seen(n+1){}
    void add(vector<int> c) {
        int i=static_cast<int>(clauses.size());
        if(c.size()==1)unit.push_back(i);
        if(c.size()>=2)for(int j=0;j<2;++j)watches[c[j]+vars].push_back(i);
        clauses.push_back(move(c));
        selected.push_back(false);
    }
    void reduce() {
        int last=static_cast<int>(clauses.size())-1;
        if(last<original||!clauses[last].empty())throw runtime_error("missing final clause");
        selected[last]=true;
        for(int i=last;i>=original;--i) {
            if(selected[i]&&!conflict(i))throw runtime_error("cannot slice a non-RUP inference");
        }
        for(int i=original;i<=last;++i)if(selected[i]) {
            for(int x:clauses[i])cout<<x<<' ';
            cout<<"0\n";
        }
    }
};
int main(){
    ios::sync_with_stdio(false);cin.tie(nullptr);
    string p,cnf;int n,m;
    if(!(cin>>p>>cnf>>n>>m)||p!="p"||cnf!="cnf"||n<=0||m<=0)return 2;
    Slice slicer(n,m);
    vector<int> clause;
    int x;
    while(cin>>x) {
        if(x>n||x< -n)return 3;
        if(x)clause.push_back(x);
        else{slicer.add(move(clause));clause.clear();}
    }
    if(!clause.empty())return 4;
    slicer.reduce();
}
