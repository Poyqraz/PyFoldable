# CT4 clevis specimen p2: process reference (saved slicer projects, reopen check, toolpath inspection)

Three kinds of statement are kept apart: *CAD* (issued mesh), *slicing* (Bambu Studio G-code stored inside the two
projects) and *physical* (**nothing here**: no part was printed or measured with these projects).

**This is a reference process, not the operator's print.** The operator's slicer project, nozzle, plate type,
filament and settings are unknown. No print was made with these projects. Figures are **renderings of the G-code
made with matplotlib, not slicer screenshots**. Every number is in `toolpath_inspection.json`, `reopen_check.json`
or `manifest.json`. `MANUFACTURING_NOTES.md` (full_rotor_20261202/manufacturing) is the earlier record and is not changed.

## 1. What is in the package

| File | Content |
|---|---|
| `CT4_01B_process_reference.3mf` | Bambu Studio project: clevis + tongue (issued STLs, issued on-edge orientation), placements, 636 project settings, sliced G-code `Metadata/plate_1.gcode` (3.96 MB) |
| `CT4_01A_process_reference.3mf` | Bambu Studio project: pins 4.70 / 4.80 / 4.90 and two clips (issued 3mf, slicer arrangement), placements, settings, G-code (0.55 MB) |
| `settings/` | flattened machine / process / filament JSON given to the slicer, the process profile default, overrides against it, the settings as saved in each project, slicer result, command line (`<repo>/` replaces the machine prefix), bed placement of the two 01B STLs |
| `reopen_check.json` | section 3 |
| `toolpath_inspection.json`, `fig_D1..D5_*.jpg` | section 4 |
| `manifest.json` | bytes and SHA-256 of every file, slicer zip URL and SHA-256, issued input hashes, geometry check, local-path scan, status |
| `tools/` | scripts that produced all of the above (header line of each says how to run it); only the slicer binary is outside the package |

Slicer: Bambu Studio 02.09.02.62, command line of the Windows portable zip (URL and SHA-256 in `manifest.json`; the
local copy was re-hashed and matches). Profiles: `Bambu Lab P1S 0.4 nozzle`, `Generic PLA`, process
`CT4 process reference 01B/01A` = user preset inheriting `0.20mm Standard @BBL X1C`.

| Setting | Profile default | 01B | 01A |
|---|---|---|---|
| `wall_loops` | 2 | 3 | 3 |
| `sparse_infill_density` / `_pattern` | 15% / grid | 100% / zig-zag | 100% / zig-zag |
| `brim_type`, `brim_width` | auto, 5 | outer_only, 3 | no_brim |
| `wall_generator` | classic | **arachne** | classic |
| `enable_support`, `support_type`, `support_on_build_plate_only` | 0, tree(auto), 0 | **1, tree(auto), 1** | 0 |

Unchanged and therefore part of the result: layer 0.2 mm, `support_top_z_distance` 0.2, 2 interface layers,
`support_threshold_angle` 30, X-Y compensations 0, `curr_bed_type` "Cool Plate" (the CLI default, **not a plate
recommendation**; bed 35 C follows from it).

Geometry (*CAD*): the meshes in the projects are the issued ones. 01B: issued STL + pure translation vs project
vertices on the bed, largest vertex distance 1.1e-5 mm, triangle counts equal (3930, 11454). 01A: each object equals
the issued 3mf object within 2.6e-6 mm; the slicer arrangement added a rotation about Z and a translation. All nine
issued STL/3MF files still match the kit's `SHA256SUMS`.

Local paths: every file and all 43 zip members (content, member names, comments, extra fields) were scanned for WSL
host paths, drive `Users` paths, Linux home and mount paths, UNC host prefixes, the Windows application-data folder
and the two build-machine user names (patterns in `tools/scan_local_paths.py`): **0 hits, nothing had to be scrubbed**
(the CLI stores bare object file names only; command lines are stored with `<repo>/`).

## 2. How to open

- GUI: *File > Open Project* in Bambu Studio 02.09.02.62 or newer. **Not tested: no GUI session was run.** After opening,
  check printer P1S 0.4, the process name and the overridden keys of the table above before slicing; set the plate
  type actually used. `different_settings_to_system` in the projects is empty (the CLI does not fill it), so the GUI's
  "modified" markers may be missing even though the values are stored.
- CLI (tested): `bambu-studio.exe --slice 0 --export-3mf out.3mf --outputdir <dir> <project.3mf>`; rebuild from the issued
  files with `tools/slice_reference.sh 01B|01A` (exact command lines in `settings/*_cmdline.txt`).

## 3. Reopen check (`reopen_check.json`)

Each delivered project was loaded alone by the CLI into a clean directory: re-slice + export (twice) and export
without slicing.

| | 01B | 01A |
|---|---|---|
| CLI return code, re-slice / export only | 0 / 0 | 0 / 0 |
| `project_settings.config` keys, differing keys | 636, **0** | 636, **0** |
| Composed mesh-to-bed transform, largest difference | 3.8e-6 mm | 1.0e-6 mm |
| Mesh vertices on the bed, largest difference | 2e-8 mm | 4.8e-7 mm |
| How the placement is stored | translation moves from the component to the build item; object order in `model_settings.config` can change between runs | same build items; object order can change |
| G-code identical, also after dropping comment lines | **no** | **no** |
| Layers | 160 / 160 | 56 / 56 |
| Filament, delivered / reopened | 5001.52 / 5001.73 mm (14.92 g both) | 383.49 / 383.49 mm (1.14 g both) |
| Slicer time estimate | 2440.4 / 2440.8 s | 863.1 / 863.1 s |
| Largest per-feature filament difference | 0.41 %: Support 54.64 vs 54.86 mm; every model feature below 0.1 % | 0.009 % |
| Toolpath distance, model beads, p99 / max | 0.001 / 0.075 mm | 0.028 / 0.17 mm |
| Toolpath distance, all beads, max | 1.99 mm (support; 0.0055 % of samples above 0.2 mm) | 0.17 mm |
| Reopened twice, one against the other | same paths (max 0.07 mm = sampling), line order differs | byte-identical |

Because the G-code is not identical, the comparison is by layer count, filament per feature, time and sampled
toolpath distance (0.1 mm sampling, nearest sample in the same layer, both ways). The export-only file has no G-code,
as expected. Inference: the 3mf keeps the vertices at 9 significant digits and re-centred, the reopened geometry
differs by a few nanometres, and the slicer rounds differently; it is a reopen effect, not run-to-run noise (two
reopen runs agree). The tree support is the only place where the path changes by millimetres.

## 4. Toolpath inspection, hinge frame (u chord toward the trailing edge, v span outboard, w pin axis)

Plate 01B: 160 layers, 14.92 g, 34 min 24 s model / 40 min 40 s total, no slicer warning. Plate 01A: 56 layers,
1.14 g, 8 min 7 s / 14 min 23 s, no warning. "Over air" = bead centreline with no model bead in the layer below.

### D1. Omitted thin regions (`fig_D1_omitted_thin_regions.jpg`)

Rule of the earlier note (mesh interval through the knuckle thickness every 0.25 mm of span per layer; "not covered" =
less than half under a bead): **19 of the 120** intervals of 0.2 to 0.4 mm and **42 of the 59** under 0.2 mm are not
covered on the clevis (mean covered fraction 0.84 and 0.29); with round bead ends drawn, 11 and 39. Tongue: all 14.
All 75 are listed with position, thickness and class in the JSON.

| Class (rule in JSON) | Clevis | Tongue | Missing section, clevis | Worst case |
|---|---|---|---|---|
| (i) running / contact face | **36** (27 under 0.2; 9 of 0.2-0.4) | 0 | 1.32 mm2 (0.26 mm3) | +w cheek, print z 20.6, v -18.9 to -16.9: 2.25 mm long, 0.06 to 0.11 mm thick, missing on 3 consecutive layers (0.6 mm of chord) |
| (ii) load-bearing section | 10 (7; 3) | 0 | 0.33 mm2 (0.07 mm3) | -w, print z 30.4, v -16.2 to -15.9: 0.5 mm long, up to 0.34 mm thick |
| (iii) free edge only | 15 (8; 7) | 14 (6; 8) | 0.72 mm2 (0.15 mm3); tongue 0.76 mm2 | tongue, print z 0.4, v 28.6 to 29.4: 1.0 mm long, up to 0.35 mm thick |

Where they are:

| Group | Count | Position | What it is (CAD + slicing) |
|---|---|---|---|
| +w cheek feather edge at the slot root | 29 (24 i, 5 ii) | print z 20.2 to 21.0 (u 8.0 to 8.8), v -18.9 to -16.7, w 1.45 to 1.59 | the cheek's trailing-edge side runs out to zero thickness at its inner face; 0.004 to 0.14 mm thick, not printed over up to 3 layers. 24 lie inside the area the tongue covers at some fold angle |
| +w cheek, ends of the single-bead edge | 5 (i) | print z 19.4 to 20.8, v -17.4, -17.2, -7.2, -5.2, -3.2 | 0.25 to 0.395 mm thick; the bead ends 0.05 to 0.2 mm short of the mesh |
| +w cheek at the pin hole | 1 (i) | print z 13.8, radius 2.60 mm, w 3.03 to 3.09 | 0.065 mm; scan line tangent to the faceted hole wall. Inference: a sampling artefact, not a wall |
| -w cheek edge | 6 (i) | print z 15.4 (v 17.6) and 28.2 to 29.6 (v -9.9 to -7.4) | 0.13 to 0.38 mm thick, bead ends 0 to 0.15 mm short |
| -w trailing-edge ridge | 20 (15 iii, 5 ii) | print z 30.0 to 32.0 (u 17.8 to 19.8), v -36.7 to -11.4 | top ridge of the body; 5 fall in the "root band" of the rule by span position only |
| tongue blade root | 14 (iii) | v 15.4 to 31.6, print z 0.2 to 0.4 and 23.2 to 26.2 | edges of the blade stub, outside the lap |

No omitted interval is on the stop wall or in the slot-root plane, and none is in a pin hole except the tangent
artefact. The 36 class (i) intervals stand for 1.8 mm2 of cheek inner face (0.25 mm x 0.2 mm each) out of 1353 mm2.
Intervals of 0.4 mm and thicker that are less than half covered: 148 (both parts); 105 lie within one 0.05 mm pixel of a
bead (scan line running along a boundary), the largest distance to a bead is 0.45 mm (bead ends at cheek rims).
**The thin-edge question is therefore located and bounded in the slice, not solved:** whether the remaining single
bead of an Arachne cheek edge and the 0.6 mm shorter feather are acceptable is a physical question.

### D2. Pin-hole roofs (`fig_D2_pin_hole_roofs.jpg`)

| | Cheek +w | Cheek -w | Tongue |
|---|---|---|---|
| Bridge beads / support beads in the hole | 0 / 0 | 0 / 0 | 0 / 0 |
| Closing layer (first layer across the hole) | print z 15.0 | 15.0 | 15.0 |
| Unsupported span of the closing layer, as printed | 0.90 mm | 0.90 mm | 0.90 mm |
| Largest one-sided step below it (layer z 14.8) | 0.675 mm | 0.675 mm | 0.65 mm |
| Roof beads over air: Overhang wall / Outer wall / Inner wall | 4.40 / 8.74 / 1.07 mm | 5.03 / 9.30 / 2.16 mm | 7.57 / 13.62 / 4.54 mm |
| of which in the closing layer | 1.30 / 0.76 / 0.44 mm | 1.74 / 0.73 / 0.96 mm | 2.62 / 0.77 / 1.79 mm |

The roof is closed by walls: layer z 14.8 narrows the hole from 2.2 to 0.9 mm (0.65 to 0.68 mm per side, about 1.6
line widths, mostly labelled Overhang wall), layer z 15.0 spans the last 0.9 mm. CAD top of the hole is print z 14.73.

### D3. Tongue stop tail, bearing flank (`fig_D3_stop_flank.jpg`)

*CAD, verified on the meshes:* the tail's flank at polar 248.0 deg (radius 15.74 to 20.50 mm, print z 4.46 to 6.24, **22.0 deg**
from the bed plane, facing the bed) coincides with the clevis stop wall (248.0 deg, radius 18.8 to 20.8 mm): distance
0.000 mm in the bearing band; the 292 deg flank is 0.3 to 2.0 mm from the clevis. Mid-plane sweep: no overlap from 0 to
+100 deg, overlap from -1 deg. So this flank is the open-stop bearing flank. (18.6 deg in the earlier note is the chord
from v -18 to -10; 4.9 mm is the height at v -18; the lowest point is the tip corner at 4.46 mm.)

*Slicing:*

| Quantity | Value |
|---|---|
| Support settings in the project | tree(auto), plate only, threshold 30 deg, top Z distance **0.2 mm**, 2 interface layers, interface spacing 0.5, XY distance 0.35 |
| Interface under the tail | 35.5 mm of path, 14.9 mm2 of bead (0.42 wide), print z 4.0, 4.2, 4.4, v -20.0 to -17.5, plan footprint 7.2 mm2 |
| First tail layer | print z 4.8: Outer wall 2.41 mm + Overhang wall 2.25 mm, all over air; 2.46 mm of it above an interface bead two layers below |
| Bearing band (radius 18.8 to 20.5 mm, 2.4 wide; print z 4.8 to 5.4) | plan area 4.07 mm2 measured (CAD 3.78) |
| - directly above an interface bead, one empty layer between | **0.87 mm2 (21 %)** |
| - directly above a support-base bead, one empty layer between | 1.50 mm2 (37 %) |
| - no support bead directly beneath within two layers | 1.70 mm2 (42 %) |
| - printed as Overhang wall / Outer wall / Inner wall | 2.40 (59 %) / 1.32 / 0.36 mm2 |
| Whole lower flank (radius 11.3 to 20.5 mm, 21.1 mm2) | interface 4 %, support base 50 %, nothing 45 %; Overhang wall 70 % |
| Beads within 1.2 mm of the flank | Overhang wall 36.7 mm, all over air (0.8 over interface, 26.5 over support base, 9.3 over nothing) |

Reading: "the flank is printed on tree-support interface" holds only for the tip. Interface exists under the
outer end of the band; the rest of the flank rests on the tree's base walls or between them, always with one empty
layer (the 0.2 mm Z gap is realised as a skipped layer; no support bead touches the model from directly below).

*Hypothesis for the print to check, not a prediction:* if the bearing band ends up displaced by the Z gap (sag into
the gap, or a skin of interface left on it), 0.2 mm along print Z is 0.185 mm normal to the flank, i.e. **about 0.54 deg**
at the 19.5 mm stop lever (0.59 deg if the full 0.2 mm were normal to the face). Sign and size are unknown.

Second supported place on the tongue (not a running face): its lower edge under the knuckle is 1.14 mm above the bed at
the pin station and rises inboard; interface there at print z 0.6 to 1.0, 27.2 mm of path.

Support position check (tongue, 1454 mm of support path): 0 mm in the pin hole; **9.0 mm of support-base path lies
beside the tongue at the height of its faces** (print z 0.2 to 7.6, v -17.1 to 1.7, radius 12.0 to 18.4 mm, i.e. inside the
lap), the nearest bead edge 0.16 mm from the face plane at nominal line width. Whether it touches is a physical question.

### D4. Cheek lower edges (`fig_D4_cheek_lower_edges.jpg`)

| | Cheek +w | Cheek -w |
|---|---|---|
| Bed contact ends at | v -5.65 mm | v -5.53 mm |
| First layer beyond the bed footprint | print z 0.4, reaches v -1.97 (3.69 mm of new edge) | print z 0.4, reaches v -1.97 (3.56 mm) |
| New edge per layer, median / max | 1.55 / 3.69 mm | 1.58 / 3.56 mm |
| Cheek thickness at that edge (median of layers) | 0.77 mm | 1.63 mm |
| Support interface under it | **none** | 78.0 mm of path, 32.7 mm2 of bead, print z 0.2 to 2.0, v 1.8 to 15.7, w -3.49 to -0.81 |
| Support beads under the cheek thickness | 0 | 614 segments |
| Overhang wall in the lower edge | 20.1 mm, **all over nothing** | 65.7 mm: 18.0 over interface (one empty layer), 1.1 over support base, 46.7 over nothing |
| Other beads over air (Outer / Inner wall) | 3.9 / 0.7 mm | 5.2 / 5.2 mm |
| Down-facing area more than 0.2 mm beyond the layer below | 11.4 mm2, 0 % supported | 27.5 mm2: 25 % above interface, 1 % above base, 74 % nothing |

Reading: tree(auto) supports **only the -w cheek**; the thinner +w cheek edge is printed in air at 9.3 deg from the bed.
On both cheeks the first two layers beyond the bed footprint (print z 0.4 and 0.6, v -5.5 to +0.5) have no support
beneath (the interface starts at v 1.8).
Support position check (clevis, 358 mm of support path): 0 mm between the cheeks, 0 mm inside either cheek outline,
0 mm in a pin hole; 102 mm lies in the slot plane below the cheek edges (position, not contact).

### D5. Plate 01A (`fig_D5_plate_01A_pins_and_clip.jpg`)

| Pin | 4.70 | 4.80 | 4.90 |
|---|---|---|---|
| CAD: shank / groove root / head | 4.70 / 4.00 / 9.0 x 1.6 mm | 4.80 / 4.00 / 9.0 x 1.6 | 4.90 / 4.00 / 9.0 x 1.6 |
| Shank, print z 1.8 to 8.2 (33 layers) | 3 wall loops + solid core, every layer | same | same |
| Shank outer loop: centre radius, width, nominal diameter | 2.137, 0.42, 4.69 mm | 2.187, 0.42, 4.79 | 2.237, 0.42, 4.89 |
| Head to shank | last head layer z 1.6 carries Top surface; first shank layer z 1.8 lies on it | same | same |
| Groove, print z 8.4 to 10.0 (9 layers), nominal root diameter | 3 loops + solid, 3.99 mm | 3.99 | 3.99 |
| Groove upper flank (CAD: flat annulus, 90 deg overhang) | 0.35 mm radial | 0.40 mm | 0.45 mm |
| First layer above it, z 10.2: outer loop | 13.4 mm, **all over air**, labelled Outer wall | 13.7 mm, all over air, Outer wall | 14.0 mm, all over air, **Overhang wall** (0.45 wide, 10 mm/s) |
| Bridge / support at the groove | none | none | none |
| Tip: z 11.0 / z 11.2 nominal diameter (CAD at layer mid) | 4.59 / 4.19 (4.60 / 4.20) | 4.69 / 4.29 | 4.79 / 4.39 |
| Top 0.05 mm of the 11.25 mm pin | not printed (56 layers) | same | same |

At the upper flank the bead centre is 0.14 / 0.19 / 0.24 mm outside the layer below; the two inner loops are supported.

Clips (numbers of clip 1; clip 2 differs by a few counts): 9.13 x 6.70 x 1.6 mm, **8 layers**. Arms (CAD 1.32 mm wide): bead stack across the width is
Outer wall | Gap infill | Outer wall in 487 of 544 sampled crossings (no inner wall; gap infill 0.10 to 0.53 mm wide);
51 crossings have an uncovered strip beside a wall, 6 a single wall. Arm covered fraction mean 0.96, minimum 0.75; whole
section 0.965. Opening between the arms: CAD 4.10, as sliced 4.15 mm (4.35 on layer 1); mouth: CAD 3.70, as sliced 3.65 mm
(0.05 mm pixels). Not-covered intervals under 0.4 mm: 18 and 25, all at the arm tips, up to 0.26 mm.

Layer time: the CLI reports plate totals only. From the G-code: layers 9 to 56 print only the three pins; commanded
Outer wall speed there is 20 mm/s (profile 200), Inner wall 20 to 34 mm/s, i.e. the cooling slow-down is at its floor
(`slow_down_min_speed` 20); move time without acceleration is 5.9 s per layer (median; 3.6 to 4.0 s in the groove
layers), below the 8 s `slow_down_layer_time` target. That is about 2 s per pin per layer.

## 5. What this corrects in the earlier note

- Tree(auto) does not support "the cheek lower edges": it supports the -w cheek edge only; the +w edge has none.
- The tongue interface (1.93 mm of filament) is under the tail tip **and** under the knuckle; the bearing flank is
  mostly above support base or nothing, not interface.
- 0.2 to 0.4 mm intervals: 19 of 120 uncovered in this project (20 in case (a2)); located and classified above.

## 6. Hypotheses until a print exists

1. The feather edge of the +w cheek (0.6 mm shorter over 2.3 mm) and the single-bead cheek edges do not affect fit or strength.
2. Hole roofs closed by a 0.9 mm unsupported span print round enough for the 4.7 to 4.9 pins.
3. The stop flank prints clean on a 0.2 mm Z gap; if not, the open-stop angle shifts by roughly 0.5 deg.
4. The +w cheek lower edge prints acceptably in air; the -w edge releases its interface cleanly; the 9 mm of support
   wall beside the tongue faces does not fuse to them.
5. The pin groove flank (0.35 to 0.45 mm, 90 deg, unsupported) seats the clip; pins printed at 2 s per layer keep their diameter.
6. The 1.3 mm clip arms made of two walls and gap infill survive snapping on.
7. Slicer time and mass estimates; opening the projects in the GUI.

## 7. Operator data to request, and the comparison to run first

Checklist (one line each):

1. Slicer project file (`.3mf` as saved, not an exported G-code only) and slicer version.
2. Printer and nozzle diameter / type.
3. Plate type and bed temperature.
4. Filament brand, type, colour, age and drying.
5. Orientation and support settings as saved (also visible in item 1).
6. Which plates of which kit were printed (CT4 p1 or p2, 01A, 01B), how many times.
7. Which pin (4.70 / 4.80 / 4.90) was fitted and whether holes were reamed.
8. Photos with a scale: slot inner faces, stop flank and stop wall, hole roofs, cheek edges (both cheeks, lower and
   trailing), pin grooves, supports before removal.

Comparison, in this order, **before** interpreting roughness:

1. Hash the geometry in their project against the issued STL/3MF (`manifest.json`: `issued_inputs`); stop if it differs.
2. Compare orientation: bed normal in the hinge frame (reference: +u, on edge) from their placement matrices.
3. Diff their `project_settings.config` against `settings/01B_project_settings_as_saved.json` (all 636 keys); list
   nozzle, layer height, wall generator, walls, infill, supports (type, Z distance, interface), brim, speeds, cooling, plate.
4. If they saved G-code, run `tools/inspect_toolpaths.py` logic on it (same named faces) and compare D1 to D5 tables;
   otherwise re-slice their project with their settings first and say so.
5. Only then map each photographed defect to the face table: support contact, overhang wall, bridge, omitted thin
   interval, or none of these in the slice (then it is a machine or material question, not a slicing one).

## 8. Limits

One slicer release, one printer profile, one filament profile, one orientation; CLI only, no GUI session, no
screenshots; rasters at 0.05 mm with nominal line widths; "over air" and "beneath" are geometric tests on toolpaths,
not surface quality; class limits in D1 (ii) are the analyst's choice; layer times are lower bounds without acceleration.
