"""Withdrawn R13.4-S history: a return-spring tool kept only as the record of a rejected alternative (owner's no-spring
constraint, 2026-12-11); the selected R13.3 has no spring and nothing here feeds its record.

The static torque window per friction step (owner-private output): for each static friction coefficient (kinetic at 0.75
of it), the spring torque bounds over every contact state, orientation, rotor phase and aerodynamic bound and law:

* lower(theta): at rest the spring closes the blade from theta against adverse gravity and the breakaway capacity;
* path(theta > 0): at the lowest useful speed, steady (no acceleration: ``spring13.window`` takes the minor reduction's
  deceleration instead), the blade still turns to the open stop from theta (deployment);
* hold(0): on the open stop at that speed during the minor reduction's deceleration the net load stays opening.

The selected part (nominal and its tolerance corners) is placed in each window. Static bounds ignore inertia: the transient
matrix decides; an empty static window is reported as empty and not hidden by transient momentum.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/window13.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model13 as m13  # noqa: E402
import spring13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402

N_MIN = 1500.0
MU_STATIC = (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50, 0.60)


def spring_torque(name, th):
    s = spring13.SPRINGS[name]
    return s["folded_torque_nm"] + s["k_nm_per_rad"] * (math.radians(95.0) - th)


def main():
    inp = m13.load_inputs()
    out = []
    for mu in MU_STATIC:
        scale = mu / m13.FRICTION["low"][0]
        lower = np.full(len(spring13.THETAS_DEG), -np.inf)
        path = np.full(len(spring13.THETAS_DEG), np.inf)
        hold = np.inf
        for contact in m13.CONTACTS:
            for orient in m13.ORIENTATION:
                for psi in (spring13.PHASES if orient == "horizontal" else (0.0,)):
                    for aero in ("low", "nominal", "high"):
                        for folded in ("zero", "cosine_fade", "held"):
                            model = m13.model_of(inp, "low", contact, orient, aero=aero, folded=folded, psi0=psi, friction_scale=scale)
                            for i, th in enumerate(np.radians(spring13.THETAS_DEG)):
                                rest = shc.static_torques(model, 0.0, 0.0, float(th))
                                lower[i] = max(lower[i], rest["breakaway_capacity_nm"] - rest["net_non_friction_nm"])
                                if th > 0:
                                    op = shc.static_torques(model, N_MIN * shc.RPM, 0.0, float(th))
                                    path[i] = min(path[i], -op["net_non_friction_nm"] - op["breakaway_capacity_nm"])
                                else:
                                    op = shc.static_torques(model, N_MIN * shc.RPM, -spring13.MINOR_DECEL, float(th))
                                    hold = min(hold, -op["net_non_friction_nm"] + op["breakaway_capacity_nm"])
        th = np.radians(spring13.THETAS_DEG)
        fits = {}
        for name in ("partA_low", "partA_nominal", "partA_high"):
            m = np.array([spring_torque(name, t) for t in th])
            fits[name] = {"closes_at_rest": bool(np.all(m >= lower)), "deploys_along_the_path": bool(np.all(m[1:] <= path[1:])),
                          "holds_on_the_open_stop": bool(m[0] <= hold), "path_margin_min_nmm": float((path[1:] - m[1:]).min() * 1e3)}
        row = {"mu_static": mu, "mu_kinetic": 0.75 * mu, "lower_max_nmm": float(lower.max() * 1e3), "path_min_nmm": float(path[1:].min() * 1e3),
               "path_min_at_deg": float(spring13.THETAS_DEG[1:][int(np.argmin(path[1:]))]), "hold_nmm": float(hold * 1e3),
               # a constant torque between the two bounds fits: sufficient for some spring to exist, not necessary for a linear one
               "window_exists_for_a_constant_torque_spring": bool(path[1:].min() > lower.max()), "part_A": fits}
        out.append(row)
        print(f"mu_s {mu:.2f}: lower {row['lower_max_nmm']:.2f}, path min {row['path_min_nmm']:.2f} at {row['path_min_at_deg']:.1f} deg, hold {row['hold_nmm']:.2f}; "
              + "; ".join(f"{k}: {'ok' if all(v[x] for x in ('closes_at_rest', 'deploys_along_the_path', 'holds_on_the_open_stop')) else 'no'} "
                          f"({v['path_margin_min_nmm']:.2f})" for k, v in fits.items()), flush=True)
    (m13.PRIV / "window13.json").write_text(json.dumps({"n_min_rpm": N_MIN, "rows": out}, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
