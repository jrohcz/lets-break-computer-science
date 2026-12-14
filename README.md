# lets-break-computer-science

> Most of the last 70 years of Computer Science above physics is stacked UX for human working memory.
>
> What happens when we move universality from **runtime** to **synthesis time** - compiling human intent directly into minimal, formally verified machines without an OS, apps, or human-readable middle?

## What Is Built Here (Live & Reproducible)

1. **[`00-physics-map/`](00-physics-map/README.md)** - First-principles map of physical computation substrates (`01-physical-substrates.md`), audit of 12 foundational CS & hardware pillars (`02-sacred-assumptions.md`), hostile cross-critiques (`03a`, `03b`), and synthesis.
2. **[`01-delete-the-middle/boot-sector-calendar/`](01-delete-the-middle/boot-sector-calendar/README.md)** - A 512-byte x86 boot-sector meeting calendar (201 B code + 236 B schedule). Boots on real SeaBIOS with zero OS, reads hardware RTC, writes VGA text memory, sets the next alarm, and executes `HLT` (`0.0 mIPS` idle).
3. **[`05-from-physics/`](05-from-physics/README.md)** - Falsifiable math, formal proofs, real-chip reanalyses, and hardware builds:
   - [`live-calendar/`](05-from-physics/live-calendar/README.md) - 512-byte editable x86 calendar with 2 hardware interrupts (RTC + PS/2 keyboard) and zero software register spills, tested in full QEMU.
   - [`durable-calendar/`](05-from-physics/durable-calendar/README.md) - 1,536-byte x86 calendar surviving 25 forced QEMU crashes mid-write across a 13-byte persistent medium, with live schema migration.
   - [`fpga/`](05-from-physics/fpga/README.md) - Synthesized & Z3-verified Verilog RTL (`iCE40 HX8K`, zero CPU, 8x fewer enabled RAM read ports).
   - [`rram/`](05-from-physics/rram/README.md), [`noise/`](05-from-physics/noise/README.md), [`energy/`](05-from-physics/energy/README.md), [`geometry/`](05-from-physics/geometry/README.md), [`one-bit/`](05-from-physics/one-bit/README.md) - Reanalysis of real Ember RRAM chip measurements, 3.44M ICPE memory power scans, adaptive zero-error read proofs, and exact communication/storage bounds.
   - [`laborator.html`](05-from-physics/laborator.html) - Standalone offline Czech interactive lab with 6 experiments.
4. **[`06-polymorphic-device/`](06-polymorphic-device/README.md)** - Polymorphic zero-OS "non-computer" targeting a real **IdeaSpark ESP8266MOD** (Xtensa LX106 + integrated 128x64 OLED):
   - Single **2,640-byte** bare-metal receiver ([`firmware/receiver.bin`](06-polymorphic-device/firmware/receiver.bin)) with no OS, no calendar app, and no network stack.
   - Host synthesizer + **Z3/SMT safety verifier** ([`verify.py`](06-polymorphic-device/verify.py)) proving termination, bounds, and energy/step caps before sending tiny binary micro-machines (32 B code for a 14:00 meeting pulse; 192 B code for a 60s breathing pacer).
   - Offline pixel-exact OLED emulator ([`oled.html`](06-polymorphic-device/oled.html)) + measured comparison against a 119.4 MB Linux/Docker/Python/SQLite/HTTP baseline ([`COMPARISON.md`](06-polymorphic-device/COMPARISON.md)).

## The Honest Boundary

Not everything above physics is expendable UX. Our own experiments and red-team critiques repeatedly confirmed what stays load-bearing even when no human reads the middle:

- **Physical noise & information bounds** (digital restoration, word/cache-line geometry, spatial communication lower bounds).
- **Fault isolation & protocol boundaries** whenever untrusted external inputs enter.
- **Formal verification (Z3 / SMT / proof-carrying code)** - which becomes *more* essential once humans stop reading the implementation.

## Status

Open research playground started December 14, 2026. Every claim is tagged by evidence type (proof, real hardware data, emulation, or measurement) and designed to be falsifiable.
