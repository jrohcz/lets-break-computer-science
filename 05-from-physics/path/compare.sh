#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B prepare.py "$work"
g++ -DLOCALITY -std=c++20 -O3 -march=native -Wall -Wextra -Wpedantic -Werror -I"$work" tree.cpp -o "$work/compare"
(cd "$work" && ./compare)
