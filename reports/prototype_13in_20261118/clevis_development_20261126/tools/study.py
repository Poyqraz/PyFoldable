"""Bounded design study of the clevis/tongue joint on the reference 13x5.5-class blade.

1. Law grid (no solids): fold direction x hinge radius x pin position x lap radius, with the reason each candidate is
   rejected. Fast, from the travel law and the section mass properties.
2. Solid cross-checks of distinct solutions: build, fold sweep on the solids, mass and centrifugal seating.
3. The selected joint: full-rotor sweep, body clearance with play, loads over speed and aerodynamic cases,
   screening strength, and a matched-load comparison with F1S-R1 and the engineer's original.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_development_20261126/tools/study.py [stage ...]

Stages: law, solids, selected (default: all three); ``loads`` redoes only the loads of results already there;
``solid:<name>`` redoes one finalist. Results go to the folder above this file.
Everything is geometry and screening estimates; nothing is a physical result.
"""
from __future__ import annotations

import csv
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from pyfoldable.prototype import cad, clevis, design as pd, explore, loads as f1_loads, mass, strength as f1_strength, study

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parents[1]
REF = clevis.REFERENCE_PARAMS                            # the 13x5.5-class blade, no hinge-zone reshaping
SELECTED = clevis.ClevisSpec()                            # CT1
RPMS = (3000.0, 4000.0, 5000.0, 6000.0, 7000.0, 8000.0)


def reference():
    return clevis.reference_design(ROOT)


def _j(x):
    if isinstance(x, dict):
        return {k: _j(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_j(v) for v in x]
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def law_grid(d):
    """Every combination in the bounded domain, with the lap radius chosen three ways per (fold, radius, pin)."""
    rows = []
    for fold in (1, -1):
        for rj in (66.0, 82.5, 99.0, 115.0):
            for px in np.arange(0.0, 10.01, 0.5):
                base = clevis.ClevisSpec(name="grid", fold=fold, hinge_radius_mm=rj, pin_x_mm=float(px))
                fr = clevis.frame(d, base)
                dist = clevis.fold_edge_distance(fr, base)
                for target in (72.0, 100.0, 120.0, 140.0):
                    R = clevis.lap_radius_for(dist, target) - base.radial_gap_mm
                    r = clevis.study_row(d, clevis.with_spec(base, lap_radius_mm=float(R)), target_deg=140.0)
                    r["sized_for_deg"] = target
                    rows.append(r)
    return rows


def write_csv(rows, path):
    flat = []
    for r in rows:
        f = {k: v for k, v in r.items() if k != "folded"}
        for k, v in (r.get("folded") or {}).items():
            f[f"folded_{k}"] = v
        flat.append(f)
    keys = []
    for f in flat:
        keys += [k for k in f if k not in keys]
    with open(path, "w", newline="", encoding="utf-8") as h:
        w = csv.DictWriter(h, fieldnames=keys)
        w.writeheader()
        for f in flat:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in f.items()})


FINALISTS = (
    SELECTED,
    clevis.with_spec(SELECTED, name="CT1-shaft", axis="shaft"),
    clevis.with_spec(SELECTED, name="CT-R16", lap_radius_mm=16.0),
    clevis.with_spec(SELECTED, name="CT-R22", lap_radius_mm=22.0),
    clevis.with_spec(SELECTED, name="CB-R24", fold=-1, pin_x_mm=3.0, lap_radius_mm=24.0),
    clevis.with_spec(SELECTED, name="CT-r82", hinge_radius_mm=82.5, pin_x_mm=5.0, lap_radius_mm=22.6),
    clevis.with_spec(SELECTED, name="CT1-tab7", tab_radius_mm=7.0),      # the first tab: rejected after its FE run (fe_tab7/)
)


def solid_row(d, spec, keep=None):
    """``keep``: this finalist's earlier row; its solid sweep is reused when the joint identity is the same, so that
    only the loads and strength rows are redone (stage ``loads``)."""
    t0 = time.time()
    row = {"spec": spec.__dict__ | {"thickness_mm": spec.thickness_mm}, "law": clevis.study_row(d, spec)}
    try:
        j = clevis.build(d, spec)
        if keep and keep.get("identity") == clevis.identity(d, spec) and keep.get("sweep_rows"):
            sw = {**keep["sweep"], "rows": keep["sweep_rows"]}
        else:
            sw = clevis.sweep(j, step_deg=2.0)
            if sw["first_contact_deg"] is None:            # the default window ended before any contact: look further
                sw = clevis.sweep(j, step_deg=2.0, limit_deg=sw["limit_checked_deg"] + 60.0)
        ld = clevis.loads(j, 6000.0)
        rows = clevis.strength(j, ld)
        gov = min((r for r in rows if r["rpm_screening"]), key=lambda r: r["rpm_screening"])
        row.update({"identity": clevis.identity(d, spec), "sweep": {k: v for k, v in sw.items() if k != "rows"},
                    "sweep_rows": sw["rows"], "loads_6000": ld, "strength_6000": rows,
                    "lowest_screening": {"key": gov["key"], "rpm": gov["rpm_screening"]},
                    "volumes_mm3": {"inner": j["inner"].volume, "outer": j["outer"].volume}, "reason": ""})
    except Exception as exc:                               # a failed build or check is a result, never a clear pose
        row["reason"] = f"{type(exc).__name__}: {exc}"
    row["seconds"] = round(time.time() - t0, 1)
    return row


FOLD_KEYS = ("sweep", "sweep_rows", "rotor_sweep", "body_clearance", "play_limit")
S1_KEY = "tongue hole, max principal"


def fe_screening(d, sel):
    """Screening estimate from the contact solution in ``fe/`` (None when there is none for this joint): the largest
    principal stress at the tongue hole, from the converged run closest to the reference pin force on the finest
    mesh, scaled linearly to that force, against the tensile allowable with the design's safety factor. A local peak
    is compared with a section allowable, as the lug FE rows of the F1 joints do; contact is not linear in the load,
    so the scaling is an approximation unless the run is at the reference force."""
    path = OUT / "fe" / "fe_results.json"
    if not path.exists():
        return None
    fe = json.loads(path.read_text(encoding="utf-8"))
    def good(r):                                           # converged, in force balance, with a positive peak
        peak = (r.get("peaks_von_mises", {}).get(S1_KEY) or {}).get("value_mpa") if isinstance(r, dict) else None
        return bool(isinstance(r, dict) and r.get("converged") and isinstance(peak, (int, float)) and peak > 0
                    and isinstance(r.get("force_n"), (int, float)) and r["force_n"] > 0
                    and abs(r.get("force_balance_error_n", float("inf"))) <= 0.01 * r["force_n"])
    runs = [r for r in fe.get("runs", []) if good(r)]
    if fe.get("kit_sha256") != sel["identity"] or not runs:
        return None
    ref = next(r for r in sel["loads_by_rpm"] if r["rpm"] == 6000.0)
    P = ref["pin_force_inplane_n"]
    run = min(runs, key=lambda r: (abs(r["force_n"] - P), r["h_hole_mm"]))
    s1 = run["peaks_von_mises"][S1_KEY]["value_mpa"] * P / run["force_n"]
    mat = clevis.MATERIALS[d.print_model.material]
    same = sorted((r for r in runs if r["force_n"] == 80.0 and r["friction"] == 0.2), key=lambda r: r["h_hole_mm"])
    mesh = None if len(same) < 2 else same[0]["peaks_von_mises"][S1_KEY]["value_mpa"] / same[-1]["peaks_von_mises"][S1_KEY]["value_mpa"] - 1.0
    return {"run": run["label"], "run_force_n": run["force_n"], "h_hole_mm": run["h_hole_mm"], "friction": run["friction"],
            "s1_at_run_mpa": run["peaks_von_mises"][S1_KEY]["value_mpa"], "reference_pin_force_n": P, "s1_at_reference_mpa": s1,
            "allowable_mpa": mat["tensile_xy_mpa"], "safety_factor": d.operating.safety_factor,
            "rpm_screening": 6000.0 * math.sqrt(mat["tensile_xy_mpa"] / (d.operating.safety_factor * s1)),
            "mesh_change_fine_vs_coarse": mesh,
            "note": "local peak at the tongue hole against the section allowable; isotropic exploratory PLA, zero pin clearance"}


def selected(d, keep=None):
    """``keep``: an earlier result of the same joint identity whose fold checks (the slow solid sweeps and body
    clearances) are reused, so that only the loads, strength rows and comparisons are redone (stage ``loads``).
    The identity covers the joint's parameters, not the code: after a change to ``clevis.build`` or ``clevis.sweep``
    run the ``selected`` stage again before publishing."""
    spec = SELECTED
    j = clevis.build(d, spec)
    out = {"identity": clevis.identity(d, spec), "spec": spec.__dict__ | {"thickness_mm": spec.thickness_mm},
           "frame": j["meta"]["frame"], "play": clevis.play(spec)}
    if keep is not None:
        if keep.get("identity") != out["identity"] or not all(k in keep for k in FOLD_KEYS):
            raise ValueError("the kept fold checks belong to another joint: run the selected stage")
        out.update({k: keep[k] for k in FOLD_KEYS})
    else:
        # full rotor: own inner blade at 1 deg, refined to 0.25 deg at the first contact; the rest of the rotor at 5 deg
        sw = clevis.sweep(j, step_deg=1.0)
        out["sweep"] = {k: v for k, v in sw.items() if k != "rows"}
        out["sweep_rows"] = sw["rows"]
        rest = clevis.sweep(j, step_deg=5.0, limit_deg=sw["clear_to_deg"], others=clevis.others(j))
        # clear only when no pose of the hub or the opposite blade overlaps or is unresolved, up to the own-blade limit
        fold_rows = [r for r in rest["rows"] if spec.fold * r[0] > 0 and abs(r[0]) <= sw["clear_to_deg"] + 1e-9]
        out["rotor_sweep"] = {"names": rest["names"], "rows": rest["rows"], "failed_poses_deg": rest["failed_poses_deg"],
                              "clear": bool(fold_rows and not any(clevis.blocked(r[2:]) for r in fold_rows)
                                            and not clevis.blocked(next(r for r in rest["rows"] if r[0] == 0.0)[2:]))}
        # blade bodies outside the knuckle: nominal, and with the joint's play taken up in each direction
        angles = [2.0, 10.0, 30.0, 50.0, 70.0, 90.0, sw["clear_to_deg"] - 2.0, sw["clear_to_deg"]]
        rock, ax = out["play"]["rocking_deg"], 0.5 * out["play"]["axial_float_mm"]
        cases = {"nominal": ((0.0, 0.0), 0.0), "rock +u": ((rock, 0.0), 0.0), "rock -u": ((-rock, 0.0), 0.0),
                 "rock +v": ((0.0, rock), 0.0), "rock -v": ((0.0, -rock), 0.0), "axial +": ((0.0, 0.0), ax),
                 "axial -": ((0.0, 0.0), -ax)}
        out["body_clearance"] = {name: [clevis.body_clearance(j, spec.fold * a, tilt, sh) for a in angles]
                                 for name, (tilt, sh) in cases.items()}
        # the fold closes at the wall radius, inside the region body_clearance leaves out: the limit with play is
        # found on the blade bodies themselves
        out["play_limit"] = clevis.play_limit(j, sw["clear_to_deg"], cases)
    limit = out["sweep"]["clear_to_deg"]
    mp = clevis.mass_properties(j)
    out["mass"] = {k: {"mass_g": v.mass_g, "cg_mm": list(v.cg_mm), "inertia_about_cg_gmm2": np.asarray(v.I).tolist()}
                   for k, v in mp.items()}
    out["loads_by_rpm"] = [clevis.loads(j, r) for r in RPMS]
    out["strength_by_rpm"] = {f"{r:.0f}": clevis.strength(j, clevis.loads(j, r)) for r in (6000.0,)}
    # aerodynamic sensitivity at the reference speed: thrust and drag on the outer blade as parameters
    aero = []
    for thrust, drag in ((0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0), (0.0, 0.3), (0.0, 0.6), (2.0, 0.4), (3.0, 0.6)):
        ld = clevis.loads(j, 6000.0, thrust_n=thrust, drag_n=drag, aero_radius_mm=0.75 * d.planform.tip_radius_mm)
        rows = clevis.strength(j, ld)
        aero.append({"thrust_n": thrust, "drag_n": drag, "seating_moment_nmm": ld["seating_moment_nmm"],
                     "stop_force_n": ld["stop_force_n"], "pin_force_n": ld["pin_force_inplane_n"],
                     "pin_couple_nmm": ld["pin_couple_nmm"],
                     "worst": max(((r["key"], r["stress_mpa"] / r["allowable_mpa"]) for r in rows), key=lambda x: x[1])})
    out["aero_sensitivity_6000"] = aero
    # seating against pin position error and speed (the moment scales with the speed squared)
    out["seating_vs_pin_error"] = []
    for dx in (-0.6, -0.3, 0.0, 0.3, 0.6):
        r = clevis.study_row(d, clevis.with_spec(spec, pin_x_mm=spec.pin_x_mm + dx))
        out["seating_vs_pin_error"].append({"pin_error_mm": dx, "seating_moment_nmm_strip": r["seating_moment_nmm"]})
    out["folded"] = clevis.folded_envelope(d, spec, limit)
    out["fe_screening"] = fe_screening(d, out)
    # matched comparison: the same pin force, couple and stop moment through each joint's own formulas
    P, C, Ms = 200.0, 100.0, 100.0
    lever = j["meta"]["stop_lever_mm"]
    # rpm 0: the loads are the stated ones only (the F1 rows would otherwise add each stop block's own centrifugal load)
    synth = {"rpm": 0.0, "aero_included": True, "pin_force_inplane_n": P, "pin_couple_nmm": C, "stop_force_n": Ms / lever}
    out["matched"] = {"pin_force_n": P, "pin_couple_nmm": C, "stop_moment_nmm": Ms,
                      "note": "the same pin force, pin couple and stop moment through each joint's own hand rows; the "
                              "joints carry the couple differently (F1: lug bending; clevis: pin pair and face contact), "
                              "so rows are comparable by load path, not one to one",
                      "clevis": {r["key"]: r["stress_mpa"] for r in clevis.strength(j, synth)}}
    r1 = pd.with_changes(explore.candidate_design(pd.default_design(ROOT), ROOT, study.F1S_R1_PARAMS), name="13in-F1S-R1")
    parts = cad.build(r1)
    own = f1_loads.deployed(mass.properties(parts)["distal"], r1, parts.meta, 6000.0)
    synth1 = {**own, "rpm": 0.0, "aero_included": True, "pin_force_inplane_n": P, "pin_couple_inplane_nmm": C,
              "stop_force_n": Ms / own["stop_lever_mm"]}
    out["matched"]["f1s_r1"] = {r["key"]: r["stress_mpa"] for r in f1_strength.checks(synth1, r1, parts.meta)}
    out["f1s_r1_own"] = {"distal_mass_g": mass.properties(parts)["distal"].mass_g, "cf_force_n": float(np.hypot(*own["centrifugal_force_n"][:2])),
                         "seating_moment_nmm": own["deploy_moment_nmm"], "stop_force_n": own["stop_force_n"],
                         "pin_force_n": own["pin_force_inplane_n"], "pin_couple_nmm": own["pin_couple_inplane_nmm"],
                         "strength_6000": {r["key"]: {"stress_mpa": r["stress_mpa"], "allowable_mpa": r["allowable_mpa"],
                                                      "rpm": r["rpm_limit"]} for r in f1_strength.checks(own, r1, parts.meta)}}
    return out


def save(path, drop_finalists=False, **update):
    """Merge this run's results into the study file. The file is read again at every save, so two runs of different
    stages (the finalists and the selected joint) can work at the same time without losing each other's results."""
    cur = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if drop_finalists:
        cur["finalists"] = {}
    for k, v in update.items():
        if k == "finalists":
            cur.setdefault("finalists", {}).update(v)
        else:
            cur[k] = v
    path.write_text(json.dumps(_j(cur), indent=1), encoding="utf-8")
    return cur


def main(stages):
    d = reference()
    path = OUT / "clevis_study.json"
    res = save(path, reference={"design_sha256": d.identity, "params": REF, "profile": d.planform.profile_id,
                                "stations": [list(s) for s in d.planform.stations], "tip_radius_mm": d.planform.tip_radius_mm,
                                "material": d.print_model.material, "safety_factor": d.operating.safety_factor})
    if "law" in stages:
        rows = law_grid(d)
        write_csv(rows, OUT / "law_grid.csv")
        ok = [r for r in rows if not r.get("reason")]
        save(path, law_grid={"candidates": len(rows), "meeting_every_criterion": len(ok),
                             "note": "criteria: 140 deg travel, seated by the centrifugal load, lap disc no wider than 1.5 chords"})
        print("law grid", len(rows), "rows;", len(ok), "meet every criterion", flush=True)
    only = [s.split(":", 1)[1] for s in stages if s.startswith("solid:")]     # e.g. solid:CB-R24 redoes one finalist
    if "solids" in stages or only or "loads" in stages:
        if "solids" in stages:
            save(path, drop_finalists=True)
        for spec in FINALISTS:
            if only and spec.name not in only:
                continue
            fresh = "solids" in stages or spec.name in only
            r = solid_row(d, spec, keep=None if fresh else res.get("finalists", {}).get(spec.name))
            save(path, finalists={spec.name: r})
            sw = r.get("sweep", {})
            print(f"{spec.name}: {r['seconds']} s; law {r['law'].get('travel_deg', 0):.1f}, solid clear to "
                  f"{sw.get('clear_to_deg')}; seating {r.get('loads_6000', {}).get('seating_moment_nmm')}; {r['reason']}", flush=True)
    if "selected" in stages or "loads" in stages:
        s = selected(d, keep=None if "selected" in stages else res.get("selected") or {})
        save(path, selected=s)
        print("selected", s["identity"][:12], "clear to", s["sweep"]["clear_to_deg"], "failed", s["sweep"]["failed_poses_deg"],
              "| rotor clear", s["rotor_sweep"]["clear"], "| with play", {k: v["clear_to_deg"] for k, v in s["play_limit"].items()}, flush=True)
    print("saved", path)


if __name__ == "__main__":
    main(sys.argv[1:] or ["law", "solids", "selected"])
