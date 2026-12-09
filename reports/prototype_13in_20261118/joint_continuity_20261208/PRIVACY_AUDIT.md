# Privacy audit: packed-envelope sizes of the source-derived rotors (2026-12-08)

**What this is.** An audit of the committed (public) content for one leak, and an ordinary, non-destructive update of
that content. It is a record of what was changed in the working tree of branch `feature/printable-folding-prototype`
(base commit `36c1c9e`). It contains no withheld value. It is not a statement that the private data can no longer be
recovered from this repository: section 8 says what still holds it. A second pass on 2026-12-09 (section 2b) closed what the first
pass had listed as seen and not changed.

**The owner's instruction (2026-12-08).** Exact source-derived dimensions, reconstructable packed-envelope dimensions
and dimensioned CAD remain in the private engineering package. Public records keep non-reconstructive progress
summaries, methodological results, angle comparisons and reviewed normalised changes. Rounding one number is not
assumed to prevent reconstruction. No force-push, history rewrite or deletion of repositories or releases is authorised.

## 1. The leak (review item 2a of `tip_fold_refinement_20261206/REVIEW.md`)

The rotors named `SA-…`, `SB-…`, `SC-…` under `reports/prototype_13in_20261118/` (and their revisions R0, A1 to A3, B1
to B5, T1, T2, F90 to F105, C1) are derived from a private vendor blade table. With both outer blades folded, the
packed length of such a rotor is twice the sum of the hinge radius and the joint's wall radius. The hinge radius is
published (it is in every name: `h231`, `h165`, `h99`), the wall radius is the lap radius plus a published gap, and the
lap radius is a published fraction of the blade's chord at the hinge (the `r73`, `r68`, `r61` of a name). One packed
length therefore gives the chord at the hinge. The radius of the packed rotor about its axis is the same sum once and
gives the same chord. The packed width and the open rotor's chordwise extent give extents of the blade parts.

Ratios do the same when their other term is public: the open rotor is as long as its published diameter, so "packed
length over diameter" is the packed length; and the width of a far what-if fold follows from the published outer span
to a few per cent, so a ratio to it gives the packed width to a few per cent.

Until 2026-12-07 the rotor's overall envelope was treated as publishable ("as in the earlier records"). The instruction
above reverses that.

## 2. Findings and what replaced them

"Private copy" means the file as committed at `36c1c9e`, copied byte for byte to
`outputs/private/joint_continuity_20261208/privacy/<record>/<same path>` (git-ignored). Every public replacement keeps
its file name, its `schema` or `kind`, identities, hashes, angles and flags, has `physical_qualification` false, and
names what was removed in a `withheld` entry.

| # | File (under `reports/prototype_13in_20261118/` unless a path says otherwise) | Kind of value | Why reconstructive | What replaced it |
|---|---|---|---|---|
| 1 | `fold_dynamics_20261205/envelope_A1.json`, `envelope_B3.json`; `tip_fold_refinement_20261206/envelope_C1.json` | box of the rotor by fold angle (open and folded), smallest plan rectangle, plan area, box volume, radius about the rotor axis, differences to 87° in mm, plan-area ratio for every angle | packed length and radius: section 1; open row: its length is the diameter, so every ratio to it is a packed size | per angle: whether length and radius are as at 87°, whether the plan area is smaller; for folds from 87° to 110° the change of length, width, height and plan area against the same bodies at 87° in per cent. Private copy kept |
| 2 | `fold_dynamics_20261205/TABLES_B3.md` (generated) | the same table in mm | as 1 | the flags and per-cent changes of 1; "private" elsewhere |
| 3 | `fold_dynamics_20261205/README.md` section 4 and the SolidWorks paragraph of section 7 | packed length and radius in the text, a box table for 87° to 140°, width changes in mm, open and folded envelope read by SolidWorks | as 1; a change in mm beside the same change in per cent gives the size | "the same from 80° to 120°", a table of per-cent changes for 97° and 107°, flags for 120° and 140°; the SolidWorks envelope is referred to the private package |
| 4 | `fold_dynamics_20261205/assembly/MONTAJ.md`, `profile_assembly_20261205/assembly/MONTAJ.md` | open, both-folded and one-folded envelope (SolidWorks) | as 1 | a sentence that the envelopes are private and why; the open length is the published diameter |
| 5 | `fold_dynamics_20261205/assembly/solidworks_B3.json`, `tip_fold_refinement_20261206/assembly/solidworks_C1.json`, `profile_assembly_20261205/assembly/solidworks_A1.json`, `solidworks_R0.json` | `checks.<configuration>.envelope_mm.size` for three configurations | as 1 | the string "private: …" in its place (the convention `step_reopen.json` already used for part extents); the method is kept. Private copies kept |
| 6 | `fold_dynamics_20261205/alternatives.json`, `profile_assembly_20261205/alternatives.json` | `motion.envelope_mm`: open and folded box of every alternative | as 1 | "private: …" in place of each box; new `against_R0.folded_envelope_percent`: the folded box against the reference design's, in per cent. Private copies kept |
| 7 | `profile_assembly_20261205/step_reopen.json` | size of the two reopened assembly STEP files (open, folded) | as 1 | "private: …"; for the open file `length_minus_rotor_diameter_mm` (a difference to the published diameter), which keeps the unit check the size gave. Private copy kept |
| 8 | `profile_assembly_20261205/README.md` (generated), `LIMITS.md` | folded-envelope column of the alternatives table; envelope column of the SolidWorks table; assembly sizes in the "neutral files reopened" sentence; the sentence "the rotor's overall envelope is published" | as 1 | per-cent column against R0; column removed with a sentence; "length within … of the rotor diameter" and "extents in the private package"; the sentence now says the envelope is private since 2026-12-08 |
| 9 | `tip_fold_refinement_20261206/COMPARISON.md`, `comparison.json` (generated) | packed length × width × height of B3 and of C1 in mm, three rows | as 1 | C1 at 100° against B3 at 87° in per cent (read from the two private records); C1's own bodies at 100° against 87° in per cent; plan box in per cent. Private copy of `comparison.json` kept |
| 10 | `tip_fold_refinement_20261206/README.md` section 5, `KARAR.md` section 4 | box table for 87° to 120°; width and height change in mm; B3's and C1's packed size | as 1 and 3 | per-cent table; per-cent changes; a note that the sizes are private and why |
| 11 | `tip_fold_refinement_20261206/REVIEW.md` rows 2a and 11 | row 11 quoted the two changes in mm | beside the per-cent changes now published they would give width and height | row 11 names the changes without the numbers; row 2a records the decision of 2026-12-08. The findings themselves are unchanged |
| 12 | `real_profile_20261202/candidates/SB-h231-p6-…`, `SB-h231-p8-…`, `SC-h165-L71-…/candidate.json` | `folded_envelope_planform`, `folded_envelope_solids`: tip radius folded, circumscribed diameter, length, width, height, length over diameter | as 1; "length over diameter" is the packed length | fold angle and deployed diameter only. Private copies kept |
| 13 | the same three files | `print_fit.parts.*.longest_mm`, `specimen.print_pose_size_mm` | extents of blade parts and of the specimen cut from them (already private by the earlier rule) | removed; the fit flags stay |
| 14 | the same three files and `SA-h99-…/candidate.json` | joint lengths in mm: `spec.lap_radius_mm`, `tab_radius_mm`, `tail_reach_mm` (at full precision), `stop_contact_radius_mm` (three places), `stop_lever_mm` (every load point), `tab_lever_mm`, `aero.zone_radius_mm`, `knuckle_span_mm`, `aero_resultant.from_radius_mm`, `surface.affected_span_mm` | chord-scaled joint lengths, private by the earlier rule and present in this record since 2026-12-02/03; the lap radius over its published fraction is the chord itself, and the knuckle span's outer end is the packed radius. Leaving them would have made rows 12 and 13 pointless | removed. This goes beyond the envelope and is said here plainly |
| 15 | `real_profile_20261202/families_source.json` (3176 candidate rows) | `folded_length_mm`, `folded_width_mm`, `folded_length_fraction`, `inner_part_length_mm`, `outer_part_length_mm`; a part length in mm inside the print-fit reason of 292 rows | as 1, for every hinge place and size of the family: rounding one row to a millimetre hides nothing over three thousand rows | the five columns removed; the reason reads "does not fit the bed" without the length. `nondominated` is unchanged (it was formed with the folded length). Private copy kept; the generator's full table was already private |
| 16 | `real_profile_20261202/README.md` (generated) | column "Folded length / D" of the screening table; "Folded envelope (solids)" and "Folded envelope" columns for the three source-derived candidates | as 12, 15 | column removed with a sentence; "private (…)" in the two columns. The template control `B-h231-interface` keeps its sizes (first-party geometry) |
| 17 | `docs/prototype_13in.md` (three places), `docs/agent/current-state.md` | folded size of the leading candidate; packed length of B3; packed length of C1 with width and height changes in mm | as 1 and 3 | "private", "the same from 80 to 120 deg", per-cent changes |
| 18 | `pyfoldable/application/prototype_ui.py` (*Prototip* page, real-profile section) | row "Katlı zarf (katılardan)" of a built candidate (length × width × height and length as a share of the diameter); column "Katlı boy / çap" of the screening table | as 12, 15 | for a source-derived candidate the row says the size is in the private package; the column is gone and the caption says why. The download button serves the public `candidate.json` of row 12 to 14 |

Two consequences for what a claim says:

- "The packed rotor does not get smaller" is now carried by flags and per-cent changes, not by sizes. A reader can no
  longer check it against a length; the private records can.
- The unit check of the folded assembly STEP file (`step_reopen.json`) rested on its size and its volume. It now rests
  on the volume and the solid count (a file read in another unit would miss the volume by a factor of 10⁹). The open
  file keeps a length check against the published diameter.

## 2b. Second pass (2026-12-09): values an earlier rule had already made private

The standing rule before 2026-12-08 already said: chord-scaled joint lengths (wall, lap and tab radii), a contact
radius, a blade part's extent and a layer count beside the layer height stay private. The items below fall under that
rule and had slipped through in records of 2026-12-02 to 12-06; they are not a consequence of the envelope decision.
Private copies as in section 2 (the previous files byte for byte, the two previous figures included).

| # | File | Kind of value | Why reconstructive | What replaced it |
|---|---|---|---|---|
| 19 | `rotor_loads_20261203/fig_tongue_plan.png` | the tongue's outline at scale on millimetre axes, annotated with the tab radius, the lap radius, the tail's outer radius and the root width; probe circles | lap radius over its published fraction is the chord | redrawn in units of the lap radius (axes x and y over the lap radius), annotations without lengths except the tail's angles and the tongue thickness; the published pin hole is marked on the pin axis and not drawn, because a hole of known diameter drawn to scale gives the unit back; only the as-built probe points are drawn |
| 20 | `rotor_loads_20261203/fig_root_paths.png` | stress against the distance along the path across the tail root in mm | the path's length is the root width, a chord-scaled length | the same points against the share of the sampled path |
| 21 | `candidates/*/fe_summary.json` of `rotor_loads_20261203` (5), `seat_retention_20261204` (2 and the 5 of `audit_of_20261203`), `profile_assembly_20261205` (1), `fold_dynamics_20261205` (3) | probe place and radius, the tab radius quoted in each tail-root probe's text, the place of every peak (`at_mm`, `at_in_plane_mm`, `at_across_mm`, `at_of_in_plane_max_mm`), each contact's `pressure_centroid_mm`, the path coordinate `s_mm` | a tail-root probe and the peak there sit on the tab circle, a peak at the stop wall and the stop's pressure centroid on the wall circle (a contact radius) | probe name, body and text without the radius; no place; the path as `s_over_length`. Stresses, forces, ratios, criteria, counts and verdicts are unchanged |
| 22 | `real_profile_20261202/candidates/SB-…/fe_summary.json` (2) | `runs[].governing.at_mm` | as 21 | removed; a printed pin's peak on the pin axis (hardware) stays |
| 23 | `rotor_loads_20261203/README.md` (generated), `DECISION.md` | column "peak at x, y, z" of the probe tables (37 rows); a hand value's lever and root width | as 21; root width as 20 | the peak without its place; "on its lever over the root's section", the two lengths named as private |
| 24 | the three `candidate.json` of row 12; `candidates/*/motion.json` of `seat_retention_20261204`, `fold_dynamics_20261205`, `tip_fold_refinement_20261206`; `seat_retention_20261204/README.md`; `fold_dynamics_20261205/README.md`; the *Prototip* page | `rotor_reach.reach_mm`, each body's `distance_from_pin_point_mm` and `margin_mm`; "out of reach by … mm or more"; "margins of … mm and more"; the reach in the page's motion table | the reach is the folding blade's farthest point from its pin: with the published outer span, the outer part's chordwise extent. A margin, or a ratio of margin to reach, beside the published place of the hub gives the reach back, so no such ratio is published either | the out-of-reach flags, the play allowance, the tilt bound and the pin; the texts say "out of reach" |
| 25 | `real_profile_20261202/families_source.json`; the three `candidate.json`; `real_profile_20261202/README.md`; `docs/prototype_13in.md`; `full_rotor_20261202/candidates/B-h231-interface/candidate_corrections.json` (one sentence); the *Prototip* page | `max_thickness_ratio`, `smooth_deviation_mm`, `affected_span_fraction` of every source-derived row; the thickness ratio inside a reason (1048 rows); `surface.max_thickness_ratio` and `surface.smooth_deviation_mm`; two README columns and two cells per candidate; two shortlist phrases; a range of the deviation over the source-derived candidates; two columns of the page's screening table | beside the published knuckle thickness the thickness ratio is the chord and the deviation each side is the source blade's own thickness at the pin; the thickened span scales with the chord | removed. New `thickness_order`: the row's place by thickness ratio within its rotor size, which is what the README table and the page sort on (the same rows in the same order as before). `knuckle_thickness_mm` and `thickness_at_pin_mm` stay: they are the designer's stack. `nondominated` is unchanged |
| 26 | `profile_assembly_20261205/slicer_summary_A1.json`, `slicer_summary_R0.json` | `layers_printed_of_layer_slots`; areas "a of b" mm² of the stop, tail, tongue and slot faces; `support_path_between_the_slot_faces_mm`; and the same quantities elsewhere in the file: the two areas of each face check, `brim_path_between_the_slot_faces_mm`, the areas inside `numbers_against_the_reference` | a layer count beside the layer height is the specimen's height; the area of a slot or tongue face is the lap radius squared | shares in per cent, a yes or no for support and brim between the slot faces; each check keeps its share, limit and verdict |
| 27 | `tests/prototype/test_clevis_tail_fillet.py` | a tab radius typed into a geometry test | it was the forward candidate's own | another number: the relations the test asserts hold for any radius |

Consequences for what a claim says:

- The tongue plan no longer shows the 2 mm and 4 mm fillet variants' probe points (their offset from the corner in
  lap radii would give the unit back); the title says where they sit.
- A reader can no longer locate a peak from the public summary (which corner, which side of a hole); the zone name
  stays. The mesh studies' verdicts do not depend on the places.
- "Out of reach" is now a flag without its margin; the README of `fold_dynamics_20261205` gave a lower
  bound of the margins and now says every body is out of reach.
- The correction sentence in `candidate_corrections.json` gave a range of the source-derived deviation; it now says
  the deviation was recomputed against the source blade and is private.
- The screening tables can still be read in order of thickness ratio, not by its value.

## 3. Tools changed (a re-run writes the public form)

| Tool | Change |
|---|---|
| `fold_dynamics_20261205/tools/envelope.py` | writes the full record to `outputs/private/<record>/envelope_<KEY>_private.json` and the public form (`public()`) beside the record; same command line. Through `tip_fold_refinement_20261206/tools/ref.py run envelope C1` the private file goes to that record's private folder |
| `fold_dynamics_20261205/tools/tables.py` | the envelope table of `TABLES_<KEY>.md` from the public form |
| `fold_dynamics_20261205/tools/sw_summary.py`, `profile_assembly_20261205/tools/sw_summary.py` | `envelope_mm.size` is written as "private: …"; a `withheld` entry |
| `profile_assembly_20261205/tools/table.py` (also behind `fold_dynamics_20261205/tools/rev.py table`) | boxes written as "private: …"; `against_R0.folded_envelope_percent`; a `withheld` entry |
| `profile_assembly_20261205/tools/step_check.py`, `write_report.py` | assembly sizes private, the open file's difference to the diameter; the README's three places |
| `tip_fold_refinement_20261206/tools/table.py` | the three envelope rows in per cent; the row against B3 reads both private envelope records and says so when they are absent |
| `real_profile_20261202/tools/candidate.py` | `withhold()`: the public record of a source-derived candidate without the envelope and the chord-scaled lengths (the control is untouched). `specimen.py` writes through the same function |
| `real_profile_20261202/tools/family_study.py` | the five columns are no longer public; the print-fit reason carries no length |
| `real_profile_20261202/tools/write_readme.py` | the three columns |

| `rotor_loads_20261203/tools/summary.py` (writes every `fe_summary.json` of model 3, also under `--out` for the later records) | second pass: `public()` for a source-derived specimen (the control is untouched); the full summary goes to `fe_summary_full.json` beside the private run files |
| `rotor_loads_20261203/tools/write_report.py` | second pass: both figures without a length; `--figures` writes the two figures and leaves the README alone; the probe table without places for a source-derived specimen. The tongue plan is drawn only where the private geometry is present and is never replaced by an empty figure |
| `real_profile_20261202/tools/fe_summary.py` | second pass: no place of a governing peak for a source-derived candidate |
| `real_profile_20261202/tools/candidate.py`, `family_study.py`, `write_readme.py`, `corrections.py` | second pass: reach, margins and the thickness values are in the withheld keys; `thickness_order`; the tables and the correction sentence |
| `seat_retention_20261204/tools/motion.py` (also behind `fold_dynamics_20261205/tools/played.py` and `ref.py played`), `sections.py` | second pass: `rotor_reach` through `candidate.drop_private`; the README sentence from the flags |
| `profile_assembly_20261205/tools/slicer_public.py` | second pass: `sizes_out()`; running it again changes nothing |

The committed public files were made on 2026-12-08 by these same functions applied to the committed records (no CAD
was run). `TABLES_B3.md`, `COMPARISON.md`, `comparison.json`, `profile_assembly_20261205/README.md` and
`real_profile_20261202/README.md` were regenerated by their tools and compared line by line with the previous
versions: only the lines of section 2 differ. (`write_readme.py` drops the correction notice that
`correction_notices.py` adds afterwards; the notice was put back unchanged.)

The second pass was made the same way on 2026-12-09: `summary.public`, `candidate.withhold`, `candidate.drop_private`,
`family_study.thickness_order` and `slicer_public.py` on the committed records; `write_report.py` of
`rotor_loads_20261203` and `write_readme.py` were run and their READMEs compared line by line (only the lines of section
2b differ; the screening table lists the same candidates in the same order).

Tests: `tests/prototype/test_public_records_privacy.py` (no committed record of the six source-derived record folders
carries one of the removed keys with a number, a contact summary no place and no quoted radius; `candidate.withhold` and
`summary.public` on records shaped like the private ones; the figure code checked as text) and a few
assertions in `tests/ui/test_prototype_ui.py` (the *Prototip* page shows neither the folded size nor the folded-length
column for a source-derived candidate).

## 4. Checked and found clean

- Every tracked JSON file of `real_profile_20261202`, `rotor_loads_20261203`, `seat_retention_20261204`,
  `profile_assembly_20261205`, `fold_dynamics_20261205` and `tip_fold_refinement_20261206` (75 files, the template
  control and the CT4 process reference left out) was walked for keys naming an envelope, a box, bounds, an extent, a
  size, a reach, a packed or folded length, width or radius. After the update the keys of section 2 are gone; what
  remains under such names is listed in section 6.
- The numbers of the private copies (every envelope value, every removed joint length and part extent, 120 values at
  one decimal) were searched in every tracked text file of `reports/prototype_13in_20261118/`, `docs/`, `apps/`,
  `pyfoldable/`, `tests/` and `README.md`. The remaining matches in the six record folders were read one by one: they
  are other quantities with the same digits (speeds, stresses, moments, volumes).
- By the same key walk, the JSON records of 2026-12-03 to 12-06 hold no joint radius or contact radius in mm, no
  clearance in mm beside its angle margin, no removed share and no bite arc or reach in mm: `fold_limit_*.json`
  publishes ratios to the wall radius, `fold_end_*.json` flags and "owner-private record", the bite arc is in degrees,
  as their own reviews left them. A cut count stands in `tip_check.json` and `reimport_C1.json` without a spacing
  beside it. What the walk did find is in section 6.
- Identifiers and file names: no name carries a packed size. What the names do carry is in section 5.
- Downloads and the *Prototip* page: the page reads `real_profile_20261202`, `rotor_loads_20261203` and
  `seat_retention_20261204` only; its one download for a source-derived rotor is the public `candidate.json`. The
  records of 2026-12-05 to 12-08 are not shown on the page.
- Figures: the six record folders hold sixteen tracked images (the CT4 process reference left out). The twelve
  `fig_cycle_*.png` have time, angle, speed and torque axes by their tool's labels (the images were not opened). The
  two tail-root figures were redrawn in the second pass and looked at afterwards; the two seat-stack figures are in
  section 7. No tracked figure shows a packed or open rotor.
- Tests: none asserted an envelope number of a source-derived rotor.

## 5. Published identifiers and first-party numbers that combine into a reconstruction

Nothing here was renamed or removed. Each line says which published value, with which withheld value, gives which
source dimension; no result is computed.

- `h231`, `h165`, `h99` in a name, `dimensions.hinge_radius_mm`, `hinge_fraction`: with a **packed length** or a
  **packed radius about the axis** they give the wall radius of the joint.
- `r73`, `r68`, `r61` in a name, `lap_radius_over_chord`, `ranges.variants_fold_pin_fraction_lap_over_chord` in
  `families_source.json`: with a **lap or wall radius** (or the packed length through the line above) they give the
  chord at the hinge. The published radial gap (`radial_gap_mm`) is the difference between lap and wall radius.
- `fwd55`, `back40` and `pin_chord_fraction`: with a **packed width** or the open rotor's **chordwise extent** they
  place the pin on the chord and turn a part's extent into a chord.
- `dimensions.outer_span_mm`, `diameter_mm`, `tip_radius_mm`, `hub_radius_mm`: with a **part's longest extent**
  (inner part: hub to joint; outer part: joint to tip) they give the lap radius; with a **ratio to the diameter** they
  turn the ratio into a length.
- `ranges.in_plane_scale` in `families_source.json` states that the joint's in-plane lengths scale with the local
  chord over a published reference chord, and the issued kits publish the reference lengths: any one **in-plane joint
  length in mm** (tab radius, stop lever, zone length, tail reach) gives the chord.
- The fold-angle law is published: a **clearance in mm beside the angle margin** it belongs to gives the wall radius.
- Changes in per cent between two packed states (now published) with the **same change in mm** (published until
  2026-12-08) give the size.
- `-L41`, `-L55`, `-L71`, `-L89`, `-L135` in the `SC` names are outer spans in mm, a first-party choice; they act as
  `outer_span_mm` above.

## 6. Still open (seen and not changed; for the owner's decision)

Kind of value and place only. Items 1 to 6 of the first pass's list were closed in section 2b.

- **Centres of mass.** `blade_cg_radius_mm` in `fold_dynamics_20261205/hub_B3.json` and
  `tip_fold_refinement_20261206/hub_C1.json`, `blade_half_centre_of_mass_mm` in
  `profile_assembly_20261205/assembly/solidworks_A1.json` and `solidworks_R0.json`, `outer_cg_mm` in the three
  `candidate.json`. Review item 2e accepted the hub records' value as a rotor-level input of the centrifugal load. A
  centre of mass is not an extent, but the outer blade's chordwise centre of mass is a property of the source
  sections. Left as they are.
- **Other sizes of the specimen in the slicer summaries** of `profile_assembly_20261205`: bed contact area, brim path
  length, first-layer bead areas, the supported plan area under the blade stub, support filament. They are sizes of
  the specimen in its print pose; the second pass removed only the quantities named in row 26.
  `seat_retention_20261204/slicer_summary.json` holds brim paths, supported plan areas, support filament and other
  areas in mm², and `fold_dynamics_20261205/slicer_summary_B3.json` brim paths; neither was changed.
- **What the normalised forms still carry.** The tongue plan shows the tab radius and the tail's reach as shares of
  the lap radius (ratios the scaling rule of section 5 fixes anyway). The path's nodes as shares of its length stand
  beside the mean element edge in mm of the same region: on a uniform mesh the two would give the length, on these
  graded meshes only roughly. `thickness_order` gives the order of the thickness ratios, and the published limit of
  25 % says on which side of it a row lies.
- `seating_lever_mm` and `seating_ratio` in `families_source.json`: the distance of the centrifugal line from the pin,
  a property of the outer blade's centre of mass and the pin's place on the chord.
- `real_profile_20261202/source_geometry.json` and the README's sentence from it: ranges of the source blade against
  the project template over the span (chord ratio, twist difference, thickness ratio, quarter-chord offsets), and
  `ranges.in_plane_scale`. Ranges, not station values; the record's first review left them.
- `real_profile_20261202/candidates/*/fe_summary.json`: `print_frames` and `reference_loads` were not gone through
  key by key.
- `tip_fold_refinement_20261206/README.md`, `KARAR.md`: values of that record's own review (bite volumes, shell
  ratios, masses) were not re-audited here.
- The first-party template designs (`B-h231-interface`, the CT1, CT4 and F1S kits, the earlier 13-inch study, the
  800 mm study) keep their envelopes, joint dimensions, probe places and figures: their geometry is first-party.

## 7. What could not be checked

- `profile_assembly_20261205/fig_seat_stack.png` and `seat_retention_20261204/fig_seat_stack.png` could not be opened in
  this audit (a read guard of the session); by their tool's comment they are a schematic with nominal hardware sizes.
  The previous `fig_tongue_plan.png` could not be opened either; what it carried was read by the coordinator and from
  its tool's code. Both new tail-root figures were opened after they were drawn.
- `tests/application/test_gallery_figures.py` was not re-run in the second pass: other jobs were writing into the tree,
  and three of its tests compare the tree's status before and after.
- No tool that needs the CAD kernel, SolidWorks or a solver was run (`envelope.py`, `sw_summary.py`, `step_check.py`,
  `design.py`, `candidate.py`, `family_study.py`, `summary.py`, `fe_summary.py`, `motion.py`, `sections.py`, `corrections.py`): their changes were compiled and, where a function can run on a
  stored record, run on the committed records. A full re-run would show whether a tool's output matches the committed
  public files to the last digit.
- `tests/prototype/test_clevis_profile.py`, `test_clevis_motion.py` and `test_prototype_cad.py` were not run (a CAD
  job was running). `test_clevis_motion.py` reads `real_profile_20261202/tools/candidate.py` as text for one constant,
  which did not change; the other two do not use a changed tool. The full test suite was not run.
- Untracked files (STEP, STL, 3MF folders, archives, `.claude/`, `.serena/`) were not audited: they are not public
  content of this branch.
- The pull-request text, its review comments and CI logs were not read.
- Whether the per-cent changes now published are safe against every combination with values outside this repository
  (a vendor's own sheet, a photograph with a scale) cannot be shown from inside it.

## 8. What this increment does not erase

Every value named in section 2 is still in the commits of this branch up to and including `36c1c9e`, in the
pull-request's commit list and in any text of the pull request that quoted it, in the hidden pull-request refs the
host keeps for a pull request whatever happens to the branch, and in every clone and fork made before the update.
This increment changes the current tree only. It does not rewrite history, force-push, or delete a repository, a
branch, a release or a pull request, and none of those was authorised. Removing the earlier values from the hosted
repository would take a history rewrite together with the host's own removal of cached and pull-request refs, and
would still not reach clones and forks; that is a separate decision of the owner.

The private copies of the previous files and the full records are in `outputs/private/` (git-ignored, the owner's
private engineering package); they are not part of this repository.
