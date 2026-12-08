# Images

| File | What it shows |
|---|---|
| `board_xs_data_001785-1.jpg` | data board, component side, S-100 fingers to the left (the orientation of the chip map) |
| `data_board_component_side.jpg` | data board, component side, full size (4032 x 2268), fingers up: the picture used for tracing |
| `data_board_solder_side.jpg` | data board, solder side, full size, fingers to the left. The thin blue wire is the factory rework |
| `board_xs_data_bottom_as_seen_from_top.jpg` | the solder side mirrored and turned into the orientation of `data_board_component_side.jpg`, so that a hole is in (nearly) the same place in both |
| `board_sts_interface_001790-04_annotated.jpg` | interface board with G4, its trimmer, the read data receiver E2, the DIP switch, the crystal and the 74S124 marked |
| `data_board_D4_470pF.png` | close-up of the 470 pF capacitor between D3 and D4 |
| `data_board_E4_probe_points.png` | E4 (74LS175): WG/ pin 11, its D input pin 12, the register clock pin 9, RG/ pin 6 |
| `data_board_H4_probe_points.png` | H4 (74LS138) pin 15 and inputs, H3 pin 9 |
| `scope_g4_before_adjustment.jpg` | interface board G4 pin 9 (top) and pin 5 (bottom), 500 ns/div, before the timer was re-centred. The date on the scope screen is wrong (its clock was never set); the picture is from 2026-10-16 |
| `g4_pin5_before_plot.png` | the same signal plotted from the saved waveform in `../data/` |
| `field_end_complete_vs_short.png` | stored cells at the end of a complete data field and of one whose last check bit was lost |
| `lost_bit_vs_gate_lead.png` | lost-bit rate against the delay from write gate on to the first written bit, 33,875 writes |
| `gate_blip_timing.png` | one write-gate blip from a flux capture |
| `fault3_ripple_phase.png` | the 1.36 MHz supply ripple in the fault-triggered scope captures of 2026-12-06, and where its trough falls at each write-gate blip |
| `msrdt_runs.png` | error rates of the vendor's read/write test, run by run, 13 to 16 October 2026 |
| `schematic_gray_mark_detector_G4.png` | excerpt of the vendor's interface board drawing: one-shots Q4 and G4, counter B4, SECTOR |
| `schematic_data_separator_74S124.png` | excerpt: VCO, charge pump, loop filter table, data and clock recovery |
| `schematic_write_path_precomp.png` | excerpt: precompensation and write driver |
| `schematic_oscillator_read_input_write_gate.png` | excerpt: crystal oscillator, read data receiver, write gate |

Notes:

- The two full-size photographs are the camera originals with the metadata
  block and the appended motion-photo video removed; the image data is
  unchanged (not re-compressed).
- `data_board_H4_probe_points.png` differs from the picture first made on
  2026-10-16: a caption that said the drive's write gate needs both WG/ and
  WFSCT/ has been blanked, because that reading of the drawing was wrong (see
  `../troubleshooting.md`).
- The plots titled "Fault 2" and "Fault 3" use the fault numbers of
  `../troubleshooting.md`.
- The schematic excerpts are cut from the vendor's drawing 001790 rev 3 as it
  circulates on the net.
- `data_board_resistors.jpg` is `data_board_component_side.jpg` with our names
  for the discrete parts drawn on (R1 to R8, CX1, CX2), added 2026-12-05.
