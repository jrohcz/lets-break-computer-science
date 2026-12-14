#include "count.hpp"
#include <bit>
#include <cstring>
#include <span>
#include <ranges>

extern "C" Count direct(const Page& page) {
    Count n = 0;
    for (std::size_t i = 0; i < words; ++i)
        n += std::popcount(~page.busy[i]);
    return n;
}

namespace {
auto calendar_view(const Page& page) {
    return std::span{page.busy};
}
auto free_masks(auto input) {
    return input | std::views::transform([](Word busy) { return ~busy; });
}
auto population(auto input) {
    return input | std::views::transform([](Word mask) { return std::popcount(mask); });
}
Count total(auto input) {
    Count n = 0;
    for (auto v : input) n += v;
    return n;
}
}

extern "C" Count views(const Page& page) {
    return total(population(free_masks(calendar_view(page))));
}

// The caller may use the snapshot afterwards. It stays in one reusable buffer.
extern "C" Count copied(const Page& page, Page& snapshot) {
    std::memcpy(&snapshot, &page, sizeof page);
    return direct(snapshot);
}

extern "C" Count range_loop(const Page& page) {
    Count n = 0;
    for (Word w : page.busy) n += std::popcount(~w);
    return n;
}
