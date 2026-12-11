"""R13B fold-cycle inputs (owner-private): the outer blade as printed, its hinge, the S3C pivot's friction radii and a
still-air blade-element estimate of the aerodynamic load on the outer blade, with bounds.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/inputs.py

Writes outputs/private/r13_autofold_20261211/dynamics_inputs.json (SI, rotor frame: z along the shaft, blade 1 along +y,
fold angle 0 deployed). Sources by sha256. Nothing here is measured; physical_qualification is false.

Bodies: the outer blade is the print part ``dis_kanat.step`` (trimmed at the tip circle) at the print model's density.
The pivot hardware is not part of it: the sleeve, washers, screw and nut are clamped together and supported by the
cheeks, the tongue turns on the sleeve (the interface with the smaller normal load slips first), and the stack lies on
the pin axis, so its mass follows the inner blade (its own centrifugal force goes into the cheek holes: hub2's joint rows).
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
REPO = HERE.parents[2]
P13 = REPO / "reports/prototype_13in_20261118"
sys.path[:0] = [str(P13 / "r13_closure_20261210/tools"), str(P13 / "full_rotor_13in_20261209/tools")]
import r13b  # noqa: E402,F401  (registers R13B)
import r13  # noqa: E402
from pyfoldable.prototype import cad, mass  # noqa: E402

KEY = "R13B"
PRIV = REPO / "outputs/private/r13_autofold_20261211"
SRC = REPO / "outputs/private/r13_closure_20261210/R13B"
THETA_MAX_DEG = 95.0                     # the designed folded stop (pad on facet): fold_end_R13B, last clear 95.0000 deg
RHO_AIR = 1.225                          # kg/m³, sea-level standard air
REFERENCE_RPM = 3000.0                   # the aerodynamic load is computed here and scaled with Omega² (hover: no advance ratio)
# section-coefficient bounds for the still-air estimate (not polars of this section: none exist for R13B)
AERO_BOUNDS = {"low": {"lift_slope_per_rad": 0.85 * 2 * math.pi, "cl_max": 0.9, "cd0": 0.015, "cd_k": 0.5, "cm": 0.0},
               "nominal": {"lift_slope_per_rad": 0.9 * 2 * math.pi, "cl_max": 1.05, "cd0": 0.03, "cd_k": 1.0, "cm": -0.04},
               "high": {"lift_slope_per_rad": 2 * math.pi, "cl_max": 1.2, "cd0": 0.06, "cd_k": 1.5, "cm": -0.08}}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def annulus(omega, r, chord, beta, k, blades=2, tip_r=None):
    """Hover blade-element momentum at one annulus (SI): induced velocity, inflow angle, section forces per unit span
    per blade (thrust along +z, in-plane drag along the direction opposite to the blade's motion), with Prandtl tip loss."""
    from scipy.optimize import brentq
    tip_r = tip_r or r

    def coeffs(phi):
        alpha = beta - phi
        cl = max(min(k["lift_slope_per_rad"] * alpha, k["cl_max"]), -k["cl_max"])
        return cl, k["cd0"] + k["cd_k"] * alpha * alpha

    def residual(vi):
        phi = math.atan2(vi, omega * r)
        f = 1.0 if r >= tip_r else 2 / math.pi * math.acos(min(1.0, math.exp(-blades * (tip_r - r) / (2 * r * max(math.sin(phi), 1e-6)))))
        cl, cd = coeffs(phi)
        w2 = (omega * r) ** 2 + vi * vi
        blade_t = 0.5 * RHO_AIR * w2 * blades * chord * (cl * math.cos(phi) - cd * math.sin(phi))
        return 4 * math.pi * RHO_AIR * r * vi * vi * f - blade_t

    vi = brentq(residual, 1e-9, 0.5 * omega * r) if residual(1e-9) < 0 < residual(0.5 * omega * r) else 0.0
    phi = math.atan2(vi, omega * r)
    cl, cd = coeffs(phi)
    q = 0.5 * RHO_AIR * ((omega * r) ** 2 + vi * vi) * chord
    return {"vi": vi, "phi": phi, "alpha": beta - phi, "cl": cl, "cd": cd,
            "thrust_per_m": q * (cl * math.cos(phi) - cd * math.sin(phi)), "drag_per_m": q * (cl * math.sin(phi) + cd * math.cos(phi)),
            "cm_per_m": q * chord * k["cm"]}


def aero_load(d, P_mm, r_from_mm, r_to_mm, k, rpm=REFERENCE_RPM, n=80, root_mm=None):
    """Force [N] and moment about P [N·m] on one blade's span r_from..r_to at ``rpm`` in still air, rotor frame (blade
    along +y, rotation +z: the blade moves toward −x). Applied at each section's quarter chord; the section moment about
    the span direction. Also the whole-rotor thrust and torque from ``root_mm`` for a plausibility check."""
    omega = rpm * math.pi / 30
    tip = r_to_mm * 1e-3
    edges = np.linspace(r_from_mm, r_to_mm, n + 1)
    force, moment = np.zeros(3), np.zeros(3)
    P = np.array(P_mm) * 1e-3
    for r0, r1 in zip(edges, edges[1:]):
        rm = 0.5 * (r0 + r1)
        chord, twist = d.section(rm)
        s = annulus(omega, rm * 1e-3, chord * 1e-3, math.radians(twist), k, tip_r=tip)
        x, z = cad.quarter_chord(d, rm)
        at = np.array([x, rm, z]) * 1e-3
        dr = (r1 - r0) * 1e-3
        f = np.array([s["drag_per_m"], 0.0, s["thrust_per_m"]]) * dr          # drag along +x: against the motion toward −x
        force += f
        moment += np.cross(at - P, f) + np.array([0.0, s["cm_per_m"] * dr, 0.0])
    out = {"force_n": force.tolist(), "moment_about_hinge_nm": moment.tolist()}
    if root_mm is not None:
        thrust = torque = 0.0
        for r0, r1 in zip(*[np.linspace(root_mm, r_to_mm, 2 * n + 1)[i:] for i in (0, 1)]):
            rm = 0.5 * (r0 + r1)
            chord, twist = d.section(rm)
            s = annulus(omega, rm * 1e-3, chord * 1e-3, math.radians(twist), k, tip_r=tip)
            thrust += 2 * s["thrust_per_m"] * (r1 - r0) * 1e-3
            torque += 2 * s["drag_per_m"] * rm * 1e-3 * (r1 - r0) * 1e-3
        n_rps, D = rpm / 60, 2 * tip
        out["rotor"] = {"rpm": rpm, "thrust_n": thrust, "torque_nm": torque, "power_w": torque * omega,
                        "ct": thrust / (RHO_AIR * n_rps ** 2 * D ** 4), "cp": torque * omega / (RHO_AIR * n_rps ** 3 * D ** 5),
                        "from_radius_mm": root_mm}
    return out


def main():
    c = r13.context(KEY)
    d, spec = c["d"], c["spec"]
    step, full_path = SRC / "print/dis_kanat.step", SRC / "alternative_full.json"
    full = json.loads(full_path.read_text(encoding="utf-8"))
    pl = full["placement"]
    import build123d as b3d
    shape = b3d.import_step(str(step)).solids()[0]
    mp = mass.printed(shape, d)
    n = np.array(pl["n_pin_axis"], dtype=float)
    if abs(np.linalg.norm(n) - 1.0) > 1e-9:
        raise ValueError("The recorded pin axis is not a unit vector.")
    P = np.array(pl["pin_point_P"], dtype=float)
    hw = pl["hardware"]
    aero = {name: aero_load(d, P, spec.hinge_radius_mm, d.planform.tip_radius_mm, k, root_mm=0.2 * d.planform.tip_radius_mm)
            for name, k in AERO_BOUNDS.items()}
    a = int(pl["fold_sign"]) * n
    for v in aero.values():
        v["hinge_moment_on_theta_nm"] = float(a @ np.array(v["moment_about_hinge_nm"]))
    data = {
        "schema": "r13_autofold_inputs/1", "key": KEY, "physical_qualification": False,
        "sources": {"print/dis_kanat.step": sha(step), "alternative_full.json": sha(full_path)},
        "frame": "rotor frame, z along the shaft, blade 1 along +y, fold angle 0 (deployed); SI; operating rotation Omega > 0 about +z "
                 "(the leading edge lies toward −x: clevis.frame's to_le side), fold toward the leading edge (fold_sign +1)",
        "mass_kg": mp.mass_g * 1e-3, "mass_method": mp.method, "com_m": [v * 1e-3 for v in mp.cg_mm],
        "inertia_com_kg_m2": (mp.I * 1e-9).tolist(),
        "hinge_point_m": (P * 1e-3).tolist(), "hinge_axis": n.tolist(), "fold_sign": int(pl["fold_sign"]),
        "theta_max_rad": math.radians(THETA_MAX_DEG), "theta_max_basis": "the designed folded stop: pad on its facet at 95.000 deg (fold_end_R13B.json)",
        "pin_radius_m": hw["sleeve"]["outer_diameter_mm"] / 2 * 1e-3 if "sleeve" in hw else 2.25e-3,
        "hole_radius_m": pl["hole_diameter_mm"] / 2 * 1e-3, "knuckle_thickness_m": pl["knuckle_thickness_mm"] * 1e-3,
        "face_land_radius_m": float(full["spec"]["face_land_mm"]) * 1e-3,
        "aero": {"what": "still-air blade-element momentum estimate on the outer blade (hinge radius to the tip), section coefficients bounded "
                         "(no polars exist for this section): low / nominal / high; force and moment about the hinge point, rotor frame, "
                         f"deployed, at {REFERENCE_RPM:g} rpm, scaled with Omega² (hover)", "reference_rpm": REFERENCE_RPM,
                 "bounds": AERO_BOUNDS, "loads": aero},
        "record": {"outer_g": full["mass"]["outer_g"], "outer_inertia_about_pin_axis_g_mm2": full["mass"]["outer_inertia_about_pin_axis_g_mm2"]},
    }
    PRIV.mkdir(parents=True, exist_ok=True)
    (PRIV / "dynamics_inputs.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"mass_g": mp.mass_g, "record_outer_g": data["record"]["outer_g"],
                      "aero": {k: {"rotor": v["rotor"], "hinge_nm": v["hinge_moment_on_theta_nm"], "force_n": v["force_n"]} for k, v in aero.items()}},
                     indent=1, default=float))


if __name__ == "__main__":
    main()
