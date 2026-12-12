# Joint revision study: a lower pivot, and the slot against the cambered section (2026-12-09)

A study for the increment after S95R (`joint_continuity_20261208`). It compares concepts and names one recommendation for
each of the two questions that record left open. **No joint was redesigned, built, printed, purchased or measured here**;
`physical_qualification` is false. S95R and every issued kit keep their identity: `ClevisSpec` is unchanged. The only code
is one entry in the pivot hardware table (a proposal, not an issued pivot) and the analysis tool of section 2.

| | Recommendation | Evidence it rests on | Not shown |
|---|---|---|---|
| Pivot | **T4C**: the sleeve becomes a threaded spacer of the same diameter; a washer and a 0.9 mm head on each face, no nut. Printed parts unchanged | catalogue sizes read on sources; the stack drawn by the kit's own function: washer and head stand 1.9 mm over each face instead of 2.5 and 3.7 (the far face adds the axial play in both) | no flow case, no thread test; a flush pivot was **not** found |
| Slot | **lean the layer about 3 deg about the span axis, trailing side toward the suction side** (a new field, off by default) | the generator's sections read against the stack: the only placement that improves both sides; it costs no thickness and no bearing length | a geometric proxy only; the one flow case that exists says the pressure side is not where the lift is, and the lean gives up fixed cheek on the trailing suction side |

What is public: shares, ratios, angles, hardware sizes and the joint's own first-party thicknesses. Places in the joint,
depths and areas are in `outputs/private/joint_revision_study_20261209/`.

## 1. The pivot

**The present stack (S95R).** On each face a washer (12 x 1.0) on the sleeve's end; over it a low head (9 x 1.5) on the
suction side and a thin nut (2.7) on the pressure side: 2.5 and 3.7 mm proud on a knuckle 6.1 mm thick. The earlier
record's flow cases put the stack at about half of the joint's remaining drag; a low head on the suction side removed half
of the stack's drag and nearly all of its lift cost, and washers alone (a device) 75 % and 85 %.

**Two things any concept has to keep.** (1) The pin bears in each cheek's bore over the cheek's 1.8 mm; a recess for a
washer or a head shortens that by its depth. (2) The washers are not only the pin's retainers: they are the two bearing
elements that limit how far the cheeks can be pried apart (the contact model's head and clip), so a retainer smaller than
about the present 12 mm changes the load path, not only the look.

**Catalogue parts read on 2026-12-09** (nothing purchased or held; every size is as its source states it):

| Part | Size as read | Source |
|---|---|---|
| round spacer, M4 through thread | outside 8 mm, length 6 mm (5 mm also listed), steel; length tolerance not read | RAF M1103-4007-S, mwcomponents.com/shop/m1103-4007-s |
| the same with M5 thread | outside 8 mm, length 6 mm, steel or stainless | RAF M1103-5008-S |
| extra-low head screw M4, cross recess | head 8 x 0.9, lengths from 4 mm | NBK SEC-TBZ (product table; the drawing was not opened) |
| low head socket screws | M4: 8 x 1.5, lengths from 5 or 6 mm; M5: 9 x 1.5, from 6 mm; Torx M4 8 x 0.9 from 6 mm, M5 9 x 1.0 from 8 mm | NBK SSH, SSHS, SET |
| large washer M4 | 4.3 x 12 x 1 | ISO 7093 table, schrauben-lexikon.de |
| shim rings DIN 988 | with 12 mm outside only 6 x 12 (bore 6.03 to 6.15); 4 x 8 and 5 x 10 exist; 0.1 to 0.5 and 1.0 thick | westfieldfasteners.co.uk guide (not the standard itself) |
| barrel nut M4 (binding post) | barrel 5 x 6, head 10 x 3.0 | Accu Z41M4X6-316 |
| countersunk socket screws | M3: head 5.54 to 6.72, 1.86 high; M4: 7.53 to 8.96, 2.48 high; commercial lengths from 8 mm | ISO 10642:1997 preview table |
| parallel pins, 8 mm | shortest commercial length 14 mm (unhardened), 18 mm (hardened) | ISO 2338:1997, ISO 8734:1997 previews |

Not found on a source: any sleeve nut or flanged nut with an 8 mm barrel shorter than 7 mm; a steel binding post with a
head lower than a nut; a low head of 10 mm or more at M4. Not searched: weld nuts, rivets.

**Comparison.** "Proud" is the height of washer and head (or nut) above the knuckle's face, suction / pressure side; the far
face adds the stack's axial play (0.15 to 0.35 mm) in every sleeve stack. P0 is S95R's parts list (the issued S5C entry with
its button head draws 3.75 and 3.85 with the nominal play).

| Concept | Proud [mm] | Retention path | Assembly | Cheek's bearing length | Before it could be trusted on a rotor | Verdict |
|---|---|---|---|---|---|---|
| P0, present: sleeve, through screw, two washers, low head and nut | 2.5 / 3.7 | head, washer, sleeve, washer, nut: one thread | sleeve through the three bores, screw from the suction side, nut | 1.8 mm (as issued) | as in the earlier record: that the nut stays tight | baseline |
| **P1, T4C: threaded spacer, a washer and a short extra-low head screw on each face** | **1.9 / 1.9** | each washer clamped on its end of the spacer by its own screw: two threads of 3.0 mm and of 2.55 to 2.75 mm (0.64 to 0.75 d) | spacer through the three bores; shims on one end are part of the stack (the 6 mm spacer is shorter than knuckle plus play by 0.25 to 0.45 mm); washer and screw from each face; the screw ends stay 0.25 to 0.45 mm apart | 1.8 mm, unchanged: same bores, same seats, same washers | that two short threads stay tight: the fold rubs a washer on its seat in one sense, which is the loosening sense for one of the two screws, and tightening one screw can turn the spacer against the other, so both need a thread lock and a way to hold the spacer; their pull-out strength; the spacer as a pin through its threaded section; a cross recess gives a poor torque control | **recommended for the next specimen** |
| P2, T4C on seats sunk by 0.5 mm (a generator field, not built) | 1.4 / 1.4 | as P1 | as P1; the printed seat becomes a shallow pocket | 1.3 mm (-28 %) | a contact solution of the cheek with the shorter bore: the cheeks sit at about half of the exploratory line today, and a rise in proportion would bring them to about 0.7; whether a 0.5 mm pocket prints clean on a face built in layers along the chord | a later option, only after P1 and its own contact solution |
| P3, flush: a pin shorter than the knuckle between a blind bore and a closed bore | 0 / 0 | a printed skin about 0.5 mm thick on one face, and on the other a plug that has to be bonded or taped: no catalogue screw seats flush in an 8 mm pin (countersunk heads are 2.5 mm high and start at 8 mm length) | pin in through one face, plug bonded | about 1.25 mm (-30 %) on both cheeks | a positive retention that is not an adhesive; the cheeks would lose both washers, i.e. the elements that limit their spreading; no inspection, no disassembly without destroying the plug | **not recommended**: flush, but the retention is glue and the load path changes |
| P4, a smaller pin (binding post or M4/M5 screw in the printed bores) in a locally thicker knuckle | 0 to 1 | heads sunk into thicker cheeks | as a screw joint | 1.8 mm only if each cheek grows by the head's height | the tongue's hole is at the exploratory line already; a 5 mm pin raises the bearing pressure there by 8/5; a knuckle thicker by 2 mm is a third more section thickness at the pin; the binding post read has a 3.0 mm head | **rejected** on the strength item this study carries |
| P5, headed turned pin with a retaining ring (H12 of the table) | 1.6 / 1.9 | a ring in a groove | pin from one face, ring on the other | 1.8 mm | the ring's seat in its groove (not modelled, not assessed); a turned part, no standard | no lower than P1 and not a catalogue part |
| P6, printed trunnions on the tongue snapping into blind bores | 0 / 0 | the cheeks' own stiffness | cheeks sprung apart | about 1.3 mm of plastic | the flap couple pries the cheeks apart: the load that must be carried is the one that releases the blade | **rejected** |

**Recommendation: P1 (T4C).** It is the lowest stack the catalogue parts read here allow on S95R's unchanged printed
parts: the bores, the 14 mm seats, the washers and therefore the contact model's bearing elements are the issued ones, and
the nut is gone. The spacer has 94 % of a solid pin's bending stiffness (the present sleeve 76 %), so the contact
solutions' solid pin stands for it better than for the present stack. The washers are centred by the screws in the
spacer's own thread (0.25 mm nominal offset from the hole's centre instead of 0.55; 0.41 against 0.81 at the limits, with
the M4 thread's smallest diameter taken from memory of its standard), which leaves more of the seat ring.
The entry is `clevis_kit.PIVOT_HARDWARE["T4C"]`; `pivot_solids` draws it, and a test holds its sizes (1.9 mm on the head's face, 2.05 mm with the nominal play on the far
face, against 3.75 and 3.85 for the issued stack as drawn) and the fit of the two screws in the 6 mm thread with the shims.
The 94 % is at the thread's nominal diameter.

**Open risks, stated plainly.** No flow case was run: T4C lies between the two cases the earlier record solved (low head
on the suction side; washers only) and is not placed by this study. Two threads can fail where one could; either one
releases the pin. The thread engagement is short (0.64 d at the least). Thread tolerances and the spacer's length tolerance
were not read. The record tools that read the nut directly (`flow_case.py` and the earlier motion and package tools) cannot
take T4C until they read the far-side head instead. A flush pivot was not found: with
catalogue parts it needs either the cheek's bearing length (P2, P3) or a thicker section (P4).

## 2. The slot against the cambered section

Tool [`tools/slot_fit.py`](tools/slot_fit.py), record [`slot_fit.json`](slot_fit.json). The generator's own thickened
sections are read in the hinge frame on a 0.25 mm grid inside the lap circle; a stack rule says where each fixed cheek
exists and how far below the continuous skin the first printed material lies. Zones are quadrants about the pin.

**What limits the fit is thickness, not placement.** The three layers need 4.1 mm (two cheeks of 0.8, the 2.0 mm tongue,
two clearances). In the trailing outboard quadrant the section is that thick over 36 % of the area only, and the
generator fades the thickening out over the last quarter of the chord. Where the stack ends on the suction side the skin
steps down onto the tongue's face by the thinnest cheek plus the clearance (0.65 mm) and runs out to nothing where the
skin meets the tongue. That step belongs to any tongue between two cheeks in a section that thins; a placement can move
it, not remove it.

**One calibration point, and what it says.** The earlier record solved one buildable what-if in the flow model: cheeks
kept from 0.4 mm instead of 0.8, not distinguishable from S3 in lift or drag. In this proxy that what-if removes 92 % of
the pressure side's recess volume and leaves the suction side as it was. So the pressure side's recess is **not** where
the reduced flow model's lift loss sits; by elimination it is the suction-side transition or something this proxy does
not draw (slits, the trailing edge's own end). Recess volume is therefore read here as geometry, never as lift.

Recesses are in units of the base design's whole recess volume outboard of the split (suction 0.27, pressure 0.73).
Every variant is a surface of revolution about the pin or a change of the section, so the tongue turns in its slot by
construction; none was built or folded for this table (one feasibility run of the recommended lean is below).

| Lever | Suction recess | Pressure recess | Suction cheek: trailing / leading outboard quadrant | Section thickness at the pin | Swept volume and stops | Tongue and cheek strength | Verdict |
|---|---|---|---|---|---|---|---|
| base (S95R) | 0.27 | 0.73 | 42 % / 84 % | 1.00 | | | |
| calibration: cheeks from 0.4 mm | 0.24 | 0.06 | 42 % / 84 % | 1.00 | none | none | flow: not distinguishable |
| slot 0.4 mm toward the pressure side, same knuckle | 0.30 | 0.81 | 49 % / 88 % | 1.00 | the tongue's whole disc moves; stops move with it | cheeks 2.2 and 1.4 mm at the pin: the pressure cheek's bore -22 % | rejected: both recesses grow |
| whole stack 0.4 mm toward the pressure side, section thickened to hold it | 0.19 | 0.70 | 57 % / 91 % | **1.11** | as above | unchanged | rejected: buys the suction side with 11 % more section |
| layer leaned 2 / 4 deg, trailing side toward the pressure side | 0.26 / 0.60 | 0.63 / 0.23 | 51 % / 77 %, 48 % / 68 % | 1.00 | the fold plane leans by the same angle | unchanged | rejected: at 2 deg the suction recess does not move and the leading strip loses cheek (84 to 77 %); at 4 deg the suction recess more than doubles. The pressure recess falls in both |
| **layer leaned 3 deg, trailing side toward the suction side** (2 / 4 deg) | **0.20** (0.22 / 0.19) | **0.03** (0.06 / 0.06) | 32 % / 92 % (35 % / 90 %, 29 % / 94 %) | 1.00 | the fold plane leans 3 deg: folded, the tip lies about 5 % of the outer blade's length toward the pressure side; pocket, tail, bite, pad and facet are drawn in the hinge frame and follow | thicknesses, bores and the hole unchanged; 5 % of the outer blade's normal force enters the hinge plane, toward the deployed stop by the sign of this frame | **recommended lever** |
| layer a shallow cone, 1.5 deg toward the pressure side | 0.29 | 0.66 | 53 % / 91 % | 1.00 | conical slot faces; axial play becomes radial play | unchanged | rejected: no gain |
| axial clearance 0.20 instead of 0.25 mm (existing field) | 0.22 | 0.63 | 43 % / 85 % | 1.00 | less play for the same pose set | unchanged | a tolerance question, not a geometry lever |
| tongue 1.6 mm, cheeks 2.0 | 0.25 | 0.48 | 46 % / 85 % | 1.00 | thinner disc | **tongue's hole and neck -20 % area, -36 % bending** on the item at the exploratory line | rejected |
| tongue 2.0 mm at the tab thinning to 1.2 mm at the lap radius, all round | 0.23 | 0.44 | 46 % / 87 % | 1.00 | conical faces; the tail would have to thin with it | hole unchanged; the neck at the bite's root -40 % where the in-plane value is 0.89 | rejected |
| that taper only in the trailing outboard sector (tail and fold-side neck keep 2.0) | 0.24 | 0.48 | 46 % / 84 % | 1.00 | stepped faces in one sector; every part of the tongue that passes that sector thins | the neck's trailing part thins | not justified: it acts on the side the flow case found indifferent |
| lap radius 85 % | 0.22 | 0.56 | 52 % / 89 % | 1.00 | **free fold by the travel law falls from 84 to 59 deg** (to nothing at 70 %); the bite is bounded to a corner | shorter couple arm | rejected: it costs the fold |
| thickening held to 85 % of the chord | 0.28 | 0.53 | 42 % / 84 % | 1.00 | none | none | no effect on the suction side |
| rim cheek 1.2 instead of 0.8 mm (existing field) | 0.24 | 0.61 | 45 % / 86 % | 1.00 | none | none | small; thicker outboard section |

Over 90 placements searched together (lean -4 to 4 deg, shift -0.4 to 0.4 mm, cone -1 to 1 deg) the suction recess never
falls below 0.16 (base 0.27), and that least value lies on a corner of the searched box (lean -4, shift -0.4): inside the
box no placement closes the suction side; beyond it nothing was read.

**Ideas outside the proxy, decided by the fold itself.** A fixed part at a polar angle about the pin sees, during the
fold, every part of the outer blade that lay within the fold angle behind it. Hence: a smaller lap radius on the trailing
side only is excluded for a forward fold (the outer blade's full-thickness shoulder would sweep into the cheeks ahead of
it; the radius may only shrink toward the fold side); a fixed full-thickness trailing finger inside the lap circle is
swept by the stop tail and the fill lobes; a moving suction skin outside a smaller cheek radius is free only if the upper
cheek is removed along its whole path, which moves the recess to the leading inboard quadrant, the worst place for it.

**Recommendation: one bounded field, `slot_lean_deg`, at about -3 deg (trailing side toward the suction side).** The
brief's first guess was the opposite sense. The reason for this one: three layers cannot fit the trailing part in any
placement, so the layer is fitted where the section is thick (ahead of the pin, where the leading strip regains its
cheek: 84 to 92 %), and the trailing part becomes a plain two-layer lap: the pressure-side cheek is whole to the trailing
edge (68 to 100 % of that quadrant, through paths to none) and the tongue's face is the suction skin sooner, behind a
narrower strip. It is the only lever in the table that lowers both recesses and costs neither section thickness, nor
bearing length, nor tongue thickness. **What it gives up:** fixed cheek on the trailing suction side (42 to 32 % of the
trailing outboard quadrant, 43 to 34 % inboard): there the suction skin is the tongue's face, or a fill lobe inboard.
**Why 3 and not 4:** the table is monotone in the suction recess up to the bound (0.22, 0.20, 0.19 at 2, 3, 4 deg), but
the gain flattens while the trailing suction cheek keeps shrinking (35, 32, 29 %) and at 4 deg the pressure recess rises
again ahead of the pin. Three is a starting value inside a field bounded at 4; the flow cases of section 4 choose it. In the generator it is a rotation of the hinge frame about the span axis: every
part of the joint is drawn in that frame.

**One feasibility run** (private script, a patch of `frame()` for the duration of one build; not the field and not a
test). S95R's short joint with the frame leaned by -3 deg builds in the unchanged generator: both bodies are valid
solids, the fills and their arm build, the folded stop is drawn at 95.00 deg with a bite inside its bounds, a sweep in
5 deg steps is clear to 95 deg with no unresolved pose, and the deployed stop engages at the tail. Not done: the contact
at the folded stop was not located (the next pose solved is 100 deg), the whole blade, the pivot stack on its tilted
seats, play. So the generator follows a leaned frame at least this far; that is all it shows.

**Open risks.** This is a proxy with no flow case behind it, and its largest gain is on the side the one existing flow
case found indifferent; the suction side's own gain is a quarter, bought with less fixed cheek on that same side. The
earlier record located the loss behind the cheek band; this study narrows it to the suction-side transition by
elimination only. The 0.65 mm step stays. More of the trailing suction
surface becomes the tongue's face, which moves with the axial play (the earlier record's tolerance survey). The fold
plane, the folded stop and the packed pose change; the contact solutions do not carry over; the sign and size of the
load the lean puts on the deployed stop are read from the frame, not from a load case. The pin leans with the layer:
the seats are normal to the pin, so they tilt against the skin by a further 0.7 mm or so across the 14 mm seat (one edge
of a washer sinks, the other stands prouder), which works against section 1. In the generator the lean would sit in
`frame()`, which also feeds the edge distances, the travel law, the thickness zone, the fold outlines and the surface
report; this study's own leaned frame does not recompute the edge distances (its fit does not use them).

## 3. The two strength items carried

- **The tongue hole's contact peak** (at or over the exploratory line in every design, 1.002 for S95R). No recommended
  change touches the hole's diameter or the tongue's thickness; that was a rejection criterion above (P4, the thin
  tongues). T4C's spacer is stiffer than the present sleeve, which can only lower the peak; that is not shown. The cheap
  lever that exists and was never solved on this joint is `hole_relief_mm` (a tilted pin then bears on the bore, not on a
  rim). Not solved here.
- **Mesh convergence.** Not attempted: the contact solver is a shared resource and nothing here changes the geometry it
  solved. It stays the first item of the list below, and a leaned joint needs it anyway.

## 4. What the next implementation increment would build and verify

1. **Convergence on S95R as it is**: three local mesh levels at the tongue's hole and at the bite's root, one solver at a
   time, reporting besides the peak a value that can converge at a contact edge (the mean over a fixed patch); then the
   same joint with `hole_relief_mm` on.
2. **T4C on S95R's unchanged printed parts**: first the tools that read `hw["nut"]` are taught the far-side head; then
   `jc.py played S95R` with the pivot set to T4C (stack on its seats, driver
   access from both faces), the openings survey, and the earlier record's "S3 with this stack" flow case, so that it
   takes its place in that record's hardware table. The purchase of parts and any thread test are the owner's decision.
3. **`ClevisSpec.slot_lean_deg`**, test first, off by default and out of the identity at 0, bounded to 4 deg either way:
   the hinge frame turned about the span axis. Tests: identity and bounds; the frame's axes; the first-party short joint
   builds leaned and folds free to its stop with pad on facet; the whole blade builds.
4. **A key S95L** (S95R with the lean): `jc.py solids`, the fold end by bisection, the played pose set, `openings.py`
   against S95R, and three flow cases on the earlier mesh: S95L without hardware, and two devices on sealed S95R that put
   only the suction strip and only the trailing edge's end of the trailing outboard zone back on the envelope. The
   devices decide whether the suction transition is the loss; without them S95L's result cannot be read.
5. **Only if S95L is kept:** its own contact solution (the stops and the tongue's load path moved), the dynamics record,
   the packed pose. `seat_sink_mm` (P2) stays unbuilt until a contact solution of the shortened cheek bore exists.

## 5. What was checked, and limits

| What | How | Result |
|---|---|---|
| the stack rule, the lean's sense, the fade | `tests/prototype/test_joint_revision_study.py`: six hand values, a slot that does not follow a thinned tongue, the leaned frame on the first-party joint, the generator's profile restored | pass (run 2026-12-09) |
| the public record | the same file (the unit, the calibration row, the recommended row and what it gives up, the other sense), and `test_public_records_privacy.py` now covers this folder | pass (run 2026-12-09) |
| T4C | the same file: sources named, shims and screw ends in the thread at both plays, 1.9 and 2.05 mm on a 6.1 mm knuckle, S5C drawn as before (3.75 and 3.85), washer offsets, the contact model's text | pass (run 2026-12-09; it failed first without the entry) |
| the generator follows a leaned frame | one private run: S95R's short joint at -3 deg, built and swept in 5 deg steps | builds; clear to 95 deg; stop contact not located |
| repository tests | `python -m pytest tests/ -q` on this tree, before this row was filled in (2026-12-09) | 3043 passed, 9 skipped |
| independent review | a separate read-only reviewer | [`REVIEW.md`](REVIEW.md) |

- The slot table is geometry of nominal sections. The band is taken pointwise instead of the generator's three-station
  polygon; inboard of the split only the fixed cheeks are counted (the tab, the tail and the fill lobes are not drawn);
  face lands and the seats are ignored. It was not compared with `openings.py` on built solids.
- No variant was meshed or solved, and none was built except the one feasibility run of section 2 (a short joint, nominal,
  coarse sweep). "Follows by construction" is otherwise a statement about the generator's frame, not a test result.
- Hardware sizes are as their sources state them on 2026-12-09; the standards read are 1997 previews; one maker's column
  headings were taken from its table and a comparison article. Nothing was purchased, and no operator was contacted.
