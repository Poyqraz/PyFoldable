# Profile, assembly and the complete fold cycle: revision B3 of the 660.4 mm rotor (2026-12-05/06)

**Status: design model and calculations. Nothing was printed, bought, measured, loaded or run on a motor for this
record. `physical_qualification` is false throughout.** A1 (joint `cbc37af2a650`), the provisional selection of
`profile_assembly_20261205`, stays frozen as it was issued; this record builds revisions from it and selects **B3**
(`SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-env36-s14-fl8`, joint `97581ea68d7a`).

Source-derived geometry (station tables, section plots, absolute thickness scales, blade STEP and SolidWorks files, the
specimen package, and since 2026-12-08 the open and packed extents of the rotor) is owner-private and not in the
repository. Public files here carry ratios to the reference, designer-set values, masses, loads and hashes.

| File | What it holds |
|---|---|
| [`TABLES_B3.md`](TABLES_B3.md) | every table of B3, written from the JSON files (`tools/tables.py`) |
| [`DYNAMICS.md`](DYNAMICS.md) | the fold-cycle model: equations, frames, assumptions, results, checks |
| [`assembly/MONTAJ.md`](assembly/MONTAJ.md) | parts list, assembly order and the SolidWorks package (Turkish) |
| [`specimen/`](specimen/) | start sheet, operator note and unloaded measurement form of the B3 specimen (Turkish) |
| [`ct4_second_print/`](ct4_second_print/) | the second CT4 print: observation record, hypotheses, bench form |
| `alternatives.json`, `profile_summary.json`, `brep_skin.json` | R0, A1 and B1 to B5 compared; the exported skin checked |
| `fold_limit_*.json`, `envelope_*.json`, `candidates/*/motion.json` | fold end, packed envelope, fold with play |
| `cycle_*.json`, `fig_cycle_*.png`, `trajectory_B3_*.csv` | fold-cycle runs, figures, two trajectories for CAD playback |
| `hub_B3.json`, `candidates/*/fe_summary.json`, `slicer_summary_B3.json` | hub and root, contact solutions, slicing study |

## 1. What changed physically from A1 to B3

| Feature | A1 | B3 | Why |
|---|---|---|---|
| Thickness law over the knuckle | two eased steps (quintic) with a plateau between the stations | one ramp through the knuckle stations (`blend="envelope"`), zero slope and curvature where the zone meets the blade | the ripple past the hole |
| Steepest spanwise thickness change / R0's | 0.836 | 0.786 | |
| Largest spanwise curvature of the thickness / R0's | 0.561 | 0.488 | |
| Curvature jump at the blend ends / R0's | 0.0085 | 0.0059 | |
| Camber line, pitch, chord, stacking | the parent's | the parent's (thickness scaled about the camber line) | the deployed blade is the same aerofoil family |
| Seat rings for the pivot | Ø13 | Ø14 | the Ø12 washer stays on the flat ring in every position of its float |
| Cheeks' slot faces | whole face | annular land Ø16.2 around the pin (153 mm² a side), 0.15 mm set back outside it | a designated rubbing face; the slot mouth and the stop side no longer guide the tongue |
| Pivot hardware | S5, sizes provisional | S5C, sizes read on standard and catalogue pages | a buildable stack |
| Hub | placeholder disc | split hub clamping a collared root shank on each inner blade | a load path that exists |
| Hole Ø8.2, tongue 2.0, cheeks 1.8, knuckle 6.1, stop tail, fold direction | — | unchanged | |
| Rotor mass (blades and placeholder hub, generator) | 237.6 g | 236.4 g | |
| Outer blade | 10.12 g | 10.05 g | |

The matched aerodynamic comparison (strip model, section polars of the thickened sections) gives the same power as A1
within 0.02 %: 1.9 % above the parent at 6 m/s and 2.9 N, 1.0 % above at 8 m/s and 4.3 N, 1.3 % below at 8 m/s and
7.4 N. The 4 m/s point is not covered by the polars.

## 2. The alternatives and what each showed

| Key | What | Cause it addresses | Result | Verdict |
|---|---|---|---|---|
| B1 | A1 with the envelope law, blends 36 and 26 mm | ripple of the thickness past the hole | slope ×0.94 and curvature ×0.87 of A1's; same mass within 0.2 g | adopted into B3 |
| B2 | envelope law on a shorter zone, 28 and 18 mm | extent of the thickened zone (localized reinforcement) | 1.9 g lighter than A1, but slope ×1.03 and curvature ×0.80 of R0's: steeper than A1 | not selected |
| B3 | B1 with Ø14 seats, face lands, S5C | assembly: washer float, rubbing faces | below | **selected** |
| B4 | B3 with the outer blade's fold-side shoulder corner cut back 10° | fold travel | first contact moves from 86.70° to 87.05°: +0.35° (§4) | not selected |
| B5 | B3 with 0.25 mm chamfers at the hole entries | the stress peak at the tongue hole's wall | specimen built and solved, rotor solids not built: the governing demand at the tongue hole is 22 % lower on the base mesh and 33 % lower at the refined level than B3's, and no longer rises with refinement (uncounted runs, §7) | **indicated as the next change**, not yet evidence |

## 3. The deployed surface as exported

The law is smooth and the built solids lie within 0.0025 mm of the defined sections (defined section points against
the solid's faces, no tessellation). Neither shows that the exported B-rep is smooth between the sections, so the STEP
bodies were read back and cut by rays along the pin axis on three spanwise lines at mid chord (`tools/brep_skin.py`,
0.25 mm steps over 150 mm of span). Outside the wall radius the skin is the lofted aerofoil with its blends; inside
it the outer surface is made of designed faces, which are counted and not judged as skin.

| Blade and blends, exported skin | R0 | A1 | B3 |
|---|---|---|---|
| Steepest thickness change along the span / R0's | 1 | 0.84 | 0.79 |
| Largest second difference of the thickness / R0's | 1 | 0.48 to 0.53 | 0.42 to 0.46 |
| Largest turn of the upper skin's normal between stations / R0's | 1 | 0.48 to 0.61 | 0.43 to 0.56 |
| Kink ratio (second difference at the step over that at twice the step: 1 smooth, 2 tangent break, 4 step) | 1.011 to 1.017 | 1.005 to 1.011 | 1.002 to 1.004 |
| Steps over 0.5 mm | none | none | none |

On these lines the exported skin of blade and blends has **no tangent break and no step at 0.25 mm resolution** in
any of the three designs, and B3's is smoother than A1's by the factors the law promised (the slope ratio 0.785 to
0.786 against 0.786 from the law). Inside the knuckle each design has one step on the line 7 mm behind the pin
(ratio 3.97), the same designed edge in R0, A1 and B3; the other two lines are smooth there (1.00 to 1.02).

This is three lines per design at one step size and its double, not a curvature map of every face, and it reads the
generator's STEP export, not a file re-exported by SolidWorks.

## 4. Fold end, more travel and the packed envelope

**"87° clear" resolved.** The 1° sweep called 87° clear and 88° contact. Bisection on the common volume of the nominal
solids (noise floor 10⁻⁶ mm³) puts first contact at **86.70°** for A1 and for B3. No volume is ignored: below 86.696°
the common volume is zero, above it grows from 1.6 × 10⁻⁶ mm³. The independent figures of the task (86° 0 mm³, 87°
0.005 mm³, 88° 0.15 mm³) agree with this curve.

**What touches.** The outer blade's lower skin beside its fold-side shoulder meets the inner blade's fold-side edge,
in the −w cheek layer, at the wall radius. It is a skin on an edge, not a stop face: **this joint has no designed
fold-end stop.** The tail's pocket runs 8° past the law's travel and holds no clevis material at that end.

**Clearance requirement.** A common volume below a threshold is not a manufacturing clearance. Stated requirement:
0.5 mm along the path of the contact point (about 0.2 mm of print deviation on each part plus 0.1 mm; nothing
measured). The fold angle that leaves it is in the owner-private record (beside the clearance it would give the
joint's wall radius). A fold-end stop that engages at or before that angle is an open design item; nothing in B3
provides it.

**More travel.** The first contact is not the shoulder's corner but a point about 9° along the shoulder from it, where
the section has become thick enough to reach the cheek layer. Cutting the corner back by 10° (B4) therefore buys
0.35°. Ten more degrees of fold need about 19° of the shoulder arc cut away at the outer blade's root, on its
leading-edge side.

**Is more fold useful?** Not for the packed envelope. With both outer blades folded alike the packed length is the
same from 80° to 120° (it is set by the inner blades and knuckles) and the radius about the rotor axis is the same
from 87° to 120°. Against the same bodies at 87° (`envelope_B3.json`):

| Fold | Length | Width | Height | Plan area |
|---|---|---|---|---|
| 97° | unchanged | +0.18 % | +2.37 % | unchanged |
| 107° | unchanged | −2.00 % | +3.27 % | unchanged |
| 120° | unchanged | private | private | smaller |
| 140° | changed | private | private | smaller |

+10° and +20° change the width by +0.2 and −2.0 % and the length by nothing. Only folds of 120° and more shrink the
plan area, and those need the outer blade to pass through the inner one. Against the surface and strength priorities the
travel stays at the present fold end.

The sizes themselves (length, width, height, radius about the axis, and every ratio to the open rotor or to a far
what-if fold) are in the private engineering package since 2026-12-08: the packed length is twice the hinge radius
plus the joint's wall radius, and the wall radius is a published fraction of the source blade's chord, so a packed
size gives that chord back. Earlier commits of this branch still hold them
([privacy audit](../joint_continuity_20261208/PRIVACY_AUDIT.md)).

**Fold with play** (`tools/played.py`, `candidates/<B3>/motion.json`; the seat record's motion tool on B3's joint with
the S5C pivot). 81 combined play poses (axial float, rocking about both axes, their corners, each alone and with the
sleeve's in-plane float in eight directions), each sampled at fourteen fold angles: 1476 states, none unresolved, no
failed Boolean counted as a pass. Every pose is clear at every sampled angle from 15° to 86°; 87° is passable only
with part of the float given up (by the bisection the nominal solids already touch at 86.70°); no pose binds on the
way. The tongue stays at least 1.8 mm from a washer in every pose and stack position. Both blades and asymmetric
sequences: a folding outer blade with its play cannot reach the hub, the other blade or the other blade's hardware
(every body out of reach; the reach and its margins are private), so the two blades' fold sequences do not interact; that is a reach bound, not a swept
solid of both blades together. Tool access to the screw head and the nut is free open and folded. The run was made
with the generator as it stood before the review's fixes (validation, documentation and the specimen's guard; the
joint's own construction is unchanged), and its record names that file's hash. Rigid nominal solids at sampled
states: not a proof over a continuous range and not a measured part.

## 5. Opening, seating, release and closing

[`DYNAMICS.md`](DYNAMICS.md). In short, under prescribed speed histories and assumed friction (0.2 to 0.6 static):

- the blade opens and seats in all 54 runs of the friction matrix; impact energy at the open stop 4 to 84 mJ,
  falling with the ramp time;
- nothing releases a seated blade at steady speed;
- closing happens only through the angular-acceleration torque of the rundown: 8 of 9 states end folded for a 0.3 s
  or 1 s rundown, 1 of 9 for 10 s, and every closing depends on the blade being captured at the fold end;
- a return spring of about 3 N·mm at the folded stop and at most about 0.3 N·mm per degree opens, seats and closes in
  all 54 runs with the spring, but three of nine friction and contact states have no static window in which a spring
  both closes at rest and seats at speed. No spring is drawn.

The planar formula overstates the seating torque by 12 %: the tilted hinge axis matters.

## 6. Pivot, hub and assembly

**Pivot S5C.** Sleeve Ø8.0 × Ø5.6 (longer than the knuckle by 0.15 to 0.35 mm), two washers 5.3 × 12 × 1.0
(NF E 25-513), ISO 7380-1 M5 × 12 button screw, ISO 4035 thin nut with thread lock. Tightening closes a metal stack
(head, washer, sleeve, washer, nut); the printed cheeks are not clamped. The washer centres on the screw, the screw in
the sleeve, the sleeve in the hole: the three clearances add up to 0.55 mm at nominal sizes and 0.81 mm with the
screw at its smallest major diameter and the washer's bore at its upper limit, and the Ø14 seat ring then leaves 0.45
and 0.19 mm of flat outside the washer's rim. The washer is not centred by hand. On the side it shifts to, the
washer's hole reaches past the sleeve's bore by 0.30 to 0.65 mm, so 0.90 to 0.55 mm of the sleeve's 1.2 mm end ring
bear on it there. The 6.4 × 12 × 1.6 washer for M6 is not used. **Not in these sums:** the sleeve's own outer
diameter and length tolerance (ISO 2768-m by its catalogue page; of the order of the 0.2 mm window its length has to
hit, so the sleeve is selected or dressed to the measured knuckle), the printed hole, and the sleeve's bore. The
screw's smallest major diameter (4.826 mm) is from memory of ISO 965, not read on a source. Sizes and sources:
`TABLES_B3.md`.

**Hub and root.** Each inner blade gets a round root shank Ø16 with a Ø22 collar and an anti-rotation flat; a hub
Ø66 × 24 split on the plane through both shank axes clamps them with four M4 screws on a Ø54 circle. The two shank
axes do not lie on one diameter (each is at mid chord of its blade root), so the screw pattern is turned to where a
screw passes clear of both roots: the first pattern put two clamp screws through a blade root and two motor holes
through a shank, which a screw-path check added after the review found; with the present pattern every path is clear
(0 mm³). One piece of hub and both inner
blades would be 462 mm long against a 256 mm bed. The centrifugal force of one blade (414 N at the candidate's own
speed, 594 N at the allowance speed) goes through the collar's shoulder: 2.6 to 3.7 MPa bearing, 3.8 to 6.1 MPa in
the shank (tension and bending), utilisation 0.19 to 0.31 in plane and 0.38 to 0.61 across the layers with the
safety factor of 2. Overlap of root, blades and hub halves: 0 mm³. **The motor interface is a set of parameters**
(shaft bore 8, four M3 on Ø25), not a design: the motor is not known and no shaft fit is qualified. Hand calculations
on nominal sections; no contact solution of the socket.

**SolidWorks** (`assembly/MONTAJ.md`, `assembly/solidworks_B3.json`; SOLIDWORKS 2023 by COM automation,
`tools/sw_rotor.py`). `rotor.SLDASM` with 24 named components: the two hub halves, two inner blades with their root
shanks and two outer blades as STEP imports saved as native parts (**imported bodies without feature history, labelled
so**; the parametric source is the repository generator), and the S5C pivots and the four M4 clamp screws and nuts as
native feature parts. Nothing is fixed: the hub turns on the shaft axis, each outer blade on its pin axis; the second
blade is the first turned 180°. Configurations open, both folded, one folded, free, exploded in service order,
service (upper hub half and clamp screws hidden) and a dynamics configuration with the shaft and both fold angles
free. Reopened with no rebuild error.

- Interference detection: none in any of the seven configurations. The first hub pattern showed 28 mm³ of each of two
  clamp screws inside a blade root; with the turned pattern it is zero.
- Fold end: SolidWorks finds the outer blade in the inner one at 87.0° (0.010 mm³), 86.9° and 86.8°, and clear at
  86.7°, which is where the folded configurations stand. It agrees with the bisection (86.70°) by another route.
- Rotor 270.2 g (hub, blades and hardware as modelled), centre of mass on the axis, inertia about the shaft
  4.86 × 10⁻³ kg·m² open and 4.58 × 10⁻³ folded; one blade folded shifts the centre of mass by 1.4 mm (380 g·mm, the
  cycle model's 381). The envelope SolidWorks reads, open and folded, is in the private package (section 4 says why).
- **Motion Analysis is licensed and was run**: 1750 rpm in 1 s, 1 s hold, 3 s rundown, blades released at 60°, a
  frictionless pin and declared (not measured) contact values at the stop. Both blades reach the open stop at 0.06 s,
  stay on it at speed, pass 5° of fold when the hub has slowed to about 163 rpm and are folded at 86.7° at 4.98 s.
  The fold-cycle model's balance point for a frictionless pin on that rundown is about 240 rpm, and its friction
  cases leave the stop between 99 and 201 rpm: the same sequence, read with a different criterion. Neither is a
  measurement and neither calibrates the other.
- The two calculated trajectories (`trajectory_B3_*.csv`) are replayed in the dynamics configuration, every frame
  labelled as a replay of a calculated curve.

## 7. Structure

**Contact model** (the short joint of each design under the rotor load case of that design: its own masses, the S5C
stack by contact, print axes of the recommended poses; safety factor 2; exploratory allowables 40 MPa in the layer
plane and 20 MPa across the layers). The solver's licence was checked once: the vendor daemon runs again (restarted
2026-12-05 22:29), solves ran, nothing was bypassed and no administrator action is needed now.

| Design | Run | Counted | Governing demand | Utilisation with the safety factor |
|---|---|---|---|---|
| A1 | base mesh | yes | tension across the layers at the tongue hole's wall, 9.0 MPa | 0.90 |
| A1 | contact regions at 0.6 mm | yes | the same, 10.5 MPa | 1.05 |
| A1 | contact regions at 0.4 mm | **no** | the same, 12.0 MPa | 1.20 (not evidence) |
| B3 | base mesh | **no** | the same, 9.7 MPa | 0.97 (not evidence) |
| B3 | contact regions at 0.6 mm | **no** | the same, 11.2 MPa | 1.12 (not evidence) |
| B5 | base mesh | **no** | the same, 7.6 MPa | 0.76 (not evidence) |
| B5 | contact regions at 0.6 mm | **no** | the same, 7.6 MPa | 0.76 (not evidence) |

- **A1 has contact solutions of its own now** (it had none). The governing demand is where the reference's was:
  tension across the layers at the tongue hole's wall. It rises with every refinement and passes the exploratory limit
  at the second level: **an unconverged contact peak, neither a failure prediction nor a margin.** Two counted levels
  are not a mesh study.
- **B3 has no counted contact solution.** The solver converged in every load step of both runs, but the balance of
  applied and reacted moment about the span axis misses its tolerance: 8.0 and 10.0 N·mm against 7.4 N·mm. The
  evidence contract therefore does not count them, and the tolerance was not loosened. A1's three runs show the same
  quantity drifting with refinement (5.6, 6.5 and 8.6 N·mm against 7.5), which is why its third level is not counted
  either: this belongs to how the load is coupled into the stub and has to be settled in the model before finer
  levels can count.
- The uncounted B3 figures are 7 to 8 % above A1's at like levels. B3's specimen tongue lacks its trailing-edge wedge
  (4.3 % of its volume, the far-edge print flat) and its load tab sits on the other side; neither effect was
  separated. **B3 is not shown to be stronger than A1 at the tongue hole.** The envelope law, the seats and the lands
  were not meant to change that demand and did not.
- **What a relief at the hole does (B5 against B3, one variable).** B5 is B3 with 0.25 mm chamfers at the hole
  entries, in the same specimen layout, under the same load, with the same uncounted load balance. Its governing
  demand is 7.6 MPa on both meshes against B3's 9.7 and 11.2 MPa, and tension in the layer plane falls from 15.3 to
  13.8 MPa. The peak that rises with refinement in A1 and B3 sits on the sharp rim where the tilted sleeve meets the
  bore's edge; with the rim eased it is lower and stays put over these two levels. This is an indication from
  uncounted runs, not a margin: it makes the chamfer the first structural change to carry forward, and it has to be
  confirmed by counted solutions. Its cost is straight bore: 1.5 of 2.0 mm in the tongue, 1.55 of 1.8 mm in each cheek.
- Three earlier launches of B3 ended while the mesh was read (degenerate elements on seams of the tongue's flat
  face, §10). They are failed launches, not results.
- **Lands and tilt.** The lands guide the tongue's axial float. They do not take the couple across the pin: under
  tilt a rigid tongue meets the set-back face at the rim before it meets a land (total face clearance there 0.65 mm
  against 0.50 mm without lands, so up to 1.3 times the tilt play by geometry). In the contact model the load point
  moves 1.91 mm along the pin axis for B3 against 1.86 mm for A1. Whether a rim land should replace or join the pin
  land is open.

**Hand rows** (nominal sections, same allowables): cheek root 9.2 MPa in plane, 0.46 with the safety factor; the hub
and root checks are in §6. **Not assessed anywhere:** compression across the layers and shear on the layer plane (no
declared allowable), creep, fatigue, temperature, impact at either stop, measured material values.

The corrected tensile assessment of the earlier records stands (every stress zone of a run is covered; a printed pin
is a criterion of its own).

## 8. Specimen and the second CT4 print

**Second CT4 print** ([`ct4_second_print/`](ct4_second_print/)). Recorded as the owner stated it: the second print is
CT4 and it was moved by hand; no motor behaviour was observed. The five photographs named in the task were not found
on this machine (repository, WSL home, Downloads, Desktop, Pictures, Documents) and were not seen. Kit hash, fitted
pin, print settings, finishing and dimensions are unknown and are not filled from any other package. The note lists
six hypotheses for the resistance with the observation that would tell each apart, and a short Turkish bench form
(pin in each hole separately, retainer fitted and removed, where the motion gets difficult, rubbing faces, torque as
force × perpendicular lever arm, as-printed baseline then one intervention). It is not a test of A1 or B3.

**What it asks of the design**, and what B3 does: sliding faces designated (lands); no brim inside the slot; the
working stop flank on its own layers; a metal stack that does not clamp printed faces; bores measured in two
directions; clearances measured before any is changed. No gap was enlarged globally.

**B3 specimen** (`552b1e4e3037`). The short joint with its fixtures, the clevis on its fold-side edge flat as before.
New: the tongue part stands on a flat cut from its own far edge (along about 70 % of the part's length), so its
fold-side edge is the rotor's; the piece of the clevis that the clevis's flat cuts off is a separate **edge gauge** that lies
on that flat when the fold end is to be the rotor's (CAD: first contact 86.70° with the gauge; without it the
specimen's sweep is clear to 97.7° and in contact by 99°). The
first version of this layout measured the flat from the hinge station's trailing edge, missed the swept stub and
left the part standing on its tab alone; that was found in the slicing study and corrected.

**Slicing study** (`slicer_summary_B3.json`; Bambu Studio command line, reference profile; nothing printed). Three
poses each for clevis, tongue and gauge, 14 candidates, saved projects reopened unchanged. Recommended: clevis on its
edge flat without a brim; tongue on its own far-edge flat with normal support on the model's layer grid and a 3 mm
outer brim; gauge with its cut face down. All 39 requirement rows pass; 16 of 23 open-point rows do not meet their
limit and are named in `specimen/OPERATOR_NOTU.md`.

| Manufacturing problem of the A1 specimen | B3 specimen, as sliced |
|---|---|
| tongue stood on almost no flat (first layer about a twentieth of this one) | first-layer model area 89 % of the flat, about 21 times A1's; the volume centroid projects inside the footprint; support is no longer what keeps it upright |
| working stop flank and its root over support | on their own layers; no support path within 0.6 mm of them |
| brim inside the slot mouth | 0 mm of brim and of support between the slot faces (clevis without a brim) |
| support inside the pin hole | 0 mm with normal support; tree support puts 31 mm into the bore of this tongue and is not used |
| the other side of the tail over support | **still so** (the flank wholly, its root fillet 82 %): not reachable by settings, a geometry change |
| bore crowns closed over air | **still so**: 1.70 mm span on the tongue, 2.25 mm on the clevis; teardrop and reaming allowance looked at, not applied |
| stair steps on the 22° stop face | **still so**: 0.185 mm at 0.2 mm layers, 0.111 mm at 0.12 mm layers for 22 minutes more |

New costs of the far-edge flat: support stands beside both tongue faces (217 and 225 mm of support path within
0.6 mm; 0.2 % of the face areas are built over it) and 43 mm of brim runs along the edge of one face. The package
is ready for an **unloaded fit and measurement observation** as far as slicing can say; it is not a print
instruction and not a load test. The contact model's failed mesh inputs and unconverged run (§7) do not bear on
that; they bear on any load step, of which none is defined.

## 9. Limits

- Calculations and CAD only. No print, no measurement, no motor, no load.
- Friction is assumed in ranges. The speed histories are prescribed; there is no motor or controller model.
- Folded-blade aerodynamics, still air and windmilling are without data.
- No designed fold-end stop; no return spring drawn; the motor interface is parameters.
- Contact solutions are of the short joint under the rotor load case, with exploratory allowables. A value below an
  allowable is not convergence, and no mesh study of A1 or B3 has three counted levels (the reference R0's earlier
  series has).
- The independent review of this change set and what was fixed after it: `REVIEW.md`.

## 10. Reproduce

From the repository root, with the owner's private source files in place:

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/rev.py profile
    ./venv/bin/python .../tools/rev.py solids B3 --workers 3        (also specimen, aero; then: rev.py table)
    ./venv/bin/python .../tools/fold_limit.py B3 ; .../tools/envelope.py B3 ; .../tools/hub.py B3
    ./venv/bin/python .../tools/played.py B3 --workers 4
    ./venv/bin/python .../tools/cycle.py B3 ; .../tools/trajectory.py B3 rise1_fall1_shaft_vertical_no_spring
    ./venv/bin/python .../tools/brep_skin.py R0 A1 B3
    ./venv/bin/python .../tools/fe_merge.py <specimen name>         (then the contact model of rotor_loads_20261203)
    ./venv/bin/python .../tools/tables.py B3

`fe_merge.py` exists because the tongue's flat face carries seams from the generator's booleans that the mesher
turns into degenerate elements; it merges faces lying on one surface in an FE-only copy and moves nothing. Three
launches of B3's contact model ended at mesh input for that reason before it was written; they are kept as failed
launches and are not strength results.
