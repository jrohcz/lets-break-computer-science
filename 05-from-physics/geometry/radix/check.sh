#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B arithmetic.py
python3 -B triangle.py
python3 -B ternary.py
