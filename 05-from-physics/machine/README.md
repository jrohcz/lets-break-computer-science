# Which design survived?

[Protocol](DESIGN.md) · [Frozen choices before test](https://github.com/jrohcz/lets-break-computer-science/commit/8812d802f92b461220c0f17836bd90595b2a4fe6) · [Measured results](RESULTS.md) · [All paired statistics](summary.csv)

The training rule chose the byte transition table for all known regimes and as its single global design. It used the end choice for the untrained change in demand. The byte table also achieved the best prespecified score for the measured stream alone in each of the five held-out regimes. Charging setup changed the end ranking to byte-scan. In several comparisons the middle half of the ratios crosses parity. Do not treat the ranking as a guarantee for other hardware or even for every trial.

The table contains only 8 states × 6 possible assignments × 2 bytes. Each entry gives a replacement symbol and a signed change of the global count. At runtime the machine needs the edited person's address, that person's prior state, the edit and the maintained answer. It spends 32,770 bytes of mutable state, versus 12,288 for tightly packed inputs alone. More storage won on this processor. The count encoding that limits persistent bit changes to two did not generally win on time.

The protocol does not give the lookup table future knowledge or a weaker question. We checked every answer and retained every input bit. Still, the 32 KiB representation fits within the 48 KiB reported L1 data capacity by itself. A miss-prone large population or an independent stream of calendars needs a separate experiment.

## Reproduction and correction log

- GCC with C++20, taskset, GNU coreutils, Linux and Python 3.10+ are sufficient. In this directory run `sh test.sh` for a new training and test run in a new directory. Set CPU to the desired allowed virtual CPU. For shipped timings run `sha256sum -c before-test.sha256` then `python3 report.py`. Do not use Python -O, which disables assertions.
- The [platform note](PLATFORM.txt) includes symbol sizes and context. The same compiled executable served training and test on CPU 2. Only generation and storage of choices occurred between them.
- [train.csv](train.csv) and [test.csv](test.csv) contain all measured rounds. For reproducibility a 64-bit trace checksum covers input and expected output. It is not a security primitive.
- The first version of the CSV validator expected 32,769 reads in the shift trace. The frozen generator asks in exactly the second 32,768 positions, including the final one. Its final read is not an extra read. The validator stopped before computing the test scores. [heldout_reader.py](heldout_reader.py) corrects that one numeral in a copy. The frozen selector, inputs, executable, all timing data and predictions are unchanged. Compare with `diff -u select_design.py heldout_reader.py`.
- A seed-7 smoke test exercised all candidates before training. This is a staged internal test, not blinded third-party validation. No energy counter, FPGA or physical memory traffic measurement was used.
