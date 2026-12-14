#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for m in durable cut; do
    set --
    if [ "$m" = cut ]; then set -- --defsym TEST_CUT=1; fi
    as --32 "$@" durable.S -o "$work/$m.o"
    ld -m elf_i386 -Ttext 0x7c00 --oformat binary "$work/$m.o" -o "$m.bin"
    nm -n "$work/$m.o" > "$m.sym"
    test "$(wc -c < "$m.bin")" = 1536
    test "$(od -An -tx1 -j510 -N2 "$m.bin" | tr -d '[:space:]')" = '55aa'
    sha256sum "$m.bin"
    grep -E ' (boot_used|used)$' "$m.sym"
done
