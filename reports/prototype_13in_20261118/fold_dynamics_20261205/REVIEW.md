# Independent review of this change set and what was done about it

A separate read-only reviewer that had not written any of the change read the diff of the tracked files, the new
dynamics module with its tests, this record and its tools. It could read and search; it ran nothing. It returned
twenty findings. Each is listed with what was done; "rechecked" says how the fix was confirmed. **The fixes were
checked by the author with tests and reruns; they were not reviewed a second time.**

| # | Finding | Done | Rechecked |
|---|---|---|---|
| 1 | Privacy: the fold-limit records published the contact radius as a ratio to the wall radius *and* to the lap radius; with the public radial gap that gives both radii, and with the travel law the source blade's edge distance. The text put a clearance in millimetres beside its angle margin, and an arc beside a share of the root chord | the second ratio is removed from the tool and from the three records; the angle margin and the chord share are removed from the text; the lengths are in the owner-private copies. The travel law's angle stays: it is a ratio and was already public in the earlier record | search of the record's md, json and csv files for the removed keys and figures: none |
| 2 | `pivot_float` reported `washer_covers_sleeve_end` as true by an expression that is true for any screw thinner than the sleeve's bore | replaced by what the geometry gives: how far the washer's hole reaches past the sleeve's bore (0.30 mm nominal, 0.65 mm at the limits read) and what is left of the sleeve's 1.2 mm end ring there (0.90, 0.55 mm) | new test; table and text regenerated |
| 3 | The fold-cycle model ended the fold at 87°, the last whole degree of a 1° sweep, 0.3° past the bisected first contact; the envelope table called 87° "not beyond first contact" | the cycle tool takes its fold end from the fold-limit record (86.70°), the envelope tool its flag from the same record; both designs rerun, trajectories and tables regenerated, the note's numbers updated (one count changed: 1 of 9 states folds after a 10 s rundown, not 2) | rerun: 147 runs, none unresolved, energy residual 1.7 × 10⁻¹⁰ |
| 4 | The tables showed A1's contact solution under "revision B3" and did not say that a counted run exceeds the exploratory limit | the tables list every design's own summary with its name and why a run is not counted; README §7 says that A1's second level reads 1.05 | — |
| 5 | "No mesh study here has three solved levels" was false for the reference R0 | narrowed to A1 and B3 | — |
| 6 | `clevis.validate` raised a division by zero for an envelope law with a zone of no length | the envelope check runs only when both zones have a length; the zone is named by the existing positivity check | new test (failed before the fix) |
| 7 | The note judged a catalogue spring against windows computed for another stiffness, and counted the states wrongly | restated from the deployed-torque limits, which do not depend on the stiffness: four states allow it, and it would sit at its own stated maximum | figures read from `cycle_B3.json` |
| 8 | The sleeve's own diameter and length tolerance (ISO 2768-m by its source) was left out of the float without saying so; the nominal sleeve length is not a catalogue step | named as not included in the tool's output and the text; the parts list gives the catalogue lengths and says the sleeve is selected by measurement | new test asserts the exclusion is stated |
| 9 | Six figures or wordings did not match their sources (97.7° and 99°, "past 120°", event-time bound, test count, what "returns" the 12 %, the face friction radius) | each corrected; the face friction radius is now the land's mean radius for a design with lands | tables regenerated |
| 10 | `first_seated_open_s` gave the time of a later re-seat for a blade that started seated | fixed | new test (failed before the fix) |
| 11 | The fold-relief cut is a wedge without an outer radius: at large angles it becomes a strip along the blade's edge | the field is limited to 15° (B4 uses 10°); the cut itself is unchanged so that B4 stays what was built | test of the bounds |
| 12 | The far-side specimen flat is placed from a kernel bounding box (loose by about a tenth), and the docstring said the cut does not touch the tongue, which is false | the docstring says what the cut removes; a flat within a hole diameter of the bore is refused; the bounding box is kept and named (changing it would change the specimen that was sliced and solved) | CAD test extended (flat on the bed in the print pose, distance to the bore) |
| 13 | Tests: the bed-normal test compared the function with itself; no test of the reversal event; identity pins only for public joints | the CAD test now checks the print pose itself. **Not done:** a test that drives the slip-reversal event, and a hold set by the kinetic coefficient; identity pins of source-derived joints cannot be in public tests | — |
| 14 | A run that ends with the blade still moving counts as resolved | the tables name such runs (one: shaft horizontal, 3 s ramps) | — |
| 15 | A kernel failure during the fold-limit search counts as contact without a trace | the record lists the angles at which the kernel failed (none in the three records) | — |
| 16 | Hypothesis: motor holes pass through the shank zone, and the overlap check cannot see it | **confirmed and worse:** a screw-path check added to `hub.py` showed two motor holes through a shank *and two clamp screws through a blade root*. The shank axes are not on one diameter. The patterns were turned (clamp Ø54 at 60°, motor at 70°); every screw path is clear now, and the hub parts were rebuilt | rerun: all eight paths 0 mm³; SolidWorks assembly rebuilt on the new parts |
| 17 | `rev.py` sets the catalogue pivot for every design it builds; its docstring named B1 to B4 | docstring corrected. The comparison table is deliberately under one pivot; A1's own record and files are untouched | — |
| 18 | `brep_skin.py`: no guard for a zero denominator; a ray with fewer than two hits is dropped silently | guard added; the station count per line is in the record | — |
| 19 | The CT4 note stated the print pose of a specimen whose pose the same record calls unknown | reworded: the kit's issued pose, with the actual pose unknown | — |
| 20 | Thirty-three figures checked against their sources and found consistent | — | — |

Not judged by the reviewer, by its own account: anything that needs a run (the tests, the generator, the kernel's
Booleans, the 3D shape of the relief sector and of the far-side flat), whether the standards and catalogue values of
S5C match the cited pages, the full content of the cycle records, the figures, the SolidWorks script.

Found by the author's own checks during the work, not by the review:

- the first far-side specimen layout measured its flat from the hinge station's trailing edge and missed the swept
  stub (found in the slicing study; corrected, specimen rebuilt, slicing repeated);
- B3's contact model could not read its mesh (seams on the tongue's flat face; `fe_merge.py`);
- annular lands near the pin do not take the couple across the pin (README §7);
- the public fold-limit records first carried the contact radius in millimetres (removed before the review).
