# Contract frozen before the sweep, 2026-12-15

Question: can an eight-slot repeating agenda advance at the absolute minimum
number of binary state changes, without separate time storage? What does
this cost elsewhere? This is a new microtask, not the existing calendar UI.

- Start empty. One accepted event per rising clock edge. A tick advances
  one slot cyclically; edit j toggles occupancy j slots ahead (0..7).
  All input streams legal. One output after settling: occupied now.
  No absolute timestamp, wakeup source, idle mode, synchronization, reset
  timing, persistence or display. At power-up the register vector is zero.
- Compare all 256 agendas and all 9 event types with a reference rotating
  an observation window. For cursor machines test all 8 phases. States
  must stay correct under arbitrary future events. Count distinct futures.
- Count register Hamming distance, uniform over agendas and separately
  over ticks and all edits. Expect 254 total tick changes possible in
  8 bits by laying out cycles. Predict editing will then cost more than
  one change on average. Attempt to reduce it by relabeling states.
- Controls: explicit shift, binary and cyclic Gray cursor with stationary
  bitmap. Same external ports. Map to iCE40 HX8K, no block RAM, same
  synthesis settings. Compare logic cells and timing estimates across
  seeds 19,41,73. Predict reduced register switching alone does not ensure
  less logic activity. Check settled mapped logic on the same events.
  No ranking by energy. Keep all candidates, including losses.
- The objective and cycle construction were chosen by a human-directed
  model before the run. No claim of autonomous rediscovery or priority.
