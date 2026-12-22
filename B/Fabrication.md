# Fabrication · B · engineering prototypes

Order separately only after CAM review. Use metric absolute coordinates, no scaling or mirroring. Gerber Edge.Cuts stroke **centreline** controls the finished perimeter. KiCad job bounding sizes include 0.05 mm plotting width. Use Excellon NPTH for all internal openings including G85 slots. Confirm slot interpretation and no double routing. Request ±0.10 mm profile and hole centres per axis, finished NPTH +0.10/−0, plated component drills ±0.075. Reject unapproved CAM adjustments.

| Item | Noel B electronics | Solstice B panel |
|---|---|---|
| Finished | 38.30 × 111.50 × 1.60 mm | 40.30 × 128.50 × 1.60 mm |
| Construction | FR4 Tg≥135, 4L F signal / GND / VLED / B signal, outer 35 µm, inner ≥17 µm | FR4 2L process, both copper images intentionally blank, consult fab for copper-free capability |
| Surfaces | Green mask both, tent vias both, white silk both, ENIG exposed lands | Matte forest green mask both, white silk both, no conductive graphics |
| Drilling | 50 vias, 46 LED + 4 film holes Ø1, 10 header holes Ø1.05, 4 NPTH Ø2.7 | 23 Ø4.30, 4 Ø2.70, four 6.40 × 3.40 slots, all NPTH. Empty PTH intentional |
| Stencil | F.Paste only, optional 0.10 mm stainless | None |

Use Mechanical-B.svg and Placement-B.csv from the front. All dimensions mm from panel upper left. KiCad absolute origin offset (+80,+30). [Doepfer A-100](https://doepfer.de/a100_man/a100m_e.htm) specifies 128.5 height and 40.30 width vs 40.64 allocation. [Rail convention](https://shedsynth.wordpress.com/eurorack/) gives 7.5 start, 5.08 pitch and 122.5 between rows. Slots on 5 pitches give ±1.5 horizontal adjustment with 3.4 width. Nominal edge ligament 1.30. Use washers, tighten gently. PCB inset 9 top and 8 bottom. Confirm target rail lip projection within 7 mm at board plane.

Use 12 mm posts and 1.6 ±0.16 sheets. Allow 10.5 maximum film height, leaving ≥1.4 gap before bow. Require flat panel and combined inward bow below 0.6. Four post centres span 30 × 100. Ø5.5 seats and body rectangles give minimum nominal 0.45 clearance to film. Separate post screws engage ~3.4 each. Board to case depth from panel rear 12 + 1.6 + mated plug allowance 15 + cable bend allowance 15 = 43.6. Reserve 45 mm. Centre rear socket at (20,16), plan envelope ≤18 wide × 15.4 high, exiting cable away from rails. Lower edge 23.7 vs D1 pad start 24.1. Inspect trimmed leads and insulation. Fixing screws lie outside this envelope.

Closest LED pitch 5.385, nominal web 1.085. With Ø3.3 maximum lens through Ø4.3 opening, nominal radial allowance 0.50. Opposing hole position errors can consume 0.283 radially before play. Align in actual panel before soldering, centre within 0.4 mm and reject binding. Flanges stay behind panel. Check supplied LED leads fit 1 mm holes and header 0.64 square fits 1.05. Trial-fit all before solder. No force or unattended operation before bench approval.
