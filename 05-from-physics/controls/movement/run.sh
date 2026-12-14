#!/bin/sh
# Usage: sh run.sh [output directory]. No network or root rights needed.
set -eu
cd "$(dirname "$0")"
target=${1:-run}
mkdir "$target"
cpu=${CPU:-$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')}
flags="-std=c++20 -Wall -Wextra -Wpedantic -Werror -O3 -march=native -ffunction-sections -fno-ipa-icf"
g++ $flags -c count.cpp -o "$target/count.o"
g++ $flags bench.cpp "$target/count.o" -o "$target/bench"
objdump -dr -M intel "$target/count.o" > "$target/instructions.txt"
for fn in views range_loop direct; do
    objcopy -O binary --only-section=".text.$fn" "$target/count.o" "$target/$fn.code"
done
sha256sum "$target"/*.code
if cmp -s "$target/views.code" "$target/range_loop.code"; then
    echo 'Function bytes match. Check relocations in instructions.txt as well.'
else
    echo 'Different function bytes on this toolchain, see instructions.txt.'
fi
for seed in 1149 3012 8891; do
    echo "Measuring on CPU $cpu with seed $seed"
    taskset -c "$cpu" "$target/bench" "$seed" > "$target/raw-$seed.csv"
done
python3 stats.py "$target"/raw-*.csv > "$target/summary.csv"
cat "$target/summary.csv"
