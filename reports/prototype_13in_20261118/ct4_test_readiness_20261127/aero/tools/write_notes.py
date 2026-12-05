"""Write ``AERO_NOTES.md`` from this folder's JSON files (tables through ``notes_tables.py``).

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/write_notes.py

Every number in the notes is read from ``xfoil_sensitivity.json``, ``zone_variants.json`` or ``rotor_comparison.json``
at the time this script runs; none is typed by hand. The sentences around the numbers were written after the results
were seen and must be re-read if the results change.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import notes_tables as nt  # noqa: E402

OUT = nt.OUT
f = nt.f


def rng(rows, key, n=1, scale=1.0, shift=0.0):
    v = [scale * (x[key] + shift) for x in rows if x.get(key) is not None]
    if not v:
        return "–"
    lo, hi = f"{min(v):+.{n}f}", f"{max(v):+.{n}f}"
    return lo if lo == hi else f"{lo} … {hi}"


def main():
    s, v, r = nt.load("xfoil_sensitivity.json"), nt.load("zone_variants.json"), nt.load("rotor_comparison.json")
    zp = nt.load("zone_polars.json")
    S, cells, runs = s["summary"], s["summary"]["cells"], s["runs"]
    full = s["full_scale"]
    cell = lambda k, re_, a: next(c for c in cells if abs(c["scale"] - k) < 1e-6 and c["reynolds"] == re_ and c["alpha_deg"] == a)
    failed = [c for c in cells if c["stored"]["usable"] is False]
    name = lambda c: f"×{c['scale']:g} / Re {c['reynolds']:.0f} / {c['alpha_deg']:g}°"
    never = [name(c) for c in failed if c["converged"] == 0]
    pinned_none = [name(c) for c in failed if c["converged"] and c["converged_pinned_adapter"].startswith("0/")]
    axes = S["convergence_by_setting_over_compared_angles"]
    ax = lambda a, k, q="": f"{axes[a][k]['converged' + q]}/{axes[a][k]['attempts' + q]}"
    eqv, rep = S["direct_160_panels_against_adapter"], S["stored_cells_repeated"]

    def surf(k, re_, side):
        """Skin-friction states over the compared angles of one section and Reynolds number (converged direct runs)."""
        cs = [c[f"{side}_surface_converged_direct_runs"] for c in cells if abs(c["scale"] - k) < 1e-6 and c["reynolds"] == re_]
        tot = {q: sum(c[q] for c in cs) for q in ("attached", "reattached", "open_to_te")}
        xs = [x for c in cs if c["open_separation_from_x_min_max"] for x in c["open_separation_from_x_min_max"]]
        return tot, sum(tot.values()), (f"{min(xs):.2f} … {max(xs):.2f}" if xs else "–")
    u60, n60, x60 = surf(full, 60e3, "upper")
    u90, n90, _ = surf(full, 90e3, "upper")
    c4 = cell(full, 90e3, 4.0)
    r60, nr60, _ = surf(1.0, 60e3, "upper")
    r90l, nr90l, _ = surf(1.0, 90e3, "lower")
    r0 = cell(1.0, 60e3, 0.0)

    # ---------------------------------------------------------------- rotor
    D = [d for d in r["deltas_against_reference"] if d["design"] == "CT4"]
    fc = [d for d in D if d["bounds"] == "error" and d["J"] >= 0.2]
    low = [d for d in r["deltas_against_reference"] if d["design"] == "CT4" and d["bounds"] == "error" and d["J"] < 0.2]
    ok = [d for d in fc if d["both_usable"]]
    cl = [d for d in D if d["bounds"] == "clamp" and d["J"] <= 0.1]
    okc = [d for d in cl if d["both_usable"]]
    rows = r["rows"]
    row = lambda design, bounds, rpm, J: next(x for x in rows if x["design"] == design and x["bounds"] == bounds and x["rpm"] == rpm and x["J"] == J)
    rpms_ok = sorted({d["rpm"] for d in ok})
    lo_rpm = f"{min(rpms_ok):.0f}" if rpms_ok else "any covered"
    lost = {}
    for d in fc:
        if not d["both_usable"]:
            who = "reference and CT4" if row("reference", "error", d["rpm"], d["J"])["status"] != "ok" else "CT4 only"
            lost.setdefault(f"{d['rpm']:.0f} RPM ({who})", []).append(f"J {d['J']:g}")
    eq = [e for e in r["equal_thrust"] if e["design"] == "CT4"]
    eq_ok = [e for e in eq if e.get("status") == "ok"]
    st = [e for e in r["static_equal_thrust_clamp_diagnostic"] if e["design"] == "CT4"]
    st_ok = [e for e in st if e.get("status") == "ok"]
    e0 = r["earlier_numbers"]
    pc = r["polar_coverage"]
    chk = [c for c in r["paired_reference_against_stored_schedule"] if c["both_usable"]]
    bridged_ref = [x["bridged_brackets"] for x in rows if x["design"] == "reference" and x["status"] == "ok" and x["coverage"] != "clamped"]
    stored_br = [c["stored_schedule_bridged_brackets"] for c in r["paired_reference_against_stored_schedule"] if c["stored_schedule_usable"]]
    env = {(x["rpm"], round(x["radius_mm"], 1)): x for x in r["envelope_no_induction"] if x["J"] == 0.0}
    thick = [zp["families"][a["family"]] for a in pc["CT4"]["anchors"] if a["thickness_ratio"] > 0.20]
    drops = [fl["unusable_alpha_deg"] or [] for fam in thick for fl in fam["failures"]]
    high_only = sum(bool(a) and min(a) >= 6.0 for a in drops)
    tc_full = next(x["thickness_ratio"] for x in runs if abs(x["scale"] - full) < 1e-6)
    ncrit = s["declaration"]["settings"]["n_crit"]
    st0, st1 = v["planform_stations_mm_mm_deg"][0][0], v["planform_stations_mm_mm_deg"][-1][0]
    share = [100 * d["profile_share_of_power_against"] for d in ok] or [0.0]
    solved_ct4 = sum(row("CT4", "error", d["rpm"], d["J"])["status"] == "ok" for d in fc)
    tmin = min(e["thrust_n"] for e in r["equal_thrust"] if e["design"] == "reference" and e.get("status") == "ok")

    # ---------------------------------------------------------------- options
    opts = [n for n in v["variants"] if n not in ("reference", "CT4")]
    orow = []
    for n in opts:
        x = v["variants"][n]
        solved = n in r["variants_solved"]
        dr = [d for d in r["deltas_against_reference"] if d["design"] == n and d["bounds"] == "error" and d["J"] >= 0.2]
        dc = [d for d in r["deltas_against_CT4"] if d["design"] == n and d["bounds"] == "error" and d["J"] >= 0.2 and d["both_usable"]]
        en = [e for e in r["equal_thrust"] if e["design"] == n and e.get("status") == "ok"]
        orow.append([n, f(100 * x["max_thickness_ratio"], 1), f(100 * x["max_thickness_ratio_minus_CT4"], 1, True),
                     f(x["span_thickness_ratio_over_0p20_mm"], 1),
                     f"{pc[n]['complete_cells']}/{pc[n]['planned_cells']}" + ("" if solved else " (no schedule)"),
                     f"{sum(row(n, 'error', d['rpm'], d['J'])['status'] == 'ok' for d in dr)}/{len(dr)}" if solved else "0",
                     f"{len(dc)}: ΔT {rng(dc, 'd_thrust_pct')} %, ΔP {rng(dc, 'd_power_pct')} %" if dc else "no common point",
                     f"{len([e for e in en if 'power_ratio_against_CT4' in e])}: {rng(en, 'power_ratio_against_CT4', 1, 100.0, -1.0)} %"
                     if any("power_ratio_against_CT4" in e for e in en) else "no common point",
                     f"{len(en)}: {rng(en, 'power_ratio', 1, 100.0, -1.0)} %" if en else "none covered"])
    sc = v["strength_context_from_candidates_json"]
    A, B10, B15 = (v["variants"][k] for k in ("A_plane_aligned", "B_chord_110", "B_chord_115"))
    ct4v = v["variants"]["CT4"]

    L = []
    w = L.append
    w("# CT4 joint zone: aerodynamic notes for test readiness (2026-11-27)")
    w("")
    w("**Status.** Numerical screening only. The section polars are 2-D XFOIL results: unqualified, and valid for attached "
      "flow with thin separation bubbles. The rotor numbers are strip-theory BEM on those polars at exploratory what-if "
      "speeds. Nothing here is measured. Physical qualification is false. CT4 stays the baseline; no option below is selected.")
    w("")
    w("All numbers below are read by `tools/write_notes.py` from the JSON files of this folder; each table names its file and key.")
    w("† marks a number that rests on at least one polar bracket spanning a dropped (failed) cell.")
    w("")
    w("## 1. Files")
    w("")
    w(nt.table(["File", "Made by", "Content"], [
        ["`xfoil_sensitivity.json`", "`tools/xfoil_sensitivity.py`", "every planned XFOIL attempt at the failed and poor cells: settings, executable hash, converged or not, coefficients, iteration count, skin-friction state"],
        ["`xfoil_sensitivity_bl_profiles.json`, `xfoil_sensitivity.png`", "same", "Cf and H along the chord for 4°, 6°, 8°; overlay of all attempts"],
        ["`zone_variants.json`", "`tools/zone_blades.py`", "geometry of the reference zone, CT4's zone and the options; strength rows copied from the stored `candidates.json`"],
        ["`zone_polars.json`", "`tools/rotor_polars.py`", "polar families of every zone station through the pinned route, with every failed cell and its partial points"],
        ["`rotor_comparison.json`, `rotor_spanwise.json`, `rotor_comparison.png`", "`tools/rotor_compare.py`", "rotor points, coverage, deltas, equal-thrust rows, annulus states"],
        ["`AERO_NOTES.md`", "`tools/write_notes.py` (`tools/notes_tables.py`)", "this file"]]))
    w("")
    w("Stored records were read and not changed: `clevis_surface_strength_20261127/aero_zone.json` "
      f"(SHA-256 `{s['stored_record']['sha256'][:16]}…`), `clevis_surface_strength_20261127/candidates.json`, "
      f"`aero/polars_printable_section.json` (SHA-256 `{r['polars']['stored']['sha256'][:16]}…`).")
    w(f"Pinned XFOIL executable SHA-256 `{s['pinned']['executable_sha256'][:16]}…` (declaration `{s['declaration']['file']}`), "
      f"repository commit `{r['repository']['head'][:10]}` with uncommitted changes in "
      f"{', '.join('`' + x + '`' for x in r['repository']['modified_tracked_files']) or 'no tracked file'}; the source hashes used are in the JSON files.")
    w("")
    w("## 2. Solver sensitivity of the failed and poor section cells")
    w("")
    w("### What was run")
    w("")
    w(f"- Section: CT4's joint station, chord {f(s['chord_mm'])} mm, thickness scales ×1 (reference), ×1.5, ×1.75 and ×{full:g} "
      f"(thickest), at Re 60 000 and 90 000, Mach {s['plan']['mach']:g}. Plan fixed before any outcome was seen (`plan`); "
      f"{len(runs)} runs, each executed once, all in the file ({sum(x['status'] == 'completed' for x in runs)} completed, "
      f"{sum(x['status'] != 'completed' for x in runs)} timed out or failed to run).")
    w("- Variations: angle schedule (the stored −4…12° in 2° steps; the rotor route's −6…12°; a continuation sweep from 0° to "
      "12° in 0.5° steps), iteration limit (160 as declared, and 400), panel count (160, 200, 240).")
    w("- **Pinned route** (`XfoilProvider` through `aero.xfoil_provider`): supports the iteration limit and any angle list. "
      "It has no panel-count option (it issues `PANE` with XFOIL's default) and no boundary-layer output. Within one session "
      "XFOIL starts each angle from the previous boundary layer, so the 0.5° sweep is a continuation run through the pinned route.")
    w("- **Direct, non-pinned driver** (panel count and boundary layer): the same pinned executable bytes and OSMAP file, the "
      "adapter's own command script with exactly two changes: `PANE` is replaced by `PPAR / N <n>`, and `DUMP` follows every "
      "`ALFA`. It is not the project's route; its rows must not enter a polar family.")
    w(f"- Checks: the stored request repeated through the pinned route gives the stored result in {rep['identical']} of "
      f"{rep['cells']} cells (stored failures included). The direct driver with 160 panels gives the pinned route's converged set "
      f"in {eqv['same_converged_set']} of {eqv['pairs']} paired runs, largest coefficient difference "
      f"{eqv['largest_coefficient_difference']:g}. The stored failures are therefore deterministic outcomes of the route, and "
      "the direct driver differs from it only where a setting differs.")
    w("")
    w("### Result")
    w("")
    L.extend(nt.sensitivity(s))
    w(f"- Of the {len(failed)} stored failed cells, {len(never)} did not converge in any of 24 attempts "
      f"({'; '.join(never) or 'none'}). The others converged in some attempts only (Table S1).")
    w(f"- Through the pinned route alone: no attempt converged at {'; '.join(pinned_none) or 'no further cell'}. "
      "These converged only with a different panel count, which the pinned route does not offer.")
    w(f"- By setting (Table S3), converged points at the stored failed cells: 160 iterations {ax('max_iterations', '160', '_at_stored_failed_cells')}, "
      f"400 iterations {ax('max_iterations', '400', '_at_stored_failed_cells')}; panels 160 {ax('panels', '160', '_at_stored_failed_cells')}, "
      f"200 {ax('panels', '200', '_at_stored_failed_cells')}, 240 {ax('panels', '240', '_at_stored_failed_cells')}; "
      f"stored schedule {ax('schedule', 'stored_grid', '_at_stored_failed_cells')}, rotor schedule {ax('schedule', 'rotor_grid', '_at_stored_failed_cells')}, "
      f"0.5° continuation {ax('schedule', 'up_from_0_step_0p5', '_at_stored_failed_cells')}. No setting recovers the failed cells as a group; "
      "which attempts converge changes from cell to cell.")
    w("- Where a failed cell did converge, the converged values agree closely between attempts (Table S1), and they are "
      "low-lift, high-drag solutions. The spread is in whether XFOIL converges, not in what it converges to. "
      f"One poor stored cell is different: ×1.5 at Re 60 000, 12° has two solution branches (cl {f(cell(1.5, 60e3, 12.0)['cl']['min'], 2)} … "
      f"{f(cell(1.5, 60e3, 12.0)['cl']['max'], 2)}), so the stored value there is one of two.")
    w("")
    w("### Boundary-layer evidence (direct runs only)")
    w("")
    w("Skin-friction sign from XFOIL's `DUMP` files, converged points only. \"Reattached\" is a negative stretch that ends before "
      "the trailing edge (a bubble); \"open\" is negative skin friction up to the trailing edge.")
    w("")
    w(f"- **Thickest section (×{full:g}, {100 * tc_full:.1f} %) at Re 60 000:** in {u60['open_to_te']} of {n60} converged direct solutions over "
      f"0…12° the upper surface has negative skin friction from x/c {x60} to the trailing edge. This holds for every panel count, "
      "iteration limit and schedule. The poor lift and high drag stored for this section at Re 60 000 are therefore not a paneling, "
      "iteration or start-up artefact: the 2-D solution itself is separated over most of the upper surface (laminar separation "
      f"without reattachment, free transition at n_crit {ncrit:g}).")
    w(f"- **Thickest section at Re 90 000:** the upper surface reattaches in {u90['reattached']} of {n90} converged solutions "
      f"(0…12°). At 4°, the point behind the earlier \"+68 %\", the lower surface has open separation in "
      f"{c4['lower_surface_converged_direct_runs']['open_to_te']} of {c4['converged_direct_non_pinned'].split('/')[0]} solutions, from x/c "
      f"{f(c4['lower_surface_converged_direct_runs']['open_separation_from_x_min_max'][0])} … "
      f"{f(c4['lower_surface_converged_direct_runs']['open_separation_from_x_min_max'][1])}. So that stored cell is converged and "
      "repeatable (Table S2), but it is not an attached-flow solution.")
    w(f"- **Reference section:** at Re 90 000 the lower surface is attached in {r90l['attached']} of {nr90l} solutions and the upper "
      f"surface has a bubble. At Re 60 000 and 0° the upper surface is open to the trailing edge in "
      f"{r0['upper_surface_converged_direct_runs']['open_to_te']} of {r0['converged_direct_non_pinned'].split('/')[0]} solutions: "
      "the unmodified section is also at the edge of this method at that Reynolds number.")
    w("- **Cells that never converged:** there is no converged boundary layer to read, so nothing is said about the flow there. "
      "Non-convergence alone is not evidence of physical separation.")
    w("")
    w("### Limits of these statements")
    w("")
    w("- XFOIL couples a panel method with an integral boundary layer and an e^n transition model. It is credible for attached "
      "flow and for thin bubbles. With separation over a large part of the chord its lift and drag are not usable as data, "
      "and it does not model the unsteady wake of a stalled thick section.")
    w("- At Reynolds numbers below about 100 000 the result depends strongly on where transition occurs. All runs use free "
      f"transition with n_crit {ncrit:g} (smooth surface, quiet flow), as the declaration fixes it. "
      " A printed surface in a rotor's "
      "own wake may transition earlier and behave differently. This was **not** varied here: it is a modelling assumption, "
      "not a numerical setting, and it is the largest open question for the thick sections at low Reynolds number.")
    w("- These are 2-D sections. The short thick zone between thin sections, rotation, the slot, the gaps and the hardware "
      "are not in them.")
    w("")
    w("## 3. Rotor-level comparison: CT4's zone against the reference blade")
    w("")
    w("### Method")
    w("")
    w(f"- Existing route, unchanged: `pyfoldable.prototype.aero.run_point` → `solve_bem_rotor` ({r['bem_settings']['annulus_count']} annuli over "
      f"{f(st0, 1)}–{f(st1, 1)} mm, "
      "Prandtl tip loss, `signed_nonreversed` branch, ISA sea level). The kernel queries each annulus's polar at its own "
      "Reynolds and Mach number.")
    w("- Both blades have the reference chord, twist and camber line. The CT4 blade has `clevis.scaled_profile` with "
      f"`clevis.zone_scale` between r = {f(ct4v['zone_radius_mm'][0], 1)} and {f(ct4v['zone_radius_mm'][1], 1)} mm "
      f"({len(ct4v['anchors'])} polar stations: the six control points, the quarter points of the three long blends, one mid point). "
      "The reference blade has scale-1 families at the same stations, so the two blades differ in the thickness scale only. "
      f"Outside the zone both use the stored families (anchors at {', '.join(f(x, 1) for x in r['polars']['stored']['anchors_used_r_mm'])} mm; "
      f"the stored anchor at {', '.join(f(x, 1) for x in r['polars']['stored']['anchors_not_used_r_mm'])} mm lies inside the zone and is replaced).")
    zs = zp["settings"]
    w("- Zone polars: pinned route, the route's angle grid (−6…12°), one attempt per cell, a cell with any non-converged angle "
      f"dropped whole, nothing repaired (`zone_polars.json`). Grid: Re {zs['reynolds'][0]:.0f}–{zs['reynolds'][-1]:.0f} "
      f"({len(zs['reynolds'])} levels of the route's set) × Mach {', '.join(format(m, 'g') for m in zs['mach'])}; "
      f"{zp['complete_cells']} of {zp['planned_cells']} cells of all {len(zp['families'])} families are complete.")
    w(f"- Two choices were made after a first rotor run, and are stated for that reason: the zone's first and last station were regenerated "
      f"with the grid starting at Re {zs['reynolds_zone_end_stations'][0]:.0f}, because the reference blade failed at 3000 RPM only where the root "
      "annuli blend toward the zone's first station; and the equal-thrust tolerance was tightened (section 6). No cell was repaired or retried.")
    w(f"- Grid, **exploratory**: {', '.join(f'{x:.0f}' for x in r['grid']['rpm'])} RPM × J = {', '.join(f'{x:g}' for x in r['grid']['advance_ratio'])}. "
      "No motor, thrust requirement or maximum speed is declared; none was invented.")
    w("- Tiers, as in the existing route: fail-closed (`bounds=\"error\"`) for J ≥ 0.2; for J = 0 and 0.1 only the clamp "
      "diagnostic exists (the root scan leaves the angle range), which is not fail-closed and counts a point only if no "
      "converged annulus state is clamped.")
    w("")
    w("### Polar coverage")
    w("")
    L.extend(nt.coverage(r))
    w(f"- The reference stations keep {pc['reference']['complete_cells']} of {pc['reference']['planned_cells']} cells, CT4's stations "
      f"{pc['CT4']['complete_cells']} of {pc['CT4']['planned_cells']}. Of the {len(drops)} dropped cells of CT4's stations thicker than 20 %, "
      f"{high_only} fail only at 6° or above, angles the zone does not reach at J ≥ 0.2 (Table R1b); the route's rule drops the whole cell.")
    w("- **How a dropped cell is handled by the route:** the family interpolates log-linearly in Reynolds number between the "
      "nearest complete cells on either side, silently. A query below the lowest or above the highest complete cell fails the "
      "rotor point (fail-closed). `rotor_compare.py` counts the bridged brackets of every solved point and lists them.")
    w(f"- Every solved point of every blade rests on some bridged bracket, the reference blade included "
      f"({min(bridged_ref)}…{max(bridged_ref)} brackets per point). This is also true of the route's own stored schedule "
      f"({min(stored_br)}…{max(stored_br)} brackets per usable point, `paired_reference_against_stored_schedule`). So † is on every "
      "number; the counts in the tables show how much.")
    w("")
    w("### Equal RPM and advance ratio")
    w("")
    L.extend(nt.grid(r, "deltas_against_reference", "Table R1. CT4 against the reference blade, same RPM and advance ratio (`rotor_comparison.json`, `deltas_against_reference`)", ["CT4"]))
    L.extend(nt.state(r))
    w(f"- **Fail-closed coverage:** the pair has totals at {len(ok)} of {len(fc)} points ({', '.join(f'{x:.0f}' for x in rpms_ok) or 'no'} RPM). "
      "Not covered: " + "; ".join(f"{k}: {', '.join(x)}" for k, x in lost.items()) + ". No number is given for these.")
    if any("reference and CT4" in k for k in lost):
        w("  - Where the reference blade fails too, the root annuli fall below the lowest complete cell of a zone-end station (Table R0); "
          "this is a limit of this study's denser schedule, not of the reference blade.")
    w(f"  - Where only the CT4 blade fails, a thick station has no complete cell at the queried Reynolds number (first failing annulus and its "
      f"data range in Table R1b). Below {lo_rpm} RPM the thick zone is outside the data the pinned route supplies.")
    if ok:
        w(f"  - At the covered points some thick stations are still evaluated between cells up to ×{f(max(d['widest_reynolds_bridge_ratio'] for d in ok))} apart "
          f"in Reynolds number (reference blade: ×{f(max(d['widest_reynolds_bridge_ratio_against'] for d in ok))}); see the last column of Table R1.")
    if ok:
        w(f"- **Where covered (fail-closed, {', '.join(f'{x:.0f}' for x in rpms_ok)} RPM, J 0.2–0.4):** thrust {rng(ok, 'd_thrust_pct')} %, "
          f"shaft power and torque {rng(ok, 'd_power_pct')} % at the same RPM. The zone's own thrust changes by {rng(ok, 'd_zone_thrust_n', 2)} N "
          f"and its shaft power by {rng(ok, 'd_zone_power_w', 1)} W.")
    if okc:
        w(f"- **Clamp diagnostic, J = 0 and 0.1 ({', '.join(f'{x:.0f}' for x in sorted({d['rpm'] for d in okc}))} RPM; not fail-closed):** thrust "
          f"{rng(okc, 'd_thrust_pct')} %, shaft power {rng(okc, 'd_power_pct')} %. At lower speeds a converged state of the CT4 blade "
          "is clamped and no number is given.")
    w(f"- The paired reference reproduces the route's stored five-anchor schedule within {rng(chk, 'd_thrust_pct', 2)} % in thrust and "
      f"{rng(chk, 'd_power_pct', 2)} % in power over the {len(chk)} points both solve (Table R2 in the appendix).")
    w("")
    w("### Equal thrust")
    w("")
    L.extend(nt.equal(r, ["CT4"]))
    w(f"- **Forward flight, fail-closed** (`aero.rpm_for_thrust`, thrust matched to {r['equal_thrust'][0]['thrust_tolerance_n']:g} N): "
      f"covered at {len(eq_ok)} of {len(eq)} what-if points (reference speed {', '.join(sorted({format(e['reference_rpm'], '.0f') for e in eq_ok})) or 'none'} RPM). "
      f"There CT4 needs {rng(eq_ok, 'rpm_ratio', 1, 100.0, -1.0)} % RPM and {rng(eq_ok, 'power_ratio', 1, 100.0, -1.0)} % shaft power for the "
      "reference's thrust. At the other points the CT4 blade has no usable bracket; no number is given.")
    if st_ok:
        w(f"- **Static, clamp diagnostic with own bisection** (the route's equal-thrust function needs a forward speed; not fail-closed): "
          f"covered at {len(st_ok)} of {len(st)} points; {rng(st_ok, 'rpm_ratio', 1, 100.0, -1.0)} % RPM, "
          f"{rng(st_ok, 'power_ratio', 1, 100.0, -1.0)} % shaft power.")
    w("")
    w("### Next to the earlier figures")
    w("")
    L.extend(nt.profile(r))
    w(nt.table(["Figure", "Value", "What it is"], [
        ["Earlier \"+68 %\"", f"{f(e0['section_cd_change_pct'], 0, True)} % ({f(e0['section_cd_alpha4_re90k_reference'], 4)} → {f(e0['section_cd_alpha4_re90k_thickest'], 4)})",
         "drag coefficient of one 2-D section (thickest against reference) at 4°, Re 90 000, Mach 0.15; not a rotor quantity"],
        ["Earlier \"about 20 % profile power\"", f"{f(e0['strip_profile_power_change_pct'], 0, True)} %",
         "strip estimate ∫ cd·c·r³ dr with one constant reference cd; one term of the power, without induced power, local angle, Reynolds or Mach; neither total rotor power nor a bound"],
        ["This study: profile-drag part of the shaft power, CT4 against reference", f"{rng(ok, 'd_profile_power_pct')} %" if ok else "not covered",
         f"same term from the BEM's own annulus states, fail-closed points ({', '.join(f'{x:.0f}' for x in rpms_ok)} RPM); † all"],
        ["This study: total shaft power at equal RPM and J", f"{rng(ok, 'd_power_pct')} % (thrust {rng(ok, 'd_thrust_pct')} %)" if ok else "not covered", "fail-closed points; † all"],
        ["This study: total shaft power at equal thrust and speed", f"{rng(eq_ok, 'power_ratio', 1, 100.0, -1.0)} %" if eq_ok else "not covered", f"{len(eq_ok)} covered what-if points; † all"]]))
    w("")
    w("The earlier strip estimate and the BEM's profile-drag term are the same kind of quantity and can be compared directly; the other rows "
      "answer different questions. The profile-drag part is "
      f"{min(share):.0f}–{max(share):.0f} % of the reference's shaft power at the fail-closed points (Table R3), so a change of that part "
      "changes the total by that fraction of it; at equal RPM the thick zone "
      "also changes the thrust and with it the induced part.")
    w("")
    w("### What this comparison cannot show")
    w("")
    for x in r["not_modelled"]:
        w(f"- Not modelled: {x}.")
    w("- It compares **smooth sections only**. CT1 keeps the reference section but puts 1.3 mm steps, a root block, slot openings and "
      "hardware in the flow; none of that is modelled, so this comparison **cannot rank the complete joints** CT1 and CT4.")
    w(f"- It says nothing below {lo_rpm} RPM for the CT4 blade (fail-closed), which is where the section results of section 2 are worst.")
    w("- Every rotor number rests on bridged polar cells and on 2-D solutions that are partly not attached (section 2). "
      "The differences found are small compared with these limits; their sign is more credible than their size.")
    w("")
    w("## 4. Ways to reduce the thickness burden: quantified, not selected")
    w("")
    w("Same route, same grid, same rules. Each option is a what-if section change; none was built as a solid, swept, weighed or strength-checked.")
    w("")
    w("#### Table O0. Options in one view (`zone_variants.json`, `rotor_comparison.json`; detailed rows in Tables O3–O6 of the appendix)")
    w("")
    w(nt.table(["Option", "Largest t/c [%]", "Against CT4 [points]", "Span with t/c > 20 % [mm]", "Complete polar cells", "Fail-closed points solved (J ≥ 0.2)",
                "Equal RPM against CT4: points, ranges", "Equal thrust against CT4: points, power", "Equal thrust against reference: points, power"], orow))
    w("")
    w("\"Equal thrust\" columns: forward-flight what-if points, fail-closed. CT4 itself: " + f"{solved_ct4}/{len(fc)} fail-closed points solved, "
      f"{len(eq_ok)} equal-thrust points, {rng(eq_ok, 'power_ratio', 1, 100.0, -1.0)} % power against the reference.")
    w("")
    L.extend(nt.options(v, r))
    w(f"- **(a) Hinge plane aligned with the section's middle** (`A_plane_aligned`): the drift term of `zone_scale`'s `need()` removed at "
      f"every station. The drift is {', '.join(f'{f(abs(x), 2)} mm at v = {k} mm' for k, x in ct4v['section_middle_off_plane_mm'].items())}. "
      f"Largest scale {f(ct4v['max_scale'], 3)} → {f(A['max_scale'], 3)}, largest thickness ratio {f(100 * A['max_thickness_ratio_minus_CT4'], 1, True)} points: "
      "the thickest station is the one just past the hole, where the drift is small. The root station, where the drift is largest, gains more: "
      f"scale {f(ct4v['control_points_v_scale'][1][1], 3)} → {f(A['control_points_v_scale'][1][1], 3)}, largest thickness "
      f"{f(ct4v['max_thickness_mm'], 2)} → {f(A['max_thickness_mm'], 2)} mm, span above 20 % {f(ct4v['span_thickness_ratio_over_0p20_mm'], 1)} → "
      f"{f(A['span_thickness_ratio_over_0p20_mm'], 1)} mm. "
      "No single flat plane removes the drift everywhere: this is an upper bound. "
      "Cost: a re-oriented hinge axis changes the fold path, the travel, the stop and the seating lever. "
      "To re-verify: fold sweep and clearance, seating, loads, hand rows, contact FE, specimen.")
    w(f"- **(b) Larger chord in the zone** (`B_chord_110`, `B_chord_115`): the same {f(ct4v['knuckle_thickness_mm'], 1)} mm knuckle in a chord "
      f"10 % / 15 % larger. Largest thickness ratio {f(100 * B10['max_thickness_ratio_minus_CT4'], 1, True)} / "
      f"{f(100 * B15['max_thickness_ratio_minus_CT4'], 1, True)} points; the span above 20 % shrinks from "
      f"{f(ct4v['span_thickness_ratio_over_0p20_mm'], 1)} to {f(B10['span_thickness_ratio_over_0p20_mm'], 1)} / {f(B15['span_thickness_ratio_over_0p20_mm'], 1)} mm. "
      "Reynolds number rises with the chord. Cost: a new planform (no longer the reference blade), more area and mass at the joint, "
      "wider cheeks and tongue, changed edge distances and therefore fold travel and folded size. "
      "To re-verify: everything in the joint study (frame, sweep, travel, mass, loads, strength, FE) and the rotor itself, since thrust at a given RPM changes.")
    w(f"- **(c) Thinner knuckle** (`C_CT2-t60`, `C_CT2-t56`, the stored candidates CT2-t60 and CT2-t56): "
      f"{f(sc['CT2-t60']['knuckle_thickness_mm'], 1)} / {f(sc['CT2-t56']['knuckle_thickness_mm'], 1)} mm instead of {f(sc['CT4']['knuckle_thickness_mm'], 1)} mm. "
      "They are CT2 derivatives, not CT4 derivatives: their stack is split differently and their rim does not thin, so their zone is not "
      "simply a thinner CT4 zone (Table O1). Strength cost in the stored record (Table O2, screening estimates, exploratory material): "
      f"cheek net section {f(sc['CT4']['sections_mm2']['cheek_net'], 1)} mm² (CT4) against {f(sc['CT2-t60']['sections_mm2']['cheek_net'], 1)} / "
      f"{f(sc['CT2-t56']['sections_mm2']['cheek_net'], 1)} mm²; cheek-root stress under the matched load "
      f"{f(sc['CT4']['matched_load_stress_mpa']['cheek_root'], 1)} MPa against {f(sc['CT2-t60']['matched_load_stress_mpa']['cheek_root'], 1)} / "
      f"{f(sc['CT2-t56']['matched_load_stress_mpa']['cheek_root'], 1)} MPa. CT4 exists because the contact FE showed the cheek skin carrying the peak; "
      "a thinner knuckle gives that back. CT2-t60's stored fold sweep also has an unresolved blocked pose at "
      f"{', '.join(f(x, 0) for x in sc['CT2-t60']['sweep_failed_poses_deg']) or '–'}°. "
      "To re-verify: contact FE of cheeks and root, fold sweep, seating, specimen pull.")
    w("")
    common = [e for e in r["equal_thrust"] + r["static_equal_thrust_clamp_diagnostic"] if "power_ratio_against_CT4" in e]
    fwd = [e for e in r["equal_thrust"] if "power_ratio_against_CT4" in e]
    worse = [e for e in common if e["power_ratio_against_CT4"] >= 1.0]
    ct4_at = [e for e in eq_ok if (e["speed_m_s"], e["reference_rpm"]) in {(x["speed_m_s"], x["reference_rpm"]) for x in fwd}]
    solved = lambda n: sum(row(n, "error", d["rpm"], d["J"])["status"] == "ok" for d in fc)
    more = [n for n in opts if n in r["variants_solved"] and solved(n) > solved("CT4")]
    w("**Reading.**")
    w("")
    w(f"- Equal thrust is the fair measure (a larger chord gives more thrust at the same RPM). Where an option and CT4 are both covered "
      f"({len(fwd)} forward-flight rows over all options, Table O5; {len(common) - len(fwd)} static clamp-diagnostic rows, Table O6), the option needs "
      f"{rng(common, 'power_ratio_against_CT4', 1, 100.0, -1.0)} % shaft power against CT4"
      + (": less in every row." if not worse else f"; in {len(worse)} rows it needs as much or more.")
      + f" CT4's own penalty against the reference at those forward-flight points is {rng(ct4_at, 'power_ratio', 1, 100.0, -1.0)} %. "
      "So the options recover part of a penalty that is itself a few percent of shaft power.")
    w(f"- {len(more)} of the {len(opts)} options ({', '.join(more) or 'none'}) are solved fail-closed at more points than CT4, at lower speeds (Table O0). "
      "That shows the pinned route finds complete polars for the thinner sections at lower Reynolds numbers. It does not show how much better "
      "the rotor is there: CT4 has no number at those speeds to compare with.")
    w("- All of these numbers rest on bridged cells and on 2-D solutions that are partly not attached. A difference of one or two percent of "
      "shaft power between smooth-section variants supports a direction (thinner costs less) more than a size.")
    w("- Each option has a geometric or structural cost that is not evaluated here. On these numbers alone none shows an improvement large "
      "enough to justify a new revision. CT4 stays the baseline.")
    w("")
    appendix = [*nt.grid(r, "deltas_against_reference", "Table O3. Options against the reference blade, same RPM and advance ratio (`deltas_against_reference`)", opts),
                *nt.grid(r, "deltas_against_CT4", "Table O4. Options against CT4, same RPM and advance ratio (`deltas_against_CT4`)", opts),
                *(ln.replace("Table R4", "Table O5").replace("Table R5", "Table O6") for ln in nt.equal(r, opts))]
    w("## 5. What could not be established")
    w("")
    w(f"- Any fail-closed rotor number for the CT4 blade below {lo_rpm} RPM: the pinned route supplies no complete polar cell there for some "
      "thick station (Table R1b names the station and the available Reynolds range). Missing: polars of the thick sections that converge over the "
      "whole -6…12° grid at those Reynolds numbers, or a declared and reviewed change of the route's cell rule or angle grid.")
    w("- Whether the real thick sections separate at low Reynolds number. The 2-D solutions do (section 2), with free transition at n_crit 9. "
      "Missing: a declared transition assumption for a printed blade in rotor flow, or a measurement.")
    w(f"- The flow at the cells that never converged ({'; '.join(never) or 'none'}).")
    w("- A panel-count study through the pinned route: the adapter has no such option. It was done with a labelled direct driver instead.")
    w("- Static and J = 0.1 results on the fail-closed tier: the route's angle grid ends at 12° and the root scan starts above it. Only the clamp diagnostic exists there.")
    w("- A ranking of CT1 against CT4, the effect of the slot, steps, gaps and hardware, and any three-dimensional effect of a short thick zone.")
    w("- A motor match, a thrust margin or a maximum speed: none is declared.")
    w("")
    w("## 6. Observations on the existing code and stored results")
    w("")
    w(f"- `aero_zone.py` says its Reynolds numbers are those \"the joint station sees near the 6000 rpm reference case\". Without induction the joint "
      f"station (r = 99 mm) is at Re {env[(6000.0, 99.0)]['reynolds']:.0f} at 6000 RPM, above the highest Reynolds number of the stored set, and at "
      f"Re {env[(3000.0, 99.0)]['reynolds']:.0f} at 3000 RPM (Table E1). The stored Re {s['plan']['reynolds'][0]:.0f} cells therefore correspond to a speed "
      "below 3000 RPM at that station, not to \"below roughly 4000 RPM\" as the stored README reads.")
    w("- `aero_zone.json` keeps points that follow a non-converged angle in the same XFOIL session (thickest section, Re 60 000: 6…12° after the failed 4°). "
      f"Those points start from an unfinished boundary layer; at 6° the attempts here span cl {f(cell(full, 60e3, 6.0)['cl']['min'], 3)} … {f(cell(full, 60e3, 6.0)['cl']['max'], 3)}.")
    w("- The stored README calls the 20 % strip estimate \"a rough bound on one term\". It is not a bound: it uses one cd per thickness at 4° and Re 90 000 "
      "for all radii, and the thick sections' drag is higher and partly unavailable at lower Reynolds numbers.")
    w("- `PolarFamily` bridges a dropped cell by interpolating between its neighbours without any flag, and `aero.usable` does not see it. "
      "For the reference families this is the documented intent (a dense grid so that an isolated failed cell leaves a neighbour); for thick "
      "sections several adjacent cells drop and a bracket can span a wide Reynolds range (Table R1b).")
    w("- `aero.equal_thrust` uses `rpm_for_thrust`'s default thrust tolerance of 0.01 N. At the lowest-thrust what-if point this is "
      f"{100 * 0.01 / tmin:.1f} % of the thrust ({f(tmin)} N), the size of the differences in section 3; a tighter tolerance was passed here.")
    w(f"- The route drops a whole cell when any of the ten angles fails. {high_only} of the {len(drops)} dropped cells of CT4's thick stations fail only at "
      "6° or above (`zone_polars.json`, `failures`), so converged low-angle points are discarded with them. This is the route's declared rule, noted here because it sets the coverage of section 3.")
    w("- `candidates.json` has no top-level `matched_load` or `reference_design_sha256` (`study.py` writes them only when run without names).")
    w("")
    w("## 7. Reproduce")
    w("")
    w("From the repository root, with the pinned XFOIL bundle at `~/pyf-work/xfoil/preflight` (Linux x86_64):")
    w("")
    w("```bash")
    for t in ("xfoil_sensitivity.py   # 192 XFOIL sessions, about 4 minutes on 5 workers", "zone_blades.py         # geometry",
              "rotor_polars.py        # about 3600 XFOIL sessions, about 40 minutes on 5 workers; keeps families already in zone_polars.json",
              "rotor_compare.py       # BEM, a few minutes", "write_notes.py         # this file"):
        w(f"./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/{t}")
    w("```")
    w("")
    w("## Appendix: paired reference check, detailed rows of the options, Reynolds envelope")
    w("")
    w("#### Table R2. Paired reference against the route's stored five-anchor schedule (`rotor_comparison.json`, `paired_reference_against_stored_schedule`)")
    w("")
    w(nt.table(["RPM", "J", "Tier", "Both usable", "ΔT [%]", "ΔP [%]", "Bridged brackets, stored schedule / paired schedule"],
               [[f"{c['rpm']:.0f}", f"{c['J']:g}", "fail-closed" if c["bounds"] == "error" else "clamp diagnostic", "yes" if c["both_usable"] else "no",
                 f(c.get("d_thrust_pct"), 2, True), f(c.get("d_power_pct"), 2, True),
                 f"{c['stored_schedule_bridged_brackets']} / {c['paired_bridged_brackets']}"] for c in r["paired_reference_against_stored_schedule"]]))
    w("")
    L.extend(appendix)
    w("#### Table E1. No-induction Reynolds and Mach numbers at zone stations")
    w("")
    w(nt.table(["RPM", "r [mm]", "Chord [mm]", "Re (no induction, J = 0)", "Mach"],
               [[f"{x['rpm']:.0f}", f(x["radius_mm"], 1), f(x["chord_mm"], 1), f"{x['reynolds']:.0f}", f(x["mach"], 3)]
                for x in r["envelope_no_induction"] if x["J"] == 0.0]))
    w("")
    w("`rotor_comparison.json`, `envelope_no_induction` (`aero.envelope_rows`).")
    w("")
    text = "\n".join(L).replace("\n## Table ", "\n#### Table ")
    (OUT / "AERO_NOTES.md").write_text(text + "\n", encoding="utf-8")
    print("saved", OUT / "AERO_NOTES.md", len(L), "lines")


if __name__ == "__main__":
    main()
