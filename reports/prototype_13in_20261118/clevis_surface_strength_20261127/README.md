# CT1 derivative for a smooth deployed surface and a stronger load path, 2026-11-27

Owner decision of this date: **a smooth deployed blade surface and structural strength are the priorities; fold
direction and travel are trade-offs.** This record develops CT1 (the revision of the engineer's clevis/tongue concept,
[previous record](../clevis_development_20261126/README.md)) accordingly, selects one derivative, **CT4**, and
prepares its short specimen. F1S-R1 stays the reference of the offset family.

**Physical qualification is false for everything here.** CT4 and CT1 have not been sliced, printed or tested.
Every number is geometry, a hand calculation with exploratory material values, a contact solution with the same
values, or a 2-D numerical polar. Speeds are reference cases; none is a limit or a permitted speed.

> **Corrections of 2026-11-27, later record** ([ct4_test_readiness_20261127](../ct4_test_readiness_20261127/README.md)).
> The text below is kept as issued; these points of it are superseded:
>
> 1. **Print axis of the tongue (§5, FE_NOTES.md).** The contact model took the layer direction from a constant that
>    fits CT1's flat tongue. The blended candidates' tongues are printed on edge, so their layers stack along the
>    chord (x), not along the pin (z). The tongue's across-layer stresses and every orthotropic run of the blended
>    candidates in this record are therefore misoriented. Isotropic displacements, contacts and principal stresses
>    stand. CT4 and CT1 are solved again with each body's own axis in the later record.
> 2. **Screening against one value (§5, §9).** A principal peak was compared with the 40 MPa in-plane value although
>    20 MPa is declared across the layers. The later record compares in-plane tension and across-layer tension each
>    with its own declared value.
> 3. **Steps checked with another pin (§9, the issued protocol).** The stop and pin-axis steps of the printed-pin
>    protocol were checked with steel-pin runs, and the 2.53 mm quoted for 1 N along the pin is the steel Ø5 value.
> 4. **Aerodynamics (§6).** "+68 %" is the section drag coefficient at one point, not rotor power. The "about 20 %"
>    strip estimate is the profile-power term only and is not a bound. "Below roughly 4000 RPM" is wrong: without
>    induction the joint station is at Re 60 000 below 3000 RPM. A cell that did not converge is not by itself
>    evidence of separation; the later record adds a solver-sensitivity study with boundary-layer output and a
>    rotor-level comparison.
> 5. **The issued CT4 kit is unchanged.** Its parts are valid; the protocol to follow is the updated package
>    `CT4_clevis_specimen_p2` (the same parts, protocol revision 2).

## 1. Decision

**Selected: CT4** (joint `3294b58688e6`, specimen kit `b18c479d89c6`). It keeps CT1's layout
(tongue in double shear between two cheeks, pin normal to the local chord plane, forward fold, tail stop pressed on by the
centrifugal load) and changes these things:

| Change | CT1 | CT4 | Why |
|---|---|---|---|
| Skin | flat cheek plates and a root block proud of the blade | cheeks and root cut from a smoothly thickened blade section | no step in the deployed surface |
| Tongue / cheeks at the pin | 2.4 / 1.6 mm | 2.4 / 1.8 mm | a blended cheek is a skin that follows the airfoil and thins away from the pin's chord line; the contact solutions put the highest stress in the cheeks, so the knuckle's extra thickness goes to them (§3, third round) |
| Pin and holes | Ø4.0 in Ø4.2 | Ø5 in Ø5.2 | bearing area, pin bending |
| Pin position aft of the quarter chord | 4.5 mm | 6 mm | seating lever against pin friction |
| Stop tail | ±12°, 3 mm reach | ±22°, 2 mm reach | wider: the higher seating moment loads its root more; shorter: its pocket is cut through the root where the blended section is thin, and a shorter tail needs a narrower pocket |

Gains and costs against CT1, each in its own configuration at the 6000 RPM reference case (centrifugal load only):

| Quantity | CT1 | CT4 | Change |
|---|---|---|---|
| Abrupt step at the knuckle, each surface | 1.29 mm | 0.00 mm | removed |
| Smooth deviation from the reference section, each surface | 0 | 1.85 mm over 66 mm of span | **cost**: not an unchanged airfoil |
| Largest thickness ratio | 11.6 % | 24.6 % | **cost** (§6) |
| Free fold, full rotor, nominal | 103.75° | 90.00° | **cost**: 13.75° of travel |
| Free fold with the joint's play | 102.25° (7 single perturbations) | 89.50° (39 combined poses) | |
| Folded circumscribed diameter | 235 mm | 238 mm | changed |
| Outer blade mass / centrifugal force | 4.04 g / 188 N | 4.46 g / 206 N | **cost**: +9 % load |
| Seating moment | 94 N·mm | 333 N·mm | ×3.5 |
| Seating lever e = M / P | 0.50 mm | 1.61 mm | ×3.2 |
| e against the pin's friction lever μ·r (μ = 0.2 / 0.3 / 0.4) | 1.25 / 0.83 / 0.63 | 3.22 / 2.14 / 1.61 | above 1 in every case |
| Stop force / tail root bending (hand) | 4.7 N / 5.1 MPa | 17.1 N / 5.3 MPa | |
| Tongue bearing (hand) | 19.6 MPa | 17.3 MPa | -12 % |
| Cheek bearing (hand) | 15.5 MPa | 12.1 MPa | -22 % |
| Pin bending (hand, steel pin) | 26.5 MPa | 15.7 MPa | -41 % |
| Lowest hand screening row | bearing_tongue, 6060 RPM | bearing_tongue, 6460 RPM | not limits |
| Contact FE, pull at its own reference force: σ1 at the side of the tongue hole | 28.8 MPa | 27.0 MPa | -6 % |
| Contact FE, pull at its own reference force: σ1 at the cheek hole edge | 22.0 MPa | 28.4 MPa | +29 % |
| Contact FE, pull at its own reference force: σ1 at the cheek root | 5.4 MPa | 13.2 MPa | +143 % |
| Contact FE, pull at its own reference force: σ1 at the roof edge of the stop pocket (sharp edge, mesh-bound) | 4.0 MPa | 29.9 MPa | +646 % |
| Contact FE, combined reference case (pull, seating moment, pin couple and the force along the pin together): highest tensile peak | 27.9 MPa at the side of the tongue hole | 28.1 MPa at the side of the tongue hole | |
| Contact FE, flap 0.5 N at the tab: tab deflection | 1.41 mm | 1.58 mm | |
| Contact FE screening: highest tensile peak of the reference cases against 40 MPa, SF 2 | 28.8 MPa at the side of the tongue hole (`pull188`) → 5000 RPM | 29.9 MPa at the edge of the slot and the stop pocket at the clevis root (thin skin) (`pull207`) → 4910 RPM | **not limits** (§5) |

Under the same external loads (200 N pin force, 100 N·mm pin couple, 100 N·mm stop moment; hand rows):

| Stress [MPa] | CT1 | CT4 |
|---|---|---|
| Pin shear / pin bending | 9.7 / 34.2 | 6.2 / 18.3 |
| Bearing, tongue / cheeks | 20.8 / 19.1 | 16.7 / 13.5 |
| Tongue net section / neck | 4.7 / 3.7 | 5.0 / 3.3 |
| Cheeks net section | 2.4 | 4.5 |
| Cheek root, couple by face contact (plate idealisation) | 9.7 | 14.5 |
| Stop tail root bending | 5.4 | 1.6 |

**What CT4 is and is not, stated plainly.** It is selected for the surface and for the seating margin, and it is the
strongest blended candidate the contact solutions found. It is **not stronger than CT1** in those solutions at the reference
case: its outer blade is 9 % heavier in centrifugal load, its cheeks are a skin with a net section of
45 mm² against the plates' 84 mm², and the stop tail's pocket is cut through the root where that skin is thin. Its
highest tensile peak is 29.9 MPa at the edge of the slot and the stop pocket at the clevis root (thin skin) (`pull207`) → 4910 RPM; CT1's is 28.8 MPa at the side of the tongue hole (`pull188`) → 5000 RPM. It also folds 14° less, and its thickened
sections cost drag in the 2-D polars (§6). What it gains over CT1 is no step in the deployed surface, a seating lever
3.2 times as long, and 41 % less pin bending. **The specimen is built to test exactly the doubtful part**: the
blended cheeks and the root over the pocket under a span-wise pull (§9).

If strength at the reference case outweighs the surface, **CT1 is the configuration with more margin in this
record**: level with CT4 at the governing peak (the difference between the two screening figures is smaller than the
mesh sensitivity of a sharp-edge peak) and well below it at the cheek holes and the root, with its 1.3 mm steps and
its marginal seating lever. The nearest plated alternative with the better seating is row P-65 in
§3 (a 1.53 mm step; no contact solution yet).

## 2. What was corrected in the previous record

- **Protocol-control defect** (`clevis_kit.classify`): every pull was compared with the metal-pin maximum, so a
  printed-pin record at 60 or 80 N carried no warning. Reproduced through the real parser and classifier, then fixed
  by changing the evidence model: record schema `/2` lists **load trials**, each with its pin type, nominal and
  measured diameter, force, lever and repeats, and each trial is judged against the step of its own pin. Unknown
  hardware is flagged and held to the printed-pin step. An over-limit trial stays in the record with its flag; it is
  not deleted and not relabelled. The archived CT1 kit keeps schema `/1`; above the printed-pin step its free-text
  pin cannot be confirmed, so such a record is always flagged. The 40 N printed-pin step itself remains an
  exploratory step from assumed material values, not a safe load.
- **"No flush fixed-axis joint can reach 140°"** was too broad. What the earlier search showed: within **672
  candidates** — pin normal to the chord plane, circular lap disc of at most 1.5 chords, straight parallel edges —
  none reaches 140° and stays seated. It did not cover tilted axes (a tilted axis is still fixed) or other lap
  contours. The travel law is a screening relation with those assumptions.
- **"The centrifugal force has no component along the pin"** was wrong for a tilted pin: the field Ω²(x, y, 0)
  has a chord-wise part, and the pin of CT1 is tilted toward the chord. About 1.9 N for CT1
  and 2.3 N for CT4 at 6000 RPM act along the pin (`pin_axial_force_n`). §5 traces where it goes.
- **"102.25° with play"** came from seven single perturbations, not a worst case. §4 uses the extreme poses the
  clearances allow together and says what that still does not prove.
- **The 5180 RPM figure** of CT1 was a linear extrapolation of one pull case with a zero-clearance pin. §5 replaces
  the model; no figure here is an operating limit either.

## 3. Bounded design study

`tools/study.py` → `candidates.json`. Every candidate is built as solids on the reference blade (13×5.5-class, pitch
unchanged) and gets: the surface report against the reference section, a fold sweep (2° steps, first contact refined
to 0.25°; a pose counts as clear only when the intersection is empty and a cut agrees), mass and the free body at
6000 RPM, the hand rows, the same rows under one matched load set, and the seating lever against pin friction.
First round: the skin, the stack, the pin position, the pin diameter, the lap radius, the tail. Second round: the
combination those pointed to and its neighbours. Third round, after the contact solutions: the stack and the stop
tail inside that combination's outer surface. All 23 rows are kept.

| Candidate | What it tests | Surface at the knuckle [mm] | Free fold | Outer mass | Centrifugal force | Seating moment | Lever e (÷ μ·r at μ 0.3) | Tongue bearing | Pin bending | Lowest hand row [RPM] |
|---|---|---|---|---|---|---|---|---|---|---|
| P-65 | plates with the thicker tongue: separates the stack from the skin | step 1.53 | 95.25° | 4.45 g | 204 N | 269 N·mm | 1.31 mm (2.18) | 17.1 MPa | 30.4 MPa | bearing_cheeks 6350 |
| **CT1** | reference: flat plates and a root block, 2.4 mm tongue, 1.6 mm cheeks, pin 4.5 mm aft | step 1.29 | 103.75° | 4.04 g | 188 N | 94 N·mm | 0.50 mm (0.83) | 19.6 MPa | 26.5 MPa | bearing_tongue 6060 |
| B-65 | thicker tongue, pin 1 mm further aft | smooth 1.77, t/c 24.0 % | 94.50° | 4.90 g | 224 N | 257 N·mm | 1.14 mm (1.90) | 18.8 MPa | 33.5 MPa | bearing_cheeks 6050 |
| B-65-p60 | pin 1.5 mm aft: more seating, less travel | smooth 1.85, t/c 24.5 % | 90.00° | 4.92 g | 226 N | 358 N·mm | 1.58 mm (2.63) | 18.9 MPa | 33.8 MPa | bearing_cheeks 6030 |
| B-65-t34 | same stack, more of it in the tongue | smooth 1.77, t/c 24.0 % | 94.25° | 5.24 g | 238 N | 267 N·mm | 1.12 mm (1.86) | 17.6 MPa | 35.5 MPa | bearing_cheeks 5470 |
| B-71 | thicker tongue and cheeks | smooth 2.08, t/c 26.2 % | 94.25° | 4.90 g | 224 N | 254 N·mm | 1.13 mm (1.88) | 18.8 MPa | 36.2 MPa | bearing_tongue 6190 |
| B-65-rim5 | thinner cheek rim: less thickening outboard | smooth 1.77, t/c 24.0 % | 94.50° | 4.81 g | 220 N | 250 N·mm | 1.13 mm (1.88) | 18.4 MPa | 32.9 MPa | bearing_cheeks 6110 |
| B-65-d5 | Ø5 pin in Ø5.2 holes | smooth 1.78, t/c 24.2 % | 94.50° | 4.87 g | 223 N | 257 N·mm | 1.15 mm (1.53) | 14.9 MPa | 17.1 MPa | bearing_cheeks 6780 |
| B-65-R17 | smaller lap disc: shorter zone, less travel | smooth 1.76, t/c 24.0 % | 84.50° | 4.83 g | 222 N | 261 N·mm | 1.17 mm (1.95) | 18.6 MPa | 33.2 MPa | bearing_cheeks 6080 |
| B-65-p50 | pin 0.5 mm aft: less seating, more travel | smooth 1.70, t/c 23.7 % | 98.75° | 4.88 g | 224 N | 159 N·mm | 0.71 mm (1.18) | 18.7 MPa | 33.4 MPa | bearing_cheeks 6060 |
| B-65-tail | wider and longer stop tail | smooth 1.77, t/c 24.0 % | 94.50° | 5.03 g | 229 N | 252 N·mm | 1.10 mm (1.83) | 19.1 MPa | 34.0 MPa | bearing_cheeks 6000 |
| B-61 | CT1's stack and pin inside a thickened section: the skin change alone | smooth 1.45, t/c 21.9 % | 103.00° | 4.30 g | 200 N | 66 N·mm | 0.33 mm (0.55) | 20.8 MPa | 28.3 MPa | bearing_tongue 5880 |
| CT2 | the combination: blended, 3.0 mm tongue, 1.5 mm cheeks, Ø5 pin, pin 6.0 mm aft, wider tail | smooth 1.85, t/c 24.6 % | 90.00° | 5.03 g | 229 N | 353 N·mm | 1.53 mm (2.04) | 15.3 MPa | 17.5 MPa | bearing_cheeks 6700 |
| CT2-p55 | pin 0.5 mm forward: more travel, less seating | smooth 1.78, t/c 24.2 % | 94.50° | 5.00 g | 228 N | 252 N·mm | 1.10 mm (1.47) | 15.2 MPa | 17.4 MPa | bearing_cheeks 6720 |
| CT2-d4 | Ø4 pin: isolates the pin diameter | smooth 1.85, t/c 24.5 % | 90.00° | 5.06 g | 230 N | 353 N·mm | 1.53 mm (2.54) | 19.3 MPa | 34.2 MPa | bearing_cheeks 5980 |
| CT2-z | shorter blends: less span affected, steeper change | smooth 1.85, t/c 24.6 % | 90.00° | 4.98 g | 226 N | 347 N·mm | 1.52 mm (2.03) | 15.2 MPa | 17.3 MPa | bearing_cheeks 6740 |
| CT2-c18 | thicker cheeks: stronger, thicker section | smooth 2.17, t/c 26.9 % | 90.00° | 5.03 g | 229 N | 350 N·mm | 1.52 mm (2.02) | 15.4 MPa | 18.9 MPa | bearing_tongue 6850 |
| CT2-t60 | thinner stack (6.0 mm): thinner section, less drag | smooth 1.58, t/c 22.8 % | 89.75° | 4.83 g | 221 N | 348 N·mm | 1.57 mm (2.09) | 15.9 MPa | 15.7 MPa | bearing_cheeks 6460 |
| CT2-t56 | thinner still (5.6 mm) | smooth 1.37, t/c 21.3 % | 90.00° | 4.61 g | 212 N | 342 N·mm | 1.60 mm (2.14) | 16.4 MPa | 14.2 MPa | bearing_cheeks 6330 |
| CT3-t26 | CT2's surface, 0.2 mm more cheek skin | smooth 1.85, t/c 24.6 % | 90.00° | 4.64 g | 213 N | 339 N·mm | 1.58 mm (2.11) | 16.5 MPa | 16.3 MPa | bearing_tongue 6610 |
| CT3 | CT2's surface, CT1's tongue thickness, 0.3 mm more cheek skin | smooth 1.85, t/c 24.6 % | 90.00° | 4.44 g | 205 N | 333 N·mm | 1.62 mm (2.15) | 17.2 MPa | 15.7 MPa | bearing_tongue 6470 |
| CT3-r2 | CT3 with a 2 mm tail reach: half the pocket width in the root | smooth 1.85, t/c 24.6 % | 90.00° | 4.37 g | 203 N | 337 N·mm | 1.65 mm (2.20) | 17.0 MPa | 15.6 MPa | bearing_tongue 6510 |
| **CT4** | CT3-r2 with a ±22° tail: a third more width at the tail root | smooth 1.85, t/c 24.6 % | 90.00° | 4.46 g | 206 N | 333 N·mm | 1.61 mm (2.14) | 17.3 MPa | 15.7 MPa | bearing_tongue 6460 |

![Candidates](candidates.png)

Reading, and the reason each direction was or was not taken:

- **Skin.** Blended: no abrupt step; the price is a smooth thickening and mass (B-61 against CT1). With CT1's pin
  position the added outboard mass *lowers* the seating lever (B-61), so the skin had to come with the pin moved aft.
- **Pin position.** Each 0.5 mm aft adds about 0.4 mm of seating lever and costs about 4° of travel (p50, B-65,
  p60). 6.0 mm gives a lever above twice the friction lever at μ = 0.3 with a Ø4 pin and still above it at μ = 0.4
  with a Ø5 pin.
- **Pin diameter.** Ø5 lowers tongue bearing by a fifth and halves pin bending; it raises the friction lever by a
  quarter, which the pin position pays for.
- **Stack.** More tongue for the same stack (t34) starves the cheeks; thicker cheeks (B-71, c18) are stronger but
  need a section of 26 to 27 % thickness; thinner stacks (t60, t56) need less section but bear harder. 3.0 / 1.5 with
  a Ø5 pin balances tongue and cheek **bearing in the hand rows**; the contact solutions overturned that balance
  (third round below).
- **Lap radius.** 17 mm shortens the zone by 3 mm and costs 10° of travel: not worth it.
- **Tail.** The wider, longer tail halves its root bending for 0.1 g.
- **Shorter blends** (z) save 6 mm of affected span and steepen the change; kept at the longer blends.

### Third round: what the contact solutions changed

CT2 (tongue 3.0, cheeks 1.5 mm, Ø5 pin 6.0 mm aft, wider tail) was the selection after two rounds of hand rows. Its
contact solutions (§5) then showed what those rows could not: a blended cheek is a skin whose thickness follows the
airfoil. It has its nominal thickness only on the pin's chord line and thins toward both edges, the hole sits near
the thin aft edge of the band in which the cheeks exist, and the stop tail's pocket is cut through the root exactly
where that skin is thinnest. CT2's highest stresses were at the cheek holes and at the pocket, not at the tongue
hole, and its screening figure fell below CT1's. **CT2 is rejected for that reason**; its solutions are kept in
`fe_ct2/`.

The third round keeps CT2's knuckle thickness, so the outer surface, the sections and the polars of §4 and §6 are
unchanged, and moves stack thickness from the tongue to the cheeks (CT3-t26, CT3). Two further candidates then
change the stop tail: a 2 mm reach halves the width of the pocket in the root (CT3-r2), and a ±22° tail gives the tail
root a third more width (CT4), because in the combined reference case the peak had moved to that root. Each was solved
with the same contact model, at its own reference loads:

| Joint | Tongue / cheek / tail reach [mm], tail half angle | Cheek net section [mm²] | Reference pin force [N] | σ1 side of the tongue hole | σ1 cheek hole edge | σ1 cheek root | σ1 roof edge of the stop pocket | Tail root σ1 at its seating moment | Tail root σ1, combined reference case | Flap 0.5 N: tab deflection [mm] | Flap 0.5 N: highest σ1 | Screening: highest tensile peak of the reference cases |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CT1 | 2.4 / 1.6 / 3, ±12° | 84 | 188 | 28.8 | 22.0 | 5.4 | 4.0 | 8.1 | 15.2 | 1.41 | 4.7 | 28.8 MPa, tongue_hole_side (`pull188`) → 5000 RPM |
| CT2 | 3 / 1.5 / 4, ±16° | 33 | 230 | 24.1 | 43.4 | 20.5 | 48.4 | 18.5 | 27.8 | 1.99 | 20.9 | 48.4 MPa, stop_wall (`pull230`) → 3860 RPM |
| CT3-t26 | 2.6 / 1.7 / 4, ±16° | 41 | 214 | 25.8 | 32.1 | 15.0 | 37.0 | 19.6 | 29.0 | 1.68 | 5.9 | 37.0 MPa, stop_wall (`pull214`) → 4410 RPM |
| CT3 | 2.4 / 1.8 / 4, ±16° | 45 | 206 | 27.4 | 28.0 | 13.1 | 39.0 | 21.4 | 30.9 | 1.54 | 5.6 | 39.0 MPa, stop_wall (`pull206`) → 4300 RPM |
| CT3-r2 | 2.4 / 1.8 / 2, ±16° | 45 | 204 | 26.1 | 27.7 | 12.5 | 19.9 | 20.8 | 32.4 | 1.57 | 4.7 | 32.4 MPa, tail_root (`combined_ref`) → 4720 RPM |
| CT4 | 2.4 / 1.8 / 2, ±22° | 45 | 207 | 27.0 | 28.4 | 13.2 | 29.9 | 13.8 | 28.1 | 1.58 | 5.7 | 29.9 MPa, stop_wall (`pull207`) → 4910 RPM |

Stresses in MPa, nodal peaks on the 0.6 mm contact mesh; a dash is a case that was not solved for that joint. The
peaks at the hole sides lie on smooth surfaces. Those at the pocket's roof and at the cheek root lie on sharp
re-entrant edges and are mesh-bound ([FE_NOTES.md](FE_NOTES.md)); they are compared between joints on the same mesh
and are a warning about that detail, not a section stress.

Not pursued, and why: a stop that needs no pocket in the root (a web between the cheeks that the tongue's edge meets:
on this blade the tongue's 11 mm tab already fills the cheek band on the trailing-edge side, so there is no room for
it without shrinking the tab that the first contact solution of the earlier record asked for; it is the next thing
to design if the pocket proves to be the weak place); another hinge radius (the earlier record's finalist at
82.5 mm needed a 22.6 mm lap disc for the same travel and changes the folded size and the outer mass; nothing in the
contact results points there); a local chord increase (it would keep the thickness ratio lower but changes the planform and
the pitch distribution the brief asks to preserve); a metal sleeve in the tongue (a Ø5 pin already gives the
bearing area of a Ø4 pin in a Ø5 sleeve, without a second fit); ribs on the cheeks (the blended root already puts
the full section behind them); tilting the hinge plane about the chord axis by about 1° to follow the twisted
section's middle (it would cut the needed thickening by about two points of thickness ratio; it changes the load
equations' frame and is the first thing to try next).

## 4. Surface

![Section overlays](section_overlay.png)

- The section is thickened about its camber line by a factor that follows the span (right column): ×1.00 at v = -36.8, ×1.94 at v = -20.8, ×1.93 at v = +0.0, ×2.06 at v = +5.6, ×1.79 at v = +18.8, ×1.00 at v = +28.8 mm
  from the hinge radius, with cosine blends. The trailing edge keeps its thickness (the scale fades over the last
  quarter of the chord). The pin, the root and the station past the hole each get the scale they need; they differ
  because the twisted section's middle drifts off the flat hinge plane along the span.
- Largest deviation from the reference surface: **1.85 mm each side**; largest thickness ratio
  **24.6 %** (reference 12 %); span affected 66 mm of the blade's
  150 mm; reference thickness at the pin 3.39 mm, knuckle 6.5 mm.
- **A smooth transition is not an unchanged airfoil.** The camber line, the chord and the pitch are unchanged; the
  thickness is not.
- What still interrupts the surface, in CT4 as in CT1: the slot's openings at the leading and trailing edge
  (the section is thinner than the slot there), the 0.25 mm and 0.3 mm gaps, a recess of
  0.65 mm beside the cheeks where they end, two flat seats of Ø10 mm, and the pin head
  (9 mm wide, 1.6 mm high) and the clip, which stand on those seats.

## 5. Contact solutions (ANSYS MAPDL)

`tools/fe_cases.py` (model, boundary-condition review, equilibrium over all constraints, mesh, friction and stepping
checks: [FE_NOTES.md](FE_NOTES.md)). What changed against the earlier model: the pin has its real clearance and its
real material; the tongue faces, the stop tail and the slot edges are contact surfaces with their gaps; the load is a
force vector at the load tab with no displacement constraint there; a run counts only when the solver converged and the
reaction force **and moment** over every constrained region balance the load within 1 %; a printed PLA pin and a
layer-direction sensitivity are separate cases. Materials are exploratory (PLA E = 3000 MPa, isotropic unless stated);
nothing is measured.

**CT1** (`fe_ct1/fe_cases.json`):

| Case | Pin | Material | Force (x, y, z) [N] | Mesh at contact | Status | Residual F / M | Tab displacement along the load | σ1 at the side of the tongue hole | Cheek root (σ1, loaded side) | Tail root σ1 | Pin bending |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pull80_zero_legacybc | steel Ø4.2 (radial clearance 0) | isotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.000 % | 0.0608 mm | 11.3 MPa | 2.0 MPa | 2.1 MPa | 11.8 MPa |
| stop94 | steel Ø4 (radial clearance 0.1) | isotropic | 2.3325, 0, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.005 % | 0.7325 mm | 0.9 MPa | 0.5 MPa | 8.1 MPa | 3.1 MPa |
| pull80_zero | steel Ø4.2 (radial clearance 0) | isotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.0621 mm | 11.7 MPa | 2.2 MPa | 2.1 MPa | 12.3 MPa |
| flap0p5 | steel Ø4 (radial clearance 0.1) | isotropic | 0, 0, 0.5 | 0.6 mm | converged, balanced | 0.000 % / 0.007 % | 1.4061 mm | — MPa | 4.7 MPa | 1.0 MPa | 0.0 MPa |
| pull80 | steel Ø4 (radial clearance 0.1) | isotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.2828 mm | 12.4 MPa | 2.4 MPa | 4.3 MPa | 28.6 MPa |
| stop242 | steel Ø4 (radial clearance 0.1) | isotropic | 6.005, 0, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.007 % | 0.9159 mm | 2.6 MPa | 1.3 MPa | 20.2 MPa | 7.2 MPa |
| flap1 | steel Ø4 (radial clearance 0.1) | isotropic | 0, 0, 1 | 0.6 mm | converged, balanced | 0.000 % / 0.012 % | 2.2597 mm | — MPa | 9.5 MPa | 2.2 MPa | 0.0 MPa |
| pull188 | steel Ø4 (radial clearance 0.1) | isotropic | 0, 188, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.3793 mm | 28.8 MPa | 5.4 MPa | 9.8 MPa | 47.5 MPa |
| flap2 | steel Ø4 (radial clearance 0.1) | isotropic | 0, 0, 2 | 0.6 mm | converged, balanced | 0.007 % / 0.019 % | 3.8008 mm | — MPa | 19.0 MPa | 5.8 MPa | 0.0 MPa |
| pla_pull40 | pla Ø3.8 (radial clearance 0.2) | isotropic | 0, 40, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.4566 mm | 6.5 MPa | 1.3 MPa | 2.8 MPa | 17.8 MPa |
| combined_ref | steel Ø4 (radial clearance 0.1) | isotropic | 2.3325, 188, 2.4707 | 0.6 mm | converged, balanced | 0.000 % / 0.002 % | 0.3785 mm | 27.9 MPa | 5.5 MPa | 15.2 MPa | 49.8 MPa |
| pull80_mu005 | steel Ø4 (radial clearance 0.1) | isotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.2835 mm | 12.0 MPa | 2.5 MPa | 3.5 MPa | 29.4 MPa |
| pull80_fine | steel Ø4 (radial clearance 0.1) | isotropic | 0, 80, 0 | 0.42 mm | converged, balanced | 0.000 % / 0.001 % | 0.2828 mm | 12.5 MPa | 2.4 MPa | 5.1 MPa | 28.3 MPa |
| pull80_mu04 | steel Ø4 (radial clearance 0.1) | isotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.2822 mm | 12.6 MPa | 2.3 MPa | 4.8 MPa | 26.4 MPa |
| pull80_ortho | steel Ø4 (radial clearance 0.1) | orthotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.2856 mm | 12.4 MPa | 2.3 MPa | 4.4 MPa | 28.5 MPa |

**CT4** (`fe_ct4/fe_cases.json`):

| Case | Pin | Material | Force (x, y, z) [N] | Mesh at contact | Status | Residual F / M | Tab displacement along the load | σ1 at the side of the tongue hole | Cheek root (σ1, loaded side) | Tail root σ1 | Pin bending |
|---|---|---|---|---|---|---|---|---|---|---|---|
| pull80 | steel Ø5 (radial clearance 0.1) | isotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.2850 mm | 10.5 MPa | 4.9 MPa | 6.2 MPa | 19.3 MPa |
| stop333 | steel Ø5 (radial clearance 0.1) | isotropic | 8.2713, 0, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.007 % | 0.9070 mm | 2.9 MPa | 2.7 MPa | 13.8 MPa | 8.2 MPa |
| pull207 | steel Ø5 (radial clearance 0.1) | isotropic | 0, 207.21, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.4015 mm | 27.0 MPa | 13.2 MPa | 15.7 MPa | 33.4 MPa |
| combined_ref | steel Ø5 (radial clearance 0.1) | isotropic | 8.2713, 207.21, 2.9022 | 0.6 mm | converged, balanced | 0.000 % / 0.002 % | 0.3938 mm | 28.1 MPa | 7.5 MPa | 28.1 MPa | 32.9 MPa |
| stop242 | steel Ø5 (radial clearance 0.1) | isotropic | 6.005, 0, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.006 % | 0.8301 mm | 2.0 MPa | 2.0 MPa | 10.1 MPa | 6.2 MPa |
| flap0p5 | steel Ø5 (radial clearance 0.1) | isotropic | 0, 0, 0.5 | 0.6 mm | converged, balanced | 0.000 % / 0.009 % | 1.5831 mm | — MPa | 3.8 MPa | 0.7 MPa | 0.0 MPa |
| pull80_smalldisp | steel Ø5 (radial clearance 0.1) | isotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.173 % | 0.2893 mm | 12.3 MPa | 5.2 MPa | 5.3 MPa | 21.4 MPa |
| flap1 | steel Ø5 (radial clearance 0.1) | isotropic | 0, 0, 1 | 0.6 mm | converged, balanced | 0.000 % / 0.013 % | 2.5289 mm | — MPa | 7.6 MPa | 1.7 MPa | 0.0 MPa |
| pla_pull40 | pla Ø4.8 (radial clearance 0.2) | isotropic | 0, 40, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.4550 mm | 5.4 MPa | 2.3 MPa | 3.5 MPa | 13.3 MPa |
| pull80_mu005 | steel Ø5 (radial clearance 0.1) | isotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.2860 mm | 10.3 MPa | 4.8 MPa | 5.5 MPa | 20.3 MPa |
| pull80_fine | steel Ø5 (radial clearance 0.1) | isotropic | 0, 80, 0 | 0.42 mm | converged, balanced | 0.000 % / 0.001 % | 0.2852 mm | 10.6 MPa | 5.0 MPa | 7.9 MPa | 19.4 MPa |
| pull80_mu04 | steel Ø5 (radial clearance 0.1) | isotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.2842 mm | 10.6 MPa | 5.0 MPa | 6.6 MPa | 18.3 MPa |
| flap2 | — | — | — | — | **no solution**: MAPDL logged: Solution not converged at time 1.025 (load step 2 substep 1). Run terminated. | — | — | — | — | — | — |
| stop242_fine | steel Ø5 (radial clearance 0.1) | isotropic | 6.005, 0, 0 | 0.42 mm | converged, balanced | 0.000 % / 0.006 % | 0.8300 mm | 2.0 MPa | 2.0 MPa | 12.3 MPa | 6.5 MPa |
| stop242_substeps3 | steel Ø5 (radial clearance 0.1) | isotropic | 6.005, 0, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.006 % | 0.8295 mm | 2.1 MPa | 2.0 MPa | 10.0 MPa | 6.2 MPa |
| pull80_ortho | steel Ø5 (radial clearance 0.1) | orthotropic | 0, 80, 0 | 0.6 mm | converged, balanced | 0.000 % / 0.001 % | 0.2881 mm | 10.4 MPa | 5.0 MPa | 6.0 MPa | 19.1 MPa |

Same kind of load on both (steel pin with its clearance, isotropic):

| Quantity | CT1 | CT4 |
|---|---|---|
| Pull 80 N: tab displacement [mm] | 0.2828 | 0.2850 |
| Pull 80 N: σ1 at the side of the tongue hole [MPa] | 12.4 | 10.5 |
| Pull 80 N: σ1 at the cheek hole edge [MPa] | 10.0 | 11.4 |
| Pull 80 N: σ1 at the roof edge of the stop pocket [MPa] | 1.7 | 12.4 |
| Flap 0.5 N at the tab: tab displacement [mm] | 1.406 | 1.583 |
| Flap 2 N at the tab: tab displacement [mm] | 3.801 | — |
| Flap 2 N: highest σ1 in the clevis part [MPa] | 19.0 | — |

**Screening from the contact solutions** (`clevis_kit.fe_screening`): the highest tensile principal stress of the pull
at the joint's own reference pin force and of the combined reference case, **in whichever zone it lies**, against the
in-plane exploratory allowable of 40 MPa with safety factor 2, scaled with the speed squared. CT1: 28.8 MPa at the side of the tongue hole (`pull188`) → 5000 RPM.
CT4: 29.9 MPa at the edge of the slot and the stop pocket at the clevis root (thin skin) (`pull207`) → 4910 RPM. The earlier record looked at the tongue hole only and used a pin without clearance (5180 RPM); that
figure is withdrawn. **None of these is an operating limit**: they are nodal peaks with assumed material values, and a
peak on a sharp edge grows with the mesh.

What the model still does not include: measured material data, plasticity, creep, layer anisotropy beyond one
sensitivity case, the full blade (the specimen stub is loaded with the full blade's resultants at the tab, which adds
shear of M / lever at the pin, about 1 % of the pull), fatigue, and the real printed surface.

## 6. Aerodynamics of the thickened zone

`tools/aero_zone.py` → `aero_zone.json`: the reference section and the thickened sections of the joint station
through the project's pinned XFOIL route (same settings as `pyfoldable.prototype.aero`), at Mach 0.15.

| Thickness scale | Thickness ratio | Re 60 000, α = 4° | Re 90 000, α = 4° | Re 115 000, α = 4° |
|---|---|---|---|---|
| ×1.00 | 12.0 % | cl 0.74, cd 0.0256 (9/9 angles) | cl 0.73, cd 0.0195 (9/9 angles) | cl 0.73, cd 0.0171 (9/9 angles) |
| ×1.25 | 15.0 % | cl 0.73, cd 0.0290 (9/9 angles) | cl 0.73, cd 0.0210 (9/9 angles) | cl 0.73, cd 0.0183 (9/9 angles) |
| ×1.50 | 18.0 % | cl 0.69, cd 0.0336 (9/9 angles) | cl 0.72, cd 0.0231 (9/9 angles) | cl 0.72, cd 0.0198 (9/9 angles) |
| ×1.75 | 21.0 % | cl 0.62, cd 0.0438 (5/9 angles) | cl 0.77, cd 0.0265 (9/9 angles) | cl 0.78, cd 0.0225 (9/9 angles) |
| ×2.06 | 24.6 % | **not converged at 4°** (8/9 angles) | cl 0.74, cd 0.0327 (7/9 angles) | cl 0.68, cd 0.0267 (9/9 angles) |

![Section polars](aero_zone.png)

- At Re 90 000 the lift at 4° is kept; the profile drag rises with thickness, steeply beyond about 21 %.
- At Re 60 000 the thickest sections do not stay attached in the 2-D solution (cells missing or lift collapsed). The
  route is valid for attached flow only, so below roughly 4000 RPM at this station the thick zone is **outside the
  validated range**, and its behaviour there is unknown.
- A strip estimate with the Re 90 000 values (profile power ∝ ∫ cd·c·r³ dr over the blade, reference cd constant):
  the thickened zone adds about **20 %** to the rotor's profile power.
  This is a rough bound on one term, not a rotor result: induced power, the 3-D flow between thick and thin sections,
  the slot, the gaps and the hardware are not in it.
- CT1's plates keep the reference section but put 1.3 mm steps and a root block in the flow. That flow is not
  resolved by any tool here, so the two skins cannot be ranked aerodynamically from this record.

## 7. Seating and its sensitivity

The centrifugal moment that presses the blade on its stop is M; the pin force is P. Both scale with the speed squared,
so the **lever e = M / P** does not depend on the speed. Pin friction resists the last motion onto the stop with a
torque of about μ·P·r, i.e. a lever μ·r. With e below μ·r the centrifugal load alone cannot be relied on to seat the
blade; it may stay a little short of the stop until something else (drag, vibration) moves it.

- CT1: e = 0.50 mm against μ·r = 0.4 / 0.6 / 0.8 mm (μ = 0.2 / 0.3 / 0.4, Ø4 pin): marginal to insufficient.
- CT4: e = 1.61 mm against μ·r = 0.5 / 0.75 / 1.0 mm (Ø5 pin): above in each case.
- Pin position: about 173 N·mm per mm at 6000 RPM (law, previous record). CT4's seating moment of 333 N·mm
  is a margin of about 1.9 mm of pin position (CT1: 0.54 mm).
- Aerodynamic resultants on the outer blade as parameters (no thrust or drag is declared): thrust 1 N, drag 0 N → seating 327 N·mm, pin couple 45 N·mm; thrust 3 N, drag 0 N → seating 315 N·mm, pin couple 93 N·mm; thrust 0 N, drag 0.6 N → seating 348 N·mm, pin couple 27 N·mm; thrust 3 N, drag 0.6 N → seating 329 N·mm, pin couple 96 N·mm.
- Mass: a heavier or lighter outer blade scales M and P together, so e does not change with the mass itself. It
  changes with the chord-wise position of the outer blade's centre of mass: 1 mm of that is worth 1 mm of pin
  position. A printed blade whose infill or wall pattern shifts the centre of mass by a few tenths of a millimetre
  uses most of CT1's 0.54 mm margin and a small part of CT4's.
- μ is not measured for a printed or a steel pin in printed holes; the three values span what is plausible.

## 8. Fold verification of CT4

`tools/selected.py`. Full blade solids; a pose is clear only when the intersection is empty and a cut agrees.

- **Own inner blade**, 1° steps, first contact refined to 0.25°: clear from 0° to **90.00°**, first
  contact at 91°; no unresolved pose; overlap when open 0 mm³.
- **Stop engagement** is kept apart from interference: 1° backward the overlap sits at 19.7 mm
  from the pin at 247° (the tail on its wall; the flank is at 248°).
- **Hub and the opposite inner blade**, 5° steps to the limit: no overlap and no unresolved pose.
- **Combined play.** Axial float and rocking share the axial gap, so their maxima cannot be added:
  `clevis.admissible_play` scales each of the 26 sign combinations of (axial float, rocking about the chord axis,
  rocking about the span axis) to the boundary of what the gap allows, and adds the pin's radial float in four
  directions, alone and with rocking: 39 poses. The gap is held over every point of the tongue that
  comes under a cheek **anywhere in the fold** (`play_footprint`): open, a blended cheek covers the tongue only
  inside its band, and folding turns the tongue's trailing-edge side under it. A pose bounded on the open footprint
  alone overlapped along the path; that was the unresolved finding of the first run and is fixed with a test. For each, the fold limit is found on the blade bodies in 0.5°
  steps: lowest **89.50°** (pose "w-1 rx-1 ry+1"), nominal 90.00°; unresolved or still blocked: none.
  This samples the extreme poses of the admissible set; it is **not a proof of the global minimum** over all poses.
- **Stop contact is not interference.** Open, the stop tail bears on its wall with no gap, by design. Play that
  pushes the tail toward the wall is taken by the stop and would show as an overlap at exactly 0°; the nominal open
  pose (overlap 0) and the stop engagement are reported above, and the played poses are checked from 1° on.
- **The assembled joint along the fold path** (tongue, tab and tail included, with the pin and the clip; angles
  1, 15, 30, 45, 60, 75, 88°; 15 poses with the hardware, 12 radial-float poses):
  no blocking overlap and no unresolved pose.
- **Specimen and rotor are different predictions.** The short specimen clears to 99.75°;
  the full rotor to 90.00°. The specimen has a print flat cut along its fold-side edge, which is
  the edge that closes the fold on the rotor. A specimen that folds to its own limit says nothing about the rotor's.
- Folded, at the limit: circumscribed diameter 238 mm, width 132 mm (law);
  deployed 330.2 mm.

## 9. Specimen and experiment

Package: [`../CT4_clevis_specimen/`](../CT4_clevis_specimen/) (`tools/make_kit.py CT4`), Turkish, self-contained,
kit `b18c479d89c6`. **It was not sent to anyone.** CT1's package stays as issued.

- Two parts with 12 and 14 mm of blade either side of the knuckle, a clamp block on the clevis part and a load tab on
  the tongue part, both clear of the cheeks, the tongue and the stop. **Both parts print standing on a flat cut 1.5 mm
  into the fold-side edge** (specimen only): the thickened section has no face to lie on, and cutting the tongue part
  flat at the tongue's lower face removed the lower half of the outer blade's root, which is part of the load path.
- Printed pins Ø4.7 / 4.8 / 4.9 (0 / 1 / 2 notches), two clips. A Ø5 metal pin is
  optional and needed only for the two higher pull steps.
- Slicing is **pending**: no slicer is installed here. The guide lists what to check in the preview (hole roofs of
  the horizontal holes, the two thin cheeks with the empty slot, the standing tongue plate and its brim).

What the experiment is built to tell apart:

| Hypothesis | Observable | Model value |
|---|---|---|
| The fit permits assembly and folding with controlled play | which pin enters; end play by feeler gauge; free play at the tab, before and after 50 cycles | end play 0.50 mm; free play at the tab 1.09 mm (slot gap only) |
| The stop stays seated | stop loads 1 → 2 → 4 → 6 N hung at the tab (242 N·mm at the largest; reference seating 333 N·mm) | tail root bending at the largest step 3.9 MPa |
| Stiffness and contact onset agree with the model | load along the pin 0.25 → 0.5 → 1 N by hung weights (the largest is the largest this joint's contact model solved and carries with the safety factor; 2 N did not converge for it; CT1's kit goes to 2 N), tab deflection against a reference block (millimetre scale: resolvable with a caliper), three repeats; the knee is the contact onset | FE: 2.53 mm at 1.0 N |
| The blended cheeks and the root over the stop pocket carry the pull | after every pull step, both faces: whitening or a hairline crack at the cheek hole edges and at the pocket's roof (the thin skin beside the tail, trailing-edge side); the residual length | contact FE at the largest pull step: 13.6 MPa at the edge of the slot and the stop pocket at the clevis root (thin skin), 68 % of the allowable with SF 2 |
| The load path survives the pull without damage | pull 20 → 40 N with a printed pin, 60 → 80 N only with the metal pin; **residual** length after unloading | the tab moves 0.29 mm at 80 N in the contact solution, most of it the pin's clearance being taken up (the pin starts centred): that depends on where the pin starts, so it is not the observable; the residual length after unloading is |

Whether the geometry lowers compliance or damage **against CT1** cannot be read from one specimen. The contact
solutions give the expectation (1.41 mm for CT1 and 1.58 mm for CT4 at the tab under 0.5 N along the
pin; peaks as in §5). A measured comparison needs CT1's own kit printed with the same settings; its package is
unchanged and can be printed alongside. The recommended first print is CT4 alone.

Each load trial is one record row with its pin. The model checks the largest step of each test before a package is
written and refuses the package otherwise:

| Largest step | Governing hand row | Stress | Share of the allowable with SF 2 |
|---|---|---|---|
| çekme 40 N, basılı pim Ø4.7 | Basılı pim eğilmesi (katmanlar arası) | 3.4 MPa | 34 % |
| çekme 80 N, metal pim | Yatak basıncı (dil) | 6.7 MPa | 33 % |
| stop 6 N | Stop kuyruğu kök eğilmesi | 3.9 MPa | 19 % |
| pim eksenine paralel 1 N | Yanak kökü (çekme + yüz temasıyla eğilme) | 4.6 MPa | 23 % |

The joint's own contact solutions at the same largest steps (a step they do not carry also stops the package; an
unsolved step is shown as such in the protocol):

| Largest step | Run | Highest tensile peak | Share of the allowable with SF 2 |
|---|---|---|---|
| çekme 80 N, metal pim | `pull80_fine` | 13.6 MPa at the edge of the slot and the stop pocket at the clevis root (thin skin) | 68 % |
| çekme 40 N, basılı pim | `pla_pull40` | 6.3 MPa at the edge of the slot and the stop pocket at the clevis root (thin skin) | 31 % |
| stop 6 N | `stop242_fine` | 12.3 MPa at the stop tail root | 61 % |
| pim eksenine paralel 1 N | `flap1` | 11.2 MPa at the edge of the slot and the stop pocket at the clevis root (thin skin) | 56 % |

The largest pull is 39 % of the 6000 RPM reference pin force: the test does not reach the reference
load. A broken printed pin is recorded as the pin's result, not the joint's. Hand fit and static load are covered;
fatigue and spin are not, and the specimen must not be spun. Fold threshold of the specimen: 94° (its own
sweep less 5°).

## 10. Application, tests, review

- *Prototip → Çatal–dil mafsalı*: four views with separate identities: CT4 (default), CT1, the engineer's original,
  and the comparison. Each kit shows only its own study and contact solutions; a foreign or missing file gives a
  notice, not numbers. Load trials are shown one row each with their status; failed or unbalanced FE cases stay in the
  table, each with its highest tensile peak and where it lies. The comparison shows the hand rows and, for CT1 and
  CT4, the screening from the same contact model; the page says that CT4 is selected for the surface and the
  seating and is not stronger than CT1 at the reference load.
- Tests: `tests/prototype/test_clevis.py`, `tests/ui/test_prototype_ui.py`.

## 11. Operating inputs that would change the choice

| Missing input | What it would decide |
|---|---|
| Thrust and drag carried by the outer blade | whether the flap softness and the cheek roots are adequate (§5 flap cases are per newton, not per operating point) |
| Maximum speed and duty cycle | whether bearing and the lug peak have margin, and whether creep of PLA under a steady pin load matters |
| Lowest operating speed | whether the thick zone works below Re ≈ 60 000 (§6); if it must, a thinner stack or plates |
| Confirmed fold requirement | whether 90° forward is enough; more travel costs seating (§3) |
| Measured pin and hole sizes, friction, material stiffness and strength | every clearance, fit, friction and stress figure here |
| The operator's nozzle, plate and settings | printability of the standing parts and the horizontal holes |

## 12. Files and commands

| File | Content |
|---|---|
| `candidates.json`, `candidates.png` | every candidate with its sweep, loads, rows, surface and seating |
| `clevis_study.json` | CT4: sweeps, rotor, play poses and limits, path check, specimen sweep, loads, sensitivities, comparison; and CT2's block as the rejected first selection |
| `aero_zone.json`, `aero_zone.png` | section polars of the thickened zone |
| `section_overlay.png` | sections against the reference blade |
| `fe_ct4/` | hinge-frame STEP of the two parts, `fe_geometry.json`, `fe_cases.json` (settings, command text, equilibrium, contacts, stresses per run) |
| `fe_ct1/`, `fe_ct2/`, `fe_ct3-t26/`, `fe_ct3/`, `fe_ct3-r2/` | `fe_geometry.json` and `fe_cases.json` of CT1 and of the joints that were not selected, CT2 included. Their STEP files are not committed: `tools/fe_geometry.py <name>` writes them again, and CT1's are those of `../clevis_development_20261126/fe/` |
| `FE_NOTES.md` | the contact model, its checks and its limits |
| `tools/` | `study.py`, `selected.py`, `aero_zone.py`, `fe_geometry.py`, `fe_cases.py`, `fe_notes.py`, `make_kit.py`, `figures.py`, `report.py` |
| `NOTES.md` | working log and commands |
