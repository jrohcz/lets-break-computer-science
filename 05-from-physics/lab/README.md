# Offline Czech laboratory

Download [laborator.html](../laborator.html) and open it locally in a modern browser. It contains the examples, derived data, styles and logic. Only the links to the repository and paper need a connection. JavaScript and BigInt must be enabled. The six experiments expose different assumptions behind the same small tasks.

| Section | Changes | Evidence |
|---|---|---|
| Adresy | Size, packing, physical **array indices** | [CPU timing](../scale/) and [page controls](../scale/pages/), 27 paired ratios per view. The occupancy map partitions the array into 512 equal regions. It displays the possible active positions and is not a cache trace. |
| Jeden bit | Population and number of possible future edits | [Exact storage](../one-bit/) and [prefix query](../path/). The latter always assumes unrestricted future edits. |
| Výpadek | Time edit, room, migration or intentionally bad order, time of interruption, atomicity | [Recovery](../durable-calendar/) at each byte boundary with an independent JS decoder. The migration repeats the shared end/start snapshot. [Bitwise tears](../durable-calendar/medium.py) are checked separately in Python. |
| Šum | Additional uncertainty of up to nine quantizer indices, individual predicates | [Observed RRAM outputs](../rram/), [support model](../noise/) and a separate [five-symbol code](../noise/local/grid/). The example code assumes five reliable symbols whatever the slider shows. |
| Obvod | Port layout and record index | [FPGA gate simulation](../fpga/) and [packing variants](../fpga/packing/). The diagram shows an isolated request. Totals include forwarding on a common trace. |
| Energie | Threads, platform, power or energy | [Rail measurements and RAPL](../energy/), derived from Alt et al., ICPE 2024, [Zenodo](https://doi.org/10.5281/zenodo.10783503), CC BY 4.0. Only Copy runs. Values and comparisons use the archived integrations rounded to six decimal places. |

## Regeneration

From this directory with Python 3.11+ and assertions enabled, no downloaded data or build dependencies are needed.

    python3 -B build.py
    python3 -B build.py --check

For optional browser verification install Playwright's Python package and either system Chromium or Playwright's Chromium. The test injects the saved file into a fresh tab, aborts network traffic and rejects script errors. It uses an Euler circuit of the directed nine-dimensional cube to visit each of the 4,608 single-flag changes once, comparing the actual five digits and **which positions** were highlighted against the Python encoder. It compares all 30 interruption steps with the Python recovery model and checks every displayed pair of energy measurements, address ratios and storage bounds. The browser test is an integration check. It shares the underlying evidence files with the generator.

    python3 -B test_lab.py

[Checked run](verified.txt)
