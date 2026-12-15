# A finite box cannot run the eight edits and rotation on eight line axes

This bound allows arbitrary extra encodings and history. It uses no Euclidean
noise model. The step graph is a finite product of paths. Consecutive sites
on one line are neighbors; jumping over a site is forbidden. We can ignore
arbitrary unvisited points. Call the reachable set S. Its labels are the
observable eight-place agendas. An edit or rotation leading to a different
agenda must go to a neighbor with the required label. From any point there
are eight distinct edit targets. A nonconstant agenda has a ninth distinct
target under rotation, since the number of occupied places is unchanged.

With fewer than eight axes, a point of S maximizing the sum of its coordinates
has too few neighbors. Suppose there are exactly eight axes. Height means that
sum. A move goes up or down by one. Fix an axis i. Let H be the maximum
height. For each nonempty height h write a(h) for the least i-coordinate of
a point of S at that height.

We prove by downward induction two facts at each h starting with H.

1. For **every** s at height h with coordinate a(h), the point s is constant.
   All eight lower neighbors s−e_j have the eight distinct single deviations
   from this constant label. Each of these neighbors must rotate straight
   down its own axis to s−2e_j.
2. Height h−1 exists and a(h−1) ≤ a(h)−2.

For the induction step assume both facts at the higher levels. At the top,
simply omit any references to higher levels.

At a point s as specified there is no reachable upper neighbor, since at h+1
the least i-coordinate is at least a(h)+2. Hence s is constant and all eight
neighbors below are forced. Consider y = s−e_j. Its upward neighbors have
i-coordinate at most a(h)+1. Those at a(h) are constant by the same argument
as for s. Suppose an upward neighbor v of y at a(h)+1 is nonconstant.
It must have an upward neighbor (nine targets). This is only possible if
a(h+1)=a(h)+2. Its upper neighbor must be v+e_i, a minimum point at h+1.
By the higher-level result its single deviation v rotates straight down to
v−e_i = y. This cannot supply any command from y back to v: two distinct
single deviations are not one edit apart, and a singleton or its complement
has rotation period eight. Thus only an undo of the deviation at y can use
an upward neighbor. All eight downward edges must supply the seven other
edits and one rotation.

For j and k distinct, s−e_j−e_k must therefore be an allowed nonconstant
target from both single deviations. Their only such common target is the
double deviation at their two changed positions. Their rotated single
deviations are distinct. This forces the straight edge to be the rotation,
establishing fact 1.

Now z = s−2e_i is a single deviation, so it needs an upper neighbor usable
by a command. Its predecessor s−e_i is unusable by the period-eight argument.
Every other upper neighbor has i-coordinate a(h)−2. At least one must exist.
This proves fact 2. Iterating contradicts finiteness.

Thus at least nine axes are necessary for arbitrary bounded linear sites.
Nine suffice. Seven axes carry individual marks. At (x,y) in the 16 by
16 witness relief16.txt, the printed value p supplies phase and the parity
of x+y+p supplies the eighth mark. Every point has a neighbor with the same
phase and one with phase increased by one modulo eight. These flip the
eighth mark or advance time respectively. See relief.py for a complete check.
The independent-clock version requires ten, because the eight edits alone
require eight axes and iterating a deterministic tick on a single finite
line cannot trace a cycle of length divisible by eight. The unrestricted
nine-axis construction uses longer lines than three, four or eight sites.
