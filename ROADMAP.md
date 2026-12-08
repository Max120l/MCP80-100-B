# Roadmap

## Plan

- [x] Reform the PSU filter caps
- [x] Check unloaded rail voltages
- [x] Dump the boot ROM (4 reads, identical) and disassemble it
- [x] Load-test the PSU (+8 V and ±16 V passed)
- [ ] Measure capacitance and ESR of the reformed caps
- [ ] Reinstall the 12,000 µF cap and check the floppy supply
- [ ] Check the outputs of the TO-3 regulator board next to the floppy
- [x] First power-up: drives unplugged, CPU + memory card only, monitor
      prompt at 9600 baud
- [x] Quick RAM check with `F` and `D` (0000–EFFF, patterns 55/AA/00, spot
      checks clean)
- [x] Stage 1: MCPMON 2.0 replacement monitor (port I/O, RAM test, Intel
      HEX load/dump, hard disk sector read), emulator-tested
- [x] Run MCPMON on the machine (2732 with doubled image; original 2716 kept)
- [x] Intermittent address faults found and fixed: socket contacts (DeoxIT,
      chips reseated). ADDRTEST loop rock solid
- [ ] Confirm with `T:0000:EFFF` and a long ADDRTEST loop run
- [x] Hard disk controller: sockets cleaned, installed, bench-checked with no
      drive (buffer, sequencer RAM, status port all OK)
- [ ] Same socket treatment for the remaining cards before installing them
- [x] MiniScribe firmware image: found on bitsavers (40216-12, board
      3000708-01, same as ours), checked
- [x] Burned to a new chip for U20: the drive recalibrates and answers
      select (LED on) on the bench
- [x] First boot of the original system from the MiniScribe (MCPMON `L`)
- [x] Read-only image of the MiniScribe before anything writes to it
- [x] Read cylinder 0 with `R` (OK, and `L` boots the original CP/M)
- [x] Find the compare-buffer byte order: cylinder low, cylinder high,
      head, sector (HDIMAGE's probe on the real drive, 2026-10-12)
- [ ] Document the original BIOS from its own source (MSIOS1.ASM, in
      disk/original-system/). The formatter (MSFMT.ASM) is done: track
      format, sparing and interleave in disk/README.md
- [x] Stage 2: hard disk imager loaded over serial: tools/hdimage (reads
      every sector through the original controller with retries, sends the
      image by XMODEM-1K on port B to Tera Term; no PC-side script needed).
      Simulator-tested against a timed controller + drive model
- [x] Full HDIMAGE runs (2026-10-12): the whole drive read twice. The two
      runs merged leave 177 unreadable sectors (8 in A:'s directory, 11 in
      allocated blocks, the rest free space); 390 files on A: and 211 on
      B:, six with an unreadable sector in them (figures of 2026-12-07,
      disk/README.md)
- [ ] The image: settle the 32 sectors that read "good" in both runs but
      differently (a wrong sector answered in one of them), and look for
      wrong-sector reads the two runs share
- [ ] Optional: the drive on a bench supply with a scope on INDEX and
      +12 V while reading, to pin down the READY dropouts (LED 0111). Not
      through the XCOMP before its supply rails have been checked on the
      scope (its write-gate blips are fixed since 2026-12-06)
- [x] MFM (ST-506) target for the EBAZ4205 ESDI emulator: the track format
      from the controller's own writes, then the whole disk synthesised
      from the image. **The MCP boots and runs the 1982 system from it**
      (2026-10-16) ([disk/emulator-target.md](disk/emulator-target.md))
- [ ] Raw read of the MiniScribe's damaged directory sectors: the
      emulator's next board revision in host mode, no XCOMP
- [x] XCOMP gray-mark timer G4 drifted (~560 ns): re-centred to 500 ns,
      read errors and misplaced writes gone (2026-10-16)
- [x] XCOMP data board: the 1.6 µs write-gate blips (just after a header
      mark, during reads). Found 2026-12-06: the input capacitor of the
      board's 7805 was dead and the regulator oscillated at 1.36 MHz; a
      runt on the register clock half-loaded the function register.
      Capacitor replaced, both boards recapped: 248,000 reads without an
      event ([xcomp/troubleshooting.md](xcomp/troubleshooting.md))
- [x] XCOMP data board: the lost last check bit (5–8 % of data writes):
      gone with the same repair, 0 in 12,375 writes (2026-12-07)
- [x] XCOMP data board traced: every pin on a net or known unconnected
      (2026-12-05); netlist and KiCad schematic in
      [xcomp/data_board/](xcomp/data_board/README.md)
- [x] MSRDT2 (the vendor's write/read test) against the emulator: 31,935
      passes, every counter zero (2026-12-07), after a recorder bug in the
      emulator was found with a flux capture and fixed
- [ ] XCOMP: both boards' 5 V rails on the scope with the new capacitors,
      and the gray-mark timer's pulse measured again. Then decide whether
      the MiniScribe goes back on it
- [ ] XCOMP: where the write clock's 55–60 ns slide comes from (about one
      write in 43, in the first bit cells of the sync; harmless on a drive)
- [ ] BLIPTEST, the controller exerciser of the fault hunt, into tools/
- [ ] Watch for the write clock at 3/4 rate (seen once): scope 2XCLK/XCLK
      if it recurs
- [x] Serial port B working: null modem to the PC, now 19200 baud. VT52 is
      the console on port A
- [ ] MCPMON 2.1: Intel HEX load from port B, so programs can be sent from
      the PC while the VT52 is the console
- [ ] Stage 3: CP/M 2.2 with a BIOS that uses disk images on the PC over the
      second serial port; later the original BIOS / drives
- [x] Extract the files: `tools/hdimage/hdextract.py` (cpmtools can't
      describe the two logical drives' layout directly). Corrected
      2026-12-07: the disk's extent mask is 0, not the usual 1, and a
      directory entry that was read twice is used once
- [x] The extracted system files (MS*, MCPBOOT/MCPBIOS, DFORMAT, FORMAT,
      the DOCs) into this repository: disk/original-system/. (CRCKLIST.CRC
      only lists data files, none of these). MSVER.ASM completed
      2026-12-07 from the copy on A:; it assembles to the MSVER.HEX on the
      disk
- [x] The vendor's hard disk boot in the simulator: MCPMON `L`, XCOMP's
      MSBOOT and MSIOS1 (ROM switch on port 09h, the BIOS's sector write
      and seek verify in the controller model; rom/mcpmon/test_msios.py).
      The hard disk image boots and runs there (2026-12-07)
- [x] Floppy controller: FD1793 registers echo, commands accepted
- [x] 8" drive: selects (no select port needed), steps, finds track 0 after
      cleaning the ribbon connector
- [x] FDTEST written and simulator-tested (live status + rpm, read, format)
- [x] 8" drive identified (Shugart SA850); seized spindle-clamp bearing freed
- [x] Disk speed: spindle 360 rpm (video); FDTEST now calibrates its timing
- [x] Drive READY at 361 rpm, CPU clock measured at 6000 kHz
- [x] Read path works: TRS-80 Model 12 disk, track 0 (FM) read 26/26
- [x] Bench test with a Greaseweazle: the SA850 writes and reads back
      byte-for-byte on outer, middle and inner tracks
- [x] MCP writing works (FDTEST `T` on a clean single-density track). Old
      double-density data underneath defeats the overwrite: erase old disks
      first
- [ ] Optional: does isolating pin 10 (full write current) let the MCP
      overwrite old double-density tracks without erasing?
- [x] CP/M 2.2 on 8" single-sided single density: BIOS (cpm/bios.asm), boot
      sector for the ROM's `B` command, image built with cpmtools, boots in
      the simulator from MCPMON and the original ROM
- [x] First real CP/M boot from the SA850 (MCPMON `B`, 2026-10-11)
- [x] CP/M on the real machine: DIR, STAT, SAVE (writing), PIP with verify,
      FDTEST.COM and its return to CP/M all work
- [x] XM: XMODEM file transfer on port B (cpm/xm.asm), console stays on
      port A; tested in the simulator against a timed 8251 and a scripted
      Tera Term-like PC end
- [x] XM: MCP to PC works on the real machine
- [x] XM: PC to MCP on the real machine (Vezza and a 108K story file)
- [x] Planetfall with Vezza from the 8" disk, on the VT52 (VEZZA52.COM)
- [ ] Side 1 of the SA850: test with a double-sided disk (side select works;
      a single-sided disk shows nothing on side 1)
- [ ] Pin 10 (SA850 write current switch) is held low by the card: isolate it
      (tape over the finger or pull jumper IW) so outer tracks get full current
- [ ] Image any 8" disks

## Open questions

- The CPU runs at 6 MHz (measured). What is the 4.000 MHz crystal for?

- What exactly does reading port 0Ah do? (Probably turns off the ROM copy at
  0000h.)
- Which cards are in the cage? The floppy controller is at F8h; is there a
  second one at 78h, or does the ROM just support both addresses?
- How does the floppy card select drives and density? The ROM never writes
  a select port and drive 1 answers anyway; probably a latch that resets to
  drive 1, or a hard-wired select.
- Is the scratch RAM below F400h really the 2114s on the CPU card? If so, the
  monitor should run with only the CPU card installed.
- Does the memory card have bank-select logic (the chips and header at the
  top)? Was the "128K" in the CP/M list a two-card configuration?
- Answered: the microcode word format of the XCOMP controller, worked out
  from the routines and confirmed by the word register's wiring
  ([xcomp/format_and_programming.md](xcomp/format_and_programming.md)).
  Each bank holds 128 words and 80h–FFh are the same words as 00h–7Fh, so
  table A, loaded at D7h, starts at word 57h and runs through the wrap.
- Answered: why the MiniScribe image had few data check errors when the
  controller lost a last bit in 5–8 % of writes on the emulator. The fault
  went away with the regulator capacitor, so it was most likely as young as
  that capacitor's failure.
- More XCOMP questions, small and large:
  [xcomp/OPEN_QUESTIONS.md](xcomp/OPEN_QUESTIONS.md).
- What triggers the MiniScribe's READY dropouts while reading, when the
  spindle is steady at idle and the seek tests run clean?
- What is the board with three TO-3 transistors next to the floppy?
