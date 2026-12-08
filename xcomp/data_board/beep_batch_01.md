# Beep sheet, batch 1 (2026-12-02)

Working sheet for the bench; results go into `netlist.yaml`. Board out,
unpowered. Work from the **component side on the chip legs** (notch = pin 1
end, numbers as printed in the data books), not from the solder side, where
everything is mirrored.

How to sweep a pin: clip one probe on it, drag the other along both pin rows
of every chip, row A to row H. Note **every** pin that beeps, also the ones
already known (they confirm the clip is on the right pin). A pin that reads
about 1 k to +5 V instead of beeping sits on a pull-up: note "1k VCC".

How to report (one line per source pin, typed in the chat):

    F4-10: G3-6, B3-2        every pin found on the net
    F4-11: VCC               tied to +5 V (GND likewise)
    D5-4: 1k VCC             pull-up
    F5-2: nothing            swept the whole board, no beep
    B4-8: D5-13 (cand)       only the candidates were tried, not a full sweep

## Part A: the pins round the clock and the enable (in this order)

"Try first" pins are guesses from function; if none beeps, sweep.

| # | Source pin | What it is | Try first | Result |
|---|---|---|---|---|
| 1 | F4-10 | 2nd input of the AND that drives the bit clock | G3-6, G3-8, G3-3, F5-7, F5-6, VCC | |
| 2 | F4-11 | 3rd input of the same AND | same | |
| 3 | B4-8 | output of the OR of ENABLE inverted and bit clock | D5-1, 2, 3, 4, 5, 9, 10, 13, then sweep | |
| 4 | F5-6 | Q of F5 flip-flop 1 (known: G3-12) | sweep: anything else on it? | |
| 5 | F5-7 | Q/ of F5 flip-flop 1 | G3-1, G3-4, D5 open inputs, then sweep | |
| 6 | F5-2 | J of F5 flip-flop 1 | E4-10, E4-11, E4-12, E4-7, E4-6, VCC, GND | |
| 7 | F5-3 | K/ of F5 flip-flop 1 | same | |
| 8 | F5-5 | preset/ of F5 flip-flop 1 | VCC, F3-13, F3 outputs | |
| 9 | F5-1 | clear/ of F5 flip-flop 1 | VCC, F3-13, F3 outputs | |
| 10 | D5-1 | 74S64 input A | sweep | |
| 11 | D5-13 | 74S64 input D | sweep | |
| 12 | D5-2 | 74S64 input E | sweep | |
| 13 | D5-3 | 74S64 input F | sweep | |
| 14 | D5-4 | 74S64 input G | sweep | |
| 15 | D5-5 | 74S64 input H | sweep | |
| 16 | D5-9 | 74S64 input J | sweep | |
| 17 | D5-10 | 74S64 input K | sweep | |
| 18 | F4-3 | input of the AND that makes F4_6 | B2-14, B2-13, B2-12, B2-11, B2-15, then C2 and D2 same pins | |
| 19 | F4-4 | same gate | same | |
| 20 | F4-5 | same gate | same | |
| 21 | G3-1 | free input of pulse-shaper gate 1 | G3-11, F5-7, F5-6, E4-10, VCC | |
| 22 | G3-4 | free input of pulse-shaper gate 2 | same | |
| 23 | B4-4 | 2nd input of the RAM write-pulse OR | sweep | |
| 24 | B2-1 | counter clear chain (C2-1, D2-1 should beep: confirms the photo) | F3-13, F3-1, F3-4, F3-10, E5-9, then sweep | |
| 25 | F5-13, F5-14, F5-15, F5-9 | K/, J, clear/, Q/ of F5 flip-flop 2 | sweep each | |
| 26 | B4-12, B4-13, B4-11 | the fourth OR gate of B4 | sweep each | |

## Part B: rails and pull-ups (one pass over the whole board)

1. One probe on ground (any pin 7 of a 14-pin chip; B4-7 has the added
   capacitor on it). Touch **every pin of every chip**. Write down each pin
   that beeps, except pins 7 (14-pin), 8 (16-pin), 9 (C3) and 10 (20-pin),
   which are the ground pins. Say so if one of *those* does not beep.
2. The same with one probe on +5 V (pin 14 / 16 / 18 / 20, or the 7805's
   output leg). Write down every pin that beeps, and every pin that reads
   about 1 k.
3. The tan resistors (three at A5, two at C1, one between C3 and C4, the
   second one at G3): for each, which end is on +5 V, where the other end
   goes, and the value if readable.
4. H1: read the marking with a loupe.
5. P2 header: pins 2, 6, 8 ... 26 to ground; pin 4 must not be ground.

## What happens next

After each batch the netlist, the untraced list and the schematic are
regenerated and the next sheet is made from what is left. Planned order:
(2) confirm the vendor drawing's pin claims (about 45 known pairs);
(3) the microcode path: H5, G5, H2, H3, H4, E4, E3;
(4) the address counters and the two RAMs;
(5) the CPU side: E1's write bus, D1, E2, G2's inputs, E5's strobes;
(6) the check register and compare logic: F2, F1, A3, G4, B5, H1;
(7) whatever outputs are left, swept one by one.
