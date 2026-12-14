# 00-physics-map: First-Principles Map & Cross-Critique

Before trying to tear down 70 years of Computer Science, we first mapped what is **actually physical**, what is **historical human UX**, and **where our own map is still blind**.

Every document here was independently authored and then subjected to a hostile cross-critique from a separate adversarial reviewer.

## Documents

1. **[`01-physical-substrates.md`](01-physical-substrates.md)** - Bottom-up map of computation in physics (state, transport, nonlinearity, energy/reversibility, noise-as-resource, readout), taxonomy of 8+ non-CMOS substrates, epistemic grading (`[EMPIRICAL]` / `[THEORY-MODEL]` / `[ENGINEERING-CONVENTION]`) of physical limits, and where even the physics map may be wrong.
2. **[`02-sacred-assumptions.md`](02-sacred-assumptions.md)** - Systematic audit of 12 foundational CS & hardware pillars (binary, global clock, von Neumann split, 2D silicon, ISA, general OS, mutable RAM, textual languages, static compilation, bitwise determinism, isolation/MMU, formal verification) with hidden-cost estimates and falsifiable kill-tests.
3. **[`03a-critique-of-substrates.md`](03a-critique-of-substrates.md)** - Hostile red-team critique of `01-physical-substrates.md`: attacks loose analog cutoffs, hidden ADC/DAC conversion overhead (7.2% to 89% under the map's own numbers), chip-level vs. core-level neuromorphic accounting, overstated linear-feedback/factoring claims, and missing fabrication/calibration physics.
4. **[`03b-critique-of-assumptions.md`](03b-critique-of-assumptions.md)** - Hostile red-team critique of `02-sacred-assumptions.md` and the first live prototype (`01-delete-the-middle/boot-sector-calendar/`): attacks the "frozen-contract fallacy," clean-room toy kill-tests, unpriced synthesis-time TCB/migration costs, and steelmans why 70 years of CS repeatedly re-invents the middle.

## What Survived Cross-Critique (Core Takeaways)

- **Move universality from runtime to synthesis time.** Human-readable syntax itself costs almost nothing at runtime. The real tax is keeping an entire general-purpose runtime/OS/data-movement stack alive every millisecond just to save human programmer effort.
- **Not everything above physics is "just UX."** Binary restoration solves real exponential noise scaling across deep gate chains; isolation (MMU / capabilities) and formal verification become *more* essential, not less, once humans stop reading the middle layers.
- **Data movement beats arithmetic.** In modern hardware, hauling bytes across memory hierarchies costs orders of magnitude more energy and time than computing on them - which makes in-memory / fused / event-driven execution (like `HLT`-until-event or charge-sharing DRAM logic) far higher leverage than language syntax.
- **The real wall is the dirty outside world.** `01-delete-the-middle/boot-sector-calendar/hodiny.bin` boots cleanly on real SeaBIOS (`80x25` VGA text, live RTC read, `0.0 mIPS` idle in `HLT`) in 512 bytes - proving how tiny a single-purpose event-driven machine can be. The real scientific test now is climbing the **dirty-world ladder** one requirement at a time:
  1. **Rung 0 (Done):** 1 hardware interrupt (RTC clock), static schedule -> **512 bytes**, `0.0 mIPS` idle.
  2. **Rung 1 (Next):** Add a **2nd asynchronous interrupt** (local keyboard / schedule edit) -> forces register context saving (`push/pop`) and shared-state synchronization.
  3. **Rung 2:** Crash-safe persistence & live schema migration without losing state.
  4. **Rung 3:** Untrusted external I/O (network / TLS / multi-user sync) -> measures exactly how much "OS" and isolation is forced back by an adversarial world vs. what remains pure historical bloat.
