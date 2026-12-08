# XCOMP STS interface board (001790-04)

Reference notes on the drive-side board of the XCOMP ST/S hard disk
controller, as far as the vendor documents and the measurements of autumn
2026 go. The other board of the set is described in
[data_board.md](data_board.md); ports and the disk format in
[format_and_programming.md](format_and_programming.md); how the faults were
found in [troubleshooting.md](troubleshooting.md).

Every fact carries its source:

| Tag | Meaning |
|---|---|
| **[drawing]** | read from the vendor schematic, drawing 001790 rev 3. Not checked on the board unless another tag says so |
| **[manual]** | from the "ST/S Users Manual", rev A1 |
| **[photo]** | read from a photograph of the board |
| **[measured]** | measured on this board: scope, meter, or the flux capture of a drive emulator connected in place of the drive |
| **[inferred]** | a conclusion drawn from the above; may be wrong |

## The board

![STS interface board 001790-04 with the parts discussed below marked](images/board_sts_interface_001790-04_annotated.jpg)

*Gold fingers (S-100) on the left, connectors on the right.*

- Marked XCOMP "SA1000/ST506 INTERFACE", 001790-04, serial sticker 12777.
  Mostly TI parts with date codes 8108 to 8218. **[photo]**
- It carries everything that depends on the drive: the S-100 port decode for
  *both* boards, the drive control register and status buffer, the seek step
  generator, the line receiver and driver for the data cable, the crystal
  oscillator and its dividers, write precompensation, the gray-mark (sector)
  detector and the data separator. **[drawing]**
- Three trimmers: one of 10 k on the gray-mark timer G4, one of 1 k on the
  read pulse shaper Q4, one of 2 k on the VCO range. **[drawing]** Their
  places on the board, other than G4's, are not recorded.
- Power: +8 V at 500 mA and -16 V at 35 mA from the S-100 bus (the data board
  takes +8 V at 700 mA). **[manual]** +8 V enters on P1 pins 1 and 51, ground
  on 50 and 100. A "+3.5 V" rail for the drive-line pull-ups is made from
  +5 V through two 1N4001 diodes. **[drawing]**

### The vendor drawing

One sheet, title block "XCOMP, ST/S - SG/S INTERFACE - IEEE 696", drawing
001790-3, "SHT 1 OF 1". In the PDF that circulates (s100computers.com,
"HDC Schematic") it is scanned in two halves: **PDF page 3 is the left half
and page 4 the right half of this one sheet.** Pages 1 and 2 are, in the same
way, the two halves of the separate "S-100 Data Board" drawing. Pages 3 and 4
show the interface board only: none of the chip types on them (74LS136,
74LS193, 74LS123, 26LS31, 26LS32, 74S124, 74LS125, 74LS14) is fitted on the
data board, and their locations run to row Q, which the data board does not
have. What they show of the data board is the far end of each ribbon line.
**[drawing]**, **[inferred]**

The drawing is revision 3 and the board is revision 04, so parts and
locations can differ. Known differences are listed under
[Discrepancies](#discrepancies).

### Location grid

Locations are a letter and a digit. Rows are lettered from the top of the
board (connector P4 end) with the gold fingers to the left; columns are
numbered 1 to 4 from the gold fingers towards the connectors. The manual
places the address DIP switch at G2, and the drawing places the gray-mark
timer at G4; both agree with the photo. **[manual]**, **[photo]** The drawing
uses rows up to Q (N1, P4, Q2, Q3, Q4), so the rows are presumably A to H,
J to N, P, Q. **[inferred]**

Beware of two name clashes on the drawing: **P4** is both the 50-pin
connector and a chip at location P4 (a counter in the separator's enable
logic), and **Q1 to Q4** are both transistors (Q1, Q2 in the charge pump)
and chip locations (Q2, Q3, Q4). **[drawing]**

## Connectors

| | | Source |
|---|---|---|
| P1 | S-100 edge connector, 100 fingers | [drawing] |
| P2 | 26-pin header, ribbon to the data board | [drawing] |
| P3 | 20-pin header, drive data cable | [drawing] |
| P4 | drive control cable. Drawn as a 50-pin header (the SA1000's); the drive used here is cabled with the 34-pin ST-506 pin numbers | [drawing], [inferred] |

### P2, the ribbon to the data board

Pin numbers as printed on the drawing, direction seen from this board. A
trailing slash marks a line that is active low.

| P2 pin | Signal | Direction | On this board | Source |
|---|---|---|---|---|
| 1 | SA0 | out | S-100 A0 through F1 (74LS08) | [drawing] |
| 3 | SA1 | out | S-100 A1 through F1 | [drawing] |
| 4 | RESET | out | S-100 RESET/ (P1-75), 10 k and 15 uF, through an E4 gate | [drawing] |
| 5 | READ/ | out | F2 pin 12: board selected and a read strobe | [drawing] |
| 7 | WRT/ | out | F2 pin 6: board selected and a write strobe | [drawing] |
| 9 | WFSCT/ | in | C4 pin 5. From the data board's H4 pin 15 | [drawing] |
| 11 | CINT/ | out | C2 pin 11 (7438, open collector): seek-end interrupt request, gated by DENB | [drawing] |
| 13 | WG/ | in | write gate from the data board's E4 pin 11; to C4 pin 4 and, inverted, to C2 pin 2 | [drawing] |
| 15 | RG/ | in | read gate from the data board's E4 pin 6; inverted by H3 into RG | [drawing] |
| 17 | RDATA/ | out | M3 pin 3 (74LS125): separated read data. Idle high, a 1 is low | [drawing], [measured] |
| 19 | SECTOR/ | out | M3 pin 11: one pulse per gray mark | [drawing] |
| 21 | DCLK/ | out | M3 pin 6: the separator's bit clock, 200 ns period, about 105 ns high | [drawing], [measured] |
| 23 | INDEX/ | out | M3 pin 8: the delayed index | [drawing] |
| 25 | WDATA/ | in | serial write data from the data board's G4 pin 8, into L4 pin 4 | [drawing] |
| 2, 6 to 26 even | ground | | note that pin 4 is *not* a ground | [drawing] |

SA0, SA1, READ/ and WRT/ pass through wire links drawn as jumpers.
**[drawing]** The S-100 data bus is not on the ribbon: each board has its own
bus buffers. **[drawing]** The four lines from the drive side (17, 19, 21,
23) leave through 74LS125 buffers that are enabled by DENB, the "enable
interface" bit; see [BASE+0](#the-registers-on-this-board). **[drawing]**

The notes of the fault hunt call the P2-21 clock RCLK in October and DCLK
from late November; it is the same line.

Measured on the data board end of the ribbon (scope, 2026-11-28): the header
mark on RDATA/ is one clean low pulse of 800 to 830 ns (four bits) whose
falling edge comes about 26 ns after a DCLK falling edge. On the data board,
ribbon pin 17 lands on F2 pin 5, not pin 4 as the data board drawing says.
**[measured]**

The original ribbon is short. A home-made ribbon about five times as long
raised the controller's error rates several-fold (wrong-sector reads 4.9 %
against 1.4 %), so its length matters. **[measured]**

### P3, the drive data cable (20 pins)

| P3 pin | Signal | On this board | Source |
|---|---|---|---|
| 1 | DRIVE SELECTED/ | 150 ohm to +3.5 V, to the status buffer L1 | [drawing] |
| 7 | (pass-through) | joined to P4 pin 16, nothing else | [drawing] |
| 9, 10 | +/- TIMING CLOCK | G3 (26LS31) pins 10, 11, from TCLK, through two links. An SA1000 signal. On this board pin 10 measured open to ground with a meter, 2026-10-12 | [drawing], [measured] |
| 13, 14 | +/- WRITE DATA | G3 pins 2, 3 | [drawing] |
| 17, 18 | +/- READ DATA | E2 (26LS32) pins 2, 1 through 470 ohm each, 56 ohm from each leg to ground | [drawing] |
| 8, 11, 12, 15, 16, 19, 20 | ground | | [drawing] |

### P4, the drive control cable

The drawing gives one pin number for some lines and two for others. Where
there are two, the first fits the SA1000's 50-pin connector and the second
the ST-506's 34-pin connector; the single numbers are the same on both
drives. **[inferred]** from the two drives' standard pinouts.

| Signal | Pin(s) on the drawing | Direction | On this board | Source |
|---|---|---|---|---|
| REDUCED WRITE CURRENT/ | 2 | out | J2 (7438) pin 6 | [drawing] |
| HEAD SELECT 2^2/ | 4 | out | J2 pin 11 | [drawing] |
| WRITE GATE/ | 40, 6 | out | C2 (7438) pin 3 | [drawing] |
| SEEK COMPLETE/ | 8 | in | 150 ohm to +3.5 V, H3 pin 13 | [drawing] |
| TRACK 000/ | 42, 10 | in | 150 ohm to +3.5 V, L2 (74LS14) pin 9 | [drawing] |
| WRITE FAULT/ | 44, 12 | in | 150 ohm to +3.5 V, L2 pin 5 | [drawing] |
| HEAD SELECT 2^0/ | 14 | out | K2 (7438) pin 3 | [drawing] |
| (pass-through) | 16 | | joined to P3 pin 7 | [drawing] |
| HEAD SELECT 2^1/ | 18 | out | J2 pin 8 | [drawing] |
| INDEX/ | 20 | in | 150 ohm to +3.5 V, to the index delay one-shot | [drawing] |
| READY/ | 22 | in | 150 ohm to +3.5 V, L2 pin 3 | [drawing] |
| STEP/ | 36, 24 | out | C2 pin 6 | [drawing] |
| DRIVE SELECT 1/ | 26 | out | J2 pin 3 | [drawing] |
| DIRECTION IN/ | 34 | out | K2 pin 6 | [drawing] |
| ground | odd pins | | | [drawing] |

Only DRIVE SELECT 1 is driven: the board addresses one drive. **[drawing]**

## Port decode and registers

The board decodes a block of eight I/O addresses. **[manual]**

- A7 to A3 (P1 pins 83, 82, 29, 30, 31) are compared with DIP switch
  positions 1 to 5 in open-collector exclusive-OR gates (74LS136 at H1 and
  G1) whose outputs are tied together with a 1 k pull-up to form the select
  line; sOUT and sINP (P1-45, 46) go into the same wired AND. **[drawing]**
- Switch on = compare for a 1. Positions 1 to 5 are address bits 7 to 3;
  position 6 is not used; position 7 "must be set ON" (on the drawing it sits
  in the step generator, not in the decode). The vendor's standard block is
  70h to 77h. **[manual]**, **[drawing]** In the MCP 80/100 the block is at
  60h to 67h. **[measured]** (the ports answer there)
- A2 (P1-81) splits the block. With A2 low a 74LS155 at F3 decodes A1, A0 and
  the strobes pDBIN (P1-78) and pWR/ (P1-77) into this board's own strobes:
  STATR/ (read BASE+0), CLRI/ (read BASE+1), CMD/ (write BASE+0), ECMD
  (write BASE+1), DWRT1 and DWRT2 (write BASE+2 and BASE+3). With A2 high
  the 74LS10 at F2 sends READ/ or WRT/ down the ribbon and the data board
  decodes SA0 and SA1 itself (BASE+4 to BASE+7). The gates are on the
  **[drawing]**; the polarity of the A2 split and which F3 output is which
  register follow the manual's register map **[inferred]**.
- Outgoing data: S-100 DO0 to DO7 (P1 pins 36, 35, 88, 89, 38, 39, 40, 90)
  through K1 (74LS244) onto an internal bus BO0 to BO7. Incoming: the status
  buffer L1 (74LS244) onto DI0 to DI7 (P1 pins 95, 94, 41, 42, 91, 92, 93,
  43). **[drawing]**

Because this board makes the strobes for the data board as well, a fault here
(or an extender card under it) can turn a read command into a write command:
one wrong bit in the data board's command register selects the write
microcode. This happened; see [troubleshooting.md](troubleshooting.md),
2026-11-25. **[measured]**

### The registers on this board

| Port | Write | Read | Source |
|---|---|---|---|
| BASE+0 | Drive commands: bit 0 SEEK, bit 1 ENABLE INTERFACE | Drive status | [manual] |
| BASE+1 | Extended drive commands | (any read clears the index latch) | [manual] |
| BASE+2 | Seek count, low 8 bits | | [manual] |
| BASE+3 | Seek count, bit 8 | | [manual] |

**BASE+0 write.** Bit 1, ENABLE INTERFACE, is latched in N2 (74LS74) as DENB.
It enables the 74LS125 buffers that pass SECTOR/, INDEX/, RDATA/ and DCLK/ to
the data board, the interrupt line CINT/, and the drive's WRITE GATE. In a
single-drive system it stays set. **[manual]**, **[drawing]** Bit 0 starts
the step generator. **[manual]**

**BASE+1 write**, latched in J1 (74LS373): **[manual]**, **[drawing]**

| Bit | Function |
|---|---|
| 0 | DRIVE SELECT (keep set while the drive is in use) |
| 1 | DIRECTION = IN |
| 2, 3, 4 | HEAD SELECT 1, 2, 4 |
| 5 | not used |
| 6 | INHIBIT PRE-COMPENSATION ("must be set false at all times") |
| 7 | REDUCE WRITE CURRENT (the manual: set for cylinders 77 to 152 of an ST-506) |

**BASE+0 read**, the drive status through L1: **[manual]**, **[drawing]**

| Bit | Signal | Note |
|---|---|---|
| 0 | READY | |
| 1 | WRITE FAULT | cleared by deselecting and reselecting the drive |
| 2 | TRACK 00 | |
| 3 | SEEKING/ | low while seeking |
| 4 | DRIVE SELECTED/ | low when selected |
| 5 | INDEX | latched; cleared by a read of BASE+1 |
| 6 | not used | |
| 7 | SEEK END | |

Example readings with the drive selected, ready and on track 0: ADh; after a
seek inward: A9h. **[measured]**

**Seeking.** The 9-bit count is loaded into two 74LS193 down counters (N1,
M1) and one flip-flop; a one-shot (half of Q4) and flip-flops at Q2 clocked
by TCLK make buffered step pulses until the count is zero. **[drawing]** The
vendor's formatter restores the drive by starting a seek of 511 outward,
polling TRACK 00, then writing a count of 0, which stops the stepping, and
waiting for SEEK END. **[inferred]** from the formatter's source. The seek
end can raise an interrupt (CINT/ to the data board, which has the vectored
interrupt drivers). **[drawing]**

## Oscillator and clocks

- Crystal QX1 between two inverter sections of E1, 1 k feedback resistors
  (R15, R16), 2.2 k to ground at each end, C3 in series; a third E1 section
  buffers it as 2XCLK. **[drawing]**
- A4 (74LS74) divides 2XCLK by two: XCLK, the bit clock for writing.
  **[drawing]** The controller's written zeros have transitions exactly
  200 ns apart, so XCLK is 5 MHz and 2XCLK 10 MHz. **[measured]**,
  **[inferred]**
- M4 (74LS161), clocked by XCLK: its first stage is 2BT, its last stage TCLK,
  the clock of the step generator and of the SA1000 timing-clock driver.
  **[drawing]**
- Once, on 2026-10-13, the controller wrote at exactly 3/4 of the normal rate
  (3.75 Mbit/s) until the machine was power-cycled. A two-gate TTL crystal
  oscillator that starts in a wrong mode, or a divider in a wrong state,
  would do that. Never seen again and not investigated. **[measured]**,
  **[inferred]**

![Drawing excerpt: oscillator, read data receiver, write gate](images/schematic_oscillator_read_input_write_gate.png)

## Read input

+READ DATA and -READ DATA (P3-17, 18) go through 470 ohm each into E2, an
AM26LS32 receiver, with 56 ohm from each leg to ground as the cable
termination; the receiver's output, with a 1 k pull-up, is READD: one pulse
per flux transition. **[drawing]** No fault was found here.

## The gray-mark (sector) detector: Q4, G4, B4

The ST/S format has no address marks in the usual sense. Sectors are found by
"gray marks" that the formatter writes once: eight flux intervals of 600 ns
in a field of 200 ns zeros. MFM never leaves more than 400 ns between
transitions, so a 600 ns gap can only be a mark.
([format_and_programming.md](format_and_programming.md) has the track
layout.)

![Drawing excerpt: Q4 and G4 one-shots, counter B4, SECTOR](images/schematic_gray_mark_detector_G4.png)

- **Q4** (half a 74LS123, 1 k trimmer in series with 1 k): shapes each READD
  pulse to a fixed width. **[drawing]** Not measured.
- **G4** (half a 74LS123, 10 k trimmer, 220 pF): retriggered by every shaped
  pulse on pin 9. Its output DHLDF (pin 5) stays high as long as pulses come
  closer together than its period T, and drops when a gap is longer than T.
  The drawing notes "575 nsec SA / 500 nsec ST" beside it: the design value
  for an ST-506 is 500 ns, midway between the longest legal gap (400 ns) and
  a mark's gap (600 ns). **[drawing]**
- **B4** (74LS161) counts G4's timeouts, clocked from G4 pin 12. A 10 k and
  0.001 uF network (through K2 and an L2 Schmitt inverter, about 10 us)
  clears the counter when the timeouts stop, so isolated timeouts are
  forgotten. An upper counter output is SEC, which two flip-flops at N4
  synchronise to the clock as SECL; SECL/ goes to the data board as SECTOR/
  (P2-19). **[drawing]**
- The other half of G4 (0.001 uF, 33 k) and a flip-flop at J3 delay the
  drive's INDEX so that it "coincides with the first sector pulse", as the
  manual says of the DELAYED INDEX status bit; another J3 section is the
  index latch of the drive status. **[drawing]**, **[manual]**
- G4's second trigger input (pin 10) is GMWE/, a signal made in C4 from
  WGM/ and DHLDF, and DHLDF also enters the write data path at K3. So G4
  takes part in *writing* the gray marks too. This was read from the drawing
  only and not analysed. **[drawing]**, **[inferred]**

Everything that finds a sector rests on T sitting within about 100 ns of
500 ns, set by a trimmer and a capacitor from 1981.

### Checking and adjusting G4

G4 is the SN74LS123 in the rightmost chip column, level with the DIP switch;
its trimmer is the blue one beside it (see the photo at the top). Pin 9 is
the trigger input, pin 5 the output DHLDF, pin 8 ground, pin 16 +5 V.

1. Have the drive (or an emulator) deliver a formatted track continuously.
   The machine sitting at a prompt with the drive selected is enough.
2. Scope: channel 1 on G4 pin 9, channel 2 on G4 pin 5, trigger on channel 2
   falling, 500 ns/div or faster.
3. Pin 5 is high during data and dips low once per 600 ns gap inside each
   mark. The dip is about 600 ns + 30 ns (the one-shot's trigger delay)
   minus T wide.
4. Mark the trimmer's position. Turn it until the dips are about **130 ns**
   wide, which is T = 500 ns. Dips that are much narrower mean T is too
   long; when T reaches 600 ns the dips vanish and sectors are no longer
   found.

**Measured on this board, 2026-10-16:** dips of 60 to 90 ns, 590 to 610 ns
apart, so T was 550 to 560 ns, leaving 40 to 50 ns before marks would be
missed. After adjustment the dips were 130 ns. **[measured]**

![Scope: G4 pin 9 (top) and pin 5 (bottom) at the start of a gray mark, before adjustment. The date on the scope screen is wrong; its clock was never set](images/scope_g4_before_adjustment.jpg)

![G4 pin 5 before adjustment, plotted from the saved waveform](images/g4_pin5_before_plot.png)

*Raw data: [data/TEK00004_g4_pin5_before.csv](data/TEK00004_g4_pin5_before.csv)
and the scope's own `.WFM` file beside it (channel 2, 10 ns per sample, a 10x
probe with the channel set to 1x, so multiply the volts by 10).*

**Effect of the adjustment** (vendor test MSRDT with a zero fill, cylinder 0
head 0, drive emulator replaying bit-exact tracks): **[measured]**

| | Passes | First read attempt failed | Good status, wrong sector's data (a write that landed in the wrong slot) | First write attempt failed |
|---|---|---|---|---|
| T = 560 ns, warm | 5976 | 9.5 % | 2.6 % | 1.6 % |
| T = 500 ns | 880 | 0.2 % | 0 | 0 |
| T = 500 ns, later run | 4878 | 0.7 % | 0.08 % | 0 |

Before the adjustment the failure rate followed the temperature: about 4 %
on cold mornings, 7 to 10 % on warm afternoons. Cleaning the trimmers and
returning them to their marks changed nothing (9.6 % in 1054 passes): the
timing had drifted, the contacts were fine. **[measured]**

## Data separator

![Drawing excerpt: VCO, charge pump, loop filter table, data and clock recovery](images/schematic_data_separator_74S124.png)

All of this section is **[drawing]**; nothing in it has been measured, and
after the G4 adjustment nothing needed to be.

- VCO: a 74S124 (the drawing adds "= LS629"), frequency capacitor C6 on pins
  4 and 5, control voltage on pin 2, range trimmer of 2 k on pin 3, supply
  through a 22 uH choke with 0.01 uF.
- Reference select: a 74LS51 at Q3 feeds the loop with 2XCLK while idle
  (the VCO stays locked to the crystal) and with the shaped read pulses when
  the data board asserts read gate (RG).
- Phase detector: two 74S74 sections at C3 with 74S04 inverters at D4,
  driving a charge pump of two transistors, a 2N5227 marked "P.U." (pump up)
  and a 2N5223 marked "P.D." (pump down).
- Loop filter, from the table on the drawing:

  | Part | ST-506 | SA1000 |
  |---|---|---|
  | R10, R11 | 4.7 k | 4.7 k |
  | R12, R13 | 680 | 680 |
  | C10 | 22 pF | 27 pF |
  | C11 | 0.0022 uF | 0.01 uF |

- Data and clock recovery: two 74S74 sections at E3 clocked by the VCO, a
  74LS74 at A4 for which the drawing names the maker ("Signetic 74LS74"), a
  74ALS74 at D3; outputs RDATA/ (P2-17) and the bit clock (P2-21) through
  74LS125 buffers at M3. A counter at chip location P4, clocked by 2BT,
  holds the recovery off (SENB/) for a number of bit times after read gate
  comes on.

If the separator is ever suspected: the control voltage on the 74S124's pin 2
should sit mid-range, idle and while reading, cold and warm; a value near
either end or one that walks with temperature means the VCO centre has
drifted (the 2 k trimmer). **[inferred]**

## Write path and precompensation

![Drawing excerpt: precompensation select and delay chain, write driver](images/schematic_write_path_precomp.png)

- WDATA/ from the data board (P2-25) is shifted through L4 (74LS175), which
  holds four successive cells, WD1 to WD4, true and complemented.
  **[drawing]**
- Three 74S64 AND-OR-INVERT gates at J4, K4 and K3 look at that history and
  pick an early, nominal or late copy of the pulse from a delay chain of 7404
  inverters at L3 with two 47 pF capacitors. PCINH (BASE+1 bit 6) is an input
  of K3. **[drawing]**
- The result goes through a D4 inverter into G3, an AM26LS31, which drives
  +/- WRITE DATA (P3-13, 14). **[drawing]**
- Measured at the cable: each flux transition is a high pulse of 50 to 60 ns.
  Precompensation is 20 ns: in data, intervals cluster at 180 and 420 ns
  where 200 and 400 would be nominal (each shifted transition moves about
  10 ns towards its nearer neighbour). **Setting the inhibit bit changes
  nothing on the cable.** **[measured]**

## Write gate

![Drawing excerpt, same as above: WG/, WFSCT/, C4 and C2 at the lower left](images/schematic_oscillator_read_input_write_gate.png)

As the drawing has it, and as the scope confirmed on 2026-11-27:

- The drive's WRITE GATE/ is C2 pin 3, a 7438 NAND of pin 2, the inverted
  WG/ from the data board (P2-13), and pin 1, DENB. **WG/ alone turns the
  drive's write current on**, whenever the interface is enabled.
  **[drawing]**, **[measured]** (on the data board, E4 pin 11 goes low for
  1.55 us at each of the 1.6 us gates the drive emulator sees)
- WFSCT/ (P2-9) and WG/ go into a C4 gate whose output WGM/ is low when both
  are low. WGM/ gates the write *data* (through GMWE/ and K3) and also goes
  to the SECTOR flip-flops at N4; it has no part in the drive's write gate.
  **[drawing]**
- At the cable, WRITE GATE rises 550 to 750 ns before the first written
  transition and drops about 60 ns after the last. **[measured]**

An earlier reading of this corner of the drawing had the drive's gate need
both WG/ and WFSCT/. That was wrong and cost time; the story is in
[troubleshooting.md](troubleshooting.md).

There is no protection of any kind between the data board's WG/ flip-flop and
the drive: no write-enable register, no window. A one-word glitch of that
flip-flop writes on the disk, and the data board had exactly such a glitch
until its regulator capacitor was replaced on 2026-12-06 (fault 3 in
[troubleshooting.md](troubleshooting.md)). For read-only work
with a real drive, the safe arrangement is to open the WRITE GATE conductor
of the control cable (pin 6 of a 34-pin ST-506 cable) and hold it inactive at
the drive. **[inferred]**

## What was measured and what was not

| Item | Status |
|---|---|
| G4 period, before and after adjustment | measured (scope), 2026-10-16 |
| Effect of G4 on read and write errors | measured (test runs) |
| Write data pulse width, precompensation, gate lead and lag, inhibit bit without effect | measured (flux capture) |
| Bit rate 5 Mbit/s | measured (flux capture) |
| RDATA/ polarity and mark shape, DCLK period and duty, their phase | measured (scope at the data board end), 2026-11-28 |
| P3 pin 10 open to ground | measured (meter), 2026-10-12 |
| Drive status values, seek and restore behaviour | measured (port reads against the emulator) |
| The drive's write gate follows WG/ alone | measured (scope and emulator), 2026-11-27 |
| Q4 pulse width, VCO control voltage, charge pump, 2XCLK and TCLK waveforms, supply rails and ripple | **not measured** |
| Regulator output capacitor | measured out of circuit (LCR meter, 120 Hz), 2026-12-06: 12.0 uF, 129 ohm series resistance: failed. The board's electrolytics were replaced the same day; G4 has not been re-checked since |
| Which parts are actually fitted at A4, D3, C3, E3, D4, C4, H2/H3 | **not checked** |
| The SEC tap of B4, the step generator, the index delay | drawing only |
| Positions of the Q4 and VCO trimmers on the board | not recorded |

## Discrepancies

- **Revision.** The drawing is 001790 rev 3, the board 001790-04. One known
  part difference: the precompensation delay chain is drawn with 7404s and
  the board has 74H04. **[photo]**
- **C4 is drawn as two types.** On the left half its gate with pins 4, 5 and
  6 is labelled "74LS02" and drawn as a NOR; on the right half its gates with
  pins 9, 10, 8 and 1, 2, 3 are labelled "LS32". All of those pin groups are
  the 74LS32's (a 74LS02 has its outputs on 1, 4, 10, 13), so C4 is most
  likely one 74LS32 and the "NOR" is an OR drawn for active-low signals:
  WGM/ = WFSCT/ OR WG/. The part on the board has not been read.
  **[drawing]**, **[inferred]**
- **The inverter between WG/ and C2** (pins 11 to 10) is labelled H2 or H3;
  the scan does not settle it. H3 has five other sections on the sheet, so a
  sixth section of H3 is the likely reading. **[drawing]**
- **Speed-specific parts in the separator.** The drawing asks for a Signetics
  74LS74 at A4, a 74ALS74 at D3, 74S74 at C3 and E3, and 74S04 and 74ALS04
  sections at D4. The board as photographed shows TI 74LS74s; which part sits
  at A4 has not been checked. A substitute of another speed changes the
  separator's timing. **[drawing]**, **[photo]**
- **G4.** Design value 500 ns for an ST-506, found at 550 to 560 ns. Drift of
  the trimmer or the timing capacitor over 45 years; corrected.
  **[measured]**
- **Component designators repeat.** R10 to R13 and C10 appear both in the
  read input and +3.5 V supply on the left half and in the loop filter table
  on the right half, as far as the scan can be read. **[drawing]**
- **Location rows.** An earlier note of this project gave the rows as A to N.
  The drawing has chips at P4 and Q2 to Q4, so the rows must run to Q.
- **Handwriting on the scanned drawing** (a previous owner's): "510 us"
  beside SECTOR and a note about the index delay beside INDEX. The sector
  slot measured on this controller is 504 us.
