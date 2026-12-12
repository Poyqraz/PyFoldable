"""Skew-hinge fold cycle: the equation of motion against direct rigid-body sums, stick/slip, stops, energy.

Synthetic rigid bodies only (seeded mass-point clouds and a planar pendulum-like blade); no project geometry.
"""
import math
from dataclasses import replace

import numpy as np
import pytest
from scipy.optimize import brentq

from pyfoldable.dynamics import skew_hinge_cycle as shc

Z = np.array([0.0, 0.0, 1.0])
TILT_P = np.array([0.010, 0.200, 0.005])
TILT_N = np.array([0.2, -0.1, 1.0]) / np.linalg.norm([0.2, -0.1, 1.0])


def _rot(axis, angle):
    k = np.array([[0, -axis[2], axis[1]], [axis[2], 0, -axis[0]], [-axis[1], axis[0], 0]])
    return np.eye(3) + math.sin(angle) * k + (1 - math.cos(angle)) * k @ k


def _cloud(seed=3, n=14):
    rng = np.random.default_rng(seed)
    pts = np.array([0.004, 0.235, 0.003]) + rng.normal(scale=(0.008, 0.02, 0.003), size=(n, 3))
    return pts, rng.uniform(0.2e-3, 1.2e-3, n)


def _blade(pts, ms, P=TILT_P, n=TILT_N, fold_sign=1, theta_max=math.radians(87.0)):
    m = ms.sum()
    c = (ms[:, None] * pts).sum(0) / m
    q = pts - c
    inertia = sum(mi * (qi @ qi * np.eye(3) - np.outer(qi, qi)) for mi, qi in zip(ms, q))
    return shc.OuterBlade(float(m), tuple(c), tuple(map(tuple, inertia)), tuple(P), tuple(n), theta_max, fold_sign)


def _direct_kinetic_energy(pts, ms, P, a, th, thd, om):
    r = P + (pts - P) @ _rot(a, th).T
    v = om * np.cross(Z, r) + thd * np.cross(a, r - P)
    return 0.5 * float((ms * (v * v).sum(1)).sum())


def _point_accelerations(pts, P, a, th, thd, thdd, om, od):
    """Inertial acceleration of each mass point, rotor-frame components (transport, centripetal, Coriolis, relative)."""
    rho = (pts - P) @ _rot(a, th).T
    r = P + rho
    arho = np.cross(a, rho)
    acc = (od * np.cross(Z, r) + om * om * np.cross(Z, np.cross(Z, r)) + 2 * om * thd * np.cross(Z, arho)
           + thdd * arho + thd * thd * np.cross(a, arho))
    return rho, acc


def _planar(phi0_deg=10.0, m=0.010, R=0.20, L=0.03, icm=2e-6, theta_max=math.radians(90.0)):
    """Pin parallel to the shaft at radius R; CG at L from the pin, lagging the radial line by phi0 when deployed."""
    p = math.radians(phi0_deg)
    P = np.array([0.0, R, 0.0])
    c0 = P + L * np.array([-math.sin(p), math.cos(p), 0.0])
    return shc.OuterBlade(m, tuple(c0), tuple(map(tuple, icm * np.eye(3))), tuple(P), (0.0, 0.0, 1.0), theta_max)


STATE = {v: k for k, v in shc.STATE_NAMES.items()}


# ------------------------------------------------------------------------------------ derivation checks
def test_kinetic_energy_matches_the_mass_point_sum():
    pts, ms = _cloud()
    b = _blade(pts, ms)
    for th, thd, om in ((0.0, 0.0, 120.0), (0.7, -3.0, 80.0), (1.3, 11.0, -40.0)):
        assert shc.kinetic_energy(b, th, thd, om) == pytest.approx(_direct_kinetic_energy(pts, ms, TILT_P, TILT_N, th, thd, om), rel=1e-12)


@pytest.mark.parametrize("fold_sign", (1, -1))
def test_equation_of_motion_matches_finite_difference_lagrange_for_a_tilted_axis(fold_sign):
    pts, ms = _cloud()
    b = _blade(pts, ms, fold_sign=fold_sign)
    a = fold_sign * TILT_N
    th, thd, thdd, om, od = 0.6, 4.0, -30.0, 150.0, 220.0

    def T(th_, thd_, om_):
        return _direct_kinetic_energy(pts, ms, TILT_P, a, th_, thd_, om_)

    def p(th_, thd_, om_, e=1e-3):        # dT/d(theta_dot); T is quadratic in theta_dot, so the difference is exact
        return (T(th_, thd_ + e, om_) - T(th_, thd_ - e, om_)) / (2 * e)

    e = 1e-5
    dp_dt = ((p(th + e, thd, om) - p(th - e, thd, om)) / (2 * e) * thd + (p(th, thd + 1e-3, om) - p(th, thd - 1e-3, om)) / 2e-3 * thdd
             + (p(th, thd, om + 1e-3) - p(th, thd, om - 1e-3)) / 2e-3 * od)
    required = dp_dt - (T(th + e, thd, om) - T(th - e, thd, om)) / (2 * e)        # generalised load the motion needs
    cf, eu = shc.inertial_torques(b, om, od, th)
    assert shc.hinge_inertia(b) * thdd - cf - eu == pytest.approx(required, rel=1e-6)


def test_equation_of_motion_and_joint_wrench_match_newton_euler_on_mass_points():
    pts, ms = _cloud(seed=11)
    b = _blade(pts, ms)
    th, thd, thdd, om, od = 1.1, -6.0, 45.0, 170.0, -300.0
    rho, acc = _point_accelerations(pts, TILT_P, TILT_N, th, thd, thdd, om, od)
    force = (ms[:, None] * acc).sum(0)
    moment = (ms[:, None] * np.cross(rho, acc)).sum(0)                           # about the hinge point
    cf, eu = shc.inertial_torques(b, om, od, th)
    assert shc.hinge_inertia(b) * thdd - cf - eu == pytest.approx(float(moment @ TILT_N), rel=1e-10)
    F, M = shc.joint_wrench(b, om, od, th, thd, thdd)
    assert np.allclose(F, force, rtol=1e-10, atol=1e-12)
    assert np.allclose(M, moment, rtol=1e-10, atol=1e-12)
    g = np.array([1.0, -9.0, 3.0])                                               # gravity in the rotor frame
    Fg, Mg = shc.joint_wrench(b, om, od, th, thd, thdd, gravity_rotor_m_s2=g)
    r = TILT_P + rho
    assert np.allclose(Fg, force - ms.sum() * g, rtol=1e-10)
    assert np.allclose(Mg, moment - np.cross((ms[:, None] * rho).sum(0), g), rtol=1e-10, atol=1e-12)
    assert r.shape == pts.shape


def test_planar_limit_gives_the_sine_formula_and_the_planar_euler_term():
    m, R, L, icm, phi0 = 0.010, 0.20, 0.03, 2e-6, math.radians(10.0)
    b = _planar()
    assert shc.hinge_inertia(b) == pytest.approx(icm + m * L * L, rel=1e-12)
    for th in (0.0, 0.4, 1.2):
        cf, eu = shc.inertial_torques(b, 90.0, 50.0, th)
        assert cf == pytest.approx(-m * 90.0 ** 2 * R * L * math.sin(th + phi0), rel=1e-12)
        assert eu == pytest.approx(-50.0 * (icm + m * L * L + m * R * L * math.cos(th + phi0)), rel=1e-12)


def test_point_mass_limit_for_a_tilted_axis():
    P, n, m = TILT_P, TILT_N, 0.004
    c0 = P + np.array([0.004, 0.03, -0.002])
    b = shc.OuterBlade(m, tuple(c0), tuple(map(tuple, np.zeros((3, 3)))), tuple(P), tuple(n), 1.5)
    th, om, od = 0.8, 100.0, 70.0
    d = _rot(n, th) @ (c0 - P)
    r = P + d
    centrifugal_force = m * om * om * np.array([r[0], r[1], 0.0])
    cf, eu = shc.inertial_torques(b, om, od, th)
    assert cf == pytest.approx(float(n @ np.cross(d, centrifugal_force)), rel=1e-12)
    assert eu == pytest.approx(float(n @ np.cross(d, -m * od * np.cross(Z, r))), rel=1e-12)
    assert shc.hinge_inertia(b) == pytest.approx(m * float(np.cross(n, d) @ np.cross(n, d)), rel=1e-12)


def test_axis_through_the_centre_of_mass_leaves_only_the_tensor_terms():
    n = TILT_N
    c0 = TILT_P + 0.02 * n                                                       # CG on the hinge line
    sphere = shc.OuterBlade(0.01, tuple(c0), tuple(map(tuple, 3e-6 * np.eye(3))), tuple(TILT_P), tuple(n), 1.5)
    cf, eu = shc.inertial_torques(sphere, 100.0, 60.0, 0.5)
    assert abs(cf) < 1e-15                                                       # isotropic: no centrifugal twist
    assert eu == pytest.approx(-60.0 * 3e-6 * n[2], rel=1e-12)                   # h = z·I·a
    rod = np.diag([4e-6, 1e-7, 4e-6])                                            # slender along y: the propeller moment
    body = replace(sphere, inertia_com_kg_m2=tuple(map(tuple, rod)))
    th, om = 0.5, 100.0
    ic = _rot(n, th) @ rod @ _rot(n, th).T
    assert shc.inertial_torques(body, om, 0.0, th)[0] == pytest.approx(om * om * float(Z @ np.cross(n, ic @ Z)), rel=1e-12)


def test_planar_formula_error_is_reported_not_assumed():
    pts, ms = _cloud()
    thetas = np.radians(np.arange(0.0, 88.0, 3.0))
    tilted = shc.planar_formula_error(_blade(pts, ms), thetas)
    assert tilted["tilt_deg"] == pytest.approx(math.degrees(math.acos(TILT_N[2])), rel=1e-12)
    assert tilted["centrifugal_max_error_fraction"] > 1e-3 and len(tilted["centrifugal_error_per_omega2"]) == len(thetas)
    cf = shc.inertial_torques(_blade(pts, ms), 1.0, 0.0, float(thetas[5]))[0]
    assert tilted["centrifugal_exact_per_omega2"][5] == pytest.approx(cf, rel=1e-12)
    parallel = shc.planar_formula_error(_blade(pts, ms, n=Z), thetas)
    assert parallel["centrifugal_max_error_fraction"] == 0.0 and parallel["euler_max_error_fraction"] == 0.0


def test_signs_centrifugal_opens_an_outboard_mass_and_euler_follows_the_shaft_acceleration():
    b = _planar(phi0_deg=0.0)
    for th in (0.2, 0.9, 1.5):
        assert shc.inertial_torques(b, 100.0, 0.0, th)[0] < 0                    # toward theta = 0 (deployed)
    # fold sense along +z, shaft speed along +z: the blade lags on spin-up (deploys) and leads on rundown (folds)
    assert shc.inertial_torques(b, 0.0, +50.0, 0.3)[1] < 0 < shc.inertial_torques(b, 0.0, -50.0, 0.3)[1]
    mirrored = replace(b, fold_sign=-1)
    assert shc.inertial_torques(mirrored, 0.0, +50.0, 0.3)[1] > 0 > shc.inertial_torques(mirrored, 0.0, -50.0, 0.3)[1]
    assert shc.inertial_torques(mirrored, 100.0, 0.0, 0.9)[0] < 0                # centrifugal still opens


# ------------------------------------------------------------------------------------ loads and static analysis
def test_gravity_is_fixed_in_the_inertial_frame_and_usable_hand_held():
    b = _planar()
    g = (-shc.G0, 0.0, 0.0)                                                      # shaft horizontal
    model = shc.HingeModel(b, gravity_shaft_frame_m_s2=g)
    th = math.radians(30.0)
    s = shc.static_torques(model, 0.0, 0.0, th)
    assert s["gravity_nm"] == pytest.approx(0.010 * shc.G0 * 0.03 * math.cos(th + math.radians(10.0)), rel=1e-12)
    assert s["net_non_friction_nm"] == s["gravity_nm"] and s["verdict"] == "closes"
    assert shc.static_torques(model, 0.0, 0.0, th, psi_rad=math.pi)["gravity_nm"] == pytest.approx(-s["gravity_nm"], rel=1e-12)
    vertical = shc.HingeModel(b, gravity_shaft_frame_m_s2=(0.0, 0.0, -shc.G0))
    assert shc.static_torques(vertical, 0.0, 0.0, th)["gravity_nm"] == 0.0       # pin parallel to gravity


def test_static_capacity_uses_the_pin_reaction_split_and_the_constant_drag():
    b = _planar(phi0_deg=0.0)
    fr = shc.HingeFriction(mu_static=0.4, mu_kinetic=0.3, pin_radius_m=0.004, face_radius_m=0.006, drag_torque_nm=1e-3)
    om = 100.0
    s = shc.static_torques(shc.HingeModel(b, friction=fr), om, 0.0, 0.0)
    assert s["pin_force_radial_n"] == pytest.approx(0.010 * om * om * 0.23, rel=1e-12) and abs(s["pin_force_axial_n"]) < 1e-12
    assert s["friction_static_capacity_nm"] == pytest.approx(0.4 * s["pin_force_radial_n"] * 0.004 + 1e-3, rel=1e-12)
    up = shc.HingeModel(b, friction=fr, gravity_shaft_frame_m_s2=(0.0, 0.0, -shc.G0))
    s0 = shc.static_torques(up, 0.0, 0.0, 0.0)
    assert s0["pin_force_axial_n"] == pytest.approx(0.010 * shc.G0, rel=1e-12)   # the pin carries the weight along its axis
    assert s0["friction_static_capacity_nm"] == pytest.approx(0.4 * (0.010 * shc.G0 * 0.006 + 0.010 * shc.G0 * 0.03 * 0.0) + 1e-3, rel=1e-9)
    couple = shc.HingeModel(b, friction=replace(fr, couple_factor=1.0), gravity_shaft_frame_m_s2=(0.0, 0.0, -shc.G0))
    sc = shc.static_torques(couple, 0.0, 0.0, 0.0)
    assert sc["pin_couple_nm"] == pytest.approx(0.010 * shc.G0 * 0.03, rel=1e-12)
    assert sc["friction_static_capacity_nm"] == pytest.approx(s0["friction_static_capacity_nm"] + 0.4 * sc["pin_couple_nm"], rel=1e-12)


def test_static_map_release_speed_and_spring_window_against_the_planar_closed_form():
    m, R, L, phi0, drag = 0.010, 0.20, 0.03, math.radians(10.0), 2e-3
    b = _planar()
    spring = shc.ReturnSpring(stiffness_nm_per_rad=0.02, preload_angle_rad=math.radians(30.0))
    model = shc.HingeModel(b, friction=shc.HingeFriction(0.0, 0.0, 0.004, 0.006, drag_torque_nm=drag), spring=spring)
    s0 = 0.02 * (b.theta_max_rad + math.radians(30.0))                           # spring torque when deployed
    assert shc.static_torques(model, 0.0, 0.0, 0.0)["spring_nm"] == pytest.approx(s0, rel=1e-12)
    rel = shc.release_speed(model, 200.0)
    assert rel["release_omega_rad_s"] == pytest.approx(math.sqrt((s0 - drag) / (m * R * L * math.sin(phi0))), rel=1e-9)
    assert rel["held_at_rest"] is False and rel["path_clear_at_rest"] is True

    omegas, thetas = np.array([0.0, 30.0, 150.0]), np.radians([0.0, 45.0, 90.0])
    smap = shc.static_map(model, omegas, thetas)
    assert smap["verdict"][0] == ["closes"] * 3 and smap["verdict"][2] == ["opens"] * 3
    assert np.array(smap["net_non_friction_min_nm"]).shape == (3, 3)

    win = shc.spring_window(replace(model, spring=None), 150.0, 0.0, 0.02)
    th = np.linspace(0.0, b.theta_max_rad, 721)
    expected_max = float(np.min(m * 150.0 ** 2 * R * L * np.sin(th + phi0) - drag - 0.02 * (b.theta_max_rad - th)))
    assert win["preload_torque_min_nm"] == pytest.approx(drag, rel=1e-9)         # must still push at the folded stop
    assert win["preload_torque_max_nm"] == pytest.approx(expected_max, rel=1e-4) and win["exists"] is True
    assert shc.spring_window(replace(model, spring=None), 5.0, 0.0, 0.02)["exists"] is False


def test_missing_folded_aero_is_flagged_and_never_silently_zero():
    b = _planar()
    hist = shc.ramp_cycle(100.0, rise_s=0.2, hold_s=0.1, fall_s=0.2)
    aero = shc.AeroHingeMoment(deployed_nm=-3e-3, reference_omega_rad_s=100.0, folded_scenario="unresolved")
    model = shc.HingeModel(b, aero=aero)
    assert shc.static_torques(model, 50.0, 0.0, 0.0)["aero_nm"] == pytest.approx(-3e-3 * 0.25, rel=1e-12)     # omega² scaling
    folded = shc.static_torques(model, 50.0, 0.0, 1.0)
    assert math.isnan(folded["aero_nm"]) and folded["verdict"] == "unresolved"
    with pytest.raises(ValueError, match="unresolved"):
        shc.run_cycle(model, hist, b.theta_max_rad)
    factors = {s: shc.aero_factor(replace(aero, folded_scenario=s), 1.0) for s in ("zero", "cosine_fade", "held")}
    assert factors == {"zero": 0.0, "cosine_fade": pytest.approx(math.cos(1.0)), "held": 1.0}
    out = shc.run_cycle(replace(model, aero=replace(aero, folded_scenario="cosine_fade")), hist, b.theta_max_rad)
    assert out["declaration"]["aero"]["folded_bound"] == "cosine_fade" and "advance ratio" in out["declaration"]["aero"]["speed_scaling"]
    assert shc.run_cycle(shc.HingeModel(b), hist, b.theta_max_rad)["declaration"]["aero"]["folded_bound"] == "not_modelled"
    with pytest.raises(ValueError, match="folded_scenario"):
        replace(aero, folded_scenario="guess")
    for helper in (lambda: shc.release_speed(model, 100.0), lambda: shc.spring_window(model, 100.0, 0.0, 0.02)):
        with pytest.raises(ValueError, match="unresolved"):                      # the path helpers do not drop the unknown angles
            helper()
    assert shc.static_map(model, [50.0], [0.0, 1.0])["verdict"] == [["opens", "unresolved"]]
    with pytest.raises(ValueError, match="factor 1"):
        replace(aero, folded_scenario="table", table_theta_rad=(0.0, 1.0), table_factor=(0.5, 0.0))
    assert shc.aero_factor(replace(aero, folded_scenario="table", table_theta_rad=(0.0, 1.0), table_factor=(1.0, 0.0)), 0.25) == 0.75


def test_inputs_are_validated_with_clear_errors():
    b = _planar()
    with pytest.raises(ValueError, match="unit vector"):
        replace(b, hinge_axis=(0.0, 0.1, 1.0))
    with pytest.raises(ValueError, match="mass_kg"):
        replace(b, mass_kg=float("nan"))
    with pytest.raises(ValueError, match="inertia"):
        replace(b, inertia_com_kg_m2=((1e-6, 0, 0), (0, -1e-6, 0), (0, 0, 1e-6)))
    with pytest.raises(ValueError, match="fold_sign"):
        replace(b, fold_sign=0)
    with pytest.raises(ValueError, match="non-negative"):
        shc.HingeFriction(-0.1, -0.2, 0.004, 0.006)
    with pytest.raises(ValueError, match="mu_static"):
        shc.HingeFriction(0.2, 0.3, 0.004, 0.006)
    with pytest.raises(ValueError, match="finite"):
        shc.HingeFriction(0.3, float("nan"), 0.004, 0.006)
    with pytest.raises(ValueError, match="restitution"):
        shc.HingeModel(b, restitution=1.5)
    with pytest.raises(ValueError, match="increasing"):
        shc.SpeedHistory((0.0, 1.0, 1.0), (0.0, 5.0, 0.0))
    hist = shc.ramp_cycle(100.0, rise_s=0.2, hold_s=0.1, fall_s=0.2)
    with pytest.raises(ValueError, match="theta0"):
        shc.run_cycle(shc.HingeModel(b), hist, 2.0)
    with pytest.raises(ValueError, match="theta0"):
        shc.run_cycle(shc.HingeModel(b), hist, float("nan"))


def test_speed_histories_state_their_ramp_times_and_accelerations():
    h = shc.ramp_cycle(120.0, rise_s=0.3, hold_s=1.0, fall_s=3.0, lead_s=0.1, tail_s=0.5)
    om, od, psi = h.state(0.25)
    assert (om, od) == (pytest.approx(60.0), pytest.approx(400.0)) and psi == pytest.approx(0.5 * 400.0 * 0.15 ** 2)
    assert h.state(4.9)[2] == pytest.approx(0.5 * 120.0 * 0.3 + 120.0 * 1.0 + 0.5 * 120.0 * 3.0, rel=1e-12)
    seg = h.definition()["segments"]
    assert [round(s["duration_s"], 6) for s in seg] == [0.1, 0.3, 1.0, 3.0, 0.5]
    assert seg[1]["acceleration_rad_s2"] == pytest.approx(400.0) and seg[3]["acceleration_rad_s2"] == pytest.approx(-40.0)
    cut = shc.abrupt_reduction(120.0, 30.0, duration_s=0.02, hold_before_s=0.2, hold_after_s=0.5)
    assert "numerical comparison" in cut.label and cut.definition()["segments"][1]["acceleration_rad_s2"] == pytest.approx(-4500.0)
    again = shc.stop_restart(120.0, rise_s=0.3, hold_s=0.2, fall_s=0.3, pause_s=0.4, restart_hold_s=0.2)
    assert again.times_s[-1] == pytest.approx(0.3 + 0.2 + 0.3 + 0.4 + 0.3 + 0.2) and again.state(1.0)[0] == 0.0


# ------------------------------------------------------------------------------------ stick/slip, stops, cycle
def _hand_held(drag):
    b = _planar()
    model = shc.HingeModel(b, friction=shc.HingeFriction(0.0, 0.0, 0.004, 0.006, drag_torque_nm=drag),
                           gravity_shaft_frame_m_s2=(-shc.G0, 0.0, 0.0))
    return model, shc.run_cycle(model, shc.SpeedHistory((0.0, 0.6), (0.0, 0.0)), math.radians(30.0))


def test_static_friction_really_holds_at_zero_speed_below_the_threshold_and_lets_go_above_it():
    gravity = 0.010 * shc.G0 * 0.03 * math.cos(math.radians(40.0))               # 2.25 mN·m toward folded
    model, held = _hand_held(drag=1.2 * gravity)
    s = held["series"]
    assert np.all(s["theta_rad"] == math.radians(30.0)) and np.all(s["theta_dot_rad_s"] == 0.0)        # exact, not a slow creep
    assert set(s["state"]) == {STATE["stuck"]} and held["events"] == []
    assert np.allclose(s["torque_friction_nm"], -gravity, rtol=1e-12) and held["summary"]["closed"] is False
    assert held["summary"]["residual_angle_rad"] == pytest.approx(math.radians(60.0))

    drag = 0.8 * gravity
    _, moved = _hand_held(drag=drag)
    assert [e["kind"] for e in moved["events"]] == ["release", "stick"] and moved["events"][0]["t_s"] == 0.0
    # kinetic friction takes the gravity work: m g L (sin(theta + phi0) - sin(theta0 + phi0)) = drag (theta - theta0)
    th0, phi0, mgl = math.radians(30.0), math.radians(10.0), 0.010 * shc.G0 * 0.03
    stop = brentq(lambda th: mgl * (math.sin(th + phi0) - math.sin(th0 + phi0)) - drag * (th - th0), th0 + 0.1, 1.4)
    assert moved["series"]["theta_rad"][-1] == pytest.approx(stop, abs=1e-7) and moved["summary"]["final_state"] == "stuck"
    assert moved["summary"]["closed"] is False and moved["checks"]["energy"]["relative_residual"] < 1e-6
    assert model.blade.theta_max_rad - stop == pytest.approx(moved["summary"]["residual_angle_rad"], abs=1e-7)


def test_a_stuck_blade_is_released_when_the_load_crosses_the_static_capacity():
    b = _planar()
    drag = 0.05
    model = shc.HingeModel(b, friction=shc.HingeFriction(0.0, 0.0, 0.004, 0.006, drag_torque_nm=drag))
    hist = shc.ramp_cycle(100.0, rise_s=1.0, hold_s=0.2, fall_s=0.2)
    th0 = math.radians(40.0)

    def margin(t):
        cf, eu = shc.inertial_torques(b, 100.0 * t, 100.0, th0)
        return -(cf + eu) - drag

    t_release = brentq(margin, 0.0, 1.0)
    out = shc.run_cycle(model, hist, th0)
    first = out["events"][0]
    assert first["kind"] == "release" and first["t_s"] == pytest.approx(t_release, abs=1e-7)
    assert first["net_non_friction_nm"] == pytest.approx(-drag, rel=1e-6) and first["friction_static_capacity_nm"] == drag
    s = out["series"]
    before = s["t_s"] < t_release - 1e-9
    assert np.all(s["theta_rad"][before] == th0) and np.all(s["state"][before] == STATE["stuck"])
    assert out["events"][-1]["kind"] == "seat_open" and out["summary"]["final_state"] == "seated_open"


def _friction():
    return shc.HingeFriction(mu_static=0.3, mu_kinetic=0.2, pin_radius_m=0.004, face_radius_m=0.006)


def test_deploying_blade_seats_on_the_open_stop_and_stays_seated_without_chatter():
    b = _planar()
    model = shc.HingeModel(b, friction=_friction())
    out = shc.run_cycle(model, shc.SpeedHistory((0.0, 0.5, 1.0), (0.0, 150.0, 150.0)), b.theta_max_rad)
    kinds = [e["kind"] for e in out["events"]]
    assert kinds == ["unseat_folded", "impact_open", "seat_open"]
    impact = out["events"][1]
    assert impact["pre_impact_speed_rad_s"] < 0
    assert impact["pre_impact_kinetic_energy_j"] == pytest.approx(0.5 * shc.hinge_inertia(b) * impact["pre_impact_speed_rad_s"] ** 2)
    assert impact["energy_dissipated_j"] == impact["pre_impact_kinetic_energy_j"] and "unresolved" in out["declaration"]["impact"]
    s = out["series"]
    after = s["t_s"] > out["events"][2]["t_s"]
    assert after.sum() > 400 and np.all(s["theta_rad"][after] == 0.0) and np.all(s["state"][after] == STATE["seated_open"])
    assert np.all(s["torque_stop_nm"][after] >= 0.0) and s["torque_stop_nm"][after].max() > 0.1          # contact reaction ≥ 0
    assert out["summary"]["final_state"] == "seated_open" and out["summary"]["closed"] is False


def test_declared_restitution_bounces_with_decreasing_impact_speed_then_seats():
    b = _planar()
    model = shc.HingeModel(b, friction=_friction(), restitution=0.5)
    out = shc.run_cycle(model, shc.SpeedHistory((0.0, 0.5, 1.0), (0.0, 150.0, 150.0)), b.theta_max_rad)
    speeds = [abs(e["pre_impact_speed_rad_s"]) for e in out["events"] if e["kind"] == "impact_open"]
    assert len(speeds) > 2 and all(b_ < a_ for a_, b_ in zip(speeds, speeds[1:]))
    assert out["events"][-1]["kind"] == "seat_open" and out["summary"]["final_state"] == "seated_open"
    assert out["checks"]["energy"]["relative_residual"] < 1e-6


def _spring_cycle(spring=True, **kw):
    b = _planar()
    model = shc.HingeModel(b, friction=_friction(),
                           spring=shc.ReturnSpring(0.02, math.radians(30.0)) if spring else None, **kw)
    hist = shc.ramp_cycle(150.0, rise_s=0.5, hold_s=0.3, fall_s=1.5, tail_s=0.5)
    return model, hist, shc.run_cycle(model, hist, b.theta_max_rad)


def test_full_cycle_with_a_return_spring_deploys_seats_releases_and_closes():
    model, hist, out = _spring_cycle()
    kinds = [e["kind"] for e in out["events"]]
    assert kinds[0] == "unseat_folded" and kinds.index("seat_open") < kinds.index("unseat_open")
    assert kinds[-1] == "seat_folded" and out["summary"]["closed"] is True and out["summary"]["residual_angle_rad"] == 0.0
    unseat = next(e for e in out["events"] if e["kind"] == "unseat_open")
    rel = shc.release_speed(model, 150.0, omega_dot_rad_s2=-100.0)
    assert unseat["omega_rad_s"] == pytest.approx(rel["release_omega_rad_s"], rel=1e-6)                 # static helper agrees
    assert out["summary"]["closing_completed_s"] > unseat["t_s"] > 0.8
    assert len(out["events"]) < 400                                                                    # stick–slip, not chatter


def test_no_closing_without_a_spring_when_the_closing_torque_stays_below_static_friction():
    b = _planar()
    model = shc.HingeModel(b, friction=replace(_friction(), drag_torque_nm=0.02))
    hist = shc.ramp_cycle(150.0, rise_s=0.5, hold_s=0.3, fall_s=2.0, tail_s=0.5)
    out = shc.run_cycle(model, hist, b.theta_max_rad)
    kinds = [e["kind"] for e in out["events"]]
    assert kinds[0] == "unseat_folded" and kinds[-1] == "seat_open" and "unseat_open" not in kinds
    assert out["summary"]["closed"] is False and out["summary"]["residual_angle_rad"] == pytest.approx(b.theta_max_rad)
    assert out["summary"]["final_state"] == "seated_open" and out["series"]["theta_rad"][-1] == 0.0
    late = out["series"]["t_s"] > 1.0                                                                   # rundown: Euler term folds, friction holds
    assert np.all(out["series"]["net_non_friction_nm"][late][-200:] <= out["series"]["friction_static_capacity_nm"][late][-200:])


def test_energy_work_balance_closes_over_the_whole_cycle():
    for gravity in (None, (-shc.G0, 0.0, 0.0)):
        _, _, out = _spring_cycle(gravity_shaft_frame_m_s2=gravity)
        e = out["checks"]["energy"]
        work = e["work_j"]
        assert set(work) == {"drive", "drive_impulsive", "gravity", "aero", "spring", "friction", "stop_impacts"}
        assert e["residual_j"] == pytest.approx(e["kinetic_energy_end_j"] - e["kinetic_energy_start_j"] - sum(work.values()), abs=1e-15)
        assert e["relative_residual"] < 1e-6 and work["friction"] < 0 and work["stop_impacts"] < 0
        assert work["spring"] == pytest.approx(0.0, abs=1e-7)                    # closed path of a conservative spring


def test_shaft_torque_is_reported_with_the_prescribed_history_boundary():
    b = _planar()
    model = shc.HingeModel(b, friction=_friction())
    out = shc.run_cycle(model, shc.SpeedHistory((0.0, 0.5, 0.7), (0.0, 150.0, 150.0)), 0.0)
    s = out["series"]
    assert set(s["state"]) == {STATE["seated_open"]}
    jz = 2e-6 + 0.010 * float(np.dot(b.com_m[:2], b.com_m[:2]))
    up = (s["t_s"] > 0.01) & (s["t_s"] < 0.49)
    assert np.allclose(s["shaft_torque_nm"][up], jz * 300.0, rtol=1e-12)         # J_z·dΩ/dt while seated
    assert out["summary"]["shaft_torque_peak_nm"] == pytest.approx(jz * 300.0, rel=1e-12)
    assert "motor" in out["declaration"]["drive"] and out["physical_qualification"] is False
    assert out["model_id"] == "pyfoldable.dynamics.skew_hinge_cycle/1"


def test_refinement_check_reports_the_change_under_halved_tolerances():
    model, hist, _ = _spring_cycle()
    check = shc.refinement_check(model, hist, model.blade.theta_max_rad)
    assert check["passed"] is True and check["same_event_sequence"] is True
    assert check["final_angle_change_rad"] <= check["limits"]["final_angle_rad"]
    assert check["max_event_time_change_s"] <= check["limits"]["event_time_s"]


def test_blade_pair_reports_the_asymmetry_of_unequal_friction():
    b = _planar()
    spring = shc.ReturnSpring(0.02, math.radians(30.0))
    a = shc.HingeModel(b, friction=_friction(), spring=spring)
    c = shc.HingeModel(b, friction=shc.HingeFriction(0.6, 0.4, 0.004, 0.006), spring=spring)
    hist = shc.ramp_cycle(150.0, rise_s=0.5, hold_s=0.2, fall_s=1.0, tail_s=0.3)
    pair = shc.run_blade_pair(a, c, hist, b.theta_max_rad)
    asym = pair["asymmetry"]
    assert asym["max_angle_difference_rad"] > 1e-3 and asym["max_unbalance_kg_m"] > 0 and asym["max_unbalance_force_n"] > 0
    assert asym["final_angle_difference_rad"] == pytest.approx(0.0, abs=1e-12) and pair["a"]["summary"]["closed"] and pair["b"]["summary"]["closed"]
    same = shc.run_blade_pair(a, a, hist, b.theta_max_rad)["asymmetry"]
    assert same["max_angle_difference_rad"] == 0.0 and same["max_unbalance_kg_m"] == 0.0


@pytest.mark.parametrize("speed", (120.0, -120.0))
def test_run_on_a_tilted_axis_matches_newton_euler_on_mass_points_sample_by_sample(speed):
    """Every element at once (reverse fold sense, gravity turning with the rotor, restitution, spring, aero bound, pin couple
    in the friction): the samples of the run satisfy the mass-point balance about the hinge axis and about the shaft."""
    pts, ms = _cloud()
    b = _blade(pts, ms, fold_sign=-1)
    a = -TILT_N
    gravity = np.array([-shc.G0, 0.0, 0.0])
    model = shc.HingeModel(b, friction=shc.HingeFriction(0.3, 0.2, 0.004, 0.006, couple_factor=1.0), spring=shc.ReturnSpring(0.01, 0.3),
                           aero=shc.AeroHingeMoment(-2e-3, 120.0, "cosine_fade"), gravity_shaft_frame_m_s2=tuple(gravity), restitution=0.4)
    out = shc.run_cycle(model, shc.ramp_cycle(speed, rise_s=0.4, hold_s=0.2, fall_s=0.4, tail_s=0.3), b.theta_max_rad)
    assert out["checks"]["energy"]["relative_residual"] < 1e-6
    assert {"impact_open", "impact_folded", "stick"} <= {e["kind"] for e in out["events"]}       # rebounds and stick-slip are in the run
    s = out["series"]
    free = np.flatnonzero(s["state"] == STATE["free"])
    assert free.size > 50
    for i in free[:: max(free.size // 40, 1)]:
        th, thd, thdd, om, od, psi = (s[k][i] for k in ("theta_rad", "theta_dot_rad_s", "theta_ddot_rad_s2", "omega_rad_s", "omega_dot_rad_s2", "psi_rad"))
        rho, acc = _point_accelerations(pts, TILT_P, a, th, thd, thdd, om, od)
        g_rot = _rot(Z, -psi) @ gravity
        applied = s["torque_gravity_nm"][i] + s["torque_aero_nm"][i] + s["torque_spring_nm"][i] + s["torque_friction_nm"][i] + s["torque_stop_nm"][i]
        assert float(a @ (ms[:, None] * np.cross(rho, acc)).sum(0)) == pytest.approx(applied, rel=1e-8, abs=1e-12)
        assert s["torque_gravity_nm"][i] == pytest.approx(float(a @ np.cross((ms[:, None] * rho).sum(0), g_rot)), rel=1e-9, abs=1e-13)
        r = TILT_P + rho
        about_shaft = float((ms[:, None] * np.cross(r, acc - g_rot)).sum(0)[2])                       # d(L_z)/dt minus gravity about z
        assert s["shaft_torque_nm"][i] == pytest.approx(about_shaft, rel=1e-8, abs=1e-12)


def test_a_jump_of_the_shaft_acceleration_releases_the_seated_blade_at_the_knot():
    b = _planar()
    model = shc.HingeModel(b, friction=_friction())
    out = shc.run_cycle(model, shc.SpeedHistory((0.0, 0.2, 0.25, 0.5), (60.0, 60.0, 0.0, 0.0)), 0.0)
    first = out["events"][0]
    assert first["kind"] == "unseat_open" and first["t_s"] == 0.2 and first["omega_dot_rad_s2"] == pytest.approx(-1200.0)
    assert first["euler_nm"] > -first["centrifugal_nm"] + first["friction_static_capacity_nm"] > 0     # the Euler torque does it
    assert np.all(out["series"]["state"][out["series"]["t_s"] < 0.2] == STATE["seated_open"])


def test_a_blade_that_starts_seated_is_first_seated_at_the_start_even_if_it_leaves_and_comes_back():
    b = _planar()
    model = shc.HingeModel(b, friction=_friction())
    out = shc.run_cycle(model, shc.SpeedHistory((0.0, 0.2, 0.25, 0.5, 0.9, 1.4), (60.0, 60.0, 0.0, 0.0, 90.0, 90.0)), 0.0)
    kinds = [e["kind"] for e in out["events"]]
    assert kinds[0] == "unseat_open" and "seat_open" in kinds                                        # it left the stop and returned to it
    assert out["summary"]["first_seated_open_s"] == 0.0


def test_aerodynamic_force_and_moment_enter_the_pin_reaction_and_keep_the_hinge_torque():
    """An aerodynamic load given as a force and its moment about the hinge point (rotor frame, deployed, at the reference
    speed) turns with the blade and scales with Omega²: its hinge component is the scalar input, the joint reaction loses
    it (so the friction capacity follows), and the drive must add its moment about the shaft. Without the vectors the
    model is unchanged."""
    blade = _planar()
    a = blade._a
    F0, M0 = np.array([0.3, -0.1, 0.8]), np.array([0.004, -0.002, 0.001])
    ref, om, th = 200.0, 150.0, 0.4
    aero = shc.AeroHingeMoment(float(a @ M0), ref, "held", force_n=tuple(F0), moment_about_hinge_nm=tuple(M0))
    friction = shc.HingeFriction(0.3, 0.2, 0.002, 0.004, couple_factor=1.0)
    with_vectors = shc.HingeModel(blade, friction=friction, aero=aero)
    scalar_only = shc.HingeModel(blade, friction=friction, aero=replace(aero, force_n=None, moment_about_hinge_nm=None))
    s, r = (om / ref) ** 2, _rot(a, th)
    fa, ma = r @ F0 * s, r @ M0 * s
    t_v, t_s = shc.static_torques(with_vectors, om, 0.0, th), shc.static_torques(scalar_only, om, 0.0, th)
    assert t_v["aero_nm"] == pytest.approx(t_s["aero_nm"]) and t_v["aero_nm"] == pytest.approx(float(a @ M0) * s)
    f0, m0 = shc.joint_wrench(blade, om, 0.0, th, 0.0, 0.0)
    f1, m1 = shc.joint_wrench(blade, om, 0.0, th, 0.0, 0.0, aero_force_n=fa, aero_moment_nm=ma)
    assert np.allclose(f1, f0 - fa) and np.allclose(m1, m0 - ma)
    na, mz = float(f1 @ a), float(m1 @ a)
    assert t_v["pin_force_axial_n"] == pytest.approx(na)
    assert t_v["pin_force_radial_n"] == pytest.approx(math.sqrt(float(f1 @ f1) - na * na))
    assert t_v["pin_couple_nm"] == pytest.approx(math.sqrt(float(m1 @ m1) - mz * mz))
    assert t_v["friction_static_capacity_nm"] == pytest.approx(
        0.3 * (t_v["pin_force_radial_n"] * 0.002 + abs(na) * 0.004 + t_v["pin_couple_nm"]))
    assert t_v["friction_static_capacity_nm"] != pytest.approx(t_s["friction_static_capacity_nm"])
    p = np.array(blade.hinge_point_m)
    assert t_v["aero_shaft_torque_nm"] == pytest.approx(-float(ma[2] + np.cross(p, fa)[2]))
    assert t_s["aero_shaft_torque_nm"] == 0.0                     # a scalar hinge moment alone states no shaft torque
    with pytest.raises(ValueError):                                # the scalar must be the vectors' hinge component
        shc.HingeModel(blade, aero=replace(aero, deployed_nm=float(a @ M0) + 1e-3))
    with pytest.raises(ValueError):
        shc.AeroHingeMoment(0.0, ref, "held", force_n=(1.0, 0.0, 0.0))


def test_the_pin_holds_a_resting_blade_against_the_aerodynamic_load_alone():
    """Independent of the wrench algebra: with no rotation, acceleration or gravity the blade is in equilibrium under the
    aerodynamic force and its moment about the hinge point and the joint's reaction alone, so the joint supplies exactly
    their opposite (the force acts at the hinge point: no moment of its own about it)."""
    pts, ms = _cloud()
    blade = _blade(pts, ms)
    fa, ma = np.array([0.2, -0.4, 0.7]), np.array([0.003, 0.001, -0.002])
    for th in (0.0, 0.6, 1.2):
        f, m = shc.joint_wrench(blade, 0.0, 0.0, th, 0.0, 0.0, aero_force_n=fa, aero_moment_nm=ma)
        assert np.allclose(f, -fa, atol=1e-15) and np.allclose(m, -ma, atol=1e-15)


def test_aerodynamic_vectors_through_a_run_on_a_tilted_pin_follow_the_folded_law():
    """A whole cycle on a tilted pin with the aerodynamic force and moment and a fading folded law: the energy balance
    closes and the reported drive torque of the aerodynamic load is that load's moment about the shaft, turned with the
    blade and scaled by (Omega/Omega_ref)² and the folded factor at every output sample."""
    pts, ms = _cloud()
    blade = _blade(pts, ms)
    a, P = TILT_N, np.array(TILT_P)
    F0, M0 = np.array([0.05, -0.02, 0.4]), np.array([0.002, -0.001, 0.0015])
    ref = 150.0
    aero = shc.AeroHingeMoment(float(a @ M0), ref, "cosine_fade", force_n=tuple(F0), moment_about_hinge_nm=tuple(M0))
    model = shc.HingeModel(blade, friction=_friction(), aero=aero)
    out = shc.run_cycle(model, shc.ramp_cycle(ref, rise_s=0.5, hold_s=0.3, fall_s=1.0, tail_s=0.5), blade.theta_max_rad)
    assert out["checks"]["energy"]["relative_residual"] < 1e-6
    s = out["series"]
    assert "aero_shaft_torque_nm" in s and np.any(np.abs(s["aero_shaft_torque_nm"]) > 0)
    for i in np.linspace(0, len(s["t_s"]) - 1, 25).astype(int):
        th, om = float(s["theta_rad"][i]), float(s["omega_rad_s"][i])
        k = (om / ref) ** 2 * max(math.cos(th), 0.0)
        fa, ma = _rot(a, th) @ F0 * k, _rot(a, th) @ M0 * k
        assert s["aero_shaft_torque_nm"][i] == pytest.approx(-float(ma[2] + np.cross(P, fa)[2]), abs=1e-12)
        assert s["torque_aero_nm"][i] == pytest.approx(float(a @ M0) * k, abs=1e-12)


def test_the_folded_stop_can_take_its_own_restitution_and_the_open_stop_keeps_the_common_one():
    """A planar blade at rest on a horizontal shaft swings from 10 deg under gravity into its folded stop: with a folded-stop
    restitution of 0.5 it leaves that stop at half its arrival speed (a quarter of the energy kept); the open stop keeps the
    common value (0: it captures). Unset, the folded stop uses the common value, as before."""
    P = np.array([0.0, 0.1, 0.0])
    blade = shc.OuterBlade(0.003, tuple(P + [0.0, 0.03, 0.0]), tuple(map(tuple, 2e-7 * np.eye(3))), tuple(P), (0.0, 0.0, 1.0), math.radians(80.0))
    base = shc.HingeModel(blade, gravity_shaft_frame_m_s2=(-shc.G0, 0.0, 0.0), psi0_rad=math.radians(10.0), restitution=0.0)
    hist = shc.SpeedHistory((0.0, 1.5), (0.0, 0.0))
    own = shc.run_cycle(replace(base, restitution_folded=0.5), hist, math.radians(10.0))
    folded = [e for e in own["events"] if e["kind"] == "impact_folded"]
    assert folded and folded[0]["restitution"] == 0.5
    assert folded[0]["energy_dissipated_j"] == pytest.approx(0.75 * folded[0]["pre_impact_kinetic_energy_j"])
    assert own["checks"]["energy"]["relative_residual"] < 1e-6
    opening = replace(base, gravity_shaft_frame_m_s2=(shc.G0, 0.0, 0.0), restitution_folded=0.5)      # gravity now opens it
    opened = [e for e in shc.run_cycle(opening, hist, math.radians(10.0))["events"] if e["kind"] == "impact_open"]
    assert opened and all(e["restitution"] == 0.0 for e in opened)    # the open stop keeps the common value
    same = shc.run_cycle(base, hist, math.radians(10.0))
    first = next(e for e in same["events"] if e["kind"] == "impact_folded")
    assert first["restitution"] == 0.0 and first["energy_dissipated_j"] == pytest.approx(first["pre_impact_kinetic_energy_j"])
    with pytest.raises(ValueError, match="restitution_folded"):
        replace(base, restitution_folded=1.5)


def test_an_impact_states_its_outgoing_speed_what_follows_and_a_zero_speed_departure_is_not_a_rebound():
    """A stop impact records the outgoing speed after restitution and capture, whether a positive restitution was captured
    below the capture speed, the state the blade lands in and the release margin at zero speed on the stop. Restitution 0 on a
    stop that holds the load seats the blade; with the load beyond the stop's static capacity the blade departs at once at zero
    speed (not a rebound); a positive restitution leaves at minus e times the arrival speed until the outgoing speed falls below
    the capture speed, and that last impact is captured and seats."""
    P = np.array([0.0, 0.1, 0.0])
    keys = ("post_impact_speed_rad_s", "captured", "post_impact_state", "departs_at_zero_speed", "release_margin_nm")

    def first_folded(model, theta0_deg, thd0=0.0, end_s=1.5):
        res = shc.run_cycle(model, shc.SpeedHistory((0.0, end_s), (0.0, 0.0)), math.radians(theta0_deg), thd0)
        return [e for e in res["events"] if e["kind"] == "impact_folded"], res

    blade = shc.OuterBlade(0.003, tuple(P + [0.0, 0.03, 0.0]), tuple(map(tuple, 2e-7 * np.eye(3))), tuple(P), (0.0, 0.0, 1.0), math.radians(60.0))
    closing = shc.HingeModel(blade, gravity_shaft_frame_m_s2=(-shc.G0, 0.0, 0.0), psi0_rad=math.radians(10.0), restitution=0.0)
    imp, _ = first_folded(closing, 10.0)
    assert {k: imp[0][k] for k in keys[:4]} == {"post_impact_speed_rad_s": 0.0, "captured": False, "post_impact_state": "seated_folded",
                                                 "departs_at_zero_speed": False} and imp[0]["release_margin_nm"] < 0
    opening = replace(closing, gravity_shaft_frame_m_s2=(shc.G0, 0.0, 0.0))        # thrown onto the stop against gravity
    imp, res = first_folded(opening, 20.0, 20.0)
    assert imp[0]["post_impact_speed_rad_s"] == 0.0 and imp[0]["departs_at_zero_speed"] and imp[0]["post_impact_state"] == "free"
    assert imp[0]["release_margin_nm"] == pytest.approx(-imp[0]["gravity_nm"]) and imp[0]["release_margin_nm"] > 1e-4   # no friction
    assert [e["kind"] for e in res["events"]][:3] == ["impact_folded", "impact_open", "seat_open"]     # it opens all the way
    imp, _ = first_folded(replace(closing, restitution=0.5), 10.0, end_s=3.0)
    bounce, last = imp[0], imp[-1]
    assert bounce["post_impact_speed_rad_s"] == pytest.approx(-0.5 * bounce["pre_impact_speed_rad_s"]) and bounce["post_impact_state"] == "free"
    assert not bounce["departs_at_zero_speed"] and not bounce["captured"]
    assert last["captured"] and last["post_impact_speed_rad_s"] == 0.0 and last["post_impact_state"] == "seated_folded"
    assert abs(last["pre_impact_speed_rad_s"]) * 0.5 < shc.CAPTURE_SPEED_RAD_S
    # the open stop uses the folding margin: thrown open against folding gravity it departs at once toward folding (margin > 0);
    # reached under opening gravity it seats there (margin < 0)
    res = shc.run_cycle(closing, shc.SpeedHistory((0.0, 1.5), (0.0, 0.0)), math.radians(30.0), -20.0)
    hit = next(e for e in res["events"] if e["kind"] == "impact_open")
    assert hit["departs_at_zero_speed"] and hit["post_impact_state"] == "free" and hit["release_margin_nm"] > 1e-4 and hit["release_gravity_nm"] > 0
    res = shc.run_cycle(opening, shc.SpeedHistory((0.0, 1.5), (0.0, 0.0)), math.radians(20.0), 20.0)
    hit = next(e for e in res["events"] if e["kind"] == "impact_open")
    assert hit["post_impact_state"] == "seated_open" and not hit["departs_at_zero_speed"] and hit["release_margin_nm"] < 0


def test_recording_what_follows_an_impact_leaves_the_trajectory_unchanged():
    """The event kinds and times of three runs equal those of the module before the impact fields were added (c1f0b8b): a
    bounce series, a blade thrown onto the folded stop against gravity and one thrown onto the open stop."""
    P = np.array([0.0, 0.1, 0.0])
    blade = shc.OuterBlade(0.003, tuple(P + [0.0, 0.03, 0.0]), tuple(map(tuple, 2e-7 * np.eye(3))), tuple(P), (0.0, 0.0, 1.0), math.radians(60.0))
    closing = shc.HingeModel(blade, gravity_shaft_frame_m_s2=(-shc.G0, 0.0, 0.0), psi0_rad=math.radians(10.0), restitution=0.0)
    opening = replace(closing, gravity_shaft_frame_m_s2=(shc.G0, 0.0, 0.0))
    runs = {"bounce": (replace(closing, restitution=0.5), 10.0, 0.0, 3.0), "fold": (opening, 20.0, 20.0, 1.5), "open": (closing, 30.0, -20.0, 1.5)}
    got = {k: shc.run_cycle(m, shc.SpeedHistory((0.0, T), (0.0, 0.0)), math.radians(th), thd) for k, (m, th, thd, T) in runs.items()}
    pinned = {"fold": [("impact_folded", 0.046144), ("impact_open", 0.167684), ("seat_open", 0.167684)],
              "open": [("impact_open", 0.033714), ("impact_folded", 0.120373), ("seat_folded", 0.120373)]}
    for k, ev in pinned.items():
        assert [e["kind"] for e in got[k]["events"]] == [x[0] for x in ev]
        assert [e["t_s"] for e in got[k]["events"]] == pytest.approx([x[1] for x in ev], abs=1e-6)
    bounce = got["bounce"]["events"]
    assert len(bounce) == 31 and got["bounce"]["summary"]["final_state"] == "seated_folded"
    assert [(e["kind"], round(e["t_s"], 6)) for e in bounce[:6]] == [("release", 0.0), ("impact_folded", 0.081516), ("reversal", 0.141452),
                                                                   ("impact_folded", 0.201387), ("reversal", 0.240442), ("impact_folded", 0.279496)]
