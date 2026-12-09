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
