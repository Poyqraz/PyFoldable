"""Withdrawn R13.4-S history: a return-spring tool kept only as the record of a rejected alternative (owner's no-spring
constraint, 2026-12-11); the selected R13.3 has no spring and nothing here feeds its record.

Return-spring torque window for R13B (owner-private output) and the named springs the cycle matrix runs.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/spring13.py

Static bounds on the spring's torque toward folded, M(theta) >= 0, over every friction and contact state, shaft
orientation and rotor phase (12), with the aerodynamic estimate's bounds and its folded laws:

* lower(theta): at rest (Omega = 0), the spring closes the blade from theta against adverse gravity and the breakaway
  capacity: M >= capacity − (non-spring load toward folded);
* upper(theta > 0): at the lowest useful speed and the minor reduction's deceleration, the blade still opens along the
  whole path: M <= (opening load) − capacity;
* hold(0): on the open stop at that speed and deceleration the net load stays opening, friction helping: M(0) <= opening
  load + capacity.

A static window ignores inertia: the transient matrix (cycle13.py) is the check, and it is run for the chosen spring.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model13 as m13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402

PHASES = tuple(np.linspace(0.0, 2 * math.pi, 12, endpoint=False))
THETAS_DEG = np.linspace(0.0, 95.0, 39)
N_MIN_SCENARIOS = (1000.0, 1500.0, 2000.0)          # lowest useful speed (rpm): scenario values, no approved speed exists
MINOR_DECEL = 1500.0 * shc.RPM / 0.3                 # rad/s²: the matrix's minor reduction (3000 -> 1500 rpm in 0.3 s)

SPRINGS = {}                                          # name -> {"model": ReturnSpring, "what": text}; filled by define()


def window(inp, n_min_rpm, decel=MINOR_DECEL):
    """lower / upper / hold bounds [N·m] on the spring torque, per angle, over every declared state."""
    lower = np.full(len(THETAS_DEG), -np.inf)
    upper = np.full(len(THETAS_DEG), np.inf)
    hold = np.inf
    worst = {}
    for level in m13.FRICTION:
        for contact in m13.CONTACTS:
            for orient in m13.ORIENTATION:
                psis = PHASES if orient == "horizontal" else (0.0,)
                for aero in ("low", "nominal", "high"):
                    for folded in ("zero", "cosine_fade", "held"):
                        for psi in psis:
                            model = m13.model_of(inp, level, contact, orient, aero=aero, folded=folded, psi0=psi)
                            for i, th in enumerate(np.radians(THETAS_DEG)):
                                rest = shc.static_torques(model, 0.0, 0.0, float(th))
                                need = rest["breakaway_capacity_nm"] - rest["net_non_friction_nm"]
                                if need > lower[i]:
                                    lower[i], worst[f"lower_{i}"] = need, (level, contact, orient, aero, folded, psi)
                                op = shc.static_torques(model, n_min_rpm * shc.RPM, -decel, float(th))
                                if th > 0:
                                    room = -op["net_non_friction_nm"] - op["breakaway_capacity_nm"]
                                    if room < upper[i]:
                                        upper[i], worst[f"upper_{i}"] = room, (level, contact, orient, aero, folded, psi)
                                else:
                                    h = -op["net_non_friction_nm"] + op["breakaway_capacity_nm"]
                                    if h < hold:
                                        hold, worst["hold"] = h, (level, contact, orient, aero, folded, psi)
    return {"n_min_rpm": n_min_rpm, "deceleration_rad_s2": decel, "theta_deg": THETAS_DEG.tolist(), "lower_nm": lower.tolist(),
            "upper_nm": upper.tolist(), "hold_at_open_stop_nm": hold, "limiting_states": worst}


def linear_feasible(w, k_nm_per_rad):
    """Range of the torque at the folded stop M_f for a linear spring of stiffness k, M(theta) = M_f + k·(theta_max − theta):
    closing from every angle at rest (lower) and holding on the open stop at the lowest useful speed during the minor
    reduction (hold). The static path condition at that speed (upper) is reported, not applied: a seated blade does not
    leave the stop while held, and deployment during spin-up is a transient question (the matrix)."""
    th = np.radians(np.array(w["theta_deg"]))
    tmax = th[-1]
    extra = k_nm_per_rad * (tmax - th)
    lo = float(np.max(np.array(w["lower_nm"]) - extra))
    hi = float(w["hold_at_open_stop_nm"] - k_nm_per_rad * tmax)
    path = float((np.array(w["upper_nm"]) - extra)[1:].min())
    return {"k_nm_per_rad": k_nm_per_rad, "k_nmm_per_deg": k_nm_per_rad * 1e3 * math.pi / 180, "folded_torque_min_nm": max(lo, 0.0),
            "folded_torque_max_nm": hi, "exists": hi > max(lo, 0.0), "static_path_room_at_n_min_nm": path}


def define(name, k_nm_per_rad, folded_torque_nm, friction_nm=0.0, what=""):
    """A spring for the matrix, from its stiffness and its torque at the folded stop."""
    tmax = math.radians(95.0)
    SPRINGS[name] = {"model": shc.ReturnSpring(k_nm_per_rad, folded_torque_nm / k_nm_per_rad if k_nm_per_rad > 0 else 0.0, friction_nm),
                     "k_nm_per_rad": k_nm_per_rad, "folded_torque_nm": folded_torque_nm, "deployed_torque_nm": folded_torque_nm + k_nm_per_rad * tmax,
                     "friction_nm": friction_nm, "what": what}


# the springs the matrix runs (torques in N·m). Ideal linear springs that map the timing boundary (not parts): soft with a
# large preload (near-constant torque) and stiffer; the catalogue part is added once chosen (README §3)
for _mf, _k in ((1.2, 0.01), (1.2, 0.03), (2.0, 0.01), (2.0, 0.03), (3.0, 0.03), (2.0, 0.07), (8.0, 0.02), (5.0, 0.05), (6.0, 0.02),
                 # the study set between the soft and the stiff ones (deployed torque 2.9 to 4.9 N·mm), from which the part is sized
                 (1.5, 0.015), (2.0, 0.02), (2.5, 0.025), (2.0, 0.03)):
    define(f"ideal_f{_mf:g}_k{_k:g}", _k * 1e-3 * 180 / math.pi, _mf * 1e-3,
           what=f"ideal linear spring: {_mf:g} N·mm at the folded stop, {_k:g} N·mm/deg (not a part)")
# the selected part (spring_part13: music wire 0.30, mean diameter 7.0, about 4 active coils, two legs) at its
# nominal rate and preload, and its tolerance corners: torque ±10 % and the free leg angle ±10 deg (Lee's statement for 3-10 coils)
for _name, _mf, _k in (("partA_nominal", 1.5, 0.015), ("partA_low", 1.5 * 0.9 - 0.015 * 10, 0.015 * 0.9), ("partA_high", 1.5 * 1.1 + 0.015 * 10, 0.015 * 1.1)):
    define(_name, _k * 1e-3 * 180 / math.pi, _mf * 1e-3, what=f"return spring part A, {_name.split('_')[1]}: {_mf:.2f} N·mm folded, {_k:.4f} N·mm/deg")
# part A with a friction torque of its own (coil on the cheek's seat and the washer, legs in their holes): 0.2 N·mm, an assumed
# bound (about an eighth of its folded torque), for the sensitivity subset
define("partA_sf", 0.015 * 1e-3 * 180 / math.pi, 1.5e-3, friction_nm=0.2e-3, what="return spring part A, nominal, with 0.2 N·mm of its own friction")


def main():
    inp = m13.load_inputs()
    out = {"windows": [], "linear": {}}
    for n_min in N_MIN_SCENARIOS:
        w = window(inp, n_min)
        out["windows"].append(w)
        lines = [linear_feasible(w, k) for k in np.array([0.0, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0]) * 1e-3 * 180 / math.pi]
        out["linear"][str(n_min)] = lines
        print(f"n_min {n_min:.0f} rpm: hold at open stop {w['hold_at_open_stop_nm'] * 1e3:.2f} N·mm; lower max {max(w['lower_nm']) * 1e3:.3f} N·mm "
              f"at {w['theta_deg'][int(np.argmax(w['lower_nm']))]:.1f} deg; upper min {min(w['upper_nm'][1:]) * 1e3:.2f} N·mm")
        for ln in lines:
            print(f"   k {ln['k_nmm_per_deg']:.3f} N·mm/deg: folded torque {ln['folded_torque_min_nm'] * 1e3:.3f} .. {ln['folded_torque_max_nm'] * 1e3:.3f} N·mm "
                  f"({'window' if ln['exists'] else 'none'})")
    (m13.PRIV / "spring_window.json").write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
