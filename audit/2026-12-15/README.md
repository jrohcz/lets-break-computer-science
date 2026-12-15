# Two boards, two runs, three claims worth revising

**Evidence audit, 14-15 December 2026** · [Run ledger](#run-ledger) · [Offline checks](#offline-checks)

The second capture changes the answer to a practical question. If a link looks clean once, how much timing margin should we trust? On the ESP8266, a 2 ms spacing passed all 48 symbols on the first run and missed one on the repeat. A rule based on the first run alone would have picked the wrong setting.

The compiler result held up more cleanly. The same three C rewrites tied the synthesized code in both runs. In the spin solver, the hybrid method went from three hits ahead of software to five behind it on the very same graph.

This review compares archived measurements and reruns the offline calculations. It used no attached hardware. The repeat used the same two boards and software as the first sweep. That gives us a test of repeatability on one bench. Independent replication on other hardware remains open.

## Run ledger

Times are local to Prague (CET). Five of the eight scheduled stages finished successfully. A failed stage can leave a useful observation. A missing experiment cannot establish a negative result.

| Start | Stage | What the record supports | Commit |
|---|---|---|---|
| 14 Dec 20:14 | Setup | Photos of the ESP8266 meeting and breathing displays with one receiver image | `85154ad` |
| 21:02 | W1 / 07 | Stopped with a partial prototype. A later bench check reported a failed boot. The review stage removed the uncommitted prototype from the working tree. | None |
| 22:15 | W2 / 08 | Native execution prototype and measurement report committed. See the scope note below. | `4e074ea` |
| 23:30 | W3 / 09 | Five bounded compiler comparisons and eight display settings. The actual comparator was Clang 19.1.7 at `-O3`. | `bdb7ab1` |
| 15 Dec 00:45 | W4 / 10 | Spin solver, clock estimates and two serial links. The pilot stopped early. Corrected runs produced both JSON summaries. | `a420e2b` |
| 02:00 | W5 / 11 | Stopped during preparation. No end-to-end two-board application or radio comparison was measured. | None |
| 03:15 | W6 / 12 | Review and repeat measurements. The repeat tables recovered here supply data previously reported mostly in prose. | `8d3a361` |
| 04:30 | W7 | Stopped during preparation. No completed second version or new demonstration. | None |
| 05:45 | W8 | Synthesis and index. Commit at 05:48, stage finished at 05:49. | `a09bc4f` |
| 07:17 | Briefing | Summary of previous work, with no new measurement. | None |
| 11:24 | Subsequent work | Separate morning follow-up on the ESP32-C3. Excluded from the overnight run count. | `be56a06` |

W1, W5 and W7 each began work and then stopped after a request refusal. The missing stage numbers therefore have different meanings. There is a failed prototype for 07, while 11 is an untested proposal.

**Scope of the hardware claims.** The original 08 and 12 notes describe an unexpected memory protection result on one ESP32-C3 and a subsequent mitigation check. This audit confirms that the reports are in the history. It did not independently test those claims. The records alone cannot settle the cause, establish a new silicon defect, or identify affected products. No finding here establishes device security, a vendor determination or a result for the entire chip family.

## 1. Timing margins changed on the repeat

[First sweep](../../10-beyond-binary-silicon/results/exp2_dual_crystal.json) · [Repeat](repeat/exp2_dual_crystal.json) · [Repeat console output](repeat/exp2_transcript.txt) · [Partial pilot](pilot/c3-timing.txt)

Each cell below counts **wrong symbols / symbols sent**, after the recorded clock correction. The two captures together cover 36 board and setting combinations. Calibration left all 36 symbol error counts unchanged.

| Link | Alphabet | Step | First | Repeat |
|---|---:|---:|---:|---:|
| ESP32-C3 USB | 16 | 100 us | 0/64 | 2/64 |
| ESP32-C3 USB | 16 | 250 us | 0/64 | 0/64 |
| ESP32-C3 USB | 64 | 250 us | 0/32 | 2/32 |
| ESP8266 CH340 | 16 | 2,000 us | 0/48 | 1/48 |
| ESP8266 CH340 | 16 | 4,000 us | 0/32 | 0/32 |

The partial pilot had already seen 7.8% symbol errors at 100 us on the C3. It ended when an alphabet size of 256 did not fit the one-byte field. The timer read and alphabet menu changed before the full sweep. We keep the pilot separate and discard its on-chip timing estimate. The two complete captures are small. A zero in this table means zero errors observed over that particular sample.

### Compare the same setting twice

Choose the smallest tested **16-symbol** step with zero observed errors in **both** runs. This selection uses the measurements themselves. It has no held-out validation.

| Link | Common step | Binary payload bit/s, first / repeat | Timing metric bit/s, first / repeat | Binary divided by timing |
|---|---:|---:|---:|---:|
| ESP32-C3 | 250 us | 5,805,124 / 6,251,646 | 1,547.69 / 1,547.73 | 3,750.8x / 4,039.2x |
| ESP8266 | 4,000 us | 87,751 / 87,580 | 99.42 / 99.41 | 882.6x / 881.0x |

The earlier 405x figure for the ESP8266 used 2,000 us in the first run. Comparing that with 4,000 us on the repeat mixes settings.

The binary test times a request and a checked 1,024-byte response. The timing test divides empirical mutual information by the mean time per symbol, excluding setup and trailer. A short sequence with many possible symbols can give a biased information estimate. Even if we credit **all** transmitted timing bits, including wrong ones, the binary rate still exceeds the fastest nominal timing rate by at least 1,183x on the C3 and 10.2x on the ESP8266 in these captures. These ratios describe this protocol and host.

### Clock drift and timer resolution

| Observation | First | Repeat |
|---|---:|---:|
| C3 frequency offset against host | -8.2181 ppm | -9.2085 ppm |
| ESP8266 frequency offset against host | +0.4478 ppm | +0.3601 ppm |
| Difference, C3 minus ESP8266 | -8.6659 ppm | -9.5686 ppm |
| Absolute drift projected over one minute | 0.520 ms | 0.574 ms |
| Projected time from center to edge of a 250 us slot | 14.42 s | 13.06 s |

Each estimate uses 600 beacons per board. At a constant rate, time to the slot edge is 125 us divided by the absolute difference in ppm. A full slot of drift would take twice as long. No test isolated temperature as the cause of the difference. Comparing two counters on the C3 gave 49.80 ns standard deviation and 50 ns maximum absolute error over 255 intervals. One reference tick is 50 ns. This measures agreement on the same board and cannot establish absolute clock accuracy.

## 2. The compiler controls reproduced

[First counter samples](../../09-alien-synthesis/race.txt) · [Repeat samples](repeat/race.txt) · [Search trace](../../09-alien-synthesis/search.txt)

The counters advanced by 306 in each run. All 16 timing rows, including the empty loop, matched across all three short and long samples. For each pair, subtract the 1-iteration count from the 1,001-iteration count and divide by 1,000. Subtract another six cycles for the empty loop to estimate the marginal cost.

| Operation | Original C | Synthesis | Rewritten C |
|---|---:|---:|---:|
| Modular ordering | 6 | 2 | 2 |
| Floor midpoint | 6 | 4 | 4 |
| Busy low slots | 4 | 3 | 3 |
| Clamp at input 7 | 4 | 4 | N/A |
| Clamp at input 256 | 3 | 4 | N/A |
| Reflected CRC bit | 5 | 5 | N/A |

The largest apparent win drops from 3x to 1.5x when counting the loop, then to 1x against the rewrite. The kernels were selected after inspecting compiler output. The search proved minimum lengths only within its specified instruction menus. The broader CRC search returned `unknown` at depth four.

**Display throughput.** The [first](../../09-alien-synthesis/oled.txt) and [repeat](repeat/oled.txt) runs agree on all eight frame and cycle counts. The fastest setting delivered 512 acknowledged writes in 366,791,710 ticks. At the nominal 80 MHz this is 111.67 writes/s. Host intervals varied slightly. The [photographs](../../06-polymorphic-device/README.md) document two earlier display modes. They cannot establish pixel accuracy or refresh rate in the fast sweep.

## 3. The solver ranking depends on the run

[First results](../../10-beyond-binary-silicon/results/exp1_silicon_noise.json) · [Repeat solver data](repeat/ising.json) · [Earlier pilot](pilot/ising.txt) · [Graph](../../10-beyond-binary-silicon/fw_c3/ising_instance.h)

All nine modes use one 32-spin graph with 80 weighted edges. The greedy mode can terminate early, so its 128 sweeps are a ceiling. Each entry counts hits on the exact minimum energy of **-78** out of 64 trials. The table keeps the first exploratory run separate.

| Mode | Pilot | First | Repeat |
|---|---:|---:|---:|
| Greedy | 1 | 1 | 1 |
| Raw burst | 10 | 9 | 11 |
| Raw paced | 8 | 3 | 3 |
| Hardware burst, off | 45 | 50 | 50 |
| Hardware burst, on | 50 | 49 | 52 |
| Hardware paced, 500 | 44 | 46 | 40 |
| Hardware paced, 4,000 | 48 | 51 | 44 |
| Hybrid | 52 | 48 | 40 |
| Software | 45 | 45 | 45 |

The hybrid cost 0.69% and 0.61% extra cycles per trial over software. Its hit-rate advantage did not persist. The 4,000-cycle paced variant cost about 8.08x as much in both full runs. Repeated inputs and a single graph limit generalization. The archive lacks trial-by-trial paired outcomes.

The reported time to 99% success multiplies the mean trial duration by `ceil(log(0.01) / log(1 - hits / trials))`. It assumes independent restarts at a fixed success probability. It is an estimate calculated from the sample. In particular, changing from 49 to 52 hits out of 64 moves the estimate from four trials to three.

**Sample statistics.** Two of the nine 16,384-word samples in each full run have reported binary matrix rank 29. One smaller sample changes from rank four to three. [All 11 rank pairs](repeat/sample-ranks.csv) follow the original one-based row order. These are aggregate observations. Without the word streams we cannot recompute the ranks or infer the underlying entropy from them.

## Offline checks

From the repository root with Python 3.9 or newer, run

```sh
python3 audit/2026-12-15/verify.py
```

The [checker](verify.py) uses the standard library. It validates [input hashes](SHA256SUMS), compares recorded counters, calculates the exact spin minimum by eliminating spins one at a time, and checks the published solver and timing arithmetic against rounding tolerances. It does not open a serial port. A checksum pins input bytes and cannot attest to the original measurement.

Additional checks ran on clean copies with Python 3.14.6 and Z3 4.13.4. Six [receiver tests](../../06-polymorphic-device/tests/test_device.py) passed, covering both animations, browser traces, packet sizes, the firmware image and native display timing. Rerunning [the bounded search](../../09-alien-synthesis/search.py) reproduced the solution file byte for byte. Regenerating [the spin instance](../../10-beyond-binary-silicon/gen_instance.py) reproduced the entire header. The independent graph calculation above uses neither generator nor solver.

To repeat the supplementary checks, use a throwaway copy of the repository with Z3 available. Both generators write output files. From the root of that copy, run

```sh
(cd 06-polymorphic-device && PYTHONPATH=tests python3 -m unittest \
  test_device.ProofTests.test_meeting test_device.ProofTests.test_breathe \
  test_device.ProofTests.test_embedded_browser_traces test_device.ProofTests.test_exact_bytes_and_cost \
  test_device.ImageTests.test_rom_image test_device.NativeTests.test_byte_for_byte_led_ram_timing)
(cd 09-alien-synthesis && python3 search.py)
python3 10-beyond-binary-silicon/gen_instance.py
git diff -- 09-alien-synthesis/solutions.json 10-beyond-binary-silicon/fw_c3/ising_instance.h
```

The native display test also needs a C compiler. Equivalent search programs may differ on other solver versions. A changed output requires inspection.

### Provenance

The original campaign ends at `a09bc4f`. The review starts from `be56a06`. The W6 repeat is from 03:20-03:22 CET. The clock JSON and console transcript are byte-for-byte copies of the saved second run. The Ising file retains the ground-state and benchmark sections. The rank table retains aggregate counts. The race and OLED files contain the measurement lines from the second console capture. The two pilot files contain the earlier console rows from 00:55-00:56 CET. No missing samples were filled in.
