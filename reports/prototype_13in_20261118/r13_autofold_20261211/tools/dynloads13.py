"""Time-aligned joint reactions with moving blades, shaft feedback, imbalance and stop impulses of the best finalist stop policy
(owner-private output; owner's task of 2026-12-12, section 4).

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/dynloads13.py [--workers N]

Sample: the best finalist's final-grid pairs at 15 deg on every 30 deg phase and at 0 deg, every friction state and restitution,
both blades run again with every series kept. Per pair, on the solved speed history:
* pin reaction of each outer blade (radial and axial force, couple): peak during useful operation and through the stop window
  (the stop command to the end of the dwell; the restart after it is left out);
* stop impacts inside that window only: largest shaft angular impulse, largest and summed dissipated energy;
* the blades' shaft feedback: their shaft torque beyond the rigid open blades' share (I_open * d omega / dt), summed over both
  blades at the same instants (blade 2 interpolated onto blade 1's), plus each stop impact's angular impulse as a step; the
  speed and phase the drive would lose or gain if the brake law is held and the feedback not compensated (first order:
  d omega = -(int Q_fb dt + sum J) / I, d psi = int d omega dt), through the stop window;
* imbalance: the two outer blades' centres of mass at their solved angles (blade 2 the half-turn copy), the in-plane resultant
  m |r1 + r2|_xy omega^2;
* each run's energy closure.
The envelope over the sample (largest value and its pair) is compared with loads13's quasi-static joint load at 3000 rpm (the
worst aerodynamic bound, braking, at the law's peak deceleration). Model outputs, not measurements.
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import functional13 as f13  # noqa: E402
import model13 as m13  # noqa: E402
import stops13 as s13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402


def run_full(case):
    model, hist, phases = s13.build(case)
    w_max = max(abs(v) for v in hist.omegas_rad_s)
    max_step = min(1e-3, 0.9 * (math.pi / 8) / w_max) if case["beta_deg"] not in (0, 180) else 1e-3
    res = m13.run(model, hist, math.radians(case["theta0_deg"]), max_step_s=max_step, output_dt_s=max(max_step, 1e-3), rtol=1e-8, atol=1e-10)
    return model, phases, res


def series(model, res, phases):
    s, ev = res["series"], res["events"]
    t = np.asarray(s["t_s"])
    jz0 = shc._geometry(model.blade, 0.0).jz
    q_fb = np.asarray(s["shaft_torque_nm"]) - np.asarray(s["omega_dot_rad_s2"]) * jz0
    shut, end = phases["shutdown_from_s"], phases["observation_end_s"]
    imp = [e for e in ev if e["kind"].startswith("impact") and shut - 1e-12 <= e["t_s"] <= end + 1e-12]
    return {"t": t, "theta": np.asarray(s["theta_rad"]), "omega": np.asarray(s["omega_rad_s"]), "q_fb": q_fb, "impacts": imp,
            "radial": np.abs(np.asarray(s["pin_force_radial_n"])), "axial": np.abs(np.asarray(s["pin_force_axial_n"])),
            "couple": np.abs(np.asarray(s["pin_couple_nm"])), "energy_residual": res["checks"]["energy"]["relative_residual"]}


def peak(x, mask):
    return float(np.max(np.where(mask, x, -np.inf))) if mask.any() else None


def pair_loads(args):
    pid, c1, c2, I, m_o, c0, P, axis = args
    runs = []
    for c in (c1, c2) if c2 is not None else (c1,):
        model, phases, res = run_full(c)
        runs.append(series(model, res, phases))
    a = runs[0]
    b = runs[1] if len(runs) == 2 else runs[0]                          # a symmetric run on a vertical shaft stands for both blades
    shut, end, useful_from = phases["shutdown_from_s"], phases["observation_end_s"], phases["useful_from_s"]
    useful = (a["t"] >= useful_from) & (a["t"] < shut)
    stop = (a["t"] >= shut) & (a["t"] <= end)
    out = {"pair_id": pid, "energy_residual_max": max(x["energy_residual"] for x in runs)}
    for key in ("radial", "axial", "couple"):
        out[f"pin_{key}_useful_peak"] = max(peak(x[key], (x["t"] >= useful_from) & (x["t"] < shut)) for x in runs)
        out[f"pin_{key}_stop_peak"] = max(peak(x[key], (x["t"] >= shut) & (x["t"] <= end)) for x in runs)
    imps = a["impacts"] + (b["impacts"] if len(runs) == 2 else a["impacts"])
    out["stop_impacts"] = len(imps)
    out["stop_impact_impulse_peak_nms"] = max((abs(e["shaft_angular_impulse_nms"]) for e in imps), default=0.0)
    out["stop_impact_energy_peak_j"] = max((e["energy_dissipated_j"] for e in imps), default=0.0)
    out["stop_impact_energy_sum_j"] = sum(e["energy_dissipated_j"] for e in imps)
    q = a["q_fb"] + np.interp(a["t"], b["t"], b["q_fb"])
    tt, qq = a["t"][stop], q[stop]
    J = np.zeros_like(tt)
    for e in imps:                                                      # each impact's angular impulse as a step at its time
        J += np.where(tt >= e["t_s"], e["shaft_angular_impulse_nms"], 0.0)
    dw = -(np.concatenate([[0.0], np.cumsum(0.5 * (qq[1:] + qq[:-1]) * np.diff(tt))]) + J) / I
    dpsi = np.concatenate([[0.0], np.cumsum(0.5 * (dw[1:] + dw[:-1]) * np.diff(tt))])
    out["feedback_stop_peak_abs_nm"] = float(np.abs(qq).max())
    out["uncompensated_speed_change_max_abs_rad_s"] = float(np.abs(dw).max())
    out["uncompensated_phase_change_end_deg"] = float(math.degrees(dpsi[-1]))
    out["uncompensated_phase_change_max_abs_deg"] = float(math.degrees(np.abs(dpsi).max()))
    th2 = np.interp(a["t"], b["t"], b["theta"])
    k = axis / np.linalg.norm(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    rot = lambda th: np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K      # noqa: E731
    rz = np.diag([-1.0, -1.0, 1.0])
    win = useful | stop
    imb = np.array([np.linalg.norm(((rot(t1) @ (c0 - P) + P) + rz @ (rot(t2) @ (c0 - P) + P))[:2]) for t1, t2 in zip(a["theta"][win], th2[win])])
    out["imbalance_force_peak_n"] = float((m_o * imb * 1e-3 * a["omega"][win] ** 2).max())           # mm -> m
    out["largest_angle_difference_deg"] = float(np.degrees(np.abs(a["theta"] - th2)[win].max()))
    return out


def main(argv):
    workers = int(argv[argv.index("--workers") + 1]) if "--workers" in argv else 4
    I = f13.i_nominal()
    inp = m13.load_inputs()
    m_o = inp["mass_kg"]
    c0, P = np.array(inp["com_m"]) * 1e3, np.array(inp["hinge_point_m"]) * 1e3
    axis = inp["fold_sign"] * np.array(inp["hinge_axis"])
    best = json.loads((m13.PRIV / "functional_finalists.json").read_text(encoding="utf-8"))["finalists"][0]
    jobs = {}
    for c in f13.cases("final"):
        if c["policy"] != best or c["beta_deg"] not in (0, 15) or (c["beta_deg"] == 15 and c["psi0_deg"] % 30.0 not in (0.0,) and c["blade"] == "1") \
                or (c["beta_deg"] == 15 and c["blade"] == "2" and ((c["psi0_deg"] - 180.0) % 360.0) % 30.0 != 0.0):
            continue
        jobs.setdefault(c["pair_id"], []).append(c)
    args = [(pid, *(sorted(cs, key=lambda c: c["blade"]) + [None])[:2], I, m_o, c0, P, axis) for pid, cs in jobs.items()]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        rows = list(pool.map(pair_loads, args, chunksize=2))
    env = {}
    for key in rows[0]:
        if key == "pair_id":
            continue
        vals = [(abs(r[key]) if "phase_change_end" in key else r[key], r["pair_id"]) for r in rows if r[key] is not None]
        v, pid = max(vals)
        env[key] = {"max": v, "pair": pid, "median": float(np.median([x for x, _ in vals]))}
    out = {"schema": "pyfoldable.r13_functional.dynloads/2", "physical_qualification": False, "policy": best, "pairs": len(rows), "envelope": env,
           "I_kg_m2": I, "outer_blade_mass_kg": m_o, "rows": rows}
    for tag in ("linear0p05", "bounded0p8"):
        p = m13.PRIV / f"loads13_{tag}.json"
        if p.exists():
            L = json.loads(p.read_text(encoding="utf-8"))
            cs = L["joint"]["3000"]["cases"]
            w = max(cs.values(), key=lambda v: v["pin_force_inplane_n"])
            out[f"quasi_static_joint_3000rpm_{tag}"] = {"alpha_rad_s2": L["alpha_override_rad_s2"], "pin_force_inplane_n": w["pin_force_inplane_n"],
                                                        "pin_axial_force_n": w["pin_axial_force_n"], "pin_couple_nmm": w["pin_couple_nmm"],
                                                        "shank_combined_utilisation_3000": L["crossings"]["shank_combined_utilisation_xy"]["worst_by_speed"]["3000"],
                                                        "bore_bearing_utilisation_3000": L["crossings"]["bore_bearing_peak_utilisation"]["worst_by_speed"]["3000"]}
    (m13.PRIV / "dynloads13.json").write_text(json.dumps(out, indent=1, default=float) + "\n", encoding="utf-8")
    print(json.dumps({k: (round(v["max"], 6), v["pair"].split("|")[1]) for k, v in env.items()}, indent=0))


if __name__ == "__main__":
    main(sys.argv[1:])
