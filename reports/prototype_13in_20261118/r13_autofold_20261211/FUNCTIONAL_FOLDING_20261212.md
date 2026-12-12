# R13B functional folding, the 15° installation and the all-printed R13.3 PRINT-FIT (2026-12-12)

Increment 26 of the 13-inch (330.2 mm) folding rotor, after the owner's task of 12 December 2026.

This record holds counts, statuses, assumed parameter values and hashes only. Every geometry-derived number is owner-private,
under `outputs/private/r13_autofold_20261211/` and `outputs/private/r13_print_fit_20261212/`: angles reached, stop and
settling times, moments, margins, utilisations, drive demand, clearances and part sizes. The reviewer's document
`R13_FUNCTIONAL_FOLDING_REVIEW.md` and the operator archive are there too.

`physical_qualification` is false: nothing was printed, bought, measured or spun, and nothing was sent to an operator.

## Requirement (owner, 2026-12-12)

- **Shaft attitudes:** vertical with thrust up is the first comparison case, 15° tilt is the case to improve, and horizontal
  (90°) is a control.
- **When a blade passes:**
  - it is within the 90-95° fold band from the solved shaft's first zero-speed stop through a 2 s dwell;
  - contact with the 95° stop is not required;
  - ≥92°, ≥93°, ≥94° and exact seating are reported apart;
  - deployment, holding through useful operation (an ordinary throttle cut is not a shutdown) and redeployment are
    unchanged.
- **Pairs:** a pair passes only when both blades pass; no average is taken. The earlier 1 rpm and exact-seating results are
  kept in their own columns.

## Results (simulation under uncalibrated friction and restitution)

- **Reproduction:** the earlier main set (1701 pairs; 24 requirement passes, 64 diagnostics) is reproduced pair for pair.
- **Decomposition at 15°**, on the same 756 pairs:
  - the requirement change gains 26 pairs (15 → 41) and loses none: a change of criterion, not of the mechanism;
  - the zero-speed reference adds 0;
  - braking only the deliberate stop instead of ordinary cuts gives 11 gains and 9 losses at τ = 0.05 s, out of 108 pairs.

  Pair IDs for every transition are in the private report.
- **Policy screen:** 12 common laws, applied unchanged to every case. Linear, bounded (assumed torque cap), gentle-then-strong
  and strong-then-taper laws were tried, each braking either every reduction or only the stop.
  - Tapering the brake at low speed passes no pair at any tilt.
  - Linear laws slower than τ = 0.05 s pass few pairs at 15°.
- **Structural screen of the laws:** the root shank's worst exploratory row (PLA, safety factor included) exceeds 1 at the
  linear τ = 0.05 s law's peak deceleration. Laws above that deceleration are excluded before the final grid.
- **Finalists:** bounded 0.05 s with the brake capped at 0.8 N·m (assumed) braking only the stop, and gentle 0.3 s then
  0.05 s below 1000 rpm braking only the stop.
- **Final grid, holdout, stress:** on the reviewed code; every run resolved; best finalist.
  - **Final grid** (8244 runs), pairs passing the band:

    | Tilt | Pass / pairs |
    |---|---|
    | 0° | 14 / 18 |
    | 5° | 219 / 324 |
    | 10° | 180 / 324 |
    | 15° (5° phases) | 382 / 972 |
    | 20° | 99 / 324 |
    | 90° (control) | 10 / 108 |

    At 15°, by friction state (each of 108 pairs): with the assumed mid friction level and a couple-carrying contact (bore
    edges or faces) every pair passes, but neither that friction level nor that contact model is measured. Low friction with
    those contacts passes 62 and 56, high friction 0 and 3; a centred contact passes 7 to 24 at each level. These are counts on
    a parameter grid, not probabilities.
  - **Refinement:** 13 of 164 borderline pairs change verdict when the integration is tightened 4×. The counts use the
    refined verdicts.
  - **Holdout** (separate phases, friction pairs and restitutions): 483 of 864 pairs at 10° and 387 of 864 at 15°, with
    1 pair at 15° unresolved in the counts (with the integration tightened 4× it fails). A friction
    pair whose kinetic value is close to its static value fails every couple-carrying case.
  - **Stress** (one change at a time): most changes stay within a few pairs of the baseline. A heavier motor with the same
    brake hardware collapses the 15° count (2 of 108).
  - **Optimisation:** the brake cap is not critical between 0.6 and 1.0 N·m (assumed).
- **Status: no robust common policy at 15°.** The best supported subset depends on the friction state. Failure classes at
  15° (bounded law; pairs naming each class, by the event that took the blade out of the band): rebound beyond the band 277; short travel 213; zero-speed departure from the folded stop 59; later loss of seating 31; later release from stick 10.
- **Single most useful unpowered measurement:** the hinge's static breakaway friction in both directions at 90-95°.
- **Loads:**
  - pin reactions with moving blades stay within the quasi-static joint load;
  - the blades' shaft feedback is a small fraction of the brake torque;
  - the finalists keep every joint and root row below 1 at 3000 rpm.

  No motor, ESC or battery is chosen or verified, and no ESC setting is given. Every run holds the shaft at rest after the
  stop (a prescribed speed history); a free shaft is not simulated, and the stop-only drive is hypothetical (motor, ESC and
  rest-phase restraint unknown).

## R13.3 PRINT-FIT P01 (all-printed, motorless hand-articulation sample)

- **The rotor:** the 6 unchanged R13.3 bodies plus 12 printed connectors, which replace all 22 metal items. Each pivot gets
  a headed pin and a snap clip; each hub position gets a quarter-turn pin and a hex keeper. The bodies' interfaces, stops and
  travel are unchanged, and there are no purchased fasteners.
- **CAD:** SolidWorks 2023 shows no overlapping volume in five configurations (open, 95°, 90°, 92°, and 95°/90° unequal),
  and the assembly reopens clean from Pack and Go. An OCC fold sweep finds no connector contact with the moving blade.
- **Print files:** a fit-first plate, the bodies (R13.3-OP1 bytes unchanged) and a connector plate with every variant, per
  material (PLA and ASA, P1S 0.4), plus an optional motorless stand. Reloaded alone in a fresh slicer process, the new projects
  (fit plate, connectors, stand) slice to identical toolpaths. The unchanged body projects reproduce every model path except
  one floating vertical shell per material, re-segmented at one layer (length and extrusion equal within 0.5 %); their support
  routing can also take the other of the two solutions R13.3 documented (in one of four re-slices, PLA).
- **Operator archive:** `R13B_PRINT_FIT_P01.rar` (owner-private), SHA-256 `f50959e1ca5502eaa37e4e3358ae8711a6e957a55fc37db1ce6445ebdf4a9fa4`. Decision: PLA and ASA **READY FOR
  ALL-PRINTED FIT TRIAL**, gated by the fit-first plate. Literal printed M3 threads are included only as a trial, expected
  not to work. Its joint step (the tongue slid straight in with the blade open) is wrong: see the correction below.

## Correction after the owner's review (Increment 27, 2026-12-12)

- **Failure classes:** a band exit is now classed by the event that took the blade out, with that impact's outgoing speed:
  rebound beyond the band (nonzero outgoing speed), zero-speed departure from the folded stop (restitution 0 or a captured
  bounce, the load at the stop beyond its static capacity), later loss of seating, later release from stick, reversal before
  the folded stop, short travel. Increment 26 called every exit that started at a folded-stop impact a rebound. The impact's
  outgoing speed, landing state, release margin and torques are recorded; no class assumes a cause. Every rerun set
  (final, refine) keeps every verdict and trajectory number of Increment 26; only class labels changed.
- **Joint assembly path:** the P01 step (tongue slid straight into the clevis with the blade open) interferes in both CAD
  environments (OCC and SolidWorks 2023, both arms). A straight insertion along the slot with the outer blade held partly
  folded at 60, 65 or 70° is free of interference in both through the whole path. The pivot clip, pushed onto its groove
  from outboard as it is placed in the CAD model, meets the inner root in both; turned a quarter turn so that its mouth faces
  the fold direction and pushed from the other side, it is free in both. The owner-private operator package
  `R13B_PRINT_FIT_P02.rar` corrects both steps, the retention-observation forms and the print list; its print files are
  byte-identical to P01's. Physical fit, friction and as-printed deviations are not verified.
- **Evidence:** a new owner-private engineering ZIP replaces the earlier one's colliding manifest entries (three slicing
  records written to one path) with distinct paths and adds the SolidWorks Pack and Go and the neutral STEP solids; the
  connector-overlap record's non-standard NaN values are replaced by computed values or by null with a status.

## Reproduction

```bash
T=reports/prototype_13in_20261118/r13_autofold_20261211/tools
./venv/bin/python $T/band_statics13.py && ./venv/bin/python $T/drive13.py
for s in matched screen matched_old; do ./venv/bin/python $T/functional13.py --set $s --workers 14; done
./venv/bin/python $T/functional_report13.py screen          # ranking, structural filter, finalists
for s in final holdout stress refine; do ./venv/bin/python $T/functional13.py --set $s --workers 22; done
./venv/bin/python $T/functional_report13.py report && ./venv/bin/python $T/functional_plots13.py final
./venv/bin/python $T/loads13.py --alpha <peak deceleration> --tag <law> && ./venv/bin/python $T/dynloads13.py
./venv/bin/python -m pytest tests/prototype/test_r13_autofold.py tests/dynamics/test_skew_hinge_cycle.py -q
```
