# XCOMP ST/S hard disk controller: notes, fault hunt and a schematic in progress

The XCOMP ST/S is an S-100 controller of 1980-82 for ST-506 class (MFM)
hard disks: "a custom designed microprogrammable controller which consists of
two S-100 bus printed circuit boards", with a writable control store that the
host loads at every start. This folder documents one such controller, found
in an MCP 80/100 (Z80, CP/M 2.2) with a MiniScribe 4020, and the hunt for its
faults from October to December 2026.

Why it may be useful to someone else: the vendor's schematic covers only one
of the two boards. The other, the data board with the sequencer on it, is
drawn as an empty box, and its logic had to be traced on the board. That
tracing is under way here, with every connection marked by how it is known.

## The two boards

| Board | Marking | What is on it | Vendor schematic |
|---|---|---|---|
| **XS data board** | XCOMP 001785-1 | S-100 data buffers, the microcoded bit-serial sequencer (two 128-word microcode banks, 256-byte data buffer, compare buffer, check register), interrupt drivers. About 40 TTL chips, two static RAMs of 4096 x 1 and 256 x 1 | bus buffers only; the rest is a box "DFM-360 DISK CONTROLLER" |
| **STS interface board** | XCOMP "SA1000/ST506 INTERFACE" 001790-04 | port decode for both boards, drive control and status, seek step generator, crystal oscillator, write precompensation, gray-mark (sector) detector, data separator, line driver and receiver | complete (drawing 001790 rev 3) |

The boards sit in two S-100 slots and are joined by a short 26-pin ribbon.
The interface board has the two drive cables.

![The data board](images/board_xs_data_001785-1.jpg)

Vendor documents (not copied here): the "ST/S Users Manual" rev A1 and the
schematic are on s100computers.com under Hardware Manuals, XComp ("HDC
Manual" and "HDC Schematic"). In the schematic PDF, pages 1 and 2 are the two
halves of the data board drawing and pages 3 and 4 the two halves of the
interface board drawing.

## What is in this folder

| File | Content |
|---|---|
| [data_board.md](data_board.md) | the data board: chip map, connectors, what is understood of the sequencer, the clock and enable paths, discrete parts, the factory rework, errors in the vendor drawing |
| [interface_board.md](interface_board.md) | the interface board: connectors, registers, clocks, gray-mark detector and how to adjust it, separator, write path, write gate |
| [format_and_programming.md](format_and_programming.md) | I/O ports and status bits, how an operation is run, the microcode word format and the standard routines, the track format and check bytes as measured |
| [troubleshooting.md](troubleshooting.md) | the fault hunt in order, with dates, numbers, incidents and the wrong turns |
| [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md) | contradictions between sources, statements that rest on inference, what has not been measured |
| [data_board/](data_board/README.md) | the netlist of the data board as traced so far (`netlist.yaml`), a checker that prints the pins still to trace, and a KiCad 9 schematic generated from the netlist, with PDF and SVG exports |
| [images/](images/README.md) | board photographs, probe-point pictures, scope pictures, plots, excerpts of the vendor drawing |
| `data/` | one saved scope waveform (gray-mark timer before adjustment) |

Start with [troubleshooting.md](troubleshooting.md) for the story, or with
[data_board.md](data_board.md) and the
[schematic PDF](data_board/xcomp_data_board_schematic.pdf) for the hardware.

## State on 2026-11-30, with updates of 2026-12-03 to 2026-12-07

The controller came with three faults.

1. **Gray-mark timer drifted** (interface board, one-shot G4: 560 ns instead
   of 500 ns). First read attempts failed 4 to 10 % of the time, writes landed
   in wrong sectors. **Fixed** by re-centring its trimmer.
2. **The last bit of a data field's check bytes is lost** in 5 to 8 % of
   writes (data board). It depended on the phase between two clocks at the
   start of a write. **Gone since the supply repair of 2026-12-06**: not once
   in 12,375 writes the day after. The same test showed a different residue,
   0.3 % of writes leaving a sector with a check error; a flux capture the
   same day showed that every one of those writes was good and that the
   emulator had stored them wrong. With the emulator corrected: 31,935
   write/read passes without an error (see troubleshooting.md).
3. **WRITE GATE pulses for 1.6 us just after a header mark during reads**, and
   about as often a read returns another sector's data with good status;
   rarely the gate stays on for a sector or for half a second (data board).
   **Fixed 2026-12-06.** The input capacitor of the data board's 7805
   regulator was dead and the regulator oscillated at 1.36 MHz, with the
   +5 V rail swinging between about 4.25 and 6.0 V. Whenever the release of
   a wait fell on one phase of that ripple, a runt pulse on the register
   clock half-loaded the function register. For a week this was taken for a
   race in the logic and treated with a capacitor on the bit clock, which
   hid it. With a new regulator capacitor and nothing else: 248,000 reads
   without an event.

**Fault 3 destroys data on a real drive**: each pulse overwrites header bits
under the head, and the drive that came with this controller has lost the
headers of its most-read tracks. If you have one of these controllers, look at
its supply rails with a scope and at its write gate during pure reads before
trusting it with a disk ([troubleshooting.md](troubleshooting.md), last
section). Both boards of this one had a failed electrolytic at the regulator.

The data board schematic on 30 November: 40 chips placed, 53 signal nets, 171
pins on a traced net (69 of them by meter, 8 by photograph only, 90 from the
vendor drawing, 4 inferred), 94 supply pins assumed from the packages, 409
pins not traced.

**Update 2026-12-03.** Four sessions of systematic beeping brought it to 131
nets and 415 pins on a traced net (324 by meter), with **162 pins not traced
yet**. The function decoder, the ENABLE gate with all four of its terms, the
mark detector, the DONE flip-flop, the two header error flags, the
conditional jump, the address latch, the counter chain and most of the two
RAMs' wiring are now known; the first four are drawn with real wires
(sheets 2 and 3 of the schematic); the rest are symbols with net labels on the
pins that are known. The wiring cleared the clock source of suspicion and
narrowed fault 3 to one question, not yet answered: which of the ENABLE gate's
four terms comes back for half a bit after a wait is released
([troubleshooting.md](troubleshooting.md), entry of 2026-12-02).

**Update 2026-12-05.** **Every pin of the data board is accounted for**:
163 nets, 54 pins swept with nothing on them, no pin left untraced. The
straps to +5 V and ground and the ground pins of the ribbon P2 are checked by
meter; the chips' own supply pins are taken from their packages. No interrupt jumper is fitted on this board.
The discrete parts have our names R1 to R8, CX1, CX2, shown on
[images/data_board_resistors.jpg](images/data_board_resistors.jpg). The command register, the memory map of the big
RAM (a 256-byte data buffer and two microcode banks of 128 words each), the
word shift register, the write data gate and the check register (a 16-bit
shift register that is also the mark detector) and the RAM write control
are traced. The word register's wiring confirms the
microcode word format that had been worked out from the routines alone.

**Update 2026-12-06.** A digital scope triggered on the fault itself showed
the chain of fault 3 link by link, and then a 1.36 MHz sine wave on every
signal whose phase lined up with the fault in every capture. It was the data
board's regulator oscillating on a dead input capacitor. The capacitor that
had been added on the bit clock is gone from the board, the netlist and the
schematic. The interface board's regulator output capacitor was bad as well
(129 ohm of series resistance) and that board has been recapped. Story and
numbers: [troubleshooting.md](troubleshooting.md), entry of 5 and 6 December.

## How this was measured

The drive was replaced by an FPGA-based ST-506 drive emulator built for the
purpose: it records what the controller writes at 100 ns resolution, replays
it, keeps a flux capture of every write burst, and undoes write bursts
shorter than 6.4 us. Everything said here about what the controller writes
comes from those captures; everything about the inside of the data board from
a continuity meter, a 4-channel 100 MS/s scope and photographs. The emulator
is a separate project and is described here only where a measurement needs it.

## Not in this folder (yet)

- BLIPTEST, the Z80 exerciser used throughout (source, a small assembler and
  a simulator test): still kept with the emulator project.
- The flux captures, console logs and scope videos behind the numbers.
- The vendor PDFs (linked above).
- The disk's contents, which are not ours to publish.

## Elsewhere in this repository

- [../disk/README.md](../disk/README.md): the MiniScribe 4020, the register
  map from the manual, the microcode tables as the boot ROM loads them, and
  what this controller's fault did to the disk.
- [../disk/original-system/](../disk/original-system/README.md): the vendor's
  programs as found on the disk (the formatter MSFMT, the test MSRDT, the
  BIOS driver).
- [../disk/emulator-target.md](../disk/emulator-target.md): the drive
  emulator used as the test instrument.
- [../disk/xcomp_troubleshooting.md](../disk/xcomp_troubleshooting.md): the
  first write-up, state of 16 October 2026, kept as published. This folder
  supersedes it.
- [../hardware/](../hardware/README.md): the rest of the machine.
