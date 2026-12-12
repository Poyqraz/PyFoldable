"""One complete fold cycle of a rigid outer blade on a hinge pin of general direction, with real static friction.

Separate contract from ``fold_cycle`` (pin parallel to the shaft, regularised friction, compliant stops) and from
``mechanism_transient`` (planar, first-contact terminal): nothing here changes their meaning. Explicit SI throughout.

Frames and signs
----------------
Rotor frame: origin on the shaft axis, z along the shaft; the frame turns with the prescribed shaft speed Omega(t)
about +z (Omega may be negative), rotor phase psi(t) = psi0 + ∫Omega dt. Inner blade and hub are prescribed with the
shaft. The outer blade is one rigid body (mass m, centre of mass c0 and inertia tensor I0 about it, both at fold
angle 0) turning by the fold angle theta about the unit axis a = fold_sign·n through the hinge point P:

    r(theta) = P + R_a(theta) (r0 − P),      theta = 0 deployed (open stop),  theta > 0 folded,  theta ≤ theta_max.

Every torque below is the generalised load on theta (N·m about a): positive folds (closes), negative deploys (opens).

Equation of motion (Lagrange, prescribed Omega)
-----------------------------------------------
With d = c − P, I_c(theta) = R I0 Rᵀ and the inertial angular velocity Omega·z + theta'·a:

    T = ½ J_n theta'² + Omega theta' h(theta) + ½ Omega² J_z(theta)
    J_n = a·I0·a + m |a × d|²                                  (about the hinge axis, constant)
    J_z = z·I_c·z + m (c_x² + c_y²)                            (outer blade about the shaft axis)
    h   = m (z × c)·(a × d) + z·I_c·a                          (coupling; a·(angular momentum about P per unit Omega))
    J_n theta'' = ½ Omega² dJ_z/dtheta − Omega' h(theta) + Q
    dJ_z/dtheta = 2 z·(a × I_c z) + 2 m (z × c)·(z × (a × d))

The first term is the centrifugal torque, the second the angular-acceleration (Euler) torque; the Coriolis force has
no moment about the hinge axis. For a ∥ z they reduce to the planar m Omega² P·(z × d) and −Omega'(J_n + m P·d);
``planar_formula_error`` returns what that planar form misses for a tilted pin. The tests check the equation against
finite differences of the kinetic energy of sampled mass points and against Newton–Euler on those points.

Generalised loads Q (each reported separately)
----------------------------------------------
* gravity: a vector fixed in the non-rotating shaft frame (the rotor frame at psi = 0), turned into the rotor frame;
* aerodynamic hinge moment: an input. A deployed value at a reference speed scaled with Omega² (a constant
  advance-ratio assumption) times a declared factor for folded angles: ``zero`` (linear fade to zero over the deployed
  band), ``cosine_fade``, ``held``, a ``table``, or ``unresolved`` (not a number away from deployed; a run refuses it);
  Optionally the load itself (force and moment about the hinge point, turning with the blade): it then enters the pin
  reaction, and the drive torque it demands is reported; without it only the hinge moment is an input;
* Coulomb friction with a static state: capacity = mu·(N_radial·r_pin + |N_axial|·r_face + couple_factor·|M_pin|)
  + constant drag, from the pin reaction of the rigid body (``joint_wrench``): exact at rest, and while slipping the
  reaction at the frictionless acceleration (one pass, no iteration). Stop and spring act as pure couples and do not
  change the pin reaction here;
* torsion return spring toward folded: k·(theta_max + preload − theta), with its own constant friction if given;
* rigid unilateral stops at 0 and theta_max: a seated state with a contact torque ≥ 0, a declared restitution at
  impact (default 0: capture). No contact compliance is invented: impact stress stays unresolved.

States and events: ``free`` (slipping, integrated with ``solve_ivp`` and terminal events), ``stuck``, ``seated_open``,
``seated_folded`` (theta fixed exactly, left when the load passes the breakaway capacity). The shaft torque this
blade demands of the drive is an output: a prescribed speed history can demand any torque, a real motor may not
deliver it. Results are conditional on the prescribed history and the declared inputs; ``physical_qualification`` is
false.
"""
from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import dataclass, replace

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

MODEL_ID = "pyfoldable.dynamics.skew_hinge_cycle/1"
G0 = 9.80665
RPM = 2.0 * math.pi / 60.0
FREE, STUCK, SEATED_OPEN, SEATED_FOLDED = 0, 1, 2, 3
STATE_NAMES = {FREE: "free", STUCK: "stuck", SEATED_OPEN: "seated_open", SEATED_FOLDED: "seated_folded"}
AERO_SCENARIOS = ("zero", "cosine_fade", "held", "table", "unresolved")
CAPTURE_SPEED_RAD_S = 1.0e-3      # with restitution > 0 a slower rebound is captured: ends the geometric bounce series
REFINEMENT_LIMITS = {"final_angle_rad": 1.0e-4, "event_time_s": 1.0e-3}
SERIES = ("t_s", "omega_rad_s", "omega_dot_rad_s2", "psi_rad", "theta_rad", "theta_dot_rad_s", "theta_ddot_rad_s2",
          "torque_centrifugal_nm", "torque_euler_nm", "torque_gravity_nm", "torque_aero_nm", "torque_spring_nm",
          "torque_friction_nm", "torque_stop_nm", "net_non_friction_nm", "friction_static_capacity_nm",
          "pin_force_radial_n", "pin_force_axial_n", "pin_couple_nm", "shaft_torque_nm", "aero_shaft_torque_nm", "state")


# ----------------------------------------------------------------------------------------------- inputs
def _finite(name, value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")
    return float(value)


def _vec3(name, value):
    v = np.array(value, dtype=float)
    if v.shape != (3,) or not np.all(np.isfinite(v)):
        raise ValueError(f"{name} must be three finite numbers.")
    return v


def _cross(u, v):
    return np.array([u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]])


@dataclass(frozen=True)
class OuterBlade:
    """Rigid outer blade in the rotor frame at fold angle 0 (kg, m, kg·m²) and its hinge."""
    mass_kg: float
    com_m: tuple
    inertia_com_kg_m2: tuple            # 3×3 about the centre of mass, positive convention
    hinge_point_m: tuple
    hinge_axis: tuple                   # unit vector n; the fold rotation is about fold_sign·n
    theta_max_rad: float                # fold-end stop
    fold_sign: int = 1

    def __post_init__(self):
        if _finite("mass_kg", self.mass_kg) <= 0:
            raise ValueError("mass_kg must be positive.")
        c0, p, n = _vec3("com_m", self.com_m), _vec3("hinge_point_m", self.hinge_point_m), _vec3("hinge_axis", self.hinge_axis)
        if abs(float(n @ n) - 1.0) > 1e-9:
            raise ValueError(f"hinge_axis must be a unit vector (|n| = {math.sqrt(float(n @ n)):.9f}); normalise it explicitly.")
        if self.fold_sign not in (1, -1) or isinstance(self.fold_sign, bool):
            raise ValueError("fold_sign must be +1 or -1.")
        if not 0 < _finite("theta_max_rad", self.theta_max_rad) <= math.pi:
            raise ValueError("theta_max_rad must lie in (0, pi].")
        i0 = np.array(self.inertia_com_kg_m2, dtype=float)
        if i0.shape != (3, 3) or not np.all(np.isfinite(i0)):
            raise ValueError("inertia_com_kg_m2 must be a finite 3×3 tensor.")
        scale = float(np.abs(i0).max())
        if np.abs(i0 - i0.T).max() > 1e-9 * scale or (scale and np.linalg.eigvalsh(0.5 * (i0 + i0.T)).min() < -1e-9 * scale):
            raise ValueError("inertia_com_kg_m2 must be a symmetric, positive semi-definite inertia tensor.")
        a = self.fold_sign * n
        d0 = c0 - p
        ad0 = _cross(a, d0)
        k = np.array([[0.0, -a[2], a[1]], [a[2], 0.0, -a[0]], [-a[1], a[0], 0.0]])
        for name, value in (("_a", a), ("_p", p), ("_d0", d0), ("_i0", 0.5 * (i0 + i0.T)), ("_k", k), ("_k2", k @ k),
                            ("_jn", float(a @ i0 @ a + self.mass_kg * (ad0 @ ad0)))):
            object.__setattr__(self, name, value)
        if self._jn <= 0:
            raise ValueError("The inertia about the hinge axis must be positive (a point mass on the hinge line cannot fold).")


@dataclass(frozen=True)
class HingeFriction:
    """Coulomb friction at the pin: bearing friction at the pin radius, face friction at an effective face radius."""
    mu_static: float
    mu_kinetic: float
    pin_radius_m: float
    face_radius_m: float
    drag_torque_nm: float = 0.0         # constant, e.g. a clamped stack: holds statically and opposes motion
    couple_factor: float = 0.0          # friction lever per unit pin couple (0: the couple across the pin is not counted)

    def __post_init__(self):
        values = [_finite(k, getattr(self, k)) for k in ("mu_static", "mu_kinetic", "pin_radius_m", "face_radius_m",
                                                         "drag_torque_nm", "couple_factor")]
        if min(values) < 0:
            raise ValueError("Friction coefficients, radii, drag torque and couple factor must be non-negative.")
        if self.mu_static < self.mu_kinetic:
            raise ValueError("mu_static must not be smaller than mu_kinetic.")


@dataclass(frozen=True)
class ReturnSpring:
    """Torsion spring toward folded: torque = stiffness·(theta_max + preload_angle − theta) ≥ 0 over the travel."""
    stiffness_nm_per_rad: float
    preload_angle_rad: float
    friction_nm: float = 0.0            # the spring's own constant friction torque

    def __post_init__(self):
        if min(_finite(k, getattr(self, k)) for k in ("stiffness_nm_per_rad", "preload_angle_rad", "friction_nm")) < 0:
            raise ValueError("Spring stiffness, preload angle and friction must be non-negative.")


@dataclass(frozen=True)
class AeroHingeMoment:
    """Input aerodynamic hinge moment: the deployed value at a reference speed, and a declared folded-angle bound."""
    deployed_nm: float                  # generalised load on theta at theta = 0 and the reference speed
    reference_omega_rad_s: float
    folded_scenario: str                # one of AERO_SCENARIOS; there is no default
    deployed_band_rad: float = math.radians(5.0)
    table_theta_rad: tuple = ()
    table_factor: tuple = ()
    label: str = ""
    # optional: the load itself, rotor-frame components on the deployed blade at the reference speed (it turns with the
    # blade): with them the force and its moment across the pin enter the pin reaction, hence the friction capacity, and
    # the drive torque the load demands is reported. ``deployed_nm`` must then be the moment's hinge component. Like the
    # scalar, the vectors scale with (Omega/Omega_ref)²: they describe one sense of rotation (the in-plane drag does not
    # turn round with Omega), so a run in the other sense needs its own vectors.
    force_n: tuple | None = None
    moment_about_hinge_nm: tuple | None = None

    def __post_init__(self):
        if (self.force_n is None) != (self.moment_about_hinge_nm is None):
            raise ValueError("Give the aerodynamic force and its moment about the hinge point together, or neither.")
        if self.force_n is not None:
            object.__setattr__(self, "force_n", tuple(_vec3("force_n", self.force_n)))
            object.__setattr__(self, "moment_about_hinge_nm", tuple(_vec3("moment_about_hinge_nm", self.moment_about_hinge_nm)))
        _finite("deployed_nm", self.deployed_nm)
        if _finite("reference_omega_rad_s", self.reference_omega_rad_s) == 0 or _finite("deployed_band_rad", self.deployed_band_rad) <= 0:
            raise ValueError("The reference speed must be non-zero and the deployed band positive.")
        if self.folded_scenario not in AERO_SCENARIOS:
            raise ValueError(f"folded_scenario must be one of {AERO_SCENARIOS}; missing folded data is 'unresolved', never zero.")
        if self.folded_scenario == "table":
            th, f = np.array(self.table_theta_rad, dtype=float), np.array(self.table_factor, dtype=float)
            if th.size < 2 or th.shape != f.shape or not (np.all(np.isfinite(th)) and np.all(np.isfinite(f))) or np.any(np.diff(th) <= 0):
                raise ValueError("The folded-aero table needs increasing angles and one finite factor per angle.")
            if th[0] != 0.0 or f[0] != 1.0:
                raise ValueError("The folded-aero table must start at angle 0 with factor 1 (the deployed value is the input).")


def aero_factor(aero, theta_rad):
    """Factor on the deployed aerodynamic hinge moment at fold angle theta (not a number where it is unresolved)."""
    s = aero.folded_scenario
    if s == "held":
        return 1.0
    if s == "cosine_fade":
        return max(math.cos(theta_rad), 0.0)
    if s == "zero":
        return min(max(1.0 - theta_rad / aero.deployed_band_rad, 0.0), 1.0)
    if s == "table":
        return float(np.interp(theta_rad, aero.table_theta_rad, aero.table_factor))
    return 1.0 if theta_rad <= aero.deployed_band_rad else math.nan


@dataclass(frozen=True)
class SpeedHistory:
    """Prescribed shaft speed, piecewise linear in time (rad/s at the knots). Not a motor response."""
    times_s: tuple
    omegas_rad_s: tuple
    label: str = ""

    def __post_init__(self):
        t = [_finite("times_s", v) for v in self.times_s]
        w = [_finite("omegas_rad_s", v) for v in self.omegas_rad_s]
        if len(t) < 2 or len(t) != len(w):
            raise ValueError("A speed history needs at least two knots and one speed per knot.")
        if any(b <= a for a, b in zip(t, t[1:])):
            raise ValueError("times_s must be strictly increasing (an abrupt change is a ramp of stated duration).")
        psi = [0.0]
        for i in range(len(t) - 1):
            psi.append(psi[-1] + 0.5 * (w[i] + w[i + 1]) * (t[i + 1] - t[i]))
        for name, value in (("times_s", tuple(t)), ("omegas_rad_s", tuple(w)), ("_psi", tuple(psi))):
            object.__setattr__(self, name, value)

    def segment(self, t):
        return min(max(bisect_right(self.times_s, t) - 1, 0), len(self.times_s) - 2)

    def state(self, t, segment=None):
        """(Omega, dOmega/dt, ∫Omega dt) at t; at a knot the following segment unless ``segment`` says otherwise."""
        i = self.segment(t) if segment is None else segment
        t0, w0 = self.times_s[i], self.omegas_rad_s[i]
        od = (self.omegas_rad_s[i + 1] - w0) / (self.times_s[i + 1] - t0)
        s = t - t0
        return w0 + od * s, od, self._psi[i] + w0 * s + 0.5 * od * s * s

    def definition(self):
        seg = [{"t_start_s": t0, "duration_s": t1 - t0, "omega_start_rad_s": w0, "omega_end_rad_s": w1,
                "rpm_start": w0 / RPM, "rpm_end": w1 / RPM, "acceleration_rad_s2": (w1 - w0) / (t1 - t0)}
               for t0, t1, w0, w1 in zip(self.times_s, self.times_s[1:], self.omegas_rad_s, self.omegas_rad_s[1:])]
        return {"label": self.label, "kind": "prescribed speed history (piecewise linear), not a motor response",
                "duration_s": self.times_s[-1] - self.times_s[0], "peak_rpm": max(abs(w) for w in self.omegas_rad_s) / RPM,
                "segments": seg}


def _history(omega0, segments, label):
    t, w = [0.0], [float(omega0)]
    for duration, omega in segments:
        if _finite("duration", duration) < 0:
            raise ValueError("Durations must be non-negative.")
        if duration == 0:
            if omega != w[-1]:
                raise ValueError("A speed change needs a positive duration (state the ramp time of an abrupt change).")
            continue
        t.append(t[-1] + duration)
        w.append(float(omega))
    return SpeedHistory(tuple(t), tuple(w), label)


def ramp_cycle(omega_rad_s, rise_s, hold_s, fall_s, lead_s=0.0, tail_s=0.0, omega_end_rad_s=0.0, label=None):
    """Rest, linear rise, hold, linear fall to ``omega_end``, tail."""
    label = label or f"linear rise {rise_s:g} s, hold {hold_s:g} s, linear fall {fall_s:g} s"
    return _history(0.0, ((lead_s, 0.0), (rise_s, omega_rad_s), (hold_s, omega_rad_s), (fall_s, omega_end_rad_s),
                          (tail_s, omega_end_rad_s)), label)


def abrupt_reduction(omega_from_rad_s, omega_to_rad_s, duration_s, hold_before_s, hold_after_s):
    """A commanded step down, represented as a fast linear ramp of the stated duration."""
    label = (f"abrupt commanded reduction as a linear ramp of {duration_s:g} s: a numerical comparison, "
             "not the response of a motor and controller")
    return _history(omega_from_rad_s, ((hold_before_s, omega_from_rad_s), (duration_s, omega_to_rad_s),
                                       (hold_after_s, omega_to_rad_s)), label)


def stop_restart(omega_rad_s, rise_s, hold_s, fall_s, pause_s, restart_rise_s=None, restart_hold_s=0.0):
    """Rise, hold, fall to rest, pause, rise again, hold."""
    again = rise_s if restart_rise_s is None else restart_rise_s
    label = f"rise {rise_s:g} s, hold {hold_s:g} s, fall {fall_s:g} s, pause {pause_s:g} s, restart {again:g} s"
    return _history(0.0, ((rise_s, omega_rad_s), (hold_s, omega_rad_s), (fall_s, 0.0), (pause_s, 0.0),
                          (again, omega_rad_s), (restart_hold_s, omega_rad_s)), label)


@dataclass(frozen=True)
class HingeModel:
    """One outer blade with its hinge elements. ``None`` means the element is not modelled (and is reported so)."""
    blade: OuterBlade
    friction: HingeFriction | None = None
    spring: ReturnSpring | None = None
    aero: AeroHingeMoment | None = None
    gravity_shaft_frame_m_s2: tuple | None = None       # gravity in the non-rotating shaft frame (z along the shaft)
    psi0_rad: float = 0.0
    restitution: float = 0.0                            # declared, at both stops; 0 captures
    restitution_folded: float | None = None             # declared at the folded stop only; None: the common value

    def __post_init__(self):
        for name, kind in (("blade", OuterBlade), ("friction", HingeFriction), ("spring", ReturnSpring), ("aero", AeroHingeMoment)):
            value = getattr(self, name)
            if not isinstance(value, kind) and (name == "blade" or value is not None):
                raise ValueError(f"{name} must be a validated {kind.__name__}.")
        if self.gravity_shaft_frame_m_s2 is not None:
            object.__setattr__(self, "gravity_shaft_frame_m_s2", tuple(_vec3("gravity_shaft_frame_m_s2", self.gravity_shaft_frame_m_s2)))
        _finite("psi0_rad", self.psi0_rad)
        if not 0 <= _finite("restitution", self.restitution) <= 1:
            raise ValueError("restitution must lie in [0, 1].")
        if self.restitution_folded is not None and not 0 <= _finite("restitution_folded", self.restitution_folded) <= 1:
            raise ValueError("restitution_folded must lie in [0, 1].")
        a = self.aero
        if a is not None and a.moment_about_hinge_nm is not None:
            hinge = float(self.blade._a @ np.array(a.moment_about_hinge_nm))
            if abs(hinge - a.deployed_nm) > 1e-12 + 1e-9 * max(abs(hinge), abs(a.deployed_nm)):
                raise ValueError(f"The aerodynamic hinge moment {a.deployed_nm!r} N·m is not the given moment's hinge component {hinge!r} N·m.")


# ---------------------------------------------------------------------------------------------- rigid body
class _Geometry:
    __slots__ = ("r", "c", "d", "ic", "ad", "aad", "jz", "djz", "h", "dh")


def _geometry(blade, theta):
    """Pose-dependent inertia terms at fold angle theta (module docstring for the formulas)."""
    a, m = blade._a, blade.mass_kg
    r = np.eye(3) + math.sin(theta) * blade._k + (1.0 - math.cos(theta)) * blade._k2
    g = _Geometry()
    g.r = r
    g.d = r @ blade._d0
    g.c = blade._p + g.d
    g.ic = r @ blade._i0 @ r.T
    g.ad = _cross(a, g.d)
    g.aad = _cross(a, g.ad)
    ica = g.ic @ a
    zc = (-g.c[1], g.c[0])                                    # z × c, in-plane components
    g.jz = float(g.ic[2, 2] + m * (g.c[0] ** 2 + g.c[1] ** 2))
    g.djz = float(2.0 * _cross(a, g.ic[:, 2])[2] + 2.0 * m * (g.c[0] * g.ad[0] + g.c[1] * g.ad[1]))
    g.h = float(m * (zc[0] * g.ad[0] + zc[1] * g.ad[1]) + ica[2])
    g.dh = float(m * (zc[0] * g.aad[0] + zc[1] * g.aad[1]) + _cross(a, ica)[2])
    return g


def hinge_inertia(blade):
    """J_n [kg·m²]: the outer blade about the hinge axis."""
    return blade._jn


def kinetic_energy(blade, theta_rad, theta_dot_rad_s, omega_rad_s):
    """Inertial kinetic energy of the outer blade [J]."""
    g = _geometry(blade, theta_rad)
    return 0.5 * blade._jn * theta_dot_rad_s ** 2 + omega_rad_s * theta_dot_rad_s * g.h + 0.5 * omega_rad_s ** 2 * g.jz


def inertial_torques(blade, omega_rad_s, omega_dot_rad_s2, theta_rad):
    """(centrifugal, Euler) generalised torques on theta [N·m]: ½ Omega² dJ_z/dtheta and −Omega' h."""
    g = _geometry(blade, theta_rad)
    return 0.5 * omega_rad_s ** 2 * g.djz, -omega_dot_rad_s2 * g.h


def _wrench(blade, g, om, od, thd, thdd, grot, fa=None, ma=None):
    a, m = blade._a, blade.mass_kg
    c = g.c
    acc = np.array([-od * c[1] - om * om * c[0] - 2.0 * om * thd * g.ad[1], od * c[0] - om * om * c[1] + 2.0 * om * thd * g.ad[0], 0.0])
    acc += thdd * g.ad + thd * thd * g.aad
    force = m * (acc - grot) if grot is not None else m * acc
    w = np.array([thd * a[0], thd * a[1], om + thd * a[2]])
    alpha = np.array([thdd * a[0] - thd * om * a[1], thdd * a[1] + thd * om * a[0], od + thdd * a[2]])   # inertial rate of w; a turns with the rotor
    moment = g.ic @ alpha + _cross(w, g.ic @ w) + _cross(g.d, force)
    if fa is not None:                                  # the aerodynamic load carries its share: the joint transmits the rest
        force, moment = force - fa, moment - ma
    return force, moment


def joint_wrench(blade, omega_rad_s, omega_dot_rad_s2, theta_rad, theta_dot_rad_s, theta_ddot_rad_s2, gravity_rotor_m_s2=None,
                 aero_force_n=None, aero_moment_nm=None):
    """Force [N] and moment about the hinge point [N·m] the joint (pin, stop, friction, spring, any other hinge load)
    transmits to the outer blade for the given motion, rotor-frame components (Newton–Euler; gravity and, when given,
    the aerodynamic force and its moment about the hinge point are taken off). The moment along the hinge axis is the
    total hinge load of the equation of motion."""
    grot = None if gravity_rotor_m_s2 is None else _vec3("gravity_rotor_m_s2", gravity_rotor_m_s2)
    if (aero_force_n is None) != (aero_moment_nm is None):
        raise ValueError("Give the aerodynamic force and its moment together, or neither.")
    fa = None if aero_force_n is None else _vec3("aero_force_n", aero_force_n)
    ma = None if aero_moment_nm is None else _vec3("aero_moment_nm", aero_moment_nm)
    return _wrench(blade, _geometry(blade, theta_rad), omega_rad_s, omega_dot_rad_s2, theta_dot_rad_s, theta_ddot_rad_s2, grot, fa, ma)


def planar_formula_error(blade, thetas_rad):
    """What the planar (pin parallel to the shaft) torque formulas miss for this blade's hinge axis.

    The planar counterpart is the same body on a pin through the same point, parallel to the shaft with the same
    fold sense: its centrifugal torque is the sine formula m Omega² P·(z × d) and its Euler coefficient J_n + m P·d.
    Errors are tilted minus planar; the fractions are relative to the largest exact magnitude over the angles."""
    az = blade._a[2]
    if az == 0:
        raise ValueError("A hinge axis normal to the shaft has no planar counterpart.")
    planar = replace(blade, hinge_axis=(0.0, 0.0, 1.0), fold_sign=1 if az > 0 else -1)
    exact = [_geometry(blade, float(t)) for t in thetas_rad]
    flat = [_geometry(planar, float(t)) for t in thetas_rad]
    cf, cf_p = np.array([0.5 * g.djz for g in exact]), np.array([0.5 * g.djz for g in flat])
    h, h_p = np.array([g.h for g in exact]), np.array([g.h for g in flat])
    return {"planar_counterpart": "same body and hinge point, pin parallel to the shaft, same fold sense",
            "tilt_deg": math.degrees(math.acos(min(abs(az), 1.0))), "theta_rad": [float(t) for t in thetas_rad],
            "centrifugal_exact_per_omega2": cf.tolist(), "centrifugal_planar_per_omega2": cf_p.tolist(),
            "centrifugal_error_per_omega2": (cf - cf_p).tolist(),
            "centrifugal_max_error_fraction": float(np.abs(cf - cf_p).max() / (np.abs(cf).max() or 1.0)),
            "euler_exact_h_kg_m2": h.tolist(), "euler_planar_h_kg_m2": h_p.tolist(),
            "euler_max_error_fraction": float(np.abs(h - h_p).max() / (np.abs(h).max() or 1.0)),
            "hinge_inertia_exact_kg_m2": blade._jn, "hinge_inertia_planar_kg_m2": planar._jn}


# ---------------------------------------------------------------------------------------------- loads
def _gravity_rotor(model, psi):
    gs = model.gravity_shaft_frame_m_s2
    if gs is None:
        return None
    c, s = math.cos(psi + model.psi0_rad), math.sin(psi + model.psi0_rad)
    return np.array([c * gs[0] + s * gs[1], -s * gs[0] + c * gs[1], gs[2]])


def _lever(model, force, moment):
    a = model.blade._a
    na = float(force @ a)
    nr = math.sqrt(max(float(force @ force) - na * na, 0.0))
    ma = float(moment @ a)
    mc = math.sqrt(max(float(moment @ moment) - ma * ma, 0.0))
    f = model.friction
    return (nr * f.pin_radius_m + abs(na) * f.face_radius_m + f.couple_factor * mc if f else 0.0), nr, na, mc


def _loads(model, om, od, psi, theta, thd, state, sigma=0, geom=None):
    """Every torque on theta, the pin reaction and the shaft torque for one instant in the given state."""
    b = model.blade
    g = geom or _geometry(b, theta)
    grot = _gravity_rotor(model, psi)
    cf, eu = 0.5 * om * om * g.djz, -od * g.h
    gr = b.mass_kg * float(grot @ g.ad) if grot is not None else 0.0
    aero = model.aero
    scale = (om / aero.reference_omega_rad_s) ** 2 * aero_factor(aero, theta) if aero else 0.0
    ae = aero.deployed_nm * scale if aero else 0.0
    fa = ma = None
    ae_shaft = 0.0
    if aero is not None and aero.force_n is not None and not math.isnan(scale):
        fa, ma = g.r @ np.array(aero.force_n) * scale, g.r @ np.array(aero.moment_about_hinge_nm) * scale
        ae_shaft = -float(ma[2] + _cross(b._p, fa)[2])           # what the drive must add against the load's moment about the shaft
    sp = model.spring.stiffness_nm_per_rad * (b.theta_max_rad + model.spring.preload_angle_rad - theta) if model.spring else 0.0
    net = cf + eu + gr + ae + sp
    mu_s, mu_k = (model.friction.mu_static, model.friction.mu_kinetic) if model.friction else (0.0, 0.0)
    const = (model.friction.drag_torque_nm if model.friction else 0.0) + (model.spring.friction_nm if model.spring else 0.0)
    up = down = math.nan
    if state == FREE:
        # the reaction at the frictionless acceleration sets the kinetic friction (one pass: no iteration on theta'')
        lever, nr, na, mc = _lever(model, *_wrench(b, g, om, od, thd, net / b._jn, grot, fa, ma))
        cap_s, fric, stop = mu_s * lever + const, -sigma * (mu_k * lever + const), 0.0
        thdd = (net + fric) / b._jn
    else:
        lever, nr, na, mc = _lever(model, *_wrench(b, g, om, od, 0.0, 0.0, grot, fa, ma))
        cap_s = mu_s * lever + const
        # slip must also be able to start: the kinetic friction at the start of slip must not exceed the load
        hold = max(cap_s, mu_k * _lever(model, *_wrench(b, g, om, od, 0.0, net / b._jn, grot, fa, ma))[0] + const)
        up, down, thdd = net - hold, -net - hold, 0.0
        if state == SEATED_OPEN:            # the stop takes the whole seating torque; friction only resists folding
            stop, fric = max(-net, 0.0), -max(net, 0.0)
        elif state == SEATED_FOLDED:
            stop, fric = -max(net, 0.0), max(-net, 0.0)
        else:
            stop, fric = 0.0, -net
    grav_z = b.mass_kg * (g.c[0] * grot[1] - g.c[1] * grot[0]) if grot is not None else 0.0
    shaft = od * g.jz + om * g.djz * thd + thdd * g.h + thd * thd * g.dh - grav_z        # d(L_z)/dt minus gravity about z
    return {"cf": cf, "eu": eu, "gr": gr, "ae": ae, "sp": sp, "net": net, "fric": fric, "stop": stop, "cap_s": cap_s,
            "up": up, "down": down, "thdd": thdd, "nr": nr, "na": na, "mc": mc, "shaft": shaft, "grav_z": grav_z, "ae_shaft": ae_shaft}


_PUBLIC = (("centrifugal_nm", "cf"), ("euler_nm", "eu"), ("gravity_nm", "gr"), ("aero_nm", "ae"), ("spring_nm", "sp"),
           ("net_non_friction_nm", "net"), ("friction_static_capacity_nm", "cap_s"), ("pin_force_radial_n", "nr"),
           ("pin_force_axial_n", "na"), ("pin_couple_nm", "mc"))


def static_torques(model, omega_rad_s, omega_dot_rad_s2, theta_rad, psi_rad=0.0):
    """Signed torque contributions on a blade at rest relative to the rotor at (Omega, Omega', theta), the static
    friction capacity from the pin reaction there, and the verdict without the stops: ``closes`` (net above the
    breakaway capacity toward folded), ``opens``, ``holds``, or ``unresolved`` (no aerodynamic bound declared)."""
    load = _loads(model, omega_rad_s, omega_dot_rad_s2, psi_rad, theta_rad, 0.0, STUCK)
    out = {name: load[key] for name, key in _PUBLIC}
    out["breakaway_capacity_nm"] = load["net"] - load["up"]
    out["closing_margin_nm"], out["opening_margin_nm"] = load["up"], load["down"]
    out["shaft_torque_nm"] = load["shaft"]
    out["aero_shaft_torque_nm"] = load["ae_shaft"]
    out["verdict"] = ("unresolved" if math.isnan(load["net"]) else "closes" if load["up"] > 0 else "opens" if load["down"] > 0 else "holds")
    return out


def _margins(model, omega, omega_dot, theta, psis, strict=True):
    rows = [static_torques(model, omega, omega_dot, theta, p) for p in psis]
    if strict and any(math.isnan(r["net_non_friction_nm"]) for r in rows):
        raise ValueError("The folded aerodynamic hinge moment is unresolved at this angle: declare a bound; it is not taken as zero.")
    return (min(r["closing_margin_nm"] for r in rows), min(r["opening_margin_nm"] for r in rows),
            max(r["closing_margin_nm"] for r in rows), rows)


def static_map(model, omegas_rad_s, thetas_rad, omega_dot_rad_s2=0.0, psis_rad=(0.0,)):
    """holds / opens / closes over (Omega, theta) without integrating; arrays are [i_omega][i_theta].

    Over the rotor phases given (gravity turns with psi): ``closes``/``opens`` when the margin is positive at every
    phase, ``holds`` when at none, ``mixed`` otherwise. The stops are not applied (``opens`` at theta = 0 is seating)."""
    keys = ("net_non_friction_min_nm", "net_non_friction_max_nm", "breakaway_capacity_max_nm", "verdict")
    out = {"omega_rad_s": [float(w) for w in omegas_rad_s], "theta_rad": [float(t) for t in thetas_rad],
           "omega_dot_rad_s2": omega_dot_rad_s2, "psi_rad": [float(p) for p in psis_rad], **{k: [] for k in keys}}
    for w in out["omega_rad_s"]:
        line = {k: [] for k in keys}
        for th in out["theta_rad"]:
            close_min, open_min, close_max, rows = _margins(model, w, omega_dot_rad_s2, th, psis_rad, strict=False)
            net = [r["net_non_friction_nm"] for r in rows]
            line["net_non_friction_min_nm"].append(min(net))
            line["net_non_friction_max_nm"].append(max(net))
            line["breakaway_capacity_max_nm"].append(max(r["breakaway_capacity_nm"] for r in rows))
            line["verdict"].append("unresolved" if any(math.isnan(v) for v in net) else "closes" if close_min > 0 else "opens" if open_min > 0
                                   else "holds" if close_max <= 0 and max(r["opening_margin_nm"] for r in rows) <= 0 else "mixed")
        for k in keys:
            out[k].append(line[k])
    return out


def _path(model, omega, omega_dot, psis, thetas):
    """Smallest closing margin over the path (every phase) and the first angle where the blade could be held."""
    margins = [_margins(model, omega, omega_dot, float(t), psis)[0] for t in thetas]
    held = [float(t) for t, v in zip(thetas, margins) if not v > 0]
    return min(margins), (held[0] if held else None)


def release_speed(model, omega_max_rad_s, omega_dot_rad_s2=0.0, psis_rad=(0.0,), samples=400):
    """Speed below which a blade seated on the open stop is released (the folding load passes the breakaway capacity
    at some rotor phase), searching down from ``omega_max``; and whether the load then exceeds the static capacity
    along the whole path at that speed and at rest (a quasi-static statement: inertia and the falling speed are not
    in it)."""
    def margin(w):
        return _margins(model, w, omega_dot_rad_s2, 0.0, psis_rad)[2]

    grid = np.linspace(omega_max_rad_s, 0.0, samples + 1)
    values = [margin(float(w)) for w in grid]
    first = next((i for i, v in enumerate(values) if v > 0), None)
    omega = None if first is None else float(grid[0]) if first == 0 else brentq(margin, float(grid[first]), float(grid[first - 1]), xtol=1e-10)
    thetas = np.linspace(0.0, model.blade.theta_max_rad, 91)
    out = {"release_omega_rad_s": omega, "release_rpm": None if omega is None else omega / RPM,
           "released_already_at_omega_max": first == 0, "held_at_rest": not values[-1] > 0,
           "omega_dot_rad_s2": omega_dot_rad_s2, "criterion": "static: breakaway capacity at theta = 0; path with the static capacity"}
    if omega is not None:
        low, held = _path(model, omega, omega_dot_rad_s2, psis_rad, thetas[1:])
        out.update(path_clear_at_release=low > 0, first_holding_angle_at_release_rad=held)
    low, held = _path(model, 0.0, 0.0, psis_rad, thetas)
    out.update(path_clear_at_rest=low > 0, first_holding_angle_at_rest_rad=held, smallest_closing_margin_at_rest_nm=low)
    return out


def spring_window(model, omega_operating_rad_s, omega_low_rad_s, stiffness_nm_per_rad, psis_rad=(0.0,), spring_friction_nm=0.0, samples=181):
    """Window of the return spring's preload torque (its torque at the folded stop) for a given stiffness that both
    opens-and-seats at the operating speed and closes at the low speed.

    Static criterion at steady speed, on the whole path and every rotor phase given: at the operating speed the
    opening load exceeds the static capacity at every angle (the blade leaves the folded stop and cannot be held on
    the way), and at the low speed the closing load does. Inertia is ignored; a run of the cycle is the check."""
    bare = replace(model, spring=None)
    tmax = bare.blade.theta_max_rad
    low, high, at_low, at_high = -math.inf, math.inf, None, None
    for th in np.linspace(0.0, tmax, samples):
        linear = stiffness_nm_per_rad * (tmax - float(th))
        for psi in psis_rad:
            op = static_torques(bare, omega_operating_rad_s, 0.0, float(th), psi)
            lo = static_torques(bare, omega_low_rad_s, 0.0, float(th), psi)
            if math.isnan(op["net_non_friction_nm"]) or math.isnan(lo["net_non_friction_nm"]):
                raise ValueError("The folded aerodynamic hinge moment is unresolved on the path: declare a bound; it is not taken as zero.")
            need = lo["breakaway_capacity_nm"] + spring_friction_nm - lo["net_non_friction_nm"] - linear
            room = -op["net_non_friction_nm"] - op["breakaway_capacity_nm"] - spring_friction_nm - linear
            if need > low:
                low, at_low = need, float(th)
            if room < high:
                high, at_high = room, float(th)
    low = max(low, 0.0)
    k = stiffness_nm_per_rad
    return {"stiffness_nm_per_rad": k, "omega_operating_rad_s": omega_operating_rad_s, "omega_low_rad_s": omega_low_rad_s,
            "preload_torque_min_nm": low, "preload_torque_max_nm": high, "exists": bool(high > low),
            "limiting_angle_closing_rad": at_low, "limiting_angle_opening_rad": at_high,
            "deployed_torque_min_nm": low + k * tmax, "deployed_torque_max_nm": high + k * tmax,
            "preload_angle_min_rad": low / k if k > 0 else None, "preload_angle_max_rad": high / k if k > 0 else None,
            "criterion": "static capacity on the whole path at steady speed; inertia ignored"}


# ---------------------------------------------------------------------------------------------- cycle
def _declaration(model):
    f, a = model.friction, model.aero
    return {
        "model_id": MODEL_ID, "physical_qualification": False,
        "frames": "rotor frame, z along the shaft; theta about fold_sign·hinge_axis through the hinge point: 0 deployed, > 0 folded; "
                  "torques are generalised loads on theta (positive folds)",
        "equation": "J_n theta'' = ½ Omega² dJ_z/dtheta − Omega' h(theta) + gravity + aero + spring + friction + stop",
        "drive": "prescribed shaft speed history; the shaft torque is what this outer blade demands of the drive (inertial and gravity "
                 "parts); the aerodynamic shaft torque is reported apart (aero_shaft_torque_nm) when the aerodynamic force and moment are "
                 "given, and not at all otherwise: a real motor may not deliver either. No motor model, not motor-coupled",
        "friction": "not modelled (frictionless hinge)" if f is None else
                    "Coulomb with stick and slip states; capacity from the rigid-body pin reaction: exact at rest, at the frictionless "
                    "acceleration while slipping (one pass); stop and spring as pure couples; "
                    + ("pin couple not counted in the capacity" if f.couple_factor == 0 else f"pin couple counted with lever factor {f.couple_factor:g}"),
        "stops": "rigid unilateral stops at 0 and theta_max; while seated the stop takes the whole seating torque",
        "impact": (f"declared restitution {model.restitution:g}" + ("" if model.restitution_folded is None else
                   f" at the open stop and {model.restitution_folded:g} at the folded stop")
                   + f" (0 captures), rebounds below {CAPTURE_SPEED_RAD_S:g} rad/s captured; "
                   "pre-impact speed and kinetic energy reported; no contact compliance: impact stress unresolved"),
        "aero": {"included": False, "folded_bound": "not_modelled"} if a is None else
                {"included": True, "folded_bound": a.folded_scenario, "label": a.label, "deployed_nm": a.deployed_nm,
                 "reference_omega_rad_s": a.reference_omega_rad_s,
                 "speed_scaling": "deployed value × (Omega/Omega_ref)²: a constant advance ratio assumption",
                 "deployed_band_rad": a.deployed_band_rad, "in_pin_reaction": a.force_n is not None,
                 "pin_reaction": ("the aerodynamic force and its moment about the hinge point (turning with the blade, scaled like the hinge "
                                  "moment) are taken off the pin reaction, so they change the friction capacity; the drive torque they demand "
                                  "is reported separately (aero_shaft_torque_nm)") if a.force_n is not None else
                                 ("only the moment about the hinge axis is an input: the aerodynamic force and its moment across the pin are "
                                  "not in the pin reaction, so not in the friction capacity")},
        "gravity": "not modelled" if model.gravity_shaft_frame_m_s2 is None else
                   {"shaft_frame_m_s2": list(model.gravity_shaft_frame_m_s2), "psi0_rad": model.psi0_rad},
        "spring": "none" if model.spring is None else
                  {"stiffness_nm_per_rad": model.spring.stiffness_nm_per_rad, "preload_angle_rad": model.spring.preload_angle_rad,
                   "friction_nm": model.spring.friction_nm},
        "body": "one rigid outer blade; inner blade and hub prescribed with the shaft; no flexibility, no clearance motion",
    }


def run_cycle(model, history, theta0_rad, theta_dot0_rad_s=0.0, *, rtol=1e-8, atol=1e-10, max_step_s=1e-3, output_dt_s=1e-3,
              max_transitions=5000):
    """Integrate one prescribed speed history. Returns series (``SERIES``), events, a summary and the energy check.

    ``max_step_s`` bounds the integrator step and the scan step with which a held blade is watched for release; with
    gravity it must resolve the rotor turn. A run that exceeds ``max_transitions`` state changes fails closed."""
    b, times = model.blade, history.times_s
    tmax, jn = b.theta_max_rad, b._jn
    e_open = model.restitution
    e_fold = model.restitution if model.restitution_folded is None else model.restitution_folded
    if isinstance(theta0_rad, bool) or not isinstance(theta0_rad, (int, float)) or not 0.0 <= theta0_rad <= tmax:
        raise ValueError("theta0_rad must be finite and within [0, theta_max].")
    _finite("theta_dot0_rad_s", theta_dot0_rad_s)
    if (theta0_rad == 0 and theta_dot0_rad_s < 0) or (theta0_rad == tmax and theta_dot0_rad_s > 0):
        raise ValueError("The initial fold rate points into a stop.")
    if min(_finite("rtol", rtol), _finite("atol", atol), _finite("max_step_s", max_step_s), _finite("output_dt_s", output_dt_s)) <= 0:
        raise ValueError("Tolerances and steps must be positive.")
    if model.aero is not None and model.aero.folded_scenario == "unresolved":
        raise ValueError("The folded aerodynamic hinge moment is unresolved: declare a bound (zero, cosine_fade, held or a table) "
                         "for a run; an unresolved range is not integrated as zero.")
    n_sub = math.ceil(output_dt_s / min(output_dt_s, max_step_s) - 1e-9)
    scan = output_dt_s / n_sub
    if model.gravity_shaft_frame_m_s2 is not None and max(abs(w) for w in history.omegas_rad_s) * max(scan, max_step_s) > math.pi / 8:
        raise ValueError("max_step_s does not resolve the rotor turn (gravity turns with the rotor): use at most 1/16 turn per step.")

    rows, events = [], []
    work = {"drive": 0.0, "drive_impulsive": 0.0, "gravity": 0.0, "aero": 0.0, "spring": 0.0, "friction": 0.0, "stop_impacts": 0.0}

    def loads(t, seg, theta, thd, state, sigma=0, geom=None):
        om, od, psi = history.state(t, seg)
        return om, od, psi, _loads(model, om, od, psi, theta, thd, state, sigma, geom)

    def record(t, seg, theta, thd, state, sigma=0, geom=None):
        om, od, psi, q = loads(t, seg, theta, thd, state, sigma, geom)
        rows.append((t, om, od, psi, theta, thd, q["thdd"], q["cf"], q["eu"], q["gr"], q["ae"], q["sp"], q["fric"], q["stop"],
                     q["net"], q["cap_s"], q["nr"], q["na"], q["mc"], q["shaft"], q["ae_shaft"], state))

    def event(kind, t, seg, theta, thd, state, sigma=0, **extra):
        om, od, _, q = loads(t, seg, theta, thd, state, sigma)
        events.append({"kind": kind, "t_s": t, "theta_rad": theta, "theta_dot_rad_s": thd, "omega_rad_s": om, "omega_dot_rad_s2": od,
                       **{name: q[key] for name, key in _PUBLIC}, **extra})

    def rest_kind(theta):
        return SEATED_OPEN if theta <= 0.0 else SEATED_FOLDED if theta >= tmax else STUCK

    def rest_state(t, seg, theta):
        """A blade at rest at t: (state, 0), or (FREE, direction) when the load exceeds the breakaway capacity."""
        st = rest_kind(theta)
        q = loads(t, seg, theta, 0.0, st)[3]
        if q["up"] > 0 and st != SEATED_FOLDED:
            return FREE, 1
        if q["down"] > 0 and st != SEATED_OPEN:
            return FREE, -1
        return st, 0

    leave = {STUCK: "release", SEATED_OPEN: "unseat_open", SEATED_FOLDED: "unseat_folded"}

    def rest_phase(t, seg, t1, theta, state):
        """Hold theta until the load passes the breakaway capacity or the segment ends; returns (t, state, sigma)."""
        new, sigma = rest_state(t, seg, theta)
        if new == FREE:                                   # e.g. the Euler torque jumps at a knot of the history
            event(leave[state], t, seg, theta, 0.0, state)
            return t, FREE, sigma
        geom = _geometry(b, theta)

        def margin(tt):
            q = loads(tt, seg, theta, 0.0, state, 0, geom)[3]
            if state == SEATED_OPEN:
                return q["up"], 1
            if state == SEATED_FOLDED:
                return q["down"], -1
            return (q["up"], 1) if q["up"] >= q["down"] else (q["down"], -1)

        record(t, seg, theta, 0.0, state, 0, geom)
        om0, _, psi0 = history.state(t, seg)
        steps = max(math.ceil((t1 - t) / scan - 1e-9), 1)
        prev, t_out, out = t, t1, (state, 0)
        for k in range(1, steps + 1):
            tk = t1 if k == steps else t + k * scan
            value, sigma = margin(tk)
            if value > 0:
                root = brentq(lambda x: margin(x)[0], prev, tk, xtol=1e-13) if margin(prev)[0] < 0 else prev
                while margin(root)[0] <= 0 and root < tk:          # leave on the releasing side of the root
                    root = min(tk, root + 1e-12)
                event(leave[state], root, seg, theta, 0.0, state)
                t_out, out = root, (FREE, margin(root)[1])
                break
            if k % n_sub == 0 or k == steps:
                record(tk, seg, theta, 0.0, state, 0, geom)
            prev = tk
        om1, _, psi1 = history.state(t_out, seg)
        # at rest relative to the rotor the works are exact: gravity as the change of its potential, the drive the rest
        w_gravity = b.mass_kg * float(geom.c @ (_gravity_rotor(model, psi1) - _gravity_rotor(model, psi0))) if model.gravity_shaft_frame_m_s2 else 0.0
        work["gravity"] += w_gravity
        work["drive"] += 0.5 * geom.jz * (om1 * om1 - om0 * om0) - w_gravity
        return (t_out,) + out

    def free_phase(t, seg, t1, theta, thd, sigma):
        """Slip in direction sigma until a stop, a reversal or the segment end; returns (t, theta, thd, state, sigma)."""
        def rhs(tt, y):
            om, _, _, q = loads(tt, seg, y[0], y[1], FREE, sigma)
            return (y[1], q["thdd"], q["shaft"] * om, q["gr"] * y[1] + q["grav_z"] * om, q["ae"] * y[1], q["sp"] * y[1], q["fric"] * y[1])

        def reversal(tt, y):
            return y[1]

        def stop(tt, y):
            return y[0] - tmax if sigma > 0 else y[0]

        reversal.terminal = stop.terminal = True
        reversal.direction, stop.direction = -sigma, sigma
        record(t, seg, theta, thd, FREE, sigma)
        sol = solve_ivp(rhs, (t, t1), [theta, thd, 0.0, 0.0, 0.0, 0.0, 0.0], method="DOP853", rtol=rtol, atol=atol,
                        max_step=max_step_s, events=(reversal, stop), dense_output=True)
        if sol.status < 0:
            raise RuntimeError(f"Fold-cycle integration failed at t = {sol.t[-1]:.6f} s: {sol.message}")
        tb = float(sol.t[-1]) if sol.status == 1 else t1
        for tk in t + output_dt_s * np.arange(1, math.ceil((tb - t) / output_dt_s)):
            y = sol.sol(tk)
            record(float(tk), seg, float(y[0]), float(y[1]), FREE, sigma)
        y = sol.y[:, -1]
        for key, value in zip(("drive", "gravity", "aero", "spring", "friction"), y[2:]):
            work[key] += float(value)
        theta, thd = min(max(float(y[0]), 0.0), tmax), float(y[1])
        if sol.status != 1:
            record(tb, seg, theta, thd, FREE, sigma)
            return tb, theta, thd, FREE, sigma
        seg_b = history.segment(tb) if tb < times[-1] else seg
        if sol.t_events[1].size:                              # a stop: declared restitution, no compliance
            theta = tmax if sigma > 0 else 0.0
            name = "folded" if sigma > 0 else "open"
            e = e_fold if sigma > 0 else e_open
            record(tb, seg, theta, thd, FREE, sigma)
            after = -e * thd
            if abs(after) < CAPTURE_SPEED_RAD_S:
                after = 0.0
            om = history.state(tb, seg)[0]
            before_j, impulse = 0.5 * jn * thd * thd, _geometry(b, theta).h * (after - thd)
            lost = before_j - 0.5 * jn * after * after
            work["stop_impacts"] -= lost
            work["drive_impulsive"] += om * impulse           # the prescribed shaft absorbs the jump of Omega·h·theta'
            # what follows: a bounce (a nonzero outgoing speed after restitution and capture), a seat, or - at zero outgoing speed
            # (restitution 0 or a captured bounce) with the load at the stop beyond its static capacity - a departure at once,
            # which is not a rebound. The release margin is that load less the capacity at zero speed on the stop.
            state, new_sigma = (FREE, -sigma) if after != 0.0 else rest_state(tb, seg_b, theta)
            at_rest = loads(tb, seg_b, theta, 0.0, rest_kind(theta))[3]
            event(f"impact_{name}", tb, seg, theta, thd, FREE, sigma, stop=name, pre_impact_speed_rad_s=thd,
                  pre_impact_kinetic_energy_j=before_j, energy_dissipated_j=lost, restitution=e, shaft_angular_impulse_nms=impulse,
                  post_impact_speed_rad_s=after, captured=bool(after == 0.0 and e * abs(thd) > 0.0), post_impact_state=STATE_NAMES[state],
                  departs_at_zero_speed=bool(after == 0.0 and state == FREE),
                  release_margin_nm=float(at_rest["down"] if sigma > 0 else at_rest["up"]),
                  **{f"release_{name}_nm": float(at_rest[key]) for name, key in (("gravity", "gr"), ("centrifugal", "cf"), ("euler", "eu"),
                                                                               ("aero", "ae"), ("spring", "sp"))})
            if after != 0.0:
                return tb, theta, after, FREE, -sigma
            if state != FREE:
                event(f"seat_{name}", tb, seg_b, theta, 0.0, state)
            return tb, theta, 0.0, state, new_sigma
        record(tb, seg, theta, 0.0, FREE, sigma)
        state, new_sigma = rest_state(tb, seg_b, theta)
        event("reversal" if state == FREE else "stick" if state == STUCK else f"seat_{'open' if state == SEATED_OPEN else 'folded'}",
              tb, seg_b, theta, 0.0, state if state != FREE else STUCK)
        return tb, theta, 0.0, state, new_sigma

    t, theta, thd = times[0], float(theta0_rad), float(theta_dot0_rad_s)
    energy_start = kinetic_energy(b, theta, thd, history.state(t, 0)[0])
    state, sigma = (FREE, 1 if thd > 0 else -1) if thd != 0 else (rest_kind(theta), 0)
    transitions = 0
    while t < times[-1]:
        seg = history.segment(t)
        if state == FREE:
            t, theta, thd, state, sigma = free_phase(t, seg, times[seg + 1], theta, thd, sigma)
        else:
            t, state, sigma = rest_phase(t, seg, times[seg + 1], theta, state)
        transitions += 1
        if transitions > max_transitions:
            raise RuntimeError(f"More than {max_transitions} state changes by t = {t:.6f} s: the run is not resolved (chatter); "
                               "it is not reported as a result.")
    last = len(times) - 2
    record(t, last, theta, thd, state, sigma)

    series = {name: np.array([r[i] for r in rows], dtype=int if name == "state" else float) for i, name in enumerate(SERIES)}
    energy_end = kinetic_energy(b, theta, thd, history.state(t, last)[0])
    residual = energy_end - energy_start - sum(work.values())
    scale = sum(abs(v) for v in work.values()) + abs(energy_end) + abs(energy_start)
    impacts = [ev for ev in events if ev["kind"].startswith("impact_")]
    seated = [ev["t_s"] for ev in events if ev["kind"] == "seat_open"]
    folded = [ev["t_s"] for ev in events if ev["kind"] == "seat_folded"]
    closed = state == SEATED_FOLDED
    counts = {}
    for ev in events:
        counts[ev["kind"]] = counts.get(ev["kind"], 0) + 1
    summary = {
        "final_state": STATE_NAMES[state], "final_angle_rad": theta, "residual_angle_rad": tmax - theta, "closed": closed,
        "closing_completed_s": folded[-1] if closed and folded else (times[0] if closed else None),
        "first_seated_open_s": times[0] if theta0_rad == 0 and series["state"][0] == SEATED_OPEN else (seated[0] if seated else None),
        "event_counts": counts,
        "shaft_torque_peak_nm": float(np.abs(series["shaft_torque_nm"]).max()),
        "shaft_angular_impulse_peak_nms": max((abs(ev["shaft_angular_impulse_nms"]) for ev in impacts), default=0.0),
        "impact_speed_peak_rad_s": max((abs(ev["pre_impact_speed_rad_s"]) for ev in impacts), default=0.0),
        "impact_energy_peak_j": max((ev["pre_impact_kinetic_energy_j"] for ev in impacts), default=0.0),
        "pin_force_radial_peak_n": float(series["pin_force_radial_n"].max()),
        "pin_couple_peak_nm": float(series["pin_couple_nm"].max()),
    }
    checks = {"energy": {"statement": "kinetic energy change of the outer blade = work of the drive (continuous and impulsive), gravity, "
                                      "aero, spring, friction and stop impacts",
                         "kinetic_energy_start_j": energy_start, "kinetic_energy_end_j": energy_end, "work_j": work,
                         "residual_j": residual, "relative_residual": abs(residual) / scale if scale > 0 else 0.0}}
    return {"model_id": MODEL_ID, "physical_qualification": False, "declaration": _declaration(model),
            "history": history.definition(), "hinge_inertia_kg_m2": jn, "theta_max_rad": tmax, "theta0_rad": float(theta0_rad),
            "controls": {"rtol": rtol, "atol": atol, "max_step_s": max_step_s, "output_dt_s": output_dt_s, "method": "DOP853"},
            "series": series, "events": events, "summary": summary, "checks": checks}


def refinement_check(model, history, theta0_rad, theta_dot0_rad_s=0.0, *, factor=0.5, limits=None, **controls):
    """Repeat the run with rtol, atol and max_step scaled by ``factor`` and compare the key outputs against the
    stated limits. The base run is returned under ``result``."""
    limits = {**REFINEMENT_LIMITS, **(limits or {})}
    base = {"rtol": 1e-8, "atol": 1e-10, "max_step_s": 1e-3, **controls}
    coarse = run_cycle(model, history, theta0_rad, theta_dot0_rad_s, **base)
    fine = run_cycle(model, history, theta0_rad, theta_dot0_rad_s, **{**base, **{k: base[k] * factor for k in ("rtol", "atol", "max_step_s")}})
    kinds = [[ev["kind"] for ev in run["events"]] for run in (coarse, fine)]
    same = kinds[0] == kinds[1]
    dt = max((abs(a["t_s"] - c["t_s"]) for a, c in zip(coarse["events"], fine["events"])), default=0.0) if same else None
    dth = abs(coarse["summary"]["final_angle_rad"] - fine["summary"]["final_angle_rad"])
    return {"factor": factor, "limits": limits, "same_event_sequence": same, "event_count": [len(k) for k in kinds],
            "final_angle_change_rad": dth, "max_event_time_change_s": dt,
            "impact_speed_peak_change_rad_s": abs(coarse["summary"]["impact_speed_peak_rad_s"] - fine["summary"]["impact_speed_peak_rad_s"]),
            "passed": bool(same and dth <= limits["final_angle_rad"] and dt <= limits["event_time_s"]), "result": coarse}


def _com_xy(blade, thetas):
    """In-plane centre of mass [n, 2] of the outer blade over fold angles."""
    a, d0 = blade._a, blade._d0
    c, s = np.cos(thetas)[:, None], np.sin(thetas)[:, None]
    return (blade._p + c * d0 + s * _cross(a, d0) + (1.0 - c) * float(a @ d0) * a)[:, :2]


def run_blade_pair(model_a, model_b, history, theta0_a_rad, theta0_b_rad=None, **controls):
    """The two blades of a rotor as two runs (they do not interact through a prescribed shaft) and their asymmetry.

    Blade b is blade a turned half a turn about the shaft: the static unbalance is m_a c_a − m_b c_b in the blade
    frame (in-plane), and the unbalance force that times Omega²."""
    a = run_cycle(model_a, history, theta0_a_rad, **controls)
    c = run_cycle(model_b, history, theta0_a_rad if theta0_b_rad is None else theta0_b_rad, **controls)
    t, th_a = a["series"]["t_s"], a["series"]["theta_rad"]
    th_b = np.interp(t, c["series"]["t_s"], c["series"]["theta_rad"])
    unbalance = np.linalg.norm(model_a.blade.mass_kg * _com_xy(model_a.blade, th_a) - model_b.blade.mass_kg * _com_xy(model_b.blade, th_b), axis=1)
    force = unbalance * a["series"]["omega_rad_s"] ** 2
    first = [{ev["kind"]: ev["t_s"] for ev in reversed(run["events"])} for run in (a, c)]
    i = int(np.argmax(np.abs(th_a - th_b)))
    return {"a": a, "b": c, "asymmetry": {
        "max_angle_difference_rad": float(np.abs(th_a - th_b)[i]), "at_t_s": float(t[i]),
        "final_angle_difference_rad": c["summary"]["final_angle_rad"] - a["summary"]["final_angle_rad"],
        "first_event_time_difference_s": {k: first[1][k] - first[0][k] for k in first[0] if k in first[1]},
        "max_unbalance_kg_m": float(unbalance.max()), "max_unbalance_force_n": float(force.max()),
        "statement": "two independent runs on the same prescribed history; hub motion and the drive do not couple the blades"}}
