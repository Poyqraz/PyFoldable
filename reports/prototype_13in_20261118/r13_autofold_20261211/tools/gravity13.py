"""Gravity and potential energy of the spring-free R13B outer blades at rest (owner-private output).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/gravity13.py

For hinge point P, axis a = fold_sign·n, outer centre of mass c(theta) = P + R_a(theta)(c0 − P), mass m and gravity g (in the
rotor frame at rest):

    tau_g(theta) = a · ((c(theta) − P) × m g)        (positive folds)
    U(theta)     = −m g · c(theta),                  and tau_g = −dU/dtheta (checked numerically)

Installation: the shaft inclined by beta from "thrust up" (beta = 0: CAD +z upward, gravity −z) through horizontal (90) to
"thrust down" (180), the rotor at rest at azimuth psi (1 deg steps over a turn); blade 2 is blade 1 turned half a turn
about the shaft, so it sees the rotor-frame gravity of azimuth psi + 180 deg. At rest the only loads on a blade are gravity
and the joint: the breakaway capacity there is the friction model's at zero speed (``skew_hinge_cycle.static_torques``),
per friction level and contact state. Endpoint classes at the folded stop: gravity-favoured (tau_g > 0, pressed into the
stop), friction-held (tau_g <= 0 and |tau_g| below the capacity), unstable (gravity opens it). A blade nudged 5 or 10 deg
off the folded stop returns under gravity only if tau_g there exceeds the capacity toward folding. Cross-checks: the
module's own gravity torque, the R13.3 package records (frame, fold sign, mass), ``clevis.outer_at`` on the printed outer
solid, and the delivered assembly's rotor centre of mass open and folded.
"""
import hashlib
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model13 as m13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402

G = shc.G0
THETAS = np.radians(np.arange(0.0, 95.0 + 1e-9, 1.0))
BETAS = tuple(range(0, 181, 15))
PSIS = tuple(range(0, 360, 1))
NUDGES_DEG = (5.0, 10.0)
SW = m13.REPO / "outputs/private/r13_closure_20261210/R13B/solidworks/SW_R13B.json"
PACKAGE = m13.REPO / "outputs/private/r13_closure_20261210/package_R13.3/R13B_paket_R13.3.zip"
OUTER_STEP = m13.REPO / "outputs/private/r13_closure_20261210/R13B/print/dis_kanat.step"
PIVOT_ITEMS = ("pivot_sleeve", "pivot_washer_head", "pivot_washer_nut", "pivot_screw", "pivot_nut")


def rot(a, th):
    a = np.asarray(a, dtype=float)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def gravity_rotor(beta_deg, psi_deg):
    """Gravity [m/s²] in the rotor frame at rest: the shaft frame's gravity (tilted by beta about its y axis) seen from the
    rotor turned by psi about z."""
    b, p = math.radians(beta_deg), math.radians(psi_deg)
    gs = G * np.array([-math.sin(b), 0.0, -math.cos(b)])
    c, s = math.cos(p), math.sin(p)
    return np.array([c * gs[0] + s * gs[1], -s * gs[0] + c * gs[1], gs[2]])


def curves(m, c0, P, a, g, thetas=THETAS):
    """tau_g [N·mm] and U [N·mm] over ``thetas`` for one blade (SI inputs)."""
    a = np.asarray(a, dtype=float)
    r0 = np.asarray(c0, dtype=float) - np.asarray(P, dtype=float)
    th = np.asarray(thetas, dtype=float)[:, None]
    r = r0 * np.cos(th) + np.cross(a, r0) * np.sin(th) + a * (a @ r0) * (1.0 - np.cos(th))        # Rodrigues, every angle
    tau = np.cross(r, m * np.asarray(g, dtype=float)) @ a * 1e3
    U = -(m * (np.asarray(P, dtype=float) + r)) @ np.asarray(g, dtype=float) * 1e3
    return tau, U


def sha(b):
    return hashlib.sha256(b).hexdigest()


def identity(inp):
    """The dynamics inputs against the R13.3 package records the owner's precheck names, and the delivered assembly."""
    out = {}
    if PACKAGE.exists():
        z = zipfile.ZipFile(PACKAGE)
        names = {k: f"R13B_paket_R13.3/{k}" for k in ("hardware_step/pivot_stack.json", "hub/hub_private.json", "joint/alternative_full.json")}
        raw = {k: z.read(v) for k, v in names.items()}
        stack, hub, joint = (json.loads(raw[k]) for k in names)
        out["package_sha256"] = sha(PACKAGE.read_bytes())
        out["records_sha256"] = {k: sha(v) for k, v in raw.items()}
        out["frame_P_difference_mm"] = float(np.linalg.norm(np.array(stack["frame"]["P_mm"]) - np.array(inp["hinge_point_m"]) * 1e3))
        out["frame_n_difference"] = float(np.linalg.norm(np.array(stack["frame"]["n"]) - np.array(inp["hinge_axis"])))
        out["fold_sign_record"] = int(joint["placement"]["fold_sign"])
        out["fold_sign_inputs"] = int(inp["fold_sign"])
        out["outer_mass_record_g"] = hub["mass"]["parts_g"]["dis_kanat"]
        out["outer_mass_inputs_g"] = inp["mass_kg"] * 1e3
        out["pivot_parts_g"] = hub["mass"]["pivot_parts_g"]
        out["clamp_path"] = stack["stack"]["clamp_path"]
        out["cheek_axial_play_mm"] = stack["stack"]["cheek_axial_play_mm"]
    if SW.exists():
        sw = json.loads(SW.read_text(encoding="utf-8"))
        parts = sw["parts"]
        out["outer_cg_vs_assembly_mm"] = float(np.linalg.norm(np.array(parts["dis_kanat"]["mass_properties_max"]["centre_of_mass_mm"])
                                                              - np.array(inp["com_m"]) * 1e3))
        P, n = np.array(inp["hinge_point_m"]) * 1e3, np.array(inp["hinge_axis"])
        off = {}
        for k in PIVOT_ITEMS:
            d = np.array(parts[k]["mass_properties_max"]["centre_of_mass_mm"]) - P
            off[k] = float(np.linalg.norm(d - (d @ n) * n))
        out["pivot_item_cg_distance_from_hinge_axis_mm"] = off
        out["moving_bodies"] = ("the outer blade alone: the pivot stack (screw, sleeve, two washers, nut) clamps metal on metal to itself "
                                "and to neither printed part; each item's centre of mass lies on the hinge axis (distances above), so it adds "
                                "no gravity moment about the axis whichever part it turns with; its inertia about the axis (about 0.2 % of the "
                                "outer blade's) is neglected. The hub screws, washers and nuts belong to the hub and do not move.")
    return out


def outer_at_check(inp):
    """Rotate the printed outer solid with ``clevis.outer_at`` (the joint's positive fold) and compare its centre of mass
    with the formula used here: a positive dynamics fold about fold_sign·n must be the same pose."""
    if not OUTER_STEP.exists():
        return {"status": "skipped: the printed outer solid is not present"}
    import build123d as b3d
    from pyfoldable.prototype import clevis
    shape = b3d.import_step(str(OUTER_STEP)).solids()[0]
    P, n = np.array(inp["hinge_point_m"]) * 1e3, np.array(inp["hinge_axis"])
    joint = {"outer": shape, "meta": {"axis": b3d.Axis(tuple(P), tuple(n))}}
    c0 = np.array(tuple(shape.center(b3d.CenterOf.MASS)))
    out = {"step_sha256": sha(OUTER_STEP.read_bytes()), "uniform_density_cg_mm": c0.tolist()}
    for deg in (30.0, 95.0):
        moved = np.array(tuple(clevis.outer_at(joint, inp["fold_sign"] * deg).center(b3d.CenterOf.MASS)))
        formula = P + rot(inp["fold_sign"] * n, math.radians(deg)) @ (c0 - P)
        out[f"fold_{deg:g}_difference_mm"] = float(np.linalg.norm(moved - formula))
        out[f"fold_{deg:g}_cg_rise_mm"] = float(moved[2] - c0[2])
    return out


def main():
    inp = m13.load_inputs()
    m, c0, P = inp["mass_kg"], np.array(inp["com_m"]), np.array(inp["hinge_point_m"])
    n = np.array(inp["hinge_axis"])
    a = inp["fold_sign"] * n
    out = {"schema": "pyfoldable.r13_autofold.gravity/2", "physical_qualification": False, "mass_kg": m,
           "hinge_axis_to_rotor_axis_deg": math.degrees(math.acos(abs(n[2]))), "sign": "positive tau_g folds; theta 0 open, 95 deg folded",
           "identity": identity(inp), "outer_at": outer_at_check(inp)}
    # 1. the owner's independent precheck: CAD +z up (gravity −z)
    tau, U = curves(m, c0, P, a, np.array([0.0, 0.0, -G]))
    dU = -np.gradient(U, THETAS)
    rise = (U[-1] - U[0]) / (m * G * 1e3) * 1e3                    # mm: U = m g z
    out["precheck"] = {"cg_rise_0_to_95_mm": rise, "tau_g_0_nmm": tau[0], "tau_g_95_nmm": tau[-1],
                       "tau_equals_minus_dU_dtheta_max_error_nmm": float(np.max(np.abs(dU - tau)[1:-1]))}
    pre = m13.PRIV / "owner_precheck.json"                   # the owner's numbers stay with the private outputs
    if pre.exists():
        out["precheck"]["owner_precheck"] = json.loads(pre.read_text(encoding="utf-8"))
    model = m13.model_of(inp, "low", "centred", "vertical_down", aero=None)       # thrust up = gravity −z
    module = [shc.static_torques(model, 0.0, 0.0, float(th), 0.0)["gravity_nm"] * 1e3 for th in THETAS]
    out["precheck"]["module_vs_formula_max_difference_nmm"] = float(np.max(np.abs(np.array(module) - tau)))
    if SW.exists():
        sw = json.loads(SW.read_text(encoding="utf-8"))
        z_open = sw["mass"]["after_reopen"]["Acik"]["centre_of_mass_mm"][2]
        z_fold = sw["mass"]["after_reopen"]["Katli_95"]["centre_of_mass_mm"][2]
        total = sw["mass"]["after_reopen"]["Acik"]["mass_g"]
        out["assembly_check"] = {"rotor_cg_rise_mm": z_fold - z_open, "rotor_mass_g": total,
                                 "implied_outer_cg_rise_mm": (z_fold - z_open) * total / (2.0 * m * 1e3),
                                 "basis": "two outer blades carry the whole rotor's centre-of-mass rise; the rest does not move"}
    # 2. every installation and rest azimuth, both blades, at the folded stop and nudged off it
    states = {f"{lv}_{ct}": (lv, ct) for lv in m13.FRICTION for ct in m13.CONTACTS}
    probe = [math.radians(95.0)] + [math.radians(95.0 - d) for d in NUDGES_DEG]
    summ, rows = {}, []
    for beta in BETAS:
        gs = G * np.array([-math.sin(math.radians(beta)), 0.0, -math.cos(math.radians(beta))])
        models = {}
        for k, (lv, ct) in states.items():
            base = m13.model_of(inp, lv, ct, None, aero=None)
            models[k] = shc.HingeModel(base.blade, friction=base.friction, gravity_shaft_frame_m_s2=tuple(gs))
        per = []
        for psi in PSIS:
            row = {"beta_deg": beta, "psi_deg": psi, "blades": {}}
            for blade, dpsi in (("1", 0.0), ("2", 180.0)):
                t, u = curves(m, c0, P, a, gravity_rotor(beta, psi + dpsi))
                tp, _ = curves(m, c0, P, a, gravity_rotor(beta, psi + dpsi), thetas=probe)
                cap = {k: [shc.static_torques(md, 0.0, 0.0, th, math.radians(psi + dpsi))["breakaway_capacity_nm"] * 1e3 for th in probe]
                       for k, md in models.items()}
                row["blades"][blade] = {
                    "tau_g_0_nmm": float(t[0]), "tau_g_95_nmm": float(t[-1]), "cg_rise_mm": float((u[-1] - u[0]) / (m * G * 1e3) * 1e3),
                    "folded_endpoint": {k: ("gravity-favoured" if t[-1] > 0 else "friction-held" if -t[-1] <= c[0] else "unstable") for k, c in cap.items()},
                    "dislodge_margin_nmm": {k: c[0] - max(0.0, -float(t[-1])) for k, c in cap.items()},
                    "nudged": {f"{d:g}": {k: ("returns" if tp[i + 1] > c[i + 1] else "opens further" if -tp[i + 1] > c[i + 1] else "stays")
                                          for k, c in cap.items()} for i, d in enumerate(NUDGES_DEG)}}
            row["both_retained"] = {k: all(row["blades"][x]["folded_endpoint"][k] != "unstable" for x in ("1", "2")) for k in states}
            per.append(row)
        rows += per
        t95 = [r["blades"][x]["tau_g_95_nmm"] for r in per for x in ("1", "2")]
        t0 = [r["blades"][x]["tau_g_0_nmm"] for r in per for x in ("1", "2")]
        both = {k: [r["psi_deg"] for r in per if r["both_retained"][k]] for k in states}
        summ[str(beta)] = {"tau_g_95_range_nmm": [min(t95), max(t95)], "tau_g_0_range_nmm": [min(t0), max(t0)],
                           "azimuths": len(per), "azimuths_with_both_retained": {k: len(v) for k, v in both.items()},
                           "both_retained_azimuth_intervals_deg": {k: intervals(v) for k, v in both.items()},
                           "gravity_favoured_both": sum(1 for r in per if all(r["blades"][x]["tau_g_95_nmm"] > 0 for x in ("1", "2"))),
                           "nudged_10deg_returns_both": {k: sum(1 for r in per if all(r["blades"][x]["nudged"]["10"][k] == "returns" for x in ("1", "2")))
                                                         for k in states},
                           "worst_dislodge_margin_nmm": {k: min(r["blades"][x]["dislodge_margin_nmm"][k] for r in per for x in ("1", "2")) for k in states}}
    out["by_inclination"] = summ
    out["installations_1deg"] = rows
    out["nudge_dynamics"] = nudge_runs(inp)
    (m13.PRIV / "gravity13.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("hinge_axis_to_rotor_axis_deg", "identity", "outer_at", "precheck", "assembly_check", "nudge_dynamics") if k in out},
                     indent=1, default=float))
    for beta, s in summ.items():
        print(f"beta {beta:>3}: tau_g(95) {s['tau_g_95_range_nmm'][0]:+.4f}..{s['tau_g_95_range_nmm'][1]:+.4f}, tau_g(0) {s['tau_g_0_range_nmm'][0]:+.3f}.."
              f"{s['tau_g_0_range_nmm'][1]:+.3f} N·mm; both gravity-favoured {s['gravity_favoured_both']}/{s['azimuths']}; both retained: "
              + " ".join(f"{k}={v}" for k, v in s["azimuths_with_both_retained"].items()))
    figure(m, c0, P, a)


def intervals(psis):
    """Contiguous azimuth runs [deg] in 1-deg samples, closed over 360."""
    if not psis:
        return []
    runs, start, prev = [], psis[0], psis[0]
    for p in psis[1:]:
        if p != prev + 1:
            runs.append([start, prev])
            start = p
        prev = p
    runs.append([start, prev])
    if len(runs) > 1 and runs[0][0] == 0 and runs[-1][1] == 359:
        runs = [[runs[-1][0], runs[0][1] + 360]] + runs[1:-1]
    return runs


def nudge_runs(inp):
    """Dynamic confirmation at rest (Omega = 0): a folded blade nudged 10 deg open, low friction, centred contact; does it
    return to the stop, stay, or open further?"""
    out = {}
    for label, beta, psi in (("thrust up", 0, 0.0), ("horizontal, gravity folding", 90, 270.0), ("horizontal, gravity opening", 90, 90.0),
                             ("thrust down", 180, 0.0)):
        gs = G * np.array([-math.sin(math.radians(beta)), 0.0, -math.cos(math.radians(beta))])
        base = m13.model_of(inp, "low", "centred", None, aero=None)
        model = shc.HingeModel(base.blade, friction=base.friction, gravity_shaft_frame_m_s2=tuple(gs), psi0_rad=math.radians(psi))
        res = shc.run_cycle(model, shc.SpeedHistory((0.0, 3.0), (0.0, 0.0)), math.radians(85.0))
        out[label] = {"final_state": res["summary"]["final_state"], "final_angle_deg": math.degrees(res["summary"]["final_angle_rad"]),
                      "energy_residual": res["checks"]["energy"]["relative_residual"]}
    return out


def figure(m, c0, P, a):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.6))
    deg = np.degrees(THETAS)
    for label, beta, psi in (("thrust up (shaft vertical)", 0, 0), ("thrust down (shaft vertical)", 180, 0),
                             ("shaft horizontal, blade 1, rest azimuth 90 deg", 90, 90), ("shaft horizontal, blade 2 (same rest)", 90, 270),
                             ("shaft 45 deg, blade 1, rest azimuth 90 deg", 45, 90)):
        t, u = curves(m, c0, P, a, gravity_rotor(beta, psi))
        ax1.plot(deg, t, label=label)
        ax2.plot(deg, u - u[0], label=label)
    ax1.axhline(0.0, color="k", lw=0.6)
    ax1.set_xlabel("fold angle [deg] (0 open, 95 folded)")
    ax1.set_ylabel("gravity moment about the hinge [N·mm] (+ folds)")
    ax2.set_xlabel("fold angle [deg]")
    ax2.set_ylabel("potential energy U − U(0) [N·mm]")
    ax1.legend(fontsize=7)
    ax1.grid(lw=0.3)
    ax2.grid(lw=0.3)
    fig.suptitle("R13B outer blade at rest: gravity moment and potential energy (CAD mass, nominal geometry; owner-private)", fontsize=9)
    fig.tight_layout()
    fig.savefig(m13.PRIV / "gravity13.png", dpi=110)


if __name__ == "__main__":
    main()
