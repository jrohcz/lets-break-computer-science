# Let the question decide what a noisy reading means

**Reanalysis of physical measurements.** Anjiang Wei et al. released one-second measurements from two Ember resistive RAM chips for [PBA, ICCAD 2023](https://doi.org/10.1109/ICCAD57390.2023.10323967). We used [their raw data](https://github.com/Anjiang-Wei/PBA/tree/966a64cbe8f2d67c67e1cf6112df1777ececc832/data). They performed the physical experiment. Our contribution is the decision problem, optimization and cross-chip evaluation below. The readout is a quantized index assembled from multiple settings. These data do not measure energy or the speed of our proposed observer.

We asked whether a machine benefits by deciding a requested property straight from the read index, without identifying all the stored bits first. The strict improvement we predicted **failed** on the optimized eight levels. When the levels were deliberately crowded the direct decision did help on average, with error rates still far too high for an exact service.

[Design and predictions](PLAN.md) · [Frozen choices](frozen.json) · [First freeze](https://github.com/jrohcz/lets-break-computer-science/commit/261ea19b875dc319bfc5a4b28b2972d858bcaba8) · [Corrected index description before testing](https://github.com/jrohcz/lets-break-computer-science/commit/27150356741bd8731ecba406d65674deaa9f5486)

## One local symbol

Ask about one person. Two local states distinguish qualified from unqualified now. Up to one later assignment needs five classes. Two later assignments can expose any of the three original bits, requiring all eight states. This [derivation](../one-bit/README.md) is a logical requirement. It alone says nothing about whether one physical cell can reliably distinguish those states.

Design on chip 1, then reuse the choices on chip 2 without recalibration. Each chip has 16,384 observed (address, position) pairs grouped into 1,024 addresses. These are positions within read vectors. No independence assumption is used in the tables. The authors' programmed window start is **address modulo 60**. A decoder given the address could cheat. Our decoder receives only the read index. Effects of location and chosen program level cannot be fully separated in these data. Each target has just 17 or 18 address groups per chip. Windows never sampled at an address cannot be evaluated there.

| Classes | Chip 1 equal spacing | Chip 1 fitted | Chip 2 equal spacing | Chip 2 fitted | Chip 2 worst fitted target |
|---:|---:|---:|---:|---:|---:|
| 2 | 0% | 0% | 0% | 0.5515% | 1.1029% |
| 5 | 0.4412% | 0% | 0.4412% | 0.4412% | 1.1029% |
| 8 | 3.7173% | 0.8655% | 4.6875% | 2.1140% | 4.0441% |

Each entry except the last column averages conditional error rates equally over the selected targets. Every observed value counts. For eight fitted levels, 46 of 2,176 chip 2 readings were classified incorrectly, distributed across 32 of 136 addresses. The equally spaced alternative missed 102 of 2,176. For two levels, the fitting rule broke a zero-error training tie by selecting early windows 0 and 19. Those transferred worse than the endpoints 0 and 59. A perfect fit did not establish reliable separation.

### How the fit is obtained

The [program](design.py) tries every ordered subset of K distinct write windows and every ordered partition of the read alphabet into K nonempty intervals implicitly. For window j define L(j,a,b) to be its observed error if read indices a through b−1 indicate that window. Use the least common multiple of the sample counts to make every loss an integer.

For r intervals ending at b with final target j, the previous target must be less than j and the previous cut a less than b. Keep the minimum prefix cost at each a among all such earlier targets. Minimize the maximum of that cost and L(j,a,b) over a. At K and the last edge this yields the best worst loss. Repeat with that loss as a cap, minimizing the sum and then ordered starts and cuts. One pass tracking just the best pair of worst and total loss could lose the tie-break after a later large error. The two passes avoid that problem. [360 smaller cases](verification.txt) match direct enumeration including ties.

## Which mistake matters?

After up to two assignments, a nonconstant local answer is one of the seven ANDs over nonempty subsets of the original bits. For example, forcing two properties to one asks for the third. We use each of these seven questions and each original triple equally. These are logical counterfactuals evaluated after a single observation. No write operation is inferred from this dataset.

Given read index y and training likelihoods p(y|i), a symbol decoder picks the most likely stored label under the equal prior. A direct decoder adds the likelihoods for labels answering yes, adds those for no, and compares the totals. At fixed y this minimizes the number of wrong binary answers weighted by the training likelihoods. When at most two labels have nonzero support, the winning symbol belongs to a winning answer group. Ties follow the symbol. Even with many labels the same holds whenever a single one carries at least half the total mass.

On chip 1, the eight selected windows had six unobserved read indices, 45 occupied by one window and 14 by two. **No index was shared by three or more windows.** All three training searches over 40,320 permutations selected the same assignment of meanings in order of increasing write target. The order was 1, 3, 7, 5, 4, 0, 2, 6. Consecutive labels differ by one bit. This is a Gray ordering found by optimizing the seven actual questions. It differs from the standard reflected ordering. Direct and most-likely-symbol decisions agree on all 455 index/question pairs, including gaps, so a strict advantage on any new chip is impossible for this pair of frozen rules.

| Chip 2 predicate errors | Threshold intervals first | Most likely symbol first | Direct |
|---|---:|---:|---:|
| Natural labels | 0.7353% | 0.7616% | 0.7616% |
| Reflected Gray | 0.6959% | 0.7222% | 0.7222% |
| Fitted labels | 0.6106% | 0.6171% | 0.6171% |

The simple interval decoder won by a single binary decision for the fitted labeling, 93 versus 94 errors in 15,232 evaluations of the same 2,176 readings. Treat this as a near tie. A predicate can be correct even when the underlying symbol is wrong. The answer error for the immediate three-property AND with fitted labels and thresholds was 7/2,176. No percentage here is a guarantee for a sum over a population.

### Secondary stress test

After observing the training tie, we specified a second test before accessing chip 2. Use all 53 spans of eight consecutive write-window starts and fixed reflected Gray labels. This intentionally forces greater overlap. On chip 2 the mean error across spans fell from **26.1038% to 24.2603%** by deciding the predicate directly. It helped in 50 spans and hurt in three. The spans overlap. There are no independent trials across these 53 comparisons. The chosen crowded spans do much worse overall than the well-separated levels, even with the direct rule.

## Reproduce and inspect

The compact data files retain each address and all 16 read indices in position order, one hex byte per index. [License from the source repository](PBA-LICENSE.txt). [Source extraction and time ranges for chip 1](chip1.txt) and [chip 2](chip2.txt). The Git object IDs are checked before extraction. No code from the external repository is executed.

Run in this directory with Python 3. No network is needed for the analysis.

    sha256sum -c before-test.sha256
    python3 -B check.py
    python3 -B design.py > /tmp/ember-fit.json
    cmp frozen.json /tmp/ember-fit.json
    python3 -B score.py 1 /tmp/ember-first.csv
    python3 -B score.py 2 /tmp/ember-second.csv
    cmp scores1.csv /tmp/ember-first.csv
    cmp scores2.csv /tmp/ember-second.csv
    python3 -B audit.py

For an optional verification against the original data, run each of the following with network access or append the path to the authors' corresponding local CSV.

    python3 -B samples.py 1
    python3 -B samples.py 2

[Training summary](training.txt) · [Transfer summary](held-out.txt) · [All training fractions](scores1.csv) · [All test fractions](scores2.csv) · [Independent recount](audit.txt)

The two-chip comparison cannot establish arbitrary edit accuracy, retention at other times or temperatures, a reliable physical channel for arbitrary target assignments, or a working replacement for digital infrastructure.
