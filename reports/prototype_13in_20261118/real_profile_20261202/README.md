# Real-profile folding rotor: source-derived blade, coupled candidates, contact solutions (2026-12-03)

Continuation of `full_rotor_20261202/` from commit `e1d480e`. It reproduces seven review findings on that record, rebuilds the study on a
blade reconstructed from the owner's genuine PE0 file, couples the aerodynamics and the loads to the actual candidates, and prepares a
reproducible slicer reference. **Physical qualification is false for everything here.** Nothing was printed, measured, spun, sent or
bought for this record. Speeds are comparison points; none is a permitted speed.

**Correction, 2026-12-05 (tensile coverage).** The governing tensile figures of this record's contact solutions were taken over a fixed list of zones that left out the tongue's hole wall inside the pin's bearing zone, the tail at the wall, the cheek roots' outer fibre and the two whole-body zones. Read again over every structural zone, 23 of this record's 27 judged runs change and 7 move from at most 1.00 to above 1.00 with the safety factor (runs the evidence contract does not count included); old and new figures stand side by side in [TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md). Where a sentence below says a governing value is inside or under the exploratory limit, that table decides. The peaks concerned are contact peaks at a hole rim and are not mesh-converged: they are neither a failure prediction nor a margin. The stored solutions and every other number of this record are unchanged.

Kept apart throughout: **source geometry** (section 2) · **parent-reference performance** (the nonfolding blade, section 3) · **actual-
candidate performance** (section 5) · **CAD motion** (section 6) · **FE screening** (section 7) · **slicer evidence** (section 8) ·
**physical measurements** (none). Issued CT4 geometry, the kits, the earlier records and the CT4 print observation are unchanged.

## 1. The seven findings

| # | Finding | Verdict | What was done | Evidence |
|---|---|---|---|---|
| 1 | Parent-rotor results attached to the modified candidate | confirmed | the earlier numbers are named parent-reference; candidates here get their own sections, speed and a bound | `../full_rotor_20261202/candidates/B-h231-interface/candidate_corrections.json`; section 5 |
| 2 | The real-source blade was not reconstructed | confirmed | reconstructed from the PE0 table with E63 (UIUC) and NACA 4412 (the file's own equivalence note) | `source_geometry.json`; section 2 |
| 3 | Fold claim exceeds the sampled coverage | confirmed | own inner blade at 1° with the end refined; the rest of the rotor by a reach test that holds for every angle pair | section 6 |
| 4 | Play and hardware configurations not reconciled | confirmed | fit by named pin, two interfaces together, pin moved with the pose; the 18 open-pose overlaps classified | section 6 |
| 5 | No candidate-specific contact solution | confirmed | contact solutions of the candidates' own specimens at their own reference loads: `B-h231-interface` (template control, centrifugal load of the earlier study, no aerodynamic load; 12 of 16 runs converged); `SB-h231-p6-t20-c18-back40-r73` (source-derived candidate, complete resultant; 6 of 6 runs converged); `SB-h231-p8-t20-c18-fwd55-r73` (source-derived candidate, complete resultant; 9 of 9 runs converged). Candidates not listed have hand rows only | section 7 |
| 6 | Load condensation incomplete | confirmed | complete force and moment resultant, pitching moment included, for the source-derived candidates (the template control keeps the earlier centrifugal load set); torsion kept and named as not applicable to the specimen tab | section 5 |
| 7 | No saved slicer project in the delivery; thin edges not all printed | confirmed | two reopenable projects; every uncovered thin interval located and classified | section 8 |

## 2. Source geometry

| Item | Value |
|---|---|
| File | 13x55MR-PERF.PE0 (owner upload; private, not redistributed); SHA-256 `2972e1b99215f2eb052e586e48cc59730cbfd4f08c6627ea7461a8afa150c30f`; 13x5.5MR                          (13x55MR.dat), v2025-1001, simulation date 2026-02-24; 51 stations |
| Declared | 2 blades; RADIUS 6.47 in, last station 6.475 in; hub 0.32 in, hub transition 1.02 in |
| Sections declared | E63 at r/R 0.5714; APC12 at r/R 0.9266; notes: AIRFOILS ARE SCALED BASED ON THICKNESS RATIO IN TABLE ABOVE. / NOTE: APC12 airfoil is equivalent to NACA 4412 |
| First section | E63: https://m-selig.ae.illinois.edu/ads/coord/e63.dat (file SHA-256 `eb90138d5e0b2476…`; kept outside the repository) |
| Second section | NACA4412 from the project catalog: the file's own note names APC12 as equivalent to NACA 4412; the manufacturer's engineering page describes its sections as modified forms of familiar airfoils, so this is an equivalent, not the vendor's coordinates |
| Radial reference | the table's last station is the tip (the RADIUS line is that value rounded; the nominal 6.5 in is not used) |
| Chord, twist | chord between the mould's leading- and trailing-edge parting lines; twist is that line's angle, the section is turned about its leading edge (trailing edge lower) |
| Stacking | leading-edge parting line at x = -SWEEP (project x is + toward the trailing edge), z = RAKE |
| Thickness | thickness distribution scaled about the camber line to the table's ratio; camber line unchanged |
| Blend | linear in radius between the file's transition start and end (assumed: the file names no law) |
| Span used | r/R 0.1575 to 0.98 |

Check against the file's own columns (reconstruction without any print change; `source_geometry.json: check_against_file`):

| Zone | Stations | Max thickness error [mm] | Area ratio (ours / file) | Top-surface height error [mm], camber kept | the same, every ordinate scaled |
|---|---|---|---|---|---|
| first_section | 16 | -0.0018 to +0.0020 | 1.01 to 1.05 | +0.16 to +0.55 (mean +0.30) | +0.96 to +2.03 (mean +1.20) |
| blend | 14 | -0.0019 to +0.0021 | 0.81 to 1.01 | -0.12 to +0.14 (mean -0.03) | -0.22 to +0.92 (mean +0.23) |
| second_section | 6 | -0.0003 to +0.0011 | 0.79 to 0.80 | -0.07 to +0.02 (mean -0.02) | -0.17 to -0.06 (mean -0.12) |

Max thickness is met by construction. The highest point of the top surface separates the two readings of the scaling rule: with the camber line kept (used here) it is closer to the file than with every ordinate scaled. The area ratio falls below 1 toward the tip in the second section's zone: the file's sections are fuller than the scaled NACA 4412 there, which a finite moulded trailing edge or a thicker aft region would explain; the file does not say which, and the reconstruction does not add either. **The result is an equivalent-section reconstruction on the vendor's planform, not the
manufacturer's CAD.** The station table, section coordinates derived from it, polar tables and solids are private (`outputs/private/source/`).

Against the project template at 13 inches (r/R 0.20 to 0.98): chord ratio 0.7 to 0.94, twist difference
-2.49 to +6.1 deg, thickness ratio 0.08 to 0.13 against 0.12,
quarter-chord line x -5.52 to 2.51 mm (swept back toward the tip) and z -0.53 to 5.66 mm (the mid-surface
drops along the span). Both matter for the joint: section 4.

**Baselines.** `src-asis`: the reconstruction at its own size, no print change. Printable parent, one per rotor size, with these
manufacturing changes: scaled by one factor to the family's diameter (twist and normalised source sections unchanged); sections thinner than 1.2 mm (three extrusion widths of the declared 0.4 mm nozzle) thickened to it about the camber line; trailing edge opened to 0.8 mm, but to no more than 40% of the local section thickness, from x/c 0.5 on, symmetric about the camber line; stations end at 0.98 R and that section is carried to R (the source tip runs out to a point); placeholder hub cylinder and root taper inboard of the hub transition (no motor interface is declared). The rule's sizes are absolute, so each rotor size has its own sections and its own polar set; the earlier template study scaled the trailing edge with the blade instead.

| Diameter [mm] | Span thickened to the floor | Span with the edge below 0.8 mm | Thickness at the tip station (× source) | Edge at the tip station [mm] |
|---|---|---|---|---|
| 330.2 | 13 % | 40 % | 1.75 | 0.48 |
| 412.7 | 8 % | 27 % | 1.40 | 0.48 |
| 440.3 | 3 % | 23 % | 1.31 | 0.48 |
| 471.7 | 3 % | 20 % | 1.22 | 0.48 |
| 508.0 | 2 % | 17 % | 1.14 | 0.48 |
| 550.3 | 2 % | 13 % | 1.05 | 0.48 |
| 600.4 | 0 % | 10 % | 1.00 | 0.50 |
| 660.4 | 0 % | 8 % | 1.00 | 0.55 |
| 825.5 | 0 % | 2 % | 1.00 | 0.69 |
| 943.4 | 0 % | 2 % | 1.00 | 0.79 |

## 3. Parent-reference performance (nonfolding blades)

Strip-theory BEM (the project's rotor route) on 2-D XFOIL polars of the reconstructed sections at their own Reynolds and Mach numbers:
150 section families, 8786 of 12288 cells complete (a cell with one unsolved angle is dropped whole; nothing is
repaired), angles -4 to 10 deg, Reynolds 25000 to 1000000, anchors at r/R
0.1575, 0.2, 0.25, 0.3, 0.4, 0.5, 0.5714, 0.65, 0.75, 0.85, 0.9266, 0.98. The model's span is r/R 0.3 to 0.98: the strip model starts at the given r/R: inboard of it the source sections work outside the attached-flow polars (stalled or at negative angles) and are left out, with no thrust and no torque.
Bounds are errors: a rotor state outside the data is **not covered**, which is missing coverage, not failed performance. Sweep and rake are not
in the strip model. Two earlier polar attempts are kept privately and not used: the rotor route's -6…12° grid on sections resampled with
straight lines (950 of 1920 cells lost), and the same sections with narrower grids; the cause was a faceted leading edge (0.4 % of the chord
cut off the nose by linear resampling of a 30-point table), removed by `source_blade.smooth_profile`.

Common thrust and forward speed; the thrusts are those the 13-inch template reference gave in the earlier study, kept as provisional
comparison points (not an aircraft requirement). Each cell: speed, shaft power, shaft torque.

| Rotor | D [mm] | 1.75 N at 4 m/s | 2.88 N at 6 m/s | 4.28 N at 8 m/s | 7.41 N at 8 m/s | 5.87 N at 10 m/s |
|---|---|---|---|---|---|---|
| 13 in, source as it is | 328.9 | not covered | not covered | not covered | 5724 rpm, 107.3 W, 0.179 N·m | 5725 rpm, 95.1 W, 0.159 N·m |
| printable parent | 330.2 | not covered | not covered | 4572 rpm, 58.6 W, 0.122 N·m | 5433 rpm, 108.8 W, 0.191 N·m | 5414 rpm, 96.6 W, 0.170 N·m |
| printable parent | 412.7 | not covered | not covered | 3201 rpm, 55.0 W, 0.164 N·m | 3749 rpm, 99.7 W, 0.254 N·m | 3815 rpm, 91.3 W, 0.228 N·m |
| printable parent | 440.3 | not covered | not covered | 2893 rpm, 54.1 W, 0.179 N·m | 3370 rpm, 97.3 W, 0.276 N·m | 3461 rpm, 90.3 W, 0.249 N·m |
| printable parent | 471.7 | not covered | 2078 rpm, 28.1 W, 0.129 N·m | 2605 rpm, 53.5 W, 0.196 N·m | 3013 rpm, 95.1 W, 0.301 N·m | 3127 rpm, 89.5 W, 0.273 N·m |
| printable parent | 508.0 | not covered | 1856 rpm, 27.7 W, 0.143 N·m | 2335 rpm, 53.0 W, 0.217 N·m | 2678 rpm, 93.1 W, 0.332 N·m | 2812 rpm, 89.2 W, 0.303 N·m |
| printable parent | 550.3 | not covered | 1648 rpm, 27.5 W, 0.159 N·m | not covered | not covered | not covered |
| printable parent | 600.4 | not covered | 1450 rpm, 27.3 W, 0.180 N·m | not covered | 2073 rpm, 90.0 W, 0.415 N·m | 2243 rpm, 91.1 W, 0.388 N·m |
| printable parent | 660.4 | not covered | 1268 rpm, 27.2 W, 0.205 N·m | 1627 rpm, 53.3 W, 0.313 N·m | 1802 rpm, 88.7 W, 0.470 N·m | 1984 rpm, 93.9 W, 0.452 N·m |
| printable parent | 825.5 | not covered | not covered | 1227 rpm, 59.5 W, 0.463 N·m | 1317 rpm, 89.6 W, 0.650 N·m | 1494 rpm, 103.5 W, 0.662 N·m |
| printable parent | 943.4 | not covered | 804 rpm, 31.2 W, 0.371 N·m | 1039 rpm, 64.5 W, 0.593 N·m | 1101 rpm, 92.4 W, 0.802 N·m | not covered |

No polar set was generated for the D-family sizes 880.5, 931.3, 1001.9, 1016.0, 1084.1, 1100.7, 1181.1, 1200.7, 1297.1, 1320.8, 1438.3, 1614.1 mm: nothing is computed for them (missing coverage, not a result).

At 7.41 N and 8 m/s the 660.4 mm parent needs 0.82 times the power of the 330.2 mm printable parent and
2.46 times its torque at 0.33 times its speed. **Adjustable speed does not establish adequate motor torque, power or
installation clearance; no motor is known.**

Hover (static thrust at the same thrusts) is **not covered** for any size: with the blade's fixed pitch the inboard sections run beyond the
10° end of the attached-flow polars. No hover number is given and none is extrapolated. The ranking by power at the forward-flight points is
stable across the covered points (larger rotors need slightly less power and proportionally more torque); it is not a hover ranking.

## 4. Joint screening on the source blade

3232 candidates: every A, B and C size over hinge fractions 0.5 to 0.8, two D sizes, 10 stacks
(pin, tongue, cheek) and 14 arrangements (fold direction, pin place on the chord, lap radius). 1367 lie inside every bound,
1063 are nondominated on max_thickness_ratio, max_utilisation_metal_pin, couple_path_upper_utilisation, folded_length_fraction, unseating_ratio. No weighted score is used. Loads are at the **parent's**
equal-thrust speed (the built candidates get their own in section 5).

Three things the source blade changes, each measured here:

- **Seating against fold travel.** The outer blade is swept back, so its centre of mass lies near 0.46 chord of the hinge section, where the
  issued pin is (0.45 chord): the issued arrangement **unseats** on this blade (`fwd45-r61` rows). The centrifugal force seats the blade only
  with the pin on the far side of that line from the fold, which moves the pin away from the fold-side edge and costs fold travel; a larger
  lap radius buys it back up to the 1.5-chord limit. Candidates inside every bound fold 27 to 96 degrees by the law
  (1166 of 1367 with a seating lever at least twice the friction lever).
- **A hinge couple.** The blade's mid-surface drops along the span, so the outer blade's centre of mass lies below the hinge plane and the
  centrifugal force bends the joint about the chord axis even without thrust. It is charged to its two possible paths (through the pin, or by
  face contact bending a cheek). The family screen admits a candidate on the lower of the two, a necessary condition and not a bound; both
  are listed, the higher is an objective, and the built candidates of section 5 are charged the higher. Thin cheeks fail the face path.
- **Thickening.** The source section is 8 % thick where the template was 12 %, so the same knuckle needs a larger thickening. A pin normal
  to the blade's own mid-surface (`axis = "blade_normal"`, new) removes the part of it that came from the droop.

| Reason (a candidate can have several) | Rows |
|---|---|
| thickness ratio above 25 % | 1048 |
| seating lever below the pin friction lever | 469 |
| blade part does not fit the bed | 292 |
| centrifugal moment unseats the blade | 226 |
| hand utilisation above 1 | 183 |
| no equal-thrust speed inside the polar data | 140 |
| no fold or lap disc beyond 1.5 chords | 56 |
| no polar set for this size | 12 |

Nondominated candidates inside every bound with a fold of at least 60° and a seating lever at least twice the friction lever, per size (best five
by thickness ratio; the full table is `families_source.json`). Surface deviation is measured against the **printable source blade of the same
size**, not against the template.

| D [mm] | Candidate | h/R | Fold [°] | Seating / friction lever | Hand utilisation (metal pin) | Couple: pin path / face path | Centrifugal force [N] |
|---|---|---|---|---|---|---|---|
| 330.2 | SA-h91-p6-t20-c14-back40-r73 | 0.55 | 69 | 2.2 | 0.54 | 0.54 / 1.86 | 90 |
| 330.2 | SA-h83-p6-t20-c14-back40-r73 | 0.50 | 69 | 2.2 | 0.63 | 0.63 / 2.00 | 104 |
| 330.2 | SA-h99-p6-t20-c14-back40-r73 | 0.60 | 70 | 2.2 | 0.44 | 0.44 / 1.56 | 76 |
| 330.2 | SA-h107-p6-t20-c14-back40-r73 | 0.65 | 70 | 2.1 | 0.34 | 0.34 / 1.23 | 62 |
| 330.2 | SA-h91-p6-t20-c18-back40-r73 | 0.55 | 69 | 2.2 | 0.40 | 0.40 / 1.16 | 90 |
| 412.7 | SC-h165-L41-p6-t20-c14-back40-r73 | 0.80 | 71 | 2.1 | 0.14 | 0.14 / 0.48 | 29 |
| 440.3 | SC-h165-L55-p6-t20-c14-back40-r73 | 0.75 | 70 | 2.5 | 0.23 | 0.23 / 0.78 | 42 |
| 440.3 | SC-h165-L55-p6-t20-c18-back40-r73 | 0.75 | 70 | 2.5 | 0.18 | 0.17 / 0.46 | 42 |
| 440.3 | SC-h165-L55-p8-t20-c12-fwd60-r68 | 0.75 | 60 | 3.1 | 0.20 | 0.20 / 0.37 | 42 |
| 440.3 | SC-h165-L55-p8-t20-c12-fwd60-r73 | 0.75 | 72 | 3.1 | 0.20 | 0.20 / 0.36 | 42 |
| 440.3 | SC-h165-L55-p6-t20-c14-fwd55-r68 | 0.75 | 75 | 2.4 | 0.23 | 0.23 / 0.37 | 42 |
| 471.7 | SC-h165-L71-p8-t20-c12-back40-r73 | 0.70 | 70 | 2.0 | 0.32 | 0.32 / 1.60 | 59 |
| 471.7 | SC-h165-L71-p6-t20-c14-back40-r73 | 0.70 | 70 | 2.7 | 0.36 | 0.36 / 1.16 | 59 |
| 471.7 | SC-h165-L71-p8-t20-c14-back40-r73 | 0.70 | 70 | 2.0 | 0.27 | 0.27 / 1.16 | 59 |
| 471.7 | SC-h165-L71-p8-t24-c14-back40-r73 | 0.70 | 70 | 2.0 | 0.26 | 0.26 / 1.15 | 59 |
| 471.7 | SC-h165-L71-p8-t20-c18-back40-r73 | 0.70 | 70 | 2.0 | 0.20 | 0.20 / 0.69 | 59 |
| 508.0 | SC-h165-L89-p8-t20-c12-back40-r73 | 0.65 | 69 | 2.3 | 0.49 | 0.49 / 2.21 | 80 |
| 508.0 | SC-h165-L89-p8-t20-c14-back40-r73 | 0.65 | 69 | 2.3 | 0.41 | 0.41 / 1.62 | 80 |
| 508.0 | SC-h165-L89-p6-t20-c14-back40-r73 | 0.65 | 69 | 3.0 | 0.54 | 0.54 / 1.62 | 80 |
| 508.0 | SC-h165-L89-p8-t24-c14-back40-r73 | 0.65 | 69 | 2.3 | 0.38 | 0.38 / 1.60 | 80 |
| 508.0 | SC-h165-L89-p8-t20-c18-back40-r73 | 0.65 | 69 | 2.3 | 0.30 | 0.30 / 0.97 | 80 |
| 600.4 | SC-h165-L135-p8-t24-c14-back40-r73 | 0.55 | 68 | 2.6 | 0.79 | 0.79 / 2.69 | 135 |
| 600.4 | SC-h165-L135-p8-t20-c14-back40-r73 | 0.55 | 68 | 2.6 | 0.84 | 0.84 / 2.70 | 135 |
| 600.4 | SC-h165-L135-p8-t20-c18-back40-r73 | 0.55 | 68 | 2.6 | 0.61 | 0.61 / 1.69 | 135 |
| 600.4 | SC-h165-L135-p6-t20-c18-back40-r73 | 0.55 | 68 | 3.5 | 0.82 | 0.82 / 1.69 | 135 |
| 600.4 | SC-h165-L135-p6-t24-c18-back40-r73 | 0.55 | 68 | 3.5 | 0.78 | 0.78 / 1.68 | 135 |
| 660.4 | SB-h215-p8-t20-c12-back40-r73 | 0.65 | 69 | 2.7 | 0.72 | 0.72 / 2.94 | 101 |
| 660.4 | SB-h198-p8-t20-c12-back40-r73 | 0.60 | 68 | 2.8 | 0.95 | 0.95 / 3.56 | 125 |
| 660.4 | SB-h231-p8-t20-c14-back40-r73 | 0.70 | 69 | 2.6 | 0.43 | 0.43 / 1.66 | 79 |
| 660.4 | SB-h231-p8-t20-c12-back40-r73 | 0.70 | 69 | 2.6 | 0.52 | 0.52 / 2.31 | 79 |
| 660.4 | SB-h215-p8-t24-c14-back40-r73 | 0.65 | 69 | 2.7 | 0.57 | 0.57 / 2.12 | 101 |

The folded length over the diameter, the thickness ratio and the surface deviation were columns of this table until 2026-12-08. They are
private now: the folded length gives the source blade's chord at the hinge back, and beside the published knuckle thickness the thickness
ratio is that chord and the deviation is the blade's own thickness. The rows are still in the order of their thickness ratio, and the folded
length and the thickness ratio remain criteria the nondominated set was formed on.

Both couple paths, per size, among the candidates inside every bound (the bound itself admits the lower path). A utilisation of 0.5 here is a
load factor of 2 on a hand row, which the aerodynamic load and the contact solution then use up (sections 5 and 7):

| D [mm] | Inside every bound | Higher couple path at most 1.0 | at most 0.5 | Lowest higher-path utilisation |
|---|---|---|---|---|
| 330.2 | 104 | 1 | 0 | 1.00 |
| 412.7 | 12 | 12 | 4 | 0.48 |
| 440.3 | 40 | 36 | 16 | 0.36 |
| 471.7 | 79 | 63 | 31 | 0.32 |
| 508.0 | 124 | 95 | 39 | 0.30 |
| 600.4 | 116 | 66 | 0 | 0.62 |
| 660.4 | 892 | 554 | 223 | 0.15 |

Family D: 292 rows, 292 of them eliminated because a blade part does not fit the declared 256 mm bed; none is inside every bound.

## 5. Built candidates: their own sections, speed and loads

`tools/candidate.py`. *Parent*: the nonfolding printable blade of the same size. *Candidate*: the same blade with the joint zone's own
thickened sections and their own polars. *Allowance*: the knuckle's span gives no thrust and adds drag with an assumed coefficient of 1 on
its thickness. It is an allowance for what is not modelled (slot openings, gaps, pin head, clip, local three-dimensional flow), with an
assumed number in it: not a proven upper bound. Loads are taken at the candidate's own speed where its sections are covered, otherwise at
the parent's, and the row says which.

**`SA-h99-p8-t20-c14-back40-r73` (D = 330.2 mm) could not be built as valid solids**: tongue (outer): the tab around the pin is missing (0.0 of 259.6 mm³ inboard of the split). The kernel loses the
tongue's tab where it is cut to the blade section; the build now refuses such a body instead of passing it (`clevis._inside` and the tab
check in `clevis.build`). No mass, load, fold or strength number is given for it; its parent's aerodynamics and its screening rows remain.

| Candidate | Blade | D [mm] | h [mm] | Rotor [g] | Outer blade [g] | Polar inertia [kg·m²] | Parent at 7.41 N, 8 m/s | Candidate | Allowance (knuckle span without thrust, Cd 1) | Surface deviation [mm] | Thickness ratio |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `B-h231-interface` | NACA2412 project template (regression branch) | 660.4 | 231.1 | 298.6 | 16.44 | 5.89e-03 | template study (earlier record) | none (control) | none | 0.57 | 14 % |
| `SB-h231-p6-t20-c18-back40-r73` | source-derived printable blade | 660.4 | 231.1 | 210.4 | 9.55 | 3.56e-03 | 1802 rpm, 88.7 W, 0.470 N·m | 1764 rpm, 88.1 W, 0.477 N·m | 2097 rpm, 245.5 W, 1.118 N·m | private | private |
| `SB-h231-p8-t20-c18-fwd55-r73` | source-derived printable blade | 660.4 | 231.1 | 221.8 | 9.85 | 4.12e-03 | 1802 rpm, 88.7 W, 0.470 N·m | 1751 rpm, 87.7 W, 0.478 N·m | 2097 rpm, 245.5 W, 1.118 N·m | private | private |
| `SC-h165-L71-p6-t20-c18-back40-r73` | source-derived printable blade | 471.7 | 165.1 | 83.6 | 4.52 | 8.35e-04 | 3013 rpm, 95.1 W, 0.301 N·m | not covered | 3636 rpm, 293.7 W, 0.771 N·m | private | private |

**Mass uncertainty of the reconstruction.** The file's own section areas over the outer blade's span are 1.09 (`SB-h231-p6-t20-c18-back40-r73`), 1.09 (`SB-h231-p8-t20-c18-fwd55-r73`), 1.07 (`SC-h165-L71-p6-t20-c18-back40-r73`) times the printable model's. Where that ratio is above 1 the real blade would be heavier, and the centrifugal force, the seating moment and
the hinge couple below larger by about that factor. It is not applied to any number here.

| Candidate | Load point | Speed [rpm] | Centrifugal force [N] | Pin force [N] | Along the pin [N] | Pin couple about chord / span [N·mm] | Seating moment [N·mm] | Seating / friction moment | Pitching moment in the resultant [N·mm] | Moment transfer check about the shaft origin [N·mm] |
|---|---|---|---|---|---|---|---|---|---|---|
| `B-h231-interface` | parent reference speed (template study) | 2004 | 188.9 | 190.4 | -1.37 | 32 (magnitude) | 703 seated | 4.9 | n/a | not computed (centrifugal load set of the earlier study) |
| `SB-h231-p6-t20-c18-back40-r73` | candidate's own speed | 1764 | 84.1 | 84.0 | -6.49 | -243 / 36 | 266 seated | 3.5 | -10.2 | 1.7e-13 |
| `SB-h231-p6-t20-c18-back40-r73` | parent reference speed | 1802 | 87.8 | 87.7 | -6.81 | -256 / 37 | 278 seated | 3.5 | -10.5 | 5.5e-14 |
| `SB-h231-p6-t20-c18-back40-r73` | allowance speed (knuckle span without thrust, Cd 1) | 2097 | 118.9 | 118.8 | -9.69 | -375 / 51 | 378 seated | 3.5 | -15.4 | 1.5e-13 |
| `SB-h231-p8-t20-c18-fwd55-r73` | candidate's own speed | 1751 | 85.6 | 85.9 | -6.33 | -248 / -6 | 258 seated | 2.5 | -10.1 | 4.6e-14 |
| `SB-h231-p8-t20-c18-fwd55-r73` | parent reference speed | 1802 | 90.8 | 91.0 | -6.75 | -266 / -6 | 273 seated | 2.5 | -10.5 | 5.7e-14 |
| `SB-h231-p8-t20-c18-fwd55-r73` | allowance speed (knuckle span without thrust, Cd 1) | 2097 | 122.9 | 123.2 | -9.60 | -389 / -11 | 366 seated | 2.5 | -15.4 | 7.1e-14 |
| `SC-h165-L71-p6-t20-c18-back40-r73` | parent reference speed | 3013 | 82.0 | 81.9 | -6.38 | -159 / 24 | 184 seated | 2.5 | -5.8 | 3.4e-14 |
| `SC-h165-L71-p6-t20-c18-back40-r73` | allowance speed (knuckle span without thrust, Cd 1) | 3636 | 119.4 | 119.3 | -9.68 | -249 / 35 | 270 seated | 2.5 | -9.1 | 1.7e-13 |

Aerodynamic loads enter as a complete force and moment about the pin point (`rotor_family.outer_aero_resultant`): each annulus at the
quarter-chord point of its stacked section, with its pitching moment. The couple about the span axis is the torsion of the blade in its joint;
it is carried in the load set and **cannot be applied by the specimen's single load tab**, so it is in no contact case (unresolved). The
transfer check recomputes the moments about the shaft origin from the same forces: it shows the resultant was moved to the pin point
consistently, not that the aerodynamic resultant itself (its sign, its centre) is right. The pin force closes the force balance by construction.

| Candidate | Load point | Case | Printed bodies: row, utilisation | Joint with a metal pin | Printed pin | Couple: pin path / face path | Load factor to the hand limit |
|---|---|---|---|---|---|---|---|
| `B-h231-interface` | parent reference speed (template study) | centrifugal | bearing_tongue 0.79 | bearing_tongue 0.79 | printed_pin_bending_4.7 1.79 | 0.57 / 0.15 | 1.26 (speed × 1.12) |
| `SB-h231-p6-t20-c18-back40-r73` | candidate's own speed | centrifugal | cheek_root 0.80 | cheek_root 0.80 | printed_pin_bending_5.7 0.88 | 0.39 / 0.80 | 1.25 (speed × 1.12) |
| `SB-h231-p6-t20-c18-back40-r73` | candidate's own speed | with aero | cheek_root 1.06 | cheek_root 1.06 | printed_pin_bending_5.7 1.06 | 0.46 / 1.06 |  |
| `SB-h231-p8-t20-c18-fwd55-r73` | candidate's own speed | centrifugal | cheek_root 0.35 | cheek_root 0.35 | printed_pin_bending_7.7 0.37 | 0.30 / 0.35 | 2.86 (speed × 1.69) |
| `SB-h231-p8-t20-c18-fwd55-r73` | candidate's own speed | with aero | cheek_root 0.46 | cheek_root 0.46 | printed_pin_bending_7.7 0.43 | 0.35 / 0.46 |  |
| `SC-h165-L71-p6-t20-c18-back40-r73` | parent reference speed | centrifugal | cheek_root 0.68 | cheek_root 0.68 | printed_pin_bending_5.7 0.69 | 0.31 / 0.68 | 1.48 (speed × 1.22) |
| `SC-h165-L71-p6-t20-c18-back40-r73` | parent reference speed | with aero | cheek_root 0.92 | cheek_root 0.92 | printed_pin_bending_5.7 0.81 | 0.36 / 0.92 |  |

Hand rows with exploratory allowables and the design's safety factor of 2. The hinge couple is charged to the higher of its two paths (both
are listed). A load factor is not a verified reserve: section 7 is the check.

| Candidate | Load point | Station | Centrifugal force [N] | Flap moment [N·mm] | Combined stress [MPa] | Utilisation, in the layer plane | across the layers |
|---|---|---|---|---|---|---|---|
| `SB-h231-p6-t20-c18-back40-r73` | candidate's own speed | first blade station (hub transition of the source) | 325.7 | 651 | 5.1 | 0.26 | 0.51 |
| `SB-h231-p6-t20-c18-back40-r73` | candidate's own speed | inboard end of the joint's blend zone | 197.9 | 236 | 3.3 | 0.16 | 0.33 |
| `SB-h231-p6-t20-c18-back40-r73` | parent reference speed | first blade station (hub transition of the source) | 340.0 | 649 | 5.2 | 0.26 | 0.51 |
| `SB-h231-p6-t20-c18-back40-r73` | parent reference speed | inboard end of the joint's blend zone | 206.6 | 235 | 3.3 | 0.17 | 0.33 |
| `SB-h231-p6-t20-c18-back40-r73` | allowance speed (knuckle span without thrust, Cd 1) | first blade station (hub transition of the source) | 460.4 | 1191 | 8.7 | 0.43 | 0.87 |
| `SB-h231-p6-t20-c18-back40-r73` | allowance speed (knuckle span without thrust, Cd 1) | inboard end of the joint's blend zone | 279.7 | 425 | 5.5 | 0.28 | 0.55 |
| `SB-h231-p8-t20-c18-fwd55-r73` | candidate's own speed | first blade station (hub transition of the source) | 362.8 | 652 | 5.3 | 0.26 | 0.53 |
| `SB-h231-p8-t20-c18-fwd55-r73` | candidate's own speed | inboard end of the joint's blend zone | 236.9 | 235 | 3.5 | 0.17 | 0.35 |
| `SB-h231-p8-t20-c18-fwd55-r73` | parent reference speed | first blade station (hub transition of the source) | 384.6 | 649 | 5.3 | 0.27 | 0.53 |
| `SB-h231-p8-t20-c18-fwd55-r73` | parent reference speed | inboard end of the joint's blend zone | 251.1 | 235 | 3.6 | 0.18 | 0.36 |
| `SB-h231-p8-t20-c18-fwd55-r73` | allowance speed (knuckle span without thrust, Cd 1) | first blade station (hub transition of the source) | 520.8 | 1191 | 8.9 | 0.45 | 0.89 |
| `SB-h231-p8-t20-c18-fwd55-r73` | allowance speed (knuckle span without thrust, Cd 1) | inboard end of the joint's blend zone | 340.1 | 425 | 5.8 | 0.29 | 0.58 |
| `SC-h165-L71-p6-t20-c18-back40-r73` | parent reference speed | first blade station (hub transition of the source) | 301.4 | 456 | 9.5 | 0.48 | 0.95 |
| `SC-h165-L71-p6-t20-c18-back40-r73` | parent reference speed | inboard end of the joint's blend zone | 203.9 | 165 | 6.2 | 0.31 | 0.62 |
| `SC-h165-L71-p6-t20-c18-back40-r73` | allowance speed (knuckle span without thrust, Cd 1) | first blade station (hub transition of the source) | 438.9 | 839 | 16.4 | 0.82 | 1.64 |
| `SC-h165-L71-p6-t20-c18-back40-r73` | allowance speed (knuckle span without thrust, Cd 1) | inboard end of the joint's blend zone | 297.0 | 302 | 10.7 | 0.53 | 1.07 |

Root and blend-zone stations by hand (rigid blade, peak fibre stresses added). The hub is a placeholder cylinder with a placeholder bore: no
motor interface is declared, and the hub itself is not assessed.

## 6. Motion

`pyfoldable/prototype/clevis_motion.py`. Nominal fold: the full blades at 1° with the first blocked pose refined to 0.25° (an unresolved pose
is blocked). Rest of the rotor: every point of the outer blade stays within its reach of the pin point at any fold angle; a body further away
than reach plus play is out of reach at every angle, and the two outer blades cannot meet at any pair of angles when their pin points are more
than twice that apart. The play allowance takes the in-plane float of the loosest printed pin, the axial gap and a tilt bounded from the
faces (twice the axial gap over the smallest width of the tongue's footprint). Rigid bodies, nominal geometry. Bodies within reach are swept: none is within reach for any candidate here.

| Candidate | Nominal free fold | Stop engages | Unresolved poses | Hub, opposite blade, opposite pin and clip | Rocked or shifted between the cheeks: clear to | With the loosest printed pin's in-plane float (alone and, where followed, combined with a face state): no contact up to | Folded envelope (solids) |
|---|---|---|---|---|---|---|---|
| `B-h231-interface` | 96.00° (law 94.8°) | yes | none | all out of reach | 95.00° (w+1 rx+0 ry+0) | 15.00° (in-plane 225) | 536 × 170 × 46 mm; length 81 % of D |
| `SB-h231-p6-t20-c18-back40-r73` | 78.25° (law 69.0°) | yes | none | all out of reach | 76.25° (w-1 rx+0 ry+0) | 75.25° (in-plane 315, w-1) | private (a source-derived rotor's folded size gives the chord at the hinge back) |
| `SB-h231-p8-t20-c18-fwd55-r73` | 87.00° (law 84.3°) | yes | none | all out of reach | 87.00° (w+1 rx+0 ry+0) | 87.00° (in-plane 180) | private (a source-derived rotor's folded size gives the chord at the hinge back) |
| `SC-h165-L71-p6-t20-c18-back40-r73` | 76.75° (law 69.6°) | yes | none | all out of reach | 73.75° (w-1 rx+0 ry+0) | 75.75° (in-plane 315) | private (a source-derived rotor's folded size gives the chord at the hinge back) |

The two play columns are **sampled poses, not a proof**: nine face-bounded states (axial float, rocking about each axis, the two all-sign
corners) and the in-plane float in eight directions, at angles 15° apart with the last degrees at 1°. For the two source-derived 660 mm
candidates (play stage of 2026-12-03) every face state is also combined with every in-plane direction, 81 poses in all, the named pin moved
with the pose and the float carried at the share the solids leave clear, from the seated pose through the fold; a state that could not be
resolved stays listed in the candidate's record. For the control and the 471.7 mm candidate the earlier play record stands: the in-plane
and the face states sampled separately, never combined. A contact of an in-plane pose before the end of the fold is inside the joint: the
joint's own clearances allow less float there than that pin has (the reachable-float tables below give the amount), which the solids cannot
tell from rubbing or binding.

**`B-h231-interface`: fit of each pin and what the solids allow.** In-plane float is the two interfaces together (pin in the cheek holes, tongue hole on
the pin), with the pin moved by half of it. The seated blade cannot take a float that turns its tail into the stop wall; it seats turned instead.

| Pin | Radial clearance per interface [mm] | In-plane float [mm] | Seated open angle shift [°] | Reachable float at 0° fold: min to max over 8 directions [mm] | Reachable float at 0.25° fold: min to max over 8 directions [mm] | Reachable float at 48° fold: min to max over 8 directions [mm] | Reachable float at 94° fold: min to max over 8 directions [mm] |
|---|---|---|---|---|---|---|---|
| printed Ø4.7 | 0.25 | 0.50 | 0.29 | 0.00 to 0.47 | 0.18 to 0.47 | 0.30 to 0.47 | 0.47 to 0.47 |
| printed Ø4.8 | 0.20 | 0.40 | 0.23 | 0.00 to 0.38 | 0.18 to 0.38 | 0.30 to 0.38 | 0.38 to 0.38 |
| printed Ø4.9 | 0.15 | 0.30 | 0.17 | 0.00 to 0.28 | 0.18 to 0.28 | 0.28 to 0.28 | 0.28 to 0.28 |
| metal Ø5 | 0.10 | 0.20 | 0.12 | 0.00 to 0.19 | 0.18 to 0.19 | 0.19 to 0.19 | 0.19 to 0.19 |

Limits met (direction-angle pairs): stop tail on its wall: 6; inside the joint: 8. Blocked played poses: w+1 rx+0 ry+0 at [96.0]°; w+1 rx+1 ry+1 at [96.0]°; in-plane 135 at [96.0]°; in-plane 180 at [96.0]°; in-plane 225 at [30.0, 45.0, 96.0]°.
The earlier record's pose set at the open pose (39 poses, 18 overlapping; printed Ø4.8 fixed at the hole centre, float 0.2 mm): 12 × stop tail on its wall: sliver under 0.05 mm³ at the zero-gap seating face (a rocked tongue on its seated stop); 6 × stop tail on its wall: an in-plane float pushed into the seated stop (not reachable without turning the blade). None is on the pin or the clip.

**`SB-h231-p6-t20-c18-back40-r73`: fit of each pin and what the solids allow.** In-plane float is the two interfaces together (pin in the cheek holes, tongue hole on
the pin), with the pin moved by half of it. The seated blade cannot take a float that turns its tail into the stop wall; it seats turned instead.

| Pin | Radial clearance per interface [mm] | In-plane float [mm] | Seated open angle shift [°] | Reachable float at 0° fold: min to max over 8 directions [mm] | Reachable float at 0.25° fold: min to max over 8 directions [mm] | Reachable float at 39° fold: min to max over 8 directions [mm] | Reachable float at 76.25° fold: min to max over 8 directions [mm] |
|---|---|---|---|---|---|---|---|
| printed Ø5.7 | 0.25 | 0.50 | 0.31 | 0.00 to 0.47 | 0.17 to 0.47 | 0.30 to 0.47 | 0.47 to 0.47 |
| printed Ø5.8 | 0.20 | 0.40 | 0.24 | 0.00 to 0.38 | 0.17 to 0.38 | 0.30 to 0.38 | 0.38 to 0.38 |
| printed Ø5.9 | 0.15 | 0.30 | 0.18 | 0.00 to 0.28 | 0.17 to 0.28 | 0.28 to 0.28 | 0.28 to 0.28 |
| metal Ø6 | 0.10 | 0.20 | 0.12 | 0.00 to 0.19 | 0.17 to 0.19 | 0.19 to 0.19 | 0.19 to 0.19 |

Limits met (direction-angle pairs): stop tail on its wall: 6; inside the joint: 6; tongue rim or tail on the slot wall: 2. Blocked played poses: in-plane 000, rx-1 at [77.25]°; in-plane 000, ry+1 at [77.25]°; in-plane 000, w-1 at [77.25]°; in-plane 000, w-1 rx-1 ry-1 at [78.25]°; in-plane 045, rx-1 at [78.25]°; in-plane 045, ry+1 at [77.25]°; in-plane 045, w-1 at [77.25]°; in-plane 090, rx-1 at [78.25]°; in-plane 090, ry+1 at [78.25]°; in-plane 090, w-1 at [78.25]°; in-plane 135, rx-1 at [78.25]°; in-plane 135, ry+1 at [78.25]°; in-plane 135, w-1 at [77.25]°; in-plane 180, ry+1 at [78.25]°; in-plane 180, w-1 at [78.25]°; in-plane 225, rx-1 at [78.25]°; in-plane 225, ry+1 at [78.25]°; in-plane 225, w-1 at [77.25]°; in-plane 270, rx-1 at [77.25]°; in-plane 270, ry+1 at [77.25]°; in-plane 270, w-1 at [77.25]°; in-plane 270, w-1 rx-1 ry-1 at [78.25]°; in-plane 315, rx-1 at [77.25]°; in-plane 315, ry+1 at [77.25]°; in-plane 315, w-1 at [76.25]°; in-plane 315, w-1 rx-1 ry-1 at [78.25]°; w+0 rx+0 ry+1 at [77.25]°; w+0 rx-1 ry+0 at [77.25]°; w-1 rx+0 ry+0 at [77.25]°; w-1 rx-1 ry-1 at [78.25]°.

**`SB-h231-p8-t20-c18-fwd55-r73`: fit of each pin and what the solids allow.** In-plane float is the two interfaces together (pin in the cheek holes, tongue hole on
the pin), with the pin moved by half of it. The seated blade cannot take a float that turns its tail into the stop wall; it seats turned instead.

| Pin | Radial clearance per interface [mm] | In-plane float [mm] | Seated open angle shift [°] | Reachable float at 0° fold: min to max over 8 directions [mm] | Reachable float at 0.25° fold: min to max over 8 directions [mm] | Reachable float at 44° fold: min to max over 8 directions [mm] | Reachable float at 85° fold: min to max over 8 directions [mm] |
|---|---|---|---|---|---|---|---|
| printed Ø7.7 | 0.25 | 0.50 | 0.31 | 0.00 to 0.47 | 0.17 to 0.47 | 0.32 to 0.47 | 0.47 to 0.47 |
| printed Ø7.8 | 0.20 | 0.40 | 0.24 | 0.00 to 0.38 | 0.17 to 0.38 | 0.32 to 0.38 | 0.38 to 0.38 |
| printed Ø7.9 | 0.15 | 0.30 | 0.18 | 0.00 to 0.28 | 0.17 to 0.28 | 0.28 to 0.28 | 0.28 to 0.28 |
| metal Ø8 | 0.10 | 0.20 | 0.12 | 0.00 to 0.19 | 0.17 to 0.19 | 0.19 to 0.19 | 0.19 to 0.19 |

Limits met (direction-angle pairs): stop tail on its wall: 6; inside the joint: 6; tongue face on a cheek or the pocket roof: 2. Blocked played poses: none.

**`SC-h165-L71-p6-t20-c18-back40-r73`: fit of each pin and what the solids allow.** In-plane float is the two interfaces together (pin in the cheek holes, tongue hole on
the pin), with the pin moved by half of it. The seated blade cannot take a float that turns its tail into the stop wall; it seats turned instead.

| Pin | Radial clearance per interface [mm] | In-plane float [mm] | Seated open angle shift [°] | Reachable float at 0° fold: min to max over 8 directions [mm] | Reachable float at 0.25° fold: min to max over 8 directions [mm] | Reachable float at 38° fold: min to max over 8 directions [mm] | Reachable float at 74.75° fold: min to max over 8 directions [mm] |
|---|---|---|---|---|---|---|---|
| printed Ø5.7 | 0.25 | 0.50 | 0.43 | 0.00 to 0.47 | 0.12 to 0.47 | 0.30 to 0.47 | 0.47 to 0.47 |
| printed Ø5.8 | 0.20 | 0.40 | 0.34 | 0.00 to 0.38 | 0.12 to 0.38 | 0.30 to 0.38 | 0.38 to 0.38 |
| printed Ø5.9 | 0.15 | 0.30 | 0.26 | 0.00 to 0.28 | 0.12 to 0.28 | 0.28 to 0.28 | 0.28 to 0.28 |
| metal Ø6 | 0.10 | 0.20 | 0.17 | 0.00 to 0.19 | 0.12 to 0.19 | 0.19 to 0.19 | 0.19 to 0.19 |

Limits met (direction-angle pairs): stop tail on its wall: 6; inside the joint: 6; tongue rim or tail on the slot wall: 3. Blocked played poses: w-1 rx+0 ry+0 at [74.75, 75.75, 76.75]°; w+0 rx-1 ry+0 at [75.75, 76.75]°; w+0 rx+0 ry+1 at [75.75, 76.75]°; w-1 rx-1 ry-1 at [76.75]°; in-plane 315 at [76.75]°.

## 7. Contact solutions of the candidates' own specimens

`tools/specimen.py`, `tools/fe_candidate.py`, `tools/fe_summary.py`. The model, mesher, contact definition, supports and convergence rule are
those of the second CT4 contact model, unchanged; geometry, reference loads and pins are the candidate's own. **No CT4 load step, allowable
force or result is used.** Stiffness is isotropic; stresses are read in the print-derived material axes of each body: a material-axis
screening, not a validated orthotropic print model. Allowables 40 MPa in the layer plane and 20 MPa across the layers are exploratory.

**`B-h231-interface`** (specimen `f1d2fc8d501f`): reference loads at parent reference speed (template study) (2004 rpm): pin force 190.4 N, seating
moment 703 N·mm, couple about the chord axis 32 N·mm, along the pin -1.37 N; couple about the span axis
not computed in the template study and not applied.
**The solved combined runs of this record applied 113 N·mm about the chord axis, not the candidate's own 32 N·mm**:
the force along the pin was added at the load tab, where it acts with the tab's lever. The set was **not rerun** at the corrected load, and
which way that moves each zone is not known. Its mesh and sensitivity comparisons share that one load.

| Case | Pin | Nodes | Converged | Governing criterion | Stress / exploratory allowable [MPa] | Utilisation with safety factor | Zone | Pin-tongue contact pressure [MPa] |
|---|---|---|---|---|---|---|---|---|
| combined | steel Ø5 | 183778 | yes | across layer tension | 13.0 / 20 | 1.30 | cheek hole | 37.3 |
| stop | steel Ø5 | 183778 | yes | in plane tension | 9.2 / 40 | 0.46 | tail root | 10.1 |
| pull | steel Ø5 | 183778 | yes | across layer tension | 11.7 / 20 | 1.17 | cheek hole | 36.5 |
| combined_fine | steel Ø5 | 276815 | yes | across layer tension | 12.9 / 20 | 1.29 | cheek hole | 38.9 |
| stop_fine | n/a | n/a | NO: RuntimeError: MapdlExitedError: Error: MAPDL server connection termina |  |  |  |  |  |
| pull_fine | n/a | n/a | NO: RuntimeError: MapdlExitedError: Error: MAPDL server connection termina |  |  |  |  |  |
| combined_substeps3 | steel Ø5 | 183778 | yes | across layer tension | 13.0 / 20 | 1.30 | cheek hole | 37.6 |
| combined_finer | steel Ø5 | 461671 | yes | across layer tension | 12.6 / 20 | 1.26 | cheek hole | 39.8 |
| pull_finer | n/a | n/a | NO: MapdlConnectionError: Unable to connect to MAPDL gRPC instance at dns: |  |  |  |  |  |
| combined_ortho | steel Ø5 | 183778 | yes | in plane tension | 20.5 / 40 | 1.03 | tongue hole side | 35.3 |
| pull_mu005 | n/a | n/a | NO: MapdlInvalidRoutineError: *** WARNING ***                         CP = |  |  |  |  |  |
| combined_mu005 | steel Ø5 | 183778 | yes | across layer tension | 13.4 / 20 | 1.34 | cheek hole | 37.1 |
| pla470_combined | pla Ø4.7 | 183121 | yes | pin across layer tension | 16.0 / 20 | 1.60 | pin | 55.8 |
| pla480_combined | pla Ø4.8 | 183266 | yes | pin across layer tension | 15.2 / 20 | 1.52 | pin | 53.0 |
| pla490_combined | pla Ø4.9 | 183521 | yes | across layer tension | 14.2 / 20 | 1.42 | cheek hole | 47.2 |
| combined_mu04 | steel Ø5 | 183778 | yes | across layer tension | 12.6 / 20 | 1.26 | cheek hole | 38.0 |

Mesh study, pull: only ['pull'] level solved; unresolved levels ['pull_fine', 'pull_finer']: **no mesh statement**.

Mesh study, stop: only ['stop'] level solved; unresolved levels ['stop_fine']: **no mesh statement**.

Mesh study, combined (contact-zone size 0.6, 0.5, 0.4 mm; 183778, 276815, 461671 nodes):

| Quantity | Values | Last step | Verdict |
|---|---|---|---|
| tab along load mm | 0.36, 0.36, 0.36 | -0.0 % | mesh-converged |
| pin tongue pressure max mpa | 37.29, 38.89, 39.81 | +2.4 % | mesh-converged |
| pin cheek pressure max mpa | 27.46, 27.51, 27.59 | +0.3 % | mesh-converged |
| stop pressure max mpa | 11.87, 10.48, 10.22 | -2.5 % | mesh-converged |
| tongue hole seqv mpa | 33.87, 33.34, 33.73 | +1.2 % | mesh-converged |
| tongue hole side s1 mpa | 20.03, 20.55, 20.34 | -1.0 % | mesh-converged |
| cheek hole seqv mpa | 23.83, 23.58, 23.52 | -0.3 % | mesh-converged |
| cheek root s1 mpa | 3.99, 3.82, 3.95 | +3.6 % | mesh-converged |
| tail root s1 mpa | 15.53, 18.75, 18.04 | -3.8 % | mesh-converged |
| pin bending szz max mpa | 15.37, 14.39, 14.16 | -1.6 % | mesh-converged |
| stop force n | 19.49, 19.26, 19.45 | +1.0 % | mesh-converged |
| tilt about x deg | 0.10, 0.11, 0.10 | -3.4 % | mesh-converged |
| rotation about z deg | 0.04, 0.04, 0.04 | +1.6 % | mesh-converged |
| demand in plane tension mpa | 17.92, 18.26, 17.95 | -1.7 % | mesh-converged |
| demand across layer tension mpa | 13.01, 12.89, 12.63 | -2.0 % | mesh-converged |
| demand interlayer shear mpa | 9.89, 10.59, 10.12 | -4.5 % | mesh-converged |
| governing ratio to allowable | 0.65, 0.64, 0.63 | -2.0 % | mesh-converged |

Unresolved runs: pull_fine, pull_finer, pull_mu005, stop_fine.

**`SB-h231-p6-t20-c18-back40-r73`** (specimen `ac33e9e4d5d2`): reference loads at candidate's own speed (1764 rpm): pin force 84.1 N, seating
moment 266 N·mm, couple about the chord axis 243 N·mm, along the pin -6.49 N; couple about the span axis
36 N·mm not applied.
In the solved combined runs the tab applies the own couple about the chord axis; the own force along the pin is not applied separately.

| Case | Pin | Nodes | Converged | Governing criterion | Stress / exploratory allowable [MPa] | Utilisation with safety factor | Zone | Pin-tongue contact pressure [MPa] |
|---|---|---|---|---|---|---|---|---|
| pull | steel Ø6 | 155155 | yes | across layer tension | 5.4 / 20 | 0.54 | stop wall | 20.3 |
| stop | steel Ø6 | 155155 | yes | across layer tension | 5.6 / 20 | 0.56 | stop wall | 5.0 |
| combined | steel Ø6 | 155155 | yes | across layer tension | 9.0 / 20 | 0.90 | stop wall | 27.7 |
| combined_mu005 | steel Ø6 | 155155 | yes | across layer tension | 8.9 / 20 | 0.89 | stop wall | 28.4 |
| pla570_combined | pla Ø5.7 | 154322 | yes | across layer tension (printed bodies only; pin: no verdict) | 9.1 / 20 | 0.91 | stop wall | 37.7 |
| combined_fine | steel Ø6 | 221156 | yes | across layer tension | 8.3 / 20 | 0.83 | stop wall | 28.8 |

`pla570_combined`: **no verdict on the printed pin.** Its peak tension (10.0 MPa at 0.22, -0.12, -4.05 mm) sits on the pin's
axis at its end face, at the single node that holds the pin along its axis and carries 5.2 N there: a point-support
stress of the model, not bending. The row above judges the printed bodies with the printed pin's stiffness and clearance. The record keeps
only the pin's single highest tension, so its bending stress is not known from this run; shear on the pin's layers has no declared allowable.

Mesh study, pull: only ['pull'] level solved; unresolved levels ['pull_fine']: **no mesh statement**.

Mesh study, stop: only ['stop'] level solved; unresolved levels ['stop_fine']: **no mesh statement**.

Mesh study, combined (contact-zone size 0.6, 0.5 mm; 155155, 221156 nodes):

| Quantity | Values | Last step | Verdict |
|---|---|---|---|
| tab along load mm | 0.34, 0.34 | +0.2 % | mesh study incomplete (not every level was run): no verdict |
| pin tongue pressure max mpa | 27.67, 28.83 | +4.2 % | mesh study incomplete (not every level was run): no verdict |
| pin cheek pressure max mpa | 22.84, 23.14 | +1.3 % | mesh study incomplete (not every level was run): no verdict |
| stop pressure max mpa | 8.97, 10.78 | +20.1 % | mesh study incomplete (not every level was run): no verdict |
| tongue hole seqv mpa | 28.28, 28.29 | +0.0 % | mesh study incomplete (not every level was run): no verdict |
| tongue hole side s1 mpa | 15.74, 15.71 | -0.2 % | mesh study incomplete (not every level was run): no verdict |
| cheek hole seqv mpa | 22.19, 21.83 | -1.6 % | mesh study incomplete (not every level was run): no verdict |
| cheek root s1 mpa | 4.06, 3.78 | -6.7 % | mesh study incomplete (not every level was run): no verdict |
| tail root s1 mpa | 11.72, 12.57 | +7.3 % | mesh study incomplete (not every level was run): no verdict |
| pin bending szz max mpa | 10.55, 32.47 | +207.8 % | not the pin's bending: the peak is at the node that holds the pin along its axis (a point support) |
| stop force n | 6.27, 6.32 | +0.8 % | mesh study incomplete (not every level was run): no verdict |
| tilt about x deg | 0.67, 0.65 | -2.9 % | mesh study incomplete (not every level was run): no verdict |
| rotation about z deg | -0.01, -0.01 | -22.7 % | mesh study incomplete (not every level was run): no verdict |
| demand in plane tension mpa | 14.67, 14.73 | +0.4 % | mesh study incomplete (not every level was run): no verdict |
| demand across layer tension mpa | 8.96, 8.29 | -7.5 % | mesh study incomplete (not every level was run): no verdict |
| demand interlayer shear mpa | 6.40, 7.15 | +11.7 % | mesh study incomplete (not every level was run): no verdict |
| governing ratio to allowable | 0.45, 0.41 | -7.5 % | mesh study incomplete (not every level was run): no verdict |

Unresolved runs: none.

**`SB-h231-p8-t20-c18-fwd55-r73`** (specimen `bcafb4ac5b2f`): reference loads at candidate's own speed (1751 rpm): pin force 85.9 N, seating
moment 258 N·mm, couple about the chord axis 248 N·mm, along the pin -6.33 N; couple about the span axis
-6 N·mm not applied.
In the solved combined runs the tab applies the own couple about the chord axis; the own force along the pin is not applied separately.

| Case | Pin | Nodes | Converged | Governing criterion | Stress / exploratory allowable [MPa] | Utilisation with safety factor | Zone | Pin-tongue contact pressure [MPa] |
|---|---|---|---|---|---|---|---|---|
| pull | steel Ø8 | 165341 | yes | in plane tension | 10.0 / 40 | 0.50 | cheek hole | 15.9 |
| combined | steel Ø8 | 165341 | yes | in plane tension | 13.2 / 40 | 0.66 | tail root | 21.1 |
| stop | steel Ø8 | 165341 | yes | in plane tension | 7.1 / 40 | 0.36 | tail root | 4.0 |
| combined_mu005 | steel Ø8 | 165341 | yes | in plane tension | 12.5 / 40 | 0.62 | tongue hole side | 21.9 |
| combined_mu04 | steel Ø8 | 165341 | yes | in plane tension | 13.8 / 40 | 0.69 | tail root | 21.3 |
| combined_ortho | steel Ø8 | 165341 | yes | in plane tension | 14.6 / 40 | 0.73 | tail root | 19.7 |
| pla770_combined | pla Ø7.7 | 164585 | yes | in plane tension (printed bodies only; pin: no verdict) | 14.9 / 40 | 0.75 | tail root | 30.5 |
| combined_fine | steel Ø8 | 240705 | yes | in plane tension | 13.4 / 40 | 0.67 | tail root | 22.0 |
| combined_finer | steel Ø8 | 410172 | yes | in plane tension | 16.5 / 40 | 0.82 | tail root | 22.2 |

`pla770_combined`: **no verdict on the printed pin.** Its peak tension (16.6 MPa at -0.19, 0.31, -4.05 mm) sits on the pin's
axis at its end face, at the single node that holds the pin along its axis and carries 5.4 N there: a point-support
stress of the model, not bending. The row above judges the printed bodies with the printed pin's stiffness and clearance. The record keeps
only the pin's single highest tension, so its bending stress is not known from this run; shear on the pin's layers has no declared allowable.

Mesh study, pull: only ['pull'] level solved; unresolved levels ['pull_fine']: **no mesh statement**.

Mesh study, stop: only ['stop'] level solved; unresolved levels ['stop_fine']: **no mesh statement**.

Mesh study, combined (contact-zone size 0.6, 0.5, 0.4 mm; 165341, 240705, 410172 nodes):

| Quantity | Values | Last step | Verdict |
|---|---|---|---|
| tab along load mm | 0.34, 0.34, 0.34 | -0.2 % | mesh-converged |
| pin tongue pressure max mpa | 21.05, 22.03, 22.19 | +0.7 % | mesh-converged |
| pin cheek pressure max mpa | 19.92, 20.59, 22.21 | +7.9 % | mesh-sensitive (a peak that still moves with the mesh) |
| stop pressure max mpa | 9.31, 10.89, 11.67 | +7.2 % | mesh-sensitive (a peak that still moves with the mesh) |
| tongue hole seqv mpa | 20.62, 20.25, 20.34 | +0.5 % | mesh-converged |
| tongue hole side s1 mpa | 12.61, 12.77, 12.66 | -0.9 % | mesh-converged |
| cheek hole seqv mpa | 19.25, 19.36, 20.13 | +4.0 % | mesh-converged |
| cheek root s1 mpa | 5.05, 4.08, 4.21 | +3.4 % | mesh-converged |
| tail root s1 mpa | 14.89, 14.68, 18.28 | +24.6 % | mesh-sensitive (a peak that still moves with the mesh) |
| pin bending szz max mpa | 12.92, 18.47, 39.55 | +114.2 % | not the pin's bending: the peak is at the node that holds the pin along its axis (a point support) |
| stop force n | 7.72, 7.77, 7.84 | +0.9 % | mesh-converged |
| tilt about x deg | 0.61, 0.59, 0.61 | +2.8 % | mesh-converged |
| rotation about z deg | 0.06, 0.06, 0.06 | -3.4 % | mesh-converged |
| demand in plane tension mpa | 13.21, 13.41, 16.50 | +23.0 % | mesh-sensitive (a peak that still moves with the mesh) |
| demand across layer tension mpa | 6.47, 6.47, 7.86 | +21.4 % | mesh-sensitive (a peak that still moves with the mesh) |
| demand interlayer shear mpa | 6.02, 6.00, 7.26 | +20.9 % | mesh-sensitive (a peak that still moves with the mesh) |
| governing ratio to allowable | 0.33, 0.34, 0.41 | +23.0 % | mesh-sensitive (a peak that still moves with the mesh) |

Unresolved runs: none.

## 8. Manufacturing reference (CT4, unchanged geometry)

`process_reference_ct4/` (`PROCESS_REFERENCE.md`): two saved Bambu Studio 02.09.02.62 projects with geometry, placements, 636 project settings
and their G-code; flattened settings; reopen check; toolpath inspection with figures (renderings of the G-code, not slicer screenshots);
manifest with SHA-256 of every file. **A reference process, not the operator's print**: nozzle, plate type, filament and settings of the
operator are unknown, and no print was made with these projects. Reopened by the slicer's command line: no differing setting; the G-code is
not byte-identical after reopening (compared by layers, filament per feature, time and toolpath distance). Not tested: opening in the GUI.

What the toolpaths show beyond time and mass (details and numbers in `PROCESS_REFERENCE.md` and `toolpath_inspection.json`; counts are for
the clevis part): Arachne still leaves 19 of the 120 cheek-edge intervals of 0.2 to 0.4 mm and 42 of the 59 under 0.2 mm uncovered, 36 of them on a cheek's inner (running)
face at the slot root, which is located and bounded, not solved; the tongue's stop-bearing flank is only partly over support interface (about a
fifth of its bearing band), so the stop face is a mixed overhang and support-contact surface; tree supports reach one cheek's lower edge and
not the other; the pin grooves' upper flank is a flat overhang ring printed over air. Each is a statement about a slice and a hypothesis
for a print.

## 9. Decision

Shortlist as built, every cell read from the records above (bounds and open items, no weighted score). Speeds, powers and torques are at
7.41 N and 8 m/s, a provisional comparison point. Utilisations are hand rows with exploratory allowables and safety factor 2;
the contact column is the candidate's own specimen at the stated load point: the highest metal-pin run, then the highest printed-pin run.

| Option | D [mm] | Nominal free fold, solids | Folded envelope | Rotor [g] | Speed, power, torque | Hand rows with aero: joint with a metal pin; couple pin path / face path; printed pin | Root, across layers | Contact solution: highest utilisation with safety factor (metal pin; printed pin) | Surface deviation, thickness ratio |
|---|---|---|---|---|---|---|---|---|---|
| `B-h231-interface` | 660.4 | 96.00° | 536 × 170 × 46 mm | 298.6 | template parent, earlier record | 0.79; couple 0.57 / 0.15; printed pin 1.79 | n/a | 1.34 (combined_mu005, across layer tension at cheek hole); printed Ø4.7 pin 1.60 | 0.57 mm, 14 % |
| `SB-h231-p6-t20-c18-back40-r73` | 660.4 | 78.25° | private (a source-derived rotor's folded size gives the chord at the hinge back) | 210.4 | 1764 rpm, 88.1 W, 0.477 N·m (candidate) | 1.06; couple 0.46 / 1.06; printed pin 1.06 | 0.51 | 0.90 (combined, across layer tension at stop wall); printed Ø5.7 pin 0.91 for the printed bodies, no verdict on the pin itself | private |
| `SB-h231-p8-t20-c18-fwd55-r73` | 660.4 | 87.00° | private (a source-derived rotor's folded size gives the chord at the hinge back) | 221.8 | 1751 rpm, 87.7 W, 0.478 N·m (candidate) | 0.46; couple 0.35 / 0.46; printed pin 0.43 | 0.53 | 0.82 (combined_finer, in plane tension at tail root); printed Ø7.7 pin 0.75 for the printed bodies, no verdict on the pin itself | private |
| `SC-h165-L71-p6-t20-c18-back40-r73` | 471.7 | 76.75° | private (a source-derived rotor's folded size gives the chord at the hinge back) | 83.6 | 3013 rpm, 95.1 W, 0.301 N·m (parent (candidate sections not covered)) | 0.92; couple 0.36 / 0.92; printed pin 0.81 | 0.95 | no contact solution | private |
| `SA-h99-p8-t20-c14-back40-r73` | 330.2 | **not buildable as valid solids** |  |  |  |  |  |  | joint redesign for this size |


**Nothing here is a qualified design.** The statements below rank options on a reconstructed blade with hand rows, CAD motion and
contact screening at exploratory material values. Every number is in the table above or in the section named.

**Correction, 2026-12-05 (tensile coverage).** The governing tensile figures of this record's contact solutions were taken over a fixed list of zones that left out the tongue's hole wall inside the pin's bearing zone, the tail at the wall, the cheek roots' outer fibre and the two whole-body zones. Read again over every structural zone, 23 of this record's 27 judged runs change and 7 move from at most 1.00 to above 1.00 with the safety factor (runs the evidence contract does not count included); old and new figures stand side by side in [TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md). Where a sentence below says a governing value is inside or under the exploratory limit, that table decides. The peaks concerned are contact peaks at a hole rim and are not mesh-converged: they are neither a failure prediction nor a margin. The stored solutions and every other number of this record are unchanged.

**Options that remain**

1. **660.4 mm, hinge at 0.70 R, forward fold, metal Ø8 pin, 1.8 mm cheeks (`SB-h231-p8-t20-c18-fwd55-r73`): leading source-derived
   candidate.** Of the built candidates it is the only one whose hand rows stay inside the exploratory limits with the aerodynamic load
   on both paths of the hinge couple. Every solved contact run of its own specimen with a steel pin is inside them too (section 7): on
   the base mesh pull 0.50, stop 0.36, combined 0.66; friction between 0.05 and 0.4 moves the combined case from 0.62 to 0.69 and
   orthotropic stiffness to 0.73. **Its mesh study does not converge:** the combined case gives 0.66, 0.67 and 0.82 at contact-zone
   sizes of 0.6, 0.5 and 0.4 mm, each time governed by in-plane tension at the root of the stop tail, a peak that still rises with the
   mesh (+23 % in the last step) while the tab deflection, the pin-to-tongue contact pressure and the hole stresses are converged. So 0.82 is the
   highest solved value and not a resolved one: the stop tail's root needs its own local study (root geometry and mesh) before any
   margin is stated, and the friction, stiffness and printed-pin runs were made on the base mesh only. **The contact solution gives no verdict on the printed pin:** with the printed Ø7.7 pin's stiffness and clearance
   the printed bodies stay inside the limit (0.75), but the pin's own peak tension sits at the single node that holds the pin along its
   axis in the model, a point-support stress and not bending. The printed pin is therefore judged by its hand row alone (0.43): not
   excluded and not confirmed, and the metal pin is the basis of this option. It folds further than the backward arrangement and to the
   same folded length. It pays with the surface: the thicker joint zone and the larger deviation from the printable source blade in the
   table.
2. **660.4 mm, backward fold, Ø6 pin (`SB-h231-p6-t20-c18-back40-r73`): kept as the smooth-surface alternative, not as a strength
   choice.** It has the thinnest joint found on the real profile, but its face path and its printed pin go above the hand limit once the
   aerodynamic load is added. Its own contact solutions with a steel pin are inside the limit with less room than the forward
   candidate's, and all three are governed across the layers at the stop wall: pull 0.54, stop 0.56, combined 0.90. Friction
   0.05 leaves the combined case at 0.89; with a printed Ø5.7 pin the printed bodies are at 0.91 and the pin gets no verdict, for the
   same reason as in option 1 (its hand row, 1.06, is above the limit). Two mesh levels only: 0.90 at a contact-zone size of 0.6 mm
   and 0.83 at 0.5 mm, so the stop-wall peak is not a resolved number either; the finest level was not run.
3. **471.7 mm (`SC-h165-L71-p6-t20-c18-back40-r73`): kept as the short-envelope option; its root governs, not its joint.** The first
   blade station is near the across-layer hand limit at the parent's speed and above it at the allowance speed, its joint zone is the
   thickest of the built candidates, and its own sections are not covered by the polar data at the 7.41 N, 8 m/s point. It needs a root
   and print-orientation decision before a joint decision; the screen holds forward-fold arrangements for it with both couple paths
   lower (section 4).
4. **330.2 mm stays the reference size and the size of the CT4 process control, not a folding option on this blade with this joint.**
   Among the 104 screened arrangements inside every bound the lowest higher-path utilisation is 1.00 (section 4); the arrangement that
   was built loses its tongue tab in the kernel and is refused. A 13-inch folding blade on the real profile is a new joint design task (local chord, tab and
   cheek layout), not a parameter choice.
5. **Family D (825 mm and above) is closed by the declared 256 mm bed**, not by aerodynamics; it reopens only with a larger printer or a
   split fixed part.
6. **`B-h231-interface` (NACA2412 template) is a control branch only.** Its own contact solution at its own centrifugal load is above the
   exploratory limit with the safety factor, already in the pull case (1.17, one mesh, one friction value: the finer and the
   low-friction pull runs did not solve), so the earlier "1.12 times the speed" is not supported as a reserve. Its combined runs with a
   steel pin (1.26 to 1.34 with isotropic stiffness, 1.03 with orthotropic) applied a larger couple about the chord axis than its own
   and were not rerun (section 7); the pull case does not depend on that.

**What changed against the earlier record, and why**

- *Template to real profile.* The source blade is thinner at the hinge, swept back and drooped. The issued pin place unseats on it, the
  centrifugal force bends the hinge even without thrust, and the same knuckle is a larger share of the section. The earlier surface figure
  (0.57 mm at 14 %) belongs to the template and does not transfer.
- *The hinge couple is charged to its higher path.* Which path a joint takes is a contact question; charged to the lower, the backward
  Ø6 arrangement looked acceptable, charged to the higher it is not, and the forward Ø8 arrangement leads.
- *Fold claims are geometric where they can be and sampled where they must be.* The rest of the rotor is excluded by distance for every
  angle pair. Play is taken with a named pin. The three joints whose played checks ran (the control, the backward candidate and
  the 471.7 mm candidate) allow about 0.30 mm of in-plane float mid-fold, which is less than the float of the two loosest printed pins
  of each set (0.4 and 0.5 mm), so those pins can touch inside the joint while folding; the solids cannot say whether that rubs or
  binds. *Updated 2026-12-04:* the forward candidate's played checks, which had failed because its shortened joint did not build
  (the kernel returned an empty union without an error; `clevis.build` now refuses such a union and cuts the tab to the other loft),
  were run with every face state combined with every in-plane direction: 81 sampled poses, none ends before the nominal 87.00°, and
  two states at 87.00° stay unresolved with their full float. The backward candidate, sampled the same way, ends at 75.25° in its
  worst pose against 78.25° nominal (section 6; `rotor_loads_20261203/` for the loads and contact results that supersede section 7).
- *Aerodynamics are the candidate's own.* At the provisional point the 660 mm rotor needs about a fifth less power than the 13-inch
  printable blade and about two and a half times its torque at a third of its speed. Hover is not covered for any size.
- *A joint the kernel builds without its tab or stop tail is now a failed build*, not a part.

**Next physical experiment (one; nothing was started, sent or bought)**

Reprint the **unchanged issued CT4 specimen** from the saved reference projects (`process_reference_ct4/CT4_01B_process_reference.3mf`,
clevis and tongue on edge; `CT4_01A_process_reference.3mf`, pins and clips) and return the checklist of `PROCESS_REFERENCE.md` section 7:
the saved slicer project of the print, printer and nozzle, plate, filament, orientation and supports, which plates and which pin, and
photographs with a scale of the named faces (slot inner faces, stop flank and stop wall, hole roofs, cheek edges, pin grooves, supports
before removal). Asked in addition here: measured pin and hole diameters and the fold angle reached by hand. It is a **process control**: it shows whether this printer with recorded settings reproduces the thin
cheek edges, hole roofs, stop flank and pin fit that every candidate here inherits. It tests no source-derived candidate and gives no
strength number. The source-derived specimens exist as private design models and are not issued kits.

**What the missing inputs could change**

- *Motor* (speed constant, continuous torque and power, shaft and hub interface, largest diameter that fits the installation): decides
  between the 660 mm and the 472 mm option, or returns the work to 13 inches; no speed here is approved for any motor.
- *Operator and printer data* (nozzle, bed, material, settings, orientation, measured holes and pins): the print rule (0.4 mm nozzle,
  1.2 mm floor, 256 mm bed), the pin diameters to issue, and whether the reference process is the operator's process.
- *Requirement* (thrust, speed, hover, folded length, fold angle and direction): every aerodynamic point is a provisional comparison
  point; a hover requirement needs polar data that does not exist here; a required fold direction can exchange options 1 and 2.
- *Pin hardware* (a metal Ø8 or Ø6 pin, or printed pins only): in the hand rows a printed pin is inside the limit for the forward
  candidate (0.43) and above it for the backward one (1.06). The contact solutions add no verdict on the printed pin of either
  (section 7). In the template control, where the peak is a bending stress on the pin's surface, printed Ø4.7 and Ø4.8 pins are above
  the limit (1.60 and 1.52), at a thinner pin and more than twice the pin force. With printed pins only, option 1 rests on a hand row.
- *Measured material values and a measured blade mass*: every utilisation uses exploratory allowables; the file's own section areas say
  the real blade may be heavier than the model (section 5).

## 10. Reproduce

```
./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/source_build.py        # needs the private PE0 and E63 files
./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/section_polars.py outputs/private/source/tasks_baseline.json 20
./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/family_study.py
./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/candidate.py B 0.70 p6-t20-c18 back40-r73
./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/specimen.py B 0.70 p6-t20-c18 back40-r73
python reports/prototype_13in_20261118/real_profile_20261202/tools/fe_candidate.py <fe folder> <work folder> all    # Windows Python with gmsh, PyMAPDL
./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/fe_summary.py B 0.70 p6-t20-c18 back40-r73
./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/corrections.py
./venv/bin/python reports/prototype_13in_20261118/real_profile_20261202/tools/write_readme.py
```

Private inputs and outputs (`outputs/private/`, git-ignored): the PE0 file, the E63 coordinate file, designs with the station table, section
coordinates and polar tables, the full study table, source-derived solids, specimens and contact-model folders. Public here: implementation,
provenance, check bands, rounded results without station-level columns.
