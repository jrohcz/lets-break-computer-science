#!/usr/bin/env bash
set -eu
mkdir -p build
for name in shift binary gray orbit tuned gated; do
  yowasp-yosys -q -p "read_verilog $name.v; synth_ice40 -nobram -top top -json build/$name.json" >build/$name.log 2>&1 || { tail build/$name.log; exit 1; }
done
