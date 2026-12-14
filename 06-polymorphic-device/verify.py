"""Prove the decoded, immutable PD6 packet by induction. Fail closed on Z3 unknown."""
import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import z3 as smt

from machine import (FILL, HEADER, MAX_PACKET, MAX_UJ, POWER_MW, Packet, REPEAT,
                     Rejected, SET, SIZE, SLEEP, WAIT, WIDTH, WORD)


@dataclass(frozen=True)
class Proof:
    packet: Packet
    digest: str
    steps: int
    duration_ms: int
    bound_ms: int
    bound_uj: int

    def __str__(self):
        return (f"Z3 UNSAT | {len(self.packet.code)} B code + {SIZE} B OLED | "
                f"{self.steps} dispatches | {self.duration_ms} ms timeline | "
                f"<= {self.bound_uj} uJ (conditional, {self.bound_ms} ms) | "
                f"SHA-256 {self.digest}")


def prove(raw: bytes) -> Proof:
    """Specialize the transition relation to every PC. No trace sampling or unrolling."""
    packet = Packet.parse(raw)
    words = packet.words()
    m = len(words) - 2
    tail, stop = words[-2:]
    n = tail[1]
    # The solver searches for *any* violating transition from any valid state.
    pc, r, j, byte = smt.Ints("pc remaining index fetch_byte")
    dt = smt.Real("elapsed_ms")
    failures = []

    def require(name, claim):
        failures.append((name, smt.Not(claim)))

    def invariant(i, k):
        return smt.Or(smt.And(i >= 0, i <= m, k >= 1, k <= n),
                      smt.And(i == m + 1, k == 0))

    def rank(i, k):
        return smt.If(k == 0, 1, k * (m + 1) - i + 1)

    base = HEADER.size + len(packet.code)
    require("initial state", smt.And(1 <= n, n <= 32, invariant(0, n)))
    require("trailer", smt.And(tail == (REPEAT, n, 0, 0), stop == (SLEEP, 0, 0, 0),
                               words[m - 1][0] == WAIT))
    require("full-frame access", smt.Implies(smt.And(j >= 0, j < SIZE),
            smt.And(base + j >= base, base + j < len(raw) - 4, base + j < MAX_PACKET)))
    require("instruction fetch", smt.Implies(
        smt.And(invariant(pc, r), byte >= 0, byte < WORD),
        smt.And(WORD * pc + byte >= 0, HEADER.size + WORD * pc + byte < base)))

    costs, interval_work, period = [], 1, 0  # one possible REPEAT before a new period
    for i, (op, a, b, c) in enumerate(words[:-2]):
        if op == SET:
            require(f"SET at {i}", smt.And(a <= 3, b == 0, c == 0))
            cost = 2
        elif op == WAIT:
            ms = a + 256 * b
            require(f"WAIT at {i}", smt.And(c == 0, 50 <= ms, ms <= 20_000,
                                            interval_work + 1 <= ms,
                                            ms * 80_000 < 2**31))
            period += ms
            interval_work = 0
            cost = ms + 1
        elif FILL <= op <= FILL + 3:
            off = 256 * (op - FILL) + a
            require(f"FILL size at {i}", smt.And(1 <= b, b <= WIDTH))
            require(f"FILL bounds at {i}", smt.Implies(smt.And(0 <= j, j < b),
                    smt.And(off + j >= 0, off + j < SIZE,
                            (off + j) / WIDTH == off // WIDTH,
                            base + off + j < len(raw) - 4)))
            cost = 3 + (b + 4) // 5
        else:
            require(f"illegal opcode at {i}", False)
            cost = 0
        costs.append(cost)
        if op != WAIT:
            interval_work += cost
    costs.extend((1, 50))  # REPEAT including the final pass, SLEEP
    suffix = [0] * (m + 2)
    for i in reversed(range(m + 1)):
        suffix[i] = suffix[i + 1] + costs[i]
    per_pass = suffix[0]
    bound = n * per_pass + costs[-1]
    steps = n * (m + 1) + 1
    require("preflight arithmetic", smt.And(
        per_pass <= 1 + 62 * 20_001, n * period < 2**32, n * per_pass + 50 < 2**32))
    require("rank at entry", smt.And(rank(0, n) == steps, steps <= 1024))
    require("time and energy at entry", smt.And(
        n * period <= 60_000, bound * POWER_MW <= MAX_UJ, bound < 2**32))

    def potential(i, k):
        if i == m + 1:
            return costs[-1]
        return (k - 1) * per_pass + suffix[i] + costs[-1]

    require("budget at entry", potential(0, n) == bound)

    def edge(i, guard, next_i, next_r):
        # next_i=None denotes the absorbing, non-dispatching halt state.
        before = potential(i, r)
        after = 0 if next_i is None else potential(next_i, next_r)
        post = True if next_i is None else invariant(next_i, next_r)
        new_rank = 0 if next_i is None else rank(next_i, next_r)
        pre = smt.And(invariant(i, r), guard, dt >= 0, dt <= costs[i])
        require(f"transition at {i}", smt.Implies(pre, smt.And(
            post, rank(i, r) == new_rank + 1, new_rank >= 0, rank(i, r) <= steps,
            before <= bound, after >= 0, POWER_MW * (dt + after) <= POWER_MW * before)))

    for i in range(m):
        edge(i, True, i + 1, r)
    edge(m, r > 1, 0, r - 1)
    edge(m, r == 1, m + 1, 0)
    edge(m + 1, True, None, 0)

    solver = smt.Solver()
    solver.set(timeout=5000)
    solver.add(smt.Or([bad for _, bad in failures]))
    result = solver.check()
    if result == smt.sat:
        model = solver.model()
        reason = next(name for name, bad in failures
                      if smt.is_true(model.eval(bad, model_completion=True)))
        raise Rejected(f"counterexample: {reason} {model}")
    if result != smt.unsat:
        raise Rejected(f"unproved: {solver.reason_unknown()}")
    return Proof(packet, sha256(raw).hexdigest(), steps, n * period, bound, bound * POWER_MW)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("file", type=Path)
    try:
        print(prove(cli.parse_args().file.read_bytes()))
    except (Rejected, OSError) as exc:
        cli.exit(1, f"REJECT: {exc}\n")
