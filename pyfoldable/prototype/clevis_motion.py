"""Reachable motion of a clevis joint with a **named pin**: the clearances that act together, the fold path with that
play taken up, and a rotation-invariant reach test against the rest of the rotor.

Why a separate module: ``clevis.play`` and ``clevis.admissible_play`` describe the joint with its nominal metal pin
(hole clearance 0.2 mm) and keep the pin fixed at the hole centre. A printed pin is 0.1-0.3 mm smaller, and a pin is
a free body between two holes. Here

- the pin's diameter is an argument: nothing is taken from the nominal interface silently;
- the outer blade's in-plane float is the **two** interfaces together (pin in the cheek holes, tongue hole on the
  pin): one diametral clearance in every direction, with the pin moved by half of it;
- that float, the axial float and the rocking are not added as independent extremes: the faces bound
  (w, rx, ry) together (``clevis.admissible_play``'s boundary); ``played_poses`` combines the in-plane float with the
  rocking extremes only, ``combined_poses`` with each sampled face-bounded state, and ``follow`` takes such a
  combination through the fold with the part of the float the solids leave clear;
- a pose is reachable only if the solids agree: an overlap names its body and where it is, and the largest clear
  fraction of the pose is found. An unresolved boolean is blocked, never clear.

Solid evidence of a design model; no measured fit, no tolerance stack of a real print. Physical qualification false.
"""
from __future__ import annotations

import math

import numpy as np

from . import cad, clevis

FRACTION = 0.95                    # poses are taken this far toward a clearance limit: faces stay just clear
# The seated open pose is a contact by definition: the tail's stop flank lies on its wall with no gap. A played pose
# at exactly 0 deg therefore shows that contact as a sliver of overlap (0.01-0.02 mm³ for a rocked tongue), which is
# the stop and not an obstruction of the fold. Played poses start this far off the stop (the fold sweep's own
# resolution); the nominal open pose itself is the sweep's.
OPEN_OFFSET_DEG = 0.25


def pin_fit(spec: clevis.ClevisSpec, pin_diameter_mm: float) -> dict:
    """The fit of one pin in this joint's holes (the tongue hole and the two cheek holes have the same diameter)."""
    c = spec.hole_diameter_mm - pin_diameter_mm
    if not (math.isfinite(pin_diameter_mm) and pin_diameter_mm > 0.0 and c > 0.0):
        raise ValueError(f"Pim Ø{pin_diameter_mm:g} mm, Ø{spec.hole_diameter_mm:g} mm deliğe boşluklu girmiyor.")
    return {"pin_diameter_mm": float(pin_diameter_mm), "hole_diameter_mm": spec.hole_diameter_mm, "diametral_clearance_mm": c,
            "radial_clearance_per_interface_mm": 0.5 * c,
            # pin moved c/2 in the cheek holes and the tongue hole c/2 on the pin, the same way: c from the centre
            "tongue_in_plane_float_mm": c,
            "pin_tilt_in_cheeks_deg": math.degrees(math.atan(c / spec.thickness_mm)),
            "tongue_tilt_on_pin_deg": math.degrees(math.atan(c / spec.tongue_mm)),
            "rocking_bound_by_faces_deg": clevis.play(spec)["rocking_deg"], "axial_float_each_way_mm": spec.axial_gap_mm,
            "basis": "nominal dimensions of the design model; no measured hole or pin"}


def played_poses(joint: dict, pin_diameter_mm: float, fraction: float = FRACTION) -> dict:
    """Extreme poses the clearances allow together, by name: the face-bounded combinations of axial float and
    rocking (``clevis.admissible_play``), and the in-plane float of this pin in eight directions, alone and with
    each rocking extreme about the chord axis. ``pin_shift_uv_mm`` is where the pin sits for that pose."""
    fit = pin_fit(joint["spec"], pin_diameter_mm)
    faces = {k: v for k, v in clevis.admissible_play(joint, fraction).items() if not k.startswith("radial")}
    out = {k: {**v, "pin_shift_uv_mm": (0.0, 0.0)} for k, v in faces.items()}
    rho = fraction * fit["tongue_in_plane_float_mm"]
    for deg in range(0, 360, 45):
        uv = (rho * math.cos(math.radians(deg)), rho * math.sin(math.radians(deg)))
        half = (0.5 * uv[0], 0.5 * uv[1])
        out[f"in-plane {deg:03d}"] = {"tilt": (0.0, 0.0), "shift_w_mm": 0.0, "shift_uv_mm": uv, "pin_shift_uv_mm": half}
        for b in (-1, 1):
            out[f"in-plane {deg:03d}, rx{b:+d}"] = {**faces[f"w+0 rx{b:+d} ry+0"], "shift_uv_mm": uv, "pin_shift_uv_mm": half}
    return out


def scaled_pose(pose: dict, k: float) -> dict:
    return {"tilt": (k * pose["tilt"][0], k * pose["tilt"][1]), "shift_w_mm": k * pose["shift_w_mm"],
            "shift_uv_mm": (k * pose["shift_uv_mm"][0], k * pose["shift_uv_mm"][1]),
            "pin_shift_uv_mm": (k * pose["pin_shift_uv_mm"][0], k * pose["pin_shift_uv_mm"][1])}


def fold_angles(clear_to_deg: float, coarse_deg: float = 5.0, fine_deg: float = 1.0, fine_span_deg: float = 6.0,
                first_deg: float = 0.0) -> list:
    """Fold angles [deg] for a path check: the first pose (the open pose, or ``OPEN_OFFSET_DEG`` for played poses),
    coarse steps, fine steps over the last ``fine_span`` and the end of the range itself. The end is always in the
    list: a range is not claimed beyond its last checked pose."""
    if not clear_to_deg > first_deg:
        return [float(first_deg)]
    start = max(clear_to_deg - fine_span_deg, first_deg)
    coarse = [float(a) for a in np.arange(0.0, start - 1e-9, coarse_deg) if a > first_deg]
    fine = [float(a) for a in np.arange(start, clear_to_deg - 1e-9, fine_deg) if a > first_deg]
    return sorted({float(first_deg), *coarse, *fine, float(clear_to_deg)})


def _moved(joint: dict, shape, uv, turn_deg: float = 0.0):
    """``shape`` (a body on the pin) moved in the hinge plane by ``uv`` turned through the signed fold angle. A pose's
    float is applied to the outer body before it is folded, so the tongue hole's offset turns with the blade, and the
    pin, which shares that offset between its two interfaces, has to turn with it."""
    if not (uv[0] or uv[1]):
        return shape
    b3d, fr, t = cad._b3d(), joint["meta"]["frame"], math.radians(turn_deg)
    u, v = uv[0] * math.cos(t) - uv[1] * math.sin(t), uv[0] * math.sin(t) + uv[1] * math.cos(t)
    return shape.translate(b3d.Vector(*(u * fr["e1"] + v * fr["e2"])))


def locate(joint: dict, a, b):
    """Where two overlapping solids meet, in the hinge frame: (radius from the pin axis, polar angle [deg, from +u
    toward +v], height along the pin) of the overlap's centre. None when it cannot be resolved."""
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    fr = joint["meta"]["frame"]
    try:
        common = clevis._bool("&", a, b)
    except clevis.KernelFailure:
        return None
    g = GProp_GProps()
    BRepGProp.VolumeProperties_s(clevis._w(common), g, 1e-6)
    if not g.Mass() > 0:
        return None
    c = g.CentreOfMass()
    r = np.array([c.X(), c.Y(), c.Z()]) - fr["P"]
    u, v = float(r @ fr["e1"]), float(r @ fr["e2"])
    return math.hypot(u, v), math.degrees(math.atan2(v, u)) % 360.0, float(r @ fr["n"])


def classify(joint: dict, body: str, where) -> str:
    """Name the contact an overlap stands for, from the body and the place (``locate``, in the inner blade's hinge
    frame, where the stop wall, the slot and the cheeks do not move): the stop, the slot wall, a cheek face or rim,
    the pin, or the blade bodies away from the joint."""
    s = joint["spec"]
    if body == "pin":
        return "pin shank in the tongue hole"
    if body != "inner":
        return f"{body}"
    if where is None:
        return "inner body (place unresolved)"
    r, psi, w = where
    slot = 0.5 * s.tongue_mm + s.axial_gap_mm
    if r > s.wall_radius_mm + s.tail_reach_mm + s.radial_gap_mm + 0.5:
        return "blade bodies outside the joint"
    wall = (joint["meta"]["stop_tail_psi_deg"] - s.fold * s.tail_half_angle_deg) % 360.0          # the stop wall, fixed in the inner body
    if r >= s.lap_radius_mm - 1.0 and abs((psi - wall + 180.0) % 360.0 - 180.0) <= 10.0 and abs(w) <= slot:
        return "stop tail on its wall"
    if abs(w) > slot + 0.05 and s.lap_radius_mm - 0.6 <= r <= s.wall_radius_mm + 0.6:
        return "outer blade's shoulder on a cheek rim"
    if abs(w) >= 0.5 * s.tongue_mm - 0.05 and r <= s.wall_radius_mm + s.tail_reach_mm + 0.5:
        return "tongue face on a cheek or the pocket roof"
    if r <= 0.5 * s.hole_diameter_mm + 0.5:
        return "at the pin hole"
    if r >= s.lap_radius_mm - 0.5:
        return "tongue rim or tail on the slot wall"
    return "inside the joint"


def path(joint: dict, poses: dict, angles, hardware: tuple = (), fixed: tuple = ()) -> dict:
    """The joint along the fold with play taken up: for each pose and fold angle [deg, magnitudes] the overlap of
    the whole outer body with the inner body, with ``hardware`` (bodies that ride on the pin: moved with the pose's
    pin position) and with ``fixed`` bodies. None is an unresolved pose and counts as blocked."""
    f, v_outer = joint["spec"].fold, clevis.volume(joint["outer"])
    names = ["inner"] + [n for n, _ in hardware] + [n for n, _ in fixed]
    out = {}
    for name, pose in poses.items():
        played = clevis.outer_played(joint, pose["tilt"], pose["shift_w_mm"], shift_uv_mm=pose["shift_uv_mm"])
        rows = []
        for a in angles:
            o = clevis.outer_at(joint, f * a, played)
            bodies = [joint["inner"]] + [_moved(joint, b, pose["pin_shift_uv_mm"], f * a) for _, b in hardware] + [b for _, b in fixed]
            rows.append([float(a)] + [clevis.contact(o, b, v_outer) for b in bodies])
        blocked = [r[0] for r in rows if clevis.blocked(r[1:])]
        out[name] = {"pose": pose, "rows": rows, "blocked_at_deg": blocked,
                     "unresolved_at_deg": [r[0] for r in rows if any(v is None for v in r[1:])]}
    return {"names": names, "angles_deg": [float(a) for a in angles], "poses": out}


def reachable_fraction(joint: dict, pose: dict, fold_deg: float, hardware: tuple = (), steps: int = 6) -> dict:
    """How much of a pose the solids allow at one fold angle: the largest fraction (bisected) of the pose that is
    clear of the inner body and the hardware, and the body and place that limit it. 1.0: the whole pose is clear."""
    f, vols = joint["spec"].fold, fixed_volumes(joint, hardware)

    def hits(k):
        p = scaled_pose(pose, k)
        o = clevis.outer_at(joint, f * fold_deg, clevis.outer_played(joint, p["tilt"], p["shift_w_mm"], shift_uv_mm=p["shift_uv_mm"]))
        bodies = [("inner", joint["inner"])] + [(n, _moved(joint, b, p["pin_shift_uv_mm"], f * fold_deg)) for n, b in hardware]
        found = [(n, b, clevis.contact(b, o, vb)) for (n, b), vb in zip(bodies, vols)]     # the fixed body first: see ``state``
        return o, [(n, b, v) for n, b, v in found if v is None or v > clevis.OVERLAP_MM3]
    o, bad = hits(1.0)
    if not bad:
        return {"fraction": 1.0, "limited_by": None}
    name, body, vol = bad[0]
    where = None if vol is None else locate(joint, o, body)
    out = {"limited_by": classify(joint, name, where), "overlap_mm3": vol,
           "at_radius_psi_w": None if where is None else [float(x) for x in where]}
    if hits(0.0)[1]:
        return {"fraction": 0.0, **out, "note": "blocked without any play at this angle"}
    lo, hi = 0.0, 1.0
    for _ in range(steps):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if hits(mid)[1] else (mid, hi)
    return {"fraction": lo, **out}


# ------------------------------------------------------------------------------- combined play along the fold
FACE_STATES = ("nominal", "w+1 rx+0 ry+0", "w-1 rx+0 ry+0", "w+0 rx+1 ry+0", "w+0 rx-1 ry+0", "w+0 rx+0 ry+1", "w+0 rx+0 ry-1",
               "w+1 rx+1 ry+1", "w-1 rx-1 ry-1")
STOP_CONTACT = "stop tail on its wall"
# ``classify``'s names for a contact between the tongue and the clevis or the pin, inside the joint
JOINT_CONTACTS = ("pin shank in the tongue hole", "outer blade's shoulder on a cheek rim", "tongue face on a cheek or the pocket roof",
                  "at the pin hole", "tongue rim or tail on the slot wall", "inside the joint")


def combined_poses(joint: dict, pin_diameter_mm: float, fraction: float = FRACTION, faces: tuple = FACE_STATES) -> dict:
    """Sampled combinations of the clearances that act together: each face-bounded state of axial float and rocking
    (``faces``, from ``played_poses``) alone and with this pin's in-plane float in eight directions, the pin moved by
    half of the float. Names as ``played_poses`` gives them: "in-plane 045", "in-plane 045, rx+1", and likewise
    "in-plane 045, w+1 rx+1 ry+1" for the states it does not combine."""
    base, out = played_poses(joint, pin_diameter_mm, fraction), {}
    for face in faces:
        out[face] = base[face]
        tag = "" if face == "nominal" else ", " + " ".join(t for t in face.split() if t[-1] != "0")
        for deg in range(0, 360, 45):
            p = base[f"in-plane {deg:03d}"]
            out[f"in-plane {deg:03d}{tag}"] = {**base[face], "shift_uv_mm": p["shift_uv_mm"], "pin_shift_uv_mm": p["pin_shift_uv_mm"]}
    return out


def pin_shank(joint: dict, pin_diameter_mm: float):
    """The named pin's shank at the hole centre, through the knuckle. No head and no clip: they lie outside the cheeks,
    where the tongue does not come."""
    b3d, h = cad._b3d(), 0.5 * joint["spec"].thickness_mm + 1.5
    return joint["meta"]["location"] * (b3d.Pos(0.0, 0.0, -h) * b3d.Solid.make_cylinder(0.5 * pin_diameter_mm, 2.0 * h))


def contact_class(joint: dict, kind: str | None, fold_deg: float, float_mm: float) -> str:
    """How a named contact (``classify``) is read:

    - "stop contact": the tail on its stop wall at the seated pose, the one contact the joint is meant to have. One-sided:
      it holds the blade against turning back and leaves the fold free. With the pin's float taken up the blade seats
      turned by up to asin(float / lap radius), so the name counts as the stop only within that angle of the open pose;
    - "binding inside the joint": the tongue on a cheek, the slot wall, a cheek rim or the pin, anywhere else;
    - "penetration elsewhere": the blade bodies outside the joint, or another body;
    - "unresolved": the kernel gave no overlap or no place for it. Never clear."""
    if kind is None or "unresolved" in kind:
        return "unresolved"
    seat = math.degrees(math.asin(min(1.0, float_mm / joint["spec"].lap_radius_mm))) + OPEN_OFFSET_DEG
    if kind == STOP_CONTACT:
        return "stop contact" if fold_deg <= seat else "binding inside the joint"
    return "binding inside the joint" if kind in JOINT_CONTACTS else "penetration elsewhere"


def in_plane_scaled(pose: dict, k: float) -> dict:
    """The pose with its in-plane float (and the pin's shift) scaled; the axial float and the rocking are kept."""
    return {**pose, "shift_uv_mm": (k * pose["shift_uv_mm"][0], k * pose["shift_uv_mm"][1]),
            "pin_shift_uv_mm": (k * pose["pin_shift_uv_mm"][0], k * pose["pin_shift_uv_mm"][1])}


def fixed_volumes(joint: dict, hardware: tuple = ()) -> list:
    """Volumes of the bodies a state is checked against (the inner body, then the hardware), for ``state``."""
    return [clevis.volume(joint["inner"])] + [clevis.volume(b) for _, b in hardware]


def state(joint: dict, pose: dict, fold_deg: float, hardware: tuple = (), volumes: list | None = None) -> dict:
    """One sampled state: the outer body with the pose's play at one fold angle [deg, magnitude] against the inner body
    and the ``hardware`` on the pin (moved with the pose's pin position). ``overlap_mm3`` per body (None: unresolved).
    A blocked state names its first blocking body, the contact (``classify``) and its reading (``contact_class``).

    ``clevis.contact`` is given the fixed body first: its second operation then cuts the outer body out of the fixed
    one, whose volume does not change from state to state (``volumes``, ``fixed_volumes``). The overlap is the same
    and an empty one still needs both operations to agree; the cut body's volume integrates in under a second, where
    a short outer blade's skin took half a minute per state. The agreement is judged on the fixed body's volume."""
    s = joint["spec"]
    o = clevis.outer_at(joint, s.fold * fold_deg, clevis.outer_played(joint, pose["tilt"], pose["shift_w_mm"], shift_uv_mm=pose["shift_uv_mm"]))
    bodies = [("inner", joint["inner"])] + [(n, _moved(joint, b, pose["pin_shift_uv_mm"], s.fold * fold_deg)) for n, b in hardware]
    def kernel(f, *args):
        try:
            return f(*args)
        except Exception:                                        # the kernel threw instead of answering: unresolved, never clear
            return None
    vols = [kernel(clevis.contact, b, o, vb) for (_, b), vb in zip(bodies, fixed_volumes(joint, hardware) if volumes is None else volumes)]
    out = {"fold_deg": float(fold_deg), "overlap_mm3": vols, "clear": not clevis.blocked(vols)}
    if not out["clear"]:
        i = next(i for i, v in enumerate(vols) if v is None or v > clevis.OVERLAP_MM3)
        where = None if vols[i] is None else kernel(locate, joint, o, bodies[i][1])
        kind = None if vols[i] is None else classify(joint, bodies[i][0], where)
        out.update(body=bodies[i][0], contact=kind or f"{bodies[i][0]} (overlap unresolved)",
                   reading=contact_class(joint, kind, fold_deg, math.hypot(*pose["shift_uv_mm"])),
                   at_radius_psi_w=None if where is None else [float(x) for x in where])
    return out


NOMINAL_END = "nominal fold end"


def follow(joint: dict, pose: dict, angles, hardware: tuple = (), steps: int = 4, contact_deg: float | None = None,
           max_reductions: int = 3) -> dict:
    """One combined pose through the fold, at sampled angles [deg, magnitudes, ascending; the first is the pose just
    off the stop].

    The axial float and the rocking of the pose are kept as they are. Its in-plane float is a clearance the joint's
    own walls also bound (a radial gap smaller than a loose pin's float), differently at each angle, so it is carried
    at the largest fraction the solids leave clear, found by bisection in ``steps`` and never raised again:

    - ``seated_open``: the state at 0 deg with the whole pose. A contact there is named and read; it is where the
      seated joint limits its own play (the stop, or a face), not an obstruction of the fold.
    - the start: the fraction clear at the first angle. When less than 5 % is clear there (the seated stop), it is
      found at the next angle instead and the pose is followed from there (``followed_from_deg``): the unseated blade
      can take that float. ``start_limit`` is the state that limited the fraction at the first angle.
    - the path: the pose at each later angle. Where it is blocked and the pose without float is clear, the fraction
      is bisected again at that angle and the path goes on with it (``float_left``: [angle, fraction, the contact
      that took the rest, its reading]); at most ``max_reductions`` times. The path ends at the first state that
      stays blocked: less than 5 % of the float left, the pose blocked without float (``blocked_without_float``),
      or the reductions used up. Clear to its end, the pose is solved once more at ``contact_deg``, the nominal
      fold's first blocked pose, and a block there reads "nominal fold end".

    ``clear_to_deg`` is the last clear sampled angle, ``first_blocked`` the state that ended the path. An unresolved
    overlap is blocked, also inside a bisection; where the pose goes on with less float, the angle stays listed in
    ``unresolved_at_deg`` (the float that was not resolved there is not claimed). The bisection takes the clear
    fractions for an interval from zero.
    Every state is a sampled one: a clear row says nothing about the angles and the play between the samples."""
    angles = [float(a) for a in angles]
    volumes = fixed_volumes(joint, hardware)
    at = lambda k, a: state(joint, in_plane_scaled(pose, k), a, hardware, volumes)        # noqa: E731
    floats = bool(pose["shift_uv_mm"][0] or pose["shift_uv_mm"][1])
    out = {"pose": pose, "seated_open": at(1.0, 0.0), "in_plane_fraction": None, "start_limit": None, "followed_from_deg": None,
           "float_left": [], "rows": [], "clear_to_deg": None, "first_blocked": None, "unresolved_at_deg": []}

    def largest(a, top, blocked):
        """(fraction, its clear state) below ``top`` at angle a, where ``top`` is blocked; (0, None): under 5 % is clear."""
        note(blocked)                                            # an unresolved state stays listed, also when less float is clear
        if not floats:
            return 0.0, None
        zero = at(0.0, a)
        if not zero["clear"]:
            note(zero)
            blocked["blocked_without_float"] = zero["reading"] != "unresolved"
            return 0.0, None
        lo, hi, st = 0.0, top, None
        for _ in range(steps):
            mid = 0.5 * (lo + hi)
            got = at(mid, a)
            lo, hi, st = (mid, hi, got) if got["clear"] else (lo, mid, st)
        return (lo, st) if lo >= 0.05 else (0.0, None)

    def note(st):
        if st is not None and not st["clear"] and st["reading"] == "unresolved" and st["fold_deg"] not in out["unresolved_at_deg"]:
            out["unresolved_at_deg"].append(st["fold_deg"])
    note(out["seated_open"])
    start, k, st = None, 1.0, None                               # st: the clear state the path starts with
    for i in ((0, 1) if floats and len(angles) > 1 else (0,)):
        k, st = 1.0, at(1.0, angles[i])
        if not st["clear"]:
            out["start_limit"] = out["start_limit"] or st
            k, st = largest(angles[i], 1.0, st)
        if st is not None:
            start = i
            break
    note(out["start_limit"])
    if start is None:                                            # nothing of this pose is clear where it could start
        out.update(in_plane_fraction=0.0 if floats else None, first_blocked=out["start_limit"])
        return out
    out.update(in_plane_fraction=k if floats else None, followed_from_deg=angles[start])
    end = [float(contact_deg)] if contact_deg is not None and contact_deg > angles[-1] else []
    for a in angles[start:] + end:
        st = st if a == angles[start] else at(k, a)              # the start state was solved in the search above
        if not st["clear"] and floats and a not in end:
            if len(out["float_left"]) >= max_reductions:
                st["note"] = "float reduced as often as allowed: not followed further"
            else:
                less, got = largest(a, k, st)
                if got is not None:
                    out["float_left"].append([a, less, st["contact"], st["reading"]])
                    k, st = less, got
        out["rows"].append([a] + st["overlap_mm3"])
        if not st["clear"]:
            out["first_blocked"] = {**st, "reading": NOMINAL_END} if a in end and st["reading"] != "unresolved" else st
            note(st)
            break
        out["clear_to_deg"] = a
    out.update(in_plane_fraction_end=k if floats else None, pose_followed=in_plane_scaled(pose, k) if floats else pose)
    return out


def combined_travel(followed: dict, angles, contact_deg: float | None = None) -> dict:
    """Summary of ``follow`` over a pose set: the played travel (the smallest ``clear_to_deg``; None when a pose has
    no clear state), the pose and the contact that limit it, and counts of the readings at the seated pose and at
    each pose's first blocked state. ``states_solved`` counts the path rows and the seated states (not the bisections)."""
    per = {k: p["clear_to_deg"] for k, p in followed.items()}
    worst = min(per, key=lambda k: -1.0 if per[k] is None else per[k])

    def tally(states):
        out = {}
        for st in states:
            key = "clear" if st is None or st.get("clear") else f"{st['reading']}: {st['contact']}"
            out[key] = out.get(key, 0) + 1
        return out
    ends = {k: p["first_blocked"] for k, p in followed.items()}
    return {"per_pose_deg": per, "min_deg": per[worst], "limiting_pose": worst,
            "limiting_contact": None if ends[worst] is None else {k: ends[worst].get(k) for k in ("fold_deg", "body", "contact", "reading", "overlap_mm3", "at_radius_psi_w")},
            "seated_open_states": tally(p["seated_open"] for p in followed.values()),
            "first_blocked_states": tally(ends.values()),
            "blocked_before_nominal_contact": sorted(k for k, st in ends.items() if st is not None and (contact_deg is None or st["fold_deg"] < contact_deg - 1e-9)),
            "unresolved": {k: p["unresolved_at_deg"] for k, p in followed.items() if p["unresolved_at_deg"]},
            "float_reduced_in_the_fold": sorted(k for k, p in followed.items() if p.get("float_left")),
            "poses": len(followed), "angles_deg": [float(a) for a in angles], "nominal_contact_deg": contact_deg,
            "states_solved": sum(len(p["rows"]) + 1 for p in followed.values()),
            "resolution": "sampled poses at the listed angles (15 deg apart, 1 deg over the last span, the end of the nominal range and "
                          "its first blocked pose included); nothing is claimed between the samples"}


# ------------------------------------------------------------------------------- each sampled state on its own
CLEAR, SEATING, CONSTRAINED = "clear", "intended stop seating", "sliding or contact-constrained motion"
BINDING, FOLD_END, UNRESOLVED = "binding", "nominal fold end", "unresolved geometry"


def account(joint: dict, pose: dict, angles, hardware: tuple = (), steps: int = 4, contact_deg: float | None = None,
            resolve_deg: float = OPEN_OFFSET_DEG) -> dict:
    """One combined pose at sampled fold angles [deg, magnitudes, ascending], **each angle on its own**: the whole pose
    is tried at every angle and nothing is carried from one angle to the next. (``follow`` keeps a float it had to
    reduce to the end of the fold, so it does not say where the whole pose is clear again, and it lists an unresolved
    state by its angle only.) ``contact_deg``, the nominal fold's first blocked pose, is added as the last angle.

    ``states``: one entry per angle with its ``class``:

    - "clear": the whole pose is clear (``in_plane_fraction`` 1.0);
    - "intended stop seating": blocked by the stop tail on its wall within the seating angle of the open pose
      (``contact_class``'s "stop contact");
    - "sliding or contact-constrained motion": blocked with its in-plane float and, without it, clear or seated on the
      stop: the joint takes up its own play on a face or the pin there;
    - "binding": blocked, and blocked without the in-plane float too (a pose without float has none to give up);
    - "nominal fold end": blocked at ``contact_deg``. No float is given up there: it is the end of the fold;
    - "unresolved geometry": the kernel did not resolve the whole pose, or the state without float that would have
      told sliding from binding. Never clear and never "reduced float", whatever a smaller float gives.

    A blocked state names its contact and reading (``state``). For a pose with float it is solved again without the
    float (``without_float``: "clear" or that state's reading) and, where that is clear, ``in_plane_fraction`` is the
    largest clear fraction of the float found by bisection in ``steps`` (0.0: clear only without float). At the open
    stop itself (0 deg) the float is not bisected: a contact there is the seated joint limiting its own play.
    ``unresolved`` lists **every** unresolved state that was met, the bisections' included, with its angle, the
    fraction of the float it was solved at and its stage; a bisection takes an unresolved state as blocked.

    ``changes``: where the class differs between two neighbouring angles, the interval is halved (class only: no
    bisection of the float; entries marked ``refinement``) until the change lies within ``resolve_deg``; when the
    class at a midpoint differs from both ends, the first change is the one followed. Sampled states: a class says
    nothing about the angles and the play between the samples."""
    angles = [float(a) for a in angles]
    end = [float(contact_deg)] if contact_deg is not None and contact_deg > angles[-1] else []
    volumes = fixed_volumes(joint, hardware)
    floats = bool(pose["shift_uv_mm"][0] or pose["shift_uv_mm"][1])
    out = {"pose": pose, "angles_deg": angles + end, "states": [], "changes": [], "unresolved": [], "states_solved": 0}

    def at(k, a, stage):
        st = state(joint, in_plane_scaled(pose, k), a, hardware, volumes)
        out["states_solved"] += 1
        if not st["clear"] and (st["reading"] == "unresolved" or any(v is None for v in st["overlap_mm3"])):
            out["unresolved"].append({"fold_deg": a, "in_plane_fraction": k if floats else None, "stage": stage, "contact": st["contact"]})
        return st

    def lost_in(st):                     # a body whose overlap the kernel did not give, whichever body the state names first
        return st["reading"] == "unresolved" or any(v is None for v in st["overlap_mm3"])

    def on_stop_only(st):                # the stop contact, and no other body overlapping in the same state
        return st["reading"] == "stop contact" and sum(1 for v in st["overlap_mm3"] if v is None or v > clevis.OVERLAP_MM3) == 1

    def read(a, quantify=True):
        full = at(1.0, a, "whole pose")
        if full["clear"]:
            return {"fold_deg": a, "class": CLEAR, "in_plane_fraction": 1.0 if floats else None}
        e = {"fold_deg": a, "class": None, "in_plane_fraction": None,
             **{k: full.get(k) for k in ("body", "contact", "reading", "overlap_mm3", "at_radius_psi_w")}}
        lost, seated = lost_in(full), on_stop_only(full)
        if a in end:
            return {**e, "class": UNRESOLVED if lost else FOLD_END}
        quantify = quantify and a > 0.0
        zero = at(0.0, a, "without float") if floats and (quantify or not (lost or seated)) else None
        if zero is not None:
            e["without_float"] = "clear" if zero["clear"] else "unresolved" if lost_in(zero) else zero["reading"]
            if zero["clear"] and quantify:
                lo, hi = 0.0, 1.0
                for _ in range(steps):
                    mid = 0.5 * (lo + hi)
                    lo, hi = (mid, hi) if at(mid, a, "float bisection")["clear"] else (lo, mid)
                e["in_plane_fraction"] = lo
        if lost or (zero is not None and not seated and e["without_float"] == "unresolved"):
            e["class"] = UNRESOLVED
        elif seated:
            e["class"] = SEATING
        else:
            # without its float the pose is clear, or seated on the stop: the float is what the joint takes up there
            e["class"] = CONSTRAINED if zero is not None and (zero["clear"] or on_stop_only(zero)) else BINDING
        return e
    base, fine = [read(a) for a in angles + end], []
    for a, b in zip(base, base[1:]):
        if a["class"] == b["class"]:
            continue
        lo, hi = a["fold_deg"], b["fold_deg"]
        while hi - lo > resolve_deg + 1e-9:
            mid = 0.5 * (lo + hi)
            fine.append({**read(mid, quantify=False), "refinement": True})
            lo, hi = (mid, hi) if fine[-1]["class"] == a["class"] else (lo, mid)
        out["changes"].append({"from": a["class"], "to": b["class"], "sampled_deg": [a["fold_deg"], b["fold_deg"]], "between_deg": [lo, hi]})
    out["states"] = sorted(base + fine, key=lambda s: s["fold_deg"])
    return out


def account_summary(accounts: dict) -> dict:
    """Three separate statements over a pose set from ``account`` (the same angles for every pose):

    (a) ``whole_pose_set_clear_deg``: [from, to], the first run of sampled angles at which **every** pose is clear with
        its whole float. None when there is no such angle before the first angle that is not passable;
    (b) ``passable_with_reduced_float_to_deg``: the last sampled angle up to which every pose is, at every sampled
        angle, clear, seated on the stop or clear with part of its float (``reduced`` lists each of these states with
        its fraction and the contact that took the rest). None when the first angle is not passable;
    (c) what stops that or is not known: ``first_not_passable`` (the first angle with a pose that binds, is at the
        fold's end or is unresolved, and the count of each class there), ``binding``, ``fold_end`` and ``unresolved``
        (every unresolved state of ``account``, the bisections' included).

    A blocked or unresolved end is therefore never part of a "clear to" figure. ``by_angle`` counts the classes at
    each sampled angle; ``changes_located_within_deg`` is the widest interval a change of class was narrowed to."""
    angles = next(iter(accounts.values()))["angles_deg"]
    if any(p["angles_deg"] != angles for p in accounts.values()):
        raise ValueError("The poses were not sampled at the same angles: no statement over the set.")
    by_angle = []
    for a in angles:
        classes = {}
        for p in accounts.values():
            cls = next(s["class"] for s in p["states"] if s["fold_deg"] == a and not s.get("refinement"))
            classes[cls] = classes.get(cls, 0) + 1
        by_angle.append({"fold_deg": a, "classes": classes})
    stop = next((r for r in by_angle if set(r["classes"]) - {CLEAR, SEATING, CONSTRAINED}), None)
    passable = [r for r in by_angle if stop is None or r["fold_deg"] < stop["fold_deg"]]
    whole = None
    for r in passable:
        if set(r["classes"]) == {CLEAR}:
            whole = [r["fold_deg"], r["fold_deg"]] if whole is None else [whole[0], r["fold_deg"]]
        elif whole is not None:
            break

    def listed(*classes):
        keys = ("fold_deg", "class", "in_plane_fraction", "body", "contact", "reading", "without_float", "overlap_mm3", "at_radius_psi_w")
        return [{"pose": k, **{f: s.get(f) for f in keys}, "refinement": bool(s.get("refinement"))}
                for k, p in accounts.items() for s in p["states"] if s["class"] in classes]
    widths = [c["between_deg"][1] - c["between_deg"][0] for p in accounts.values() for c in p["changes"]]
    return {"poses": len(accounts), "angles_deg": angles, "by_angle": by_angle, "whole_pose_set_clear_deg": whole,
            "passable_with_reduced_float_to_deg": passable[-1]["fold_deg"] if passable else None, "first_not_passable": stop,
            "reduced": listed(SEATING, CONSTRAINED), "binding": listed(BINDING), "fold_end": listed(FOLD_END),
            "unresolved": [{"pose": k, **u} for k, p in accounts.items() for u in p["unresolved"]],
            "class_changes": len(widths), "changes_located_within_deg": max(widths) if widths else None,
            "states_solved": sum(p["states_solved"] for p in accounts.values())}


def played_travel(path_result: dict) -> dict:
    """Free fold with play, from a ``path`` result: for each pose the last angle up to which every checked angle is
    clear, and the smallest of them. Resolution: the checked angles."""
    per = {}
    for name, p in path_result["poses"].items():
        clear = None
        for r in p["rows"]:
            if clevis.blocked(r[1:]):
                break
            clear = r[0]
        per[name] = clear
    worst = min(per, key=lambda k: -1.0 if per[k] is None else per[k])
    return {"per_pose_deg": per, "min_deg": per[worst], "limiting_pose": worst,
            "resolution": "the checked angles (1 deg over the last span, the end of the nominal range included)"}


# ------------------------------------------------------------------------------------------------- whole rotor
def _vertices(shape, tol=0.1):
    v, _ = cad.tessellate(shape, tol=tol, angular_tol=0.3)
    return np.asarray(v, dtype=float)


def _distance_to_point(shape, point) -> float:
    from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
    from OCP.BRepExtrema import BRepExtrema_DistShapeShape
    from OCP.gp import gp_Pnt
    x = BRepExtrema_DistShapeShape(BRepBuilderAPI_MakeVertex(gp_Pnt(*map(float, point))).Vertex(), clevis._w(shape))
    if not x.IsDone() or x.NbSolution() < 1:
        raise clevis.KernelFailure("distance from the pin point to a body was not resolved")
    return float(x.Value())


def max_tilt_rad(joint: dict) -> float:
    """Upper bound of the tongue's tilt between the cheeks about any in-plane axis, whatever the axial float taken
    with it: twice the axial gap over the smallest width of the footprint the cheeks cover (``clevis.play_footprint``)."""
    pts = clevis.play_footprint(joint)
    t = np.radians(np.arange(0.0, 180.0, 1.0))
    proj = pts @ np.array([np.cos(t), np.sin(t)])
    return 2.0 * joint["spec"].axial_gap_mm / float((proj.max(axis=0) - proj.min(axis=0)).min())


def rotor_reach(joint: dict, bodies: tuple, pin_diameter_mm: float, tol_mm: float = 0.1) -> dict:
    """Can the folding blade reach another body of the rotor at **any** fold angle, with play?

    The outer body turns about the pin point P. Every point of it stays within ρ = max |x − P| of P whatever the fold
    angle, and play adds at most the in-plane float, the axial float and the rocking arc at ρ. The rocking is
    bounded from the faces, not taken from one pose: a tilt θ about any in-plane axis moves two points of the
    tongue's footprint that lie a width apart by θ × width along the pin, which the slot allows up to twice the axial
    gap, so θ ≤ 2 gap / (smallest width of the footprint over all directions). A body whose nearest
    point is further from P than that is out of reach at every angle: no sweep is needed and none is sampled.
    The opposite blade's outer body turns about its own pin point P' = Rz(180°)P with the same ρ: the two can meet
    at some pair of fold angles (equal or not) only if |P − P'| ≤ 2(ρ + play).

    ``bodies``: ((name, solid), ...) fixed in the rotor. Returns, per body, its distance from P and whether it is out
    of reach; ``within_reach`` lists those that need a solid sweep. ρ is measured on the tessellated solid (chord
    tolerance ``tol_mm`` added)."""
    s, fr = joint["spec"], joint["meta"]["frame"]
    if joint["design"].planform.blade_count != 2:
        raise ValueError("The reach test places the other blade's pin point opposite this one: a two-bladed rotor only.")
    P = np.asarray(fr["P"], dtype=float)
    try:
        rho, how = float(np.linalg.norm(_vertices(joint["outer"], tol_mm) - P, axis=1).max()) + tol_mm, "tessellated solid"
    except (AttributeError, RuntimeError, ValueError):
        # a face the kernel cannot triangulate: the corners of the bounding box bound every point of the body (the
        # distance to a point is convex), so this reach is an upper bound and the test stays on the safe side
        bb = joint["outer"].bounding_box()
        corners = np.array([[x, y, z] for x in (bb.min.X, bb.max.X) for y in (bb.min.Y, bb.max.Y) for z in (bb.min.Z, bb.max.Z)])
        rho, how = float(np.linalg.norm(corners - P, axis=1).max()), "bounding-box corners (upper bound: a face could not be tessellated)"
    fit = pin_fit(s, pin_diameter_mm)
    tilt = max_tilt_rad(joint)
    play = fit["tongue_in_plane_float_mm"] + s.axial_gap_mm + tilt * rho
    rows, need = {}, []
    for name, body in bodies:
        dist = _distance_to_point(body, P)
        rows[name] = {"distance_from_pin_point_mm": dist, "out_of_reach": bool(dist > rho + play), "margin_mm": dist - rho - play}
        if not rows[name]["out_of_reach"]:
            need.append(name)
    P2 = np.array([-P[0], -P[1], P[2]])
    gap = float(np.linalg.norm(P - P2)) - 2.0 * (rho + play)
    rows["opposite outer blade (any fold angle of either)"] = {"pin_points_apart_mm": float(np.linalg.norm(P - P2)),
                                                               "out_of_reach": bool(gap > 0.0), "margin_mm": gap}
    if not gap > 0.0:
        need.append("opposite outer blade")
    return {"reach_mm": rho, "reach_from": how, "play_allowance_mm": play, "tilt_bound_deg": math.degrees(tilt),
            "pin_diameter_mm": float(pin_diameter_mm), "bodies": rows, "within_reach": need,
            "basis": "two-bladed rotor, rigid bodies: distances from the pin point, so valid for every fold angle, equal or unequal, "
                     "of both blades within the stated play allowance; a geometric exclusion, not a solid sweep"}
