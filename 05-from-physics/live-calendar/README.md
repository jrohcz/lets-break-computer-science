# A second interrupt in the same 512-byte PC boot sector

**Emulated.** This is a counterexample to one part of the [second-interrupt prediction](../../00-physics-map/README.md). Local editing and autonomous RTC changes coexist without a general-purpose register save/restore sequence in either interrupt handler. The machine still serializes processing, still uses a stack, and still relies on PC hardware and firmware.

![Unmodified QEMU capture after changing the second meeting to noon](edit.png)

The initial three names and times match the [earlier static experiment](../../01-delete-the-middle/boot-sector-calendar/). The visible labels have been shortened. Times are now formatted from live records and can be changed without rebuilding. The new comparison is not byte-for-byte identical UI.

## Try it in an emulator

Use the included [live.bin](live.bin) in QEMU only. Do not write it to a physical disk. The guest has no disk write routine.

```sh
qemu-system-i386 -machine pc -accel tcg -m 16M -nic none -drive file=live.bin,format=raw,if=ide -rtc base=2026-12-14T11:51:01,clock=vm
```

- `>` marks the next meeting and `*` the current one. After the last one the next meeting is on the following day.
- Press a top-row number from 1 to 3 followed by eight digits in HHMMHHMM order. For example, `212001245` moves meeting 2 to 12:00–12:45. No Enter key is required.
- A plus sign confirms the edit. An exclamation mark rejects malformed, reversed, overlapping or out-of-order times. Adjacent meetings are legal. Escape cancels a partial edit. The names and order are fixed. Start and end are on the same day. The maximum legal end is 23:59.
- A reboot forgets the changes. Only the RAM copy of the sector changes.

## Where the state went

The previous experiment stored two full display strings per meeting. Here a record contains two BCD words and a pointer to a single name. Formatting is done at each event. This trades more code and work per wakeup for less data and live editing.

| Region | Bytes |
|---|---:|
| x86 code | 451 |
| Three NUL-terminated names | 37 |
| Filler including lower bound | 4 |
| Three mutable records | 18 |
| Boot signature, also upper sentinel | 2 |
| Total file | 512 |

The lower limit for the first meeting is the zero word immediately before the final two bytes preceding the table. The boot signature word 0xaa55 is larger than every valid BCD time. BX holds a position in the input row. BP identifies the record under edit, or zero. **The displayed VGA text cells themselves hold the draft.** Eight digits are parsed from video memory when complete. An interrupted edit does not need a second string buffer. Giving other programs independent access to those cells would invalidate this design.

## Why software register spills are unnecessary here

1. Only a keyboard and an RTC alarm are unmasked at the PIC. The cascade on IRQ2 is enabled. The main path disables maskable interrupts during refresh and enables them immediately before HLT.
2. At this boundary AX, CX, DX, SI, DI and arithmetic flags carry no live main-path values. Neither handler has to preserve them. The editor's live BX and BP belong to the keyboard handler. The RTC handler leaves them alone. Both segment conventions and the stack must be respected.
3. Interrupt entry on this real-mode PC still saves FLAGS, CS and IP, six bytes. Two nested near calls can add four bytes while parsing. The maximum explicit call and IRQ-frame depth under these assumptions is ten bytes. IRET can admit another pending interrupt before the next refresh. It sees the completed edit, never a partial pair. This assumes one CPU, no competing software, no unexpected NMI or other external intervention.
4. This relies on short interrupt-disabled sections and peripheral queues. IRQ coalescing, a stalled CPU, keyboard typematic behavior and sufficiently fast bursts can lose or repeat inputs. It does not provide hard real-time guarantees or multitasking. The RTC is read until two whole samples agree with update-in-progress clear, and read again after alarm programming. This reduces rollover risk without guaranteeing behavior under arbitrary hardware failures.

## Reproduce the full-PC checks

GNU binutils, Python 3 and QEMU with its usual PC firmware suffice. Run in this directory.

```sh
sh build.sh
python3 -B check_pc.py
```

[QMP driver](pc.py) · [Test cases](check_pc.py) · [Recorded results](checks.txt) · [Disassembly](disassembly.txt)

The driver uses a temporary disk file, an emulated PS/2 keyboard, PIT, RTC, interrupt controllers and VGA. It waits for guest HLT, injects keys, reads pixels/text and RAM through QMP and checks interrupts. No dispatch or handler is invoked manually. The check observes the VGA text, active and rejected records, handler return stack position and code region. It does not exercise every possible interleaving. The host needs enough scheduling time to make the specified edits before deadlines. No network adapter is present.

The run included 100 edits in a single guest plus targeted boundary cases. A partly entered edit survived an autonomous alarm, a moved-up meeting woke at its new start, a postponed one did not wake at its old start, and a midnight alarm worked. The guest deliberately refuses a stopped, binary-mode or 12-hour RTC. It assumes NMI normally enabled, legacy PIC mapping, translated scan set 1, normal VGA text setup and a valid time. Strictly local ASCII input only.

## Accounting below the sector

QEMU 10.0.13, TCG, pc model, 16 MiB guest RAM. The available SeaBIOS image bios-256k.bin is 262,144 bytes, SHA-256 `fc6d2ea888862e6b26d53fb877ab712324726eb8f44eb6baf076c64a31f1c3fb`. The available vgabios-stdvga.bin is 39,424 bytes, SHA-256 `88277c3ebff60fe83696d99d44b7eee4426112ee1763c87347c30a5b75781932`. Image sizes are not counts of executed instructions. Devices, BIOS, interrupt vector table, VGA buffer, CPU microcode, host OS and QEMU are not contained in the 512 bytes. Guest HLT is not a measurement of wall power.
