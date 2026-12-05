# Clevis/tongue joint development, 2026-11-26: from the engineer's concept to the CT1 specimen

The independent engineer's integrated clevis/tongue concept (`FoldableTest.f3d`) is the primary design direction
from this date. This record develops it into a parametric joint on the 13×5.5-class reference blade, shows what a
flush fixed-axis joint can and cannot do, selects one revision (**CT1**) and carries it to a short test specimen.
F1S and F1S-R1 stay as comparison baselines.

**Physical qualification is false for everything here.** CT1 has not been sliced, printed or tested. Every number is
geometry, a hand calculation, or a linear contact solution with exploratory material values. Speeds are reference
cases or screening estimates; none is a limit or a permitted speed.

> **Corrections of 2026-11-27** (the text below is kept as issued; the
> [follow-up record](../clevis_surface_strength_20261127/README.md) has the corrected work):
>
> - **"No flush fixed-axis candidate / joint can reach 140°"** (§1, §4, §5, §12) is too broad as worded. What §4 shows:
>   within the **672 law candidates** searched — pin normal to the local chord plane, circular lap disc of at most
>   1.5 chords, straight parallel blade edges — none reaches 140° and stays seated. Tilted pin axes (a tilted axis is
>   still a fixed axis) and other lap contours were not searched. The travel law is a screening relation under those
>   assumptions, not a proof about every flush joint.
> - **The centrifugal load does have a component along the pin.** The pin is normal to the local chord plane and so
>   tilted from the shaft; the chord-wise part of the field Ω²(x, y, 0) acts along it: about 1.9 N for CT1 at
>   6000 RPM (`pin_axial_force_n`). The follow-up record traces where it goes.
> - **"102.25° with the joint's play taken up"** came from seven single perturbations, each at its own maximum. It is
>   not a worst case: the clearances act together. The follow-up record uses combined extreme poses.
> - **"≈ 5180 RPM"** was a linear extrapolation of one pull case with the pin at the hole diameter (no clearance) and
>   the load tab held sideways. With the pin at its real diameter and no constraint at the tab the same quantity is
>   higher (28.8 MPa at 188 N instead of 26.9 MPa); see §5 of the follow-up record. Neither figure is a limit.
> - **Protocol control.** `clevis_kit.classify` compared every pull with the metal-pin maximum, so a printed-pin
>   record at 60 or 80 N carried no warning. Fixed; a record of this kit (schema `/1`) above the printed-pin step is
>   now always flagged, because its free-text pin entry cannot be verified.

## 1. Result in brief

| Question | Answer |
|---|---|
| Selected revision | CT1: flush clevis/tongue at r = 99 mm, pin normal to the local chord plane, **folds forward**; joint `03bb91cae741`, specimen kit `c94aa763f6f1` |
| Fold | clear to **103.75°** on the solids, full rotor, no unresolved pose (law: 100.0°); **102.25°** with the joint's play taken up |
| Open stop | a tail on the tongue bears on the clevis wall, 20 mm from the pin; the centrifugal load presses the blade onto it (94 N·mm at the 6000 RPM reference case) |
| Load path | tongue in double shear between two cheeks, one Ø4 pin through three Ø4.2 holes, retained by a head and a clip |
| Lowest screening estimate | largest principal stress at the tongue hole (contact solution), ≈ 5180 RPM at safety factor 2 (not a limit) |
| Working target of 140° backward | **not met**: no flush fixed-axis candidate meets it on this blade (§4). CT1 folds 104° forward |
| Folded envelope | circumscribed Ø235 mm, box 235 × 117 × 30 mm; deployed Ø330.2 mm, 19 mm high |
| Next physical step | print the CT1 specimen (two plates) and run its four-question protocol; nothing was sent to the operator |

What the supplied concept could not do, and what CT1 changes:

| Problem reproduced on the supplied file | CT1 |
|---|---|
| backward fold blocked at 0°, forward clear only to 72° | forward clear to 103.75° (backward stays blocked: that is the stop) |
| centrifugal moment lifts the blade off its stop (+201 N·mm) | centrifugal moment seats it (94 N·mm) |
| holes Ø5 in the tongue and Ø3 in the cheeks; no pin, no retention | three Ø4.2 holes, Ø4 headed pin with a clip groove |
| pin parallel to the shaft through a pitched section | pin normal to the local chord plane, so the three layers are flat plates |

## 2. Conventions

- Blade frame of the repository: hub axis z, thrust +z; blade along +y; leading edge at −x. The rotor turns
  counter-clockwise seen from +z. Lengths in mm, forces in N, moments in N·mm.
- Fold angle θ about the pin axis **n**: **+ forward** (tip toward the leading edge), **− backward**. θ = 0 is the
  open (deployed) reference pose, with the blade sections continuous across the joint.
- Hinge frame at the pin point P: **u** along the chord toward the trailing edge, **v** span-wise outboard,
  **w = n = u × v**. A positive θ turns +u toward +v.
- CT1: P = (4.50, 99.00, −0.53); n is tilted 14.63° from the shaft axis (the local twist), in the x–z plane.
- The engineer's file uses blade along −x with the leading edge at −y; + about its z axis is forward there too.
- "Flush": the two blade segments share one surface when open. There is no axial offset. The knuckle itself is
  thicker than the blade and stands proud (§5.1); that is stated wherever flushness is claimed.

## 3. The supplied concept, reproduced

`../joint_review_20261126/tools/evaluate_f3d.py` rebuilds the inner blade, the outer blade and the hub from the
archive's B-rep data and measures them. Source: `FoldableTest.f3d`, SHA-256 `1b6367c2…21dbf9cb`, not in the
repository (third-party work).

**How far the rebuild is verified.** The 40 B-rep vertices of the two blade bodies lie within 0.005 mm of the rebuilt
surfaces. Vertices sit only at corners, so the check was extended to the faces: 519 vertices of Fusion's own display
mesh of the two blade bodies, blade skin included, lie within **0.008 mm** (95 % within 0.002 mm). The hub is rebuilt
as a plain bored cylinder; its 192 mesh vertices are up to 3.07 mm from it and are reported, not gated. The hub only
enters the angle at which the folded blade reaches it.

| Quantity (rebuilt solids) | Value |
|---|---|
| Rotor | tip radius 165 mm, hub Ø40 mm, hinge at 66 mm, pin parallel to the shaft at 30 % chord |
| Joint | tongue 3.0 mm in a 3.6 mm slot; tongue radius 16.0 mm, wall 16.3 mm; cheeks 2.30 + 2.24 mm |
| Backward fold | first overlap at −1°: the butt stop closes the backward direction |
| Forward fold | clear to **72.0°**; the file's own 86° pose overlaps by 7.5 mm³; the hub is reached at 148° |
| One kernel failure | the pose at −5° returned no solid between two overlapping neighbours (coincident skins); it is recorded as failed, not as clear |
| Outer blade | 10.35 g; centrifugal force 381 N at 6000 RPM |
| Centrifugal moment about the pin | **+201 N·mm, away from the stop**; equilibrium 1.57° forward of the open pose |
| Holes | tongue Ø5, cheeks Ø3; no pin, bushing or retainer modelled |
| Rocking bound from the gaps | 1.07° |

The 60° screenshot and the 86° pose in the file are therefore not evidence of a 140° travel: the solids meet at 72°.

## 4. Two laws that set the design space

Both laws were derived first, then checked against solids (the supplied file and seven built candidates).

### 4.1 Travel of a flush fixed-axis joint

Inside the wall radius R the two bodies are layered (tongue between cheeks) and pass each other. Outside R both
blades are full thickness in the same surface. Folding toward the edge that lies a distance d from the pin, the
outer blade's edge meets the inner blade's edge on the circle of radius R when

    θ_free = 180° − 2·asin(d / R)     for R > d,     0 otherwise.

Inverted: R(θ) = d / sin((180° − θ)/2); 140° needs R = 2.92·d.

- Supplied file: d = 13.2 mm to the leading edge, R = 16.3 mm → 71.9° (solid sweep: 72.0°).
- The law ignores the edge clip and the thinning of the section toward its edge, so solids give a few degrees
  more: CT1 100.0° → 103.75°; the backward finalist 70.5° → 84.25°. The law is the conservative side.

### 4.2 Centrifugal seating

For the outer blade (mass m, first moments S = ∫(x, y) dm about the hub axis) the centrifugal field Ω²(x, y, 0) dm
gives, about a pin at P and about the shaft direction,

    M_z = Ω² (P_y·S_x − P_x·S_y).

The blade turns toward the side of the pin on which its centre of gravity lies relative to the radial line through
the pin. The joint is **seated** when that moment acts against the fold direction, onto the stop; the component
about the tilted axis n is used.

On the reference blade at r = 99 mm the moment changes sign at a pin position **3.87 mm aft of the quarter chord**
(strip model), with a slope of **−173 N·mm per mm** at 6000 RPM (right panel of the figure).

![Travel law and centrifugal moment](travel_and_seating.png)

### 4.3 What the two laws do together

| Fold direction | Seating needs the pin… | Edge the fold closes on | d at r = 99 mm | R for 100° | R for 140° |
|---|---|---|---|---|---|
| forward (the engineer's) | aft of 3.87 mm | leading edge | ≈ 12.1 mm | ≈ 18 mm | ≈ 35 mm (2.3 chords across) |
| backward | ahead of 3.87 mm | trailing edge | ≈ 19.8 mm | ≈ 30 mm | ≈ 58 mm (3.8 chords across) |

The chord there is 30.4 mm. A lap disc of 2.3 to 3.8 chords is no longer a blade joint. **A flush joint on a fixed
axis cannot reach 140° on this blade, in either direction, and stay seated.** The obstruction is the full-thickness
blade outside the lap radius; for 140° forward at R = 18.8 mm the leading edge would have to be 6.4 mm from the pin
instead of 12.1 mm.

A third consequence concerns the folded size. Once the folded tip is inside the knuckle's circle (θ ≥ about 96° for
this layout), the circumscribed diameter is 2·(r_h + R) and no longer depends on θ. Travel beyond that only narrows
the folded box. 140° is a working target, not a confirmed requirement, and this is what it would buy.

## 5. Bounded design study

`tools/study.py`. All candidates, the rejected ones included, stay in `law_grid.csv` and `clevis_study.json`.

**Law grid (no solids):** fold direction (2) × hinge radius (66, 82.5, 99, 115 mm) × pin position (0 to 10 mm aft of
the quarter chord, 0.5 mm steps) × lap radius sized for 72°, 100°, 120° and 140°: **672 candidates, 0 meet all three
criteria** (140° travel, seated by the centrifugal load, lap disc at most 1.5 chords). Each row carries its reason.

**Solid cross-checks:** seven joints were built as B-rep solids and swept (2° steps, first contact refined to
0.25°). A pose counts as clear only when the intersection is empty **and** cutting one body out of the other
leaves its volume unchanged; a failed boolean or a disagreement between the two is an unresolved pose, and the free
range ends at the first pose that overlaps or is unresolved. None of the seven had an unresolved pose; all are clear
when open and all engage their stop, at the tail, when turned 1° backward.

| Candidate | Change from CT1 | Law | Solid sweep | Outer mass | Seating at 6000 RPM | Folded Ø × width (law) | Why not selected |
|---|---|---|---|---|---|---|---|
| **CT1** | — | 100.0° | **103.75°** | 4.04 g | 94 N·mm | 235 × 130 mm | selected |
| CT1-shaft | pin parallel to the shaft | 101.9° | 106.5° | 3.67 g | 160 N·mm | 235 × 129 mm | layers cut obliquely through the pitched section; kept as the nearest option if a shaft-parallel pin is required |
| CT-R16 | lap radius 16 mm | 84.3° | 88.25° | 4.01 g | 100 N·mm | 249 × 132 mm | tip stays outside the knuckle circle: larger folded diameter |
| CT-R22 | lap radius 22 mm | 114.4° | 118° | 4.10 g | 85 N·mm | 242 × 120 mm | 14° more travel for a disc of 1.47 chords and a larger folded diameter |
| CB-R24 | **backward**, pin 3.0 mm, lap 24 mm | 70.5° | 84.25° | 4.14 g | 150 N·mm | 272 × 125 mm | disc of 1.6 chords for 84°; shows the cost of the backward direction |
| CT-r82 | hinge at 82.5 mm, pin 5.0, lap 22.6 | 110.1° | 112.5° | 5.65 g | 255 N·mm | 210 × 155 mm | smallest folded diameter, but 30 % more load on the joint and the lowest screening estimate (5350 RPM) |
| CT1-tab7 | tongue tab radius 7 mm | 100.0° | 103.75° | 3.73 g | 96 N·mm | 235 × 130 mm | first choice, rejected after its contact solution (§7.4) |

### Nearest alternatives, and the constraint each one relaxes

| Alternative | Constraint relaxed | What it gives | Status |
|---|---|---|---|
| CT1 | travel (140° → 104°) and direction (backward → forward) | flush, seated, double shear | solids, package, FE |
| CT-R22 | joint compactness | 118° forward | solid sweep |
| forward, R ≈ 35 mm | joint compactness (2.3 chords) | 140° forward by the law | law only; not a practical blade |
| CB-R24 | travel (84°) and compactness | backward fold, seated | solid sweep |
| **F1S-R1** (baseline) | **flushness**: 6.5 mm axial offset between the segments | 140° backward, seated with 441 N·mm | CAD and kit; F1S printed once |
| CT-r82 | hinge radius (joint closer to the hub) | folded Ø210 instead of Ø235 | solid sweep |
| pin axis tilted span-wise | the fixed chord-normal axis: the folding blade leaves the blade surface and passes over the inner blade | a first-order estimate says a tilt of 10° to 15° with R ≈ 16 to 20 mm lifts the folding edge over the inner blade where the two would meet | **estimate only: not built, not swept, not selected.** The cheeks and the stop of such a joint are a new design |

The smallest architectural change that reaches 140° is therefore not inside the flush fixed-axis family: it is
either the axial offset (F1S-R1, which exists) or a tilted axis (which does not yet). If 140° backward is confirmed
as a requirement, F1S-R1 is the direction that already meets it; if flushness matters more, CT1 is.

## 6. The selected joint, CT1

`pyfoldable/prototype/clevis.py`, `ClevisSpec()` defaults. Joint identity `03bb91cae7414f7ad13beb7eae350643dfd324c8e18279c915d19a48707a241a` (the blade and the
joint's parameters), cut from the reference design `a63583a90205…` (13×5.5-class planform, NACA 2412, no hinge-zone
reshaping). The specimen kit has its own identity, `c94aa763f6f163d0d11b5a2deacd4cfc5e0d3e3d8b1eb057cb498268e6ff1d72` (name `13in-ref-CT1`): the joint plus the
fixtures, the pin set, the load steps and the thresholds, so a record can only answer to the parts and protocol it
was made with.

### 6.1 Geometry

| Item | Value |
|---|---|
| Hinge radius, chord, twist, blade thickness at the pin | 99 mm; 30.39 mm; 14.63°; 3.64 mm |
| Pin position | 4.5 mm aft of the quarter chord; 12.08 mm from the leading edge, 18.30 mm from the trailing edge |
| Layers along the pin | cheek 1.6 + gap 0.25 + tongue 2.4 + gap 0.25 + cheek 1.6 = **6.1 mm** |
| Knuckle against the blade | the knuckle is 1.23 mm proud of each blade surface at the pin: the open surface is continuous except there |
| Lap radius / wall radius | 18.5 / 18.8 mm (disc 1.24 chords) |
| Tongue inboard of the pin | a tab of radius 11 mm around the hole (ligaments 8.9 mm) and a stop tail |
| Stop | tail 3.0 mm beyond the lap radius, ±12°, pointing inboard when open; it bears on the wall over 2.7 mm (6.5 mm²) at a 20 mm lever; 4.6 mm wide where it leaves the tab; pocket in the 8 mm root block |
| Pin and holes | Ø4.0 pin, three Ø4.2 holes (0.2 mm diametral clearance, as the F1S metal design) |
| Gaps | 0.30 mm between the bodies at the split and at the wall; edge clip 0.4 mm on the fold side |

### 6.2 Fold check on the solids

- **Own inner blade:** 1° steps, first contact refined to 0.25°: clear from 0° to **103.75°**, first contact at
  104° (outer blade's leading edge on the clevis root). No failed pose. Overlap at the open pose: 0 mm³.
- **Stop contact is kept apart from interference.** Turned backward the tail meets the wall: 2.3 mm³ of
  overlap per degree at −1°, −2°, −3°. It counts as the stop only because the overlap sits where the tail meets its
  wall (centre at 20.2 mm from the pin, polar angle 257°; the flank is at 258°).
- **Complete rotor:** hub and the opposite inner blade, 5° steps to the limit: no overlap and no unresolved pose.
- **With the joint's play taken up** (rocking ±0.77° about u and about v, ±0.25 mm along the pin; seven cases).
  The fold closes at the wall radius, so the limit is found on the blade bodies themselves, with only the tongue's
  own features left out (their gaps are what the play takes up): clear to 103.75° (nominal), 102.25° (rock +u), 103.75° (rock -u), 103.25° (rock +v), 103.75° (rock -v), 103.25° (axial +), 103.75° (axial -). The lowest is **102.25°**, 1.50° below the nominal limit (0.5° steps).
- **Away from the joint** (everything farther than 22.3 mm from the pin, eight angles, the same seven cases): the
  blade bodies never come closer than 4.9 mm. This distance says nothing about the fold limit.
- **Fast method against solids:** the law (100.0°) was checked by the sweep (103.75°), not the other way round.

![Fold sweep](fold_sweep.png)

Folded, at the limit: circumscribed diameter 235 mm (the knuckle circle, 2·(99 + 18.5)), box 235 mm long × 117 mm
wide × 30 mm high (the tip rises 16 mm because the pin is tilted with the section). Deployed: Ø330.2 mm, 19 mm high.

### 6.3 Mass, loads and the free body

Outer blade from the solid, PLA 1.24 g/cm³: **4.04 g**, centre of gravity (4.75, 117.84, -0.54) mm.

Free body of the outer blade at the reference case (centrifugal load only; pin taken as frictionless):

    F_cf  = Ω² · m · r_cg                       (through the hub axis)
    M_n   = n · [ ∫ (r − P) × Ω²(x, y, 0) dm ]   (about the pin axis)
    seated  ⇔  −fold · M_n > 0
    F_stop = (−fold · M_n) / ℓ_stop              (tangential, on the tail, ℓ_stop = 20.0 mm)
    F_pin  = −(F_cf + F_aero + F_stop)

![Free body of the outer blade](fbd_outer_blade.png)

| Speed (reference cases) | Centrifugal force | Seating moment | Stop force | Pin force |
|---|---|---|---|---|
| 3000 RPM | 47 N | 24 N·mm | 1.2 N | 47 N |
| 4000 RPM | 84 N | 42 N·mm | 2.1 N | 84 N |
| 5000 RPM | 131 N | 65 N·mm | 3.3 N | 131 N |
| 6000 RPM | 188 N | 94 N·mm | 4.7 N | 188 N |
| 7000 RPM | 256 N | 128 N·mm | 6.4 N | 256 N |
| 8000 RPM | 334 N | 167 N·mm | 8.4 N | 335 N |

The moment balance was checked numerically (test `test_outer_blade_is_in_equilibrium…`): the stop force times its
lever equals the seating moment, and forces sum to zero.

**Sensitivities.**

- *Pin position.* Seating is 94 N·mm at a slope of 173 N·mm per mm: the margin is about 0.54 mm of pin
  position, or the equivalent shift of the outer blade's centre of gravity. Strip model: 5 N·mm at −0.6 mm,
  213 N·mm at +0.6 mm. Moving the pin aft buys margin and costs travel (1 mm aft: 92° by the law).
- *Aerodynamic resultants on the outer blade* (applied at 0.75 R, as parameters; no thrust or drag is declared):
  1 N of thrust lowers the seating moment by 6.3 N·mm (the axis is tilted) and adds about 23 N·mm of pin couple;
  0.3 N of drag raises the seating moment by 7 N·mm. With 3 N thrust and 0.6 N drag the blade is still seated
  (90 N·mm).
- *Stop.* 4.7 N on a 6.5 mm² face. The tail is a cantilever from the tab; its root bending governs the stop (§6.5). F1S-R1 carries 54 N on its stop at an 8.2 mm lever.

### 6.4 Flap (thrust) path: an estimate, not a result

The tongue can rock ±0.77° between the cheeks before a face touches. Inside that range a moment about the chord
axis is resisted only by centrifugal stiffening, K_cf ≈ F_cf · ℓ_cg (ℓ_cg ≈ 19 mm from the pin):

- K_cf ≈ 62 N·mm per degree at 6000 RPM (a quarter of that at 3000 RPM);
- the rocking range therefore absorbs about 48 N·mm at 6000 RPM; the centrifugal-only pin couple is
  23 N·mm, so in that case the tongue floats and no face contact is predicted;
- beyond the range the tongue bears on one cheek at its outboard rim and on the root block through the tail.
  That cheek is a 1.6 mm plate cantilevered 37 mm from the root block: about 46 N·mm per degree with E = 3 GPa.

So CT1 is soft in flap by design: it behaves as a flapping hinge with a small free range. Whether that is acceptable
depends on the thrust the outer blade carries, which has not been declared. No contact solution exists for this
load case; test 3c of the protocol measures it on the specimen.

### 6.5 Screening estimates (hand formulas)

Centrifugal load only, 6000 RPM reference case, pin force 188 N, pin couple 23 N·mm; exploratory PLA
values of `design.MATERIALS`, safety factor 2. The last column is the speed at which the row reaches its
allowable with the safety factor. **Screening estimates, not bounds:** they rest on nominal sections and
exploratory strengths, and the contact solution in §7 is lower than every hand row.

| Row | Load path | Stress | Allowable | Screening estimate |
|---|---|---|---|---|
| Pin, double shear | P / (2·A_pin) | 7.9 MPa | 120 MPa | 16540 RPM |
| Pin bending | pin as a beam on the two cheeks | 26.5 MPa | 200 MPa | 11640 RPM |
| Bearing, tongue | P / (d_pin · t_tongue) | 19.6 MPa | 40 MPa | 6060 RPM |
| Bearing, cheeks | P / (2·d·t_cheek) + pin-path pair from the couple | 15.5 MPa | 40 MPa | 6810 RPM |
| Tongue neck | smallest section between the pin and the shoulder, from the solid | 3.5 MPa | 40 MPa | 14370 RPM |
| Tongue net section | the tab's two ligaments beside the hole | 4.4 MPa | 40 MPa | 12780 RPM |
| Tongue shear-out | through the same ligament length | 4.4 MPa | 20 MPa | 9040 RPM |
| Cheeks net section | both cheeks across the holes | 2.3 MPa | 40 MPa | 17770 RPM |
| Cheek root | tension + bending from face contact (§6.4) | 3.7 MPa | 40 MPa | 13940 RPM |
| Stop face | tail on the wall, 6.5 mm² | 0.7 MPa | 55 MPa | 36920 RPM |
| Stop tail, root bending | cantilever from the tab, loaded at the stop lever | 5.1 MPa | 40 MPa | 11930 RPM |
| Stop tail, root shear | the same section in shear | 0.4 MPa | 20 MPa | 28980 RPM |

The rows were corrected four times during this work, and the corrections are part of the evidence:

- **Tongue net section and shear-out** used the lap disc. Inboard of the pin the tongue is only the tab, and the
  pin bears on the inboard side of the hole, so the tab's two ligaments carry the whole load. Found through the
  contact solution (§7.4).
- **Cheek root** charged the pin couple as an in-plane pair at the pin and then bent the cheek with it, which is
  not a load path. It now uses face contact (§6.4): F = C / (R + ℓ_stop) at the cheek rim, bending that cheek over
  R + R_wall. The pin path is still charged in full to the cheek bearing row. Which path a real joint takes is not
  verified. The cheek is treated as a plate fixed along a straight root; its real support is the curved wall, open
  on the fold side, so the row is an idealisation.
- **Stop tail** was checked in shear on an arc at the lap radius. The tail is a tangentially loaded cantilever that
  leaves the tab 4.6 mm wide; its root bending is about twenty times that shear. Found by the independent
  review. The stop test step was lowered from 10 N to 6 N because of it.
- **Bearing** used the hole diameter; it is now on the pin. The pin rows now include the pin couple, and a
  **tongue-neck** row uses the smallest section between the pin and the shoulder, measured on the solid
  (54 mm²).

## 7. Contact solution (ANSYS MAPDL)

`tools/fe_geometry.py` exports the specimen's two bodies in the hinge frame; `tools/fe_mapdl.py` meshes them with
gmsh and solves in MAPDL 25.1 through PyMAPDL. Results: `fe/fe_results.json`.

### 7.1 Model

| Item | Choice |
|---|---|
| Bodies | the specimen's clevis part (with its clamp block) and tongue part (with its load tab), and a Ø4.2 pin |
| Elements | 10-node tetrahedra with straight edges (SOLID187); curved second-order elements inverted at the hole and were not used |
| Materials | PLA: E = 3000 MPa, ν = 0.35, isotropic, linear; pin: steel, 200 GPa |
| Contact | pin against all three holes: standard frictional contact (CONTA174/TARGE170), μ = 0.2 (0.05 and 0.4 as sensitivity) |
| Pin fit | **the pin is modelled at the hole diameter** (zero clearance). The real pins are Ø3.7 to Ø3.9 in Ø4.2: contact will be narrower and the peak higher |
| Supports | the clamp block's faces fixed; one end of the pin held axially |
| Load | 80 N at the load-tab hole, span-wise (protocol step 3a); one run at the reference pin force |
| Not modelled | tongue-to-cheek face contact (gaps open), the stop, layer anisotropy, large displacement |

### 7.2 Checks

- **Force balance:** the support reaction along the span equals the applied force in every run (error 0.0 N), read
  from the nodal reactions. A run counts as converged only when the solver converged and the balance is within 1 %;
  the study and the page apply the same gate again.
- **Mesh sensitivity** (80 N, μ = 0.2), coarse (0.6 mm at the holes) → fine (0.35 mm): tab displacement 0.0661 → 0.0619 mm (-6 %); largest contact pressure 13.1 → 13.5 MPa (+3 %); largest principal stress at the tongue hole 11.0 → 11.5 MPa (+4 %); cheek root 1.87 → 1.84 MPa; von Mises at the tongue hole 12.2 → 14.9 MPa (+22 %, not converged). Meshes: 77512 and 250280 nodes.
- **Singular edges.** The von Mises peak at the tongue hole sits on the hole's edge at the tongue face and still
  rises with refinement: it is an edge of the contact patch and is **not** used. The largest principal stress on the
  hole's side (the ligament) and the cheek-root value are stable under refinement and are the ones reported.
- **Friction:** μ = 0.05 / 0.2 / 0.4 give a largest contact pressure of 14.6 / 13.5 / 12.4 MPa and a largest principal stress at the tongue hole of 10.9 / 11.5 / 12.0 MPa. Friction is not measured; the spread is part of the uncertainty.

### 7.3 Results for CT1

| Run | Force | Tab displacement | Largest contact pressure (tongue / cheeks) | Largest principal stress at the tongue hole | Cheek root |
|---|---|---|---|---|---|
| coarse | 80 N | 0.0661 mm | 13.1 / 10.7 MPa | 11.0 MPa | 1.87 MPa |
| fine | 80 N | 0.0619 mm | 13.5 / 9.7 MPa | 11.5 MPa | 1.84 MPa |
| fine, friction 0.05 | 80 N | 0.0629 mm | 14.6 / 10.5 MPa | 10.9 MPa | 1.84 MPa |
| fine, friction 0.4 | 80 N | 0.0609 mm | 12.4 / 8.8 MPa | 12.0 MPa | 1.83 MPa |
| fine, reference load | 177 N | 0.1358 mm | 27.2 / 19.1 MPa | 25.3 MPa | 4.06 MPa |

Mean bearing pressure by hand at 80 N, on the pin diameter: 8.3 MPa on the tongue, 6.3 MPa on the cheeks (`mean_bearing_mpa` in the results file uses the hole diameter).

**Screening estimate from the contact solution:** largest principal stress at the tongue hole 26.9 MPa at the reference pin force 188 N (run "fine, reference load" at 177 N, scaled linearly), against 40 MPa with safety factor 2: **≈ 5180 RPM**. The lowest hand row is bearing, tongue at 6060 RPM. A local peak is compared here with a section allowable, as the lug FE rows of the F1 joints do; with a real clearance fit the peak will be higher.

### 7.4 The rejected first tab (CT1-tab7), kept as evidence

The first selected joint had a tab radius of 7 mm (identity `37b5ca8c4aff…` under the name CT1 at the time;
`fe_tab7/`). Its five runs gave a largest principal stress of 12.8 MPa at the tongue hole at 80 N, on the side of
the hole, and **28.3 MPa at 177 N**: by the same rule ≈ 5050 RPM, lower than every hand row of the time. The hand
rows had assumed the lap disc as the tongue's section. A scan of the tab radius on the solids followed
(`tools/tab_scan.py` → `tab_radius_scan.json`):

| Tab radius | Ligament | Outer mass | Seating moment | Net-section stress at the reference force |
|---|---|---|---|---|
| 7 mm (CT1-tab7) | 4.9 mm | 3.73 g | 96.4 N·mm | 7.5 MPa |
| 9 mm | 6.9 mm | 3.86 g | 95.5 N·mm | 5.5 MPa |
| **11 mm** | 8.9 mm | 4.04 g | 94.1 N·mm | 4.4 MPa |
| 13 mm | — | — | — | rejected: the tab would stand beyond the fold-side edge and the cheeks |

The seating moment hardly depends on the tab, so the small tab bought nothing. CT1 now has the 11 mm tab; the
fold sweeps, the package and the contact runs were redone for it.

**What the larger tab did and did not do.** At 80 N on the fine mesh the largest principal stress at the tongue hole fell from 12.8 MPa (7 mm tab) to 11.5 MPa (11 mm tab): -11 %, while the hand net-section stress fell by 45 %. In both models the peak sits on the side of the hole, level with the pin: the stress concentration of a pin-loaded lug. Relative to the net-section stress it is 3.8 with the 7 mm tab and 6.1 with the 11 mm tab; relative to P/(d·t) it is 1.54 and 1.37. Widening the ligament therefore lowers the nominal stress much more than the peak. The larger tab removed the ligament as a governing hand section and widened the stop tail's root (2.9 → 4.6 mm); it did not remove the local peak, which stays the lowest screening estimate. Lowering it further needs a thicker tongue (more bearing length) or a sleeve in the hole, both open design items (§10).

### 7.5 What remains for the ANSYS engineer (handoff)

Geometry: `fe/CT1_catal_hinge.step`, `fe/CT1_dil_hinge.step` (hinge frame: x = u, y = v, z = pin axis, origin on the
pin axis at the tongue's mid-plane); dimensions in `fe/fe_geometry.json`.

1. **Clearance fit:** pin Ø3.8 in Ø4.2 holes. Expect a narrower contact arc and a higher peak than reported here.
2. **Flap case:** force along the pin axis at the load-tab hole (0.5 to 2 N, protocol step 3c) with tongue-to-cheek
   face contact active and the 0.25 mm gaps modelled. Wanted: the tilt at which the faces touch, the contact
   locations, the cheek-root stress and the rotational stiffness, against §6.4.
3. **Stop case:** moment about the pin that presses the tail on the wall (protocol step 3b, up to 400 N·mm).
4. **Orthotropic PLA** with a weak inter-layer direction: chord-wise in the clevis (printed on its edge), along the
   pin in the tongue (printed flat).
5. **Full blade** instead of the stub, under the rotational body load, to replace the point load at the tab.

## 8. Comparison

Three separate identities; each column's evidence is its own.

**Each in its own configuration, 6000 RPM reference case, centrifugal load only:**

| | CT1 (selected) | F1S-R1 (baseline) | Engineer's original |
|---|---|---|---|
| Evidence | CAD, hand calculation, contact FE; not printed | CAD and hand calculation; not printed (F1S printed once, hand-assembled, nothing measured) | CAD evaluation of the supplied file only |
| Fold | forward 103.75° | backward 140° (stop at 144°) | forward 72°, backward 0° |
| Open surface | continuous; knuckle 1.2 mm proud each side | 6.5 mm step between the segments | continuous |
| Outer mass / centrifugal force | 4.04 g / 188 N | 3.55 g / 169 N | 10.35 g / 381 N (hinge at 66 mm) |
| Seated by the centrifugal load | yes, 94 N·mm; stop 4.7 N | yes, 441 N·mm; stop 54 N | **no**, 201 N·mm off the stop |
| Pin support | double shear, pin bending 26.5 MPa | single shear, pin bending 98.6 MPa | double shear, mismatched holes, no pin |
| Rocking bound from the gaps | ±0.77° | 3.1° (metal-pin model) | 1.07° |
| Lowest screening estimate | largest principal stress at the tongue hole (contact solution), ≈ 5180 RPM | stop-nose root, 4151 RPM | bearing, 4126 to 5327 RPM |
| Folded circumscribed diameter | 235 mm | ≈ 209 mm | not folded at 72° |

**Matched external loading** (the same 200 N pin force, 100 N·mm pin couple and 100 N·mm stop moment through each
joint's own formulas; `clevis_study.json` → `selected.matched`):

| Stress [MPa] | CT1 | F1S-R1 |
|---|---|---|
| Pin shear | 9.7 | 15.9 |
| Pin bending | 34.2 | 88.6 |
| Bearing (worst member) | 20.8 | 11.9 |
| Net section (worst member) | 4.7 | 7.4 |
| Member root under the couple | 9.7 (cheek root) | — (in the lug rows) |
| Stop root | 5.4 (tail bending) | 8.5 (nose) |

Only the three loads are matched. Each joint carries the couple by its own path (F1: lug bending; clevis: a pin
pair and face contact), so the rows compare load paths, not like with like, and the stop blocks' own centrifugal
load is left out on both sides (speed zero).

Reading: under the same loads the clevis's pin sees less shear and far less bending (double shear), and its stop
is lightly loaded because its lever is 20 mm instead of 8 mm. Its thin layers bear harder on the pin: bearing is
CT1's governing hand row. F1S-R1's governing feature is its stop root.

## 9. Aerodynamics

CT1 is cut from the reference blade unchanged: same airfoil, chord and pitch at every station
(`clevis.REFERENCE_PARAMS` is the *reference* of [`docs/prototype_13in_aero.md`](../../../docs/prototype_13in_aero.md)).
The validated route of that document (XFOIL polars of the printable sections, BEM) therefore applies to CT1's
blade as it applies to the reference, and CT1 pays none of the blade-shape cost that the offset joints pay (F1:
×1.15 RPM and ×1.06 power at equal thrust; E: ×1.22 and ×1.11).

Not resolved, for CT1 as for every joint here: the flow at the junction. CT1's is a Ø37 mm disc, 6.1 mm thick on a
3.6 mm thick section, with 0.3 mm gaps at the split and a stop pocket. Its drag, its effect on the local lift and
its noise are unknown. No BEM result is claimed for the joint itself.

## 10. Hardware: pin, bushing, retention

The supplied file has a Ø5 hole in the tongue and Ø3 holes in the cheeks, and no pin. CT1's scheme:

- **One diameter.** Three coaxial Ø4.2 holes; a Ø4.0 pin (0.2 mm diametral clearance, the F1S metal design's fit).
- **No bushing in this revision.** A bushing in a 2.4 mm tongue would leave under 1 mm of plastic around it or
  need a larger hole and tab. Bearing on the tongue is the governing hand row, so a metal sleeve is the first thing
  to revisit once the fit and wear are observed; it is an open design item, not a hidden one.
- **Retention.** Headed pin, head on one cheek, a clip in a groove beyond the other cheek. Both lie outside the
  bearing span. The clip is the F1S printed C-clip; a metal pin would take an E-clip in the same groove position.
- **For the hand trials:** printed PLA pins Ø3.70, Ø3.80 and Ø3.90 (0, 1 and 2 notches on the head), length under
  the head to the groove 6.25 mm. Ø3.80 is the nominal pin that fitted the first F1S print's Ø4.2 holes. That
  observation belongs to the F1S kit and its process; it is why three diameters are printed, not a compensation
  value. Nominal differences between pins are not measured printer compensation.
- **The printed pin is the weak part of the specimen**, not the joint: it stands upright on the plate, so bending
  and both shear planes load its layer bonds. This is why the pull test stops at 40 N with a printed pin (§11).

## 11. Specimen, print orientation and experiment

Package: [`../CT1_clevis_specimen/`](../CT1_clevis_specimen/) (`tools/make_kit.py`; zip in the ignored `outputs/`).
**It was not sent to anyone.** It is self-contained and in Turkish for the operator: start page, print guide,
assembly, protocol, form, record template, predictions, 3MF/STL/STEP, views, SHA-256 sums.

**Specimen.** The joint with 12 mm and 14 mm of blade on either side.

- Clevis part: the inner stub continues into a 20 mm clamp block with a Ø3.2 hole. The block starts 12 mm inboard
  of the root block, so the vice holds neither the cheeks nor the root block.
- Tongue part: the outer stub ends in a 3 mm load tab with a Ø3.2 hole 40.3 mm from the pin. The tab does not touch
  the tongue, the tail or the cheeks.

**Print orientation.**

| Part | Orientation | Reason |
|---|---|---|
| Clevis | on its leading-edge face, slot vertical (7.3 × 77.3 × 33.1 mm) | the slot needs no support; layers run span-wise through both cheeks; the pin holes print horizontally |
| Tongue | flat, lower tongue face on the plate (30.3 × 69.3 × 3.0 mm) | layers in the tongue's plane: the pin load is in-plane |
| Pins | upright, head on the plate | as the F1S pins that worked |
| Clips | flat | |

Two plates: `01A_kucuk_parcalar` (three pins, two clips) and `01B_catal_ve_dil` (clevis and tongue, 3 mm brim).
The STL files are closed and within 0.2 % of the solids' volumes. **Slicing is pending:** no slicer is installed
here, so supports, wall counts and the horizontal holes' roofs have not been seen in a preview. The plate images in
the package are CAD previews and say so. The nozzle, plate subtype and settings of the external P1S are
unconfirmed; the guide gives suggested settings and asks for the ones actually used.

**Experiment** (`DENEME_PROTOKOLU.md`). It answers four questions:

| # | Question | Measurement | Model value |
|---|---|---|---|
| 1 | Does it assemble, turn, seat on the stop and fold? | which pin enters, stop seating, fold angle reached and what stops it | forward 106.0° on the specimen |
| 2 | What are fit and play, before and after cycling? | knuckle, slot and tongue thickness; axial play; free play at the tab; again after 50 cycles | 0.50 mm axial; 1.09 mm at the tab |
| 3 | How does it behave under load, and where does damage start? | 3a span-wise pull: 20 → 40 N with a printed pin, 60 → 80 N only with a metal Ø4 pin, residual length afterwards; 3b toward the stop 1 → 2 → 4 → 6 N at the tab; 3c along the pin 0.5 → 1 → 2 N with tab deflection | the largest pull is 43 % of the 6000 RPM reference pin force: the test does not reach the reference load. FE stretch 0.062 mm at 80 N: below what a caliper resolves, so the measured quantity is the residual length |
| 4 | What rejects the design? | thresholds for pin entry, stop seating, fold angle, play, play growth, residual stretch, any crack | table in the protocol |

The steps are chosen constants. Before a package is written the model checks the largest step of each test with
the safety factor, and refuses the package if a step exceeds it:

| Largest step | Governing hand row | Stress | Share of the allowable with SF 2 |
|---|---|---|---|
| pull 40 N, printed pin Ø3.7 | printed pin bending (layer bonds) | 6.6 MPa | 66 % |
| pull 80 N, metal pin | bearing, tongue | 8.3 MPa | 42 % |
| toward the stop 6 N | stop tail, root bending | 13.0 MPa | 65 % |
| along the pin 2 N | cheek root | 6.1 MPa | 31 % |

The fold and end-play thresholds come from the model plus a chosen margin; the play-growth and residual-stretch
thresholds are chosen values. A package is also refused when the specimen's model is not clean (overlap or an
unresolved pose when open, a stop that does not engage at the tail, any unresolved pose in the fold).

Hand fit, static load and fatigue are separate questions; the protocol covers the first two. Its forces are test
steps, not operating approvals, and the specimen must not be spun. The protocol asks for eye protection.

## 12. Application and verification

- *Prototip* page, section **Çatal–dil mafsalı**: three views with separate identities — CT1 (kit, downloads,
  explicit solid build with fold playback, record box), the engineer's original (CAD evaluation only: no kit, no
  download), and the comparison with F1S-R1. F1S and F1S-R1 keep their own section and records.
- A trial record is accepted only for its own kit and schema; it is shown as an observation, never applied to a
  design, and a failed paste removes the earlier one. Values past the protocol's thresholds are flagged.
- The study and the FE runs are shown only when they carry the package's joint identity; otherwise the page says
  so and shows no value. Incomplete or malformed data files give a warning, not a traceback.
- **Browser check of the real page** (built-in browser, 2026-11-27, final data): the page opens with package
  `c94aa763f6f1` and joint `03bb91cae741`; the three views render without a warning; the solid build finishes (clear
  to 105.9° on the specimen in 5° steps, stop engaged) and the playback runs through its 12 frames to the limit; a
  record carrying another identity is refused and nothing is shown; the zip the page serves was opened and its 27
  entries listed. An earlier pass (first tab radius) found a crash on an FE file without a fine-mesh run, fixed
  since. A click elsewhere on the page during the build cancels the build; no stale result is shown.
- Tests: `tests/prototype/test_clevis.py`, `tests/ui/test_prototype_ui.py` (clevis tests at the end).
- **Independent review** (a separate read-only reviewer, code only). It confirmed the travel law, the centrifugal
  moment, the stop direction and the force and moment bookkeeping by its own derivations, and found defects that
  were then fixed: an unresolved boolean could be read as clear; the clearance with play left out the radius where
  the fold closes; the page did not bind the study and FE numbers to the package identity; the stop tail was checked
  on the wrong section; the printed pin was not checked against the pull steps; the kit identity left out the
  fixtures, pins and steps; an FE run was accepted without its balance check; the matched comparison added a
  centrifugal term on one side only; several page crashes on partial files; and operator text that claimed more than
  the code derives. The fold sweeps, the package and the study were regenerated with the corrected code.

## 13. Open items and unmet targets

- **140° and the backward direction are not met by CT1.** This is a property of the flush fixed-axis family on
  this blade, quantified in §4, not of this revision's tuning.
- The folded diameter is 235 mm against about 209 mm for F1S-R1.
- The knuckle is not flush: 1.2 mm proud on each surface.
- Bearing on a 2.4 mm tongue governs the hand rows; no bushing.
- Flap stiffness is low by design and its acceptability depends on undeclared thrust (§6.4).
- Seating margin is about half a millimetre of pin position (§6.3).
- The rocking bound is one figure from the slot gap; per axis it is a little lower about the chord axis (the tail's
  longer arm) and a little higher about the span axis, and the cheeks' bending under load comes on top.
- The stop wall is loaded across the clevis's layers (it is printed on its edge); the allowable used is the
  in-plane one. The tail and the wall are designed with zero flank clearance.
- The contact solution uses a zero-clearance pin and isotropic material; its peaks are lower bounds on a real fit.
- The display-mesh check of the engineer's rebuild is one-sided (mesh points to the rebuilt surface).
- In the comparison, F1S-R1's fold, step, rocking and folded diameter and the original's bearing range are quoted
  from their own records, not recomputed here.
- No slicer preview, no print, no measurement, no cycling, no fatigue, no spin test.
- Owner inputs still missing: maximum speed, required thrust, motor, the confirmed fold requirement (angle,
  direction) and the printer's nozzle, plate and settings.

## 14. Files

| File | Content |
|---|---|
| `clevis_study.json` | reference blade, law grid summary, finalists with sweeps and rows, the selected joint (sweeps, rotor, body clearance, mass, loads, strength, sensitivities, comparison, FE screening) |
| `law_grid.csv` | all 672 law candidates with their rejection reasons |
| `fe/` | CT1: hinge-frame STEP of both specimen bodies, `fe_geometry.json`, `fe_results.json` |
| `fe_tab7/` | the rejected first tab: `fe_geometry.json`, `fe_results.json` |
| `tab_radius_scan.json` | tab radius 7, 9, 11, 13 mm on the solids (`tools/tab_scan.py`) |
| `fbd_outer_blade.png`, `travel_and_seating.png`, `fold_sweep.png` | figures (`tools/figures.py`) |
| `tools/` | `study.py`, `tab_scan.py`, `make_kit.py`, `fe_geometry.py`, `fe_mapdl.py`, `figures.py` |
| `NOTES.md` | working log and commands |
| `../CT1_clevis_specimen/` | the operator package |
| `../joint_review_20261126/` | the supplied concept's evaluation and the first-print feedback |
