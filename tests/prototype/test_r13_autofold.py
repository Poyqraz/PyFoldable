"""R13 fold-cycle tools (``reports/prototype_13in_20261118/r13_autofold_20261211/tools``): the declared speed histories,
the motor-stop time and the timing metrics, on synthetic inputs only (the R13B inputs are owner-private)."""
import math
from pathlib import Path

import numpy as np
import pytest

from pyfoldable.dynamics import skew_hinge_cycle as shc

TOOLS = Path(__file__).resolve().parents[2] / "reports/prototype_13in_20261118/r13_autofold_20261211/tools"


@pytest.fixture()
def tools(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import cycle13
    import model13
    return model13, cycle13


def test_the_motor_counts_as_stopped_below_one_rpm_and_only_for_good(tools):
    m13, _ = tools
    w = 100.0 * shc.RPM
    h = shc.SpeedHistory((0.0, 1.0, 2.0, 3.0, 4.0, 5.0), (0.0, w, 0.0, w, 0.0, 0.0))     # a stop, a restart, the final stop
    t = m13.motor_stop_time(h, 0.5)
    assert t == pytest.approx(4.0 - 1.0 / 100.0)                     # 1 rpm is reached 1/100 of the last ramp before rest
    assert m13.motor_stop_time(h, 4.5) == pytest.approx(4.5)          # already at rest
    assert m13.motor_stop_time(shc.SpeedHistory((0.0, 1.0), (w, w)), 0.0) is None


def test_the_coast_down_falls_monotonically_to_rest_and_the_cycle_states_its_phases(tools):
    _, c13 = tools
    ts, ws = c13.coast_knots(314.0, 2.0, 5.0)
    assert ts[0] == 5.0 and ws[0] == pytest.approx(314.0) and ws[-1] == 0.0
    assert all(b > a for a, b in zip(ts, ts[1:])) and all(b < a for a, b in zip(ws, ws[1:]))
    assert ws[-2] == pytest.approx(0.05 * 314.0)                       # quadratic drag to 5 %, then friction to rest
    hist, phases = c13.history(1.0, ("linear", 0.3))
    assert phases["useful_from_s"] == pytest.approx(c13.N_MIN / c13.N_OP)
    assert phases["shutdown_from_s"] == pytest.approx(1.0 + 1.5 + 2 * 0.3)
    assert hist.omegas_rad_s[-1] == 0.0 and hist.times_s[-1] - hist.times_s[-2] == pytest.approx(c13.REST_S)
    assert max(hist.omegas_rad_s) == pytest.approx(c13.N_OP * shc.RPM)


def _blade():
    """A light outer blade on a pin parallel to the shaft at 0.1 m, its centre of mass 0.03 m out and 3 deg to the fold side
    of the radial line (−x: a positive fold turns +y toward −x), so the centrifugal force seats it on the open stop."""
    P = np.array([0.0, 0.1, 0.0])
    c = P + 0.03 * np.array([-math.sin(math.radians(3.0)), math.cos(math.radians(3.0)), 0.0])
    return shc.OuterBlade(0.003, tuple(c), tuple(map(tuple, 2e-7 * np.eye(3))), tuple(P), (0.0, 0.0, 1.0), math.radians(95.0))


def test_the_metrics_measure_closure_against_the_motor_stop_from_the_events(tools):
    m13, c13 = tools
    blade = _blade()
    spring = shc.ReturnSpring(0.002, 1.0)
    model = shc.HingeModel(blade, friction=shc.HingeFriction(0.2, 0.15, 0.002, 0.004), spring=spring)
    w = 2000 * shc.RPM
    hist = shc.SpeedHistory((0.0, 0.5, 1.5, 3.5, 5.5), (0.0, w, w, 0.0, 0.0))
    phases = {"useful_from_s": 0.4, "shutdown_from_s": 1.5}
    res = m13.run(model, hist, math.radians(95.0))
    mt = m13.metrics(res, phases)
    ev = res["events"]
    seat_folded = [e["t_s"] for e in ev if e["kind"] == "seat_folded" and e["t_s"] >= 1.5]
    assert mt["settled_closure_s"] == pytest.approx(seat_folded[-1]) and mt["remains_folded"]
    assert mt["motor_stop_s"] == pytest.approx(m13.motor_stop_time(hist, 1.5))
    assert mt["closure_lateness_s"] == pytest.approx(mt["settled_closure_s"] - mt["motor_stop_s"])
    release = next(e for e in ev if e["kind"] in ("unseat_open", "release") and e["t_s"] >= 1.5)
    assert mt["release_rpm"] == pytest.approx(release["omega_rad_s"] / shc.RPM)
    assert mt["deployed_s"] is not None and mt["held_through_useful"] is True
    # holding margin: capacity minus the folding load over the useful interval, from the run's own series
    s = res["series"]
    window = (s["t_s"] >= 0.4) & (s["t_s"] <= 1.5)
    assert mt["holding_margin_min_nm"] == pytest.approx(float((s["friction_static_capacity_nm"] - s["net_non_friction_nm"])[window].min()))


def test_a_run_whose_energy_balance_does_not_close_is_unresolved_not_a_failure(tools, monkeypatch):
    m13, c13 = tools
    good = {"deployed_s": 0.1, "deployed_rpm": 500.0, "held_through_useful": True, "settled_closure_s": 5.0, "closure_lateness_s": -0.1,
            "motor_stop_s": 5.1, "final_state": "seated_folded", "rest_state": "seated_folded", "energy_relative_residual": 1e-9}
    monkeypatch.setattr(m13, "load_inputs", lambda: {})
    monkeypatch.setattr(m13, "model_of", lambda *a, **k: None)
    monkeypatch.setattr(m13, "run", lambda *a, **k: {})
    monkeypatch.setattr(c13, "retention", lambda model, mt: {})
    case = {**c13.cases("baseline")[0], "spring": None}
    monkeypatch.setattr(m13, "metrics", lambda res, phases: dict(good))
    assert c13.run_one(case)["requirement"] == "PASS_SIMULATION_WITHIN_STATED_ENVELOPE"
    monkeypatch.setattr(m13, "metrics", lambda res, phases: {**good, "energy_relative_residual": 2e-6})
    row = c13.run_one(case)
    assert row["requirement"] == "UNRESOLVED" and "energy check failed" in row["failure_reason"]
    monkeypatch.setattr(m13, "metrics", lambda res, phases: {**good, "closure_lateness_s": 0.2})
    assert c13.run_one(case)["requirement"] == "FAIL"


def _fake_run(states, times, events, net=None):
    """A run_cycle-shaped result on a given state series (synthetic: no simulation)."""
    t = np.asarray(times, dtype=float)
    z = np.zeros_like(t)
    return {"events": events, "series": {"t_s": t, "state": np.asarray(states), "friction_static_capacity_nm": z + 1.0,
                                         "net_non_friction_nm": z if net is None else net, "shaft_torque_nm": z, "aero_shaft_torque_nm": z,
                                         "theta_rad": np.where(np.asarray(states) == shc.SEATED_FOLDED, 1.0, 0.0), "psi_rad": z + 0.5},
            "_theta_max": 1.0,
            "summary": {"final_state": "seated_folded", "final_angle_rad": 1.0, "impact_energy_peak_j": 0.0, "event_counts": {},
                        "shaft_torque_peak_nm": 0.0},
            "checks": {"energy": {"relative_residual": 0.0}}, "_history": shc.SpeedHistory((0.0, 10.0), (0.0, 0.0))}


def test_holding_counts_an_unseat_between_samples_and_requires_redeployment_after_a_restart(tools):
    m13, _ = tools
    t = np.linspace(0.0, 10.0, 101)
    seated = np.full(t.size, shc.SEATED_OPEN)
    ev = [{"kind": "seat_open", "t_s": 0.2, "omega_rad_s": 50.0}]
    phases = {"useful_from_s": 1.0, "shutdown_from_s": 5.0}
    assert m13.metrics(_fake_run(seated, t, ev), phases)["held_through_useful"] is True
    blip = ev + [{"kind": "unseat_open", "t_s": 2.03, "omega_rad_s": 300.0}, {"kind": "seat_open", "t_s": 2.06, "omega_rad_s": 300.0}]
    mt = m13.metrics(_fake_run(seated, t, blip), phases)                # every sample seated, yet it left the stop in between
    assert mt["held_through_useful"] is False and mt["unseated_in_useful"] == 1
    states = seated.copy()
    states[(t > 6.0) & (t < 9.0)] = shc.SEATED_FOLDED    # folded during the interruption and never deployed again
    restart = {**phases, "restart_useful_from_s": 7.0, "restart_useful_to_s": 8.0}
    assert m13.metrics(_fake_run(states, t, ev), restart)["held_after_restart"] is False
    assert m13.metrics(_fake_run(seated, t, ev), restart)["held_after_restart"] is True


def test_the_restart_history_marks_its_second_useful_interval(tools):
    _, c13 = tools
    hist, ph = c13.history(1.0, ("restart", 1.0))
    r0, r1 = ph["restart_useful_from_s"], ph["restart_useful_to_s"]
    w = np.interp([r0 - 1e-6, r0, r1], hist.times_s, hist.omegas_rad_s)
    assert w[1] == pytest.approx(c13.N_MIN * c13.RPM) and w[0] < w[1] and w[2] == pytest.approx(c13.N_OP * c13.RPM)


def test_the_boundary_and_friction_searches_count_only_runs_whose_energy_balance_closed(tools, monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import boundary13
    import friction13
    ok = {"solver_status": "resolved", "energy_check_passed": True, "settled_closure_s": 5.0, "closure_lateness_s": -0.1, "failure_reason": None}
    assert boundary13.closes(ok) and boundary13.before_shutdown_ok(ok) and friction13.deploys_and_holds(ok)
    bad = {**ok, "energy_check_passed": False}
    assert not boundary13.closes(bad) and not boundary13.before_shutdown_ok(bad) and not friction13.deploys_and_holds(bad)
    assert not friction13.deploys_and_holds({**ok, "failure_reason": "left the open stop during useful operation"})


def test_the_torsion_spring_sizing_follows_the_standard_formulas(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import spring_part13 as sp
    s = sp.design(1.5, 0.015, d=0.3, D=7.0, leg_a=1.0, leg_b=20.0)
    k_rad = 0.015 * 180.0 / math.pi
    n_total = sp.E * 0.3 ** 4 / (64.0 * 7.0 * k_rad)                  # rate of a torsion spring, legs as (L1 + L2)/(3 pi D) coils
    assert s["active_coils"] + 21.0 / (3.0 * math.pi * 7.0) == pytest.approx(n_total)
    c = 7.0 / 0.3
    kb = (4 * c * c - c - 1) / (4 * c * (c - 1))
    assert s["torque_open_nmm"] == pytest.approx(1.5 + 0.015 * 95.0)
    assert s["stress_open_mpa"] == pytest.approx(kb * 32.0 * s["torque_open_nmm"] / (math.pi * 0.3 ** 3))
    assert s["mean_diameter_at_open_mm"] == pytest.approx(7.0 * s["active_coils"] / (s["active_coils"] + (100.0 + 95.0) / 360.0))
    assert s["torque_band_folded_nmm"] == pytest.approx([1.5 * 0.9 - 0.15, 1.5 * 1.1 + 0.15])


def test_mass_properties_of_a_mesh_and_dalembert_loads_on_simple_bodies(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import bodies13
    v = np.array([[x, y, z] for x in (0.0, 2.0) for y in (0.0, 2.0) for z in (0.0, 2.0)])
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]     # outward, a 2 mm cube
    tris = np.array([[v[q[0]], v[q[i]], v[q[i + 1]]] for q in quads for i in (1, 2)])
    vol, cg, I = bodies13.mesh_props(tris, 8.0)
    assert vol == pytest.approx(8.0) and np.allclose(cg, 1.0)
    assert np.allclose(I, 8.0 * (4.0 + 4.0) / 12.0 * np.eye(3))      # m (a² + a²) / 12 about each axis
    F, M = bodies13.dalembert(2.0, np.array([0.0, 100.0, 0.0]), np.zeros((3, 3)), 50.0, np.zeros(3))
    # a point mass 0.1 m out on +y under +50 rad/s² about z accelerates toward -x: the inertial force points to +x
    assert np.allclose(F, [2e-3 * 50.0 * 0.1, 0.0, 0.0]) and M[2] == pytest.approx(-100.0 * F[0])
    _, M = bodies13.dalembert(1.0, np.zeros(3), np.diag([0.0, 0.0, 1e6]), 2.0, np.zeros(3))
    assert M[2] == pytest.approx(-1e6 * 2.0 * 1e-6)                  # −I alpha (g·mm² · rad/s² -> N·mm)


def _judged(m13, c13, monkeypatch, **over):
    """run_one on synthetic metrics: everything passes unless ``over`` says otherwise."""
    good = {"deployed_s": 0.1, "deployed_rpm": 500.0, "held_through_useful": True, "settled_closure_s": 5.0, "closure_lateness_s": -0.1,
            "motor_stop_s": 5.1, "final_state": "seated_folded", "rest_state": "seated_folded", "rest_angle_deg": 95.0, "theta_max_deg": 95.0,
            "energy_relative_residual": 1e-9}
    monkeypatch.setattr(m13, "load_inputs", lambda: {})
    monkeypatch.setattr(m13, "model_of", lambda *a, **k: None)
    monkeypatch.setattr(m13, "run", lambda *a, **k: {})
    monkeypatch.setattr(c13, "retention", lambda model, mt: {})
    monkeypatch.setattr(m13, "metrics", lambda res, phases: {**good, **over})
    return c13.run_one({**c13.cases("baseline")[0], "spring": None})


def test_a_closure_whose_time_bracket_crosses_the_motor_stop_is_unresolved_and_a_late_one_fails(tools, monkeypatch):
    m13, c13 = tools
    tol = m13.TOL["event_time_s"]
    for late in (-0.5 * tol, 0.0, 0.5 * tol):                         # the event bracket contains the stop: not decided
        row = _judged(m13, c13, monkeypatch, closure_lateness_s=late)
        assert row["requirement"] == "UNRESOLVED" and "within the event tolerance of the motor stop" in row["failure_reason"]
    row = _judged(m13, c13, monkeypatch, closure_lateness_s=2.0 * tol)
    assert row["requirement"] == "FAIL" and row["mechanism"] == "late arrival"
    assert _judged(m13, c13, monkeypatch, closure_lateness_s=-2.0 * tol)["requirement"] == "PASS_SIMULATION_WITHIN_STATED_ENVELOPE"
    # a definite failure elsewhere decides even when the closure time is bracketed
    row = _judged(m13, c13, monkeypatch, closure_lateness_s=0.0, held_through_useful=False)
    assert row["requirement"] == "FAIL" and row["mechanism"] == "deployment or holding failure"


def test_each_failed_shutdown_gets_one_dominant_mechanism_from_its_events_and_rest_torques(tools):
    _, c13 = tools
    base = {"solver_status": "resolved", "energy_check_passed": True, "requirement": "FAIL", "failure_reason": "not settled folded",
            "settled_closure_s": None, "rest_state": "stuck", "released_after_shutdown": True, "left_folded_by": None, "left_folded_s": None,
            "motor_stop_s": 5.0, "last_stick_s": 6.0, "last_reseat_open_s": None, "rest_gravity_nm": -1e-4, "rest_capacity_nm": 1.2e-4,
            "level": "low"}                                       # kinetic capacity at rest 1.2e-4 x 0.15 / 0.20 = 0.9e-4
    m = c13.mechanism
    assert m({**base, "solver_status": "unresolved"}) == "numerical non-resolution"
    assert m({**base, "energy_check_passed": False}) == "numerical non-resolution"
    assert m({**base, "requirement": "PASS_SIMULATION_WITHIN_STATED_ENVELOPE"}) == "pass"
    assert m({**base, "requirement": "UNRESOLVED"}) == "within the numerical tolerance of the stop"
    assert m({**base, "settled_closure_s": 5.2, "failure_reason": "closed 0.2 s after the motor stopped"}) == "late arrival"
    assert m({**base, "rest_state": "seated_open", "released_after_shutdown": False}) == "insufficient inertial closing action"
    assert m({**base, "rest_state": "free"}) == "adverse gravity"                   # still swinging at rest: only gravity drives it
    assert m({**base, "left_folded_by": "rebound", "left_folded_s": 4.5}) == "rebound"            # bounced off the folded stop
    pulled = {**base, "rest_state": "seated_open", "left_folded_by": "unseat", "last_stick_s": None}
    assert m({**pulled, "left_folded_s": 4.5, "last_reseat_open_s": 4.7}) == "insufficient inertial closing action"
    assert m({**pulled, "left_folded_s": 5.5, "last_reseat_open_s": 5.8}) == "adverse gravity"    # pulled off at rest: gravity
    back_open = {**base, "rest_state": "seated_open", "last_stick_s": None}       # never reached the folded stop
    assert m({**back_open, "last_reseat_open_s": 4.0}) == "insufficient inertial closing action"
    assert m({**back_open, "last_reseat_open_s": 6.0}) == "adverse gravity"
    assert m({**base, "last_stick_s": 4.0}) == "premature stiction"
    assert m(base) == "adverse gravity"                    # stuck at rest, gravity opening by more than the kinetic friction
    assert m({**base, "rest_gravity_nm": -0.8e-4}) == "insufficient inertial closing action"     # friction alone stops it there
    assert m({**base, "rest_gravity_nm": 1e-4}) == "static friction"                              # stuck at rest, gravity folding
    assert m({**base, "failure_reason": "not deployed again after the restart"}) == "no redeployment after the restart"
    assert m({**base, "failure_reason": "left the open stop during useful operation"}) == "deployment or holding failure"


def test_the_metrics_tell_a_rebound_off_the_folded_stop_from_a_capture_and_an_open_stop_impact(tools):
    m13, _ = tools
    t = np.linspace(0.0, 10.0, 1001)
    states = np.full(t.size, shc.SEATED_OPEN)
    states[(t >= 5.5) & (t < 5.8)] = shc.SEATED_FOLDED
    states[t >= 6.8] = shc.STUCK
    hist = shc.SpeedHistory((0.0, 1.0, 5.0, 6.0, 10.0), (0.0, 100.0, 100.0, 0.0, 0.0))
    seat = [{"kind": "seat_open", "t_s": 0.2, "omega_rad_s": 50.0}, {"kind": "unseat_open", "t_s": 5.1, "omega_rad_s": 90.0}]
    captured = [{"kind": "impact_folded", "t_s": 5.5, "omega_rad_s": 50.0, "restitution": 0.1},
                {"kind": "seat_folded", "t_s": 5.5, "omega_rad_s": 50.0}, {"kind": "unseat_folded", "t_s": 5.8, "omega_rad_s": 20.0}]
    bounced = [{"kind": "impact_folded", "t_s": 6.2, "omega_rad_s": 0.0, "restitution": 0.1},
               {"kind": "impact_open", "t_s": 6.5, "omega_rad_s": 0.0, "restitution": 0.1}, {"kind": "stick", "t_s": 6.8, "omega_rad_s": 0.0}]
    phases = {"useful_from_s": 1.0, "shutdown_from_s": 5.0}
    res = _fake_run(states, t, seat + captured + bounced)
    res["summary"]["final_state"], res["_history"] = "stuck", hist
    mt = m13.metrics(res, phases)
    assert mt["folded_contacts_after_shutdown"] == 2 and mt["folded_rebounds_after_shutdown"] == 1
    assert mt["rebounds_after_shutdown"] == 2                        # the open-stop bounce is a rebound, not off the folded stop
    assert mt["left_folded_by"] == "rebound" and mt["left_folded_s"] == pytest.approx(6.2)
    res = _fake_run(states, t, seat + captured + bounced[1:])
    res["summary"]["final_state"], res["_history"] = "stuck", hist
    mt = m13.metrics(res, phases)
    assert mt["left_folded_by"] == "unseat" and mt["left_folded_s"] == pytest.approx(5.8) and mt["folded_rebounds_after_shutdown"] == 0
    # a run that starts seated on the open stop is deployed from its start, whatever events follow
    res = _fake_run(np.full(t.size, shc.SEATED_OPEN), t, [{"kind": "seat_open", "t_s": 3.0, "omega_rad_s": 50.0}])
    assert m13.metrics(res, phases)["deployed_s"] == 0.0


def test_a_rest_within_the_angle_tolerance_of_the_folded_stop_is_unresolved_and_a_stop_never_reached_fails(tools, monkeypatch):
    m13, c13 = tools
    near = 95.0 - 0.5 * math.degrees(m13.TOL["angle_rad"])
    short = {"settled_closure_s": None, "closure_lateness_s": None, "rest_state": "stuck", "folded_contacts_after_shutdown": 1}
    row = _judged(m13, c13, monkeypatch, **short, rest_angle_deg=near)
    assert row["requirement"] == "UNRESOLVED" and "angle tolerance" in row["failure_reason"]
    row = _judged(m13, c13, monkeypatch, **short, rest_angle_deg=94.0)
    assert row["requirement"] == "FAIL" and "not settled folded" in row["failure_reason"]
    row = _judged(m13, c13, monkeypatch, motor_stop_s=None)                     # closed, but the shaft never reached rest
    assert row["requirement"] == "FAIL" and "did not stop" in row["failure_reason"]


def test_closure_and_rest_are_judged_at_the_end_of_the_dwell_and_redeployment_after_it(tools):
    m13, _ = tools
    t = np.linspace(0.0, 10.0, 1001)
    states = np.full(t.size, shc.SEATED_OPEN)
    states[(t >= 5.5) & (t < 8.05)] = shc.SEATED_FOLDED             # folded at 5.5 s, held through the dwell, redeployed after 8 s
    ev = [{"kind": "seat_open", "t_s": 0.2, "omega_rad_s": 50.0}, {"kind": "unseat_open", "t_s": 5.1, "omega_rad_s": 10.0},
          {"kind": "impact_folded", "t_s": 5.5, "omega_rad_s": 2.0}, {"kind": "seat_folded", "t_s": 5.5, "omega_rad_s": 2.0},
          {"kind": "unseat_folded", "t_s": 8.05, "omega_rad_s": 5.0}, {"kind": "seat_open", "t_s": 8.1, "omega_rad_s": 60.0}]
    res = _fake_run(states, t, ev)
    res["summary"]["final_state"] = "seated_open"
    res["_history"] = shc.SpeedHistory((0.0, 1.0, 5.0, 6.0, 8.0, 9.0, 10.0), (0.0, 100.0, 100.0, 0.0, 0.0, 100.0, 100.0))
    phases = {"useful_from_s": 1.0, "shutdown_from_s": 5.0, "observation_end_s": 8.0, "restart_useful_from_s": 8.5, "restart_useful_to_s": 10.0}
    mt = m13.metrics(res, phases)
    assert mt["rest_state"] == "seated_folded" and mt["settled_closure_s"] == pytest.approx(5.5)
    assert mt["motor_stop_s"] == pytest.approx(6.0 - shc.RPM / 100.0)  # 1 rpm on the final ramp, the later restart notwithstanding
    assert mt["closure_lateness_s"] == pytest.approx(5.5 - mt["motor_stop_s"]) and mt["closure_lateness_s"] < 0
    assert mt["reached_folded_before_stop"] is True and mt["released_after_shutdown"] is True
    assert mt["folded_contacts_after_shutdown"] == 1 and mt["held_after_restart"] is True
    assert mt["rest_angle_deg"] == pytest.approx(math.degrees(1.0)) and mt["rest_psi_rad"] == pytest.approx(0.5)
    late = {**phases, "observation_end_s": 5.2}                      # observed before it folded: not closed
    assert m13.metrics(res, late)["settled_closure_s"] is None and m13.metrics(res, late)["rest_state"] == "seated_open"


@pytest.fixture()
def gravity(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import gravity13
    return gravity13


def _tilted(tilt_deg=20.0):
    """A synthetic hinge (deliberately unlike the R13B one): pin 0.08 m out on +y, axis tilted from the shaft toward +x,
    centre of mass 25 mm outboard, 5 g."""
    s, c = math.sin(math.radians(tilt_deg)), math.cos(math.radians(tilt_deg))
    P = np.array([0.0, 0.08, 0.0])
    return 0.005, P + np.array([0.0, 0.025, 0.0]), P, np.array([s, 0.0, c])


def test_gravity_at_rest_follows_the_potential_energy_and_reverses_with_the_shaft(gravity):
    m, c0, P, a = _tilted()
    up, down = gravity.gravity_rotor(0.0, 0.0), gravity.gravity_rotor(180.0, 0.0)
    assert np.allclose(up, [0.0, 0.0, -shc.G0]) and np.allclose(down, [0.0, 0.0, shc.G0], atol=1e-12)
    tau, U = gravity.curves(m, c0, P, a, up)
    dU = np.gradient(U, gravity.THETAS)
    assert np.allclose(tau[1:-1], -dU[1:-1], atol=2e-4 * np.abs(tau).max())       # tau = -dU/dtheta (N·mm, central differences)
    # a fold about an axis leaning toward +x lifts the centre of mass by m g s r sin(theta): gravity opposes the fold to 90 deg
    k = int(np.argmin(np.abs(np.degrees(gravity.THETAS) - 90.0)))
    assert U[k] - U[0] == pytest.approx(m * shc.G0 * math.sin(math.radians(20.0)) * 0.025 * 1e3, rel=1e-9)
    assert (tau[:k] < 0).all()
    tau_d, _ = gravity.curves(m, c0, P, a, down)
    assert np.allclose(tau_d, -tau)                                                  # thrust down: every sign reverses


def test_the_second_blade_sees_the_first_blades_gravity_turned_half_a_turn(gravity):
    m, c0, P, a = _tilted()
    for psi in (0.0, 37.0, 90.0, 211.0):
        g1, g2 = gravity.gravity_rotor(90.0, psi), gravity.gravity_rotor(90.0, psi + 180.0)
        assert np.allclose(g2[:2], -g1[:2]) and g2[2] == pytest.approx(g1[2])
        t1, _ = gravity.curves(m, c0, P, a, g1)
        t2, _ = gravity.curves(m, c0, P, a, g2)
        assert np.allclose(t2, -t1, atol=1e-12)                     # horizontal shaft: equal and opposite at equal angles
        v1, _ = gravity.curves(m, c0, P, a, gravity.gravity_rotor(0.0, psi))
        v2, _ = gravity.curves(m, c0, P, a, gravity.gravity_rotor(0.0, psi + 180.0))
        assert np.allclose(v1, v2)                                   # vertical shaft: identical
    # the dynamics module turns gravity with the rotor phase the same way
    blade = shc.OuterBlade(m, tuple(c0), tuple(map(tuple, 2e-7 * np.eye(3))), tuple(P), tuple(a), math.radians(95.0))
    model = shc.HingeModel(blade, friction=shc.HingeFriction(0.2, 0.15, 0.002, 0.004), gravity_shaft_frame_m_s2=(-shc.G0, 0.0, 0.0))
    for th in (0.0, 0.7, 1.6):
        g1 = shc.static_torques(model, 0.0, 0.0, th, math.radians(37.0))["gravity_nm"]
        g2 = shc.static_torques(model, 0.0, 0.0, th, math.radians(217.0))["gravity_nm"]
        ref, _ = gravity.curves(m, c0, P, a, gravity.gravity_rotor(90.0, 37.0))
        assert g2 == pytest.approx(-g1) and g1 * 1e3 == pytest.approx(np.interp(th, gravity.THETAS, ref), rel=2e-3, abs=1e-9)


def test_friction_opposes_the_relative_motion_through_every_reversal(gravity):
    """A blade at rest on a horizontal shaft swings about its gravity minimum (45 deg) and reverses; the friction torque
    always opposes the relative angular velocity and the run ends stuck or seated."""
    P = np.array([0.0, 0.1, 0.0])
    blade = shc.OuterBlade(0.003, tuple(P + [0.0, 0.03, 0.0]), tuple(map(tuple, 2e-7 * np.eye(3))), tuple(P), (0.0, 0.0, 1.0), math.radians(95.0))
    # pin friction radius 10 mm: the swing decays by about 0.1 rad per half period and ends within the 3 s run
    model = shc.HingeModel(blade, friction=shc.HingeFriction(0.2, 0.15, 0.01, 0.004), gravity_shaft_frame_m_s2=(-shc.G0, 0.0, 0.0),
                           psi0_rad=math.radians(45.0))
    res = shc.run_cycle(model, shc.SpeedHistory((0.0, 3.0), (0.0, 0.0)), math.radians(10.0))
    s = res["series"]
    free = s["state"] == shc.FREE
    assert free.any() and (s["torque_friction_nm"][free] * s["theta_dot_rad_s"][free] <= 1e-12).all()
    assert sum(1 for e in res["events"] if e["kind"] == "reversal") >= 1
    assert res["summary"]["final_state"] in ("stuck", "seated_open", "seated_folded")
    assert res["checks"]["energy"]["relative_residual"] < 1e-6


@pytest.fixture()
def stops(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import stops13
    return stops13


def test_the_stop_law_brakes_in_proportion_to_speed_and_only_drag_brings_the_shaft_to_rest(stops):
    I, q_ref, q_b = 2.6e-4, 0.04, 3e-3
    b = I / 0.2
    ts, ws, t_end = stops.decel(314.0, 0.0, I, q_ref, q_b, b, 10.0)
    assert ts[0] == 10.0 and ws[0] == pytest.approx(314.0) and ws[-1] == 0.0 and ts[-1] == pytest.approx(10.0 + t_end)
    assert all(y > x for x, y in zip(ts, ts[1:])) and all(y < x for x, y in zip(ws, ws[1:]))      # continuous, no speed jump
    A = q_ref / (3000.0 * shc.RPM) ** 2
    last = (ws[-2] - ws[-1]) / (ts[-1] - ts[-2])                     # mean deceleration over the final knot interval
    assert last <= (A * ws[-2] ** 2 + q_b + b * ws[-2]) / I * 1.000001 and last >= q_b / I * 0.999999
    with pytest.raises(ValueError, match="bearing drag"):            # brake and aerodynamic drag both vanish at rest
        stops.decel(314.0, 0.0, I, q_ref, 0.0, b, 0.0)
    ts, ws, _ = stops.decel(314.0, 157.0, I, q_ref, 0.0, b, 0.0)      # a throttle reduction ends at a speed, drag or not
    assert ws[-1] == pytest.approx(157.0)


@pytest.fixture()
def ledger(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import ledger13
    return ledger13


def _row(i, req="PASS_SIMULATION_WITHIN_STATED_ENVELOPE", **over):
    r = {"id": f"x:{i}", "pair_id": f"p{i // 2}", "blade": "1" if i % 2 == 0 else "2", "solver_status": "resolved", "energy_check_passed": True,
         "requirement": req, "deployed_s": 0.1, "failure_reason": None, "held_through_useful": True, "unseated_in_useful": 0,
         "reached_folded_before_stop": True, "settled_closure_s": 5.0, "closure_lateness_s": -0.1, "rest_state": "seated_folded",
         "held_after_restart": True, "mechanism": "pass" if req.startswith("PASS") else "rebound", "within_5deg_lateness_s": -0.09,
         "folded_contacts_after_shutdown": 1}
    r.update(over)
    return r


def test_the_ledger_keeps_unresolved_runs_out_of_the_pass_and_fail_counts_with_separate_denominators(ledger):
    rows = [_row(0), _row(1), _row(2, "FAIL", rest_state="stuck", settled_closure_s=None, closure_lateness_s=None, reached_folded_before_stop=False,
                 within_5deg_lateness_s=None, folded_contacts_after_shutdown=0, mechanism="premature stiction"),
            _row(3, "UNRESOLVED", energy_check_passed=False, mechanism="numerical non-resolution"),
            _row(4, "FAIL", held_through_useful=False, unseated_in_useful=2, mechanism="deployment or holding failure"),
            _row(5, "FAIL", closure_lateness_s=0.3, mechanism="late arrival", within_5deg_lateness_s=-0.02),
            _row(6, "FAIL", rest_state="stuck", settled_closure_s=None, closure_lateness_s=None, folded_contacts_after_shutdown=2,
                 within_5deg_lateness_s=None, mechanism="rebound")]       # reached the folded stop, bounced off, stuck short
    L = ledger.ledger(rows)
    assert L["runs"] == 7 and L["unresolved"]["count"] == 1 and L["unresolved"]["ids"] == ["x:3"] and L["resolved"] == 6
    assert L["deployment"] == {"count": 6, "of": 6}
    assert L["operational_holding"] == {"count": 5, "of": 6} and L["brief_unseat_events_in_useful"] == 2
    assert L["reached_folded_stop"] == {"count": 4, "of": 5}
    assert L["reached_folded_before_stop"] == {"count": 4, "of": 5}
    assert L["settled_folded"] == {"before_stop": 2, "after_stop": 1, "bracketing_stop": 0, "not_settled": 2, "of": 5}
    assert L["retained_at_rest"] == {"count": 3, "of": 4}          # of the blades that reached the folded stop
    assert L["redeployed_on_restart"] == {"count": 6, "of": 6}
    assert L["full_requirement"] == {"pass": 2, "fail": 4, "of": 6}
    assert L["mechanisms"] == {"premature stiction": 1, "deployment or holding failure": 1, "late arrival": 1, "rebound": 1}
    assert L["diagnostic_within_5deg_before_stop"] == {"count": 3, "of": 5}
    # a refined closure counts by the sign of its converged lateness, not by the tolerance band
    refined = [{**_row(7, "FAIL", closure_lateness_s=4e-4), "refined_closure_lateness_s": 4e-4, "requirement_as_run": "UNRESOLVED"},
               {**_row(8, closure_lateness_s=-3e-4), "refined_closure_lateness_s": -3e-4, "requirement_as_run": "UNRESOLVED"}]
    assert ledger.ledger(refined)["settled_folded"] == {"before_stop": 1, "after_stop": 1, "bracketing_stop": 0, "not_settled": 0, "of": 2}


def test_a_pair_passes_only_when_both_blades_pass_and_a_symmetric_run_stands_for_both(ledger):
    rows = [_row(0), _row(1), _row(2), _row(3, "FAIL"), _row(4, "UNRESOLVED"), _row(5),
            {**_row(6), "pair_id": "sym", "blade": "both"}]
    pr = ledger.pairs(rows)
    P = {p["pair_id"]: p["requirement"] for p in pr}
    assert {p["pair_id"]: p["diagnostic_both_within_5deg_before_stop"] for p in pr}["p2"] == "UNRESOLVED"
    assert P == {"p0": "PASS_SIMULATION_WITHIN_STATED_ENVELOPE", "p1": "FAIL", "p2": "UNRESOLVED", "sym": "PASS_SIMULATION_WITHIN_STATED_ENVELOPE"}
    with pytest.raises(ValueError, match="blade"):
        ledger.pairs([_row(0)])                                       # a pair needs both blades or one symmetric run


def test_a_bracketed_closure_is_resolved_only_by_a_converged_refinement(ledger):
    row = lambda i: {**_row(i, "UNRESOLVED", closure_lateness_s=4e-4, failure_reason="settled closure within the event tolerance of the motor stop"),
                     "mechanism": "within the numerical tolerance of the stop"}
    rows = [row(0), row(1), row(2), row(3), row(4)]
    ok = {"rest_state": "seated_folded"}
    ref = [{"id": "x:0", "step_scale": 0.1, "closure_lateness_s": 4e-4 + 2e-7, **ok}, {"id": "x:0", "step_scale": 1.0, "closure_lateness_s": 4e-4, **ok},
           {"id": "x:1", "step_scale": 1.0, "closure_lateness_s": -3e-4, **ok}, {"id": "x:1", "step_scale": 0.5, "closure_lateness_s": -3e-4, **ok},
           {"id": "x:2", "step_scale": 1.0, "closure_lateness_s": 2e-4, **ok}, {"id": "x:2", "step_scale": 0.5, "closure_lateness_s": -1e-4, **ok},
           {"id": "x:4", "step_scale": 1.0, "closure_lateness_s": -3e-4, **ok}, {"id": "x:4", "step_scale": 0.5, "closure_lateness_s": -3e-4,
                                                                                  "rest_state": "stuck"}]
    out = {r["id"]: r for r in ledger.apply_refinement(rows, ref)}
    assert out["x:0"]["requirement"] == "FAIL" and out["x:0"]["requirement_as_run"] == "UNRESOLVED" and "after the motor stopped" in out["x:0"]["failure_reason"]
    assert out["x:0"]["refined_closure_lateness_s"] == pytest.approx(4e-4 + 2e-7)      # the finest refinement, not the file's last
    assert out["x:1"]["requirement"] == "PASS_SIMULATION_WITHIN_STATED_ENVELOPE" and out["x:1"]["failure_reason"] is None
    assert out["x:2"]["requirement"] == "UNRESOLVED" and out["x:3"]["requirement"] == "UNRESOLVED"     # not converged / not refined
    assert out["x:4"]["requirement"] == "UNRESOLVED"                   # a refined run that is no longer seated folded decides nothing


def test_the_stop_histories_mark_a_partial_stop_and_a_throttle_cut_without_the_brake(stops, monkeypatch):
    monkeypatch.setattr(stops.m13, "load_inputs", lambda: {"aero": {"loads": {"nominal": {"rotor": {"torque_nm": 0.04}}}}})
    monkeypatch.setattr(stops, "rotor_inertia", lambda: 3e-4)
    h, ph = stops.history(0.1, interrupt_rpm=300.0)
    t, w = np.array(h.times_s), np.array(h.omegas_rad_s)
    assert np.interp(ph["restart_useful_from_s"], t, w) == pytest.approx(stops.N_MIN * shc.RPM)       # back above the band's bottom
    after = (t > ph["shutdown_from_s"]) & (t < ph["restart_useful_from_s"])
    assert w[after].min() == pytest.approx(300.0 * shc.RPM)                     # broken off at 300 rpm, not at rest
    assert w[-1] == 0.0 and ph["observation_end_s"] == pytest.approx(t[-1])      # no restart after the final dwell
    hb, pb = stops.history(0.1)
    hc, pc = stops.history(0.1, cut_coast=True)
    assert pc["reduction_s"] > 3.0 * pb["reduction_s"]                          # the cut coasts without the brake
    assert pc["stop_s"] == pytest.approx(pb["stop_s"])                          # the commanded stop is braked in both
    assert np.interp(pb["restart_useful_from_s"], hb.times_s, hb.omegas_rad_s) == pytest.approx(stops.N_MIN * shc.RPM)


def test_retention_margins_under_a_turned_rotor_and_a_tilted_installation_follow_the_statics(tools):
    """A hinge parallel to the shaft at rest: thrust up, gravity has no moment about it and the weight is carried axially
    (face friction only); tilted, the in-plane weight adds a radial pin load and an opening moment whose worst phase the
    sweep finds exactly."""
    m13, c13 = tools
    P = np.array([0.0, 0.08, 0.0])
    m, r = 0.005, 0.025
    blade = shc.OuterBlade(m, tuple(P + [0.0, r, 0.0]), tuple(map(tuple, 2e-7 * np.eye(3))), tuple(P), (0.0, 0.0, 1.0), math.radians(95.0))
    fr = shc.HingeFriction(0.3, 0.2, 0.002, 0.004)
    model = shc.HingeModel(blade, friction=fr, gravity_shaft_frame_m_s2=(0.0, 0.0, -shc.G0))
    out = c13.retention(model, {"rest_angle_deg": 95.0, "rest_psi_rad": 0.3, "rest_state": "seated_folded"})
    w = m * shc.G0
    assert out["rest_gravity_nm"] == pytest.approx(0.0, abs=1e-15)
    assert out["retention_margin_nm"] == pytest.approx(0.3 * w * 0.004) and out["retention_margin_any_phase_nm"] == pytest.approx(0.3 * w * 0.004)
    for tilt in (5.0, 15.0):
        a = math.radians(tilt)
        want = 0.3 * w * (0.002 * math.sin(a) + 0.004 * math.cos(a)) - w * math.sin(a) * r
        assert out[f"retention_margin_tilt{tilt:g}_nm"] == pytest.approx(want, rel=1e-6)
    assert c13.retention(model, {"rest_angle_deg": 40.0, "rest_psi_rad": 0.0, "rest_state": "stuck"}).keys() == {"rest_gravity_nm", "rest_capacity_nm"}


def test_blade_two_is_the_rotor_turned_half_a_turn_and_one_run_stands_only_for_a_symmetric_pair(stops):
    a, b = stops._pair("g", "p", {"psi0_deg": 315.0, "beta_deg": 90})
    assert (a["blade"], b["blade"]) == ("1", "2") and a["pair_id"] == b["pair_id"] == "p" and b["psi0_deg"] == 135.0
    a, b = stops._pair("g", "p", {"psi0_deg": 0.0, "beta_deg": 15}, {"mass_scale": 1.05})
    assert b["mass_scale"] == 1.05 and "mass_scale" not in a
    for which in ("main", "unequal"):
        cases = stops.cases(which)
        both = [c for c in cases if c["blade"] == "both"]
        assert all(c["beta_deg"] == 0 and "mass_scale" not in c and "friction_scale" not in c for c in both)
        pairs = {}
        for c in cases:
            if c["blade"] != "both":
                pairs.setdefault(c["pair_id"], {})[c["blade"]] = c
        assert pairs and all(set(v) == {"1", "2"} and (v["2"]["psi0_deg"] - v["1"]["psi0_deg"]) % 360.0 == 180.0 for v in pairs.values())


def test_the_stop_law_is_drawn_through_the_one_rpm_stop_and_takes_the_rotor_inertia_it_is_given(stops, monkeypatch):
    monkeypatch.setattr(stops.m13, "load_inputs", lambda: {"aero": {"loads": {"nominal": {"rotor": {"torque_nm": 0.04}}}}})
    monkeypatch.setattr(stops, "rotor_inertia", lambda: 3e-4)
    h, ph = stops.history(0.05)
    assert any(abs(w - shc.RPM) < 1e-9 for w in h.omegas_rad_s)          # the stop criterion is a knot of the drawn law
    _, ph2 = stops.history(0.05, I_rotor=6e-4)
    assert ph2["stop_s"] > ph["stop_s"]                                  # a heavier rotor takes longer to stop
