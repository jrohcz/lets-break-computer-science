#!/bin/sh
set -eu
cd "$(dirname "$0")"
python3 -B certificate.py
python3 -B rigidity.py
python3 -B waves.py
