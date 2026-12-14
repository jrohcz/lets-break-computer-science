#!/bin/sh
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -f "$tmp/live.o" "$tmp/live.bin"; rmdir "$tmp"' EXIT
as --32 live.S -o "$tmp/live.o"
ld -m elf_i386 -Ttext 0x7c00 --oformat binary "$tmp/live.o" -o "$tmp/live.bin"
test "$(wc -c < "$tmp/live.bin")" = 512
test "$(od -An -tx1 -j510 "$tmp/live.bin" | tr -d '[:space:]')" = '55aa'
nm -n "$tmp/live.o" > symbols.txt
objdump -dr -M i8086,intel --stop-address=0x$(awk '$3=="n1"{print $1}' symbols.txt) "$tmp/live.o" | sed "s|$tmp/live.o|live.o|g" > disassembly.txt
if grep -E '[[:space:]](pusha?|popa?)[[:space:]]' disassembly.txt; then exit 1; fi
cp "$tmp/live.bin" live.bin
sha256sum live.bin
