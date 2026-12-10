# Independent review of Increment 22 (2026-12-10) and what was done

A separate read-only reviewer read the change (cad.py export path, S3C, the privacy test, this record) against the private
manifest, the SolidWorks and slicer records, the openings data and the brief. No confirmed leak of private geometry; every
number checked in the README matched its source. Findings and dispositions:

| # | Finding | Disposition |
|---|---|---|
| 1 | Form M4 expected 0.15–0.35 for the outer blade's axial play; that is the sleeve-over-knuckle stand-off, the tongue's play in the slot is about 0.50 | fixed: M4 (about 0.50) and M4b (0.15–0.35) |
| 2 | Form R8 / P8: the slot is 2.10 only at the bore-rim level, 2.40 on the main faces | fixed: both levels stated, level to be written |
| 3 | Operator note said the brim holds the blades; the inner blades' islands are not reached by it | fixed in the note (section 3 and the open list) |
| 4 | S3C says "head on the suction side" while `pivot_solids` draws it at -w (the pressure side); motion.json labels follow the drawing; "motion unchanged" was argued, not re-run | fixed in wording (clevis_kit comment and note, README); the swapped heights were not re-run (open) |
| 5 | Grip 7.45–7.65 mm, not 7.5–7.7; an 8 mm screw is under one pitch beyond the nut at the longest sleeve | fixed: range corrected, 10 mm fallback named |
| 6 | 3.7 % tip core gap is the end region 0.45–3 mm, not the last 3 mm | fixed (README, note) |
| 7 | Sliding-face range hid the 98.3 % of the cheeks' second level | fixed (README, slicer summary) |
| 8 | The export regression forces the missing face with a monkeypatch; the real S95R case is not in the record; read-back is in `parts.py` | README reworded; a real seam-defect test was not added (the S95R STEP is private) |
| 9 | `tessellate` drops the shape's stored triangulation on every call and may raise for every caller | kept (meshes at the asked tolerance; fails closed); documented in its docstring |
| 10 | `weld` loop, empty-mesh edge case, float32 rounding at 165 mm, binary-only `read_stl` | not changed: the export's read-back with the same weld found every part closed; noted |
| 11 | README said S95R's survey used 0.1 mm | fixed: S95R 0.2 mm, R13 0.1 mm |
| 12 | Owner-policy privacy items: `pin_points_apart_mm` in motion.json (twice the public hinge radius plus a small offset), centrifugal forces with masses (give centre-of-mass radii), first-layer areas, the screen verdicts | first-layer areas removed from the public slicer summary; the rest left for the owner's decision (the hinge station is a ratio of the public diameter) |

Completion against the brief, in the reviewer's reading: diameter, closed meshes, re-sliced projects, operator note and form,
engineering note met; mechanism path met with limits (clear to 94.0 deg with full float, passable to 94.5); native assembly
with STEP partly met (printed parts only, re-import outside its own bound); surface steps and tangent changes not measured;
compare-back to sections only by the loft's skin check; the export regression partly met; pictures private.
