"""What the longer fold and the lighter tip do to the fold cycle: a few representative cases of the cycle model, B3 against the revision.

    ./venv/bin/python reports/prototype_13in_20261118/tip_fold_refinement_20261206/tools/dynamics.py C1

``fold_dynamics_20261205/tools/cycle.py`` supplies the inputs, the friction and contact states and the run; nothing of the
model changes. B3 ends its fold on its first contact; the revision ends it on its designed stop (``fold_end_<KEY>.json``)
and carries its own outer blade (mass, centre, inertia from its exported solid). Only representative cases are run: the
spring campaign of the earlier record is not reopened, and its windows are B3's.

Simulation cases, not operating instructions: prescribed speed histories, assumed friction, rigid bodies, the stops as
pure couples with capture. ``physical_qualification`` is false. Writes ``dynamics_<KEY>.json`` (scalars only).
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ref  # noqa: E402
import cycle  # noqa: E402  (the earlier record's tool, on the path through ref)

shc = cycle.shc
STATES = (("low", "centred"), ("mid", "centred"), ("high", "bore_edges"))
RUNS = (("rise1_fall1", "mid", "centred", "shaft_vertical"), ("rise0.3_fall0.3", "mid", "centred", "shaft_vertical"),
        ("rise0.3_fall10", "low", "centred", "shaft_vertical"), ("rise0.3_fall10", "high", "bore_edges", "shaft_vertical"),
        ("rise1_fall1", "mid", "centred", "shaft_horizontal"))


def inputs(key):
    if key not in ref.REVISIONS:
        return cycle.load_inputs(key)
    end = json.loads((ref.HERE / f"fold_end_{key}.json").read_text(encoding="utf-8"))
    stop = end.get("deliberate_stop") or end["incidental_contact"]
    root, fold_end = cycle.private_root, cycle.fold_end
    cycle.private_root = lambda k: ref.PRIVATE
    cycle.fold_end = lambda k, full: (stop["first_contact_deg"], f"fold_end_{key}.json of this record (bisection on the solids)")
    (ref.PRIVATE / key / "dynamics_inputs.json").unlink(missing_ok=True)       # its cache key does not see this record's fold end
    try:
        return cycle.load_inputs(key)
    finally:
        cycle.private_root, cycle.fold_end = root, fold_end


def one(key):
    inp = inputs(key)
    blade, w = cycle.blade_of(inp), inp["reference_rpm"] * shc.RPM
    end = inp["theta_max_rad"]
    thetas = np.linspace(0.0, end, 60)
    out = {"fold_end_deg": math.degrees(end), "fold_end_basis": inp["fold_end_basis"], "outer_mass_g": 1e3 * blade.mass_kg,
           "hinge_inertia_g_mm2": 1e9 * shc.hinge_inertia(blade), "reference_rpm": inp["reference_rpm"], "static": {}, "runs": []}
    free = [shc.static_torques(shc.HingeModel(blade), w, 0.0, float(t)) for t in thetas]
    out["static"]["opening_torque_at_the_fold_end_nmm"] = -1e3 * free[-1]["centrifugal_nm"]
    out["static"]["opening_torque_largest_on_the_path_nmm"] = max(-1e3 * r["centrifugal_nm"] for r in free)
    out["static"]["work_of_the_opening_torque_over_the_fold_mj"] = float(1e3 * sum(0.5 * (-free[i]["centrifugal_nm"] - free[i + 1]["centrifugal_nm"]) * (thetas[i + 1] - thetas[i])
                                                                                    for i in range(len(thetas) - 1)))
    for level, contact in STATES:
        m = cycle.model_of(inp, level, contact)
        rows = [shc.static_torques(m, w, 0.0, float(t)) for t in thetas]
        rest = [shc.static_torques(m, 0.0, 0.0, float(t))["closing_margin_nm"] for t in thetas]
        out["static"][f"{level}_{contact}"] = {
            "opens_on_the_whole_path_at_reference_speed": bool(min(r["opening_margin_nm"] for r in rows) > 0),
            "opening_load_over_capacity_min": min(-r["net_non_friction_nm"] / r["breakaway_capacity_nm"] for r in rows),
            "release_speed_steady_shaft_vertical": shc.release_speed(m, w, 0.0, (0.0,), samples=200),
            "closes_at_rest_at_every_angle_shaft_vertical": bool(min(rest) > 0)}
    histories = {f"rise{r:g}_fall{f:g}": (shc.ramp_cycle(w, r, 0.5, f, tail_s=1.5), r + 0.5) for r, f in cycle.CYCLES}
    for name, level, contact, orientation in RUNS:
        hist, fall = histories[name]
        case = {"group": "representative", "name": f"{name}_{level}_{contact}_{orientation}", "history": hist, "theta0_deg": math.degrees(end), "fall_from_s": fall,
                "model": {"level": level, "contact": contact, "orientation": orientation}}
        try:
            res = shc.run_cycle(cycle.model_of(inp, level, contact, orientation), hist, end)
        except RuntimeError as exc:
            out["runs"].append({"case": case["name"], "unresolved": str(exc)})
            continue
        row = cycle.public_row(case, res)
        keep = ("case", "deployed_and_seated", "impact_count", "closed", "final_state", "final_angle_deg", "residual_angle_deg", "largest_fold_after_release_deg",
                "shaft_torque_peak_nm", "shaft_angular_impulse_peak_nms", "pin_force_radial_peak_n", "energy_relative_residual")
        peak, seat = row["peak_impact"] or {}, row["first_seat_open"] or {}
        out["runs"].append({**{k: row[k] for k in keep}, "first_seat_open_s": seat.get("t_s"), "first_seat_open_rpm": seat.get("rpm"),
                            "peak_impact_kind": peak.get("kind"), "peak_impact_energy_mj": None if not peak else 1e3 * peak["pre_impact_kinetic_energy_j"],
                            "peak_impact_speed_rad_s": peak.get("pre_impact_speed_rad_s")})
    return out


def main(key, base="B3"):
    a, b = one(base), one(key)
    ratio = lambda x, y: None if not x or not y else y / x                                  # noqa: E731
    compare = []
    for ra, rb in zip(a["runs"], b["runs"]):
        compare.append({"case": ra["case"], "deployed_and_seated": [ra.get("deployed_and_seated"), rb.get("deployed_and_seated")], "closed": [ra.get("closed"), rb.get("closed")],
                        "first_seat_open_s": [ra.get("first_seat_open_s"), rb.get("first_seat_open_s")],
                        "peak_impact_energy_mj": [ra.get("peak_impact_energy_mj"), rb.get("peak_impact_energy_mj")],
                        "peak_impact_energy_ratio": ratio(ra.get("peak_impact_energy_mj"), rb.get("peak_impact_energy_mj")),
                        "shaft_angular_impulse_peak_ratio": ratio(ra.get("shaft_angular_impulse_peak_nms"), rb.get("shaft_angular_impulse_peak_nms")),
                        "residual_angle_deg": [ra.get("residual_angle_deg"), rb.get("residual_angle_deg")]})
    doc = {"schema": "pyfoldable.prototype.fold_cycle_representative/1", "physical_qualification": False, "order": f"[{base}, {key}]", "limits": cycle.LIMITS + [
               "representative cases only: the earlier record's full matrix and its spring windows are B3's and were not run again",
               "the folded-position stop is a pure couple with capture, like the deployed one: the pad's stress at the folded stop is not resolved"],
           base: a, key: b, "comparison": compare,
           "ratios": {"outer_mass": b["outer_mass_g"] / a["outer_mass_g"], "hinge_inertia": b["hinge_inertia_g_mm2"] / a["hinge_inertia_g_mm2"],
                      "opening_torque_at_the_fold_end": b["static"]["opening_torque_at_the_fold_end_nmm"] / a["static"]["opening_torque_at_the_fold_end_nmm"],
                      "work_of_the_opening_torque_over_the_fold": b["static"]["work_of_the_opening_torque_over_the_fold_mj"] / a["static"]["work_of_the_opening_torque_over_the_fold_mj"]}}
    cycle.dump(ref.HERE / f"dynamics_{key}.json", doc)
    print(json.dumps(doc["ratios"], indent=1))
    for row in compare:
        print(row)
    for k in (base, key):
        print(k, {s: v for s, v in doc[k]["static"].items()})


if __name__ == "__main__":
    main(sys.argv[1])
