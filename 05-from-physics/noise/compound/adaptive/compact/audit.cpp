// Second implementation. No optimization, no Python-derived supports or scheduling assumptions.
#include <algorithm>
#include <array>
#include <bit>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <set>
#include <string>
#include <vector>
#ifdef NDEBUG
#error Assertions required
#endif
using namespace std;
constexpr int count_values = 32769, read_limit = 6;
using Support = array<vector<int>, 60>;

Support measurements(const string &file) {
    ifstream in(file);
    string s;
    getline(in, s);
    assert(s == "tmin,address,after_relax_in_i_order");
    array<set<int>, 60> raw;
    set<int> addresses;
    while (getline(in, s)) {
        auto first = s.find(','), second = s.find(',', first + 1);
        int target = stoi(s.substr(0, first)), addr = stoi(s.substr(first + 1, second - first - 1));
        assert(addr >= 0 && target == addr % 60 && addresses.insert(addr).second);
        string bytes = s.substr(second + 1);
        assert(bytes.size() == 32);
        for (size_t j = 0; j < bytes.size(); j += 2) {
            int y = stoi(bytes.substr(j, 2), nullptr, 16);
            assert(0 <= y && y < 65);
            raw[target].insert(y);
        }
    }
    assert(addresses.size() == 1024);
    Support a;
    for (int x = 0; x < 60; x++) {
        assert(!raw[x].empty());
        a[x].assign(raw[x].begin(), raw[x].end());
    }
    return a;
}

struct Reader {
    struct Request {
        uint32_t base;
        uint16_t kind, address;
    };
    uint32_t width;
    vector<array<uint8_t, 65>> classify;
    vector<Request> steps;
    vector<int32_t> next;
    vector<vector<uint8_t>> data;

    explicit Reader(const string &file) {
        static_assert(endian::native == endian::little && sizeof(Request) == 8);
        ifstream f(file, ios::binary);
        f.exceptions(ios::failbit | ios::badbit);
        auto get = [&](auto &x) { f.read(reinterpret_cast<char *>(&x), sizeof(x)); };
        uint32_t r, n, l;
        get(width);
        get(r);
        get(n);
        get(l);
        assert(width > 0 && width <= 1024 && r > 0 && r < 1000 && n > 0 && n <= 2000000 && l > 0 &&
               l <= 20000000);
        classify.resize(r);
        steps.resize(n);
        next.resize(l);
        data.resize(count_values);
        for (auto &rule : classify)
            get(rule);
        for (auto &step : steps)
            get(step);
        for (auto &dest : next)
            get(dest);
        for (auto &row : data) {
            row.resize(width);
            f.read(reinterpret_cast<char *>(row.data()), width);
            for (auto x : row)
                assert(x == 255 || x < 60);
        }
        assert(f.peek() == EOF);
    }

    // Every actual index follows one of the checked branches. Combine equal
    // destinations only after matching the readout with this actual device.
    uint64_t routes(int ptr, int expected, const Support &channel, array<int, read_limit> &path,
                    int depth = 0) const {
        if (ptr < 0)
            return ptr == -1 - expected;
        if (depth == read_limit || size_t(ptr) >= steps.size())
            return 0;
        auto r = steps[ptr];
        if (r.address >= width || r.kind >= classify.size())
            return 0;
        if (find(path.begin(), path.begin() + depth, r.address) != path.begin() + depth)
            return 0;
        path[depth] = r.address;
        auto target = data[expected][r.address];
        if (target >= 60)
            return 0;
        array<pair<int, int>, 65> groups{};
        int used = 0;
        for (int y : channel[target]) {
            auto b = classify[r.kind][y];
            if (b == 255 || size_t(r.base) + b >= next.size())
                return 0;
            auto to = next[r.base + b];
            int i = 0;
            while (i < used && groups[i].first != to)
                i++;
            if (i == used)
                groups[used++] = {to, 0};
            groups[i].second++;
        }
        uint64_t total = 0;
        for (int i = 0; i < used; i++) {
            auto [dest, times] = groups[i];
            auto sub = routes(dest, expected, channel, path, depth + 1);
            if (!sub)
                return 0;
            total += sub * times;
        }
        return total;
    }

    // The code a caller actually needs after synthesis.
    template <class Sensor> int read(Sensor observe) const {
        int id = 0;
        for (int i = 0; i < read_limit; i++) {
            auto [base, kind, pos] = steps.at(id);
            const int y = observe(pos);
            auto branch = classify.at(kind).at(y);
            if (branch == 255)
                throw runtime_error("unmodeled observation");
            id = next.at(base + branch);
            if (id < 0) {
                if (id < -count_values)
                    throw runtime_error("unmodeled path");
                return -1 - id;
            }
        }
        throw runtime_error("read budget exhausted");
    }
};

int main(int argc, char **argv) {
    if (argc != 4) {
        cerr << "usage: audit READER CHIP1.CSV CHIP2.CSV\n";
        return 2;
    }
    Reader r(argv[1]);
    cout << "reader table bytes " << 65 * r.classify.size() + 8 * r.steps.size() + 4 * r.next.size()
         << " writer table bytes " << count_values * r.width
         << " excluding code, header and scratch\n";
    for (int c = 0; c < 2; c++) {
        auto s = measurements(argv[2 + c]);
        uint64_t total = 0;
        int maximum = 0;
        array<int, read_limit> path{};
        for (int m = 0; m < count_values; m++) {
            uint64_t ways = r.routes(0, m, s, path);
            assert(ways > 0);
            total += ways;
            int calls = 0;
            auto sensor = [&](int a) {
                auto &levels = s.at(r.data.at(m).at(a));
                calls++;
                return levels[(m + calls * 7) % levels.size()];
            };
            assert(r.read(sensor) == m);
            maximum = max(maximum, calls);
        }
        assert(maximum == read_limit);
        cout << "device " << c + 1 << " messages " << count_values << " distinct readout sequences "
             << total << " max probes " << maximum << "\n";
        // Deliberately break a reachable edge and remove an essential target.
        auto first = r.steps.front();
        auto &x = r.data[0][first.address];
        auto saved = x;
        auto &dest = r.next[first.base + r.classify[first.kind][s.at(x).front()]];
        int old = dest;
        dest = -2;
        assert(!r.routes(0, 0, s, path));
        dest = old;
        x = 255;
        assert(!r.routes(0, 0, s, path));
        x = saved;
        assert(r.routes(0, 0, s, path));
    }
    // Canonical snapshot sets all unassigned positions to target zero.
    vector<int> changes;
    for (int m = 1; m < count_values; m++) {
        int d = 0;
        for (uint32_t i = 0; i < r.width; i++) {
            auto val = [](int v) { return v == 255 ? 0 : v; };
            d += val(r.data[m - 1][i]) != val(r.data[m][i]);
        }
        assert(d > 0);
        changes.push_back(d);
    }
    sort(changes.begin(), changes.end());
    cout << "consecutive changes min upper-median max " << changes[0] << ' '
         << changes[changes.size() / 2] << ' ' << changes.back() << " total "
         << accumulate(changes.begin(), changes.end(), 0LL) << "\n";
    cout << "PASS both chips, full support tree, two negative controls per chip\n";
}
