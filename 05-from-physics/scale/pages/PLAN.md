# Change 64-byte chunks and 4 KiB regions separately

The [first address experiment](../README.md) confounded the number of cache-line-sized chunks with the number and spacing of virtual pages. Test a new set of mappings after seeing that result. Keep 32,768 logical bytes and one compiled transition kernel. Scatter only in a freshly allocated 128 MiB user-space buffer. No physical frame selection or access to other processes.

For logical index i distribute its fifteen bits across the low six, middle six and high fifteen bits of the array offset. Use BMI2 PDEP with a runtime mask. For each 4 KiB region XOR its within-region offsets by a deterministic function of the region index, inside every timed loop, to avoid always addressing the same line offset. This permutes bytes within a region. Use the same buffer and executable code for each pattern.

| Name | Within chunk | Chunk in region | Region | Chunks | Regions |
|---|---:|---:|---:|---:|---:|
| A | 6 | 6 | 3 | 512 | 8 |
| B | 6 | 0 | 9 | 512 | 512 |
| C | 0 | 6 | 9 | 32,768 | 512 |
| D | 0 | 0 | 15 | 32,768 | 32,768 |

Use the high bits of the region number in A, B and C to span the same allocation. B and C use precisely the same 512 regions. Request no transparent huge pages on this allocation. Inspect the guest's own mapping, without assuming the backing page size outside the VM.

Predictions, after observing the original scale study but before these measurements. Median ratios B/A, C/B and D/C should each exceed 1.2 in all three seeds. Report each separately, including failures. These are effects of changing the address sequences. They cannot establish a unique microarchitectural cause.

Seeds 1039, 1049 and 1051. Per seed, 1,048,576 assignments and full outputs using the same trace in all cases. Preallocate, initialize active bytes, run once to warm up, restore only active bytes between runs. Shuffle four cases in each of 21 measured rounds per seed. Check every answer and every final active byte. Keep all samples including interference. Verify exact address cardinalities before measurement. Use the same virtual CPU and clock as the scale study.
