# Joint review, 2026-11-26: F1S after its first print, and the proposed clevis/tongue joint

> **Direction superseded the same day (2026-11-26).** The owner made the engineer's clevis/tongue concept the
> primary design direction. Its development, the selected revision (CT1) and its specimen are in
> [`../clevis_development_20261126/`](../clevis_development_20261126/README.md). The findings below about the supplied
> file stand as the starting problems of that work; the recommendation below is kept as the record of this review, and
> F1S and F1S-R1 remain as comparison baselines.

**Recommendation (of this review):** keep the F1S joint and print one revised short-joint specimen, **F1S-R1**. It is F1S with the
stop nose and the stop pad tied into their own bosses. The proposed clevis/tongue joint cannot make the required
140° backward fold, so it is not the next direction.

Physical qualification is **false** for everything here. The first print gave observations, not measurements. The
alternative was evaluated from its CAD file only; nobody on this project has printed or tested it.

## What was reviewed, and what kind of evidence each part is

| Part | Kind of evidence | Source |
|---|---|---|
| F1S printed-pin demonstrator, first print | owner-reported observations, photos, two videos | [first_print_feedback.md](first_print_feedback.md) |
| F1S stop root | patch measured on the CAD solid, consistent with the owner's photo; speeds are screening estimates | `tools/f1s_stop_root.py` → `f1s_stop_root.json`, `f1s_stop_root.png` |
| Proposed clevis/tongue joint | computed from the engineer's CAD file | `tools/evaluate_f3d.py` → `alternative_clevis.json`, two figures |
| F1S-R1 specimen | new CAD and print files, not printed | [`../F1S_R1_printed_pin_demo/`](../F1S_R1_printed_pin_demo/) |

Both joints are compared at the project's reference load and assumptions: centrifugal load only at 6000 RPM,
exploratory PLA values (`design.MATERIALS`), safety factor 2. No aerodynamic force is included, because no thrust,
drag or maximum speed has been declared.

## 1. The F1S stop root: what was wrong, and what the numbers now mean

The owner's photo shows the stop block hanging on a thin fin. The CAD shows the same feature.

- **Cause.** The stop nose and the stop pad stand ahead of the leading edge and outside the relief radius around
  the pin. Only 0.28 mm of the blade's leading edge reaches into them, and a 0.6 mm gap separates them from the boss.
- **Measured on the solid.** The nose is fused to the distal through **2.1 mm²**; the check had assumed the full
  nose column of 17.1 mm². The pad is fused to the proximal through 4.3 mm², against a 22 mm² pad face.
- **The published stop-root limits are withdrawn.** They took the full nose column as the root. That section does
  not exist in these parts.

![Stop roots](f1s_stop_root.png)

The figure cuts each part at a height where the blade's leading edge does not reach the stop block: the distal at
mid-height of the nose root, the proximal just below the top of its lug band.

### What the stop-root numbers are, after reviewing the load path

The free body is the stop block. Its loads are the stop force on the seat, its own centrifugal load, and the
tractions on the patch where it is fused to the body. Three numbers come out of that, and they are not the same
kind of statement:

| Number | How it is obtained | What it supports |
|---|---|---|
| Fused patch area | measured on the solid: the part of the block's boundary that lies inside the body | exact geometry; it sums faces of different orientation, so it is an upper bound on the weakest section |
| Mean traction, "at least" | equilibrium only: the smallest stop force that balances the centrifugal moment, plus the block's own load, over the patch area | **a conditional ceiling**: under the assumptions listed below, the root cannot be good for more than the speed where this alone reaches the assumed shear value over the safety factor |
| Screening estimate | the resultant force and moment at the patch centroid; each moment component spread linearly over the patch | a preliminary estimate for ranking; **not a bound** in either direction |

- **What the first corrected check still missed.** It used one moment component, with a lever to the top of the
  nose, over a single depth. That left out the moment about the vertical axis, treated the component that twists
  the patch as absent, and ignored the block's own centrifugal load (8 N on the nose, next to a 54 N stop force).
  The estimate now takes all three moment components and both loads to the patch centroid.
- **Why it is still only an estimate.** The patch is not a plane section, the linear distribution is the bending
  formula of a rectangle applied to torsion as well, and there is no stress concentration at the re-entrant corners
  and no layer anisotropy. Real stress in a 0.3 mm printed fin can be higher; load sharing through contact can
  make it lower. No claim is made that these speeds are conservative.
- **What is a bound.** Only the equilibrium one, and it is conditional. On the printed F1S the mean traction on the
  nose root is at least 24.5 MPa at 6000 RPM. With the assumed 20 MPa shear value and safety factor 2, that root
  cannot be good for more than **3834 RPM**. The published 4701 RPM is above that.
- **What the ceiling assumes.** It is not a measured ceiling. It holds only if all of these do:
  - the rigid-body centrifugal load of `loads`, with the stop as the only thing balancing the moment: a
    frictionless pin, and no contact between the lug faces or across the 0.6 mm relief gap;
  - the contact stays inside the seat;
  - the stop force crosses the patch as shear. The fused faces are the block's aft and top faces, parallel to the
    force; the outboard face, normal to it, is about 1 % of the F1S patch (0.02 of 2.08 mm²) and is ignored;
  - the printed shear strength is no higher than the exploratory 20 MPa. The top face is loaded between layers,
    where a print is weaker, which would lower the ceiling, not raise it.

All speeds below are at safety factor 2, centrifugal load only, with the exploratory PLA values:

| Candidate | Nose patch, measured / column assumed | Published (withdrawn) | Screening estimate | Conditional ceiling (equilibrium) |
|---|---|---|---|---|
| B | 9.2 / 13.5 mm² | 3000 RPM | 2157 RPM | 6866 RPM |
| E | 2.3 / 9.3 mm² | 3385 RPM | 1439 RPM | 3639 RPM |
| F1 | 2.1 / 9.1 mm² | 3098 RPM | 1284 RPM | 3487 RPM |
| F1S (first print) | 2.1 / 17.1 mm² | 4701 RPM | 1282 RPM | **3834 RPM** |
| F1S-R1 | 15.6 / 17.1 mm² | n/a | 4151 RPM | 10535 RPM |

- Only for F1S does equilibrium alone show that the published limit was too high.
- For B, E and F1 the published limits are withdrawn because their assumed section is not in the part. The
  screening estimates suggest they were too high as well, but that is an estimate, not a proof.
- For F1S-R1 the conditional ceiling says nothing useful; its 4151 RPM is a screening estimate only.

The archived candidate reports keep their published numbers. Their stop-root rows, and the operating envelopes
that were limited by the stop-nose root, are withdrawn.

## 2. F1S-R1: the stop tied into the bosses

`connection.stop_tie` adds a tie from each stop block to its own boss, inside its own lug band.

- **What changes:** only how the nose and the pad are attached. The nose patch grows from 2.1 to 15.6 mm² and the
  pad patch from 4.3 to 21.0 mm². The screening estimates at the reference load fall from 438 to 42 MPa at the
  nose root and from 45 to 8 MPa at the pad root.
- **What does not change:** hole, pin, clip, lug thicknesses, axial offset, and the fold. The body clears 140° and
  the folded stop is at 144°, as before.
- **Why the fold is unchanged.** Each tie sits inside its own segment's lug band, where the other segment's swept
  relief leaves no material, and the nose tie stays below the distal spot face. This is checked on the solids: the
  intersections of the two segments at −1°, −30°, −90° and −140°, and of each segment with the pin, washers and
  clip of the metal design, are empty.
- **Identity:** the printed F1S keeps `052b3fe9578c`. F1S-R1 is a new design, `2f3f95484f1e`, kit `dd2ef0da5e4a`.
  The first print's observations stay with the first kit.
- **Still the lowest screening estimate:** the stop-nose root, 4151 RPM. It is a preliminary figure, not an operating
  limit. A deeper nose is the next lever. It is not changed here, so that the first print's fit observations stay
  comparable. F1S-R1 is a hand-operated specimen and has no operating envelope.

## 3. The proposed clevis/tongue joint

### How it was read

`FoldableTest.f3d` (SHA-256 `1b6367c2c2cf…21dbf9cb`) was read without Fusion. The script takes the analytic faces
and Fusion's own fitted blade-skin surfaces from the file and rebuilds the inner blade, the outer blade and the hub
as solids. The rebuilt surfaces lie within **0.005 mm** of every B-rep vertex stored in the file. The file is the
engineer's work and is not committed.

### What the file contains

- A 330 mm rotor with a different blade from the project's: an 18 % thick section, 44 mm chord at the joint.
- The joint is at **66 mm** radius (F1S: 99 mm). The pin axis is parallel to the shaft, at 30 % chord.
- **No axial offset.** The outer blade's tongue (3.0 mm thick, 16 mm end radius) sits in a 3.6 mm slot between two
  cheeks of the inner blade, so the deployed surface has no step.
- The tongue hole is Ø5; the cheek holes are Ø3. **No pin, sleeve or retainer is modelled.**
- The open stop is a pair of flat butt faces on the split plane, on the trailing-edge side: 36.9 mm² at a mean
  lever of 20.8 mm.

![Section through the pin](alternative_pin_section.png)

### Motion

Fold angle is about the pin: + is forward (tip toward the leading edge), − is backward.

- **Backward: 0°.** The butt faces are the stop for backward rotation. They overlap from the first degree, by about
  12.7 mm³ per degree. The kernel returned no result at −5°, where the two blade skins coincide; that pose is
  recorded as failed, not as clear.
- **Forward: clear to 72°.** At 74° the outer blade meets its own inner blade. The file's own "FOLDED (check)" body
  is at 86°, where the two already overlap by 7.5 mm³. The hub is in the way from 148°.
- **140° is not reachable in either direction.** The reason is geometric, not a detail of this model. The pin is at
  30 % chord, so the blade reaches 29 mm aft of the pin, but the tongue and cheeks only cover 16 mm. Outside that
  radius both blades are full thickness in the same plane, so they collide where their outlines meet. A
  shaft-parallel pin needs an axial offset to fold a full-chord blade over its neighbour. That offset is what F1S has.

![Fold of the alternative](alternative_fold.png)

### Stop, seating and play

- **Seating.** At 6000 RPM the centrifugal moment about the pin is 201 N·mm **away from the stop**. The outer blade
  would rest about 1.6° forward of the modelled open position unless drag holds it back; about 10 N at the stop
  lever would be needed. F1S is seated by the centrifugal load itself (445 N·mm onto the stop).
- **Play.** The slot leaves 0.3 mm on each side of the tongue, which bounds rocking at about **1.1°**. That is the
  joint's real advantage: F1S's single lug pair allows 3.1° in the metal model. Both figures are geometric bounds
  from the face gaps alone (slot gap over the tongue's 32 mm width; lug gap over the boss radius); neither includes
  the pin-to-hole clearance.
- **Radial location is undefined.** A Ø3 pin in the Ø5 tongue hole leaves 1 mm of radial freedom, more than the
  0.3 mm rim clearances. Without a sleeve the blade would locate on the cheek rims, not on the pin.

### Sections and strength at the reference load

The outer blade weighs 10.3 g against 3.5 g for the F1S distal, because the joint is further inboard. Its
centrifugal force is 381 N against 168 N. That is a planform choice, not a property of the clevis.

| Check, 6000 RPM, safety factor 2 | Clevis/tongue (as modelled) | F1S and F1S-R1 |
|---|---|---|
| Pin | Ø3 steel, double shear: 27 MPa of 120 | Ø4 steel, single shear with bending: 98 MPa of 200 |
| Bearing in the printed part | cheeks 28 MPa; tongue 25 MPa on a Ø5 sleeve, 42 MPa on a bare Ø3 pin; all of 40 | 19 and 18 MPa of 40 |
| Thinnest material at the pin | cheeks 2.30 and 2.24 mm; tongue 3.0 mm | lugs 5.16 and 5.38 mm |
| Net section at the pin | tongue 66 mm² (5.7 MPa), cheeks 102 mm² (3.7 MPa), of 40 | 11.6 and 10.9 MPa of 40 |
| Open stop | 36.9 mm² at 20.8 mm; not loaded by the centrifugal moment | 22 mm² seat at 8.2 mm; 54 N; root as in section 1 |

The bearing rows miss safety factor 2 for the clevis at 6000 RPM (limits 4130 to 5330 RPM). Thrust bending through
the 3 mm tongue and the 2.3 mm cheeks is not evaluated for either joint, because no thrust is declared.

### Print orientation

- **Clevis:** printed flat, the upper cheek is a 2.2 mm roof over a 3.6 mm slot and needs support inside the slot.
  The slot is open on three sides, so the support can come out, but the slot faces are the running faces.
- **F1S:** both stubs print on their washer-seat faces with no support on any running face; the distal prints
  inverted with support only under the stop nose.

## 4. Side by side

| | F1S-R1 | Clevis/tongue, as modelled |
|---|---|---|
| Backward fold | body clear to 140°, folded stop 144° | 0° |
| Forward fold | blocked by the open stop | 72° |
| Deployed surface | 6.5 mm step at the joint | continuous |
| Seated by centrifugal load | yes | no |
| Rocking bound | 3.1° (metal model) | 1.1° |
| Pin support | one lug pair, single shear | two cheeks, double shear |
| Pin and retention | defined; printed pin and clip tried by hand | not modelled |
| Evidence | one hand-assembled print | CAD only |

## 5. Recommendation and next specimen

Keep F1S. It is the only one of the two that makes the required fold, and it seats itself. Its one confirmed defect,
the stop root, is fixed in F1S-R1 without touching anything the first print told us about.

Two ideas from the proposal are worth keeping for a later revision: a longer stop lever, and support on both sides
of the lug to cut the rocking. On F1S both would have to live on the leading-edge side, outside the fold sweep.
Neither is designed here.

**Print plan for F1S-R1** ([`../F1S_R1_printed_pin_demo/`](../F1S_R1_printed_pin_demo/), not sliced):

1. Print only `3mf/01B_mafsal_cifti.3mf`: the joint pair, tree supports from the plate only, 3 mm brim. Same
   printer, filament and settings as the first print, and record the settings actually used.
2. Do not print `3mf/01A_kucuk_parcalar.3mf`. Reuse the one-notch pin (Ø3.80) and a clip from the first print.
3. Assemble as in `MONTAJ.md` and run `DENEME_PROTOKOLU.md`. Record in the kit's own `deneme_kaydi.json`.
4. In addition, look at both stop roots before and after the fold cycles and photograph them.

Views of the specimen are in the package under `gorseller/`: the plate, the assembled joint from above and below,
the exploded view, the pin section and the fold positions. They are CAD previews, not slicer previews.

## Limits of this review

- The first print's fit is known only as "one-notch pin works, three-notch pin does not fit". No diameter, end play,
  fold angle or stop seating was measured.
- The alternative was not printed. Its pin, sleeve and retainer are not defined, so its bearing and play numbers
  cover a range, and its forward limit with play was not computed.
- The stop-root speeds are preliminary screening estimates, not bounds. The one bound is the equilibrium ceiling in
  section 1, and it holds only under its stated assumptions. Nothing here is a stress analysis.
- Thrust and drag are not declared, so every number is for centrifugal load only.
- F1S-R1 has not been sliced or printed.
