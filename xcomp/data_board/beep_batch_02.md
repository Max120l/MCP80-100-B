# Beep sheet, batch 2 (2026-12-02)

Board out, unpowered, component side, pins counted from the notch. Sweep = clip one probe on the pin, drag the other along both rows of every chip, A to H; write down every pin that beeps. An INPUT that beeps to nothing: read its resistance to +5 V (about 1 k or 500 ohm = pull-up; megohms = left open).

Report one line per pin: `D3-6: F1-4, B5-10` / `F5-13: VCC` / `C5-15: 500 ohm VCC` / `D3-7: nothing`.

## Part A, in this order

| # | Pin | What it is | Try first | Result |
|---|---|---|---|---|
| 1 | H4-15 | Y0 line: re-check | D3-1, D3-15, header pin 9 (all three should beep) | |
| 2 | D3-2 | J of D3 flip-flop 1 | sweep | |
| 3 | D3-14 | J of D3 flip-flop 2 | sweep | |
| 4 | D3-6 | Q of D3 flip-flop 1 | sweep | |
| 5 | D3-7 | Q/ of D3 flip-flop 1 | sweep | |
| 6 | D3-10 | Q of D3 flip-flop 2 | sweep | |
| 7 | D3-9 | Q/ of D3 flip-flop 2 | sweep | |
| 8 | F5-14 | J of F5 flip-flop 2 (enables H4) | sweep | |
| 9 | F5-13 | K/ of F5 flip-flop 2 | sweep | |
| 10 | F5-15 | clear/ of F5 flip-flop 2 | sweep | |
| 11 | C5-13 | K/ of C5 flip-flop 2 | sweep | |
| 12 | C5-15 | clear/ of C5 flip-flop 2 | sweep | |
| 13 | C5-9 | Q/ of C5 flip-flop 2 | sweep | |
| 14 | F4-3 | input of the AND that makes F4_6 | B2-14, 13, 12, 11, 15; then C2, D2 same pins | |
| 15 | F4-4 | same gate | same as 14 | |
| 16 | F4-5 | same gate | same as 14 | |
| 17 | F4-1 | F4 gate 1 input (others: C5 Q2, RST_N) | sweep | |
| 18 | F4-12 | F4 gate 1 output | sweep | |
| 19 | C1-13 | 2nd input of the gate feeding DONE's D | sweep | |
| 20 | F3-12 | 2nd input of the internal reset NOR | E5-9, D1 outputs, then sweep | |
| 21 | H1 | read the marking | (loupe) | |
| 22 | H1-1 ... H1-6 | unread chip, top row | sweep each; write one line per pin | |
| 23 | H1-9 ... H1-13 | unread chip, bottom row | sweep each | |
| 24 | H3-4 | D of H3 flip-flop 1 (word bit 0) | H2 and H5 outputs: pins 3, 4, 5, 6, 10, 11, 12, 13 | |
| 25 | H3-5 | D of H3 flip-flop 2 | same as 24 | |
| 26 | H3-12 | D of H3 flip-flop 3 | same as 24 | |
| 27 | H3-13 | D of H3 flip-flop 4 | same as 24 | |
| 28 | E4-4 | D of E4 flip-flop 1 (clock select bit) | same as 24 | |
| 29 | E4-5 | D of E4 flip-flop 2 (READ GATE) | same as 24 | |
| 30 | E4-12 | D of E4 flip-flop 3 (WRITE GATE) | same as 24 | |
| 31 | E4-13 | D of E4 flip-flop 4 | same as 24 | |
| 32 | H2-1, H2-2 | serial inputs of H2 | sweep each | |
| 33 | H2 outputs | any of 3, 4, 5, 6, 10, 11, 12, 13 not found above | sweep each | |
| 34 | G3-4 | trigger of the pulse shaper | G3-11, F5-9, E4-10, E4-11 | |
| 35 | B4-4 | 2nd input of the RAM write-pulse OR | sweep | |
| 36 | B4-12, B4-13, B4-11 | 4th OR gate of B4 | sweep each | |
| 37 | D4-2 | Y4 (test) inverted | sweep | |
| 38 | C4-4, C4-6 | Y5 and Y6 inverted | sweep each | |
| 39 | D4-12 | ADR/ inverted | B2-9, C2-9, D2-9 (counter load), then sweep | |
| 40 | F3-4, F3-6 | NOR with Y2 (compare): output, other input | sweep each | |
| 41 | F3-1, F3-2 | NOR with Y3 (check): output, other input | sweep each | |
| 42 | F3-10, F3-9 | NOR with F5 Q2/: output, other input | sweep each | |

## Part B: rails and pull-ups (still open from batch 1)

1. One probe on ground (B4-7): touch every pin of every chip, list each that beeps (not the ground pins: 7 on 14-pin chips, 8 on 16-pin, 9 on C3, 10 on 20-pin).
2. One probe on +5 V (7805 output leg): list every pin that beeps and every pin at about 1 k or 500 ohm.
3. The tan resistors (three at A5, two at C1, one between C3 and C4, the second at G3): which end is +5 V, where the other end goes, value. Two of them hold the tied-high net (F5-3): which two?
4. P2 header: pins 2, 6, 8 ... 26 to ground; pin 4 must not be.
