#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B pack.py "$work/layout.json.gz"
python3 -B memory.py "$work/layout.json.gz"
