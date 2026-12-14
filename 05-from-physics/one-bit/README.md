# What future edits force a machine to remember

**Bound.** An exact observer processing assignments to three independent binary properties of each of 32,768 people needs 98,304 bits of state. If it has exactly that many binary storage positions, an exact count query can force it to inspect all 98,304. With **one additional position** it can always answer from 16 selected bits of state. The 16 bits are a prefix of a different encoding of the entire world. They need not spell out the count.

**Counterweight.** A single input bit flip in our large example changed 48,991 encoded bits. This is a result about access to information. It gives no free speedup, energy saving or mechanism for cheap updates.

## 1 · Derive the state from distinguishable futures

There are n people. Each has three independent properties; call the resulting symbol a number in 0 through 7. A person qualifies exactly in state 7. A query returns the number who qualify. A write specifies (person, property, new value). It may be redundant and does not provide the old value. The observer cannot reread the source. Initial states are arbitrary. All writes and answers must be exact; all retained input-dependent information, including control state, counts.

Consider how much the observer must remember at this instant if there may be at most h more writes, with a query allowed at any time.

| Future assignments h | Distinguishable states | Minimum fixed binary capacity at n = 32,768 |
|---|---:|---:|
| 0 | n + 1 | 16 bits |
| 1 | 5ⁿ | 76,085 bits |
| 2 or more | 8ⁿ | 98,304 bits |

- **Zero.** Only the answer distinguishes states.
- **One.** For each person remember one of five cases. They already qualify, they lack just property A, B or C, or they lack at least two. This determines all one-step changes. Different counts are distinguishable immediately. With equal counts, choose a person in different cases. Clearing a bit distinguishes a qualifier from a non-qualifier. Between different non-qualifiers, setting the sole missing bit of one distinguishes them. Thus these five cases are necessary independently for every person.
- **Two.** The previous distinctions still hold. When the per-person cases coincide but a symbol differs, it must be in the last case. Choose a property on which that person differs, then set the other two properties to one. The final count distinguishes the two worlds. Remembering every symbol is sufficient.

This argument does not require the data to be arranged in files, or even the memory to have discrete cells. It concerns distinguishable, recoverable states. Converting that number into physical area or energy requires a model of the device, noise, error tolerance and time. The binary probe result below has stronger assumptions.

For one through five people, [partition refinement](test_codec.py) recovers the three successive class counts from a transition graph by repeatedly splitting states according to the observed effects of each possible next action. See [verified.txt](verified.txt).

## 2 · An exact criterion for worst-case binary reads

Suppose a set of distinguishable states has answer classes of sizes c₀, …, cₙ. The observer has S mutable binary positions and a fixed decoder independent of the current data. A probe reveals one chosen bit. The decoder may adapt its next address to previous answers. Computation, fixed tables, transient workspace and update time are free **only in this model**. The query receives no external hint. There is no assumption of random input, compression quality or typical behavior.

**Criterion.** A worst-case limit of q probes (0 ≤ q ≤ S) is achievable exactly when

    Σₖ ceil(cₖ / 2^(S−q)) ≤ 2^q.

**Necessity.** Retain one valid codeword for each distinguishable state, even if the implementation permits many. Remove repeated probes on the same path and pad shorter paths to exactly q distinct positions. At most 2^q leaves result. A leaf fixes q bits, so it admits at most 2^(S−q) codewords and must have just one answer on valid inputs. Count the leaves needed for each answer separately.

**Sufficiency.** Allocate that many q-bit prefixes to each class. Enumerate the class and use the suffix to index the codewords with each prefix. Unused words can be invalid. A fixed prefix reader attains the adaptive bound. For an update one can always decode, change and re-encode. Its cost is an engineering question.

## 3 · Why one more state bit matters

For unrestricted edits, the class for k qualifiers has

    cₖ = binomial(n,k) × 7^(n−k),     Σ cₖ = 2^(3n).

At S = 3n every binary word is needed. The unique world with everyone qualified has no second word giving its answer. If a probe algorithm leaves any bit unread there, flipping it gives a different valid world with the same transcript and a different answer. Hence q = 3n in the worst case, independent of how the states were permuted. A bit-parallel circuit can read many such bits at once. This says nothing about sequential latency or average probes.

At S = 3n+1 choose q = 1 + ceil(log₂ n). Since the sum of the unrounded terms in the criterion is the integer 2^(q−1), rounding n+1 positive terms up increases their sum by at most n. The result is at most 2^q. For n a power of two this meets the decision-tree lower bound ceil(log₂(n+1)). At n = 32,768 the computed allocation uses 65,319 of 65,536 prefixes and each suffix has 98,289 bits. The extra space doubles the pool of available codewords. It does not directly store 16 new bits.

**A failed generalization.** The answer-length lower bound alone is insufficient for arbitrary n. For n = 3 the four classes contain 343, 147, 21 and 1 worlds. A 10-bit store with a two-bit prefix offers only 256 slots per prefix, requiring 2 + 1 + 1 + 1 = 5 prefixes. Only four exist. Three probes are optimal. The implementation therefore tries the lower bound and, if necessary, one more bit.

If the prefix must be the literal binary value of k, there is only one prefix per class. For n = 32,768 this more restrictive scheme needs nine extra bits of total capacity. A literal counter next to raw data uses sixteen. All three are different design choices.

## 4 · Construct and try to break it

[codec.py](codec.py) splits the rank into the lexicographic position of the qualifying mask and the base-seven rank of the other symbols. It maps the rank to a prefix and suffix. The answer function receives the prefix only. The Python object representation, arithmetic and index tables are not compact physical bit arrays.

Run with Python 3 and assertions enabled:

```sh
python3 test_codec.py
python3 disruption.py
```

- All words including invalid encodings are tested through n = 5. All individual assignments are checked through n = 4. We probe extreme and mixed ranks, redundant updates and round trips through n = 32,768. This finite testing complements the proof.
- [changes.csv](changes.csv) records a reproducible update. For each n change symbol 6 to 7 at one person in a seeded state and reverse it. Compare the codewords bit for bit. Timing includes decoding and re-encoding for the forward update. It excludes building the decoder. The median of seven repeated trials on one pinned virtual CPU with CPython 3.12.14 is descriptive only. The Hamming distance is exact for this mapping and example. It is not a universal lower bound on update cost.
- The bound covers a single question. Temporal locality, richer questions, noisy observations, stale answers, block probes and externally supplied deltas all change the problem. A stored hardware index in data-dependent form must count in S. A fixed decoder is a real cost even though it does not count towards S.

## Design implication

A cheap implementation can spend extra mutable bits to bound the cost of a write. Instead of renumbering an entire population after an edit, keep local qualifications packed together and maintain summaries only where they pay off. That is a hypothesis for the native tournament, not a corollary about speed.

The proof here is self-contained counting, not a priority claim or an application of an unverified preprint.
