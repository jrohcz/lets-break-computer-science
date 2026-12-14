# A local update with one extra bit

The [first exact code](../one-bit/README.md) reached a 16-bit query with 98,305 mutable binary positions but changed **48,991 bits** in a single example. That was a property of that encoding. Here every assignment, on **any** input, reads at most 324 mutable positions and cannot change more than those. On the very same example it changed **171**. Storage and query length are unchanged.

The same construction works for the [five-letter model](../noise/README.md). It uses **42,338 mutable positions including the answer**, meeting the absolute capacity bound. The query reads seven positions, also optimal. Every assignment reads at most 112 positions. Costs exclude fixed tables and temporary work, both important in a real implementation.

| Logical metric | Binary | Five symbols |
|---|---:|---:|
| Mutable positions | 98,305 | 42,338 |
| Positions read by a query | 16 | 7 |
| Worst-case mutable positions read by an edit | 324 | 112 |
| Used / available header labels | 65,446 / 65,536 | 62,828 / 78,125 |
| Net changes on the original central edit | 171 | 83 |
| Maximum observed net changes in the 65,536-edit replay | 196 | 102 |
| Mean net changes per effective assignment | 52.240 | 29.025 |
| Immutable coefficient and prefix tables, data bytes | 393,284 | 393,284 |

The binary minimum **without a query constraint** is 98,304 bits. At that size the all-qualified state forces reading every bit. With one more bit this design reaches the answer-length optimum without touching the whole input at update time. The five-symbol model has more unused codewords at its minimum, so no additional digit is needed there. These are counts of mutable positions accessed by a specified decoder. The implementation uses a packed array of 12,289 bytes including padding in the first case, and a byte per simulated five-symbol position in the second.

## Store the residual together with the answer

Use a complete binary tree with one person per leaf. All nodes at the same height share the same fixed design. Each node exports a pair (k,a) to its parent, where k is the count in this subtree and 0 ≤ a < r(k). The pair is a coordinate used by the encoding. There is no separate stored copy per node. Only the root pair occupies a header. Every internal node also has a known number d of private digits.

1. A leaf has r(0)=7 and r(1)=1. Its residual identifies the underlying triple among those yielding k.
2. Suppose two children have the same residual sizes r. For a combined count k there are

       c(k) = Σᵢ r(i) r(k−i)

   possible ordered pairs of exported labels. Enumerate them by left count i and then the left and right residuals. Write the low d base-D digits of the resulting rank into the node's private positions. Pass (k, floor(rank/Dᵈ)) upward. The new label counts are r′(k)=ceil(c(k)/Dᵈ).
3. At the root allocate consecutive header ranges in count order. A header value inside a range reveals both its count and residual. It fits if the sum of the root label counts is at most Dᑫ. A query only needs this range lookup.
4. An edit descends one path. At a node the inherited pair and the private digits recover the rank, hence both children’s labels. Keep the unvisited sibling label temporarily, change the selected leaf and reconstruct the path upwards. Every sibling subtree retains its own digits.

Euclidean division proves the local inverse. Induction proves that valid encodings round-trip, that the root count is the actual sum and that a change cannot affect digits off its path. Some digit/label combinations are unused after rounding. Only valid initialized states and specified transactions are promised. This follows the residual idea in [the earlier local tree](../noise/local/README.md), now keeping separate residual sizes for **every possible subtotal**.

## Choosing the widths

Let D be the radix, S the allowed total and q the header length. For nonroot groups of n people, budget max(0,ceil(log_D(8ⁿ))−k) digits in the entire subtree. At the root budget S−q. Each node's private d is its budget minus both child budgets. The edit path length is q plus one d from each height. Everything is integer-exact.

[plan.py](plan.py) computes the vector convolutions by packing polynomial coefficients into sufficiently wide chunks of one integer and squaring it. The square of the sum of coefficients bounds every coefficient, so there is no carry across chunks. [tree.cpp](tree.cpp) recomputes them by plain nested loops and compares every level's fingerprint. The [chosen widths and label counts](levels.csv) fit. Dropping k from 25 to 24 for binary, or 9 to 8 for base five, [overflows the header](choices.txt). This comparison does not establish optimal path lengths.

## Test and hidden work

The input for the central edit is generated exactly as in [the original measurement](../one-bit/disruption.py), including its Python seed, midpoint override and change of 6 to 7. A second test uses the same frequent trace and signature as the CPU study. It verifies all 65,536 queries, the complete state and fresh reconstruction every 4,096 steps, both count extremes, redundant assignments and inverse changes. [Results](results.txt) · [Binary change histogram](hist2.csv) · [Quinary change histogram](hist5.csv).

The first runner linearly enumerates the split positions of each subtotal. On the replay it used **16,459.96 fixed coefficient terms per edit on average**. This counts terms in rank and split expressions. It excludes assertions, loop counters, prefix search, preprocessing, scratch variables, code and instrumenting the experiment. Counts of terms are not measured bus transactions. The recursive edit also retains one sibling label and local temporary values per level. There is no claim of winning CPU latency, area or energy.

Run from this directory with Python 3 and a C++20 compiler.

    sh run.sh

The runner generates the fixture and header in a temporary directory, checks the integer plan and compares both histograms when present. Its data structures use ordinary digital hardware to test a mathematical design.
