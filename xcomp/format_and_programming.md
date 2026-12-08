# XCOMP ST/S: ports, microcode and disk format

How the controller is driven from the S-100 side, what its microcode words
mean, and what it puts on the disk. The hardware is described in
[data_board.md](data_board.md) and [interface_board.md](interface_board.md);
how the faults were found, in [troubleshooting.md](troubleshooting.md).

Sources are tagged the same way in all files of this folder:

| Tag | Meaning |
|---|---|
| **[manual]** | the vendor's "ST/S Users Manual", rev A1 |
| **[software]** | read from the vendor's own programs for this controller (formatter MSFMT, test MSRDT, BIOS driver), dated 1981-82 |
| **[measured]** | measured on this controller: flux captures of what it writes (5 ns resolution), port reads and writes, test runs |
| **[inferred]** | a conclusion drawn from the above; may be wrong |

The controller studied here sits in an MCP 80/100 (S-100, Z80 at 6 MHz, CP/M
2.2) with a MiniScribe 4020: 480 cylinders, 4 heads, 3600 rpm.

## I/O ports

Eight consecutive ports; the block is set by the DIP switch on the interface
board. The vendor's standard block is 70h to 77h **[manual]**; in the MCP
80/100 it is 60h to 67h **[measured]**.

| Port | Write | Read |
|---|---|---|
| BASE+0 | drive commands | drive status |
| BASE+1 | extended drive commands | (any read clears the index latch) |
| BASE+2 | seek count, low 8 bits | |
| BASE+3 | seek count, bit 8 | |
| BASE+4 | controller commands | controller status |
| BASE+5 | buffer address | |
| BASE+6 | data out | data in |
| BASE+7 | | |

BASE+0 to BASE+3 are on the interface board (see
[interface_board.md](interface_board.md) for their bits); BASE+4 to BASE+6
are on the data board, which receives two address bits and two strobes over
the inter-board ribbon. **[manual]**, and the vendor drawings.

### BASE+4, write: controller commands **[manual]**

| Bit | Name | |
|---|---|---|
| 0 | BANK1 | selects microcode bank 1 (by convention the write routines); 0 = bank 0 (read routines) |
| 1 | DATA BUFFER ENABLE | BASE+5 and BASE+6 address the 256-byte data buffer |
| 2 | COMPARE BUFFER ENABLE | BASE+6 writes the compare buffer (the header to look for) |
| 3 | START | starts microcode execution at the address last written to BASE+5 |
| 4-7 | not used | |

With bits 1 and 2 clear, BASE+5 and BASE+6 address the selected microcode
bank: that is how the microcode is loaded and read back. **[software]**

### BASE+4, read: controller status **[manual]**

| Bit | Name | |
|---|---|---|
| 0 | DONE | operation finished; can interrupt |
| 1 | BUSY | operation in progress. BUSY together with DONE = sector not found |
| 2 | COMPARE ERROR | header does not match the compare buffer |
| 3 | CRC ERROR | check error in the data field; with "not found", in one or more headers |
| 4 | DELAYED INDEX | index, delayed to coincide with the first sector pulse; reset by any write to BASE+4 |
| 5 | SECTOR | a sector pulse was seen; reset by any write to BASE+4 |
| 6 | SEEK END | a seek or restore finished; can interrupt |
| 7 | not used | reads 0 (the buffer input is grounded on the vendor drawing) |

The vendor software tests the status with the mask 0Eh. Values as its test
program prints them: 21h or 31h good, 33h sector not found, 29h or 39h check
error. **[software]**, **[measured]**

### A read, step by step **[software]**, **[measured]**

The microcode must have been loaded once after power-up (boot ROM, BIOS and
test programs all carry the same tables). Then, for each sector:

| # | Port | Value | |
|---|---|---|---|
| 1 | BASE+4 | 04h | compare buffer enable, bank 0 |
| 2 | BASE+5 | EAh | compare buffer address |
| 3-6 | BASE+6 | cyl low, cyl high, head, sector | the header to find |
| 7 | BASE+4 | 00h | bank 0 |
| 8 | BASE+5 | D7h | start address of the read routine |
| 9 | BASE+4 | 08h | START |

Wait for DONE, test the status, then fetch the sector from the data buffer
(BASE+4 with DATA BUFFER ENABLE, an address to BASE+5, 256 reads of BASE+6;
this last sequence is from the manual's register description, the vendor
code for it was not checked line by line). A write is the same with the
compare buffer selected by 05h at address E6h, bank 1, start address D3h, the
data put in the buffer first. Seeks are separate (interface board). The
header compare includes both cylinder bytes, so a read on the wrong cylinder
ends as "not found"; the seek-verify routine (bank 0, address 08h) checks the
cylinder alone.

Things the manual does not say, all **[measured]**:

- **The compare buffer is write-only.** It reads back FFh.
- **The CPU must leave time between writes to the controller.** A byte written
  too soon after the previous write is stored wrong when its value changes.
  Setting up a read with writes 11 to 24 T-states apart (6 MHz Z80: 1.8 to
  4 us) failed for about 95 % of sectors; about 90 T-states between writes was
  reliable, and so is the monitor ROM's own loop with 38 T-states. A sweep
  with all writes evenly spaced read clean from 18 to 78 T-states, so the
  limit is not simply a minimum gap, and it was not pinned down (see
  [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md)). Period software is far slower than
  any of this; a modern fast loop is not.
- **A running sequence cannot be stopped by software.** Writing BASE+4 does
  not stop it; only the bus reset does. A routine that never reaches its end
  word keeps running, and may be writing.
- **Microcode RAM that nobody loads holds power-up garbage.** The standard
  tables fill only part of each bank. Starting at an address they do
  not cover, or running a routine whose other bank was altered, executed words
  with the write-gate bit and overwrote a whole track. Start only what the
  vendor software starts, exactly as it does.
- With an S-100 extender under either board the controller turned read
  commands into sector-long writes. Work on it in its slot.

## Microcode

The sequencer is a writable control store: two banks of one-byte words,
loaded by the host. One word is executed per byte time (1.6 us at 5 Mbit/s).
**[manual]**, **[measured]** The addresses run from 00h to FFh, but the data
board's wiring (traced 2026-12-04) ignores address bit 7 when it fetches
microcode: **each bank holds 128 words, and 80h to FFh are the same words as
00h to 7Fh.** The read routine at D7h therefore really starts at word 57h and
runs on, through the wrap, into 00h to 20h. The data buffer is a separate
256-byte area of the same RAM. See [data_board.md](data_board.md), memory map.
**[inferred]** from the wiring

### Word format **[inferred]** from the tables and the captures, confirmed by the wiring

The data board's wiring (traced 2026-12-04) gives the same assignment:
bit 7 resets the fetch flag (repeat), bit 6 goes to E4's first flip-flop,
bits 5 and 4 to the read and write gate flip-flops, bits 3 to 1 to the
function decoder's selects C, B, A and bit 0 to its enable. See
[data_board.md](data_board.md), "The word register".

| Bit | Meaning |
|---|---|
| 7 | repeat this word over a whole buffer (256 data bytes in a read or write; the formatter writes a 4-byte header with the same word by starting the buffer at FCh, so the repeat appears to end when the buffer address wraps) |
| 6 | 1 = continue. The end word is 0Fh |
| 5 | READ GATE (ribbon line RG/) |
| 4 | WRITE GATE (ribbon line WG/, which is the drive's write gate) |
| 3-0 | function, see below |

| Low nibble | With read gate | With write gate | With neither |
|---|---|---|---|
| 0 | 60h: let bytes pass (skip) | 50h: write zeros (sync, pad) | 40h: idle for one byte time |
| 1 | | 51h: write the gray mark | 41h: wait for the SECTOR pulse |
| 3 | 63h: wait for the field mark | | |
| 5 | 65h: compare a byte with the compare buffer | 55h: used in the formatter's track loops, meaning not worked out | |
| 7 | 67h: check byte | | |
| 9 | | 59h: used in the formatter's track loops, meaning not worked out | 49h: test (after the header check, before going on to the data field) |
| B | | 5Bh: write the field mark | |
| D | 6Dh: read sync | DDh: write data bytes, 5Dh: write check bytes | |
| F | | | 0Fh: end of operation |

Two properties that matter:

- **The sequencer is pipelined.** The word being executed is the one fetched
  from the previous address: the compare buffer address given to the
  controller is the address of the first compare word plus one (EAh for the
  read routine, E6h for the write routine, 1Bh for seek verify).
  **[inferred]** from the tables.
- **No word of the read routines has bit 4.** A write gate during a read
  cannot come from the microcode's content. **[software]**

### The standard routines **[software]**

Words in execution order; "x12" = twelve identical words.

**Read, bank 0 from D7h** (runs through FFh and wraps to 00h):

| Words | |
|---|---|
| 40, 41, 40 x3 | wait for the SECTOR pulse of the next slot |
| 6D x12 | read gate on, sync |
| 63 | wait for the header mark |
| 65 x4 | compare cylinder low, cylinder high, head, sector |
| 67 x2 | the header's two check bytes |
| 49 | test the result |
| 40 x2 | read gate off across the splice |
| 6D x12 | read gate on, sync |
| 63 | wait for the data mark |
| E7 | 256 data bytes into the buffer |
| 67 | check |
| 0F x7 | end |

**Seek verify, bank 0 from 08h:** the same header sequence but with
65 x2, 60 x2, 67 x2: only the two cylinder bytes are compared, head and
sector are skipped, then 0F.

**Write, bank 1 from D3h:** the same header sequence up to the test word,
then 40, 50 x17 (write gate on, zeros), 5B (mark), DD (256 bytes from the
buffer), 5D (check), 50 (pad), 0F.

**The formatter's routines:** clean track (bank 0: 50 x59, D0, 55 x5, 59,
50); gray marks (bank 1: 50 x5, D0, **51 x3**, 50 x44, 55 x4,
59, 50); format one header (bank 1 from E4h: wait for SECTOR, 50 x17, 5B, DD
with the four header bytes at buffer addresses FCh to FFh, 5D, 50, 0F).

Three 51h words are 24 bit cells, exactly the length of the gray mark on the
disk, so 51h is "write the gray mark". **[inferred]** On the ribbon this is
probably what the line WFSCT/ is for: it comes from the data board's function
decoder, and on the interface board it is combined with WG/ into a signal
that switches the write data over to the gray-mark generator. Not verified;
see [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md).

## Disk format

All of this section is **[measured]** from flux captures of the controller's
own writes unless tagged otherwise. One bit cell is 200 ns (5 Mbit/s MFM); a
half-cell is 100 ns.

### Track layout

- **Hard sectoring by written marks.** A *gray mark* is eight consecutive flux
  intervals of 600 ns (24 bit cells with a transition every third cell). MFM
  never leaves more than 400 ns between transitions, so the interface board
  can find the marks with a retriggerable one-shot set to 500 ns.
- 33 marks per revolution: the first starts 439 us after the index, then one
  every 504.14 us (2521 bit cells). A slot is 24 cells of mark and 2497 cells
  for the sector. The 33rd mark ends 95 us before the next index.
- **Slot 32's data field straddles the index** (written from 54 us before the
  index to 392 us after it).
- 32 slots hold sectors 0 to 31 of 256 bytes; the 33rd is a spare.

### One slot

| Part | Content |
|---|---|
| gray mark | 8 intervals of 600 ns |
| header sync | zeros (17 bytes written; the read routine asks for 12) |
| header mark | data bits 1111 |
| ID | 4 bytes: cylinder low, cylinder high (bit 0 = cylinder bit 8), head, sector |
| header check | 2 bytes |
| splice | the write gate turns on here for a data write |
| data sync | zeros |
| data mark | data bits 1111 |
| data | 256 bytes |
| data check | 2 bytes |
| pad | a few zero cells, then the gate turns off |

- Bytes are serialised **least significant bit first**.
- A header takes about 40 us to write, a data field 443 us.
- WRITE GATE rises 550 to 750 ns before the first written transition and
  drops about 60 ns after the last. Data bursts start in two families one bit
  apart.
- **Write precompensation is always on**: 20 ns (data intervals cluster at
  180 and 420 ns instead of 200 and 400). The "inhibit precompensation" bit of
  BASE+1 changes nothing on the cable.
- The write data line carries one 50 to 60 ns pulse per flux transition.

### Check bytes: a 16-bit XOR, not a CRC

The hardware agrees (traced 2026-12-04): the check register is a 16-stage
shift register (G5 + H5 on the data board) whose input is the data XOR its
own output, and the F0h is the field mark, which enters the register as its
starting value. See [data_board.md](data_board.md), "G5 + H5".

- check byte 0 = XOR of the even-numbered bytes of the field;
- check byte 1 = F0h XOR the odd-numbered bytes.

For a data field the bytes are 0 to 255; for a header, the four ID bytes (ID
00 00 00 ss gives check 00, F0h XOR ss). Verified on 19,582 captured data
fields, among them seven with a stray single-bit error where only the matching
check bit differed (a CRC would have changed many bits). On the data board the
check is a 16-bit recirculating shift register, visible on the scope at F2
pin 4. The status bit is nevertheless called CRC ERROR. Such a check cannot
see two errors in the same bit position of bytes of the same parity.

### What the formatter does **[software]**, **[measured]**

1. *Clean track*: zeros from the raw index to the next raw index plus some
   overlap (17.16 ms measured).
2. *Gray marks*: the gray-mark routine is started about 7 us after the raw
   index (20 us measured) and runs until the next one; the program then counts
   SECTOR pulses between two index pulses and insists on exactly 33, with up
   to 10 retries.
3. *Headers*: one per slot, in physical order from the index.
4. *Verify*, then 16 passes of a worst-case data pattern, each read twice. A
   slot with any error is *spared*: its header is rewritten as FF FF FF FF and
   the spare slot receives the bad sector's header. Reads find sectors by
   header compare, so a spared sector reads transparently. More than one bad
   slot in a track is reported as a "multiple sector error".

**Interleave.** For a 4 MHz CPU the formatter uses a skew of 10: logical
sector n goes to table position (n x 10) mod 32, taking the next free
position on a collision. Slot 0 (the first after the index) is the spare,
logical number 32; slots 1 to 32 hold sectors
0, 16, 13, 29, 10, 26, 7, 23, 4, 20, 1, 17, 14, 30, 11, 27, 8, 24, 5, 21, 2,
18, 15, 31, 12, 28, 9, 25, 6, 22, 3, 19.

**Drive handling.** Restore = seek 511 outward, poll TRACK 00, write a seek
count of 0 (which stops the stepping), wait for SEEK END. Seeks are buffered.
BASE+0 = 02h (enable interface) must be set for index and sector to reach the
data board.

### What the controller writes wrong

Two faults of this particular controller show in its writes; both are data
board faults and are described in [troubleshooting.md](troubleshooting.md):

- in 5 to 8 % of data-field writes the last bit of the second check byte is
  written as 0 and the pad starts one cell early;
- a 1.6 us WRITE GATE pulse just after a header mark, also during reads,
  writing a few zero bits into the ID bytes.

![The end of a complete data field and of one with the last bit lost](images/field_end_complete_vs_short.png)

## BLIPTEST

A Z80 program written for the fault hunt (loaded through the MCP's monitor
ROM). It repeats one kind of read operation until a key is pressed and counts
how the operations end. It only ever starts the standard read routine, with
the monitor's own tables loaded, so any write gate seen while it runs is a
fault.

| Key | Operation |
|---|---|
| `V` | verify: read every sector of the track in turn through the monitor's read routine, fetch the buffer twice, compare with a reference copy |
| `W` | the same, with the nine set-up writes generated at an adjustable spacing |
| `G`, `S`, `N` | plain reads in turn; one sector over and over; a sector that does not exist (the controller then checks every header for two turns) |
| `A`, `T` | sweep the spacing of the set-up writes from 18 to 78 T-states; shorten one write-to-write gap at a time |
| `+`, `-`, `<`, `>` | change the spacing (18 to 142 T-states) |
| `0`-`3` | head |

Counters: `ok`; `bad` (status good, data not the reference: in practice
another sector's data); `xf` (two fetches of one buffer differ); `nf` (not
found); `err` (check or compare error); `tmo` (no DONE within about 2 s:
reset the machine, the sequence cannot be stopped otherwise); `mc` (the
microcode read back after an operation no longer equals the table).

Its source, assembler and simulator test are not in this folder yet; see
[README.md](README.md).
