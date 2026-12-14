# Does one extra bit help an order-sensitive calendar?

We saw the count result first. This is a new application of the [general construction](../path/GENERAL.md).

Choose 32,768 consecutive slots. A one means free. A query asks for the first two consecutive free slots, giving their zero-based start or an explicit absence answer. A point command sets a chosen slot free or busy. Answers must always be exact and repeated commands are permitted. No range starts, wraparound, permission checks or competing simultaneous writers.

Before implementing, try to prove or disprove each claim.

1. With exactly 32,768 mutable bits, every exact implementation sometimes must inspect every bit, even on a query returning absence.
2. With one additional bit, one can always use 16 probes, and fewer cannot suffice.
3. An implementation can achieve the second bound with fewer than 1,000 mutable positions accessed by any single-slot edit. Charge immutable tables and scratch space separately. Include examples where a pair straddles the partition, the first answer disappears, the last answer appears, and a slot is redundantly assigned.

Here a probe returns one bit. This is the same logical model as before. On a PC word parallelism and fixed tables may reverse any preference. Files and a scheduler are not part of this behavioral contract.
