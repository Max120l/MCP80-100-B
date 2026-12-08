# Data board netlist and schematic

Everything here derives from one file, `netlist.yaml`. Edit that, run the two
scripts, and the pin list and the schematic follow.

| File | |
|---|---|
| `netlist.yaml` | **source of truth**: every chip with its location and type, every traced net with its pins, and for each pin how it is known and when |
| `parts.yaml` | pin tables (number, name, direction) for every part type on the board |
| `check_netlist.py` | checks the netlist and prints the pins that are on no net yet |
| `untraced_pins.md` | that list, by chip, as written by `check_netlist.py --report` |
| `gen_kicad.py`, `sexpr.py` | generate the KiCad 9 project in `kicad/` from the netlist and verify it |
| `kicad/` | the KiCad project: `xcomp_data_board.kicad_pro`, a root sheet, `clock_enable` and `sequencer` (hand-arranged), `chips_1`, `chips_2` (generated), and `xcomp.kicad_sym` with the five symbols KiCad's stock library lacks |
| `xcomp_data_board_schematic.pdf` | all sheets, exported with `kicad-cli` |
| `svg/` | the same, one SVG per sheet |
| `clock_enable.png`, `sequencer.png` | sheets 2 and 3 as pictures, for the Markdown files |
| `beep_batch_*.md` / `.pdf` | bench sheets: the pins to beep next, in order |

## The schematic

- **Sheet 1** is an index with the chip map.
- **Sheet 2, "Clock paths and register clock"**, is drawn by hand-chosen
  coordinates (function `clock_enable_sheet` in `gen_kicad.py`): the disk
  clock from ribbon pin 21 through F5, G3 gate 4 and F4 gate 3 to the bit
  clock and its twelve inputs; G3's pulse shaper; the three address counters;
  the gates that make the register clock; E4.
- **Sheet 3, "Function decoder, ENABLE gate, DONE"** (`sequencer_sheet`): H3
  and the function decoder H4, the ENABLE gate D5 with its four terms, the
  mark detector, the DONE flip-flop.
- On both, a solid wire was beeped with a meter and a dashed wire was only
  followed on the photographs.
- **Sheets 4 and 5** hold every other gate and chip in board order, with a
  net label on each traced pin. Nothing is wired there yet.

Reference designators are the board locations (`F4`), with KiCad's unit letter
for gates (`F4C` = the gate of F4 with output pin 8). **A pin with nothing on
it has not been traced; nothing in the schematic is guessed.** A pin with a
cross was swept over the whole board with the meter and has nothing on it. Symbols are
KiCad's stock 74xx symbols; where the board has an S or plain TTL part the
symbol of the LS (or, for the 74LS164, HC) equivalent is used with the true
type as its value. 74S64, 74S201, TMS2147H, the unread chip at H1 and the
S-100 edge have their own symbols in `kicad/xcomp.kicad_sym`.

## Running the tools

Python 3 with PyYAML; KiCad 9 for the schematic (the generator reads KiCad's
stock symbol libraries and calls `kicad-cli`; set `KICAD_SYMBOL_DIR` or pass
`--symbols` / `--kicad-cli` if they are not in the default place).

```
python check_netlist.py                    # check, print untraced pins by chip
python check_netlist.py --brief            # one line per chip
python check_netlist.py --nets             # every net with its pins
python check_netlist.py --report untraced_pins.md
python gen_kicad.py                        # write kicad/, then verify
kicad-cli sch export pdf -o xcomp_data_board_schematic.pdf kicad/xcomp_data_board.kicad_sch
kicad-cli sch export svg -o svg kicad/xcomp_data_board.kicad_sch
kicad-cli sch erc -o erc.txt kicad/xcomp_data_board.kicad_sch
```

`check_netlist.py` fails (exit status 1) on a pin number that does not exist
on its package, a pin on two nets, a net with two outputs, a net with no
output that does not say `driver_unknown: true`, a missing `how` or `ref`, or
a pair that the meter showed unconnected ending up on one net.

`gen_kicad.py` verifies its own output twice: every wire group on a sheet
must belong to one net of the netlist, and the netlist that `kicad-cli`
exports from the finished schematic must equal `netlist.yaml` net for net,
with every untraced pin unconnected.

ERC is expected to report several hundred violations: one "pin not connected"
per untraced pin and "input not driven" for inputs whose driver is not traced
or is a connector pin. They are the to-do list, not errors of the drawing.

## The netlist format

```yaml
chips:
  F4: {type: 74S11}            # location: type (a key of parts.yaml)

nets:
  BITCLK:                      # net name; _N at the end = active low
    desc: "what the net is"
    complete: true             # optional: swept end to end, nothing else is on it
    driver_unknown: true       # optional: no output pin found yet
    pins:
      - {pin: F4-8,  how: meter, ref: "2026-11-30 n28: the driver"}
      - {pin: B4-2,  how: meter, ref: "2026-11-27 n25"}

pin_notes:                     # function known, net not traced
  E4-12: "D of the WRITE GATE flip-flop ..."

not_connected:                 # negative results of the meter
  - {a: BITCLK, b: [G4-8], ref: "2026-11-30: G5-8 does not beep to G4-8"}

no_connect:                    # swept over the whole board: nothing on the pin
  - {pin: F5-7, ref: "2026-12-02: unused output"}
```

- `pin` is `<location>-<pin number>`; `P2-21` is ribbon header pin 21,
  `P1-36` S-100 finger 36; `CX1-1`, `R1-2` are leads of discrete parts
  (declared under `passives`).
- `how` is one of `meter` (continuity beeped), `scope` (seen on the
  oscilloscope), `photo` (followed on the photographs only), `drawing` (vendor
  drawing, not checked), `inferred`.
- `ref` is free text: the date, and where it was written down.
- Supply pins of all chips are put on `VCC` and `GND` automatically, marked
  as inferred from the package.

### Handing over new results

New bench results do not have to be edited into `netlist.yaml` at once. Write
them as a fragment in the same format and check it against the main file:

```yaml
# incoming/2026-12-02.yaml
nets:
  BITCLK:                      # an existing net: the pins are added to it
    pins:
      - {pin: H2-8, how: meter, ref: "2026-12-02"}
  D5_PIN1:                     # a new net: give it a name and a description
    desc: "D5 input A"
    driver_unknown: true
    pins:
      - {pin: D5-1, how: meter, ref: "2026-12-02"}
      - {pin: D5-13, how: meter, ref: "2026-12-02"}
not_connected:
  - {a: ENABLE, b: [F3-1], ref: "2026-12-02"}
```

```
python check_netlist.py incoming/2026-12-02.yaml
```

The checker merges the fragment in memory, reports any conflict (a pin
already on another net, a second output, a contradiction of a negative
result) and prints the untraced list as it would be afterwards. When it is
clean, copy the entries into `netlist.yaml` and regenerate.

What each result needs: **the two (or more) pins, how it was established
(meter / photo / scope), and the date.** For a net swept from one pin, say
so: the net can then be marked `complete`. "Does not beep to" results are
worth recording too.

## Known limits

- Three pin tables in `parts.yaml` (74S64, 74S201, TMS2147H) were written
  from memory and are marked `unverified`.
- Sheets 2 and 3 are the only sheets arranged to be read; the wires for the
  other nets are still labels.
- The project was checked with `kicad-cli` (netlist export, ERC, PDF, SVG)
  and by looking at the exported pages. It has not been opened in the KiCad
  schematic editor.
