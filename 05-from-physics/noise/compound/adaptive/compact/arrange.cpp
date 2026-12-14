#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <limits>
#include <numeric>
#include <string>
#include <vector>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace std;
using B = uint8_t;
using I = int;
constexpr I R = 65, W = 1024, X = -2000000000;
B dev[60][R];

// A template slot prescribes one target and a continuation for each compatible branch.
struct Step {
    I branch, rank;
    B allowed;
};
struct Slot {
    I target;
    B bits;
    vector<Step> steps;
};
struct Pattern {
    I depth;
    vector<Slot> slots;
    vector<I> children;
    array<I, R> edge;
};
struct Query {
    I message, rank;
    B chips;
};
struct Decision {
    I pattern, pos;
    vector<I> next;
};
vector<Pattern> shapes;
vector<Decision> program;
vector<array<B, W>> words;
I N, width = 0;
array<I, W> occupied{};
int mode = 0;
array<I, 32769> loadcount{}, obligations{};
array<long long, 7> nodecount{}, branches{}, active{};
long long references = 0;
void input() {
    I n;
    cin >> N >> n;
    assert(cin && N == 32769 && n > 0);
    for (I c : {0, 1})
        for (I x = 0; x < 60; x++) {
            string s;
            cin >> s;
            assert(s.size() == R);
            for (I y = 0; y < R; y++)
                if (s[y] == '1')
                    dev[x][y] |= 1 << c;
        }
    shapes.resize(n);
    for (I t = 0; t < n; t++) {
        auto &p = shapes[t];
        I nr, nb;
        cin >> p.depth >> nr >> nb;
        assert(1 <= p.depth && p.depth <= 6 && nb > 0 && nb <= 65);
        for (I i = 0; i < nr; i++) {
            I slot, len;
            cin >> slot >> len;
            assert(slot >= 0 && slot < 180 && len > 0);
            p.slots.insert(p.slots.end(), len, Slot{slot % 60, B(1 + slot / 60), {}});
        }
        for (I &i : p.edge) {
            cin >> i;
            assert(i >= -1 && i < nb);
        }
        p.children.resize(nb);
        for (I j = 0; j < nb; j++) {
            I child, k;
            cin >> child >> k;
            assert(-1 <= child && child < t);
            p.children[j] = child;
            assert((child < 0 && k == 1) || (child >= 0 && k == I(shapes[child].slots.size())));
            for (I i = 0; i < k; i++) {
                I r;
                cin >> r;
                if (r < 0)
                    continue;
                auto &u = p.slots.at(r);
                B possible = 0;
                for (I y = 0; y < R; y++)
                    if (p.edge[y] == j)
                        possible |= dev[u.target][y];
                possible &= u.bits;
                if (possible)
                    u.steps.push_back(Step{j, i, possible});
            }
        }
        assert(cin);
    }
    words.resize(N);
    for (auto &a : words)
        a.fill(255);
}

// Reuse a position iff all assigned targets for the surviving messages agree.
I choose(const vector<Query> &qs, const Pattern &p) {
    I best = -1, score = -1;
    for (I col = 0; col < width; col++) {
        if (occupied[col])
            continue;
        I used = 0;
        bool ok = true;
        for (auto q : qs) {
            B x = words[q.message][col];
            if (x != 255) {
                if (x != p.slots[q.rank].target) {
                    ok = false;
                    break;
                }
                used++;
            }
        }
        if (ok && used > score) {
            best = col;
            score = used;
            if (!mode || score == I(qs.size()))
                break;
        }
    }
    if (best < 0) {
        assert(width < W);
        best = width++;
    }
    return best;
}

// Pure candidates consume their own slots first. Shared slots can take the overflow.
struct Counts {
    I a, b, c;
    I total() const { return a + b + c; }
    void add(I bits, I val = 1) {
        if (bits == 1)
            a += val;
        else if (bits == 2)
            b += val;
        else
            c += val;
    }
    bool pay(Counts need, Counts &used) const {
        used.a = min(need.a, a);
        used.b = min(need.b, b);
        used.c = need.total() - used.a - used.b;
        return c >= used.c;
    }
    void subtract(Counts u) {
        a -= u.a;
        b -= u.b;
        c -= u.c;
    }
};
struct Capacity {
    array<Counts, 60> caps{};
    array<array<vector<I>, 3>, 60> slots{};
    vector<I> targets;
    Counts all{};
};
vector<Capacity> cap;
void prepare() {
    cap.resize(shapes.size());
    for (I i = 0; i < I(shapes.size()); i++) {
        auto &g = cap[i];
        auto &p = shapes[i];
        for (I j = 0; j < I(p.slots.size()); j++) {
            auto &s = p.slots[j];
            if (!g.caps[s.target].total())
                g.targets.push_back(s.target);
            g.caps[s.target].add(s.bits);
            g.slots[s.target][s.bits - 1].push_back(j);
            g.all.add(s.bits);
        }
    }
}

// The identities of messages of the same kind can be permuted independently at every node.
I rearrange(vector<Query> &qs, I index) {
    auto &g = cap[index];
    auto &p = shapes[index];
    Counts full{};
    for (auto q : qs)
        full.add(q.chips);
    I best = width, score = -1;
    array<Counts, 60> used{};

    // Try each available address. Assigned values must fit within the exact target buckets.
    for (I pos = 0; pos < width; pos++) {
        if (occupied[pos])
            continue;
        Counts vacant = g.all, unknown = full;
        bool ok = true;
        for (auto q : qs) {
            B x = words[q.message][pos];
            if (x == 255)
                continue;
            used[x].add(q.chips);
            Counts assigned;
            if (!g.caps[x].pay(used[x], assigned)) {
                used[x] = {};
                ok = false;
                break;
            }
            unknown.add(q.chips, -1);
        }
        for (I x : g.targets)
            if (used[x].total()) {
                Counts taken;
                g.caps[x].pay(used[x], taken);
                vacant.subtract(taken);
                used[x] = {};
            }
        Counts t;
        if (!ok || !vacant.pay(unknown, t))
            continue;
        I gain = I(qs.size()) - unknown.total();
        if (gain > score) {
            best = pos;
            score = gain;
            if (mode == 2 || score == I(qs.size()))
                break;
        }
    }
    if (best == width) {
        assert(width < W);
        width++;
    }

    // Commit only the chosen local permutation. Fill forced labels before unassigned cells.
    array<array<I, 3>, 60> offset{};
    auto claim = [&](I x, I s) -> I {
        auto &v = g.slots[x][s - 1];
        I &ptr = offset[x][s - 1];
        return ptr < I(v.size()) ? v[ptr++] : -1;
    };
    for (auto &q : qs) {
        I x = words[q.message][best];
        if (x == 255) {
            q.rank = -1;
            continue;
        }
        q.rank = claim(x, q.chips);
        if (q.rank < 0)
            q.rank = claim(x, 3);
        assert(q.rank >= 0);
    }
    array<vector<I>, 3> pool;
    for (I x : g.targets)
        for (I j = 0; j < 3; j++) {
            auto &s = g.slots[x][j];
            pool[j].insert(pool[j].end(), s.begin() + offset[x][j], s.end());
        }
    auto assign = [&](Query &q) {
        I j = q.chips - 1;
        auto &v = pool[j].empty() ? pool[2] : pool[j];
        assert(!v.empty());
        q.rank = v.back();
        v.pop_back();
        assert((q.chips & p.slots[q.rank].bits) == q.chips);
    };

    // Balance the number of programmed positions by offering low-fanout slots to busy messages first.
    if (mode >= 4) {
        vector<Query *> jobs;
        for (auto &q : qs)
            if (q.rank < 0)
                jobs.push_back(&q);
        auto burden = [&](I key) { return loadcount[key] + obligations[key]; };
        stable_sort(jobs.begin(), jobs.end(),
                    [&](Query *a, Query *b) { return burden(a->message) > burden(b->message); });
        auto score = [&](I r) {
            const auto &s = p.slots[r];
            return int(s.steps.size());
        };
        for (auto &v : pool)
            stable_sort(v.begin(), v.end(), [&](I x, I y) { return score(x) > score(y); });
        for (auto *q : jobs)
            assign(*q);
    } else
        for (auto &q : qs)
            if (q.rank < 0)
                assign(q);
    return best;
}

// The writer decides once. A shared message follows all compatible branches on either chip.
I build(I i, vector<Query> &qs) {
    if (qs.empty())
        return X;
    if (qs.size() == 1)
        return -1 - qs[0].message;
    assert(i >= 0);
    const auto &p = shapes[i];
    I pos = mode < 2 ? choose(qs, p) : rearrange(qs, i);
    occupied[pos]++;
    I k = I(program.size());
    program.push_back({i, pos, vector<I>(p.children.size(), X)});
    nodecount[p.depth]++;
    branches[p.depth] += p.children.size();
    active[p.depth] += qs.size();
    vector<vector<Query>> down(p.children.size());
    for (auto q : qs) {
        const auto &s = p.slots[q.rank];
        assert(q.chips && (s.bits & q.chips) == q.chips);
        auto &cell = words[q.message][pos];
        assert(cell == 255 || cell == s.target);
        loadcount[q.message] += cell == 255;
        cell = s.target;
        for (auto m : s.steps) {
            if (mode >= 5 && (m.allowed & q.chips))
                obligations[q.message] += (mode == 5 ? 1 : 1 << (p.depth - 1));
            if (B bits = m.allowed & q.chips)
                down[m.branch].push_back({q.message, m.rank, bits});
        }
    }
    for (I j = 0; j < I(p.children.size()); j++) {
        if (mode >= 5)
            for (auto q : down[j])
                obligations[q.message] -= (mode == 5 ? 1 : 1 << (p.depth - 1));
        I dest = build(p.children[j], down[j]);
        program[k].next[j] = dest;
    }
    occupied[pos]--;
    return k;
}

// Synthesis-side check. The separate audit program rederives supports from the raw compact data.
void verify(I k, I msg, B bits, I remaining) {
    if (k < 0) {
        assert(k == -msg - 1);
        return;
    }
    assert(remaining > 0);
    references++;
    const auto &op = program[k];
    I p = op.pos;
    assert(p < width && !occupied[p]);
    occupied[p]++;
    B x = words[msg][p];
    assert(x < 60);
    const auto &step = shapes[op.pattern];
    array<B, 65> found{};
    B any = 0;
    for (I y = 0; y < R; y++) {
        B possible = dev[x][y] & bits;
        if (!possible)
            continue;
        any |= possible;
        I j = step.edge[y];
        assert(j >= 0);
        found[j] |= possible;
    }
    assert(any == bits);
    for (I j = 0; j < I(op.next.size()); j++)
        if (found[j])
            verify(op.next[j], msg, found[j], remaining - 1);
    occupied[p]--;
}

// Serialize a reader and a programming table. No internal solver state is needed at runtime.
void save(const string &filename) {
    static_assert(endian::native == endian::little && sizeof(int) == 4);
    ofstream out(filename, ios::binary);
    out.exceptions(ios::failbit | ios::badbit);
    auto put = [&](auto x) { out.write(reinterpret_cast<const char *>(&x), sizeof(x)); };
    uint32_t links = 0;
    for (const auto &op : program)
        links += op.next.size();
    put(uint32_t(width));
    put(uint32_t(shapes.size()));
    put(uint32_t(program.size()));
    put(links);
    // Common index-to-branch functions. Readout 255 means invalid.
    for (const auto &p : shapes)
        for (I j : p.edge)
            put(B(j));
    uint32_t offset = 0;
    for (const auto &op : program) {
        assert(op.pos < 65536 && op.pattern < 65536);
        put(offset);
        put(uint16_t(op.pattern));
        put(uint16_t(op.pos));
        offset += op.next.size();
    }
    assert(offset == links);
    for (const auto &op : program)
        for (I v : op.next)
            put(v);
    // Each of the 32,769 rows is an alternative static snapshot.
    for (const auto &row : words)
        out.write(reinterpret_cast<const char *>(row.data()), width);
    out.close();
}
int main(int argc, char **argv) {
    if (argc != 3) {
        cerr << "usage: arrange MODE OUTPUT < exported.txt\n";
        return 2;
    }
    mode = stoi(argv[1]);
    assert(mode >= 0 && mode <= 6);
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    input();
    prepare();
    vector<Query> root;
    for (I i = 0; i < N; i++)
        root.push_back({i, i, 3});
    I id = build(I(shapes.size()) - 1, root);
    assert(id == 0);
    cout << "mode " << mode << " positions " << width << " nodes " << program.size() << endl;
    for (I i = 1; i <= 6; i++)
        cout << i << " nodes " << nodecount[i] << " active " << active[i] << " branches "
             << branches[i] << endl;
    vector<I> sizes;
    uint64_t digest = 14695981039346656037ull;
    for (I i = 0; i < N; i++) {
        assert(!obligations[i]);
        verify(id, i, 3, 6);
        I n = 0;
        for (I j = 0; j < width; j++) {
            B z = words[i][j];
            n += z != 255;
            digest = (digest ^ z) * 1099511628211ull;
        }
        sizes.push_back(n);
    }
    sort(sizes.begin(), sizes.end());
    cout << "assigned min median max " << sizes[0] << ' ' << sizes[N / 2] << ' ' << sizes.back()
         << " total " << accumulate(sizes.begin(), sizes.end(), 0ll) << " references " << references
         << " digest " << hex << digest << dec << endl;
    save(argv[2]);
}
