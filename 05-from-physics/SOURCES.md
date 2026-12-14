# What the December result actually buys us

The [December 12 entry](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/history.md#december-12-2026) adds twelve manuscripts. The [repository authors](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/README.md) describe results at different levels of verification. Treat claims individually. We did not independently verify their proofs.

For this project the most relevant part is [Arithmetic tensor geometry](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/Arithmetic-tensor-geometry-December-11-2026/build/main.tex), especially “Copying an index in the plane”. It builds on [Euclidean geometry in the asymptotic spectrum of tensors](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/Euclidean-geometry-in-the-asymptotic-spectrum-of-tensors-November-24-2026/build/main.tex).

For a diagonal tensor sharing an index with d possible values among a planar set of sites, the geometric quantity is half the perimeter of the convex hull times log₂ d. A segment contributes its length. In the exact setting the allowed local operations are tensor restrictions. The December manuscript considers an asymptotic approximation with divisibility, dyadic precision and relative Frobenius-error hypotheses. One cannot replace those hypotheses with arbitrary electronic noise. A site is a point in an auxiliary plane. Its distance does not come calibrated in seconds, joules or physical trace length.

The [9/4 matrix multiplication claim](https://github.com/openai/math/blob/0a7d702ba75db81ba09de7600adeefcd637588c1/preprints/The-matrix-multiplication-exponent-is-nine-fourths-November-24-2026/README.md) was in the November 24 group. The authors distinguish their Lean scope for formal polynomial identities and division-free circuits. No matrix exponent is assumed by our experiments.

Our approach is to identify exactly which information must be recoverable across a cut, derive the bound again by elementary means when possible, and test the design implications separately.

[Prior challenge in this repo](../00-physics-map/03b-critique-of-assumptions.md) · [Earlier schedule](../01-delete-the-middle/boot-sector-calendar/)
