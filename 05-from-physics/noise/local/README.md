# What does locality cost with five reliable letters?

Take the [finite support model](../README.md) as a contract. The original measurements do not guarantee this model on new writes. A physical implementation would also need control logic, scratch space, endurance, timing and a way to program the chosen levels. The metrics here count changes of target settings and requests for read indices. They cannot be converted into joules or programming pulses without more evidence.

## Replay the same 65,536 assignments

All four encoders use the same seven-position reflected base-five Gray counter. An independent query reads exactly seven positions. The data are separately decodable, so the counter is redundant. Each edit also includes the cost of updating it. Of the 65,536 assignments, 32,845 change a true property. All replies and final triples passed against the CPU fixture. No workload timing enters the table.

| Data encoding | Data positions | Edit probes, total | Maximum possible edit probes | Net positions changed, total | Mean per effective assignment | Worst possible change including counter |
|---|---:|---:|---:|---:|---:|---:|
| [Flat block](../observer.py) | 42,338 | 9,625,843 | 153 | 1,960,958 | 59.703 | ≤147 |
| [Tree](layout.py) | 42,338 | 1,993,539 | 37 | 269,682 | 8.211 | ≤31 |
| [Marker](marker.py) | 43,691 | 320,178 | 11 | 54,077 | 1.646 | 3 |
| [Two bits per position](layout.py) | 49,152 | 189,109 | 9 | 41,136 | 1.252 | 2 |

The maximum columns come from the layouts. The largest observed changes were 133, 30, 3 and 2. The two-bit layout deliberately leaves the fifth symbol unused in data positions. It still uses five symbols in the separately maintained count. These are concrete trade-offs, not an exhaustive frontier.

[First three logs](results.txt) · [Histograms](histogram.csv) · [Marker log](marker.txt) · [Cross-checks](checks.txt)

## A lower bound when only one data position may change

Assume a single canonical data codeword per world, independently decodable, with an alphabet of five. Each binary input flip must change exactly one data position. Label every hypercube edge by this position.

On a four-cycle of distinct codewords, any changed position must change at least twice to return to its initial value. Either all edges have one label, or there are two labels. In the latter case the changes must alternate, since two consecutive changes of the same label would have to undo each other, repeating a vertex. Opposite edges always match. Moving through squares, every edge flipping a particular input bit has the same label throughout the cube.

If m bits share one label, vary those bits while holding all the others fixed. Only one data position can change, so 2ᵐ ≤ 5. At most two bits share a position. This forces at least 49,152 positions for the 98,304 independent bits. The two-bit layout attains that bound. It also proves that the nine-bit, four-position block below needs a worst case of at least two **data** changes. This argument does not automatically cover a history-dependent code with many possible representations per world.

### Even arbitrary linear mixing has a limit

Suppose every data position is an affine function of the B raw bits modulo five. There is no restriction on the number of changed positions. Even then L ≥ B/2. This helps explain why the marker is useful.

Let K be the kernel of the linear part on the full vector space over the five-element field. Injection on binary inputs requires K to contain no nonzero vector in {0,1,−1}ᴮ, since every such vector is a difference of two binary words. On a single field coordinate take f(0)=1, f(±1)=(√5−1)/2, f(±2)=0. Its unnormalized discrete Fourier coefficients 1 + (√5−1) cos(2πj/5) are all nonnegative, with coefficient √5 at zero. For the product F over B coordinates, the sum on K is 1. Fourier inversion and character orthogonality give

    1 = Σ_{x∈K} F(x) = |K|/5ᴮ × Σ_{y∈K⊥} F̂(y) ≥ |K|/5^(B/2).

Since |K| ≥ 5^(B−L), we obtain L ≥ B/2. This is the pentagon phenomenon from [Lovász, 1979](https://doi.org/10.1109/TIT.1979.1055985). The proof here is restricted to the modular linear setting. The marker is nonlinear.

## The marker construction

Four digits chosen from 0 through 4 can hold nine independent bits. The direct capacity test is 5³ < 2⁹ ≤ 5⁴. Split the input into two triples u,v and three control bits b,c,d. A pair of digits represents either a triple plus one flag, or just a triple with one marker.

Write a triple as x=4t+2r+s, for bits t,r,s.

| t | R(x,f) with flag f | C(x) with marker |
|---:|---|---|
| 0 | (2r+f, 2r+s) | (4, 2r+s) |
| 1 | (2r+s, 2(1−r)+f) | (2r+s, 4) |

In R the two high bits agree exactly for t=0. This tells the decoder which digit supplies the flag. C gives t by the marker's position and retains the other two bits in the other digit. Replacing R(x,f) by C(x) changes one position for either flag.

| Input condition | First pair | Second pair |
|---|---|---|
| b=0 | R(u,c) | R(v,d) |
| b=1, c=0 | C(u) | R(v,d) |
| b=1, c=1 | R(u,d) | C(v) |

The marker location identifies the case, and the remaining flags recover all three control bits. A bit of u or v affects only its pair. Flipping d changes one digit. Flipping c with b=1 replaces one marker and introduces the other, costing one digit in each pair. With b=0 it only changes a flag. Flipping b replaces one digit with a marker or the reverse, and may also change one flag. The worst data change is exactly two. [All 4,608 directed edges were checked](marker.txt). There are 480 directed edges that additionally change qualification and require a third counter-digit change. The final two people use three ordinary two-bit positions.

## Keeping full density with a smaller update

The independent 113-person blocks in the original code are close to full. Splitting them into smaller independent blocks wastes too much capacity. Instead, a leaf stores some base-five digits and passes a residual integer to its parent. The residual is a mathematical coordinate. Only the digits are stored. This is related to the spillover representation in [Pătraşcu, *Succincter*, 2008](https://doi.org/10.1109/FOCS.2008.83).

A leaf with n triples and d digits stores its base-eight rank modulo 5ᵈ. The remaining quotient has R = ceil(8ⁿ/5ᵈ) possible values. If children have residual sizes A and B with actual residuals a and b, the parent combines them as a+A b. It stores d low digits of this rank and passes the quotient, of cardinality ceil(AB/5ᵈ), upward. At the root the residual cardinality must be one. This construction allows every pair of child residuals, including combinations never reached by input data. The search makes no claims for codes exploiting correlations beyond this rule.

To edit a leaf, descend using the known root residual zero. Each parent's digits and incoming quotient recover both child residuals. Keep the sibling's residual as temporary information and follow only the selected branch. Recompute the rank and quotient on the way back. The sibling's stored digits stay untouched. Unique reconstruction follows from Euclidean division at every node.

### How the layouts were found

[search.py](search.py) tries all ordered binary splits up to exchanging children, including zero-digit nodes. Its objective within a group is the maximum sum of digits on a root-to-leaf path. Here is the full recurrence, also implemented without pruning for small cases in [test_local.py](test_local.py).

For n people, total digit budget L and path limit p, minimize the exported cardinality R. A leaf is legal if L ≤ p. Otherwise or additionally, choose any split into a and n−a people and budgets L₁+L₂+d=L. Give both children the remaining path limit p−d. Take ceil(R₁R₂/5ᵈ) for the parent and minimize over feasible choices. Because that expression is monotone, only the smallest child cardinalities matter.

The fast search uses C(n)=ceil(log₅ 8ⁿ), k=C(n)−L and u=p+k as coordinates. If x,y are the children's k values and g=C(a)+C(n−a)−C(n), then d=x+y−g−k and the child u values are u+g−y and u+g−x. The ratio R·5ᴸ/8ⁿ for a subtree is at least one, and parent ratios are at least the product of child ratios. No subtree can exceed the full group's permitted ratio. This also excludes negative k because the root with minimum storage has ratio less than five. All pruning uses integer products. Both versions give the same minima for sizes 1 through 12.

The [synthesized trees](trees.json) have 146 digits and maximum path 30 for a group of 113, and 144 digits and maximum path 10 for the last group of 111. These path minima are within this tree family and group budget. Adding the seven counter positions gives a worst case of 37 probes per edit and a worst-case upper bound of 31 net changes. The path's intermediate arithmetic, temporary sibling values and the fixed tree description are outside those counters.

## Reproduce

Run from this directory. The shared input fixture requires Python 3.10+ and a C++20 compiler.

    python3 -B search.py > /tmp/observer-trees.json
    cmp trees.json /tmp/observer-trees.json
    python3 -B test_local.py
    python3 -B compare.py > /tmp/observer-histogram.csv
    cmp histogram.csv /tmp/observer-histogram.csv
    python3 -B marker.py

[Follow-up: a four-position code with at most two changes including the count](grid/README.md) uses the same storage as the marker design. It trades a slightly higher average for a stricter worst case.
