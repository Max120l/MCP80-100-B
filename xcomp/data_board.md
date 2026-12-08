# XCOMP XS data board (001785-1)

Reference notes on the S-100 side board of the XCOMP ST/S hard disk
controller: about 40 TTL chips forming a bit-serial, microcoded sequencer
with a writable control store. **No schematic of its logic is known.** The
vendor drawing "S-100 Data Board" shows the bus buffers and draws everything
else as one box labelled "DFM-360 DISK CONTROLLER". What follows was traced
on one board from October to December 2026 with a continuity meter, an
oscilloscope and photographs. Every pin is now on a net or known to be
unconnected, but this text grew with the tracing: a few older paragraphs
still say "not traced" where the netlist has the pin, and how the parts work
together is understood only in part.

The machine-readable version of everything in this file is
[data_board/netlist.yaml](data_board/netlist.yaml); the schematic drawn from
it is [data_board/xcomp_data_board_schematic.pdf](data_board/xcomp_data_board_schematic.pdf)
(KiCad project in `data_board/kicad/`); the pins still to be traced are listed
in [data_board/untraced_pins.md](data_board/untraced_pins.md). If this file
and the netlist disagree, the netlist is right.

Every fact carries its source:

| Tag | Meaning |
|---|---|
| **[meter]** | continuity beeped on the unpowered board |
| **[scope]** | seen on the oscilloscope with the controller running |
| **[photo]** | read from photographs of the board, not beeped |
| **[drawing]** | from the vendor drawing "S-100 Data Board" (pages 1 and 2 of the circulating schematic PDF), not checked on the board |
| **[manual]** | from the vendor's "ST/S Users Manual" |
| **[inferred]** | a conclusion; may be wrong |

## The board

![Component side, S-100 fingers to the left](images/board_xs_data_001785-1.jpg)

- Marked "XCOMP", 001785-1, "MADE IN USA"; serial sticker 12776. TI parts
  with date codes of 1981 and 1982. **[photo]**
- One 7805 regulator on a heat sink; +8 V at 700 mA from the S-100 bus.
  **[manual]** Its input capacitor, a 15 uF 16 V axial electrolytic, was
  found dead on 2026-12-06; the regulator had been oscillating at 1.36 MHz,
  which was the cause of fault 3 ([troubleshooting.md](troubleshooting.md)).
  A 15 uF 35 V tantalum is fitted now.
- Two connectors: the S-100 edge (P1; only some fingers are plated) and a
  26-pin header (P2) for the ribbon to the STS interface board.
- The interface board does the port decode for both boards. This board gets
  two address bits and two strobes over the ribbon and has its own S-100 data
  buffers. **[drawing]**

Full-size photographs for tracing:
[component side](images/data_board_component_side.jpg),
[solder side](images/data_board_solder_side.jpg), and the
[solder side mirrored into the component-side view](images/board_xs_data_bottom_as_seen_from_top.jpg).

## Chip map

Locations are a row letter and a column digit, printed on the board. With the
S-100 fingers to the left, rows A to H run from the top and columns 1 to 5
from the fingers to the right. **[photo]**; types read from the packages.

| | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| **A** | 7805 (regulator) | 74LS00 | 74S64 | 74LS20 | 74LS74 |
| **B** | 74S201 (256 x 1 RAM) | 74LS161 | 74LS10 | 74LS32 | 74LS51 |
| **C** | 7438 | 74LS161 | TMS2147H (4096 x 1 RAM) | 74LS04 | 74LS109 |
| **D** | 74LS373 | 74LS161 | 74LS109 | 74LS04 | 74S64 |
| **E** | 74LS244 | 74LS165 | 74LS175 | 74LS175 | 74LS155 |
| **F** | 74S64 | 74LS86 | 74LS02 | 74S11 | 74LS109 |
| **G** | 74LS244 | 74LS244 | 74LS132 | 74S64 | 74LS164 |
| **H** | 74LS51 | 74LS164 | 74LS175 | 74LS138 | 74LS164 |

In the full-size photographs the board lies with the **fingers up**: there
row A is at the right, row H at the left, column 1 at the top. Every chip then
has its notch to the right, pin 1 at the top right, the top pin row numbered
right to left and the bottom row left to right.

## Connectors

### P2, the ribbon to the interface board

| P2 pin | Signal | Direction | On this board | Source |
|---|---|---|---|---|
| 1 | SA0 | in | E5-13 | [drawing] |
| 3 | SA1 | in | E5-3 | [drawing] |
| 4 | RESET | in | F3-11 | [drawing] |
| 5 | READ/ | in | E5-2 | [drawing] |
| 7 | WRT/ | in | E5-14 | [drawing] |
| 9 | WFSCT/ | out | H4-15 (74LS138 output Y0) | [drawing]; seen low during write-gate blips [scope] |
| 11 | CINT/ | in | C1-9 and C1-10, 1 k pull-up | [drawing] |
| 13 | WG/ | out | **E4-11** (74LS175, /Q of the third flip-flop) | [drawing], [scope] |
| 15 | RG/ | out | E4-6 (/Q of the second flip-flop) | [drawing] |
| 17 | RDATA/ | in | **F2-5**. The drawing says F2-4: wrong | **[meter]**, [scope] |
| 19 | SECT/ | in | A2-5, 1 k pull-up | [drawing] |
| 21 | DCLK | in | F5-4 and G3-13, nothing else | **[meter]** |
| 23 | INDEX/ | in | C4-11, 1 k pull-up | [drawing] |
| 25 | WDATA/ | out | G4-8 (74S64 output) | [drawing] |
| 2, 6 to 26 even | ground | | | interface board drawing |

WG/ is, by itself, the drive's write gate: the interface board only gates it
with its "enable interface" bit (see [interface_board.md](interface_board.md)).
RDATA/ idles high and a 1 is low; the header mark is a clean low pulse of 800
to 830 ns whose falling edge comes about 26 ns after a DCLK falling edge.
DCLK is 5 MHz, about 105 ns high. **[scope]** The clock is called RCLK in the
earlier notes of this project.

### P1, the S-100 edge **[drawing]**

| Signal | Fingers | To |
|---|---|---|
| DO0 to DO7 | 36, 35, 88, 89, 38, 39, 40, 90 | E1 (74LS244) inputs 11, 13, 15, 17, 2, 4, 6, 8 |
| DI0 to DI7 | 95, 94, 41, 42, 91, 92, 93, 43 | G2 and G1 (74LS244) outputs 9, 7, 5, 3, 18, 16, 14, 12 |
| VI0/ to VI7/ | 4 to 11 | jumper pads |
| +8 V, ground | 1 and 51, 50 and 100 | regulator (standard S-100; not on the drawing) |

## The bus side, from the vendor drawing

All **[drawing]** unless noted.

- **E1** (74LS244, both enables grounded) buffers DO0 to DO7 onto an internal
  write bus (E1 outputs 9, 7, 5, 3, 18, 16, 14, 12 for bits 0 to 7). Where
  that bus goes is not traced.
- **E5** (74LS155) decodes SA0 (pin 13), SA1 (pin 3), READ/ (pin 2) and WRT/
  (pin 14):

  | Port | Read strobe | Write strobe |
  |---|---|---|
  | BASE+4 | STATE/ (E5-7): status buffer G1 | CMD/ (E5-9): command register |
  | BASE+5 | (E5-6, unused) | ADR/ (E5-10): buffer address |
  | BASE+6 | DFR/ (E5-5): data buffer G2 | DFW/ (E5-11): data in |
  | BASE+7 | (E5-4, unused) | (E5-12, unused) |

  E5-11 reaches E2-1, the load input of the 74LS165 shift register, through
  the factory rework wire described below. **[meter]**
- **G2** (74LS244, enabled by DFR/) puts the data port on the bus; its inputs
  are not traced.
- **G1** (74LS244, enabled by STATE/) is the controller status:

  | Status bit | G1 input | Signal on the drawing | Meaning |
  |---|---|---|---|
  | 0 | 11 | INT | DONE |
  | 1 | 13 | START | BUSY. Driven by E3-15 **[meter]** |
  | 2 | 15 | COMPER | COMPARE ERROR |
  | 3 | 17 | LPER | CRC ERROR |
  | 4 | 2 | INDST | DELAYED INDEX |
  | 5 | 4 | SECST | SECTOR: the sector latch in A2, see below **[meter]** |
  | 6 | 6 | CINT | SEEK END |
  | 7 | 8 | ground | |

- **C1** (7438, open collector): gate 3 (pins 9, 10 to 8) inverts CINT/ from
  the interface board, with 1 k pull-ups on input and output; its output is
  the SEEK END status bit and feeds gate 2 (pins 4, 5 to 6), which goes to
  interrupt jumper pad "B". Gate 1 (pins 1, 2 to 3) puts INT on jumper pad
  "A". The pads can be strapped to any of VI0/ to VI7/. The drawing does not
  show the fourth gate; its input pin 12 is BUSY **[meter]**. On this board
  no jumper is fitted: C1-3 and C1-6 end at vias A and B, and VI0/ to VI7/
  (P1-4 to 11) touch nothing, so the controller raises no interrupt and the
  software polls the status port. **[meter]**

## How the sequencer works, as far as understood

Most of this section is **[inferred]** from the chip types, the microcode
tables and a few scope observations. The functional description of the
microcode words is in [format_and_programming.md](format_and_programming.md).

- **Storage is bit serial.** The only memories are a 4096 x 1 RAM (C3) and a
  256 x 1 RAM (B1). C3 holds the data buffer (256 bytes) and the two microcode
  banks of **128 words each**; B1 holds the compare buffer, 16 bytes per bank.
  See the memory map in the RAM section below. **[meter]** for the wiring,
  **[inferred]** for the reading.
- **B2, C2, D2** (three 74LS161) form a 12-bit counter: bit and byte address
  for the RAMs. All three clocks are on the bit clock, all three ENP inputs on
  the ENABLE net, the three clear inputs are chained. **[meter]** / **[photo]**
- **E2** (74LS165) turns a byte from the CPU into serial data: its load input
  is the BASE+6 write strobe. **[meter]** **G5, H5, H2** (74LS164) convert
  serial to parallel; G5 and H5 are clocked by the bit clock. **[meter]**
- **E4** (74LS175) is the register that holds the current microcode word's
  gate bits: it is clocked once per word (the register clock), its third
  flip-flop gives WG/ and its second RG/. **H3** (74LS175), on the same
  register clock, holds the function nibble, which **H4** (74LS138) decodes.
  Both are loaded from the word shift register H2; see "The word register"
  below. **[meter]** **E3** (74LS175) is on a
  different clock; its fourth flip-flop is BUSY. **[meter]**
- **H4 decodes the function nibble held in H3**; see the next section, traced
  on 2026-12-02. **[meter]**
- **F2** (74LS86): gate 2 has RDATA/ on pin 5 and, on pin 4, the serial
  output of the 16-bit check register, H5-13 (G5 + H5, see below).
  **[meter]**, **[scope]** On the scope
  pin 4 shows 1111 every 16 bits while a header is read (the preset F0h
  turning over), then F0h XOR the sector number when the check bytes arrive.
  It is quiet outside the fields the sequencer reads.
- **The sequencer waits by stopping its counters.** While a word such as
  "wait for the mark" is pending, ENABLE is low: the address counters stand
  still and no register clock is produced. The release restarts both. This is
  where the board's main fault sits. **[scope]**

## The word register **[meter]**, 2026-12-04

Microcode words come out of the RAM C3 one bit at a time, bit 0 first, into
the 74LS164 at H2 (both serial inputs, pins 1 and 2, on the RAM output C3-7).
H2 shifts on the bit clock while ENABLE is high. Its eight outputs go to the
data port buffer G2 and to the two word registers:

| H2 output | data port bit (G2) | word bit at the register clock | goes to |
|---|---|---|---|
| QA, pin 3 | 7 (G2-8) | 6 | E4-4, D of E4 flip-flop 1 (E4-2 runs F5 flip-flop 1) |
| QB, pin 4 | 6 (G2-6) | 5 | E4-5, D of the READ GATE (RG/ = E4-6) |
| QC, pin 5 | 5 (G2-4) | 4 | E4-12, D of the WRITE GATE (WG/ = E4-11) |
| QD, pin 6 | 4 (G2-2) | 3 | H3-12, then H3-10 = select C of H4 |
| QE, pin 10 | 3 (G2-17) | 2 | H3-13, then H3-15 = select B |
| QF, pin 11 | 2 (G2-15) | 1 | H3-5, then H3-7 = select A |
| QG, pin 12 | 1 (G2-13) | 0 | H3-4, then H3-2 = enable G1 |
| QH, pin 13 | 0 (G2-11) | (previous word's bit 7) | nothing else |

When the CPU reads a byte through the data port, all eight bits are in, and
QH holds bit 0. The register clock comes one bit earlier, on the clock edge
that shifts in the word's last bit. E4 and H3 sample H2 just before that
edge, when each bit sits one place further up: QA holds bit 6, QG bit 0.
Bit 7 never passes through a register. B3 gate 3 takes it straight from the
RAM output at the last bit (B3-10 = C3-7, gated by F4_6 and ENABLE), and it
resets the fetch flag F5 FF2: that is the repeat bit.

This wiring gives exactly the word format worked out from the microcode
tables and the captures ([format_and_programming.md](format_and_programming.md)):
bit 7 repeat, bit 6 continue (E4 FF1; 0 only in the end word 0Fh), bit 5
read gate, bit 4 write gate, bits 3 to 1 the function, bit 0 the decoder's
enable. A register clock one bit early or late would put the write gate on
during the read routines' 6Dh sync words. **[meter]** for the wiring,
**[inferred]** for the timing; the scope agrees. At a blip the register clock
fires on two successive bits, so E4 and H3 load a "word" that is only one
bit into the shift register: it holds the end of the previous word, shifted
up by one place.

## The function decoder, the ENABLE gate and DONE **[meter]**, 2026-12-02

![Function decoder, ENABLE gate and DONE flip-flop (sheet 3 of the schematic)](data_board/sequencer.png)

**H3 and H4.** H3 (74LS175, loaded by the register clock once per word) holds
the low nibble of the microcode word; its D inputs come from H2 (above). H4
(74LS138) decodes it: H3's first flip-flop (pin 2) is H4's enable G1, and
pins 7, 15 and 10 are its selects A, B and C. H4's two low-active enables
(pins 4 and 5) are both on F5-9, the Q/ of F5's second flip-flop. With the
word values of the standard routines this gives:

| H4 output | Function code | Word | Goes to |
|---|---|---|---|
| Y0, pin 15 | 1 | 41h wait for SECTOR, 51h write gray mark | D4-9; clear of shift register G5 (G5-9); clears of both D3 flip-flops (D3-1, D3-15); ribbon pin 9, WFSCT/ ([drawing]) |
| Y1, pin 14 | 3 | 63h wait for the field mark | D4-11 |
| Y2, pin 13 | 5 | 65h compare | F3-5 |
| Y3, pin 12 | 7 | 67h check bytes | F3-3 |
| Y4, pin 11 | 9 | 49h test | D4-1 |
| Y5, pin 10 | B | 5Bh write the field mark | clear of shift register H5 (H5-9); C4-3 |
| Y6, pin 9 | D | 6Dh, DDh, 5Dh sync / data | serial input of G5 (G5-1); C4-5 |
| Y7, pin 7 | F | 0Fh end of operation | D4-5; clear of the DONE flip-flop (A5-13); F2-13; 470 pF to ground |

The assignment of codes to word bits (bit 0 = H3 pin 2, and so on) is
**[inferred]** from the word values; the connections are beeped. One sweep
found D3-1 and D3-15 on the Y0 net and another did not; a re-check from
H4-15 confirmed them, and ribbon pin 9.

**D5, the ENABLE gate.** D5 is a 74S64, Y = not(A.B.C.D + E.F + G.H.I + J.K).
Its output is ENABLE, the count enable of the address counters; while any
term is true the counters stand still.

| Term | D5 pins | Signals | Meaning |
|---|---|---|---|
| 1 | 1, 11, 12, 13 | SECT/ (ribbon pin 19, direct) · F4_6 · F4_6 · D4-8 (= Y0) | wait for the sector pulse |
| 2 | 2, 3 | D4-6 (= Y7), twice | end of operation; not gated by F4_6 |
| 3 | 4, 5, 6 | A4-8 · D4-10 (= Y1) · F4_6 | wait for the field mark |
| 4 | 9, 10 | A2-11 · C5-10 | stop at the word boundary when idle or done |

- F4_6 is the output of F4 gate 2, the AND of the low three bits of counter
  B2 (B2-14, 13, 12): bit 7, the last bit of the byte. A wait therefore stops
  the counters at the end of the waiting word.
- **The mark detector** is A4 gate 2: A4-8 = not(G5-3 . G5-4 . G5-5), with
  pins 12 and 13 both on G5-3. It goes low when the first three stages of
  shift register G5 all hold a 1. G5 is clocked by the bit clock; it is held
  cleared while function 1 is selected and shifts in zeros while function D
  is selected (its serial inputs are Y6 and H1-8, a 74LS51 that passes it the read
  data, see below). With
  the 4-bit mark this puts the release 2.5 bits into the mark, one register
  delay and two gate delays after the bit clock edge: the 35 to 50 ns seen on
  the scope.
- **Term 4.** A2-11 = not(A5-9 . BUSY); C5-10 is the Q of C5's second
  flip-flop (J = F4_6, clock = bit clock, preset = internal reset; K/ and
  clear not traced). C5-10 also goes to B5-3 and F4-2.

**The DONE flip-flop** is the second half of A5 (74LS74): its Q/ (A5-8) is
the INT net, status bit 0; its Q (A5-9) feeds term 4. It is preset by the
internal reset, cleared by Y7 (end of operation), and clocked by the index
pulse (INDEX/ inverted by C4, pin 10) with D = C1-11, the open-collector NAND
of BUSY and A5-5. A5's first flip-flop shares the clock, has D and preset
tied high and is cleared by the internal reset: its Q (A5-5) is set by the
first index pulse after a reset and is status bit 4 (G1-2). So at the second
index pulse an operation that is still busy is ended: DONE with BUSY, the
manual's "sector not found".

**The header error flags** are the two halves of D3 (74LS109), both clocked
by the bit clock with K/ tied high, so that once set they stay set:

| Flip-flop | J | Q | Cleared by |
|---|---|---|---|
| 1: COMPARE ERROR | F3-4 = NOR(Y2, F3-6): function 5 selected and F3-6 low | D3-6 = G1-15 (status bit 2) = A3-1 | Y0 (D3-1) |
| 2: check error ("CRC ERROR") | F3-1 = NOR(Y3, F3-2): function 7 selected and F3-2 low | D3-10 = G1-17 (status bit 3) = A3-6 | Y0 (D3-15) |

F3-6 is F2-8, the XOR of RDATA/ (F2-9) and the output of the 256 x 1 RAM B1
(F2-10 = B1-6): **B1 is the compare buffer**. F3-2 is F2-6, the XOR of RDATA/
and the check register's serial output; F2-6 also goes to H1-10. Both flags
are cleared only by the decoded function line Y0, which has no filter: see
the open questions.

**A3, the conditional jump** (2026-12-03). A3 (74S64) drives LOAD/ of all
three address counters (A3-8 = B2-9 = C2-9 = D2-9):

| A3 inputs | Signals | Meaning |
|---|---|---|
| 1, 11, 12, 13 | COMPARE ERROR . F4_6 . F4_6 . TEST | reload if the header did not compare |
| 2, 3 | ADR, twice | the CPU writes the buffer address (BASE+5) |
| 4, 5, 6 | TEST . F4_6 . check error | reload if the header's check failed |
| 9, 10 | grounded | unused |

TEST is D4-2, the inverted Y4 line; ADR is D4-12, the inverted ADR/ strobe.
At the last bit of the test word (49h) a header that failed makes the
counters load again; a good header lets the routine run on into the data
field. This is the only conditional jump in the machine.

**The address latch and the counters** (2026-12-03). E1's outputs, the
internal write bus, go bit for bit to the D inputs of D1 (74LS373, latch
enable = ADR, output enable grounded) and to the parallel inputs of the
shift register E2 (bit 0 on input H, which shifts out first: least
significant bit first). D1's low nibble feeds the data inputs of counter D2
and its high nibble those of C2. B2's data inputs are grounded. So:

- **B2 is the bit counter** (it loads 0; ENT = ENABLE; its carry and fourth
  bit are unused); F4_6 is its count 7;
- **D2 and C2 are the byte address**, low and high nibble (D2 counts when
  F4_6 is high, C2 when D2 carries; C2's carry goes to F5-14);
- a jump reloads the address the CPU last wrote to BASE+5, which for a read
  is the routine's start address: a failed header restarts the routine on the
  next sector.

**The two RAMs** (2026-12-03, evening).

| | C3, 4096 x 1 | B1, 256 x 1 |
|---|---|---|
| holds | the data buffer and both microcode banks: see the memory map below | the compare buffer, 16 bytes per bank |
| bit address | bits 0 to 2 of counter B2 on pins 1, 2, 3 | bits 0 to 2 of B2 on pins 1, 2, 15 |
| upper address | pin 12 = F3-10, pin 13 = F1-8 (below) | pin 14 = BANK1 (E3-7) |
| byte address | bits 0 to 6 on pins 4, 5, 6, 17, 16, 15, 14 | bits 0 to 3 on pins 7, 9, 10, 11 |
| data in | pin 11 = B5-6 = not(RDATA/ . C5-10 + E2-7 . C5-9): the disk data when C5's second flip-flop is set, the CPU's serial data when it is clear | pin 13 = E2-7, the *inverted* serial output of E2: compare bytes are stored inverted |
| data out | pin 7 = H2-1 (serial input of the word shift register), G4-11 (write data gate), B3-10 | pin 6 = F2-10, the compare gate |
| write enable | pin 8 = B4-6 | pin 12 = B4-6 |
| select | pin 10 = E3-10 (also H1-2) | pin 3 = H1-6; pins 4 and 5 grounded |

**Memory map of C3** (2026-12-04). C3 has 12 address lines: the bit number
(3), byte address bits 0 to 6 (7), and two more made by gates:

- pin 12 = F3-10 = NOR(F5-9, DBE) = fetch flag AND NOT data-buffer-enable;
- pin 13 = F1-8 = not(DBE . BA7 + BANK1 . fetch . not DBE + not fetch . BA7),
  where BA7 is byte address bit 7 (C2-11, which goes nowhere else) and
  "fetch" is F5-10, the Q of F5's second flip-flop: high while microcode
  words are executed, low while a word repeats over the 256-byte buffer.

| Situation | pin 12 | pin 13 | Area |
|---|---|---|---|
| executing microcode, bank 0 | 1 | 1 | 128 words |
| executing microcode, bank 1 | 1 | 0 | 128 words |
| a data word repeating over the buffer | 0 | not BA7 | data buffer, 256 bytes |
| CPU access with DATA BUFFER ENABLE set | 0 | not BA7 | data buffer |
| CPU access without it (microcode load) | 1 | not BANK1 | the selected bank |

So **each microcode bank has 128 words, and byte address bit 7 is ignored
when microcode is fetched**: addresses 80h to FFh are the same words as 00h
to 7Fh. The standard routines fit: the read routine runs from D7h (= 57h)
through FFh into 00h to 20h, contiguous in 7 bits. The reading assumes the
74S64 pin table, which the traced inputs fit. **[inferred]** B4-6 = bit
clock OR B4-4 is the write pulse of both RAMs and also the clock of the shift
register E2 (E2-2). B3-8 = not(F4_6 . C3-7 . ENABLE) is low at the last bit of
a word whose bit 7 is 1; it is the K/ of F5's second flip-flop, whose J is the
carry of the byte address: by the microcode tables, the "repeat this word
until the buffer address wraps" of words DDh and E7h. **[inferred]**

With the stored bytes inverted, the compare gate F2-8 = RDATA/ xor B1-6 is low
on a mismatch, which sets COMPARE ERROR. (This assumes the 74S201's output is
inverting, as in the from-memory pin table.)

**Other flip-flops found the same day.** F5's second flip-flop (its Q/
enables H4, its Q is an input of the register clock gate): J = C2-15, the
carry of counter C2; K/ = B3-8 = not(F4_6 . B3-10 . B3-11); clear strapped to
+5 V; preset by BUSY. C5's second flip-flop (C5-10, term 4): J = F4_6, K/ =
C5-6 (Q of C5's first flip-flop), clear strapped to +5 V, preset by the
internal reset; its Q/ goes to B5-1 and B5-4. F4 gate 1 = C5-10 . RST_N (its
third input, F4-1, is left floating) drives C5-5, the preset of C5's first
flip-flop.

**The internal reset** RST_N is F3-13, the NOR of RESET from the ribbon and
F3-12, which is C4-2 (an inverter whose input C4-1 is not traced). It goes to
A5-1, A5-10, C5-11, E4-1, H3-1, H2-9, F4-13 and A2-1.

**Tied-high inputs.** One net, called TIED_UP in the netlist ("T.U." on the
vendor drawing), holds inputs high through two 1 k pull-up resistors in two
places on the board, R5 and R8 (500 ohm to +5 V together): the clear inputs of all three
address counters (which are therefore never cleared, only loaded), F5-3,
D3-3, D3-13, A5-2, A5-4 and E5-1. Two inputs are left floating by the
design (megohms to both rails): F5-5, the preset of F5's first flip-flop, and
F4-1. F5-7, D3-7 and D3-9 are unused outputs.

**H1 and the write data gate G4** (2026-12-04). H1 is a 74LS51 (dual
AND-OR-INVERT; marked LS51N, the last chip on the board whose type had not
been read). The two spare inputs of its 3-input ANDs are left floating:

- H1-8 = not(RG . F2-6 + RG/ . F2-3): G5's second serial input, the mark
  detector's data. With the read gate on it is the read data XOR the check
  register output (F2-6), inverted; with the read gate off it is F2-3.
- H1-6 = not(CBE + RG . fetch flag): the chip select of the compare RAM B1,
  active while the CPU writes the compare buffer and while microcode with the
  read gate on runs.

G4 (74S64) makes the serial write data WDATA/ (G4-8, ribbon pin 25):

| G4 term | inputs | when |
|---|---|---|
| A.B.C.D | fetch flag/ (three pins), C3 output | a repeat word: the data buffer's bits |
| E.F | G4-2 = F2-2 (driver not found yet), Y6 (function D) | sync, check bytes (5Dh) |
| G.H.I | B2 QC (bit counter bit 2), Y5 (function B, two pins) | the field mark (5Bh) |
| J.K | both grounded | unused |

So during the field-mark word the write data is bit 2 of the bit counter:
four bits of one level, then four of the other. How that becomes the mark
seen in the captures (in the interface board's encoder) is not worked out. Y5
and Y6 are H4's outputs inverted by C4 (C4-4, C4-6). E4's fourth flip-flop
is unused, and its first flip-flop's Q/ (word bit 6 inverted) is the trigger
of the pulse shaper G3 (G3-4). **[meter]** for the wiring; the 74S64 pin
table, and therefore the grouping of G4's terms, is from memory **[inferred]**.

**What E4's first flip-flop says about the clock select.** The same bit
(word bit 6) drives both clock paths: its Q opens the disk clock path
through F5's first flip-flop, its Q/ lets the G3 loop run. Bit 6 is 1 in
every word of the standard routines, the write words (50h, 5Bh, DDh, 5Dh)
included, and 0 only in the end word 0Fh. E4 is also cleared by the internal
reset. So, by the wiring, the disk clock runs the sequencer during reads
*and* writes, and the G3 loop clocks the board only after the end word, after
a reset and in a blip's garbage word (where the scope saw it start, together
with WG/). Then the loop is not a write-mode clock but the board's own clock
while idle, presumably to move bytes between the CPU and the bit-serial RAM:
close to the guess of 28 November recorded as a wrong turn in
[troubleshooting.md](troubleshooting.md). That reading needs the scope: look at
G3-6 while the controller is idle, and during a normal write. **[inferred]**

**G5 + H5: one 16-bit register for the mark and the check bytes**
(2026-12-04). G5's last output (QH, pin 13) feeds both serial inputs of H5,
so the two 74LS164 are one 16-stage shift register on the bit clock. Only
G5's first three stages (the mark detector, A4) and H5's last stage (H5-13)
are used. H5-13 goes to:

- F2 gate 2 with the read data: F2-6 = RDATA/ xor H5 QH;
- F2 gate 1 with the write data: F2-3 = WDATA/ xor H5 QH;
- G4 term E.F, which writes it out during function D words (5Dh, check).

H1 feeds G5 from F2-6 while the read gate is on and from F2-3 while it is
off. So, outside the words that clear it or fill it with zeros, each bit
entering the register is the data bit XOR the bit 16 places earlier: a
running XOR of 16-bit words. That is exactly the check measured in the
captures: check byte 0 = XOR of the even bytes, check byte 1 = F0h XOR the
odd bytes ([format_and_programming.md](format_and_programming.md)). The F0h
is the field mark itself. During the mark word (5Bh, Y5) H5 is held cleared
and the write data is bit 2 of the bit counter: 0000 1111 in time, F0h
written bit 0 first. That byte enters the register and becomes the starting
value. In a read, the twelve 6Dh sync words fill the register with zeros
(G5's other serial input is Y6/), the mark detector fires on the mark's
ones, and the mark goes on into the register the same way. During the check
words (67h, Y3) F2-6 compares the incoming check bits with the register;
a low there sets the check error flag. **[meter]** for the wiring,
**[inferred]** for the operation; the scope's "1111 every 16 bits" at F2-4
during a header (2026-11-28) is the mark circulating. Not worked out: how
two check bytes come out of the single 5Dh word of the write routine.

**When the RAMs are written** (2026-12-04). The write pulse of both RAMs
is BITCLK OR B5-8 (B4 gate 2). B5 gate 1 (74LS51) allows it in two cases:

- the CPU side is selected (C5 flip-flop 2 clear, so the RAM's data input is
  the CPU's serial data from E2) and the CPU's last data-port access was a
  write;
- a repeat word with the read gate on (E7h): the disk's data goes into the
  buffer.

"Last access was a write" is a latch made of B3 gates 1 and 2 (cross-coupled
NANDs): a write to the data port (DFW/, BASE+6) sets it, a read of the data
port (DFR/) resets it. C5 flip-flop 1 has J and K/ grounded and its clear
pulled up by R4 (with the clear of flip-flop 2): F4-12 presets it, and its clock is C4-8 = not(A2-8), where A2-8 =
NAND(DFR/, DFW/): so the end of every data-port access, read or write,
clears it (traced 2026-12-05). **[meter]**

**The sector latch, status bit 5** (2026-12-05). A2 gates 1 and 2 are a
cross-coupled NAND latch: a sector pulse (SECT/, A2-5) sets it, the internal
reset (A2-1) clears it. Its output A2-6 is the SECTOR status bit (G1-4,
SECST), as on the drawing. Like the index flag in A5, it is set by the first
pulse after a command and cleared by the next write to BASE+4. **[meter]**

**Unused parts found 2026-12-05.** B4 gate 4 (inputs floating), E2's QH and
serial input (floating), the four Q/ outputs of H3, A5-6, the three spare
decoder outputs of E5, and D4 inverter 2, whose input is on RDATA/ but whose
output goes nowhere. The presets of both header-error flip-flops (D3-5,
D3-11) float; a floating LS input reads high, so they are inactive, though a
floating input is a possible noise entry. E2's clock inhibit is grounded.
**[meter]**

**What this says about the fault.** By this wiring, once the mark detector
has released, none of the four terms should come back in the middle of a bit:
G5, C5 and the counters change only on bit clock edges, and H3 only on the
register clock. Yet the scope shows ENABLE dropping again for half a bit. So
the dip is a short false pulse on one of the decoded lines, or comes through
a pin not traced yet. The measurement that settles it: at a fault, which of
D5's inputs A4-8, D4-8, D4-6, A2-11 rises with the dip. Not done yet. The
dip then explains the rest: ENABLE is an input of the register clock gate and
the counters' enable, so the first register clock pulse is cut short, the
counters miss an edge, and a second pulse follows one bit later.
**[inferred]**

**Measured 2026-12-06 [scope].** The term is the first one, the wait for the
sector pulse: D4-8 rises with the dip. It rises because the decoder H4 shows
function 1 for 50 ns, and that because H3 was clocked partly by a runt pulse
on the register clock at H3-9, 36 ns after the bit clock fell. The wiring was
not at fault: the runt came from a 1.36 MHz ripple on the +5 V rail (the
regulator's input capacitor had failed), and it stopped when the capacitor
was replaced. The chain, with times, is in
[troubleshooting.md](troubleshooting.md), entry of 5 and 6 December.

## The clock path **[meter]**

![The clock paths and the register clock (sheet 2 of the schematic)](data_board/clock_enable.png)

```
P2-21 DCLK --+-- F5-4    74LS109 flip-flop 1, clock
             +-- G3-13 --\
   F5-6 (Q1) --- G3-12 ---NAND, 74LS132 gate 4--- G3-11 --- F4-9 --\
                 G3-6 (pulse shaper, write mode) ---------- F4-10 ---AND, 74S11 gate 3--- F4-8
                 E5-10 (ADR/, CPU write of BASE+5) --------- F4-11 --/
                                                                                          |
     BITCLK:  B2-2  C2-2  D2-2     clocks of the three 74LS161 counters
              D3-4  D3-12          both clocks of D3 (74LS109)
              C5-12 F5-12          second clocks of C5 and F5 (74LS109)
              G5-8  H5-8           clocks of two 74LS164 shift registers
              B4-2  B4-5  B4-10    one input of three 74LS32 OR gates
```

- The DCLK net was swept end to end: header pin 21, F5-4 and G3-13, nothing
  else. So was F5-6: it goes to G3-12 only. (2026-12-02)
- The bit clock is the AND of three sources (2026-12-02): the gated disk
  clock (F4-9), the pulse shaper's output G3-6 (F4-10), and ADR/, the write
  strobe of the buffer address port (F4-11, from E5-10, which also goes to
  G3-1 and D4-13). A CPU write of the buffer address therefore holds the bit
  clock low and ends with one clock edge, presumably the edge that loads the
  address counters. **[inferred]** In a read G3-6 is flat high **[scope]**
  and ADR/ is idle, so only the F4-9 path is active.
- B4 gate 3 (ENABLE inverted OR bit clock) drives the clock of the 74LS164 at
  H2 (B4-8 = H2-8): H2 shifts only while the sequencer is not waiting.
  (2026-12-02)
- F5's first flip-flop is clocked by DCLK itself; its Q (F5-6) opens G3
  gate 4. Before a write-gate blip G3-11 carries the gated disk clock (low
  while DCLK is high); when the write gate bit is set, G3-11 stays high and
  the pulse shaper described below takes over. So F5-6 acts as a
  read / write clock select. **[scope]**
- **In a read the bit clock is DCLK inverted and two gate delays late**
  (74LS132, then 74S11), on a single net that runs from column H to column B
  with twelve inputs on it. WG/ changes 28 ns after a DCLK falling edge.
  **[scope]**
- No pin of B1 and no output of C1 is on the net, and G4-8 is not its driver:
  three wrong guesses, kept in the netlist as negative results.

**G3 gates 1 to 3: a pulse shaper.** Gate 2's output (pin 6) feeds gate 1
(pin 2); gate 1's output (pin 3) goes through a 220 ohm resistor (218
measured) to a node with a small capacitor to ground (marked "100": 10 or
100 pF) and both inputs of gate 3 (pins 9, 10); gate 3's output (pin 8)
returns to gate 2 (pin 5). Pin 1, the free input of gate 1, is ADR/; pin 4,
the free input of gate 2, is E4-3, the Q/ of E4's first flip-flop (word bit 6
inverted; traced 2026-12-04). **[meter]** On the scope pin 6 is flat high during a read and gives one low
pulse of about 65 ns per bit, locked to DCLK's falling edges, as soon as the
write-gate bit is set. **[scope]** Its output, pin 6, is F4-10: the bit clock
in write mode. **[meter]**, 2026-12-02

## The enable path and the register clock **[meter]**

```
F4-6 (74S11 gate 2, inputs 3, 4, 5 not traced)
  = D5-6, D5-11, D5-12      three inputs of the 74S64 below
  = D2-10                   ENT of the third counter
  = C5-14                   J of C5's second flip-flop
  = A4-2, A3-5, A3-11, B3-9

D5 (74S64): Y = not(A.B.C.D + E.F + G.H.I + J.K)
  pins 1 A, 11 B, 12 C, 13 D, 2 E, 3 F, 4 G, 5 H, 6 I, 9 J, 10 K, 8 Y
  D5-8 = ENABLE = B2-7, C2-7, D2-7 (ENP of the counters), A4-5, C4-13
  C4-12 (ENABLE inverted) = B4-9                              [photo]

A4 gate 1 (74LS20): A4-6 = not(A4-1 . A4-2 . A4-4 . A4-5)
  A4-1 = F5-10   Q of F5's second flip-flop
  A4-2 = F4_6
  A4-4 = BUSY    = E3-15 (driver), G1-13, F5-11 (preset of F5's second
                   flip-flop), C1-12, and A4's unused pin 3
  A4-5 = ENABLE
B4 gate 1 (74LS32): B4-3 = A4-6 OR BITCLK = REGCLK = E4-9, H3-9
```

- The F4_6 net was swept end to end. With pins 6, 11 and 12 on it, F4_6
  takes part in two of D5's four product terms; all of D5's inputs are in the
  section on the ENABLE gate above. The pin-to-term assignment of the 74S64 is
  from memory of the data book and should be checked against a data sheet
  (the traced inputs group sensibly under it, which speaks for it).
- **The register clock** is low while the bit clock is low and F5_Q2, F4_6,
  BUSY and ENABLE are all high. In normal running it is high with one low
  pulse of 100 to 140 ns every 1.6 us (8 bits). **[scope]** E3-9 is *not* on
  this net.
- F4_6 is probably "last bit of the word". **[inferred]**
- B4 gate 2 (pins 4, 5 to 6) has the bit clock on pin 5 and its output goes to
  B1-12, by the 74S201's pinout its write enable: the 256-bit RAM's write
  pulse. **[photo]** only, with straight runs assumed under two chips. B4
  gate 3 has ENABLE inverted on pin 9 and the bit clock on pin 10; its output,
  B4-8, is the clock of the 74LS164 at H2 (H2-8), which therefore shifts only
  while ENABLE is high. **[meter]**, 2026-12-02
- The counters' clear inputs B2-1, C2-1, D2-1 are tied high (the TIED_UP
  net): the counters are never cleared, only loaded. **[meter]**, 2026-12-02
- F5's first flip-flop, whose Q selects the read clock, has J and clear on
  E4-2 (the Q of E4's first flip-flop) and K/ tied high: F5-6 goes low at once
  when that bit goes low and high again at the next DCLK rising edge after it
  returns. Nothing else controls it. **[meter]**, 2026-12-02

### What the scope showed at the release of a wait **[scope]**, 2026-11-27/28

- Normal release from "wait for the mark": ENABLE rises once, 35 to 50 ns
  after the DCLK falling edge that lies 2.5 bits into the 4-bit mark, and
  stays high. The first register clock follows.
- At a fault ("blip"): the release comes at the same place, to about 10 ns,
  but the register clock fires on **two successive bits**. In most events
  ENABLE drops again about 70 ns after the next DCLK rising edge and returns
  about 25 ns after the following falling edge, right at the counters' clock
  edge. E4 then loads a word that is only one bit into the shift register,
  and WG/ goes low for one word (1.55 us).
- About 13 pF on the bit clock (a 10x probe on B4-2) removes the fault; the
  same load on ENABLE makes it worse. The margin between ENABLE (made about
  40 ns after the clock edge by logic that the bit clock itself runs) and the
  bit clock (the same edge, two gate delays late) is a few nanoseconds.

The full story, the capacitor fitted as a fix under test and what is still
open are in [troubleshooting.md](troubleshooting.md).

## Discrete parts

No designators are printed for them; the names in the netlist (CX1, R1 ...)
are ours. **[photo]** unless noted.

| Part | Where | What |
|---|---|---|
| reddish banded axial parts beside most chips | all over | bypass capacitors. The one between B3 and B4 was once mistaken for a pull-up resistor |
| tan resistors R2 to R8, brown black red = 1 k (names in [images/data_board_resistors.jpg](images/data_board_resistors.jpg)) | two at C1, one between C3 and C4, one between C3/C4 and B3/B4, three at A5 | pull-ups, all from +5 V **[meter]**: R2 CINT/ (C1-9), R3 CINT (C1-8), R4 the clears of both C5 flip-flops (C5-1, C5-15), R5 and R8 the tied-high net (500 ohm together), R6 the D of the DONE flip-flop (C1-11, open collector), R7 SECT/. The drawing's pull-up on INDEX/ is not on this board |
| CX1, green axial, marked 471K (470 pF) | between D3 and D4 | from the H4-7 / D4-5 / F2-13 net **[meter]** to ground at D4-7: slows one decoded function line by some tens of ns. It is not on the clock and it is not decoupling (both were guessed at some point) |
| CX2, green axial, marked "100", and R1, 220 ohm (red red brown) | at G3 | the RC of the pulse shaper **[meter]**. The "second resistor at G3" of earlier notes is G3's pink bypass capacitor (+5 V to ground, 2026-12-05) |
| axial electrolytics, 15 uF 16 V | beside the 7805 | the regulator's capacitors; not traced and not in the netlist. The one at the regulator's input was dead (2026-12-06) and is now a 15 uF 35 V tantalum |
| (CX3, removed) | B4 pin 2 to B4 pin 7 | a 24 pF, later 47 pF, ceramic hung here from 2026-11-28 to 2026-12-06 as a fix for fault 3. It hid the fault without being its cure and was taken off when the dead regulator capacitor was found. Not on the board, the netlist or the schematic any more |

![The 470 pF capacitor between D3 and D4](images/data_board_D4_470pF.png)

## Factory rework

- A thin blue wire on the solder side joins **E5 pin 11** (the BASE+6 write
  strobe) to **E2 pin 1** (load input of the 74LS165). **[meter]**,
  2026-11-30.
- A cut trace between E3 and E4 goes with it; it was seen on the board but
  has not been located in the photographs, and which net it interrupts is not
  recorded.

Both belong to the path by which the CPU writes a byte into the serial store,
not to the read path.

## Errors and gaps in the vendor drawing

- **RDATA is drawn to F2 pin 4; it goes to F2 pin 5.** Pin 4 is the check
  register's output. This cost an evening: the pin was scoped as read data and
  made no sense.
- The status bit the drawing calls START is the manual's BUSY.
- The fourth gate of C1 (inputs 12, 13, output 11) is not on the drawing.
- The drawing shows nothing of the rework above.
- Everything inside the box "DFM-360 DISK CONTROLLER" is missing: the drawing
  only names the pins where the ribbon signals enter and leave it (C4-11,
  A2-5, F2-4, F5-4, F3-11; H4-15, G4-8, E4-11, E4-6).

## Tracing from the photographs

At 4032 pixels across, a track is 8 to 10 pixels wide and single tracks can
be followed on the solder side; on the component side everything under a chip
is hidden. What was learned:

- Around columns A to D the solder-side picture, mirrored, sits about 70 to
  110 pixels to the right of and 15 to 35 pixels above the component-side
  picture (more towards row A): the same hole is found with that offset.
- A reflection covers the middle of the solder-side photograph; automatic
  track extraction by colour works outside it and fails inside.
- **Do not trust a track that disappears under a chip.** A component-side
  track from under B1 that passes under B2 and B3 and ends on B4-5 was read as
  the bit clock; the meter showed that two different tracks meet out of sight
  under B2. Every photo-only connection in the netlist is marked as such and
  drawn dashed in the schematic.
- Sweeping a net with the meter from one known pin (touch every pin of every
  chip in turn) found loads that no photo reading had suggested; the bit
  clock's twelfth input turned up that way.

Unconfirmed photo readings of D5's remaining inputs (pin 1 to a via beside
pin 7 and on down past row 5; pins 3 and 5 up towards row 4; pin 4 up to a
via between rows 4 and 5; pins 9 and 10 down to two vias below the chip; pins
2 and 13 with nothing visible) are kept as pin notes in the netlist.

## Probe points used so far

![E4: write gate, its D input, the register clock, read gate](images/data_board_E4_probe_points.png)

![H4 and H3](images/data_board_H4_probe_points.png)

Clip leads change this board's behaviour. A 10x probe on E4-9 or anywhere on
the bit clock hides the main fault; one on ENABLE (A4-5) makes it worse; leads
on E4-11, H4-15 and F5-4 did not hide it. To look at
the bit clock without disturbing it, solder a resistor of about 1 k at the
pin and probe behind it.
