# Clevis/tongue development: working notes (2026-11-26)

Progress notes and reproducible commands for the development of the engineer's clevis/tongue concept. The results
and their evidence are in [README.md](README.md); this file is the working log.

## State at the start

- Branch `feature/printable-folding-prototype`, head `2136a80`; Draft PR #115. CI for `2136a80`: Tests run
  45866368679 passed (Python 3.10 and 3.11).
- Engineer's file `FoldableTest.f3d`, SHA-256 `1b6367c2…21dbf9cb`; not committed (third-party work).
- One F1S demonstrator printed (kit `9b023c27de8a`): one-notch pin works, three-notch does not fit; nothing measured.
- F1S-R1 (kit `dd2ef0da5e4a`) not printed.

## Tools found on this machine

- ANSYS MAPDL 25.1 with a local licence server; PyMAPDL 0.69.2 and gmsh 4.13.1 under Windows Python 3.12. A
  one-element tension check solved correctly (0.01649 mm against 0.01667 mm by hand).
- No slicer (Bambu Studio, Orca, Prusa, Cura) is installed. Slicing stays pending.

## Conventions

Blade frame of the repository: hub axis z (thrust +z), blade along +y, leading edge at −x; the rotor turns
counter-clockwise seen from +z. Fold θ about the pin axis: **+ forward** (tip toward the leading edge), **− backward**.
The engineer's file uses blade along −x with the leading edge at −y; + about z is forward there too.

## Findings so far

1. **Rebuild of the engineer's solids checked on all faces.** 519 vertices of Fusion's own display mesh
   (`OGS/DefaultScene/stream_mesh_000`, positions with unit normals) lie within 0.008 mm of the rebuilt solids,
   skin included. The earlier check used only the 40 B-rep vertices.
2. **Travel law.** Outside the lap radius R both blades are full thickness in one plane. The fold toward the edge
   that is d from the pin is `180° − 2·asin(d/R)`, and zero for R ≤ d. The engineer's file: d = 13.2 mm to the
   leading edge, R = 16.3 mm → 71.9°; the solid sweep gave 72.0°.
3. **Centrifugal seating.** The centrifugal force turns the outer blade toward the side of the pin on which its
   centre of gravity lies relative to the radial line through the pin. On the reference blade at r = 99 mm the
   moment about a chord-normal pin axis changes sign at a pin position about 3.85 mm aft of the quarter chord.
4. **Consequence.** A forward-folding joint (the engineer's direction) wants the pin just aft of that point; the
   leading edge is then about 12 mm from the pin. A backward-folding joint wants the pin ahead of it; the trailing
   edge is then about 19 mm away, and no fold is possible below R = 19 mm.
5. **Reference blade is thin:** 30.4 mm chord, 14.6° twist, 3.6 mm thick at r = 99 mm. The joint's three layers do
   not fit inside it, so the knuckle stands proud of both surfaces.

6. **Law grid.** 672 flush fixed-axis candidates (fold direction, hinge radius 66 to 115 mm, pin position, lap
   radius): none meets 140 deg travel, centrifugal seating and a lap disc of at most 1.5 chords together.
7. **First selected joint and its finalists** built as solids; the selected joint folds forward to about 104 deg.
   The backward-folding finalist CB-R24 had no contact inside the default sweep window; the window was extended
   and the first contact found at 86 deg (clear to 84.25 deg).
8. **Display-mesh check of the engineer rebuild failed on the first run of the committed tool:** the hub is rebuilt
   as a plain bored cylinder and its mesh vertices are up to 3.07 mm from it. The check now gates the two blade
   bodies only (519 points, at most 0.008 mm) and reports the hub separately.
9. **Cheek-root row did not follow a real load path.** It charged the pin couple as an in-plane pair at the pin and
   then bent the cheek with it. The couple reaches a cheek by face contact (tongue on the cheek rim, tail on the
   root block); the row now uses that path.
10. **The contact solution exposed an under-estimated tongue section.** After the tongue was reduced to a tab and
    a tail, the net-section and shear-out rows still used the lap disc. Inboard of the pin the tongue is only the
    tab; with a 7 mm tab its ligaments are 4.9 mm. FE: largest principal stress at the tongue hole 12.8 MPa at
    80 N. A scan of the tab radius (7, 9, 11, 13 mm) on the solids showed the seating moment hardly moves (96, 95,
    94, 99 N·mm) while the ligament stress falls. The tab was set to 11 mm; the 7 mm joint stays in the study as
    the rejected candidate `CT1-tab7`, with its FE runs in `fe_tab7/`.

11. **Contact runs of the 11 mm tab.** The peak at the tongue hole fell by 11 % only (12.8 to 11.5 MPa at 80 N)
    while the net-section stress fell by 45 %: the peak is the stress concentration of a pin-loaded lug at the side
    of the hole. It remains the lowest screening estimate (about 5180 RPM at safety factor 2).
12. **Independent review (read-only reviewer, code only).** Fixed afterwards: `contact` accepts an empty
    intersection only when a cut agrees, and the sweep ends at the first overlapping or unresolved pose (the
    binding exposes no error report on booleans, and a distance check on the full solids was too slow); the fold
    limit with play is found on the blade bodies (`play_limit`: 102.25 deg); the stop is recognised by where the
    overlap sits; stop-tail bending, tongue-neck and pin-couple rows; bearing on the pin diameter; the kit identity
    covers fixtures, pins and steps and is separate from the joint identity; load steps are checked against the
    model before a package is written (pull limited to 40 N with a printed pin, stop step 6 N); FE runs are gated
    on force balance; the page binds study and FE values to the package's joint identity and survives partial files.
13. **A click on the page during the solid build cancels it** (Streamlit reruns); no stale result is shown. Seen
    in the browser check, where a download click interrupted the first build.

## Commands

All from the repository root, with the `[cad]` extra.

```bash
# the engineer's file: rebuild, verify, evaluate
./venv/bin/python -I reports/prototype_13in_20261118/joint_review_20261126/tools/evaluate_f3d.py \
    <FoldableTest.f3d> reports/prototype_13in_20261118/joint_review_20261126 [extracted folder]
# the parametric study: law grid, finalists on the solids, the selected joint (stage `loads` redoes only the loads)
./venv/bin/python reports/prototype_13in_20261118/clevis_development_20261126/tools/study.py [law] [solids] [selected] [loads]
# the operator package and its zip, the figures of the record
./venv/bin/python reports/prototype_13in_20261118/clevis_development_20261126/tools/make_kit.py
./venv/bin/python reports/prototype_13in_20261118/clevis_development_20261126/tools/figures.py
# contact FE: geometry in the hinge frame (WSL), then MAPDL through PyMAPDL (Windows Python with gmsh)
./venv/bin/python reports/prototype_13in_20261118/clevis_development_20261126/tools/fe_geometry.py
python reports/prototype_13in_20261118/clevis_development_20261126/tools/fe_mapdl.py <fe folder> <work folder>
```
