# Fixed device, unknown to both ends

For the precise [two-device support model](README.md) the zero-error rate, in bits per position, is strictly between

    2.498758604891845609 and 2.498758604891845610.

The corresponding effective alphabet is between 5.651988792425212198 and 5.651988792425212199. Only the mathematical model is resolved to this precision. It would be inappropriate to report the characteristics of the physical chips with comparable precision, or to assume these supports from a finite survey will persist.

| Rule imposed on the same observations | Asymptotic bits per position | Positions for 98,304 independent bits |
|---|---:|---:|
| Any chip at each position | log₂ 5 ≈ 2.32193 | exactly 42,338 |
| One chip per word, unknown to both ends | ≈ 2.49876 | **39,342 through 41,931** |
| One chip, known to both ends | log₂ 6 ≈ 2.58496 | exactly 38,030 |

The middle interval is deliberate. The lower endpoint follows from the limiting rate as an upper bound on **every** block rate. The upper endpoint uses just 13,977 blocks of three with the explicit 131-word code, since 131^13977 ≥ 2^98304. Arbitrary joint conversion of bits to base 131 is permitted. No fast update or short query follows from this capacity result.

## Model and reduction

Write M(m) for the largest codebook for m positions. Concatenation is allowed, so M(m+n) ≥ M(m)M(n). Its effective alphabet is the supremum of M(m)^(1/m), also the limit by superadditivity of log M. Let J be the 13-letter core obtained by [removing dominated settings](channel.py) and separating 52 and 59. Write K for the core effective alphabet. The full answer is K+2. Indeed the [binomial decomposition](README.md) bounds M(m) by (K+2)^m. For any b < K and all large k the core has at least b^k words. The missing finitely many low-k terms of (b+2)^m cost only 2^m times a polynomial. Now let b increase to K.

We constrain K by constructing **separate certificates in opposite directions**. An optimizer helps find them but plays no role in accepting them. [witness.json](witness.json) contains only integers. The [checker](certify.py) rebuilds the exact conflict graph from the measured data, checks every membership and bounds every logarithm by rational arithmetic.

For an ordered pair g of chips, write x → y if some observation of x on the first also occurs for y on the second. This denotes *confusability*. Our convention is the complement of the distinguishability graph convention. A loop exists at every letter for every pair, checked from the data. Two different messages must avoid an all-coordinate arrow in **both directions**. The four ordered pairs reduce to three constraints since the fourth reverses the third. We use masks 1, 8 and 2 for pairs (1,1), (2,2) and (1,2), respectively.

## Upper certificate

For each g choose a distribution over cliques. Here a clique is a setting set with **all** ordered arrows, loops included. Its letters need only overlap pairwise. Let w(g,x) be the probability that the random clique contains x. Draw a clique independently at each coordinate of a length-m word. At most one codeword can be in their Cartesian product. Taking expectations gives

    Σ_{u in code} ∏ᵢ w(g,uᵢ) ≤ 1.

Choose nonnegative exponents λ(g) summing to one. Multiply these inequalities by weighted Hölder, or apply the weighted arithmetic–geometric mean inequality to the three products for each word and sum. With v(x) = ∏_g w(g,x)^λ(g) this gives

    Σ_{u in code} ∏ᵢ v(uᵢ) ≤ 1.

Thus K ≤ max_x 1/v(x). The checker verifies the upper bound **3.651988792425212199** on the core by bounding the weighted sums of log(1/w) for each of the 13 symbols individually. It checks every clique against all its ordered pairs.

## Lower certificate

We use a single rational composition P, supported on 0, 17, 19, 22, 34, 36 and 44. Every word has exactly the same number of occurrences of each setting. First treat each g separately.

For one g, divide coordinates into groups. Inside each group give the allowed letters a strict order such that every confusable arrow between different letters points forward. Use all words with the listed symbol multiplicities in that group. If two such words had an arrow in every coordinate, the sum of letter ranks in the second would strictly increase unless they were identical. The sums are fixed by the multiplicities. This works even for a directed relation with some one-way overlaps. It rules out arrows in either direction.

If group j has counts b(j,x) with total b(j) and all groups together contain S symbols, multiply every count by the same integer t. The product of multinomial coefficients is the number of messages. Its natural log divided by tS tends, by Stirling's formula, to

    H_g = (1/S) Σ_{j,x} b(j,x) ln [ b(j) / b(j,x) ].

The partitions differ across g, but the **aggregate counts for each letter are identical**. The checker verifies those counts, finds an ordering of every group by exhaustive search, and certifies exp(H_g) > 3.651988792425212198 for every g. It remains to get all three guarantees in one code. Simply intersecting the three sets of words could fail.

### Combine codes by walks

Here is a direct proof of the required fixed-composition combination step. Take two length-N codes X and Y of the same composition for two different constraints. Truncate the larger to give both the same size M.

1. Make a vertex for each permutation π of the N positions. Give it M outgoing half-edges labeled by πX and M incoming half-edges labeled by πY.
2. Each word of this composition occurs equally often on both sides. For a fixed starting word the number of permutations mapping it to any specified word of the same composition is the product of the factorials of symbol counts. Pair outgoing and incoming half-edges with identical labels, forming directed edges. Multiple edges and loops are harmless.
3. Start at one fixed vertex and follow L edges. Among M^L walks at least M^L/N! share a final vertex. Use the sequence of edge labels of each such walk as a word of length LN.
4. Two different walks first diverge at the same vertex. Their outgoing labels there differ and satisfy the X constraint in both directions. At their **last** differing edge they meet at the same vertex, so the incoming labels satisfy the Y constraint. A coordinate permutation preserves each constraint. The walks therefore give distinct words satisfying both. All words still have the same normalized composition.

For fixed N take L large. The rate penalty ln(N!)/(LN) becomes arbitrarily small. For a third constraint use L concatenated copies of its original code, which have the same new composition and length as the two-constraint code. Truncate and combine again. Start with t large enough for each original multinomial rate, then choose the two walk lengths successively. This proves K ≥ min_g exp(H_g). The proof is existential and the constructions can be enormous.

This argument is a specialization of the theory of Sperner capacities of families of directed graphs. See Gargano, Körner and Vaccaro, *Capacities: from information theory to extremal set theory*, JCTA 68 (1994), 296–316, and [Nayak and Rose](https://web.ece.ucsb.edu/scl/personal/current/jayanth/IEEE_ITT_cmpd.pdf), Theorem 1. No optimality assumption about a numerical search enters either proof.

## Reproduce

    python3 -B certify.py

[Certified output](capacity.txt). Logarithms are natural during the calculation. Scale the argument by a power of two to the interval [1,2], sum 32 terms of the atanh series rounded down individually, and bound the positive tail by a geometric series. The same procedure bounds ln 2. The checker verifies both decimal endpoints on the effective alphabet and the bit rate, including the final finite-length lower bound.

Optional [fit.py](fit.py) uses mpmath to regenerate the integer witnesses. The discovery calculation tried distributions over maximal mutual-confusion cliques and minimized the maximum weighted log inverse coverage. On the active sets, it balances those costs across seven letters and the three entropies across constraints. For a tight clique Q it sets Σ_{x in Q} P(x)/w(g,x) = 1. The group probabilities split these same ratios among acyclic letter sets. Arbitrary small numerical errors in this procedure are acceptable only if the resulting rational witnesses pass the separate certificate check.
