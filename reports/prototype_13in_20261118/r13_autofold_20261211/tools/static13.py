"""Static picture of the R13B hinge without a return element (owner-private output): the torques on the fold angle per
speed, the sign of the Euler coefficient, gravity, the breakaway capacity per friction and contact state, and the speed
below which a seated blade is released at a given deceleration.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/static13.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model13 as m13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402


def main():
    inp = m13.load_inputs()
    b = m13.blade_of(inp)
    out = {"hinge_inertia_kg_m2": shc.hinge_inertia(b), "theta_max_deg": math.degrees(b.theta_max_rad)}
    th = [0.0, math.radians(10), math.radians(45), math.radians(80), b.theta_max_rad]
    out["per_omega2"] = {f"{math.degrees(t):.0f}": shc.inertial_torques(b, 1.0, 0.0, t)[0] for t in th}       # centrifugal per (rad/s)²
    out["euler_per_omega_dot"] = {f"{math.degrees(t):.0f}": shc.inertial_torques(b, 0.0, 1.0, t)[1] for t in th}  # Euler per rad/s²
    grav = {}
    for o in m13.ORIENTATION:
        vals = []
        for t in th:
            per_phase = [shc.static_torques(shc.HingeModel(b, gravity_shaft_frame_m_s2=m13.ORIENTATION[o], psi0_rad=p), 0.0, 0.0, t)["gravity_nm"]
                         for p in np.linspace(0, 2 * math.pi, 24, endpoint=False)]
            vals.append([min(per_phase), max(per_phase)])
        grav[o] = dict(zip([f"{math.degrees(t):.0f}" for t in th], vals))
    out["gravity_nm_min_max_by_phase"] = grav
    rows = {}
    for level in m13.FRICTION:
        for contact in m13.CONTACTS:
            model = m13.model_of(inp, level, contact, "vertical_down", aero="nominal")
            row = {}
            for rpm in (0, 300, 600, 1000, 2000, 3000, 4500, 6000):
                st = shc.static_torques(model, rpm * shc.RPM, 0.0, 0.0)
                row[str(rpm)] = {"net_nm": st["net_non_friction_nm"], "capacity_nm": st["breakaway_capacity_nm"], "centrifugal_nm": st["centrifugal_nm"],
                                 "aero_nm": st["aero_nm"], "gravity_nm": st["gravity_nm"]}
            folded = shc.static_torques(model, 0.0, 0.0, b.theta_max_rad)
            row["at_rest_folded"] = {"net_nm": folded["net_non_friction_nm"], "capacity_nm": folded["breakaway_capacity_nm"]}
            rel = {}
            for dec in (0.0, 50.0, 200.0, 1000.0):           # deceleration rad/s² (a brake), the Euler torque folds
                r = shc.release_speed(model, 6000 * shc.RPM, -dec, psis_rad=(0.0,))
                rel[str(dec)] = r["release_rpm"]
            row["release_rpm_at_deceleration_rad_s2"] = rel
            rows[f"{level}_{contact}"] = row
    out["states"] = rows
    (m13.PRIV / "static13.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("hinge_inertia_kg_m2", "per_omega2", "euler_per_omega_dot", "gravity_nm_min_max_by_phase")}, indent=1))
    for k, r in rows.items():
        print(k, {rpm: (round(r[rpm]["net_nm"] * 1e3, 3), round(r[rpm]["capacity_nm"] * 1e3, 3)) for rpm in ("0", "600", "3000", "6000")},
              "folded@rest", (round(r["at_rest_folded"]["net_nm"] * 1e3, 3), round(r["at_rest_folded"]["capacity_nm"] * 1e3, 3)),
              "release", {k2: (round(v, 0) if v else v) for k2, v in r["release_rpm_at_deceleration_rad_s2"].items()})


if __name__ == "__main__":
    main()
