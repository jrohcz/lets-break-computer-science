#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sed '/^int main(/,$d' ../scale.cpp > "$work/scale_types.hpp"
g++ -I"$work" -std=c++20 -O3 -march=native -mbmi2 -Wall -Wextra -Wpedantic -Werror pages.cpp -o "$work/pages"
taskset -c "${CPU:-2}" "$work/pages" "$@"
