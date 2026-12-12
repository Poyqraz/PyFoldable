"""R13B load update (owner-private output): the joint's and the root's rows with one consistent set of body loads.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/loads13.py

Load set per speed (3000 / 4500 / 6000 rpm, exploratory: no motor, no operating point, no speed approval):
* centrifugal (the R13.3 record's rows, reproduced first: the gates below);
* aerodynamic, still air, hover (``inputs.aero_load``: blade-element momentum with the low / nominal / high section bounds,
  scaled with the speed squared): on the outer blade about the pin point for the joint, on the whole blade from 0.2 R to the
  tip about the root points for the root;
* angular acceleration of the shaft: the fastest declared ramp of the fold-cycle matrix (useful speed reached or lost in 0.3 s),
  both senses, as d'Alembert loads of every body (its mass at its centre of mass and its inertia tensor);
* the pivot hardware with the screw's catalogue mass (0.53 g against 0.699 g drawn): the difference taken off the screw's
  shank, where the drawing has the thread at its major diameter (the head as drawn), a variant beside the CAD masses.

Rows: the joint's (``clevis.loads`` / ``clevis.strength``, the cheek rows with the hardware's own force as ``hub2`` adds it) and
the root's (``hub2.hand_rows``' formulas with section constants backed out of the record and checked against it). Six signed
components at each point. Gates: the centrifugal-only joint load and rows equal the record's; the record's hand rows recompute
from the backed-out constants; ``clevis.loads``' equilibrium residuals with the added loads; the root force of the bodies
equals the record's. PLA's exploratory allowables only (the record's): no ASA allowable exists, so ASA has no row.
Print orientation (``outputs/review/r13d/plate_axes.py``, both projects): the blades stand on their edge, the span and
the blade normal in the layers, the chord across them: the shank's normal stresses (tension, flap and lead-lag bending) act
in the layers, so its in-layer row governs and the across-layer row is not this print's.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import inputs  # noqa: E402  (registers R13B; aero_load and its bounds)
from bodies13 import dalembert, mesh_props, read_stl, six  # noqa: E402

REPO = HERE.parents[3]
sys.path.insert(0, str(REPO / "reports/prototype_13in_20261118/r13_closure_20261210/tools"))
import hub2  # noqa: E402
from pyfoldable.prototype import clevis  # noqa: E402

PRIV = REPO / "outputs/private/r13_autofold_20261211"
SRC = REPO / "outputs/private/r13_closure_20261210/R13B"
SPEEDS = (3000.0, 4500.0, 6000.0)
RAMP_S = 0.3                           # the matrix's fastest declared ramp (a scenario value, not a motor's capability)
ALPHA = None                           # --alpha A: this angular acceleration [rad/s²] at every speed instead of the ramp (a stop law's peak)
TAG = ""                               # --tag T: written to loads13_T.json
RPM = math.pi / 30.0
SCREW_CAD_G, SCREW_CAT_G = 0.6987469225388413, 0.53


def main():
    c = inputs.r13.context(inputs.KEY)
    d, spec = c["d"], c["spec"]
    alt = json.loads((SRC / "alternative_full.json").read_text(encoding="utf-8"))
    hub = json.loads((SRC / "hub/hub_private.json").read_text(encoding="utf-8"))
    dyn = json.loads((PRIV / "dynamics_inputs.json").read_text(encoding="utf-8"))
    L, H = hub["loads"], hub["hand"]
    gates, out = {}, {"schema": "pyfoldable.r13_autofold.loads/1", "physical_qualification": False, "speeds_rpm": SPEEDS, "ramp_s": RAMP_S}

    # bodies (rotor frame, mm, g): inner blade from its print mesh at the record's mass, outer blade from the dynamics inputs,
    # pivot steel as a point mass (its own inertia is under 0.1 % of the blades')
    inner_tris = read_stl(SRC / "print/ic_kanat_kok.stl")
    vol_i, cg_i, I_i = mesh_props(inner_tris, L["masses_g"]["inner_blade_with_root"])
    gates["inner_cg_mesh_vs_record_mm"] = float(np.linalg.norm(cg_i - np.array(L["cg_mm"]["inner_blade_with_root"])))
    m_o, cg_o, I_o = dyn["mass_kg"] * 1e3, np.array(dyn["com_m"]) * 1e3, np.array(dyn["inertia_com_kg_m2"]) * 1e9
    m_p, cg_p = L["masses_g"]["pivot_steel"], np.array(L["cg_mm"]["pivot_steel"])
    pl = alt["placement"]
    P, n = np.array(pl["pin_point_P"]), np.array(pl["n_pin_axis"])
    # catalogue screw: 0.169 g less on the shank's centroid. Turned-over stack (head at +n): the under-head face lies a washer
    # beyond the knuckle's half thickness, and the shank runs the screw's length from there toward -n
    from pyfoldable.prototype import clevis_kit
    hw = clevis_kit.PIVOT_HARDWARE["S3C"]
    dm = SCREW_CAT_G - SCREW_CAD_G
    shank = P + n * (0.5 * pl["knuckle_thickness_mm"] + hw["washer"]["thickness_mm"] - 0.5 * hw["screw"]["length_mm"])
    m_p_cat = m_p + dm
    cg_p_cat = (m_p * cg_p + dm * shank) / m_p_cat
    out["bodies"] = {"inner": {"mass_g": L["masses_g"]["inner_blade_with_root"], "cg_mm": cg_i.tolist(), "inertia_g_mm2": I_i.tolist(), "mesh_volume_mm3": vol_i},
                     "outer": {"mass_g": m_o, "cg_mm": cg_o.tolist(), "inertia_g_mm2": I_o.tolist()},
                     "pivot_cad": {"mass_g": m_p, "cg_mm": cg_p.tolist()}, "pivot_catalogue_screw": {"mass_g": m_p_cat, "cg_mm": cg_p_cat.tolist(),
                     "rule": "the screw's 0.169 g excess taken off its shank centroid (thread drawn at the major diameter); head as drawn"}}

    # inertia gate: the centrifugal moment about the collar shoulder from these three bodies' mass properties (inner blade from
    # its mesh, outer blade from the dynamics inputs, the steel as a point mass) against the record's, which used the solids
    def cf_moment(rpm, Q):
        M = np.zeros(3)
        for m, cg, I in ((L["masses_g"]["inner_blade_with_root"], cg_i, I_i), (m_o, cg_o, I_o), (m_p, cg_p, np.zeros((3, 3)))):
            S = m * 1e-3 * np.asarray(cg)                                  # kg·mm
            J = (0.5 * np.trace(I) * np.eye(3) - I + m * np.outer(cg, cg)) * 1e-3     # second moments about the origin, kg·mm²
            M += clevis.centrifugal_moment(S[:2], float(J[2, 0]), float(J[2, 1]), Q, np.array([0.0, 0.0, 1.0]), rpm)["moment_nmm"]
        return M
    xq, zq = hub["axis_xz_mm"]
    rec = L["rows"]["3000"]["collar_shoulder"]
    Mq = cf_moment(3000.0, np.array([xq, rec["point_y_mm"], zq]))
    gates["root_cf_moment_from_mass_properties_vs_record_nmm"] = {
        "flap": float(Mq[0] - rec["flap_moment_nmm"]), "torsion": float(Mq[1] - rec["torsion_about_shank_nmm"]),
        "lead_lag": float(Mq[2] - rec["lead_lag_moment_nmm"])}

    # ---------------------------------------------------------------- joint: the outer blade's free body about the pin point
    joint = clevis.build(d, spec)
    sf_joint = d.operating.safety_factor

    def strength(load):                       # clevis.strength's rows with the record's utilisation (safety factor x stress / allowable)
        return [{**r, "utilisation_with_safety_factor": sf_joint * r["stress_mpa"] / r["allowable_mpa"]} for r in clevis.strength(joint, load)]
    jrows = {}
    for rpm in SPEEDS:
        rec = next(e for e in alt["loads"].values() if abs(e["rpm"] - rpm) < 1e-6)
        base = clevis.loads(joint, rpm)
        gates[f"joint_cf_{rpm:.0f}"] = {k: abs(base[k] - rec[k]) for k in ("pin_force_inplane_n", "pin_couple_nmm", "seating_moment_nmm", "stop_force_n")}
        s0 = {r["key"]: r for r in strength(base)}
        gates[f"joint_rows_cf_{rpm:.0f}"] = max(abs(s0[h["key"]]["utilisation_with_safety_factor"] - h["utilisation_with_safety_factor"]) for h in rec["hand_rows"])
        alpha = ALPHA if ALPHA is not None else rpm * RPM / RAMP_S
        cases = {}
        for bound, k in inputs.AERO_BOUNDS.items():
            a = inputs.aero_load(d, P, spec.hinge_radius_mm, d.planform.tip_radius_mm, k, rpm=rpm)
            Fa, Ma = np.array(a["force_n"]), np.array(a["moment_about_hinge_nm"]) * 1e3
            for sense in (+1.0, -1.0):
                Fe, Me = dalembert(m_o, cg_o, I_o, sense * alpha, P)
                for with_spring in (False,):          # the selected design has no return element (R13.4-S withdrawn)
                    Ms = np.zeros(3)
                    ext_f, ext_m = (Fa + Fe).tolist(), (Ma + Me + Ms).tolist()
                    ld = clevis.loads(joint, rpm, aero_force_n=ext_f, aero_moment_nmm=ext_m)
                    srows = strength(ld)
                    rows = {r["key"]: r["utilisation_with_safety_factor"] for r in srows}
                    name = f"aero_{bound}_{'spinup' if sense > 0 else 'braking'}_{'spring' if with_spring else 'nospring'}"
                    cases[name] = {"external_force_n": ext_f, "external_moment_nmm": ext_m,
                                   "stress_rows": [{"key": r["key"], "stress_mpa": r["stress_mpa"], "allowable_mpa": r["allowable_mpa"],
                                                    "utilisation_with_safety_factor": r["utilisation_with_safety_factor"]} for r in srows],
                                   "pin_force_inplane_n": ld["pin_force_inplane_n"], "pin_axial_force_n": ld["pin_axial_force_n"],
                                   "pin_couple_nmm": ld["pin_couple_nmm"], "seating_moment_nmm": ld["seating_moment_nmm"], "seated": ld["seated"],
                                   "stop_force_n": ld["stop_force_n"], "pin_six": six(ld["pin_force_n"], ld["pin_moment_nmm"]),
                                   "equilibrium_residual_force_n": ld["equilibrium_residual_force_n"],
                                   "equilibrium_residual_moment_nmm": ld["equilibrium_residual_moment_nmm"], "rows": rows,
                                   "aero_force_n": Fa.tolist(), "aero_moment_nmm": Ma.tolist(), "inertial_force_n": Fe.tolist(), "inertial_moment_nmm": Me.tolist()}
        # the cheek rows with the hardware's own force (hub2), CAD and catalogue screw, at the case with the largest pin force
        worst = max(cases.values(), key=lambda v: v["pin_force_inplane_n"])
        cheek = {}
        for label, (mg, cg) in {"cad": (m_p, cg_p), "catalogue_screw": (m_p_cat, cg_p_cat)}.items():
            # hub2's rule (the hardware's own force on the two cheek holes) on the worst case's own stress rows
            Lx = {"masses_g": {"pivot_steel": mg}, "cg_mm": {"pivot_steel": cg.tolist()}, "pivot_axial_cg_mm": float((cg - P) @ n)}
            altx = {"spec": alt["spec"], "safety_factor": alt["safety_factor"],
                    "loads": {"x": {"rpm": rpm, "pin_force_inplane_n": worst["pin_force_inplane_n"], "hand_rows": worst["stress_rows"]}}}
            cheek[label] = hub2.joint_rows_with_pivot(altx, Lx)[f"{rpm:.0f}"]
        for v in cases.values():
            v.pop("stress_rows")
        jrows[f"{rpm:.0f}"] = {"centrifugal_only": {"rows": {k: v["utilisation_with_safety_factor"] for k, v in s0.items()},
                                                    "pin_force_inplane_n": base["pin_force_inplane_n"], "pin_couple_nmm": base["pin_couple_nmm"],
                                                    "seating_moment_nmm": base["seating_moment_nmm"]},
                               "cases": cases, "cheeks_with_hardware_at_the_worst_aero_case": cheek, "alpha_rad_s2": alpha}
        print(rpm, "joint", {k: round(v, 3) for k, v in cases["aero_high_braking_nospring"]["rows"].items()}, flush=True)
    out["joint"] = jrows

    # ---------------------------------------------------------------- root: the whole blade about the collar shoulder and grip end
    xc, zc = hub["axis_xz_mm"]
    points = {"collar_shoulder": np.array([xc, L["rows"]["3000"]["collar_shoulder"]["point_y_mm"], zc]),
              "grip_end": np.array([xc, L["rows"]["3000"]["grip_end"]["point_y_mm"], zc])}
    # section constants of hub2.hand_rows backed out of the record, then the record's rows recomputed from them (gate)
    r3, h3 = L["rows"]["3000"], H["rows"]["3000"]
    a_sh = r3["collar_shoulder"]["pull_out_n"] / h3["collar_shoulder_bearing_mpa"]
    A = r3["grip_end"]["pull_out_n"] / h3["shank_tension_only_mpa"]
    ds = math.sqrt(4.0 * A / math.pi)
    W, Wt, Lg = math.pi * ds ** 3 / 32.0, math.pi * ds ** 3 / 16.0, H["grip_length_mm"]
    pla, sf = H["pla"], H["safety_factor"]

    def hand(sh, gr):
        N, Mb, T, V = gr[1], math.hypot(gr[3], gr[5]), gr[4], math.hypot(gr[0], gr[2])
        sig, tau = N / A + Mb / W, abs(T) / Wt + 4.0 * V / (3.0 * A)
        eq = math.sqrt(sig * sig + 3 * tau * tau)
        return {"collar_shoulder_bearing_utilisation": sf * sh[1] / a_sh / pla["bearing_mpa"],
                "shank_tension_only_utilisation_xy": sf * N / A / pla["tensile_xy_mpa"],
                "shank_combined_utilisation_xy": sf * eq / pla["tensile_xy_mpa"],
                "shank_combined_utilisation_across_layers": sf * eq / pla["tensile_z_mpa"],
                "bore_bearing_peak_utilisation": sf * max(6.0 * abs(gr[3]) / (ds * Lg * Lg), 6.0 * abs(gr[5]) / (ds * Lg * Lg)) / pla["bearing_mpa"],
                "preload_per_bolt_to_keep_the_halves_bearing_under_flap_n": 3.0 * abs(gr[3]) / Lg,
                "preload_per_bolt_for_friction_alone_to_hold_the_torsion_n": abs(sh[4]) / H["friction_torque_per_newton_preload_per_bolt_nmm"]}

    def vec(row):
        return np.array([row["in_plane_shear_n"], row["pull_out_n"], row["flap_shear_n"], row["flap_moment_nmm"], row["torsion_about_shank_nmm"], row["lead_lag_moment_nmm"]])
    gates["root_hand_rows_reproduced"] = max(abs(hand(vec(L["rows"][r]["collar_shoulder"]), vec(L["rows"][r]["grip_end"]))[k] - H["rows"][r][k])
                                             for r in L["rows"] for k in ("collar_shoulder_bearing_utilisation", "shank_combined_utilisation_xy",
                                                                          "bore_bearing_peak_utilisation", "preload_per_bolt_to_keep_the_halves_bearing_under_flap_n"))
    # the record's root force from the bodies' masses and centres (collar shoulder: whole bodies)
    w3 = (3000 * RPM) ** 2
    F_bodies = sum(m * w3 * 1e-6 * np.array([cg[0], cg[1], 0.0]) for m, cg in ((L["masses_g"]["inner_blade_with_root"], L["cg_mm"]["inner_blade_with_root"]),
                                                                              (m_o, cg_o), (m_p, cg_p)))
    gates["root_force_bodies_vs_record_n"] = float(abs(F_bodies[1] - r3["collar_shoulder"]["pull_out_n"]) + abs(F_bodies[0] - r3["collar_shoulder"]["in_plane_shear_n"]))
    root = {}
    floors = H["per_newton_of_preload_per_bolt"]
    floor_capacity_n = {"washer_on_counterbore_floor": pla["bearing_mpa"] / sf / floors["washer_on_counterbore_floor_mpa"],
                        "nut_on_trap_ceiling": pla["bearing_mpa"] / sf / floors["nut_on_trap_ceiling_mpa"],
                        "upper_floor_punch_shear": pla["shear_mpa"] / sf / floors["upper_floor_punch_shear_mpa"],
                        "lower_floor_punch_shear": pla["shear_mpa"] / sf / floors["lower_floor_punch_shear_mpa"]}
    for rpm in SPEEDS:
        r = L["rows"][f"{rpm:.0f}"]
        alpha = ALPHA if ALPHA is not None else rpm * RPM / RAMP_S
        w2 = (rpm * RPM) ** 2
        res = {}
        for bound, k in inputs.AERO_BOUNDS.items():
            for sense in (+1.0, -1.0):
                for hw_label in ("cad", "catalogue_screw"):
                    per_point = {}
                    for pname, Q in points.items():
                        a = inputs.aero_load(d, Q, 0.2 * d.planform.tip_radius_mm, d.planform.tip_radius_mm, k, rpm=rpm)
                        Fa, Ma = np.array(a["force_n"]), np.array(a["moment_about_hinge_nm"]) * 1e3
                        F, M = np.zeros(3), np.zeros(3)
                        for m, cg, I in ((L["masses_g"]["inner_blade_with_root"], cg_i, I_i), (m_o, cg_o, I_o), (m_p, cg_p, np.zeros((3, 3)))):
                            fe, me = dalembert(m, cg, I, sense * alpha, Q)
                            F, M = F + fe, M + me
                        if hw_label == "catalogue_screw":      # the screw's missing mass: its centrifugal and inertial share taken off
                            fc = dm * 1e-3 * w2 * 1e-3 * np.array([shank[0], shank[1], 0.0])
                            fe, me = dalembert(dm, shank, np.zeros((3, 3)), sense * alpha, Q)
                            F, M = F + fc + fe, M + np.cross(shank - Q, fc) + me
                        cf = vec(r[pname])
                        tot = cf + np.concatenate([Fa + F, Ma + M])
                        per_point[pname] = {"centrifugal": dict(zip(six(cf[:3], cf[3:]).keys(), cf.tolist())), "aero": six(Fa, Ma),
                                            "inertial": six(F, M), "total": six(tot[:3], tot[3:]), "total_vec": tot}
                    hr = hand(per_point["collar_shoulder"]["total_vec"], per_point["grip_end"]["total_vec"])
                    for p in per_point.values():
                        p.pop("total_vec")
                    res[f"aero_{bound}_{'spinup' if sense > 0 else 'braking'}_{hw_label}"] = {"points": per_point, "rows": hr}
        base = hand(vec(r["collar_shoulder"]), vec(r["grip_end"]))
        root[f"{rpm:.0f}"] = {"centrifugal_only_rows": base, "cases": res, "alpha_rad_s2": alpha}
        worst = max(v["rows"]["shank_combined_utilisation_xy"] for v in res.values())
        print(rpm, "root: shank in layers centrifugal", round(base["shank_combined_utilisation_xy"], 3), "all loads worst", round(worst, 3),
              "| preload needed", round(max(v["rows"]["preload_per_bolt_to_keep_the_halves_bearing_under_flap_n"] for v in res.values()), 1), flush=True)
    out["root"] = root
    out["floor_capacity_per_bolt_n"] = floor_capacity_n
    out["floor_capacity_rule"] = "the record's per-newton floor stresses against PLA's exploratory bearing or shear allowable over the safety factor"
    # where each governing row reaches 1: a first-order estimate from the last speed below 1, as if the whole row grew with the
    # speed squared (the ramp's inertial share grows only linearly, so the estimate errs low, toward the safe side); None: no
    # row reaches 1 up to the highest speed computed
    def worst_at(rpm, key):
        rows = [v["rows"][key] for v in root[f"{rpm:.0f}"]["cases"].values()]
        return max(rows)
    out["crossings"] = {}
    for key in ("shank_combined_utilisation_xy", "collar_shoulder_bearing_utilisation", "bore_bearing_peak_utilisation"):
        us = [worst_at(r_, key) for r_ in SPEEDS]
        cross = None
        for (r0, u0), (r1, u1) in zip(zip(SPEEDS, us), zip(SPEEDS[1:], us[1:])):
            if u0 < 1.0 <= u1:
                cross = r0 * math.sqrt(1.0 / u0) if u0 > 0 else None    # loads ~ speed², a row ~ load: first-order estimate below r1
                cross = min(max(cross, r0), r1)
        out["crossings"][key] = {"worst_by_speed": dict(zip([f"{s:.0f}" for s in SPEEDS], us)), "reaches_1_near_rpm": cross if us[0] < 1.0 else "below 3000"}
    need = {f"{s:.0f}": max(v["rows"]["preload_per_bolt_to_keep_the_halves_bearing_under_flap_n"] for v in root[f"{s:.0f}"]["cases"].values()) for s in SPEEDS}
    out["clamp"] = {"preload_needed_per_bolt_n": need, "floor_limit_per_bolt_n": min(floor_capacity_n.values()),
                    "conflict_from_rpm": next((s for s in SPEEDS if need[f"{s:.0f}"] > min(floor_capacity_n.values())), None)}
    out["gates"] = gates
    out["alpha_override_rad_s2"] = ALPHA
    (PRIV / (f"loads13_{TAG}.json" if TAG else "loads13.json")).write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
    print("gates", json.dumps(gates, default=float)[:1500])
    print("crossings", json.dumps(out["crossings"], default=float))
    print("clamp", json.dumps(out["clamp"], default=float))


if __name__ == "__main__":
    if "--alpha" in sys.argv:
        ALPHA = float(sys.argv[sys.argv.index("--alpha") + 1])
        TAG = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else f"alpha{ALPHA:g}"
    main()
