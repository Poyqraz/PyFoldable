"""Static checks of the functional band (owner-private output; owner's task of 2026-12-12, section 3).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/band_statics13.py

1. The owner's closed form: with d the pivot-to-centre-of-mass vector rotated through the fold angle about the unit fold
   axis a and v = m g (a x d), the gravity moment at shaft tilt beta and rotor phase phi is
   tau = -v_z cos(beta) - sin(beta) (v_x cos(phi) - v_y sin(phi)); its worst value over phi is -v_z cos(beta) - |v_xy| sin(beta).
   Reproduced at 90, 92 and 95 deg for tilts 0 and 15 deg and checked against the rotor-phase sweep of ``gravity13``.
2. A static Coulomb screen of pre-positioned blades (not a dynamic closure): at fold angle theta, a blade at rest holds when
   its gravity moment does not exceed the breakaway capacity of the full contact model (``skew_hinge_cycle.static_torques``);
   inside the travel both directions count, at the folded stop only the opening one. Both blades (half a turn apart) must
   hold at the same rotor phase. Integer phases over a turn, every friction and contact state, tilts 0-20 and 90 deg.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gravity13 as g13  # noqa: E402
import model13 as m13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402

ANGLES = (90.0, 92.0, 95.0)
TILTS = (0, 5, 10, 15, 20, 90)


def worst_closed_form(inp, beta_deg, theta_deg):
    m, c0, P = inp["mass_kg"], np.array(inp["com_m"]) * 1e3, np.array(inp["hinge_point_m"]) * 1e3
    a = inp["fold_sign"] * np.array(inp["hinge_axis"])
    d = g13.rot(a, math.radians(theta_deg)) @ (c0 - P)                       # mm
    v = m * shc.G0 * np.cross(a, d)                                           # N·mm per unit gravity direction
    b = math.radians(beta_deg)
    return float(-v[2] * math.cos(b) - math.hypot(v[0], v[1]) * math.sin(b))


def worst_swept(inp, beta_deg, theta_deg):
    m, c0, P = inp["mass_kg"], np.array(inp["com_m"]), np.array(inp["hinge_point_m"])
    a = inp["fold_sign"] * np.array(inp["hinge_axis"])
    return min(float(g13.curves(m, c0, P, a, g13.gravity_rotor(beta_deg, psi), thetas=[math.radians(theta_deg)])[0][0])
               for psi in np.arange(0.0, 360.0, 0.25))


def holds(model, theta_deg, psi_deg, at_stop):
    st = shc.static_torques(model, 0.0, 0.0, math.radians(theta_deg), math.radians(psi_deg))
    g, cap = st["gravity_nm"], st["breakaway_capacity_nm"]
    return (max(0.0, -g) <= cap) if at_stop else (abs(g) <= cap)


def main():
    inp = m13.load_inputs()
    out = {"schema": "pyfoldable.r13_functional.band_statics/1", "physical_qualification": False, "closed_form_worst_nmm": {}, "static_hold_phases": {}}
    for beta in (0, 15):
        for th in ANGLES:
            cf, sw = worst_closed_form(inp, beta, th), worst_swept(inp, beta, th)
            out["closed_form_worst_nmm"][f"tilt {beta} / {th:g} deg"] = {"closed_form": cf, "phase_sweep_0.25deg": sw, "difference": cf - sw}
    for beta in TILTS:
        gs = shc.G0 * np.array([-math.sin(math.radians(beta)), 0.0, -math.cos(math.radians(beta))])
        for lv in m13.FRICTION:
            for ct in m13.CONTACTS:
                base = m13.model_of(inp, lv, ct, None, aero=None)
                model = shc.HingeModel(base.blade, friction=base.friction, gravity_shaft_frame_m_s2=tuple(gs))
                row = {}
                for th in ANGLES:
                    ok = [holds(model, th, psi, th >= 95.0) and holds(model, th, psi + 180.0, th >= 95.0) for psi in range(360)]
                    row[f"{th:g}"] = sum(ok)
                out["static_hold_phases"][f"tilt {beta} / {lv} {ct}"] = row
        print("tilt", beta, {k: v for k, v in out["static_hold_phases"].items() if k.startswith(f"tilt {beta} /")}, flush=True)
    (m13.PRIV / "band_statics13.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out["closed_form_worst_nmm"], indent=1))


if __name__ == "__main__":
    main()
