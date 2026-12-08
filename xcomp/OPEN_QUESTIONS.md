# Open questions

Things the sources disagree on, things written in this folder that rest on
one reading, and things nobody has measured. Dates are 2026.

## Contradictions between the sources that could not be resolved

1. ~~Counter clear net (B2-1 = C2-1 = D2-1): meter or photo?~~ **Settled
   2 December:** beeped; the three clears are on the tied-high net.
2. **E4 pin 11 on 16 October.** The first scope look showed it low for 2.7 to
   3.9 ms per operation (500 us/div, triggering on its falling edge). On
   27 November it is high except for 1.55 us blips, and it is now known to be
   the per-word write gate. The notebook only says the October reading was
   made "on the wrong premise"; what the scope actually showed that evening
   (wrong pin? trigger on something else?) was never explained.
3. **How fast the CPU may write to the controller.** Set-up writes 11 to 24
   T-states apart failed about 95 % (16 October), yet an even spacing of 18
   T-states read clean, and single 15 T-state gaps were clean. The 11 and 12
   T-state gaps were never tested alone. On 25 November 18 T-states gave 171
   not-founds in 4855 reads, none in October. Neither the limit nor the
   mechanism is known (the "burst clock" explanation was disproved).
4. **First gray mark after the index:** 439.2 us in the first capture, 437 us
   in the October summary. Not reconciled; probably two captures.
5. **Blip position inside the header:** 7.6 half-cells after the start of the
   ID bytes in the captures of 14 October, 6.2 in the one of 13 October.
   Unexplained (the gray-mark timer was re-centred only on the 16th, so that
   is not it).
6. **The inverter between WG/ and the write-gate driver on the interface
   board** is H2 in one note and H3 in another; the scanned drawing does not
   settle it.
7. **Interface board C4** is drawn once as "74LS02" and once as "LS32". Its
   pin groups fit a 74LS32. The part on the board has not been read.
8. **Interface board location rows:** an earlier summary said A to N; the
   drawing has chips at P4 and Q2 to Q4. Written here as A to Q.
9. ~~Status bit 5 (SECTOR) on the data bus?~~ **Settled 5 December:** the
   first beep was on the wrong pin; G1-4 is on the sector latch A2-6, as
   drawn.
10. ~~RX1 and RX2 at G3.~~ **Settled 5 December:** one resistor (R1); the
    other part is G3's bypass capacitor. Was: Both are recorded between G3-3 and the RC node
    (RX1 on 28 November, measured 218 ohm; RX2, "closest to G3", on
    5 December). Two resistors in parallel, or one part recorded twice? The
    pulse shaper's time constant depends on it. To check: the colour bands of
    both resistors at G3, and the resistance from G3-3 to G3-9.

## Statements in this folder that rest on inference only

- **Pin tables of three parts were written from memory**, not from a data
  sheet: 74S64 (which pin belongs to which product term), 74S201 and TMS2147H
  (which address bit is on which pin). `data_board/parts.yaml` marks them
  `unverified`. The directions (input / output) are not in doubt.
- **What WFSCT/ means.** It is H4's output Y0, function code 1 of the
  microcode word: beeped on 2 December to the sector-wait term of the ENABLE
  gate and to the clear of the mark shift register. That it reaches ribbon
  pin 9 is still from the vendor drawing only, and "with the write gate it
  writes the gray mark" still rests on the formatter's word 51h.
- **H4 is enabled by one flip-flop of H3 and selected by the other three**
  (beeped 2 December), and Y0, Y1 and Y7 go where functions 1, 3 and F should
  go. Which H3 flip-flop holds which bit of the word is inferred from that.
- **Bit 7 of a microcode word repeats "until the buffer address wraps"**:
  from the formatter writing a 4-byte header with the data word and buffer
  addresses FCh to FFh.
- The single check word (67h) after the data field against two after the
  header, and the meaning of words 55h and 59h in the formatter's track loops,
  are not understood.
- ~~How the two RAMs are divided.~~ **Traced 4 December**: the 4096 x 1
  RAM holds the 256-byte data buffer and two microcode banks of 128 words
  (address bit 7 ignored when fetching); the 256 x 1 RAM holds 16 compare
  bytes per bank. The reading rests on the 74S64 pin table.
- **Is the G3 loop the idle clock rather than a write clock?** Traced
  4 December: the loop is enabled by E4-3, word bit 6 inverted, and the
  same bit opens the disk clock path. Bit 6 is 1 in all the write words, so
  by the wiring the disk clock also runs writes, and the loop runs only after
  the end word or a reset (and at a blip). The scope saw the loop only at
  blips. To check: G3-6 while idle and during a normal write.
- **Does a write to BASE+4 stop a running sequence?** The incident of
  16 October says writing the command port did not stop it, only the bus
  reset did. By the wiring every write to BASE+4 pulses the internal reset,
  and a value with bit 3 clear drops START, hence BUSY, which stops the
  register clock. Which value was written in October is not recorded. Worth
  a careful test, on the emulator, with the store read-only.
- The two groups in the lost-bit plot are *probably* the two start-time
  families of data bursts.
- On the interface board, read from the drawing by us and not checked: the
  status-bit wiring of L1, the P3-7 to P4-16 pass-through, SEC taken from
  B4 pin 12, WGM/ going to the SECTOR flip-flops, G4's part in writing gray
  marks, the split of the port block by A2 and which F3 output serves which
  register, the reading of double pin numbers on P4 as "SA1000 50-pin, then
  ST-506 34-pin".

## Not measured, not traced

- **Every pin of the data board is accounted for** (5 December):
  [data_board/untraced_pins.md](data_board/untraced_pins.md). Left: the
  supply pins of the chips are assumed from their packages and not beeped,
  and the 7805 and S-100 supply pins come from the S-100 standard. The P2
  ground pins were beeped on 5 December.
- ~~Polarity of the compare.~~ **Settled 3 December:** the compare RAM's
  data input is the inverted output of E2, so compare bytes are stored
  inverted and a mismatch sets the flag. It still assumes the 74S201's output
  is inverting (pin table from memory).
- **Wrong-sector reads: two candidate mechanisms.** A wrong sector is
  returned when both error flags are clear at the test word although the
  header did not match. Either the flags were wiped by a false Y0 pulse, or
  the compare never ran properly because the function register held garbage
  after a blip. The second fits better: loading the bit clock removed the
  wrong-sector reads together with the blips.
- ~~Which term of the ENABLE gate makes the dip.~~ **Settled 6 December:**
  the wait-for-sector term (D4-8), because the function register H3 was
  half-loaded by a runt on its clock, and that because the +5 V rail carried
  a 1.36 MHz ripple from a regulator with a dead input capacitor.
- **Does the function decoder emit false pulses between codes?** (On
  6 December a false Y0 was seen at every blip, but it came from H3 holding
  a wrong code for 50 ns, not from the decoder; with the supply repaired the
  question below is about a healthy board.) When the
  code changes by more than one bit a 74LS138 can pulse another output
  briefly. Y7 ends the operation and has a 470 pF filter. Y0 has none, and it
  is the only thing that clears the COMPARE ERROR and check error flip-flops
  (D3, traced 2 and 3 December) and the mark shift register. A false low on
  Y0 during a header would wipe a compare error: a possible mechanism for the
  wrong-sector reads. Untested. Y0 is ribbon pin 9 and H4-15: a scope there
  during reads would show any low pulse outside the wait-for-sector words.
- F5-5 (preset of the clock-select flip-flop) and F4-1 are left floating by
  the design.
- ~~H1's marking has not been read.~~ Read 4 December: 74LS51 (LS51N).
- The cut trace of the factory rework has not been located, nor which net it
  interrupts.
- ~~Which of the tan resistors is which pull-up; the second resistor at G3.~~
  Settled 5 December (R1 to R8, see data_board.md). Still open: whether the
  capacitor at G3 is 10 pF or 100 pF, and why the drawing's pull-up on
  INDEX/ is not on the board (the interface board may drive the line
  actively).
- ~~The lost last check bit.~~ **Gone, 7 December:** 0 in 12,375 writes
  after the regulator capacitors of both boards were replaced. It was never
  looked at on the board. Which of the two capacitors it hung on is not
  known (no write test between the two repairs).
- ~~Why the original disk has few data check errors.~~ The fault was as
  young as the capacitor's failure.
- ~~One write in 330 leaves a sector with a check error~~ (7 December,
  MSRDT2, 37 hard read errors in 12,374 passes). **Settled the same day:
  the emulator's recorder, not the controller.** A flux capture of 3929
  write bursts decodes clean throughout, the 13 that then failed to read
  included; with the recorder corrected, 31,935 passes without an error
  (troubleshooting.md, 2026-12-07).
- **The write clock slides 55 to 60 ns in about one write in 43.** Three or
  four long intervals (225, 220, 210 ns) somewhere in the first 25 bit
  cells of the sync field, after which the clock stays that much later.
  Harmless on a drive; it is what tripped the emulator's recorder. Its
  source on the data board is not known (the write clock's start against
  the bit clock when WRITE GATE comes on is the first place to look).
- **Why a "kind (b)" blip loads garbage**: one clean release, yet the word
  clocked one bit later is wrong. Never explained; its cause lay before the
  scope's record. Not seen since the regulator capacitor was replaced.
- ~~Whether the 24 pF trades one margin for another.~~ Moot since
  6 December: the capacitor is off the board. (47 pF ran 268,000 reads
  without an event, so the window was not narrow; the one blip and the one
  misread microcode bit seen with 24 pF fit a ripple that 24 pF did not
  quite hide.)
- ~~A long run on the repaired supply.~~ 7 December: 189,933 reads in one
  run, 248,000 in all, without an event.
- **The gray-mark timer G4 after the recap.** No soft read or write error in
  12,374 MSRDT2 passes on 7 December says it is in place; its pulse has not
  been measured again on the scope.
- **After a blip the header compare starts about 5.5 us late** (one photo, to
  be confirmed): the proposed mechanism of the wrong-sector reads.
- **The 3/4-rate write clock** seen once on 13 October.
- Interface board: read pulse shaper width, VCO control voltage, charge pump,
  2XCLK and TCLK waveforms; which parts are actually fitted where the
  drawing asks for speed-specific ones.
- **Supply rails of both boards, with a scope**, now that the capacitors are
  new. The data board's rail was seen once, with the fault present (4.25 to
  6.0 V at 1.36 MHz); the interface board's never.

## Not verified in this write-up

- The KiCad project was generated and checked with `kicad-cli` only (netlist
  export compared with `netlist.yaml`, ERC, PDF and SVG export). It has not
  been opened in the KiCad schematic editor.
- KiCad's ERC lists 407 unconnected pins where the netlist checker lists 409.
  The two it leaves out (A3-2 and B1-9) are unconnected in KiCad's own
  exported netlist; why the ERC report omits them was not found.
