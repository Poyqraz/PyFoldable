"""Drive demand of the stop laws (owner-private output; owner's task of 2026-12-12, section 4).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/drive13.py [policy ...]

1. The owner's table reproduced: I = rotor + scenario motor inertia, w0 = 3000 rpm, still-air drag Q_a0 (w / w0)^2 and a
   bearing drag Q_b; coast and the linear laws b = I / tau: time to 1 rpm, time to the first zero of the speed, initial brake
   torque b w0, initial brake power b w0^2, initial deceleration and the mean deceleration of the old 120-knot history's first
   segment (what the loads tool's ramp and the cycle's history each imply).
2. Each named policy as hardware (b, T_max, switch and delay held): the demand envelope from w0 to rest - largest brake torque
   and the speed where it occurs, largest brake power, brake energy, stop time, largest deceleration - and the same law with the
   motor inertia varied (the brake hardware held: tau = I / b moves with the inertia).
3. Electrical counterparts for a motor that is not chosen: current = T / K_t and back-EMF = K_t w, for K_v of 400 / 700 / 1000
   rpm/V (K_t = 60 / (2 pi K_v)); copper and ESC losses are not modelled. Nothing here is an ESC setting.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.integrate import trapezoid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import functional13 as f13  # noqa: E402
import model13 as m13  # noqa: E402
import stops13 as s13  # noqa: E402

RPM = s13.RPM
W0 = 3000.0 * RPM
KV = (400.0, 700.0, 1000.0)
I_MOTOR = (5e-6, 2.5e-5, 5e-5, 1e-4, 2e-4)


def demand(law, I, qa0, qb, w1=0.0):
    ts, ws, t_end, drive = s13.decel_law(W0, w1, I, qa0, qb, law, 0.0)
    grid = np.union1d(np.linspace(0.0, t_end, 20001), ts)             # the knots too: a law's step falls between grid points otherwise
    w = np.interp(grid, ts, ws)
    a = np.array([(s13.brake_torque(law, x, t) + qa0 * (x / W0) ** 2 + qb) / I for x, t in zip(w, grid)])
    T = np.array([s13.brake_torque(law, x, t) for x, t in zip(w, grid)])
    k = int(np.argmax(T))
    return {"t_end_s": t_end, "peak_torque_nm": float(max(T.max(), drive["brake_torque_peak_nm"])), "speed_at_peak_torque_rpm": float(w[k] / RPM),
            "peak_power_w": float(max((T * w).max(), drive["brake_power_peak_w"])), "brake_energy_j": float(trapezoid(T * w, grid)),
            "peak_deceleration_rad_s2": float(a.max()), "initial_deceleration_rad_s2": float(a[0]),
            "kinetic_energy_j": 0.5 * I * W0 ** 2, "drive_record": drive, "knots": len(ts),
            "first_knot_mean_deceleration_rad_s2": float((ws[0] - ws[1]) / (ts[1] - ts[0]))}


def electrical(d):
    out = {}
    for kv in KV:
        kt = 60.0 / (2 * math.pi * kv)
        out[f"Kv {kv:g} rpm/V"] = {"Kt_nm_per_a": kt, "peak_current_a": d["peak_torque_nm"] / kt, "back_emf_at_3000rpm_v": kt * W0,
                                   "back_emf_at_peak_torque_v": kt * d["speed_at_peak_torque_rpm"] * RPM}
    return out


def main(argv):
    I = f13.i_nominal()
    qa0, qb = m13.load_inputs()["aero"]["loads"]["nominal"]["rotor"]["torque_nm"], s13.DRIVE["q_bearing"]   # stops13.history's own source
    out = {"schema": "pyfoldable.r13_functional.drive/1", "physical_qualification": False, "I_kg_m2": I, "w0_rad_s": W0, "Qa0_nm": qa0, "Qb_nm": qb,
           "note": "demand of declared laws; no motor, no ESC, no battery is chosen or verified; nothing here is an ESC setting",
           "owner_table": {}, "policies": {}}
    for tau in (None, 0.05, 0.075, 0.1, 0.125):
        law = {"kind": "coast"} if tau is None else {"kind": "linear", "b": I / tau}
        to1 = s13.decel_law(W0, 1.0 * RPM, I, qa0, qb, law, 0.0)[2]
        d = demand(law, I, qa0, qb)
        b = 0.0 if tau is None else I / tau
        out["owner_table"]["coast" if tau is None else f"{tau:g}"] = {"to_1_rpm_s": to1, "to_zero_s": d["t_end_s"], "initial_torque_nm": b * W0,
                                                                     "initial_power_w": b * W0 ** 2, "initial_deceleration_rad_s2": d["initial_deceleration_rad_s2"],
                                                                     "first_knot_mean_deceleration_rad_s2": d["first_knot_mean_deceleration_rad_s2"],
                                                                     "brake_energy_j": d["brake_energy_j"]}
        Ir, qr, br = float(f"{I:.4g}"), float(f"{qa0:.3g}"), qb       # the owner's table rounds I and Q_a0 so (no value is written here)
        lr = {"kind": "coast"} if tau is None else {"kind": "linear", "b": Ir / tau}
        out["owner_table"]["coast" if tau is None else f"{tau:g}"]["with_owner_rounded_inputs"] = {
            "to_1_rpm_s": s13.decel_law(W0, 1.0 * RPM, Ir, qr, br, lr, 0.0)[2], "to_zero_s": s13.decel_law(W0, 0.0, Ir, qr, br, lr, 0.0)[2]}
    names = argv or list(f13.policies("screen"))
    every = {**f13.policies("screen"), **f13.policies("matched")}
    for n in names:
        law, cut = every[n]
        if law["kind"] == "coast":
            continue
        d = demand(law, I, qa0, qb)
        row = {"law": law, "cut": cut, **{k: v for k, v in d.items() if k != "drive_record"}, "electrical": electrical(d), "inertia_varied": {}}
        for im in I_MOTOR:
            Iv = s13.rotor_inertia() + im
            dv = demand(law, Iv, qa0, qb)
            row["inertia_varied"][f"{im:g}"] = {"I_kg_m2": Iv, "t_end_s": dv["t_end_s"], "peak_deceleration_rad_s2": dv["peak_deceleration_rad_s2"],
                                                "brake_energy_j": dv["brake_energy_j"], "effective_tau_s": (Iv / law["b"]) if "b" in law else None}
        out["policies"][n] = row
    (m13.PRIV / "drive13.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
    print("owner table (to 1 rpm, to zero, T0, P0, a0, first-knot mean a):")
    for k, r in out["owner_table"].items():
        print(f"  {k:>6}: {r['to_1_rpm_s']:.4f} s  {r['to_zero_s']:.4f} s  {r['initial_torque_nm']:.3f} N·m  {r['initial_power_w']:.1f} W  "
              f"{r['initial_deceleration_rad_s2']:.0f}  {r['first_knot_mean_deceleration_rad_s2']:.0f} rad/s²  E {r['brake_energy_j']:.2f} J; "
              f"rounded inputs {r['with_owner_rounded_inputs']['to_1_rpm_s']:.4f} / {r['with_owner_rounded_inputs']['to_zero_s']:.4f} s")
    for n, r in out["policies"].items():
        e = r["electrical"]
        print(f"  {n}: T {r['peak_torque_nm']:.3f} N·m at {r['speed_at_peak_torque_rpm']:.0f} rpm, P {r['peak_power_w']:.0f} W, E {r['brake_energy_j']:.2f} J, "
              f"stop {r['t_end_s']:.3f} s, a_max {r['peak_deceleration_rad_s2']:.0f}; I_peak " +
              " / ".join(f"{v['peak_current_a']:.0f} A" for v in e.values()))


if __name__ == "__main__":
    main(sys.argv[1:])
