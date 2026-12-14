# Which bit must survive an interrupted edit?

The [contract](PLAN.md) is a provisioned, ordered medium, not an ordinary disk or an arbitrary persistent memory mapping. For an in-flight write, every bit being changed can independently retain its previous value or adopt the requested one. No other bit changes. Earlier writes are durable before the next becomes durable. The entire protocol has one writer. A positive acknowledgement follows the last durable write. A restart during an unacknowledged operation may see its effect or the previous state. This is no guarantee of exactly-once delivery after retry.

## Slots are identified by their contents

A day has three fixed meeting names in chronological order. Each interval has 0 ≤ start < end ≤ 1439, in minutes. Adjacent intervals are legal. Selecting and sorting three valid records recovers the logical names from fixed ordinal positions. A time edit that moves an event across another is rejected. Permitting arbitrary order would require a different design.

Four three-byte slots store three selected events and a spare. A selector byte contains 10101 in its high five bits and three variable bits. Interpret the three bits as selecting columns 01, 10 and 11. XOR the selected columns to obtain the spare number, in 0 through 3. Either of two selector states can mean a particular spare. The representation need not be unique.

| Selector low bits as integer | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Spare slot | 0 | 1 | 2 | 3 | 3 | 2 | 1 | 0 |

To replace physical slot i when the current spare is s, first fill s with the entire new record. The integer j = i XOR s is 1, 2 or 3. Toggle bit j−1 in the selector. The ignored slot is now s XOR j = i. This is the binary syndrome map with all nonzero two-bit columns, familiar from Hamming codes. No error correction is being invoked.

**Lower bound within this design family.** From a fixed selector-only state we need three different next spare numbers, all reached by one bit change. A b-bit selector has only b such neighbors. Thus three selector bits are necessary and sufficient. This does not lower-bound arbitrary encodings of the entire calendar. With 2ᵐ physical slots the analogous selector uses 2ᵐ−1 bits and can choose any other slot in one change, also meeting the degree bound.

## Why cuts work

All bytes written before the final toggle belong to the ignored slot. Even arbitrary damage to that slot alone leaves the selected three records unchanged. Once all new payload bytes are durable, the toggle can tear only to its old or new value. The former still ignores the new slot. The latter drops the intended old slot and selects the completed replacement. The other two records never change. Boot recomputes the selected records and sorts them, with no pending transaction to finish. This argument is inductive over arbitrary restarts. A migration of all three records is a sequence of three individual operations, each independently valid. A reboot can see a mix of schemas. Repeating the migration skips already upgraded records.

**Ordering matters.** The deliberately stale spare in the test image holds 11:30–11:50. Publish the selector before replacing 13:15–14:00 with 12:00–12:45. A crash can now expose the stale interval. All intervals and parity bits pass. A spontaneous low selector-bit error can have a similar effect. These failure modes are outside the contract. Parity detects a single selected payload-bit error but cannot protect the selector or detect arbitrary multiple errors.

## Two live schemas in three bytes

The medium starts with the selector, then slots 0 through 3 in order. Each slot is a little-endian 24-bit integer with even parity over all 24 bits. Bit 23 is the parity bit, bit 22 the version.

- **V1, bit 22 clear.** Bits 0–10 are start and 11–21 are end. Default room zero.
- **V2, bit 22 set.** Bits 20–21 select one of four rooms. Bits 0–19 identify the interval by rank end × (end−1)/2 + start. There are exactly 1,036,080 legal intervals, fitting in 20 bits. For each end b the b starts fill one consecutive range beginning at b(b−1)/2. The reference decoder uses integer square root. The PC decoder subtracts consecutive row lengths.

The physical image has 13 bytes, of which five selector bits are constant. All three-record time schedules number binomial(1442,6) because shifting the second pair of endpoints by one and the third by two gives exactly the strictly increasing six-subsets of 0 through 1441. Raw information capacity requires 54 bits for the times or 60 including four room choices per meeting, before supporting interruption, different schema versions and parity. There is no claim of minimum total space.

[Reference and fault enumeration](medium.py) · [Results and a failing negative control](medium.txt). Run `python3 -B medium.py`. All 5,180,400 single-record variants are checked. Fault injection explores every bitwise tear of each individual in-flight byte for 3,200 selected transactions. These include all selector values and physical permutations, upgrades, unchanged assignments, and sequences continuing after torn writes. The universal claim rests on the invariant.
