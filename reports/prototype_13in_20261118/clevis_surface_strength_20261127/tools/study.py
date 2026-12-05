"""Bounded study of CT1 derivatives for a smooth deployed surface and a robust load path.

Each candidate is built as solids on the reference blade and gets: the surface report against the reference section,
a fold sweep (2 deg, first contact refined to 0.25 deg), mass and the free body at the 6000 rpm reference case, the
hand screening rows, the same rows under one matched load set, and the seating lever against pin friction.

    ./venv/bin/python reports/prototype_13in_20261118/clevis_surface_strength_20261127/tools/study.py [name ...]

Without names every candidate is run, one after the other; several runs with different names may work at the same
time (the result file is merged at every save). Results: ``candidates.json`` in the folder above this file.
Everything is geometry and screening estimates with exploratory material values; nothing is a physical result.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

from pyfoldable.prototype import clevis

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parents[1]
CT1 = clevis.ClevisSpec()
BLEND = dict(skin="blended")
MATCHED = {"pin_force_inplane_n": 200.0, "pin_couple_nmm": 100.0, "stop_moment_nmm": 100.0}
CT2 = dict(skin="blended", tongue_mm=3.0, cheek_mm=1.5, pin_diameter_mm=5.0, pin_x_mm=6.0, tail_half_angle_deg=16.0,
           tail_reach_mm=4.0)
FRICTION = (0.1, 0.2, 0.3, 0.4)                          # pin friction coefficients for the seating check (not measured)

# name -> (changes from CT1, what the candidate is for)
CANDIDATES = {
    "CT1": ({}, "reference: flat plates and a root block, 2.4 mm tongue, 1.6 mm cheeks, pin 4.5 mm aft"),
    "P-65": (dict(tongue_mm=3.0, cheek_mm=1.5, pin_x_mm=5.5), "plates with the thicker tongue: separates the stack from the skin"),
    "B-61": (dict(**BLEND), "CT1's stack and pin inside a thickened section: the skin change alone"),
    "B-65": (dict(**BLEND, tongue_mm=3.0, cheek_mm=1.5, pin_x_mm=5.5), "thicker tongue, pin 1 mm further aft"),
    "B-71": (dict(**BLEND, tongue_mm=3.0, cheek_mm=1.8, pin_x_mm=5.5), "thicker tongue and cheeks"),
    "B-65-p60": (dict(**BLEND, tongue_mm=3.0, cheek_mm=1.5, pin_x_mm=6.0), "pin 1.5 mm aft: more seating, less travel"),
    "B-65-p50": (dict(**BLEND, tongue_mm=3.0, cheek_mm=1.5, pin_x_mm=5.0), "pin 0.5 mm aft: less seating, more travel"),
    "B-65-d5": (dict(**BLEND, tongue_mm=3.0, cheek_mm=1.5, pin_x_mm=5.5, pin_diameter_mm=5.0), "Ø5 pin in Ø5.2 holes"),
    "B-65-rim5": (dict(**BLEND, tongue_mm=3.0, cheek_mm=1.5, pin_x_mm=5.5, rim_cheek_mm=0.5), "thinner cheek rim: less thickening outboard"),
    "B-65-t34": (dict(**BLEND, tongue_mm=3.4, cheek_mm=1.3, pin_x_mm=5.5), "same stack, more of it in the tongue"),
    "B-65-R17": (dict(**BLEND, tongue_mm=3.0, cheek_mm=1.5, pin_x_mm=5.5, lap_radius_mm=17.0), "smaller lap disc: shorter zone, less travel"),
    "B-65-tail": (dict(**BLEND, tongue_mm=3.0, cheek_mm=1.5, pin_x_mm=5.5, tail_half_angle_deg=16.0, tail_reach_mm=4.0),
                  "wider and longer stop tail"),
    # refinement around the combination the first round points to: Ø5 pin, pin 6 mm aft, the wider tail
    "CT2": (dict(**CT2), "the combination: blended, 3.0 mm tongue, 1.5 mm cheeks, Ø5 pin, pin 6.0 mm aft, wider tail"),
    "CT2-p55": (dict(**CT2) | dict(pin_x_mm=5.5), "pin 0.5 mm forward: more travel, less seating"),
    "CT2-c18": (dict(**CT2) | dict(cheek_mm=1.8), "thicker cheeks: stronger, thicker section"),
    "CT2-d4": (dict(**CT2) | dict(pin_diameter_mm=4.0), "Ø4 pin: isolates the pin diameter"),
    "CT2-z": (dict(**CT2) | dict(zone_in_mm=12.0, zone_out_mm=8.0), "shorter blends: less span affected, steeper change"),
    "CT2-t60": (dict(**CT2) | dict(tongue_mm=2.8, cheek_mm=1.35), "thinner stack (6.0 mm): thinner section, less drag"),
    "CT2-t56": (dict(**CT2) | dict(tongue_mm=2.6, cheek_mm=1.25), "thinner still (5.6 mm)"),
    # third round, after the contact FE of CT2: its cheeks are an airfoil-shaped skin (net section 33 mm2 against
    # CT1's 84) and carry the highest stress. Same knuckle and outer surface as CT2, more of the stack in the cheeks
    "CT3": (dict(**CT2) | dict(tongue_mm=2.4, cheek_mm=1.8), "CT2's surface, CT1's tongue thickness, 0.3 mm more cheek skin"),
    "CT3-t26": (dict(**CT2) | dict(tongue_mm=2.6, cheek_mm=1.7), "CT2's surface, 0.2 mm more cheek skin"),
    # the tail's pocket is cut through the root where the section is thin (aft): a shorter tail needs a narrower pocket
    "CT3-r2": (dict(**CT2) | dict(tongue_mm=2.4, cheek_mm=1.8, tail_reach_mm=2.0), "CT3 with a 2 mm tail reach: half the pocket width in the root"),
    # in the combined reference case the tail root (a sharp corner where the tail leaves the tab) carried the peak
    "CT4": (dict(**CT2) | dict(tongue_mm=2.4, cheek_mm=1.8, tail_reach_mm=2.0, tail_half_angle_deg=22.0),
            "CT3-r2 with a ±22° tail: a third more width at the tail root"),
}


def spec_of(name: str) -> clevis.ClevisSpec:
    return clevis.with_spec(CT1, name=name, **CANDIDATES[name][0]) if name != "CT1" else CT1


def _j(x):
    if isinstance(x, dict):
        return {str(k): _j(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_j(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    if isinstance(x, np.ndarray):
        return x.tolist()
    return x


def save(path: Path, name: str, row: dict):
    cur = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    cur.setdefault("candidates", {})[name] = row
    path.write_text(json.dumps(_j(cur), indent=1), encoding="utf-8")


def seating(ld: dict, spec: clevis.ClevisSpec) -> dict:
    """The seating moment as a lever e = M / P against the pin's friction lever mu r. Both the moment and the pin
    force grow with the speed squared, so the ratio does not depend on the speed: below 1 the centrifugal load alone
    cannot be relied on to turn the blade onto its stop against pin friction."""
    e = ld["seating_moment_nmm"] / ld["pin_force_inplane_n"]
    r = 0.5 * spec.pin_diameter_mm
    return {"lever_mm": e, "pin_radius_mm": r, "ratio_to_friction": {f"{mu:g}": e / (mu * r) for mu in FRICTION},
            "friction_torque_nmm_at_0p3": 0.3 * r * ld["pin_force_inplane_n"]}


def evaluate(d, name: str) -> dict:
    t0 = time.time()
    spec = spec_of(name)
    row = {"purpose": CANDIDATES[name][1], "spec": spec.__dict__ | {"thickness_mm": spec.thickness_mm},
           "identity": clevis.identity(d, spec), "reason": ""}
    try:
        row["surface"] = {k: v for k, v in clevis.surface_report(d, spec).items() if k != "sections"}
        j = clevis.build(d, spec)
        sw = clevis.sweep_to_contact(j, step_deg=2.0)
        ld = clevis.loads(j, 6000.0)
        rows = clevis.strength(j, ld)
        gov = min((r for r in rows if r["rpm_screening"]), key=lambda r: r["rpm_screening"])
        synth = {"rpm": 0.0, "aero_included": True, "pin_force_inplane_n": MATCHED["pin_force_inplane_n"],
                 "pin_couple_nmm": MATCHED["pin_couple_nmm"], "stop_force_n": MATCHED["stop_moment_nmm"] / j["meta"]["stop_lever_mm"]}
        m = j["meta"]
        row.update({"sweep": {k: v for k, v in sw.items() if k != "rows"}, "sweep_rows": sw["rows"], "loads_6000": ld,
                    "strength_6000": rows, "lowest_hand_row": {"key": gov["key"], "rpm": gov["rpm_screening"]},
                    "matched": {r["key"]: r["stress_mpa"] for r in clevis.strength(j, synth)}, "seating": seating(ld, spec),
                    "sections_mm2": {"tongue_neck": m["tongue_neck_mm2"], "cheek_net": m["cheek_net_mm2"],
                                     "tongue_ligaments": 2.0 * (spec.tab_radius_mm - 0.5 * spec.hole_diameter_mm) * spec.tongue_mm,
                                     "cheek_root_width_thickness": m.get("cheek_root_wt_mm")},
                    "volumes_mm3": {"inner": j["inner"].volume, "outer": j["outer"].volume},
                    "pin_error_slope_note": "seating changes by about 173 N·mm per mm of pin position at 6000 rpm (law, CT1 record)"})
    except Exception as exc:                               # a failed build or check is a result, never a clear pose
        row["reason"] = f"{type(exc).__name__}: {exc}"
    row["seconds"] = round(time.time() - t0, 1)
    return row


def main(names):
    d = clevis.reference_design(ROOT)
    path = OUT / "candidates.json"
    for name in names or list(CANDIDATES):
        r = evaluate(d, name)
        save(path, name, r)
        sw, ld = r.get("sweep", {}), r.get("loads_6000", {})
        print(f"{name}: {r['seconds']} s; clear to {sw.get('clear_to_deg')}; mass {ld.get('outer_mass_g')}; seating "
              f"{ld.get('seating_moment_nmm')}; lowest {r.get('lowest_hand_row')}; {r['reason']}", flush=True)
    if not names:
        cur = json.loads(path.read_text(encoding="utf-8"))
        cur["matched_load"], cur["reference_design_sha256"] = MATCHED, d.identity
        path.write_text(json.dumps(_j(cur), indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1:])
