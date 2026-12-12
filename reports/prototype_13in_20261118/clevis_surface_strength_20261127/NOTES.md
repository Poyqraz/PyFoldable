# CT1 derivative for surface continuity and strength: working notes (2026-11-27)

Working log and commands. Results and evidence: [README.md](README.md). Owner priority (2026-11-27): a smooth
deployed blade surface and structural strength; fold direction and travel are trade-offs.

## State at the start

- Branch `feature/printable-folding-prototype`, head `34d53a5`; Draft PR #115. CI for `34d53a5`: Tests run
  45897466689 passed (Python 3.10 and 3.11).
- CT1: joint `03bb91cae741`, specimen kit `c94aa763f6f1` (record schema /1). Not printed.
- Tools: ANSYS MAPDL 25.1 + PyMAPDL + gmsh (Windows Python 3.12); pinned XFOIL bundle in WSL
  (`~/pyf-work/xfoil/preflight`); no slicer installed.

## Progress

1. **Protocol-control defect reproduced and fixed.** `clevis_kit.classify` compared every pull with 80 N. Through
   the real parser and classifier, a CT1 record with a printed pin at 60 or 80 N had no warning. Record schema /2
   lists load trials, each with its pin type, nominal and measured diameter, force, lever and repeats; each trial is
   judged against the step of its own pin; unknown hardware is flagged and held to the printed-pin step; nothing is
   dropped or relabelled. The archived CT1 kit keeps schema /1: above the printed-pin step its free-text pin cannot
   be confirmed, so such a record is always flagged.
2. Contact FE with face and stop contacts, clearance fits, load cases and full equilibrium: `tools/fe_cases.py`,
   results per geometry in `fe_*/fe_cases.json`, notes in `FE_NOTES.md` (steps 13 to 15).

3. **Blended skin** (`ClevisSpec.skin = "blended"`): the blade section is thickened about its camber line around
   the joint (`zone_scale`, `scaled_section`), and the cheeks and the root are cut from it; no plates or root block
   stand proud. The trailing edge keeps its thickness. Cheeks exist only where at least `cheek_min_mm` is left
   (`cheek_band`); flat seats for the pin head and the clip. CT1 keeps its joint identity (`03bb91cae741`): the
   new fields are left out of the identity for `skin = "plates"`.
   - Kernel: with loft sections 2 mm apart some intersections came back empty; 3 mm is used and the build raises
     when a measured section is empty.
4. **Candidate study** `tools/study.py` → `candidates.json` (12 candidates, run in parallel by name).
5. **Play:** `admissible_play` gives the extreme poses the clearances allow together (axial float and rocking
   share the axial gap; the pin's radial float is independent); `path_check` checks the assembled joint, tongue
   included, along the fold path; `play_limit` finds the fold limit on the blade bodies for each pose.
6. **Seating against pin friction:** the seating moment as a lever e = M/P is compared with mu·r of the pin. CT1:
   e = 0.50 mm against 0.6 mm at mu = 0.3 (Ø4 pin): centrifugal seating alone is not robust against friction.
7. The centrifugal load has a component along a tilted pin (about 1.9 N for CT1 at 6000 rpm); the module text that
   denied it is corrected and a test pins it.

8. **Candidates (19 rows in `candidates.json`).** Blended skin: no abrupt step (CT1: 1.29 mm), a smooth thickening
   of 1.4 to 2.2 mm each side. Pin further aft raises the seating lever (0.50 mm at 4.5 mm to 1.5 mm at 6.0 mm) and
   costs travel (104 to 90 deg). A dia 5 pin lowers bearing by about a fifth and halves pin bending.
9. **Section polars of the thickened zone** (`tools/aero_zone.py`, pinned XFOIL): at Re 90k and 4 deg the profile
   drag is 0.0195 at 12 %, 0.0231 at 18 %, 0.0265 at 21 % and 0.0327 at 24.6 % thickness; at Re 60k the thickest
   section does not stay attached. The zone scale was therefore set per station (no more than each needs).
10. **First selection, on the hand rows: CT2** = blended, tongue 3.0, cheeks 1.5 at the pin, dia 5 pin in dia 5.2
    holes, pin 6.0 mm aft, tail +-16 deg and 4 mm reach. Joint `2b2b80d83298`. **Rejected in step 14.**
11. **Specimen layout changed for the blended skin:** the tongue part stands on the same edge flat as the clevis.
    Cutting it flat at the tongue's lower face removed the lower half of the outer blade's root.
12. `tools/selected.py <name>`: stages base / play / path / specimen (may run side by side; play takes its nominal
    limit from the candidate row when the base stage has not finished); `tools/make_kit.py <name>`;
    `tools/fe_geometry.py <name>` then `tools/fe_cases.py` (Windows Python) on `fe_<name>/`.
13. **Contact model** `tools/fe_cases.py`: pin at its real diameter and material, tongue faces, stop and edges as
    contact pairs with their gaps, load vector on a pilot node at the tab (no displacement constraint there), weak
    springs with a controlled first load step, force and moment balance over all constrained regions. A run counts
    only when it converged and balances within 1 %. The work was interrupted once (usage limit) and some runs were
    killed with it; the machine has 16 GB, so at most four or five solver processes fit at once. Killed runs are
    recorded as "connection terminated": no solution, not a pass.
14. **What the contact solutions of CT2 showed, and its rejection.** At its own reference pull (230 N) the highest
    tensile peaks were 48 MPa at the roof of the stop pocket and 43 MPa at a cheek hole edge; the tongue hole side
    was at 24 MPa (CT1 at 188 N: 29 MPa at the tongue hole side, 22 MPa at the cheek holes). Cause, found on the
    geometry: a blended cheek is a skin that follows the airfoil. It is 1.5 mm thick only on the pin's chord line and
    thins toward both edges (down to `cheek_min_mm`), its net section across the holes is 33 mm2 against 84 mm2 for
    CT1's plates, the hole sits near the thin aft edge of the cheek band, and the tail's pocket is cut through the
    root where that skin is thinnest. The hand rows (net section P / A, no concentration) had not shown it. Under a
    0.5 N flap load a 0.4 mm lip at the specimen's print flat reached 21 MPa.
15. **Third round** (same knuckle thickness as CT2, so the outer surface and the polars do not change):
    CT3-t26 (tongue 2.6 / cheeks 1.7), CT3 (2.4 / 1.8), CT3-r2 (CT3 with a 2 mm tail reach: half the pocket width),
    CT4 (CT3-r2 with a +-22 deg tail: a third more width at the tail root). Each solved at its own reference pull,
    seating moment, flap 0.5 N and the combined reference case. Numbers: README section 3. In short: 2.4 / 1.8
    brings the cheek hole edge from 43 to 28 MPa with the tongue hole side at 27 MPa; the shorter tail takes the
    pocket-roof peak in the pull from 39 to 20 MPa (CT3 to CT3-r2; a sharp-edge peak, mesh-bound: CT4, with another
    mesh, shows 30 MPa at the same edge); the wider tail takes the tail root from 21 to 14 MPa at the seating
    moment and from 32 to 28 MPa in the combined case.
16. **Selected: CT4.** In the combined reference case its highest tensile peak is 28 MPa (tongue hole side and tail
    root), CT1's is 28 MPa (tongue hole side). It is selected for the surface and the seating lever; it is **not
    stronger than CT1** in these solutions. Identities and all numbers: README sections 1 and 5.
17. **Defects found and fixed on the way** (each with a test):
    - `admissible_play` bounded the poses on eight points of the tongue's footprint and missed its corners, so the
      corner poses exceeded the axial gap and `path_check` reported overlap already at the open pose. The footprint
      is now sampled (`play_footprint`). That was half of the open finding of the earlier handoff note. The
      other half showed when CT4's first path check (72 minutes) still reported blocked poses: open, a blended
      cheek covers the tongue only inside its band, and folding turns the tongue's trailing-edge side under it, so
      a pose bounded on the open footprint overlaps along the path. The footprint is now the whole tongue (every
      point that comes under a cheek somewhere in the fold). And at exactly 0 deg every pose that moves the tail
      toward its wall "overlaps", because the stop bears there with no gap: that is the stop, so the played poses
      are checked from 1 deg on (`selected.py`, which can also run the path in parallel parts).
    - `export_package` refused a specimen for an unresolved pose at 140 deg, 40 deg beyond the first contact. Poses
      beyond the first contact cannot be reached; `sweep_faults` counts unresolved poses up to the first contact
      only, and the pose stays listed in the sweep.
    - The first screening looked at the tongue hole only. `clevis_kit.fe_screening` takes the highest tensile peak
      of the reference pull and the combined case in whichever zone it lies; `fe_step_checks` puts the joint's own
      contact solutions behind the largest step of each load test, and `fe_refusals` stops a package whose step
      they do not carry. An unsolved step is shown as unsolved.
    - `selected.py` refuses to merge its stages into the block of another joint; CT2's block is kept in
      `clevis_study.json` as `rejected_first_selection`.
    - `sweep_to_contact` solved every pose of its window, twice when the first window held no contact, and each
      pose of a blended specimen takes about 17 s: the specimen stage took 41 minutes. It is now one pass that ends
      at the first blocked or unresolved pose (`sweep(..., stop_at_contact=True)`); the free range is the same.
      `make_kit.py` takes the specimen sweep from the record when it belongs to the joint.
18. **Load along the pin, per kit.** At 1 N CT4's contact solution gives 11.2 MPa at a sharp edge of the slot. At
    2 N it has no solution: the solver does not converge when the hold nodes are released (the same for CT2), and a
    linear extrapolation would be above the allowable with the safety factor. The blended kit's steps are therefore
    0.25 / 0.5 / 1 N (`clevis_kit.flap_steps`); the plates kit keeps 0.5 / 1 / 2 N, so CT1's kit identity is
    unchanged. This changed CT4's kit identity to `b18c479d89c6`.
19. **Independent review of the code diff** (read-only agent). Fixed, each with a test: `kit_identity` no longer
    reproduced the archived CT1 hash (its page build failed); the page's contact-solution status read "complete"
    with one solved case; a sensitivity run (another fit, friction, material, boundary condition) could stand for a
    protocol step; `fe_screening` did not check that the named run is the pull at the reference force or that an
    allowable is declared; a NaN could hide a real peak; a study without identity was bound to a kit without
    predictions; the trial table showed "within the protocol" for trials with other warnings; a zero in a data file
    gave a traceback. Kept as a stated choice: an unsolved step does not stop a package, it is shown as unsolved.
    A second pass of the same reviewer confirmed the nine fixes and found no must-fix defect in the later changes;
    its four further points are fixed too: the package takes its model displacements from the very runs behind the
    step checks (`contact_summary`), the finest mesh is chosen per pin diameter, the page's status fails when a step
    is over the limit in the live file, and a run without a solution is described only as far as its record goes
    ("MAPDL logged: …" or "MAPDL ended with no error logged").
20. **Browser check** of *Prototip → Çatal–dil mafsalı* in the running app: four views; a pasted CT4 record with
    printed-pin, metal-pin and unknown-hardware trials (warnings for 60 N with a printed pin, for the unknown pin
    and for 2 N along the pin; none for 60 N with the metal pin); the record hidden under the CT1 kit; CT1 build
    and playback (105.9°, as its package says); CT4 build and playback. Downloads were not clicked.

## Commands

All from the repository root. CAD and the study need the `[cad]` extra; the contact runs need ANSYS MAPDL with
PyMAPDL and gmsh (here: the Windows Python 3.12), the polars need the pinned XFOIL bundle.

```bash
T=reports/prototype_13in_20261118/clevis_surface_strength_20261127/tools
./venv/bin/python $T/study.py [name ...]          # candidate rows -> candidates.json (names may run side by side)
./venv/bin/python $T/selected.py CT4 [base|play|path|specimen ...]   # full verification -> clevis_study.json
./venv/bin/python $T/aero_zone.py CT4             # section polars -> aero_zone.json
./venv/bin/python $T/fe_geometry.py CT4           # hinge-frame STEP and fe_geometry.json -> fe_ct4/
# Windows Python with PyMAPDL: one process per label list, each on its own port
python tools/fe_cases.py fe_ct4 <work folder> pull80,flap2 port=50071 nproc=4
python tools/fe_cases.py fe_ct4 <work folder> list      # the labels of this geometry
./venv/bin/python $T/make_kit.py CT4              # package -> ../CT4_clevis_specimen, zip in outputs/
./venv/bin/python $T/figures.py CT4
./venv/bin/python $T/fe_notes.py CT4 CT2 CT3 CT3-t26 CT3-r2   # FE_NOTES.md
./venv/bin/python $T/report.py CT4                # README.md
./venv/bin/python -m pytest tests/prototype/test_clevis.py tests/ui/test_prototype_ui.py -q
```

## State

See README.md for results. Nothing of this record is a physical result: CT4 and CT1 are not sliced, not printed and
not tested, and no package was sent to anyone.
