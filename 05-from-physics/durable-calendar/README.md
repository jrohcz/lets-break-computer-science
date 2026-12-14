# A live calendar that recovers from interrupted edits and schema changes

**Emulated.** From each guest to the next, preserve only **13 bytes**. The 12 payload bytes in four slots contain three meetings and one spare. A selector byte chooses the ignored slot. Each commit changes **one selector bit** after three payload bytes. The loader, RTC, keyboard handling, live migration, validation and display are in a **1,536-byte** PC image. No filesystem, disk writes or OS inside the guest.

[Contract](PLAN.md) · [Layout, proof and failure examples](FORMAT.md) · [Assembly](durable.S) · [Full-system observations](guest.txt) · [Independent arithmetic and interrupted-write checks](medium.txt)

## Try a real guest reboot

Use an isolated emulator only. Do not write either image to a physical device. The guest expects a simulated medium already provisioned with the schedule. Python 3, GNU binutils for rebuilding, QEMU with its normal PC firmware and a Linux host with file-backed guest RAM are sufficient. From this directory run

    sh build.sh
    python3 -B try_it.py 212001245 f4 reboot f2 211451200 reboot

This sends PS/2 keyboard events, shows the VGA output and 13 bytes in hex, and abruptly ends the emulator on each `reboot`. It starts the next process with a clean memory file containing just those application bytes. All files are temporary. Each separate invocation starts over. The short scripted demo uses a test clock starting at 11:51 on each boot.

- A time command is a meeting number followed by HHMMHHMM. The example moves the second meeting to noon, then to 11:45. Illegal, overlapping and out-of-order edits are rejected. The plus sign follows publication.
- F3, F4 and F5 cycle the room of meetings 1, 2 and 3. This upgrades the edited meeting if necessary. F2 upgrades all remaining old-format meetings to the new format, in order. Schema changes are ignored during a partial time edit. The short visible status `V 121  R 010` means the middle meeting alone uses the new schema, in room 1.
- The second format changes the time representation to a triangular rank and adds rooms 0–3. Existing times are preserved and old records default to room zero. It is an upgrade between two built-in schemas. A single record update is the unit of consistency. Repeating F2 after a crash completes the partially upgraded collection.

## Results

| Test | Observed |
|---|---|
| Five forced stops during a time change | 13:15 four times, then 12:00 after publication |
| Five forced stops during a room change | Old schema four times, new room on fifth |
| Fifteen forced stops while upgrading all three | The recovered version vectors progressed through 111, 211, 221 and 222 |
| 64 edits across four processes | Every selector value exercised |
| Nine malformed selected images | Refused. A malformed ignored slot was skipped and later reused |
| Clock boundary during a partial edit | IRQ8 changed the displayed event, the draft survived and its completed edit survived reboot |

Every forced stop used a test-only image with a countdown at five positions per record, from just before the first store until just after publication. The harness kills the guest process at the selected point. It checks every surviving byte against a separate model and starts the uninstrumented image, which must recover the expected schedule and accept another command. The actual tests stop **between** instructions. The [independent fault model](medium.py) also enumerates torn bytes. It found a silent wrong schedule when the selector was allowed to persist first. No persistence guarantee is claimed on hardware that can reorder the writes.

    python3 -B medium.py
    python3 -B check_guest.py

[Guest driver](guest.py) · [Test cases](check_guest.py) · [Rebuild](build.sh) · [Regular image](durable.bin) · [Instrumented image](cut.bin)

## What the PC supplies

The original [volatile build](../live-calendar/README.md) fits one sector. Here the boot sector uses 450 bytes before padding and the two-byte signature. The other two sectors contain 662 used bytes in the regular build. Total padding is 422 bytes. The instrumented version adds 70 bytes in that space. BIOS reads the two extra sectors once, before application IRQ setup. The small guest still uses an interrupt stack, temporarily masks interrupts, borrows VGA cells for the draft, assumes a running BCD RTC and uses firmware and device state outside its image. It owns this one CPU and all its application memory.

The [driver](guest.py) uses a 16 MiB file-backed guest RAM object in QEMU 10.0.13 with TCG, a temporary boot image and no network. At the start of **each** guest the backing file is new and zero-filled except for the 13 provisioned bytes at 0x5000 and, in the test build only, a fault-injection control byte. Only those 13 bytes are copied from a killed guest. A probe at 0x50000 lost the provisioned pattern during boot, while 0x5000 preserved it on this configuration. The tests verify those bytes after boot. This should not be assumed for other firmware.

The host and its page cache remain alive. The test simulates byte-addressable, ordered persistent memory. It does **not** simulate a power cut to the host, use a physical NVDIMM, or establish that a PC cache, controller or SSD has the required persistence behavior. The firmware sample makes no attempt at general storage discovery, flush protocols, concurrent access, repair after corruption, arbitrary new schemas or network synchronization.

[How much persistence is forced by the right to interrupt?](BOUND.md) The same state needs at least 61 bits before crash obligations and at least 74 in this ordered bit-tear model. A separate asymptotic result covers edits to groups of records.
