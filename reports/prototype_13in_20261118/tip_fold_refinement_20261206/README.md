# Distal tip and more fold travel: revision C1 of B3 (2026-12-06)

**Status: design model and calculations. Nothing was printed, bought, measured, loaded, run on a motor or sent for this
record. `physical_qualification` is false throughout.** B3 (`SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-env36-s14-fl8`,
joint `97581ea68d7a`, record `fold_dynamics_20261205`) and every issued kit stay as they are. This record refines B3 in
two places and nowhere else: the outer blade's tip, and the corner where the fold ends. The selected combination is
**C1** (`...-fl8-tip4-fs100`). It is a **geometric candidate**: no strength statement is made for it.

Source-derived geometry (section tables, tip plots in millimetres, the joint's radii and anything that gives them,
which since 2026-12-08 includes the packed rotor's sizes, blade
STEP and SolidWorks files, slicer projects) is owner-private and not in the repository. Public files carry angles,
ratios, volumes, masses, designer-set values and hashes.

| File | What it holds |
|---|---|
| [`KARAR.md`](KARAR.md) | the decision note (Turkish): why the tip looked like that, what changed, what it cost, what is open |
| [`COMPARISON.md`](COMPARISON.md), `comparison.json` | the comparison table, written from the JSON files (`tools/table.py`) |
| `tip_check.json` | the exported tips of B3, T1, T2 and C1 read back from their STEP solids |
| `relief_study.json`, `sections.json` | where the corner can give (distal, proximal, shared) and what a stop leaves of the section |
| `fold_end_<KEY>.json` | fold end of B3, the stops at 90, 95 and 100 deg, and C1, on the solids |
| `envelope_C1.json`, `dynamics_C1.json` | packed envelope by angle; representative fold-cycle cases, B3 against C1 |
| `candidates/*/motion.json`, `hub_C1.json` | C1 through its fold with play; the unchanged hub and root with C1's blades |
| `assembly/solidworks_C1.json`, `reimport_C1.json` | the native SolidWorks rotor of C1; its STEP re-exports imported again |
| `slicer_summary_C1.json` | slicing look at the stop's features and at both tips |
| [`REVIEW.md`](REVIEW.md) | the independent reviews and what was done about each finding |

Keys used below: **T1** B3 with the tip's numerical correction only; **T2** B3 with the printable tip finish; **F90, F95,
F100** B3 with a folded-position stop at that angle; **C1** T2's tip with F100's stop.

## 1. What was held fixed

Rotor diameter, hinge place and axis, fold direction, chord, twist and stacking inboard of 0.98 R, the S5C pivot and its
seats, the root, B3's thickness ramp and face lands, and the hub (used only as an obstacle). The deployed stop and the
moment that seats the blade on it are B3's: the new cut is on the other edge of the blade. No spring, controller, other
diameter, tilted hinge or new section family was looked at.

## 2. The tip

### 2.1 Why it had that shape

Two things made the tip of B3, and they are separate.

**The squared-off end is the planform.** The source table runs out to a point at the tip radius. The reconstruction stops
its stations at 0.98 R (`source_blade.OUTER_FRACTION`), as the project's template blades do, and holds that station's
chord, twist, leading-edge datum and section to the tip radius. The blade therefore ends on the full 0.98 R section
instead of the table's taper.

**The hook is the loft.** The outer blade was lofted through sections on an even grid about 3 mm apart. Past 0.98 R the
last three of them are the same held section, after a leading edge that sweeps back steeply. A spline surface through
that sequence overshoots: in the exported solid of B3 the leading edge leaves the held section by 0.77 mm outboard of the
last station, is already 0.30 mm off at that station, and reverses (0.14 mm back between cuts 0.25 mm apart). Inboard of
the last station it is within 0.06 mm at the stations. Its swing about the held section, to one side and then the
other, is 1.12 mm (`leading_edge_swing_about_the_held_section_mm`): the wave of about 1.1 mm in the owner's
check of the STEP file.

Causation was shown by a controlled change, not by the look of it: the same planform lofted so that the spline ends on
the last station and the held section continues as a ruled prism (`tip_loft="stations"`, T1) has no reversal and lies on
the held section to 0.012 mm. Nothing else differs between B3 and T1.

The wave is a numerical artefact. It is not a winglet, was not designed, changes with the section spacing, and no
aerodynamic property is claimed for it or against it.

### 2.2 The two alternatives

| | B3 | T1: numerical correction | T2: printable tip finish |
|---|---|---|---|
| Planform outboard of 0.98 R | held section | held section | the source table to the tip radius, chord brought to 4 mm at the tip |
| Outer loft | even grid, spline through the held sections | spline to the last station, then a prism | spline through the finish's stations |
| Leading edge runs one way to the tip | no (0.14 mm back) | yes | yes |
| Leading edge off the definition at the stations | 0.30 mm | 0.058 mm | 0.058 mm |
| Leading edge off the held section outboard of 0.98 R | 0.77 mm | 0.012 mm | no held section |
| Span whose edges move more than 0.10 mm against B3 | reference | 2.1 % of R | 2.2 % of R |
| Span whose edges move more than 0.02 mm | reference | 4.9 % of R | 4.9 % of R |
| Plan area of the outer 10 % of R / B3 | 1 | 0.998 | 0.952 |
| Outer blade mass against B3 | 0 | -0.003 g | -0.059 g |
| Outer blade inertia about the pin axis / B3 | 1 | 0.998 | 0.971 |
| Rotor polar inertia / B3 | 1 | 1.000 | 0.997 |
| One valid solid, every cut one closed section | yes | yes | yes |
| Every cut at least 1.15 mm high (the print rule's floor is 1.2 mm of thickness) | yes | yes | yes |
| The solid ends at the tip radius | yes | yes | yes |

Values from `tip_check.json`: each outer blade's exported STEP imported again and cut every 0.25 mm over the outer 10 %
of R, and at the planform's own stations. Each solid ends at the tip radius: the rotor diameter is unchanged. Between
stations T2's leading edge is up to 0.16 mm from a straight line between them: the curvature of a spline on a curved
outline, not a distance from a definition. T1's and T2's affected spans are equal at the 0.25 mm resolution of the cuts.

**T2's finish** (`PrintRule.min_chord_mm=4`, `outer_fraction=1`). Outboard of 0.98 R the planform follows the source
table to the tip radius. The table's own tip chord is too short to print, so the chord is lifted, by a quadratic in the
chord itself, to 4 mm at the tip radius (ten extrusion widths; the print rule's 1.2 mm thickness floor applies as
everywhere). The lift is zero with zero slope at 0.98 R, so the outline has no kink where the finish begins, the chord
falls all the way, and the added chord goes forward of the table's trailing edge, which stays where the table has it.
Stations more than half a grid step inboard of 0.98 R are the table's own and unchanged; the 0.98 R mark itself is
interpolated by the shape-preserving cubic where B3 used a straight line, which is why the edges move by 0.02 to
0.10 mm between 0.9515 R and 0.978 R. A floor longer than a chord inboard of 0.98 R, or more than half the taper it
finishes, is refused.

Two things were learned on the way and are now part of the rule. A first version floored only the last station; the
SolidWorks capture showed a small nub with an inside corner at the end. A second version kept the table's own rows as
stations, one of which lies 0.1 mm from the 0.98 R mark; the loft rang again further inboard, and the last sections,
1.5 mm apart and very different from one another, left a hollow and a lip at the end face. Both are the same mechanism
as the original hook: a spline loft through unevenly spaced or abruptly changing sections. The finish zone is therefore
set on an **even grid** of stations no more than 1 mm apart, every column taken from the table by shape-preserving
interpolation (`source_blade._fine_tip_rows`). On that grid the exported solid's leading edge, trailing edge and upper
surface have no turning point over the outer 4 % of R (`tip_check.json`, `turning_points_outboard_of_0.96_R`), and the
SolidWorks captures of the final C1 show no nub, step, flare, ripple, hollow or lip.

### 2.3 What kind of change this is

- T1 is a **geometric correction**: the solid now is what the planform defines.
- T2 is a **manufacturing refinement** on top of it: the blade ends on the source's own taper with a printable end
  instead of a full-chord blunt end.
- Neither is a **demonstrated performance improvement**. The rotor route's stations end at 0.98 R and a strip model
  with a tip-loss factor does not resolve the shape of the last 2 % of the radius: the whole changed region lies
  outside what the existing aerodynamic route covers. Inboard of 0.978 R the edges are B3's to within 0.10 mm, so B3's stored
  result is taken to apply there (an argument, not a run). No CFD was run. The aerodynamic effect of the tip is **not
  evaluated**.

T2 is selected for C1. T1 stays available as the pure correction.

### 2.4 A defect found in passing: the mass route's volume integral

The mass of a part was read with the kernel's fixed-order volume integral. On thin spline skins it is off by 0.2 to
1 % on these outer blades (`tip_check.json`, fixed-order over adaptive volume: 1.0017 for B3, 1.0115 for T1) and by 18 %
on a short piece of a tip (the tip-loft test): T1's stored mass came out about 0.1 g above B3's although its volume is 0.03 %
smaller. `mass.solid_props` now integrates adaptively. B3's record keeps the numbers it was issued with (its outer blade
is 0.17 % heavier there than the adaptive integral gives); every comparison in this
record reads all designs with the one integral.

## 3. The fold

### 3.1 Where B3's fold ends, and by which definition

On the nominal solids of the short joint B3's fold ends at **86.70 deg** (bisection on the common volume; the earlier
record's value). What touches is the two blades' fold-side corners, just outside the knuckle's wall circle. The earlier
record also gave a "usable" angle from a clearance measured *along the fold's path*. That is not the smallest distance
between the surfaces. Here the clearance is the kernel's shortest distance between the two blades outside the knuckle
(a normal distance), tabulated from the open pose to the fold end and bisected for the angle at which it falls to
0.5 mm. The two definitions give different angles for B3; both are in the owner-private records, because an angle
margin beside a clearance in millimetres gives the joint's radius.

B3's existing `fold_relief_deg` lever cuts a wedge with no outer radial bound; its guard at 15 deg stays as it is. B4
(10 deg) gained almost nothing in the earlier record. The reason was found here (`clevis.fold_plan`): the lever measures
its wedge from the straight-edge corner of the stop law, about 9 deg of arc away from where the blade's outline really
meets the wall circle. The lever is not used here and not changed.

### 3.2 Where the corner can give

Further out from the wall circle the two outlines diverge, so a small cut at the corner buys travel. Three sites were
cut on one build of B3's joint for each target angle (`relief_study.json`; no pad, clearance 0.5 mm normal to the cut
face):

| Target | Site | Removed | Outer blade's shell section left | Inner blade's shell section left (fold side) | Clear at the target |
|---|---|---|---|---|---|
| 90 deg | distal (outer blade's shoulder corner) | 4.5 mm3 | 97.9 % | 100 % | yes |
| 90 deg | proximal (inner blade's nose) | 5.6 mm3 | 100 % | 97.8 % (96.1 %) | yes |
| 90 deg | shared, half the angle each | 3.3 mm3 | 99.3 % | 99.3 % (98.7 %) | **no** |
| 95 deg | distal | 27.3 mm3 | 92.0 % | 100 % | yes |
| 95 deg | proximal | 36.4 mm3 | 100 % | 91.3 % (84.7 %) | yes |
| 95 deg | shared | 15.4 mm3 | 97.1 % | 96.9 % (94.6 %) | **no** |
| 100 deg | distal | 75.8 mm3 | 84.7 % | 100 % | yes |
| 100 deg | proximal | 107.5 mm3 | 100 % | 83.0 % (70.1 %) | yes |
| 100 deg | shared | 40.6 mm3 | 94.1 % | 93.7 % (89.0 %) | **no** |
| 105 deg | distal | 156.1 mm3 | 76.9 % | 100 % | yes |
| 110 deg | distal | 274.0 mm3 | 69.1 % | 100 % | yes |

"Shell section": the part's section on a cylindrical shell just outside the wall radius, the section through which a
blade passes into the knuckle. The distal site costs less material at every angle and leaves the ring that carries the
inner blade's cheeks untouched; the proximal one takes up to 30 % of that ring's fold side. Two half cuts do not add up
to the target: each is measured against the other blade's *uncut* outline. The stop is therefore built at the distal
site.

### 3.3 The folded-position stop (`ClevisSpec.fold_stop_deg`)

- **Bite.** The outer blade's fold-side shoulder corner is cut by a plane parallel to the pin axis: the inner blade's
  fold-side outline at the stop pose, set off by 0.5 mm. Only material on the inner blade's side of that plane goes, from
  the tongue's own rim outward (not from the wall circle: section 3.5), so
  the cut is bounded by the two blades' own outlines and ends on convex edges.
- **Pad and facet.** A pad is left standing on that plane (a span of 2.5 mm of radius, starting 0.6 mm outside the wall
  radius; 0.8 mm proud of the bite's face) and meets a 0.3 mm facet cut on the inner blade's nose at the stop angle. The
  facet runs 1 mm beyond the pad at either end, because the pad comes in obliquely (section 3.5). The
  pad's own corners are the only inside corners.
- **Bounded, or refused.** `build()` raises when the bite would take more than 25 deg of the shoulder's arc, reach more
  than 8 mm outside the wall radius (measured on the cut body), touch a limit of its sector, or remove nothing; a stop
  inside the joint's own travel, a stop together with `fold_relief_deg`, and a rearward fold are refused in validation.
  At their defaults the new fields change no earlier joint's identity.

The three angles, kept apart (`fold_end_<KEY>.json`, nominal solids of the short joint, bisected):

| | B3 | F90 | F95 | F100 and C1 |
|---|---|---|---|---|
| Deliberate stop: first contact as designed | none | 90.00 deg | 95.00 deg | **100.00 deg** |
| What is in contact there | - | pad on facet, one piece | pad on facet, one piece | pad on facet, one piece |
| Incidental contact: the same joint without pad and facet | 86.70 deg (its fold end) | later than the stop | later than the stop | later than the stop |
| Clearance-limited: 0.5 mm normal distance elsewhere | before its fold end | at the stop | at the stop | at the stop |
| Kernel failures (counted as contact) | none | none | none | none |

By construction the last two coincide with the stop: at the stop every surface other than pad and facet is 0.5 mm
away (read on the solids within 0.02 mm). That 0.5 mm is the declared allowance: the pad engages first as long as pad,
facet and bite face together print within it. The incidental angle and the distance table are private.

What the stop leaves of the load path (`sections.json`):

| | F90 | F95 | F100 |
|---|---|---|---|
| Removed from the outer blade (bite) | 4.0 mm3 | 20.8 mm3 | 63.8 mm3 |
| Removed from the inner blade (facet) | 2.5 mm3 | 2.5 mm3 | 2.5 mm3 |
| Outer blade's shell section left | 0.980 | 0.921 | 0.848 |
| Inner blade's shell section left | 0.997 | 0.997 | 0.997 |
| Plane cuts through the bitten corner, smallest / B3 at the same cut: area | 0.938 | 0.851 | 0.718 |
| ... in-plane (lag) modulus | 0.877 | 0.738 | 0.592 |
| ... out-of-plane (flap) modulus | 0.712 | 0.515 | 0.305 |
| Plane cuts wholly outside the knuckle's wall circle changed | none | none | none |
| Arc of the shoulder taken | 3.3 deg | 8.3 deg | 13.3 deg |

The shell section is the cut through which the outer blade passes into the knuckle. The plane cuts go through the corner
itself, where a plane separates the tongue from the full-thickness corner beside it: they are not a beam's sections, but
they are the sections the bite takes most of. Neither is a stress.

Untouched: the pin bore, both seats and their washers, the cheeks, the tongue, the tail and the deployed stop, the root.
Bearing length at the pin is B3's.

### 3.4 Why 100 deg

90 deg is reached for 4.0 mm3. 95 and 100 deg stay a corner cut: one face, no
plane cut wholly outside the knuckle's wall circle changed, the inner blade's ring intact. Beyond 100 deg the cost rises faster than the
angle (105 deg: 156 mm3 and 77 % of the shell section; 110 deg: 274 mm3, 69 %, and over the generator's reach limit), and
the fold cycle pays for travel as well (section 6). **F100 is the selected stop.** It is a judgement on geometry with no
strength result behind it: 15 % of the outer blade's shell section is gone at the corner, and plane cuts through the corner
keep 0.72 of their area and 0.30 of their out-of-plane modulus. F95 and F90 are the same
generator setting with another number and are the fallback if a counted contact solution or a print says so.

Usable fold gained: **+13.30 deg** over B3's first contact (86.70 to 100.00 deg).

### 3.5 What the check with play found, and what was changed

The first stop was clear on the nominal solids and in SolidWorks (pin centred) and wrong with play. Its fold with the
81 play poses was clear only to 75 deg; from about 89 deg a third of the poses needed part of the sleeve's in-plane float
given up, 24 states bound and 7 could not be resolved. Two causes, both found by placing the contact and by a probe
with the float alone (eight directions, 0.19 mm):

1. **The bite ended at the wall circle.** What stayed of the shoulder between the tongue's rim and the wall circle, 0.3 mm
   of radius, is nearer to the inner blade's nose on the way than the pin's float. The bite now starts at the tongue's
   rim, so what faces the nose there is the rim itself with the joint's own radial gap, as everywhere else on B3.
2. **The facet was only 0.4 mm longer than the pad at each end.** The bite's face is oblique to the radius, so the pad
   slides along the facet by about 0.4 mm per degree as it closes; with the float it caught the end of the facet just
   before the stop. The facet now runs 1 mm beyond the pad at either end (`FOLD_STOP_FACET_MARGIN_MM`).

With both changes the same probe is clear in all eight directions up to 0.6 deg before the stop, where the pad lands
(the float lets it land up to 0.4 deg early). A test holds this on the CT4 joint: it failed before the change and passes
after it. Every number in this record is of the corrected stop; the played record of section 4.1 is its own.

## 4. C1 on the whole path

| Check | Bodies | Result |
|---|---|---|
| Fold of the full rotor blades, 1 deg steps, three poses behind the open stop (`design.py solids`) | full inner and outer blade, pivot | clear to 100.00 deg, first contact at the next step, no failed pose, deployed stop engages as in B3 (private design record; the same sweep is in `candidates/*/motion.json`) |
| Fold end, bisected (`fold_end_C1.json`) | short joint | stop at 100.00 deg: one contact piece, pad on facet; without pad and facet the joint touches later; no kernel failure |
| Smallest distance of the two blades outside the knuckle on the way | short joint | from 5 deg of fold to 5 deg before the end it stays above the 0.5 mm requirement; over the last degrees it falls to the requirement at the stop (the distances are private) |
| Hub and both roots with C1's blades (`hub_C1.json`) | split hub, root shanks | no overlap of hub, shanks and blades; the clamp holes pass clear of the roots, as in B3 (the hub is unchanged) |
| SolidWorks 2023, native assembly (`assembly/solidworks_C1.json`) | 24 components, 7 configurations | largest folded angle without interference: 100.0 deg (the first one tried); zero interference in every configuration (open, both folded, one folded, free, exploded, service, dynamic); saved, closed, reopened and rebuilt without error; the fold mates drive both blades 0 to 100 deg |
| SolidWorks, 0.3 deg past the stop (in memory only) | outer blade against inner blade | one contact piece of 1.2 mm3 (`fold_end_probe`); its place, on the pad, is in the private record |
| STEP written by SolidWorks from its native parts, imported again (`reimport_C1.json`) | outer blade, inner blade with root | one valid solid each; volumes equal to 2 parts in a million; nothing in one body and not in the other; the re-exported tip's leading edge runs one way, 0.0002 mm from the generator's |
| SolidWorks, one outer blade shifted by 0.19 mm in four directions at 95 and at 99 deg (in memory only) | outer blade against its inner blade | no interference in any of the eight cases (`float_check`; the sleeve is not moved in this check, so the blade's overlap with the sleeve is the shift itself and is not counted) |
| Fold with combined play, 81 poses (`candidates/*/motion.json`) | short joint, pivot solids | section 4.1 |

The folded configuration in SolidWorks is the stop itself: pad on facet at 100.0 deg, zero interference. No pose past
first contact is kept anywhere. Touching is not interference in SolidWorks' settings, so the zero at 100.0 deg and the probe
0.3 deg further are read together: nothing overlaps at the stop, and the first thing to overlap past it is one piece.

### 4.1 The fold with play

`candidates/*/motion.json`: the seat record's motion tool on C1's joint and pivot. Nine face-bounded states of the
joint (nominal, axial float, rocking about each axis, the two corners), each alone and with the sleeve's in-plane float
in eight directions: 81 poses, 1722 states, none unresolved.

| Fold | Poses clear with their whole float | Other |
|---|---|---|
| open stop (0 and 0.25 deg) | 43 and 63 | 38 and 18 seated on the deployed stop, as intended |
| 15, 30, 45, 60, 75, 90, 94, 95, 96, 97, 98, 99 deg | 81 of 81 at each | none |
| 100.0 deg (the stop) | 42 | 39 in contact: every one on the pad (place in the private record) |
| 100.25 deg | 18 | 63 at the nominal fold end |

**With play the stop is the first contact.** Between two sampled angles the tool halves the interval where a pose's class
changes: the earliest contact of any pose is at 99.75 deg, on the pad, 0.25 deg before the nominal stop. That is the float
letting the pad land early, not another surface. B3's own record was clear from 15 to 86 deg; C1's is clear from 15 to
99 deg. The nominal fold of the full blades in the same record is clear to 100 deg with no failed pose, the pivot's
solids clear the folding body, and the screw and the nut can be reached with the blades open and folded, as in B3.
Sampled poses of rigid nominal solids: not a proof over a continuous range and not a print.

A flat face of the outer blade's tongue carries two seams of 0.02 and 0.05 mm in T2 and C1 (B3's has none this
short). SolidWorks imports and re-exports the body as one valid solid, but the kernel's mesher returns no
triangulation for that face. `cad.tessellate` now meshes such a body again with the faces that lie on one surface
merged (nothing is moved; the volume changes by one part in a million), which is how the envelope below was read. The
STEP file itself still carries the seams.

## 5. Packed envelope: a separate outcome

Both outer blades folded by the same angle, extreme points of C1's bodies (`envelope_C1.json`; placeholder hub):

| Fold | Length, width, height against the same bodies at 87 deg [%] | Smallest plan box against 87 deg [%] |
|---|---|---|
| 87 deg (B3's end, same bodies) | reference | reference |
| 90 deg | 0.00, +0.45, +1.11 | +0.52 |
| 95 deg | 0.00, +0.79, +2.65 | +0.53 |
| **100 deg (C1's stop)** | **0.00, +0.36, +3.77** | **+0.52** |
| 105 deg (hypothetical: beyond C1's travel) | 0.00, -0.91, +4.48 | +0.53 |
| 110 deg (hypothetical) | 0.00, -3.00, +4.77 | +0.52 |
| 120 deg (hypothetical) | length unchanged; width and height private | smaller |

**The packed rotor does not get smaller.** The inner blades and the hub set the length; from 87 to
100 deg the width changes by +0.36 % and the height by +3.77 %. The 13 deg are travel, as asked for, not volume. Rows
beyond 100 deg are geometric what-ifs with overlapping bodies and say nothing about a possible fold.

The sizes in millimetres (and the radius about the rotor axis, review item 2a) are in the private engineering package
since 2026-12-08: the packed length is twice the hinge radius plus the joint's wall radius, and the wall radius is a
published fraction of the source blade's chord. Earlier commits of this branch still hold them
([privacy audit](../joint_continuity_20261208/PRIVACY_AUDIT.md)).

## 6. What the longer fold does to the fold cycle

`dynamics_C1.json`: the cycle model of the earlier record, unchanged, with C1's outer blade (mass 0.986, inertia about
the pin 0.966 of B3's) and C1's fold end. Five representative cases only; the full matrix and the spring windows of
the earlier record are B3's and were not run again.

| | B3 | C1 |
|---|---|---|
| Opening torque at the fold end, reference speed | 2182 N mm | 2026 N mm (0.93) |
| Opening load over static capacity, smallest on the path: low / mid friction, centred | 3.45 / 1.72 | 3.31 / 1.66 |
| ... highest friction with bore-edge contact | 0.68 (does not open on the whole path at steady speed) | 0.66 (the same) |
| Opens and seats in the five runs | yes | yes |
| Speed at first seating, 1 s and 0.3 s spin-up | 163 and 301 rpm | 201 and 369 rpm |
| Energy of the impact on the deployed stop, 1 s spin-up | 25.4 mJ | 36.7 mJ (1.44) |
| ... 0.3 s spin-up | 83.8 mJ | 121.1 mJ (1.45) |
| Largest shaft angular impulse | 1 | 1.17 to 1.19 |
| Folds again on a 1 s or 0.3 s rundown (mid friction) | yes, to 86.7 deg | yes, to 100.0 deg |
| 10 s rundown, low friction | stays open | folds to the stop |
| 10 s rundown, highest friction | stays open | stays open |

**This is the cost of the travel.** The blade is driven open over 13 deg more, so it arrives on the *deployed* stop
later, at a higher rotor speed and with 40 to 45 % more kinetic energy; the shaft takes 17 to 19 % more angular
impulse. The deployed stop and the moment that seats the blade on it are unchanged; the load they take at opening is
not. The impact stress is not resolved by the model, here or in the earlier record. The one case in which C1 folds and
B3 does not lies at a threshold (the closing margin at rest is negative for both) and is not evidence of better
closing.

## 7. Structure: what is and is not known

- **No contact solution was made.** B3's and B5's runs of the earlier record solved but did not count: the applied and
  the reacted moment about the span axis differ by more than the gate allows. The gate was not relaxed, and the load
  application was not repaired in this record, so a new run would not have counted either and none was started. C1 is
  a **geometric candidate**, not a validated strength improvement and not shown to be as strong as B3.
- **What the stop removes** is in section 3.3: 63.8 mm3 of the outer blade at one corner, 15 % of its section where it
  passes into the knuckle (plane cuts through the corner itself lose more: section 3.3), 2.5 mm3 of the inner blade's nose. Bore, bearing length, seats, cheeks, tongue, tail,
  deployed stop and root are B3's.
- **New load path.** The pad and the facet take the blade at the folded stop. Their bearing stress, and the effect of
  the bite's edges on the shoulder under the opening impact of section 6, are not evaluated.
- **B5's hole-entry chamfer: a separately identified option, not in C1.** From the earlier record: 0.25 mm chamfers at
  the hole entries lowered the governing demand at the tongue hole by 22 % (base mesh) and 33 % (refined) in uncounted
  runs, and cost straight bore (1.5 of 2.0 mm in the tongue, 1.55 of 1.8 mm in each cheek: nominal bearing pressure up
  by a third and a sixth). It touches the bore, the stop does not: the two do not interact geometrically and can be
  combined (`hole_relief_mm=0.25` with `fold_stop_deg=100`). It stays out of C1 because its only evidence is
  uncounted; it is the first thing to solve once the load balance is repaired.

## 8. Manufacturing look (slicer, nothing printed)

`slicer_summary_C1.json`: Bambu Studio 02.09.02.62 from the command line, the earlier record's rule set and pose
study, on a C1 short-joint specimen and on the outer 30 mm of the B3 and C1 outer blades cut off as samples.

- **Poses.** The recommended poses of tongue, clevis and gauge are B3's; all 39 requirement rows pass. Only the
  tongue's support changes by more than noise (+30 %: the lower end face of the pad is an overhang).
- **Pad and bite face** are near-vertical walls in the tongue's pose: two extrusion lines across the
  pad, as-sliced faces within 0.1 mm of the drawn ones. The 0.5 mm clearance and the pad's height are resolved. Seams
  fall on both faces (15 and 21 loop seams within 0.5 mm). The study's check of the pad's length against 2.5 mm fails as
  it should: 2.5 mm is the pad's span of radius, and the pad is longer along its oblique face. The bite's floor is the
  tongue's rim; within 1 mm of the bite there is no gap fill, no bead under 0.30 mm and no unprinted sliver, though the
  drawn body has feather edges there (3 % of that surface with a wall under two extrusion widths).
- **Facet.** In the specimen's layout the 0.3 mm facet lies on a face 7 deg from the bed and comes out as 0.2 mm layer
  terraces (0, 1 or 2 layers deep), **not as 0.3 mm**. In the gauge body it is cut short by the gauge's own edge. The stop angle of a print will be off by what the facet and the
  pad are off; the 0.5 mm allowance covers a layer, not a stack of errors.
- **The B3-type specimen cannot show the stop.** Its clevis part is cut by its print flat before the nose, so the facet
  ends up on the separate edge gauge; the specimen's own fold is clear well past the stop (private specimen record). A specimen for the stop needs
  another print flat on the clevis. That layout was not designed here; the C1 specimen files are private drafts and no
  package was issued.
- **Tips.** Upright (the blade's print pose): B3's end is two lines thick in 85 % of its layers, C1's in 66 %, and 28 %
  of C1's end layers have one line or none, so the last layers of the 4 mm end are at the limit of a 0.4 mm nozzle.
  Lying flat: B3's blunt end needs gap fill with beads narrower than 0.30 mm, C1's does not. Both need support in both
  poses. B3's hooked leading edge shows in the toolpath (0.9 to 1.0 mm). Toolpaths only: no aerodynamic statement.

## 9. What remains unverified

1. Any print: the tip's last layers, the stop angle of a printed pad and facet, the 0.5 mm allowance.
2. Strength of C1: no counted contact solution; the shoulder with 85 % of its shell section and less on plane cuts through the corner; the pad's bearing; the
   opening impact that is 40 to 45 % more energetic in the model.
3. The aerodynamic effect of the tip (outside the rotor route's coverage; no CFD).
4. The fold with play beyond the 81 sampled poses, and on printed parts.
5. A specimen layout that carries the facet; the full fold-cycle matrix and spring windows for C1.
6. The seams on the outer blade's tongue face in the exported STEP (meshed by merging faces; not removed at source).
7. Everything the earlier record left open for B3 (hub interface, hardware fits, measured friction).

## 10. Reproduce

```bash
T=reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools
./venv/bin/python $T/ref.py solids T1 --workers 3        # also T2, C1: solids, masses, loads, 1 deg fold sweep, STEP (private)
./venv/bin/python $T/tip_check.py B3 T1 T2 C1            # tip_check.json (+ private tables and figures)
./venv/bin/python $T/relief_study.py                     # relief_study.json
./venv/bin/python $T/sections.py F90 F95 F100            # sections.json
./venv/bin/python $T/fold_end.py C1                      # also B3, F90, F95, F100
./venv/bin/python $T/ref.py run hub C1 && ./venv/bin/python $T/ref.py run envelope C1
./venv/bin/python $T/ref.py played C1 --workers 5        # about two hours
./venv/bin/python $T/dynamics.py C1 && ./venv/bin/python $T/contact_view.py C1
./venv/bin/python $T/ref.py specimen C1 && ./venv/bin/python $T/tip_sample.py B3 C1
python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/sw_rotor.py --record tip_fold_refinement_20261206 --key C1 --fold-deg 100.0 --no-motion   # Windows, SolidWorks 2023
./venv/bin/python $T/ref.py run sw_summary C1 && ./venv/bin/python $T/reimport.py C1 && ./venv/bin/python $T/table.py
```

The private inputs (the source table, B3's solids) are not in the repository; without them only `table.py` runs.
Tests: `tests/prototype/test_source_blade.py` (tip finish, tip loft), `tests/prototype/test_clevis_profile.py` (fold
stop), `tests/prototype/test_prototype_cad.py` (mass integral, meshing fallback).
