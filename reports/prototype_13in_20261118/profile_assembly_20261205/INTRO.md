# Blade profile and buildable assembly of the folding rotor (2026-12-05)

Continuation of `seat_retention_20261204/` from commit `52fd2e1`. The owner's priorities for this record: a coherent
deployed blade surface derived from the real source geometry, with controlled local thickness changes; a hinge and
hardware assembly that can be built, serviced and folded; a manufacturing route and a short specimen that keep the
functional geometry; and traceable comparisons with the known tensile-assessment defect corrected. Surface quality
and strength come first; fold direction is flexible. No universal optimum is claimed.

**Physical qualification is false for everything here.** Four kinds of statement are kept apart:

- *proposed*: geometry and hardware as designed (CAD solids, native assembly, parts list);
- *simulated*: strip-model aerodynamics, hand rows, rigid CAD motion, and the contact solutions of the earlier
  record read again. **No new contact solution exists in this record**: the solver's licence server was down on this
  date (section 4), so the alternatives and the selected design have none of their own;
- *sliced*: reference slicing of the specimen in a real slicer (toolpaths inspected, projects saved and reopened);
- *physically observed*: **nothing**. Nothing was printed, purchased, measured, spun or sent to anyone.

## 1. What was built, and where it is

| Deliverable | Where | Public or private |
|---|---|---|
| Parametric source of the selected design: joint fields, alternatives, tools | `pyfoldable/prototype/clevis.py` (new fields `blend`, `hole_relief_mm`, `seat_cove_mm`), `tools/alt.py`, `tools/design.py` | public (this repository) |
| Station geometry, section overlays, profile review | `outputs/private/profile_assembly_20261205/` (`profile_stations.json`, `PROFILE_REVIEW_A1.md`, figures) | private: source-derived |
| Native CAD: parts and assembly, configurations, exploded view, captures, motion sequence | `<home>/Documents/PyFoldable_CAD/profile_assembly_20261205/A1/`, copied to `outputs/private/profile_assembly_20261205/solidworks_A1/` | private |
| Neutral STEP: three parts from the generator, open and folded assembly from SolidWorks | `outputs/private/profile_assembly_20261205/A1/step/`, `solidworks_A1/rotor_acik.step`, `rotor_katli.step` | private |
| Parts list, assembly and disassembly sequence (Turkish) | [assembly/MONTAJ.md](assembly/MONTAJ.md), [assembly/solidworks_A1.json](assembly/solidworks_A1.json), [hardware.json](hardware.json) | public |
| Alternatives comparison | [alternatives.json](alternatives.json), [profile_summary.json](profile_summary.json), section 3 | public |
| Short specimen: STEP, STL, drawings, slicer projects, previews | `outputs/private/profile_assembly_20261205/specimen_A1/` | private |
| Operator note and observation form (Turkish) | [specimen/](specimen/) | public |
| Corrected tensile coverage | `pyfoldable/prototype/rotor_fe.py`, [TENSILE_COVERAGE_CORRECTION.md](TENSILE_COVERAGE_CORRECTION.md), section 6 | public |

The private folders are git-ignored: the blade is reconstructed from the owner's source file, and its station data and
solids are not published. This record carries names, sizes, hashes and the values that follow from the joint alone.
