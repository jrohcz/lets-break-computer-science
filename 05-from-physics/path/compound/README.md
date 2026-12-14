# One unknown device, 41,931 positions, seven reads

Use the [131-message, three-position code](../../noise/compound/) inside the [same count tree](../README.md) as the binary and five-symbol machines. The **entire mutable state** now occupies 41,931 modeled positions for 32,768 independent triples, including the answer. Queries always read the same seven positions. Each assignment reads 111 positions and can change at most those. We have no measurements of programming pulses, retention over repeated writes or energy.

| Model | Mutable positions including answer | Query probes | Edit probes |
|---|---:|---:|---:|
| [Either device at each position](../README.md) | 42,338 | 7 | 112 |
| [One device per block, unknown to the reader](../../noise/compound/) | 41,931 | 7 | 111 |

The second design also works if a device is selected independently per three-position word, provided it stays fixed inside that word, and if a new selection is made for a later read. The tests use one chip for a whole run. The same 60 settings and finite empirical supports are used in both rows. Changing a rule about **which outputs can coexist** saves 407 positions while making the [readout](../../noise/compound/logic/) more involved.

## Three different scopes of optimality

1. **Data capacity with small blocks.** Suppose each independently decoded block is at most three positions and has to work on either chip with a common decoder. Its maximum alphabet at sizes 1, 2 and 3 is exactly 5, 25 and 131, respectively. Thus at length m the largest product is 131^floor(m/3) · 5^(m mod 3). Three singles give 125, less than 131. At m=41,930 the product is below 2^98,304. This service must distinguish all those worlds, by [future edits](../../one-bit/). The 41,931 construction is optimal **under this local-decoding restriction**. For arbitrary block sizes the known range here is [39,342 through 41,931](../../noise/compound/CAPACITY.md).
2. **Query.** For any fixed nonadaptive set of six raw positions, take one world for each possible count. If two selected words shared a possible observation the exact query would fail. Their codebook would have to contain 32,769 words. The fixed-device upper rate is below 2.5 bits/position at every length, so six positions cannot even carry 32,768 words. Seven reads suffice here. This does not exclude shorter adaptive trees. Changing probes based on previous observations need not produce a fixed six-position codebook.
3. **Edit path.** Among the balanced, level-symmetric trees below with this header and the stated residual rule, 111 is the shortest path including the header. Smaller paths in other designs remain possible. A probe count does not bound fixed-table work or decoding complexity.

## How to place a number inside irregular words

The header packs two three-position words and one single, so it admits 131² · 5 = 85,805 values. The rest holds 13,974 three-position words plus two singles. Assign the two private singles to the root. Put each internal node's private fields before those of its left and right subtrees. Each full word uses three program targets. The singles use {0, 21, 36, 47, 56}.

For each count k at a node, enumerate all pairs of child labels giving k using the centered order from [runs.hpp](../runs.hpp). Store the rank modulo that node's private capacity. Pass the count and quotient upward. If the private capacity is R and r is the vector of incoming label counts, the new vector is ceil((r ∗ r) / R), component by component. At a leaf r starts at (7,1). A root label identifies both the count and a residual rank. The [computed widths](schedule.txt) need 83,365 header labels, leaving 2,440 unused. A query decodes the header alone. On an edit unpack just one path, retain the sibling labels in scratch, and merge upward again. The untouched private fields do not need to be probed.

### Path certificate

Let sₕ be the cumulative number of full words in a height-h subtree, excluding the header and the two private singles. A node has dₕ = sₕ−2sₕ₋₁ ≥ 0 full words of its own. The leaf has s₀=0 and the root has s₁₅=13,974. The full words on a path telescope to

    Σ dₕ = 13,974 − Σ_{h=1..14} sₕ.

For an intermediate height with u=2ʰ people, the true number of states returning k is binomial(u,k) 7^(u−k). Even with perfect use of all sₕ words, the number of labels for k is at least that number divided by 131^sₕ, rounded up. Multiply the sum of those ceilings by 131^sₕ to get a lower bound on the represented volume of a subtree. Merging can only square that volume or increase it further, because every pair of exported labels is accounted for and rounding goes upward. Consequently the volume may not exceed the whole layout's capacity raised to u/32,768. Repeated integer square roots give the exact floor of this bound.

[schedule.py](schedule.py) therefore obtains a separate maximum sₕ for each height. Putting all those upper limits into the telescoping expression gives at least 30 full words. The search enumerates the nonnegative deficits from these ceilings in order of total deficit, rejecting negative node widths and any prefix whose **actual** volume already exceeds the remaining budget. No candidate using 30, 31, 32 or 33 full words fits. The first successful path has 34. Counting the two private singles and the seven-position header gives 3·34+2+7 = 111. This is a finite exhaustive argument only for the specified tree family.

## Replay

[Results](results.txt) · [Histogram](hist.csv) · [C++ model](replay.cpp) · [Fixed readout generator](derive.py)

- On **each** chip's observed supports, all 65,536 assignments and separate queries of the seed-1009 stream matched. Every 4,096 steps the whole state was decoded and rebuilt. The two runs had identical change histograms. Actual maximum 104, mean 29.364 target changes per effective assignment. The central 6→7 edit changed 90 positions. The compressed count table still required 361.37 coefficient references per edit on average, plus search and endpoint operations.
- The program uses the [shared C++ codec](../codec.hpp), with a 32-bit prefix and 16-bit run boundaries. It recomputes every integer convolution by nested loops and compares level fingerprints with the Python planner. It tests all 83,365 used headers, every possible answer, five boundary/skew cases, redundant assignments and reversals. The previous binary and five-symbol replays and their compact variants were rerun with identical results after extracting the shared implementation.
- The readout stores **2,256 bytes** of static mappings, including the 12³ label table, separately from **16,770 bytes** of count coefficients, run endpoints and prefix fields. Excludes executable logic, layout descriptors, vector overhead and temporary arithmetic. The fixture stores one byte per simulated target and the two finite outcome tables, and cycles through the allowed indices. It never gives the observer the chip identity. This cycling is test stimulus, not a probability law. Exhaustive local coverage is checked by [levels.py](../../noise/compound/logic/levels.py).
- No actual memory controller was used. The supports may be incomplete, the source rows associate target with address, and operation during a partially completed edit is outside this test. Coarser readout can accept new unmodeled observations as the wrong message.

From this directory with GCC, Python 3.11+ and assertions enabled:

    sh run.sh

The runner redoes the shortest-path search, checks its archived certificate, rebuilds the mappings and common trace, compiles the service and compares the new change histogram to the archive.

[Follow-up with adaptive reads](../../noise/compound/adaptive/README.md). Allowing extra storage, the optimal worst-case query is six when later addresses may depend on earlier observations. The seven-position header above remains optimal with fixed addresses.
