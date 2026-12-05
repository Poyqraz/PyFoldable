# From the printed CT4 specimen to a full-rotor candidate (2026-12-02)

This record does four things: it files the first reported CT4 print as its own physical instance, checks the issued
printing instructions in a real slicer, compares the four meanings of "13 inches" as full rotors, and builds the
leading candidate as solids. **Physical qualification is false for everything here.** One print exists and was moved
by hand; nothing was measured. Every number below is geometry, a slicer toolpath, a strip-theory rotor solution on
2-D numerical polars, a hand formula or a contact solution with exploratory material values. Speeds are comparison
points; none is a permitted speed. Nothing was sent to the operator, printed or spun for this record.

Issued CT4 geometry, kits `b18c479d89c6` and `61a0ec8c12e5`, joint `3294b58688e6` and the archived records are unchanged.

## 1. The CT4 print: what the video establishes

Record: [ct4_print_observation.json](ct4_print_observation.json) (instance `CT4-print-1`; video SHA-256 `4baac5f6…a8cd0`,
69.9 s, 474×850; the video itself is not in the repository).

| Kind | Content |
|---|---|
| Seen in the video | The assembled specimen is opened and closed by hand without an apparent obstruction (00:32–00:45). At one point the two arms look roughly perpendicular; that is an appearance in the frame, not a measured angle. |
| Said by the operator | Surface quality inside the joint is poor, and a removable intermediate geometry in the slot is proposed (00:03–00:27). The parts were printed inclined (00:45–00:57). The supports came off easily; irregularities remain, particularly in internal regions (00:58–01:09). |
| Owner's clarification | "Supports" means printed supports underneath the parts. It does not mean a brim. |
| Not supplied | Slicer project, print orientation and angle, support type, placement and interface settings, material and layer settings actually used, which pin (Ø4.70 no notch, Ø4.80 one notch, Ø4.90 two notches) was fitted, whether the files came from kit `b18c479d89c6` or `61a0ec8c12e5` (their parts are identical), every dimension, the fold angle, stop seating, force–displacement, strength, fatigue, speed. All of these are `null` in the record. |
| Not inferred | No print angle from the operator's gestures; no friction, material property or safe speed from the video; the F1S Ø3.80 pin observation is not transferred. |

The state of CT4 is therefore: **printed, assembled, manually articulated; qualitative evidence only; dimensions and
load measurements not supplied; physical qualification absent.** The app no longer says the kit was not printed, and
does not say it passed anything. Measurements still enter through the kit's own trial record (`deneme_kaydi.json`),
which is unchanged.

## 2. Manufacturing: the issued instructions in a real slicer

Full evidence: [manufacturing/MANUFACTURING_NOTES.md](manufacturing/MANUFACTURING_NOTES.md), `manufacturing/slices.json`
(toolpath numbers, file hashes), `manufacturing/mesh_facts.json` (CAD mesh only) and five renderings of the real G-code.
Slicer: Bambu Studio 02.09.02.62, the official Windows portable zip run from its command line (no installation);
P1S 0.4 mm, Generic PLA, 0.2 mm, 3 walls, 100 %. Saved projects, flattened settings and G-code of every case are in
the git-ignored `outputs/manufacturing/<case>/` with their SHA-256 in `slices.json`.

**These slices are a labelled reference case and candidates. None reproduces the operator's print**, whose
orientation and support settings are unknown.

What slicing the issued package shows (the package had never been sliced):

1. **The slot and the pin holes need no support on edge.** With the issued orientation (both parts standing on the
   fold-side edge flat, layers stacking along the chord) there is no support, bridge or overhang toolpath between the
   cheeks, and no bridge at either pin hole. That claim of the printing guide holds.
2. **The guide's "supports off" leaves the tongue's stop tail starting in air.** The tail's lower flank begins at
   print height 4.8 mm with nothing under it and stays a separate island for 17 layers (0.2 mm each). Bambu Studio warns
   "floating regions… enable support generation". In the hinge frame that flank lies along the ray at 248° from the
   chord axis, which is the tail's centre (270°) minus its half angle (22°): **it is the flank that bears on the stop
   wall** for this forward-folding joint (`clevis.sweep` uses the same flank). A functional contact face is thus
   printed as an unsupported 18.6° overhang. The guide does not mention it.
3. **The cheeks' lower edges** leave the bed outboard and rise at about 9° under the pin hole; they print unsupported
   as shallow overhang walls.
4. **Thin cheek edges are dropped.** With the profile's classic walls, 118 of 120 mesh intervals 0.2–0.4 mm thick are
   not printed; Arachne walls print 100 of the 120.
5. **Documented settings do not slice exactly as written:** 100 % infill is rejected with the profile's grid pattern
   (rectilinear was used), and the issued 01B 3MF needs re-arranging on the plate.

Options compared on plate 01B (times and masses are slicer estimates):

| Case | Orientation | Supports | Support mass | Support between cheeks / in pin holes | Functional faces |
|---|---|---|---|---|---|
| a | on edge (issued) | off | 0 | none / none | tail stop flank in air; slicer warning |
| e | on edge | tree, build plate only, Arachne walls | 0.18 g | none / none | tail flank and cheek edges on support from the bed; no warning |
| b2 | on edge | normal (auto) | 1.09 g | yes / fills both holes | running faces and holes touched by support |
| c1, c3 | flat | normal / tree | 3.5 / 2.8 g | 146–162 mm of support filament in the slot | upper cheek's running face on support interface or bridged; whole lower skin on support |
| d, d2 | 45° about the span | normal / tree | 1.7 / 1.0 g | support in the closed slot root | one running face is a 45° down-facing wall |

**Diagnosis of the reported roughness (hypotheses, none confirmed for this print).** Three mechanisms are compatible
with what was reported, and they are different surfaces:

- *Support contact on running faces.* Any orientation other than on-edge, or generic "normal" supports on edge, puts
  support interface on the inner cheek faces, in the pin holes or in the closed slot root (cases b2, c, d). "Inclined"
  plus "supports underneath" matches this family, and the slicer's own warning in the issued orientation invites
  switching supports on.
- *Unsupported overhang.* On edge without supports, the tail's stop flank and the cheek lower edges print in air or
  as shallow overhang (case a).
- *Layer stair-stepping and seams* on the curved blended skin, which no support choice removes.

Not every visible line is damage: layer lines on the curved skin are expected at 0.2 mm. Which mechanism dominated
cannot be decided without the operator's project or photographs of named faces.

**The operator's removable intermediate geometry.** On edge the slot needs nothing in it, so a sacrificial insert
there solves no problem. Flat or inclined, an insert would come out in one piece (the slot is open outboard and on
both chord edges) but the upper running face would still be printed over a gap, so it removes the removal problem,
not the surface problem. No sacrificial solid was modelled; the structural parts were not changed.

**Material axes follow the print transform.** The on-edge candidate (e) uses the issued transform, so the layer
axes are the ones the stored contact solutions already use (clevis and tongue: layers stack along the chord). For
the flat alternative the layers stack along the pin axis; the three reference cases were solved again with those
axes (`manufacturing/fe_ct4_flat/`, same script, mesh and loads; an isotropic stiffness, so only the material-axis
reading changes):

| Case | Part | Tension across layers [MPa] | Interlayer shear [MPa] | In-plane maximum [MPa] |
|---|---|---|---|---|
| pull 207 N | clevis | 16.1 → 3.4 | 13.5 → 6.7 | 28.4 → 29.2 |
| pull 207 N | tongue | 14.5 → 5.3 | 14.5 → 4.2 | 24.0 → 27.2 |
| stop 242 N·mm | clevis | 2.5 → 2.1 | 4.9 → 3.1 | 2.2 → 3.3 |
| stop 242 N·mm | tongue | 4.2 → 2.4 | 4.1 → 0.7 | 9.4 → 10.1 |
| combined reference | clevis | 14.4 → 3.7 | 12.1 → 5.3 | 26.6 → 26.6 |
| combined reference | tongue | 15.9 → 6.5 | 16.5 → 5.2 | 26.5 → 28.1 |

(on edge → flat; part maxima at nodes, all three flat runs converged.) Flat printing takes the load off the layer
bonds: across-layer tension falls to a quarter to a third and the in-plane stress rises by 0–13 %. With the
screening allowables of the previous record (20 MPa across layers, 40 MPa in plane) the governing ratio moves from
16.1/20 to 29.2/40, a modest gain, and it is bought with support on the running faces (cases c). The allowables are
literature screening values, not measured on this filament.

**Selected approach (provisional): case (e).** Issued on-edge orientation, 0.2 mm, 3 walls, 100 % rectilinear,
3 mm outer brim on plate 01B, Arachne walls, tree supports from the build plate only. It keeps every running face
and both holes free of support, supports the stop flank and the cheek edges from outside for 0.18 g, clears the
slicer warning and prints the thin cheek edges. What it costs: the stop flank sits on support interface instead of
in air (to be judged on the print), and the joint stays loaded across its layers. It is a slicing result, not a
physical one.

## 3. Four families of "13 inches" as full rotors

Dimensional contract (`pyfoldable/prototype/rotor_family.py`): R shaft centre to tip, h shaft centre to hinge, b hub
radius, D = 2R. A: D = 330.2 mm. B: R = 330.2 mm. C: h = 165.1 mm, R = h + outer length. D: h = 330.2 mm from the
shaft or b + 330.2 mm from the hub edge; the origin is an input and has no default. The parent blade is the project
template scaled alike (chord, trailing-edge thickness and hub with R), so the stored XFOIL polars of the same
normalised sections apply at the same r/R with each rotor's own Reynolds and Mach numbers. It is a reconstructed
project blade, not the manufacturer's CAD.

Study: `tools/family_study.py` → [families.json](families.json). 105 candidates (5 family/origin grids × 7 hinge
fractions 0.50–0.80 × 3 joint variants: CT4 as issued; CT4 pin/hole/tongue/cheek/gap interface with planar dimensions
scaled; everything scaled). Ranges and exclusion rules were fixed before the run and are in the file.

- **Baseline reproduced:** the CT4 joint identity from the current code equals the issued one; BEM thrust and power
  of the reference blade are within +0.02 to +0.11 % of the stored comparison.
- **Matched nonfolding references at common thrust and forward speed** (the 13-inch reference at 8 m/s and 6000 RPM
  gives 7.41 N for 108.7 W shaft power): R = 220 mm needs 3721 RPM and 97.5 W; R = 275 mm 2625 RPM and 92.5 W;
  R = 330 mm 2004 RPM and 90.7 W (−17 % power, one third of the speed). Hover is not ranked with T·V/P.
- **Family D (R ≥ 413 mm) is not covered:** no equal-thrust speed lies inside the polar data (Reynolds range), so
  no load is computed for it. That is missing coverage, not a failure of the family.
- 26 candidates pass the screening; 79 are excluded with their reasons kept (no equal-thrust speed 42, centrifugal moment unseats the blade 24, lap disc wider than 1.5 chords 22, no fold 21, part longer than the bed diagonal 17,
  thickness ratio above 25 %, …; a candidate can have several).

Retained candidates that are not dominated (screening values from blade sections, at each rotor's equal-thrust
speed; the knuckle's own mass is not in a strip value):

| Candidate | D [mm] | h/R | RPM | Shaft power [W] | Centrifugal [N] | Thickness ratio in the joint zone | Surface deviation [mm] | Tongue bearing [MPa] | Parts inner / outer [mm] |
|---|---|---|---|---|---|---|---|---|---|
| A-h99-ct4 (the issued CT4 joint, h/R 0.60) | 330.2 | 0.60 | 6000 | 108.7 | 168 | 25 % | 1.85 | 14.0 | 103 / 87 |
| C-h165-L71-interface | 471.7 | 0.70 | 3333 | 95.6 | 139 | 20 % | 1.49 | 11.6 | 170 / 100 |
| C-h165-L89-interface | 508.0 | 0.65 | 2968 | 94.0 | 188 | 17 % | 1.07 | 15.7 | 171 / 120 |
| B-h215-interface | 660.4 | 0.65 | 2004 | 90.7 | 245 | 13 % | 0.33 | 20.4 | 222 / 157 |
| **B-h231-interface** | 660.4 | 0.70 | 2004 | 90.7 | 193 | 14 % | 0.57 | 16.0 | 238 / 140 |

What the comparison says: in the 13-inch blade the 6.5 mm knuckle is about twice the section thickness, so the
section must be thickened to 25 % (the surface cost measured in the previous record). In a 26-inch blade the same
knuckle fits a 12 % section almost unchanged (deviation 0.3–0.6 mm), the pin load at equal thrust is about the
same as CT4's, and shaft power is lower. Scaling the whole joint instead (variant "scaled") halves the bearing
stress but brings the 21–23 % thickening back. The owner's PE0 file makes the same point from the vendor side: the
source blade is about 8 % thick against the project's 12 %, so the CT4 knuckle is 2.6–4.4 times the source section
thickness at 13 inches and 1.3–2.2 times at 26 inches (rounded ratios only; see §5).

## 4. The leading candidate as solids: B-h231-interface

`tools/candidate.py B 0.70 interface` → [candidate.json](candidates/B-h231-interface/candidate.json),
`rotor.png`; identity `70da8751829d`, joint `518caa66b6f5` (a new identity; the CT4 joint `3294b58688e6` is its
parent and is unchanged). D = 660.4 mm, hinge at 231.1 mm, hub radius 30 mm, moving blade 99.1 mm. The STEP files
(rotor open and folded, 21 MB each) are generated by the tool and are not committed; their hashes are in the record.

| Quantity (model values, at the equal-thrust point 2004 RPM, 8 m/s) | Value |
|---|---|
| Rotor mass (two blades, hub, printed pins, clips; 100 % PLA) | 298.6 g; moving blade 16.4 g |
| Rotor thrust / shaft power | 7.41 N / 90.7 W (13-inch reference: 6000 RPM, 108.7 W) |
| Centrifugal force of the moving blade | 188.9 N |
| Moment about the pin, with aerodynamic load | 705.5 N·mm, seating (stop force 18.1 N at 39 mm) |
| Seating moment over pin friction moment | 4.9 |
| Governing hand row | tongue bearing 15.9 of 40 MPa: screening speed 2250 RPM at safety factor 2, **1.12 × the equal-thrust speed** |
| Next rows | cheek bearing 2663 RPM, tongue shear-out 4432 RPM, cheek root 5130 RPM, pin bending 5198 RPM |
| Fold of the joint alone (1° steps) | clear to 96°, first contact 97° (travel law 94.8°); stop engages |
| Whole rotor (hub, opposite blade, pin, clip; 5° steps, last pose 95°) | no overlap, no unresolved pose |
| Both blades folded (30°, 60°, 96°) | no overlap |
| Play from the clearances | axial float 0.5 mm, rocking 0.39°, radial 0.1 mm; the fold limit stays 96° with rocking |
| Displaced-pose check (39 poses × 5 angles) | 18 poses overlap at the open pose only, none while folding: a fit question at the stop and pin, reported |
| Surface in the joint zone | no step; smooth deviation 0.57 mm; thickness ratio 14.2 % (CT4 in the 13-inch blade: 1.85 mm, 24.6 %) |
| Folded envelope at 96° | 536 mm long, 197 mm wide (deployed 660 mm) |
| Print fit, P1S bed 256 mm | inner blade 239.6 mm (fits along an axis), outer 140.1 mm, hub 60 mm; bounding boxes only |

What this says. The surface aim is met far better than in the 13-inch blade, power is lower and the blade seats.
The price is twofold: the forward fold of 96° shortens the rotor by only a fifth, and with the CT4 pin interface
the tongue bearing row leaves 12 % of speed above the equal-thrust point at safety factor 2. That margin is a hand
formula with a literature allowable; no contact solution exists for this candidate, and the CT4 contact results are
not transferred to it. A thicker tongue or the scaled variant buys bearing margin and gives back thickness (§3).
The specimen draft of this joint is in `candidates/B-h231-interface/specimen/`; its two slices are in §8 of the manufacturing notes.

## 5. The genuine PE0 source

- `13x55MR-PERF.PE0`, SHA-256 `2972e1b9…150c30f`, version v2025-1001, 51 stations, parsed with the current
  importer (`pyfoldable.core.apc_pe0.parse_apc_pe0`) and reported with `examples/report_local_pe0_geometry.py`
  (exit 0). The file and the full report stay in the git-ignored `outputs/private/pe0/`; **no vendor bytes or
  station table are in this commit**. `families.json` carries rounded bands over the hinge-fraction range only
  (thickness ratio, knuckle over section thickness, chord ratio), no per-station value.
- The repository's synthetic APC fixtures were not used for this.
- **Not reconstructed:** the source declares E63 and APC12 sections with thickness scaling. No coordinate set of
  either is in the repository and none was downloaded, so the source blade was not rebuilt as a solid and no polar
  was computed for it. The candidates use the project's NACA2412-based template, a different and declared geometry.

## 6. Next physical prototype (a recommendation; nothing was sent or started)

**Recommended: one more short specimen print, not a full rotor yet.** Two objects on one P1S plate set, both on
edge with case (e) settings:

1. **CT4 again, unchanged geometry** (kit `CT4_clevis_specimen_p2/`, plates 01A and 01B). Purpose: separate the
   three roughness hypotheses of §2. The only variable against the first print is the process, and this time it is
   recorded.
2. **The B-h231-interface specimen draft** (`candidates/B-h231-interface/specimen/`; it reuses the CT4 pins and
   clip). Purpose: the first physical look at the joint in the thin 12–14 % section, where the surface gain is
   claimed; it also tells whether the 60 mm tall on-edge clevis prints cleanly. It is a draft: issuing it as a kit
   (protocol, predictions, drawing) is the step before it goes to the operator.

What to record, so that the print becomes evidence: the saved slicer project (3MF) and filament; photographs of
named faces (both inner cheek faces, slot root, both pin holes, tail stop flank, outer skin); which pin enters the
unreamed holes; slot width, tongue thickness and hole diameters; the fold angle at the stop; and only then the
force–displacement steps of the p2 protocol.

Why not the full 660 mm rotor now: its fold clearance, strength rows and loads are model values resting on a joint
whose printed fit is unmeasured, its parts are 238 and 140 mm long, and there is no motor, thrust or aircraft
requirement to size it against. The short specimen answers the open manufacturing question for about 45 g of
filament. No spin test is proposed.

## 7. How to reproduce

```bash
./venv/bin/python reports/prototype_13in_20261118/full_rotor_20261202/tools/family_study.py [path/to/13x55MR-PERF.PE0]
./venv/bin/python reports/prototype_13in_20261118/full_rotor_20261202/tools/candidate.py B 0.70 interface
./venv/bin/python reports/prototype_13in_20261118/full_rotor_20261202/tools/specimen_draft.py B 0.70 interface
./venv/bin/python -m pytest tests/prototype/test_rotor_family.py tests/ui/test_prototype_ui.py -q
```

In the app: *Prototip* → "Tam rotor adayı (dört boyut ailesi)": choose family, hinge position and joint variant,
run the bounded study of that family, read the stored solid record of a candidate that has one, download it.
Changing an input hides the previous study.

## 8. Limits

- No measurement of the CT4 print exists; the model's clearances, stiffness and friction are uncalibrated.
- Polars are 2-D XFOIL results of the project sections; rotors above R ≈ 330 mm leave their Reynolds range.
- Aerodynamic loads are span-line resultants per annulus: no pitching moment, no torsion about the span.
- The candidate has hand-formula strength rows only. No contact solution, no mesh study and no deformation
  coupling exist for it; the CT4 contact results are not transferred to it.
- Motor, aircraft, required thrust and speed are not given; the comparison thrust is the reference blade's own.
- Slicer times and masses are estimates; no toolpath of the full-size blade parts was made.
