# Recover the full known-device rate with one possible switch

For the [two empirical supports](../README.md), let M(q) be the largest number of messages that can always be distinguished with q adaptive reads and unrestricted static storage. No programming feedback and no advance device information. For every q ≥ 2,

    6^q / 2 ≤ M(q) ≤ 6^q.

The lower bound uses **2q−2 programmed positions**, even for arbitrarily large q. The effective alphabet per adaptive read is exactly six in the limit. The uncertainty about the chip costs at most one read relative to the six-way information bound. In contrast, the [nonadaptive per-position limit](../CAPACITY.md) for a fixed unknown device is about 5.65199. Extra, selectively read positions make the difference. Nothing here increases the physical information per position.

## Three small facts from the data

Use zero-based message digits and the original programming-window starts as target numbers. Chip numbering starts at one.

| Digit | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| Primary targets | 0 | 18 | 33 | 44 | 52 | 59 |
| Fallback targets | 0 | 19 | 34 | 44 | 51 | 58 |

1. On the primary row an index normally identifies the digit across both chips. There are exactly two exceptions. Index 10 means digit 0 or 1. Index 42 means digit 2 or 3. **Either of these indices is possible only on chip 1 for this row.**
2. On chip 1 the six fallback targets have disjoint output sets.
3. On either unknown chip the three even columns of the fallback row have disjoint union supports. So do the three odd columns.

[Check all three facts and exercise the code](rate.py) · [Output](rate.txt)

## A static word

Take n = q−1. Represent a message by n digits in base six and a final trit r in {0,1,2}. Write the n digits in the primary row. Also write digits 2 through n in the fallback row. Write one last position in the fallback row, column 2r+p, where p is the sum of all the original digits modulo two. Total storage is n+(n−1)+1 = 2n.

Read one digit at a time starting in the primary row. On the **first** ambiguity, remember the missing digit's position and either pair {0,1} or {2,3}. Switch all remaining digit reads to the fallback row. This is safe by fact 2, since the index identified chip 1.

Read the last position. If the switch occurred, all six columns can be distinguished, giving both r and p. Exactly one digit is missing and exactly one member of its pair has the required parity. If no switch occurred, all digits are known. Compute p and use the even or odd three-column table from fact 3 to recover r. No actual device identification is necessary on that path.

The program is fixed before any observation and every path uses q distinct positions. There are 3·6^(q−1) messages. For the upper bound, restrict all reads to the [six possible adversarial responses](QUESTION.md) on device 1. Taking q-th roots of the two bounds proves the limit. For any M ≥ 2, q = 1+ceil(log₆ M) always suffices. One read alone handles up to five messages using the union code.

## Limits and checks

For q = 6 this compact code carries **23,328 messages in ten positions**. It does not settle the 32,769-message job. The [separate decision-tree certificate](README.md) achieves that job in six reads at a much larger space cost. Conversely, for a seven-read query about that count a fixed [seven-position header](../../../path/compound/README.md) is already enough.

    python3 -B rate.py

The checker enumerates every possible index in every local decoder, every message through six base-six digits, both chips and every possible first ambiguity for each message. It also checks all possible switch points for selected longer words. For the six-digit case there are 139,968 messages and 839,808 such routes including the no-switch cases. Readouts that produce the same digit within one branch are equivalent by the local checks. An additional index from the other chip at an exceptional target would invalidate the inference. The source data do not establish that such an event is physically impossible.
