"""The two fold ends under the same cases: the stop at 95 deg against the stop at 100 deg on the same tip, and the surface revision.

    ./venv/bin/python reports/prototype_13in_20261118/joint_continuity_20261208/tools/dyn.py T95 C1 S2

Two parts, kept apart:

1. **Arrival.** The cycle model of ``fold_dynamics_20261205`` (rigid outer blade, prescribed speed histories, assumed
   friction states, capture at both stops) is run for each key with the same histories, friction and orientation. Each
   key carries its own outer blade (mass, centre and inertia from its exported solid) and its own fold end. From every run
   the speed with which the blade arrives at the deployed stop and at the folded-position stop is read, each stop on its own.

2. **The stop itself, as a labelled sensitivity model.** A rigid capture gives an impulse and no force, and an energy alone
   gives no force either: a force needs a stiffness. The model is one degree of freedom, the blade's inertia about the pin
   against a linear spring at the stop's lever with the driving torque of that instant held constant:

       peak torque = T + sqrt(T^2 + k_theta I omega^2),   k_theta = k r^2,   peak force = peak torque / r

   The stiffness k is not known and is not fitted to anything. Three named levels (``LEVELS``) are run and every result
   is given at all three; they are a spread, not a proven bracket (nothing shows that the real stiffness lies between
   them). No stopping distance is chosen. A damper in parallel lowers the spring's first peak by the factor listed in
   ``damping`` (without drive). What is in series with the contact and not modelled (the blade's own bending, the pin's
   float being taken up, the cheeks) only lowers the stiffness.

Simulation cases, not operating instructions, and no strength result: ``physical_qualification`` is false. No spring
and no latch is designed here; B3's spring windows are not carried over. Public file: ``dynamics.json`` (arrival speeds
and energies, ratios between the keys, and for each stop and level the cases whose bearing stress passes the exploratory
value). Private file: torques, forces, stiffnesses, patch sizes, levers, contact times and the stress ratios themselves:
beside the public modulus and inertia they would give the stop's lever back. A run adds its keys to both files.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import jc  # noqa: E402
from jc import ref  # noqa: E402
import cycle  # noqa: E402  (fold_dynamics_20261205's tool, on the path through ref)
from pyfoldable.prototype import clevis  # noqa: E402

shc = cycle.shc
REF_HERE = jc.HERE.parent / "tip_fold_refinement_20261206"
E_MPA, ACROSS = 3000.0, 0.7                # the contact records' PLA modulus and its ratio across the layers (screening values)
ALLOWABLE_MPA = {"in_plane": 40.0, "interlayer": 20.0}     # the contact records' exploratory values; nothing is measured
LEVELS = {
    "patch": "the contact patch alone: a block of the patch's area compressed over a depth equal to the patch's size (the stiffest of the three; not an upper bound)",
    "member": "the patch in series with the member behind it. Deployed stop: the stop tail as a short cantilever plate (bending and shear) "
              "from the tab's rim. Folded stop: no closed form for the bitten corner and the nose, so the deployed stop's ratio of member "
              "to patch is used (an assumption, labelled)",
    "soft": "a tenth of the member level, chosen and not derived: what the blade's own bending, the pin's float and the cheeks might add (not modelled)",
}
DAMPING = {"zeta": 0.1, "what": "the spring force's first peak with a viscous damper in parallel, without drive; the damper's own force is not added",
           "first_peak_factor_without_drive": math.exp(-0.1 / math.sqrt(0.99) * math.atan(math.sqrt(0.99) / 0.1))}
FRICTION = (("low", "centred"), ("mid", "centred"), ("high", "bore_edges"))


def roots(key):
    """(private folder of the solids, record folder of the fold end) of a key: this record's, or the earlier record's for its own keys."""
    return (jc.PRIVATE, jc.HERE) if key in jc.REVISIONS else (jc._REF_PRIVATE, REF_HERE)


def inputs(key):
    """``cycle.load_inputs`` with the key's own solids and its own fold end (the designed stop, read on the solids)."""
    private, record = roots(key)
    end = json.loads((record / f"fold_end_{key}.json").read_text(encoding="utf-8"))
    stop = end.get("deliberate_stop") or end["incidental_contact"]
    saved = cycle.private_root, cycle.fold_end
    cycle.private_root = lambda k: private
    cycle.fold_end = lambda k, full: (stop["first_contact_deg"], f"fold_end_{key}.json (bisection on the solids)")
    if key in jc.REVISIONS:                                                  # its cache key does not see the fold end's record; an earlier
        (private / key / "dynamics_inputs.json").unlink(missing_ok=True)    # record's key keeps its own cache (made with its own fold end)
    try:
        return cycle.load_inputs(key)
    finally:
        cycle.private_root, cycle.fold_end = saved


def stops(key):
    """Lever and patch of the two stops, read on the key's short joint (private)."""
    b3d = clevis.cad._b3d()
    c = jc.context(key)
    s = c["spec"]
    j = clevis.build(c["d"], s, stub_mm=(30.0, 40.0))
    m = j["meta"]
    tail_w = 2.0 * s.lap_radius_mm * math.sin(math.radians(s.tail_half_angle_deg))          # the tail across its load, at the lap radius
    tail_l = s.lap_radius_mm + s.tail_reach_mm - s.tab_radius_mm                            # from the tab's rim to the tail's end
    bend = 3.0 * E_MPA * (s.tongue_mm * tail_w ** 3 / 12.0) / tail_l ** 3
    shear = E_MPA / (2.0 * 1.35) * (s.tongue_mm * tail_w) / (1.2 * tail_l)
    out = {"open": {"lever_mm": m["stop_lever_mm"], "patch_mm2": m["stop_face_mm2"], "member_n_per_mm": 1.0 / (1.0 / bend + 1.0 / shear),
                    "member_what": "stop tail as a cantilever plate: bending 3EI/L^3 and shear GA/(1.2 L) in series"}}
    if not m.get("fold_stop"):                                                              # no designed folded stop: the fold ends on the bare corner
        out["folded"] = None
        return _levels(out)
    past = 0.4                                                                              # deg past the stop: the pad's landing as a volume
    com = clevis._bool("&", j["inner"], clevis.outer_at(j, s.fold * (s.fold_stop_deg + past)))
    bb = (m["location"].inverse() * b3d.Compound(clevis._w(com))).bounding_box()
    out["folded"] = {"lever_mm": float(math.hypot(0.5 * (bb.min.X + bb.max.X), 0.5 * (bb.min.Y + bb.max.Y))),
                     "patch_mm2": float(m["fold_stop"]["pad_along_the_face_mm"] * bb.size.Z), "member_n_per_mm": None,
                     "patch_what": f"pad length along its face times the axial extent of the common volume {past:g} deg past the stop "
                                   "(the patch is not a rectangle: an upper estimate of its area, so the bearing stress read on it is a lower one)",
                     "overlap_past_the_stop_mm3": clevis.volume(com)}
    return _levels(out)


def _levels(out):
    live = [st for st in out.values() if st]
    for st in live:
        st["patch_n_per_mm"] = E_MPA * ACROSS * st["patch_mm2"] / math.sqrt(st["patch_mm2"])
    ratio = 1.0 / (1.0 + out["open"]["patch_n_per_mm"] / out["open"]["member_n_per_mm"])   # member-in-series over patch, deployed stop
    for st in live:
        st["k_n_per_mm"] = {"patch": st["patch_n_per_mm"], "member": st["patch_n_per_mm"] * ratio, "soft": 0.1 * st["patch_n_per_mm"] * ratio}
    return out


def peak(inertia_kg_m2, omega_rad_s, drive_nm, k_n_per_mm, lever_mm):
    """Peak stop force [N] of the one-degree-of-freedom model, and half a period of the spring and the inertia [s] (the contact's
    duration without drive; with drive it is longer)."""
    r = lever_mm * 1e-3
    k_theta = k_n_per_mm * 1e3 * r * r
    torque = drive_nm + math.sqrt(drive_nm ** 2 + k_theta * inertia_kg_m2 * omega_rad_s ** 2)
    return torque / r, math.pi * math.sqrt(inertia_kg_m2 / k_theta)


def one(key):
    inp = inputs(key)
    blade, w = cycle.blade_of(inp), inp["reference_rpm"] * shc.RPM
    end, inertia = inp["theta_max_rad"], shc.hinge_inertia(blade)
    thetas = np.linspace(0.0, end, 60)
    free = [shc.static_torques(shc.HingeModel(blade), w, 0.0, float(t)) for t in thetas]
    seat_nm = -free[0]["centrifugal_nm"]                              # the centrifugal torque that seats the open blade at the reference speed
    out = {"fold_end_deg": math.degrees(end), "fold_end_basis": inp["fold_end_basis"], "outer_mass_g": 1e3 * blade.mass_kg, "hinge_inertia_g_mm2": 1e9 * inertia,
           "reference_rpm": inp["reference_rpm"],
           "static": {"seating_torque_open_at_reference_speed_nmm": 1e3 * seat_nm,
                      "opening_torque_at_the_fold_end_nmm": -1e3 * free[-1]["centrifugal_nm"],
                      "work_of_the_opening_torque_over_the_fold_mj": float(1e3 * sum(0.5 * (-free[i]["centrifugal_nm"] - free[i + 1]["centrifugal_nm"]) * (thetas[i + 1] - thetas[i])
                                                                                      for i in range(len(thetas) - 1)))},
           "runs": []}
    histories = {f"rise{r:g}_fall{f:g}": shc.ramp_cycle(w, r, 0.5, f, tail_s=1.5) for r, f in cycle.CYCLES}
    for name, hist in histories.items():
        for level, contact in FRICTION:
            row = {"case": f"{name}_{level}_{contact}_shaft_vertical"}
            try:
                res = shc.run_cycle(cycle.model_of(inp, level, contact, "shaft_vertical"), hist, end)
            except RuntimeError as exc:
                out["runs"].append({**row, "unresolved": str(exc)})
                continue
            ev = res["events"]
            for stop in ("open", "folded"):
                hits = [e for e in ev if e["kind"] == f"impact_{stop}"]
                first = max(hits, key=lambda e: e["pre_impact_kinetic_energy_j"], default=None)
                row[stop] = None if first is None else {
                    "arrival_speed_rad_s": abs(first["pre_impact_speed_rad_s"]), "arrival_energy_mj": 1e3 * first["pre_impact_kinetic_energy_j"],
                    "rotor_rpm": first["omega_rad_s"] / shc.RPM, "impacts": len(hits),
                    # the size of the net torque without friction at that instant, taken as pressing into the stop whatever its sign (the larger force)
                    "torque_at_arrival_nmm": 1e3 * abs(first.get("net_non_friction_nm", 0.0))}
            row.update(closed=res["summary"]["closed"], final_state=res["summary"]["final_state"], energy_relative_residual=res["checks"]["energy"]["relative_residual"])
            out["runs"].append(row)
    return out, inertia


PRIVATE_STATIC = ("seating_torque_open_at_reference_speed_nmm", "opening_torque_at_the_fold_end_nmm", "work_of_the_opening_torque_over_the_fold_mj")


def main(keys):
    pub_path, priv_path = jc.HERE / "dynamics.json", jc.PRIVATE / "dynamics_private.json"
    old = json.loads(pub_path.read_text(encoding="utf-8")) if pub_path.exists() else {}
    private = json.loads(priv_path.read_text(encoding="utf-8")) if priv_path.exists() else {}
    private.update({"schema": "pyfoldable.prototype.stop_sensitivity_private/2", "physical_qualification": False})
    designs = dict(old.get("designs", {}))
    for key in keys:
        try:
            a, inertia = one(key)
        except FileNotFoundError as exc:
            print(key, "skipped: its solids or its fold end are missing:", exc, flush=True)
            continue
        st = stops(key)
        static_n = a["static"]["seating_torque_open_at_reference_speed_nmm"] / st["open"]["lever_mm"]
        rows = []
        for run in a["runs"]:
            for stop in ("open", "folded"):
                hit, s = run.get(stop), st.get(stop)
                if not hit or not s:
                    continue
                for level, k in s["k_n_per_mm"].items():
                    f, dt = peak(inertia, hit["arrival_speed_rad_s"], 1e-3 * hit["torque_at_arrival_nmm"], k, s["lever_mm"])
                    rows.append({"case": run["case"], "stop": stop, "level": level, "peak_force_n": f, "half_period_s": dt, "bearing_mpa": f / s["patch_mm2"],
                                 "bearing_over_in_plane_exploratory": f / s["patch_mm2"] / ALLOWABLE_MPA["in_plane"],
                                 "peak_over_the_open_stops_static_seating_force": f / static_n})
        private[key] = {"stops": st, "rows": rows, "static": a["static"], "static_seating_force_at_the_open_stop_n": static_n,
                        "torque_at_arrival_nmm": {r["case"]: {stop: (r.get(stop) or {}).get("torque_at_arrival_nmm") for stop in ("open", "folded")} for r in a["runs"]}}
        verdict = {}
        for stop in ("open", "folded"):
            for level in LEVELS:
                sel = [r for r in rows if r["stop"] == stop and r["level"] == level]
                if sel:
                    over = sorted(r["case"] for r in sel if r["bearing_mpa"] > ALLOWABLE_MPA["in_plane"])
                    verdict[f"{stop}_{level}"] = {"cases": len(sel), "cases_over_the_in_plane_exploratory_value": over,
                                                  "cases_over_the_interlayer_exploratory_value": sum(r["bearing_mpa"] > ALLOWABLE_MPA["interlayer"] for r in sel)}
        for run in a["runs"]:                                           # the torque at arrival is a lever times public numbers: private
            for stop in ("open", "folded"):
                (run.get(stop) or {}).pop("torque_at_arrival_nmm", None)
        designs[key] = {**{k: v for k, v in a.items() if k != "static"}, "stop_sensitivity": verdict}
        print(key, "fold end", round(a["fold_end_deg"], 3), "mass g", round(a["outer_mass_g"], 3), "seating N.mm", round(a["static"]["seating_torque_open_at_reference_speed_nmm"], 1), flush=True)
        for k, v in verdict.items():
            worst = max((r for r in rows if f"{r['stop']}_{r['level']}" == k), key=lambda r: r["bearing_mpa"])
            mild = min((r for r in rows if f"{r['stop']}_{r['level']}" == k), key=lambda r: r["bearing_mpa"])
            print("  ", k, "over", len(v["cases_over_the_in_plane_exploratory_value"]), "of", v["cases"], "| bearing/40:", round(mild["bearing_over_in_plane_exploratory"], 3), "to",
                  round(worst["bearing_over_in_plane_exploratory"], 3), "| peak/static:", round(mild["peak_over_the_open_stops_static_seating_force"], 1), "to",
                  round(worst["peak_over_the_open_stops_static_seating_force"], 1), flush=True)
    ratio = lambda x, y: None if not x or not y else y / x                                     # noqa: E731
    order = [k for k in ("T95", "C1", "S1", "S2") if k in designs] + [k for k in designs if k not in ("T95", "C1", "S1", "S2")]
    ratios = {}
    if order:
        base = order[0]
        for key in order[1:]:
            a, b, pa, pb = designs[base], designs[key], private[base], private[key]
            by = {r["case"]: r for r in a["runs"]}
            peaks = {(r["case"], r["stop"], r["level"]): r["peak_force_n"] for r in pa["rows"]}
            ratios[key] = {
                "outer_mass": b["outer_mass_g"] / a["outer_mass_g"], "hinge_inertia": b["hinge_inertia_g_mm2"] / a["hinge_inertia_g_mm2"],
                **{k: pb["static"][k] / pa["static"][k] for k in PRIVATE_STATIC},
                "arrival_energy_by_case": {r["case"]: {stop: ratio((by[r["case"]].get(stop) or {}).get("arrival_energy_mj"), (r.get(stop) or {}).get("arrival_energy_mj"))
                                                       for stop in ("open", "folded")} for r in b["runs"] if r["case"] in by},
                "peak_force_member_level_by_case": {f"{r['case']} {r['stop']}": ratio(peaks.get((r["case"], r["stop"], r["level"])), r["peak_force_n"])
                                                    for r in pb["rows"] if r["level"] == "member"}}
            print("ratios", key, "/", base, {k: round(v, 4) for k, v in ratios[key].items() if not isinstance(v, dict)}, flush=True)
    doc = {"schema": "pyfoldable.prototype.stop_sensitivity/2", "physical_qualification": False, "keys": order, "levels": LEVELS, "damping": DAMPING,
           "modulus_mpa": E_MPA, "modulus_ratio_across_layers": ACROSS, "exploratory_allowables_mpa": ALLOWABLE_MPA,
           "withheld": {"keys": ["torques at the stops and at arrival", "peak forces", "stiffnesses", "patch areas", "levers", "half periods", "bearing stress and its ratio to the "
                                 "exploratory values", "peak force over the static seating force"],
                        "why": "beside the public modulus, inertia, mass and speed each of them gives the stop's lever or the centre of mass's lever back; they are in the "
                               "owner-private dynamics_private.json"},
           "limits": cycle.LIMITS + [
               "the stop model is a sensitivity model: one degree of freedom, a linear spring at the stop, the torque at arrival held constant during the contact",
               "three chosen stiffness levels, not a proven bracket; nothing is fitted to a measurement and no stopping distance is assumed",
               "a rigid blade: its bending during the impact, the pin's float and the cheeks' compliance are in series and not modelled",
               "bearing stress on the patch only: the stress at the tail's root, the bitten corner, the facet and the pin hole during the impact is not resolved",
               "the folded stop's patch area is an upper estimate, so its bearing stress is a lower one; its member stiffness borrows the deployed stop's ratio",
               "the exploratory values are screening numbers for static load; no impact, fatigue or creep value exists for the print",
               "of several impacts at one stop in a run the one with the largest energy is read",
               "no spring, latch or damper is designed; the earlier record's spring windows are B3's"],
           "designs": designs, "ratios_to_" + (order[0] if order else "none"): ratios}
    cycle.dump(pub_path, doc)
    jc.PRIVATE.mkdir(parents=True, exist_ok=True)
    priv_path.write_text(json.dumps(private, indent=1, default=float) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:] or ["T95", "C1", "S2"])
