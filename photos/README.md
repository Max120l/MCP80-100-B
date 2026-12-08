# Photos

| File | Shows |
|---|---|
| `front.jpg` | Front panel: MCP 80/100 badge, 8" floppy (left), hard disk bay with LED (right), keylock |
| `interior-top.png` | Top view, cover off: Sangamo 64,000 µF and Mepco 11,000 µF caps (left), floppy and drive regulator board (right), card cage, transformer and fan |
| `interior-side.jpg` | Same from the side, MiniScribe label visible behind the caps |
| `card-cage.jpg` | S-100 card cage with ribbon cables |
| `cpu-card-mcp-1980.jpg` | CPU card: Z80B, 2 × 8251, 8255, COM5016, boot EPROM at U16 |
| `memory-card-64k.jpg` | MCP 1982 64K static RAM card, 32 × HM6116 |
| `power-lamp.jpg` | Machine running with drives out; the square front button lit (power lamp) |
| `cpu-card-with-2732.jpg` | CPU card with MCPMON in a TMS2732A-45 at U16 |
| `xcomp-sts-interface-board.jpg` | XCOMP STS interface board (001790-04), drive side of the hard disk controller |
| `xcomp-xs-data-board.jpg` | XCOMP XS data board (001785-1), bus side of the hard disk controller |
| `miniscribe-4020-label.jpg` | MiniScribe IV Model No. 4020 label |
| `miniscribe-handling-defect-label.jpg` | MiniScribe handling label with the start of the factory defect table (partly hidden by the capacitor bracket) |
| `interior-top-drives.jpg` | Top view with the MiniScribe and the SA850 installed, the XCOMP cables (grey 34-pin, green 20-pin) and the drive regulator board; the MiniScribe's handling label with the defect table: C345 H0 at 2536 bytes from index, C342 H0 at 6941 |
| `miniscribe-e1-shunt.jpg` | MiniScribe E1 jumper shunt: 8–9 (DS1) and 2–15 (normal ready) intact, the rest broken |
| `sa850-label.jpg` | 8" drive label: Shugart Associates Model 850, 115 V 60 Hz, serial 041504; spindle pulley and belt below |
| `sa850-logic-board.jpg` | SA850 logic board (PCB 25140-0): Shugart 16270-1 / 16278-0 customs, Beckman 150 Ω terminator pack, option shunts, 1979 date codes |
| `sa850-underside.jpg` | SA850 underside: spindle pulley and belt, AC motor capacitor, power connector, logic board |
| `bench-2026-10-08.jpg` | On the bench the day of the first power-up with cards: cover off, drives in, power lamp lit |
| `fdc-card.jpg` | The floppy controller card (silkscreen "FDC", 1980): FD1793 at F8h–FBh, 8216 bus drivers, the 50-pin drive connector |
| `miniscribe-logic-board.jpg` | MiniScribe 4020 logic board (3000708-01): MC6803, the 2716 firmware EPROM at U20 (the original chip, which read all zeros), I/O latches |
| `vt52-msios-signon.jpg` | The VT52 at the first boot of the original system from the MiniScribe (MCPMON `L`): "62K MSIOS (16 Meg) / CP/M Vers 2.2 / 28-Oct-82", then a bad directory sector |
| `vt52-hdimage-cyl0-1.jpg` | HDIMAGE imaging cylinders 0–1: 13 bad sectors, all `02` on the directory tracks |
| `vt52-hdimage-probe.jpg` | HDIMAGE `P` with the known layout ("Layout OK") and the start of a full image |
| `vt52-hdimage-badlist.jpg` | The bad-sector list at the end of the evening's full image |
| `vt52-hdimage-spindle.jpg` | HDIMAGE `T 1` after three hours of reading: 3601 rpm, 16.66–16.68 ms, no READY drops |

The XCOMP troubleshooting photos (the interface board annotated with the
parts that matter, the scope on the gray-mark timer, MSRDT's screens) are
with their first write-up, in `disk/xcomp_troubleshooting/`:
[disk/xcomp_troubleshooting.md](../disk/xcomp_troubleshooting.md). The
later ones (both sides of the data board, probe points, the regulator
ripple) are in [xcomp/images/](../xcomp/images/README.md).

These are working photos; better archival shots to follow. The photos
of directory listings from the hard disk are left out on purpose (the
previous owners' file names); metadata is stripped from all of them.
