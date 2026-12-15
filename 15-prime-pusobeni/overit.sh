#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B meze.py
python3 -B kapacita.py
python3 -B kontrola.py
