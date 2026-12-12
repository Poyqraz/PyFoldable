# Deployed joint surface, load accounting and the functional specimen (2026-12-08)

Increment 21 of the printable folding prototype. It continues from C1 (`tip_fold_refinement_20261206`: the corrected distal
tip and a folded-position stop at 100 deg). The propeller's architecture, hinge, pivot hardware, hub and tip are C1's.

**Status in one paragraph.** The deployed joint's daylight is closed with printed material and the folded stop is moved to the angle the contact
solutions support. The design candidate is **S95R**: C1's architecture, hinge, hub and tip; each cheek kept wherever it
alone is thick enough (fixed); the tongue's layer filled where a cheek is missing and raised to the suction-side skin where
its path through the fold is free (turns with the outer blade); the folded stop at 95 deg instead of 100; a 1.0 mm root
radius where the stop's bite leaves the tongue's rim; and a lower screw head on the suction side. The through-openings fall
from 11.8 % to 2.4 % of the joint window (2.7 % with the 100 deg stop's longer bite). The repaired load accounting gives accepted contact solutions for the first time;
at their one local mesh level they put 100 deg just over the exploratory line at the bite's root and 95 deg under it, and
the tongue's hole at or over the line for every design (the candidate at 1.002). The joint is **not** aerodynamically continuous: a reduced flow model puts most of the remaining lift
loss behind the cheek band, most of it outboard of the pin where no local fill can act, and names the slot's own geometry
as the next design question.

Nothing here is a print, a measurement, a powered run or a strength qualification: `physical_qualification` is false in
every file. The only physical observation that exists is still CT4's, manually actuated; no measurement of B3, of C1 or of any key of this record,
motor demonstration, friction calibration or strength result follows from it.

**What is public and what is private.** Exact source-derived dimensions, anything that reconstructs them, and
dimensioned CAD are in the owner's private engineering package. This folder holds shares, ratios, angles, verdicts and
method. Section 9 and [`PRIVACY_AUDIT.md`](PRIVACY_AUDIT.md) say what was withdrawn from the earlier public records in
this increment and what that does not undo.

| Key | What it is |
|---|---|
| T2 | the corrected tip on B3's shoulder, no folded stop: baseline of the strength comparison |
| T95 | the same tip with the folded stop at 95 deg: comparison and fallback |
| C1 | the same tip with the folded stop at 100 deg: the primary geometric candidate (unchanged) |
| S1 | C1 with `cheek_fill_mm = 0.8`: each cheek kept wherever it alone is thick enough |
| S2 | S1 with `tongue_fill_mm = 0.8`: the tongue's layer filled where a cheek is missing over it |
| S3 | S2 with `tongue_fill_flush`: that fill raised to the suction-side skin wherever no cheek lies on its swept path |
| C1R, T95R | C1 and T95 with `fold_stop_root_mm = 1.0`: the bite's inboard end rounded by removal (strength comparison) |
| S3R | S3 with that root radius, stop at 100 deg: the alternative with more fold |
| **S95R** | S3's surfaces, the root radius, stop at 95 deg: **the design candidate of this increment** |

## 1. The owner's defect: what is open in the deployed joint, and why

### 1.1 What is what

The joint is a tongue (outer blade) turning in a slot between two cheeks (inner blade), inside a *wall circle* around
the pin. Four things in it carry load or set the fold, and none of them was changed for appearance:

- **Stop tail** (structural): a sector of the tongue's layer pointing inboard. It carries the deployed stop.
- **Bearing face of the deployed stop**: the tail's fold-side flank on the end wall of its pocket.
- **Clearance pocket**: the ring sector the tail sweeps through when the blade folds. It is empty when deployed and
  breaks out at the trailing edge.
- **Folded-stop pad and facet** (C1): a pad left on the bitten corner of the outer blade's shoulder, and a small facet on
  the inner blade's nose that it meets at the stop angle. Both are outside the wall circle, at the leading (fold-side) edge.

The **aerodynamic skins** are the two cheeks' outer faces over the slot, and the outer blade's own surface outboard of
the wall circle. A labelled plan drawing of C1 and S2 is in the private package (`fig_labels_mm.png`); it is not
published because a plan drawn to scale shows features of public size and gives the unit back.

The two supplied captures were mapped to their source: `08_mafsal_yakin_somun_tarafi.png` is the deployed joint seen
from the nut side (+w, the suction side) and `14_katli_mafsal_ust.png` is the folded joint from above, both from the
SolidWorks package of C1 (`tip_fold_refinement_20261206`, assembly at 0 and at 100 deg). The files of the same names in
B3's package are different images.

### 1.2 How it was measured

[`tools/openings.py`](tools/openings.py) builds the deployed short joint with its pivot hardware and, from the same
lofts, the *continuous envelope* (the blade with no joint). Rays along the pin axis on a 0.2 mm grid give, for each side,
how far below the skin the first printed material lies. A side is *open* where that is more than 0.1 mm. Each open ray
is classed by what is under it: a floor (a recess with printed material at some depth) or nothing at all (a through
path between the pressure and the suction side). The public record [`openings.json`](openings.json) gives every area as
a share of the joint window's plan area; lengths, depths, areas and the maps are private.

A smooth thickness ramp along the span is not evidence of a continuous skin: the ramp describes the envelope, and this
tool compares the printed bodies against that envelope.

### 1.3 The finding

<!-- OPENINGS_TABLE -->
Shares of the joint window's plan area (the wall circle with a margin, cut to the blade), nominal pose, with the pivot hardware left out of the count:

| Key | open from the suction side | open from the pressure side | through (nothing printed on the ray) | suction side: floor deeper than 1 mm |
|---|---|---|---|---|
| C1 | 19.6 % | 46.1 % | 11.8 % | 0.3 % |
| S1 | 17.8 % | 24.8 % | 2.7 % | 5.0 % |
| S2 | 14.7 % | 24.8 % | 2.7 % | 0.8 % |
| S3 | 13.3 % | 24.8 % | 2.7 % | 0.7 % |
| S95R | 13.0 % | 24.5 % | 2.4 % | 0.7 % |

"Open" counts every ray whose first printed material lies more than 0.1 mm below the continuous skin, so it includes shallow
flats (the knuckle's faces are planes where the envelope is curved) as well as real recesses. The through share is what the
owner's captures showed as daylight.
<!-- /OPENINGS_TABLE -->

The exposed opening is **not mainly the tail's pocket**. The inner blade keeps a cheek only inside one polygon, the
*cheek band*, where **both** cheeks are at least the minimum thickness. The section is pitched and cambered, so toward
the trailing edge the upper skin drops under the slot's roof: the upper cheek runs out, the band ends there, and the
generator then removed the lower cheek as well. Inboard of the split the tongue's layer holds only the tab and the tail,
so beside the band nothing is left on the ray: a through path. The same happens in a strip along the leading edge. The
pocket's own channel and the tail's flanks are small beside these two zones.

### 1.4 The local alternatives

- **S1, cheek fill (fixed material).** Each cheek is kept wherever it *alone* is at least 0.8 mm thick over (or under)
  the slot. The added material lies outside the slot's layer and inside the wall circle, so nothing sweeps through it.
  It is the blade's own section, so it adds no step on the outside. Neither stop, the tail, the pocket, the pin's seats
  nor the band is touched.
- **S2, tongue fill (moves with the outer blade).** Where a cheek is still missing, the tongue's own layer is filled
  inboard of the split inside the lap radius, where the layer is at least 0.8 mm thick inside the section. It is an
  integral part of the outer blade (2 mm tongue layer, joined to the tab or, for a detached piece, by a radial arm in the
  same layer); it turns inside the slot and leaves the deployed outline when the blade folds. It depends on no zero
  clearance and no loose part. It adds mass inboard of the pin (section 4).

- **S3, the same fill raised to the skin.** S2 leaves the fill at the tongue's own height, so from the suction side it
  still lies in a recess as deep as the clearance plus the missing cheek. S3 raises it from the tongue's far face to the
  skin, and lets it take the pocket's ring beside the stop tail's free flank, but only where the generator finds no cheek
  anywhere on the fill's swept path through the whole fold plus a margin (`sweep_free_regions`: a polar map of the
  cheeks, widened by a gap, swept back along the fold). The bearing flank of the tail and the pocket's end wall are not
  touched. Where a cheek does lie on the path the fill stays at S2's height: a taller one would jam, and that is a
  failed candidate by this record's own rule.

S1 is the first kind of alternative the brief names (a local fill of material shown to lie outside the swept volume);
S2 and S3 are the second kind (a short integral overlapping part of the moving blade, printable, attached, with no zero
clearance and no loose insert).

All three are fields of the generator (`ClevisSpec.cheek_fill_mm`, `tongue_fill_mm`, `tongue_fill_flush`), off by default: every issued joint keeps
its identity. Their outline is read on the blade's sections every 2 mm of span and joined by straight lines, like the
band's (planar walls). A first version cut them with prisms over the loft's own section; the short joint built, the
whole inner blade did not (the prism's wall followed the nose's skin and the kernel returned an invalid solid). Within a
millimetre of a blade edge a fill runs out with the section itself.

What none of them closes:

- **The trailing-edge strip on the tail's side.** The fill ends where the tongue's layer would be thinner than the fill value.
  Behind it, to the trailing edge, the suction side shows the inner face of the pressure-side cheek: a step down of about half
  the local thickness (read on a ray profile of the SolidWorks bodies). S3 does not touch it. This is the largest thing left in
  the tail's zone, and it is why the zone is called closed against daylight but **not flush**.
- **The slit along the cheek's aft edge**: the clearance between the fixed cheek and the fill, open into the slot.
- **Strips beside the band** where the fill would pass under a cheek on its way through the fold: there it stays at the tongue's
  height, a recess as deep as the clearance plus the missing cheek.
- **Everything outboard of the pin.** No lever acts there: the leading-edge strip on the suction side, and behind the band a
  wedge on the pressure side where the lower cheek would be thinner than the fill value. Together with the suction-side
  recesses behind the band they are 8.5 % of the window (3.2 % suction, 5.3 % pressure); the tail's side has 3.7 % left, all
  on the suction side.
- **The trailing edge itself is a little short over the joint** (1.0 % of the window as through rays within a few per cent of
  the chord from the edge): the section there is thinner than any layer that could be kept.
- **The bite corner** at the leading edge is open by design (the folded stop's clearance), and the pin's hole is closed by the
  pivot hardware, which stands proud of both faces (section 2.1).

Two thinner settings were surveyed as what-ifs and not adopted: a cheek threshold of 0.4 mm builds and fills most of the
pressure-side wedge down to that thickness, but its flow case is not distinguishable from S3 (section 2); a tongue fill of 0.6
mm takes about half a per cent of the window more on the suction side, and at 0.5 mm the solid no longer tessellates.
Section 2 shows what these leftovers cost and why local fills cannot remove them.

### 1.5 Tolerance positions

<!-- TOLERANCE -->
The survey was repeated for S95R with the outer blade moved rigidly to the ends of its play: 0.24 mm either way along the pin (the
stack's axial play taken up to one side) and 0.19 mm in four in-plane directions (the sleeve's float). These are offsets of the
nominal body, not poses solved under load.

- *In-plane float.* The through share stays within 2.4 % to 2.6 % of the window and the open shares within
  12.9 % to 15.6 % (suction) and 24.5 % to 24.7 % (pressure): the float opens no new path.
- *Axial play.* The through share does not change (2.4 %). On the side the blade moves away from, the open share rises to
  37.2 % (suction) or 33.8 % (pressure): wherever the outer blade's own layer forms the surface (the tongue's
  faces, the fills), it then lies a quarter of a millimetre low, which is beyond the 0.1 mm threshold. That is a step of the
  size of the play over those faces, not a hole; C1 does the same (39.1 % and 55.1 %). Surface made by the outer blade moves with the play;
  a fixed cheek does not.
<!-- /TOLERANCE -->

### 1.6 Folding with play

`jc.py played S95R` (the earlier record's played-motion tool on this record's denser angle list; public form
[`candidates/`](candidates)). The full blades with the pivot stack are folded in 81 poses of the outer blade: the nominal
one, and combinations of the stack's axial play taken up either way, rocking about two axes to the cheeks, and the
sleeve's in-plane float in eight directions. The angle list is dense where it matters: 1, 2, 3, 5, 7.5, 10, 12.5 deg (the
tail leaving its pocket), then every 5 deg, then quarter degrees up to and past the stop: 2989 states in all.

- **Every one of the 81 poses is clear from 1.0 to 94.5 deg.** No state is unresolved.
- At 0 and 0.25 deg the only contact is the deployed stop seating, as intended.
- At 94.75 deg, a quarter of a degree before the nominal stop, 19 poses already touch (classed as sliding or
  contact-constrained); at 95.0 deg 42 poses are clear, 24 slide and 15 bind. This is the play bringing the stop forward:
  in a displaced pose the pad meets its facet early and obliquely. Nothing else closes the fold first.
- So the fills, the raised fill and the rounded root add no obstruction anywhere in the fold, in any sampled pose. S3 (the
  same surfaces with the stop at 100 deg) had reached 41 of its 81 poses with the same picture, five degrees later, when a
  machine restart cut its run off; that partial run is not counted.
- The tool also re-checks the pivot stack on its seats and tool access from both sides, deployed and folded: unchanged.
  It was run with the issued stack; the low head adopted in section 2.1 is smaller in every direction.

These are rigid displacements of nominal bodies sampled at discrete angles, not a contact solution and not a printed part.

## 2. Local flow

[`tools/flow_case.py`](tools/flow_case.py), case template [`tools/flow_template/`](tools/flow_template), record
[`flow.json`](flow.json). **No aerodynamic winner is confirmed, and no efficiency figure follows from this.**

**What was solved.** An installed solver was available (OpenFOAM 12), so the brief's three were compared as a short
three-dimensional slab of the joint region: the actual C1, a virtual continuous skin (REF, the blade with no joint and no
hardware), and the revisions. The flow point is the candidate's own stored load point, taken from the base candidate's
blade-element row at the hinge radius; no two-dimensional polar was reused for the joint and the rotor was not converted
as a whole. Steady RANS (k-omega SST, wall functions, no prism layers), uniform inflow, slip planes at the two span
ends, two mesh levels for the main cases (M1, M2) and M1 only for the attribution cases. Coefficients are slab averages
over the joint window.

**What the numbers can carry.** The 0.25 to 0.3 mm clearances are about one cell wide on both meshes: they are neither
resolved nor cleanly sealed. There is no rotation, no transition model, and the jointed cases do not settle (means and
ranges of an averaging window are reported). The absolute lift moves by a tenth between the two meshes for every
geometry; the *differences* below hold on both. A pair is called distinguishable only beyond the iteration scatter plus
a repeatability floor (the same key exported twice). Read every figure as the direction of this reduced model, not as a
rotor result.

| M1, advance point | slab cd | slab cl | cd excess over REF | cl deficit to REF |
|---|---|---|---|---|
| REF (continuous skin) | 0.0354 | 0.482 | | |
| REF with the pivot hardware on it | 0.0538 | 0.361 | +52 % | -25 % |
| C1 | 0.0884 | 0.203 | +149 % | -58 % |
| S1 | 0.0557 | 0.229 | +57 % | -52 % |
| S2 | 0.0544 | 0.268 | +53 % | -44 % |
| S3 | 0.0548 | 0.272 | +55 % | -44 % |
| C1 without hardware | 0.0805 | 0.229 | +127 % | -52 % |
| S1 without hardware | 0.0458 | 0.273 | +29 % | -43 % |
| S3 without hardware | 0.0440 | 0.304 | +24 % | -37 % |
| S3 sealed (numerical device) | 0.0431 | 0.311 | +22 % | -36 % |

On M2 the main pairs repeat: C1 against REF +161 % drag and -68 % lift, S3 against REF +64 % and -56 %, S3 against C1
the same drag gain as on M1.

**What it says about the fills, in this model.**

1. *The fixed cheek fill (S1) is where the drag goes.* C1's excess drag sits on the pressure-side openings (the
   through paths); S1 removes it. S1 against C1 is distinguishable in drag on its own, and the two later steps change the
   drag by nothing distinguishable.
2. *The fill on the outer blade (S2, S3) buys a small amount of lift and no drag.* S3 against S1 is distinguishable in
   lift, with and without hardware (about a twelfth to a sixteenth of REF's lift); it sits inboard of the pin, where the
   fill is. S2 against S1 has the same sign and size but is inside S2's own oscillation.
3. *Raising the fill to the skin (S3 against S2) is not distinguishable* in lift or drag on either mesh. The flow model
   does not show that step to be worth anything. It is kept as the candidate on geometric grounds only (section 1.3: it
   takes the last deep recess out of the tail's zone), and that is said in the decision.
4. *The pivot hardware is about half of what is left in drag.* On the continuous skin alone it costs half of REF's drag
   and a quarter of its lift; on S3 it adds a quarter of REF's drag.
5. *Most of the lift deficit is not closed by any of the three.* With every clearance sealed and every undercut
   removed (a numerical device, not a joint that can be built) S3 gains nothing distinguishable: the remaining loss is
   the *shape* of the recesses that are left, not leakage through the slits.

**Where the remaining loss comes from.** Five further numerical devices on the sealed surface put one zone at a time
back onto the continuous envelope (not buildable; they only locate the loss). The zones are bounded by the cheek band's
two edge lines.

| Sealed S3 with this zone put back on the envelope | slab cl | share of the lift gap to REF | share of the drag gap |
|---|---|---|---|
| nothing (sealed S3) | 0.311 | | |
| ahead of the band (the leading-edge strip, the bite corner) | 0.336 | 15 % | 65 % |
| aft of the band, whole joint span | 0.452 | 83 % | 34 % |
| aft of the band: only its through-openings closed | 0.323 | 7 % | none |
| aft of the band, outboard of the pin only | 0.399 | 51 % | 28 % |
| aft of the band, inboard of the pin only (the tail's side) | 0.354 | 25 % | none |

The two main zones add up to the whole gap (97 % of the lift, 99 % of the drag), and the two halves of the aft zone to
93 % of the aft recovery. So, in this model:

- **The aft zone is what costs the lift**, not the leading-edge strip and not the holes that are left. At this flow point
  the section's lift is camber lift, and behind the band the joint is thinner than the blade on both sides: recesses of
  up to about a millimetre on the suction side, and on the pressure side, outboard of the pin, a wedge where the lower
  cheek would be thinner than the fill value and is therefore absent.
- **About three fifths of that sits outboard of the pin, where none of the three levers acts.** Material that turns with
  the outer blade cannot be raised there (its path through the fold runs under the cheek band), and a fixed cheek has no
  room. A buildable what-if with the cheek threshold at 0.4 mm instead of 0.8 (it fills most of the pressure-side wedge
  down to that thickness) was solved without hardware: against S3 it is **not distinguishable** in lift or drag, with a
  local gain on the outermost strips only. It was not adopted.
- **About three tenths sits on the tail's side**, where S2 and S3 act. They recover part of it (item 2); what is left
  there is the step at the aft end of the fill (section 1.4) and the strips the fill cannot be raised in.
- The cause is the slot's own geometry, read on the envelope in the hinge frame: the tongue's layer is a flat plate normal
  to the pin and tangent to the section's mean line at the pin. The section is cambered, so toward the trailing edge (and
  toward the leading edge) it droops to the pressure side of that plate, and it thins. Aft of the band the upper skin
  falls through the tongue's upper face and then through the plate's mid-plane: no upper cheek fits, and further aft not
  even the tongue's full layer. Inboard the lower cheek still has room; outboard the blade is thinner and it has not.
  A three-layer stack (cheek, clearance, tongue, clearance, cheek) cannot follow that with local fills. What could is a
  change of the slot itself (its layer set toward the pressure side, or a thinner tongue aft), which changes every part
  of the joint. It is named in the decision as the next design question; it was not attempted here.

### 2.1 The pivot hardware: how low it can sit

The owner's direction (2026-12-09): the less the fasteners show the better, and the deeper they sit in the blade the better.
The flow cases agree with it: the stack is about half of what is left of the joint's drag.

**As issued (S5C).** On each face a washer (12 x 1.0) lies on the sleeve's end, and over it a button head (9.5 x 2.75) on one
side and a thin nut (2.7 high) on the other: 3.75 to 3.85 mm per side on a knuckle 6.1 mm thick.

**Why it cannot simply be counterbored.** The sleeve is the pin: it bears in each cheek's bore over the cheek's whole 1.8 mm,
and the washers lie on the sleeve's ends. Sinking a washer by some depth shortens that bearing by the same depth in a cheek
that the contact solutions already put at about half of the exploratory line, and the stack is taller than the cheek is
thick. A flush pivot needs a different pivot (a pin held between blind bores or under flush caps, or a smaller thread in a
thicker knuckle), with its own retention question. That is a new joint, not attempted here.

**What catalogue parts allow on the same printed parts.** An ultra low head socket screw (head 9.0 x 1.5 mm, hex 3; NBK
SSH-M5, read on the maker's page on 2026-12-09) in place of the button head, with the **head on the suction side** and the nut
on the pressure side. The washers, the sleeve and the seats are unchanged, so the printed parts and every motion and
access check hold (a lower head clears more). No lower nut-side part was found in a catalogue: an internally threaded
sleeve of this size is not a standard part. Nothing was purchased or measured.

| S3 with this stack (M1) | slab cd | slab cl | share of the issued stack's cost removed (drag / lift) |
|---|---|---|---|
| the issued stack | 0.0548 | 0.272 | |
| low head on the suction side | 0.0494 | 0.302 | 50 % / 95 % |
| low head plus a printed fairing ring around each washer (a device) | 0.0508 | 0.267 | not distinguishable from the issued stack |
| washers only (a device: the limit of a flush-headed stack on these seats) | 0.0467 | 0.299 | 75 % / 85 % |
| no stack, bore plugged | 0.0440 | 0.304 | all |

In this model the low head on the suction side takes half of the stack's drag and nearly all of its lift cost; the fairing
ring does not help (and its run does not settle), so no such feature was added to the generator. The low head is adopted
in the operator's parts list for the new specimen; the kit's printed parts are the same either way.

**Handoff.** `flow.json` lists what a defensible comparison still needs: the clearances resolved or deliberately sealed
(an order of magnitude more cells than here), wall-resolved layers with a transition model, a time-accurate run, a
rotating sector, and a measurement. The cases, meshes and fields are in the private package; the template and the tool
reproduce them from the solids. Not run: a transition or laminar sensitivity, the static point, prism layers.

## 3. Load transfer and the contact solutions

Record [`fe.json`](fe.json) (ratios and verdicts; places and source-dimensioned values are private).

**Why the earlier solutions were rejected, and the repair.** The equilibrium check was right. The coupling that hands the
blade's load to the stub was a linear one (RBE3): it keeps the lever arms of the undeformed model while the coupled end
turns by about four degrees under load, and so delivers a small spurious couple. Recomputed from the solver's own result
files, that couple reproduces the stored moment error of all seven earlier runs to a few thousandths of a newton
millimetre. The repair is the tool's beam-spider coupling, which follows the rotation: the balance error falls to less
than a thousandth of its limit. **No tolerance was widened.** The small cases that can be calculated by hand are tests
(`tests/prototype/test_rotor_fe_coupling.py`: a force and its moment about two points, a free moment, a rotated frame, the
coupling's own forces on four nodes, and a rotated patch whose undeformed arms give exactly the error the check rejects).

With the spider the load step that brings the out-of-plane load on did not converge. Read on the unconverged result sets
(private; the public record holds only the solver's exit lines): the temporary path hold sat on the load node, the stub's
end swung until the tongue touched a cheek's rim at one point, and the contact chattered. The hold now
sits at the coupled patch's centroid (`hold_at_patch`); it is released in the next step and carries nothing at the end. It is
path control only: no stabilisation, no bonded substitute. That the hold carries nothing at the end is true by
construction (its constraint is deleted); the check that can fail is the weak supports' share, 0.16 % of the force and
about 1.2 % of the moment scale against a limit of 2 %. The spider is also a change of the model at the load end, not only
of the accounting: it makes the coupled patch of the stub stiff.

**Accepted solutions** (converged in all four load steps, the three load checks pass, free bodies of tongue and pin closed):
B3 at two mesh levels, and T2, T95, C1, T95R, C1R and the candidate S95R at a local level on the folded stop's bite. Utilisation with the safety
factor of 2 against the exploratory tensile values, bite-local level:

| Key | in-plane, at the bite's root | across the layers, at the bite's root | across the layers, at the tongue's hole |
|---|---|---|---|
| T2 (no bite; same fixed region) | 0.35 | 0.25 | 1.017 (over) |
| T95 | 1.03 | 0.73 | 0.94 |
| C1 (100 deg) | 1.31 | 1.09 | 0.98 |
| T95R (95 deg, root radius) | 0.87 | 0.46 | 0.99 |
| C1R (100 deg, root radius) | 1.03 | 0.53 | 0.99 |
| **S95R** (the design candidate: T95R with the surface fills) | 0.89 | 0.54 | 1.002 (over) |

**What governs, and the correction.** The folded stop's bite does not only cut the shoulder's corner: its plane also cuts
the tongue's layer between the lap and the wall radius, and leaves the tongue's rim at a sharp inside corner through the
whole layer. That root carries the pull through the tongue's neck and the tongue's bending under the flap-wise couple, and
it becomes the tongue's governing tension: two and a half to nearly four times the baseline at the same place, highest for
the longer bite of 100 deg. The earlier record's sentence that both ends of the cut are outside corners was wrong at this end.
`ClevisSpec.fold_stop_root_mm` rounds the root by removal only (a cylinder along the pin through the corner; outer blade
only; the inner blade, the pad, its facet and the clearance at the stop are untouched; off by default, so every issued
joint keeps its identity).

- With a 1.0 mm root the **95 deg** stop is under the line on both criteria at the root, with and without the surface
  fills, **at the single local level that was solved**. The rooted 95 deg keys have no second level; the other keys' root
  values rose by 10 to 26 % from the far-field mesh to this one, and a further rise of that size would put 95 deg at or
  over the line as well. The ranking of 95 against 100 deg is the same at every level that exists; the margin is not shown. The candidate is solved at its own speed's load, about 4.5 % above T95R's (the fills add mass to the outer blade);
  across the layers the root rises from 0.46 to 0.54. No new region enters the governing set (the largest
  values on the fills' new surfaces are 0.19 on the tongue's lobes and 0.36 at the cheek fill, at the far-field mesh size).
- The **100 deg** stop is not: 3 % over in-plane, and that value still rose by a tenth from the far-field mesh to the local
  one. C1 as issued is 31 % over. No region was taken out of the governing set to say this.
- The **tongue's hole** is at or over the line for every key at this level (0.94 to 1.02): the baseline T2 is over it
  (1.017) and so is the design candidate (1.002; its governing value is not under the line). It is a contact peak that grew
  by 16 % between B3's two levels, to 1.17 on B3's refined one. No design here has a shown margin there.

**Not established.** Mesh convergence anywhere: there is one local level at the bite, and the root's peak rose between the
two levels that exist. The allowables are exploratory values with a safety factor, not measured strengths of a printed
part. This is an accepted set of solutions with a governing peak at or over the line, which is an unresolved strength
condition for 100 deg and a thin one for 95 deg.

## 4. The two fold ends under the same cases

[`tools/dyn.py`](tools/dyn.py), record [`dynamics.json`](dynamics.json). Two parts, kept apart.

**Arrival.** The cycle model of `fold_dynamics_20261205` (rigid outer blade, prescribed speed histories, assumed
friction, capture at both stops) is run for each key with the same histories, friction states and orientation. Mass,
centre and inertia come from each key's exported solid; the fold end is each key's own.

<!-- DYN_ARRIVAL -->
| Stop | time of the speed change | T95: speed rad/s, energy mJ | C1: speed rad/s, energy mJ | S95R: speed rad/s, energy mJ |
|---|---|---|---|---|
| deployed stop, run-up in | 0.3 s | 105; 103 | 111 to 114; 115 to 121 | 103; 101 |
| deployed stop, run-up in | 1 s | 57.4; 30.9 | 61.2 to 62.6; 35 to 36.7 | 56.5; 30.5 |
| deployed stop, run-up in | 3 s | 34 to 37.4; 10.8 to 13.1 | 36.9 to 39.7; 12.7 to 14.8 | 33.5 to 36.9; 10.7 to 13 |
| deployed stop, run-up in | 10 s | 19.8 to 23; 3.67 to 4.98 | 21.4 to 24.5; 4.28 to 5.63 | 19.5 to 22.7; 3.65 to 4.95 |
| folded stop, run-down in | 0.3 s | 28.5 to 38.8; 7.65 to 14.1 | 28.3 to 38.8; 7.48 to 14.1 | 28.5 to 38.1; 7.76 to 13.9 |
| folded stop, run-down in | 1 s | 14.3 to 21.2; 1.92 to 4.23 | 13.8 to 21.3; 1.78 to 4.23 | 14.1 to 20.8; 1.9 to 4.14 |
| folded stop, run-down in | 3 s | 11.2 to 12; 1.18 to 1.35 | 11.2 to 12; 1.17 to 1.35 | 11 to 11.7; 1.17 to 1.32 |
| folded stop, run-down in | 10 s | 3.31 to 4.61; 0.103 to 0.2 | 2.95 to 4.43; 0.0816 to 0.183 | 3.08 to 4.69; 0.0909 to 0.21 |

Ranges are over the friction states and orientations of the earlier record. The histories are prescribed, not a motor's.
At the deployed stop the 100 deg blade arrives with about a tenth to a sixth more energy than the 95 deg one (it has more
way to run up); at the folded stop the two arrive alike. The fills change the outer blade's mass by about five per cent
and its inertia about the pin by about one and a half, and the arrival by less than the spread over the friction states.
What moves the arrival by an order of magnitude is the **time of the speed change**: a run-up over ten seconds instead of
a third of a second cuts the energy at the deployed stop by a factor of twenty or more, and the same holds for the run-down at
the folded stop. A gentler acceleration history is therefore named as a **candidate control requirement**; it is not a
qualified limit, because the friction and the contact are assumed.
<!-- /DYN_ARRIVAL -->

**The stop itself.** A rigid capture gives an impulse and no force, and an energy alone gives no force either. The tool
adds a labelled sensitivity model: the blade's inertia about the pin against a linear spring at the stop's lever, with
the torque of that instant held constant. Three stiffness levels are run (the contact patch alone; the patch in series
with the stop tail as a short cantilever; a tenth of that). They are a spread, not a proven bracket; no stopping distance
is chosen; nothing is fitted to a measurement. The public record lists, for each stop and level, the cases whose bearing
stress on the patch passes the contact records' exploratory value; torques, forces, levers and the stress ratios are
private (beside the public modulus and inertia they give the stop's lever back).

<!-- DYN_STOP -->
| Stop, stiffness level | T95: cases over the exploratory value | C1: cases over the exploratory value | S95R: cases over the exploratory value |
|---|---|---|---|
| open, patch | 12 of 18 | 14 of 18 | 12 of 18 |
| open, member | 9 of 18 | 9 of 18 | 9 of 18 |
| open, soft | 0 of 18 | 0 of 18 | 0 of 18 |
| folded, patch | 4 of 15 | 4 of 15 | 4 of 15 |
| folded, member | 0 of 15 | 0 of 15 | 0 of 15 |
| folded, soft | 0 of 15 | 0 of 15 | 0 of 15 |

With the contact patch alone (the stiffest level) most of the fast cases exceed the exploratory bearing value at the deployed
stop and a few at the folded stop; with the softest level none does. The spread between the levels is larger than any
difference between the keys, so this model cannot rank 95 against 100 deg, and it does not clear either stop: the stiffness
that decides it is not known. It can only say that the slow histories pass at every level and the fastest do not at the
stiff ones.
<!-- /DYN_STOP -->

No spring, latch or damper is designed here, and B3's spring windows are not carried over to C1 or to any key of this record.

## 5. The functional short specimen

The earlier specimen printed the clevis on its fold-side flat, which cut the inner blade's nose away: the facet the pad
lands on was not on the assembled part, and a loose gauge stood in for it. `clevis.specimen(..., tongue_flat="far_side",
clevis_flat="far_side")` now puts **both** parts on their own far-side (trailing-edge) flat, so the pad is on the tongue
part and its facet on the clevis part, and there is no gauge. A test builds this layout on the first-party reference
joint and finds it free before the stop and in contact just past it
(`test_a_far_side_flat_on_both_parts_keeps_the_pad_and_its_facet_and_the_specimen_folds_to_the_stop`); it does not locate
the contact on the pad, and it is not run on S95R. That S95R's own specimen parts meet pad on facet is shown by the
specimen build's own sweep and by the SolidWorks section below. Layouts that would cut the pin's seat or a hole are
refused; that the stop faces survive is a property of a forward fold with the far-side flat, not a separate check.

**What it keeps of the rotor's solids.** The joint is the rotor's own joint between two short stubs of the two blades: the
cheeks with their fill, the slot, the tongue with the tab, the stop tail, the fill lobes and the raised part, the tail's
pocket and its end wall (the deployed stop), the bite with its rounded root, the pad and the facet (the folded stop), the
exterior seams on both faces, the pin's bores and seats. What it does not keep: the blades beyond the stubs, the far-side
edge strip of each part (the flat it stands on), and a clamp block in place of the root. The specimen is S95R's:
designed stop 95.00 deg, first contact of the nominal solids at the pad.

**Assembly sequence** (also in the operator's note): the tongue enters the slot deployed, with the stop tail into its
pocket; the sleeve through the three bores; washer and low-head screw from the suction side, washer and nut on the
pressure side; the nut is tightened until the washers lie on the sleeve's ends (the sleeve is longer than the knuckle, so
the printed faces are not clamped).

**Reference slicing** (record [`slicer_summary_S95R.json`](slicer_summary_S95R.json); saved projects and G-code in the
private package; the same slicer, profile and rule sets as C1's projects; nothing printed). Both parts were sliced on
their far-side flat, layers along the chord, without a slicer warning.

- *Printed as drawn:* the pad (walls only), the rounded root (two round faces, no narrow beads), the fill lobes with their
  arm, the raised part of the fill (no support under it), the sliding faces (over 99 % on their own layers, a little less
  at the stop pocket on the suction side).
- *The facet is terraces.* It lies at a shallow angle to the bed, so it is printed as four layer steps. One step is 0.43
  deg of fold angle at the stop; the printed surface spreads over about -0.2 to +0.2 deg. That is the angular accuracy a
  measured fold end can be read to on this specimen, before any play. The pad is a near-vertical wall and adds a tenth of
  that.
- *Kept thicker than drawn:* the cheek fill's thin edge is printed as a single line of at least three quarters of an
  extrusion width where the drawing is thinner.
- *Dropped by the slicer, with no gap fill:* the film over the pocket's corner on the clevis (the feather edge SolidWorks
  found, in C1 as well) and a feather edge at the tongue's leading edge on the pressure side. Both are a few square
  millimetres; the operator's form asks to look at them.
- *Supports:* a tree support stands between the slot's faces in the clevis and must come out of the slot; on the tongue a
  support column runs beside (not under) the pressure-side sliding face. The three bores are printed round with their
  crowns over air and no support inside.
- *Not done:* the saved projects were not reopened and re-sliced; the pin is not part of the slicing.

**SolidWorks, the specimen's own parts** (private pictures and assembly; nothing dimensioned is published). The two
specimen solids and the rotor's pivot stack were assembled deployed and at the stop: no interference deployed, none at
95.00 deg, none a tenth of a degree and one degree before it. Just past the stop exactly one piece of overlap appears
between the clevis and the tongue part and grows steadily with the angle (the same volume as on the whole rotor at the
same overshoot). A section at the contact's height shows the pad's face and the facet on one line with no visible gap.
The contact lies in the pressure-side cheek's layer, where pad and nose are both full bodies. So on the assembled
specimen parts themselves the fold ends pad on facet. Not included: axial play or tilt on the specimen, and the STL
files themselves (their solids were used; the STLs' volumes agree with them to the tessellation's deficit).

**Kit identity.** This is a new, separately identified specimen (its identities are in the private `specimen.json`; the
operator writes them on the form). CT4's, B3's and C1's kits keep their identities and are not replaced. No CT4 force step
and no earlier speed is carried over. Operator note: [`specimen/OPERATOR_NOTU.md`](specimen/OPERATOR_NOTU.md); blank form:
[`specimen/GOZLEM_FORMU.md`](specimen/GOZLEM_FORMU.md). Nothing was sent to the operator and no print was started.

## 6. Motion, the three angles, the tip and the packed size

**Nominal.** On the full blades and on the short joint S95R folds freely to 95.00 deg (`jc.py solids S95R`). The fold end
located by bisection on the solids ([`fold_end_S95R.json`](fold_end_S95R.json)) is the designed stop: last clear 95.0000,
first contact 95.0001 deg, at the pad; the next, incidental contact comes about a degree later; at the stop the nearest
other surfaces are apart by the designed clearance. The same reading for T95, S3 and S3R is in their records. The sweep
starts at the deployed stop, so the interval below 15 deg, where the tail leaves its pocket, and the approach to the folded
stop are both inside it.

**SolidWorks** (records in [`assembly/`](assembly), [`reimport_S95R.json`](reimport_S95R.json); S2 and S3 in full, S95R in
short form). The rotor rebuilt from the generator's STEP files has no interference in seven configurations and folds
clear to 95.0 deg; a probe just past the stop finds one contact piece, on the pad. The re-exported STEP reopens as single
solids whose volumes are within two thousandths of the generator's (the hub's lower half carries a known offset of that
size; the blades agree to a few parts in a hundred thousand), and re-imported they differ from the generator's bodies by
about a millionth. The bite's root is a clean round of the drawn radius; it meets the bite's faces keyhole-style, not as a
tangent fillet. For S2 and S3 the in-plane float check (four directions, twelve angles) is identical to C1's; it was not
repeated in SolidWorks for S95R, whose played run covers it.

**Three angles, kept apart.**

| Definition | Value for S95R | What it is |
|---|---|---|
| nominal | 95.00 deg | the designed stop, read on the nominal solids (pad on facet); C1 and S3R: 100.00 deg |
| earliest in the tolerance cases | between 94.5 and 94.75 deg (19 of 81 poses touch at 94.75; all are clear at 94.5) | the first contact found over the sampled play poses; a CAD reading |
| physically measured | none | no part exists |

The earlier record's "13.30 deg more fold" compares two **nominal** definitions (B3's first contact against C1's
designed stop); it is not a measured gain and not the gain at the worst tolerance position.

**Tip.** The tip taper is reconstructed from the supplied station data with a manufacturing end chord. It is not a
measured manufacturer surface. The end chord alone is not what the nozzle limits: record
[`tip_coverage.json`](tip_coverage.json) reads the toolpaths already sliced for C1 (no new slicing) and finds that the
number of lines follows the drawn *thickness* against the extrusion width, not the chord (upright, the chord is built in
full by layers; flat, more than three extrusion widths lie side by side along it).

The earlier record's "27.6 % of the end-layer slots have one line or none" is confirmed and classed: half of those slots
are expected closing layers (a layer's own outline ends there, or the section is thinner than one extrusion width), the
other half are a thin trailing-edge band between one and two widths that one line of variable width fills. None of them
is a slot of one width or more left under-filled. A different, smaller finding is new: in 7.7 % of the end-region slots
(1.4 % of the whole sample) two outer lines run on with an uncovered core, on the leading-edge side just before a
layer's own end, the widest core a little over one extrusion width. Three lines first appear where the drawn thickness
reaches about nine tenths of the print rule's floor, and most of the last stretch is thinner than that floor. This is a
reading of toolpaths: nothing was printed and no bead was measured.

**Packed size.** Two different comparisons were mixed in the earlier text. (a) B3 at its own fold end against C1 at 100
deg compares two designs at two angles, and the two also differ by the tip. (b) C1's own bodies at 87 and at 100 deg
compare one design at two angles. Only (b) says what the extra fold does to the packed rotor, and its answer is that the
packed length does not change (the inner blades set it). The sizes themselves are private (section 9).

## 7. Decision

| | T2 (baseline) | T95 | C1 (100 deg) | **S95R (design candidate)** | S3R (alternative) |
|---|---|---|---|---|---|
| folded stop, nominal | none (the joint's own fold end, 13.30 deg short of 100) | 95.00 | 100.00 | 95.00 | 100.00 |
| bite's root rounded | no bite | no | no | 1.0 mm | 1.0 mm |
| surface | as C1 | as C1 | through 11.8 % of the window | through 2.4 % | through 2.7 % |
| in-plane utilisation at the bite's root (safety factor 2) | 0.35 | 1.03 | 1.31 | 0.89 | 1.03 without the fills (C1R) |
| across the layers at the tongue's hole | 1.02 (over) | 0.94 | 0.98 | 1.002 (over) | 0.99 without the fills (C1R) |
| fold with play, whole pose set | earlier record | not run | earlier record | 81 of 81 poses clear from 1.0 to 94.5 deg, none unresolved; first contact with play at 94.75 | cut off by a machine restart at 41 of 81 poses, none unresolved (run as S3) |
| packed length against 95 / 100 | | same | same | same | same |

**Surface alternatives** (flow figures are differences of a reduced model, section 2):

| | C1 | S1 | S2 | S3 |
|---|---|---|---|---|
| what is added | | fixed cheek fill | + fill on the outer blade's tongue layer | + that fill raised to the skin |
| through-openings, share of the window | 11.8 % | 2.7 % | 2.7 % | 2.7 % |
| open from the suction side | 19.6 % | 17.8 % | 14.7 % | 13.3 % |
| slab drag excess over the continuous skin | +149 % | +57 % | +53 % | +55 % |
| slab lift deficit | -58 % | -52 % | -44 % | -44 % |
| folds freely with play | yes (earlier record) | fixed material outside the swept volume | CAD test and SolidWorks float check | CAD test, SolidWorks float check; whole pose set on S95R |
| verdict | baseline, kept unchanged | takes the opening drag | small lift gain | not distinguishable from S2 in flow; kept because it removes the deepest recess of the tail's zone |

**Decision.**

1. **Surface: S3's three levers are kept** (in S95R). They close the daylight with integral printed material, add no
   protrusion, no loose part and no zero clearance, and fold freely in every check made. They do **not** make the joint
   flush: a step of about half the local thickness is left at the trailing edge on the tail's side, and nothing acts
   outboard of the pin. C1 is not retained as the surface, because none of the brief's reasons for keeping the baseline
   occurred (no larger protrusion, no weak section in the contact solution, no obstruction).
2. **Stop angle: 95 deg with the root radius, not 100.** The owner's primary geometric candidate was 100 deg and the
   fallback 95. The accepted contact solutions put the tongue's governing tension at the bite's root: 31 % over the
   exploratory line for C1, still 3 % over with the root radius, and under it at 95 deg (0.89 with the fills), each at one
   local mesh level and not converged. The packed
   length does not depend on the last five degrees. 100 deg would spend strength margin for no packed size. S3R is kept
   as a described alternative should the owner value the extra fold; it would need its own strength answer first.
3. **Pivot hardware: the low head on the suction side** (section 2.1), on unchanged printed parts. A flush pivot is a
   different pivot and is the owner's stated direction for the next step.
4. **Open, and not hidden by this decision:** the tongue's hole is at or over the exploratory line in every design (the
   candidate at 1.002), with a contact
   peak that is not mesh-converged; the stops' impact stiffness is unknown (a gentle speed history is a candidate control
   requirement); the slot's layer does not follow the cambered section behind the band, which is where the remaining lift
   loss sits.

**The one next physical observation:** print and assemble the S95R functional specimen unloaded and fill in the blank
form: does the fold end on the pad at the facet, at what measured angle, and is the tail's zone closed and free. Nothing
else is asked of a part yet.

## 8. What was checked, and how

| What | How | Result |
|---|---|---|
| generator fields keep every issued identity | `tests/prototype/test_clevis_profile.py` (fill, flush, root-radius and layout fields off by default; bounds refused) | pass |
| fills fold freely with play, tilt and axial offset | CAD tests on the short joint: `test_each_cheek_is_kept_...`, `test_a_flush_tongue_fill_...` | pass |
| the whole blade builds with the fills | `test_the_whole_blade_builds_with_both_fills` | pass |
| the root radius is removal only and leaves the stop as it was | `test_the_bites_inboard_end_takes_a_root_radius_by_removal` | pass |
| the specimen layout keeps pad and facet and folds to the stop | `test_a_far_side_flat_on_both_parts_...` | pass |
| load transfer: hand-calculable cases | `tests/prototype/test_rotor_fe_coupling.py` (9 tests) with `test_rotor_fe.py` | pass |
| contact solutions | MAPDL, beam-spider coupling, unchanged tolerances; seven comparison runs and the candidate | accepted; values in section 3 |
| nominal fold, full blades and short joint | `jc.py solids S95R`, `jc.py tool fold_end S95R` (record `fold_end_S95R.json`) | clear to 95.00 deg, first contact at the pad |
| fold with play, 81 poses, dense angles | `jc.py played S95R` | section 1.6 |
| openings against the continuous envelope | `tools/openings.py`, record `openings.json` | section 1.3, 1.5 |
| SolidWorks: rebuild, interference, float check, STEP reopen | S2 and S3 in full, S95R in short form (`assembly/`, `reimport_*.json`) | section 5 and 6 |
| local flow | OpenFOAM 12 slab, record `flow.json` | section 2; no winner confirmed |
| arrival and stop sensitivity | `tools/dyn.py`, record `dynamics.json` | section 4 |
| tip toolpaths | `tip_coverage.json` (existing C1 projects, no new slicing) | section 6 |
| public records carry no extent or chord-scaled length | `tests/prototype/test_public_records_privacy.py`, this record included | pass |
| independent review | a separate read-only reviewer over load accounting, selection logic, motion geometry, specimen equivalence | [`REVIEW.md`](REVIEW.md) |
| repository tests | `python -m pytest tests/ -q` on the committed tree | PR text |

## 9. Privacy

[`PRIVACY_AUDIT.md`](PRIVACY_AUDIT.md) is the full account. In short:

- **The leak.** The packed length is twice the hinge radius plus the joint's wall radius, and the wall radius is a
  published fraction of the source blade's chord. The earlier records published packed and open extents, part lengths
  and several chord-scaled joint lengths; any one of them gives the chord back, and rounding does not prevent that.
- **What was done.** Two passes over the current tree replaced those values in the committed reports, generated tables,
  figure labels, downloads and the Prototip view by ratios, verdicts and angles, and changed the tools so that a re-run
  writes the public form. Two figures were redrawn in normalised axes. The originals are kept byte for byte in the
  private package. A test (`tests/prototype/test_public_records_privacy.py`) holds the rule for the source-derived
  records, this one included.
- **This record's own outputs.** Opening areas are shares of the joint window; the window's area, the maps and every
  depth are private. The dynamics record gives arrival speeds, energies and verdict counts; levers, forces, torques,
  contact times and stress ratios are private, because beside the public modulus and inertia they give a lever back.
  The flow record gives coefficients and their differences only. No plan or section drawn to scale is published: a
  feature of public size in the picture (the pin's hole) gives the unit back.
- **Still open, for the owner's decision** (section 6 of the audit): centres of mass in the hub and assembly records,
  other specimen sizes in the earlier slicer summaries, and a few ranges of the source blade against the template.
  They were seen and left as they are.
- **What this does not undo.** The earlier values are still in this branch's commits up to and including `36c1c9e`, in
  the pull request's commit list and hidden refs, and in every clone and fork made before this update. The increment
  changes the current tree by ordinary commits only. History was not rewritten, nothing was force-pushed or deleted, no
  third party was contacted, and it is not claimed that the earlier disclosure is erased.

## 10. Limits

- **No part exists.** Nothing was printed, measured, purchased, spun or loaded. Every angle, clearance, mass and stress is a
  CAD or solver reading.
- **Strength is not shown.** The contact solutions are accepted as solutions, not as margins: one local mesh level at the
  bite, peaks that rose between the two levels that exist, a contact peak at the tongue's hole at the exploratory line in
  every design, isotropic stiffness, exploratory allowables with a safety factor instead of measured strengths.
- **The flow model is reduced.** No rotation, wall functions, a steady solver on flows that shed, clearances about one cell
  wide, one mesh level for the attribution cases. Its differences have a direction; they are not rotor thrust, torque or
  efficiency, and the zone devices are not buildable shapes.
- **The stops' dynamics are a sensitivity, not a prediction.** Prescribed speed histories, assumed friction, a rigid blade,
  three stiffness levels that are a spread and not a proven bracket.
- **Play is sampled, not solved.** The pose set moves and tilts the nominal outer blade rigidly to the ends of its play; it
  is not a contact solution under load, and printed parts will differ from nominal ones.
- **Printability is read from toolpaths.** The slicing is a reference slicing. The suction cheek's aft edge feathers below
  an extrusion width (a film over the pocket's corner, as in C1) and a slicer will most likely drop it.
- **Folded, the fill stands out.** At the folded stop the tail fan with the raised fill stands behind the trailing edge, and
  the fold-side fill lobe shows as a thin bar past it. It is covered when deployed; it can be knocked when handling the
  folded rotor.
- **Catalogue parts were read, not held.** The low-head screw's sizes are from its maker's page; the nut side has no lower
  catalogue part.
- **Privacy.** The current tree was changed; earlier commits, the pull request's refs, clones and forks still hold the
  earlier values (section 9).
