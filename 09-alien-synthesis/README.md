# 09 | Three wins that disappear when you rewrite the C

On a physical ESP32-C3, the shortest synthesized sequence for a wrapping
sequence-number comparison took **2 incremental cycles versus 6** for Clang
19.1.7 at `-O3`. Then we changed one line of C. Clang tied it.

On a separate ESP8266EX, the fastest tested loop drew and sent **111.67
full frames/s** to a 128 x 64 OLED. This is an acknowledged write rate,
not a measurement of how many frames reached someone's eye.

## Race 1: the source matters

[Compiled functions](kernels.c) | [Search trace](search.txt) |
[Disassembly and actual counter samples](race.txt)

Clang via Zig 0.14.1, generic RV32I, no compressed instructions, frame
pointer omitted. Not a GCC result. The five kernels were selected after
inspecting compiler output, not randomly sampled. Columns are Clang then
synthesis. Bytes exclude the common return. Speed is the ratio of
incremental cycles; the last column includes the loop.

| Operation | Bytes | Cycles | Speed | Cycles with loop |
|:--|--:|--:|--:|--:|
| Modular ordering | 24 / 8 | 6 / 2 | 3x | 12 / 8 |
| Floor midpoint | 24 / 16 | 6 / 4 | 1.5x | 12 / 10 |
| Busy low slots | 16 / 12 | 4 / 3 | 4/3x | 10 / 9 |
| Clamp, x = 7 | 12 / 16 | 4 / 4 | 1x | 10 / 10 |
| Clamp, x = 256 | 12 / 16 | 3 / 4 | 0.75x | 9 / 10 |
| Reflected CRC bit | 20 / 20 | 5 / 5 | 1x | 11 / 11 |

Every winning case also got a second C implementation. **All three
controls matched the synthesized size and time.** For ordering, test
whether the wrapped difference interpreted as signed is positive. Equality
and exactly half a turn both give false. For the midpoint, just widen the
sum before shifting: the compiler finds the carry-safe four-word idiom.
For the slot mask, write `x & ~(x + 1)`. The solver instead found
`(x | (x + 1)) - (x + 1)`: subtracting the subset of bits already in
the successor leaves exactly the trailing ones of x, even at wraparound.

The clamp lost on size and on the fall-through path. The search did not
allow branches, but Clang could use one. CRC used a different sign mask
at equal cost. These experiments show missed rewrites in specific source
forms, not a general advantage over a compiler.

### What was proved

[search.py](search.py) tries increasing lengths of straight-line programs.
Each slot selects an operation from its kernel's explicit menu and sources
from zero, inputs or earlier results. Immediates are fixed by the menu.
Dead results and reversed commutative duplicates need not be searched.
Z3 fits examples, then looks for any 32-bit input violating the spec and
adds that counterexample if it finds one. UNSAT on even a subset of inputs
rules out that length. UNSAT on the final inequality proves equivalence for
all inputs (including both words for binary functions). Trace columns:
kernel, length, verdict, added examples, host seconds, program.

**Minimum only within each menu**, not the entire ISA or a cycle minimum.
The broader union of menus plus two shifts returned unknown at CRC depth
four with a two-second budget. That is not a lower bound. The narrow menu
ruled out four and found five. Timing and equal-length choices may vary.

[race.py](race.py) independently decodes the timed words from assembler
output and linked ELF symbols, sharing the operation semantics with the
search. It checks both implementations and the controls against the same
spec, including both paths of the forward branch. It rejects a deliberately
wrong constant output spec. This trusts the decoder and semantics and
does not formally verify the harness, C language or physical chip.

### What was timed

The [08 monitor](../08-proof-carrying-silicon/) reads the C3 machine
performance counter **MPCCR, CSR 0x7E2**, configured for cycles, not the
standard mcycle CSR at 0xB00. It brackets register setup, privilege changes,
the entire SRAM payload and trap entry, not serial transport. Clock estimate
160.034 MHz. No flash writes. The final run checked 306 executions including
15 test pairs per variant and empty loop, return values, authentication,
trap, protection state and canary.

Each iteration reloads the same two words, decrements a counter, runs the
inlined body and branches. A branch to the stripped return lands on the
loop branch. For each timed input, three pairs of 1 and 1001 iterations
gave identical readings across repeats. Subtract the short count from the
long one and divide by 1000. The empty loop costs (6050 - 50)/1000 = 6.
For ordering, (8052 - 52)/1000 = 8 versus (12056 - 56)/1000 = 12.
That is **1.5x including the loop**. Subtracting six estimates the marginal
cost in this harness, not isolated instruction latency or application speed.

## Race 2: can the bus carry 60 frames/s?

[RAM firmware](oled.c) | [Loader](oled.py) | [UART capture](oled.txt)

IdeaSpark ESP8266EX, 26 MHz crystal, nominal 80 MHz CPU, SDA GPIO12,
SCL GPIO14. The firmware reuses the boot and GPIO code from 06, with no
SDK, graphics library, floating point or flash write. Horizontal addressing
wraps after eight pages. Each transaction sends the address, control byte
and 1024 bytes of moving stripes. At nine clocks per byte even an ideal
400 kHz bus tops out at **43.32 full writes/s**. Sixty needs at least
554,040 clocks/s. This experiment runs beyond the SSD1306's 400 kHz
specification. Do not rely on that margin on other boards.

Each fast setting first requires a NACK at unused address 0x3D, then an
ACK for every byte at 0x3C. Open-drain GPIO, SCL readback and timeout
remain enabled. No missing ACK or failed probe stopped this sweep.

| Delay loop count per half bit | Frames | Frames/s including draw |
|:--|--:|--:|
| 06 conservative routine (99 sentinel) | 8 | 9.76 |
| 32 | 64 | 21.18 |
| 16 | 64 | 35.04 |
| 8 | 64 | 52.08 |
| 4 | 64 | 68.81 |
| 2 | 64 | 81.97 |
| 1 | 64 | 90.64 |
| 0 | 512 | 111.67 |

UART fields: gap, frames, summed transfer cycles, total loop cycles,
status, host interval in seconds. Use 80 million times frames divided by
total CCOUNT ticks. Last row: 366,791,710 ticks, or 4.585 s; host interval
4.5956 s includes a 10 ms pause. Transfer alone took 361,534,464 ticks:
116,014 payload bytes/s or about 1.046 million equivalent bus clocks/s
including transaction overhead. Not a scope reading. No optical test,
pixel readback, tear check or absolute hardware ceiling. An ACK cannot
prove data integrity. The comparison is with 06, not an SDK benchmark.

## Reproduce from this directory

Use a fresh Python environment with assertions enabled. Keep the existing
08 monitor running on the C3. Set the two port variables to the corresponding
boards. The display test assumes an isolated onboard panel and resets the
ESP8266; use the LX106 GCC 10.3 toolchain from the
[06 build notes](../06-polymorphic-device/firmware/README.md).

```sh
python -m pip install -r ../08-proof-carrying-silicon/requirements.txt pyelftools==0.32 ziglang==0.14.1
export PATH="$(python -c 'import ziglang, pathlib; print(pathlib.Path(ziglang.__file__).parent)'):$PATH"
make check                       # offline, saved solutions
python search.py                 # regenerate solutions.json
make check
python race.py --port "$C3_PORT"

make build/oled.bin
python oled.py --port "$OLED_PORT"
python -m esptool --chip esp8266 --port "$OLED_PORT" verify_flash 0 ../06-polymorphic-device/firmware/receiver.bin
```

The ROM loader executes from RAM and requests sleep after display shutdown.
Reset returns to the installed firmware. On the bench the 2640-byte
receiver matched flash at zero both before and after the experiment.
