# A clock whose video scan also keeps time

**Question.** Can the three editable meetings from the [512-byte calendar](../live-calendar/README.md) run directly from four buttons to a readable image, with no CPU, instruction store, firmware loop or pixel framebuffer in the configured circuit? Can one timing process serve both the display and the clock? Prior calendar programs relied on BIOS, a keyboard controller, interrupts, a PC clock and VGA text memory. Here we pay for the replacement inside a specific small FPGA.

## Hardware envelope, fixed before synthesis

Target the [Nandland Go Board](https://nandland.com/the-go-board/). It has a Lattice iCE40 HX1K in the VQ100 package, 1,280 logic cells, four buttons, four LEDs, two seven-segment digits, VGA and a nominal 25 MHz oscillator. Use the actual pins from the [manufacturer's assignment](https://github.com/nandland/getting-started-with-fpgas/blob/69ba2cbda507b8499487a9119107016cc26b127f/Go_Board_Pin_Constraints.pcf), Git object daed2dc3d373336d0845313291b7e121631d6d6e. Derive a new constraint file for this design's ports. Ignore the serial port and expansion connector. No external RAM, RTC or computer after configuration.

- Use the manufacturer's [25 MHz timing table](https://nandland.com/project-9-vga-introduction-driving-test-patterns-to-vga-monitor/). Each line has 640 visible, 18 front porch, 92 negative sync and 50 back porch pixels. Each frame has 480 visible, 10 front porch, 2 negative sync and 33 back porch lines. The table totals 800 × 525. The prose on that same page also mentions 794 pixels. We follow the explicit table. Frame rate is 1,250/21 Hz. Some monitors may require other timings.
- Use the [button and LED convention](https://nandland.com/project-1-your-first-go-board-project/) and [active-low seven-segment outputs](https://nandland.com/project-5-seven-segment-display/). Model a press as high. Synchronize asynchronous inputs, debounce and reject chords. Physical contact bounce, metastability, resistor values, I/O levels and display compatibility will remain unmeasured here.
- Use **one** clock domain. Seeded placement and routing must fit this exact device with these pins at 25 MHz internally. Report each of seeds 19, 41 and 73. A failure is useful evidence. Do not silently substitute the larger part from the [count circuit](../fpga/README.md). Count static artwork, clock state, schedule, draft and other registers. No claim of energy saving from gate counts.
- Pixel values must be produced in scan order. Immutable graphics, glyphs and interface templates are charged to the circuit. No pre-rendered screenshot may stand in for generated video. Capture an actual simulated signal and check scan timing, blanking and the displayed fields.

## Behavior

Local, repeating 24-hour day. The initial three ordered, non-overlapping meetings have the same identities and times as the PC example, 09:00–09:30, 13:15–14:00, and 16:40–17:00. Initial time 11:51. Each end is excluded and can be the next start. Choose the active meeting if one exists, otherwise the first future one. After the last end show the first one tomorrow. A meeting is confined to the same day. No claim of persistent edits, remote access, security, calendar dates or drift correction.

Use the four physical buttons to change the current time or either endpoint of any meeting, with a cancellable draft and explicit commit. Reject bad order and overlap. Clock progression must continue while a draft is open. An accepted clock setting at the minute boundary overrides that tick and restarts the phase. An invalid edit or saving meeting times cannot suppress a clock tick. Commit visible changes during vertical blanking to avoid mixed frames.

## Timing claim

One frame is 420,000 input clocks. At the specified frequency, exactly 25,000 frames elapse in seven minutes. Increment a phase by 7 per frame and carry every 25,000. The intended clock needs only 26 mutable bits at frame boundaries, including hours and minutes. Look for an independent lower bound. Check every phase, all minutes, rollover and long-run timing. Separate sampling error of this model from frequency error of a real oscillator.

## Test strategy

Compare the hardware against an independent minute-based model, including boundary edits and interrupted drafts. Check the user input path on raw pin samples and the public outputs separately from internal assertions. Run synthesis, placement and routing. Try to verify image generation even after converting a placed configuration back to a simulation model. Compare a continuously enabled memory read with fetching only what the scan needs if resources permit. Report the states of the testbench and inherited hardware explicitly.
