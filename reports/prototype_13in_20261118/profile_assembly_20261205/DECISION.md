## 4. Selection (provisional) and why

**Selected, provisionally: A1** (`SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-q36`, joint `cbc37af2a650`): the reference
joint with a smoother skin. The choice stands under one hard limit of this date, stated first.

### The limit: no new contact solution

Both attempts to start the solver on 2026-12-05 ended in its licence check: the solver's own output reads
`ANSYS LICENSE MANAGER ERROR … FlexNet Licensing error:-97,121` (the local licence server's vendor daemon not
running) and the process exits before it serves ([solver_launch_failures.json](solver_launch_failures.json); the
run file of A1 holds the failed launch as a run that is not counted). Restarting a licence service is an
administrator action and was not taken. Consequences, none of them papered over:

- A1, A2 and A3 have **no contact solution of their own**. The comparison of their joints rests on hand rows, masses,
  loads and geometry.
- The reference R0 keeps the contact evidence of 2026-12-04, read again with the full zone coverage: governing
  tension across the layers 0.89 with the safety factor on the base mesh and 1.14 to 1.155 at the finest level
  solved, at the tongue hole's wall, rising. **An unconverged contact peak: neither a failure prediction nor a
  margin.** The tensile assessment of this joint is unresolved.
- The decisive checks this task asks for on the selected revision (the contact series with the pin refined, the
  effect of a relief at the hole entries, the material axes of the pose that is printed) **were not run**. They are
  the first thing to do when the solver starts again: `rotor_loads_20261203/tools/fe_rotor.py` on each design's
  specimen (`design.py specimen <KEY>` has made them), labels `rotor`, `rotor_contactp_600`, `rotor_contactp_400`, at
  most two solvers at a time.

### What the four designs trade

No design is best on every row, and no weighted score is formed. Surface rows are ratios to R0: the absolute values
are station-level and stay in the private review.

| Row (better is lower unless said) | R0 | A1 | A2 | A3 |
|---|---|---|---|---|
| Largest curvature of the thickness along the span, against R0 | 1.00 | 0.56 | **0.49** | 0.58 |
| Curvature jump where a blend meets the blade, against R0 | 1.00 | **0.01** | **0.01** | **0.01** |
| Steepest thickness change along the span, against R0 | 1.00 | 0.84 | **0.63** | 0.89 |
| Skin at the pin against R0, each side [mm] | 0 | 0 | **−0.40** | +0.10 |
| Thickened span | **shortest** | longer | longer | longer |
| Rotor mass [g] | 234.5 | 237.6 | **230.2** | 240.2 |
| Pin force at the load point [N] | **85.9** | 88.5 | 88.2 | 104.0 |
| Largest hand row with the safety factor (cheek root) | **0.46** | 0.47 | 0.72 | 0.58 |
| Straight bore in the tongue / each cheek [mm] (higher is better) | **2.0 / 1.8** | **2.0 / 1.8** | 1.5 / 1.15 | 2.0 / 1.3 |
| Thinnest cheek under the washer ring [mm] (higher is better) | **1.8** | **1.8** | 1.39 | 1.58 |
| Contact evidence for the joint | unresolved (above) | the same joint to 0.031 mm of skin; its own run did not start | none | none |
| Fold: clear to / first contact [°] | 87 / 88 | 87 / 88 | 87 / 88 | 87 / 88 |
| Equal thrust, power against the nonfolding parent (8 m/s, 7.41 N; strip model) | 0.988 | 0.987 | 0.990 | 0.987 |

R0 is best alone on three rows (span, pin force, hand row) and with A1 on two (bore, cheek); A2 alone on four
(curvature, slope, skin at the pin, mass); A1 is best alone on none: it shares the blend-end row with A2 and A3 and
the bore and cheek rows with R0. A3 shares the blend-end row, and the power row by a difference the strip model does
not resolve. So no design dominates, and the selection is a judgement on which rows matter, made below.

### Why A1

1. **It delivers the surface priority without touching the joint.** The blends are curvature-continuous (quintic law:
   slope and curvature of the thickness are zero where a blend meets the blade) and longer (36 mm inboard, 26 mm
   outboard). Against the reference the largest spanwise curvature of the thickness falls by 44 %, the steepest change by
   16 %, and the curvature jump at the blend ends falls to a hundredth. These are properties of the defined thickness
   law; the built solids follow the defined sections within 0.003 mm at the radii checked.
2. **Its joint is the one that has evidence.** Hole, slot, tongue, cheeks, seats, tail and stop are the reference's
   solids; the two specimens differ only on the skin, by at most 0.031 mm inside the knuckle (section 7). The
   unresolved tensile reading of 2026-12-04 therefore describes this joint too, solved at the reference's pin force,
   which is 3 % below A1's own.
3. **What it costs, and what it does not fix.** More of the span is thickened, the rotor is 3.1 g heavier (+1.3 %),
   the outer blade 0.27 g, and with it the pin force and the stop force are 3 % higher. In the strip model its rotor
   is indistinguishable from the reference's at equal thrust (speed within 0.3 %, power within 0.1 %); that model
   does not resolve the surface quality the change is made for. **A ripple remains**: past the hole the thickness
   scale rises by about 3 % before it falls toward the shoulder, a short curvature reversal of about the size of the
   blend-end curvature. It is in all four designs; A1 does not remove it. The bump itself is unchanged: the thickness
   ratio is about doubled at the knuckle, as in the reference.

### Why not the others

- **R0 (the reference as it stands):** kept as the comparison. Not selected because its cosine blends have a curvature
  jump at each end and nearly twice the peak curvature, which is what the surface priority asks to remove, and nothing
  in the joint is gained by keeping them. It is the lighter and shorter-zoned of the two; if those rows ruled, it
  would stay.
- **A2 (cheeks 1.4 mm, chamfers 0.25 mm): not selected, not dismissed.** It has the smallest bump (0.40 mm less on each
  side), the gentlest skin and the lowest mass, and would be the choice if the surface alone ruled. But its largest
  hand row rises from 0.46 to 0.72 (the cheek root in bending), the straight bore falls to 1.5 mm in the tongue and
  1.15 mm in each cheek (−25 % and −36 %), the cheek under the washer ring thins to 1.39 mm, and no contact solution
  exists to say what the chamfers do to the governing peak. Strength is the other priority: it waits for a contact
  solution.
- **A3 (tongue 2.6 mm, cheeks 1.6 mm, chamfers 0.30 mm): not selected.** It was built to put material where the
  governing peak is. Against A1 its outer blade is 1.92 g heavier (the thicker tongue and the thicker shoulder that
  covers it) and its pin force 17.6 % higher (104.0 against 88.5 N); against R0 that is 2.19 g and 21 %. Its chamfers
  leave the tongue the same 2.0 mm of straight bore as A1, so the bearing length on the pin does not grow while the
  load does, and each cheek keeps 1.3 mm of straight bore instead of 1.8. Its hand row is 0.58 against 0.47 and its
  skin stands 0.10 mm higher. Whether the thicker tongue lowers the peak at the hole's wall is exactly what could not
  be assessed; on the rows that could be computed it gives nothing back for what it costs.

### The print pose and the material axes

The slicing comparison (section 7) keeps both parts on their edge, the tongue turned onto its other edge so that
its working stop flank and the tail root on that side are built on their own layers; the tail's other flank and
root then sit over support, and that pose has almost no flat on the bed. The layers still stack along the chord in
both parts (layer axis ±u), which is the axis the contact model of 2026-12-04 used. Lying the tongue flat would move
the across-layer direction to the pin axis and was not chosen; had it been, the stored solutions could not be
re-read for it (they hold the stresses in the solved axes only) and a new solution would be needed.

### What remains with the owner

1. **The solver's licence service** has to be started (administrator) before any contact solution can be made.
2. **Hardware**: nothing is purchased. The 5.3 × 12 × 1.0 washer has no confirmed source; the 6.4 × 12 × 1.6 (BN 715,
   read on its sheet) fits only with conditions (section 5). Sleeve length follows the measured knuckle thickness.
3. **The hub**: a placeholder. Motor shaft, bolt pattern and the hub-to-blade connection are not defined.
4. **Material values**: exploratory allowables (40 MPa in the layer plane, 20 MPa across the layers); no measured
   value exists for the printer and filament that will be used.
5. **The decision to print the specimen** and the operator's own slicer settings. Nothing is sent, printed or
   bought by this record.

### The first measurement

Unloaded assembly and measurement of the A1 specimen with the form in `specimen/OLCUM_FORMU.md`: hole and seat
dimensions, seat flatness, washer seating, the measured sleeve and washers, axial play, stop contact, free hand-fold
travel. It tests whether the joint can be printed and put together as drawn. It says nothing about strength, speed
or the rotor.
