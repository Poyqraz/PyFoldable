# Independent review (2026-12-09)

A separate read-only reviewer, not involved in the implementation, read the load accounting, the selection logic, the
generator's new geometry and the specimen layout, and checked the public records for source-derived values. It could run
nothing and saw no diff. An earlier review in this increment (surface tools and their public forms) is folded into the
tools already; this file holds the review of the final state.

| # | Finding | Disposition |
|---|---|---|
| 1 | The specimen-layout test samples three angles, does not locate the contact on the pad and is not run on S95R; that the stop faces survive is not a separate code check | Wording corrected in section 5. Shown for S95R by its specimen build's sweep and the SolidWorks section; the test was not extended (open) |
| 2 | "At the line / 1.00" hid that the candidate's tongue hole is 1.002 and T2's 1.017, both over; B3's refined level is 1.17 | Corrected in sections 3 and 7 and in KARAR.md |
| 3 | 95 against 100 deg was stated as a fact on single-level values; sibling keys rose 10 to 26 % with refinement | Stated beside every claim: one local level, margin not shown |
| 4 | "Fills raise the load by 4.5 %" was in no public record and understated the across-layer rise at the root (0.46 to 0.54) | Reworded; the rise is given |
| 5 | "About four times the baseline" (2.5 to 3.7); the chatter diagnosis stated as fact while the public record holds exit lines only; S95R missing from the list of accepted runs | Corrected |
| 6 | Public values that are properties of the source blade: the blade's centre-of-mass radius in the hub records, the rotor's centre of mass in the SolidWorks summary, the outer blade's inertia in the dynamics record; design-name tokens | Not changed here: the same kinds of value are in the committed C1 records and are listed in `PRIVACY_AUDIT.md` section 6 for the owner's decision |
| 7 | One coupling test is circular (it proves the algebra); the path hold's zero share cannot fail; the spider also stiffens the coupled patch; `failure_class` matches broad words | Stated in section 3. The evidence for the repair is the solver's own balance on the accepted runs. Classification gates nothing; not changed |
| 8 | Generator: no defect found. Gaps: no CAD test with fold = -1 and fills, none with a stop and fills together, the sweep ignores the pivot hardware, a low-probability sliver from sampling every second point of a free region's edge | Not changed. Fills with a stop are covered by the candidate's full-blade played run and the SolidWorks checks; fold = -1 with fills is untested and no such joint is issued (open) |

Checked and found sound by the reviewer: the utilisation table against `fe.json`, the flow percentages and the stack shares
against `flow.json`, the opening shares against `openings.json`, the identity skip of default fields, the hand-value
coupling tests, the polarity of `sweep_free_regions`, and that no aerodynamic winner or efficiency is claimed.

Not checked by the reviewer: the flow zone table and the dynamics table cell by cell, the SolidWorks record of S95R, and
whether a tolerance differs from an earlier commit (it compared the constants with the values the records state).

Afterwards the diff of `rotor_fe.py` and `fe_rotor.py` against the last commit was read for that last point: no acceptance
tolerance or limit is changed; the only new numeric comparison is the coupling function's own moment identity.
