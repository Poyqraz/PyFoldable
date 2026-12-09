# Blade profile and buildable assembly of the folding rotor (2026-12-05)

Continuation of `seat_retention_20261204/` from commit `52fd2e1`. The owner's priorities for this record: a coherent
deployed blade surface derived from the real source geometry, with controlled local thickness changes; a hinge and
hardware assembly that can be built, serviced and folded; a manufacturing route and a short specimen that keep the
functional geometry; and traceable comparisons with the known tensile-assessment defect corrected. Surface quality
and strength come first; fold direction is flexible. No universal optimum is claimed.

**Physical qualification is false for everything here.** Four kinds of statement are kept apart:

- *proposed*: geometry and hardware as designed (CAD solids, native assembly, parts list);
- *simulated*: strip-model aerodynamics, hand rows, rigid CAD motion, and the contact solutions of the earlier
  record read again. **No new contact solution exists in this record**: the solver's licence server was down on this
  date (section 4), so the alternatives and the selected design have none of their own;
- *sliced*: reference slicing of the specimen in a real slicer (toolpaths inspected, projects saved and reopened);
- *physically observed*: **nothing**. Nothing was printed, purchased, measured, spun or sent to anyone.

## 1. What was built, and where it is

| Deliverable | Where | Public or private |
|---|---|---|
| Parametric source of the selected design: joint fields, alternatives, tools | `pyfoldable/prototype/clevis.py` (new fields `blend`, `hole_relief_mm`, `seat_cove_mm`), `tools/alt.py`, `tools/design.py` | public (this repository) |
| Station geometry, section overlays, profile review | `outputs/private/profile_assembly_20261205/` (`profile_stations.json`, `PROFILE_REVIEW_A1.md`, figures) | private: source-derived |
| Native CAD: parts and assembly, configurations, exploded view, captures, motion sequence | `<home>/Documents/PyFoldable_CAD/profile_assembly_20261205/A1/`, copied to `outputs/private/profile_assembly_20261205/solidworks_A1/` | private |
| Neutral STEP: three parts from the generator, open and folded assembly from SolidWorks | `outputs/private/profile_assembly_20261205/A1/step/`, `solidworks_A1/rotor_acik.step`, `rotor_katli.step` | private |
| Parts list, assembly and disassembly sequence (Turkish) | [assembly/MONTAJ.md](assembly/MONTAJ.md), [assembly/solidworks_A1.json](assembly/solidworks_A1.json), [hardware.json](hardware.json) | public |
| Alternatives comparison | [alternatives.json](alternatives.json), [profile_summary.json](profile_summary.json), section 3 | public |
| Short specimen: STEP, STL, drawings, slicer projects, previews | `outputs/private/profile_assembly_20261205/specimen_A1/` | private |
| Operator note and observation form (Turkish) | [specimen/](specimen/) | public |
| Corrected tensile coverage | `pyfoldable/prototype/rotor_fe.py`, [TENSILE_COVERAGE_CORRECTION.md](TENSILE_COVERAGE_CORRECTION.md), section 6 | public |

The private folders are git-ignored: the blade is reconstructed from the owner's source file, and its station data and
solids are not published. This record carries names, sizes, hashes and the values that follow from the joint alone.

## 2. Profile reference

**What the source geometry is.** Inferred reconstruction from a manufacturer's station table and two named section families: not measured coordinates, not an imported B-rep, not a template profile. Source: 13x55MR-PERF.PE0 (owner upload; private, not redistributed) (SHA-256 `2972e1b99215f2eb…`), scaled ×2; parent blade `src-R330.2-print` (`8ff358768791`). Inferred, not given by the file: the section shape between the file's two named sections (linear blend in radius: the file names no law); the second section (the file's own note names it as equivalent to NACA 4412); the thickness rule (scaled about the camber line to the table's ratio); everything inboard of the hub transition (a placeholder hub).

**Frames and lengths.** *blade*: x toward the trailing edge, y along the span from the rotor axis, z up (thrust side); units mm, degrees. *rotor axis*: z through the origin; the second blade is the first turned 180 deg about z (not a mirror image). *rotation*: leading edge at -x on the +y blade: the rotor turns counter-clockwise seen from +z. *hinge*: origin on the pin axis at the tongue's mid plane; u along the chord line (e1), v along the span, w the pin axis (blade normal at the hinge).

Lengths [mm], all radial from the rotor axis: rotor diameter 660.40, tip radius 330.20, hinge radius 231.14, hub radius 30.00, blade radial span 300.20, inner span 201.14, outer span 99.06. The blade's stations end at 0.98 of the source tip radius scaled to this size; lengths are radial, from the rotor axis.

Station tables (chord, pitch, thickness, camber, leading- and trailing-edge values of the source section, the printable parent and each alternative at the six joint stations, in one frame), section overlays and the spanwise thickness plots are source-derived and stay in the owner-private package (`PROFILE_REVIEW_<KEY>.md`, `profile_stations.json`, `sections_<KEY>.png`, `spanwise_thickness.png`). What follows from the joint alone is below.

| Design | Blend law | Transition inboard / outboard | Thickened span | Skin at the pin against R0, each side [mm] | Largest thickness ratio / R0's | Steepest spanwise thickness change / R0's | Largest spanwise curvature of the thickness / R0's | Curvature jump at the blend ends / R0's | Built solid against the defined sections [mm] |
|---|---|---|---|---|---|---|---|---|---|
| R0 | cosine | the issued joint's, scaled with the chord (private) | the same | +0.00 | 1.000 | 1.00 | 1.00 | 1.000 | 0.0033 |
| A1 | quintic | 36 / 26 mm | longer | +0.00 | 1.000 | 0.84 | 0.56 | 0.009 | 0.0025 |
| A2 | quintic | 36 / 26 mm | longer | -0.40 | 0.870 | 0.63 | 0.49 | 0.009 | 0.0025 |
| A3 | quintic | 36 / 26 mm | longer | +0.10 | 1.033 | 0.89 | 0.58 | 0.011 | 0.0025 |

Absolute thickness scales, the reference's blend lengths, the thickened span and the slopes and curvatures in millimetres would give the source blade's chord and thickness at the hinge station back; they are in the private review, and this table carries ratios to the reference and the values the designers set.

The deployed skin of each blade part is one spline loft through the sections; the thickening is a property of the sections (thickness scaled about the camber line, fading over the last quarter chord), so camber line, pitch, chord and stacking are the parent's, and the trailing edge keeps its printable thickness. The thickened zone is **not** the source profile: the thickness ratio is about doubled at the knuckle and the nose radius grows with the square of the scale. The last column is the largest distance of the defined section points from the faces of the exported solids, measured by the CAD kernel between the loft's own stations (no tessellation in the number): five radii in each of four spans, 72 points each, so it shows that the loft follows the defined law there; it is not a curvature measurement of the skin between sections. **A ripple remains in every design:** past the hole the thickness scale rises by about 3 % before it falls toward the shoulder (each station takes the thickness it needs), a short curvature reversal of about the size of the blend-end curvature.

## 3. The reference and three alternatives, as solids

Matched conditions: one parent blade, one rotor size, one pin place and lap radius, one pivot, the reference candidate's speed and aerodynamic resultant for the loads (mass and its place are each alternative's own), one strip model and polar route, one fold check. The contact model could be run for none of the alternatives (licence server down on 2026-12-05): the reference's stored solutions are the only ones. Nothing below is a strength bound, an approved speed or a physical result.

| Design | What it is |
|---|---|
| R0 | the reference: the seat revision of 2026-12-04 as it stands (cosine blends, tongue 2.0, cheeks 1.8, sharp hole rims) |
| A1 | smoother skin only: curvature-continuous (quintic) blends, 43 % longer inboard and 66 % longer outboard; the stack unchanged |
| A2 | lowest bump: A1's skin on a knuckle 0.8 mm thinner (cheeks 1.4), hole entries eased by 0.25 mm |
| A3 | material moved to the tongue: A1's skin, tongue 2.6 and cheeks 1.6 (knuckle 0.2 mm thicker), hole entries eased by 0.30 mm so the tongue keeps 2.0 mm of straight bore |

| Design | Tongue / cheek / knuckle [mm] | Hole-entry chamfer [mm] | Straight bore: tongue / each cheek [mm] | Largest hand row with safety factor 2 | Contact model, governing tension with safety factor 2 | Rotor / outer blade mass [g] | Pin force [N] / stop force [N] / seating moment [N·mm] at the load point | Fold clear to / first contact [°] |
|---|---|---|---|---|---|---|---|---|
| R0 | 2.0 / 1.8 / 6.1 | 0.00 | 2.00 / 1.80 | 0.46 (cheek root) | 0.89 on the base mesh, 1.14 and 1.15 at the finest level (tongue_hole): **above 1 at the finest level, rising; an unconverged contact peak, not a pass** | 234.5 / 9.85 | 85.9 / 7.08 / 258 | 87 / 88 |
| A1 | 2.0 / 1.8 / 6.1 | 0.00 | 2.00 / 1.80 | 0.47 (cheek root) | run did not start (licence server down): no result | 237.6 / 10.12 | 88.5 / 7.45 / 271 | 87 / 88 |
| A2 | 2.0 / 1.4 / 5.3 | 0.25 | 1.50 / 1.15 | 0.72 (cheek root) | no contact solution | 230.2 / 10.09 | 88.2 / 7.39 / 269 | 87 / 88 |
| A3 | 2.6 / 1.6 / 6.3 | 0.30 | 2.00 / 1.30 | 0.58 (cheek root) | no contact solution | 240.2 / 12.04 | 104.0 / 8.63 / 314 | 87 / 88 |

| Design | Equal thrust against the nonfolding parent: speed ratio / power ratio (strip model) | 12 mm washer ring supported, +w / −w | Thinnest cheek under the ring [mm] | Polar inertia [kg·m²] | Folded envelope against R0, x / y / z [%] (sizes: private package) |
|---|---|---|---|---|---|
| R0 | 8 m/s, 4.28 N: 0.973 / 1.011; 8 m/s, 7.41 N: 0.971 / 0.988; 10 m/s, 5.87 N: 0.968 / 0.979 | 100 % / 100 % | 1.80 | 0.0048 | +0.00 / +0.00 / +0.00 |
| A1 | 8 m/s, 4.28 N: 0.970 / 1.010; 8 m/s, 7.41 N: 0.969 / 0.987; 10 m/s, 5.87 N: 0.965 / 0.975 | 100 % / 100 % | 1.80 | 0.0049 | +0.00 / +0.00 / +0.00 |
| A2 | 8 m/s, 4.28 N: 0.974 / 1.011; 8 m/s, 7.41 N: 0.972 / 0.990; 10 m/s, 5.87 N: 0.968 / 0.977 | 100 % / 100 % | 1.39 | 0.0046 | +0.00 / +0.00 / +0.00 |
| A3 | 8 m/s, 4.28 N: 0.968 / 1.009; 8 m/s, 7.41 N: 0.968 / 0.987; 10 m/s, 5.87 N: 0.963 / 0.975 | 100 % / 100 % | 1.58 | 0.0051 | +0.00 / +0.01 / +0.00 |

Load point: the reference candidate's own equal-thrust speed (1751 rpm) with its stored aerodynamic resultant; each alternative's mass and its place are its own, so its centrifugal load is recomputed. Hand rows are the plain-section rows of `clevis.strength` (metal pin). The aerodynamic rows are each design's own zone sections through the pinned XFOIL route and the strip model at equal thrust: slot openings, gaps, hardware and three-dimensional flow between thick and thin sections are not modelled, so the four designs differ here by less than the model can resolve. The fold is the full blades against their own inner body at 1° steps (rigid, nominal, no play); the reach test finds no other body of the rotor within the folding blade's reach in any design. No weighted score is formed: the trade-off is in section 4.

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

## 5. Assembly of the selected design (A1)

**CAD route proven on the application.** SOLIDWORKS revision 31.5.0, COM automation from Windows Python (pywin32); tools/sw_assembly.py: 15 components built, mated, checked, saved, closed and reopened (15 components, 0 rebuild errors, 0 open errors, mass difference to the saved value 0 g); 27 viewport captures; steps failed or skipped: 0; documents of the owner open before the run: 0. Fusion is not installed on this machine. One native environment is used: SolidWorks holds the assembly; the parametric source of the printed parts is the repository generator.

**Imported geometry, said plainly.** gobek, ic_kanat and dis_kanat are STEP imports saved as native part files: imported bodies with no feature history, labelled so in each part (custom property Kaynak). The pivot parts are native features. The parametric source is the repository generator.

**Placement.** hub, inner blades and all hardware: exact transforms from the placement data, then fixed. Outer blades: three mates each (Pim_ekseni: pin axes coincident; Pim_noktasi: points P coincident; Katlama_acisi: angle between the chord axes). Configurations: `Acik`, `Katli`, `Tek_katli`, `Serbest`, `Patlatilmis` (open; both blades folded 87°; one blade folded; angle mates suppressed so a blade can be dragged; exploded hardware). The second blade is the first turned 180° about the rotor axis, not a mirror image.

| Configuration | Rotor mass [g] | Centre of mass [mm] | Blade halves [g] | Interference found by SolidWorks (coincidence not counted) |
|---|---|---|---|---|
| Acik | 237.53 | 0.00, 0.00, 4.88 | 76.99 / 76.99 | gobek-1 ↔ ic_kanat-2: 22.3684 mm³; gobek-1 ↔ ic_kanat-1: 22.3684 mm³ |
| Katli | 237.53 | -0.00, 0.00, 5.44 | 76.99 / 76.99 | gobek-1 ↔ ic_kanat-2: 22.3684 mm³; gobek-1 ↔ ic_kanat-1: 22.3684 mm³; dis_kanat-2 ↔ ic_kanat-2: 0.0049 mm³; dis_kanat-1 ↔ ic_kanat-1: 0.0049 mm³ |
| Tek_katli | 237.53 | -1.06, -1.24, 5.16 | 76.99 / 76.99 | gobek-1 ↔ ic_kanat-2: 22.3684 mm³; gobek-1 ↔ ic_kanat-1: 22.3684 mm³; dis_kanat-1 ↔ ic_kanat-1: 0.0049 mm³ |

The envelope SolidWorks reads in each configuration is in the private package: the open and packed extents give the source blade's chord at the joint back.

Fold direction read back from SolidWorks against the rotation by fold sign × angle about the pin axis: largest translation error 1.1e-13 mm, rotation error 0° in every configuration; over the 31 frames of the motion sequence 1.2e-06 (degrees or mm). The motion sequence is each frame is a rebuilt mate solution at that fold angle (kinematics only: no dynamics, no contact). The hub overlap is in the nominal geometry: the blade root starts 1.5 mm inside the placeholder hub, and a real hub-to-blade connection is not designed. The overlap at 87° is the end of the checked fold (below the 0.01 mm³ threshold the repository's own sweep uses). Screw: ISO 7380 M5 x 12, 1.05 mm beyond the nut. Mass in the design model: 237.61 g (the pivot drawn as envelopes); SolidWorks with the hardware as modelled parts: 237.53 g. The two halves are one blade turned 180°, so the model has no imbalance; the real one is print and hardware scatter, to be weighed.

**Neutral files reopened** (OCC kernel; lengths in millimetres, so a wrong unit would miss by a factor of a thousand): `ic_kanat.step` 1 solid, 48225.8 mm³ (-3.80 against the record), extents within 0.000 mm of the record, ok; `dis_kanat.step` 1 solid, 8174.9 mm³ (-0.00 against the record), extents within 0.000 mm of the record, ok; `gobek.step` 1 solid, 67387.2 mm³ (+0.00 against the record), extents within 0.000 mm of the record, ok; `rotor_acik.step` 15 solids, 181979.8 mm³ (-27.71 against the record), length within 0.000 mm of the rotor diameter, ok; `rotor_katli.step` 15 solids, 181979.8 mm³ (-27.71 against the record), extents in the private package, ok.

**Can it be put together.** The short joint (stubs of 12 and 15 mm), nominal solids, no pivot in the hole, moved outboard along the span (hinge frame v) in 19 steps from 0.25 to 45 mm. Open pose: overlap of up to 1.63 mm³ at the steps 0.25, 0.5, 1, 1.5, 2, 2.5, 3 mm (the stop tail rides onto its own wall), clear at 3.5 mm and  Folded pose: clear at every step. The blade therefore goes in and comes out folded. The numbered assembly and disassembly sequence, the parts list with provisional sizes and sources, and what each step was checked against are in [assembly/MONTAJ.md](assembly/MONTAJ.md) (Turkish).

**Pivot S5 (provisional sizes: nothing purchased or measured).** Sleeve Ø8 / bore 5.1, length 6.25 mm = measured knuckle thickness + 0.15 mm (largest 0.35 mm); in holes of 8.2 mm; the sleeve is the pin: both blades turn on it; its length, not the screw's torque, sets the axial play. Flat seat ring: radius 6.5 mm, cove 1 mm.

| Washer | Size source | Play on the M5 screw [mm] | Rim inside the flat ring, centred / off centre [mm] | On the sleeve's end, centred / least [mm] | Under the thin nut, centred / least [mm] | Screw | Stands above the head-side / nut-side face [mm] | Reading |
|---|---|---|---|---|---|---|---|---|
| 5.3 x 12 x 1.0 (reference of the model) | not confirmed | 0.15 | 0.50 / 0.35 | 1.35 / 1.20 | 1.35 / 1.20 | M5 × 12 | 3.75 / 4.90 | fits as drawn; its size is not confirmed on a sheet or a part |
| 5.3 x 10 x 1.0 (DIN 125 A / ISO 7089, M5) | not confirmed | 0.15 | 1.50 / 1.35 | 1.35 / 1.20 | 1.35 / 1.20 | M5 × 12 | 3.75 / 4.90 | candidate with conditions: see findings; its size is not confirmed on a sheet or a part: it reaches only 0.90 mm beyond the pin hole: the retaining ring on the cheek is that narrow (the 12 mm washers reach 1.90 mm) |
| 6.4 x 12 x 1.6 (Bossard BN 715, DIN 125 A, M6) | read on a sheet | 0.70 | 0.50 / -0.20 | 0.80 / 0.10 | 0.80 / 0.10 | M5 × 14 | 4.35 / 6.30 | candidate with conditions: see findings: off centre by its bore play (0.70 mm) the rim leaves the flat ring by 0.20 mm and climbs the cove: it must be centred within 0.50 mm when the screw is tightened; off centre it bears on the sleeve's end over 0.10 mm on one side (nominal 0.80 mm); the thin nut's flats cover its bore by 0.80 mm (centred) and 0.10 mm (off centre): a wider nut or a second, smaller washer under the nut would be needed; needs a screw of 12.9 mm under the head: 14 mm is not a preferred length everywhere; 16 mm leaves 3.9 mm beyond the nut |

Sources: *5.3 x 12 x 1.0 (reference of the model)*: no standard and no catalogue source confirmed: DIN 125 A / ISO 7089 for M5 is 5.3 x 10 x 1.0 (below). Whether a 12 mm washer with a 5.3 bore can be bought is open. *5.3 x 10 x 1.0 (DIN 125 A / ISO 7089, M5)*: standard sizes from memory of the standard; not read from a sheet on this date. *6.4 x 12 x 1.6 (Bossard BN 715, DIN 125 A, M6)*: Bossard sheet B6_BN715 (https://www.tme.eu/Document/0c32a32bb5cff9506416351ed83b0f63/B6_BN715.pdf), read 2026-12-05: BN 715, DIN 125 A, ~ISO 7089, flat washers without chamfer, steel 140 HV, zinc plated blue; article 1761773 for thread M6: d1 6.4, d2 12, s 1.6. The sheet gives no tolerances.

What stays open: no part purchased or measured; washer and sleeve sizes to be confirmed on the parts in hand; that the nut stays tight (thread lock or a prevailing-torque nut, which is taller) is not assessed; the sleeve is cut or selected to the MEASURED knuckle thickness: the printed thickness decides the play; a fused ring on the pin (the contact model) against a clamped washer (the hardware): the model's ring stands for the washer clamped on the sleeve's end, which is one body with the sleeve only while the screw is tight.

## 6. The tensile-assessment defect and its correction

Until 2026-12-04 a run's governing tensile figure came from `clevis_kit.fe_demands over clevis_kit.FE_ZONES`, a fixed list that leaves out `cheek_root_outer_fibre`, `clevis_part`, `tail_at_wall`, `tongue_hole`, `tongue_part`: a positive tension there never reached the governing figure. `rotor_fe.demands` counts every zone of a run's stress record except the two it names with a reason (`tongue_coupling_region`: the blade stub's end where the load is coupled in (point loads on sixty nodes): a load introduction, not a joint stress; `pin`: a steel pin: judged by its section resultants, not by the printed bodies' allowables. A printed pin is NOT left out: its across-layer tension is a criterion of its own), returns the excluded zones with their peaks, and makes missing or malformed data *not assessed*, never a pass (`rotor_fe.utilisation` raises on an empty demand). Regressions: `tests/prototype/test_rotor_fe.py` (the omitted tongue-hole peak governs; an unlisted zone is counted; incomplete data is not a pass) and `tests/ui/test_prototype_ui.py` (the kit page shows the full-coverage figure beside the earlier one).

Read again with both rules: 108 judged runs of the stored solutions; the governing figure changes in 71, 16 move from at most 1.00 to above 1.00 with the safety factor, 46 are above 1.00 now. For the seat revision of 2026-12-04 the governing figure is 0.89 on the base mesh and 1.14 to 1.155 at the finest level solved, at the tongue hole's wall, still rising: **the published 0.69 and 0.81–0.82 do not support a below-limit statement. These peaks are unconverged contact peaks: neither a reliable failure prediction nor a reliable margin.** Old and new figures of every run are in [TENSILE_COVERAGE_CORRECTION.md](TENSILE_COVERAGE_CORRECTION.md); the seat record's summaries and decision text are corrected in place with the date, the three older records carry a dated notice, and no stored solution, issued kit or kit prediction was changed. The kits' own aggregation (`clevis_kit.fe_demands`) is left as it is because the issued kits' files are tied to it; the *Prototip* page now shows the full-coverage figure beside it.

## 7. The short specimen of the selected design (A1)

**It is the rotor's joint.** Inside the knuckle (a cylinder about the pin axis, 1 mm wider than the joint's wall radius and 40 mm long: the knuckle; fixtures and cut ends lie outside) every sampled point of the specimen's two parts lies on the full rotor's parts (largest distance 0.006 mm); of the rotor's surface points 94.4 % (clevis) and 99.2 % (tongue) lie on the specimen. The rest are up to 4.44 mm (clevis) and 1.15 mm (tongue) off it, and every one of them lies beyond the plane of the specimen's print flat (the plane 1.5 mm inside the fold-side edge that `clevis.specimen` cuts; checked point by point): the flat is the difference. It is also why the printed specimen folds further than the rotor (CAD sweep 97.7° against 87°): the specimen's fold end is not the rotor's.

**It is the reference's joint to 0.031 mm.** Against the seat revision's specimen (`SB-h231-p8-t20-c18-fwd55-r73-rf2-s13`): 97.1 % or more of the surface points within 0.01 mm, the rest on the skin (the blend law between the same stations). Hole, slot, tongue, seats and stop are the same solids.

**Print poses compared in the slicer** (Bambu Studio 02.09.02.62, command line of the Windows portable build; GUI not run; reference slicing only: nothing printed, nothing measured; not the operator's print; projects, poses and renderings are kept in the owner-private package). Recommended: tongue `T1ba` (pose `edge_u_neg`, layer axis -u), clevis `C0b0` (pose `edge_u_pos`, layer axis +u); checks of the recommended set: all pass.

Requirements of the recommended set (23 rows: functional surfaces on their own layers or the bed, no brim or support in the slot or the bores, no slicer warning, projects reopen equal): 23 pass, 0 fail. Open points, measured and **not** met:

| Part | Open point | Value | Limit |
|---|---|---|---|
| tongue | tail root fillet, other side: share of its area not on its own layers or the bed | 79.323 % of the surface area | <= 5 |
| tongue | first layer: model bead area as a share of the reference pose's | 9.757 % of the reference pose | >= 50 |
| tongue | pin hole: unsupported span of the layer that closes the bore crown | 1.15 mm | == 0 |
| clevis | pin hole, cheek +w: unsupported span of the layer that closes the bore crown | 2.25 mm | == 0 |
| clevis | pin hole, cheek -w: unsupported span of the layer that closes the bore crown | 2.25 mm | == 0 |

What the tongue's pose costs against the reference pose: first-layer model area 50.2 → 4.9 mm² (it stands on support and brim: whether it stays on the plate is a physical question), support 352 → 408 mm, time 41.5 → 44.1 min. The clevis loses its brim (991 → 0 mm of brim path). A flat tongue (layer axis along the pin) makes flank, roots and bore vertical walls but puts one whole sliding face on support interface and changes the material axis; it is kept as the named alternative, not saved as a project.

Unresolved: (1) bore crown: the bores of both parts stay horizontal; the layer that closes the crown spans 2.25 mm over air (clevis) and 1.15 mm (tongue). No rule set examined here closes it without support inside the bore; a teardrop is a geometry change and was not applied (2) loop seams stay on the bores (section 5); seam position 'back' moves them but not off every functional surface (3) tail root fillet, other side: 4.22 of 5.32 mm2 over support or air in the recommended tongue pose (as is the flank on that side) (4) first layer of the recommended tongue pose: 4.9 mm2 of model bead beside 732 mm2 of support (reference pose 50.2 mm2); whether it stays on the plate is a physical question (5) stair steps on the two stop faces (22 deg from the bed plane in an edge pose) are part of the pose; only a flat tongue pose makes its flank a vertical wall (6) the clevis stop wall keeps its stair steps (22 deg from the bed plane) in its pose (7) the clevis without brim: whether its first layer holds without a brim is a physical question (the slicer's own automatic brim rule also makes none for it) (8) nothing was printed: surface finish, support release, seam bumps, sag at the crown, warping and fit are not known

Not determined: (1) candidate T0z (support top Z distance 0.1): the support layers leave the 0.2 mm grid, the raster tests assume one grid; only the slicer's own numbers are given for it (2) what the flank of the tail away from the working flank does in service: it is reported but not counted as a functional surface (3) a raft, a tilted pose (bed normal not along u or w) and support blockers / enforcers or brim ears placed by hand were not examined (the last two need the GUI) (4) the Bambu Studio GUI was not run: the saved projects were written and re-read by the command line only

**Package** (owner-private, `outputs/private/profile_assembly_20261205/specimen_A1/`): 77 files listed with size and SHA-256 in [specimen/package_manifest.json](specimen/package_manifest.json); STEP files reopened: 8, projects: 2, not reopened: none. Status: design draft: not sliced by the operator, not printed, not measured.

Documents for the operator (Turkish): [specimen/BASLANGIC.md](specimen/BASLANGIC.md), [specimen/OPERATOR_NOTU.md](specimen/OPERATOR_NOTU.md), [specimen/OLCUM_FORMU.md](specimen/OLCUM_FORMU.md). The first physical experiment under this task is unloaded assembly and measurement; the form's values are blank. Printed gauge pins are for fit observations only. No load step of CT4 and no speed of an earlier record is carried over.

## 8. Limits, identities and how to reproduce

**Limits of this record.**

- No contact solution of the alternatives or of the selected design (licence server down, section 4). The reference's
  tensile assessment is unresolved. No material-axis check for the recommended print pose beyond the statement that
  its layer axis is the solved one.
- The profile is an inferred reconstruction from a station table and two named section families, scaled ×2. It is
  not the manufacturer's CAD and not a measured blade; the thickened zone is not the source profile.
- A thickness ripple remains past the hole (the scale rises by about 3 % before it falls): a short curvature reversal
  of the size of the blend-end curvature, in every alternative. One scale over the knuckle's three stations would
  remove it; not done here. The smoothness figures are properties of the defined thickness law; the solids were
  checked against it at twenty radii, not by a curvature measurement of the skin.
- Published and private: absolute thickness scales, the reference's blend lengths, the thickened span, slopes and
  curvatures in millimetres and the blade parts' extents would give the source blade's chord or thickness at a
  station back, so this record publishes ratios to the reference and joint dimensions only. The rotor's open and
  packed envelope was published here until 2026-12-08 and is now private as well: the packed length is twice the
  hinge radius plus the joint's wall radius, and the wall radius is a published fraction of the chord. The earlier
  commits of this branch still hold those sizes
  ([privacy audit](../joint_continuity_20261208/PRIVACY_AUDIT.md)).
- Aerodynamics: strip model with each design's own zone-section polars at equal thrust. Slots, gaps, hardware, the
  recess beside the cheeks and three-dimensional flow are not modelled. The inner 30 % of the span is cut out of the
  model. The four designs differ by less than this model resolves.
- Motion: rigid nominal solids. The fold of the full blades is checked at 1° steps against the blade's own inner
  body; the rest of the rotor by a reach bound, not by a sweep of both blades. Folding with play was **not** repeated
  for this design (the seat record's played-motion result belongs to the reference solids and is not carried over).
- The insertion path was checked in two poses only (open and folded 87°), at nineteen steps from 0.25 to 45 mm,
  without play and without print deviation.
- Hardware: every size is provisional; one washer size was read on its supplier's sheet, the others not. The hub is
  a placeholder. The screw head and the nut are simplified solids in the native assembly.
- SolidWorks: the three printed parts are STEP imports without feature history; their mass is an override (volume ×
  1.24 g/cm³) because an assembly weighs an imported body at 1.0 g/cm³ whatever density the part carries. Zebra and
  curvature captures are images, not measurements.
- The reference R0's solids of this record were built while the cosine blend was written in a reordered form, one
  floating-point rounding away from the issued expression (found by the full test run: a boolean of two nearly
  coincident skins failed; the issued expression is restored). Its numbers are unaffected at the precision shown;
  its private STEP files are not byte-identical to a rebuild. A1, A2 and A3 use the quintic law and are unaffected.
- Slicing is a reference process on one machine profile; it is not the operator's print. The bore crown still closes
  over air in the recommended poses (the bores stay horizontal).

**Independent review.** A separate read-only reviewer went through the change set and this record before the commit
and reported fourteen findings; all were acted on. The consequential ones: a failed solver launch was labelled
"solved" in `alternatives.json`; the reasons against A3 quoted differences to R0 as differences to A1; other figures
of the kits' fixed zone list were still shown on the *Prototip* page without the correction; two older decision texts
had no notice; a stress record without the tongue-hole zone read as complete and a printed pin was left out of the
new aggregation; and several published profile numbers would have given the source blade's chord back. The fixes
were checked by the tests named in section 6, by regenerating every file of this record, and by reading the
regenerated texts; **they were not put before the reviewer a second time**.

**Identities.**

| What | Identity |
|---|---|
| Parent blade (printable, 660.4 mm) | design `8ff358768791` |
| R0: reference joint | joint `caa56bd87fed`, specimen `6006afcf0fb5` |
| A1: selected joint | joint `cbc37af2a650`, specimen `6fad3dcae61f` |
| A2 | joint `6a60e7ac950d` |
| A3 | joint `873bc5685ae0` |
| Source file | SHA-256 `2972e1b99215…` (private) |

Hashes of the private CAD, STEP, STL and slicer files are in `assembly/solidworks_A1.json`, `step_reopen.json`,
`correspondence.json`, `specimen/package_manifest.json` and the slicing summary. A hash names content; it says
nothing about truth.

**Reproduce** (repository root; the private source files must be present):

```bash
T=reports/prototype_13in_20261118/profile_assembly_20261205/tools
./venv/bin/python $T/design.py profile                    # sections, blend laws, private station tables
./venv/bin/python $T/design.py solids A1 --workers 3      # solids, mass, loads, skin check, fold, STEP (about an hour)
./venv/bin/python $T/design.py aero A1 --workers 8        # zone polars (a copy of the private store) and equal thrust
./venv/bin/python $T/design.py specimen A1                # the short joint and its load case
./venv/bin/python $T/table.py && ./venv/bin/python $T/hardware.py A1
./venv/bin/python $T/correspondence.py A1 && ./venv/bin/python $T/insertion.py A1
python $T/sw_assembly.py --key A1                         # Windows Python with pywin32; SolidWorks 2023
python $T/sw_summary.py A1 R0 && ./venv/bin/python $T/step_check.py A1
./venv/bin/python $T/specimen_package.py A1 geometry      # then the slicing pipeline, then: specimen_package.py A1 verify
./venv/bin/python $T/coverage.py && python $T/correction_notices.py && python $T/write_report.py
```
