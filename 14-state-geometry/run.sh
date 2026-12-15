#!/usr/bin/env bash
# Full offline replay against the archived mapping by default.
set -euo pipefail
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [ "$#" -gt 1 ] || { [ "$#" -eq 1 ] && [ "$1" != "--map" ]; }; then
    echo 'Usage: bash run.sh [--map]' >&2
    exit 2
fi
python3 -c 'import sys; sys.exit("Run without -O to keep all assertions") if not __debug__ else None'
sha256sum -c PLAN.sha256
mkdir -p rtl build reports results
if [ "${1:-}" = "--map" ]; then
    bash map.sh
else
    python3 relief.py
    python3 interface.py
    python3 local_read.py
    python3 ring.py --generate
    python3 focus.py
    python3 cells.py
fi
python3 sweep.py "$@"
for stage in geometry five line_theorem circle_bound rigidity substance settle envelope wave wavefront short_axes relief_logic check_logic check_local check_focus ring junction junction_logic ember_eval \
             channel physics billing challenges stress hard_limits aliases \
             local_cost frontiers capture elastic passage strict duel focus_cost best_focus demand \
             transition wave_cost compact wave_lab \
             web_checks local_lab duel_lab focus_lab lab audit; do
    echo
    echo "=== $stage ==="
    python3 "$stage.py"
done
