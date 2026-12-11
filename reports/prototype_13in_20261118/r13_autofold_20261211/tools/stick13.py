"""Where static friction can hold a blade short of the open stop at speed (owner-private output).

At speed the opening torque near the open stop and the pin reaction (hence the friction capacity) both grow with
Omega², so the ratio (opening torque) / (static capacity) at small fold angles does not improve with speed: where it is
below 1, a blade brought to rest there stays, at any speed (a spring adds a constant folding torque that only matters at
low speed). Per contact state: the band of angles where the ratio is below 1 at the assumed friction levels, and the
static friction coefficient below which no such band exists (from 0.2 deg to 30 deg).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/stick13.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model13 as m13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402

THETAS = np.radians(np.linspace(0.2, 30.0, 100))
OMEGA = 3000 * shc.RPM


def ratio_min(inp, contact, mu_s, aero="nominal", orientation="vertical_down"):
    mu_k = 0.6875 * mu_s                                   # the assumed levels' kinetic-to-static ratio (0.275 / 0.4)
    model = m13.model_of(inp, "mid", contact, orientation, aero=aero)
    model = type(model)(model.blade, friction=type(model.friction)(mu_s, mu_k, model.friction.pin_radius_m, model.friction.face_radius_m,
                                                                     couple_factor=model.friction.couple_factor),
                        aero=model.aero, gravity_shaft_frame_m_s2=model.gravity_shaft_frame_m_s2)
    rows = [shc.static_torques(model, OMEGA, 0.0, float(t)) for t in THETAS]
    r = np.array([-q["net_non_friction_nm"] / q["breakaway_capacity_nm"] for q in rows])
    return float(r.min()), [float(math.degrees(t)) for t, v in zip(THETAS, r) if v < 1.0]


def main():
    inp = m13.load_inputs()
    out = {"omega_rpm": OMEGA / shc.RPM, "states": {}}
    for contact in m13.CONTACTS:
        for level, (mu_s, _) in m13.FRICTION.items():
            rmin, band = ratio_min(inp, contact, mu_s)
            out["states"][f"{level}_{contact}"] = {"mu_static": mu_s, "ratio_min": rmin,
                                                   "sticking_band_deg": [min(band), max(band)] if band else None}
        try:
            mu_crit = brentq(lambda mu: ratio_min(inp, contact, mu)[0] - 1.0, 0.01, 2.0, xtol=1e-4)
        except ValueError:
            mu_crit = None
        out["states"][f"critical_{contact}"] = {"mu_static_below_which_no_band": mu_crit}
        print(contact, {lv: (round(out['states'][f'{lv}_{contact}']['ratio_min'], 3), out['states'][f'{lv}_{contact}']['sticking_band_deg'])
                        for lv in m13.FRICTION}, "mu_crit", None if mu_crit is None else round(mu_crit, 3))
    (m13.PRIV / "stick13.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
