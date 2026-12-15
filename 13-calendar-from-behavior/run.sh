#!/usr/bin/env bash
# Run in a scratch copy. Pass --map to rebuild with the pinned tools.
set -eu
cd "$(dirname "$0")"
sha256sum -c PLAN.sha256
python3 discover.py
python3 proof.py
if [[ ${1:-} == --map ]]; then
    bash synth.sh
    bash route.sh
fi
python3 verify.py
python3 negative_tests.py
python3 summarize.py
cmp expected.csv results.csv
python3 lab.py
