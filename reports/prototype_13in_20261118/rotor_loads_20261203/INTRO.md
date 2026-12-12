# Rotor loads, pin retention, stop-tail root and played motion (2026-12-04)

Continuation of `real_profile_20261202/` from commit `954819b`. It corrects how the two source-derived 660 mm candidates
(forward fold with a Ø8 pin, backward fold with a Ø6 pin) and the template control are loaded and held in the contact model,
finds out why the forward candidate's stop-tail root did not converge, compares root geometries, and closes the folding
check with clearances. **Physical qualification is false for everything here.** Nothing was printed, measured, spun, sent
or bought. Speeds are comparison points and no speed is permitted by this record. Material values are exploratory.

**Correction, 2026-12-05 (tensile coverage).** The governing tensile figures of this record's contact solutions were taken over a fixed list of zones that left out the tongue's hole wall inside the pin's bearing zone, the tail at the wall, the cheek roots' outer fibre and the two whole-body zones. Read again over every structural zone, 26 of this record's 34 judged runs change and 6 move from at most 1.00 to above 1.00 with the safety factor (runs the evidence contract does not count included); old and new figures stand side by side in [TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md). Where a sentence below says a governing value is inside or under the exploratory limit, that table decides. The peaks concerned are contact peaks at a hole rim and are not mesh-converged: they are neither a failure prediction nor a margin. The stored solutions and every other number of this record are unchanged.

The earlier record is unchanged except where it says so itself (its play records and motion table were regenerated, and
one paragraph of its decision text is marked as updated). **Its contact section 7 is superseded by this record**: those
runs used the single-tab loading and the single-node pin hold described below and are not used to rank anything here.

## 1. Evidence reproduced before anything was changed

| # | Statement checked | Verdict | What this record does about it |
|---|---|---|---|
| 1 | The forward candidate's combined steel-pin utilisations were 0.660, 0.670 and 0.825 at contact sizes 0.6, 0.5 and 0.4 mm: a mesh-sensitive peak, not a reserve | reproduced from the stored runs (`real_profile_20261202/candidates/SB-h231-p8-t20-c18-fwd55-r73/fe_summary.json`) | the peak sits on a sharp re-entrant corner; section 5 shows what it does under local refinement and with a radius |
| 2 | The earlier loading was one tab force `(fold·Ms/L, P, Mc/L)`; the blade's own force along the pin and the couple about the span axis were not applied | reproduced | section 2: the external loads as six signed components. The forward blade's external force along the pin is +6.33 N (the −6.33 N of the earlier summary is the pin's reaction on the blade); the tab carried +4.37 N there, the force that made the chord couple. The external span couple is +5.7 N·mm forward and −35.7 N·mm backward (the earlier figures, with the opposite sign, were again the reaction) |
| 3 | `clevis.loads` balances the blade with an analytical stop reaction and the contact model then took the pin reaction's in-plane magnitude as an external span pull | reproduced: 85.86 N was applied along the span where the external load is 85.39 N along the span and 1.85 N along the chord; along the chord the pin reaction differs from the external load by the hand balance's 7.08 N stop reaction | the model is loaded with the external resultant and the contacts find the stop and pin reactions (stop force in section 4) |
| 4 | The pin was held along its axis at one end node, and a distance rule marked peaks near it | reproduced; the rule gave "no verdict", which was the right reading and no more | the pin is retained by head and retainer contact, its section resultants are recovered, and no distance rule is used (sections 3 and 4) |
| 5 | The forward candidate's played-motion record failed with `tongue (outer): expected one solid, got 0`; other play records never combined in-plane float with rocking | reproduced, with its cause: the kernel returned an empty union of the tab and the blade body without an error | `clevis.build` checks that union's volume and cuts the tab to the other loft when it fails; both 660 mm candidates were followed through 81 combined poses (section 6) |
| 6 | The delivered archive held the CT4 process projects and JSON reports, but no solids of the source-derived candidates | reproduced: those solids are private | `tools/bundle.py` writes an owner-private bundle with the candidates' STEP files, specimens, model inputs and results, hashed and reopened (section 8) |
