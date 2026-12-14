#pragma once
#include <cstdint>
#include <cstddef>
using Word = std::uint64_t;
constexpr std::size_t people = 32768, words = people / 64;
using Count = std::uint32_t;
struct Page { Word busy[words]; };
static_assert(sizeof(Page) == 4096);
extern "C" Count direct(const Page&);
extern "C" Count views(const Page&);
extern "C" Count copied(const Page&, Page&);
extern "C" Count range_loop(const Page&);
