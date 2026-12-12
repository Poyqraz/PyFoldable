"""Solver sensitivity of the failed and poor XFOIL cells of CT4's thickened joint section.

    ./venv/bin/python reports/prototype_13in_20261118/ct4_test_readiness_20261127/aero/tools/xfoil_sensitivity.py
    (add --summary-only to rebuild the summary and the figure from the saved runs without calling XFOIL)

The stored record (``clevis_surface_strength_20261127/aero_zone.json``) is read and never changed. ``PLAN`` below was
fixed before any outcome was seen; every planned run is executed once and written out, converged or not.

Two routes, kept apart in every row:

- ``pinned_adapter``: ``pyfoldable.prototype.aero.xfoil_provider`` -> ``XfoilProvider.generate`` (the project's pinned
  route). The adapter exposes the iteration limit and the angle list; it has no panel-count option (``PANE`` with
  XFOIL's default) and no boundary-layer output.
- ``direct_non_pinned``: the same pinned executable bytes and OSMAP file, driven directly. The command script is the
  adapter's own (``_build_command_script``) with exactly two changes: the ``PANE`` line is replaced by
  ``PPAR / N <n> / <blank> / <blank>`` (panel count), and a ``DUMP <file>`` line follows every ``ALFA`` line (boundary
  layer). It is not the project's pinned route and its rows must not enter a polar family.

Within one XFOIL session the angles run in the listed order and each starts from the previous boundary layer (after a
non-converged point too). "Continuation" here means a schedule that starts at 0 deg and climbs in 0.5 deg steps.

2-D numerical polars, unqualified; XFOIL is valid for attached flow with thin separation bubbles. Nothing here is a
measured result. Outputs: ``xfoil_sensitivity.json``, ``xfoil_sensitivity_bl_profiles.json``, ``xfoil_sensitivity.png``.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from pyfoldable.core.airfoil import airfoil_coordinate_sha256
from pyfoldable.core.providers import AirfoilDefinition, PolarGenerationRequest
from pyfoldable.prototype import aero, clevis
from pyfoldable.providers import xfoil as adapter

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parents[1]
STORED = ROOT / "reports/prototype_13in_20261118/clevis_surface_strength_20261127"
sys.path.insert(0, str(STORED / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import study  # noqa: E402
from zone_blades import repo_state  # noqa: E402

SCHEDULES = {
    "stored_grid": tuple(float(a) for a in range(-4, 13, 2)),            # aero_zone.py
    "rotor_grid": tuple(float(a) for a in aero.ALPHA_DEG),               # pyfoldable.prototype.aero
    "up_from_0_step_0p5": tuple(0.5 * i for i in range(25)),             # continuation: 0 ... 12 deg
}
PLAN = {
    "decided_before_outcomes": True,
    "candidate": "CT4", "station": "hinge radius (same section and chord as aero_zone.json)",
    "scales": "1.0 (reference), 1.5, 1.75, and the zone's full scale rounded to 4 places as aero_zone.py does",
    "reynolds": (60e3, 90e3), "mach": 0.15,
    "schedules_deg": SCHEDULES,
    "max_iterations": (160, 400),                                         # 160 = the declaration's value
    "panels": {"pinned_adapter": "XFOIL default through PANE (no adapter option)", "direct_non_pinned": (160, 200, 240)},
    "timeout_s": "the declaration's 30 s where iterations and schedule are the route's own; 120 s otherwise",
    "attempts_per_run": 1, "workers": 5,
    "compared_angles_deg": tuple(float(a) for a in range(0, 13, 2)),      # present in all three schedules
}
PROFILE_ALPHAS = (4.0, 6.0, 8.0)                                          # full Cf / H rows kept for these angles
ITER = re.compile(r"^\s*(\d+)\s+rms:\s*(\S+)", re.M)
_state = {}


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def setup():
    if not _state:
        d = clevis.reference_design(ROOT)
        spec = study.spec_of("CT4")
        fr = clevis.frame(d, spec)
        _, pts = clevis.zone_scale(d, spec, fr)
        _state.update(d=d, chord=fr["chord_mm"], full=round(max(s for _, s in pts), 4),
                      decl=json.loads((ROOT / aero.DECLARATION).read_bytes()))
    return _state


def section(scale: float):
    s = setup()
    d, chord = s["d"], s["chord"]
    prof = clevis.scaled_profile(d, chord, scale)
    n = (len(prof) + 1) // 2
    foil = AirfoilDefinition(f"{d.section_identity}@c{chord:.2f}mm*t{scale:.4f}",
                             f"clevis.scaled_profile, chord {chord:.4f} mm, scale {scale:.4f}",
                             tuple((float(x), float(z)) for x, z in prof), {"chord_mm": chord, "thickness_scale": scale})
    return foil, float((prof[:n, 1] - prof[::-1][:n, 1]).max())


def history(text: str) -> list:
    """[iterations, last rms] per solved point, in order (the counter restarts at 1 for every point)."""
    out = []
    for m in ITER.finditer(text):
        k, rms = int(m.group(1)), float(m.group(2).replace("D", "E"))
        if k == 1 or not out:
            out.append([k, rms])
        else:
            out[-1] = [k, rms]
    return out


def polar_rows(text: str) -> dict:
    """alpha -> row of the saved polar (XFOIL writes converged points only)."""
    rows, seen = {}, False
    for ln in text.splitlines():
        if set(ln.strip()) and set(ln.strip()) <= {"-", " "}:
            seen = True
            continue
        t = ln.split()
        if seen and len(t) >= 7:
            v = [float(x) for x in t[:7]]
            rows[round(v[0], 3)] = dict(zip(("cl", "cd", "cdp", "cm", "xtr_top", "xtr_bot"), v[1:]))
    return rows


def bl_sides(text: str, panels: int):
    """Upper and lower surface rows of an XFOIL ``DUMP`` file, each ordered downstream from the stagnation point:
    arrays x/c, Cf, H. Wake rows (short lines) are dropped."""
    rows = [[float(v) for v in ln.split()] for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]
    a = np.array([r[:8] for r in rows if len(r) >= 9])
    if len(a) != panels:
        raise ValueError(f"{len(a)} surface rows in the boundary-layer file, {panels} panel nodes expected")
    x, ue, cf, h = a[:, 1], a[:, 3], a[:, 6], a[:, 7]
    ist = int(np.argmin(np.where(x < 0.2, ue, np.inf)))
    out = {}
    for name, idx in (("upper", np.arange(ist, -1, -1)), ("lower", np.arange(ist, len(a)))):
        idx = idx[x[idx] < 0.999]                              # the trailing-edge node itself is written with Cf = 0
        out[name] = (x[idx], cf[idx], h[idx])
    return out


def bl_summary(sides: dict) -> dict:
    """Skin-friction sign per surface: 'attached' (Cf >= 0 everywhere), 'reattached' (a negative stretch that ends
    before the trailing edge, e.g. a laminar bubble) or 'open_to_te' (Cf < 0 up to the trailing edge)."""
    out = {}
    for name, (x, cf, h) in sides.items():
        neg = cf < 0
        row = {"state": "attached", "first_cf_negative_x": None, "open_separation_from_x": None,
               "chord_fraction_cf_negative": float(np.sum(np.abs(np.diff(x)) * (neg[1:] & neg[:-1]))),
               "h_max": float(h.max()), "h_max_x": float(x[int(h.argmax())])}
        if neg.any():
            row["first_cf_negative_x"] = float(x[int(np.argmax(neg))])
            row["state"] = "reattached"
            if neg[-1]:
                pos = np.flatnonzero(~neg)
                row["state"] = "open_to_te"
                row["open_separation_from_x"] = float(x[pos[-1] + 1]) if pos.size else float(x[0])
        out[name] = row
    return out


def run(case: dict) -> dict:
    s = setup()
    decl = s["decl"]
    foil, tc = section(case["scale"])
    alphas = SCHEDULES[case["schedule"]]
    own = case["iters"] == decl["max_iterations"] and case["schedule"] != "up_from_0_step_0p5"
    timeout = decl["timeout_s"] if own else 120.0
    req = PolarGenerationRequest(airfoil=foil, alpha_rad=tuple(math.radians(a) for a in alphas), reynolds=case["re"],
                                 mach=PLAN["mach"], n_crit=decl["n_crit"], xtr_upper=decl["xtr_upper"],
                                 xtr_lower=decl["xtr_lower"], max_iterations=case["iters"], timeout_s=timeout,
                                 scenario_id="ct4_zone_xfoil_sensitivity_v1", options=decl["options"])
    row = {**case, "thickness_ratio": tc, "alpha_deg": alphas, "timeout_s": timeout, "airfoil_id": foil.id,
           "coordinate_sha256": airfoil_coordinate_sha256(foil),
           "n_crit": decl["n_crit"], "xtr": [decl["xtr_upper"], decl["xtr_lower"]], "mach": PLAN["mach"],
           "status": "completed", "error": None}
    stdout = polar = b""
    dumps, profiles, t0 = {}, {}, time.time()
    with tempfile.TemporaryDirectory(prefix="ct4-sens-") as tmp:
        tmp = Path(tmp)
        if case["route"] == "pinned_adapter":
            try:
                with aero.xfoil_provider(ROOT) as (provider, _):
                    res = provider.generate(req, capture_dir=tmp / "capture")
                row["warnings"] = list(res.warnings)
            except Exception as exc:                           # a failed run is a result
                row.update(status="failed", error=f"{type(exc).__name__}: {exc}"[:400])
            cap = tmp / "capture"
            if (cap / "capture.json").is_file():
                rec = json.loads((cap / "capture.json").read_text(encoding="utf-8"))
                row.update(script_sha256=rec["script_sha256"], executable=rec["executable_identity"]["prelaunch"],
                           executable_unchanged=rec["executable_identity"]["matched"], provider=rec["provider_identity"],
                           adapter_source_sha256=rec["adapter_source_sha256"], returncode=rec["returncode"])
                stdout = (cap / "stdout.bin").read_bytes() if (cap / "stdout.bin").is_file() else b""
                polar = (cap / "polar.bin").read_bytes() if (cap / "polar.bin").is_file() else b""
            row["panels"] = "XFOIL default (PANE)"
        else:
            pre = aero.PREFLIGHT
            aero._verify_bundle(pre, decl)                     # the pinned bytes, before and after
            lines = adapter._build_command_script(req, {"repanel": True}).split("\n")
            i = lines.index("PANE")
            lines[i:i + 1] = ["PPAR", f"N {case['panels']}", "", ""]
            script, k = [], 0
            for ln in lines:
                script.append(ln)
                if ln.startswith("ALFA "):
                    script.append(f"DUMP bl_{k:02d}.txt")
                    k += 1
            script = "\n".join(script).encode()
            adapter._write_airfoil(tmp / "airfoil.dat", req)
            exe = pre / "bin/xfoil"
            row.update(script_sha256=_sha(script), executable={"path": str(exe), "sha256": _sha(exe.read_bytes())},
                       osmap_sha256=_sha((pre / "runtime/osmapDP.dat").read_bytes()))
            try:
                cp = subprocess.run([str(exe)], input=script, cwd=tmp, capture_output=True, timeout=timeout,
                                    env={**os.environ, "OSMAP": str(pre / "runtime/osmapDP.dat")}, check=False)
                stdout, row["returncode"] = cp.stdout, cp.returncode
                if cp.returncode != 0:
                    row.update(status="failed", error=f"exit status {cp.returncode}")
            except subprocess.TimeoutExpired as exc:
                stdout = exc.stdout or b""
                row.update(status="timeout", error=f"exceeded {timeout:g} s")
            aero._verify_bundle(pre, decl)
            row["executable_unchanged"] = True
            polar = (tmp / "polar.txt").read_bytes() if (tmp / "polar.txt").is_file() else b""
            for k, a in enumerate(alphas):
                f = tmp / f"bl_{k:02d}.txt"
                if f.is_file():
                    try:
                        sides = bl_sides(f.read_text(), case["panels"])
                        dumps[a] = bl_summary(sides)
                        if case["schedule"] == "up_from_0_step_0p5" and case["iters"] == 400 and a in PROFILE_ALPHAS:
                            profiles[f"{a:g}"] = {n: {"x": [round(float(v), 5) for v in x], "cf": [round(float(v), 6) for v in cf],
                                                      "h": [round(float(v), 3) for v in h]} for n, (x, cf, h) in sides.items()}
                    except Exception as exc:
                        dumps[a] = {"error": f"{type(exc).__name__}: {exc}"[:200]}
    row["elapsed_s"] = round(time.time() - t0, 2)
    row["stdout_sha256"], row["stdout_bytes"] = _sha(stdout), len(stdout)
    row["polar_file_sha256"] = _sha(polar) if polar else None
    saved = polar_rows(polar.decode("utf-8", errors="replace")) if polar else {}
    hist = history(stdout.decode("utf-8", errors="replace"))
    if len(hist) != len(alphas):
        row["history_note"] = f"{len(hist)} iteration blocks for {len(alphas)} angles; iterations not assigned"
        hist = [[None, None]] * len(alphas)
    row["points"] = [{"alpha_deg": a, "converged": round(a, 3) in saved, **saved.get(round(a, 3), {}),
                      "iterations": h[0], "last_rms": h[1],
                      # the boundary layer of a non-converged point is an unfinished iterate, kept only as a record
                      "boundary_layer": dumps.get(a)} for a, h in zip(alphas, hist)]
    row["converged_count"] = sum(p["converged"] for p in row["points"])
    return {"row": row, "profiles": profiles}


def cases() -> list:
    s = setup()
    out = []
    for scale in (1.0, 1.5, 1.75, s["full"]):
        for re_ in PLAN["reynolds"]:
            for sched in SCHEDULES:
                for iters in PLAN["max_iterations"]:
                    out.append({"route": "pinned_adapter", "scale": scale, "re": re_, "panels": None, "iters": iters, "schedule": sched})
                    out += [{"route": "direct_non_pinned", "scale": scale, "re": re_, "panels": n, "iters": iters, "schedule": sched}
                            for n in PLAN["panels"]["direct_non_pinned"]]
    for i, c in enumerate(out):
        c["id"] = i
    return out


def summarise(rows: list, stored: dict) -> dict:
    """Spread per stored cell over every attempt (nothing is selected), and what the direct runs' skin friction says."""
    old = {(round(s["scale"], 4), p["reynolds"], q["alpha_deg"]): q for s in stored["sections"] for p in s["polars"]
           for q in p.get("points", [])}
    cells, checks = [], []
    for scale in sorted({r["scale"] for r in rows}):
        for re_ in PLAN["reynolds"]:
            sel = [r for r in rows if r["scale"] == scale and r["re"] == re_]
            for a in PLAN["compared_angles_deg"]:
                pts = [(r, next(p for p in r["points"] if p["alpha_deg"] == a)) for r in sel]
                ok = [(r, p) for r, p in pts if p["converged"]]
                st = old.get((round(scale, 4), re_, a), {})
                cell = {"scale": scale, "reynolds": re_, "alpha_deg": a,
                        "stored": {"usable": st.get("usable"), "cl": st.get("cl"), "cd": st.get("cd")},
                        "attempts": len(pts), "converged": len(ok),
                        "not_converged_run_ids": [r["id"] for r, p in pts if not p["converged"]]}
                for route in ("pinned_adapter", "direct_non_pinned"):
                    cell[f"converged_{route}"] = f"{sum(r['route'] == route for r, _ in ok)}/{sum(r['route'] == route for r, _ in pts)}"
                for q in ("cl", "cd"):
                    v = sorted(p[q] for _, p in ok)
                    cell[q] = {"min": v[0], "median": float(np.median(v)), "max": v[-1]} if v else None
                bl = [p["boundary_layer"] for r, p in ok if r["route"] == "direct_non_pinned" and p.get("boundary_layer")
                      and "error" not in p["boundary_layer"]]
                for side in ("upper", "lower"):
                    states = [b[side]["state"] for b in bl]
                    opens = [b[side]["open_separation_from_x"] for b in bl if b[side]["state"] == "open_to_te"]
                    cell[f"{side}_surface_converged_direct_runs"] = {
                        **{k: states.count(k) for k in ("attached", "reattached", "open_to_te")},
                        "open_separation_from_x_min_max": [min(opens), max(opens)] if opens else None}
                cells.append(cell)
    by = {(r["route"], r["scale"], r["re"], r["iters"], r["schedule"], r["panels"]): r for r in rows}
    for (route, scale, re_, iters, sched, panels), r in by.items():
        if route != "pinned_adapter":
            continue
        twin = by.get(("direct_non_pinned", scale, re_, iters, sched, 160))
        same = [p["converged"] == q["converged"] for p, q in zip(r["points"], twin["points"])]
        diff = [max(abs(p["cl"] - q["cl"]), abs(p["cd"] - q["cd"])) for p, q in zip(r["points"], twin["points"])
                if p["converged"] and q["converged"]]
        checks.append({"adapter_run": r["id"], "direct_160_run": twin["id"], "same_converged_set": all(same),
                       "max_abs_coefficient_difference": max(diff) if diff else None})
    repl = []
    for r in rows:                                             # the stored request repeated through the pinned route
        if r["route"] == "pinned_adapter" and r["schedule"] == "stored_grid" and r["iters"] == 160:
            for p in r["points"]:
                st = old.get((round(r["scale"], 4), r["re"], p["alpha_deg"]))
                if st is not None:
                    repl.append(bool(st["usable"]) == p["converged"] and (not p["converged"] or (st["cl"] == p["cl"] and st["cd"] == p["cd"])))
    point = lambda r, a: next(p for p in r["points"] if p["alpha_deg"] == a)
    failed = [{"scale": c["scale"], "reynolds": c["reynolds"], "alpha_deg": c["alpha_deg"],
               "attempts": [{"run_id": r["id"], "route": r["route"], "panels": r["panels"], "max_iterations": r["iters"],
                             "schedule": r["schedule"], **{k: point(r, c["alpha_deg"]).get(k) for k in
                                                          ("converged", "cl", "cd", "iterations", "last_rms")}}
                            for r in rows if r["scale"] == c["scale"] and r["re"] == c["reynolds"]]}
              for c in cells if c["stored"]["usable"] is False]
    axes = {}
    for axis, get in (("route", lambda r: r["route"]), ("panels", lambda r: str(r["panels"])),
                      ("max_iterations", lambda r: str(r["iters"])), ("schedule", lambda r: r["schedule"])):
        for r in rows:
            n = axes.setdefault(axis, {}).setdefault(get(r), {"attempts": 0, "converged": 0, "attempts_at_stored_failed_cells": 0,
                                                              "converged_at_stored_failed_cells": 0})
            for a in PLAN["compared_angles_deg"]:
                ok = point(r, a)["converged"]
                bad = old.get((round(r["scale"], 4), r["re"], a), {}).get("usable") is False
                n["attempts"] += 1
                n["converged"] += ok
                n["attempts_at_stored_failed_cells"] += bad
                n["converged_at_stored_failed_cells"] += ok and bad
    return {"cells": cells, "stored_failed_cells_every_attempt": failed,
            "convergence_by_setting_over_compared_angles": axes,
            "direct_160_panels_against_adapter": {"pairs": len(checks), "same_converged_set": sum(c["same_converged_set"] for c in checks),
                                                  "largest_coefficient_difference": max((c["max_abs_coefficient_difference"] or 0.0) for c in checks),
                                                  "rows": checks},
            "stored_cells_repeated": {"cells": len(repl), "identical": sum(repl)}}


def figure(rows, stored, full):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 4, figsize=(17, 8), sharex=True)
    for j, (scale, re_) in enumerate(((1.75, 60e3), (full, 60e3), (full, 90e3), (1.0, 60e3))):
        for r in rows:
            if r["scale"] != scale or r["re"] != re_:
                continue
            pts = [p for p in r["points"] if p["converged"]]
            st = dict(color="#4C78A8" if r["route"] == "pinned_adapter" else "#F58518", alpha=0.55, lw=0.8, marker=".", ms=3)
            ax[0][j].plot([p["alpha_deg"] for p in pts], [p["cl"] for p in pts], **st)
            ax[1][j].plot([p["alpha_deg"] for p in pts], [p["cd"] for p in pts], **st)
            bad = [p["alpha_deg"] for p in r["points"] if not p["converged"]]
            ax[1][j].plot(bad, [0.0] * len(bad), "x", color=st["color"], ms=4, alpha=0.5)
        old = next(p for s in stored["sections"] if round(s["scale"], 4) == round(scale, 4) for p in s["polars"] if p["reynolds"] == re_)
        op = [q for q in old["points"] if q["usable"]]
        ax[0][j].plot([q["alpha_deg"] for q in op], [q["cl"] for q in op], "ks", ms=5, mfc="none", label="stored (aero_zone.json)")
        ax[1][j].plot([q["alpha_deg"] for q in op], [q["cd"] for q in op], "ks", ms=5, mfc="none")
        ax[0][j].set_title(f"scale x{scale:g}, Re {re_:.0f}, M 0.15", fontsize=9)
        ax[1][j].set_xlabel("alpha [deg]")
        ax[0][j].grid(alpha=0.3)
        ax[1][j].grid(alpha=0.3)
    ax[0][0].set_ylabel("cl [-]")
    ax[1][0].set_ylabel("cd [-]  (x on the axis: not converged)")
    ax[0][0].legend(fontsize=7)
    fig.suptitle("CT4 joint section, every planned XFOIL attempt: pinned adapter (blue), direct non-pinned driver with "
                 "160/200/240 panels (orange). Numerical, unqualified.", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / "xfoil_sensitivity.png", dpi=110)


def main():
    s = setup()
    stored_path = STORED / "aero_zone.json"
    stored_bytes = stored_path.read_bytes()
    stored = json.loads(stored_bytes)
    if "--summary-only" in sys.argv:                           # recompute the summary and figure from the saved runs
        out = json.loads((OUT / "xfoil_sensitivity.json").read_text(encoding="utf-8"))
        out["summary"] = summarise(out["runs"], stored)
        (OUT / "xfoil_sensitivity.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
        figure(out["runs"], stored, s["full"])
        return
    todo = cases()
    t0 = time.time()
    with Pool(PLAN["workers"]) as pool:
        done = []
        for k, r in enumerate(pool.imap_unordered(run, todo), 1):
            done.append(r)
            print(f"{k}/{len(todo)} id {r['row']['id']} {r['row']['route']} x{r['row']['scale']:g} Re {r['row']['re']:.0f} "
                  f"N {r['row']['panels']} it {r['row']['iters']} {r['row']['schedule']}: {r['row']['converged_count']}/"
                  f"{len(r['row']['alpha_deg'])} {r['row']['status']} {r['row']['elapsed_s']} s", flush=True)
    done.sort(key=lambda r: r["row"]["id"])
    rows = [r["row"] for r in done]
    decl = s["decl"]
    out = {"schema_version": 1, "artifact_class": "ct4_zone_xfoil_sensitivity", "physical_qualification": False,
           "evidence": "XFOIL 6.99 2-D numerical polars, unqualified. Non-convergence is a numerical outcome, not a flow "
                       "statement. Skin-friction sign comes from the direct (non-pinned) runs' DUMP files only.",
           "plan": PLAN, "chord_mm": s["chord"], "full_scale": s["full"],
           "repository": repo_state(("pyfoldable/prototype/aero.py", "pyfoldable/prototype/clevis.py", "pyfoldable/prototype/cad.py")),
           "stored_record": {"file": str(stored_path.relative_to(ROOT)), "sha256": _sha(stored_bytes), "unchanged": True},
           "declaration": {"file": aero.DECLARATION, "sha256": _sha((ROOT / aero.DECLARATION).read_bytes()),
                           "settings": {k: decl[k] for k in ("n_crit", "xtr_upper", "xtr_lower", "max_iterations", "timeout_s", "options")}},
           "pinned": {k: decl[k] for k in aero.PINS.values()}, "preflight_bundle": str(aero.PREFLIGHT),
           "adapter_file_sha256": _sha((ROOT / "pyfoldable/providers/xfoil.py").read_bytes()),
           "direct_route_difference": "adapter command script with PANE replaced by 'PPAR / N <n> / blank / blank' and "
                                      "'DUMP bl_<k>.txt' after every ALFA; same executable bytes, OSMAP file and airfoil file writer",
           "wall_s": round(time.time() - t0, 1), "summary": summarise(rows, stored), "runs": rows}
    (OUT / "xfoil_sensitivity.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (OUT / "xfoil_sensitivity_bl_profiles.json").write_text(json.dumps(
        {"note": "Cf and H against x/c, downstream from the stagnation point, direct non-pinned runs with the 0.5 deg "
                 "schedule and 400 iterations; 'converged' says whether the point converged",
         "profiles": {str(r["row"]["id"]): {"scale": r["row"]["scale"], "reynolds": r["row"]["re"], "panels": r["row"]["panels"],
                                            "converged": {f"{p['alpha_deg']:g}": p["converged"] for p in r["row"]["points"]
                                                          if f"{p['alpha_deg']:g}" in r["profiles"]},
                                            "alpha_deg": r["profiles"]} for r in done if r["profiles"]}}), encoding="utf-8")
    assert _sha(stored_path.read_bytes()) == out["stored_record"]["sha256"], "the stored record changed during the run"
    figure(rows, stored, s["full"])
    print("saved", OUT / "xfoil_sensitivity.json", f"{len(rows)} runs, {out['wall_s']} s")


if __name__ == "__main__":
    main()
