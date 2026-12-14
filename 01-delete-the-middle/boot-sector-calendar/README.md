# A calendar in one x86 boot sector

**What is the next meeting, and when will the answer change?** On a fixed daily schedule, the second question tells the CPU when it can stop waiting.

At 11:51 the sample schedule shows lunch with Eva at 13:15. The CPU writes the answer to VGA text memory, sets an RTC alarm for 13:15 and executes `HLT`. The display controller keeps the answer visible. With three daily meetings the scheduled output changes six times a day.

[Český návod](README.cs.md) · [Assembly](hodiny.S) · [Schedule](den.csv) · [Test output](vysledek.txt)

## Try it

Download [ukazka.html](ukazka.html) and open it locally. Move the slider or press **Další probuzení** to jump to the next alarm. Orange marks the selected table entry and its text. This standalone Czech viewer reads the embedded sample sector. It does not emulate x86 or track edits to the CSV.

## What fits

| Sample image | Bytes |
| --- | ---: |
| x86 instructions | 201 |
| Six transition records | 24 |
| Display strings | 212 |
| Padding | 73 |
| Boot signature | 2 |
| **Total** | **512** |

The build step turns meetings into rows with an expiration time. Each row has two BCD bytes for the alarm and a 16-bit pointer to text. The CPU selects the first row that expires strictly after the current time, wrapping overnight. A meeting is active on the half-open interval `[start, end)`.

The sector assumes a legacy PC BIOS has loaded it at `0x7c00`, VGA is in 80×25 text mode, the interrupt controllers use the BIOS mapping and the clock is set to local 24-hour BCD time. It uses a stack, interrupt vectors and video memory. **512 bytes measures the image size only.** The experiment does not measure RAM use, energy, startup time or speed relative to another stack.

## Reproduce

From this directory on Linux with Python 3 and GNU binutils for x86, run

```sh
python3 -m venv .venv
.venv/bin/python -m pip install unicorn==2.1.4
.venv/bin/python sestav.py
.venv/bin/python over.py
```

Skip `sestav.py` to test the included [binary](hodiny.bin). Python and Unicorn are build and test tools only. Use the emulator and keep the sector off physical disks.

The test runs the machine code from its entry point for every minute of the day and compares the VGA row and next alarm with the CSV schedule. It also exercises consecutive wakeups across midnight and a minute change while setting the alarm. The harness models RTC ports and interrupt delivery. This is an emulation test, without physical hardware or a full BIOS boot.

The schedule repeats daily. Changes require rebuilding. Use non-overlapping same-day meetings, printable ASCII names and a schedule small enough to fit. There is no live editing, networking or time-zone logic.
