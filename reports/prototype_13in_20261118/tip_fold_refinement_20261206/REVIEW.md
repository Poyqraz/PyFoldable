# Independent review of the tip and fold-stop change (2026-12-06)

Two read-only reviews by a reviewer that did not write the code: the generator change first, the record second. The
reviewer cannot run code; every fix below was run by the implementer and the test or tool that shows it is named.

## 1. Generator change (`clevis.py`, `source_blade.py`, `mass.py`, tests)

| # | Finding | What was done | Shown by |
|---|---|---|---|
| 1 | The bite's reach was measured and reported but never bounded: only a fixed annulus of 18 mm limited it, and a cut that ran into the limits of its sector would have ended in a step | `build()` now refuses a stop whose cut body reaches more than `FOLD_STOP_MAX_REACH_MM` (8 mm) outside the wall radius, touches either limit of its sector, or removes nothing. The reach is read on the cut body's edges (a sliver's faces may not tessellate) | `test_the_fold_stop_is_a_bounded_bite_with_a_pad_that_meets_a_facet_at_the_stop_angle`; every stop variant of this record builds under the check |
| 2 | The test's "nothing is cut beyond the reach" started at the measured reach: true by construction | The test now holds the reach under the fixed limit, the sector under a fixed width, and compares the blade outside the whole sector with the uncut one | same test |
| 3 | A pad between 0 and 1 mm built a 1 mm pad under another identity | `validate()` accepts 0 (no pad) or 1 to 6 mm | `test_the_fold_stop_fields_keep_every_identity_and_are_bounded` |
| 4 | `fold_plan` returned nonsense for a rearward fold (polar angles across 0/360) and `_polar_on` held the end value outside an outline's radii | both raise | same CAD test (`fold_plan` with `fold=-1`) |
| 5 | `span_radii(..., "stations")` gave a reversed list when the loft started at or outboard of the last station | raises | `test_the_tip_loft_takes_the_planform_stations_and_holds_the_end_section_without_ringing` |
| 6 | The edited mass test compares with the same adaptive integral the mass route now uses | Kept, and said here: the exact comparison is against `clevis.volume` (the same integral through another function), the independent one is the kernel's fixed-order volume within 1 %. The inertia convention is still tested on a box, where both integrals are exact | `test_mass_properties_seat_the_distal_on_the_stop`, `test_inertia_follows_the_tensor_convention_used_by_the_loads` |
| 7 | The 0.01 mm leading-edge tolerance of the tip-loft test may be close to its own sampling error | Not changed: geometry and sampling are deterministic (no random input), so the check cannot flicker on one kernel version; a kernel update that moves it would show as a plain failure to look at | stated |

Found sound by the reviewer on reading: identities of every earlier joint at the new fields' defaults; `validate()`
before `build()`; `tip_loft="grid"` as the old call; the chord floor's sign (trailing edge kept) and no effect at zero;
the signs of the bite, pad and facet for a forward fold; the bite starting outside the wall radius.

Not checked by the reviewer: anything that needs the kernel (the facet's turn direction against `outer_at`, whether a
sector wall truncates the bite). Those are covered by the solids: the fold-end record finds the pad on its facet at the
designed angle and nothing else touching before it.

## 2. The record, its tools and the code added after the first review

| # | Finding | What was done | Shown by |
|---|---|---|---|
| 1 | The README said "zero interference in every configuration" and "0.3 deg past the stop: the pad on the facet", but the public SolidWorks summary held three configurations and no probe; and since touching is not interference in those settings, zero at 100.0 deg alone does not show that the stop engages | `sw_summary.py` now copies the interference count of all seven configurations and the past-the-end probe (pieces, volume; its place stays private). The README cites both and says what zero at the folded angle does not show | `assembly/solidworks_C1.json`: `interference_by_configuration`, `fold_end_probe` |
| 2a | The packed radius about the rotor axis, beside other published values, gives a length of the joint | The radius column and row are gone from this record's README and table. **Not closed:** `envelope_C1.json` keeps the earlier record's schema, and the packed length (here and in B3's committed record) carries the same information. Whether the rotor envelope stays publishable is the owner's decision; it is put to them. **Decided 2026-12-08: private.** The current files carry no packed or open size any more (changes in per cent only); earlier commits still do: `../joint_continuity_20261208/PRIVACY_AUDIT.md` | README section 5, `COMPARISON.md` |
| 2b | Layer counts of pad, bite face and facet beside the layer height are those features' lengths | `tools/slicer_public.py` writes the public copy without them; the README no longer quotes them | `slicer_summary_C1.json` |
| 2c | The removed share of the stub beside the removed volume gives the stub's volume and with the stub's length a mean section of the joint zone | the share is private in `sections.py` and `relief_study.py`; removed from both JSON files and from the README | `sections.json`, `relief_study.json` |
| 2d | "110 deg is past the 8 mm reach limit" beside the bite arcs | kept as "over the generator's reach limit": the reach is a distance outside the wall circle along the cut, not the arc's length, and no radius follows from the pair | stated |
| 2e | `hub_C1.json` carries the blade's centre-of-mass radius | unchanged: the schema of `hub_B3.json`, a rotor-level value used for the centrifugal force | stated |
| 2f | "0.498 mm measured" beside the stop angle, although the record calls that distance private | removed from the README; the public file states the tolerance it was read with | `fold_end_*.json`: `tolerance_mm` |
| 3 | The shell section (0.848) was called "the smallest affected section", but plane cuts through the bitten corner lose more (area 0.73, in-plane modulus 0.62, out-of-plane modulus 0.31 of B3's at the same cut); and "no blade section outside the knuckle changed" is defined by a plane, not by the cylinder | Both are reported side by side in the README, the Turkish note and the table, with what each is; "outside the knuckle" is worded as what the tool tests | README 3.3, 3.4, 7; `COMPARISON.md` |
| 4 | "Never under 0.5 mm before the stop" covered only the window from 5 deg to 5 deg before the end; the two yes/no flags hide tolerances of 0.02 mm and 0.05 deg; "one piece = pad on facet" is a count | The sentence is scoped to the window; the tolerances are in the public files; the piece's identity is referred to the private record and the SolidWorks probe | `fold_end_*.json`, README section 4 |
| 5 | Numbers without a public source or disagreeing with one: 0.06 mm inboard, the 1.1 mm wave, the 1.2 mm floor against a 1.15 mm test, "diameter unchanged" from the planform only, the mass-route percentages, 109.5 deg, 0.09 mm, "2.5 times" at 105 deg (unlike bodies), T2's 0.16 mm between stations unmentioned | `tip_check.json` gained the stations inboard of the last one, the signed swing about the held section, the solid's own reach to the tip radius and the fixed-order over adaptive volume; the README quotes those, names the test for the 18 %, marks the specimen's 109.5 deg as private, quotes the slicer's own flag instead of 0.09 mm, and mentions T2's 0.16 mm. "2.5 times" is now 2.1 (72 to 150 mm3, both without pad) | `tip_check.json`, README 2, `KARAR.md` |
| 6 | The table's B3 packed row comes from the earlier record and differs from C1's bodies at 87 deg by more than the angle's effect; identities shown as measurements | a row with C1's own bodies at 87 deg; the note says where B3's row comes from; "reference" instead of 0 and 1 | `COMPARISON.md` |
| 7 | "Nothing inboard changes" is not exact: the 0.98 R mark is interpolated by the shape-preserving cubic (B3's by a straight line) and a table row within half a grid step inboard of it is dropped; with a table whose chord rises again the lifted chord could fall under the floor | The docstring and the README say what is and is not unchanged; `chord_of` clamps to the floor; a planform whose stations stop at 0.98 R is tested to be untouched by a floor | `test_a_chord_floor_takes_the_table_to_its_tip_and_keeps_the_trailing_edge` |
| 8 | `cad.tessellate` retried on any `AttributeError` and did not check that the merged body is the same body | Only the mesher's own failure is retried; the merged body's volume must equal the original's to 1e-5, else it raises; the test reads the mesh's enclosed volume and that another `AttributeError` passes through | `test_tessellate_falls_back_to_the_body_with_seams_merged_when_the_mesher_drops_a_face` |
| 9 | The sector check compares polar angles taken modulo 360 with unwrapped limits | No change to `clevis.py`: a forward fold's corner lies between 0 and 360 deg without a wrap (rearward folds are refused before); the test now asserts it for the built stop | `test_the_fold_stop_is_a_bounded_bite_...` |
| 10 | No test made a refusal happen; one assertion was vacuous; two `raises` had no message | The built stop is rebuilt under a reach limit of half its reach and must be refused; the vacuous assertion is gone; the two refusals of the tip finish are matched by their messages. The sector-limit refusal and "removes nothing" are still not triggered by a test | the same tests |
| 11 | "Packed size unchanged" in the status document against a width and a height that do change (the two differences in millimetres stood here until 2026-12-08; with the changes in per cent they would give the sizes back); `motion.json` listed before it existed; this section missing; "unchanged by construction" for edges that differ by up to 0.10 mm; T1 and T2 spans differing by less than one cut | corrected, written, reworded; the two spans are called equal at the cuts' resolution | `docs/agent/current-state.md`, README |

Found sound by the reviewer: the relief, section, envelope, dynamics and re-import tables against their files; the angle
gain and the removed volumes; the table tool's formulas and column mappings; `fold_end.py` failing closed on kernel
failures; the identity tests of earlier joints.

Not checked by the reviewer: `contact_view.py`, `tip_sample.py`, `reimport.py`, the SolidWorks tool's internals, the
kernel's inertia convention in `sections.py`, any private file. Nothing was executed by the reviewer.

Left open on purpose: 2a (the owner's decision; taken on 2026-12-08, see the row), the untested sector-limit refusal (10), and everything in the README's
section 9.

## 3. Found by the record's own check after both reviews: the stop under play

Neither reviewer could run the fold with play, and the first version of the stop passed everything that was run before
it: the nominal solids, the bisection, SolidWorks with the pin centred. The 81-pose record then showed the joint
grazing inside from about 89 deg in a third of the poses, 24 binding states and 7 unresolved ones. The stop was not the
first contact with play, which is what a stop is for.

| Cause | Change | Shown by |
|---|---|---|
| The bite started at the wall circle; the shoulder's root between the tongue's rim and the wall circle stayed within the pin's in-plane float of the inner blade's nose | the bite starts at the tongue's rim (`lap_radius_mm`) | `test_the_fold_stop_is_a_bounded_bite_...`: the built stop with 0.19 mm of float in eight directions at three angles before the stop, no common volume (0.21 mm3 before the change) |
| The facet ended 0.4 mm beyond the pad; the pad slides along the oblique face as it closes and, with the float, caught the facet's end | `FOLD_STOP_FACET_MARGIN_MM = 1.0` | the same test (its last angle is just before the pad lands) |

After the change: the played record is clear in all 81 poses from 15 to 99 deg with no unresolved state, the earliest
contact is at 99.75 deg and on the pad, and SolidWorks finds no interference of an outer blade shifted by 0.19 mm with
its inner blade at 95 and 99 deg. Everything that depends on the joint was built again (solids, fold ends, sections,
relief study, SolidWorks assembly and re-exports, specimen draft, slicing, fold cycle, envelope). The second reviewer
read the record before this change; the numbers it checked against the files were rewritten from the new files, and
`tools/table.py` writes the table from them.

What this says about the method: a clearance measured between two bodies outside the knuckle, and a common volume of
centred solids, do not see what play does inside the joint. The played record is the check that does, and it is slow
(three hours here); the float probe in the test is the quick form of it.
