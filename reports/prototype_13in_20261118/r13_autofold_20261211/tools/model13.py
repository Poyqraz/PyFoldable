"""R13B hinge models for ``pyfoldable.dynamics.skew_hinge_cycle``: the inputs of ``inputs.py`` turned into validated
model objects, the declared friction and contact states, orientations, aerodynamic bounds and the timing metrics.

Assumptions (declared, none measured): friction levels as the B3 record's ranges (no friction coefficient has been
measured on any printed surface: the CT4 photographs give none); three contact states bound how the couple across the
pin is carried; gravity in a non-rotating frame, shaft vertical (both senses) or horizontal (rotor phase swept); the
aerodynamic load from the still-air estimate (low / nominal / high section bounds), and on a folded or folding blade one
of three declared laws (zero, cosine fade, held) because no data exist; stops rigid with a declared restitution.
"""
import json
import math
from pathlib import Path

import numpy as np

from pyfoldable.dynamics import skew_hinge_cycle as shc

REPO = Path(__file__).resolve().parents[4]
PRIV = REPO / "outputs/private/r13_autofold_20261211"
FRICTION = {"low": (0.20, 0.15), "mid": (0.40, 0.275), "high": (0.60, 0.40)}        # assumed ranges (mu static, mu kinetic)
CONTACTS = ("centred", "bore_edges", "faces")
G0 = shc.G0
ORIENTATION = {"vertical_down": (0.0, 0.0, -G0), "vertical_up": (0.0, 0.0, G0), "horizontal": (-G0, 0.0, 0.0)}
# timing tolerances, fixed before any result: the stops are exact states in the model; the motor counts as stopped below
# 1 rpm (a slower shaft moves a blade tip by less than 0.02 m/s); event times are resolved to the refinement limit
TOL = {"motor_stopped_rpm": 1.0, "event_time_s": shc.REFINEMENT_LIMITS["event_time_s"], "angle_rad": shc.REFINEMENT_LIMITS["final_angle_rad"]}


def load_inputs():
    return json.loads((PRIV / "dynamics_inputs.json").read_text(encoding="utf-8"))


def blade_of(inp, mass_scale=1.0):
    """The outer blade; ``mass_scale`` scales mass and inertia together (density bound or an unequal blade)."""
    return shc.OuterBlade(inp["mass_kg"] * mass_scale, tuple(inp["com_m"]), tuple(map(tuple, np.array(inp["inertia_com_kg_m2"]) * mass_scale)),
                          tuple(inp["hinge_point_m"]), tuple(inp["hinge_axis"]), inp["theta_max_rad"], inp["fold_sign"])


def contact_states(inp):
    """How a rigid hinge with radial clearance may carry the pin loads (as the B3 record): assumed, not measured."""
    r_pin, r_hole, t = inp["pin_radius_m"], inp["hole_radius_m"], inp["knuckle_thickness_m"]
    r_out = inp["face_land_radius_m"]
    r_face = 2.0 / 3.0 * (r_out ** 3 - r_hole ** 3) / (r_out ** 2 - r_hole ** 2)     # uniform pressure on the face land
    return {"centred": {"pin_radius_m": r_pin, "face_radius_m": r_face, "couple_factor": 0.0},
            "bore_edges": {"pin_radius_m": r_hole, "face_radius_m": r_face, "couple_factor": 2.0 * r_hole / t},
            "faces": {"pin_radius_m": r_pin, "face_radius_m": r_face, "couple_factor": 1.0}}


def aero_of(inp, bound="nominal", folded="cosine_fade"):
    if bound is None:
        return None
    a = inp["aero"]["loads"][bound]
    return shc.AeroHingeMoment(a["hinge_moment_on_theta_nm"], inp["aero"]["reference_rpm"] * shc.RPM, folded,
                               force_n=tuple(a["force_n"]), moment_about_hinge_nm=tuple(a["moment_about_hinge_nm"]),
                               label=f"still-air blade-element estimate, {bound} section bounds; folded: {folded}")


def model_of(inp, level="mid", contact="centred", orientation="vertical_down", aero="nominal", folded="cosine_fade", spring=None,
             psi0=0.0, restitution=0.0, mass_scale=1.0, friction_scale=1.0, mu=None):
    c = contact_states(inp)[contact]
    mu_s, mu_k = (v * friction_scale for v in (FRICTION[level] if mu is None else mu))     # mu: (static, kinetic) set apart
    friction = shc.HingeFriction(mu_s, mu_k, c["pin_radius_m"], c["face_radius_m"], couple_factor=c["couple_factor"])
    return shc.HingeModel(blade_of(inp, mass_scale), friction=friction, spring=spring, aero=aero_of(inp, aero, folded),
                          gravity_shaft_frame_m_s2=ORIENTATION[orientation] if orientation else None, psi0_rad=psi0, restitution=restitution)


def first(events, kinds, after=-math.inf):
    kinds = (kinds,) if isinstance(kinds, str) else kinds
    return next((e for e in events if e["kind"] in kinds and e["t_s"] >= after - 1e-12), None)


def motor_stop_time(history, after, until=None):
    """First time at or after ``after`` when the prescribed speed is within the stop tolerance and stays there (up to
    ``until``, the end of the observation: a later restart begins a new phase of the run)."""
    tol = TOL["motor_stopped_rpm"] * shc.RPM
    t, w = history.times_s, history.omegas_rad_s
    if until is not None:
        k = max(i for i, x in enumerate(t) if x <= until + 1e-12)
        t, w = t[:k + 1], w[:k + 1]
    for i in range(len(t) - 1):
        if t[i + 1] < after:
            continue
        if abs(w[i]) <= tol and all(abs(x) <= tol for x in w[i:]):
            return max(t[i], after)
        if abs(w[i + 1]) <= tol and all(abs(x) <= tol for x in w[i + 1:]):
            # inside the segment: the linear speed crosses the tolerance
            frac = (abs(w[i]) - tol) / (abs(w[i]) - abs(w[i + 1])) if abs(w[i]) != abs(w[i + 1]) else 0.0
            return max(t[i] + frac * (t[i + 1] - t[i]), after)
    return None


def metrics(res, phases):
    """Timing and requirement checks of one run. ``phases``: {'useful_from_s', 'shutdown_from_s'} and optionally
    'observation_end_s' (the end of the rest dwell; default the end of the run) and a restart interval.

    deployed: first seated on the open stop; holding: during the useful interval the blade stays seated (no unseat), with
    the smallest margin (breakaway capacity minus the folding load) over it; release: first unseat on or after the
    shutdown; closure: the last seat_folded after which the blade stays folded to the end of the observation (folded =
    in contact with the folded stop, relative speed captured below the module's rebound limit); lateness: settled closure
    minus motor stop (positive is late). The rest state, angle and rotor phase are read at the end of the observation;
    the 5-degree band time is a diagnostic only."""
    ev, s, summ = res["events"], res["series"], res["summary"]
    t = s["t_s"]
    useful, shut = phases.get("useful_from_s"), phases.get("shutdown_from_s")
    obs_end = phases.get("observation_end_s")
    end_obs = math.inf if obs_end is None else obs_end - 1e-9     # strictly before a restart that begins at the end
    deployed = first(ev, "seat_open")
    if int(s["state"][0]) == shc.SEATED_OPEN:              # seated on the open stop from the start
        out = {"deployed_s": 0.0, "deployed_rpm": 0.0}
    else:
        out = {"deployed_s": deployed["t_s"] if deployed else None, "deployed_rpm": deployed["omega_rad_s"] / shc.RPM if deployed else None}
    if res.get("_theta_max") is not None:
        out["theta_max_deg"] = math.degrees(res["_theta_max"])
    if useful is not None:
        end = shut if shut is not None else t[-1]
        window = (t >= useful) & (t <= end)
        seated = s["state"][window] == shc.SEATED_OPEN
        out["unseated_in_useful"] = sum(1 for e in ev if e["kind"] == "unseat_open" and useful <= e["t_s"] <= end)
        # held: seated at every output sample AND no unseat event in the interval (a sub-sample unseat is an event too)
        out["held_through_useful"] = bool(window.any() and seated.all() and out["unseated_in_useful"] == 0)
        margin = s["friction_static_capacity_nm"][window] - s["net_non_friction_nm"][window]
        out["holding_margin_min_nm"] = float(margin.min()) if window.any() else None
    r0, r1 = phases.get("restart_useful_from_s"), phases.get("restart_useful_to_s")
    if r0 is not None:
        # an interrupted stop: once the restart is back above the lowest useful speed the blade must be deployed again
        window = (t >= r0) & (t <= r1)
        unseats = sum(1 for e in ev if e["kind"] == "unseat_open" and r0 <= e["t_s"] <= r1)
        out["held_after_restart"] = bool(window.any() and (s["state"][window] == shc.SEATED_OPEN).all() and unseats == 0)
    if obs_end is None:
        out["rest_state"], rest_theta, rest_psi = summ["final_state"], summ["final_angle_rad"], float(s["psi_rad"][-1])
    else:
        k = int(np.searchsorted(t, end_obs)) - 1                 # the last sample before the observation ends
        out["rest_state"], rest_theta, rest_psi = shc.STATE_NAMES[int(s["state"][k])], float(s["theta_rad"][k]), float(s["psi_rad"][k])
    out.update(observation_end_s=obs_end, rest_angle_deg=math.degrees(rest_theta), rest_psi_rad=rest_psi)
    if shut is not None:
        after = [e for e in ev if shut - 1e-12 <= e["t_s"] <= end_obs]           # the shutdown and the rest dwell
        rel = first(after, ("unseat_open", "release"))
        out["release_s"] = rel["t_s"] if rel else None
        out["release_rpm"] = rel["omega_rad_s"] / shc.RPM if rel else None
        out["released_after_shutdown"] = rel is not None
        contact = first(after, "impact_folded")
        out["first_folded_contact_s"] = contact["t_s"] if contact else None
        stop = motor_stop_time(res["_history"], shut, obs_end)
        out["motor_stop_s"] = stop
        out["reached_folded_before_stop"] = bool(contact is not None and stop is not None and contact["t_s"] <= stop)
        folded_seats = [e["t_s"] for e in after if e["kind"] == "seat_folded"]
        unseats = [e["t_s"] for e in after if e["kind"] == "unseat_folded"]
        last_seat = folded_seats[-1] if folded_seats else None
        settled = last_seat if (out["rest_state"] == "seated_folded" and last_seat is not None and not any(u > last_seat for u in unseats)) else None
        out["settled_closure_s"] = settled
        out["remains_folded"] = settled is not None
        out["closure_lateness_s"] = (settled - stop) if (settled is not None and stop is not None) else None
        out["impacts_after_shutdown"] = sum(1 for e in after if e["kind"].startswith("impact_"))
        out["folded_contacts_after_shutdown"] = sum(1 for e in after if e["kind"] == "impact_folded")
        # a rebound leaves the stop with a nonzero outgoing speed (after restitution and capture); at zero outgoing speed the
        # blade either seats or, with the load beyond the stop's static capacity, departs at once: that is not a rebound
        bounced = [e for e in after if e["kind"].startswith("impact_") and e.get("post_impact_speed_rad_s")]
        zero = [e for e in after if e["kind"] == "impact_folded" and e.get("departs_at_zero_speed")]
        out["rebounds_after_shutdown"] = len(bounced)
        out["folded_rebounds_after_shutdown"] = sum(1 for e in bounced if e["kind"] == "impact_folded")
        out["folded_zero_speed_departures_after_shutdown"] = len(zero)
        out["open_zero_speed_departures_after_shutdown"] = sum(1 for e in after if e["kind"] == "impact_open" and e.get("departs_at_zero_speed"))
        departures = [("rebound", e["t_s"]) for e in bounced if e["kind"] == "impact_folded"] + \
                     [("zero-speed departure", e["t_s"]) for e in zero] + \
                     [("unseat", e["t_s"]) for e in after if e["kind"] == "unseat_folded"]
        last_dep = max(departures, key=lambda d: d[1]) if departures else (None, None)
        out["left_folded_by"], out["left_folded_s"] = last_dep
        left = [e["t_s"] for e in after if e["kind"] == "unseat_folded"]
        out["unseat_folded_before_stop"] = sum(1 for x in left if stop is None or x <= stop)
        out["unseat_folded_after_stop"] = sum(1 for x in left if stop is not None and x > stop)
        sticks = [e["t_s"] for e in after if e["kind"] == "stick"]
        out["sticks_after_shutdown"] = len(sticks)
        out["last_stick_before_stop"] = bool(sticks and stop is not None and sticks[-1] < stop and out["rest_state"] == "stuck")
        out["last_stick_s"] = sticks[-1] if sticks else None
        reseats = [e["t_s"] for e in after if e["kind"] == "seat_open"]
        out["last_reseat_open_s"] = reseats[-1] if reseats else None
        tmax = res.get("_theta_max")
        if tmax is not None:                   # diagnostic: from when the blade stays within 5 deg of the folded stop
            win = (t >= shut) & (t <= end_obs)
            th, tw = s["theta_rad"][win], t[win]
            outside = np.nonzero(th < tmax - math.radians(5.0))[0]
            band = (tw[0] if outside.size == 0 else (tw[outside[-1] + 1] if outside[-1] + 1 < tw.size else None)) if tw.size else None
            out["within_5deg_of_folded_s"] = None if band is None else float(band)
            out["within_5deg_lateness_s"] = None if (band is None or stop is None) else float(band) - stop
    impacts = [e for e in ev if e["kind"].startswith("impact_")]
    out.update(final_state=summ["final_state"], final_angle_deg=math.degrees(summ["final_angle_rad"]),
               impact_energy_peak_j=summ["impact_energy_peak_j"], impact_count=len(impacts),
               state_changes=sum(summ["event_counts"].values()),
               shaft_torque_peak_nm=summ["shaft_torque_peak_nm"],
               drive_torque_peak_nm=float(np.abs(s["shaft_torque_nm"] + s["aero_shaft_torque_nm"]).max()),
               energy_relative_residual=res["checks"]["energy"]["relative_residual"])
    out.update(functional(res, phases))
    return out


BAND_DEG = (90.0, 92.0, 93.0, 94.0)     # the owner's functional band 90-95 deg and the reported stricter levels (review targets)
DWELL_S = 2.0                           # the existing observation dwell after the zero-speed stop


def motor_zero_time(history, after, until=None):
    """The first instant at or after ``after`` where the speed history is exactly zero and stays zero up to ``until`` (the
    solved shaft's actual stop; every knot is sampled by the integrator). None if the shaft does not come to rest."""
    t, w = history.times_s, history.omegas_rad_s
    last = len(t) - 1 if until is None else max(i for i, x in enumerate(t) if x <= until + 1e-12)
    for i in range(last + 1):
        if t[i] >= after - 1e-12 and all(w[j] == 0.0 for j in range(i, last + 1)):
            return t[i]
    return None


def functional(res, phases):
    """The owner's functional fold result of one blade (2026-12-12): judged at the solved shaft's zero-speed stop and through
    the following 2 s dwell, on the continuous trajectory. Between recorded events (stop impacts, reversals, sticks, seats)
    the fold angle is monotonic and every speed knot is a sample, so the smallest angle over the dwell is the smallest of the
    samples and event angles inside it: no sub-sample excursion is missed. For each level of BAND_DEG: the angle at the stop
    and the least angle through the dwell, with a verdict PASS / FAIL / UNRESOLVED (within the numerical angle tolerance of
    the level). Also: exact seating at the zero-speed reference, angular speed at the stop, the time the blade last moves
    (settling, relative to the stop), the largest reopening after first entering the band, whether it is still moving at
    the end of the dwell, and when it first entered the band (relative to the stop). The old reference is kept apart: the
    band verdicts from the 1 rpm instant through the same dwell end (``band<level>_verdict_1rpm``, ``one_rpm_stop_s``; a 1 rpm
    instant inside a segment takes the sample before it). The departure that fails the band is located (the last one before
    the stop if the blade is out at the stop, else the first after it) with the event that started that opening motion:
    a bounce off the folded stop, a slide off it, a release from stick or a reversal (``band90_exit_*``)."""
    shut, obs_end = phases.get("shutdown_from_s"), phases.get("observation_end_s")
    s, ev = res["series"], res["events"]
    if shut is None:
        return {}
    tz = motor_zero_time(res["_history"], shut, obs_end)
    out = {"zero_stop_s": tz}
    if tz is None:
        out["functional_note"] = "the shaft does not reach rest within the observation"
        return out
    t, th = s["t_s"], s["theta_rad"]
    end = obs_end if obs_end is not None else float(t[-1])              # the dwell's own sample at its end belongs to it (the restart
    if end - tz <= 1e-12:                                                # begins there; the angle is continuous at that knot); a stop at
        out["functional_note"] = "no dwell follows the stop within the observation"     # the end leaves nothing to judge (UNRESOLVED)
        return out
    pts = [(float(a), float(b)) for a, b in zip(t, th) if shut - 1e-12 <= a <= end + 1e-12]
    pts += [(e["t_s"], e["theta_rad"]) for e in ev if shut - 1e-12 <= e["t_s"] <= end + 1e-12 and "theta_rad" in e]   # every integrator event has one
    pts.sort()
    win = [p for p in pts if p[0] >= tz - 1e-12]
    k = int(np.argmin(np.abs(t - tz)))
    tol = math.degrees(TOL["angle_rad"])
    th_stop, th_min = math.degrees(float(th[k])), math.degrees(min(p[1] for p in win))
    thd = s.get("theta_dot_rad_s")
    out.update(dwell_end_s=end, dwell_length_s=end - tz, angle_at_zero_stop_deg=th_stop, angular_speed_at_zero_stop_rad_s=None if thd is None else float(thd[k]),
               least_angle_in_dwell_deg=th_min, angle_at_dwell_end_deg=math.degrees(win[-1][1]),
               moving_at_dwell_end=bool(int(s["state"][int(np.searchsorted(t, end)) - 1]) == shc.FREE))
    t1 = motor_stop_time(res["_history"], shut, obs_end)                 # the old reference (1 rpm), kept in its own columns
    out["one_rpm_stop_s"] = t1
    win1 = [p for p in pts if t1 is not None and p[0] >= t1 - 1e-12]
    if t1 is not None and not any(abs(p[0] - t1) <= 1e-12 for p in pts):   # 1 rpm inside a segment: the sample before it (conservative)
        before = [p for p in pts if p[0] < t1]
        win1 = before[-1:] + win1
    th_min1 = math.degrees(min(p[1] for p in win1)) if win1 else None
    for level in BAND_DEG:
        tag = f"band{level:g}"
        out[f"{tag}_verdict"] = "PASS" if th_min >= level + tol else "FAIL" if th_min < level - tol else "UNRESOLVED"
        out[f"{tag}_verdict_1rpm"] = None if th_min1 is None else "PASS" if th_min1 >= level + tol else "FAIL" if th_min1 < level - tol else "UNRESOLVED"
        entry = next((p[0] for p in pts if math.degrees(p[1]) >= level - tol), None)
        out[f"{tag}_entry_rel_stop_s"] = None if entry is None else entry - tz
    reached = max(math.degrees(p[1]) for p in pts)
    out["most_folded_after_shutdown_deg"] = reached
    first90 = next((i for i, p in enumerate(pts) if math.degrees(p[1]) >= BAND_DEG[0] - tol), None)
    if first90 is not None:
        peak, drop = -math.inf, 0.0
        for _, a in pts[first90:]:
            peak = max(peak, a)
            drop = max(drop, peak - a)
        out["largest_reopening_after_band_entry_deg"] = math.degrees(drop)
    # what took the blade out of the band: the failing departure below 90 deg (the last one before the stop if it is out at the
    # stop, else the first one after it) and the event that started that opening motion
    lo = BAND_DEG[0] - tol
    out_pt = next((i for i, p in enumerate(pts) if p[0] >= tz - 1e-12 and math.degrees(p[1]) < lo), None)
    if first90 is not None and out_pt is not None:
        cross = [j for j in range(first90 + 1, out_pt + 1) if math.degrees(pts[j - 1][1]) >= lo > math.degrees(pts[j][1])]
        if cross:
            tx = pts[cross[-1]][0]
            starts = [e for e in ev if e["kind"] in ("impact_folded", "unseat_folded", "release", "reversal") and pts[first90][0] - 1e-12 <= e["t_s"] <= tx + 1e-12]
            start = max(starts, key=lambda e: e["t_s"]) if starts else None
            out.update(band90_exit_rel_stop_s=tx - tz, band90_exit_started_by=start["kind"] if start else None,
                       band90_exit_motion_start_rel_stop_s=(start["t_s"] - tz) if start else None)
            if start:
                # the evidence for what took it out: the outgoing speed of an impact (nonzero: a rebound; zero: a departure at zero
                # speed), its release margin at zero speed, how long it rested before an unseat or a release, and the largest
                # opening load (most negative fold torque) at that instant - a load, not a cause by assumption
                rested = [e["t_s"] for e in ev if e["kind"] in ("seat_folded", "stick") and e["t_s"] <= start["t_s"] + 1e-12]
                pre = "release_" if start["kind"] == "impact_folded" and start.get("release_gravity_nm") is not None else ""   # after the knot
                opening = {k: start.get(f"{pre}{k}_nm") for k in ("gravity", "centrifugal", "euler", "aero", "spring")}
                opening = {k: v for k, v in opening.items() if v is not None and v < 0.0}
                out.update(band90_exit_post_impact_speed_rad_s=start.get("post_impact_speed_rad_s"),
                           band90_exit_release_margin_nm=start.get("release_margin_nm"),
                           band90_exit_rest_before_s=(start["t_s"] - rested[-1]) if (rested and start["kind"] in ("unseat_folded", "release")) else None,
                           band90_exit_opening_load=min(opening, key=opening.get) if opening else None)
    # events and states: the half-open dwell [stop, end) - the restart's own events and states at the end instant are not the dwell's
    moves = [e["t_s"] for e in ev if shut - 1e-12 <= e["t_s"] < end - 1e-12 and e["kind"] not in ("seat_open",)]
    out["last_event_rel_stop_s"] = (max(moves) - tz) if moves else None
    seat = [e["t_s"] for e in ev if e["kind"] == "seat_folded" and shut - 1e-12 <= e["t_s"] <= tz + 1e-12]
    left = [e["t_s"] for e in ev if e["kind"] in ("unseat_folded", "impact_folded") and (seat[-1] if seat else math.inf) < e["t_s"] < end - 1e-12]
    inside = all(int(x) == shc.SEATED_FOLDED for a, x in zip(t, s["state"]) if tz - 1e-12 <= a < end - 1e-12)
    out["exact_seat_zero_verdict"] = "PASS" if (seat and not left and inside) else "FAIL"
    return out


def run(model, history, theta0_rad, **controls):
    res = shc.run_cycle(model, history, theta0_rad, **controls)
    res["_history"] = history
    res["_theta_max"] = model.blade.theta_max_rad
    return res
