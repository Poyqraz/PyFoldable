# CT4 joint zone: aerodynamic notes for test readiness (2026-11-27)

**Status.** Numerical screening only. The section polars are 2-D XFOIL results: unqualified, and valid for attached flow with thin separation bubbles. The rotor numbers are strip-theory BEM on those polars at exploratory what-if speeds. Nothing here is measured. Physical qualification is false. CT4 stays the baseline; no option below is selected.

All numbers below are read by `tools/write_notes.py` from the JSON files of this folder; each table names its file and key.
† marks a number that rests on at least one polar bracket spanning a dropped (failed) cell.

## 1. Files

| File | Made by | Content |
|---|---|---|
| `xfoil_sensitivity.json` | `tools/xfoil_sensitivity.py` | every planned XFOIL attempt at the failed and poor cells: settings, executable hash, converged or not, coefficients, iteration count, skin-friction state |
| `xfoil_sensitivity_bl_profiles.json`, `xfoil_sensitivity.png` | same | Cf and H along the chord for 4°, 6°, 8°; overlay of all attempts |
| `zone_variants.json` | `tools/zone_blades.py` | geometry of the reference zone, CT4's zone and the options; strength rows copied from the stored `candidates.json` |
| `zone_polars.json` | `tools/rotor_polars.py` | polar families of every zone station through the pinned route, with every failed cell and its partial points |
| `rotor_comparison.json`, `rotor_spanwise.json`, `rotor_comparison.png` | `tools/rotor_compare.py` | rotor points, coverage, deltas, equal-thrust rows, annulus states |
| `AERO_NOTES.md` | `tools/write_notes.py` (`tools/notes_tables.py`) | this file |

Stored records were read and not changed: `clevis_surface_strength_20261127/aero_zone.json` (SHA-256 `df91cbf712c94e9c…`), `clevis_surface_strength_20261127/candidates.json`, `aero/polars_printable_section.json` (SHA-256 `d0879701211e8d29…`).
Pinned XFOIL executable SHA-256 `d1076680fd8ffa5e…` (declaration `configs/polars/RESEARCH_AXIAL_800_DEPLOY_V3.json`), repository commit `e204a4564b` with uncommitted changes in `pyfoldable/application/prototype_ui.py`, `pyfoldable/prototype/clevis.py`, `pyfoldable/prototype/clevis_docs.py`, `pyfoldable/prototype/clevis_kit.py`, `reports/foldable_v2_engineering_design/report_key_results.csv`, `tests/prototype/test_clevis.py`; the source hashes used are in the JSON files.

## 2. Solver sensitivity of the failed and poor section cells

### What was run

- Section: CT4's joint station, chord 30.39 mm, thickness scales ×1 (reference), ×1.5, ×1.75 and ×2.0568 (thickest), at Re 60 000 and 90 000, Mach 0.15. Plan fixed before any outcome was seen (`plan`); 192 runs, each executed once, all in the file (192 completed, 0 timed out or failed to run).
- Variations: angle schedule (the stored −4…12° in 2° steps; the rotor route's −6…12°; a continuation sweep from 0° to 12° in 0.5° steps), iteration limit (160 as declared, and 400), panel count (160, 200, 240).
- **Pinned route** (`XfoilProvider` through `aero.xfoil_provider`): supports the iteration limit and any angle list. It has no panel-count option (it issues `PANE` with XFOIL's default) and no boundary-layer output. Within one session XFOIL starts each angle from the previous boundary layer, so the 0.5° sweep is a continuation run through the pinned route.
- **Direct, non-pinned driver** (panel count and boundary layer): the same pinned executable bytes and OSMAP file, the adapter's own command script with exactly two changes: `PANE` is replaced by `PPAR / N <n>`, and `DUMP` follows every `ALFA`. It is not the project's route; its rows must not enter a polar family.
- Checks: the stored request repeated through the pinned route gives the stored result in 72 of 72 cells (stored failures included). The direct driver with 160 panels gives the pinned route's converged set in 48 of 48 paired runs, largest coefficient difference 0. The stored failures are therefore deterministic outcomes of the route, and the direct driver differs from it only where a setting differs.

### Result

#### Table S1. Stored failed cells: every attempt (`xfoil_sensitivity.json`, `summary.cells`)

| Scale | Re | α [°] | Converged, pinned route | Converged, direct non-pinned | cl of converged attempts | cd of converged attempts | Upper surface: attached / reattached / open to TE | Lower surface: same |
|---|---|---|---|---|---|---|---|---|
| ×1.75 | 60000 | 6 | 0/6 | 0/18 | – | – | – | – |
| ×1.75 | 60000 | 8 | 0/6 | 4/18 | 0.607 … 0.607 | 0.0885 … 0.0885 | 0 / 0 / 4 (from x/c 0.18 … 0.18) | 4 / 0 / 0 |
| ×1.75 | 60000 | 10 | 3/6 | 8/18 | 0.645 … 0.649 | 0.1140 … 0.1145 | 0 / 0 / 8 (from x/c 0.12 … 0.12) | 8 / 0 / 0 |
| ×1.75 | 60000 | 12 | 3/6 | 5/18 | 0.605 … 0.606 | 0.1573 … 0.1587 | 0 / 0 / 5 (from x/c 0.09 … 0.09) | 5 / 0 / 0 |
| ×2.0568 | 60000 | 4 | 0/6 | 6/18 | 0.358 … 0.361 | 0.0736 … 0.0736 | 0 / 0 / 6 (from x/c 0.25 … 0.25) | 0 / 0 / 6 (from x/c 0.57 … 0.57) |
| ×2.0568 | 90000 | 10 | 0/6 | 6/18 | 0.939 … 0.939 | 0.0580 … 0.0580 | 0 / 0 / 6 (from x/c 0.82 … 0.82) | 0 / 6 / 0 |
| ×2.0568 | 90000 | 12 | 0/6 | 0/18 | – | – | – | – |

Surface columns: skin-friction sign in the converged direct (non-pinned) runs only.

#### Table S2. Cells stored as converged: spread over all attempts (`summary.cells`)

| Scale | Re | α [°] | Stored cl / cd | Converged | cl min … max | cd min … max | Upper surface: attached / reattached / open to TE | Lower surface: same |
|---|---|---|---|---|---|---|---|---|
| ×1 | 60000 | 0 | 0.117 / 0.0239 | 24/24 | 0.116 … 0.117 | 0.0239 … 0.0239 | 0 / 0 / 18 (from x/c 0.50 … 0.51) | 18 / 0 / 0 |
| ×1 | 60000 | 2 | 0.515 / 0.0238 | 24/24 | 0.515 … 0.516 | 0.0237 … 0.0238 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 60000 | 4 | 0.743 / 0.0256 | 24/24 | 0.743 … 0.744 | 0.0256 … 0.0256 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 60000 | 6 | 0.949 / 0.0278 | 24/24 | 0.949 … 0.949 | 0.0278 … 0.0278 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 60000 | 8 | 1.111 / 0.0317 | 24/24 | 1.096 … 1.111 | 0.0317 … 0.0334 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 60000 | 10 | 1.205 / 0.0456 | 24/24 | 1.205 … 1.239 | 0.0456 … 0.0486 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 60000 | 12 | 1.239 / 0.0675 | 24/24 | 1.239 … 1.254 | 0.0675 … 0.0736 | 0 / 6 / 12 (from x/c 0.92 … 0.98) | 18 / 0 / 0 |
| ×1 | 90000 | 0 | 0.255 / 0.0171 | 24/24 | 0.255 … 0.257 | 0.0170 … 0.0171 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 90000 | 2 | 0.515 / 0.0173 | 24/24 | 0.515 … 0.515 | 0.0172 … 0.0173 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 90000 | 4 | 0.734 / 0.0195 | 24/24 | 0.734 … 0.734 | 0.0194 … 0.0195 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 90000 | 6 | 0.944 / 0.0208 | 24/24 | 0.942 … 0.945 | 0.0208 … 0.0210 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 90000 | 8 | 1.124 / 0.0268 | 24/24 | 1.113 … 1.124 | 0.0268 … 0.0284 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 90000 | 10 | 1.246 / 0.0375 | 24/24 | 1.232 … 1.246 | 0.0375 … 0.0402 | 0 / 18 / 0 | 18 / 0 / 0 |
| ×1 | 90000 | 12 | 1.264 / 0.0553 | 24/24 | 1.264 … 1.290 | 0.0553 … 0.0558 | 0 / 0 / 18 (from x/c 0.83 … 0.93) | 18 / 0 / 0 |
| ×1.75 | 60000 | 0 | 0.068 / 0.0406 | 24/24 | 0.068 … 0.073 | 0.0404 … 0.0406 | 0 / 18 / 0 | 0 / 18 / 0 |
| ×1.75 | 60000 | 2 | 0.609 / 0.0370 | 24/24 | 0.606 … 0.613 | 0.0366 … 0.0372 | 0 / 18 / 0 | 0 / 0 / 18 (from x/c 0.51 … 0.52) |
| ×1.75 | 60000 | 4 | 0.616 / 0.0438 | 18/24 | 0.616 … 0.654 | 0.0417 … 0.0438 | 0 / 12 / 0 | 0 / 0 / 12 (from x/c 0.82 … 0.82) |
| ×1.75 | 90000 | 0 | 0.229 / 0.0232 | 24/24 | 0.229 … 0.230 | 0.0231 … 0.0232 | 0 / 18 / 0 | 0 / 18 / 0 |
| ×1.75 | 90000 | 2 | 0.477 / 0.0249 | 24/24 | 0.476 … 0.479 | 0.0247 … 0.0249 | 0 / 18 / 0 | 0 / 0 / 18 (from x/c 0.54 … 0.56) |
| ×1.75 | 90000 | 4 | 0.771 / 0.0265 | 24/24 | 0.771 … 0.773 | 0.0265 … 0.0265 | 0 / 18 / 0 | 0 / 0 / 18 (from x/c 0.79 … 0.80) |
| ×1.75 | 90000 | 6 | 0.930 / 0.0290 | 24/24 | 0.930 … 0.935 | 0.0290 … 0.0292 | 0 / 18 / 0 | 0 / 6 / 12 (from x/c 0.83 … 0.83) |
| ×1.75 | 90000 | 8 | 1.125 / 0.0324 | 24/24 | 1.118 … 1.125 | 0.0324 … 0.0328 | 0 / 18 / 0 | 0 / 18 / 0 |
| ×1.75 | 90000 | 10 | 1.294 / 0.0362 | 24/24 | 1.286 … 1.295 | 0.0362 … 0.0367 | 0 / 18 / 0 | 0 / 18 / 0 |
| ×1.75 | 90000 | 12 | 1.349 / 0.0445 | 24/24 | 1.349 … 1.379 | 0.0432 … 0.0445 | 0 / 0 / 18 (from x/c 0.91 … 0.96) | 18 / 0 / 0 |
| ×2.0568 | 60000 | 0 | -0.031 / 0.0493 | 24/24 | -0.045 … -0.031 | 0.0493 … 0.0500 | 0 / 0 / 18 (from x/c 0.36 … 0.36) | 0 / 18 / 0 |
| ×2.0568 | 60000 | 2 | 0.078 / 0.0587 | 24/24 | 0.054 … 0.078 | 0.0587 … 0.0599 | 0 / 0 / 18 (from x/c 0.30 … 0.31) | 0 / 18 / 0 |
| ×2.0568 | 60000 | 6 | 0.222 / 0.0961 | 23/24 | 0.144 … 0.275 | 0.0901 … 0.1004 | 0 / 0 / 17 (from x/c 0.20 … 0.21) | 0 / 17 / 0 |
| ×2.0568 | 60000 | 8 | 0.291 / 0.1189 | 15/24 | 0.270 … 0.291 | 0.1174 … 0.1189 | 0 / 0 / 11 (from x/c 0.16 … 0.17) | 0 / 11 / 0 |
| ×2.0568 | 60000 | 10 | 0.384 / 0.1386 | 14/24 | 0.367 … 0.384 | 0.1369 … 0.1386 | 0 / 0 / 9 (from x/c 0.12 … 0.12) | 0 / 9 / 0 |
| ×2.0568 | 60000 | 12 | 0.460 / 0.1601 | 22/24 | 0.460 … 0.477 | 0.1579 … 0.1602 | 0 / 0 / 16 (from x/c 0.10 … 0.11) | 0 / 16 / 0 |
| ×2.0568 | 90000 | 0 | 0.230 / 0.0261 | 24/24 | 0.230 … 0.232 | 0.0259 … 0.0261 | 0 / 18 / 0 | 0 / 18 / 0 |
| ×2.0568 | 90000 | 2 | 0.424 / 0.0301 | 24/24 | 0.424 … 0.426 | 0.0299 … 0.0301 | 0 / 18 / 0 | 0 / 18 / 0 |
| ×2.0568 | 90000 | 4 | 0.740 / 0.0327 | 24/24 | 0.740 … 0.744 | 0.0326 … 0.0327 | 0 / 18 / 0 | 0 / 0 / 18 (from x/c 0.56 … 0.57) |
| ×2.0568 | 90000 | 6 | 0.981 / 0.0351 | 24/24 | 0.978 … 0.982 | 0.0351 … 0.0356 | 0 / 18 / 0 | 0 / 0 / 18 (from x/c 0.78 … 0.79) |
| ×2.0568 | 90000 | 8 | 1.004 / 0.0416 | 24/24 | 1.004 … 1.081 | 0.0391 … 0.0416 | 0 / 18 / 0 | 0 / 0 / 18 (from x/c 0.81 … 0.83) |

The ×1.5 section's rows are in the JSON (same layout).

#### Table S3. Converged points by setting, over the seven compared angles (`summary.convergence_by_setting_over_compared_angles`)

| Setting | Value | Converged, all cells | Converged, stored failed cells |
|---|---|---|---|
| route | pinned_adapter | 297/336 | 6/42 |
| route | direct_non_pinned | 880/1008 | 29/126 |
| panels | XFOIL default (PANE) | 297/336 | 6/42 |
| panels | 160 | 297/336 | 6/42 |
| panels | 200 | 298/336 | 11/42 |
| panels | 240 | 285/336 | 12/42 |
| max_iterations | 160 | 586/672 | 17/84 |
| max_iterations | 400 | 591/672 | 18/84 |
| schedule | stored_grid | 393/448 | 9/56 |
| schedule | rotor_grid | 398/448 | 14/56 |
| schedule | up_from_0_step_0p5 | 386/448 | 12/56 |

- Of the 7 stored failed cells, 2 did not converge in any of 24 attempts (×1.75 / Re 60000 / 6°; ×2.0568 / Re 90000 / 12°). The others converged in some attempts only (Table S1).
- Through the pinned route alone: no attempt converged at ×1.75 / Re 60000 / 8°; ×2.0568 / Re 60000 / 4°; ×2.0568 / Re 90000 / 10°. These converged only with a different panel count, which the pinned route does not offer.
- By setting (Table S3), converged points at the stored failed cells: 160 iterations 17/84, 400 iterations 18/84; panels 160 6/42, 200 11/42, 240 12/42; stored schedule 9/56, rotor schedule 14/56, 0.5° continuation 12/56. No setting recovers the failed cells as a group; which attempts converge changes from cell to cell.
- Where a failed cell did converge, the converged values agree closely between attempts (Table S1), and they are low-lift, high-drag solutions. The spread is in whether XFOIL converges, not in what it converges to. One poor stored cell is different: ×1.5 at Re 60 000, 12° has two solution branches (cl 0.74 … 1.34), so the stored value there is one of two.

### Boundary-layer evidence (direct runs only)

Skin-friction sign from XFOIL's `DUMP` files, converged points only. "Reattached" is a negative stretch that ends before the trailing edge (a bubble); "open" is negative skin friction up to the trailing edge.

- **Thickest section (×2.0568, 24.6 %) at Re 60 000:** in 95 of 95 converged direct solutions over 0…12° the upper surface has negative skin friction from x/c 0.10 … 0.36 to the trailing edge. This holds for every panel count, iteration limit and schedule. The poor lift and high drag stored for this section at Re 60 000 are therefore not a paneling, iteration or start-up artefact: the 2-D solution itself is separated over most of the upper surface (laminar separation without reattachment, free transition at n_crit 9).
- **Thickest section at Re 90 000:** the upper surface reattaches in 90 of 96 converged solutions (0…12°). At 4°, the point behind the earlier "+68 %", the lower surface has open separation in 18 of 18 solutions, from x/c 0.56 … 0.57. So that stored cell is converged and repeatable (Table S2), but it is not an attached-flow solution.
- **Reference section:** at Re 90 000 the lower surface is attached in 126 of 126 solutions and the upper surface has a bubble. At Re 60 000 and 0° the upper surface is open to the trailing edge in 18 of 18 solutions: the unmodified section is also at the edge of this method at that Reynolds number.
- **Cells that never converged:** there is no converged boundary layer to read, so nothing is said about the flow there. Non-convergence alone is not evidence of physical separation.

### Limits of these statements

- XFOIL couples a panel method with an integral boundary layer and an e^n transition model. It is credible for attached flow and for thin bubbles. With separation over a large part of the chord its lift and drag are not usable as data, and it does not model the unsteady wake of a stalled thick section.
- At Reynolds numbers below about 100 000 the result depends strongly on where transition occurs. All runs use free transition with n_crit 9 (smooth surface, quiet flow), as the declaration fixes it.  A printed surface in a rotor's own wake may transition earlier and behave differently. This was **not** varied here: it is a modelling assumption, not a numerical setting, and it is the largest open question for the thick sections at low Reynolds number.
- These are 2-D sections. The short thick zone between thin sections, rotation, the slot, the gaps and the hardware are not in them.

## 3. Rotor-level comparison: CT4's zone against the reference blade

### Method

- Existing route, unchanged: `pyfoldable.prototype.aero.run_point` → `solve_bem_rotor` (40 annuli over 33.0–161.8 mm, Prandtl tip loss, `signed_nonreversed` branch, ISA sea level). The kernel queries each annulus's polar at its own Reynolds and Mach number.
- Both blades have the reference chord, twist and camber line. The CT4 blade has `clevis.scaled_profile` with `clevis.zone_scale` between r = 62.2 and 127.8 mm (16 polar stations: the six control points, the quarter points of the three long blends, one mid point). The reference blade has scale-1 families at the same stations, so the two blades differ in the thickness scale only. Outside the zone both use the stored families (anchors at 33.0, 129.8, 147.0, 161.8 mm; the stored anchor at 100.6 mm lies inside the zone and is replaced).
- Zone polars: pinned route, the route's angle grid (−6…12°), one attempt per cell, a cell with any non-converged angle dropped whole, nothing repaired (`zone_polars.json`). Grid: Re 33000–200000 (12 levels of the route's set) × Mach 0, 0.15, 0.3; 2662 of 3606 cells of all 100 families are complete.
- Two choices were made after a first rotor run, and are stated for that reason: the zone's first and last station were regenerated with the grid starting at Re 25000, because the reference blade failed at 3000 RPM only where the root annuli blend toward the zone's first station; and the equal-thrust tolerance was tightened (section 6). No cell was repaired or retried.
- Grid, **exploratory**: 3000, 4000, 5000, 6000, 7000 RPM × J = 0, 0.1, 0.2, 0.3, 0.4. No motor, thrust requirement or maximum speed is declared; none was invented.
- Tiers, as in the existing route: fail-closed (`bounds="error"`) for J ≥ 0.2; for J = 0 and 0.1 only the clamp diagnostic exists (the root scan leaves the angle range), which is not fail-closed and counts a point only if no converged annulus state is clamped.

### Polar coverage

#### Table R0. Polar cells per zone station (`rotor_comparison.json`, `polar_coverage`)

| Blade | r [mm] | Chord [mm] | Scale | t/c [%] | Complete cells | Lowest complete Re at M 0 / 0.15 / 0.30 |
|---|---|---|---|---|---|---|
| reference | 62.2 | 34.6 | 1.000 | 12.0 | 35/39 | 25k / 25k / 25k |
| reference | 66.2 | 34.3 | 1.000 | 12.0 | 31/36 | 40k / 40k / 50k |
| reference | 70.2 | 33.8 | 1.000 | 12.0 | 30/36 | 40k / 40k / 33k |
| reference | 74.2 | 33.4 | 1.000 | 12.0 | 30/36 | 40k / 33k / 50k |
| reference | 78.2 | 32.9 | 1.000 | 12.0 | 31/36 | 40k / 33k / 50k |
| reference | 88.6 | 31.6 | 1.000 | 12.0 | 30/36 | 40k / 40k / 50k |
| reference | 99.0 | 30.4 | 1.000 | 12.0 | 30/36 | 40k / 50k / 50k |
| reference | 104.6 | 29.0 | 1.000 | 12.0 | 31/36 | 40k / 50k / 40k |
| reference | 107.9 | 28.3 | 1.000 | 12.0 | 31/36 | 40k / 40k / 50k |
| reference | 111.2 | 27.5 | 1.000 | 12.0 | 29/36 | 40k / 50k / 50k |
| reference | 114.5 | 26.7 | 1.000 | 12.0 | 31/36 | 40k / 50k / 33k |
| reference | 117.8 | 25.9 | 1.000 | 12.0 | 31/36 | 50k / 40k / 33k |
| reference | 120.3 | 25.3 | 1.000 | 12.0 | 29/36 | 50k / 50k / 33k |
| reference | 122.8 | 24.7 | 1.000 | 12.0 | 31/36 | 40k / 50k / 33k |
| reference | 125.3 | 24.1 | 1.000 | 12.0 | 30/36 | 50k / 50k / 33k |
| reference | 127.8 | 23.5 | 1.000 | 12.0 | 29/39 | 25k / 50k / 25k |
| CT4 | 62.2 | 34.6 | 1.000 | 12.0 | 35/39 | 25k / 25k / 25k |
| CT4 | 66.2 | 34.3 | 1.137 | 13.6 | 31/36 | 33k / 33k / 33k |
| CT4 | 70.2 | 33.8 | 1.469 | 17.6 | 30/36 | 33k / 50k / 40k |
| CT4 | 74.2 | 33.4 | 1.800 | 21.6 | 24/36 | 50k / 33k / 60k |
| CT4 | 78.2 | 32.9 | 1.938 | 23.2 | 19/36 | 33k / 33k / 33k |
| CT4 | 88.6 | 31.6 | 1.932 | 23.2 | 18/36 | 33k / 90k / 33k |
| CT4 | 99.0 | 30.4 | 1.927 | 23.1 | 20/36 | 33k / 90k / 60k |
| CT4 | 104.6 | 29.0 | 2.057 | 24.6 | 23/36 | 33k / 40k / 33k |
| CT4 | 107.9 | 28.3 | 2.017 | 24.2 | 23/36 | 33k / 33k / 40k |
| CT4 | 111.2 | 27.5 | 1.921 | 23.0 | 20/36 | 33k / 33k / 115k |
| CT4 | 114.5 | 26.7 | 1.825 | 21.9 | 26/36 | 33k / 33k / 33k |
| CT4 | 117.8 | 25.9 | 1.786 | 21.4 | 23/36 | 50k / 40k / 33k |
| CT4 | 120.3 | 25.3 | 1.671 | 20.0 | 25/36 | 33k / 50k / 90k |
| CT4 | 122.8 | 24.7 | 1.393 | 16.7 | 30/36 | 33k / 33k / 50k |
| CT4 | 125.3 | 24.1 | 1.115 | 13.4 | 32/36 | 33k / 33k / 33k |
| CT4 | 127.8 | 23.5 | 1.000 | 12.0 | 29/39 | 25k / 50k / 25k |

| Blade | Zone stations | Complete cells | Share | Stations with no complete cell |
|---|---|---|---|---|
| reference | 16 | 489/582 | 84 % | none |
| CT4 | 16 | 408/582 | 70 % | none |
| A_plane_aligned | 16 | 420/582 | 72 % | none |
| B_chord_110 | 16 | 427/582 | 73 % | none |
| B_chord_115 | 16 | 448/582 | 77 % | none |
| C_CT2-t60 | 16 | 401/582 | 69 % | none |
| C_CT2-t56 | 16 | 453/582 | 78 % | none |

- The reference stations keep 489 of 582 cells, CT4's stations 408 of 582. Of the 139 dropped cells of CT4's stations thicker than 20 %, 78 fail only at 6° or above, angles the zone does not reach at J ≥ 0.2 (Table R1b); the route's rule drops the whole cell.
- **How a dropped cell is handled by the route:** the family interpolates log-linearly in Reynolds number between the nearest complete cells on either side, silently. A query below the lowest or above the highest complete cell fails the rotor point (fail-closed). `rotor_compare.py` counts the bridged brackets of every solved point and lists them.
- Every solved point of every blade rests on some bridged bracket, the reference blade included (8…42 brackets per point). This is also true of the route's own stored schedule (2…67 brackets per usable point, `paired_reference_against_stored_schedule`). So † is on every number; the counts in the tables show how much.

### Equal RPM and advance ratio

#### Table R1. CT4 against the reference blade, same RPM and advance ratio (`rotor_comparison.json`, `deltas_against_reference`)

**fail-closed**

| Blade | RPM | J | Thrust / base [N] | ΔT [%] | Shaft power / base [W] | ΔP [%] (= ΔQ) | Torque / base [mN·m] | FM (J = 0) or η / base | Bridged zone brackets blade / base; widest Reynolds bridge |
|---|---|---|---|---|---|---|---|---|---|
| CT4 | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 10 at r/R=0.40475 failed: Requested reynolds 49835 is outside [50000, 200000]. |
| CT4 | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 14 at r/R=0.48275 failed: Requested reynolds 57153.8 is outside [90000, 185000]. |
| CT4 | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 14 at r/R=0.48275 failed: Requested reynolds 57984.8 is outside [90000, 185000]. |
| CT4 | 4000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 14 at r/R=0.48275 failed: Requested reynolds 75403.8 is outside [90000, 185000]. |
| CT4 | 4000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 14 at r/R=0.48275 failed: Requested reynolds 76205.1 is outside [90000, 185000]. |
| CT4 | 4000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 14 at r/R=0.48275 failed: Requested reynolds 77313 is outside [90000, 185000]. |
| CT4 | 5000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 23 at r/R=0.65825 failed: Requested reynolds 109883 is outside [115000, 200000]. |
| CT4 | 5000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 23 at r/R=0.65825 failed: Requested reynolds 110518 is outside [115000, 200000]. |
| CT4 | 5000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 23 at r/R=0.65825 failed: Requested reynolds 111400 is outside [115000, 200000]. |
| CT4 | 6000 | 0.2 | 8.26 / 8.39 | -1.5 † | 116.7 / 114.9 | +1.6 † | 185.8 / 182.8 | 0.467 / 0.482 | 21 / 9; ×2.80 / ×1.56 |
| CT4 | 6000 | 0.3 | 5.76 / 5.95 | -3.2 † | 97.3 / 96.8 | +0.6 † | 154.9 / 154.0 | 0.586 / 0.609 | 21 / 9; ×2.80 / ×1.56 |
| CT4 | 6000 | 0.4 | 2.91 / 3.06 | -4.8 † | 66.6 / 65.7 | +1.4 † | 106.0 / 104.5 | 0.578 / 0.615 | 21 / 8; ×2.80 / ×1.56 |
| CT4 | 7000 | 0.2 | 11.28 / 11.43 | -1.4 † | 182.8 / 181.0 | +1.0 † | 249.4 / 247.0 | 0.475 / 0.487 | 24 / 7; ×2.80 / ×1.56 |
| CT4 | 7000 | 0.3 | 7.94 / 8.10 | -1.9 † | 153.7 / 152.0 | +1.1 † | 209.7 / 207.4 | 0.597 / 0.616 | 23 / 7; ×2.80 / ×1.56 |
| CT4 | 7000 | 0.4 | 4.09 / 4.19 | -2.4 † | 105.9 / 103.2 | +2.6 † | 144.4 / 140.8 | 0.595 / 0.626 | 23 / 8; ×2.80 / ×1.56 |

**clamp diagnostic, not fail-closed**

| Blade | RPM | J | Thrust / base [N] | ΔT [%] | Shaft power / base [W] | ΔP [%] (= ΔQ) | Torque / base [mN·m] | FM (J = 0) or η / base | Bridged zone brackets blade / base; widest Reynolds bridge |
|---|---|---|---|---|---|---|---|---|---|
| CT4 | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| CT4 | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| CT4 | 4000 | 0 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| CT4 | 4000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| CT4 | 5000 | 0 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| CT4 | 5000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| CT4 | 6000 | 0 | 12.11 / 12.07 | +0.3 † | 129.5 / 125.4 | +3.2 † | 206.1 / 199.6 | 0.710 / 0.730 | 23 / 9; ×3.48 / ×1.56 |
| CT4 | 6000 | 0.1 | 10.41 / 10.42 | -0.2 † | 127.0 / 123.4 | +2.9 † | 202.1 / 196.4 | 0.271 / 0.279 | 23 / 9; ×3.48 / ×1.56 |
| CT4 | 7000 | 0 | 16.67 / 16.50 | +1.0 † | 205.3 / 198.7 | +3.3 † | 280.0 / 271.1 | 0.724 / 0.736 | 24 / 8; ×2.80 / ×1.56 |
| CT4 | 7000 | 0.1 | 14.26 / 14.23 | +0.2 † | 200.1 / 195.0 | +2.6 † | 273.0 / 266.1 | 0.275 / 0.281 | 24 / 8; ×2.80 / ×1.56 |

#### Table R1b. CT4 blade: state of the zone's annuli and the bridged polar brackets (`rows`)

| RPM | J | Tier | Coverage | Zone α [°] | Zone Re | Zone Mach | Bridged brackets | Widest bridge (family, Mach row, cells used) |
|---|---|---|---|---|---|---|---|---|
| 3000 | 0.2 | fail-closed | failed |  |  |  |  | Annulus 10 at r/R=0.40475 failed: Requested reynolds 49835 is outside [50000, 200000]. |
| 3000 | 0.3 | fail-closed | failed |  |  |  |  | Annulus 14 at r/R=0.48275 failed: Requested reynolds 57153.8 is outside [90000, 185000]. |
| 3000 | 0.4 | fail-closed | failed |  |  |  |  | Annulus 14 at r/R=0.48275 failed: Requested reynolds 57984.8 is outside [90000, 185000]. |
| 4000 | 0.2 | fail-closed | failed |  |  |  |  | Annulus 14 at r/R=0.48275 failed: Requested reynolds 75403.8 is outside [90000, 185000]. |
| 4000 | 0.3 | fail-closed | failed |  |  |  |  | Annulus 14 at r/R=0.48275 failed: Requested reynolds 76205.1 is outside [90000, 185000]. |
| 4000 | 0.4 | fail-closed | failed |  |  |  |  | Annulus 14 at r/R=0.48275 failed: Requested reynolds 77313 is outside [90000, 185000]. |
| 5000 | 0.2 | fail-closed | failed |  |  |  |  | Annulus 23 at r/R=0.65825 failed: Requested reynolds 109883 is outside [115000, 200000]. |
| 5000 | 0.3 | fail-closed | failed |  |  |  |  | Annulus 23 at r/R=0.65825 failed: Requested reynolds 110518 is outside [115000, 200000]. |
| 5000 | 0.4 | fail-closed | failed |  |  |  |  | Annulus 23 at r/R=0.65825 failed: Requested reynolds 111400 is outside [115000, 200000]. |
| 6000 | 0.2 | fail-closed | bridged | 1.8 … 4.9 | 95k … 132k | 0.12 … 0.23 | 21 in the zone, 26 in all | c29.0488_k2.0568 M0.15, Re 50k to 140k |
| 6000 | 0.3 | fail-closed | bridged | 0.6 … 3.2 | 97k … 133k | 0.12 … 0.23 | 21 in the zone, 25 in all | c29.0488_k2.0568 M0.15, Re 50k to 140k |
| 6000 | 0.4 | fail-closed | bridged | -0.6 … 1.2 | 99k … 134k | 0.12 … 0.23 | 21 in the zone, 24 in all | c29.0488_k2.0568 M0.15, Re 50k to 140k |
| 7000 | 0.2 | fail-closed | bridged | 1.8 … 4.7 | 111k … 154k | 0.14 … 0.27 | 24 in the zone, 26 in all | c32.8816_k1.9378 M0.15, Re 50k to 140k |
| 7000 | 0.3 | fail-closed | bridged | 0.6 … 3.0 | 113k … 155k | 0.14 … 0.27 | 23 in the zone, 24 in all | c32.8816_k1.9378 M0.15, Re 50k to 140k |
| 7000 | 0.4 | fail-closed | bridged | -0.7 … 1.1 | 116k … 156k | 0.14 … 0.27 | 23 in the zone, 24 in all | c32.8816_k1.9378 M0.15, Re 50k to 140k |
| 3000 | 0 | clamp diagnostic | clamped | 3.8 … 10.8 | 46k … 65k | 0.06 … 0.11 | 54 in the zone, 91 in all | c27.4648_k1.9213 M0.15, Re 33k to 115k |
| 3000 | 0.1 | clamp diagnostic | clamped | 2.9 … 9.1 | 47k … 66k | 0.06 … 0.11 | 54 in the zone, 89 in all | c27.4648_k1.9213 M0.15, Re 33k to 115k |
| 4000 | 0 | clamp diagnostic | clamped | 3.8 … 9.2 | 61k … 87k | 0.08 … 0.15 | 42 in the zone, 63 in all | c27.4648_k1.9213 M0.15, Re 33k to 115k |
| 4000 | 0.1 | clamp diagnostic | clamped | 2.9 … 7.5 | 62k … 87k | 0.08 … 0.15 | 42 in the zone, 63 in all | c27.4648_k1.9213 M0.15, Re 33k to 115k |
| 5000 | 0 | clamp diagnostic | clamped | 3.8 … 8.5 | 77k … 109k | 0.10 … 0.19 | 32 in the zone, 41 in all | c25.8808_k1.7857 M0.3, Re 33k to 115k |
| 5000 | 0.1 | clamp diagnostic | clamped | 2.9 … 6.8 | 78k … 109k | 0.10 … 0.19 | 30 in the zone, 39 in all | c25.8808_k1.7857 M0.3, Re 33k to 115k |
| 6000 | 0 | clamp diagnostic | bridged | 3.8 … 8.5 | 92k … 130k | 0.11 … 0.23 | 23 in the zone, 28 in all | c31.6336_k1.9324 M0.3, Re 33k to 115k |
| 6000 | 0.1 | clamp diagnostic | bridged | 2.9 … 6.7 | 93k … 131k | 0.12 … 0.23 | 23 in the zone, 28 in all | c31.6336_k1.9324 M0.3, Re 33k to 115k |
| 7000 | 0 | clamp diagnostic | bridged | 3.8 … 8.4 | 108k … 152k | 0.13 … 0.27 | 24 in the zone, 27 in all | c32.8816_k1.9378 M0.15, Re 50k to 140k |
| 7000 | 0.1 | clamp diagnostic | bridged | 2.9 … 6.7 | 109k … 153k | 0.14 … 0.27 | 24 in the zone, 27 in all | c32.8816_k1.9378 M0.15, Re 50k to 140k |

A clamped row is listed for its state only; it gives no rotor number. Every bridged bracket is in `rows[].bridged_cells`.

- **Fail-closed coverage:** the pair has totals at 6 of 15 points (6000, 7000 RPM). Not covered: 3000 RPM (CT4 only): J 0.2, J 0.3, J 0.4; 4000 RPM (CT4 only): J 0.2, J 0.3, J 0.4; 5000 RPM (CT4 only): J 0.2, J 0.3, J 0.4. No number is given for these.
  - Where only the CT4 blade fails, a thick station has no complete cell at the queried Reynolds number (first failing annulus and its data range in Table R1b). Below 6000 RPM the thick zone is outside the data the pinned route supplies.
  - At the covered points some thick stations are still evaluated between cells up to ×2.80 apart in Reynolds number (reference blade: ×1.56); see the last column of Table R1.
- **Where covered (fail-closed, 6000, 7000 RPM, J 0.2–0.4):** thrust -4.8 … -1.4 %, shaft power and torque +0.6 … +2.6 % at the same RPM. The zone's own thrust changes by -0.19 … -0.10 N and its shaft power by +0.6 … +2.7 W.
- **Clamp diagnostic, J = 0 and 0.1 (6000, 7000 RPM; not fail-closed):** thrust -0.2 … +1.0 %, shaft power +2.6 … +3.3 %. At lower speeds a converged state of the CT4 blade is clamped and no number is given.
- The paired reference reproduces the route's stored five-anchor schedule within -0.11 … +0.08 % in thrust and -0.11 … +0.01 % in power over the 24 points both solve (Table R2 in the appendix).

### Equal thrust

#### Table R4. Equal thrust at equal forward speed, `aero.rpm_for_thrust`, fail-closed (`equal_thrust`)

| Blade | V [m/s] | Reference RPM | Thrust [N] | RPM (against reference) | Shaft power [W] (against reference) | Power against CT4 [%] | Bridged zone brackets; widest Reynolds bridge |
|---|---|---|---|---|---|---|---|
| CT4 | 4 | 3000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (0/12 grid points usable) |
| CT4 | 6 | 4000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (1/12 grid points usable) |
| CT4 | 6 | 5000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (1/12 grid points usable) |
| CT4 | 8 | 5000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (4/12 grid points usable) |
| CT4 | 8 | 6000 | 7.41 | 6048 (+0.8 %) | 112.7 (+3.7 %) | – | 21; ×2.80 |
| CT4 | 10 | 6000 | 5.87 | 6057 (+0.9 %) | 100.1 (+4.2 %) | – | 21; ×2.80 |

#### Table R5. Equal static thrust, clamp diagnostic with own bisection, not fail-closed (`static_equal_thrust_clamp_diagnostic`)

| Blade | Reference RPM | Thrust [N] | RPM (against reference) | Shaft power [W] (against reference) | FM blade / reference | Power against CT4 [%] | Bridged zone brackets blade / reference |
|---|---|---|---|---|---|---|---|
| CT4 | 4000 | not covered |  |  |  |  | no usable bracket in 0.92-1.12 x reference RPM (0/11 grid points usable) |
| CT4 | 5000 | not covered |  |  |  |  | no usable bracket in 0.92-1.12 x reference RPM (3/11 grid points usable) |
| CT4 | 6000 | 12.07 | 5991 (-0.1 %) | 128.9 (+2.8 %) | 0.710 / 0.730 | – | 23 / 9 |

- **Forward flight, fail-closed** (`aero.rpm_for_thrust`, thrust matched to 0.0001 N): covered at 2 of 6 what-if points (reference speed 6000 RPM). There CT4 needs +0.8 … +0.9 % RPM and +3.7 … +4.2 % shaft power for the reference's thrust. At the other points the CT4 blade has no usable bracket; no number is given.
- **Static, clamp diagnostic with own bisection** (the route's equal-thrust function needs a forward speed; not fail-closed): covered at 1 of 3 points; -0.1 % RPM, +2.8 % shaft power.

### Next to the earlier figures

#### Table R3. CT4 against reference: total shaft power and its profile-drag part (`deltas_against_reference`)

| RPM | J | Tier | Δ total shaft power [%] | Δ profile power [%] | Δ profile power as % of reference total | Profile share of power, reference / CT4 | Bridged |
|---|---|---|---|---|---|---|---|
| 6000 | 0.2 | fail-closed | +1.6 | +19.1 | +3.1 | 16 % / 19 % | † |
| 6000 | 0.3 | fail-closed | +0.6 | +19.5 | +3.6 | 19 % / 22 % | † |
| 6000 | 0.4 | fail-closed | +1.4 | +17.6 | +4.9 | 28 % / 32 % | † |
| 7000 | 0.2 | fail-closed | +1.0 | +16.0 | +2.5 | 16 % / 18 % | † |
| 7000 | 0.3 | fail-closed | +1.1 | +16.7 | +3.0 | 18 % / 21 % | † |
| 7000 | 0.4 | fail-closed | +2.6 | +16.2 | +4.3 | 27 % / 30 % | † |
| 6000 | 0 | clamp diagnostic | +3.2 | +15.7 | +2.7 | 17 % / 19 % | † |
| 6000 | 0.1 | clamp diagnostic | +2.9 | +18.2 | +2.9 | 16 % / 19 % | † |
| 7000 | 0 | clamp diagnostic | +3.3 | +10.8 | +1.8 | 17 % / 18 % | † |
| 7000 | 0.1 | clamp diagnostic | +2.6 | +14.3 | +2.2 | 15 % / 17 % | † |

| Figure | Value | What it is |
|---|---|---|
| Earlier "+68 %" | +68 % (0.0195 → 0.0327) | drag coefficient of one 2-D section (thickest against reference) at 4°, Re 90 000, Mach 0.15; not a rotor quantity |
| Earlier "about 20 % profile power" | +20 % | strip estimate ∫ cd·c·r³ dr with one constant reference cd; one term of the power, without induced power, local angle, Reynolds or Mach; neither total rotor power nor a bound |
| This study: profile-drag part of the shaft power, CT4 against reference | +16.0 … +19.5 % | same term from the BEM's own annulus states, fail-closed points (6000, 7000 RPM); † all |
| This study: total shaft power at equal RPM and J | +0.6 … +2.6 % (thrust -4.8 … -1.4 %) | fail-closed points; † all |
| This study: total shaft power at equal thrust and speed | +3.7 … +4.2 % | 2 covered what-if points; † all |

The earlier strip estimate and the BEM's profile-drag term are the same kind of quantity and can be compared directly; the other rows answer different questions. The profile-drag part is 16–28 % of the reference's shaft power at the fail-closed points (Table R3), so a change of that part changes the total by that fraction of it; at equal RPM the thick zone also changes the thrust and with it the induced part.

### What this comparison cannot show

- Not modelled: CT1's 1.3 mm plate steps, root block, slot openings and hardware (CT1 cannot be ranked against CT4 here).
- Not modelled: CT4's slot openings, gaps, recess beside the cheeks, pin head and clip.
- Not modelled: three-dimensional flow between thick and thin sections.
- Not modelled: hub and the last 3.3 mm to the tip (outside the station span).
- It compares **smooth sections only**. CT1 keeps the reference section but puts 1.3 mm steps, a root block, slot openings and hardware in the flow; none of that is modelled, so this comparison **cannot rank the complete joints** CT1 and CT4.
- It says nothing below 6000 RPM for the CT4 blade (fail-closed), which is where the section results of section 2 are worst.
- Every rotor number rests on bridged polar cells and on 2-D solutions that are partly not attached (section 2). The differences found are small compared with these limits; their sign is more credible than their size.

## 4. Ways to reduce the thickness burden: quantified, not selected

Same route, same grid, same rules. Each option is a what-if section change; none was built as a solid, swept, weighed or strength-checked.

#### Table O0. Options in one view (`zone_variants.json`, `rotor_comparison.json`; detailed rows in Tables O3–O6 of the appendix)

| Option | Largest t/c [%] | Against CT4 [points] | Span with t/c > 20 % [mm] | Complete polar cells | Fail-closed points solved (J ≥ 0.2) | Equal RPM against CT4: points, ranges | Equal thrust against CT4: points, power | Equal thrust against reference: points, power |
|---|---|---|---|---|---|---|---|---|
| A_plane_aligned | 24.2 | -0.4 | 40.0 | 420/582 | 9/15 | 6: ΔT -0.2 … +1.8 %, ΔP -0.8 … +1.1 % | 2: -1.0 … -0.9 % | 4: +2.7 … +3.9 % |
| B_chord_110 | 22.0 | -2.6 | 37.2 | 427/582 | 12/15 | 6: ΔT +3.4 … +5.3 %, ΔP +2.3 … +5.1 % | 2: -1.5 … -1.4 % | 2: +2.1 … +2.7 % |
| B_chord_115 | 20.9 | -3.7 | 8.8 | 448/582 | 12/15 | 6: ΔT +4.6 … +7.0 %, ΔP +3.3 … +6.5 % | 2: -1.9 … -1.8 % | 5: +1.7 … +2.5 % |
| C_CT2-t60 | 22.8 | -1.9 | 47.2 | 401/582 | 6/15 | 6: ΔT -0.1 … +2.4 %, ΔP -0.5 … +2.0 % | 2: -0.9 … -0.7 % | 2: +2.8 … +3.4 % |
| C_CT2-t56 | 21.3 | -3.4 | 37.2 | 453/582 | 9/15 | 6: ΔT -0.5 … +2.0 %, ΔP -1.5 … +1.6 % | 2: -1.4 … -1.3 % | 4: +2.3 … +3.0 % |

"Equal thrust" columns: forward-flight what-if points, fail-closed. CT4 itself: 6/15 fail-closed points solved, 2 equal-thrust points, +3.7 … +4.2 % power against the reference.

#### Table O1. Geometry of the options (`zone_variants.json`) and their polar coverage (`rotor_comparison.json`)

| Blade | Knuckle [mm] | Zone chord [+%] | Largest scale | Largest t/c [%] | Against CT4 [points] | Largest thickness [mm] | Affected span [mm] | Span with t/c > 20 % [mm] | Span with t/c > 15 % [mm] | Complete polar cells |
|---|---|---|---|---|---|---|---|---|---|---|
| reference | – | 0 | 1.000 | 12.0 | -12.7 | 4.15 | 65.6 | 0.0 | 0.0 | 489/582 |
| CT4 | 6.5 | 0 | 2.057 | 24.6 | +0.0 | 7.64 | 65.6 | 48.0 | 56.4 | 408/582 |
| A_plane_aligned | 6.5 | 0 | 2.022 | 24.2 | -0.4 | 7.07 | 65.6 | 40.0 | 54.8 | 420/582 |
| B_chord_110 | 6.5 | 10 | 1.836 | 22.0 | -2.6 | 7.53 | 65.6 | 37.2 | 54.8 | 427/582 |
| B_chord_115 | 6.5 | 15 | 1.744 | 20.9 | -3.7 | 7.49 | 65.6 | 8.8 | 53.6 | 448/582 |
| C_CT2-t60 | 6.0 | 0 | 1.901 | 22.8 | -1.9 | 7.11 | 65.6 | 47.2 | 56.0 | 401/582 |
| C_CT2-t56 | 5.6 | 0 | 1.777 | 21.3 | -3.4 | 6.69 | 65.6 | 37.2 | 55.2 | 453/582 |

Drift of the section's middle off the hinge plane at CT4's stations (`variants.CT4.section_middle_off_plane_mm`): v = -20.8 mm: -0.364 mm, v = 0 mm: -0.021 mm, v = 5.6 mm: +0.056 mm, v = 18.8 mm: +0.239 mm.

#### Table O2. Strength context of the thinner knuckles, copied from the stored `candidates.json` (`strength_context_from_candidates_json`)

| Candidate | Knuckle [mm] | Tongue [mm] | Cheek [mm] | Cheek net section [mm²] | Tongue neck [mm²] | Cheek root, matched load [MPa] | Cheek bearing, matched load [MPa] | Tongue bearing, matched load [MPa] | Lowest hand row [RPM] |
|---|---|---|---|---|---|---|---|---|---|
| CT4 | 6.5 | 2.4 | 1.80 | 44.6 | 60.7 | 14.5 | 13.5 | 16.7 | bearing_tongue 6457 |
| CT2 | 6.5 | 3.0 | 1.50 | 33.1 | 74.3 | 19.6 | 16.0 | 13.3 | bearing_cheeks 6702 |
| CT2-t60 | 6.0 | 2.8 | 1.35 | 28.9 | 69.5 | 23.3 | 18.0 | 14.3 | bearing_cheeks 6464 |
| CT2-t56 | 5.6 | 2.6 | 1.25 | 26.3 | 64.7 | 26.4 | 19.7 | 15.4 | bearing_cheeks 6334 |

- **(a) Hinge plane aligned with the section's middle** (`A_plane_aligned`): the drift term of `zone_scale`'s `need()` removed at every station. The drift is 0.36 mm at v = -20.8 mm, 0.02 mm at v = 0 mm, 0.06 mm at v = 5.6 mm, 0.24 mm at v = 18.8 mm. Largest scale 2.057 → 2.022, largest thickness ratio -0.4 points: the thickest station is the one just past the hole, where the drift is small. The root station, where the drift is largest, gains more: scale 1.938 → 1.743, largest thickness 7.64 → 7.07 mm, span above 20 % 48.0 → 40.0 mm. No single flat plane removes the drift everywhere: this is an upper bound. Cost: a re-oriented hinge axis changes the fold path, the travel, the stop and the seating lever. To re-verify: fold sweep and clearance, seating, loads, hand rows, contact FE, specimen.
- **(b) Larger chord in the zone** (`B_chord_110`, `B_chord_115`): the same 6.5 mm knuckle in a chord 10 % / 15 % larger. Largest thickness ratio -2.6 / -3.7 points; the span above 20 % shrinks from 48.0 to 37.2 / 8.8 mm. Reynolds number rises with the chord. Cost: a new planform (no longer the reference blade), more area and mass at the joint, wider cheeks and tongue, changed edge distances and therefore fold travel and folded size. To re-verify: everything in the joint study (frame, sweep, travel, mass, loads, strength, FE) and the rotor itself, since thrust at a given RPM changes.
- **(c) Thinner knuckle** (`C_CT2-t60`, `C_CT2-t56`, the stored candidates CT2-t60 and CT2-t56): 6.0 / 5.6 mm instead of 6.5 mm. They are CT2 derivatives, not CT4 derivatives: their stack is split differently and their rim does not thin, so their zone is not simply a thinner CT4 zone (Table O1). Strength cost in the stored record (Table O2, screening estimates, exploratory material): cheek net section 44.6 mm² (CT4) against 28.9 / 26.3 mm²; cheek-root stress under the matched load 14.5 MPa against 23.3 / 26.4 MPa. CT4 exists because the contact FE showed the cheek skin carrying the peak; a thinner knuckle gives that back. CT2-t60's stored fold sweep also has an unresolved blocked pose at 90°. To re-verify: contact FE of cheeks and root, fold sweep, seating, specimen pull.

**Reading.**

- Equal thrust is the fair measure (a larger chord gives more thrust at the same RPM). Where an option and CT4 are both covered (10 forward-flight rows over all options, Table O5; 5 static clamp-diagnostic rows, Table O6), the option needs -1.9 … -0.7 % shaft power against CT4: less in every row. CT4's own penalty against the reference at those forward-flight points is +3.7 … +4.2 %. So the options recover part of a penalty that is itself a few percent of shaft power.
- 4 of the 5 options (A_plane_aligned, B_chord_110, B_chord_115, C_CT2-t56) are solved fail-closed at more points than CT4, at lower speeds (Table O0). That shows the pinned route finds complete polars for the thinner sections at lower Reynolds numbers. It does not show how much better the rotor is there: CT4 has no number at those speeds to compare with.
- All of these numbers rest on bridged cells and on 2-D solutions that are partly not attached. A difference of one or two percent of shaft power between smooth-section variants supports a direction (thinner costs less) more than a size.
- Each option has a geometric or structural cost that is not evaluated here. On these numbers alone none shows an improvement large enough to justify a new revision. CT4 stays the baseline.

## 5. What could not be established

- Any fail-closed rotor number for the CT4 blade below 6000 RPM: the pinned route supplies no complete polar cell there for some thick station (Table R1b names the station and the available Reynolds range). Missing: polars of the thick sections that converge over the whole -6…12° grid at those Reynolds numbers, or a declared and reviewed change of the route's cell rule or angle grid.
- Whether the real thick sections separate at low Reynolds number. The 2-D solutions do (section 2), with free transition at n_crit 9. Missing: a declared transition assumption for a printed blade in rotor flow, or a measurement.
- The flow at the cells that never converged (×1.75 / Re 60000 / 6°; ×2.0568 / Re 90000 / 12°).
- A panel-count study through the pinned route: the adapter has no such option. It was done with a labelled direct driver instead.
- Static and J = 0.1 results on the fail-closed tier: the route's angle grid ends at 12° and the root scan starts above it. Only the clamp diagnostic exists there.
- A ranking of CT1 against CT4, the effect of the slot, steps, gaps and hardware, and any three-dimensional effect of a short thick zone.
- A motor match, a thrust margin or a maximum speed: none is declared.

## 6. Observations on the existing code and stored results

- `aero_zone.py` says its Reynolds numbers are those "the joint station sees near the 6000 rpm reference case". Without induction the joint station (r = 99 mm) is at Re 129422 at 6000 RPM, above the highest Reynolds number of the stored set, and at Re 64711 at 3000 RPM (Table E1). The stored Re 60000 cells therefore correspond to a speed below 3000 RPM at that station, not to "below roughly 4000 RPM" as the stored README reads.
- `aero_zone.json` keeps points that follow a non-converged angle in the same XFOIL session (thickest section, Re 60 000: 6…12° after the failed 4°). Those points start from an unfinished boundary layer; at 6° the attempts here span cl 0.144 … 0.275.
- The stored README calls the 20 % strip estimate "a rough bound on one term". It is not a bound: it uses one cd per thickness at 4° and Re 90 000 for all radii, and the thick sections' drag is higher and partly unavailable at lower Reynolds numbers.
- `PolarFamily` bridges a dropped cell by interpolating between its neighbours without any flag, and `aero.usable` does not see it. For the reference families this is the documented intent (a dense grid so that an isolated failed cell leaves a neighbour); for thick sections several adjacent cells drop and a bracket can span a wide Reynolds range (Table R1b).
- `aero.equal_thrust` uses `rpm_for_thrust`'s default thrust tolerance of 0.01 N. At the lowest-thrust what-if point this is 0.6 % of the thrust (1.75 N), the size of the differences in section 3; a tighter tolerance was passed here.
- The route drops a whole cell when any of the ten angles fails. 78 of the 139 dropped cells of CT4's thick stations fail only at 6° or above (`zone_polars.json`, `failures`), so converged low-angle points are discarded with them. This is the route's declared rule, noted here because it sets the coverage of section 3.
- `candidates.json` has no top-level `matched_load` or `reference_design_sha256` (`study.py` writes them only when run without names).

## 7. Reproduce

From the repository root, with the pinned XFOIL bundle at `~/pyf-work/xfoil/preflight` (Linux x86_64):

```bash
./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/xfoil_sensitivity.py   # 192 XFOIL sessions, about 4 minutes on 5 workers
./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/zone_blades.py         # geometry
./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/rotor_polars.py        # about 3600 XFOIL sessions, about 40 minutes on 5 workers; keeps families already in zone_polars.json
./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/rotor_compare.py       # BEM, a few minutes
./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/write_notes.py         # this file
```

## Appendix: paired reference check, detailed rows of the options, Reynolds envelope

#### Table R2. Paired reference against the route's stored five-anchor schedule (`rotor_comparison.json`, `paired_reference_against_stored_schedule`)

| RPM | J | Tier | Both usable | ΔT [%] | ΔP [%] | Bridged brackets, stored schedule / paired schedule |
|---|---|---|---|---|---|---|
| 3000 | 0 | clamp diagnostic | no | – | – | 69 / 43 |
| 3000 | 0.1 | clamp diagnostic | yes | +0.08 | -0.01 | 66 / 41 |
| 3000 | 0.2 | fail-closed | yes | +0.07 | +0.01 | 67 / 42 |
| 3000 | 0.3 | fail-closed | yes | -0.01 | -0.02 | 65 / 41 |
| 3000 | 0.4 | fail-closed | yes | -0.01 | -0.05 | 64 / 40 |
| 4000 | 0 | clamp diagnostic | yes | -0.03 | -0.09 | 40 / 29 |
| 4000 | 0.1 | clamp diagnostic | yes | -0.01 | -0.06 | 40 / 29 |
| 4000 | 0.2 | fail-closed | yes | -0.00 | -0.05 | 38 / 27 |
| 4000 | 0.3 | fail-closed | yes | +0.05 | +0.00 | 34 / 25 |
| 4000 | 0.4 | fail-closed | yes | +0.02 | -0.02 | 32 / 26 |
| 5000 | 0 | clamp diagnostic | yes | -0.04 | -0.08 | 11 / 19 |
| 5000 | 0.1 | clamp diagnostic | yes | -0.03 | -0.06 | 11 / 19 |
| 5000 | 0.2 | fail-closed | yes | -0.02 | -0.05 | 9 / 20 |
| 5000 | 0.3 | fail-closed | yes | -0.01 | -0.04 | 8 / 20 |
| 5000 | 0.4 | fail-closed | yes | -0.11 | -0.11 | 7 / 20 |
| 6000 | 0 | clamp diagnostic | yes | -0.04 | -0.08 | 5 / 14 |
| 6000 | 0.1 | clamp diagnostic | yes | -0.03 | -0.06 | 5 / 14 |
| 6000 | 0.2 | fail-closed | yes | -0.02 | -0.06 | 5 / 14 |
| 6000 | 0.3 | fail-closed | yes | -0.02 | -0.05 | 4 / 13 |
| 6000 | 0.4 | fail-closed | yes | -0.11 | -0.11 | 3 / 11 |
| 7000 | 0 | clamp diagnostic | yes | -0.04 | -0.08 | 4 / 11 |
| 7000 | 0.1 | clamp diagnostic | yes | -0.03 | -0.06 | 4 / 11 |
| 7000 | 0.2 | fail-closed | yes | -0.02 | -0.06 | 3 / 9 |
| 7000 | 0.3 | fail-closed | yes | -0.02 | -0.06 | 2 / 8 |
| 7000 | 0.4 | fail-closed | yes | -0.06 | -0.09 | 2 / 9 |

#### Table O3. Options against the reference blade, same RPM and advance ratio (`deltas_against_reference`)

**fail-closed**

| Blade | RPM | J | Thrust / base [N] | ΔT [%] | Shaft power / base [W] | ΔP [%] (= ΔQ) | Torque / base [mN·m] | FM (J = 0) or η / base | Bridged zone brackets blade / base; widest Reynolds bridge |
|---|---|---|---|---|---|---|---|---|---|
| A_plane_aligned | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 54949.9 is outside [75000, 200000]. |
| A_plane_aligned | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 55582.9 is outside [75000, 200000]. |
| A_plane_aligned | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 56457.1 is outside [75000, 200000]. |
| A_plane_aligned | 4000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 73266.6 is outside [75000, 200000]. |
| A_plane_aligned | 4000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 74110.5 is outside [75000, 200000]. |
| A_plane_aligned | 4000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 17 at r/R=0.54125 failed: Requested reynolds 83051.8 is outside [90000, 200000]. |
| A_plane_aligned | 5000 | 0.2 | 5.80 / 5.79 | +0.1 † | 69.4 / 67.2 | +3.2 † | 132.5 / 128.3 | 0.460 / 0.474 | 16 / 12; ×3.50 / ×1.56 |
| A_plane_aligned | 5000 | 0.3 | 3.99 / 4.11 | -2.8 † | 57.2 / 56.7 | +0.9 † | 109.3 / 108.3 | 0.575 / 0.598 | 16 / 12; ×3.50 / ×1.56 |
| A_plane_aligned | 5000 | 0.4 | 1.95 / 2.07 | -5.8 † | 38.4 / 38.2 | +0.5 † | 73.4 / 73.0 | 0.559 / 0.596 | 18 / 13; ×3.50 / ×1.56 |
| A_plane_aligned | 6000 | 0.2 | 8.41 / 8.39 | +0.2 † | 118.0 / 114.9 | +2.8 † | 187.9 / 182.8 | 0.470 / 0.482 | 24 / 9; ×3.50 / ×1.56 |
| A_plane_aligned | 6000 | 0.3 | 5.82 / 5.95 | -2.1 † | 97.6 / 96.8 | +0.9 † | 155.3 / 154.0 | 0.591 / 0.609 | 24 / 9; ×3.50 / ×1.56 |
| A_plane_aligned | 6000 | 0.4 | 2.93 / 3.06 | -4.1 † | 66.3 / 65.7 | +0.9 † | 105.4 / 104.5 | 0.585 / 0.615 | 24 / 8; ×3.50 / ×1.56 |
| A_plane_aligned | 7000 | 0.2 | 11.40 / 11.43 | -0.3 † | 184.3 / 181.0 | +1.8 † | 251.5 / 247.0 | 0.477 / 0.487 | 26 / 7; ×1.89 / ×1.56 |
| A_plane_aligned | 7000 | 0.3 | 7.97 / 8.10 | -1.6 † | 153.6 / 152.0 | +1.0 † | 209.5 / 207.4 | 0.600 / 0.616 | 26 / 7; ×1.89 / ×1.56 |
| A_plane_aligned | 7000 | 0.4 | 4.08 / 4.19 | -2.6 † | 105.0 / 103.2 | +1.8 † | 143.3 / 140.8 | 0.599 / 0.626 | 26 / 8; ×1.89 / ×1.56 |
| B_chord_110 | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 9 at r/R=0.38525 failed: Requested reynolds 47894.2 is outside [50000, 185000]. |
| B_chord_110 | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 9 at r/R=0.38525 failed: Requested reynolds 48683.4 is outside [50000, 185000]. |
| B_chord_110 | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 9 at r/R=0.38525 failed: Requested reynolds 49767.2 is outside [50000, 185000]. |
| B_chord_110 | 4000 | 0.2 | 3.79 / 3.66 | +3.6 † | 37.4 / 34.9 | +7.2 † | 89.3 / 83.3 | 0.446 / 0.462 | 7 / 8; ×2.88 / ×1.82 |
| B_chord_110 | 4000 | 0.3 | 2.60 / 2.56 | +1.4 † | 30.8 / 29.3 | +5.2 † | 73.6 / 70.0 | 0.556 / 0.577 | 6 / 8; ×2.88 / ×1.82 |
| B_chord_110 | 4000 | 0.4 | 1.24 / 1.23 | +1.1 † | 20.5 / 19.3 | +6.3 † | 49.0 / 46.1 | 0.534 / 0.561 | 6 / 9; ×2.88 / ×1.82 |
| B_chord_110 | 5000 | 0.2 | 6.02 / 5.79 | +3.9 † | 71.8 / 67.2 | +6.9 † | 137.2 / 128.3 | 0.461 / 0.474 | 12 / 12; ×3.48 / ×1.56 |
| B_chord_110 | 5000 | 0.3 | 4.13 / 4.11 | +0.6 † | 58.7 / 56.7 | +3.6 † | 112.2 / 108.3 | 0.580 / 0.598 | 12 / 12; ×1.53 / ×1.56 |
| B_chord_110 | 5000 | 0.4 | 2.06 / 2.07 | -0.5 † | 39.7 / 38.2 | +3.7 † | 75.7 / 73.0 | 0.572 / 0.596 | 13 / 13; ×1.53 / ×1.56 |
| B_chord_110 | 6000 | 0.2 | 8.70 / 8.39 | +3.8 † | 122.5 / 114.9 | +6.6 † | 195.0 / 182.8 | 0.469 / 0.482 | 16 / 9; ×1.50 / ×1.56 |
| B_chord_110 | 6000 | 0.3 | 5.99 / 5.95 | +0.8 † | 100.2 / 96.8 | +3.6 † | 159.5 / 154.0 | 0.592 / 0.609 | 17 / 9; ×1.50 / ×1.56 |
| B_chord_110 | 6000 | 0.4 | 3.06 / 3.06 | -0.0 † | 68.2 / 65.7 | +3.9 † | 108.6 / 104.5 | 0.592 / 0.615 | 18 / 8; ×1.50 / ×1.56 |
| B_chord_110 | 7000 | 0.2 | 11.83 / 11.43 | +3.5 † | 192.2 / 181.0 | +6.2 † | 262.2 / 247.0 | 0.474 / 0.487 | 24 / 7; ×1.50 / ×1.56 |
| B_chord_110 | 7000 | 0.3 | 8.21 / 8.10 | +1.4 † | 158.1 / 152.0 | +4.0 † | 215.7 / 207.4 | 0.600 / 0.616 | 26 / 7; ×1.50 / ×1.56 |
| B_chord_110 | 7000 | 0.4 | 4.25 / 4.19 | +1.3 † | 108.3 / 103.2 | +4.9 † | 147.7 / 140.8 | 0.605 / 0.626 | 27 / 8; ×1.50 / ×1.56 |
| B_chord_115 | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 17 at r/R=0.54125 failed: Requested reynolds 70209.5 is outside [75000, 200000]. |
| B_chord_115 | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 17 at r/R=0.54125 failed: Requested reynolds 70805.7 is outside [75000, 200000]. |
| B_chord_115 | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 17 at r/R=0.54125 failed: Requested reynolds 71632.1 is outside [75000, 200000]. |
| B_chord_115 | 4000 | 0.2 | 3.85 / 3.66 | +5.1 † | 37.8 / 34.9 | +8.3 † | 90.2 / 83.3 | 0.448 / 0.462 | 10 / 8; ×1.82 / ×1.82 |
| B_chord_115 | 4000 | 0.3 | 2.69 / 2.56 | +5.0 † | 31.7 / 29.3 | +8.1 † | 75.6 / 70.0 | 0.560 / 0.577 | 9 / 8; ×1.82 / ×1.82 |
| B_chord_115 | 4000 | 0.4 | 1.29 / 1.23 | +5.2 † | 21.0 / 19.3 | +8.7 † | 50.1 / 46.1 | 0.543 / 0.561 | 10 / 9; ×1.82 / ×1.82 |
| B_chord_115 | 5000 | 0.2 | 6.08 / 5.79 | +5.0 † | 72.5 / 67.2 | +7.9 † | 138.5 / 128.3 | 0.462 / 0.474 | 13 / 12; ×1.53 / ×1.56 |
| B_chord_115 | 5000 | 0.3 | 4.22 / 4.11 | +2.8 † | 59.8 / 56.7 | +5.5 † | 114.2 / 108.3 | 0.582 / 0.598 | 13 / 12; ×1.53 / ×1.56 |
| B_chord_115 | 5000 | 0.4 | 2.12 / 2.07 | +2.1 † | 40.3 / 38.2 | +5.4 † | 77.0 / 73.0 | 0.578 / 0.596 | 13 / 13; ×1.53 / ×1.56 |
| B_chord_115 | 6000 | 0.2 | 8.80 / 8.39 | +4.9 † | 123.7 / 114.9 | +7.7 † | 196.9 / 182.8 | 0.470 / 0.482 | 23 / 9; ×1.56 / ×1.56 |
| B_chord_115 | 6000 | 0.3 | 6.08 / 5.95 | +2.2 † | 101.4 / 96.8 | +4.8 † | 161.3 / 154.0 | 0.594 / 0.609 | 23 / 9; ×1.56 / ×1.56 |
| B_chord_115 | 6000 | 0.4 | 3.12 / 3.06 | +1.9 † | 69.0 / 65.7 | +5.1 † | 109.8 / 104.5 | 0.596 / 0.615 | 24 / 8; ×1.56 / ×1.56 |
| B_chord_115 | 7000 | 0.2 | 11.99 / 11.43 | +4.9 † | 194.8 / 181.0 | +7.6 † | 265.8 / 247.0 | 0.474 / 0.487 | 19 / 7; ×1.53 / ×1.56 |
| B_chord_115 | 7000 | 0.3 | 8.31 / 8.10 | +2.6 † | 159.6 / 152.0 | +5.0 † | 217.8 / 207.4 | 0.601 / 0.616 | 19 / 7; ×1.53 / ×1.56 |
| B_chord_115 | 7000 | 0.4 | 4.32 / 4.19 | +3.0 † | 109.3 / 103.2 | +6.0 † | 149.2 / 140.8 | 0.608 / 0.626 | 17 / 8; ×1.50 / ×1.56 |
| C_CT2-t60 | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 12 at r/R=0.44375 failed: Requested reynolds 53295.8 is outside [75000, 200000]. |
| C_CT2-t60 | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 12 at r/R=0.44375 failed: Requested reynolds 53963.4 is outside [75000, 200000]. |
| C_CT2-t60 | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 12 at r/R=0.44375 failed: Requested reynolds 54884.3 is outside [75000, 200000]. |
| C_CT2-t60 | 4000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 12 at r/R=0.44375 failed: Requested reynolds 71061.1 is outside [75000, 200000]. |
| C_CT2-t60 | 4000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 12 at r/R=0.44375 failed: Requested reynolds 71951.1 is outside [75000, 200000]. |
| C_CT2-t60 | 4000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 12 at r/R=0.44375 failed: Requested reynolds 73179.1 is outside [75000, 200000]. |
| C_CT2-t60 | 5000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 20 at r/R=0.59975 failed: Requested reynolds 108470 is outside [115000, 200000]. |
| C_CT2-t60 | 5000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 20 at r/R=0.59975 failed: Requested reynolds 109223 is outside [115000, 200000]. |
| C_CT2-t60 | 5000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 20 at r/R=0.59975 failed: Requested reynolds 110268 is outside [115000, 200000]. |
| C_CT2-t60 | 6000 | 0.2 | 8.46 / 8.39 | +0.9 † | 119.1 / 114.9 | +3.7 † | 189.5 / 182.8 | 0.469 / 0.482 | 19 / 9; ×2.58 / ×1.56 |
| C_CT2-t60 | 6000 | 0.3 | 5.82 / 5.95 | -2.1 † | 97.8 / 96.8 | +1.1 † | 155.7 / 154.0 | 0.590 / 0.609 | 19 / 9; ×2.58 / ×1.56 |
| C_CT2-t60 | 6000 | 0.4 | 2.93 / 3.06 | -4.1 † | 66.4 / 65.7 | +1.1 † | 105.7 / 104.5 | 0.583 / 0.615 | 19 / 8; ×2.58 / ×1.56 |
| C_CT2-t60 | 7000 | 0.2 | 11.50 / 11.43 | +0.5 † | 186.4 / 181.0 | +2.9 † | 254.2 / 247.0 | 0.475 / 0.487 | 19 / 7; ×2.58 / ×1.56 |
| C_CT2-t60 | 7000 | 0.3 | 7.99 / 8.10 | -1.3 † | 154.3 / 152.0 | +1.5 † | 210.5 / 207.4 | 0.599 / 0.616 | 19 / 7; ×2.58 / ×1.56 |
| C_CT2-t60 | 7000 | 0.4 | 4.09 / 4.19 | -2.5 † | 105.3 / 103.2 | +2.1 † | 143.7 / 140.8 | 0.598 / 0.626 | 22 / 8; ×2.58 / ×1.56 |
| C_CT2-t56 | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 54949.9 is outside [75000, 200000]. |
| C_CT2-t56 | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 55582.9 is outside [75000, 200000]. |
| C_CT2-t56 | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 56457.1 is outside [75000, 200000]. |
| C_CT2-t56 | 4000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 73266.6 is outside [75000, 200000]. |
| C_CT2-t56 | 4000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 13 at r/R=0.46325 failed: Requested reynolds 74110.5 is outside [75000, 200000]. |
| C_CT2-t56 | 4000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base bridged: Annulus 27 at r/R=0.73625 failed: Requested reynolds 88383.6 is outside [90000, 170000]. |
| C_CT2-t56 | 5000 | 0.2 | 5.79 / 5.79 | +0.0 † | 68.8 / 67.2 | +2.3 † | 131.3 / 128.3 | 0.464 / 0.474 | 14 / 12; ×2.88 / ×1.56 |
| C_CT2-t56 | 5000 | 0.3 | 4.03 / 4.11 | -1.9 † | 57.3 / 56.7 | +1.0 † | 109.4 / 108.3 | 0.581 / 0.598 | 14 / 12; ×2.88 / ×1.56 |
| C_CT2-t56 | 5000 | 0.4 | 2.01 / 2.07 | -3.2 † | 38.8 / 38.2 | +1.4 † | 74.1 / 73.0 | 0.569 / 0.596 | 14 / 13; ×2.88 / ×1.56 |
| C_CT2-t56 | 6000 | 0.2 | 8.41 / 8.39 | +0.3 † | 117.6 / 114.9 | +2.4 † | 187.2 / 182.8 | 0.472 / 0.482 | 9 / 9; ×1.56 / ×1.56 |
| C_CT2-t56 | 6000 | 0.3 | 5.81 / 5.95 | -2.3 † | 97.0 / 96.8 | +0.3 † | 154.4 / 154.0 | 0.594 / 0.609 | 9 / 9; ×1.56 / ×1.56 |
| C_CT2-t56 | 6000 | 0.4 | 2.95 / 3.06 | -3.6 † | 66.1 / 65.7 | +0.7 † | 105.2 / 104.5 | 0.589 / 0.615 | 9 / 8; ×1.56 / ×1.56 |
| C_CT2-t56 | 7000 | 0.2 | 11.51 / 11.43 | +0.6 † | 185.7 / 181.0 | +2.6 † | 253.4 / 247.0 | 0.477 / 0.487 | 9 / 7; ×1.56 / ×1.56 |
| C_CT2-t56 | 7000 | 0.3 | 7.95 / 8.10 | -1.8 † | 152.7 / 152.0 | +0.5 † | 208.3 / 207.4 | 0.602 / 0.616 | 8 / 7; ×1.56 / ×1.56 |
| C_CT2-t56 | 7000 | 0.4 | 4.07 / 4.19 | -2.9 † | 104.3 / 103.2 | +1.1 † | 142.2 / 140.8 | 0.602 / 0.626 | 8 / 8; ×1.56 / ×1.56 |

**clamp diagnostic, not fail-closed**

| Blade | RPM | J | Thrust / base [N] | ΔT [%] | Shaft power / base [W] | ΔP [%] (= ΔQ) | Torque / base [mN·m] | FM (J = 0) or η / base | Bridged zone brackets blade / base; widest Reynolds bridge |
|---|---|---|---|---|---|---|---|---|---|
| A_plane_aligned | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| A_plane_aligned | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| A_plane_aligned | 4000 | 0 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| A_plane_aligned | 4000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| A_plane_aligned | 5000 | 0 | 8.35 / 8.35 | -0.0 † | 75.2 / 73.1 | +2.8 † | 143.5 / 139.7 | 0.701 / 0.720 | 16 / 10; ×3.50 / ×1.56 |
| A_plane_aligned | 5000 | 0.1 | 7.22 / 7.21 | +0.1 † | 74.4 / 72.1 | +3.1 † | 142.0 / 137.7 | 0.267 / 0.275 | 16 / 10; ×3.50 / ×1.56 |
| A_plane_aligned | 6000 | 0 | 12.16 / 12.07 | +0.7 † | 129.0 / 125.4 | +2.9 † | 205.3 / 199.6 | 0.717 / 0.730 | 25 / 9; ×3.50 / ×1.56 |
| A_plane_aligned | 6000 | 0.1 | 10.48 / 10.42 | +0.5 † | 126.9 / 123.4 | +2.8 † | 202.0 / 196.4 | 0.273 / 0.279 | 25 / 9; ×3.50 / ×1.56 |
| A_plane_aligned | 7000 | 0 | 16.65 / 16.50 | +0.9 † | 203.9 / 198.7 | +2.6 † | 278.1 / 271.1 | 0.728 / 0.736 | 24 / 8; ×1.89 / ×1.56 |
| A_plane_aligned | 7000 | 0.1 | 14.28 / 14.23 | +0.3 † | 199.4 / 195.0 | +2.2 † | 272.0 / 266.1 | 0.276 / 0.281 | 24 / 8; ×1.89 / ×1.56 |
| B_chord_110 | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| B_chord_110 | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| B_chord_110 | 4000 | 0 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| B_chord_110 | 4000 | 0.1 | 4.75 / 4.59 | +3.3 † | 40.2 / 37.5 | +7.1 † | 96.0 / 89.6 | 0.260 / 0.269 | 7 / 8; ×2.88 / ×1.82 |
| B_chord_110 | 5000 | 0 | 8.65 / 8.35 | +3.7 † | 78.2 / 73.1 | +7.0 † | 149.4 / 139.7 | 0.711 / 0.720 | 11 / 10; ×3.48 / ×1.56 |
| B_chord_110 | 5000 | 0.1 | 7.51 / 7.21 | +4.2 † | 77.5 / 72.1 | +7.5 † | 148.1 / 137.7 | 0.267 / 0.275 | 12 / 10; ×3.48 / ×1.56 |
| B_chord_110 | 6000 | 0 | 12.52 / 12.07 | +3.8 † | 133.9 / 125.4 | +6.7 † | 213.0 / 199.6 | 0.723 / 0.730 | 16 / 9; ×1.50 / ×1.56 |
| B_chord_110 | 6000 | 0.1 | 10.85 / 10.42 | +4.1 † | 132.3 / 123.4 | +7.2 † | 210.6 / 196.4 | 0.271 / 0.279 | 16 / 9; ×1.50 / ×1.56 |
| B_chord_110 | 7000 | 0 | 17.11 / 16.50 | +3.7 † | 211.4 / 198.7 | +6.4 † | 288.3 / 271.1 | 0.731 / 0.736 | 24 / 8; ×1.50 / ×1.56 |
| B_chord_110 | 7000 | 0.1 | 14.77 / 14.23 | +3.8 † | 207.9 / 195.0 | +6.6 † | 283.6 / 266.1 | 0.274 / 0.281 | 24 / 8; ×1.50 / ×1.56 |
| B_chord_115 | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| B_chord_115 | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| B_chord_115 | 4000 | 0 | 5.57 / 5.33 | +4.5 † | 41.2 / 38.0 | +8.4 † | 98.4 / 90.8 | 0.695 / 0.705 | 10 / 8; ×1.82 / ×1.82 |
| B_chord_115 | 4000 | 0.1 | 4.81 / 4.59 | +4.7 † | 40.7 / 37.5 | +8.3 † | 97.1 / 89.6 | 0.260 / 0.269 | 10 / 8; ×1.82 / ×1.82 |
| B_chord_115 | 5000 | 0 | 8.76 / 8.35 | +4.9 † | 79.2 / 73.1 | +8.4 † | 151.4 / 139.7 | 0.714 / 0.720 | 12 / 10; ×1.53 / ×1.56 |
| B_chord_115 | 5000 | 0.1 | 7.58 / 7.21 | +5.2 † | 78.2 / 72.1 | +8.5 † | 149.4 / 137.7 | 0.267 / 0.275 | 13 / 10; ×1.53 / ×1.56 |
| B_chord_115 | 6000 | 0 | 12.67 / 12.07 | +5.0 † | 135.8 / 125.4 | +8.3 † | 216.1 / 199.6 | 0.725 / 0.730 | 22 / 9; ×1.56 / ×1.56 |
| B_chord_115 | 6000 | 0.1 | 10.98 / 10.42 | +5.3 † | 134.0 / 123.4 | +8.6 † | 213.2 / 196.4 | 0.270 / 0.279 | 23 / 9; ×1.56 / ×1.56 |
| B_chord_115 | 7000 | 0 | 17.32 / 16.50 | +5.0 † | 214.6 / 198.7 | +8.0 † | 292.7 / 271.1 | 0.733 / 0.736 | 20 / 8; ×1.53 / ×1.56 |
| B_chord_115 | 7000 | 0.1 | 14.97 / 14.23 | +5.2 † | 211.3 / 195.0 | +8.3 † | 288.2 / 266.1 | 0.273 / 0.281 | 20 / 8; ×1.53 / ×1.56 |
| C_CT2-t60 | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t60 | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| C_CT2-t60 | 4000 | 0 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| C_CT2-t60 | 4000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| C_CT2-t60 | 5000 | 0 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| C_CT2-t60 | 5000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| C_CT2-t60 | 6000 | 0 | 12.16 / 12.07 | +0.8 † | 129.2 / 125.4 | +3.0 † | 205.7 / 199.6 | 0.717 / 0.730 | 21 / 9; ×3.48 / ×1.56 |
| C_CT2-t60 | 6000 | 0.1 | 10.53 / 10.42 | +1.0 † | 127.9 / 123.4 | +3.6 † | 203.5 / 196.4 | 0.272 / 0.279 | 21 / 9; ×3.48 / ×1.56 |
| C_CT2-t60 | 7000 | 0 | 16.61 / 16.50 | +0.7 † | 203.4 / 198.7 | +2.4 † | 277.5 / 271.1 | 0.727 / 0.736 | 17 / 8; ×2.58 / ×1.56 |
| C_CT2-t60 | 7000 | 0.1 | 14.30 / 14.23 | +0.5 † | 200.1 / 195.0 | +2.6 † | 273.0 / 266.1 | 0.275 / 0.281 | 17 / 8; ×2.58 / ×1.56 |
| C_CT2-t56 | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t56 | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| C_CT2-t56 | 4000 | 0 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| C_CT2-t56 | 4000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base bridged: a converged annulus state is clamped |
| C_CT2-t56 | 5000 | 0 | 8.38 / 8.35 | +0.3 † | 74.9 / 73.1 | +2.4 † | 143.0 / 139.7 | 0.707 / 0.720 | 14 / 10; ×2.88 / ×1.56 |
| C_CT2-t56 | 5000 | 0.1 | 7.25 / 7.21 | +0.5 † | 74.1 / 72.1 | +2.8 † | 141.5 / 137.7 | 0.269 / 0.275 | 14 / 10; ×2.88 / ×1.56 |
| C_CT2-t56 | 6000 | 0 | 12.15 / 12.07 | +0.6 † | 128.3 / 125.4 | +2.3 † | 204.2 / 199.6 | 0.720 / 0.730 | 9 / 9; ×1.56 / ×1.56 |
| C_CT2-t56 | 6000 | 0.1 | 10.51 / 10.42 | +0.9 † | 126.9 / 123.4 | +2.9 † | 202.0 / 196.4 | 0.273 / 0.279 | 9 / 9; ×1.56 / ×1.56 |
| C_CT2-t56 | 7000 | 0 | 16.62 / 16.50 | +0.8 † | 202.8 / 198.7 | +2.0 † | 276.6 / 271.1 | 0.730 / 0.736 | 10 / 8; ×1.56 / ×1.56 |
| C_CT2-t56 | 7000 | 0.1 | 14.37 / 14.23 | +1.0 † | 200.4 / 195.0 | +2.8 † | 273.4 / 266.1 | 0.276 / 0.281 | 9 / 8; ×1.56 / ×1.56 |

#### Table O4. Options against CT4, same RPM and advance ratio (`deltas_against_CT4`)

**fail-closed**

| Blade | RPM | J | Thrust / base [N] | ΔT [%] | Shaft power / base [W] | ΔP [%] (= ΔQ) | Torque / base [mN·m] | FM (J = 0) or η / base | Bridged zone brackets blade / base; widest Reynolds bridge |
|---|---|---|---|---|---|---|---|---|---|
| A_plane_aligned | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 54949.9 is outside [75000, 200000]. |
| A_plane_aligned | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 55582.9 is outside [75000, 200000]. |
| A_plane_aligned | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 56457.1 is outside [75000, 200000]. |
| A_plane_aligned | 4000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 73266.6 is outside [75000, 200000]. |
| A_plane_aligned | 4000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 74110.5 is outside [75000, 200000]. |
| A_plane_aligned | 4000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 17 at r/R=0.54125 failed: Requested reynolds 83051.8 is outside [90000, 200000]. |
| A_plane_aligned | 5000 | 0.2 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 109883 is outside [115000, 200000]. |
| A_plane_aligned | 5000 | 0.3 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 110518 is outside [115000, 200000]. |
| A_plane_aligned | 5000 | 0.4 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 111400 is outside [115000, 200000]. |
| A_plane_aligned | 6000 | 0.2 | 8.41 / 8.26 | +1.8 † | 118.0 / 116.7 | +1.1 † | 187.9 / 185.8 | 0.470 / 0.467 | 24 / 21; ×3.50 / ×2.80 |
| A_plane_aligned | 6000 | 0.3 | 5.82 / 5.76 | +1.2 † | 97.6 / 97.3 | +0.3 † | 155.3 / 154.9 | 0.591 / 0.586 | 24 / 21; ×3.50 / ×2.80 |
| A_plane_aligned | 6000 | 0.4 | 2.93 / 2.91 | +0.7 † | 66.3 / 66.6 | -0.5 † | 105.4 / 106.0 | 0.585 / 0.578 | 24 / 21; ×3.50 / ×2.80 |
| A_plane_aligned | 7000 | 0.2 | 11.40 / 11.28 | +1.1 † | 184.3 / 182.8 | +0.8 † | 251.5 / 249.4 | 0.477 / 0.475 | 26 / 24; ×1.89 / ×2.80 |
| A_plane_aligned | 7000 | 0.3 | 7.97 / 7.94 | +0.4 † | 153.6 / 153.7 | -0.1 † | 209.5 / 209.7 | 0.600 / 0.597 | 26 / 23; ×1.89 / ×2.80 |
| A_plane_aligned | 7000 | 0.4 | 4.08 / 4.09 | -0.2 † | 105.0 / 105.9 | -0.8 † | 143.3 / 144.4 | 0.599 / 0.595 | 26 / 23; ×1.89 / ×2.80 |
| B_chord_110 | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 9 at r/R=0.38525 failed: Requested reynolds 47894.2 is outside [50000, 185000]. |
| B_chord_110 | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 9 at r/R=0.38525 failed: Requested reynolds 48683.4 is outside [50000, 185000]. |
| B_chord_110 | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 9 at r/R=0.38525 failed: Requested reynolds 49767.2 is outside [50000, 185000]. |
| B_chord_110 | 4000 | 0.2 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 14 at r/R=0.48275 failed: Requested reynolds 75403.8 is outside [90000, 185000]. |
| B_chord_110 | 4000 | 0.3 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 14 at r/R=0.48275 failed: Requested reynolds 76205.1 is outside [90000, 185000]. |
| B_chord_110 | 4000 | 0.4 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 14 at r/R=0.48275 failed: Requested reynolds 77313 is outside [90000, 185000]. |
| B_chord_110 | 5000 | 0.2 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 109883 is outside [115000, 200000]. |
| B_chord_110 | 5000 | 0.3 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 110518 is outside [115000, 200000]. |
| B_chord_110 | 5000 | 0.4 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 111400 is outside [115000, 200000]. |
| B_chord_110 | 6000 | 0.2 | 8.70 / 8.26 | +5.3 † | 122.5 / 116.7 | +5.0 † | 195.0 / 185.8 | 0.469 / 0.467 | 16 / 21; ×1.50 / ×2.80 |
| B_chord_110 | 6000 | 0.3 | 5.99 / 5.76 | +4.1 † | 100.2 / 97.3 | +3.0 † | 159.5 / 154.9 | 0.592 / 0.586 | 17 / 21; ×1.50 / ×2.80 |
| B_chord_110 | 6000 | 0.4 | 3.06 / 2.91 | +5.0 † | 68.2 / 66.6 | +2.5 † | 108.6 / 106.0 | 0.592 / 0.578 | 18 / 21; ×1.50 / ×2.80 |
| B_chord_110 | 7000 | 0.2 | 11.83 / 11.28 | +4.9 † | 192.2 / 182.8 | +5.1 † | 262.2 / 249.4 | 0.474 / 0.475 | 24 / 24; ×1.50 / ×2.80 |
| B_chord_110 | 7000 | 0.3 | 8.21 / 7.94 | +3.4 † | 158.1 / 153.7 | +2.8 † | 215.7 / 209.7 | 0.600 / 0.597 | 26 / 23; ×1.50 / ×2.80 |
| B_chord_110 | 7000 | 0.4 | 4.25 / 4.09 | +3.9 † | 108.3 / 105.9 | +2.3 † | 147.7 / 144.4 | 0.605 / 0.595 | 27 / 23; ×1.50 / ×2.80 |
| B_chord_115 | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 17 at r/R=0.54125 failed: Requested reynolds 70209.5 is outside [75000, 200000]. |
| B_chord_115 | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 17 at r/R=0.54125 failed: Requested reynolds 70805.7 is outside [75000, 200000]. |
| B_chord_115 | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 17 at r/R=0.54125 failed: Requested reynolds 71632.1 is outside [75000, 200000]. |
| B_chord_115 | 4000 | 0.2 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 14 at r/R=0.48275 failed: Requested reynolds 75403.8 is outside [90000, 185000]. |
| B_chord_115 | 4000 | 0.3 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 14 at r/R=0.48275 failed: Requested reynolds 76205.1 is outside [90000, 185000]. |
| B_chord_115 | 4000 | 0.4 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 14 at r/R=0.48275 failed: Requested reynolds 77313 is outside [90000, 185000]. |
| B_chord_115 | 5000 | 0.2 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 109883 is outside [115000, 200000]. |
| B_chord_115 | 5000 | 0.3 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 110518 is outside [115000, 200000]. |
| B_chord_115 | 5000 | 0.4 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 111400 is outside [115000, 200000]. |
| B_chord_115 | 6000 | 0.2 | 8.80 / 8.26 | +6.5 † | 123.7 / 116.7 | +6.0 † | 196.9 / 185.8 | 0.470 / 0.467 | 23 / 21; ×1.56 / ×2.80 |
| B_chord_115 | 6000 | 0.3 | 6.08 / 5.76 | +5.7 † | 101.4 / 97.3 | +4.2 † | 161.3 / 154.9 | 0.594 / 0.586 | 23 / 21; ×1.56 / ×2.80 |
| B_chord_115 | 6000 | 0.4 | 3.12 / 2.91 | +7.0 † | 69.0 / 66.6 | +3.6 † | 109.8 / 106.0 | 0.596 / 0.578 | 24 / 21; ×1.56 / ×2.80 |
| B_chord_115 | 7000 | 0.2 | 11.99 / 11.28 | +6.3 † | 194.8 / 182.8 | +6.5 † | 265.8 / 249.4 | 0.474 / 0.475 | 19 / 24; ×1.53 / ×2.80 |
| B_chord_115 | 7000 | 0.3 | 8.31 / 7.94 | +4.6 † | 159.6 / 153.7 | +3.8 † | 217.8 / 209.7 | 0.601 / 0.597 | 19 / 23; ×1.53 / ×2.80 |
| B_chord_115 | 7000 | 0.4 | 4.32 / 4.09 | +5.5 † | 109.3 / 105.9 | +3.3 † | 149.2 / 144.4 | 0.608 / 0.595 | 17 / 23; ×1.50 / ×2.80 |
| C_CT2-t60 | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 12 at r/R=0.44375 failed: Requested reynolds 53295.8 is outside [75000, 200000]. |
| C_CT2-t60 | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 12 at r/R=0.44375 failed: Requested reynolds 53963.4 is outside [75000, 200000]. |
| C_CT2-t60 | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 12 at r/R=0.44375 failed: Requested reynolds 54884.3 is outside [75000, 200000]. |
| C_CT2-t60 | 4000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 12 at r/R=0.44375 failed: Requested reynolds 71061.1 is outside [75000, 200000]. |
| C_CT2-t60 | 4000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 12 at r/R=0.44375 failed: Requested reynolds 71951.1 is outside [75000, 200000]. |
| C_CT2-t60 | 4000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 12 at r/R=0.44375 failed: Requested reynolds 73179.1 is outside [75000, 200000]. |
| C_CT2-t60 | 5000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 20 at r/R=0.59975 failed: Requested reynolds 108470 is outside [115000, 200000]. |
| C_CT2-t60 | 5000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 20 at r/R=0.59975 failed: Requested reynolds 109223 is outside [115000, 200000]. |
| C_CT2-t60 | 5000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 20 at r/R=0.59975 failed: Requested reynolds 110268 is outside [115000, 200000]. |
| C_CT2-t60 | 6000 | 0.2 | 8.46 / 8.26 | +2.4 † | 119.1 / 116.7 | +2.0 † | 189.5 / 185.8 | 0.469 / 0.467 | 19 / 21; ×2.58 / ×2.80 |
| C_CT2-t60 | 6000 | 0.3 | 5.82 / 5.76 | +1.2 † | 97.8 / 97.3 | +0.5 † | 155.7 / 154.9 | 0.590 / 0.586 | 19 / 21; ×2.58 / ×2.80 |
| C_CT2-t60 | 6000 | 0.4 | 2.93 / 2.91 | +0.7 † | 66.4 / 66.6 | -0.2 † | 105.7 / 106.0 | 0.583 / 0.578 | 19 / 21; ×2.58 / ×2.80 |
| C_CT2-t60 | 7000 | 0.2 | 11.50 / 11.28 | +1.9 † | 186.4 / 182.8 | +1.9 † | 254.2 / 249.4 | 0.475 / 0.475 | 19 / 24; ×2.58 / ×2.80 |
| C_CT2-t60 | 7000 | 0.3 | 7.99 / 7.94 | +0.6 † | 154.3 / 153.7 | +0.4 † | 210.5 / 209.7 | 0.599 / 0.597 | 19 / 23; ×2.58 / ×2.80 |
| C_CT2-t60 | 7000 | 0.4 | 4.09 / 4.09 | -0.1 † | 105.3 / 105.9 | -0.5 † | 143.7 / 144.4 | 0.598 / 0.595 | 22 / 23; ×2.58 / ×2.80 |
| C_CT2-t56 | 3000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 54949.9 is outside [75000, 200000]. |
| C_CT2-t56 | 3000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 55582.9 is outside [75000, 200000]. |
| C_CT2-t56 | 3000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 56457.1 is outside [75000, 200000]. |
| C_CT2-t56 | 4000 | 0.2 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 73266.6 is outside [75000, 200000]. |
| C_CT2-t56 | 4000 | 0.3 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 13 at r/R=0.46325 failed: Requested reynolds 74110.5 is outside [75000, 200000]. |
| C_CT2-t56 | 4000 | 0.4 | not covered |  |  |  |  |  | blade not covered, base not covered: Annulus 27 at r/R=0.73625 failed: Requested reynolds 88383.6 is outside [90000, 170000]. |
| C_CT2-t56 | 5000 | 0.2 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 109883 is outside [115000, 200000]. |
| C_CT2-t56 | 5000 | 0.3 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 110518 is outside [115000, 200000]. |
| C_CT2-t56 | 5000 | 0.4 | not covered |  |  |  |  |  | blade bridged, base not covered: Annulus 23 at r/R=0.65825 failed: Requested reynolds 111400 is outside [115000, 200000]. |
| C_CT2-t56 | 6000 | 0.2 | 8.41 / 8.26 | +1.8 † | 117.6 / 116.7 | +0.8 † | 187.2 / 185.8 | 0.472 / 0.467 | 9 / 21; ×1.56 / ×2.80 |
| C_CT2-t56 | 6000 | 0.3 | 5.81 / 5.76 | +1.0 † | 97.0 / 97.3 | -0.3 † | 154.4 / 154.9 | 0.594 / 0.586 | 9 / 21; ×1.56 / ×2.80 |
| C_CT2-t56 | 6000 | 0.4 | 2.95 / 2.91 | +1.2 † | 66.1 / 66.6 | -0.7 † | 105.2 / 106.0 | 0.589 / 0.578 | 9 / 21; ×1.56 / ×2.80 |
| C_CT2-t56 | 7000 | 0.2 | 11.51 / 11.28 | +2.0 † | 185.7 / 182.8 | +1.6 † | 253.4 / 249.4 | 0.477 / 0.475 | 9 / 24; ×1.56 / ×2.80 |
| C_CT2-t56 | 7000 | 0.3 | 7.95 / 7.94 | +0.1 † | 152.7 / 153.7 | -0.7 † | 208.3 / 209.7 | 0.602 / 0.597 | 8 / 23; ×1.56 / ×2.80 |
| C_CT2-t56 | 7000 | 0.4 | 4.07 / 4.09 | -0.5 † | 104.3 / 105.9 | -1.5 † | 142.2 / 144.4 | 0.602 / 0.595 | 8 / 23; ×1.56 / ×2.80 |

**clamp diagnostic, not fail-closed**

| Blade | RPM | J | Thrust / base [N] | ΔT [%] | Shaft power / base [W] | ΔP [%] (= ΔQ) | Torque / base [mN·m] | FM (J = 0) or η / base | Bridged zone brackets blade / base; widest Reynolds bridge |
|---|---|---|---|---|---|---|---|---|---|
| A_plane_aligned | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| A_plane_aligned | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| A_plane_aligned | 4000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| A_plane_aligned | 4000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| A_plane_aligned | 5000 | 0 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| A_plane_aligned | 5000 | 0.1 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| A_plane_aligned | 6000 | 0 | 12.16 / 12.11 | +0.4 † | 129.0 / 129.5 | -0.4 † | 205.3 / 206.1 | 0.717 / 0.710 | 25 / 23; ×3.50 / ×3.48 |
| A_plane_aligned | 6000 | 0.1 | 10.48 / 10.41 | +0.7 † | 126.9 / 127.0 | -0.0 † | 202.0 / 202.1 | 0.273 / 0.271 | 25 / 23; ×3.50 / ×3.48 |
| A_plane_aligned | 7000 | 0 | 16.65 / 16.67 | -0.1 † | 203.9 / 205.3 | -0.7 † | 278.1 / 280.0 | 0.728 / 0.724 | 24 / 24; ×1.89 / ×2.80 |
| A_plane_aligned | 7000 | 0.1 | 14.28 / 14.26 | +0.1 † | 199.4 / 200.1 | -0.4 † | 272.0 / 273.0 | 0.276 / 0.275 | 24 / 24; ×1.89 / ×2.80 |
| B_chord_110 | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| B_chord_110 | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| B_chord_110 | 4000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| B_chord_110 | 4000 | 0.1 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| B_chord_110 | 5000 | 0 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| B_chord_110 | 5000 | 0.1 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| B_chord_110 | 6000 | 0 | 12.52 / 12.11 | +3.5 † | 133.9 / 129.5 | +3.4 † | 213.0 / 206.1 | 0.723 / 0.710 | 16 / 23; ×1.50 / ×3.48 |
| B_chord_110 | 6000 | 0.1 | 10.85 / 10.41 | +4.3 † | 132.3 / 127.0 | +4.2 † | 210.6 / 202.1 | 0.271 / 0.271 | 16 / 23; ×1.50 / ×3.48 |
| B_chord_110 | 7000 | 0 | 17.11 / 16.67 | +2.7 † | 211.4 / 205.3 | +3.0 † | 288.3 / 280.0 | 0.731 / 0.724 | 24 / 24; ×1.50 / ×2.80 |
| B_chord_110 | 7000 | 0.1 | 14.77 / 14.26 | +3.6 † | 207.9 / 200.1 | +3.9 † | 283.6 / 273.0 | 0.274 / 0.275 | 24 / 24; ×1.50 / ×2.80 |
| B_chord_115 | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| B_chord_115 | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| B_chord_115 | 4000 | 0 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| B_chord_115 | 4000 | 0.1 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| B_chord_115 | 5000 | 0 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| B_chord_115 | 5000 | 0.1 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| B_chord_115 | 6000 | 0 | 12.67 / 12.11 | +4.7 † | 135.8 / 129.5 | +4.9 † | 216.1 / 206.1 | 0.725 / 0.710 | 22 / 23; ×1.56 / ×3.48 |
| B_chord_115 | 6000 | 0.1 | 10.98 / 10.41 | +5.5 † | 134.0 / 127.0 | +5.5 † | 213.2 / 202.1 | 0.270 / 0.271 | 23 / 23; ×1.56 / ×3.48 |
| B_chord_115 | 7000 | 0 | 17.32 / 16.67 | +3.9 † | 214.6 / 205.3 | +4.5 † | 292.7 / 280.0 | 0.733 / 0.724 | 20 / 24; ×1.53 / ×2.80 |
| B_chord_115 | 7000 | 0.1 | 14.97 / 14.26 | +5.0 † | 211.3 / 200.1 | +5.6 † | 288.2 / 273.0 | 0.273 / 0.275 | 20 / 24; ×1.53 / ×2.80 |
| C_CT2-t60 | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t60 | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t60 | 4000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t60 | 4000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t60 | 5000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t60 | 5000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t60 | 6000 | 0 | 12.16 / 12.11 | +0.5 † | 129.2 / 129.5 | -0.2 † | 205.7 / 206.1 | 0.717 / 0.710 | 21 / 23; ×3.48 / ×3.48 |
| C_CT2-t60 | 6000 | 0.1 | 10.53 / 10.41 | +1.2 † | 127.9 / 127.0 | +0.7 † | 203.5 / 202.1 | 0.272 / 0.271 | 21 / 23; ×3.48 / ×3.48 |
| C_CT2-t60 | 7000 | 0 | 16.61 / 16.67 | -0.3 † | 203.4 / 205.3 | -0.9 † | 277.5 / 280.0 | 0.727 / 0.724 | 17 / 24; ×2.58 / ×2.80 |
| C_CT2-t60 | 7000 | 0.1 | 14.30 / 14.26 | +0.3 † | 200.1 / 200.1 | +0.0 † | 273.0 / 273.0 | 0.275 / 0.275 | 17 / 24; ×2.58 / ×2.80 |
| C_CT2-t56 | 3000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t56 | 3000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t56 | 4000 | 0 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t56 | 4000 | 0.1 | not covered |  |  |  |  |  | blade clamped, base clamped: a converged annulus state is clamped |
| C_CT2-t56 | 5000 | 0 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| C_CT2-t56 | 5000 | 0.1 | not covered |  |  |  |  |  | blade bridged, base clamped: a converged annulus state is clamped |
| C_CT2-t56 | 6000 | 0 | 12.15 / 12.11 | +0.3 † | 128.3 / 129.5 | -0.9 † | 204.2 / 206.1 | 0.720 / 0.710 | 9 / 23; ×1.56 / ×3.48 |
| C_CT2-t56 | 6000 | 0.1 | 10.51 / 10.41 | +1.0 † | 126.9 / 127.0 | -0.0 † | 202.0 / 202.1 | 0.273 / 0.271 | 9 / 23; ×1.56 / ×3.48 |
| C_CT2-t56 | 7000 | 0 | 16.62 / 16.67 | -0.3 † | 202.8 / 205.3 | -1.2 † | 276.6 / 280.0 | 0.730 / 0.724 | 10 / 24; ×1.56 / ×2.80 |
| C_CT2-t56 | 7000 | 0.1 | 14.37 / 14.26 | +0.8 † | 200.4 / 200.1 | +0.2 † | 273.4 / 273.0 | 0.276 / 0.275 | 9 / 24; ×1.56 / ×2.80 |

#### Table O5. Equal thrust at equal forward speed, `aero.rpm_for_thrust`, fail-closed (`equal_thrust`)

| Blade | V [m/s] | Reference RPM | Thrust [N] | RPM (against reference) | Shaft power [W] (against reference) | Power against CT4 [%] | Bridged zone brackets; widest Reynolds bridge |
|---|---|---|---|---|---|---|---|
| A_plane_aligned | 4 | 3000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (0/12 grid points usable) |
| A_plane_aligned | 6 | 4000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (3/12 grid points usable) |
| A_plane_aligned | 6 | 5000 | 5.51 | 5004 (+0.1 %) | 67.9 (+3.2 %) | – | 16; ×3.50 |
| A_plane_aligned | 8 | 5000 | 4.28 | 5037 (+0.7 %) | 60.2 (+3.9 %) | – | 18; ×3.50 |
| A_plane_aligned | 8 | 6000 | 7.41 | 6011 (+0.2 %) | 111.5 (+2.7 %) | -1.0 | 24; ×3.50 |
| A_plane_aligned | 10 | 6000 | 5.87 | 6038 (+0.6 %) | 99.2 (+3.2 %) | -0.9 | 25; ×3.50 |
| B_chord_110 | 4 | 3000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (0/12 grid points usable) |
| B_chord_110 | 6 | 4000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (3/12 grid points usable) |
| B_chord_110 | 6 | 5000 | not covered |  |  |  | midpoint 4625 RPM not usable |
| B_chord_110 | 8 | 5000 | not covered |  |  |  | midpoint 4699 RPM not usable |
| B_chord_110 | 8 | 6000 | 7.41 | 5946 (-0.9 %) | 111.0 (+2.1 %) | -1.5 | 16; ×1.50 |
| B_chord_110 | 10 | 6000 | 5.87 | 5988 (-0.2 %) | 98.7 (+2.7 %) | -1.4 | 17; ×1.50 |
| B_chord_115 | 4 | 3000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (2/12 grid points usable) |
| B_chord_115 | 6 | 4000 | 2.88 | 3939 (-1.5 %) | 32.0 (+2.5 %) | – | 10; ×1.82 |
| B_chord_115 | 6 | 5000 | 5.51 | 4916 (-1.7 %) | 66.9 (+1.7 %) | – | 12; ×1.53 |
| B_chord_115 | 8 | 5000 | 4.28 | 4956 (-0.9 %) | 59.3 (+2.3 %) | – | 13; ×1.53 |
| B_chord_115 | 8 | 6000 | 7.41 | 5920 (-1.3 %) | 110.5 (+1.8 %) | -1.9 | 23; ×1.56 |
| B_chord_115 | 10 | 6000 | 5.87 | 5963 (-0.6 %) | 98.3 (+2.3 %) | -1.8 | 23; ×1.56 |
| C_CT2-t60 | 4 | 3000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (0/12 grid points usable) |
| C_CT2-t60 | 6 | 4000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (1/12 grid points usable) |
| C_CT2-t60 | 6 | 5000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (1/12 grid points usable) |
| C_CT2-t60 | 8 | 5000 | not covered |  |  |  | midpoint 4992 RPM not usable |
| C_CT2-t60 | 8 | 6000 | 7.41 | 6003 (+0.0 %) | 111.7 (+2.8 %) | -0.9 | 19; ×2.58 |
| C_CT2-t60 | 10 | 6000 | 5.87 | 6037 (+0.6 %) | 99.4 (+3.4 %) | -0.7 | 21; ×3.48 |
| C_CT2-t56 | 4 | 3000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (0/12 grid points usable) |
| C_CT2-t56 | 6 | 4000 | not covered |  |  |  | no usable bracket in J (0.15, 0.45) (4/12 grid points usable) |
| C_CT2-t56 | 6 | 5000 | 5.51 | 5004 (+0.1 %) | 67.4 (+2.4 %) | – | 14; ×2.88 |
| C_CT2-t56 | 8 | 5000 | 4.28 | 5027 (+0.5 %) | 59.7 (+3.0 %) | – | 14; ×2.88 |
| C_CT2-t56 | 8 | 6000 | 7.41 | 6013 (+0.2 %) | 111.1 (+2.3 %) | -1.4 | 9; ×1.56 |
| C_CT2-t56 | 10 | 6000 | 5.87 | 6041 (+0.7 %) | 98.7 (+2.8 %) | -1.3 | 9; ×1.56 |

#### Table O6. Equal static thrust, clamp diagnostic with own bisection, not fail-closed (`static_equal_thrust_clamp_diagnostic`)

| Blade | Reference RPM | Thrust [N] | RPM (against reference) | Shaft power [W] (against reference) | FM blade / reference | Power against CT4 [%] | Bridged zone brackets blade / reference |
|---|---|---|---|---|---|---|---|
| A_plane_aligned | 4000 | not covered |  |  |  |  | no usable bracket in 0.92-1.12 x reference RPM (0/11 grid points usable) |
| A_plane_aligned | 5000 | 8.35 | 5000 (+0.0 %) | 75.2 (+2.8 %) | 0.701 / 0.720 | – | 16 / 10 |
| A_plane_aligned | 6000 | 12.07 | 5979 (-0.4 %) | 127.7 (+1.8 %) | 0.717 / 0.730 | -1.0 | 25 / 9 |
| B_chord_110 | 4000 | not covered |  |  |  |  | no usable bracket in 0.92-1.12 x reference RPM (6/11 grid points usable) |
| B_chord_110 | 5000 | 8.35 | 4912 (-1.8 %) | 74.2 (+1.5 %) | 0.709 / 0.720 | – | 10 / 10 |
| B_chord_110 | 6000 | 12.07 | 5891 (-1.8 %) | 126.8 (+1.1 %) | 0.722 / 0.730 | -1.6 | 15 / 9 |
| B_chord_115 | 4000 | 5.33 | 3915 (-2.1 %) | 38.7 (+1.8 %) | 0.693 / 0.705 | – | 10 / 8 |
| B_chord_115 | 5000 | 8.35 | 4884 (-2.3 %) | 74.0 (+1.1 %) | 0.712 / 0.720 | – | 10 / 10 |
| B_chord_115 | 6000 | 12.07 | 5857 (-2.4 %) | 126.4 (+0.8 %) | 0.724 / 0.730 | -1.9 | 19 / 9 |
| C_CT2-t60 | 4000 | not covered |  |  |  |  | no usable bracket in 0.92-1.12 x reference RPM (2/11 grid points usable) |
| C_CT2-t60 | 5000 | not covered |  |  |  |  | midpoint 5000 RPM not usable |
| C_CT2-t60 | 6000 | 12.07 | 5976 (-0.4 %) | 127.8 (+1.9 %) | 0.716 / 0.730 | -0.9 | 21 / 9 |
| C_CT2-t56 | 4000 | not covered |  |  |  |  | no usable bracket in 0.92-1.12 x reference RPM (4/11 grid points usable) |
| C_CT2-t56 | 5000 | 8.35 | 4992 (-0.2 %) | 74.5 (+1.9 %) | 0.707 / 0.720 | – | 14 / 10 |
| C_CT2-t56 | 6000 | 12.07 | 5981 (-0.3 %) | 127.1 (+1.3 %) | 0.720 / 0.730 | -1.4 | 9 / 9 |

#### Table E1. No-induction Reynolds and Mach numbers at zone stations

| RPM | r [mm] | Chord [mm] | Re (no induction, J = 0) | Mach |
|---|---|---|---|---|
| 3000 | 62.2 | 34.6 | 46360 | 0.057 |
| 3000 | 78.2 | 32.9 | 55314 | 0.072 |
| 3000 | 99.0 | 30.4 | 64711 | 0.091 |
| 3000 | 104.6 | 29.0 | 65364 | 0.097 |
| 3000 | 127.8 | 23.5 | 64553 | 0.118 |
| 4000 | 62.2 | 34.6 | 61813 | 0.077 |
| 4000 | 78.2 | 32.9 | 73752 | 0.096 |
| 4000 | 99.0 | 30.4 | 86281 | 0.122 |
| 4000 | 104.6 | 29.0 | 87151 | 0.129 |
| 4000 | 127.8 | 23.5 | 86071 | 0.157 |
| 5000 | 62.2 | 34.6 | 77267 | 0.096 |
| 5000 | 78.2 | 32.9 | 92190 | 0.120 |
| 5000 | 99.0 | 30.4 | 107852 | 0.152 |
| 5000 | 104.6 | 29.0 | 108939 | 0.161 |
| 5000 | 127.8 | 23.5 | 107589 | 0.197 |
| 6000 | 62.2 | 34.6 | 92720 | 0.115 |
| 6000 | 78.2 | 32.9 | 110628 | 0.144 |
| 6000 | 99.0 | 30.4 | 129422 | 0.183 |
| 6000 | 104.6 | 29.0 | 130727 | 0.193 |
| 6000 | 127.8 | 23.5 | 129107 | 0.236 |
| 7000 | 62.2 | 34.6 | 108174 | 0.134 |
| 7000 | 78.2 | 32.9 | 129066 | 0.168 |
| 7000 | 99.0 | 30.4 | 150993 | 0.213 |
| 7000 | 104.6 | 29.0 | 152515 | 0.225 |
| 7000 | 127.8 | 23.5 | 150625 | 0.275 |

`rotor_comparison.json`, `envelope_no_induction` (`aero.envelope_rows`).

