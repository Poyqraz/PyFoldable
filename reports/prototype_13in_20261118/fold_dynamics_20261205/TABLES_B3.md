# Tables of revision B3

Written by `tools/tables.py` from the JSON files of this record. **Calculated and drawn values; nothing printed, measured or run on a motor.** Assumed inputs are named where they enter.

## Fold end

| Design | Last clear [°] | First contact [°] | Where | Radius from the pin / wall radius |
|---|---|---|---|---|
| A1 | 86.697 | 86.697 | cheek layer, -w | 1.000 to 1.008 |
| B3 | 86.696 | 86.696 | cheek layer, -w | 1.000 to 1.008 |
| B4 | 87.047 | 87.047 | through the knuckle (tongue and cheek layers) | 1.000 to 1.011 |

Required clearance 0.5 mm along the path (stated requirement: about 0.2 mm of print deviation on each of the two parts plus 0.1 mm; nothing measured). The clearance along the contact point's path by angle, and the fold angle that leaves the required clearance, are in the owner-private record (they give the joint's wall radius in millimetres). Limits: rigid nominal solids; no play, no print deviation; the feature is named from the common solid's place, not from a face identity.

Common volume by fold angle (bisection; noise floor 1e-06 mm³): 86.0000° 0.00e+00, 86.5000° 0.00e+00, 86.6250° 0.00e+00, 86.6875° 0.00e+00, 86.6953° 0.00e+00, 86.6958° 0.00e+00, 86.6959° 0.00e+00, 86.6960° 0.00e+00, 86.6960° 1.59e-06, 86.6963° 1.67e-06, 86.6973° 2.04e-06, 86.6992° 2.93e-06, 86.7031° 5.29e-06, 86.7188° 2.42e-05, 86.7500° 1.19e-04, 87.0000° 5.21e-03 mm³.

## Packed envelope by fold angle (both outer blades folded alike)

Both outer blades folded by the same angle; extreme points on a tessellation (0.05 mm); placeholder hub.

| Fold [°] | Length as at 87° | Radius about the rotor axis as at 87° | Plan area smaller than at 87° | Length against 87° [%] | Width against 87° [%] | Height against 87° [%] | Plan area against 87° [%] | Beyond first contact |
|---|---|---|---|---|---|---|---|---|
| 0 | no | no | yes | private | private | private | private | no |
| 60 | no | no | no | private | private | private | private | no |
| 80 | yes | no | no | private | private | private | private | no |
| 87 | yes | yes | no | +0.00 | +0.00 | +0.00 | +0.00 | yes |
| 97 | yes | yes | no | +0.00 | +0.18 | +2.37 | +0.00 | yes |
| 107 | yes | yes | no | +0.00 | -2.00 | +3.27 | +0.00 | yes |
| 120 | yes | yes | yes | private | private | private | private | yes |
| 140 | no | no | yes | private | private | private | private | yes |

Sizes in millimetres are withheld: extents of the open and packed rotor, and ratios from which they follow, give the source blade's chord at the joint back (packed length = twice hinge radius plus wall radius; the wall radius is a published fraction of the chord). "private": envelope_B3_private.json in the owner's private engineering package (not committed).

## Fold cycle

Model `pyfoldable.dynamics.skew_hinge_cycle/1`; simulation cases on prescribed speed histories with assumed friction ranges; conditional results, not operating instructions. Limits: prescribed speed histories (a real motor may not deliver the shaft torque they demand; no motor model); assumed friction ranges and contact states; no measured friction; rigid bodies: no flexibility, no clearance motion, stop and spring as pure couples; impact with a declared restitution (0, capture, unless a run states its own); impact stress unresolved; aerodynamic hinge moment only as the reference candidate's forward-flight value with declared folded bounds; still air and windmilling are without data; the aerodynamic force is not in the pin reaction (friction capacity); mass properties from the drawn solid at the declared density; nothing weighed.

Outer blade: 10.05 g, 19420 g·mm² about the hinge axis, model fold end 86.70° (first contact of the nominal solids (fold_limit, bisection)). Reference speed 1751 rpm. Aerodynamic input: reference candidate's stored resultant on the outer blade in forward flight at 8 m/s and 7.41 N rotor thrust, at its own speed; not recomputed for this skin (-2.57 N·mm on the fold angle, deployed; folded values bounded by zero, cosine_fade, held; without data: still air, windmilling, any folded angle (bounded, not known)).

### Torques on the fold angle at the reference speed [N·mm] (negative opens, positive folds)

| Term | θ = 0.0° | θ = 29.9° | θ = 59.8° | θ = 86.7° |
|---|---|---|---|---|
| centrifugal, this hinge axis | -264.5 | -1321.2 | -2021.9 | -2187.6 |
| centrifugal, pin taken parallel to the shaft | -296.3 | -1337.4 | -2022.6 | -2181.4 |
| angular acceleration, rundown in 0.3 s (611 rad/s²) | 50.39 | 42.58 | 26.54 | 8.56 |
| angular acceleration, rundown in 1 s (183 rad/s²) | 15.12 | 12.78 | 7.96 | 2.57 |
| angular acceleration, rundown in 3 s (61 rad/s²) | 5.04 | 4.26 | 2.65 | 0.86 |
| angular acceleration, rundown in 10 s (18 rad/s²) | 1.51 | 1.28 | 0.80 | 0.26 |
| gravity, shaft vertical | -0.54 | -0.52 | -0.37 | -0.14 |
| gravity, shaft horizontal min over phase | -2.70 | -2.70 | -2.73 | -2.76 |
| gravity, shaft horizontal max over phase | 2.70 | 2.70 | 2.73 | 2.76 |
| static friction capacity, low centred | 76.6 | 74.2 | 70.3 | 66.4 |
| static friction capacity, low bore edges | 129.5 | 109.5 | 89.6 | 76.0 |
| static friction capacity, low faces | 114.7 | 99.2 | 83.4 | 72.4 |
| static friction capacity, mid centred | 153.3 | 148.3 | 140.7 | 132.9 |
| static friction capacity, mid bore edges | 259.1 | 219.0 | 179.2 | 152.1 |
| static friction capacity, mid faces | 229.4 | 198.4 | 166.9 | 144.9 |
| static friction capacity, high centred | 229.9 | 222.5 | 211.0 | 199.3 |
| static friction capacity, high bore edges | 388.6 | 328.6 | 268.8 | 228.1 |
| static friction capacity, high faces | 344.1 | 297.6 | 250.3 | 217.3 |

The planar formula (pin parallel to the shaft) differs from this hinge axis by 12.0 % of the centrifugal torque at the deployed stop and 1.7 % of the angular-acceleration torque.

At the steady reference speed the opening load is above the static friction capacity at every angle in 7 of 9 friction and contact states; smallest ratio 0.68 (high bore edges, at θ = 0°).

Friction levels (assumed, static / kinetic): low 0.2 / 0.15, mid 0.4 / 0.275, high 0.6 / 0.4. Contact states: *centred*: pin force on the bore at the sleeve radius, axial force on the cheek's face land; the couple across the pin is not counted (lower bound); *bore edges*: radial clearance taken up by tilt: the couple across the pin as two bore-edge forces one knuckle thickness apart; *faces*: the couple across the pin carried by face contact on the cheek's face land: two face forces 2·r_face apart.

### Prescribed speed histories, nine friction and contact states each, no return spring

| History | Deployed and seated | Largest impact energy at a stop [mJ] | Left the open stop on rundown | at [rpm] | Folded at the end | Peak shaft torque demanded by one blade [N·m] |
|---|---|---|---|---|---|---|
| linear rise 0.3 s, hold 0.5 s, linear fall 0.3 s | 9 / 9 | 84.2 | 9 / 9 | 533 to 672 | 8 / 9 | 0.462 |
| linear rise 1 s, hold 0.5 s, linear fall 1 s | 9 / 9 | 25.5 | 9 / 9 | 301 to 364 | 8 / 9 | 0.138 |
| linear rise 3 s, hold 0.5 s, linear fall 3 s | 9 / 9 | 10.8 | 9 / 9 | 99 to 201 | 7 / 9 | 0.045 |
| linear rise 10 s, hold 0.5 s, linear fall 10 s | 9 / 9 | 4.1 | 5 / 9 | 13 to 88 | 1 / 9 | 0.013 |
| linear rise 0.3 s, hold 0.5 s, linear fall 10 s | 9 / 9 | 84.2 | 5 / 9 | 13 to 88 | 1 / 9 | 0.419 |
| linear rise 10 s, hold 0.5 s, linear fall 0.3 s | 9 / 9 | 14.2 | 9 / 9 | 533 to 672 | 8 / 9 | 0.462 |

Speed at the first arrival on the open stop over these runs: 48 to 329 rpm.

### Other cases (mid friction, centred contact unless named)

| Group | Case | History | Start angle [°] | Varied | Deployed and seated | Largest fold after leaving the open stop [°] | Final state | Final angle [°] | Peak shaft torque [N·m] |
|---|---|---|---|---|---|---|---|---|---|
| orientation | rise0.3_fall0.3_horizontal | linear rise 0.3 s, hold 0.5 s, linear fall 0.3 s | 86.696 | orientation shaft_horizontal | yes | 86.7 | seated open | 0.0 | 0.461 |
| orientation | rise1_fall1_horizontal | linear rise 1 s, hold 0.5 s, linear fall 1 s | 86.696 | orientation shaft_horizontal | yes | 86.7 | seated folded | 86.7 | 0.159 |
| orientation | rise3_fall3_horizontal | linear rise 3 s, hold 0.5 s, linear fall 3 s | 86.696 | orientation shaft_horizontal | yes | 80.6 | free | 42.0 | 0.081 |
| orientation | rise10_fall10_horizontal | linear rise 10 s, hold 0.5 s, linear fall 10 s | 86.696 | orientation shaft_horizontal | yes | 51.4 | seated open | 0.0 | 0.048 |
| orientation | rise0.3_fall10_horizontal | linear rise 0.3 s, hold 0.5 s, linear fall 10 s | 86.696 | orientation shaft_horizontal | yes | 86.7 | seated folded | 86.7 | 0.445 |
| orientation | rise10_fall0.3_horizontal | linear rise 10 s, hold 0.5 s, linear fall 0.3 s | 86.696 | orientation shaft_horizontal | yes | 86.7 | seated folded | 86.7 | 0.480 |
| orientation | rise1_fall1_horizontal_low | linear rise 1 s, hold 0.5 s, linear fall 1 s | 86.696 | orientation shaft_horizontal, level low | yes | 86.7 | seated folded | 86.7 | 0.163 |
| orientation | rise1_fall1_horizontal_high | linear rise 1 s, hold 0.5 s, linear fall 1 s | 86.696 | orientation shaft_horizontal, level high | yes | 86.7 | seated folded | 86.7 | 0.157 |
| orientation | rise0.3_fall10_horizontal_low | linear rise 0.3 s, hold 0.5 s, linear fall 10 s | 86.696 | orientation shaft_horizontal, level low | yes | 86.7 | seated folded | 86.7 | 0.445 |
| orientation | rise0.3_fall10_horizontal_high | linear rise 0.3 s, hold 0.5 s, linear fall 10 s | 86.696 | orientation shaft_horizontal, level high | yes | 86.7 | seated folded | 86.7 | 0.445 |
| forward flight aero | rise1_fall1_aero_zero | linear rise 1 s, hold 0.5 s, linear fall 1 s | 86.696 | aero zero | yes | 86.7 | seated folded | 86.7 | 0.134 |
| forward flight aero | rise1_fall1_aero_cosine_fade | linear rise 1 s, hold 0.5 s, linear fall 1 s | 86.696 | aero cosine_fade | yes | 86.7 | seated folded | 86.7 | 0.135 |
| forward flight aero | rise1_fall1_aero_held | linear rise 1 s, hold 0.5 s, linear fall 1 s | 86.696 | aero held | yes | 86.7 | seated folded | 86.7 | 0.135 |
| forward flight aero | rise0.3_fall10_aero_zero | linear rise 0.3 s, hold 0.5 s, linear fall 10 s | 86.696 | aero zero | yes | 86.7 | seated folded | 86.7 | 0.419 |
| forward flight aero | rise0.3_fall10_aero_cosine_fade | linear rise 0.3 s, hold 0.5 s, linear fall 10 s | 86.696 | aero cosine_fade | yes | 86.7 | seated folded | 86.7 | 0.419 |
| forward flight aero | rise0.3_fall10_aero_held | linear rise 0.3 s, hold 0.5 s, linear fall 10 s | 86.696 | aero held | yes | 86.7 | seated folded | 86.7 | 0.419 |
| restitution | rise1_fall1_e0.3 | linear rise 1 s, hold 0.5 s, linear fall 1 s | 86.696 | restitution 0.3 | yes | 86.7 | seated open | 0.0 | 0.135 |
| restitution | rise1_fall1_e0.6 | linear rise 1 s, hold 0.5 s, linear fall 1 s | 86.696 | restitution 0.6 | yes | 86.7 | seated open | 0.0 | 0.135 |
| restitution | rise0.3_fall10_e0.3 | linear rise 0.3 s, hold 0.5 s, linear fall 10 s | 86.696 | restitution 0.3 | yes | 86.7 | seated open | 0.0 | 0.419 |
| restitution | rise0.3_fall10_e0.6 | linear rise 0.3 s, hold 0.5 s, linear fall 10 s | 86.696 | restitution 0.6 | yes | 86.7 | seated open | 0.0 | 0.419 |
| initial angle | spinup0.3_from45 | linear rise 0.3 s, hold 0.5 s, linear fall 1 s | 45 | — | yes | 86.7 | seated folded | 86.7 | 0.419 |
| initial angle | spinup1_from45 | linear rise 1 s, hold 0.5 s, linear fall 1 s | 45 | — | yes | 86.7 | seated folded | 86.7 | 0.135 |
| initial angle | spinup0.3_from10 | linear rise 0.3 s, hold 0.5 s, linear fall 1 s | 10 | — | yes | 86.7 | seated folded | 86.7 | 0.419 |
| initial angle | spinup1_from10 | linear rise 1 s, hold 0.5 s, linear fall 1 s | 10 | — | yes | 86.7 | seated folded | 86.7 | 0.135 |
| constant speed | hold_from45 | constant reference speed | 45 | — | yes | — | seated open | 0.0 | 4.916 |
| constant speed | hold_from10 | constant reference speed | 10 | — | yes | — | seated open | 0.0 | 2.220 |
| constant speed | hold_seated | constant reference speed | 0 | — | yes | — | seated open | 0.0 | 0.000 |
| abrupt reduction | to30pct_low | abrupt commanded reduction as a linear ramp of 0.05 s | 0 | level low | yes | 35.7 | seated open | 0.0 | 1.805 |
| abrupt reduction | to_rest_low | abrupt commanded reduction as a linear ramp of 0.05 s | 0 | level low | yes | 86.7 | seated open | 0.0 | 2.777 |
| abrupt reduction | to30pct_mid | abrupt commanded reduction as a linear ramp of 0.05 s | 0 | level mid | yes | 36.0 | seated open | 0.0 | 1.817 |
| abrupt reduction | to_rest_mid | abrupt commanded reduction as a linear ramp of 0.05 s | 0 | level mid | yes | 86.7 | seated folded | 86.7 | 2.707 |
| abrupt reduction | to30pct_high | abrupt commanded reduction as a linear ramp of 0.05 s | 0 | level high | yes | 37.3 | seated open | 0.0 | 1.831 |
| abrupt reduction | to_rest_high | abrupt commanded reduction as a linear ramp of 0.05 s | 0 | level high | yes | 86.7 | seated folded | 86.7 | 2.669 |
| stop restart | stop_restart_low | rise 1 s, hold 0.5 s, fall 1 s, pause 1 s, restart 1 s | 86.696 | level low | yes | 86.7 | seated open | 0.0 | 0.138 |
| stop restart | stop_restart_mid | rise 1 s, hold 0.5 s, fall 1 s, pause 1 s, restart 1 s | 86.696 | level mid | yes | 86.7 | seated open | 0.0 | 0.135 |
| stop restart | stop_restart_high | rise 1 s, hold 0.5 s, fall 1 s, pause 1 s, restart 1 s | 86.696 | level high | yes | 86.7 | seated open | 0.0 | 0.133 |
| reverse rotation | rise1_fall1_reverse | linear rise 1 s, hold 0.5 s, linear fall 1 s | 86.696 | — | yes | — | seated open | 0.0 | 0.246 |

### Return spring toward folded

Static window (see spring_window): opens on the whole path at the reference speed and closes on the whole path at the low speed, both shaft orientations and every rotor phase; inertia ignored; the runs below are the check.

| Friction | Contact | Torque needed at the folded stop to close at rest [N·mm] | Largest torque at the folded stop that still opens at the reference speed [N·mm] | Window |
|---|---|---|---|---|
| low | centred | 2.84 | 180.6 | yes |
| low | bore edges | 2.89 | 127.1 | yes |
| low | faces | 2.88 | 142.1 | yes |
| mid | centred | 2.93 | 103.8 | yes |
| mid | bore edges | 3.02 | -3.1 | **no** |
| mid | faces | 2.99 | 26.9 | yes |
| high | centred | 3.02 | 27.1 | yes |
| high | bore edges | 3.15 | -133.4 | **no** |
| high | faces | 3.11 | -88.4 | **no** |

Example run (not a selected part): 3 mN·m/rad, 9.00 N·mm at the folded stop, 13.54 N·mm deployed; geometric middle of the common window for 3 mN·m/rad closing at rest: an example to run, not a selected part. States without a window: mid bore edges, high bore edges, high faces.

| History with the example spring (both shaft orientations) | Deployed and seated | Left the open stop at [rpm] | Folded at the end | Largest impact energy [mJ] |
|---|---|---|---|---|
| rise1_fall1 | 18 / 18 | 394 to 504 | 18 / 18 | 27.0 |
| rise0.3_fall10 | 18 / 18 | 284 to 384 | 18 / 18 | 89.8 |
| rise10_fall0.3 | 18 / 18 | 570 to 775 | 18 / 18 | 16.8 |

### Two blades with unequal friction (independent runs on one history)

| History | Shaft | Spring | Largest angle difference [°] | Final angles [°] | Largest static unbalance [g·mm] | Largest unbalance force [N] |
|---|---|---|---|---|---|---|
| rise1_fall1 | shaft vertical | no spring | 86.7 | 0 / 86.696 | 381 | 0.022 |
| rise1_fall1 | shaft vertical | chosen spring | 14.4 | 86.696 / 86.696 | 70 | 0.048 |
| rise1_fall1 | shaft horizontal | no spring | 86.7 | 86.696 / 0 | 381 | 0.070 |
| rise1_fall1 | shaft horizontal | chosen spring | 45.6 | 86.696 / 86.696 | 214 | 0.126 |
| rise0.3_fall10 | shaft vertical | no spring | 86.7 | 0 / 0 | 381 | 0.120 |
| rise0.3_fall10 | shaft vertical | chosen spring | 24.6 | 86.696 / 86.696 | 118 | 0.163 |
| rise0.3_fall10 | shaft horizontal | no spring | 86.7 | 86.696 / 0 | 381 | 0.197 |
| rise0.3_fall10 | shaft horizontal | chosen spring | 44.3 | 86.696 / 86.696 | 211 | 0.232 |

Blade A: friction low, contact centred; blade B: friction high, contact bore edges. Two independent runs on the same prescribed history; hub motion and the drive do not couple the blades.

### Checks

Runs resolved 147, unresolved 0 (a run is unresolved when the integration fails; 1 resolved run ends with the blade still free, neither seated nor stuck: `rise3_fall3_horizontal`). Largest relative energy-work residual 1.7e-10 (5.2e-09 J). Tolerance halved on 3 runs: `friction_matrix__rise1_fall1_mid_centred` same event sequence yes, event times within 3.1e-10 s, passed; `friction_matrix__rise0.3_fall10_high_bore_edges` same event sequence yes, event times within 3.5e-17 s, passed; `return_spring__rise1_fall1_mid_centred_shaft_horizontal` same event sequence yes, event times within 2.2e-10 s, passed.

Against the design record's own static values (another code path): outer mass 10.050 / 10.051 g, seating torque with the reference aerodynamic moment 267.1 / 267.1 N·mm, pin force across the pin 87.34 / 87.75 N. This model at the record's load point against the design record's own static values (a different code path); the record's seating moment, pin forces and couple include the reference aerodynamic resultant and a stop force with a lever, this model's values here are centrifugal only with the stop as a pure couple.

## Pivot S5C

| Part | Sizes [mm] | Read on | Note |
|---|---|---|---|
| sleeve | outer diameter 8.0, bore 5.6, material steel, zinc plated, catalogue lengths [5.5, 6.0, 7.0], shim DIN 988 5 x 10 rings (0.1 to 0.5 mm) between a sleeve end and its washer lengthen the stack in steps | https://artcomponents.com/media/static/pdf/Metall-Distanzhuelsen(DH10-13).pdf (spacer sleeves TL 30 R for M5: 5.6 x 8.0, lengths in 0.1 mm steps on request; length and outside diameter to ISO 2768-m) | the sleeve is the pin; its length is chosen to the measured knuckle thickness plus the play, with shim rings if needed |
| washer | outer diameter 12.0, bore 5.3, bore max 5.48, thickness 1.0 | https://fixation.emile-maurin.fr/custom/docs/modele/70501_f1/rondelle-plate-moyenne-m-nfe-25513-acier-100hv-zn-pdf-57-ko-70501-lmod1.pdf (NF E 25-513 medium series M, M5: 5.3 x 12 x 1.0, steel 100 HV zinc plated; the sheet gives no tolerances) | the bore's upper limit is the ISO 7089 M5 washer's (5.48), taken as a bound: this sheet prints none |
| screw | thread M5, pitch 0.8, head diameter 9.5, head diameter min 9.14, head height 2.75, socket 3.0, lengths [12, 14, 16] | https://cdn.standards.iteh.ai/samples/78699/a175805085534f98983d6c8aa583a5b0/ISO-7380-1-2022.pdf (ISO 7380-1:2022, Table 1: head 9.50/9.14, height 2.75/2.50, socket 3; fully threaded at these lengths) | the thread's smallest major diameter (6g, 4.826) is from memory of ISO 965, not read on a source |
| nut | thread M5, across flats 8.0, height 2.7, height min 2.45 | https://www.fasten.it/norms/norm/din_en_iso_4035 (ISO 4035 thin nut M5: across flats 8/7.78, height 2.7/2.45) | with thread lock; a prevailing-torque nut (ISO 10511, height 5.0) needs a 14 mm screw |

The washers are clamped on the sleeve's ends by the screw (metal on metal: head, washer, sleeve, washer, nut); the printed faces are not clamped while the sleeve is longer than the knuckle; what is left open is that the nut stays tight.

| Clearance on the radius [mm] | Nominal | Largest |
|---|---|---|
| sleeve in the Ø8.2 hole | 0.100 | 0.100 |
| screw in the sleeve | 0.300 | 0.387 |
| washer on the screw | 0.150 | 0.327 |
| washer centre from the hole centre (sum) | 0.550 | 0.814 |
| flat seat ring left outside the washer's rim (seat radius 7) | 0.450 | 0.186 |

"Largest": the screw at its smallest major diameter and the washer's bore at its upper limit; the sleeve and the printed hole at nominal. The washer's hole can reach past the sleeve's bore by 0.30 mm (nominal) and 0.65 mm (largest) on one side: of the sleeve's 1.20 mm end ring 0.90 and 0.55 mm bear on the washer there. Not included: the printed hole's and the sleeve bore's own tolerances; the sleeve's outer diameter and length tolerance (ISO 2768-m by its source); out-of-roundness of a horizontally printed hole.

## Hub and inner-blade root

Collared round root shank on each inner blade, clamped in a hub split on the plane through both shank axes. Hub and both inner blades in one piece would be 462 mm long; the declared bed is 256 mm.

Shank Ø16 from radius 8 to 28 mm, spar to radius 50 mm; collar Ø22 × 5 with a 1.5 mm flat (shoulder 159 mm²); hub Ø66 × 24, split on the plane through the two shank axes, socket clearance 0.15 mm on the radius, clamp 4 × M4 on Ø54. Motor interface: PARAMETERS, not a design: the motor's shaft and bolt pattern are not known; no shaft fit is qualified.

| Part | Mass [g] |
|---|---|
| inner blade with root | 66.8 |
| inner blade before | 59.2 |
| hub lower | 41.4 |
| hub upper | 41.7 |
| placeholder hub before | 83.6 |

Overlap volumes [mm³]: root shank and blade 1 against the hub 0; blade 2 against the hub 0; the two root shanks against each other 0.

Screw paths (a cylinder of each hole's diameter through the hub's height against both blade roots (0: a screw passes clear of them)): motor 70 deg 0.0, 160 deg 0.0, 250 deg 0.0, 340 deg 0.0; clamp 60 deg 0.0, 150 deg 0.0, 240 deg 0.0, 330 deg 0.0 mm³. The clamp holes pass clear of the roots; the motor holes pass clear of the roots.

| Speed | rpm | Centrifugal force of one blade [N] | Collar shoulder bearing [MPa] | Shank tension + bending [MPa] | Utilisation, in plane | Utilisation, across layers |
|---|---|---|---|---|---|---|
| candidate's own speed | 1751 | 414 | 2.6 | 3.8 | 0.19 | 0.38 |
| parent reference speed | 1802 | 439 | 2.8 | 3.9 | 0.20 | 0.39 |
| allowance speed (knuckle span without thrust, Cd 1) | 2097 | 594 | 3.7 | 6.1 | 0.31 | 0.61 |

Hand calculations on nominal sections with the screening allowables and safety factor; no contact solution of the socket, no fatigue, no print defects.

## Contact solutions (short joint under the rotor load case of its own design)

### `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-env36-s14-fl8`

Joint `97581ea68d7a`, specimen `552b1e4e3037`; safety factor 2, exploratory allowables 40 MPa in plane and 20 MPa across the layers.

| Run | Counted (solver converged and every load check passed) | Largest utilisation with the safety factor | Governing | Stress [MPa] | Why not counted |
|---|---|---|---|---|---|
| rotor | **no** | 0.974 (not evidence) | across layer tension at tongue hole | 9.74 | applied vs reacted: My about the origin; applied vs reacted: My about the second point |
| rotor_contact_600 | **no** | 1.122 (not evidence) | across layer tension at tongue hole | 11.22 | applied vs reacted: My about the origin; applied vs reacted: My about the second point |

Mesh studies: 0 quantities, verdicts: —. A value below an allowable is not convergence. Not assessed: compression across the layers and shear on the layer plane (no declared allowable); creep, fatigue, temperature; measured material values; the clip's seat in its groove; the couple of the retained stub's own body load along the stub.

### `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-env36-s14-fl8-hr25`

Joint `1d3f0ef5ad17`, specimen `2e43632c1827`; safety factor 2, exploratory allowables 40 MPa in plane and 20 MPa across the layers.

| Run | Counted (solver converged and every load check passed) | Largest utilisation with the safety factor | Governing | Stress [MPa] | Why not counted |
|---|---|---|---|---|---|
| rotor | **no** | 0.759 (not evidence) | across layer tension at tongue hole | 7.59 | applied vs reacted: My about the origin; applied vs reacted: My about the second point |
| rotor_contact_600 | **no** | 0.757 (not evidence) | across layer tension at tongue hole | 7.57 | applied vs reacted: My about the origin; applied vs reacted: My about the second point |

Mesh studies: 0 quantities, verdicts: —. A value below an allowable is not convergence. Not assessed: compression across the layers and shear on the layer plane (no declared allowable); creep, fatigue, temperature; measured material values; the clip's seat in its groove; the couple of the retained stub's own body load along the stub.

### `SB-h231-p8-t20-c18-fwd55-r73-rf2-s13-q36`

Joint `cbc37af2a650`, specimen `6fad3dcae61f`; safety factor 2, exploratory allowables 40 MPa in plane and 20 MPa across the layers.

| Run | Counted (solver converged and every load check passed) | Largest utilisation with the safety factor | Governing | Stress [MPa] | Why not counted |
|---|---|---|---|---|---|
| rotor | yes | 0.902 | across layer tension at tongue hole | 9.02 |  |
| rotor_contact_600 | yes | 1.052 | across layer tension at tongue hole | 10.52 |  |
| rotor_contact_400 | **no** | 1.197 (not evidence) | across layer tension at tongue hole | 11.97 | applied vs reacted: My about the origin; applied vs reacted: My about the second point |

Mesh studies: 46 quantities, verdicts: insufficient levels. A value below an allowable is not convergence. Not assessed: compression across the layers and shear on the layer plane (no declared allowable); creep, fatigue, temperature; measured material values; the clip's seat in its groove; the couple of the retained stub's own body load along the stub.
