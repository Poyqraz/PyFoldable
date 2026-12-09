# Independent review (2026-12-09)

A separate read-only reviewer, not involved in the study, read the tool, the record, the new hardware entry, the tests and
the doc paragraphs against the generator and the earlier record. It could run nothing and had no web access (the catalogue
sizes were not re-read by it).

| # | Finding | Disposition |
|---|---|---|
| 1 | "1.9 mm proud per face" hid that the far face also carries the play (2.05 as drawn); the 2.5 / 3.7 baseline is S95R's parts list and has no table entry, while the test compared with the issued stack through an arbitrary ratio | Corrected: the text says what is counted and names both baselines; the test now holds 1.9 and 2.05 against 3.75 and 3.85 as drawn |
| 2 | Thread fit overstated: with the shims the shorter engagement is 2.75 mm, 2.55 at the largest play, under the test's own bound, which was applied to the unshimmed side only; without shims the two screw ends touch; the 6 mm spacer makes shims mandatory | Corrected in the entry's notes, the table and the test (both plays: shims 0.25 to 0.45 mm, ends 0.25 to 0.45 mm apart, 0.64 d at the least) |
| 3 | The screw's smallest diameter was set equal to nominal, so the float's "least" case equalled the nominal one; `bore_mm` of a thread makes `pivot_float`'s sleeve-end fields describe a thread | Corrected: the 6g value from memory with its note (as S5C does for M5); the entry says what the fields then mean; the test holds the largest offset |
| 4 | "The suction side gets worse" for the pressure-ward lean is true at 4 deg only; the pressure side's gain was not mentioned | Corrected |
| 5 | The least suction recess of the placement search lies on a corner of the searched box: a statement about the box | Corrected |
| 6 | 3 deg was not argued from a table that is monotone to 4; "improves both sides" hid the loss of fixed cheek on the trailing suction side (42 to 32 %, inboard 43 to 34 %) | Corrected: what is given up and why 3 is a starting value are stated in the README, the decision note and the doc |
| 7 | `REVIEW.md` was linked and did not exist; "pass" was written for tests without saying they were run | This file; the rows are dated |
| 8 | `pivot_retention("T4C")` returned the through-screw stack's text (84 %, "by the screw") | Corrected: the entry carries its own text; a test holds it and that S5C's is unchanged |
| 9 | The next step named tools that read `hw["nut"]` directly (`flow_case.py`, the earlier motion, package and hardware tools): they would fail on T4C | Stated as an open risk and as the first part of step 2; the tools were not changed here |
| 10 | Privacy, indirect: a first-party thickness with an area share on the lap circle ("at least 4.1 mm over 36 %") | Left: a share, not a length; it gives a dimension only with the private section and its thickening. Listed here for the owner |
| 11 | Privacy, indirect: the travel-law angles fix the ratio of the pin's edge distance to the wall radius | Left: a ratio of two private lengths; fold angles of the same kind are in the earlier public records. Listed here for the owner |
| 12 | Missing risks: two opposed screws in one spacer; the spacer as a pin through its thread; the leaned pin tilts the seats against the skin; `frame()` feeds more than `build()`; the stop-load sign is not shown; the two records locate the loss differently | Added to the README's open risks |
| 13 | Tests: the unit assertion is circular; nothing tested the lean's sense, the fade or the recommended row; the S5C comparison was by key set; `sys.path` was left modified | Extended: the leaned frame on the first-party joint, the fade's restore, the recommended row and what it gives up, S5C's heights; the path goes through a fixture. Still true: the study's numbers need the private blade and are not regenerated in CI, and the T4C test skips without the CAD kernel |

Checked and found sound by the reviewer: the stack rule against `build()` (cheek rules, the tongue cut to the section), the
six hand rows, the lean's sign convention as the README states it, the sector variant's sweep angles for a forward fold,
that the fade is restored in every path, the normalisation, every other table value against `slot_fit.json`, the 94 % and
76 %, the washer offsets, and that the new entry is in no loop, issued kit or identity.

Not checked by the reviewer: whether the tests pass, the catalogue sizes on their sources, the earlier record's flow
numbers, and the Turkish note beyond its numbers.
