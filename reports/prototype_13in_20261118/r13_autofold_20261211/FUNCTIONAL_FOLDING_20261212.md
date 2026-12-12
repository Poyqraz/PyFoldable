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
  - the requirement change gains 26 pairs and loses none;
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

    At 15°, the assumed mid friction level with a couple-carrying contact passes every case (108 of 108 for each such
    contact state). High friction stalls short of the band, and a centred contact bounces or slides out.
  - **Refinement:** 13 of 164 borderline pairs change verdict when the integration is tightened 4×. The counts use the
    refined verdicts.
  - **Holdout** (separate phases, friction pairs and restitutions): 483 of 864 pairs at 10° and 387 of 864 at 15°. A friction
    pair whose kinetic value is close to its static value fails every couple-carrying case.
  - **Stress** (one change at a time): most changes stay within a few pairs of the baseline. A heavier motor with the same
    brake hardware collapses the 15° count (2 of 108).
  - **Optimisation:** the brake cap is not critical between 0.6 and 1.0 N·m (assumed).
- **Status: no robust common policy at 15°.** The best supported subset depends on the friction state, and the remaining
  failures are short travel and rebound beyond the band.
- **Single most useful unpowered measurement:** the hinge's static breakaway friction in both directions at 90-95°.
- **Loads:**
  - pin reactions with moving blades stay within the quasi-static joint load;
  - the blades' shaft feedback is a small fraction of the brake torque;
  - the finalists keep every joint and root row below 1 at 3000 rpm.

  No motor, ESC or battery is chosen or verified, and no ESC setting is given.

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
  not to work.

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
