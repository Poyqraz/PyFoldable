# Printable 13-inch segmented propeller — first physical prototype

Status: assembly and mechanism prototype (fit, motion, stops, play, mass properties). It is not qualified for
powered operation: physical qualification is false, maximum speed, motor and thrust are not supplied, and the
printed-material values are exploratory.

Code: `pyfoldable/prototype/` (manufacturing geometry, optional `[cad]` extra: build123d 0.9.1 on OpenCASCADE).
App: research app → *Prototip*. Outputs: `reports/prototype_13in_20261118/`.

## Owner design intent (2026-11-18)

- Deployed diameter 13 in = 330.2 mm. The proximal segment is longer than the distal (joint plane r_j = 99 mm:
  proximal 84 mm from the hub, distal 66.1 mm).
- One lug per segment and one common pin parallel to the shaft. The distal folds backward (toward the trailing
  edge, opposite the rotation) in the rotor plane.
- An axial offset lets the segments pass above and below each other. Initial target 5–6 mm, to be evaluated
  against the solids. The 30 mm offset of the 800 mm demonstration is not carried over.
- This supersedes the earlier out-of-plane interpretation. The existing code (display loft, coupled model, fold
  cycle) already used a shaft-parallel pin through the quarter-chord line, so the frames agree.

## Three geometry roles

| Role | Module | What it is |
|---|---|---|
| Display mesh | `visualization/blade_surface.py` | Lofted triangles for plots; no joint design |
| Mechanical model | `dynamics/fold_cycle.py` | Rigid distal about the pin with a scalar CG distance |
| Manufacturing geometry | `prototype/` | B-rep solids, assembly, STEP/STL/3MF |

The prototype feeds the mechanical model through `mass.fold_mechanism_equivalent`: mass, CG distance, inertia about
the pin direction, the e_t–e_z product and the lug mid-plane offset. Fold-cycle v1 puts the CG on the span line
through the pin. It cannot represent the chordwise CG offset, which `prototype/loads.py` therefore treats separately.

## Frame, reference planes, offset

Blade-1 frame: x is chordwise (leading edge at −x; it leads in rotation +Ω about +z), y is spanwise, z is along the
shaft (+z is the thrust side for positive twist). Lengths are in mm.

- **Plane A** (z = 0): the proximal reference plane through the quarter-chord line of the proximal sections.
- **Plane B** (z = δ): the distal reference plane through the quarter-chord line of the distal sections.
- **Axial offset** δ = z_B − z_A. It is a rigid translation along the pin and adds no angular degree of freedom.
  The deployed blade therefore has a step δ at the joint.
- **Lug stack:** proximal lug [z_i − g/2 − t_p, z_i − g/2], distal lug [z_i + g/2, z_i + g/2 + t_d], with the
  interface plane z_i = δ/2 by default.
- Pin diameter, lug thicknesses t_p and t_d, the running gap g and the total stack t_p + g + t_d are separate
  inputs. The lug mid-plane distance (t_p + t_d)/2 + g is derived from them.

## Joint design (one design, all features)

- **Lugs:** each segment carries one boss of radius R_b about the pin, in its own band, with 0.4 mm edge rounds.
  The bosses are fused to the bodies.
  - By default the lugs are full depth: each spans from its blade's far surface over the boss disk to the lug
    interface. Lug thickness therefore grows with the offset: more mass, a lower bearing stress, and a more
    eccentric load path.
  - Explicit thinner lugs are allowed. The check flags any lug that engages less than 60 % of its blade section
    (a thin, eccentric neck). The first independent review of an earlier draft found exactly this at δ = 9.5 mm
    with 4 mm lugs.
- **Swept reliefs:** inside R_b + c_r, the proximal is cut away above its band and the distal below its band.
  Either boss therefore turns over the other through the whole travel.
- **Spot faces:** these clear the washers, the pin head and the E-clip.
- **Pin set:** ISO 2341-A Ø3 clevis pin (head Ø5×1), two DIN 433 3.2 washers and a DIN 6799 size 2.3 E-clip in a
  turned groove. The groove position follows from the stack (see `hardware_list.csv`).
- **Hole:** pin Ø plus the diametral clearance, with 0.4 mm entry chamfers. The clearance is calibrated with the
  hole coupon.
- **Printable sections:** the catalog profile with its trailing edge thickened to 0.8 mm from 50 % chord. This is a
  new section identity (`NACA2412-te0.80mm-x0.50`; see *Aerodynamic evidence*).

### Where the open stop has to be

Centrifugal force seats the distal against forward rotation when its CG lies aft of the radial line through the
pin. For a pin near the quarter chord this holds: the CG is 3.9 mm aft in the default design. The open stop must
therefore block forward rotation (+θ) and leave the backward fold (−θ) free.

For a rotation about the pin, a point at angle α measured from the pin moves along that circle:

- Points ahead of the pin on the joint plane (α ≈ 180°) move inboard on forward rotation. On a backward fold they
  sweep only the outboard half-plane.
- Every other point either moves away from the proximal on forward rotation, or its circle crosses the proximal
  on the backward fold.

The only rigid stop that blocks forward rotation without blocking the fold is therefore a contact ahead of the pin
on the joint plane. The design uses a **stop nose** on the distal root that reaches down into the proximal band and
seats flat on a **stop pad** of the proximal. The seat is a flat face pair with a spanwise normal. Under forward
rotation the nose moves straight inboard onto the pad. A rear stop or hook was rejected because it would block the
backward fold.

Near 180° the nose returns over the proximal and meets it. **The nose doubles as the folded stop.** With a 4 mm nose
that happens at about 144° for offsets up to about 10 mm. A shallower nose folds further, but its root bending then
governs the strength (2 mm nose: about 2050 RPM at SF 2).

### Required offset: a limit of the blade shape, not of the mechanism

A backward fold about a pin near the quarter chord carries every distal point through the direction straight
inboard of the pin, so the whole distal must pass above (δ > 0) or below the proximal.

**The governing contact.** Beyond about 105–110° of fold, the distal trailing-edge root passes over the proximal
leading-edge region about one chord inboard of the pin. In the CAD sweep, this point lies about 22 mm from the pin,
near y ≈ 77 mm. Positive twist lifts the leading edge, so:

- the trailing edge is the lowest edge of the upper segment, at z_B − 0.75 c sin β;
- the leading edge is the highest edge of the lower segment, at +0.25 c sin β.

The offset must therefore clear the **whole** vertical extent of the sections near the joint. Half of it is not
enough; an earlier version of this note said half, and that was wrong. The budget, checked against every swept
variant in `reports/prototype_13in_20261118/study/offset_study.csv`:

    δ_req ≈ H_j + c_b + r        H_j = vertical extent of the joint section ≈ c_j sin β_j + t_j cos β_j

Here c_b is the required body clearance (0.5 mm). The residual r is a few tenths of a millimetre, because the
proximal section one chord inboard is taller. Split into two parts:

- **mechanism floor**, t_j cos β_j + c_b plus the joint play: what this topology needs even for a flat blade.
  It is about 4.1 mm with the 3.7 mm thick printable NACA2412 section at the joint. The flat-blade variant
  (twist 0) confirms it in CAD: 4.1 mm for a 140° fold, with a blade term of about 0.
- **blade term**, c_j sin β_j + r: set by the chord and pitch near the joint. On the template planform (30.4 mm
  chord, 17° at r_j, 7.5 in local pitch) it is about 7 mm, which gives 11.2 mm. The 5–6 mm target is therefore a
  limit of the template blade, not of the one-lug, one-pin mechanism.

**What does not help:**

- **Pin chordwise position.** The crossing happens for any pin ahead of mid-chord. Moving the pin 3 mm aft lowers
  the requirement by only about 0.2 mm, but the centrifugal seating moment at 6000 RPM falls from about 600 to
  33 N·mm. At 6 mm aft the distal no longer seats. Moving the pin forward leaves no room for the stop ahead of the
  relief ring. The pin stays at the quarter chord.
- **A narrow hinge-zone change** (±30 mm). The proximal section about one chord inboard keeps its height.
- **An asymmetric zone with a short outboard side.** At 120–140° the distal sections 20–45 mm from the joint also
  cross the proximal.

**What does help:**

- **Lower pitch over the crossing region, on both sides of the joint.** On a 13×5.5-class blade (twist ×0.86), a
  ±45 mm cosine-blended zone with chord ×0.85 and twist ×0.45 brings the 140° requirement to 5.9 mm (5.2 mm for
  90°). This is candidate E, set at δ = 6.0 mm. The cost is the local pitch: about 2.8 in at the joint, rising to about 4.1 in at 0.75R.
  The aerodynamic screening ([prototype_13in_aero.md](prototype_13in_aero.md)) puts a number on it. It uses real
  XFOIL polars of the printable sections and BEM, for the blade shape only; the joint step is unresolved:
  - fail-closed, at J = 0.2 E gives 40–48 % less thrust than the unmodified 13×5.5-class blade, for 40–43 % less
    power;
  - at J = 0.3 E gives 58–71 % less thrust;
  - static (diagnostic tier), E needs about ×1.18 the RPM and ×1.07 the power for the same thrust.
- **A shorter required fold.** The offset needed at each fold is plotted per candidate in
  `study/alignment_envelope_*.png`.
- **A larger joint radius.** At r_j = 110 mm the template blade needs 9.3 mm, at the cost of a larger folded
  radius.

**Joint play** adds about 1.0–1.2 mm at 140° with the worst-case model (φ = 3.1°), and up to 3 mm near 180°. The measured play from the fit pair replaces
that model; see *Measurement prototype*.

## Method

- **Full-travel clearance (`checks.sweep`):**
  - Both solids are tessellated at 0.05 mm and rasterised on a 0.25 mm grid. The proximal gives its top surface
    (dilated by one cell, which is conservative) and the distal gives its bottom surface.
  - For every degree of fold, the vertical gap is evaluated between the turned distal columns and the proximal.
  - Because the segments pass above and below each other, the vertical gap is the relevant clearance, and its
    deficit is directly the extra offset needed.
  - The rotation-invariant joint ring (relief radius + 0.5 mm) and the stop seat below 2° are designed contacts.
    They are checked with exact OpenCASCADE distances at fold 0 (seat contact, pin radial play 0.1 mm, washers on
    their faces) and at 2° off the stop (0.21 mm).
  - Exact distances also confirm the governing angle: an exact distance of 0 wherever the grid shows
    interference, and a positive exact distance below the vertical gap where it shows clearance (tests).
- **Coverage limits of the sweep:**
  - Only blade 1 and its hub sector are checked. The folded distal stays on its own side of the hub for two blades;
    more blades need a check against the neighbour.
  - 0–2° is covered by the exact checks only.
  - The open-stop seat has zero nominal clearance between separately printed faces. The as-printed open angle
    varies by about ±0.7° at an 8 mm lever and must be measured.
  - v1 accepts δ > 0 only: the distal passes above, on the thrust side.
- **Joint play:** the distal can rock about an in-plane axis by φ = min(c_h/t_d + c_h/t_p, g/R_b), and slide along
  the pin by g. The worst-case gap at distance s from the pin is the gap minus g minus φ·s. The default joint
  (c_h 0.2, g 0.3, R_b 5.5) gives φ = 3.1° and a 3.9 mm droop at the tip. This is a significant result for the
  print: tighten g and the hole fit after the coupon test.

  This model is a worst case: it adds the axial float to the full tilt. When a fit record is applied, the measured a
  and φ replace it, and the page and summary name the source.
- **Solid construction robustness (this revision):**
  - The loft sections are evenly spaced, about 4 mm apart. Irregular station-plus-grid spacing with steep twist
    gradients made OpenCASCADE booleans with the bosses return an empty intersection.
  - Full-depth lug faces stand 0.2 mm proud of the blade's extreme point. A face tangent to the blade surface did
    not fuse.
  - In both failures the separate-body check (one valid solid per part) stopped the build; nothing was exported.
  - Candidates A–D were generated before this change at commit `8dac1dc`. Regenerating them now gives slightly
    different solids, with lugs 0.2 mm thicker.
- **Mass properties (`mass`):**
  - Solid volume, CG and inertia tensor from OCC (GProp), with a declared print model:
    m = ρ (V_shell + f (V − V_shell)), where V_shell = min(V, A·w). The thin blades are all perimeter walls, so
    infill does not affect them.
  - Steel hardware is included. Printed parts must be weighed to replace these estimates.
- **Loads (`loads`):**
  - Rotating-frame equilibrium of the distal on its stop: the centrifugal field Ω²(x, y, 0)dm with first and
    second mass moments, optional thrust/drag, the stop force (fixed by the z-moment, since the pin carries no
    moment about its axis) and the pin/lug-stack resultant (force plus the in-plane couple from the offset path).
  - Hinge-local components follow the fold-cycle convention.
- **Strength (`strength`):** single-lug, single-shear checks, not the clevis–tang formulas:
  - pin shear;
  - pin bending P·a/2;
  - lug edge bearing including half the couple;
  - net section and shear-out;
  - stop seat pressure and nose root bending;
  - an **FE plane-stress peak** at the hole edge (`lug_fea`).
  
  The FE uses Q9 elements and a frictionless cosine pin bearing. It is verified with a patch test, against Kirsch
  (Heywood W/d = 10 within 0.62 %), and by convergence (0.09 %). The FE gives an in-plane peak about 4× the
  net-section average: the hand net-section value alone is not conservative.
  
  All centrifugal stresses scale with Ω², so each check reports the speed at which it reaches allowable/SF.

## Results

See `reports/prototype_13in_20261118/README.md` for the four exported alternatives (A: 5.5 mm with a 50° fold;
B: 9.5 mm, twist ×0.6; C: 12.5 mm on the template blade; D: 6 mm, twist ×0.35, rejected with play), the exploration
grid and the required-offset table. Each candidate folder holds a calculation summary with every number used.

> **Withdrawn for the stop root (2026-11-26).** Every stop-nose-root limit in this section assumed the full nose
> column as the root. Measured on the solids, the nose is fused to the blade through far less (F1S: 2.1 of 17.1 mm²).
> Those limits are withdrawn. The joint review below and
> `reports/prototype_13in_20261118/joint_review_20261126/README.md` give screening estimates in their place, not
> limits. The numbers here are kept as published.

As published, the governing check was the stop-nose root (about 2540–3220 RPM at SF 2; **withdrawn**) or Ø3 pin
bending, because the full-depth lugs place the lug mid-planes 6–9 mm apart. A Ø4 pin and a wider nose are the next levers. Joint play gives a tip
droop of 3.2–3.9 mm.

## Aerodynamic evidence

Candidate E against the unmodified 13×5.5-class blade is screened in [prototype_13in_aero.md](prototype_13in_aero.md).
The polars are real XFOIL output for the chord-dependent printable-section family. The BEM covers the blade-shape
effect only. The joint-step effect is unresolved: the DUST route rejects an axial offset, and strip theory cannot
represent the step. The decisive next step is a printed A/B thrust-stand test, continuous E against stepped E. The
bullets below record the first increment's state.

- The aero sections remain catalog `NACA2412`. The printable trailing edge (0.8 mm) makes them
  `NACA2412-te0.80mm-x0.50`.
- The retained NACA2412 polar families apply only approximately. An XFOIL family for the modified section, with
  Re about 50–200 k at 13-inch scale, is required before performance or aerodynamic hinge-load conclusions.
- The joint region (bosses, nose, the δ step) is not represented in BEM or DUST. A step of 9–13 mm at the joint is
  a large disturbance at this scale.
- The existing small-fold DUST evidence (800 mm demonstrator) says nothing about this rotor.
- **BEM in *Analiz*:** the planform is the research template `project_250` at diameter 330.2 mm with the same
  chord/twist scales and hinge, so BEM can run on it once the polar coverage fits the operating point (inputs not
  supplied).

## Measurement prototypes (before any full-size print)

Two kits are committed. Each holds:

- the hole coupon;
- the short joint-fit pair at CAD hole clearances 0.1/0.2/0.3 mm, with a clamp block on the proximal stub and a load
  tab on the distal stub, its hole 30 mm from the pin axis;
- the protocol (`README.md`), the model predictions (`predictions.json`) and the record template.

The kits:

- `reports/prototype_13in_20261118/fit_kit_F1S/`: **the strengthened F1 joint, the kit to print.**
  - δ 6.5 mm, a Ø4 pin of 13.28 mm under the head, lugs 5.16/5.38 mm;
  - a stop nose 4 mm deep, reaching 4 mm ahead of the leading edge;
  - a Ø4.0–4.4 mm coupon.

  It is the default kit in the page. See *Strengthened F1 candidate* below.
- `reports/prototype_13in_20261118/fit_kit_E/`: E's joint (δ 6.0 mm, Ø3 pin, lugs 4.72/5.05 mm). It is now used for
  printer calibration only: hole shrinkage, face flatness, the friction trend. It is not evidence about F1S.
- `reports/prototype_13in_20261118/fit_kit_B/`: B's joint (δ 9.5 mm, lugs 6.92/7.30 mm), kept as a reference.
- All three kits were regenerated in this revision. The design record gained the pin-set field (`pin_nominal_mm`),
  which changes every design identity. A record made from an older copy of a kit would be refused as "another kit";
  nothing has been printed or measured yet.

Choosing a kit does not select that candidate as the powered propeller. Each kit measures pin fit, axial float,
tilt, break-away friction, open-stop seating, the folded-stop angle and the part masses. Measure the axial float and
Δ at least three times (reassembling between repeats; over two printed pairs if possible). Record the count, the means,
the ranges and the instrument resolution.

**The record.** Load it in *Prototip → Ölçüm prototipi* (choose the kit), or with `fit.parse` / `fit.apply`:

- It is refused if anything is missing, out of range, unknown or hostile, or if it belongs to another kit (design
  SHA-256).
- Applying it sets the hole clearance to the printed one. It stores in the design record the measured axial float a,
  the tilt φ = max(0, Δ − a)/(2L), their standard uncertainties, the print variation, the record's SHA-256 and the
  **basis**.

**Direct versus transferred play:**

- **Direct:** the record comes from this design's own kit, with the same identity apart from the hole clearance. The
  measured play then **sets the print-clearance verdict**, with an expanded uncertainty margin. The worst-case gap at
  distance s from the pin is

      g(s) − a − φ s − k √(u_a² + (s u_φ)² + 2 u_print²),   k = 2

  where:
  - u_a and u_Δ each combine the reading resolution (r/√12·√2 for a difference of two readings) with the repeat range
    R / d₂(n), the variation a new print can show, so it is not divided by √n;
  - u_φ = √(u_Δ² + u_a²)/(2L);
  - u_print = max(layer/√12, largest lug-thickness deviation/√3) is the print variation of each of the two facing
    surfaces.

  With typical inputs the margin is about 0.17 mm, and the print variation dominates. Typical inputs here: a 0.01 mm
  dial, three repeats with 0.02/0.05 mm ranges, 0.2 mm layers.

  The margin is slightly conservative. φ is computed from a, so treating a and φ as independent overstates the
  variance by about u_a²·s/L.
- **Generated kits.** A kit generated in the page for the editor's design can be selected as the record source. Its
  record is then direct evidence for exactly that design.
- **Transferred:** the record comes from any other design, for example B's kit applied to E, or E's kit after δ
  changes. The measured play is shown **for exploration only**, as "aktarılmış". The verdict keeps the worst-case
  model.

A change of δ, lug thickness, pin, boss or planform is a different joint. Measure its own fit pair: the kit generator
in the page writes one in a minute or two.

Warnings name:

- a design that is not the kit's;
- a stop that does not seat;
- a coupon that disagrees with the printed clearance;
- zero play, or Δ smaller than a;
- a folded stop short of the required travel;
- a mass more than 15 % off the model.

The break-away torque gives the speed at which the centrifugal stop moment overcomes zero-load friction.

## F1S measurement print: operator handoff (Bambu Lab P1S, Eco Smart Standard PLA)

The P1S belongs to a printer operator. `reports/prototype_13in_20261118/F1S_print_handoff/` is therefore a
**geometry-and-instructions package, not a sliced Bambu Studio project**. Nothing in it has been opened or sliced in
Bambu Studio. The operator slices with their own P1S configuration and records what they actually used. The package
contains:

- **Geometry:**
  - `3mf/01_kupon.3mf`, the **first plate**: the Ø4.0–4.4 mm hole coupon;
  - `3mf/sonra_secilecek_ciftler/02_cift_cXpXX.3mf`, one fit pair per coupon step 0.00–0.40 mm, each with two
    named parts. They sit in a separate "select later" folder: only one is printed, after the coupon test.
  - STL copies of every part in `stl/` (the coupon at the top, the pairs in the same subfolder).

  The files are in millimetres and placed in print orientation on z = 0, with the pin axis along printer Z. The
  proximal prints upright on its lug's washer-seat face. Its stub is trimmed to that plane, away from the joint. The
  distal prints **inverted** on its washer-seat face, so the running face between the lugs is a free top surface with
  no support. The guide lists each object's expected bounding box, so the operator can check scale.
- **Instructions:**
  - `BASKI_REHBERI.md`: a Turkish guide covering units, scale, orientation and the **proposed** settings. These are a
    0.4 mm nozzle, 0.20 mm layers, 3 wall loops (≈ 1.2 mm), 100 % infill, no X-Y hole or contour compensation,
    supports only from the build plate (support under the inverted distal's stop nose is expected) and never on
    holes, lug faces or the stop contact faces, and no ironing.
  - `MONTAJ_VE_DONANIM.md`: hardware requirements and the assembly checklist.
  - `BASKI_VE_OLCUM_KAYDI.md`: a proposed-versus-used settings form.
  - `00_ONCE_BENI_OKU.md`: the start-here note. It names `3mf/01_kupon.3mf` as the only part to print first and keeps
    the Ø4×14 pin decision open.
  - `OLCUM_PROTOKOLU.md`: the complete measurement protocol in Turkish, with the record fields. The package does not
    depend on the kit README.
- **Record and model data:**
  - `olcum_kaydi.json`: the measurement record (schema /2). The kit identity and the confirmed setup (printer, PLA,
    filament product) are prefilled. Nozzle, plate, manufacturer, process values and every physical measurement are
    empty.
  - `predictions.json`, `design.json`, `SHA256SUMS`.

**Coupon to pair, one decision:** print the pair at the **smallest `akıcı` coupon step**. A pair exists for every
step, so "nearest" no longer applies. If no hole runs freely, the exact pair is generated, either in the page (kit
generator with that hole clearance) or with `fit.export_kit(d, folder, clearances=(c,))`.

**Hardware stays open.** The proposed A4/316 Ø4×14 mm pin is not yet confirmed. Before assembly, check:

- **Pin diameter:** Ø4.
- **Head:** larger than the washer bore, 4.3 mm, and at most about 8.6 mm across.
- **Retention:** a DIN 6799 size 3.2 groove, or a split-pin hole.
- **Usable grip:** from under the head to the groove, at least 11.84 mm. That is the stack: two washers, both lugs
  and the 0.3 mm gap.
- **Excess grip:** target 0.1–0.4 mm over the measured stack, closed with DIN 988 shims or extra washers.

The record now carries `pin_grip_length_mm` and `washer_stack_mm`. `fit.apply` warns when the grip is too short (by more
than max(0.05 mm, 2 × resolution)), and when the float predicted from the hardware disagrees with the measured float
by more than max(0.15 mm, 4 × resolution). That tolerance covers four readings and the clip-groove slack.

**Evidence is bound to the process.** A measurement is direct evidence only when all three hold:

- the CAD identity, including the declared process, matches the kit;
- no change from the proposed settings is reported (`print_changes` is blank; hole compensation, say, makes it
  transferred);
- the specimen's actual printer, nozzle, material family, filament product, layer, wall loops and infill all match
  the process the design declares (F1S declares P1S, 0.4 mm, PLA, Eco Smart Standard PLA).

Otherwise it is "transferred": shown for exploration, while the clearance verdict keeps the worst-case model. The
reasons are listed, and the specimen's process is stored on the design (`measured_process`). A later ASA print, or a
changed process, is therefore its own experiment, even with identical CAD. Earlier record files keep their schema
and kit identity, so their applicability stays readable. A schema /1 record is refused by the current parser rather
than silently reinterpreted. A design saved with measured play before this change
(no `measured_process`) loads as transferred, with its process marked unknown.

## F1S printed-pin hinge demonstrator (temporary, hand-operated)

Before any metal pin is bought, `pyfoldable/prototype/printed_pin.py` builds a fully printable demonstrator of the
F1S short joint for hand assembly and folding trials. The package is in
`reports/prototype_13in_20261118/F1S_printed_pin_demo/`. It is a geometry-and-instructions package and has **not**
been sliced.

**Selected arrangement:**

- **Pin:** PLA with an integral head (Ø8 × 1.6 mm, inside the lugs' Ø8.6 spot face). It prints upright with the
  head on the bed, so the bearing surface is round and the layer rings run with the rotation.
- **Retention:** a flat PLA C-clip pushed sideways into a groove above the distal lug, entirely outside the bearing
  span. The clip prints flat, so its arms flex within the layers. It is sized for PLA (1.6 mm thick, 1.3 mm arms,
  0.3 mm snap on a Ø3.0 groove root) and is not a scaled DIN 6799. One clip fits all three pins.
- **No washers.** The head and the clip bear on the lugs' washer-seat faces, which print on the bed.
- **Joint:** the F1S fit-test section (same pivot, lugs, stop, blade sections, and the metal-design hole Ø4.2),
  trimmed like the metal kit's fit pair but without its clamp block and load tab
  (`cad.print_trimmed_stubs`, shared with `cad.fit_fixture`).

**Derived from the regenerated solids:**

- lug stack q1 − p0 = 10.84 mm;
- groove 0.15 mm above the stack, 1.8 mm wide;
- grip references from the head underside: groove near flank 10.99 mm (the value measured in the trial), far flank
  12.79 mm;
- pin length 15.59 mm.

**End play** (open assembly, proximal on the head), reproduced from the solids by translating the distal:

- **total end play: 0.65 mm**;
- of which the **nominal inter-lug gap is 0.30 mm**. This is the metal design's running gap, and the only travel
  toward the proximal;
- and the **one-sided, clip-side assembly allowance is 0.35 mm** above the nominal pose: 0.15 mm for thicker printed
  lugs plus 0.20 mm of clip slack in the groove.

The clip still fits if the printed lugs are up to 0.35 mm thicker in total (end play then shrinks by as much). The
clip-side room lets the distal rock more than in the metal model (3.1°). The bounds:

- the conservative face limit (the metal model's convention, total end play / R_b) gives up to 4.4–6.8° depending on
  the pin;
- assuming the distal pivots under the clip, (g + a)/(R_b + r_clip), it gives 4.4–4.5°.

At the tightest pose the nominal 0.48 mm gap becomes negative under full rocking with either bound (estimated with the
tip tilted down, dropping the inter-lug gap at the boss edge). So contact is expected when the distal is pressed or
tilted. The trial records whether contact occurs with and without pressing; this is a
geometric observation.

The metal reference stack (about 11.84 mm with two washers) is a separate configuration and is not copied.

**Fit experiment:** three pins, Ø3.80, Ø3.90 and Ø4.00 (1, 2 and 3 notches on the head), plus the Ø4.0–4.4 hole
coupon. The joint hole stays at the metal design clearance: the pin is chosen to fit the hole, and neither the hole
nor the metal clearance is changed because a printed pin fits.

**Checks** (`printed_pin.check`, on the actual solids):

- no interference between pin, clip and either stub at the open, tightest and folded poses;
- the pin's path from below and the clip's sideways path are free;
- hand-fold travel is 143° by the column sweep, ending one step before the stop nose meets the proximal at 144°;
- the tightest intermediate pose is θ = −103°, with a 0.48 mm vertical gap.

**Package:**

- **First print**, two plates and nothing else:
  - `3mf/01A_kucuk_parcalar.3mf`: the coupon, the three pins and three clips; no supports, no brim;
  - `3mf/01B_mafsal_cifti.3mf`: the joint pair, with tree supports from the plate and a 3 mm brim.
- **Geometry files:** STL per part in print orientation, and STEP per part in the assembly frame.
  - All loft sections share one spline parameterisation, so the blade skin stays a compact B-spline (97 control
    points around the section).
  - Before this, the distal skin carried about 1700 merged knots, and SolidWorks dropped it on STEP import. The solid
    itself is unchanged.
- **Views:** exploded assembly, a section through the pivot, and plan views at open, tightest and folded.
- **Turkish documents:** start-here, print guide, assembly, a hand-trial protocol (insertion and removal, rotation,
  stop seating, fold, interference, clip retention, declared cycles, photos; no force measurement), and the
  proposed-versus-used form.
- **Record:** a trial record template (`pyfoldable.prototype.printed_pin_trial/1`).

**Evidence:** `printed_pin.classify` labels a trial record a **printed-pin observation**.

- It is shown on the *Prototip* page and never applied to a design.
- It is not evidence for the metal-pin assembly's play, friction, strength, contact loads or allowable RPM.
- Observed contact is geometric, not a quantitative clearance acceptance.
- The metal kit's record and this record cannot be swapped: the schemas differ, and both parsers fail closed.
- The demonstrator has no operating envelope (`operating_envelope` and `rpm_limit` are null) and inherits no RPM
  limit.
- A metal pin, another retention method or ASA needs the relevant measurements again.

Physical qualification: false.

## Joint review after the first print (2026-11-26)

The full review, its data and its scripts are in `reports/prototype_13in_20261118/joint_review_20261126/`.

**First print (kit `9b023c27de8a`).** Owner-reported, not measured:

- the one-notch pin (nominal Ø3.80 mm) assembles and the joint turns by hand;
- the three-notch pin (Ø4.00) did not fit; the two-notch pin (Ø3.90) is not confirmed;
- no diameter, end play, fold angle or stop seating was measured, and no trial record was returned.

These observations stay with that kit. They are not applied to any design.

**Stop root.** The owner's close-up shows the stop block hanging on a thin fin, and the CAD shows the same feature:

- the nose and the pad stand ahead of the leading edge, outside the relief radius, 0.6 mm clear of the boss;
- the nose is fused to the distal through 2.1 mm² and the pad to the proximal through 4.3 mm²;
- the published check assumed the full nose column (17.1 mm²), so the published stop-root limits are withdrawn.

`cad.build` now measures the patch through which each stop block is fused to its body (`meta["stop_root"]`), and
`strength.checks` uses it, with a new pad-root row. The stop-root rows are **screening estimates**:

- the stop force and the block's own centrifugal load are taken to the patch centroid, and each moment component
  is spread linearly over the patch;
- the patch is not a plane section, and no stress concentration or layer anisotropy is included, so the estimate is
  not a bound in either direction;
- at 6000 RPM (centrifugal only) it gives 438 MPa at the printed F1S nose root, where 32.6 MPa was reported.

The screening estimates at safety factor 2 are B 2157, E 1439, F1 1284 and F1S 1282 RPM. They rank the candidates;
they are not operating limits.

The only bound is `strength.stop_root_mean_traction`, from equilibrium alone: the smallest stop force that balances
the centrifugal moment, plus the block's own load, over the fused area. For the printed F1S it is at least 24.5 MPa
at 6000 RPM, so that root cannot be good for more than 3834 RPM with the assumed 20 MPa shear value. This ceiling
is conditional: it needs a frictionless pin with no other contact sharing the moment, the contact inside the seat,
and a printed shear strength no higher than the assumed value. The published 4701 RPM is above it. For B, E and F1 the bound does not contradict the published values; they are withdrawn
because their assumed section is not in the part.

**F1S-R1.** `connection.stop_tie` ties the nose and the pad into their own bosses, inside their own lug bands:

- the nose patch grows to 15.6 mm² and the pad patch to 21.0 mm² (screening estimate 4151 RPM at the nose root);
- hole, pin, clip, lugs, offset and fold are unchanged (body clear to 140°, folded stop 144°);
- the printed F1S keeps its identity (`stop_tie` is left out of the identity while it is off), and F1S-R1 is a new
  design, `2f3f95484f1e`, with its own kit `dd2ef0da5e4a` in
  `reports/prototype_13in_20261118/F1S_R1_printed_pin_demo/`.

Its print plan is the joint pair only (`3mf/01B_mafsal_cifti.3mf`), reusing the one-notch pin and a clip from the
first print. It has not been sliced or printed.

**On the *Prototip* page** the two kits are separate entries, F1S-R1 first:

- each shows its own kit identity, files and downloads, and takes only its own trial record;
- the first print's owner report (`first_print_feedback.json`) is shown under the F1S kit. Under F1S-R1 it only
  names the starting pin (one notch, Ø3.80), and the page states that F1S-R1 has no observation of its own;
- the fold has two rows: the nominal clearance (0.48 mm at −103°, no contact) and the expectation under full rocking
  for the Ø3.80 pin (−1.42 mm with the conservative bound, −0.87 mm with the clip-bearing bound: contact expected).

**The proposed clevis/tongue joint** (`FoldableTest.f3d`, an independent engineer's CAD, never printed here) was
rebuilt from its file to within 0.005 mm and evaluated at the same reference load:

- it has no axial offset, so its deployed surface is continuous, and its two cheeks bound rocking at about 1.1°;
- its butt-face stop blocks the backward fold completely, and the forward fold is clear only to 72°;
- 140° is not reachable either way, because the blades are in one plane and collide outside the 16 mm tongue radius;
- the centrifugal moment lifts its outer blade off the stop (201 N·mm at 6000 RPM);
- its cheeks are 2.2–2.3 mm thick at the pin, and no pin, sleeve or retainer is modelled.

**Direction (of this review; superseded the same day, see the next section).** F1S stays, as F1S-R1. The axial
offset is what makes the 140° backward fold possible with a shaft-parallel pin. A longer stop lever and two-sided
lug support are worth a later revision.

## Clevis/tongue development: the engineer's concept as the primary direction (2026-11-26)

The owner made the independent engineer's integrated clevis/tongue concept the primary design direction on the
day of the joint review. This supersedes the review's recommendation to continue with F1S-R1 only. F1S and F1S-R1
stay as comparison baselines. The record, its data and its scripts are in
`reports/prototype_13in_20261118/clevis_development_20261126/`; the code is `pyfoldable/prototype/clevis.py`,
`clevis_kit.py` and `clevis_docs.py`.

**What a flush joint on a fixed axis can do.** Two laws, checked against the supplied file and seven built joints:

- Travel: outside the wall radius R both blades are full thickness in one surface, so the fold toward the edge a
  distance d from the pin is `180° − 2·asin(d/R)`. The supplied file: 71.9° (solids: 72.0°).
- Seating: the centrifugal moment about the pin is `Ω²(P_y·S_x − P_x·S_y)`. On the reference blade at r = 99 mm it
  changes sign 3.87 mm aft of the quarter chord. A forward fold needs the pin aft of that point (leading edge then
  12 mm away); a backward fold needs it ahead (trailing edge then 20 mm away).
- Together: 140° needs a lap disc of 2.3 chords (forward) or 3.8 chords (backward). Of 672 law candidates none meets
  140°, centrifugal seating and a disc of at most 1.5 chords. **Within the candidates searched, the 140° working
  target is not reached on this blade.** The search covered a pin normal to the chord plane, a circular lap disc and
  straight parallel edges; tilted pin axes and other lap contours were not searched, so this is not a statement about
  every flush joint (corrected 2026-11-27). The nearest alternatives and the constraint each relaxes are tabulated
  in the record; the one that already reaches 140° backward is F1S-R1, which gives up flushness.

**Selected revision: CT1** (joint `03bb91cae741`, specimen kit `c94aa763f6f1`, on the 13×5.5-class reference blade, unshaped). Flush, hinge at
99 mm, pin normal to the local chord plane, **forward fold**; tongue 2.4 mm between two 1.6 mm cheeks; one Ø4 pin
through three Ø4.2 holes with a head and a clip; the open stop is a tail on the tongue against the clevis wall at a
20 mm lever, pressed on by the centrifugal load. On the solids the full rotor is clear to 103.75° with no unresolved
pose, and to 102.25° with the joint's play taken up one perturbation at a time (seven cases; not a worst case, see
the next section). The knuckle is 6.1 mm thick on a
3.6 mm section, so it stands 1.2 mm proud of each surface. Folded: circumscribed Ø235 mm (F1S-R1: about 209 mm).

**Evidence and its limits.** Hand screening rows, a frictional contact solution of the specimen in ANSYS MAPDL
(force balance and mesh sensitivity recorded), a matched-load comparison with F1S-R1, and the rebuilt supplied file.
The contact solution rejected the first tongue tab (7 mm) and, with the independent review, corrected four hand
rows; all are recorded. The lowest screening estimate is the contact solution's local peak at the tongue hole, below
every hand row. Nothing is sliced, printed or measured. Speeds in the record are reference cases and screening estimates, never limits.

**Specimen.** `reports/prototype_13in_20261118/CT1_clevis_specimen/`: the joint with short blade stubs, a clamp
block clear of the cheeks and a load tab clear of the tongue; two plates; Turkish operator documents; a
four-question protocol (assembly/rotation/stop/fold; fit and play before and after cycling; behaviour and damage
onset under stepped loads; rejection criteria). The load steps are checked against the model before a package is
written; the pull test stops at 40 N with a printed pin, which is the specimen's weak part. It is shown on *Prototip → Çatal–dil mafsalı* beside the engineer's
original and the comparison with F1S-R1, each with its own identity. Its records are observations of that kit only.

## Clevis joint for a smooth surface and strength: from CT1 to CT4 (2026-11-27)

Owner decision of 2026-11-27: **a smooth deployed blade surface and structural strength are the priorities; fold
direction and travel are trade-offs.** The record, its data and its scripts are in
`reports/prototype_13in_20261118/clevis_surface_strength_20261127/` (start with its `README.md`; the contact model
and its checks are in `FE_NOTES.md`). Nothing in it is a physical result.

**Corrected first.** `clevis_kit.classify` compared every pull with the metal-pin maximum, so a printed-pin record at
60 or 80 N carried no warning. Records now list **load trials** (schema `/2`), each with its pin type and diameters,
and each trial is judged against the step of its own pin; unknown hardware is flagged and held to the printed-pin
step; an over-limit trial stays in the record with its flag. The archived CT1 kit keeps schema `/1` and its identity;
above the printed-pin step its record is always flagged. Three statements of the earlier record are corrected there
and here: the 140° claim (scope of the search), the centrifugal component along the tilted pin (about 2 N at
6000 RPM), and "102.25° with play" (single perturbations, not a worst case).

**The blended skin.** `ClevisSpec.skin = "blended"` thickens the blade section smoothly about its camber line around
the joint and cuts the cheeks and the root from it: no plate or block stands proud. It is **not an unchanged
airfoil**: the section reaches 24.6 % thickness (reference 12 %), 1.85 mm from the reference surface on each side,
over 66 mm of span. In the 2-D polars the profile drag at 4° and Re 90 000 rises from 0.0195 to 0.0327 at the
thickest station, and at Re 60 000 the thickest sections do not stay attached.

**Three rounds, and what the contact solutions changed.** Two rounds of hand rows selected CT2 (tongue 3.0, cheeks
1.5 mm, Ø5 pin 6.0 mm aft). Its contact solutions (ANSYS MAPDL: pin with its real clearance, face and stop contacts,
force and moment balance over all supports) put the highest stress in the cheeks and at the stop pocket, not at the
tongue hole: a blended cheek is a skin that follows the airfoil, thin away from the pin's chord line (net section
33 mm² against 84 mm² for CT1's plates), and the stop tail's pocket is cut through the root where that skin is
thinnest. CT2 was rejected. The third round kept its outer surface and changed the inside: more of the stack in the
cheeks, a shorter stop tail (a narrower pocket), a wider one (more section at its root).

**Selected: CT4** (joint `3294b58688e6`, specimen kit `b18c479d89c6`): blended skin, tongue 2.4 mm between two
1.8 mm cheeks, Ø5 pin in Ø5.2 holes 6.0 mm aft of the quarter chord, stop tail ±22° with 2 mm reach, forward fold.

| At the 6000 RPM reference case | CT1 | CT4 |
|---|---|---|
| Step in the deployed surface | 1.29 mm on each side | none (smooth thickening, above) |
| Outer blade mass / pin force | 4.04 g / 188 N | 4.46 g / 207 N |
| Seating lever e = M / P (÷ pin friction lever at μ = 0.3) | 0.50 mm (0.83) | 1.61 mm (2.14) |
| Highest tensile peak, combined reference case (contact FE) | 27.9 MPa, side of the tongue hole | 28.1 MPa, side of the tongue hole and stop tail root |
| Highest tensile peak, pull alone | 28.8 MPa, side of the tongue hole | 29.9 MPa, roof edge of the stop pocket (sharp edge) |
| Pin bending (hand row) | 26.5 MPa | 15.7 MPa |
| Free fold, full rotor (nominal / with the joint's play) | 103.75° / 102.25° (single perturbations) | 90.0° / 89.5° (39 combined poses) |
| Folded circumscribed diameter | 235 mm | 238 mm |

**CT4 is selected for the surface and for the seating margin; it is not stronger than CT1** in the contact
solutions, it is level with it. CT1's seating lever is below the pin's friction lever at μ = 0.3, so the centrifugal
load alone cannot be relied on to seat it; CT4's is twice the friction lever. The costs are the thicker section, 10 %
more centrifugal load on the pin and about 14° of travel. Peaks are nodal values with assumed material properties; a peak at a
sharp edge grows with the mesh. None is a limit. *(2026-11-28: "level" came from principal peaks compared with one value.
Judged by material axis, CT4 is somewhat below CT1; see the next section.)*

**Specimen.** `reports/prototype_13in_20261118/CT4_clevis_specimen/` (Turkish, self-contained; not sliced, not
printed, **not sent to anyone**): both parts stand on a flat cut 1.5 mm into the fold-side edge; printed pins
Ø4.7 / 4.8 / 4.9 with clips; a Ø5 metal pin only for the two higher pull steps. The protocol records every load trial
with its pin, measures stiffness and contact onset as tab deflection under hung weights along the pin, loads the stop,
and pulls last; after each pull step the cheek hole edges and the roof of the stop pocket are inspected, because that
is where the model puts the doubt. The joint's own contact solutions stand behind the largest step of each test,
and a step they do not carry stops the package. *Prototip → Çatal–dil mafsalı* shows CT4 (default), CT1, the
engineer's original and the comparison, each with its own identity and evidence.

## CT4 test readiness: the specimen's own axes and pin, a moment-based protocol, the aerodynamic trade (2026-11-28)

Record: `reports/prototype_13in_20261118/ct4_test_readiness_20261127/` (`README.md`, `FE_NOTES.md`,
`aero/AERO_NOTES.md`). **CT4 stays the experimental baseline and its geometry did not change** (joint `3294b58688e6`).
Nothing was sliced, printed or measured; physical qualification is false.

- **Print axes.** The contact model took each body's layer direction from a constant that fits CT1's flat tongue.
  CT4's tongue is printed on edge, so its layers stack along the chord. `clevis.print_layer_axes` now derives the axes
  from the rotation `clevis.print_oriented` applies (CT4: clevis x, tongue x, pin z; CT1: clevis x, tongue z, pin z);
  the FE geometry file carries them and a run counts only with the axes its file states. Isotropic displacements,
  contacts and principal stresses of the earlier record stand; its tongue across-layer stresses and its orthotropic
  runs of the blended candidates do not.
- **Screening by material axis.** In-plane tension against the declared 40 MPa and across-layer tension against the
  declared 20 MPa; across-layer compression and interlayer shear are reported without a ratio (no value is declared
  for them, and no composite criterion is applied). At each joint's own 6000 RPM reference loads: CT4 across layer tension 16.1 of 20 MPa at stop wall (4722 RPM), CT1 in plane tension 28.8 of 40 MPa at tongue hole side (4999 RPM);
  safety factor 2, nodal peaks, never limits. **By material axis CT4 is somewhat below CT1**, not level with it:
  the roof edge of its stop pocket is pulled across the layers of the on-edge clevis.
- **Each experiment with its own pin.** The largest step of each test with the pin it is run with, as share of the
  declared value with the safety factor: çekme 40 N, basılı pim: 38 % (cheek_hole); stop 6 N, basılı pim: 48 % (tail_root); pim eksenine paralel 1 N, basılı pim: 56 % (stop_wall); çekme 80 N, metal pim: 66 % (stop_wall). The steel-pin runs no longer stand for printed-pin steps.
  All 17 steps of the plan have a run of their own (the steps below the largest with the middle pin only); a step
  without one would be listed as unsolved, which is not a prediction of damage. Along the pin the model's pin carries
  no load (the tongue bears on the cheek faces and the stop), so that result does not depend on the pin.
- **Protocol revision 2 of the same parts**: `reports/prototype_13in_20261118/CT4_clevis_specimen_p2/` (kit `61a0ec8c12e5`).
  The issued `CT4_clevis_specimen/` (kit `b18c479d89c6`) is unchanged and its parts are valid: the printable files the code
  writes today hold exactly what the issued ones hold, and the updated package carries the issued geometry files.
  New: low load steps (toward the stop [0.25, 0.5, 1.0, 2.0, 4.0, 6.0] N, along the pin [0.1, 0.25, 0.5, 0.75, 1.0] N; the largest
  steps did not grow), the fixture stated by visible faces in the hinge frame with the gravity direction, the
  tongue's own weight as the baseline, loading and unloading readings, hypotheses with what rejects them. Slicing
  is still pending (no slicer on this machine).
- **Records are judged by force and by moment about the pin** for the stop and pin-axis tests (6 N at a 100 mm arm
  passed silently before); a missing arm is flagged, a span-wise pull has no bending arm, and every out-of-protocol
  observation stays in the table with its flag.
- **Aerodynamic trade of the thickened zone** (strip-theory BEM on 2-D polars with local Reynolds and Mach numbers,
  exploratory RPM and advance-ratio grid): where both blades are covered fail-closed (6 points at 6000 and 7000 RPM) thrust changes by -4.8 to -1.4 % and shaft power by +0.6 to +2.6 % at equal RPM and advance ratio; at equal thrust and forward speed shaft power is +3.7 to +4.2 %. Below that speed range a thick station has no complete
  polar cell and no fail-closed number is given. "+68 %" in the earlier text is the section drag coefficient at one
  point, and "about 20 %" is the profile-power term alone; neither is rotor power or a bound. Thinner knuckles, a
  better aligned hinge plane or a longer chord recover about one to two percent of shaft power on the few common
  points: no new revision is selected.

## From the printed CT4 specimen to a full-rotor candidate (2026-12-02)

Record: `reports/prototype_13in_20261118/full_rotor_20261202/` (`README.md`, `manufacturing/MANUFACTURING_NOTES.md`).
Physical qualification is false; nothing was sent, printed or spun for it.

- **CT4 has been printed once.** State: printed, assembled, manually articulated; qualitative evidence only;
  dimensions and load measurements not supplied; physical qualification absent
  (`ct4_print_observation.json`, from the operator's video). The operator reports poor surface quality inside the
  joint and easily removed supports; "supports" are printed supports under the parts, not a brim. Orientation,
  support settings, the pin fitted and every measurement are unknown and stay empty. The *Prototip* page shows this
  as an observation, never as a trial record.
- **The issued printing instructions were sliced for the first time** (Bambu Studio 02.09.02.62, command line of
  the official portable build; a labelled reference case, not a reconstruction of the operator's print). On edge, the
  slot and the pin holes need no support, as the guide says. The guide's "supports off" however leaves the tongue's
  stop tail starting in air: its lower flank, which is the flank that bears on the stop wall, is an unsupported 18.6°
  overhang, and the slicer warns about it. Flat or inclined placements, and generic supports on edge, put support on
  the running faces, in the holes or in the closed slot root. Provisional choice: the issued on-edge orientation with
  Arachne walls and tree supports from the build plate only (0.18 g, none in the slot or holes).
- **Material axes by orientation.** The on-edge choice keeps the issued print transform, so the stored material-axis
  results stand. For the flat alternative the three reference contact cases were solved again with layers along the
  pin axis: across-layer tension falls from 14–16 MPa to 3–7 MPa while the in-plane maximum rises to 29.2 MPa, so the
  governing screening ratio moves from 16.1/20 to 29.2/40. Flat is modestly better for the layer bonds and worse for
  the running faces; the allowables are literature screening values.
- **Four meanings of 13 inches** (`pyfoldable/prototype/rotor_family.py`, `families.json`): A diameter, B radius,
  C fixed inner rotor with outer extensions, D fixed length per side with an explicit origin. 105 candidates were
  screened at the speed at which each rotor gives the 13-inch reference's thrust at the same forward speed; 26 pass,
  the others keep their reasons, and family D is outside the polar data (no load is computed for it). At equal
  thrust (7.41 N at 8 m/s) a 26-inch rotor needs 2004 RPM and 90.7 W against 6000 RPM and 108.7 W.
- **Leading candidate B-h231-interface** (D = 660.4 mm, hinge at 0.70 R, the CT4 pin, hole, tongue, cheek and gap
  values with the planar dimensions scaled): the 6.5 mm knuckle fits the 12 % section with 0.6 mm of smooth
  deviation (CT4 in the 13-inch blade: 25 % thickness ratio, 1.9 mm). As solids
  at its equal-thrust point (2004 RPM, 8 m/s): rotor 298.6 g, centrifugal force 188.9 N, seating moment 4.9 times
  the pin friction moment, fold clear to 96° through the whole rotor, folded length 536 mm. The governing hand row
  (tongue bearing) puts the screening speed at 2250 RPM, only 1.12 times the equal-thrust speed; no contact
  solution exists for it. A specimen draft (not an issued kit) was built and sliced.
- **The genuine PE0 file** was parsed with the current importer; it and its full report stay private. The source
  blade was not reconstructed (no E63 or APC12 coordinates in the repository): the candidates use the declared
  project template.
- **Next physical object (recommended, not started):** one more short on-edge print with Arachne walls
  and tree supports from the build plate only: CT4 again with unchanged geometry (to separate the roughness
  hypotheses, with the slicer project and named-face photographs recorded this time) and, once issued as a kit, the
  B-h231-interface specimen draft, which reuses the CT4 pins. No full 660 mm rotor and no spin test before the
  printed fit is measured.

## Real profile: source-derived blade, coupled candidates, contact screening (2026-12-03)

Record: `reports/prototype_13in_20261118/real_profile_20261202/` (`README.md`, `DECISION.md`, `ANSYS_HANDOFF.md`,
`process_reference_ct4/PROCESS_REFERENCE.md`). It continues the 2026-12-02 record and corrects how that record may be
read (`full_rotor_20261202/candidates/B-h231-interface/candidate_corrections.json`; the earlier files are unchanged).
Physical qualification is false; nothing was printed, measured, spun, sent or bought for it.

- **The source blade is reconstructed** (`pyfoldable/prototype/source_blade.py`) from the owner's PE0 station table
  with E63 (UIUC coordinates) and NACA 4412 (the file's own equivalence note for APC12): sections turned about the
  leading-edge parting line, sweep and rake kept, thickness scaled about the camber line, linear blend between the
  file's transition radii. It is an equivalent-section reconstruction, not the manufacturer's CAD. The station table,
  derived section coordinates, polars and solids stay private (`outputs/private/`); the public record carries the
  implementation, provenance, check bands against the file's own columns and rounded results.
- **Printable baselines per size** apply an absolute print rule (1.2 mm thickness floor, trailing edge opened to
  0.8 mm but to no more than 40 % of the local thickness). At 13 inches 13 % of the span is thickened; at 660 mm none.
- **Parent-reference performance is kept apart from candidate performance.** Strip-theory BEM on XFOIL polars of
  the reconstructed sections, fail-closed on coverage. At 7.41 N and 8 m/s (a provisional comparison point) the
  printable 13-inch parent needs 5433 rpm, 108.8 W and 0.191 N·m; the 660.4 mm parent 1802 rpm, 88.7 W and 0.470 N·m.
  Hover is not covered for any size. No motor is known: lower speed does not establish adequate torque.
- **The real profile changes the joint.** The outer blade is swept and drooped: the issued pin place unseats on it,
  the centrifugal force bends the hinge about the chord axis without any thrust, and the thinner section needs a
  larger thickening. `clevis` gains a pin normal to the blade's own mid-surface (`axis="blade_normal"`), spanwise
  sections (`Planform.sections`, identity-neutral when empty, so the issued kits keep their identities) and a build
  that refuses a tongue whose tab or stop tail the kernel lost.
- **Screening** (3232 candidates, bounds and reasons, no weighted score): 1367 pass the necessary conditions. The
  hinge couple is charged to both of its paths; built candidates are judged on the higher one.
- **Built candidates** (`tools/candidate.py`): each gets its own zone sections and polars, its own equal-thrust
  speed, an allowance for what the strip model omits, the complete force and moment resultant at the pin
  (`rotor_family.outer_aero_resultant`, `clevis.loads(aero_force_n=, aero_moment_nmm=)`), hand rows, root stations,
  a fold check and a reach test (`pyfoldable/prototype/clevis_motion.py`) that excludes the rest of the rotor for
  every fold-angle pair. Play is taken with a named pin in the named hole.
- **Shortlist** (bounds and open items, no weighted score; every number is in the record's section 9):
  - *Leading:* `SB-h231-p8-t20-c18-fwd55-r73`, 660.4 mm, hinge at 0.70 R, forward fold, metal Ø8 pin. Hand rows with the
    aerodynamic load 0.46 on the higher couple path, root 0.53, free fold 87°, folded size private (it gives the source chord at the joint back), 221.8 g,
    1751 rpm / 87.7 W / 0.478 N·m at the comparison point. It pays with the surface (deviation and thickness ratio: private since 2026-12-08).
  - *Alternative:* `SB-h231-p6-t20-c18-back40-r73`, backward fold, Ø6 pin: the smoothest joint found on the real
    profile, but 1.06 on the face path of the hinge couple and with a printed pin; free fold 78.25°.
  - *Short envelope:* `SC-h165-L71-p6-t20-c18-back40-r73`, 471.7 mm: its root governs (0.95 across the layers), its own
    sections are outside the polar data at the comparison point, and it has no contact solution.
  - *13 inches (330.2 mm)* is not a folding option on this blade with this joint: the built arrangement loses its
    tongue tab in the kernel and is refused; among 104 screened arrangements inside every bound the lowest higher-path
    utilisation is 1.00. It stays the reference size and the size of the CT4 process control.
  - *Family D* is closed by the declared 256 mm bed. `B-h231-interface` (template) is a control branch only.
- **Contact solutions of the candidates' own specimens** (ANSYS MAPDL; the second CT4 contact model unchanged, with
  the candidate's own geometry, loads and pins; exploratory allowables; safety factor 2; a screening, not a validated
  print model). One tab force realises the pin force, the seating moment and the couple about the chord axis; the
  couple about the span axis cannot be applied and is in no case.
  - Forward candidate, steel pin: pull 0.50, stop 0.36, combined 0.66; friction 0.05 to 0.4 gives 0.62 to 0.69,
    orthotropic stiffness 0.73, all on the base mesh. **The mesh study does not converge:** 0.66, 0.67 and 0.82 at
    contact-zone sizes 0.6, 0.5 and 0.4 mm, governed by in-plane tension at the root of the stop tail (+23 % in the
    last step). No solved run is above the limit, and no margin is stated: the tail root needs a local study.
    *Corrected 2026-12-05:* those figures left the tongue's hole wall out of the governing set. Over every structural
    zone the combined case reads 1.00 on the base mesh and 0.97, 1.12 at the two finer levels (across the layers, at
    the tongue hole: a contact peak), and the backward candidate's combined case 1.11 and 1.23; the table is
    `profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md`.
  - Backward candidate, steel pin: pull 0.54, stop 0.56, combined 0.90, all across the layers at the stop wall;
    friction 0.05 gives 0.89. Two mesh levels only (0.90, then 0.83 at 0.5 mm): no mesh verdict.
  - Printed pins: with a printed pin's stiffness and clearance the printed bodies are at 0.75 (forward) and 0.91
    (backward). The pin itself gets **no verdict** from these runs: its peak tension sits at the single node that
    holds the pin along its axis in the model, a point-support stress, not bending.
    *Corrected 2026-12-05:* over every structural zone the printed bodies read 1.00 (forward) and 1.18 (backward),
    across the layers at the tongue hole's wall (a contact peak).
  - Control `B-h231-interface` at its own centrifugal load: above the exploratory limit already in the pull case
    (1.17), so the earlier "1.12 times the speed" was never a reserve (a speed ratio r is a load factor r²). Its
    combined runs applied 113 N·mm about the chord axis instead of its own 32 N·mm and were not rerun.
- **Manufacturing reference.** `process_reference_ct4/` holds two saved Bambu Studio projects of the unchanged
  issued CT4 specimen with settings and G-code, a reopen check (636 of 636 settings equal; the G-code is not
  byte-identical) and a toolpath inspection that locates every thin interval Arachne leaves out, the hole roofs, the
  stop flank and the cheek edges. It is a reference process, not the operator's print.
- **Next physical object (recommended, nothing started or sent):** a reprint of the unchanged CT4 specimen from the
  saved reference projects, returned with the checklist of `PROCESS_REFERENCE.md` section 7, as a process control.
- **Prototip page:** *Gerçek profil çalışması* shows source geometry, parent-reference performance, candidate
  performance, CAD motion, contact screening and the slicer reference as separate blocks; a contact summary is shown
  only when it matches the candidate's joint identity and load record, and the downloads are hash-checked.


## Rotor loads, pin retention, stop-tail root and played motion (2026-12-04)

Record: `reports/prototype_13in_20261118/rotor_loads_20261203/` (`README.md`; summaries in `candidates/*/fe_summary.json`). It
continues the real-profile record above and **supersedes its contact section**: those runs used one tab force and a pin held
at one node. Physical qualification is false; nothing was printed, measured, spun, sent or bought.

- **Loads as six components** (`pyfoldable/prototype/rotor_fe.py`, `tools/load_case.py`). The outer blade's external
  centrifugal and aerodynamic loads about the pin point, in the hinge frame, not a pin or stop reaction balanced by hand.
  Forward candidate at its own speed: F = (1.85, 85.39, 6.33) N, M = (247.7, 5.7, −257.5) N·mm. The earlier single-tab loading
  differs from it in the chordwise shear, in the force along the pin and in the couple about the span axis; it is kept as a
  `fixture` case.
- **Contact model 3** (`tools/fe_rotor.py`). The load acts at the outer blade's centre of mass and is spread over the outer
  end of the blade stub; intended, applied and reacted loads are compared about two points before and after the solve, with
  tolerances declared beforehand; the pin is retained by head and retainer contact with its axial play and its section
  resultants are recovered; a run that fails a check is not counted. A linear coupling (RBE3) keeps the undeformed lever arms
  and carried the moments about 4 to 7 N·mm off in the counted runs under the tongue's 2° tilt; a beam-spider coupling carries them exactly and agrees
  with it where both solved (forward 0.707 and 0.720, control 1.204 and 1.200).
- **The rising stop-tail-root peak is a sharp corner.** Where a flank of the stop tail leaves the tab circle the tongue has a
  re-entrant corner without a radius. Refined locally, with everything else fixed, the peak goes 10.9, 22.5, 31.6, 42.7 MPa
  (element edge 1.17 to 0.10 mm). With a radius (`ClevisSpec.tail_root_fillet_mm`, left out of the joint identity when zero)
  the same region carries 9.4 to 9.7 MPa at 2 mm and 7.0 to 7.3 MPa at 4 mm, and the governing place moves to the pin holes at
  0.71 to 0.72 with the safety factor. A 28 mm blade stub instead of 14 mm moves the governing value by about 5 %. The fillet variants were not sliced.
- **Backward comparator.** With the complete load its stop wall is at 1.53 on the base mesh and rises with the mesh (15.3,
  21.2, 23.2 MPa across the layers): another sharp corner, not studied further. The forward joint with a 2 mm tail-root radius
  is the preferred option; the control is at 1.20.
- **Folding with play** (`pyfoldable/prototype/clevis_motion.py`). The forward candidate's play record had failed because the
  kernel returned an empty union without an error; `clevis.build` now checks that union's volume and cuts the tab to the other
  loft when it fails. Both 660 mm candidates were followed through 81 combined poses (in-plane float with axial shift and
  rocking): forward 87.00° nominal and played (two states unresolved with their full float), backward 75.25° played against
  78.25° nominal.
- **Open.** Allowance-speed case not counted; beam-spider coupling did not converge for the backward candidate, the 2 mm
  variant's base run and the printed pin; the head seat (Ø10 spot face, Ø12 head of the Ø8 pin); the backward stop pocket;
  printed pins as parts; compression, shear, creep and fatigue criteria. The next physical object is still the unchanged CT4
  reprint as a process control.
- **Private bundle.** `tools/bundle.py` writes `outputs/private/bundle_rotor_loads.zip` (not in the repository): the
  source-derived candidates' STEP files, specimens, load cases, run files with their APDL text, hashes, and every STEP file
  reopened by the kernel.
- **Prototip page:** *Yük aktarımı, pim tutma ve kuyruk kökü* lists every run with whether it is counted and why not.

## Head seat, retention, evidence checks and a specimen draft of the forward candidate (2026-12-05)

Record: `reports/prototype_13in_20261118/seat_retention_20261204/` (`README.md`; the earlier record's files are unchanged).
Physical qualification is false; nothing was printed, purchased, measured, run on a motor or sent.

- **Evidence checks** (`pyfoldable/prototype/rotor_fe.py`). A stored contact run counts only with the complete set of
  checks of its model, judged again from the stored numbers (a missing check, a bare flag, a looser tolerance, an
  inflated load scale or another load are refused with the reason), and with its *physical case*: load case, the two
  solids read (SHA-256), pin and hole, head and retainer with the axial travel used, friction, stiffness model, load
  point and coupling, clamp. A mesh is a second identity; a mesh verdict needs distinct levels of one physical case and
  one solver setting. The earlier record read again loses one counted run (`rotor_c400`) and no verdict.
- **Seat** (`clevis.ClevisSpec.seat_radius_mm`, `seat_land`; `clevis.seat_support`). The knuckle is cut from a section
  that is not flat. The issued 5 mm spot faces support about half of a 12 mm element's ring and leave skin standing
  inside it, so a 12 mm head did not reach its seat. The revision is a whole flat ring of 6.5 mm radius: the cheek filled
  to the knuckle plane with a 45° skirt where the skin is low, cut flat and then along a 1 mm cove where it is high. No
  cheek under the ring is thinner than 1.8 mm. Both issued kits keep their identity.
- **Pivot hardware** (`clevis_kit.PIVOT_HARDWARE`, provisional, nothing purchased). S5: a Ø8 sleeve clamped between two
  12 mm washers by an M5 screw and nut; the washers are head and retainer, the sleeve's length sets the play, no clip or
  groove. H12: a turned headed pin with a retaining washer in a groove, on the same seats, lower on the blade, its
  groove connection unassessed.
- **Contact runs of the revision** (`SB-h231-p8-t20-c18-fwd55-r73-rf2-s13`, linear coupling; figures corrected
  2026-12-05 for the full zone coverage, see the profile-and-assembly section below). Base mesh: governing
  utilisation 0.89 with the safety factor, at the tongue hole's wall. Two three-level series at the holes and seats:
  tension in the layer plane, the pin's bearing forces and the strain energy are converged; tension across the layers
  is not, at the tongue-hole wall (8.92, 9.68, 11.39 MPa; 0.89, 0.97, 1.14 with the safety factor; 1.155 with the pin
  refined alike) or at the cheek-hole wall (6.85, 7.06, 8.23 MPa), nor is the head's contact pressure. The tensile
  assessment of this revision is unresolved: an unconverged contact peak, above the exploratory limit at the finest
  level solved, neither a failure prediction nor a margin. The beam-spider coupling was
  slow or stuck in the second load step in four runs that were stopped by hand; the 56 mm stub run was stopped in its
  first load step. Backward comparator: 1.53 on its base mesh, 2.3 at its finest level, rising.
- **Folding of the exact assembly** (`clevis_motion.account`, `tools/motion.py`). Nominal fold clear to 87.00°, contact
  at 87.25°. With play: 81 poses, 1476 states; every pose clear at each sampled angle from 15° to 86°; passable to 87°
  with part of the in-plane float given up; no binding; three states unresolved (kernel failure inside a float
  bisection, kept as such). Pivot parts at least 1.8 mm from the tongue; access free open and folded.
- **Specimen draft** (owner-private `outputs/private/seat_specimen_20261204/`: STEP, STL, saved Bambu Studio projects,
  drawings, Turkish guide, operator note, measurement protocol; hashes in `specimen/package_manifest.json`). The
  reference slicing prints the seat rings clean; it puts the tongue's stop face and lower tail root over support, brim
  into the slot mouth and closes the bore's crown over air. With the unconverged governing demand that makes the package
  **a design draft, not a ready print instruction**. No static load protocol is issued.

## Blade profile, buildable assembly and the tensile-coverage correction (2026-12-05)

Record: `reports/prototype_13in_20261118/profile_assembly_20261205/` (`README.md`). Physical qualification is false;
nothing was printed, purchased, measured, run on a motor or sent. **No new contact solution exists in this record:**
the solver's licence server was down on this date; the alternatives and the selected design have none of their own.

- **Tensile coverage** (`pyfoldable/prototype/rotor_fe.py`, `demands`). The governing tensile figure of a run used to
  come from a fixed zone list (`clevis_kit.FE_ZONES`) that left out the tongue's hole wall inside the pin's bearing
  zone, the tail at the wall, the cheek roots' outer fibre and the whole-body zones. Every zone of a run's stress
  record now counts unless it is named artificial with a reason (the load-introduction region; the pin), and missing
  or malformed data is *not assessed*, never a pass; a record without the tongue-hole, cheek-hole or whole-body zones is
  incomplete, and a printed pin is a criterion of its own. 108 judged runs read again: 71 figures change and 16 move
  above 1.00 with the safety factor; of the 100 runs the evidence contract counts, 64 and 11
  (`TENSILE_COVERAGE_CORRECTION.md`). The seat revision reads 0.89 on its base mesh and 1.14
  to 1.155 at the finest level, rising: an unconverged contact peak, neither a failure prediction nor a margin. Dated
  notices stand in the three older records (introductions and decision texts); stored solutions and issued kits are
  unchanged; the *Prototip* page shows the full-coverage figure beside every figure of the kits' own zone list.
- **Generator levers** (`pyfoldable/prototype/clevis.py`). `blend` ("cosine" as issued, or "quintic":
  curvature-continuous thickness blends), `hole_relief_mm` (a chamfer at the pin hole's entries on both tongue faces
  and the slot side of both cheeks; the straight bore is reported), `seat_cove_mm` (the seat land's cove, until now a
  build rule outside the identity). At their defaults every earlier joint keeps its identity.
- **Profile reference** (`tools/design.py profile`). The source geometry is an inferred reconstruction from a station
  table and two named section families, not measured coordinates, an imported B-rep or a template. Source section,
  printable parent and each alternative are read at the six joint stations in one frame (private station tables).
  The built solids follow the defined sections within 0.003 mm (kernel distance, no tessellation).
- **Four designs as solids** (`tools/alt.py`): the reference R0 and A1 (quintic blends, 36 and 26 mm), A2 (A1's skin,
  cheeks 1.4 mm, 0.25 mm chamfers), A3 (A1's skin, tongue 2.6 mm, cheeks 1.6 mm, 0.30 mm chamfers); each with mass,
  recomputed loads, hand rows, its own zone polars at equal thrust, the full-blade fold at 1 deg (all clear to 87 deg)
  and STEP. **A1 is selected, provisionally:** the reference joint with a smoother skin (largest spanwise curvature of
  the thickness 44 % lower, the curvature jump at the blend ends gone) for a longer thickened span, 3.1 g and
  3 % more pin force; a thickness ripple past the hole remains in every design. A2 has the smallest bump but a
  cheek-root hand row of 0.72 against 0.46 and no contact evidence; A3 gives nothing back on the computed rows for
  17.6 % more pin force than A1. Absolute profile values of the source-derived blade stay private; the record
  publishes ratios to the reference.
- **Assembly** (`tools/sw_assembly.py`, SolidWorks 2023 by COM automation). Fifteen named components: hub, two inner
  and two outer blades (STEP imports saved as native parts, labelled as imported geometry without feature history),
  and the pivot S5 as native feature parts (sleeve, two washers, button-head screw, thin nut per blade). The outer
  blades are mated on the pin axis with the fold angle free; the second blade is the first turned 180 deg, not a
  mirror. Configurations open, both folded, one folded, free, exploded; interference detection, mass and envelope per
  configuration; reopened with no rebuild error. The blade goes in and comes out folded (in the open pose the stop
  tail rides onto its wall over the first 2.5 mm of a straight pull; nominal solids, no play).
- **Hardware.** The 6.4 x 12 x 1.6 washer (Bossard BN 715, DIN 125 A for M6; read on its sheet) is a candidate with
  conditions: on an M5 screw it can sit 0.70 mm off centre and then leaves the flat seat ring by 0.20 mm.
- **Specimen of A1.** Inside the knuckle its parts lie on the full rotor's parts (every differing point lies beyond
  the specimen's print flat) and on the reference specimen's to 0.031 mm. Print poses were compared in the slicer
  (29 candidates): the clevis keeps its pose without a brim, the tongue is turned onto its other edge so that its
  working stop flank prints on its own layers; open points are the bore crowns, the tail's other root over support and
  a tongue with almost no flat on the bed. Turkish start-here note, operator note and observation form
  (`specimen/`). The first physical experiment is unloaded assembly and measurement.

## Revision B3: one thickness ramp, a buildable pivot and hub, and the complete fold cycle (2026-12-06)

Record: `reports/prototype_13in_20261118/fold_dynamics_20261205/` (`README.md`, `TABLES_B3.md`, `DYNAMICS.md`,
`REVIEW.md`). Physical qualification is false; nothing was printed, purchased, measured, run on a motor or sent. A1
stays frozen as issued; the record builds revisions B1 to B5 from it and selects B3.

- **Generator levers** (`pyfoldable/prototype/clevis.py`). `blend="envelope"` (one thickness ramp through the knuckle
  stations with shape-preserving quintic segments, instead of two eased steps with a plateau), `face_land_mm` (an
  annular land around the pin on the cheeks' slot faces, 0.15 mm set back outside it), `fold_relief_deg` (the outer
  blade's fold-side shoulder corner cut back; at most 15 deg), and `specimen(..., tongue_flat="far_side")` with an
  `edge_gauge` body (the tongue part stands on a flat cut from its own far edge, so its fold-side edge is the rotor's).
  At their defaults every earlier joint keeps its identity. `clevis_kit.PIVOT_HARDWARE["S5C"]` is the S5 stack with
  sizes read on standard and catalogue pages; `clevis_kit.pivot_float` adds up the three clearances between hole,
  sleeve, screw and washer.
- **B3 against A1.** The envelope law lowers the steepest spanwise thickness change to 0.94 and the largest curvature
  to 0.87 of A1's; camber line, pitch and chord are the parent's. The exported STEP skin was read back on three
  spanwise lines: no tangent break and no step outside the knuckle at 0.25 mm resolution in R0, A1 or B3. Seat rings
  of 14 mm keep the 12 mm washer on the flat in every position of its 0.55 to 0.81 mm float. B2 (a shorter thickened
  zone) is steeper than A1 and was not selected.
- **Fold end.** Bisection puts the first contact of the nominal solids at 86.70 deg (the 1 deg sweep's "87 clear"):
  the outer blade's lower skin beside its shoulder on the inner blade's fold-side edge. The joint has no designed
  fold-end stop. A positive clearance of 0.5 mm along the path is stated as the requirement; the angle that leaves it
  is in the private record. A 10 deg corner relief (B4) gains 0.35 deg, because the contact lies about 9 deg along
  the shoulder; more fold does not shrink the packed envelope before 120 deg (the packed length is the same from 80
  to 120 deg; its value is private since 2026-12-08, see `joint_continuity_20261208/PRIVACY_AUDIT.md`).
- **Fold cycle** (`pyfoldable/dynamics/skew_hinge_cycle.py`, a contract of its own; `DYNAMICS.md`). A rigid outer blade
  on the tilted pin under prescribed speed histories, Coulomb friction with a static state, rigid stops. Under assumed
  friction (0.2 to 0.6): the blade opens and seats in all 54 runs; nothing releases it at steady speed; it folds only
  through the angular-acceleration torque of a rundown (8 of 9 states for 0.3 s and 1 s, 1 of 9 for 10 s), and only
  if it is captured at the fold end. A return spring of about 3 N-mm at the folded stop and at most 0.3 N-mm per degree
  closes every run with the spring; three of nine friction and contact states have no static window. No spring is
  drawn. The planar formula overstates the seating torque by 12 %.
- **Hub and root** (`tools/hub.py`). A collared round shank on each inner blade, clamped in a split hub by four M4
  screws; every screw path is checked against both roots. The motor side is a set of parameters, not a design.
- **Assembly and motion** (`tools/sw_rotor.py`, `tools/played.py`). A native SolidWorks rotor of 24 named components
  (hub halves, blades with root shanks and outer blades as labelled STEP imports; pivots and clamp screws as native
  parts), seven configurations, no interference in any; SolidWorks finds the fold clear at 86.7 deg and touching at
  86.8 deg. Motion Analysis is licensed and was run on one speed history with a frictionless pin: open, seat, release
  on the rundown, fold, the same sequence as the fold-cycle model. With play: 81 poses, 1476 states, none unresolved,
  clear from 15 to 86 deg, no binding; a folding blade cannot reach the hub or the other blade.
- **Contact model.** A1 has solutions of its own: tension across the layers at the tongue hole's wall, 0.90 on the base
  mesh and 1.05 with the contact regions at 0.6 mm (rising: an unconverged contact peak, neither a failure prediction
  nor a margin). B3's and B5's runs converged in the solver but miss the load balance about the span axis and are not
  counted. Compared like for like, B5 (B3 with 0.25 mm chamfers at the hole entries) reads 7.6 MPa on both meshes
  against B3's 9.7 and 11.2: the chamfer is the first structural change to carry forward, once counted solutions
  confirm it.
- **Specimen and the second CT4 print.** The B3 specimen was sliced in its poses (39 of 39 requirement rows; the
  tongue stands on its own flat; open points: the tail's other side over support, bore crowns, stair steps on the stop
  face); Turkish start sheet, operator note and unloaded measurement form are in `specimen/`. The second CT4 print is
  recorded as the owner stated it (CT4, moved by hand); its photographs were not found on the machine; hypotheses and
  a bench form are in `ct4_second_print/`.

## Revision C1: the distal tip and a folded-position stop (2026-12-06)

Record: `reports/prototype_13in_20261118/tip_fold_refinement_20261206/` (`README.md`, `KARAR.md` in Turkish,
`COMPARISON.md`, `REVIEW.md`). Physical qualification is false; nothing was printed, purchased, measured, run on a motor
or sent. B3 and every issued kit stay as they are; C1 is a geometric candidate with no strength statement.

- **Why B3's tip was hooked and blunt.** Blunt: the planform's stations stop at 0.98 R and that section is held to the
  tip radius, while the source table tapers to a point. Hooked: the outer loft ran a spline through evenly spaced
  sections of which the last three were that same held section after a swept leading edge; in the exported solid the
  leading edge leaves the held section by 0.77 mm and reverses. Shown by a controlled change, not by appearance.
- **Generator levers.** `ClevisSpec.tip_loft="stations"` ends the spline on the planform's last station and continues a
  held section as a ruled prism (T1: 0.012 mm off, no reversal). `PrintRule.min_chord_mm` with
  `source_blade.design(outer_fraction=1.0)` is a tip finish (T2): outboard of 0.98 R the stations follow the source
  table to the tip radius on an even grid, and the chord is lifted by a quadratic in the chord to 4 mm at the tip, at
  the table's trailing edge; nothing inboard changes, and a floor that would lengthen an inboard chord or bulge the
  taper is refused. `ClevisSpec.fold_stop_deg` cuts a bounded bite from the outer blade's fold-side shoulder corner
  (the inner blade's outline at the stop pose, set off by 0.5 mm), leaves a pad on it and cuts a 0.3 mm facet on the
  inner blade's nose that the pad meets at the stop angle; `build()` refuses a bite over 25 deg of arc, over 8 mm of
  reach, touching its sector's limits or removing nothing. At their defaults every earlier joint keeps its identity.
- **Two fixes in shared code.** `mass.solid_props` integrates adaptively (the kernel's fixed-order integral read thin
  spline skins 0.2 to 1 % off; issued records keep their numbers). `cad.tessellate` meshes a body whose flat face
  carries seams of a few hundredths of a millimetre by merging faces that lie on one surface.
- **C1 = tip finish + stop at 100 deg.** Fold end 100.00 deg on the nominal solids (B3: 86.70 deg, first contact of
  two corners with no stop): +13.30 deg. Without pad and facet the joint touches later than the stop; at the stop every
  other surface is 0.5 mm away. The bite takes 63.8 mm3 and leaves 0.848 of the outer blade's section on a shell just
  outside the wall radius (plane cuts through the corner itself lose more: 0.72 of the area, 0.30 of the out-of-plane
  modulus); bore, seats, cheeks, tongue, tail, deployed stop and root are B3's. Stops at 90 and 95 deg
  were built as well; beyond 100 deg the cut stops being a corner (105 deg: 156 mm3, 0.77).
- **Checks.** Full-blade fold sweep clear to 100 deg; native SolidWorks rotor (24 components, 7 configurations)
  without interference at 100.0 deg, reopened and rebuilt without error; its STEP re-exports equal the generator's to
  two parts in a million; hub and roots unchanged and clear. Fold with combined play (81 poses, 1722 states, none
  unresolved): every pose clear from 15 to 99 deg, the earliest contact at 99.75 deg and on the pad. A first version of
  the stop failed this check (the bite ended at the wall circle and the facet was too short for the pad's oblique
  approach); both were corrected and a test with the pin's float now holds it.
- **Costs and limits.** The packed rotor does not get smaller (the same length at 87 and at 100 deg; width +0.36 %,
  height +3.77 % on the same bodies; sizes in millimetres are private). In five representative fold-cycle cases the blade still opens and seats, but reaches the deployed
  stop with 1.40 to 1.45 times the kinetic energy and 1.17 to 1.19 times the shaft impulse. No contact solution was
  made (the load-balance gate is not repaired and was not relaxed). The tip's aerodynamic effect is not evaluated: the
  rotor route's stations end at 0.98 R. Slicing shows the 0.3 mm facet as 0.2 mm terraces, the 4 mm tip end at the
  limit of a 0.4 mm nozzle, and that the B3-type specimen cannot show the stop (its facet falls on the edge gauge).
  B5's hole-entry chamfer stays a separately identified option outside C1.

## Design candidate S95R: the deployed joint surface, the load accounting and the stop angle (2026-12-08/09)

Record: `reports/prototype_13in_20261118/joint_continuity_20261208/` (`README.md`, `KARAR.md` in Turkish, `REVIEW.md`,
`PRIVACY_AUDIT.md`). Physical qualification is false; nothing was printed, purchased, measured, run on a motor or sent.
C1 and every issued kit stay as they are.

- **The owner's defect.** The daylight in the deployed joint was mainly beside the cheek band, not the tail's pocket: the
  generator kept a cheek only where both cheeks were thick enough. Generator levers, all off by default:
  `ClevisSpec.cheek_fill_mm` (each cheek kept where it alone is thick enough; fixed), `tongue_fill_mm` (the tongue's layer
  filled where a cheek is missing; turns with the outer blade) and `tongue_fill_flush` (that fill raised to the skin where
  `sweep_free_regions` finds no cheek on its path through the fold). Through-openings fall from 11.8 % to 2.4 % of the
  joint window (`tools/openings.py`). The joint is not flush: a step is left at the trailing edge on the tail's side, and
  no lever acts outboard of the pin.
- **Load accounting.** The earlier contact solutions were rejected by a correct equilibrium check: the linear coupling
  kept undeformed lever arms under a rotation of about four degrees. The beam-spider coupling with the path hold at the
  coupled patch gives accepted solutions without a widened tolerance (`rotor_fe.coupling_forces`, `failure_class`;
  `tests/prototype/test_rotor_fe_coupling.py`).
- **Stop angle.** The folded stop's bite leaves the tongue's rim at a sharp inside corner that governs the tongue's
  tension. `ClevisSpec.fold_stop_root_mm` rounds it by removal. With a 1.0 mm root, 100 deg stays just over the
  exploratory line and 95 deg is under it; the packed length does not depend on the last five degrees. The design
  candidate is S95R: the three surface levers, the stop at 95 deg, the root radius. The tongue's hole is at the line in
  every design and no peak is mesh-converged: strength is not shown.
- **Flow.** A reduced local model (OpenFOAM slab, no rotation, no winner confirmed) puts the opening drag on the
  through-openings the fixed fill closes, most of the remaining lift loss behind the cheek band (the flat tongue layer
  against a cambered, thinning section), and half of the remaining drag on the pivot stack. A low-head screw on the
  suction side is adopted in the parts list; a flush pivot is a different pivot.
- **Specimen.** `clevis.specimen(..., tongue_flat="far_side", clevis_flat="far_side")` puts pad and facet on their own
  assembled parts (no gauge). Turkish operator note and blank form are in `specimen/`.

## Study for the next joint revision: a lower pivot and the slot's fit (2026-12-09)

Record: `reports/prototype_13in_20261118/joint_revision_study_20261209/` (`README.md`, `KARAR.md` in Turkish, `REVIEW.md`,
`slot_fit.json`). A study, not a design: `ClevisSpec` is unchanged, S95R and every issued kit keep their identity, nothing
was built, printed, purchased or measured.

- **Pivot.** Concepts compared on catalogue sizes read on their sources. Recommended for the next specimen: T4C
  (`clevis_kit.PIVOT_HARDWARE["T4C"]`, a proposal): the sleeve as a threaded spacer of the same diameter with a washer and an
  extra-low head on each face and no nut, washer and head 1.9 mm over each face instead of 2.5 and 3.7, on S95R's unchanged
  bores and seats.
  A flush pivot was not found: with catalogue parts it costs the cheek's bearing length or section thickness. Open: two
  short threads, no flow case.
- **Slot.** `tools/slot_fit.py` reads the generator's sections against the three-layer stack. Thickness limits the fit, not
  placement: no shift, lean, cone or lap radius closes the suction side, and the skin steps down by the thinnest cheek plus
  the clearance wherever the stack ends. Recommended bounded lever for the next increment (not built): the layer leaned
  about 3 deg about the span axis, trailing side toward the suction side. It is a geometric proxy; the one earlier flow
  case it can be read against says the pressure side is not where the lift loss sits, and the lean gives up fixed cheek on
  the trailing suction side.
- **Carried, not solved:** the tongue hole's contact peak and mesh convergence; they are the first item of the next
  increment's list in the record.


## Next full-size prototype: from the measurements to the print

1. **Coupon (F1S kit, Ø4.0–4.4 mm).** Rate the holes and pick the smallest running fit. E's coupon may also be
   printed to calibrate the printer; it is not required.
2. **Fit pair (F1S kit)** at that clearance: assemble it with the Ø4 pin set, and measure a, Δ (≥ 3 repeats),
   friction, stop seating, the folded-stop angle and the masses. Fill the record.
3. **Apply the record** with kit F1S selected. The basis is direct. Build F1S and read the clearance tab.
   - **At δ = 6.5 mm**, F1S's nominal gap at the governing point is 0.58 mm. The verdict needs roughly
     a + 24 mm · φ ≤ 0.58 mm − margin; with the typical margin, a + 24 mm · φ ≤ 0.41 mm, for example a = 0.1 mm and
     φ ≤ 0.75°.
   - **If it passes**, export F1S from the page with the record applied. Its `design.json` carries the measured play
     and its basis. Print the full rotor: the hub with both proximal segments, two distal segments and two Ø4 pin
     sets.
   - **If it fails**, the page reports the with-play offset (at most about 7.5 mm with the worst-case model). Choose δ'
     (rounded up to 0.5 mm), generate the fit kit for F1S at δ' in the page, print and measure it, and repeat this
     step. The record from δ = 6.5 mm is only transferred evidence for δ'.
4. **Stop.** If the stop does not seat, or the folded stop is short of the required travel, correct the stop
   geometry and repeat steps 2 and 3 before any full-size print.
5. **Blade shape: the main trade-off** (equal thrust at equal inflow, fail-closed BEM; see the decision section in
   `docs/prototype_13in_aero.md`):
   - E (6.0 mm) needs about ×1.22 the RPM and ×1.11 the power of the unmodified 13×5.5-class blade.
   - F1 (6.5 mm; zone chord ×0.85, twist ×0.6) needs about ×1.15 and ×1.06.
   - F2 (8.5 mm; zone twist ×0.7) needs about ×1.10 and ×1.04.
   - The reference needs 10 mm.
   - All four fold to about 206 mm at 140° (89 mm wide), and the offset needed is the same at 110° and 140° except
     for E.
6. **Structure first.** Every useful operating point is above every option's SF 2 limit (about 2800–3300 RPM) with
   the Ø3 pin and the 4 mm nose. A stronger joint is the next mechanical change, whatever offset is chosen.
7. **Recommended next full-size candidate:** F1, at δ 6.5 mm with a 140° fold; its strengthened joint is F1S (below).
   - **Why F1:** it is 0.5 mm above the 5–6 mm target, keeps the 206 mm folded envelope, and halves E's
     aerodynamic penalty. Structurally it is close to E.
   - **Measurement:** E's kit stays the first physical experiment, because its joint is nearly F1's (same pin, boss
     and gap; δ 6.0 against 6.5). Its play transfers to F1 for exploration only. Before a full F1 rotor, print F1's
     own fit pair (the page's kit generator) for the direct verdict.
   - **If the owner rejects F1:** F2 is the choice if a larger step is acceptable; E if the step must stay ≤ 6 mm.
   - **Not settled by the model:** the static performance (diagnostic only) and the joint-step flow effect
     (unresolved). A printed A/B thrust test settles both.

## Strengthened F1 candidate (F1S): one coherent joint

> **Withdrawn for the stop root (2026-11-26).** Every stop-nose-root limit and stop-root-limited envelope in this
> section assumed the full nose column as the root. Measured on the solids, the nose is fused to the blade through
> far less (F1S: 2.1 of 17.1 mm²). Those limits and envelopes are withdrawn. The joint review below and
> `reports/prototype_13in_20261118/joint_review_20261126/README.md` give screening estimates in their place, not
> limits. The numbers here are kept as published.

**Aerodynamic baseline: F1.** Twist ×0.86, with a ±45 mm hinge zone (chord ×0.85, twist ×0.6), at δ = 6.5 mm and a
140° required fold. 6.5 mm is a **nominal** offset:

- the nominal requirement is 6.42 mm, a 0.58 mm gap at 106°;
- with the worst-case play model it is 7.46 mm (−0.96 mm at 140°, `compromise_options.csv`).

That with-play verdict is decided only by play measured directly on F1S's own fit pair. At 6.5 mm it needs roughly
a + 24 mm · φ + k·u ≤ 0.58 mm.

**Sizing in the actual assembly** (`study.joint_sizing`, `F1S_sizing/joint_sizing.csv`): 29 variants, each built
and swept over the full fold. Each row records:

- every single-lug check and its speed limit at SF 2;
- the folded stop;
- the clearance needed;
- the centrifugal seating, the stop force, mass and printability.

What the grid shows:

- **Nose depth breaks the fold.** A deeper stop nose (5 or 6 mm instead of 4 mm) is stronger in bending, but it
  meets the proximal earlier. The folded stop falls from 144° to 138° and 134°, so it would block the required 140°.
  **The nose depth stays at 4 mm.**
- **Nose extension works.** Extending the nose and pad 4 mm ahead of the leading edge, instead of 2 mm, doubles the
  nose width. It also lengthens the lever from the pin, so the stop force drops from 66 N to 54 N at 6000 RPM. The
  nose-root limit rose from 3100 to 4700 RPM as published (both **withdrawn**), and the fold is unaffected (144°).
- **Then the pin governs.** With the stronger stop, the Ø3 pin limits the joint in bending (about 3900 RPM). A Ø4 pin
  raises that to about 6050 RPM.
- **Ø5 gains nothing.** The bigger hole in the same boss lowers the lug's hole-edge peak limit (5540 against
  5750 RPM), and it adds 2 g.
- **A larger boss (R_b 6.5 mm) cannot be built.** It leaves no blade under the stop pad at the joint's leading edge.

**The chosen joint (F1S)**, `study.F1S_PARAMS`, in `F1S_candidate/` and `fit_kit_F1S/`:

| Item | F1S | F1 (Ø3 pin, nose 2 mm ahead) |
|---|---|---|
| Pin set | ISO 2341-A Ø4 (head Ø6 × 1), 13.28 mm under the head; 2 × DIN 433 4.3 × 8 × 0.5; DIN 6799 size 3.2 | Ø3 set |
| Hole, boss, relief | Ø4.2 (clearance 0.2, chosen from the coupon), R_b 5.5, relief 6.1 mm | Ø3.2, 5.5, 6.1 |
| Lugs, gap, stack | 5.16 / 5.38 mm, g 0.3, stack 10.84 mm | about 4.9 / 5.1 mm |
| Stop | nose 4 mm deep, 4 mm ahead of the LE; pad 4 mm | nose 4 mm deep, 2 mm ahead |
| Folded stop / required travel | 144° / 140° | 144° / 140° |
| Seating | distal CG 3.23 mm aft of the pin: seated at every speed | seated |
| Mass | blade 25.41 g (distal 3.53 g, pin set 1.95 g) | 24.5 g |
| Limits at SF 2, centrifugal only | nose root 4700, lug FE peak 5750, pin bending 6050, bearing 6380, net section 7880 RPM | nose root 3100, pin bending 3840 RPM |

**Tolerances:**

- The hole clearance comes from the F1S coupon (Ø4.0–4.4 mm). The fit pair is exported at 0.1, 0.2 and 0.3 mm.
- The lug gap stays at 0.3 mm. With about ±0.1 mm z variation per printed face, a 0.2 mm gap could bind.
- The verdict margin adds k = 2 times the measured play uncertainty and the print variation.

E's kit can calibrate the printer (hole shrinkage, face flatness, friction trend). It is neither a prerequisite for
F1S nor evidence about it.

**Operating envelope** (`F1S_candidate/operating_envelope.csv`; **withdrawn**, because every row is limited by the
stop-nose root as published): the highest speed at which every check held at SF 2 and the distal stayed seated. The loads are centrifugal plus the distal's own BEM thrust and in-plane drag. The
assumptions are the declared exploratory PLA allowables, the steel pin values and ISA sea-level air; the table is
for one rotor with two blades.

| Condition | F1S max RPM | Inflow V | Rotor thrust | Shaft power | Limited by | F1 baseline max RPM / thrust |
|---|---|---|---|---|---|---|
| J 0.20 (fail-closed) | 4750 | 5.2 m/s | 3.61 N | 39 W | stop-nose root | 3125 / 1.42 N |
| J 0.25 (fail-closed) | 4740 | 6.5 m/s | 2.86 N | 35 W | stop-nose root | 3125 / 1.04 N |
| J 0.30 (fail-closed) | 4730 | 7.8 m/s | 2.00 N | 29 W | stop-nose root | 3120 / 0.65 N |
| static (clamp diagnostic, **not supported**) | 4760 | 0 | 5.94 N | 46 W | stop-nose root | below polar coverage |

Notes on the envelope:

- **Supported band.** The polar data starts at about 3000 RPM, so the fail-closed band is 3000–4750 RPM.
- **Distal loads at the limit.** At 4750 RPM the distal carries about 1.0 N of thrust and 0.18 N of drag per blade,
  and the stop carries 33 N.
- **Not included.** Fatigue, creep, impact, gusts and the joint-step flow effect are not in these numbers.

### Remaining trade-off

- **Offset.** 6.5 mm nominal. It becomes about 7.5 mm if the measured play is as large as the worst-case model.
  The measured play decides; a design at 7.5 mm would make the measurement moot but is 1.5 mm above the target.
- **Folding.** 140° is kept, because the nose depth is fixed at 4 mm. Strengthening further by nose depth would cost
  travel (138° at 5 mm); by extension it adds a larger bump ahead of the leading edge.
- **Performance.** F1's blade needs about ×1.15 the RPM and ×1.06 the power of the unshaped 13×5.5-class blade at
  equal thrust and inflow. As published (**withdrawn**), the strengthened joint lifted the structural speed from
  about 3100 to about 4700 RPM, so
  F1S can reach roughly 2.5 times F1's thrust within the same safety factor. The 4 mm nose ahead of the leading edge
  is a local aerodynamic disturbance that no model here resolves.

### Owner information needed to turn the what-if cases into an operating requirement

- **Motor and drive:**
  - the motor model and KV;
  - its rated and peak current or power;
  - the ESC and the battery (cell count and voltage range).

  With these, `core.motor_bem_coupling` gives the loaded RPM and torque on F1S's BEM model.
- **Thrust requirement:**
  - the required thrust per rotor for static or hover, and for the flight case(s);
  - the aircraft mass;
  - the number of rotors;
  - the thrust-to-weight margin.
- **Flight conditions:** the forward-speed range, so J; altitude or temperature; the duty cycle (time at maximum
  power).
- **RPM limit:** the maximum RPM, including fault or over-speed cases the controller allows.
- **Folding scenario:** whether the blade folds in flight or only for stowage, and the minimum deploy RPM the
  friction measurement must meet.
- **Structural policy:** the required safety factor, the fatigue life (cycles or hours), and the printer and
  filament data that replace the exploratory allowables.

**Compactness by fold angle.** The *Prototip* page lists, for each fold angle:

- the envelope diameter of the folded rotor, and its length and width;
- whether the 4 mm nose, as the folded stop at 144°, allows that angle;
- the offset needed, nominal and with play.

The table is in the *Açık hizalama ve katlı zarf* tab, and is also given in the PR.

Owner decisions remain: the required fold travel, the pitch, the speed, the motor and the thrust.

## Measurement plan for the first print (before operating tests)

1. Hole coupon and fit pair: follow `fit_kit_E/README.md`. E is the next compact candidate; `fit_kit_B/` is the
   reference. The coupon picks the running fit; the fit pair gives play, friction and stop seating.
2. Weigh each printed part and the hardware. Measure the distal CG (balance on a knife edge in two directions) and
   its inertia about the pin (bifilar or compound-pendulum swing). Compare with `summary.md`.
3. Measure lug thicknesses, the assembled gap g and the radial play. Measure the tip droop and wobble with the pin
   horizontal and vertical, and compare with the play model.
4. Friction: torque to start and keep folding (a spring scale at a known radius), dry and lubricated, pin axis
   vertical and horizontal.
5. Stops: the open-stop seat (flatness, contact witness with marking paste), the folded-stop angle (the nose) and
   whether the travel matches the clearance check. Note any rubbing location and angle.
6. Only then: static centrifugal-equivalent pull test of the joint, then a spin test with a guard at a speed well
   below the reported limits. Both need the owner's motor and target speed.

## Decisions that depend on the owner

- **Maximum speed, motor and required thrust.** These set the operating loads, the strength verdicts and the BEM
  point. They are not supplied; the what-if speeds are used.
- **Printer model, material grade and process.** These replace the exploratory allowables and the default
  256 mm bed.
- **Required fold travel:** assumed 140°; the template declares 180°. A deeper fold needs a shallower nose (weaker
  stop) or a different stop.
- **Accepted deployed step and blade shape:**
  - 6.0 mm with lower pitch near the joint (E);
  - about 10 mm on a 13×5.5-class blade without shaping;
  - 9.5 mm on a flatter blade (B, 3.8 in at 0.75R);
  - 12.5 mm on the template blade (6.3 in at 0.75R);
  - 5.5 mm with a 50° fold (A).
- **Hub/motor interface:** the hub is a placeholder (Ø30 × 12 mm, Ø5 bore).
- **Pin procurement:** a turned ISO 2341-A pin with a DIN 6799 groove, or an alternative (for example a grooved
  Ø3 shaft with two E-clips).
