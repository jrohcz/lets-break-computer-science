#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sed '/^struct Images {/,$d' ../scale.cpp > "$work/scale_types.hpp"
g++ -I"$work" -std=c++20 -O3 -march=native -mbmi2 -Wall -Wextra -Wpedantic -Werror experiment.cpp -o "$work/bench"
taskset -c "${CPU:-2}" "$work/bench" "$@"
