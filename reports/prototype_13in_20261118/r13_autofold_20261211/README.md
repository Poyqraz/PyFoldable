# R13B: spring-free folding with the existing thrust and geometry preserved (2026-12-11)

> Follow-up, Increment 26 (2026-12-12): the functional fold requirement, the 15° installation and the all-printed R13.3
> PRINT-FIT sample are in [`FUNCTIONAL_FOLDING_20261212.md`](FUNCTIONAL_FOLDING_20261212.md). This record below is unchanged.

Increment 25 of the 13-inch (330.2 mm) folding rotor, under the owner's final instruction of 11 December 2026 (spring-free,
thrust-preserving; it replaces the earlier spring-free and print/hardware/autofold tasks). This record gives verdicts, counts,
assumed parameter values and hashes only. Every geometry-derived number (moments, margins, masses, levers, angles, stop and
closure times) is owner-private, in `outputs/private/r13_autofold_20261211/` with the reviewer's handoff
`SPRING_FREE_REVIEW_HANDOFF.md`, the case rows, the gravity and history figures, the bench protocol and the operator archive.
`physical_qualification` is false everywhere: nothing was printed, bought, measured or spun.

## Decision

1. **The selected design stays R13.3 (R13B), unchanged, with no return element.** Geometry, pivot stack (NBK SSH-M3-8 pivot
   screw, sleeve cut to the measured knuckle + 0.15 mm, ISO 7089 washers, ISO 4035 thin nut), hub hardware and masses are
   those of `18de26a`. No local correction was selected: none screened below improves the worst case without changing an
   air-accessible surface or the loaded pose.
2. **R13.4-S (a torsion return spring, a longer pivot stack and two drilled holes) is withdrawn** by the owner's no-spring
   constraint. It was never issued; its evidence is kept private as a rejected historical alternative, and its tools in
   `tools/` are labelled as such.
3. **Operator release: `R13B_OPERATOR_R13.3-OP1.rar`, kept as issued** (valid, spring-free, unchanged; SHA-256
   `28d417b8b181195da6fc5323a61cbb355990e996d4e8abf8116a3e590d1fb7f2`, 31,589,338 bytes, 22 files equal to their manifest). No
   renamed package is issued. A Turkish unpowered bench protocol and measurement forms were prepared as a private supplement;
   nothing was sent to the operator.
4. **Gravity on the actual geometry reproduces the owner's independent precheck** from the R13.3 package records. With the
   thrust up (shaft vertical), gravity opposes folding over the whole travel and the folded end is held by friction only. With
   the shaft horizontal the two blades' gravity moments are equal and opposite, so one blade of the pair is pulled open at
   almost every rest phase: both folded blades stay folded at only 8 to 56 of 360 rest phases (over the nine modelled friction
   and contact states).
5. **Both blades fold before the shaft stops only in a narrow, conditional subset** (simulation, unmeasured friction and
   restitution): shaft vertical with the thrust up, an ESC brake on the stop command whose time constant suits the joint's
   friction state (section 7: no single setting passes all nine states), a folded stop that does not rebound, and friction
   that is not high with a couple-carrying contact. A natural coast-down never folds the blades in time; in the runs no
   horizontal pair keeps both blades folded. `PASS_SIMULATION_WITHIN_STATED_ENVELOPE` for that subset, `FAIL` elsewhere,
   `NOT_PHYSICALLY_TESTED`.
6. **Thrust: `UNCHANGED MODEL INPUTS`.** No deployed geometry, pose, hardware or surface condition changed. The existing
   still-air blade-element estimate stands with its limits; no thrust gain or loss is claimed.
7. **The physical conflict and the one owner decision** are stated in section 7.

## Requirements

| Requirement | Status | Evidence (private unless noted) | Remaining limitation |
|---|---|---|---|
| Spring-free selected design and release | PASS_CAD | R13.3 package and R13.3-OP1 hashes re-verified; no spring part, step, BOM line or picture in the release | none for the files |
| Deploy by the lowest useful speed | PASS_SIMULATION_WITHIN_STATED_ENVELOPE | every resolved run of every set (table below) | friction assumed (static 0.20 to 0.60), not measured; at-rest stiction is measured by the bench protocol |
| Stay deployed through useful operation (no fold on ordinary throttle cuts) | conditional | 60 brief unseats in the main set, all with the strongest brake (0.05 s) also applied to the throttle cut; none when the ESC brakes only on the stop command | depends on the ESC's behaviour on throttle reductions and on the lowest useful speed |
| Both blades folded by the motor stop | FAIL in general; PASS_SIMULATION_WITHIN_STATED_ENVELOPE in the subset of decision 5 | 24 of 1701 rotor pairs in the main set, all thrust-up or tilted 15 deg, all with restitution 0 | restitution, friction and ESC braking unmeasured |
| Stay folded at rest | thrust-up: friction-held (simulation); horizontal or tilted: FAIL at most rest phases | gravity analysis over 13 shaft inclinations and 360 phases; dynamic dwell of every run | of the blades that reach the folded stop, about half are not folded at the end of the dwell (rebound or pulled off); a 5 deg tilt of a thrust-up installation releases the low-friction centred state, 15 deg releases it at some rest phases in five of the nine states |
| Redeploy on restart (also after a partial stop) | PASS_SIMULATION_WITHIN_STATED_ENVELOPE | every resolved run with a restart | as for deployment |
| Thrust preserved | UNCHANGED MODEL INPUTS | no input of the aerodynamic estimate changed | the estimate's own limits (section 6) |

## 1. Baseline and inventory

The branch head before this work and both remote heads are `18de26a` (R13.3, Increment 24; its CI run passed on Python 3.10
and 3.11). The R13.3 package (zip SHA-256 `0cda62132e78e95517d27a8a4dbbcbaf81ff0d20ecdcc08626b64999c43e7016`) and the operator
archive above are unchanged. The spring-free stack was checked item by item against the withdrawn R13.4-S: pivot screw
(SSH-M3-8 here, the 10 mm SSH-M3-10 in R13.4-S; the M3x10 screws here are the four ISO 4762 hub screws only), sleeve length,
washer and nut positions, the outer blade without drilled holes, the SolidWorks R13.3 assembly and its mass properties; none of
R13.4-S's items is in the selected design or the release. Running jobs at the start: none. The unrelated CSV line-ending
artifact in `reports/foldable_v2_engineering_design/` is left as it is.

## 2. Reconciliation of the earlier counts

The earlier report's 1134 shutdowns are 350 folded + 404 open + 375 stuck + **5 still swinging (`free`)** at the end of the
dwell: `baseline:00654`, `00655`, `00656`, `00692`, `00824` (shaft horizontal, low friction: gravity keeps the blade moving
after the stop). They are resolved failures, not missing cases. Re-running all 1198 prescribed runs reproduces every final
state and angle exactly. Under the timing rule declared here (a closure within the event tolerance of the stop is UNRESOLVED
until refined), 13 earlier passes became UNRESOLVED; a refinement of rtol, atol and the step down to a tenth moved none of their
closure times by more than 0.1 µs, so they are resolved by sign: 5 close before the stop and 8 close after it (within the 1 ms
event tolerance), and those 8 fail. All 13 are marginal arrivals of a prescribed 0.3 s ramp to rest. "Opening is no problem" is
withdrawn: deployment holds in the resolved runs under their stated friction assumptions, and a turning shaft is not proof of
deployment against real stiction.

## 3. Definitions (declared before evaluation)

* **Useful band:** a parameter, 1500 to 3000 rpm in the scenarios (1000 and 2000 rpm as alternatives). Held = seated on the open
  stop at every output sample of the useful interval, including a throttle cut to the band's bottom and back, with no unseat
  event between samples (brief unseats are counted).
* **Stop:** the shaft counts as stopped below 1 rpm (a knot of the drawn stop law), read on the speed history up to the end of
  the dwell; the low-speed interval is from the stop command to that time.
* **Folded:** in contact with the folded stop, the rebound captured below the module's speed limit, and still so at the end of
  the 2 s dwell. Numerical tolerances (event time 1 ms, angle 1e-4 rad) are kept apart from any future physical tolerance: a
  blade resting short of the stop within the angle tolerance is UNRESOLVED (contact not decided).
* **Arrival:** delta_t = t_folded − t_stopped; positive is late (FAIL). A delta_t within the event tolerance is UNRESOLVED until a
  refinement (`tools/refine13.py`) shows the closure time converged; then its sign decides.
* **Retention:** the dynamic dwell at the actual stop phase, then the static margin under declared perturbations: the rotor turned
  to any phase, the installation tilted 5 or 15 deg in any of eight directions.
* **Redeployment:** seated open again from where a restart (after the dwell, or after a stop broken off at 300 or 100 rpm)
  passes the band's bottom.
* **Diagnostic only (also declared with the metrics before the runs):** within 5 deg of the folded stop before the stop and still
  there at the end of the dwell.
* **Both blades:** blade 2 is blade 1 turned half a turn about the shaft; a rotor passes only when both blades pass.

## 4. Gravity on the actual geometry

Frame: rotor axis z (thrust +z), blade 1 along +y, positive fold toward the leading edge about the recorded pin axis.
tau_g(theta) = n · ((c(theta) − P) × m g) and U(theta) = −m g · c(theta) are evaluated from the R13.3 package's
`hardware_step/pivot_stack.json` (frame), `hub/hub_private.json` (mass) and `joint/alternative_full.json` (fold sign). Checks:
tau_g = −dU/dtheta; the dynamics module's own gravity term equals the formula; `clevis.outer_at`'s positive fold of the printed
outer solid lands on the formula's pose; the delivered SolidWorks assembly's rotor centre of mass, open and folded, implies the
same rise. The owner's three precheck numbers are reproduced to their stated digits. The moving body is the outer blade alone:
the pivot stack clamps metal on metal to itself and every item's centre of mass lies on the hinge axis.

| Shaft from thrust-up | Gravity on the folded stop | Both folded blades retained (rest phases of 360) |
|---|---|---|
| 0 deg (thrust up) | opens it at every phase: friction-held endpoint | 360 in every friction state |
| 15 deg | folds one blade, opens the other | 40 to 360 |
| 45 deg | as above | 16 to 220 |
| 90 deg (horizontal) | as above, equal and opposite | 8 to 56 |
| 180 deg (thrust down) | folds it at every phase | 360 |

A folded blade nudged 10 deg open is not returned by gravity for both blades in any installation. The thrust-down attitude is a
measurement case, not a recommendation: inverting the installation reverses the thrust direction for the same rotation sense and
pitch, which the owner's constraints exclude.

## 5. Stopping histories and the case ledger

The prescribed ramps of the earlier matrix are scenarios. A reduced torque balance now gives realisable stops: rotor plus motor
inertia, still-air aerodynamic torque, a constant bearing drag (the only term that reaches rest: the aerodynamic drag and an
electrical brake proportional to speed both vanish at zero speed) and an ESC brake written as a time constant tau_b (coast
when absent). Motor inertia, drag, tau_b and the band are uncalibrated scenario parameters, so every result is a requirement on
the drive, not a property of the geometry. The blades' reaction on the shaft is not fed back into the balance (one-way
coupling). Friction: static 0.20 / 0.40 / 0.60 with three contact states (centred, couple on the bore edges, couple on the
faces); stops with restitution 0, 0.02, 0.05, 0.1 or 0.3. Both blades' angle histories beside the speed and the deployed-state
thrust are in the private `histories13.png`.

Per blade, with separate denominators (counts of a declared matrix, not reliability):

| set | runs | unresolved | deployed | held (brief unseats) | reached the folded stop (before the motor stop) | settled before / after / not | retained at rest (of those reaching the stop) | perturbed: any phase / tilt 5 / tilt 15 | redeployed | full requirement | within 5 deg by the stop (diagnostic) | rotor pairs passing |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| prescribed baseline | 1198 | 0 (13 refined) | 1198/1198 | 1198/1198 (0) | 926/1198 (592) | 136 / 214 / 848 | 350/926 | 101/350 / 89/350 / 41/350 | 162/162 | 136/1198 | 168/1198 | — |
| realisable stops, main | 3213 | 9 (2 refined) | 3204/3204 | 3144/3204 (60) | 1194/3144 (1077) | 463 / 151 / 2530 | 614/1194 | 33/614 / 32/614 / 8/614 | 3204/3204 | 463/3204 | 644/3144 | 24/1701 |
| drive and band sensitivity | 672 | 0 | 672/672 | 650/672 (22) | 134/650 (110) | 55 / 12 / 583 | 67/134 | 67/67 / 53/67 / 8/67 | 672/672 | 55/672 | 114/650 | 55/672 |
| unequal blades | 288 | 0 | 288/288 | 288/288 (0) | 63/288 (63) | 57 / 0 / 231 | 57/63 | 18/57 / 11/57 / 0/57 | 288/288 | 57/288 | 59/288 | 6/144 |
| air-load law on a folding blade | 168 | 0 | 168/168 | 164/168 (4) | 28/164 (28) | 14 / 0 / 150 | 14/28 | 14/14 / 12/14 / 2/14 | 168/168 | 14/168 | 30/164 | 14/168 |
| partial stop and restart | 72 | 0 | 72/72 | 68/72 (4) | 28/68 (28) | 14 / 0 / 54 | 14/28 | 14/14 / 12/14 / 2/14 | 72/72 | 14/72 | 28/68 | 14/72 |
| brake and restitution edges (two step sizes) | 324 | 4 | 320/320 | 314/320 (6) | 98/314 (92) | 32 / 2 / 280 | 34/98 | 34/34 / 26/34 / 4/34 | 320/320 | 32/320 | 92/314 | 32/324 |
| brake on the stop command only | 108 | 0 | 108/108 | 108/108 (0) | 20/108 (20) | 10 / 0 / 98 | 10/20 | 10/10 / 8/10 / 2/10 | 108/108 | 10/108 | 20/108 | 10/108 |

The unresolved runs rest within the angle tolerance of the folded stop after a rebound: the 9 in the main set belong to pairs
that fail on their other blade or another stage; the 4 at the edges are two thrust-up runs (restitution 0.02, tau_b 0.075 s) and
their half-tolerance reruns, whose pairs stay UNRESOLVED. Dominant mechanism of the failed shutdowns in the main set
(one fixed rule; a rebound is a bounce off the folded stop that was not captured): insufficient inertial closing action 1340,
rebound 518, adverse gravity 318, premature stiction 306, late arrival 151, deployment or holding 60, static friction 48.
Interference is not modelled in the dynamics; the R13.3 motion record (nominal and with play, 0 to 95 deg) shows no overlap along
the fold, and the hub and the other blade lie out of the outer blade's reach.

Thrust-up rotor pairs passing (main set, nine friction and contact states each):

| tau_b | coast | 1 s | 0.5 s | 0.3 s | 0.2 s | 0.1 s | 0.05 s |
|---|---|---|---|---|---|---|---|
| restitution 0 | 0/9 | 0/9 | 0/9 | 0/9 | 0/9 | 3/9 | 6/9 |
| restitution 0.1 or 0.3 | 0/9 | 0/9 | 0/9 | 0/9 | 0/9 | 0/9 | 0/9 |

Edges (rerun at half the tolerances: the same classification in every run, closure times unchanged to 0.01 µs): restitution 0
passes 6, 5, 3, 2, 0, 0 of 9 at tau_b 0.05, 0.075, 0.1, 0.125, 0.15, 0.175 s; with restitution 0.02 or 0.05 no run passes the
contact criterion (two rest within the angle tolerance of the stop and are UNRESOLVED), while the 5-degree diagnostic matches the
restitution-0 counts apart from those two: the blade rests just short of the stop. With the ESC braking only on the stop command, 7 of 9 states pass
at 0.05 s and 3 at 0.1 s, and no throttle cut unseats a blade. With the brake also on throttle cuts, a band bottom of 1000 rpm
unseats five of the six states tested at 0.05 s (the sixth sticks short), and 2000 rpm adds one passing state. Tilted 15 deg: 15
of 756 pairs pass, all at 0.05 s and restitution 0 (15 of the 36 pairs at that setting). Horizontal: 0 of 756 pairs. The
folding blade's air-load law (zero, cosine fade, held), the motor inertia and the aerodynamic bound change no count; a bearing
drag of 1e-2 N·m (3.3 times the scenario value) adds one passing state at 0.1 s and one at 0.2 s. A partial stop to 300 or 100
rpm and back redeploys both blades.

## 6. Minor corrections and thrust

Screened in the task's order; none is selected.

1. **Pivot stack and contact ownership:** the R13.3 stack already closes its clamp metal on metal (head, washer, sleeve, washer,
   nut) with the printed cheeks and tongue free inside the recorded axial play; nothing to correct. Tightening effects and axial
   play are measured on the bench (protocol T2).
2. **Working surfaces:** support scars and seams can only be judged on prints; any finishing stays inside the joint (holes,
   inner faces), never on the skins. Lower friction helps closing against premature stiction but removes rest retention under
   tilt and allows unseats under strong braking; higher friction does the reverse. The trade-off cannot remove the horizontal
   retention conflict.
3. **Clearance:** Coulomb friction does not fall with clearance; a larger hole or axial gap only adds rocking, which changes the
   loaded pose of the outer blade (an air-accessible change). The tongue meets a cheek face before its own bore edges can bind,
   so the modelled contact states stand.
4. **Stop behaviour:** the stop's restitution decides the contact criterion; it is unmeasured. Any dissipative change to a stop
   face is a candidate only after measurement and an aerodynamic screening of that face; no restitution value is treated as
   achieved hardware.
5. **Stopping history:** the largest lever, and an operating requirement on the ESC, not a geometry property.

Smallest departure (analysis only, not a proposal): leaning the hinge axis the other way from the shaft makes gravity start the
fold in the thrust-up attitude, but the folded stop then lies past the energy minimum, so gravity parks the blade short of the
stop; a gravity-driven fold would need a much larger lean and a different travel (a new hinge orientation, a changed folded pose
and blade-to-blade clearance), and no lean helps a horizontal shaft, where the pair's moments are equal and opposite.

Thrust: the deployed boundary, pose, hardware and surface condition are unchanged, so the result is `UNCHANGED MODEL INPUTS`.
The baseline evidence is a still-air blade-element momentum estimate with bounded section coefficients (no polars exist for this
section), not a 3D flow solution and not a measurement; R13.3's profile continuity stays PARTIAL (the sliding-tail recess and the
other joint openings are not resolved aerodynamically). A braked stop dissipates the rotor's kinetic energy in the drive at each
stop; that is a drive load, not a thrust change. No deployed-state aerodynamic result is extended to the folded state: the
folding blade's air load is bounded by three declared laws, and the stops happen at speeds where it is negligible.

## 7. The physical conflict, the supported subset and the decision

Without a stored-energy or holding element, the only closing actions at the end of a stop are the reaction to the rotor's
deceleration and gravity. With the thrust up, gravity opposes folding over the whole travel, so the brake must finish the fold
while the shaft still turns; a speed-proportional brake's folding action shrinks with speed more slowly than the centrifugal
restoring action, so it only wins in the final low-speed interval and must be strong there. The same brake applied to an ordinary
throttle cut to the band's bottom can unseat low-friction blades, and any rebound at the folded stop leaves the blade short,
because the decelerating shaft's remaining folding moment near rest is below the joint's breakaway friction. With a horizontal or
steeply tilted shaft, gravity at rest opens one blade of the pair at most stop phases by more than the joint's rest friction, so
the pair cannot both stay folded.

**Supported subset (simulation):** shaft vertical, thrust up, restitution 0 (no measurable rebound, or an owner-defined folded
angle tolerance), tilt at rest within about 5 deg, and the ESC brake on the stop command set for the friction state:

| static friction, contact | brake also on throttle cuts (band bottom 1500 rpm) | brake on the stop command only (0.05, 0.1 s and longer run) |
|---|---|---|
| 0.20, centred | 0.075 to 0.125 s (0.05 s unseats on the cut) | 0.05 and 0.1 s |
| 0.20, bore edges or faces | 0.05 to 0.075 s | 0.05 s |
| 0.40, centred | 0.05 to 0.125 s | 0.05 and 0.1 s |
| 0.40, bore edges or faces | 0.05 s | 0.05 s |
| 0.60, centred | 0.05 to 0.1 s | 0.05 and 0.1 s |
| 0.60, bore edges or faces | none (sticks short) | none |

**The one owner decision:** whether the rotor is to be installed shaft-vertical with the thrust up and driven by an ESC whose stop
braking is an operating requirement. If yes, the remaining unknowns are measurable (friction, restitution, ESC braking) and the
next step is the bench protocol, then the ESC data. If a horizontal or steeply tilted shaft must be supported, the spring-free
R13.3 cannot keep both blades folded at rest without a holding element, and that needs a separate design decision.

## 8. Loads (unchanged by the withdrawal)

Bands with every load except a return element (PLA, exploratory allowables, safety factor 2): the root shank in the layers and the
root bore bearing reach 1 between 3000 and 4500 rpm, the cheek root (with the pivot hardware's force, upper bound) between 3000
and 4500 rpm, and the clamp preload needed to keep the hub halves bearing exceeds what the printed floors carry between 4500 and
6000 rpm. The root shank's across-layer row is already 1 to 2 at 3000 rpm; it is not this print's orientation (the blades stand
on their edge, so the shank's stresses lie in the layers). Removing the withdrawn spring's moment changes no row. These rows
approve no powered operation; a kinematic result is not a powered-use clearance.

## 9. Bench protocol (private, not sent)

`bench_R13.3-OP1/`: a Turkish unpowered protocol (as-printed state first, one named intervention at a time, PLA and ASA apart)
with blank forms and a gravity-moment table. It covers:
- hole fit and free rotation;
- stack, axial play and tightening;
- breakaway and running torque in both directions at 0, 45 and 95 deg, derived from the blade's weighed mass and a checked lever
  with a phase-stepped gravity method (resolution finer than the owner's benchmark moment);
- gravity-only behaviour of both blades at documented attitudes and phases;
- low-energy stop rebound and retention.

It establishes rest friction, play, gravity retention and rebound. It cannot establish powered deployment, folding by the ESC or
strength.

## Reproduction

```bash
T=reports/prototype_13in_20261118/r13_autofold_20261211/tools
./venv/bin/python $T/gravity13.py                          # gravity, energy, precheck, CAD cross-checks
./venv/bin/python $T/cycle13.py baseline --workers 16      # prescribed matrix, rejudged
for s in main sens unequal folded partial boundary brakestop; do ./venv/bin/python $T/stops13.py --set $s --workers 16; done
./venv/bin/python $T/refine13.py --workers 16              # bracketed closures
./venv/bin/python $T/ledger13.py && ./venv/bin/python $T/report13.py && ./venv/bin/python $T/histories13.py
./venv/bin/python $T/loads13.py && ./venv/bin/python $T/bench13.py
./venv/bin/python -m pytest tests/prototype/test_r13_autofold.py tests/dynamics/test_skew_hinge_cycle.py -q
```

Tools: `tools/` (inputs, model, cycle matrix, stop law, refinement, ledger, gravity, histories, bench table, statics, loads,
report; the withdrawn spring's tools are labelled as history). Public summary: [`summary_R13_autofold.json`](summary_R13_autofold.json).
