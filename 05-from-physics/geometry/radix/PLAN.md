# Which operations actually need two states?

Start with the exact separated-mask task in [the protocol](../../PROTOCOL.md).
Keep the answer at C. Read the critique of [the signaling experiment](../../../00-physics-map/03b-critique-of-assumptions.md)
as a requirement to test composition as well as transmission.

* Derivation. Test a new mixture of two-way and three-way cuts for the unit
  equilateral triangle against the [previous bound](../three/README.md).
  The charge on any individual segment must fit its length. A single
  violation invalidates that certificate.
* Arithmetic check. Change the local basis of the exact count tensor over
  the integers. Test the diagonal identity and a split into a dyadic term,
  a small residual and a divisible residual. A small ordinary error alone
  does not certify the hypotheses.
* Machine. Compare isolated positions with pairs of positions under a
  fixed encoding closed under intersection. Use the independent
  [union of observed supports](../../noise/README.md) at drift radii 0
  through 9. Both packing and matching upper witnesses must hold.
* Construct a ternary merge with only ternary arithmetic in its data path.
  Check every valid operand pair, every three-input composition, restoration
  on every allowed scalar reading and chains of 32 merges. A wrong state
  vetoes the machine even if its final count happens to match.
* Exclude physical cost claims. No traces of ternary gates, timing, power,
  fan-out or program endurance were captured here. The numerical tests
  complement the proofs and cannot validate the source manuscript.

These are analytical predictions and deterministic checks. There is no
training, selection on a held-out test or hardware run.
