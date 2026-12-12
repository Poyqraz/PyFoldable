"""Angle histories of both blades beside the speed and the deployed-state thrust (owner-private figure): representative
realisable stops, thrust-up, tilted and horizontal, passing and failing.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/histories13.py

The thrust curve is the still-air estimate scaled with the speed squared and is drawn only while every blade is seated
on its open stop (the deployed state it describes); during folding and at rest it is not evaluated: no deployed-state
aerodynamic result is extended to a folding or folded blade.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model13 as m13  # noqa: E402
import stops13 as s13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402

BASE = {"aero": "nominal", "folded": "cosine_fade", "theta0_deg": 95.0, **s13.DRIVE}
SCENARIOS = (
    ("thrust up, tau_b 0.05 s, e 0, mid friction centred", {"beta_deg": 0, "level": "mid", "contact": "centred", "restitution": 0.0, "tau_b": 0.05}),
    ("thrust up, coast-down, e 0, mid friction centred", {"beta_deg": 0, "level": "mid", "contact": "centred", "restitution": 0.0, "tau_b": None}),
    ("thrust up, tau_b 0.05 s, e 0.1, mid friction centred", {"beta_deg": 0, "level": "mid", "contact": "centred", "restitution": 0.1, "tau_b": 0.05}),
    ("tilted 15 deg, tau_b 0.05 s, e 0, mid friction bore edges", {"beta_deg": 15, "level": "mid", "contact": "bore_edges", "restitution": 0.0, "tau_b": 0.05}),
    ("horizontal, tau_b 0.05 s, e 0, mid friction centred", {"beta_deg": 90, "level": "mid", "contact": "centred", "restitution": 0.0, "tau_b": 0.05}),
)


def runs(case):
    """Both blades' runs (blade 2 at the rotor phase + 180 deg; one run when the shaft is vertical)."""
    out = []
    for blade, dpsi in (("1", 0.0), ("2", 180.0)):
        c = {**BASE, **case, "psi0_deg": (case.get("psi0_deg", 0.0) + dpsi) % 360.0}
        model, hist, phases = s13.build(c)
        out.append((blade, m13.run(model, hist, math.radians(c["theta0_deg"]), max_step_s=1e-3, output_dt_s=1e-3), hist, phases))
        if case["beta_deg"] == 0:
            break
    return out


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    inp = m13.load_inputs()
    t_ref, w_ref = inp["aero"]["loads"]["nominal"]["rotor"]["thrust_n"], inp["aero"]["reference_rpm"] * shc.RPM
    fig, axes = plt.subplots(3, len(SCENARIOS), figsize=(4.2 * len(SCENARIOS), 8.4), sharex="col")
    for j, (title, case) in enumerate(SCENARIOS):
        rr = runs(case)
        _, res0, hist, ph = rr[0]
        t0, t1 = ph["shutdown_from_s"] - 0.5, ph["observation_end_s"]
        s = res0["series"]
        win = (s["t_s"] >= t0) & (s["t_s"] <= t1)
        axes[0, j].plot(s["t_s"][win], s["omega_rad_s"][win] / shc.RPM, color="k")
        stop = m13.motor_stop_time(hist, ph["shutdown_from_s"], ph["observation_end_s"])
        tw = s["t_s"][win]
        seated = np.ones(tw.size, dtype=bool)
        for blade, res, _, _ in rr:
            sb = res["series"]
            wb = (sb["t_s"] >= t0) & (sb["t_s"] <= t1)
            axes[1, j].plot(sb["t_s"][wb], np.degrees(sb["theta_rad"][wb]), label=f"blade {blade}" if len(rr) > 1 else "both blades (symmetric)")
            idx = np.clip(np.searchsorted(sb["t_s"], tw, side="right") - 1, 0, sb["t_s"].size - 1)   # each blade's state on this time grid
            seated &= sb["state"][idx] == shc.SEATED_OPEN
        thrust = np.where(seated, t_ref * (s["omega_rad_s"][win] / w_ref) ** 2, np.nan)
        axes[2, j].plot(s["t_s"][win], thrust, color="tab:green")
        for i in range(3):
            if stop is not None:
                axes[i, j].axvline(stop, color="tab:red", lw=0.8, ls="--")
            axes[i, j].grid(lw=0.3)
        axes[0, j].set_title(title, fontsize=8)
        axes[1, j].axhline(95.0, color="0.5", lw=0.6)
        axes[1, j].legend(fontsize=7)
        axes[2, j].set_xlabel("time [s] (red: motor stop, 1 rpm)")
    axes[0, 0].set_ylabel("rotor speed [rpm]")
    axes[1, 0].set_ylabel("fold angle [deg] (95 folded)")
    axes[2, 0].set_ylabel("thrust [N], deployed state only")
    fig.suptitle("R13B realisable stops: speed, both blades' fold angles and the deployed-state thrust estimate (owner-private; "
                 "simulation with assumed friction and restitution)", fontsize=9)
    fig.tight_layout()
    fig.savefig(m13.PRIV / "histories13.png", dpi=100)
    print("written", m13.PRIV / "histories13.png")


if __name__ == "__main__":
    main()
