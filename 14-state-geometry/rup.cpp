// Verify a RUP refutation. Only the standard C++17 library is needed.
// Each new clause must follow by unit propagation after negating its literals.
// The input starts with a DIMACS CNF, followed directly by the proof.
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;

class Checker {
    int vars;
    vector<vector<int>> clauses, watches;
    vector<int> units, trail, values;

    int val(int lit) const {return lit>0?values[lit]:-values[-lit];}
    bool enqueue(int a) {
        if (val(a)!=0) return val(a)>0;
        values[abs(a)]=(a>0?1:-1);
        trail.push_back(a);
        return true;
    }
    bool propagate(int false_lit) {
        vector<int>& ids=watches[false_lit+vars];
        for (size_t i=0;i<ids.size();) {
            int id=ids[i];
            auto& clause=clauses[id];
            if (clause[1]==false_lit) swap(clause[0],clause[1]);
            if (clause[0]!=false_lit) throw runtime_error("corrupt watch list");
            if (val(clause[1])>0) {++i;continue;}
            size_t j=2;
            while (j<clause.size() && val(clause[j])<0) ++j;
            if (j==clause.size()) {
                if (!enqueue(clause[1])) return false;
                ++i;
            } else {
                swap(clause[0],clause[j]);
                watches[clause[0]+vars].push_back(id);
                ids[i]=ids.back();
                ids.pop_back();
            }
        }
        return true;
    }
public:
    explicit Checker(int n):vars(n),watches(2*n+1),values(n+1){}
    void add(vector<int> clause) {
        if (clause.empty()) throw runtime_error("unexpected empty clause");
        int id=static_cast<int>(clauses.size());
        clauses.push_back(clause);
        if (clause.size()==1) units.push_back(clause[0]);
        else {
            for (int i=0;i<2;++i) watches[clause[i]+vars].push_back(id);
        }
    }
    bool contradicted(const vector<int>& clause) {
        for (int lit:trail) values[abs(lit)]=0;
        trail.clear();
        for (int lit:units) if (!enqueue(lit)) return true;
        for (int lit:clause) if (!enqueue(-lit)) return true;
        for (size_t i=0;i<trail.size();++i)
            if (!propagate(-trail[i])) return true;
        return false;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string p,cnf;
    int n,m;
    if (!(cin>>p>>cnf>>n>>m) || p!="p" || cnf!="cnf" || n<=0 || m<=0) return 2;
    Checker check(n);
    int additions=0;
    for (int row=0;;++row) {
        if (!(cin>>ws) || !cin.good()) return 3;
        vector<int> clause;
        int x;
        while (true) {
            if (!(cin>>x) || x < -n || x > n) return 4;
            if (!x) break;
            clause.push_back(x);
        }
        if (row<m){
            if (clause.empty()) return 5;
            check.add(clause);
        } else {
            if (!check.contradicted(clause)){
                cerr<<"RUP failure at proof line "<<row-m+1<<endl;
                return 6;
            }
            ++additions;
            if (clause.empty()) {
                cin>>ws;
                if (!cin.eof()) return 7;
                cout<<additions<<"\n";
                return 0;
            }
            check.add(clause);
        }
    }
}
