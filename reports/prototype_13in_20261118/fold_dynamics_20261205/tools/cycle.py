"""Fold-cycle record of one profile-assembly design: ``pyfoldable.dynamics.skew_hinge_cycle`` on the drawn outer blade.

    ./venv/bin/python reports/prototype_13in_20261118/fold_dynamics_20261205/tools/cycle.py A1

Reads (private) the design's ``alternative_full.json`` and outer-blade solid, and the reference candidate's stored
aerodynamic resultant; writes the public ``cycle_<KEY>.json`` (scalars and maps only: no hinge point, axis, centre of
mass or inertia tensor) and ``fig_cycle_<KEY>_*.png`` here, and the full time series (private) under
``outputs/private/profile_assembly_20261205/<KEY>/cycle/``.

Simulation cases, not operating instructions: prescribed speed histories, assumed friction ranges (no measured
friction), no motor model, rigid bodies, impact stress unresolved. ``physical_qualification`` is false throughout.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO))

from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402

PRIVATE_ROOT = REPO / "outputs/private/profile_assembly_20261205"       # R0 and the A designs (the earlier record)
PRIVATE_ROOT_B = REPO / "outputs/private/fold_dynamics_20261205"        # the revisions of this record (rev.py)


def private_root(key: str):
    return PRIVATE_ROOT_B if key.startswith("B") else PRIVATE_ROOT


REFERENCE = REPO / "outputs/private/source/candidates/SB-h231-p8-t20-c18-fwd55-r73/candidate_full.json"
LOAD_POINT = "candidate's own speed"
DENSITY_G_CM3 = 1.24                      # PLA, solid part
INPUT_SCHEMA = "fold_dynamics_inputs/2"    # raise it with any change to the conversions in load_inputs (the cache key)
FOLD_DEG = 87.0                           # set in main from the inputs: where the fold ends in the model
# Assumed ranges for PLA on a steel sleeve and PLA/steel faces: not measurements of this hinge.
FRICTION = {"low": (0.20, 0.15), "mid": (0.40, 0.275), "high": (0.60, 0.40)}
RAMPS_S = (0.3, 1.0, 3.0, 10.0)           # "rapid" 0.3 and 1 s, "gradual" 3 and 10 s (accelerations in the output)
CYCLES = ((0.3, 0.3), (1.0, 1.0), (3.0, 3.0), (10.0, 10.0), (0.3, 10.0), (10.0, 0.3))
ORIENTATION = {"shaft_vertical": (0.0, 0.0, -shc.G0), "shaft_horizontal": (-shc.G0, 0.0, 0.0)}
PHASES = tuple(np.linspace(0.0, 2.0 * math.pi, 12, endpoint=False))
LIMITS = ["prescribed speed histories (a real motor may not deliver the shaft torque they demand; no motor model)",
          "assumed friction ranges and contact states; no measured friction",
          "rigid bodies: no flexibility, no clearance motion, stop and spring as pure couples",
          "impact with a declared restitution (0, capture, unless a run states its own); impact stress unresolved",
          "aerodynamic hinge moment only as the reference candidate's forward-flight value with declared folded bounds; "
          "still air and windmilling are without data; the aerodynamic force is not in the pin reaction (friction capacity)",
          "mass properties from the drawn solid at the declared density; nothing weighed"]


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dump(path, data, digits=7):
    """JSON with LF endings; floats to ``digits`` significant figures (None keeps them exact)."""
    def clean(o):
        if isinstance(o, dict):
            return {str(k): clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [clean(v) for v in o]
        if isinstance(o, np.ndarray):
            return clean(o.tolist())
        if isinstance(o, (bool, np.bool_)):
            return bool(o)
        if isinstance(o, (float, np.floating)):
            return (float(o) if digits is None else float(f"{float(o):.{digits}g}")) if math.isfinite(o) else None
        if isinstance(o, np.integer):
            return int(o)
        return o
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(clean(data), indent=1, ensure_ascii=False)
    text = re.sub(r"\[\s+([^\[\]{}]*?)\s+\]", lambda m: "[" + re.sub(r"\s*\n\s*", " ", m.group(1)) + "]", text)    # lists of scalars on one line
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text + "\n")


# ------------------------------------------------------------------------------------------------ inputs
def load_inputs(key):
    """SI inputs of the outer blade and its hinge (private), cached beside the design with the source hashes."""
    folder = private_root(key) / key
    step, full_path, cache = folder / "step/dis_kanat.step", folder / "alternative_full.json", folder / "dynamics_inputs.json"
    sources = {"alternative_full.json": sha(full_path), "step/dis_kanat.step": sha(step), "reference candidate_full.json": sha(REFERENCE)}
    if (HERE / f"fold_limit_{key}.json").exists():
        sources[f"fold_limit_{key}.json"] = sha(HERE / f"fold_limit_{key}.json")
    if cache.exists():
        data = json.loads(cache.read_text(encoding="utf-8"))
        if data.get("schema") == INPUT_SCHEMA and data.get("sources") == sources and data.get("density_g_cm3") == DENSITY_G_CM3:
            return data
    import build123d as b3d
    from pyfoldable.prototype import mass
    full = json.loads(full_path.read_text(encoding="utf-8"))
    ref = json.loads(REFERENCE.read_text(encoding="utf-8"))["loads"][LOAD_POINT]
    volume, _, centroid, inertia = mass.solid_props(b3d.import_step(str(step)))
    rho = DENSITY_G_CM3 * 1e-6                                              # kg/mm³
    pl, load, hw = full["placement"], full["loads"][LOAD_POINT], full["placement"]["hardware"]
    n = np.array(pl["n_pin_axis"], dtype=float)
    if abs(np.linalg.norm(n) - 1.0) > 1e-9:                                 # used as recorded: never rescaled here
        raise ValueError("The recorded pin axis is not a unit vector.")
    aero = ref["aero_resultant"]
    data = {
        "schema": INPUT_SCHEMA, "key": key, "physical_qualification": False, "sources": sources, "density_g_cm3": DENSITY_G_CM3,
        "frame": "rotor frame, z along the shaft, blade along +y, fold angle 0 (deployed); SI",
        "mass_kg": rho * volume, "com_m": [c * 1e-3 for c in centroid], "inertia_com_kg_m2": (np.array(inertia) * rho * 1e-6).tolist(),
        "hinge_point_m": [p * 1e-3 for p in pl["pin_point_P"]], "hinge_axis": n.tolist(), "fold_sign": int(pl["fold_sign"]),
        "theta_max_rad": math.radians(fold_end(key, full)[0]), "fold_end_basis": fold_end(key, full)[1],
        "face_land_radius_m": float(full["spec"].get("face_land_mm") or 0.0) * 1e-3,
        "pin_diameter_m": full["spec"]["pin_diameter_mm"] * 1e-3, "hole_diameter_m": pl["hole_diameter_mm"] * 1e-3,
        "knuckle_thickness_m": pl["knuckle_thickness_mm"] * 1e-3, "washer_outer_diameter_m": hw["washer"]["outer_diameter_mm"] * 1e-3,
        "reference_rpm": ref["rpm"],
        "aero": {"label": "reference candidate's stored resultant on the outer blade in forward flight at 8 m/s and 7.41 N rotor thrust, "
                          "at its own speed; not recomputed for this skin",
                 "moment_about_hinge_point_nm": [v * 1e-3 for v in aero["moment_about_point_nmm"]], "force_n": aero["force_n"],
                 "hinge_moment_on_theta_nm": int(pl["fold_sign"]) * float(np.dot(aero["moment_about_point_nmm"], n)) * 1e-3},
        "record": {"what": "the design record's own values at the load point, for comparison", "rpm": load["rpm"],
                   "outer_mass_g": full["mass"]["outer_g"], "outer_cg_mm": full["mass"]["outer_cg_mm"],
                   "outer_inertia_about_pin_axis_g_mm2": full["mass"]["outer_inertia_about_pin_axis_g_mm2"],
                   "seating_moment_nmm": load["seating_moment_nmm"], "cf_force_n": load["cf_force_n"],
                   "pin_force_inplane_n": load["pin_force_inplane_n"], "pin_axial_force_n": load["pin_axial_force_n"],
                   "pin_couple_nmm": load["pin_couple_nmm"]},
    }
    dump(cache, data, digits=None)
    return json.loads(cache.read_text(encoding="utf-8"))


def fold_end(key, full):
    """Where the fold ends in the model: the first contact of the nominal solids (``fold_limit.py``, bisection) when that record exists,
    else the last clear angle of the design record's one-degree sweep. This joint has no designed fold-end stop: the contact is the end."""
    p = HERE / f"fold_limit_{key}.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))["first_contact_deg"], "first contact of the nominal solids (fold_limit, bisection)"
    return full["nominal_fold"]["clear_to_deg"], "last clear angle of the one-degree sweep (no fold_limit record)"


def blade_of(inp):
    return shc.OuterBlade(inp["mass_kg"], tuple(inp["com_m"]), tuple(map(tuple, inp["inertia_com_kg_m2"])), tuple(inp["hinge_point_m"]),
                          tuple(inp["hinge_axis"]), inp["theta_max_rad"], inp["fold_sign"])


def contact_states(inp):
    """How a rigid hinge with radial clearance may carry the pin loads: assumed states, none of them measured."""
    r_pin, r_hole, r_w, t = inp["pin_diameter_m"] / 2, inp["hole_diameter_m"] / 2, inp["washer_outer_diameter_m"] / 2, inp["knuckle_thickness_m"]
    r_out, on = (inp["face_land_radius_m"], "the cheek's face land") if inp.get("face_land_radius_m") else (r_w, "an annulus of the washer's size on the cheek (whole-face contact has no defined radius)")
    r_face = 2.0 / 3.0 * (r_out ** 3 - r_hole ** 3) / (r_out ** 2 - r_hole ** 2)   # uniform pressure on that annulus
    return {
        "centred": {"pin_radius_m": r_pin, "face_radius_m": r_face, "couple_factor": 0.0,
                    "what": f"pin force on the bore at the sleeve radius, axial force on {on}; the couple across the pin is not counted (lower bound)"},
        "bore_edges": {"pin_radius_m": r_hole, "face_radius_m": r_face, "couple_factor": 2.0 * r_hole / t,
                       "what": "radial clearance taken up by tilt: the couple across the pin as two bore-edge forces one knuckle thickness apart"},
        "faces": {"pin_radius_m": r_pin, "face_radius_m": r_face, "couple_factor": 1.0,
                  "what": f"the couple across the pin carried by face contact on {on}: two face forces 2·r_face apart"},
    }


def model_of(inp, level="mid", contact="centred", orientation="shaft_vertical", aero=None, spring=None, psi0=0.0, restitution=0.0):
    c = contact_states(inp)[contact]
    friction = shc.HingeFriction(*FRICTION[level], c["pin_radius_m"], c["face_radius_m"], couple_factor=c["couple_factor"])
    moment = None if aero is None else shc.AeroHingeMoment(inp["aero"]["hinge_moment_on_theta_nm"], inp["reference_rpm"] * shc.RPM, aero,
                                                           label=inp["aero"]["label"])
    return shc.HingeModel(blade_of(inp), friction=friction, spring=spring, aero=moment, gravity_shaft_frame_m_s2=ORIENTATION[orientation], psi0_rad=psi0,
                          restitution=restitution)


# ------------------------------------------------------------------------------------------------ cases
def build_cases(w):
    """The run matrix: (group, name, history, theta0 [deg], model keywords, time the speed starts to fall or None)."""
    cases = []

    def add(group, name, hist, theta0=None, fall=None, **kw):
        cases.append({"group": group, "name": name, "history": hist, "theta0_deg": FOLD_DEG if theta0 is None else theta0, "fall_from_s": fall, "model": kw})

    cycles = {f"rise{r:g}_fall{f:g}": (shc.ramp_cycle(w, r, 0.5, f, tail_s=1.5), r + 0.5) for r, f in CYCLES}
    for name, (hist, fall) in cycles.items():
        for level in FRICTION:
            for contact in ("centred", "bore_edges", "faces"):
                add("friction_matrix", f"{name}_{level}_{contact}", hist, fall=fall, level=level, contact=contact)
        add("orientation", f"{name}_horizontal", hist, fall=fall, orientation="shaft_horizontal")
    for name in ("rise1_fall1", "rise0.3_fall10"):
        for bound in ("zero", "cosine_fade", "held"):
            add("forward_flight_aero", f"{name}_aero_{bound}", cycles[name][0], fall=cycles[name][1], aero=bound)
        for e in (0.3, 0.6):                    # the stops capture by declaration: how much rests on that
            add("restitution", f"{name}_e{e:g}", cycles[name][0], fall=cycles[name][1], restitution=e)
        for level in ("low", "high"):
            add("orientation", f"{name}_horizontal_{level}", cycles[name][0], fall=cycles[name][1], orientation="shaft_horizontal", level=level)
    for theta0 in (45.0, 10.0):
        for rise in (0.3, 1.0):
            add("initial_angle", f"spinup{rise:g}_from{theta0:g}", shc.ramp_cycle(w, rise, 0.5, 1.0, tail_s=1.5), theta0, fall=rise + 0.5)
        add("constant_speed", f"hold_from{theta0:g}", shc.SpeedHistory((0.0, 1.0), (w, w), "constant reference speed"), theta0)
    add("constant_speed", "hold_seated", shc.SpeedHistory((0.0, 1.0), (w, w), "constant reference speed"), 0.0)
    for level in FRICTION:
        add("abrupt_reduction", f"to30pct_{level}", shc.abrupt_reduction(w, 0.3 * w, 0.05, 0.3, 1.5), 0.0, fall=0.3, level=level)
        add("abrupt_reduction", f"to_rest_{level}", shc.abrupt_reduction(w, 0.0, 0.05, 0.3, 1.5), 0.0, fall=0.3, level=level)
        add("stop_restart", f"stop_restart_{level}", shc.stop_restart(w, 1.0, 0.5, 1.0, 1.0, restart_hold_s=0.5), fall=1.5, level=level)
    add("reverse_rotation", "rise1_fall1_reverse", shc.ramp_cycle(-w, 1.0, 0.5, 1.0, tail_s=1.5), fall=1.5)
    return cases, cycles


def first(events, kind, after=-math.inf):
    return next((e for e in events if e["kind"] == kind and e["t_s"] >= after), None)


def public_row(case, res):
    """Scalars of one run for the public record (events as counts and the key events with their torques)."""
    ev, s, summary = res["events"], res["series"], res["summary"]
    fall = case["fall_from_s"]

    def brief(e):
        if e is None:
            return None
        keys = ("t_s", "omega_rad_s", "omega_dot_rad_s2", "theta_rad", "centrifugal_nm", "euler_nm", "gravity_nm", "aero_nm", "spring_nm",
                "net_non_friction_nm", "friction_static_capacity_nm", "pin_force_radial_n", "pin_force_axial_n", "pin_couple_nm",
                "pre_impact_speed_rad_s", "pre_impact_kinetic_energy_j", "shaft_angular_impulse_nms")
        return {"kind": e["kind"], "rpm": e["omega_rad_s"] / shc.RPM, "theta_deg": math.degrees(e["theta_rad"]), **{k: e[k] for k in keys if k in e}}

    seat = first(ev, "seat_open")
    release = None if fall is None else next((e for e in ev if e["kind"] in ("unseat_open", "release") and e["t_s"] >= fall), None)
    after = s["t_s"] >= (release["t_s"] if release else math.inf)
    impacts = [e for e in ev if e["kind"].startswith("impact_")]
    return {
        "group": case["group"], "case": case["name"], "history": res["history"]["label"], "theta0_deg": case["theta0_deg"], **case["model"],
        "deployed_and_seated": seat is not None or int(s["state"][0]) == shc.SEATED_OPEN,
        "first_seat_open": brief(seat), "peak_impact": brief(max(impacts, key=lambda e: e["pre_impact_kinetic_energy_j"], default=None)),
        "impact_count": len(impacts), "release_on_rundown": brief(release),
        "largest_fold_after_release_deg": math.degrees(float(s["theta_rad"][after].max())) if after.any() else None,
        "closed": summary["closed"], "closing_completed_s": summary["closing_completed_s"], "final_state": summary["final_state"],
        "final_angle_deg": math.degrees(summary["final_angle_rad"]), "residual_angle_deg": math.degrees(summary["residual_angle_rad"]),
        "largest_angle_in_hold_deg": math.degrees(float(s["theta_rad"][(s["t_s"] <= fall) & (s["t_s"] >= fall - 0.25)].max())) if fall else None,
        "event_counts": summary["event_counts"], "shaft_torque_peak_nm": summary["shaft_torque_peak_nm"],
        "shaft_angular_impulse_peak_nms": summary["shaft_angular_impulse_peak_nms"], "pin_force_radial_peak_n": summary["pin_force_radial_peak_n"],
        "pin_couple_peak_nm": summary["pin_couple_peak_nm"], "energy_relative_residual": res["checks"]["energy"]["relative_residual"],
        "energy_residual_j": res["checks"]["energy"]["residual_j"],
    }


def run_case(inp, case, private):
    spring = case["model"].get("spring")
    kw = {**case["model"], "spring": shc.ReturnSpring(*spring) if spring else None}
    try:
        res = shc.run_cycle(model_of(inp, **kw), case["history"], math.radians(case["theta0_deg"]))
    except RuntimeError as exc:                 # an unresolved run stays visible as such
        return {"group": case["group"], "case": case["name"], **case["model"], "unresolved": str(exc)}, None
    np.savez_compressed(private / f"{case['group']}__{case['name']}.npz", **res["series"])
    dump(private / f"{case['group']}__{case['name']}.events.json",
         {"physical_qualification": False, "limits": LIMITS, "declaration": res["declaration"], "history": res["history"],
          "events": res["events"], "summary": res["summary"], "checks": res["checks"]})
    return public_row(case, res), res


# ------------------------------------------------------------------------------------------------ static analysis
def static_section(inp, w):
    blade = blade_of(inp)
    thetas = np.linspace(0.0, blade.theta_max_rad, 30)
    omegas = np.linspace(0.0, 1.1 * w, 34)
    planar = shc.planar_formula_error(blade, thetas)
    horizontal = [[shc.static_torques(model_of(inp, orientation="shaft_horizontal"), 0.0, 0.0, float(t), p)["gravity_nm"] for p in PHASES] for t in thetas]
    vertical = [shc.static_torques(model_of(inp), 0.0, 0.0, float(t))["gravity_nm"] for t in thetas]
    out = {"theta_deg": np.degrees(thetas), "rpm": omegas / shc.RPM,
           "planar_formula": {"what": planar["planar_counterpart"] + "; errors are this hinge axis minus planar",
                              "centrifugal_torque_at_reference_planar_nm": np.array(planar["centrifugal_planar_per_omega2"]) * w * w,
                              "centrifugal_max_error_fraction": planar["centrifugal_max_error_fraction"],
                              "centrifugal_error_at_deployed_fraction": (planar["centrifugal_planar_per_omega2"][0] / planar["centrifugal_exact_per_omega2"][0] - 1.0),
                              "euler_max_error_fraction": planar["euler_max_error_fraction"],
                              "euler_error_at_deployed_fraction": planar["euler_planar_h_kg_m2"][0] / planar["euler_exact_h_kg_m2"][0] - 1.0},
           "centrifugal_torque_at_reference_nm": np.array(planar["centrifugal_exact_per_omega2"]) * w * w,
           "euler_torque_nm_by_ramp_s": {f"{r:g}": {"acceleration_rad_s2": w / r, "spin_up": (-np.array(planar["euler_exact_h_kg_m2"]) * w / r),
                                                    "rundown": (np.array(planar["euler_exact_h_kg_m2"]) * w / r)} for r in RAMPS_S},
           "gravity_torque_nm": {"shaft_vertical": vertical, "shaft_horizontal_min_over_phase": np.min(horizontal, axis=1),
                                 "shaft_horizontal_max_over_phase": np.max(horizontal, axis=1)},
           "capacity_at_reference_nm": {}, "deploy_at_reference": {}, "release": {}, "rest": {}, "maps": {}}
    for level in FRICTION:
        for contact in contact_states(inp):
            name = f"{level}_{contact}"
            m = model_of(inp, level, contact)
            rows = [shc.static_torques(m, w, 0.0, float(t)) for t in thetas]
            out["capacity_at_reference_nm"][name] = [r["friction_static_capacity_nm"] for r in rows]
            margin = [r["opening_margin_nm"] for r in rows]
            out["deploy_at_reference"][name] = {
                "statement": "steady reference speed: opening load above the static capacity at every angle (cannot be held on the way)",
                "opens_on_whole_path": min(margin) > 0, "smallest_opening_margin_nm": min(margin),
                "at_theta_deg": float(np.degrees(thetas[int(np.argmin(margin))])),
                "opening_load_over_capacity_min": min(-r["net_non_friction_nm"] / r["breakaway_capacity_nm"] for r in rows)}
            out["release"][name] = {}
            for orientation in ORIENTATION:
                mo = model_of(inp, level, contact, orientation)
                psis = PHASES if orientation == "shaft_horizontal" else (0.0,)
                out["release"][name][orientation] = {
                    ("steady" if fall is None else f"fall_{fall:g}s"): shc.release_speed(mo, w, 0.0 if fall is None else -w / fall, psis, samples=200)
                    for fall in (None,) + RAMPS_S}
                rest = [min(shc.static_torques(mo, 0.0, 0.0, float(t), p)["closing_margin_nm"] for p in psis) for t in thetas]
                best = [max(shc.static_torques(mo, 0.0, 0.0, float(t), p)["closing_margin_nm"] for p in psis) for t in thetas]
                out["rest"].setdefault(name, {})[orientation] = {
                    "statement": "at rest (hand-held or stopped rotor): closing load minus breakaway capacity, worst and best rotor phase",
                    "closes_at_every_angle_and_phase": min(rest) > 0, "closes_at_some_angle_and_phase": max(best) > 0,
                    "smallest_closing_margin_nm": min(rest), "largest_closing_margin_nm": max(best)}
    for name, level, contact in (("low_centred", "low", "centred"), ("mid_centred", "mid", "centred"), ("high_bore_edges", "high", "bore_edges")):
        for tag, od in (("steady", 0.0), ("rundown_10s", -w / 10.0), ("rundown_0.3s", -w / 0.3)):
            out["maps"][f"{name}__{tag}"] = shc.static_map(model_of(inp, level, contact), omegas, thetas, od)
    return out


def spring_study(inp, w):
    """Preload-torque windows per friction and contact state, both shaft orientations, and one spring to run."""
    out = {"statement": "static window (see spring_window): opens on the whole path at the reference speed and closes on the whole path at "
                        "the low speed, both shaft orientations and every rotor phase; inertia ignored; the runs below are the check",
           "windows": [], "chosen": None}
    common = {}
    for k in (1e-3, 3e-3, 10e-3):
        for low_rpm in (0.0, 300.0, 600.0):
            lo, hi, without = 0.0, math.inf, []
            for level in FRICTION:
                for contact in contact_states(inp):
                    wins = [shc.spring_window(model_of(inp, level, contact, o), w, low_rpm * shc.RPM, k,
                                              PHASES if o == "shaft_horizontal" else (0.0,), samples=61) for o in ORIENTATION]
                    a, b = max(x["preload_torque_min_nm"] for x in wins), min(x["preload_torque_max_nm"] for x in wins)
                    out["windows"].append({"stiffness_nm_per_rad": k, "low_rpm": low_rpm, "level": level, "contact": contact,
                                           "preload_torque_min_nm": a, "preload_torque_max_nm": b, "exists": b > a,
                                           "deployed_torque_min_nm": a + k * inp["theta_max_rad"], "deployed_torque_max_nm": b + k * inp["theta_max_rad"]})
                    if b > a:
                        lo, hi = max(lo, a), min(hi, b)
                    else:
                        without.append(f"{level}_{contact}")
            common[(k, low_rpm)] = (lo, hi, without)
    out["common_windows"] = [{"stiffness_nm_per_rad": k, "low_rpm": r, "over": "the friction and contact states that have a window of their own",
                              "states_without_a_window": without, "exists": len(without) < 9 and b > a,
                              "preload_torque_min_nm": a if len(without) < 9 else None, "preload_torque_max_nm": b if len(without) < 9 else None}
                             for (k, r), (a, b, without) in common.items()]
    lo, hi, without = common[(3e-3, 0.0)]
    if len(without) < 9 and hi > lo:
        preload = min(max(math.sqrt(max(lo, 1e-5) * hi), lo), hi)            # geometric middle of the common window, closing at rest
        out["chosen"] = {"stiffness_nm_per_rad": 3e-3, "preload_torque_nm": preload, "preload_angle_rad": preload / 3e-3,
                         "deployed_torque_nm": preload + 3e-3 * inp["theta_max_rad"],
                         "why": "geometric middle of the common window for 3 mN·m/rad closing at rest: an example to run, not a selected part",
                         "states_without_a_window": without}
    return out


# ------------------------------------------------------------------------------------------------ figures
def figures(key, inp, w, static, rows, results, spring):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import ListedColormap
    note = "prescribed speed, assumed friction, rigid bodies: not a physical qualification"
    th = np.array(static["theta_deg"])

    def save(fig, name):
        fig.text(0.995, 0.005, note, ha="right", va="bottom", fontsize=7, color="0.4")
        fig.savefig(HERE / f"fig_cycle_{key}_{name}.png", dpi=110)
        plt.close(fig)

    # torque contributions against time: the fast-rise, slow-fall case
    name = "friction_matrix__rise0.3_fall10_mid_centred"
    if name in results:
        s = results[name]["series"]
        fig, ax = plt.subplots(4, 2, figsize=(13, 10), sharex="col", gridspec_kw={"width_ratios": (1, 2)})
        for col, (t0, t1) in enumerate(((0.0, 0.8), (0.8, float(s["t_s"][-1])))):
            k = (s["t_s"] >= t0) & (s["t_s"] <= t1)
            t = s["t_s"][k]
            ax[0, col].plot(t, s["omega_rad_s"][k] / shc.RPM, "k")
            ax[1, col].plot(t, np.degrees(s["theta_rad"][k]), "C0")
            for lab, col_key in (("centrifugal", "torque_centrifugal_nm"), ("Euler (shaft acceleration)", "torque_euler_nm"), ("gravity", "torque_gravity_nm"),
                                 ("friction", "torque_friction_nm"), ("stop", "torque_stop_nm")):
                ax[2, col].plot(t, 1e3 * s[col_key][k], label=lab, lw=1.2)
            ax[2, col].set_yscale("symlog", linthresh=1.0)
            ax[3, col].step(t, s["state"][k], "C3", where="post")
            ax[3, col].set_yticks(list(shc.STATE_NAMES), list(shc.STATE_NAMES.values()))
            ax[3, col].set_xlabel("time [s]")
            for a in ax[:, col]:
                a.grid(alpha=0.3)
        ax[0, 0].set_ylabel("shaft speed [rpm]")
        ax[1, 0].set_ylabel("fold angle [deg]\n0 deployed")
        ax[2, 0].set_ylabel("torque on the fold angle [N·mm]\n+ folds, − deploys (symlog)")
        ax[2, 1].legend(fontsize=8, ncol=3)
        fig.suptitle(f"{key}: rise 0.3 s, hold 0.5 s, fall 10 s from {FOLD_DEG:.1f}° folded; friction mid, contact centred, shaft vertical, no spring, no aero")
        fig.tight_layout(rect=(0, 0.02, 1, 0.97))
        save(fig, "torques_time")

    # torque contributions against the fold angle
    fig, ax = plt.subplots(2, 2, figsize=(13, 9))
    ax[0, 0].plot(th, 1e3 * np.array(static["centrifugal_torque_at_reference_nm"]), "C0", label="this hinge axis")
    ax[0, 0].plot(th, 1e3 * np.array(static["planar_formula"]["centrifugal_torque_at_reference_planar_nm"]), "C0--",
                  label="planar sine formula (pin parallel to the shaft)")
    ax[0, 0].set_title(f"centrifugal torque at {w / shc.RPM:.0f} rpm (scales with speed²)")
    for r in RAMPS_S:
        ax[0, 1].plot(th, 1e3 * np.array(static["euler_torque_nm_by_ramp_s"][f"{r:g}"]["rundown"]), label=f"rundown in {r:g} s ({w / r:.0f} rad/s²)")
    ax[0, 1].set_title("Euler torque during a linear rundown (opposite sign on spin-up)")
    g = static["gravity_torque_nm"]
    ax[1, 0].fill_between(th, 1e3 * np.array(g["shaft_horizontal_min_over_phase"]), 1e3 * np.array(g["shaft_horizontal_max_over_phase"]), alpha=0.3,
                          label="shaft horizontal, over the rotor phase")
    ax[1, 0].plot(th, 1e3 * np.array(g["shaft_vertical"]), "C1", label="shaft vertical")
    ax[1, 0].set_title("gravity torque")
    ax[1, 1].plot(th, -1e3 * np.array(static["centrifugal_torque_at_reference_nm"]), "k", lw=2, label="opening (centrifugal) load")
    for i, (name, cap) in enumerate(static["capacity_at_reference_nm"].items()):
        ax[1, 1].plot(th, 1e3 * np.array(cap), color=f"C{i // 3}", ls=("-", "--", ":")[i % 3], label=f"static capacity: {name.replace('_', ' ', 1)}")
    ax[1, 1].set_title(f"static friction capacity at {w / shc.RPM:.0f} rpm (also scales with speed²)")
    for a in ax.flat:
        a.set_xlabel("fold angle [deg], 0 deployed")
        a.set_ylabel("torque [N·mm]  (+ folds)")
        a.grid(alpha=0.3)
        a.legend(fontsize=7)
    fig.suptitle(f"{key}: torque contributions against the fold angle")
    fig.tight_layout(rect=(0, 0.02, 1, 0.97))
    save(fig, "torques_angle")

    # static maps
    codes = {"holds": 0, "opens": 1, "closes": 2, "mixed": 3, "unresolved": 3}
    fig, ax = plt.subplots(3, 3, figsize=(13, 10), sharex=True, sharey=True)
    for i, tag in enumerate(("steady", "rundown_10s", "rundown_0.3s")):
        for j, name in enumerate(("low_centred", "mid_centred", "high_bore_edges")):
            m = static["maps"][f"{name}__{tag}"]
            z = np.array([[codes[v] for v in line] for line in m["verdict"]]).T
            ax[i, j].pcolormesh(np.array(m["omega_rad_s"]) / shc.RPM, th, z, cmap=ListedColormap(["0.75", "C0", "C3", "C1"]), vmin=0, vmax=3, shading="nearest")
            ax[i, j].set_title(f"{name.replace('_', ' ', 1)}; {tag.replace('_', ' ')}", fontsize=9)
    for a in ax[-1]:
        a.set_xlabel("shaft speed [rpm]")
    for a in ax[:, 0]:
        a.set_ylabel("fold angle [deg]")
    fig.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=c) for c in ("0.75", "C0", "C3")], labels=["held by static friction", "load opens (seats at 0°)", "load closes"],
               loc="upper center", ncol=3, bbox_to_anchor=(0.5, 0.955))
    fig.suptitle(f"{key}: what a blade at rest on the hinge does, by speed and fold angle (shaft vertical, no spring, no aero)")
    fig.tight_layout(rect=(0, 0.02, 1, 0.93))
    save(fig, "static_map")

    # state timelines of the six cycles
    fig, ax = plt.subplots(3, 2, figsize=(13, 10))
    for a, (r, f) in zip(ax.flat, CYCLES):
        speed = a.twinx()
        for i, level in enumerate(FRICTION):
            for contact, ls in (("centred", "-"), ("bore_edges", ":")):
                res = results.get(f"friction_matrix__rise{r:g}_fall{f:g}_{level}_{contact}")
                if res:
                    a.plot(res["series"]["t_s"], np.degrees(res["series"]["theta_rad"]), color=f"C{i}", ls=ls, label=f"{level}, {contact.replace('_', ' ')}")
                    if i == 0 and ls == "-":
                        speed.plot(res["series"]["t_s"], res["series"]["omega_rad_s"] / shc.RPM, color="0.6", lw=1)
        a.set_title(f"rise {r:g} s, hold 0.5 s, fall {f:g} s", fontsize=9)
        a.set_xlabel("time [s]")
        a.set_ylabel("fold angle [deg]")
        speed.set_ylabel("rpm (grey)")
        a.grid(alpha=0.3)
    ax[0, 0].legend(fontsize=7)
    fig.suptitle(f"{key}: fold angle through the cycle from {FOLD_DEG:.1f}° folded (shaft vertical, no spring, no aero)")
    fig.tight_layout(rect=(0, 0.02, 1, 0.97))
    save(fig, "states")

    # residual angle over the friction matrix
    matrix = [r for r in rows if r["group"] == "friction_matrix" and "unresolved" not in r]
    cols = [f"{lv}\n{c.replace('_', ' ')}" for lv in FRICTION for c in contact_states(inp)]
    z = np.full((len(CYCLES), len(cols)), np.nan)
    text = [[""] * len(cols) for _ in CYCLES]
    for r in matrix:
        i = [f"rise{a:g}_fall{b:g}" for a, b in CYCLES].index(r["case"].rsplit("_" + r["level"], 1)[0])
        j = list(FRICTION).index(r["level"]) * 3 + list(contact_states(inp)).index(r["contact"])
        z[i, j] = r["residual_angle_deg"]
        text[i][j] = (f"{r['residual_angle_deg']:.0f}°" + ("" if r["deployed_and_seated"] else "\nnot seated\n(max hold %.0f°)" % r["largest_angle_in_hold_deg"])
                      + ("\n(reached the fold end,\nreopened at rest)" if r["residual_angle_deg"] > 80 and (r["largest_fold_after_release_deg"] or 0) > FOLD_DEG - 0.1 else ""))
    fig, a = plt.subplots(figsize=(13, 6))
    im = a.imshow(z, cmap="viridis_r", vmin=0, vmax=FOLD_DEG, aspect="auto")
    a.set_xticks(range(len(cols)), cols, fontsize=8)
    a.set_yticks(range(len(CYCLES)), [f"rise {r:g} s, fall {f:g} s" for r, f in CYCLES])
    for i in range(len(CYCLES)):
        for j in range(len(cols)):
            a.text(j, i, text[i][j], ha="center", va="center", fontsize=7, color="w" if z[i, j] > 40 else "k")
    fig.colorbar(im, label="residual angle from fully folded at the end [deg] (0 = closed)")
    a.set_title(f"{key}: where the unbiased hinge ends after the cycle ({FOLD_DEG:.1f} = still deployed), shaft vertical, no spring, no aero")
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    save(fig, "residual")

    # spring windows
    fig, ax = plt.subplots(1, 3, figsize=(13, 5.5), sharey=True)
    labels = [f"{lv}, {c.replace('_', ' ')}" for lv in FRICTION for c in contact_states(inp)]
    for a, low in zip(ax, (0.0, 300.0, 600.0)):
        for i, k in enumerate((1e-3, 3e-3, 10e-3)):
            for j, (lv, c) in enumerate((lv, c) for lv in FRICTION for c in contact_states(inp)):
                win = next(x for x in spring["windows"] if (x["stiffness_nm_per_rad"], x["low_rpm"], x["level"], x["contact"]) == (k, low, lv, c))
                y = j + 0.25 * (i - 1)
                if win["exists"]:
                    a.plot([1e3 * max(win["preload_torque_min_nm"], 1e-6), 1e3 * win["preload_torque_max_nm"]], [y, y], color=f"C{i}", lw=4,
                           label=f"{1e3 * k:g} N·mm/rad" if j == 0 else None)
                else:
                    a.plot([1e3 * max(win["preload_torque_min_nm"], 1e-6)], [y], "x", color=f"C{i}")
        a.set_xscale("log")
        a.set_title(f"closes at {low:g} rpm", fontsize=9)
        a.set_xlabel("spring torque at the folded stop [N·mm]")
        a.grid(alpha=0.3)
    ax[0].set_yticks(range(len(labels)), labels, fontsize=8)
    ax[0].legend(fontsize=8, title="stiffness")
    fig.suptitle(f"{key}: return-spring preload window (bar: opens at {w / shc.RPM:.0f} rpm and closes at the stated speed; x: no window, needed minimum)")
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    save(fig, "spring_window")


# ------------------------------------------------------------------------------------------------ main
def main(key):
    global FOLD_DEG
    started = time.time()
    inp = load_inputs(key)
    FOLD_DEG = math.degrees(inp["theta_max_rad"])
    blade = blade_of(inp)
    w = inp["reference_rpm"] * shc.RPM
    private = private_root(key) / key / "cycle"
    private.mkdir(parents=True, exist_ok=True)
    rec, at = inp["record"], shc.static_torques(shc.HingeModel(blade), inp["record"]["rpm"] * shc.RPM, 0.0, 0.0)
    comparison = {
        "what": "this model at the record's load point against the design record's own static values (a different code path); the record's "
                "seating moment, pin forces and couple include the reference aerodynamic resultant and a stop force with a lever, this "
                "model's values here are centrifugal only with the stop as a pure couple",
        "outer_mass_g": [1e3 * blade.mass_kg, rec["outer_mass_g"]], "hinge_inertia_g_mm2": [1e9 * shc.hinge_inertia(blade), rec["outer_inertia_about_pin_axis_g_mm2"]],
        "centre_of_mass_distance_mm": float(1e3 * np.linalg.norm(np.array(inp["com_m"]) - 1e-3 * np.array(rec["outer_cg_mm"]))),
        "seating_torque_nmm": [-1e3 * at["centrifugal_nm"], rec["seating_moment_nmm"]],
        "seating_torque_with_reference_aero_nmm": [-1e3 * (at["centrifugal_nm"] + inp["aero"]["hinge_moment_on_theta_nm"]), rec["seating_moment_nmm"]],
        "pin_force_across_pin_n": [at["pin_force_radial_n"], rec["pin_force_inplane_n"]], "pin_force_along_pin_n": [at["pin_force_axial_n"], rec["pin_axial_force_n"]],
        "pin_couple_nmm": [1e3 * at["pin_couple_nm"], rec["pin_couple_nmm"]], "order": "[this model, design record]"}

    static = static_section(inp, w)
    cases, cycles = build_cases(w)
    rows, results = [], {}
    for case in cases:
        row, res = run_case(inp, case, private)
        rows.append(row)
        if res is not None:
            results[f"{case['group']}__{case['name']}"] = res
    closes_unbiased = [r["case"] for r in rows if r["group"] == "friction_matrix" and r.get("closed")]

    spring = spring_study(inp, w)
    if spring["chosen"]:
        chosen = (spring["chosen"]["stiffness_nm_per_rad"], spring["chosen"]["preload_angle_rad"])
        extra = []
        for name in ("rise1_fall1", "rise0.3_fall10", "rise10_fall0.3"):
            hist, fall = cycles[name]
            for level in FRICTION:
                for contact in contact_states(inp):
                    for orientation in ORIENTATION:
                        extra.append({"group": "return_spring", "name": f"{name}_{level}_{contact}_{orientation}", "history": hist, "theta0_deg": FOLD_DEG,
                                      "fall_from_s": fall, "model": {"level": level, "contact": contact, "orientation": orientation, "spring": chosen}})
        for e in (0.3, 0.6):
            extra.append({"group": "return_spring", "name": f"rise1_fall1_mid_centred_shaft_vertical_e{e:g}", "history": cycles["rise1_fall1"][0], "theta0_deg": FOLD_DEG,
                          "fall_from_s": cycles["rise1_fall1"][1], "model": {"spring": chosen, "restitution": e}})
        for case in extra:
            row, res = run_case(inp, case, private)
            rows.append(row)
            if res is not None:
                results[f"{case['group']}__{case['name']}"] = res

    pairs = []
    for name in ("rise1_fall1", "rise0.3_fall10"):
        for orientation in ORIENTATION:
            for label, sp in (("no_spring", None),) + ((("chosen_spring", shc.ReturnSpring(*chosen)),) if spring["chosen"] else ()):
                a = model_of(inp, "low", "centred", orientation, spring=sp)
                b = model_of(inp, "high", "bore_edges", orientation, spring=sp, psi0=math.pi)         # the other blade, half a turn on
                try:
                    pair = shc.run_blade_pair(a, b, cycles[name][0], inp["theta_max_rad"])
                except RuntimeError as exc:
                    pairs.append({"case": name, "orientation": orientation, "spring": label, "unresolved": str(exc)})
                    continue
                for side in ("a", "b"):
                    np.savez_compressed(private / f"pair__{name}_{orientation}_{label}_{side}.npz", **pair[side]["series"])
                pairs.append({"case": name, "orientation": orientation, "spring": label, "blade_a": "friction low, contact centred",
                              "blade_b": "friction high, contact bore edges", **pair["asymmetry"],
                              "max_angle_difference_deg": math.degrees(pair["asymmetry"]["max_angle_difference_rad"]),
                              "final_angle_deg": [math.degrees(pair[s]["summary"]["final_angle_rad"]) for s in ("a", "b")],
                              "closed": [pair[s]["summary"]["closed"] for s in ("a", "b")]})

    refinement = []
    for name in ("friction_matrix__rise1_fall1_mid_centred", "friction_matrix__rise0.3_fall10_high_bore_edges", "return_spring__rise1_fall1_mid_centred_shaft_horizontal"):
        case = next((c for c in cases + (extra if spring["chosen"] else []) if f"{c['group']}__{c['name']}" == name), None)
        if case is None:
            continue
        sp = case["model"].get("spring")
        try:
            check = shc.refinement_check(model_of(inp, **{**case["model"], "spring": shc.ReturnSpring(*sp) if sp else None}), case["history"],
                                         math.radians(case["theta0_deg"]))
            check.pop("result")
        except RuntimeError as exc:
            check = {"unresolved": str(exc)}
        refinement.append({"case": name, **check})

    done = [r for r in rows if "unresolved" not in r]
    matrix_summary = {}
    for group in ("friction_matrix", "return_spring"):
        for r, f in CYCLES:
            sel = [x for x in done if x["group"] == group and x["case"].startswith(f"rise{r:g}_fall{f:g}_") and not x.get("restitution")]
            release = [x["release_on_rundown"]["rpm"] for x in sel if x["release_on_rundown"]]
            if sel:
                matrix_summary[f"{group}__rise{r:g}_fall{f:g}"] = {
                    "runs": len(sel), "deployed_and_seated": sum(x["deployed_and_seated"] for x in sel), "released_on_rundown": len(release),
                    "release_rpm_min": min(release, default=None), "release_rpm_max": max(release, default=None),
                    "closed_at_the_end": sum(x["closed"] for x in sel), "residual_angle_deg_max": max(x["residual_angle_deg"] for x in sel),
                    "impact_energy_peak_j": max((x["peak_impact"]["pre_impact_kinetic_energy_j"] for x in sel if x["peak_impact"]), default=None),
                    "impact_speed_peak_rad_s": max((abs(x["peak_impact"]["pre_impact_speed_rad_s"]) for x in sel if x["peak_impact"]), default=None),
                    "shaft_torque_peak_nm": max(x["shaft_torque_peak_nm"] for x in sel)}
    public = {
        "schema": "fold_dynamics_cycle/1", "key": key, "physical_qualification": False, "model_id": shc.MODEL_ID, "limits": LIMITS,
        "statement": "simulation cases on prescribed speed histories with assumed friction ranges; conditional results, not operating instructions",
        "sources_sha256": inp["sources"],
        "blade": {"mass_kg": blade.mass_kg, "hinge_inertia_kg_m2": shc.hinge_inertia(blade), "theta_max_deg": math.degrees(blade.theta_max_rad), "fold_end_basis": inp["fold_end_basis"],
                  "density_g_cm3": DENSITY_G_CM3, "fold_sign": blade.fold_sign,
                  "fold_sense": "theta > 0 folded; the fold rotation has a positive component along the shaft speed vector of the reference "
                                "rotation" if blade._a[2] > 0 else "theta > 0 folded; the fold rotation opposes the shaft speed vector of the reference rotation",
                  "not_published": "hinge point, hinge axis, centre of mass and inertia tensor (private, in dynamics_inputs.json)"},
        "comparison_with_design_record": comparison,
        "reference_speed": {"rpm": inp["reference_rpm"], "omega_rad_s": w},
        "aero_input": {"label": inp["aero"]["label"], "hinge_moment_on_theta_nm": inp["aero"]["hinge_moment_on_theta_nm"],
                       "speed_scaling": "× (Omega/Omega_ref)²: constant advance ratio assumption", "folded_bounds_run": ["zero", "cosine_fade", "held"],
                       "without_data": ["still air", "windmilling", "any folded angle (bounded, not known)"]},
        "friction_assumed": {"levels_mu_static_mu_kinetic": FRICTION, "note": "assumed ranges for PLA on steel / PLA, not measurements of this hinge",
                             "contact_states": contact_states(inp)},
        "ramps": {f"{r:g} s": {"kind": "rapid" if r <= 1.0 else "gradual", "acceleration_rad_s2": w / r, "acceleration_rpm_per_s": inp["reference_rpm"] / r} for r in RAMPS_S},
        "histories": {f"{c['group']}__{c['name']}": c["history"].definition() for c in cases if c["group"] != "friction_matrix"}
                     | {name: hist.definition() for name, (hist, _) in cycles.items()},
        "matrix_summary": matrix_summary, "static": static, "runs": rows, "unbiased_hinge_closes_in": closes_unbiased, "spring": spring, "blade_pairs": pairs,
        "checks": {"energy_relative_residual_max": max((r["energy_relative_residual"] for r in done), default=None),
                   "energy_residual_abs_max_j": max((abs(r["energy_residual_j"]) for r in done), default=None),
                   "runs_resolved": len(done), "runs_unresolved": len(rows) - len(done), "refinement": refinement,
                   "refinement_limits": shc.REFINEMENT_LIMITS},
        "seconds": None,
    }
    figures(key, inp, w, static, rows, results, spring)
    public["seconds"] = round(time.time() - started, 1)
    dump(HERE / f"cycle_{key}.json", public)
    print(json.dumps({"key": key, "runs": len(rows), "unresolved": len(rows) - len(done), "closes_unbiased": len(closes_unbiased),
                      "energy_max": public["checks"]["energy_relative_residual_max"], "seconds": public["seconds"]}))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "A1")
