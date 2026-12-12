# R13 audit closure: R13B, the 13-inch (330.2 mm) full rotor with a revised hub and root clamp (2026-12-10)

Engineering note of Increment 23. It answers the independent audit of R13 (`full_rotor_13in_20261209`, Increment 22).
Nothing here is a print, a measurement, a powered run or a strength qualification (`physical_qualification` false in every
file). R13, its package R13.1 and every earlier kit stay as issued; this record adds key **R13B** and its owner-private
package revisions **R13.2** and **R13.3** (2026-12-11: the pivot hardware as real parts; R13.2 stays as issued).

**Release status: prepared for an unpowered assembly-and-measurement print, not printed.** The owner-private package R13.3
holds the four print parts, both Bambu Studio projects (PLA and ASA, P1S 0.4), the hardware-complete SolidWorks assembly as
a Pack and Go folder, pictures, a motion video, the bill of materials with the hardware sources, the Turkish operator note
and one measurement form per material; it is identified by the SHA-256 of every file in its `PAKET.json`, recorded with the
review handoff rather than here. The printed parts and both projects are R13.2's, unchanged. Before any powered use, see
section 9.

Files: [`hub_R13B.json`](hub_R13B.json) (hub, root clamp, hardware, tolerance stack, load path, root load, mass),
[`fold_end_R13B.json`](fold_end_R13B.json) and [`candidates/`](candidates) (fold end, played motion, first contact by part,
hardware turned over), [`surface_R13.json`](surface_R13.json) (deployed seams: gap, step, tangent),
[`sw_R13B.json`](sw_R13B.json) (native SolidWorks assembly: mates, configurations, interference, mass, reopen, STEP reimport,
straight assembly paths, tool access), [`slicer_summary_R13B.json`](slicer_summary_R13B.json) (both Bambu Studio projects and
their toolpath readings); corrections to R13 in
[`../full_rotor_13in_20261209/ERRATUM_20261210.md`](../full_rotor_13in_20261209/ERRATUM_20261210.md).
Tools: [`tools/r13b.py`](tools/r13b.py) (joint, motion), [`tools/hub2.py`](tools/hub2.py) (hub, hardware, root load;
`hub2.py lift KEY --dir STEP_DIR` repeats the straight-assembly check on STEP files),
[`tools/surface.py`](tools/surface.py) (seams), [`tools/slicer_public.py`](tools/slicer_public.py) and
[`tools/sw_public.py`](tools/sw_public.py) (public summaries of the private slicer and SolidWorks records). Library: `mass.centrifugal_resultant` (test
`tests/prototype/test_root_load.py`), `clevis_kit.pivot_solids(..., turned_over=True)` (the round envelopes),
`clevis_kit.pivot_parts` (the real parts) and `clevis_kit.pivot_stack` (the stack and its tolerance corners) (tests
`tests/prototype/test_r13_closure_joint.py`). The Turkish operator note and measurement forms, the native assembly, STEP/STL,
Bambu Studio projects and to-scale pictures are in the owner-private package
(`outputs/private/r13_closure_20261210/package_R13.3/`; R13.2 in `package/`).

## 1. What changed and what did not

- **Unchanged:** the 330.2 mm deployed diameter (tip radius 165.100 mm), the blade family, the corrected distal tip, the
  profile, the joint (identity `01350ebbaf24fc546b8dd64cf43d7672193d7324246eaa9dfc78e7cde5f78f26`) and both blades' solids: the
  inner blade with root (8090.882 mm³) and the outer blade (2525.324 mm³, trimmed at the 165.1 mm circle) have R13's volumes.
- **Changed:** the hub (33 x 12 to 35 x 14 mm) and the way it holds the root; the clamp hardware is now in the design, the
  bill of materials, the mass and the assembly; the pivot stack is drawn as installed (head on the suction side); the root
  load is a vector resultant; print settings for the inner blades' first layer, the folded-stop facet and the tip; the
  blades' print meshes (the same solids exported finer, section 8).
- **Changed in R13.3:** the pivot hardware is drawn as its real parts (sections 4 and 7), with sizes read from the makers'
  and the standards' tables; the masses and the root load use them (section 3). No printed part changed.
- **Not designed:** the motor interface (no shaft bore, no motor bolt pattern). It does not block this unpowered release.
- **Partial:** the profile's continuity across the joint (section 5): openings, steps and tangent breaks remain, measured and
  classified, not removed.

## 2. Hub and root clamp

| | R13 (archived) | R13B |
|---|---|---|
| hub | 33 x 12 mm, halves meet at the split | 35 x 14 mm, each split face relieved 0.40 mm: halves never meet |
| bores (shank 8.0, collar 11.0 with 0.75 flat) | +0.15 mm on radius | nominal size: the clamp grips shank and collar |
| collar pocket, axial | | 0.10 mm each side; pull-out on the collar's outboard shoulder |
| airfoil, spar cone, shank beyond the grip | cut by the blade at zero clearance | relieved, each half's cavity open toward its split face: measured at least 0.35 mm (rule 0.30) |
| lower cover under the collar | **0.35 mm** | 1.5 mm (7.5 layers) |
| upper cover over the flat / over the shank | 1.10 / 1.85 mm | 2.25 / 3.0 mm |
| pitch at which the hub first touches the airfoil | +-0.1 deg (0.065 / 0.075 mm³) | more than 4 deg; none on the minus side up to 10 deg |
| straight assembly along the hub axis (each root out of the lower half, the upper half off each root, 0.1 mm steps to 7 mm) | not checked | clear: no common volume in all four moves |
| clamp | 4 x M3 through holes on 27 PCD, 1.3 mm rim ligament; washer 0.5 mm beyond the rim | 4 x ISO 4762 M3 x 10, ISO 7092 washers in Ø6.4 x 3.8 counterbores, ISO 4032 nuts captive in 5.7 AF x 4.4 traps; nothing beyond the rim |
| bolt pattern | square | pairs at 0 and 60 deg, repeated at 180 deg (180-deg symmetric); no square turn keeps 0.5 mm wall to the full hardware |
| hub hardware in the mass | no | yes (6.00 g) |

The audit's values (0.35 / 1.10 / 0.15 mm, the +-0.1 deg overlaps) were reproduced on the archived solids before any change.
Smallest sections after the change, measured on the solids and gated (a build or record with a load-bearing cover or wall
below 0.45 mm stops): rim wall at the counterbore 0.80 mm (two lines; Ø36 would give 1.3 mm), at the trap 1.15 mm on the hole
line and 1.07 mm at its nearest corner; the clamp hardware 2 to 3 mm from the root cavities and at least 2 mm from each half's
opened cavity. Distances from the hub to the root are published as 1 mm bands: the root inside the hub is a taper of the
source blade's first-station chord on a private axis, and exact distances beside the hub's first-party places give its
extent back. Feather edges of a few hundredths of a millimetre remain where the relieved root cavity leaves the rim; they
carry no load and print as a slightly wider opening.

**Straight assembly.** The first R13B cavity (an offset loft of the root's sections) blocked it: the native assembly's
straight moves met material over or under the airfoil's edges near the rim (3.48 mm³ for a root out of the lower half,
1.22 mm³ for the upper half off a root). A second cavity (the swept cutter on top of the loft) assembled straight, but
where the two cutters nearly coincide it left sliver faces of which no closed mesh could be made. Neither was issued. Each
half's cavity is now one cut: the root's sections, offset in their planes and swept along the hub axis to the half's
split face. Both halves mesh closed (volume within 0.1 % of the solid) and all four straight moves are clear.

**Tolerance stack** (printed diameters assumed within +-0.15 mm, not measured): split gap after snugging 0.5 / 0.8 / 1.1 mm
(min / nominal / max), the feeler window given to the operator; the halves bottom out before gripping only if both bores
exceed the root by more than 0.8 mm on diameter. The tighter of shank and collar seats; the other may keep up to 0.6 mm
diametral clearance. The collar's flat indexes pitch while its clearance stays below 0.19 mm (2.07 deg per 0.1 mm, from the
lower end of the first-contact band); a looser collar lets a pitch turn reach the airfoil first.

**Load path:** clamp preload through head, washer, counterbore floor, upper half, root, lower half, trap ceiling, nut;
pull-out on the collar shoulder into the hub core; flap bending as a couple at the grip ends; lead-lag bending as side
pressure on the bore walls; torsion on the collar's flat (friction otherwise). Details in `hub_R13B.json` (`load_path`).

## 3. Root load (centrifugal only, exploratory)

The archived root row put the outer blade's mass at the hinge radius. `mass.centrifugal_resultant` sums F = Σ m ω² (x, y, 0)
at each body's own centre of mass and M = Σ (c - Q) × F plus each body's products-of-inertia term, about a root point Q.
Bodies: inner blade with root, outer blade as printed, the pivot hardware as its real parts, installed. Regression tests
move one body radially at constant mass, compare the hinge-radius substitution and check a two-mass body against its point
masses.

| | 3000 rpm | 4500 rpm | 6000 rpm |
|---|---:|---:|---:|
| **pull-out at the collar shoulder, vector resultant [N]** | **100 to 150** | **250 to 300** | **400 to 450** |
| against the archived scalar row (R13's record) | less than 10 % above | less than 10 % above | less than 10 % above |
| collar shoulder bearing (SF 2) | below 0.5 | below 0.5 | 0.5 to 1 |
| shank, tension only (SF 2) | below 0.5 | below 0.5 | below 0.5 |
| **shank, tension + bending + torsion, in the layers (SF 2)** | **0.5 to 1** | **1 to 2** | **2 or more** |
| same, across the layers | 1 to 2 | 2 or more | 2 or more |
| joint: bearing on the cheeks (R13 row: the outer blade's force only) | below 0.5 | 0.5 to 1 | 1 to 2 |
| **joint: bearing on the cheeks with the pivot hardware's own force** | **below 0.5** | **0.5 to 1** | **1 to 2** |
| joint: cheek root with the pivot hardware's own force (upper bound) | below 0.5 | 0.5 to 1 | 1 to 2 |
| joint: screen, higher couple path (R13 row: the outer blade's force only) | below 0.5 | 0.5 to 1 | 0.5 to 1 |

New: the root axis does not pass through the blade's centrifugal line, so the shank carries a **lead-lag bending moment**
that the archived row did not have; with it the shank row in the layers crosses 1 between 3000 and 4500 rpm (centrifugal
only). That crossing is not an operating limit and 3000 rpm is not a qualified speed: the rows are plain-section estimates
with exploratory allowables, without aerodynamic load, fatigue or a measured part.
New in R13.3: the joint's rows carry the outer blade's force on the pin and its couple. The pivot hardware is clamped on
the sleeve and bears on the two cheek holes through it, so its own centrifugal force adds to the cheeks' pin-force terms,
not to the couple term and not to the tongue; the cheek nearer the hardware's centre of mass (the nut side) takes the larger
share. With it the cheek-bearing row is the bold one above (exact rows owner-private); the cheek root's row is scaled in
full, an upper bound. The screen's couple path and the pin's shear and bending were not recomputed with it.
Every load row is published as a range (the owner's decision of 2026-12-11): beside the archived row and the masses an exact
pull-out gives the outer blade's centre-of-mass lever back, and with it the moments give the root axis's place. The exact
rows are in the owner-private package. The ranges add no new exact row; they do not make the lever private: R13's
archived record, left unchanged as issued, still contains values that give it, and commit `6db3e33` and the pull request's
earlier text hold the exact rows published on 2026-12-11. Nothing is removed from history. The joint's exact rows give the same lever back (with the
published joint sizes and the outer blade's mass), so they are banded here as well.
The joint rows use the outer blade at its own centre of mass. PLA allowables only (exploratory); no ASA
row. No aerodynamic load, no motor torque, no operating point and no solver: **none of these rows is a speed approval**, and
any powered test needs a root revision or a verified analysis first.

Rotor mass (CAD: PLA model, steel hardware, nothing weighed): 47.64 g with hub hardware (6.00 g) and the pivot as its real
parts (1.495 g per blade; R13.2's round envelopes gave 1.62 g); 41.64 g without hub hardware (R13: 39.84 g, which had no hub
hardware). Inertia about the axis 2.137e-4 kg·m² (R13.2: 2.161e-4). The lighter pivot lowers each pull-out slightly. The
envelopes were larger, but that does not make R13.2's rows a conservative bound: they are replaced, not kept as one.

## 4. Joint: fold end, first contact, hardware

- **The folded stop is the first contact in every played pose.** All 81 poses (in-plane float 0.19 mm, axial play, rocking):
  first contact on the pad landing on its facet, between 94.2375 and 95.7875 deg (nominal pose 95.025 deg); counts pad 81,
  rest 0, unresolved 0. The rest of the outer blade overlaps 0.0 mm³ at 442 checked states. Without play: last clear
  95.0000 deg, first contact 95.0001 deg. Without pad and facet the joint would first touch later than the folded stop (the
  angle stays in the private record: beside the published clearance it gives the joint's radius). **No relief needed.**
- **R13's "first contact not the pad" was a labelling artifact:** `clevis_motion.classify` names a contact by where the
  overlap's centre lies and does not know the pad. R13B's `motion.json` relabels 121 states as "folded stop: the pad" only
  where the rest of the blade is clear at that pose and angle and the pose's first contact is the pad on its facet (81 of 81;
  the facet is checked at each first contact); the old label stays beside each. A 0.05 deg sweep of the five poses R13 called
  "binding" plus the nominal one: 80 of 162 states touch, all on the pad, on its facet at every swept angle.
- **Pivot stack as installed** (head and washer on the suction side +w, thin nut on -w): washers, head and nut never touch
  the folding blade (smallest clearances 1.212 / 1.712 / 1.712 mm); the sleeve bears in the tongue's hole by design; 1.5 mm hex
  key from +w and the nut from -w are free, open and folded. Hub and opposite blade are out of reach.
- **Real hardware** (`clevis_kit.pivot_parts`, sizes from the makers' and the standards' tables read on 2026-12-11): the NBK
  SSH-M3-8 screw with its socket and full shank, a bored 4.5 / 3.2 sleeve (Lyn-Tron SS5003-30-06.0-00, 303 stainless), bored
  ISO 7089 washers and an ISO 4035 hexagon nut. These clearances were measured on round envelopes; each real part lies inside
  its envelope except the screw's end, which reaches at most 0.89 mm beyond the envelope's nut face (the longest screw, the
  thinnest washer). In every played state it therefore stays at least 0.82 mm from the folding blade (1.712 less 0.89); the
  native assembly checks the real parts directly through the fold (section 7).
- **Stack** (`clevis_kit.pivot_stack`, knuckle 4.5 mm): washer, sleeve (knuckle + 0.15), washer and nut clamped by the screw,
  7.45 mm; the screw's end 0.55 mm beyond the nut, 1.35 mm of full thread in the nut (the end's incomplete thread taken at
  ISO 4753's 2P bound). With the thickest washers and nut and the shortest screw the end stays at least flush only while
  the sleeve is no longer than 4.81 mm (the knuckle + 0.31 mm at the nominal 4.5 mm knuckle); at the analysed largest play
  (+ 0.35) it would lie 0.04 mm inside the nut face. The operator note therefore cuts the sleeve to the measured knuckle
  + 0.15, at most + 0.30 and at most 4.80 mm long, checks the end at assembly and recuts toward + 0.15 if it lies inside; a
  printed knuckle thicker than about 4.66 mm leaves no flush cut for the worst parts, and then the bought parts decide. At
  the cut limit the worst corner keeps 0.81 mm (1.6 turns) of full thread in the nut; no minimum engagement is specified
  (the nut carries only the hand-snug clamp here). The printed cheeks are not clamped: the play stays between washers and
  knuckle.

## 5. Deployed surface across the joint (finding 8)

Measured on the printed parts' CAD (0.25 mm line spacing, 0.02 mm samples, 0.002 mm mesh), [`surface_R13.json`](surface_R13.json):

| seams | gap max / p95 / median [mm] | step max / p95 / median [mm] | tangent max / p95 / median [deg] |
|---|---|---|---|
| suction, nominal | 5.80 / 5.05 / 1.18 | 0.639 / 0.381 / 0.007 | 61.9 / 23.6 / 0.15 |
| pressure, nominal | 6.77 / 6.36 / 2.96 | 0.291 / 0.273 / 0.004 | 47.7 / 15.1 / 0.08 |

Across the seams between the two blades the largest step is 0.206 mm (suction) and 0.011 mm (pressure); the largest steps
overall are at the designed pivot seat land (up to 0.64 suction, 0.29 pressure, proud); the large tangents are rims into
the openings. "Every seam within 0.05 mm and 1 deg" is false on both sides; these are reading aids for the form, not criteria.

The all-zone figures mix different openings; they are not a uniform seam between the blades. By zone, nominal pose
(`surface_R13.json` `by_zone`; "through" counts crossings where the opening goes through to the other face):

| zone | kind | suction: gap max [mm], through / with a gap, step max, tangent max | pressure: the same |
|---|---|---|---|
| pivot seat and its land | functional: washer seat, skirt and pin bore (the hardware fills it; not counted here) | 5.80; 38 / 68; 0.639; 61.9 | 5.87; 38 / 67; 0.291; 47.7 |
| outboard of the split (cheeks over the tongue) | functional: the slot's mouth over the tongue | 2.95; 3 / 171; 0.200; 48.5 | 6.77; 4 / 34; 0.010; 0.3 |
| inboard of the split (cheeks, fills, tab) | functional: rotation clearance between cheek and tongue fills | 3.43; 8 / 181; 0.198; 56.1 | none |
| wall circle (cheek rim, outer shoulder) | functional: rotation clearance at the rim | 2.93; 1 / 66; 0.189; 54.7 | 4.68; 0 / 62; 0.006; 0.2 |
| fold-side corner (bite, pad, facet) | functional: the fold's relief and the stop | 2.16; 15 / 25; 0.031; 33.5 | 1.18; 20 / 25; 0.011; 0.1 |
| sliding tail (tail, flanks, pocket channel) | dead-end channel: the tail slides in its pocket | 2.81; 0 / 56; 0.206; 23.1 | none |
| outside the wall circle (blend, far field) | no opening | none | none |

The 5-7 mm values are the pivot seat land, which the hardware fills, and on the pressure side the slot's mouth; neither is a
gap between the blade surfaces. Through-gaps are few and lie at the pin bore, the fold corner and the slot's mouth; the
sliding tail has none. **The profile-continuity requirement stays partial:** these are measurements, not an improvement,
and the joint's openings and steps are left for a local refinement informed by the print. The pressure side's open share
(0.272 in R13's record, 0.1275 here) changed by re-meshing, not by geometry, and implies no aerodynamic or efficiency gain.

## 6. Print preparation

Unchanged in R13.3 and not re-sliced: no printed part changed. Both projects were read again; each object matches its print
STL in triangle count, volume and area (2 inner, 2 outer, one of each hub half, and the two tip modifiers).

[`slicer_summary_R13B.json`](slicer_summary_R13B.json), tool [`tools/slicer_public.py`](tools/slicer_public.py). Bambu
Studio 02.09.02.62, P1S 0.4, 0.20 mm Standard, Generic PLA / Generic ASA (generic profiles, Textured PEI assumed, no
shrinkage set), 3 walls Arachne, 100 % infill, as R13. One plate per material carries the whole rotor (2 inner, 2 outer, both
hub halves) with no slicer warning. Re-sliced with the rebuilt hub halves (one swept airfoil/spar cut per half, open toward
the split face) and with finer blade meshes (R13's unchanged solids exported at 0.005 mm / 0.05 rad instead of 0.01 mm /
0.1 rad); both earlier slicings are kept privately as evidence. Predictions, not measurements: PLA 1 h 49 m, 42.75 g; ASA
1 h 47 m, 34.77 g (support and raft 4.41 / 3.60 g). Reopened in a fresh slicer process: 0 settings differ, no mesh moved; PLA
keeps its time, filament estimate and support; on reopening, ASA's blade support switches to the slicer's other support
solution (4 s, 0.03 % of the filament); model beads stay within 0.05 mm but for a few tenths of a millimetre of path. The finer
meshes move the blades' toolpaths where the coarser meshes sagged (by more than 0.05 mm on about a quarter of the inner
blades' bead path and a twentieth of the outer blades'); every placement is pinned to the previous slicing, and the hub
halves slice as before within slicer noise. Local changes only, the same on both copies:

| finding | R13 | R13B (toolpath reading) |
|---|---|---|
| inner blades' first layer | two nose islands the brim did not join; the 8 mm brim lay under the leading edge (blade path printed on brim) | **3-layer raft**: one piece under each blade, no blade path on brim; +0.51 g, +94 s per blade. Compared: support gaps, blocker, tree support, 2-layer raft (off the 0.2 mm grid), turns of +-3 deg |
| folded-stop facet | printed deeper than drawn by part of a layer (less than 0.1 mm), wall-formed on 18 % | 0.1 mm layers at its height: printed at the drawn height (median and p95 within 0.01 mm), wall-formed on 100 % |
| tip core gaps (last 10 mm / 0.45-3 mm from the end) | 0.67 % / 3.72 % | 0 % / 0 % with 0.50 mm walls at the tip's end; a skin seam line at the modifier's inboard face |
| hub pockets | (R13 hub) | support off: traps 5.70-5.74 AF from layer 2, counterbore free circle 6.30-6.32 mm; first layer opens wider (elephant-foot compensation); sacrificial membranes over 4 traps and 2 of 4 counterbores (drilled out by hand), the other 2 ceilings bridge at 98.4-98.6 % coverage; which 2 counterbores get the membrane changed between the slicings |
| hub sockets, printed minus drawn (p05 / median / p95) | | shank -0.08 / 0.00 / +0.07, collar -0.06 / +0.01 / +0.09, flat -0.04 / -0.04 / 0.00 mm; collar pocket 2.70 mm (axial 0.10 per side, up to 0.16); split faces at 6.6 mm (33 layers): gap window unchanged |
| hub root cavity | | rebuilt halves: no overhanging face besides the pocket ceilings (the first halves' cavity overhung near the rim and printed unsupported); no support anywhere inside the hub; feather edges at the cavity's mouths in the rim dropped (1-2 % under bead bodies); at each mouth a horn of rim material prints as separate islands for a few layers, each at least 92 % over the layer below, with wall dabs and split-face gap-infill nibs under 0.5 mm long: deburr |
| root shank and collar (clamp faces) | support-printed underside | unchanged: 44 / 49 % within 0.6 mm of support; printed within ±0.1 mm of drawn (layer staircase) |

Print meshes, compared with a finer reference export of their STEP (closest triangle, searched exactly, at every triangle's
vertices, edge midpoints and centroid, in both directions): the finer meshes lie within 0.1 mm at every sample and within
0.05 mm on 99 % of them, and the inner blade's functional faces (slot faces, stop facet, pin bores, root shank and collar)
within 0.05 mm, the slot faces' outline included. The replaced coarser meshes: within 0.25 mm at every sample and 0.15 mm on
99 %, with a band beyond 0.05 mm along the slot faces' outline. These are sample maxima against a reference mesh, not a
certified bound over the exact surface. The first summary's "tessellations within 0.13 mm" is withdrawn.

Still open from the toolpaths: the wall between each nut trap and the rim (1.14 mm) has core gaps (93-96 % covered); the
support column beside the tongue's upper face (0.35 mm off) remains; the raft side of the inner leading edge gets a support
finish (dress lightly); the cavity-mouth islands and nibs need deburring; the slicer switches between two support solutions
for the blades and reacts to placement changes of hundredths of a millimetre, so placements are pinned. Sag, roughness and
adhesion cannot be read from G-code.

## 7. Native assembly

SOLIDWORKS 2023 SP5, built through its API from the delivered STEP files (each sha256 checked before import); record
[`sw_R13B.json`](sw_R13B.json) (release R13.3: the real pivot parts), tool [`tools/sw_public.py`](tools/sw_public.py).

- **Components:** 28: both hub halves, both inner blades with root, both outer blades, 4 ISO 4762 M3 x 10 screws, 4 ISO 7092
  washers, 4 ISO 4032 nuts, and per joint the S3C stack as installed, as real parts: the bored sleeve, two bored ISO 7089
  washers, the NBK SSH-M3-8 screw with its socket and full shank, the ISO 4035 hexagon thin nut. The second blade, with its
  pivot stack, is the first turned 180 deg about the rotor axis, not mirrored.
- **Configurations:** *Acik* (deployed) and *Katli_95* (folded at the verified stop, 95.000 deg): every component fully
  defined, no mate error, warning or over-definition (58 mates, 56 active). Each pivot screw's and nut's turn about its axis
  is fixed by a rotation-locked concentric mate. *Katlanir* (the working model): one limit angle mate per outer blade
  between the open stop (0 deg) and the folded stop (95.000 deg). The outer blades turn about their pins and nothing else
  moves: drags reach 30 and 47.5 deg exactly, the stops hold at 95.000 and 0.000 deg, and a blade pushed off its pin axis
  returns to it. SolidWorks reports a limit-mated part as fully defined; with the limits removed (*Serbest*) only the two
  outer blades are free, about their pins. *Patlatilmis*: an exploded view in 18 steps. A limit mate is not a clearance
  check: the interference runs below are.
- **Deployed tip to tip:** 330.2000 mm.
- **Interference:** no overlap in *Acik* and *Katli_95*, every component included, hardware too; the 38 touches in each are
  the designed ones (seated hardware, roots in their bores, the stops) and include the two screw-nut touches: the thread is
  drawn as the screw's major-diameter cylinder in the nut's bore of the same diameter, so its engagement is a face touch with
  no volume, listed by name rather than exempted. Through the fold, both blades together, 0 to 89 deg by 1 deg and 90 to
  95.000 deg by 0.1 deg (141 steps, each angle read back): no overlap at any step; the pad touches its facet only at 95.000
  deg and the stop tail its wall only at 0 deg; no other touch; no pivot part, the screw's end included, touches its folding
  blade at any step. Motion between the steps is sampled, not continuous.
- **Fastener seating** (distances between faces): hub screws: head on washer, washer on the counterbore floor and nut on the
  trap ceiling 0.000 mm; nut flats parallel to the trap walls at 0.100 mm; screw end 1.30 mm beyond the nut. Pivots, both
  blades: head-side washer on its seat, head on washer and nut on washer 0.000 mm; the nut-side washer stands 0.150 mm off
  its seat by design (the sleeve is 0.15 mm longer than the knuckle, so the cheeks are not clamped); the screw's end 0.550
  mm beyond the nut face, as `clevis_kit.pivot_stack` gives.
- **Assembly and access** (OCC on the exported geometry): on both blades the pivot stack comes apart along its axis (nut and
  its washer toward the pressure side, screw, head-side washer and sleeve toward the suction side; 29 removal paths in all,
  none blocked or unresolved), the 1.5 mm key enters the screw's socket and a 5.5 mm nut driver (9.0 mm outer diameter
  assumed) reaches the nut, and the tongue leaves the clevis in its plane at 30 to 60 deg (deployed) and 90 to 135 deg
  (folded). Carried over from R13.2, not computed again: the straight moves of the upper half and both roots, the hub
  fasteners' paths and the 2.5 mm key (the same printed parts and hub hardware, byte-identical, at the same places; the
  changed pivot parts lie at the hinge, far outboard of every hub part).
- **Mass and inertia:** 47.639 g and 2.1370e-4 kg·m² deployed, 1.8939e-4 folded (the hub record's model: 47.638 g,
  2.1370e-4); 0.248 g less than R13.2's assembly, exactly the two stacks' envelope-to-real difference.
- **Surface check of the export:** the delivered print STEPs against the assembly's STEP export, at the root seats, pin
  holes, sliding faces and stops: at most 2.4e-5 mm; from the export back to the sources at most 8.2e-4 mm, at edge points
  only (SolidWorks' edge tolerance), with every face's interior within 1.6e-14 mm.
- **Reopen and delivery:** reopened with no error or warning, poses and mass unchanged. The owner-private Pack and Go folder
  (the assembly, its 21 parts with the suffix `_R13-3`, their STEP import sources, the assembly's STEP, views, a motion video
  and a Turkish note) was opened from a separate local copy with every other copy of its file names moved out of reach: no
  error or warning, every referenced file inside the folder, no problem after a full rebuild, the mate status of all five
  configurations unchanged. It is to be copied to a local disk before opening: from the WSL share SolidWorks took same-named
  parts from other folders. The video's frames were rendered by SolidWorks and encoded separately after SolidWorks failed to
  close the document (a SolidWorks error, recorded in the private record).
- **SolidWorks quirk:** a drag that starts exactly on a stop and heads outward overshoots one step (95.25 deg); a forced
  rebuild (Ctrl+Q) returns it to 95.000 deg. The model is saved in *Katlanir* at 30 deg, so a first drag starts inside.
- **STEP re-import, FAILED against an unchanged bound:** SolidWorks' volumes of the re-imported parts differ from the native
  ones by up to 9.19e-5 (bound 1e-5); OCC reads the exported STEP within 2.9e-6 of the source. The deviation is SolidWorks'
  volume integration on spline-surfaced bodies, not a geometry change (the R13 audit's 2.46e-5 has the same cause).

## 8. Corrections to the archived R13 record (left unchanged; see its `ERRATUM_20261210.md`)

1. **Root load:** the outer blade's mass at the hinge radius; the vector pull-out is a few per cent higher (section 3), and a
   lead-lag moment it lacked.
2. **First contact:** "with play the first contact may be inside the joint, not the pad (94.25 to 94.5 deg)" is wrong; it
   is the pad in every pose (section 4).
3. **Pressure-side open share:** `openings.json` gives 0.272 at nominal; measured at an absolute 0.002 mm mesh it is 0.1275.
   The survey's relative mesh tolerance sagged on the flat pressure skin. Suction (0.122) and through (0.029) shares hold;
   the displaced-pose shares were not re-run.
4. **Pivot orientation:** the R13 motion and hardware checks drew the screw head on -w; it is installed on +w. Re-run here.
5. **Hub:** 0.35 mm cover under the collar, airfoil cut at zero clearance (pitch contact at +-0.1 deg), washer beyond the rim,
   hub hardware missing from the mass and the native assembly; replaced by section 2.
6. **Blade print meshes:** R13's blade STLs (0.01 mm / 0.1 rad) lie up to 0.206 mm (inner) and 0.163 mm (outer) from a finer
   reference mesh of the solid (sampled two-way closest-triangle distance at every triangle's vertices, edge midpoints and
   centroid; p99 0.149 / 0.111 mm), on the blades' gently curved faces where the angular limit governs. R13B exports the same
   solids at 0.005 mm / 0.05 rad and slices those: sampled the same way at most 0.090 / 0.079 mm (p99 0.048 / 0.031 mm), no
   functional face beyond 0.05 mm; triangle centroids against the exact solid at most 0.040 / 0.044 mm. These are sample
   maxima, not a certified bound over the exact surface.

## 9. Limits and open items

- **Nothing physical:** no print, no bought hardware, no weighing or measuring; the Turkish measurement forms are blank.
- **Printed fits** (bore and root diameters, split gap, pitch play, collar axial play) are assumed within +-0.15 mm; the
  clamp, the pitch index and the gap window depend on them and are to be measured first.
- **Strength:** plain-section hand rows, centrifugal only, PLA allowables, factor 2; no aerodynamic load, fatigue, contact or
  structural solution; no ASA allowable or density. The shank row crosses 1 between 3000 and 4500 rpm; the joint's
  cheek-bearing row lies between 1 and 2 at 6000 rpm, with or without the pivot hardware's own force. **No row is a
  speed approval**: the crossing is not an operating limit and 3000 rpm is not qualified. A powered test needs a root
  revision or a verified analysis, a specified clamp preload and the motor interface.
- **No physical evidence:** no printed dimensions, no preload, no repeated folding (cycles, wear, play growth) and no ASA
  allowable.
- **Clamp preload:** not specified (snug, then read the split gap); the preload needed to keep both halves bearing rises with
  speed, and the printed floors under washer and nut limit it before the screw does.
- **Motor interface:** not designed (no shaft bore, no motor bolt pattern).
- **Hardware:** sizes read on 2026-12-11 from the makers' and the standards' tables, not from bought parts. The NBK
  SSH-M3-8 comes from one catalogue page: its tolerances, end form and mass at 8 mm were not found (ISO 4762's length limits
  and ISO 4753's incomplete-end bound are assumed). The sleeve's outside may lie anywhere from 4.2 to 4.8 mm by its drawing's
  general tolerance, against the printed 4.7 mm hole: an oversize sleeve does not fit, and one more than 0.20 mm smaller than
  the hole lets the outer blade float beyond the 0.19 mm the played motion covered and brings the washer's rim to the edge
  of its seat ring. Measure both first; the operator stops in either case. Nothing is bought, weighed or measured.
- **Profile continuity across the joint:** partial (section 5).
- **SolidWorks:** the re-import volume check stays failed (section 7); the delivered folder opens only from a local disk.
- **Print preparation:** section 6's open items; sag, roughness, adhesion and shrinkage cannot be read from G-code.
- **Earlier values:** R13's archived record and the commits before this one keep their values; the corrections are listed in
  section 8 and in the erratum.
