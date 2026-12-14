#!/bin/sh
set -eu
cd "$(dirname "$0")"
path=${1:-run}
mkdir "$path"
cpu=${CPU:-$(python3 -c 'import os; print(min(os.sched_getaffinity(0)))')}
sha256sum -c before-test.sha256
sh compile.sh "$path/experiment"
taskset -c "$cpu" "$path/experiment" train > "$path/train.csv"
python3 select_design.py "$path/train.csv" > "$path/frozen.json"
sha256sum "$path/frozen.json"
taskset -c "$cpu" "$path/experiment" test > "$path/test.csv"
python3 report.py "$path"
