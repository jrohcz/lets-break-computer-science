#!/usr/bin/env bash
set -eu
mkdir -p build
if [ "$#" -eq 0 ]; then set -- shift binary gray orbit tuned gated; fi
for design in "$@"; do
    for seed in 19 41 73; do
      base=build/$design-$seed
      yowasp-nextpnr-ice40 --hx8k --package ct256 --seed "$seed" --freq 10 --pcf-allow-unconstrained --json build/"$design".json --report "$base".json >"$base".log 2>&1 || { tail "$base".log; exit 1; }
    done
done
