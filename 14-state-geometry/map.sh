#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
mkdir -p rtl results build reports
python3 interface.py
python3 relief.py
python3 local_read.py
python3 ring.py --generate
python3 focus.py
python3 cells.py
if [ "$#" -eq 0 ]; then set -- ref13 B11 P3 P4 P8 C4 C8 Mix Rotor Relief local_B11 local_P3 local_P4 local_P8 local_C4 local_C8 local_Mix local_Rotor local_Sektor local_Sektor4 Ring11 focus_BB focus_BQ focus_BR focus_QB focus_QQ focus_QR focus_RB focus_RQ focus_RR TubeFirst TubeMiddle TubeLast TubeGrant; fi
for d in "$@"; do
  yowasp-yosys -q -p "read_verilog rtl/$d.v; synth_ice40 -nobram -top top -json build/$d.json" > "build/$d.log" 2>&1 || { cat "build/$d.log"; exit 1; }
  for seed in 19 41 73; do
    base=reports/$d-$seed
    yowasp-nextpnr-ice40 --hx8k --package ct256 --seed "$seed" --freq 10 --pcf-allow-unconstrained --json build/"$d".json --report "$base".json >"$base".log 2>&1 || { tail "$base".log; exit 1; }
  done
  echo "$d routed"
done
