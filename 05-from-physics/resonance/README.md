# When the right answer is in the material but out of reach

**Model and simulation.** A chain of coupled resonators can represent
the exact population count in its spectrum. A single changed input can
alter that count while leaving **every exterior impulse measurement**
within the allowed error of the original response, for all times.
Distributed access recovers the answer. This example separates the
existence of a collective observable from the cost of reading it.

[Česká interaktivní ukázka](pokus.html) · [Plan before simulation](PLAN.md) ·
[Access proof](ACCESS.md) · [Width proof](WIDTH.md) · [Outputs](checked.txt)

## What was kept

Use the [same question](../PROTOCOL.md) as the mask experiments. Among
32,768 positions, count the positions where all three properties hold.
Each source can set its own control without knowing the other two. All
assignments, including repeated ones, must be reflected in the next
snapshot. Reading uses a frozen configuration, with waves reset before
preparation. Mid-read edits, persistence after power loss and delivery of
remote controls are excluded. There is no incremental counter.

The [previous machine](../geometry/radix/README.md) started by choosing
an alphabet and composing gates. Here the primitive is a linear wave
equation. The input changes its coefficients. At each position, each
absent property independently contributes the same positive detuning.
With bounded couplings the modes split into four bands. Counting the
modes in the lowest band gives the answer. No instruction schedule,
decision at every interaction or local logic restoration is specified.

The inputs are still yes/no and physically matched by position. The
model requires 3n held settings, n wave amplitudes and a structured
coupling geometry. The detuning shifts already distinguish four cases
locally. A local count of missing properties is implicit in this
particular physical encoding. The readout requires a calibrated linear
combination and a final rounding decision. These are substantial costs.

## Two results about observation

Use unit drive and detection vectors, amplitude damping 0.1 and absolute
sample error bounded by one part per million of the unit scale. Errors
may be correlated. The values are model assumptions, with no claim that
the archived RRAM or ESP boards implement them.

* **Connected chain.** Leave 25 consecutive sites untouched. Two pairs
  of detuned regions can hide a central change from all the remaining
  sites even with every coupling fixed at one. The operator norm of the
  change in the exterior impulse response stays below 7.61 × 10⁻⁸ at
  every time. The two sets of permitted readings overlap. Thus an
  instrument with a fixed set of contacts needs access to at least
  1,310 sites to succeed on all inputs. This counts sites, including
  those excited collectively by one port.
* **Distributed reading.** Use 48 patterns covering all sites. A pattern
  excites every 48th site simultaneously and measures its return at 57
  instants. A fixed filter bounds the absolute error before rounding by
  0.043752 for every allowed input and static perturbation. This uses
  2,736 scalar observations and assumes ideal normalization, timing and
  loss compensation within the error budget. The maximum wait after
  each preparation is about 5.60 in inverse coupling units.

A large physical system is doing work in both cases. The ability to
distribute the drive over the body changes what the receiver can know.

| Simulation with 32,768 sites | Reference | Distributed estimate | Same filter with one uniform pattern |
|---|---:|---:|---:|
| All properties present | 32,768 | 32767.99998 | 32767.99989 |
| All absent | 0 | 0.00000 | 0.00000 |
| Alternating | 16,384 | 16384.00000 | 12410.41398 |
| Mixed with static disorder | 4,048 | 4048.00000 | 3765.64067 |
| Same settings except one assignment | 4,047 | 4047.00000 | 3764.75300 |

The last column is a failed estimator. The proof about any exterior
receiver is separate. Off-the-shelf simulation uses numbers and a CPU
to predict the wave response. No physical resonator was built.

## Did we put independent positions in by hand?

Yes, in the chain. For a second test we removed this premise entirely
from the controls. Permit three arbitrary whole-set matrix functions
that add independently. Keep n modes, a fixed threshold and a gap g
from the threshold on each side.

[The width argument](WIDTH.md) shows that the total span of resonance
centers across all inputs is at least 6g. At equality **the entire
family has to share an orthogonal basis with one direction per item**.
The common directions could be spread over the material. For every
strictly larger budget there are examples with no common proper nonzero
invariant subspace. The proof also quantifies near-equality. This is a
constraint on a specific observable and an additive input interface.
It neither establishes a universal requirement for digits nor rules
out other physical observables.

The spectral projector has a determinant identity that gives the exact
[arithmetic tensor](../geometry/radix/ARITHMETIC.md) from the earlier
experiment. The error analysis here uses the actual response model.

## Reproduce

Download the folder and open `pokus.html` locally for the 33-site Czech
example. The page has no external dependencies. For the full checks
use Python 3 with NumPy and SciPy. Recorded with Python 3.12.14,
NumPy 2.3.5 and SciPy 1.17.0.

    python3 -B certificate.py
    sh check.sh

[certificate.py](certificate.py) only uses the standard library. The
script checks exact rational inequalities. [rigidity.py](rigidity.py)
tests all 4,096 inputs in each of two four-mode families. [waves.py](waves.py)
checks all 256 detuning patterns on four sites, compares propagation
with a small dense solver and runs five full-size cases. The displayed
floating-point results can vary slightly by platform.

## Limits that matter physically

The [physics critique](../../00-physics-map/03a-critique-of-substrates.md)
asks what it takes to acquire, preserve and measure a mode. Actual
couplings, preparation and reset work, fan-out, sample phase, perturbation
by measurement, nonuniform loss, bandwidth and thermal noise remain
unmeasured here. A laboratory falsification would first measure the
port-to-port impulse response on a short chain for the paired central
settings. It would have to establish the **joint** error envelope
independently. A few matching traces cannot certify the worst-case claim.
No conclusion about execution speed, energy savings or the fraction of
conventional software attributable to human interfaces follows.
