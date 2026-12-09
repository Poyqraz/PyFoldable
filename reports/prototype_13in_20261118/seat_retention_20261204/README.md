# Head seat, retention and evidence checks of the forward candidate (2026-12-04)

**Status: numerical design record and a specimen design draft. Physical qualification: false.** Nothing was printed, purchased, measured, run on a motor or sent to anyone. Exploratory stiffness and tensile allowables (40 MPa in the layer plane, 20 MPa across the layers, safety factor 2); compression, shear on the layer plane, creep and fatigue have no declared allowable and are not assessed. One operating point; no permitted speed follows from it.

Baseline `a80f677`. Candidate: forward fold, Ø8 metal pivot, 2 mm tail-root radius, now with whole seats: `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13` (its own joint and specimen identity). Comparator kept: backward fold with a Ø6 pin (`SB-h231-p6-t20-c18-back40-r73`). The earlier record is `../rotor_loads_20261203/`; its files are unchanged.

## 1. Evidence checks

Three defects of the checks that decide whether a stored run counts were reproduced on the code of `a80f677` and are fixed in
`pyfoldable/prototype/rotor_fe.py` (tests in `tests/prototype/test_rotor_fe.py`):

1. **A missing check was accepted.** `usable()` judged whatever checks a record happened to hold. It now requires the model's contract: every
   load step converged; *intended against applied* and *applied against reacted*, six finite components about the origin **and** about a second
   point, with at most the declared tolerance; the share carried by the weak supports; the tongue and the pin as free bodies; the contact-force
   sign. Each load check is judged again from its stored numbers, so a flag that contradicts them is refused, and so is a check of a load that is
   not the case's. A missing, malformed or contradictory item is named in the reason.
2. **Hardware and load point were not in a run's identity.** A run now carries a *physical case* (`physical_case`): the load case, the two solids it
   read (SHA-256), the pin and its hole, the head and the retainer with the axial travel used, friction, stiffness model and print axes, where the
   load acts and how it is coupled, the clamp, and the model revision. The *mesh* is a second identity (`mesh_identity`) on top of it: levels of a
   mesh study share the physical case and differ in the mesh. A run with a 12 mm head is refused for a 14 mm head, and a run with the load at
   another point for this one, although the six load components are the same. A run made before these identities were stored is compared by the
   fields it recorded (head, retainer, gaps, load point, coupling, friction, pin) and is listed as such; `--strict` counts stored identities only.
3. **A mesh verdict did not check its levels.** `mesh_verdict` now needs one size per value, finite positive sizes found in the region, each at most
   0.9 of the one before, one physical case over all levels and a different mesh at each; otherwise the verdict is *not a refinement study*. The
   convergence criterion itself is unchanged.

**The earlier record read again** (`rotor_loads_20261203`, six specimens, same stored runs; summaries under `audit_of_20261203/`; the published summaries of that record are left as they were):

| Specimen | Counted before | Counted now | No longer counted | Mesh verdicts changed | Identity of the counted runs |
|---|---|---|---|---|---|
| `B-h231-interface` | 2 | 2 | none | 0 | recorded fields only: the run predates stored physical-case  |
| `SB-h231-p6-t20-c18-back40-r73` | 5 | 5 | none | 0 | recorded fields only: the run predates stored physical-case  |
| `SB-h231-p8-t20-c18-fwd55-r73` | 11 | 10 | `rotor_c400` (no solver convergence per load step in the record and 5 more) | 0 | recorded fields only: the run predates stored physical-case  |
| `SB-h231-p8-t20-c18-fwd55-r73-ls28` | 1 | 1 | none | 0 | recorded fields only: the run predates stored physical-case  |
| `SB-h231-p8-t20-c18-fwd55-r73-rf2` | 6 | 6 | none | 0 | recorded fields only: the run predates stored physical-case  |
| `SB-h231-p8-t20-c18-fwd55-r73-rf4` | 4 | 4 | none | 0 | recorded fields only: the run predates stored physical-case  |

The published radius-2 runs hold the complete set of checks and pass them as recorded; this was a flaw of the validator, not of those runs. Every counted run of that record is tied to its case by recorded fields only: none stored the solids' hashes, so none can show which bytes it read.

## 2. Head seat and retention

**What was wrong.** The knuckle is cut from the thickened blade section, and that section is not flat: toward the trailing edge its skin lies
below the knuckle planes, toward the leading edge it stands above them (by tenths of a millimetre to about a millimetre near the pin; the table below
gives what that does to a seat). The issued seats were spot
faces of 5 mm radius, which only exist where the skin stands above the plane. A 12 mm head or washer is wider than that spot face: on the leading-edge
side it lands on the skin left standing around the spot face, and on the trailing-edge side it has nothing under it. The contact model of the
earlier record did not see this: it selected the flat faces it found and ignored the rest.

**Three seats compared**, each measured on the clevis solid for a 12 mm and a 10 mm bearing element (`tools/seat_check.py`; nominal CAD overlap,
not a contact area under load):

| Seat | Element | Ring area [mm²] | Supported, +w / −w [%] | Cheek standing inside the ring, +w / −w [mm³] | Thinnest cheek under the ring (15° wedge mean), +w / −w [mm] | Pin 0.1 mm off centre: smallest support |
|---|---|---|---|---|---|---|
| as issued: spot faces of 5 mm radius | 12 mm (S5 washer, H12 head and ring) | 60.3 | 53 / 56 | 6.66 / 6.57 | 1.11 / 1.47 | — |
| as issued: spot faces of 5 mm radius | 10 mm (ISO 7089 M5 washer) | 25.7 | 53 / 56 | 0.00 / 0.00 | 1.19 / 1.50 | — |
| spot faces widened to 6.5 mm radius, nothing filled | 12 mm (S5 washer, H12 head and ring) | 60.3 | 53 / 56 | 0.00 / 0.00 | 1.11 / 1.47 | — |
| spot faces widened to 6.5 mm radius, nothing filled | 10 mm (ISO 7089 M5 washer) | 25.7 | 53 / 56 | 0.00 / 0.00 | 1.19 / 1.50 | — |
| seat revision: whole ring of 6.5 mm radius (filled land with a 45 degree skirt, pocket with a 1 mm cove) | 12 mm (S5 washer, H12 head and ring) | 60.3 | 100 / 100 | 0.00 / 0.00 | 1.80 / 1.80 | 100.0 %, proud 0.000 mm³ |
| seat revision: whole ring of 6.5 mm radius (filled land with a 45 degree skirt, pocket with a 1 mm cove) | 10 mm (ISO 7089 M5 washer) | 25.7 | 100 / 100 | 0.00 / 0.00 | 1.80 / 1.80 | 100.0 %, proud 0.000 mm³ |

Reading: *supported* is the share of the element's ring that has cheek material up to the knuckle plane; *standing inside the ring* is cheek
material above that plane which the element would land on instead. A seat is sound when the first is whole and the second is zero.

- **As issued** fails for a 12 mm element on both counts, and a 10 mm element fits inside the spot face but is supported on about half its ring.
- **Widening the spot faces** removes the skin the element landed on, and nothing else: half the ring stays unsupported, on the side where the cheek
  is thinnest. A deeper spot face would give a whole ring only by cutting the cheek down to about 1 mm at the hole; that was not considered further.
- **The seat revision** fills the cheek up to the knuckle planes inside a 6.5 mm radius, with a 45° skirt down to the skin, inside the cheek's own
  outline (`ClevisSpec.seat_radius_mm = 6.5`, `seat_land = True`). Where the skin stands above a plane it is cut flat inside that radius and then
  along a 1 mm cove that leaves the seat tangentially (`SEAT_COVE_MM`), so there is no sharp inside corner at the foot of the ring; the issued spot
  faces have such a corner, at 5 mm radius. On this joint the pocket has no wall either: the slicer inspection finds its edge 0.68 and 0.75 mm high
  on the two faces, below the cove's 1 mm. Where a skin stood more than 1 mm above the plane, a wall of the difference would remain beyond the cove. The ring is whole, nothing stands in it, and no cheek under it is thinner than
  its 1.8 mm; on the trailing-edge side the cheek at the hole grows from about 1.1 to 1.8 mm. The flat part of the fill lies under the bearing element;
  its skirt reaches 1.8 mm beyond the ring (8.3 mm radius), so on the trailing-edge side a crescent of fill stands above the original skin outside
  the washer's outline too. The knuckle thickness and the fold envelope are unchanged. Both issued kits keep their identity: the two
  new fields are left out of a joint's identity at their issued values.

**Hardware.** Two provisional metal pivots are named in `clevis_kit.PIVOT_HARDWARE`; nothing is purchased or measured.

| | S5 (chosen for the specimen and the model) | H12 |
|---|---|---|
| Parts | Ø8 sleeve through the knuckle, M5 button-head screw, two washers 5.3 × 12 × 1, nut | turned Ø8 pin with a Ø12 × 1.6 head, retaining washer in a groove |
| What bears on the seats | the two washers | the head; the retaining washer |
| Retention | the washers are clamped on the sleeve's ends by the screw: no clip, no groove | the ring's seat in its groove: a connection of its own |
| Axial play | set by the sleeve's length over the measured knuckle: 0.15 nominal, 0.35 largest | set by the groove's position: fixed when the pin is made |
| Height above each knuckle face | 3.75 mm (washer and screw head); 3.85 mm (play, washer and thin nut) | 1.6 mm (head); 1.85 mm (play, ring and pin end) |
| Availability | catalogue parts; the sleeve is cut to length (or a 6 mm spacer with a shim) | a turned part |
| Open | that the nut stays tight; a 5.3 × 12 washer is not the ISO 7089 M5 size (that one is 10 mm) and no source for it was confirmed | groove and ring strength; ring size not confirmed |

S5 is chosen because its retention is what the model already draws (a ring that is one body with the pin: a clamped washer is that, a clip in a
groove is not), its play can be set after the knuckle has been measured, and it needs no turned part. It stands about twice as high above the blade
as H12. Both use the same seats, so the choice can be revisited without changing the printed parts. In the model the solid Ø8 pin stands for sleeve
and screw together: a sleeve of 5.1 mm bore alone has about 84 % of its bending stiffness, the screw inside it is ignored, and the case file's own note
rounds that to 85 %. The earlier record's printed-pin run, with a pin about seventy times softer, moved the governing value by a few percent, so
this difference is not resolved further here.

![Axial stack](fig_seat_stack.png)

*The stack with idealised flat cheeks at the nominal and the largest play (numbers only; no blade surface is drawn). The dimensioned plan and the two
sections through the pin axis, cut from the solids, are in the owner-private specimen package.*

**Offset and tilt of the pin.** With the pin 0.1 mm off centre (its radial clearance) in four directions the 12 mm ring stays whole (last column
above): the ring is 0.5 mm wider in radius than the element. Tilt is limited by whichever comes first: the hole (0.2 mm diametral clearance over
the 6.1 mm between the outer cheek faces: 1.9°) or the two washers (one rim on its seat on one side, the other washer's opposite rim on its seat:
the axial play over the 12 mm between those rims, 0.7° at 0.15 mm play and 1.7° at 0.35 mm). With a whole ring the washers therefore stop the tilt
first, in every direction. With the issued seat a tilt toward the trailing edge found no seat under the rim (the skin lies below the plane there), so
only the hole limited it. These are rigid-body angles from the nominal sizes; where the head bears under load is the contact model's result (section 3.1).

**Three different areas**, kept apart in the model's records and below:

1. the element's *nominal annular bearing area* (its own face between the hole and its radius);
2. the *CAD-supported overlap* (the table above) and the *target faces the model selected* as possibly in contact (flat cheek faces on the seat
   plane within 2 mm of the element; as meshed);
3. the *area in contact under a solved load*, which is a sum of mesh faces whose pressure exceeds a threshold: per element average, and node by
   node. Neither is a measured footprint; with a handful of faces in contact it is not a resolved pressure either.

The roughly 22.5 mm² quoted in the earlier record was item 2's *selected target area* of the issued seat (23.7 mm² in the three radius-2 beam-spider
runs), not a contact area: those runs report 0.84 mm² and two sliding elements at the head.

## 3. Contact model of the revision

Specimen `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13` (joint `caa56bd87fed`, specimen `6006afcf0fb5`); every run is read with the strict contract (stored physical-case identity required: True). The series uses the linear coupling (RBE3) of the earlier record's mesh studies; a label ending in `_x` uses the beam-spider coupling, with `u` the unsymmetric Newton matrix and `k` the contact stiffness updated at every iteration. The linear coupling keeps the lever arms of the undeformed model, so with the tongue tilted it carries the moments a few N·mm off: the column *moment error* is the largest difference between an applied and a reacted moment component, and the gate is 2 % of the moment scale (7.1 N·mm at the reference point).

| Run | Counted | Identity | Governing utilisation with safety factor 2 (stress, criterion, zone) | Stop force [N] | Tongue tilt about the chord [°] | Moment error [N·mm] | Solve [s] |
|---|---|---|---|---|---|---|---|
| `rotor_contact_600` | yes | stored | 0.97 (9.7 MPa, across layer tension, tongue_hole) | 7.94 | 1.68 | 4.0 | 1540 |
| `rotor_contact_400` | yes | stored | 1.14 (11.4 MPa, across layer tension, tongue_hole) | 7.81 | 1.64 | 5.5 | 2368 |
| `rotor_gapmax` | yes | stored | 0.94 (9.4 MPa, across layer tension, tongue_hole) | 7.90 | 1.74 | 6.1 | 1258 |
| `rotor_at_coupling` | yes | stored | 0.85 (8.5 MPa, across layer tension, tongue_hole) | 7.94 | 1.34 | 2.2 | 549 |
| `rotor_contactp_600` | yes | stored | 0.96 (9.6 MPa, across layer tension, tongue_hole) | 7.93 | 1.68 | 4.0 | 1588 |
| `rotor_contactp_400` | yes | stored | 1.15 (11.5 MPa, across layer tension, tongue_hole) | 7.88 | 1.64 | 5.5 | 5860 |
| `rotor_allowance_speed_knuckle_` | **no**: applied vs reacted: My about the origin; applied vs reacted: My about the second point | stored | — | — | — | 15.8 | 2370 |
| `fixture_tab` | yes | stored | 0.85 (8.5 MPa, across layer tension, tongue_hole) | 7.90 | 1.09 | 0.4 | 913 |
| `rotor_rootlow_250` | **no**: applied vs reacted: My about the origin; applied vs reacted: My about the second point | stored | — | — | — | 7.4 | 705 |
| `rotor` | yes | stored | 0.89 (8.9 MPa, across layer tension, tongue_hole) | 7.85 | 1.69 | 6.1 | 1272 |

*Counted* means: every load step converged, intended against applied and applied against reacted loads agree about two points, the weak supports carry under 2 % of the load, tongue and pin balance as free bodies, and the run's physical case is the one the current files give. It says nothing about mesh convergence, which is judged per quantity below.

### 3.1 Seats and contacts in the base run `rotor`

| Element | 1 nominal ring, as meshed [mm²] | 2a seat under the element, as meshed [mm²] | 2b targets selected [mm²] | Force [N] | 3 area with pressure, element average [mm²] | 3 area with pressure, by node [mm²] | Largest pressure, element average / nodal [MPa] |
|---|---|---|---|---|---|---|---|
| head washer on its seat (−w) | 62.8 | 60.5 | 89.6 | 4.98 | 1.69 (5 of 182 elements) | 0.99 (6 nodes) | 3.9 / 5.8 |
| nut washer on its seat (+w) | 62.8 | 57.6 | 88.1 | 0.00 | 0.00 (0 of 182 elements) | 0.00 (0 nodes) | 0.0 / 0.0 |

Columns 1 to 2b are geometry of the mesh and do not depend on the load. Column 3 is the solved state: faces of the pin's element whose averaged pressure exceeds 2 % of the pair's largest, and the same from the pressure at each face's six nodes. A nut washer that carries nothing is at its axial play, not in contact. A patch of a few faces is not a resolved pressure: see the mesh verdicts.

| Contact | Force [N] | Largest pressure, element average / nodal [MPa] | Area with pressure, element average / by node [mm²] | Elements sticking / sliding / between open and closed | Contact face edge [mm] | Largest penetration [µm] |
|---|---|---|---|---|---|---|
| pin in the −w cheek hole | 59.49 | 14.5 / 15.0 | 6.69 / 3.55 | 15 / 2 / 0 | 0.84 | 0.72 |
| pin in the +w cheek hole | 22.88 | 22.1 / 26.1 | 2.41 / 0.60 | 0 / 4 / 4 | 0.88 | 1.11 |
| pin in the tongue hole | 82.87 | 25.1 / 19.2 | 6.94 / 3.30 | 17 / 5 / 4 | 0.80 | 1.25 |
| stop tail on its wall | 7.85 | 8.5 / 4.0 | 2.73 / 1.23 | 3 / 3 / 4 | 0.60 | 0.43 |

An element's status is one averaged value, so an element with one closed corner reads between open and closed: it is counted as open by the first two numbers and listed by the third. That is why a pair can carry a force with no element counted as closed.

| Zone (nodal peak) | Tension in the layer plane [MPa] (allowable 40) | Tension across the layers [MPa] (allowable 20) |
|---|---|---|
| −w cheek at the hole | 11.0 | 6.8 |
| +w cheek at the hole | 9.0 | 2.1 |
| tongue at the hole | 13.9 | 8.9 |
| tail root | 9.7 | 4.8 |
| stop wall | 7.3 | 6.4 |

### 3.2 Mesh studies: one verdict per quantity

Criterion, declared before the first study and unchanged: at least three solved levels of one fixed-region quantity; the last step is at most 5 % and not larger than the step before it (unless both are within 1 %). A value below an allowable is not convergence. A series counts as a refinement study only if its levels are runs of one physical case with different meshes and each level's size in the region is at most 0.9 of the one before.

**governing tension in the printed bodies**

| Quantity | Values, coarse to fine | Region size [mm] | Verdict | Why |
|---|---|---|---|---|
| contact: bodies.governing_ratio | 0.446, 0.484, 0.569 | 1.03, 0.77, 0.53 | **not converged** | the last step is +17.7 % |
| contact: zone cheek_hole_neg.in_plane_mpa | 11.037, 11.029, 10.923 | 1.03, 0.77, 0.53 | **converged** | last step -1.0 % after -0.1 % |
| contact: zone cheek_hole_neg.across_layers_mpa | 6.849, 7.065, 8.230 | 1.03, 0.77, 0.53 | **not converged** | the last step is +16.5 % |
| contact: zone cheek_hole_pos.in_plane_mpa | 9.017, 9.078, 9.024 | 1.03, 0.77, 0.53 | **converged** | last step -0.6 % after +0.7 % |
| contact: zone cheek_hole_pos.across_layers_mpa | 2.062, 2.523, 3.821 | 1.03, 0.77, 0.53 | **not converged** | the last step is +51.4 % |
| contact: zone tongue_hole.in_plane_mpa | 13.852, 13.980, 13.935 | 1.03, 0.77, 0.53 | **converged** | last step -0.3 % after +0.9 % |
| contact: zone tongue_hole.across_layers_mpa | 8.919, 9.678, 11.389 | 1.03, 0.77, 0.53 | **not converged** | the last step is +17.7 % |
| contactp: bodies.governing_ratio | 0.446, 0.482, 0.577 | 1.03, 0.77, 0.53 | **not converged** | the last step is +19.8 % |
| contactp: zone cheek_hole_neg.in_plane_mpa | 11.037, 11.024, 10.975 | 1.03, 0.77, 0.53 | **converged** | last step -0.4 % after -0.1 % |
| contactp: zone cheek_hole_neg.across_layers_mpa | 6.849, 7.046, 8.070 | 1.03, 0.77, 0.53 | **not converged** | the last step is +14.5 % |
| contactp: zone cheek_hole_pos.in_plane_mpa | 9.017, 9.054, 9.032 | 1.03, 0.77, 0.53 | **converged** | last step -0.2 % after +0.4 % |
| contactp: zone cheek_hole_pos.across_layers_mpa | 2.062, 2.527, 3.717 | 1.03, 0.77, 0.53 | **not converged** | the last step is +47.1 % |
| contactp: zone tongue_hole.in_plane_mpa | 13.852, 13.982, 13.911 | 1.03, 0.77, 0.53 | **converged** | last step -0.5 % after +0.9 % |
| contactp: zone tongue_hole.across_layers_mpa | 8.919, 9.636, 11.549 | 1.03, 0.77, 0.53 | **not converged** | the last step is +19.8 % |

**hole and seat regions (fixed probes)**

| Quantity | Values, coarse to fine | Region size [mm] | Verdict | Why |
|---|---|---|---|---|
| contact: cheek_hole_neg.s_in_plane_max | 11.037, 11.029, 10.923 | 1.03, 0.77, 0.53 | **converged** | last step -1.0 % after -0.1 % |
| contact: cheek_hole_neg.s_across_layers_max | 6.849, 7.065, 8.230 | 1.03, 0.77, 0.53 | **not converged** | the last step is +16.5 % |
| contact: cheek_hole_neg.tau_interlayer_max | 5.534, 6.078, 5.791 | 1.03, 0.77, 0.53 | **converged** | last step -4.7 % after +9.8 % |
| contact: cheek_hole_pos.s_in_plane_max | 9.017, 9.078, 9.024 | 1.03, 0.77, 0.53 | **converged** | last step -0.6 % after +0.7 % |
| contact: cheek_hole_pos.s_across_layers_max | 2.062, 2.523, 3.821 | 1.03, 0.77, 0.53 | **not converged** | the last step is +51.4 % |
| contact: cheek_hole_pos.tau_interlayer_max | 5.888, 7.620, 7.005 | 1.03, 0.77, 0.53 | **not converged** | the last step is -8.1 % |
| contact: tongue_hole.s_in_plane_max | 13.852, 13.980, 13.935 | 1.03, 0.77, 0.53 | **converged** | last step -0.3 % after +0.9 % |
| contact: tongue_hole.s_across_layers_max | 8.919, 9.678, 11.389 | 1.03, 0.77, 0.53 | **not converged** | the last step is +17.7 % |
| contact: tongue_hole.tau_interlayer_max | 11.755, 12.860, 13.424 | 1.03, 0.77, 0.53 | **converged** | last step +4.4 % after +9.4 % |
| contact: pin_body.s_in_plane_max | 9.060, 8.457, 9.980 | 1.03, 0.77, 0.53 | **not converged** | the last step is +18.0 % |
| contact: pin_body.s_across_layers_max | 5.773, 5.401, 6.882 | 1.03, 0.77, 0.53 | **not converged** | the last step is +27.4 % |
| contact: pin_body.tau_interlayer_max | 4.630, 4.603, 7.094 | 1.03, 0.77, 0.53 | **not converged** | the last step is +54.1 % |
| contactp: cheek_hole_neg.s_in_plane_max | 11.037, 11.024, 10.975 | 1.03, 0.77, 0.53 | **converged** | last step -0.4 % after -0.1 % |
| contactp: cheek_hole_neg.s_across_layers_max | 6.849, 7.046, 8.070 | 1.03, 0.77, 0.53 | **not converged** | the last step is +14.5 % |
| contactp: cheek_hole_neg.tau_interlayer_max | 5.534, 6.062, 5.757 | 1.03, 0.77, 0.53 | **not converged** | the last step is -5.0 % |
| contactp: cheek_hole_pos.s_in_plane_max | 9.017, 9.054, 9.032 | 1.03, 0.77, 0.53 | **converged** | last step -0.2 % after +0.4 % |
| contactp: cheek_hole_pos.s_across_layers_max | 2.062, 2.527, 3.717 | 1.03, 0.77, 0.53 | **not converged** | the last step is +47.1 % |
| contactp: cheek_hole_pos.tau_interlayer_max | 5.888, 7.613, 6.915 | 1.03, 0.77, 0.53 | **not converged** | the last step is -9.2 % |
| contactp: tongue_hole.s_in_plane_max | 13.852, 13.982, 13.911 | 1.03, 0.77, 0.53 | **converged** | last step -0.5 % after +0.9 % |
| contactp: tongue_hole.s_across_layers_max | 8.919, 9.636, 11.549 | 1.03, 0.77, 0.53 | **not converged** | the last step is +19.8 % |
| contactp: tongue_hole.tau_interlayer_max | 11.755, 12.853, 13.461 | 1.03, 0.77, 0.53 | **converged** | last step +4.7 % after +9.3 % |

**contacts: pressure, area, force**

| Quantity | Values, coarse to fine | Region size [mm] | Verdict | Why |
|---|---|---|---|---|
| contact: stop.force_n | 7.854, 7.937, 7.814 | 1.03, 0.77, 0.53 | **not converged** | the steps are growing (+1.1 %, then -1.6 %) |
| contact: pin_tongue.pressure_max_mpa (element average) | 25.067, 26.756, 28.354 | 0.80, 0.58, 0.39 | **not converged** | the last step is +6.0 % |
| contact: pin_tongue.pressure_max_mpa (nodal) | 19.155, 21.245, 23.803 | 0.80, 0.58, 0.39 | **not converged** | the last step is +12.0 % |
| contact: pin_tongue.area_mm2 (nodal) | 3.304, 3.248, 3.332 | 0.80, 0.58, 0.39 | **not converged** | the steps are growing (-1.7 %, then +2.6 %) |
| contact: pin_tongue.force_n | 82.875, 82.778, 82.868 | 1.03, 0.77, 0.53 | **converged** | last step +0.1 % after -0.1 % |
| contact: pin_cheek_pos.pressure_max_mpa (element average) | 22.128, 33.718, 33.398 | 0.88, 0.55, 0.39 | **converged** | last step -0.9 % after +52.4 % |
| contact: pin_cheek_pos.pressure_max_mpa (nodal) | 26.071, 35.269, 36.917 | 0.88, 0.55, 0.39 | **converged** | last step +4.7 % after +35.3 % |
| contact: pin_cheek_pos.area_mm2 (nodal) | 0.600, 0.697, 0.716 | 0.88, 0.55, 0.39 | **converged** | last step +2.7 % after +16.1 % |
| contact: pin_cheek_pos.force_n | 22.884, 22.716, 22.748 | 1.03, 0.77, 0.53 | **converged** | last step +0.1 % after -0.7 % |
| contact: pin_cheek_neg.pressure_max_mpa (element average) | 14.466, 15.200, 15.770 | 0.84, 0.55, 0.39 | **converged** | last step +3.8 % after +5.1 % |
| contact: pin_cheek_neg.pressure_max_mpa (nodal) | 15.004, 15.462, 15.990 | 0.84, 0.55, 0.39 | **not converged** | the steps are growing (+3.1 %, then +3.4 %) |
| contact: pin_cheek_neg.area_mm2 (nodal) | 3.546, 3.242, 3.096 | 0.84, 0.55, 0.39 | **converged** | last step -4.5 % after -8.6 % |
| contact: pin_cheek_neg.force_n | 59.487, 59.538, 59.579 | 1.03, 0.77, 0.53 | **converged** | last step +0.1 % after +0.1 % |
| contact: retain_head.pressure_max_mpa (element average) | 3.913, 3.866, 5.543 | 0.89, 0.89, 0.57 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.893, 0.893, 0.575 mm) |
| contact: retain_head.pressure_max_mpa (nodal) | 5.832, 5.359, 5.678 | 0.89, 0.89, 0.57 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.893, 0.893, 0.575 mm) |
| contact: retain_head.area_mm2 (nodal) | 0.986, 0.986, 0.651 | 0.89, 0.89, 0.57 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.893, 0.893, 0.575 mm) |
| contact: retain_head.force_n | 4.982, 4.966, 4.961 | 1.03, 0.77, 0.53 | **converged** | last step -0.1 % after -0.3 % |
| contact: retain_clip.pressure_max_mpa (element average) | 0.000, 0.000, 0.000 | 0.89, 0.89, 0.57 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.893, 0.893, 0.575 mm) |
| contact: retain_clip.pressure_max_mpa (nodal) | 0.000, 0.000, 0.000 | 0.89, 0.89, 0.57 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.893, 0.893, 0.575 mm) |
| contact: retain_clip.area_mm2 (nodal) | 0.000, 0.000, 0.000 | 0.89, 0.89, 0.57 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.893, 0.893, 0.575 mm) |
| contact: retain_clip.force_n | 0.000, 0.000, 0.000 | 1.03, 0.77, 0.53 | **converged** | last step +0.0 % after +0.0 % |
| contact: stop.pressure_max_mpa (element average) | 8.520, 8.774, 8.475 | 0.60, 0.60, 0.60 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.602, 0.602, 0.602 mm) |
| contact: stop.pressure_max_mpa (nodal) | 3.974, 4.051, 3.941 | 0.60, 0.60, 0.60 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.602, 0.602, 0.602 mm) |
| contact: stop.area_mm2 (nodal) | 1.230, 1.230, 1.230 | 0.60, 0.60, 0.60 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.602, 0.602, 0.602 mm) |
| contactp: stop.force_n | 7.854, 7.926, 7.883 | 1.03, 0.77, 0.53 | **converged** | last step -0.6 % after +0.9 % |
| contactp: pin_tongue.pressure_max_mpa (element average) | 25.067, 26.714, 28.342 | 0.80, 0.58, 0.39 | **not converged** | the last step is +6.1 % |
| contactp: pin_tongue.pressure_max_mpa (nodal) | 19.155, 21.232, 23.803 | 0.80, 0.58, 0.39 | **not converged** | the last step is +12.1 % |
| contactp: pin_tongue.area_mm2 (nodal) | 3.304, 3.248, 3.332 | 0.80, 0.58, 0.39 | **not converged** | the steps are growing (-1.7 %, then +2.6 %) |
| contactp: pin_tongue.force_n | 82.875, 82.823, 82.862 | 1.03, 0.77, 0.53 | **converged** | last step +0.0 % after -0.1 % |
| contactp: pin_cheek_pos.pressure_max_mpa (element average) | 22.128, 33.673, 33.309 | 0.88, 0.55, 0.39 | **converged** | last step -1.1 % after +52.2 % |
| contactp: pin_cheek_pos.pressure_max_mpa (nodal) | 26.071, 35.189, 36.764 | 0.88, 0.55, 0.39 | **converged** | last step +4.5 % after +35.0 % |
| contactp: pin_cheek_pos.area_mm2 (nodal) | 0.600, 0.697, 0.716 | 0.88, 0.55, 0.39 | **converged** | last step +2.7 % after +16.1 % |
| contactp: pin_cheek_pos.force_n | 22.884, 22.718, 22.729 | 1.03, 0.77, 0.53 | **converged** | last step +0.0 % after -0.7 % |
| contactp: pin_cheek_neg.pressure_max_mpa (element average) | 14.466, 15.163, 15.692 | 0.84, 0.55, 0.39 | **converged** | last step +3.5 % after +4.8 % |
| contactp: pin_cheek_neg.pressure_max_mpa (nodal) | 15.004, 15.424, 15.888 | 0.84, 0.55, 0.39 | **not converged** | the steps are growing (+2.8 %, then +3.0 %) |
| contactp: pin_cheek_neg.area_mm2 (nodal) | 3.546, 3.242, 3.096 | 0.84, 0.55, 0.39 | **converged** | last step -4.5 % after -8.6 % |
| contactp: pin_cheek_neg.force_n | 59.487, 59.534, 59.639 | 1.03, 0.77, 0.53 | **converged** | last step +0.2 % after +0.1 % |
| contactp: retain_head.pressure_max_mpa (element average) | 3.913, 5.727, 8.058 | 0.89, 0.57, 0.38 | **not converged** | the last step is +40.7 % |
| contactp: retain_head.pressure_max_mpa (nodal) | 5.832, 5.603, 8.931 | 0.89, 0.57, 0.38 | **not converged** | the last step is +59.4 % |
| contactp: retain_head.area_mm2 (nodal) | 0.986, 0.647, 0.433 | 0.89, 0.57, 0.38 | **not converged** | the last step is -33.0 % |
| contactp: retain_head.force_n | 4.982, 4.982, 4.946 | 1.03, 0.77, 0.53 | **converged** | last step -0.7 % after -0.0 % |
| contactp: retain_clip.pressure_max_mpa (element average) | 0.000, 0.000, 0.000 | 0.89, 0.57, 0.38 | **converged** | last step +0.0 % after +0.0 % |
| contactp: retain_clip.pressure_max_mpa (nodal) | 0.000, 0.000, 0.000 | 0.89, 0.57, 0.38 | **converged** | last step +0.0 % after +0.0 % |
| contactp: retain_clip.area_mm2 (nodal) | 0.000, 0.000, 0.000 | 0.89, 0.57, 0.38 | **converged** | last step +0.0 % after +0.0 % |
| contactp: retain_clip.force_n | 0.000, 0.000, 0.000 | 1.03, 0.77, 0.53 | **converged** | last step +0.0 % after +0.0 % |
| contactp: stop.pressure_max_mpa (element average) | 8.520, 8.765, 8.507 | 0.60, 0.60, 0.60 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.602, 0.602, 0.602 mm) |
| contactp: stop.pressure_max_mpa (nodal) | 3.974, 4.046, 3.955 | 0.60, 0.60, 0.60 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.602, 0.602, 0.602 mm) |
| contactp: stop.area_mm2 (nodal) | 1.230, 1.230, 1.230 | 0.60, 0.60, 0.60 | **not a refinement study** | the levels are not distinct refinements: each size must be at most 0.9 of the one before (0.602, 0.602, 0.602 mm) |

**global response**

| Quantity | Values, coarse to fine | Region size [mm] | Verdict | Why |
|---|---|---|---|---|
| contact: strain_energy_nmm | 8.378, 8.459, 8.384 | 1.03, 0.77, 0.53 | **converged** | last step -0.9 % after +1.0 % |
| contact: pin.section_tension_mpa | 1.404, 1.404, 1.407 | 1.03, 0.77, 0.53 | **converged** | last step +0.2 % after +0.0 % |
| contactp: strain_energy_nmm | 8.378, 8.453, 8.390 | 1.03, 0.77, 0.53 | **converged** | last step -0.7 % after +0.9 % |
| contactp: pin.section_tension_mpa | 1.404, 1.404, 1.404 | 1.03, 0.77, 0.53 | **converged** | last step +0.0 % after -0.0 % |

**The levels as meshed** (cheek region / tongue region around the hole):

| Level | Nodes | Contact elements | Mean edge [mm] | Elements through the section | Elements around the hole | Worst element quality (1 = regular) |
|---|---|---|---|---|---|---|
| `rotor` | 92556 | 6096 | 1.03 / 1.00 | 1.7 / 2.0 | 25 / 26 | 0.081 / 0.255 |
| `rotor_contact_400` | 142298 | 9451 | 0.53 / 0.53 | 3.4 / 3.8 | 48 / 49 | 0.072 / 0.444 |
| `rotor_contact_600` | 101189 | 7058 | 0.77 / 0.75 | 2.3 / 2.7 | 34 / 34 | 0.071 / 0.364 |
| `rotor_rootlow_250` | not counted |  |  |  |  |  |
| `rotor_contactp_400` | 186570 | 10533 | 0.53 / 0.53 | 3.4 / 3.8 | 48 / 49 | 0.072 / 0.444 |
| `rotor_contactp_600` | 114692 | 7572 | 0.77 / 0.75 | 2.3 / 2.7 | 34 / 34 | 0.071 / 0.364 |

Solver convergence (every load step, in the runs table), root convergence, contact convergence and convergence of the governing tension are four different statements. A verdict on one is no evidence for another.

### 3.3 Boundary distance: the blade stub

| Case | Governing utilisation with safety factor (zone) | −w cheek hole, across layers [MPa] | Tongue hole, in plane [MPa] | Stop force [N] | Tilt about the chord [°] | Head washer force [N] |
|---|---|---|---|---|---|---|
| stub 15 mm beyond the knuckle (the specimen) | 0.89 (tongue_hole) | 6.85 | 13.85 | 7.85 | 1.69 | 4.98 |
| stub 28 mm beyond the knuckle | 0.97 (tongue_hole) | 6.78 | 13.19 | 8.09 | 1.59 | 4.85 |
| stub 56 mm beyond the knuckle | no stored run (stopped by hand or not started: section 3.6) |  |  |  |  |  |

The same joint, load and mesh sizes; only the length of blade between the knuckle and the coupled end changes (the coupling takes the last 12 mm). The differences are observed differences between three models, not an error bound.

### 3.4 Where the load acts as the tongue tilts

| Case | Governing utilisation with safety factor (zone) | −w cheek hole, across layers [MPa] | Tongue hole, in plane [MPa] | Stop force [N] | Tilt about the chord [°] | Head washer force [N] |
|---|---|---|---|---|---|---|
| dead load at the outer blade's centre of mass (the reference) | 0.89 (tongue_hole) | 6.85 | 13.85 | 7.85 | 1.69 | 4.98 |
| dead load at the coupled stub end | 0.85 (tongue_hole) | 6.48 | 12.50 | 7.94 | 1.34 | 4.70 |

In the reference run the load point travels 1.91 mm and the moment reacted about the fixed hinge origin is M = (88.4, 3.1, -258.6) N·mm against the intended (247.6, 5.7, -257.5); with the load at the stub end it is (45.6, 8.1, -260.1) N·mm.

Both are dead loads: a fixed force and couple that travel with a point of the blade. The agreement of the initial resultant with the intended one (checked before every solve) is therefore a statement about the undeformed model. A centrifugal field would change with the blade's position (it pulls a tilted blade back) and an aerodynamic load with its attitude; neither update is modelled. The two rows bracket where a dead load can act, not that physics.

### 3.5 Axial play, the adverse point, the fixture case

| Case | Governing utilisation with safety factor (zone) | −w cheek hole, across layers [MPa] | Tongue hole, in plane [MPa] | Stop force [N] | Tilt about the chord [°] | Head washer force [N] |
|---|---|---|---|---|---|---|
| nominal play 0.15 mm (the reference) | 0.89 (tongue_hole) | 6.85 | 13.85 | 7.85 | 1.69 | 4.98 |
| largest play 0.35 mm | 0.94 (tongue_hole) | 7.46 | 13.62 | 7.90 | 1.74 | 1.14 |
| adverse point (2097 rpm scenario) | not counted: applied vs reacted: My about the origin; applied vs reacted: My about the second point |  |  |  |  |  |
| fixture: one force at the tab hole | 0.85 (tongue_hole) | 5.99 | 12.10 | 7.90 | 1.09 | 2.40 |

The adverse point is a scenario (the knuckle's span carrying no thrust and a drag coefficient of 1 on its thickness), not a measured requirement and not an upper bound. No speed margin follows from one nominal point, and a contact result is not scaled to another load. The fixture case is the single force a tab fixture can apply: another loading, kept under its own name.

### 3.6 Runs that were stopped by hand

solves of 2026-12-04/05 that were stopped by hand before they ended. None stored a record and none is counted or summarised anywhere else. The state is the last one in the solver's own output when it was stopped; that output is flushed late, so a run may have been somewhat further. A stopped run is not a failed run and not a result.

| Specimen | Run | Coupling | Solver setting | Minutes | Stopped in load step | At time (increment) | Observation | Why stopped |
|---|---|---|---|---|---|---|---|---|
| SB-h231-p8-t20-c18-fwd55-r73-rf2-s13 (first build, pocket still with a wall) | `rotor` | beam spider | as the earlier record | 25 | 2 | 1.576 (0.0047) | the largest degree-of-freedom increment repeated in a cycle of three iterations (-0.035, -0.0055, +0.0047) at a time increment of 0.003: a chatter that a smaller increment does not remove | at that increment the load step needed about an hour more; the geometry was then changed (cove) |
| SB-h231-p8-t20-c18-fwd55-r73-rf2 (earlier record, issued seat) | `rotor` | beam spider | contact stiffness updated at every iteration | 51 | 2 | 1.677 (0.0054) | the run that ended as 'not converged' at time 1.64 in the earlier record got past that time with the update, at increments of 0.0024 to 0.0054 | the setting did not remove the chatter |
| SB-h231-p8-t20-c18-fwd55-r73-rf2-s13 | `rotor_contact_600` | beam spider | contact stiffness updated at every iteration | 29 | 2 | 1.558 (0.0137) | the increment was cut in the same part of the load step | the series was moved to the linear coupling |
| SB-h231-p8-t20-c18-fwd55-r73-rf2-s13 | `rotor` | beam spider | unsymmetric Newton matrix | 72 | 2 | 1.997 (0.0086) | close to the end of the second load step after 72 minutes; the linear-coupling run of the same model had finished all four load steps in 21 minutes | it held a solver slot that the comparison runs needed |
| SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-ls56 | `rotor` | linear (RBE3) | as the earlier record | 41 | 1 | 0.309 (0.0070) | the first load step (in-plane load, hold nodes fixed) advanced at increments of about 0.005 on the 56 mm stub; the 15 mm stub's run passed that step in 15 increments | at that pace the run needed several hours; the 28 mm stub's run had taken 99 minutes |

Together with the earlier record's failed runs (every one of them ended by the solver itself with *solution not converged* in the second load step, by its own log) these say where the difficulty is: with the beam-spider coupling the second load step, in which the force along the pin and the two remaining couples are added, is slow or does not converge; the linear coupling passes it in a few increments. Neither a faster contact stiffness update nor the unsymmetric matrix removed it in the time given. No tolerance or check was changed to get a run counted.

## 4. Comparators

| Design | Run | Governing utilisation with safety factor 2 | Identity |
|---|---|---|---|
| forward, 2 mm root, whole seats, pivot S5 (this revision) | `rotor` | 0.89 (8.9 MPa, across layer tension, tongue_hole) | stored |
| forward, 2 mm root, issued seats, kit-size head (earlier record) | `rotor_rootlow_500_x` | 0.81 (8.1 MPa, across layer tension, tongue_hole) | recorded fields |
| backward, Ø6 pin (comparator, base mesh) | `rotor` | 1.53 (15.3 MPa, across layer tension, stop_wall) | recorded fields |

The backward comparator's base-mesh value and its refined values are not of equal confidence. Its governing place is the stop wall's corner: across-layer tension 15.25, 21.25, 23.19 MPa at region sizes 0.62, 0.34, 0.19 mm (**not converged**: the last step is +9.1 %). With the safety factor that is 1.53 on the base mesh and 2.32 at the finest level solved, and still rising: the comparison says the backward design is above the exploratory limit, not by how much.

The earlier forward record used a 12 mm head on seats that did not hold it (section 2): its head contact was a model of a seat the solid did not have. Its tail-root result does not depend on the head and stands as that record's result; it is not evidence for this revision, whose own root check is in section 3.2.

## 5. Folding of the exact revised assembly

`tools/motion.py` builds this joint's own solids (the stored sweep and play of the base candidate belong to the sharp-root joint with the earlier seats and are not used) and records `candidates/SB-h231-p8-t20-c18-fwd55-r73-rf2-s13/motion.json`. Rigid nominal solids at sampled states: not a proof over a continuous range of angle or play.

**Nominal fold, full blades (hub to tip, 1° steps, refined to 0.25°):** clear to **87.00°**, in contact at 87.25° (the outer blade's shoulder on a cheek rim; the first 1° sample in contact is 88°); failed poses: 0; the stop engages. The rest of the rotor (hub, opposite blade, its pivot) is out of reach (reach from bounding-box corners, an upper bound; the reach and its margins are a blade part's extent and are in the private record).

**Short-specimen travel (not the rotor's):** the joint on its stubs against its own inner body is clear to 87.00°, like the full blades; the specimen as it is printed (clamp block, load tab, and both parts cut flat just inside the fold-side edge), as stored with the specimen record, to 97.69° (3° steps, refined). The two differ in the fixtures and in that flat: the flat removes the edge strip where the shoulder meets the cheek rim at 87°. That reading follows from how the specimen is built; it was not checked by a run of its own. The printed specimen is therefore expected to fold further than the rotor's joint, and its angle says nothing about the rotor's travel.

**Pivot S5 in the fold** (smallest distance to the folding body: nominal fold over its angles / the 81 played poses; the stack at three positions in its axial play):

| Part | head washer on its seat, nominal play | nut washer on its seat, nominal play | nut washer on its seat, largest play |
|---|---|---|---|
| sleeve | 0.10 / 0.00 | 0.10 / 0.00 | 0.10 / 0.00 |
| washer head | 2.05 / 1.81 | 2.20 / 1.96 | 2.40 / 2.16 |
| washer nut | 2.20 / 1.96 | 2.05 / 1.81 | 2.05 / 1.81 |
| screw head | 3.05 / 2.81 | 3.20 / 2.96 | 3.40 / 3.16 |
| nut | 3.20 / 2.96 | 3.05 / 2.81 | 3.05 / 2.81 |

The sleeve is the pin: in 16 of 81 played poses the tongue's hole wall lies on it (the play taken up on the pin; overlap below the 0.01 mm³ threshold). No pose brings the tongue onto a washer: the smallest distance is 1.81 mm, a whole cheek. The hardware is drawn as bodies of revolution about the fold axis, so these distances do not depend on the fold angle (checked on 17 poses at two more angles).

**Access:** a cylinder of 6 mm radius along the pin axis, 30 mm beyond the screw head and beyond the nut, is free of both blades and the hub with the blades open and folded at 87°.

**Played motion** (81 of 81 poses, 1476 states; Ø8 sleeve in the Ø8.2 hole, float 0.2 mm diametral at 95 %; every change of class located within 0.25°). Three different statements:

- (a) *every pose clear with its whole float*: at each sampled angle from 15° to 86°;
- (b) *passable when part of the in-plane float is given up*: to 87° (65 states in 38 poses are not clear with the whole pose: 56 are the blade seated on its stop at or just off the open pose, 9 are contact-constrained);
- (c) *what ends it*: at 87.25° 36 poses are at the nominal fold end, 45 poses are still clear; binding states: 0; unresolved states: 3.

| Fold angle [°] | clear | intended stop seating | contact-constrained | binding | nominal fold end | unresolved |
|---|---|---|---|---|---|---|
| 0 | 43 | 38 | 0 | 0 | 0 | 0 |
| 0.25 | 63 | 18 | 0 | 0 | 0 | 0 |
| 15 | 81 | 0 | 0 | 0 | 0 | 0 |
| 30 | 81 | 0 | 0 | 0 | 0 | 0 |
| 45 | 81 | 0 | 0 | 0 | 0 | 0 |
| 60 | 81 | 0 | 0 | 0 | 0 | 0 |
| 75 | 81 | 0 | 0 | 0 | 0 | 0 |
| 81 | 81 | 0 | 0 | 0 | 0 | 0 |
| 82 | 81 | 0 | 0 | 0 | 0 | 0 |
| 83 | 81 | 0 | 0 | 0 | 0 | 0 |
| 84 | 81 | 0 | 0 | 0 | 0 | 0 |
| 85 | 81 | 0 | 0 | 0 | 0 | 0 |
| 86 | 81 | 0 | 0 | 0 | 0 | 0 |
| 87 | 72 | 0 | 9 | 0 | 0 | 0 |
| 87.25 | 45 | 0 | 0 | 0 | 36 | 0 |

Unresolved (a kernel failure, kept as such): `in-plane 225, rx+1` at 87° during the float bisection: the kernel failed at 25 % of the float, and the largest share found clear is 19 % (a lower bound: the failed share may or may not be clear); `in-plane 225, ry+1` at 87° during the float bisection: the kernel failed at 31 % of the float, and the largest share found clear is 25 % (a lower bound: the failed share may or may not be clear); `in-plane 225, w+1 rx+1 ry+1` at 87° during the float bisection: the kernel failed at 25 % of the float, and the largest share found clear is 19 % (a lower bound: the failed share may or may not be clear).

Reading: the seated blade limits its own play at the open stop (the float pushed into the stop is the stop working, not a clearance fault); at every sampled angle from 15° to 86° (15° apart up to 75°, 1° apart from 81°) every pose is clear, and nothing is claimed between the samples; at 87.0° nine poses pushed toward the shoulder side meet a cheek rim unless part of their float is given up, and for three of those the kernel failed inside the bisection, so their clear share is a lower bound; 87.25° is the fold's own end. The end of travel of the poses still clear at 87.25° was not located. A blocked or unresolved end is not summarised as clear: with play, the fold is shown at the sampled angles to 86° and passable to 87°.

## 6. Slicer evidence

### Slicer reference: Bambu Studio 02.09.02.62 command line (nothing printed, nothing measured, GUI not run)

Reference process, not the operator's print. `Bambu Lab P1S 0.4 nozzle`, `Generic PLA`, process parent `0.20mm Standard @BBL X1C`. Plate A (clevis + tongue in the given print pose, bed normal +u, pin axis horizontal): 256 layers, 34.51 g, 82 min. Plate B (three gauge pins, two clips): 54 layers, 2.41 g, 16 min. Overrides are those of the CT4 reference (01B for plate A, 01A for plate B); no setting was changed for this geometry.

| Setting | Profile default | Plate A | Plate B |
|---|---|---|---|
| `wall_loops` | 2 | 3 | 3 |
| `sparse_infill_density` | 15% | 100% | 100% |
| `sparse_infill_pattern` | grid | zig-zag | zig-zag |
| `brim_type` | (not set in the profile chain: slicer default, 'auto' in the CT4 record) | outer_only | no_brim |
| `brim_width` | 5 | 3 | 5 |
| `wall_generator` | classic | arachne | classic |
| `enable_support` | 0 | 1 | 0 |
| `support_type` | tree(auto) | tree(auto) | tree(auto) |
| `support_on_build_plate_only` | 0 | 1 | 0 |

Reopen check (each saved project loaded alone by the command line and re-sliced):

| | Plate A | Plate B |
|---|---|---|
| Project settings keys / differing | 636 / 0 | 636 / 0 |
| Mesh vertices on the bed, largest difference | 3.8e-07 mm | 3.8e-07 mm |
| Layers, saved / reopened | 256 / 256 | 54 / 54 |
| Filament, saved / reopened | 11570.37 / 11578.37 mm | 806.93 / 806.94 mm |
| Slicer time, saved / reopened | 4945.7 / 4955.7 s | 941.5 / 941.5 s |
| Largest per-feature filament difference | 1.93 % (Support); model features 0.039 % | 0.16 % (Floating vertical shell); model features 0.162 % |
| Toolpath distance of model beads, p99 / max | 0.0023 / 1.2234 mm | 0.0475 / 0.2046 mm |
| G-code byte-identical | no | no |

Toolpath inspection of plate A (from the G-code; sizes are toolpath sizes at nominal line width, 0.05 mm raster):

1. Pin holes (8.2, axis horizontal): support inside a hole: no; bridge beads: 0.0 mm; roof closed by walls over air, 4 layers over the top 30 deg of the arc, largest unsupported span 2.25 mm; 2 perimeters wrap the hole wall, surface wall on every layer: yes; as sliced 8.20 mm along the bed normal, 8.25 to 8.30 mm in plane. **FUNCTIONAL-RISK**: bore crown printed over air; loop seams on the bore at its corner with a part face on 24 / 41 / 40 of 41 layers (clevis +w cheek / clevis -w cheek / tongue).
2. Seat rings (13, vertical faces): support touching ring, pocket edge or land skirt: no; pocket edge: curved: inclination varies, 10 to 76 deg to the pin axis, radial width up to 0.97 mm, 39 / 41 layers, largest lean past vertical 1.1 deg; land skirt about 45 deg, 39 / 34 layers, faces down: no; bridge beads in the ring zone: 0.0 mm; ring face is outer wall on all 65 layers: yes; loop seams on a ring face: 0. No functional-risk flag.
3. Slot and stop pocket: support between the cheeks 0.0 mm, bridge beads 0.0 mm, support or brim in the stop pocket 0.0 mm; slot width as sliced median 2.500 mm (p1 2.477, p99 2.500) against 2.5 nominal, 2.649 mm on the first layer. **FUNCTIONAL-RISK**: 49.7 mm of brim path between the slot faces at the bed; the slot face of the +w cheek is a single bead (0.39 to 0.75 mm) on 102.0 mm2 (-w cheek 0.2 mm2); cheek intervals under 0.4 mm not printed: 0.
4. Tongue tail root (radius 2): the radius spans 1.06 mm along the bed normal = 6 layers (root facing the bed) / 7 layers (root facing up); surface wall on each of them: yes; net section: `Outer wall | Inner wall | Inner wall | Inner wall | Outer wall` on 69 layers, no infill: yes, 100 % of the bead length along the span. **FUNCTIONAL-RISK**: the root facing the bed is built over support or air (3.83 / 5.15 mm2 plan), last layer spans 0.50 mm, loop seams within 0.5 mm of the radius: 3 (bed side) and 3 (upper side). A count of layers across the radius is not a strength result.
5. Stop faces: the tail's bearing band faces the bed at 22 deg, 6 layers; the clevis stop wall faces up, 6 layers, no support. Beads at the band: 38 % along the pin axis (in the face), 62 % along the span (ending on it). **FUNCTIONAL-RISK**: of 5.95 mm2 band plan area 3.13 mm2 lies above support (0.2 mm gap) and 2.82 mm2 above nothing, 4.00 mm2 is Overhang wall; loop seams within 1.5 mm: 6 (band), 6 (wall).
6. Supports (tree, from the bed only): 433 mm = 1.29 g (3.8 % of the plate). Support beneath: clevis cheek -w lower edge 54.7 mm2; tongue blade stub underside (v > 0) 14.9 mm2; tongue stop flank bearing band 3.1 mm2 (**FUNCTIONAL-RISK**); tongue tab circle underside 8.5 mm2; tongue tail lower flank inboard of the band 19.0 mm2; tongue tail root fillet (lower) 1.5 mm2 (**FUNCTIONAL-RISK**). Cheek lower edge supported: +w no, -w yes. In pin holes: no; between the cheeks: no; in the stop pocket: no. Removal needs a tool inside a functional gap: support no, brim in the slot mouth yes.
7. First layers: bed contact (CAD) clevis 423 mm2, tongue 54 mm2; brim outer_only 3 mm; slot mouth on the bed 12.3 mm long (24.6 mm of edge), 2.649 mm wide on layer 1 (elephant-foot compensation 0.15 mm), 2.495 mm on layer 2; the pin holes are not on the bed, lowest point 20.45 mm above it. **FUNCTIONAL-RISK**: brim between the slot faces (item 3).
8. Material axes: layers are span/pin-axis planes stacked along the chord (bed normal +u) in both parts; share of bead length along the span: cheeks around the hole 88 % / 90 %, tongue tail root 98 %. A load along the chord (stop force on the tail) crosses the interlayer bonds.

Plate B: pins (head on the bed) 8 / 31 / 9 layers head / shank / groove, 3 wall loops + solid core, nominal shank 7.70 / 7.80 / 7.90 mm, one aligned seam line per pin (largest deviation 1.8 deg); the groove's upper flank (0.35 to 0.45 mm, flat) is printed over air without support; clips 8 layers, arms `Outer wall | Gap infill | Outer wall`; no support, no brim.

Limits: no print, no measurement, the operator's settings are unknown, figures in the private package are renderings of the G-code, not screenshots.
## 7. The specimen package (owner-private)

Folder `outputs/private/seat_specimen_20261204/` (git-ignored: the solids are cut from the owner's source-derived blade). One revision: joint `caa56bd87fed`, specimen `6006afcf0fb5`. 59 files; names, sizes and SHA-256 (first 16 digits):

| File | Bytes | SHA-256 |
|---|---|---|
| `docs/BASLANGIC.md` | 4771 | `ad28bf1282032152…` |
| `docs/OLCUM_PROTOKOLU.md` | 8975 | `4a2f2fa14af1a4ff…` |
| `docs/OPERATOR_NOTU.md` | 5986 | `80f4abf65a3935fe…` |
| `drawings/drawing_1_plan.png` | 197870 | `93b6809e3b5fbb7b…` |
| `drawings/drawing_2_section_chord.png` | 104246 | `07f9d2addeb2b617…` |
| `drawings/drawing_3_section_span.png` | 94338 | `a1308f4c330dc711…` |
| `drawings/drawing_4_stack_schematic.png` | 100829 | `1e7b7509c7b0952d…` |
| `package.json` | 5674 | `0ecf664e0c2eb53b…` |
| `reopen_check.json` | 1732 | `7c178240943756d1…` |
| `slicer/PROCESS_REFERENCE_SBs13.md` | 25117 | `4eacf8765cdafbba…` |
| `slicer/SBs13_plateA_blade_parts.3mf` | 2467208 | `b9470411de30ee12…` |
| `slicer/SBs13_plateB_gauges.3mf` | 241459 | `caab693b841a1007…` |
| `slicer/fig_A1_clevis_side_views.jpg` | 188669 | `94f464e7d21612ec…` |
| `slicer/fig_A2_holes_root_stop_faces.jpg` | 266073 | `3d83a7be4bb3dee2…` |
| `slicer/fig_A3_clevis_layers_rings_slot_first_layer.jpg` | 301018 | `6c4da8e65cc65bf6…` |
| `slicer/fig_A4_tongue_side_view_and_stop_layer.jpg` | 213423 | `6303e592db60eaba…` |
| `slicer/fig_B1_gauge_pins_and_clip.jpg` | 220610 | `3a24479d204643f8…` |
| `slicer/manifest.json` | 8891 | `c9a56fc28a6866f8…` |
| `slicer/reopen_check.json` | 47364 | `c98f19bd4bb79375…` |
| `slicer/settings/SBs13_catal.placement.json` | 90 | `16a28b218d088740…` |
| `slicer/settings/SBs13_dil.placement.json` | 91 | `7d679787fbce31bd…` |
| `slicer/settings/gauge_clip_1.placement.json` | 92 | `27fff5691f14cff1…` |
| `slicer/settings/gauge_clip_2.placement.json` | 92 | `84c9238879fd706b…` |
| `slicer/settings/gauge_pin_770.placement.json` | 91 | `23a7f6aed34d061e…` |
| `slicer/settings/gauge_pin_780.placement.json` | 95 | `c147872328be22cb…` |
| `slicer/settings/gauge_pin_790.placement.json` | 95 | `39305f2c4bde7398…` |
| `slicer/settings/plateA_cmdline.txt` | 466 | `b923f779b1e10016…` |
| `slicer/settings/plateA_filament.json` | 7633 | `ce2d16e1c8d5e63c…` |
| `slicer/settings/plateA_input_stl_sha256.txt` | 246 | `2b642f3302b2a50d…` |
| `slicer/settings/plateA_machine.json` | 19986 | `8694b0e2698d8058…` |
| `slicer/settings/plateA_overrides.json` | 507 | `21421c84565ebb0a…` |
| `slicer/settings/plateA_process.json` | 8289 | `577032519812e839…` |
| `slicer/settings/plateA_process_profile_default.json` | 8228 | `22803411b92235d6…` |
| `slicer/settings/plateA_project_settings_as_saved.json` | 47459 | `cf5cb00591cfbfc6…` |
| `slicer/settings/plateA_slicer_result.json` | 3054 | `599668b868de1023…` |
| `slicer/settings/plateB_cmdline.txt` | 642 | `d99d399351a24245…` |
| `slicer/settings/plateB_filament.json` | 7633 | `ce2d16e1c8d5e63c…` |
| `slicer/settings/plateB_input_stl_sha256.txt` | 377 | `f5c43573783a3d12…` |
| `slicer/settings/plateB_machine.json` | 19986 | `8694b0e2698d8058…` |
| `slicer/settings/plateB_overrides.json` | 255 | `73cdb53ea30a0962…` |
| `slicer/settings/plateB_process.json` | 8286 | `0a25e20df3874d57…` |
| `slicer/settings/plateB_process_profile_default.json` | 8228 | `22803411b92235d6…` |
| `slicer/settings/plateB_project_settings_as_saved.json` | 47456 | `8658342561658c1a…` |
| `slicer/settings/plateB_slicer_result.json` | 2847 | `1604a00d8ec4c9c7…` |
| `slicer/toolpath_inspection.json` | 342307 | `7de09a871b485674…` |
| `step/SB-h231-p8-t20-c18-fwd55-r73-rf2-s13_assembly_open_with_pivot_S5.step` | 8064202 | `273450050b087e82…` |
| `step/SB-h231-p8-t20-c18-fwd55-r73-rf2-s13_catal_assembly_frame.step` | 5013083 | `240f4e67be590239…` |
| `step/SB-h231-p8-t20-c18-fwd55-r73-rf2-s13_dil_assembly_frame.step` | 3076216 | `f9aca1fe30937880…` |
| `step/gauge_clip.step` | 32848 | `a7af0a617de17982…` |
| `step/gauge_pin_770.step` | 19832 | `12673bec45cdd68e…` |
| `step/gauge_pin_780.step` | 34863 | `ceb79716cdf96a9b…` |
| `step/gauge_pin_790.step` | 47367 | `4e8aa37e5fe11439…` |
| `step/pivot_S5_nominal_play.step` | 30109 | `667cbfbff03cd71f…` |
| `stl/SB-h231-p8-t20-c18-fwd55-r73-rf2-s13_catal_print_pose.stl` | 345184 | `5f33fdfaca8fa7d5…` |
| `stl/SB-h231-p8-t20-c18-fwd55-r73-rf2-s13_dil_print_pose.stl` | 396684 | `cd4fed027535204c…` |
| `stl/gauge_clip_print_pose.stl` | 32284 | `23a22cac3c51af3a…` |
| `stl/gauge_pin_770_print_pose.stl` | 119584 | `09d6ccb656f2d396…` |
| `stl/gauge_pin_780_print_pose.stl` | 119784 | `4ed0695d9cf0c379…` |
| `stl/gauge_pin_790_print_pose.stl` | 119984 | `51dd3058262168ee…` |

## 8. What is resolved, what is not, and what the package is

Every statement below is conditional on what this record does not have: measured material values, purchased and
measured hardware, a motor and application requirement, a second operating point. The numbers are in the tables
above and in the JSON files beside this text; where a sentence here and a table disagree, the table is right.

### Resolved numerically (within the stated model)

1. **The evidence checks.** A run counts only with the complete, re-evaluated set of checks and with its physical
   case; a mesh series counts only with real, distinct levels of one case and one solver setting (section 1). The
   earlier record read again loses one counted run and no verdict.
2. **The head seat.** The issued spot faces do not hold a 12 mm element: about half its ring is supported and it lands
   on skin left standing around the spot face. The revised seat is a whole flat ring, also with the pin off centre,
   with no cheek thinner than its section and no sharp inside corner at its foot (section 2).
3. **Retention.** With pivot S5 the two bearing elements are washers clamped on a sleeve, which is what the model's
   ring on the pin is. In the reference run the head washer carries about 5 N on its rim, on the ring, and the nut
   washer carries nothing; both stay so over the mesh levels (the force is converged, the pressure is not: below).
4. **Tension in the layer plane at the three holes** is converged over three levels in both series (about 13.9 MPa at
   the tongue hole, 11.0 and 9.0 MPa at the cheek holes, against 40 MPa), and so are the pin's three bearing forces,
   the stop force and the strain energy.
5. **Why the earlier beam-spider runs failed.** The solver's own logs say nonlinear non-convergence in the second
   load step in every case, not a process or resource failure. The same chatter was met again here with the beam-spider
   coupling, with and without the contact stiffness updated at every iteration and with the unsymmetric matrix (four
   runs stopped by hand after 25 to 72 minutes, section 3.6); the same model with the linear coupling passed that load
   step in six increments. This series therefore uses the linear coupling, whose moment error is shown per run and gated at 2 %.
6. **Folding of the exact assembly.** Nominal fold clear to 87.00°, in contact at 87.25°; with play, every one of
   81 poses clear at each sampled angle from 15° to 86°, passable to 87° when part of the in-plane float is given up,
   no binding; the pivot's parts at least 1.8 mm from the folding tongue; access free open and folded (section 5).
7. **Slicing.** Both plates slice, reopen and reproduce their settings; the seat rings, the cove and the skirt print
   without support and without seams on the ring face (section 6).

### Not resolved

- **The tensile assessment is unresolved, and the governing value is not below the limit (corrected 2026-12-05).**
  The largest tension across the layers is at the tongue hole's wall, inside the pin's bearing zone: 8.92, 9.68,
  11.39 MPa at region sizes of about 1.0, 0.77 and 0.53 mm (pin at 1.5 times the local size) and 8.92, 9.64, 11.55 MPa
  with the pin refined alike. With the safety factor against the exploratory 20 MPa that is 0.89, 0.97, 1.14 and 0.89,
  0.96, 1.155. At the cheek-hole wall it is 6.85, 7.06, 8.23 and 6.85, 7.05, 8.07 MPa (0.69 to 0.82). Both peaks sit
  where the tilted pin bears on a hole's rim: a contact at a sharp edge, rising with every level. Three levels cannot
  say whether they level off. **These positive tensile peaks are unconverged: they establish neither a reliable
  failure prediction nor a reliable margin, and no statement that the revision is below the limit follows from
  them.**
  *What the text of 2026-12-04 said, and why it was wrong:* it gave "0.69 on the base mesh, 0.81 to 0.82 at the
  finest level" as the governing utilisation. Those are the cheek-hole values. The aggregation used then
  (`clevis_kit.fe_demands`) reads a fixed list of zones that leaves out the tongue's hole wall and the whole-body
  zones, so the larger tongue-hole tension never reached the governing figure; the text mentioned it and still called
  the smaller number governing. `rotor_fe.demands` now counts every zone of a run's stress record except the two it
  names with a reason (the load-introduction region at the coupled stub end; the pin, steel here, judged by its
  section resultants), the tables above are generated with it, and every older run is read again in
  [TENSILE_COVERAGE_CORRECTION.md](../profile_assembly_20261205/TENSILE_COVERAGE_CORRECTION.md).
- **Head contact pressure.** With the pin refined, the head's largest pressure rises (5.8, 5.6, 8.9 MPa by node) while
  its area shrinks (0.99, 0.65, 0.43 mm²) at a constant force: a washer rim on a flat seat. The pressure is not a
  resolved quantity; the force and the place are.
- **Tongue tilt** moves from 1.69° to 1.64° with steps that grow: not converged by the declared rule.
- **Boundary.** The 28 mm stub gives a governing utilisation of 0.97 against 0.89 at 15 mm on the base mesh (corrected
  2026-12-05: 0.68 against 0.69 by the earlier zone list): an observed difference of two models, not an error bound. A 56 mm stub did not get through its first load step in 41
  minutes (time step at 0.005) and was stopped by hand: no result. The earlier record's 5 % (sharp root, issued seat)
  is not reproduced here and not contradicted either.
- **Where the load acts and the axial play** (base mesh, sections 3.4 and 3.5). With the dead load at the coupled stub
  end instead of the centre of mass the governing utilisation is 0.85 against 0.89 and the tilt 1.34° against 1.69°. At
  the largest axial play (0.35 mm) it is 0.94, and the head washer carries 1.1 N instead of 5.0 N: with more play the
  washers restrain the pin less (figures corrected 2026-12-05; by the earlier zone list 0.65, 0.69 and 0.75). These are single runs on the base mesh, on a quantity that is not mesh-converged.
- **The adverse point is not solved.** Its run converged in the solver and missed the equilibrium gate (moment error
  15.8 N·mm against 7.1), as it did in the earlier record: not counted, no value. It is a scenario, not a requirement or
  a bound, and no speed margin follows from the one point that is solved.
- **The fixture case** (one force at the tab hole) is counted: 0.85 (corrected 2026-12-05; 0.61 by the earlier zone
  list). It is another loading and defines no protocol.
- **Coupling.** The linear coupling's moment error is 2 to 6 N·mm in the counted runs against a gate of 7.1 N·mm:
  inside the gate, close to it. Two runs exceeded it (7.4 and 15.8 N·mm) and are not counted. No beam-spider run of
  this revision exists to cross-check the counted ones.
- **The dead load.** Agreement of the initial resultant is a statement about the undeformed model. The reacted moment
  about the fixed hinge origin differs from the intended one by the load point's travel (section 3.4). A centrifugal
  field that follows the blade and an aerodynamic load that follows its attitude are not modelled.
- **The tail root in this revision.** The earlier record's converged 2 mm root result belongs to the earlier seat and
  head. Here the root region reads 9.7 MPa at every level of the hole series, whose root mesh is the base mesh. The one
  root level of this revision's own (0.25 mm) missed the equilibrium gate by 0.3 N·mm and is not counted: this
  revision has no root study of its own.
- **Identity of the solids.** The joint identity covers the design fields; the cove is a build rule and is not in it.
  The solids are tied to the runs by the SHA-256 of the two STEP files in each run's physical case, and the folding
  record by the hash of the CAD module it was built with. A later change of that rule would keep the joint identity:
  the rule should become a field before another variant is made.
- **Hardware.** Everything about S5 is provisional: no part is purchased or measured; whether a 5.3 × 12 washer can be
  bought is not confirmed (the 10 mm ISO washer seats fully on a 0.9 mm ring); that the nut stays tight is not
  assessed; the solid pin stands for sleeve and screw.
- **Printing.** Four findings touch functional surfaces in the reference slicing: the tongue's stop face and its lower
  tail root are built over support or air, brim runs into the slot mouth, the bore's crown closes over air with seams
  at its corner (section 6). The first two come from the tongue's print pose.
- **Criteria without a declared allowable:** compression across the layers, shear on the layer plane, creep, fatigue,
  temperature. Nothing here assesses them.
- **A static load protocol** is not issued. One fixture solve at one load does not define load steps, readings or a
  rejection criterion, and a contact result is not scaled to lower loads.

### Comparators

The backward design with a Ø6 pin stays above the exploratory limit at its stop wall (1.53 with the safety factor on
its base mesh, 2.3 at the finest level solved, rising: section 4; its figures do not change with the full zone
coverage). The forward revision reads 0.89 on its base mesh and 1.14 to 1.155 at the finest level solved, rising
(corrected 2026-12-05: the earlier text said it was below the limit at every level solved, which the tongue-hole
peak does not support). On the same footing the forward revision's values are lower at every level compared, so the
ranking does not change: forward remains preferable under these assumptions. Both governing values are unconverged
contact or corner peaks, so neither is a margin and the distance between the two designs is not a number either.

### Readiness

**The specimen package is a design draft, not a ready print instruction.** Two things keep it there:

1. the tensile assessment is unresolved: the governing peak has no converged value and is above the exploratory
   limit at the finest level solved (above);
2. in the reference slicing the tongue's stop face and lower tail root are printed over support.

It is complete as an inspectable draft: one revision of STEP, STL and saved slicer projects with hashes, drawings,
a Turkish start-here guide, an operator note and a measurement protocol (section 7). What it can be used for as it
is: the dimensional, seating, axial-play and folding measurements of the protocol, which do not depend on either
point; stop-seating observations are to be read knowing the stop face's condition. What it is not for: any load test.

What would move it on, in this order: (a) a print pose or a support rule for the tongue that puts the working stop
flank and the lower root on clean layers, sliced and inspected again; (b) a relief at the hole rims (a small chamfer
or radius where the pin bears on the cheeks' inner faces) and one more mesh level, to see whether the edge peak levels
off; (c) the owner's hardware, measured.

### The next physical measurement

The unchanged CT4 reprint stays what it was: a process control, independent of this revision, and it does not validate
this geometry. For this specimen the first measurement, once the owner decides to print the draft, is section 1 and 2
of the protocol on plate A: hole sizes in two directions, knuckle thickness on the seat ring, and whether a 0.05 mm
feeler enters under either washer at four points with the pin pushed home. That tests the one thing this record
changed in the solid. No rotor spin test is proposed from these calculations.
