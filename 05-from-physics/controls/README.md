# Prior controls

The first two experiments predate the main protocol. Treat them as exploratory, not held-out evidence.

1. **[Placement](placement/README.md).** Fix 32,768 independent calendars with one bit per minute in exactly 1,440 logical pages of 4 KiB. Change only the mapping of cells to pages. Compare reading a person's entire day with reading one minute for all people. A constructive layout and an averaging argument meet at a worst case of 38 pages in this restricted model.
2. **[Data movement](movement/README.md).** Compare views, explicit copies and maintained counts. This changes the question to the number of people, not their identities. The original C++20 microbenchmark reports three runs of 31 rounds on the same virtual machine. No hardware counters for energy or DRAM traffic were available. The files include Czech documentation.

Do not compare the two speed or size numbers directly. Their observable outputs are different.
