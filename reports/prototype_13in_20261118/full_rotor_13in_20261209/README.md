# 13-inch full rotor R13: a 330.2 mm derivative of S95R for PLA and ASA on the P1S (2026-12-10)

Engineering note of Increment 22. Nothing here is a print, a measurement, a powered run or a strength qualification
(`physical_qualification` false in every file). The 660.4 mm S95R rotor, its kit and the short specimens stay as issued; this
record supersedes only the instruction to print S95R.

**Release status: prepared for an unpowered form-and-fit print, not printed.** The assembly is 330.2 mm tip to tip, the four
printed parts are closed meshes, the mechanism clears its checked path, both material projects are sliced and re-sliced
after reopening, and the operator note names what to print. No print job was sent, no hardware was bought, no operator was
contacted. Open items are in section 5.

Files: [`operator/OPERATOR_NOTU.md`](operator/OPERATOR_NOTU.md) (Turkish operator note), [`operator/GOZLEM_FORMU.md`](operator/GOZLEM_FORMU.md)
(Turkish measurement form, one per material set), [`candidates.json`](candidates.json), [`fold_end_R13.json`](fold_end_R13.json)
(and A70, A60), [`candidates/`](candidates) (motion), [`hub_R13.json`](hub_R13.json), [`print_R13.json`](print_R13.json),
[`openings.json`](openings.json), [`solidworks_R13.json`](solidworks_R13.json), [`slicer_summary_R13.json`](slicer_summary_R13.json).
Tools: [`tools/r13.py`](tools/r13.py) (keys, rules, commands), [`tools/parts.py`](tools/parts.py) (hub, print export),
[`tools/sw_public.py`](tools/sw_public.py), [`tools/slicer_public.py`](tools/slicer_public.py). The owner-private package
(native SolidWorks assembly, STEP/STL, Bambu Studio projects, to-scale pictures, slicer previews, hashes) is
`outputs/private/full_rotor_13in_20261209/package/PAKET.json`, revision **R13.1**.

## 1. What changed and what did not

- Target: **330.2 mm deployed diameter** across the two tips (radius 165.1 mm from the shaft axis), the whole rotor.
- **Not a scaled S95R.** No mesh was scaled. Family "A" of `rotor_family` places the printable source blade's stations at
  330.2 mm (`common.parent`), the same reconstruction, airfoil and twist as before; no operating point is inherited (the 1751
  rpm and every 26-inch load, Reynolds number and flow coefficient stay with S95R).
- Three parameter groups, kept apart in `tools/r13.py`:
  - *aerodynamic geometry*: stations, chord, twist, sweep, camber and tip taper of the source blade at 330.2 mm;
  - *mechanical geometry*: hinge at r/R 0.60, lap radius 0.73 chord, pin at 55 % chord, forward fold, stack `p45-t16-c12`
    (pin 4.5, tongue 1.6, cheek 1.2, knuckle 4.5 mm, hole 4.7), seats, deployed stop, folded stop at 95 deg; in-plane joint
    sizes follow the local chord at the hinge; S95R's 660-specific values (envelope zones, face land, tail root fillet) are
    scaled with the ratio of the local chords (value private);
  - *manufacturing allowances* (absolute, provisional): axial gap 0.25, radial 0.3, face 0.3 mm, stop clearance 0.5 and facet
    0.3 mm, fills 0.8 mm (cheek and tongue, tongue fill raised flush), bite root radius 0.8 mm, tip chord floor 4.0 mm.
- Kept from S95R's lineage: corrected tip, envelope blend, separate fixed-cheek and moving-tongue fills, deployed stop, folded
  stop with pad and facet, bite-root relief. Not adopted: the 3-degree slot lean and T4C (the 13-inch evidence did not need
  them).
- **Pivot S3C, one stack** for CAD, bill of materials and clearance (`clevis_kit.PIVOT_HARDWARE["S3C"]`, test
  `tests/prototype/test_full_rotor_13in.py`): stainless sleeve 4.5 x 3.2 as the pin, cut to the knuckle + 0.15 (largest
  + 0.35); ISO 7089 M3 washers both ends; NBK SSH-M3 ultra-low head 6.0 x 1.3, hex 1.5 (maker's page) on the **suction side**;
  ISO 4035 M3 thin nut on the pressure side. The button-head versus low-head discrepancy of the S95R assembly record does not
  exist here. Washer and nut sizes are standard-table values not read on a source. Screw length 8 mm: washer, sleeve, washer
  and nut take 7.45 to 7.65 mm, so its end stands 0.35 to 0.55 mm beyond the nut (under one 0.5 mm pitch with the longest
  sleeve); 10 mm is the fallback if it does not reach the nut's face; the maker's list of lengths was not read. The issued pivots and the CT4 joint identity are unchanged (tested).
- **Sides.** The suction side is +n (the pin axis points to it; the blade's camber is convex toward +z). `pivot_solids` draws
  the head at -n; as for S95R, the stack is installed turned over (head on the suction side). Washers, sleeve and seats are
  the same on both ends, so the printed parts are unchanged. The motion and access checks ran with the drawn stack
  (`motion.json` labels the screw side -w and the nut side +w): head and nut stay 1.7 to 2.5 mm from the tongue there, and
  the swapped heights (head 1.3, nut 1.8) were not re-run; turned over, the wrench works from -n, not re-checked.
- **Hub.** S95R's collared root shank and split hub with only the blade-interface sizes changed (shank 8, collar 11, hub
  33 x 12 mm, socket fit 0.15 mm, clamp 4 x M3 on 27 mm at 65 deg). **Motor interface UNRESOLVED**: no shaft bore, no bolt
  pattern.

## 2. Feasibility and selection (inherited method, new solids)

| | A70 (similar station, r/R 0.70) | A60 (r/R 0.60) |
|---|---|---|
| full blades and short joint built as valid single solids | yes | yes |
| tongue tab ring / stop tail present | 0.99 / 1.00 of drawn | 0.99 / 0.99 of drawn |
| cheek fill, tongue fill, pad, facet | present | present |
| nominal fold (full blades), fold end by bisection | 95.0000 / 95.0001 deg | same |
| thickened section within the family screen's 25 % | no | yes |
| knuckle over its own section (thinnest first) | 2nd | 1st |
| largest hand row, centrifugal, 3000 / 4500 / 6000 rpm (SF 2) | 0.19 / 0.43 / 0.76 | 0.30 / 0.67 / 1.19 |
| screen, higher couple path at 6000 rpm | 0.65 | 0.96 |

**Selected R13** = A60's joint and blade under its own identity
(`SA-h99-p45-t16-c12-fwd55-r73-r13sel-s3c-tip4-fs95-rt8-cf8-tf8-fl`, joint
`01350ebbaf24fc546b8dd64cf43d7672193d7324246eaa9dfc78e7cde5f78f26`): A70's thickened section is beyond the screen's 25 % and
its knuckle stands higher over its own section; A60 carries more load per speed, acceptable for an unpowered print. A55 was
not needed.

**The earlier 13-inch attempt** (`real_profile_20261202`, `SA-h99-p8-t20-c14-back40-r73`) failed because the kernel lost the
tongue's tab; the build now refuses such a body, and both candidates keep 0.99 of the tab ring: **that constraint no longer
blocks**. Its screen put every 13-inch arrangement's higher couple path at or above 1.0 at 5433 rpm; with this stack and the
forward fold it is 0.79 (A60) at 5433 rpm: **a speed limit, not a geometric impossibility**. New conflict: the 1.6 mm tongue is
below the old screen's five extrusion widths (2.0 mm); the slicer prints it solid with four wall lines (section 3).

## 3. Newly computed checks

**Motion** (S3C, 81 of 81 poses, 3104 states, none unresolved; in-plane float 0.2 mm):

| Definition | R13 | S95R, for comparison |
|---|---|---|
| nominal (rigid, designed stop, pad on facet) | 95.00 deg | 95.00 deg |
| every played pose clear | 1.0 to 94.0 deg | 1.0 to 94.5 deg |
| passable with reduced float | to 94.5 deg | to 94.5 deg |
| first contact with play | 94.25 deg (one pose), 18 poses at 94.5 | 94.75 deg (19 poses) |
| at 95.0 deg | 44 clear, 32 sliding, 5 binding inside the joint | 42 / 24 / 15 |
| physically measured | none | none |

The first contacts with play are **not the pad**: joint-internal sliding, the outer blade's shoulder on a cheek rim (new
versus S95R) and a tongue face on a cheek or the pocket roof. Washers stay at least 1.21 mm from the tongue; both seat rings
are fully supported; tool access is free open and folded; nothing else (hub, opposite blade, opposite hardware) is within
reach of a folding blade. Fold end ([`fold_end_R13.json`](fold_end_R13.json)): last clear 95.0000, first contact 95.0001 deg,
one contact piece, no kernel failure.

**Deployed surface, both sides** ([`openings.json`](openings.json); S95R's ray survey, run with S3C on a 0.1 mm grid where S95R
used 0.2 mm, about the same rays per chord; shares of the joint window's plan area):

| Case | open, suction side (+w) | open, pressure side (-w) | through (no printed material) |
|---|---|---|---|
| R13 nominal | 0.122 | 0.272 | 0.029 (pivot hardware closes about a third of it) |
| S95R nominal | 0.130 | 0.245 | 0.024 |
| R13, axial play taken to +w / -w (0.24 mm) | 0.104 / 0.390 | 0.401 / 0.261 | 0.029 |
| S95R, the same | 0.112 / 0.372 | 0.338 / 0.236 | 0.024 |

Most open area is shallow (floor 0.1 to 0.5 mm below the skin): 0.050 suction and 0.166 pressure of the window; floors deeper
than 1 mm are 0.006 and 0.007. The pattern is S95R's at a slightly larger share. These are recesses and through-openings
against the continuous loft; height steps and tangent changes were not measured separately, and seams narrower than the grid
can fall between rays.

**Tip and size.** The tip section's chord lies off the span axis, so the generator's tip reaches past 165.1 mm (by a private
amount); the printed outer blade is the generator's intersected with the 165.1 mm circle (0.44 mm³ removed). Measured on the
deployed solids: **tip radius 165.100 mm, tip to tip 330.200 mm**; in SolidWorks on each blade of the assembly: **165.100 /
165.100, 330.200 mm**. Placing the stations so that the tip ends at 165.1 mm gave an invalid outer body (not used).

**Export.** The full-blade export defect was reproduced privately in this repository's own path (build123d and OCP here, not
the reviewer's CadQuery 2.7.0): `build123d.export_stl` skips a face that OCCT leaves without triangles; on S95R's outer blade
1 face, 393 open edges after welding (the brief's inspection saw 2 faces, 219 edges in its path). `cad.tessellate` now finds
such a face, meshes again finer, then with same-surface faces merged (volume-bounded) and raises if a face is still left out;
`cad.write_closed_stl` welds, drops collapsed triangles, orients outward and refuses to write an open mesh; the print export
(`tools/parts.py`) reads each file back. Tests (`tests/prototype/test_mesh_export.py`): the counts on hand-made meshes, the
re-mesh path with a forced missing face (monkeypatched, not a real seam defect), and a real solid with a bore written and
read back; the S95R case itself stays a private reproduction (`outputs/review/r13/s95r_export_check.py`), its STEP being
private. On R13 the plain mesh left no face out, so the fallback was not exercised. All four R13 parts: 0 untriangulated
faces, 0 boundary / non-manifold edges, 0 orientation conflicts, 0 degenerate triangles, one component each, closed on
read-back; mesh over solid volume 0.996 / 0.993 / 1.000 / 1.000. No bore or gap was patched.

**Native assembly** ([`solidworks_R13.json`](solidworks_R13.json)): SolidWorks 2023; each STEP imports as one solid (volume
within 1.1e-4 of the generator's); six components, blade 2 the same parts turned 180 deg about z (not mirrored). No overlap
deployed, at 95 deg folded (the pad touches the facet, 0 mm³; the opposite sign would overlap by about 1 mm³), or after save,
close and reopen. The deployed STEP re-imports as six one-solid components; its largest volume deviation from the native part
is 2.46e-5 (0.10 mm³ on one hub half), outside the 1e-5 bound set before the run, which was not loosened.

**Mass and exploratory loads** (design model, PLA 1.24 g/cm³, nothing weighed): inner blade with root 10.03 g, outer blade
3.13 g, hub halves 5.12 and 5.15 g, steel pivot 1.62 g per blade; rotor 39.84 g; polar moment 2.15e-4 kg·m². For ASA scale the
printed parts by its density over 1.24 (grade unknown). Centrifugal only, no aerodynamic load, SF 2, exploratory PLA
allowables:

| | 3000 rpm | 4500 rpm | 6000 rpm |
|---|---|---|---|
| outer blade centrifugal force [N] | 35.6 | 80.0 | 142.2 |
| seated on the deployed stop | yes | yes | yes |
| largest joint hand row (bearing on the cheeks) | 0.30 | 0.67 | 1.19 |
| screen: higher couple path | 0.24 | 0.54 | 0.96 |
| hub collar/shank, across the layers | 0.22 | 0.48 | 0.86 |

Not a speed approval; no ASA allowable is assigned; the S95R bite-root (about 0.89) and tongue-hole (about 1.002) ratios are
not carried over and were not recomputed at this size.

**Slicing** ([`slicer_summary_R13.json`](slicer_summary_R13.json); Bambu Studio 02.09.02.62, P1S 0.4, Generic PLA / Generic
ASA, 0.20 mm Standard, 3 walls Arachne, 100 % infill, Textured PEI assumed): one plate per material carries the whole rotor
(2 inner, 2 outer, both hub halves). Blades stand on the leading edge with the pin axis horizontal, so the tongue and slot faces
are walls and the slot needs no support in its closed part; hub halves lie on their outer faces. Estimates (not measurements):
PLA 1 h 40 m, 39.7 g; ASA 1 h 39 m, 32.3 g; brim 8 mm. Reopened in a fresh slicer process: same settings, toolpaths not
bit-identical (a few millimetres of path). Inspection: tongue 4 wall lines, no infill or gap, prints solid; hub wall at the
clamp hole 3 lines; tongue and slot faces formed by wall lines on 99.4 to 99.96 % of samples (the cheeks' second level, at
the bore rim, 98.3 %); no support in any bore; the two copies of each blade within 0.12 mm; tip's last 10 mm: 97.3 % filled,
0.67 % core gap between two outer walls (3.7 % in the end region 0.45 to 3 mm; classic walls would clear it but worsen the
joint, so Arachne kept).

## 4. Inherited evidence (not re-established here)

S95R's flow and contact solutions, its bite-root and tongue-hole ratios, its fold-end impact estimates and its hand checks
belong to the 660.4 mm rotor; the joint family, the fill strategy, the stop geometry and the played-motion method are
inherited as methods and re-run here on new solids; the CT4 manual observations remain the only physical observations of
the lineage.

## 5. Unknowns and open conflicts

- **Facet over support:** in the chosen pose the folded-stop facet prints over support interface (about 0.1 mm deeper than
  drawn); the only other pose fills the slot with support. Measure the fold end before dressing.
- **Inner-blade adhesion:** each inner blade stands on two small first-layer islands; plate support around them keeps the
  brim away (outer blades and hubs are one brim region each with the 8 mm brim). Not tried: brim ears, a support gap at the
  islands, tree support, a raft, a sacrificial foot from CAD.
- **Bore crowns** close over air; check that the 4.5 mm sleeve passes.
- **Tongue 1.6 mm** below the old 2.0 mm rule; prints solid, strength not assessed.
- **Hub clamp wall 1.3 mm** (S95R about 3.9); motor interface undesigned.
- First contact with play inside the joint, not at the pad (94.25 to 94.5 deg).
- Not measured on R13: height steps and tangent changes of the deployed surface; the tail's small stop face; any FE or contact
  solution; bite root, tongue hole and stop impact at this size. The final solid was compared back to its sections only by
  the loft's skin check (largest 0.04 mm) and the tip trim.
- The SolidWorks assembly holds the four printed parts only (no pivot or hub hardware); its STEP re-import missed the 1e-5
  volume bound set before the run (2.46e-5).
- Pictures: "before" is S95R's set in the joint-continuity package; "after" is this package's SolidWorks views (distal blade,
  deployed joint from both sides, folded stop, open rotor with 330.2 mm) and the slicer layer previews. None is public.
- Hardware: nothing bought or measured; washer, nut and screw length not read on a source; the sleeve listing's address and
  tolerances were not recorded.
- Filament grade, build plate and ASA density unknown; generic profiles used.
- Owner decisions: accept the 1.6 mm tongue against the 5-width rule; accept the 1.3 mm clamp wall; whether the hinge station
  in spec names (h99 = r/R 0.60 of the public diameter) needs to stay private.
- Powered operation, fatigue and material qualification are not established.
