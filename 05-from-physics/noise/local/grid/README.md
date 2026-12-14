# Two changed positions, including the answer

For the [observed five-symbol model](../../README.md), **43,698 mutable positions** suffice for 32,768 triples and a seven-position query. Every one-bit assignment changes at most **two positions including the answer**. The absolute storage lower bound is 42,338. These figures are storage and edit distances over *settings* in a mathematical model. They do not measure electrical programming pulses. We have no board or production reliability claim.

Two separate lower bounds in this model are met at the same time. Fewer than seven probes cannot distinguish 32,769 answers when the environment can restrict every read to five confusable indices. A one-change bound would force at least 24,576 probes in the worst case by [the neighbor argument](../../README.md). Nothing here establishes a minimum storage size subject to those two targets.

The [marker design](../README.md) sometimes needs a third change. We need the data to move by **one** position specifically along every edge that changes the answer. Other edges can move by two. This distinction is the crucial constraint.

## How to read the construction

Group three people with states a,b,w in 0 through 7. Keep four positions, split into two ordered pairs. Read both pairs. The first pair simultaneously conveys a and one coordinate of w. The other conveys b and the other coordinate of w.

1. Give the possible values of w these distinct points, in order from 0 to 7, in a three-by-three grid.

       (0,2) (0,0) (2,0) (1,0) (1,2) (0,1) (2,1) (1,1)

2. For each pair, the payload x is the state of a or b. If x is in the list (7,3,5,6), store the appropriate grid coordinate and the index of x in the list. These 12 possible pairs form a three-by-four rectangle. All payload transitions that change qualification remain in the rectangle and change just its second digit.
3. For each other x in (0,1,2,4), choose a point outside that rectangle. For each fixed w the four points in a pair must be different. Sets for different values of the corresponding grid coordinate must be disjoint, even as w varies. Thus the first two positions always reveal the first coordinate, and the last two reveal the second. Knowing w then identifies each payload.
4. For each adjacent w,w′ in the three-bit cube, bound the *sum* of the maximum digit distances in the two pairs. The maxima are over the eight possible unchanged values of the respective payload. Require the sum to be at most one if either endpoint is 7, at most two otherwise. Since the payloads are independent, this guarantees the required condition for all 64 choices. Payload edits outside the rectangle can cost two digits but cannot change qualification.

[solve.py](solve.py) gives these constraints to Z3 using 128 three-bit variables. The [witness](code.json) lists two groups of four extra points for each w. Its ordering follows the lists above. No solver is required to [check it](validate.py). The synthesis explores this restricted construction only. Earlier searches in a different family that kept one fixed digit for each near-qualifying person either ruled out particular placements or timed out. A timeout is not evidence of impossibility.

## Verification

- All 512 data words are distinct. [All 4,608 directed single-bit changes](certificate.txt) split into 1,152 changes of one data digit and the counter, 1,008 changes of just one data digit and 2,448 changes of two data digits alone. The code reader also checks its inverse on all 512 words.
- There are 10,922 triples of people and two people left over. The final six bits occupy three ordinary positions with two bits each. One assignment there changes just one data digit if effective. Together the data take 43,691 positions. Add seven for the reflected Gray counter. [Every adjacent count transition changes only one digit](../../observer.txt).
- [Replay](results.txt) matched all 65,536 answers and 32,768 final triples from the same C++ trace, seed 1009. It used 320,178 edit probes and 58,510 position changes. A query uses exactly seven probes. An edit uses at most eleven. The worst change fell from three to two. The mean per effective edit rose from 1.646 to 1.781.

Reproduce in this directory with Python 3.10+ and a C++20 compiler for the shared replay. The optional last two commands synthesize and check another solution. Solver versions may pick different witnesses.

    python3 -B validate.py
    python3 -B replay.py
    python3 -B solve.py > /tmp/observer-grid.json
    python3 -B validate.py /tmp/observer-grid.json
