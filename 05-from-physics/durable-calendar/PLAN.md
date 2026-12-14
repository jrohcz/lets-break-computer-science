# One spare record for three live meetings

Test [the persistence challenge](../../00-physics-map/README.md) using the existing [live PC](../live-calendar/README.md) as a starting point. Keep keyboard input and autonomous RTC changes. Require edits to survive a restart and an in-place schema upgrade during use. Migrate one event at a time without requiring all events to switch simultaneously. Mixed versions must be readable after interruption. Already acknowledged edits must survive.

## Try to eliminate the journal

The meetings must stay in chronological order. If we sort by time during recovery, record addresses need not encode names or order. Keep four physical slots. Decode three and ignore one. A replacement is first written to the spare and a small persistent selector then changes which slot to ignore. Can every selected old record be retired by flipping exactly one selector bit, even if a multi-bit update could tear? How little must the selector contain?

Use a precisely scoped medium. During an interrupted write any subset of the bits that differ may retain old values and the others acquire new values. The rest are unaffected. Earlier completed writes persist before the next write is made durable. State at startup must be a provisioned image or the result of earlier such operations. No latent damage, unexpected later reordering, concurrent writers, lost acknowledgements from a user interface, or arbitrary spontaneous bit flips. Try breaking the scheme by relaxing ordering. Count work for recovery, validation and the extra region.

## Evidence required

- A short proof covering all crash positions under the stated contract, including repeated interruptions, plus systematic checks against a separate decoder.
- Full PC emulation with a temporary file-backed region only. No raw device, user disk write or network. Kill the emulator process at staged write boundaries and restart a fresh machine preserving only the explicitly charged persistent bytes. Include valid, invalid, redundant and mixed-schema edits, an alarm transition and refusal of malformed selected records.
- Separate emulated evidence from board-level durability. Power-loss behavior and write ordering on actual persistent hardware need separate experiments.
