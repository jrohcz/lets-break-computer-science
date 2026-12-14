#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for file in arrange audit; do
    g++ -std=c++20 -O3 -Wall -Wextra -Wpedantic -Werror "$file.cpp" -o "$work/$file"
done
test "$#" -gt 0 || set -- 4
for sample in first second; do
    echo "$sample"
    if test "$sample" = first; then
        python3 -B export.py > "$work/shapes"
    else
        python3 -B export.py second.json.gz second-layout.json.gz > "$work/shapes"
    fi
    for mode; do
        "$work/arrange" "$mode" "$work/table" < "$work/shapes"
        "$work/audit" "$work/table" ../../../../rram/chip1.csv ../../../../rram/chip2.csv
    done
done
