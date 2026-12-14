# Adversarial Critique of the Sacred Assumptions Audit and First Prototype

This document red-teams `00-physics-map/02-sacred-assumptions.md` and the first concrete artifact in `01-delete-the-middle/boot-sector-calendar/`. The audit does real work: it rejects hand-wavy claims about "deleting everything" and insists on honest baselines, confidence intervals, and explicit contracts. That discipline is valuable. It is also where the audit's deepest blind spots hide.

The core problem is straightforward: **`02-sacred-assumptions.md` tries to dismantle 70 years of computer science using the exact experimental framing, toy workloads, and closed-world assumptions of conventional micro-benchmarking.** As a result, its hardest hits land on strawmen (like alpha-renaming local variables or polling on an idle MCU), while the actual load-bearing walls of modern computing (dirty-world I/O, shifting informal intent, untrusted networks, and runtime evolution) sit quietly outside every proposed kill-test.

---

## 1. Hidden Dogmas and Blind Spots in `02-sacred-assumptions.md`

### 1.1 The Frozen-Contract Dogma
The audit opens its rules of evidence with: *"Freeze inputs, output oracle, resource cap and threat model first... A generated replacement must meet the same contract."*

That rule is standard systems-benchmarking hygiene, and it quietly begs the biggest question in the entire project. Most of the "middle" in real computing does not exist to evaluate a frozen mathematical function `f(x)` faster. It exists because **human intent is informal, incomplete, contradictory, and continuously mutating.**

A frozen output oracle works cleanly for an 8-tap FIR filter, a float32 reduction, or a 16-bit arithmetic DAG. It collapses for a calendar, a browser, a payment ledger, or a distributed database, where "the contract" includes unstated social expectations, shifting statutory rules (time zones, daylight saving changes, tax codes), partial-failure semantics, and third-party bugs discovered only after deployment. Pillar 12 concedes in one sentence that *"A Lean kernel checks a formal statement, not whether that statement captured the intended world,"* yet the rest of the document builds its entire verification and benchmarking methodology as if a crisp formal oracle were already on the table. When the specification itself is the moving target, eliminating runtime flexibility in favor of static synthesis does not remove complexity; it traps the system behind a brittle formalization bottleneck.

### 1.2 Clean-Room Kernel Bias (Ignoring Dirty-World I/O and Protocol Entropy)
Scan the 12 proposed kill-tests and the top 3 experiments:
- A 32-link synthetic noise simulation (Pillar 01)
- Pulse-counting on an MCU (Pillar 02)
- Four pointwise `uint32` array transforms (Pillar 03)
- A mesh routing simulator (Pillar 04)
- An 8-tap fixed-point FIR filter (Pillar 05)
- A framed UART logger (Pillar 06)
- Synthetic graph BFS (Pillar 07)
- A finite arithmetic DAG (Pillar 08)
- Fixed-width record filtering (Pillar 09)
- Float32 array reduction (Pillar 10)
- Two synthetic Wasm/Linux tenants with trusted host/runtime and no side channels (Pillar 11)
- Loop-free 16-bit two-input arithmetic rewrites (Pillar 12)

Not a single test touches **dirty-world I/O**. Real systems spend the bulk of their code and architectural complexity mediating between clean logic and hostile or broken external reality: flaky USB descriptors, quirky ACPI and PCIe firmware, lossy wireless links, TLS 1.3 handshakes with certificate chains and downgrade protection, HTTP/3 congestion control, NVMe flash translation layers under abrupt power loss, Unicode bidirectional text shaping, and interoperability with broken peers that violate RFCs.

Operating systems, standard libraries, and runtimes are not merely bloated abstractions over arithmetic. They are accumulated defensive armor against non-ideal hardware and other people's software. Testing "delete the middle" exclusively on closed, array-in/array-out kernels measures the easiest 5% of computing and extrapolates to the hardest 95%.

### 1.3 Conflating Synthesis-Time Universality with Runtime Mutability
The underlying premise of "deleting the middle" is that universality can move from runtime (an OS, interpreter, or generic engine) to synthesis time (a compiler or generator that emits a specialized bare-metal artifact).

That trade only holds when **the rate of change in intent, schema, data topology, and environment is orders of magnitude slower than the synthesize-verify-deploy-migrate cycle**, and when a single authority owns the state. The moment a system accepts live schema changes, multi-user concurrent edits, dynamic plugins, or unpredicted queries at runtime, the synthesizer and verifier must run *online*. An online synthesizer with a state migrator, resource arbitrator, and fallback path is not the absence of a runtime; it is a runtime with a much larger and less auditable trusted computing base (TCB).

### 1.4 Unpriced Synthesis-Side Energy, Latency, and Fleet-Wide Security TCB
The default kill rule notes that experiments should *"Count setup, conversion, validation and fallback at the expected reuse horizon,"* yet the individual pillars treat the generator, prover, and toolchain as nearly free external machinery.

In practice, pushing complexity into bespoke synthesis creates two unpriced liabilities:
1. **TCB migration, not TCB reduction:** If every deployed service is a custom bare-metal binary synthesized from intent, any bug in the synthesizer, code generator, or verification harness becomes a privileged hardware-level compromise across the entire fleet.
2. **Patching and response cost:** In a layered system, patching a critical crypto bug, microarchitectural side channel, or protocol vulnerability means updating one shared library or kernel. In a synthesized middle-free fleet, every single artifact must be re-synthesized, re-verified, and reflashed atomically without losing live state.

### 1.5 Single-Pillar Localism on Conventional Silicon
By enforcing a strict incrementalist gate (>10% primary improvement, <=5% p99 latency or peak memory regression, 30 paired runs on accessible Linux/MCU/FPGA hardware) *one pillar at a time*, the audit recreates the exact local-optimum trap of mainstream architecture research.

Today's 12 pillars are co-adapted to one another. A sequential ISA is subsidized by out-of-order silicon and cache hierarchies; caches are subsidized by linear virtual memory; virtual memory is subsidized by the OS and MMU. Isolating one pillar on hardware engineered for all 12 guarantees two opposite distortions:
- **False negatives** on genuinely radical co-designs (which pay severe emulation penalties when forced onto stock x86/Linux hardware).
- **False positives** on trivial micro-optimizations (like loop fusion or interrupt-driven MCU sleep) that look like "killing a pillar" when they are actually textbook techniques inside the existing paradigm.

---

## 2. Pillar-by-Pillar Pushback

The classifications and kill-tests in `02-sacred-assumptions.md` are uneven. Several kill-tests measure a completely different phenomenon than the pillar they claim to evaluate, and several classifications mislabel load-bearing constraints as mere UX or historical accidents.

| Pillar | Weakest Claim / Classification | Why the Proposed Kill-Test Measures the Wrong Thing |
| --- | --- | --- |
| **01. Binary discretization** | Treats multilevel links as a proxy for abandoning binary logic. | Simulating a 32-link chain with additive noise and `sum(Delta V^2)` line cost tests **PAM-4 vs NRZ signaling** (already standard in PCIe 6.0 and 100G+ Ethernet SerDes), not analog or multilevel *computation*. Even PAM-4 receivers convert immediately back to binary for FEC and logic. The real wall for non-binary computation is fan-out, non-linear gate composition, crosstalk, and PVT variation across billions of devices. |
| **02. Global synchronous clock** | Kills periodic polling on a clocked MCU. | Running polling vs interrupt-driven sleep on a standard MCU tests **1980s firmware hygiene**, not the global synchronous clock. The MCU itself remains fully synchronous (clocked core, bus, SRAM, and interrupt controller). Proving that `WFI`/`HLT` beats 1 MHz busy-polling on sparse traffic kicks down an open door while leaving clockless/asynchronous silicon overhead (dual-rail encoding, completion detection, metastability arbitration) completely untested. |
| **03. Von Neumann split** | Conflates memory/compute separation with software intermediate materialization. | Comparing four separate `uint32` array passes against cache-blocking and a fused vectorized loop on a stock CPU tests **compiler loop fusion** (a 1970s optimization), not the Von Neumann bottleneck. Fused code still moves every operand across the DRAM/cache bus to a remote ALU and back. Making this Top-3 Experiment #2 only rediscovers roofline-model memory bandwidth limits. |
| **04. Planar lithography** | Understates physical constraints in the classification (`[HISTORICAL-HARDWARE-HACK]` for active layouts). | A laptop simulator comparing a 64x64 mesh against a 16x16x16 mesh with swept vertical latency, via density, and interior power is **circular**: the winner is determined entirely by the thermal resistance and vertical-interconnect assumptions fed into the simulator. Surface-to-volume cooling limits ($N^{-1/3}$), IR power-delivery drop, and wafer defect yield are hard physical constraints, not historical hacks. |
| **05. Sequential ISAs** | Over-favors spatial circuits via an unfair baseline and cherry-picked kernel. | Comparing an FPGA soft-core CPU against a streaming 8-tap FIR filter stacks the deck twice: (1) an FPGA soft-core pays an artificial 10-30x frequency and area penalty compared to hard silicon CPUs with SIMD/FMA, and (2) an 8-tap FIR filter has zero data-dependent branching or irregular memory access. Killing sequential dispatch here says nothing about branchy, pointer-heavy, or phase-changing workloads where instruction reuse dominates. |
| **06. General-purpose OS** | Omits `[LOAD-BEARING-MATH]` from the classification entirely (labels POSIX `[HUMAN-UX]` and OS design `[HISTORICAL-HARDWARE-HACK]`). | A single-owner framed UART logger on an MCU is the weakest possible strawman for an OS: one input, one output, one trust domain, zero contention, zero dynamic allocation, no untrusted network. Bare-metal superloops already dominate simple MCUs. The load-bearing mathematical core of an OS is **multiplexing finite hardware across mutually untrusting, asynchronously failing principals with fairness, isolation, and crash-consistent durability**. Removing all of those requirements does not refute the OS. |
| **07. Linear mutable RAM and pointers** | Equates "deleting raw pointers" with deleting linear byte-addressable mutable RAM. | Replacing 64-bit pointers with packed 32-bit array indices in a laptop BFS benchmark is **arena indexing / data-oriented design**, which *depends directly on* linear byte-addressable mutable RAM (`base + idx * stride`). Calling this a test of Pillar 07 confuses C pointer-chasing habits with the flat-address memory model itself. |
| **08. Textual languages, names, objects, modules** | Frames readable names as a plausible runtime tax (and makes it Top-3 Experiment #1). | Feeding readable source, alpha-renamed source, and direct LLVM IR into the same compiler backend for a finite arithmetic DAG tests a **tautology**. No serious systems engineer claims local variable names survive optimization to affect `.text` execution speed; compilers already erase names in the frontend. The real tax of Pillar 08 is not identifier spelling; it is **rigid calling conventions, separate-compilation ABI walls, boxed object layouts, and textual grammar limits on expressing non-tree constraints**. |
| **09. Compile once, then run** | Classified *solely* as `[HISTORICAL-HARDWARE-HACK]`. | This misses major `[LOAD-BEARING-MATH]` and security obligations. Static compilation enforces **W^X (Write XOR Execute)** memory protection, bounded worst-case execution time (WCET), cryptographic binary attestation, and a minimal runtime TCB. Deleting "compile once" drags a compiler/JIT inside the runtime security perimeter, and runtime JIT engines are historically one of the richest sources of remote code execution vulnerabilities in production software. |
| **10. Exact bitwise determinism** | Classifies identical replay as `[HUMAN-UX]` when used for debugging. | Determinism is load-bearing for *machines*, not just human debuggers. Nondeterminism breaks content-addressed memoization, deterministic state-machine replication (Raft/Paxos/lockstep state machines), automated bisection, and fraud proofs. Furthermore, the kill-test's statistical bound (zero failures in 30,000 samples from a frozen distribution -> rule-of-three 95% bound of `1e-4`) is powerless against adversarial inputs or distribution shift causing catastrophic cancellation. |
| **11. Security and fault isolation** | Kill-test assumes away the exact reasons hardware isolation exists. | Comparing Linux processes against two Wasm instances inside one process while *"declaring the host and runtimes trusted, excluding side channels and physical faults"* is **circular**. Hardware isolation (MMUs, separate processes, VMs) survives over software fault isolation specifically because (1) language/Wasm runtimes and JITs regularly have sandbox-escape bugs, and (2) speculative execution and cache-timing side channels leak cross-tenant secrets inside a shared address space even when the sandbox is functionally sound. Passing a fixed suite of invalid guest ops is not evidence of equivalent isolation. |
| **12. Formal specification and proof-carrying verification** | Kill-test (and Top-3 Experiment #3) uses a trivially decidable toy domain. | Loop-free 16-bit two-input arithmetic rewrites are decidable by brute force ($2^{32}$ inputs take seconds on a modern CPU, and milliseconds in any SMT solver). Planting a single-input bug that evades random testing merely restates page 1 of every formal-methods textbook (`if (x == magic) return wrong`). It completely sidesteps every real barrier to verified synthesis: **unbounded loops and invariants, heap aliasing, concurrency and weak memory models, floating-point/real arithmetic, liveness, and spec-to-world fidelity**. |

### Internal Contradiction in the Synthesis Ranking
Look at the audit's synthesis table: **Pillar 06 (General OS) is ranked #4 ("easiest to delete"), while Pillar 11 (Isolation) is ranked #11 ("hardest load-bearing skeleton").** That ordering is internally inconsistent. For any multi-principal or network-facing machine, the OS *is* the isolation, arbitration, driver, and recovery substrate. Placing the OS at rank 4 only works by quietly redefining Pillar 06 down to a single-purpose UART logger while exporting all the hard parts of an OS to Pillar 11.

---

## 3. Stress-Test on the First Live Prototype (`01-delete-the-middle/boot-sector-calendar/`)

The prototype (`hodiny.S`, `sestav.py`, `over.py`, `den.csv`, `README.md`) is clean, well-disciplined low-level work, and its README is admirably honest about its boundaries (explicitly admitting that 512 bytes measures image size only, that it does not benchmark energy or speed, and that it uses an emulator rather than physical hardware).

That honesty makes it an ideal test case for separating **what the prototype genuinely proves** from **what it hides**.

### 3.1 What It Genuinely Proves
1. **Compile-time collapse of static query logic works.** `sestav.py` moves CSV parsing, time validation, sorting, overlap rejection, interval-to-transition-point lowering, ASCII formatting (`PRISTE`/`TED   `), and BCD encoding completely out of the runtime. At runtime, the 201-byte x86 payload does no parsing, no allocation, and no calendar math: it performs a linear scan over 4-byte `(HHMM_BCD, ptr)` records, copies at most 48 characters to `0xB8000`, programs the RTC alarm, and executes `HLT`.
2. **Event-driven dormancy replaces timer polling.** On a closed periodic schedule, computing the exact next state-transition timestamp allows the CPU to sleep (`HLT`) until hardware IRQ8 fires, waking 6 times per day for 3 meetings instead of running a periodic scheduler tick.
3. **Careful race awareness in the happy path.** Checking `cas` before (`mov bp, dx`) and after (`cmp dx, bp; jne obnov`) setting the alarm registers handles a minute rollover occurring during alarm setup, and `sti; hlt` uses the x86 single-instruction interrupt-shadow idiom to enter halt atomically.

### 3.2 Concrete Bugs, Fragile Assumptions, and Mock Gaps in `hodiny.S`, `sestav.py`, and `over.py`
A hostile code audit of the actual bytes reveals that the prototype only looks clean because both the hardware model and the test harness are stripped down to agree with the code:

1. **The hidden multi-megabyte runtime below `0x7c00`.** `hodiny.S` did not delete the middle; it outsourced hardware initialization and display rendering to a **1990s legacy BIOS/PC firmware stack**. It relies on the BIOS having initialized DRAM, buses, the dual 8259A PICs (with slave PIC mapped to vector `0x70` and cascaded on IRQ2), the MC146818 RTC in 24-hour BCD mode, and the VGA CRTC plus bitmap font ROM in 80x25 text mode at `0xB8000`. Measuring the calendar as "512 bytes" while excluding the BIOS, VGA controller firmware, and the host Python/GNU binutils toolchain needed for every edit is like measuring a 512-byte HTML page while excluding the browser and web server.
2. **Non-atomic RTC read hazard in `cas` (`hodiny.S`).** `cas` polls RTC Register A bit 7 (`UIP`, Update-In-Progress) before reading minutes (`reg 2`) and hours (`reg 4`), and checks `UIP` again afterward. On real x86 hardware, if a System Management Interrupt (SMI) or bus stall hits between reading `reg 2` (`0x59` at `08:59:59`) and reading `reg 4` (`0x09` at `09:00:00` *after* the update cycle completes and `UIP` returns to `0`), `cas` returns the impossible timestamp `09:59` with `UIP == 0` at both checks. Real hardware drivers require double-read equality (reading until two full snapshots match), not just bracketing with `UIP`.
3. **Destructive Register B overwrite and NMI side effect (`hodiny.S`).** Writing a literal `0x22` to RTC Register B (`0x0b`) instead of read-modify-write clobbers existing hardware bits (and if the BIOS configured the RTC in binary mode rather than BCD, flipping bit 2 without converting the live clock registers silently corrupts the time). Similarly, writing port `0x70` with bit 7 clear (`0x0a`, `0x0b`, `0x0c`, `0x01`-`0x05`) unconditionally unmasks NMI on PC hardware.
4. **ISR register clobbering (`budik` in `hodiny.S`).** The interrupt handler `budik` overwrites `AL` (and leaves the CMOS index port `0x70` pointing at `0x0c`) without saving or restoring `AX`. It survives solely because the only point where interrupts are enabled is `sti; hlt; jmp obnov`, where `obnov` immediately clobbers all registers. Any extension that runs code with `IF=1` (even a second hardware interrupt) will suffer silent register corruption.
5. **Tautological Unicorn mock (`over.py`).** `over.py` does not emulate a PC, BIOS, PIC, VGA controller, or RTC; it implements a ~40-line Python dictionary that mirrors the exact port operations `hodiny.S` issues:
   - `self.rtc = {10: 0, 12: 0}` keeps Register A (`0x0a`) permanently `0`, so the `UIP` busy-wait loop in `cas` is **never executed even once** during testing.
   - The `for m in range(1440)` loop calls `pc.spust(m)` starting fresh at `0x7c00` every time, testing 1,440 isolated cold boots rather than continuous operation.
   - `probud(m)` manually pushes `IP/CS/EFLAGS`, sets `rtc[12] = 0xa0`, and jumps straight to IVT `[0x70*4]`, never modeling 8259A IMR/IRR/ISR state, cascade gating, spurious IRQ7/IRQ15, seconds-register ticking, or real alarm matching.
   - The race test (`pc.skoc = m`) only triggers on a write to register 5 (alarm hours), never testing a clock rollover inside `cas` between reading register 2 and register 4.

### 3.3 The Five Exact Walls Where a 512-Byte Bare-Metal Artifact Hits Reality

1. **The Capacity Wall (73 bytes from overflow).** Each meeting in `sestav.py` generates two transitions (`PRISTE` and `TED   `), costing `8` table bytes plus `2 * (24 + len(name))` ASCII string bytes = `56 + 2 * len(name)` bytes per meeting. With just 3 short meetings in `den.csv`, the image uses 439 of 510 usable bytes, leaving **73 bytes of padding**. Adding a *single* fourth meeting with a 9-character name requires `56 + 18 = 74` bytes and immediately overflows the boot sector. Even Czech diacritics had to be stripped (`Obed s Evou`, `Telefonat s Janem`, `PRISTE`, `TED`) because 80x25 VGA codepage 437 ASCII cannot render UTF-8. Scaling to a real workday immediately forces a multi-sector disk loader, font rasterization, and layout logic.
2. **The Time-Is-Not-Static-Math Wall.** This artifact is not a calendar; it is a 24-hour repeating static schedule. It has no dates, days of the week, one-off events, overlapping meetings (explicitly rejected by `sestav.py`), midnight-spanning events (rejected by `od < do`), daylight saving transitions (where `02:30` occurs twice or zero times), time zones, or quartz drift correction (without NTP, a typical 30 ppm RTC crystal drifts ~1.3 minutes per month).
3. **The Live-Mutation and Multi-User Sync Wall.** A calendar's actual utility is coordinating changing state across people ("Eva moved lunch to 13:30"). The instant an update arrives without manually running Python + `as` + `ld` and reflashing a disk sector, the machine needs: a network interface driver (Wi-Fi/Ethernet + DMA + interrupts), IP/TCP/UDP/DNS/NTP, authenticated encryption (TLS 1.3 or Noise + X.509/key verification + hardware entropy initialization), a memory-safe parser for untrusted remote payloads (iCalendar/JSON), conflict resolution, and power-fail-safe persistent storage. Every deleted layer returns at once.
4. **The Modern-Hardware Wall.** Legacy 16-bit Real Mode BIOS, 8259A PICs, MC146818 ports `0x70/0x71`, and VGA text mode `0xB8000` are obsolete museum interfaces. Real x86 hardware today boots into 64-bit UEFI with GOP linear framebuffers, ACPI tables, APIC/MSI-X interrupts, PCIe enumeration, and USB HID. Even a "bare-metal" UEFI binary executes atop tens of megabytes of firmware drivers and SMM code.
5. **The Schema-Evolution and Interactive-I/O Wall.** The moment a user wants to dismiss a reminder, scroll past tomorrow, or edit an entry on the device, the artifact needs input device drivers, an event loop multiplexing multiple interrupt sources safely, dynamic layout, and crash-consistent storage updates.

---

## 4. Steelman Counter-Thesis: Why 70 Years of CS Keeps Re-Inventing the Middle

It is easy to dismiss operating systems, runtimes, ABIs, and layered protocols as historical bloat accumulated by humans with limited working memory. That caricature fails to explain why **every major attempt to delete the middle over the last 35 years has either remained trapped in a narrow closed niche or quietly re-invented the middle under a new name.**

Consider the historical record: **Synthesis OS** (runtime code generation to bypass generic kernel paths), **Exokernel** and **Nemesis** (stripping OS abstractions to expose raw hardware), **Singularity** (replacing hardware MMU isolation with verified language-level isolation), **MirageOS / IncludeOS / OSv** (compiling single-purpose unikernels with no general OS), and **EPIC/Itanium** (moving dynamic hardware scheduling into static compile-time schedules). All were built by top researchers, all won genuine microbenchmarks on closed workloads, and none replaced the layered stack in general computing.

There are four deep structural reasons why the middle is an engineering attractor, not an accident:

### 4.1 The $M \times N$ Interface Compression Law
With $M$ application intents and $N$ hardware platforms, peripherals, and network protocols, direct intent-to-metal synthesis faces an $M \times N$ coupling problem. An intermediate abstraction layer (ISA, HAL, POSIX/syscalls, TCP/IP, HTTP, GPU shader IR) compresses $M \times N$ engineering and verification effort into $M + N$. Even if an automated synthesizer generates the glue code, *something* must encode the behavioral semantics, errata, and power states of $N$ real-world devices and protocols. In practice, "middle-free" stacks either hardcode one fixed $N$ (an embedded appliance or a single cloud virtual machine) or link against a portable driver/protocol library - which is an OS kernel compiled as a static library.

### 4.2 Late Binding Is the Mathematical Price of an Open World
Static specialization beats general runtimes only when inputs, hardware, schemas, and peers are known ahead of time. Real computing operates under perpetual uncertainty: networks partition, hardware fails and is hot-swapped, users issue ad-hoc queries, schemas evolve while data is live, and adversaries adapt after deployment. Virtual memory, dynamic dispatch, schedulers, packet queues, and filesystems are not "human UX"; they are the **minimal mechanisms for late binding under uncertainty**. Delete them from runtime, and you must either forbid change (like `boot-sector-calendar`) or move the compiler, verifier, and migrator into runtime - recreating a heavier, riskier runtime.

### 4.3 Security, Isolation, and Fleet Patch Economics
A shared, hardened middle (a minimal kernel or hypervisor plus shared cryptographic and protocol libraries) creates a **narrow, auditable choke point** for security updates and fault containment. When a zero-day TLS bug, speculative-execution leak, or NIC firmware flaw appears, a layered architecture patches one boundary. A fleet of bespoke synthesized bare-metal binaries multiplies the trusted computing base across every artifact and removes hardware-enforced blast-radius limits between co-located functions. Tellingly, almost all production unikernels today run inside KVM, Xen, or Firecracker: they "deleted" the guest OS only by outsourcing scheduling, hardware drivers, and fault isolation to the host OS and hypervisor underneath.

### 4.4 Resource Sharing and Multi-Program Composition
Single-purpose static appliances exist everywhere (washing machines, smartwatches, industrial PLCs), and they already omit general-purpose OSes whenever the contract is closed. The general-purpose middle appears the instant two independent concerns must share a physical machine: a screen, a radio, a battery, a flash chip, and a network link. Arbitrating fair access, enforcing ownership, isolating crashes, and naming shared durable state across concurrent programs *is the definition of an operating system*. You can rename it a "synthesized coordinator" or "capability micro-substrate," and you can certainly make it 10x leaner than legacy Linux, but you cannot delete the obligations it discharges.

---

## 5. Five Sharpest Unasked Questions and the Next Concrete Experiment

### Five Questions Neither Document Has Asked Yet

1. **Where is the online re-synthesis crossover?** If runtime generality is replaced by re-synthesizing, re-verifying, and reflashing bare-metal artifacts whenever intent or data changes, at what exact mutation frequency (updates/hour, schema changes/week, fleet size) does synthesis-time energy, latency, and state-migration risk exceed the overhead of a conventional runtime?
2. **Who debugs a formally verified system whose informal specification is wrong?** If no human reads the generated artifact and verification proves compliance against a formal spec, what is the diagnostic and repair workflow when real-world edge cases (DST shifts, broken external peers, tacit human expectations) reveal that the formal spec itself was subtly wrong?
3. **What survives the first hostile network packet?** When a "middle-free" bare-metal artifact must parse untrusted bytes from a live network with authenticated encryption and crash-safe persistence, what fraction of the traditional OS/crypto/network/sandbox stack is genuinely eliminable, and what fraction snaps right back into place?
4. **Are you deleting the middle or merely moving it below the measurement line?** Every "bare-metal" prototype runs on hidden layers (BIOS + VGA + PIC in `boot-sector-calendar`; UEFI + SMM on modern x86; Firecracker + host Linux in cloud unikernels; proprietary radio blobs on Wi-Fi MCUs). If you count *all* code executing from power-on to pixel-out, did total complexity actually shrink?
5. **What coupled multi-pillar wins are invisible to single-pillar benchmarks?** Testing one pillar at a time against tuned baselines on stock hardware guarantees incremental results. Which specific *pair or triple* of pillars (for example, Pillar 03 + 05 + 07: non-pointer dataflow execution near memory) must be broken *simultaneously* to escape the local optimum, and what minimum hardware platform can test that coupling honestly?

### Next Concrete Experiment: The Untrusted Live-Update Calendar Wall

Do **not** run Top-3 Experiment #1 from `02-sacred-assumptions.md` (proving alpha-renaming does not alter compiled `.text` hashes is a tautology) or Experiment #2 (proving loop fusion beats four unblocked passes is a textbook memory-bandwidth lab) or Experiment #3 (proving SMT beats random testing on a planted 16-bit bug is trivial).

Instead, take `01-delete-the-middle/boot-sector-calendar/` and confront its single hardest wall directly: **add one live, untrusted network update channel on real hardware (or full system emulation with real NIC and firmware, never a custom port mock).**

#### Experiment Specification: "The Networked Calendar Stress-Test"
- **Contract (frozen and identical for both contenders):**
  1. Display the current and next meeting (UTF-8, arbitrary calendar dates, overlapping meetings allowed, midnight-spanning meetings allowed, explicit timezone/DST rules) on a physical display (e.g., an e-ink panel or SPI LCD attached to an inexpensive Wi-Fi MCU like an ESP32-C3/RP2040+CYW43, or a real small ARM/x86 SBC with Ethernet).
  2. Sleep in the lowest hardware power state between transitions and scheduled sync checks.
  3. Fetch schedule updates over an untrusted network using authenticated encryption (TLS 1.3 or Noise + Ed25519 signature verification over a real IP/UDP/TCP link).
  4. Persist the latest verified schedule across abrupt power loss (atomic commit; power may be cut at any millisecond during receipt or flash write).
  5. Survive a fixed adversarial network suite: truncated frames, fuzz-mutated payloads, replayed stale schedules, invalid signatures, oversized floods, and silent packet drops.
- **Two Contenders:**
  - **Contender A (Synthesized / Middle-Minimized):** No POSIX OS, no dynamic heap allocator, static schema-specialized parser generated at build time, direct minimal crypto (Noise/Ed25519) and raw network/display drivers, event-driven RTC/deep-sleep state machine.
  - **Contender B (Strongest Practical Middle):** A stripped conventional stack on the exact same board (Zephyr/FreeRTOS or minimal Linux + hardened mbedTLS/WireGuard + standard filesystem/KV store + standard display driver).
- **Mandatory Honest Measurements (no hidden layers):**
  1. **Full-stack TCB accounting:** Report *every* byte of executing code, including vendor radio/Wi-Fi blobs, bootloader/firmware, crypto, parser, and drivers. Separate application bytes from inescapable substrate bytes.
  2. **Wall-power joules over 24 hours:** Measure whole-board energy with an inline power meter across idle sleep, 10 legitimate schedule updates, and 100 adversarial/malformed packets.
  3. **Adversarial & power-fail survival:** Run a 10,000-packet network fuzzer plus 50 randomized mid-write power cuts. Any crash, hang, corrupted display, or accepted forged/replayed schedule is an automatic veto.
  4. **Evolution tax:** Measure the end-to-end engineering, verification, binary-diff, and downtime cost to add one realistic schema change (recurring weekly meetings with exceptions) and patch one injected parser vulnerability.

#### Why This Experiment Matters
If Contender A cuts whole-board energy and auditable TCB by a wide margin while surviving real fuzzing, power cuts, and schema evolution, the project will have its first genuinely hard, non-toy proof that large parts of the conventional middle can be deleted even in an open, adversarial world. If Contender A either collapses under the fuzzer or swells until it resembles a brittle homegrown RTOS inside the vendor radio blob, the project will have mapped the **exact physical and security boundary** where deleting the middle stops working - which is infinitely more valuable than another 512-byte museum piece.
