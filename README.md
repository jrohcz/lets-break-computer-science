# lets-break-computer-science

> Most of the last 70 years of Computer Science above physics is just stacked UX for a human primate with ~7 slots of working memory.
>
> Now that machines write, optimize, and formally verify code, what happens when we tear down the scaffolding?

## The Thesis

Look at a modern software stack:

```
Web Framework / ORM
  -> High-Level Language (Python / TypeScript / Java)
    -> Runtime / GC / Virtual Machine
      -> Operating System (POSIX, files, processes, syscalls)
        -> Instruction Set Architecture (x86 / ARM / RISC-V)
          -> Digital Logic Gates (0 / 1)
            -> Silicon Physics (voltage, current, noise, quantum effects)
```

We treat this tower like a law of nature. It isn't.

Almost every layer between your problem and the silicon exists for **human ergonomics**: readable variable names, classes, folders, REST endpoints, POSIX abstractions, even the concept of an "app" or a "file." We built seven layers of UI on top of UI so human engineers wouldn't lose their minds trying to hold a complex system in working memory.

Every one of those layers charges a brutal tax in memory, latency, power, and expressiveness. (Watch a $5 microcontroller burn megabytes of flash and RAM just to boot a 30-year-old human interface called Linux and Python on top of it.)

Take it one layer deeper: **even binary (0 and 1) is human UX forced onto physics.** Reality in silicon is continuous, analog, and noisy. Humans rounded it into crisp bits because we couldn't hand-engineer large analog systems without them falling apart. Neural networks live natively in continuous vector spaces and tolerate noise.

## The Honest Boundary (What *Isn't* Just Human UX)

Before we burn the whole library down, let's be honest about what stays load-bearing even with zero humans in the loop:

- **Memory & fault isolation (MMU / capabilities)** - stopping one bug from nuking the whole system.
- **Cryptography & protocols** - mathematical guarantees across untrusted boundaries.
- **Formal verification (Lean / proof-carrying code)** - proving that alien, unreadable machine output actually satisfies a spec instead of silently hallucinating.

Everything *between* the formal specification at the top and the physics/machine at the bottom? That middle might be an endangered species.

The post-human stack might not have 7 layers. It might have **2**:

1. **Top:** Intent + hard formal invariants (verifiable, auditable, narrow).
2. **Bottom:** Direct, non-human-readable execution compiled straight to silicon (or continuous physics).

## Experiments (Planned)

Ideas are cheap. Benchmarks are honest. This repo is an open playground to actually test the thesis on concrete problems:

- **`01-delete-the-middle/`** - Take one real, non-trivial workload. Compare an idiomatic high-level stack (Python/Node) against AI-synthesized minimal C/Zig, raw WASM/assembly, and stripped-down single-purpose binaries - backed by a strict invariant test harness. Measure binary size, RAM, cold start, and throughput.
- **`02-alien-ir/`** - What does a programming representation look like if no human is ever expected to read or maintain it? (No naming conventions, no OOP, pure dataflow/graph + proof-carrying invariants.)
- **`03-no-engine-software/`** - Exploring software where traditional hand-authored engines dissolve into direct learned dynamics bounded by formal guardrails.
- **`04-below-binary/`** - Toy experiments and notes on continuous/analog computation vs. brittle digital rounding.

## Status

Started on a surreal Monday in December 2026. Work in progress, intentionally provocative, strictly falsifiable.

Issues, brutal counter-arguments, and weird experiments are very welcome.
