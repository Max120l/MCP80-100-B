# XCOMP ST/S: the fault hunt, 2026-10-12 to 2026-12-07

This is the history of troubleshooting one XCOMP ST/S hard disk controller
(XS data board 001785-1 and STS interface board 001790-04) in an MCP 80/100,
an S-100 Z80 machine running CP/M 2.2 from a MiniScribe 4020 (480 cylinders,
4 heads, 32 sectors of 256 bytes, 3600 rpm). It is written for someone who
knows TTL and S-100 but has not seen this controller. Reference material is
in the sibling files: [data_board.md](data_board.md),
[interface_board.md](interface_board.md),
[format_and_programming.md](format_and_programming.md); things still unknown
are in [OPEN_QUESTIONS.md](OPEN_QUESTIONS.md).

Wrong turns are kept in, each in a block that starts with **Wrong turn**, with
what corrected it and when. They cost days here and should not cost the next
person the same.

Units used throughout: one bit is 200 ns (5 Mbit/s MFM), a half-cell is
100 ns, a microcode word lasts one byte (1.6 us), a sector slot is 504 us
(33 slots per revolution).

## Summary

The controller had three faults. Status on 2026-12-07:

| | Fault | Board | Status |
|---|---|---|---|
| 1 | The gray-mark (sector) timer G4 had drifted from 500 ns to about 560 ns: first read attempts failed (4 % cold, 7 to 10 % warm) and writes landed in wrong sector slots | interface | **Fixed** 2026-10-16 by re-centring its trimmer |
| 2 | In 5 to 8 % of data-field writes the last bit of the second check byte is written as 0; the sector then reads with a check error until it is rewritten | data | **Gone** since the supply repair of 2026-12-06: not once in 12,375 writes on 2026-12-07 (600 to 1000 expected at the old rate). Nothing was done for it specifically. A different residue showed in the same test, 0.3 % of writes leaving a sector that reads with a check error: that one was the emulator's own (see 2026-12-07) |
| 3 | WRITE GATE comes on for one microcode word (1.6 us) just after a header mark **during reads**, and about as often the controller accepts a wrong header and returns another sector's data with good status. Occasionally the gate stays on for a whole sector slot or for half a second | data | **Fixed** 2026-12-06: 248,000 reads without an event since, 189,933 of them in one run. The capacitor at the input of the data board's 7805 regulator was dead and the regulator oscillated at 1.36 MHz: the +5 V rail swung between about 4.25 and 6.0 V. The fault happened whenever the release of a wait fell on one phase of that ripple. The capacitor that had been added on the bit clock treated the symptom and is not needed |

Fault 3 is the dangerous one: on a real drive every blip overwrites a few
bits of a sector header under the head, and the long gates erase a sector or
a track. The MiniScribe that came with this machine has 14 sectors whose
headers cannot be found, all on the directory tracks, which are the tracks
read most often. **The real drive stayed disconnected from this controller
through all of this.** The fix of fault 3 has since held for 248,000 reads.
The write errors found on 2026-12-07 turned out to be the emulator's own;
with that corrected the write test ran 31,935 passes clean.

The lesson of the whole hunt is in the last section of fault 3: seven weeks
went into the logic of a controller whose supply had never been looked at
with a scope.

## How the tests were made

The MiniScribe was replaced by an FPGA-based ST-506 drive emulator built for
this purpose. What matters about it here:

- **It records what the controller writes and replays it.** One track (later
  the whole disk) is held as MFM half-cells of 100 ns. While WRITE GATE is on,
  the controller's write transitions are stored at the position the "disk"
  has at that moment; otherwise the stored cells are played back on the read
  data pair with ideal timing. A recorded track is therefore bit-exact and
  its read margins are perfect, which makes the controller's own margins
  visible.
- **It keeps a flux capture of every write burst**, timestamped to 5 ns, with
  WRITE GATE edges, index, step and head-select events. All statements below
  about what the controller writes, and when its gate goes on and off, come
  from these captures.
- **It undoes short write bursts.** Any burst shorter than 6.4 us is put
  back as it was, like a drive with a slow write turn-on. Blips are counted
  ("gates" seen, "undone") but do not damage the emulated disk. Longer gates
  do.
- From 2026-11-25 it can run **read-only**: writes are kept in memory only,
  and a power cycle of the emulator restores the disk. All risky work was
  done that way, and it paid for itself several times.

Software on the MCP side:

- **MSFMT**, the vendor's formatter, and **MSRDT**, the vendor's random
  write/read/verify test, both assembled from the sources on the system disk.
  MSRDT writes a sector whose first four bytes are a stamp (cylinder low,
  cylinder high, head, sector) followed by a worst-case pattern, reads it
  back with up to ten tries, and counts soft errors (first try failed), hard
  errors (all tries failed) and "data errors" (status good, wrong stamp).
  **MSRDT2** is MSRDT with a zero fill instead of the worst-case pattern.
  Runs were pinned to cylinder 0 head 0 and compared a few thousand passes at
  a time.
- **BLIPTEST**, a Z80 program written for this hunt (described in
  [format_and_programming.md](format_and_programming.md)). It only ever
  starts the read microcode that the boot ROM and CP/M use, so any WRITE GATE
  seen while it runs is a fault. Its verify mode `V` reads the sectors of a
  track in turn, fetches the buffer twice and compares with a reference copy. Counters:

  | Counter | Meaning |
  |---|---|
  | `ok` | status good |
  | `bad` | status good but the data differs from the reference. In practice a complete, valid, *different* sector |
  | `xf` | the two fetches of the same buffer differ (a fault between the controller's buffer and the CPU). Always 0 |
  | `nf` | sector not found |
  | `err` | check or compare error |
  | `tmo` | no DONE within about 2 s |
  | `mc` | operations after which the microcode read back from the controller no longer equalled the table that was loaded |
  | gates, blips | counted by the emulator, not by BLIPTEST: WRITE GATE assertions, and those shorter than 6.4 us |

Controller status as MSRDT prints it (`Cst`, port BASE+4): 21 or 31 = good,
33 = sector not found, 29 or 39 = check error.

**Emulator bugs that looked like controller faults (13 to 15 October).** The
first days' numbers mix real controller faults with faults of the brand-new
emulator: its first phase tracker followed the controller's 20 ns write
precompensation and slipped a half-cell in about one write in 16; its
recorder could lose the very last half-cell of a burst when the gate dropped
close to it; playback skipped four half-cells just after the index; and
writes that crossed the index were stored one cell late about half the time.
The last two made "sector 13", whose data field straddles the index, fail in
every run until 15 October. Each was found by comparing the flux capture of a
write with what was stored and replayed, and fixed. MSRDT figures from before
2026-10-15 document the investigation, not the controller. Things ruled out
on the way: the adapter's line terminators and edge contacts, the read pulse
width (50, 100, 150 ns), and the data pattern.

![MSRDT error rates on the emulator, run by run](images/msrdt_runs.png)

## Fault 1: the gray-mark timer G4 (fixed 2026-10-16)

**Symptom.** With bit-exact tracks replayed by the emulator, about 4 % of
first read attempts failed in the morning and 7 to 10 % in the afternoon
(MSRDT soft read errors: 3.2 to 4.3 % in every run up to the morning of
15 October, then 7.0, 9.6 and 8.0 % in three runs that afternoon), and 0.6 to 2.9 % of
writes landed in a random wrong slot (the stamp was always the sector MSRDT
meant to write). An A/B test with the older emulator build gave the same
9.5 % in the afternoon (5976 passes), which cleared the emulator and left
temperature. The same machine had read its real disk worse warm than cold
when the disk was first imaged.

**Circuit.** The format is hard-sectored by marks the formatter writes: eight
flux intervals of 600 ns, illegal in MFM, whose longest interval is 400 ns.
On the interface board each read pulse retriggers G4, a 74LS123 one-shot with
a 10 k trimmer, designed for about 500 ns on an ST-506 (the drawing notes
"575 nsec SA / 500 nsec ST"). It can only time out inside a mark; a counter
turns the timeouts into the SECTOR pulse. The whole sector timing rests on a
window of plus or minus 100 ns. Details and the adjustment procedure are in
[interface_board.md](interface_board.md).

**Measurement (scope, 2026-10-16).** G4 pin 5 sits high during data and dips
low once per 600 ns gap inside a mark. Dip width is about 600 + 30 (trigger
delay) minus the timeout T. The dips measured 60 to 90 ns, so T was 550 to
560 ns, 40 to 50 ns from missing marks altogether.

![Scope: G4 pin 9 (top) and pin 5 (bottom) at the start of a gray mark, before adjustment. The date on the scope screen is wrong, its clock was never set](images/scope_g4_before_adjustment.jpg)

![G4 pin 5 from the saved waveform, before adjustment](images/g4_pin5_before_plot.png)

**Fix.** Trimmer turned (position marked first) until the dips were 130 ns,
T about 500 ns. Cleaning the trimmers and returning them to their marks, the
evening before, had changed nothing (1054 passes, soft read 9.6 % against
9.5 %): it was drift, not contact resistance.

**Result (MSRDT2 on the emulator).**

| Run | Passes | Soft read | Hard read | Data errors | Soft write |
|---|---|---|---|---|---|
| before, afternoon of 15 Oct | 5976 | 9.5 % | 1.4 % (a) | 2.6 % | 1.6 % |
| after re-centring | 880 | 0.2 % | (a) | 0 | 0 |
| after, with the emulator's index fix and lost-bit repair | 4878 | 0.7 % | 1 read | 4 reads | 0 |

(a) nearly all "sector 13", the emulator's index bug, fixed in the last run.

A missed mark loses the controller's place on the track, which explains both
the failed first reads and the writes in wrong slots.

## Fault 2: the last check bit is lost (gone with the supply repair)

**Symptom.** A data field ends with two check bytes and a short pad of zeros.
In 5 to 8 % of data-field writes the controller writes bit 7 of the second
check byte, the very last data bit of the field, as 0, and starts the pad one
cell early. In flux intervals the field ends "1 [200 ns] 1 [300 ns] pad"
instead of "1 [200] 1 [200] 1 [300] pad". Everything else in the field is
right. The sector then reads with a check error (most of the time) until it
is rewritten, so at any moment a few sectors of a track are "persistently"
bad and the set changes with every write.

![The end of a complete data field and of one with the last bit lost](images/field_end_complete_vs_short.png)

**How it was found (13 to 14 October).** MSRDT on a frozen track (recording
off) failed on the same few sectors over and over. Decoding the stored track
showed second check bytes of 78, 7D, 62, 6F where F8, FD, E2, EF belonged.

> **Wrong turn (13 to 14 October).** For three days this was hunted as an
> emulator fault. One real recorder bug with the same signature existed and
> was fixed, the symptom stayed, and the recorder was then instrumented down
> to the raw input samples. **Corrected 2026-10-14:** for one and the same
> write, the recorder's pin samples and the independent flux capture agreed to
> the cycle. The pulse for that bit never left the controller.

**Rate.** Counted in the captures by the pad structure, it is the same on
every day and with every emulator build: 26 of 528, 10 of 165, 6 of 113,
11 of 164, 12 of 146 data-field writes.

**What it does not depend on.** The fill pattern (zeros 222 of 3380 = 6.6 %;
worst-case pattern 5.2, 5.8, 4.5, 5.8 % in four runs), the sector, the slot,
the emulator's sampling grid. No clear effect of temperature.

**What it does depend on.** The delay from WRITE GATE rising to the first
written transition, measured on 33,875 data-field writes:

| Gate on to first bit | Writes | Last bit lost |
|---|---|---|
| 540 to 545 ns | 2310 | 0.04 % (1 write) |
| 550 to 560 ns | 3332 | 1.9 % |
| 565 to 585 ns | 4342 | 7.4 % |
| 735 to 745 ns | 22,859 | 6.1 % |

![Lost-bit rate against the gate-on to first-bit delay](images/lost_bit_vs_gate_lead.png)

The gate and the first data bit come from two different clocks on the data
board, so this delay is their phase at the start of the write, and the last
bit is lost on a race between them. (Data bursts come in two start-time
families one bit apart; the two groups in the plot are probably those
families.)

**Workaround.** The check bytes turned out to be a plain 16-bit XOR (see
[format_and_programming.md](format_and_programming.md)), so the emulator
recomputes them after every write and restores the bit when it is the only
difference. MSRDT2 hard read errors went from 250 in 3371 passes to 56 in
3142, 55 of those being the emulator's index bug.

**Open.** Why the original disk shows few data check errors when one write
in fifteen should have produced one. Either the race appeared recently, or
something in the real drive's timing avoided it. Nothing on the data board
has been measured for this fault, and the notes record no lost-bit count
since the capacitor of fault 3 was fitted, although that capacitor delays the
very clock the serialiser runs on.

**2026-12-07: gone.** With the regulator capacitors of both boards replaced
(see the end of fault 3) and nothing else changed, MSRDT2 ran 12,374 passes
on cylinder 0 head 0. The emulator checked 12,259 of the 12,375 write bursts
and found the last bit lost in **none**; at 5 to 8 % it would have been 600
to 1000. So the "race between two clocks" was the same 1.36 MHz supply
ripple as fault 3, or the interface board's bad capacitor; no write test was
made between the two repairs, so which of the two cannot be said. It also
answers the open question above: the original disk has few check errors
because the fault is as young as the capacitor's failure.

## Fault 3: WRITE GATE blips and wrong-sector reads

### 2026-10-13: first seen

The second format run on the emulator left five headers destroyed. The
capture showed why: besides its real writes the controller asserted WRITE
GATE for 1.6 us with two flux transitions, and one of these had landed 38 us
into a slot, on its header. The emulator got its undo buffer that day.

![Timing of one blip from a flux capture](images/gate_blip_timing.png)

> **Wrong turn (13 to 16 October).** The blips were first described as
> "start-of-operation" glitches, because some sit a few microseconds after
> the index at the start of a format pass. **Corrected 2026-10-16:** they are
> tied to header marks, and any header an operation passes can produce one.

**Side observation, once.** After a blip at the eleventh gray mark of a
format pass, the controller wrote at exactly 3/4 rate (3.75 Mbit/s, 800 ns
mark intervals) until the MCP was power-cycled; resets did not cure it. Never
seen again. Exactly 3/4 points at a divider in a wrong state: suspects are
the 74LS161 clock divider on the interface board or its two-gate crystal
oscillator. Not investigated.

### 2026-10-16: blips happen on reads

With the whole disk on the emulator, a CP/M boot and one DIR, no writes at
all, produced five blips, all while reading the directory tracks. That is how
a drive's most-read headers die.

**Blip timing in the captures.** 86 blips from four captures, every one
inside a header. Gate-on comes at a fixed point of the first ID byte: 7.6
half-cells after the ID bytes start in the captures of 14 October and 6.2 in
the one of 13 October, with a spread of 0.1 half-cell (10 ns). Length 1.570
to 1.585 us, one microcode word. The gate writes zero bits (transitions 7, 9,
11, 13, 15 half-cells after gate-on). A rarer variant starts one bit earlier.
So the blip is locked to the header mark: it is the word that follows the
"wait for the mark" word, the one word whose start is set by the read data
and not by the word clock.

**The microcode cannot do it.** Each microcode word is one byte; bit 4 is
WRITE GATE and bit 5 READ GATE. In the tables that the boot ROM, the BIOS and
MSRDT load, bit 4 is set only in the write words (50h, 5Bh, DDh, 5Dh) and in
no word of the read routine. A gate during a read is therefore a hardware
fault, not a wrong table.

> **Wrong turn (2026-10-16).** Hypothesis: when the mark ends the wait, the
> pipeline register loads a word shifted by one bit, which moves the READ
> GATE bit (5) into the WRITE GATE position (4), every header word having
> RG set. **Corrected 2026-11-27:** the register is clocked *twice*, the
> second time one bit after the first, and catches the next word when only
> one bit of it has been shifted in. The word is garbage, not a fixed shift:
> the decoded function line H4 pin 15 is low for the whole blip in about a
> third of the events and only twitches in the rest.

> **Wrong turn (2026-10-16, evening).** From the interface drawing it was
> read that the drive's WRITE GATE needs WG/ (P2-13, data board E4 pin 11)
> *and* WFSCT/ (P2-9, H4 pin 15) low, and from a first scope look, with E4
> pin 11 apparently low for 2.7 to 3.9 ms per operation and no visible clock
> on pin 9 at 500 us/div, that E4 is an operation-level register and the blip
> must be made on WFSCT/. The next session's probing was planned around H3
> and H4 for nothing.
> **Corrected 2026-11-27** by re-reading the drawing and by the scope: the
> drive's gate is the inverted WG/ gated only by the interface enable;
> WFSCT/ and WG/ together gate the write *data*. E4 pin 11 by itself is the
> drive's write gate and E4 is the sequencer's per-word register (its clock
> pulses are 100 to 140 ns wide every 1.6 us and cannot be seen at
> 500 us/div). The millisecond-long lows of that first look were never
> explained; see OPEN_QUESTIONS.md.

**BLIPTEST, first results.** About one blip per 1700 headers, the same
whether the operations were scans for a sector that does not exist (about 55
headers each) or ordinary reads (about 14): any header can blip, not only the
first after START. In the captures of 13 and 14 October, before G4 was
re-centred, it had been about one in 250.

**Incident: a test overwrote the boot track.** The first BLIPTEST also
started the BIOS's seek-verify routine (start address 08h) with microcode
bank 1 filled with a harmless end word. On the real controller it never
reported DONE, and the scope showed the write gate on for long stretches. The
likely cause: the sequencer ran past the routine into microcode RAM that
nobody loads, which holds power-up garbage, and executed words with the
WRITE GATE bit. Writing the mode register does not stop a running sequence;
only the machine's reset does. On the emulator all of cylinder 0 head 0 was
rewritten (0 of 33 sectors readable) and had to be restored from a copy.
**Lessons: never start microcode that the boot ROM or BIOS do not run as it
is, and treat "never DONE" as "may be writing".** Later BLIPTEST versions
start only the read routine.

**Side observation: the controller needs time between CPU writes.** BLIPTEST
versions 2 to 5 set up a read with port writes 11 to 24 T-states apart
(6 MHz Z80) and got "not found" for about 95 % of reads of every sector but
0. With about 90 T-states between writes 2839 of 2856 first tries were good;
the monitor's own routine, which leaves 38 T-states, read 6640 of 6640. A
byte written too soon after the previous one is stored wrong when its value
changes (sector 0's compare bytes are all zero, so it always read). The
exact limit was not pinned down: a later sweep with all nine writes evenly
spaced read clean at every gap from 18 to 78 T-states (2048 reads, 3 stray
errors), and single gaps of 15 T-states were clean too; the 11 T-state gap
of the failing versions was never tested alone. On 2026-11-25 the margin
looked worse (171 not-founds in 4855 reads at 18 T-states against 5 in 5710
at 142). The 1981 software is slower than any of this.

### 2026-11-25: the extender, and wrong-sector reads

After a month's pause the plan was to scope the data board on an S-100
extender.

**Incident: the extender turns reads into writes.** With the *interface*
board on the extender, a plain boot (reads only) failed every time and the
emulator recorded 62 write bursts of about 0.4 ms each, sector length, none
of them short enough to be undone, on cylinder 0 head 0. The interface board
does the port decode for both boards, and one wrong data bit in the mode
register selects the write microcode. With the *data* board on the extender
instead (bus through the extender, strobes through a ribbon about five times
the original length), read-back of the microcode was scrambled, `mc` counted
on every operation, a 108 us gate followed each read and time-outs held the
gate on for 0.54 s. **This controller cannot be worked on from an extender.**
All later scope work was done with the board in its slot and clip leads on
the chips.

**Temperature.** One cold boot produced 82 blips; a boot after about 30
minutes of running, 4. (In October a boot plus DIR had given about 5.)

**Wrong-sector reads.** BLIPTEST's verify mode, new that day, showed that
"status good" had been hiding a second symptom. Cylinder 0 head 0, `xf` = 0
in every run:

| Ribbon | Run | Reads | `bad` | `nf` | `err` |
|---|---|---|---|---|---|
| long | V | 5803 | 287 (4.9 %) | 203 | |
| original | V | 5396 | 77 (1.4 %) | 0 | |
| original | V | 6104 | 94 (1.5 %) | 0 | |
| original | W, writes 142 T-states apart | 5710 | 21 (0.4 %) | 5 | 50 |
| original | W, writes 18 T-states apart | 4855 | 24 (0.5 %) | 171 | 89 |

A bad read returns a complete, valid sector that is not the one asked for
(252 to 254 of 256 bytes differ). The pairs asked/got show no bit relation
(0D got 08, 14 got 0A, 00 got 03, 0F, 0B or 13) and the rate does not depend
on the CPU's write spacing. So the sector number is not stored wrong: the
controller accepts a header it should have rejected, at roughly the blip
rate. From here on the working theory was one sequencer fault just after the
header mark, giving the blip, the wrong-sector read and October's misplaced
writes. With the long ribbon the emulator also saw 829 blips (218 with the
original) and one real 0.54 ms write.

### 2026-11-27: the blip on the scope

Data board in its slot, clip leads on, BLIPTEST `V` running. Baseline with
leads on E4 pin 11 and H4 pin 15 only: 3200 reads, 88 bad, 946 blips, about
five per second.

**Four channels, 1 us/div, 50 MS/s single shot:** E4 pin 11 (WG/), E4 pin 9
(register clock), E4 pin 12 (D input of the WG flip-flop), F5 pin 4 (the
clock from the data separator).

- Normal running: the register clock is high with a low pulse of 100 to
  140 ns every 1.6 us; pin 12 toggles at the bit rate (it is a shift-register
  tap, sampled once per word); F5 pin 4 is a steady 5 MHz.
- At a blip: no register clock, and pin 12 static low, for at least 4.6 us
  before it: the sequencer is stopped in the wait for the mark. Then **two
  clock pulses about 200 ns apart**, then pulses every 1.6 us counted from the
  second. Pin 12 starts toggling at the first pulse and happens to be high at
  the second, which sets WG; the next regular clock clears it. One word of
  write gate, as in the captures.

**The probes change the fault.** With the three extra leads on, the rate fell
from about five blips per second to 24 in 570 s. Leads were then removed one
at a time:

| Leads on, besides E4-11 | Reads | Blips | `bad` |
|---|---|---|---|
| H4-15 only | 3200 | 946 | 88 |
| E4-9, E4-12, F5-4 | 17,007 | 24 (3 of them 0.54 ms long) | 12 |
| E4-9, E4-12 | 4341 | 2 | 1 |
| E4-12 only | 3334 | 309 | 117 |

A 10x probe (about 13 pF and a clip lead) on the register clock suppresses
both the blips and the wrong-sector reads about a hundredfold. One fault,
then, and on that clock line.

> **Wrong turn (2026-11-27, afternoon).** With all three leads on, F5 pin 4
> was named the prime suspect: the separator clock arrives over the ribbon
> beside the read data, and the ribbon's length had changed the error rate.
> **Corrected the same evening** by the table above: with the lead on F5-4
> removed the fault stayed suppressed. A lead on F5-4 disturbs nothing.

**Warning: a suppressed fault is not a harmless one.** Three of the 24 gates
in the second row lasted 0.54 ms, one sector slot: the garbage word held WG
on until the sequencer's next restart. Each destroyed a header and a data
field in the emulator's memory copy.

**The register clock gate, traced with a meter (board out).** E4 pin 9 = H3
pin 9 = B4 pin 3, the output of an OR gate (74LS32): B4 pin 2 is the bit
clock, B4 pin 1 is A4 pin 6, a 4-input NAND (74LS20). So the register clock
is low while the bit clock is low and all four NAND inputs are high. The
inputs: A4-1 = F5-10 (a flip-flop output); A4-2 = F4-6 (probably "last bit of
the word"); A4-4 = BUSY, static during an operation; A4-5 = pin 7, the count
enable, of the three 74LS161 address counters, low during a wait. The net
list is in [data_board.md](data_board.md).

**More leads, same evening:**

| Leads on, besides E4-11 | Reads | Blips | `bad` | `nf` |
|---|---|---|---|---|
| A4-5, A4-1, B4-2 | 9067 | 0 | 0 | 19 |
| A4-5, A4-1 | 2435 | 355 | 228 (9.4 %) | 0 |

**A 10x probe on B4 pin 2, the bit clock net, removes the fault completely.**
13 pF can only move that clock by a nanosecond or two. The two racing signals
therefore have a fixed phase relation and a margin of that size: a marginal
setup or hold, not an asynchronous event. A lead on the enable (A4-5) makes
things worse (9.4 % bad against 3.5 % with a lead on E4-12 only). The 19
not-founds were all in the first 64 reads of the run, as were 9 in a later
run: a start-of-run effect, not a price of the probe.

### 2026-11-28: the enable, the clock and the read data at a blip

All captures with leads on E4-11 (trigger), A4-5 (the enable) and F5-4 (the
separator clock, called DCLK on the vendor drawing), plus one more.

**First look (250 ns/div, equivalent-time sampling).** The clock has a 200 ns
period, about 105 ns high. WG/ falls 28 ns after a clock falling edge: the
board's bit clock is DCLK inverted and a little late, so the counters count
just after DCLK falls and the register clock's low pulse is DCLK's high half.
The enable is low during the wait, rises one to two bits before WG/ falls, and
in most frames **dips low again for about 40 to 50 ns, coming back within a
few nanoseconds of the next DCLK falling edge, that is, right at the
counters' clock edge.** Triggering on the enable's own rising edge instead,
which catches ordinary releases, the enable rises once and stays high: no dip
and no gate. The dip belongs to the blip.

**Two kinds of blip** became clear later in the day. Kind (a), most events:
the enable rises, drops again half a bit later, returns at the next bit, and
the garbage word is clocked one bit after that. Kind (b): one rise only, and
the garbage word is clocked one bit after it. Why (b) loads garbage is not
understood. Kind (a) one bit earlier is probably October's "rarer variant".

**Incident: a track wiped (in memory).** At the end of a run of 18,020 reads
with leads on the enable and the clock (740 bad, 2192 gates), one gate lasted
0.534 s: 32 revolutions of writing on cylinder 0 head 0. Every read was "not
found" afterwards. It is the same length as the gates seen on the extender at
time-outs: the garbage word leaves WG on until the controller gives up by
itself. The store was read-only and a power cycle of the emulator restored
the track. On a real drive this erases a track.

**Discrete parts examined.** Two green axial capacitors on the board looked
like timing parts. The 470 pF between D3 and D4 was traced by meter to a
decoded microcode function line (H4 pin 7 to D4 pin 5 and F2 pin 13): it
slows that line and has nothing to do with the clock. The other sits at G3,
a 74LS132, with a 220 ohm resistor (218 measured).

> **Wrong turn (2026-11-28).** G3's gates 1 to 3 form a loop with that RC in
> it, and were taken for a gated RC oscillator: the board's own burst clock
> for moving a byte between the CPU and the bit-serial RAM. A pulse of it
> leaking into the bit clock during a read would have been the extra clock,
> and its eight periods per byte would have explained the CPU write-spacing
> limit. **Corrected the same day on the scope:** before a blip G3 pin 11
> carries the gated disk clock and pin 6 is flat; exactly when WG/ falls the
> two swap, and pin 6 gives one 65 ns pulse per bit, locked to DCLK. The loop
> is a pulse shaper for write-mode clocking, and the swap is a *consequence*
> of the WG bit being set. Both guesses are dead; the write-spacing limit has
> no explanation yet.

> **Wrong turn (2026-11-28, evening).** The vendor drawing puts the read data
> (P2-17) on F2 pin 4, so that pin was scoped as "RDATA", and what it showed
> made no sense as read data: nothing before the release, then four-bit peaks
> 16 bits apart, the enable rising 2.5 us *before* the first peak. **Corrected
> the same night:** a single-shot capture of one header showed 1111 at bits 0
> to 3 and 16 to 19 and a byte with a 1111 high nibble at 28 to 35. That is
> the 16-bit recirculating check register seen at its serial output (preset
> F0h in one byte, turning over every 16 bits). The meter then found ribbon
> pin 17 on F2 pin **5**. The drawing is wrong by one pin.

**The read data at a blip (F2 pin 5).** The line is active low: idle high, a
1 is low. The header mark is one clean low pulse of 800 to 830 ns (four bits)
whose falling edge comes about 26 ns after a DCLK falling edge. No glitch and
no short or extra bit at any blip, in three videos. The interface board
delivers a good mark; the fault is on the data board.

**Normal release against blip release.**

> **Wrong turn (2026-11-28, late).** A first reference capture of normal
> releases at 2 us/div (40 ns per sample) put the enable's rise at 0.44 to
> 0.48 us after the start of the mark, against 0.55 to 0.60 us at blips, as
> if a normal release came half a bit *earlier*. **Corrected the same night**
> with a 500 ns/div, 100 MS/s single-shot capture read against the clock
> edges on the fourth channel: the difference was the tilt of the phone
> pictures of the screen (worth 30 ns between two traces) and the coarse
> sampling. Capturing a normal release at all took several tries: the scope
> re-arms inside the long wait for SECTOR and mostly catches that release
> instead. What worked: trigger on the enable *falling* (the entry into the
> mark wait), with the release about 9 us later.

Read against the clock, with the tilt corrected (the mark on the read data
runs from one DCLK rising edge to the fourth after it):

| | Enable (A4-5) |
|---|---|
| normal release, 2 frames | rises 35 to 50 ns after the DCLK falling edge 2.5 bits into the mark, stays high |
| blip, kind (b) | rises about 40 ns after that same edge |
| blip, kind (a) | rises 36 ns after it, drops about 70 ns after the next rising edge, back 25 ns after the next falling edge |

**Conclusion of the day.** The mark, the clock and the moment of the release
are the same, to about 10 ns, in a normal header and at a blip. The release
is made about 40 ns after the clock's falling edge by logic clocked from that
edge, and the counters and the register-clock gate are clocked by a slightly
delayed copy of the same edge. The outcome hangs on a margin of a few
nanoseconds; 13 pF on the bit clock restores it and 13 pF on the enable eats
it. When the race is lost the three counters, each sampling a marginal
enable, can disagree, which also corrupts the microcode address: hence wrong
sectors and sector-long gates. A cold board (faster chips) is worse. There is
no sign of a dead chip; the suspects are the parts whose delays set that
margin.

One more thing seen after a blip (one photo, 5 us/div, to be confirmed): the
check register starts turning about 8 us after the release instead of the
normal 2.5 us. The header compare runs about 5.5 us, some 3.5 bytes, late,
against the wrong bits of the header, which would be how a wrong header gets
accepted.

### 2026-11-28, night: a capacitor on the bit clock

Chosen over a hunt for the two drivers: **24 pF ceramic from B4 pin 2 (bit
clock) to B4 pin 7 (ground)**, all scope leads off, BLIPTEST `V`, store
read-only.

| Run | Reads | `bad` | `nf` | Gates | `mc` |
|---|---|---|---|---|---|
| before: no capacitor, lead on the enable | 19,072 | 1491 (7.8 %) | 0 | hundreds | 0 |
| 24 pF, no leads | 62,426 | 0 | 0 | 1 (a normal 1.6 us blip, near read 30,000) | 1 (near read 4096) |

The fault is down by a factor of thousands, which confirms the race, but it
is not zero. And the single `mc` is the first in 29 logged runs and several
hundred thousand reads: one read-back of the microcode returned 60h where 40h
is stored (bit 5 set, in the word at F0h), with the table itself intact.

Working guess, unproven, from one event of each kind: both residual events
are a microcode bit misread on its way out of the RAM, bit 5 in a read-back
and bit 4 (WRITE GATE) in a word being executed. If the delayed bit clock
causes that, the capacitor trades one thin margin for another and the usable
window is narrow.

### 2026-11-30: who drives the two nets

The data board has no published schematic. Its nets were followed on
full-size photos of both sides and confirmed with a continuity meter, board
out. The method and every net are in [data_board.md](data_board.md) and
`data_board/netlist.yaml`. Four wrong turns in one day show why photo
readings need the meter:

> **Wrong turn.** A component-side track that leaves from under B1 (the
> 256-bit RAM), passes under B2 and B3 and ends on B4 pin 5 was read as the
> bit clock. **Corrected by meter:** B4-2 beeps to B2-2 and to no pin of B1.
> Two different tracks meet out of sight under B2.

> **Wrong turn.** No output pin could be found on the bit clock net, and a
> part beside it between B3 and B4 looked like a pull-up, so the driver was
> guessed to be an open-collector gate of C1 (7438), with a rising edge set by
> R times C, "which is what the capacitor trims". **Corrected by meter:** the
> net reaches neither C1 nor that part, which is a bypass capacitor.

> **Wrong turn.** Next candidate from the photo: G4 pin 8 (74S64), whose
> track runs to the pin 8 corner of G5, a known load. **Corrected by meter:**
> G5-8 does not beep to G4-8.

> **Wrong turn.** In the same session the 470 pF between D3 and D4 was
> re-read from the photo as supply decoupling. **Corrected** from the meter
> result of two days earlier: its free lead is H4-7 = D4-5 = F2-13.

**The enable** (photo, then meter): A4 pin 5 beeps to C4 pin 13 and to **D5
pin 8, the output of a 74S64** AND-OR-INVERT gate. It is the only output on
the net: the count enable is the combination of the wait conditions. Three of
D5's inputs (6, 11, 12) are F4 pin 6; the other eight are not traced.

**The bit clock** (meter): the net has twelve inputs, spread from column B to
column H: the three counters' clocks, four flip-flop clocks, two shift
register clocks and three OR-gate inputs. Following the separator clock
instead: ribbon pin 21 goes to F5 pin 4 and to G3 pin 13 only; G3 pin 11 (the
74LS132 gate that pin 13 feeds) goes to F4 pin 9; and **F4 pin 8 (74S11)
beeps to B4 pin 2**.

```
P2-21 DCLK --+-- F5-4   (74LS109; its output F5-6 is high for reads)
             +-- G3-13 --\
       F5-6 --- G3-12 ----NAND (74LS132)-- G3-11 -- F4-9 --\
                             F4-10, F4-11 (not traced) -----AND (74S11)-- F4-8
                                                                           |
        bit clock: B2-2 C2-2 D2-2 D3-4 D3-12 C5-12 F5-12 G5-8 H5-8 B4-2 B4-5 B4-10
```

In a read, the bit clock is DCLK inverted, two gate delays late, on one long
net with twelve loads. The enable is made by logic that this clock itself
drives, then sampled by counters on the same clock: the margin is whatever is
left of a clock period after those delays.

**What this changes.**

- A capacitor anywhere on the bit clock net slows the clock for all twelve
  loads alike. It cannot single out the critical one, and it fits the
  suspicion that the 24 pF trades one margin for another.
- B4 pin 2, the register-clock gate's input, hangs on the net only through a
  solder-side link from B4 pin 5. A resistor in place of that link, with the
  capacitor on pin 2, would delay that gate alone: a test of whether it is
  the critical consumer, and a more selective fix if it is. Not done.
- To look at the bit clock without curing the fault, the scope lead needs an
  isolating resistor of about 1 k soldered at the pin.

### 2026-12-02: the ENABLE gate traced

Before changing the capacitor, the board came out again and the nets round
the clock driver and the ENABLE gate were swept with the meter, one pin at a
time. The full result is in [data_board.md](data_board.md) and on sheets 2
and 3 of the schematic. What it means for this fault:

- **The clock source is clean by construction.** The bit clock is the AND of
  three things: the gated disk clock, the write-mode pulse shaper (flat high
  in a read) and ADR/, the CPU's buffer-address strobe (idle in a read). The
  flip-flop that selects the disk clock (F5, first half) is controlled by one
  bit of the word register E4 and nothing else.

> **Wrong turn (2026-12-02, morning).** From the timing of the dip, two
> things that act in the low half of the bit clock were suspected: that
> clock-select flip-flop, and the OR gate B4 pins 8, 9, 10, whose output has
> the same shape as the dip. **Corrected the same day by the meter:** the
> flip-flop only follows E4, and that gate is merely the clock of shift
> register H2; it does not feed back into ENABLE.

- **ENABLE is the output of D5, a 74S64 with four product terms**, each one a
  reason to stop the counters: wait for the sector pulse; end of operation;
  wait for the field mark; idle or done. The mark wait is released by a
  3-input NAND on the first three stages of a shift register (three 1 bits in
  a row), which puts the release exactly where the scope saw it.

> **Wrong turn (2026-12-02, afternoon).** The fourth term depends on a 74LS74
> at A5 that is not on the bit clock, and for an hour that flip-flop was the
> prime suspect for the dip. **Corrected by the next five sweeps:** it is the
> DONE flip-flop, cleared by the end-of-operation line and clocked by the
> index pulse. A flip-flop that is cleared stays cleared; it cannot blink for
> half a bit.

- **The double register clock is a consequence of the dip** (inferred from the
  wiring, not yet seen on the scope as such). ENABLE is an input of the gate
  that makes the register clock, and the counters' count enable. When it drops
  for half a bit the first register clock pulse is cut short and loads the
  registers in mid-bit, the counters miss the next edge and stay on the last
  bit of the word, and a second pulse follows one bit later.
- **By the wiring, no term should come back in mid-bit** once the mark
  detector has released: every source changes only on a bit clock edge or on
  the register clock. So the dip is a short false pulse on one of the decoded
  function lines, or arrives through a pin not traced yet.
- The decoded "end of operation" line is the one with the 470 pF capacitor: a
  false pulse there halts the counters and sets DONE, and the designer
  filtered it. The other decoded lines have no such filter, and one of them
  (function 1) clears the mark shift register and two flip-flops.

- **The two header error flags hang on an unfiltered decoder line.** COMPARE
  ERROR and the check error are two J-K flip-flops (D3) that stay set once
  set and are cleared only by the decoded function 1 line (H4 pin 15, also
  ribbon pin 9), which has no capacitor. A false low on that line in the
  middle of a header would wipe a compare error, and the controller would
  accept a header that did not match: the wrong-sector read. This is a
  mechanism found in the wiring, **not yet observed**; a scope on H4 pin 15
  during reads would show it.

**The measurement this defines:** at a fault, with the capacitor off, ENABLE
on one channel and, two at a time, the four signals that feed D5's terms:
A4 pin 8, D4 pin 8, D4 pin 6, A2 pin 11. Whichever rises with the dip names
the term, and the chain behind each is now known.

### 2026-12-05 and 06: the scope, a ripple, and a dead capacitor

**5 December.** Suspicious-looking solder joints on the data board were
reflowed, starting with the chips on the fault path: no change (12 % bad
reads on `V`, 5 % errors on `G`). With 47 pF in place of the 24 pF on the bit
clock: 268,000 reads without one fault, and no `mc` event either. So the
capacitor's window was not narrow after all, and at this point 47 pF was a
working fix whose reason was still not understood.

**6 December, capacitor off, a digital scope on the fault.** The scope was
triggered on WRITE GATE (E4 pin 11), which moves only at a fault, and its
record reached 2.5 us back before the trigger. Six captures, two to four
signals each. Leads had to be clip leads with the grounds some way off.
Times below are in ns before WRITE GATE falls.

- There are **two kinds of blip**. In the common one ENABLE comes up at -400
  (the mark is found), dips from -268 to -215, and the registers are loaded
  twice. In the other ENABLE comes up one bit later and there is one load,
  of a word that is already wrong; its cause lies before the record.
- In the common kind the chain could be followed link by link. The register
  clock (B4 pin 3) is low for one bit after the release. **A runt pulse of
  about 8 ns appears on it at H3 pin 9, at -309.** It clocks H3 partly: one
  of the three function-select bits changes, the decoder H4 shows function 1
  (wait for the sector pulse) for 50 ns, the sector-wait term of the ENABLE
  gate D5 comes on, and that is the dip. The dip cuts the register clock
  short, the registers load in mid-bit and again one bit later, and the
  second load brings in a word with the WRITE GATE bit.
- The runt is not on the other input of that OR gate (A4 pin 6 stays low),
  and the bit clock at B4 pin 2, seen through 1 k, falls cleanly.
- About 13 pF at H3 pin 9 (a 10x probe) cures the fault as completely as the
  capacitor on the bit clock does. The same probe through 500 ohm leaves a
  twenty-fifth of it; through 1 k on the bit clock it changes nothing.

> **Wrong turn (2026-11-27 to 2026-12-06).** The fault was taken for a race
> inside the sequencer, a design margin of a few nanoseconds, and treated
> with a capacitor on the bit clock. The capacitor worked, which kept the
> idea alive for a week. **Corrected 6 December** by what follows: the logic
> is sound, and the capacitors only removed a runt that the supply was
> putting there.

**The ripple.** Every signal in every capture carried a steady sine wave of
**736 ns period (1.36 MHz)**: about 1 V peak to peak on signals at a low
level, 0.2 to 0.8 V on signals at a high level. It has no relation to the
200 ns bit clock, so in captures triggered by an unrelated event it should
sit at a random phase. It does not:

![The ripple and its phase at each blip](images/fault3_ripple_phase.png)

In all 37 captures of the common kind of blip the trough of the sine falls
at -309 ns, within a spread of 23 ns: on the runt. A wave that is not locked
to the bit clock can line up with the fault like that only if it helps to
make it. And the window is about 90 ns out of 736, or 12 %: the fraction of
reads that failed. In other words, every time the release of the mark wait
landed on the trough of the ripple, there was a blip.

It was not the drive emulator (the sine stayed with the emulator's power
off) and not the scope leads. On the data board's regulator: **the 7805
output swung between 4.25 and 6.0 V** at the same 736 ns, and a ground pin
moved 1.4 V against the scope's ground clip.

**The cause.** The electrolytic capacitors beside the data board's 7805 were
taken out and measured. The 15 uF 16 V axial at the regulator's input was
dead. With a 15 uF 35 V tantalum in its place, and with no capacitor on the
bit clock and no probe anywhere:

| Run | Reads | Faults |
|---|---|---|
| before, no capacitor on the bit clock (5 and 6 December; the rate depended on where the scope leads sat) | several runs | 1.5 to 12 % `bad` on `V`, 5 % `err` on `G` |
| after the new regulator capacitor: `G` | 5,159 | 0 |
| after: `V` | 10,726 | 0 `bad`, 0 `nf`, 0 `mc`, no write gate at the emulator |
| after, and with the interface board recapped as well (below): `V` | 42,440 | 0 `bad`, 0 `nf`, 0 `mc`, no write gate at the emulator |

A 7805 whose input capacitor has failed, fed through the length of an S-100
backplane, oscillates; this one did so at 1.36 MHz with 1.7 V of swing on a
rail that every chip on the board shares. The logic survived that almost
everywhere. It failed where one clock line is armed for a single bit and a
runt of a few nanoseconds is enough.

**The interface board had the same disease.** Its regulator's output
capacitor, measured out of circuit on an LCR meter at 120 Hz, read 12.0 uF
with **129 ohm of series resistance**. The reactance of 12 uF at 120 Hz is
110 ohm, so this part was more resistor than capacitor; a good 15 uF part
reads 5 to 10 ohm there. Note that its capacitance alone looked acceptable.
The board's electrolytics were replaced the same evening. Its rails were not
looked at with the scope before the change, so what that capacitor was doing
to the board is not known.

What the evening left open (answered the next day, below): a longer run;
fault 2, which had a rate and a character much like this one; and the
gray-mark timer G4, trimmed in October on a board with a bad capacitor. The
second kind of blip was never explained by itself; it has not been seen
since.

### 2026-12-07: the long run, and the write test

**Reads.** BLIPTEST `V`, no capacitor on the bit clock, no probes, both
boards recapped: **189,933 reads, no `bad`, `nf`, `err`, `tmo`, `mc` or `xf`,
no write gate at the emulator.** With the three runs of the evening before
that is 248,000 reads without an event. CP/M then booted from the emulated
disk without a gate.

**Writes.** MSRDT2 (the vendor's write/read test, zero fill) on cylinder 0
head 0, the emulator's store read-only so that the writes stay in its
memory:

| | 2026-12-07, 12,374 passes | best run of October, 4878 passes |
|---|---|---|
| last check bit lost (emulator's count) | **0** of 12,259 writes checked | 5 to 8 % of writes |
| soft write errors | 0 | 0 |
| soft read errors (first try failed) | **0** | 33 (0.7 %) |
| data errors (good status, wrong sector) | 0 | 4 |
| hard read errors (ten tries failed) | **37 (0.30 %)** | 1 |

- Fault 2 is gone (see its section).
- No soft error of any kind in 12,374 passes says the gray-mark timer G4 is
  where it should be after the recap. Its pulse has not been looked at on
  the scope again.
- **New: 37 hard read errors**, all check errors in the data field
  (controller status 79h, once 69h), on 22 different sectors. A read either
  worked at the first try or failed ten times, so the fault is in what was
  written, not in the reading: about one write in 330 leaves a field that
  does not check. It is not the lost last bit. The emulator's own count of
  fields with a wrong check went to 1 or 2 some fourteen times during the
  run and back to 0 when the sector was rewritten. October's runs on the
  single-track firmware, with the lost bit repaired, had one such error in
  4878 passes.

**Whose fault: the emulator's** (same day, flux capture). The test was run
again with the emulator recording every write-data edge to a file (5 ns
resolution, a path that does not go through its track recorder): 3928
passes, 13 hard read errors, the same rate.

- All 3929 write bursts decode from the raw edge times as clean data
  fields: sync, mark, stamp, 256 bytes, both check bytes right.
- Each failed read shows in the capture as a pause of 220 to 240 ms (ten
  tries). The burst written just before each pause carries the sector the
  test then complained about, 13 of 13 and in the same order; those 13
  bursts are clean too. **The controller wrote good fields; the emulator
  stored them wrong.**
- What the 13 have in common: early in the sync field (somewhere in the
  first 25 bit cells) three or four intervals in a row are long, typically
  225, 220 and 210 ns in place of 200: the controller's write clock slides
  55 to 60 ns late and stays there. 91 of the 3929 bursts (2.3 %) have this
  slide; the 13 failures are all among them, none among the 3838 without.
- For a real drive the slide is harmless: it is in the zeros before the
  mark, and the reading controller's data separator locks on after it.
- The emulator's recorder sorts transitions into 100 ns windows and follows
  the controller's clock by one 5 ns step per transition. The slide puts
  the transitions in the last 5 ns of the window, and exactly there a
  coding error cancels the tracker's correction, so it stays stuck at the
  edge. When the controller's clock then drifts one more step against the
  emulator's (it does, about one step per hundred bit cells), a transition
  falls into the next window: one 300 ns interval in the middle of the
  sync, which reads as an address mark in the wrong place. The field is
  then framed wrong and cannot check.
- Confirmed by replaying the captured bursts through the recorder's logic
  in simulation: 7 of the 13 are stored with exactly this slip (at bit cell
  90 to 113 of the sync), the other six stop one 5 ns step short of it; 40
  bursts without a slide are all stored exactly. With the correction
  carried into the next window (one line), none of the 91 slips there.

So this is not a controller fault. What it adds about the controller is the
slide itself: in about one write in 43 the write clock makes a 55 to 60 ns
phase step shortly after WRITE GATE comes on. Where that comes from on the
data board has not been looked at.

**The write test with the emulator corrected** (same afternoon, emulator
build u, again with every write captured):

| | passes | soft write | hard write | soft read | hard read | data | seek |
|---|---|---|---|---|---|---|---|
| before the correction | 3928 | 0 | 0 | 0 | 13 | 0 | 0 |
| after | **31,935** | 0 | 0 | 0 | **0** | 0 | 0 |

All 31,936 captured bursts are clean fields again. 758 of them (2.4 %)
have the write-clock slide, nearly all in the first five bit cells of the
sync, the latest starting at bit cell 25; at the earlier rate about a
hundred of those would have failed to read. The longest pause between two
writes is 36 ms, so not one read needed a second try. This is the first
MSRDT2 run on this controller with a scoreboard of zeros.

## Where it stands, and what is next

- Fault 1 fixed. Fault 3 fixed on 2026-12-06 by replacing the dead input
  capacitor of the data board's 7805: 248,000 reads without an event. The
  capacitor added on the bit clock on 28 November has been removed. The
  interface board's electrolytics have been replaced too.
- Fault 2 gone with the same repair: 0 lost bits in 12,375 writes.
- The 0.3 % of writes that left a sector with a check error on 2026-12-07
  are the emulator's (its recorder, see above), not the controller's: all
  3929 captured write bursts are good. With the recorder corrected the same
  day the test ran 31,935 passes without an error of any kind.
- Seen on the way and not explained: in 2.3 % of writes the controller's
  write clock slides 55 to 60 ns in the first bit cells of the sync field.
  Harmless on a drive.
- Still to do: a look at both boards' rails with the scope now that the
  capacitors are new; the G4 pulse on the scope.
- The controller now reads and writes without a known fault: 248,000 reads
  and 31,935 write/read passes clean. Before the real drive goes back on
  it, the rails on the scope. A stopgap for read-only work with a real drive would be to open the WRITE
  GATE conductor of the 34-pin control cable (pin 6) and hold it inactive at
  the drive.

## What a reader with the same controller can check quickly

0. **The supply first.** A scope, AC coupled, on the output and the input of
   each 7805, ground clip on the regulator's own ground leg: more than a few
   tens of millivolts, or any steady sine wave, means the regulator's
   capacitors. Old electrolytics there should simply be measured or replaced
   before anything else is believed.
1. G4 on the interface board: pin 5 dips inside the gray marks should be
   about 130 ns wide. Much narrower means the timer has drifted long.
2. WRITE GATE (ribbon pin 13, or E4 pin 11 on the data board) during pure
   reads: it must never move. A 1.6 us low pulse just after a header mark is
   this fault. A 10x probe on E4 pin 9 or on the bit clock hides it; a probe
   on E4 pin 11 or on F5 pin 4 does not.
3. Compare what a read returns with what was asked for. Status alone does not
   show a wrong-sector read.
