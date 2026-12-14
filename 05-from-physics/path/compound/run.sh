#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B schedule.py > "$work/schedule.txt"
cmp schedule.txt "$work/schedule.txt"
python3 -B ../prepare.py "$work"
python3 -B derive.py > "$work/mixed.hpp"
g++ -std=c++20 -O3 -march=native -Wall -Wextra -Wpedantic -Werror -I"$work" replay.cpp -o "$work/replay"
(cd "$work" && ./replay)
if test -f hist.csv
then
    cmp "$work/hist.csv" hist.csv
fi
if test -n "${SAVE_DIR:-}"
then
    cp "$work/hist.csv" "$SAVE_DIR"
fi
