# CT4 clevis specimen: slicer evidence for the printing proposal

Scope: the issued package `reports/prototype_13in_20261118/CT4_clevis_specimen_p2/` (not modified) sliced in a real
slicer for the first time. Every number below is in `slices.json` (toolpaths, slicer results, file hashes) or
`mesh_facts.json` (CAD mesh only). Images are **renderings of the real G-code made with matplotlib, not slicer
screenshots**.

**Three kinds of statement are kept apart:** *CAD* (from the STL mesh), *slicing* (from Bambu Studio G-code) and
*physical* (nothing here: no part was printed or measured for this note).

**None of these slices reproduces the operator's print.** His slicer project, orientation and support settings are
not available. Cases (b) to (e) are manufacturing candidates, not reconstructions.

## 1. What was run

| Item | Value |
|---|---|
| Slicer | Bambu Studio 02.09.02.62, command line of the Windows portable zip (no installer, no admin) |
| Source | `https://github.com/bambulab/BambuStudio/releases/download/v02.09.02.62/Bambu_Studio_win-v02.09.02.62-20261124164959.zip` |
| Size, SHA-256 | 434 154 787 bytes, `e99a704660a25beadfe4fb6a0ca18f9e4ecabcf044e9a8da002ed9365921d343` (equals the digest published by the release API) |
| Extracted to | `outputs/tools/bambustudio_win/x/` (git-ignored) |
| Not used | Linux AppImage of the same release (187 402 744 bytes, `1324e55a...838fe7`), extracted to `outputs/tools/bambustudio/`: `ldd` reports `libwebkit2gtk-4.1.so.0` and `libjavascriptcoregtk-4.1.so.0` not found on the WSL host (it has 4.0). Fixing that needs a system package install, which was not authorised, so it was never started. |
| Profiles | machine `Bambu Lab P1S 0.4 nozzle`, process `0.20mm Standard @BBL X1C` (the P1S default print profile), filament `Generic PLA`; system profiles of that release, `inherits`/`include` chain flattened by `outputs/tools/flatten_profile.py` |
| Inputs | issued `3mf/01A_kucuk_parcalar.3mf`, `3mf/01B_catal_ve_dil.3mf`, `stl/CT4_catal.stl`, `stl/CT4_dil.stl` (hashes in `slices.json: inputs`) |

Settings changed from the profile default for the documented proposal (`slices.json: cases.*.overrides_vs_profile_default`):

| Setting | Profile default | Used | Why |
|---|---|---|---|
| `wall_loops` | 2 | 3 | documented |
| `sparse_infill_density` | 15% | 100% | documented |
| `sparse_infill_pattern` | grid | zig-zag (rectilinear) | **not documented, forced**: the CLI rejects 100 % with grid (`reference.ref_01B_grid100_rejected`, return code -18) |
| `brim_type`, `brim_width` | auto, 5 | plate 01B: outer_only, 3; plate 01A: no_brim | documented |

Already at the documented value in the profile: layer 0.2 mm, supports off, X-Y compensations 0, ironing off. Left at
profile default and therefore part of the result: `wall_generator = classic`, `detect_thin_wall = 0`, arc fitting on.

Command line (one per case, stored in `outputs/manufacturing/<case>/cmdline.txt`):

```
bambu-studio.exe --debug 2 --orient 0 --arrange <0|1> --load-settings "<machine.json>;<process.json>"
  --load-filaments "<filament.json>" --slice 0 --export-3mf <case>.gcode.3mf --outputdir <dir> <input files>
```

Saved slicer projects (`<case>.gcode.3mf`) and G-code (`plate_1.gcode`, 0.5 to 4.0 MB) are under
`outputs/manufacturing/<case>/`; sizes and SHA-256 are in `slices.json: cases.*.files`. Tools are in `outputs/tools/`:
`slice_one.sh`, `run_cases.sh`, `flatten_profile.py`, `make_stl.py`, `gcode_parse.py`, `ct4_common.py`,
`ct4_analyze.py`, `mesh_probe.py`, `mesh_facts.py`, `ct4_render.py`.

Method notes that affect how to read the numbers:

- Cases (a) to (e) use the issued STLs placed at fixed bed coordinates (`--arrange 0`) so that every toolpath point can
  be mapped back to the hinge frame (u chord, v span, w pin axis, origin on the pin axis at mid-knuckle). The P1S
  `extruder_offset` of 0x2 mm is undone in the mapping (checked against mesh sections).
- "Region" of a support toolpath is its position, not a contact. Contact is where *Support interface* is.
- Bambu Studio labels 100 % zig-zag infill as *Sparse infill*; mesh sections at least 1.5 mm thick are 98.5 % covered
  by extrusion (`thin_wall_coverage`), i.e. it is solid.
- *Floating vertical shell* is a slicer label for shell-thickening solid infill. At the one place it was checked (clevis
  slot root, print z 3.8 mm) the mesh has solid material from the bed up (`mesh_facts.json: clevis_mid_slot_w0`), so it
  is not material printed in air there. This reading of the label is an inference.

## 2. Reference case: issued orientation, documented settings

Slicing statements.

| Plate | Input | Result | Time (total / model) | Filament | Layers | Support | Slicer warning |
|---|---|---|---|---|---|---|---|
| 01A | issued 3mf, `--arrange 1` | ok | 14 min 23 s / 7 min 38 s | 1.14 g | 56 | none | none |
| 01B | issued 3mf, `--arrange 0` | **fails**, return code -64 "Object conflicts were detected" | | | | | |
| 01B | issued 3mf, `--arrange 1` | ok | 39 min 19 s / 32 min 34 s | 14.71 g | 160 | none | "CT4_dil has floating regions. Please re-orient the object or enable support generation." |
| 01B | issued STLs placed, case (a) | ok | 39 min 31 s / 32 min 46 s | 14.73 g | 160 | none | same warning |

The 01B 3mf stores both objects at bed x 0 to 8 mm. That it collides with the P1S excluded corner (0 to 18 x 0 to 28 mm)
is an inference; the GUI normally re-arranges on import, which was not tested.

Per part, case (a), filament length by feature in mm (`cases.a_edge_nosupport.parts.*.features`); times are only
available per plate from the slicer.

| Feature | Clevis | Tongue | Plate time [s] |
|---|---|---|---|
| Layers with model extrusion | 160 | 144 | |
| Outer wall | 842.7 | 457.6 | 455.8 |
| Inner wall | 1144.5 | 826.2 | 549.4 |
| Gap infill | 154.8 | 83.2 | 125.1 |
| Infill at 100 % ("Sparse infill") | 1183.4 | 22.9 | 467.5 |
| Internal solid infill | 43.5 | 40.9 | 41.9 |
| Floating vertical shell | 17.7 | 1.1 | (in "Undefined") |
| Bridge | 1.4 | 0 | 1.0 |
| Overhang wall | 3.9 | 2.8 | 19.3 |
| Brim | 31.0 | 24.9 | 35.0 |
| Support, support interface | 0 | 0 | 0 |

![overview](preview_a_overview.jpg)

## 3. Hole roofs, slot, stop, thin walls (case (a) unless stated)

| Functional surface | CAD statement | Slicing statement |
|---|---|---|
| Slot between the cheeks (inner running faces) | vertical; open to the bed, to the trailing edge side and outboard; closed inboard by an arc at v -15 to -21 | no support, no bridge, no overhang wall inside the slot; both cheeks are separate walls on every layer (`preview_slot_layers.jpg`, `preview_slot_sections.jpg`). **The slot needs no support on edge.** |
| Pin-hole roofs (clevis cheeks and tongue) | horizontal Ø5.2 hole; last roof layer spans a 2.0 mm chord | **no Bridge feature at either pin hole.** Roof zone is printed as walls; only 0.30 mm (clevis) and 0.25 mm (tongue) of filament is flagged Overhang wall, on the last roof layers. The single Bridge (1.4 mm of filament, print z 15.8) is the roof of the clamp-tab fixture hole at v -47 to -51. |
| Tongue stop tail, lower flank | 18.6 deg from the bed plane; its lowest point is 4.9 mm above the bed and not connected to anything below | **starts in air** at print z 4.8 mm (u -7.4, v -18.8) and stays a separate island until it joins the knuckle at z 8.2 (17 layers). This is what the slicer warning refers to. Overhang wall 1.22 mm of filament on the tail. |
| Cheek lower edges, outboard of v about -6 to -10 | both cheeks leave the bed and rise at 9.3 deg to 2.9 mm above the bed at v 16; they pass under the pin hole | printed without support; 3.1 mm of filament in the cheek regions is flagged Overhang wall (print z 0.4 upward). No slicer warning for the clevis. |
| Stop faces in the clevis slot root | lower ledge faces up; upper one is an arch between the cheeks, 2.9 mm wide, at least 52 deg from the bed plane (derived from the intervals in `mesh_facts.json`) | ordinary walls and infill; no Bridge or Overhang wall in that region |
| Thin cheek edges | cheeks taper to about 0.4 mm | see table below |

Thin walls, clevis (`thin_wall_coverage`): mesh material intervals through the knuckle thickness, one per 0.25 mm of span
per layer, and the fraction of each covered by extrusion.

| Mesh thickness | Intervals | Covered, classic (a) | Covered, Arachne (a2) |
|---|---|---|---|
| under 0.2 mm | 59 | 0.00 | 0.29 |
| 0.2 to 0.4 mm | 120 | 0.02 (118 not printed) | 0.83 (20 not printed) |
| 0.4 to 0.6 mm | 770 | 0.90 | 0.91 |
| 0.6 to 0.9 mm | 1992 | 0.95 | 0.97 |
| 0.9 to 1.5 mm | 8325 | 0.97 | 0.98 |
| 1.5 mm and more | 39730 | 0.985 | 0.984 |

- With the profile-default classic walls, cheek edges thinner than 0.4 mm are **dropped** (print z about 14 to 32 mm, almost all
  in the cheek zone). Arachne prints most of them as a single variable-width wall. The affected zone is small: 179 of
  about 51 000 intervals.
- Classic fills 0.9 to 1.5 mm sections with gap infill between two outer walls; Arachne uses walls only (gap infill 154.8 mm
  to 0.0 mm of filament on the clevis).
- At the 1.8 mm cheeks (u -4, v 8) neither generator fits three loops per side: classic prints outer, inner, gap infill,
  inner, outer; Arachne prints five walls. The 2.4 mm tongue is exactly six walls (three per side), no infill.
- The tongue is a continuous upright plate; only 14 intervals under 0.4 mm exist, all in the blade root, printed by neither.

![holes and tail](preview_holes_and_tail.jpg)
![slot layers](preview_slot_layers.jpg)

## 4. Options for plate 01B (manufacturing candidates)

All: P1S 0.4, Generic PLA, 0.2 mm, 3 walls, 100 % zig-zag. Bed normal is given in the hinge frame (u, v, w). Support
columns are mm of filament at that position (`support_filament_mm_by_region`).

| Case | Orientation, bed normal | Supports | Time total | Filament | Support | Between cheeks / slot root | In pin holes (clevis / tongue) | Under stop tail | Slicer warning |
|---|---|---|---|---|---|---|---|---|---|
| (a) | on edge, (1, 0, 0) | off | 39 min 31 s | 14.73 g | 0 | 0 / 0 | 0 / 0 | 0 | tongue floating regions |
| (a2) | on edge, Arachne | off | 39 min 31 s | 14.75 g | 0 | 0 / 0 | 0 / 0 | 0 | same |
| (b1) | on edge | tree(auto) | 40 min 41 s | 14.90 g | 0.18 g (59 mm) | 0 / 0 | 0 / 0 | 37.4 | none |
| (b2) | on edge | normal(auto) | 44 min 23 s | 15.77 g | 1.09 g (366 mm) | 18.2 / 0 | 23.4 / 17.2 | 76.2 | none |
| (c1) | flat, (0, 0, -1) | normal(auto) | 53 min 05 s | 18.15 g | 3.47 g (1162 mm) | 146.3 / 53.2 | 39.2 / 25.2 | 15.5 | none |
| (c2) | flat | off | 42 min 32 s | 14.72 g | 0 | 0 / 0 | 0 / 0 | 0 | clevis "floating cantilever" |
| (c3) | flat | tree(auto) | 61 min 14 s | 17.51 g | 2.81 g (943 mm) | 162.1 / 56.0 | 10.3 / 8.4 | 25.0 | "1 overhang region(s) that could not get support" |
| (d) | 45 deg about span, (0.707, 0, -0.707) | normal(auto) | 50 min 06 s | 16.43 g | 1.71 g (574 mm) | 8.4 / 32.7 | 11.2 / 0 | 56.7 | none |
| (d2) | 45 deg about span | tree(auto) | 50 min 39 s | 15.71 g | 0.97 g (325 mm) | 2.0 / 10.7 | 0 / 0 | 41.6 | none |
| (e) | on edge, Arachne | tree(auto), build plate only | 40 min 40 s | 14.92 g | 0.18 g (59 mm) | 0 / 0 | 0 / 0 | 37.4 | none |

Which functional faces are overhang, bridge or support contact:

- **On edge (a, a2, b1, e):** layers stack along the chord; pin load crosses layers in the cheeks and tongue as issued.
  Overhangs: hole roofs (short), tail lower flank, cheek lower edges. With tree(auto) the slicer supports exactly the
  tail flank and the cheek lower edges (interface 1.9 mm and 2.4 mm of filament), from the bed, and nothing in the slot or
  holes; "build plate only" gives the identical 59.0 mm.
- **On edge, normal(auto) (b2):** additionally fills both pin holes and puts support between the cheeks (18.2 mm). Not useful.
- **Flat (c):** layers stack along the pin axis. There is no flat face to lie on (the first layer touches only a small patch, `preview_slot_sections.jpg`), so the whole lower skin sits on support. The upper cheek's inner running face is the slot
  roof: bridged (49.3 mm of Bridge filament on that face, c2) and, with supports, printed on interface (92.7 mm of interface
  filament between the cheeks, c1). The lower cheek's inner face carries the support base. Pin holes are vertical and
  have no roof. Tongue lower running face: 39.0 mm of Bridge filament.
- **45 deg about the span (d):** chosen only as an illustration: both slot walls and the hole axis sit at 45 deg, the
  usual self-supporting limit, so in principle the slot needs nothing. Slicing shows the part then stands on an edge
  line and needs 1.0 to 1.7 g of support under the outer skin, and support still lands in the closed slot root
  (10.7 to 32.7 mm) and, with normal(auto), in the clevis pin hole. One slot wall is a 45 deg down-facing running face.

![sections](preview_slot_sections.jpg)
![supports](preview_supports_on_edge.jpg)

## 5. Removable intermediate geometry

- **On edge the slot and the holes need no intermediate geometry** (slicing: zero support, bridge or overhang toolpaths
  between the cheeks in (a), (a2), (b1), (e)).
- What does need support on edge is outside the joint: the tongue tail flank and the cheek lower edges. Tree(auto) does
  that with 0.18 g standing on the bed, reachable from outside. A custom sacrificial web would touch the same faces,
  so it has no advantage; none is proposed.
- Flat or inclined, a generic slicer support in the slot is a slab between the two running faces (areas 664 and 689 mm2,
  `mesh_facts.json`), separated by the profile gaps (0.2 mm top and bottom, 0.35 mm XY, 2 interface layers). CAD: the
  slot is open outboard and on both chord edges for v above -15, so the slab has a way out; the 53 to 56 mm of support
  filament in the closed root arc has to be dragged out through the 2.9 mm gap. Inference, not tested: it can be removed,
  but both running faces become support-contact faces and the thin cheeks (1.8 to 0.4 mm) are the lever being pried on.
- A custom spacer for flat printing (a 2.5 mm plate following the cheek overlap, 0.2 mm from each running face, 0.35 mm
  from the root arc, pull tab beyond the outboard end, pulled outboard along v) would come out in one piece, but the
  upper running face would still be printed over a 0.2 mm gap. It removes the removal problem, not the surface problem.
  Since on edge needs nothing in the slot, **a custom sacrificial piece is not justified; none was modelled or sliced**,
  and the structural parts were not changed.

## 6. Recommended manufacturing candidate: PROVISIONAL

**Case (e): issued on-edge orientation, 0.2 mm, 3 walls, 100 % rectilinear, 3 mm outer brim, Arachne walls,
supports on, tree(auto), build plate only.** Project: `outputs/manufacturing/e_edge_arachne_tree_plateonly/`.

Reasons (slicing): keeps slot and holes free of support; supports the two overhangs the documented settings print in
air or as shallow overhang (tail flank, cheek lower edges) for 0.18 g and about 70 s; clears the slicer warning; prints 100 of
120 of the 0.2 to 0.4 mm cheek-edge intervals that classic walls drop; removes gap infill from the cheeks. It differs
from the documented proposal in three settings: wall generator, supports, and the infill pattern the slicer forces.

Single test print: **plate 01B once with case (e) plus plate 01A as issued**, then record on the existing form: do the
tree supports under the tail and cheek edges come off cleanly; does the tongue enter the slot and swing; which of the
Ø4.7 / 4.8 / 4.9 pins enters the unreamed holes; are the cheek edges complete; photo of the tail flank and hole roofs.

## 7. What this does and does not establish

- **CAD validation:** only the mesh facts in `mesh_facts.json` (angles, spans, open sides). No tolerance or strength
  claim.
- **Slicing validation:** the documented settings slice without support on both plates after one forced change (infill
  pattern); the "no support in the slot" claim of the guide holds; the guide's "supports off" leaves the tongue tail
  starting in air, which the guide does not mention. Times and masses are slicer estimates.
- **Physical validation:** none. Whether the unsupported tail, hole roofs or Arachne edges print acceptably, hole size
  after printing, support removal, surface quality and fit are unknown until the test print.
- The operator's reported supports under the parts, inclined placement and poor internal surfaces are not explained
  or reproduced by any case here. That flat and inclined candidates put support and bridges on the running faces
  while on edge does not is a slicing fact about these candidates only.
- Not done: no GUI session, no slicer screenshots, no other printer, nozzle, filament or plate type, no second
  inclination, no flat placement on the other face, no custom sacrificial solid, no check of the 01A pins beyond totals.

## 8. The candidate's specimen draft in the same two cases (`b231_slices.json`)

The B-h231-interface specimen draft (clevis 10.9 x 122.3 x 60.0 mm, tongue 6.7 x 108.3 x 51.3 mm in the print pose)
was sliced on edge with the same harness, as cases (a) and (e). It repeats the CT4 pattern at its own size:

| Case | Filament | Time | Warning | Support path clevis / tongue | Support between a part's own walls |
|---|---|---|---|---|---|
| a, supports off | 43.5 g | 1 h 27 min | floating regions on the tongue | 0 / 0 | 0 |
| e, Arachne + tree from the plate | 44.0 g | 1 h 32 min | none | 2182 mm (z <= 6 mm) / 4176 mm (z <= 15 mm) | 0 (none in the slot) |

The only bridge is the clamp-hole roof of the clevis (46.5 mm of path); overhang walls sit at the cheek lower edges
and the tail flank, as in CT4. Slicing statements about a design draft: nothing was printed, and the projects are in
the git-ignored `outputs/manufacturing/`.
