"""Rotor-level comparison of the reference blade, the blade with CT4's thickened joint zone, and the what-if options.

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/rotor_compare.py

Needs ``zone_polars.json`` (``rotor_polars.py``). Reuses the project's rotor route unchanged
(``pyfoldable.prototype.aero``: ``run_point``, ``usable``, ``equal_thrust``, ``SETTINGS``, ``ATMOSPHERE``; the BEM
kernel queries every annulus's polar at its own Reynolds and Mach number). Nothing here is a new BEM.

Blades: chord, twist and camber line of the reference blade everywhere (a chord option changes the chord inside the
zone only). Polar schedule of every blade: the stored reference families outside the zone, and inside it one family
per anchor of ``zone_blades`` (the reference blade gets scale-1 families at the same anchors, so the two blades
differ in the thickness scale only). The stored anchor that lies inside the zone (30 mm chord) is not used.

Grid: exploratory. No motor, thrust requirement or maximum speed is declared; the speeds are what-if values.

- fail-closed tier (``bounds="error"``): a point with any polar query outside the data fails and has no totals;
- clamp diagnostic (``bounds="clamp"``): counted only if no converged annulus state is clamped; not fail-closed;
- coverage: for every solved point, each annulus's two anchor families are checked for Reynolds or Mach brackets
  that span a failed (dropped) polar cell. Such a point is marked ``bridged``: its total rests on interpolation
  across a missing cell.

Outputs: ``rotor_comparison.json``, ``rotor_spanwise.json``, ``rotor_comparison.png`` (``--figure-only`` redraws the
figure from the saved rows). Numerical, unqualified.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from bisect import bisect_right
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from pyfoldable.core import PolarFamily, PolarTable
from pyfoldable.core.airfoil import airfoil_coordinate_sha256
from pyfoldable.core.polar_spanwise import SpanwisePolarAnchor, SpanwisePolarSchedule
from pyfoldable.prototype import aero

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zone_blades as zb  # noqa: E402

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parents[1]
STORED_POLARS = ROOT / "reports/prototype_13in_20261118/aero/polars_printable_section.json"
STORED_ZONE = zb.STORED / "aero_zone.json"
RPMS = (3000.0, 4000.0, 5000.0, 6000.0, 7000.0)
ADVANCE = (0.0, 0.1, 0.2, 0.3, 0.4)
EQUAL_THRUST_POINTS = aero.EQUAL_THRUST_POINTS            # (forward speed m/s, reference RPM), the route's own what-if set
STATIC_RPM = (4000.0, 5000.0, 6000.0)
WORKERS = 5
THRUST_TOL_N = 1e-4
RHO, MU = aero.ATMOSPHERE["air_density_kg_m3"], aero.ATMOSPHERE["dynamic_viscosity_pa_s"]
_ctx = {}


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def context() -> dict:
    """Designs, families and schedules, built once per process."""
    if _ctx:
        return _ctx
    d = zb.design()
    stored = json.loads(STORED_POLARS.read_text(encoding="utf-8"))
    aero.check_record(ROOT, stored)                          # the stored record must match the current route
    outer = sorted((aero.radius_at_chord(d, c), f"stored c{c:g} mm", f) for c, f in aero.families_from_record(d, stored).items())
    zone = json.loads((OUT / "zone_polars.json").read_text(encoding="utf-8"))
    zfam = {}
    for k, f in zone["families"].items():
        sha = airfoil_coordinate_sha256(zb.airfoil(d, f["chord_mm"], f["scale"]))
        if sha != f["coordinate_sha256"] or any(t["metadata"].get("airfoil_coordinate_sha256") != sha for t in f["tables"]):
            raise ValueError(f"zone_polars.json family {k} does not belong to the current section; regenerate it.")
        if f["tables"]:
            zfam[k] = PolarFamily(tuple(PolarTable(**{**t, **{q: tuple(t[q]) for q in ("alpha_rad", "cl", "cd", "cm")}})
                                        for t in f["tables"]))
    planned = {name: (aero.REYNOLDS, aero.MACH) for _, name, _ in outer}
    planned.update({k: (tuple(f["reynolds_planned"]), tuple(f["mach_planned"])) for k, f in zone["families"].items()})
    R = d.planform.tip_radius_mm
    variants, anchors, schedules, designs, missing = {}, {}, {}, {}, {}
    for name in zb.VARIANTS:
        v = zb.variant(d, name)
        z0, z1 = v["zone_radius_mm"]
        gone = [zb.key(a) for a in v["anchors"] if zb.key(a) not in zfam]
        variants[name], designs[name], missing[name] = v, zb.blade_design(d, v), gone
        if gone:                                             # a station without any complete cell: no schedule, no rotor number
            continue
        an = ([a for a in outer if a[0] < z0 - 1e-9] + [(a["radius_mm"], zb.key(a), zfam[zb.key(a)]) for a in v["anchors"]]
              + [a for a in outer if a[0] > z1 + 1e-9])
        anchors[name] = an
        schedules[name] = SpanwisePolarSchedule(f"{name}:zone-schedule", tuple(SpanwisePolarAnchor(r / R, f) for r, _, f in an))
    _ctx.update(d=d, stored=stored, zone=zone, outer=outer, planned=planned, variants=variants, anchors=anchors,
                schedules=schedules, designs=designs, missing=missing,
                stored_schedule=aero.schedule(d, aero.families_from_record(d, stored)))
    return _ctx


def bridged(row: dict, anchors: list, planned: dict, zone_mm) -> list:
    """Brackets of the converged annulus states that span a dropped polar cell:
    [r_mm, family, 'reynolds' | 'mach', level below, level above, planned levels skipped, in zone]."""
    out, radii = [], [a[0] for a in anchors]
    for e in row.get("elements", []):
        r = e["r_mm"]
        i = min(max(bisect_right(radii, r) - 1, 0), len(anchors) - 2)
        for _, name, fam in anchors[i:i + 2]:               # the two families the schedule blends at this radius
            res, machs = planned[name]
            have = sorted({t.mach for t in fam.tables})
            lo, hi = max((m for m in have if m <= e["mach"]), default=None), min((m for m in have if m >= e["mach"]), default=None)
            if lo is None or hi is None:
                continue                                     # outside the data: the row is already clamped or failed
            skipped = [m for m in machs if lo < m < hi]
            if skipped:
                out.append([round(r, 2), name, "mach", lo, hi, len(skipped), zone_mm[0] <= r <= zone_mm[1]])
            for m in {lo, hi}:
                grid = sorted(t.reynolds for t in fam.tables if t.mach == m)
                a, b = max((x for x in grid if x <= e["reynolds"]), default=None), min((x for x in grid if x >= e["reynolds"]), default=None)
                if a is None or b is None:
                    continue
                skipped = [x for x in res if a < x < b]
                if skipped:
                    out.append([round(r, 2), f"{name} M{m:g}", "reynolds", a, b, len(skipped), zone_mm[0] <= r <= zone_mm[1]])
    return out


def enrich(row: dict, name: str) -> dict:
    """Coverage label and the profile-drag part of the shaft power for a solved row; ``elements`` stay in the row."""
    c = context()
    zone = c["variants"][name]["zone_radius_mm"]
    row["design"] = name
    if row["status"] != "ok":
        row["coverage"] = "not covered"
        return row
    br = bridged(row, c["anchors"][name], c["planned"], zone)
    q = qp = qz = 0.0
    for e in row["elements"]:                                # dQ = B q c (cl sin(phi) + cd cos(phi)) r dr, phi = twist - alpha
        ch = e["chord_mm"] / 1e3
        w = e["reynolds"] * MU / (RHO * ch)
        phi = math.radians(e["twist_deg"] - e["alpha_deg"])
        k = 2 * 0.5 * RHO * w * w * ch * e["r_mm"] / 1e3 * e["width_mm"] / 1e3
        q += k * (e["cl"] * math.sin(phi) + e["cd"] * math.cos(phi))
        qp += k * e["cd"] * math.cos(phi)
        qz += e["dQ_dr_nm_per_m"] * e["width_mm"] / 1e3 if zone[0] <= e["r_mm"] <= zone[1] else 0.0
    omega = 2 * math.pi * row["rpm"] / 60.0
    zel = [e for e in row["elements"] if zone[0] <= e["r_mm"] <= zone[1]]
    row.update({
        "coverage": ("clamped" if not aero.usable(row) else "bridged" if br else "complete"),
        "bridged_brackets": len(br), "bridged_brackets_in_zone": sum(b[6] for b in br),
        "widest_reynolds_bridge_ratio": max((b[4] / b[3] for b in br if b[2] == "reynolds"), default=None),
        "bridged_cells": sorted({(b[1], b[2], b[3], b[4]) for b in br}),
        "profile_power_w": omega * qp, "torque_closure_rel": abs(q - row["torque_nm"]) / abs(row["torque_nm"]),
        "zone_power_w": omega * qz, "zone_annuli": len(zel),
        "zone_alpha_deg": [min(e["alpha_deg"] for e in zel), max(e["alpha_deg"] for e in zel)],
        "zone_reynolds": [min(e["reynolds"] for e in zel), max(e["reynolds"] for e in zel)],
        "zone_mach": [min(e["mach"] for e in zel), max(e["mach"] for e in zel)]})
    return row


def grid_job(name: str) -> dict:
    c = context()
    if name not in c["schedules"]:
        return {"name": name, "rows": [], "equal_thrust": [], "static": []}
    d, pol, zone = c["designs"][name], c["schedules"][name], c["variants"][name]["zone_radius_mm"]
    rows = [enrich(aero.run_point(d, pol, rpm, J, bounds=b, zone_mm=zone), name)
            for b in ("error", "clamp") for rpm in RPMS for J in ADVANCE]
    return {"name": name, "rows": rows}


def thrust_job(task) -> dict:
    """Equal thrust at equal forward speed, fail-closed: ``aero.equal_thrust``'s steps (the reference's thrust at its
    RPM, then ``aero.rpm_for_thrust`` for each blade) with a tighter thrust tolerance than its default 0.01 N, which is
    of the size of the differences looked for here. The matched point is solved once more for its coverage."""
    name, speed, ref_rpm = task
    c = context()
    D = c["d"].planform.diameter_mm / 1000.0
    zone = c["variants"][name]["zone_radius_mm"]
    r0 = aero.run_point(c["designs"]["reference"], c["schedules"]["reference"], ref_rpm, speed / (ref_rpm / 60.0 * D))
    base = {"reference_rpm": ref_rpm, "speed_m_s": speed, "thrust_tolerance_n": THRUST_TOL_N}
    if not aero.usable(r0):
        return {"name": name, "rows": [{**base, "design": k, "status": "not covered",
                                        "reason": "reference point: " + (r0.get("reason") or "polar data clamped")[:200]}
                                       for k in ("reference", name)]}
    out = []
    for k in ("reference", name):
        r = aero.rpm_for_thrust(c["designs"][k], c["schedules"][k], r0["thrust_n"], speed, tol_n=THRUST_TOL_N)
        r = {kk: (float(v) if isinstance(v, (np.floating, float)) else v) for kk, v in r.items()}
        if r["status"] == "ok":
            m = enrich(aero.run_point(c["designs"][k], c["schedules"][k], r["rpm"], r["J"], zone_mm=zone), k)
            r.update(rpm_ratio=r["rpm"] / ref_rpm, power_ratio=r["power_w"] / r0["power_w"])
            r.update({kk: m[kk] for kk in ("coverage", "bridged_brackets", "bridged_brackets_in_zone", "widest_reynolds_bridge_ratio",
                                           "torque_nm", "profile_power_w", "zone_reynolds", "zone_alpha_deg")})
        out.append({**base, "design": k, **r})
    return {"name": name, "rows": out}


def static_job(task) -> dict:
    """Static thrust matched by bisection on the clamp diagnostic. Not the route's equal-thrust function (that one
    needs a forward speed) and not fail-closed: every evaluation must have no clamped converged state."""
    name, rpm0 = task
    c = context()
    zone = c["variants"][name]["zone_radius_mm"]
    f = lambda d, k, rpm: enrich(aero.run_point(d, c["schedules"][k], rpm, 0.0, bounds="clamp", zone_mm=zone), k)
    ref = f(c["designs"]["reference"], "reference", rpm0)
    base = {"design": name, "reference_rpm": rpm0, "basis": "clamp diagnostic, own bisection"}
    if not aero.usable(ref):
        return {**base, "status": "not covered", "reason": "reference point"}
    t = ref["thrust_n"]
    ok = [x for x in (f(c["designs"][name], name, k * rpm0) for k in np.linspace(0.92, 1.12, 11)) if aero.usable(x)]
    pair = next(((a, b) for a, b in zip(ok, ok[1:]) if (a["thrust_n"] - t) * (b["thrust_n"] - t) <= 0), None)
    if pair is None:
        return {**base, "status": "not covered", "reason": f"no usable bracket in 0.92-1.12 x reference RPM ({len(ok)}/11 grid points usable)"}
    a, b = pair
    for _ in range(40):
        m = f(c["designs"][name], name, 0.5 * (a["rpm"] + b["rpm"]))
        if not aero.usable(m):
            return {**base, "status": "not covered", "reason": f"midpoint {m['rpm']:.0f} RPM not usable"}
        if abs(m["thrust_n"] - t) <= THRUST_TOL_N:
            break
        a, b = (a, m) if (a["thrust_n"] - t) * (m["thrust_n"] - t) <= 0 else (m, b)
    return {**base, "status": "ok", "rpm": m["rpm"], "thrust_n": m["thrust_n"], "power_w": m["power_w"],
            "reference_thrust_n": t, "reference_power_w": ref["power_w"], "rpm_ratio": m["rpm"] / rpm0,
            "power_ratio": m["power_w"] / ref["power_w"], "figure_of_merit": m["figure_of_merit"],
            "reference_figure_of_merit": ref["figure_of_merit"],
            "coverage": m["coverage"], "reference_coverage": ref["coverage"],
            "bridged_brackets_in_zone": m["bridged_brackets_in_zone"],
            "reference_bridged_brackets_in_zone": ref["bridged_brackets_in_zone"]}


def deltas(rows: list, base: str) -> list:
    """Every variant against ``base`` at the same RPM, J and tier; numbers only where both points are usable."""
    by = {(r["design"], r["bounds"], r["rpm"], r["J"]): r for r in rows}
    out = []
    for (name, bounds, rpm, J), r in by.items():
        b = by.get((base, bounds, rpm, J))
        if name == base or b is None:
            continue
        row = {"design": name, "against": base, "bounds": bounds, "rpm": rpm, "J": J, "coverage": r["coverage"],
               "coverage_against": b["coverage"], "both_usable": aero.usable(r) and aero.usable(b),
               "reason": r.get("reason") or b.get("reason") or ""}
        if row["both_usable"]:
            pct = lambda q: 100.0 * (r[q] / b[q] - 1.0) if b[q] > 0 else None       # no ratio to a non-positive base
            row.update({"thrust_n": r["thrust_n"], "thrust_n_against": b["thrust_n"], "power_w": r["power_w"],
                        "torque_nm": r["torque_nm"], "torque_nm_against": b["torque_nm"],
                        "power_w_against": b["power_w"], "d_thrust_pct": pct("thrust_n"), "d_torque_pct": pct("torque_nm"),
                        "d_power_pct": pct("power_w"), "d_profile_power_pct": pct("profile_power_w"),
                        "d_profile_power_pct_of_total_power": 100.0 * (r["profile_power_w"] - b["profile_power_w"]) / b["power_w"],
                        "profile_share_of_power": r["profile_power_w"] / r["power_w"] if r["power_w"] > 0 else None,
                        "profile_share_of_power_against": b["profile_power_w"] / b["power_w"] if b["power_w"] > 0 else None,
                        "d_zone_thrust_n": r["zone_thrust_n"] - b["zone_thrust_n"], "d_zone_power_w": r["zone_power_w"] - b["zone_power_w"],
                        "eta": r["eta"], "eta_against": b["eta"],
                        "d_eta": None if None in (r["eta"], b["eta"]) else r["eta"] - b["eta"],
                        "figure_of_merit": r["figure_of_merit"], "figure_of_merit_against": b["figure_of_merit"],
                        "rests_on_bridged_cells": "bridged" in (r["coverage"], b["coverage"]),
                        "bridged_brackets_in_zone": r["bridged_brackets_in_zone"],
                        "bridged_brackets_in_zone_against": b["bridged_brackets_in_zone"],
                        "bridged_brackets": r["bridged_brackets"], "bridged_brackets_against": b["bridged_brackets"],
                        "widest_reynolds_bridge_ratio": r["widest_reynolds_bridge_ratio"],
                        "widest_reynolds_bridge_ratio_against": b["widest_reynolds_bridge_ratio"]})
        out.append(row)
    return out


def earlier_numbers(d) -> dict:
    """The two figures quoted earlier, recomputed from the stored ``aero_zone.json`` so they sit next to the rotor
    numbers: the section drag change at one operating point, and ``report.py``'s strip estimate."""
    z = json.loads(STORED_ZONE.read_text(encoding="utf-8"))
    cd = {s["thickness_ratio"]: next(q["cd"] for p in s["polars"] if p["reynolds"] == 90e3 for q in p["points"]
                                     if q["alpha_deg"] == 4.0 and q["usable"]) for s in z["sections"]}
    tcs, cds = zip(*sorted(cd.items()))
    scale_of, _ = zb.clevis.zone_scale(d, zb.study.spec_of("CT4"))
    rr = np.linspace(d.hub_radius_mm, d.planform.tip_radius_mm, 600)
    chord = np.array([d.section(r)[0] for r in rr])
    cdr = np.interp([min(tcs[0] * scale_of(r), tcs[-1]) for r in rr], tcs, cds)
    w = chord * rr ** 3
    trapz = getattr(np, "trapezoid", None) or np.trapz
    return {"source": str(STORED_ZONE.relative_to(ROOT)), "sha256": _sha(STORED_ZONE.read_bytes()),
            "section_cd_alpha4_re90k_reference": cds[0], "section_cd_alpha4_re90k_thickest": cds[-1],
            "section_cd_change_pct": 100.0 * (cds[-1] / cds[0] - 1.0),
            "section_cd_meaning": "2-D drag coefficient of one section at 4 deg, Re 90 000, Mach 0.15; not a rotor quantity",
            "strip_profile_power_change_pct": 100.0 * float(trapz((cdr - cds[0]) * w, rr) / trapz(cds[0] * w, rr)),
            "strip_meaning": "report.py's estimate: integral of cd c r^3 over the blade with one constant reference cd "
                             "(4 deg, Re 90 000) everywhere; one term of the power, no induced power, no local angle, "
                             "Reynolds or Mach; neither total rotor power nor a bound"}


def envelope(d) -> list:
    """No-induction Reynolds and Mach at three zone stations (``aero.envelope_rows``), for reading the section cells."""
    R = d.planform.tip_radius_mm
    return [{**x, "radius_mm": x["r_over_R"] * R}
            for x in aero.envelope_rows(d, RPMS, (0.0, 0.4), tuple(r / R for r in (62.2, 78.2, 99.0, 104.6, 127.8)))]


def figure(rows, eq, variants):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 3, figsize=(17, 5.2))
    col = dict(zip(variants, ("#4C78A8", "#E45756", "#F58518", "#54A24B", "#2E7D32", "#B279A2", "#7B4F9E")))
    dl = [r for r in deltas(rows, "reference") if r["both_usable"]]
    for name in variants:
        if name == "reference":
            continue
        for bounds, mk in (("error", "o"), ("clamp", "s")):
            pts = [r for r in dl if r["design"] == name and r["bounds"] == bounds and (bounds == "error" or r["J"] <= 0.1)]
            if pts:
                ax[0].scatter([r["rpm"] + 600 * (r["J"] - 0.2) for r in pts], [r["d_power_pct"] for r in pts], marker=mk, s=22,
                              edgecolors=col[name], facecolors=["none" if r["rests_on_bridged_cells"] else col[name] for r in pts],
                              label=name if bounds == "error" else None)
    ax[0].axhline(0, color="0.4", lw=0.8)
    ax[0].set(xlabel="RPM (offset by J; squares: clamp diagnostic; hollow: bridged cells)",
              ylabel="shaft power against reference, same RPM and J [%]", title="Equal RPM and advance ratio")
    ax[0].legend(fontsize=7)
    ax[0].grid(alpha=0.3)
    names = [n for n in variants if n != "reference"]
    for i, name in enumerate(names):
        pts = [r for r in eq if r["design"] == name and r.get("status") == "ok"]
        if pts:
            ax[1].scatter([i + 0.08 * (names.index(name) - 2.5) for i in (EQUAL_THRUST_POINTS.index((r["speed_m_s"], r["reference_rpm"])) for r in pts)],
                          [100 * (r["power_ratio"] - 1) for r in pts], edgecolors=col[name], s=26, label=name,
                          facecolors=["none" if r["coverage"] == "bridged" else col[name] for r in pts])
    ax[1].set_xticks(range(len(EQUAL_THRUST_POINTS)), [f"{s:g} m/s\n{r:.0f} RPM" for s, r in EQUAL_THRUST_POINTS])
    ax[1].legend(fontsize=7)
    ax[1].axhline(0, color="0.4", lw=0.8)
    ax[1].set(xlabel="forward speed / reference RPM (what-if; hollow: bridged cells)", ylabel="shaft power at equal thrust against reference [%]",
              title="Equal thrust at equal forward speed (fail-closed)")
    ax[1].grid(alpha=0.3)
    for name in ("reference", "CT4"):
        r = next((r for r in rows if r["design"] == name and r["bounds"] == "error" and r["rpm"] == 6000.0 and r["J"] == 0.2
                  and r["status"] == "ok"), None)
        if r:
            ax[2].plot([e["r_mm"] for e in r["elements"]], [e["cd"] for e in r["elements"]], color=col[name], label=f"{name} cd")
            ax[2].plot([e["r_mm"] for e in r["elements"]], [e["cl"] / 40 for e in r["elements"]], color=col[name], ls="--", label=f"{name} cl / 40")
    z = variants["CT4"]["zone_radius_mm"]
    ax[2].axvspan(z[0], z[1], color="0.5", alpha=0.1)
    ax[2].set(xlabel="r [mm] (shaded: thickened zone)", ylabel="[-]", title="Section state along the span, 6000 RPM, J = 0.2 (what-if)")
    ax[2].legend(fontsize=7)
    ax[2].grid(alpha=0.3)
    fig.suptitle("Smooth sections only, strip theory, 2-D XFOIL polars: numerical, unqualified. Steps, slot, gaps, hardware "
                 "and 3-D flow are not modelled.", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "rotor_comparison.png", dpi=110)


def main():
    if "--figure-only" in sys.argv:                          # redraw from the saved rows; nothing is solved again
        out = json.loads((OUT / "rotor_comparison.json").read_text(encoding="utf-8"))
        span = json.loads((OUT / "rotor_spanwise.json").read_text(encoding="utf-8"))["rows"]
        el = {(x["design"], x["bounds"], x["rpm"], x["J"]): x["elements"] for x in span}
        rows = [{**x, "elements": el.get((x["design"], x["bounds"], x["rpm"], x["J"]), [])} for x in out["rows"]]
        figure(rows, out["equal_thrust"], {n: zb.variant(zb.design(), n) for n in zb.VARIANTS})
        return
    c = context()
    d, names = c["d"], [n for n in zb.VARIANTS if n in c["schedules"]]
    with Pool(WORKERS) as pool:
        grid = pool.map(grid_job, names)
        eq = pool.map(thrust_job, [(n, s, r) for n in names if n != "reference" for s, r in EQUAL_THRUST_POINTS])
        static = pool.map(static_job, [(n, r) for n in names if n != "reference" for r in STATIC_RPM])
    rows = [r for g in grid for r in g["rows"]]
    seen, eq_rows = set(), []
    for g in eq:                                             # the reference row repeats in every pair: keep one
        for r in g["rows"]:
            k = (r["design"], r["speed_m_s"], r["reference_rpm"])
            if k not in seen:
                seen.add(k)
                eq_rows.append(r)
    for group, key in ((eq_rows, lambda r: (r.get("speed_m_s"), r["reference_rpm"])), (static, lambda r: r["reference_rpm"])):
        ct4 = {key(r): r for r in group if r["design"] == "CT4" and r.get("status") == "ok"}
        for r in group:                                      # the options against CT4 at the same matched thrust
            if r.get("status") == "ok" and key(r) in ct4 and r["design"] not in ("reference", "CT4"):
                r["power_ratio_against_CT4"] = r["power_ratio"] / ct4[key(r)]["power_ratio"]
                r["rpm_ratio_against_CT4"] = r["rpm_ratio"] / ct4[key(r)]["rpm_ratio"]
    # the paired reference against the route's own stored schedule (five chord anchors): effect of the denser anchors
    check = []
    for rpm in RPMS:
        for J in ADVANCE:
            a = aero.run_point(d, c["stored_schedule"], rpm, J, bounds="error" if J >= 0.2 else "clamp")
            b = next(r for r in rows if r["design"] == "reference" and r["rpm"] == rpm and r["J"] == J and r["bounds"] == a["bounds"])
            both = aero.usable(a) and aero.usable(b)
            zone = c["variants"]["reference"]["zone_radius_mm"]
            check.append({"rpm": rpm, "J": J, "bounds": a["bounds"], "both_usable": both,
                          "stored_schedule_status": a["status"], "stored_schedule_usable": aero.usable(a),
                          "stored_schedule_bridged_brackets": len(bridged(a, c["outer"], c["planned"], zone)) if a["status"] == "ok" else None,
                          "paired_bridged_brackets": b.get("bridged_brackets"),
                          **({"thrust_n_stored_schedule": a["thrust_n"], "power_w_stored_schedule": a["power_w"],
                              "d_thrust_pct": 100 * (b["thrust_n"] / a["thrust_n"] - 1), "d_power_pct": 100 * (b["power_w"] / a["power_w"] - 1)}
                             if both else {})})
    slim = [{k: v for k, v in r.items() if k != "elements"} for r in rows]
    zone = c["zone"]
    cover = {n: {"zone_families": len({zb.key(a) for a in v["anchors"]}),
                 "planned_cells": sum(zone["families"][k]["planned_cells"] for k in {zb.key(a) for a in v["anchors"]}),
                 "complete_cells": sum(zone["families"][k]["complete_cells"] for k in {zb.key(a) for a in v["anchors"]}),
                 "anchors_without_any_complete_cell": c["missing"][n],
                 "anchors": [{"radius_mm": a["radius_mm"], "chord_mm": a["chord_mm"], "scale": a["scale"],
                              "thickness_ratio": a["thickness_ratio"], "family": zb.key(a),
                              "complete_cells": zone["families"][zb.key(a)]["complete_cells"],
                              "planned_cells": zone["families"][zb.key(a)]["planned_cells"],
                              "reynolds_by_mach": zone["families"][zb.key(a)]["reynolds_by_mach"],
                              "failed_cells": [[f["reynolds"], f["mach"], f["unusable_alpha_deg"]] for f in zone["families"][zb.key(a)]["failures"]]}
                             for a in v["anchors"]]}
             for n, v in c["variants"].items()}
    out = {"schema_version": 1, "artifact_class": "ct4_zone_rotor_comparison", "physical_qualification": False,
           "evidence": "strip-theory BEM on 2-D XFOIL polars of smooth sections; numerical, unqualified; exploratory what-if grid",
           "not_modelled": ["CT1's 1.3 mm plate steps, root block, slot openings and hardware (CT1 cannot be ranked against CT4 here)",
                            "CT4's slot openings, gaps, recess beside the cheeks, pin head and clip",
                            "three-dimensional flow between thick and thin sections", "hub and the last 3.3 mm to the tip (outside the station span)"],
           "repository": zb.repo_state(("pyfoldable/prototype/aero.py", "pyfoldable/prototype/clevis.py", "pyfoldable/prototype/cad.py",
                                        "pyfoldable/core/bem.py", "pyfoldable/core/bem_rotor.py", "pyfoldable/core/polar.py",
                                        "pyfoldable/core/polar_spanwise.py")),
           "reference_design_sha256": d.identity, "atmosphere": aero.ATMOSPHERE, "bem_settings": aero.SETTINGS.as_mapping(),
           "grid": {"rpm": RPMS, "advance_ratio": ADVANCE, "basis": "exploratory what-if; no motor, thrust requirement or maximum speed declared",
                    "equal_thrust_points_speed_m_s_reference_rpm": EQUAL_THRUST_POINTS, "static_equal_thrust_rpm": STATIC_RPM},
           "polars": {"zone": {"file": "zone_polars.json", "sha256": _sha((OUT / "zone_polars.json").read_bytes()),
                               "settings": zone["settings"], "pinned": zone["pinned"]},
                      "stored": {"file": str(STORED_POLARS.relative_to(ROOT)), "sha256": _sha(STORED_POLARS.read_bytes()),
                                 "anchors_used_r_mm": [a[0] for a in c["anchors"]["reference"] if a[1].startswith("stored")],
                                 "anchors_not_used_r_mm": [a[0] for a in c["outer"] if a not in c["anchors"]["reference"]]}},
           "variants_solved": names, "polar_coverage": cover, "rows": slim,
           "deltas_against_reference": deltas(rows, "reference"), "deltas_against_CT4": deltas(rows, "CT4"),
           "equal_thrust": eq_rows, "static_equal_thrust_clamp_diagnostic": static,
           "paired_reference_against_stored_schedule": check, "earlier_numbers": earlier_numbers(d),
           "envelope_no_induction": envelope(d)}
    (OUT / "rotor_comparison.json").write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    (OUT / "rotor_spanwise.json").write_text(json.dumps(
        {"note": "annulus states of the reference and CT4 blades for every solved grid point (both tiers)",
         "rows": [{k: r[k] for k in ("design", "rpm", "J", "bounds", "coverage", "elements")} for r in rows
                  if r["design"] in ("reference", "CT4") and r["status"] == "ok"]}, default=float), encoding="utf-8")
    figure(rows, eq_rows, c["variants"])
    for n in names:
        ok = [r for r in slim if r["design"] == n and r["bounds"] == "error"]
        print(n, "fail-closed:", {k: sum(r["coverage"] == k for r in ok) for k in ("complete", "bridged", "not covered")},
              "missing anchors:", c["missing"][n], flush=True)
    print("saved", OUT / "rotor_comparison.json")


if __name__ == "__main__":
    main()
