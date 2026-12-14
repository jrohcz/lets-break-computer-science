# Must every query touch seven positions?

In the [fixed-device empirical channel](../README.md), choose one unknown chip for the entire snapshot. At each position the observation can be any recorded read index for that chip and the programmed level. An adversary can independently choose any allowed index at each read. A writer must program the complete snapshot without knowing the chip or any future read outcomes. No side information is allowed. A reader must distinguish all 32,769 integer counts. This experiment permits arbitrary extra positions and fixed logic.

A **nonadaptive** exact query needs at least seven positions by the [upper rate certificate](../CAPACITY.md). There is a [seven-position implementation](../../../path/compound/README.md). For an **adaptive** query the next address can depend on previous read indices. Comparing two messages at a fixed list of six addresses no longer works.

## A lower bound against all decision trees

Give the adversary only chip 1. Every one of its 60 empirical output sets hits at least one of the indices {10, 26, 38, 48, 50, 60}. The adversary can always select one of those six answers. Any tree of depth at most five, including a tree which halts early, can then have at most 6⁵ = 7,776 leaves. A reread cannot help since returning the same index is allowed. Thus at least six reads are necessary. Check the input sets directly with the supplied data.

## Search for a six-read construction

After a prefix of observations there are three kinds of surviving messages. Some are consistent only with chip 1, some only with chip 2 and some with both. Write their counts as (a,b,c). For deciding the existence of a tree, identities can be assigned arbitrarily to slots of the same kind. A read at a node assigns exactly one target to each surviving message, even if it is still compatible with both chips. Each of the 65 possible observations produces another triple with one read less available. Distinguishing a single message takes no more reads.

What looks like a transmitter responding to feedback can be implemented with static storage. Allocate a different address for every possible **observation prefix**, and write the target prescribed at each possible node for the actual message before starting. The decoder uses its prefix to select an address. This is a potentially enormous cost in memory. An upper bound for six reads is 1 + 65 + 65² + 65³ + 65⁴ + 65⁵ positions. How far can that cost be reduced by reusing the same address for mutually exclusive groups of messages?

This question records an ongoing mathematical search. Partial optimizations and the lower-bound calculation preceded this note. There is no statistical test set.
