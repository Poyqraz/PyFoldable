# Opening, seating, release and closing as one cycle

**Simulation cases on prescribed speed histories with assumed friction. Nothing here was measured, no motor was run,
and `physical_qualification` is false.** Every number is in [`TABLES_B3.md`](TABLES_B3.md) (written from
`cycle_B3.json`); this note says what the model is, what it assumes and what follows.

## 1. Model

`pyfoldable.dynamics.skew_hinge_cycle` (model id `pyfoldable.dynamics.skew_hinge_cycle/1`) is a new module with its own
contract. The older `fold_cycle` (pin parallel to the shaft, regularised friction, compliant stops) and
`mechanism_transient` keep their meaning; archived results made with them are not reinterpreted.

**Frames and signs.** Rotor frame: origin on the shaft axis, z along the shaft, turning with the prescribed shaft speed
Ω(t). The inner blade and the hub move with the shaft. One outer blade is a rigid body (mass m, centre of mass c,
inertia tensor about it) that turns by the fold angle θ about the hinge axis a through the hinge point P. θ = 0 is
deployed on the open stop, θ > 0 is folded, θ ≤ θ_max. Every torque is the generalised load on θ: **positive folds,
negative opens**. The hinge axis is the blade normal at the hinge station, so it is tilted against the shaft (pitch);
the tilt, the hinge point and the mass properties are source-derived and stay private.

**Equation of motion** (Lagrange with prescribed Ω, d = c − P):

    T      = ½ J_n θ'² + Ω θ' h(θ) + ½ Ω² J_z(θ)
    J_n θ'' = ½ Ω² dJ_z/dθ  −  Ω' h(θ)  +  Q

- `½ Ω² dJ_z/dθ` is the centrifugal torque. J_z is the outer blade's inertia about the shaft axis.
- `−Ω' h(θ)` is the angular-acceleration (Euler) torque: it opens during spin-up and folds during rundown.
- The Coriolis force has no moment about the hinge axis and does not appear.
- Q holds gravity (a vector fixed in the non-rotating frame, so it alternates with the rotor phase when the shaft is
  horizontal), the aerodynamic hinge moment, friction, the return spring and the stop reactions.

For a pin parallel to the shaft these terms reduce to the planar expressions. The record's tool compares the two on
this hinge: the planar form overstates the seating torque at the open stop by 12.0 % and misses 1.7 % of the Euler
torque there.

**Friction.** Coulomb with a real static state, not a smoothed curve. The capacity is
μ · (radial pin force · pin radius + |axial force| · face radius + couple factor · |couple across the pin|), with the
pin reaction of the rigid body at the current Ω, Ω', θ. A blade at rest stays at rest until the other loads pass the
static capacity (breakaway), then slides with the kinetic coefficient. Three contact states bound how the couple
across the pin is carried: *centred* (not counted: lower bound), *bore edges* (two edge forces one knuckle thickness
apart), *faces* (two face forces at the face radius).

**Stops.** Rigid and unilateral at 0 and θ_max. A blade arriving on a stop is captured (restitution 0) unless a run
states another value. A seated blade leaves when the load passes the breakaway capacity. Contact compliance is not
invented, so **impact stress is unresolved**; the kinetic energy at impact is reported instead.

**States.** `free`, `stuck`, `seated_open`, `seated_folded`. Each run reports the torques separately along the
trajectory, the pin force and couple, the shaft torque the blade demands of the drive, and an energy-work residual.

## 2. Inputs and what they are

| Input | Value | Status |
|---|---|---|
| Outer blade mass, inertia about the hinge | 10.05 g, 19 420 g·mm² | from the drawn B3 solid at 1.24 g/cm³; nothing weighed |
| Reference speed | 1751 rpm | the candidate's own load point of the design record, not a permitted speed |
| Fold end in the model | 86.70° | the bisected first contact of the nominal solids (README §4). The joint has no designed fold-end stop: the contact is the end. A fold end that leaves the required clearance would lie a little earlier |
| Friction, static / kinetic | 0.2 / 0.15, 0.4 / 0.275, 0.6 / 0.4 | **assumed ranges**; the CT4 hand observation calibrates nothing |
| Pin and face radii | sleeve radius 4.0 mm; face friction at 6.3 mm, the mean radius of the Ø16.2 face land | from the S5C pivot and the land; A1, without lands, is run with an annulus of the washer's size (5.1 mm) for want of a defined face radius |
| Aerodynamic hinge moment, deployed | −2.57 N·mm at the reference speed, scaled with Ω² | the reference candidate's stored forward-flight resultant; not recomputed for this skin |
| Aerodynamic hinge moment, folded | bounded by three declared laws (zero, cosine fade, held) | **unknown**; still air and windmilling are without data |
| Speed histories | linear rise, 0.5 s hold, linear fall; 0.3, 1, 3 and 10 s ramps | **prescribed**; not a motor response |
| Gravity | shaft vertical and shaft horizontal | both run |

The aerodynamic term is 1 % of the centrifugal seating torque at the reference speed, and the three folded laws give
the same outcome in the cases run. That is a statement about this input, not about the real folded blade in a slip
stream. The aerodynamic *force* is not in the pin reaction, so it does not change the friction capacity here.

## 3. What the model predicts under these assumptions

**Opening and seating.** All 54 runs of the friction matrix (six histories × three friction levels × three contact
states, started folded) deploy and seat. The blade first reaches the open stop between 48 and 329 rpm. The kinetic
energy at that impact falls with the ramp: about 84 mJ for a 0.3 s rise, 26 mJ for 1 s, 11 mJ for 3 s and 4 mJ for
10 s. Whether the stop tail takes 84 mJ is not answered here.

Statically, at the steady reference speed the opening load exceeds the breakaway capacity over the whole path in seven
of the nine states. In the two with high friction and the couple carried by edge or face contact the capacity at the
open stop is larger than the seating torque (ratio 0.68 at worst): a blade brought to rest just short of the stop in
that state would stay there. In the runs it does not come to rest there, because it arrives with speed.

**Holding.** Nothing releases a seated blade at steady speed in any state. A reduction to 30 % of the speed in 0.05 s
swings the blade to about 36° and it returns to the stop; that ramp demands 1.8 N·m of shaft torque from one blade's
inertia alone and is a numerical comparison, not something a motor and controller would do.

**Release and closing without a spring.** Only the Euler torque folds this blade. The centrifugal torque always
opens. Gravity does not fold it at rest: with the shaft vertical its torque on the fold angle is 0.5 N·mm in the
opening direction, and with the shaft horizontal it is ±2.7 N·mm by rotor phase, which closes at some angles and
phases and not at others. So closing depends on how fast the rotor is slowed:

| Rundown | Leaves the open stop | at | Ends folded |
|---|---|---|---|
| 0.3 s | 9 of 9 states | 533 to 672 rpm | 8 of 9 |
| 1 s | 9 of 9 | 301 to 364 rpm | 8 of 9 |
| 3 s | 9 of 9 | 99 to 201 rpm | 7 of 9 |
| 10 s | 5 of 9 | 13 to 88 rpm | 1 of 9 |

Every one of these closings relies on the blade being captured at the fold end. With a restitution of 0.3 or 0.6 the
same histories end deployed: the blade bounces off the fold end while the rotor still turns and the centrifugal torque
takes it back. With the shaft horizontal the 3 s history ends with the blade still free at 42° when the run stops
(the one resolved run that ends neither seated nor stuck). **The model does not predict
reliable self-closing for this hinge without a return torque.**

**Two blades.** Run with low friction on one blade and high edge-loaded friction on the other, the pair ends in
different states in three of the four spring-less cases (one folded, one deployed). The static unbalance of one blade
folded against one deployed is 381 g·mm; at the low speeds where it occurs the force is below 0.2 N. The two blades do
not interact in the model: hub motion and the drive are not coupled.

**Stop and restart, reverse rotation.** After rundown, a 1 s pause and a restart the blade is deployed and seated
again in all three friction levels. With the rotation reversed the blade deploys, and the rundown presses it onto the
open stop instead of folding it: it stays open.

## 4. A return spring toward folded

A torsion spring that folds the blade at rest must still let it open and seat at speed. The static window for the
torque at the folded stop, per friction and contact state (stiffness 3 mN·m/rad, closing at rest, both shaft
orientations, every rotor phase):

- the lower limit is about 2.8 to 3.2 N·mm in every state (it has to beat gravity and breakaway at rest);
- the upper limit is 181 to 127 N·mm with low friction, 104 and 27 N·mm with mid friction (centred, faces), 27 N·mm
  with high friction centred;
- **three states have no window** (mid friction with edge contact, high friction with edge or face contact): the
  seating margin at the open stop is already used up by friction, so no spring both closes at rest and seats there.

The example run (3 mN·m/rad, 9.0 N·mm at the folded stop, 13.5 N·mm deployed; the geometric middle of the common
window, **not a selected part**) deploys, seats and folds the blade at the end in all 54 runs with the spring, in both
shaft orientations, and equalises the two unequal blades. The spring raises the release speed on rundown (394 to
504 rpm for the 1 s history). That it works in the three states that have no static window is the inertia of the
runs, which the window ignores; a blade stopped short of the open stop in those states would stay there.

What this asks of a real spring: a torque of about 3 N·mm or more at the folded stop and, deployed, no more than
31 N·mm if all six states that have a window are to be covered; that is at most about 0.3 N·mm per degree over the
travel. The one catalogue torsion spring looked at (wire 0.8 mm, inner diameter
9.2 mm, 0.69 N·mm per degree, 63 N·mm maximum) is too stiff: over the 86.7° of travel it adds 60 N·mm, so deployed it
would hold at least 63 N·mm, its own stated maximum, and more than the deployed limit of every state except the three
low-friction ones and mid friction centred (those four allow 108 to 185 N·mm deployed). No spring is drawn in the CAD, its legs have no attachment points and its space beside the knuckle is not
reserved: **the spring is an option with a calculated window, not a design.**

## 5. Checks

- The equation of motion is tested against finite differences of the kinetic energy of sampled mass points and
  against Newton–Euler on those points; the planar limit is recovered for a pin parallel to the shaft
  (`tests/dynamics/test_skew_hinge_cycle.py`).
- 147 runs for B3, none unresolved (a run is unresolved when the integration fails; one resolved run ends with the
  blade still free). Largest relative energy-work residual 1.7 × 10⁻¹⁰.
- Three runs repeated with the integration tolerance halved: the same event sequence, event times within 2 × 10⁻⁹ s.
- Against the design record's own static values (another code path): outer mass 10.050 against 10.051 g; seating
  torque with the reference aerodynamic moment 267.1 against 267.1 N·mm; pin force across the pin 87.3 against 87.7 N.
- A1 was run with the same matrix (`cycle_A1.json`): the same counts except after a 10 s rundown, where 2 of 9 states
  end folded against B3's 1 of 9 (A1 has no lands, so its face friction acts at a smaller radius); the other numbers
  differ by about 1 % (A1's outer blade is 0.07 g heavier).

## 6. What is not in it

- No motor, controller or propeller torque: the speed is prescribed. The shaft torque a history demands of the drive
  is an output (0.013 to 0.46 N·m per outer blade for the ramps), not a capability.
- No flexibility, no clearance motion in the bore, no stop compliance. Play changes where the blade seats and how the
  couple across the pin is carried; here that is bounded by the three contact states, not simulated.
- No measured friction. If the bench form of the CT4 specimen or of the B3 specimen gives a breakaway torque, it
  belongs to that specimen's surfaces and normal load and does not transfer to the rotor without the pin force.
- No aerodynamic data for a folded or folding blade, for still air or for windmilling.
- A short specimen moved by hand has another mass, inertia and load than the rotor's outer blade: it validates none of
  the above.

## 7. Motion in CAD

SolidWorks Motion Analysis and the playback of this model's trajectory are described in `assembly/MONTAJ.md`. A
trajectory exported from this model into the assembly is a kinematic replay of a calculated curve, labelled as such:
it is not a second solution.
