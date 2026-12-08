# MFM (ST-506) target for the EBAZ4205 ESDI emulator

Notes for adding an ST-506/MFM target to the FPGA ESDI emulator (EBAZ4205
boards), with the MCP 80/100 as its test bench. Written 2026-10-12; the
status below is from 2026-10-16, with an update of 2026-12-07 after it.
The emulator itself (gateware, firmware, tools) lives in its own project,
not published yet.

## Status (2026-10-16): working

**The MCP boots the 1982 system from the emulator** (MCPMON `L`): "62K
MSIOS (16 Meg)", `DIR` lists A:'s whole directory, dBASE II and PIP run,
and writes persist on the emulator's SD card across a restart. The way
there, 13 to 16 October:

- **Capture first:** the board as a ready drive that records every write
  transition (200 MHz timestamps), with MSFMT formatting one track
  against it. That gave the gray marks and the slot timing.
- **Record and replay:** one revolution held as 100 ns half-cells, written
  from the controller's own bursts and played back while the gate is off.
  MSFMT then formats and verifies a track, and MSRDT (XCOMP's random
  read/write test, from the MCP's disk) runs thousands of passes.
- **The format, fully:** header and data fields, the 16-bit XOR check
  bytes, interleave and sparing ([README.md](README.md#track-format)).
- **The controller's faults,** with the controller as the only variable:
  a drifted gray-mark timer (fixed), a lost last check bit and
  start-of-operation write-gate blips (both open, on the data board)
  ([xcomp_troubleshooting.md](xcomp_troubleshooting.md)). The emulator works
  around both: its firmware restores a lost last bit when the XOR says
  that's the only difference, and it undoes any write burst shorter than
  6.4 µs.
- **The whole disk:** all 1920 tracks synthesised from the image in the
  XCOMP's exact format (geometry from a track the controller formatted,
  each slot's ID, data and XOR check bytes from the image; every sector
  decodes back equal), held in DDR; a cylinder (four heads) at a time in
  block RAM, swapped in about 20 ms on a seek; changed tracks written back
  to the card. That track store is built from the private image, so it
  stays private too.

Cabling: the board's rev A interface works as is. Pin 10 of the XCOMP's
20-pin data connector measured open, so the READ CLOCK driver that can't
be tri-stated is simply held at 1 (its pin 11 leg then sits at 0 V on the
ground line). No board change.

Still to do: host mode (the next board revision drives a real drive, no
XCOMP) for the raw read of the MiniScribe's damaged sectors.

## Update (2026-12-07)

From 25 November to 7 December the emulator was the test instrument for
the controller's two open faults
([../xcomp/troubleshooting.md](../xcomp/troubleshooting.md)). What that
added on the emulator's side:

- **A read-only track store** (`readonly=1` in its configuration): writes
  stay in memory and a power cycle restores the disk. On 28 November it
  saved the test track from a 0.53 s write gate.
- **A flux capture of every write**: each write-data edge with a 5 ns
  timestamp, to a file on the card, on a path that doesn't go through the
  track recorder.
- **Both controller faults are gone** (a dead capacitor at the data
  board's regulator, replaced 2026-12-06), so the two workarounds above,
  the last-bit repair and the undoing of short bursts, no longer have
  anything to do: no lost bit in 12,375 writes, no write gate in 248,000
  reads.
- **A recorder bug found and fixed.** With the controller repaired,
  MSRDT2 still had 0.3 % hard read errors. The flux capture showed every
  burst from the controller to be a good field: the recorder had stored
  some of them wrong. In about one write in 43 the XCOMP's write clock
  slides 55–60 ns late in the first bit cells of the sync field. The
  recorder's phase tracker then sat in the last 5 ns of its 100 ns window,
  where its correction was lost to a later assignment in the same clocked
  block; one more step of drift put a transition in the next window, a
  300 ns interval in the middle of the sync, which reads as a mark in the
  wrong place. One line. After it: **31,935 MSRDT2 passes with every
  counter at zero**, all 31,936 captured bursts clean, 758 of them with
  the slide.

The notes below are the original plan, kept as written.

## Why
The MCP 80/100's hard disk is a MiniScribe 4020 (ST-506/MFM, 1983) on an
XCOMP ST/S controller. It has been fully imaged (read twice; 377 + 211
files extracted, all complete), and goes on the shelf. An MFM target for
the emulator would let the MCP run its 1982 installation from the image,
and the same board in reader mode is the flux-level reader needed for the
sectors the controller can't find (damaged ID fields, mostly on A:'s
directory tracks).
Firmware-only is the goal. Controller and drive notes: [README.md](README.md);
the imager and test programs: [../tools/hdimage/](../tools/hdimage/README.md).

## The drive the controller expects
- 480 cylinders × 4 heads × 32 sectors × 256 bytes (8K per track, 15,360K).
- Buffered seeks: STEP pulses with DIRECTION, the drive steps and raises
  SEEK COMPLETE; the controller sends a 9-bit step count. Position limit
  525 (the firmware's shipping zone; beyond it the real drive recalibrates).
- Status lines the controller reads (port 60h): READY, WRITE FAULT,
  TRACK 00, SEEKING/, DRIVE SELECTED/ (low = selected), INDEX (latched),
  SEEK END. The real drive only asserts READY after spin-up + recalibrate;
  its LED is lit when selected. Radial/daisy-chain jumpering: with the
  jumper open, status lines are only driven while selected.
- 3600 rpm: index every 16.667 ms. The XCOMP finds sectors by timing from
  the index (its status has DELAYED INDEX and SECTOR bits), so index
  placement and sector spacing matter, not only the bits.
- Sector ID as the controller matches it: 4 bytes = cylinder low,
  cylinder high (bit 0), head, sector (0–31). Cyl 0 head 0 sector 0 is
  the boot sector, ID 00 00 00 00. Every track on the real drive also
  answers to an ID with sector number 32 (20h): the spare that slips a
  defect (the two factory defects, C342 H0 at 2536 bytes from index and
  C345 H0 at 6941, are on tracks that read 32 good sectors). A raw track
  read will show where it sits.
- Not yet known (needs one raw track from the real drive, or MSFMT.ASM /
  DFORMAT.ASM from the extracted files, which are the formatter sources):
  sync bytes, address marks, ID/data CRC polynomials, gap lengths,
  interleave, and how the spare is placed. *(All known now: MSFMT.ASM and
  a format capture, see [README.md](README.md#track-format). DFORMAT is
  the floppy formatter.)*

## Cabling: the pinout is on our side
- 20-pin data cable: ST-506 pins 13/14 = MFM WRITE DATA (controller →
  drive), 17/18 = MFM READ DATA (drive → controller), 1 = DRIVE SELECTED.
  ESDI uses the same pairs for NRZ write data (13/14) and NRZ read data
  (17/18): the board's existing receiver and driver are on the right lines.
- The ESDI outputs on pins 2, 3 (sector/AM found, command complete) and
  the clock pairs 7/8 and 10/11 land on ST-506 GROUND pins. In MFM mode
  those drivers must be tri-stated. If their enables are under PL control
  it is firmware-only; if they are hardwired enabled, one enable pin lifted
  or an adapter cable. That is the only hardware question.
- 34-pin control cable: lines up well between ESDI and ST-506 (select,
  step, direction, head select, write gate; READY, TRACK 0, INDEX, SEEK
  COMPLETE, WRITE FAULT back). The MFM target is a dumb-drive state
  machine on the same pins, no serial command channel.
- MFM at 5 Mbit/s: 10 MHz cell clock; a sampling PLL at 40–50 MHz in the
  PL is comfortable. Read path: MFM encoder from the image. Write path
  (needed for the formatter and for writes): MFM decoder with its own PLL.

## Test bench already written ([tools/hdimage](../tools/hdimage/README.md), on the MCP, over serial)
- `P`: ID layout check (two reads that set every address bit).
- `T 1`: index period per revolution, 20 µs resolution, READY drops.
- `T 2`–`T 5`: one-cylinder walk, full stroke, random, butterfly; every
  seek timed to SEEK END and verified by reading a header at the target.
- `I`: image a cylinder range to the PC by XMODEM; compare with the real
  image (`hdmerge.py` reports sectors that differ).
- [`rom/mcpmon/xcomp.py`](../rom/mcpmon/xcomp.py): a timed software model of the controller + drive
  used by the simulator tests — a second reference for what the controller
  expects (seek timing, index latch, status bits, dummy first read, etc.).
- Finish line: the MCP boots the 1982 system ("62K MSIOS (16 Meg) / CP/M
  Vers 2.2 / 28-Oct-82") from the emulator with MCPMON's `L`.

## Order of work
1. Schematic check: driver enables on 20-pin pins 2, 3, 7/8, 10/11.
   *(Done: pin 10 open on the XCOMP, no change needed.)*
2. Reader mode first: capture raw tracks from the real drive (cold) →
   the exact bit-level format, the sector-32 question, and the 44 sectors.
   *(Changed: the format came from capturing the controller's writes
   instead. The real drive waits for host mode, since the XCOMP's
   write-gate blips ruled out reading it through the controller; they
   were fixed on 2026-12-06.)*
3. Emulator mode: play the image back in that format; run P, T, I against
   it; then boot the MCP from it. *(Done 2026-10-16.)*
