#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B plan.py > "$work/levels.csv" 2> "$work/choices.txt"
cmp levels.csv "$work/levels.csv"
cmp choices.txt "$work/choices.txt"
python3 -B prepare.py "$work"
g++ -std=c++20 -O3 -march=native -Wall -Wextra -Wpedantic -Werror -I"$work" tree.cpp -o "$work/tree"
(cd "$work" && ./tree)
for b in 2 5
do
    if test -f "hist$b.csv"
    then
        cmp "$work/hist$b.csv" "hist$b.csv"
    fi
    if test -n "${SAVE_DIR:-}"
    then
        cp "$work/hist$b.csv" "$SAVE_DIR"
    fi
done
