"""R13B fold-cycle matrix (owner-private results): prescribed speed histories through spin-up, useful operation with a
minor throttle reduction, shutdown and rest, over the declared friction, contact, orientation, restitution and
aerodynamic bounds. The selected design has no return element (set ``baseline``); the ``spring:`` sets belong to the
withdrawn R13.4-S alternative and are kept only as its historical record.

    ./venv/bin/python reports/prototype_13in_20261118/r13_autofold_20261211/tools/cycle13.py <set> [--workers N]

Sets: ``baseline`` (no return element), ``spring:<name>`` (a spring of spring13.SPRINGS), ``refine`` (tolerance halving on
a sample). Each run gives one row (machine-readable) in outputs/private/r13_autofold_20261211/cycle_<set>.jsonl.

Owner's requirement (authoritative): deployed during useful operation, a minor throttle reduction does not fold the blades,
they fold in the final low-speed part of shutdown and are folded when the motor stops. A run passes when: deployed and
seated by the time the speed first reaches the minimum useful speed; seated throughout the useful interval including the
reduction (every output sample, and no unseat event); after an interrupted stop, seated again from where the restart passes
the lowest useful speed until the final stop; closure settled before the motor stop by more than the event-time
tolerance (a settled closure within that tolerance of the stop is UNRESOLVED: the event bracket contains the stop; a later
one fails); still folded at the end of the 2 s rest. A run whose energy check fails is UNRESOLVED, never a pass or a
physical failure. Speed histories are prescribed scenarios, not a motor or ESC response (``stops13.py`` adds a reduced
torque balance).
"""
import dataclasses
import json
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import model13 as m13  # noqa: E402
from pyfoldable.dynamics import skew_hinge_cycle as shc  # noqa: E402

RPM = shc.RPM
N_OP, N_MIN = 3000.0, 1500.0            # scenario speeds (rpm): the useful speed and the lowest useful speed, not approved values
REST_S = 2.0                            # at rest after the stop: retention at zero speed
ENERGY_LIMIT = 1e-6                     # relative energy-work residual above which a run is a numerical failure


def coast_knots(w0, tau, t0, n=40, stop_rad_s=None):
    """Loss of drive: quadratic drag, Omega = w0/(1 + t/tau), then bearing friction takes the last 5 % to rest in tau/4.
    Piecewise linear through n knots: a declared coast-down law, not a measured one."""
    w_end = 0.05 * w0 if stop_rad_s is None else stop_rad_s
    t_end = tau * (w0 / w_end - 1.0)
    ts = t0 + t_end * (np.linspace(0.0, 1.0, n) ** 2)
    ws = w0 / (1.0 + (ts - t0) / tau)
    return list(ts) + [ts[-1] + tau / 4.0], list(ws) + [0.0]


def history(up_s, shutdown, n_op=N_OP, n_min=N_MIN, reduction_s=0.3, rest_s=REST_S):
    """Spin-up from rest, 0.5 s at the useful speed, a reduction to the lowest useful speed in ``reduction_s`` and back,
    0.5 s, then ``shutdown``: ('linear', seconds) a constant-deceleration stop, ('coast', tau) loss of drive,
    ('restart', seconds) a stop interrupted at 30 % and spun up again before the final linear stop."""
    w, wm = n_op * RPM, n_min * RPM
    t, om = [0.0, up_s, up_s + 0.5, up_s + 0.5 + reduction_s, up_s + 1.0 + reduction_s, up_s + 1.0 + 2 * reduction_s, up_s + 1.5 + 2 * reduction_s], \
        [0.0, w, w, wm, wm, w, w]
    shut = t[-1]
    kind, value = shutdown
    if kind == "linear":
        t.append(shut + value)
        om.append(0.0)
    elif kind == "coast":
        ts, ws = coast_knots(w, value, shut)
        t += ts[1:]
        om += ws[1:]
    elif kind == "restart":
        t += [shut + 0.7 * value, shut + 0.7 * value + 0.5, shut + 0.7 * value + 1.0, shut + 1.7 * value + 1.0]
        om += [0.3 * w, 0.3 * w, w, 0.0]
    else:
        raise ValueError(kind)
    t.append(t[-1] + rest_s)
    om.append(0.0)
    useful = up_s * n_min / n_op                           # the linear spin-up reaches the lowest useful speed here
    label = f"up {up_s:g} s to {n_op:g} rpm, reduction to {n_min:g} rpm in {reduction_s:g} s and back, shutdown {kind} {value:g}"
    phases = {"useful_from_s": useful, "shutdown_from_s": shut, "end_useful_s": shut}
    if kind == "restart":                                  # useful again from where the restart passes the lowest useful speed
        r0 = shut + 0.7 * value + 0.5
        phases.update(restart_useful_from_s=r0 + 0.5 * (wm - 0.3 * w) / (0.7 * w), restart_useful_to_s=r0 + 0.5)
    return shc.SpeedHistory(tuple(t), tuple(om), label), phases


def spring_of(name):
    if name is None:
        return None
    import spring13
    return spring13.SPRINGS[name]["model"]


def cases(set_name):
    """The matrix (dicts of plain values; histories are built in the worker)."""
    out = []
    spring = None if set_name == "baseline" else set_name.split(":", 1)[1]
    if set_name.startswith("subset:"):
        # a sensitivity subset: friction 0.20 and 0.30, couple contact states, shaft vertical and horizontal (two phases),
        # every restitution, the linear stops of 1, 3 and 10 s and the short coast-down
        for scale in (1.0, 1.5):
            for sd in [("linear", 1.0), ("linear", 3.0), ("linear", 10.0), ("coast", 0.5)]:
                for contact in ("bore_edges", "faces"):
                    for o, psi in (("vertical_down", 0.0), ("horizontal", 0.0), ("horizontal", math.pi)):
                        for e in (0.0, 0.3, 0.6):
                            out.append({"group": "subset", "up_s": 1.0, "shutdown": sd, "level": "low", "friction_scale": scale, "contact": contact,
                                        "orientation": o, "psi0": psi, "restitution": e, "aero": "nominal", "folded": "cosine_fade", "spring": spring,
                                        "theta0_deg": 95.0})
        for i, c in enumerate(out):
            c["id"] = f"{set_name}:{i:05d}"
        return out
    if set_name.startswith("study:"):
        # the spring study: low friction and two steps above it (mu static 0.20, 0.25, 0.30), every contact state, orientation
        # and restitution, the shutdowns other than the 40 s coast
        for scale in (1.0, 1.25, 1.5):
            for sd in [("linear", 0.3), ("linear", 1.0), ("linear", 3.0), ("linear", 10.0), ("coast", 0.5), ("restart", 1.0)]:
                for contact in m13.CONTACTS:
                    for o, psi in [("vertical_down", 0.0), ("vertical_up", 0.0)] + [("horizontal", p) for p in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi)]:
                        for e in (0.0, 0.3, 0.6):
                            out.append({"group": "study", "up_s": 1.0, "shutdown": sd, "level": "low", "friction_scale": scale, "contact": contact,
                                        "orientation": o, "psi0": psi, "restitution": e, "aero": "nominal", "folded": "cosine_fade", "spring": spring,
                                        "theta0_deg": 95.0})
        for i, c in enumerate(out):
            c["id"] = f"{set_name}:{i:05d}"
        return out
    shutdowns =[("linear", 0.3), ("linear", 1.0), ("linear", 3.0), ("linear", 10.0), ("coast", 0.5), ("coast", 2.0), ("restart", 1.0)]
    orient = [("vertical_down", 0.0), ("vertical_up", 0.0)] + [("horizontal", p) for p in (0.0, 0.5 * math.pi, math.pi, 1.5 * math.pi)]
    for sd in shutdowns:
        for level in m13.FRICTION:
            for contact in m13.CONTACTS:
                for o, psi in orient:
                    for e in (0.0, 0.3, 0.6):
                        # the slow coast (about 40 s to rest) for spring sets on a representative subset: closure there has the most time
                        if spring and sd == ("coast", 2.0) and not (level == "mid" and o in ("vertical_down", "horizontal") and psi == 0.0):
                            continue
                        out.append({"group": "main", "up_s": 1.0, "shutdown": sd, "level": level, "contact": contact, "orientation": o, "psi0": psi,
                                    "restitution": e, "aero": "nominal", "folded": "cosine_fade", "spring": spring, "theta0_deg": 95.0})
    for up in (0.3, 1.0, 3.0, 10.0):                       # spin-up rates and starting angles
        for th0 in (95.0, 45.0, 10.0, 0.0):
            for level in m13.FRICTION:
                out.append({"group": "startup", "up_s": up, "shutdown": ("linear", 1.0), "level": level, "contact": "faces", "orientation": "vertical_down",
                            "psi0": 0.0, "restitution": 0.3, "aero": "nominal", "folded": "cosine_fade", "spring": spring, "theta0_deg": th0})
    for bound in ("low", "high"):                          # aerodynamic bounds, folded laws
        for folded in ("zero", "held"):
            for sd in (("linear", 1.0), ("linear", 10.0), ("coast", 2.0)):
                out.append({"group": "aero", "up_s": 1.0, "shutdown": sd, "level": "mid", "contact": "faces", "orientation": "vertical_down", "psi0": 0.0,
                            "restitution": 0.3, "aero": bound, "folded": folded, "spring": spring, "theta0_deg": 95.0})
    for ms in (0.85, 1.15):                                # density / unequal blade bounds
        for level in ("low", "high"):
            out.append({"group": "unequal", "up_s": 1.0, "shutdown": ("linear", 1.0), "level": level, "contact": "faces", "orientation": "horizontal",
                        "psi0": 0.0, "restitution": 0.3, "aero": "nominal", "folded": "cosine_fade", "spring": spring, "theta0_deg": 95.0, "mass_scale": ms})
    for i, c in enumerate(out):
        c["id"] = f"{set_name}:{i:05d}"
    return out


def run_one(case):
    inp = m13.load_inputs()
    hist, phases = history(case["up_s"], tuple(case["shutdown"]))
    model = m13.model_of(inp, case["level"], case["contact"], case["orientation"], aero=case["aero"], folded=case["folded"],
                         spring=spring_of(case["spring"]), psi0=case["psi0"], restitution=case["restitution"], mass_scale=case.get("mass_scale", 1.0),
                         friction_scale=case.get("friction_scale", 1.0))
    return evaluate(model, hist, phases, case, gravity_in_plane=case["orientation"] == "horizontal")


def mechanism(row):
    """The dominant cause of a failed shutdown, from the run's events and its state at rest (torque evidence), in a fixed
    order: numerical non-resolution; a failure before the shutdown (deployment or holding) or of the redeployment after it;
    late arrival (settled folded after the motor stop). A blade that did not settle folded: adverse gravity if it is still
    swinging at the end of the dwell (at rest only gravity can drive it); insufficient inertial closing action if it never
    left the open stop. If it reached the folded stop, its last departure from it decides: a bounce (an impact not captured)
    is rebound; being pulled off a seat is insufficient inertial closing action while the rotor still turned and adverse
    gravity after the motor stop. A blade that never reached the folded stop is judged by when it last came to rest: back on
    the open stop while the rotor turned, insufficient inertial closing action, after the stop adverse gravity; stuck short
    while the rotor turned, premature stiction; stuck after the stop with gravity folding it, static friction; with gravity
    opening it, adverse gravity when that moment exceeds the kinetic friction torque at rest (gravity did most of the
    stopping), otherwise insufficient inertial closing action. Interference is not modelled (the stops are the only
    contacts)."""
    if row["solver_status"] != "resolved" or not row.get("energy_check_passed"):
        return "numerical non-resolution"
    reasons = row.get("failure_reason") or ""
    if row["requirement"].startswith("PASS"):
        return "pass"
    if row["requirement"] == "UNRESOLVED":
        return "within the numerical tolerance of the stop"
    if "deployed" in reasons.replace("not deployed again", "") or "left the open stop" in reasons:
        return "deployment or holding failure"
    if "not deployed again after the restart" in reasons:
        return "no redeployment after the restart"
    if row.get("settled_closure_s") is not None:
        return "late arrival"
    rest = row["rest_state"]
    if rest == "free":
        return "adverse gravity"
    if rest == "seated_open" and not row.get("released_after_shutdown"):
        return "insufficient inertial closing action"
    stop = row.get("motor_stop_s")
    if row.get("left_folded_by") == "rebound":
        return "rebound"
    if row.get("left_folded_by") in ("unseat", "zero-speed departure"):   # off the stop at zero speed: the load beat the capacity
        return "insufficient inertial closing action" if (stop is None or row["left_folded_s"] <= stop) else "adverse gravity"
    if rest not in ("seated_open", "stuck"):
        return "unclassified"
    last = row.get("last_reseat_open_s") if rest == "seated_open" else row.get("last_stick_s")
    turning = stop is None or (last is not None and last <= stop)
    if rest == "seated_open":
        return "insufficient inertial closing action" if turning else "adverse gravity"
    if turning:
        return "premature stiction"
    g = row.get("rest_gravity_nm") or 0.0
    if g > 0.0:
        return "static friction"
    mu_s, mu_k = row["mu"] if row.get("mu") else m13.FRICTION[row["level"]]   # a case's own pair overrides the level's
    kinetic = (row.get("rest_capacity_nm") or 0.0) * mu_k / mu_s
    return "adverse gravity" if -g > kinetic else "insufficient inertial closing action"


TILTS_DEG = (5.0, 15.0)


def retention(model, mt):
    """At rest at the end of the dwell (Omega = 0): the gravity moment and breakaway capacity [N·m] at the rest angle and
    rotor phase; for a folded blade the retention margin there (capacity minus the opening gravity moment) and under the
    declared perturbations: P1 the rotor turned to any phase (5 deg steps), P2 the installation tilted 5 or 15 deg in any
    of eight directions, each at any phase. A negative margin means gravity alone releases the blade."""
    th, psi = math.radians(mt["rest_angle_deg"]), mt["rest_psi_rad"]
    st = shc.static_torques(model, 0.0, 0.0, th, psi)
    out = {"rest_gravity_nm": st["gravity_nm"], "rest_capacity_nm": st["breakaway_capacity_nm"]}
    if mt["rest_state"] != "seated_folded":
        return out

    def margin(m, p):
        r = shc.static_torques(m, 0.0, 0.0, th, p)
        return r["breakaway_capacity_nm"] - max(0.0, -r["gravity_nm"])
    out["retention_margin_nm"] = margin(model, psi)
    if model.gravity_shaft_frame_m_s2 is None:
        return out
    psis = np.radians(np.arange(0.0, 360.0, 5.0))
    out["retention_margin_any_phase_nm"] = min(margin(model, p) for p in psis)
    g = np.array(model.gravity_shaft_frame_m_s2, dtype=float)
    e1 = np.cross(g, [0.0, 1.0, 0.0] if abs(g[1]) < 0.9 * np.linalg.norm(g) else [1.0, 0.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(g / np.linalg.norm(g), e1)
    for tilt in TILTS_DEG:
        worst = math.inf
        for k in range(8):                                   # tilt gravity by `tilt` about eight horizontal axes
            ax = math.cos(k * math.pi / 4) * e1 + math.sin(k * math.pi / 4) * e2
            gt = shc_rotate(g, ax, math.radians(tilt))
            mt_model = dataclasses.replace(model, gravity_shaft_frame_m_s2=tuple(gt))
            worst = min(worst, min(margin(mt_model, p) for p in psis))
        out[f"retention_margin_tilt{tilt:g}_nm"] = worst
    return out


def shc_rotate(v, axis, angle):
    """Rodrigues rotation of v about a unit axis."""
    a = np.asarray(axis, dtype=float)
    return v * math.cos(angle) + np.cross(a, v) * math.sin(angle) + a * (a @ v) * (1.0 - math.cos(angle))


def judge(row):
    """The requirement from one run's metrics (in place): deployed by the lowest useful speed, held through the useful
    interval, deployed again after a restart, settled folded by the motor stop and still folded at the end of the dwell.
    A definite failure decides first; then a closure time within the event tolerance of the stop, or a rest angle within
    the angle tolerance of the folded stop without contact, is UNRESOLVED (the numerical bracket contains the boundary); a
    run whose energy balance does not close is UNRESOLVED whatever else it shows. Sets requirement, failure_reason and
    mechanism."""
    tol_t, tol_a = m13.TOL["event_time_s"], math.degrees(m13.TOL["angle_rad"])
    reasons, brackets = [], []
    if row.get("deployed_s") is None:
        reasons.append("never deployed")
    elif row["deployed_s"] > row["useful_from_s"] + tol_t:
        reasons.append(f"deployed late: {row['deployed_s'] - row['useful_from_s']:.3f} s after the lowest useful speed")
    if not row.get("held_through_useful"):
        reasons.append("left the open stop during useful operation")
    if row.get("held_after_restart") is False:
        reasons.append("not deployed again after the restart")
    rest = row.get("rest_state", row.get("final_state"))
    late, tmax = row.get("closure_lateness_s"), row.get("theta_max_deg")
    if row.get("settled_closure_s") is None:
        near = (rest != "seated_folded" and tmax is not None and row.get("rest_angle_deg") is not None and row.get("folded_contacts_after_shutdown")
                and abs(tmax - row["rest_angle_deg"]) <= tol_a)
        if near:
            brackets.append(f"rests {tmax - row['rest_angle_deg']:.5f} deg short of the folded stop, within the angle tolerance (contact not decided)")
        else:
            reasons.append("not settled folded at the end of the dwell" if rest != "seated_folded" else "unseated again after closing")
    elif row.get("motor_stop_s") is None:
        reasons.append("closed, but the motor did not stop within the observation")
    elif late is not None and late > tol_t:
        reasons.append(f"closed {late:.3f} s after the motor stopped")
    elif late is not None and late >= -tol_t:
        brackets.append(f"settled closure within the event tolerance of the motor stop ({late * 1e3:+.2f} ms)")
    energy_ok = row.get("energy_check_passed", True)
    if not energy_ok:
        reasons.append("energy check failed")
    row["requirement"] = ("UNRESOLVED" if not energy_ok else "FAIL" if reasons else "UNRESOLVED" if brackets
                          else "PASS_SIMULATION_WITHIN_STATED_ENVELOPE")
    row["failure_reason"] = "; ".join(reasons if reasons else brackets) or None
    row.setdefault("rest_state", rest)
    row["mechanism"] = mechanism(row)
    return row


def judge_functional(row):
    """The owner's functional requirement (2026-12-12), each criterion kept apart (PASS / FAIL / UNRESOLVED): deployed by
    the lowest useful speed (f_deploy), held through useful operation (f_hold), deployed again after a restart where there is
    one (f_restart), the least fold angle from the zero-speed stop through the dwell at or above 90 deg (f_band90; 92, 93, 94
    reported), exact seating at the zero-speed reference (f_exact_zero, reported only), and the energy check. The functional
    result passes when deployment, holding, restart and the 90-degree band pass and the energy balance closes; an energy
    failure (or an unresolved solve) is UNRESOLVED whatever else holds; otherwise a definite failure decides, and an undecided
    band (within the numerical angle tolerance of 90 deg) is UNRESOLVED. A failure is named by its first cause in a fixed order
    (functional_class)."""
    tol = m13.TOL["event_time_s"]
    v = {"f_deploy": "PASS" if row.get("deployed_s") is not None and row["deployed_s"] <= row["useful_from_s"] + tol else "FAIL",
         "f_hold": "PASS" if row.get("held_through_useful") else "FAIL",
         "f_restart": None if row.get("held_after_restart") is None else ("PASS" if row["held_after_restart"] else "FAIL"),
         "f_band90": row.get("band90_verdict") or "UNRESOLVED", "f_exact_zero": row.get("exact_seat_zero_verdict"),
         "f_energy": "PASS" if row.get("energy_check_passed") else "UNRESOLVED"}
    for level in m13.BAND_DEG[1:]:
        v[f"f_band{level:g}"] = row.get(f"band{level:g}_verdict")
    if row.get("solver_status") != "resolved":
        v["f_energy"] = "UNRESOLVED"
    needed = [v["f_deploy"], v["f_hold"], v["f_band90"]] + ([v["f_restart"]] if v["f_restart"] else [])
    row.update(v)
    if v["f_energy"] != "PASS":                                          # an unclosed energy balance is never a pass or a physical failure
        row["functional"] = "UNRESOLVED"
    else:
        row["functional"] = "FAIL" if "FAIL" in needed else "UNRESOLVED" if "UNRESOLVED" in needed else "PASS"
    row["functional_class"] = functional_class(row)
    return row


def functional_class(row):
    """The first cause of a functional failure, in a fixed order: unresolved; startup; ordinary-cut unseat (left the open stop
    during useful operation); then a band failure: did not leave the open stop; short travel (never reached 90 deg); late
    arrival in the band (first reached 90 deg after the zero-speed stop); for a blade that reached the band and left it, the
    event that started the opening motion that took it out (``band90_exit_started_by``) with its evidence: an impact on the
    folded stop that left with a nonzero outgoing speed is rebound beyond the band, one that left at zero speed (restitution 0
    or a captured bounce, the load beyond the stop's static capacity) is a zero-speed departure from the folded stop; a slide
    off the seat after resting on it is later loss of seating, a slip after sticking is later release from stick, a turn back
    before reaching the stop is reversal before the folded stop. When that motion began (relative to the zero-speed stop) and
    the largest opening load at that instant are kept as columns, never as the class; still moving at the dwell's end with no
    recorded start, persistent oscillation; then failed restart (after the dwell)."""
    if row["functional"] == "PASS":
        return "pass"
    if row["functional"] == "UNRESOLVED":
        return "unresolved"
    if row["f_deploy"] == "FAIL":
        return "startup"
    if row["f_hold"] == "FAIL":
        return "ordinary-cut unseat"
    if row.get("f_band90") == "FAIL":
        if row.get("rest_state") == "seated_open" and not row.get("released_after_shutdown"):
            return "did not leave the open stop"
        if (row.get("most_folded_after_shutdown_deg") or 0.0) < m13.BAND_DEG[0]:
            return "short travel"
        entry = row.get("band90_entry_rel_stop_s")
        if entry is not None and entry > 0:
            return "late arrival in the band"
        by = row.get("band90_exit_started_by")
        if by == "impact_folded":                                        # by the outgoing speed the impact left with
            speed = row.get("band90_exit_post_impact_speed_rad_s")
            if speed is None:
                return "left the folded stop (outgoing speed not recorded)"
            return "rebound beyond the band" if speed != 0.0 else "zero-speed departure from the folded stop"
        if by == "unseat_folded":
            return "later loss of seating"
        if by == "release":
            return "later release from stick"
        if by == "reversal":
            return "reversal before the folded stop"
        if row.get("moving_at_dwell_end"):
            return "persistent oscillation"
        return "left the band (cause not recorded)"
    if row["f_restart"] == "FAIL":
        return "failed restart"
    return "other"


def evaluate(model, hist, phases, case, gravity_in_plane=False):
    """Run one speed history and judge it (``judge``): the metrics, the state at rest (gravity moment and breakaway
    capacity at the rest angle and rotor phase), the retention margins of a folded blade, the requirement and the dominant
    mechanism of a failure."""
    w_max = max(abs(v) for v in hist.omegas_rad_s)
    k = case.get("step_scale", 1.0)          # refinement factor on rtol, atol and the step, as skew_hinge_cycle.refinement_check
    max_step = (min(1e-3, 0.9 * (math.pi / 8) / w_max) if gravity_in_plane else 1e-3) * k
    row = {**case, "history": hist.label, "max_step_s": max_step}
    t0 = time.time()
    try:
        res = m13.run(model, hist, math.radians(case["theta0_deg"]), max_step_s=max_step, output_dt_s=max(max_step, 1e-3),
                      rtol=1e-8 * k, atol=1e-10 * k)
    except Exception as exc:                               # a run that does not resolve is UNRESOLVED, never clear
        row.update(solver_status="unresolved", failure_reason=f"{type(exc).__name__}: {exc}", seconds=time.time() - t0,
                   requirement="UNRESOLVED", mechanism="numerical non-resolution", functional="UNRESOLVED", functional_class="unresolved",
                   f_energy="UNRESOLVED")
        return row
    mt = m13.metrics(res, phases)
    row.update(solver_status="resolved", seconds=time.time() - t0, **mt)
    row.update(retention(model, mt))
    row["energy_check_passed"] = mt["energy_relative_residual"] <= ENERGY_LIMIT
    row["useful_from_s"] = phases["useful_from_s"]
    judge(row)
    return judge_functional(row)


def main(argv):
    set_name = argv[0]
    workers = int(argv[argv.index("--workers") + 1]) if "--workers" in argv else 6
    todo = cases(set_name)
    out = m13.PRIV / f"cycle_{set_name.replace(':', '_')}.jsonl"
    t0 = time.time()
    with ProcessPoolExecutor(max_workers=workers) as pool, out.open("w", encoding="utf-8") as f:
        for i, row in enumerate(pool.map(run_one, todo, chunksize=4)):
            f.write(json.dumps(row, default=float) + "\n")
            if (i + 1) % 100 == 0:
                print(f"{i + 1}/{len(todo)} runs, {time.time() - t0:.0f} s", flush=True)
    print("written", out, len(todo), "runs", f"{time.time() - t0:.0f} s")


if __name__ == "__main__":
    main(sys.argv[1:])
