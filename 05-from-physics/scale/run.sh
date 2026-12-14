#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
g++ -std=c++20 -O3 -march=native -Wall -Wextra -Wpedantic -Werror scale.cpp -o "$work/scale"
taskset -c "${CPU:-2}" "$work/scale" check >&2
if [ "${1:-}" = check ]; then exit 0; fi
taskset -c "${CPU:-2}" "$work/scale"
