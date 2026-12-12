"""Realisable stopping histories for the spring-free R13B (owner-private output). A reduced torque balance of rotor and
motor replaces the prescribed ramps where the speed falls:

    I Omega' = −(Q_aero(Omega) + Q_bearing + b Omega),      Q_aero = Q_ref (Omega / Omega_ref)²   (still air),

I = the rotor's inertia about its axis (the R13.3 assembly, open) + the motor's (a parameter); Q_ref the still-air estimate
at 3000 rpm (a bound); Q_bearing a constant drag of the motor (a parameter): the only term that brings the shaft to rest,
because the aerodynamic drag and an ESC's electrical brake b Omega both vanish at zero speed (no brake torque at rest). The
brake is written as its time constant tau_b = I / b; no brake (b = 0) is a natural coast-down. The same law decelerates the
rotor when the throttle is cut back to the lowest useful speed (the worst case: an ESC that brakes there too); the motor
then holds that speed and accelerates again. The commanded stop runs the law to rest, the rotor stays at rest for the
observation dwell, then restarts (redeployment). Uncalibrated: no motor or ESC is identified, so tau_b, Q_bearing, the
motor inertia and the speeds are scenario parameters, and a result is a requirement on the drive, not a geometry property.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/stops13.py --set main|sens|unequal|folded|partial|boundary|brakestop [--workers N]

Both blades: blade 2 is blade 1 turned half a turn about the shaft (rotor phase + 180 deg), run with the same history; a
pair passes only when both blades do (``ledger13.pairs``). With the shaft vertical and equal blades the two are identical
by symmetry, so one run stands for both (blade "both"). Installations: shaft vertical with the thrust up (beta 0), tilted
15 deg, horizontal (90); the rotor phase at the start is swept so the stop phase varies.
"""
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp, trapezoid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cycle13 as c13  # noqa: E402
import model13 as m13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402

RPM = shc.RPM
SW_RECORD = m13.REPO / "outputs/private/r13_closure_20261210/R13B/solidworks/SW_R13B.json"
STOP_KNOTS_RPM = (10.0, 5.0, 2.0, 1.0, 0.5)        # drawn exactly near rest, so the 1 rpm stop criterion is a knot
TAU_B = (None, 1.0, 0.5, 0.3, 0.2, 0.1, 0.05)      # s; None: natural coast-down (no electrical brake)
N_OP, N_MIN, UP_S, REST_S = 3000.0, 1500.0, 1.0, 2.0
DRIVE = {"I_motor": 5e-5, "q_bearing": 3e-3}       # kg·m², N·m: scenario values, not a measured motor


def rotor_inertia():
    """The R13.3 assembly's inertia about the rotor axis, open [kg·m²] (owner-private SolidWorks record)."""
    return json.loads(SW_RECORD.read_text(encoding="utf-8"))["mass"]["after_reopen"]["Acik"]["inertia_about_rotor_axis_kg_m2"]


def decel(w0, w1, I, q_ref, q_bearing, b, t0, n=120):
    """Knots (times, speeds) and duration of the linear brake b w (b = 0: coast) from w0 down to w1 >= 0 [rad/s]."""
    ts, ws, t_end, _ = decel_law(w0, w1, I, q_ref, q_bearing, {"kind": "linear", "b": b} if b > 0 else {"kind": "coast"}, t0, n)
    return ts, ws, t_end


def brake_torque(law, w, t_since_command=math.inf):
    """Brake torque [N·m] of a declared stop law at shaft speed w [rad/s], t_since_command after the stop command. Every law
    gives zero at zero speed. Laws (the brake as hardware: b in N·m·s, so a heavier rotor does not change the brake):
    linear b w; bounded min(b w, T_max); staged b_above w above the switch speed w_sw and b_below w below it (gentle then
    strong, or strong then a taper); any law may wait delay_s after the command (coasting) before it acts."""
    if not law or law["kind"] == "coast" or t_since_command < law.get("delay_s", 0.0):
        return 0.0
    k = law["kind"]
    if k == "linear":
        return law["b"] * w
    if k == "bounded":
        return min(law["b"] * w, law["T_max"])
    if k == "staged":
        return (law["b_above"] if w > law["w_sw"] else law["b_below"]) * w
    raise ValueError(f"unknown stop law {k!r}")


def decel_law(w0, w1, I, q_ref, q_bearing, law, t0, n=120):
    """Knots (times, speeds) of a declared stop law from w0 down to w1 >= 0 [rad/s], its duration and the drive figures
    (largest brake torque, largest mechanical brake power, brake energy = integral of B w dt). The delay and the stage
    switch are integrated as separate pieces, so no discontinuity of the law is stepped over; the switch speed, the bounded
    law's knee and, near rest, the STOP_KNOTS_RPM speeds are knots. Reaching rest needs q_bearing > 0."""
    if w1 <= 0.0 and q_bearing <= 0.0:
        raise ValueError("a stop to rest needs a positive bearing drag: the brake and the aerodynamic drag vanish at rest")
    A = q_ref / (3000.0 * RPM) ** 2
    delay = (law or {}).get("delay_s", 0.0)
    pieces, t, w = [], 0.0, w0

    def piece(t_start, w_start, w_stop, t_stop, dt_brake):
        def f(tt, y):
            return [-(A * y[0] ** 2 + q_bearing + brake_torque(law, y[0], tt - t_start + dt_brake)) / I]

        def reached(tt, y):
            return y[0] - w_stop
        reached.terminal, reached.direction = True, -1
        sol = solve_ivp(f, (t_start, t_stop), [w_start], events=reached, dense_output=True, rtol=1e-10, atol=1e-10, max_step=0.005)
        hit = sol.t_events[0].size > 0
        t_end = float(sol.t_events[0][0]) if hit else float(sol.t[-1])
        return sol, t_end, (w_stop if hit else float(sol.sol(t_end)[0])), hit
    if delay > 0.0:                                        # coasting before the brake acts
        sol, t, w, hit = piece(0.0, w0, w1, delay, -1.0)
        pieces.append((0.0, t, sol))
        if hit:
            delay = None
    stages = [w1]
    if law and law["kind"] == "staged" and w1 < law["w_sw"] < w:
        stages = [law["w_sw"], w1]
    for w_stop in stages if delay is not None else ():
        start = t
        sol, t, w, hit = piece(start, w, w_stop, start + 600.0, start + (1e9 if not law or law["kind"] == "coast" else 0.0))
        if not hit:
            raise ValueError(f"the stop law does not reach {w_stop:.3f} rad/s within 600 s")
        pieces.append((start, t, sol))
    t_end = t

    def speed(tt):
        for a, b, sol in pieces:
            if a - 1e-12 <= tt <= b + 1e-12:
                return float(sol.sol(min(max(tt, a), b))[0])
        return w1
    ws = list(np.linspace(w0, w1, n) if w1 > 0 else w0 * (1.0 - np.linspace(0.0, 1.0, n) ** 0.5))
    extra = [k * RPM for k in STOP_KNOTS_RPM if w1 < k * RPM < w0] + [speed(b) for _, b, _ in pieces[:-1]]
    if law and law["kind"] == "bounded" and w1 < law["T_max"] / law["b"] < w0:
        extra.append(law["T_max"] / law["b"])
    ws = np.array(sorted(set(np.round(np.concatenate([ws, extra]), 12)), reverse=True))
    ts = []
    for target in ws:                                      # invert the monotone speed by bisection on the piecewise solution
        lo, hi = 0.0, t_end
        for _ in range(64):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if speed(mid) > target else (lo, mid)
        ts.append(0.5 * (lo + hi))
    ts[0], ts[-1] = 0.0, t_end
    grid = np.linspace(0.0, t_end, 4001)
    wg = np.array([speed(x) for x in grid])
    bg = np.array([brake_torque(law, x, y) for x, y in zip(wg, grid)])
    # peaks also at every knot and just after each piece's end (the brake's start after a delay, the stage switch): a step of
    # the law falls between grid points otherwise
    pk = sorted(set(ts) | {min(b + 1e-9, t_end) for _, b, _ in pieces})
    wk = np.array([speed(x) for x in pk])
    bk = np.array([brake_torque(law, x, y) for x, y in zip(wk, pk)])
    drive = {"brake_torque_peak_nm": float(max(bg.max(), bk.max())), "brake_power_peak_w": float(max((bg * wg).max(), (bk * wk).max())),
             "brake_energy_j": float(trapezoid(bg * wg, grid)), "duration_s": t_end}
    return [t0 + x for x in ts], [float(x) for x in ws], t_end, drive


def history(tau_b, I_motor=DRIVE["I_motor"], q_ref=None, q_bearing=DRIVE["q_bearing"], n_op=N_OP, n_min=N_MIN, up_s=UP_S, rest_s=REST_S,
            interrupt_rpm=None, cut_coast=False, I_rotor=None, law=None, n_knots=120):
    """Spin-up (motor), hold, a throttle cut to the lowest useful speed by the braking law, hold, back up in 0.3 s (motor),
    hold, the commanded stop by the braking law, the rest dwell, a restart to the useful speed and hold. With
    ``interrupt_rpm`` the first stop is broken off at that speed and the motor spins back up (at the spin-up rate) and holds
    0.5 s before the final stop and dwell (no restart after the dwell): redeployment after a partial stop. With
    ``cut_coast`` the throttle cut decelerates without the electrical brake (an ESC that brakes only on the stop command).
    Returns the SpeedHistory and its phases."""
    inp = m13.load_inputs()
    q_ref = inp["aero"]["loads"]["nominal"]["rotor"]["torque_nm"] if q_ref is None else q_ref
    I = (rotor_inertia() if I_rotor is None else I_rotor) + I_motor
    if law is None:                                        # the earlier sets: a linear brake set by its time constant at this inertia
        law = {"kind": "coast"} if tau_b is None else {"kind": "linear", "b": I / tau_b}
    w, wm = n_op * RPM, n_min * RPM
    t, om = [0.0, up_s, up_s + 0.5], [0.0, w, w]
    ts, ws, t_red, _ = decel_law(w, wm, I, q_ref, q_bearing, {"kind": "coast"} if cut_coast else law, t[-1], n_knots)
    t += ts[1:]
    om += ws[1:]
    t += [t[-1] + 0.5, t[-1] + 0.8, t[-1] + 1.3]
    om += [wm, w, w]
    shut = t[-1]
    phases = {"useful_from_s": up_s * n_min / n_op, "shutdown_from_s": shut, "end_useful_s": shut, "reduction_s": t_red}
    if interrupt_rpm is not None:                          # a partial stop, broken off, then back to the useful speed
        wi = interrupt_rpm * RPM
        ts, ws, _, _ = decel_law(w, wi, I, q_ref, q_bearing, law, shut, n_knots)
        t += ts[1:]
        om += ws[1:]
        t_back = t[-1] + up_s * (w - wi) / w
        phases.update(restart_useful_from_s=t[-1] + up_s * (wm - wi) / w, restart_useful_to_s=t_back + 0.5)
        t += [t_back, t_back + 0.5]
        om += [w, w]
    final = t[-1]
    ts, ws, t_stop, drive = decel_law(w, 0.0, I, q_ref, q_bearing, law, final, n_knots)
    t += ts[1:]
    om += ws[1:]
    obs_end = t[-1] + rest_s
    phases.update(observation_end_s=obs_end, stop_s=t_stop, drive=drive)
    if interrupt_rpm is None:
        t += [obs_end, obs_end + up_s, obs_end + up_s + 0.5]
        om += [0.0, w, w]
        phases.update(restart_useful_from_s=obs_end + up_s * n_min / n_op, restart_useful_to_s=obs_end + up_s + 0.5)
    else:
        t.append(obs_end)
        om.append(0.0)
    label = (f"stop law: {law_label(law)}, motor inertia {I_motor:g}, bearing drag {q_bearing:g} N·m, "
             f"Q_ref {q_ref:.4f} N·m; throttle cut {n_op:g} -> {n_min:g} rpm in {t_red:.3f} s{' (no brake)' if cut_coast else ''}, "
             + (f"stop broken off at {interrupt_rpm:g} rpm and back up, " if interrupt_rpm is not None else "")
             + f"stop in {t_stop:.3f} s, dwell {rest_s:g} s" + (", restart" if interrupt_rpm is None else ""))
    return shc.SpeedHistory(tuple(t), tuple(om), label), phases


def law_label(law):
    k = law["kind"]
    if k == "coast":
        return "coast"
    if k == "linear":
        head = f"linear b {law['b']:.4g} N·m·s"
    elif k == "bounded":
        head = f"bounded b {law['b']:.4g} N·m·s, T_max {law['T_max']:g} N·m"
    else:
        head = f"staged b {law['b_above']:.4g} above {law['w_sw'] / RPM:g} rpm, {law['b_below']:.4g} below"
    return head + (f", delay {law['delay_s'] * 1e3:g} ms" if law.get("delay_s") else "")


def build(case):
    """The hinge model, speed history and phases of one case. A case gives either tau_b (the earlier sets) or a law (a
    dict for ``brake_torque``) and cut ("all": the law also brakes the throttle cut; "stop_only": the cut coasts); optional:
    mu (static, kinetic) instead of the friction level's pair, restitution_folded (the folded stop's own value), n_knots."""
    inp = m13.load_inputs()
    q_ref = inp["aero"]["loads"][case["aero"]]["rotor"]["torque_nm"]
    cut_coast = case.get("cut_coast", False) or case.get("cut") == "stop_only"
    hist, phases = history(case.get("tau_b"), case["I_motor"], q_ref=q_ref, q_bearing=case["q_bearing"], n_min=case.get("n_min", N_MIN),
                           interrupt_rpm=case.get("interrupt_rpm"), cut_coast=cut_coast, law=case.get("law"), n_knots=case.get("n_knots", 120),
                           rest_s=case.get("rest_s", REST_S))
    beta = math.radians(case["beta_deg"])
    gs = (-shc.G0 * math.sin(beta), 0.0, -shc.G0 * math.cos(beta))
    base = m13.model_of(inp, case["level"], case["contact"], None, aero=case["aero"], folded=case["folded"],
                        restitution=case["restitution"], mass_scale=case.get("mass_scale", 1.0), friction_scale=case.get("friction_scale", 1.0),
                        mu=case.get("mu"))
    model = shc.HingeModel(base.blade, friction=base.friction, aero=base.aero, gravity_shaft_frame_m_s2=gs,
                           psi0_rad=math.radians(case["psi0_deg"]), restitution=case["restitution"],
                           restitution_folded=case.get("restitution_folded"))
    return model, hist, phases


def run_case(case):
    model, hist, phases = build(case)
    row = c13.evaluate(model, hist, phases, case, gravity_in_plane=case["beta_deg"] not in (0, 180))
    row.update(reduction_s=phases["reduction_s"], stop_s=phases["stop_s"])
    return row


def _pair(group, pair_id, common, blade2=None):
    """The two blades of one rotor: blade 2 at the rotor phase + 180 deg, with its own deviations (``blade2``)."""
    b1 = {**common, "group": group, "pair_id": pair_id, "blade": "1"}
    b2 = {**common, **(blade2 or {}), "group": group, "pair_id": pair_id, "blade": "2", "psi0_deg": (common["psi0_deg"] + 180.0) % 360.0}
    return [b1, b2]


def cases(which):
    out = []
    base = {"aero": "nominal", "folded": "cosine_fade", "theta0_deg": 95.0, **DRIVE}
    if which == "main":
        for level in m13.FRICTION:
            for contact in m13.CONTACTS:
                for e in (0.0, 0.1, 0.3):
                    for tau in TAU_B:
                        common = {**base, "level": level, "contact": contact, "restitution": e, "tau_b": tau}
                        pid = f"{level}/{contact}/e{e:g}/tau{tau}"
                        out.append({**common, "group": "stops", "pair_id": f"b0/{pid}", "blade": "both", "beta_deg": 0, "psi0_deg": 0.0})
                        for beta in (15, 90):
                            for psi in (0.0, 45.0, 90.0, 135.0):
                                out += _pair("stops", f"b{beta}/psi{psi:g}/{pid}", {**common, "beta_deg": beta, "psi0_deg": psi})
    elif which == "sens":                    # one drive or band parameter at a time, thrust-up shaft
        variants = {"I_motor 5e-6": {"I_motor": 5e-6}, "I_motor 2e-4": {"I_motor": 2e-4}, "bearing 1e-3": {"q_bearing": 1e-3},
                    "bearing 1e-2": {"q_bearing": 1e-2}, "n_min 1000": {"n_min": 1000.0}, "n_min 2000": {"n_min": 2000.0},
                    "aero low": {"aero": "low"}, "aero high": {"aero": "high"}}
        for name, var in variants.items():
            for level in m13.FRICTION:
                for contact in ("centred", "bore_edges"):
                    for e in (0.0, 0.1):
                        for tau in TAU_B:
                            out.append({**base, **var, "variant": name, "group": "stops_sens", "level": level, "contact": contact, "restitution": e,
                                        "tau_b": tau, "beta_deg": 0, "psi0_deg": 0.0, "blade": "both",
                                        "pair_id": f"{name}/{level}/{contact}/e{e:g}/tau{tau}"})
    elif which == "folded":                  # no data exist for a folding blade's air load: the other two declared laws
        for law in ("zero", "held"):
            for level in m13.FRICTION:
                for contact in ("centred", "bore_edges"):
                    for e in (0.0, 0.1):
                        for tau in TAU_B:
                            out.append({**base, "folded": law, "variant": f"folded {law}", "group": "stops_folded", "level": level,
                                        "contact": contact, "restitution": e, "tau_b": tau, "beta_deg": 0, "psi0_deg": 0.0, "blade": "both",
                                        "pair_id": f"folded {law}/{level}/{contact}/e{e:g}/tau{tau}"})
    elif which == "partial":                 # a stop broken off at a low speed, back to the useful speed, then the final stop
        for rpm in (300.0, 100.0):
            for level in m13.FRICTION:
                for contact in ("centred", "bore_edges"):
                    for e in (0.0, 0.1):
                        for tau in (0.05, 0.1, 0.2):
                            out.append({**base, "interrupt_rpm": rpm, "variant": f"partial stop to {rpm:g} rpm", "group": "stops_partial", "level": level,
                                        "contact": contact, "restitution": e, "tau_b": tau, "beta_deg": 0, "psi0_deg": 0.0, "blade": "both",
                                        "pair_id": f"partial {rpm:g}/{level}/{contact}/e{e:g}/tau{tau}"})
    elif which == "boundary":                # the thrust-up pass/fail edges in brake and restitution, and a halved time step
        for scale in (1.0, 0.5):
            for level in m13.FRICTION:
                for contact in m13.CONTACTS:
                    for e in (0.0, 0.02, 0.05):
                        for tau in (0.05, 0.075, 0.1, 0.125, 0.15, 0.175):
                            out.append({**base, "step_scale": scale, "variant": f"boundary, step x{scale:g}", "group": "stops_boundary", "level": level,
                                        "contact": contact, "restitution": e, "tau_b": tau, "beta_deg": 0, "psi0_deg": 0.0, "blade": "both",
                                        "pair_id": f"boundary x{scale:g}/{level}/{contact}/e{e:g}/tau{tau}"})
    elif which == "brakestop":               # an ESC that brakes only on the stop command: the throttle cut coasts
        for level in m13.FRICTION:
            for contact in m13.CONTACTS:
                for e in (0.0, 0.1):
                    for tau in TAU_B[1:]:
                        out.append({**base, "cut_coast": True, "variant": "brake on stop only", "group": "stops_brakestop", "level": level,
                                    "contact": contact, "restitution": e, "tau_b": tau, "beta_deg": 0, "psi0_deg": 0.0, "blade": "both",
                                    "pair_id": f"brakestop/{level}/{contact}/e{e:g}/tau{tau}"})
    elif which == "unequal":                 # blade 2 differs: heavier, rougher, starting part-folded, or livelier at the stop
        deviations = {"mass +5%": {"mass_scale": 1.05}, "friction x1.5": {"friction_scale": 1.5}, "start 60 deg": {"theta0_deg": 60.0},
                      "restitution 0.1": {"restitution": 0.1}}
        for name, dev in deviations.items():
            for beta, psis in ((0, (0.0,)), (15, (0.0, 90.0))):
                for psi in psis:
                    for level in ("low", "mid"):
                        for contact in ("centred", "bore_edges"):
                            for tau in (0.3, 0.2, 0.1):
                                common = {**base, "level": level, "contact": contact, "restitution": 0.0, "tau_b": tau, "beta_deg": beta,
                                          "psi0_deg": psi, "variant": name}
                                out += _pair("stops_unequal", f"{name}/b{beta}/psi{psi:g}/{level}/{contact}/tau{tau}", common, dev)
    else:
        raise ValueError(which)
    for i, c in enumerate(out):
        c["id"] = f"stops_{which}:{i:05d}"
    return out


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d                      # noqa: E731
    which, workers = opt("--set", "main"), int(opt("--workers", 8))
    todo = cases(which)
    out = m13.PRIV / f"stops_{which}.jsonl"
    with ProcessPoolExecutor(max_workers=workers) as pool, out.open("w", encoding="utf-8") as f:
        for i, row in enumerate(pool.map(run_case, todo, chunksize=2)):
            f.write(json.dumps(row, default=float) + "\n")
            if (i + 1) % 200 == 0:
                f.flush()
                print(f"{i + 1}/{len(todo)}", flush=True)
    print("written", out, len(todo), "runs")


if __name__ == "__main__":
    main(sys.argv[1:])
