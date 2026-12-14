# Sacred Assumptions Audit

**Removing the reader is not the same as removing the work.** Rename every variable in an optimized numerical kernel and the executable can stay identical. Move the same kernel's intermediate results from DRAM into registers and its energy demand can change without altering a single user-visible abstraction. Our first question is not how many layers we can erase. It is which costs survive compilation.

This audit tests the strongest version of the thesis: no human ever reads, debugs or maintains the intermediate representation. Inputs, intended outcomes, adversaries, hardware failures and resource limits still exist. A generated replacement must meet the same contract. If it wins by changing the contract, price that concession separately.

## Rules of evidence

- **[HUMAN-UX]** makes a system easier for people to understand, coordinate or operate.
- **[HISTORICAL-HARDWARE-HACK]** solves a contingent engineering problem. It might still be the best solution.
- **[LOAD-BEARING-MATH]** identifies a logical obligation under a stated contract, not a preferred implementation.
- **[PHYSICAL-CONSTRAINT]** identifies a limit imposed by the substrate, not an instruction to keep today's circuit.
- **[PUBLISHED]** marks an attributed result or published model, not necessarily a measurement. **[ESTIMATE]** marks a planning calculation with assumptions, not a benchmark. Equations and exact counts for defined examples are deductions. Test sizes, thresholds and budgets are proposed design choices. No experiment below is reported as completed.

**Default kill rule.** Freeze inputs, output oracle, resource cap and threat model first. Compare against the strongest practical baseline, not just a deliberately slow one. On hardware, alternate paired runs in randomized order, record versions, clock policy and temperature, and report cold and steady-state results separately. Use at least 30 independent pairs and a paired bootstrap 95% confidence interval. Unless overridden, require the lower bound on the primary improvement to exceed 10%, with no more than 5% regression in p99 latency or peak memory and no contract failure. Count setup, conversion, validation and fallback at the expected reuse horizon. A failed gate means keep the baseline for that regime, not a universal impossibility result.

Measure joules over repeated batches with a board meter or a documented energy counter, stating its coverage. Package energy is not whole-system energy. Never relabel simulator steps, cache misses or elapsed time as joules. For models, repeat over independent instances, sweep uncertain parameters and state exactly which claim does not transfer to hardware.

## 01. Binary discretization and aggressive noise suppression

**Classification:** [HISTORICAL-HARDWARE-HACK] for two logic levels; [PHYSICAL-CONSTRAINT] for distinguishability at finite noise, bandwidth and observation time.

**Why humans built it.** A switch with two broad valid voltage ranges and gain can regenerate a degraded signal at each stage. Designers can compose gates without solving the analog dynamics of the whole machine. This is a benefit to machines too. Binary logic does not imply deterministic algorithms, nor does analog hardware imply random answers.

**Hidden tax.** Restoring every intermediate to a digital code spends switching energy and area on decisions the final consumer might never need. But a noisier representation can cost more. With equally spaced levels across a fixed voltage span, four levels leave one third the nearest-threshold margin of two levels. [ESTIMATE] Under independent additive noise, averaging roughly nine samples restores that margin in standard-deviation units. Correlated drift breaks this calculation. Two bits per symbol are not automatically a bargain.

**Survives / dies.** Keep an end-to-end error budget and restoration wherever errors compound. Drop the requirement to quantize after every physical operation. Exact external symbols may still be necessary.

**Kill-test.** On a Linux box, simulate a chain of 32 noisy links carrying the same random bitstream as two-level and four-level symbols. Equalize payload rate, voltage span, total transmission time and receiver sampling budget. Sweep additive noise and static threshold offsets. Charge line switching by the sum of squared voltage changes for equal capacitance, then sweep a per-comparison receiver cost. Require the upper 95% bit-error bound below 0.00001 on independent trials. Kill two-level signaling for a tested channel only if the multilevel link reduces modeled cost per delivered bit under that bound, including the receiver. Publish the receiver-cost crossover. This tests a channel, not an analog computer.

## 02. The global synchronous clock

**Classification:** [HISTORICAL-HARDWARE-HACK] for a common tick; [PHYSICAL-CONSTRAINT] for propagation, settling and finite arbitration time.

**Why humans built it.** Clocked registers turn a continuously evolving circuit into a succession of states. Timing closure and testing become local engineering problems. Modern chips already have multiple clock domains. A GHz label does not mean every transistor switches together.

**Hidden tax.** Clock distribution drives capacitance even when useful state barely changes, unless gated. A fixed period must accommodate the slowest allowed path in its domain. [ESTIMATE] A polling controller ticking at 1 MHz for 100 events per second has about 10,000 tick opportunities per event, not 10,000 times the energy cost. Handshakes, wake-up and buffering can erase the savings.

**Survives / dies.** Preserve causality, readiness, backpressure and safe clock-domain crossings. Drop universal periodic evaluation. Asynchronous arbitration still faces metastability; removing the clock does not promise a bounded resolution time for every arrival.

**Kill-test.** Feed a cheap MCU timestamped pulses from a second board. Compare polling, timer-gated polling and interrupt-driven sleep, all running the same counter and response toggle. Sweep sparse, bursty and saturated traffic. Meter the target rail and capture pulse-to-response delay with a logic analyzer. Require zero missed pulses and a 100 microsecond deadline; rank by joules per pulse against the best periodic mode. A win deletes periodic software servicing, not the MCU clock. A claim about clockless silicon still needs matched circuits.

## 03. Von Neumann memory and compute separation

**Classification:** [HISTORICAL-HARDWARE-HACK] for a remote shared store; [PHYSICAL-CONSTRAINT] for moving information across distance.

**Why humans built it.** A reusable arithmetic unit and dense general storage were cheaper and easier to repurpose than dedicated circuitry for every problem. Buses and cache hierarchies amortize transfer costs. The stored-program principle does not require distant DRAM, and caches are often the remedy, not the disease.

**Hidden tax.** [PUBLISHED] Mark Horowitz, [Computing's Energy Problem, ISSCC 2014](https://doi.org/10.1109/ISSCC.2014.6757323), [paper and Figure 1.1.9](https://gwern.net/doc/cs/hardware/2014-horowitz-2.pdf), gives rough 45 nm, 0.9 V costs of 0.1 pJ for a 32-bit integer add and 3.7 pJ for a 32-bit floating-point multiply. The paper's prose puts a DRAM access at 1 to 2 nJ. [ESTIMATE] That is on the order of 10,000 integer-add energies per access in that model. It is not a per-word ratio for a current laptop, an instruction cost or a predicted speedup.

**Survives / dies.** Keep persistent state, communication and consistency where consumers must agree. Drop compulsory round trips to a central representation. Sometimes recomputing a value is cheaper than transporting it.

**Kill-test.** On a CPU, run four unsigned 32-bit pointwise transforms on arrays ranging from L1-sized to several times last-level cache. Compare separate passes, cache-blocked passes and a fused vectorized loop. Check generated code and every output. [ESTIMATE] With no reuse between passes and ignoring write allocation, four reads and four writes cost about 32 bytes per element versus 8 fused. Measure elapsed time per element and, where available, memory-controller bytes. Require a time win over the best unfused version and traffic evidence before attributing it to DRAM. This tests intermediate materialization, not processing inside a memory cell.

## 04. Planar lithography and two-dimensional layouts

**Classification:** [HISTORICAL-HARDWARE-HACK] for predominantly planar active layouts; [PHYSICAL-CONSTRAINT] for heat removal and finite communication channels.

**Why humans built it.** Patterning, inspecting and aligning successive layers on a wafer scales well in manufacturing. Metal routing, stacked memory and transistor structures already exploit depth. The actual question is how much useful computation should occupy that depth.

**Hidden tax.** Long horizontal routes consume wire resources and delay signals. For a fixed pitch and compact regular grids, characteristic side length scales as the square root of site count in 2D and the cube root in 3D. A cube also has less exposed area per site as it grows. Optical links pay conversion and routing costs; reaction-diffusion systems pay transport and reset costs. Neither medium guarantees useful all-to-all connectivity.

**Survives / dies.** Preserve a physically realizable embedding, cooling path and signal budget. Drop the assumption that the best embedding is flat. A workload with local planar dependencies may still prefer it.

**Kill-test.** Use a laptop routing simulator to place 4,096 equal compute sites on a 64 by 64 mesh and a 16 by 16 by 16 mesh. Run stencil, random permutation and reduction traffic with equal aggregate link budget, injection demand and total power cap. Optimize placement in both with equal search time. Sweep vertical link latency, via density and sustainable interior power; throttle sites exceeding the declared thermal model. Compare completed jobs per simulated second, enforcing equal maximum modeled temperature. Reject a volume advantage that exists only with free vertical links or unlimited cooling. This model cannot establish fabrication yield or optical efficiency.

## 05. Sequential ISAs and fetch-decode-execute

**Classification:** [HISTORICAL-HARDWARE-HACK] for repeating an instruction stream; [LOAD-BEARING-MATH] for ordering observable dependent effects.

**Why humans built it.** A stable instruction set architecture (ISA) lets many programs share a datapath and survive hardware revisions. A program counter compactly represents repeated control. Superscalar processors already violate sequential internal execution while preserving required observations.

**Hidden tax.** Repeated fetch, decode, scheduling and retirement can dominate small operations. A spatial circuit trades these for configuration, wires, buffers and idle resources. [ESTIMATE] If configuration takes 10 ms and saves 1 microsecond per item, roughly 10,000 items merely repay setup. A faster kernel can lose the whole job.

**Survives / dies.** Keep true dependencies, explicitly required ordering, exception semantics and an interface for supplying work. Drop a program counter per operation in stable dataflow regions. A graph is not inherently parallel if its critical path is serial.

**Kill-test.** On one small FPGA, compare a tuned soft-core loop with a streaming circuit implementing the same fixed-point eight-tap filter. Use identical input and output buffers, widths, overflow semantics, device budget and host path. Include a soft-core variant with multiply-accumulate support. Report timing closure, resource use and total time from configuration through verified output versus batch size. Kill instruction dispatch for this region only where the circuit wins within the same resource ceiling. An unrolled circuit spending more multipliers is a specialization result, not a clean measurement of decode cost.

## 06. General-purpose operating systems

**Classification:** [HUMAN-UX] for the conventional POSIX vocabulary; [HISTORICAL-HARDWARE-HACK] for a particular process, thread, syscall and virtual file system design.

**Why humans built it.** Time-sharing made expensive machines useful to many people. Files named durable state, processes allocated ownership, threads exposed concurrency and syscalls mediated privileged operations. These conventions also support portable tools and independent failure recovery.

**Hidden tax.** Crossings, copies, scheduling jitter, metadata and unused services can burden a dedicated appliance. Count actual crossings: a buffered library call need not issue a syscall. Removing a scheduler can instead force every device driver to reinvent waiting, cancellation and fairness.

**Survives / dies.** A single-owner controller can drop paths, processes and a general scheduler. Keep resource arbitration, recovery, deadlines and enforced ownership wherever parties compete. A single-process Linux executable has not deleted Linux.

**Kill-test.** Build a framed UART logger on an MCU with a POSIX-capable RTOS and on bare metal with a static event loop. Share the driver where possible, record format, durable storage, buffering, watchdog and power-loss policy. Include a stripped RTOS build without POSIX wrappers to isolate the API cost. Replay identical bursts and interrupt power during writes. Require identical recovered records under the stated commit rule and no dropped accepted frames. Rank by flash bytes with a fixed RAM cap and response deadline. If the stripped RTOS ties bare metal, delete the unused interface, not the scheduler.

## 07. Linear byte-addressable mutable RAM and pointers

**Classification:** [HISTORICAL-HARDWARE-HACK] for byte addresses and raw pointers; [LOAD-BEARING-MATH] for preserving distinctions between states that future queries can observe.

**Why humans built it.** Uniform addresses simplify load/store circuits, dynamic allocation and separate compilation. Mutation avoids copying large structures. Pointer identity is convenient when many references must observe the same update.

**Hidden tax.** Pointer chasing serializes dependent loads. Mutable aliases can block vectorization and parallel scheduling. For a graph with one million edges, replacing one 64-bit target pointer per edge with a 32-bit index removes exactly four million payload bytes before alignment, metadata or conversion. Immutability can add allocation, compaction and reclamation costs.

**Survives / dies.** Preserve identity only when observed, plus lifetime and update visibility. Drop arbitrary address arithmetic in favor of handles, relations, immutable batches or streams. Indices into arrays still use RAM.

**Kill-test.** Replay graph insertions and breadth-first queries on a laptop. Compare pooled pointer lists, packed mutable index lists and immutable compressed rows with a delta log. Sweep queries per update, include rebuild time and retained snapshots, and compare every distance vector to an independent oracle. Rank by total trace time within the same memory cap. A packed mutable win indicts pointer layout, not mutation. An immutable win only on read-heavy traces sets a workload boundary.

## 08. Textual languages, names, objects and modules

**Classification:** [HUMAN-UX] for spelling and naming conventions; [LOAD-BEARING-MATH] for distinctions used in binding, abstraction contracts and compositional reasoning.

**Why humans built it.** Text fits keyboards, printouts, diffs and review. Objects and modules localize change and let teams reason about components without expanding entire programs. A machine search procedure can benefit from the same decomposition.

**Hidden tax.** Parsing and name resolution consume build resources. Dynamic lookup or boxed objects can burden execution, but syntax alone need not cost a single runtime instruction. Machine-only graphs also require serialization, validation and search. Removing names can make canonicalization harder if the replacement has unstable node identities.

**Survives / dies.** Drop prose identifiers and source layout when neither reflection nor linking observes them. Keep binding, types, effects, stable external symbols and useful subproblem boundaries. A module need not become a runtime object.

**Kill-test.** Generate a finite arithmetic DAG corpus. Feed the same compiler backend through readable source, alpha-renamed source and direct typed graph construction. Hold optimization flags, linkage, arithmetic semantics and debug settings fixed. Compare canonical IR, stripped machine code, build time including graph construction, and peak build RAM. Identical instruction and data sections under the same layout refute a runtime tax from names in those cases. Delete the text stage only for an end-to-end build win. Test dynamic versus statically resolved dispatch separately, not as evidence against text.

## 09. Compile once, then run

**Classification:** [HISTORICAL-HARDWARE-HACK] for a fixed optimization phase.

**Why humans built it.** Ahead-of-time compilation amortizes expensive analysis and makes deployment predictable. Interpreters, dynamic translation, profile-guided compilation and just-in-time compilation already contest the premise that static execution is universal.

**Hidden tax.** Static code may pay for cases that almost never occur. Continuous specialization pays profiling, compilation, code-cache, validation and deoptimization costs. For setup cost C and positive net saving s per item including guards, break-even requires more than C/s items before the assumptions change. No amount of reuse rescues a nonpositive s.

**Survives / dies.** Keep a trusted fallback, specialization guards, resource limits and a way to invalidate stale assumptions. Drop the fixed moment at which optimization must end. A learned policy may propose a version without deciding its correctness.

**Kill-test.** Stream fixed-width records through changing filter predicates. Compare optimized generic code, offline profile-guided code, a static menu of specialized kernels and runtime-generated kernels. Use held-out traces with stable, drifting and rapidly alternating predicates. Charge profile collection, code generation, checks and fallback; compare exact outputs. Rank by total trace time, reporting worst pause and executable memory. If menu selection wins, runtime adaptation pays but runtime compilation does not. Test a learned selector against a frequency threshold under equal training and execution accounting.

## 10. Exact bitwise determinism

**Classification:** [LOAD-BEARING-MATH] when the contract specifies exact bytes; [HUMAN-UX] when identical replay is merely a debugging convenience.

**Why humans built it.** Exact replay makes failures reproducible and distributed replicas easier to reconcile. Protocol encodings, integer accounting and consensus may require exact observations. A scientific estimator or sampler may instead require an error bound or the right probability law.

**Hidden tax.** Fixed reduction orders, extra precision and deterministic scheduling can limit throughput. Approximation moves cost into calibration, tail checks and fallback. Deterministic output can be consistently wrong; a sampler returning the correct mean can still have the wrong distribution.

**Survives / dies.** Keep exactness for discrete obligations and a specified metric, domain and failure probability elsewhere. Drop bit identity where the consumer cannot distinguish admissible outputs. Stochastic execution does not excuse systematic bias.

**Kill-test.** Reduce arrays of finite float32 values on a multicore CPU. Compare a fixed-tree vectorized baseline against unordered block reductions at the same precision, then vary precision separately. Use an exact integer superaccumulator as offline oracle. Require absolute error at most 0.00001 times the sum of absolute inputs, including cancellation and extreme-exponent stress cases. Count every fallback. [ESTIMATE] With zero failures in 30,000 independent arrays from a frozen distribution, the one-sided 95% failure-rate upper bound is about 0.0001 (rule of three), not a worst-case proof. Kill fixed order only for a throughput win within the agreed statistical contract. A deterministic fixed tree may be just as parallel.

## 11. Security and fault isolation boundaries

**Classification:** [LOAD-BEARING-MATH] for noninterference or authorized access under a declared threat model; [PHYSICAL-CONSTRAINT] when faults cross shared power, thermal or memory domains.

**Why humans built it.** Shared machines needed protection from buggy and hostile tenants. Memory management units (MMUs) enforce mappings, capabilities convey limited authority, and authenticated cryptography protects messages across untrusted channels. These solve distinct problems. Encryption does not confine a local writer.

**Hidden tax.** Address translation, protected crossings, capability metadata, message authentication and redundant fault domains consume resources. Some alternatives save crossings but enlarge the code trusted to enforce the policy. Removing the check while assuming every input is honest changes the experiment.

**Survives / dies.** Keep enforced authority, integrity, availability budgets and recovery appropriate to the model. Drop a particular process boundary only if another mechanism discharges the same obligations. A type checker alone does not prevent power faults or timing leakage.

**Kill-test.** Run two synthetic tenants using separate Linux processes and then two isolated WebAssembly instances in one process. Declare the host and runtimes trusted, exclude side channels and physical faults, and require private memory, explicit message-only communication and bounded work per request. Use a fixed test suite of invalid guest operations, traps and timeouts. Check that the peer's state, progress and authorized outputs are preserved. Compare p99 request latency under the same quotas and payloads. One violation vetoes replacement. A clean suite supports a performance comparison, not a proof of isolation. Do not remove authentication on any untrusted transport.

## 12. Formal specification and proof-carrying verification

**Classification:** [LOAD-BEARING-MATH] for a semantic claim and valid evidence when universal assurance is required; [HUMAN-UX] for any particular proof language or notation.

**Why humans built it.** Types and machine-checked proofs let people rely on properties without inspecting every execution. Proof-carrying code separates expensive discovery from a recipient's verification. With no human reader, this distinction becomes more valuable, not less.

**Hidden tax.** Specification, proof search, certificates, checking and maintenance of the trusted computing base have real build and deployment costs. A universal verifier deciding arbitrary nontrivial semantic properties of all unrestricted programs is impossible in general. Narrow the language, bound the problem or accept incomplete automation. A proof about a source graph does not automatically cover emitted bytes.

**Survives / dies.** Preserve the acceptance relation, assumptions and chain from the checked artifact to execution. Drop handwritten proofs and mandatory use of any one prover. Type soundness is not functional correctness. An SMT solver's verdict adds trust unless independently checked. A Lean kernel checks a formal statement, not whether that statement captured the intended world.

**Kill-test.** Generate loop-free 16-bit arithmetic rewrites with two inputs, explicit wraparound and fixed shift semantics. Include deliberately incorrect variants with rare counterexamples. Compare randomized differential tests, direct SMT equivalence checking and a proof-producing path with independent certificate replay against the same serialized expressions. Exhaustively enumerate a reduced 8-bit version to cross-check the harness. Reject unknown results and timeouts for deployment; count them against coverage. At equal accepted-correct coverage and zero known false accepts, compare recipient validation time and total producer-plus-recipient time across reuse counts. Drop certificate transport if fresh checking wins at the target fan-out. Finding one tested-but-wrong rewrite kills testing alone as a universal guarantee. Neither route proves a native backend unless that translation is covered too.

## Synthesis table: easiest to delete tomorrow to hardest load-bearing skeleton

Rank measures the difficulty of removing the stated convention while preserving the original service on accessible hardware. It does not rank theoretical importance or expected speedup. The last rows separate a replaceable mechanism from an obligation that cannot be removed under the stated contract.

| Rank | Pillar | First thing to delete | What resists deletion |
| ---: | --- | --- | --- |
| 1 | 08. Text and names | Human spelling inside generated kernels | Binding and observable symbols |
| 2 | 09. Static compilation | A fixed optimization schedule | Amortization and valid fallback |
| 3 | 07. Linear mutable RAM | Raw pointers in closed data structures | State, lifetime and observable identity |
| 4 | 06. General OS | Unused POSIX services on one-purpose devices | Arbitration and recovery |
| 5 | 10. Bitwise determinism | Replay requirements for tolerant outputs | Exact contractual decisions and error limits |
| 6 | 03. Memory/compute split | Materialized intermediate arrays | Communication across distance |
| 7 | 05. Sequential ISA | Repeated dispatch in a stable kernel | Dependencies and observable effects |
| 8 | 02. Global clock | Periodic service of sparse events | Settling, causality and arbitration |
| 9 | 04. Planar geometry | Flat placement where stacking pays | Cooling, yield and routing |
| 10 | 01. Binary levels | Intermediate regeneration where noise is tolerable | Reliable discrimination |
| 11 | 11. Isolation | A specific boundary implementation | Authority under mutual distrust |
| 12 | 12. Formal assurance | A particular prover or certificate format | Meaning and evidence for universal claims |

## Top 3 concrete first experiments

1. **The zero-cost naming control** (`02-alien-ir/`, pillar 08). Build a seeded DAG generator, a readable emitter, a renamed emitter and a direct LLVM IR path. Save canonical IR, section hashes, build time and peak RAM per seed. Start with the two textual variants so a code difference exposes a confound before comparing graph representations. A null result matters: deleting the most obviously human layer may save no runtime work.
2. **The materialization crossover** (`01-delete-the-middle/`, pillar 03). Put the four transforms, blocked and fused variants and scalar oracle in one native harness. Sweep array size and block size; save nanoseconds per element, vectorization reports and controller traffic when available. Plot the first working-set size where fusion beats blocking. This is the best initial candidate for a measurable execution win without changing the answer.
3. **The hostile rewrite tournament** (`02-alien-ir/`, pillar 12). Reuse the DAG generator with a bit-vector interpreter and inject a rewrite that changes the answer for exactly one input pair. Compare random testing with SMT counterexamples first, then add independent proof replay. Save each rejected expression, witness or certificate, tool versions, verification time and artifact size. The first useful deliverable is a tiny wrong program that passes the fast test suite but demonstrably violates its contract.

The bet worth testing is narrower than a two-layer computer: **erase representations that force unnecessary work, not representations that merely explain it.** A machine may rediscover modules, schedules, buffers and proof boundaries because they reduce search, traffic and risk, even if it never rediscovers readable source code.
